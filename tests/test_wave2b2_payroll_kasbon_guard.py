import json
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter
from core.money import from_sen, to_sen
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from payroll.routes.payroll_api_router import (
    GajiBody,
    GajiLine,
    GajiMingguanBody,
    GajiMingguanLine,
    KasbonBody,
    PelunasanBody,
    UpahBody,
    UpahLine,
)
from payroll.services.gaji_mingguan_service import GajiMingguanService
from payroll.services.gaji_service import GajiService
from payroll.services.kasbon_service import KasbonService, _get_kasbon_fungible_balance_sen
from payroll.services.upah_service import UpahService


def _setup_clean_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, isolation_level="IMMEDIATE", timeout=30.0)
    conn.row_factory = None
    conn.execute("PRAGMA foreign_keys = ON")
    c = _SQLiteAdapter(conn)

    # DDL kosong SAJA — DILARANG memanggil _seed_data
    _create_database(c)

    # 2 Cabang untuk verifikasi isolasi branch_id
    c.execute(
        "INSERT INTO branches (branch_id, kode, nama) VALUES (?, ?, ?)",
        (10000, "BR-PUSAT", "Kantor Pusat Uji"),
    )
    c.execute(
        "INSERT INTO branches (branch_id, kode, nama) VALUES (?, ?, ?)",
        (20000, "BR-CAB2", "Cabang Kedua Uji"),
    )

    # Kategori COA & COA sintetik non-konvensional (zero-hardcode proof)
    c.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (1, 'ASET', 'Aset', 'D', 'BS', 10000)"
    )
    c.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (2, 'LIAB', 'Kewajiban', 'K', 'BS', 10000)"
    )
    c.execute(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (3, 'BEBAN', 'Beban', 'D', 'PL', 10000)"
    )

    coas = [
        ("X-KAS-01", "Kas Sintetik", 1, 10000),
        ("X-KSB-TK", "Piutang Kasbon Tukang Sintetik", 1, 10000),
        ("X-KSB-EMP", "Piutang Kasbon Karyawan Sintetik", 1, 10000),
        ("X-HUT-TK", "Hutang Upah Tukang Sintetik", 2, 10000),
        ("X-HUT-EMP", "Hutang Gaji Karyawan Sintetik", 2, 10000),
        ("X-POT-01", "Potongan Lain Sintetik", 2, 10000),
        ("X-UPH-01", "Beban Upah Langsung Sintetik", 3, 10000),
        ("X-GAJ-01", "Beban Gaji Kantor Sintetik", 3, 10000),
    ]
    for kode, nama, cat_id, br in coas:
        c.execute(
            "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, 1, ?)",
            (kode, nama, cat_id, br),
        )

    # Settings dinamis (non-pemotong PPh 21 agar tidak bergantung tabel tarif pajak statis)
    settings_rows = [
        ("current_branch_id", "10000"),
        ("head_branch_id", "10000"),
        ("status_pemotong_pph21", "0"),
        ("dasar_pengenaan_bpjs", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_pph", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_bpjs_upah", json.dumps(["gaji_pokok"])),
        ("dasar_pengenaan_pph_upah", json.dumps(["gaji_pokok"])),
        ("akun_kas", "X-KAS-01"),
        ("akun_kasbon_tk", "X-KSB-TK"),
        ("akun_kasbon_employee", "X-KSB-EMP"),
        ("akun_tk_langsung", "X-UPH-01"),
        ("akun_tk_borongan", "X-UPH-01"),
        ("akun_hutang_upah_tk", "X-HUT-TK"),
        ("akun_gaji", "X-GAJ-01"),
        ("akun_hutang_gaji_employee", "X-HUT-EMP"),
        ("akun_potongan_lain", "X-POT-01"),
        ("akun_potongan_lain_tk", "X-POT-01"),
    ]
    for k, v in settings_rows:
        c.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    # Personnel types
    c.execute(
        "INSERT INTO personnel_types (kode, label, settings_key_kasbon) VALUES ('TUKANG', 'Kasbon Tukang', 'akun_kasbon_tk')"
    )
    c.execute(
        "INSERT INTO personnel_types (kode, label, settings_key_kasbon) VALUES ('KARYAWAN', 'Kasbon Karyawan', 'akun_kasbon_employee')"
    )

    # Payment methods
    c.execute(
        "INSERT INTO payment_methods (kode, label, is_active, akun_debet_default, akun_kredit_default) VALUES ('TUNAI', 'Tunai', 1, 'X-KAS-01', 'X-KAS-01')"
    )

    # Numbering rules (prefix non-default agar lolos validate_prefix_is_configured)
    rules = [
        ("upah", "Upah Uji", "UPHTST", 3, "monthly", "upah_header", "kode"),
        ("gaji", "Gaji Uji", "GAJTST", 3, "monthly", "gaji_header", "kode"),
        ("gaji_mingguan", "Gaji Mingguan Uji", "GJMTST", 3, "monthly", "gaji_mingguan_header", "kode"),
        ("kasbon", "Kasbon Uji", "KSBTST", 3, "monthly", "kasbon", "kode"),
        ("kasbon_pelunasan", "Pelunasan Kasbon Uji", "LNSTST", 3, "monthly", "journal_header", "kode"),
        ("journal", "Jurnal Uji", "JRNTST", 3, "monthly", "journal_header", "kode"),
    ]
    for ent, lbl, pfx, pad, ptype, tbl, col in rules:
        c.execute(
            "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ent, lbl, pfx, pad, ptype, tbl, col),
        )

    # Cost center & master pekerja/karyawan
    c.execute(
        "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES ('CC-TST-01', 'Proyek Uji', 'Aktif', 1, 10000)"
    )

    # Workers & labor group/members (2 member rows untuk WKR-001 agar uji multi-baris bekerja juga lintas member_id)
    c.execute(
        "INSERT INTO workers (kode, nama, jenis_pegawai, upah_harian, uang_makan_harian, upah_lembur_jam, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('WKR-001', 'Tukang Satu', 'Harian', 20000000, 0, 0, 0, 0, 1, 10000)"
    )
    c.execute(
        "INSERT INTO workers (kode, nama, jenis_pegawai, upah_harian, uang_makan_harian, upah_lembur_jam, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('WKR-002', 'Tukang Dua', 'Harian', 20000000, 0, 0, 0, 0, 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_groups (id, kode, nama, is_active, branch_id) VALUES (1, 'GRP-01', 'Tim Uji', 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (1, 1, 'WKR-001', 'Tukang Satu', 'Tukang', 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (2, 1, 'WKR-001', 'Tukang Satu (Shift 2)', 'Tukang', 1, 10000)"
    )
    c.execute(
        "INSERT INTO labor_members (id, group_id, worker_kode, nama, jabatan, is_active, branch_id) VALUES (3, 1, 'WKR-002', 'Tukang Dua', 'Tukang', 1, 10000)"
    )

    # Employees
    c.execute(
        "INSERT INTO employees (kode, nama, jenis_pegawai, gaji_pokok, status, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('EMP-001', 'Pegawai Satu', 'Tetap', 500000000, 'Aktif', 0, 0, 1, 10000)"
    )
    c.execute(
        "INSERT INTO employees (kode, nama, jenis_pegawai, gaji_pokok, status, ikut_bpjs_kes, ikut_bpjs_tk, is_active, branch_id) "
        "VALUES ('EMP-002', 'Pegawai Dua', 'Tetap', 500000000, 'Aktif', 0, 0, 1, 10000)"
    )

    # Tax profiles (wajib untuk upah_service & gaji_service)
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('WKR-001', 'WORKER', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('WKR-002', 'WORKER', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('EMP-001', 'EMPLOYEE', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO personnel_tax_profiles (person_kode, kat_emp, skema_pemotongan, status_ptkp, berlaku_mulai, is_active, branch_id) "
        "VALUES ('EMP-002', 'EMPLOYEE', 'GROSS', 'TK/0', '2026-01-01', 1, 10000)"
    )

    conn.commit()
    return conn


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "wave2b2_clean.db"
    conn = _setup_clean_db(str(db_file))
    adapter = _SQLiteAdapter(conn)
    yield adapter
    conn.close()


def _disburse_kasbon(c, *, tanggal: str, tipe: str, nominal_rp: Decimal, worker_kode=None, employee_kode=None) -> str:
    body = KasbonBody(
        tanggal=tanggal,
        tipe=tipe,
        worker_kode=worker_kode,
        employee_kode=employee_kode,
        nominal=nominal_rp,
        keterangan="Kasbon Uji",
        payment_method_kode="TUNAI",
        is_direct_disburse=True,
    )
    res = KasbonService.post_kasbon(c, body, actor="tester")
    c.raw_conn().commit()
    return res["kode"]


def _gl_kasbon_balance_sen(c, coa_kode: str, *, worker_kode=None, employee_kode=None, branch_id=10000) -> int:
    if worker_kode:
        row = c.execute(
            "SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS bal "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
            "WHERE jl.coa_kode=? AND jl.worker_kode=? AND jl.branch_id=? AND jh.branch_id=?",
            (coa_kode, worker_kode, branch_id, branch_id),
        ).fetchone()
    else:
        row = c.execute(
            "SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS bal "
            "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
            "WHERE jl.coa_kode=? AND jl.employee_kode=? AND jl.branch_id=? AND jh.branch_id=?",
            (coa_kode, employee_kode, branch_id, branch_id),
        ).fetchone()
    return int(row["bal"] or 0)


def _assert_all_journals_balanced(c):
    unbalanced = c.execute(
        "SELECT header_kode, SUM(debit) AS d, SUM(kredit) AS k "
        "FROM journal_lines GROUP BY header_kode HAVING SUM(debit) != SUM(kredit)"
    ).fetchall()
    assert unbalanced == []


def _make_upah_body(tanggal: str, status: str, lines: list[UpahLine]) -> UpahBody:
    return UpahBody(
        tanggal=tanggal,
        group_id=1,
        cost_center="CC-TST-01",
        tgl_mulai=tanggal,
        tgl_akhir=tanggal,
        keterangan="Upah Uji",
        tipe_upah="HARIAN",
        status=status,
        lines=lines,
    )


def _make_upah_line(member_id: int, pot_kasbon_rp: Decimal, hari_kerja: float = 5.0, upah_harian_rp: Decimal = Decimal("200000")) -> UpahLine:
    return UpahLine(
        member_id=member_id,
        hari_kerja=hari_kerja,
        upah_harian_default=upah_harian_rp,
        pot_kasbon=pot_kasbon_rp,
    )


def _make_gaji_body(tanggal: str, status: str, lines: list[GajiLine]) -> GajiBody:
    return GajiBody(
        periode=tanggal[:7],
        tanggal=tanggal,
        keterangan="Gaji Uji",
        status=status,
        branch_id=10000,
        lines=lines,
    )


def _make_gaji_line(employee_kode: str, pot_kasbon_rp: Decimal, hari_kerja: float = 20.0) -> GajiLine:
    return GajiLine(
        employee_kode=employee_kode,
        hari_kerja=hari_kerja,
        pot_kasbon=pot_kasbon_rp,
    )


def _make_gjm_body(tanggal: str, status: str, lines: list[GajiMingguanLine]) -> GajiMingguanBody:
    return GajiMingguanBody(
        minggu_ke="2026-W41",
        tgl_mulai=tanggal,
        tgl_akhir=tanggal,
        tanggal=tanggal,
        keterangan="Gaji Mingguan Uji",
        status=status,
        lines=lines,
    )


def _make_gjm_line(employee_kode: str, pot_kasbon_rp: Decimal, insentif_rp: Decimal = Decimal("100000"), hari: float = 5.0) -> GajiMingguanLine:
    return GajiMingguanLine(
        employee_kode=employee_kode,
        hari_masuk=hari,
        insentif_harian=insentif_rp,
        pot_kasbon=pot_kasbon_rp,
    )


# ── (a) UPAH LAPANGAN ─────────────────────────────────────────────────────────

def test_upah_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
    c = clean_db
    # Saldo 0 -> potong Rp 300.000 wajib ditolak 400 tanpa efek samping
    body_zero = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(c, body_zero, actor="tester")
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM upah_lines").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0

    # Saldo Rp 200.000 -> potong Rp 300.000 wajib ditolak 400 tanpa efek samping
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")
    body_partial = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
    with pytest.raises(HTTPException) as exc2:
        UpahService.post_upah(c, body_partial, actor="tester")
    assert exc2.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='UPAH'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == to_sen(Decimal("200000"))


def test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked(clean_db):
    c = clean_db
    ksb_kode = _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # Skenario 1: Draft dibuat dengan potongan Rp 300.000 (melebihi saldo 200rb) -> promote ditolak
    draft_res = UpahService.post_upah(
        c,
        _make_upah_body("2026-10-08", "Draft", [_make_upah_line(1, Decimal("300000"))]),
        actor="tester",
    )
    c.raw_conn().commit()
    kode_1 = draft_res["id"]

    with pytest.raises(HTTPException) as exc:
        UpahService.put_upah(
            c,
            kode_1,
            _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))]),
            actor="tester",
        )
    assert exc.value.status_code == 400
    hdr = c.execute("SELECT status FROM upah_header WHERE kode=?", (kode_1,)).fetchone()
    assert hdr["status"] == "Draft"
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='UPAH'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == to_sen(Decimal("200000"))

    # Skenario 2: Draft dibuat saat saldo cukup (200rb), lalu kasbon dilunasi tunai sebelum promote -> promote wajib ditolak
    draft_res_2 = UpahService.post_upah(
        c,
        _make_upah_body("2026-10-09", "Draft", [_make_upah_line(1, Decimal("200000"))]),
        actor="tester",
    )
    c.raw_conn().commit()
    kode_2 = draft_res_2["id"]

    KasbonService.post_pelunasan(
        c,
        PelunasanBody(
            kasbon_kode=ksb_kode,
            tanggal="2026-10-05",
            nominal=Decimal("200000"),
            payment_method_kode="TUNAI",
        ),
        actor="tester",
    )
    c.raw_conn().commit()

    with pytest.raises(HTTPException) as exc2:
        UpahService.put_upah(
            c,
            kode_2,
            _make_upah_body("2026-10-09", "Posted", [_make_upah_line(1, Decimal("200000"))]),
            actor="tester",
        )
    assert exc2.value.status_code == 400
    hdr2 = c.execute("SELECT status FROM upah_header WHERE kode=?", (kode_2,)).fetchone()
    assert hdr2["status"] == "Draft"
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0


def test_upah_multiline_same_worker_aggregation_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # 2 baris untuk worker WKR-001 (member_id 1 dan 2) @ Rp 150.000 = Rp 300.000 > saldo Rp 200.000
    body = _make_upah_body(
        "2026-10-08",
        "Posted",
        [_make_upah_line(1, Decimal("150000")), _make_upah_line(2, Decimal("150000"))],
    )
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(c, body, actor="tester")
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == to_sen(Decimal("200000"))


def test_upah_cutoff_future_kasbon_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-15", tipe="TUKANG", nominal_rp=Decimal("500000"), worker_kode="WKR-001")

    body = _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("300000"))])
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(c, body, actor="tester")
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM upah_header").fetchone()["n"] == 0


def test_upah_valid_deduction_and_preview_warning(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # Preview over-limit tetap informatif tanpa crash
    preview = UpahService.calculate_upah(
        c, _make_upah_body("2026-10-08", "Draft", [_make_upah_line(1, Decimal("300000"))])
    )
    assert preview["lines"][0]["is_kasbon_exceeded"] is True
    assert preview["lines"][0]["kasbon_warning"]

    # Potongan sah (Rp 200.000 == saldo Rp 200.000) berhasil Posted seimbang
    res = UpahService.post_upah(
        c, _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert res["ok"] is True
    _assert_all_journals_balanced(c)
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0


# ── (b) GAJI KANTOR ───────────────────────────────────────────────────────────

def test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
    c = clean_db
    # Saldo 0 -> potong Rp 700.000 ditolak 400
    with pytest.raises(HTTPException) as exc:
        GajiService.post_gaji(
            c, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0

    # Saldo Rp 500.000 -> potong Rp 700.000 ditolak 400
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")
    with pytest.raises(HTTPException) as exc2:
        GajiService.post_gaji(
            c, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
        )
    assert exc2.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("500000"))


def test_gaji_promote_draft_exceeds_balance_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")

    draft_res = GajiService.post_gaji(
        c, _make_gaji_body("2026-10-25", "Draft", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
    )
    c.raw_conn().commit()
    kode = draft_res["id"]

    with pytest.raises(HTTPException) as exc:
        GajiService.put_gaji(
            c, kode, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("700000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    assert c.execute("SELECT status FROM gaji_header WHERE kode=?", (kode,)).fetchone()["status"] == "Draft"
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='GAJI'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("500000"))


def test_gaji_multiline_and_cutoff_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-15", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")

    # Cut-off: kasbon tgl 2026-10-15 tidak boleh dipotong gaji tgl 2026-10-08
    with pytest.raises(HTTPException) as exc_cut:
        GajiService.post_gaji(
            c, _make_gaji_body("2026-10-08", "Posted", [_make_gaji_line("EMP-001", Decimal("300000"))]), actor="tester"
        )
    assert exc_cut.value.status_code == 400

    # Multi-baris: tgl 2026-10-25 saldo 500rb, 2 baris @ 350rb = 700rb -> ditolak 400
    with pytest.raises(HTTPException) as exc_mul:
        GajiService.post_gaji(
            c,
            _make_gaji_body(
                "2026-10-25",
                "Posted",
                [_make_gaji_line("EMP-001", Decimal("350000")), _make_gaji_line("EMP-001", Decimal("350000"))],
            ),
            actor="tester",
        )
    assert exc_mul.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_header").fetchone()["n"] == 0


def test_gaji_valid_deduction_and_preview_warning(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("500000"), employee_kode="EMP-001")

    preview = GajiService.calculate_draft_gaji(
        c, _make_gaji_body("2026-10-25", "Draft", [_make_gaji_line("EMP-001", Decimal("700000"))])
    )
    assert preview["lines"][0]["is_kasbon_exceeded"] is True
    assert preview["lines"][0]["kasbon_warning"]

    res = GajiService.post_gaji(
        c, _make_gaji_body("2026-10-25", "Posted", [_make_gaji_line("EMP-001", Decimal("500000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert res["ok"] is True
    _assert_all_journals_balanced(c)
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0


# ── (c) GAJI MINGGUAN ─────────────────────────────────────────────────────────

def test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked(clean_db):
    c = clean_db
    # Saldo 0 -> potong Rp 250.000 ditolak 400
    with pytest.raises(HTTPException) as exc:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_mingguan_header").fetchone()["n"] == 0
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0

    # Saldo Rp 100.000 -> potong Rp 250.000 ditolak 400
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")
    with pytest.raises(HTTPException) as exc2:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
        )
    assert exc2.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_mingguan_header").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("100000"))


def test_gaji_mingguan_promote_draft_exceeds_balance_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")

    draft_res = GajiMingguanService.post_gaji_mingguan(
        c, _make_gjm_body("2026-10-08", "Draft", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
    )
    c.raw_conn().commit()
    kode = draft_res["kode"]
    assert kode.startswith("DFT-GJM-")

    with pytest.raises(HTTPException) as exc:
        GajiMingguanService.put_gaji_mingguan(
            c, kode, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("250000"))]), actor="tester"
        )
    assert exc.value.status_code == 400
    hdr = c.execute("SELECT status, kode FROM gaji_mingguan_header WHERE kode=?", (kode,)).fetchone()
    assert hdr["status"] == "Draft"
    assert c.execute("SELECT COUNT(*) AS n FROM journal_header WHERE modul='GAJI_MINGGUAN'").fetchone()["n"] == 0
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == to_sen(Decimal("100000"))


def test_gaji_mingguan_multiline_and_cutoff_blocked(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-15", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")

    # Cut-off: kasbon tgl 2026-10-15 tidak boleh dipotong tgl 2026-10-08
    with pytest.raises(HTTPException) as exc_cut:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("100000"))]), actor="tester"
        )
    assert exc_cut.value.status_code == 400

    # Multi-baris: tgl 2026-10-20 saldo 100rb, 2 baris @ 75rb = 150rb -> ditolak 400
    with pytest.raises(HTTPException) as exc_mul:
        GajiMingguanService.post_gaji_mingguan(
            c,
            _make_gjm_body(
                "2026-10-20",
                "Posted",
                [_make_gjm_line("EMP-001", Decimal("75000")), _make_gjm_line("EMP-001", Decimal("75000"))],
            ),
            actor="tester",
        )
    assert exc_mul.value.status_code == 400
    assert c.execute("SELECT COUNT(*) AS n FROM gaji_mingguan_header").fetchone()["n"] == 0


def test_gaji_mingguan_valid_deduction_posts_balanced(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("100000"), employee_kode="EMP-001")

    res = GajiMingguanService.post_gaji_mingguan(
        c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("100000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert res["ok"] is True
    _assert_all_journals_balanced(c)
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-001") == 0


# ── (d) PEMULIHAN SETELAH VOID & BEBAS BIAS REV-* & ISOLASI CABANG ─────────────

def test_void_restores_kasbon_balance_without_rev_bias_across_modules(clean_db):
    c = clean_db
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="TUKANG", nominal_rp=Decimal("200000"), worker_kode="WKR-001")

    # 1. Potong seluruh Rp 200.000 pada upah 2026-10-08
    uph1 = UpahService.post_upah(
        c, _make_upah_body("2026-10-08", "Posted", [_make_upah_line(1, Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0

    # 2. Void upah -> terbentuk jurnal REV-*, saldo kasbon kembali tepat 200.000 (bukan 400.000)
    UpahService.del_upah(c, uph1["id"], actor="tester")
    c.raw_conn().commit()
    rev_count = c.execute(
        "SELECT COUNT(*) AS n FROM journal_header WHERE reversal_of_kode=?", (uph1["id"],)
    ).fetchone()["n"]
    assert rev_count == 1
    assert _get_kasbon_fungible_balance_sen(c, "X-KSB-TK", None, "WKR-001", 10000, as_of_date="2026-10-10") == to_sen(Decimal("200000"))

    # 3. Tidak boleh memotong 250.000 meski ada REV-* (uji anti bias REV-*!)
    with pytest.raises(HTTPException) as exc:
        UpahService.post_upah(
            c, _make_upah_body("2026-10-10", "Posted", [_make_upah_line(1, Decimal("250000"))]), actor="tester"
        )
    assert exc.value.status_code == 400

    # 4. Potong sah Rp 200.000 kembali berhasil
    uph2 = UpahService.post_upah(
        c, _make_upah_body("2026-10-10", "Posted", [_make_upah_line(1, Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert uph2["ok"] is True
    assert _gl_kasbon_balance_sen(c, "X-KSB-TK", worker_kode="WKR-001") == 0


def test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated(clean_db):
    c = clean_db
    # Cabang 20000 punya kasbon EMP-001 Rp 300.000, cabang 10000 saldo 0 -> cabang 10000 wajib ditolak
    c.execute("UPDATE settings SET value='20000' WHERE key='current_branch_id'")
    c.raw_conn().commit()
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("300000"), employee_kode="EMP-001")

    c.execute("UPDATE settings SET value='10000' WHERE key='current_branch_id'")
    c.raw_conn().commit()
    with pytest.raises(HTTPException) as exc_br:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-001", Decimal("100000"))]), actor="tester"
        )
    assert exc_br.value.status_code == 400

    # Di cabang 10000: kasbon 2026-10-01 Rp 200.000, potong habis tgl 2026-10-15, lalu backdate 2026-10-08 -> wajib ditolak 400!
    _disburse_kasbon(c, tanggal="2026-10-01", tipe="KARYAWAN", nominal_rp=Decimal("200000"), employee_kode="EMP-002")
    GajiMingguanService.post_gaji_mingguan(
        c, _make_gjm_body("2026-10-15", "Posted", [_make_gjm_line("EMP-002", Decimal("200000"))]), actor="tester"
    )
    c.raw_conn().commit()
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-002") == 0

    with pytest.raises(HTTPException) as exc_back:
        GajiMingguanService.post_gaji_mingguan(
            c, _make_gjm_body("2026-10-08", "Posted", [_make_gjm_line("EMP-002", Decimal("100000"))]), actor="tester"
        )
    assert exc_back.value.status_code == 400
    assert _gl_kasbon_balance_sen(c, "X-KSB-EMP", employee_kode="EMP-002") == 0
