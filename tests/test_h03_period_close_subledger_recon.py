import shutil
import sqlite3
from decimal import Decimal
import pytest
from fastapi import HTTPException

import core.database as core_database
import routes.misc_api as misc_api
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.enums import SystemModule
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import from_sen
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
from payroll.services.payroll_payment_service import PayrollPaymentService
from payroll.services.upah_service import UpahService
from routes.inventory_api import MovementInput, MovementLineInput, _void_movement_core, create_movement
from routes.period_routes import PeriodLockPayload, evaluate_period_checklist, lock_period


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'H03'")
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10000, 'PST', 'Kantor Pusat H03', 1)"
    )

    settings_rows = [
        ("current_branch_id", "10000"),
        ("head_branch_id", "10000"),
        ("inv_enabled", "1"),
        ("status_pemotong_pph21", "0"),
        ("pph21_calculation_method", "TER"),
        ("payroll_payment_cutover_tanggal", "2026-10-01"),
        ("dasar_pengenaan_bpjs", '["gaji_pokok"]'),
        ("dasar_pengenaan_pph", '["gaji_pokok"]'),
        ("dasar_pengenaan_bpjs_upah", '["upah_pokok"]'),
        ("dasar_pengenaan_pph_upah", '["upah_pokok"]'),
        ("akun_kas", "1100001"),
        ("akun_piutang", "1120001"),
        ("akun_kasbon_employee", "1130001"),
        ("akun_kasbon_tk", "1130002"),
        ("akun_kas_kecil", "1100002"),
        ("inv_coa_persediaan", "1140001"),
        ("inv_coa_hpp", "5100001"),
        ("akun_hutang", "2110001"),
        ("akun_hutang_gaji_employee", "2210001"),
        ("akun_hutang_upah_tk", "2210002"),
        ("akun_laba_ditahan", "3100001"),
        ("akun_laba_rugi_tahun_berjalan", "3200001"),
        ("akun_gaji", "6110001"),
        ("akun_tk_langsung", "5120001"),
        ("akun_tk_borongan", "5120002"),
        ("akun_potongan_lain", "4210001"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (401, 'AST-H03', 'Aset H03', 'D', 'BS', 1, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (402, 'LIA-H03', 'Liabilitas H03', 'K', 'BS', 2, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (403, 'EKU-H03', 'Ekuitas H03', 'K', 'BS', 3, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (404, 'BEB-H03', 'Beban H03', 'D', 'PL', 4, 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
        "VALUES (405, 'REV-H03', 'Pendapatan H03', 'K', 'PL', 5, 1, 10000)"
    )
    cat_ast = adapter.execute("SELECT id FROM coa_categories WHERE kode='AST-H03'").fetchone()["id"]
    cat_lia = adapter.execute("SELECT id FROM coa_categories WHERE kode='LIA-H03'").fetchone()["id"]
    cat_eku = adapter.execute("SELECT id FROM coa_categories WHERE kode='EKU-H03'").fetchone()["id"]
    cat_beb = adapter.execute("SELECT id FROM coa_categories WHERE kode='BEB-H03'").fetchone()["id"]
    cat_rev = adapter.execute("SELECT id FROM coa_categories WHERE kode='REV-H03'").fetchone()["id"]

    coa_defs = [
        (41001, "1100001", "Kas Utama H03", cat_ast, "ROLE_CASH_PHYSICAL"),
        (41002, "1100002", "Kas Kecil H03", cat_ast, "ROLE_ADVANCE_EMPLOYEE"),
        (41201, "1120001", "Piutang Usaha H03", cat_ast, "ROLE_RECEIVABLE_TRADE"),
        (41301, "1130001", "Kasbon Karyawan H03", cat_ast, "ROLE_ADVANCE_EMPLOYEE"),
        (41302, "1130002", "Kasbon Pekerja H03", cat_ast, "ROLE_ADVANCE_EMPLOYEE"),
        (41401, "1140001", "Persediaan Barang H03", cat_ast, "ROLE_INVENTORY"),
        (42101, "2110001", "Hutang Usaha H03", cat_lia, "ROLE_PAYABLE_TRADE"),
        (42201, "2210001", "Hutang Gaji Karyawan H03", cat_lia, "ROLE_PAYABLE_SALARY"),
        (42202, "2210002", "Hutang Upah Pekerja H03", cat_lia, "ROLE_PAYABLE_SALARY"),
        (43101, "3100001", "Laba Ditahan H03", cat_eku, "ROLE_EQUITY_RETAINED"),
        (43201, "3200001", "Laba Tahun Berjalan H03", cat_eku, "ROLE_EQUITY_CURRENT_EARNINGS"),
        (45101, "5100001", "HPP Persediaan H03", cat_beb, "ROLE_COGS"),
        (45201, "5120001", "Upah Tenaga Kerja Langsung H03", cat_beb, "ROLE_COGS"),
        (45202, "5120002", "Upah Tenaga Kerja Borongan H03", cat_beb, "ROLE_COGS"),
        (46101, "6110001", "Beban Gaji H03", cat_beb, "ROLE_EXPENSE_OPERATIONAL"),
        (44201, "4210001", "Pendapatan Lain H03", cat_rev, "ROLE_REVENUE_OTHER"),
    ]
    for cid, kode, nama, cat_id, anchor in coa_defs:
        adapter.execute(
            "INSERT OR IGNORE INTO coa (id, kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, ?, 1, 0, 1, ?, 10000)",
            (cid, kode, nama, cat_id, anchor),
        )

    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
        "VALUES ('CAT-H03', 'Kategori Persediaan H03', '1140001', '5100001', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
        "VALUES ('GUD-H03', 'Gudang H03', 'GUDANG_UTAMA', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items (kode, nama, category_kode, satuan, jenis, harga_beli_wa, is_active, branch_id) "
        "VALUES ('BRG-H03', 'Biji Kopi H03', 'CAT-H03', 'KG', 'FISIK', 10000000, 1, 10000)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods (kode, label, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode, is_active) "
        "VALUES ('TUNAI', 'Kas Tunai', '1100001', '1100001', 0, '1100001', 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO sumber_dana (kode, nama, jenis, coa_kode, is_active, branch_id) "
        "VALUES ('SD-KAS-H03', 'Kas H03', 'CASH', '1100001', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers (kode, nama, status, is_active, branch_id) "
        "VALUES ('CC-H03', 'Proyek H03', 'Aktif', 1, 10000)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO employees (kode, nama, gaji_pokok, status, is_active, jenis_pegawai, ikut_bpjs_kes, ikut_bpjs_tk, branch_id) "
        "VALUES ('EMP-H03', 'Siti H03', 300000000, 'Aktif', 1, 'Tetap', 0, 0, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('EMP-H03', 'EMPLOYEE', 'GROSS', '', '-', '2026-01-01', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO workers (kode, nama, status, is_active, jenis_pegawai, ikut_bpjs_kes, ikut_bpjs_tk, upah_harian, uang_makan_harian, upah_lembur_jam, branch_id) "
        "VALUES ('WRK-H03', 'Joko H03', 'Aktif', 1, 'Harian', 0, 0, 20000000, 2500000, 0, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('WRK-H03', 'WORKER', 'GROSS', '', '-', '2026-01-01', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups (id, kode, nama, mandor_worker_kode, is_active, branch_id) "
        "VALUES (1, 'GRP-H03', 'Kelompok H03', 'WRK-H03', 1, 10000)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) "
        "VALUES (1, 1, 'WRK-H03', 'Joko H03', 'Tukang', 1, 10000)"
    )

    for m in range(1, 10):
        adapter.execute(
            "INSERT OR IGNORE INTO period_lock (periode, branch_id, status) VALUES (?, 10000, 'LOCKED')",
            (f"2026-{m:02d}",),
        )
    adapter.execute(
        "INSERT OR IGNORE INTO period_lock (periode, branch_id, status) VALUES ('2026-10', 10000, 'OPEN')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO period_lock (periode, branch_id, status) VALUES ('2026-11', 10000, 'OPEN')"
    )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("h03_period_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_h03.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def test_01_normal_inventory_and_payroll_lifecycle_reconciles_clean_and_can_lock():
    """Synced Inventory IN/OUT + Payroll accruals & partial/full payments must have 0 variance and allow lock_period."""
    user = {"username": "admin_h03"}

    # Pre-cutover historical gaji (2026-09-25, paid directly via kas) must be ignored by cutover >= 2026-10-01
    with db() as c:
        c.execute(
            "INSERT INTO gaji_header (kode, periode, tanggal, status, payment_status, branch_id) "
            "VALUES ('GAJI-PRE-001', '2026-09', '2026-09-25', 'Posted', 'Paid', 10000)"
        )
        c.execute(
            "INSERT INTO gaji_lines (header_kode, id, employee_kode, gaji_pokok, branch_id) "
            "VALUES ('GAJI-PRE-001', 1, 'EMP-H03', 300000000, 10000)"
        )

    # Inventory IN 2.0 @ 100.000 (20jt sen) + OUT 0.5 (-5jt sen) -> 15jt sen
    create_movement(
        MovementInput(
            tgl_transaksi="2026-10-10",
            jenis="IN",
            location_kode="GUD-H03",
            lines=[MovementLineInput(inv_item_kode="BRG-H03", qty=Decimal("2.0"), harga_satuan=Decimal("100000"))],
        ),
        idempotency_key=None,
        user=user,
    )
    create_movement(
        MovementInput(
            tgl_transaksi="2026-10-12",
            jenis="OUT",
            location_kode="GUD-H03",
            lines=[MovementLineInput(inv_item_kode="BRG-H03", qty=Decimal("0.5"))],
        ),
        idempotency_key=None,
        user=user,
    )

    # Payroll accruals in 2026-10 + partial Gaji payment + full Upah payment
    with db() as c:
        res_gaji = GajiService.post_gaji(
            c,
            GajiBody(
                periode="2026-10",
                tanggal="2026-10-25",
                status="Posted",
                lines=[GajiLine(employee_kode="EMP-H03", gaji_pokok=Decimal("3000000"))],
            ),
            actor="admin_h03",
        )
        GajiMingguanService.post_gaji_mingguan(
            c,
            GajiMingguanBody(
                minggu_ke="2026-W43",
                tgl_mulai="2026-10-19",
                tgl_akhir="2026-10-25",
                tanggal="2026-10-25",
                status="Posted",
                lines=[GajiMingguanLine(employee_kode="EMP-H03", hari_masuk=5.0, insentif_harian=Decimal("100000"))],
            ),
            actor="admin_h03",
        )
        res_upah = UpahService.post_upah(
            c,
            UpahBody(
                tanggal="2026-10-25",
                group_id=1,
                cost_center="CC-H03",
                tgl_mulai="2026-10-15",
                tgl_akhir="2026-10-25",
                status="Posted",
                lines=[
                    UpahLine(
                        member_id=1,
                        hari_kerja=10.0,
                        hari_kerja_aktual=10.0,
                        upah_harian_default=Decimal("200000"),
                        upah_pokok=Decimal("2000000"),
                        uang_makan_harian=Decimal("25000"),
                        uang_makan=Decimal("250000"),
                    )
                ],
            ),
            actor="admin_h03",
        )
        PayrollPaymentService.create_and_post(
            c,
            PayrollPaymentBody(
                tanggal="2026-10-28",
                sumber_dana_kode="SD-KAS-H03",
                payment_method_kode="TUNAI",
                penerima_employee_kode="EMP-H03",
                lines=[
                    PayrollPaymentLineBody(
                        gaji_header_kode=res_gaji["id"],
                        line_id=1,
                        nominal=Decimal("1000000"),
                    )
                ],
            ),
            user_id="admin_h03",
        )
        PayrollPaymentService.create_and_post(
            c,
            PayrollPaymentBody(
                tanggal="2026-10-28",
                sumber_dana_kode="SD-KAS-H03",
                payment_method_kode="TUNAI",
                penerima_worker_kode="WRK-H03",
                lines=[
                    PayrollPaymentLineBody(
                        upah_header_kode=res_upah["id"],
                        line_id=1,
                        nominal=Decimal("2250000"),
                    )
                ],
            ),
            user_id="admin_h03",
        )

    with db() as c:
        checklist = evaluate_period_checklist(c, "2026-10", 10000)

    assert checklist["can_lock"] is True, checklist["blockers"]
    assert checklist["blockers"] == []
    m = checklist["metrics"]
    assert m["inv_sl_gl_variance"] == 0
    assert m["inv_subledger_sen"] == 15_000_000
    assert m["inv_gl_sen"] == 15_000_000
    assert m["payroll_ap_sl_gl_variance"] == 0
    assert m["payroll_gaji_sl_gl_variance"] == 0
    assert m["payroll_upah_sl_gl_variance"] == 0
    assert m["payroll_gaji_subledger_sen"] == 250_000_000
    assert m["payroll_gaji_gl_sen"] == 250_000_000
    assert m["payroll_upah_subledger_sen"] == 0
    assert m["payroll_upah_gl_sen"] == 0

    lock_res = lock_period("2026-10", PeriodLockPayload(notes="Tutup buku OK"), user=user)
    assert lock_res["status"] == "success"


def test_02_inventory_manual_gl_drift_blocks_period_close():
    """Manual journal hitting inventory control COA without subledger movement must block lock_period."""
    with db() as c:
        write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-15",
                no_dokumen="JRN-H03-INV-DRIFT",
                modul="GL",
                source_type="manual",
                source_kode="MAN-INV-01",
                lines=[
                    JournalLine(coa_kode="1140001", debit=from_sen(50_000_000)),
                    JournalLine(coa_kode="4210001", kredit=from_sen(50_000_000)),
                ],
                created_by="admin_h03",
            ),
        )

    with db() as c:
        checklist = evaluate_period_checklist(c, "2026-10", 10000)

    assert checklist["can_lock"] is False
    assert checklist["metrics"]["inv_sl_gl_variance"] == 50_000_000
    assert checklist["metrics"]["inv_subledger_sen"] == 0
    assert checklist["metrics"]["inv_gl_sen"] == 50_000_000
    assert any("INV Persediaan" in b for b in checklist["blockers"])

    with pytest.raises(HTTPException) as exc:
        lock_period("2026-10", PeriodLockPayload(notes="Harus gagal"), user={"username": "admin_h03"})
    assert exc.value.status_code == 400


def test_03_payroll_manual_gl_drift_blocks_period_close():
    """Manual journals hitting payroll liability COAs without subledger accrual must block lock_period."""
    with db() as c:
        write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-15",
                no_dokumen="JRN-H03-PAY-DRIFT",
                modul="GL",
                source_type="manual",
                source_kode="MAN-PAY-01",
                lines=[
                    JournalLine(coa_kode="6110001", debit=from_sen(25_000_000)),
                    JournalLine(coa_kode="2210001", kredit=from_sen(25_000_000)),
                    JournalLine(coa_kode="5120001", debit=from_sen(15_000_000)),
                    JournalLine(coa_kode="2210002", kredit=from_sen(15_000_000)),
                ],
                created_by="admin_h03",
            ),
        )

    with db() as c:
        checklist = evaluate_period_checklist(c, "2026-10", 10000)

    assert checklist["can_lock"] is False
    m = checklist["metrics"]
    assert m["payroll_gaji_sl_gl_variance"] == 25_000_000
    assert m["payroll_upah_sl_gl_variance"] == 15_000_000
    assert m["payroll_ap_sl_gl_variance"] == 40_000_000
    assert any("Hutang Gaji Karyawan" in b for b in checklist["blockers"])
    assert any("Hutang Upah Pekerja" in b for b in checklist["blockers"])

    with pytest.raises(HTTPException) as exc:
        lock_period("2026-10", PeriodLockPayload(notes="Harus gagal"), user={"username": "admin_h03"})
    assert exc.value.status_code == 400


def test_04_historical_cutoff_post_period_void_and_inv_disabled_bypass(monkeypatch):
    """Voids dated in 2026-11 keep 2026-10 subledgers matched to GL; inv_enabled='0' bypasses empty inventory check."""
    user = {"username": "admin_h03"}

    mv_res = create_movement(
        MovementInput(
            tgl_transaksi="2026-10-10",
            jenis="IN",
            location_kode="GUD-H03",
            lines=[MovementLineInput(inv_item_kode="BRG-H03", qty=Decimal("1.0"), harga_satuan=Decimal("100000"))],
        ),
        idempotency_key=None,
        user=user,
    )
    mv_kode = mv_res["kode"]

    with db() as c:
        res_gaji = GajiService.post_gaji(
            c,
            GajiBody(
                periode="2026-10",
                tanggal="2026-10-25",
                status="Posted",
                lines=[GajiLine(employee_kode="EMP-H03", gaji_pokok=Decimal("3000000"))],
            ),
            actor="admin_h03",
        )
    gaji_kode = res_gaji["id"]

    # Void both in 2026-11 (reversal journal dated 2026-11-05 > 2026-10-31)
    monkeypatch.setattr("core.journal_service.get_current_date_str", lambda: "2026-11-05")
    with db() as c:
        _void_movement_core(c, mv_kode, "Void di November", 10000, void_by="admin_h03")
        GajiService.del_gaji(c, gaji_kode, actor="admin_h03")

    with db() as c:
        checklist_oct = evaluate_period_checklist(c, "2026-10", 10000)

    assert checklist_oct["can_lock"] is True, checklist_oct["blockers"]
    assert checklist_oct["metrics"]["inv_sl_gl_variance"] == 0
    assert checklist_oct["metrics"]["inv_subledger_sen"] == 10_000_000
    assert checklist_oct["metrics"]["inv_gl_sen"] == 10_000_000
    assert checklist_oct["metrics"]["payroll_ap_sl_gl_variance"] == 0
    assert checklist_oct["metrics"]["payroll_gaji_subledger_sen"] == 300_000_000
    assert checklist_oct["metrics"]["payroll_gaji_gl_sen"] == 300_000_000

    # Verify inv_enabled='0' with zero active balances yields inv_sl_gl_variance == 0 cleanly
    with db() as c:
        c.execute("UPDATE settings SET value='0' WHERE key='inv_enabled'")
        c.execute("DELETE FROM inv_valuation_balances")
        c.execute("DELETE FROM inv_stock_balances")
        checklist_no_inv = evaluate_period_checklist(c, "2026-10", 10000)
    assert checklist_no_inv["metrics"]["inv_sl_gl_variance"] == 0
    assert not any("INV Persediaan" in b for b in checklist_no_inv["blockers"])
