import inspect
import shutil
import sqlite3
from decimal import Decimal

import pytest

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.po_match_service import get_variance_report
from core.settings_hygiene import _table_exists, audit_settings_hygiene
from migrations.runner import _create_database, _seed_data
from payroll.repositories.employee_repo import EmployeeRepository
from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
from payroll.repositories.worker_repo import WorkerRepository
from payroll.routes.payroll_api_router import EmployeeBody, GajiBody, GajiLine, UpahBody, UpahLine, WorkerBody
from payroll.services.employee_service import EmployeeService
from payroll.services.gaji_service import GajiService
from payroll.services.upah_service import UpahService
from payroll.services.worker_service import WorkerService
from routes.contractor_billing_api import (
    ContractorBillingCreate,
    VoidContractorBillingBody,
    create_contractor_billing,
    delete_contractor_billing_draft,
    get_project_billing_context,
    list_contractor_billings,
    post_contractor_billing,
    update_contractor_billing_draft,
    void_contractor_billing,
)


TEST_USER = {"username": "auditor_t13", "role": "admin"}


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10001, 'PST', 'Kantor Pusat Test', 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10002, 'CBG', 'Cabang Test', 1)"
    )
    adapter.execute("UPDATE users SET branch_id = 10001 WHERE id = 1")

    cats = [
        ("ASSET", "Aset", "D", "BS", 1),
        ("LIABILITY", "Kewajiban", "K", "BS", 2),
        ("REVENUE", "Pendapatan", "K", "PL", 3),
        ("COGS", "Beban Pokok", "D", "PL", 4),
        ("EXPENSE", "Beban Operasional", "D", "PL", 5),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 10001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {
        r["kode"]: r["id"]
        for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()
    }

    coas = [
        ("1101", "Kas Kecil Operasional", cat_ids["ASSET"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1102", "Kas Utama Pusat", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1110", "Bank Operasional", cat_ids["ASSET"], "ROLE_BANK_ACCOUNT"),
        ("1120", "Piutang Usaha", cat_ids["ASSET"], "ROLE_RECEIVABLE_TRADE"),
        ("1125", "Piutang Retensi", cat_ids["ASSET"], "ROLE_RECEIVABLE_RETENTION"),
        ("2101", "Hutang Dagang", cat_ids["LIABILITY"], "ROLE_PAYABLE_TRADE"),
        ("2105", "Uang Muka Pelanggan", cat_ids["LIABILITY"], "ROLE_CUSTOMER_DP"),
        ("2110", "Hutang Gaji Karyawan", cat_ids["LIABILITY"], "ROLE_PAYABLE_SALARY"),
        ("2115", "Hutang Upah Tukang", cat_ids["LIABILITY"], "ROLE_PAYABLE_WAGE"),
        ("4101", "Pendapatan Proyek Konstruksi", cat_ids["REVENUE"], "ROLE_REVENUE_MAIN"),
        ("5101", "HPP Jasa Proyek", cat_ids["COGS"], "ROLE_COGS"),
        ("6101", "Beban Gaji Karyawan", cat_ids["EXPENSE"], "ROLE_EXPENSE_SALARY"),
        ("6102", "Beban Upah Langsung", cat_ids["EXPENSE"], "ROLE_EXPENSE_WAGE"),
        ("6103", "Beban Operasional Lapangan", cat_ids["EXPENSE"], "ROLE_EXPENSE_OPERATIONAL"),
    ]
    for kode, nama, cat_id, anchor_1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cat_id, anchor_1),
        )

    settings_updates = {
        "current_branch_id": "10001",
        "head_branch_id": "10001",
        "status_pkp": "0",
        "status_pemotong_pph21": "0",
        "inv_enabled": "0",
        "npwp_vendor_required": "0",
        "npwp_customer_required": "0",
        "akun_kas_kecil": "1101",
        "akun_kas": "1102",
        "akun_piutang": "1120",
        "akun_piutang_retensi": "1125",
        "akun_hutang": "2101",
        "akun_uang_muka_customer": "2105",
        "akun_hutang_gaji_employee": "2110",
        "akun_hutang_upah_tk": "2115",
        "akun_gaji": "6101",
        "akun_tk_langsung": "6102",
        "akun_tk_borongan": "6102",
        "akun_kasbon_employee": "1101",
        "akun_kasbon_tk": "1101",
        "akun_potongan_lain": "6103",
        "akun_potongan_lain_tk": "6103",
        "akun_pendapatan_proyek": "4101",
        "akun_pendapatan_utama": "4101",
        "inv_coa_hpp": "5101",
        "ppn_rate": "11",
    }
    for k, v in settings_updates.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'PST' WHERE is_active = 1")

    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-01', 'Bank Test Pusat', '111222333', 'PT Test', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-02', 'Bank Test Cabang', '444555666', 'PT Test Cabang', '1110', 1, 10002)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
        "VALUES ('SD-BNK-01', 'Bank Test Pusat - 111222333', 'BANK', '1110', 'BNK-01', 1, 10001)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, npwp, is_active, branch_id) "
        "VALUES ('CUST-T13', 'Klien Proyek T13', '0123456789012345', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, npwp, is_pkp, is_active, branch_id) "
        "VALUES ('VND-T13', 'Vendor Jasa T13', '0123456789012345', 0, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, tgl_mulai, tgl_selesai, nilai_kontrak, customer_kode, anchor_1, branch_id) "
        "VALUES ('CC-T13', 'Proyek Test T13', 'Aktif', 1, '2026-02-01', '2026-11-30', 10000000000, 'CUST-T13', '4101', 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, tgl_mulai, tgl_selesai, nilai_kontrak, customer_kode, anchor_1, branch_id) "
        "VALUES ('CC-T13-EMPTY', 'Proyek Tanpa Periode', 'Aktif', 1, '', '', 5000000000, 'CUST-T13', '4101', 10001)"
    )

    satuan_id = adapter.execute("SELECT id FROM rab_satuan LIMIT 1").fetchone()["id"]
    adapter.execute(
        "INSERT OR IGNORE INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) "
        "VALUES ('PRJ-RAB-T13', 'Proyek RAB T13', 'CC-T13', 'ACTIVE', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-T13-APP', 'PRJ-RAB-T13', 1, 'V1 Approved', 'APPROVED', 1, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_fase(kode, version_kode, nama, urutan, created_by, branch_id) "
        "VALUES ('FASE-T13', 'VER-T13-APP', 'Struktur', 1, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_kelompok(kode, fase_kode, nama, urutan, is_active, created_by, branch_id) "
        "VALUES ('KEL-T13', 'FASE-T13', 'Pekerjaan Pondasi', 1, 1, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_item(kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, total_harga, created_by, branch_id) "
        "VALUES ('ITEM-T13', 'KEL-T13', 'Galian & Cor', ?, 1, 100000000, 100000000, 1, 10001)",
        (satuan_id,),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_komponen(kode, item_kode, tipe, uraian, satuan_id, koefisien, harga_satuan, total, created_by, branch_id) "
        "VALUES ('KOMP-T13-1', 'ITEM-T13', 'JASA', 'Upah & Jasa Pondasi', ?, 1, 100000000, 100000000, 1, 10001)",
        (satuan_id,),
    )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t13_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_run.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


# ── 1. F-66: Contractor Billing Periode Proyek & Isolasi Plafon/Termin ────────

def test_f66_project_context_returns_tanggal_mulai_and_selesai():
    res = get_project_billing_context("CC-T13", user=TEST_USER)
    assert res["project"]["tanggal_mulai"] == "2026-02-01"
    assert res["project"]["tanggal_selesai"] == "2026-11-30"

    res_empty = get_project_billing_context("CC-T13-EMPTY", user=TEST_USER)
    assert res_empty["project"]["tanggal_mulai"] == ""
    assert res_empty["project"]["tanggal_selesai"] == ""


def test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch():
    # Cabang lain (10002) memiliki kwitansi POSTED 90% dan DRAFT 5% pada cost_center sama
    with db() as c:
        c.execute(
            "INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, termin_ke, bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES ('KWT-CBG-001', '2026-11-01', 'CC-T13', 'CUST-T13', 'TERMIN', 1, 9000000000, 9000000000, 9000000000, 9000000000, 'POSTED', 10002)"
        )
        c.execute(
            "INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, termin_ke, bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES ('DFT-CBG-002', '2026-11-02', 'CC-T13', 'CUST-T13', 'TERMIN', 2, 500000000, 500000000, 500000000, 500000000, 'DRAFT', 10002)"
        )

    # Cabang aktif (10001) membuat draft 60% -> wajib berhasil & termin_ke dimulai dari 1
    d1 = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-11-05",
            project_kode="CC-T13",
            progres_persen=60.0,
            retention_enabled=False,
            retention_persen=0.0,
        ),
        user=TEST_USER,
    )
    assert d1["billing_status"] == "DRAFT"

    with db() as c:
        row_d1 = c.execute("SELECT termin_ke, branch_id FROM kwitansi WHERE kode = ?", (d1["kode"],)).fetchone()
        assert row_d1["termin_ke"] == 1
        assert row_d1["branch_id"] == 10001

    # Update draft menjadi 70% -> wajib berhasil (tidak terblokir plafon cabang 10002)
    u1 = update_contractor_billing_draft(
        d1["kode"],
        ContractorBillingCreate(
            tanggal="2026-11-05",
            project_kode="CC-T13",
            progres_persen=70.0,
            retention_enabled=False,
            retention_persen=0.0,
        ),
        user=TEST_USER,
    )
    assert u1["progres_persen"] == 70.0

    # Tambah draft kedua 40% di cabang 10001 (70% + 40% = 110% > 100%) -> wajib ditolak 400
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_over:
        create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-11-06",
                project_kode="CC-T13",
                progres_persen=40.0,
                retention_enabled=False,
                retention_persen=0.0,
            ),
            user=TEST_USER,
        )
    assert exc_over.value.status_code == 400

    # Draft kedua 30% (70% + 30% = 100%) -> berhasil dan termin_ke = 2
    d2 = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-11-06",
            project_kode="CC-T13",
            progres_persen=30.0,
            retention_enabled=False,
            retention_persen=0.0,
        ),
        user=TEST_USER,
    )
    with db() as c:
        row_d2 = c.execute("SELECT termin_ke FROM kwitansi WHERE kode = ?", (d2["kode"],)).fetchone()
        assert row_d2["termin_ke"] == 2

    # Post d1 lalu void d1 -> termin baru tetap menaikkan termin_ke (tidak duplikat), plafon d1 kembali bebas
    p1 = post_contractor_billing(d1["kode"], user=TEST_USER)
    void_contractor_billing(p1["kode"], VoidContractorBillingBody(alasan="Revisi termin 1", tanggal_void="2026-11-07"), user=TEST_USER)

    d3 = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-11-08",
            project_kode="CC-T13",
            progres_persen=50.0,
            retention_enabled=False,
            retention_persen=0.0,
        ),
        user=TEST_USER,
    )
    with db() as c:
        row_d3 = c.execute("SELECT termin_ke FROM kwitansi WHERE kode = ?", (d3["kode"],)).fetchone()
        assert row_d3["termin_ke"] == 3


# ── 2. F-69 Bagian 2: Isolasi branch_id pada Void/Delete/List Kwitansi ────────

def test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch():
    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-11-10",
            project_kode="CC-T13",
            progres_persen=25.0,
            retention_enabled=False,
            retention_persen=0.0,
        ),
        user=TEST_USER,
    )
    posted = post_contractor_billing(draft["kode"], user=TEST_USER)
    kwt_kode = posted["kode"]

    # Sisipkan data bertautan pada cabang lain (10002) dengan nomor/referensi sama
    with db() as c:
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, ref_module, ref_kode, status, periode, posted_at, branch_id) "
            "VALUES ('BS-CBG-1', 2, '2026-11-10', 'Mutasi Cabang Lain', 100000, 'CR', 100000, 'SAL', ?, 'POSTED', '2026-11', '2026-11-10 10:00:00', 10002)",
            (kwt_kode,),
        )
        c.execute(
            "INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, nominal_total, status, branch_id) "
            "VALUES ('PAY-CBG-1', '2026-11-10', 'CUST-T13', 'TRANSFER', 'BNK-02', 100000, 'POSTED', 10002)"
        )
        c.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, link_01, nominal_alokasi, branch_id) "
            "VALUES ('PAY-CBG-1', 1, NULL, ?, 100000, 10002)",
            (kwt_kode,),
        )
        c.execute(
            "INSERT INTO tax_ledger_entries(no_dokumen, modul_sumber, partner_kode, dpp_sen, tarif_bps, tax_nominal_sen, tax_jenis_kode, branch_id) "
            "VALUES (?, 'contractor_billing', 'CUST-T13', 2500000000, 1100, 275000000, 'PPN', 10002)",
            (kwt_kode,),
        )

    # list_contractor_billings cabang 10001 tidak boleh menghitung settlement dari cabang 10002
    rows_10001 = list_contractor_billings(only_outstanding=True, user=TEST_USER)
    target_row = next(r for r in rows_10001 if r["kode"] == kwt_kode)
    assert target_row["has_settlement"] is False

    # Void di cabang 10001 tidak boleh terblokir oleh bank_statements / payment_in cabang 10002,
    # dan tidak boleh me-reverse tax_ledger_entries milik cabang 10002
    void_res = void_contractor_billing(
        kwt_kode,
        VoidContractorBillingBody(alasan="Uji void isolasi cabang", tanggal_void="2026-11-11"),
        user=TEST_USER,
    )
    assert void_res["status_billing"] == "VOID"

    with db() as c:
        rev_cnt = c.execute(
            "SELECT COUNT(*) FROM tax_ledger_entries WHERE no_dokumen = ? AND branch_id = 10001",
            (f"REV-{kwt_kode}",),
        ).scalar()
        assert rev_cnt == 0

    # Uji delete_contractor_billing_draft tidak terblokir payment_in cabang 10002
    d_del = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-11-12",
            project_kode="CC-T13",
            progres_persen=10.0,
            retention_enabled=False,
            retention_persen=0.0,
        ),
        user=TEST_USER,
    )
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, link_01, nominal_alokasi, branch_id) "
            "VALUES ('PAY-CBG-1', 2, NULL, ?, 50000, 10002)",
            (d_del["kode"],),
        )
    del_res = delete_contractor_billing_draft(d_del["kode"], user=TEST_USER)
    assert del_res["status"] == "success"


# ── 3. F-67 (2A): PayrollPaymentRepository.list_payments ANSI-SQL ─────────────

def test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates():
    src = inspect.getsource(PayrollPaymentRepository.list_payments)
    assert "GROUP BY" not in src.upper()
    assert "EXISTS" in src.upper()

    with db() as c:
        c.execute(
            "INSERT INTO employees(kode, nama, jabatan, jenis_pegawai, status, is_active, branch_id) "
            "VALUES ('EMP-T13-1', 'Budi Santoso', 'Staf', 'Tetap', 'Aktif', 1, 10001)"
        )
        c.execute(
            "INSERT INTO employees(kode, nama, jabatan, jenis_pegawai, status, is_active, branch_id) "
            "VALUES ('EMP-T13-2', 'Siti Aminah', 'Staf', 'Tetap', 'Aktif', 1, 10001)"
        )
        c.execute(
            "INSERT INTO gaji_header(kode, periode, tanggal, status, branch_id) "
            "VALUES ('GAJ-T13-001', '2026-11', '2026-11-15', 'Posted', 10001)"
        )
        c.execute(
            "INSERT INTO gaji_lines(header_kode, id, employee_kode, gaji_pokok, branch_id) "
            "VALUES ('GAJ-T13-001', 1, 'EMP-T13-1', 300000000, 10001)"
        )
        c.execute(
            "INSERT INTO gaji_lines(header_kode, id, employee_kode, gaji_pokok, branch_id) "
            "VALUES ('GAJ-T13-001', 2, 'EMP-T13-2', 400000000, 10001)"
        )
        c.execute(
            "INSERT INTO payment_out_header(kode, tanggal, payment_method_kode, sumber_dana_kode, nominal_total, status, branch_id) "
            "VALUES ('POUT-PAY-01', '2026-11-16', 'TRANSFER', 'SD-BNK-01', 700000000, 'POSTED', 10001)"
        )
        c.execute(
            "INSERT INTO payroll_payment_lines(header_kode, id, gaji_header_kode, line_id, nominal, branch_id) "
            "VALUES ('POUT-PAY-01', 1, 'GAJ-T13-001', 1, 300000000, 10001)"
        )
        c.execute(
            "INSERT INTO payroll_payment_lines(header_kode, id, gaji_header_kode, line_id, nominal, branch_id) "
            "VALUES ('POUT-PAY-01', 2, 'GAJ-T13-001', 2, 400000000, 10001)"
        )
        # Pembayaran vendor biasa (tanpa payroll_payment_lines) -> wajib tidak muncul
        c.execute(
            "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, sumber_dana_kode, nominal_total, status, branch_id) "
            "VALUES ('POUT-VND-01', '2026-11-16', 'VND-T13', 'TRANSFER', 'SD-BNK-01', 100000000, 'POSTED', 10001)"
        )

        res_10001 = PayrollPaymentRepository.list_payments(c, 10001)
        assert len(res_10001) == 1
        assert res_10001[0]["kode"] == "POUT-PAY-01"
        assert res_10001[0]["sumber_dana_nama"] == "Bank Test Pusat - 111222333"
        assert res_10001[0]["sumber_dana_jenis"] == "BANK"
        assert res_10001[0]["penerima_transfer_nama"] is None  # 2 penerima berbeda

        # Isolasi cabang
        assert PayrollPaymentRepository.list_payments(c, 10002) == []


# ── 4. F-67 (2B): core/settings_hygiene._table_exists Dialect-Aware ───────────

def test_f67_table_exists_sqlite_and_postgresql_dialect():
    with db() as c:
        assert _table_exists(c, "settings") is True
        assert _table_exists(c, "tabel_khayalan_t13") is False
        report = audit_settings_hygiene(c)
        assert report["total_settings"] > 0

    class _FakeCursorResult:
        def __init__(self, found: bool):
            self._found = found

        def fetchone(self):
            return {"?column?": 1} if self._found else None

    class _PostgreSQLAdapter:
        def __init__(self, existing_tables):
            self.existing_tables = existing_tables
            self.calls = []

        def execute(self, sql, params=()):
            self.calls.append((sql, params))
            return _FakeCursorResult(params[0] in self.existing_tables)

    pg = _PostgreSQLAdapter({"settings", "coa"})
    assert _table_exists(pg, "Settings") is True
    assert _table_exists(pg, "missing_tbl") is False
    assert len(pg.calls) == 2
    for sql, params in pg.calls:
        assert "information_schema.tables" in sql
        assert "table_schema = current_schema()" in sql
        assert "sqlite_master" not in sql
        assert params[0] == params[0].lower()


# ── 5. F-67 (2C) & F-69 Bagian 1: get_variance_report PO & Invoice Guards ─────

def test_f67_f69_variance_report_excludes_draft_void_and_cross_branch():
    with db() as c:
        # PO DRAFT (10001) -> TIDAK boleh masuk komitmen
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
            "VALUES ('PO-DRAFT', '2026-11-01', 'VND-T13', 'CC-T13', 50000000, 'DRAFT', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_order_lines(header_kode, id, coa_kode, cost_center, keterangan, qty, harga, rab_komponen_kode) "
            "VALUES ('PO-DRAFT', 1, '5101', 'CC-T13', 'PO Draft', 1, 50000000, 'KOMP-T13-1')"
        )
        # PO VOID (10001) -> TIDAK boleh masuk komitmen
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
            "VALUES ('PO-VOID', '2026-11-02', 'VND-T13', 'CC-T13', 60000000, 'VOID', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_order_lines(header_kode, id, coa_kode, cost_center, keterangan, qty, harga, rab_komponen_kode) "
            "VALUES ('PO-VOID', 1, '5101', 'CC-T13', 'PO Void', 1, 60000000, 'KOMP-T13-1')"
        )
        # PO OUTSTANDING cabang lain (10002) -> TIDAK boleh masuk komitmen
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
            "VALUES ('PO-CBG', '2026-11-03', 'VND-T13', 'CC-T13', 70000000, 'OUTSTANDING', 10002)"
        )
        c.execute(
            "INSERT INTO purchase_order_lines(header_kode, id, coa_kode, cost_center, keterangan, qty, harga, rab_komponen_kode) "
            "VALUES ('PO-CBG', 1, '5101', 'CC-T13', 'PO Cabang Lain', 1, 70000000, 'KOMP-T13-1')"
        )
        # PO OUTSTANDING + PARTIAL (10001) -> WAJIB masuk komitmen (40M + 25M = 65M sen)
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
            "VALUES ('PO-OUT', '2026-11-04', 'VND-T13', 'CC-T13', 40000000, 'OUTSTANDING', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_order_lines(header_kode, id, coa_kode, cost_center, keterangan, qty, harga, rab_komponen_kode) "
            "VALUES ('PO-OUT', 1, '5101', 'CC-T13', 'PO Aktif', 1, 40000000, 'KOMP-T13-1')"
        )
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
            "VALUES ('PO-PART', '2026-11-05', 'VND-T13', 'CC-T13', 25000000, 'PARTIAL', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_order_lines(header_kode, id, coa_kode, cost_center, keterangan, qty, harga, rab_komponen_kode) "
            "VALUES ('PO-PART', 1, '5101', 'CC-T13', 'PO Parsial', 1, 25000000, 'KOMP-T13-1')"
        )

        # Invoice DRAFT (10001), VOID (10001), OUTSTANDING cabang lain (10002) -> TIDAK masuk realisasi
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES ('PI-DRAFT', '2026-11-06', 'VND-T13', 'CC-T13', 15000000, 0, 15000000, 'DRAFT', 1, 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, rab_komponen_kode, branch_id) "
            "VALUES ('PI-DRAFT', 1, '5101', 'CC-T13', 15000000, 'KOMP-T13-1', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES ('PI-VOID', '2026-11-06', 'VND-T13', 'CC-T13', 20000000, 0, 20000000, 'VOID', 1, 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, rab_komponen_kode, branch_id) "
            "VALUES ('PI-VOID', 1, '5101', 'CC-T13', 20000000, 'KOMP-T13-1', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES ('PI-CBG', '2026-11-06', 'VND-T13', 'CC-T13', 30000000, 0, 30000000, 'OUTSTANDING', 1, 10002)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, rab_komponen_kode, branch_id) "
            "VALUES ('PI-CBG', 1, '5101', 'CC-T13', 30000000, 'KOMP-T13-1', 10002)"
        )
        # Invoice OUTSTANDING (10001) -> WAJIB masuk realisasi (35M sen)
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES ('PI-OK', '2026-11-07', 'VND-T13', 'CC-T13', 35000000, 0, 35000000, 'OUTSTANDING', 1, 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, rab_komponen_kode, branch_id) "
            "VALUES ('PI-OK', 1, '5101', 'CC-T13', 35000000, 'KOMP-T13-1', 10001)"
        )

        rep = get_variance_report(c, "PRJ-RAB-T13")

    comp = rep["components"][0]
    assert comp["komitmen_po"] == 65000000
    assert comp["realisasi_invoice"] == 35000000
    assert comp["flag"] == "OK"

    # Tambah PO CLOSED (50M) di cabang 10001 -> komitmen 115M > pagu 100M -> flag RISK
    with db() as c:
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
            "VALUES ('PO-CLOSED', '2026-11-08', 'VND-T13', 'CC-T13', 50000000, 'CLOSED', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_order_lines(header_kode, id, coa_kode, cost_center, keterangan, qty, harga, rab_komponen_kode) "
            "VALUES ('PO-CLOSED', 1, '5101', 'CC-T13', 'PO Closed', 1, 50000000, 'KOMP-T13-1')"
        )
        rep_risk = get_variance_report(c, "PRJ-RAB-T13")

    assert rep_risk["components"][0]["komitmen_po"] == 115000000
    assert rep_risk["components"][0]["flag"] == "RISK"


# ── 6. F-68: branch_id personnel_tax_profiles + Backward Compatibility ────────

def test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing():
    with db() as c:
        emp_res = EmployeeService.post_employee(
            c,
            EmployeeBody(
                kode=None,
                nama="Pegawai Baru T13",
                no_ktp="3201010101900001",
                status_ptkp="TK/0",
                skema_pemotongan="GROSS",
                gaji_pokok=Decimal("5000000"),
                tgl_masuk="2026-11-01",
            ),
        )
        emp_kode = emp_res["kode"]
        ptp_emp = c.execute(
            "SELECT branch_id, status_ptkp FROM personnel_tax_profiles WHERE person_kode = ? AND kat_emp = 'EMPLOYEE'",
            (emp_kode,),
        ).fetchone()
        assert ptp_emp["branch_id"] == 10001
        assert ptp_emp["status_ptkp"] == "TK/0"

        # Update pegawai -> branch_id tetap 10001
        EmployeeService.put_employee(
            c,
            emp_kode,
            EmployeeBody(
                kode=emp_kode,
                nama="Pegawai Baru T13 Rev",
                no_ktp="3201010101900001",
                status_ptkp="K/1",
                skema_pemotongan="NETT",
                gaji_pokok=Decimal("5500000"),
                tgl_masuk="2026-11-01",
            ),
        )
        ptp_emp_upd = c.execute(
            "SELECT branch_id, status_ptkp, skema_pemotongan FROM personnel_tax_profiles WHERE person_kode = ? AND kat_emp = 'EMPLOYEE'",
            (emp_kode,),
        ).fetchone()
        assert ptp_emp_upd["branch_id"] == 10001
        assert ptp_emp_upd["status_ptkp"] == "K/1"
        assert ptp_emp_upd["skema_pemotongan"] == "NETT"

        wrk_res = WorkerService.post_worker(
            c,
            WorkerBody(
                kode=None,
                nama="Tukang Baru T13",
                no_ktp="3201010101900002",
                status_ptkp="K/0",
                skema_pemotongan="GROSS",
                upah_harian=Decimal("200000"),
                tgl_masuk="2026-11-01",
            ),
        )
        wrk_kode = wrk_res["kode"]
        ptp_wrk = c.execute(
            "SELECT branch_id, status_ptkp FROM personnel_tax_profiles WHERE person_kode = ? AND kat_emp = 'WORKER'",
            (wrk_kode,),
        ).fetchone()
        assert ptp_wrk["branch_id"] == 10001
        assert ptp_wrk["status_ptkp"] == "K/0"

        # Backward compatibility & self-healing untuk baris historis branch_id = 0
        c.execute(
            "INSERT INTO employees(kode, nama, jenis_pegawai, status_ptkp, gaji_pokok, status, is_active, branch_id) "
            "VALUES ('EMP-LEG-0', 'Pegawai Legacy Zero', 'Tetap', 'K/2', 400000000, 'Aktif', 1, 10001)"
        )
        c.execute(
            "INSERT INTO personnel_tax_profiles(person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id) "
            "VALUES ('EMP-LEG-0', 'EMPLOYEE', 'NETT', '', 'K/2', '2026-01-01', 1, 0)"
        )
        c.execute(
            "INSERT INTO workers(kode, nama, jenis_pegawai, status_ptkp, upah_harian, status, is_active, branch_id) "
            "VALUES ('WRK-LEG-0', 'Tukang Legacy Zero', 'Harian', 'K/1', 15000000, 'Aktif', 1, 10001)"
        )
        c.execute(
            "INSERT INTO personnel_tax_profiles(person_kode, kat_emp, skema_pemotongan, npwp, status_ptkp, berlaku_mulai, is_active, branch_id) "
            "VALUES ('WRK-LEG-0', 'WORKER', 'NETT', '', 'K/1', '2026-01-01', 1, 0)"
        )
        c.execute(
            "INSERT INTO labor_groups(id, kode, nama, is_active, branch_id) VALUES (10, 'GRP-LEG', 'Tim Legacy', 1, 10001)"
        )
        c.execute(
            "INSERT INTO labor_members(id, group_id, worker_kode, nama, jabatan, is_active, branch_id) "
            "VALUES (10, 10, 'WRK-LEG-0', 'Tukang Legacy Zero', 'Tukang', 1, 10001)"
        )

        all_emps = EmployeeRepository.get_all(c)
        leg_emp = next(e for e in all_emps if e["kode"] == "EMP-LEG-0")
        assert leg_emp["skema_pemotongan"] == "NETT"

        all_wrks = WorkerRepository.get_all(c)
        leg_wrk = next(w for w in all_wrks if w["kode"] == "WRK-LEG-0")
        assert leg_wrk["skema_pemotongan"] == "NETT"
        assert WorkerRepository.get_by_kode(c, "WRK-LEG-0")["skema_pemotongan"] == "NETT"

        gaji_calc = GajiService.calculate_draft_gaji(
            c,
            GajiBody(
                periode="2026-11",
                tanggal="2026-11-18",
                lines=[GajiLine(employee_kode="EMP-LEG-0", hari_kerja=22)],
            ),
        )
        assert len(gaji_calc["lines"]) == 1

        upah_calc = UpahService.calculate_upah(
            c,
            UpahBody(
                tanggal="2026-11-18",
                group_id=10,
                cost_center="CC-T13",
                tgl_mulai="2026-11-11",
                tgl_akhir="2026-11-18",
                lines=[UpahLine(member_id=10, hari_kerja=5)],
            ),
        )
        assert len(upah_calc["lines"]) == 1

        # Self-healing branch_id saat update dilakukan via service/repo
        EmployeeService.put_employee(
            c,
            "EMP-LEG-0",
            EmployeeBody(
                kode="EMP-LEG-0",
                nama="Pegawai Legacy Zero",
                no_ktp="3201010101900003",
                status_ptkp="K/2",
                skema_pemotongan="NETT",
                gaji_pokok=Decimal("4000000"),
                tgl_masuk="2026-01-01",
            ),
        )
        WorkerService.put_worker(
            c,
            "WRK-LEG-0",
            WorkerBody(
                kode="WRK-LEG-0",
                nama="Tukang Legacy Zero",
                no_ktp="3201010101900004",
                status_ptkp="K/1",
                skema_pemotongan="NETT",
                upah_harian=Decimal("150000"),
                tgl_masuk="2026-01-01",
            ),
        )
        healed_emp = c.execute(
            "SELECT branch_id FROM personnel_tax_profiles WHERE person_kode = 'EMP-LEG-0' AND kat_emp = 'EMPLOYEE'"
        ).fetchone()
        healed_wrk = c.execute(
            "SELECT branch_id FROM personnel_tax_profiles WHERE person_kode = 'WRK-LEG-0' AND kat_emp = 'WORKER'"
        ).fetchone()
        assert healed_emp["branch_id"] == 10001
        assert healed_wrk["branch_id"] == 10001
