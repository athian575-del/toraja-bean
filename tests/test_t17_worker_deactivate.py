import json
import shutil
import sqlite3
import pytest
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

import core.database as core_database
import routes.misc_api as misc_api
from core.auth import get_current_user, is_csrf_violation, require_module
from core.auth_login import create_token, hash_password
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.permissions import ensure_default_templates
from migrations.runner import _create_database, _seed_data
from routes import AUTH_ROUTER, GL_ROUTERS


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10000, "PST", "Kantor Pusat Test", 1),
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10000')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10000')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', 'test-secret-t17-key-0123456789abcdef')"
    )
    ensure_default_templates(adapter)

    # Seed workers (regular worker & active mandor) + employee
    adapter.execute(
        """INSERT OR IGNORE INTO workers
           (kode, nama, keahlian, status, is_active, branch_id)
           VALUES
           ('WRK-T17-01', 'Tukang Biasa', 'Sipil', 'Aktif', 1, 10000),
           ('WRK-T17-M1', 'Mandor Aktif', 'Mandor', 'Aktif', 1, 10000)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO labor_groups
           (id, kode, nama, mandor_worker_kode, is_active, branch_id)
           VALUES (1, 'GRP-T17', 'Grup Mandor T17', 'WRK-T17-M1', 1, 10000)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO employees
           (kode, nama, jabatan, divisi, status, is_active, branch_id)
           VALUES ('EMP-T17-01', 'Karyawan Uji', 'Staf', 'FIN', 'Aktif', 1, 10000)"""
    )

    # Custom template without can_delete on payroll (but has can_edit=1)
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:PayrollNoDel', 'PayrollNoDel', '', 'template', 0, 10000, 'system')"""
    )
    no_del_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:PayrollNoDel'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'payroll', 10000, 1, 1, 1, 0, 0, 0, 'system')""",
        (no_del_tpl["id"],),
    )

    # Custom template view-only on payroll (can_edit=0, can_delete=0)
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:PayrollViewOnly', 'PayrollViewOnly', '', 'template', 0, 10000, 'system')"""
    )
    view_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:PayrollViewOnly'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'payroll', 10000, 1, 0, 0, 0, 0, 0, 'system')""",
        (view_tpl["id"],),
    )

    pw = hash_password("Password123!")
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, anchor_1, created_by)
           VALUES
           ('admin_t17', 'Admin T17', ?, 'admin', 1, 10000, NULL, 'system'),
           ('nodel_t17', 'NoDel T17', ?, 'PayrollNoDel', 1, 10000, NULL, 'system'),
           ('view_t17', 'View T17', ?, 'PayrollViewOnly', 1, 10000, NULL, 'system'),
           ('mandor_t17', 'Mandor T17', ?, 'Mandor Lapangan', 1, 10000, 'WRK-T17-M1', 'system')""",
        (pw, pw, pw, pw),
    )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="coffee.co GL (T-17 Test)")

    @test_app.middleware("http")
    async def _csrf_mw(request, call_next):
        if is_csrf_violation(request):
            return JSONResponse(status_code=403, content={"detail": "CSRF validation failed."})
        return await call_next(request)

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

    test_app.include_router(AUTH_ROUTER)
    return test_app


app = _create_test_app()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t17_worker_deactivate")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_t17.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _auth_headers(username: str) -> dict[str, str]:
    with db() as c:
        token = create_token(username, "test-secret-t17-key-0123456789abcdef", c=c)
    return {"Authorization": f"Bearer {token}"}


def test_01_deactivate_worker_and_employee_success():
    client = TestClient(app)
    headers = _auth_headers("admin_t17")

    # Deactivate worker via DELETE /api/payroll/workers/{kode}
    res_w = client.delete("/api/payroll/workers/WRK-T17-01", headers=headers)
    assert res_w.status_code == 200, res_w.text
    assert res_w.json()["ok"] is True

    # Deactivate employee via DELETE /api/payroll/employees/{kode}
    res_e = client.delete("/api/payroll/employees/EMP-T17-01", headers=headers)
    assert res_e.status_code == 200, res_e.text
    assert res_e.json()["ok"] is True

    with db() as c:
        w = c.execute("SELECT status, is_active FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
        assert w["is_active"] == 0 and w["status"] == "Non-Aktif"
        e = c.execute("SELECT status, is_active FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
        assert e["is_active"] == 0 and e["status"] == "Non-Aktif"


def test_02_deactivate_active_mandor_rejected_400():
    client = TestClient(app)
    headers = _auth_headers("admin_t17")

    res = client.delete("/api/payroll/workers/WRK-T17-M1", headers=headers)
    assert res.status_code == 400, res.text
    assert "Mandor" in res.json()["detail"]


def test_03_deactivate_worker_and_employee_rbac_403():
    client = TestClient(app)
    headers = _auth_headers("nodel_t17")

    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=headers).status_code == 403
    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=headers).status_code == 403


def test_04_reactivate_worker_and_employee_lifecycle_and_rbac():
    client = TestClient(app)
    admin_h = _auth_headers("admin_t17")
    view_h  = _auth_headers("view_t17")

    # Deactivate first
    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200

    # View-only user (can_edit=0) blocked 403
    assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=view_h).status_code == 403
    assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=view_h).status_code == 403

    # Admin reactivates both
    assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 200
    assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 200

    with db() as c:
        w = c.execute("SELECT status, is_active FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
        assert w["is_active"] == 1 and w["status"] == "Aktif"
        e = c.execute("SELECT status, is_active FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
        assert e["is_active"] == 1 and e["status"] == "Aktif"

    # Reactivating already-active fails 400; missing fails 404
    assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 400
    assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 400
    assert client.put("/api/payroll/workers/NOT-EXIST/reactivate", headers=admin_h).status_code == 404
    assert client.put("/api/payroll/employees/NOT-EXIST/reactivate", headers=admin_h).status_code == 404


def test_05_active_only_filter_on_employees_and_workers():
    client = TestClient(app)
    admin_h = _auth_headers("admin_t17")

    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200

    # Default (active_only=1) dan active_only=1 menyembunyikan yang non-aktif
    for url in ("/api/payroll/employees", "/api/payroll/employees?active_only=1"):
        res = client.get(url, headers=admin_h)
        assert res.status_code == 200, res.text
        kodes = {r["kode"] for r in res.json()}
        assert "EMP-T17-01" not in kodes

    for url in ("/api/payroll/workers", "/api/payroll/workers?active_only=1"):
        res = client.get(url, headers=admin_h)
        assert res.status_code == 200, res.text
        kodes = {r["kode"] for r in res.json()}
        assert "WRK-T17-01" not in kodes

    # active_only=0 menampilkan kembali item non-aktif dengan status & is_active akurat
    res_emp0 = client.get("/api/payroll/employees?active_only=0", headers=admin_h)
    assert res_emp0.status_code == 200, res_emp0.text
    emp_map = {r["kode"]: r for r in res_emp0.json()}
    assert "EMP-T17-01" in emp_map
    assert emp_map["EMP-T17-01"]["is_active"] == 0
    assert emp_map["EMP-T17-01"]["status"] == "Non-Aktif"

    res_wrk0 = client.get("/api/payroll/workers?active_only=0", headers=admin_h)
    assert res_wrk0.status_code == 200, res_wrk0.text
    wrk_map = {r["kode"]: r for r in res_wrk0.json()}
    assert "WRK-T17-01" in wrk_map
    assert wrk_map["WRK-T17-01"]["is_active"] == 0
    assert wrk_map["WRK-T17-01"]["status"] == "Non-Aktif"


def test_06_deactivate_missing_404_and_double_deactivate_400():
    client = TestClient(app)
    admin_h = _auth_headers("admin_t17")

    assert client.delete("/api/payroll/workers/NOT-EXIST", headers=admin_h).status_code == 404
    assert client.delete("/api/payroll/employees/NOT-EXIST", headers=admin_h).status_code == 404

    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 400

    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200
    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 400


def test_07_mandor_lapangan_blocked_403_on_deactivate_and_reactivate():
    client = TestClient(app)
    admin_h = _auth_headers("admin_t17")
    mandor_h = _auth_headers("mandor_t17")

    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=mandor_h).status_code == 403
    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=mandor_h).status_code == 403

    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200

    assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=mandor_h).status_code == 403
    assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=mandor_h).status_code == 403


def test_08_audit_actor_updated_by_and_audit_log_for_deactivate_and_reactivate():
    client = TestClient(app)
    admin_h = _auth_headers("admin_t17")

    assert client.delete("/api/payroll/workers/WRK-T17-01", headers=admin_h).status_code == 200
    assert client.delete("/api/payroll/employees/EMP-T17-01", headers=admin_h).status_code == 200

    with db() as c:
        w = c.execute("SELECT updated_by FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
        e = c.execute("SELECT updated_by FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
        assert w["updated_by"] == "admin_t17"
        assert e["updated_by"] == "admin_t17"

        w_aud = c.execute(
            "SELECT action, old_value, new_value, user FROM audit_log "
            "WHERE table_name = 'workers' AND record_id = 'WRK-T17-01' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        assert w_aud["action"] == "UPDATE"
        assert w_aud["user"] == "admin_t17"
        assert json.loads(w_aud["old_value"]) == {"is_active": 1, "status": "Aktif"}
        assert json.loads(w_aud["new_value"]) == {"is_active": 0, "status": "Non-Aktif"}

        e_aud = c.execute(
            "SELECT action, old_value, new_value, user FROM audit_log "
            "WHERE table_name = 'employees' AND record_id = 'EMP-T17-01' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        assert e_aud["action"] == "UPDATE"
        assert e_aud["user"] == "admin_t17"
        assert json.loads(e_aud["old_value"]) == {"is_active": 1, "status": "Aktif"}
        assert json.loads(e_aud["new_value"]) == {"is_active": 0, "status": "Non-Aktif"}

    assert client.put("/api/payroll/workers/WRK-T17-01/reactivate", headers=admin_h).status_code == 200
    assert client.put("/api/payroll/employees/EMP-T17-01/reactivate", headers=admin_h).status_code == 200

    with db() as c:
        w = c.execute("SELECT updated_by FROM workers WHERE kode = 'WRK-T17-01'").fetchone()
        e = c.execute("SELECT updated_by FROM employees WHERE kode = 'EMP-T17-01'").fetchone()
        assert w["updated_by"] == "admin_t17"
        assert e["updated_by"] == "admin_t17"

        w_aud = c.execute(
            "SELECT action, old_value, new_value, user FROM audit_log "
            "WHERE table_name = 'workers' AND record_id = 'WRK-T17-01' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        assert w_aud["action"] == "UPDATE"
        assert w_aud["user"] == "admin_t17"
        assert json.loads(w_aud["old_value"]) == {"is_active": 0, "status": "Non-Aktif"}
        assert json.loads(w_aud["new_value"]) == {"is_active": 1, "status": "Aktif"}

        e_aud = c.execute(
            "SELECT action, old_value, new_value, user FROM audit_log "
            "WHERE table_name = 'employees' AND record_id = 'EMP-T17-01' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        assert e_aud["action"] == "UPDATE"
        assert e_aud["user"] == "admin_t17"
        assert json.loads(e_aud["old_value"]) == {"is_active": 0, "status": "Non-Aktif"}
        assert json.loads(e_aud["new_value"]) == {"is_active": 1, "status": "Aktif"}
