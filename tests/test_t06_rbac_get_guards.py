import os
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
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', 'test-secret-t06-hmac-key-0123456789abcdef')"
    )

    ensure_default_templates(adapter)

    # Custom template SalesOnly (sales.can_view=1, reports.can_view=0)
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:SalesOnly', 'SalesOnly', '', 'template', 0, 10000, 'system')"""
    )
    sales_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:SalesOnly'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'sales', 10000, 1, 1, 1, 0, 0, 0, 'system')""",
        (sales_tpl["id"],),
    )

    # COA & master minimal untuk test cross-domain & report PDF
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES ('ASSET', 'Aset', 'D', 'BS', 1, 1, 10000)"
    )
    cat = adapter.execute("SELECT id FROM coa_categories WHERE kode='ASSET'").fetchone()
    adapter.execute(
        "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
        "VALUES ('1100010', 'Kas Test', ?, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)",
        (cat["id"],),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('CC-01', 'Proyek Uji', 'Aktif', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, is_active, branch_id) VALUES ('CUST-01', 'Klien Test', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, is_active, branch_id) VALUES ('CAT-01', 'Umum', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, category_kode, satuan, jenis, is_active, branch_id) "
        "VALUES ('ITM-01', 'Barang Uji', 'CAT-01', 'PCS', 'FISIK', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(kode, nama, is_active, branch_id) VALUES ('GDG-01', 'Gudang Uji', 1, 10000)"
    )

    # Seed karyawan & tukang (dengan PII/gaji untuk menguji redaksi)
    adapter.execute(
        """INSERT OR IGNORE INTO employees
           (kode, nama, jabatan, divisi, no_ktp, npwp, gaji_pokok, bank_nama, bank_rekening, status, is_active, branch_id)
           VALUES ('EMP-01', 'Budi Kantor', 'Staf', 'Finance', '3201010101010001', '123456789012345', 850000000, 'BCA', '1122334455', 'Aktif', 1, 10000)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO workers
           (kode, nama, keahlian, no_ktp, npwp, upah_harian, upah_lembur_jam, uang_makan_harian, bank_nama, bank_rekening, status, is_active, branch_id)
           VALUES
           ('WRK-M1', 'Mandor Satu', 'Mandor', '3201020202020001', '998877665544332', 25000000, 3000000, 2500000, 'BRI', '5544332211', 'Aktif', 1, 10000),
           ('WRK-M2', 'Mandor Dua', 'Mandor', '3201020202020002', '112233445566778', 25000000, 3000000, 2500000, 'BRI', '9988776655', 'Aktif', 1, 10000)"""
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups(id, kode, nama, mandor_worker_kode, is_active, branch_id) VALUES (1, 'GRP-M1', 'Grup Mandor 1', 'WRK-M1', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups(id, kode, nama, mandor_worker_kode, is_active, branch_id) VALUES (2, 'GRP-M2', 'Grup Mandor 2', 'WRK-M2', 1, 10000)"
    )

    # Seed users untuk semua role uji
    pw = hash_password("Password123!")
    test_users = [
        ("boss_admin", "Boss Admin", "admin", None),
        ("mgr_user", "Manajer Uji", "Manajer", None),
        ("kasir_user", "Kasir Uji", "Kasir", None),
        ("viewer_user", "Viewer Uji", "Viewer", None),
        ("mandor_user", "Mandor Uji", "Mandor Lapangan", "WRK-M1"),
        ("sales_only_user", "Sales Only", "SalesOnly", None),
    ]
    for uname, nama, role, anchor_1 in test_users:
        adapter.execute(
            """INSERT OR IGNORE INTO users
               (username, nama, password_hash, role, is_active, branch_id, anchor_1, created_by)
               VALUES (?, ?, ?, ?, 1, 10000, ?, 'system')""",
            (uname, nama, pw, role, anchor_1),
        )

    # Seed 1 sales invoice untuk menguji commercial-invoice-preview
    adapter.execute(
        """INSERT OR IGNORE INTO sales_invoices
           (kode, customer_kode, tanggal, total_before_tax, total_tax, total, status, branch_id, created_by)
           VALUES ('INV-T06-001', 'CUST-01', '2026-11-19', 10000000, 0, 10000000, 'OUTSTANDING', 10000, 'boss_admin')"""
    )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    """Bangun FastAPI app terisolasi dengan wiring GL_ROUTERS + guard identik main.py."""
    test_app = FastAPI(title="coffee.co GL (T-06 Test)")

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
    base = tmp_path_factory.mktemp("t06_rbac_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_t06.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _auth_headers(username: str, sid: str | None = None) -> dict[str, str]:
    with db() as c:
        token = create_token(
            username,
            "test-secret-t06-hmac-key-0123456789abcdef",
            sid=sid,
            device_id="pytest-t06",
            user_agent="pytest",
            c=c,
        )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


# ── 1. Keamanan Auth & Settings (F-36) ────────────────────────────────────────

def test_get_settings_strips_auth_secret_and_session_username_enforced(client):
    for uname in ("boss_admin", "mgr_user", "kasir_user", "viewer_user", "mandor_user"):
        h = _auth_headers(uname)
        r = client.get("/api/settings", headers=h)
        assert r.status_code == 200, f"{uname} gagal GET /api/settings: {r.text}"
        body = r.json()
        assert "auth_secret" not in body, f"auth_secret bocor ke {uname}!"

    # Simulasikan token forgery: sid milik kasir_user dipakai untuk mengklaim boss_admin
    with db() as c:
        kasir_sid = "kasir-session-id-t06-0001"
        create_token(
            "kasir_user",
            "test-secret-t06-hmac-key-0123456789abcdef",
            sid=kasir_sid,
            device_id="pytest-t06",
            user_agent="pytest",
            c=c,
        )
        forged_token = create_token(
            "boss_admin",
            "test-secret-t06-hmac-key-0123456789abcdef",
            sid=kasir_sid,
            device_id="pytest-t06",
            user_agent="pytest",
            c=c,
        )
    forged_resp = client.get("/api/admin/users", headers={"Authorization": f"Bearer {forged_token}"})
    assert forged_resp.status_code == 401


# ── 2. Admin & Infra (F-37) ───────────────────────────────────────────────────

def test_admin_and_infra_sensitive_get_guards(client):
    admin_h = _auth_headers("boss_admin")
    mgr_h = _auth_headers("mgr_user")
    viewer_h = _auth_headers("viewer_user")
    kasir_h = _auth_headers("kasir_user")
    mandor_h = _auth_headers("mandor_user")

    reserved_only_paths = [
        "/api/admin/db-audit/download",
        "/api/settings/browse",
        "/api/settings/db-config",
        "/api/settings/db-info",
    ]
    for path in reserved_only_paths:
        assert client.get(path, headers=admin_h).status_code == 200, f"admin ditolak pada {path}"
        for role_name, h in [("Manajer", mgr_h), ("Viewer", viewer_h), ("Kasir", kasir_h), ("Mandor", mandor_h)]:
            r = client.get(path, headers=h)
            assert r.status_code == 403, f"{role_name} harusnya 403 pada {path}, dapat {r.status_code}"

    admin_view_paths = [
        "/api/import/export-karyawan",
        "/api/import/export-tukang",
        "/api/import/export-bulk?entities=coa",
        "/api/import/export-sync?prefix=JRN",
        "/api/branches",
        "/api/seed-manifest",
        "/api/admin/db-audit/data",
    ]
    for path in admin_view_paths:
        assert client.get(path, headers=admin_h).status_code == 200, f"admin gagal pada {path}"
        assert client.get(path, headers=mgr_h).status_code == 200, f"Manajer gagal pada {path}"
        for role_name, h in [("Kasir", kasir_h), ("Mandor", mandor_h)]:
            r = client.get(path, headers=h)
            assert r.status_code == 403, f"{role_name} harusnya 403 pada {path}, dapat {r.status_code}"


# ── 3. Isolasi Mandor Lapangan (F-39) ─────────────────────────────────────────

def test_mandor_lapangan_field_isolation_and_office_block(client):
    mandor_h = _auth_headers("mandor_user")

    # Portal lapangan sah untuk grup milik sendiri
    assert client.get("/api/field/projects", headers=mandor_h).status_code == 200
    assert client.get("/api/field/groups", headers=mandor_h).status_code == 200
    assert client.get("/api/field/my-drafts", headers=mandor_h).status_code == 200
    assert client.get("/api/field/check-existing?tanggal=2026-11-19&group_id=1", headers=mandor_h).status_code == 200

    # Mengintip grup mandor lain ditolak 403
    r_other = client.get("/api/field/check-existing?tanggal=2026-11-19&group_id=2", headers=mandor_h)
    assert r_other.status_code == 403

    # Endpoint kantor (payroll, laporan, bank, purchase, sales) wajib 403 untuk Mandor
    blocked_for_mandor = [
        ("GET", "/api/payroll/gaji"),
        ("GET", "/api/payroll/employees"),
        ("GET", "/api/payroll/workers"),
        ("GET", "/api/payroll/payments"),
        ("GET", "/api/payroll/reports/owner-summary"),
        ("GET", "/api/payroll/reports/pajak?periode=2026-11"),
        ("POST", "/api/payroll/upah"),
        ("GET", "/api/reports/laba-rugi"),
        ("GET", "/api/bank/statements"),
        ("GET", "/api/purchase/invoices"),
        ("GET", "/api/sales/invoices"),
    ]
    for method, path in blocked_for_mandor:
        r = client.request(method, path, headers=mandor_h, json={} if method == "POST" else None)
        assert r.status_code == 403, f"Mandor harusnya 403 pada {method} {path}, dapat {r.status_code}"


# ── 4. Batasan Kasir, Redaksi PII, & Anti-Regresi Lintas Modul (F-39–F-43) ────

def test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access(client):
    kasir_h = _auth_headers("kasir_user")
    admin_h = _auth_headers("boss_admin")
    mgr_h = _auth_headers("mgr_user")

    blocked_for_kasir = [
        "/api/payroll/gaji",
        "/api/payroll/upah",
        "/api/payroll/payments",
        "/api/payroll/reports/owner-summary",
        "/api/payroll/reports/pajak?periode=2026-11",
        "/api/payroll/reports/upah-detail",
        "/api/field/groups",
        "/api/purchase/invoices",
        "/api/fixed-assets",
        "/inv/stock",
        "/inv/items/ITM-01",
        "/api/saldo-awal",
        "/api/admin/users",
    ]
    for path in blocked_for_kasir:
        r = client.get(path, headers=kasir_h)
        assert r.status_code == 403, f"Kasir harusnya 403 pada {path}, dapat {r.status_code}"

    # Redaksi PII pada /employees & /workers untuk Kasir (punya kasbon/reports, tanpa payroll)
    emp_kasir = client.get("/api/payroll/employees", headers=kasir_h)
    assert emp_kasir.status_code == 200
    emp_list = emp_kasir.json()
    assert len(emp_list) >= 1
    for e in emp_list:
        assert "kode" in e and "nama" in e
        for secret_field in ("gaji_pokok", "no_ktp", "npwp", "bank_rekening", "tunj_jabatan_standar", "status_ptkp"):
            assert secret_field not in e, f"Field sensitif {secret_field} bocor ke Kasir di /employees!"

    wrk_kasir = client.get("/api/payroll/workers", headers=kasir_h)
    assert wrk_kasir.status_code == 200
    wrk_list = wrk_kasir.json()
    assert len(wrk_list) >= 1
    for w in wrk_list:
        assert "kode" in w and "nama" in w
        for secret_field in ("upah_harian", "upah_lembur_jam", "uang_makan_harian", "no_ktp", "npwp", "bank_rekening"):
            assert secret_field not in w, f"Field sensitif {secret_field} bocor ke Kasir di /workers!"

    # Admin & Manajer tetap menerima payload penuh
    for h in (admin_h, mgr_h):
        emp_full = client.get("/api/payroll/employees", headers=h).json()
        assert "gaji_pokok" in emp_full[0] and "no_ktp" in emp_full[0]
        wrk_full = client.get("/api/payroll/workers", headers=h).json()
        assert "upah_harian" in wrk_full[0]

    # Endpoint operasional sah Kasir & Referensi Umum tidak boleh 403
    allowed_for_kasir = [
        "/api/sales/invoices",
        "/api/sales/direct-cash",
        "/api/bank/statements",
        "/api/petty-cash",
        "/api/payroll/kasbon",
        "/api/transactions",
        "/api/reports/laba-rugi?start_date=2026-01-01&end_date=2026-12-31",
        "/api/rab/projects",
        "/api/tax/settlements",
        "/api/coa",
        "/api/customers",
        "/api/vendors",
        "/api/cost-centers",
        "/api/bank/accounts",
        "/inv/items",
        "/inv/locations",
        "/api/periods/",
        "/api/module-registry",
    ]
    for path in allowed_for_kasir:
        r = client.get(path, headers=kasir_h)
        assert r.status_code == 200, f"Regresi pada Kasir {path}: {r.status_code} {r.text}"


# ── 5. Cross-Domain PDF (report_pdf_api.py) ───────────────────────────────────

def test_report_pdf_cross_domain_and_master_data_guards(client):
    kasir_h = _auth_headers("kasir_user")
    admin_h = _auth_headers("boss_admin")
    mgr_h = _auth_headers("mgr_user")
    sales_only_h = _auth_headers("sales_only_user")

    # Master data employee/worker ditolak untuk Kasir, diizinkan untuk admin/Manajer
    for dom in ("employee", "worker"):
        assert client.get(f"/api/reports/pdf/master-data/{dom}", headers=kasir_h).status_code == 403
        assert client.get(f"/api/reports/pdf/master-data/{dom}", headers=admin_h).status_code != 403
        assert client.get(f"/api/reports/pdf/master-data/{dom}", headers=mgr_h).status_code != 403

    # User dengan sales.can_view=1 (tanpa reports.can_view) tetap boleh preview invoice penjualan, namun ditolak laporan TB
    r_sales_pdf = client.get("/api/sales/invoices/INV-T06-001/commercial-invoice-preview", headers=sales_only_h)
    assert r_sales_pdf.status_code != 403
    r_tb_pdf = client.get("/api/reports/pdf/trial-balance", headers=sales_only_h)
    assert r_tb_pdf.status_code == 403
