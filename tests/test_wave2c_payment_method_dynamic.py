import sqlite3
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from payroll.routes import payroll_api_router
from payroll.routes.payroll_api_router import KasbonBody, KasbonDisburseBody, PelunasanBody
from payroll.routes.payroll_payment_router import list_sumber_dana
from payroll.services.kasbon_service import KasbonService
from routes.settings_api import get_payment_methods


def _build_synthetic_ddl_db(db_path: str) -> None:
    """Bangun DB terisolasi murni dari _create_database (0 panggilan _seed_data) dengan COA sintetik."""
    conn = sqlite3.connect(db_path, isolation_level="IMMEDIATE", timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    adapter = _SQLiteAdapter(conn)

    _create_database(adapter)

    adapter.execute("PRAGMA foreign_keys=ON")
    adapter.execute(
        "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "synthetic-wave2c-test"),
    )
    adapter.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, 1)",
        (54321, "CBG-SYN", "Cabang Sintetik Wave 2C"),
    )

    settings_rows = [
        ("current_branch_id", "54321"),
        ("head_branch_id", "54321"),
        ("akun_kas", "9101-KAS"),
        ("akun_kasbon_karyawan", "9125-KSB"),
        ("akun_kasbon_tukang", "9125-TKG"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, is_active, branch_id) "
        "VALUES (1, 'ASET-SYN', 'Aset Sintetik', 'D', 'BS', 1, 54321)"
    )

    coas = [
        ("9101-KAS", "Kas Fisik Sintetik", "ROLE_CASH_PHYSICAL"),
        ("9102-BNK", "Bank Operasional Sintetik", "ROLE_BANK_ACCOUNT"),
        ("9125-KSB", "Piutang Kasbon Karyawan Sintetik", "ROLE_KASBON_EMPLOYEE"),
        ("9125-TKG", "Piutang Kasbon Tukang Sintetik", "ROLE_KASBON_WORKER"),
    ]
    for kode, nama, anchor in coas:
        adapter.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, 1, 1, 1, ?, 54321)",
            (kode, nama, anchor),
        )

    adapter.execute(
        "INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES ('KARYAWAN', 'Karyawan', 'akun_kasbon_karyawan')"
    )
    adapter.execute(
        "INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES ('TUKANG', 'Tukang', 'akun_kasbon_tukang')"
    )

    adapter.execute(
        "INSERT INTO employees(kode, nama, is_active, branch_id) VALUES ('EMP-SYN-01', 'Budi Sintetik', 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO workers(kode, nama, is_active, branch_id) VALUES ('WRK-SYN-01', 'Andi Tukang Sintetik', 1, 54321)"
    )

    adapter.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-SYN-01', 'Bank Sintetik', '999000111', 'PT Sintetik', '9102-BNK', 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-OFF-01', 'Bank Nonaktif', '999000222', 'PT Sintetik', '9102-BNK', 0, 54321)"
    )

    # Master sumber_dana dinamis (jenis='CASH' sesuai CHECK DDL, kode sintetik)
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
        "VALUES ('SD-KAS-91', 'Kas Sintetik Utama', 'CASH', '9101-KAS', NULL, 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
        "VALUES ('SD-BNK-92', 'Bank Sintetik 01', 'BANK', '9102-BNK', 'BNK-SYN-01', 1, 54321)"
    )
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
        "VALUES ('SD-OFF-99', 'Sumber Nonaktif', 'CASH', '9101-KAS', NULL, 0, 54321)"
    )

    # Master payment_methods dinamis TANPA kode 'CASH'
    methods = [
        ("MET_TUNAI", "Pembayaran Tunai Dinamis", 1, "", "", 0, None),
        ("MET_BANK", "Pembayaran Bank Dinamis", 1, "", "", 0, None),
        ("TRANSFER", "Transfer Bank", 1, "", "", 0, None),
        ("MET_NONAKTIF", "Metode Nonaktif", 0, "9101-KAS", "9101-KAS", 0, "9101-KAS"),
    ]
    for kode, label, active, deb, krd, non_cash, def_coa in methods:
        adapter.execute(
            "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash, default_coa_kode) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (kode, label, active, deb, krd, non_cash, def_coa),
        )

    rules = [
        ("kasbon", "Kasbon", "KSBSYN", 3, "monthly", "kasbon", "kode"),
        ("kasbon_pelunasan", "Pelunasan Kasbon", "LNSSYN", 3, "monthly", "journal_header", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in rules:
        adapter.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    conn.commit()
    conn.close()


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave2c_synthetic.db"
    _build_synthetic_ddl_db(str(db_file))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()
    yield str(db_file)
    invalidate_schema_cache()


def _open_adapter(db_path: str):
    conn = sqlite3.connect(db_path, isolation_level="IMMEDIATE", timeout=30.0)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn, _SQLiteAdapter(conn)


def test_reject_hardcoded_cash_when_missing_from_payment_methods(isolated_db):
    conn, c = _open_adapter(isolated_db)
    try:
        # 1. Direct disburse dengan 'CASH' (tidak ada di payment_methods) wajib ditolak HTTP 400
        body_direct = KasbonBody(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            nominal=Decimal("250000"),
            payment_method_kode="CASH",
            is_direct_disburse=True,
        )
        with pytest.raises(HTTPException) as exc_direct:
            KasbonService.post_kasbon(c, body_direct, actor="tester")
        assert exc_direct.value.status_code == 400
        conn.rollback()

        # 2. Pengajuan DRAFT dengan 'CASH' juga wajib ditolak HTTP 400 (0 baris terbuat)
        body_draft = KasbonBody(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            nominal=Decimal("250000"),
            payment_method_kode="CASH",
            is_direct_disburse=False,
        )
        with pytest.raises(HTTPException) as exc_draft:
            KasbonService.post_kasbon(c, body_draft, actor="tester")
        assert exc_draft.value.status_code == 400
        conn.rollback()

        assert c.execute("SELECT COUNT(*) FROM kasbon").scalar() == 0
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == 0
    finally:
        conn.close()


def test_reject_disburse_without_method_and_pelunasan_with_cash(isolated_db):
    # Siapkan 1 kasbon POSTED valid via metode dinamis 'MET_TUNAI' + 'SD-KAS-91'
    # dan 1 draft legacy tanpa link_02 secara terpisah.
    conn, c = _open_adapter(isolated_db)
    try:
        c.execute(
            "INSERT INTO kasbon(kode, tanggal, tipe, worker_kode, nominal, status, branch_id, link_02) "
            "VALUES ('KSB-LEG-001', '2026-11-10', 'TUKANG', 'WRK-SYN-01', 10000000, 'DRAFT', 54321, NULL)"
        )
        conn.commit()

        # Pencairan draft tanpa metode pembayaran di header maupun body wajib fail-closed (tidak jatuh ke 'CASH')
        with pytest.raises(HTTPException) as exc_disb:
            KasbonService.disburse_kasbon(c, "KSB-LEG-001", b=None, actor="tester")
        assert exc_disb.value.status_code == 400
        conn.rollback()

        # Pastikan status draft tidak berubah & 0 jurnal terbuat
        row_leg = c.execute("SELECT status FROM kasbon WHERE kode='KSB-LEG-001'").fetchone()
        assert row_leg["status"] == "DRAFT"
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == 0
    finally:
        conn.close()

    # Uji pelunasan memakai 'CASH' yang tidak ada di master
    conn, c = _open_adapter(isolated_db)
    try:
        res = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal="2026-11-10",
                tipe="TUKANG",
                worker_kode="WRK-SYN-01",
                nominal=Decimal("300000"),
                payment_method_kode="MET_TUNAI",
                sumber_dana_kode="SD-KAS-91",
                is_direct_disburse=True,
            ),
            actor="tester",
        )
        conn.commit()
        kb_kode = res["kode"]

        with pytest.raises(HTTPException) as exc_lunas:
            KasbonService.post_pelunasan(
                c,
                PelunasanBody(
                    kasbon_kode=kb_kode,
                    tanggal="2026-11-11",
                    nominal=Decimal("100000"),
                    payment_method_kode="CASH",
                ),
                actor="tester",
            )
        assert exc_lunas.value.status_code == 400
        conn.rollback()
    finally:
        conn.close()


def test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode(isolated_db):
    # 1. Pencairan langsung via MET_TUNAI + SD-KAS-91 (tanpa 'CASH')
    res_tunai = payroll_api_router.post_kasbon(
        KasbonBody(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            nominal=Decimal("500000"),
            payment_method_kode="MET_TUNAI",
            sumber_dana_kode="SD-KAS-91",
            is_direct_disburse=True,
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_tunai["ok"] is True
    assert res_tunai["status"] == "POSTED"

    # 2. Pengajuan DRAFT lalu pencairan via sumber_dana bank dinamis (MET_BANK + SD-BNK-92)
    res_draft = payroll_api_router.post_kasbon(
        KasbonBody(
            tanggal="2026-11-10",
            tipe="KARYAWAN",
            employee_kode="EMP-SYN-01",
            nominal=Decimal("750000"),
            payment_method_kode="MET_TUNAI",
            sumber_dana_kode="SD-KAS-91",
            is_direct_disburse=False,
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_draft["status"] == "DRAFT"

    res_disburse_bank = payroll_api_router.disburse_kasbon(
        res_draft["kode"],
        KasbonDisburseBody(
            tanggal="2026-11-11",
            payment_method_kode="MET_BANK",
            sumber_dana_kode="SD-BNK-92",
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_disburse_bank["status"] == "POSTED"

    # 3. Pelunasan dinamis: tukang via MET_TUNAI, karyawan via MET_BANK + bank_account_kode
    res_lunas_tunai = payroll_api_router.post_pelunasan(
        PelunasanBody(
            kasbon_kode=res_tunai["kode"],
            tanggal="2026-11-12",
            nominal=Decimal("500000"),
            payment_method_kode="MET_TUNAI",
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_lunas_tunai["ok"] is True

    res_lunas_bank = payroll_api_router.post_pelunasan(
        PelunasanBody(
            kasbon_kode=res_draft["kode"],
            tanggal="2026-11-12",
            nominal=Decimal("750000"),
            payment_method_kode="MET_BANK",
            bank_account_kode="BNK-SYN-01",
        ),
        idempotency_key=None,
        user={"username": "tester"},
    )
    assert res_lunas_bank["ok"] is True

    # Verifikasi jurnal Debit == Kredit dan COA sintetik tepat sasaran
    conn, c = _open_adapter(isolated_db)
    try:
        # Pencairan tunai: DR 9125-TKG 50.000.000 / CR 9101-KAS 50.000.000
        lines_t = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_tunai["kode"],),
        ).fetchall()
        assert lines_t == [
            {"coa_kode": "9125-TKG", "debit": 50000000, "kredit": 0},
            {"coa_kode": "9101-KAS", "debit": 0, "kredit": 50000000},
        ]

        # Pencairan bank via sumber_dana: DR 9125-KSB 75.000.000 / CR 9102-BNK 75.000.000
        lines_b = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_draft["kode"],),
        ).fetchall()
        assert lines_b == [
            {"coa_kode": "9125-KSB", "debit": 75000000, "kredit": 0},
            {"coa_kode": "9102-BNK", "debit": 0, "kredit": 75000000},
        ]

        # Pelunasan tunai: DR 9101-KAS 50.000.000 / CR 9125-TKG 50.000.000
        lines_lt = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_lunas_tunai["kode"],),
        ).fetchall()
        assert lines_lt == [
            {"coa_kode": "9101-KAS", "debit": 50000000, "kredit": 0},
            {"coa_kode": "9125-TKG", "debit": 0, "kredit": 50000000},
        ]

        # Pelunasan bank: DR 9102-BNK 75.000.000 / CR 9125-KSB 75.000.000
        lines_lb = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_lunas_bank["kode"],),
        ).fetchall()
        assert lines_lb == [
            {"coa_kode": "9102-BNK", "debit": 75000000, "kredit": 0},
            {"coa_kode": "9125-KSB", "debit": 0, "kredit": 75000000},
        ]

        # Master API endpoints mengembalikan data dinamis tanpa 'CASH' di payment_methods
        pm_list = get_payment_methods()
        assert "CASH" not in [m["kode"] for m in pm_list]
        assert "MET_TUNAI" in [m["kode"] for m in pm_list]
        sd_list = list_sumber_dana(include_inactive=False)
        assert {s["kode"] for s in sd_list} >= {"SD-KAS-91", "SD-BNK-92"}
    finally:
        conn.close()


def test_fail_closed_invalid_sumber_dana_bank_and_inactive_method(isolated_db):
    invalid_cases = [
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_NONAKTIF",
            bank_account_kode=None,
            sumber_dana_kode=None,
            is_direct_disburse=True,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_TUNAI",
            bank_account_kode=None,
            sumber_dana_kode="SD-OFF-99",
            is_direct_disburse=True,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_TUNAI",
            bank_account_kode=None,
            sumber_dana_kode="SD-TIDAK-ADA",
            is_direct_disburse=False,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_BANK",
            bank_account_kode="BNK-OFF-01",
            sumber_dana_kode=None,
            is_direct_disburse=True,
        ),
        SimpleNamespace(
            tanggal="2026-11-10",
            tipe="TUKANG",
            worker_kode="WRK-SYN-01",
            employee_kode=None,
            vendor_kode=None,
            nama_penerima="",
            cost_center=None,
            nominal=Decimal("100000"),
            keterangan="",
            jatuh_tempo="",
            ref_bank_index=None,
            payment_method_kode="MET_BANK",
            bank_account_kode="BNK-SYN-01",
            sumber_dana_kode="SD-KAS-91",
            is_direct_disburse=True,
        ),
    ]

    conn, c = _open_adapter(isolated_db)
    try:
        for case in invalid_cases:
            with pytest.raises(HTTPException) as exc:
                KasbonService.post_kasbon(c, case, actor="tester")
            assert exc.value.status_code == 400
            conn.rollback()

        assert c.execute("SELECT COUNT(*) FROM kasbon").scalar() == 0
        assert c.execute("SELECT COUNT(*) FROM journal_header").scalar() == 0
    finally:
        conn.close()
