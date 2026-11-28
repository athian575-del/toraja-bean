import json
from decimal import Decimal
import pytest
from fastapi import HTTPException

from core.db_adapter import db, invalidate_schema_cache, row
from core.version import SCHEMA_VERSION_INT
from core.inventory_valuation import (
    execute_invoice_inventory_flow,
    get_branch_valuation,
    receive_value,
    upsert_stock_balance,
)
from migrations.runner import _create_database
from routes.inventory_api import (
    MovementInput,
    MovementLineInput,
    VoidBody,
    _void_movement_core,
    create_movement,
    void_movement,
)


BRANCH_ID = 10001
ACTOR = {"id": 1, "username": "executor_w4a", "role": "admin"}


def _setup_synthetic_db(db_path: str) -> None:
    """Bangun DB kosong murni dari _create_database (0 _seed_data) dengan COA/master/prefix sintetik."""
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO schema_version (version, notes) VALUES (?, ?)",
            (SCHEMA_VERSION_INT, "wave4a-zero-contamination"),
        )
        c.execute(
            "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, 'CAB-SYN', 'Cabang Sintetik', 1)",
            (BRANCH_ID,),
        )
        settings_rows = [
            ("current_branch_id", str(BRANCH_ID)),
            ("head_branch_id", str(BRANCH_ID)),
            ("inv_enabled", "1"),
            ("inv_coa_persediaan", "9101"),
            ("inv_coa_hpp", "9501"),
            ("akun_beban_selisih_persediaan", "9601"),
            ("akun_pendapatan_lain", "9401"),
            ("akun_pendapatan_utama", "9401"),
        ]
        for k, v in settings_rows:
            c.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (901, 'CAT-BS-D', 'Aset Sintetik', 'D', 'BS', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (902, 'CAT-PL-D', 'Beban Sintetik', 'D', 'PL', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (903, 'CAT-PL-K', 'Pendapatan Sintetik', 'K', 'PL', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (904, 'CAT-BS-K', 'Liabilitas Sintetik', 'K', 'BS', ?)",
            (BRANCH_ID,),
        )

        coa_rows = [
            ("9101", "Persediaan Sintetik", 901, None),
            ("9501", "HPP Sintetik", 902, "ROLE_COGS"),
            ("9601", "Beban Selisih Sintetik", 902, None),
            ("9401", "Pendapatan Lain Sintetik", 903, "ROLE_REVENUE_OTHER"),
            ("9201", "Hutang Usaha Sintetik", 904, None),
        ]
        for kode, nama, cat_id, anchor_1 in coa_rows:
            c.execute(
                "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1) "
                "VALUES (?, ?, ?, 1, 1, ?, ?)",
                (kode, nama, cat_id, BRANCH_ID, anchor_1),
            )

        rules = [
            ("inv_movement", "Inventory Movement", "XMV", 4, "monthly", "inv_movements", "kode"),
            ("inv_stocktake", "Stock Opname", "XOP", 4, "monthly", "inv_stocktakes", "kode"),
            ("journal", "Jurnal", "XJR", 4, "monthly", "journal_header", "kode"),
            ("purchase_invoice", "Faktur Beli", "XPB", 4, "monthly", "purchase_invoices", "kode"),
            ("sales_invoice", "Faktur Jual", "XPJ", 4, "monthly", "sales_invoices", "kode"),
            ("payment", "Payment", "XPY", 4, "monthly", "journal_header", "kode"),
        ]
        for ent, lbl, pfx, pad, ptype, tbl, col in rules:
            c.execute(
                "INSERT INTO numbering_rules "
                "(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
                (ent, lbl, pfx, pad, ptype, tbl, col),
            )

        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, branch_id) "
            "VALUES ('KAT-SYN', 'Kategori Sintetik', '9101', '9501', '9401', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-A', 'Gudang A Sintetik', 'GUDANG_UTAMA', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-B', 'Gudang B Sintetik', 'GUDANG_CABANG', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-FISIK', 'Barang Fisik Sintetik', 'FISIK', 'KAT-SYN', 'UNIT', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-RAKIT', 'Barang Rakitan Sintetik', 'RAKITAN', 'KAT-SYN', 'SET', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) "
            "VALUES ('PRY-01', 'Proyek Sintetik 01', 'Aktif', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO vendors (kode, nama, is_active, branch_id) "
            "VALUES ('SUP-SYN', 'Vendor Sintetik', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO customers (kode, nama, is_active, branch_id) "
            "VALUES ('CLN-SYN', 'Customer Sintetik', 1, ?)",
            (BRANCH_ID,),
        )


@pytest.fixture()
def env_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave4a_synth.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    import sqlite3
    from core.db_adapter import _SQLiteAdapter

    conn = sqlite3.connect(str(db_file))
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.commit()
    conn.close()

    invalidate_schema_cache()
    _setup_synthetic_db(str(db_file))
    yield str(db_file)
    invalidate_schema_cache()


def test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot(env_db):
    res_in = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-10",
            jenis="IN",
            location_kode="LOC-A",
            lines=[
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("5"),
                    harga_satuan=Decimal("10000"),
                    no_lot=None,
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR,
    )
    res_adj = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-10",
            jenis="ADJ+",
            location_kode="LOC-A",
            lines=[
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("2"),
                    harga_satuan=Decimal("10000"),
                    no_lot="   ",
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with db() as c:
        lot_count = c.execute("SELECT COUNT(*) FROM inv_lots").scalar()
        assert lot_count == 0
        line_in = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_in["kode"],)
        ).fetchone())
        line_adj = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_adj["kode"],)
        ).fetchone())
        assert line_in["lot_id"] is None
        assert line_adj["lot_id"] is None
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("7")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("7")
        assert vv == 7_000_000


def test_02_out_and_adj_minus_without_lot_on_non_lot_stock(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("10"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("10"), total_value_sen=10_000_000)

    res_out = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-11",
            jenis="OUT",
            location_kode="LOC-A",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("4"), no_lot=None)],
        ),
        idempotency_key=None,
        user=ACTOR,
    )
    res_adj = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-11",
            jenis="ADJ-",
            location_kode="LOC-A",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("1"), no_lot="   ")],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with db() as c:
        assert c.execute("SELECT COUNT(*) FROM inv_lots").scalar() == 0
        line_out = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_out["kode"],)
        ).fetchone())
        line_adj = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_adj["kode"],)
        ).fetchone())
        assert line_out["lot_id"] is None
        assert line_adj["lot_id"] is None
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("5")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("5")
        assert vv == 5_000_000


def test_03_out_with_explicit_lot_validation_and_atomicity(env_db):
    create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-12",
            jenis="IN",
            location_kode="LOC-A",
            lines=[
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("6"),
                    harga_satuan=Decimal("10000"),
                    no_lot="LOT-EXP-01",
                ),
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("10"),
                    harga_satuan=Decimal("10000"),
                    no_lot="LOT-EXP-02",
                ),
            ],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with pytest.raises(HTTPException) as exc_missing:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-12",
                jenis="OUT",
                location_kode="LOC-A",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"), no_lot="LOT-TIDAK-ADA")],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc_missing.value.status_code in (400, 409)

    with pytest.raises(HTTPException) as exc_insufficient:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-12",
                jenis="OUT",
                location_kode="LOC-A",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("8"), no_lot="LOT-EXP-01")],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc_insufficient.value.status_code in (400, 409)

    with db() as c:
        lot1 = row(c.execute("SELECT qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-01'").fetchone())
        lot2 = row(c.execute("SELECT qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-02'").fetchone())
        assert Decimal(str(lot1["qty_sisa"])) == Decimal("6")
        assert Decimal(str(lot2["qty_sisa"])) == Decimal("10")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("16")
        assert vv == 16_000_000

    res_ok = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-12",
            jenis="OUT",
            location_kode="LOC-A",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("4"), no_lot="LOT-EXP-01")],
        ),
        idempotency_key=None,
        user=ACTOR,
    )
    with db() as c:
        lot1 = row(c.execute("SELECT id, qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-01'").fetchone())
        lot2 = row(c.execute("SELECT qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-02'").fetchone())
        ln = row(c.execute("SELECT lot_id FROM inv_movement_lines WHERE header_kode=?", (res_ok["kode"],)).fetchone())
        assert Decimal(str(lot1["qty_sisa"])) == Decimal("2")
        assert Decimal(str(lot2["qty_sisa"])) == Decimal("10")
        assert ln["lot_id"] == lot1["id"]


def test_04_transfer_same_location_rejected(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)

    with pytest.raises(HTTPException) as exc:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-13",
                jenis="TRANSFER",
                location_kode="LOC-A",
                target_location_kode="LOC-A",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"))],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc.value.status_code == 400


def test_05_transfer_with_cost_center_or_target_cost_center_rejected(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)

    with pytest.raises(HTTPException) as exc1:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-13",
                jenis="TRANSFER",
                location_kode="LOC-A",
                target_location_kode="LOC-B",
                cost_center="PRY-01",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"))],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc1.value.status_code == 400
    assert "OUT" in exc1.value.detail and "Pengembalian Material Proyek" in exc1.value.detail

    with pytest.raises(HTTPException) as exc2:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-13",
                jenis="TRANSFER",
                location_kode="LOC-A",
                target_location_kode="LOC-B",
                target_cost_center="PRY-01",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"))],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc2.value.status_code == 400
    assert "OUT" in exc2.value.detail and "Pengembalian Material Proyek" in exc2.value.detail


def test_06_transfer_valid_zero_gl_journal(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("10"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("10"), total_value_sen=10_000_000)

    res = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-14",
            jenis="TRANSFER",
            location_kode="LOC-A",
            target_location_kode="LOC-B",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("4"))],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with db() as c:
        stk_a = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        stk_b = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-B' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk_a["stok_qty"])) == Decimal("6")
        assert Decimal(str(stk_b["stok_qty"])) == Decimal("4")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("10")
        assert vv == 10_000_000
        jnl_count = c.execute(
            "SELECT COUNT(*) FROM journal_header WHERE source_type='inv_movements' AND source_kode=?",
            (res["kode"],),
        ).scalar()
        assert jnl_count == 0


def test_07_void_movement_relational_parent_guards_and_audit_log(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("20"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("20"), total_value_sen=20_000_000)

        # Parent records dengan prefix sintetik non-standar
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, location_kode, branch_id) "
            "VALUES ('XOP-2611-001', '2026-11-15', 'POSTED', 'LOC-A', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, status, location_kode, branch_id) "
            "VALUES ('XPB-2611-001', '2026-11-15', 'SUP-SYN', 'OUTSTANDING', 'LOC-A', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO sales_invoices (kode, tanggal, customer_kode, status, location_kode, branch_id, anchor_1) "
            "VALUES ('XPJ-2611-001', '2026-11-15', 'CLN-SYN', 'OUTSTANDING', 'LOC-A', ?, NULL)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO sales_invoices (kode, tanggal, customer_kode, status, location_kode, branch_id, anchor_1) "
            "VALUES ('XPJ-2611-002', '2026-11-15', 'CLN-SYN', 'LUNAS', 'LOC-A', ?, 'DIRECT_CASH')",
            (BRANCH_ID,),
        )

        # Movements linked to those parent docs + manual movement
        parent_mvs = [
            ("XMV-STK", "ADJ-", "XOP-2611-001"),
            ("XMV-RET", "IN", "RETURN-XMV-RET"),
            ("XMV-PINV", "IN", "INV-XPB-2611-001"),
            ("XMV-SINV", "OUT", "INV-XPJ-2611-001"),
            ("XMV-POS", "OUT", "INV-XPJ-2611-002"),
            ("XMV-MAN", "OUT", "MANUAL-NOTE-01"),
        ]
        for mk, jns, ref in parent_mvs:
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, location_kode, branch_id) "
                "VALUES (?, '2026-11-15', ?, ?, 'POSTED', 'LOC-A', ?)",
                (mk, jns, ref, BRANCH_ID),
            )
            c.execute(
                "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, location_kode, branch_id) "
                "VALUES (?, 1, 'ITM-FISIK', NULL, 1, 1000000, 1000000, 'LOC-A', ?)",
                (mk, BRANCH_ID),
            )

    expected_blocks = [
        ("XMV-STK", "Stock Opname"),
        ("XMV-RET", "Pengembalian Material Proyek"),
        ("XMV-PINV", "Faktur Pembelian"),
        ("XMV-SINV", "Faktur Penjualan"),
        ("XMV-POS", "Penjualan Kas Langsung"),
    ]
    for mk, expected_phrase in expected_blocks:
        with pytest.raises(HTTPException) as exc:
            void_movement(mk, VoidBody(void_reason="Coba void langsung"), user=ACTOR)
        assert exc.value.status_code == 409
        assert expected_phrase in exc.value.detail

    # Manual movement void succeeds and writes audit_log
    res = void_movement("XMV-MAN", VoidBody(void_reason="Koreksi manual"), user=ACTOR)
    assert res == {"ok": True}

    with db() as c:
        mv_row = row(c.execute("SELECT status, void_reason, void_by FROM inv_movements WHERE kode='XMV-MAN'").fetchone())
        assert mv_row["status"] == "VOID"
        aud = row(c.execute(
            "SELECT table_name, record_id, action, old_value, new_value, user "
            "FROM audit_log WHERE table_name='inv_movements' AND record_id='XMV-MAN'"
        ).fetchone())
        assert aud is not None
        assert aud["action"] == "UPDATE"
        assert aud["user"] == ACTOR["username"]
        assert json.loads(aud["old_value"]) == {"status": "POSTED"}
        new_val = json.loads(aud["new_value"])
        assert new_val["status"] == "VOID"
        assert new_val["void_reason"] == "Koreksi manual"
        assert new_val["void_by"] == ACTOR["username"]


def test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock(env_db):
    # Case A: stok gudang 0 saat ghost movement diposting
    with db() as c:
        mvs_zero = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="XPB-2611-101",
            tanggal="2026-11-16",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 3.0,
                    "cost_center": "PRY-01",
                    "total_line": 9_900_000,
                }
            ],
            actor="executor_w4a",
        )
        assert len(mvs_zero) == 2

    with db() as c:
        # Void urutan LIFO (OUT lalu IN)
        for mk in reversed(mvs_zero):
            _void_movement_core(
                c,
                movement_kode=mk,
                void_reason="Cascade void faktur proyek nol stok",
                branch_id=BRANCH_ID,
                void_by="executor_w4a",
                allow_source_cascade=True,
            )
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("0")
        assert vv == 0
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("0")

    # Case B: ada stok gudang lain (5 unit @ Rp 10.000 = 5_000_000 sen),
    # sedangkan ghost movement bernilai lebih besar (9_900_000 sen).
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)
        mvs_nonzero = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="XPB-2611-102",
            tanggal="2026-11-16",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 3.0,
                    "cost_center": "PRY-01",
                    "total_line": 9_900_000,
                }
            ],
            actor="executor_w4a",
        )
        assert len(mvs_nonzero) == 2

    with db() as c:
        # Void urutan IN dulu baru OUT (uji bebas urutan saat stok gudang mencukupi)
        for mk in mvs_nonzero:
            _void_movement_core(
                c,
                movement_kode=mk,
                void_reason="Cascade void faktur proyek dengan stok gudang lain",
                branch_id=BRANCH_ID,
                void_by="executor_w4a",
                allow_source_cascade=True,
            )
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("5")
        assert vv == 5_000_000
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("5")


def test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard(env_db):
    with db() as c:
        mvs_in = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="XPB-2611-201",
            tanggal="2026-11-17",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 5.0,
                    "total_line": 5_000_000,
                },
                {
                    "line_id": 2,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 2.0,
                    "cost_center": "PRY-01",
                    "total_line": 2_000_000,
                },
            ],
            actor="executor_w4a",
        )
        jnl_sink = []
        mvs_out = execute_invoice_inventory_flow(
            c,
            direction="OUT",
            invoice_kode="XPJ-2611-201",
            tanggal="2026-11-17",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 2.0,
                }
            ],
            actor="executor_w4a",
            journal_lines=jnl_sink,
        )
        all_mvs = mvs_in + mvs_out
        assert len(all_mvs) == 4
        for mk in all_mvs:
            ln = row(c.execute(
                "SELECT location_kode FROM inv_movement_lines WHERE header_kode = ?", (mk,)
            ).fetchone())
            assert ln["location_kode"] == "LOC-A"

        # Item RAKITAN dengan stok fisik 3 tapi valuasi Rp 0 wajib ditolak HTTP 400
        upsert_stock_balance(c, item_kode="ITM-RAKIT", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("3"))
        with pytest.raises(HTTPException) as exc_rakit:
            execute_invoice_inventory_flow(
                c,
                direction="OUT",
                invoice_kode="XPJ-2611-202",
                tanggal="2026-11-17",
                location_kode="LOC-A",
                lines_data=[
                    {
                        "line_id": 1,
                        "inv_item_kode": "ITM-RAKIT",
                        "qty": 1.0,
                    }
                ],
                actor="executor_w4a",
                journal_lines=[],
            )
        assert exc_rakit.value.status_code == 400
