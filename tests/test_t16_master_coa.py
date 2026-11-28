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
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', 'test-secret-t16-key-0123456789abcdef')"
    )

    ensure_default_templates(adapter)

    # COA Category & Master Prerequisites
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (101, 'AST', 'Aset Uji', 'D', 'BS', 1, 1, 10000)"
    )
    cat_id = adapter.execute("SELECT id FROM coa_categories WHERE kode='AST'").fetchone()["id"]

    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES ('CC-T16', 'Proyek Uji', 'Aktif', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors (kode, nama, is_active, branch_id) VALUES ('VND-T16', 'Vendor Uji', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers (kode, nama, is_active, branch_id) VALUES ('CUST-T16', 'Customer Uji', 1, 10000)"
    )

    # 1. Parent account & Clean accounts (0-trace)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11000, '1100000', 'Kas & Bank Uji', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11099, '1100099', 'Akun Bersih Aktif', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11098, '1100098', 'Akun Bersih Nonaktif', ?, 11000, 1, 0, 0, 'ROLE_CASH_PHYSICAL', 10000)""",
        (cat_id,),
    )

    # 2. Solo child of parent 1200000 (to test parent is_leaf recovery on hard delete)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (12000, '1200000', 'Piutang Parent Uji', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (12001, '1200001', 'Piutang Solo Child', ?, 12000, 1, 0, 1, 'ROLE_RECEIVABLE_TRADE', 10000)""",
        (cat_id,),
    )

    # 3. Account with POSTED journal_lines (1100010) + VOID journal_lines (1100011)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11010, '1100010', 'Kas Kecil Berjurnal', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11011, '1100011', 'Akun Jurnal Void', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO journal_header
           (kode, tanggal, modul, is_void, branch_id, created_by)
           VALUES ('JRN-T16-001', '2026-11-20', 'GL', 0, 10000, 'system')"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO journal_lines
           (header_kode, id, coa_kode, debit, kredit, branch_id)
           VALUES ('JRN-T16-001', 1, '1100010', 5000000, 0, 10000)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO journal_header
           (kode, tanggal, modul, is_void, branch_id, created_by)
           VALUES ('JRN-T16-VOID', '2026-11-20', 'GL', 1, 10000, 'system')"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO journal_lines
           (header_kode, id, coa_kode, debit, kredit, branch_id)
           VALUES ('JRN-T16-VOID', 1, '1100011', 2500000, 0, 10000)"""
    )

    # 4. Account with saldo_awal (1100012)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11012, '1100012', 'Akun Saldo Awal', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO saldo_awal
           (branch_id, coa_kode, periode, debit, kredit, created_by)
           VALUES (10000, '1100012', '2026-01', 10000000, 0, 'system')"""
    )

    # 5. Account used in settings (1100030)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11030, '1100030', 'Akun Pengaturan', ?, 11000, 1, 0, 1, 'ROLE_CASH_PHYSICAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('default_cash_account', '1100030')"
    )

    # 6. Account used in payment_methods.default_coa_kode (1100040)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11040, '1100040', 'Akun Metode Bayar Default', ?, 11000, 1, 0, 1, 'ROLE_BANK_ACCOUNT', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO payment_methods
           (kode, label, default_coa_kode, is_active)
           VALUES ('PM-T16', 'Transfer Test', '1100040', 1)"""
    )

    # 7. Account used in bank_statements.coa_lawan (1100050) & bank_statement_lines (1100051)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11050, '1100050', 'Akun Bank Lawan', ?, 11000, 1, 0, 1, 'ROLE_BANK_ACCOUNT', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11051, '1100051', 'Akun Bank Staging Line', ?, 11000, 1, 0, 1, 'ROLE_BANK_ACCOUNT', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES (1, 'BA-01', 'BCA', '1234567890', 'PT Coffee', '1100040', 1, 10000)"
    )
    adapter.execute(
        """INSERT OR IGNORE INTO bank_statements
           (index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, coa_lawan, status, periode, branch_id)
           VALUES ('BS-IDX-01', 1, '2026-11-20', 'Setoran', 1000000, 'CR', 1000000, '1100050', 'STAGING', '2026-11', 10000)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO bank_statement_lines
           (statement_index_id, id, index_id, coa_kode, nominal, arah, is_void, branch_id)
           VALUES ('BS-IDX-01', 1, 'BS-LINE-01', '1100051', 1000000, 'CR', 0, 10000)"""
    )

    # 8. Account used in employees.coa_beban_gaji_kode (1100060) & workers.coa_kasbon_kode (1100061)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11060, '1100060', 'Akun Gaji Pegawai', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11061, '1100061', 'Akun Kasbon Pekerja', ?, 11000, 1, 0, 1, 'ROLE_ADVANCE_EMPLOYEE', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO employees
           (kode, nama, jabatan, divisi, no_ktp, npwp, gaji_pokok, coa_beban_gaji_kode, status, is_active, branch_id)
           VALUES ('EMP-T16', 'Staf Akunting', 'Staf', 'FIN', '3201010101019999', '123456789012399', 500000000, '1100060', 'Aktif', 1, 10000)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO workers
           (kode, nama, keahlian, coa_kasbon_kode, status, is_active, branch_id)
           VALUES ('WRK-T16', 'Tukang Uji', 'Sipil', '1100061', 'Aktif', 1, 10000)"""
    )

    # 9. Account used in inv_categories (1100070)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11070, '1100070', 'Akun Persediaan Uji', ?, 11000, 1, 0, 1, 'ROLE_INVENTORY', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO inv_categories
           (kode, nama, coa_persediaan_kode, is_active, branch_id)
           VALUES ('CAT-T16', 'Bahan Baku', '1100070', 1, 10000)"""
    )

    # 10. Parent with active child (1300000 -> 1300001) & Parent with INACTIVE child (1310000 -> 1310001)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (13000, '1300000', 'Parent Dengan Anak Aktif', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (13001, '1300001', 'Anak Masih Aktif', ?, 13000, 1, 0, 1, 'ROLE_RECEIVABLE_TRADE', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (13100, '1310000', 'Parent Dengan Anak Nonaktif', ?, 0, 0, 1, 'ROLE_HEADER', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (13101, '1310001', 'Anak Sudah Nonaktif', ?, 13100, 1, 0, 0, 'ROLE_RECEIVABLE_TRADE', 10000)""",
        (cat_id,),
    )

    # 11. Account with active draft purchase_invoice_lines (1100020)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11020, '1100020', 'Akun Biaya Draft PI', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO purchase_invoices
           (kode, tanggal, vendor_kode, status, branch_id, created_by)
           VALUES ('PI-T16-001', '2026-11-20', 'VND-T16', 'DRAFT', 10000, 'system')"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO purchase_invoice_lines
           (header_kode, id, coa_kode, nominal, branch_id)
           VALUES ('PI-T16-001', 1, '1100020', 10000000, 10000)"""
    )

    # 12. Account with purchase_order_lines (1100021) & sales_order_lines (1100022)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11021, '1100021', 'Akun PO Uji', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO purchase_orders
           (kode, tanggal, vendor_kode, status, branch_id, created_by)
           VALUES ('PO-T16-001', '2026-11-20', 'VND-T16', 'CLOSED', 10000, 'system')"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO purchase_order_lines
           (header_kode, id, keterangan, harga, coa_kode)
           VALUES ('PO-T16-001', 1, 'Item PO', 5000000, '1100021')"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11022, '1100022', 'Akun SO Uji', ?, 11000, 1, 0, 1, 'ROLE_REVENUE_MAIN', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO sales_orders
           (kode, tanggal, customer_kode, status, branch_id, created_by)
           VALUES ('SO-T16-001', '2026-11-20', 'CUST-T16', 'CLOSED', 10000, 'system')"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO sales_order_lines
           (header_kode, id, keterangan, harga, coa_kode)
           VALUES ('SO-T16-001', 1, 'Item SO', 5000000, '1100022')"""
    )

    # 13. Account with vendor_contracts (1100023)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11023, '1100023', 'Akun Kontrak Vendor Aktif', ?, 11000, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO vendor_contracts
           (kode, tanggal, vendor_kode, cost_center, coa_kode, uraian, nilai_kontrak_sen, status, branch_id, created_by)
           VALUES ('VC-T16-001', '2026-11-20', 'VND-T16', 'CC-T16', '1100023', 'Kontrak Uji', 10000000, 'AKTIF', 10000, 'system')"""
    )

    # 14. Account with ahs_coa_mapping_lines (1100024)
    adapter.execute(
        """INSERT OR IGNORE INTO coa
           (id, kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
           VALUES (11024, '1100024', 'Akun AHS Mapping', ?, 11000, 1, 0, 1, 'ROLE_COGS', 10000)""",
        (cat_id,),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO ahs_coa_mapping (id, ahs_type, is_strict) VALUES (1, 'BAHAN', 0)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO ahs_coa_mapping_lines (mapping_id, id, coa_kode) VALUES (1, 1, '1100024')"
    )

    # Custom templates for RBAC testing
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:CoaOperator', 'CoaOperator', '', 'template', 0, 10000, 'system')"""
    )
    op_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:CoaOperator'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'coa', 10000, 1, 1, 1, 0, 0, 0, 'system')""",
        (op_tpl["id"],),
    )

    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:CoaManager', 'CoaManager', '', 'template', 0, 10000, 'system')"""
    )
    mgr_tpl = adapter.execute("SELECT id FROM users WHERE username = 'TPL:CoaManager'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'coa', 10000, 1, 1, 1, 1, 0, 0, 'system')""",
        (mgr_tpl["id"],),
    )

    # Seed test users for RBAC
    pw = hash_password("Password123!")
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('admin_t16', 'Admin Test', ?, 'admin', 1, 10000, 'system')""",
        (pw,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('viewer_t16', 'Viewer Test', ?, 'Viewer', 1, 10000, 'system')""",
        (pw,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('op_t16', 'Operator Test', ?, 'CoaOperator', 1, 10000, 'system')""",
        (pw,),
    )
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('mgr_t16', 'Manager Test', ?, 'CoaManager', 1, 10000, 'system')""",
        (pw,),
    )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="coffee.co GL (T-16 Test)")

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
    base = tmp_path_factory.mktemp("t16_coa_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_t16.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _auth_headers(username: str) -> dict[str, str]:
    with db() as c:
        token = create_token(
            username,
            "test-secret-t16-key-0123456789abcdef",
            c=c,
        )
    return {"Authorization": f"Bearer {token}"}


# =========================================================================
# TEST 1: Zero-Trace Hard Delete Berhasil (Aktif & Nonaktif, Pulihkan Parent is_leaf)
# =========================================================================
def test_01_hard_delete_zero_trace_success():
    client = TestClient(app)
    headers = _auth_headers("admin_t16")

    # 1A. Precheck akun bersih 1100099
    resp = client.get("/api/coa/1100099/precheck", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["can_deactivate"] is True
    assert data["can_hard_delete"] is True
    assert len(data["hard_delete_reasons"]) == 0
    assert data["impact"]["total_refs"] == 0

    # 1B. Hard delete akun 1100099 (aktif)
    del_resp = client.delete("/api/coa/1100099/permanent", headers=headers)
    assert del_resp.status_code == 200, del_resp.text
    del_json = del_resp.json()
    assert del_json["status"] == "deleted"
    assert del_json["kode"] == "1100099"

    with db() as c:
        row = c.execute("SELECT * FROM coa WHERE kode = '1100099'").fetchone()
        assert row is None, "Akun 1100099 seharusnya terhapus fisik dari database"

        audit = c.execute(
            "SELECT * FROM audit_log WHERE table_name = 'coa' AND action = 'DELETE'"
        ).fetchone()
        assert audit is not None, "Audit log DELETE wajib tercatat"

    # 1C. Hard delete akun 1100098 (non-aktif)
    del_resp2 = client.delete("/api/coa/1100098/permanent", headers=headers)
    assert del_resp2.status_code == 200, del_resp2.text
    with db() as c:
        assert c.execute("SELECT * FROM coa WHERE kode = '1100098'").fetchone() is None

    # 1D. Hard delete solo child 1200001 -> Verifikasi parent 1200000 pulih menjadi is_leaf = 1
    with db() as c:
        parent_before = c.execute("SELECT is_leaf FROM coa WHERE kode = '1200000'").fetchone()
        assert parent_before["is_leaf"] == 0

    del_resp3 = client.delete("/api/coa/1200001/permanent", headers=headers)
    assert del_resp3.status_code == 200, del_resp3.text

    with db() as c:
        assert c.execute("SELECT * FROM coa WHERE kode = '1200001'").fetchone() is None
        parent_after = c.execute("SELECT is_leaf FROM coa WHERE kode = '1200000'").fetchone()
        assert parent_after["is_leaf"] == 1


# =========================================================================
# TEST 2: Hard Delete Fail-Closed Guardrails (Seluruh Celah F-75 Ditolak HTTP 409)
# =========================================================================
def test_02_hard_delete_fail_closed_guardrails():
    client = TestClient(app)
    headers = _auth_headers("admin_t16")

    # Daftar akun berjejak yang WAJIB ditolak HTTP 409 oleh Hard Delete
    blocked_cases = [
        ("1100010", "journal_lines"),          # Jurnal POSTED
        ("1100011", "journal_lines"),          # Jurnal VOID
        ("1100012", "saldo_awal"),             # Saldo Awal
        ("1100030", "settings"),               # Settings value
        ("1100040", "Metode Pembayaran"),      # payment_methods.default_coa_kode
        ("1100050", "bank_statements"),        # bank_statements.coa_lawan
        ("1100051", "bank_statement_lines"),   # bank_statement_lines.coa_kode
        ("1100060", "employees"),              # employees.coa_beban_gaji_kode
        ("1100061", "Pekerja"),                # workers.coa_kasbon_kode
        ("1100070", "inv_categories"),         # inv_categories.coa_persediaan_kode
        ("1100021", "Pesanan Pembelian"),      # purchase_order_lines (meski CLOSED)
        ("1100022", "Pesanan Penjualan"),      # sales_order_lines (meski CLOSED)
        ("1100023", "Kontrak Vendor"),         # vendor_contracts
        ("1100024", "Pemetaan AHS"),           # ahs_coa_mapping_lines
        ("1300000", "sub-akun"),               # parent dengan child aktif
        ("1310000", "sub-akun"),               # parent dengan child non-aktif
    ]

    for kode, expected_kw in blocked_cases:
        resp = client.delete(f"/api/coa/{kode}/permanent", headers=headers)
        assert resp.status_code == 409, f"Akun {kode} seharusnya ditolak 409, got {resp.status_code}: {resp.text}"
        assert expected_kw.lower() in resp.json()["detail"].lower(), (
            f"Akun {kode} detail '{resp.json()['detail']}' tidak memuat '{expected_kw}'"
        )


# =========================================================================
# TEST 3: Soft Deactivate & Reactivate Behavior
# =========================================================================
def test_03_soft_deactivate_behavior():
    client = TestClient(app)
    headers = _auth_headers("admin_t16")

    # 3A. Akun dengan riwayat journal_lines (1100010) & saldo_awal (1100012) BOLEH dinonaktifkan
    for kode in ("1100010", "1100012"):
        pre = client.get(f"/api/coa/{kode}/precheck", headers=headers).json()
        assert pre["can_deactivate"] is True, f"{kode} seharusnya can_deactivate=True"
        assert pre["can_hard_delete"] is False, f"{kode} seharusnya can_hard_delete=False"

        deact_resp = client.delete(f"/api/coa/{kode}", headers=headers)
        assert deact_resp.status_code == 200, deact_resp.text
        assert deact_resp.json()["status"] == "deactivated"

        with db() as c:
            row = c.execute("SELECT is_active FROM coa WHERE kode = ?", (kode,)).fetchone()
            assert row is not None and row["is_active"] == 0

    # 3B. Tolak deactivate HTTP 400 pada dokumen berjalan / master aktif / child aktif
    blocked_deact_cases = [
        ("1300000", "sub-akun"),            # Child aktif
        ("1100020", "purchase_invoices"),   # purchase_invoice_lines DRAFT
        ("1100023", "Kontrak Vendor"),      # vendor_contracts AKTIF
        ("1100040", "Metode Pembayaran"),   # payment_methods.default_coa_kode aktif
        ("1100061", "Pekerja"),             # workers aktif (coa_kasbon_kode)
    ]

    for kode, expected_kw in blocked_deact_cases:
        resp = client.delete(f"/api/coa/{kode}", headers=headers)
        assert resp.status_code == 400, f"Deactivate {kode} seharusnya 400, got {resp.status_code}: {resp.text}"
        assert expected_kw.lower() in resp.json()["detail"].lower()

    # 3C. Reactivate akun 1100010
    react_resp = client.put("/api/coa/1100010/reactivate", headers=headers)
    assert react_resp.status_code == 200, react_resp.text
    assert react_resp.json()["status"] == "reactivated"

    with db() as c:
        row_react = c.execute("SELECT is_active FROM coa WHERE kode = '1100010'").fetchone()
        assert row_react["is_active"] == 1


# =========================================================================
# TEST 4: RBAC Enforcement
# =========================================================================
def test_04_rbac_enforcement():
    client = TestClient(app)

    # 4A. Viewer tidak boleh delete permanent maupun soft deactivate
    viewer_headers = _auth_headers("viewer_t16")
    assert client.delete("/api/coa/1100099/permanent", headers=viewer_headers).status_code == 403
    assert client.delete("/api/coa/1100099", headers=viewer_headers).status_code == 403

    # 4B. Operator (can_view=1, can_create=1, can_edit=1, can_delete=0) ditolak 403
    op_headers = _auth_headers("op_t16")
    assert client.delete("/api/coa/1100099/permanent", headers=op_headers).status_code == 403
    assert client.delete("/api/coa/1100099", headers=op_headers).status_code == 403

    # 4C. Manajer (can_delete=1) diizinkan 200
    mgr_headers = _auth_headers("mgr_t16")
    assert client.delete("/api/coa/1100099/permanent", headers=mgr_headers).status_code == 200
