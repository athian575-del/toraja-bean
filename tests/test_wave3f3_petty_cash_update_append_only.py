import sqlite3
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import db
from core.auth import get_current_user
from core.db_adapter import invalidate_schema_cache
from core.time_helper import get_current_date_str
from migrations.runner import _create_database
from routes import petty_cash_api


def _build_synthetic_db(db_path: str) -> None:
    """Inisialisasi DB uji terisolasi dari DDL kosong (_create_database saja, 0 _seed_data)."""
    conn = sqlite3.connect(db_path)
    try:
        _create_database(conn)
        conn.execute("PRAGMA foreign_keys = ON")

        # Master cabang sintetik (aktif 10001, cabang lain 10002)
        conn.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, 1)",
            (10001, "BR-SYN-01", "Cabang Sintetik Utama"),
        )
        conn.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, 1)",
            (10002, "BR-SYN-02", "Cabang Sintetik Kedua"),
        )

        # Settings minimal non-konvensional
        settings_rows = [
            ("current_branch_id", "10001"),
            ("head_branch_id", "10001"),
            ("akun_kas_kecil", "KK-SYN-01"),
            ("akun_kas", "CAS-SYN-01"),
            ("disable_direct_disburse", "0"),
        ]
        conn.executemany(
            "INSERT INTO settings(key, value) VALUES(?, ?)",
            settings_rows,
        )

        # Aturan penomoran sintetik (prefix non-pabrik agar lolos validate_prefix_is_configured)
        numbering_rows = [
            ("kas_kecil", "Kas Kecil Sintetik", "KKSYN", 3, "monthly", "petty_cash", "index_id"),
            ("journal", "Jurnal Sintetik", "JRSYN", 3, "monthly", "journal_header", "kode"),
            ("petty_cash_pertanggungjawaban", "PTJ Sintetik", "PTSYN", 3, "monthly", "journal_header", "kode"),
            ("payment", "Payment Sintetik", "PYSYN", 3, "monthly", "journal_header", "kode"),
            ("kasbon", "Kasbon Sintetik", "KBSYN", 3, "monthly", "kasbon", "kode"),
        ]
        conn.executemany(
            "INSERT INTO numbering_rules("
            "entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active"
            ") VALUES(?, ?, ?, ?, ?, ?, ?, 1)",
            numbering_rows,
        )

        # Kategori & akun COA sintetik
        conn.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES(1, 'CAT-AST-SYN', 'Aset Sintetik', 'D', 'BS', 10001)"
        )
        conn.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES(2, 'CAT-EXP-SYN', 'Beban Sintetik', 'D', 'PL', 10001)"
        )
        coa_rows = [
            ("KK-SYN-01", "Kas Kecil Sintetik", 1, 1, 0, 1, None, 10001),
            ("BNK-SYN-01", "Bank Sintetik Satu", 1, 1, 0, 1, "ROLE_BANK_ACCOUNT", 10001),
            ("BNK-SYN-02", "Bank Sintetik Dua", 1, 1, 0, 1, "ROLE_BANK_ACCOUNT", 10001),
            ("CAS-SYN-01", "Kas Fisik Sintetik", 1, 1, 0, 1, "ROLE_CASH_PHYSICAL", 10001),
            ("EXP-SYN-01", "Beban Operasional Sintetik", 2, 1, 0, 1, None, 10001),
        ]
        conn.executemany(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            coa_rows,
        )

        # Rekening bank & sumber dana sintetik
        conn.execute(
            "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
            "VALUES(1, 'BA-SYN-01', 'Bank Sintetik 1', '880011', 'Operasional Sintetik 1', 'BNK-SYN-01', 1, 10001)"
        )
        conn.execute(
            "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
            "VALUES(2, 'BA-SYN-02', 'Bank Sintetik 2', '880022', 'Operasional Sintetik 2', 'BNK-SYN-02', 1, 10001)"
        )
        conn.execute(
            "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
            "VALUES('SD-BNK-SYN', 'Sumber Dana Bank Sintetik', 'BANK', 'BNK-SYN-01', 'BA-SYN-01', 1, 10001)"
        )
        conn.execute(
            "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, bank_account_kode, is_active, branch_id) "
            "VALUES('SD-CAS-SYN', 'Sumber Dana Kas Sintetik', 'CASH', 'CAS-SYN-01', NULL, 1, 10001)"
        )

        # Karyawan sintetik
        conn.execute(
            "INSERT INTO employees(kode, nama, status, is_active, branch_id) "
            "VALUES('EMP-SYN-01', 'Pemegang Sintetik Satu', 'Aktif', 1, 10001)"
        )
        conn.execute(
            "INSERT INTO employees(kode, nama, status, is_active, branch_id) "
            "VALUES('EMP-SYN-02', 'Pemegang Sintetik Cabang Lain', 'Aktif', 1, 10002)"
        )

        today = get_current_date_str()
        conn.execute(
            "INSERT INTO bank_statements("
            "index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, "
            "status, periode, branch_id"
            ") VALUES(?, 1, ?, 'Tarik Dana Kas Kecil Sintetik', ?, 'DB', ?, 'STAGING', ?, 10001)",
            ("BS-SYN-001", today, 50000000, 100000000, today[:7]),
        )
        conn.commit()
    finally:
        conn.close()


@pytest.fixture()
def pc_client(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3f3_synthetic.db"
    _build_synthetic_db(str(db_file))

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    app = FastAPI()
    app.include_router(petty_cash_api.router)
    app.dependency_overrides[get_current_user] = lambda: {"username": "auditor_syn", "role": "admin"}

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, str(db_file)

    invalidate_schema_cache()


def test_update_petty_cash_pending_draft_succeeds(pc_client):
    client, _ = pc_client
    today = get_current_date_str()

    create_resp = client.post(
        "/api/petty-cash",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "150000",
            "keterangan": "Draf Awal Sintetik",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
            "is_direct_disburse": False,
        },
    )
    assert create_resp.status_code == 200, create_resp.text
    created = create_resp.json()
    assert created["status"] == "PENDING"
    index_id = created["index_id"]

    new_date = "2026-11-20" if today != "2026-11-20" else "2026-11-19"
    put_resp = client.put(
        f"/api/petty-cash/{index_id}",
        json={
            "tanggal": new_date,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "225000",
            "keterangan": "Draf Revisi Sintetik",
            "sumber_dana_kode": "SD-CAS-SYN",
            "sumber_coa_kode": "CAS-SYN-01",
            "is_direct_disburse": False,
        },
    )
    assert put_resp.status_code == 200, put_resp.text

    with db() as c:
        pc_row = c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone()
        assert pc_row is not None
        assert pc_row["status"] == "PENDING"
        assert int(pc_row["nominal"]) == 22500000
        assert pc_row["tanggal"] == new_date
        assert pc_row["keterangan"] == "Draf Revisi Sintetik"
        assert pc_row["sumber_dana_kode"] == "SD-CAS-SYN"
        assert pc_row["link_01"] == "CAS-SYN-01"
        assert pc_row["bank_account_kode"] is None
        assert pc_row["updated_by"] == "auditor_syn"
        assert pc_row["updated_at"] is not None

        jh_count = c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"]
        assert int(jh_count) == 0


def test_update_petty_cash_outstanding_rejected_fail_closed_with_guidance(pc_client):
    client, _ = pc_client
    today = get_current_date_str()

    create_resp = client.post(
        "/api/petty-cash",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "500000",
            "keterangan": "Kas Kecil Cair Sintetik",
            "ref_bank_index": "BS-SYN-001",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
            "is_direct_disburse": True,
        },
    )
    assert create_resp.status_code == 200, create_resp.text
    index_id = create_resp.json()["index_id"]
    assert create_resp.json()["status"] == "OUTSTANDING"

    put_resp = client.put(
        f"/api/petty-cash/{index_id}",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "450000",
            "keterangan": "Percobaan Edit Illegal",
            "sumber_dana_kode": "SD-CAS-SYN",
            "sumber_coa_kode": "CAS-SYN-01",
            "is_direct_disburse": False,
        },
    )
    assert put_resp.status_code == 400, f"Expected 400, got {put_resp.status_code}: {put_resp.text}"
    detail = put_resp.json()["detail"].lower()
    assert "outstanding" in detail
    assert ("dicairkan" in detail or "buku besar" in detail or "tercatat" in detail)
    assert "void" in detail
    assert "baru" in detail

    with db() as c:
        pc_row = c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone()
        assert pc_row["status"] == "OUTSTANDING"
        assert int(pc_row["nominal"]) == 50000000
        assert pc_row["keterangan"] == "Kas Kecil Cair Sintetik"
        assert pc_row["bank_account_kode"] == "BA-SYN-01"
        assert pc_row["ref_bank_index"] == "BS-SYN-001"

        jh_rows = c.execute(
            "SELECT kode, is_void, source_type, source_kode FROM journal_header ORDER BY kode"
        ).fetchall()
        assert len(jh_rows) == 1
        assert int(jh_rows[0]["is_void"]) == 0
        assert jh_rows[0]["source_type"] == "petty_cash"
        assert jh_rows[0]["source_kode"] == index_id

        bs_row = c.execute(
            "SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-SYN-001'"
        ).fetchone()
        assert bs_row["status"] == "POSTED"
        assert bs_row["ref_module"] == "petty_cash"
        assert bs_row["ref_kode"] == index_id


def test_update_petty_cash_partial_lunas_void_konversi_rejected_with_guidance(pc_client):
    client, _ = pc_client
    today = get_current_date_str()

    # 1. Buat dokumen OUTSTANDING -> pertanggungjawaban sebagian -> PARTIAL
    r_doc_a = client.post(
        "/api/petty-cash",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "300000",
            "keterangan": "Dokumen Partial Sintetik",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
            "is_direct_disburse": True,
        },
    )
    assert r_doc_a.status_code == 200, r_doc_a.text
    doc_partial = r_doc_a.json()["index_id"]

    r_ptj_1 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": today,
            "petty_cash_index_id": doc_partial,
            "keterangan": "PTJ Sebagian Sintetik",
            "lines": [
                {
                    "tanggal_nota": today,
                    "no_nota": "NT-SYN-01",
                    "keterangan": "Biaya Sintetik 1",
                    "nominal": "100000",
                    "coa_kode": "EXP-SYN-01",
                }
            ],
        },
    )
    assert r_ptj_1.status_code == 200, r_ptj_1.text

    put_partial = client.put(
        f"/api/petty-cash/{doc_partial}",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "350000",
            "keterangan": "Edit Partial Illegal",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
        },
    )
    assert put_partial.status_code == 400, put_partial.text
    d_partial = put_partial.json()["detail"].lower()
    assert "partial" in d_partial
    assert "pertanggungjawaban" in d_partial or "pelunasan" in d_partial
    assert "void" in d_partial

    # 2. Selesaikan pertanggungjawaban sisa -> LUNAS
    r_ptj_2 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": today,
            "petty_cash_index_id": doc_partial,
            "keterangan": "PTJ Pelunasan Sintetik",
            "lines": [
                {
                    "tanggal_nota": today,
                    "no_nota": "NT-SYN-02",
                    "keterangan": "Biaya Sintetik 2",
                    "nominal": "200000",
                    "coa_kode": "EXP-SYN-01",
                }
            ],
        },
    )
    assert r_ptj_2.status_code == 200, r_ptj_2.text

    put_lunas = client.put(
        f"/api/petty-cash/{doc_partial}",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "350000",
            "keterangan": "Edit Lunas Illegal",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
        },
    )
    assert put_lunas.status_code == 400, put_lunas.text
    d_lunas = put_lunas.json()["detail"].lower()
    assert "lunas" in d_lunas
    assert "pertanggungjawaban" in d_lunas or "pelunasan" in d_lunas
    assert "void" in d_lunas

    with db() as c:
        row_a = c.execute("SELECT status, nominal, keterangan FROM petty_cash WHERE index_id=?", (doc_partial,)).fetchone()
        assert row_a["status"] == "LUNAS"
        assert int(row_a["nominal"]) == 30000000
        assert row_a["keterangan"] == "Dokumen Partial Sintetik"

    # 3. Dokumen VOID
    r_doc_v = client.post(
        "/api/petty-cash",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "120000",
            "keterangan": "Dokumen Void Sintetik",
            "sumber_dana_kode": "SD-CAS-SYN",
            "sumber_coa_kode": "CAS-SYN-01",
            "is_direct_disburse": False,
        },
    )
    assert r_doc_v.status_code == 200, r_doc_v.text
    doc_void = r_doc_v.json()["index_id"]

    del_v = client.delete(f"/api/petty-cash/{doc_void}")
    assert del_v.status_code == 200, del_v.text

    put_void = client.put(
        f"/api/petty-cash/{doc_void}",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "190000",
            "keterangan": "Edit Void Illegal",
            "sumber_dana_kode": "SD-CAS-SYN",
            "sumber_coa_kode": "CAS-SYN-01",
        },
    )
    assert put_void.status_code == 400, put_void.text
    d_void = put_void.json()["detail"].lower()
    assert "void" in d_void
    assert ("final" in d_void or "dibatalkan" in d_void)
    assert "baru" in d_void

    with db() as c:
        row_v = c.execute("SELECT status, is_void, nominal, keterangan FROM petty_cash WHERE index_id=?", (doc_void,)).fetchone()
        assert row_v["status"] == "VOID"
        assert int(row_v["is_void"]) == 1
        assert int(row_v["nominal"]) == 12000000
        assert row_v["keterangan"] == "Dokumen Void Sintetik"

    # 4. Dokumen KONVERSI
    doc_konversi = "KKSYN-KONV-001"
    kb_kode = "KBSYN-KONV-001"
    with db() as c:
        c.execute(
            "INSERT INTO kasbon(kode, tanggal, tipe, employee_kode, nama_penerima, nominal, status, branch_id) "
            "VALUES(?, ?, 'KARYAWAN', 'EMP-SYN-01', 'Pemegang Sintetik Satu', 10000000, 'POSTED', 10001)",
            (kb_kode, today),
        )
        c.execute(
            "INSERT INTO petty_cash("
            "index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, keterangan, "
            "status, ref_kasbon_kode, branch_id, link_01, bank_account_kode, sumber_dana_kode"
            ") VALUES(?, ?, 'KELUAR', 'EMP-SYN-01', 'EMP', 10000000, 'Dokumen Konversi Sintetik', "
            "'KONVERSI', ?, 10001, 'BNK-SYN-01', 'BA-SYN-01', 'SD-BNK-SYN')",
            (doc_konversi, today, kb_kode),
        )

    put_konversi = client.put(
        f"/api/petty-cash/{doc_konversi}",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "150000",
            "keterangan": "Edit Konversi Illegal",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
        },
    )
    assert put_konversi.status_code == 400, put_konversi.text
    d_konv = put_konversi.json()["detail"].lower()
    assert "konversi" in d_konv
    assert "final" in d_konv
    assert "baru" in d_konv

    with db() as c:
        row_k = c.execute("SELECT status, nominal, keterangan FROM petty_cash WHERE index_id=?", (doc_konversi,)).fetchone()
        assert row_k["status"] == "KONVERSI"
        assert int(row_k["nominal"]) == 10000000
        assert row_k["keterangan"] == "Dokumen Konversi Sintetik"


def test_valid_operational_correction_path_void_then_create_new(pc_client):
    client, _ = pc_client
    today = get_current_date_str()

    # 1. Buat dokumen OUTSTANDING awal dengan mutasi bank BS-SYN-001
    r_old = client.post(
        "/api/petty-cash",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "500000",
            "keterangan": "Kas Kecil Salah Nominal",
            "ref_bank_index": "BS-SYN-001",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
            "is_direct_disburse": True,
        },
    )
    assert r_old.status_code == 200, r_old.text
    old_id = r_old.json()["index_id"]

    # 2. Jalur koreksi resmi: Void dokumen lama via DELETE
    r_void = client.delete(f"/api/petty-cash/{old_id}")
    assert r_void.status_code == 200, r_void.text

    with db() as c:
        bs_after_void = c.execute(
            "SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-SYN-001'"
        ).fetchone()
        assert bs_after_void["status"] == "STAGING"
        assert (bs_after_void["ref_module"] or "") == ""
        assert (bs_after_void["ref_kode"] or "") == ""

        old_pc = c.execute("SELECT status, is_void FROM petty_cash WHERE index_id=?", (old_id,)).fetchone()
        assert old_pc["status"] == "VOID"
        assert int(old_pc["is_void"]) == 1

        rev_jh = c.execute(
            "SELECT kode, source_type, source_kode FROM journal_header WHERE kode=?",
            (f"REV-{old_id}",),
        ).fetchone()
        assert rev_jh is not None

    # 3. Buat dokumen baru dengan nominal koreksi
    r_new = client.post(
        "/api/petty-cash",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "450000",
            "keterangan": "Kas Kecil Koreksi Resmi",
            "sumber_dana_kode": "SD-BNK-SYN",
            "bank_account_kode": "BA-SYN-01",
            "is_direct_disburse": True,
        },
    )
    assert r_new.status_code == 200, r_new.text
    new_id = r_new.json()["index_id"]
    assert new_id != old_id

    # 4. Pastikan saldo GL akun KK-SYN-01 & subledger Kas Kecil aktif selaras 0 sen
    with db() as c:
        gl_net_sen = int(
            c.execute(
                "SELECT COALESCE(SUM(debit - kredit), 0) AS net_sen "
                "FROM journal_lines WHERE coa_kode='KK-SYN-01'"
            ).fetchone()["net_sen"]
        )
        subledger_sen = int(
            c.execute(
                "SELECT COALESCE(SUM(nominal), 0) AS total_sen "
                "FROM petty_cash WHERE branch_id=10001 AND tipe='KELUAR' AND is_void=0 AND status <> 'VOID'"
            ).fetchone()["total_sen"]
        )
        assert gl_net_sen == 45000000
        assert subledger_sen == 45000000
        assert gl_net_sen - subledger_sen == 0


def test_update_petty_cash_cross_branch_and_not_found_guards(pc_client):
    client, _ = pc_client
    today = get_current_date_str()

    # 1. Kode fiktif -> HTTP 404
    r_404 = client.put(
        "/api/petty-cash/KKSYN-FIKTIF-999",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": "100000",
            "keterangan": "Tidak Ada",
            "sumber_dana_kode": "SD-CAS-SYN",
            "sumber_coa_kode": "CAS-SYN-01",
        },
    )
    assert r_404.status_code == 404, r_404.text

    # 2. Dokumen milik cabang lain (10002) -> ditolak 403 tanpa mutasi
    other_id = "KKSYN-OTHER-001"
    with db() as c:
        c.execute(
            "INSERT INTO petty_cash("
            "index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, keterangan, "
            "status, branch_id, link_01, sumber_dana_kode"
            ") VALUES(?, ?, 'KELUAR', 'EMP-SYN-02', 'EMP', 20000000, 'Draf Cabang Lain', "
            "'PENDING', 10002, 'CAS-SYN-01', 'SD-CAS-SYN')",
            (other_id, today),
        )

    r_403 = client.put(
        f"/api/petty-cash/{other_id}",
        json={
            "tanggal": today,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-02",
            "nominal": "999000",
            "keterangan": "Mutasi Lintas Cabang",
            "sumber_dana_kode": "SD-CAS-SYN",
            "sumber_coa_kode": "CAS-SYN-01",
        },
    )
    assert r_403.status_code in (403, 404), r_403.text

    with db() as c:
        other_row = c.execute("SELECT nominal, keterangan, status FROM petty_cash WHERE index_id=?", (other_id,)).fetchone()
        assert int(other_row["nominal"]) == 20000000
        assert other_row["keterangan"] == "Draf Cabang Lain"
        assert other_row["status"] == "PENDING"
