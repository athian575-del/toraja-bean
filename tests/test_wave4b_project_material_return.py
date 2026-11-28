"""
tests/test_wave4b_project_material_return.py
Zero-Contamination regression & contract test suite for Wave 4B:
Project Material Return-to-Stock (`routes/inventory_return_api.py`).

Dibangun murni dari DDL kosong (`_create_database`, tanpa `_seed_data`)
dengan data sintetik non-konvensional dan dua cabang terisolasi.
"""

from decimal import Decimal
import json
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.inventory_return_api import router as inventory_return_router


BRANCH_1 = 10101
BRANCH_2 = 20202
ACTOR = "auditor_wave4b"


@pytest.fixture()
def wave4b_env(tmp_path, monkeypatch):
    """Siapkan database SQLite bersih dari `_create_database` (0 `_seed_data`) + TestClient."""
    db_file = tmp_path / "wave4b_isolated.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    invalidate_schema_cache()

    raw_conn = sqlite3.connect(str(db_file), isolation_level="IMMEDIATE", timeout=30.0)
    raw_conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(raw_conn)
    _create_database(adapter)
    raw_conn.execute("PRAGMA foreign_keys = ON")

    # Versi skema sudah diisi oleh _create_database; pastikan tersedia jika belum ada
    adapter.execute(
        "INSERT OR IGNORE INTO schema_version (version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "wave4b_zero_contamination"),
    )

    # Dua cabang sintetik
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (BRANCH_1, "BR-SYN-01", "Cabang Sintetik Satu"),
    )
    adapter.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (BRANCH_2, "BR-SYN-02", "Cabang Sintetik Dua"),
    )

    # Settings node awal -> default ke Cabang 2 agar uji lintas-cabang langsung aktif
    settings_rows = [
        ("head_branch_id", str(BRANCH_1)),
        ("current_branch_id", str(BRANCH_2)),
        ("inv_enabled", "1"),
        ("inv_coa_persediaan", "BS-INV-GLOB"),
        ("inv_coa_hpp", "PL-HPP-GLOB"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    # Penomoran sintetik non-konvensional (tidak memakai prefix bawaan 'IVM')
    adapter.execute(
        """INSERT INTO numbering_rules
               (entity_name, label, prefix, sequence_padding, period_type,
                table_name, column_name, current_sequence, last_period, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, 0, '', 1)""",
        ("inv_movement", "Mutasi Sintetik", "SYNMV", 4, "monthly", "inv_movements", "kode"),
    )

    # Kategori COA (BS & PL)
    adapter.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
        "VALUES (1, 'CAT-BS-SYN', 'Aset Sintetik', 'D', 'BS', ?)",
        (BRANCH_1,),
    )
    adapter.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
        "VALUES (2, 'CAT-PL-SYN', 'Beban Sintetik', 'D', 'PL', ?)",
        (BRANCH_1,),
    )

    # Master COA sintetik (leaf & non-leaf)
    coa_rows = [
        ("BS-INV-GLOB", "Persediaan Global Sintetik", 1, 1, 1, BRANCH_1),
        ("PL-HPP-GLOB", "HPP Global Sintetik", 2, 1, 1, BRANCH_1),
        ("BS-INV-CAT", "Persediaan Khusus Sintetik", 1, 1, 1, BRANCH_1),
        ("PL-HPP-CAT", "HPP Khusus Sintetik", 2, 1, 1, BRANCH_1),
        ("BS-PARENT", "Induk Persediaan Sintetik", 1, 0, 1, BRANCH_1),
        ("PL-PARENT", "Induk HPP Sintetik", 2, 0, 1, BRANCH_1),
    ]
    for kode, nama, cat_id, is_leaf, is_active, b_id in coa_rows:
        adapter.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (kode, nama, cat_id, is_leaf, is_active, b_id),
        )

    # Cost centers (proyek) di kedua cabang + satu non-aktif
    cc_rows = [
        ("PRJ-A1", "Proyek Cabang Satu", 1, BRANCH_1),
        ("PRJ-B1", "Proyek Cabang Dua Utama", 1, BRANCH_2),
        ("PRJ-B2", "Proyek Cabang Dua Lain", 1, BRANCH_2),
        ("PRJ-B3", "Proyek Cabang Dua Tanpa OUT", 1, BRANCH_2),
        ("PRJ-B-OFF", "Proyek Nonaktif", 0, BRANCH_2),
    ]
    for kode, nama, is_act, b_id in cc_rows:
        adapter.execute(
            "INSERT INTO cost_centers (kode, nama, is_active, branch_id) VALUES (?, ?, ?, ?)",
            (kode, nama, is_act, b_id),
        )

    # Lokasi gudang di kedua cabang + satu non-aktif
    loc_rows = [
        ("GDG-A1", "Gudang Cabang Satu", 1, BRANCH_1),
        ("GDG-B1", "Gudang Cabang Dua", 1, BRANCH_2),
        ("GDG-B-OFF", "Gudang Nonaktif", 0, BRANCH_2),
    ]
    for kode, nama, is_act, b_id in loc_rows:
        adapter.execute(
            "INSERT INTO inv_locations (kode, nama, is_active, branch_id) VALUES (?, ?, ?, ?)",
            (kode, nama, is_act, b_id),
        )

    # Kategori inventori sintetik
    cat_rows = [
        ("KTG-GEN", "Kategori Umum Tanpa Override", None, None, BRANCH_1),
        ("KTG-KHUSUS", "Kategori COA Khusus", "BS-INV-CAT", "PL-HPP-CAT", BRANCH_1),
        ("KTG-BAD-LEAF", "Kategori COA Non-Leaf", "BS-PARENT", "PL-HPP-CAT", BRANCH_1),
    ]
    for kode, nama, c_pers, c_hpp, b_id in cat_rows:
        adapter.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, branch_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (kode, nama, c_pers, c_hpp, b_id),
        )

    # Item didaftarkan di BRANCH_1 dengan nilai global harga_beli_wa yang sengaja diracuni
    # agar terbukti endpoint tidak lagi membaca inv_items.harga_beli_wa maupun memfilter inv_items.branch_id.
    item_rows = [
        ("MAT-X1", "Material Valuasi Per Cabang", "FISIK", "KTG-GEN", "KG", 9_999_900, BRANCH_1),
        ("MAT-GHOST", "Material Ghost Fallback OUT", "FISIK", "KTG-GEN", "PCS", 8_888_800, BRANCH_1),
        ("MAT-NOVAL", "Material Tanpa Valuasi dan OUT", "FISIK", "KTG-GEN", "PCS", 7_777_700, BRANCH_1),
        ("MAT-KHUSUS", "Material Kategori COA Khusus", "FISIK", "KTG-KHUSUS", "PCS", 0, BRANCH_1),
        ("MAT-BADLEAF", "Material Kategori Non-Leaf", "FISIK", "KTG-BAD-LEAF", "PCS", 0, BRANCH_1),
        ("SVC-01", "Jasa Proyek", "JASA", "KTG-GEN", "JAM", 5_000_000, BRANCH_1),
    ]
    for kode, nama, jenis, kat, sat, h_wa, b_id in item_rows:
        adapter.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
            (kode, nama, jenis, kat, sat, h_wa, b_id),
        )

    # Saldo valuasi & stok berbeda per cabang untuk MAT-X1:
    # - Cabang 1: qty=10, value=2_500_000 sen (WA = 250_000 sen = Rp 2.500)
    # - Cabang 2: qty=4,  value=1_600_000 sen (WA = 400_000 sen = Rp 4.000)
    adapter.execute(
        "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?)",
        ("MAT-X1", "GDG-A1", BRANCH_1, 10.0),
    )
    adapter.execute(
        "INSERT INTO inv_valuation_balances (inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
        "VALUES (?, ?, ?, ?)",
        ("MAT-X1", BRANCH_1, 10.0, 2_500_000),
    )
    adapter.execute(
        "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?, ?, ?, ?)",
        ("MAT-X1", "GDG-B1", BRANCH_2, 4.0),
    )
    adapter.execute(
        "INSERT INTO inv_valuation_balances (inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
        "VALUES (?, ?, ?, ?)",
        ("MAT-X1", BRANCH_2, 4.0, 1_600_000),
    )

    # Riwayat OUT historis untuk MAT-GHOST (stok gudang Cabang 2 = 0, valuasi Cabang 2 = 0)
    out_fixtures = [
        # Cabang 2 - PRJ-B1 lama: 300_000 sen
        ("OUT-B2-01", "2026-10-01", "POSTED", "PRJ-B1", "GDG-B1", BRANCH_2, 300_000),
        # Cabang 2 - PRJ-B1 terbaru: 320_000 sen (HARUS dipilih untuk PRJ-B1)
        ("OUT-B2-02", "2026-10-03", "POSTED", "PRJ-B1", "GDG-B1", BRANCH_2, 320_000),
        # Cabang 2 - PRJ-B2 paling baru di cabang 2: 550_000 sen (fallback jika proyek belum punya OUT)
        ("OUT-B2-03", "2026-10-05", "POSTED", "PRJ-B2", "GDG-B1", BRANCH_2, 550_000),
        # Cabang 2 - VOID lebih baru: 990_000 sen (HARUS diabaikan)
        ("OUT-B2-04", "2026-10-10", "VOID", "PRJ-B1", "GDG-B1", BRANCH_2, 990_000),
        # Cabang 1 - POSTED lebih baru: 900_000 sen (HARUS diabaikan oleh Cabang 2)
        ("OUT-A1-01", "2026-10-12", "POSTED", "PRJ-A1", "GDG-A1", BRANCH_1, 900_000),
    ]
    for mv_kode, tgl, status, cc_kode, loc_kode, b_id, unit_sen in out_fixtures:
        adapter.execute(
            """INSERT INTO inv_movements
                   (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center,
                    keterangan, location_kode, created_by, branch_id)
               VALUES (?, ?, 'OUT', ?, ?, ?, 'Riwayat OUT sintetik', ?, 'seed_test', ?)""",
            (mv_kode, tgl, f"REF-{mv_kode}", status, cc_kode, loc_kode, b_id),
        )
        adapter.execute(
            """INSERT INTO inv_movement_lines
                   (header_kode, id, inv_item_kode, qty, harga_satuan, total,
                    keterangan, branch_id, location_kode)
               VALUES (?, 1, 'MAT-GHOST', 5.0, ?, ?, 'Line OUT sintetik', ?, ?)""",
            (mv_kode, unit_sen, unit_sen * 5, b_id, loc_kode),
        )

    raw_conn.commit()
    raw_conn.close()

    app = FastAPI()
    app.include_router(inventory_return_router)
    app.dependency_overrides[get_current_user] = lambda: {"username": ACTOR, "role": "admin"}

    with TestClient(app) as client:
        yield client

    invalidate_schema_cache()


def test_branch_valuation_and_cross_branch_item_isolation(wave4b_env):
    """1) Pakai WA inv_valuation_balances cabang aktif (bukan inv_items.harga_beli_wa global) & izinkan item dari cabang lain."""
    res = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-15",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "keterangan": "Retur cabang 2",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 2}],
        },
    )
    assert res.status_code == 200, res.text
    body = res.json()
    mv_kode = body["movement_kode"]
    assert mv_kode.startswith("SYNMV-2610-")
    # WA Cabang 2 = 1_600_000 / 4 = 400_000 sen (Rp 4.000); qty 2 => Rp 8.000 (800_000 sen)
    assert Decimal(str(body["total_value"])) == Decimal("8000.00")

    with db() as c:
        ln = c.execute(
            "SELECT harga_satuan, total FROM inv_movement_lines WHERE header_kode=? AND branch_id=?",
            (mv_kode, BRANCH_2),
        ).fetchone()
        assert ln["harga_satuan"] == 400_000
        assert ln["total"] == 800_000

        val_b2 = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode=? AND branch_id=?",
            ("MAT-X1", BRANCH_2),
        ).fetchone()
        assert float(val_b2["qty_on_hand"]) == pytest.approx(6.0)
        assert val_b2["inventory_value_sen"] == 2_400_000

        # Cabang 1 tidak boleh ikut berubah
        val_b1 = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode=? AND branch_id=?",
            ("MAT-X1", BRANCH_1),
        ).fetchone()
        assert float(val_b1["qty_on_hand"]) == pytest.approx(10.0)
        assert val_b1["inventory_value_sen"] == 2_500_000


def test_fallback_last_out_option_2b_and_fail_closed_without_history(wave4b_env):
    """2) Saat valuasi gudang cabang = 0, fallback ke OUT POSTED terakhir cabang (prioritas cost_center sama); tolak 400 bila tidak ada riwayat."""
    # Prioritas proyek sama: PRJ-B1 -> OUT-B2-02 (320_000 sen = Rp 3.200)
    res_same_cc = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-16",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-GHOST", "qty": 3}],
        },
    )
    assert res_same_cc.status_code == 200, res_same_cc.text
    assert Decimal(str(res_same_cc.json()["total_value"])) == Decimal("9600.00")

    # Reset valuasi MAT-GHOST di Cabang 2 agar uji fallback proyek tanpa OUT tetap menguji jalur prioritas 2
    with db() as c:
        c.execute(
            "DELETE FROM inv_valuation_balances WHERE inv_item_kode='MAT-GHOST' AND branch_id=?",
            (BRANCH_2,),
        )

    # Proyek tanpa OUT sendiri (PRJ-B3) -> fallback OUT POSTED terakhir cabang 2 (OUT-B2-03, 550_000 sen = Rp 5.500)
    res_branch_fallback = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-17",
            "cost_center": "PRJ-B3",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-GHOST", "qty": 2}],
        },
    )
    assert res_branch_fallback.status_code == 200, res_branch_fallback.text
    assert Decimal(str(res_branch_fallback.json()["total_value"])) == Decimal("11000.00")

    # Tanpa valuasi dan tanpa riwayat OUT cabang -> wajib tolak HTTP 400 (jangan pakai inv_items.harga_beli_wa)
    res_no_hist = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-18",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-NOVAL", "qty": 1}],
        },
    )
    assert res_no_hist.status_code == 400, res_no_hist.text


def test_optional_override_and_psak14_upper_bound_guard(wave4b_env):
    """3) Override <= ref atau saat ref == 0 diterima; override > ref atau <= 0 ditolak tanpa efek samping."""
    # Override lebih rendah dari WA (3000 <= 4000) -> diterima
    res_low = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-19",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 2, "harga_satuan": "3000"}],
        },
    )
    assert res_low.status_code == 200, res_low.text
    assert Decimal(str(res_low.json()["total_value"])) == Decimal("6000.00")

    # Override saat ref_cost_sen == 0 (MAT-NOVAL) -> diterima
    res_zero_ref = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-19",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-NOVAL", "qty": 2, "harga_satuan": "1250.50"}],
        },
    )
    assert res_zero_ref.status_code == 200, res_zero_ref.text
    assert Decimal(str(res_zero_ref.json()["total_value"])) == Decimal("2501.00")

    # Catat snapshot sebelum override ditolak
    with db() as c:
        mv_count_before = c.execute("SELECT COUNT(*) FROM inv_movements").scalar()
        jh_count_before = c.execute("SELECT COUNT(*) FROM journal_header").scalar()
        val_before = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='MAT-X1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()

    # Override melebihi WA/ref cabang -> wajib ditolak HTTP 400 (0 efek samping)
    res_over = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-20",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 1, "harga_satuan": "4500"}],
        },
    )
    assert res_over.status_code == 400, res_over.text

    # Override melebihi fallback OUT ref (MAT-GHOST PRJ-B1 ref=3200) -> wajib ditolak HTTP 400
    res_over_out = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-20",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-GHOST", "qty": 1, "harga_satuan": "3500"}],
        },
    )
    assert res_over_out.status_code == 400, res_over_out.text

    with db() as c:
        assert c.execute("SELECT COUNT(*) FROM inv_movements").scalar() == mv_count_before
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == jh_count_before
        val_after = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='MAT-X1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()
        assert val_after == val_before

    # Override <= 0 -> ditolak 400/422
    for bad_price in [0, -100]:
        res_bad = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": "2026-10-20",
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-X1", "qty": 1, "harga_satuan": bad_price}],
            },
        )
        assert res_bad.status_code in (400, 422), res_bad.text


def test_category_coa_resolution_master_guards_and_date_validation(wave4b_env):
    """4) Resolusi COA kategori jalan meski settings global kosong; lokasi/CC nonaktif, COA non-leaf, dan tanggal invalid ditolak 400."""
    # Kosongkan settings global inv_coa_persediaan & inv_coa_hpp
    with db() as c:
        c.execute("UPDATE settings SET value='' WHERE key IN ('inv_coa_persediaan', 'inv_coa_hpp')")

    # Kategori terisi COA leaf -> tetap berhasil
    res_cat = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-KHUSUS", "qty": 2, "harga_satuan": "1500"}],
        },
    )
    assert res_cat.status_code == 200, res_cat.text
    mv_kode = res_cat.json()["movement_kode"]
    with db() as c:
        coas = {
            r["coa_kode"]
            for r in c.execute("SELECT coa_kode FROM journal_lines WHERE header_kode=?", (mv_kode,)).fetchall()
        }
        assert coas == {"BS-INV-CAT", "PL-HPP-CAT"}

    # Kategori kosong & global kosong -> ditolak HTTP 400
    res_no_coa = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-NOVAL", "qty": 1, "harga_satuan": "1500"}],
        },
    )
    assert res_no_coa.status_code == 400, res_no_coa.text

    # Kembalikan global settings untuk menguji guard lainnya
    with db() as c:
        c.execute("UPDATE settings SET value='BS-INV-GLOB' WHERE key='inv_coa_persediaan'")
        c.execute("UPDATE settings SET value='PL-HPP-GLOB' WHERE key='inv_coa_hpp'")

    # Lokasi nonaktif -> ditolak HTTP 400
    res_loc_off = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B-OFF",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 1}],
        },
    )
    assert res_loc_off.status_code == 400, res_loc_off.text

    # Cost center nonaktif -> ditolak HTTP 400
    res_cc_off = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B-OFF",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 1}],
        },
    )
    assert res_cc_off.status_code == 400, res_cc_off.text

    # COA non-leaf -> ditolak HTTP 400
    res_non_leaf = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-21",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-BADLEAF", "qty": 1, "harga_satuan": "1000"}],
        },
    )
    assert res_non_leaf.status_code == 400, res_non_leaf.text

    # Format tanggal invalid -> ditolak HTTP 400
    for bad_date in ["2026/10/21", "2026-02-30", "invalid-date"]:
        res_bad_date = wave4b_env.post(
            "/api/inventory/project-returns",
            json={
                "tanggal": bad_date,
                "cost_center": "PRJ-B1",
                "location_kode": "GDG-B1",
                "lines": [{"inv_item_kode": "MAT-X1", "qty": 1}],
            },
        )
        assert res_bad_date.status_code == 400, res_bad_date.text


def test_journal_cost_center_bs_vs_pl_and_actor_trace(wave4b_env):
    """5) DR Persediaan (BS) memiliki cost_center IS NULL; CR HPP (PL) memiliki cost_center proyek; created_by = actor; Debit == Kredit."""
    res = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-22",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-KHUSUS", "qty": 3, "harga_satuan": "2000"}],
        },
    )
    assert res.status_code == 200, res.text
    jnl_kode = res.json()["journal_kode"]

    with db() as c:
        jh = c.execute("SELECT created_by, is_void FROM journal_header WHERE kode=?", (jnl_kode,)).fetchone()
        assert jh["created_by"] == ACTOR
        assert jh["is_void"] == 0

        jls = c.execute(
            "SELECT coa_kode, debit, kredit, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (jnl_kode,),
        ).fetchall()
        assert len(jls) == 2
        dr_line = next(l for l in jls if l["debit"] > 0)
        cr_line = next(l for l in jls if l["kredit"] > 0)

        assert dr_line["coa_kode"] == "BS-INV-CAT"
        assert dr_line["debit"] == 600_000
        assert dr_line["kredit"] == 0
        assert dr_line["cost_center"] is None

        assert cr_line["coa_kode"] == "PL-HPP-CAT"
        assert cr_line["kredit"] == 600_000
        assert cr_line["debit"] == 0
        assert cr_line["cost_center"] == "PRJ-B1"

        assert sum(l["debit"] for l in jls) == sum(l["kredit"] for l in jls)


def test_void_return_json_body_contract_and_reversal_integrity(wave4b_env):
    """6) Void retur wajib JSON VoidReturnBody non-kosong; mengembalikan stok, valuasi, jurnal balik, metadata update, audit_log; gagal 400 bila stok terpakai."""
    # Buat retur dulu
    create_res = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-23",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 2}],
        },
    )
    assert create_res.status_code == 200, create_res.text
    mv_kode = create_res.json()["movement_kode"]

    # Alasan kosong / spasi -> ditolak HTTP 400
    for empty_reason in ["", "   "]:
        res_empty = wave4b_env.post(
            f"/api/inventory/project-returns/{mv_kode}/void",
            json={"void_reason": empty_reason},
        )
        assert res_empty.status_code == 400, res_empty.text

    # Query param lama tanpa JSON body -> ditolak (422)
    res_query_only = wave4b_env.post(
        f"/api/inventory/project-returns/{mv_kode}/void?void_reason=alasan_lama",
    )
    assert res_query_only.status_code == 422, res_query_only.text

    # Void valid
    res_void = wave4b_env.post(
        f"/api/inventory/project-returns/{mv_kode}/void",
        json={"void_reason": "  Salah input proyek  "},
    )
    assert res_void.status_code == 200, res_void.text

    with db() as c:
        mv = c.execute(
            "SELECT status, void_reason, void_by, void_at, updated_at, updated_by, version "
            "FROM inv_movements WHERE kode=?",
            (mv_kode,),
        ).fetchone()
        assert mv["status"] == "VOID"
        assert mv["void_reason"] == "Salah input proyek"
        assert mv["void_by"] == ACTOR
        assert mv["void_at"]
        assert mv["updated_at"]
        assert mv["updated_by"] == ACTOR
        assert mv["version"] == 2

        stk = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='MAT-X1' AND location_kode='GDG-B1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()
        assert float(stk["stok_qty"]) == pytest.approx(4.0)

        val = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances WHERE inv_item_kode='MAT-X1' AND branch_id=?",
            (BRANCH_2,),
        ).fetchone()
        assert float(val["qty_on_hand"]) == pytest.approx(4.0)
        assert val["inventory_value_sen"] == 1_600_000

        jh_orig = c.execute("SELECT is_void, void_reason FROM journal_header WHERE kode=?", (mv_kode,)).fetchone()
        assert jh_orig["is_void"] == 1
        assert jh_orig["void_reason"] == "Salah input proyek"

        jh_rev = c.execute(
            "SELECT created_by, reversal_of_kode FROM journal_header WHERE kode=?",
            (f"REV-{mv_kode}",),
        ).fetchone()
        assert jh_rev is not None
        assert jh_rev["created_by"] == ACTOR
        assert jh_rev["reversal_of_kode"] == mv_kode

        aud = c.execute(
            "SELECT new_value, user FROM audit_log "
            "WHERE table_name='inv_movements' AND record_id=? AND action='UPDATE' "
            "ORDER BY id DESC LIMIT 1",
            (mv_kode,),
        ).fetchone()
        assert aud["user"] == ACTOR
        assert json.loads(aud["new_value"])["void_reason"] == "Salah input proyek"

    # Buat retur kedua lalu kurangi stok gudang seolah sudah terpakai -> void wajib gagal HTTP 400
    create_res2 = wave4b_env.post(
        "/api/inventory/project-returns",
        json={
            "tanggal": "2026-10-24",
            "cost_center": "PRJ-B1",
            "location_kode": "GDG-B1",
            "lines": [{"inv_item_kode": "MAT-X1", "qty": 3}],
        },
    )
    assert create_res2.status_code == 200, create_res2.text
    mv_kode_2 = create_res2.json()["movement_kode"]

    with db() as c:
        c.execute(
            "UPDATE inv_stock_balances SET stok_qty = 1.0 WHERE inv_item_kode='MAT-X1' AND location_kode='GDG-B1' AND branch_id=?",
            (BRANCH_2,),
        )

    res_void_fail = wave4b_env.post(
        f"/api/inventory/project-returns/{mv_kode_2}/void",
        json={"void_reason": "Uji stok terpakai"},
    )
    assert res_void_fail.status_code == 400, res_void_fail.text
