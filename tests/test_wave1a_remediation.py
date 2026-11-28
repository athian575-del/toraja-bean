import pytest
from fastapi import HTTPException

import core.db_adapter as db_adapter
from core.db_adapter import db, invalidate_schema_cache
from rab.routes import delete_item as rab_delete_item
from routes.branches_api import BranchBody, create_branch, delete_branch, update_branch
from routes.inventory_api import get_item
from routes.report_pdf_api import (
    MASTER_DATA_CONFIG,
    get_bank_statement_report_pdf,
    get_master_data_report_pdf,
    print_movement_voucher,
    print_purchase_slip_klip,
    print_rab_estimate,
)


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave1a_test.db"
    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10001, 'PST', 'Kantor Pusat', 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10002, 'CBG1', 'Cabang Satu', 1)"
        )
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')"
        )
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('head_branch_id', '10001')"
        )
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (1, 'auditor1', 'Auditor Satu', 'admin', 1, 10001)"
        )

    yield str(db_file)
    invalidate_schema_cache()


def _seed_master_and_docs(c):
    c.execute(
        "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
        "VALUES (1, 'AST', 'Aset', 'BS', 'D')"
    )
    c.execute(
        "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
        "VALUES ('1110', 'Bank Utama', 1, 1, 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO vendors (kode, nama, no_telp, is_active, branch_id) "
        "VALUES ('VND-001', 'Vendor Jaya', '08123456', 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO customers (kode, nama, no_telp, is_active, branch_id) "
        "VALUES ('CST-001', 'Pelanggan Hebat', '08199999', 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO employees (kode, nama, jabatan, is_active, branch_id) "
        "VALUES ('EMP-001', 'Budi Santoso', 'Akuntan', 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO workers (kode, nama, keahlian, is_active, branch_id) "
        "VALUES ('WRK-001', 'Pak Tukang', 'Batu & Kayu', 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO inv_categories (kode, nama, branch_id) VALUES ('CAT-1', 'Material', 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-001', 'Semen 50kg', 'FISIK', 'CAT-1', 'SAK', 6500000, 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO asset_categories (id, nama, branch_id) VALUES (1, 'Kendaraan', 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO fixed_assets (kode, nama, category_id, tanggal_beli, nilai_perolehan, status, branch_id) "
        "VALUES ('FA-HQ-01', 'Mobil Kantor', 1, '2026-01-01', 100000000, 'AKTIF', 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO fixed_assets (kode, nama, category_id, tanggal_beli, nilai_perolehan, status, branch_id) "
        "VALUES ('FA-CBG-01', 'Motor Cabang', 1, '2026-01-01', 20000000, 'AKTIF', 10002)"
    )
    c.execute(
        "INSERT OR IGNORE INTO cost_centers (kode, nama, is_active, branch_id) "
        "VALUES ('PRJ-001', 'Proyek Kopi', 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-001', 'BCA', '1234567890', 'PT CoffeeCo', '1110', 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO labor_groups (kode, nama, mandor_worker_kode, is_active, branch_id) "
        "VALUES ('GRP-HQ-01', 'Tim Sipil HQ', 'WRK-001', 1, 10001)"
    )
    c.execute(
        "INSERT OR IGNORE INTO labor_groups (kode, nama, mandor_worker_kode, is_active, branch_id) "
        "VALUES ('GRP-CBG-01', 'Tim Sipil Cabang', 'WRK-001', 1, 10002)"
    )
    c.execute(
        "INSERT OR IGNORE INTO saldo_awal (branch_id, coa_kode, periode, debit, kredit) "
        "VALUES (10001, '1110', '2026', 5000000, 0)"
    )
    c.execute(
        "INSERT OR IGNORE INTO saldo_awal (branch_id, coa_kode, periode, debit, kredit) "
        "VALUES (10002, '1110', '2026', 2500000, 0)"
    )


def test_k24_get_item_inside_db_session(isolated_db):
    with db() as c:
        _seed_master_and_docs(c)

    res = get_item("ITM-001")
    assert res["kode"] == "ITM-001"
    assert res["has_transaction"] is False

    with db() as c:
        c.execute("INSERT INTO inv_locations (kode, nama, branch_id) VALUES ('GDG-1', 'Gudang 1', 10001)")
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, status, branch_id, location_kode) "
            "VALUES ('MOV-K24', '2026-11-21', 'IN', 'POSTED', 10001, 'GDG-1')"
        )
        c.execute(
            "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) "
            "VALUES ('MOV-K24', 1, 'ITM-001', 2, 6500000, 13000000, 'GDG-1', 10001)"
        )

    res_tx = get_item("ITM-001")
    assert res_tx["has_transaction"] is True

    with pytest.raises(HTTPException) as exc:
        get_item("ITM-MISSING")
    assert exc.value.status_code == 404


def test_t38_branches_crud_toggle_and_audit(isolated_db):
    actor = {"id": 1, "username": "auditor1"}
    create_res = create_branch(BranchBody(branch_id=10003, kode="CBG3", nama="Cabang Tiga"), user=actor)
    assert create_res == {"ok": True}

    upd_res = update_branch(10003, BranchBody(branch_id=10003, kode="CBG3", nama="Cabang Tiga Baru"), user=actor)
    assert upd_res == {"ok": True}

    with pytest.raises(HTTPException) as dup_exc:
        update_branch(10003, BranchBody(branch_id=10002, kode="CBG3", nama="Bentrok"), user=actor)
    assert dup_exc.value.status_code == 400

    del_res_off = delete_branch(10003, user=actor)
    assert del_res_off == {"ok": True, "new_status": 0}
    del_res_on = delete_branch(10003, user=actor)
    assert del_res_on == {"ok": True, "new_status": 1}

    with db() as c:
        audits = c.execute(
            "SELECT action, user FROM audit_log WHERE table_name='branches' AND record_id='10003' ORDER BY id"
        ).fetchall()
    assert [a["action"] for a in audits] == ["INSERT", "UPDATE", "UPDATE", "UPDATE"]
    assert all(a["user"] == "auditor1" for a in audits)


def test_k25_rab_movement_print_and_bank_statement_branch(isolated_db):
    actor = {"id": 1, "username": "auditor1"}
    with db() as c:
        _seed_master_and_docs(c)
        c.execute(
            "INSERT OR IGNORE INTO rab_satuan (id, kode, nama, created_by, branch_id) VALUES (1, 'M2', 'Meter Persegi', 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_project (kode, nama_proyek, cost_center, created_by, branch_id) "
            "VALUES ('RAB-001', 'Proyek Kopi', 'PRJ-001', 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_version (kode, project_kode, nomor_versi, status, total_rab, created_by, branch_id) "
            "VALUES ('RAB-001-V1', 'RAB-001', 1, 'DRAFT', 50000000, 1, 10001)"
        )
        c.execute("INSERT INTO inv_locations (kode, nama, branch_id) VALUES ('GDG-1', 'Gudang 1', 10001)")
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, status, branch_id, location_kode) "
            "VALUES ('MOV-001', '2026-11-21', 'IN', 'POSTED', 10001, 'GDG-1')"
        )
        c.execute(
            "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) "
            "VALUES ('MOV-001', 1, 'ITM-001', 1, 6500000, 6500000, 'GDG-1', 10001)"
        )

    rab_resp = print_rab_estimate("RAB-001-V1", output_format="HTML", user=actor)
    assert rab_resp.status_code == 200
    assert rab_resp.headers["X-Print-Copy-No"] == "1"

    mov_resp = print_movement_voucher("MOV-001", output_format="HTML", user=actor)
    assert mov_resp.status_code == 200
    assert mov_resp.headers["X-Print-Copy-No"] == "1"

    with db() as c:
        c.execute("UPDATE settings SET value='10002' WHERE key='current_branch_id'")
    bs_resp = get_bank_statement_report_pdf("BNK-001", "2026-11-01", "2026-11-30", output_format="HTML")
    assert bs_resp.status_code == 200

    with db() as c:
        logs = c.execute(
            "SELECT document_type, printed_by FROM document_print_log ORDER BY id"
        ).fetchall()
    assert [(l["document_type"], l["printed_by"]) for l in logs] == [
        ("RAB_ESTIMATE", "auditor1"),
        ("INV_MOVEMENT_VOUCHER", "auditor1"),
    ]


def test_k26_all_master_data_domains_hq_and_branch(isolated_db):
    with db() as c:
        _seed_master_and_docs(c)

    for domain in MASTER_DATA_CONFIG:
        resp_hq = get_master_data_report_pdf(domain, output_format="HTML")
        assert resp_hq.status_code == 200, f"HQ failed for {domain}"

    with db() as c:
        c.execute("UPDATE settings SET value='10002' WHERE key='current_branch_id'")

    for domain in MASTER_DATA_CONFIG:
        resp_cbg = get_master_data_report_pdf(domain, output_format="HTML")
        assert resp_cbg.status_code == 200, f"Cabang failed for {domain}"
        body = resp_cbg.body.decode("utf-8")
        if domain == "vendor":
            assert "Vendor Jaya" in body
        elif domain == "fixed-asset":
            assert "Motor Cabang" in body
            assert "Mobil Kantor" not in body
        elif domain == "labor-group":
            assert "Tim Sipil Cabang" in body
            assert "Tim Sipil HQ" not in body


def test_t43_slip_klip_print_filter_and_render(isolated_db):
    actor = {"id": 1, "username": "auditor1"}
    with pytest.raises(HTTPException) as empty_exc:
        print_purchase_slip_klip(output_format="HTML", user=actor)
    assert empty_exc.value.status_code == 400

    with db() as c:
        _seed_master_and_docs(c)
        c.execute(
            "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, total, status, branch_id) "
            "VALUES ('PI-2611-001', '2026-11-21', 'VND-001', 1000000, 'OUTSTANDING', 10001)"
        )

    resp = print_purchase_slip_klip(
        start_date="2026-11-01", end_date="2026-11-30", output_format="HTML", user=actor
    )
    assert resp.status_code == 200
    assert b"PI-2611-001" in resp.body

    with db() as c:
        dpl_cnt = c.execute("SELECT COUNT(*) FROM document_print_log").scalar()
        audit_row = c.execute(
            "SELECT table_name, user FROM audit_log WHERE table_name='purchase_invoices' ORDER BY id DESC LIMIT 1"
        ).fetchone()
    assert dpl_cnt == 0
    assert audit_row["user"] == "auditor1"


def test_k27_rab_delete_item_recalculates_totals(isolated_db):
    actor = {"id": 1, "username": "auditor1", "branch_id": 10001}
    with db() as c:
        _seed_master_and_docs(c)
        c.execute(
            "INSERT OR IGNORE INTO rab_satuan (id, kode, nama, created_by, branch_id) VALUES (1, 'M2', 'Meter Persegi', 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_project (kode, nama_proyek, cost_center, created_by, branch_id) "
            "VALUES ('RAB-002', 'Proyek Dua', 'PRJ-001', 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_version (kode, project_kode, nomor_versi, status, total_rab, created_by, branch_id) "
            "VALUES ('RAB-002-V1', 'RAB-002', 1, 'DRAFT', 300000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_fase (kode, version_kode, nama, urutan, subtotal, created_by, branch_id) "
            "VALUES ('FASE-1', 'RAB-002-V1', 'Persiapan', 1, 300000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_kelompok (kode, fase_kode, nama, urutan, subtotal, created_by, branch_id) "
            "VALUES ('KEL-1', 'FASE-1', 'Pondasi', 1, 300000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_item (kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, total_harga, created_by, branch_id) "
            "VALUES ('ITEM-KEEP', 'KEL-1', 'Galian', 1, 1, 100000, 100000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO rab_item (kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, total_harga, created_by, branch_id) "
            "VALUES ('ITEM-DEL', 'KEL-1', 'Urugan', 1, 2, 100000, 200000, 1, 10001)"
        )

    res = rab_delete_item("ITEM-DEL", user=actor)
    assert res == {"success": True}

    with db() as c:
        kel_sub = c.execute("SELECT subtotal FROM rab_kelompok WHERE kode='KEL-1'").scalar()
        fase_sub = c.execute("SELECT subtotal FROM rab_fase WHERE kode='FASE-1'").scalar()
        ver_tot = c.execute("SELECT total_rab FROM rab_version WHERE kode='RAB-002-V1'").scalar()
    assert kel_sub == 100000
    assert fase_sub == 100000
    assert ver_tot == 100000
