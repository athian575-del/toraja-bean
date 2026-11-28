import json
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.auth import get_current_user
from core.commercial_tax_settlement_service import (
    create_commercial_settlement,
    void_commercial_settlement,
)
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.direct_sales_api import router as direct_sales_router
from routes.sales_api import router as sales_router


def _build_synthetic_db(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)

    # Synthetic branch (77701) & settings (0 _seed_data)
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (77701, "BR-SYN-77", "Cabang Sintetik 77"),
    )

    # Synthetic COA categories & accounts
    categories = [
        (1, "CAT-AST", "Aset Sintetik", "D", "BS", 1, 77701),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS", 2, 77701),
        (3, "CAT-REV", "Pendapatan Sintetik", "K", "PL", 3, 77701),
        (4, "CAT-EXP", "Beban Sintetik", "D", "PL", 4, 77701),
    ]
    for cid, ckode, cnama, nb, rt, ur, bid in categories:
        adapter.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, urutan, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (cid, ckode, cnama, nb, rt, ur, bid),
        )

    coas = [
        ("X-101", "Kas Sintetik", 1, 1, 0, 1, "ROLE_CASH_PHYSICAL", 77701),
        ("X-102", "Bank Sintetik", 1, 1, 0, 1, "ROLE_BANK_ACCOUNT", 77701),
        ("X-110", "Piutang Sintetik", 1, 1, 0, 1, "ROLE_AR", 77701),
        ("X-130", "Uang Muka PPh 23 Sintetik", 1, 1, 0, 1, "ROLE_TAX_PREPAID", 77701),
        ("X-401", "Pendapatan Usaha Sintetik", 3, 1, 0, 1, None, 77701),
        ("X-501", "Beban PPh Final Konstruksi Sintetik", 4, 1, 0, 1, None, 77701),
        ("X-502", "Beban PPh Final UMKM Sintetik", 4, 1, 0, 1, None, 77701),
    ]
    for kode, nama, cat_id, leaf, contra, active, anchor1, bid in coas:
        adapter.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (kode, nama, cat_id, leaf, contra, active, anchor1, bid),
        )

    settings_rows = [
        ("current_branch_id", "77701"),
        ("head_branch_id", "77701"),
        ("mata_uang_dasar", "IDR"),
        ("entity_legal_type", "BADAN"),
        ("tax_regime", "UMKM_FINAL"),
        ("status_pkp", "0"),
        ("inv_enabled", "0"),
        ("npwp_customer_required", "0"),
        ("akun_kas", "X-101"),
        ("akun_piutang", "X-110"),
        ("akun_pendapatan_utama", "X-401"),
        ("akun_pph_dibayar_dimuka", "X-130"),
        ("akun_beban_pph_final_konstruksi", "X-501"),
        ("akun_beban_pph_final_umkm", "X-502"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    adapter.execute(
        "INSERT INTO tax_jenis (kode, label, requires_pkp, is_active, default_coa_kode) VALUES (?, ?, 0, 1, NULL)",
        ("PPH", "Pajak Penghasilan"),
    )
    tax_rates_rows = [
        ("PPH_FINAL_UMKM", "PPh Final UMKM 0.5%", "PPH", 50, None, "2020-01-01", 1, 77701),
        ("PPH_UMKM_PLAFON_OMZET", "Plafon Omzet UMKM", "PPH", 480000000000, None, "2020-01-01", 1, 77701),
        ("PPH_UMKM_PRIBADI_THRESHOLD", "Threshold OP UMKM", "PPH", 50000000000, None, "2020-01-01", 1, 77701),
    ]
    for kode, nama, jenis, bp, coa_k, mulai, act, bid in tax_rates_rows:
        adapter.execute(
            "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (kode, nama, jenis, bp, coa_k, mulai, act, bid),
        )

    numbering_rows = [
        ("sales_invoice", "Sales Invoice Sintetik", "SYN-SI", 4, "monthly", "sales_invoices", "kode"),
        ("payment", "Payment Sintetik", "SYN-PAY", 4, "monthly", "payment_in_header", "kode"),
        ("tax_settlement", "Tax Settlement Sintetik", "SYN-TS", 4, "monthly", "tax_settlement_header", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in numbering_rows:
        adapter.execute(
            "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    adapter.execute(
        "INSERT INTO customers (kode, nama, is_active, default_coa_kode, branch_id) VALUES (?, ?, 1, ?, ?)",
        ("CLN-SYN-01", "Pelanggan Sintetik 01", "X-401", 77701),
    )
    adapter.execute(
        "INSERT INTO payment_methods (kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, 0)",
        ("TUNAI", "Tunai", "X-101"),
    )
    adapter.execute(
        "INSERT INTO payment_methods (kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, 0)",
        ("TRANSFER", "Transfer", "X-102"),
    )
    adapter.execute(
        "INSERT INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (?, ?, ?, ?, ?, 1, ?)",
        ("BNK-SYN-01", "Bank Sintetik", "99887766", "PT Sintetik", "X-102", 77701),
    )

    adapter.execute(
        "INSERT INTO inv_categories (kode, nama, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES (?, ?, ?, 1, ?)",
        ("CAT-JASA", "Kategori Jasa Sintetik", "X-401", 77701),
    )
    adapter.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
        "VALUES (?, ?, 'JASA', ?, 'PAKET', 1, ?)",
        ("ITEM-JASA-01", "Jasa Konsultasi Sintetik", "CAT-JASA", 77701),
    )

    conn.commit()
    conn.close()


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db_path = tmp_path / "wave4c_zero_contam.db"
    _build_synthetic_db(db_path)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(sales_router)
    app.include_router(direct_sales_router)
    app.dependency_overrides[get_current_user] = lambda: {"username": "tester_wave4c", "id": 1}

    client = TestClient(app)
    yield client
    invalidate_schema_cache()


def _count_rows(table: str) -> int:
    with db() as c:
        return int(c.execute(f"SELECT COUNT(*) AS cnt FROM {table}").fetchone()["cnt"])


def _journal_balance(journal_kode: str) -> tuple[int, int]:
    with db() as c:
        r = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode = ?",
            (journal_kode,),
        ).fetchone()
        return int(r["dr"]), int(r["cr"])


def test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400(env: TestClient):
    for bad_qty in (0, -3):
        # Item JASA
        resp_jasa = env.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-10-10",
                "customer_kode": "CLN-SYN-01",
                "lines": [
                    {
                        "inv_item_kode": "ITEM-JASA-01",
                        "nominal": "1000000",
                        "qty": bad_qty,
                        "keterangan": "Jasa invalid qty",
                    }
                ],
            },
        )
        assert resp_jasa.status_code == 400, f"Expected 400 for JASA qty={bad_qty}, got {resp_jasa.status_code}: {resp_jasa.text}"
        assert "Baris ke-1" in resp_jasa.json()["detail"]

        # Baris non-item (inv_item_kode=None)
        resp_non = env.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-10-10",
                "customer_kode": "CLN-SYN-01",
                "lines": [
                    {
                        "coa_kode": "X-401",
                        "inv_item_kode": None,
                        "nominal": "1000000",
                        "qty": bad_qty,
                        "keterangan": "Non-item invalid qty",
                    }
                ],
            },
        )
        assert resp_non.status_code == 400, f"Expected 400 for non-item qty={bad_qty}, got {resp_non.status_code}: {resp_non.text}"
        assert "Baris ke-1" in resp_non.json()["detail"]

    assert _count_rows("sales_invoices") == 0
    assert _count_rows("sales_invoice_lines") == 0
    assert _count_rows("journal_header") == 0


def test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty(env: TestClient):
    for label, item_kode, qty_val in (
        ("jasa_none", "ITEM-JASA-01", None),
        ("jasa_pos", "ITEM-JASA-01", 2.5),
        ("nonitem_none", None, None),
        ("nonitem_pos", None, 3),
    ):
        resp = env.post(
            "/api/sales/invoices",
            json={
                "no_invoice": "",
                "tanggal": "2026-10-11",
                "customer_kode": "CLN-SYN-01",
                "lines": [
                    {
                        "coa_kode": "" if item_kode else "X-401",
                        "inv_item_kode": item_kode,
                        "nominal": "1500000",
                        "qty": qty_val,
                        "keterangan": f"Tagihan {label}",
                    }
                ],
            },
        )
        assert resp.status_code == 200, f"Failed {label}: {resp.status_code} {resp.text}"
        inv_kode = resp.json()["kode"]
        with db() as c:
            inv = c.execute("SELECT journal_kode, total FROM sales_invoices WHERE kode = ?", (inv_kode,)).fetchone()
            line = c.execute("SELECT qty FROM sales_invoice_lines WHERE header_kode = ? AND id = 1", (inv_kode,)).fetchone()
        assert inv["total"] == 150000000
        assert line["qty"] == qty_val
        dr, cr = _journal_balance(inv["journal_kode"])
        assert dr == cr == 150000000


def test_3_direct_cash_sale_qty_validation_jasa_and_non_item(env: TestClient):
    # Invalid qty: 0, -1, None (null in JSON) -> HTTP 400, 0 side effects
    for bad_qty in (0, -1, None):
        for item_kode, coa_k in (("ITEM-JASA-01", ""), (None, "X-401")):
            resp = env.post(
                "/api/sales/direct-cash",
                json={
                    "tanggal": "2026-10-12",
                    "customer_kode": "CLN-SYN-01",
                    "payment_method_kode": "TUNAI",
                    "lines": [
                        {
                            "inv_item_kode": item_kode,
                            "coa_kode": coa_k,
                            "nominal": "500000",
                            "qty": bad_qty,
                            "keterangan": "POS invalid qty",
                        }
                    ],
                },
            )
            assert resp.status_code == 400, f"Expected 400 for item={item_kode} qty={bad_qty}, got {resp.status_code}: {resp.text}"
            assert "Baris ke-1" in resp.json()["detail"]

    assert _count_rows("sales_invoices") == 0
    assert _count_rows("payment_in_header") == 0
    assert _count_rows("journal_header") == 0

    # Valid qty > 0 & omitted qty (default 1.0)
    resp_pos = env.post(
        "/api/sales/direct-cash",
        json={
            "tanggal": "2026-10-12",
            "customer_kode": "CLN-SYN-01",
            "payment_method_kode": "TUNAI",
            "lines": [
                {
                    "inv_item_kode": "ITEM-JASA-01",
                    "nominal": "500000",
                    "qty": 2,
                    "keterangan": "POS jasa valid",
                },
                {
                    "coa_kode": "X-401",
                    "nominal": "300000",
                    "keterangan": "POS non-item default qty",
                },
            ],
        },
    )
    assert resp_pos.status_code == 200, resp_pos.text
    inv_kode = resp_pos.json()["kode"]
    with db() as c:
        lines = c.execute(
            "SELECT id, qty FROM sales_invoice_lines WHERE header_kode = ? ORDER BY id ASC",
            (inv_kode,),
        ).fetchall()
    assert lines[0]["qty"] == 2.0
    assert lines[1]["qty"] == 1.0


def _post_invoice_and_payment_with_wht(
    env: TestClient,
    *,
    tanggal: str,
    pph_jenis: str,
    nominal_tagihan: str = "10000000",
    potongan_pph: str = "200000",
) -> tuple[str, str, str]:
    inv_resp = env.post(
        "/api/sales/invoices",
        json={
            "no_invoice": "",
            "tanggal": tanggal,
            "customer_kode": "CLN-SYN-01",
            "lines": [
                {
                    "coa_kode": "X-401",
                    "nominal": nominal_tagihan,
                    "qty": None,
                    "keterangan": f"Tagihan {pph_jenis}",
                }
            ],
        },
    )
    assert inv_resp.status_code == 200, inv_resp.text
    inv_kode = inv_resp.json()["kode"]

    kas_diterima = str(int(nominal_tagihan) - int(potongan_pph))
    pay_resp = env.post(
        "/api/sales/payments-in",
        json={
            "customer_kode": "CLN-SYN-01",
            "tanggal": tanggal,
            "payment_method_kode": "TRANSFER",
            "bank_account_kode": "BNK-SYN-01",
            "nominal_total": kas_diterima,
            "keterangan": f"Pelunasan {pph_jenis}",
            "lines": [
                {
                    "invoice_kode": inv_kode,
                    "nominal_alokasi": nominal_tagihan,
                    "potongan_pph": potongan_pph,
                    "pph_jenis": pph_jenis,
                    "no_bukti_potong": f"BUPOT-{pph_jenis}-{inv_kode}",
                }
            ],
        },
    )
    assert pay_resp.status_code == 200, pay_resp.text
    pay_kode = pay_resp.json()["kode"]
    jnl_kode = pay_resp.json()["journal_kode"]
    return inv_kode, pay_kode, jnl_kode


def _create_umkm_settlement(periode: str, *, direct_post: bool) -> str:
    with db() as c:
        res = create_commercial_settlement(
            c,
            SimpleNamespace(
                tanggal=f"{periode}-28",
                periode=periode,
                category="UMKM_FINAL",
                is_direct_post=direct_post,
                bank_account_kode="BNK-SYN-01" if direct_post else None,
                sumber_dana_kode=None,
                keterangan=f"Setoran UMKM {periode}",
                ntpn_billing="NTPN-SYN-001" if direct_post else "",
                selected_keys=[],
            ),
            username="tester_wave4c",
            branch_id=77701,
        )
    return res["kode"]


def test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active(env: TestClient):
    # Test both PPH_23 (with DRAFT settlement) and PPH_FINAL konstruksi (with POSTED settlement)
    for pph_jenis, direct_post, periode in (
        ("PPH_23", False, "2026-10"),
        ("PPH_FINAL", True, "2026-11"),
    ):
        tanggal = f"{periode}-15"
        _, pay_kode, jnl_kode = _post_invoice_and_payment_with_wht(
            env, tanggal=tanggal, pph_jenis=pph_jenis
        )
        _create_umkm_settlement(periode, direct_post=direct_post)

        void_resp = env.delete(f"/api/sales/payments-in/{pay_kode}")
        assert void_resp.status_code == 200, (
            f"Void payment {pph_jenis} should succeed when only UMKM_FINAL is settled, "
            f"got {void_resp.status_code}: {void_resp.text}"
        )

        with db() as c:
            pay = c.execute("SELECT status FROM payment_in_header WHERE kode = ?", (pay_kode,)).fetchone()
            rev_jnl = c.execute(
                "SELECT kode FROM journal_header WHERE reversal_of_kode = ?",
                (jnl_kode,),
            ).fetchone()
            orig_tles = c.execute(
                "SELECT id, tax_nominal_sen FROM tax_ledger_entries "
                "WHERE link_01 = ? AND branch_id = 77701 AND modul_sumber = 'sales_payment_wht'",
                (pay_kode,),
            ).fetchall()
            void_tles = c.execute(
                "SELECT tax_nominal_sen, link_02 FROM tax_ledger_entries "
                "WHERE branch_id = 77701 AND modul_sumber = 'sales_payment_wht_void'",
            ).fetchall()

        assert pay["status"] == "VOID"
        assert rev_jnl is not None
        assert len(orig_tles) == 1
        orig_id = int(orig_tles[0]["id"])
        matched_voids = [
            vt for vt in void_tles
            if json.loads(vt["link_02"] or "{}").get("original_tax_entry_id") == orig_id
        ]
        assert len(matched_voids) == 1
        assert int(orig_tles[0]["tax_nominal_sen"]) + int(matched_voids[0]["tax_nominal_sen"]) == 0


def test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active(env: TestClient):
    _, pay_kode, jnl_kode = _post_invoice_and_payment_with_wht(
        env,
        tanggal="2026-10-15",
        pph_jenis="PPH_FINAL_UMKM",
        nominal_tagihan="20000000",
        potongan_pph="50000",
    )
    _create_umkm_settlement("2026-10", direct_post=True)

    void_resp = env.delete(f"/api/sales/payments-in/{pay_kode}")
    assert void_resp.status_code == 409, f"Expected 409 for UMKM WHT void under active settlement, got {void_resp.status_code}: {void_resp.text}"

    # Zero side effects
    with db() as c:
        pay = c.execute("SELECT status FROM payment_in_header WHERE kode = ?", (pay_kode,)).fetchone()
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        rev = c.execute("SELECT 1 FROM journal_header WHERE reversal_of_kode = ?", (jnl_kode,)).fetchone()
        tle_rows = c.execute(
            "SELECT modul_sumber, tax_nominal_sen FROM tax_ledger_entries WHERE link_01 = ?",
            (pay_kode,),
        ).fetchall()

    assert pay["status"] == "POSTED"
    assert jh["is_void"] == 0
    assert rev is None
    assert len(tle_rows) == 1
    assert tle_rows[0]["modul_sumber"] == "sales_payment_wht"
    assert int(tle_rows[0]["tax_nominal_sen"]) == 5000000


def test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement(env: TestClient):
    _, pay_kode, jnl_kode = _post_invoice_and_payment_with_wht(
        env,
        tanggal="2026-10-15",
        pph_jenis="PPH_FINAL_UMKM",
        nominal_tagihan="20000000",
        potongan_pph="50000",
    )
    ts_kode = _create_umkm_settlement("2026-10", direct_post=True)

    # Void the UMKM settlement first -> now no active settlement blocks void_payment_in
    with db() as c:
        void_commercial_settlement(c, ts_kode, "Koreksi masa pajak", "tester_wave4c", 77701)

    void_resp = env.delete(f"/api/sales/payments-in/{pay_kode}")
    assert void_resp.status_code == 200, void_resp.text

    with db() as c:
        pay = c.execute("SELECT status FROM payment_in_header WHERE kode = ?", (pay_kode,)).fetchone()
        rev = c.execute("SELECT kode FROM journal_header WHERE reversal_of_kode = ?", (jnl_kode,)).fetchone()
        orig_tles = c.execute(
            "SELECT id, tax_nominal_sen FROM tax_ledger_entries "
            "WHERE link_01 = ? AND branch_id = 77701 AND modul_sumber = 'sales_payment_wht'",
            (pay_kode,),
        ).fetchall()
        void_tles = c.execute(
            "SELECT tax_nominal_sen, link_02 FROM tax_ledger_entries "
            "WHERE branch_id = 77701 AND modul_sumber = 'sales_payment_wht_void'",
        ).fetchall()

    assert pay["status"] == "VOID"
    assert rev is not None
    assert len(orig_tles) == 1
    orig_id = int(orig_tles[0]["id"])
    matched_voids = [
        vt for vt in void_tles
        if json.loads(vt["link_02"] or "{}").get("original_tax_entry_id") == orig_id
    ]
    assert len(matched_voids) == 1
    assert int(orig_tles[0]["tax_nominal_sen"]) + int(matched_voids[0]["tax_nominal_sen"]) == 0


def test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule(env: TestClient):
    # Legacy row with link_02 = NULL:
    # 1) Non-UMKM journal (debited X-130) -> void succeeds even with active UMKM_FINAL settlement
    # 2) UMKM journal (debited X-502 = akun_beban_pph_final_umkm) -> void blocked 409
    _, pay_non_umkm, _ = _post_invoice_and_payment_with_wht(
        env, tanggal="2026-10-15", pph_jenis="PPH_23", nominal_tagihan="10000000", potongan_pph="200000"
    )
    _, pay_umkm, _ = _post_invoice_and_payment_with_wht(
        env, tanggal="2026-10-16", pph_jenis="PPH_FINAL_UMKM", nominal_tagihan="10000000", potongan_pph="50000"
    )
    with db() as c:
        c.execute(
            "UPDATE tax_ledger_entries SET link_02 = NULL WHERE link_01 IN (?, ?) AND modul_sumber = 'sales_payment_wht'",
            (pay_non_umkm, pay_umkm),
        )

    _create_umkm_settlement("2026-10", direct_post=True)

    resp_ok = env.delete(f"/api/sales/payments-in/{pay_non_umkm}")
    assert resp_ok.status_code == 200, resp_ok.text

    resp_409 = env.delete(f"/api/sales/payments-in/{pay_umkm}")
    assert resp_409.status_code == 409, resp_409.text
