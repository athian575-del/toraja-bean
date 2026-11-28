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
from core.tax_helper import record_tax_ledger_entry
from migrations.runner import _create_database, _seed_data
from routes import AUTH_ROUTER, GL_ROUTERS

SECRET_KEY = "test-secret-t14-hmac-key-0123456789abcdef"


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    # Multi-branch netral: HQ=20001, Cabang=20002
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20001, "HQX", "Kantor Pusat Sintetik", 1),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20002, "BRY", "Cabang Sintetik", 1),
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', ?)", (SECRET_KEY,))

    ensure_default_templates(adapter)

    # Template kustom: hanya Reports (view only), Payroll only
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:ReportsViewOnly', 'ReportsViewOnly', '', 'template', 0, 20001, 'system')"""
    )
    tpl_rep = adapter.execute("SELECT id FROM users WHERE username = 'TPL:ReportsViewOnly'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'reports', 20001, 1, 0, 0, 0, 0, 0, 'system')""",
        (tpl_rep["id"],),
    )

    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:TaxPayrollOperator', 'TaxPayrollOperator', '', 'template', 0, 20001, 'system')"""
    )
    tpl_pay = adapter.execute("SELECT id FROM users WHERE username = 'TPL:TaxPayrollOperator'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'payroll', 20001, 1, 1, 1, 0, 1, 1, 'system')""",
        (tpl_pay["id"],),
    )

    # COA Categories & Synthetic COA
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

    coas = [
        ("SYN-CASH", "Kas Toko Sintetik", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("SYN-BANK-A", "Bank Utama A", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-BANK-B", "Bank Cabang B", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-AR", "Piutang Usaha", cat_ids["AST"], "ROLE_RECEIVABLE_TRADE"),
        ("SYN-AR-RET", "Piutang Retensi Proyek", cat_ids["AST"], "ROLE_RECEIVABLE_RETENTION"),
        ("SYN-PPN-IN", "PPN Masukan", cat_ids["AST"], None),
        ("SYN-PPH23-PRE", "PPh 23 Dibayar Dimuka", cat_ids["AST"], None),
        ("SYN-AP", "Hutang Usaha", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("SYN-DP-CUST", "Uang Muka Pelanggan", cat_ids["LIA"], "ROLE_CUSTOMER_DP"),
        ("SYN-PPN-OUT", "PPN Keluaran", cat_ids["LIA"], None),
        ("SYN-PPH23-AP", "Utang PPh 23 Vendor", cat_ids["LIA"], None),
        ("SYN-PPH42-AP", "Utang PPh 4(2) Vendor", cat_ids["LIA"], None),
        ("SYN-PB1-AP", "Utang Pajak Restoran PB1", cat_ids["LIA"], None),
        ("SYN-UMKM-AP", "Utang PPh Final UMKM", cat_ids["LIA"], None),
        ("SYN-PPH21", "Hutang PPh 21", cat_ids["LIA"], None),
        ("SYN-BPJS-KES", "Hutang BPJS Kes", cat_ids["LIA"], None),
        ("SYN-BPJS-TK", "Hutang BPJS TK", cat_ids["LIA"], None),
        ("SYN-REV-SALES", "Pendapatan Penjualan", cat_ids["REV"], "ROLE_REVENUE_SALES"),
        ("SYN-REV-PROJ", "Pendapatan Proyek", cat_ids["REV"], "ROLE_REVENUE_SALES"),
        ("SYN-REV-OTHER", "Pendapatan Lain-Lain", cat_ids["REV"], None),
        ("SYN-EXP-OP", "Beban Operasional Pembelian", cat_ids["EXP"], None),
        ("SYN-EXP-UMKM", "Beban PPh Final UMKM 0.5%", cat_ids["EXP"], None),
    ]
    for kode, nama, cid, anc1 in coas:
        adapter.execute(
            """INSERT OR IGNORE INTO coa
               (kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
               VALUES (?, ?, ?, 1, 0, 1, ?, 20001)""",
            (kode, nama, cid, anc1),
        )

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'HQX' WHERE is_active = 1")

    # Bank Accounts per branch
    adapter.execute(
        """INSERT OR IGNORE INTO bank_accounts
           (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id)
           VALUES ('BNK-A', 'Bank Sintetik A', '111-222-333', 'PT Sintetik', 'SYN-BANK-A', 1, 20001)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO bank_accounts
           (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id)
           VALUES ('BNK-B', 'Bank Sintetik B', '444-555-666', 'PT Sintetik', 'SYN-BANK-B', 1, 20002)"""
    )

    # Payment Methods sudah di-seed oleh _seed_data; pastikan TUNAI mengarah ke SYN-CASH
    adapter.execute(
        "UPDATE payment_methods SET akun_debet_default = 'SYN-CASH' WHERE kode = 'TUNAI'"
    )
    adapter.execute(
        """INSERT OR IGNORE INTO vendors
           (kode, nama, npwp, is_pkp, is_active, branch_id)
           VALUES ('VND-SYN', 'Vendor Sintetik PKP', '0123456789012345', 1, 1, 20001)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO customers
           (kode, nama, npwp, is_active, branch_id)
           VALUES ('CUST-SYN', 'Pelanggan Sintetik Korporat', '9876543210987654', 1, 20001)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO cost_centers
           (kode, nama, status, is_active, tgl_mulai, tgl_selesai, nilai_kontrak, customer_kode, anchor_1, branch_id)
           VALUES ('PRJ-SYN', 'Proyek Sintetik A', 'Aktif', 1, '2026-01-01', '2026-12-31', 1000000000, 'CUST-SYN', 'SYN-REV-PROJ', 20001)"""
    )

    # Tax Jenis & Commercial Tax Rates (using explicit synthetic COAs)
    for tjk, tjl, req_pkp in (
        ("PPN", "Pajak Pertambahan Nilai", 1),
        ("PPH", "Pajak Penghasilan", 0),
        ("PB1", "Pajak Barang & Jasa Tertentu (PB1)", 0),
    ):
        adapter.execute(
            "INSERT OR IGNORE INTO tax_jenis(kode, label, requires_pkp, is_active) VALUES (?, ?, ?, 1)",
            (tjk, tjl, req_pkp),
        )

    rates = [
        ("PPN11-OUT", "PPN Keluaran 11%", "PPN", 1100, "SYN-PPN-OUT"),
        ("PPN11-IN", "PPN Masukan 11%", "PPN", 1100, "SYN-PPN-IN"),
        ("PPH23-AP", "PPh Pasal 23 Vendor 2%", "PPH", 200, "SYN-PPH23-AP"),
        ("PPH42-AP", "PPh Final Pasal 4(2) Vendor 10%", "PPH", 1000, "SYN-PPH42-AP"),
        ("PB1-10", "Pajak Restoran PB1 10%", "PB1", 1000, "SYN-PB1-AP"),
    ]
    for rk, rnama, rj, bp, coa_k in rates:
        adapter.execute(
            """INSERT OR REPLACE INTO tax_rates
               (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id)
               VALUES (?, ?, ?, ?, ?, '2026-01-01', 1, 20001)""",
            (rk, rnama, rj, bp, coa_k),
        )

    # Master Inventory JASA (diperlukan purchase_api.create_invoice)
    adapter.execute(
        """INSERT OR IGNORE INTO inv_categories
           (kode, nama, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id)
           VALUES ('CAT-JASA', 'Kategori Jasa Sintetik', 'SYN-EXP-OP', 'SYN-REV-SALES', 1, 20001)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO inv_items
           (kode, nama, jenis, category_kode, satuan, is_active, branch_id)
           VALUES ('ITM-JASA', 'Jasa Sintetik', 'JASA', 'CAT-JASA', 'LS', 1, 20001)"""
    )

    # Commercial & System Settings (periode default OPEN jika tidak ada di period_lock)
    settings_kv = [
        ("status_pkp", "1"),
        ("pkp_effective_date", "2026-01-01"),
        ("tax_regime", "CORPORATE_NORMAL"),
        ("entity_legal_type", "PT"),
        ("is_inventory_enabled", "0"),
        ("akun_kas_toko", "SYN-CASH"),
        ("akun_piutang", "SYN-AR"),
        ("akun_piutang_retensi", "SYN-AR-RET"),
        ("akun_hutang", "SYN-AP"),
        ("akun_hutang_usaha", "SYN-AP"),
        ("akun_uang_muka_customer", "SYN-DP-CUST"),
        ("akun_uang_muka_pelanggan", "SYN-DP-CUST"),
        ("akun_pendapatan_utama", "SYN-REV-SALES"),
        ("akun_pendapatan_proyek", "SYN-REV-PROJ"),
        ("akun_pendapatan_lain", "SYN-REV-OTHER"),
        ("akun_ppn_keluaran", "SYN-PPN-OUT"),
        ("akun_ppn_masukan", "SYN-PPN-IN"),
        ("akun_hutang_pph23", "SYN-PPH23-AP"),
        ("akun_hutang_pph42", "SYN-PPH42-AP"),
        ("akun_pb1_terutang", "SYN-PB1-AP"),
        ("akun_beban_pph_final_umkm", "SYN-EXP-UMKM"),
        ("akun_hutang_pph_final_umkm", "SYN-UMKM-AP"),
        ("akun_pph23_dibayar_dimuka", "SYN-PPH23-PRE"),
        ("akun_hutang_pph21", "SYN-PPH21"),
        ("akun_hutang_bpjs_kes", "SYN-BPJS-KES"),
        ("akun_hutang_bpjs_tk", "SYN-BPJS-TK"),
    ]
    for sk, sv in settings_kv:
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (sk, sv))

    # Test Users
    pw = hash_password("Secret#123")
    test_users = [
        ("boss_admin", "Boss Admin", "admin", None),
        ("reports_ro", "Reports Read Only", "ReportsViewOnly", None),
        ("tax_payroll_op", "Operator Pajak Payroll", "TaxPayrollOperator", None),
        ("kasir_ro", "Kasir Read Only", "Kasir", None),
        ("mandor_field", "Mandor Lapangan", "Mandor Lapangan", "WRK-M1"),
    ]
    for uname, nama, role, anchor_1 in test_users:
        adapter.execute(
            """INSERT OR IGNORE INTO users
               (username, nama, password_hash, role, is_active, branch_id, anchor_1, created_by)
               VALUES (?, ?, ?, ?, 1, 20001, ?, 'system')""",
            (uname, nama, pw, role, anchor_1),
        )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="coffee.co GL (T-14 Test)")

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
    base = tmp_path_factory.mktemp("t14_comm_tax_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_t14.sqlite")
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
            SECRET_KEY,
            device_id="pytest-t14",
            user_agent="pytest",
            c=c,
        )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


def _gl_totals_for_journal(c, jnl_kode: str) -> tuple[int, int]:
    r = c.execute(
        "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
        "FROM journal_lines WHERE header_kode = ?",
        (jnl_kode,),
    ).fetchone()
    return int(r["dr"]), int(r["cr"])


def test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset(client):
    h = _auth_headers("boss_admin")

    # 1. Purchase Invoice (DPP 100.000 Rp -> PPN Masukan 11.000 Rp = 1.100.000 sen)
    r_pi = client.post(
        "/api/purchase/invoices",
        headers=h,
        json={
            "no_invoice": "PI-T14-001",
            "tanggal": "2026-10-05",
            "vendor_kode": "VND-SYN",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "qty": 1,
                    "coa_kode": "SYN-EXP-OP",
                    "nominal": "100000",
                    "taxes": ["PPN11-IN"],
                    "keterangan": "Bahan Baku PKP",
                }
            ],
        },
    )
    assert r_pi.status_code in (200, 201), r_pi.text
    pi_kode = r_pi.json()["kode"]

    # 2. Sales Invoice (DPP 400.000 Rp -> PPN Keluaran 44.000 Rp = 4.400.000 sen)
    r_si = client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-10-10",
            "customer_kode": "CUST-SYN",
            "lines": [
                {
                    "coa_kode": "SYN-REV-SALES",
                    "nominal": "400000",
                    "taxes": ["PPN11-OUT"],
                    "keterangan": "Penjualan Barang PKP",
                }
            ],
        },
    )
    assert r_si.status_code in (200, 201), r_si.text
    si_kode = r_si.json()["kode"]

    # 3. Customer DP PPN (DPP 100.000 Rp, Nominal Total 111.000 Rp -> PPN Keluaran DP 11.000 Rp)
    #    lalu Apply DP 55.500 Rp ke Sales Invoice (offset sales_dp_apply PPN -5.500 Rp)
    r_dp = client.post(
        "/api/sales/down-payments",
        headers=h,
        json={
            "customer_kode": "CUST-SYN",
            "tanggal": "2026-10-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BNK-A",
            "nominal_total": "111000",
            "dpp": "100000",
            "keterangan": "DP PKP Oktober",
        },
    )
    assert r_dp.status_code in (200, 201), r_dp.text
    dp_kode = r_dp.json()["kode"]

    r_app = client.post(
        f"/api/sales/down-payments/{dp_kode}/apply",
        headers=h,
        json={
            "dp_kode": dp_kode,
            "invoice_kode": si_kode,
            "nominal_alokasi": "55500",
            "tanggal": "2026-10-15",
        },
    )
    assert r_app.status_code == 200, r_app.text

    # Expected PPN Keluaran neto: 44.000 + 11.000 - 5.500 = 49.500 Rp (4.950.000 sen)
    # Expected PPN Masukan neto: 11.000 Rp (1.100.000 sen)
    # Expected Kurang Bayar: 38.500 Rp (3.850.000 sen)
    r_prev = client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PPN", headers=h)
    assert r_prev.status_code == 200, r_prev.text
    prev = r_prev.json()
    assert prev["can_settle"] is True
    assert prev["status_ppn"] == "KURANG_BAYAR"
    assert prev["metrics"]["ppn_keluaran_sen"] == 4_950_000
    assert prev["metrics"]["ppn_masukan_sen"] == 1_100_000
    assert prev["metrics"]["kurang_bayar_sen"] == 3_850_000

    # Verifikasi link_02 pada TLE PI dan SI sudah terisi JSON resmi (T-14 K-17)
    with db() as c:
        pi_tle = c.execute(
            "SELECT link_02 FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'purchase'",
            (pi_kode,),
        ).fetchone()
        assert pi_tle and json.loads(pi_tle["link_02"])["tax_rate_kode"] == "PPN11-IN"
        si_tle = c.execute(
            "SELECT link_02 FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'sales'",
            (si_kode,),
        ).fetchone()
        assert si_tle and json.loads(si_tle["link_02"])["tax_rate_kode"] == "PPN11-OUT"

    # 4. Create DRAFT Setoran PPN (Zero GL impact & 6 Payroll cols = 0)
    r_create = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={
            "tanggal": "2026-11-10",
            "periode": "2026-10",
            "category": "PPN",
            "keterangan": "Draft Setoran PPN Masa Okt 2026",
            "is_direct_post": False,
        },
    )
    assert r_create.status_code == 200, r_create.text
    settle_kode = r_create.json()["kode"]

    with db() as c:
        hdr = c.execute("SELECT * FROM tax_settlement_header WHERE kode = ?", (settle_kode,)).fetchone()
        assert hdr["anchor_1"] == "COMMERCIAL"
        assert hdr["anchor_2"] == "PPN"
        assert hdr["status"] == "Draft"
        assert json.loads(hdr["link_02"])["grand_total_sen"] == 3_850_000
        assert not hdr["journal_ref_posting_kode"]
        tlines = c.execute("SELECT * FROM tax_settlement_lines WHERE header_kode = ?", (settle_kode,)).fetchall()
        assert len(tlines) >= 4
        for tl in tlines:
            assert tl["nominal_bruto_sen"] == 0
            assert tl["pot_bpjs_kes_sen"] == 0
            assert tl["pot_bpjs_tk_sen"] == 0
            assert tl["pot_pph21_sen"] == 0
            assert tl["beban_bpjs_kes_er_sen"] == 0
            assert tl["beban_bpjs_tk_er_sen"] == 0

    # Anti-double-settlement selagi DRAFT aktif
    r_dup = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PPN"},
    )
    assert r_dup.status_code == 409

    # 5. Post Setoran PPN -> Zero-Sum GL + Bank Statement + TLE settled
    r_post = client.post(
        f"/api/tax/commercial-settlements/{settle_kode}/post",
        headers=h,
        json={"bank_account_kode": "BNK-A", "tanggal": "2026-11-10", "ntpn_billing": "NTPN-PPN-001"},
    )
    assert r_post.status_code == 200, r_post.text
    jnl_kode = r_post.json()["journal_ref_posting_kode"]

    with db() as c:
        dr, cr = _gl_totals_for_journal(c, jnl_kode)
        assert dr == cr == 4_950_000
        jlines = {
            r["coa_kode"]: (r["debit"], r["kredit"])
            for r in c.execute("SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode = ?", (jnl_kode,)).fetchall()
        }
        assert jlines["SYN-PPN-OUT"] == (4_950_000, 0)
        assert jlines["SYN-PPN-IN"] == (0, 1_100_000)
        assert jlines["SYN-BANK-A"] == (0, 3_850_000)
        jh_post = c.execute("SELECT source_type, is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        assert jh_post["source_type"] == "commercial_tax_settlement" and jh_post["is_void"] == 0
        hdr_p = c.execute("SELECT status, link_01 FROM tax_settlement_header WHERE kode = ?", (settle_kode,)).fetchone()
        assert hdr_p["status"] == "Posted" and hdr_p["link_01"] == "NTPN-PPN-001"

    # Detail endpoint mengembalikan NTPN & rincian baris
    r_det = client.get(f"/api/tax/commercial-settlements/{settle_kode}", headers=h)
    assert r_det.status_code == 200
    assert r_det.json()["status"] == "Posted"
    assert r_det.json()["ntpn_billing"] == "NTPN-PPN-001"

    # 6. Void Setoran PPN -> GL reversal, dokumen status Void, preview muncul kembali
    r_void = client.post(
        f"/api/tax/commercial-settlements/{settle_kode}/void",
        headers=h,
        json={"reason": "Koreksi Faktur Pajak Keluaran"},
    )
    assert r_void.status_code == 200, r_void.text
    with db() as c:
        hdr_v = c.execute("SELECT status FROM tax_settlement_header WHERE kode = ?", (settle_kode,)).fetchone()
        assert hdr_v["status"] == "Void"
        jh_orig = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        assert jh_orig["is_void"] == 1
        rev_cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM journal_header WHERE source_type = 'reversal' AND source_kode = ?",
            (jnl_kode,),
        ).fetchone()["cnt"]
        assert rev_cnt == 1

    # Preview muncul kembali penuh setelah void
    r_prev_after = client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PPN", headers=h)
    assert r_prev_after.json()["metrics"]["kurang_bayar_sen"] == 3_850_000


def test_t14_02_ppn_lebih_bayar_and_non_pkp_guards(client):
    h = _auth_headers("boss_admin")

    # Lebih Bayar: PPN Masukan 22.000 Rp > PPN Keluaran 11.000 Rp
    client.post(
        "/api/purchase/invoices",
        headers=h,
        json={
            "no_invoice": "PI-T14-LB",
            "tanggal": "2026-10-06",
            "vendor_kode": "VND-SYN",
            "lines": [{"inv_item_kode": "ITM-JASA", "qty": 1, "coa_kode": "SYN-EXP-OP", "nominal": "200000", "taxes": ["PPN11-IN"]}],
        },
    )
    client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-10-07",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "100000", "taxes": ["PPN11-OUT"]}],
        },
    )

    r_prev = client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PPN", headers=h)
    assert r_prev.status_code == 200
    data = r_prev.json()
    assert data["status_ppn"] == "LEBIH_BAYAR"
    assert data["can_settle"] is False
    assert data["metrics"]["kurang_bayar_sen"] == 0

    r_create_lb = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PPN"},
    )
    assert r_create_lb.status_code == 400

    # Non-PKP guard (untuk periode tanpa transaksi PKP valid, misal 2026-09 setelah status_pkp = 0)
    with db() as c:
        c.execute("UPDATE settings SET value = '0' WHERE key = 'status_pkp'")
    r_prev_npkp = client.get("/api/tax/commercial-settlements/preview?periode=2026-09&category=PPN", headers=h)
    assert r_prev_npkp.status_code == 200
    assert r_prev_npkp.json()["is_pkp"] is False
    assert r_prev_npkp.json()["can_settle"] is False
    r_create_npkp = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-10-05", "periode": "2026-09", "category": "PPN"},
    )
    assert r_create_npkp.status_code == 400


def test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation(client):
    h = _auth_headers("boss_admin")

    # Purchase Invoice 1: PPh 23 Vendor 2% dari 100.000 = 2.000 Rp (200.000 sen)
    r_pi1 = client.post(
        "/api/purchase/invoices",
        headers=h,
        json={
            "no_invoice": "PI-PPH-23",
            "tanggal": "2026-10-08",
            "vendor_kode": "VND-SYN",
            "lines": [{"inv_item_kode": "ITM-JASA", "qty": 1, "coa_kode": "SYN-EXP-OP", "nominal": "100000", "taxes": ["PPH23-AP"]}],
        },
    )
    assert r_pi1.status_code in (200, 201), r_pi1.text

    # Purchase Invoice 2 (Instant Cash / AP): PPh 4(2) Vendor 10% dari 50.000 = 5.000 Rp (500.000 sen)
    r_pi2 = client.post(
        "/api/purchase/invoices",
        headers=h,
        json={
            "no_invoice": "PI-PPH-42",
            "tanggal": "2026-10-09",
            "vendor_kode": "VND-SYN",
            "lines": [{"inv_item_kode": "ITM-JASA", "qty": 1, "coa_kode": "SYN-EXP-OP", "nominal": "50000", "taxes": ["PPH42-AP"]}],
        },
    )
    assert r_pi2.status_code in (200, 201), r_pi2.text

    # AR Prepaid WHT (sales_payment_wht & customer_dp_wht) TIDAK BOLEH masuk PPH_AP!
    with db() as c:
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": "BP-AR-01",
                "modul_sumber": "sales_payment_wht",
                "partner_kode": "CUST-SYN",
                "dpp_sen": 10_000_000,
                "tarif_bps": 200,
                "tax_nominal_sen": 200_000,
                "tax_jenis_kode": "PPH",
                "branch_id": 20001,
                "link_01": "PAY-AR-01",
                "link_02": json.dumps({"pph_jenis": "PPH_23", "pph_coa_kode": "SYN-PPH23-PRE"}),
            },
        )
        c.execute(
            "INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, nominal_total, status, branch_id) "
            "VALUES ('PAY-AR-01', '2026-10-09', 'CUST-SYN', 'TRANSFER', 'BNK-A', 1000000, 'POSTED', 20001)"
        )

    r_prev = client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PPH_AP", headers=h)
    assert r_prev.status_code == 200, r_prev.text
    prev = r_prev.json()
    assert prev["can_settle"] is True
    assert prev["metrics"]["grand_total_sen"] == 700_000
    assert len(prev["lines"]) == 2
    by_coa = {x["coa_kode"]: x["total_sen"] for x in prev["by_coa"]}
    assert by_coa == {"SYN-PPH23-AP": 200_000, "SYN-PPH42-AP": 500_000}

    # Direct post PPH_AP
    r_create = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={
            "tanggal": "2026-11-10",
            "periode": "2026-10",
            "category": "PPH_AP",
            "is_direct_post": True,
            "bank_account_kode": "BNK-A",
            "ntpn_billing": "NTPN-PPHAP-01",
        },
    )
    assert r_create.status_code == 200, r_create.text
    jnl_kode = r_create.json()["journal_ref_posting_kode"]
    with db() as c:
        jlines = {
            r["coa_kode"]: (r["debit"], r["kredit"])
            for r in c.execute("SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode = ?", (jnl_kode,)).fetchall()
        }
        assert jlines["SYN-PPH23-AP"] == (200_000, 0)
        assert jlines["SYN-PPH42-AP"] == (500_000, 0)
        assert jlines["SYN-BANK-A"] == (0, 700_000)


def test_t14_04_pb1_and_empty_coa_rejection(client):
    h = _auth_headers("boss_admin")

    # Direct cash sale dengan PB1 10% dari Rp 100.000 = Rp 10.000 (1.000.000 sen)
    r_pos = client.post(
        "/api/sales/direct-cash",
        headers=h,
        json={
            "tanggal": "2026-10-14",
            "payment_method_kode": "TUNAI",
            "lines": [
                {
                    "coa_kode": "SYN-REV-SALES",
                    "nominal": "100000",
                    "taxes": ["PB1-10"],
                    "keterangan": "Menu Restoran PB1",
                }
            ],
        },
    )
    assert r_pos.status_code in (200, 201), r_pos.text

    # Uji Zero Silent Fallback: kosongkan akun_pb1_terutang, default_coa_kode tax_jenis, coa_kode tax_rates & link_02
    with db() as c:
        c.execute("UPDATE settings SET value = '' WHERE key = 'akun_pb1_terutang'")
        c.execute("UPDATE tax_jenis SET default_coa_kode = NULL WHERE kode = 'PB1'")
        c.execute("UPDATE tax_rates SET coa_kode = NULL WHERE kode = 'PB1-10'")
        c.execute(
            "UPDATE tax_ledger_entries SET link_02 = '{\"tax_rate_kode\": \"PB1-10\"}' WHERE modul_sumber = 'sales'"
        )

    r_fail = client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PB1", headers=h)
    assert r_fail.status_code == 400

    # Pulihkan konfigurasi -> preview & direct post PB1 berhasil
    with db() as c:
        c.execute("UPDATE settings SET value = 'SYN-PB1-AP' WHERE key = 'akun_pb1_terutang'")
        c.execute("UPDATE tax_rates SET coa_kode = 'SYN-PB1-AP' WHERE kode = 'PB1-10'")

    r_prev = client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PB1", headers=h)
    assert r_prev.status_code == 200, r_prev.text
    assert r_prev.json()["metrics"]["grand_total_sen"] == 1_000_000

    r_post = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={
            "tanggal": "2026-11-10",
            "periode": "2026-10",
            "category": "PB1",
            "is_direct_post": True,
            "bank_account_kode": "BNK-A",
        },
    )
    assert r_post.status_code == 200, r_post.text


def test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73(client):
    h = _auth_headers("boss_admin")

    with db() as c:
        c.execute("UPDATE settings SET value = 'UMKM_FINAL' WHERE key = 'tax_regime'")
        c.execute("UPDATE settings SET value = '0' WHERE key = 'status_pkp'")

    # Omzet Sales Invoice Rp 100.000.000 -> PPh Final UMKM 0,5% = Rp 500.000 (50.000.000 sen)
    r_si = client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-10-05",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "100000000", "taxes": []}],
        },
    )
    assert r_si.status_code in (200, 201), r_si.text
    si_kode = r_si.json()["kode"]

    # Pelanggan memotong sebagian PPh Final UMKM Rp 150.000 (15.000.000 sen) saat pelunasan
    r_pay = client.post(
        "/api/sales/payments-in",
        headers=h,
        json={
            "customer_kode": "CUST-SYN",
            "tanggal": "2026-10-18",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BNK-A",
            "nominal_total": "99850000",
            "lines": [
                {
                    "invoice_kode": si_kode,
                    "nominal_alokasi": "100000000",
                    "potongan_pph": "150000",
                    "pph_coa_kode": "SYN-EXP-UMKM",
                    "pph_jenis": "PPH_FINAL_UMKM",
                    "no_bukti_potong": "BP-UMKM-01",
                }
            ],
        },
    )
    assert r_pay.status_code in (200, 201), r_pay.text

    # Sisa harus setor sendiri = Rp 500.000 - Rp 150.000 = Rp 350.000 (35.000.000 sen)
    r_prev = client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=UMKM_FINAL", headers=h)
    assert r_prev.status_code == 200, r_prev.text
    m = r_prev.json()["metrics"]
    assert m["pph_final_terutang_sen"] == 50_000_000
    assert m["sudah_dipotong_pelanggan_sen"] == 15_000_000
    assert m["grand_total_sen"] == 35_000_000

    # Sebelum setor sendiri: rep_pajak (F-73) baru mencatat Rp 150.000 yang didebet ke SYN-EXP-UMKM saat payment_in
    r_rep_before = client.get("/api/reports/rekap-pajak?year=2026&month=10", headers=h)
    assert r_rep_before.status_code == 200, r_rep_before.text
    assert float(r_rep_before.json()["pph_final_umkm_dibayar"]) == 150000.0

    # Direct post setor sendiri UMKM_FINAL Rp 350.000 pada 2026-10-31 (agar masuk periode GL 2026-10 di rep_pajak)
    r_post = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={
            "tanggal": "2026-10-31",
            "periode": "2026-10",
            "category": "UMKM_FINAL",
            "is_direct_post": True,
            "bank_account_kode": "BNK-A",
        },
    )
    assert r_post.status_code == 200, r_post.text
    settle_kode = r_post.json()["kode"]

    # Setelah setor: F-73 pada rep_pajak mencatat 150.000 + 350.000 = 500.000!
    r_rep_after = client.get("/api/reports/rekap-pajak?year=2026&month=10", headers=h)
    assert r_rep_after.status_code == 200
    assert float(r_rep_after.json()["pph_final_umkm_dibayar"]) == 500000.0

    # Setelah void setoran (jurnal reversal bertanggal hari ini 2026-11-xx): YTD s.d. bulan 11 turun kembali ke 150.000
    r_void = client.post(
        f"/api/tax/commercial-settlements/{settle_kode}/void",
        headers=h,
        json={"reason": "Batal uji UMKM"},
    )
    assert r_void.status_code == 200
    r_rep_void = client.get("/api/reports/rekap-pajak?year=2026&month=11", headers=h)
    assert float(r_rep_void.json()["pph_final_umkm_dibayar"]) == 150000.0


def test_t14_06_rev_pairing_same_month_and_cross_month(client):
    h = _auth_headers("boss_admin")

    # Buat faktur pembelian & penjualan pada 2026-10
    r_pi = client.post(
        "/api/purchase/invoices",
        headers=h,
        json={
            "no_invoice": "PI-REV-CROSS",
            "tanggal": "2026-10-20",
            "vendor_kode": "VND-SYN",
            "lines": [{"inv_item_kode": "ITM-JASA", "qty": 1, "coa_kode": "SYN-EXP-OP", "nominal": "100000", "taxes": ["PPN11-IN", "PPH23-AP"]}],
        },
    )
    assert r_pi.status_code in (200, 201), r_pi.text
    pi_kode = r_pi.json()["kode"]

    r_si = client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-10-20",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "200000", "taxes": ["PPN11-OUT"]}],
        },
    )
    assert r_si.status_code in (200, 201), r_si.text
    si_kode = r_si.json()["kode"]

    # Void keduanya -> reverse_tax_ledger_entries membentuk REV-... dengan original_tax_entry_id
    # Simulasikan juga tanggal jurnal reversal berada di bulan 2026-11 (cross-month)
    assert client.delete(f"/api/purchase/invoices/{pi_kode}", headers=h).status_code == 200
    assert client.delete(f"/api/sales/invoices/{si_kode}", headers=h).status_code == 200
    with db() as c:
        c.execute(
            "UPDATE journal_header SET tanggal = '2026-11-02' WHERE source_type = 'reversal'"
        )

    # Kedua bulan (2026-10 dan 2026-11) harus bernilai neto 0 tanpa baris yatim REV-...
    for per in ("2026-10", "2026-11"):
        p_ppn = client.get(f"/api/tax/commercial-settlements/preview?periode={per}&category=PPN", headers=h).json()
        assert p_ppn["metrics"]["ppn_keluaran_sen"] == 0
        assert p_ppn["metrics"]["ppn_masukan_sen"] == 0
        assert p_ppn["lines"] == []
        p_pph = client.get(f"/api/tax/commercial-settlements/preview?periode={per}&category=PPH_AP", headers=h).json()
        assert p_pph["metrics"]["grand_total_sen"] == 0
        assert p_pph["lines"] == []


def test_t14_07_upstream_void_guards_409_across_5_modules(client):
    h = _auth_headers("boss_admin")

    # 1. Purchase Invoice (PPH_AP), Sales Invoice (PPN), Direct Cash (PB1), Customer DP (PPN), Kwitansi Termin (PPN)
    pi_kode = client.post(
        "/api/purchase/invoices",
        headers=h,
        json={
            "no_invoice": "PI-GRD-01",
            "tanggal": "2026-10-05",
            "vendor_kode": "VND-SYN",
            "lines": [{"inv_item_kode": "ITM-JASA", "qty": 1, "coa_kode": "SYN-EXP-OP", "nominal": "100000", "taxes": ["PPH23-AP"]}],
        },
    ).json()["kode"]

    si_kode = client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-10-05",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "200000", "taxes": ["PPN11-OUT"]}],
        },
    ).json()["kode"]

    pos_kode = client.post(
        "/api/sales/direct-cash",
        headers=h,
        json={
            "tanggal": "2026-10-06",
            "payment_method_kode": "TUNAI",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "100000", "taxes": ["PB1-10"]}],
        },
    ).json()["kode"]

    dp_kode = client.post(
        "/api/sales/down-payments",
        headers=h,
        json={
            "customer_kode": "CUST-SYN",
            "tanggal": "2026-10-07",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BNK-A",
            "nominal_total": "111000",
            "dpp": "100000",
        },
    ).json()["kode"]

    kwt_draft = client.post(
        "/api/sales/contractor-billings",
        headers=h,
        json={
            "tanggal": "2026-10-08",
            "project_kode": "PRJ-SYN",
            "customer_kode": "CUST-SYN",
            "progres_persen": 20.0,
            "dp_deduction_mode": "NONE",
            "retention_enabled": False,
            "ppn_enabled": True,
            "ppn_tarif_bp": 1100,
        },
    ).json()["kode"]
    kwt_kode = client.post(f"/api/sales/contractor-billings/{kwt_draft}/post", headers=h).json()["kode"]

    # Setor PPN, PPH_AP, PB1 masa 2026-10 (PPN dibuat Draft dulu juga cukup untuk mengunci void hulu)
    s_ppn = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PPN", "is_direct_post": True, "bank_account_kode": "BNK-A"},
    )
    assert s_ppn.status_code == 200, s_ppn.text
    s_pph = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PPH_AP", "is_direct_post": True, "bank_account_kode": "BNK-A"},
    )
    assert s_pph.status_code == 200, s_pph.text
    s_pb1 = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PB1", "is_direct_post": True, "bank_account_kode": "BNK-A"},
    )
    assert s_pb1.status_code == 200, s_pb1.text

    # Semua void hulu WAJIB ditolak 409
    assert client.delete(f"/api/purchase/invoices/{pi_kode}", headers=h).status_code == 409
    assert client.delete(f"/api/sales/invoices/{si_kode}", headers=h).status_code == 409
    assert client.post(f"/api/sales/direct-cash/{pos_kode}/void?reason=Test", headers=h).status_code == 409
    assert client.delete(f"/api/sales/down-payments/{dp_kode}", headers=h).status_code == 409
    assert client.post(
        f"/api/sales/contractor-billings/{kwt_kode}/void",
        headers=h,
        json={"alasan": "Test lock guard"},
    ).status_code == 409

    # Khusus payment_in: uji lock guard saat rezim UMKM_FINAL sudah disetor
    si_umkm = client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-11-05",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "10000000", "taxes": []}],
        },
    ).json()["kode"]
    pay_umkm = client.post(
        "/api/sales/payments-in",
        headers=h,
        json={
            "customer_kode": "CUST-SYN",
            "tanggal": "2026-11-06",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BNK-A",
            "nominal_total": "9950000",
            "lines": [
                {
                    "invoice_kode": si_umkm,
                    "nominal_alokasi": "10000000",
                    "potongan_pph": "50000",
                    "pph_coa_kode": "SYN-EXP-UMKM",
                    "pph_jenis": "PPH_FINAL_UMKM",
                }
            ],
        },
    ).json()["kode"]
    with db() as c:
        c.execute("UPDATE settings SET value = 'UMKM_FINAL' WHERE key = 'tax_regime'")
        c.execute("UPDATE settings SET value = '0' WHERE key = 'status_pkp'")
    # Pastikan ada sisa omzet UMKM terutang selain yang dipotong pelanggan (tambah SI Rp 20 jt)
    client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-11-07",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "20000000", "taxes": []}],
        },
    )
    s_umkm = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-11-28", "periode": "2026-11", "category": "UMKM_FINAL", "is_direct_post": True, "bank_account_kode": "BNK-A"},
    )
    assert s_umkm.status_code == 200, s_umkm.text
    assert client.delete(f"/api/sales/payments-in/{pay_umkm}", headers=h).status_code == 409

    # Void setoran UMKM -> payment_in berhasil di-void
    assert client.post(
        f"/api/tax/commercial-settlements/{s_umkm.json()['kode']}/void",
        headers=h,
        json={"reason": "Buka kunci"},
    ).status_code == 200
    assert client.delete(f"/api/sales/payments-in/{pay_umkm}", headers=h).status_code == 200

    # Void semua setoran masa 2026-10 -> seluruh void hulu 2026-10 berhasil!
    for s_resp in (s_ppn, s_pph, s_pb1):
        assert client.post(
            f"/api/tax/commercial-settlements/{s_resp.json()['kode']}/void",
            headers=h,
            json={"reason": "Buka kunci hulu"},
        ).status_code == 200
    assert client.delete(f"/api/purchase/invoices/{pi_kode}", headers=h).status_code == 200
    assert client.delete(f"/api/sales/invoices/{si_kode}", headers=h).status_code == 200
    assert client.post(f"/api/sales/direct-cash/{pos_kode}/void?reason=Test", headers=h).status_code == 200
    assert client.delete(f"/api/sales/down-payments/{dp_kode}", headers=h).status_code == 200
    assert client.post(
        f"/api/sales/contractor-billings/{kwt_kode}/void",
        headers=h,
        json={"alasan": "Test unlock void"},
    ).status_code == 200


def test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac(client):
    h_admin = _auth_headers("boss_admin")
    h_rep_ro = _auth_headers("reports_ro")
    h_payroll = _auth_headers("tax_payroll_op")
    h_kasir = _auth_headers("kasir_ro")
    h_mandor = _auth_headers("mandor_field")

    # Seed 1 dokumen Payroll Settlement dan 1 transaksi PB1 Komersial pada periode 2026-10
    with db() as c:
        c.execute(
            """INSERT INTO tax_settlement_header
               (kode, tanggal, periode, status, anchor_1, anchor_2, branch_id, created_by)
               VALUES ('TS-PAY-01', '2026-11-05', '2026-10', 'Draft', 'PAYROLL', 'ALL', 20001, 'boss_admin')"""
        )

    client.post(
        "/api/sales/direct-cash",
        headers=h_admin,
        json={
            "tanggal": "2026-10-12",
            "payment_method_kode": "TUNAI",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "100000", "taxes": ["PB1-10"]}],
        },
    )
    comm_kode = client.post(
        "/api/tax/commercial-settlements",
        headers=h_admin,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PB1"},
    ).json()["kode"]

    # 1. Isolasi 2-arah mutlak Payroll vs Komersial
    pay_list = [r["kode"] for r in client.get("/api/tax/settlements", headers=h_admin).json()]
    assert "TS-PAY-01" in pay_list
    assert comm_kode not in pay_list

    comm_list = [r["kode"] for r in client.get("/api/tax/commercial-settlements", headers=h_admin).json()]
    assert comm_kode in comm_list
    assert "TS-PAY-01" not in comm_list

    assert client.get(f"/api/tax/settlements/{comm_kode}", headers=h_admin).status_code == 404
    assert client.get("/api/tax/commercial-settlements/TS-PAY-01", headers=h_admin).status_code == 404
    assert client.post("/api/tax/commercial-settlements/TS-PAY-01/post", headers=h_admin, json={"bank_account_kode": "BNK-A"}).status_code == 404
    assert client.post("/api/tax/commercial-settlements/TS-PAY-01/void", headers=h_admin, json={"reason": "Cross"}).status_code == 404
    assert client.post(f"/api/tax/settlements/{comm_kode}/void", headers=h_admin, json={"reason": "Cross"}).status_code == 404

    # 2. Isolasi branch_id: ubah current_branch_id ke 20002 -> akses dokumen HQX 404
    with db() as c:
        c.execute("UPDATE settings SET value = '20002' WHERE key = 'current_branch_id'")
    assert client.get("/api/tax/commercial-settlements", headers=h_admin).json() == []
    assert client.get(f"/api/tax/commercial-settlements/{comm_kode}", headers=h_admin).status_code == 404
    assert client.post(
        f"/api/tax/commercial-settlements/{comm_kode}/post",
        headers=h_admin,
        json={"bank_account_kode": "BNK-B", "tanggal": "2026-11-10"},
    ).status_code == 404
    with db() as c:
        c.execute("UPDATE settings SET value = '20001' WHERE key = 'current_branch_id'")

    # 3. Period lock check saat post pada bulan LOCKED
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO period_lock(periode, branch_id, status) VALUES ('2026-11', 20001, 'LOCKED')"
        )
    r_locked = client.post(
        f"/api/tax/commercial-settlements/{comm_kode}/post",
        headers=h_admin,
        json={"bank_account_kode": "BNK-A", "tanggal": "2026-11-10"},
    )
    assert r_locked.status_code in (400, 403, 409)
    with db() as c:
        c.execute(
            "DELETE FROM period_lock WHERE periode = '2026-11' AND branch_id = 20001"
        )

    # 4. RBAC Matrix:
    # - reports_ro (view only) -> GET 200, POST 403
    assert client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PB1", headers=h_rep_ro).status_code == 200
    assert client.get("/api/tax/commercial-settlements", headers=h_rep_ro).status_code == 200
    assert client.post(
        f"/api/tax/commercial-settlements/{comm_kode}/post",
        headers=h_rep_ro,
        json={"bank_account_kode": "BNK-A"},
    ).status_code == 403

    # - tax_payroll_op -> 403 pada commercial settlements
    assert client.get("/api/tax/commercial-settlements", headers=h_payroll).status_code == 403
    assert client.get("/api/tax/commercial-settlements/preview?periode=2026-10&category=PB1", headers=h_payroll).status_code == 403
    assert client.post(
        "/api/tax/commercial-settlements",
        headers=h_payroll,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PB1"},
    ).status_code == 403

    # - kasir_ro (TPL:Kasir hanya punya reports.can_view=1, tidak punya admin/reports write) -> GET 200, POST 403
    assert client.get("/api/tax/commercial-settlements", headers=h_kasir).status_code == 200
    assert client.post(
        "/api/tax/commercial-settlements",
        headers=h_kasir,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PB1"},
    ).status_code == 403

    # - sales_only (tanpa admin dan tanpa reports) -> 403 total pada GET & POST
    with db() as c:
        c.execute(
            """INSERT OR IGNORE INTO users
               (username, nama, password_hash, role, is_active, branch_id, created_by)
               VALUES ('TPL:SalesOnly', 'SalesOnly', '', 'template', 0, 20001, 'system')"""
        )
        t_id = c.execute("SELECT id FROM users WHERE username = 'TPL:SalesOnly'").fetchone()["id"]
        c.execute(
            """INSERT OR IGNORE INTO user_permissions
               (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
               VALUES (?, 'sales', 20001, 1, 1, 1, 0, 1, 0, 'system')""",
            (t_id,),
        )
        c.execute(
            """INSERT OR IGNORE INTO users
               (username, nama, password_hash, role, is_active, branch_id, created_by)
               VALUES ('sales_only', 'Sales Only', ?, 'SalesOnly', 1, 20001, 'system')""",
            (hash_password("Secret#123"),),
        )
    h_sales_only = _auth_headers("sales_only")
    assert client.get("/api/tax/commercial-settlements", headers=h_sales_only).status_code == 403
    assert client.post(
        "/api/tax/commercial-settlements",
        headers=h_sales_only,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PB1"},
    ).status_code == 403

    # - mandor_field (meski diberi izin admin) -> tetap 403 karena block_field_mandor=True
    with db() as c:
        uid = c.execute("SELECT id FROM users WHERE username = 'mandor_field'").fetchone()["id"]
        c.execute(
            """INSERT OR IGNORE INTO user_permissions
               (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
               VALUES (?, 'admin', 20001, 1, 1, 1, 1, 1, 1, 'system')""",
            (uid,),
        )
    assert client.get("/api/tax/commercial-settlements", headers=h_mandor).status_code == 403
    assert client.post(
        "/api/tax/commercial-settlements",
        headers=h_mandor,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PB1"},
    ).status_code == 403


def test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm(client):
    h = _auth_headers("boss_admin")

    # 1. Buat PI (PPN Masukan Rp 11.000) & SI (PPN Keluaran Rp 33.000) di 2026-10
    client.post(
        "/api/purchase/invoices",
        headers=h,
        json={
            "no_invoice": "PI-ASSET-CHK",
            "tanggal": "2026-10-05",
            "vendor_kode": "VND-SYN",
            "lines": [{"inv_item_kode": "ITM-JASA", "qty": 1, "coa_kode": "SYN-EXP-OP", "nominal": "100000", "taxes": ["PPN11-IN"]}],
        },
    )
    client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-10-06",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "300000", "taxes": ["PPN11-OUT"]}],
        },
    )

    # Buat Draft PPN sah dahulu
    r_dft = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={"tanggal": "2026-11-10", "periode": "2026-10", "category": "PPN"},
    )
    assert r_dft.status_code == 200, r_dft.text
    ppn_kode = r_dft.json()["kode"]

    # Ganti akun_ppn_masukan ke akun Liabilitas -> post_commercial_settlement_payment wajib ditolak 400 oleh assert_asset_coa
    with db() as c:
        c.execute("UPDATE settings SET value = 'SYN-PPN-OUT' WHERE key = 'akun_ppn_masukan'")
    r_bad_pm = client.post(
        f"/api/tax/commercial-settlements/{ppn_kode}/post",
        headers=h,
        json={"bank_account_kode": "BNK-A", "tanggal": "2026-11-10"},
    )
    assert r_bad_pm.status_code == 400
    assert "Aset" in r_bad_pm.text

    # Pulihkan akun_ppn_masukan & void draft PPN agar bersih
    with db() as c:
        c.execute("UPDATE settings SET value = 'SYN-PPN-IN' WHERE key = 'akun_ppn_masukan'")
    assert client.post(
        f"/api/tax/commercial-settlements/{ppn_kode}/void",
        headers=h,
        json={"reason": "Reset uji assert_asset_coa"},
    ).status_code == 200

    # 2. Uji void klaim RETENSI tanpa PPN di rezim UMKM_FINAL:
    #    Siapkan Termin dengan retensi 5% pada 2026-10, lalu klaim retensi TANPA PPN di 2026-11 (omzet UMKM dari sales_invoice di 2026-11)
    with db() as c:
        c.execute("UPDATE settings SET value = 'UMKM_FINAL' WHERE key = 'tax_regime'")
        c.execute("UPDATE settings SET value = '0' WHERE key = 'status_pkp'")

    kwt_dft = client.post(
        "/api/sales/contractor-billings",
        headers=h,
        json={
            "tanggal": "2026-10-10",
            "project_kode": "PRJ-SYN",
            "customer_kode": "CUST-SYN",
            "progres_persen": 30.0,
            "dp_deduction_mode": "NONE",
            "retention_enabled": True,
            "retention_persen": 5.0,
            "ppn_enabled": False,
        },
    ).json()["kode"]
    r_kwt_post = client.post(f"/api/sales/contractor-billings/{kwt_dft}/post", headers=h)
    assert r_kwt_post.status_code == 200, r_kwt_post.text
    kwt_kode = r_kwt_post.json()["kode"]

    r_ret = client.post(
        f"/api/sales/contractor-billings/{kwt_kode}/retention-claim",
        headers=h,
        json={
            "tanggal": "2026-11-05",
            "sumber_invoice_kode": kwt_kode,
            "nominal_retensi_sen": 15000000,
            "ppn_enabled": False,
            "keterangan": "Cair retensi tanpa PPN",
        },
    )
    assert r_ret.status_code == 200, r_ret.text
    ret_kode = r_ret.json()["retention_kode"]

    # Tambah omzet penjualan komersial di 2026-11 dan setor UMKM_FINAL masa 2026-11
    client.post(
        "/api/sales/invoices",
        headers=h,
        json={
            "no_invoice": "",
            "tanggal": "2026-11-06",
            "customer_kode": "CUST-SYN",
            "lines": [{"coa_kode": "SYN-REV-SALES", "nominal": "10000000", "taxes": []}],
        },
    )
    r_umkm = client.post(
        "/api/tax/commercial-settlements",
        headers=h,
        json={
            "tanggal": "2026-11-20",
            "periode": "2026-11",
            "category": "UMKM_FINAL",
            "is_direct_post": True,
            "bank_account_kode": "BNK-A",
        },
    )
    assert r_umkm.status_code == 200, r_umkm.text

    # Void klaim RETENSI tanpa PPN HARUS BERHASIL (200) meski UMKM_FINAL 2026-11 sudah Posted
    r_void_ret = client.post(
        f"/api/sales/contractor-billings/{ret_kode}/void",
        headers=h,
        json={"alasan": "Reklasifikasi retensi batal"},
    )
    assert r_void_ret.status_code == 200, r_void_ret.text

