import os
import sqlite3
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import db, db_adapter
from core.auth import get_current_user
from migrations.runner import _create_database
from routes import petty_cash_api


def _sum_gl_balance_sen(c, coa_kode: str, branch_id: int) -> int:
    row = c.execute(
        "SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS bal "
        "FROM journal_lines jl "
        "JOIN journal_header jh ON jh.kode = jl.header_kode "
        "WHERE jl.coa_kode = ? AND jh.branch_id = ?",
        (coa_kode, branch_id),
    ).fetchone()
    return int(row["bal"] or 0) if row else 0


def _sum_petty_cash_subledger_open_sen(c, branch_id: int) -> int:
    docs = c.execute(
        "SELECT index_id, nominal FROM petty_cash "
        "WHERE branch_id = ? AND tipe = 'KELUAR' AND is_void = 0 AND is_active = 1 "
        "AND status IN ('OUTSTANDING', 'PARTIAL', 'LUNAS')",
        (branch_id,),
    ).fetchall()
    total = 0
    for d in docs:
        used = petty_cash_api._active_petty_cash_used_sen(c, d["index_id"])
        total += int(d["nominal"]) - int(used)
    return total


@pytest.fixture()
def clean_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave2b3_clean.db"
    db_url = f"sqlite:///{db_file}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setattr(db_adapter, "DATABASE_URL", db_url)
    db_adapter.invalidate_schema_cache()

    conn = sqlite3.connect(str(db_file), isolation_level="IMMEDIATE")
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = db_adapter._SQLiteAdapter(conn)
    _create_database(adapter)

    branch_id = 10001
    adapter.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, 1)",
        (branch_id, "CAB-SYN", "Cabang Sintetik"),
    )
    settings_rows = [
        ("current_branch_id", str(branch_id)),
        ("head_branch_id", str(branch_id)),
        ("akun_kas", "X-KAS-SET"),
        ("akun_kas_kecil", "X-KKC-01"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings(key, value) VALUES(?, ?)", (k, v))

    categories = [
        (1, "CAT-AST", "Aset Lancar Sintetik", "D", "BS", 1, branch_id),
        (2, "CAT-HTG", "Liabilitas Sintetik", "K", "BS", 1, branch_id),
        (3, "CAT-BBN", "Beban Sintetik", "D", "PL", 1, branch_id),
    ]
    for cid, kode, nama, nb, rt, active, bid in categories:
        adapter.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            (cid, kode, nama, nb, rt, active, bid),
        )

    coas = [
        ("X-KKC-01", "Kas Kecil Sintetik", 1, None, 1, 0, 1, "ROLE_PETTY_CASH", branch_id),
        ("X-KAS-FISIK", "Kas Fisik Operasional", 1, None, 1, 0, 1, "ROLE_CASH_PHYSICAL", branch_id),
        ("X-KAS-SET", "Kas Utama Settings", 1, None, 1, 0, 1, None, branch_id),
        ("X-KAS-SD", "Kas Sumber Dana", 1, None, 1, 0, 1, None, branch_id),
        ("X-BANK-01", "Bank Sintetik Aktif", 1, None, 1, 0, 1, "ROLE_BANK_ACCOUNT", branch_id),
        ("X-BANK-OFF", "Bank Nonaktif", 1, None, 1, 0, 1, None, branch_id),
        ("X-BBN-01", "Beban Operasional Sintetik", 3, None, 1, 0, 1, None, branch_id),
        ("X-HTG-01", "Hutang Dagang Sintetik", 2, None, 1, 0, 1, None, branch_id),
        ("X-IND-01", "Akun Induk Non Leaf", 1, None, 0, 0, 1, "ROLE_CASH_PHYSICAL", branch_id),
        ("X-KTR-01", "Akun Kontra Kas", 1, None, 1, 1, 1, "ROLE_CASH_PHYSICAL", branch_id),
        ("X-NON-01", "Akun Kas Nonaktif", 1, None, 1, 0, 0, "ROLE_CASH_PHYSICAL", branch_id),
    ]
    for kode, nama, cat_id, pid, leaf, contra, active, a1, bid in coas:
        adapter.execute(
            "INSERT INTO coa(kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (kode, nama, cat_id, pid, leaf, contra, active, a1, bid),
        )

    adapter.execute(
        "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES(1, 'BA-SYN-01', 'Bank Sintetik', '9990001', 'PT Sintetik', 'X-BANK-01', 1, ?)",
        (branch_id,),
    )
    adapter.execute(
        "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES(2, 'BA-SYN-OFF', 'Bank Nonaktif', '9990002', 'PT Sintetik', 'X-BANK-OFF', 0, ?)",
        (branch_id,),
    )
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, is_active, branch_id) "
        "VALUES('SD-CASH-01', 'Brankas Tunai Sintetik', 'CASH', 'X-KAS-SD', 1, ?)",
        (branch_id,),
    )
    adapter.execute(
        "INSERT INTO employees(kode, nama, status, is_active, branch_id) "
        "VALUES('EMP-SYN-01', 'Pegawai Sintetik', 'Aktif', 1, ?)",
        (branch_id,),
    )

    rules = [
        ("kas_kecil", "Kas Kecil", "ZKK", 3, "monthly", "petty_cash", "index_id"),
        ("petty_cash_pertanggungjawaban", "PTJ Kas Kecil", "ZPTJ", 3, "monthly", "petty_cash", "index_id"),
        ("journal", "Jurnal Umum", "ZJRN", 3, "monthly", "journal_header", "kode"),
        ("payment", "Pembayaran", "ZPAY", 3, "monthly", "journal_header", "kode"),
    ]
    for ename, lbl, pfx, pad, pt, tbl, col in rules:
        adapter.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, 0, '', 1)",
            (ename, lbl, pfx, pad, pt, tbl, col),
        )

    conn.commit()
    conn.close()

    monkeypatch.setattr(petty_cash_api, "get_current_date_str", lambda: "2026-10-20")
    monkeypatch.setattr("core.journal_service.get_current_date_str", lambda: "2026-10-20")

    app = FastAPI()
    app.include_router(petty_cash_api.router)
    app.dependency_overrides[get_current_user] = lambda: {"username": "tester_w2b3", "role": "admin"}
    client = TestClient(app)
    yield client, branch_id

    db_adapter.invalidate_schema_cache()


def _create_and_disburse_advance(client: TestClient, tanggal: str, nominal: int, keterangan: str = "Uang muka") -> str:
    res = client.post(
        "/api/petty-cash",
        json={
            "tanggal": tanggal,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": nominal,
            "keterangan": keterangan,
            "sumber_coa_kode": "X-BANK-01",
            "is_direct_disburse": True,
        },
    )
    assert res.status_code == 200, res.text
    return res.json()["index_id"]


def test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix(clean_env):
    client, branch_id = clean_env
    pc_id = _create_and_disburse_advance(client, "2026-10-05", 200000)

    r1 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-06",
            "petty_cash_index_id": pc_id,
            "keterangan": "Beli ATK",
            "lines": [
                {
                    "tanggal_nota": "2026-10-06",
                    "no_nota": "N-001",
                    "keterangan": "Kertas A4",
                    "nominal": 50000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r1.status_code == 200, r1.text
    s1 = r1.json()["settlement_id"]

    r2 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-07",
            "petty_cash_index_id": pc_id,
            "keterangan": "",
            "lines": [
                {
                    "tanggal_nota": "2026-10-07",
                    "no_nota": "N-002",
                    "keterangan": "Tinta",
                    "nominal": 50000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r2.status_code == 200, r2.text
    s2 = r2.json()["settlement_id"]

    with db() as c:
        pc1 = c.execute("SELECT keterangan FROM petty_cash WHERE index_id=? AND branch_id=?", (s1, branch_id)).fetchone()
        jh1 = c.execute("SELECT keterangan FROM journal_header WHERE kode=? AND branch_id=?", (s1, branch_id)).fetchone()
        pc2 = c.execute("SELECT keterangan FROM petty_cash WHERE index_id=? AND branch_id=?", (s2, branch_id)).fetchone()
        jh2 = c.execute("SELECT keterangan FROM journal_header WHERE kode=? AND branch_id=?", (s2, branch_id)).fetchone()

    assert pc1["keterangan"] == "Beli ATK"
    assert jh1["keterangan"] == "Beli ATK"
    assert not pc2["keterangan"].lower().endswith(" nd")
    assert not jh2["keterangan"].lower().endswith(" nd")
    assert pc2["keterangan"] == "Pertanggungjawaban Kas Kecil: EMP"
    assert jh2["keterangan"] == "Pertanggungjawaban Kas Kecil: EMP"


def test_f05a05_refund_global_physical_cash_and_non_cash_guards(clean_env):
    client, branch_id = clean_env
    _create_and_disburse_advance(client, "2026-10-05", 300000)

    # 1. Refund ke Kas Fisik berbasis ROLE_CASH_PHYSICAL (tidak ada di bank_accounts)
    r_phys = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-FISIK",
            "nominal": 50000,
        },
    )
    assert r_phys.status_code == 200, r_phys.text
    body_phys = r_phys.json()
    assert body_phys["ok"] is True
    assert body_phys["kode"] == body_phys["journal_kode"]
    jnl_phys = body_phys["journal_kode"]

    # 2. Refund ke Kas Utama (settings.akun_kas) dan sumber_dana CASH
    r_set = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-SET",
            "nominal": 25000,
        },
    )
    assert r_set.status_code == 200, r_set.text

    r_sd = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-SD",
            "nominal": 25000,
        },
    )
    assert r_sd.status_code == 200, r_sd.text

    with db() as c:
        lines_phys = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (jnl_phys,),
        ).fetchall()
        assert len(lines_phys) == 2
        assert lines_phys[0]["coa_kode"] == "X-KAS-FISIK"
        assert lines_phys[0]["debit"] == 5000000 and lines_phys[0]["kredit"] == 0
        assert lines_phys[1]["coa_kode"] == "X-KKC-01"
        assert lines_phys[1]["debit"] == 0 and lines_phys[1]["kredit"] == 5000000
        assert _sum_gl_balance_sen(c, "X-KKC-01", branch_id) == _sum_petty_cash_subledger_open_sen(c, branch_id)

    # 3. Guard fail-closed untuk COA non-kas/bank
    for bad_coa in ("X-BBN-01", "X-HTG-01", "X-IND-01", "X-KTR-01", "X-NON-01", "X-KKC-01", "X-BANK-OFF"):
        r_bad = client.post(
            "/api/petty-cash/refund-global",
            json={
                "pemegang_employee_kode": "EMP-SYN-01",
                "akun_tujuan_kode": bad_coa,
                "nominal": 10000,
            },
        )
        assert r_bad.status_code == 400, f"Expected 400 for {bad_coa}, got {r_bad.status_code}: {r_bad.text}"

    # 4. Guard mismatch ref_bank_index vs akun_tujuan_kode
    with db() as c:
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, periode, branch_id) "
            "VALUES('BS-MISMATCH-01', 1, '2026-10-10', 'Setor mismatch', 1000000, 'CR', 1000000, '2026-10', ?)",
            (branch_id,),
        )
    r_mm = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-FISIK",
            "nominal": 10000,
            "ref_bank_index": "BS-MISMATCH-01",
        },
    )
    assert r_mm.status_code == 400, r_mm.text
    with db() as c:
        bs = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-MISMATCH-01'").fetchone()
        assert bs["status"] == "STAGING" and bs["ref_module"] == "" and bs["ref_kode"] == ""


def test_f05a05_refund_global_period_lock_and_date_cutoff(clean_env):
    client, branch_id = clean_env
    env_sep = _create_and_disburse_advance(client, "2026-09-10", 100000, "Uang muka Sep")
    with db() as c:
        c.execute(
            "INSERT INTO period_lock(periode, branch_id, status) VALUES('2026-09', ?, 'LOCKED')",
            (branch_id,),
        )

    r_locked = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 50000,
            "tanggal": "2026-09-15",
        },
    )
    assert r_locked.status_code in (400, 403), r_locked.text
    with db() as c:
        pc_sep = c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env_sep,)).fetchone()
        assert pc_sep["status"] == "OUTSTANDING"
        assert c.execute("SELECT COUNT(*) AS cnt FROM petty_cash_lines WHERE petty_cash_index_id=?", (env_sep,)).fetchone()["cnt"] == 0
        assert c.execute("SELECT COUNT(*) AS cnt FROM journal_header WHERE source_type='petty_cash_refund'").fetchone()["cnt"] == 0

    # Cut-off tanggal: amplop masa depan (2026-11-20) tidak boleh tersedot oleh refund 2026-10-15
    env_nov = _create_and_disburse_advance(client, "2026-11-20", 100000, "Uang muka Nov")
    r_over = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 150000,
            "tanggal": "2026-10-15",
        },
    )
    assert r_over.status_code == 400, r_over.text

    r_ok = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 100000,
            "tanggal": "2026-10-15",
        },
    )
    assert r_ok.status_code == 200, r_ok.text
    with db() as c:
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env_sep,)).fetchone()["status"] == "LUNAS"
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env_nov,)).fetchone()["status"] == "OUTSTANDING"
        assert c.execute("SELECT COUNT(*) AS cnt FROM petty_cash_lines WHERE petty_cash_index_id=?", (env_nov,)).fetchone()["cnt"] == 0


def test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile(clean_env):
    client, branch_id = clean_env
    env1 = _create_and_disburse_advance(client, "2026-10-02", 100000, "Amplop 1")
    env2 = _create_and_disburse_advance(client, "2026-10-03", 100000, "Amplop 2")

    # Pertanggungjawaban 30.000 pada env1 -> sisa env1 70.000, env2 100.000
    r_ptj = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-04",
            "petty_cash_index_id": env1,
            "keterangan": "Beli solar",
            "lines": [
                {
                    "tanggal_nota": "2026-10-04",
                    "no_nota": "N-SLR",
                    "keterangan": "Solar",
                    "nominal": 30000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r_ptj.status_code == 200, r_ptj.text

    with db() as c:
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, periode, branch_id) "
            "VALUES('BS-CR-01', 1, '2026-10-10', 'Refund KK', 12000000, 'CR', 12000000, '2026-10', ?)",
            (branch_id,),
        )

    r_ref = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 120000,
            "ref_bank_index": "BS-CR-01",
            "tanggal": "2026-10-10",
        },
    )
    assert r_ref.status_code == 200, r_ref.text
    refund_kode = r_ref.json()["kode"]

    with db() as c:
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env1,)).fetchone()["status"] == "LUNAS"
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env2,)).fetchone()["status"] == "PARTIAL"
        bs_before = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-CR-01'").fetchone()
        assert bs_before["status"] == "POSTED" and bs_before["ref_module"] == "petty_cash_refund" and bs_before["ref_kode"] == refund_kode

    # Void refund via endpoint resmi
    r_void = client.delete(f"/api/petty-cash/refund/{refund_kode}")
    assert r_void.status_code == 200, r_void.text

    with db() as c:
        jh_orig = c.execute("SELECT is_void FROM journal_header WHERE kode=? AND branch_id=?", (refund_kode, branch_id)).fetchone()
        jh_rev = c.execute("SELECT kode, is_void, reversal_of_kode FROM journal_header WHERE kode=? AND branch_id=?", (f"REV-{refund_kode}", branch_id)).fetchone()
        assert jh_orig["is_void"] == 1
        assert jh_rev is not None and jh_rev["is_void"] == 0 and jh_rev["reversal_of_kode"] == refund_kode

        rev_jl = c.execute(
            "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k FROM journal_lines WHERE header_kode=?",
            (f"REV-{refund_kode}",),
        ).fetchone()
        assert rev_jl["d"] == 12000000 and rev_jl["k"] == 12000000

        # Append-only petty_cash_lines: baris asli masih ada + baris kontra negatif ada dengan link_02=''
        orig_pl = c.execute(
            "SELECT petty_cash_index_id, nominal, link_02 FROM petty_cash_lines WHERE no_nota=? ORDER BY petty_cash_index_id",
            (refund_kode,),
        ).fetchall()
        rev_pl = c.execute(
            "SELECT petty_cash_index_id, nominal, link_02 FROM petty_cash_lines WHERE no_nota=? ORDER BY petty_cash_index_id",
            (f"REV-{refund_kode}",),
        ).fetchall()
        assert [(r["petty_cash_index_id"], r["nominal"], r["link_02"]) for r in orig_pl] == [
            (env1, 7000000, "REFUND"),
            (env2, 5000000, "REFUND"),
        ]
        assert [(r["petty_cash_index_id"], r["nominal"], r["link_02"]) for r in rev_pl] == [
            (env1, -7000000, ""),
            (env2, -5000000, ""),
        ]

        # Status amplop pulih & GL-SL 0 sen
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env1,)).fetchone()["status"] == "PARTIAL"
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env2,)).fetchone()["status"] == "OUTSTANDING"
        gl_bal = _sum_gl_balance_sen(c, "X-KKC-01", branch_id)
        sl_bal = _sum_petty_cash_subledger_open_sen(c, branch_id)
        assert gl_bal == 17000000
        assert sl_bal == 17000000
        assert gl_bal - sl_bal == 0

        # Klaim bank_statements kembali STAGING
        bs_after = c.execute("SELECT status, ref_module, ref_kode, link_02 FROM bank_statements WHERE index_id='BS-CR-01'").fetchone()
        assert bs_after["status"] == "STAGING" and bs_after["ref_module"] == "" and bs_after["ref_kode"] == "" and bs_after["link_02"] is None

        # Audit log tercatat
        aud = c.execute(
            "SELECT action FROM audit_log WHERE table_name='journal_header' AND record_id=?",
            (refund_kode,),
        ).fetchone()
        assert aud is not None and aud["action"] == "UPDATE"

    # Double-void ditolak 400
    r_double = client.delete(f"/api/petty-cash/refund/{refund_kode}")
    assert r_double.status_code == 400, r_double.text

    # Setelah refund di-void, env2 (OUTSTANDING) bisa di-void normal dan env1 bisa dipertanggungjawabkan lagi
    r_del_env2 = client.delete(f"/api/petty-cash/{env2}")
    assert r_del_env2.status_code == 200, r_del_env2.text

    r_ptj2 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-12",
            "petty_cash_index_id": env1,
            "keterangan": "Pelunasan sisa",
            "lines": [
                {
                    "tanggal_nota": "2026-10-12",
                    "no_nota": "N-002",
                    "keterangan": "Oli",
                    "nominal": 70000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r_ptj2.status_code == 200, r_ptj2.text
    with db() as c:
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env1,)).fetchone()["status"] == "LUNAS"
        assert _sum_gl_balance_sen(c, "X-KKC-01", branch_id) == 0
        assert _sum_petty_cash_subledger_open_sen(c, branch_id) == 0


def test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard(clean_env):
    client, branch_id = clean_env
    _create_and_disburse_advance(client, "2026-10-04", 80000, "Advance Okt")
    r_ref_oct = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 80000,
            "tanggal": "2026-10-12",
        },
    )
    assert r_ref_oct.status_code == 200, r_ref_oct.text
    ref_oct_kode = r_ref_oct.json()["kode"]

    with db() as c:
        c.execute(
            "INSERT INTO bank_statements("
            "index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, "
            "ref_module, ref_kode, status, periode, posted_at, link_02, branch_id"
            ") VALUES("
            "'BS-JNL-OCT', 1, '2026-10-12', 'Matched via Recon', 8000000, 'CR', 8000000, "
            "'journal', ?, 'POSTED', '2026-10', '2026-10-12 10:00:00', 'RECON-MATCH', ?)",
            (ref_oct_kode, branch_id),
        )
        c.execute(
            "INSERT INTO bank_reconciliation_header("
            "kode, account_id, periode, period_start, period_end, status, prepared_at, prepared_by, branch_id"
            ") VALUES('BRH-2026-10', 1, '2026-10', '2026-10-01', '2026-10-31', 'FINALIZED', '2026-10-31 17:00:00', 'admin', ?)",
            (branch_id,),
        )

    r_fin = client.delete(f"/api/petty-cash/refund/{ref_oct_kode}")
    assert r_fin.status_code == 409, r_fin.text

    # Periode non-finalized: matched via ref_module='journal' + link_02 harus ter-unclaim bersih
    _create_and_disburse_advance(client, "2026-11-04", 60000, "Advance Nov")
    r_ref_nov = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 60000,
            "tanggal": "2026-11-12",
        },
    )
    assert r_ref_nov.status_code == 200, r_ref_nov.text
    ref_nov_kode = r_ref_nov.json()["kode"]

    with db() as c:
        c.execute(
            "INSERT INTO bank_statements("
            "index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, "
            "ref_module, ref_kode, status, periode, posted_at, link_02, branch_id"
            ") VALUES("
            "'BS-JNL-NOV', 1, '2026-11-12', 'Matched Recon Nov', 6000000, 'CR', 6000000, "
            "'journal', ?, 'POSTED', '2026-11', '2026-11-12 10:00:00', 'RECON-MATCH', ?)",
            (ref_nov_kode, branch_id),
        )

    r_void_nov = client.delete(f"/api/petty-cash/refund/{ref_nov_kode}")
    assert r_void_nov.status_code == 200, r_void_nov.text
    with db() as c:
        bs_nov = c.execute("SELECT status, ref_module, ref_kode, link_02 FROM bank_statements WHERE index_id='BS-JNL-NOV'").fetchone()
        assert bs_nov["status"] == "STAGING" and bs_nov["ref_module"] == "" and bs_nov["ref_kode"] == "" and bs_nov["link_02"] is None


def test_f05a05_cascade_void_parent_after_separate_refund_void(clean_env):
    client, branch_id = clean_env
    env = _create_and_disburse_advance(client, "2026-10-05", 90000, "Advance cascade")
    r_ref = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-FISIK",
            "nominal": 90000,
            "tanggal": "2026-10-06",
        },
    )
    assert r_ref.status_code == 200, r_ref.text
    ref_kode = r_ref.json()["kode"]

    r_vref = client.delete(f"/api/petty-cash/refund/{ref_kode}")
    assert r_vref.status_code == 200, r_vref.text

    with db() as c:
        res_cas = petty_cash_api.cascade_void_petty_cash(c, env, branch_id, "tester_w2b3", reason="Cascade test")
        assert res_cas["ok"] is True
        assert c.execute("SELECT is_void, status FROM petty_cash WHERE index_id=?", (env,)).fetchone()["is_void"] == 1
        assert _sum_gl_balance_sen(c, "X-KKC-01", branch_id) == 0
        assert _sum_petty_cash_subledger_open_sen(c, branch_id) == 0
