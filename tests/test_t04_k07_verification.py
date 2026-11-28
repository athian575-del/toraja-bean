import os
import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from core.db_adapter import db, invalidate_schema_cache, _SQLiteAdapter
from migrations.runner import _create_database, _seed_data
from payroll.domain.payroll_orchestrator import calculate_all
from payroll.routes.payroll_api_router import (
    EmployeeBody,
    GajiBody,
    GajiLine,
    GajiMingguanBody,
    GajiMingguanLine,
    UpahBody,
    UpahLine,
    WorkerBody,
)
from payroll.services.employee_service import EmployeeService
from payroll.services.gaji_service import GajiService
from payroll.services.upah_service import UpahService
from payroll.services.worker_service import WorkerService
from routes.inventory_api import (
    StocktakeBody,
    StocktakeLineBody,
    StocktakeVoidBody,
    create_stocktake,
    get_stocktake,
    post_stocktake,
    update_stocktake,
    void_stocktake,
)
from routes.payroll_tax_report_api import _fetch_tax_report_data
from routes.petty_cash_api import (
    PettyCashLineModel,
    PettyCashPertjwbBody,
    _petty_cash_expense_context,
    get_settlement_drafts,
    pertanggungjawaban,
)
from routes.report_pdf_api import _stocktake_worksheet_context


TEST_USER = {"username": "auditor_t04", "role": "admin"}


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    # Activate Pusat node (10001) + cost center + base COA categories/accounts + inventory + RAB + petty cash
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10001, "PST", "Kantor Pusat Test", 1),
    )
    adapter.execute(
        "UPDATE users SET branch_id = 10001 WHERE id = 1",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES (?, ?, ?, ?, ?)",
        ("CC-PROYEK-A", "Proyek A", "Aktif", 1, 10001),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES (?, ?, ?, ?, ?)",
        ("CC-PROYEK-B", "Proyek B", "Aktif", 1, 10001),
    )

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
        ("1101", "Kas Kecil Operasional", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1102", "Kas Utama Pusat", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1131", "Kasbon Karyawan", cat_ids["ASSET"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1132", "Kasbon Tenaga Kerja", cat_ids["ASSET"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1140", "Persediaan Bahan Baku", cat_ids["ASSET"], None),
        ("2101", "Hutang Gaji Karyawan", cat_ids["LIABILITY"], None),
        ("2102", "Hutang Upah Lapangan", cat_ids["LIABILITY"], None),
        ("2111", "Hutang BPJS Kesehatan", cat_ids["LIABILITY"], None),
        ("2112", "Hutang BPJS TK", cat_ids["LIABILITY"], None),
        ("2113", "Hutang BPJS TK JHT", cat_ids["LIABILITY"], None),
        ("2114", "Hutang BPJS TK JP", cat_ids["LIABILITY"], None),
        ("2115", "Hutang BPJS TK JKK", cat_ids["LIABILITY"], None),
        ("2116", "Hutang BPJS TK JKM", cat_ids["LIABILITY"], None),
        ("2120", "Hutang PPh 21", cat_ids["LIABILITY"], None),
        ("4101", "Pendapatan Lain-Lain", cat_ids["REVENUE"], None),
        ("5101", "HPP Persediaan", cat_ids["COGS"], "ROLE_COGS"),
        ("6101", "Beban Gaji Kantor", cat_ids["EXPENSE"], None),
        ("6102", "Beban Upah Lapangan", cat_ids["EXPENSE"], None),
        ("6103", "Beban Operasional Kas Kecil", cat_ids["EXPENSE"], None),
        ("6104", "Beban BPJS Kesehatan", cat_ids["EXPENSE"], None),
        ("6105", "Beban BPJS TK", cat_ids["EXPENSE"], None),
        ("6106", "Beban Selisih Persediaan", cat_ids["EXPENSE"], None),
        ("6107", "Beban PPh 21", cat_ids["EXPENSE"], None),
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
        "status_pemotong_pph21": "0",
        "akun_kas_kecil": "1101",
        "akun_kas": "1102",
        "inv_coa_persediaan": "1140",
        "inv_coa_hpp": "5101",
        "akun_beban_selisih_persediaan": "6106",
        "akun_pendapatan_lain": "4101",
        "akun_gaji": "6101",
        "akun_hutang_gaji_employee": "2101",
        "akun_kasbon_employee": "1131",
        "akun_tk_langsung": "6102",
        "akun_hutang_upah_tk": "2102",
        "akun_kasbon_tk": "1132",
        "akun_pph21": "2120",
        "akun_beban_pph21": "6107",
        "akun_hutang_bpjs_kes": "2111",
        "akun_beban_bpjs_kes": "6104",
        "akun_hutang_bpjs_tk": "2112",
        "akun_beban_bpjs_tk": "6105",
        "akun_hutang_bpjs_tk_jht": "2113",
        "akun_hutang_bpjs_tk_jp": "2114",
        "akun_hutang_bpjs_tk_jkk": "2115",
        "akun_hutang_bpjs_tk_jkm": "2116",
        "akun_beban_bpjs_tk_jht": "6105",
        "akun_beban_bpjs_tk_jp": "6105",
        "akun_beban_bpjs_tk_jkk": "6105",
        "akun_beban_bpjs_tk_jkm": "6105",
    }
    for k, v in settings_updates.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    # Configure non-default branch prefixes in numbering_rules so validate_prefix_is_configured passes
    adapter.execute(
        "UPDATE numbering_rules SET prefix = prefix || 'PST' WHERE is_active = 1",
    )

    # Inventory master & initial stock for Stocktake (T4b)
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_UTAMA', 1, 10001)",
        ("GDG-01", "Gudang Utama 01"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_PROYEK', 1, 10001)",
        ("GDG-02", "Gudang Proyek 02"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) "
        "VALUES (?, ?, '1140', '5101', 1, 10001)",
        ("CAT-MAT", "Material Konstruksi"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES (?, ?, 'FISIK', 'CAT-MAT', 'SAK', 5000000, 1, 10001)",
        ("ITM-SEMEN", "Semen Portland"),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_stock_balances(inv_item_kode, location_kode, branch_id, stok_qty, stok_booking) "
        "VALUES ('ITM-SEMEN', 'GDG-01', 10001, 10.0, 0.0)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_valuation_balances(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
        "VALUES ('ITM-SEMEN', 10001, 10.0, 50000000)",
    )

    # Payroll base labor group
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups(id, kode, nama, is_active, branch_id) VALUES (1, 'GRP-01', 'Tim Lapangan A', 1, 10001)",
    )

    # Base employee for Petty Cash holder
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, jenis_pegawai, status_ptkp, status, is_active, branch_id) "
        "VALUES ('EMP-PC-01', 'Pemegang Kas Kecil', 'Admin', 'Tetap', NULL, 'Aktif', 1, 10001)",
    )
    # Seed open Petty Cash KELUAR voucher for T4a
    adapter.execute(
        "INSERT OR IGNORE INTO petty_cash(index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, keterangan, status, is_void, is_active, branch_id) "
        "VALUES ('PC-OUT-001', '2026-11-01', 'KELUAR', 'EMP-PC-01', 'EMP-PC-01', 100000000, 'Dana Operasional', 'OUTSTANDING', 0, 1, 10001)",
    )

    # Seed RAB hierarchy: APPROVED on CC-PROYEK-A, DRAFT on CC-PROYEK-A, APPROVED on CC-PROYEK-B
    satuan_id = adapter.execute("SELECT id FROM rab_satuan LIMIT 1").fetchone()["id"]
    adapter.execute(
        "INSERT OR IGNORE INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) "
        "VALUES ('PRJ-A', 'Proyek A', 'CC-PROYEK-A', 'ACTIVE', 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) "
        "VALUES ('PRJ-B', 'Proyek B', 'CC-PROYEK-B', 'ACTIVE', 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-A-APP', 'PRJ-A', 1, 'V1 Approved', 'APPROVED', 1, 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-A-DRF', 'PRJ-A', 2, 'V2 Draft', 'DRAFT', 1, 1, 10001)",
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-B-APP', 'PRJ-B', 1, 'V1 Approved B', 'APPROVED', 1, 1, 10001)",
    )
    for ver_suffix in ("A-APP", "A-DRF", "B-APP"):
        ver_kode = f"VER-{ver_suffix}"
        fase_kode = f"FASE-{ver_suffix}"
        kel_kode = f"KEL-{ver_suffix}"
        item_kode = f"ITEM-{ver_suffix}"
        komp_kode = f"KOMP-{ver_suffix}"
        adapter.execute(
            "INSERT OR IGNORE INTO rab_fase(kode, version_kode, nama, urutan, created_by, branch_id) "
            "VALUES (?, ?, 'Persiapan', 1, 1, 10001)",
            (fase_kode, ver_kode),
        )
        adapter.execute(
            "INSERT OR IGNORE INTO rab_kelompok(kode, fase_kode, nama, urutan, is_active, created_by, branch_id) "
            "VALUES (?, ?, 'Kelompok 1', 1, 1, 1, 10001)",
            (kel_kode, fase_kode),
        )
        adapter.execute(
            "INSERT OR IGNORE INTO rab_item(kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, total_harga, created_by, branch_id) "
            "VALUES (?, ?, 'Pekerjaan Persiapan', ?, 1, 100000, 100000, 1, 10001)",
            (item_kode, kel_kode, satuan_id),
        )
        adapter.execute(
            "INSERT OR IGNORE INTO rab_komponen(kode, item_kode, tipe, uraian, satuan_id, koefisien, harga_satuan, total, created_by, branch_id) "
            "VALUES (?, ?, 'BAHAN', 'Komponen Bahan', ?, 1, 100000, 100000, 1, 10001)",
            (komp_kode, item_kode, satuan_id),
        )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t04_k07_template")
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


def _set_settings(**pairs):
    with db() as c:
        for k, v in pairs.items():
            c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))


def _create_emp_and_get_gaji_line(nama="Pegawai Test", ptkp=None, kes=0, tk=0, jkk="4", gp=Decimal("5000000")):
    with db() as c:
        res = EmployeeService.post_employee(
            c,
            EmployeeBody(
                kode=None,
                nama=nama,
                no_ktp="3201010101900001",
                jenis_pegawai="Tetap",
                tgl_masuk="2026-01-01",
                status_ptkp=ptkp,
                gaji_pokok=gp,
                ikut_bpjs_kes=kes,
                ikut_bpjs_tk=tk,
                kelas_risiko_jkk=jkk,
            ),
        )
        emp_kode = res["kode"]
    return emp_kode, GajiBody(
        periode="2026-11",
        tanggal="2026-11-15",
        lines=[GajiLine(employee_kode=emp_kode, gaji_pokok=gp, hari_kerja=22)],
    )


def _create_worker_and_get_upah_line(nama="Tukang Test", ptkp=None, kes=0, tk=0, jkk="4", upah=Decimal("200000")):
    with db() as c:
        res = WorkerService.post_worker(
            c,
            WorkerBody(
                kode=None,
                nama=nama,
                keahlian="Kayu",
                no_ktp="3201010101900002",
                jenis_pegawai="Harian",
                tgl_masuk="2026-01-01",
                status_ptkp=ptkp,
                upah_harian=upah,
                ikut_bpjs_kes=kes,
                ikut_bpjs_tk=tk,
                kelas_risiko_jkk=jkk,
            ),
        )
        wrk_kode = res["kode"]
        c.execute(
            "INSERT INTO labor_members(group_id, worker_kode, nama, jabatan, is_active, branch_id) "
            "VALUES (1, ?, ?, 'Tukang', 1, 10001)",
            (wrk_kode, nama),
        )
        member_id = c.execute("SELECT id FROM labor_members WHERE worker_kode = ?", (wrk_kode,)).scalar()
    return wrk_kode, UpahBody(
        tanggal="2026-11-15",
        group_id=1,
        cost_center="CC-PROYEK-A",
        tgl_mulai="2026-11-08",
        tgl_akhir="2026-11-14",
        lines=[UpahLine(member_id=member_id, hari_kerja=6, upah_harian_default=upah, upah_pokok=upah * 6)],
    )


# ── T1: RELAKSASI PTKP NON-PEMOTONG PPH 21 ───────────────────────────────────

def test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21():
    _set_settings(status_pemotong_pph21="0")

    emp_kode, gaji_body = _create_emp_and_get_gaji_line(nama="Emp Non Pemotong", ptkp="")
    wrk_kode, upah_body = _create_worker_and_get_upah_line(nama="Tukang Non Pemotong", ptkp=None)

    with db() as c:
        # Update also allows blank PTKP
        WorkerService.put_worker(
            c,
            wrk_kode,
            WorkerBody(
                kode=wrk_kode,
                nama="Tukang Non Pemotong Updated",
                keahlian="Kayu",
                no_ktp="3201010101900002",
                jenis_pegawai="Harian",
                tgl_masuk="2026-01-01",
                status_ptkp="   ",
                upah_harian=Decimal("200000"),
            ),
        )
        emp_row = c.execute("SELECT status_ptkp FROM employees WHERE kode = ?", (emp_kode,)).fetchone()
        wrk_row = c.execute("SELECT status_ptkp FROM workers WHERE kode = ?", (wrk_kode,)).fetchone()
        prof_emp = c.execute("SELECT status_ptkp FROM personnel_tax_profiles WHERE person_kode = ?", (emp_kode,)).fetchone()
        prof_wrk = c.execute("SELECT status_ptkp FROM personnel_tax_profiles WHERE person_kode = ?", (wrk_kode,)).fetchone()

        assert emp_row["status_ptkp"] is None
        assert wrk_row["status_ptkp"] is None
        assert prof_emp["status_ptkp"] == "-"
        assert prof_wrk["status_ptkp"] == "-"

        # Direct orchestrator check
        orch = calculate_all(
            c=c,
            source_type="GAJI",
            jenis_pegawai="Tetap",
            person_kode=emp_kode,
            tanggal="2026-11-15",
            kelas_risiko_jkk="4",
            ikut_bpjs_kes=0,
            ikut_bpjs_tk=0,
            status_ptkp="",
            npwp_ada=1,
            hitung_pph21=False,
            bruto_bpjs_sen=0,
            bruto_pph_sen=500000000,
        )
        assert orch["pph21"]["pot_pph21_sen"] == 0
        assert orch["pph21"]["metode_pajak"] == "NON_PEMOTONG"
        assert orch["pph21"]["kategori_ter"] == "-"
        assert orch["pph21"]["rate_kode"] == "NON_PEMOTONG"

    with db() as c:
        calc_g = GajiService.calculate_draft_gaji(c, gaji_body)
        assert Decimal(str(calc_g["lines"][0]["pot_pph21"])) == Decimal("0")
        post_g = GajiService.post_gaji(c, gaji_body, actor="tester")
        snap_g = c.execute(
            "SELECT rate_kode, pot_pph21_sen FROM payroll_pph21_results WHERE source_kode = ?",
            (post_g["id"],),
        ).fetchone()
        assert snap_g["rate_kode"] == "NON_PEMOTONG"
        assert snap_g["pot_pph21_sen"] == 0

    with db() as c:
        calc_u = UpahService.calculate_upah(c, upah_body)
        assert Decimal(str(calc_u["lines"][0]["pot_pph21"])) == Decimal("0")
        post_u = UpahService.post_upah(c, upah_body, actor="tester")
        snap_u = c.execute(
            "SELECT rate_kode, pot_pph21_sen FROM payroll_pph21_results WHERE source_kode = ?",
            (post_u["id"],),
        ).fetchone()
        assert snap_u["rate_kode"] == "NON_PEMOTONG"
        assert snap_u["pot_pph21_sen"] == 0


def test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash():
    _set_settings(status_pemotong_pph21="0")
    _, upah_base = _create_worker_and_get_upah_line(nama="Tukang Borongan ZeroHari", ptkp=None, kes=0, tk=0)
    member_id = upah_base.lines[0].member_id
    upah_zero_days = UpahBody(
        tanggal="2026-11-15",
        group_id=1,
        cost_center="CC-PROYEK-A",
        tgl_mulai="2026-11-08",
        tgl_akhir="2026-11-14",
        lines=[
            UpahLine(
                member_id=member_id,
                hari_kerja=0,
                hari_kerja_aktual=0,
                upah_harian_default=Decimal("0"),
                upah_pokok=Decimal("0"),
                uang_lain=Decimal("150000"),
                uang_lain_ket="Tunjangan/Borongan 0 hari",
            )
        ],
    )

    with db() as c:
        post_res = UpahService.post_upah(c, upah_zero_days, actor="tester")
        assert post_res["ok"] is True
        snap = c.execute(
            "SELECT metode_pajak, rate_kode, pot_pph21_sen, jumlah_hari_pajak "
            "FROM payroll_pph21_results WHERE source_kode = ?",
            (post_res["id"],),
        ).fetchone()
        assert snap["metode_pajak"] == "TER_BULANAN"
        assert snap["rate_kode"] == "NON_PEMOTONG"
        assert snap["pot_pph21_sen"] == 0
        assert snap["jumlah_hari_pajak"] == 0.0


def test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code():
    _set_settings(status_pemotong_pph21="1")

    with db() as c:
        with pytest.raises(HTTPException) as exc_e:
            EmployeeService.post_employee(
                c,
                EmployeeBody(
                    kode="EMP-ERR-01",
                    nama="Karyawan Tanpa PTKP",
                    no_ktp="3201010101900001",
                    jenis_pegawai="Tetap",
                    status_ptkp=None,
                ),
            )
        assert exc_e.value.status_code == 400

        with pytest.raises(HTTPException) as exc_w:
            WorkerService.post_worker(
                c,
                WorkerBody(
                    kode="TKG-ERR-01",
                    nama="Tukang Tanpa PTKP",
                    no_ktp="3201010101900002",
                    status_ptkp="",
                ),
            )
        assert exc_w.value.status_code == 400

        with pytest.raises(HTTPException) as exc_inv:
            EmployeeService.post_employee(
                c,
                EmployeeBody(
                    kode="EMP-INV-01",
                    nama="PTKP Palsu",
                    no_ktp="3201010101900001",
                    jenis_pegawai="Tetap",
                    status_ptkp="XYZ/99",
                ),
            )
        assert exc_inv.value.status_code == 400

        # Valid active PTKP succeeds
        EmployeeService.post_employee(
            c,
            EmployeeBody(
                kode=None,
                nama="Karyawan TK0",
                no_ktp="3201010101900001",
                jenis_pegawai="Tetap",
                tgl_masuk="2026-01-01",
                status_ptkp="TK/0",
                gaji_pokok=Decimal("10000000"),
            ),
        )

    # Toggle: created while non-pemotong, then switched to pemotong -> payroll must reject 400
    _set_settings(status_pemotong_pph21="0")
    _, gaji_body_missing = _create_emp_and_get_gaji_line(nama="Emp Late", ptkp=None)
    _set_settings(status_pemotong_pph21="1")
    with db() as c:
        with pytest.raises(HTTPException) as exc_calc:
            GajiService.calculate_draft_gaji(c, gaji_body_missing)
        assert exc_calc.value.status_code == 400


def test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing():
    _set_settings(status_pemotong_pph21="0")
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp Report", ptkp=None)
    _, upah_body = _create_worker_and_get_upah_line(nama="Tukang Report", ptkp=None)

    with db() as c:
        GajiService.post_gaji(c, gaji_body, actor="tester")
        UpahService.post_upah(c, upah_body, actor="tester")

    with db() as c:
        rpt = _fetch_tax_report_data(c, 10001, "2026-11-01", "2026-11-30")
        assert len(rpt["karyawan"]) == 1
        assert len(rpt["tukang"]) == 1
        assert rpt["karyawan"][0]["status_ptkp"] == "-"
        assert rpt["tukang"][0]["status_ptkp"] == "-"


# ── T2: GUARD BPJS ANTI HTTP 500 & ZERO SILENT FALLBACK ──────────────────────

def test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa():
    _set_settings(
        status_pemotong_pph21="0",
        dasar_pengenaan_bpjs="",
        dasar_pengenaan_bpjs_upah="[]",
        akun_hutang_bpjs_kes="",
        akun_beban_bpjs_kes="",
        akun_hutang_bpjs_tk="",
        akun_beban_bpjs_tk="",
        akun_hutang_bpjs_tk_jht="",
        akun_beban_bpjs_tk_jht="",
    )
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp No BPJS", kes=0, tk=0)
    _, upah_body = _create_worker_and_get_upah_line(nama="Tukang No BPJS", kes=0, tk=0)

    with db() as c:
        c.execute("DELETE FROM tax_rates WHERE jenis = 'BPJS'")

    with db() as c:
        res_g = GajiService.post_gaji(c, gaji_body, actor="tester")
        assert res_g["ok"] is True

    with db() as c:
        res_u = UpahService.post_upah(c, upah_body, actor="tester")
        assert res_u["ok"] is True


def test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback():
    _set_settings(status_pemotong_pph21="0")
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp BPJS 1", kes=1, tk=1, jkk="4")
    _, upah_body = _create_worker_and_get_upah_line(nama="Tukang BPJS 1", kes=1, tk=1, jkk="4")

    # (i) Invalid / empty dasar_pengenaan_bpjs & dasar_pengenaan_bpjs_upah -> HTTP 400
    for bad_val in ("", "{not-json", "[]"):
        _set_settings(dasar_pengenaan_bpjs=bad_val, dasar_pengenaan_bpjs_upah=bad_val)
        with db() as c:
            with pytest.raises(HTTPException) as exc_g:
                GajiService.calculate_draft_gaji(c, gaji_body)
            assert exc_g.value.status_code == 400
            with pytest.raises(HTTPException) as exc_u:
                UpahService.calculate_upah(c, upah_body)
            assert exc_u.value.status_code == 400

    # Restore valid BPJS base settings
    _set_settings(
        dasar_pengenaan_bpjs='["gaji_pokok"]',
        dasar_pengenaan_bpjs_upah='["upah_pokok"]',
    )

    # (ii) Missing / invalid kelas_risiko_jkk when ikut_bpjs_tk == 1 -> HTTP 400 (bypass SQL CHECK by testing anchor via service? Wait: test empty/wrong setting or CHECK - let's test COA BPJS TK missing on Upah)
    # Test COA BPJS TK missing in upah_service even when JHT is populated -> HTTP 400 (zero fallback to JHT!)
    _set_settings(akun_hutang_bpjs_tk="", akun_hutang_bpjs_tk_jht="2113")
    with db() as c:
        with pytest.raises(HTTPException) as exc_coa:
            UpahService.post_upah(c, upah_body, actor="tester")
        assert exc_coa.value.status_code == 400

    # Restore COA BPJS TK, clear BPJS tax_rates -> HTTP 400 (not 500)
    _set_settings(akun_hutang_bpjs_tk="2112")
    with db() as c:
        c.execute("DELETE FROM tax_rates WHERE jenis = 'BPJS'")
    with db() as c:
        with pytest.raises(HTTPException) as exc_rate_g:
            GajiService.calculate_draft_gaji(c, gaji_body)
        assert exc_rate_g.value.status_code == 400
        with pytest.raises(HTTPException) as exc_rate_u:
            UpahService.calculate_upah(c, upah_body)
        assert exc_rate_u.value.status_code == 400


def test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500():
    _set_settings(status_pemotong_pph21="0", dasar_pengenaan_bpjs='["gaji_pokok"]')
    _, gaji_body = _create_emp_and_get_gaji_line(nama="Emp Zero", kes=1, tk=1, gp=Decimal("0"))

    with db() as c:
        c.execute("DELETE FROM tax_rates WHERE jenis = 'BPJS'")

    with db() as c:
        calc = GajiService.calculate_draft_gaji(c, gaji_body)
        assert Decimal(str(calc["lines"][0]["pot_bpjs_kes"])) == Decimal("0")
        assert Decimal(str(calc["lines"][0]["pot_bpjs_tk"])) == Decimal("0")


# ── T3: HAPUS FIELD SILUMAN payment_method_kode DI AKRUAL PAYROLL ──────────────

def test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat():
    for cls in (GajiBody, UpahBody, GajiMingguanBody):
        assert "payment_method_kode" not in cls.model_fields

    # Without payment_method_kode
    g = GajiBody(periode="2026-11", tanggal="2026-11-15", lines=[GajiLine(employee_kode="EMP-1")])
    u = UpahBody(
        tanggal="2026-11-15", group_id=1, cost_center="CC-PROYEK-A",
        tgl_mulai="2026-11-08", tgl_akhir="2026-11-14",
        lines=[UpahLine(member_id=1)],
    )
    gm = GajiMingguanBody(
        minggu_ke="2026-W46", tgl_mulai="2026-11-09", tgl_akhir="2026-11-15",
        tanggal="2026-11-15", lines=[GajiMingguanLine(employee_kode="EMP-1")],
    )
    assert not hasattr(g, "payment_method_kode")
    assert not hasattr(u, "payment_method_kode")
    assert not hasattr(gm, "payment_method_kode")

    # Legacy payload sending payment_method_kode is still accepted cleanly (no 422)
    g_legacy = GajiBody(
        periode="2026-11", tanggal="2026-11-15", payment_method_kode="TRANSFER",
        lines=[GajiLine(employee_kode="EMP-1")],
    )
    u_legacy = UpahBody(
        tanggal="2026-11-15", group_id=1, cost_center="CC-PROYEK-A",
        tgl_mulai="2026-11-08", tgl_akhir="2026-11-14", payment_method_kode="TUNAI",
        lines=[UpahLine(member_id=1)],
    )
    assert not hasattr(g_legacy, "payment_method_kode")
    assert not hasattr(u_legacy, "payment_method_kode")


# ── T4A: SILENT FIELD DROP rab_komponen_kode PADA petty_cash_lines ─────────────

def test_t4a_petty_cash_persists_and_validates_rab_komponen_kode():
    # Rejects linking rab_komponen_kode without cost_center -> HTTP 400
    body_no_cc = PettyCashPertjwbBody(
        tanggal="2026-11-15",
        petty_cash_index_id="PC-OUT-001",
        keterangan="Test no CC",
        is_draft=True,
        lines=[
            PettyCashLineModel(
                tanggal_nota="2026-11-10",
                keterangan="Beli paku",
                nominal=Decimal("50000"),
                coa_kode="6103",
                cost_center=None,
                rab_komponen_kode="KOMP-A-APP",
            )
        ],
    )
    with pytest.raises(HTTPException) as exc_nocc:
        pertanggungjawaban(body_no_cc, idempotency_key=None, user=TEST_USER)
    assert exc_nocc.value.status_code == 400

    # Rejects DRAFT RAB component or wrong cost_center component -> HTTP 400
    for bad_komp in ("KOMP-A-DRF", "KOMP-B-APP", "KOMP-GHOST"):
        body_bad = PettyCashPertjwbBody(
            tanggal="2026-11-15",
            petty_cash_index_id="PC-OUT-001",
            keterangan="Test bad RAB",
            is_draft=True,
            lines=[
                PettyCashLineModel(
                    tanggal_nota="2026-11-10",
                    keterangan="Beli paku",
                    nominal=Decimal("50000"),
                    coa_kode="6103",
                    cost_center="CC-PROYEK-A",
                    rab_komponen_kode=bad_komp,
                )
            ],
        )
        with pytest.raises(HTTPException) as exc_bad:
            pertanggungjawaban(body_bad, idempotency_key=None, user=TEST_USER)
        assert exc_bad.value.status_code == 400

    # Valid APPROVED RAB component persists in DRAFT and returns via get_settlement_drafts
    body_draft = PettyCashPertjwbBody(
        tanggal="2026-11-15",
        petty_cash_index_id="PC-OUT-001",
        keterangan="Draft RAB",
        is_draft=True,
        lines=[
            PettyCashLineModel(
                tanggal_nota="2026-11-10",
                keterangan="Beli semen",
                nominal=Decimal("100000"),
                coa_kode="6103",
                cost_center="CC-PROYEK-A",
                rab_komponen_kode="KOMP-A-APP",
            )
        ],
    )
    draft_res = pertanggungjawaban(body_draft, idempotency_key=None, user=TEST_USER)
    assert draft_res["ok"] is True
    drafts = get_settlement_drafts()
    assert drafts[0]["lines"][0]["rab_komponen_kode"] == "KOMP-A-APP"

    # Valid APPROVED RAB component persists in POSTED and returns in _petty_cash_expense_context
    body_post = PettyCashPertjwbBody(
        tanggal="2026-11-15",
        petty_cash_index_id="PC-OUT-001",
        keterangan="Posted RAB",
        is_draft=False,
        lines=[
            PettyCashLineModel(
                tanggal_nota="2026-11-10",
                keterangan="Beli semen final",
                nominal=Decimal("150000"),
                coa_kode="6103",
                cost_center="CC-PROYEK-A",
                rab_komponen_kode="KOMP-A-APP",
            )
        ],
    )
    post_res = pertanggungjawaban(body_post, idempotency_key=None, user=TEST_USER)
    ptjwb_id = post_res["settlement_id"]

    with db() as c:
        line_row = c.execute(
            "SELECT rab_komponen_kode FROM petty_cash_lines WHERE link_02 = ?",
            (ptjwb_id,),
        ).fetchone()
        assert line_row["rab_komponen_kode"] == "KOMP-A-APP"
        ctx = _petty_cash_expense_context(c, ptjwb_id, 10001)
        assert len(ctx["rows"]) == 1
        assert int(ctx["rows"][0]["nominal"]) == 15000000


# ── T4B: SILENT FIELD DROP location_kode PADA inv_stocktake_lines ──────────────

def test_t4b_stocktake_persists_validates_and_voids_line_location_kode():
    # Rejects mismatching line location_kode vs header location_kode -> HTTP 400
    with pytest.raises(HTTPException) as exc_mis:
        create_stocktake(
            StocktakeBody(
                tgl_stocktake="2026-11-15",
                location_kode="GDG-01",
                lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=8, location_kode="GDG-02")],
            ),
            user=TEST_USER,
        )
    assert exc_mis.value.status_code == 400

    # Create without explicit line location_kode -> mirrors header GDG-01
    created = create_stocktake(
        StocktakeBody(
            tgl_stocktake="2026-11-15",
            location_kode="GDG-01",
            keterangan="Opname test",
            lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=9)],
        ),
        user=TEST_USER,
    )
    st_kode = created["kode"]
    fetched = get_stocktake(st_kode)
    assert fetched["lines"][0]["location_kode"] == "GDG-01"

    # Update with matching line location_kode -> still GDG-01; mismatch -> 400
    with pytest.raises(HTTPException) as exc_upd_mis:
        update_stocktake(
            st_kode,
            StocktakeBody(
                tgl_stocktake="2026-11-15",
                location_kode="GDG-01",
                lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=8, location_kode="GDG-02")],
            ),
            u=TEST_USER,
        )
    assert exc_upd_mis.value.status_code == 400

    update_stocktake(
        st_kode,
        StocktakeBody(
            tgl_stocktake="2026-11-15",
            location_kode="GDG-01",
            lines=[StocktakeLineBody(inv_item_kode="ITM-SEMEN", qty_fisik=8, location_kode="GDG-01")],
        ),
        u=TEST_USER,
    )

    with db() as c:
        ws_ctx = _stocktake_worksheet_context(c, st_kode, 10001)
        assert ws_ctx["rows"][0]["location_kode"] == "GDG-01"

    # Post deficit (10 -> 8) & verify stock balance reduced at GDG-01, then Void restores to 10
    post_res = post_stocktake(st_kode, idempotency_key=None, user=TEST_USER)
    assert post_res["ok"] is True
    with db() as c:
        bal = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-SEMEN' AND location_kode='GDG-01' AND branch_id=10001"
        ).scalar()
        assert bal == 8.0

    void_res = void_stocktake(st_kode, StocktakeVoidBody(void_reason="Salah hitung"), user=TEST_USER)
    assert void_res["ok"] is True
    with db() as c:
        bal_after = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-SEMEN' AND location_kode='GDG-01' AND branch_id=10001"
        ).scalar()
        assert bal_after == 10.0
