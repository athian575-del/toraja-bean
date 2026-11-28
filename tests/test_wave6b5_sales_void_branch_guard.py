import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import db, invalidate_schema_cache
from routes.sales_api import router as sales_router


@pytest.fixture
def client_b5(tmp_path, monkeypatch):
    db_file = tmp_path / "b5_sales_void_branch.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active, keterangan) "
            "VALUES (10001, 'HQ', 'Kantor Pusat Test', 1, 'B5 HQ')"
        )
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active, keterangan) "
            "VALUES (10002, 'CB2', 'Cabang Dua Test', 1, 'B5 Branch 2')"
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
            "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('1102.01', 'Piutang Usaha', ?, 1, 1, 10001)",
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
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_piutang', '1102.01')"
        )
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_pendapatan_utama', '4101.01')"
        )

        c.execute(
            "INSERT OR IGNORE INTO customers (kode, nama, branch_id, is_active, created_by) "
            "VALUES ('CUST-B5', 'Pelanggan B5', 10001, 1, 'system')"
        )

        c.execute(
            "INSERT OR IGNORE INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('GUD-B1', 'Gudang Cabang 1', 'GUDANG_UTAMA', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('GUD-B2', 'Gudang Cabang 2', 'GUDANG_UTAMA', 1, 10002)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_categories "
            "(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
            "VALUES ('CAT-B5', 'Kategori B5', '1105.01', '5101.01', '4101.01', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_items "
            "(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('ITM-B5', 'Kopi B5', 'FISIK', 'CAT-B5', 'KG', 5000000, 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_stock_balances "
            "(inv_item_kode, location_kode, branch_id, stok_qty, stok_booking) "
            "VALUES ('ITM-B5', 'GUD-B1', 10001, 20.0, 0.0)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_valuation_balances "
            "(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
            "VALUES ('ITM-B5', 10001, 20.0, 100000000)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_stock_balances "
            "(inv_item_kode, location_kode, branch_id, stok_qty, stok_booking) "
            "VALUES ('ITM-B5', 'GUD-B2', 10002, 10.0, 0.0)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_valuation_balances "
            "(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
            "VALUES ('ITM-B5', 10002, 10.0, 50000000)"
        )

    app = FastAPI()
    app.include_router(sales_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "username": "sales_b5",
        "role": "owner",
    }

    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        invalidate_schema_cache()


def _create_ar_invoice_with_physical_item(client: TestClient) -> str:
    payload = {
        "no_invoice": "",
        "tanggal": "2026-11-26",
        "customer_kode": "CUST-B5",
        "location_kode": "GUD-B1",
        "keterangan": "Faktur fisik B5",
        "lines": [
            {
                "inv_item_kode": "ITM-B5",
                "nominal": "200000.00",
                "qty": 2.0,
                "satuan": "KG",
            }
        ],
    }
    resp = client.post("/api/sales/invoices", json=payload)
    assert resp.status_code == 200, resp.text
    return resp.json()["kode"]


def test_b5_guard_a_and_movements_ignore_other_branch_collision(client_b5: TestClient):
    inv_kode = _create_ar_invoice_with_physical_item(client_b5)
    other_mv_kode = "MVM-CB2-COLLIDE-01"
    other_jnl_kode = "JRN-CB2-FOLLOWUP-01"

    with db() as c:
        own_mv = c.execute(
            "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = 10001",
            (f"INV-{inv_kode}",),
        ).fetchone()
        assert own_mv is not None
        own_mv_kode = own_mv["kode"]

        c.execute(
            "INSERT INTO inv_movements "
            "(kode, tgl_transaksi, jenis, ref_dokumen, status, keterangan, location_kode, created_by, branch_id) "
            "VALUES (?, '2026-11-26', 'OUT', ?, 'POSTED', 'Movement cabang 2', 'GUD-B2', 'admin2', 10002)",
            (other_mv_kode, f"INV-{inv_kode}"),
        )
        c.execute(
            "INSERT INTO journal_header "
            "(kode, tanggal, modul, keterangan, source_type, source_kode, created_by, branch_id, is_void) "
            "VALUES (?, '2026-11-26', 'INVENTORY', 'Followup cabang 2', 'inv_movements', ?, 'admin2', 10002, 0)",
            (other_jnl_kode, other_mv_kode),
        )

    resp = client_b5.delete(
        f"/api/sales/invoices/{inv_kode}",
        params={"reason": "Batal cabang 1"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"ok": True}

    with db() as c:
        inv = c.execute("SELECT status FROM sales_invoices WHERE kode = ?", (inv_kode,)).fetchone()
        mv_own = c.execute("SELECT status FROM inv_movements WHERE kode = ?", (own_mv_kode,)).fetchone()
        mv_other = c.execute("SELECT status FROM inv_movements WHERE kode = ?", (other_mv_kode,)).fetchone()
        jnl_other = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (other_jnl_kode,)).fetchone()
        bal_own = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = 'ITM-B5' AND location_kode = 'GUD-B1' AND branch_id = 10001"
        ).fetchone()

    assert inv["status"] == "VOID"
    assert mv_own["status"] == "VOID"
    assert mv_other["status"] == "POSTED"
    assert jnl_other["is_void"] == 0
    assert bal_own["stok_qty"] == pytest.approx(20.0)


def test_b5_guard_a_blocks_same_branch_active_followup_journal(client_b5: TestClient):
    inv_kode = _create_ar_invoice_with_physical_item(client_b5)
    same_branch_jnl = "JRN-HQ-FOLLOWUP-01"

    with db() as c:
        own_mv = c.execute(
            "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = 10001",
            (f"INV-{inv_kode}",),
        ).fetchone()
        assert own_mv is not None
        own_mv_kode = own_mv["kode"]

        c.execute(
            "INSERT INTO journal_header "
            "(kode, tanggal, modul, keterangan, source_type, source_kode, created_by, branch_id, is_void) "
            "VALUES (?, '2026-11-26', 'INVENTORY', 'Followup cabang 1', 'inv_movements', ?, 'sales_b5', 10001, 0)",
            (same_branch_jnl, own_mv_kode),
        )

    resp = client_b5.delete(
        f"/api/sales/invoices/{inv_kode}",
        params={"reason": "Harus ditolak"},
    )
    assert resp.status_code == 400
    assert "jurnal lanjutan" in resp.json()["detail"].lower()

    with db() as c:
        inv = c.execute("SELECT status FROM sales_invoices WHERE kode = ?", (inv_kode,)).fetchone()
        mv_own = c.execute("SELECT status FROM inv_movements WHERE kode = ?", (own_mv_kode,)).fetchone()
    assert inv["status"] == "OUTSTANDING"
    assert mv_own["status"] == "POSTED"


def test_b5_cross_branch_invoice_void_still_blocked_403(client_b5: TestClient):
    other_inv_kode = "SI-CB2-ONLY-01"
    with db() as c:
        c.execute(
            "INSERT INTO sales_invoices "
            "(kode, tanggal, tanggal_jatuh, customer_kode, total_before_tax, total_tax, total, status, created_by, branch_id) "
            "VALUES (?, '2026-11-26', '2026-11-26', 'CUST-B5', 10000000, 0, 10000000, 'OUTSTANDING', 'admin2', 10002)",
            (other_inv_kode,),
        )

    resp = client_b5.delete(f"/api/sales/invoices/{other_inv_kode}")
    assert resp.status_code == 403
