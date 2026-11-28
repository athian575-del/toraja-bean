from decimal import Decimal
import sqlite3
import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.direct_sales_api import (
    DirectSaleCreateBody,
    DirectSaleLineBody,
    create_direct_cash_sale,
)
from routes.purchase_api import (
    PaymentAllocation,
    PaymentOutBody,
    create_payment_out,
    void_payment_out,
)
from routes.sales_api import (
    PaymentInAllocation,
    PaymentInBody,
    create_payment_in,
    void_payment_in,
)


ACTOR_USER = {"username": "tester_w2b1"}


@pytest.fixture()
def clean_db(tmp_path, monkeypatch):
    db_path = tmp_path / "wave2b1_clean.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    invalidate_schema_cache()

    raw_conn = sqlite3.connect(str(db_path))
    raw_conn.execute("PRAGMA foreign_keys = OFF")
    adapter = _SQLiteAdapter(raw_conn)
    _create_database(adapter)
    raw_conn.commit()
    raw_conn.close()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
            (SCHEMA_VERSION_INT, "clean-ddl-wave2b1"),
        )
        c.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (10000, 'TST', 'Cabang Uji', 1)"
        )
        settings_rows = [
            ("current_branch_id", "10000"),
            ("head_branch_id", "10000"),
            ("inv_enabled", "1"),
            ("status_pkp", "0"),
            ("akun_kas", "1100010"),
            ("akun_kas_kecil", "1125020"),
            ("akun_piutang", "1130010"),
            ("akun_hutang", "2200010"),
            ("akun_um_vendor", "1150010"),
            ("akun_pendapatan_utama", "4100010"),
        ]
        c.executemany("INSERT INTO settings(key, value) VALUES (?, ?)", settings_rows)

        c.executemany(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, 1, 10000)",
            [
                (1, "ASET", "Aset", "D", "BS", 1),
                (2, "LIAB", "Liabilitas", "K", "BS", 2),
                (3, "PEND", "Pendapatan", "K", "PL", 3),
                (4, "BEBAN", "Beban/HPP", "D", "PL", 4),
            ],
        )
        c.executemany(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10000)",
            [
                ("1100010", "Kas Operasional", 1, "ROLE_CASH_PHYSICAL"),
                ("1125020", "Kas Kecil Pemegang", 1, "ROLE_ADVANCE_EMPLOYEE"),
                ("1130010", "Piutang Usaha", 1, "ROLE_AR"),
                ("1140010", "Persediaan Barang", 1, None),
                ("1150010", "Uang Muka Vendor", 1, None),
                ("2200010", "Hutang Dagang", 2, "ROLE_AP"),
                ("4100010", "Pendapatan Penjualan", 3, None),
                ("5100010", "Beban Pokok Penjualan", 4, None),
                ("6100010", "Beban Operasional", 4, None),
            ],
        )
        c.executemany(
            "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash) "
            "VALUES (?, ?, 1, ?, '', ?)",
            [
                ("TUNAI", "Tunai", "1100010", 0),
                ("KAS_KECIL", "Kas Kecil", "", 1),
                ("POTONG_DP", "Potong DP", "", 1),
            ],
        )
        c.executemany(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) "
            "VALUES (?, ?, ?, 3, 'monthly', ?, ?, 0, '', 1)",
            [
                ("sales_invoice", "Faktur Penjualan", "TSTSAL", "sales_invoices", "kode"),
                ("payment", "Pembayaran", "TSTPAY", "payment_in_header", "kode"),
                ("inv_movement", "Mutasi Stok", "TSTMOV", "inv_movements", "kode"),
            ],
        )
        c.execute(
            "INSERT INTO customers(kode, nama, is_active, branch_id) VALUES ('CUST-01', 'Pelanggan Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO vendors(kode, nama, is_active, branch_id) VALUES ('VND-01', 'Vendor Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO employees(kode, nama, is_active, branch_id) VALUES ('EMP-01', 'Pegawai Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO workers(kode, nama, is_active, branch_id) VALUES ('WRK-01', 'Tukang Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
            "VALUES ('CAT-01', 'Barang Dagang', '1140010', '5100010', '4100010', 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_locations(kode, nama, is_active, branch_id) VALUES ('LOC-01', 'Gudang Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('ITM-01', 'Kopi Uji', 'FISIK', 'CAT-01', 'KG', 5000000, 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_stock_balances(inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('ITM-01', 'LOC-01', 10000, 10.0)"
        )
        c.execute(
            "INSERT INTO inv_valuation_balances(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
            "VALUES ('ITM-01', 10000, 10.0, 50000000)"
        )

    yield db_path
    invalidate_schema_cache()


def test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar(clean_db):
    pos_res = create_direct_cash_sale(
        DirectSaleCreateBody(
            tanggal="2026-10-10",
            customer_kode="CUST-01",
            payment_method_kode="TUNAI",
            location_kode="LOC-01",
            lines=[
                DirectSaleLineBody(
                    inv_item_kode="ITM-01",
                    nominal=Decimal("200000"),
                    qty=2.0,
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    pos_inv_kode = pos_res["kode"]
    pos_pay_kode = pos_res["payment_kode"]
    pos_jnl_kode = pos_res["journal_kode"]

    with pytest.raises(HTTPException) as exc_info:
        void_payment_in(pos_pay_kode, user=ACTOR_USER)
    assert exc_info.value.status_code == 400

    with db() as c:
        pay_row = c.execute(
            "SELECT status, anchor_1 FROM payment_in_header WHERE kode=?",
            (pos_pay_kode,),
        ).fetchone()
        inv_row = c.execute(
            "SELECT status, anchor_1 FROM sales_invoices WHERE kode=?",
            (pos_inv_kode,),
        ).fetchone()
        jnl_row = c.execute(
            "SELECT is_void FROM journal_header WHERE kode=?",
            (pos_jnl_kode,),
        ).fetchone()
        stk_row = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-01' AND location_kode='LOC-01' AND branch_id=10000"
        ).fetchone()
        mv_row = c.execute(
            "SELECT status FROM inv_movements WHERE ref_dokumen=?",
            (f"POS-{pos_inv_kode}",),
        ).fetchone()

    assert pay_row["anchor_1"] == "DIRECT_CASH"
    assert pay_row["status"] == "POSTED"
    assert inv_row["status"] == "LUNAS"
    assert jnl_row["is_void"] == 0
    assert stk_row["stok_qty"] == 8.0
    assert mv_row["status"] == "POSTED"

    # Pelunasan AR reguler (non-DIRECT_CASH, non-DP) tetap dapat di-void normal
    with db() as c:
        c.execute(
            "INSERT INTO journal_header(kode, tanggal, modul, keterangan, source_type, source_kode, branch_id) "
            "VALUES ('JRN-AR-001', '2026-10-11', 'SALES', 'Faktur AR Uji', 'sales_invoices', 'SI-AR-001', 10000)"
        )
        c.executemany(
            "INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, customer_kode, branch_id) "
            "VALUES ('JRN-AR-001', ?, ?, ?, ?, 'CUST-01', 10000)",
            [
                (1, "1130010", 10000000, 0),
                (2, "4100010", 0, 10000000),
            ],
        )
        c.execute(
            "INSERT INTO sales_invoices(kode, tanggal, tanggal_jatuh, customer_kode, total_before_tax, total_tax, total, status, journal_kode, branch_id) "
            "VALUES ('SI-AR-001', '2026-10-11', '2026-10-11', 'CUST-01', 10000000, 0, 10000000, 'OUTSTANDING', 'JRN-AR-001', 10000)"
        )

    ar_res = create_payment_in(
        PaymentInBody(
            customer_kode="CUST-01",
            tanggal="2026-10-12",
            payment_method_kode="TUNAI",
            nominal_total=Decimal("100000"),
            lines=[
                PaymentInAllocation(
                    invoice_kode="SI-AR-001",
                    nominal_alokasi=Decimal("100000"),
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    ar_pay_kode = ar_res["kode"]
    ar_jnl_kode = ar_res["journal_kode"]

    void_res = void_payment_in(ar_pay_kode, user=ACTOR_USER)
    assert void_res == {"ok": True}

    with db() as c:
        ar_pay = c.execute("SELECT status FROM payment_in_header WHERE kode=?", (ar_pay_kode,)).fetchone()
        ar_inv = c.execute("SELECT status FROM sales_invoices WHERE kode='SI-AR-001'").fetchone()
        ar_jnl = c.execute("SELECT is_void FROM journal_header WHERE kode=?", (ar_jnl_kode,)).fetchone()
        rev_sum = c.execute(
            "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k "
            "FROM journal_lines WHERE header_kode=?",
            (f"REV-{ar_jnl_kode}",),
        ).fetchone()

    assert ar_pay["status"] == "VOID"
    assert ar_inv["status"] == "OUTSTANDING"
    assert ar_jnl["is_void"] == 1
    assert rev_sum["d"] == rev_sum["k"] == 10000000


def test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out(clean_db):
    with db() as c:
        c.executemany(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES (?, '2026-10-05', 'VND-01', ?, 0, ?, 'OUTSTANDING', 1, 10000)",
            [
                ("PI-DUP-001", 100000000, 100000000),
                ("PI-DUP-002", 50000000, 50000000),
            ],
        )

    # Skenario A: Duplikasi dengan total melebihi sisa hutang (over-alokasi)
    with pytest.raises(HTTPException) as exc_over:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-10",
                vendor_kode="VND-01",
                payment_method_kode="TUNAI",
                nominal_total=Decimal("1200000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("600000")),
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("600000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_over.value.status_code == 400

    # Skenario B: Duplikasi dengan spasi tepi (setelah trim tetap sama)
    with pytest.raises(HTTPException) as exc_trim:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-10",
                vendor_kode="VND-01",
                payment_method_kode="TUNAI",
                nominal_total=Decimal("400000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("200000")),
                    PaymentAllocation(invoice_kode=" PI-DUP-001 ", nominal_alokasi=Decimal("200000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_trim.value.status_code == 400

    # Skenario C: Duplikasi dengan total <= sisa hutang (tetap harus ditolak)
    with pytest.raises(HTTPException) as exc_under:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-10",
                vendor_kode="VND-01",
                payment_method_kode="TUNAI",
                nominal_total=Decimal("400000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("200000")),
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("200000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_under.value.status_code == 400

    with db() as c:
        cnt_hdr = c.execute("SELECT COUNT(*) AS n FROM payment_out_header").fetchone()["n"]
        cnt_line = c.execute("SELECT COUNT(*) AS n FROM payment_out_lines").fetchone()["n"]
        cnt_jnl = c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"]
        pi1_status = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-DUP-001'").fetchone()["status"]
    assert cnt_hdr == 0
    assert cnt_line == 0
    assert cnt_jnl == 0
    assert pi1_status == "OUTSTANDING"

    # Skenario C: 2 faktur berbeda dalam 1 payload tetap berhasil normal
    ok_res = create_payment_out(
        PaymentOutBody(
            tanggal="2026-10-10",
            vendor_kode="VND-01",
            payment_method_kode="TUNAI",
            nominal_total=Decimal("1500000"),
            lines=[
                PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("1000000")),
                PaymentAllocation(invoice_kode="PI-DUP-002", nominal_alokasi=Decimal("500000")),
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    assert ok_res["ok"] is True
    with db() as c:
        st1 = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-DUP-001'").fetchone()["status"]
        st2 = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-DUP-002'").fetchone()["status"]
    assert st1 == "LUNAS"
    assert st2 == "LUNAS"


def test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff(clean_db):
    with db() as c:
        c.executemany(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES (?, '2026-10-01', 'VND-01', ?, 0, ?, 'OUTSTANDING', 1, 10000)",
            [
                ("PI-KK-001", 50000000, 50000000),
                ("PI-KK-002", 30000000, 30000000),
            ],
        )
        c.executemany(
            "INSERT INTO petty_cash(index_id, tanggal, tipe, employee_kode, nominal, status, is_void, is_active, branch_id) "
            "VALUES (?, ?, 'KELUAR', 'EMP-01', ?, 'OUTSTANDING', 0, 1, 10000)",
            [
                ("KK-A", "2026-10-02", 30000000),
                ("KK-B", "2026-10-15", 40000000),
            ],
        )

    # Pembayaran tgl 2026-10-08 sebesar Rp 500.000 dilarang menyedot Amplop B tgl 2026-10-15
    with pytest.raises(HTTPException) as exc_info:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-08",
                vendor_kode="VND-01",
                employee_kode="EMP-01",
                payment_method_kode="KAS_KECIL",
                nominal_total=Decimal("500000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-KK-001", nominal_alokasi=Decimal("500000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_info.value.status_code == 400

    with db() as c:
        kk_a = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-A'").fetchone()["status"]
        kk_b = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-B'").fetchone()["status"]
        pcl_cnt = c.execute("SELECT COUNT(*) AS n FROM petty_cash_lines").fetchone()["n"]
    assert kk_a == "OUTSTANDING"
    assert kk_b == "OUTSTANDING"
    assert pcl_cnt == 0

    # Pembayaran tgl 2026-10-08 sebesar Rp 300.000 berhasil menyedot Amplop A saja
    ok_res = create_payment_out(
        PaymentOutBody(
            tanggal="2026-10-08",
            vendor_kode="VND-01",
            employee_kode="EMP-01",
            payment_method_kode="KAS_KECIL",
            nominal_total=Decimal("300000"),
            lines=[
                PaymentAllocation(invoice_kode="PI-KK-002", nominal_alokasi=Decimal("300000")),
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    assert ok_res["ok"] is True

    with db() as c:
        kk_a_after = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-A'").fetchone()["status"]
        kk_b_after = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-B'").fetchone()["status"]
        lines_a = c.execute("SELECT nominal FROM petty_cash_lines WHERE petty_cash_index_id='KK-A'").fetchall()
        lines_b = c.execute("SELECT nominal FROM petty_cash_lines WHERE petty_cash_index_id='KK-B'").fetchall()
    assert kk_a_after == "LUNAS"
    assert kk_b_after == "OUTSTANDING"
    assert len(lines_a) == 1 and lines_a[0]["nominal"] == 30000000
    assert len(lines_b) == 0


def test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll(clean_db):
    with db() as c:
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES ('PI-WRK-001', '2026-10-05', 'VND-01', 25000000, 0, 25000000, 'OUTSTANDING', 1, 10000)"
        )
        c.execute(
            "INSERT INTO petty_cash(index_id, tanggal, tipe, worker_kode, nominal, status, is_void, is_active, branch_id) "
            "VALUES ('KK-WRK-01', '2026-10-02', 'KELUAR', 'WRK-01', 25000000, 'OUTSTANDING', 0, 1, 10000)"
        )

    ap_res = create_payment_out(
        PaymentOutBody(
            tanggal="2026-10-10",
            vendor_kode="VND-01",
            worker_kode="WRK-01",
            payment_method_kode="KAS_KECIL",
            nominal_total=Decimal("250000"),
            lines=[
                PaymentAllocation(invoice_kode="PI-WRK-001", nominal_alokasi=Decimal("250000")),
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    ap_pay_kode = ap_res["kode"]
    ap_jnl_kode = ap_res["journal_kode"]

    # Pembayaran AP sah via KAS_KECIL dengan pemegang Tukang wajib dapat di-void normal
    void_res = void_payment_out(ap_pay_kode, user=ACTOR_USER)
    assert void_res == {"ok": True}

    with db() as c:
        pay_row = c.execute("SELECT status FROM payment_out_header WHERE kode=?", (ap_pay_kode,)).fetchone()
        orig_jnl = c.execute("SELECT is_void FROM journal_header WHERE kode=?", (ap_jnl_kode,)).fetchone()
        rev_sum = c.execute(
            "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k "
            "FROM journal_lines WHERE header_kode=?",
            (f"REV-{ap_jnl_kode}",),
        ).fetchone()
        rev_pcl = c.execute(
            "SELECT no_nota, nominal FROM petty_cash_lines WHERE petty_cash_index_id='KK-WRK-01' AND no_nota=?",
            (f"REV-{ap_pay_kode}",),
        ).fetchone()
        kk_row = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-WRK-01'").fetchone()
        pi_row = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-WRK-001'").fetchone()

    assert pay_row["status"] == "VOID"
    assert orig_jnl["is_void"] == 1
    assert rev_sum["d"] == rev_sum["k"] == 25000000
    assert rev_pcl is not None and rev_pcl["nominal"] == -25000000
    assert kk_row["status"] == "OUTSTANDING"
    assert pi_row["status"] == "OUTSTANDING"

    # Dokumen Payroll (memiliki baris payroll_payment_lines) tetap diblokir HTTP 400
    with db() as c:
        c.execute(
            "INSERT INTO cost_centers(kode, nama, branch_id) VALUES ('CC-01', 'Proyek Uji', 10000)"
        )
        c.execute(
            "INSERT INTO labor_groups(id, kode, nama, branch_id) VALUES (1, 'LG-01', 'Kelompok Uji', 10000)"
        )
        c.execute(
            "INSERT INTO labor_members(id, group_id, worker_kode, nama, branch_id) VALUES (1, 1, 'WRK-01', 'Tukang Uji', 10000)"
        )
        c.execute(
            "INSERT INTO upah_header(kode, tanggal, group_id, cost_center, status, branch_id) "
            "VALUES ('UPH-001', '2026-10-12', 1, 'CC-01', 'Posted', 10000)"
        )
        c.execute(
            "INSERT INTO upah_lines(header_kode, id, member_id, worker_kode, upah_pokok, branch_id) "
            "VALUES ('UPH-001', 1, 1, 'WRK-01', 30000000, 10000)"
        )
        c.execute(
            "INSERT INTO payment_out_header(kode, tanggal, worker_kode, payment_method_kode, nominal_total, status, branch_id) "
            "VALUES ('PAY-PRL-001', '2026-10-13', 'WRK-01', 'TUNAI', 30000000, 'POSTED', 10000)"
        )
        c.execute(
            "INSERT INTO payroll_payment_lines(header_kode, id, upah_header_kode, line_id, nominal, branch_id) "
            "VALUES ('PAY-PRL-001', 1, 'UPH-001', 1, 30000000, 10000)"
        )

    with pytest.raises(HTTPException) as exc_prl:
        void_payment_out("PAY-PRL-001", user=ACTOR_USER)
    assert exc_prl.value.status_code == 400

    with db() as c:
        prl_status = c.execute("SELECT status FROM payment_out_header WHERE kode='PAY-PRL-001'").fetchone()["status"]
    assert prl_status == "POSTED"
