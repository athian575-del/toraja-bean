import sqlite3
from contextlib import contextmanager
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter
from migrations.runner import _create_database
from payroll.repositories import gaji_mingguan_repo as gm_repo_mod
from payroll.repositories.gaji_mingguan_repo import GajiMingguanRepository
from payroll.repositories.gaji_repo import GajiRepository
from payroll.repositories.upah_repo import UpahRepository
from payroll.services.kasbon_service import KasbonService
import routes.purchase_api as purchase_api


BRANCH_ALPHA = 10101
BRANCH_BETA = 20202
BRANCH_HQ = 99901


def _build_zero_seed_db():
    raw = sqlite3.connect(":memory:")
    raw.row_factory = sqlite3.Row
    c = _SQLiteAdapter(raw)
    _create_database(c)
    c.execute("PRAGMA foreign_keys = ON;")

    c.execute(
        "INSERT INTO branches(branch_id, kode, nama) VALUES "
        "(0, 'SYS', 'System Root'), "
        f"({BRANCH_ALPHA}, 'CAB-A', 'Cabang Alpha'), "
        f"({BRANCH_BETA}, 'CAB-B', 'Cabang Beta'), "
        f"({BRANCH_HQ}, 'CAB-HQ', 'Kantor Pusat')"
    )
    c.execute(
        "INSERT INTO settings(key, value) VALUES "
        f"('current_branch_id', '{BRANCH_ALPHA}'), "
        f"('head_branch_id', '{BRANCH_HQ}'), "
        "('akun_kasbon_employee', '8103001'), "
        "('akun_kasbon_tk', '8103001'), "
        "('akun_kas', '8101001')"
    )

    c.execute(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id) VALUES "
        f"(1, 'CAT-AST', 'Aset Sintetik', 'D', 'BS', {BRANCH_HQ}), "
        f"(2, 'CAT-HUT', 'Hutang Sintetik', 'K', 'BS', {BRANCH_HQ}), "
        f"(3, 'CAT-BEB', 'Beban Sintetik', 'D', 'PL', {BRANCH_HQ})"
    )
    c.execute(
        "INSERT INTO coa(kode, nama, category_id, is_leaf, is_active, branch_id) VALUES "
        f"('8101001', 'Kas Sintetik', 1, 1, 1, {BRANCH_HQ}), "
        f"('8102001', 'Bank Sintetik', 1, 1, 1, {BRANCH_HQ}), "
        f"('8103001', 'Piutang Kasbon Sintetik', 1, 1, 1, {BRANCH_HQ}), "
        f"('8201001', 'Hutang Usaha Sintetik', 2, 1, 1, {BRANCH_HQ}), "
        f"('8501001', 'Beban Operasional Sintetik', 3, 1, 1, {BRANCH_HQ})"
    )

    c.execute(
        "INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES "
        "('KARYAWAN', 'Karyawan', 'akun_kasbon_employee'), "
        "('TUKANG', 'Tukang', 'akun_kasbon_tk')"
    )
    c.execute(
        "INSERT INTO payment_methods(kode, label, is_active, is_non_cash, default_coa_kode) VALUES "
        "('TUNAI', 'Tunai', 1, 0, '8101001'), "
        "('TRANSFER', 'Transfer', 1, 1, NULL)"
    )
    c.execute(
        "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) VALUES "
        "('kasbon', 'Kasbon', 'ZKS', 3, 'monthly', 'kasbon', 'kode'), "
        "('kasbon_pelunasan', 'Pelunasan Kasbon', 'ZKL', 3, 'monthly', 'journal_header', 'kode'), "
        "('kasbon_reimbursement', 'Reimb Kasbon', 'ZKR', 3, 'monthly', 'journal_header', 'kode'), "
        "('journal', 'Jurnal', 'ZJN', 3, 'monthly', 'journal_header', 'kode')"
    )

    c.execute(
        "INSERT INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES "
        f"('PRJ-X101', 'Proyek Alpha', 'Aktif', 1, {BRANCH_ALPHA}), "
        f"('PRJ-X202', 'Proyek Beta', 'Aktif', 1, {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO workers(kode, nama, branch_id) VALUES "
        f"('WRK-A1', 'Pekerja Alpha', {BRANCH_ALPHA}), "
        f"('WRK-B2', 'Pekerja Beta', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO labor_groups(id, kode, nama, branch_id) VALUES "
        f"(11, 'GRP-A1', 'Grup Alpha', {BRANCH_ALPHA}), "
        f"(22, 'GRP-B2', 'Grup Beta', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO labor_members(id, group_id, worker_kode, nama, branch_id) VALUES "
        f"(101, 11, 'WRK-A1', 'Pekerja Alpha', {BRANCH_ALPHA}), "
        f"(202, 22, 'WRK-B2', 'Pekerja Beta', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO employees(kode, nama, branch_id) VALUES "
        f"('EMP-A1', 'Pegawai Alpha', {BRANCH_ALPHA}), "
        f"('EMP-B2', 'Pegawai Beta', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO vendors(kode, nama, branch_id) VALUES "
        f"('VND-A1', 'Vendor Alpha', {BRANCH_ALPHA}), "
        f"('VND-B2', 'Vendor Beta', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES "
        f"(10, 'BNK-A1', 'Bank Alpha', '1010-1', 'Rek Alpha', '8102001', 1, {BRANCH_ALPHA}), "
        f"(20, 'BNK-B2', 'Bank Beta', '2020-2', 'Rek Beta', '8102001', 1, {BRANCH_BETA})"
    )
    return c


def _set_branch(c, branch_id: int):
    c.execute("UPDATE settings SET value=? WHERE key='current_branch_id'", (str(branch_id),))


def test_upah_repo_branch_isolation():
    c = _build_zero_seed_db()
    c.execute(
        "INSERT INTO upah_header(kode, tanggal, group_id, cost_center, status, branch_id) VALUES "
        f"('ZUP-A1', '2026-10-05', 11, 'PRJ-X101', 'Posted', {BRANCH_ALPHA}), "
        f"('ZUP-B2', '2026-10-05', 22, 'PRJ-X202', 'Posted', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO upah_lines(header_kode, id, member_id, worker_kode, upah_pokok, branch_id) VALUES "
        f"('ZUP-A1', 1, 101, 'WRK-A1', 3000000, {BRANCH_ALPHA}), "
        f"('ZUP-B2', 1, 202, 'WRK-B2', 7000000, {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO upah_biaya_lapangan(header_kode, id, kategori, nominal, coa_kode) VALUES "
        "('ZUP-A1', 1, 'BBM_PARKIR', 150000, '8501001'), "
        "('ZUP-B2', 1, 'KONSUMSI', 250000, '8501001')"
    )

    _set_branch(c, BRANCH_ALPHA)
    assert [r["kode"] for r in UpahRepository.get_headers(c)] == ["ZUP-A1"]
    assert len(UpahRepository.get_lines(c, "ZUP-A1")) == 1
    assert UpahRepository.get_lines(c, "ZUP-B2") == []
    assert len(UpahRepository.get_biaya_lapangan(c, "ZUP-A1")) == 1
    assert UpahRepository.get_biaya_lapangan(c, "ZUP-B2") == []
    assert UpahRepository.get_header_by_kode(c, "ZUP-A1")["kode"] == "ZUP-A1"
    assert UpahRepository.get_header_by_kode(c, "ZUP-B2") is None

    UpahRepository.void_header(c, "ZUP-B2")
    UpahRepository.void_header(c, "ZUP-A1")
    assert c.execute("SELECT status FROM upah_header WHERE kode='ZUP-B2'").fetchone()["status"] == "Posted"
    assert c.execute("SELECT status FROM upah_header WHERE kode='ZUP-A1'").fetchone()["status"] == "Void"


def test_gaji_repo_branch_isolation():
    c = _build_zero_seed_db()
    c.execute(
        "INSERT INTO gaji_header(kode, periode, tanggal, status, branch_id) VALUES "
        f"('ZGJ-A1', '2026-10', '2026-10-25', 'Posted', {BRANCH_ALPHA}), "
        f"('ZGJ-B2', '2026-10', '2026-10-25', 'Posted', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO gaji_lines(header_kode, id, employee_kode, gaji_pokok, branch_id) VALUES "
        f"('ZGJ-A1', 1, 'EMP-A1', 9000000, {BRANCH_ALPHA}), "
        f"('ZGJ-B2', 1, 'EMP-B2', 12000000, {BRANCH_BETA})"
    )

    _set_branch(c, BRANCH_ALPHA)
    assert [r["kode"] for r in GajiRepository.get_headers(c)] == ["ZGJ-A1"]
    assert len(GajiRepository.get_lines(c, "ZGJ-A1")) == 1
    assert GajiRepository.get_lines(c, "ZGJ-B2") == []
    assert GajiRepository.get_header_by_kode(c, "ZGJ-A1")["kode"] == "ZGJ-A1"
    assert GajiRepository.get_header_by_kode(c, "ZGJ-B2") is None

    GajiRepository.void_header(c, "ZGJ-B2")
    GajiRepository.void_header(c, "ZGJ-A1")
    assert c.execute("SELECT status FROM gaji_header WHERE kode='ZGJ-B2'").fetchone()["status"] == "Posted"
    assert c.execute("SELECT status FROM gaji_header WHERE kode='ZGJ-A1'").fetchone()["status"] == "Void"


def test_gaji_mingguan_repo_branch_isolation(monkeypatch):
    c = _build_zero_seed_db()
    c.execute(
        "INSERT INTO gaji_mingguan_header(kode, minggu_ke, tgl_mulai, tgl_akhir, tanggal, status, branch_id) VALUES "
        f"('ZGM-A1', 'M1', '2026-10-01', '2026-10-07', '2026-10-07', 'Posted', {BRANCH_ALPHA}), "
        f"('ZGM-B2', 'M1', '2026-10-01', '2026-10-07', '2026-10-07', 'Posted', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO gaji_mingguan_lines(header_kode, id, employee_kode, total_insentif, bbm_parkir, total_lembur, branch_id) VALUES "
        f"('ZGM-A1', 1, 'EMP-A1', 1000000, 200000, 300000, {BRANCH_ALPHA}), "
        f"('ZGM-B2', 1, 'EMP-B2', 4000000, 500000, 600000, {BRANCH_BETA})"
    )

    _set_branch(c, BRANCH_ALPHA)
    assert [r["kode"] for r in GajiMingguanRepository.get_headers(c)] == ["ZGM-A1"]
    assert len(GajiMingguanRepository.get_lines(c, "ZGM-A1")) == 1
    assert GajiMingguanRepository.get_lines(c, "ZGM-B2") == []
    assert GajiMingguanRepository.get_header_by_kode(c, "ZGM-A1")["kode"] == "ZGM-A1"
    assert GajiMingguanRepository.get_header_by_kode(c, "ZGM-B2") is None
    assert [r["kode"] for r in GajiMingguanRepository.get_consolidatable_headers(c)] == ["ZGM-A1"]
    assert GajiMingguanRepository.get_bruto_by_employee_for_headers(c, ["ZGM-A1", "ZGM-B2"]) == {
        "EMP-A1": 1500000
    }

    monkeypatch.setattr(gm_repo_mod, "get_current_branch_id", lambda conn: 0)
    assert GajiMingguanRepository.get_consolidatable_headers(c) == []
    monkeypatch.undo()

    GajiMingguanRepository.void_header(c, "ZGM-B2")
    GajiMingguanRepository.void_header(c, "ZGM-A1")
    assert c.execute("SELECT status FROM gaji_mingguan_header WHERE kode='ZGM-B2'").fetchone()["status"] == "Posted"
    assert c.execute("SELECT status FROM gaji_mingguan_header WHERE kode='ZGM-A1'").fetchone()["status"] == "Void"


def test_kasbon_service_non_head_bank_and_draft_conflict():
    c = _build_zero_seed_db()
    c.execute(
        "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) VALUES "
        f"('BS-A1', 10, '2026-10-10', 'Mutasi Alpha', 500000, 'DB', 1000000, 'STAGING', '2026-10', {BRANCH_ALPHA}), "
        f"('BS-B2', 20, '2026-10-10', 'Mutasi Beta', 500000, 'DB', 1000000, 'STAGING', '2026-10', {BRANCH_BETA})"
    )

    _set_branch(c, BRANCH_ALPHA)
    stmt = KasbonService._validate_staging_db_statement(c, "BS-A1")
    assert stmt["index_id"] == "BS-A1"
    assert stmt["bank_account_kode"] == "BNK-A1"
    assert stmt["coa_kode"] == "8102001"

    with pytest.raises(HTTPException) as exc_other_bs:
        KasbonService._validate_staging_db_statement(c, "BS-B2")
    assert exc_other_bs.value.status_code == 404

    c.execute(
        "INSERT INTO journal_header(kode, tanggal, modul, source_type, source_kode, is_void, branch_id) VALUES "
        f"('ZJN-B2', '2026-10-10', 'KASBON', 'kasbon', 'ZKS-2610-099', 0, {BRANCH_BETA})"
    )
    KasbonService._assert_no_draft_journal_conflict(c, "ZKS-2610-099", allow_voided_source=False)

    c.execute(
        "INSERT INTO journal_header(kode, tanggal, modul, source_type, source_kode, is_void, branch_id) VALUES "
        f"('ZJN-A1', '2026-10-10', 'KASBON', 'kasbon', 'ZKS-2610-088', 0, {BRANCH_ALPHA})"
    )
    with pytest.raises(HTTPException) as exc_jnl:
        KasbonService._assert_no_draft_journal_conflict(c, "ZKS-2610-088", allow_voided_source=False)
    assert exc_jnl.value.status_code == 409


def test_kasbon_service_cross_branch_guards_and_cost_center():
    c = _build_zero_seed_db()
    _set_branch(c, BRANCH_ALPHA)

    # 1. post_kasbon & put_kasbon reject cross-branch cost_center with HTTP 400
    bad_cc_body = SimpleNamespace(
        nominal=Decimal("1000"),
        tanggal="2026-10-10",
        tipe="KARYAWAN",
        cost_center="PRJ-X202",
        payment_method_kode="TUNAI",
        bank_account_kode=None,
        sumber_dana_kode=None,
        ref_bank_index=None,
        is_direct_disburse=False,
        worker_kode=None,
        employee_kode="EMP-A1",
        vendor_kode=None,
        nama_penerima="Pegawai Alpha",
        keterangan="Uji proyek cabang lain",
        jatuh_tempo="",
    )
    with pytest.raises(HTTPException) as exc_post_cc:
        KasbonService.post_kasbon(c, bad_cc_body)
    assert exc_post_cc.value.status_code == 400

    ok_cc_body = SimpleNamespace(**{**bad_cc_body.__dict__, "cost_center": "PRJ-X101"})
    created = KasbonService.post_kasbon(c, ok_cc_body)
    assert created["status"] == "DRAFT"

    with pytest.raises(HTTPException) as exc_put_cc:
        KasbonService.put_kasbon(c, created["kode"], bad_cc_body)
    assert exc_put_cc.value.status_code == 400

    # 2. post_pelunasan, post_pelunasan_reimb, del_kasbon reject cross-branch kasbon with HTTP 403
    c.execute(
        "INSERT INTO kasbon(kode, tanggal, tipe, employee_kode, nominal, status, branch_id, is_active) VALUES "
        f"('ZKS-2610-901', '2026-10-10', 'KARYAWAN', 'EMP-B2', 500000, 'POSTED', {BRANCH_BETA}, 1)"
    )
    with pytest.raises(HTTPException) as exc_pel:
        KasbonService.post_pelunasan(
            c,
            SimpleNamespace(
                kasbon_kode="ZKS-2610-901",
                tanggal="2026-10-12",
                nominal=Decimal("1000"),
                payment_method_kode="TUNAI",
                bank_account_kode=None,
                sumber_dana_kode=None,
                keterangan="",
            ),
        )
    assert exc_pel.value.status_code == 403

    with pytest.raises(HTTPException) as exc_reimb:
        KasbonService.post_pelunasan_reimb(
            c,
            SimpleNamespace(
                kasbon_kode="ZKS-2610-901",
                tanggal="2026-10-12",
                nominal=Decimal("1000"),
                coa_beban="8501001",
                keterangan="",
            ),
        )
    assert exc_reimb.value.status_code == 403

    with pytest.raises(HTTPException) as exc_del:
        KasbonService.del_kasbon(c, "ZKS-2610-901")
    assert exc_del.value.status_code == 403


def test_purchase_api_ap_branch_and_ref_module_isolation(monkeypatch):
    c = _build_zero_seed_db()
    _set_branch(c, BRANCH_ALPHA)

    c.execute(
        "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total, status, journal_kode, branch_id) VALUES "
        f"('ZPI-A1', '2026-10-10', 'VND-A1', 1000000, 'OUTSTANDING', 'ZJN-INV-A1', {BRANCH_ALPHA}), "
        f"('ZPI-A2', '2026-10-10', 'VND-A1', 1000000, 'OUTSTANDING', 'ZJN-INV-A2', {BRANCH_ALPHA})"
    )
    # Valid payment in Alpha (300000 sen = 3000.00), DRAFT in Alpha (400000 sen), Cross-branch POSTED in Beta (800000 sen)
    c.execute(
        "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) VALUES "
        f"('ZPO-A1', '2026-10-11', 'VND-A1', 'TUNAI', 300000, 'POSTED', {BRANCH_ALPHA}), "
        f"('ZPO-DFT', '2026-10-11', 'VND-A1', 'TUNAI', 400000, 'DRAFT', {BRANCH_ALPHA}), "
        f"('ZPO-B2', '2026-10-11', 'VND-A1', 'TUNAI', 800000, 'POSTED', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) VALUES "
        f"('ZPO-A1', 1, 'ZPI-A1', 300000, {BRANCH_ALPHA}), "
        f"('ZPO-DFT', 1, 'ZPI-A1', 400000, {BRANCH_ALPHA}), "
        f"('ZPO-B2', 1, 'ZPI-A1', 800000, {BRANCH_BETA})"
    )
    # Bank statement collision: same ref_kode in different ref_module & different branch
    c.execute(
        "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, ref_module, ref_kode, status, periode, posted_at, branch_id) VALUES "
        f"('BS-AP-1', 10, '2026-10-11', 'Pay Alpha', 300000, 'DB', 700000, 'payment_out_header', 'ZPO-A1', 'POSTED', '2026-10', '2026-10-11', {BRANCH_ALPHA}), "
        f"('BS-KASBON-SAME-KODE', 10, '2026-10-11', 'Kasbon Same Kode', 300000, 'DB', 400000, 'kasbon', 'ZPO-A1', 'POSTED', '2026-10', '2026-10-11', {BRANCH_ALPHA}), "
        f"('BS-BETA-SAME-KODE', 20, '2026-10-11', 'Beta Same Kode', 300000, 'DB', 700000, 'payment_out_header', 'ZPO-A1', 'POSTED', '2026-10', '2026-10-11', {BRANCH_BETA}), "
        f"('BS-INV-OTHER-MOD', 10, '2026-10-11', 'Kasbon Ref Inv', 100000, 'DB', 300000, 'kasbon', 'ZPI-A2', 'POSTED', '2026-10', '2026-10-11', {BRANCH_ALPHA}), "
        f"('BS-INV-OTHER-BRANCH', 20, '2026-10-11', 'Beta Ref Inv', 100000, 'DB', 600000, 'purchase_invoices', 'ZPI-A2', 'POSTED', '2026-10', '2026-10-11', {BRANCH_BETA})"
    )

    purchase_api._update_invoice_status(c, "ZPI-A1")
    assert c.execute("SELECT status FROM purchase_invoices WHERE kode='ZPI-A1'").fetchone()["status"] == "PARTIAL"

    @contextmanager
    def _fake_db():
        yield c

    monkeypatch.setattr(purchase_api, "db", _fake_db)

    invs = purchase_api.get_invoices(status="PARTIAL")
    assert len(invs) == 1
    assert invs[0]["kode"] == "ZPI-A1"
    assert invs[0]["total_paid"] == Decimal("3000.00")
    assert invs[0]["sisa_hutang"] == Decimal("7000.00")

    detail = purchase_api.get_invoice("ZPI-A1")
    assert len(detail["payments"]) == 1
    assert detail["payments"][0]["kode"] == "ZPO-A1"
    assert detail["payments"][0]["bank_index"] == "BS-AP-1"
    assert detail["total_paid"] == Decimal("3000.00")
    assert detail["sisa_hutang"] == Decimal("7000.00")

    # ZPI-A2 has cross-branch payment_out_header + other-module & other-branch bank_statements; must NOT block void
    c.execute(
        "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) VALUES "
        f"('ZPO-B2-A2', '2026-10-11', 'VND-A1', 'TUNAI', 100000, 'POSTED', {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) VALUES "
        f"('ZPO-B2-A2', 1, 'ZPI-A2', 100000, {BRANCH_BETA})"
    )
    c.execute(
        "INSERT INTO journal_header(kode, tanggal, modul, branch_id, is_void) VALUES "
        f"('ZJN-INV-A2', '2026-10-10', 'PURCHASE', {BRANCH_ALPHA}, 0)"
    )
    c.execute(
        "INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES "
        f"('ZJN-INV-A2', 1, '8501001', 1000000, 0, {BRANCH_ALPHA}), "
        f"('ZJN-INV-A2', 2, '8201001', 0, 1000000, {BRANCH_ALPHA})"
    )
    res_void = purchase_api.void_purchase_invoice("ZPI-A2", user={"username": "tester"})
    assert res_void == {"ok": True}
    assert c.execute("SELECT status FROM purchase_invoices WHERE kode='ZPI-A2'").fetchone()["status"] == "VOID"

    # Invoice with POSTED bank_statement on own branch & ref_module IN ('purchase_invoices', 'journal') MUST still be blocked
    c.execute(
        "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total, status, journal_kode, branch_id) VALUES "
        f"('ZPI-A3', '2026-10-10', 'VND-A1', 500000, 'OUTSTANDING', 'ZJN-INV-A3', {BRANCH_ALPHA})"
    )
    c.execute(
        "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, ref_module, ref_kode, status, periode, posted_at, branch_id) VALUES "
        f"('BS-INV-OWN', 10, '2026-10-11', 'Direct Match', 500000, 'DB', 100000, 'journal', 'ZJN-INV-A3', 'POSTED', '2026-10', '2026-10-11', {BRANCH_ALPHA})"
    )
    with pytest.raises(HTTPException) as exc_void_own:
        purchase_api.void_purchase_invoice("ZPI-A3", user={"username": "tester"})
    assert exc_void_own.value.status_code == 400
