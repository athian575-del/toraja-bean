import asyncio
import io
import json
from decimal import Decimal
import openpyxl
import pytest
from fastapi import HTTPException, UploadFile

import core.db_adapter as db_adapter
from core.db_adapter import db, invalidate_schema_cache
from core.inventory_valuation import execute_invoice_inventory_flow, receive_value
from payroll.routes.payroll_api_router import (
    EmployeeBody,
    GroupBody,
    MemberBody,
    WorkerBody,
    deactivate_group,
    deactivate_member,
    post_employee,
    post_group,
    post_member,
    post_worker,
    put_employee,
    put_group,
    put_member,
    put_worker,
)
from payroll.routes.pdf_api_router import (
    print_gaji_mingguan_pdf,
    print_gaji_pdf,
    print_payroll_disbursement,
    print_upah_pdf,
    print_upah_slip_official,
)
from payroll.services.gaji_mingguan_service import GajiMingguanService
from payroll.services.project_labor_matrix_service import ProjectLaborMatrixService
from routes.executive_project_cash_api import rep_executive_project_cash
from routes.fixed_asset_api import generate_schedule
from routes.import_routes import import_karyawan, import_sync, import_ter
from routes.inventory_api import LotBody, get_lot, get_valuation_reconciliation, update_lot
from routes.material_procurement_report_api import get_material_procurement_report
from routes.payroll_tax_report_api import _fetch_tax_report_data
from routes.petty_cash_api import get_entity_ledger, get_petty_cash_summary
from routes.project_cash_absorption_api import rep_project_cash_absorption
from routes.project_profitability_api import _calculate_profitability_data
from routes.report_pdf_api import (
    _inventory_movement_context,
    _rab_estimate_context,
    _sales_invoice_context,
    _stocktake_worksheet_context,
    pdf_laporan_pph21,
    pdf_rekap_bpjs,
    pdf_rekap_gaji,
    pdf_rekap_gaji_mingguan,
)


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave2_test.db"
    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10001, 'PST', 'Kantor Pusat', 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10002, 'CBG1', 'Cabang Satu', 1)"
        )
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('head_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('inv_enabled', '1')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('status_pemotong_pph21', '1')")
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (1, 'owner1', 'Owner Satu', 'owner', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (2, 'staff_cbg', 'Staff Cabang', 'staff', 1, 10002)"
        )
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (1, 'AST', 'Aset', 'BS', 'D')")
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (2, 'LIA', 'Liabilitas', 'BS', 'K')")
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (4, 'REV', 'Pendapatan', 'PL', 'K')")
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (5, 'EXP', 'Beban', 'PL', 'D')")

        for kode, nama, cat_id, a1, a2 in (
            ("1110", "Bank BCA", 1, "ROLE_BANK", None),
            ("1120", "Kas Kecil", 1, "ROLE_CASH", None),
            ("1140", "Persediaan", 1, "ROLE_INVENTORY", None),
            ("1150", "Kasbon Tukang", 1, None, None),
            ("2110", "Hutang Usaha", 2, "ROLE_AP", None),
            ("4100", "Pendapatan Proyek", 4, "ROLE_REVENUE_MAIN", None),
            ("5100", "HPP Persediaan", 5, "ROLE_COGS", "PILAR_BAHAN"),
            ("5200", "Beban Penyusutan", 5, "ROLE_EXPENSE_OPERATIONAL", "PILAR_OPS"),
        ):
            c.execute(
                "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1, anchor_2) "
                "VALUES (?, ?, ?, 1, 1, 10001, ?, ?)",
                (kode, nama, cat_id, a1, a2),
            )

        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_kasbon_tk', '1150')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_kas_kecil', '1120')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('inv_coa_persediaan', '1140')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('inv_coa_hpp', '5100')")
        c.execute(
            "INSERT OR IGNORE INTO cost_centers (kode, nama, nilai_kontrak, is_active, branch_id) "
            "VALUES ('PRJ-001', 'Proyek Kopi', 100000000, 1, 10001)"
        )
        c.execute("UPDATE numbering_rules SET prefix = 'T' || SUBSTR(prefix, 1, 5)")

    yield str(db_file)
    invalidate_schema_cache()


def test_k10_inventory_valuation_branch_isolation(isolated_db):
    with db() as c:
        c.execute("INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, branch_id) VALUES ('MAT', 'Material', '1140', '5100', 10001)")
        c.execute("INSERT INTO inv_locations (kode, nama, branch_id) VALUES ('GDG-1', 'Gudang Cabang', 10002)")
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('ITM-K10', 'Besi Beton', 'FISIK', 'MAT', 'BTG', 5000000, 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_stock_balances (inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('ITM-K10', 'GDG-1', 10002, 5)"
        )
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10002')")
        with pytest.raises(HTTPException) as exc:
            execute_invoice_inventory_flow(
                c,
                direction="OUT",
                invoice_kode="SI-K10-1",
                tanggal="2026-11-22",
                location_kode="GDG-1",
                lines_data=[{"inv_item_kode": "ITM-K10", "qty": 2}],
            )
        assert exc.value.status_code == 400
        assert "cabang aktif" in exc.value.detail

        receive_value(c, "ITM-K10", 10002, 5, 30000000)
        jlines = []
        mvs = execute_invoice_inventory_flow(
            c,
            direction="OUT",
            invoice_kode="SI-K10-2",
            tanggal="2026-11-22",
            location_kode="GDG-1",
            lines_data=[{"inv_item_kode": "ITM-K10", "qty": 2}],
            journal_lines=jlines,
        )
        assert len(mvs) == 1
        assert float(jlines[0].debit) == 120000.0


def test_t21_project_labor_matrix_no_cartesian_and_remaining_kasbon(isolated_db):
    with db() as c:
        c.execute("INSERT INTO workers (kode, nama, is_active, branch_id) VALUES ('WRK-001', 'Pak Budi', 1, 10001)")
        c.execute("INSERT INTO labor_groups (id, kode, nama, is_active, branch_id) VALUES (1, 'GRP-1', 'Tim A', 1, 10001)")
        c.execute("INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (1, 1, 'WRK-001', 'Pak Budi', 'Tukang', 1, 10001)")
        c.execute(
            "INSERT INTO kasbon (kode, tanggal, tipe, worker_kode, nama_penerima, nominal, status, branch_id) "
            "VALUES ('KSB-001', '2026-11-01', 'TUKANG', 'WRK-001', 'Pak Budi', 50000000, 'POSTED', 10001)"
        )
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, is_active, branch_id) "
            "VALUES ('JRN-K1', '2026-11-01', 'KASBON', 'Cair kasbon', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, worker_kode, branch_id) "
            "VALUES ('JRN-K1', 1, '1150', 50000000, 0, 'WRK-001', 10001)"
        )
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, is_active, branch_id) "
            "VALUES ('JRN-K2', '2026-11-05', 'UPAH', 'Potong kasbon', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, worker_kode, branch_id) "
            "VALUES ('JRN-K2', 1, '1150', 0, 20000000, 'WRK-001', 10001)"
        )
        for idx in (1, 2, 3):
            uh_kode = f"UH-T21-{idx}"
            c.execute(
                "INSERT INTO upah_header (kode, tanggal, group_id, cost_center, status, branch_id) "
                "VALUES (?, '2026-11-10', 1, 'PRJ-001', 'Posted', 10001)",
                (uh_kode,),
            )
            c.execute(
                "INSERT INTO upah_lines (header_kode, id, member_id, worker_kode, hari_kerja_aktual, upah_pokok, branch_id) "
                "VALUES (?, 1, 1, 'WRK-001', 5, 10000000, 10001)",
                (uh_kode,),
            )

        res = ProjectLaborMatrixService.get_matrix(c, year=2026)

    proj = next(p for p in res["matrix_projects"] if p["cost_center_kode"] == "PRJ-001")
    assert proj["year_summary"]["outstanding_kasbon"] == 300000.0


def test_t22_material_procurement_report_real_partial_payment_and_branch(isolated_db):
    with db() as c:
        c.execute("INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES ('VND-1', 'Toko Besi', 1, 10001)")
        c.execute("INSERT INTO inv_categories (kode, nama, branch_id) VALUES ('MAT', 'Material', 10001)")
        c.execute("INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES ('ITM-1', 'Semen', 'FISIK', 'MAT', 'SAK', 1, 10001)")
        c.execute("INSERT OR IGNORE INTO payment_methods (kode, label, is_active) VALUES ('TRANSFER', 'Transfer', 1)")
        c.execute(
            "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, total_before_tax, total, status, is_active, branch_id) "
            "VALUES ('PI-T22', '2026-11-10', 'VND-1', 100000000, 100000000, 'PARTIAL', 1, 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines (header_kode, id, coa_kode, cost_center, nominal, inv_item_kode, qty, satuan, branch_id) "
            "VALUES ('PI-T22', 1, '5100', 'PRJ-001', 60000000, 'ITM-1', 6, 'SAK', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines (header_kode, id, coa_kode, cost_center, nominal, inv_item_kode, qty, satuan, branch_id) "
            "VALUES ('PI-T22', 2, '5100', 'PRJ-001', 40000000, 'ITM-1', 4, 'SAK', 10001)"
        )
        c.execute(
            "INSERT INTO payment_out_header (kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) "
            "VALUES ('PAY-T22-1', '2026-11-12', 'VND-1', 'TRANSFER', 30000000, 'POSTED', 10001)"
        )
        c.execute(
            "INSERT INTO payment_out_lines (header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) "
            "VALUES ('PAY-T22-1', 1, 'PI-T22', 30000000, 10001)"
        )
        # Payment di cabang lain (10002) tidak boleh tercampur
        c.execute(
            "INSERT INTO payment_out_header (kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) "
            "VALUES ('PAY-OTHER', '2026-11-12', 'VND-1', 'TRANSFER', 70000000, 'POSTED', 10002)"
        )
        c.execute(
            "INSERT INTO payment_out_lines (header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) "
            "VALUES ('PAY-OTHER', 1, 'PI-T22', 70000000, 10002)"
        )

    rep = get_material_procurement_report(
        start_date=None, end_date=None, cost_center=None, item_kode=None, search=None
    )
    assert rep["summary"]["total_belanja"] == Decimal("1000000.00")
    assert rep["summary"]["total_paid"] == Decimal("300000.00")
    assert rep["summary"]["total_unpaid"] == Decimal("700000.00")
    assert all(r["status_bayar"] == "SEBAGIAN" for r in rep["tab2_funding_trace"]["rows"])


def test_t23_payroll_tax_report_and_pdf_branch_master_join(isolated_db):
    with db() as c:
        c.execute("INSERT INTO employees (kode, nama, jabatan, no_ktp, npwp, status_ptkp, jenis_pegawai, is_active, branch_id) VALUES ('EMP-001', 'Siti HQ', 'Staf', '1234567890123456', '0123456789', 'TK/0', 'Tetap', 1, 10001)")
        c.execute("INSERT INTO workers (kode, nama, no_ktp, npwp, status_ptkp, jenis_pegawai, is_active, branch_id) VALUES ('WRK-001', 'Joko HQ', '6543210987654321', '', 'K/0', 'Harian', 1, 10001)")
        c.execute("INSERT INTO labor_groups (id, kode, nama, is_active, branch_id) VALUES (1, 'GRP-1', 'Grup HQ', 1, 10001)")
        c.execute("INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (1, 1, 'WRK-001', 'Joko HQ', 'Tukang', 1, 10001)")

        # Switch aktif ke Cabang 10002
        c.execute("UPDATE settings SET value='10002' WHERE key='current_branch_id'")

        c.execute("INSERT INTO gaji_header (kode, periode, tanggal, status, branch_id) VALUES ('GJ-C2', '2026-11', '2026-11-20', 'Posted', 10002)")
        c.execute("INSERT INTO gaji_lines (header_kode, id, employee_kode, gaji_pokok, pot_pph21, branch_id) VALUES ('GJ-C2', 1, 'EMP-001', 500000000, 10000000, 10002)")
        c.execute("INSERT INTO gaji_mingguan_header (kode, minggu_ke, tgl_mulai, tgl_akhir, tanggal, status, branch_id) VALUES ('GM-C2', 'M1', '2026-11-01', '2026-11-07', '2026-11-07', 'Posted', 10002)")
        c.execute("INSERT INTO gaji_mingguan_lines (header_kode, id, employee_kode, total_insentif, branch_id) VALUES ('GM-C2', 1, 'EMP-001', 50000000, 10002)")
        c.execute("INSERT INTO upah_header (kode, tanggal, group_id, cost_center, status, branch_id) VALUES ('UH-C2', '2026-11-15', 1, 'PRJ-001', 'Posted', 10002)")
        c.execute("INSERT INTO upah_lines (header_kode, id, member_id, worker_kode, hari_kerja_aktual, upah_pokok, pot_pph21, branch_id) VALUES ('UH-C2', 1, 1, 'WRK-001', 5, 100000000, 2000000, 10002)")
        c.execute(
            "INSERT INTO payroll_bpjs_results (source_type, source_kode, line_id, person_type, person_kode, regulation_version, input_hash, status, is_void, posted_at, bruto_bpjs_sen, pot_bpjs_kes_sen, branch_id, gaji_header_kode) "
            "VALUES ('GAJI', 'GJ-C2', 1, 'EMPLOYEE', 'EMP-001', 'v1', 'h1', 'Posted', 0, '2026-11-20', 500000000, 5000000, 10002, 'GJ-C2')"
        )
        c.execute(
            "INSERT INTO payroll_pph21_results (source_type, source_kode, line_id, person_type, person_kode, regulation_version, input_hash, status, is_void, posted_at, metode_pajak, current_bruto_sen, pot_pph21_sen, branch_id, gaji_header_kode) "
            "VALUES ('GAJI', 'GJ-C2', 1, 'EMPLOYEE', 'EMP-001', 'v1', 'h1', 'Posted', 0, '2026-11-20', 'TER_BULANAN', 500000000, 10000000, 10002, 'GJ-C2')"
        )

        tax_data = _fetch_tax_report_data(c, 10002, "2026-11-01", "2026-11-30")
        assert len(tax_data["karyawan"]) == 1
        assert tax_data["karyawan"][0]["nama"] == "Siti HQ"
        assert len(tax_data["tukang"]) == 1
        assert tax_data["tukang"][0]["nama"] == "Joko HQ"

    for fn in (pdf_rekap_gaji, pdf_rekap_gaji_mingguan, pdf_rekap_bpjs, pdf_laporan_pph21):
        resp = fn(start_date="2026-11-01", end_date="2026-11-30")
        assert resp.status_code == 200
        assert len(resp.body) > 0


def test_t24_fixed_asset_double_declining_balance(isolated_db):
    actor = {"id": 1, "username": "owner1"}
    with db() as c:
        c.execute("INSERT INTO asset_categories (id, nama, metode, branch_id) VALUES (1, 'Mesin DB', 'DB', 10001)")
        c.execute(
            "INSERT INTO fixed_assets (id, kode, nama, category_id, tanggal_beli, tanggal_awal, nilai_perolehan, nilai_residu, umur_ekonomis, status, branch_id) "
            "VALUES (1, 'FA-DB-1', 'Mesin CNC', 1, '2026-01-01', '2026-01-01', 12000000, 0, 4, 'AKTIF', 10001)"
        )

    res = generate_schedule("1", umur_tahun=None, idempotency_key=None, user=actor)
    assert res["ok"] is True
    assert res["generated"] == 48

    with db() as c:
        scheds = c.execute(
            "SELECT periode, beban_penyusutan, nilai_buku_akhir FROM depreciation_schedule WHERE asset_id=1 AND status='PENDING' ORDER BY periode"
        ).fetchall()
    assert len(scheds) == 48
    # Tahun 1 (rate 2/4 = 50% * 12_000_000 / 12 = 500_000/bln)
    assert scheds[0]["beban_penyusutan"] == 500000
    # Tahun 2 (50% * 6_000_000 / 12 = 250_000/bln)
    assert scheds[12]["beban_penyusutan"] == 250000
    # Tahun 3 (50% * 3_000_000 / 12 = 125_000/bln)
    assert scheds[24]["beban_penyusutan"] == 125000
    # Periode akhir disesuaikan hingga nilai residu (0)
    assert scheds[-1]["nilai_buku_akhir"] == 0


def test_t27_gaji_mingguan_void_blocked_when_consolidated(isolated_db):
    with db() as c:
        c.execute("INSERT INTO gaji_mingguan_header (kode, minggu_ke, tgl_mulai, tgl_akhir, tanggal, status, branch_id) VALUES ('GM-T27', 'M1', '2026-11-01', '2026-11-07', '2026-11-07', 'Posted', 10001)")
        c.execute("INSERT INTO gaji_header (kode, periode, tanggal, status, branch_id) VALUES ('GJ-T27', '2026-11', '2026-11-30', 'Posted', 10001)")
        c.execute(
            "INSERT INTO payroll_consolidation_events (weekly_source_kode, monthly_header_kode, is_void, branch_id) "
            "VALUES ('GM-T27', 'GJ-T27', 0, 10001)"
        )
        with pytest.raises(HTTPException) as exc:
            GajiMingguanService.del_gaji_mingguan(c, "GM-T27", actor="owner1")
        assert exc.value.status_code == 409


def test_t29_t40_cross_branch_idor_guards(isolated_db):
    with db() as c:
        c.execute("INSERT INTO rab_project (kode, nama_proyek, cost_center, created_by, branch_id) VALUES ('RAB-HQ', 'Proyek HQ', 'PRJ-001', 1, 10001)")
        c.execute("INSERT INTO rab_version (kode, project_kode, nomor_versi, status, total_rab, created_by, branch_id) VALUES ('RAB-HQ-V1', 'RAB-HQ', 1, 'DRAFT', 0, 1, 10001)")
        c.execute("INSERT INTO inv_locations (kode, nama, branch_id) VALUES ('GDG-HQ', 'Gudang HQ', 10001)")
        c.execute("INSERT INTO inv_movements (kode, tgl_transaksi, jenis, status, branch_id, location_kode) VALUES ('MOV-HQ', '2026-11-20', 'IN', 'POSTED', 10001, 'GDG-HQ')")
        c.execute("INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, branch_id, location_kode) VALUES ('SO-HQ', '2026-11-20', 'DRAFT', 10001, 'GDG-HQ')")
        c.execute("INSERT INTO customers (kode, nama, is_active, branch_id) VALUES ('CST-HQ', 'Klien HQ', 1, 10001)")
        c.execute("INSERT INTO sales_invoices (kode, tanggal, customer_kode, total, status, branch_id) VALUES ('SI-HQ', '2026-11-20', 'CST-HQ', 100000, 'OUTSTANDING', 10001)")
        c.execute("INSERT INTO inv_categories (kode, nama, branch_id) VALUES ('MAT', 'Material', 10001)")
        c.execute("INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES ('ITM-LOT', 'Cat', 'FISIK', 'MAT', 'KLG', 1, 10001)")
        c.execute("INSERT INTO inv_lots (id, inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) VALUES (99, 'ITM-LOT', 'LOT-HQ', 10, 10, 10001)")

        # Switch aktif ke Cabang 10002
        c.execute("UPDATE settings SET value='10002' WHERE key='current_branch_id'")

        for fn, arg in (
            (_rab_estimate_context, "RAB-HQ-V1"),
            (_inventory_movement_context, "MOV-HQ"),
            (_stocktake_worksheet_context, "SO-HQ"),
            (_sales_invoice_context, "SI-HQ"),
        ):
            with pytest.raises(HTTPException) as exc:
                fn(c, arg)
            assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc_lot_get:
        get_lot(99)
    assert exc_lot_get.value.status_code == 404

    with pytest.raises(HTTPException) as exc_lot_put:
        update_lot(99, LotBody(inv_item_kode="ITM-LOT", no_lot="LOT-X", qty_awal=5), u={"id": 2})
    assert exc_lot_put.value.status_code == 404

    with pytest.raises(HTTPException) as exc_recon:
        get_valuation_reconciliation(branch_id=10001, user={"id": 2, "username": "staff_cbg", "role": "staff"})
    assert exc_recon.value.status_code == 403


def test_t42_payroll_pdf_readonly_get_and_draft_guard(isolated_db):
    actor = {"id": 1, "username": "owner1"}
    with db() as c:
        c.execute("INSERT INTO employees (kode, nama, is_active, branch_id) VALUES ('EMP-1', 'Adi', 1, 10001)")
        c.execute("INSERT INTO workers (kode, nama, is_active, branch_id) VALUES ('WRK-1', 'Budi', 1, 10001)")
        c.execute("INSERT INTO labor_groups (id, kode, nama, is_active, branch_id) VALUES (1, 'GRP-1', 'Grup 1', 1, 10001)")
        c.execute("INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (1, 1, 'WRK-1', 'Budi', 'Tukang', 1, 10001)")
        c.execute("INSERT INTO upah_header (kode, tanggal, group_id, cost_center, status, branch_id) VALUES ('UH-DFT', '2026-11-20', 1, 'PRJ-001', 'Draft', 10001)")
        c.execute("INSERT INTO upah_lines (header_kode, id, member_id, worker_kode, upah_pokok, branch_id) VALUES ('UH-DFT', 1, 1, 'WRK-1', 10000000, 10001)")
        c.execute("INSERT INTO upah_header (kode, tanggal, group_id, cost_center, status, branch_id) VALUES ('UH-PST', '2026-11-20', 1, 'PRJ-001', 'Posted', 10001)")
        c.execute("INSERT INTO upah_lines (header_kode, id, member_id, worker_kode, upah_pokok, branch_id) VALUES ('UH-PST', 1, 1, 'WRK-1', 10000000, 10001)")
        c.execute("INSERT INTO gaji_header (kode, periode, tanggal, status, branch_id) VALUES ('GJ-DFT', '2026-11', '2026-11-20', 'Draft', 10001)")
        c.execute("INSERT INTO gaji_mingguan_header (kode, minggu_ke, tgl_mulai, tgl_akhir, tanggal, status, branch_id) VALUES ('GM-DFT', 'M1', '2026-11-01', '2026-11-07', '2026-11-07', 'Draft', 10001)")
        c.execute("INSERT OR IGNORE INTO payment_methods (kode, label, is_active) VALUES ('TRANSFER', 'Transfer', 1)")
        c.execute("INSERT INTO payment_out_header (kode, tanggal, payment_method_kode, nominal_total, status, branch_id) VALUES ('PO-DFT', '2026-11-20', 'TRANSFER', 100000, 'DRAFT', 10001)")

    # GET /upah/{kode}/print harus 100% read-only
    get_resp = print_upah_pdf("UH-DFT")
    assert get_resp.status_code == 200
    assert get_resp.body.startswith(b"%PDF")

    with db() as c:
        pc = c.execute("SELECT print_count FROM upah_header WHERE kode='UH-DFT'").scalar()
        dpl = c.execute("SELECT COUNT(*) FROM document_print_log").scalar()
    assert pc == 0
    assert dpl == 0

    # Semua jalur cetak resmi menolak DRAFT dengan HTTP 409
    with pytest.raises(HTTPException) as exc1:
        print_upah_slip_official("UH-DFT", user=actor)
    assert exc1.value.status_code == 409

    with pytest.raises(HTTPException) as exc2:
        print_gaji_pdf("GJ-DFT")
    assert exc2.value.status_code == 409

    with pytest.raises(HTTPException) as exc3:
        print_gaji_mingguan_pdf("GM-DFT")
    assert exc3.value.status_code == 409

    with pytest.raises(HTTPException) as exc4:
        print_payroll_disbursement("PO-DFT", user=actor)
    assert exc4.value.status_code == 409

    # Cetak resmi upah Posted mencatat document_print_log & print_count
    post_resp = print_upah_slip_official("UH-PST", user=actor)
    assert post_resp.status_code == 200
    assert post_resp.headers["X-Print-Copy-No"] == "1"
    with db() as c:
        pc_pst = c.execute("SELECT print_count FROM upah_header WHERE kode='UH-PST'").scalar()
        dpl_pst = c.execute("SELECT printed_by FROM document_print_log WHERE document_kode='UH-PST'").scalar()
    assert pc_pst == 1
    assert dpl_pst == "owner1"


def test_t44_payroll_master_actor_audit_trail(isolated_db):
    actor = {"id": 1, "username": "hr_operator"}
    w_res = post_worker(WorkerBody(nama="Tukang Audit", no_ktp="3271000000000001", status_ptkp="TK/0"), user=actor)
    w_kode = w_res["kode"]
    put_worker(w_kode, WorkerBody(kode=w_kode, nama="Tukang Audit Edit", no_ktp="3271000000000001", status_ptkp="TK/0"), user=actor)

    g_res = post_group(GroupBody(nama="Grup Audit", mandor_worker_kode=w_kode), user=actor)
    g_kode = g_res["kode"]
    gid = g_res["id"]
    put_group(g_kode, GroupBody(kode=g_kode, nama="Grup Audit Edit", mandor_worker_kode=w_kode), user=actor)

    post_member(MemberBody(group_id=gid, nama="Anggota Lepas", jabatan="Tukang", no_ktp="3271000000000002"), user=actor)
    with db() as c:
        mem_id = c.execute("SELECT id FROM labor_members WHERE group_id=? AND worker_kode IS NULL", (gid,)).scalar()
    put_member(mem_id, MemberBody(group_id=gid, nama="Anggota Lepas Edit", jabatan="Tukang", no_ktp="3271000000000002"), user=actor)
    deactivate_member(g_kode, w_kode, user=actor)
    deactivate_group(g_kode, user=actor)

    e_res = post_employee(EmployeeBody(nama="Staf Audit", no_ktp="3271000000000003", status_ptkp="TK/0"), user=actor)
    e_kode = e_res["kode"]
    put_employee(e_kode, EmployeeBody(kode=e_kode, nama="Staf Audit Edit", no_ktp="3271000000000003", status_ptkp="TK/0"), user=actor)

    with db() as c:
        audits = c.execute("SELECT table_name, action, user FROM audit_log ORDER BY id").fetchall()
    assert len(audits) >= 9
    assert all(a["user"] == "hr_operator" for a in audits)


def _make_xlsx_upload(filename: str, rows_data: list[list]):
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rows_data:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return UploadFile(
        filename=filename,
        file=buf,
        headers={"content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    )


def test_t37_import_ter_branch_guard_audit_and_import_sync(isolated_db):
    actor = {"id": 1, "username": "hr_importer"}
    ter_rows = [
        ["Kode", "Kategori", "Frek", "Min", "Max", "Tarif", "Mulai"],
        ["TER-TEST-1", "A", "BULANAN", 0, 5400000, 0, "2026-01-01"],
    ]

    with db() as c:
        c.execute("UPDATE settings SET value='10002' WHERE key='current_branch_id'")

    with pytest.raises(HTTPException) as exc_branch:
        asyncio.run(import_ter(_make_xlsx_upload("ter.xlsx", ter_rows), user=actor))
    assert exc_branch.value.status_code == 403

    with db() as c:
        c.execute("UPDATE settings SET value='10001' WHERE key='current_branch_id'")

    ter_res = asyncio.run(import_ter(_make_xlsx_upload("ter.xlsx", ter_rows), user=actor))
    assert ter_res["imported"] == 1

    emp_rows = [
        ["kode", "nama", "jabatan", "divisi", "ktp", "npwp", "telp", "alamat", "gaji", "tgl_masuk", "status", "bpjs_kes", "bpjs_tk", "email", "ptkp"],
        ["EMP-IMP-1", "Import User", "Staff", "Ops", "3271000000000099", "", "0812", "Jl A", 5000000, "2026-01-01", "Aktif", "", "", "", "TK/0"],
    ]
    emp_res = asyncio.run(import_karyawan(_make_xlsx_upload("emp.xlsx", emp_rows), user=actor))
    assert emp_res["imported"] == 1

    with db() as c:
        ter_creator = c.execute("SELECT created_by FROM tax_ter_rates WHERE kode_ter='TER-TEST-1'").scalar()
        emp_creator = c.execute("SELECT created_by FROM employees WHERE kode='EMP-IMP-1'").scalar()
        audits = c.execute("SELECT table_name, user FROM audit_log WHERE table_name IN ('tax_ter_rates', 'employees')").fetchall()
    assert ter_creator == "hr_importer"
    assert emp_creator == "hr_importer"
    assert {(a["table_name"], a["user"]) for a in audits} == {
        ("tax_ter_rates", "hr_importer"),
        ("employees", "hr_importer"),
    }

    sync_payload = {
        "headers": [
            {"kode": "JRN-SYNC-1", "tanggal": "2026-11-20", "modul": "GL", "keterangan": "Sync 1", "branch_id": 10001},
            {"kode": "JRN-SYNC-2", "tanggal": "2026-11-20", "modul": "GL", "keterangan": "Sync 2", "branch_id": 10001},
        ],
        "lines": [
            {"header_kode": "JRN-SYNC-1", "coa_kode": "1110", "debit": 100000, "kredit": 0, "branch_id": 10001},
            {"header_kode": "JRN-SYNC-1", "coa_kode": "4100", "debit": 0, "kredit": 100000, "branch_id": 10001},
            {"header_kode": "JRN-SYNC-2", "coa_kode": "1110", "debit": 200000, "kredit": 0, "branch_id": 10001},
            {"header_kode": "JRN-SYNC-2", "coa_kode": "4100", "debit": 0, "kredit": 200000, "branch_id": 10001},
        ],
    }
    sync_file = UploadFile(
        filename="sync.json",
        file=io.BytesIO(json.dumps(sync_payload).encode("utf-8")),
    )
    sync_res = asyncio.run(import_sync(sync_file, user=actor))
    assert sync_res["imported"] == 2


def test_t05_t16_t17_t18_no_like_refund_and_dynamic_coa_taxonomy(isolated_db):
    with db() as c:
        c.execute("INSERT INTO employees (kode, nama, is_active, branch_id) VALUES ('EMP-PC', 'Rina', 1, 10001)")
        c.execute(
            "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, nominal, status, is_void, is_active, branch_id) "
            "VALUES ('PC-OUT-1', '2026-11-10', 'KELUAR', 'EMP-PC', 50000000, 'LUNAS', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, nominal, status, is_void, is_active, branch_id) "
            "VALUES ('PTJ-1', '2026-11-11', 'PERTANGGUNGJAWABAN', 'EMP-PC', 30000000, 'LUNAS', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO petty_cash_lines (petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, link_02) "
            "VALUES ('PC-OUT-1', 1, '2026-11-11', 'JRN-NONREF', 'Pembelian tiket non-refundable', 30000000, '5200', 'PTJ-1')"
        )
        c.execute(
            "INSERT INTO petty_cash_lines (petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, link_02) "
            "VALUES ('PC-OUT-1', 2, '2026-11-12', 'JRN-REF-1', 'Pengembalian Sisa', 20000000, '1110', 'REFUND')"
        )
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, is_active, branch_id) "
            "VALUES ('JRN-NONREF', '2026-11-11', 'KAS_KECIL', 'Non-refund', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, is_active, branch_id) "
            "VALUES ('JRN-REF-1', '2026-11-12', 'KAS_KECIL', 'Refund', 0, 1, 10001)"
        )

        # Custom non-prefix COA untuk T-16, T-17, T-18
        c.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1, anchor_2) VALUES ('9100', 'Pendapatan Non-Prefix', 4, 1, 1, 10001, 'ROLE_REVENUE_MAIN', NULL)")
        c.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1, anchor_2) VALUES ('9200', 'Upah Non-Prefix', 5, 1, 1, 10001, 'ROLE_COGS', 'PILAR_UPAH')")
        c.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1, anchor_2) VALUES ('9300', 'Subkon Non-Prefix', 5, 1, 1, 10001, 'ROLE_COGS', 'PILAR_SUBKON')")
        c.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1, anchor_2) VALUES ('9400', 'Ops Non-Prefix', 5, 1, 1, 10001, 'ROLE_EXPENSE_OPERATIONAL', 'PILAR_OPS')")

        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, is_active, branch_id) "
            "VALUES ('JRN-TAXO', '2026-11-15', 'GL', 'Uji Taksonomi', 0, 1, 10001)"
        )
        c.execute("INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JRN-TAXO', 1, '1110', 90000000, 0, NULL, 10001)")
        c.execute("INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JRN-TAXO', 2, '9100', 0, 90000000, 'PRJ-001', 10001)")
        c.execute("INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JRN-TAXO', 3, '9200', 30000000, 0, 'PRJ-001', 10001)")
        c.execute("INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JRN-TAXO', 4, '9300', 20000000, 0, 'PRJ-001', 10001)")
        c.execute("INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JRN-TAXO', 5, '9400', 10000000, 0, 'PRJ-001', 10001)")
        c.execute("INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JRN-TAXO', 6, '1110', 0, 60000000, NULL, 10001)")

    pc_summary = get_petty_cash_summary()
    assert len(pc_summary) == 1
    assert pc_summary[0]["unreconciled_amount"] == Decimal("200000.00")

    ledger = get_entity_ledger("EMPLOYEE", "EMP-PC")
    refund_rows = [r for r in ledger if r["is_refund"] == 1]
    non_refund_rows = [r for r in ledger if r["keterangan"] == "Pembelian tiket non-refundable"]
    assert len(refund_rows) == 1
    assert len(non_refund_rows) == 1 and non_refund_rows[0]["is_refund"] == 0

    abs_res = rep_project_cash_absorption(cost_center="PRJ-001")
    assert abs_res["projects"][0]["incurred_upah"] == 300000.0
    assert abs_res["projects"][0]["incurred_subkon"] == 200000.0
    assert abs_res["projects"][0]["incurred_ops"] == 100000.0

    exec_res = rep_executive_project_cash(mode="all", cost_center="PRJ-001")
    assert exec_res["projects"][0]["upah"] == 300000.0
    assert exec_res["projects"][0]["subkon"] == 200000.0
    assert exec_res["projects"][0]["ops_lapangan"] == 100000.0

    with db() as c:
        prof = _calculate_profitability_data(c, "PRJ-001")
    assert prof["summary"]["total_pendapatan_sen"] == 90000000
    assert prof["summary"]["total_upah_sen"] == 30000000
    assert prof["summary"]["total_hpp_sen"] == 20000000
    assert prof["summary"]["total_operasional_sen"] == 10000000
