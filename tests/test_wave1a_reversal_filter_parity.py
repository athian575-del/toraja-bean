import shutil
import sqlite3
from decimal import Decimal

import pytest

import core.database as core_database
import core.journal_service as core_journal_service
import routes.dashboard_api as dashboard_api
import routes.misc_api as misc_api
import routes.saldo_awal_api as saldo_awal_api
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.money import to_sen
from core.reconciliation_service import (
    _resolve_statement_journal_line,
    execute_batch_match,
    execute_manual_match,
    finalize_bank_reconciliation,
    get_manual_match_candidates,
    get_reconciliation_report,
    suggest_auto_matches,
)
from gl_engine.reports import commercial_tax_summary, general_ledger, trial_balance
from gl_engine.statements import build_profit_loss
from migrations.runner import _create_database, _seed_data


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10001, 'HQW1A', 'Kantor Pusat Wave1A', 1)"
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10001')")
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'W1A' WHERE is_active = 1")

    cats = [
        ("AST", "Aset", "D", "BS", 1),
        ("LIA", "Liabilitas", "K", "BS", 2),
        ("EKU", "Ekuitas", "K", "BS", 3),
        ("REV", "Pendapatan", "K", "PL", 4),
        ("EXP", "Beban", "D", "PL", 5),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 10001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {r["kode"]: r["id"] for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()}

    coas = [
        ("10101", "Kas Operasional", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("10201", "Bank Operasional", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("10202", "Bank Cadangan", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("11201", "Piutang Usaha", cat_ids["AST"], "ROLE_RECEIVABLE_TRADE"),
        ("11501", "PPN Masukan", cat_ids["AST"], None),
        ("11502", "PPh 23 Dibayar Dimuka", cat_ids["AST"], None),
        ("20101", "Hutang Usaha", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("21501", "Utang PPN Keluaran", cat_ids["LIA"], None),
        ("21502", "Utang PB1 Daerah", cat_ids["LIA"], None),
        ("30101", "Modal Disetor", cat_ids["EKU"], "ROLE_EQUITY_CAPITAL"),
        ("40101", "Pendapatan Penjualan", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("60101", "Beban Operasional", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
    ]
    for kode, nama, cid, anc1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cid, anc1),
        )

    settings_kv = [
        ("akun_kas", "10101"),
        ("akun_kas_kecil", "10101"),
        ("akun_piutang", "11201"),
        ("akun_hutang", "20101"),
        ("akun_ppn_masukan", "11501"),
        ("akun_ppn_keluaran", "21501"),
        ("akun_pph_dibayar_dimuka", "11502"),
        ("akun_pb1_terutang", "21502"),
    ]
    for sk, sv in settings_kv:
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (sk, sv))

    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-W1A-01', 'Bank Uji 1', '1110001', 'PT Wave1A', '10201', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (2, 'BNK-W1A-02', 'Bank Uji 2', '2220002', 'PT Wave1A', '10202', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, is_active, branch_id) VALUES ('VND-W1A', 'Vendor Uji', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, is_active, branch_id) VALUES ('CST-W1A', 'Customer Uji', 1, 10001)"
    )
    for tjk, tjl in (("PPN", "PPN"), ("PPH", "PPh"), ("PB1", "PB1")):
        adapter.execute(
            "INSERT OR IGNORE INTO tax_jenis(kode, label, requires_pkp, is_active) VALUES (?, ?, 0, 1)",
            (tjk, tjl),
        )
    adapter.execute(
        "INSERT OR REPLACE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPN11-IN', 'PPN Masukan 11%', 'PPN', 1100, '11501', '2026-01-01', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR REPLACE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PB1-10', 'PB1 10%', 'PB1', 1000, '21502', '2026-01-01', 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("wave1a_rev_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_wave1a.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _post_bank_jrn(c, *, tanggal: str, coa_bank: str, debit_rp: str, kredit_rp: str, contra_coa: str, memo: str, source_kode: str) -> tuple[str, int]:
    j_kode = write_journal(
        c,
        JournalPayload(
            tanggal=tanggal,
            no_dokumen=f"JRN-{source_kode}",
            modul="JU",
            keterangan=memo,
            source_type="manual_test",
            source_kode=source_kode,
            created_by="akuntan_w1a",
            lines=[
                JournalLine(coa_kode=coa_bank, debit=Decimal(debit_rp), kredit=Decimal(kredit_rp), keterangan=memo),
                JournalLine(coa_kode=contra_coa, debit=Decimal(kredit_rp), kredit=Decimal(debit_rp), keterangan=memo),
            ],
        ),
    )
    jl = c.execute(
        "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=?",
        (j_kode, coa_bank),
    ).fetchone()
    return j_kode, int(jl["id"])


def test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match(monkeypatch):
    with db() as c:
        c.begin_write()
        j_orig, _ = _post_bank_jrn(
            c,
            tanggal="2026-10-15",
            coa_bank="10201",
            debit_rp="1000000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Penerimaan salah catat",
            source_kode="MATCH-ORIG-1",
        )

    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-05")
    with db() as c:
        c.begin_write()
        rev_kode = void_journal(c, no_dokumen=j_orig, reason="Void lintas bulan", void_by="akuntan_w1a")
        rev_line = c.execute(
            "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode='10201'",
            (rev_kode,),
        ).fetchone()
        rev_line_id = int(rev_line["id"])

        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-REV-01', 1, '2026-11-05', 'Mutasi keluar uji reversal', 100000000, 'DB', 0, 'STAGING', '2026-11', 10001)"
        )

    auto = suggest_auto_matches(account_id=1, periode="2026-11", tolerance_days=5)
    assert auto["suggestions"] == [], f"Baris reversal lolos suggest_auto_matches: {auto}"
    assert auto["no_match"] == 1

    manual = get_manual_match_candidates("STMT-REV-01", tolerance_days=5, account_id=1, periode="2026-11")
    assert manual == [], f"Baris reversal lolos get_manual_match_candidates: {manual}"

    with pytest.raises(ValueError, match="tidak valid"):
        execute_manual_match("STMT-REV-01", rev_kode, rev_line_id)

    with pytest.raises(ValueError, match="tidak valid"):
        execute_batch_match([{"bank_line_kode": "STMT-REV-01", "journal_kode": rev_kode, "journal_line_id": rev_line_id}])

    # Uji _resolve_statement_journal_line (baris ~808) saat ref_module != 'journal' dan ref_kode == orig_kode
    with db() as c:
        resolved = _resolve_statement_journal_line(
            c,
            {
                "status": "POSTED",
                "ref_module": "payment_in_header",
                "ref_kode": j_orig,
                "arah": "DB",
                "nominal": 100_000_000,
                "link_02": None,
            },
            coa_kode="10201",
            branch_id=10001,
        )
    assert resolved is None, f"_resolve_statement_journal_line meloloskan reversal: {resolved}"


def test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void(monkeypatch):
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (10001, '10201', '2026', 500000000, 0)"
        )
        c.execute(
            "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (10001, '30101', '2026', 0, 500000000)"
        )
        j_oct_match, jl_oct_match = _post_bank_jrn(
            c,
            tanggal="2026-10-10",
            coa_bank="10201",
            debit_rp="2000000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Setoran terkonfirmasi Okt",
            source_kode="OCT-MATCH",
        )
        j_oct_void_cross, _ = _post_bank_jrn(
            c,
            tanggal="2026-10-15",
            coa_bank="10201",
            debit_rp="1000000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Salah catat Okt divoid Nov",
            source_kode="OCT-CROSS",
        )
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-OCT-1', 1, '2026-10-10', 'Setoran Okt', 200000000, 'CR', 700000000, 'STAGING', '2026-10', 10001)"
        )
    assert execute_manual_match("STMT-OCT-1", j_oct_match, jl_oct_match) is True

    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-05")
    with db() as c:
        c.begin_write()
        void_journal(c, no_dokumen=j_oct_void_cross, reason="Koreksi lintas bulan", void_by="akuntan_w1a")
        j_nov_match, jl_nov_match = _post_bank_jrn(
            c,
            tanggal="2026-11-10",
            coa_bank="10201",
            debit_rp="500000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Setoran Nov",
            source_kode="NOV-MATCH",
        )
        j_nov_intra, _ = _post_bank_jrn(
            c,
            tanggal="2026-11-12",
            coa_bank="10201",
            debit_rp="300000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Salah catat Nov divoid Nov",
            source_kode="NOV-INTRA",
        )
    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-15")
    with db() as c:
        c.begin_write()
        void_journal(c, no_dokumen=j_nov_intra, reason="Void intra bulan", void_by="akuntan_w1a")
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-NOV-1', 1, '2026-11-10', 'Setoran Nov', 50000000, 'CR', 750000000, 'STAGING', '2026-11', 10001)"
        )
    assert execute_manual_match("STMT-NOV-1", j_nov_match, jl_nov_match) is True

    # Verifikasi Bulan M (2026-10) LIVE + FINALIZED vs GL
    with db() as c:
        gl_oct = general_ledger(c, coa_kode="10201", start_date="2026-10-01", end_date="2026-10-31", branch_id=10001)
        rep_oct = get_reconciliation_report(c, account_id=1, periode="2026-10", branch_id=10001)
    assert rep_oct["book_opening_balance_sen"] == to_sen(gl_oct["saldo_awal"])
    assert rep_oct["book_closing_balance_sen"] == to_sen(gl_oct["saldo_akhir"])
    assert rep_oct["difference_sen"] == 0

    fin_oct = finalize_bank_reconciliation(
        account_id=1,
        periode="2026-10",
        prepared_by="akuntan_w1a",
        approved_by="auditor_w1a",
        notes="Rekon Okt lintas bulan",
    )
    assert fin_oct["book_opening_balance"] == to_sen(gl_oct["saldo_awal"])
    assert fin_oct["book_closing_balance"] == to_sen(gl_oct["saldo_akhir"])
    assert fin_oct["difference"] == 0

    # Verifikasi Bulan M+1 (2026-11) LIVE vs GL (prior includes OCT-CROSS, book_rows includes REV of OCT-CROSS, intra-month Nov void excluded)
    with db() as c:
        gl_nov = general_ledger(c, coa_kode="10201", start_date="2026-11-01", end_date="2026-11-30", branch_id=10001)
        rep_nov = get_reconciliation_report(c, account_id=1, periode="2026-11", branch_id=10001)
    assert rep_nov["book_opening_balance_sen"] == to_sen(gl_nov["saldo_awal"])
    assert rep_nov["book_closing_balance_sen"] == to_sen(gl_nov["saldo_akhir"])
    assert rep_nov["book_total_dr_sen"] == to_sen(gl_nov["total_debit"])
    assert rep_nov["book_total_cr_sen"] == to_sen(gl_nov["total_kredit"])

    # Verifikasi finalize_bank_reconciliation pada rekening kedua (intra-month void di 2026-11)
    with db() as c:
        c.begin_write()
        j_b2_m, jl_b2_m = _post_bank_jrn(
            c,
            tanggal="2026-11-08",
            coa_bank="10202",
            debit_rp="400000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Masuk Bank 2",
            source_kode="B2-NOV-1",
        )
        j_b2_void, _ = _post_bank_jrn(
            c,
            tanggal="2026-11-09",
            coa_bank="10202",
            debit_rp="250000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Intra void Bank 2",
            source_kode="B2-INTRA",
        )
    with db() as c:
        c.begin_write()
        void_journal(c, no_dokumen=j_b2_void, reason="Intra void", void_by="akuntan_w1a")
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-B2-1', 2, '2026-11-08', 'Masuk Bank 2', 40000000, 'CR', 40000000, 'STAGING', '2026-11', 10001)"
        )
    assert execute_manual_match("STMT-B2-1", j_b2_m, jl_b2_m) is True
    fin_b2 = finalize_bank_reconciliation(
        account_id=2,
        periode="2026-11",
        prepared_by="akuntan_w1a",
        approved_by="auditor_w1a",
        notes="Rekon Bank 2",
    )
    with db() as c:
        gl_b2 = general_ledger(c, coa_kode="10202", start_date="2026-11-01", end_date="2026-11-30", branch_id=10001)
    assert fin_b2["book_closing_balance"] == to_sen(gl_b2["saldo_akhir"])
    assert fin_b2["difference"] == 0


def test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss(monkeypatch):
    with db() as c:
        c.begin_write()
        j_rev_oct, _ = _post_bank_jrn(
            c,
            tanggal="2026-10-10",
            coa_bank="10201",
            debit_rp="3000000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Pendapatan Okt",
            source_kode="DASH-OCT-REV",
        )
        j_exp_oct_void, _ = _post_bank_jrn(
            c,
            tanggal="2026-10-15",
            coa_bank="10201",
            debit_rp="0",
            kredit_rp="1000000.00",
            contra_coa="60101",
            memo="Beban Okt divoid Nov",
            source_kode="DASH-OCT-EXP",
        )
        j_rev_nov, _ = _post_bank_jrn(
            c,
            tanggal="2026-11-12",
            coa_bank="10201",
            debit_rp="2000000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Pendapatan Nov",
            source_kode="DASH-NOV-REV",
        )
        j_intra_nov, _ = _post_bank_jrn(
            c,
            tanggal="2026-11-18",
            coa_bank="10201",
            debit_rp="0",
            kredit_rp="500000.00",
            contra_coa="60101",
            memo="Beban Nov divoid Nov",
            source_kode="DASH-NOV-INTRA",
        )

    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-05")
    with db() as c:
        c.begin_write()
        void_journal(c, no_dokumen=j_exp_oct_void, reason="Void beban lintas bulan", void_by="akuntan_w1a")

    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-20")
    with db() as c:
        c.begin_write()
        void_journal(c, no_dokumen=j_intra_nov, reason="Void beban intra bulan", void_by="akuntan_w1a")

    dash = dashboard_api.get_dashboard(year="2026")
    assert dash["trx_count"] == 2
    assert {r["kode"] for r in dash["recent"]} == {j_rev_oct, j_rev_nov}
    assert all(not (r.get("reversal_of_kode") or "") for r in dash["recent"])

    by_bln = {m["bln"]: m for m in dash["monthly"]}
    with db() as c:
        pl_10 = build_profit_loss(trial_balance(c, "2026", "10", branch_id=10001, exclude_closing=True), cumulative=False)
        pl_11 = build_profit_loss(trial_balance(c, "2026", "11", branch_id=10001, exclude_closing=True), cumulative=False)

    gl_rev_10 = pl_10["pendapatan"]["total"] + pl_10["pendapatan_lain"]["total"]
    gl_exp_10 = pl_10["hpp"]["total"] + pl_10["beban_operasional"]["total"] + pl_10["beban_lain"]["total"]
    gl_rev_11 = pl_11["pendapatan"]["total"] + pl_11["pendapatan_lain"]["total"]
    gl_exp_11 = pl_11["hpp"]["total"] + pl_11["beban_operasional"]["total"] + pl_11["beban_lain"]["total"]

    assert by_bln["10"]["pendapatan"] == gl_rev_10 == Decimal("3000000.00")
    assert by_bln["10"]["beban"] == gl_exp_10 == Decimal("1000000.00")
    assert by_bln["11"]["pendapatan"] == gl_rev_11 == Decimal("2000000.00")
    assert by_bln["11"]["beban"] == gl_exp_11 == Decimal("-1000000.00")
    assert dash["revenue"] == Decimal("5000000.00")
    assert dash["expenses"] == Decimal("0.00")


def test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows(monkeypatch):
    with db() as c:
        c.begin_write()
        _post_bank_jrn(
            c,
            tanggal="2026-10-10",
            coa_bank="10201",
            debit_rp="500000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Aktif 1",
            source_kode="SA-ACT-1",
        )
        j_void_1, _ = _post_bank_jrn(
            c,
            tanggal="2026-10-12",
            coa_bank="10201",
            debit_rp="250000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Divoid 1",
            source_kode="SA-VOID-1",
        )
        j_void_only, _ = _post_bank_jrn(
            c,
            tanggal="2026-10-14",
            coa_bank="10202",
            debit_rp="100000.00",
            kredit_rp="0",
            contra_coa="40101",
            memo="Satu-satunya di 10202 lalu void",
            source_kode="SA-VOID-2",
        )

    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-05")
    with db() as c:
        c.begin_write()
        void_journal(c, no_dokumen=j_void_1, reason="Void", void_by="akuntan_w1a")
        void_journal(c, no_dokumen=j_void_only, reason="Void", void_by="akuntan_w1a")

    res_10201 = saldo_awal_api.precheck_saldo_awal("10201", "2026")
    res_10202 = saldo_awal_api.precheck_saldo_awal("10202", "2026")
    assert res_10201["impact"]["tx"] == 1
    assert res_10202["impact"]["tx"] == 0


def test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void(monkeypatch):
    with db() as c:
        c.begin_write()
        # Purchase invoice di 2026-10 dengan PPN Masukan yang diposting di jurnal JRN-PI-CUT
        j_pi = write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-15",
                no_dokumen="JRN-PI-CUT",
                modul="AP",
                keterangan="Pembelian PPN Okt",
                source_type="purchase_invoices",
                source_kode="PI-CUT-01",
                created_by="akuntan_w1a",
                lines=[
                    JournalLine(coa_kode="60101", debit=Decimal("1000000.00"), kredit=Decimal("0"), keterangan="Beban"),
                    JournalLine(coa_kode="11501", debit=Decimal("110000.00"), kredit=Decimal("0"), keterangan="PPN Masukan"),
                    JournalLine(coa_kode="20101", debit=Decimal("0"), kredit=Decimal("1110000.00"), keterangan="Hutang", vendor_kode="VND-W1A"),
                ],
            ),
        )
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, journal_kode, is_active, branch_id) "
            "VALUES ('PI-CUT-01', '2026-10-15', 'VND-W1A', 100000000, 11000000, 111000000, 'OUTSTANDING', '', 1, 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, nominal, nominal_diskon, branch_id) "
            "VALUES ('PI-CUT-01', 1, '60101', 100000000, 0, 10001)"
        )
        c.execute(
            "INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) "
            "VALUES ('PI-CUT-01', 1, 'PPN11-IN', 11000000)"
        )

        # Sales invoice di 2026-10 dengan PB1 yang diposting di jurnal JRN-SI-CUT
        j_si = write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-16",
                no_dokumen="JRN-SI-CUT",
                modul="AR",
                keterangan="Penjualan PB1 Okt",
                source_type="sales_invoices",
                source_kode="SI-CUT-01",
                created_by="akuntan_w1a",
                lines=[
                    JournalLine(coa_kode="11201", debit=Decimal("550000.00"), kredit=Decimal("0"), keterangan="Piutang", customer_kode="CST-W1A"),
                    JournalLine(coa_kode="40101", debit=Decimal("0"), kredit=Decimal("500000.00"), keterangan="Penjualan"),
                    JournalLine(coa_kode="21502", debit=Decimal("0"), kredit=Decimal("50000.00"), keterangan="Pajak Daerah (PB1): 10%"),
                ],
            ),
        )
        c.execute(
            "INSERT INTO sales_invoices(kode, tanggal, customer_kode, total_before_tax, total_tax, total, status, journal_kode, is_active, branch_id) "
            "VALUES ('SI-CUT-01', '2026-10-16', 'CST-W1A', 50000000, 5000000, 55000000, 'OUTSTANDING', '', 1, 10001)"
        )
        c.execute(
            "INSERT INTO sales_invoice_lines(header_kode, id, coa_kode, nominal, nominal_diskon, branch_id) "
            "VALUES ('SI-CUT-01', 1, '40101', 50000000, 0, 10001)"
        )
        c.execute(
            "INSERT INTO sales_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) "
            "VALUES ('SI-CUT-01', 1, 'PB1-10', 5000000)"
        )

    # Void kedua jurnal di bulan berikutnya (2026-11) — pada periode Oktober kedua jurnal tetap aktif menurut historical cut-off GL
    monkeypatch.setattr(core_journal_service, "get_current_date_str", lambda: "2026-11-05")
    with db() as c:
        c.begin_write()
        void_journal(c, no_dokumen=j_pi, reason="Void lintas bulan PI", void_by="akuntan_w1a")
        void_journal(c, no_dokumen=j_si, reason="Void lintas bulan SI", void_by="akuntan_w1a")

    with db() as c:
        cts_oct = commercial_tax_summary(c, start_date="2026-10-01", end_date="2026-10-31", branch_id=10001)

    by_src = {r["source_type"]: r for r in cts_oct["data"]}
    assert by_src["PURCHASE"]["journal_kode"] == j_pi
    assert by_src["PURCHASE"]["coa_terverifikasi"] is True
    assert by_src["PURCHASE"]["status_pembebanan"] == "TERPOSTING_PPN_MASUKAN"
    assert by_src["SALES"]["journal_kode"] == j_si
    assert by_src["SALES"]["coa_terverifikasi"] is True
    assert by_src["SALES"]["coa_sumber"] == "JURNAL"
    assert cts_oct["is_reconciled"] is True
