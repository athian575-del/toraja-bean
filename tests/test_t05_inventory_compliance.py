import asyncio
import io
import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException, UploadFile

from core.db_adapter import db, invalidate_schema_cache, _SQLiteAdapter
from core.models import SettingsBody
from core.settings import is_inventory_enabled, require_inventory_enabled
from migrations.runner import _create_database, _seed_data
from routes.direct_sales_api import (
    DirectSaleCreateBody,
    DirectSaleLineBody,
    create_direct_cash_sale,
)
from routes.inventory_api import (
    CategoryBody,
    ItemBody,
    LocationBody,
    LotBody,
    MovementInput,
    MovementLineInput,
    StocktakeBody,
    StocktakeLineBody,
    StocktakeVoidBody,
    VoidBody,
    create_item,
    create_lot,
    create_movement,
    create_stocktake,
    deactivate_item,
    delete_category,
    delete_location,
    get_stock_summary,
    import_stocktake,
    list_movements,
    list_stocktakes,
    post_category,
    post_location,
    post_stocktake,
    put_category,
    put_location,
    update_item,
    update_lot,
    update_stocktake,
    void_movement,
    void_stocktake,
    get_locations,
)
from routes.inventory_return_api import (
    MaterialReturnBody,
    MaterialReturnLineBody,
    create_project_material_return,
    list_project_material_returns,
    void_project_material_return,
)
from routes.purchase_api import (
    InstantCashBody,
    InvoiceBody,
    InvoiceLineBody,
    create_instant_cash,
    create_invoice as create_purchase_invoice,
    void_purchase_invoice,
)
from routes.sales_api import (
    SalesInvoiceBody,
    SalesInvoiceLineBody,
    create_invoice as create_sales_invoice,
)
from routes.settings_api import put_settings


TEST_USER = {"id": 1, "username": "auditor_t05", "role": "admin"}
VIEWER_USER = {"id": 2, "username": "staff_t05", "role": "staff"}


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10001, "PST", "Kantor Pusat Test", 1),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10002, "CBG", "Cabang Lain Test", 1),
    )
    adapter.execute("UPDATE users SET branch_id = 10001 WHERE id = 1")

    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES (?, ?, ?, ?, ?)",
        ("CC-PRY-01", "Proyek Test 01", "Aktif", 1, 10001),
    )

    cats = [
        ("ASSET", "Aset", "D", "BS", 1),
        ("LIABILITY", "Kewajiban", "K", "BS", 2),
        ("REVENUE", "Pendapatan", "K", "PL", 3),
        ("COGS", "Beban Pokok", "D", "PL", 4),
        ("EXPENSE", "Beban Operasional", "D", "PL", 5),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 10001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {
        r["kode"]: r["id"]
        for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()
    }

    coas = [
        ("1101", "Kas Utama", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1110", "Bank BCA", cat_ids["ASSET"], "ROLE_BANK_ACCOUNT"),
        ("1120", "Piutang Usaha", cat_ids["ASSET"], "ROLE_RECEIVABLE_TRADE"),
        ("1140", "Persediaan Barang", cat_ids["ASSET"], None),
        ("1150", "PPN Masukan", cat_ids["ASSET"], None),
        ("2101", "Hutang Usaha", cat_ids["LIABILITY"], "ROLE_PAYABLE_TRADE"),
        ("2150", "PPN Keluaran", cat_ids["LIABILITY"], None),
        ("4101", "Pendapatan Penjualan Barang", cat_ids["REVENUE"], "ROLE_REVENUE_MAIN"),
        ("4102", "Pendapatan Jasa & Lain-Lain", cat_ids["REVENUE"], "ROLE_REVENUE_OTHER"),
        ("5101", "HPP Persediaan", cat_ids["COGS"], "ROLE_COGS"),
        ("6106", "Beban Selisih Persediaan", cat_ids["EXPENSE"], None),
    ]
    for kode, nama, cat_id, anchor_1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cat_id, anchor_1),
        )

    settings_updates = {
        "current_branch_id": "10001",
        "head_branch_id": "10001",
        "inv_enabled": "0",
        "akun_kas": "1101",
        "akun_piutang": "1120",
        "akun_hutang": "2101",
        "akun_ppn_masukan": "1150",
        "akun_ppn_keluaran": "2150",
        "akun_pendapatan_utama": "4102",
        "akun_pendapatan_lain": "4102",
        "inv_coa_persediaan": "1140",
        "inv_coa_hpp": "5101",
        "akun_beban_selisih_persediaan": "6106",
        "npwp_vendor_required": "0",
        "npwp_customer_required": "0",
    }
    for k, v in settings_updates.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    # M-146 aktif di module_registry (persis kondisi DB Production)
    adapter.execute(
        "INSERT OR REPLACE INTO module_registry(module_key, label, is_active, branch_id) VALUES ('M-146', 'Inventory', 1, 10001)"
    )

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'PST' WHERE is_active = 1")

    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-01', 'BCA', '123456', 'Operasional', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-01', 'Vendor Material', 0, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, is_active, branch_id) VALUES ('CST-01', 'Customer Umum', 1, 10001)"
    )

    # Gudang: aktif cabang ini, nonaktif cabang ini, aktif cabang lain
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(id, kode, nama, jenis_lokasi, is_active, branch_id) "
        "VALUES (1, 'GDG-AKTIF', 'Gudang Aktif Pusat', 'GUDANG_UTAMA', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(id, kode, nama, jenis_lokasi, is_active, branch_id) "
        "VALUES (2, 'GDG-NONAKTIF', 'Gudang Nonaktif', 'GUDANG_UTAMA', 0, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(id, kode, nama, jenis_lokasi, is_active, branch_id) "
        "VALUES (3, 'GDG-CABANG2', 'Gudang Cabang Lain', 'GUDANG_UTAMA', 1, 10002)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-MAT', 'Material Fisik', '1140', '5101', '4101', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-JASA', 'Layanan Jasa', NULL, '5101', '4102', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-FISIK', 'Besi Beton', 'FISIK', 'CAT-MAT', 'BTG', 1000000, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-JASA', 'Jasa Desain Interior', 'JASA', 'CAT-JASA', 'PKT', 0, 1, 10001)"
    )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t05_k08_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_run.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _set_inv_enabled(val: str):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('inv_enabled', ?)", (val,))


def _seed_stock(item_kode="ITM-FISIK", loc_kode="GDG-AKTIF", qty=10.0, value_sen=10000000):
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO inv_stock_balances(inv_item_kode, location_kode, branch_id, stok_qty, stok_booking) "
            "VALUES (?, ?, 10001, ?, 0.0)",
            (item_kode, loc_kode, qty),
        )
        c.execute(
            "INSERT OR REPLACE INTO inv_valuation_balances(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
            "VALUES (?, 10001, ?, ?)",
            (item_kode, qty, value_sen),
        )


def _seed_bank_stmt(index_id="BS-T05-001", nominal_sen=5000000, arah="DB"):
    with db() as c:
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES (?, 1, '2026-11-15', 'Bayar Tunai Langsung', ?, ?, 100000000, 'STAGING', '2026-11', 10001)",
            (index_id, nominal_sen, arah),
        )


# ── 1. Toggle inv_enabled & settings_api ──────────────────────────────────────

def test_01_inv_enabled_truth_source_and_settings_api():
    with db() as c:
        # DB Production state: inv_enabled='0', M-146 is_active=1 -> MUST be False
        assert is_inventory_enabled(c) is False
        with pytest.raises(HTTPException) as exc:
            require_inventory_enabled(c)
        assert exc.value.status_code == 403

    # Non-admin/owner rejected with 403
    with pytest.raises(HTTPException) as exc_role:
        put_settings(SettingsBody(data={"inv_enabled": "1"}), user=VIEWER_USER)
    assert exc_role.value.status_code == 403

    # Admin toggles inv_enabled -> '1' (and normalized via _FLAG_KEYS)
    res = put_settings(SettingsBody(data={"inv_enabled": "1"}), user=TEST_USER)
    assert res == {"ok": True}
    with db() as c:
        assert is_inventory_enabled(c) is True

    # Invalid flag value normalized to '0'
    put_settings(SettingsBody(data={"inv_enabled": "0"}), user=TEST_USER)
    with db() as c:
        assert is_inventory_enabled(c) is False


# ── 2. Pembelian saat inv_enabled = 0 ─────────────────────────────────────────

def test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse():
    _set_inv_enabled("0")
    _seed_bank_stmt("BS-IC-001", nominal_sen=25000000, arah="DB")

    # Invoice pembelian item FISIK tanpa location_kode
    res_inv = create_purchase_invoice(
        InvoiceBody(
            no_invoice="",
            tanggal="2026-11-15",
            vendor_kode="VND-01",
            location_kode=None,
            lines=[
                InvoiceLineBody(
                    inv_item_kode="ITM-FISIK",
                    qty=2.0,
                    nominal=Decimal("100000"),
                    keterangan="Beli bahan langsung beban",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert res_inv["ok"] is True

    # Instant cash item FISIK tanpa location_kode
    res_ic = create_instant_cash(
        InstantCashBody(
            no_invoice="",
            tanggal="2026-11-15",
            tanggal_bayar="2026-11-15",
            vendor_kode="VND-01",
            location_kode="",
            ref_bank_index="BS-IC-001",
            lines=[
                InvoiceLineBody(
                    inv_item_kode="ITM-FISIK",
                    qty=5.0,
                    nominal=Decimal("250000"),
                    keterangan="Instant cash non-gudang",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert res_ic["ok"] is True

    with db() as c:
        invs = c.execute("SELECT kode, location_kode FROM purchase_invoices").fetchall()
        assert len(invs) == 2
        assert all(r["location_kode"] is None for r in invs)

        lines = c.execute("SELECT coa_kode FROM purchase_invoice_lines").fetchall()
        assert all(r["coa_kode"] == "5101" for r in lines)  # HPP, bukan 1140 Persediaan

        assert c.execute("SELECT COUNT(1) AS cnt FROM inv_movements").fetchone()["cnt"] == 0
        assert c.execute("SELECT COUNT(1) AS cnt FROM inv_stock_balances").fetchone()["cnt"] == 0
        assert c.execute("SELECT COUNT(1) AS cnt FROM inv_valuation_balances").fetchone()["cnt"] == 0


# ── 3. Pembelian saat inv_enabled = 1 (Validasi Gudang & Qty) ─────────────────

def test_03_purchase_when_inv_enabled_validates_location_and_qty():
    _set_inv_enabled("1")

    def _make_inv(loc_kode, qty=2.0):
        return create_purchase_invoice(
            InvoiceBody(
                no_invoice="",
                tanggal="2026-11-15",
                vendor_kode="VND-01",
                location_kode=loc_kode,
                lines=[InvoiceLineBody(inv_item_kode="ITM-FISIK", qty=qty, nominal=Decimal("100000"))],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )

    # Kosong -> 422
    with pytest.raises(HTTPException) as e1:
        _make_inv(None)
    assert e1.value.status_code == 422

    # qty=None -> 422
    with pytest.raises(HTTPException) as e2:
        _make_inv("GDG-AKTIF", qty=None)
    assert e2.value.status_code == 422

    # Tidak eksis -> 422 (bukan FK 500!)
    with pytest.raises(HTTPException) as e3:
        _make_inv("GDG-PALSU")
    assert e3.value.status_code == 422

    # Non-aktif -> 422
    with pytest.raises(HTTPException) as e4:
        _make_inv("GDG-NONAKTIF")
    assert e4.value.status_code == 422

    # Lintas branch -> 422
    with pytest.raises(HTTPException) as e5:
        _make_inv("GDG-CABANG2")
    assert e5.value.status_code == 422

    # Gudang valid -> 200 + mutasi IN + debit COA Persediaan 1140
    ok_res = _make_inv("GDG-AKTIF", qty=4.0)
    assert ok_res["ok"] is True
    with db() as c:
        assert c.execute("SELECT COUNT(1) AS cnt FROM inv_movements WHERE jenis='IN' AND status='POSTED'").fetchone()["cnt"] == 1
        stk = c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='GDG-AKTIF'").fetchone()
        assert stk["stok_qty"] == 4.0
        coa = c.execute("SELECT coa_kode FROM purchase_invoice_lines").fetchone()["coa_kode"]
        assert coa == "1140"


# ── 4. Void Pembelian Historis saat inv_enabled = 0 ───────────────────────────

def test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled():
    _set_inv_enabled("1")
    res = create_purchase_invoice(
        InvoiceBody(
            no_invoice="",
            tanggal="2026-11-15",
            vendor_kode="VND-01",
            location_kode="GDG-AKTIF",
            lines=[InvoiceLineBody(inv_item_kode="ITM-FISIK", qty=3.0, nominal=Decimal("150000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    inv_kode = res["kode"]

    # Matikan inventori, lalu void faktur pembelian historis -> WAJIB berhasil
    _set_inv_enabled("0")
    void_res = void_purchase_invoice(inv_kode, user=TEST_USER)
    assert void_res == {"ok": True}
    with db() as c:
        inv_status = c.execute("SELECT status FROM purchase_invoices WHERE kode=?", (inv_kode,)).fetchone()["status"]
        mv_status = c.execute("SELECT status FROM inv_movements WHERE ref_dokumen=?", (f"INV-{inv_kode}",)).fetchone()["status"]
        stk = c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK'").fetchone()["stok_qty"]
        assert inv_status == "VOID"
        assert mv_status == "VOID"
        assert stk == 0.0


# ── 5. Penjualan & POS saat inv_enabled = 0 (Opsi 1 Ketat) ────────────────────

def test_05_sales_and_pos_when_inv_disabled_strict_option1():
    _set_inv_enabled("0")
    # Kosongkan inv_locations seluruhnya untuk membuktikan JASA & non-item tetap jalan tanpa gudang!
    with db() as c:
        c.execute("DELETE FROM inv_locations")

    # 5a. Item FISIK di Sales Invoice -> ditolak 400
    with pytest.raises(HTTPException) as e_sal:
        create_sales_invoice(
            SalesInvoiceBody(
                no_invoice="",
                tanggal="2026-11-15",
                customer_kode="CST-01",
                location_kode="",
                lines=[SalesInvoiceLineBody(inv_item_kode="ITM-FISIK", qty=1.0, nominal=Decimal("100000"))],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
    assert e_sal.value.status_code == 400

    # 5b. Item FISIK di POS -> ditolak 400
    with pytest.raises(HTTPException) as e_pos:
        create_direct_cash_sale(
            DirectSaleCreateBody(
                tanggal="2026-11-15",
                customer_kode="CST-01",
                payment_method_kode="TUNAI",
                location_kode="",
                lines=[DirectSaleLineBody(inv_item_kode="ITM-FISIK", qty=1.0, nominal=Decimal("100000"))],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
    assert e_pos.value.status_code == 400

    # 5c. Item JASA & Baris Bebas (Pendapatan Lain-Lain) di Sales Invoice -> 200
    ok_sal = create_sales_invoice(
        SalesInvoiceBody(
            no_invoice="",
            tanggal="2026-11-15",
            customer_kode="CST-01",
            location_kode="",
            lines=[
                SalesInvoiceLineBody(inv_item_kode="ITM-JASA", qty=1.0, nominal=Decimal("500000"), keterangan="Desain"),
                SalesInvoiceLineBody(inv_item_kode=None, coa_kode="4102", qty=1.0, nominal=Decimal("200000"), keterangan="Biaya Admin"),
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert ok_sal["ok"] is True

    # 5d. Item JASA & Custom Item di POS -> 200 (tanpa inv_locations sama sekali!)
    ok_pos = create_direct_cash_sale(
        DirectSaleCreateBody(
            tanggal="2026-11-15",
            customer_kode="CST-01",
            payment_method_kode="TUNAI",
            location_kode="",
            lines=[
                DirectSaleLineBody(inv_item_kode="ITM-JASA", qty=1.0, nominal=Decimal("300000"), keterangan="Konsultasi"),
                DirectSaleLineBody(inv_item_kode=None, coa_kode="4102", qty=1.0, nominal=Decimal("100000"), keterangan="Pendapatan Lain"),
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert ok_pos["ok"] is True

    with db() as c:
        locs = c.execute("SELECT location_kode FROM sales_invoices").fetchall()
        assert all(r["location_kode"] == "" for r in locs)
        assert c.execute("SELECT COUNT(1) AS cnt FROM inv_movements").fetchone()["cnt"] == 0


# ── 6. Penjualan & POS saat inv_enabled = 1 (Zero Silent Fallback) ────────────

def test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location():
    _set_inv_enabled("1")
    _seed_stock("ITM-FISIK", "GDG-AKTIF", qty=10.0, value_sen=10000000)

    # 6a. POS tanpa location_kode -> DITOLAK 400 (Zero Silent Fallback!)
    for bad_loc in ("", None, "GDG-PALSU", "GDG-NONAKTIF", "GDG-CABANG2"):
        with pytest.raises(HTTPException) as e_pos:
            create_direct_cash_sale(
                DirectSaleCreateBody(
                    tanggal="2026-11-15",
                    customer_kode="CST-01",
                    payment_method_kode="TUNAI",
                    location_kode=bad_loc,
                    lines=[DirectSaleLineBody(inv_item_kode="ITM-FISIK", qty=1.0, nominal=Decimal("150000"))],
                ),
                idempotency_key=None,
                user=TEST_USER,
            )
        assert e_pos.value.status_code == 400

    # 6b. Sales Invoice tanpa / invalid location_kode -> DITOLAK 400
    for bad_loc in ("", "GDG-PALSU", "GDG-NONAKTIF", "GDG-CABANG2"):
        with pytest.raises(HTTPException) as e_sal:
            create_sales_invoice(
                SalesInvoiceBody(
                    no_invoice="",
                    tanggal="2026-11-15",
                    customer_kode="CST-01",
                    location_kode=bad_loc,
                    lines=[SalesInvoiceLineBody(inv_item_kode="ITM-FISIK", qty=1.0, nominal=Decimal("150000"))],
                ),
                idempotency_key=None,
                user=TEST_USER,
            )
        assert e_sal.value.status_code == 400

    # 6c. Gudang eksplisit valid -> Sales (qty 2) & POS (qty 3) berhasil & potong stok jadi 5
    res_sal = create_sales_invoice(
        SalesInvoiceBody(
            no_invoice="",
            tanggal="2026-11-15",
            customer_kode="CST-01",
            location_kode="GDG-AKTIF",
            lines=[SalesInvoiceLineBody(inv_item_kode="ITM-FISIK", qty=2.0, nominal=Decimal("300000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert res_sal["ok"] is True

    res_pos = create_direct_cash_sale(
        DirectSaleCreateBody(
            tanggal="2026-11-15",
            customer_kode="CST-01",
            payment_method_kode="TUNAI",
            location_kode="GDG-AKTIF",
            lines=[DirectSaleLineBody(inv_item_kode="ITM-FISIK", qty=3.0, nominal=Decimal("450000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert res_pos["ok"] is True

    with db() as c:
        stk = c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='GDG-AKTIF'").fetchone()["stok_qty"]
        assert stk == 5.0
        assert c.execute("SELECT COUNT(1) AS cnt FROM inv_movements WHERE jenis='OUT' AND status='POSTED'").fetchone()["cnt"] == 2


# ── 7. Write-Freeze Operasional Gudang (403) vs Katalog & Read-Only (200) ─────

def test_07_write_freeze_403_vs_catalog_and_readonly_200():
    # Seed 1 lot, 1 movement, 1 stocktake, 1 return saat inv_enabled='1' untuk menguji endpoint update/void/read
    _set_inv_enabled("1")
    _seed_stock("ITM-FISIK", "GDG-AKTIF", qty=10.0, value_sen=10000000)
    lot_res = create_lot(LotBody(inv_item_kode="ITM-FISIK", no_lot="LOT-001", qty_awal=5), u=TEST_USER)
    lot_id = lot_res["id"]

    mv_res = create_movement(
        MovementInput(
            tgl_transaksi="2026-11-15",
            jenis="IN",
            location_kode="GDG-AKTIF",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"), harga_satuan=Decimal("10000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    mv_kode = mv_res["kode"]

    st_res = create_stocktake(
        StocktakeBody(
            tgl_stocktake="2026-11-15",
            location_kode="GDG-AKTIF",
            lines=[StocktakeLineBody(inv_item_kode="ITM-FISIK", qty_fisik=10)],
        ),
        user=TEST_USER,
    )
    st_kode = st_res["kode"]

    ret_res = create_project_material_return(
        MaterialReturnBody(
            tanggal="2026-11-15",
            cost_center="CC-PRY-01",
            location_kode="GDG-AKTIF",
            lines=[MaterialReturnLineBody(inv_item_kode="ITM-FISIK", qty=1.0)],
        ),
        user=TEST_USER,
    )
    ret_kode = ret_res["movement_kode"]

    # Matikan inv_enabled -> seluruh endpoint WRITE operasional gudang WAJIB 403!
    _set_inv_enabled("0")

    write_calls = [
        lambda: post_location(LocationBody(nama="Gudang Baru"), u=TEST_USER),
        lambda: put_location(1, LocationBody(kode="GDG-AKTIF", nama="Edit"), u=TEST_USER),
        lambda: delete_location(1, u=TEST_USER),
        lambda: create_lot(LotBody(inv_item_kode="ITM-FISIK", no_lot="LOT-002", qty_awal=1), u=TEST_USER),
        lambda: update_lot(lot_id, LotBody(inv_item_kode="ITM-FISIK", no_lot="LOT-001", qty_awal=5), u=TEST_USER),
        lambda: create_movement(
            MovementInput(
                tgl_transaksi="2026-11-15",
                jenis="IN",
                location_kode="GDG-AKTIF",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("1"), harga_satuan=Decimal("1000"))],
            ),
            idempotency_key=None,
            user=TEST_USER,
        ),
        lambda: void_movement(mv_kode, VoidBody(void_reason="Test"), user=TEST_USER),
        lambda: create_stocktake(
            StocktakeBody(
                tgl_stocktake="2026-11-15",
                location_kode="GDG-AKTIF",
                lines=[StocktakeLineBody(inv_item_kode="ITM-FISIK", qty_fisik=1)],
            ),
            user=TEST_USER,
        ),
        lambda: update_stocktake(
            st_kode,
            StocktakeBody(
                tgl_stocktake="2026-11-15",
                location_kode="GDG-AKTIF",
                lines=[StocktakeLineBody(inv_item_kode="ITM-FISIK", qty_fisik=1)],
            ),
            u=TEST_USER,
        ),
        lambda: post_stocktake(st_kode, idempotency_key=None, user=TEST_USER),
        lambda: void_stocktake(st_kode, StocktakeVoidBody(void_reason="Test"), user=TEST_USER),
        lambda: create_project_material_return(
            MaterialReturnBody(
                tanggal="2026-11-15",
                cost_center="CC-PRY-01",
                location_kode="GDG-AKTIF",
                lines=[MaterialReturnLineBody(inv_item_kode="ITM-FISIK", qty=1.0)],
            ),
            user=TEST_USER,
        ),
        lambda: void_project_material_return(ret_kode, void_reason="Test", user=TEST_USER),
    ]

    for fn in write_calls:
        with pytest.raises(HTTPException) as exc:
            fn()
        assert exc.value.status_code == 403

    # import_stocktake harus ditolak 403 UPFRONT sebelum membaca Excel
    dummy_file = UploadFile(filename="bad.xlsx", file=io.BytesIO(b"not-an-excel-file"))
    with pytest.raises(HTTPException) as exc_imp:
        asyncio.run(import_stocktake(file=dummy_file, tgl_stocktake="2026-11-15", location_kode="GDG-AKTIF", keterangan=None, user=TEST_USER, idempotency_key=None))
    assert exc_imp.value.status_code == 403

    # Endpoint Katalog (CRUD penuh) tetap 200 OK
    cat_res = post_category(CategoryBody(kode="CAT-NEW", nama="Kategori Baru", coa_persediaan_kode="1140", coa_hpp_kode="5101", coa_penjualan_barang_kode="4101"), u=TEST_USER)
    assert cat_res["ok"] is True
    assert put_category("CAT-NEW", CategoryBody(nama="Kategori Edited", coa_persediaan_kode="1140", coa_hpp_kode="5101", coa_penjualan_barang_kode="4101"), u=TEST_USER)["ok"] is True
    itm_res = create_item(ItemBody(kode="ITM-NEW", nama="Item Baru", category_kode="CAT-NEW", satuan="PCS", jenis="FISIK"), u=TEST_USER)
    assert itm_res["ok"] is True
    assert update_item("ITM-NEW", ItemBody(nama="Item Edited", category_kode="CAT-NEW", satuan="PCS", jenis="FISIK"), u=TEST_USER)["ok"] is True
    assert deactivate_item("ITM-NEW", u=TEST_USER)["ok"] is True
    assert delete_category("CAT-NEW", u=TEST_USER)["ok"] is True

    # Endpoint READ Historis tetap terbuka
    assert len(get_locations()) >= 1
    assert len(get_stock_summary()) >= 1
    assert len(list_movements(from_=None, to=None, jenis=None)) >= 1
    assert len(list_stocktakes()) >= 1
    assert len(list_project_material_returns(from_date=None, to_date=None, cost_center=None, user=TEST_USER)) >= 1
