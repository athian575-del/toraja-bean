# TIKET T-17 — VERIFIKASI COUNTER-AUDIT (DUMP OTOMATIS DARI DISK & TERMINAL)

Laporan ini dihasilkan secara otomatis dari berkas fisik di disk dan output terminal mentah tanpa pengetikan ulang dan tanpa pemotongan.

## Bagian 1 — SHA256 & `git status`

- **Target DB:** `dbx\coffee - REMBRANDT.db`
- **Baseline SHA256:** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **SHA256 SEBELUM:** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **SHA256 SESUDAH:** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **Identik 100% dengan Baseline:** `True`

### Output Mentah `git status`
```text
git : warning: could not open directory '.pytest-accounting/': Permission denied
At line:4 char:1
+ git status 2>&1 | Out-File "$scratch\git_status.txt" -Encoding utf8
+ ~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (warning: could ...rmission denied:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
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
	tests/test_t17_worker_deactivate.py

no changes added to commit (use "git add" and/or "git commit -a")
```

## Bagian 2 — Kode Nyata Backend (Utuh Beserta Nomor Baris)

### `payroll/repositories/worker_repo.py` (baris 262–279: `deactivate` & `reactivate`)
```python
 262:     @staticmethod
 263:     def deactivate(c, kode):
 264:         c.execute("UPDATE workers SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP WHERE kode=?", (kode,))
 265:         write_audit(c, 'workers', kode, 'UPDATE', {"is_active": 1, "status": "Aktif"}, {"is_active": 0, "status": "Non-Aktif"})
 266:         return {"ok": True}
 267: 
 268:     # [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali pekerja non-aktif]
 269:     @staticmethod
 270:     def reactivate(c, kode):
 271:         row = c.execute("SELECT kode, status, is_active FROM workers WHERE kode=?", (kode,)).fetchone()
 272:         if not row:
 273:             raise HTTPException(404, f"Pekerja {kode} tidak ditemukan")
 274:         if row["is_active"] == 1 and row["status"] == "Aktif":
 275:             raise HTTPException(400, f"Pekerja {kode} sudah aktif")
 276:         c.execute("UPDATE workers SET is_active=1, status='Aktif', updated_at=CURRENT_TIMESTAMP WHERE kode=?", (kode,))
 277:         write_audit(c, 'workers', kode, 'UPDATE', {"is_active": row["is_active"], "status": row["status"]}, {"is_active": 1, "status": "Aktif"})
 278:         return {"ok": True}
 279: 
```

### `payroll/services/worker_service.py` (baris 34–44: `deactivate_worker` & `reactivate_worker`)
```python
  34:     @staticmethod
  35:     def deactivate_worker(c, kode: str):
  36:         # Ada logika bisnis pengecekan sebelum "hapus"
  37:         worker = WorkerRepository.get_by_kode(c, kode)
  38:         if WorkerRepository.is_active_mandor(c, worker['kode']):
  39:             raise HTTPException(400, "Tukang masih aktif sebagai Mandor. Pindahkan mandor grup sebelum menonaktifkan.")
  40:         return WorkerRepository.deactivate(c, kode)
  41: 
  42:     @staticmethod
  43:     def reactivate_worker(c, kode: str):
  44:         return WorkerRepository.reactivate(c, kode)
```

### `payroll/repositories/employee_repo.py` (baris 260–277: `deactivate` & `reactivate`)
```python
 260:     @staticmethod
 261:     def deactivate(c, kode):
 262:         c.execute("UPDATE employees SET is_active=0, status='Non-Aktif', updated_at=CURRENT_TIMESTAMP WHERE kode=?", (kode,))
 263:         write_audit(c, 'employees', kode, 'UPDATE',
 264:                     {"is_active": 1, "status": "Aktif"}, {"is_active": 0, "status": "Non-Aktif"})
 265: 
 266:     # [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali karyawan non-aktif]
 267:     @staticmethod
 268:     def reactivate(c, kode):
 269:         row = c.execute("SELECT kode, status, is_active FROM employees WHERE kode=?", (kode,)).fetchone()
 270:         if not row:
 271:             raise HTTPException(404, f"Karyawan {kode} tidak ditemukan")
 272:         if row["is_active"] == 1 and row["status"] == "Aktif":
 273:             raise HTTPException(400, f"Karyawan {kode} sudah aktif")
 274:         c.execute("UPDATE employees SET is_active=1, status='Aktif', updated_at=CURRENT_TIMESTAMP WHERE kode=?", (kode,))
 275:         write_audit(c, 'employees', kode, 'UPDATE',
 276:                     {"is_active": row["is_active"], "status": row["status"]}, {"is_active": 1, "status": "Aktif"})
 277:         return {"ok": True}
```

### `payroll/services/employee_service.py` (baris 34–41: `deactivate_employee` & `reactivate_employee`)
```python
  34:     @staticmethod
  35:     def deactivate_employee(c, kode: str):
  36:         EmployeeRepository.deactivate(c, kode)
  37:         return {"ok": True}
  38: 
  39:     @staticmethod
  40:     def reactivate_employee(c, kode: str):
  41:         return EmployeeRepository.reactivate(c, kode)
```

### `payroll/routes/payroll_api_router.py` (baris 455–503: Endpoint Workers & baris 546–587: Endpoint Employees)
```python
 455: # ── Workers ────────────────────────────────────────────────────────────────────
 456: @router.get("/workers")
 457: def get_workers(keahlian: Optional[str] = None, active_only: int = 1, user: dict = Depends(get_current_user)):
 458:     with db() as c:
 459:         access = _resolve_personnel_directory_access(c, user)
 460:         data = worker_svc.WorkerService.get_workers(c, keahlian, active_only)
 461:         if access == "directory":
 462:             return [
 463:                 {
 464:                     "id": r.get("id"),
 465:                     "kode": r.get("kode"),
 466:                     "nama": r.get("nama"),
 467:                     "keahlian": r.get("keahlian"),
 468:                     "is_active": r.get("is_active"),
 469:                     "branch_id": r.get("branch_id"),
 470:                 }
 471:                 for r in data
 472:             ]
 473:         return data
 474: 
 475: @router.get("/workers/keahlian-list")
 476: def get_keahlian_list():
 477:     with db() as c: return worker_svc.WorkerService.get_keahlian_list(c)
 478: 
 479: @router.get("/workers/{kode}")
 480: def get_worker(kode: str):
 481:     with db() as c: return worker_svc.WorkerService.get_worker(c, kode)
 482: 
 483: @router.post("/workers")
 484: def post_worker(b: WorkerBody):
 485:     with db() as c: return worker_svc.WorkerService.post_worker(c, b)
 486: 
 487: @router.put("/workers/{kode}")
 488: def put_worker(kode: str, b: WorkerBody):
 489:     with db() as c: return worker_svc.WorkerService.put_worker(c, kode, b)
 490: 
 491: @router.patch("/workers/{kode}/foto")
 492: def update_worker_foto(kode: str, foto: FotoBody):
 493:     with db() as c: return worker_svc.WorkerService.update_worker_foto(c, kode, foto.foto_ktp)
 494: 
 495: @router.delete("/workers/{kode}")
 496: def deactivate_worker(kode: str):
 497:     with db() as c: return worker_svc.WorkerService.deactivate_worker(c, kode)
 498: 
 499: # [OVERRIDE FROZEN SECTION — T-17 K-21: Endpoint reactivate worker]
 500: @router.put("/workers/{kode}/reactivate")
 501: def reactivate_worker(kode: str):
 502:     with db() as c: return worker_svc.WorkerService.reactivate_worker(c, kode)
 503: 

 546: # ── Employees ──────────────────────────────────────────────────────────────────
 547: @router.get("/employees")
 548: def get_employees(user: dict = Depends(get_current_user)):
 549:     with db() as c:
 550:         access = _resolve_personnel_directory_access(c, user)
 551:         data = employee_svc.EmployeeService.get_employees(c)
 552:         if access == "directory":
 553:             return [
 554:                 {
 555:                     "id": r.get("id"),
 556:                     "kode": r.get("kode"),
 557:                     "nama": r.get("nama"),
 558:                     "jabatan": r.get("jabatan"),
 559:                     "divisi": r.get("divisi"),
 560:                     "is_active": r.get("is_active"),
 561:                     "branch_id": r.get("branch_id"),
 562:                 }
 563:                 for r in data
 564:             ]
 565:         return data
 566: 
 567: @router.post("/employees")
 568: def post_employee(b: EmployeeBody):
 569:     with db() as c: return employee_svc.EmployeeService.post_employee(c, b)
 570: 
 571: @router.put("/employees/{kode}")
 572: def put_employee(kode: str, b: EmployeeBody):
 573:     with db() as c: return employee_svc.EmployeeService.put_employee(c, kode, b)
 574: 
 575: @router.patch("/employees/{kode}/foto")
 576: def update_employee_foto(kode: str, foto: FotoBody):
 577:     with db() as c: return employee_svc.EmployeeService.update_employee_foto(c, kode, foto.foto_ktp)
 578: 
 579: @router.delete("/employees/{kode}")
 580: def deactivate_employee(kode: str):
 581:     with db() as c: return employee_svc.EmployeeService.deactivate_employee(c, kode)
 582: 
 583: # [OVERRIDE FROZEN SECTION — T-17 K-21: Endpoint reactivate employee]
 584: @router.put("/employees/{kode}/reactivate")
 585: def reactivate_employee(kode: str):
 586:     with db() as c: return employee_svc.EmployeeService.reactivate_employee(c, kode)
 587: 
```

### `routes/__init__.py` (blok `GL_ROUTERS` & guard RBAC untuk `payroll_router`)
```python
  67: GL_ROUTERS = [
  68:     (health_router, None),
  69:     (docs_router, None),
  70:     (dashboard_router, None),
  71:     (settings_router, "settings"),
  72:     (company_logo_router, "settings"),
  73:     (coa_router, "coa"),
  74:     (journal_router, "journal"),        # POST /api/journal
  75:     (transactions_router, "journal_entry"),
  76:     (saldo_awal_router, "coa_saldo_awal"),
  77:     (reports_router, "reports"),
  78:     (fixed_asset_router, "fixed_asset"),
  79:     (misc_router, None),
  80:     (payroll_router, "payroll"),
  81:     (payroll_payment_router, "payroll"),
  82:     (payroll_pdf_router, "payroll"),
  83:     (import_router, "admin"),  # Import/Export: tulis & baca dilindungi modul 'admin' (owner-ratified 2026-09-17). Catatan Offline Sync: /api/import/import-sync tetap memakai sesi user biasa — perangkat sync WAJIB login dengan user yang punya izin tulis 'admin' (documented in P3). Export-sync GET tetap terbuka bagi user ter-autentikasi (require_module hanya menegakkan method tulis).

 137: def _attach_all_methods_guard(router_obj, guard_dep):
 138:     for route in router_obj.routes:
 139:         route.dependencies.append(guard_dep)
 140: 
 141: 
 142: def _attach_write_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
 143:     excl = set(exclude_paths or ())
 144:     incl = set(include_paths) if include_paths is not None else None
 145:     write_methods = {"POST", "PUT", "PATCH", "DELETE"}
 146:     for route in router_obj.routes:
 147:         methods = getattr(route, "methods", set()) or set()
 148:         if not (methods & write_methods):
 149:             continue
 150:         path = getattr(route, "path", "")
 151:         if path in excl:
 152:             continue
 153:         if incl is not None and path not in incl:
 154:             continue
 155:         route.dependencies.append(guard_dep)
 156: 
 157: 
 158: def _master_data_pdf_guard(request: Request, user: dict = Depends(get_current_user)):
 159:     domain = (request.path_params.get("domain") or "").strip().lower()
 160:     if domain in ("employee", "employees", "worker", "workers", "labor-group", "karyawan", "tukang"):
 161:         return require_any_module_view("payroll", block_field_mandor=True)(user=user)
 162:     return require_any_module_view(
 163:         "reports", "admin", "coa", "sales", "purchase", "M-146", "fixed_asset",
 164:         block_field_mandor=True,
 165:     )(user=user)
 166: 
 167: 
 168: def _apply_t06_get_guards():
 169:     # 1. Payroll Kantor — blokir Mandor Lapangan pada seluruh metode (GET/POST/PUT/DELETE)
 170:     for pr in (payroll_router, payroll_payment_router, payroll_pdf_router):
 171:         _attach_all_methods_guard(pr, Depends(require_non_field_mandor()))
 172: 
 173:     # payroll_router: /employees & /workers direduksi PII langsung di handler
 174:     _kasbon_payroll_paths = {
 175:         "/api/payroll/kasbon",
 176:         "/api/payroll/reports/kasbon",
 177:         "/api/payroll/reports/kasbon/export",
 178:         "/api/payroll/reports/kasbon-outstanding",
 179:     }
 180:     _attach_get_guard(
 181:         payroll_router,
 182:         Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
 183:         include_paths=_kasbon_payroll_paths,
 184:     )
 185:     _attach_get_guard(
 186:         payroll_router,
 187:         Depends(require_any_module_view("payroll", block_field_mandor=True)),
 188:         exclude_paths=_kasbon_payroll_paths | {"/api/payroll/employees", "/api/payroll/workers"},
 189:     )
 190: 

 399: _apply_t06_get_guards()
```

## Bagian 3 — Kode Nyata Frontend (Utuh Beserta Nomor Baris)

### `frontend-v2/src/api/payroll.js` (baris 4–20: seluruh fungsi employee & worker)
```javascript
   4: // ── Employees (Karyawan Tetap) ─────────────────────────────────────
   5: export const getEmployees    = (activeOnly = 1) => GET(`/payroll/employees?active_only=${activeOnly}`);
   6: export const getEmployee     = (kode)        => GET(`/payroll/employees/${kode}`);
   7: export const createEmployee  = (body)        => POST('/payroll/employees', body);
   8: export const updateEmployee  = (kode, body)  => PUT(`/payroll/employees/${kode}`, body);
   9: export const deleteEmployee  = (kode)        => DEL(`/payroll/employees/${kode}`);
  10: // [OVERRIDE FROZEN SECTION — T-17 K-21: Reactivate employee & worker]
  11: export const reactivateEmployee = (kode)   => PUT(`/payroll/employees/${kode}/reactivate`, {});
  12: 
  13: // ── Workers (Tukang/Pekerja Lapangan) ─────────────────────────────
  14: export const getWorkers      = (activeOnly = 1) => GET(`/payroll/workers?active_only=${activeOnly}`);
  15: export const getWorker       = (kode)        => GET(`/payroll/workers/${kode}`);
  16: export const createWorker    = (body)        => POST('/payroll/workers', body);
  17: export const updateWorker    = (kode, body)  => PUT(`/payroll/workers/${kode}`, body);
  18: export const deleteWorker    = (kode)        => DEL(`/payroll/workers/${kode}`);
  19: export const reactivateWorker = (kode)     => PUT(`/payroll/workers/${kode}/reactivate`, {});
  20: 
```

### `frontend-v2/src/pages/WorkersPage.jsx`
#### Import (baris 1–16)
```jsx
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput, MaskedInput, CreatableCombobox } from '../components/ui';
   3: // =======================================================================
   4: // [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
   5: // This file is physically locked. Editing will cause Permission Denied.
   6: // =======================================================================
   7: import { useState, useEffect, useCallback, useMemo } from 'react';
   8: import { Card, Button } from '../components/ui';
   9: import { useToast } from '../context/ToastContext';
  10: import { useAuth } from '../context/AuthContext';
  11: // [OVERRIDE FROZEN SECTION — T-17 K-21: Aktifkan kembali deleteWorker & reactivateWorker]
  12: import { getWorkers, getWorker, createWorker, updateWorker, deleteWorker, reactivateWorker } from '../api/payroll';
  13: import { exportMasterDataPdf } from '../api/reports';
  14: import { getTaxPtkpList } from '../api/tax';
  15: import { getSettings } from '../api/settings';
  16: 
```

#### `ViewPanel` & tombol aksi `Edit`, `Nonaktifkan`, `Aktifkan Kembali` (baris 83–146)
```jsx
  83: function ViewPanel({ worker, onEdit, onDelete, onReactivate, deleting, reactivating, ptkpList = [], disabled = false, canEdit = true, canDelete = true }) {
  84:   const [tab, setTab] = useState('identitas');
  85:   const fmt = (val) => val || '—';
  86: 
  87:   const ptkpObj = ptkpList.find(o => o.kode === worker.status_ptkp);
  88:   const ptkpLabel = worker.status_ptkp 
  89:     ? `${worker.status_ptkp} — ${ptkpObj?.label || ''}`
  90:     : fmt(worker.status_ptkp);
  91: 
  92:   return (
  93:     <div className="flex flex-col h-full fade-in">
  94:       {/* Header Profile Card (Modern & Prominent) */}
  95:       <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between p-6 bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-xl shadow-xs gap-4 mb-4">
  96:         <div className="flex items-center gap-5 min-w-0">
  97:           <div className="w-16 h-16 rounded-full bg-[var(--color-bg)] border-2 border-[var(--color-border)] flex items-center justify-center overflow-hidden shrink-0 shadow-sm">
  98:             {worker.foto_ktp ? (
  99:               <img src={worker.foto_ktp} alt={worker.nama} className="w-full h-full object-cover" />
 100:             ) : (
 101:               <div className="w-full h-full bg-gradient-to-tr from-[var(--color-primary)] to-[var(--color-info)] flex items-center justify-center text-white text-2xl font-bold">
 102:                 {worker.nama ? worker.nama.charAt(0).toUpperCase() : '👷'}
 103:               </div>
 104:             )}
 105:           </div>
 106:           <div className="min-w-0 flex-1">
 107:             <div className="flex items-center gap-2 mb-1 flex-wrap">
 108:               <h2 className="text-2xl font-extrabold text-[var(--color-foreground)] leading-tight truncate m-0">
 109:                 {worker.nama}
 110:               </h2>
 111:               <span className="text-xs font-mono font-bold px-2 py-0.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded text-[var(--color-muted)] shadow-xs">
 112:                 {worker.kode}
 113:               </span>
 114:             </div>
 115:             <div className="flex flex-wrap items-center gap-2 text-xs mt-2">
 116:               {worker.keahlian && (
 117:                 <span className="px-2.5 py-1 bg-[var(--color-primary)]/10 text-[var(--color-primary)] rounded-md font-semibold flex items-center gap-1">
 118:                   🛠️ {worker.keahlian}
 119:                 </span>
 120:               )}
 121:               <StatusBadge status={worker.status} isActive={worker.is_active} />
 122:               <span className="px-2.5 py-1 bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-muted)] rounded-md font-medium">
 123:                 📋 {worker.jenis_pegawai || 'Harian'}
 124:               </span>
 125:             </div>
 126:           </div>
 127:         </div>
 128:         <div className="flex items-center gap-2 self-end sm:self-center shrink-0">
 129:           {canEdit && (
 130:             <Button variant="secondary" size="sm" onClick={onEdit} disabled={disabled}>✏️ Edit</Button>
 131:           )}
 132:           {(worker.status === 'Aktif' && worker.is_active !== 0) ? (
 133:             canDelete && (
 134:               <Button variant="outline" size="sm" onClick={onDelete} disabled={disabled} loading={deleting === worker.kode} className="text-[var(--color-red)] border-[var(--color-red)]/30 hover:bg-[var(--color-red-light)] dark:hover:bg-rose-900/20">
 135:                 Nonaktifkan
 136:               </Button>
 137:             )
 138:           ) : (
 139:             canEdit && (
 140:               <Button variant="primary" size="sm" onClick={() => onReactivate && onReactivate(worker)} disabled={disabled} loading={reactivating === worker.kode}>
 141:                 Aktifkan Kembali
 142:               </Button>
 143:             )
 144:           )}
 145:         </div>
 146:       </div>
```

#### Hook RBAC `useAuth` / `effective_permissions` (baris 638–655)
```jsx
 638: export default function WorkersPage() {
 639:   const { toast } = useToast();
 640:   const { user } = useAuth();
 641:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
 642:   const effPerms = user?.effective_permissions;
 643:   const hasPerm = useCallback(
 644:     (action) => {
 645:       if (isReserved || effPerms === '*') return true;
 646:       if (!effPerms || typeof effPerms !== 'object') return false;
 647:       const perms = effPerms.payroll;
 648:       return Array.isArray(perms) && perms.includes(action);
 649:     },
 650:     [isReserved, effPerms]
 651:   );
 652:   const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
 653:   const canEdit   = useMemo(() => hasPerm('edit'), [hasPerm]);
 654:   const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);
 655: 
```

#### `confirmDeleteAction` & `handleReactivate` (baris 775–814)
```jsx
 775:   const confirmDeleteAction = async () => {
 776:     if (loading || loadError) {
 777:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
 778:       return;
 779:     }
 780:     if (!selectedWorker) return;
 781:     setDeleting(selectedWorker.kode);
 782:     try {
 783:       // [OVERRIDE FROZEN SECTION — T-17 K-21: Panggil DELETE /payroll/workers/{kode} via deleteWorker]
 784:       await deleteWorker(selectedWorker.kode);
 785:       toast(`Pekerja ${selectedWorker.nama} dinonaktifkan.`, 'success');
 786:       setShowDeleteConfirm(false);
 787:       setSelected(null);
 788:       setPanelMode(null);
 789:       load();
 790:     } catch (e) {
 791:       toast(e?.message || 'Gagal menonaktifkan pekerja', 'error');
 792:     } finally {
 793:       setDeleting(null);
 794:     }
 795:   };
 796: 
 797:   const handleReactivate = async (worker) => {
 798:     if (loading || loadError) {
 799:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
 800:       return;
 801:     }
 802:     if (!worker) return;
 803:     setReactivating(worker.kode);
 804:     try {
 805:       await reactivateWorker(worker.kode);
 806:       toast(`Pekerja ${worker.nama} berhasil diaktifkan kembali.`, 'success');
 807:       setSelected(prev => (prev && prev.kode === worker.kode ? { ...prev, status: 'Aktif', is_active: 1 } : prev));
 808:       load();
 809:     } catch (e) {
 810:       toast(e?.message || 'Gagal mengaktifkan kembali pekerja', 'error');
 811:     } finally {
 812:       setReactivating(null);
 813:     }
 814:   };
```

#### Tombol `+ Pekerja` (baris 826–838)
```jsx
 826:             <div className="flex gap-2">
 827:               <Button size="sm" variant="secondary" onClick={async () => {
 828:                 try {
 829:                   await exportMasterDataPdf('worker');
 830:                 } catch (err) {
 831:                   toast(err?.message || 'Gagal mengekspor PDF', 'error');
 832:                 }
 833:               }}>📄 Ekspor</Button>
 834:               {canCreate && (
 835:                 <Button size="sm" onClick={handleCreate} disabled={loading || !!loadError}>+ Pekerja</Button>
 836:               )}
 837:             </div>
 838:           </div>
```

#### Modal Konfirmasi Nonaktifkan Pekerja (baris 1068–1095)
```jsx
1068:         {/* Delete Confirmation Modal */}
1069:         {showDeleteConfirm && selectedWorker && (
1070:           <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
1071:             <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
1072:               <div className="flex items-center gap-3 mb-3">
1073:                 <span className="text-2xl">⚠️</span>
1074:                 <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Pekerja?</h4>
1075:               </div>
1076:               <p className="text-sm text-[var(--color-foreground)] mb-2">
1077:                 Anda yakin ingin menonaktifkan pekerja <strong className="font-bold">{selectedWorker.nama}</strong> ({selectedWorker.kode})?
1078:               </p>
1079:               <p className="text-xs text-[var(--color-muted)] mb-5">
1080:                 Data historis upah lapangan tidak akan hilang, namun pekerja tidak akan muncul lagi di pemanggilan aktif.
1081:               </p>
1082:               <div className="flex justify-end gap-2">
1083:                 <Button size="sm" variant="outline" onClick={() => setShowDeleteConfirm(false)}>
1084:                   Batal
1085:                 </Button>
1086:                 <Button size="sm" variant="danger" onClick={confirmDeleteAction} loading={Boolean(deleting)}>
1087:                   Ya, Nonaktifkan
1088:                 </Button>
1089:               </div>
1090:             </Card>
1091:           </div>
1092:         )}
1093:       </div>
1094:     </div>
1095:   );
```

### `frontend-v2/src/pages/EmployeesPage.jsx`
#### Import (baris 1–16)
```jsx
   1: import { formatRp } from '../utils/format';
   2: import { CurrencyInput, MaskedInput } from '../components/ui';
   3: // [FULL FROZEN FILE] - Do not modify without OVERRIDE FROZEN FUNCTION
   4: // =======================================================================
   5: // [AI CONTEXT] ACTIVE DATABASE TABLES: employees
   6: // =======================================================================
   7: import { useState, useEffect, useCallback, useMemo } from 'react';
   8: import { Card, Button, CreatableCombobox } from '../components/ui';
   9: import { useToast } from '../context/ToastContext';
  10: import { useAuth } from '../context/AuthContext';
  11: import { getEmployees, createEmployee, updateEmployee, deleteEmployee, reactivateEmployee } from '../api/payroll';
  12: // import { getCoaList } from '../api/coa'; // ARCHIVED: unused
  13: import { exportMasterDataPdf } from '../api/reports';
  14: import { getTaxPtkpList } from '../api/tax';
  15: import { getSettings } from '../api/settings';
  16: 
```

#### `ViewPanel` & tombol aksi `Nonaktifkan`, `Aktifkan Kembali`, `Edit Data` (baris 101–144)
```jsx
 101: function ViewPanel({ emp, onEdit, onDelete, onReactivate, deleting, reactivating, ptkpList = [], disabled = false, canEdit = true, canDelete = true }) {
 102:   const [tab, setTab] = useState('identitas');
 103:   const ptkpObj = ptkpList.find(o => o.kode === emp.status_ptkp);
 104:   const ptkpLabel = emp.status_ptkp ? `${emp.status_ptkp} — ${ptkpObj?.label || ''}` : '—';
 105: 
 106:   return (
 107:     <div className="flex flex-col h-full fade-in">
 108:       {/* Header Profile */}
 109:       <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-2 p-6 rounded-2xl bg-[var(--color-bg-alt)] border border-[var(--color-border)] shadow-sm gap-4">
 110:         <div className="flex items-center gap-5">
 111:           <div className="w-16 h-16 rounded-full bg-gradient-to-tr from-[var(--color-primary)] to-[var(--color-info)] flex items-center justify-center text-white text-2xl font-extrabold shadow-lg shrink-0 border-2 border-[var(--color-bg)]">
 112:             {emp.nama ? emp.nama.charAt(0).toUpperCase() : '?'}
 113:           </div>
 114:           <div>
 115:             <div className="flex items-center gap-2 mb-1.5">
 116:               <StatusBadge status={emp.status} />
 117:               <span className="text-xs font-mono-num font-bold text-[var(--color-muted)] bg-[var(--color-bg)] px-2 py-0.5 rounded-md border border-[var(--color-border)] shadow-sm">{emp.kode}</span>
 118:             </div>
 119:             <h3 className="text-2xl font-extrabold text-[var(--color-foreground)] leading-tight tracking-tight">{emp.nama}</h3>
 120:             <p className="text-sm font-medium text-[var(--color-muted)] mt-1">
 121:               {fmt(emp.jabatan)} {emp.jabatan && emp.divisi ? <span className="mx-2 opacity-40">•</span> : ''} {fmt(emp.divisi)}
 122:             </p>
 123:           </div>
 124:         </div>
 125:         <div className="flex items-center gap-2 shrink-0 self-end sm:self-auto">
 126:           {(emp.status === 'Aktif' && emp.is_active !== 0) ? (
 127:             canDelete && (
 128:               <Button size="sm" variant="ghost" onClick={() => onDelete(emp)}
 129:                 loading={deleting === emp.kode}
 130:                 disabled={disabled}
 131:                 className="text-[var(--color-error)] hover:bg-[var(--color-red-light)] dark:hover:bg-rose-900/20 border border-transparent hover:border-[color-mix(in_srgb,var(--color-error)_30%,transparent)]">Nonaktifkan</Button>
 132:             )
 133:           ) : (
 134:             canEdit && (
 135:               <Button size="sm" variant="primary" onClick={() => onReactivate && onReactivate(emp)}
 136:                 loading={reactivating === emp.kode}
 137:                 disabled={disabled}>Aktifkan Kembali</Button>
 138:             )
 139:           )}
 140:           {canEdit && (
 141:             <Button size="sm" onClick={onEdit} disabled={disabled} className="shadow-md">✏️ Edit Data</Button>
 142:           )}
 143:         </div>
 144:       </div>
```

#### Hook RBAC `useAuth` / `effective_permissions` (baris 758–775)
```jsx
 758: export default function EmployeesPage() {
 759:   const { toast } = useToast();
 760:   const { user } = useAuth();
 761:   const isReserved = user?.role === 'owner' || user?.role === 'admin';
 762:   const effPerms = user?.effective_permissions;
 763:   const hasPerm = useCallback(
 764:     (action) => {
 765:       if (isReserved || effPerms === '*') return true;
 766:       if (!effPerms || typeof effPerms !== 'object') return false;
 767:       const perms = effPerms.payroll;
 768:       return Array.isArray(perms) && perms.includes(action);
 769:     },
 770:     [isReserved, effPerms]
 771:   );
 772:   const canCreate = useMemo(() => hasPerm('create'), [hasPerm]);
 773:   const canEdit   = useMemo(() => hasPerm('edit'), [hasPerm]);
 774:   const canDelete = useMemo(() => hasPerm('delete'), [hasPerm]);
 775: 
```

#### Fungsi `load` / `getEmployees(0)` & filter status (baris 793–863)
```jsx
 793:   const load = useCallback(() => {
 794:     setLoading(true);
 795:     Promise.allSettled([
 796:       getEmployees(0),
 797:       getTaxPtkpList(),
 798:       getSettings()
 799:     ])
 800:       .then(([empRes, ptkpRes, settRes]) => {
 801:         const errors = [];
 802:         if (empRes.status === 'fulfilled') {
 803:           const val = empRes.value;
 804:           setRows(Array.isArray(val) ? val : (val?.data || []));
 805:         } else {
 806:           errors.push(`Daftar karyawan: ${empRes.reason?.message || 'Gagal memuat'}`);
 807:         }
 808: 
 809:         if (ptkpRes.status === 'fulfilled') {
 810:           const val = ptkpRes.value;
 811:           setPtkpList(Array.isArray(val) ? val : (val?.data || []));
 812:         } else {
 813:           errors.push(`Master PTKP: ${ptkpRes.reason?.message || 'Gagal memuat'}`);
 814:         }
 815: 
 816:         if (settRes.status === 'fulfilled') {
 817:           const sVal = settRes.value?.data || settRes.value || {};
 818:           const rawFlag = sVal.status_pemotong_pph21;
 819:           setIsPemotongPPh21(String(rawFlag ?? '1').trim() === '1');
 820:         }
 821: 
 822:         if (errors.length > 0) {
 823:           const combinedMsg = errors.join('; ');
 824:           setLoadError(combinedMsg);
 825:           toast(combinedMsg, 'error');
 826:         } else {
 827:           setLoadError(null);
 828:         }
 829:       })
 830:       .catch((e) => {
 831:         const msg = e?.message || 'Gagal memuat data karyawan atau master PTKP';
 832:         setLoadError(msg);
 833:         toast(msg, 'error');
 834:       })
 835:       .finally(() => setLoading(false));
 836:   }, [toast]);
 837: 
 838:   useEffect(() => {
 839:     const timer = window.setTimeout(load, 0);
 840:     return () => window.clearTimeout(timer);
 841:   }, [load]);
 842: 
 843:   // [OVERRIDE FROZEN FUNCTION] 2026-09-08: RESTORASI blok orkestrasi CRUD
 844:   // Sumber kebenaran: git f3d1ec5~1 (versi terakhir sehat; blok hilang saat
 845:   // refaktor f3d1ec5). Perbaikan minimal atas blok asli:
 846:   // (a) key token -> gl_token agar selaras client.js.
 847:   const COMMON_BANKS = ['BCA', 'MANDIRI', 'BNI', 'BRI', 'BSI', 'CIMB NIAGA', 'DANAMON', 'PERMATA', 'BTN', 'PANIN', 'OCBC NISP', 'MEGA', 'BTPN / JENIUS', 'BANK JAGO', 'SEABANK'];
 848:   const uniqueDivisi = Array.from(new Set(rows.map(r => r.divisi).filter(Boolean))).sort();
 849:   const uniqueJabatan = Array.from(new Set(rows.map(r => r.jabatan).filter(Boolean))).sort();
 850:   const uniqueBank = Array.from(new Set([...COMMON_BANKS, ...rows.map(r => r.bank_nama).filter(Boolean)])).sort();
 851: 
 852:   const filtered = rows.filter((r) => {
 853:     const matchSearch = !search ||
 854:       r.nama?.toLowerCase().includes(search.toLowerCase()) ||
 855:       r.kode?.toLowerCase().includes(search.toLowerCase()) ||
 856:       r.jabatan?.toLowerCase().includes(search.toLowerCase());
 857: 
 858:     const matchStatus = filterStatus === 'Semua' || r.status === filterStatus;
 859:     const matchDivisi = !filterDivisi || r.divisi === filterDivisi;
 860: 
 861:     return matchSearch && matchStatus && matchDivisi;
 862:   });
 863: 
```

#### `handleDelete`, `confirmDeleteAction`, & `handleReactivate` (baris 1022–1069)
```jsx
1022:   const handleDelete = async (emp) => {
1023:     if (loading || loadError) {
1024:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
1025:       return;
1026:     }
1027:     if (!emp) return;
1028:     setShowDeleteConfirm(true);
1029:   };
1030: 
1031:   const confirmDeleteAction = async () => {
1032:     if (loading || loadError) {
1033:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
1034:       return;
1035:     }
1036:     if (!selectedEmployee) return;
1037:     setDeleting(selectedEmployee.kode);
1038:     try {
1039:       await deleteEmployee(selectedEmployee.kode);
1040:       toast('Karyawan berhasil dinonaktifkan/dihapus', 'success');
1041:       setSelected(null);
1042:       setPanelMode(null);
1043:       setShowDeleteConfirm(false);
1044:       load();
1045:     } catch (e) {
1046:       toast(e?.message || 'Gagal menghapus', 'error');
1047:     } finally {
1048:       setDeleting(null);
1049:     }
1050:   };
1051: 
1052:   const handleReactivate = async (emp) => {
1053:     if (loading || loadError) {
1054:       toast(loading ? 'Operasi diblokir: sedang memuat data.' : `Operasi diblokir: ${loadError}.`, 'error');
1055:       return;
1056:     }
1057:     if (!emp) return;
1058:     setReactivating(emp.kode);
1059:     try {
1060:       await reactivateEmployee(emp.kode);
1061:       toast(`Karyawan ${emp.nama} berhasil diaktifkan kembali.`, 'success');
1062:       setSelected(prev => (prev && prev.kode === emp.kode ? { ...prev, status: 'Aktif', is_active: 1 } : prev));
1063:       load();
1064:     } catch (e) {
1065:       toast(e?.message || 'Gagal mengaktifkan kembali karyawan', 'error');
1066:     } finally {
1067:       setReactivating(null);
1068:     }
1069:   };
```

#### Tombol `+ Karyawan` (baris 1104–1116)
```jsx
1104:             <div className="flex gap-2">
1105:               <Button size="sm" variant="secondary" onClick={async () => {
1106:                 try {
1107:                   await exportMasterDataPdf('employee');
1108:                 } catch (err) {
1109:                   toast(err?.message || 'Gagal mengekspor PDF', 'error');
1110:                 }
1111:               }}>📄 Ekspor</Button>
1112:               {canCreate && (
1113:                 <Button size="sm" onClick={handleStartAdd} disabled={loading || !!loadError}>+ Karyawan</Button>
1114:               )}
1115:             </div>
1116:           </div>
```

#### Modal Konfirmasi Nonaktifkan Karyawan (baris 1282–1309)
```jsx
1282:       {/* Modal Konfirmasi Hapus / Nonaktifkan Karyawan (E-6) */}
1283:       {showDeleteConfirm && selectedEmployee && (
1284:         <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center fade-in">
1285:           <Card padding="md" className="max-w-md w-full bg-[var(--color-bg)] border border-[var(--color-border)] shadow-xl">
1286:             <div className="flex items-center gap-3 mb-3">
1287:               <span className="text-2xl">⚠️</span>
1288:               <h4 className="text-lg font-bold text-[var(--color-red)]">Nonaktifkan Karyawan?</h4>
1289:             </div>
1290:             <p className="text-sm text-[var(--color-foreground)] mb-2">
1291:               Anda yakin ingin menonaktifkan karyawan <strong className="font-bold">{selectedEmployee.nama}</strong> ({selectedEmployee.kode})?
1292:             </p>
1293:             <p className="text-xs text-[var(--color-muted)] mb-5">
1294:               Data historis penggajian tidak akan hilang, namun karyawan tidak akan muncul lagi di pemanggilan aktif.
1295:             </p>
1296:             <div className="flex justify-end gap-2">
1297:               <Button size="sm" variant="outline" onClick={() => setShowDeleteConfirm(false)}>
1298:                 Batal
1299:               </Button>
1300:               <Button size="sm" variant="danger" onClick={confirmDeleteAction} loading={Boolean(deleting)}>
1301:                 Ya, Nonaktifkan
1302:               </Button>
1303:             </div>
1304:           </Card>
1305:         </div>
1306:       )}
1307:     </div>
1308:   );
1309: }
```

## Bagian 4 — Kode Nyata Test Suite (`tests/test_t17_worker_deactivate.py`)
```python
   1: import shutil
   2: import sqlite3
   3: import pytest
   4: from fastapi import Depends, FastAPI
   5: from fastapi.responses import JSONResponse
   6: from fastapi.testclient import TestClient
   7: 
   8: import core.database as core_database
   9: import routes.misc_api as misc_api
  10: from core.auth import get_current_user, is_csrf_violation, require_module
  11: from core.auth_login import create_token, hash_password
  12: from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
  13: from core.permissions import ensure_default_templates
  14: from migrations.runner import _create_database, _seed_data
  15: from routes import AUTH_ROUTER, GL_ROUTERS
  16: 
  17: 
  18: def _build_template_db(db_file: str) -> None:
  19:     conn = sqlite3.connect(db_file)
  20:     conn.row_factory = None
  21:     adapter = _SQLiteAdapter(conn)
  22:     _create_database(adapter)
  23:     _seed_data(adapter)
  24: 
  25:     adapter.execute(
  26:         "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
  27:         (10000, "PST", "Kantor Pusat Test", 1),
  28:     )
  29:     adapter.execute(
  30:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10000')"
  31:     )
  32:     adapter.execute(
  33:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10000')"
  34:     )
  35:     adapter.execute(
  36:         "INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', 'test-secret-t17-key-0123456789abcdef')"
  37:     )
  38:     ensure_default_templates(adapter)
  39: 
  40:     # Seed workers (regular worker & active mandor) + employee
  41:     adapter.execute(
  42:         """INSERT OR IGNORE INTO workers
  43:            (kode, nama, keahlian, status, is_active, branch_id)
  44:            VALUES
  45:            ('WRK-T17-01', 'Tukang Biasa', 'Sipil', 'Aktif', 1, 10000),
  46:            ('WRK-T17-M1', 'Mandor Aktif', 'Mandor', 'Aktif', 1, 10000)"""
  47:     )
  48:     adapter.execute(
  49:         """INSERT OR IGNORE INTO labor_groups
  50:            (id, kode, nama, mandor_worker_kode, is_active, branch_id)
  51:            VALUES (1, 'GRP-T17', 'Grup Mandor T17', 'WRK-T17-M1', 1, 10000)"""
  52:     )
  53:     adapter.execute(
  54:         """INSERT OR IGNORE INTO employees
  55:            (kode, nama, jabatan, divisi, status, is_active, branch_id)
  56:            VALUES ('EMP-T17-01', 'Karyawan Uji', 'Staf', 'FIN', 'Aktif', 1, 10000)"""
  57:     )
  58: 
  59:     # Custom template without can_delete on payroll (but has can_edit=1)
  60:     adapter.execute(
  61:         """INSERT OR IGNORE INTO users
  62:            (username, nama, password_hash, role, is_active, branch_id, created_by)
  63:            VALUES ('TPL:PayrollNoDel', 'PayrollNoDel', '', 'template', 0, 10000, 'system')"""
  64:     )
  65:     no_del_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:PayrollNoDel'").fetchone()
  66:     adapter.execute(
  67:         """INSERT OR IGNORE INTO user_permissions
  68:            (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
  69:            VALUES (?, 'payroll', 10000, 1, 1, 1, 0, 0, 0, 'system')""",
  70:         (no_del_tpl["id"],),
  71:     )
  72: 
  73:     # Custom template view-only on payroll (can_edit=0, can_delete=0)
  74:     adapter.execute(
  75:         """INSERT OR IGNORE INTO users
  76:            (username, nama, password_hash, role, is_active, branch_id, created_by)
  77:            VALUES ('TPL:PayrollViewOnly', 'PayrollViewOnly', '', 'template', 0, 10000, 'system')"""
  78:     )
  79:     view_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:PayrollViewOnly'").fetchone()
  80:     adapter.execute(
  81:         """INSERT OR IGNORE INTO user_permissions
  82:            (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
  83:            VALUES (?, 'payroll', 10000, 1, 0, 0, 0, 0, 0, 'system')""",
  84:         (view_tpl["id"],),
  85:     )
  86: 
  87:     pw = hash_password("Password123!")
  88:     adapter.execute(
  89:         """INSERT OR IGNORE INTO users
  90:            (username, nama, password_hash, role, is_active, branch_id, created_by)
  91:            VALUES
  92:            ('admin_t17', 'Admin T17', ?, 'admin', 1, 10000, 'system'),
  93:            ('nodel_t17', 'NoDel T17', ?, 'PayrollNoDel', 1, 10000, 'system'),
  94:            ('view_t17', 'View T17', ?, 'PayrollViewOnly', 1, 10000, 'system')""",
  95:         (pw, pw, pw),
  96:     )
  97: 
  98:     conn.commit()
  99:     conn.close()
 100: 
 101: 
 102: def _create_test_app() -> FastAPI:
 103:     test_app = FastAPI(title="coffee.co GL (T-17 Test)")
 104: 
 105:     @test_app.middleware("http")
 106:     async def _csrf_mw(request, call_next):
 107:         if is_csrf_violation(request):
 108:             return JSONResponse(status_code=403, content={"detail": "CSRF validation failed."})
 109:         return await call_next(request)
 110: 
 111:     for item in GL_ROUTERS:
 112:         if isinstance(item, tuple):
 113:             router, module_key = item
 114:             if getattr(router, "prefix", "") == "/api/health":
 115:                 test_app.include_router(router)
 116:                 continue
 117:             deps = [Depends(get_current_user)]
 118:             if module_key:
 119:                 deps.append(Depends(require_module(module_key)))
 120:             test_app.include_router(router, dependencies=deps)
 121:         else:
 122:             test_app.include_router(item, dependencies=[Depends(get_current_user)])
 123: 
 124:     test_app.include_router(AUTH_ROUTER)
 125:     return test_app
 126: 
 127: 
 128: app = _create_test_app()
 129: 
 130: 
 131: @pytest.fixture(scope="session")
 132: def template_db_path(tmp_path_factory):
 133:     base = tmp_path_factory.mktemp("t17_worker_deactivate")
 134:     db_path = str(base / "template.sqlite")
 135:     _build_template_db(db_path)
 136:     return db_path
 137: 
 138: 
 139: @pytest.fixture(autouse=True)
 140: def isolated_db(tmp_path, monkeypatch, template_db_path):
 141:     test_db = str(tmp_path / "test_t17.sqlite")
 142:     shutil.copy2(template_db_path, test_db)
 143:     monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
 144:     monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
 145:     monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
 146:     invalidate_schema_cache()
 147:     yield test_db
 148:     invalidate_schema_cache()
 149: 
 150: 
 151: def _auth_headers(username: str) -> dict[str, str]:
 152:     with db() as c:
 153:         token = create_token(username, "test-secret-t17-key-0123456789abcdef", c=c)
 154:     return {"Authorization": f"Bearer {token}"}
 155: 
 156: 
 157: def test_01_deactivate_worker_and_employee_success():
 158:     client = TestClient(app)
 159:     headers = _auth_headers("admin_t17")
 160: 
 161:     # Deactivate worker via DELETE /api/payroll/workers/{kode}
 162:     res_w = client.delete("/api/payroll/workers/WRK-T17-01", headers=headers)
 163:     assert res_w.status_code == 200, res_w.text
 164:     assert res_w.json()["ok"] is True
 165: 
 166:     # Deactivate employee via DELETE /api/payroll/employees/{kode}
 167:     res_e = client.delete("/api/payroll/employees/EMP-T17-01", headers=headers)
 168:     assert res_e.status_code == 200, res_e.text
 169:     assert res_e.json()["ok"] is True
 170: 
 171:     with db() as c:
 172:         w = c.execute("SELECT status, is_active FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
 173:         assert w["is_active"] == 0 and w["status"] == "Non-Aktif"
 174:         e = c.execute("SELECT status, is_active FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
 175:         assert e["is_active"] == 0 and e["status"] == "Non-Aktif"
 176: 
 177: 
 178: def test_02_deactivate_active_mandor_rejected_400():
 179:     client = TestClient(app)
 180:     headers = _auth_headers("admin_t17")
 181: 
 182:     res = client.delete("/api/payroll/workers/WRK-T17-M1", headers=headers)
 183:     assert res.status_code == 400, res.text
 184:     assert "Mandor" in res.json()["detail"]
 185: 
 186: 
 187: def test_03_deactivate_worker_and_employee_rbac_403():
 188:     client = TestClient(app)
 189:     headers = _auth_headers("nodel_t17")
 190: 
 191:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=headers).status_code == 403
 192:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=headers).status_code == 403
 193: 
 194: 
 195: def test_04_reactivate_worker_and_employee_lifecycle_and_rbac():
 196:     client = TestClient(app)
 197:     admin_h = _auth_headers("admin_t17")
 198:     view_h  = _auth_headers("view_t17")
 199: 
 200:     # Deactivate first
 201:     assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
 202:     assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200
 203: 
 204:     # View-only user (can_edit=0) blocked 403
 205:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=view_h).status_code == 403
 206:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=view_h).status_code == 403
 207: 
 208:     # Admin reactivates both
 209:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 200
 210:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 200
 211: 
 212:     with db() as c:
 213:         w = c.execute("SELECT status, is_active FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
 214:         assert w["is_active"] == 1 and w["status"] == "Aktif"
 215:         e = c.execute("SELECT status, is_active FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
 216:         assert e["is_active"] == 1 and e["status"] == "Aktif"
 217: 
 218:     # Reactivating already-active fails 400; missing fails 404
 219:     assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 400
 220:     assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 400
 221:     assert client.put("/api/payroll/workers/NOT-EXIST/reactivate", headers=admin_h).status_code == 404
 222:     assert client.put("/api/payroll/employees/NOT-EXIST/reactivate", headers=admin_h).status_code == 404
```

## Bagian 5 — Output Mentah Terminal Penuh

### Output Penuh `py -m pytest tests/ -v`
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 95 items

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
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 11%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 12%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 13%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 14%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 15%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 16%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 17%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 18%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 20%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 21%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 22%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 23%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 24%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 25%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 26%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 27%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 28%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 29%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 30%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 31%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 32%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 33%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 34%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 35%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 36%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 37%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 38%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 41%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 42%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 43%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 44%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 46%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 48%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 49%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 50%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 51%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 52%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 53%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 54%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 55%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 56%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 57%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 58%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 60%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 61%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 62%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 63%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 64%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 65%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 66%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 67%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 68%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 69%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 70%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 71%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 72%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 73%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 74%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 75%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 76%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 77%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 78%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 80%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 81%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 82%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 83%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [ 84%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 85%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 86%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 87%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 88%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 89%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 90%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 91%]
tests/test_t16_master_coa.py::test_01_hard_delete_zero_trace_success PASSED [ 92%]
tests/test_t16_master_coa.py::test_02_hard_delete_fail_closed_guardrails PASSED [ 93%]
tests/test_t16_master_coa.py::test_03_soft_deactivate_behavior PASSED    [ 94%]
tests/test_t16_master_coa.py::test_04_rbac_enforcement PASSED            [ 95%]
tests/test_t17_worker_deactivate.py::test_01_deactivate_worker_and_employee_success PASSED [ 96%]
tests/test_t17_worker_deactivate.py::test_02_deactivate_active_mandor_rejected_400 PASSED [ 97%]
tests/test_t17_worker_deactivate.py::test_03_deactivate_worker_and_employee_rbac_403 PASSED [ 98%]
tests/test_t17_worker_deactivate.py::test_04_reactivate_worker_and_employee_lifecycle_and_rbac PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 4272 warnings
tests/test_t15_commercial_tax_summary.py: 3738 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 4300 warnings
tests/test_t06_rbac_get_guards.py: 70 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
tests/test_t15_commercial_tax_summary.py: 3782 warnings
tests/test_t16_master_coa.py: 33 warnings
tests/test_t17_worker_deactivate.py: 17 warnings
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
================ 95 passed, 16380 warnings in 70.32s (0:01:10) ================
```

### Output Penuh `npm --prefix frontend-v2 run build`
```text

> frontend-v2@0.0.0 build
> vite build

[36mvite v8.3.7 [32mbuilding client environment for production...[36m[39m
transforming...
✓ 911 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.31 kB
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
dist/assets/index-C7U1te_L.js                                                                                             2,900.32 kB │ gzip: 644.05 kB

node.exe : [33m[plugin builtin:vite-reporter] 
At line:1 char:1
+ & "C:\Program Files\nodejs/node.exe" "C:\Program Files\nodejs/node_mo ...
+ ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: ([33m[plugin builtin:vite-reporter] :String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: 
https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.[39m
[33m[33m[INEFFECTIVE_DYNAMIC_IMPORT] [0msrc/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but 
also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, 
src/api/bank.js, ..., dynamic import will not move module into another chunk.
[39m
[32m✓ built in 4.76s[39m
[33m[33m[PLUGIN_TIMINGS] [0mJavaScript callbacks ran for 3.4s of this 4.7s build (73%).
The slowest callbacks, timed inside each callback (the wait before a callback starts is excluded, the time it awaits 
is included):
  - plugin vite:prepare-out-dir renderStart (32%, 1.5s, 1 call)
Additional callback time came from the callbacks below and from callbacks under 1s.
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. 
To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (167 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
[39m
```
