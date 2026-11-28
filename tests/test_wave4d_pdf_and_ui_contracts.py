"""Zero-Contamination tests for Wave 4D: PDF Movement Voucher, Inventory Read Contracts, and Ghost Movement Hardening."""

from __future__ import annotations

import html
import json
import os
import sqlite3
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.inventory_valuation import execute_invoice_inventory_flow, get_branch_valuation
from migrations.runner import _create_database
from routes.inventory_api import (
    MovementInput,
    MovementLineInput,
    VoidBody,
    _is_paired_ghost_movement,
    _void_movement_core,
    create_movement,
    router as inventory_router,
    void_movement,
)
from routes.report_pdf_api import (
    _inventory_movement_context,
    router as report_pdf_router,
)


def _create_clean_ddl_db(db_file: str) -> None:
    """Bangun DB baru murni dari _create_database tanpa _seed_data (Zero-Contamination)."""
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.commit()
    conn.close()


@pytest.fixture()
def wave4d_env(tmp_path, monkeypatch):
    db_file = str(tmp_path / "wave4d_clean.db")
    _create_clean_ddl_db(db_file)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    with db() as c:
        # 2 cabang untuk uji isolasi lintas cabang
        c.execute(
            "INSERT INTO branches (branch_id, kode, nama, alamat, kota, telp, hp, is_active) "
            "VALUES (10001, 'BR-SYN-A', 'Cabang Sintetik Alpha', 'Jl. Uji 1', 'Bandung', '022-111', '08111', 1)"
        )
        c.execute(
            "INSERT INTO branches (branch_id, kode, nama, alamat, kota, telp, hp, is_active) "
            "VALUES (10002, 'BR-SYN-B', 'Cabang Sintetik Beta', 'Jl. Uji 2', 'Surabaya', '031-222', '08222', 1)"
        )

        # Settings minimal (branch aktif 10001, inv_enabled = 1) & modul M-146 aktif
        c.execute("INSERT INTO settings (key, value) VALUES ('current_branch_id', '10001')")
        c.execute("INSERT INTO settings (key, value) VALUES ('head_branch_id', '10001')")
        c.execute("INSERT INTO settings (key, value) VALUES ('inv_enabled', '1')")
        c.execute("INSERT INTO module_registry (module_key, label, is_active, branch_id) VALUES ('M-146', 'Inventori', 1, 10001)")

        # Numbering rule non-konvensional untuk inv_movement
        c.execute(
            "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES ('inv_movement', 'Mutasi Uji', 'SMV', 3, 'monthly', 'inv_movements', 'kode', 1)"
        )

        # Kategori & COA sintetik (non-konvensional)
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (901, 'SYN-BS-D', 'Aset Sintetik', 'D', 'BS', 10001)"
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (902, 'SYN-PL-D', 'Beban Sintetik', 'D', 'PL', 10001)"
        )
        c.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('SYN-COA-INV', 'Persediaan Sintetik', 901, 1, 1, 10001)"
        )
        c.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES ('SYN-COA-HPP', 'HPP Sintetik', 902, 1, 1, 10001)"
        )

        # Kategori inventori & lokasi gudang (LOC-A, LOC-B di 10001; LOC-C di 10002)
        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
            "VALUES ('SYN-CAT-01', 'Kategori Sintetik', 'SYN-COA-INV', 'SYN-COA-HPP', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-A', 'Gudang Sintetik A', 'GUDANG_UTAMA', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-B', 'Gudang Sintetik B', 'GUDANG_CABANG', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-C', 'Gudang Sintetik C', 'GUDANG_CABANG', 1, 10002)"
        )

        # Cost center sintetik
        c.execute(
            "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) "
            "VALUES ('SYN-CC-01', 'Proyek Sintetik 01', 'Aktif', 1, 10001)"
        )

        # Master item sintetik
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('SYN-ITM-01', 'Barang Uji Satu', 'FISIK', 'SYN-CAT-01', 'Unit', 1000000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('SYN-ITM-02', 'Barang Uji Dua', 'FISIK', 'SYN-CAT-01', 'Box', 500000, 1, 10001)"
        )

    app = FastAPI()
    app.dependency_overrides[get_current_user] = lambda: {"username": "tester_w4d", "role": "owner"}
    app.include_router(inventory_router)
    app.include_router(report_pdf_router)
    client = TestClient(app)

    yield {"client": client, "db_file": db_file}

    invalidate_schema_cache()


def test_movement_voucher_pdf_all_5_types_and_location_resolution(wave4d_env):
    """Uji _inventory_movement_context & preview_movement_voucher untuk 5 jenis mutasi."""
    client = wave4d_env["client"]

    movements = [
        ("SMV-2611-001", "IN", "LOC-A", None, "REF-IN-1", "Terima barang"),
        ("SMV-2611-002", "OUT", "LOC-A", None, "REF-OUT-1", "Kirim barang"),
        ("SMV-2611-003", "TRANSFER", "LOC-A", json.dumps({"target_location_kode": "LOC-B"}), "REF-TRF-1", "Pindah gudang"),
        ("SMV-2611-004", "ADJ+", "LOC-A", None, "REF-ADJP-1", "Surplus fisik"),
        ("SMV-2611-005", "ADJ-", "LOC-A", None, "REF-ADJM-1", "Defisit fisik"),
        ("SMV-2611-006", "TRANSFER", "LOC-A", "{invalid-json", "REF-TRF-BAD", "Transfer json rusak"),
    ]

    with db() as c:
        for kode, jenis, loc, link_01, ref_dok, ket in movements:
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, keterangan, branch_id, location_kode, link_01) "
                "VALUES (?, '2026-11-25', ?, ?, 'POSTED', ?, 10001, ?, ?)",
                (kode, jenis, ref_dok, ket, loc, link_01),
            )
            # Sengaja location_kode = NULL di baris untuk menguji fallback ke header
            c.execute(
                "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                "VALUES (?, 1, 'SYN-ITM-01', 4.0, 1000000, 4000000, 'Baris uji', 10001, NULL)",
                (kode,),
            )

    expected = {
        "SMV-2611-001": ("Bukti Penerimaan Barang (Mutasi Masuk)", "MASUK", "LOC-A"),
        "SMV-2611-002": ("Surat Jalan (Mutasi Keluar)", "KELUAR", "LOC-A"),
        "SMV-2611-003": ("Bukti Transfer Barang Antar-Gudang", "TRANSFER", "LOC-A -> LOC-B"),
        "SMV-2611-004": ("Bukti Penyesuaian Stok (Surplus / ADJ+)", "PENYESUAIAN MASUK (ADJ+)", "LOC-A"),
        "SMV-2611-005": ("Bukti Penyesuaian Stok (Defisit / ADJ-)", "PENYESUAIAN KELUAR (ADJ-)", "LOC-A"),
        "SMV-2611-006": ("Bukti Transfer Barang Antar-Gudang", "TRANSFER", "LOC-A"),
    }

    with db() as c:
        for kode, (exp_title, exp_label, exp_row_loc) in expected.items():
            ctx = _inventory_movement_context(c, kode, generated_by="TESTER")
            doc = ctx["document"]
            assert doc["title"] == exp_title
            meta_map = {m["label"]: m["value"] for m in doc["metadata"]}
            assert meta_map["Jenis Mutasi"] == exp_label
            assert ctx["rows"][0]["lokasi"] == exp_row_loc

            if kode == "SMV-2611-003":
                assert meta_map["Lokasi Asal"] == "LOC-A"
                assert meta_map["Lokasi Tujuan"] == "LOC-B"

    # Uji render PDF & HTML nyata lewat endpoint preview_movement_voucher
    for kode, (exp_title, exp_label, exp_row_loc) in expected.items():
        pdf_res = client.get(f"/api/inventory/movements/{kode}/voucher-preview?output_format=PDF")
        assert pdf_res.status_code == 200, pdf_res.text
        assert pdf_res.headers["content-type"].startswith("application/pdf")
        assert pdf_res.content.startswith(b"%PDF")

        html_res = client.get(f"/api/inventory/movements/{kode}/voucher-preview?output_format=HTML")
        assert html_res.status_code == 200, html_res.text
        html_text = html.unescape(html_res.text)
        assert exp_title in html_text
        assert exp_label in html_text
        assert exp_row_loc in html_text


def test_list_items_location_filter_and_branch_isolation(wave4d_env):
    """Uji GET /inv/items dengan dan tanpa location_kode serta isolasi antar cabang."""
    client = wave4d_env["client"]

    with db() as c:
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-01', 'LOC-A', 10001, 10.0)"
        )
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-01', 'LOC-B', 10001, 5.0)"
        )
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-02', 'LOC-A', 10001, 7.0)"
        )
        # Cabang 10002 memiliki saldo terpisah di LOC-C
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('SYN-ITM-01', 'LOC-C', 10002, 99.0)"
        )

    # 1. Cabang 10001 tanpa location_kode -> agregat cabang (LOC-A + LOC-B)
    res_all = client.get("/inv/items")
    assert res_all.status_code == 200
    by_kode_all = {item["kode"]: item["stok_qty"] for item in res_all.json()}
    assert by_kode_all["SYN-ITM-01"] == 15.0
    assert by_kode_all["SYN-ITM-02"] == 7.0

    # 2. Cabang 10001 dengan location_kode=LOC-A
    res_a = client.get("/inv/items?location_kode=LOC-A")
    assert res_a.status_code == 200
    by_kode_a = {item["kode"]: item["stok_qty"] for item in res_a.json()}
    assert by_kode_a["SYN-ITM-01"] == 10.0
    assert by_kode_a["SYN-ITM-02"] == 7.0

    # 3. Cabang 10001 dengan location_kode=LOC-B (SYN-ITM-02 tidak ada di LOC-B -> 0)
    res_b = client.get("/inv/items?location_kode=LOC-B")
    assert res_b.status_code == 200
    by_kode_b = {item["kode"]: item["stok_qty"] for item in res_b.json()}
    assert by_kode_b["SYN-ITM-01"] == 5.0
    assert by_kode_b["SYN-ITM-02"] == 0.0

    # 4. Pindah ke cabang 10002 -> isolasi branch_id
    with db() as c:
        c.execute("UPDATE settings SET value = '10002' WHERE key = 'current_branch_id'")

    res_br2 = client.get("/inv/items")
    assert res_br2.status_code == 200
    by_kode_br2 = {item["kode"]: item["stok_qty"] for item in res_br2.json()}
    assert by_kode_br2["SYN-ITM-01"] == 99.0
    assert by_kode_br2["SYN-ITM-02"] == 0.0

    res_br2_loc_a = client.get("/inv/items?location_kode=LOC-A")
    assert res_br2_loc_a.status_code == 200
    by_kode_br2_a = {item["kode"]: item["stok_qty"] for item in res_br2_loc_a.json()}
    assert by_kode_br2_a["SYN-ITM-01"] == 0.0
    assert by_kode_br2_a["SYN-ITM-02"] == 0.0


def test_list_stocktakes_jumlah_item_and_branch_isolation(wave4d_env):
    """Uji GET /inv/stocktakes mengembalikan jumlah_item eksak (0, 1, 3) & isolasi cabang."""
    client = wave4d_env["client"]

    with db() as c:
        # Item ke-3 untuk baris ke-3 pada stocktake 3-baris
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('SYN-ITM-03', 'Barang Uji Tiga', 'FISIK', 'SYN-CAT-01', 'Pcs', 200000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-000', '2026-11-25', 'DRAFT', 'Nol baris', 10001, 'LOC-A')"
        )
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-001', '2026-11-25', 'DRAFT', 'Satu baris', 10001, 'LOC-A')"
        )
        c.execute(
            "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
            "VALUES ('SST-2611-001', 1, 'SYN-ITM-01', 10, 10, 1000000, 10001, 'LOC-A')"
        )
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-003', '2026-11-25', 'DRAFT', 'Tiga baris', 10001, 'LOC-A')"
        )
        for idx, item_kode in enumerate(("SYN-ITM-01", "SYN-ITM-02", "SYN-ITM-03"), start=1):
            c.execute(
                "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
                "VALUES ('SST-2611-003', ?, ?, 5, 5, 500000, 10001, 'LOC-A')",
                (idx, item_kode),
            )

        # Cabang 10002 (harus terisolasi)
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, keterangan, branch_id, location_kode) "
            "VALUES ('SST-2611-999', '2026-11-25', 'DRAFT', 'Cabang Beta', 10002, 'LOC-C')"
        )
        for idx, item_kode in enumerate(("SYN-ITM-01", "SYN-ITM-02"), start=1):
            c.execute(
                "INSERT INTO inv_stocktake_lines (header_kode, id, inv_item_kode, qty_sistem, qty_fisik, harga_wa, branch_id, location_kode) "
                "VALUES ('SST-2611-999', ?, ?, 2, 2, 500000, 10002, 'LOC-C')",
                (idx, item_kode),
            )

    res = client.get("/inv/stocktakes")
    assert res.status_code == 200
    data = res.json()
    kodes = {r["kode"]: r["jumlah_item"] for r in data}
    assert "SST-2611-999" not in kodes
    assert kodes == {
        "SST-2611-000": 0,
        "SST-2611-001": 1,
        "SST-2611-003": 3,
    }


def test_paired_ghost_movement_hardening(wave4d_env):
    """Uji _is_paired_ghost_movement membedakan mutasi manual berjurnal vs Ghost Movement."""
    user = {"username": "tester_w4d"}

    # A. Mutasi manual IN lalu OUT dengan ref_dokumen + cost_center + location_kode sama
    #    Keduanya membuat jurnal GL (source_type='inv_movements').
    res_in = create_movement(
        MovementInput(
            tgl_transaksi="2026-11-25",
            jenis="IN",
            location_kode="LOC-A",
            ref_dokumen="REF-MANUAL-SYNC",
            cost_center="SYN-CC-01",
            keterangan="Manual IN berjurnal",
            lines=[MovementLineInput(inv_item_kode="SYN-ITM-01", qty=Decimal("5"), harga_satuan=Decimal("10000"))],
        ),
        idempotency_key=None,
        user=user,
    )
    mv_in_kode = res_in["kode"]

    res_out = create_movement(
        MovementInput(
            tgl_transaksi="2026-11-25",
            jenis="OUT",
            location_kode="LOC-A",
            ref_dokumen="REF-MANUAL-SYNC",
            cost_center="SYN-CC-01",
            keterangan="Manual OUT berjurnal",
            lines=[MovementLineInput(inv_item_kode="SYN-ITM-01", qty=Decimal("2"))],
        ),
        idempotency_key=None,
        user=user,
    )
    mv_out_kode = res_out["kode"]

    with db() as c:
        mv_in = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (mv_in_kode,)).fetchone())
        mv_out = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (mv_out_kode,)).fetchone())
        assert _is_paired_ghost_movement(c, mv_in, 10001) is False
        assert _is_paired_ghost_movement(c, mv_out, 10001) is False
        qty_before, val_before = get_branch_valuation(c, "SYN-ITM-01", 10001)
        assert qty_before == Decimal("3")
        assert val_before == 3_000_000

    # Void manual OUT -> harus membalik valuasi (kembali ke qty 5, nilai 50.000 Rp = 5_000_000 sen)
    void_movement(mv_out_kode, VoidBody(void_reason="Uji void manual berjurnal"), user=user)
    with db() as c:
        qty_after, val_after = get_branch_valuation(c, "SYN-ITM-01", 10001)
        assert qty_after == Decimal("5")
        assert val_after == 5_000_000

    # B. Pasangan Ghost Movement dari execute_invoice_inventory_flow (0 jurnal di journal_header)
    with db() as c:
        ghost_codes = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="PINV-SYN-01",
            tanggal="2026-11-25",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "SYN-ITM-01",
                    "qty": 4,
                    "total_line": 4_000_000,
                    "cost_center": "SYN-CC-01",
                }
            ],
            actor="tester_w4d",
            ref_prefix="PINV",
        )
        assert len(ghost_codes) == 2
        g_in_kode, g_out_kode = ghost_codes
        g_in = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (g_in_kode,)).fetchone())
        g_out = dict(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (g_out_kode,)).fetchone())

        j_cnt = c.execute(
            "SELECT COUNT(*) FROM journal_header WHERE source_type = 'inv_movements' AND source_kode IN (?, ?)",
            (g_in_kode, g_out_kode),
        ).scalar()
        assert j_cnt == 0
        assert _is_paired_ghost_movement(c, g_in, 10001) is True
        assert _is_paired_ghost_movement(c, g_out, 10001) is True

        qty_before_ghost, val_before_ghost = get_branch_valuation(c, "SYN-ITM-01", 10001)
        _void_movement_core(c, g_out_kode, "Cascade void ghost OUT", 10001, void_by="tester_w4d", allow_source_cascade=True)
        _void_movement_core(c, g_in_kode, "Cascade void ghost IN", 10001, void_by="tester_w4d", allow_source_cascade=True)
        qty_after_ghost, val_after_ghost = get_branch_valuation(c, "SYN-ITM-01", 10001)
        assert qty_after_ghost == qty_before_ghost
        assert val_after_ghost == val_before_ghost
