import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.database as core_database
import core.reconciliation_service as recon_svc
import routes.misc_api as misc_api
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.journal_service import JournalLine, JournalPayload, write_journal
from core.reconciliation_service import execute_quick_adjustment
from migrations.runner import _create_database, _seed_data


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) "
        "VALUES (10001, 'HQ1B', 'Kantor Pusat Wave 1B', 1)"
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10001')")
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'W1B' WHERE is_active = 1")

    cats = [
        ("AST", "Aset", "D", "BS", 1),
        ("LIA", "Liabilitas", "K", "BS", 2),
        ("REV", "Pendapatan", "K", "PL", 3),
        ("EXP", "Beban", "D", "PL", 4),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 10001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {r["kode"]: r["id"] for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()}

    # Sengaja menyertakan kode COA non-konvensional ('9101' BS dan '1801' PL) untuk
    # memastikan penentuan BS vs PL berasal dari coa_categories.report_type, bukan prefix digit.
    coas = [
        ("10201", "Bank Operasional", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("11501", "PPN Masukan", cat_ids["AST"], None),
        ("20101", "Hutang Usaha", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("9101", "Aset Titipan Non-Prefix", cat_ids["AST"], None),
        ("40101", "Pendapatan Proyek", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("40201", "Pendapatan Jasa Giro", cat_ids["REV"], "ROLE_REVENUE_OTHER"),
        ("60101", "Beban Administrasi Bank", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
        ("1801", "Beban Proyek Non-Prefix", cat_ids["EXP"], "ROLE_EXPENSE_OTHER"),
    ]
    for kode, nama, cid, anc1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cid, anc1),
        )

    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_kas', '10201')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_hutang', '20101')")

    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRJ-ACT', 'Proyek Aktif', 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRJ-EXP', 'Proyek Eksplisit', 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRJ-ZMB', 'Proyek Nonaktif', 'Selesai', 0, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, is_active, branch_id) "
        "VALUES ('VND-W1B', 'Vendor Uji W1B', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-W1B-01', 'Bank Uji W1B', '10101010', 'PT Wave 1B', '10201', 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("wave1b_pl_cc_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_wave1b_cc.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def test_wave1b_a_write_journal_header_cost_center_fallback_pl_only():
    """(a) Fallback payload.cost_center hanya mengisi baris COA bertipe report_type == 'PL', bukan 'BS'."""
    with db() as c:
        c.begin_write()
        j_kode = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-15",
                no_dokumen="JRN-W1B-MIX",
                modul="AP",
                keterangan="Faktur campur PL & BS",
                cost_center="PRJ-ACT",
                source_type="purchase_invoices",
                source_kode="PI-W1B-01",
                created_by="akuntan_w1b",
                lines=[
                    JournalLine(coa_kode="1801", debit=Decimal("1000000.00"), keterangan="Beban PL non-prefix"),
                    JournalLine(coa_kode="11501", debit=Decimal("110000.00"), keterangan="PPN Masukan BS"),
                    JournalLine(coa_kode="20101", kredit=Decimal("900000.00"), keterangan="Hutang BS", vendor_kode="VND-W1B"),
                    JournalLine(coa_kode="9101", kredit=Decimal("110000.00"), keterangan="Titipan BS non-prefix"),
                    JournalLine(coa_kode="40101", kredit=Decimal("100000.00"), keterangan="Pendapatan PL"),
                ],
            ),
        )
        rows = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (j_kode,),
        ).fetchall()

    by_coa = {r["coa_kode"]: r["cost_center"] for r in rows}
    assert by_coa["1801"] == "PRJ-ACT"
    assert by_coa["40101"] == "PRJ-ACT"
    assert by_coa["11501"] is None
    assert by_coa["20101"] is None
    assert by_coa["9101"] is None


def test_wave1b_b_write_journal_respects_explicit_line_cost_center():
    """(b) line.cost_center eksplisit tetap dihormati; hanya fallback kosong yang dibatasi ke PL."""
    with db() as c:
        c.begin_write()
        j_kode = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-15",
                no_dokumen="JRN-W1B-EXP",
                modul="JU",
                keterangan="Baris eksplisit vs fallback",
                cost_center="PRJ-ACT",
                source_type="journal_api",
                source_kode="JRN-W1B-EXP",
                created_by="akuntan_w1b",
                lines=[
                    JournalLine(coa_kode="60101", debit=Decimal("500000.00"), cost_center="PRJ-EXP", keterangan="PL eksplisit"),
                    JournalLine(coa_kode="1801", debit=Decimal("200000.00"), cost_center="", keterangan="PL fallback"),
                    JournalLine(coa_kode="10201", kredit=Decimal("400000.00"), cost_center="PRJ-EXP", keterangan="BS eksplisit"),
                    JournalLine(coa_kode="9101", kredit=Decimal("300000.00"), cost_center="", keterangan="BS fallback kosong"),
                ],
            ),
        )
        rows = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (j_kode,),
        ).fetchall()

    by_coa = {r["coa_kode"]: r["cost_center"] for r in rows}
    assert by_coa["60101"] == "PRJ-EXP"
    assert by_coa["1801"] == "PRJ-ACT"
    assert by_coa["10201"] == "PRJ-EXP"
    assert by_coa["9101"] is None


def test_wave1b_zombie_cost_center_guard_preserved():
    """Guard zombie cost_center tetap aktif untuk payload.cost_center (meski semua baris BS) maupun line.cost_center."""
    with db() as c:
        with pytest.raises(HTTPException) as exc_hdr:
            write_journal(
                c,
                JournalPayload(
                    tanggal="2026-11-15",
                    no_dokumen="JRN-W1B-ZMB1",
                    modul="JU",
                    keterangan="Zombie header pada baris BS",
                    cost_center="PRJ-ZMB",
                    source_type="journal_api",
                    source_kode="JRN-W1B-ZMB1",
                    created_by="akuntan_w1b",
                    lines=[
                        JournalLine(coa_kode="9101", debit=Decimal("100000.00")),
                        JournalLine(coa_kode="10201", kredit=Decimal("100000.00")),
                    ],
                ),
            )
        assert exc_hdr.value.status_code == 400
        assert "Zombie" in str(exc_hdr.value.detail)

        with pytest.raises(HTTPException) as exc_line:
            write_journal(
                c,
                JournalPayload(
                    tanggal="2026-11-15",
                    no_dokumen="JRN-W1B-ZMB2",
                    modul="JU",
                    keterangan="Zombie line",
                    source_type="journal_api",
                    source_kode="JRN-W1B-ZMB2",
                    created_by="akuntan_w1b",
                    lines=[
                        JournalLine(coa_kode="60101", debit=Decimal("100000.00"), cost_center="PRJ-ZMB"),
                        JournalLine(coa_kode="10201", kredit=Decimal("100000.00")),
                    ],
                ),
            )
        assert exc_line.value.status_code == 400
        assert "Zombie" in str(exc_line.value.detail)


def test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs():
    """(c) Quick Adjust dengan cost_center ke akun lawan PL: baris PL mendapat cost_center, baris Bank BS kosong."""
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-W1B-CR', 1, '2026-11-15', 'Jasa Giro Proyek', 5000000, 'CR', 105000000, 'STAGING', '2026-11', 10001)"
        )
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-W1B-DB', 1, '2026-11-16', 'Biaya Admin Transfer Proyek', 2500000, 'DB', 102500000, 'STAGING', '2026-11', 10001)"
        )

    res_cr = execute_quick_adjustment(
        bank_line_kode="STMT-W1B-CR",
        contra_coa_kode="40201",
        keterangan="Jasa giro",
        cost_center="PRJ-ACT",
        user_name="akuntan_w1b",
    )
    res_db = execute_quick_adjustment(
        bank_line_kode="STMT-W1B-DB",
        contra_coa_kode="60101",
        keterangan="Biaya admin",
        cost_center="PRJ-ACT",
        user_name="akuntan_w1b",
    )

    with db() as c:
        rows_cr = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_cr["journal_kode"],),
        ).fetchall()
        rows_db = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_db["journal_kode"],),
        ).fetchall()

    map_cr = {r["coa_kode"]: r["cost_center"] for r in rows_cr}
    map_db = {r["coa_kode"]: r["cost_center"] for r in rows_db}
    assert map_cr["10201"] is None
    assert map_cr["40201"] == "PRJ-ACT"
    assert map_db["10201"] is None
    assert map_db["60101"] == "PRJ-ACT"


def test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center():
    """(d) Quick Adjust menolak akun lawan BS via guard, dan pembentuk baris Quick Adjust untuk BS mengosongkan cost_center pada kedua baris."""
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-W1B-BS', 1, '2026-11-17', 'Mutasi akun BS', 1000000, 'DB', 101500000, 'STAGING', '2026-11', 10001)"
        )

    # Guard Quick Adjust tetap menolak akun lawan BS
    with pytest.raises(ValueError, match="ditolak untuk Quick Adjustment"):
        execute_quick_adjustment(
            bank_line_kode="STMT-W1B-BS",
            contra_coa_kode="9101",
            keterangan="Harus ditolak guard",
            cost_center="PRJ-ACT",
            user_name="akuntan_w1b",
        )

    # Pembentuk baris Quick Adjust terhadap report_type='BS' wajib mengosongkan cost_center di kedua baris
    build_fn = getattr(recon_svc, "_build_quick_adjust_lines", None)
    assert build_fn is not None, "_build_quick_adjust_lines harus tersedia untuk penegakan BS vs PL eksplisit"
    lines_bs = build_fn(
        arah="DB",
        bank_coa_kode="10201",
        contra_coa_kode="9101",
        contra_report_type="BS",
        nominal_dec=Decimal("10000.00"),
        memo="Uji BS contra",
        cost_center="PRJ-ACT",
    )
    with db() as c:
        c.begin_write()
        j_kode = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-17",
                no_dokumen="JRN-W1B-QABS",
                modul="JU",
                lines=lines_bs,
                keterangan="Uji BS contra",
                cost_center="PRJ-ACT",
                source_type="bank_statements",
                source_kode="STMT-W1B-BS-SIM",
                created_by="akuntan_w1b",
            ),
        )
        rows = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (j_kode,),
        ).fetchall()

    map_bs = {r["coa_kode"]: r["cost_center"] for r in rows}
    assert map_bs["10201"] is None
    assert map_bs["9101"] is None
