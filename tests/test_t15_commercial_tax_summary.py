import json
import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

import core.database as core_database
import core.journal_service as core_journal_service
import routes.misc_api as misc_api
from core.auth import get_current_user, is_csrf_violation, require_module
from core.auth_login import create_token, hash_password
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.permissions import ensure_default_templates
from core.tax_helper import record_tax_ledger_entry
from gl_engine.reports import commercial_tax_summary
from migrations.runner import _create_database, _seed_data
from routes import AUTH_ROUTER, GL_ROUTERS

SECRET_KEY = "test-secret-t15-hmac-key-0123456789abcdef"


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20001, "HQX", "Kantor Pusat Sintetik T15", 1),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20002, "BRY", "Cabang Sintetik T15", 1),
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', ?)", (SECRET_KEY,))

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
        ("SYN-CASH", "Kas Operasional", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("SYN-BANK-A", "Bank Utama A", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-BANK-B", "Bank Cabang B", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-AR", "Piutang Usaha", cat_ids["AST"], "ROLE_RECEIVABLE_TRADE"),
        ("SYN-AR-RET", "Piutang Retensi Proyek", cat_ids["AST"], "ROLE_RECEIVABLE_RETENTION"),
        ("SYN-PPN-IN", "PPN Masukan", cat_ids["AST"], None),
        ("SYN-PPH23-PRE", "PPh 23 Dibayar Dimuka", cat_ids["AST"], None),
        ("SYN-AP", "Hutang Usaha", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("SYN-DP-CUST", "Uang Muka Pelanggan", cat_ids["LIA"], "ROLE_CUSTOMER_DP"),
        ("SYN-PPN-OUT", "Utang PPN Keluaran", cat_ids["LIA"], None),
        ("SYN-PPH23-AP", "Utang PPh 23 Vendor", cat_ids["LIA"], None),
        ("SYN-UMKM-AP", "Utang PPh Final UMKM", cat_ids["LIA"], None),
        ("SYN-REV-SALES", "Pendapatan Penjualan", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("SYN-REV-PROJ", "Pendapatan Proyek", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("SYN-REV-OTHER", "Pendapatan Lain-Lain", cat_ids["REV"], None),
        ("SYN-EXP-OP", "Beban Operasional", cat_ids["EXP"], None),
        ("SYN-EXP-UMKM", "Beban PPh Final UMKM", cat_ids["EXP"], None),
        ("SYN-EXP-KONST", "Beban PPh Final Konstruksi", cat_ids["EXP"], None),
    ]
    for kode, nama, cid, anc1 in coas:
        adapter.execute(
            """INSERT OR IGNORE INTO coa
               (kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id)
               VALUES (?, ?, ?, 1, 0, 1, ?, 20001)""",
            (kode, nama, cid, anc1),
        )

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'T15' WHERE is_active = 1")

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
    adapter.execute("UPDATE payment_methods SET akun_debet_default = 'SYN-CASH' WHERE kode = 'TUNAI'")

    adapter.execute(
        """INSERT OR IGNORE INTO customers
           (kode, nama, npwp, is_active, branch_id)
           VALUES ('CUST-SYN', 'Pelanggan Korporat T15', '9876543210987654', 1, 20001)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO customers
           (kode, nama, npwp, is_active, branch_id)
           VALUES ('CUST-BRY', 'Pelanggan Cabang T15', '1234567890123456', 1, 20002)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO cost_centers
           (kode, nama, status, is_active, tgl_mulai, tgl_selesai, nilai_kontrak, customer_kode, anchor_1, branch_id)
           VALUES ('PRJ-T15', 'Proyek T15', 'Aktif', 1, '2026-01-01', '2026-12-31', 1000000000, 'CUST-SYN', 'SYN-REV-PROJ', 20001)"""
    )

    for tjk, tjl, req_pkp in (
        ("PPN", "Pajak Pertambahan Nilai", 1),
        ("PPH", "Pajak Penghasilan", 0),
        ("PB1", "PB1", 0),
    ):
        adapter.execute(
            "INSERT OR IGNORE INTO tax_jenis(kode, label, requires_pkp, is_active) VALUES (?, ?, ?, 1)",
            (tjk, tjl, req_pkp),
        )

    rates = [
        ("PPN11-OUT", "PPN Keluaran 11%", "PPN", 1100, "SYN-PPN-OUT"),
        ("PPN11-IN", "PPN Masukan 11%", "PPN", 1100, "SYN-PPN-IN"),
        ("PPH23-AP", "PPh 23 Vendor 2%", "PPH", 200, "SYN-PPH23-AP"),
    ]
    for rk, rnama, rj, bp, coa_k in rates:
        adapter.execute(
            """INSERT OR REPLACE INTO tax_rates
               (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id)
               VALUES (?, ?, ?, ?, ?, '2026-01-01', 1, 20001)""",
            (rk, rnama, rj, bp, coa_k),
        )

    adapter.execute(
        """INSERT OR IGNORE INTO inv_categories
           (kode, nama, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id)
           VALUES ('CAT-JASA', 'Kategori Jasa', 'SYN-EXP-OP', 'SYN-REV-SALES', 1, 20001)"""
    )
    adapter.execute(
        """INSERT OR IGNORE INTO inv_items
           (kode, nama, jenis, category_kode, satuan, is_active, branch_id)
           VALUES ('ITM-JASA', 'Jasa Konsultansi', 'JASA', 'CAT-JASA', 'LS', 1, 20001)"""
    )

    settings_kv = [
        ("company_name", "PT Sintetik T15"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2026-01-01"),
        ("tax_regime", "CORPORATE_NORMAL"),
        ("entity_legal_type", "BADAN"),
        ("inv_enabled", "0"),
        ("ppn_rate", "11"),
        ("akun_kas", "SYN-CASH"),
        ("akun_kas_toko", "SYN-CASH"),
        ("akun_piutang", "SYN-AR"),
        ("akun_piutang_retensi", "SYN-AR-RET"),
        ("akun_hutang", "SYN-AP"),
        ("akun_uang_muka_customer", "SYN-DP-CUST"),
        ("akun_uang_muka_pelanggan", "SYN-DP-CUST"),
        ("akun_pendapatan_utama", "SYN-REV-SALES"),
        ("akun_pendapatan_proyek", "SYN-REV-PROJ"),
        ("akun_pendapatan_lain", "SYN-REV-OTHER"),
        ("akun_ppn_keluaran", "SYN-PPN-OUT"),
        ("akun_ppn_masukan", "SYN-PPN-IN"),
        ("akun_pph_dibayar_dimuka", "SYN-PPH23-PRE"),
        ("akun_pph23_dibayar_dimuka", "SYN-PPH23-PRE"),
        ("akun_beban_pph_final_umkm", "SYN-EXP-UMKM"),
        ("akun_beban_pph_final_konstruksi", "SYN-EXP-KONST"),
        ("akun_pph_final_umkm", "SYN-UMKM-AP"),
    ]
    for sk, sv in settings_kv:
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (sk, sv))

    pw = hash_password("Secret#123")
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('boss_admin', 'Boss Admin', ?, 'admin', 1, 20001, 'system')""",
        (pw,),
    )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="coffee.co GL (T-15 Test)")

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


@pytest.fixture(scope="module")
def _template_db_path(tmp_path_factory):
    tpl_dir = tmp_path_factory.mktemp("t15_tpl")
    tpl_path = tpl_dir / "t15_template.db"
    _build_template_db(str(tpl_path))
    return tpl_path


@pytest.fixture
def env(tmp_path, monkeypatch, _template_db_path):
    db_file = str(tmp_path / "t15_run.db")
    shutil.copyfile(_template_db_path, db_file)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setattr(core_database, "DB_PATH", db_file, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", db_file, raising=False)
    monkeypatch.setenv("COFFEE_SECRET_KEY", SECRET_KEY)
    invalidate_schema_cache()

    with db() as c:
        token = create_token(
            "boss_admin",
            SECRET_KEY,
            device_id="pytest-t15",
            user_agent="pytest",
            c=c,
        )

    client = TestClient(_create_test_app())
    headers = {"Authorization": f"Bearer {token}", "X-Requested-With": "XMLHttpRequest"}
    yield client, headers
    invalidate_schema_cache()


def _create_post_dp(client, headers, *, tanggal: str, nominal_total: str, dpp: str, potongan_pph: str | None = None, pph_jenis: str | None = None, no_bukti_potong: str | None = None) -> dict:
    payload = {
        "customer_kode": "CUST-SYN",
        "tanggal": tanggal,
        "payment_method_kode": "TRANSFER",
        "bank_account_kode": "BNK-A",
        "nominal_total": nominal_total,
        "dpp": dpp,
        "keterangan": "DP T-15",
        "is_draft": False,
    }
    if potongan_pph is not None:
        payload["potongan_pph"] = potongan_pph
    if pph_jenis is not None:
        payload["pph_jenis"] = pph_jenis
    if no_bukti_potong is not None:
        payload["no_bukti_potong"] = no_bukti_potong
    res = client.post("/api/sales/down-payments", headers=headers, json=payload)
    assert res.status_code == 200, res.text
    return res.json()


def _create_sales_inv(client, headers, *, tanggal: str, dpp: str, taxes: list[str] | None = None) -> dict:
    res = client.post(
        "/api/sales/invoices",
        headers=headers,
        json={
            "customer_kode": "CUST-SYN",
            "no_invoice": "",
            "tanggal": tanggal,
            "lines": [
                {
                    "inv_item_kode": "ITM-JASA",
                    "coa_kode": "SYN-REV-SALES",
                    "nominal": dpp,
                    "taxes": taxes if taxes is not None else ["PPN11-OUT"],
                    "qty": 1,
                    "satuan": "LS",
                }
            ],
        },
    )
    assert res.status_code == 200, res.text
    return res.json()


def test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count(env):
    client, headers = env
    dp = _create_post_dp(client, headers, tanggal="2026-10-05", nominal_total="1110000.00", dpp="1000000.00")
    inv = _create_sales_inv(client, headers, tanggal="2026-10-12", dpp="3000000.00")

    ap = client.post(
        f"/api/sales/down-payments/{dp['kode']}/apply",
        headers=headers,
        json={"dp_kode": dp["kode"], "invoice_kode": inv["kode"], "nominal_alokasi": "1110000.00", "tanggal": "2026-10-15"},
    )
    assert ap.status_code == 200, ap.text

    with db() as c:
        cts = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)

    assert cts["is_reconciled"] is True
    recon_map = {r["coa_kode"]: r for r in cts["reconciliation"]}
    # DP +110.000 (11.000.000 sen) + Sales +330.000 (33.000.000 sen) - Apply 110.000 = +330.000 (33.000.000 sen)
    assert recon_map["SYN-PPN-OUT"]["commercial_tax_sen"] == 33_000_000
    assert recon_map["SYN-PPN-OUT"]["gl_net_sen"] == 33_000_000
    assert recon_map["SYN-PPN-OUT"]["difference_sen"] == 0

    src_types = {r["source_type"] for r in cts["data"]}
    assert {"CUSTOMER_DP", "SALES", "CUSTOMER_DP_APPLY"}.issubset(src_types)
    total_ppn_dpp = sum(s["total_dpp_sen"] for s in cts["summary"] if "PPN" in s["kode_pajak"])
    total_ppn_tax = sum(s["total_pajak_sen"] for s in cts["summary"] if "PPN" in s["kode_pajak"])
    assert total_ppn_dpp == 300_000_000
    assert total_ppn_tax == 33_000_000


def test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled(env):
    client, headers = env
    dp = _create_post_dp(client, headers, tanggal="2026-10-05", nominal_total="1110000.00", dpp="1000000.00")
    inv = _create_sales_inv(client, headers, tanggal="2026-10-10", dpp="2000000.00")

    # Apply sebagian DP (555.000 -> PPN offset -55.000) pada bulan M2 (2026-11) tanpa penjualan baru di 2026-11
    ap = client.post(
        f"/api/sales/down-payments/{dp['kode']}/apply",
        headers=headers,
        json={"dp_kode": dp["kode"], "invoice_kode": inv["kode"], "nominal_alokasi": "555000.00", "tanggal": "2026-11-05"},
    )
    assert ap.status_code == 200, ap.text

    # Resolusi FORFEIT atas sisa DP pada 2026-11 (PPN offset tambahan -55.000)
    v_res = client.delete(f"/api/sales/down-payments/{dp['kode']}", headers=headers)
    assert v_res.status_code == 409
    with db() as c:
        c.execute("UPDATE payment_in_header SET anchor_2 = 'NEEDS_RESOLUTION' WHERE kode = ?", (dp["kode"],))
    r_res = client.post(
        f"/api/sales/down-payments/{dp['kode']}/resolve",
        headers=headers,
        json={"dp_kode": dp["kode"], "action": "FORFEIT", "keterangan": "Batal sisa pesanan", "tanggal": "2026-11-20"},
    )
    assert r_res.status_code == 200, r_res.text

    with db() as c:
        cts_m1 = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)
        cts_m2 = commercial_tax_summary(c, start_date="2026-11-01", end_date="2026-11-30", branch_id=20001)

    assert cts_m1["is_reconciled"] is True
    recon_m1 = {r["coa_kode"]: r for r in cts_m1["reconciliation"]}
    assert recon_m1["SYN-PPN-OUT"]["commercial_tax_sen"] == 33_000_000
    assert recon_m1["SYN-PPN-OUT"]["gl_net_sen"] == 33_000_000

    # Di M2, saldo komersial & GL harus sama-sama NEGATIF (-11.000.000 sen), tidak terbalik oleh abs()
    assert cts_m2["is_reconciled"] is True
    recon_m2 = {r["coa_kode"]: r for r in cts_m2["reconciliation"]}
    assert recon_m2["SYN-PPN-OUT"]["commercial_tax_sen"] == -11_000_000
    assert recon_m2["SYN-PPN-OUT"]["gl_net_sen"] == -11_000_000
    assert recon_m2["SYN-PPN-OUT"]["difference_sen"] == 0


def test_t15_03_dp_and_contractor_billing_amortization_no_double_count(env):
    client, headers = env
    # Kontrak 10.000.000 Rp. DP 2.220.000 Rp (DPP 2.000.000 + PPN 220.000)
    _create_post_dp(client, headers, tanggal="2026-10-02", nominal_total="2220000.00", dpp="2000000.00")

    cb = client.post(
        "/api/sales/contractor-billings",
        headers=headers,
        json={
            "tanggal": "2026-10-18",
            "project_kode": "PRJ-T15",
            "customer_kode": "CUST-SYN",
            "progres_persen": 100.0,
            "dp_deduction_mode": "CUSTOM_NOMINAL",
            "dp_deduction_sen": 222_000_000,
            "retention_enabled": False,
            "retention_persen": 0.0,
            "ppn_enabled": True,
        },
    )
    assert cb.status_code == 200, cb.text
    kw_draft = cb.json()["kode"]

    cb_post = client.post(f"/api/sales/contractor-billings/{kw_draft}/post", headers=headers, json={})
    assert cb_post.status_code == 200, cb_post.text

    with db() as c:
        # Verifikasi contractor_billing tidak membuat baris customer_dp_apply
        assert c.execute("SELECT COUNT(*) AS cnt FROM tax_ledger_entries WHERE modul_sumber='customer_dp_apply'").fetchone()["cnt"] == 0
        cts = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)

    assert cts["is_reconciled"] is True
    recon_map = {r["coa_kode"]: r for r in cts["reconciliation"]}
    # DP PPN 220.000 + Termin PPN atas DPP sisa (10jt - 2jt = 8jt -> 880.000) = 1.100.000 Rp (110.000.000 sen)
    assert recon_map["SYN-PPN-OUT"]["commercial_tax_sen"] == 110_000_000
    assert recon_map["SYN-PPN-OUT"]["gl_net_sen"] == 110_000_000
    assert recon_map["SYN-PPN-OUT"]["difference_sen"] == 0
    assert {r["source_type"] for r in cts["data"]} == {"CUSTOMER_DP", "CONTRACTOR_BILLING"}


def test_t15_04_contractor_retention_claim_with_ppn(env):
    client, headers = env
    # Kontrak 10.000.000 Rp, retensi 5% = 500.000 Rp -> termin DPP 9.500.000 (PPN 1.045.000), retensi DPP 500.000 (PPN 55.000)
    cb = client.post(
        "/api/sales/contractor-billings",
        headers=headers,
        json={
            "tanggal": "2026-10-10",
            "project_kode": "PRJ-T15",
            "customer_kode": "CUST-SYN",
            "progres_persen": 100.0,
            "dp_deduction_mode": "NONE",
            "dp_deduction_sen": 0,
            "retention_enabled": True,
            "retention_persen": 5.0,
            "retention_sen": 50_000_000,
            "ppn_enabled": True,
        },
    )
    assert cb.status_code == 200, cb.text
    cb_post = client.post(f"/api/sales/contractor-billings/{cb.json()['kode']}/post", headers=headers, json={})
    assert cb_post.status_code == 200, cb_post.text
    kw_kode = cb_post.json()["kode"]

    ret_res = client.post(
        f"/api/sales/contractor-billings/{kw_kode}/retention-claim",
        headers=headers,
        json={
            "tanggal": "2026-10-25",
            "sumber_invoice_kode": kw_kode,
            "nominal_retensi_sen": 50_000_000,
            "ppn_enabled": True,
            "keterangan": "Cair retensi 5%",
        },
    )
    assert ret_res.status_code == 200, ret_res.text
    ret_kode = ret_res.json()["retention_kode"]

    with db() as c:
        tle_ret = c.execute(
            "SELECT link_01 FROM tax_ledger_entries WHERE no_dokumen=? AND modul_sumber='contractor_billing_retention'",
            (ret_kode,),
        ).fetchone()
        assert tle_ret is not None and tle_ret["link_01"] == ret_res.json()["journal_kode"]
        cts = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)

    assert cts["is_reconciled"] is True
    recon_map = {r["coa_kode"]: r for r in cts["reconciliation"]}
    # Total PPN = 1.045.000 + 55.000 = 1.100.000 Rp (110.000.000 sen)
    assert recon_map["SYN-PPN-OUT"]["commercial_tax_sen"] == 110_000_000
    assert recon_map["SYN-PPN-OUT"]["gl_net_sen"] == 110_000_000
    by_src = {r["source_type"]: r for r in cts["data"]}
    assert by_src["CONTRACTOR_RETENTION"]["no_invoice"] == ret_kode
    assert by_src["CONTRACTOR_RETENTION"]["coa_terverifikasi"] is True
    assert by_src["CONTRACTOR_RETENTION"]["tanggal"] == "2026-10-25"


def test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter(env):
    client, headers = env
    dp1 = _create_post_dp(
        client,
        headers,
        tanggal="2026-10-08",
        nominal_total="1110000.00",
        dpp="1000000.00",
        potongan_pph="20000.00",
        pph_jenis="PPH_23",
        no_bukti_potong="BP-DP-001",
    )
    dp2 = _create_post_dp(
        client,
        headers,
        tanggal="2026-10-14",
        nominal_total="500000.00",
        dpp="500000.00",
        potongan_pph="10000.00",
        pph_jenis="PPH_23",
        no_bukti_potong="BP-DP-002",
    )

    with db() as c:
        # Simulasikan data legacy DP2 yang tle.link_02 = NULL namun ph.link_02 terisi
        c.execute(
            "UPDATE tax_ledger_entries SET link_02 = NULL WHERE no_dokumen = 'BP-DP-002' AND modul_sumber = 'customer_dp_wht'"
        )
        cts_all = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)
        cts_pph = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001, tax_filter="PPH_23")
        cts_ppn = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001, tax_filter="PPN")

    assert cts_all["is_reconciled"] is True
    recon_all = {r["coa_kode"]: r for r in cts_all["reconciliation"]}
    assert recon_all["SYN-PPN-OUT"]["commercial_tax_sen"] == 11_000_000
    assert recon_all["SYN-PPH23-PRE"]["commercial_tax_sen"] == 3_000_000
    assert recon_all["SYN-PPH23-PRE"]["gl_net_sen"] == 3_000_000

    wht_rows = {r["no_invoice"]: r for r in cts_pph["data"]}
    assert dp1["kode"] in wht_rows and dp2["kode"] in wht_rows
    assert wht_rows[dp1["kode"]]["kode_pajak"] == "PPH_23"
    assert wht_rows[dp2["kode"]]["kode_pajak"] == "PPH_23"
    assert wht_rows[dp2["kode"]]["coa_kode"] == "SYN-PPH23-PRE"
    assert wht_rows[dp2["kode"]]["coa_terverifikasi"] is True
    assert all(r["tax_jenis"] == "PPN" for r in cts_ppn["data"])


def test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard(env, monkeypatch):
    client, headers = env

    # 1) Void dalam bulan yang sama (2026-10 -> 2026-10) untuk DP WHT dan Kontraktor
    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-10-20")
    dp_same = _create_post_dp(
        client,
        headers,
        tanggal="2026-10-05",
        nominal_total="1110000.00",
        dpp="1000000.00",
        potongan_pph="20000.00",
        pph_jenis="PPH_23",
        no_bukti_potong="BP-SAME-01",
    )
    v_same = client.delete(f"/api/sales/down-payments/{dp_same['kode']}", headers=headers)
    assert v_same.status_code == 200, v_same.text

    cb_same = client.post(
        "/api/sales/contractor-billings",
        headers=headers,
        json={
            "tanggal": "2026-10-06",
            "project_kode": "PRJ-T15",
            "customer_kode": "CUST-SYN",
            "progres_persen": 20.0,
            "dp_deduction_mode": "NONE",
            "retention_enabled": False,
            "ppn_enabled": True,
        },
    )
    assert cb_same.status_code == 200
    kw_same = client.post(f"/api/sales/contractor-billings/{cb_same.json()['kode']}/post", headers=headers, json={}).json()["kode"]
    v_cb_same = client.post(
        f"/api/sales/contractor-billings/{kw_same}/void",
        headers=headers,
        json={"alasan": "Batal dalam bulan", "tanggal_void": "2026-10-21"},
    )
    assert v_cb_same.status_code == 200, v_cb_same.text

    with db() as c:
        # F-74: Pastikan BP-SAME-01 customer_dp_wht juga mendapat reversal row
        wht_sum = c.execute(
            "SELECT COALESCE(SUM(tax_nominal_sen), 0) AS net FROM tax_ledger_entries WHERE modul_sumber IN ('customer_dp_wht', 'customer_dp_wht_void')"
        ).fetchone()["net"]
        assert wht_sum == 0
        cts_same = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)
    assert cts_same["data"] == []
    assert cts_same["is_reconciled"] is True

    # 2) Void lintas bulan (post 2026-10, void 2026-11)
    dp_cross = _create_post_dp(
        client,
        headers,
        tanggal="2026-10-15",
        nominal_total="1110000.00",
        dpp="1000000.00",
        potongan_pph="20000.00",
        pph_jenis="PPH_23",
        no_bukti_potong="BP-CROSS-01",
    )
    inv_pay = _create_sales_inv(client, headers, tanggal="2026-10-15", dpp="1000000.00", taxes=[])
    pay_res = client.post(
        "/api/sales/payments-in",
        headers=headers,
        json={
            "customer_kode": "CUST-SYN",
            "tanggal": "2026-10-15",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BNK-A",
            "nominal_total": "980000.00",
            "lines": [
                {
                    "invoice_kode": inv_pay["kode"],
                    "nominal_alokasi": "1000000.00",
                    "potongan_pph": "20000.00",
                    "pph_jenis": "PPH_23",
                    "no_bukti_potong": "BP-PAY-CROSS",
                }
            ],
        },
    )
    assert pay_res.status_code == 200, pay_res.text
    pay_kode = pay_res.json()["kode"]

    cb_cross = client.post(
        "/api/sales/contractor-billings",
        headers=headers,
        json={
            "tanggal": "2026-10-15",
            "project_kode": "PRJ-T15",
            "customer_kode": "CUST-SYN",
            "progres_persen": 30.0,
            "dp_deduction_mode": "NONE",
            "retention_enabled": True,
            "retention_persen": 10.0,
            "retention_sen": 30_000_000,
            "ppn_enabled": True,
        },
    )
    assert cb_cross.status_code == 200
    kw_cross = client.post(f"/api/sales/contractor-billings/{cb_cross.json()['kode']}/post", headers=headers, json={}).json()["kode"]
    ret_claim_res = client.post(
        f"/api/sales/contractor-billings/{kw_cross}/retention-claim",
        headers=headers,
        json={
            "tanggal": "2026-10-16",
            "sumber_invoice_kode": kw_cross,
            "nominal_retensi_sen": 30_000_000,
            "ppn_enabled": True,
        },
    )
    assert ret_claim_res.status_code == 200, ret_claim_res.text
    ret_cross = ret_claim_res.json()["retention_kode"]

    # Lakukan void di bulan 2026-11
    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-05")
    assert client.delete(f"/api/sales/down-payments/{dp_cross['kode']}", headers=headers).status_code == 200
    assert client.delete(f"/api/sales/payments-in/{pay_kode}", headers=headers).status_code == 200
    assert client.post(
        f"/api/sales/contractor-billings/{ret_cross}/void",
        headers=headers,
        json={"alasan": "Void retensi lintas bulan", "tanggal_void": "2026-11-05"},
    ).status_code == 200
    assert client.post(
        f"/api/sales/contractor-billings/{kw_cross}/void",
        headers=headers,
        json={"alasan": "Void termin lintas bulan", "tanggal_void": "2026-11-06"},
    ).status_code == 200

    with db() as c:
        cts_m1 = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)
        cts_m2 = commercial_tax_summary(c, start_date="2026-11-01", end_date="2026-11-30", branch_id=20001)
        cts_yr = commercial_tax_summary(c, start_date="2026-01-01", end_date="2026-12-31", branch_id=20001)

    # M1 (Oktober): seluruh transaksi tampil positif dan 100% sinkron dengan GL Oktober
    assert cts_m1["is_reconciled"] is True
    rm1 = {r["coa_kode"]: r for r in cts_m1["reconciliation"]}
    # PPN: DP 110rb + Termin (2.7jt * 11% = 297rb) + Retensi (300rb * 11% = 33rb) = 440rb (44.000.000 sen)
    assert rm1["SYN-PPN-OUT"]["commercial_tax_sen"] == 44_000_000
    assert rm1["SYN-PPN-OUT"]["gl_net_sen"] == 44_000_000
    # WHT: DP 20rb + Payment 20rb = 40rb (4.000.000 sen)
    assert rm1["SYN-PPH23-PRE"]["commercial_tax_sen"] == 4_000_000
    assert rm1["SYN-PPH23-PRE"]["gl_net_sen"] == 4_000_000

    # M2 (November): seluruh void tampil negatif dan 100% sinkron dengan GL November
    assert cts_m2["is_reconciled"] is True
    rm2 = {r["coa_kode"]: r for r in cts_m2["reconciliation"]}
    assert rm2["SYN-PPN-OUT"]["commercial_tax_sen"] == -44_000_000
    assert rm2["SYN-PPN-OUT"]["gl_net_sen"] == -44_000_000
    assert rm2["SYN-PPH23-PRE"]["commercial_tax_sen"] == -4_000_000
    assert rm2["SYN-PPH23-PRE"]["gl_net_sen"] == -4_000_000
    assert {"CUSTOMER_DP_VOID", "CUSTOMER_DP_WHT_VOID", "SALES_PAYMENT_VOID", "CONTRACTOR_BILLING_VOID", "CONTRACTOR_RETENTION_VOID"}.issubset(
        {r["source_type"] for r in cts_m2["data"]}
    )

    # Tahunan (2026-01..2026-12): saling menihilkan (0 == 0)
    assert cts_yr["data"] == []
    assert cts_yr["is_reconciled"] is True

    # 3) Uji guard F-74: DP dengan WHT + no_bukti_potong pada rezim UMKM_FINAL yang sudah setor 409 memblokir void
    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-12-05")
    with db() as c:
        c.execute("UPDATE settings SET value='UMKM_FINAL' WHERE key='tax_regime'")
    _create_sales_inv(client, headers, tanggal="2026-12-03", dpp="2000000.00", taxes=[])
    dp_umkm = _create_post_dp(
        client,
        headers,
        tanggal="2026-12-05",
        nominal_total="500000.00",
        dpp="500000.00",
        potongan_pph="2500.00",
        pph_jenis="PPH_FINAL_UMKM",
        no_bukti_potong="BP-UMKM-74",
    )
    settle_umkm = client.post(
        "/api/tax/commercial-settlements",
        headers=headers,
        json={"periode": "2026-12", "category": "UMKM_FINAL", "tanggal": "2026-12-20"},
    )
    assert settle_umkm.status_code == 200, settle_umkm.text

    blocked_void = client.delete(f"/api/sales/down-payments/{dp_umkm['kode']}", headers=headers)
    assert blocked_void.status_code == 409, blocked_void.text


def test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints(env):
    client, headers = env
    _create_post_dp(client, headers, tanggal="2026-10-10", nominal_total="1110000.00", dpp="1000000.00")

    # Masukkan entri dummy pada branch 20002 untuk memastikan isolasi branch_id ketat
    with db() as c:
        c.execute(
            """INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, source_type, source_kode, branch_id, created_by)
               VALUES ('JNL-BRY-01', '2026-10-10', 'KM', 'DP Cabang', 0, 'payment_in_header', 'DP-BRY-01', 20002, 'boss_admin')"""
        )
        c.execute(
            """INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, keterangan, branch_id)
               VALUES ('JNL-BRY-01', 1, 'SYN-BANK-B', 55500000, 0, 'Bank Cabang', 20002)"""
        )
        c.execute(
            """INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, keterangan, branch_id)
               VALUES ('JNL-BRY-01', 2, 'SYN-PPN-OUT', 0, 5500000, 'PPN DP Cabang', 20002)"""
        )
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": "DP-BRY-01",
                "modul_sumber": "customer_dp",
                "partner_kode": "CUST-BRY",
                "dpp_sen": 50_000_000,
                "tarif_bps": 1100,
                "tax_nominal_sen": 5_500_000,
                "tax_jenis_kode": "PPN",
                "journal_kode": "JNL-BRY-01",
                "branch_id": 20002,
            },
        )
        cts_20001 = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20001)
        cts_20002 = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=20002)

    assert cts_20001["is_reconciled"] is True
    assert all(r["no_invoice"] != "DP-BRY-01" for r in cts_20001["data"])
    assert {r["coa_kode"]: r for r in cts_20001["reconciliation"]}["SYN-PPN-OUT"]["commercial_tax_sen"] == 11_000_000

    assert cts_20002["is_reconciled"] is True
    assert [r["no_invoice"] for r in cts_20002["data"]] == ["DP-BRY-01"]
    assert {r["coa_kode"]: r for r in cts_20002["reconciliation"]}["SYN-PPN-OUT"]["commercial_tax_sen"] == 5_500_000

    rep = client.get(
        "/api/reports/tax-summary",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31"},
        headers=headers,
    )
    assert rep.status_code == 200, rep.text
    rep_json = rep.json()
    assert rep_json["is_reconciled"] is True
    assert any(r["source_type"] == "CUSTOMER_DP" for r in rep_json["data"])

    pdf_comm = client.get(
        "/api/reports/pdf/tax/commercial",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31"},
        headers=headers,
    )
    assert pdf_comm.status_code == 200, pdf_comm.text
    assert pdf_comm.headers["content-type"] == "application/pdf"

    pdf_rec = client.get(
        "/api/reports/pdf/tax/reconciliation",
        params={"start_date": "2026-10-01", "end_date": "2026-10-31"},
        headers=headers,
    )
    assert pdf_rec.status_code == 200, pdf_rec.text
    assert pdf_rec.headers["content-type"] == "application/pdf"
