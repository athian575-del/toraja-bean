import json
import os
import sqlite3
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.customer_dp_api import router as customer_dp_router
from routes.sales_api import router as sales_router


def _build_empty_ddl_db(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database() tanpa _seed_data(), dengan COA & master sintetik."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute(
        "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "wave3d-empty-ddl"),
    )

    # Branch tunggal
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (10001, 'BR-SYN-01', 'Cabang Sintetik', 1)"
    )

    # Kategori COA sintetik
    categories = [
        (1, "CAT-AST", "Aset Sintetik", "D", "BS", 1),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS", 2),
        (3, "CAT-EQT", "Ekuitas Sintetik", "K", "BS", 3),
        (4, "CAT-REV", "Pendapatan Sintetik", "K", "PL", 4),
        (5, "CAT-EXP", "Beban Sintetik", "D", "PL", 5),
    ]
    conn.executemany(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (?, ?, ?, ?, ?, ?, 1, 10001)",
        categories,
    )

    # COA sintetik non-konvensional
    coas = [
        ("AR-SYN-01", "Piutang Sintetik", 1, "ROLE_RECEIVABLE_TRADE"),
        ("BNK-SYN-01", "Bank Sintetik", 1, "ROLE_BANK_ACCOUNT"),
        ("CAS-SYN-01", "Kas Sintetik", 1, "ROLE_CASH_PHYSICAL"),
        ("WHT-SYN-01", "PPh 23 Dibayar Dimuka Sintetik", 1, "ROLE_TAX_PREPAID"),
        ("DP-CUST-SYN", "Uang Muka Pelanggan Sintetik", 2, None),
        ("PPN-OUT-SYN", "PPN Keluaran Sintetik", 2, None),
        ("PB1-SYN-01", "Utang PB1 Sintetik", 2, None),
        ("EQT-SYN-01", "Ekuitas Sintetik", 3, None),
        ("REV-SYN-01", "Pendapatan Utama Sintetik", 4, None),
        ("OTH-REV-SYN", "Pendapatan Lain Sintetik", 4, None),
        ("WHT-FIN-SYN", "Beban PPh Final Sintetik", 5, None),
    ]
    for kode, nama, cat_id, anchor_1 in coas:
        conn.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cat_id, anchor_1),
        )

    # Rekening bank & metode pembayaran sintetik
    conn.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BA-SYN-01', 'Bank Sintetik', '999000111', 'PT Sintetik', 'BNK-SYN-01', 1, 10001)"
    )
    conn.executemany(
        "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, ?)",
        [
            ("TRANSFER", "Transfer Bank Sintetik", "", 0),
            ("TUNAI", "Tunai Sintetik", "CAS-SYN-01", 0),
            ("CASH", "Cash Sintetik", "CAS-SYN-01", 0),
        ],
    )

    # Master jenis pajak & tarif sintetik
    conn.executemany(
        "INSERT INTO tax_jenis(kode, label, requires_pkp, is_active, default_coa_kode) VALUES (?, ?, ?, 1, ?)",
        [
            ("PPN", "PPN Sintetik", 1, None),
            ("PB1", "PB1 Sintetik", 0, "PB1-SYN-01"),
            ("PPH", "PPh Sintetik", 0, None),
        ],
    )
    conn.executemany(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES (?, ?, ?, ?, ?, '2020-01-01', 1, 10001)",
        [
            ("SYN-PPN-11", "PPN 11% Sintetik", "PPN", 1100, None),
            ("SYN-PB1-10", "PB1 10% Sintetik", "PB1", 1000, "PB1-SYN-01"),
        ],
    )

    # Settings dinamis (tanpa hardcode akun/versi)
    settings = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("mata_uang_dasar", "IDR"),
        ("inv_enabled", "0"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2020-01-01"),
        ("npwp_customer_required", "0"),
        ("akun_piutang", "AR-SYN-01"),
        ("akun_pendapatan_utama", "REV-SYN-01"),
        ("akun_ppn_keluaran", "PPN-OUT-SYN"),
        ("akun_uang_muka_customer", "DP-CUST-SYN"),
        ("akun_kas", "CAS-SYN-01"),
        ("akun_pph_dibayar_dimuka", "WHT-SYN-01"),
        ("akun_beban_pph_final_konstruksi", "WHT-FIN-SYN"),
        ("akun_pendapatan_lain", "OTH-REV-SYN"),
    ]
    conn.executemany("INSERT INTO settings(key, value) VALUES (?, ?)", settings)

    # Numbering rules non-default agar lolos validate_prefix_is_configured
    rules = [
        ("sales_invoice", "Sales Invoice Sintetik", "XSI", 4, "monthly", "sales_invoices", "kode"),
        ("payment", "Payment Sintetik", "XPAY", 4, "monthly", "journal_header", "kode"),
        ("customer_dp", "Customer DP Sintetik", "XDP", 4, "monthly", "payment_in_header", "kode"),
        ("journal", "Journal Sintetik", "XJRN", 4, "monthly", "journal_header", "kode"),
    ]
    conn.executemany(
        "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
        rules,
    )

    # Customers sintetik
    customers = [
        ("CUST-NO-NPWP", "Pelanggan Tanpa NPWP", ""),
        ("CUST-ZERO-NPWP", "Pelanggan NPWP Dummy Nol", "000000000000000"),
        ("CUST-VALID-NPWP", "Pelanggan NPWP Valid", "1234567890123456"),
    ]
    conn.executemany(
        "INSERT INTO customers(kode, nama, npwp, is_active, branch_id) VALUES (?, ?, ?, 1, 10001)",
        customers,
    )

    conn.commit()
    conn.close()


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db_path = str(tmp_path / "wave3d_empty_ddl.db")
    _build_empty_ddl_db(db_path)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(sales_router)
    app.include_router(customer_dp_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "auditor_wave3d",
        "role": "owner",
        "id": 1,
    }

    client = TestClient(app)
    try:
        yield client, db_path
    finally:
        invalidate_schema_cache()


def _query_all(db_path: str, sql: str, params: tuple = ()) -> list[dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def _query_one(db_path: str, sql: str, params: tuple = ()) -> dict | None:
    rows = _query_all(db_path, sql, params)
    return rows[0] if rows else None


def _assert_all_journals_balanced(db_path: str) -> None:
    headers = _query_all(db_path, "SELECT kode FROM journal_header")
    assert len(headers) > 0
    for h in headers:
        agg = _query_one(
            db_path,
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode = ?",
            (h["kode"],),
        )
        assert agg is not None
        assert agg["dr"] > 0
        assert agg["dr"] == agg["cr"], f"Jurnal {h['kode']} tidak seimbang: Dr={agg['dr']} Cr={agg['cr']}"


def test_sales_invoice_foreign_currency_fail_closed(env):
    client, db_path = env

    invalid_cases = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for ccy, kurs in invalid_cases:
        resp = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-10",
                "customer_kode": "CUST-VALID-NPWP",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "lines": [
                    {
                        "coa_kode": "REV-SYN-01",
                        "nominal": "1000000",
                        "nominal_diskon": "0",
                        "taxes": [],
                        "keterangan": f"Uji valas {ccy}/{kurs}",
                    }
                ],
            },
        )
        assert resp.status_code == 400, f"Seharusnya HTTP 400 untuk {ccy}/{kurs}, dapat {resp.status_code}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM sales_invoices")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0

    for kurs_ok in ("1", "1.00", "1.0000"):
        resp = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-10",
                "customer_kode": "CUST-VALID-NPWP",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "lines": [
                    {
                        "coa_kode": "REV-SYN-01",
                        "nominal": "500000",
                        "nominal_diskon": "0",
                        "taxes": [],
                        "keterangan": f"Faktur IDR kurs {kurs_ok}",
                    }
                ],
            },
        )
        assert resp.status_code == 200, f"Gagal untuk IDR/{kurs_ok}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM sales_invoices")["cnt"] == 3
    _assert_all_journals_balanced(db_path)


def test_payment_in_foreign_currency_fail_closed(env):
    client, db_path = env

    inv_resp = client.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": "2026-11-10",
            "customer_kode": "CUST-VALID-NPWP",
            "mata_uang_kode": "IDR",
            "kurs": "1.00",
            "lines": [
                {
                    "coa_kode": "REV-SYN-01",
                    "nominal": "3000000",
                    "nominal_diskon": "0",
                    "taxes": [],
                }
            ],
        },
    )
    assert inv_resp.status_code == 200, inv_resp.text
    inv_kode = inv_resp.json()["kode"]
    jnl_before = _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"]

    invalid_cases = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for ccy, kurs in invalid_cases:
        resp = client.post(
            "/api/sales/payments-in",
            json={
                "customer_kode": "CUST-VALID-NPWP",
                "tanggal": "2026-11-11",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "nominal_total": "1000000",
                "lines": [
                    {
                        "invoice_kode": inv_kode,
                        "nominal_alokasi": "1000000",
                    }
                ],
            },
        )
        assert resp.status_code == 400, f"Seharusnya HTTP 400 untuk {ccy}/{kurs}, dapat {resp.status_code}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == jnl_before

    for kurs_ok in ("1", "1.00", "1.0000"):
        resp = client.post(
            "/api/sales/payments-in",
            json={
                "customer_kode": "CUST-VALID-NPWP",
                "tanggal": "2026-11-11",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "nominal_total": "1000000",
                "lines": [
                    {
                        "invoice_kode": inv_kode,
                        "nominal_alokasi": "1000000",
                    }
                ],
            },
        )
        assert resp.status_code == 200, f"Gagal pelunasan IDR/{kurs_ok}: {resp.text}"

    inv_row = _query_one(db_path, "SELECT status FROM sales_invoices WHERE kode = ?", (inv_kode,))
    assert inv_row["status"] == "LUNAS"
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 3
    _assert_all_journals_balanced(db_path)


def test_sales_invoice_npwp_required_when_pkp_and_ppn_applied(env):
    client, db_path = env

    for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
        # Dengan PPN -> wajib ditolak HTTP 400 tanpa mutasi DB
        resp_ppn = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-12",
                "customer_kode": bad_cust,
                "mata_uang_kode": "IDR",
                "kurs": "1.00",
                "lines": [
                    {
                        "coa_kode": "REV-SYN-01",
                        "nominal": "1000000",
                        "nominal_diskon": "0",
                        "taxes": ["SYN-PPN-11"],
                    }
                ],
            },
        )
        assert resp_ppn.status_code == 400, f"Faktur PPN untuk {bad_cust} harus ditolak: {resp_ppn.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM sales_invoices")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM tax_ledger_entries")["cnt"] == 0

    # Tanpa PPN (tanpa pajak & hanya PB1) -> tetap lolos HTTP 200 meski NPWP kosong/dummy
    for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
        resp_no_tax = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-12",
                "customer_kode": bad_cust,
                "lines": [{"coa_kode": "REV-SYN-01", "nominal": "500000", "taxes": []}],
            },
        )
        assert resp_no_tax.status_code == 200, resp_no_tax.text

        resp_pb1 = client.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-11-12",
                "customer_kode": bad_cust,
                "lines": [{"coa_kode": "REV-SYN-01", "nominal": "500000", "taxes": ["SYN-PB1-10"]}],
            },
        )
        assert resp_pb1.status_code == 200, resp_pb1.text

    # Customer NPWP valid dengan PPN -> lolos HTTP 200, jurnal seimbang, tax_ledger PPN tercatat
    resp_ok = client.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": "2026-11-12",
            "customer_kode": "CUST-VALID-NPWP",
            "lines": [{"coa_kode": "REV-SYN-01", "nominal": "2000000", "taxes": ["SYN-PPN-11"]}],
        },
    )
    assert resp_ok.status_code == 200, resp_ok.text
    inv_kode = resp_ok.json()["kode"]

    tle = _query_one(
        db_path,
        "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND tax_jenis_kode = 'PPN'",
        (inv_kode,),
    )
    assert tle is not None
    assert tle["dpp_sen"] == 200_000_000
    assert tle["tax_nominal_sen"] == 22_000_000
    assert tle["npwp_saat_transaksi"] == "1234567890123456"
    _assert_all_journals_balanced(db_path)


def test_customer_dp_npwp_required_when_pkp_and_ppn_applied(env):
    client, db_path = env

    # 1. Jalur langsung (is_draft=False) dan jalur draf (is_draft=True) dengan PPN (ppn_sen > 0)
    #    harus ditolak HTTP 400 untuk customer NPWP kosong / dummy
    for bad_cust in ("CUST-NO-NPWP", "CUST-ZERO-NPWP"):
        for is_draft in (False, True):
            resp = client.post(
                "/api/sales/down-payments",
                json={
                    "customer_kode": bad_cust,
                    "tanggal": "2026-11-12",
                    "payment_method_kode": "TRANSFER",
                    "bank_account_kode": "BA-SYN-01",
                    "nominal_total": "1110000",
                    "dpp": "1000000",
                    "is_draft": is_draft,
                },
            )
            assert resp.status_code == 400, (
                f"DP PPN (is_draft={is_draft}) untuk {bad_cust} wajib ditolak HTTP 400, "
                f"dapat {resp.status_code}: {resp.text}"
            )

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM tax_ledger_entries")["cnt"] == 0

    # 2. Jalur konfirmasi/posting draf DP (/post) atas draf DP ber-PPN milik customer tanpa/dummy NPWP
    #    (mensimulasikan draf pre-existing atau NPWP dihapus sebelum pengesahan)
    conn = sqlite3.connect(db_path)
    for idx, bad_cust in enumerate(("CUST-NO-NPWP", "CUST-ZERO-NPWP"), start=1):
        draft_kode = f"XDP-2611-900{idx}"
        conn.execute(
            "INSERT INTO payment_in_header"
            "(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, "
            " mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, "
            " journal_kode, status, branch_id, anchor_1, anchor_2, link_02, created_by) "
            "VALUES (?, '2026-11-12', ?, 'TRANSFER', 'BA-SYN-01', 'IDR', '1.00', 111000000, "
            " 'Draft DP PPN', '', NULL, 'DRAFT', 10001, 'DP', 'WAITING_PAYMENT', ?, 'auditor')",
            (
                draft_kode,
                bad_cust,
                json.dumps({"dpp_sen": 100_000_000, "ppn_sen": 11_000_000, "is_draft": True}),
            ),
        )
        conn.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, keterangan, branch_id) "
            "VALUES (?, 1, NULL, 111000000, 'DP_REQUEST', 10001)",
            (draft_kode,),
        )
    conn.commit()
    conn.close()

    for idx in (1, 2):
        draft_kode = f"XDP-2611-900{idx}"
        resp_post = client.post(
            f"/api/sales/down-payments/{draft_kode}/post",
            json={"tanggal": "2026-11-12"},
        )
        assert resp_post.status_code == 400, (
            f"Posting draf DP PPN {draft_kode} wajib ditolak HTTP 400, dapat {resp_post.status_code}: {resp_post.text}"
        )
        hdr = _query_one(db_path, "SELECT status, journal_kode FROM payment_in_header WHERE kode = ?", (draft_kode,))
        assert hdr["status"] == "DRAFT"
        assert hdr["journal_kode"] is None

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM tax_ledger_entries")["cnt"] == 0

    # 3. DP TANPA PPN (ppn_sen == 0 -> dpp == nominal_total) untuk customer tanpa NPWP -> LOLOS HTTP 200
    resp_no_ppn_direct = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-NO-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "1000000",
            "dpp": "1000000",
            "is_draft": False,
        },
    )
    assert resp_no_ppn_direct.status_code == 200, resp_no_ppn_direct.text

    resp_no_ppn_draft = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-NO-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "1000000",
            "dpp": "1000000",
            "is_draft": True,
        },
    )
    assert resp_no_ppn_draft.status_code == 200, resp_no_ppn_draft.text
    draft_no_ppn_kode = resp_no_ppn_draft.json()["kode"]

    resp_no_ppn_post = client.post(
        f"/api/sales/down-payments/{draft_no_ppn_kode}/post",
        json={"tanggal": "2026-11-12"},
    )
    assert resp_no_ppn_post.status_code == 200, resp_no_ppn_post.text

    # 4. Customer NPWP valid + DP ber-PPN (+ potongan PPh 23) -> LOLOS HTTP 200, jurnal zero-sum
    resp_valid_direct = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-VALID-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "11100000",
            "dpp": "10000000",
            "potongan_pph": "200000",
            "pph_jenis": "PPH_23",
            "is_draft": False,
        },
    )
    assert resp_valid_direct.status_code == 200, resp_valid_direct.text
    jnl_kode = resp_valid_direct.json()["journal_kode"]

    jnl_lines = _query_all(
        db_path,
        "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode = ?",
        (jnl_kode,),
    )
    by_coa = {r["coa_kode"]: (r["debit"], r["kredit"]) for r in jnl_lines}
    assert by_coa["BNK-SYN-01"] == (1_090_000_000, 0)  # 11.100.000 - 200.000 = 10.900.000
    assert by_coa["WHT-SYN-01"] == (20_000_000, 0)     # 200.000
    assert by_coa["DP-CUST-SYN"] == (0, 1_000_000_000) # 10.000.000
    assert by_coa["PPN-OUT-SYN"] == (0, 110_000_000)   # 1.100.000
    _assert_all_journals_balanced(db_path)


def test_customer_dp_currency_if_exposed_or_idr_invariant(env):
    client, db_path = env

    invalid_cases = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for ccy, kurs in invalid_cases:
        resp = client.post(
            "/api/sales/down-payments",
            json={
                "customer_kode": "CUST-VALID-NPWP",
                "tanggal": "2026-11-12",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "nominal_total": "1110000",
                "dpp": "1000000",
                "is_draft": False,
            },
        )
        assert resp.status_code == 400, f"DP valas {ccy}/{kurs} wajib ditolak HTTP 400, dapat {resp.status_code}: {resp.text}"

    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM payment_in_header")["cnt"] == 0
    assert _query_one(db_path, "SELECT COUNT(*) AS cnt FROM journal_header")["cnt"] == 0

    resp_ok = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-VALID-NPWP",
            "tanggal": "2026-11-12",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "mata_uang_kode": "IDR",
            "kurs": "1.00",
            "nominal_total": "1110000",
            "dpp": "1000000",
            "is_draft": False,
        },
    )
    assert resp_ok.status_code == 200, resp_ok.text
    dp_kode = resp_ok.json()["kode"]
    hdr = _query_one(
        db_path,
        "SELECT mata_uang_kode, kurs FROM payment_in_header WHERE kode = ?",
        (dp_kode,),
    )
    assert hdr["mata_uang_kode"] == "IDR"
    assert hdr["kurs"] == "1.00"
    _assert_all_journals_balanced(db_path)


def test_anti_regression_sales_and_dp_apply_ppn_offset(env):
    client, db_path = env

    # (a) Terima DP ber-PPN: Total Rp 11.100.000, DPP Rp 10.000.000, PPN Rp 1.100.000
    dp_resp = client.post(
        "/api/sales/down-payments",
        json={
            "customer_kode": "CUST-VALID-NPWP",
            "tanggal": "2026-11-10",
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BA-SYN-01",
            "nominal_total": "11100000",
            "dpp": "10000000",
            "keterangan": "DP Proyek Sintetik",
            "is_draft": False,
        },
    )
    assert dp_resp.status_code == 200, dp_resp.text
    dp_kode = dp_resp.json()["kode"]

    # (b) Terbitkan Sales Invoice ber-PPN: DPP Rp 50.000.000, PPN 11% Rp 5.500.000, Total Rp 55.500.000
    inv_resp = client.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": "2026-11-15",
            "customer_kode": "CUST-VALID-NPWP",
            "mata_uang_kode": "IDR",
            "kurs": "1.00",
            "lines": [
                {
                    "coa_kode": "REV-SYN-01",
                    "nominal": "50000000",
                    "nominal_diskon": "0",
                    "taxes": ["SYN-PPN-11"],
                    "keterangan": "Penjualan Sintetik",
                }
            ],
        },
    )
    assert inv_resp.status_code == 200, inv_resp.text
    inv_kode = inv_resp.json()["kode"]

    # (c) Alokasikan DP ke Sales Invoice via apply_down_payment
    apply_resp = client.post(
        f"/api/sales/down-payments/{dp_kode}/apply",
        json={
            "dp_kode": dp_kode,
            "invoice_kode": inv_kode,
            "nominal_alokasi": "11100000",
            "tanggal": "2026-11-15",
        },
    )
    assert apply_resp.status_code == 200, apply_resp.text

    # Saldo netto akun PPN Keluaran di GL == tepat Rp 5.500.000 (550.000.000 sen)
    ppn_gl = _query_one(
        db_path,
        "SELECT COALESCE(SUM(kredit) - SUM(debit), 0) AS net_kredit "
        "FROM journal_lines WHERE coa_kode = 'PPN-OUT-SYN'",
    )
    assert ppn_gl["net_kredit"] == 550_000_000

    # Saldo netto subledger pajak PPN == tepat Rp 5.500.000 (550.000.000 sen)
    ppn_tle = _query_one(
        db_path,
        "SELECT COALESCE(SUM(tax_nominal_sen), 0) AS net_tax "
        "FROM tax_ledger_entries WHERE tax_jenis_kode = 'PPN'",
    )
    assert ppn_tle["net_tax"] == 550_000_000

    # Liabilitas DP bersih ke 0 sen setelah dialokasikan penuh
    dp_gl = _query_one(
        db_path,
        "SELECT COALESCE(SUM(kredit) - SUM(debit), 0) AS net_kredit "
        "FROM journal_lines WHERE coa_kode = 'DP-CUST-SYN'",
    )
    assert dp_gl["net_kredit"] == 0

    _assert_all_journals_balanced(db_path)
