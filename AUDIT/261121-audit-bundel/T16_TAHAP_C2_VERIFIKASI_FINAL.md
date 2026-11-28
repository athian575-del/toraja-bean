# LAPORAN VERIFIKASI FINAL TIKET T-16 — TAHAP C-2 (DUMP VERBATIM OTOMATIS)
- **Status Pytest (`tests/`):** Exit Code `0`
- **Status Build (`frontend-v2`):** Exit Code `0`
- **Status SHA256 DB Production:** `IDENTIK 100%`

## BAGIAN 1: VERIFIKASI SHA256 DB PRODUCTION & GIT STATUS

```text
Baseline SHA256        : 46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137
SHA256 Sebelum Verify  : 46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137
SHA256 Sesudah Verify  : 46D170CF80A954F873A367CF65AD9B7FA6FD3E53B31059029F498C503DCCF137
```

### Output Mentah `git status`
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
On branch feature/pkp-declaration-dp-report
Your branch is up to date with 'origin/feature/pkp-declaration-dp-report'.

Changes not staged for commit:
  (use "git add/rm <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   Build-Server.ps1
	modified:   FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md
	modified:   FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md
	modified:   FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md
	modified:   FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md
	modified:   MASTER_INDEX.txt
	modified:   TEMPLATES/kwitansi_termin_kontraktor.html
	deleted:    TOOLKITs/DOC_Data_Seeding_Engine.md
	deleted:    TOOLKITs/DOC_Standalone_DB_Switcher.md
	deleted:    TOOLKITs/GITBACKUP.bat
	deleted:    TOOLKITs/README.md
	modified:   banking/routes/bank_api_router.py
	modified:   banking/services/import_service.py
	modified:   config/module-registry.json
	modified:   config/seed_inventory.json
	modified:   config/seed_manifest.json
	modified:   config/seed_module_registry.json
	modified:   config/seed_settings.json
	modified:   core/auth.py
	modified:   core/inventory_valuation.py
	modified:   core/journal_service.py
	modified:   core/po_match_service.py
	modified:   core/reconciliation_service.py
	modified:   core/settings.py
	modified:   core/tax_helper.py
	modified:   core/tax_policy.py
	modified:   core/tax_settlement_service.py
	modified:   docs/CHANGELOG.md
	modified:   docs/MASTER_MAP_DB.md
	modified:   docs/MASTER_MAP_FLOW.md
	modified:   docs/MASTER_MAP_MODULES.md
	modified:   docs/PARKED_TASKS.md
	modified:   frontend-v2/index.html
	modified:   frontend-v2/package-lock.json
	modified:   frontend-v2/package.json
	modified:   frontend-v2/src/App.jsx
	modified:   frontend-v2/src/api/bank_reconciliation.js
	modified:   frontend-v2/src/api/cash.js
	modified:   frontend-v2/src/api/coa.js
	modified:   frontend-v2/src/api/contractor_billing.js
	modified:   frontend-v2/src/api/customer_dp.js
	modified:   frontend-v2/src/api/payroll.js
	modified:   frontend-v2/src/api/rab.js
	modified:   frontend-v2/src/api/tax.js
	modified:   frontend-v2/src/components/CoaSelect.jsx
	modified:   frontend-v2/src/components/CommercialInvoicePreviewModal.jsx
	modified:   frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
	modified:   frontend-v2/src/components/SalesReceiptPreviewModal.jsx
	modified:   frontend-v2/src/components/settings/AccountingSettingsTab.jsx
	modified:   frontend-v2/src/components/settings/ModulesSettingsTab.jsx
	modified:   frontend-v2/src/data/menuModules.js
	modified:   frontend-v2/src/data/sidebar.json
	modified:   frontend-v2/src/index.css
	modified:   frontend-v2/src/layouts/Sidebar.jsx
	modified:   frontend-v2/src/layouts/Topbar.jsx
	modified:   frontend-v2/src/pages/AsetDaftarPage.jsx
	modified:   frontend-v2/src/pages/BankAccountsPage.jsx
	modified:   frontend-v2/src/pages/BankImportPage.jsx
	modified:   frontend-v2/src/pages/BankReconciliationPage.jsx
	modified:   frontend-v2/src/pages/COAPage.jsx
	modified:   frontend-v2/src/pages/ContractorBillingPage.jsx
	modified:   frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
	modified:   frontend-v2/src/pages/DasarPajakPage.jsx
	modified:   frontend-v2/src/pages/DbStructPage.jsx
	modified:   frontend-v2/src/pages/DirectSalesPage.jsx
	modified:   frontend-v2/src/pages/EmployeesPage.jsx
	modified:   frontend-v2/src/pages/ExecutiveProjectCashPage.jsx
	modified:   frontend-v2/src/pages/FieldUpahPage.jsx
	modified:   frontend-v2/src/pages/GajiKantorPage.jsx
	modified:   frontend-v2/src/pages/GajiMingguanPage.jsx
	modified:   frontend-v2/src/pages/InventoryCategoriesPage.jsx
	modified:   frontend-v2/src/pages/InventoryMovementsPage.jsx
	modified:   frontend-v2/src/pages/InventoryStocktakePage.jsx
	modified:   frontend-v2/src/pages/KasKecilLaporanPage.jsx
	modified:   frontend-v2/src/pages/KasKecilPage.jsx
	modified:   frontend-v2/src/pages/KasKeluarPage.jsx
	modified:   frontend-v2/src/pages/KasMasukPage.jsx
	modified:   frontend-v2/src/pages/LaporanPajakGajiPage.jsx
	modified:   frontend-v2/src/pages/LoginPage.jsx
	modified:   frontend-v2/src/pages/NeracaPage.jsx
	modified:   frontend-v2/src/pages/PayrollPaymentsPage.jsx
	modified:   frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx
	modified:   frontend-v2/src/pages/PurchaseInvoicesPage.jsx
	modified:   frontend-v2/src/pages/RekapPajakPage.jsx
	modified:   frontend-v2/src/pages/SalesInvoicesPage.jsx
	modified:   frontend-v2/src/pages/SalesPaymentsPage.jsx
	modified:   frontend-v2/src/pages/SettingsPage.jsx
	modified:   frontend-v2/src/pages/TrialBalancePage.jsx
	modified:   frontend-v2/src/pages/TutupBukuPage.jsx
	modified:   frontend-v2/src/pages/UpahLapanganPage.jsx
	modified:   frontend-v2/src/pages/UserGuidePage.jsx
	modified:   frontend-v2/src/pages/WorkersPage.jsx
	modified:   frontend-v2/src/services/MutationEngine.js
	modified:   frontend-v2/src/utils/format.js
	modified:   gl_engine/policy.py
	modified:   gl_engine/reports.py
	modified:   main.py
	modified:   payroll/core/tax_calculator.py
	modified:   payroll/core/validation.py
	modified:   payroll/domain/bpjs_calculator.py
	modified:   payroll/domain/payroll_orchestrator.py
	modified:   payroll/repositories/employee_repo.py
	modified:   payroll/repositories/gaji_mingguan_repo.py
	modified:   payroll/repositories/payroll_payment_repo.py
	modified:   payroll/repositories/upah_repo.py
	modified:   payroll/repositories/worker_repo.py
	modified:   payroll/routes/payroll_api_router.py
	modified:   payroll/routes/payroll_payment_router.py
	modified:   payroll/services/employee_service.py
	modified:   payroll/services/gaji_mingguan_service.py
	modified:   payroll/services/gaji_service.py
	modified:   payroll/services/kasbon_service.py
	modified:   payroll/services/payroll_payment_service.py
	modified:   payroll/services/upah_service.py
	modified:   payroll/services/worker_service.py
	modified:   routes/__init__.py
	modified:   routes/admin_routes.py
	modified:   routes/annual_closing_routes.py
	modified:   routes/arus_kas_api.py
	modified:   routes/bank_account_api.py
	modified:   routes/coa_api.py
	modified:   routes/contractor_billing_api.py
	modified:   routes/customer_dp_api.py
	modified:   routes/customer_dp_print_api.py
	modified:   routes/dashboard_api.py
	modified:   routes/direct_sales_api.py
	modified:   routes/docs_api.py
	modified:   routes/executive_project_cash_api.py
	modified:   routes/field_api.py
	modified:   routes/fixed_asset_api.py
	modified:   routes/import_routes.py
	modified:   routes/inventory_api.py
	modified:   routes/inventory_return_api.py
	modified:   routes/misc_api.py
	modified:   routes/partner_api.py
	modified:   routes/payroll_tax_report_api.py
	modified:   routes/period_routes.py
	modified:   routes/petty_cash_api.py
	modified:   routes/project_api.py
	modified:   routes/project_cash_absorption_api.py
	modified:   routes/project_profitability_api.py
	modified:   routes/purchase_api.py
	modified:   routes/purchase_report_api.py
	modified:   routes/report_pdf_api.py
	modified:   routes/reports_api.py
	modified:   routes/sales_api.py
	modified:   routes/settings_api.py
	modified:   routes/tax_api.py
	modified:   seed_pilar_settings.py
	modified:   server_err.log.old
	deleted:    tests/audit_date_quality_sweep.py
	deleted:    tests/conftest.py
	deleted:    tests/test_accounts_payable_contract.py
	deleted:    tests/test_accounts_receivable_contract.py
	deleted:    tests/test_active_cost_center_consolidation.py
	deleted:    tests/test_annual_closing_role_delegation.py
	deleted:    tests/test_arus_kas_reversal.py
	deleted:    tests/test_aset_ui_contract.py
	deleted:    tests/test_audit_3tier_fixes.py
	deleted:    tests/test_audit_service_fail_closed.py
	deleted:    tests/test_audit_trail_parameterization.py
	deleted:    tests/test_auth_change_password.py
	deleted:    tests/test_auth_heartbeat.py
	deleted:    tests/test_auth_lockout_semantics.py
	deleted:    tests/test_auth_login_logic.py
	deleted:    tests/test_auth_sessions.py
	deleted:    tests/test_backup_authorization.py
	deleted:    tests/test_balance_sheet_contract.py
	deleted:    tests/test_bank_reconciliation_quick_adjust.py
	deleted:    tests/test_bank_reconciliation_statement.py
	deleted:    tests/test_bank_ui_contract.py
	deleted:    tests/test_banking_regressions.py
	deleted:    tests/test_branch_isolation_audit.py
	deleted:    tests/test_branch_safe_trial_balance.py
	deleted:    tests/test_brief_20261028_tax_and_pkp_fixes.py
	deleted:    tests/test_buku_besar_header_recap.py
	deleted:    tests/test_business_document_renderer.py
	deleted:    tests/test_cash_bank_disbursement_print.py
	deleted:    tests/test_cash_bank_receipt_print.py
	deleted:    tests/test_cash_outward_direction_guard.py
	deleted:    tests/test_centralized_bank_claim_invariants.py
	deleted:    tests/test_coa_delete_guard.py
	deleted:    tests/test_coa_import_export_taxonomy.py
	deleted:    tests/test_coa_parser_perf.py
	deleted:    tests/test_coa_settings_parity.py
	deleted:    tests/test_coa_taxonomy.py
	deleted:    tests/test_commercial_sales_invoice.py
	deleted:    tests/test_company_logo_single_point.py
	deleted:    tests/test_contractor_billing_flow.py
	deleted:    tests/test_contractor_billing_void_and_lock.py
	deleted:    tests/test_customer_dp_alias_consolidation.py
	deleted:    tests/test_customer_dp_proforma_flow.py
	deleted:    tests/test_customer_dp_tax_withholding.py
	deleted:    tests/test_dashboard_branch_isolation.py
	deleted:    tests/test_dashboard_neraca_arus_kas_reconciliation.py
	deleted:    tests/test_dashboard_void_exclusion.py
	deleted:    tests/test_dashboard_year_dynamic.py
	deleted:    tests/test_db_selfheal.py
	deleted:    tests/test_direct_cash_sales_flow.py
	deleted:    tests/test_document_print_audit.py
	deleted:    tests/test_domain_isolation_payments.py
	deleted:    tests/test_e2e_pt_bangun_prima_mandiri.py
	deleted:    tests/test_exe_paths.py
	deleted:    tests/test_export_auth_contract.py
	deleted:    tests/test_f01_sales_revenue_ar.py
	deleted:    tests/test_f05_inventory_valuation.py
	deleted:    tests/test_f06_period_lock_exceptions.py
	deleted:    tests/test_f07_annual_closing.py
	deleted:    tests/test_f07_unlock_guard.py
	deleted:    tests/test_f09_f08_instant_cash_purchase.py
	deleted:    tests/test_f11_payroll_report_formula.py
	deleted:    tests/test_field_portal_financial_variables.py
	deleted:    tests/test_financial_visibility_and_reconciliation.py
	deleted:    tests/test_fixed_asset_controls.py
	deleted:    tests/test_fresh_db_baseline.py
	deleted:    tests/test_general_ledger_contract.py
	deleted:    tests/test_graphify_gap_closure.py
	deleted:    tests/test_head_branch_guard_consolidation.py
	deleted:    tests/test_import_export_ui_auth.py
	deleted:    tests/test_inv_categories_items_harmonization.py
	deleted:    tests/test_inv_category_jasa_harmonization.py
	deleted:    tests/test_inv_coa_resolution_consolidation.py
	deleted:    tests/test_inv_deactivate_guard.py
	deleted:    tests/test_inv_jenis_immutability.py
	deleted:    tests/test_inv_node_identity_guards.py
	deleted:    tests/test_inventory_flow_consolidation.py
	deleted:    tests/test_invoice_void_payments_filter.py
	deleted:    tests/test_journal_subledger_validation.py
	deleted:    tests/test_journal_voucher_print.py
	deleted:    tests/test_journal_zombie_cost_center.py
	deleted:    tests/test_kasbon_as_of_date.py
	deleted:    tests/test_kasbon_bank_standardization.py
	deleted:    tests/test_kasbon_draft_lifecycle.py
	deleted:    tests/test_kasbon_export_task3.py
	deleted:    tests/test_kasbon_lifecycle.py
	deleted:    tests/test_kasbon_mutasi.py
	deleted:    tests/test_kasbon_sunken_flaws_task1.py
	deleted:    tests/test_kasbon_ui_contract.py
	deleted:    tests/test_kasbon_voucher_print.py
	deleted:    tests/test_kwitansi_tax_profile_compliance.py
	deleted:    tests/test_labor_groups_audit_r2.py
	deleted:    tests/test_labor_groups_member_wiring.py
	deleted:    tests/test_menu_module_map.py
	deleted:    tests/test_no_negative_inventory.py
	deleted:    tests/test_official_sales_receipt.py
	deleted:    tests/test_owner_payroll_summary.py
	deleted:    tests/test_payment_and_dp_bank_standardization.py
	deleted:    tests/test_payment_empty_string_fk_sanitization.py
	deleted:    tests/test_payment_out_kasbon_allocation.py
	deleted:    tests/test_payroll_disbursement_slip_task4.py
	deleted:    tests/test_payroll_payment_integrity.py
	deleted:    tests/test_payroll_payment_orphan_task2.py
	deleted:    tests/test_payroll_put_void_guard_task8.py
	deleted:    tests/test_payroll_report_outputs.py
	deleted:    tests/test_payroll_reports_contract.py
	deleted:    tests/test_payroll_require_setting_fix.py
	deleted:    tests/test_payroll_task9_hardening.py
	deleted:    tests/test_payroll_tax_report.py
	deleted:    tests/test_period_closing_readiness_rigor.py
	deleted:    tests/test_period_lock_hardening.py
	deleted:    tests/test_period_lock_sod.py
	deleted:    tests/test_permission_keys.py
	deleted:    tests/test_petty_cash_bank_standardization.py
	deleted:    tests/test_petty_cash_daily_register.py
	deleted:    tests/test_petty_cash_disable_direct.py
	deleted:    tests/test_petty_cash_dual_control.py
	deleted:    tests/test_petty_cash_expense_slip.py
	deleted:    tests/test_petty_cash_funding_voucher.py
	deleted:    tests/test_petty_cash_refund_typing.py
	deleted:    tests/test_phase6.py
	deleted:    tests/test_pk_historical_cutoff_reproduce.py
	deleted:    tests/test_pk_historical_usage_cutoff.py
	deleted:    tests/test_pkp_declaration_guard.py
	deleted:    tests/test_pkp_toggle_matrix.py
	deleted:    tests/test_po_edit_sen_conversion.py
	deleted:    tests/test_po_invoice_match.py
	deleted:    tests/test_pph21_refund_nett_task7.py
	deleted:    tests/test_pph21_withholder_matrix.py
	deleted:    tests/test_pph21_ytd_task6.py
	deleted:    tests/test_ppn_rate_sync.py
	deleted:    tests/test_profit_loss_contract.py
	deleted:    tests/test_profit_loss_integration.py
	deleted:    tests/test_project_accounting_fixes.py
	deleted:    tests/test_project_labor_matrix.py
	deleted:    tests/test_project_labor_report.py
	deleted:    tests/test_project_material_return.py
	deleted:    tests/test_project_po_deadlock_guard.py
	deleted:    tests/test_project_settlement_and_profitability.py
	deleted:    tests/test_psak14_category_reclassification_guard.py
	deleted:    tests/test_purchase_ap_voucher_register.py
	deleted:    tests/test_purchase_disbursement_slip.py
	deleted:    tests/test_purchase_instant_cash_bank_claim.py
	deleted:    tests/test_purchase_nota_fisik.py
	deleted:    tests/test_purchase_order_lifecycle.py
	deleted:    tests/test_purchase_payment_controls.py
	deleted:    tests/test_purchase_project_inventory_flow.py
	deleted:    tests/test_purchase_step1_integrity.py
	deleted:    tests/test_purchase_step3_dual_tax.py
	deleted:    tests/test_purchase_step4_tax_void.py
	deleted:    tests/test_purchase_sunken_flaws_phase2.py
	deleted:    tests/test_purchase_sunken_flaws_remediation.py
	deleted:    tests/test_purchase_valuation_wiring.py
	deleted:    tests/test_purchase_warehouse_direct_asset_journal.py
	deleted:    tests/test_rab_ui_contract.py
	deleted:    tests/test_reconciliation_quick_adjust_unmatch_void.py
	deleted:    tests/test_registry_reconcile.py
	deleted:    tests/test_remediate_kas_kecil_payment_method.py
	deleted:    tests/test_rep12_material_procurement_report.py
	deleted:    tests/test_report_dp_position.py
	deleted:    tests/test_report_policy.py
	deleted:    tests/test_role_templates.py
	deleted:    tests/test_saldo_awal_balance_guard.py
	deleted:    tests/test_saldo_awal_cross_cutting_contract.py
	deleted:    tests/test_saldo_awal_money_contract.py
	deleted:    tests/test_sales_counter_audit_fixes.py
	deleted:    tests/test_sales_invoice_lines_inventory_sync.py
	deleted:    tests/test_sales_invoice_pph_withholding.py
	deleted:    tests/test_sales_invoice_void_cascade.py
	deleted:    tests/test_sales_invoice_write_path_integrity.py
	deleted:    tests/test_sales_payment_bank_claim.py
	deleted:    tests/test_sales_payment_dp_isolation.py
	deleted:    tests/test_sales_payment_input_integrity.py
	deleted:    tests/test_sales_tax_routing_fix.py
	deleted:    tests/test_settings_audit.py
	deleted:    tests/test_setup_node_claiming.py
	deleted:    tests/test_sidebar_backup_action.py
	deleted:    tests/test_sidebar_contract.py
	deleted:    tests/test_sunken_flaw_36_petty_cash_balance.py
	deleted:    tests/test_task1_ap_pk_gl_checklist.py
	deleted:    tests/test_task1_full_verification.py
	deleted:    tests/test_task1_pk_lifecycle.py
	deleted:    tests/test_task4_kasbon_period_close_non_blocking.py
	deleted:    tests/test_task5_worker_deduction_slot.py
	deleted:    tests/test_task6_dynamic_tax_regime.py
	deleted:    tests/test_task7_bank_recon_staging_separation.py
	deleted:    tests/test_tax_api_ter_and_lock.py
	deleted:    tests/test_tax_comprehensive_audit_closure.py
	deleted:    tests/test_tax_dpp_and_rounding_alignment.py
	deleted:    tests/test_tax_ledger_offset_and_closure.py
	deleted:    tests/test_tax_profile_tier_and_lock.py
	deleted:    tests/test_tax_purchase_and_pkp_temporal_verification.py
	deleted:    tests/test_tax_remediation_fiscal_flow.py
	deleted:    tests/test_tax_remediation_strict.py
	deleted:    tests/test_tax_remediation_tasks_1_to_6.py
	deleted:    tests/test_tax_report_contract.py
	deleted:    tests/test_tax_rounding_harmonization.py
	deleted:    tests/test_tax_settlement_bank_standardization.py
	deleted:    tests/test_tax_task7_task8_streamlined.py
	deleted:    tests/test_template_matrix_fix.py
	deleted:    tests/test_trial_balance_cumulative.py
	deleted:    tests/test_tutup_buku_ui_auth.py
	deleted:    tests/test_unregistered_module_guard.py
	deleted:    tests/test_user_list_hierarchy.py
	deleted:    tests/test_void_reversal_integrity.py
	deleted:    tests/test_wizard_handover.py
	deleted:    tests/test_wp00_isolation.py
	deleted:    tests/test_ws4_customer_dp.py
	deleted:    tests/test_ws4_customer_dp_ui_wiring.py
	deleted:    tools/20260712_Perbaikan Keselarasan Frontend-Backend Payroll
	deleted:    tools/20260712_audit_schema_runner_report.md
	deleted:    tools/20260712_schema_audit_report.md
	deleted:    tools/20260713_laporan_teknis_perbaikan_kode_cacing.md
	deleted:    tools/DESIGN.md
	deleted:    tools/FRONTEND_PHASE2_BRIEF.md
	deleted:    tools/PRODUCT.md
	deleted:    tools/README.md
	deleted:    tools/Walkthrough Perbaikan Crash P0 (Banking) & Upgrade Skema (DBV-63)
	deleted:    tools/align_branch_id_to_10000.py
	deleted:    tools/apply_anti_negative_trigger.py
	deleted:    tools/apply_dbv70.py
	deleted:    tools/apply_link02.py
	deleted:    tools/apply_v55.py
	deleted:    tools/audit_branch_zero.py
	deleted:    tools/audit_dashboard_neraca_reconciliation.py
	deleted:    tools/audit_data_check.py
	deleted:    tools/audit_db_parity.py
	deleted:    tools/audit_detail_q4.py
	deleted:    tools/audit_inv_rmb_check.py
	deleted:    tools/audit_live_kas_kecil_gl.py
	deleted:    tools/audit_payroll_payment_diagnostics.py
	deleted:    tools/audit_workers_kasbon.py
	deleted:    tools/check_coa_posisi.py
	deleted:    tools/check_db_setting.py
	deleted:    tools/check_dirty_names.py
	deleted:    tools/check_legacy_coas.py
	deleted:    tools/check_password.py
	deleted:    tools/check_payroll_status.py
	deleted:    tools/check_q1.py
	deleted:    tools/check_settings_coa.py
	deleted:    tools/check_user_status.py
	deleted:    tools/clean_legacy_4digit_coa.py
	deleted:    tools/cleansing_dbv64.py
	deleted:    tools/compare_v16_db_full.py
	deleted:    tools/compile_user_guide_pdf.py
	deleted:    tools/comprehensive_production_audit.py
	deleted:    tools/dead_code_scanner.py
	deleted:    tools/debug_period_branch.py
	deleted:    tools/debug_prive.py
	deleted:    tools/deep_audit_branch_schema.py
	deleted:    tools/deep_audit_brief.py
	deleted:    tools/deep_investigation_suite.py
	deleted:    tools/diag_branch_audit.ps1
	deleted:    tools/diag_customer_dp.ps1
	deleted:    tools/diag_customer_dp_report.ps1
	deleted:    tools/diag_dp_final.ps1
	deleted:    tools/diagnostic_numbering.py
	deleted:    tools/dump_coa_for_brief.py
	deleted:    tools/encrypt_database.py
	deleted:    tools/export_seed_coa_default.py
	deleted:    tools/find_hardcoded_accounts.py
	deleted:    tools/fix_coa_branch.py
	deleted:    tools/fix_dbv56_ids.py
	deleted:    tools/fix_dbv56_sales_purchase.py
	deleted:    tools/fix_modals.py
	deleted:    tools/fix_numbering.py
	deleted:    tools/fix_period_permissions.py
	deleted:    tools/fix_runner.py
	deleted:    tools/generate_dumps_markdown.py
	deleted:    tools/generate_traceability.py
	deleted:    tools/generate_triage.py
	deleted:    tools/hot_backup_wal.py
	deleted:    tools/import_tax_ter.py
	deleted:    tools/inspect_sir.py
	deleted:    tools/laporan_audit_dbv62.md
	deleted:    tools/migrate_petty_cash_constraints.py
	deleted:    tools/patch_master_branch_id.py
	deleted:    tools/patch_runner_ddl.py
	deleted:    tools/profile_coa.py
	deleted:    tools/query_inverted_cash.py
	deleted:    tools/recon_full_mapper.py
	deleted:    tools/reindex_modules.py
	deleted:    tools/remediate_bank_staging_to_reconciliation.py
	deleted:    tools/remediate_kas_kecil_coa_live.py
	deleted:    tools/remediate_kas_kecil_payment_method.py
	deleted:    tools/remediate_payment_draft_status_live.py
	deleted:    tools/remediate_production_anomalies.py
	deleted:    tools/remediate_void_orphan_settlements.py
	deleted:    tools/repair_fixed_assets_numbering_seed.py
	deleted:    tools/repair_kasbon_journal_desc.py
	deleted:    tools/repair_payroll_dbv74.py
	deleted:    tools/repair_required_tax_settings.py
	deleted:    tools/repair_tax_rates.py
	deleted:    tools/restore_autodrain_descriptions.py
	deleted:    tools/restore_real_kas_kecil_transactions.py
	deleted:    tools/sample_ter_2024.csv
	deleted:    tools/sanitize_master_casing.py
	deleted:    tools/sanitize_tax_orphan_data.py
	deleted:    tools/seed_coa_anchor2_pillars.py
	deleted:    tools/seed_coa_from_excel.py
	deleted:    tools/seed_coa_taxonomy.py
	deleted:    tools/superadmin.py
	deleted:    tools/sync_dbv80.py
	deleted:    tools/sync_docs.py
	deleted:    tools/sync_numbering_db.py
	deleted:    tools/sync_period_sod_settings.py
	deleted:    tools/sync_schema_depreciation.py
	deleted:    tools/sync_schema_fixed_assets.py
	deleted:    tools/sync_sidebar.py
	deleted:    tools/test_coa.py
	deleted:    tools/test_preflight_2026_09.py
	deleted:    tools/test_t009.py
	deleted:    tools/upgrade_dbv64.py
	deleted:    tools/verify_data_integrity.py
	deleted:    tools/verify_period_checklist.py
	deleted:    tools/verify_unbalanced_journals.py

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	20261116 - audit/
	AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md
	AUDIT/2026-11-14_MASTER_BLUEPRINT_UPGRADE_DBV88_FINAL.md
	AUDIT/2026-11-14_SELF_BRIEF_COUNTER_AUDIT_LANJUTAN_DBV87.md
	AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md
	AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md
	AUDIT/2611AUDIT/
	PANDUAN/
	core/commercial_tax_settlement_service.py
	core/settings_hygiene.py
	database.sqlite
	docs/2026-11-12_SELFBRIEF_REFACTOR_PAYROLL_B_DAN_C.md
	docs/audit_reports/2026-11-09_ANALISIS_PEMAHAMAN_KODE_WORKSPACE.md
	docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md
	docs/selfbriefs/2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md
	docs/selfbriefs/2026-11-09_SELFBRIEF_RENCANA_PERBAIKAN_GUARDRAIL_VOID_DAN_PERIOD_LOCK.md
	docs/sign_offs/2026-11-09_Audit_Kesiapan_Produksi_dan_Konsolidasi_Baseline_ERP.md
	docs/sign_offs/2026-11-10_Bank_Import_Balance_Chain_Lock_And_Hash_Diff_Approval.md
	docs/sign_offs/2026-11-12_Refactor_Payroll_PMK168_Dan_Ergonomi_Gaji_Kantor.md
	docs/sign_offs/2026-11-13_Hardening_Import_Routes_Dan_Sync_Atomicity.md
	docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md
	docs/sign_offs/2026-11-16_Annual_Closing_Pribadi_SAK_EMKM.md
	docs/sign_offs/2026-11-16_Overhaul_Halaman_Login_Dan_About_Modal.md
	docs/sign_offs/2026-11-17_Perbaikan_Terpadu_Sumber_Dana_COA_Dan_Kasbon.md
	frontend-v2/public/assets/
	frontend-v2/src/api/annualClosing.js
	frontend-v2/src/components/AboutModal.jsx
	frontend-v2/src/components/CeplokHeroAnimation.jsx
	frontend-v2/src/components/periods/
	tests/test_t04_k07_verification.py
	tests/test_t05_inventory_compliance.py
	tests/test_t06_rbac_get_guards.py
	tests/test_t07_non_destructive_void.py
	tests/test_t08_kwitansi_ar_settlement.py
	tests/test_t09_tax_settlement.py
	tests/test_t10_f10_f12.py
	tests/test_t11_kas_bank_rekon.py
	tests/test_t12_sapu_bersih.py
	tests/test_t13_sapu_bersih.py
	tests/test_t14_commercial_tax_settlement.py
	tests/test_t15_commercial_tax_summary.py
	tests/test_t16_master_coa.py

no changes added to commit (use "git add" and/or "git commit -a")
```

## BAGIAN 2: KODE NYATA UTUH `routes/coa_api.py`

### 2.1. `_inspect_coa_deletion_guards` & `precheck_coa` (Baris 225–607)
```python
 225: def _inspect_coa_deletion_guards(c, akun_id: int, kode: str) -> dict:
 226:     """
 227:     Evaluator tunggal status penghalang Non-Aktif (Soft-Deactivate) vs Hapus Permanen (Hard Delete)
 228:     berdasarkan audit 100% referensi DDL migrations/runner.py (27 kolom Daftar A + 9 kolom Daftar B).
 229:     """
 230:     deactivate_blockers = []
 231:     hard_delete_blockers = []
 232:     blocking_refs = {}
 233: 
 234:     # 1. coa.parent_id (sub-akun / child)
 235:     c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ? AND is_active = 1", (akun_id,))
 236:     child_active = c.fetchone()["cnt"]
 237:     c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (akun_id,))
 238:     child_total = c.fetchone()["cnt"]
 239: 
 240:     if child_active > 0:
 241:         deactivate_blockers.append(f"Akun masih memiliki {child_active} sub-akun (child) aktif.")
 242:     if child_total > 0:
 243:         hard_delete_blockers.append(f"Akun masih memiliki {child_total} sub-akun (child) terdaftar.")
 244:         blocking_refs["coa.parent_id"] = child_total
 245: 
 246:     # 2. journal_lines (coa_kode)
 247:     c.execute("SELECT COUNT(*) as cnt FROM journal_lines WHERE coa_kode = ?", (kode,))
 248:     tx_count = c.fetchone()["cnt"]
 249:     if tx_count > 0:
 250:         hard_delete_blockers.append(f"Akun memiliki {tx_count} baris transaksi di journal_lines.")
 251:         blocking_refs["journal_lines.coa_kode"] = tx_count
 252: 
 253:     # 3. saldo_awal (coa_kode)
 254:     c.execute("SELECT COUNT(*) as cnt FROM saldo_awal WHERE coa_kode = ?", (kode,))
 255:     sa_count = c.fetchone()["cnt"]
 256:     if sa_count > 0:
 257:         hard_delete_blockers.append(f"Akun memiliki {sa_count} baris saldo awal di saldo_awal.")
 258:         blocking_refs["saldo_awal.coa_kode"] = sa_count
 259: 
 260:     # 4. settings (value = kode)
 261:     c.execute("SELECT key FROM settings WHERE value = ?", (kode,))
 262:     s_rows = c.fetchall()
 263:     if s_rows:
 264:         s_keys = [r["key"] for r in s_rows]
 265:         msg = f"Akun terdaftar sebagai konfigurasi sistem / settings ({', '.join(s_keys)})."
 266:         deactivate_blockers.append(msg)
 267:         hard_delete_blockers.append(msg)
 268:         blocking_refs["settings.value"] = len(s_keys)
 269: 
 270:     # 5. bank_accounts (coa_kode)
 271:     c.execute("SELECT COUNT(*) as cnt FROM bank_accounts WHERE coa_kode = ? AND is_active = 1", (kode,))
 272:     ba_active = c.fetchone()["cnt"]
 273:     if ba_active > 0:
 274:         deactivate_blockers.append(f"Akun digunakan sebagai Rekening Bank aktif ({ba_active} rekening).")
 275:     c.execute("SELECT COUNT(*) as cnt FROM bank_accounts WHERE coa_kode = ?", (kode,))
 276:     ba_total = c.fetchone()["cnt"]
 277:     if ba_total > 0:
 278:         hard_delete_blockers.append(f"Akun terdaftar pada {ba_total} Rekening Bank (bank_accounts).")
 279:         blocking_refs["bank_accounts.coa_kode"] = ba_total
 280: 
 281:     # 6. bank_statements (coa_lawan)
 282:     c.execute("SELECT COUNT(*) as cnt FROM bank_statements WHERE coa_lawan = ?", (kode,))
 283:     bs_lawan = c.fetchone()["cnt"]
 284:     if bs_lawan > 0:
 285:         hard_delete_blockers.append(f"Akun terdaftar sebagai coa_lawan pada {bs_lawan} baris bank_statements.")
 286:         blocking_refs["bank_statements.coa_lawan"] = bs_lawan
 287: 
 288:     # 7. bank_statement_lines (coa_kode)
 289:     c.execute("""
 290:         SELECT COUNT(*) as cnt FROM bank_statement_lines bsl
 291:         JOIN bank_statements bs ON bsl.statement_index_id = bs.index_id
 292:         WHERE bsl.coa_kode = ? AND UPPER(COALESCE(bs.status, '')) = 'STAGING' AND bsl.is_void = 0
 293:     """, (kode,))
 294:     bsl_staging = c.fetchone()["cnt"]
 295:     if bsl_staging > 0:
 296:         deactivate_blockers.append(f"Akun terikat pada {bsl_staging} baris mutasi bank berstatus STAGING.")
 297:     c.execute("SELECT COUNT(*) as cnt FROM bank_statement_lines WHERE coa_kode = ?", (kode,))
 298:     bsl_total = c.fetchone()["cnt"]
 299:     if bsl_total > 0:
 300:         hard_delete_blockers.append(f"Akun terdaftar pada {bsl_total} baris bank_statement_lines.")
 301:         blocking_refs["bank_statement_lines.coa_kode"] = bsl_total
 302: 
 303:     # 8. bank_reconciliation_lines (coa_kode)
 304:     c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ? AND is_reconciled = 0", (kode,))
 305:     br_unrec = c.fetchone()["cnt"]
 306:     if br_unrec > 0:
 307:         deactivate_blockers.append(f"Akun terikat pada {br_unrec} baris rekonsiliasi bank yang belum selesai.")
 308:     c.execute("SELECT COUNT(*) as cnt FROM bank_reconciliation_lines WHERE coa_kode = ?", (kode,))
 309:     br_total = c.fetchone()["cnt"]
 310:     if br_total > 0:
 311:         hard_delete_blockers.append(f"Akun terdaftar pada {br_total} baris bank_reconciliation_lines.")
 312:         blocking_refs["bank_reconciliation_lines.coa_kode"] = br_total
 313: 
 314:     # 9. vendors (default_coa_kode)
 315:     c.execute("SELECT COUNT(*) as cnt FROM vendors WHERE default_coa_kode = ? AND is_active = 1", (kode,))
 316:     v_active = c.fetchone()["cnt"]
 317:     if v_active > 0:
 318:         deactivate_blockers.append(f"Akun disetel sebagai Default COA pada {v_active} Vendor aktif.")
 319:     c.execute("SELECT COUNT(*) as cnt FROM vendors WHERE default_coa_kode = ?", (kode,))
 320:     v_total = c.fetchone()["cnt"]
 321:     if v_total > 0:
 322:         hard_delete_blockers.append(f"Akun terdaftar sebagai Default COA pada {v_total} Vendor.")
 323:         blocking_refs["vendors.default_coa_kode"] = v_total
 324: 
 325:     # 10. customers (default_coa_kode)
 326:     c.execute("SELECT COUNT(*) as cnt FROM customers WHERE default_coa_kode = ? AND is_active = 1", (kode,))
 327:     cust_active = c.fetchone()["cnt"]
 328:     if cust_active > 0:
 329:         deactivate_blockers.append(f"Akun disetel sebagai Default COA pada {cust_active} Pelanggan aktif.")
 330:     c.execute("SELECT COUNT(*) as cnt FROM customers WHERE default_coa_kode = ?", (kode,))
 331:     cust_total = c.fetchone()["cnt"]
 332:     if cust_total > 0:
 333:         hard_delete_blockers.append(f"Akun terdaftar sebagai Default COA pada {cust_total} Pelanggan.")
 334:         blocking_refs["customers.default_coa_kode"] = cust_total
 335: 
 336:     # 11. payment_methods (akun_debet_default, akun_kredit_default, default_coa_kode)
 337:     c.execute("""
 338:         SELECT COUNT(*) as cnt FROM payment_methods
 339:         WHERE (akun_debet_default = ? OR akun_kredit_default = ? OR default_coa_kode = ?) AND is_active = 1
 340:     """, (kode, kode, kode))
 341:     pm_active = c.fetchone()["cnt"]
 342:     if pm_active > 0:
 343:         deactivate_blockers.append(f"Akun digunakan pada {pm_active} Metode Pembayaran aktif.")
 344:     c.execute("""
 345:         SELECT COUNT(*) as cnt FROM payment_methods
 346:         WHERE (akun_debet_default = ? OR akun_kredit_default = ? OR default_coa_kode = ?)
 347:     """, (kode, kode, kode))
 348:     pm_total = c.fetchone()["cnt"]
 349:     if pm_total > 0:
 350:         hard_delete_blockers.append(f"Akun terdaftar pada {pm_total} baris Metode Pembayaran.")
 351:         blocking_refs["payment_methods"] = pm_total
 352: 
 353:     # 12. inv_categories (coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode)
 354:     c.execute("""
 355:         SELECT COUNT(*) as cnt FROM inv_categories
 356:         WHERE (coa_persediaan_kode = ? OR coa_hpp_kode = ? OR coa_penjualan_barang_kode = ?) AND is_active = 1
 357:     """, (kode, kode, kode))
 358:     inv_active = c.fetchone()["cnt"]
 359:     if inv_active > 0:
 360:         deactivate_blockers.append(f"Akun digunakan sebagai COA Kategori Inventori aktif ({inv_active} kategori).")
 361:     c.execute("""
 362:         SELECT COUNT(*) as cnt FROM inv_categories
 363:         WHERE (coa_persediaan_kode = ? OR coa_hpp_kode = ? OR coa_penjualan_barang_kode = ?)
 364:     """, (kode, kode, kode))
 365:     inv_total = c.fetchone()["cnt"]
 366:     if inv_total > 0:
 367:         hard_delete_blockers.append(f"Akun terdaftar pada {inv_total} baris Kategori Inventori (inv_categories).")
 368:         blocking_refs["inv_categories"] = inv_total
 369: 
 370:     # 13. sumber_dana (coa_kode)
 371:     c.execute("SELECT COUNT(*) as cnt FROM sumber_dana WHERE coa_kode = ? AND is_active = 1", (kode,))
 372:     sd_active = c.fetchone()["cnt"]
 373:     if sd_active > 0:
 374:         deactivate_blockers.append(f"Akun terikat pada {sd_active} Sumber Dana aktif.")
 375:     c.execute("SELECT COUNT(*) as cnt FROM sumber_dana WHERE coa_kode = ?", (kode,))
 376:     sd_total = c.fetchone()["cnt"]
 377:     if sd_total > 0:
 378:         hard_delete_blockers.append(f"Akun terdaftar pada {sd_total} baris Sumber Dana.")
 379:         blocking_refs["sumber_dana.coa_kode"] = sd_total
 380: 
 381:     # 14. asset_categories (coa_kode, coa_akumulasi, coa_beban)
 382:     c.execute("""
 383:         SELECT COUNT(*) as cnt FROM asset_categories
 384:         WHERE (coa_kode = ? OR coa_akumulasi = ? OR coa_beban = ?) AND is_active = 1
 385:     """, (kode, kode, kode))
 386:     ac_active = c.fetchone()["cnt"]
 387:     if ac_active > 0:
 388:         deactivate_blockers.append(f"Akun digunakan sebagai COA Kategori Aset Tetap aktif ({ac_active} kategori).")
 389:     c.execute("""
 390:         SELECT COUNT(*) as cnt FROM asset_categories
 391:         WHERE (coa_kode = ? OR coa_akumulasi = ? OR coa_beban = ?)
 392:     """, (kode, kode, kode))
 393:     ac_total = c.fetchone()["cnt"]
 394:     if ac_total > 0:
 395:         hard_delete_blockers.append(f"Akun terdaftar pada {ac_total} baris Kategori Aset Tetap.")
 396:         blocking_refs["asset_categories"] = ac_total
 397: 
 398:     # 15. tax_rates (coa_kode)
 399:     c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ? AND is_active = 1", (kode,))
 400:     tr_active = c.fetchone()["cnt"]
 401:     if tr_active > 0:
 402:         deactivate_blockers.append(f"Akun digunakan pada {tr_active} Tarif Pajak aktif.")
 403:     c.execute("SELECT COUNT(*) as cnt FROM tax_rates WHERE coa_kode = ?", (kode,))
 404:     tr_total = c.fetchone()["cnt"]
 405:     if tr_total > 0:
 406:         hard_delete_blockers.append(f"Akun terdaftar pada {tr_total} baris Tarif Pajak.")
 407:         blocking_refs["tax_rates.coa_kode"] = tr_total
 408: 
 409:     # 16. tax_jenis (default_coa_kode)
 410:     c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ? AND is_active = 1", (kode,))
 411:     tj_active = c.fetchone()["cnt"]
 412:     if tj_active > 0:
 413:         deactivate_blockers.append(f"Akun disetel sebagai Default COA Jenis Pajak aktif ({tj_active} jenis).")
 414:     c.execute("SELECT COUNT(*) as cnt FROM tax_jenis WHERE default_coa_kode = ?", (kode,))
 415:     tj_total = c.fetchone()["cnt"]
 416:     if tj_total > 0:
 417:         hard_delete_blockers.append(f"Akun terdaftar pada {tj_total} baris Jenis Pajak.")
 418:         blocking_refs["tax_jenis.default_coa_kode"] = tj_total
 419: 
 420:     # 17. ahs_coa_mapping_lines (coa_kode) — tanpa kolom is_active di DDL
 421:     c.execute("SELECT COUNT(*) as cnt FROM ahs_coa_mapping_lines WHERE coa_kode = ?", (kode,))
 422:     ahs_cnt = c.fetchone()["cnt"]
 423:     if ahs_cnt > 0:
 424:         deactivate_blockers.append(f"Akun terdaftar pada {ahs_cnt} baris Pemetaan AHS Komponen.")
 425:         hard_delete_blockers.append(f"Akun terdaftar pada {ahs_cnt} baris Pemetaan AHS Komponen.")
 426:         blocking_refs["ahs_coa_mapping_lines.coa_kode"] = ahs_cnt
 427: 
 428:     # 18. employees (coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode)
 429:     c.execute("""
 430:         SELECT COUNT(*) as cnt FROM employees
 431:         WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?) AND is_active = 1
 432:     """, (kode, kode, kode))
 433:     emp_active = c.fetchone()["cnt"]
 434:     if emp_active > 0:
 435:         deactivate_blockers.append(f"Akun disetel sebagai override COA pada {emp_active} Karyawan (employees) aktif.")
 436:     c.execute("""
 437:         SELECT COUNT(*) as cnt FROM employees
 438:         WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?)
 439:     """, (kode, kode, kode))
 440:     emp_total = c.fetchone()["cnt"]
 441:     if emp_total > 0:
 442:         hard_delete_blockers.append(f"Akun terdaftar pada {emp_total} baris data Karyawan (employees).")
 443:         blocking_refs["employees"] = emp_total
 444: 
 445:     # 19. workers (coa_beban_gaji_kode, coa_hutang_gaji_kode, coa_kasbon_kode)
 446:     c.execute("""
 447:         SELECT COUNT(*) as cnt FROM workers
 448:         WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?) AND is_active = 1
 449:     """, (kode, kode, kode))
 450:     wrk_active = c.fetchone()["cnt"]
 451:     if wrk_active > 0:
 452:         deactivate_blockers.append(f"Akun disetel sebagai override COA pada {wrk_active} Pekerja aktif.")
 453:     c.execute("""
 454:         SELECT COUNT(*) as cnt FROM workers
 455:         WHERE (coa_beban_gaji_kode = ? OR coa_hutang_gaji_kode = ? OR coa_kasbon_kode = ?)
 456:     """, (kode, kode, kode))
 457:     wrk_total = c.fetchone()["cnt"]
 458:     if wrk_total > 0:
 459:         hard_delete_blockers.append(f"Akun terdaftar pada {wrk_total} baris data Pekerja.")
 460:         blocking_refs["workers"] = wrk_total
 461: 
 462:     # 20. petty_cash_lines (coa_kode)
 463:     c.execute("""
 464:         SELECT COUNT(*) as cnt FROM petty_cash_lines pcl
 465:         JOIN petty_cash pc ON pcl.petty_cash_index_id = pc.index_id
 466:         WHERE pcl.coa_kode = ? AND pc.is_void = 0 AND UPPER(COALESCE(pc.status, '')) IN ('PENDING', 'OUTSTANDING', 'PARTIAL')
 467:     """, (kode,))
 468:     pc_pending = c.fetchone()["cnt"]
 469:     if pc_pending > 0:
 470:         deactivate_blockers.append(f"Akun terikat pada {pc_pending} transaksi Kas Kecil berjalan (PENDING/OUTSTANDING/PARTIAL).")
 471:     c.execute("SELECT COUNT(*) as cnt FROM petty_cash_lines WHERE coa_kode = ?", (kode,))
 472:     pc_total = c.fetchone()["cnt"]
 473:     if pc_total > 0:
 474:         hard_delete_blockers.append(f"Akun terdaftar pada {pc_total} baris transaksi Kas Kecil.")
 475:         blocking_refs["petty_cash_lines.coa_kode"] = pc_total
 476: 
 477:     # 21. purchase_invoice_lines (coa_kode)
 478:     c.execute("""
 479:         SELECT COUNT(*) as cnt FROM purchase_invoice_lines pil
 480:         JOIN purchase_invoices pi ON pil.header_kode = pi.kode
 481:         WHERE pil.coa_kode = ? AND UPPER(COALESCE(pi.status, '')) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
 482:     """, (kode,))
 483:     pi_open = c.fetchone()["cnt"]
 484:     if pi_open > 0:
 485:         deactivate_blockers.append(f"Akun terikat pada {pi_open} baris Faktur Pembelian (purchase_invoices) berjalan (DRAFT/OUTSTANDING/PARTIAL).")
 486:     c.execute("SELECT COUNT(*) as cnt FROM purchase_invoice_lines WHERE coa_kode = ?", (kode,))
 487:     pi_total = c.fetchone()["cnt"]
 488:     if pi_total > 0:
 489:         hard_delete_blockers.append(f"Akun terdaftar pada {pi_total} baris Faktur Pembelian (purchase_invoices).")
 490:         blocking_refs["purchase_invoice_lines.coa_kode"] = pi_total
 491: 
 492:     # 22. sales_invoice_lines (coa_kode)
 493:     c.execute("""
 494:         SELECT COUNT(*) as cnt FROM sales_invoice_lines sil
 495:         JOIN sales_invoices si ON sil.header_kode = si.kode
 496:         WHERE sil.coa_kode = ? AND UPPER(COALESCE(si.status, '')) IN ('DRAFT', 'OUTSTANDING', 'PARTIAL')
 497:     """, (kode,))
 498:     si_open = c.fetchone()["cnt"]
 499:     if si_open > 0:
 500:         deactivate_blockers.append(f"Akun terikat pada {si_open} baris Faktur Penjualan berjalan (DRAFT/OUTSTANDING/PARTIAL).")
 501:     c.execute("SELECT COUNT(*) as cnt FROM sales_invoice_lines WHERE coa_kode = ?", (kode,))
 502:     si_total = c.fetchone()["cnt"]
 503:     if si_total > 0:
 504:         hard_delete_blockers.append(f"Akun terdaftar pada {si_total} baris Faktur Penjualan.")
 505:         blocking_refs["sales_invoice_lines.coa_kode"] = si_total
 506: 
 507:     # 23. purchase_order_lines (coa_kode)
 508:     c.execute("""
 509:         SELECT COUNT(*) as cnt FROM purchase_order_lines pol
 510:         JOIN purchase_orders po ON pol.header_kode = po.kode
 511:         WHERE pol.coa_kode = ? AND UPPER(COALESCE(po.status, '')) NOT IN ('CLOSED', 'VOID', 'CANCELLED')
 512:     """, (kode,))
 513:     po_open = c.fetchone()["cnt"]
 514:     if po_open > 0:
 515:         deactivate_blockers.append(f"Akun terikat pada {po_open} baris Pesanan Pembelian (PO) aktif/berjalan.")
 516:     c.execute("SELECT COUNT(*) as cnt FROM purchase_order_lines WHERE coa_kode = ?", (kode,))
 517:     po_total = c.fetchone()["cnt"]
 518:     if po_total > 0:
 519:         hard_delete_blockers.append(f"Akun terdaftar pada {po_total} baris Pesanan Pembelian (PO).")
 520:         blocking_refs["purchase_order_lines.coa_kode"] = po_total
 521: 
 522:     # 24. sales_order_lines (coa_kode)
 523:     c.execute("""
 524:         SELECT COUNT(*) as cnt FROM sales_order_lines sol
 525:         JOIN sales_orders so ON sol.header_kode = so.kode
 526:         WHERE sol.coa_kode = ? AND UPPER(COALESCE(so.status, '')) NOT IN ('CLOSED', 'VOID', 'CANCELLED')
 527:     """, (kode,))
 528:     so_open = c.fetchone()["cnt"]
 529:     if so_open > 0:
 530:         deactivate_blockers.append(f"Akun terikat pada {so_open} baris Pesanan Penjualan (SO) aktif/berjalan.")
 531:     c.execute("SELECT COUNT(*) as cnt FROM sales_order_lines WHERE coa_kode = ?", (kode,))
 532:     so_total = c.fetchone()["cnt"]
 533:     if so_total > 0:
 534:         hard_delete_blockers.append(f"Akun terdaftar pada {so_total} baris Pesanan Penjualan (SO).")
 535:         blocking_refs["sales_order_lines.coa_kode"] = so_total
 536: 
 537:     # 25. vendor_contracts (coa_kode)
 538:     c.execute("""
 539:         SELECT COUNT(*) as cnt FROM vendor_contracts
 540:         WHERE coa_kode = ? AND UPPER(COALESCE(status, '')) IN ('DRAFT', 'AKTIF')
 541:     """, (kode,))
 542:     vc_open = c.fetchone()["cnt"]
 543:     if vc_open > 0:
 544:         deactivate_blockers.append(f"Akun terikat pada {vc_open} Kontrak Vendor aktif/berjalan.")
 545:     c.execute("SELECT COUNT(*) as cnt FROM vendor_contracts WHERE coa_kode = ?", (kode,))
 546:     vc_total = c.fetchone()["cnt"]
 547:     if vc_total > 0:
 548:         hard_delete_blockers.append(f"Akun terdaftar pada {vc_total} baris Kontrak Vendor.")
 549:         blocking_refs["vendor_contracts.coa_kode"] = vc_total
 550: 
 551:     # 26. upah_biaya_lapangan (coa_kode)
 552:     c.execute("""
 553:         SELECT COUNT(*) as cnt FROM upah_biaya_lapangan ubl
 554:         JOIN upah_header uh ON ubl.header_kode = uh.kode
 555:         WHERE ubl.coa_kode = ? AND UPPER(COALESCE(uh.status, '')) = 'DRAFT'
 556:     """, (kode,))
 557:     upah_draft = c.fetchone()["cnt"]
 558:     if upah_draft > 0:
 559:         deactivate_blockers.append(f"Akun terikat pada {upah_draft} baris Biaya Lapangan (Upah) berstatus DRAFT.")
 560:     c.execute("SELECT COUNT(*) as cnt FROM upah_biaya_lapangan WHERE coa_kode = ?", (kode,))
 561:     upah_total = c.fetchone()["cnt"]
 562:     if upah_total > 0:
 563:         hard_delete_blockers.append(f"Akun terdaftar pada {upah_total} baris Biaya Lapangan (Upah).")
 564:         blocking_refs["upah_biaya_lapangan.coa_kode"] = upah_total
 565: 
 566:     total_refs = sum(blocking_refs.values())
 567: 
 568:     return {
 569:         "can_deactivate": len(deactivate_blockers) == 0,
 570:         "deactivate_blockers": deactivate_blockers,
 571:         "can_hard_delete": len(hard_delete_blockers) == 0,
 572:         "hard_delete_blockers": hard_delete_blockers,
 573:         "impact": {
 574:             "child_active": child_active,
 575:             "child_total": child_total,
 576:             "tx_count": tx_count,
 577:             "total_refs": total_refs,
 578:         },
 579:         "blocking_references": blocking_refs,
 580:     }
 581: 
 582: 
 583: @router.get("/api/coa/{kode}/precheck")
 584: def precheck_coa(kode: str):
 585:     with db() as c:
 586:         c.execute("SELECT id, kode, is_active FROM coa WHERE kode = ?", (kode,))
 587:         akun = c.fetchone()
 588:         if not akun:
 589:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
 590: 
 591:         guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
 592:         deact_blockers = guards["deactivate_blockers"]
 593:         hard_blockers = guards["hard_delete_blockers"]
 594: 
 595:         return {
 596:             "is_active": akun["is_active"],
 597:             "can_deactivate": bool(akun["is_active"] == 1 and len(deact_blockers) == 0),
 598:             "deactivate_reasons": deact_blockers,
 599:             "deactivate_blockers": deact_blockers,
 600:             "can_hard_delete": bool(len(hard_blockers) == 0),
 601:             "hard_delete_reasons": hard_blockers,
 602:             "hard_delete_blockers": hard_blockers,
 603:             "reason": deact_blockers[0] if deact_blockers else "",
 604:             "impact": guards["impact"],
 605:             "blocking_references": guards["blocking_references"],
 606:         }
 607: 
```

### 2.2. `hard_delete_coa` & `delete_coa` (Baris 753–828)
```python
 753: @router.delete("/api/coa/{kode}/permanent")
 754: def hard_delete_coa(kode: str, user: dict = Depends(get_current_user)):
 755:     """
 756:     Hapus Permanen Fisik Akun COA (Zero-Trace Rule).
 757:     Hanya diizinkan jika akun 100% bebas dari seluruh referensi historis, jurnal,
 758:     saldo awal, master data, dan konfigurasi sistem (27 kolom Daftar A + 9 kolom Daftar B).
 759:     """
 760:     username = (user.get("username") or "").strip()
 761:     if not username:
 762:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak valid.")
 763: 
 764:     with db() as c:
 765:         assert_head_branch(c, "COA")
 766: 
 767:         c.execute("SELECT * FROM coa WHERE kode = ?", (kode,))
 768:         akun = c.fetchone()
 769:         if not akun:
 770:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
 771: 
 772:         guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
 773:         if not guards["can_hard_delete"]:
 774:             reasons_str = "; ".join(guards["hard_delete_blockers"])
 775:             raise HTTPException(
 776:                 status_code=409,
 777:                 detail=f"Tidak dapat dihapus permanen: {reasons_str}"
 778:             )
 779: 
 780:         snapshot = dict(akun)
 781:         c.execute("DELETE FROM coa WHERE id = ?", (akun["id"],))
 782:         write_audit(c, 'coa', akun["id"], 'DELETE', snapshot, None, username)
 783: 
 784:         parent_id = akun["parent_id"]
 785:         if parent_id is not None:
 786:             c.execute("SELECT COUNT(*) as cnt FROM coa WHERE parent_id = ?", (parent_id,))
 787:             if c.fetchone()["cnt"] == 0:
 788:                 now = get_current_time_str()
 789:                 c.execute("UPDATE coa SET is_leaf = 1, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, parent_id))
 790: 
 791:         return {"ok": True, "deleted": True, "status": "deleted", "kode": akun["kode"]}
 792: 
 793: 
 794: @router.delete("/api/coa/{kode}")
 795: def delete_coa(kode: str, user: dict = Depends(get_current_user)):
 796:     """
 797:     Nonaktifkan Akun COA (Soft-Deactivate).
 798:     Akun dengan histori transaksi diperbolehkan dinonaktifkan agar tidak muncul pada input baru.
 799:     Ditolak jika masih terikat dokumen berjalan/staging/draft atau master/settings aktif.
 800:     """
 801:     username = (user.get("username") or "").strip()
 802:     if not username:
 803:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak valid.")
 804: 
 805:     with db() as c:
 806:         assert_head_branch(c, "COA")
 807: 
 808:         c.execute("SELECT id, kode, is_active, parent_id FROM coa WHERE kode = ?", (kode,))
 809:         akun = c.fetchone()
 810:         if not akun:
 811:             raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
 812:         if akun["is_active"] != 1:
 813:             raise HTTPException(status_code=400, detail="Akun sudah tidak aktif.")
 814: 
 815:         guards = _inspect_coa_deletion_guards(c, akun["id"], akun["kode"])
 816:         if not guards["can_deactivate"]:
 817:             reasons_str = "; ".join(guards["deactivate_blockers"])
 818:             raise HTTPException(
 819:                 status_code=400,
 820:                 detail=f"Tidak dapat dinonaktifkan: {reasons_str}"
 821:             )
 822: 
 823:         now = get_current_time_str()
 824:         c.execute("UPDATE coa SET is_active = 0, updated_at = ?, updated_by = ? WHERE id = ?", (now, username, akun["id"]))
 825:         write_audit(c, 'coa', akun["id"], 'UPDATE', {"is_active": 1}, {"is_active": 0}, username)
 826: 
 827:         return {"ok": True, "status": "deactivated"}
 828: 
```

## BAGIAN 3: KODE NYATA UTUH `frontend-v2/src/api/coa.js`

```javascript
   1: import { GET, POST, PUT, DEL } from './client';
   2: 
   3: // Simple in-memory promise cache to prevent N+1 concurrent fetches
   4: let coaCache = {};
   5: 
   6: export const clearCoaCache = () => {
   7:   coaCache = {};
   8: };
   9: 
  10: export const getCoaList = (params = {}) => {
  11:   const qs = new URLSearchParams(params).toString();
  12:   const key = qs || 'default';
  13: 
  14:   if (coaCache[key]) {
  15:     return coaCache[key];
  16:   }
  17: 
  18:   const promise = GET('/coa' + (qs ? '?' + qs : '')).catch(err => {
  19:     delete coaCache[key]; // Hapus cache jika gagal agar bisa dicoba lagi
  20:     throw err;
  21:   });
  22: 
  23:   coaCache[key] = promise;
  24:   return promise;
  25: };
  26: 
  27: export const getCoaCategories = ()            => GET('/coa-categories');
  28: export const getCoaFormat     = ()            => GET('/coa/format');
  29: export const getCoaInfo       = (kode)        => GET(`/coa/${kode}/info`);
  30: export const getCoaPrecheck   = (kode)        => GET(`/coa/${kode}/precheck`);
  31: 
  32: export const createCoa = async (data) => {
  33:   const res = await POST('/coa', data);
  34:   clearCoaCache();
  35:   return res;
  36: };
  37: 
  38: export const updateCoa = async (kode, data) => {
  39:   const res = await PUT(`/coa/${kode}`, data);
  40:   clearCoaCache();
  41:   return res;
  42: };
  43: 
  44: export const deleteCoa = async (kode) => {
  45:   const res = await DEL(`/coa/${kode}`);
  46:   clearCoaCache();
  47:   return res;
  48: };
  49: 
  50: export const hardDeleteCoa = async (kode) => {
  51:   const res = await DEL(`/coa/${kode}/permanent`);
  52:   clearCoaCache();
  53:   return res;
  54: };
  55: 
  56: export const reactivateCoa = async (kode) => {
  57:   const res = await PUT(`/coa/${kode}/reactivate`, {});
  58:   clearCoaCache();
  59:   return res;
  60: };
```

## BAGIAN 4: KODE NYATA UTUH `frontend-v2/src/pages/COAPage.jsx` & BUKTI `effective_permissions`

### 4.1. Bukti Struktur `effective_permissions` dari `AuthContext.jsx` (Baris 71–87) & `RekapPajakPage.jsx` (Baris 75–94)
```javascript
  71:   const applySession = useCallback((data) => {
  72:     if (!data?.token) return data;
  73:     setToken(data.token);
  74:     setUser({
  75:       username: data.username,
  76:       role: data.role,
  77:       worker_kode: data.worker_kode || data.anchor_1 || null,
  78:       effective_permissions: data.effective_permissions ?? null,
  79:       nama: data.nama,
  80:       access_scope: data.access_scope,
  81:       branch_id: data.branch_id,
  82:       zona_waktu: data.zona_waktu || 'Asia/Jakarta',
  83:       must_handover: !!data.must_handover,
  84:       is_quarantined: !!data.is_quarantined,
  85:     });
  86:     return data;
  87:   }, []);
--- RekapPajakPage.jsx ---
  75:   const { user } = useAuth();
  76: 
  77:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
  78:   const effPerms = user?.effective_permissions;
  79: 
  80:   const hasPerm = useCallback(
  81:     (mods, action) => {
  82:       if (isReserved || effPerms === '*') return true;
  83:       if (!effPerms || typeof effPerms !== 'object') return false;
  84:       return mods.some((mod) => Array.isArray(effPerms[mod]) && effPerms[mod].includes(action));
  85:     },
  86:     [isReserved, effPerms]
  87:   );
  88: 
  89:   const canViewPayroll = useMemo(() => hasPerm(['admin', 'reports', 'payroll'], 'view'), [hasPerm]);
  90:   const canWritePayrollSettlement = useMemo(() => hasPerm(['admin', 'payroll'], 'create'), [hasPerm]);
  91:   const canViewCommercial = useMemo(() => hasPerm(['admin', 'reports'], 'view'), [hasPerm]);
  92:   const canWriteCommercialSettlement = useMemo(() => hasPerm(['admin', 'reports'], 'create'), [hasPerm]);
  93:   const canViewRekap = useMemo(() => hasPerm(['admin', 'reports'], 'view'), [hasPerm]);
  94: 
```

### 4.2. `buildRows` & Imports (Baris 1–137)
```javascript
   1: import { useState, useEffect, useMemo, useCallback } from 'react';
   2: import { Button, Modal, Card } from '../components/ui';
   3: import { useToast } from '../context/ToastContext';
   4: import { useAuth } from '../context/AuthContext';
   5: import { getCoaList, getCoaCategories, getCoaFormat, getCoaInfo, getCoaPrecheck, createCoa, updateCoa, deleteCoa, hardDeleteCoa, reactivateCoa } from '../api/coa';
   6: import { exportMasterDataPdf } from '../api/reports';
   7: 
   8: function buildRows(categories, coaList, expandedCats, filters = {}) {
   9:   const {
  10:     searchQuery = '',
  11:     selectedCategory = '',
  12:     selectedReportType = '',
  13:     selectedTaxonomy = '',
  14:     statusFilter = 'ALL',
  15:   } = filters;
  16: 
  17:   const q = (searchQuery || '').trim().toLowerCase();
  18:   const isFiltering = Boolean(
  19:     q ||
  20:     selectedCategory ||
  21:     (selectedReportType && selectedReportType !== 'ALL') ||
  22:     (selectedTaxonomy && selectedTaxonomy !== 'ALL') ||
  23:     statusFilter !== 'ALL'
  24:   );
  25: 
  26:   const matchesAccount = (a, cat) => {
  27:     // 1. Status Filter
  28:     if (statusFilter === 'ACTIVE' && a.is_active !== 1) return false;
  29:     if (statusFilter === 'INACTIVE' && a.is_active === 1) return false;
  30: 
  31:     // 2. Category Filter
  32:     if (selectedCategory && a.category_id !== parseInt(selectedCategory)) return false;
  33: 
  34:     // 3. Report Type Filter
  35:     const repType = cat?.report_type || a.report_type;
  36:     if (selectedReportType && selectedReportType !== 'ALL' && repType !== selectedReportType) return false;
  37: 
  38:     // 4. Taxonomy Filter
  39:     if (selectedTaxonomy === '__NONE__' && a.anchor_1 && a.anchor_1.trim() !== '') return false;
  40:     if (selectedTaxonomy && selectedTaxonomy !== 'ALL' && selectedTaxonomy !== '__NONE__' && a.anchor_1 !== selectedTaxonomy) return false;
  41: 
  42:     // 5. Search Query (kode, kode_display, nama)
  43:     if (q) {
  44:       const kRaw = (a.kode || '').toLowerCase();
  45:       const kDisp = (a.kode_display || '').toLowerCase();
  46:       const nama = (a.nama || '').toLowerCase();
  47:       if (!kRaw.includes(q) && !kDisp.includes(q) && !nama.includes(q)) {
  48:         return false;
  49:       }
  50:     }
  51: 
  52:     return true;
  53:   };
  54: 
  55:   const result = [];
  56:   const sortedCategories = [...categories].sort((a, b) => (a.urutan || 0) - (b.urutan || 0));
  57: 
  58:   for (const cat of sortedCategories) {
  59:     const catAccounts = coaList.filter(a => a.category_id === cat.id);
  60: 
  61:     if (!isFiltering) {
  62:       const isExpanded = expandedCats.has(cat.id);
  63:       result.push({
  64:         _type: 'cat',
  65:         id: cat.id,
  66:         kode: cat.kode,
  67:         nama: cat.nama,
  68:         normal_balance: cat.normal_balance,
  69:         total_count: catAccounts.length,
  70:         active_count: catAccounts.filter(a => a.is_active === 1).length,
  71:         isExpanded
  72:       });
  73: 
  74:       if (isExpanded) {
  75:         if (catAccounts.length === 0) {
  76:           result.push({ _type: 'empty_cat', id: `empty-${cat.id}`, catId: cat.id });
  77:         } else {
  78:           const parents = catAccounts.filter(a => !a.parent_id).sort((a, b) => a.kode.localeCompare(b.kode));
  79:           for (const parent of parents) {
  80:             result.push({ _type: 'parent', ...parent });
  81:             const children = catAccounts.filter(a => a.parent_id === parent.id).sort((a, b) => a.kode.localeCompare(b.kode));
  82:             for (const child of children) {
  83:               result.push({ _type: 'child', ...child });
  84:             }
  85:           }
  86:         }
  87:       }
  88:     } else {
  89:       // Filtering active
  90:       const directlyMatched = new Set(catAccounts.filter(a => matchesAccount(a, cat)).map(a => a.id));
  91: 
  92:       // Hierarchy inclusion: if child matches, include its parent as context
  93:       const includedParentIds = new Set();
  94:       for (const a of catAccounts) {
  95:         if (directlyMatched.has(a.id) && a.parent_id) {
  96:           includedParentIds.add(a.parent_id);
  97:         }
  98:       }
  99: 
 100:       // If parent directly matched, also include its children that match statusFilter
 101:       for (const a of catAccounts) {
 102:         if (a.parent_id && directlyMatched.has(a.parent_id)) {
 103:           if (statusFilter === 'ALL' || (statusFilter === 'ACTIVE' && a.is_active === 1) || (statusFilter === 'INACTIVE' && a.is_active === 0)) {
 104:             directlyMatched.add(a.id);
 105:           }
 106:         }
 107:       }
 108: 
 109:       const visibleAccounts = catAccounts.filter(a => directlyMatched.has(a.id) || includedParentIds.has(a.id));
 110: 
 111:       if (visibleAccounts.length > 0) {
 112:         const isExpanded = true; // Auto-expand when matching accounts exist
 113:         result.push({
 114:           _type: 'cat',
 115:           id: cat.id,
 116:           kode: cat.kode,
 117:           nama: cat.nama,
 118:           normal_balance: cat.normal_balance,
 119:           total_count: catAccounts.length,
 120:           matched_count: directlyMatched.size,
 121:           active_count: visibleAccounts.filter(a => a.is_active === 1).length,
 122:           isExpanded,
 123:         });
 124: 
 125:         const parents = visibleAccounts.filter(a => !a.parent_id).sort((a, b) => a.kode.localeCompare(b.kode));
 126:         for (const parent of parents) {
 127:           result.push({ _type: 'parent', ...parent });
 128:           const children = visibleAccounts.filter(a => a.parent_id === parent.id).sort((a, b) => a.kode.localeCompare(b.kode));
 129:           for (const child of children) {
 130:             result.push({ _type: 'child', ...child });
 131:           }
 132:         }
 133:       }
 134:     }
 135:   }
 136:   return result;
 137: }
```

### 4.3. `COATable` (Baris 325–508)
```javascript
 325: function COATable({ rows, loading, onEdit, onVoid, onReactivate, voidCheckingKode, onToggleCategory, canEdit = true, canDelete = true }) {
 326:   if (loading) {
 327:     return (
 328:       <div className="space-y-2 mt-4">
 329:         {[1,2,3,4,5].map(i => (
 330:           <div key={i} className="animate-pulse bg-[var(--color-border)] h-10 w-full rounded"></div>
 331:         ))}
 332:       </div>
 333:     );
 334:   }
 335: 
 336:   if (!rows || rows.length === 0) {
 337:     return <div className="text-center p-12 text-[var(--color-muted)]">Tidak ada data akun yang cocok dengan filter</div>;
 338:   }
 339: 
 340:   return (
 341:     <div className="w-full overflow-x-auto">
 342:       <table className="w-full text-sm text-left border-collapse">
 343:         <thead>
 344:           <tr className="bg-[var(--color-bg)] border-b border-[var(--color-border)]">
 345:             <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs">Kode</th>
 346:             <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs">Nama Akun</th>
 347:             <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs">Arah</th>
 348:             <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center">Kontra</th>
 349:             <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center">Jurnal</th>
 350:             <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center">Aktif</th>
 351:             <th className="py-3 px-4 font-semibold text-[var(--color-muted)] uppercase tracking-wider text-xs text-center w-[160px]">Aksi</th>
 352:           </tr>
 353:         </thead>
 354:         <tbody className="divide-y divide-[var(--color-border)]">
 355:           {rows.map((row, idx) => {
 356:             if (row._type === 'cat') {
 357:               const count = row.matched_count !== undefined ? row.matched_count : (row.total_count ?? 0);
 358:               const isExpanded = row.isExpanded;
 359:               return (
 360:                 <tr
 361:                   key={`cat-${row.id}`}
 362:                   onClick={() => onToggleCategory && onToggleCategory(row.id)}
 363:                   className="bg-slate-50 hover:bg-slate-100/90 cursor-pointer select-none font-bold text-[var(--color-navy)] border-y border-[var(--color-border)] shadow-xs transition-colors"
 364:                   title="Klik untuk membuka / menutup kategori"
 365:                 >
 366:                   <td className="py-3 px-4" colSpan={2}>
 367:                     <div className="flex items-center gap-2.5">
 368:                       <span className={`inline-block transition-transform duration-200 text-xs text-[var(--color-navy)] ${isExpanded ? 'rotate-90' : ''}`}>
 369:                         ▶
 370:                       </span>
 371:                       <code className="font-mono text-xs bg-white px-2 py-0.5 rounded border border-[var(--color-border)] font-bold text-[var(--color-navy)] shadow-xs">
 372:                         {row.kode}
 373:                       </code>
 374:                       <span className="text-sm font-bold text-[var(--color-navy)]">{row.nama}</span>
 375:                       <span className="text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-blue-50 border border-blue-200 text-blue-700 shadow-xs">
 376:                         {count} akun
 377:                       </span>
 378:                     </div>
 379:                   </td>
 380:                   <td className="py-3 px-4">
 381:                     <span className="bg-white border border-[var(--color-border)] text-[var(--color-text)] rounded px-2 py-0.5 text-[11px] shadow-xs font-semibold">
 382:                       {row.normal_balance === 'D' ? 'Debet (D)' : 'Kredit (K)'}
 383:                     </span>
 384:                   </td>
 385:                   <td colSpan={3} className="py-3 px-4 text-xs text-[var(--color-muted)] font-normal italic">
 386:                     {isExpanded ? 'Daftar akun terbuka' : 'Klik baris ini untuk membuka rincian akun'}
 387:                   </td>
 388:                   <td className="py-3 px-4 text-center">
 389:                     <span className="text-xs font-semibold text-[var(--color-blue)] hover:underline bg-white px-2.5 py-1 rounded border border-[var(--color-blue)]/30 shadow-xs">
 390:                       {isExpanded ? 'Tutup ▲' : 'Buka ▼'}
 391:                     </span>
 392:                   </td>
 393:                 </tr>
 394:               );
 395:             }
 396:             if (row._type === 'empty_cat') {
 397:               return (
 398:                 <tr key={row.id} className="bg-[var(--color-bg)]/40 italic text-xs text-[var(--color-muted)]">
 399:                   <td colSpan={7} className="py-3 px-8 text-left">
 400:                     (Tidak ada akun di bawah kategori ini)
 401:                   </td>
 402:                 </tr>
 403:               );
 404:             }
 405:             const isParent = row._type === 'parent';
 406:             const isActive = row.is_active !== 0;
 407:             return (
 408:               <tr key={idx} className={`group hover:bg-[var(--color-bg)] transition-all duration-200 ${!isActive ? 'text-[var(--color-muted)] italic opacity-60' : 'text-[var(--color-text)]'}`}>
 409:                 <td className="py-3 px-4" style={{paddingLeft: isParent ? '24px' : '56px'}}>
 410:                   <div className="flex items-center gap-2">
 411:                     {isParent ? (
 412:                       <span className="w-1.5 h-1.5 rounded-full bg-[var(--color-navy)]/40"></span>
 413:                     ) : (
 414:                       <span className="w-3 border-b-2 border-[var(--color-border)] ml-1 mr-1"></span>
 415:                     )}
 416:                     <code className="font-mono text-[13px] bg-white px-2 py-1 rounded-md border border-[var(--color-border)] shadow-sm text-[var(--color-navy)] group-hover:border-[var(--color-blue)]/30 transition-colors">{row.kode_display ?? row.kode}</code>
 417:                   </div>
 418:                 </td>
 419:                 <td className="py-3 px-4">
 420:                   <div className="flex items-center gap-2 flex-wrap">
 421:                     <span className={isParent ? 'font-semibold text-[var(--color-navy)]' : ''}>{row.nama}</span>
 422:                     {row.anchor_1 && TAXONOMY_OPTIONS[row.anchor_1] && (
 423:                       <span
 424:                         className={`text-[10px] px-2 py-0.5 rounded border font-medium shadow-xs ${TAXONOMY_OPTIONS[row.anchor_1].badgeColor}`}
 425:                         title={`Peran Taksonomi: ${TAXONOMY_OPTIONS[row.anchor_1].label} (${row.anchor_1})`}
 426:                       >
 427:                         {TAXONOMY_OPTIONS[row.anchor_1].badge}
 428:                       </span>
 429:                     )}
 430:                     {!isActive && (
 431:                       <span className="text-[10px] px-2 py-0.5 border border-dashed border-[var(--color-muted)] text-[var(--color-muted)] rounded-full uppercase tracking-wider font-bold">
 432:                         Void
 433:                       </span>
 434:                     )}
 435:                   </div>
 436:                 </td>
 437:                 <td className="py-3 px-4"><span className="bg-white border border-[var(--color-border)] rounded px-2 py-0.5 text-[11px] text-[var(--color-text)] shadow-sm font-medium">{row.normal_balance}</span></td>
 438:                 <td className="py-3 px-4 text-center">
 439:                   {row.is_contra === 1 ? (
 440:                     <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-orange-100 text-orange-600 font-bold text-xs shadow-sm ring-1 ring-orange-200" title="Akun Kontra">K</span>
 441:                   ) : ''}
 442:                 </td>
 443:                 <td className="py-3 px-4 text-center">
 444:                   {row.has_journal === 1 ? (
 445:                     <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-blue-100 text-blue-700 font-extrabold text-xs shadow-sm ring-1 ring-blue-300" title="Sudah Berjalan (Ada Riwayat Transaksi Jurnal)">J</span>
 446:                   ) : ''}
 447:                 </td>
 448:                 <td className="py-3 px-4 text-center">
 449:                   {row.is_active === 1 ? (
 450:                     <span className="inline-block w-2.5 h-2.5 rounded-full bg-[var(--color-green)] shadow-[0_0_8px_var(--color-green)]" title="Aktif"></span>
 451:                   ) : (
 452:                     <span className="inline-block w-2.5 h-2.5 rounded-full bg-[var(--color-muted)]" title="Tidak Aktif"></span>
 453:                   )}
 454:                 </td>
 455:                 <td className="py-2.5 px-4">
 456:                   <div className="flex gap-1 justify-center items-center">
 457:                     {row.is_active === 1 ? (
 458:                       <>
 459:                         {canEdit && (
 460:                           <Button variant="secondary" size="sm" onClick={() => onEdit(row)}>Edit</Button>
 461:                         )}
 462:                         {canDelete && (
 463:                           <Button
 464:                             variant="secondary"
 465:                             size="sm"
 466:                             className="text-[var(--color-red)] hover:text-red-700 hover:border-red-300"
 467:                             onClick={() => onVoid(row)}
 468:                             loading={voidCheckingKode === row.kode}
 469:                           >
 470:                             Nonaktif / Hapus
 471:                           </Button>
 472:                         )}
 473:                       </>
 474:                     ) : (
 475:                       <>
 476:                         {canEdit && (
 477:                           <Button
 478:                             variant="secondary"
 479:                             size="sm"
 480:                             className="text-[var(--color-green)] hover:text-green-700 hover:border-green-300"
 481:                             onClick={() => onReactivate(row)}
 482:                           >
 483:                             Aktifkan
 484:                           </Button>
 485:                         )}
 486:                         {canDelete && (
 487:                           <Button
 488:                             variant="secondary"
 489:                             size="sm"
 490:                             className="text-[var(--color-red)] hover:text-red-700 hover:border-red-300"
 491:                             onClick={() => onVoid(row)}
 492:                             loading={voidCheckingKode === row.kode}
 493:                           >
 494:                             Hapus
 495:                           </Button>
 496:                         )}
 497:                       </>
 498:                     )}
 499:                   </div>
 500:                 </td>
 501:               </tr>
 502:             );
 503:           })}
 504:         </tbody>
 505:       </table>
 506:     </div>
 507:   );
 508: }
```

### 4.4. `COAPage` RBAC Hook, State Filter, & Action Handlers (Baris 510–805)
```javascript
 510: export default function COAPage() {
 511:   const { toast } = useToast();
 512:   const { user } = useAuth();
 513: 
 514:   // RBAC Gating
 515:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
 516:   const effPerms = user?.effective_permissions;
 517: 
 518:   const hasPerm = useCallback(
 519:     (action) => {
 520:       if (isReserved || effPerms === '*') return true;
 521:       if (!effPerms || typeof effPerms !== 'object') return false;
 522:       const coaActions = effPerms.coa;
 523:       return Array.isArray(coaActions) && coaActions.includes(action);
 524:     },
 525:     [isReserved, effPerms]
 526:   );
 527: 
 528:   const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
 529:   const canEdit = useMemo(() => hasPerm('edit'), [hasPerm]);
 530:   const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);
 531: 
 532:   // Master data state
 533:   const [coaList, setCoaList] = useState([]);
 534:   const [categories, setCategories] = useState([]);
 535:   const [format, setFormat] = useState(null);
 536:   const [loading, setLoading] = useState(true);
 537:   const [error, setError] = useState(null);
 538: 
 539:   // Search & Filter state
 540:   const [searchQuery, setSearchQuery] = useState('');
 541:   const [selectedCategory, setSelectedCategory] = useState('');
 542:   const [selectedReportType, setSelectedReportType] = useState('');
 543:   const [selectedTaxonomy, setSelectedTaxonomy] = useState('');
 544:   const [statusFilter, setStatusFilter] = useState('ALL'); // 'ALL' | 'ACTIVE' | 'INACTIVE'
 545:   const [expandedCats, setExpandedCats] = useState(new Set());
 546: 
 547:   const handleToggleCategory = (catId) => {
 548:     setExpandedCats(prev => {
 549:       const next = new Set(prev);
 550:       if (next.has(catId)) {
 551:         next.delete(catId);
 552:       } else {
 553:         next.add(catId);
 554:       }
 555:       return next;
 556:     });
 557:   };
 558: 
 559:   const allCategoryIds = categories.map(c => c.id);
 560:   const isAllExpanded = categories.length > 0 && allCategoryIds.every(id => expandedCats.has(id));
 561: 
 562:   const handleToggleAllCategories = () => {
 563:     if (isAllExpanded) {
 564:       setExpandedCats(new Set());
 565:     } else {
 566:       setExpandedCats(new Set(allCategoryIds));
 567:     }
 568:   };
 569: 
 570:   const isFilterActive = useMemo(() => {
 571:     return Boolean(
 572:       searchQuery.trim() ||
 573:       selectedCategory ||
 574:       selectedReportType ||
 575:       selectedTaxonomy ||
 576:       statusFilter !== 'ALL'
 577:     );
 578:   }, [searchQuery, selectedCategory, selectedReportType, selectedTaxonomy, statusFilter]);
 579: 
 580:   const handleResetFilter = () => {
 581:     setSearchQuery('');
 582:     setSelectedCategory('');
 583:     setSelectedReportType('');
 584:     setSelectedTaxonomy('');
 585:     setStatusFilter('ALL');
 586:   };
 587: 
 588:   const [showAdd, setShowAdd] = useState(false);
 589:   const [addForm, setAddForm] = useState({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
 590:   const [addLoading, setAddLoading] = useState(false);
 591:   const [addError, setAddError] = useState(null);
 592: 
 593:   const [showEdit, setShowEdit] = useState(false);
 594:   const [editTarget, setEditTarget] = useState(null);
 595:   const [editLoading, setEditLoading] = useState(false);
 596:   const [editError, setEditError] = useState(null);
 597: 
 598:   // Action / Deactivation / Hard Delete Modal State
 599:   const [actionTarget, setActionTarget] = useState(null);
 600:   const [actionPrecheck, setActionPrecheck] = useState(null);
 601:   const [actionCheckingKode, setActionCheckingKode] = useState(null);
 602:   const [showActionModal, setShowActionModal] = useState(false);
 603:   const [actionSubmitting, setActionSubmitting] = useState(false);
 604: 
 605:   // Reactivate Modal State
 606:   const [reactivateTarget, setReactivateTarget] = useState(null);
 607:   const [showReactivateModal, setShowReactivateModal] = useState(false);
 608:   const [reactivateSubmitting, setReactivateSubmitting] = useState(false);
 609: 
 610:   const loadData = () => {
 611:     setLoading(true);
 612:     setError(null);
 613:     Promise.all([getCoaList({ include_inactive: true }), getCoaCategories(), getCoaFormat()])
 614:       .then(([coaRes, catRes, fmtRes]) => {
 615:         setCoaList(coaRes || []);
 616:         setCategories(catRes || []);
 617:         if (catRes && catRes.length > 0) {
 618:           setExpandedCats(prev => prev.size === 0 ? new Set(catRes.map(c => c.id)) : prev);
 619:         }
 620:         if (!fmtRes || !fmtRes.category_length) {
 621:           setFormat({ category_length: 0, parent_length: 0, child_length: 0 });
 622:         } else {
 623:           setFormat(fmtRes);
 624:         }
 625:       })
 626:       .catch(err => {
 627:         setError('Gagal memuat data: ' + err.message);
 628:       })
 629:       .finally(() => setLoading(false));
 630:   };
 631: 
 632:   useEffect(() => {
 633:     const timer = window.setTimeout(loadData, 0);
 634:     return () => window.clearTimeout(timer);
 635:   }, []);
 636: 
 637:   const editTargetKode = editTarget?.kode;
 638: 
 639:   useEffect(() => {
 640:     if (showEdit && editTargetKode) {
 641:        const kode = editTargetKode;
 642:        const timer = window.setTimeout(() => {
 643:          setEditError(null);
 644:          setEditLoading(true);
 645:          getCoaInfo(kode)
 646:            .then(res => {
 647:              setEditTarget(prev => ({
 648:                ...prev,
 649:                is_contra: res.coa.is_contra === 1,
 650:                _kode: res.coa.kode_display || res.coa.kode,
 651:                nama: res.coa.nama,
 652:                keterangan: res.coa.keterangan || '',
 653:                anchor_1: res.coa.anchor_1 || '',
 654:                category_id: res.coa.category_id,
 655:                tx_total: res.tx_total ?? 0,
 656:                used_in_settings: res.used_in_settings || [],
 657:              }));
 658:            })
 659:            .catch(err => setEditError('Gagal memuat detail akun: ' + err.message))
 660:            .finally(() => setEditLoading(false));
 661:        }, 0);
 662:        return () => window.clearTimeout(timer);
 663:     }
 664:   }, [showEdit, editTargetKode]);
 665: 
 666:   const handleAddSubmit = async () => {
 667:     setAddError(null);
 668:     if (!addForm.category_id) return setAddError("Kategori wajib dipilih");
 669:     if (!addForm.kodePart) return setAddError("Kode Baru wajib diisi");
 670:     if (!addForm.nama) return setAddError("Nama Akun wajib diisi");
 671: 
 672:     const catLen = format.category_length;
 673:     const parentLen = format.parent_length;
 674:     const selectedCat = categories.find(c => c.id === parseInt(addForm.category_id));
 675:     const selectedParent = addForm.parent_id ? coaList.find(a => a.id === parseInt(addForm.parent_id)) : null;
 676: 
 677:     let category, parent, child, parent_id;
 678:     if (selectedParent) {
 679:       category = selectedParent.kode.slice(0, catLen);
 680:       parent   = selectedParent.kode.slice(catLen, catLen + parentLen);
 681:       child    = addForm.kodePart.padStart(format.child_length, '0');
 682:       parent_id = selectedParent.id;
 683:     } else {
 684:       category  = selectedCat.kode;
 685:       parent    = addForm.kodePart.padStart(format.parent_length, '0');
 686:       child     = '';
 687:       parent_id = null;
 688:     }
 689: 
 690:     const payload = {
 691:       category,
 692:       parent,
 693:       child,
 694:       nama: addForm.nama,
 695:       category_id: parseInt(addForm.category_id),
 696:       parent_id,
 697:       is_contra: addForm.is_contra ? 1 : 0,
 698:       keterangan: addForm.keterangan || '',
 699:       anchor_1: addForm.anchor_1 || null
 700:     };
 701: 
 702:     try {
 703:       setAddLoading(true);
 704:       await createCoa(payload);
 705:       setShowAdd(false);
 706:       setAddForm({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
 707:       toast('Akun berhasil ditambahkan', 'success');
 708:       if (selectedCat) {
 709:         setExpandedCats(prev => new Set(prev).add(selectedCat.id));
 710:       }
 711:       loadData();
 712:     } catch (err) {
 713:       setAddError(err.message || 'Gagal menambahkan akun');
 714:     } finally {
 715:       setAddLoading(false);
 716:     }
 717:   };
 718: 
 719:   const handleEditSubmit = async () => {
 720:     setEditError(null);
 721:     if (!editTarget.nama) return setEditError("Nama Akun wajib diisi");
 722:     try {
 723:       setEditLoading(true);
 724:       await updateCoa(editTarget.kode, {
 725:         nama: editTarget.nama,
 726:         is_contra: editTarget.is_contra ? 1 : 0,
 727:         keterangan: editTarget.keterangan || '',
 728:         anchor_1: editTarget.anchor_1 || null
 729:       });
 730:       setShowEdit(false);
 731:       toast('Akun berhasil diperbarui', 'success');
 732:       loadData();
 733:     } catch(err) {
 734:       setEditError(err.response?.data?.detail || err.detail || err.message || 'Gagal memperbarui akun');
 735:     } finally {
 736:       setEditLoading(false);
 737:     }
 738:   };
 739: 
 740:   const handleAction = async (row) => {
 741:     setActionCheckingKode(row.kode);
 742:     try {
 743:       const check = await getCoaPrecheck(row.kode);
 744:       setActionTarget(row);
 745:       setActionPrecheck(check);
 746:       setShowActionModal(true);
 747:     } catch (e) {
 748:       toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal memeriksa status akun.', 'error');
 749:     } finally {
 750:       setActionCheckingKode(null);
 751:     }
 752:   };
 753: 
 754:   const handleConfirmDeactivate = async () => {
 755:     if (!actionTarget) return;
 756:     try {
 757:       setActionSubmitting(true);
 758:       await deleteCoa(actionTarget.kode);
 759:       toast(`Akun ${actionTarget.kode_display ?? actionTarget.kode} berhasil dinonaktifkan.`, 'success');
 760:       setShowActionModal(false);
 761:       setActionTarget(null);
 762:       setActionPrecheck(null);
 763:       loadData();
 764:     } catch (e) {
 765:       toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal menonaktifkan akun.', 'error');
 766:     } finally {
 767:       setActionSubmitting(false);
 768:     }
 769:   };
 770: 
 771:   const handleConfirmHardDelete = async () => {
 772:     if (!actionTarget) return;
 773:     const isConfirmed = window.confirm(
 774:       `PERINGATAN: Apakah Anda yakin ingin MENGHAPUS PERMANEN akun ${actionTarget.kode_display ?? actionTarget.kode} (${actionTarget.nama}) dari database?\n\nTindakan ini menghapus fisik baris akun secara permanen dan tidak dapat dibatalkan.`
 775:     );
 776:     if (!isConfirmed) return;
 777: 
 778:     try {
 779:       setActionSubmitting(true);
 780:       await hardDeleteCoa(actionTarget.kode);
 781:       toast(`Akun ${actionTarget.kode_display ?? actionTarget.kode} berhasil dihapus permanen dari database.`, 'success');
 782:       setShowActionModal(false);
 783:       setActionTarget(null);
 784:       setActionPrecheck(null);
 785:       loadData();
 786:     } catch (e) {
 787:       toast(e?.response?.data?.detail || e?.detail || e?.message || 'Gagal menghapus permanen akun.', 'error');
 788:     } finally {
 789:       setActionSubmitting(false);
 790:     }
 791:   };
 792: 
 793:   const handleReactivate = (row) => {
 794:     setReactivateTarget(row);
 795:     setShowReactivateModal(true);
 796:   };
 797: 
 798:   const handleConfirmReactivate = async () => {
 799:     if (!reactivateTarget) return;
 800:     try {
 801:       setReactivateSubmitting(true);
 802:       await reactivateCoa(reactivateTarget.kode);
 803:       toast(`Akun ${reactivateTarget.kode_display ?? reactivateTarget.kode} berhasil diaktifkan kembali.`, 'success');
 804:       setShowReactivateModal(false);
 805:       setReactivateTarget(null);
```

### 4.5. Header, Filter Toolbar, & `<COATable>` Render (Baris 849–1020)
```javascript
 849:   return (
 850:     <div className="p-6 max-w-6xl mx-auto space-y-6">
 851:       <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
 852:         <div>
 853:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Master Bagan Akun (COA)</h1>
 854:           <p className="text-xs text-[var(--color-muted)] mt-1">
 855:             Pengelolaan struktur bagan akun standar PSAK, hierarki akun, taksonomi peran bisnis, serta guardrail integritas moneter.
 856:           </p>
 857:         </div>
 858:         <div className="flex gap-2">
 859:           <Button variant="secondary" onClick={async () => {
 860:             try {
 861:               await exportMasterDataPdf('coa');
 862:             } catch (err) {
 863:               toast(err?.message || 'Gagal mengekspor PDF', 'error');
 864:             }
 865:           }}>📄 Ekspor PDF</Button>
 866:           {canCreate && (
 867:             <Button variant="primary" onClick={() => {
 868:                 setAddError(null);
 869:                 setAddForm({ category_id: '', parent_id: '', kodePart: '', nama: '', anchor_1: '', is_contra: false, keterangan: '' });
 870:                 setShowAdd(true);
 871:             }}>+ Tambah Akun</Button>
 872:           )}
 873:         </div>
 874:       </div>
 875: 
 876:       {/* FILTER TOOLBAR */}
 877:       <Card className="p-4 bg-white border border-[var(--color-border)] shadow-xs">
 878:         <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
 879:           {/* Pencarian Kode / Nama */}
 880:           <div className="lg:col-span-2 space-y-1">
 881:             <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
 882:               Cari Akun
 883:             </label>
 884:             <div className="relative">
 885:               <input
 886:                 type="text"
 887:                 placeholder="Ketik kode atau nama akun..."
 888:                 className="w-full p-2 pl-8 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
 889:                 value={searchQuery}
 890:                 onChange={e => setSearchQuery(e.target.value)}
 891:               />
 892:               <span className="absolute left-2.5 top-2.5 text-xs text-[var(--color-muted)]">🔍</span>
 893:               {searchQuery && (
 894:                 <button
 895:                   type="button"
 896:                   onClick={() => setSearchQuery('')}
 897:                   className="absolute right-2.5 top-2 text-xs text-[var(--color-muted)] hover:text-black cursor-pointer"
 898:                 >
 899:                   ✕
 900:                 </button>
 901:               )}
 902:             </div>
 903:           </div>
 904: 
 905:           {/* Filter Kategori */}
 906:           <div className="space-y-1">
 907:             <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
 908:               Kategori
 909:             </label>
 910:             <select
 911:               className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
 912:               value={selectedCategory}
 913:               onChange={e => setSelectedCategory(e.target.value)}
 914:             >
 915:               <option value="">Semua Kategori</option>
 916:               {categories.map(c => (
 917:                 <option key={c.id} value={c.id}>
 918:                   {c.kode} — {c.nama}
 919:                 </option>
 920:               ))}
 921:             </select>
 922:           </div>
 923: 
 924:           {/* Filter Laporan Keuangan */}
 925:           <div className="space-y-1">
 926:             <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
 927:               Laporan
 928:             </label>
 929:             <select
 930:               className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
 931:               value={selectedReportType}
 932:               onChange={e => setSelectedReportType(e.target.value)}
 933:             >
 934:               <option value="">Semua Laporan</option>
 935:               <option value="BS">Neraca (BS)</option>
 936:               <option value="PL">Laba Rugi (PL)</option>
 937:             </select>
 938:           </div>
 939: 
 940:           {/* Filter Status */}
 941:           <div className="space-y-1">
 942:             <label className="text-[11px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
 943:               Status
 944:             </label>
 945:             <select
 946:               className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none"
 947:               value={statusFilter}
 948:               onChange={e => setStatusFilter(e.target.value)}
 949:             >
 950:               <option value="ALL">Semua Status</option>
 951:               <option value="ACTIVE">Hanya Aktif</option>
 952:               <option value="INACTIVE">Hanya Tidak Aktif (Void)</option>
 953:             </select>
 954:           </div>
 955:         </div>
 956: 
 957:         {/* Baris Kedua: Taksonomi & Kontrol Toolbar */}
 958:         <div className="mt-3 pt-3 border-t border-[var(--color-border)] flex flex-wrap items-center justify-between gap-3 text-xs">
 959:           <div className="flex items-center gap-3 flex-wrap">
 960:             <div className="flex items-center gap-2">
 961:               <span className="font-bold text-[var(--color-muted)] uppercase text-[11px]">Taksonomi:</span>
 962:               <select
 963:                 className="p-1.5 border border-[var(--color-border)] rounded text-xs bg-white focus:border-[var(--color-blue)] focus:outline-none"
 964:                 value={selectedTaxonomy}
 965:                 onChange={e => setSelectedTaxonomy(e.target.value)}
 966:               >
 967:                 <option value="">Semua Taksonomi Peran</option>
 968:                 <option value="__NONE__">Tanpa Taksonomi</option>
 969:                 {Object.entries(TAXONOMY_OPTIONS).map(([k, opt]) => (
 970:                   <option key={k} value={k}>
 971:                     {opt.label} ({opt.badge})
 972:                   </option>
 973:                 ))}
 974:               </select>
 975:             </div>
 976: 
 977:             {isFilterActive && (
 978:               <button
 979:                 type="button"
 980:                 onClick={handleResetFilter}
 981:                 className="px-2.5 py-1 text-xs font-semibold rounded border border-red-200 bg-red-50 text-red-700 hover:bg-red-100 transition-colors cursor-pointer"
 982:               >
 983:                 ✕ Reset Filter
 984:               </button>
 985:             )}
 986: 
 987:             <span className="text-[var(--color-muted)]">
 988:               Menampilkan <strong>{displayedAccountCount}</strong> dari {coaList.length} akun
 989:             </span>
 990:           </div>
 991: 
 992:           <div className="flex items-center gap-2">
 993:             <button
 994:               type="button"
 995:               onClick={handleToggleAllCategories}
 996:               className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold rounded-md border border-[var(--color-border)] bg-white hover:bg-[var(--color-bg)] text-[var(--color-navy)] shadow-xs transition-colors cursor-pointer"
 997:               title={isAllExpanded ? "Tutup seluruh kategori" : "Buka seluruh kategori"}
 998:             >
 999:               <span className="text-[10px]">{isAllExpanded ? '▲' : '▼'}</span>
1000:               <span>{isAllExpanded ? 'Tutup Semua Kategori' : 'Buka Semua Kategori'}</span>
1001:             </button>
1002:           </div>
1003:         </div>
1004:       </Card>
1005: 
1006:       {error && <div className="p-3 bg-red-50 text-[var(--color-red)] border border-red-200 rounded-md text-sm">{error}</div>}
1007: 
1008:       <Card padding="none">
1009:         <COATable
1010:           rows={displayRows}
1011:           loading={loading}
1012:           onEdit={(row) => { setEditTarget(row); setShowEdit(true); }}
1013:           onVoid={(row) => handleAction(row)}
1014:           onReactivate={(row) => handleReactivate(row)}
1015:           voidCheckingKode={actionCheckingKode}
1016:           onToggleCategory={handleToggleCategory}
1017:           canEdit={canEdit}
1018:           canDelete={canDelete}
1019:         />
1020:       </Card>
```

### 4.6. Handler `onChange` Induk Akun di Modal Tambah (`nextAnchor = ''`) (Baris 1061–1100)
```javascript
1061: 
1062:           <div className="space-y-1">
1063:             <label className="text-xs font-bold text-[var(--color-muted)] uppercase tracking-wider">Induk Akun (Parent)</label>
1064:             <select
1065:               className="w-full p-2 border border-[var(--color-border)] rounded text-[13px] bg-white focus:border-[var(--color-blue)] focus:outline-none disabled:bg-[var(--color-bg)] disabled:opacity-70"
1066:               value={addForm.parent_id}
1067:               onChange={e => {
1068:                 const pId = e.target.value;
1069:                 const numCat = parseInt(addForm.category_id);
1070:                 const allowed = TAXONOMY_BY_CATEGORY[numCat] || [];
1071:                 let nextAnchor;
1072:                 if (pId) {
1073:                   const pObj = coaList.find(a => a.id === parseInt(pId));
1074:                   if (pObj && pObj.anchor_1 && pObj.anchor_1 !== 'ROLE_HEADER' && allowed.includes(pObj.anchor_1)) {
1075:                     nextAnchor = pObj.anchor_1;
1076:                   } else {
1077:                     // Cari saudara (sibling) di bawah parent yang sama yang sudah memiliki taksonomi sah
1078:                     const siblings = coaList.filter(a => a.parent_id === parseInt(pId) && a.is_active === 1 && a.anchor_1 && a.anchor_1 !== 'ROLE_HEADER');
1079:                     const matchingSibling = siblings.find(s => allowed.includes(s.anchor_1));
1080:                     if (matchingSibling) {
1081:                       nextAnchor = matchingSibling.anchor_1;
1082:                     } else {
1083:                       nextAnchor = '';
1084:                     }
1085:                   }
1086:                 } else {
1087:                   nextAnchor = allowed.includes('ROLE_HEADER') ? 'ROLE_HEADER' : (allowed[0] || '');
1088:                 }
1089:                 setAddForm({
1090:                   ...addForm,
1091:                   parent_id: pId,
1092:                   kodePart: '',
1093:                   anchor_1: nextAnchor
1094:                 });
1095:               }}
1096:               disabled={!addForm.category_id}
1097:             >
1098:               <option value="">— Buat sebagai akun induk —</option>
1099:               {validParents.map(p => <option key={p.id} value={p.id}>{p.kode_display || p.kode} — {p.nama}</option>)}
1100:             </select>
```

### 4.7. Action Modal Terpadu (Nonaktifkan vs Hapus Permanen) (Baris 1317–1444)
```javascript
1317:       {/* Action Modal (Nonaktifkan vs Hapus Permanen) */}
1318:       <Modal
1319:         isOpen={showActionModal}
1320:         onClose={() => !actionSubmitting && setShowActionModal(false)}
1321:         title={actionTarget?.is_active === 1 ? "Kelola Akun COA (Nonaktifkan / Hapus)" : "Kelola Akun COA (Hapus Permanen)"}
1322:         size="md"
1323:         footer={
1324:           <Button variant="ghost" onClick={() => setShowActionModal(false)} disabled={actionSubmitting}>
1325:             Tutup
1326:           </Button>
1327:         }
1328:       >
1329:         {actionTarget && (
1330:           <div className="space-y-4 pt-1 pb-1">
1331:             <div className="p-3 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md space-y-1">
1332:               <div className="flex items-center justify-between">
1333:                 <span className="font-mono text-xs font-semibold text-[var(--color-navy)]">
1334:                   {actionTarget.kode_display ?? actionTarget.kode}
1335:                 </span>
1336:                 <span className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${actionTarget.is_active === 1 ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}>
1337:                   {actionTarget.is_active === 1 ? 'Status: Aktif' : 'Status: Tidak Aktif (Void)'}
1338:                 </span>
1339:               </div>
1340:               <div className="text-sm font-semibold text-[var(--color-text)]">
1341:                 {actionTarget.nama}
1342:               </div>
1343:             </div>
1344: 
1345:             {/* OPSI 1: NONAKTIFKAN AKUN (hanya jika akun masih aktif) */}
1346:             {actionTarget.is_active === 1 && (
1347:               <div className="p-3 bg-amber-50/70 border border-amber-200 rounded-md space-y-2">
1348:                 <div className="flex items-center justify-between">
1349:                   <span className="font-bold text-xs text-amber-900">
1350:                     Opsi 1: Nonaktifkan Akun (Soft Deactivate)
1351:                   </span>
1352:                   {actionPrecheck?.can_deactivate ? (
1353:                     <span className="text-[10px] font-semibold text-green-700 bg-green-50 border border-green-200 px-2 py-0.5 rounded">
1354:                       Dapat Dinonaktifkan
1355:                     </span>
1356:                   ) : (
1357:                     <span className="text-[10px] font-semibold text-red-700 bg-red-50 border border-red-200 px-2 py-0.5 rounded">
1358:                       Terhalang
1359:                     </span>
1360:                   )}
1361:                 </div>
1362:                 <p className="text-xs text-amber-800">
1363:                   Akun yang dinonaktifkan tidak akan muncul pada pilihan transaksi baru, namun seluruh data historis jurnal dan saldo tetap terjaga secara utuh. Akun dapat diaktifkan kembali sewaktu-waktu.
1364:                 </p>
1365:                 {actionPrecheck?.impact?.tx_count > 0 && (
1366:                   <div className="text-[11px] text-blue-800 bg-blue-50/70 p-2 rounded border border-blue-200">
1367:                     ℹ️ Akun memiliki <strong>{actionPrecheck.impact.tx_count}</strong> baris transaksi historis. Penonaktifan akun aman dan sesuai PSAK.
1368:                   </div>
1369:                 )}
1370:                 {!actionPrecheck?.can_deactivate && actionPrecheck?.deactivate_reasons?.length > 0 && (
1371:                   <div className="text-[11px] text-red-800 bg-red-50 p-2 rounded border border-red-200 space-y-1">
1372:                     <div className="font-bold">Penonaktifan terhalang oleh referensi aktif berikut:</div>
1373:                     <ul className="list-disc list-inside space-y-0.5 pl-1">
1374:                       {actionPrecheck.deactivate_reasons.map((b, i) => (
1375:                         <li key={i}>{b}</li>
1376:                       ))}
1377:                     </ul>
1378:                   </div>
1379:                 )}
1380:                 {canDelete && (
1381:                   <div className="pt-1">
1382:                     <Button
1383:                       variant="secondary"
1384:                       size="sm"
1385:                       disabled={!actionPrecheck?.can_deactivate || actionSubmitting}
1386:                       onClick={handleConfirmDeactivate}
1387:                       loading={actionSubmitting}
1388:                       className="w-full text-amber-800 border-amber-300 hover:bg-amber-100 font-semibold"
1389:                     >
1390:                       Nonaktifkan Akun Ini
1391:                     </Button>
1392:                   </div>
1393:                 )}
1394:               </div>
1395:             )}
1396: 
1397:             {/* OPSI 2: HAPUS PERMANEN (HARD DELETE) */}
1398:             <div className="p-3 bg-red-50/50 border border-red-200 rounded-md space-y-2">
1399:               <div className="flex items-center justify-between">
1400:                 <span className="font-bold text-xs text-red-900">
1401:                   {actionTarget.is_active === 1 ? 'Opsi 2: Hapus Permanen (Zero-Trace)' : 'Hapus Permanen (Zero-Trace)'}
1402:                 </span>
1403:                 {actionPrecheck?.can_hard_delete ? (
1404:                   <span className="text-[10px] font-semibold text-green-700 bg-green-50 border border-green-200 px-2 py-0.5 rounded">
1405:                     Memenuhi Syarat (0 Jejak)
1406:                   </span>
1407:                 ) : (
1408:                   <span className="text-[10px] font-semibold text-red-700 bg-red-50 border border-red-200 px-2 py-0.5 rounded">
1409:                     Terkunci Referensi
1410:                   </span>
1411:                 )}
1412:               </div>
1413:               <p className="text-xs text-red-800">
1414:                 Hapus permanen menghapus baris akun secara fisik dari database. Sesuai standar PSAK, tindakan ini <strong>HANYA</strong> diizinkan jika akun 100% bersih tanpa riwayat transaksi, saldo awal, maupun referensi master apa pun.
1415:               </p>
1416:               {!actionPrecheck?.can_hard_delete && actionPrecheck?.hard_delete_reasons?.length > 0 && (
1417:                 <div className="text-[11px] text-red-900 bg-red-100/70 p-2 rounded border border-red-200 space-y-1">
1418:                   <div className="font-bold">Akun tidak dapat dihapus permanen karena masih terdaftar pada:</div>
1419:                   <ul className="list-disc list-inside space-y-0.5 pl-1 max-h-36 overflow-y-auto">
1420:                     {actionPrecheck.hard_delete_reasons.map((b, i) => (
1421:                       <li key={i}>{b}</li>
1422:                     ))}
1423:                   </ul>
1424:                 </div>
1425:               )}
1426:               {canDelete && (
1427:                 <div className="pt-1">
1428:                   <Button
1429:                     variant="danger"
1430:                     size="sm"
1431:                     disabled={!actionPrecheck?.can_hard_delete || actionSubmitting}
1432:                     onClick={handleConfirmHardDelete}
1433:                     loading={actionSubmitting}
1434:                     className="w-full bg-red-600 hover:bg-red-700 text-white font-semibold"
1435:                   >
1436:                     Hapus Permanen dari Database
1437:                   </Button>
1438:                 </div>
1439:               )}
1440:             </div>
1441:           </div>
1442:         )}
1443:       </Modal>
1444: 
```

## BAGIAN 5: KODE NYATA UTUH `tests/test_t16_master_coa.py`

```python
   1: import os
   2: import shutil
   3: import sqlite3
   4: import pytest
   5: from fastapi import Depends, FastAPI
   6: from fastapi.responses import JSONResponse
   7: from fastapi.testclient import TestClient
   8: 
   9: import core.database as core_database
  10: import routes.misc_api as misc_api
  11: from core.auth import get_current_user, is_csrf_violation, require_module
  12: from core.auth_login import create_token, hash_password
  13: from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
  14: from core.permissions import ensure_default_templates
  15: from migrations.runner import _create_database, _seed_data
  16: from routes import AUTH_ROUTER, GL_ROUTERS
  17: 
  18: 
  19: def _build_template_db(db_file: str) -> None:
  20:     conn = sqlite3.connect(db_file)
  21:     conn.row_factory = None
  22:     adapter = _SQLiteAdapter(conn)
  23:     _create_database(adapter)
  24:     _seed_data(adapter)
  25: 
  26:     adapter.execute(
  27:         "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
  28:         (10000, "PST", "Kantor Pusat Test", 1),
  29:     )
  30:     adapter.execute(
  31:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10000')"
  32:     )
  33:     adapter.execute(
  34:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10000')"
  35:     )
  36:     adapter.execute(
  37:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', 'test-secret-t16-key-0123456789abcdef')"
  38:     )
  39: 
  40:     ensure_default_templates(adapter)
  41: 
  42:     # COA Category & Master Prerequisites
  43:     adapter.execute(
  44:         "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
  45:         "VALUES (101, 'AST', 'Aset Uji', 'D', 'BS', 1, 1, 10000)"
  46:     )
  47:     cat_id = adapter.execute("SELECT id FROM coa_categories WHERE kode='AST'").fetchone()["id"]
  48: 
  49:     adapter.execute(
  50:         "INSERT OR IGNORE INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES ('CC-T16', 'Proyek Uji', 'Aktif', 1, 10000)"
  51:     )
  52:     adapter.execute(
  53:         "INSERT OR IGNORE INTO vendors (kode, nama, is_active, branch_id) VALUES ('VND-T16', 'Vendor Uji', 1, 10000)"
  54:     )
  55:     adapter.execute(
  56:         "INSERT OR IGNORE INTO customers (kode, nama, is_active, branch_id) VALUES ('CUST-T16', 'Customer Uji', 1, 10000)"
  57:     )
  58: 
  59:     # 1. Parent account & Clean accounts (0-trace)
  60:     adapter.execute(
  61:         """INSERT OR IGNORE INTO coa
  62:            (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
  63:            VALUES (11000, '1100000', 'Kas & Bank Uji', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
  64:         (cat_id,),
  65:     )
  66:     adapter.execute(
  67:         """INSERT OR IGNORE INTO coa
  68:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
  69:            VALUES (11099, '1100099', 'Akun Bersih Aktif', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
  70:         (cat_id,),
  71:     )
  72:     adapter.execute(
  73:         """INSERT OR IGNORE INTO coa
  74:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
  75:            VALUES (11098, '1100098', 'Akun Bersih Nonaktif', ?, 11000, 1, 0, 0, 'ROLE_CASH_PHYSICAL', 10000)""",
  76:         (cat_id,),
  77:     )
  78: 
  79:     # 2. Solo child of parent 1200000 (to test parent is_leaf recovery on hard delete)
  80:     adapter.execute(
  81:         """INSERT OR IGNORE INTO coa
  82:            (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
  83:            VALUES (12000, '1200000', 'Piutang Parent Uji', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
  84:         (cat_id,),
  85:     )
  86:     adapter.execute(
  87:         """INSERT OR IGNORE INTO coa
  88:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
  89:            VALUES (12001, '1200001', 'Piutang Solo Child', ?, 12000, 1, 0, 1, 'ROLE_RECEIVABLE_TRADE', 10000)""",
  90:         (cat_id,),
  91:     )
  92: 
  93:     # 3. Account with POSTED journal_lines (1100010) + VOID journal_lines (1100011)
  94:     adapter.execute(
  95:         """INSERT OR IGNORE INTO coa
  96:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
  97:            VALUES (11010, '1100010', 'Kas Kecil Berjurnal', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
  98:         (cat_id,),
  99:     )
 100:     adapter.execute(
 101:         """INSERT OR IGNORE INTO coa
 102:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 103:            VALUES (11011, '1100011', 'Akun Jurnal Void', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
 104:         (cat_id,),
 105:     )
 106:     adapter.execute(
 107:         """INSERT OR IGNORE INTO journal_header
 108:            (kode, tanggal, modul, is_void, branch_id, created_by)
 109:            VALUES ('JRN-T16-001', '2026-11-20', 'GL', 0, 10000, 'system')"""
 110:     )
 111:     adapter.execute(
 112:         """INSERT OR IGNORE INTO journal_lines
 113:            (header_kode, id, coa_kode, debit, kredit, branch_id)
 114:            VALUES ('JRN-T16-001', 1, '1100010', 5000000, 0, 10000)"""
 115:     )
 116:     adapter.execute(
 117:         """INSERT OR IGNORE INTO journal_header
 118:            (kode, tanggal, modul, is_void, branch_id, created_by)
 119:            VALUES ('JRN-T16-VOID', '2026-11-20', 'GL', 1, 10000, 'system')"""
 120:     )
 121:     adapter.execute(
 122:         """INSERT OR IGNORE INTO journal_lines
 123:            (header_kode, id, coa_kode, debit, kredit, branch_id)
 124:            VALUES ('JRN-T16-VOID', 1, '1100011', 2500000, 0, 10000)"""
 125:     )
 126: 
 127:     # 4. Account with saldo_awal (1100012)
 128:     adapter.execute(
 129:         """INSERT OR IGNORE INTO coa
 130:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 131:            VALUES (11012, '1100012', 'Akun Saldo Awal', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
 132:         (cat_id,),
 133:     )
 134:     adapter.execute(
 135:         """INSERT OR IGNORE INTO saldo_awal
 136:            (branch_id, coa_kode, periode, debit, kredit, created_by)
 137:            VALUES (10000, '1100012', '2026-01', 10000000, 0, 'system')"""
 138:     )
 139: 
 140:     # 5. Account used in settings (1100030)
 141:     adapter.execute(
 142:         """INSERT OR IGNORE INTO coa
 143:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 144:            VALUES (11030, '1100030', 'Akun Pengaturan', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
 145:         (cat_id,),
 146:     )
 147:     adapter.execute(
 148:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('default_cash_account', '1100030')"
 149:     )
 150: 
 151:     # 6. Account used in payment_methods.default_coa_kode (1100040)
 152:     adapter.execute(
 153:         """INSERT OR IGNORE INTO coa
 154:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 155:            VALUES (11040, '1100040', 'Akun Metode Bayar Default', ?, 11000, 1, 0, 1, 'ROLE_BANK_ACCOUNT', 10000)""",
 156:         (cat_id,),
 157:     )
 158:     adapter.execute(
 159:         """INSERT OR IGNORE INTO payment_methods
 160:            (kode, label, default_coa_kode, is_active)
 161:            VALUES ('PM-T16', 'Transfer Test', '1100040', 1)"""
 162:     )
 163: 
 164:     # 7. Account used in bank_statements.coa_lawan (1100050) & bank_statement_lines (1100051)
 165:     adapter.execute(
 166:         """INSERT OR IGNORE INTO coa
 167:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 168:            VALUES (11050, '1100050', 'Akun Bank Lawan', ?, 11000, 1, 0, 1, 'ROLE_BANK_ACCOUNT', 10000)""",
 169:         (cat_id,),
 170:     )
 171:     adapter.execute(
 172:         """INSERT OR IGNORE INTO coa
 173:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 174:            VALUES (11051, '1100051', 'Akun Bank Staging Line', ?, 11000, 1, 0, 1, 'ROLE_BANK_ACCOUNT', 10000)""",
 175:         (cat_id,),
 176:     )
 177:     adapter.execute(
 178:         "INSERT OR IGNORE INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES (1, 'BA-01', 'BCA', '1234567890', 'PT Coffee', '1100040', 1, 10000)"
 179:     )
 180:     adapter.execute(
 181:         """INSERT OR IGNORE INTO bank_statements
 182:            (index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, coa_lawan, status, periode, branch_id)
 183:            VALUES ('BS-IDX-01', 1, '2026-11-20', 'Setoran', 1000000, 'CR', 1000000, '1100050', 'STAGING', '2026-11', 10000)"""
 184:     )
 185:     adapter.execute(
 186:         """INSERT OR IGNORE INTO bank_statement_lines
 187:            (statement_index_id, id, index_id, coa_kode, nominal, arah, is_void, branch_id)
 188:            VALUES ('BS-IDX-01', 1, 'BS-LINE-01', '1100051', 1000000, 'CR', 0, 10000)"""
 189:     )
 190: 
 191:     # 8. Account used in employees.coa_beban_gaji_kode (1100060) & workers.coa_kasbon_kode (1100061)
 192:     adapter.execute(
 193:         """INSERT OR IGNORE INTO coa
 194:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 195:            VALUES (11060, '1100060', 'Akun Gaji Pegawai', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
 196:         (cat_id,),
 197:     )
 198:     adapter.execute(
 199:         """INSERT OR IGNORE INTO coa
 200:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 201:            VALUES (11061, '1100061', 'Akun Kasbon Pekerja', ?, 11000, 1, 0, 1, 'ROLE_ADVANCE_EMPLOYEE', 10000)""",
 202:         (cat_id,),
 203:     )
 204:     adapter.execute(
 205:         """INSERT OR IGNORE INTO employees
 206:            (kode, nama, jabatan, divisi, no_ktp, npwp, gaji_pokok, coa_beban_gaji_kode, status, is_active, branch_id)
 207:            VALUES ('EMP-T16', 'Staf Akunting', 'Staf', 'FIN', '3201010101019999', '123456789012399', 500000000, '1100060', 'Aktif', 1, 10000)"""
 208:     )
 209:     adapter.execute(
 210:         """INSERT OR IGNORE INTO workers
 211:            (kode, nama, keahlian, coa_kasbon_kode, status, is_active, branch_id)
 212:            VALUES ('WRK-T16', 'Tukang Uji', 'Sipil', '1100061', 'Aktif', 1, 10000)"""
 213:     )
 214: 
 215:     # 9. Account used in inv_categories (1100070)
 216:     adapter.execute(
 217:         """INSERT OR IGNORE INTO coa
 218:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 219:            VALUES (11070, '1100070', 'Akun Persediaan Uji', ?, 11000, 1, 0, 1, 'ROLE_INVENTORY', 10000)""",
 220:         (cat_id,),
 221:     )
 222:     adapter.execute(
 223:         """INSERT OR IGNORE INTO inv_categories
 224:            (kode, nama, coa_persediaan_kode, is_active, branch_id)
 225:            VALUES ('CAT-T16', 'Bahan Baku', '1100070', 1, 10000)"""
 226:     )
 227: 
 228:     # 10. Parent with active child (1300000 -> 1300001) & Parent with INACTIVE child (1310000 -> 1310001)
 229:     adapter.execute(
 230:         """INSERT OR IGNORE INTO coa
 231:            (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 232:            VALUES (13000, '1300000', 'Parent Dengan Anak Aktif', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
 233:         (cat_id,),
 234:     )
 235:     adapter.execute(
 236:         """INSERT OR IGNORE INTO coa
 237:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 238:            VALUES (13001, '1300001', 'Anak Masih Aktif', ?, 13000, 1, 0, 1, 'ROLE_RECEIVABLE_TRADE', 10000)""",
 239:         (cat_id,),
 240:     )
 241:     adapter.execute(
 242:         """INSERT OR IGNORE INTO coa
 243:            (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 244:            VALUES (13100, '1310000', 'Parent Dengan Anak Nonaktif', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
 245:         (cat_id,),
 246:     )
 247:     adapter.execute(
 248:         """INSERT OR IGNORE INTO coa
 249:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 250:            VALUES (13101, '1310001', 'Anak Sudah Nonaktif', ?, 13100, 1, 0, 0, 'ROLE_RECEIVABLE_TRADE', 10000)""",
 251:         (cat_id,),
 252:     )
 253: 
 254:     # 11. Account with active draft purchase_invoice_lines (1100020)
 255:     adapter.execute(
 256:         """INSERT OR IGNORE INTO coa
 257:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 258:            VALUES (11020, '1100020', 'Akun Biaya Draft PI', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
 259:         (cat_id,),
 260:     )
 261:     adapter.execute(
 262:         """INSERT OR IGNORE INTO purchase_invoices
 263:            (kode, tanggal, vendor_kode, status, branch_id, created_by)
 264:            VALUES ('PI-T16-001', '2026-11-20', 'VND-T16', 'DRAFT', 10000, 'system')"""
 265:     )
 266:     adapter.execute(
 267:         """INSERT OR IGNORE INTO purchase_invoice_lines
 268:            (header_kode, id, coa_kode, nominal, branch_id)
 269:            VALUES ('PI-T16-001', 1, '1100020', 10000000, 10000)"""
 270:     )
 271: 
 272:     # 12. Account with purchase_order_lines (1100021) & sales_order_lines (1100022)
 273:     adapter.execute(
 274:         """INSERT OR IGNORE INTO coa
 275:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 276:            VALUES (11021, '1100021', 'Akun PO Uji', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
 277:         (cat_id,),
 278:     )
 279:     adapter.execute(
 280:         """INSERT OR IGNORE INTO purchase_orders
 281:            (kode, tanggal, vendor_kode, status, branch_id, created_by)
 282:            VALUES ('PO-T16-001', '2026-11-20', 'VND-T16', 'CLOSED', 10000, 'system')"""
 283:     )
 284:     adapter.execute(
 285:         """INSERT OR IGNORE INTO purchase_order_lines
 286:            (header_kode, id, keterangan, harga, coa_kode)
 287:            VALUES ('PO-T16-001', 1, 'Item PO', 5000000, '1100021')"""
 288:     )
 289:     adapter.execute(
 290:         """INSERT OR IGNORE INTO coa
 291:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 292:            VALUES (11022, '1100022', 'Akun SO Uji', ?, 11000, 1, 0, 1, 'ROLE_REVENUE_MAIN', 10000)""",
 293:         (cat_id,),
 294:     )
 295:     adapter.execute(
 296:         """INSERT OR IGNORE INTO sales_orders
 297:            (kode, tanggal, customer_kode, status, branch_id, created_by)
 298:            VALUES ('SO-T16-001', '2026-11-20', 'CUST-T16', 'CLOSED', 10000, 'system')"""
 299:     )
 300:     adapter.execute(
 301:         """INSERT OR IGNORE INTO sales_order_lines
 302:            (header_kode, id, keterangan, harga, coa_kode)
 303:            VALUES ('SO-T16-001', 1, 'Item SO', 5000000, '1100022')"""
 304:     )
 305: 
 306:     # 13. Account with vendor_contracts (1100023)
 307:     adapter.execute(
 308:         """INSERT OR IGNORE INTO coa
 309:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 310:            VALUES (11023, '1100023', 'Akun Kontrak Vendor Aktif', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
 311:         (cat_id,),
 312:     )
 313:     adapter.execute(
 314:         """INSERT OR IGNORE INTO vendor_contracts
 315:            (kode, tanggal, vendor_kode, cost_center, coa_kode, uraian, nilai_kontrak_sen, status, branch_id, created_by)
 316:            VALUES ('VC-T16-001', '2026-11-20', 'VND-T16', 'CC-T16', '1100023', 'Kontrak Uji', 10000000, 'AKTIF', 10000, 'system')"""
 317:     )
 318: 
 319:     # 14. Account with ahs_coa_mapping_lines (1100024)
 320:     adapter.execute(
 321:         """INSERT OR IGNORE INTO coa
 322:            (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
 323:            VALUES (11024, '1100024', 'Akun AHS Mapping', ?, 11000, 1, 0, 1, 'ROLE_COGS', 10000)""",
 324:         (cat_id,),
 325:     )
 326:     adapter.execute(
 327:         "INSERT OR IGNORE INTO ahs_coa_mapping (id, ahs_type, is_strict) VALUES (1, 'BAHAN', 0)"
 328:     )
 329:     adapter.execute(
 330:         "INSERT OR IGNORE INTO ahs_coa_mapping_lines (mapping_id, id, coa_kode) VALUES (1, 1, '1100024')"
 331:     )
 332: 
 333:     # Custom templates for RBAC testing
 334:     adapter.execute(
 335:         """INSERT OR IGNORE INTO users
 336:            (username, nama, password_hash, role, is_active, branch_id, created_by)
 337:            VALUES ('TPL:CoaOperator', 'CoaOperator', '', 'template', 0, 10000, 'system')"""
 338:     )
 339:     op_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:CoaOperator'").fetchone()
 340:     adapter.execute(
 341:         """INSERT OR IGNORE INTO user_permissions
 342:            (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
 343:            VALUES (?, 'coa', 10000, 1, 1, 1, 0, 0, 0, 'system')""",
 344:         (op_tpl["id"],),
 345:     )
 346: 
 347:     adapter.execute(
 348:         """INSERT OR IGNORE INTO users
 349:            (username, nama, password_hash, role, is_active, branch_id, created_by)
 350:            VALUES ('TPL:CoaManager', 'CoaManager', '', 'template', 0, 10000, 'system')"""
 351:     )
 352:     mgr_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:CoaManager'").fetchone()
 353:     adapter.execute(
 354:         """INSERT OR IGNORE INTO user_permissions
 355:            (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
 356:            VALUES (?, 'coa', 10000, 1, 1, 1, 1, 0, 0, 'system')""",
 357:         (mgr_tpl["id"],),
 358:     )
 359: 
 360:     # Seed test users for RBAC
 361:     pw = hash_password("Password123!")
 362:     adapter.execute(
 363:         """INSERT OR IGNORE INTO users
 364:            (username, nama, password_hash, role, is_active, branch_id, created_by)
 365:            VALUES ('admin_t16', 'Admin Test', ?, 'admin', 1, 10000, 'system')""",
 366:         (pw,),
 367:     )
 368:     adapter.execute(
 369:         """INSERT OR IGNORE INTO users
 370:            (username, nama, password_hash, role, is_active, branch_id, created_by)
 371:            VALUES ('viewer_t16', 'Viewer Test', ?, 'Viewer', 1, 10000, 'system')""",
 372:         (pw,),
 373:     )
 374:     adapter.execute(
 375:         """INSERT OR IGNORE INTO users
 376:            (username, nama, password_hash, role, is_active, branch_id, created_by)
 377:            VALUES ('op_t16', 'Operator Test', ?, 'CoaOperator', 1, 10000, 'system')""",
 378:         (pw,),
 379:     )
 380:     adapter.execute(
 381:         """INSERT OR IGNORE INTO users
 382:            (username, nama, password_hash, role, is_active, branch_id, created_by)
 383:            VALUES ('mgr_t16', 'Manager Test', ?, 'CoaManager', 1, 10000, 'system')""",
 384:         (pw,),
 385:     )
 386: 
 387:     conn.commit()
 388:     conn.close()
 389: 
 390: 
 391: def _create_test_app() -> FastAPI:
 392:     test_app = FastAPI(title="coffee.co GL (T-16 Test)")
 393: 
 394:     @test_app.middleware("http")
 395:     async def _csrf_mw(request, call_next):
 396:         if is_csrf_violation(request):
 397:             return JSONResponse(status_code=403, content={"detail": "CSRF validation failed."})
 398:         return await call_next(request)
 399: 
 400:     for item in GL_ROUTERS:
 401:         if isinstance(item, tuple):
 402:             router, module_key = item
 403:             if getattr(router, "prefix", "") == "/api/health":
 404:                 test_app.include_router(router)
 405:                 continue
 406:             deps = [Depends(get_current_user)]
 407:             if module_key:
 408:                 deps.append(Depends(require_module(module_key)))
 409:             test_app.include_router(router, dependencies=deps)
 410:         else:
 411:             test_app.include_router(item, dependencies=[Depends(get_current_user)])
 412: 
 413:     test_app.include_router(AUTH_ROUTER)
 414:     return test_app
 415: 
 416: 
 417: app = _create_test_app()
 418: 
 419: 
 420: @pytest.fixture(scope="session")
 421: def template_db_path(tmp_path_factory):
 422:     base = tmp_path_factory.mktemp("t16_coa_template")
 423:     db_path = str(base / "template.sqlite")
 424:     _build_template_db(db_path)
 425:     return db_path
 426: 
 427: 
 428: @pytest.fixture(autouse=True)
 429: def isolated_db(tmp_path, monkeypatch, template_db_path):
 430:     test_db = str(tmp_path / "test_t16.sqlite")
 431:     shutil.copy2(template_db_path, test_db)
 432:     monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
 433:     monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
 434:     monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
 435:     invalidate_schema_cache()
 436:     yield test_db
 437:     invalidate_schema_cache()
 438: 
 439: 
 440: def _auth_headers(username: str) -> dict[str, str]:
 441:     with db() as c:
 442:         token = create_token(
 443:             username,
 444:             "test-secret-t16-key-0123456789abcdef",
 445:             c=c,
 446:         )
 447:     return {"Authorization": f"Bearer {token}"}
 448: 
 449: 
 450: # =========================================================================
 451: # TEST 1: Zero-Trace Hard Delete Berhasil (Aktif & Nonaktif, Pulihkan Parent is_leaf)
 452: # =========================================================================
 453: def test_01_hard_delete_zero_trace_success():
 454:     client = TestClient(app)
 455:     headers = _auth_headers("admin_t16")
 456: 
 457:     # 1A. Precheck akun bersih 1100099
 458:     resp = client.get("/api/coa/1100099/precheck", headers=headers)
 459:     assert resp.status_code == 200, resp.text
 460:     data = resp.json()
 461:     assert data["can_deactivate"] is True
 462:     assert data["can_hard_delete"] is True
 463:     assert len(data["hard_delete_reasons"]) == 0
 464:     assert data["impact"]["total_refs"] == 0
 465: 
 466:     # 1B. Hard delete akun 1100099 (aktif)
 467:     del_resp = client.delete("/api/coa/1100099/permanent", headers=headers)
 468:     assert del_resp.status_code == 200, del_resp.text
 469:     del_json = del_resp.json()
 470:     assert del_json["status"] == "deleted"
 471:     assert del_json["kode"] == "1100099"
 472: 
 473:     with db() as c:
 474:         row = c.execute("SELECT * FROM coa WHERE kode = '1100099'").fetchone()
 475:         assert row is None, "Akun 1100099 seharusnya terhapus fisik dari database"
 476: 
 477:         audit = c.execute(
 478:             "SELECT * FROM audit_log WHERE table_name = 'coa' AND action = 'DELETE'"
 479:         ).fetchone()
 480:         assert audit is not None, "Audit log DELETE wajib tercatat"
 481: 
 482:     # 1C. Hard delete akun 1100098 (non-aktif)
 483:     del_resp2 = client.delete("/api/coa/1100098/permanent", headers=headers)
 484:     assert del_resp2.status_code == 200, del_resp2.text
 485:     with db() as c:
 486:         assert c.execute("SELECT * FROM coa WHERE kode = '1100098'").fetchone() is None
 487: 
 488:     # 1D. Hard delete solo child 1200001 -> Verifikasi parent 1200000 pulih menjadi is_leaf = 1
 489:     with db() as c:
 490:         parent_before = c.execute("SELECT is_leaf FROM coa WHERE kode = '1200000'").fetchone()
 491:         assert parent_before["is_leaf"] == 0
 492: 
 493:     del_resp3 = client.delete("/api/coa/1200001/permanent", headers=headers)
 494:     assert del_resp3.status_code == 200, del_resp3.text
 495: 
 496:     with db() as c:
 497:         assert c.execute("SELECT * FROM coa WHERE kode = '1200001'").fetchone() is None
 498:         parent_after = c.execute("SELECT is_leaf FROM coa WHERE kode = '1200000'").fetchone()
 499:         assert parent_after["is_leaf"] == 1
 500: 
 501: 
 502: # =========================================================================
 503: # TEST 2: Hard Delete Fail-Closed Guardrails (Seluruh Celah F-75 Ditolak HTTP 409)
 504: # =========================================================================
 505: def test_02_hard_delete_fail_closed_guardrails():
 506:     client = TestClient(app)
 507:     headers = _auth_headers("admin_t16")
 508: 
 509:     # Daftar akun berjejak yang WAJIB ditolak HTTP 409 oleh Hard Delete
 510:     blocked_cases = [
 511:         ("1100010", "journal_lines"),          # Jurnal POSTED
 512:         ("1100011", "journal_lines"),          # Jurnal VOID
 513:         ("1100012", "saldo_awal"),             # Saldo Awal
 514:         ("1100030", "settings"),               # Settings value
 515:         ("1100040", "Metode Pembayaran"),      # payment_methods.default_coa_kode
 516:         ("1100050", "bank_statements"),        # bank_statements.coa_lawan
 517:         ("1100051", "bank_statement_lines"),   # bank_statement_lines.coa_kode
 518:         ("1100060", "employees"),              # employees.coa_beban_gaji_kode
 519:         ("1100061", "Pekerja"),                # workers.coa_kasbon_kode
 520:         ("1100070", "inv_categories"),         # inv_categories.coa_persediaan_kode
 521:         ("1100021", "Pesanan Pembelian"),      # purchase_order_lines (meski CLOSED)
 522:         ("1100022", "Pesanan Penjualan"),      # sales_order_lines (meski CLOSED)
 523:         ("1100023", "Kontrak Vendor"),         # vendor_contracts
 524:         ("1100024", "Pemetaan AHS"),           # ahs_coa_mapping_lines
 525:         ("1300000", "sub-akun"),               # parent dengan child aktif
 526:         ("1310000", "sub-akun"),               # parent dengan child non-aktif
 527:     ]
 528: 
 529:     for kode, expected_kw in blocked_cases:
 530:         resp = client.delete(f"/api/coa/{kode}/permanent", headers=headers)
 531:         assert resp.status_code == 409, f"Akun {kode} seharusnya ditolak 409, got {resp.status_code}: {resp.text}"
 532:         assert expected_kw.lower() in resp.json()["detail"].lower(), (
 533:             f"Akun {kode} detail '{resp.json()['detail']}' tidak memuat '{expected_kw}'"
 534:         )
 535: 
 536: 
 537: # =========================================================================
 538: # TEST 3: Soft Deactivate & Reactivate Behavior
 539: # =========================================================================
 540: def test_03_soft_deactivate_behavior():
 541:     client = TestClient(app)
 542:     headers = _auth_headers("admin_t16")
 543: 
 544:     # 3A. Akun dengan riwayat journal_lines (1100010) & saldo_awal (1100012) BOLEH dinonaktifkan
 545:     for kode in ("1100010", "1100012"):
 546:         pre = client.get(f"/api/coa/{kode}/precheck", headers=headers).json()
 547:         assert pre["can_deactivate"] is True, f"{kode} seharusnya can_deactivate=True"
 548:         assert pre["can_hard_delete"] is False, f"{kode} seharusnya can_hard_delete=False"
 549: 
 550:         deact_resp = client.delete(f"/api/coa/{kode}", headers=headers)
 551:         assert deact_resp.status_code == 200, deact_resp.text
 552:         assert deact_resp.json()["status"] == "deactivated"
 553: 
 554:         with db() as c:
 555:             row = c.execute("SELECT is_active FROM coa WHERE kode = ?", (kode,)).fetchone()
 556:             assert row is not None and row["is_active"] == 0
 557: 
 558:     # 3B. Tolak deactivate HTTP 400 pada dokumen berjalan / master aktif / child aktif
 559:     blocked_deact_cases = [
 560:         ("1300000", "sub-akun"),            # Child aktif
 561:         ("1100020", "purchase_invoices"),   # purchase_invoice_lines DRAFT
 562:         ("1100023", "Kontrak Vendor"),      # vendor_contracts AKTIF
 563:         ("1100040", "Metode Pembayaran"),   # payment_methods.default_coa_kode aktif
 564:         ("1100061", "Pekerja"),             # workers aktif (coa_kasbon_kode)
 565:     ]
 566: 
 567:     for kode, expected_kw in blocked_deact_cases:
 568:         resp = client.delete(f"/api/coa/{kode}", headers=headers)
 569:         assert resp.status_code == 400, f"Deactivate {kode} seharusnya 400, got {resp.status_code}: {resp.text}"
 570:         assert expected_kw.lower() in resp.json()["detail"].lower()
 571: 
 572:     # 3C. Reactivate akun 1100010
 573:     react_resp = client.put("/api/coa/1100010/reactivate", headers=headers)
 574:     assert react_resp.status_code == 200, react_resp.text
 575:     assert react_resp.json()["status"] == "reactivated"
 576: 
 577:     with db() as c:
 578:         row_react = c.execute("SELECT is_active FROM coa WHERE kode = '1100010'").fetchone()
 579:         assert row_react["is_active"] == 1
 580: 
 581: 
 582: # =========================================================================
 583: # TEST 4: RBAC Enforcement
 584: # =========================================================================
 585: def test_04_rbac_enforcement():
 586:     client = TestClient(app)
 587: 
 588:     # 4A. Viewer tidak boleh delete permanent maupun soft deactivate
 589:     viewer_headers = _auth_headers("viewer_t16")
 590:     assert client.delete("/api/coa/1100099/permanent", headers=viewer_headers).status_code == 403
 591:     assert client.delete("/api/coa/1100099", headers=viewer_headers).status_code == 403
 592: 
 593:     # 4B. Operator (can_view=1, can_create=1, can_edit=1, can_delete=0) ditolak 403
 594:     op_headers = _auth_headers("op_t16")
 595:     assert client.delete("/api/coa/1100099/permanent", headers=op_headers).status_code == 403
 596:     assert client.delete("/api/coa/1100099", headers=op_headers).status_code == 403
 597: 
 598:     # 4C. Manajer (can_delete=1) diizinkan 200
 599:     mgr_headers = _auth_headers("mgr_t16")
 600:     assert client.delete("/api/coa/1100099/permanent", headers=mgr_headers).status_code == 200
```

## BAGIAN 6: OUTPUT MENTAH TERMINAL PENUH

### 6.1. `py -m pytest tests/ -v`
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: c:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 91 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [  1%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [  2%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [  3%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [  4%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [  5%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [  6%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [  7%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [  8%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [  9%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 10%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 12%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 13%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 14%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 15%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 16%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 17%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 18%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 19%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 20%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 21%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 23%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 24%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 25%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 26%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 27%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 28%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 29%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 30%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 31%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 32%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 34%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 35%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 36%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 37%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 38%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 39%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 41%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 42%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 43%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 46%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 48%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 49%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 50%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 51%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 52%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 53%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 54%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 56%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 57%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 58%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 59%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 60%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 61%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 62%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 63%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 64%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 65%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 67%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 68%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 69%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 70%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 71%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 72%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 73%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 74%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 75%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 76%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 78%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 79%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 80%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 81%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 82%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 83%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 84%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 85%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 86%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [ 87%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 89%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 90%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 91%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 92%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 93%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 94%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 95%]
tests/test_t16_master_coa.py::test_01_hard_delete_zero_trace_success PASSED [ 96%]
tests/test_t16_master_coa.py::test_02_hard_delete_fail_closed_guardrails PASSED [ 97%]
tests/test_t16_master_coa.py::test_03_soft_deactivate_behavior PASSED    [ 98%]
tests/test_t16_master_coa.py::test_04_rbac_enforcement PASSED            [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 3724 warnings
tests/test_t15_commercial_tax_summary.py: 3724 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 3748 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
tests/test_t15_commercial_tax_summary.py: 3768 warnings
tests/test_t16_master_coa.py: 33 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t12_sapu_bersih.py: 1 warning
tests/test_t14_commercial_tax_settlement.py: 7 warnings
tests/test_t15_commercial_tax_summary.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 3 warnings
tests/test_t12_sapu_bersih.py: 18 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 1 warning
tests/test_t12_sapu_bersih.py: 6 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 91 passed, 15235 warnings in 56.41s =====================
```

### 6.2. `npm --prefix frontend-v2 run build`
```text
> frontend-v2@0.0.0 build
> vite build

[36mvite v8.3.7 [32mbuilding client environment for production...[36m[39m
transforming...
✓ 911 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.32 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-blur-background-focus-DVvdrNgX.jpg     153.38 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-BGUsL9ZA.jpg                           180.93 kB
dist/assets/image_20261119_135924_1-C--wXhRF.jpg                                                                            229.12 kB
dist/assets/image_20261119_140131-DRowY6EB.jpg                                                                              244.62 kB
dist/assets/image_20261119_155742-CcxKzDaT.jpg                                                                              258.46 kB
dist/assets/image_20261119_231604-DEDlgsro.jpg                                                                              270.40 kB
dist/assets/image_20261119_140212-Dbx0Rvz6.jpg                                                                              280.40 kB
dist/assets/image_20261119_135924-p8XJzPX7.jpg                                                                              290.18 kB
dist/assets/image_20261119_141230-nxQJYz7e.jpg                                                                              316.87 kB
dist/assets/image_20261119_155617-CJ5asAqs.jpg                                                                              358.60 kB
dist/assets/image_20261119_135925-0j4B_fxR.jpg                                                                              370.02 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg                                                            796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                                                                    1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                                                                    2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                                                                    2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg                                                          2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                                                                      2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg                                                          2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg                                                          2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg                                                      2,591.98 kB
dist/assets/Gemini_Generated_Image_i2rb3fi2rb3fi2rb-DhL67wSK.jpg                                                          2,610.08 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                                                                    2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg                                                      2,626.07 kB
dist/assets/Gemini_Generated_Image_shneooshneooshne-BrWFnAHS.jpg                                                          2,722.60 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg                                                      2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg                                                          2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg                                                          2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg                                                          2,753.67 kB
dist/assets/Gemini_Generated_Image_n7powmn7powmn7po-CCOchP6F.jpg                                                          2,768.29 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg                                                          2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg                                                          2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg                                                          2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg                                                          2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                                                                    2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                                                                                   2,842.29 kB
dist/assets/Gemini_Generated_Image_67ov9b67ov9b67ov-DN-dKxTR.jpg                                                          2,855.61 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg                                                          2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                                                                                   2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                                                                    2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg                                                          2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg                                                          2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg                                                          2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg                                                          2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg                                                      2,940.98 kB
dist/assets/Gemini_Generated_Image_11qfs511qfs511qf-CzhZun0h.jpg                                                          2,963.26 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg                                                          2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                                                                    2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                                                                    2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                                                                                   2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg                                                          3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg                                                          3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg                                                          3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg                                                          3,013.95 kB
dist/assets/Gemini_Generated_Image_b6tncub6tncub6tn-CIUirxlv.jpg                                                          3,019.83 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg                                                      3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg                                                      3,027.08 kB
dist/assets/Gemini_Generated_Image_6i57p36i57p36i57-BLph11iz.jpg                                                          3,029.11 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg                                                          3,039.40 kB
dist/assets/login-scene-12-BQygVYiK.jpg                                                                                   3,053.37 kB
dist/assets/Gemini_Generated_Image_j3s41mj3s41mj3s4-iD9P9FEf.jpg                                                          3,065.96 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg                                                          3,066.83 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg                                                      3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg                                                          3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                                                                                   3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg                                                          3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg                                                          3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg                                                          3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg                                                          3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg                                                          3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg                                                          3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg                                                          3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg                                                      3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg                                                          3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                                                                    3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg                                                          3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg                                                          3,173.66 kB
dist/assets/Gemini_Generated_Image_ossmr3ossmr3ossm-B92S-C0K.jpg                                                          3,180.01 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                                                                                   3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg                                                          3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg                                                          3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg                                                          3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg                                                          3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg                                                          3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg                                                          3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg                                                          3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg                                                          3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg                                                          3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg                                                          3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg                                                          3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg                                                          3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg                                                          3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg                                                          3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg                                                          3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg                                                          3,299.43 kB
dist/assets/Gemini_Generated_Image_reutdpreutdpreut-D23FdAt5.jpg                                                          3,303.66 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg                                                          3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg                                                          3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg                                                          3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg                                                          3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg                                                          3,366.40 kB
dist/assets/Gemini_Generated_Image_rv695rrv695rrv69-DsCqWvnB.jpg                                                          3,370.70 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg                                                          3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg                                                          3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg                                                          3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg                                                          3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg                                                          3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg                                                          3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg                                                          3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg                                                          3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg                                                          3,442.26 kB
dist/assets/Gemini_Generated_Image_28jldy28jldy28jl-CUqxOEj3.jpg                                                          3,444.25 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg                                                          3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg                                                          3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg                                                          3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg                                                          3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg                                                          3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg                                                          3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg                                                          3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg                                                          3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg                                                          3,525.49 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg                                                          3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg                                                          3,544.19 kB
dist/assets/Gemini_Generated_Image_rgp4gkrgp4gkrgp4-DCo46Lqk.jpg                                                          3,554.52 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg                                                          3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg                                                          3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg                                                          3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg                                                          3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg                                                          3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg                                                          3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg                                                          3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg                                                          3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg                                                          3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg                                                          3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg                                                          3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg                                                          3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg                                                          3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg                                                          3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg                                                          3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg                                                          3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg                                                          3,689.73 kB
dist/assets/Gemini_Generated_Image_cu3fwxcu3fwxcu3f-31gcs4zj.jpg                                                          3,691.79 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg                                                          3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg                                                          3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg                                                          3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg                                                          3,728.59 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg                                                          3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg                                                          3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg                                                          3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg                                                          3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg                                                          3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg                                                          3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg                                                          3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg                                                          3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg                                                          3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg                                                          3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg                                                          3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg                                                          3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg                                                          3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg                                                          3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg                                                          3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg                                                          4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg                                                          4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg                                                          4,083.58 kB
dist/assets/Gemini_Generated_Image_q2r8f7q2r8f7q2r8-ClEuY2di.png                                                         12,703.89 kB
dist/assets/index-Dx3F5CUU.css                                                                                              214.97 kB │ gzip:  28.97 kB
dist/assets/index-BgGz2pBW.js                                                                                             2,898.25 kB │ gzip: 643.26 kB

[33m[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.[39m
[33m[33m[INEFFECTIVE_DYNAMIC_IMPORT] [0msrc/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.
[39m
[32m✓ built in 2.83s[39m
```
