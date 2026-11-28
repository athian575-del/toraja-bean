# OBSERVASI READ-ONLY TAHAP 0 — BAGIAN 0 (PRE-CHECK) & TITIK 1 (BLAST RADIUS `_apply_dp_core` / `_resolve_dp_core` + DATA HIDUP DP)

- **Tanggal Observasi:** 2026-11-23
- **Konteks Sistem:** `coffeecoGL` (`RC29-v9` / `DBV-87`) — Persiapan Perbaikan Bertahap Modul Kwitansi & Termin Kontraktor
- **Mode:** Strict Read-Only (`sqlite3.connect("file:dbx/coffee - REMBRANDT.db?mode=ro", uri=True)`)
- **Seri Laporan:** File 1 dari 6 (`261123_01` s/d `261123_06`)

---

## [BAGIAN 0] PRE-CHECK INTEGRITAS (AWAL)

### 1. SHA256 `dbx\coffee - REMBRANDT.db` (SEBELUM)
```text
PS C:\Users\athia\Documents\00CEPLOK 1> Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256

Algorithm       Hash                                                                   Path
---------       ----                                                                   ----
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...
```
Status: Identik 100% dengan baseline wajib (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).

### 2. `git status --short` (SEBELUM)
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
 M Build-Server.ps1
 M "FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md"
 M MASTER_INDEX.txt
 M TEMPLATES/kwitansi_termin_kontraktor.html
 D TOOLKITs/DOC_Data_Seeding_Engine.md
 D TOOLKITs/DOC_Standalone_DB_Switcher.md
 D TOOLKITs/GITBACKUP.bat
 D TOOLKITs/README.md
 M banking/routes/bank_api_router.py
 M banking/services/import_service.py
 M config/module-registry.json
 M config/seed_inventory.json
 M config/seed_manifest.json
 M config/seed_module_registry.json
 M config/seed_settings.json
 M core/auth.py
 M core/db_adapter.py
 M core/idempotency.py
 M core/inventory_valuation.py
 M core/journal_service.py
 M core/numbering.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M core/settings.py
 M core/tax_helper.py
 M core/tax_policy.py
 M core/tax_settlement_service.py
 M core/utils/__init__.py
 M docs/CHANGELOG.md
 M docs/MASTER_MAP_DB.md
 M docs/MASTER_MAP_FLOW.md
 M docs/MASTER_MAP_MODULES.md
 M docs/PARKED_TASKS.md
 M frontend-v2/index.html
 M frontend-v2/package-lock.json
 M frontend-v2/package.json
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/bank_reconciliation.js
 M frontend-v2/src/api/cash.js
 M frontend-v2/src/api/coa.js
 M frontend-v2/src/api/contractor_billing.js
 M frontend-v2/src/api/customer_dp.js
 M frontend-v2/src/api/payroll.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/api/tax.js
 M frontend-v2/src/components/CoaSelect.jsx
 M frontend-v2/src/components/CommercialInvoicePreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SalesReceiptPreviewModal.jsx
 M frontend-v2/src/components/settings/AccountingSettingsTab.jsx
 M frontend-v2/src/components/settings/ModulesSettingsTab.jsx
 M frontend-v2/src/components/ui/CurrencyInput.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/index.css
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/layouts/Topbar.jsx
 M frontend-v2/src/pages/AsetDaftarPage.jsx
 M frontend-v2/src/pages/BankAccountsPage.jsx
 M frontend-v2/src/pages/BankImportPage.jsx
 M frontend-v2/src/pages/BankReconciliationPage.jsx
 M frontend-v2/src/pages/COAPage.jsx
 M frontend-v2/src/pages/ContractorBillingPage.jsx
 M frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
 M frontend-v2/src/pages/DasarPajakPage.jsx
 M frontend-v2/src/pages/DbStructPage.jsx
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/EmployeesPage.jsx
 M frontend-v2/src/pages/ExecutiveProjectCashPage.jsx
 M frontend-v2/src/pages/FieldUpahPage.jsx
 M frontend-v2/src/pages/GajiKantorPage.jsx
 M frontend-v2/src/pages/GajiMingguanPage.jsx
 M frontend-v2/src/pages/InventoryCategoriesPage.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M frontend-v2/src/pages/KasKecilLaporanPage.jsx
 M frontend-v2/src/pages/KasKecilPage.jsx
 M frontend-v2/src/pages/KasKeluarPage.jsx
 M frontend-v2/src/pages/KasMasukPage.jsx
 M frontend-v2/src/pages/LaporanPajakGajiPage.jsx
 M frontend-v2/src/pages/LoginPage.jsx
 M frontend-v2/src/pages/NeracaPage.jsx
 M frontend-v2/src/pages/PayrollPaymentsPage.jsx
 M frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/RekapPajakPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M frontend-v2/src/pages/SalesInvoicesPage.jsx
 M frontend-v2/src/pages/SalesPaymentsPage.jsx
 M frontend-v2/src/pages/SettingsPage.jsx
 M frontend-v2/src/pages/TrialBalancePage.jsx
 M frontend-v2/src/pages/TutupBukuPage.jsx
 M frontend-v2/src/pages/UpahLapanganPage.jsx
 M frontend-v2/src/pages/UserGuidePage.jsx
 M frontend-v2/src/pages/WorkersPage.jsx
 M frontend-v2/src/services/MutationEngine.js
 M frontend-v2/src/utils/format.js
 M gl_engine/policy.py
 M gl_engine/reports.py
 M main.py
 M payroll/core/tax_calculator.py
 M payroll/core/validation.py
 M payroll/domain/bpjs_calculator.py
 M payroll/domain/payroll_orchestrator.py
 M payroll/domain/pph21_calculator.py
 M payroll/repositories/employee_repo.py
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/member_repo.py
 M payroll/repositories/payroll_payment_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/repositories/worker_repo.py
 M payroll/routes/payroll_api_router.py
 M payroll/routes/payroll_payment_router.py
 M payroll/routes/pdf_api_router.py
 M payroll/services/employee_service.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/group_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/member_service.py
 M payroll/services/owner_payroll_summary_service.py
 M payroll/services/payroll_payment_service.py
 M payroll/services/project_labor_matrix_service.py
 M payroll/services/project_labor_report_service.py
 M payroll/services/upah_service.py
 M payroll/services/worker_service.py
 M rab/models.py
 M rab/repositories.py
 M rab/routes.py
 M rab/services.py
 M routes/__init__.py
 M routes/admin_routes.py
 M routes/annual_closing_routes.py
 M routes/arus_kas_api.py
 M routes/auth_api.py
 M routes/bank_account_api.py
 M routes/branches_api.py
 M routes/coa_api.py
 M routes/company_logo_api.py
 M routes/contractor_billing_api.py
 M routes/customer_dp_api.py
 M routes/customer_dp_print_api.py
 M routes/dashboard_api.py
 M routes/direct_sales_api.py
 M routes/docs_api.py
 M routes/executive_project_cash_api.py
 M routes/field_api.py
 M routes/fixed_asset_api.py
 M routes/import_routes.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/material_procurement_report_api.py
 M routes/misc_api.py
 M routes/partner_api.py
 M routes/payroll_tax_report_api.py
 M routes/period_routes.py
 M routes/petty_cash_api.py
 M routes/project_api.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/purchase_report_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
 M routes/settings_api.py
 M routes/tax_api.py
 M routes/transactions_api.py
 M seed_pilar_settings.py
 M server_err.log.old
 D tests/audit_date_quality_sweep.py
 D tests/conftest.py
 D tests/test_accounts_payable_contract.py
 D tests/test_accounts_receivable_contract.py
 D tests/test_active_cost_center_consolidation.py
 D tests/test_annual_closing_role_delegation.py
 D tests/test_arus_kas_reversal.py
 D tests/test_aset_ui_contract.py
 D tests/test_audit_3tier_fixes.py
 D tests/test_audit_service_fail_closed.py
 D tests/test_audit_trail_parameterization.py
 D tests/test_auth_change_password.py
 D tests/test_auth_heartbeat.py
 D tests/test_auth_lockout_semantics.py
 D tests/test_auth_login_logic.py
 D tests/test_auth_sessions.py
 D tests/test_backup_authorization.py
 D tests/test_balance_sheet_contract.py
 D tests/test_bank_reconciliation_quick_adjust.py
 D tests/test_bank_reconciliation_statement.py
 D tests/test_bank_ui_contract.py
 D tests/test_banking_regressions.py
 D tests/test_branch_isolation_audit.py
 D tests/test_branch_safe_trial_balance.py
 D tests/test_brief_20261028_tax_and_pkp_fixes.py
 D tests/test_buku_besar_header_recap.py
 D tests/test_business_document_renderer.py
 D tests/test_cash_bank_disbursement_print.py
 D tests/test_cash_bank_receipt_print.py
 D tests/test_cash_outward_direction_guard.py
 D tests/test_centralized_bank_claim_invariants.py
 D tests/test_coa_delete_guard.py
 D tests/test_coa_import_export_taxonomy.py
 D tests/test_coa_parser_perf.py
 D tests/test_coa_settings_parity.py
 D tests/test_coa_taxonomy.py
 D tests/test_commercial_sales_invoice.py
 D tests/test_company_logo_single_point.py
 D tests/test_contractor_billing_flow.py
 D tests/test_contractor_billing_void_and_lock.py
 D tests/test_customer_dp_alias_consolidation.py
 D tests/test_customer_dp_proforma_flow.py
 D tests/test_customer_dp_tax_withholding.py
 D tests/test_dashboard_branch_isolation.py
 D tests/test_dashboard_neraca_arus_kas_reconciliation.py
 D tests/test_dashboard_void_exclusion.py
 D tests/test_dashboard_year_dynamic.py
 D tests/test_db_selfheal.py
 D tests/test_direct_cash_sales_flow.py
 D tests/test_document_print_audit.py
 D tests/test_domain_isolation_payments.py
 D tests/test_e2e_pt_bangun_prima_mandiri.py
 D tests/test_exe_paths.py
 D tests/test_export_auth_contract.py
 D tests/test_f01_sales_revenue_ar.py
 D tests/test_f05_inventory_valuation.py
 D tests/test_f06_period_lock_exceptions.py
 D tests/test_f07_annual_closing.py
 D tests/test_f07_unlock_guard.py
 D tests/test_f09_f08_instant_cash_purchase.py
 D tests/test_f11_payroll_report_formula.py
 D tests/test_field_portal_financial_variables.py
 D tests/test_financial_visibility_and_reconciliation.py
 D tests/test_fixed_asset_controls.py
 D tests/test_fresh_db_baseline.py
 D tests/test_general_ledger_contract.py
 D tests/test_graphify_gap_closure.py
 D tests/test_head_branch_guard_consolidation.py
 D tests/test_import_export_ui_auth.py
 D tests/test_inv_categories_items_harmonization.py
 D tests/test_inv_category_jasa_harmonization.py
 D tests/test_inv_coa_resolution_consolidation.py
 D tests/test_inv_deactivate_guard.py
 D tests/test_inv_jenis_immutability.py
 D tests/test_inv_node_identity_guards.py
 D tests/test_inventory_flow_consolidation.py
 D tests/test_invoice_void_payments_filter.py
 D tests/test_journal_subledger_validation.py
 D tests/test_journal_voucher_print.py
 D tests/test_journal_zombie_cost_center.py
 D tests/test_kasbon_as_of_date.py
 D tests/test_kasbon_bank_standardization.py
 D tests/test_kasbon_draft_lifecycle.py
 D tests/test_kasbon_export_task3.py
 D tests/test_kasbon_lifecycle.py
 D tests/test_kasbon_mutasi.py
 D tests/test_kasbon_sunken_flaws_task1.py
 D tests/test_kasbon_ui_contract.py
 D tests/test_kasbon_voucher_print.py
 D tests/test_kwitansi_tax_profile_compliance.py
 D tests/test_labor_groups_audit_r2.py
 D tests/test_labor_groups_member_wiring.py
 D tests/test_menu_module_map.py
 D tests/test_no_negative_inventory.py
 D tests/test_official_sales_receipt.py
 D tests/test_owner_payroll_summary.py
 D tests/test_payment_and_dp_bank_standardization.py
 D tests/test_payment_empty_string_fk_sanitization.py
 D tests/test_payment_out_kasbon_allocation.py
 D tests/test_payroll_disbursement_slip_task4.py
 D tests/test_payroll_payment_integrity.py
 D tests/test_payroll_payment_orphan_task2.py
 D tests/test_payroll_put_void_guard_task8.py
 D tests/test_payroll_report_outputs.py
 D tests/test_payroll_reports_contract.py
 D tests/test_payroll_require_setting_fix.py
 D tests/test_payroll_task9_hardening.py
 D tests/test_payroll_tax_report.py
 D tests/test_period_closing_readiness_rigor.py
 D tests/test_period_lock_hardening.py
 D tests/test_period_lock_sod.py
 D tests/test_permission_keys.py
 D tests/test_petty_cash_bank_standardization.py
 D tests/test_petty_cash_daily_register.py
 D tests/test_petty_cash_disable_direct.py
 D tests/test_petty_cash_dual_control.py
 D tests/test_petty_cash_expense_slip.py
 D tests/test_petty_cash_funding_voucher.py
 D tests/test_petty_cash_refund_typing.py
 D tests/test_phase6.py
 D tests/test_pk_historical_cutoff_reproduce.py
 D tests/test_pk_historical_usage_cutoff.py
 D tests/test_pkp_declaration_guard.py
 D tests/test_pkp_toggle_matrix.py
 D tests/test_po_edit_sen_conversion.py
 D tests/test_po_invoice_match.py
 D tests/test_pph21_refund_nett_task7.py
 D tests/test_pph21_withholder_matrix.py
 D tests/test_pph21_ytd_task6.py
 D tests/test_ppn_rate_sync.py
 D tests/test_profit_loss_contract.py
 D tests/test_profit_loss_integration.py
 D tests/test_project_accounting_fixes.py
 D tests/test_project_labor_matrix.py
 D tests/test_project_labor_report.py
 D tests/test_project_material_return.py
 D tests/test_project_po_deadlock_guard.py
 D tests/test_project_settlement_and_profitability.py
 D tests/test_psak14_category_reclassification_guard.py
 D tests/test_purchase_ap_voucher_register.py
 D tests/test_purchase_disbursement_slip.py
 D tests/test_purchase_instant_cash_bank_claim.py
 D tests/test_purchase_nota_fisik.py
 D tests/test_purchase_order_lifecycle.py
 D tests/test_purchase_payment_controls.py
 D tests/test_purchase_project_inventory_flow.py
 D tests/test_purchase_step1_integrity.py
 D tests/test_purchase_step3_dual_tax.py
 D tests/test_purchase_step4_tax_void.py
 D tests/test_purchase_sunken_flaws_phase2.py
 D tests/test_purchase_sunken_flaws_remediation.py
 D tests/test_purchase_valuation_wiring.py
 D tests/test_purchase_warehouse_direct_asset_journal.py
 D tests/test_rab_ui_contract.py
 D tests/test_reconciliation_quick_adjust_unmatch_void.py
 D tests/test_registry_reconcile.py
 D tests/test_remediate_kas_kecil_payment_method.py
 D tests/test_rep12_material_procurement_report.py
 D tests/test_report_dp_position.py
 D tests/test_report_policy.py
 D tests/test_role_templates.py
 D tests/test_saldo_awal_balance_guard.py
 D tests/test_saldo_awal_cross_cutting_contract.py
 D tests/test_saldo_awal_money_contract.py
 D tests/test_sales_counter_audit_fixes.py
 D tests/test_sales_invoice_lines_inventory_sync.py
 D tests/test_sales_invoice_pph_withholding.py
 D tests/test_sales_invoice_void_cascade.py
 D tests/test_sales_invoice_write_path_integrity.py
 D tests/test_sales_payment_bank_claim.py
 D tests/test_sales_payment_dp_isolation.py
 D tests/test_sales_payment_input_integrity.py
 D tests/test_sales_tax_routing_fix.py
 D tests/test_settings_audit.py
 D tests/test_setup_node_claiming.py
 D tests/test_sidebar_backup_action.py
 D tests/test_sidebar_contract.py
 D tests/test_sunken_flaw_36_petty_cash_balance.py
 D tests/test_task1_ap_pk_gl_checklist.py
 D tests/test_task1_full_verification.py
 D tests/test_task1_pk_lifecycle.py
 D tests/test_task4_kasbon_period_close_non_blocking.py
 D tests/test_task5_worker_deduction_slot.py
 D tests/test_task6_dynamic_tax_regime.py
 D tests/test_task7_bank_recon_staging_separation.py
 D tests/test_tax_api_ter_and_lock.py
 D tests/test_tax_comprehensive_audit_closure.py
 D tests/test_tax_dpp_and_rounding_alignment.py
 D tests/test_tax_ledger_offset_and_closure.py
 D tests/test_tax_profile_tier_and_lock.py
 D tests/test_tax_purchase_and_pkp_temporal_verification.py
 D tests/test_tax_remediation_fiscal_flow.py
 D tests/test_tax_remediation_strict.py
 D tests/test_tax_remediation_tasks_1_to_6.py
 D tests/test_tax_report_contract.py
 D tests/test_tax_rounding_harmonization.py
 D tests/test_tax_settlement_bank_standardization.py
 D tests/test_tax_task7_task8_streamlined.py
 D tests/test_template_matrix_fix.py
 D tests/test_trial_balance_cumulative.py
 D tests/test_tutup_buku_ui_auth.py
 D tests/test_unregistered_module_guard.py
 D tests/test_user_list_hierarchy.py
 D tests/test_void_reversal_integrity.py
 D tests/test_wizard_handover.py
 D tests/test_wp00_isolation.py
 D tests/test_ws4_customer_dp.py
 D tests/test_ws4_customer_dp_ui_wiring.py
 D "tools/20260712_Perbaikan Keselarasan Frontend-Backend Payroll"
 D tools/20260712_audit_schema_runner_report.md
 D tools/20260712_schema_audit_report.md
 D tools/20260713_laporan_teknis_perbaikan_kode_cacing.md
 D tools/DESIGN.md
 D tools/FRONTEND_PHASE2_BRIEF.md
 D tools/PRODUCT.md
 D tools/README.md
 D "tools/Walkthrough Perbaikan Crash P0 (Banking) & Upgrade Skema (DBV-63)"
 D tools/align_branch_id_to_10000.py
 D tools/apply_anti_negative_trigger.py
 D tools/apply_dbv70.py
 D tools/apply_link02.py
 D tools/apply_v55.py
 D tools/audit_branch_zero.py
 D tools/audit_dashboard_neraca_reconciliation.py
 D tools/audit_data_check.py
 D tools/audit_db_parity.py
 D tools/audit_detail_q4.py
 D tools/audit_inv_rmb_check.py
 D tools/audit_live_kas_kecil_gl.py
 D tools/audit_payroll_payment_diagnostics.py
 D tools/audit_workers_kasbon.py
 D tools/check_coa_posisi.py
 D tools/check_db_setting.py
 D tools/check_dirty_names.py
 D tools/check_legacy_coas.py
 D tools/check_password.py
 D tools/check_payroll_status.py
 D tools/check_q1.py
 D tools/check_settings_coa.py
 D tools/check_user_status.py
 D tools/clean_legacy_4digit_coa.py
 D tools/cleansing_dbv64.py
 D tools/compare_v16_db_full.py
 D tools/compile_user_guide_pdf.py
 D tools/comprehensive_production_audit.py
 D tools/dead_code_scanner.py
 D tools/debug_period_branch.py
 D tools/debug_prive.py
 D tools/deep_audit_branch_schema.py
 D tools/deep_audit_brief.py
 D tools/deep_investigation_suite.py
 D tools/diag_branch_audit.ps1
 D tools/diag_customer_dp.ps1
 D tools/diag_customer_dp_report.ps1
 D tools/diag_dp_final.ps1
 D tools/diagnostic_numbering.py
 D tools/dump_coa_for_brief.py
 D tools/encrypt_database.py
 D tools/export_seed_coa_default.py
 D tools/find_hardcoded_accounts.py
 D tools/fix_coa_branch.py
 D tools/fix_dbv56_ids.py
 D tools/fix_dbv56_sales_purchase.py
 D tools/fix_modals.py
 D tools/fix_numbering.py
 D tools/fix_period_permissions.py
 D tools/fix_runner.py
 D tools/generate_dumps_markdown.py
 D tools/generate_traceability.py
 D tools/generate_triage.py
 D tools/hot_backup_wal.py
 D tools/import_tax_ter.py
 D tools/inspect_sir.py
 D tools/laporan_audit_dbv62.md
 D tools/migrate_petty_cash_constraints.py
 D tools/patch_master_branch_id.py
 D tools/patch_runner_ddl.py
 D tools/profile_coa.py
 D tools/query_inverted_cash.py
 D tools/recon_full_mapper.py
 D tools/reindex_modules.py
 D tools/remediate_bank_staging_to_reconciliation.py
 D tools/remediate_kas_kecil_coa_live.py
 D tools/remediate_kas_kecil_payment_method.py
 D tools/remediate_payment_draft_status_live.py
 D tools/remediate_production_anomalies.py
 D tools/remediate_void_orphan_settlements.py
 D tools/repair_fixed_assets_numbering_seed.py
 D tools/repair_kasbon_journal_desc.py
 D tools/repair_payroll_dbv74.py
 D tools/repair_required_tax_settings.py
 D tools/repair_tax_rates.py
 D tools/restore_autodrain_descriptions.py
 D tools/restore_real_kas_kecil_transactions.py
 D tools/sample_ter_2024.csv
 D tools/sanitize_master_casing.py
 D tools/sanitize_tax_orphan_data.py
 D tools/seed_coa_anchor2_pillars.py
 D tools/seed_coa_from_excel.py
 D tools/seed_coa_taxonomy.py
 D tools/superadmin.py
 D tools/sync_dbv80.py
 D tools/sync_docs.py
 D tools/sync_numbering_db.py
 D tools/sync_period_sod_settings.py
 D tools/sync_schema_depreciation.py
 D tools/sync_schema_fixed_assets.py
 D tools/sync_sidebar.py
 D tools/test_coa.py
 D tools/test_preflight_2026_09.py
 D tools/test_t009.py
 D tools/upgrade_dbv64.py
 D tools/verify_data_integrity.py
 D tools/verify_period_checklist.py
 D tools/verify_unbalanced_journals.py
?? "20261116 - audit/"
?? AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md
?? AUDIT/2026-11-14_MASTER_BLUEPRINT_UPGRADE_DBV88_FINAL.md
?? AUDIT/2026-11-14_SELF_BRIEF_COUNTER_AUDIT_LANJUTAN_DBV87.md
?? AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md
?? AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md
?? AUDIT/2611AUDIT/
?? PANDUAN/
?? "audit bundle studio - old.pyw"
?? "audit bundle studio.pyw"
?? "audit_bundler_core - Copy/"
?? audit_bundler_core/
?? core/commercial_tax_settlement_service.py
?? core/settings_hygiene.py
?? database.sqlite
?? docs/2026-11-12_SELFBRIEF_REFACTOR_PAYROLL_B_DAN_C.md
?? docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md
?? docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md
?? docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md
?? docs/audit_reports/2026-11-09_ANALISIS_PEMAHAMAN_KODE_WORKSPACE.md
?? docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_RENCANA_PERBAIKAN_GUARDRAIL_VOID_DAN_PERIOD_LOCK.md
?? docs/sign_offs/2026-11-09_Audit_Kesiapan_Produksi_dan_Konsolidasi_Baseline_ERP.md
?? docs/sign_offs/2026-11-10_Bank_Import_Balance_Chain_Lock_And_Hash_Diff_Approval.md
?? docs/sign_offs/2026-11-12_Refactor_Payroll_PMK168_Dan_Ergonomi_Gaji_Kantor.md
?? docs/sign_offs/2026-11-13_Hardening_Import_Routes_Dan_Sync_Atomicity.md
?? docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md
?? docs/sign_offs/2026-11-16_Annual_Closing_Pribadi_SAK_EMKM.md
?? docs/sign_offs/2026-11-16_Overhaul_Halaman_Login_Dan_About_Modal.md
?? docs/sign_offs/2026-11-17_Perbaikan_Terpadu_Sumber_Dana_COA_Dan_Kasbon.md
?? docs/sign_offs/2026-11-21_Hardening_Aliran_Data_DBV87_H01_H02_H03.md
?? "dokumentasi project/"
?? frontend-v2/public/assets/
?? frontend-v2/src/api/annualClosing.js
?? frontend-v2/src/components/AboutModal.jsx
?? frontend-v2/src/components/CeplokHeroAnimation.jsx
?? frontend-v2/src/components/periods/
?? pack_from_anchor_full.bat
?? pack_from_anchor_full.py
?? tests/test_counter_audit_track_a.py
?? tests/test_h01_inventory_decimal_parity.py
?? tests/test_h02_payroll_formula_and_journal_guard.py
?? tests/test_h03_period_close_subledger_recon.py
?? tests/test_t04_k07_verification.py
?? tests/test_t05_inventory_compliance.py
?? tests/test_t06_rbac_get_guards.py
?? tests/test_t07_non_destructive_void.py
?? tests/test_t08_kwitansi_ar_settlement.py
?? tests/test_t09_tax_settlement.py
?? tests/test_t10_f10_f12.py
?? tests/test_t11_kas_bank_rekon.py
?? tests/test_t12_sapu_bersih.py
?? tests/test_t13_sapu_bersih.py
?? tests/test_t14_commercial_tax_settlement.py
?? tests/test_t15_commercial_tax_summary.py
?? tests/test_t16_master_coa.py
?? tests/test_t17_worker_deactivate.py
?? tests/test_target1_contractor_contract_revision.py
?? tests/test_target2_saldo_awal_batch_guards.py
?? tests/test_wave1a_remediation.py
?? tests/test_wave1b_remediation.py
?? tests/test_wave1c_remediation.py
?? tests/test_wave2_remediation.py
?? tests/test_wave3_remediation.py
?? tests/test_wave4_remediation.py
```

---

## [TITIK 1] BLAST RADIUS `_apply_dp_core` & `_resolve_dp_core` + DATA HIDUP DP AKTIF

### 1A. Hasil Grep Backend Aktif (`_apply_dp_core|_resolve_dp_core`)
*(Kecualikan `tests/`, `*.md`, `seed*`, `frontend-v2/`, `docs/`, `AUDIT/`, `graphify-out/`, backup.)*

```text
./routes/customer_dp_api.py:907: def _apply_dp_core(c, b: ApplyDPBody, actor: str) -> dict:
./routes/customer_dp_api.py:1383: def _resolve_dp_core(c, b: ResolveDPBody, actor: str) -> dict:
./routes/customer_dp_api.py:1808:         return ensure_idempotency(c, idempotency_key, lambda: _apply_dp_core(c, b, actor))
./routes/customer_dp_api.py:1866:         return ensure_idempotency(c, idempotency_key, lambda: _resolve_dp_core(c, b, actor))
./routes/project_cash_absorption_api.py:260:     # Void sintetis/tanpa jurnal resolusi maupun reversal (selain VOID hasil _resolve_dp_core)
./routes/sales_api.py:1237:     # Pemotongan Uang Muka Pelanggan hanya sah lewat customer_dp_api (_apply_dp_core),
```

Tidak ada call site lain di luar `routes/customer_dp_api.py`.

### 1B. Kode Verbatim Blok Pemanggilan (Call Sites) & Nilai Kembalian

#### 1. Call site `_apply_dp_core` — `routes/customer_dp_api.py:1789-1809` & Return `L1224-1233`
```python
1789: @router.post("/sales/down-payments/{dp_kode}/apply")
1790: def apply_down_payment(
1791:     dp_kode: str,
1792:     b: ApplyDPBody,
1793:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
1794:     user: dict = Depends(get_current_user),
1795: ):
1796:     actor = user.get("username") if isinstance(user, dict) else None
1797:     if not actor:
1798:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1799:     # Override dp_kode dari path
1800:     b = ApplyDPBody(
1801:         dp_kode=dp_kode,
1802:         invoice_kode=b.invoice_kode,
1803:         kwitansi_kode=b.kwitansi_kode,
1804:         nominal_alokasi=b.nominal_alokasi,
1805:         tanggal=b.tanggal,
1806:     )
1807:     with db() as c:
1808:         return ensure_idempotency(c, idempotency_key, lambda: _apply_dp_core(c, b, actor))
```

Nilai kembalian `_apply_dp_core` (langsung dikembalikan `ensure_idempotency(...)`) — `routes/customer_dp_api.py:1224-1233`:
```python
1224:     return {
1225:         "ok": True,
1226:         "dp_kode": b.dp_kode,
1227:         "invoice_kode": target_inv,
1228:         "kwitansi_kode": target_kwt,
1229:         "target_kode": target_kode,
1230:         "alokasi": from_sen(alokasi_sen),
1231:         "sisa_dp": from_sen(new_sisa),
1232:         "journal_kode": jnl_kode,
1233:     }
```

#### 2. Call site `_resolve_dp_core` — `routes/customer_dp_api.py:1847-1866` & Return `L1480-1487`, `L1528-1537`, `L1640-1647`
```python
1847: @router.post("/sales/down-payments/{dp_kode}/resolve")
1848: def resolve_down_payment(
1849:     dp_kode: str,
1850:     b: ResolveDPBody,
1851:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
1852:     user: dict = Depends(get_current_user),
1853: ):
1854:     actor = user.get("username") if isinstance(user, dict) else None
1855:     if not actor:
1856:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1857:     b = ResolveDPBody(
1858:         dp_kode=dp_kode,
1859:         action=b.action,
1860:         keterangan=b.keterangan,
1861:         bank_account_kode=b.bank_account_kode,
1862:         metode_pembayaran=b.metode_pembayaran,
1863:         tanggal=b.tanggal,
1864:     )
1865:     with db() as c:
1866:         return ensure_idempotency(c, idempotency_key, lambda: _resolve_dp_core(c, b, actor))
```

Nilai kembalian `_resolve_dp_core` (langsung dikembalikan `ensure_idempotency(...)`):
- `routes/customer_dp_api.py:1480-1487` (`FORFEIT` dengan `sisa_sen <= 0`):
```python
1480:                 "UPDATE payment_in_header SET status=?, anchor_2='RESOLVED' WHERE kode=? AND anchor_2='NEEDS_RESOLUTION'",
1481:                 (new_status, b.dp_kode),
1482:             )
1483:             if c.rowcount != 1:
1484:                 raise HTTPException(409, f"DP '{b.dp_kode}' sudah diselesaikan secara konkuren.")
1485:             for inv_kode in affected_invoices:
1486:                 _update_sales_invoice_status(c, inv_kode)
1487:             return {"ok": True, "kode": b.dp_kode, "action": "FORFEIT", "amount": 0}
```
- `routes/customer_dp_api.py:1528-1537` (`REFUND` dengan `sisa_sen <= 0`):
```python
1528:         if sisa_sen <= 0:
1529:             c.execute(
1530:                 "UPDATE payment_in_header SET status=?, anchor_2='RESOLVED' WHERE kode=? AND anchor_2='NEEDS_RESOLUTION'",
1531:                 (new_status, b.dp_kode),
1532:             )
1533:             if c.rowcount != 1:
1534:                 raise HTTPException(409, f"DP '{b.dp_kode}' sudah diselesaikan secara konkuren.")
1535:             for inv_kode in affected_invoices:
1536:                 _update_sales_invoice_status(c, inv_kode)
1537:             return {"ok": True, "kode": b.dp_kode, "action": "REFUND", "amount": 0}
```
- `routes/customer_dp_api.py:1640-1647` (`FORFEIT` / `REFUND` dengan `sisa_sen > 0`):
```python
1640:     return {
1641:         "ok": True,
1642:         "kode": b.dp_kode,
1643:         "action": b.action,
1644:         "amount": from_sen(sisa_sen),
1645:         "journal_kode": jnl_kode,
1646:         "tanggal": tanggal_resolusi,
1647:     }
```

#### 3. Referensi Non-Call-Site (Komentar)
- `routes/sales_api.py:1236-1244`:
```python
1236:     # [OVERRIDE FROZEN FUNCTION: _create_payment_in_core — COUNTER-AUDIT C-03]
1237:     # Pemotongan Uang Muka Pelanggan hanya sah lewat customer_dp_api (_apply_dp_core),
1238:     # agar saldo subledger DP ikut berkurang. Jalur ini sebelumnya hanya mendebit GL.
1239:     if (b.payment_method_kode or '').strip().upper() == 'POTONG_DP':
1240:         raise HTTPException(
1241:             400,
1242:             "Pemotongan Uang Muka Pelanggan tidak bisa dicatat dari menu Penerimaan Penjualan. "
1243:             "Gunakan menu Uang Muka Pelanggan, lalu pilih Alokasikan ke Faktur."
1244:         )
```
- `routes/project_cash_absorption_api.py:256-263`:
```python
256: def _is_dp_voided_by(dp: dict, cutoff: Optional[str], end_exclusive: bool) -> bool:
257:     """True jika DP dibatalkan via _void_dp_core (atau void sintetis tanpa jurnal) per cut-off."""
258:     if dp["void_jnl_kode"]:
259:         return _is_date_at_or_before(dp["void_tanggal"], cutoff, end_exclusive)
260:     # Void sintetis/tanpa jurnal resolusi maupun reversal (selain VOID hasil _resolve_dp_core)
261:     if dp["status"] == "VOID" and not dp["resolve_jnl_kode"]:
262:         return True
263:     return False
```

### 1C. Skema Aktual (`sqlite_master`) & Data Hidup DP Pelanggan di DB Produksi

#### 1. DDL Aktual Tabel Terkait DP (`payment_in_header`, `payment_in_lines`, `journal_header`, `journal_lines`, `tax_ledger_entries`, `settings`)
*(Catatan: Tidak ada tabel fisik terpisah khusus DP; DP disimpan pada `payment_in_header` dengan `anchor_1 = 'DP'` dan rincian baris deposito/alokasi pada `payment_in_lines`.)*

```sql
--- index: sqlite_autoindex_payment_in_header_1 ---
None

--- table: payment_in_header ---
CREATE TABLE payment_in_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )

--- index: sqlite_autoindex_payment_in_lines_1 ---
None

--- table: payment_in_lines ---
CREATE TABLE payment_in_lines (
        header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
        link_01            TEXT DEFAULT NULL,
        nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )

--- index: idx_jh_ext_ref ---
CREATE UNIQUE INDEX idx_jh_ext_ref
        ON journal_header(no_ref_eksternal)
        WHERE no_ref_eksternal != ''

--- index: idx_jh_source ---
CREATE UNIQUE INDEX idx_jh_source
        ON journal_header(source_type, source_kode)
        WHERE source_type != '' AND source_kode != ''

--- index: idx_jh_tgl ---
CREATE INDEX idx_jh_tgl ON journal_header(tanggal)

--- index: sqlite_autoindex_journal_header_1 ---
None

--- table: journal_header ---
CREATE TABLE journal_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        modul       TEXT NOT NULL,
        keterangan  TEXT DEFAULT '',
        created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        is_void     INTEGER DEFAULT 0,
        void_at     TEXT DEFAULT '',
        void_by     TEXT DEFAULT '',
        void_reason TEXT DEFAULT '',
        approved_by TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced   INTEGER NOT NULL DEFAULT 0,
        synced_at   TEXT DEFAULT NULL,
        source_type TEXT DEFAULT '',
        source_kode TEXT DEFAULT '',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        no_ref_eksternal TEXT NOT NULL DEFAULT '',
        reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
        version     INTEGER NOT NULL DEFAULT 1,
        is_active   INTEGER DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )

--- index: idx_jl_coa ---
CREATE INDEX idx_jl_coa        ON journal_lines(coa_kode)

--- index: idx_jl_header ---
CREATE INDEX idx_jl_header     ON journal_lines(header_kode)

--- index: sqlite_autoindex_journal_lines_1 ---
None

--- table: journal_lines ---
CREATE TABLE journal_lines (
        header_kode   TEXT NOT NULL REFERENCES journal_header(kode)    ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL    REFERENCES coa(kode)             ON DELETE RESTRICT,
        debit         INTEGER NOT NULL DEFAULT 0,
        kredit        INTEGER NOT NULL DEFAULT 0,
        keterangan    TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode)   ON DELETE RESTRICT,
        customer_kode TEXT DEFAULT NULL REFERENCES customers(kode)      ON DELETE RESTRICT,
        vendor_kode   TEXT DEFAULT NULL REFERENCES vendors(kode)        ON DELETE RESTRICT,
        employee_kode TEXT DEFAULT NULL REFERENCES employees(kode)       ON DELETE RESTRICT,
        worker_kode   TEXT DEFAULT NULL REFERENCES workers(kode)         ON DELETE RESTRICT,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )

--- table: tax_ledger_entries ---
CREATE TABLE tax_ledger_entries (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        no_dokumen          TEXT NOT NULL,
        modul_sumber        TEXT DEFAULT '',
        partner_kode        TEXT DEFAULT '',
        npwp_saat_transaksi TEXT DEFAULT '',
        dpp_sen             INTEGER NOT NULL DEFAULT 0,
        tarif_bps           INTEGER NOT NULL DEFAULT 0,
        tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
        tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    )

--- index: sqlite_autoindex_settings_1 ---
None

--- table: settings ---
CREATE TABLE settings (
        key        TEXT PRIMARY KEY NOT NULL,
        value      TEXT NOT NULL DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by TEXT DEFAULT 'system',
        updated_at TEXT DEFAULT NULL,
        updated_by TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    )
```

#### 2. Output Mentah Query Data Hidup DP Pelanggan (`anchor_1 = 'DP'`)
```text
=== [1C-DATA] LIVE CUSTOMER DP RECORDS (anchor_1='DP') ===
Setting akun_uang_muka_customer = 2220010
Total DP headers found: 1
{"kode": "DPRMB-2609-0001", "tanggal": "2026-09-12", "customer_kode": "CLNRMB-GRA001", "customer_nama": "GRACELIFE COMMUNITY CHURCH SERPONG", "status": "POSTED", "anchor_2": "OPEN", "branch_id": 10000, "journal_kode": "DPRMB-2609-0001", "link_01": null, "nominal_total_sen": 8600000000, "total_applied_active_sen": 0, "sisa_sen": 8600000000, "dpp_sen_effective": 8600000000, "jnl_dp_kredit_sen": 8600000000, "floor_base_sum_sen": 0, "link_02_meta": {}, "lines": [{"header_kode": "DPRMB-2609-0001", "id": 1, "sales_invoice_kode": null, "link_01": null, "nominal_alokasi": 8600000000, "keterangan": "DP_RECEIPT", "branch_id": 10000, "created_at": "2026-09-30 02:28:24", "link_02": null, "si_status": null, "kw_status": null}]}
```

#### 3. Verifikasi `journal_header` & `journal_lines` untuk `DPRMB-2609-0001`
```text
=== journal_header & journal_lines for DPRMB-2609-0001 ===
journal_header: [{"kode": "DPRMB-2609-0001", "tanggal": "2026-09-12", "modul": "SALES_RECEIPT", "keterangan": "Terima DP: DP 1 RENOVASI GLCC SERPONG 40%", "created_at": "2026-09-30 02:28:24", "created_by": "ADMIN01", "is_void": 0, "void_at": "", "void_by": "", "void_reason": "", "approved_by": "", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "source_type": "payment_in_header", "source_kode": "DPRMB-2609-0001", "updated_at": null, "updated_by": null, "no_ref_eksternal": "", "reversal_of_kode": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "link_02": null, "print_count": 0, "last_printed_at": ""}]
journal_lines: [{"header_kode": "DPRMB-2609-0001", "id": 1, "coa_kode": "1110010", "debit": 8600000000, "kredit": 0, "keterangan": "Terima DP DPRMB-2609-0001 — DP 1 RENOVASI GLCC SERPONG 40%", "cost_center": null, "customer_kode": "CLNRMB-GRA001", "vendor_kode": null, "employee_kode": null, "worker_kode": null, "created_at": "2026-09-30 02:28:24", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}, {"header_kode": "DPRMB-2609-0001", "id": 2, "coa_kode": "2220010", "debit": 0, "kredit": 8600000000, "keterangan": "Uang Muka Pelanggan DPRMB-2609-0001", "cost_center": null, "customer_kode": "CLNRMB-GRA001", "vendor_kode": null, "employee_kode": null, "worker_kode": null, "created_at": "2026-09-30 02:28:24", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}]
```

#### Ringkasan Data Hidup DP (1C)
- Total record DP aktif di DB produksi: **1 header** (`DPRMB-2609-0001`, customer `CLNRMB-GRA001` — `GRACELIFE COMMUNITY CHURCH SERPONG`).
- Nominal awal: `8.600.000.000` sen (`Rp 86.000.000`), total terpakai aktif: `0` sen, sisa: `8.600.000.000` sen, status: `POSTED`, `anchor_2`: `OPEN`.
- Tidak ada riwayat apply/resolve, `link_02` kosong (`{}`), kredit `2220010` di GL tepat `8.600.000.000` sen (non-PPN), dan tidak terdapat selisih pembulatan 1 sen maupun anomali saldo.
