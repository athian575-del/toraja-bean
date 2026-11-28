import io
import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from openpyxl import load_workbook

import core.database as core_database
import routes.misc_api as misc_api
from core.auth import get_current_user, is_csrf_violation, require_module
from core.auth_login import create_token, hash_password
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.permissions import ensure_default_templates
from core.tax_policy import classify_commercial_tax_nature
from gl_engine.reports import commercial_tax_summary
from migrations.runner import _create_database, _seed_data
from routes import AUTH_ROUTER, GL_ROUTERS
from routes.project_cash_absorption_api import _calc_projects_unpaid_ap
from routes.report_pdf_api import _purchase_invoice_voucher_context, _sales_invoice_context

SECRET_KEY = "test-secret-t10-hmac-key-0123456789abcdef"


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20001, "HQX", "Kantor Pusat Sintetik T10", 1),
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', ?)", (SECRET_KEY,))
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('inv_enabled', '1')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('status_pkp', '1')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('pkp_effective_date', '2020-01-01')")
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'SYN' WHERE is_active = 1")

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

    coas = [
        ("SYN-CASH", "Kas Toko", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("SYN-BANK", "Bank Operasional", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-AR", "Piutang Usaha", cat_ids["AST"], "ROLE_RECEIVABLE_TRADE"),
        ("SYN-PPN-IN", "PPN Masukan", cat_ids["AST"], "ROLE_TAX_PREPAID"),
        ("SYN-PPH23-PRE", "PPh 23 Dibayar Dimuka", cat_ids["AST"], "ROLE_TAX_PREPAID"),
        ("SYN-INV", "Persediaan Barang Dagang", cat_ids["AST"], None),
        ("SYN-AP", "Hutang Dagang", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("SYN-PPN-OUT", "Hutang PPN Keluaran", cat_ids["LIA"], "ROLE_TAX_PAYABLE"),
        ("SYN-HUT-PPH23", "Hutang PPh 23", cat_ids["LIA"], "ROLE_TAX_PAYABLE"),
        ("SYN-PB1-OUT", "Hutang Pajak Daerah PB1", cat_ids["LIA"], "ROLE_TAX_PAYABLE"),
        ("SYN-SALES", "Pendapatan Penjualan", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("SYN-HPP", "Harga Pokok Penjualan", cat_ids["EXP"], "ROLE_COGS"),
        ("SYN-EXP-JASA", "Beban Jasa & Operasional", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
        ("SYN-EXP-UMKM", "Beban PPh Final UMKM", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
        ("SYN-EXP-KONST", "Beban PPh Final Konstruksi", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
    ]
    for kode, nama, cat_id, anchor_1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 20001)",
            (kode, nama, cat_id, anchor_1),
        )

    settings_map = {
        "akun_kas": "SYN-CASH",
        "akun_piutang": "SYN-AR",
        "akun_hutang": "SYN-AP",
        "akun_ppn_masukan": "SYN-PPN-IN",
        "akun_ppn_keluaran": "SYN-PPN-OUT",
        "akun_pph23": "SYN-HUT-PPH23",
        "akun_pph_dibayar_dimuka": "SYN-PPH23-PRE",
        "akun_beban_pph_final_umkm": "SYN-EXP-UMKM",
        "akun_beban_pph_final_konstruksi": "SYN-EXP-KONST",
    }
    for k, v in settings_map.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    # Master gudang, kategori, item FISIK & JASA (sesuai DDL fisik migrations/runner.py)
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(id, kode, nama, jenis_lokasi, is_active, branch_id) "
        "VALUES (1, 'LOC-SYN', 'Gudang Utama', 'GUDANG_UTAMA', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-FISIK', 'Bahan Baku', 'SYN-INV', 'SYN-HPP', 'SYN-SALES', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-JASA', 'Jasa & Konsumsi', 'SYN-INV', 'SYN-EXP-JASA', 'SYN-SALES', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, category_kode, jenis, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-FISIK', 'Biji Kopi Sintetik', 'CAT-FISIK', 'FISIK', 'Kg', 0, 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, category_kode, jenis, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-JASA', 'Jasa Pengolahan / Jamuan', 'CAT-JASA', 'JASA', 'Pkt', 0, 1, 20001)"
    )

    # Partner, Bank & Pajak
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, npwp, is_pkp, is_active, branch_id) "
        "VALUES ('VND-PKP', 'Vendor PKP Sintetik', '01.234.567.8-901.000', 1, 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, npwp, is_active, branch_id) "
        "VALUES ('CUST-SYN', 'Pelanggan Sintetik', '02.345.678.9-012.000', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-SYN', 'Bank Sintetik', '1234567890', 'PT Sintetik', 'SYN-BANK', 1, 20001)"
    )

    # Pastikan master tarif komersial PPN, PB1-10 (coa NULL), dan PPH23-JASA tersedia
    adapter.execute(
        "INSERT OR IGNORE INTO tax_jenis(kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PB1', 'PB1', 0, 1, NULL)"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPN', 'PPN 11%', 'PPN', 1100, NULL, '2022-04-01', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PB1-10', 'PB1 Restoran 10%', 'PB1', 1000, NULL, '2024-01-01', 1, 0)"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPH23-JASA', 'PPh 23 Jasa 2%', 'PPH', 200, 'SYN-HUT-PPH23', '2024-01-01', 1, 20001)"
    )

    pw = hash_password("Password123!")
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('boss_admin', 'Boss Admin', ?, 'admin', 1, 20001, 'system')""",
        (pw,),
    )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="coffee.co GL (T-10 Test)")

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
    base = tmp_path_factory.mktemp("t10_tax_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_t10.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _auth_headers(username: str = "boss_admin") -> dict[str, str]:
    with db() as c:
        token = create_token(
            username,
            SECRET_KEY,
            device_id="pytest-t10",
            user_agent="pytest",
            c=c,
        )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


# ── SUITE F-10: purchase_invoices.total_before_tax = NET & Anti-Double-Discount ──


def test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity(client):
    hdrs = _auth_headers()
    ap_res = client.post(
        "/api/purchase/invoices",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "INV-AP-DISC-01",
            "tanggal": "2026-10-10",
            "keterangan": "Beli jasa dengan diskon",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "nominal": "600000.00",
                    "nominal_diskon": "50000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "keterangan": "Baris 1",
                    "qty": 1,
                    "satuan": "Pkt",
                },
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "nominal": "400000.00",
                    "nominal_diskon": "50000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "keterangan": "Baris 2",
                    "qty": 1,
                    "satuan": "Pkt",
                },
            ],
        },
    )
    assert ap_res.status_code == 200, ap_res.text
    ap_kode = ap_res.json()["kode"]

    ar_res = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "INV-AR-DISC-01",
            "tanggal": "2026-10-10",
            "keterangan": "Jual jasa dengan diskon",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "600000.00",
                    "nominal_diskon": "50000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "keterangan": "Baris 1",
                    "qty": 1,
                    "satuan": "Pkt",
                },
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "400000.00",
                    "nominal_diskon": "50000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "keterangan": "Baris 2",
                    "qty": 1,
                    "satuan": "Pkt",
                },
            ],
        },
    )
    assert ar_res.status_code == 200, ar_res.text
    ar_kode = ar_res.json()["kode"]

    with db() as c:
        pi_row = c.execute(
            "SELECT total_before_tax, total_tax, total, journal_kode FROM purchase_invoices WHERE kode=?",
            (ap_kode,),
        ).fetchone()
        si_row = c.execute(
            "SELECT total_before_tax, total_tax, total FROM sales_invoices WHERE kode=?",
            (ar_kode,),
        ).fetchone()
        # DPP Net = 900.000 (90_000_000 sen), PPN 11% = 99.000, PPh 2% = 18.000 -> Total = 981.000
        assert pi_row["total_before_tax"] == 90_000_000
        assert pi_row["total"] == 98_100_000
        assert pi_row["total_before_tax"] == si_row["total_before_tax"]
        assert pi_row["total"] == si_row["total"]

        jnl = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr, "
            "COALESCE(SUM(CASE WHEN coa_kode='SYN-AP' THEN kredit ELSE 0 END), 0) AS ap_cr "
            "FROM journal_lines WHERE header_kode=?",
            (pi_row["journal_kode"],),
        ).fetchone()
        assert jnl["dr"] == jnl["cr"]
        assert jnl["ap_cr"] == 98_100_000


def test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance(client):
    hdrs = _auth_headers()
    with db() as c:
        c.execute(
            """INSERT INTO bank_statements
               (index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id)
               VALUES ('STMT-T10-CASH', 1, '2026-10-11', 'Bayar instant cash', 98100000, 'DB', 100000000, 'STAGING', '2026-10', 20001)"""
        )

    res = client.post(
        "/api/purchase/instant-cash",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "",
            "tanggal": "2026-10-11",
            "tanggal_bayar": "2026-10-11",
            "payment_method_kode": "TRANSFER",
            "ref_bank_index": "STMT-T10-CASH",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "nominal": "1000000.00",
                    "nominal_diskon": "100000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "keterangan": "Jasa diskon instant",
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert res.status_code == 200, res.text
    inv_kode = res.json()["inv_kode"]

    with db() as c:
        pi_row = c.execute(
            "SELECT total_before_tax, total, status, journal_kode FROM purchase_invoices WHERE kode=?",
            (inv_kode,),
        ).fetchone()
        assert pi_row["total_before_tax"] == 90_000_000
        assert pi_row["total"] == 98_100_000
        assert pi_row["status"] == "LUNAS"
        jnl = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode=?",
            (pi_row["journal_kode"],),
        ).fetchone()
        assert jnl["dr"] == jnl["cr"]
        stmt = c.execute("SELECT status, ref_kode FROM bank_statements WHERE index_id='STMT-T10-CASH'").fetchone()
        assert stmt["status"] == "POSTED"


def test_t_f10_03_f61_detail_register_and_pdf_discount_totals(client):
    hdrs = _auth_headers()
    ap_res = client.post(
        "/api/purchase/invoices",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "",
            "tanggal": "2026-10-12",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "nominal": "1000000.00",
                    "nominal_diskon": "100000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ap_res.status_code == 200, ap_res.text
    ap_kode = ap_res.json()["kode"]

    ar_res = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": "2026-10-12",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "1000000.00",
                    "nominal_diskon": "100000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ar_res.status_code == 200, ar_res.text
    ar_kode = ar_res.json()["kode"]

    det = client.get(f"/api/purchase/invoices/{ap_kode}", headers=hdrs)
    assert det.status_code == 200, det.text
    d = det.json()
    assert Decimal(str(d["total_bruto"])) == Decimal("1000000")
    assert Decimal(str(d["total_diskon"])) == Decimal("100000")
    assert Decimal(str(d["dpp_net"])) == Decimal("900000")
    assert Decimal(str(d["total_before_tax"])) == Decimal("900000")
    assert Decimal(str(d["ppn"])) == Decimal("99000")
    assert Decimal(str(d["pb1"])) == Decimal("0")
    assert Decimal(str(d["pph"])) == Decimal("18000")
    assert Decimal(str(d["total"])) == Decimal("981000")

    reg = client.get(
        "/api/purchase/reports/invoice-register",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31"},
        headers=hdrs,
    )
    assert reg.status_code == 200, reg.text
    rj = reg.json()
    assert Decimal(str(rj["dpp"])) == Decimal("900000")
    assert Decimal(str(rj["pb1"])) == Decimal("0")
    assert Decimal(str(rj["total"])) == Decimal("981000")

    # Verifikasi F-61: PDF voucher AP & faktur AR menyertakan Total Bruto & Diskon sebelum DPP tanpa HTTP 409
    with db() as c:
        ap_ctx = _purchase_invoice_voucher_context(c, ap_kode, generated_by="tester")
        ar_ctx = _sales_invoice_context(c, ar_kode, generated_by="tester")
        assert [(t["label"], t["value"]) for t in ap_ctx["totals"]] == [
            ("Total Bruto", 100_000_000),
            ("Diskon", -10_000_000),
            ("DPP", 90_000_000),
            ("PPN", 9_900_000),
            ("Potongan PPh", -1_800_000),
            ("Total Tagihan", 98_100_000),
        ]
        assert [(t["label"], t["value"]) for t in ar_ctx["totals"]] == [
            ("Total Bruto", 100_000_000),
            ("Diskon", -10_000_000),
            ("DPP", 90_000_000),
            ("PPN", 9_900_000),
            ("Potongan PPh", -1_800_000),
            ("Total Tagihan", 98_100_000),
        ]


# ── SUITE F-12: Klasifikasi 3-Arah (PPN / PB1 / PPH) & PB1 Data-Blind ──


def test_t_f12_01_pb1_coa_policy_and_tax_master_validation(client):
    hdrs = _auth_headers()
    rates_res = client.get("/api/tax/rates", headers=hdrs)
    assert rates_res.status_code == 200, rates_res.text
    pb1_rate = next(r for r in rates_res.json() if r["kode"] == "PB1-10")
    assert pb1_rate["coa_policy"] == "SALES_LIABILITY_REQUIRED_FOR_AR"
    assert pb1_rate["is_ready_purchase"] is True
    assert pb1_rate["is_ready_sales"] is False
    assert pb1_rate["validation_issues"]

    # AP siap memakai PB1 meskipun tanpa COA; Sales belum siap sebelum COA Liabilitas diisi
    assert pb1_rate["kode"] in [r["kode"] for r in client.get("/api/purchase/tax-rates", headers=hdrs).json()]
    assert pb1_rate["kode"] not in [r["kode"] for r in client.get("/api/sales/tax-rates", headers=hdrs).json()]

    # Menolak COA non-Liabilitas (aset/beban) untuk PB1 baik pada rate maupun default_coa_kode tax_jenis
    bad_rate = client.put(
        f"/api/tax/rates/{pb1_rate['id']}",
        headers=hdrs,
        json={
            "kode": "PB1-10",
            "nama": "PB1 Restoran 10%",
            "jenis": "PB1",
            "tarif_bp": 1000,
            "coa_kode": "SYN-EXP-JASA",
            "berlaku_mulai": "2024-01-01",
        },
    )
    assert bad_rate.status_code == 400

    bad_jenis = client.put(
        "/api/tax/jenis/PB1",
        headers=hdrs,
        json={"kode": "PB1", "label": "PB1", "requires_pkp": False, "default_coa_kode": "SYN-PPN-IN"},
    )
    assert bad_jenis.status_code == 400

    # Set default_coa_kode valid (Liabilitas BS/K non-kontra) pada jenis PB1 -> PB1-10 otomatis siap di sales
    ok_jenis = client.put(
        "/api/tax/jenis/PB1",
        headers=hdrs,
        json={"kode": "PB1", "label": "PB1", "requires_pkp": False, "default_coa_kode": "SYN-PB1-OUT"},
    )
    assert ok_jenis.status_code == 200, ok_jenis.text
    sales_rates = client.get("/api/sales/tax-rates", headers=hdrs).json()
    pb1_sales = next(r for r in sales_rates if r["kode"] == "PB1-10")
    assert pb1_sales["is_ready_sales"] is True


def test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing(client):
    hdrs = _auth_headers()
    ar_fail = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": "2026-10-12",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ar_fail.status_code == 400
    assert "PB1" in ar_fail.json()["detail"]

    pos_fail = client.post(
        "/api/sales/direct-cash",
        headers=hdrs,
        json={
            "tanggal": "2026-10-12",
            "payment_method_kode": "TUNAI",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "qty": 1,
                    "satuan": "Pkt",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                }
            ],
        },
    )
    assert pos_fail.status_code == 400
    assert "PB1" in pos_fail.json()["detail"]


def test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles(client):
    hdrs = _auth_headers()
    with db() as c:
        c.execute("UPDATE settings SET value='0' WHERE key='status_pkp'")
        c.execute("UPDATE tax_rates SET coa_kode='SYN-PB1-OUT' WHERE kode='PB1-10'")

    ar_res = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": "2026-10-15",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ar_res.status_code == 200, ar_res.text
    ar_kode = ar_res.json()["kode"]

    pos_res = client.post(
        "/api/sales/direct-cash",
        headers=hdrs,
        json={
            "tanggal": "2026-10-15",
            "payment_method_kode": "TUNAI",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "qty": 1,
                    "satuan": "Pkt",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                }
            ],
        },
    )
    assert pos_res.status_code == 200, pos_res.text
    pos_kode = pos_res.json()["kode"]

    # Detail AR & POS menampilkan pb1=10.000, total=110.000
    ar_det = client.get(f"/api/sales/invoices/{ar_kode}", headers=hdrs).json()
    pos_det = client.get(f"/api/sales/direct-cash/{pos_kode}", headers=hdrs).json()["data"]
    assert Decimal(str(ar_det["pb1"])) == Decimal("10000")
    assert Decimal(str(ar_det["pph"])) == Decimal("0")
    assert Decimal(str(ar_det["total"])) == Decimal("110000")
    assert Decimal(str(pos_det["pb1"])) == Decimal("10000")
    assert Decimal(str(pos_det["pph"])) == Decimal("0")
    assert Decimal(str(pos_det["total"])) == Decimal("110000")

    with db() as c:
        for inv_k in (ar_kode, pos_kode):
            si = c.execute("SELECT journal_kode, total FROM sales_invoices WHERE kode=?", (inv_k,)).fetchone()
            assert si["total"] == 11_000_000
            pb1_cr = c.execute(
                "SELECT COALESCE(SUM(kredit), 0) AS total FROM journal_lines WHERE header_kode=? AND coa_kode='SYN-PB1-OUT'",
                (si["journal_kode"],),
            ).fetchone()["total"]
            pph_dr = c.execute(
                "SELECT COALESCE(SUM(debit), 0) AS total FROM journal_lines WHERE header_kode=? AND coa_kode='SYN-PPH23-PRE'",
                (si["journal_kode"],),
            ).fetchone()["total"]
            assert pb1_cr == 1_000_000
            assert pph_dr == 0

        led_rows = c.execute("SELECT tax_jenis_kode, tax_nominal_sen FROM tax_ledger_entries").fetchall()
        assert len(led_rows) == 2
        assert all(r["tax_jenis_kode"] == "PB1" and r["tax_nominal_sen"] == 1_000_000 for r in led_rows)

        ar_ctx = _sales_invoice_context(c, ar_kode, generated_by="tester")
        assert ("PB1", 1_000_000) in [(t["label"], t["value"]) for t in ar_ctx["totals"]]

        cts = commercial_tax_summary(c, year="2026", month="10", branch_id=20001)
        assert cts["is_reconciled"] is True
        assert all(r["coa_kode"] == "SYN-PB1-OUT" and r["coa_terverifikasi"] is True for r in cts["data"])

    rekap = client.get("/api/reports/rekap-pajak", params={"year": "2026", "month": "10"}, headers=hdrs).json()
    assert Decimal(str(rekap["pb1_terutang"])) == Decimal("20000")
    assert Decimal(str(rekap["pph_terutang"])) == Decimal("0")


def test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht(client):
    hdrs = _auth_headers()
    # Pastikan PB1-10.coa_kode=NULL masih tetap sah dipakai di AP (diserap ke beban/persediaan)
    res_jasa = client.post(
        "/api/purchase/invoices",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "",
            "tanggal": "2026-10-16",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert res_jasa.status_code == 200, res_jasa.text
    k_jasa = res_jasa.json()["kode"]

    res_fisik = client.post(
        "/api/purchase/invoices",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "",
            "tanggal": "2026-10-16",
            "location_kode": "LOC-SYN",
            "lines": [
                {
                    "inv_item_kode": "ITM-FISIK",
                    "coa_kode": "SYN-INV",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 2,
                    "satuan": "Kg",
                }
            ],
        },
    )
    assert res_fisik.status_code == 200, res_fisik.text
    k_fisik = res_fisik.json()["kode"]

    with db() as c:
        pi_jasa = c.execute("SELECT total, journal_kode FROM purchase_invoices WHERE kode=?", (k_jasa,)).fetchone()
        pi_fisik = c.execute("SELECT total, journal_kode FROM purchase_invoices WHERE kode=?", (k_fisik,)).fetchone()
        assert pi_jasa["total"] == 11_000_000
        assert pi_fisik["total"] == 11_000_000

        dr_exp = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS total FROM journal_lines WHERE header_kode=? AND coa_kode='SYN-EXP-JASA'",
            (pi_jasa["journal_kode"],),
        ).fetchone()["total"]
        dr_inv = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS total FROM journal_lines WHERE header_kode=? AND coa_kode='SYN-INV'",
            (pi_fisik["journal_kode"],),
        ).fetchone()["total"]
        assert dr_exp == 11_000_000
        assert dr_inv == 11_000_000

        # Valuasi persediaan bergerak menyerap PB1 (total 110.000 / 2 Kg = 55.000 per Kg)
        val_row = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='ITM-FISIK' AND branch_id=20001"
        ).fetchone()
        assert val_row["qty_on_hand"] == 2.0
        assert val_row["inventory_value_sen"] == 11_000_000

        # AP PB1 tidak masuk tax_ledger_entries
        assert c.execute("SELECT COUNT(*) AS cnt FROM tax_ledger_entries WHERE modul_sumber='purchase'").fetchone()["cnt"] == 0

        # PDF Voucher AP seimbang tanpa HTTP 409 dan menampilkan PB1
        ap_ctx = _purchase_invoice_voucher_context(c, k_jasa, generated_by="tester")
        assert ("PB1", 1_000_000) in [(t["label"], t["value"]) for t in ap_ctx["totals"]]

        # GL reconciliation tetap seimbang (DISERAP_BIAYA)
        cts = commercial_tax_summary(c, year="2026", month="10", branch_id=20001)
        assert cts["is_reconciled"] is True
        assert all(r["status_pembebanan"] == "DISERAP_BIAYA" for r in cts["data"])

    reg = client.get(
        "/api/purchase/reports/invoice-register",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31"},
        headers=hdrs,
    ).json()
    assert Decimal(str(reg["pb1"])) == Decimal("20000")
    assert Decimal(str(reg["pph"])) == Decimal("0")


def test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed(client):
    hdrs = _auth_headers()
    with db() as c:
        c.execute("UPDATE tax_rates SET coa_kode='SYN-PB1-OUT' WHERE kode='PB1-10'")

    ar_res = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": "2026-10-18",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "100000.00",
                    "taxes": ["PPN", "PPH23-JASA"],
                    "qty": 1,
                    "satuan": "Pkt",
                },
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                },
            ],
        },
    )
    assert ar_res.status_code == 200, ar_res.text
    kode = ar_res.json()["kode"]

    det = client.get(f"/api/sales/invoices/{kode}", headers=hdrs).json()
    assert Decimal(str(det["ppn"])) == Decimal("11000")
    assert Decimal(str(det["pb1"])) == Decimal("10000")
    assert Decimal(str(det["pph"])) == Decimal("2000")
    assert Decimal(str(det["total"])) == Decimal("219000")

    with db() as c:
        ar_ctx = _sales_invoice_context(c, kode, generated_by="tester")
        assert [(t["label"], t["value"]) for t in ar_ctx["totals"]] == [
            ("DPP", 20_000_000),
            ("PPN", 1_100_000),
            ("PB1", 1_000_000),
            ("Potongan PPh", -200_000),
            ("Total Tagihan", 21_900_000),
        ]

    with pytest.raises(ValueError):
        classify_commercial_tax_nature("OTHER")


def test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge(client):
    hdrs = _auth_headers()
    ap_res = client.post(
        "/api/purchase/invoices",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "",
            "tanggal": "2026-10-19",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "nominal": "200000.00",
                    "taxes": ["PB1-10", "PPH23-JASA"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ap_res.status_code == 200, ap_res.text

    xlsx_res = client.get(
        "/api/purchase/reports/invoice-register/excel",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31"},
        headers=hdrs,
    )
    assert xlsx_res.status_code == 200, xlsx_res.text
    wb = load_workbook(io.BytesIO(xlsx_res.content), data_only=False)
    ws = wb["Register Faktur"]
    assert "A1:I1" in {str(rng) for rng in ws.merged_cells.ranges}
    headers = [ws.cell(6, col).value for col in range(1, 10)]
    assert headers == ["Tanggal", "No. Faktur", "Vendor", "Status", "DPP", "PPN", "PB1", "PPh", "Total Tagihan"]
    assert float(ws.cell(7, 5).value) == 200000.0
    assert float(ws.cell(7, 6).value) == 0.0
    assert float(ws.cell(7, 7).value) == 20000.0
    assert float(ws.cell(7, 8).value) == 4000.0
    assert float(ws.cell(7, 9).value) == 216000.0
    assert ws.cell(8, 4).value == "TOTAL"
    assert [ws.cell(8, col).value for col in range(5, 10)] == [
        "=SUM(E7:E7)",
        "=SUM(F7:F7)",
        "=SUM(G7:G7)",
        "=SUM(H7:H7)",
        "=SUM(I7:I7)",
    ]


def test_t_f12_07_register_pdf_ap_and_ar_with_pb1(client):
    hdrs = _auth_headers()
    with db() as c:
        c.execute("UPDATE tax_rates SET coa_kode='SYN-PB1-OUT' WHERE kode='PB1-10'")

    ap_res = client.post(
        "/api/purchase/invoices",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "",
            "tanggal": "2026-10-20",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ap_res.status_code == 200, ap_res.text

    ar_res = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": "2026-10-20",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "150000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ar_res.status_code == 200, ar_res.text

    ap_html = client.get(
        "/api/purchase/reports/invoice-register/pdf",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31", "output_format": "HTML"},
        headers=hdrs,
    )
    assert ap_html.status_code == 200, ap_html.text
    assert "PB1" in ap_html.text
    assert "Total PB1" in ap_html.text
    assert "10.000" in ap_html.text

    ar_html = client.get(
        "/api/sales/reports/invoice-register/pdf",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31", "output_format": "HTML"},
        headers=hdrs,
    )
    assert ar_html.status_code == 200, ar_html.text
    assert "PB1" in ar_html.text
    assert "Total PB1" in ar_html.text
    assert "15.000" in ar_html.text


def test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph(client):
    hdrs = _auth_headers()
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO cost_centers(kode, nama, is_active, branch_id) VALUES ('PRJ-PB1', 'Proyek PB1', 1, 20001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO cost_centers(kode, nama, is_active, branch_id) VALUES ('PRJ-PPH', 'Proyek PPh', 1, 20001)"
        )
    ap_res = client.post(
        "/api/purchase/invoices",
        headers=hdrs,
        json={
            "vendor_kode": "VND-PKP",
            "no_invoice": "",
            "tanggal": "2026-10-21",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "cost_center": "PRJ-PB1",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                },
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-EXP-JASA",
                    "cost_center": "PRJ-PPH",
                    "nominal": "100000.00",
                    "taxes": ["PPH23-JASA"],
                    "qty": 1,
                    "satuan": "Pkt",
                },
            ],
        },
    )
    assert ap_res.status_code == 200, ap_res.text

    with db() as c:
        ap_by_cc = _calc_projects_unpaid_ap(c, 20001)
        assert ap_by_cc["PRJ-PB1"] == 11_000_000
        assert ap_by_cc["PRJ-PPH"] == 9_800_000


def test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback(client):
    hdrs = _auth_headers()
    with db() as c:
        c.execute("UPDATE tax_rates SET coa_kode='SYN-PB1-OUT' WHERE kode='PB1-10'")

    ar1 = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": "2026-10-22",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ar1.status_code == 200, ar1.text
    kode1 = ar1.json()["kode"]

    ar2 = client.post(
        "/api/sales/invoices",
        headers=hdrs,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": "2026-10-23",
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-SALES",
                    "nominal": "100000.00",
                    "taxes": ["PB1-10"],
                    "qty": 1,
                    "satuan": "Pkt",
                }
            ],
        },
    )
    assert ar2.status_code == 200, ar2.text
    kode2 = ar2.json()["kode"]

    with db() as c:
        jnl1 = c.execute("SELECT journal_kode FROM sales_invoices WHERE kode=?", (kode1,)).fetchone()["journal_kode"]
        jnl2 = c.execute("SELECT journal_kode FROM sales_invoices WHERE kode=?", (kode2,)).fetchone()["journal_kode"]
        # ar1: keterangan manual non-standar tetap terverifikasi melalui COA PB1 aktif di master
        c.execute(
            "UPDATE journal_lines SET keterangan='Kredit Pajak Daerah Manual' "
            "WHERE header_kode=? AND coa_kode='SYN-PB1-OUT'",
            (jnl1,),
        )
        # ar2: simulasikan missing/misposted credit line PB1 pada jurnal -> wajib coa_terverifikasi = False
        c.execute(
            "UPDATE journal_lines SET coa_kode='SYN-SALES', keterangan='Pendapatan Salah Posting' "
            "WHERE header_kode=? AND coa_kode='SYN-PB1-OUT'",
            (jnl2,),
        )

        cts = commercial_tax_summary(c, year="2026", month="10", branch_id=20001)
        by_inv = {r["no_invoice"]: r for r in cts["data"] if r["source_type"] == "SALES" and r["tax_jenis"] == "PB1"}
        assert by_inv[kode1]["coa_terverifikasi"] is True
        assert by_inv[kode1]["coa_sumber"] == "JURNAL"
        assert by_inv[kode2]["coa_terverifikasi"] is False
        assert by_inv[kode2]["coa_sumber"] == "MASTER_PAJAK"
        assert cts["is_reconciled"] is False

