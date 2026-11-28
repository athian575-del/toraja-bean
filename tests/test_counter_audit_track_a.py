"""Regression test suite verifying TRACK A (TIER 1 - TIER 5) remediations on DBV-87."""

from decimal import Decimal

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import core.database.data_paths as data_paths
import core.db_adapter as db_adapter
import payroll.domain.payroll_orchestrator as payroll_orchestrator
import payroll.services.gaji_mingguan_service as gaji_mingguan_service
import rab.repositories as rab_repo
import rab.services as rab_services
import routes.annual_closing_routes as annual_closing_routes
import routes.contractor_billing_api as contractor_billing_api
import routes.customer_dp_api as customer_dp_api
import routes.fixed_asset_api as fixed_asset_api
import routes.material_procurement_report_api as material_procurement_report_api
import routes.period_routes as period_routes
import routes.petty_cash_api as petty_cash_api
import routes.report_pdf_api as report_pdf_api
import routes.saldo_awal_api as saldo_awal_api
import routes.tax_api as tax_api
from core.db_adapter import db, invalidate_schema_cache
from core.inventory_valuation import (
    execute_invoice_inventory_flow,
    get_or_create_valuation,
    inventory_stock_card,
    inventory_stock_value_rows,
)
from core.models import FixedAssetBody, SaldoAwalBody
from payroll.repositories.employee_repo import EmployeeRepository
from payroll.repositories.member_repo import MemberRepository
from payroll.repositories.worker_repo import WorkerRepository
from payroll.routes.payroll_api_router import FotoBody, update_member_foto
from payroll.services.project_labor_matrix_service import ProjectLaborMatrixService
from routes.contractor_billing_api import ContractorBillingCreate, RetentionClaimBody
from routes.saldo_awal_api import SaldoAwalBatchBody, SaldoAwalItem

OWNER_USER = {"id": 99, "username": "owner1", "role": "owner"}


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "track_a_test.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    monkeypatch.setattr(data_paths, "UPLOAD_DIR", str(upload_dir))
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
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('setup_completed', '1')")
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (99, 'owner1', 'Owner Satu', 'owner', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (1, 'AST', 'Aset', 'BS', 'D')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (2, 'LIA', 'Liabilitas', 'BS', 'K')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (3, 'EQT', 'Ekuitas', 'BS', 'K')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (5, 'EXP', 'Beban', 'PL', 'D')"
        )
        for kode, nama, cat_id in [
            ("1-1001", "Kas Besar", 1),
            ("1-1200", "Persediaan Barang", 1),
            ("1-2100", "Peralatan Proyek", 1),
            ("1-2199", "Akumulasi Penyusutan Peralatan", 1),
            ("3-1001", "Modal Disetor", 3),
            ("5-1100", "Beban Penyusutan", 5),
            ("5-1200", "Beban HPP Material", 5),
            ("5-9100", "Rugi Pelepasan Aset", 5),
        ]:
            c.execute(
                "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
                "VALUES (?, ?, ?, 1, 1, 10001)",
                (kode, nama, cat_id),
            )
        c.execute(
            "INSERT OR IGNORE INTO payment_methods (kode, label, default_coa_kode, is_active) "
            "VALUES ('TUNAI', 'Kas Tunai', '1-1001', 1)"
        )

    yield {"db_file": db_file, "upload_dir": upload_dir}
    invalidate_schema_cache()


# ── TIER 1 ────────────────────────────────────────────────────────────────────


def test_t1_1_saldo_awal_zero_sum_lock_and_delete(isolated_db):
    # Unbalanced batch must fail 400
    with pytest.raises(HTTPException) as exc_unbal:
        saldo_awal_api.post_saldo_awal(
            SaldoAwalBatchBody(
                periode="2026",
                items=[
                    SaldoAwalItem(coa_kode="1-1001", debit=Decimal("100000"), kredit=Decimal("0")),
                    SaldoAwalItem(coa_kode="3-1001", debit=Decimal("0"), kredit=Decimal("50000")),
                ],
            ),
            idempotency_key=None,
            user=OWNER_USER,
        )
    assert exc_unbal.value.status_code == 400

    # Balanced batch succeeds
    res = saldo_awal_api.post_saldo_awal(
        SaldoAwalBatchBody(
            periode="2026",
            items=[
                SaldoAwalItem(coa_kode="1-1001", debit=Decimal("100000"), kredit=Decimal("0")),
                SaldoAwalItem(coa_kode="3-1001", debit=Decimal("0"), kredit=Decimal("100000")),
            ],
        ),
        idempotency_key=None,
        user=OWNER_USER,
    )
    assert res["ok"] is True

    # Single-row update breaking zero-sum must fail 400
    with pytest.raises(HTTPException) as exc_single:
        saldo_awal_api.post_saldo_awal(
            SaldoAwalBody(coa_kode="1-1001", periode="2026", debit=Decimal("120000"), kredit=Decimal("0")),
            idempotency_key=None,
            user=OWNER_USER,
        )
    assert exc_single.value.status_code == 400

    # Delete breaking zero-sum must fail 400
    with pytest.raises(HTTPException) as exc_del:
        saldo_awal_api.del_saldo_awal("1-1001", "2026", user=OWNER_USER)
    assert exc_del.value.status_code == 400

    # Lock 2026 -> locks only 2026, leaves 2027 editable
    lock_res = saldo_awal_api.lock_saldo_awal(periode="2026", idempotency_key=None, user=OWNER_USER)
    assert lock_res["ok"] is True

    with pytest.raises(HTTPException) as exc_locked:
        saldo_awal_api.post_saldo_awal(
            SaldoAwalBatchBody(
                periode="2026",
                items=[
                    SaldoAwalItem(coa_kode="1-1001", debit=Decimal("200000"), kredit=Decimal("0")),
                    SaldoAwalItem(coa_kode="3-1001", debit=Decimal("0"), kredit=Decimal("200000")),
                ],
            ),
            idempotency_key=None,
            user=OWNER_USER,
        )
    assert exc_locked.value.status_code == 400

    res_2027 = saldo_awal_api.post_saldo_awal(
        SaldoAwalBatchBody(
            periode="2027",
            items=[
                SaldoAwalItem(coa_kode="1-1001", debit=Decimal("50000"), kredit=Decimal("0")),
                SaldoAwalItem(coa_kode="3-1001", debit=Decimal("0"), kredit=Decimal("50000")),
            ],
        ),
        idempotency_key=None,
        user=OWNER_USER,
    )
    assert res_2027["ok"] is True


def test_t1_2_inventory_stock_card_location_closing_balance(isolated_db):
    with db() as c:
        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
            "VALUES ('CAT-MAT', 'Material', '1-1200', '5-1200', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-A', 'Gudang A', 'GUDANG_UTAMA', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-001', 'Semen', 'FISIK', 'CAT-MAT', 'SAK', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, location_kode, status, branch_id, created_by) "
            "VALUES ('MOV-001', '2026-01-10', 'IN', 'LOC-A', 'POSTED', 10001, 'owner1')"
        )
        c.execute(
            "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) "
            "VALUES ('MOV-001', 1, 'ITM-001', 10, 5000000, 50000000, 'LOC-A', 10001)"
        )

    with db() as c:
        card = inventory_stock_card(
            c, "ITM-001", 10001, location_kode="LOC-A", from_date="2026-02-01", to_date="2026-02-28"
        )
    assert card["opening_balance"] == 10.0
    assert card["closing_balance"] == 10.0
    assert card["movements"] == []


def test_t1_3_payroll_orchestrator_negative_bruto_guard(isolated_db):
    with db() as c:
        with pytest.raises(ValueError, match="bruto_bpjs_sen"):
            payroll_orchestrator.calculate_all(
                c,
                person_kode="EMP-001",
                jenis_pegawai="Tetap",
                source_type="GAJI",
                tanggal="2026-05-01",
                ikut_bpjs_kes=1,
                ikut_bpjs_tk=1,
                kelas_risiko_jkk="4",
                status_ptkp="TK/0",
                npwp_ada=1,
                bruto_bpjs_sen=-100,
                bruto_pph_sen=0,
            )
        with pytest.raises(ValueError, match="bruto_pph_sen"):
            payroll_orchestrator.calculate_all(
                c,
                person_kode="EMP-001",
                jenis_pegawai="Tetap",
                source_type="GAJI",
                tanggal="2026-05-01",
                ikut_bpjs_kes=1,
                ikut_bpjs_tk=1,
                kelas_risiko_jkk="4",
                status_ptkp="TK/0",
                npwp_ada=1,
                bruto_bpjs_sen=0,
                bruto_pph_sen=-500,
            )


def test_t1_4_fixed_asset_ddb_remaining_months_and_put_guard(isolated_db):
    with db() as c:
        cat_id = c.execute(
            "INSERT INTO asset_categories (nama, metode, coa_kode, coa_akumulasi, coa_beban, is_active, branch_id) "
            "VALUES ('Mesin DDB', 'DB', '1-2100', '1-2199', '5-1100', 1, 10001) RETURNING id"
        ).scalar()
        aid = c.execute(
            "INSERT INTO fixed_assets (kode, nama, category_id, tanggal_beli, nilai_perolehan, nilai_residu, akumulasi_awal, umur_ekonomis, tanggal_awal, status, is_active, branch_id, created_by) "
            "VALUES ('AST-001', 'Genset', ?, '2026-01-01', 240000000, 0, 0, 2, '2026-01-01', 'AKTIF', 1, 10001, 'owner1') RETURNING id",
            (cat_id,),
        ).scalar()
        # Simulate 12 months already POSTED (total 120,000,000 sen)
        nb = 240000000
        akm = 0
        for m in range(1, 13):
            beban = 10000000
            akm += beban
            nb_end = nb - beban
            c.execute(
                "INSERT INTO depreciation_schedule (asset_id, periode, nilai_buku_awal, beban_penyusutan, akumulasi, nilai_buku_akhir, status, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, 'POSTED', 10001)",
                (aid, f"2026-{m:02d}", nb, beban, akm, nb_end),
            )
            nb = nb_end

    # Regenerate schedule: must generate exactly 12 remaining months and reach residu 0 on final month
    gen_res = fixed_asset_api.generate_schedule(
        str(aid), umur_tahun=None, idempotency_key=None, user=OWNER_USER
    )
    assert gen_res["ok"] is True

    with db() as c:
        pending_rows = c.execute(
            "SELECT periode, beban_penyusutan, nilai_buku_akhir FROM depreciation_schedule "
            "WHERE asset_id=? AND status='PENDING' ORDER BY periode",
            (aid,),
        ).fetchall()
    assert len(pending_rows) == 12
    assert pending_rows[0]["periode"] == "2027-01"
    assert pending_rows[-1]["periode"] == "2027-12"
    assert int(pending_rows[-1]["nilai_buku_akhir"]) == 0

    # put_fixed_asset on asset with POSTED depreciation must fail 400
    with pytest.raises(HTTPException) as exc_put:
        fixed_asset_api.put_fixed_asset(
            str(aid),
            FixedAssetBody(
                nama="Genset Edit",
                category_id=cat_id,
                tanggal_beli="2026-01-01",
                nilai_perolehan=Decimal("2400000"),
                umur_ekonomis=2,
            ),
            user=OWNER_USER,
        )
    assert exc_put.value.status_code == 400


# ── TIER 2 ────────────────────────────────────────────────────────────────────


def test_t2_1_customer_dp_void_anchor_guard(isolated_db):
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_header (kode, tanggal, payment_method_kode, status, nominal_total, anchor_1, branch_id, created_by) "
            "VALUES ('PIN-NON-DP', '2026-06-01', 'TUNAI', 'POSTED', 100000, 'NORMAL', 10001, 'owner1')"
        )
    with pytest.raises(HTTPException) as exc_non_dp:
        customer_dp_api.void_down_payment("PIN-NON-DP", user=OWNER_USER)
    assert exc_non_dp.value.status_code in (400, 404)


def test_t2_2_petty_cash_summary_cte(isolated_db):
    res = petty_cash_api.get_petty_cash_summary(start_date=None, end_date=None)
    assert isinstance(res, list)


def test_t2_3_draft_gaji_mingguan_kode_sequence(isolated_db):
    with db() as c:
        k1 = gaji_mingguan_service._generate_draft_gaji_mingguan_kode(c, "2026-06-15")
        assert k1 == "DFT-GJM-2606-001"
        c.execute(
            "INSERT INTO gaji_mingguan_header (kode, minggu_ke, tgl_mulai, tgl_akhir, tanggal, status, branch_id, created_by) "
            "VALUES (?, 'W24', '2026-06-08', '2026-06-14', '2026-06-15', 'Draft', 10001, 'owner1')",
            (k1,),
        )
        k2 = gaji_mingguan_service._generate_draft_gaji_mingguan_kode(c, "2026-06-22")
        assert k2 == "DFT-GJM-2606-002"


def test_t2_4_get_or_create_valuation_idempotent(isolated_db):
    with db() as c:
        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
            "VALUES ('CAT-V', 'Val', '1-1200', '5-1200', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-VAL', 'Besi', 'FISIK', 'CAT-V', 'BTG', 1, 10001)"
        )
        r1 = get_or_create_valuation(c, "ITM-VAL", 10001)
        r2 = get_or_create_valuation(c, "ITM-VAL", 10001)
        assert r1["inv_item_kode"] == "ITM-VAL"
        assert r2["inv_item_kode"] == "ITM-VAL"
        assert int(r2["inventory_value_sen"]) == 0


# ── TIER 3 ────────────────────────────────────────────────────────────────────


def test_t3_1_rab_atomic_approve_and_negative_ahs_guard(isolated_db):
    with db() as c:
        c.execute(
            "INSERT INTO rab_project (kode, nama_proyek, status, created_by, branch_id) "
            "VALUES ('RABP-001', 'Proyek Uji', 'ACTIVE', 99, 10001)"
        )
        c.execute(
            "INSERT INTO rab_version (kode, project_kode, nomor_versi, label, status, total_rab, created_by, branch_id) "
            "VALUES ('RABV-001', 'RABP-001', 1, 'V1', 'DRAFT', 10000000, 99, 10001)"
        )
        rab_repo.approve_version(c, "RABV-001", 99, "OK")
        with pytest.raises(ValueError, match="APPROVED"):
            rab_repo.approve_version(c, "RABV-001", 99, "Double")

        # Negative AHS component price guard
        sat_id = c.execute(
            "INSERT INTO rab_satuan (kode, nama, created_by, branch_id) VALUES ('M2', 'Meter Persegi', 99, 10001) RETURNING id"
        ).scalar()
        ahs_id = c.execute(
            "INSERT INTO rab_ahs_master (kode, nama, satuan_id, created_by, branch_id) "
            "VALUES ('AHS-01', 'Pasang Bata', ?, 99, 10001) RETURNING id",
            (sat_id,),
        ).scalar()
        c.execute(
            "INSERT INTO rab_ahs_komponen (ahs_master_id, tipe, uraian, satuan_id, koefisien, created_by, branch_id) "
            "VALUES (?, 'BAHAN', 'Bata Merah', ?, 70.0, 99, 10001)",
            (ahs_id, sat_id),
        )
        with pytest.raises(ValueError, match="negatif"):
            rab_services.import_ahs_to_item(
                c, "ITEM-001", ahs_id, {"Bata Merah": -500}, created_by=99, branch_id=10001
            )


def test_t3_2_report_pdf_rab_status_and_slip_klip_cap(isolated_db):
    with db() as c:
        c.execute(
            "INSERT INTO rab_project (kode, nama_proyek, status, created_by, branch_id) "
            "VALUES ('RABP-PDF', 'Proyek PDF', 'ACTIVE', 99, 10001)"
        )
        c.execute(
            "INSERT INTO rab_version (kode, project_kode, nomor_versi, label, status, total_rab, created_by, branch_id) "
            "VALUES ('RABV-PDF', 'RABP-PDF', 1, 'V1', 'APPROVED', 5000000, 99, 10001)"
        )
        ctx = report_pdf_api._rab_estimate_context(c, "RABV-PDF", generated_by="PREVIEW")
        assert ctx["document"]["status"] == "POSTED"

        # Slip klip > 2000 unique kodes must reject 400
        too_many = ",".join(f"PI-{i:04d}" for i in range(2001))
        with pytest.raises(HTTPException) as exc_cap:
            report_pdf_api._purchase_slip_klip_context(c, kodes=too_many, generated_by="PREVIEW")
        assert exc_cap.value.status_code == 400


def test_t3_3_annual_closing_light_check_and_period_range(isolated_db):
    with db() as c:
        for m in range(1, 13):
            c.execute(
                "INSERT INTO period_lock (periode, status, branch_id, locked_by) "
                "VALUES (?, 'LOCKED', 10001, 'owner1')",
                (f"2026-{m:02d}",),
            )
        # Passes when clean
        annual_closing_routes._validate_annual_preconditions_light(c, 2026, 10001)

        # Insert REVOKED exception -> must block 400
        c.execute(
            "INSERT INTO period_close_exceptions "
            "(kode, periode, branch_id, exception_type, source_type, source_kode, reason, evidence_ref, status, requested_by, revoked_by, revoked_at, revoke_reason) "
            "VALUES ('PCE-001', '2026-06', 10001, 'BANK_UNRECONCILED', 'bank_statements', 'BS-1', 'Test', 'EV-1', 'REVOKED', 'owner1', 'owner1', '2026-06-30 10:00:00', 'Batal')"
        )
        with pytest.raises(HTTPException) as exc_rev:
            annual_closing_routes._validate_annual_preconditions_light(c, 2026, 10001)
        assert exc_rev.value.status_code == 400
        assert "REVOKED" in str(exc_rev.value.detail)

        # Remove exception, add DRAFT payment_in -> must block 400
        c.execute("DELETE FROM period_close_exceptions WHERE kode='PCE-001'")
        c.execute(
            "INSERT INTO payment_in_header (kode, tanggal, payment_method_kode, status, nominal_total, branch_id, created_by) "
            "VALUES ('PIN-DFT-1', '2026-06-15', 'TUNAI', 'DRAFT', 100000, 10001, 'owner1')"
        )
        with pytest.raises(HTTPException) as exc_dft:
            annual_closing_routes._validate_annual_preconditions_light(c, 2026, 10001)
        assert exc_dft.value.status_code == 400
        assert "DRAFT" in str(exc_dft.value.detail)

        # Period checklist range check: 2026-06 sees PIN-DFT-1; 2026-05 does not
        res_jun = period_routes.evaluate_period_checklist(c, "2026-06", 10001)
        assert any("Payment In" in b for b in res_jun["blockers"])
        res_may = period_routes.evaluate_period_checklist(c, "2026-05", 10001)
        assert not any("Payment In" in b for b in res_may["blockers"])


def test_t3_4_labor_matrix_fail_closed_and_material_report_posted_only(isolated_db):
    # 1. Labor matrix fail-closed when akun_kasbon_tk missing AND active POSTED worker kasbon exists
    with db() as c:
        c.execute("DELETE FROM settings WHERE key = 'akun_kasbon_tk'")
        c.execute(
            "INSERT INTO workers (kode, nama, is_active, branch_id) VALUES ('WRK-001', 'Tukang Uji', 1, 10001)"
        )
        res_clean = ProjectLaborMatrixService.get_matrix(c, year=2026)
        assert res_clean["year"] == 2026

        # Insert active POSTED worker kasbon -> must fail-closed HTTP 400
        c.execute(
            "INSERT INTO kasbon (kode, tanggal, worker_kode, nominal, status, is_active, branch_id, created_by) "
            "VALUES ('KSB-001', '2026-03-01', 'WRK-001', 50000000, 'POSTED', 1, 10001, 'owner1')"
        )
        with pytest.raises(HTTPException) as exc_ksb:
            ProjectLaborMatrixService.get_matrix(c, year=2026)
        assert exc_ksb.value.status_code == 400
        assert "akun_kasbon_tk" in str(exc_ksb.value.detail)

    # 2. Material procurement report: DRAFT payment_out must NOT count as paid
    with db() as c:
        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
            "VALUES ('CAT-P', 'Pasir', '1-1200', '5-1200', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-PASIR', 'Pasir Cor', 'FISIK', 'CAT-P', 'M3', 1, 10001)"
        )
        c.execute(
            "INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES ('VND-001', 'Toko Material', 1, 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, total, status, is_active, branch_id, created_by) "
            "VALUES ('PI-2603-001', '2026-03-10', 'VND-001', 10000000, 'OUTSTANDING', 1, 10001, 'owner1')"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines (header_kode, id, coa_kode, inv_item_kode, keterangan, qty, nominal, branch_id) "
            "VALUES ('PI-2603-001', 1, '5-1200', 'ITM-PASIR', 'Pasir', 1, 10000000, 10001)"
        )
        c.execute(
            "INSERT INTO payment_out_header (kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id, created_by) "
            "VALUES ('POUT-DFT-1', '2026-03-11', 'VND-001', 'TUNAI', 10000000, 'DRAFT', 10001, 'owner1')"
        )
        c.execute(
            "INSERT INTO payment_out_lines (header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) "
            "VALUES ('POUT-DFT-1', 1, 'PI-2603-001', 10000000, 10001)"
        )
        rep = material_procurement_report_api._build_report_data(
            c, 10001, start_date="2026-03-01", end_date="2026-03-31"
        )
    tab2_rows = rep["tab2_funding_trace"]["rows"]
    assert len(tab2_rows) == 1
    assert tab2_rows[0]["status_bayar"] == "BELUM_LUNAS"


# ── TIER 4 ────────────────────────────────────────────────────────────────────


def test_t4_1_contractor_billing_pydantic_guards(isolated_db):
    base = dict(tanggal="2026-05-01", project_kode="PRJ-001", progres_persen=50.0)
    assert ContractorBillingCreate(**base).ppn_tarif_bp is None

    for bad_kwargs in [
        {"dp_custom_percent": -1.0},
        {"dp_custom_percent": 101.0},
        {"retention_persen": -0.5},
        {"retention_persen": 150.0},
        {"ppn_tarif_bp": -1},
        {"ppn_tarif_bp": 10001},
    ]:
        with pytest.raises(ValidationError):
            ContractorBillingCreate(**base, **bad_kwargs)

    ret_base = dict(tanggal="2026-05-01", sumber_invoice_kode="KWT-2605-001", nominal_retensi_sen=100000)
    assert RetentionClaimBody(**ret_base, ppn_tarif_bp=1100).ppn_tarif_bp == 1100
    for bad_bp in (-1, 10001):
        with pytest.raises(ValidationError):
            RetentionClaimBody(**ret_base, ppn_tarif_bp=bad_bp)


def test_t4_1b_contractor_billing_list_over_500_chunk_250(isolated_db):
    with db() as c:
        c.execute(
            "INSERT INTO customers (kode, nama, is_active, branch_id) VALUES ('CST-501', 'Klien Bulk', 1, 10001)"
        )
        c.execute(
            "INSERT INTO cost_centers (kode, nama, is_active, branch_id) VALUES ('PRJ-501', 'Proyek Bulk', 1, 10001)"
        )
        for idx in range(1, 551):
            c.execute(
                "INSERT INTO kwitansi (kode, tanggal, cost_center, customer_kode, tipe, termin_ke, dpp_sen, ppn_sen, nominal_tagihan_sen, potongan_pph_sen, nominal_cair_sen, status, branch_id, created_by) "
                "VALUES (?, '2026-05-01', 'PRJ-501', 'CST-501', 'TERMIN', ?, 100000, 0, 100000, 0, 100000, 'POSTED', 10001, 'owner1')",
                (f"KWT-2605-{idx:04d}", idx),
            )
    rows_out = contractor_billing_api.list_contractor_billings(
        project_kode="PRJ-501", customer_kode=None, only_outstanding=False, limit=600, offset=0, user=OWNER_USER
    )
    assert len(rows_out) == 550


def test_t4_1c_contractor_billing_retention_and_dp_authoritative_guards(isolated_db):
    # Kontradiksi retention_persen (5% = 2jt) vs retention_sen (10jt = 25%) wajib ditolak fail-closed 400
    with pytest.raises(HTTPException) as exc_ret_mismatch:
        contractor_billing_api._resolve_kwitansi_retention(
            bruto_sen=40_000_000,
            retention_enabled=True,
            retention_persen=5.0,
            retention_sen=10_000_000,
        )
    assert exc_ret_mismatch.value.status_code == 400

    # Amount-first murni (tanpa retention_persen: 0.0 maupun None) menurunkan persen visual otomatis
    assert contractor_billing_api._resolve_kwitansi_retention(
        bruto_sen=40_000_000,
        retention_enabled=True,
        retention_persen=0.0,
        retention_sen=10_000_000,
    ) == (True, 25.0, 10_000_000)
    assert contractor_billing_api._resolve_kwitansi_retention(
        bruto_sen=40_000_000,
        retention_enabled=True,
        retention_persen=None,
        retention_sen=10_000_000,
    ) == (True, 25.0, 10_000_000)

    # Atau dihitung dari persen jika nominal tidak diisi (0)
    assert contractor_billing_api._resolve_kwitansi_retention(
        bruto_sen=40_000_000,
        retention_enabled=True,
        retention_persen=5.0,
        retention_sen=0,
    ) == (True, 5.0, 2_000_000)

    # Jika retention_enabled=False atau (0% dan 0 sen) -> dinormalisasi ke (False, 0.0, 0)
    assert contractor_billing_api._resolve_kwitansi_retention(
        bruto_sen=40_000_000,
        retention_enabled=False,
        retention_persen=5.0,
        retention_sen=10_000_000,
    ) == (False, 0.0, 0)
    assert contractor_billing_api._resolve_kwitansi_retention(
        bruto_sen=40_000_000,
        retention_enabled=True,
        retention_persen=0.0,
        retention_sen=0,
    ) == (False, 0.0, 0)


def test_t4_2_update_foto_removes_old_file_and_keeps_same_file(isolated_db):
    up_dir = isolated_db["upload_dir"]
    f_emp_old = up_dir / "emp_old.jpg"
    f_emp_new = up_dir / "emp_new.jpg"
    f_wrk_old = up_dir / "wrk_old.jpg"
    f_wrk_new = up_dir / "wrk_new.jpg"
    for f in (f_emp_old, f_emp_new, f_wrk_old, f_wrk_new):
        f.write_bytes(b"img")

    with db() as c:
        c.execute(
            "INSERT INTO employees (kode, nama, foto_ktp, is_active, branch_id) "
            "VALUES ('EMP-F1', 'Emp Foto', '/uploads/emp_old.jpg', 1, 10001)"
        )
        c.execute(
            "INSERT INTO workers (kode, nama, foto_ktp, is_active, branch_id) "
            "VALUES ('WRK-F1', 'Wrk Foto', '/uploads/wrk_old.jpg', 1, 10001)"
        )

        EmployeeRepository.update_foto(c, "EMP-F1", "/uploads/emp_new.jpg")
        WorkerRepository.update_foto(c, "WRK-F1", "/uploads/wrk_new.jpg")

        # Same-path update must NOT unlink the active file
        EmployeeRepository.update_foto(c, "EMP-F1", "/uploads/emp_new.jpg")

        # labor_members.foto_ktp belum ada di DDL DBV-87 (DDL-08) -> wajib fail-closed HTTP 501
        with pytest.raises(HTTPException) as exc_mem_repo:
            MemberRepository.update_foto(c, 1, "/uploads/mem_new.jpg")
        assert exc_mem_repo.value.status_code == 501
        assert "DBV-88" in str(exc_mem_repo.value.detail)

    with pytest.raises(HTTPException) as exc_mem_api:
        update_member_foto(1, FotoBody(foto_ktp="/uploads/mem_new.jpg"), user=OWNER_USER)
    assert exc_mem_api.value.status_code == 501

    assert not f_emp_old.exists() and f_emp_new.exists()
    assert not f_wrk_old.exists() and f_wrk_new.exists()


def test_t4_3_inventory_negative_total_line_and_stock_value_limit(isolated_db):
    with db() as c:
        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
            "VALUES ('CAT-L', 'Limit', '1-1200', '5-1200', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-L', 'Gudang L', 'GUDANG_UTAMA', 1, 10001)"
        )
        for idx in range(1, 5):
            c.execute(
                "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
                "VALUES (?, ?, 'FISIK', 'CAT-L', 'PCS', 1, 10001)",
                (f"ITM-L{idx}", f"Item {idx}"),
            )

        # Pagination limit & offset
        page = inventory_stock_value_rows(c, 10001, limit=2, offset=1)
        assert len(page) == 2
        assert page[0]["kode"] == "ITM-L2"
        assert page[1]["kode"] == "ITM-L3"

        # Negative total_line guard on ghost movement / receipt flow
        with pytest.raises(HTTPException) as exc_neg:
            execute_invoice_inventory_flow(
                c,
                direction="IN",
                invoice_kode="PI-NEG-1",
                tanggal="2026-05-01",
                location_kode="LOC-L",
                lines_data=[{"inv_item_kode": "ITM-L1", "qty": 2, "nom_sen": 10000, "diskon_sen": 50000}],
                actor="owner1",
            )
        assert exc_neg.value.status_code == 400
        assert "negatif" in str(exc_neg.value.detail).lower()


# ── TIER 5 ────────────────────────────────────────────────────────────────────


def test_t5_1_fixed_asset_disposal_no_name_error(isolated_db):
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_rugi_pelepasan_aset', '5-9100')"
        )
        cat_id = c.execute(
            "INSERT INTO asset_categories (nama, metode, coa_kode, coa_akumulasi, coa_beban, is_active, branch_id) "
            "VALUES ('Peralatan', 'SL', '1-2100', '1-2199', '5-1100', 1, 10001) RETURNING id"
        ).scalar()
        aid = c.execute(
            "INSERT INTO fixed_assets (kode, nama, category_id, tanggal_beli, nilai_perolehan, nilai_residu, akumulasi_awal, umur_ekonomis, tanggal_awal, status, is_active, branch_id, created_by) "
            "VALUES ('AST-DSP-1', 'Bor Listrik', ?, '2026-01-01', 100000000, 0, 25000000, 4, '2026-01-01', 'AKTIF', 1, 10001, 'owner1') RETURNING id",
            (cat_id,),
        ).scalar()

    res = fixed_asset_api.del_fixed_asset(str(aid), user=OWNER_USER)
    assert res == {"ok": True}

    with db() as c:
        fa = c.execute("SELECT status FROM fixed_assets WHERE id=?", (aid,)).fetchone()
        assert fa["status"] == "DISPOSED"
        jh = c.execute(
            "SELECT kode FROM journal_header WHERE source_type='disposal' AND source_kode=?",
            (str(aid),),
        ).fetchone()
        assert jh is not None
        sums = c.execute(
            "SELECT SUM(debit) AS dr, SUM(kredit) AS cr FROM journal_lines WHERE header_kode=?",
            (jh["kode"],),
        ).fetchone()
        assert int(sums["dr"]) == 100000000
        assert int(sums["cr"]) == 100000000


def test_t5_2_delete_tax_rate_no_name_error(isolated_db):
    with db() as c:
        tr_id = c.execute(
            "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, berlaku_mulai, is_active, branch_id, created_by) "
            "VALUES ('CUSTOM_TAX_1', 'Pajak Uji', 'PPH', 200, '2026-01-01', 1, 10001, 'owner1') RETURNING id"
        ).scalar()

    res = tax_api.delete_tax_rate(tr_id, user=OWNER_USER)
    assert res == {"ok": True}

    with db() as c:
        tr = c.execute("SELECT is_active FROM tax_rates WHERE id=?", (tr_id,)).fetchone()
        assert int(tr["is_active"]) == 0

    with pytest.raises(HTTPException) as exc_404:
        tax_api.delete_tax_rate(999999, user=OWNER_USER)
    assert exc_404.value.status_code == 404
