import shutil
import sqlite3
from decimal import Decimal
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

import core.database as core_database
import routes.misc_api as misc_api
from core.auth import get_current_user, require_module
from core.auth_login import create_token, hash_password
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.inventory_valuation import (
    adjust_location_stock_balance,
    adjust_lot_balance,
    execute_invoice_inventory_flow,
    reconcile_valuation_balances,
)
from core.permissions import ensure_default_templates
from migrations.runner import _create_database, _seed_data
from routes.inventory_api import router as inventory_router
from routes.inventory_return_api import router as inventory_return_router


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10000, "PST", "Kantor Pusat H01", 1),
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10000')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10000')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('inv_enabled', '1')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', 'test-secret-h01-key-0123456789abcdef')"
    )

    ensure_default_templates(adapter)
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'H01'")

    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (201, 'AST-H01', 'Aset H01', 'D', 'BS', 1, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (202, 'BEB-H01', 'Beban H01', 'D', 'PL', 2, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (203, 'REV-H01', 'Pendapatan H01', 'K', 'PL', 3, 1, 10000)"
    )
    cat_ast = adapter.execute("SELECT id FROM coa_categories WHERE kode='AST-H01'").fetchone()["id"]
    cat_beb = adapter.execute("SELECT id FROM coa_categories WHERE kode='BEB-H01'").fetchone()["id"]
    cat_rev = adapter.execute("SELECT id FROM coa_categories WHERE kode='REV-H01'").fetchone()["id"]

    adapter.execute(
        "INSERT OR IGNORE INTO coa (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
        "VALUES (21401, '1140001', 'Persediaan Bahan H01', ?, 1, 0, 1, 'ROLE_INVENTORY', 10000)",
        (cat_ast,),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
        "VALUES (25101, '5100001', 'HPP Barang H01', ?, 1, 0, 1, 'ROLE_COGS', 10000)",
        (cat_beb,),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
        "VALUES (26101, '6100001', 'Beban Selisih Persediaan H01', ?, 1, 0, 1, 'ROLE_EXPENSE_OPERATIONAL', 10000)",
        (cat_beb,),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
        "VALUES (24201, '4200001', 'Pendapatan Surplus H01', ?, 1, 0, 1, 'ROLE_REVENUE_OTHER', 10000)",
        (cat_rev,),
    )

    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('inv_coa_persediaan', '1140001')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('inv_coa_hpp', '5100001')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_beban_selisih_persediaan', '6100001')"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_pendapatan_lain', '4200001')"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
        "VALUES ('CAT-H01', 'Kategori Uji H01', '1140001', '5100001', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
        "VALUES ('GUD-A', 'Gudang A', 'GUDANG_UTAMA', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
        "VALUES ('GUD-B', 'Gudang B', 'GUDANG_CABANG', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items (kode, nama, category_kode, satuan, jenis, harga_beli_wa, is_active, branch_id) "
        "VALUES ('BRG-H01', 'Kopi Bubuk H01', 'CAT-H01', 'KG', 'FISIK', 1000000, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers (kode, nama, status, is_active, branch_id) "
        "VALUES ('CC-H01', 'Proyek H01', 'Aktif', 1, 10000)"
    )

    pw = hash_password("Password123!")
    adapter.execute(
        "INSERT OR IGNORE INTO users (username, nama, password_hash, role, is_active, branch_id, created_by) "
        "VALUES ('admin_h01', 'Admin H01', ?, 'admin', 1, 10000, 'system')",
        (pw,),
    )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="H01 Inventory Decimal Parity Test")
    test_app.include_router(
        inventory_router,
        dependencies=[Depends(get_current_user), Depends(require_module("M-146"))],
    )
    test_app.include_router(
        inventory_return_router,
        dependencies=[Depends(get_current_user), Depends(require_module("M-146"))],
    )
    return test_app


app = _create_test_app()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("h01_inv_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_h01.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _auth_headers(username: str = "admin_h01") -> dict[str, str]:
    with db() as c:
        token = create_token(
            username,
            "test-secret-h01-key-0123456789abcdef",
            c=c,
        )
    return {"Authorization": f"Bearer {token}"}


def test_01_create_movement_fractional_drain_no_float_drift():
    """IN 1.2 -> OUT 0.4 -> OUT 0.8 via API must drain exact to 0.0 without 400/409 IEEE 754 drift."""
    client = TestClient(app)
    headers = _auth_headers()

    r_in = client.post(
        "/inv/movements",
        headers=headers,
        json={
            "tgl_transaksi": "2026-11-21",
            "jenis": "IN",
            "location_kode": "GUD-A",
            "lines": [
                {
                    "inv_item_kode": "BRG-H01",
                    "qty": "1.2",
                    "harga_satuan": "10000",
                    "no_lot": "LOT-DEC-01",
                }
            ],
        },
    )
    assert r_in.status_code == 200, r_in.text

    r_out1 = client.post(
        "/inv/movements",
        headers=headers,
        json={
            "tgl_transaksi": "2026-11-21",
            "jenis": "OUT",
            "location_kode": "GUD-A",
            "lines": [{"inv_item_kode": "BRG-H01", "qty": "0.4"}],
        },
    )
    assert r_out1.status_code == 200, r_out1.text

    # Before H-01, 1.2 - 0.4 in float left 0.7999999999999999, breaking OUT 0.8.
    r_out2 = client.post(
        "/inv/movements",
        headers=headers,
        json={
            "tgl_transaksi": "2026-11-21",
            "jenis": "OUT",
            "location_kode": "GUD-A",
            "lines": [{"inv_item_kode": "BRG-H01", "qty": "0.8"}],
        },
    )
    assert r_out2.status_code == 200, r_out2.text

    with db() as c:
        stk = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        ).fetchone()
        lot = c.execute(
            "SELECT qty_awal, qty_sisa FROM inv_lots WHERE inv_item_kode='BRG-H01' AND no_lot='LOT-DEC-01' AND branch_id=10000"
        ).fetchone()
        val = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='BRG-H01' AND branch_id=10000"
        ).fetchone()
        discrepancies = reconcile_valuation_balances(c, 10000)

    assert stk["stok_qty"] == 0.0
    assert lot["qty_awal"] == 1.2
    assert lot["qty_sisa"] == 0.0
    assert val["qty_on_hand"] == 0.0
    assert val["inventory_value_sen"] == 0
    assert discrepancies == []


def test_02_multi_warehouse_fractional_transfer_and_void_reconcile_clean():
    """TRANSFER 0.33 + 0.33 + 0.34 across warehouses and void must yield zero discrepancies."""
    client = TestClient(app)
    headers = _auth_headers()

    r_in = client.post(
        "/inv/movements",
        headers=headers,
        json={
            "tgl_transaksi": "2026-11-21",
            "jenis": "IN",
            "location_kode": "GUD-A",
            "lines": [
                {
                    "inv_item_kode": "BRG-H01",
                    "qty": "1.0",
                    "harga_satuan": "25000",
                    "no_lot": "LOT-TRF-01",
                }
            ],
        },
    )
    assert r_in.status_code == 200, r_in.text

    transfer_codes = []
    for qty_str in ("0.33", "0.33", "0.34"):
        r_trf = client.post(
            "/inv/movements",
            headers=headers,
            json={
                "tgl_transaksi": "2026-11-21",
                "jenis": "TRANSFER",
                "location_kode": "GUD-A",
                "target_location_kode": "GUD-B",
                "lines": [{"inv_item_kode": "BRG-H01", "qty": qty_str}],
            },
        )
        assert r_trf.status_code == 200, r_trf.text
        transfer_codes.append(r_trf.json()["kode"])

    with db() as c:
        gud_a = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        ).fetchone()
        gud_b = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-B' AND branch_id=10000"
        ).fetchone()
        discrepancies = reconcile_valuation_balances(c, 10000)

    assert gud_a["stok_qty"] == 0.0
    assert gud_b["stok_qty"] == 1.0
    assert discrepancies == []

    # Void the last 0.34 transfer
    r_void = client.post(
        f"/inv/movements/{transfer_codes[-1]}/void",
        headers=headers,
        json={"void_reason": "Uji void transfer pecahan"},
    )
    assert r_void.status_code == 200, r_void.text

    with db() as c:
        gud_a_after = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        ).fetchone()
        gud_b_after = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-B' AND branch_id=10000"
        ).fetchone()
        discrepancies_after = reconcile_valuation_balances(c, 10000)

    assert Decimal(str(gud_a_after["stok_qty"])) == Decimal("0.34")
    assert Decimal(str(gud_b_after["stok_qty"])) == Decimal("0.66")
    assert discrepancies_after == []


def test_03_invoice_inventory_flow_and_ghost_movement_decimal_parity():
    """execute_invoice_inventory_flow IN/OUT fractional (1.2 -> -0.4 -> -0.8) and ghost movement."""
    with db() as c:
        lot_id = c.execute(
            "INSERT INTO inv_lots (inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) "
            "VALUES ('BRG-H01', 'LOT-FLOW-01', 0, 0, 10000) RETURNING id"
        ).scalar()

    with db() as c:
        execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="PINV-H01-001",
            tanggal="2026-11-21",
            location_kode="GUD-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "BRG-H01",
                    "lot_id": lot_id,
                    "qty": 1.2,
                    "total_line": 1200000,
                }
            ],
            ref_prefix="PINV",
        )

    with db() as c:
        execute_invoice_inventory_flow(
            c,
            direction="OUT",
            invoice_kode="SINV-H01-001",
            tanggal="2026-11-21",
            location_kode="GUD-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "BRG-H01",
                    "lot_id": lot_id,
                    "qty": 0.4,
                }
            ],
            ref_prefix="SINV",
        )

    with db() as c:
        execute_invoice_inventory_flow(
            c,
            direction="OUT",
            invoice_kode="SINV-H01-002",
            tanggal="2026-11-21",
            location_kode="GUD-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "BRG-H01",
                    "lot_id": lot_id,
                    "qty": 0.8,
                }
            ],
            ref_prefix="SINV",
        )

    # Ghost movement with fractional qty 0.7 must also leave zero net stock
    with db() as c:
        execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="PINV-H01-GHOST",
            tanggal="2026-11-21",
            location_kode="GUD-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "BRG-H01",
                    "lot_id": lot_id,
                    "qty": 0.7,
                    "total_line": 700000,
                    "cost_center": "CC-H01",
                    "header_cost_center": "CC-H01",
                }
            ],
            ref_prefix="PINV",
        )

    with db() as c:
        stk = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        ).fetchone()
        lot = c.execute("SELECT qty_sisa FROM inv_lots WHERE id=?", (lot_id,)).fetchone()
        val = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='BRG-H01' AND branch_id=10000"
        ).fetchone()
        discrepancies = reconcile_valuation_balances(c, 10000)

    assert stk["stok_qty"] == 0.0
    assert lot["qty_sisa"] == 0.0
    assert val["qty_on_hand"] == 0.0
    assert val["inventory_value_sen"] == 0
    assert discrepancies == []


def test_04_self_heals_legacy_ieee754_residual_and_void_stocktake():
    """Pre-existing 0.7999999999999999 float residue in DB heals cleanly when issuing 0.8 and during stocktake."""
    client = TestClient(app)
    headers = _auth_headers()

    with db() as c:
        lot_id = c.execute(
            "INSERT INTO inv_lots (inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) "
            "VALUES ('BRG-H01', 'LOT-LEGACY-01', 1.2, 0.7999999999999999, 10000) RETURNING id"
        ).scalar()
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('BRG-H01', 'GUD-A', 10000, 0.7999999999999999)"
        )
        c.execute(
            "INSERT INTO inv_valuation_balances (inv_item_kode, branch_id, qty_on_hand, inventory_value_sen, version) "
            "VALUES ('BRG-H01', 10000, 0.8, 800000, 1)"
        )
        # Reconcile must already treat 0.7999999999999999 quantized to 6 decimals as 0.800000 == 0.800000
        qty_mismatches = [
            d for d in reconcile_valuation_balances(c, 10000)
            if d["kind"] == "STOCK_VALUATION_QTY_MISMATCH"
        ]
        assert qty_mismatches == []

    # Stocktake deficit down to 0 then void back to 0.8
    r_st = client.post(
        "/inv/stocktakes",
        headers=headers,
        json={
            "tgl_stocktake": "2026-11-21",
            "location_kode": "GUD-A",
            "lines": [{"inv_item_kode": "BRG-H01", "lot_id": lot_id, "qty_fisik": 0}],
        },
    )
    assert r_st.status_code == 200, r_st.text
    st_kode = r_st.json()["kode"]

    r_post = client.post(f"/inv/stocktakes/{st_kode}/post", headers=headers)
    assert r_post.status_code == 200, r_post.text

    with db() as c:
        stk = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        ).fetchone()
        lot = c.execute("SELECT qty_sisa FROM inv_lots WHERE id=?", (lot_id,)).fetchone()
        assert stk["stok_qty"] == 0.0
        assert lot["qty_sisa"] == 0.0

    r_void = client.post(
        f"/inv/stocktakes/{st_kode}/void",
        headers=headers,
        json={"void_reason": "Uji void stocktake pecahan"},
    )
    assert r_void.status_code == 200, r_void.text

    with db() as c:
        stk2 = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        ).fetchone()
        lot2 = c.execute("SELECT qty_sisa FROM inv_lots WHERE id=?", (lot_id,)).fetchone()
        assert stk2["stok_qty"] == 0.8
        assert lot2["qty_sisa"] == 0.8


def test_05_guards_reject_over_issue_and_excess_decimal_scale():
    """Negative stock guard and >6 decimal scale guard fail closed with HTTP 400/409."""
    from fastapi import HTTPException

    with db() as c:
        lot_id = c.execute(
            "INSERT INTO inv_lots (inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) "
            "VALUES ('BRG-H01', 'LOT-GUARD-01', 0.8, 0.8, 10000) RETURNING id"
        ).scalar()
        adjust_location_stock_balance(
            c,
            item_kode="BRG-H01",
            location_kode="GUD-A",
            branch_id=10000,
            qty_delta=Decimal("0.8"),
        )

    with pytest.raises(HTTPException) as exc_over_stock:
        with db() as c:
            adjust_location_stock_balance(
                c,
                item_kode="BRG-H01",
                location_kode="GUD-A",
                branch_id=10000,
                qty_delta=Decimal("-0.800001"),
            )
    assert exc_over_stock.value.status_code == 409

    with pytest.raises(HTTPException) as exc_over_lot:
        with db() as c:
            adjust_lot_balance(
                c,
                lot_id=lot_id,
                branch_id=10000,
                qty_delta=Decimal("-0.800001"),
            )
    assert exc_over_lot.value.status_code == 409

    with pytest.raises(HTTPException) as exc_scale:
        with db() as c:
            adjust_location_stock_balance(
                c,
                item_kode="BRG-H01",
                location_kode="GUD-A",
                branch_id=10000,
                qty_delta="0.1234567",
            )
    assert exc_scale.value.status_code == 400


def test_06_project_material_return_and_void_fractional_decimal_parity():
    """Project material return (0.8) after legacy float residue (1.2 - 0.4) and void return must drain exact to 0.0."""
    client = TestClient(app)
    headers = _auth_headers()

    r_ret1 = client.post(
        "/api/inventory/project-returns",
        headers=headers,
        json={
            "tanggal": "2026-11-21",
            "cost_center": "CC-H01",
            "location_kode": "GUD-A",
            "keterangan": "Return proyek tahap 1",
            "lines": [{"inv_item_kode": "BRG-H01", "qty": 1.2}],
        },
    )
    assert r_ret1.status_code == 200, r_ret1.text
    mv_ret1 = r_ret1.json()["movement_kode"]

    # Issue 0.4 out so remaining stock is 0.8, and simulate legacy IEEE 754 float residue 0.7999999999999999
    # then test voiding a 0.8 project return against 0.7999999999999999 stock balance.
    r_ret2 = client.post(
        "/api/inventory/project-returns",
        headers=headers,
        json={
            "tanggal": "2026-11-21",
            "cost_center": "CC-H01",
            "location_kode": "GUD-A",
            "keterangan": "Return proyek tahap 2",
            "lines": [{"inv_item_kode": "BRG-H01", "qty": 0.8}],
        },
    )
    assert r_ret2.status_code == 200, r_ret2.text
    mv_ret2 = r_ret2.json()["movement_kode"]

    # Void the first 1.2 return (leaving 0.8), and force legacy float residue 0.7999999999999999 on inv_stock_balances
    r_void1 = client.post(
        f"/api/inventory/project-returns/{mv_ret1}/void",
        headers=headers,
        params={"void_reason": "Koreksi return 1.2"},
    )
    assert r_void1.status_code == 200, r_void1.text

    with db() as c:
        c.execute(
            "UPDATE inv_stock_balances SET stok_qty = 0.7999999999999999 "
            "WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        )

    # Before fix, voiding mv_ret2 (qty=0.8) against 0.7999999999999999 failed pre-check (400) and SQL >= ? (409).
    r_void2 = client.post(
        f"/api/inventory/project-returns/{mv_ret2}/void",
        headers=headers,
        params={"void_reason": "Koreksi return 0.8"},
    )
    assert r_void2.status_code == 200, r_void2.text

    with db() as c:
        stk = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='BRG-H01' AND location_kode='GUD-A' AND branch_id=10000"
        ).fetchone()
        val = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='BRG-H01' AND branch_id=10000"
        ).fetchone()
        discrepancies = reconcile_valuation_balances(c, 10000)

    assert stk["stok_qty"] == 0.0
    assert val["qty_on_hand"] == 0.0
    assert val["inventory_value_sen"] == 0
    assert discrepancies == []
