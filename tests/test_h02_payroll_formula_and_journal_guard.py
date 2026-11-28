import shutil
import sqlite3
from decimal import Decimal
import pytest
from fastapi import HTTPException

import core.database as core_database
import routes.misc_api as misc_api
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database, _seed_data
from payroll.routes.payroll_api_router import (
    GajiBody,
    GajiLine,
    GajiMingguanBody,
    GajiMingguanLine,
    UpahBody,
    UpahLine,
)
from payroll.routes.payroll_payment_router import PayrollPaymentBody, PayrollPaymentLineBody
from payroll.services.gaji_mingguan_service import GajiMingguanService
from payroll.services.gaji_service import GajiService
from payroll.services.payroll_payment_service import (
    PayrollPaymentService,
    _sql_line_netto_formula,
    verify_posted_payroll_liability_parity,
)
from payroll.services.upah_service import UpahService


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'H02'")
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10000, 'PST', 'Kantor Pusat H02', 1)"
    )

    settings_rows = [
        ("current_branch_id", "10000"),
        ("head_branch_id", "10000"),
        ("status_pemotong_pph21", "1"),
        ("pph21_calculation_method", "TER"),
        ("payroll_payment_cutover_tanggal", "2026-01-01"),
        ("dasar_pengenaan_bpjs", '["gaji_pokok"]'),
        ("dasar_pengenaan_pph", '["gaji_pokok","tunj_jabatan","tunj_makan","tunj_transport","lembur","tunj_lain"]'),
        ("dasar_pengenaan_bpjs_upah", '["upah_pokok"]'),
        ("dasar_pengenaan_pph_upah", '["upah_pokok","lembur","uang_makan","uang_transport","uang_lain"]'),
        ("akun_kas", "1100001"),
        ("akun_kasbon_employee", "1130001"),
        ("akun_kasbon_tk", "1130002"),
        ("akun_hutang_gaji_employee", "2210001"),
        ("akun_hutang_upah_tk", "2210002"),
        ("akun_pph21", "2230001"),
        ("akun_gaji", "6110001"),
        ("akun_tk_langsung", "5120001"),
        ("akun_tk_borongan", "5120002"),
        ("akun_beban_pph21", "6120001"),
        ("akun_potongan_lain", "4210001"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (301, 'AST-H02', 'Aset H02', 'D', 'BS', 1, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (302, 'LIA-H02', 'Liabilitas H02', 'K', 'BS', 2, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (303, 'BEB-H02', 'Beban H02', 'D', 'PL', 3, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (304, 'REV-H02', 'Pendapatan Lain H02', 'K', 'PL', 4, 1, 10000)"
    )
    cat_ast = adapter.execute("SELECT id FROM coa_categories WHERE kode='AST-H02'").fetchone()["id"]
    cat_lia = adapter.execute("SELECT id FROM coa_categories WHERE kode='LIA-H02'").fetchone()["id"]
    cat_beb = adapter.execute("SELECT id FROM coa_categories WHERE kode='BEB-H02'").fetchone()["id"]
    cat_rev = adapter.execute("SELECT id FROM coa_categories WHERE kode='REV-H02'").fetchone()["id"]

    coa_defs = [
        (31001, "1100001", "Kas Utama H02", cat_ast, "ROLE_CASH_PHYSICAL"),
        (31301, "1130001", "Kasbon Karyawan H02", cat_ast, "ROLE_ADVANCE_EMPLOYEE"),
        (31302, "1130002", "Kasbon Pekerja H02", cat_ast, "ROLE_ADVANCE_EMPLOYEE"),
        (32101, "2210001", "Hutang Gaji Karyawan H02", cat_lia, "ROLE_PAYABLE_SALARY"),
        (32102, "2210002", "Hutang Upah Pekerja H02", cat_lia, "ROLE_PAYABLE_SALARY"),
        (32301, "2230001", "Hutang PPh 21 H02", cat_lia, "ROLE_TAX_PAYABLE"),
        (35201, "5120001", "Upah Tenaga Kerja Langsung H02", cat_beb, "ROLE_COGS"),
        (35202, "5120002", "Upah Tenaga Kerja Borongan H02", cat_beb, "ROLE_COGS"),
        (36101, "6110001", "Beban Gaji Kantor H02", cat_beb, "ROLE_EXPENSE_OPERATIONAL"),
        (36201, "6120001", "Beban Tunjangan PPh 21 H02", cat_beb, "ROLE_EXPENSE_OPERATIONAL"),
        (34201, "4210001", "Pendapatan Potongan Lain H02", cat_rev, "ROLE_REVENUE_OTHER"),
    ]
    for cid, kode, nama, cat_id, anchor in coa_defs:
        adapter.execute(
            "INSERT OR IGNORE INTO coa (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, ?, 1, 0, 1, ?, 10000)",
            (cid, kode, nama, cat_id, anchor),
        )

    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods (kode, label, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode, is_active) "
        "VALUES ('TUNAI', 'Kas Tunai', '1100001', '1100001', 0, '1100001', 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO sumber_dana (kode, nama, jenis, coa_kode, is_active, branch_id) "
        "VALUES ('SD-KAS-H02', 'Kas Operasional H02', 'CASH', '1100001', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers (kode, nama, status, is_active, branch_id) "
        "VALUES ('CC-H02', 'Proyek H02', 'Aktif', 1, 10000)"
    )

    # Tax master (PTKP + Brackets)
    adapter.execute(
        "INSERT OR IGNORE INTO tax_ptkp (kode, label, nominal, is_active) VALUES ('TK/0', 'TK/0', 5400000000, 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO tax_brackets (label, threshold_min, threshold_max, rate_bp, is_active) "
        "VALUES ('Layer 1', 0, 6000000000, 500, 1)"
    )

    # Employee & Tax Profile
    adapter.execute(
        "INSERT OR IGNORE INTO employees (kode, nama, gaji_pokok, status, is_active, jenis_pegawai, status_ptkp, npwp_ada, npwp, ikut_bpjs_kes, ikut_bpjs_tk, kelas_risiko_jkk, branch_id) "
        "VALUES ('EMP-H02', 'Budi Karyawan H02', 300000000, 'Aktif', 1, 'Tetap', 'TK/0', 1, '123456789012345', 0, 0, '4', 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('EMP-H02', 'EMPLOYEE', 'GROSS', '123456789012345', 'TK/0', '2026-01-01', 1, 10000)"
    )

    # Worker, Group, Member & Tax Profile
    adapter.execute(
        "INSERT OR IGNORE INTO workers (kode, nama, status, is_active, jenis_pegawai, status_ptkp, npwp_ada, npwp, ikut_bpjs_kes, ikut_bpjs_tk, kelas_risiko_jkk, upah_harian, uang_makan_harian, upah_lembur_jam, branch_id) "
        "VALUES ('WRK-H02', 'Andi Tukang H02', 'Aktif', 1, 'Tetap', 'TK/0', 1, '123456789012346', 0, 0, '4', 20000000, 2500000, 3000000, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('WRK-H02', 'WORKER', 'GROSS', '123456789012346', 'TK/0', '2026-01-01', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups (id, kode, nama, mandor_worker_kode, is_active, branch_id) "
        "VALUES (1, 'GRP-H02', 'Kelompok H02', 'WRK-H02', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) "
        "VALUES (1, 1, 'WRK-H02', 'Andi Tukang H02', 'Tukang', 1, 10000)"
    )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("h02_payroll_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_h02.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _gl_net_credit_sen(c, coa_kode: str) -> int:
    row = c.execute(
        """
        SELECT COALESCE(SUM(jl.kredit - jl.debit), 0) AS net_cr
        FROM journal_lines jl
        JOIN journal_header jh ON jh.kode = jl.header_kode
        WHERE jl.coa_kode = ? AND jh.is_void = 0
        """,
        (coa_kode,),
    ).fetchone()
    return int(row["net_cr"] or 0) if row else 0


def test_01_gaji_draft_and_posted_pph21_refund_kasbon_and_full_payment_zero_gl():
    """Draft & Posted Gaji with pph21_refund_sen > 0 and pot_kasbon > 0 must match GL and clear to Rp 0 on full payment."""
    # Seed prior November payroll PPh 21 withholding (Rp 500.000 over-withheld) so December triggers pph21_refund_sen = 50_000_000
    with db() as c:
        c.execute(
            "INSERT INTO gaji_header (kode, periode, tanggal, status, payment_status, branch_id) "
            "VALUES ('GAJI-2611-001', '2026-11', '2026-11-25', 'Posted', 'Paid', 10000)"
        )
        c.execute(
            "INSERT INTO gaji_lines (header_kode, id, employee_kode, gaji_pokok, pot_pph21, branch_id) "
            "VALUES ('GAJI-2611-001', 1, 'EMP-H02', 500000000, 50000000, 10000)"
        )
        c.execute(
            """
            INSERT INTO payroll_pph21_results (
                source_type, source_kode, line_id, person_type, person_kode,
                regulation_version, input_hash, status, is_void, posted_at,
                metode_pajak, status_ptkp, ptkp_nominal_sen, jumlah_hari_pajak,
                current_bruto_sen, current_dpp_sen, rate_applied_bp,
                pot_pph21_sen, pph21_refund_sen, branch_id, gaji_header_kode
            ) VALUES (
                'GAJI', 'GAJI-2611-001', 1, 'EMPLOYEE', 'EMP-H02',
                '2024', 'hash-nov', 'Posted', 0, '2026-11-25 10:00:00',
                'TER_BULANAN', 'TK/0', 5400000000, 0.0,
                500000000, 500000000, 1000,
                50000000, 0, 10000, 'GAJI-2611-001'
            )
            """
        )

    draft_body = GajiBody(
        periode="2026-12",
        tanggal="2026-12-25",
        status="Draft",
        lines=[
            GajiLine(
                employee_kode="EMP-H02",
                gaji_pokok=Decimal("3000000"),
                pot_kasbon=Decimal("100000"),
            )
        ],
    )
    with db() as c:
        res_draft = GajiService.post_gaji(c, draft_body, actor="admin_h02")
    draft_kode = res_draft["id"]

    # Verify Draft persists pph21_refund_sen > 0 and get_gaji reflects take_home_pay accurately
    with db() as c:
        ln = c.execute("SELECT pph21_refund_sen FROM gaji_lines WHERE header_kode=? AND id=1", (draft_kode,)).fetchone()
        assert int(ln["pph21_refund_sen"]) == 50_000_000
        gaji_list = GajiService.get_gaji(c, limit=10)
        draft_hdr = next(h for h in gaji_list if h["kode"] == draft_kode)
        assert draft_hdr["lines"][0]["take_home_pay"] == Decimal("3400000.00")

    # Promote Draft -> Posted via put_gaji
    posted_body = draft_body.model_copy(update={"status": "Posted"})
    with db() as c:
        GajiService.put_gaji(c, draft_kode, posted_body, actor="admin_h02")
        hdr = c.execute("SELECT status, journal_ref_posting_kode FROM gaji_header WHERE kode=?", (draft_kode,)).fetchone()
        assert hdr["status"] == "Posted"
        assert hdr["journal_ref_posting_kode"]
        payables = PayrollPaymentService.list_payables(c, "GAJI")
        target_payable = next(p for p in payables if p.get("gaji_header_kode") == draft_kode)
        assert target_payable["sisa"] == Decimal("3400000.00")
        assert _gl_net_credit_sen(c, "2210001") == 340_000_000

    # Settle in full via PayrollPaymentService
    with db() as c:
        PayrollPaymentService.create_and_post(
            c,
            PayrollPaymentBody(
                tanggal="2026-12-26",
                sumber_dana_kode="SD-KAS-H02",
                payment_method_kode="TUNAI",
                penerima_employee_kode="EMP-H02",
                lines=[
                    PayrollPaymentLineBody(
                        gaji_header_kode=draft_kode,
                        line_id=1,
                        nominal=Decimal("3400000"),
                    )
                ],
            ),
            user_id="admin_h02",
        )
        assert _gl_net_credit_sen(c, "2210001") == 0
        hdr_after = c.execute("SELECT payment_status FROM gaji_header WHERE kode=?", (draft_kode,)).fetchone()
        assert hdr_after["payment_status"] == "Paid"


def test_02_upah_draft_and_posted_parity_and_full_payment_zero_gl():
    """Upah Lapangan Draft -> Posted must match GL liability (0 sen diff) and clear to Rp 0 on full payment."""
    draft_body = UpahBody(
        tanggal="2026-12-25",
        group_id=1,
        cost_center="CC-H02",
        tgl_mulai="2026-12-01",
        tgl_akhir="2026-12-25",
        status="Draft",
        lines=[
            UpahLine(
                member_id=1,
                hari_kerja=10.0,
                hari_kerja_aktual=10.0,
                upah_harian_default=Decimal("200000"),
                upah_pokok=Decimal("2000000"),
                uang_makan=Decimal("250000"),
                pot_kasbon=Decimal("50000"),
            )
        ],
    )
    with db() as c:
        res_draft = UpahService.post_upah(c, draft_body, actor="admin_h02")
    upah_kode = res_draft["id"]

    with db() as c:
        detail = UpahService.get_upah_detail(c, upah_kode)
        expected_take_home = detail["total_take_home"]
        assert expected_take_home > Decimal("0")

    posted_body = draft_body.model_copy(update={"status": "Posted"})
    with db() as c:
        UpahService.put_upah(c, upah_kode, posted_body, actor="admin_h02")
        hdr = c.execute("SELECT status, journal_ref_posting_kode FROM upah_header WHERE kode=?", (upah_kode,)).fetchone()
        assert hdr["status"] == "Posted"
        assert hdr["journal_ref_posting_kode"]
        payables = PayrollPaymentService.list_payables(c, "UPAH")
        target_payable = next(p for p in payables if p.get("upah_header_kode") == upah_kode)
        assert target_payable["sisa"] == expected_take_home
        assert _gl_net_credit_sen(c, "2210002") == int(expected_take_home * 100)

    with db() as c:
        PayrollPaymentService.create_and_post(
            c,
            PayrollPaymentBody(
                tanggal="2026-12-26",
                sumber_dana_kode="SD-KAS-H02",
                payment_method_kode="TUNAI",
                penerima_worker_kode="WRK-H02",
                lines=[
                    PayrollPaymentLineBody(
                        upah_header_kode=upah_kode,
                        line_id=1,
                        nominal=expected_take_home,
                    )
                ],
            ),
            user_id="admin_h02",
        )
        assert _gl_net_credit_sen(c, "2210002") == 0


def test_03_gaji_mingguan_promote_posted_and_full_payment_zero_gl():
    """Gaji Mingguan Draft -> Posted promotion must pass parity guard and clear GL liability to Rp 0 on full payment."""
    draft_body = GajiMingguanBody(
        minggu_ke="2026-W51",
        tgl_mulai="2026-12-14",
        tgl_akhir="2026-12-20",
        tanggal="2026-12-20",
        status="Draft",
        lines=[
            GajiMingguanLine(
                employee_kode="EMP-H02",
                hari_masuk=5.0,
                insentif_harian=Decimal("100000"),
                bbm_parkir=Decimal("50000"),
                lembur_jam=2.0,
                lembur_rate=Decimal("25000"),
                pot_kasbon=Decimal("100000"),
            )
        ],
    )
    with db() as c:
        res_draft = GajiMingguanService.post_gaji_mingguan(c, draft_body, actor="admin_h02")
    draft_kode = res_draft["kode"]
    assert draft_kode.startswith("DFT-GJM-")

    posted_body = draft_body.model_copy(update={"status": "Posted"})
    with db() as c:
        res_post = GajiMingguanService.put_gaji_mingguan(c, draft_kode, posted_body, actor="admin_h02")
    final_kode = res_post["kode"]
    assert not final_kode.startswith("DFT-")

    # 5*100.000 + 50.000 + 2*25.000 - 100.000 = 500.000
    with db() as c:
        hdr = c.execute("SELECT status, journal_ref_posting_kode FROM gaji_mingguan_header WHERE kode=?", (final_kode,)).fetchone()
        assert hdr["status"] == "Posted"
        assert hdr["journal_ref_posting_kode"]
        payables = PayrollPaymentService.list_payables(c, "GAJI_MINGGUAN")
        target_payable = next(p for p in payables if p.get("gaji_mingguan_header_kode") == final_kode)
        assert target_payable["sisa"] == Decimal("500000.00")
        assert _gl_net_credit_sen(c, "2210001") == 50_000_000

        PayrollPaymentService.create_and_post(
            c,
            PayrollPaymentBody(
                tanggal="2026-12-21",
                sumber_dana_kode="SD-KAS-H02",
                payment_method_kode="TUNAI",
                penerima_employee_kode="EMP-H02",
                lines=[
                    PayrollPaymentLineBody(
                        gaji_mingguan_header_kode=final_kode,
                        line_id=1,
                        nominal=Decimal("500000"),
                    )
                ],
            ),
            user_id="admin_h02",
        )
        assert _gl_net_credit_sen(c, "2210001") == 0


def test_04_verify_posted_payroll_liability_parity_fail_closed_guard():
    """Parity guard must reject missing journal_ref_posting_kode, subledger drift, and GL drift with HTTP 500."""
    with pytest.raises(HTTPException) as exc_target:
        _sql_line_netto_formula("unknown_key")
    assert exc_target.value.status_code == 400

    # 1. Missing journal_ref_posting_kode on Posted header
    with db() as c:
        c.execute(
            "INSERT INTO gaji_header (kode, periode, tanggal, status, journal_ref_posting_kode, branch_id) "
            "VALUES ('GAJI-BROKEN-01', '2026-12', '2026-12-25', 'Posted', NULL, 10000)"
        )
        c.execute(
            "INSERT INTO gaji_lines (header_kode, id, employee_kode, gaji_pokok, branch_id) "
            "VALUES ('GAJI-BROKEN-01', 1, 'EMP-H02', 100000000, 10000)"
        )
        with pytest.raises(HTTPException) as exc_no_jrn:
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", "GAJI-BROKEN-01", 100_000_000)
        assert exc_no_jrn.value.status_code == 500

    # 2. Subledger sum != expected_liability_sen
    with db() as c:
        c.execute(
            "INSERT INTO journal_header (kode, tanggal, modul, is_void, branch_id) "
            "VALUES ('JRN-H02-OK', '2026-12-25', 'GAJI', 0, 10000)"
        )
        c.execute(
            "INSERT INTO journal_lines (header_kode, id, coa_kode, debit, kredit, branch_id) "
            "VALUES ('JRN-H02-OK', 1, '6110001', 100000000, 0, 10000), ('JRN-H02-OK', 2, '2210001', 0, 100000000, 10000)"
        )
        c.execute(
            "INSERT INTO gaji_header (kode, periode, tanggal, status, journal_ref_posting_kode, branch_id) "
            "VALUES ('GAJI-DRIFT-01', '2026-12', '2026-12-25', 'Posted', 'JRN-H02-OK', 10000)"
        )
        c.execute(
            "INSERT INTO gaji_lines (header_kode, id, employee_kode, gaji_pokok, branch_id) "
            "VALUES ('GAJI-DRIFT-01', 1, 'EMP-H02', 100000000, 10000)"
        )
        # Expected != subledger
        with pytest.raises(HTTPException) as exc_sub:
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", "GAJI-DRIFT-01", 99_999_999)
        assert exc_sub.value.status_code == 500

        # Subledger != GL journal_lines
        c.execute("UPDATE gaji_lines SET gaji_pokok=90000000 WHERE header_kode='GAJI-DRIFT-01' AND id=1")
        with pytest.raises(HTTPException) as exc_gl:
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", "GAJI-DRIFT-01", 90_000_000)
        assert exc_gl.value.status_code == 500
