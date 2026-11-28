import io
import json
import logging
from contextlib import contextmanager
from decimal import Decimal

import openpyxl
import pytest
from fastapi import HTTPException

import banking.routes.bank_api_router as bank_api_router
import core.coa_parser as coa_parser
import core.db_adapter as db_adapter
import core.numbering as numbering_mod
import gl_engine.reports as gl_reports
import payroll.domain.payroll_orchestrator as payroll_orchestrator
import payroll.routes.payroll_api_router as payroll_api_router
import routes.admin_routes as admin_routes
import routes.annual_closing_routes as annual_closing_routes
import routes.arus_kas_api as arus_kas_api
import routes.bank_account_api as bank_account_api
import routes.coa_api as coa_api
import routes.customer_dp_api as customer_dp_api
import routes.dashboard_api as dashboard_api
import routes.direct_sales_api as direct_sales_api
import routes.fixed_asset_api as fixed_asset_api
import routes.inventory_api as inventory_api
import routes.partner_api as partner_api
import routes.payroll_tax_report_api as payroll_tax_report_api
import routes.period_routes as period_routes
import routes.petty_cash_api as petty_cash_api
import routes.project_api as project_api
import routes.report_pdf_api as report_pdf_api
import routes.reports_api as reports_api
import routes.sales_api as sales_api
import routes.settings_api as settings_api
import routes.tax_api as tax_api
from core.commercial_tax_settlement_service import create_commercial_settlement
from core.db_adapter import db, invalidate_schema_cache
from core.inventory_valuation import execute_invoice_inventory_flow, inventory_stock_card
from core.tax_settlement_service import create_settlement
from payroll.domain.pph21_calculator import calculate_pph21
from payroll.routes.payroll_api_router import KasbonBody
from payroll.services.kasbon_service import KasbonService
from payroll.services.owner_payroll_summary_service import OwnerPayrollSummaryService
from payroll.services.payroll_payment_service import PayrollPaymentService
from payroll.services.project_labor_matrix_service import ProjectLaborMatrixService
from payroll.services.project_labor_report_service import to_rupiah as report_to_rupiah
from routes.bank_account_api import BankAccountWithCoaBody
from routes.coa_api import COACategoryBody
from routes.customer_dp_api import CustomerDPBody
from routes.inventory_api import CategoryBody, StocktakeBody, StocktakeLineBody
from routes.partner_api import PaymentTermBody
from routes.petty_cash_api import (
    PettyCashBody,
    PettyCashLineModel,
    PettyCashPertjwbBody,
)
from routes.tax_api import TaxRateBody


@contextmanager
def count_db_executes(monkeypatch):
    stats = {"count": 0, "sqls": []}
    orig_execute = db_adapter._SQLiteAdapter.execute

    def _wrapped(self, sql, params=None):
        stats["count"] += 1
        stats["sqls"].append(sql)
        if params is None:
            return orig_execute(self, sql)
        return orig_execute(self, sql, params)

    monkeypatch.setattr(db_adapter._SQLiteAdapter, "execute", _wrapped)
    try:
        yield stats
    finally:
        monkeypatch.setattr(db_adapter._SQLiteAdapter, "execute", orig_execute)


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave4_test.db"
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
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('status_pkp', '0')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('pkp_status', '0')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('setup_completed', '1')")
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (99, 'owner1', 'Owner Satu', 'owner', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (100, 'staff1', 'Staff Cabang', 'staff', 1, 10002)"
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
            "VALUES (4, 'REV', 'Pendapatan', 'PL', 'K')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (5, 'EXP', 'Beban', 'PL', 'D')"
        )

        for kode, nama, cat_id, is_leaf, a1, a2 in (
            ("111000", "Bank Parent", 1, 0, None, None),
            ("111001", "Bank BCA", 1, 1, "ROLE_BANK", None),
            ("112001", "Kas Kecil", 1, 1, "ROLE_CASH", None),
            ("113001", "Piutang Usaha", 1, 1, "ROLE_AR", None),
            ("114001", "Persediaan", 1, 1, "ROLE_INVENTORY", None),
            ("115001", "Kasbon Tukang", 1, 1, None, None),
            ("115101", "Kasbon Karyawan", 1, 1, None, None),
            ("116001", "PPN Masukan", 1, 1, None, None),
            ("117001", "PPh 23 Dibayar Dimuka", 1, 1, None, None),
            ("211001", "Hutang Usaha", 2, 1, "ROLE_AP", None),
            ("212001", "PPN Keluaran", 2, 1, None, None),
            ("213001", "Uang Muka Pelanggan", 2, 1, None, None),
            ("214001", "Utang PPh 21", 2, 1, None, None),
            ("410001", "Pendapatan Proyek", 4, 1, "ROLE_REVENUE_MAIN", None),
            ("510001", "HPP Persediaan", 5, 1, "ROLE_COGS", "PILAR_BAHAN"),
            ("520001", "Beban Operasional", 5, 1, "ROLE_EXPENSE_OPERATIONAL", "PILAR_OPS"),
        ):
            c.execute(
                "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1, anchor_2) "
                "VALUES (?, ?, ?, ?, 1, 10001, ?, ?)",
                (kode, nama, cat_id, is_leaf, a1, a2),
            )

        c.execute(
            "INSERT OR REPLACE INTO coa_format (id, category_length, parent_length, child_length, is_locked) "
            "VALUES (1, 1, 3, 2, 1)"
        )
        c.execute(
            "UPDATE coa SET parent_id = (SELECT id FROM coa WHERE kode='111000') WHERE kode='111001'"
        )
        coa_parser.get_format(c=c, force_refresh=True)
        c.execute(
            "INSERT OR IGNORE INTO payment_methods (kode, label, akun_debet_default, is_active) "
            "VALUES ('CASH', 'Tunai', '112001', 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO payment_methods (kode, label, akun_debet_default, is_active, is_non_cash) "
            "VALUES ('TRANSFER', 'Transfer Bank', '111001', 1, 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
            "VALUES ('BCA-01', 'BCA', '1234567890', 'PT Test', '111001', 1, 10001)"
        )
        for key, val in (
            ("akun_kas", "112001"),
            ("akun_kas_kecil", "112001"),
            ("akun_kasbon_tk", "115001"),
            ("akun_kasbon_employee", "115101"),
            ("inv_coa_persediaan", "114001"),
            ("inv_coa_hpp", "510001"),
            ("ppn_masukan_coa", "116001"),
            ("ppn_keluaran_coa", "212001"),
            ("akun_ppn_keluaran", "212001"),
            ("akun_uang_muka_customer", "213001"),
            ("akun_pph21", "214001"),
            ("akun_piutang_usaha", "113001"),
            ("akun_piutang", "113001"),
            ("akun_hutang_usaha", "211001"),
            ("akun_hutang", "211001"),
        ):
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, val))

        c.execute(
            "INSERT OR IGNORE INTO customers (kode, nama, is_active, branch_id) VALUES ('CST-001', 'Klien Test', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO cost_centers (kode, nama, nilai_kontrak, is_active, branch_id) "
            "VALUES ('PRJ-001', 'Proyek Test', 100000000, 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('GUD-1', 'Gudang Utama', 'GUDANG_UTAMA', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO tax_jenis (kode, label, is_active) VALUES ('PPN', 'PPN', 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO employees (kode, nama, status_ptkp, jenis_pegawai, gaji_pokok, is_active, branch_id) "
            "VALUES ('EMP-001', 'Budi Karyawan', 'TK/0', 'Tetap', 500000000, 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO period_lock (periode, branch_id, status) VALUES ('2026-10', 10001, 'LOCKED')"
        )
        c.execute(
            "INSERT OR IGNORE INTO period_lock (periode, branch_id, status) VALUES ('2026-10', 10002, 'LOCKED')"
        )
        # Ensure numbering prefixes differ from factory defaults so validate_prefix_is_configured passes
        for ent, pfx in (
            ("customer_dp", "W4CDP"),
            ("kas_kecil", "W4KK"),
            ("petty_cash_pertanggungjawaban", "W4PTJ"),
            ("kasbon", "W4KSB"),
            ("tax_settlement", "W4TXS"),
            ("inv_stocktake", "W4ST"),
            ("inv_movement", "W4MV"),
            ("bank_account", "W4BNK"),
        ):
            c.execute("UPDATE numbering_rules SET prefix = ? WHERE entity_name = ?", (pfx, ent))

    yield str(db_file)
    coa_parser._cache_initialized = False
    coa_parser._cached_format = None
    invalidate_schema_cache()


# ── 1. SUNKEN FLAW #9: PERIOD LOCK ON DRAFT (S-07, S-09, S-18) ────────────────

def test_s07_s09_s18_draft_allowed_in_locked_period_while_direct_post_blocked(isolated_db):
    user = {"id": 99, "username": "owner1", "role": "owner"}

    # S-07: Customer DP draft succeeds on locked period 2026-10; direct post fails 400
    dp_draft_res = customer_dp_api.create_down_payment(
        CustomerDPBody(
            tanggal="2026-10-15",
            customer_kode="CST-001",
            payment_method_kode="TRANSFER",
            bank_account_kode="BCA-01",
            nominal_total=Decimal("100000"),
            keterangan="Proforma DP periode terkunci",
            is_draft=True,
        ),
        idempotency_key=None,
        user=user,
    )
    assert dp_draft_res["status"] == "DRAFT"

    with pytest.raises(HTTPException) as exc_dp_post:
        customer_dp_api.create_down_payment(
            CustomerDPBody(
                tanggal="2026-10-15",
                customer_kode="CST-001",
                payment_method_kode="TRANSFER",
                bank_account_kode="BCA-01",
                nominal_total=Decimal("100000"),
                keterangan="Direct post DP periode terkunci",
                is_draft=False,
            ),
            idempotency_key=None,
            user=user,
        )
    assert exc_dp_post.value.status_code == 400

    # S-09: Petty cash PENDING draft create + update + pertanggungjawaban draft succeed on locked period
    pc_draft = petty_cash_api.create_petty_cash(
        PettyCashBody(
            tanggal="2026-10-15",
            tipe="KELUAR",
            pemegang_employee_kode="EMP-001",
            nominal=Decimal("50000"),
            keterangan="Draft KK",
            is_direct_disburse=False,
        ),
        idempotency_key=None,
        user=user,
    )
    assert pc_draft["status"] == "PENDING"

    pc_upd = petty_cash_api.update_petty_cash(
        pc_draft["index_id"],
        PettyCashBody(
            tanggal="2026-10-16",
            tipe="KELUAR",
            pemegang_employee_kode="EMP-001",
            nominal=Decimal("60000"),
            keterangan="Draft KK update",
            is_direct_disburse=False,
        ),
        idempotency_key=None,
        user=user,
    )
    assert pc_upd["ok"] is True

    # Direct disburse on locked period MUST still be blocked
    with pytest.raises(HTTPException) as exc_pc_dir:
        petty_cash_api.create_petty_cash(
            PettyCashBody(
                tanggal="2026-10-15",
                tipe="KELUAR",
                pemegang_employee_kode="EMP-001",
                nominal=Decimal("50000"),
                keterangan="Direct KK",
                is_direct_disburse=True,
                sumber_coa_kode="112001",
            ),
            idempotency_key=None,
            user=user,
        )
    assert exc_pc_dir.value.status_code == 400

    # Seed an OUTSTANDING petty_cash from open period 2026-11 to test draft pertanggungjawaban dated 2026-10
    with db() as c:
        c.execute(
            "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, status, branch_id, is_void, is_active) "
            "VALUES ('KK-OPEN-1', '2026-10-01', 'KELUAR', 'EMP-001', 'BK', 10000000, 'OUTSTANDING', 10001, 0, 1)"
        )
    ptj_draft = petty_cash_api.pertanggungjawaban(
        PettyCashPertjwbBody(
            petty_cash_index_id="KK-OPEN-1",
            tanggal="2026-10-20",
            keterangan="Draft PTJ",
            is_draft=True,
            lines=[
                PettyCashLineModel(
                    tanggal_nota="2026-10-19",
                    keterangan="Nota ATK",
                    nominal=Decimal("10000"),
                    coa_kode="520001",
                )
            ],
        ),
        idempotency_key=None,
        user=user,
    )
    assert ptj_draft["is_draft"] is True

    # S-18: Kasbon draft + put_kasbon succeed in locked period; direct disburse fails 400
    kb_draft = payroll_api_router.post_kasbon(
        KasbonBody(
            tanggal="2026-10-15",
            tipe="Karyawan",
            employee_kode="EMP-001",
            nominal=Decimal("50000"),
            keterangan="Draft Kasbon",
            payment_method_kode="CASH",
            is_direct_disburse=False,
        ),
        idempotency_key=None,
        user=user,
    )
    assert kb_draft["status"] == "DRAFT"

    with db() as c:
        kb_edit = KasbonService.put_kasbon(
            c,
            kb_draft["kode"],
            KasbonBody(
                tanggal="2026-10-16",
                tipe="Karyawan",
                employee_kode="EMP-001",
                nominal=Decimal("75000"),
                keterangan="Draft Kasbon Edited",
                payment_method_kode="CASH",
                is_direct_disburse=False,
            ),
            actor="owner1",
        )
        assert kb_edit["status"] == "DRAFT"

    with pytest.raises(HTTPException) as exc_kb_dir:
        payroll_api_router.post_kasbon(
            KasbonBody(
                tanggal="2026-10-15",
                tipe="Karyawan",
                employee_kode="EMP-001",
                nominal=Decimal("50000"),
                keterangan="Direct Kasbon",
                is_direct_disburse=True,
                payment_method_kode="CASH",
            ),
            idempotency_key=None,
            user=user,
        )
    assert exc_kb_dir.value.status_code == 400

    # S-18: Tax settlement & commercial tax settlement draft bypass period lock on creation
    with db() as c:
        c.execute(
            "INSERT INTO gaji_header (kode, tanggal, periode, status, branch_id, created_by) "
            "VALUES ('GJ-2610-001', '2026-10-25', '2026-10', 'Posted', 10001, 'owner1')"
        )
        c.execute(
            "INSERT INTO gaji_lines (header_kode, id, employee_kode, gaji_pokok, pot_pph21, branch_id) "
            "VALUES ('GJ-2610-001', 1, 'EMP-001', 500000000, 10000000, 10001)"
        )
        from types import SimpleNamespace
        ts_draft = create_settlement(
            c,
            SimpleNamespace(
                tanggal="2026-10-28",
                periode="2026-10",
                keterangan="Draft Setor PPh21",
                is_direct_post=False,
                bank_account_kode=None,
                sumber_dana_kode=None,
                ntpn_billing=None,
                lines=[],
            ),
            username="owner1",
            branch_id=10001,
        )
        assert ts_draft["status"] == "Draft"

        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, branch_id) "
            "VALUES ('JRN-1', '2026-10-10', 'SAL', 'Jual', 0, 10001)"
        )
        c.execute(
            "INSERT INTO tax_ledger_entries (no_dokumen, modul_sumber, partner_kode, dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, link_01, branch_id) "
            "VALUES ('SI-2610-001', 'sales', 'CST-001', 10000000, 1100, 1100000, 'PPN', 'JRN-1', 10001)"
        )
        cts_draft = create_commercial_settlement(
            c,
            SimpleNamespace(
                tanggal="2026-10-29",
                periode="2026-10",
                category="PPN",
                keterangan="Draft Setor PPN",
                is_direct_post=False,
                bank_account_kode=None,
                sumber_dana_kode=None,
                ntpn_billing=None,
                selected_keys=[],
            ),
            username="owner1",
            branch_id=10001,
        )
        assert cts_draft["status"] == "Draft"


# ── 2. ISOLASI CABANG, CONCURRENCY & UNIVERSAL COA (S-13, S-17..S-35) ─────────

def test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports(isolated_db):
    branch_user = {"id": 100, "username": "staff1", "role": "staff"}
    hq_user = {"id": 99, "username": "owner1", "role": "owner"}

    # S-13: Mandor created at HQ (10001) is accepted by _validate_penerima_mandor on branch (10002)
    with db() as c:
        c.execute(
            "INSERT INTO workers (kode, nama, status, is_active, branch_id) VALUES ('WRK-HQ', 'Mandor HQ', 'Aktif', 1, 10001)"
        )
        c.execute(
            "INSERT INTO labor_groups (id, kode, nama, mandor_worker_kode, is_active, branch_id) VALUES (1, 'GRP-1', 'Grup Cabang', 'WRK-HQ', 1, 10002)"
        )
        c.execute(
            "INSERT INTO upah_header (kode, tanggal, group_id, cost_center, tipe_upah, status, branch_id) "
            "VALUES ('UPH-CBG', '2026-11-01', 1, 'PRJ-001', 'LANGSUNG', 'POSTED', 10002)"
        )
        from types import SimpleNamespace
        resolved = PayrollPaymentService._validate_penerima_mandor(
            c,
            "WRK-HQ",
            [SimpleNamespace(upah_header_kode="UPH-CBG", gaji_header_kode=None, gaji_mingguan_header_kode=None)],
            branch_id=10002,
        )
        assert resolved == "WRK-HQ"

    # S-21: BankAccountWithCoa works from HQ even when parent COA has branch_id != current_branch (Universal COA)
    with db() as c:
        c.execute("UPDATE coa SET branch_id = 10002 WHERE kode = '111000'")
        parent_id_111000 = c.execute("SELECT id FROM coa WHERE kode = '111000'").fetchone()["id"]
    res_bank_coa = bank_account_api.create_account_with_coa(
        BankAccountWithCoaBody(
            kode="W4BNK-002",
            bank_nama="Mandiri",
            no_rekening="987-654-321",
            nama_rekening="PT Cabang",
            coa_parent_id=parent_id_111000,
            coa_nama="Bank Mandiri",
        ),
        user=hq_user,
    )
    assert res_bank_coa["ok"] is True

    # S-20: precheck_vendor/precheck_customer uppercase + POST /payment-terms HQ guard + Excel Decimal precision
    with db() as c:
        c.execute("INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES ('VDR-LOW', 'Vendor Case', 1, 10001)")
        c.execute(
            "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, total, status, branch_id) "
            "VALUES ('PI-LOW', '2026-11-01', 'VDR-LOW', 10000, 'POSTED', 10001)"
        )
    pre_v = partner_api.precheck_vendor("vdr-low")
    assert pre_v["can_delete"] is False and pre_v["impact"]["purchase"] == 1
    pre_c = partner_api.precheck_customer("cst-001")
    assert pre_c["can_delete"] is True

    # Switch active node to branch 10002 to verify HQ guards on payment-terms and import_cc (S-17, S-20)
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10002')")

    with pytest.raises(HTTPException) as exc_pt:
        partner_api.create_payment_term(PaymentTermBody(kode="NET15", hari_jatuh_tempo=15), user=branch_user)
    assert exc_pt.value.status_code == 403

    # S-17: import_cc blocked at branch node 403
    import asyncio
    from fastapi import UploadFile
    wb_cc = openpyxl.Workbook()
    ws_cc = wb_cc.active
    ws_cc.append(["kode*", "nama*", "status", "tipe", "nilai_kontrak"])
    ws_cc.append(["PRJ-NEW", "Proyek Baru", "Aktif", "JASA", 1000000])
    buf_cc = io.BytesIO()
    wb_cc.save(buf_cc)
    buf_cc.seek(0)
    with pytest.raises(HTTPException) as exc_cc_imp:
        asyncio.run(project_api.import_cc(UploadFile(filename="cc.xlsx", file=buf_cc), user=branch_user))
    assert exc_cc_imp.value.status_code == 403

    # Switch back to HQ and verify exact Decimal import_vendor + invalid limit error reporting
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')")
    wb_v = openpyxl.Workbook()
    ws_v = wb_v.active
    ws_v.append(["kode*", "nama*", "kontak", "jab", "term", "limit"])
    ws_v.append(["VDR-DEC", "Vendor Decimal", "", "", "", "123456.78"])
    ws_v.append(["VDR-BAD", "Vendor Bad", "", "", "", "INVALID_NUM"])
    buf_v = io.BytesIO()
    wb_v.save(buf_v)
    buf_v.seek(0)
    imp_v_res = asyncio.run(partner_api.import_vendor(UploadFile(filename="v.xlsx", file=buf_v), user=hq_user))
    assert imp_v_res["imported"] == 1
    assert imp_v_res["skipped"] == 1
    with db() as c:
        v_row = c.execute("SELECT nominal_limit_kredit FROM vendors WHERE kode='VDR-DEC'").fetchone()
        assert v_row["nominal_limit_kredit"] == 12345678


def test_s23_s25_s29_s35_branch_isolation_and_coa_403_not_500(isolated_db):
    branch_staff = {"id": 100, "username": "staff1", "role": "staff"}

    with db() as c:
        c.execute(
            "INSERT INTO annual_closings (kode, fiscal_year, branch_id, status) VALUES ('AC-2025-1', 2025, 10001, 'CLOSED')"
        )
        c.execute(
            "INSERT INTO sales_invoices (kode, tanggal, customer_kode, total, status, branch_id, anchor_1, is_active) "
            "VALUES ('SI-ANM-1', '2026-11-01', 'CST-001', 500000, 'POSTED', 10001, 'KWITANSI_TERMIN', 1)"
        )
        c.execute(
            "INSERT INTO saldo_awal (branch_id, coa_kode, periode, debit, kredit) VALUES (10001, '111001', '2026', 100000, 0)"
        )
        c.execute(
            "INSERT INTO saldo_awal (branch_id, coa_kode, periode, debit, kredit) VALUES (10002, '111001', '2026', 999900, 0)"
        )
        # Switch active node to branch 10002
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10002')")

    # S-23: Branch staff cannot read HQ branch_id=10001 annual closing
    with pytest.raises(HTTPException) as exc_ac:
        annual_closing_routes.list_annual_closings(branch_id=10001, user=branch_staff)
    assert exc_ac.value.status_code == 403

    # S-25: Branch staff cannot read/init period of branch 10001; get_all_periods returns only active branch 10002
    periods_res = period_routes.get_all_periods(branch_id=None, user=branch_staff)
    assert all(p["branch_id"] == 10002 for p in periods_res["data"])
    with pytest.raises(HTTPException) as exc_per:
        period_routes.get_all_periods(branch_id=10001, user=branch_staff)
    assert exc_per.value.status_code == 403

    # S-29: anomali_si_row in branch 10002 does NOT leak branch 10001 anomaly, and rep_kaskecil_pdf defaults inline
    tax_summary = reports_api.rep_tax_summary(start_date="2026-11-01", end_date="2026-11-30")
    assert tax_summary["anomali_termin_faktur"]["count"] == 0

    pdf_resp = reports_api.rep_kaskecil_pdf(start_date="2026-11-01", end_date="2026-11-22")
    assert pdf_resp.headers["Content-Disposition"].startswith("inline;")

    # S-35: export_saldo_awal isolates by active branch (10002)
    import asyncio
    xl_resp = admin_routes.export_saldo_awal(periode="2026")

    async def _read_stream(resp):
        chunks = []
        async for chunk in resp.body_iterator:
            chunks.append(chunk)
        return b"".join(chunks)

    xl_bytes = asyncio.run(_read_stream(xl_resp))
    wb_sa = openpyxl.load_workbook(io.BytesIO(xl_bytes))
    ws_sa = wb_sa.active
    assert ws_sa.max_row == 2
    assert ws_sa.cell(row=2, column=4).value == 9999.0

    # S-24: create_coa_category from branch raises HTTP 403 (not masked as 500)
    with pytest.raises(HTTPException) as exc_cat:
        coa_api.create_coa_category(
            COACategoryBody(kode="X1", nama="X", normal_balance="D", report_type="BS", urutan=99),
            user=branch_staff,
        )
    assert exc_cat.value.status_code == 403


# ── 3. CONCURRENCY, PRESISI, KALENDER FEB, CLOCK & HYGIENE ───────────────────

def test_s05_s10_s11_s15_s30_s32_s36_r02_r08_wave4(isolated_db, monkeypatch, caplog):
    user = {"id": 99, "username": "owner1", "role": "owner"}

    # S-05: _get_db_max_seq scans beyond 50 rows
    with db() as c:
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, branch_id) "
            "VALUES ('W4JRN-2611-099', '2026-11-01', 'FIN', 'High first', 0, 10001)"
        )
        for seq in range(1, 56):
            c.execute(
                "INSERT INTO journal_header (kode, tanggal, modul, keterangan, is_void, branch_id) "
                "VALUES (?, '2026-11-01', 'FIN', 'Lower later', 0, 10001)",
                (f"W4JRN-2611-{seq:03d}",),
            )
        assert numbering_mod._get_db_max_seq(c, "journal_header", "kode", "W4JRN", "2611", "monthly") == 99

    # S-10 & S-11: payroll_orchestrator hash matches calculate_pph21 bpjs_ee_setahun_sen & int current_dpp_sen
    with db() as c:
        res_harian = calculate_pph21(
            c,
            jenis_pegawai="Harian",
            source_type="UPAH",
            bruto_pph_sen=900000000,
            status_ptkp="TK/0",
            npwp_ada=1,
            tanggal="2026-11-10",
            jumlah_hari_pajak=Decimal("2"),
        )
        assert isinstance(res_harian["current_dpp_sen"], int)

        captured_args = {}
        orig_calc = payroll_orchestrator.calculate_pph21

        def _spy_calc(*args, **kwargs):
            captured_args.update(kwargs)
            return orig_calc(*args, **kwargs)

        monkeypatch.setattr(payroll_orchestrator, "calculate_pph21", _spy_calc)
        orch_res = payroll_orchestrator.calculate_all(
            c,
            person_kode="EMP-001",
            jenis_pegawai="Tetap",
            source_type="GAJI",
            tanggal="2026-11-10",
            ikut_bpjs_kes=1,
            ikut_bpjs_tk=1,
            kelas_risiko_jkk="1",
            status_ptkp="TK/0",
            npwp_ada=1,
            bruto_bpjs_sen=500000000,
            bruto_pph_sen=500000000,
            bpjs_ee_setahun_sen=10000000,
        )
        expected_bpjs_ee_setahun = (
            10000000
            + orch_res["bpjs"]["pot_bpjs_tk_jht_sen"]
            + orch_res["bpjs"]["pot_bpjs_tk_jp_sen"]
        )
        assert captured_args["bpjs_ee_setahun_sen"] == expected_bpjs_ee_setahun

    # S-32: February 28 days must skip Week 5 (no inverted 29 - 28 Feb)
    with db() as c:
        feb_sum = OwnerPayrollSummaryService.get_summary(c, year=2026, month=2)
        assert len(feb_sum["weekly_matrix"]) == 4
        assert all("29 - 28" not in w["label"] for w in feb_sum["weekly_matrix"])

    # S-30: _round_rupiah_int uses ROUND_HALF_UP instead of float/int truncation
    assert payroll_tax_report_api._round_rupiah_int(Decimal("1250.50")) == 1251

    # S-36 & R-06: StocktakeLineBody accepts Decimal qty_fisik & inventory category uses username actor
    st_line = StocktakeLineBody(inv_item_kode="ITM-001", qty_fisik=Decimal("12.500000"))
    assert st_line.qty_fisik == Decimal("12.500000")

    cat_res = inventory_api.post_category(
        CategoryBody(
            kode="CAT-W4",
            nama="Kategori Wave 4",
            coa_persediaan_kode="114001",
            coa_hpp_kode="510001",
        ),
        u=user,
    )
    assert cat_res["ok"] is True
    with db() as c:
        cat_row = c.execute("SELECT created_by FROM inv_categories WHERE kode='CAT-W4'").fetchone()
        assert cat_row["created_by"] == "owner1"

    # R-08: project_labor_report_service.to_rupiah returns Decimal
    assert isinstance(report_to_rupiah(12345), Decimal)
    assert report_to_rupiah(12345) == Decimal("123.45")

    # R-02: dashboard kas_coas uses batched GROUP BY instead of 2*N queries (O(1) query count)
    with count_db_executes(monkeypatch) as stats_before:
        dash_before = dashboard_api.get_dashboard(year="2026")
    with db() as c:
        for idx in range(5):
            k_coa = f"11101{idx}"
            c.execute(
                "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) VALUES (?, ?, 1, 1, 1, 10001)",
                (k_coa, f"Bank {idx}"),
            )
            c.execute(
                "INSERT INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
                "VALUES (?, 'BCA', ?, 'PT', ?, 1, 10001)",
                (f"BNK-D{idx}", f"99900{idx}", k_coa),
            )
    with count_db_executes(monkeypatch) as stats:
        dash = dashboard_api.get_dashboard(year="2026")
        assert len(dash["liquid_groups"][0]["items"]) >= len(dash_before["liquid_groups"][0]["items"]) + 5
        assert stats["count"] == stats_before["count"]

    # S-16 & S-04 & S-06 & S-26: malformed JSON logs warning instead of silent pass
    caplog.set_level(logging.WARNING)
    with db() as c:
        c.execute(
            "INSERT INTO inv_items (kode, nama, category_kode, satuan, jenis, is_active, branch_id) "
            "VALUES ('ITM-LOG', 'Item Log', 'CAT-W4', 'PCS', 'FISIK', 1, 10001)"
        )
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, status, location_kode, link_01, branch_id) "
            "VALUES ('MV-LOG', '2026-11-01', 'TRANSFER', 'POSTED', 'GUD-1', '{bad-json', 10001)"
        )
        c.execute(
            "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, branch_id) "
            "VALUES ('MV-LOG', 1, 'ITM-LOG', 1, 1000, 1000, 10001)"
        )
        inventory_stock_card(c, "ITM-LOG", 10001)
    assert any("Gagal parsing metadata link_01" in rec.message for rec in caplog.records)

    # R-07 & R-09: post_gaji signature drops Request & deprecated delegate endpoints raise 410 cleanly
    import asyncio
    import inspect
    assert "req" not in inspect.signature(payroll_api_router.post_gaji).parameters
    assert "req" not in inspect.signature(payroll_api_router.put_gaji).parameters
    with pytest.raises(HTTPException) as exc_ed:
        bank_api_router.export_delegate(account_id=1, user=user)
    assert exc_ed.value.status_code == 410
    with pytest.raises(HTTPException) as exc_id:
        asyncio.run(bank_api_router.import_delegate(file=None, user=user))
    assert exc_id.value.status_code == 410
