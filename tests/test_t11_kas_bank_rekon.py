import shutil
import sqlite3
from decimal import Decimal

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
from core.reconciliation_service import (
    execute_manual_match,
    execute_quick_adjustment,
    execute_unmatch,
    finalize_bank_reconciliation,
    get_reconciliation_report,
)
from migrations.runner import _create_database, _seed_data
from routes import AUTH_ROUTER, GL_ROUTERS

SECRET_KEY = "test-secret-t11-hmac-key-0123456789abcdef"


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20001, "HQ11", "Kantor Pusat Sintetik T11", 1),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20002, "CB11", "Cabang Sintetik T11", 1),
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', ?)", (SECRET_KEY,))
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'T11' WHERE is_active = 1")

    ensure_default_templates(adapter)

    cats = [
        ("AST", "Aset", "D", "BS", 1),
        ("LIA", "Liabilitas", "K", "BS", 2),
        ("REV", "Pendapatan", "K", "PL", 3),
        ("EXP", "Beban", "D", "PL", 4),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 20001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {r["kode"]: r["id"] for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()}

    # Sengaja memakai kode COA sintetik non-11000 / non-11100 untuk menguji zero-hardcode prefix
    coas = [
        ("10101", "Kas Sintetik Utama", cat_ids["AST"], "ROLE_CASH_PHYSICAL", 0),
        ("10202", "Bank Sintetik Operasional", cat_ids["AST"], "ROLE_BANK_ACCOUNT", 0),
        ("10999", "Akun Kontra Kas Sintetik", cat_ids["AST"], "ROLE_CASH_PHYSICAL", 1),
        ("11999", "Dana Kerja Imprest Sintetik", cat_ids["AST"], "ROLE_ADVANCE_EMPLOYEE", 0),
        ("20101", "Hutang Usaha Sintetik", cat_ids["LIA"], "ROLE_PAYABLE_TRADE", 0),
        ("40201", "Pendapatan Bunga Bank Sintetik", cat_ids["REV"], "ROLE_REVENUE_OTHER", 0),
        ("60101", "Beban Operasional Sintetik", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL", 0),
        ("60102", "Beban Administrasi Bank Sintetik", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL", 0),
    ]
    for kode, nama, cat_id, anchor_1, is_contra in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, ?, 1, ?, 20001)",
            (kode, nama, cat_id, is_contra, anchor_1),
        )

    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_kas', '10101')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_kas_kecil', '11999')")

    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-T11-01', 'Bank Sintetik', '9988776655', 'PT Sintetik T11', '10202', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, is_active, branch_id) "
        "VALUES ('EMP-T11', 'Pegawai Pemegang Dana T11', 1, 20001)"
    )

    pw = hash_password("Password123!")
    for uname, branch_id in [("akuntan_andi", 20001), ("auditor_budi", 20001)]:
        adapter.execute(
            """INSERT OR IGNORE INTO users
               (username, nama, password_hash, role, is_active, branch_id, created_by)
               VALUES (?, ?, ?, 'admin', 1, ?, 'seed')""",
            (uname, uname.replace("_", " ").title(), pw, branch_id),
        )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="coffee.co GL (T-11 Test)")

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
    base = tmp_path_factory.mktemp("t11_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_t11.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _auth_headers(username: str = "akuntan_andi") -> dict[str, str]:
    with db() as c:
        token = create_token(
            username,
            SECRET_KEY,
            device_id="pytest-t11",
            user_agent="pytest",
            c=c,
        )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


# ── SUITE F-02: Guard KK Berbasis Taksonomi (Zero Hardcode 11000/11100) ──────────


def test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank(client):
    hdrs = _auth_headers()
    res = client.post(
        "/api/transactions",
        headers=hdrs,
        json={
            "tanggal": "2026-11-10",
            "modul": "KK",
            "keterangan": "Bayar beban pakai kas berkode non-11000",
            "lines": [
                {"coa_kode": "60101", "debit": "125000.00", "kredit": "0", "keterangan": "Beban"},
                {"coa_kode": "10101", "debit": "0", "kredit": "125000.00", "keterangan": "Kas"},
            ],
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["ok"] is True


def test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil(client):
    hdrs = _auth_headers()
    res = client.post(
        "/api/transactions",
        headers=hdrs,
        json={
            "tanggal": "2026-11-10",
            "modul": "KK",
            "keterangan": "Pengisian dana kerja imprest",
            "lines": [
                {"coa_kode": "11999", "debit": "300000.00", "kredit": "0", "keterangan": "Dana Kerja", "employee_kode": "EMP-T11"},
                {"coa_kode": "10202", "debit": "0", "kredit": "300000.00", "keterangan": "Bank"},
            ],
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["ok"] is True


def test_t11_f02_kk_rejects_debit_cash_bank(client):
    hdrs = _auth_headers()
    res = client.post(
        "/api/transactions",
        headers=hdrs,
        json={
            "tanggal": "2026-11-10",
            "modul": "KK",
            "keterangan": "Salah arah: Kas di Debit",
            "lines": [
                {"coa_kode": "10101", "debit": "100000.00", "kredit": "0", "keterangan": "Kas"},
                {"coa_kode": "20101", "debit": "0", "kredit": "100000.00", "keterangan": "Hutang"},
            ],
        },
    )
    assert res.status_code == 400
    assert "Kredit" in res.json()["detail"]


def test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account(client):
    hdrs = _auth_headers()
    res_no_cash = client.post(
        "/api/transactions",
        headers=hdrs,
        json={
            "tanggal": "2026-11-10",
            "modul": "KK",
            "keterangan": "Tanpa akun Kas/Bank di Kredit",
            "lines": [
                {"coa_kode": "60101", "debit": "100000.00", "kredit": "0", "keterangan": "Beban"},
                {"coa_kode": "20101", "debit": "0", "kredit": "100000.00", "keterangan": "Hutang"},
            ],
        },
    )
    assert res_no_cash.status_code == 400

    res_contra = client.post(
        "/api/transactions",
        headers=hdrs,
        json={
            "tanggal": "2026-11-10",
            "modul": "KK",
            "keterangan": "Kredit akun kontra kas",
            "lines": [
                {"coa_kode": "60101", "debit": "100000.00", "kredit": "0", "keterangan": "Beban"},
                {"coa_kode": "10999", "debit": "0", "kredit": "100000.00", "keterangan": "Kontra"},
            ],
        },
    )
    assert res_contra.status_code == 400


def test_t11_f02_kk_reversal_bypass_preserved(client):
    hdrs = _auth_headers()
    created = client.post(
        "/api/transactions",
        headers=hdrs,
        json={
            "tanggal": "2026-11-10",
            "modul": "KK",
            "keterangan": "Voucher KK untuk uji reversal",
            "lines": [
                {"coa_kode": "60101", "debit": "75000.00", "kredit": "0", "keterangan": "Beban"},
                {"coa_kode": "10202", "debit": "0", "kredit": "75000.00", "keterangan": "Bank"},
            ],
        },
    )
    assert created.status_code == 200, created.text
    no_dok = created.json()["no_dokumen"]

    voided = client.delete(f"/api/transactions/{no_dok}", headers=hdrs)
    assert voided.status_code == 200, voided.text
    assert voided.json()["ok"] is True


# ── SUITE F-05: Kontrak Laporan Rekonsiliasi Dual-Ledger ────────────────────────


def _post_bank_journal(client, hdrs, tanggal: str, nominal_rp: str, arah: str, contra_coa: str, memo: str) -> tuple[str, int]:
    if arah == "IN":
        lines = [
            {"coa_kode": "10202", "debit": nominal_rp, "kredit": "0", "keterangan": memo},
            {"coa_kode": contra_coa, "debit": "0", "kredit": nominal_rp, "keterangan": memo},
        ]
    else:
        lines = [
            {"coa_kode": contra_coa, "debit": nominal_rp, "kredit": "0", "keterangan": memo},
            {"coa_kode": "10202", "debit": "0", "kredit": nominal_rp, "keterangan": memo},
        ]
    res = client.post(
        "/api/journal",
        headers=hdrs,
        json={"tanggal": tanggal, "modul": "JU", "keterangan": memo, "lines": lines},
    )
    assert res.status_code == 200, res.text
    j_kode = res.json()["no_dokumen"]
    with db() as c:
        row_jl = c.execute(
            "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode='10202'",
            (j_kode,),
        ).fetchone()
    return j_kode, int(row_jl["id"])


def test_t11_f05_reconciliation_report_in_progress_and_finalized_parity(client):
    hdrs = _auth_headers()
    j_cr_kode, j_cr_lid = _post_bank_journal(client, hdrs, "2026-11-05", "500000.00", "IN", "40201", "Bunga matched")
    j_db_kode, j_db_lid = _post_bank_journal(client, hdrs, "2026-11-06", "150000.00", "OUT", "60101", "Beban matched")
    _post_bank_journal(client, hdrs, "2026-11-08", "100000.00", "IN", "40201", "Buku saja masuk")
    _post_bank_journal(client, hdrs, "2026-11-09", "80000.00", "OUT", "60101", "Buku saja keluar")

    with db() as c:
        c.begin_write()
        # Saldo awal bank = 1.000.000 Rp (100_000_000 sen)
        # Urutan mutasi: +500.000 -> 1.500.000, -150.000 -> 1.350.000, +200.000 -> 1.550.000, -50.000 -> 1.500.000
        stmts = [
            ("STMT-T11-01", "2026-11-05", "CR", 50_000_000, 150_000_000, "Kredit Bank Matched"),
            ("STMT-T11-02", "2026-11-06", "DB", 15_000_000, 135_000_000, "Debet Bank Matched"),
            ("STMT-T11-03", "2026-11-07", "CR", 20_000_000, 155_000_000, "Kredit Bank Timing"),
            ("STMT-T11-04", "2026-11-07", "DB", 5_000_000, 150_000_000, "Debet Bank Timing"),
        ]
        for idx_id, tgl, arah, nom_sen, saldo_sen, ket in stmts:
            c.execute(
                "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
                "VALUES (?, 1, ?, ?, ?, ?, ?, 'STAGING', '2026-11', 20001)",
                (idx_id, tgl, ket, nom_sen, arah, saldo_sen),
            )
        # Samakan saldo awal buku = 1.000.000 Rp agar saat semua seimbang difference == 0
        c.execute(
            "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (20001, '10202', '2026', 100000000, 0)"
        )

    assert execute_manual_match("STMT-T11-01", j_cr_kode, j_cr_lid) is True
    assert execute_manual_match("STMT-T11-02", j_db_kode, j_db_lid) is True

    rep_res = client.get("/api/bank/reconciliations/report?account_id=1&periode=2026-11", headers=hdrs)
    assert rep_res.status_code == 200, rep_res.text
    rep = rep_res.json()["data"]

    assert rep["summary"]["status"] == "IN_PROGRESS"
    assert rep["summary"]["counts"] == {
        "total_lines_count": 6,
        "matched_pairs_count": 2,
        "unmatched_bank_count": 2,
        "unmatched_book_count": 2,
        "total_bank_statements": 4,
    }
    assert (
        rep["summary"]["bank_opening_balance_sen"]
        + rep["summary"]["bank_total_cr_sen"]
        - rep["summary"]["bank_total_db_sen"]
        == rep["summary"]["bank_closing_balance_sen"]
    )
    assert (
        rep["summary"]["book_opening_balance_sen"]
        + rep["summary"]["book_total_dr_sen"]
        - rep["summary"]["book_total_cr_sen"]
        == rep["summary"]["book_closing_balance_sen"]
    )
    assert rep["summary"]["bank_total_cr_sen"] == 70_000_000
    assert rep["summary"]["bank_total_db_sen"] == 20_000_000
    assert rep["summary"]["book_total_dr_sen"] == 60_000_000
    assert rep["summary"]["book_total_cr_sen"] == 23_000_000

    by_ref = {(r["line_type"], r["bank_statement_index_id"], r["matched_journal_kode"]): r for r in rep["lines"]}
    r_m_in = by_ref[("MATCHED", "STMT-T11-01", j_cr_kode)]
    assert r_m_in["bank_masuk"] == 500000.0 and r_m_in["bank_keluar"] is None
    assert r_m_in["gl_debet"] == 500000.0 and r_m_in["gl_kredit"] is None
    assert r_m_in["contra_coa_kode"] == "40201"
    assert r_m_in["contra_coa_nama"] == "Pendapatan Bunga Bank Sintetik"

    r_bk_t = by_ref[("BANK_TIMING", "STMT-T11-03", None)]
    assert r_bk_t["bank_masuk"] == 200000.0 and r_bk_t["bank_keluar"] is None
    assert r_bk_t["gl_debet"] is None and r_bk_t["gl_kredit"] is None

    # Cek mode FINALIZED (setelah seimbang: difference == 0 -> bank & book timing saling tutup di rekonsiliasi)
    finalized = finalize_bank_reconciliation(
        account_id=1,
        periode="2026-11",
        prepared_by="akuntan_andi",
        approved_by="auditor_budi",
        notes="Finalisasi T11",
    )
    assert finalized["difference"] == 0

    with db() as c:
        fin_rep = get_reconciliation_report(c, account_id=1, periode="2026-11", branch_id=20001)

    assert fin_rep["summary"]["status"] == "FINALIZED"
    assert (
        fin_rep["summary"]["bank_opening_balance_sen"]
        + fin_rep["summary"]["bank_total_cr_sen"]
        - fin_rep["summary"]["bank_total_db_sen"]
        == fin_rep["summary"]["bank_closing_balance_sen"]
    )
    assert (
        fin_rep["summary"]["book_opening_balance_sen"]
        + fin_rep["summary"]["book_total_dr_sen"]
        - fin_rep["summary"]["book_total_cr_sen"]
        == fin_rep["summary"]["book_closing_balance_sen"]
    )
    assert fin_rep["summary"]["counts"]["matched_pairs_count"] == 2
    assert fin_rep["summary"]["counts"]["unmatched_bank_count"] == 2
    assert fin_rep["summary"]["counts"]["unmatched_book_count"] == 2
    assert fin_rep["summary"]["counts"]["total_bank_statements"] == 4


# ── SUITE F-06 & F-65: Universal COA & User Pelaku Aktual ──────────────────────


def test_t11_f06_find_contra_coa_universal_across_branch():
    with db() as c:
        c.begin_write()
        # Master COA tetap di HQ (20001); aktifkan node Cabang 20002
        c.execute("UPDATE settings SET value='20002' WHERE key='current_branch_id'")
        c.execute(
            "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
            "VALUES (2, 'BNK-CB11', 'Bank Cabang', '5544332211', 'Cabang T11', '10202', 1, 20002)"
        )
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-CB-01', 2, '2026-11-11', 'Admin Bank Cabang', 2500000, 'DB', 7500000, 'STAGING', '2026-11', 20002)"
        )
        c.execute(
            "INSERT INTO journal_header(kode, tanggal, modul, keterangan, source_type, source_kode, created_by, branch_id, is_active, is_void) "
            "VALUES ('JRN-CB-01', '2026-11-11', 'JU', 'Biaya admin cabang', 'manual', 'JRN-CB-01', 'akuntan_andi', 20002, 1, 0)"
        )
        c.execute(
            "INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, keterangan, branch_id) "
            "VALUES ('JRN-CB-01', 1, '60102', 2500000, 0, 'Admin', 20002)"
        )
        c.execute(
            "INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, keterangan, branch_id) "
            "VALUES ('JRN-CB-01', 2, '10202', 0, 2500000, 'Bank', 20002)"
        )

    assert execute_manual_match("STMT-CB-01", "JRN-CB-01", 2) is True

    with db() as c:
        rep = get_reconciliation_report(c, account_id=2, periode="2026-11", branch_id=20002)

    assert len(rep["lines"]) == 1
    assert rep["lines"][0]["contra_coa_kode"] == "60102"
    assert rep["lines"][0]["contra_coa_nama"] == "Beban Administrasi Bank Sintetik"


def test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed(client):
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-QA-01', 1, '2026-11-12', 'Biaya Admin Bulanan', 1500000, 'DB', 98500000, 'STAGING', '2026-11', 20001)"
        )

    with pytest.raises(ValueError, match="user_name"):
        execute_quick_adjustment(
            bank_line_kode="STMT-QA-01",
            contra_coa_kode="60102",
            keterangan="Harus gagal",
            user_name="   ",
        )

    with pytest.raises(ValueError, match="void_by"):
        execute_unmatch(bank_line_kode="STMT-QA-01", void_by="")

    hdrs_andi = _auth_headers("akuntan_andi")
    qa_res = client.post(
        "/api/bank-lines/STMT-QA-01/quick-adjust",
        headers=hdrs_andi,
        json={"contra_coa_kode": "60102", "keterangan": "Admin bank November"},
    )
    assert qa_res.status_code == 200, qa_res.text
    j_kode = qa_res.json()["data"]["journal_kode"]

    with db() as c:
        jh_created = c.execute("SELECT created_by FROM journal_header WHERE kode=?", (j_kode,)).fetchone()
    assert jh_created["created_by"] == "akuntan_andi"

    hdrs_budi = _auth_headers("auditor_budi")
    unmatch_res = client.delete("/api/bank-lines/STMT-QA-01/match", headers=hdrs_budi)
    assert unmatch_res.status_code == 200, unmatch_res.text

    with db() as c:
        jh_orig = c.execute("SELECT is_void, void_by FROM journal_header WHERE kode=?", (j_kode,)).fetchone()
        jh_rev = c.execute(
            "SELECT created_by FROM journal_header WHERE kode=?", (f"REV-{j_kode}",)
        ).fetchone()
        stmt = c.execute("SELECT status, ref_module, ref_kode, link_02 FROM bank_statements WHERE index_id='STMT-QA-01'").fetchone()

    assert jh_orig["is_void"] == 1
    assert jh_orig["void_by"] == "auditor_budi"
    assert jh_orig["void_by"] != "system"
    assert jh_rev["created_by"] == "auditor_budi"
    assert stmt["status"] == "STAGING"
    assert stmt["ref_module"] == ""
    assert stmt["ref_kode"] == ""
    assert stmt["link_02"] is None
