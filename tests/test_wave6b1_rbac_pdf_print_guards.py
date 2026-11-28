import os
import sqlite3
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.auth_login import create_token
from core.db_adapter import _SQLiteAdapter, invalidate_schema_cache
from core.permissions import get_actionable_module_keys
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes import GL_ROUTERS, report_pdf_router


ALL_MODULES = (
    ("rab", "Rencana Anggaran Biaya"),
    ("M-146", "Inventory"),
    ("purchase", "Pembelian"),
    ("sales", "Penjualan"),
    ("reports", "Laporan"),
    ("admin", "Admin"),
    ("bank", "Perbankan"),
    ("kasbon", "Kasbon"),
    ("payroll", "Penggajian"),
    ("coa", "COA"),
    ("coa_saldo_awal", "COA - Saldo Awal"),
    ("fixed_asset", "Aset Tetap"),
    ("journal", "Jurnal Umum"),
    ("journal_entry", "Jurnal Umum - Entri Manual"),
    ("settings", "Pengaturan"),
)

OPERATIONAL_PRINT_SPECS = [
    {
        "module": "rab",
        "post_path": "/api/rab/versions/DUMMY-RAB-001/pdf-print",
        "post_route_template": "/api/rab/versions/{version_kode}/pdf-print",
        "get_preview_path": "/api/rab/versions/DUMMY-RAB-001/pdf-preview",
        "expected_handler_status": 404,
    },
    {
        "module": "M-146",
        "post_path": "/api/inventory/movements/DUMMY-MV-001/voucher-print",
        "post_route_template": "/api/inventory/movements/{kode}/voucher-print",
        "get_preview_path": "/api/inventory/movements/DUMMY-MV-001/voucher-preview",
        "expected_handler_status": 404,
    },
    {
        "module": "purchase",
        "post_path": "/api/purchase/invoices/DUMMY-PI-001/ap-voucher-print",
        "post_route_template": "/api/purchase/invoices/{kode}/ap-voucher-print",
        "get_preview_path": "/api/purchase/invoices/DUMMY-PI-001/ap-voucher-preview",
        "expected_handler_status": 404,
    },
    {
        "module": "purchase",
        "post_path": "/api/purchase/payments-out/DUMMY-PO-001/disbursement-print",
        "post_route_template": "/api/purchase/payments-out/{kode}/disbursement-print",
        "get_preview_path": "/api/purchase/payments-out/DUMMY-PO-001/disbursement-preview",
        "expected_handler_status": 404,
    },
    {
        "module": "purchase",
        "post_path": "/api/purchase/reports/slip-klip/print",
        "post_route_template": "/api/purchase/reports/slip-klip/print",
        "get_preview_path": "/api/purchase/reports/slip-klip/data",
        "expected_handler_status": 400,
    },
    {
        "module": "sales",
        "post_path": "/api/sales/invoices/DUMMY-SI-001/commercial-invoice-print",
        "post_route_template": "/api/sales/invoices/{kode}/commercial-invoice-print",
        "get_preview_path": "/api/sales/invoices/DUMMY-SI-001/commercial-invoice-preview",
        "expected_handler_status": 404,
    },
    {
        "module": "sales",
        "post_path": "/api/sales/payments-in/DUMMY-PIN-001/receipt-print",
        "post_route_template": "/api/sales/payments-in/{kode}/receipt-print",
        "get_preview_path": "/api/sales/payments-in/DUMMY-PIN-001/receipt-preview",
        "expected_handler_status": 404,
    },
]


def _build_test_app() -> FastAPI:
    from core.auth import require_module

    test_app = FastAPI()
    for item in GL_ROUTERS:
        if isinstance(item, tuple):
            router, module_key = item
            if getattr(router, "prefix", "") == "/api/health":
                test_app.include_router(router)
                continue
            deps = [Depends(get_current_user)]
            if module_key:
                deps.append(Depends(require_module(module_key)))
            test_app.include_router(router, dependencies=deps)
        else:
            test_app.include_router(item, dependencies=[Depends(get_current_user)])
    return test_app


def _seed_template_and_user(
    adapter: _SQLiteAdapter,
    *,
    username: str,
    template_name: str,
    perms: dict[str, tuple[int, int]],
    secret: str,
    branch_id: int = 10000,
) -> str:
    tpl_uname = f"TPL:{template_name}"
    adapter.execute(
        "INSERT INTO users (username, nama, password_hash, role, is_active, branch_id, created_by) "
        "VALUES (?, ?, '', 'template', 0, ?, 'test')",
        (tpl_uname, template_name, branch_id),
    )
    tpl_id = adapter.execute("SELECT id FROM users WHERE username = ?", (tpl_uname,)).fetchone()["id"]
    for mod_key, (can_view, can_create) in perms.items():
        adapter.execute(
            "INSERT INTO user_permissions "
            "(user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by) "
            "VALUES (?, ?, ?, ?, ?, 0, 0, 0, 0, 'test')",
            (tpl_id, mod_key, branch_id, can_view, can_create),
        )
    adapter.execute(
        "INSERT INTO users (username, nama, password_hash, role, is_active, branch_id, created_by) "
        "VALUES (?, ?, '', ?, 1, ?, 'test')",
        (username, username, template_name, branch_id),
    )
    return create_token(username, secret, c=adapter)


def _seed_reserved_user(
    adapter: _SQLiteAdapter,
    *,
    username: str,
    role: str,
    secret: str,
    branch_id: int = 10000,
) -> str:
    adapter.execute(
        "INSERT INTO users (username, nama, password_hash, role, is_active, branch_id, created_by) "
        "VALUES (?, ?, '', ?, 1, ?, 'test')",
        (username, username, role, branch_id),
    )
    return create_token(username, secret, c=adapter)


@pytest.fixture()
def rbac_env(tmp_path):
    db_file = tmp_path / "rbac_pdf_print_test.db"
    prev_db_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    invalidate_schema_cache()

    conn = sqlite3.connect(str(db_file), isolation_level="IMMEDIATE", timeout=30.0)
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.execute("PRAGMA foreign_keys = ON")

    adapter.execute(
        "INSERT OR IGNORE INTO schema_version (version, notes) VALUES (?, 'synthetic-test')",
        (SCHEMA_VERSION_INT,),
    )
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (0, 'ROOT', 'System Root', 0)"
    )
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (10000, 'HQ', 'Kantor Pusat', 1)"
    )

    secret = "synthetic-test-secret-wave6b1"
    for key, val in (
        ("current_branch_id", "10000"),
        ("head_branch_id", "10000"),
        ("auth_secret", secret),
    ):
        adapter.execute(
            "INSERT INTO settings (key, value, created_by) VALUES (?, ?, 'test')",
            (key, val),
        )

    for mod_key, label in ALL_MODULES:
        adapter.execute(
            "INSERT INTO module_registry (module_key, label, is_active, branch_id, created_by) "
            "VALUES (?, ?, 1, 0, 'test')",
            (mod_key, label),
        )

    tokens = {
        "rab_op": _seed_template_and_user(
            adapter, username="op_rab", template_name="OpRab", perms={"rab": (1, 1)}, secret=secret
        ),
        "inv_op": _seed_template_and_user(
            adapter, username="op_inv", template_name="OpInv", perms={"M-146": (1, 1)}, secret=secret
        ),
        "pur_op": _seed_template_and_user(
            adapter, username="op_pur", template_name="OpPur", perms={"purchase": (1, 1)}, secret=secret
        ),
        "sal_op": _seed_template_and_user(
            adapter, username="op_sal", template_name="OpSal", perms={"sales": (1, 1)}, secret=secret
        ),
        "rep_op": _seed_template_and_user(
            adapter, username="op_rep", template_name="OpRep", perms={"reports": (1, 1)}, secret=secret
        ),
        "viewer": _seed_template_and_user(
            adapter,
            username="viewer_domain",
            template_name="ViewerDomain",
            perms={
                "rab": (1, 0),
                "M-146": (1, 0),
                "purchase": (1, 0),
                "sales": (1, 0),
                "reports": (1, 0),
            },
            secret=secret,
        ),
        "owner": _seed_reserved_user(adapter, username="owner_u", role="owner", secret=secret),
        "admin": _seed_reserved_user(adapter, username="admin_u", role="admin", secret=secret),
    }

    conn.commit()
    conn.close()
    invalidate_schema_cache()

    app = _build_test_app()
    client = TestClient(app)
    try:
        yield {"client": client, "tokens": tokens, "db_file": db_file}
    finally:
        invalidate_schema_cache()
        if prev_db_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db_url


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_1_domain_operators_pass_rbac_without_reports_permission(rbac_env):
    client = rbac_env["client"]
    tokens = rbac_env["tokens"]
    role_for_module = {
        "rab": "rab_op",
        "M-146": "inv_op",
        "purchase": "pur_op",
        "sales": "sal_op",
    }
    for spec in OPERATIONAL_PRINT_SPECS:
        tok = tokens[role_for_module[spec["module"]]]
        res = client.post(spec["post_path"], headers=_auth(tok))
        assert res.status_code != 403, f"Blocked 403 for {spec['post_path']} as {spec['module']}: {res.text}"
        assert res.status_code == spec["expected_handler_status"], (
            f"Unexpected status for {spec['post_path']}: got {res.status_code} ({res.text})"
        )


def test_2_reports_only_creator_rejected_403_domain_strict(rbac_env):
    client = rbac_env["client"]
    rep_tok = rbac_env["tokens"]["rep_op"]
    for spec in OPERATIONAL_PRINT_SPECS:
        res = client.post(spec["post_path"], headers=_auth(rep_tok))
        assert res.status_code == 403, f"Expected 403 for reports-only user on {spec['post_path']}, got {res.status_code}"


def test_3_viewer_rejected_403_on_post_but_allowed_on_get_preview(rbac_env):
    client = rbac_env["client"]
    viewer_tok = rbac_env["tokens"]["viewer"]
    for spec in OPERATIONAL_PRINT_SPECS:
        post_res = client.post(spec["post_path"], headers=_auth(viewer_tok))
        assert post_res.status_code == 403, f"Viewer must be 403 on POST {spec['post_path']}, got {post_res.status_code}"

        get_res = client.get(spec["get_preview_path"], headers=_auth(viewer_tok))
        assert get_res.status_code != 403, f"Viewer blocked 403 on GET {spec['get_preview_path']}: {get_res.text}"
        assert get_res.status_code == spec["expected_handler_status"]


def test_4_cross_domain_isolation_rejected_403(rbac_env):
    client = rbac_env["client"]
    pur_tok = rbac_env["tokens"]["pur_op"]
    sal_tok = rbac_env["tokens"]["sal_op"]

    for spec in OPERATIONAL_PRINT_SPECS:
        if spec["module"] in ("sales", "rab", "M-146"):
            res = client.post(spec["post_path"], headers=_auth(pur_tok))
            assert res.status_code == 403, f"purchase operator must get 403 on {spec['post_path']}, got {res.status_code}"
        if spec["module"] == "purchase":
            res = client.post(spec["post_path"], headers=_auth(sal_tok))
            assert res.status_code == 403, f"sales operator must get 403 on {spec['post_path']}, got {res.status_code}"


def test_5_owner_and_admin_pass_rbac_on_all_7_post_endpoints(rbac_env):
    client = rbac_env["client"]
    for role_key in ("owner", "admin"):
        tok = rbac_env["tokens"][role_key]
        for spec in OPERATIONAL_PRINT_SPECS:
            res = client.post(spec["post_path"], headers=_auth(tok))
            assert res.status_code != 403, f"{role_key} got 403 on {spec['post_path']}: {res.text}"
            assert res.status_code == spec["expected_handler_status"]


def test_6_fail_closed_when_domain_module_deactivated_in_module_registry(rbac_env):
    client = rbac_env["client"]
    owner_tok = rbac_env["tokens"]["owner"]
    pur_tok = rbac_env["tokens"]["pur_op"]

    conn = sqlite3.connect(str(rbac_env["db_file"]))
    conn.execute("UPDATE module_registry SET is_active = 0 WHERE module_key = 'purchase'")
    conn.commit()
    conn.close()

    for spec in OPERATIONAL_PRINT_SPECS:
        if spec["module"] == "purchase":
            res_op = client.post(spec["post_path"], headers=_auth(pur_tok))
            assert res_op.status_code == 403
            res_owner = client.post(spec["post_path"], headers=_auth(owner_tok))
            assert res_owner.status_code == 403


def test_7_financial_report_gets_remain_blocked_without_reports_view(rbac_env):
    client = rbac_env["client"]
    for role_key in ("rab_op", "inv_op", "pur_op", "sal_op"):
        tok = rbac_env["tokens"][role_key]
        for path in (
            "/api/reports/pdf/trial-balance?year=2026",
            "/api/reports/pdf/profit-loss?year=2026",
        ):
            res = client.get(path, headers=_auth(tok))
            assert res.status_code == 403, f"{role_key} must get 403 on {path}, got {res.status_code}"

    rep_tok = rbac_env["tokens"]["rep_op"]
    for path in (
        "/api/reports/pdf/trial-balance?year=2026",
        "/api/reports/pdf/profit-loss?year=2026",
    ):
        res = client.get(path, headers=_auth(rep_tok))
        assert res.status_code != 403


def test_8_actionable_module_keys_still_contains_reports():
    keys = get_actionable_module_keys()
    assert "reports" in keys
    for mod in ("rab", "M-146", "purchase", "sales"):
        assert mod in keys


def test_9_report_pdf_router_wiring_and_write_guard_coverage():
    gl_entry = [item for item in GL_ROUTERS if isinstance(item, tuple) and item[0] is report_pdf_router]
    assert len(gl_entry) == 1
    assert gl_entry[0][1] is None, f"GL_ROUTERS must map report_pdf_router to None, got {gl_entry[0][1]!r}"

    expected_domain = {spec["post_route_template"]: spec["module"] for spec in OPERATIONAL_PRINT_SPECS}
    write_methods = {"POST", "PUT", "PATCH", "DELETE"}
    seen_post_paths = set()

    for route in report_pdf_router.routes:
        methods = getattr(route, "methods", set()) or set()
        if not (methods & write_methods):
            continue
        path = getattr(route, "path", "")
        seen_post_paths.add(path)
        assert route.dependencies, f"Write route {path} has no guard dependencies"

        bound_modules = []
        for dep in route.dependencies:
            fn = getattr(dep, "dependency", None)
            if fn and fn.__closure__:
                for cell in fn.__closure__:
                    if isinstance(cell.cell_contents, str):
                        bound_modules.append(cell.cell_contents)

        assert path in expected_domain, f"Unexpected write route on report_pdf_router: {path}"
        assert bound_modules == [expected_domain[path]], (
            f"Route {path} expected single module guard {[expected_domain[path]]}, got {bound_modules}"
        )

    assert seen_post_paths == set(expected_domain.keys())
