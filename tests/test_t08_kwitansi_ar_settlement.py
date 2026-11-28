import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database, _seed_data
from routes.contractor_billing_api import (
    ContractorBillingCreate,
    RetentionClaimBody,
    VoidContractorBillingBody,
    create_contractor_billing,
    get_project_billing_context,
    list_contractor_billings,
    post_contractor_billing,
    post_retention_claim,
    void_contractor_billing,
)
from routes.customer_dp_api import (
    ApplyDPBody,
    CustomerDPBody,
    apply_down_payment,
    create_down_payment,
    get_down_payment,
    void_down_payment,
)
from routes.partner_api import del_customer, precheck_customer
from routes.period_routes import evaluate_period_checklist
from routes.project_api import assert_cost_center_safe_to_deactivate, del_cc
from routes.project_cash_absorption_api import rep_project_cash_absorption
from routes.project_profitability_api import get_project_profitability
from routes.report_pdf_api import _sales_payment_receipt_context
from routes.reports_api import rep_dp_position
from routes.sales_api import (
    PaymentInAllocation,
    PaymentInBody,
    SalesInvoiceBody,
    SalesInvoiceLineBody,
    create_invoice as create_sales_invoice,
    create_payment_in,
    get_payments_in,
    get_sales_summary,
    void_payment_in,
)

TEST_USER = {"id": 1, "username": "auditor_t08", "role": "owner"}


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
        ("1110", "Bank BCA", cat_ids["ASSET"], "ROLE_BANK_ACCOUNT"),
        ("1120", "Piutang Usaha", cat_ids["ASSET"], "ROLE_RECEIVABLE_TRADE"),
        ("1125", "Piutang Retensi", cat_ids["ASSET"], "ROLE_RECEIVABLE_RETENTION"),
        ("1130", "PPh 23 Dibayar Dimuka", cat_ids["ASSET"], None),
        ("1199", "Akun Settlement Titipan", cat_ids["ASSET"], "ROLE_CLEARING_BANK"),
        ("2101", "Hutang Usaha", cat_ids["LIABILITY"], "ROLE_PAYABLE_TRADE"),
        ("2110", "Uang Muka Pelanggan", cat_ids["LIABILITY"], "ROLE_CUSTOMER_DP"),
        ("2150", "PPN Keluaran", cat_ids["LIABILITY"], None),
        ("4101", "Pendapatan Penjualan", cat_ids["REVENUE"], "ROLE_REVENUE_MAIN"),
        ("4102", "Pendapatan Proyek Konstruksi", cat_ids["REVENUE"], "ROLE_REVENUE_OTHER"),
        ("5101", "HPP Persediaan", cat_ids["COGS"], "ROLE_COGS"),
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
        "akun_piutang": "1120",
        "akun_piutang_retensi": "1125",
        "akun_hutang": "2101",
        "akun_dp_pelanggan": "2110",
        "akun_uang_muka_customer": "2110",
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

    # Hindari factory prefix default dari config/numbering_defaults.json
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'T08' WHERE is_active = 1")
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-01', 'BCA', '123456', 'Operasional', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, npwp, is_active, branch_id) VALUES ('CST-01', 'Klien Proyek Uji', '012345678901234', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, is_active, branch_id) VALUES ('CST-02', 'Klien Bersih', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id, nilai_kontrak, customer_kode) "
        "VALUES ('CC-PRY-01', 'Proyek Gedung Uji T08', 'Aktif', 1, 10001, 10000000000, 'CST-01')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id, nilai_kontrak, customer_kode) "
        "VALUES ('CC-PRY-02', 'Proyek Retensi T08', 'Aktif', 1, 10001, 5000000000, 'CST-01')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPN11', 'PPN 11%', 'PPN', 1100, '2150', '2020-01-01', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-JASA', 'Layanan Jasa', NULL, '6102', '4101', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-JASA', 'Jasa Uji', 'JASA', 'CAT-JASA', 'PKT', 0, 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t08_template")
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


def _create_and_post_termin(
    tanggal: str = "2026-10-10",
    project_kode: str = "CC-PRY-01",
    progres_persen: float = 50.0,
    retention_enabled: bool = True,
    dp_mode: str = "NONE",
    dp_sen: int = 0,
    ppn_enabled: bool = True,
) -> dict:
    kontrak_sen = 10_000_000_000 if project_kode == "CC-PRY-01" else 5_000_000_000
    ret_sen = int(round(kontrak_sen * (progres_persen / 100.0) * 0.05)) if retention_enabled else 0
    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal=tanggal,
            project_kode=project_kode,
            customer_kode="CST-01",
            spk_kontrak_no="SPK-T08-01",
            bap_opname_no="BAP-T08-01",
            bap_tanggal=tanggal,
            progres_persen=progres_persen,
            dp_deduction_mode=dp_mode,
            dp_deduction_sen=dp_sen,
            retention_enabled=retention_enabled,
            retention_persen=5.0 if retention_enabled else 0.0,
            retention_sen=ret_sen,
            ppn_enabled=ppn_enabled,
            ppn_tarif_bp=1100 if ppn_enabled else None,
            keterangan="Termin Uji T08",
        ),
        user=TEST_USER,
    )
    posted = post_contractor_billing(draft["kode"], body=None, user=TEST_USER)
    return posted


def test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle():
    # Kontrak 100.000.000 Rp (10.000.000.000 sen), progres 40% = 40.000.000 bruto, retensi 5% = 2.000.000
    # DPP = 38.000.000 (3.800.000.000 sen), PPN 11% = 4.180.000, Tagihan Netto = 42.180.000 (4.218.000.000 sen)
    posted = _create_and_post_termin(tanggal="2026-10-10", progres_persen=40.0, retention_enabled=True)
    kwt_kode = posted["kode"]
    total_sen = posted["total_sen"]
    assert total_sen == 4_218_000_000

    # Validator PaymentInAllocation harus menolak keduanya kosong atau keduanya terisi
    with pytest.raises(Exception):
        PaymentInAllocation(nominal_alokasi=Decimal("1000"))
    with pytest.raises(Exception):
        PaymentInAllocation(invoice_kode="INV-1", kwitansi_kode=kwt_kode, nominal_alokasi=Decimal("1000"))

    # List awal: BELUM_LUNAS & masuk filter only_outstanding=True
    rows_out = list_contractor_billings(only_outstanding=True, user=TEST_USER)
    kwt_row = next(r for r in rows_out if r["kode"] == kwt_kode)
    assert kwt_row["payment_status"] == "BELUM_LUNAS"
    assert kwt_row["total_paid_sen"] == 0
    assert kwt_row["sisa_piutang_sen"] == total_sen
    assert kwt_row["has_settlement"] is False

    # Pembayaran parsial 1: Kas Transfer 20.000.000 + PPh Final 1.000.000 = 21.000.000
    pay1 = create_payment_in(
        PaymentInBody(
            customer_kode="CST-01",
            tanggal="2026-10-15",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=Decimal("20000000"),
            keterangan="Pelunasan tahap 1 termin",
            lines=[
                PaymentInAllocation(
                    kwitansi_kode=kwt_kode,
                    nominal_alokasi=Decimal("21000000"),
                    potongan_pph=Decimal("1000000"),
                    pph_jenis="PPH_FINAL",
                    no_bukti_potong="BUPOT-T08-01",
                    keterangan="Cicilan 1 kwitansi",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay1_kode = pay1["kode"]

    # Verifikasi payment_in_lines & cost_center di GL & tax_ledger_entries
    with db() as c:
        pl = c.execute(
            "SELECT * FROM payment_in_lines WHERE header_kode = ?", (pay1_kode,)
        ).fetchone()
        assert pl["sales_invoice_kode"] is None
        assert pl["link_01"] == kwt_kode
        assert '"potongan_pph_sen": 100000000' in (pl["link_02"] or "")

        ar_jl = c.execute(
            "SELECT jl.kredit, jl.cost_center FROM journal_lines jl "
            "JOIN journal_header jh ON jh.kode = jl.header_kode "
            "WHERE jh.source_kode = ? AND jl.coa_kode = '1120'",
            (pay1_kode,),
        ).fetchone()
        assert ar_jl["kredit"] == 2_100_000_000
        assert ar_jl["cost_center"] == "CC-PRY-01"

        tle = c.execute(
            "SELECT * FROM tax_ledger_entries WHERE link_01 = ?",
            (pay1_kode,),
        ).fetchone()
        assert tle is not None
        assert tle["no_dokumen"] == "BUPOT-T08-01"
        assert tle["tax_nominal_sen"] == 100_000_000

        # Konteks A5 receipt PDF & endpoint get_payments_in
        ctx_a5 = _sales_payment_receipt_context(c, pay1_kode, generated_by="auditor")
        assert ctx_a5["total_sen"] == 2_000_000_000
        assert ctx_a5["total_pph_sen"] == 100_000_000
        assert ctx_a5["rows"][0]["invoice"] == kwt_kode
        assert ctx_a5["rows"][0]["nominal"] == 2_100_000_000
        assert len(ctx_a5["totals"]) == 3

    pays_list = get_payments_in(kwitansi_kode=kwt_kode)
    assert len(pays_list) == 1
    assert pays_list[0]["kwitansi_count"] == 1
    assert pays_list[0]["sales_count"] == 0
    assert pays_list[0]["target_kodes"] == [kwt_kode]
    assert Decimal(str(pays_list[0]["potongan_pph_total"])) == Decimal("1000000")

    # Status kwitansi harus PARTIAL
    rows_mid = list_contractor_billings(user=TEST_USER)
    kwt_mid = next(r for r in rows_mid if r["kode"] == kwt_kode)
    assert kwt_mid["payment_status"] == "PARTIAL"
    assert kwt_mid["total_paid_sen"] == 2_100_000_000
    assert kwt_mid["sisa_piutang_sen"] == 2_118_000_000
    assert kwt_mid["has_settlement"] is True

    # Void kwitansi saat ada settlement aktif harus ditolak (400/409)
    with pytest.raises(HTTPException) as exc_void_kwt:
        void_contractor_billing(
            kwt_kode, VoidContractorBillingBody(alasan="Coba void padahal sudah dibayar"), user=TEST_USER
        )
    assert exc_void_kwt.value.status_code in (400, 409)

    # Over-allocation > sisa piutang harus ditolak 400
    with pytest.raises(HTTPException) as exc_over:
        create_payment_in(
            PaymentInBody(
                customer_kode="CST-01",
                tanggal="2026-10-16",
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-01",
                nominal_total=Decimal("22000000"),
                lines=[PaymentInAllocation(kwitansi_kode=kwt_kode, nominal_alokasi=Decimal("22000000"))],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
    assert exc_over.value.status_code == 400

    # Pelunasan sisa 21.180.000 via SETTLEMENT
    pay2 = create_payment_in(
        PaymentInBody(
            customer_kode="CST-01",
            tanggal="2026-10-18",
            payment_method_kode="SETTLEMENT",
            settlement_coa_kode="1199",
            nominal_total=Decimal("21180000"),
            lines=[PaymentInAllocation(kwitansi_kode=kwt_kode, nominal_alokasi=Decimal("21180000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay2_kode = pay2["kode"]

    rows_lunas = list_contractor_billings(user=TEST_USER)
    kwt_lunas = next(r for r in rows_lunas if r["kode"] == kwt_kode)
    assert kwt_lunas["payment_status"] == "LUNAS"
    assert kwt_lunas["sisa_piutang_sen"] == 0
    assert all(r["kode"] != kwt_kode for r in list_contractor_billings(only_outstanding=True, user=TEST_USER))

    # Konteks termin proyek tidak membocorkan amortisasi DP dan mencatat kedua pelunasan riil
    ctx_proj = get_project_billing_context("CC-PRY-01", user=TEST_USER)
    assert len(ctx_proj["payment_recap"]) == 2
    assert sum(p["nilai_sen"] for p in ctx_proj["payment_recap"]) == 4_218_000_000

    # Void kedua pembayaran -> status kembali PARTIAL lalu BELUM_LUNAS, & tax ledger direverse non-destruktif
    void_payment_in(pay2_kode, user=TEST_USER)
    kwt_after_v2 = next(r for r in list_contractor_billings(user=TEST_USER) if r["kode"] == kwt_kode)
    assert kwt_after_v2["payment_status"] == "PARTIAL"
    assert kwt_after_v2["sisa_piutang_sen"] == 2_118_000_000

    void_payment_in(pay1_kode, user=TEST_USER)
    kwt_after_v1 = next(r for r in list_contractor_billings(user=TEST_USER) if r["kode"] == kwt_kode)
    assert kwt_after_v1["payment_status"] == "BELUM_LUNAS"
    assert kwt_after_v1["sisa_piutang_sen"] == total_sen
    assert kwt_after_v1["has_settlement"] is False

    with db() as c:
        net_tle = c.execute(
            "SELECT COALESCE(SUM(tax_nominal_sen), 0) AS net_sen FROM tax_ledger_entries "
            "WHERE modul_sumber LIKE 'sales_payment_wht%'",
        ).fetchone()["net_sen"]
        assert net_tle == 0


def test_t08_f48_retention_claim_payment_cycle():
    termin = _create_and_post_termin(
        tanggal="2026-10-05", project_kode="CC-PRY-02", progres_persen=100.0, retention_enabled=True
    )
    # Kontrak 50jt -> retensi 5% = 2.5jt (250.000.000 sen)
    ret_claim = post_retention_claim(
        termin["kode"],
        RetentionClaimBody(
            tanggal="2026-10-20",
            sumber_invoice_kode=termin["kode"],
            nominal_retensi_sen=250_000_000,
            ppn_enabled=True,
            ppn_tarif_bp=1100,
            keterangan="Klaim retensi 5%",
        ),
        user=TEST_USER,
    )
    ret_kode = ret_claim["retention_kode"]

    outs = list_contractor_billings(only_outstanding=True, user=TEST_USER)
    ret_row = next(r for r in outs if r["kode"] == ret_kode)
    assert ret_row["tipe"] == "RETENSI"
    assert ret_row["sisa_piutang_sen"] == 277_500_000

    create_payment_in(
        PaymentInBody(
            customer_kode="CST-01",
            tanggal="2026-10-22",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=Decimal("2775000"),
            lines=[PaymentInAllocation(kwitansi_kode=ret_kode, nominal_alokasi=Decimal("2775000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    ret_done = next(r for r in list_contractor_billings(user=TEST_USER) if r["kode"] == ret_kode)
    assert ret_done["payment_status"] == "LUNAS"
    assert ret_done["sisa_piutang_sen"] == 0


def test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization():
    # 1. Buat DP Pelanggan Rp 10.000.000
    dp_res = create_down_payment(
        CustomerDPBody(
            customer_kode="CST-01",
            tanggal="2026-10-01",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=Decimal("10000000"),
            dpp=Decimal("10000000"),
            keterangan="DP Kontrak T08",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    dp_kode = dp_res["kode"]

    # 2. Terbitkan Kwitansi Termin dengan pemotongan DP awal (PRO_RATA = 10% x 50jt? Pro-rata dr 10jt atas 100jt = 10%, jadi 5jt teramortisasi di penerbitan)
    kwt1 = _create_and_post_termin(
        tanggal="2026-10-05",
        project_kode="CC-PRY-01",
        progres_persen=20.0,
        retention_enabled=False,
        dp_mode="FIXED_AMOUNT",
        dp_sen=300_000_000,  # potong DP 3jt saat terbit -> nominal_tagihan_sen sdh NETTO
        ppn_enabled=False,
    )
    # Bruto 20jt - DP 3jt = 17jt (1.700.000.000 sen)
    assert kwt1["total_sen"] == 1_700_000_000
    row1 = next(r for r in list_contractor_billings(user=TEST_USER) if r["kode"] == kwt1["kode"])
    # Amortisasi awal (KWITANSI_DP_AMORTIZATION) TIDAK boleh dianggap sudah melunasi tagihan netto!
    assert row1["total_paid_sen"] == 0
    assert row1["sisa_piutang_sen"] == 1_700_000_000
    assert row1["payment_status"] == "BELUM_LUNAS"

    # 3. Alokasikan sisa DP lanjutan (4jt) ke kwt1 via apply_down_payment -> link_02 = 'KWITANSI_DP_APPLY'
    apply_res = apply_down_payment(
        dp_kode,
        ApplyDPBody(
            dp_kode=dp_kode,
            kwitansi_kode=kwt1["kode"],
            nominal_alokasi=Decimal("4000000"),
            tanggal="2026-10-12",
            keterangan="Potong DP lanjutan untuk termin 1",
        ),
        user=TEST_USER,
    )
    assert apply_res["ok"] is True
    assert apply_res["kwitansi_kode"] == kwt1["kode"]
    assert apply_res["target_kode"] == kwt1["kode"]

    # Verifikasi KWITANSI_DP_APPLY mengurangi sisa piutang kwt1
    row1_after = next(r for r in list_contractor_billings(user=TEST_USER) if r["kode"] == kwt1["kode"])
    assert row1_after["total_paid_sen"] == 400_000_000
    assert row1_after["sisa_piutang_sen"] == 1_300_000_000
    assert row1_after["payment_status"] == "PARTIAL"

    # Detail DP & Laporan posisi DP & Laporan cash absorption konsisten (DP awal 10jt - 3jt - 4jt = 3jt sisa DP)
    dp_detail = get_down_payment(dp_kode)
    assert Decimal(str(dp_detail["sisa_dp"])) == Decimal("3000000")
    alloc_kodes = [a["doc_kode"] for a in dp_detail["allocations"]]
    assert kwt1["kode"] in alloc_kodes

    dp_rep = rep_dp_position(customer_kode="CST-01")
    dp_row = next(r for r in dp_rep["documents"] if r["kode"] == dp_kode)
    assert Decimal(str(dp_row["sisa"])) == Decimal("3000000")
    assert Decimal(str(dp_row["allocated"])) == Decimal("7000000")

    # Project cash absorption juga membaca KWITANSI_DP_APPLY
    absorb = rep_project_cash_absorption(cost_center="CC-PRY-01")
    proj_row = next(p for p in absorb["projects"] if p["cost_center"] == "CC-PRY-01")
    assert Decimal(str(proj_row["dp_applied"])) >= Decimal("7000000")

    # Void DP saat ada alokasi aktif ke kwitansi -> ditolak 409 (non-destructive guard)
    with pytest.raises(HTTPException) as exc_void_dp:
        void_down_payment(dp_kode, user=TEST_USER)
    assert exc_void_dp.value.status_code == 409

    # Void kwitansi saat ada DP apply aktif -> ditolak (400/409)
    with pytest.raises(HTTPException) as exc_kwt:
        void_contractor_billing(kwt1["kode"], VoidContractorBillingBody(alasan="Coba void"), user=TEST_USER)
    assert exc_kwt.value.status_code in (400, 409)


def test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void():
    # DP 10jt di 2026-10-01
    dp_res = create_down_payment(
        CustomerDPBody(
            customer_kode="CST-01",
            tanggal="2026-10-01",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=Decimal("10000000"),
            dpp=Decimal("10000000"),
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    # Kwitansi 20jt - 2jt DP awal = 18jt tagihan netto di 2026-10-10
    kwt = _create_and_post_termin(
        tanggal="2026-10-10",
        project_kode="CC-PRY-01",
        progres_persen=20.0,
        retention_enabled=False,
        dp_mode="FIXED_AMOUNT",
        dp_sen=200_000_000,
        ppn_enabled=False,
    )
    assert kwt["total_sen"] == 1_800_000_000

    # Pelunasan 5jt pada 2026-10-15, yang kemudian di-VOID pada 2026-11-05!
    pay_oct = create_payment_in(
        PaymentInBody(
            customer_kode="CST-01",
            tanggal="2026-10-15",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=Decimal("5000000"),
            lines=[PaymentInAllocation(kwitansi_kode=kwt["kode"], nominal_alokasi=Decimal("5000000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    void_payment_in(pay_oct["kode"], user=TEST_USER)

    # DP Apply 3jt baru terjadi di November 2026-11-02
    apply_down_payment(
        dp_res["kode"],
        ApplyDPBody(
            dp_kode=dp_res["kode"],
            kwitansi_kode=kwt["kode"],
            nominal_alokasi=Decimal("3000000"),
            tanggal="2026-11-02",
        ),
        user=TEST_USER,
    )

    with db() as c:
        chk_oct = evaluate_period_checklist(c, "2026-10", 10001, skip_calendar_guard=True)
        chk_nov = evaluate_period_checklist(c, "2026-11", 10001, skip_calendar_guard=True)

    # Per 2026-10-31: tagihan 18jt, dikurangi pay_oct 5jt (karena void baru Nov!), belum dikurangi DP Apply Nov 3jt -> open AR = 13jt
    assert chk_oct["metrics"]["ar_subledger_sen"] == 1_300_000_000
    assert chk_oct["metrics"]["ar_gl_sen"] == 1_300_000_000
    assert chk_oct["metrics"]["ar_sl_gl_variance"] == 0

    # Per 2026-11-30: tagihan 18jt, pay_oct sudah VOID di Nov, dikurangi DP Apply Nov 3jt -> open AR = 15jt
    assert chk_nov["metrics"]["ar_subledger_sen"] == 1_500_000_000
    assert chk_nov["metrics"]["ar_gl_sen"] == 1_500_000_000
    assert chk_nov["metrics"]["ar_sl_gl_variance"] == 0


def test_t08_f51_reports_guards_and_summaries_include_kwitansi():
    # Sales Invoice 5jt
    si = create_sales_invoice(
        SalesInvoiceBody(
            no_invoice="",
            tanggal="2026-10-08",
            customer_kode="CST-01",
            ppn_enabled=False,
            lines=[
                SalesInvoiceLineBody(
                    coa_kode="4101",
                    nominal=Decimal("5000000"),
                    inv_item_kode="ITM-JASA",
                    qty=1.0,
                    satuan="PKT",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert si["kode"]

    # Kwitansi Termin Proyek 20jt (retensi 5% = 1jt -> 19jt)
    kwt = _create_and_post_termin(
        tanggal="2026-10-10",
        project_kode="CC-PRY-01",
        progres_persen=20.0,
        retention_enabled=True,
        ppn_enabled=False,
    )
    assert kwt["total_sen"] == 1_900_000_000

    # 1. get_sales_summary: sales_invoices terpisah + kwitansi + combined
    summary = get_sales_summary()
    s_row = next(r for r in summary if r["customer_kode"] == "CST-01")
    assert s_row["jumlah_invoice"] == 1
    assert Decimal(str(s_row["sisa_piutang"])) == Decimal("5000000")
    assert s_row["jumlah_kwitansi"] == 1
    assert Decimal(str(s_row["sisa_piutang_kwitansi"])) == Decimal("19000000")
    assert Decimal(str(s_row["sisa_piutang_gabungan"])) == Decimal("24000000")

    # 2. precheck_customer & del_customer terblokir untuk CST-01 yang punya kwitansi aktif
    pre = precheck_customer("CST-01")
    assert pre["can_delete"] is False
    assert pre["impact"]["kwitansi"] >= 1
    with pytest.raises(HTTPException) as exc_cust:
        del_customer("CST-01", user=TEST_USER)
    assert exc_cust.value.status_code == 400
    assert "kwitansi proyek" in str(exc_cust.value.detail).lower()

    # 3. project_api guards untuk CC-PRY-01
    with db() as c:
        with pytest.raises(HTTPException) as exc_proj_deact:
            assert_cost_center_safe_to_deactivate(c, "CC-PRY-01")
        assert exc_proj_deact.value.status_code in (400, 409)

    with pytest.raises(HTTPException) as exc_proj_del:
        del_cc("CC-PRY-01", user=TEST_USER)
    assert exc_proj_del.value.status_code in (400, 409)

    # 4. project_profitability_api mencakup contractor_billings pada transactions & documents
    prof = get_project_profitability("CC-PRY-01")
    kwt_txs = prof["transactions"]["contractor_billings"]
    kwt_docs = prof["documents"]["contractor_billings"]
    assert any(t["kode"] == kwt["kode"] for t in kwt_txs)
    assert any(d["kode"] == kwt["kode"] for d in kwt_docs)
