import os
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.arus_kas_api import _collect_kas_coa, cash_flow_statement, rep_arus_kas
from routes.dashboard_api import get_dashboard
from routes.report_pdf_api import _purchase_payment_disbursement_context


HQ_BRANCH_ID = 10000
CBG_BRANCH_ID = 20000


def _build_branch_hq_bank_db(tmp_path, *, active_branch_id: int) -> str:
    db_path = str(tmp_path / "branch_hq_bank_test.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)

    # Cabang HQ (10000) dan Cabang Non-HQ (20000)
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, alamat, kota, telp, hp, is_active) "
        "VALUES(?, ?, ?, ?, ?, ?, ?, 1)",
        (HQ_BRANCH_ID, "HQ", "Kantor Pusat HQ", "Jl. Sudirman 1", "Jakarta", "021-1111", "0811-1111"),
    )
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, alamat, kota, telp, hp, is_active) "
        "VALUES(?, ?, ?, ?, ?, ?, ?, 1)",
        (CBG_BRANCH_ID, "CBG-01", "Cabang Operasional 01", "Jl. Braga 20", "Bandung", "022-2222", "0822-2222"),
    )

    # Konfigurasi Node & Akun Sistem minimal
    settings_rows = [
        ("head_branch_id", str(HQ_BRANCH_ID)),
        ("current_branch_id", str(active_branch_id)),
        ("akun_piutang", "11201"),
        ("akun_hutang", "21001"),
        ("akun_kas", "11001"),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO settings(key, value) VALUES(?, ?)",
        settings_rows,
    )

    # Kategori COA
    categories = [
        ("AST", "Aset", "D", "BS", 1),
        ("LIA", "Liabilitas", "K", "BS", 2),
        ("MOD", "Ekuitas", "K", "BS", 3),
        ("REV", "Pendapatan", "K", "PL", 4),
        ("EXP", "Beban", "D", "PL", 5),
    ]
    conn.executemany(
        "INSERT INTO coa_categories(kode, nama, normal_balance, report_type, urutan, branch_id) "
        "VALUES(?, ?, ?, ?, ?, ?)",
        [(k, n, nb, rt, u, HQ_BRANCH_ID) for k, n, nb, rt, u in categories],
    )
    cat_ids = {
        r[0]: r[1]
        for r in conn.execute("SELECT kode, id FROM coa_categories").fetchall()
    }

    # COA Universal (Master HQ)
    coas = [
        ("11001", "Kas Fisik Operasional", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("11101", "Bank BCA Pusat", cat_ids["AST"], "ROLE_BANK"),
        ("11102", "Bank Mandiri Nonaktif", cat_ids["AST"], "ROLE_BANK"),
        ("11201", "Piutang Usaha", cat_ids["AST"], "ROLE_AR"),
        ("21001", "Hutang Usaha", cat_ids["LIA"], "ROLE_AP"),
        ("31001", "Modal Disetor", cat_ids["MOD"], "ROLE_EQUITY_CAPITAL"),
        ("41001", "Pendapatan Jasa", cat_ids["REV"], "ROLE_REVENUE"),
        ("51001", "Beban Operasional", cat_ids["EXP"], "ROLE_EXPENSE"),
    ]
    conn.executemany(
        "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
        "VALUES(?, ?, ?, 1, 0, 1, ?, ?)",
        [(k, n, cid, a1, HQ_BRANCH_ID) for k, n, cid, a1 in coas],
    )

    # Rekening Bank: 100% dimiliki oleh HQ (branch_id = 10000)
    conn.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES(?, ?, ?, ?, ?, 1, ?)",
        ("BNK-001", "Bank BCA Pusat", "1234567890", "PT Coffee HQ", "11101", HQ_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES(?, ?, ?, ?, ?, 0, ?)",
        ("BNK-002", "Bank Mandiri Nonaktif", "9999999999", "PT Coffee HQ", "11102", HQ_BRANCH_ID),
    )

    # Payment Method & Vendor
    conn.execute(
        "INSERT INTO payment_methods(kode, label, is_active, is_non_cash, default_coa_kode) "
        "VALUES('TRF', 'Transfer Bank', 1, 1, '11101')"
    )
    conn.execute(
        "INSERT INTO vendors(kode, nama, is_active, branch_id) VALUES('VND-001', 'PT Supplier Kopi', 1, ?)",
        (HQ_BRANCH_ID,),
    )

    # Faktur Pembelian & Pembayaran Cabang (20000) memakai BNK-001 milik HQ
    conn.execute(
        "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, journal_kode, keterangan, branch_id) "
        "VALUES('INV-CBG-01', '2026-03-01', 'VND-001', 10000000, 0, 10000000, 'LUNAS', 'JRN-INV-CBG', 'Biji Kopi Cabang', ?)",
        (CBG_BRANCH_ID,),
    )
    conn.execute(
        "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, journal_kode, keterangan, branch_id) "
        "VALUES('INV-HQ-01', '2026-03-01', 'VND-001', 20000000, 0, 20000000, 'LUNAS', 'JRN-INV-HQ', 'Biji Kopi HQ', ?)",
        (HQ_BRANCH_ID,),
    )

    # Saldo Awal 2026 per cabang
    # Cabang 20000: Bank 11101 = Rp 500.000 (50_000_000 sen), Kas 11001 = Rp 100.000 (10_000_000 sen)
    # HQ 10000    : Bank 11101 = Rp 9.000.000 (900_000_000 sen), Kas 11001 = Rp 200.000 (20_000_000 sen)
    saldo_awal_rows = [
        (CBG_BRANCH_ID, "11101", "2026", 50_000_000, 0),
        (CBG_BRANCH_ID, "11001", "2026", 10_000_000, 0),
        (HQ_BRANCH_ID, "11101", "2026", 900_000_000, 0),
        (HQ_BRANCH_ID, "11001", "2026", 20_000_000, 0),
    ]
    conn.executemany(
        "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES(?, ?, ?, ?, ?)",
        saldo_awal_rows,
    )

    # Jurnal Cabang 20000:
    # 1) JRN-AR-CBG (2026-03-05): Bank 11101 masuk Rp 300.000 (30_000_000 sen) vs Pendapatan 41001
    # 2) JRN-PMT-CBG (2026-03-10): Hutang 21001 vs Bank 11101 keluar Rp 100.000 (10_000_000 sen)
    # Jurnal HQ 10000:
    # 3) JRN-AR-HQ (2026-03-06): Bank 11101 masuk Rp 4.000.000 (400_000_000 sen) vs Pendapatan 41001
    # 4) JRN-PMT-HQ (2026-03-10): Hutang 21001 vs Bank 11101 keluar Rp 200.000 (20_000_000 sen)
    journals = [
        ("JRN-AR-CBG", "2026-03-05", "sales", "Penerimaan Bank Cabang", "kasir_cbg", "spv_cbg", CBG_BRANCH_ID, "payment_in_header", "PIN-CBG-01"),
        ("JRN-PMT-CBG", "2026-03-10", "purchase", "Pembayaran Hutang Cabang", "kasir_cbg", "spv_cbg", CBG_BRANCH_ID, "payment_out_header", "PMT-CBG-01"),
        ("JRN-AR-HQ", "2026-03-06", "sales", "Penerimaan Bank HQ", "kasir_hq", "spv_hq", HQ_BRANCH_ID, "payment_in_header", "PIN-HQ-01"),
        ("JRN-PMT-HQ", "2026-03-10", "purchase", "Pembayaran Hutang HQ", "kasir_hq", "spv_hq", HQ_BRANCH_ID, "payment_out_header", "PMT-HQ-01"),
    ]
    conn.executemany(
        "INSERT INTO journal_header(kode, tanggal, modul, keterangan, created_by, approved_by, branch_id, source_type, source_kode, is_void, is_active) "
        "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1)",
        journals,
    )

    j_lines = [
        ("JRN-AR-CBG", 1, "11101", 30_000_000, 0, "Masuk Bank Cabang", CBG_BRANCH_ID),
        ("JRN-AR-CBG", 2, "41001", 0, 30_000_000, "Pendapatan Cabang", CBG_BRANCH_ID),
        ("JRN-PMT-CBG", 1, "21001", 10_000_000, 0, "Pelunasan Hutang Cabang", CBG_BRANCH_ID),
        ("JRN-PMT-CBG", 2, "11101", 0, 10_000_000, "Keluar Bank Cabang", CBG_BRANCH_ID),
        ("JRN-AR-HQ", 1, "11101", 400_000_000, 0, "Masuk Bank HQ", HQ_BRANCH_ID),
        ("JRN-AR-HQ", 2, "41001", 0, 400_000_000, "Pendapatan HQ", HQ_BRANCH_ID),
        ("JRN-PMT-HQ", 1, "21001", 20_000_000, 0, "Pelunasan Hutang HQ", HQ_BRANCH_ID),
        ("JRN-PMT-HQ", 2, "11101", 0, 20_000_000, "Keluar Bank HQ", HQ_BRANCH_ID),
    ]
    conn.executemany(
        "INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, keterangan, branch_id) "
        "VALUES(?, ?, ?, ?, ?, ?, ?)",
        j_lines,
    )

    # Payment Out Header & Lines untuk Cabang 20000 dan HQ 10000
    conn.execute(
        "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, bank_account_kode, nominal_total, keterangan, journal_kode, status, created_by, branch_id) "
        "VALUES('PMT-CBG-01', '2026-03-10', 'VND-001', 'TRF', 'BNK-001', 10_000_000, 'Bayar Supplier Cabang', 'JRN-PMT-CBG', 'POSTED', 'kasir_cbg', ?)",
        (CBG_BRANCH_ID,),
    )
    conn.execute(
        "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, nominal_alokasi, keterangan, branch_id) "
        "VALUES('PMT-CBG-01', 1, 'INV-CBG-01', 10_000_000, 'Alokasi Cabang', ?)",
        (CBG_BRANCH_ID,),
    )
    conn.execute(
        "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, bank_account_kode, nominal_total, keterangan, journal_kode, status, created_by, branch_id) "
        "VALUES('PMT-HQ-01', '2026-03-10', 'VND-001', 'TRF', 'BNK-001', 20_000_000, 'Bayar Supplier HQ', 'JRN-PMT-HQ', 'POSTED', 'kasir_hq', ?)",
        (HQ_BRANCH_ID,),
    )
    conn.execute(
        "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, nominal_alokasi, keterangan, branch_id) "
        "VALUES('PMT-HQ-01', 1, 'INV-HQ-01', 20_000_000, 'Alokasi HQ', ?)",
        (HQ_BRANCH_ID,),
    )

    conn.commit()
    conn.close()
    return db_path


@pytest.fixture()
def branch_env(tmp_path, monkeypatch):
    def _activate(active_branch_id: int) -> str:
        db_path = _build_branch_hq_bank_db(tmp_path, active_branch_id=active_branch_id)
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
        invalidate_schema_cache()
        return db_path

    yield _activate
    invalidate_schema_cache()


def _switch_current_branch(branch_id: int) -> None:
    with db() as c:
        c.execute(
            "UPDATE settings SET value = ? WHERE key = 'current_branch_id'",
            (str(branch_id),),
        )


def test_bkk_disbursement_context_non_hq_uses_hq_bank_master_and_isolates_hq_doc(branch_env):
    branch_env(CBG_BRANCH_ID)

    with db() as c:
        ctx = _purchase_payment_disbursement_context(c, "PMT-CBG-01", generated_by="tester")

    assert ctx["branch"]["name"] == "Cabang Operasional 01"
    meta_map = {m["label"]: m["value"] for m in ctx["document"]["metadata"]}
    assert meta_map["Rekening Bank"] == "BNK-001 - Bank BCA Pusat"

    # Isolasi ketat: Cabang Non-HQ (20000) tidak boleh bisa membaca BKK milik HQ (10000)
    with db() as c:
        with pytest.raises(HTTPException) as exc_info:
            _purchase_payment_disbursement_context(c, "PMT-HQ-01", generated_by="tester")
    assert exc_info.value.status_code == 404


def test_bkk_disbursement_context_hq_returns_bank_nama(branch_env):
    branch_env(HQ_BRANCH_ID)

    with db() as c:
        ctx = _purchase_payment_disbursement_context(c, "PMT-HQ-01", generated_by="tester")

    assert ctx["branch"]["name"] == "Kantor Pusat HQ"
    meta_map = {m["label"]: m["value"] for m in ctx["document"]["metadata"]}
    assert meta_map["Rekening Bank"] == "BNK-001 - Bank BCA Pusat"


def test_collect_kas_coa_and_arus_kas_non_hq_includes_hq_bank_and_isolates_gl(branch_env):
    branch_env(CBG_BRANCH_ID)

    with db() as c:
        kas_coas = _collect_kas_coa(c, CBG_BRANCH_ID)

    coa_map = {r["coa_kode"]: r for r in kas_coas}
    assert "11101" in coa_map, "Rekening bank aktif HQ wajib terdeteksi di node Cabang Non-HQ"
    assert coa_map["11101"]["tipe"] == "bank"
    assert "11102" not in coa_map, "Rekening bank non-aktif HQ tidak boleh ikut masuk"
    assert "11001" in coa_map, "Kas fisik ROLE_CASH_PHYSICAL tetap masuk"

    res = rep_arus_kas(year="2026", month="03")
    # Saldo awal Cabang = Bank 500.000 + Kas 100.000 = 600.000
    assert res["saldo_kas_awal"] == Decimal("600000.00")
    # Mutasi Cabang Maret = +300.000 - 100.000 = +200.000 (0 mutasi HQ masuk)
    assert res["kenaikan_kas_bersih"] == Decimal("200000.00")
    # Saldo akhir Cabang = 800.000 (cocok dengan GL Cabang)
    assert res["saldo_kas_akhir"] == Decimal("800000.00")
    assert res["neraca_kas_akhir"] == Decimal("800000.00")
    assert res["is_verified"] is True

    op_by_label = {line["label"]: line["jumlah"] for line in res["operasional"]["lines"]}
    assert op_by_label["Penerimaan dari Pelanggan"] == Decimal("300000.00")
    assert op_by_label["Pembayaran ke Pemasok"] == Decimal("-100000.00")


def test_dashboard_non_hq_includes_hq_bank_with_strict_branch_gl_isolation(branch_env):
    branch_env(CBG_BRANCH_ID)

    dash = get_dashboard(year="2026")
    # Bank Cabang = SA 500.000 + 300.000 - 100.000 = 700.000
    # Kas Cabang  = SA 100.000 = 100.000
    assert dash["cash_bank"] == Decimal("700000.00")
    assert dash["cash_petty"] == Decimal("100000.00")
    assert dash["cash"] == Decimal("800000.00")

    bank_groups = [g for g in dash["liquid_groups"] if g["header"] == "Kas & Rekening Bank"]
    assert len(bank_groups) == 1
    bank_items = {it["kode"]: it for it in bank_groups[0]["items"]}
    assert "11101" in bank_items
    assert bank_items["11101"]["saldo"] == Decimal("700000.00")


def test_strict_two_way_anti_leakage_hq_vs_non_hq(branch_env):
    branch_env(CBG_BRANCH_ID)

    # 1. Node Cabang (20000) hanya melihat mutasi/saldo Cabang (0 kebocoran HQ)
    arus_cbg = rep_arus_kas(year="2026", month="03")
    dash_cbg = get_dashboard(year="2026")
    assert arus_cbg["saldo_kas_akhir"] == Decimal("800000.00")
    assert dash_cbg["cash_bank"] == Decimal("700000.00")
    assert dash_cbg["revenue"] == Decimal("300000.00")

    # 2. Switch ke Node HQ (10000): hanya melihat mutasi/saldo HQ (0 kebocoran Cabang)
    _switch_current_branch(HQ_BRANCH_ID)
    arus_hq = rep_arus_kas(year="2026", month="03")
    dash_hq = get_dashboard(year="2026")

    # HQ: Bank SA 9.000.000 + 4.000.000 - 200.000 = 12.800.000; Kas SA 200.000 -> Total 13.000.000
    assert arus_hq["saldo_kas_awal"] == Decimal("9200000.00")
    assert arus_hq["kenaikan_kas_bersih"] == Decimal("3800000.00")
    assert arus_hq["saldo_kas_akhir"] == Decimal("13000000.00")
    assert arus_hq["is_verified"] is True
    assert dash_hq["cash_bank"] == Decimal("12800000.00")
    assert dash_hq["cash_petty"] == Decimal("200000.00")
    assert dash_hq["cash"] == Decimal("13000000.00")
    assert dash_hq["revenue"] == Decimal("4000000.00")
