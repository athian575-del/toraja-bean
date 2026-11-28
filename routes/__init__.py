# routes/__init__.py
from fastapi import Depends, Request
from core.auth import (
    get_current_user,
    require_module,
    require_module_view,
    require_any_module_view,
    require_any_module_write,
    require_non_field_mandor,
)
from .health_api      import router as health_router
from .settings_api    import router as settings_router
from .coa_api         import router as coa_router
from .journal_api     import router as journal_router
from .transactions_api import router as transactions_router
from .saldo_awal_api  import router as saldo_awal_router
from .reports_api     import router as reports_router
from .dashboard_api   import router as dashboard_router

# DASHBOARD VIEW GUARD (owner-ratified 2026-09-17): /api/dashboard adalah GET,
# sehingga require_module (write-only) tidak menjangkau. Guard view dipasang
# dari luar karena dashboard_api.py adalah FROZEN FILE. Kunci: modul 'reports'
# — Dashboard adalah ringkasan laporan; user tanpa reports.can_view ditolak
# 403. Reserved roles ('owner'/'admin') bypass via '*'.
dashboard_router.dependencies.append(Depends(require_module_view("reports")))
for _r in dashboard_router.routes:
    _r.dependencies.append(Depends(require_module_view("reports")))
from .fixed_asset_api import router as fixed_asset_router
from .misc_api        import router as misc_router
from payroll.routes.payroll_api_router import router as payroll_router
from payroll.routes.payroll_payment_router import router as payroll_payment_router
from payroll.routes.pdf_api_router import router as payroll_pdf_router
from .import_routes   import router as import_router
from banking.routes.bank_api_router import router as bank_router, banking_router, bank_lines_router
from .admin_routes    import router as admin_router
from .purchase_api    import router as purchase_router
from .purchase_order_api import router as purchase_order_router
from .purchase_report_api import router as purchase_report_router  # ORPHAN-FIX 2026-09-07 (register JSON+Excel, bebas-freeze)
from .period_routes   import router as period_router
from .petty_cash_api  import router as petty_cash_router
from .bank_account_api import router as bank_account_router
from .partner_api     import router as partner_router
from .project_api     import router as project_router
from .tax_api         import router as tax_router
from rab.routes        import router as rab_router
from .inventory_api    import router as inventory_router
from .inventory_return_api import router as inventory_return_router  # WS-7
from .customer_dp_api  import router as customer_dp_router           # WS-4
from .customer_dp_print_api import router as customer_dp_print_router  # WS-4 UI: kwitansi uang muka
from .contractor_billing_api import router as contractor_billing_router  # Kwitansi & Termin Kontraktor
from .direct_sales_api import router as direct_sales_router  # Penjualan Kas Langsung / POS
from .sales_api        import router as sales_router
from .branches_api     import router as branches_router
from .report_pdf_api   import router as report_pdf_router
from .annual_closing_routes import router as annual_closing_router
from .project_profitability_api import router as project_profitability_router
from .arus_kas_api            import router as arus_kas_router             # REP-04
from .project_cash_absorption_api import router as project_cash_absorption_router
from .executive_project_cash_api import router as executive_project_cash_router
from .material_procurement_report_api import router as material_procurement_report_router
from .field_api          import router as field_router
from .payroll_tax_report_api import router as payroll_tax_report_router
from .auth_api           import router as auth_router
from .docs_api           import router as docs_router
from .company_logo_api   import router as company_logo_router

GL_ROUTERS = [
    (health_router, None),
    (docs_router, None),
    (dashboard_router, None),
    (settings_router, "settings"),
    (company_logo_router, "settings"),
    (coa_router, "coa"),
    (journal_router, "journal"),        # POST /api/journal
    (transactions_router, None),        # Guard GET & tulis dipasang eksplisit per rute di _apply_t06_get_guards()
    (saldo_awal_router, "coa_saldo_awal"),
    (reports_router, "reports"),
    (fixed_asset_router, "fixed_asset"),
    (misc_router, None),
    (payroll_router, "payroll"),
    (payroll_payment_router, "payroll"),
    (payroll_pdf_router, "payroll"),
    (import_router, "admin"),  # Import/Export: tulis & baca dilindungi modul 'admin' (owner-ratified 2026-09-17). Catatan Offline Sync: /api/import/import-sync tetap memakai sesi user biasa — perangkat sync WAJIB login dengan user yang punya izin tulis 'admin' (documented in P3). Export-sync GET tetap terbuka bagi user ter-autentikasi (require_module hanya menegakkan method tulis).
    (bank_router, "bank"),
    (bank_lines_router, "bank"),
    (banking_router, "bank"),
    (admin_router, "admin"),
    (purchase_router, "purchase"),
    (purchase_order_router, "purchase"),
    (purchase_report_router, "purchase"),
    (period_router, "settings"),
    (annual_closing_router, "settings"),
    (petty_cash_router, "kasbon"),      # Assuming petty cash shares kasbon module lock
    (bank_account_router, "bank"),
    (partner_router, "admin"),          # Partners are master data, could be admin
    (project_router, "admin"),          # Or whatever module_key fits
    (tax_router, None),                 # Guard tulis dipisah: master pajak -> 'admin', settlements -> 'admin'|'payroll' (non-mandor)
    (rab_router, "rab"),
    (inventory_router, "M-146"),
    (inventory_return_router, "M-146"),  # WS-7 project material return
    (customer_dp_router, "sales"),          # WS-4 customer down payment
    (customer_dp_print_router, "sales"),    # WS-4 UI: kwitansi uang muka
    (contractor_billing_router, "sales"),   # Kwitansi & Termin Kontraktor
    (direct_sales_router, "sales"),         # Penjualan Kas Langsung / POS
    (sales_router, "sales"),
    (branches_router, "admin"),
    (report_pdf_router, None),          # Guard GET & tulis dipasang eksplisit per rute di _apply_t06_get_guards()
    (project_profitability_router, "reports"),
    (arus_kas_router, "reports"),               # REP-04 Laporan Arus Kas
    (project_cash_absorption_router, "reports"),
    (executive_project_cash_router, "reports"),
    (material_procurement_report_router, "reports"),
    (payroll_tax_report_router, "reports"),
    (field_router, None),
]

__all__ = ["GL_ROUTERS", "AUTH_ROUTER"]

# ── T-06 (K-09): PENGETATAN RBAC BACA (GET) TERPUSAT ───────────────────────────
# Dipasang pada route.dependencies SEBELUM main.py memanggil app.include_router
# agar seluruh router [FULL FROZEN FILE] terlindungi tanpa memodifikasi file frozen.
def _attach_get_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
    excl = set(exclude_paths or ())
    incl = set(include_paths) if include_paths is not None else None
    for route in router_obj.routes:
        methods = getattr(route, "methods", set()) or set()
        if "GET" not in methods:
            continue
        path = getattr(route, "path", "")
        if path in excl:
            continue
        if incl is not None and path not in incl:
            continue
        route.dependencies.append(guard_dep)


def _attach_all_methods_guard(router_obj, guard_dep):
    for route in router_obj.routes:
        route.dependencies.append(guard_dep)


def _attach_write_guard(router_obj, guard_dep, *, exclude_paths=None, include_paths=None):
    excl = set(exclude_paths or ())
    incl = set(include_paths) if include_paths is not None else None
    write_methods = {"POST", "PUT", "PATCH", "DELETE"}
    for route in router_obj.routes:
        methods = getattr(route, "methods", set()) or set()
        if not (methods & write_methods):
            continue
        path = getattr(route, "path", "")
        if path in excl:
            continue
        if incl is not None and path not in incl:
            continue
        route.dependencies.append(guard_dep)


def _master_data_pdf_guard(request: Request, user: dict = Depends(get_current_user)):
    domain = (request.path_params.get("domain") or "").strip().lower()
    if domain in ("employee", "employees", "worker", "workers", "labor-group", "karyawan", "tukang"):
        return require_any_module_view("payroll", block_field_mandor=True)(user=user)
    return require_any_module_view(
        "reports", "admin", "coa", "sales", "purchase", "M-146", "fixed_asset",
        block_field_mandor=True,
    )(user=user)


def _apply_t06_get_guards():
    # 1. Payroll Kantor — blokir Mandor Lapangan pada seluruh metode (GET/POST/PUT/DELETE)
    for pr in (payroll_router, payroll_payment_router, payroll_pdf_router):
        _attach_all_methods_guard(pr, Depends(require_non_field_mandor()))

    # payroll_router: /employees & /workers direduksi PII langsung di handler
    _kasbon_payroll_paths = {
        "/api/payroll/kasbon",
        "/api/payroll/reports/kasbon",
        "/api/payroll/reports/kasbon/export",
        "/api/payroll/reports/kasbon-outstanding",
    }
    _attach_get_guard(
        payroll_router,
        Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
        include_paths=_kasbon_payroll_paths,
    )
    _attach_get_guard(
        payroll_router,
        Depends(require_any_module_view("payroll", block_field_mandor=True)),
        exclude_paths=_kasbon_payroll_paths | {"/api/payroll/employees", "/api/payroll/workers"},
    )

    # payroll_payment_router
    _attach_get_guard(
        payroll_payment_router,
        Depends(require_any_module_view("payroll", "bank", block_field_mandor=True)),
        include_paths={"/api/payroll/sumber-dana"},
    )
    _attach_get_guard(
        payroll_payment_router,
        Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
        include_paths={"/api/payroll/kasbon-mutasi"},
    )
    _attach_get_guard(
        payroll_payment_router,
        Depends(require_any_module_view("payroll", block_field_mandor=True)),
        exclude_paths={"/api/payroll/sumber-dana", "/api/payroll/kasbon-mutasi"},
    )

    # payroll_pdf_router
    _attach_get_guard(
        payroll_pdf_router,
        Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
        include_paths={"/api/payroll/kasbon/{kode}/voucher-preview"},
    )
    _attach_get_guard(
        payroll_pdf_router,
        Depends(require_any_module_view("payroll", block_field_mandor=True)),
        exclude_paths={"/api/payroll/kasbon/{kode}/voucher-preview"},
    )

    # payroll_tax_report_router (ketat: hanya payroll, blokir Mandor & Kasir)
    _attach_get_guard(
        payroll_tax_report_router,
        Depends(require_any_module_view("payroll", block_field_mandor=True)),
    )

    # 2. Laporan Keuangan & GL
    for rep_r in (
        reports_router,
        arus_kas_router,
        project_profitability_router,
        project_cash_absorption_router,
        executive_project_cash_router,
        material_procurement_report_router,
    ):
        _attach_get_guard(rep_r, Depends(require_module_view("reports")))

    # report_pdf_router: pisah preview operasional, payroll PDF, & master-data PDF
    _pdf_rab = {"/api/rab/versions/{version_kode}/pdf-preview"}
    _pdf_inv = {"/api/inventory/movements/{kode}/voucher-preview", "/api/reports/pdf/inventory/stocktake/{kode}"}
    _pdf_sales = {
        "/api/sales/reports/invoice-register/pdf",
        "/api/sales/invoices/{kode}/commercial-invoice-preview",
        "/api/sales/payments-in/{kode}/receipt-preview",
    }
    _pdf_purchase = {
        "/api/purchase/invoices/{kode}/ap-voucher-preview",
        "/api/purchase/payments-out/{kode}/disbursement-preview",
        "/api/purchase/reports/invoice-register/pdf",
        "/api/purchase/reports/slip-klip/data",
    }
    _pdf_payroll_kasbon = {"/api/reports/pdf/payroll/kasbon"}
    _pdf_payroll = {
        "/api/reports/pdf/payroll/gaji",
        "/api/reports/pdf/payroll/gaji-mingguan",
        "/api/reports/pdf/payroll/bpjs",
        "/api/reports/pdf/payroll/pph21",
    }
    _pdf_master = {"/api/reports/pdf/master-data/{domain}"}

    _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "rab")), include_paths=_pdf_rab)
    _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "M-146")), include_paths=_pdf_inv)
    _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "sales")), include_paths=_pdf_sales)
    _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "purchase")), include_paths=_pdf_purchase)
    _attach_get_guard(
        report_pdf_router,
        Depends(require_any_module_view("payroll", "kasbon", block_field_mandor=True)),
        include_paths=_pdf_payroll_kasbon,
    )
    _attach_get_guard(
        report_pdf_router,
        Depends(require_any_module_view("payroll", block_field_mandor=True)),
        include_paths=_pdf_payroll,
    )
    _attach_get_guard(report_pdf_router, Depends(_master_data_pdf_guard), include_paths=_pdf_master)
    _attach_get_guard(
        report_pdf_router,
        Depends(require_module_view("reports")),
        exclude_paths=(
            _pdf_rab | _pdf_inv | _pdf_sales | _pdf_purchase
            | _pdf_payroll_kasbon | _pdf_payroll | _pdf_master
        ),
    )
    # SIKLUS B1 (RBAC-01): Guard tulis Domain-Strict untuk 7 endpoint POST cetak resmi + jaring pengaman 'reports'
    _pdf_write_rab = {"/api/rab/versions/{version_kode}/pdf-print"}
    _pdf_write_inv = {"/api/inventory/movements/{kode}/voucher-print"}
    _pdf_write_purchase = {
        "/api/purchase/invoices/{kode}/ap-voucher-print",
        "/api/purchase/payments-out/{kode}/disbursement-print",
        "/api/purchase/reports/slip-klip/print",
    }
    _pdf_write_sales = {
        "/api/sales/invoices/{kode}/commercial-invoice-print",
        "/api/sales/payments-in/{kode}/receipt-print",
    }
    _attach_write_guard(report_pdf_router, Depends(require_module("rab")), include_paths=_pdf_write_rab)
    _attach_write_guard(report_pdf_router, Depends(require_module("M-146")), include_paths=_pdf_write_inv)
    _attach_write_guard(report_pdf_router, Depends(require_module("purchase")), include_paths=_pdf_write_purchase)
    _attach_write_guard(report_pdf_router, Depends(require_module("sales")), include_paths=_pdf_write_sales)
    _attach_write_guard(
        report_pdf_router,
        Depends(require_module("reports")),
        exclude_paths=(_pdf_write_rab | _pdf_write_inv | _pdf_write_purchase | _pdf_write_sales),
    )

    _attach_get_guard(journal_router, Depends(require_module_view("journal")))
    _attach_get_guard(saldo_awal_router, Depends(require_module_view("coa_saldo_awal")))
    _trx_shared_view_paths = {
        "/api/transactions/next-number",
        "/api/transactions/subledger-coa-rules",
    }
    _attach_get_guard(
        transactions_router,
        Depends(require_any_module_view("journal_entry", "journal")),
        include_paths=_trx_shared_view_paths,
    )
    _attach_get_guard(
        transactions_router,
        Depends(require_any_module_view("journal_entry", "journal", "reports")),
        exclude_paths=_trx_shared_view_paths,
    )
    _trx_shared_write_paths = {
        "/api/transactions",
        "/api/transactions/{id}",
    }
    _attach_write_guard(
        transactions_router,
        Depends(require_any_module_write("journal_entry", "journal")),
        include_paths=_trx_shared_write_paths,
    )
    _attach_write_guard(
        transactions_router,
        Depends(require_module("journal_entry")),
        exclude_paths=_trx_shared_write_paths,
    )

    # 3. Pajak, Bank, Kas Kecil, & Periode
    _tax_settlement_paths = {
        "/api/tax/settlements/preview",
        "/api/tax/settlements",
        "/api/tax/settlements/{kode}",
        "/api/tax/settlements/{kode}/post",
        "/api/tax/settlements/{kode}/void",
    }
    _tax_commercial_settlement_paths = {
        "/api/tax/commercial-settlements/preview",
        "/api/tax/commercial-settlements",
        "/api/tax/commercial-settlements/{kode}",
        "/api/tax/commercial-settlements/{kode}/post",
        "/api/tax/commercial-settlements/{kode}/void",
    }
    _attach_get_guard(
        tax_router,
        Depends(require_any_module_view("admin", "reports", "payroll", block_field_mandor=True)),
        include_paths=_tax_settlement_paths,
    )
    _attach_write_guard(
        tax_router,
        Depends(require_any_module_write("admin", "payroll", block_field_mandor=True)),
        include_paths=_tax_settlement_paths,
    )
    _attach_get_guard(
        tax_router,
        Depends(require_any_module_view("admin", "reports", block_field_mandor=True)),
        include_paths=_tax_commercial_settlement_paths,
    )
    _attach_write_guard(
        tax_router,
        Depends(require_any_module_write("admin", "reports", block_field_mandor=True)),
        include_paths=_tax_commercial_settlement_paths,
    )
    _attach_write_guard(
        tax_router,
        Depends(require_module("admin")),
        exclude_paths=_tax_settlement_paths | _tax_commercial_settlement_paths,
    )
    for br in (bank_router, bank_lines_router, banking_router):
        _attach_get_guard(br, Depends(require_module_view("bank")))
    _attach_get_guard(
        petty_cash_router,
        Depends(require_any_module_view("kasbon", "purchase")),
        include_paths={"/api/petty-cash/summary"},
    )
    _attach_get_guard(
        petty_cash_router,
        Depends(require_module_view("kasbon")),
        exclude_paths={"/api/petty-cash/summary"},
    )
    _attach_get_guard(
        period_router,
        Depends(require_module_view("settings")),
        exclude_paths={"/api/periods/", "/api/periods"},
    )
    _attach_get_guard(annual_closing_router, Depends(require_module_view("settings")))

    # 4. Pembelian, Penjualan, RAB, Inventori, Aset Tetap, Admin/Import/Branches/COA/Mitra
    for pur_r in (purchase_router, purchase_order_router, purchase_report_router):
        _attach_get_guard(
            pur_r,
            Depends(require_module_view("purchase")),
            exclude_paths={"/api/purchase/tax-rates", "/api/purchase/reports/rab-realization"},
        )
    _attach_get_guard(
        purchase_order_router,
        Depends(require_any_module_view("purchase", "reports", "rab")),
        include_paths={"/api/purchase/reports/rab-realization"},
    )
    for sal_r in (
        sales_router,
        customer_dp_router,
        customer_dp_print_router,
        contractor_billing_router,
        direct_sales_router,
    ):
        _attach_get_guard(
            sal_r,
            Depends(require_module_view("sales")),
            exclude_paths={"/api/sales/tax-rates"},
        )

    _rab_shared_paths = {
        "/api/rab/projects",
        "/api/rab/projects/{project_kode}/versions",
        "/api/rab/versions/{version_kode}/full",
    }
    _attach_get_guard(rab_router, Depends(require_any_module_view("rab", "kasbon", "purchase", "reports")), include_paths=_rab_shared_paths)
    _attach_get_guard(rab_router, Depends(require_module_view("rab")), exclude_paths=_rab_shared_paths)

    _inv_public_lists = {"/inv/items", "/inv/categories", "/inv/locations"}
    _attach_get_guard(inventory_router, Depends(require_module_view("M-146")), exclude_paths=_inv_public_lists)
    _attach_get_guard(inventory_return_router, Depends(require_module_view("M-146")))
    _attach_get_guard(fixed_asset_router, Depends(require_module_view("fixed_asset")))

    _attach_get_guard(import_router, Depends(require_module_view("admin")))
    _attach_get_guard(branches_router, Depends(require_module_view("admin")))
    _attach_get_guard(
        coa_router,
        Depends(require_module_view("coa")),
        include_paths={"/api/coa/{kode}/info", "/api/coa/{kode}/precheck"},
    )
    _attach_get_guard(
        partner_router,
        Depends(require_module_view("admin")),
        exclude_paths={"/api/payment-terms", "/api/vendors", "/api/customers"},
    )
    _attach_get_guard(
        project_router,
        Depends(require_module_view("admin")),
        exclude_paths={"/api/cost-centers"},
    )


_apply_t06_get_guards()

# Auth endpoints (bootstrap/login/me) HARUS di luar guard get_current_user —
# login adalah pintu untuk MENDAPATKAN token; mengguard-nya = chicken-and-egg
# (tersingkap saat fallback admin dihapus, sesi L3).
AUTH_ROUTER = auth_router
