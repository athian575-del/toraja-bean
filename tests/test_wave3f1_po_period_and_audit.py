import sqlite3
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.purchase_order_api import router as po_router, _po_voucher_context


def _setup_empty_ddl_with_synthetic_masters(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database tanpa _seed_data, lalu isi master sintetik."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    _create_database(conn)

    # Branch HQ sintetik + cabang kedua untuk uji isolasi lot lintas cabang
    conn.execute(
        "INSERT INTO branches (branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (10001, "BR-SYN", "Cabang Sintetik Utama", "Jl. Sintetik No. 1", "021-0001"),
    )
    conn.execute(
        "INSERT INTO branches (branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (10002, "BR-SYN2", "Cabang Sintetik Kedua", "Jl. Sintetik No. 2", "021-0002"),
    )
    conn.execute("INSERT INTO settings (key, value) VALUES ('current_branch_id', '10001')")
    conn.execute("INSERT INTO settings (key, value) VALUES ('head_branch_id', '10001')")

    # User sintetik
    conn.execute(
        "INSERT INTO users (id, username, nama, role, is_active, branch_id) VALUES (?, ?, ?, ?, 1, ?)",
        (1, "staf_po_sintetik", "Staf PO Sintetik", "admin", 10001),
    )
    conn.execute(
        "INSERT INTO module_registry (module_key, label, is_active, branch_id) VALUES ('purchase', 'Purchase', 1, 10001)"
    )

    # Aturan penomoran sintetik non-konvensional (prefix 'POSYN')
    conn.execute(
        """
        INSERT INTO numbering_rules (
            entity_name, label, prefix, sequence_padding, period_type,
            table_name, column_name, current_sequence, last_period, is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        ("purchase_order", "Purchase Order Sintetik", "POSYN", 3, "monthly", "purchase_orders", "kode", 0, "", 1),
    )

    # Termin sintetik
    conn.execute(
        "INSERT INTO payment_terms (kode, hari_jatuh_tempo) VALUES (?, ?)",
        ("TERM-SYN-30", 30),
    )

    # Vendor sintetik
    conn.execute(
        "INSERT INTO vendors (kode, nama, payment_term_kode, is_active, branch_id) VALUES (?, ?, ?, 1, ?)",
        ("VND-SYN-01", "Vendor Sintetik Utama", "TERM-SYN-30", 10001),
    )

    # Cost center aktif sintetik
    conn.execute(
        "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES (?, ?, 'Aktif', 1, ?)",
        ("CC-SYN-01", "Proyek Sintetik", 10001),
    )

    # COA sintetik: kategori + header non-leaf + leaf aktif + leaf non-aktif
    conn.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (?, ?, ?, 'D', 'PL', ?)",
        (1, "CAT-SYN-EXP", "Beban Sintetik", 10001),
    )
    conn.execute(
        "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, NULL, 0, 1, ?)",
        (1, "HDR-SYN-00", "Header Beban Sintetik", 10001),
    )
    conn.execute(
        "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, 1, 1, 1, ?)",
        (2, "EXP-SYN-01", "Beban Operasional Sintetik", 10001),
    )
    conn.execute(
        "INSERT INTO coa (id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, 1, 1, 0, ?)",
        (3, "INACT-SYN-01", "Akun Nonaktif Sintetik", 10001),
    )

    # Kategori & Item & Lot inventori sintetik
    conn.execute(
        "INSERT INTO inv_categories (kode, nama, coa_hpp_kode, is_active, branch_id) VALUES (?, ?, ?, 1, ?)",
        ("ICAT-SYN", "Kategori Sintetik", "EXP-SYN-01", 10001),
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'PCS', 1, ?)",
        ("ITM-SYN-01", "Barang Sintetik Aktif", "ICAT-SYN", 10001),
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'PCS', 0, ?)",
        ("ITM-INACT-01", "Barang Sintetik Nonaktif", "ICAT-SYN", 10001),
    )
    conn.execute(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'PCS', 1, ?)",
        ("ITM-SYN-02", "Barang Sintetik Kedua", "ICAT-SYN", 10001),
    )
    conn.execute(
        "INSERT INTO inv_lots (id, inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) VALUES (?, ?, ?, 10, 10, ?)",
        (1, "ITM-SYN-01", "LOT-SYN-01", 10001),
    )
    conn.execute(
        "INSERT INTO inv_lots (id, inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) VALUES (?, ?, ?, 10, 10, ?)",
        (2, "ITM-SYN-02", "LOT-SYN-02", 10001),
    )
    conn.execute(
        "INSERT INTO inv_lots (id, inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) VALUES (?, ?, ?, 10, 10, ?)",
        (3, "ITM-SYN-01", "LOT-SYN-BR2", 10002),
    )

    # RAB sintetik
    conn.execute(
        "INSERT INTO rab_satuan (id, kode, nama, created_by, branch_id) VALUES (1, 'SAT-SYN', 'Unit', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_project (kode, nama_proyek, cost_center, status, created_by, branch_id) VALUES ('PRJ-SYN-01', 'Proyek RAB Sintetik', 'CC-SYN-01', 'ACTIVE', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_version (kode, project_kode, nomor_versi, status, created_by, branch_id) VALUES ('RABV-SYN-01', 'PRJ-SYN-01', 1, 'APPROVED', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_fase (kode, version_kode, nama, created_by, branch_id) VALUES ('RABF-SYN-01', 'RABV-SYN-01', 'Fase 1', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_kelompok (kode, fase_kode, nama, created_by, branch_id) VALUES ('RABK-SYN-01', 'RABF-SYN-01', 'Kelompok 1', 1, 10001)"
    )
    conn.execute(
        "INSERT INTO rab_item (kode, kelompok_kode, uraian, satuan_id, created_by, branch_id) VALUES ('RABI-SYN-01', 'RABK-SYN-01', 'Item RAB', 1, 1, 10001)"
    )
    conn.execute(
        """
        INSERT INTO rab_komponen (
            kode, item_kode, tipe, uraian, inv_item_kode, satuan_id,
            koefisien, harga_satuan, total, created_by, branch_id
        ) VALUES ('RABKOM-SYN-01', 'RABI-SYN-01', 'BAHAN', 'Komponen Bahan Sintetik', 'ITM-SYN-01', 1, 1.0, 1000000, 1000000, 1, 10001)
        """
    )

    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()


@pytest.fixture()
def po_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3f1_synthetic.db"
    _setup_empty_ddl_with_synthetic_masters(str(db_file))

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(po_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "staf_po_sintetik",
        "role": "admin",
        "branch_id": 10001,
    }
    client = TestClient(app, raise_server_exceptions=False)
    try:
        yield client, str(db_file)
    finally:
        invalidate_schema_cache()


def _valid_po_payload(tanggal: str = "2026-09-10", **overrides) -> dict:
    payload = {
        "tanggal": tanggal,
        "tanggal_jatuh": tanggal,
        "vendor_kode": "VND-SYN-01",
        "payment_term_kode": "TERM-SYN-30",
        "cost_center": "CC-SYN-01",
        "keterangan": "PO Uji Sintetik",
        "lines": [
            {
                "keterangan": "Barang Sintetik",
                "harga": "100000.00",
                "coa_kode": "EXP-SYN-01",
                "cost_center": "CC-SYN-01",
                "inv_item_kode": "ITM-SYN-01",
                "lot_id": 1,
                "qty": 2.0,
                "satuan": "PCS",
                "rab_komponen_kode": "RABKOM-SYN-01",
            }
        ],
    }
    payload.update(overrides)
    return payload


def test_po_void_allowed_in_locked_period_while_create_update_post_blocked(po_env):
    client, _ = po_env

    # 1. Periode 2026-09 masih OPEN: buat PO-1 (POST -> OUTSTANDING) dan PO-2 (DRAFT)
    r1 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-10"))
    assert r1.status_code == 200, r1.text
    po1 = r1.json()["kode"]

    r1_post = client.post(f"/api/purchase/orders/{po1}/post")
    assert r1_post.status_code == 200, r1_post.text

    r2 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-12"))
    assert r2.status_code == 200, r2.text
    po2 = r2.json()["kode"]

    # Buat PO-3 (PARTIAL) dan PO-4 (CLOSED) untuk verifikasi guard non-voidable tetap utuh
    r3 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-13"))
    assert r3.status_code == 200, r3.text
    po_partial = r3.json()["kode"]

    r4 = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-14"))
    assert r4.status_code == 200, r4.text
    po_closed = r4.json()["kode"]

    with db() as c:
        c.execute("UPDATE purchase_orders SET status='PARTIAL' WHERE kode=?", (po_partial,))
        c.execute("UPDATE purchase_orders SET status='CLOSED' WHERE kode=?", (po_closed,))
        # Kunci periode 2026-09 menjadi LOCKED
        c.execute(
            "INSERT INTO period_lock (periode, branch_id, status, locked_by) VALUES ('2026-09', 10001, 'LOCKED', 'staf_po_sintetik')"
        )

    # 2. Uji penolakan pada periode LOCKED: create, update, post tetap ditolak HTTP 400
    r_create_locked = client.post("/api/purchase/orders", json=_valid_po_payload("2026-09-15"))
    assert r_create_locked.status_code == 400, r_create_locked.text
    assert "2026-09" in r_create_locked.json()["detail"]
    assert "LOCKED" in r_create_locked.json()["detail"] or "ditutup" in r_create_locked.json()["detail"]

    r_upd_locked = client.put(f"/api/purchase/orders/{po2}", json=_valid_po_payload("2026-09-12", keterangan="Ubah Terkunci"))
    assert r_upd_locked.status_code == 400, r_upd_locked.text
    assert "2026-09" in r_upd_locked.json()["detail"]

    r_post_locked = client.post(f"/api/purchase/orders/{po2}/post")
    assert r_post_locked.status_code == 400, r_post_locked.text
    assert "2026-09" in r_post_locked.json()["detail"]

    # 3. Uji pembebasan void non-GL pada periode LOCKED
    r_void_po1 = client.post(f"/api/purchase/orders/{po1}/void")
    assert r_void_po1.status_code == 200, r_void_po1.text

    r_void_po2 = client.post(f"/api/purchase/orders/{po2}/void")
    assert r_void_po2.status_code == 200, r_void_po2.text

    # 4. Guard PARTIAL & CLOSED tetap ditolak HTTP 400 di periode LOCKED
    r_void_partial = client.post(f"/api/purchase/orders/{po_partial}/void")
    assert r_void_partial.status_code == 400, r_void_partial.text

    r_void_closed = client.post(f"/api/purchase/orders/{po_closed}/void")
    assert r_void_closed.status_code == 400, r_void_closed.text

    with db() as c:
        st1 = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po1,)).fetchone()["status"]
        st2 = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po2,)).fetchone()["status"]
        st_p = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_partial,)).fetchone()["status"]
        st_c = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_closed,)).fetchone()["status"]
        audit_void = c.execute(
            "SELECT action, user, new_value FROM audit_log WHERE table_name='purchase_orders' AND record_id=? ORDER BY id DESC LIMIT 1",
            (po1,),
        ).fetchone()
    assert st1 == "VOID"
    assert st2 == "VOID"
    assert st_p == "PARTIAL"
    assert st_c == "CLOSED"
    assert audit_void is not None
    assert audit_void["action"] == "UPDATE"
    assert audit_void["user"] == "staf_po_sintetik"
    assert "VOID" in audit_void["new_value"]


def test_po_create_records_actual_actor_created_by(po_env):
    client, _ = po_env
    res = client.post("/api/purchase/orders", json=_valid_po_payload("2026-10-05"))
    assert res.status_code == 200, res.text
    kode = res.json()["kode"]

    detail = client.get(f"/api/purchase/orders/{kode}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["created_by"] == "staf_po_sintetik"

    with db() as c:
        row_po = c.execute("SELECT created_by FROM purchase_orders WHERE kode=?", (kode,)).fetchone()
        ctx = _po_voucher_context(c, 10001, kode)
    assert row_po["created_by"] == "staf_po_sintetik"
    dibuat_sig = [s for s in ctx["signatures"] if s["role"] == "Dibuat Oleh"][0]
    assert dibuat_sig["name"] == "staf_po_sintetik"


def test_po_create_and_update_prevalidate_fk_and_qty_fail_closed(po_env):
    client, _ = po_env

    # Buat 1 PO DRAFT valid untuk target uji update_purchase_order
    r_seed = client.post("/api/purchase/orders", json=_valid_po_payload("2026-10-06"))
    assert r_seed.status_code == 200, r_seed.text
    draft_kode = r_seed.json()["kode"]

    invalid_cases = [
        ("payment_term_invalid", {"payment_term_kode": "TERM-TIDAK-ADA"}, {}),
        ("coa_missing", {}, {"coa_kode": "COA-TIDAK-ADA"}),
        ("coa_non_leaf", {}, {"coa_kode": "HDR-SYN-00"}),
        ("coa_inactive", {}, {"coa_kode": "INACT-SYN-01"}),
        ("inv_item_missing", {}, {"inv_item_kode": "ITM-TIDAK-ADA"}),
        ("inv_item_inactive", {}, {"inv_item_kode": "ITM-INACT-01"}),
        ("rab_missing", {}, {"rab_komponen_kode": "RAB-TIDAK-ADA"}),
        ("lot_missing", {}, {"lot_id": 999999}),
        ("lot_mismatch_item", {}, {"inv_item_kode": "ITM-SYN-01", "lot_id": 2}),
        ("lot_other_branch", {}, {"inv_item_kode": "ITM-SYN-01", "lot_id": 3}),
        ("qty_none", {}, {"qty": None}),
    ]

    with db() as c:
        seq_before = c.execute(
            "SELECT current_sequence FROM numbering_rules WHERE entity_name='purchase_order'"
        ).scalar()
        count_before = c.execute("SELECT COUNT(*) FROM purchase_orders").scalar()

    for label, hdr_ovr, line_ovr in invalid_cases:
        payload = _valid_po_payload("2026-10-06", **hdr_ovr)
        payload["lines"][0].update(line_ovr)

        rc = client.post("/api/purchase/orders", json=payload)
        assert rc.status_code == 400, f"create [{label}] expected 400, got {rc.status_code}: {rc.text}"

        ru = client.put(f"/api/purchase/orders/{draft_kode}", json=payload)
        assert ru.status_code == 400, f"update [{label}] expected 400, got {ru.status_code}: {ru.text}"

    with db() as c:
        seq_after = c.execute(
            "SELECT current_sequence FROM numbering_rules WHERE entity_name='purchase_order'"
        ).scalar()
        count_after = c.execute("SELECT COUNT(*) FROM purchase_orders").scalar()

    assert count_after == count_before
    assert seq_after == seq_before


def test_po_valid_create_update_with_all_refs_and_rab(po_env):
    client, _ = po_env

    create_payload = _valid_po_payload("2026-10-07")
    create_payload["lines"][0]["harga"] = "125000.00"
    create_payload["lines"][0]["qty"] = 2.0

    rc = client.post("/api/purchase/orders", json=create_payload)
    assert rc.status_code == 200, rc.text
    kode = rc.json()["kode"]
    assert kode.startswith("POSYN-")

    update_payload = _valid_po_payload("2026-10-08")
    update_payload["keterangan"] = "PO Sintetik Updated"
    update_payload["lines"][0]["harga"] = "150000.00"
    update_payload["lines"][0]["qty"] = 3.0

    ru = client.put(f"/api/purchase/orders/{kode}", json=update_payload)
    assert ru.status_code == 200, ru.text

    with db() as c:
        po = c.execute("SELECT * FROM purchase_orders WHERE kode=?", (kode,)).fetchone()
        lines = c.execute("SELECT * FROM purchase_order_lines WHERE header_kode=? ORDER BY id", (kode,)).fetchall()

    assert po["tanggal"] == "2026-10-08"
    assert po["payment_term_kode"] == "TERM-SYN-30"
    assert po["cost_center"] == "CC-SYN-01"
    assert po["total"] == 45000000
    assert po["keterangan"] == "PO Sintetik Updated"
    assert len(lines) == 1
    assert lines[0]["coa_kode"] == "EXP-SYN-01"
    assert lines[0]["inv_item_kode"] == "ITM-SYN-01"
    assert lines[0]["lot_id"] == 1
    assert lines[0]["rab_komponen_kode"] == "RABKOM-SYN-01"
    assert lines[0]["qty"] == 3.0
    assert lines[0]["harga"] == 15000000


def test_anti_regression_wave3b_po_decimal_and_outstanding_preserved(po_env):
    client, _ = po_env

    payload = _valid_po_payload("2026-10-09")
    payload["lines"][0]["harga"] = "333.33"
    payload["lines"][0]["qty"] = 1.5

    rc = client.post("/api/purchase/orders", json=payload)
    assert rc.status_code == 200, rc.text
    kode = rc.json()["kode"]

    rp = client.post(f"/api/purchase/orders/{kode}/post")
    assert rp.status_code == 200, rp.text

    with db() as c:
        po = c.execute("SELECT status, total FROM purchase_orders WHERE kode=?", (kode,)).fetchone()
    assert po["status"] == "OUTSTANDING"
    assert po["total"] == 50000

    preview = client.get(f"/api/purchase/orders/{kode}/po-preview")
    assert preview.status_code == 200, preview.text
    assert preview.headers["content-type"].startswith("application/pdf")
