import json
import shutil
import sqlite3
from datetime import date
from decimal import Decimal

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.tax_helper import record_tax_ledger_entry, reverse_tax_ledger_entries
from gl_engine.reports import commercial_tax_summary
from migrations.runner import _create_database, _seed_data
from routes.coa_api import delete_coa
from routes.contractor_billing_api import (
    ContractorBillingCreate,
    VoidContractorBillingBody,
    _get_project_active_dp_sen,
    _plan_dp_amortization_splits,
    create_contractor_billing,
    get_project_billing_context,
    post_contractor_billing,
    void_contractor_billing,
)
from routes.customer_dp_api import (
    CustomerDPBody,
    _get_dp_sisa,
    _void_dp_core,
    create_down_payment,
    get_down_payment,
)
from routes.customer_dp_print_api import _dp_receipt_context
from routes.direct_sales_api import (
    DirectSaleCreateBody,
    DirectSaleLineBody,
    create_direct_cash_sale,
    list_direct_cash_sales,
    void_direct_cash_sale,
)
from routes.petty_cash_api import (
    PettyCashBody,
    PettyCashLineModel,
    PettyCashPertjwbBody,
    _has_active_petty_cash_settlement,
    _petty_cash_expense_context,
    create_petty_cash,
    del_petty_cash,
    delete_settlement_draft,
    export_entity_ledger,
    get_entity_ledger,
    get_petty_cash,
    get_petty_cash_summary,
    pertanggungjawaban,
    update_petty_cash,
)
from routes.project_profitability_api import get_project_profitability
from routes.purchase_api import (
    InvoiceBody as PurchaseInvoiceBody,
    InvoiceLineBody as PurchaseInvoiceLineBody,
    create_invoice as create_purchase_invoice,
    void_purchase_invoice,
)
from routes.sales_api import (
    PaymentInAllocation,
    PaymentInBody,
    SalesInvoiceBody,
    SalesInvoiceLineBody,
    create_invoice as create_sales_invoice,
    create_payment_in,
    void_invoice as void_sales_invoice,
    void_payment_in,
)

TEST_USER = {"id": 1, "username": "auditor_t07", "role": "owner"}
TODAY = date.today().isoformat()


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10001, "PST", "Kantor Pusat Test", 1),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10002, "CBG", "Cabang Lain Test", 1),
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
        ("1101", "Kas Utama", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1105", "Kas Kecil", cat_ids["ASSET"], "ROLE_PETTY_CASH"),
        ("1110", "Bank BCA", cat_ids["ASSET"], "ROLE_BANK_ACCOUNT"),
        ("1120", "Piutang Usaha", cat_ids["ASSET"], "ROLE_RECEIVABLE_TRADE"),
        ("1125", "Piutang Retensi", cat_ids["ASSET"], "ROLE_RECEIVABLE_RETENTION"),
        ("1130", "PPh 23 Dibayar Dimuka", cat_ids["ASSET"], None),
        ("1150", "PPN Masukan", cat_ids["ASSET"], None),
        ("2101", "Hutang Usaha", cat_ids["LIABILITY"], "ROLE_PAYABLE_TRADE"),
        ("2110", "Uang Muka Pelanggan", cat_ids["LIABILITY"], "ROLE_CUSTOMER_DP"),
        ("2150", "PPN Keluaran", cat_ids["LIABILITY"], None),
        ("2160", "Utang PPh 23", cat_ids["LIABILITY"], None),
        ("4101", "Pendapatan Penjualan", cat_ids["REVENUE"], "ROLE_REVENUE_MAIN"),
        ("4102", "Pendapatan Jasa & Konstruksi", cat_ids["REVENUE"], "ROLE_REVENUE_OTHER"),
        ("5101", "HPP Persediaan", cat_ids["COGS"], "ROLE_COGS"),
        ("6101", "Beban Operasional Lapangan", cat_ids["EXPENSE"], "ROLE_EXPENSE_OPERATIONAL"),
        ("6102", "Beban PPh Final Konstruksi", cat_ids["EXPENSE"], None),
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
        "inv_enabled": "0",
        "status_pkp": "1",
        "is_pkp": "1",
        "pkp_effective_date": "2020-01-01",
        "akun_kas": "1101",
        "akun_kas_kecil": "1105",
        "akun_piutang": "1120",
        "akun_piutang_retensi": "1125",
        "akun_hutang": "2101",
        "akun_dp_pelanggan": "2110",
        "akun_uang_muka_customer": "2110",
        "akun_ppn_masukan": "1150",
        "akun_ppn_keluaran": "2150",
        "akun_pph_dibayar_dimuka": "1130",
        "akun_beban_pph_final_konstruksi": "6102",
        "akun_pendapatan_utama": "4101",
        "akun_pendapatan_lain": "4102",
        "akun_pendapatan_proyek": "4102",
        "npwp_vendor_required": "0",
        "npwp_customer_required": "0",
    }
    for k, v in settings_updates.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'PST' WHERE is_active = 1")
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-01', 'BCA', '123456', 'Operasional', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-01', 'Vendor PKP', 1, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, is_active, branch_id) VALUES ('CST-01', 'Klien Uji', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id, nilai_kontrak, customer_kode) "
        "VALUES ('CC-PRY-01', 'Proyek Uji T07', 'Aktif', 1, 10001, 10000000000, 'CST-01')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, status, is_active, branch_id) "
        "VALUES ('EMP-01', 'Budi Pelaksana', 'Site Manager', 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPN11', 'PPN 11%', 'PPN', 1100, '2150', '2020-01-01', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPH23-2', 'PPh 23 2%', 'PPH', 200, '2160', '2020-01-01', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-JASA', 'Layanan Jasa', NULL, '6101', '4101', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-JASA', 'Jasa Konsultan', 'JASA', 'CAT-JASA', 'PKT', 0, 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t07_template")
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


def test_t07_tax_ledger_direct_cash_void_is_non_destructive():
    res = create_direct_cash_sale(
        DirectSaleCreateBody(
            tanggal=TODAY,
            customer_kode="CST-01",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            lines=[
                DirectSaleLineBody(
                    coa_kode="4101",
                    nominal=Decimal("1000000"),
                    taxes=["PPN11"],
                    keterangan="Jasa Konsultasi",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    kode = res["kode"]

    void_direct_cash_sale(kode, reason="Batal uji", user=TEST_USER)

    with db() as c:
        rows_all = c.execute(
            "SELECT * FROM tax_ledger_entries WHERE no_dokumen IN (?, ?) ORDER BY id ASC",
            (kode, f"REV-{kode}"),
        ).fetchall()
        assert len(rows_all) == 2
        orig, rev = dict(rows_all[0]), dict(rows_all[1])
        assert orig["modul_sumber"] == "sales"
        assert orig["tax_nominal_sen"] > 0
        assert rev["no_dokumen"] == f"REV-{kode}"
        assert rev["modul_sumber"] == "sales_void"
        assert rev["dpp_sen"] == -orig["dpp_sen"]
        assert rev["tax_nominal_sen"] == -orig["tax_nominal_sen"]
        assert rev["created_by"] == "auditor_t07"
        assert sum(r["tax_nominal_sen"] for r in rows_all) == 0
        meta = json.loads(rev["link_02"])
        assert meta["original_tax_entry_id"] == orig["id"]


def test_t07_tax_ledger_purchase_and_sales_void_branch_scoped():
    pinv = create_purchase_invoice(
        PurchaseInvoiceBody(
            no_invoice="",
            tanggal=TODAY,
            vendor_kode="VND-01",
            lines=[
                PurchaseInvoiceLineBody(
                    inv_item_kode="ITM-JASA",
                    coa_kode="6101",
                    nominal=Decimal("1000000"),
                    taxes=["PPN11", "PPH23-2"],
                    keterangan="Jasa vendor",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pkode = pinv["kode"]

    # Sisipkan entri cabang lain dengan no_dokumen sama untuk memastikan isolasi branch_id
    with db() as c:
        other_id = record_tax_ledger_entry(
            c,
            {
                "no_dokumen": pkode,
                "modul_sumber": "purchase_invoice",
                "partner_kode": "VND-01",
                "dpp_sen": 50000000,
                "tarif_bps": 1100,
                "tax_nominal_sen": 5500000,
                "tax_jenis_kode": "PPN",
                "branch_id": 10002,
            },
        )

    void_purchase_invoice(pkode, user=TEST_USER)

    with db() as c:
        b1_rows = [
            dict(r)
            for r in c.execute(
                "SELECT * FROM tax_ledger_entries WHERE branch_id = 10001 AND no_dokumen IN (?, ?)",
                (pkode, f"REV-{pkode}"),
            ).fetchall()
        ]
        assert len(b1_rows) == 4  # 2 asli + 2 reversal
        assert sum(r["tax_nominal_sen"] for r in b1_rows) == 0
        assert sum(r["dpp_sen"] for r in b1_rows) == 0
        b2_rows = c.execute(
            "SELECT * FROM tax_ledger_entries WHERE branch_id = 10002 AND id = ?",
            (other_id,),
        ).fetchall()
        assert len(b2_rows) == 1  # Cabang lain tidak ikut dibalik

    # Uji void_invoice & void_payment_in pada sales_api
    sinv = create_sales_invoice(
        SalesInvoiceBody(
            no_invoice="",
            tanggal=TODAY,
            customer_kode="CST-01",
            lines=[
                SalesInvoiceLineBody(
                    coa_kode="4101",
                    nominal=Decimal("1000000"),
                    taxes=["PPN11"],
                    keterangan="Jasa sales",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    skode = sinv["kode"]
    pay = create_payment_in(
        PaymentInBody(
            customer_kode="CST-01",
            tanggal=TODAY,
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=Decimal("1090000"),
            lines=[
                PaymentInAllocation(
                    invoice_kode=skode,
                    nominal_alokasi=Decimal("1110000"),
                    potongan_pph=Decimal("20000"),
                    pph_jenis="PPH_23",
                    no_bukti_potong="BP-001",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = pay["kode"]
    void_payment_in(pay_kode, user=TEST_USER)
    void_sales_invoice(skode, user=TEST_USER)

    with db() as c:
        wht_rows = [
            dict(r)
            for r in c.execute(
                "SELECT * FROM tax_ledger_entries WHERE modul_sumber IN ('sales_payment_wht', 'sales_payment_wht_void')"
            ).fetchall()
        ]
        assert len(wht_rows) == 2
        assert sum(r["tax_nominal_sen"] for r in wht_rows) == 0
        # commercial_tax_summary tidak boleh menghitung payment_in_header yang sudah VOID
        summary = commercial_tax_summary(
            c, start_date=f"{TODAY[:4]}-01-01", end_date=f"{TODAY[:4]}-12-31", branch_id=10001
        )
        assert not any(row_item.get("no_invoice") == pay_kode for row_item in summary["data"])
        # Reverse ulang tidak boleh membuat duplikasi reversal
        dup = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("sales",),
            branch_id=10001,
            no_dokumen=skode,
            created_by="auditor_t07",
        )
        assert dup == []


def test_t07_payment_in_lines_non_destructive_on_kwitansi_void():
    dp = create_down_payment(
        CustomerDPBody(
            customer_kode="CST-01",
            tanggal=TODAY,
            nominal_total=Decimal("10000000"),
            dpp=Decimal("10000000"),
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            keterangan="DP Proyek",
            is_draft=False,
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    dp_kode = dp["kode"]

    kw1 = create_contractor_billing(
        ContractorBillingCreate(
            tanggal=TODAY,
            project_kode="CC-PRY-01",
            customer_kode="CST-01",
            progres_persen=50.0,
            dp_deduction_mode="FIXED_AMOUNT",
            dp_deduction_sen=300000000,
            retention_enabled=False,
            retention_persen=0.0,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    kw1_post = post_contractor_billing(kw1["kode"], body=None, user=TEST_USER)
    kw1_kode = kw1_post["kode"]

    with db() as c:
        assert _get_dp_sisa(c, dp_kode) == 700000000

    void_contractor_billing(
        kw1_kode,
        VoidContractorBillingBody(alasan="Salah termin", tanggal_void=TODAY),
        user=TEST_USER,
    )

    with db() as c:
        # Baris amortisasi pada payment_in_lines WAJIB tetap ada (non-destructive)
        lines_all = c.execute(
            "SELECT * FROM payment_in_lines WHERE header_kode = ? ORDER BY id ASC",
            (dp_kode,),
        ).fetchall()
        assert len(lines_all) == 2
        assert lines_all[1]["link_01"] == kw1_kode
        assert lines_all[1]["link_02"] == "KWITANSI_DP_AMORTIZATION"

        # Seluruh pembaca DP pulih penuh ke 10.000.000 Rp (1.000.000.000 sen)
        assert _get_dp_sisa(c, dp_kode) == 1000000000
        assert _get_project_active_dp_sen(c, "CST-01", "CC-PRY-01", branch_id=10001) == 1000000000
        plan = _plan_dp_amortization_splits(c, "CST-01", "CC-PRY-01", 10001, 1000000000, "2110")
        assert plan["total_base_share"] == 1000000000

        ctx = _dp_receipt_context(c, dp_kode)
        assert ctx["rows"][0]["invoice"] == "-"
        assert ctx["totals"][1]["label"] == "Sisa Belum Dialokasikan"
        assert ctx["totals"][1]["value"] == 1000000000

    dp_detail = get_down_payment(dp_kode, user=TEST_USER)
    assert Decimal(str(dp_detail["sisa_dp"])) == Decimal("10000000")
    assert dp_detail["allocations"] == []

    proj_ctx = get_project_billing_context("CC-PRY-01", user=TEST_USER)
    assert proj_ctx["total_active_dp_sen"] == 1000000000

    # Alokasi ulang DP yang sama ke kwitansi baru (tidak bentrok PK payment_in_lines.id)
    kw2 = create_contractor_billing(
        ContractorBillingCreate(
            tanggal=TODAY,
            project_kode="CC-PRY-01",
            customer_kode="CST-01",
            progres_persen=60.0,
            dp_deduction_mode="FIXED_AMOUNT",
            dp_deduction_sen=400000000,
            retention_enabled=False,
            retention_persen=0.0,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    kw2_post = post_contractor_billing(kw2["kode"], body=None, user=TEST_USER)
    kw2_kode = kw2_post["kode"]
    with db() as c:
        assert _get_dp_sisa(c, dp_kode) == 600000000

    # Void kwitansi kedua, lalu pastikan _void_dp_core tidak terblokir 409 NEEDS_RESOLUTION
    void_contractor_billing(
        kw2_kode,
        VoidContractorBillingBody(alasan="Batal termin 2", tanggal_void=TODAY),
        user=TEST_USER,
    )
    with db() as c:
        void_dp_res = _void_dp_core(c, dp_kode, "auditor_t07")
        assert void_dp_res["action"] == "VOID"


def test_t07_direct_cash_list_no_duplicate_on_void_payment():
    res = create_direct_cash_sale(
        DirectSaleCreateBody(
            tanggal=TODAY,
            customer_kode="CST-01",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            lines=[DirectSaleLineBody(coa_kode="4101", nominal=Decimal("500000"), keterangan="Jasa")],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    kode = res["kode"]
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, branch_id, anchor_1) "
            "VALUES ('PAY-VOID-DUP', ?, 'CST-01', 'TRANSFER', 50000000, 'VOID', 10001, 'DIRECT_CASH')",
            (TODAY,),
        )
        c.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, branch_id) "
            "VALUES ('PAY-VOID-DUP', 1, ?, 50000000, 10001)",
            (kode,),
        )
    listed = list_direct_cash_sales(limit=50, user=TEST_USER)
    matches = [item for item in listed["data"] if item["kode"] == kode]
    assert len(matches) == 1


def test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup():
    # 1. Buat & cairkan dana KELUAR Rp 1.000.000
    pc_res = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-01",
            nominal=Decimal("1000000"),
            keterangan="Dana Lapangan",
            cost_center="CC-PRY-01",
            is_direct_disburse=True,
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    keluar_id = pc_res["index_id"]

    # 2. Simpan & hapus draf PERTANGGUNGJAWABAN PENDING (sah DELETE + audit_log)
    drf = pertanggungjawaban(
        PettyCashPertjwbBody(
            tanggal=TODAY,
            pemegang_employee_kode="EMP-01",
            keterangan="Draf sementara",
            is_draft=True,
            lines=[
                PettyCashLineModel(
                    tanggal_nota=TODAY,
                    no_nota="N-DRF",
                    keterangan="Bensin",
                    nominal=Decimal("100000"),
                    coa_kode="6101",
                    cost_center="CC-PRY-01",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    drf_id = drf["draft_id"]
    del_drf = delete_settlement_draft(drf_id, user=TEST_USER)
    assert del_drf["ok"] is True

    # 3. Post PERTANGGUNGJAWABAN resmi Rp 400.000
    ptj = pertanggungjawaban(
        PettyCashPertjwbBody(
            tanggal=TODAY,
            pemegang_employee_kode="EMP-01",
            keterangan="SPJ Lapangan",
            is_draft=False,
            lines=[
                PettyCashLineModel(
                    tanggal_nota=TODAY,
                    no_nota="N-001",
                    keterangan="Material habis pakai",
                    nominal=Decimal("400000"),
                    coa_kode="6101",
                    cost_center="CC-PRY-01",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    ptj_id = ptj["settlement_id"]

    # 4. Void PERTANGGUNGJAWABAN resmi
    del_petty_cash(ptj_id, user=TEST_USER)

    with db() as c:
        # Baris petty_cash_lines wajib tetap ada (non-destructive)
        kept = c.execute(
            "SELECT * FROM petty_cash_lines WHERE petty_cash_index_id = ? AND link_02 = ?",
            (keluar_id, ptj_id),
        ).fetchall()
        assert len(kept) == 1
        # Dokumen PERTANGGUNGJAWABAN berstatus VOID & induk KELUAR pulih ke OUTSTANDING
        ptj_row = c.execute("SELECT status, is_void FROM petty_cash WHERE index_id = ?", (ptj_id,)).fetchone()
        assert ptj_row["status"] == "VOID" and ptj_row["is_void"] == 1
        keluar_row = c.execute("SELECT status FROM petty_cash WHERE index_id = ?", (keluar_id,)).fetchone()
        assert keluar_row["status"] == "OUTSTANDING"

        # Preview slip PERTANGGUNGJAWABAN VOID tidak crash 409 dan menampilkan status VOID
        slip = _petty_cash_expense_context(c, ptj_id, 10001, "auditor_t07")
        assert slip["document"]["status"] == "VOID"
        assert len(slip["rows"]) == 1

        # Audit log mencatat penghapusan draf PENDING
        drf_audit = c.execute(
            "SELECT action FROM audit_log WHERE table_name = 'petty_cash' AND record_id = ?",
            (drf_id,),
        ).fetchall()
        assert any(a["action"] == "DELETE" for a in drf_audit)

    # 5. Seluruh konsumen saldo & laporan mengecualikan baris void
    summary = get_petty_cash_summary()
    assert len(summary) == 1
    assert Decimal(str(summary[0]["total_terpakai"])) == Decimal("0")
    assert Decimal(str(summary[0]["sisa_saldo"])) == Decimal("1000000")

    ledger = get_entity_ledger("EMPLOYEE", "EMP-01")
    assert all(item["tipe"] == "in" for item in ledger)

    csv_resp = export_entity_ledger("EMPLOYEE", "EMP-01")
    assert csv_resp.status_code == 200

    cards = get_petty_cash(tipe="KELUAR")
    target_card = next(x for x in cards if x["index_id"] == keluar_id)
    assert Decimal(str(target_card["total_terpakai"])) == Decimal("0")

    prof = get_project_profitability("CC-PRY-01")
    assert prof["transactions"]["petty_cash_expenses"] == []

    # 6. Pre-delete COA guard tetap memblokir HTTP 400 (bukan IntegrityError 500)
    with pytest.raises(HTTPException) as exc_coa:
        delete_coa("6101", user=TEST_USER)
    assert exc_coa.value.status_code == 400

    # 7. KELUAR OUTSTANDING pasca-void pertanggungjawaban tidak lagi dianggap memiliki line aktif dan dapat di-void ulang
    with db() as c:
        assert _has_active_petty_cash_settlement(c, keluar_id) is False
    del_petty_cash(keluar_id, user=TEST_USER)
    with db() as c:
        final_keluar = c.execute("SELECT status, is_void FROM petty_cash WHERE index_id = ?", (keluar_id,)).fetchone()
        assert final_keluar["status"] == "VOID" and final_keluar["is_void"] == 1
