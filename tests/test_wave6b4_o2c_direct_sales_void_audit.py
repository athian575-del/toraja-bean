import json
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import db, invalidate_schema_cache
from routes.direct_sales_api import router as direct_sales_router


@pytest.fixture
def client_b4(tmp_path, monkeypatch):
    db_file = tmp_path / "b4_direct_sales.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active, keterangan) "
            "VALUES (10001, 'HQ', 'Kantor Pusat Test', 1, 'B4 Test')"
        )
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')"
        )
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('head_branch_id', '10001')"
        )
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('inv_enabled', '1')"
        )
        c.execute("UPDATE numbering_rules SET prefix = prefix || 'HQ'")

        c.execute(
            "INSERT OR IGNORE INTO coa_categories (kode, nama, normal_balance, report_type, urutan, branch_id) "
            "VALUES ('ASET', 'Aset', 'D', 'BS', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (kode, nama, normal_balance, report_type, urutan, branch_id) "
            "VALUES ('PEND', 'Pendapatan', 'K', 'PL', 4, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (kode, nama, normal_balance, report_type, urutan, branch_id) "
            "VALUES ('HPP', 'Beban Pokok', 'D', 'PL', 5, 10001)"
        )

        cat_aset = c.execute("SELECT id FROM coa_categories WHERE kode = 'ASET'").fetchone()["id"]
        cat_pend = c.execute("SELECT id FROM coa_categories WHERE kode = 'PEND'").fetchone()["id"]
        cat_hpp = c.execute("SELECT id FROM coa_categories WHERE kode = 'HPP'").fetchone()["id"]

        c.execute(
            "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, anchor_1, branch_id) "
            "VALUES ('1101.01', 'Kas Toko', ?, 1, 1, 'ROLE_CASH_PHYSICAL', 10001)",
            (cat_aset,),
        )
        c.execute(
            "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('1105.01', 'Persediaan Barang', ?, 1, 1, 10001)",
            (cat_aset,),
        )
        c.execute(
            "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('4101.01', 'Pendapatan Penjualan', ?, 1, 1, 10001)",
            (cat_pend,),
        )
        c.execute(
            "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('5101.01', 'HPP Barang', ?, 1, 1, 10001)",
            (cat_hpp,),
        )

        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_kas', '1101.01')"
        )
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_pendapatan_utama', '4101.01')"
        )

        c.execute(
            "INSERT OR IGNORE INTO customers (kode, nama, branch_id, is_active, created_by) "
            "VALUES ('CUST-B4', 'Pelanggan Tunai B4', 10001, 1, 'system')"
        )

        c.execute(
            "INSERT OR IGNORE INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('GUD-B4', 'Gudang B4', 'GUDANG_UTAMA', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_categories "
            "(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
            "VALUES ('CAT-B4', 'Kategori B4', '1105.01', '5101.01', '4101.01', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_items "
            "(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('ITM-B4', 'Kopi B4', 'FISIK', 'CAT-B4', 'KG', 5000000, 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_stock_balances "
            "(inv_item_kode, location_kode, branch_id, stok_qty, stok_booking) "
            "VALUES ('ITM-B4', 'GUD-B4', 10001, 20.0, 0.0)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_valuation_balances "
            "(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
            "VALUES ('ITM-B4', 10001, 20.0, 100000000)"
        )

    app = FastAPI()
    app.include_router(direct_sales_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "kasir_b4",
        "role": "owner",
    }

    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        invalidate_schema_cache()


def _create_direct_sale(client: TestClient, *, physical: bool = False) -> dict:
    if physical:
        payload = {
            "tanggal": "2026-11-26",
            "customer_kode": "CUST-B4",
            "payment_method_kode": "TUNAI",
            "location_kode": "GUD-B4",
            "keterangan": "POS Fisik B4",
            "lines": [
                {
                    "inv_item_kode": "ITM-B4",
                    "nominal": "150000.00",
                    "qty": 2.0,
                    "satuan": "KG",
                }
            ],
        }
    else:
        payload = {
            "tanggal": "2026-11-26",
            "customer_kode": "CUST-B4",
            "payment_method_kode": "TUNAI",
            "keterangan": "POS Non-Stok B4",
            "lines": [
                {
                    "coa_kode": "4101.01",
                    "nominal": "100000.00",
                    "qty": 1.0,
                    "satuan": "PCS",
                }
            ],
        }
    resp = client.post("/api/sales/direct-cash", json=payload)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _get_latest_void_audit(kode: str) -> dict:
    with db() as c:
        rec = c.execute(
            "SELECT * FROM audit_log "
            "WHERE table_name = 'sales_invoices' AND record_id = ? AND action = 'UPDATE' "
            "ORDER BY id DESC LIMIT 1",
            (kode,),
        ).fetchone()
    assert rec is not None, f"Audit log UPDATE untuk {kode} tidak ditemukan."
    return rec


def test_b4_void_direct_cash_trims_reason_and_writes_new_value(client_b4: TestClient):
    created = _create_direct_sale(client_b4, physical=True)
    kode = created["kode"]
    jnl_kode = created["journal_kode"]

    resp = client_b4.post(
        f"/api/sales/direct-cash/{kode}/void",
        params={"reason": "  Salah input harga  "},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["ok"] is True

    audit_row = _get_latest_void_audit(kode)
    assert audit_row["user"] == "kasir_b4"
    assert audit_row["old_value"] is not None
    assert audit_row["new_value"] is not None

    old_val = json.loads(audit_row["old_value"])
    new_val = json.loads(audit_row["new_value"])

    assert old_val["status"] == "LUNAS"
    assert new_val == {
        "status": "VOID",
        "void_reason": "Salah input harga",
    }

    with db() as c:
        inv = c.execute("SELECT status, updated_by FROM sales_invoices WHERE kode = ?", (kode,)).fetchone()
        pay = c.execute(
            "SELECT ph.status FROM payment_in_header ph "
            "JOIN payment_in_lines pl ON pl.header_kode = ph.kode "
            "WHERE pl.sales_invoice_kode = ?",
            (kode,),
        ).fetchone()
        jnl = c.execute("SELECT is_void, void_reason FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        mv = c.execute(
            "SELECT status, void_reason FROM inv_movements WHERE ref_dokumen = ?",
            (f"POS-{kode}",),
        ).fetchone()

    assert inv["status"] == "VOID"
    assert inv["updated_by"] == "kasir_b4"
    assert pay["status"] == "VOID"
    assert jnl["is_void"] == 1
    assert jnl["void_reason"] == "Salah input harga"
    assert mv["status"] == "VOID"
    assert mv["void_reason"] == "Salah input harga"


def test_b4_void_direct_cash_whitespace_only_reason_falls_back_to_default(client_b4: TestClient):
    created = _create_direct_sale(client_b4, physical=False)
    kode = created["kode"]
    jnl_kode = created["journal_kode"]

    resp = client_b4.post(
        f"/api/sales/direct-cash/{kode}/void",
        params={"reason": "   \t  "},
    )
    assert resp.status_code == 200, resp.text

    expected_reason = f"Void penjualan langsung {kode} oleh kasir_b4"
    audit_row = _get_latest_void_audit(kode)
    assert audit_row["new_value"] is not None
    new_val = json.loads(audit_row["new_value"])
    assert new_val == {
        "status": "VOID",
        "void_reason": expected_reason,
    }

    with db() as c:
        jnl = c.execute("SELECT is_void, void_reason FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
    assert jnl["is_void"] == 1
    assert jnl["void_reason"] == expected_reason


def test_b4_void_direct_cash_omitted_reason_falls_back_to_default_and_blocks_double_void(client_b4: TestClient):
    created = _create_direct_sale(client_b4, physical=False)
    kode = created["kode"]
    jnl_kode = created["journal_kode"]

    resp = client_b4.post(f"/api/sales/direct-cash/{kode}/void")
    assert resp.status_code == 200, resp.text

    expected_reason = f"Void penjualan langsung {kode} oleh kasir_b4"
    audit_row = _get_latest_void_audit(kode)
    assert audit_row["new_value"] is not None
    new_val = json.loads(audit_row["new_value"])
    assert new_val == {
        "status": "VOID",
        "void_reason": expected_reason,
    }

    with db() as c:
        jnl = c.execute("SELECT is_void, void_reason FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
    assert jnl["is_void"] == 1
    assert jnl["void_reason"] == expected_reason

    resp_dup = client_b4.post(f"/api/sales/direct-cash/{kode}/void", params={"reason": "ulang"})
    assert resp_dup.status_code == 400
    with db() as c:
        cnt = c.execute(
            "SELECT COUNT(*) AS n FROM audit_log "
            "WHERE table_name = 'sales_invoices' AND record_id = ? AND action = 'UPDATE'",
            (kode,),
        ).fetchone()["n"]
    assert cnt == 1
