import json
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.auth as auth_mod
import core.auth_login as auth_login_mod
import core.db_adapter as db_adapter
import rab.routes as rab_routes
import routes.annual_closing_routes as annual_closing_routes
import routes.coa_api as coa_api
import routes.contractor_billing_api as contractor_billing_api
import routes.customer_dp_api as customer_dp_api
import routes.executive_project_cash_api as executive_project_cash_api
import routes.field_api as field_api
import routes.fixed_asset_api as fixed_asset_api
import routes.inventory_api as inventory_api
import routes.inventory_return_api as inventory_return_api
import routes.misc_api as misc_api
import routes.partner_api as partner_api
import routes.period_routes as period_routes
import routes.petty_cash_api as petty_cash_api
import routes.project_cash_absorption_api as project_cash_absorption_api
import routes.purchase_api as purchase_api
import routes.report_pdf_api as report_pdf_api
import routes.reports_api as reports_api
import routes.sales_api as sales_api
import routes.tax_api as tax_api
from core.commercial_tax_settlement_service import (
    get_commercial_settlement_preview,
    list_commercial_settlements,
)
from core.db_adapter import db, invalidate_schema_cache
from core.inventory_valuation import inventory_stock_card
from core.tax_settlement_service import list_settlements
from core.utils import iter_chunks, normalize_limit_offset
from gl_engine.reports import commercial_tax_summary
from payroll.routes.payroll_api_router import GajiBody, GajiLine, UpahBody, UpahLine
from payroll.routes.payroll_payment_router import get_payables, get_payments
from payroll.services import gaji_service, upah_service
from payroll.services.owner_payroll_summary_service import OwnerPayrollSummaryService
from payroll.services.project_labor_matrix_service import ProjectLaborMatrixService


@contextmanager
def count_db_executes(monkeypatch):
    """Hitung jumlah eksekusi SQL yang lewat _SQLiteAdapter.execute secara eksak."""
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
    db_file = tmp_path / "wave3_test.db"
    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    invalidate_schema_cache()
    misc_api.invalidate_version_audit_cache()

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
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('pkp_status', '1')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('pkp_effective_date', '2026-01-01')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('payroll_payment_cutover_tanggal', '2026-01-01')")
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
            "VALUES (4, 'REV', 'Pendapatan', 'PL', 'K')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (5, 'EXP', 'Beban', 'PL', 'D')"
        )

        for kode, nama, cat_id, a1, a2 in (
            ("1110", "Bank BCA", 1, "ROLE_BANK", None),
            ("1120", "Kas Kecil", 1, "ROLE_CASH", None),
            ("1130", "Piutang Usaha", 1, "ROLE_AR", None),
            ("1140", "Persediaan", 1, "ROLE_INVENTORY", None),
            ("1150", "Kasbon Tukang", 1, None, None),
            ("1151", "Kasbon Karyawan", 1, None, None),
            ("1160", "PPN Masukan", 1, None, None),
            ("1170", "PPh 23 Dibayar Dimuka", 1, None, None),
            ("2110", "Hutang Usaha", 2, "ROLE_AP", None),
            ("2120", "PPN Keluaran", 2, None, None),
            ("2130", "Utang PPh", 2, None, None),
            ("2140", "Utang PB1", 2, None, None),
            ("4100", "Pendapatan Proyek", 4, "ROLE_REVENUE_MAIN", None),
            ("5100", "HPP Persediaan", 5, "ROLE_COGS", "PILAR_BAHAN"),
            ("5200", "Beban Gaji", 5, "ROLE_EXPENSE_OPERATIONAL", "PILAR_OPS"),
            ("5300", "Upah Langsung", 5, "ROLE_COGS", "PILAR_UPAH"),
        ):
            c.execute(
                "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1, anchor_2) "
                "VALUES (?, ?, ?, 1, 1, 10001, ?, ?)",
                (kode, nama, cat_id, a1, a2),
            )

        c.execute(
            "INSERT OR IGNORE INTO payment_methods (kode, label, akun_debet_default, is_active) "
            "VALUES ('CASH', 'Tunai', '1120', 1)"
        )

        for key, val in (
            ("akun_kas", "1120"),
            ("akun_kas_kecil", "1120"),
            ("akun_kasbon_tk", "1150"),
            ("akun_kasbon_employee", "1151"),
            ("inv_coa_persediaan", "1140"),
            ("inv_coa_hpp", "5100"),
            ("akun_tk_langsung", "5300"),
            ("akun_tk_borongan", "5300"),
            ("ppn_masukan_coa", "1160"),
            ("ppn_keluaran_coa", "2120"),
            ("pph_dibayar_dimuka_coa", "1170"),
            ("akun_piutang_usaha", "1130"),
            ("akun_hutang_usaha", "2110"),
        ):
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, val))

        c.execute(
            "INSERT OR IGNORE INTO cost_centers (kode, nama, nilai_kontrak, is_active, branch_id) "
            "VALUES ('PRJ-001', 'Proyek Kopi', 100000000, 1, 10001)"
        )

    yield str(db_file)
    invalidate_schema_cache()
    misc_api.invalidate_version_audit_cache()


# ── HELPER TESTS ─────────────────────────────────────────────────────────────

def test_helpers_chunk_and_normalize():
    chunks = list(iter_chunks(list(range(1050)), 500))
    assert [len(ch) for ch in chunks] == [500, 500, 50]
    assert list(iter_chunks([], 500)) == []

    from fastapi import Query
    q_lim = Query(500, ge=1, le=2000)
    q_off = Query(0, ge=0)
    assert normalize_limit_offset(q_lim, q_off) == (500, 0)
    assert normalize_limit_offset(9999, -5, default_limit=500, max_limit=2000) == (2000, 0)
    assert normalize_limit_offset(0, 10, default_limit=200, max_limit=1000) == (1, 10)


# ── UNCHUNKED IN (>1000 ITEMS EXCEEDING SQLITE 999 VAR LIMIT) ────────────────

def test_unchunked_in_above_1000_items(isolated_db):
    with db() as c:
        c.execute("INSERT INTO customers (kode, nama, is_active, branch_id) VALUES ('CST-1', 'Klien Satu', 1, 10001)")
        c.execute("INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES ('VND-1', 'Vendor Satu', 1, 10001)")
        c.execute(
            "INSERT INTO labor_groups (id, kode, nama, is_active) VALUES (1, 'GRP-1', 'Grup Besi', 1)"
        )
        c.execute("INSERT INTO workers (kode, nama, is_active, branch_id) VALUES ('WRK-1', 'Tukang 1', 1, 10001)")
        c.execute(
            "INSERT INTO labor_members (id, group_id, nama, jabatan, worker_kode, is_active) "
            "VALUES (1, 1, 'Tukang 1', 'Anggota', 'WRK-1', 1)"
        )

        # 1,100 payment_in_header rows (S-03)
        pay_kodes = [f"PIN-{i:04d}" for i in range(1100)]
        for pk in pay_kodes:
            c.execute(
                "INSERT INTO payment_in_header (kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, branch_id) "
                "VALUES (?, '2026-11-01', 'CST-1', 'CASH', 10000, 'POSTED', 10001)",
                (pk,),
            )
            c.execute(
                "INSERT INTO payment_in_lines (header_kode, id, nominal_alokasi, branch_id) VALUES (?, 1, 10000, 10001)",
                (pk,),
            )

        # 1,100 kwitansi rows (T-35)
        for i in range(1100):
            c.execute(
                "INSERT INTO kwitansi (kode, tanggal, customer_kode, cost_center, tipe, bruto_prestasi_sen, "
                "dp_potongan_sen, retensi_potongan_sen, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, is_active, branch_id) "
                "VALUES (?, '2026-11-01', 'CST-1', 'PRJ-001', 'TERMIN', 10000, 0, 0, 10000, 0, 10000, 10000, 'POSTED', 1, 10001)",
                (f"KWT-{i:04d}",),
            )

        # 1,050 purchase_invoices rows (T-43)
        pi_kodes = []
        for i in range(1050):
            pk = f"PI-{i:04d}"
            pi_kodes.append(pk)
            c.execute(
                "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, total, status, branch_id) "
                "VALUES (?, '2026-11-01', 'VND-1', 10000, 'POSTED', 10001)",
                (pk,),
            )

        # 1,050 upah_header rows (S-31)
        for i in range(1050):
            uk = f"UPH-{i:04d}"
            c.execute(
                "INSERT INTO upah_header (kode, tanggal, cost_center, group_id, tipe_upah, status, branch_id) "
                "VALUES (?, '2026-11-01', 'PRJ-001', 1, 'LANGSUNG', 'POSTED', 10001)",
                (uk,),
            )
            c.execute(
                "INSERT INTO upah_lines (header_kode, id, member_id, worker_kode, hari_kerja, upah_pokok, branch_id) "
                "VALUES (?, 1, 1, 'WRK-1', 1, 150000, 10001)",
                (uk,),
            )

        # Test T-43 _purchase_slip_klip_context with >1000 kodes and empty guard
        res_klip = report_pdf_api._purchase_slip_klip_context(c, kodes=",".join(pi_kodes))
        assert res_klip["active_count"] == 1050
        with pytest.raises(HTTPException) as exc_empty:
            report_pdf_api._purchase_slip_klip_context(c)
        assert exc_empty.value.status_code == 400

        # Test S-31 ProjectLaborMatrixService with >1000 upah headers
        mat = ProjectLaborMatrixService.get_matrix(c, year=2026, as_of_month=11)
        assert mat["executive_kpis"]["total_gross_incurred"] == pytest.approx(1050 * 1500.0)

    # Test S-03 & T-35 outside transaction without hitting 999 SQL var limit
    pins = sales_api.get_payments_in(limit=1200, offset=0)
    assert len(pins) == 1100

    kwts = contractor_billing_api.list_contractor_billings(limit=1200, offset=0)
    assert len(kwts) == 1100

    # Test T-43 >366 days guard on PDF registers
    with pytest.raises(HTTPException) as exc_rng:
        report_pdf_api.get_sales_invoice_register_pdf("2025-01-01", "2026-12-31")
    assert exc_rng.value.status_code == 400


# ── LOCK CONTENTION (T-32, S-33, S-34) ───────────────────────────────────────

def test_lock_contention_t32_s33_s34(isolated_db, monkeypatch):
    # S-34: Cache warm hit skips audit query on second get_version(), invalidated cleanly
    audit_calls = {"n": 0}
    orig_audit = misc_api.audit_integrity

    def _spy_audit():
        audit_calls["n"] += 1
        return orig_audit()

    monkeypatch.setattr(misc_api, "audit_integrity", _spy_audit)
    misc_api.get_version()
    misc_api.get_version()
    assert audit_calls["n"] == 1
    misc_api.invalidate_version_audit_cache()
    misc_api.get_version()
    assert audit_calls["n"] == 2

    # S-33: Session last_seen_at throttling (>=300s) & non-blocking GET
    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    recent_ts = (now_naive - timedelta(seconds=30)).strftime("%Y-%m-%d %H:%M:%S")
    stale_ts = (now_naive - timedelta(seconds=600)).strftime("%Y-%m-%d %H:%M:%S")

    with db() as c:
        c.execute(
            "INSERT INTO sessions (session_id, username, device_id, created_at, last_seen_at, revoked) "
            "VALUES ('sid-fresh', 'owner1', 'dev-1', ?, ?, 0)",
            (recent_ts, recent_ts),
        )
        c.execute(
            "INSERT INTO sessions (session_id, username, device_id, created_at, last_seen_at, revoked) "
            "VALUES ('sid-stale', 'owner1', 'dev-1', ?, ?, 0)",
            (stale_ts, stale_ts),
        )

    monkeypatch.setattr(
        auth_login_mod,
        "verify_token_full",
        lambda token, secret: ("owner1", "full", token.replace("gl-", "")),
    )

    class _DummyRequest:
        def __init__(self, method="GET", token=""):
            self.method = method
            self.headers = {"Authorization": f"Bearer {token}"}
            self.cookies = {}
            self.url = type("U", (), {"path": "/api/test", "netloc": "localhost"})()

    # Fresh session (<300s) should NOT issue UPDATE sessions
    with count_db_executes(monkeypatch) as st_fresh:
        u_fresh = auth_mod.get_current_user(_DummyRequest("GET", "gl-sid-fresh"))
        assert u_fresh["username"] == "owner1"
        assert not any("UPDATE sessions SET last_seen_at" in s for s in st_fresh["sqls"])

    # Stale session (>300s) MUST issue UPDATE sessions
    with count_db_executes(monkeypatch) as st_stale:
        u_stale = auth_mod.get_current_user(_DummyRequest("GET", "gl-sid-stale"))
        assert u_stale["username"] == "owner1"
        assert any("UPDATE sessions SET last_seen_at" in s for s in st_stale["sqls"])

    # T-32: request_annual_closing validates heavy preconditions BEFORE lock_transaction_key
    call_order = []

    def _spy_precond(c, fy, bid):
        call_order.append("heavy")

    def _spy_precond_light(c, fy, bid):
        call_order.append("light")

    orig_lock = db_adapter._SQLiteAdapter.lock_transaction_key

    def _spy_lock(self, key):
        call_order.append("lock_enter")
        return orig_lock(self, key)

    monkeypatch.setattr(annual_closing_routes, "_validate_closing_settings", lambda c: None)
    monkeypatch.setattr(annual_closing_routes, "_validate_annual_preconditions", _spy_precond)
    monkeypatch.setattr(annual_closing_routes, "_validate_annual_preconditions_light", _spy_precond_light)
    monkeypatch.setattr(db_adapter._SQLiteAdapter, "lock_transaction_key", _spy_lock)
    monkeypatch.setattr(annual_closing_routes, "generate_kode", lambda c, t, transaction_date=None: "AC-2026")

    req_out = annual_closing_routes.request_annual_closing(
        payload=annual_closing_routes.AnnualClosingRequest(fiscal_year=2026),
        user={"username": "owner1", "role": "owner"},
    )
    assert req_out["status"] == "success"
    assert call_order.index("heavy") < call_order.index("lock_enter") < call_order.index("light")


# ── UNBOUNDED LISTS & PAGINATION (T-04, T-11, T-15, S-02, S-08, S-12, S-18, S-20, S-23, S-25, S-38, R-01) ──

def test_unbounded_lists_pagination(isolated_db):
    user_ctx = {"id": 99, "username": "owner1", "role": "owner", "branch_id": 10001}

    with db() as c:
        for i in range(5):
            # Customers & Vendors (S-20)
            c.execute(
                "INSERT INTO customers (kode, nama, is_active, branch_id) VALUES (?, ?, 1, 10001)",
                (f"CST-{i:02d}", f"Client {i:02d}"),
            )
            c.execute(
                "INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES (?, ?, 1, 10001)",
                (f"VND-{i:02d}", f"Vendor {i:02d}"),
            )
            # Customer DP (T-04)
            c.execute(
                "INSERT INTO payment_in_header (kode, tanggal, customer_kode, payment_method_kode, anchor_1, nominal_total, status, branch_id) "
                "VALUES (?, '2026-11-01', 'CST-00', 'CASH', 'DP', 100000, 'POSTED', 10001)",
                (f"DP-{i:02d}",),
            )
            # Sales invoices (S-02)
            c.execute(
                "INSERT INTO sales_invoices (kode, tanggal, customer_kode, total, status, is_active, branch_id) "
                "VALUES (?, '2026-11-01', 'CST-00', 50000, 'POSTED', 1, 10001)",
                (f"SI-{i:02d}",),
            )
            # Tax settlements + Commercial settlements (S-18)
            c.execute(
                "INSERT INTO tax_settlement_header (kode, tanggal, periode, anchor_1, anchor_2, status, branch_id) "
                "VALUES (?, '2026-11-10', '2026-11', 'PAYROLL', 'PPH21', 'DRAFT', 10001)",
                (f"TSP-{i:02d}",),
            )
            c.execute(
                "INSERT INTO tax_settlement_header (kode, tanggal, periode, anchor_1, anchor_2, status, branch_id) "
                "VALUES (?, '2026-11-10', '2026-11', 'COMMERCIAL', 'PPN', 'DRAFT', 10001)",
                (f"TSC-{i:02d}",),
            )
            # Period locks & period exceptions (S-25)
            c.execute(
                "INSERT INTO period_lock (periode, status, branch_id) VALUES (?, 'OPEN', 10001)",
                (f"2026-{i+1:02d}",),
            )
            c.execute(
                "INSERT INTO period_close_exceptions "
                "(kode, periode, branch_id, exception_type, source_type, source_kode, reason, evidence_ref, status, requested_by) "
                "VALUES (?, ?, 10001, 'KASBON_OUTSTANDING', 'kasbon', ?, 'Audit', 'EV-1', 'PENDING', 'owner1')",
                (f"EXC-{i:02d}", f"2026-{i+1:02d}", f"KSB-{i:02d}"),
            )
            # Annual closings (S-23 list)
            c.execute(
                "INSERT INTO annual_closings (kode, fiscal_year, branch_id, status) VALUES (?, ?, 10001, 'PENDING_APPROVAL')",
                (f"AC-{2020+i}", 2020 + i),
            )
            # Cost centers & return movements (S-38)
            c.execute(
                "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES (?, ?, 'Aktif', 1, 10001)",
                (f"CC-{i:02d}", f"Proyek {i:02d}"),
            )
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, branch_id) "
                "VALUES (?, '2026-11-05', 'IN', ?, 'POSTED', 'CC-00', 10001)",
                (f"MVR-{i:02d}", f"RETURN-{i:02d}"),
            )
            # Inv locations & lots (R-01)
            c.execute(
                "INSERT INTO inv_locations (kode, nama, branch_id) VALUES (?, ?, 10001)",
                (f"LOC-{i:02d}", f"Lokasi {i:02d}"),
            )

        # Seed item + category + movements for T-15 & inv_lots R-01
        c.execute("INSERT INTO inv_categories (kode, nama, branch_id) VALUES ('MAT', 'Material', 10001)")
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-1', 'Semen', 'FISIK', 'MAT', 'SAK', 1, 10001)"
        )
        for i in range(5):
            c.execute(
                "INSERT INTO inv_lots (inv_item_kode, no_lot, qty_awal, qty_sisa, branch_id) "
                "VALUES ('ITM-1', ?, 10, 10, 10001)",
                (f"LOT-{i:02d}",),
            )
        # Opening + 4 movements in range for stock card pagination check
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, status, branch_id) "
            "VALUES ('MV-OPEN', '2026-10-15', 'IN', 'POSTED', 10001)"
        )
        c.execute(
            "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, branch_id) VALUES ('MV-OPEN', 1, 'ITM-1', 10, 10001)"
        )
        for i in range(4):
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, status, branch_id) "
                "VALUES (?, ?, 'IN', 'POSTED', 10001)",
                (f"MV-R{i}", f"2026-11-0{i+1}"),
            )
            c.execute(
                "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, branch_id) VALUES (?, 1, 'ITM-1', 5, 10001)",
                (f"MV-R{i}",),
            )

        # T-11 & S-12 payroll payables + payments
        c.execute("INSERT INTO employees (kode, nama, status, is_active, branch_id) VALUES ('EMP-1', 'Budi', 'Aktif', 1, 10001)")
        c.execute(
            "INSERT INTO sumber_dana (kode, nama, jenis, coa_kode, is_active, branch_id) "
            "VALUES ('SD-KAS', 'Kas Utama', 'CASH', '1120', 1, 10001)"
        )
        for i in range(5):
            c.execute(
                "INSERT INTO gaji_header (kode, periode, tanggal, status, branch_id) VALUES (?, '2026-11', '2026-11-01', 'Posted', 10001)",
                (f"GJ-{i:02d}",),
            )
            c.execute(
                "INSERT INTO gaji_lines (header_kode, id, employee_kode, gaji_pokok, branch_id) VALUES (?, 1, 'EMP-1', 100000, 10001)",
                (f"GJ-{i:02d}",),
            )
            c.execute(
                "INSERT INTO payment_out_header (kode, tanggal, sumber_dana_kode, payment_method_kode, nominal_total, status, branch_id) "
                "VALUES (?, '2026-11-02', 'SD-KAS', 'CASH', 100000, 'DRAFT', 10001)",
                (f"PAY-{i:02d}",),
            )
            c.execute(
                "INSERT INTO payroll_payment_lines (header_kode, id, gaji_header_kode, line_id, nominal, branch_id) "
                "VALUES (?, 1, ?, 1, 50000, 10001)",
                (f"PAY-{i:02d}", f"GJ-{i:02d}"),
            )

        # T-15 direct service check inside c
        p1 = inventory_stock_card(c, "ITM-1", 10001, from_date="2026-11-01", to_date="2026-11-30", limit=2, offset=0)
        p2 = inventory_stock_card(c, "ITM-1", 10001, from_date="2026-11-01", to_date="2026-11-30", limit=2, offset=2)
        assert p1["opening_balance"] == 10.0
        assert len(p1["movements"]) == 2
        assert p1["has_more"] is True
        assert p2["opening_balance"] == 10.0
        assert p2["movements"][0]["running_balance"] == 25.0
        assert p2["closing_balance"] == 30.0
        assert p2["has_more"] is False

        assert len(list_settlements(c, limit=2, offset=1)) == 2
        assert len(list_commercial_settlements(c, limit=2, offset=1)) == 2

    # Route-level pagination assertions (including FastAPI Query defaults unwrapped properly)
    assert len(partner_api.get_customers(limit=2, offset=1)) == 2
    assert len(partner_api.get_vendors(limit=2, offset=1)) == 2
    assert len(customer_dp_api.list_down_payments(limit=2, offset=1)) == 2
    assert len(sales_api.get_invoices(limit=2, offset=1)) == 2
    assert len(tax_api.get_settlements_list_endpoint(periode="2026-11", limit=2, offset=0, user=user_ctx)) == 2
    assert len(tax_api.get_commercial_settlements_list_endpoint(periode="2026-11", limit=2, offset=0, user=user_ctx)) == 2
    assert len(period_routes.get_all_periods(limit=2, offset=1, user=user_ctx)) == 2
    assert len(period_routes.list_period_exceptions(limit=2, offset=1, user=user_ctx)) == 2
    assert len(annual_closing_routes.list_annual_closings(limit=2, offset=1, user=user_ctx)) == 2
    assert len(field_api.get_field_active_projects(limit=2, offset=1)) == 2
    assert len(inventory_return_api.list_project_material_returns(limit=2, offset=1, user=user_ctx)) == 2
    assert len(inventory_api.get_locations(limit=2, offset=1)) == 2
    assert len(inventory_api.list_lots(limit=2, offset=1)) == 2
    assert len(get_payables(limit=2, offset=1)) == 2
    assert len(get_payments(limit=2, offset=1)) == 2
    assert len(reports_api.rep_inv_stock_card(item_kode="ITM-1", from_date="2026-11-01", to_date="2026-11-30", limit=2, offset=0)["movements"]) == 2


# ── T-28 CROSS-MONTH VOID + SQL WINDOW ────────────────────────────────────────

def test_t28_commercial_tax_cross_month_void(isolated_db):
    with db() as c:
        c.execute("INSERT INTO customers (kode, nama, is_active, branch_id) VALUES ('CST-T28', 'Klien T28', 1, 10001)")
        # Oct invoice JRN-OCT -> voided in Nov JRN-NOV
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, source_type, is_void, is_active, branch_id) "
            "VALUES ('JRN-OCT', '2026-10-15', 'SALES', 'sales_invoice', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, source_type, reversal_of_kode, is_void, is_active, branch_id) "
            "VALUES ('JRN-NOV', '2026-11-02', 'SALES', 'sales_invoice_void', 'JRN-OCT', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, source_type, is_void, is_active, branch_id) "
            "VALUES ('JRN-NOV-KEEP', '2026-11-10', 'SALES', 'sales_invoice', 0, 1, 10001)"
        )
        c.execute(
            "INSERT INTO tax_ledger_entries (modul_sumber, no_dokumen, partner_kode, tax_jenis_kode, dpp_sen, tax_nominal_sen, link_01, branch_id) "
            "VALUES ('sales', 'SI-T28-1', 'CST-T28', 'PPN', 100000, 11000, 'JRN-OCT', 10001)"
        )
        orig_id = c.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        c.execute(
            "INSERT INTO tax_ledger_entries (modul_sumber, no_dokumen, partner_kode, tax_jenis_kode, dpp_sen, tax_nominal_sen, link_01, link_02, branch_id) "
            "VALUES ('sales_void', 'REV-SI-T28-1', 'CST-T28', 'PPN', -100000, -11000, 'JRN-NOV', ?, 10001)",
            (json.dumps({"original_tax_entry_id": orig_id}),),
        )
        c.execute(
            "INSERT INTO tax_ledger_entries (modul_sumber, no_dokumen, partner_kode, tax_jenis_kode, dpp_sen, tax_nominal_sen, link_01, branch_id) "
            "VALUES ('sales', 'SI-T28-2', 'CST-T28', 'PPN', 200000, 22000, 'JRN-NOV-KEEP', 10001)"
        )

        # Oct preview: SI-T28-1 canceled by Nov void => 0 PK
        oct_prev = get_commercial_settlement_preview(c, "2026-10", "PPN", 10001)
        assert oct_prev["metrics"]["ppn_keluaran_sen"] == 0

        # Nov preview: REV-SI-T28-1 pairs with Oct orig and does NOT subtract from SI-T28-2 (22000)
        nov_prev = get_commercial_settlement_preview(c, "2026-11", "PPN", 10001)
        assert nov_prev["metrics"]["ppn_keluaran_sen"] == 22000


# ── N+1 ELIMINATION ASSERTIONS (T-06, S-08, T-20, T-24, T-31, T-33, T-34, T-36, T-41, S-01, S-19, S-24, S-32) ──

def test_n_plus_1_eliminations_constant_queries(isolated_db, monkeypatch):
    user_ctx = {"id": 99, "username": "owner1", "role": "owner", "branch_id": 10001}

    with db() as c:
        # T-06 & S-08 Petty Cash: 4 employees + 4 pending settlement drafts
        for i in range(4):
            ek = f"EMP-PC{i}"
            c.execute("INSERT INTO employees (kode, nama, status, is_active, branch_id) VALUES (?, ?, 'Aktif', 1, 10001)", (ek, f"Emp {i}"))
            c.execute(
                "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, nominal, status, is_void, branch_id) "
                "VALUES (?, '2026-11-05', 'KELUAR', ?, 50000, 'OUTSTANDING', 0, 10001)",
                (f"PC-K{i}", ek),
            )
            c.execute(
                "INSERT INTO petty_cash_lines (petty_cash_index_id, id, tanggal_nota, nominal, keterangan, coa_kode) "
                "VALUES (?, 1, '2026-11-05', 10000, 'Nota', '5200')",
                (f"PC-K{i}",),
            )
            c.execute(
                "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, nominal, status, is_void, branch_id) "
                "VALUES (?, '2026-11-06', 'PERTANGGUNGJAWABAN', ?, 10000, 'PENDING', 0, 10001)",
                (f"PC-D{i}", ek),
            )
            c.execute(
                "INSERT INTO petty_cash_lines (petty_cash_index_id, id, tanggal_nota, coa_kode, cost_center, keterangan, nominal) "
                "VALUES (?, 1, '2026-11-06', '5200', 'PRJ-001', 'Nota Draft', 10000)",
                (f"PC-D{i}",),
            )

        # T-24 Fixed Assets: 5 assets + dep schedules
        c.execute(
            "INSERT INTO asset_categories (id, nama, metode, coa_kode, coa_akumulasi, coa_beban, branch_id) "
            "VALUES (1, 'Kendaraan', 'SL', '1140', '1140', '5200', 10001)"
        )
        for i in range(5):
            c.execute(
                "INSERT INTO fixed_assets (id, kode, nama, category_id, tanggal_beli, nilai_perolehan, akumulasi_awal, umur_ekonomis, branch_id) "
                "VALUES (?, ?, ?, 1, '2026-01-01', 1000000, 0, 4, 10001)",
                (i + 1, f"FA-{i}", f"Aset {i}"),
            )
            c.execute(
                "INSERT INTO depreciation_schedule (asset_id, periode, beban_penyusutan, status, branch_id) "
                "VALUES (?, '2026-11', 25000, 'POSTED', 10001)",
                (i + 1,),
            )

        # T-31 Field labor groups: 3 groups + 6 workers
        for i in range(6):
            c.execute(
                "INSERT INTO workers (kode, nama, upah_harian, is_active, branch_id) VALUES (?, ?, 100000, 1, 10001)",
                (f"WK-{i}", f"Pekerja {i}"),
            )
        for g in range(3):
            c.execute("INSERT INTO labor_groups (id, kode, nama, is_active) VALUES (?, ?, ?, 1)", (10 + g, f"GRP-{g}", f"Grup {g}"))
            for m in range(2):
                wk = f"WK-{g*2+m}"
                c.execute(
                    "INSERT INTO labor_members (group_id, nama, jabatan, worker_kode, is_active) VALUES (?, ?, 'Tukang', ?, 1)",
                    (10 + g, f"Pekerja {g*2+m}", wk),
                )

        # T-36 & T-20 Multi-project reports: 3 projects
        c.execute("INSERT INTO customers (kode, nama, is_active, branch_id) VALUES ('CST-REP', 'Klien Rep', 1, 10001)")
        for i in range(3):
            c.execute(
                "INSERT INTO cost_centers (kode, nama, customer_kode, nilai_kontrak, is_active, branch_id) "
                "VALUES (?, ?, 'CST-REP', 5000000, 1, 10001)",
                (f"PRJ-R{i}", f"Proyek R{i}"),
            )
            c.execute(
                "INSERT INTO sales_invoices (kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) "
                "VALUES (?, '2026-11-10', 'CST-REP', ?, 200000, 'POSTED', 1, 10001)",
                (f"SI-R{i}", f"PRJ-R{i}"),
            )

        # T-41 RAB hierarchy
        c.execute("INSERT OR IGNORE INTO rab_satuan (id, kode, nama, created_by) VALUES (99, 'M3T', 'Meter Kubik Test', 99)")
        c.execute("INSERT INTO rab_project (kode, nama_proyek, created_by, branch_id) VALUES ('RP-1', 'Gedung A', 99, 10001)")
        c.execute("INSERT INTO rab_version (kode, project_kode, nomor_versi, status, total_rab, created_by, branch_id) VALUES ('RV-1', 'RP-1', 1, 'DRAFT', 100000, 99, 10001)")
        for f in range(2):
            fk = f"RF-{f}"
            c.execute("INSERT INTO rab_fase (kode, version_kode, nama, urutan, created_by, branch_id) VALUES (?, 'RV-1', ?, ?, 99, 10001)", (fk, f"Fase {f}", f))
            for k in range(2):
                kk = f"RK-{f}-{k}"
                c.execute("INSERT INTO rab_kelompok (kode, fase_kode, nama, urutan, created_by, branch_id) VALUES (?, ?, ?, ?, 99, 10001)", (kk, fk, f"Kel {k}", k))
                for it in range(2):
                    ik = f"RI-{f}-{k}-{it}"
                    c.execute(
                        "INSERT INTO rab_item (kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, total_harga, urutan, created_by, branch_id) "
                        "VALUES (?, ?, ?, 99, 2.0, 5000, 10000, ?, 99, 10001)",
                        (ik, kk, f"Item {it}", it),
                    )
                    c.execute(
                        "INSERT INTO rab_komponen (kode, item_kode, tipe, uraian, satuan_id, koefisien, harga_satuan, total, created_by, branch_id) "
                        "VALUES (?, ?, 'BAHAN', 'Semen', 99, 1.0, 5000, 5000, 99, 10001)",
                        (f"RC-{f}-{k}-{it}", ik),
                    )

        # S-19 Tax rates
        c.execute("INSERT OR IGNORE INTO tax_jenis (kode, label, default_coa_kode, is_active) VALUES ('PPN', 'PPN', '2120', 1)")
        c.execute("INSERT OR IGNORE INTO tax_jenis (kode, label, default_coa_kode, is_active) VALUES ('PPH', 'PPh', '2130', 1)")
        for i in range(5):
            c.execute(
                "INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active) "
                "VALUES (?, ?, 'PPH', 200, '2130', '2026-01-01', 1)",
                (f"PPH-T{i}", f"PPh {i}"),
            )

        # S-01 Sales & Purchase invoices
        c.execute("INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES ('VND-S1', 'Vendor S1', 1, 10001)")
        for i in range(4):
            c.execute(
                "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, total, status, branch_id) "
                "VALUES (?, '2026-11-10', 'VND-S1', 100000, 'POSTED', 10001)",
                (f"PI-S1-{i}",),
            )

    # Assertions outside write tx
    with count_db_executes(monkeypatch) as st_pc:
        summary = petty_cash_api.get_petty_cash_summary()
        assert len(summary) == 4
        assert all(row_pc["sisa_saldo"] == 400.0 for row_pc in summary)
        assert st_pc["count"] <= 3

    with count_db_executes(monkeypatch) as st_drafts:
        drafts = petty_cash_api.get_settlement_drafts(limit=100, offset=0)
        assert len(drafts) == 4
        assert all(len(d["lines"]) == 1 for d in drafts)
        assert st_drafts["count"] <= 4

    with count_db_executes(monkeypatch) as st_fa:
        assets = fixed_asset_api.get_fixed_assets(limit=100, offset=0)
        assert len(assets) == 5
        assert all(a["akumulasi_total"] == 250.0 for a in assets)
        assert st_fa["count"] <= 4

    with count_db_executes(monkeypatch) as st_fld:
        groups = field_api.get_field_labor_groups(user=user_ctx, limit=50, offset=0)
        assert len(groups) >= 3
        assert st_fld["count"] <= 8

    with count_db_executes(monkeypatch) as st_rab:
        full_rab = rab_routes.get_full_rab_hierarchy("RV-1", user=user_ctx)
        rekap_rab = rab_routes.get_rekap_rab("RV-1", user=user_ctx)
        assert len(full_rab["data"]["fases"]) == 2
        assert len(rekap_rab["data"]["fases"]) == 2
        assert st_rab["count"] <= 14

    with count_db_executes(monkeypatch) as st_tax:
        rates = tax_api.get_tax_rates()
        assert len(rates) >= 5
        assert st_tax["count"] <= 12

    with count_db_executes(monkeypatch) as st_coa:
        coas = coa_api.get_coa_list(limit=5, offset=0)
        assert len(coas) == 5
        info = coa_api.get_coa_info("1110")
        assert info["coa"]["kode"] == "1110"
        assert st_coa["count"] <= 10

    with count_db_executes(monkeypatch) as st_s01:
        si_list = sales_api.get_invoices(periode="2026-11", limit=50, offset=0)
        pi_list = purchase_api.get_invoices(periode="2026-11")
        assert len(si_list) >= 3
        assert len(pi_list) >= 4
        assert st_s01["count"] <= 10

    # T-36 & T-20 reports
    with count_db_executes(monkeypatch) as st_rep:
        dp_pos = reports_api.rep_dp_position()
        abs_rep = project_cash_absorption_api.rep_project_cash_absorption(limit=50, offset=0)
        exec_rep = executive_project_cash_api.rep_executive_project_cash(mode="all")
        assert isinstance(dp_pos, dict)
        assert "projects" in dp_pos
        assert len(abs_rep["projects"]) >= 3
        assert "projects" in exec_rep
        assert st_rep["count"] <= 45

    # S-32 OwnerPayrollSummaryService (8 data queries vs 40) & T-33 commercial_tax_summary
    with db() as c:
        with count_db_executes(monkeypatch) as st_s32:
            owner_sum = OwnerPayrollSummaryService.get_summary(c, year=2026, month=11)
            assert len(owner_sum["weekly_matrix"]) == 5
            assert len(owner_sum["monthly_trend"]) == 6
            assert st_s32["count"] <= 12

        with count_db_executes(monkeypatch) as st_t33:
            cts = commercial_tax_summary(c, year="2026", month="11", branch_id=10001)
            assert "data" in cts
            assert st_t33["count"] <= 20


def test_t34_gaji_and_upah_batched_calculate_lines(isolated_db, monkeypatch):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('status_pemotong_pph21', '0')")
        c.execute("INSERT INTO labor_groups (id, kode, nama, is_active) VALUES (50, 'GRP-50', 'Grup Batch', 1)")
        for i in range(6):
            ek = f"EMP-B{i}"
            wk = f"WRK-B{i}"
            c.execute(
                "INSERT INTO employees (kode, nama, gaji_pokok, ikut_bpjs_kes, ikut_bpjs_tk, status, is_active, branch_id) "
                "VALUES (?, ?, 400000000, 0, 0, 'Aktif', 1, 10001)",
                (ek, f"Karyawan {i}"),
            )
            c.execute(
                "INSERT INTO personnel_tax_profiles (kat_emp, person_kode, skema_pemotongan, status_ptkp, berlaku_mulai, is_active) "
                "VALUES ('EMPLOYEE', ?, 'GROSS', 'TK/0', '2026-01-01', 1)",
                (ek,),
            )
            c.execute(
                "INSERT INTO workers (kode, nama, upah_harian, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
                "VALUES (?, ?, 10000000, 0, 0, 1, 10001)",
                (wk, f"Tukang B{i}"),
            )
            c.execute(
                "INSERT INTO labor_members (id, group_id, nama, jabatan, worker_kode, is_active) VALUES (?, 50, ?, 'Anggota', ?, 1)",
                (500 + i, f"Tukang B{i}", wk),
            )
            c.execute(
                "INSERT INTO personnel_tax_profiles (kat_emp, person_kode, skema_pemotongan, status_ptkp, berlaku_mulai, is_active) "
                "VALUES ('WORKER', ?, 'GROSS', 'TK/0', '2026-01-01', 1)",
                (wk,),
            )

        g_body = GajiBody(
            periode="2026-11",
            tanggal="2026-11-20",
            lines=[GajiLine(employee_kode=f"EMP-B{i}", hari_kerja=20.0) for i in range(6)],
        )
        with count_db_executes(monkeypatch) as st_gaji:
            g_res = gaji_service._calculate_lines(c, g_body)
            assert len(g_res) == 6
            assert all(item["output"]["take_home_pay"] == 4000000.0 for item in g_res)
            assert st_gaji["count"] <= 18

        u_body = UpahBody(
            tanggal="2026-11-20",
            group_id=50,
            cost_center="PRJ-001",
            tgl_mulai="2026-11-14",
            tgl_akhir="2026-11-20",
            lines=[
                UpahLine(
                    member_id=500 + i,
                    hari_kerja=6.0,
                    upah_harian_default=Decimal("100000"),
                    uang_makan_harian=Decimal("20000"),
                )
                for i in range(6)
            ],
        )
        with count_db_executes(monkeypatch) as st_upah:
            u_res = upah_service._calculate_lines(c, u_body)
            assert len(u_res) == 6
            assert all(item["output"]["take_home_pay"] == 720000.0 for item in u_res)
            assert st_upah["count"] <= 16
