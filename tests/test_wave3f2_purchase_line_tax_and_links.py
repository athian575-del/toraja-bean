import sqlite3
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.purchase_api import router as purchase_router


def _setup_empty_ddl_with_synthetic_masters(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database tanpa _seed_data, lalu isi master sintetik."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    _create_database(conn)

    # Branch HQ sintetik
    conn.execute(
        "INSERT INTO branches (branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (10001, "BR-SYN", "Cabang Sintetik Utama", "Jl. Sintetik No. 1", "021-0001"),
    )

    # Settings dinamis (tanpa _seed_data)
    settings_rows = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("mata_uang_dasar", "IDR"),
        ("inv_enabled", "0"),
        ("npwp_vendor_required", "0"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2020-01-01"),
        ("akun_hutang", "AP-SYN-01"),
        ("akun_ppn_masukan", "PPN-IN-SYN"),
    ]
    for k, v in settings_rows:
        conn.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    # User & Module Registry
    conn.execute(
        "INSERT INTO users (id, username, nama, role, is_active, branch_id) VALUES (?, ?, ?, ?, 1, ?)",
        (1, "staf_pur_sintetik", "Staf Pembelian Sintetik", "admin", 10001),
    )
    conn.execute(
        "INSERT INTO module_registry (module_key, label, is_active, branch_id) VALUES ('purchase', 'Purchase', 1, 10001)"
    )

    # Numbering rules sintetik (non-konvensional)
    numbering_rows = [
        ("purchase_invoice", "Faktur Pembelian Sintetik", "PISYN", 3, "monthly", "purchase_invoices", "kode"),
        ("payment", "Pembayaran Sintetik", "PAYSYN", 3, "monthly", "payment_out_header", "kode"),
        ("journal", "Jurnal Sintetik", "JRSYN", 3, "monthly", "journal_header", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in numbering_rows:
        conn.execute(
            """
            INSERT INTO numbering_rules (
                entity_name, label, prefix, sequence_padding, period_type,
                table_name, column_name, current_sequence, last_period, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, '', 1)
            """,
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    # COA Categories & Accounts sintetik
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (1, 'CAT-SYN-EXP', 'Beban Sintetik', 'D', 'PL', 10001)"
    )
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (2, 'CAT-SYN-AST', 'Aset Lancar Sintetik', 'D', 'BS', 10001)"
    )
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (3, 'CAT-SYN-LIA', 'Liabilitas Sintetik', 'K', 'BS', 10001)"
    )
    coa_rows = [
        (1, "EXP-SYN-01", "Beban Pembelian Sintetik", 1, None),
        (2, "PPN-IN-SYN", "PPN Masukan Sintetik", 2, None),
        (3, "AP-SYN-01", "Hutang Dagang Sintetik", 3, None),
        (4, "PPH-LIA-SYN", "Utang PPh 23 Sintetik", 3, None),
        (5, "BNK-SYN-01", "Bank Sintetik Satu", 2, None),
        (6, "BNK-SYN-02", "Bank Sintetik Dua", 2, None),
        (7, "CAS-SYN-01", "Kas Fisik Sintetik", 2, "ROLE_CASH_PHYSICAL"),
    ]
    for cid, ckode, cnama, cat_id, anchor1 in coa_rows:
        conn.execute(
            "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, anchor_1, branch_id) VALUES (?, ?, ?, ?, NULL, 1, 1, ?, 10001)",
            (cid, ckode, cnama, cat_id, anchor1),
        )

    # Pajak sintetik (PPN-A, PPN-B, PPH-23, PB1)
    conn.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PPN', 'PPN Sintetik', 1, 1, NULL)"
    )
    conn.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PPH', 'PPh Sintetik', 0, 1, 'PPH-LIA-SYN')"
    )
    conn.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PB1', 'PB1 Sintetik', 0, 1, NULL)"
    )
    tax_rate_rows = [
        ("SYN-PPN-A", "PPN Sintetik A 11%", "PPN", 1100, None),
        ("SYN-PPN-B", "PPN Sintetik B 12%", "PPN", 1200, None),
        ("SYN-PPH-23", "PPh 23 Sintetik 2%", "PPH", 200, "PPH-LIA-SYN"),
        ("SYN-PB1", "PB1 Sintetik 10%", "PB1", 1000, None),
    ]
    for tk, tnama, tjenis, tbp, tcoa in tax_rate_rows:
        conn.execute(
            "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) VALUES (?, ?, ?, ?, ?, '2020-01-01', 1, 10001)",
            (tk, tnama, tjenis, tbp, tcoa),
        )

    # Payment methods sintetik (non-konvensional)
    pm_rows = [
        ("PM-BANK-SYN", "Metode Bank Bebas Rekening", 1, "", "", 0, None),
        ("PM-BANK-COA", "Metode Bank Terikat COA", 1, "BNK-SYN-01", "", 0, None),
        ("PM-CASH-SYN", "Metode Kas Fisik Sintetik", 1, "CAS-SYN-01", "", 0, None),
        ("PM-NC-SYN", "Metode Non-Tunai Sintetik", 1, "", "", 1, None),
        ("PM-INACT-SYN", "Metode Nonaktif Sintetik", 0, "", "", 0, None),
    ]
    for pk, plbl, pact, pdeb, pkred, pnc, pdef in pm_rows:
        conn.execute(
            """
            INSERT INTO payment_methods (
                kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (pk, plbl, pact, pdeb, pkred, pnc, pdef),
        )

    # Bank accounts sintetik (multi-bank)
    conn.execute(
        "INSERT INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES (1, 'BA-SYN-01', 'Bank Sintetik Satu', '1110001', 'PT Sintetik', 'BNK-SYN-01', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES (2, 'BA-SYN-02', 'Bank Sintetik Dua', '2220002', 'PT Sintetik', 'BNK-SYN-02', 1, 10001)"
    )

    # Vendor & Item sintetik
    conn.execute(
        "INSERT INTO vendors (kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-SYN-01', 'Vendor Sintetik PKP', 1, 1, 10001)"
    )
    conn.execute(
        "INSERT INTO inv_categories (kode, nama, coa_hpp_kode, is_active, branch_id) VALUES ('ICAT-SYN', 'Kategori Sintetik', 'EXP-SYN-01', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES ('ITM-SYN-01', 'Item Sintetik', 'FISIK', 'ICAT-SYN', 'PCS', 1, 10001)"
    )

    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()


@pytest.fixture()
def pur_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3f2_synthetic.db"
    _setup_empty_ddl_with_synthetic_masters(str(db_file))

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(purchase_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "staf_pur_sintetik",
        "role": "admin",
        "branch_id": 10001,
    }
    client = TestClient(app, raise_server_exceptions=False)
    try:
        yield client, str(db_file)
    finally:
        invalidate_schema_cache()


def _insert_staging_bank_stmt(index_id: str, account_id: int, nominal_sen: int, tanggal: str = "2026-10-10") -> None:
    with db() as c:
        c.execute(
            """
            INSERT INTO bank_statements (
                index_id, account_id, tanggal, keterangan, nominal, arah,
                saldo_setelah, status, periode, branch_id
            ) VALUES (?, ?, ?, ?, ?, 'DB', ?, 'STAGING', ?, 10001)
            """,
            (index_id, account_id, tanggal, f"Mutasi {index_id}", nominal_sen, 100_000_000, tanggal[:7]),
        )


def _base_line(nominal: str = "500000.00", nominal_diskon: str = "0.00", taxes=None) -> dict:
    return {
        "coa_kode": "EXP-SYN-01",
        "nominal": nominal,
        "nominal_diskon": nominal_diskon,
        "taxes": taxes if taxes is not None else [],
        "keterangan": "Baris Uji Sintetik",
        "inv_item_kode": "ITM-SYN-01",
        "qty": 1.0,
        "satuan": "PCS",
    }


def _invoice_payload(lines, no_invoice: str = "", tanggal: str = "2026-10-10") -> dict:
    return {
        "no_invoice": no_invoice,
        "tanggal": tanggal,
        "tanggal_jatuh": tanggal,
        "vendor_kode": "VND-SYN-01",
        "keterangan": "Faktur Uji Sintetik",
        "lines": lines,
    }


def _instant_cash_payload(
    lines,
    ref_bank_index: str,
    payment_method_kode: str = "PM-BANK-SYN",
    no_invoice: str = "",
    tanggal: str = "2026-10-10",
) -> dict:
    return {
        "no_invoice": no_invoice,
        "tanggal": tanggal,
        "tanggal_jatuh": tanggal,
        "tanggal_bayar": tanggal,
        "vendor_kode": "VND-SYN-01",
        "payment_method_kode": payment_method_kode,
        "ref_bank_index": ref_bank_index,
        "keterangan": "Instant Cash Uji Sintetik",
        "lines": lines,
    }


def test_purchase_rejects_zero_nominal_and_full_discount_in_multiline(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-ZERO-1", 1, 50_000_000)
    _insert_staging_bank_stmt("BS-FULL-DISC", 1, 50_000_000)
    _insert_staging_bank_stmt("BS-VALID-PARTIAL", 1, 57_500_000)

    with db() as c:
        inv_before = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()

    # 1. nominal = 0 di baris 2 (create_invoice & create_instant_cash)
    lines_zero = [_base_line("500000.00"), _base_line("0.00")]
    r_inv_zero = client.post("/api/purchase/invoices", json=_invoice_payload(lines_zero))
    assert r_inv_zero.status_code in (400, 422), r_inv_zero.text

    r_ic_zero = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload(lines_zero, "BS-ZERO-1"),
    )
    assert r_ic_zero.status_code in (400, 422), r_ic_zero.text

    # 2. nominal = 100.000, nominal_diskon = 100.000 (net_sen = 0) di baris 2
    lines_full_disc = [_base_line("500000.00"), _base_line("100000.00", "100000.00")]
    r_inv_disc = client.post("/api/purchase/invoices", json=_invoice_payload(lines_full_disc))
    assert r_inv_disc.status_code in (400, 422), r_inv_disc.text

    r_ic_disc = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload(lines_full_disc, "BS-FULL-DISC"),
    )
    assert r_ic_disc.status_code in (400, 422), r_ic_disc.text

    with db() as c:
        inv_after_fail = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()
        bs1 = c.execute("SELECT status FROM bank_statements WHERE index_id='BS-ZERO-1'").fetchone()["status"]
        bs2 = c.execute("SELECT status FROM bank_statements WHERE index_id='BS-FULL-DISC'").fetchone()["status"]
    assert inv_after_fail == inv_before
    assert bs1 == "STAGING"
    assert bs2 == "STAGING"

    # 3. nominal = 100.000, nominal_diskon = 25.000 (net_sen = 75.000 > 0) -> LOLOS HTTP 200
    lines_valid = [_base_line("500000.00"), _base_line("100000.00", "25000.00")]
    r_inv_ok = client.post("/api/purchase/invoices", json=_invoice_payload(lines_valid))
    assert r_inv_ok.status_code == 200, r_inv_ok.text
    inv_kode_1 = r_inv_ok.json()["kode"]

    r_ic_ok = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload(lines_valid, "BS-VALID-PARTIAL"),
    )
    assert r_ic_ok.status_code == 200, r_ic_ok.text
    inv_kode_2 = r_ic_ok.json()["inv_kode"]

    with db() as c:
        for ik in (inv_kode_1, inv_kode_2):
            inv_row = c.execute("SELECT total, total_before_tax, journal_kode FROM purchase_invoices WHERE kode=?", (ik,)).fetchone()
            assert inv_row["total_before_tax"] == 57_500_000
            assert inv_row["total"] == 57_500_000
            sums = c.execute(
                "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k FROM journal_lines WHERE header_kode=?",
                (inv_row["journal_kode"],),
            ).fetchone()
            assert sums["d"] == sums["k"] == 57_500_000


def test_purchase_rejects_duplicate_tax_codes_and_multiple_ppn_per_line(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-DUP-TAX", 1, 11_100_000)
    _insert_staging_bank_stmt("BS-TWO-PPN", 1, 12_300_000)
    _insert_staging_bank_stmt("BS-VALID-TAX", 1, 10_900_000)

    with db() as c:
        inv_before = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()

    # 1. Duplikasi kode pajak (persis maupun beda spasi/casing) -> HTTP 400 (bukan 409/500)
    for dup_list in (["SYN-PPN-A", "SYN-PPN-A"], ["SYN-PPN-A", " syn-ppn-a "]):
        lines_dup = [_base_line("100000.00", taxes=dup_list)]
        ri = client.post("/api/purchase/invoices", json=_invoice_payload(lines_dup))
        assert ri.status_code == 400, f"create_invoice dup {dup_list} expected 400, got {ri.status_code}: {ri.text}"

        ric = client.post("/api/purchase/instant-cash", json=_instant_cash_payload(lines_dup, "BS-DUP-TAX"))
        assert ric.status_code == 400, f"instant_cash dup {dup_list} expected 400, got {ric.status_code}: {ric.text}"

    # 2. Dua tarif bertipe PPN pada satu baris yang sama -> HTTP 400
    lines_two_ppn = [_base_line("100000.00", taxes=["SYN-PPN-A", "SYN-PPN-B"])]
    ri2 = client.post("/api/purchase/invoices", json=_invoice_payload(lines_two_ppn))
    assert ri2.status_code == 400, ri2.text

    ric2 = client.post("/api/purchase/instant-cash", json=_instant_cash_payload(lines_two_ppn, "BS-TWO-PPN"))
    assert ric2.status_code == 400, ric2.text

    with db() as c:
        inv_after_fail = c.execute("SELECT COUNT(*) FROM purchase_invoices").scalar()
    assert inv_after_fail == inv_before

    # 3. Kombinasi multi-pajak SAH (PPN + PPh 23) -> LOLOS HTTP 200
    lines_ok = [_base_line("100000.00", taxes=["SYN-PPN-A", "SYN-PPH-23"])]
    ri_ok = client.post("/api/purchase/invoices", json=_invoice_payload(lines_ok))
    assert ri_ok.status_code == 200, ri_ok.text
    inv_1 = ri_ok.json()["kode"]

    ric_ok = client.post("/api/purchase/instant-cash", json=_instant_cash_payload(lines_ok, "BS-VALID-TAX"))
    assert ric_ok.status_code == 200, ric_ok.text
    inv_2 = ric_ok.json()["inv_kode"]

    with db() as c:
        for ik in (inv_1, inv_2):
            inv_row = c.execute("SELECT total, journal_kode FROM purchase_invoices WHERE kode=?", (ik,)).fetchone()
            assert inv_row["total"] == 10_900_000
            tax_rows = c.execute(
                "SELECT tax_rate_kode, tax_nominal FROM purchase_invoice_line_taxes WHERE invoice_kode=? ORDER BY tax_rate_kode",
                (ik,),
            ).fetchall()
            assert [(r["tax_rate_kode"], r["tax_nominal"]) for r in tax_rows] == [
                ("SYN-PPH-23", 200_000),
                ("SYN-PPN-A", 1_100_000),
            ]
            sums = c.execute(
                "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k FROM journal_lines WHERE header_kode=?",
                (inv_row["journal_kode"],),
            ).fetchone()
            assert sums["d"] == sums["k"] == 11_100_000


def test_create_invoice_hutang_description_uses_generated_inv_kode(pur_env):
    client, _ = pur_env
    res = client.post(
        "/api/purchase/invoices",
        json=_invoice_payload([_base_line("250000.00")], no_invoice=""),
    )
    assert res.status_code == 200, res.text
    inv_kode = res.json()["kode"]
    assert inv_kode.startswith("PISYN-")

    with db() as c:
        inv_row = c.execute("SELECT journal_kode FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()
        ap_line = c.execute(
            "SELECT keterangan, kredit FROM journal_lines WHERE header_kode=? AND coa_kode='AP-SYN-01' AND kredit > 0",
            (inv_row["journal_kode"],),
        ).fetchone()
    assert ap_line is not None
    assert ap_line["keterangan"] == f"Hutang: {inv_kode}"


def test_void_payment_out_clears_orphan_purchase_invoice_link_01(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-SYN-VOID", 1, 30_000_000)

    r_ic = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("300000.00")], "BS-SYN-VOID", payment_method_kode="PM-BANK-SYN"),
    )
    assert r_ic.status_code == 200, r_ic.text
    inv_kode = r_ic.json()["inv_kode"]
    pay_kode = r_ic.json()["pay_kode"]

    with db() as c:
        link_before = c.execute("SELECT link_01 FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()["link_01"]
    assert link_before == pay_kode

    r_void = client.delete(f"/api/purchase/payments-out/{pay_kode}")
    assert r_void.status_code == 200, r_void.text

    with db() as c:
        pay_st = c.execute("SELECT status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()["status"]
        inv_after = c.execute("SELECT status, link_01 FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()
        bs_after = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-SYN-VOID'").fetchone()

    assert pay_st == "VOID"
    assert inv_after["status"] == "OUTSTANDING"
    assert inv_after["link_01"] is None
    assert bs_after["status"] == "STAGING"
    assert bs_after["ref_module"] == ""
    assert bs_after["ref_kode"] == ""


def test_instant_cash_payment_method_data_blind_bank_guard(pur_env):
    client, _ = pur_env
    _insert_staging_bank_stmt("BS-GUARD-1", 1, 20_000_000)
    _insert_staging_bank_stmt("BS-GUARD-2", 2, 20_000_000)

    bad_methods = ["PM-TIDAK-ADA", "PM-INACT-SYN", "PM-NC-SYN", "PM-CASH-SYN"]
    for pm_kode in bad_methods:
        for bs_idx in ("BS-GUARD-1", "BS-GUARD-2"):
            r = client.post(
                "/api/purchase/instant-cash",
                json=_instant_cash_payload([_base_line("200000.00")], bs_idx, payment_method_kode=pm_kode),
            )
            assert r.status_code == 400, f"{pm_kode} + {bs_idx} expected 400, got {r.status_code}: {r.text}"

    with db() as c:
        assert c.execute("SELECT status FROM bank_statements WHERE index_id='BS-GUARD-1'").fetchone()["status"] == "STAGING"
        assert c.execute("SELECT status FROM bank_statements WHERE index_id='BS-GUARD-2'").fetchone()["status"] == "STAGING"

    # Multi-bank dengan PM-BANK-SYN (default COA kosong) untuk BA-SYN-01 dan BA-SYN-02
    r_b1 = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("200000.00")], "BS-GUARD-1", payment_method_kode="PM-BANK-SYN"),
    )
    assert r_b1.status_code == 200, r_b1.text

    r_b2 = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("200000.00")], "BS-GUARD-2", payment_method_kode="PM-BANK-SYN"),
    )
    assert r_b2.status_code == 200, r_b2.text

    # Metode bank terikat COA bank aktif (PM-BANK-COA -> BNK-SYN-01) tetap lolos HTTP 200
    _insert_staging_bank_stmt("BS-GUARD-3", 1, 20_000_000)
    r_b3 = client.post(
        "/api/purchase/instant-cash",
        json=_instant_cash_payload([_base_line("200000.00")], "BS-GUARD-3", payment_method_kode="PM-BANK-COA"),
    )
    assert r_b3.status_code == 200, r_b3.text
