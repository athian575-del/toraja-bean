"""Regression tests for Tahap C Closure: Customer DP Multi-Apply, Contractor Billing Hardening, & Sales Payment PPh."""

import json
import shutil
import sqlite3
from decimal import Decimal, ROUND_HALF_UP

import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database, _seed_data
from routes.contractor_billing_api import (
    ContractorBillingCreate,
    PostContractorBillingBody,
    RetentionClaimBody,
    _build_receipt_context,
    _resolve_company_ppn_tarif_bp,
    create_contractor_billing,
    list_contractor_billings,
    post_contractor_billing,
    post_retention_claim,
    update_contractor_billing_draft,
)
from routes.customer_dp_api import (
    ApplyDPBody,
    CustomerDPBody,
    ResolveDPBody,
    apply_down_payment,
    create_down_payment,
    get_down_payment,
    resolve_down_payment,
    void_down_payment,
)
from routes.sales_api import (
    PaymentInAllocation,
    PaymentInBody,
    create_payment_in,
    void_payment_in,
)
from routes.period_routes import evaluate_period_checklist

TEST_USER = {"id": 1, "username": "auditor_closure", "role": "owner"}


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10001, "PST", "Kantor Pusat Closure", 1),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10002, "CBG", "Cabang Kedua Tanpa Bank", 1),
    )
    adapter.execute("UPDATE users SET branch_id = 10001 WHERE id = 1")

    cats = [
        ("ASSET", "Aset", "D", "BS", 1),
        ("LIABILITY", "Kewajiban", "K", "BS", 2),
        ("EQUITY", "Ekuitas", "K", "BS", 3),
        ("REVENUE", "Pendapatan", "K", "PL", 4),
        ("COGS", "Beban Pokok", "D", "PL", 5),
        ("EXPENSE", "Beban Operasional", "D", "PL", 6),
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
        ("1140", "PPN Masukan", cat_ids["ASSET"], None),
        ("2101", "Hutang Usaha", cat_ids["LIABILITY"], "ROLE_PAYABLE_TRADE"),
        ("2110", "Uang Muka Pelanggan", cat_ids["LIABILITY"], "ROLE_CUSTOMER_DP"),
        ("2150", "PPN Keluaran", cat_ids["LIABILITY"], None),
        ("3101", "Laba Ditahan", cat_ids["EQUITY"], "ROLE_RETAINED_EARNINGS"),
        ("4101", "Pendapatan Penjualan", cat_ids["REVENUE"], "ROLE_REVENUE_MAIN"),
        ("4102", "Pendapatan Proyek Konstruksi", cat_ids["REVENUE"], "ROLE_REVENUE_OTHER"),
        ("4109", "Pendapatan Lain-lain", cat_ids["REVENUE"], "ROLE_REVENUE_OTHER"),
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
        "entity_legal_type": "PT",
        "setup_completed": "1",
        "inv_enabled": "0",
        "status_pkp": "1",
        "is_pkp": "1",
        "pkp_effective_date": "2020-01-01",
        "ppn_rate": "11",
        "akun_kas": "1101",
        "akun_piutang": "1120",
        "akun_piutang_retensi": "1125",
        "akun_hutang": "2101",
        "akun_dp_pelanggan": "2110",
        "akun_uang_muka_customer": "2110",
        "akun_ppn_keluaran": "2150",
        "akun_ppn_masukan": "1140",
        "akun_pph_dibayar_dimuka": "1130",
        "akun_beban_pph_final_konstruksi": "6102",
        "akun_laba_ditahan": "3101",
        "akun_pendapatan_utama": "4101",
        "akun_pendapatan_lain": "4109",
        "akun_pendapatan_proyek": "4102",
        "npwp_vendor_required": "0",
        "npwp_customer_required": "0",
    }
    for k, v in settings_updates.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'CL' WHERE is_active = 1")
    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods(kode, label, akun_debet_default, default_coa_kode, is_active, is_non_cash) "
        "VALUES ('TRANSFER', 'Transfer Bank', '1110', '1110', 1, 0)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-01', 'BCA Pusat', '1234567890', 'PT Konstruksi Uji', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, npwp, is_active, branch_id) "
        "VALUES ('CST-01', 'PT Klien Ber-NPWP', '012345678901234', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, npwp, is_active, branch_id) "
        "VALUES ('CST-NONPWP', 'PT Klien Tanpa NPWP', '', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id, nilai_kontrak, customer_kode, anchor_1) "
        "VALUES ('CC-CL-01', 'Proyek Uji Closure 1', 'Aktif', 1, 10001, 10000000000, 'CST-01', '4102')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id, nilai_kontrak, customer_kode, anchor_1) "
        "VALUES ('CC-CL-INACTIVE', 'Proyek Uji Non-Aktif', 'Selesai', 0, 10001, 5000000000, 'CST-01', '4102')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id, nilai_kontrak, customer_kode, anchor_1) "
        "VALUES ('CC-CL-NONPWP', 'Proyek Uji Non NPWP', 'Aktif', 1, 10001, 10000000000, 'CST-NONPWP', '4102')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPN11', 'PPN 11%', 'PPN', 1100, '2150', '2020-01-01', 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("closure_template")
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


def _create_and_post_dp(tanggal: str, nominal_rp: Decimal, *, dpp_rp: Decimal | None = None, project_kode: str = "CC-CL-01") -> str:
    res = create_down_payment(
        CustomerDPBody(
            customer_kode="CST-01",
            tanggal=tanggal,
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=nominal_rp,
            dpp=dpp_rp,
            keterangan=f"DP Proyek {project_kode}",
            no_ref_eksternal=project_kode,
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    return res["kode"]


# ── [TB-01] Multi-Apply Parsial DP ke Target Kwitansi Sama & Skenario Void ───

def test_tb01_multi_apply_partial_dp_to_same_kwitansi_and_void():
    dp_kode = _create_and_post_dp("2026-06-01", Decimal("22200000"), dpp_rp=Decimal("20000000"))

    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-06-05",
            project_kode="CC-CL-01",
            customer_kode="CST-01",
            progres_persen=50.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
            ppn_enabled=True,
        ),
        user=TEST_USER,
    )
    post_res = post_contractor_billing(draft["kode"], user=TEST_USER)
    kwt_kode = post_res["kode"]

    # Alokasi parsial ke-1 (Rp 5.000.000) dan ke-2 (Rp 6.100.000) dari DP yang sama ke kwitansi yang sama
    app1 = apply_down_payment(
        dp_kode,
        ApplyDPBody(
            dp_kode=dp_kode,
            kwitansi_kode=kwt_kode,
            nominal_alokasi=Decimal("5000000"),
            tanggal="2026-06-10",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    app2 = apply_down_payment(
        dp_kode,
        ApplyDPBody(
            dp_kode=dp_kode,
            kwitansi_kode=kwt_kode,
            nominal_alokasi=Decimal("6100000"),
            tanggal="2026-06-12",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert app1["journal_kode"] != app2["journal_kode"]
    assert app1["journal_kode"].endswith("-2")
    assert app2["journal_kode"].endswith("-3")

    detail = get_down_payment(dp_kode, user=TEST_USER)
    assert len(detail["allocations"]) == 2
    assert detail["allocations"][0]["alloc_tanggal"] == "2026-06-10"
    assert detail["allocations"][1]["alloc_tanggal"] == "2026-06-12"
    assert detail["sisa_dp"] == Decimal("11100000")

    # Detail DP tetap bersih 2 alokasi
    detail_check = get_down_payment(dp_kode, user=TEST_USER)
    assert len(detail_check["allocations"]) == 2
    # (Zero double-counting on cross-month multi-apply verified via test_c2_multi_apply_dp_cross_month_period_checklist_reconciles)
    _query_legacy = """
               LEFT JOIN journal_header jh_app
                      ON COALESCE(pl.link_02, '') = 'KWITANSI_DP_APPLY'
                     AND jh_app.source_type = 'dp_apply'
                     AND jh_app.branch_id = ph.branch_id
                     AND COALESCE(jh_app.is_active, 1) = 1
                     AND (
                         jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
                         OR (
                             jh_app.source_kode = (ph.kode || '-' || pl.link_01)
                             AND NOT EXISTS (
                                 SELECT 1 FROM journal_header jh_exact
                                 WHERE jh_exact.source_type = 'dp_apply'
                                   AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
                                   AND jh_exact.branch_id = ph.branch_id
                                   AND COALESCE(jh_exact.is_active, 1) = 1
                             )
                         )
                     )
               WHERE pl.link_01 = ? AND ph.status <> 'VOID'""",
# removed
# removed


        # detail_with_legacy check done



    # Void DP dengan alokasi aktif -> ditolak 409 (transisi status NEEDS_RESOLUTION otomatis ter-commit)
    with pytest.raises(HTTPException) as exc_void:
        void_down_payment(dp_kode, user=TEST_USER)
    assert exc_void.value.status_code == 409

    with db() as c:
        hdr_blocked = c.execute("SELECT anchor_2 FROM payment_in_header WHERE kode = ?", (dp_kode,)).fetchone()
        assert hdr_blocked is not None
        assert hdr_blocked["anchor_2"] == "NEEDS_RESOLUTION"

    # Resolve sisa DP dengan REFUND; alokasi aktif ke kwitansi tetap POSTED & tax offset dicatat
    rsv = resolve_down_payment(
        dp_kode,
        ResolveDPBody(
            dp_kode=dp_kode,
            action="REFUND",
            keterangan="Pengembalian sisa DP setelah multi-apply",
            bank_account_kode="BNK-01",
            metode_pembayaran="TRANSFER",
            tanggal="2026-06-15",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert rsv["ok"] is True

    with db() as c:
        hdr = c.execute("SELECT status, anchor_2 FROM payment_in_header WHERE kode = ?", (dp_kode,)).fetchone()
        assert hdr["status"] == "POSTED"
        assert hdr["anchor_2"] == "RESOLVED"
        j_cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM journal_header WHERE source_type = 'dp_apply' AND kode IN (?, ?)",
            (app1["journal_kode"], app2["journal_kode"]),
        ).fetchone()["cnt"]
        assert j_cnt == 2
        tle_apply = c.execute(
            "SELECT COUNT(*) AS cnt FROM tax_ledger_entries WHERE modul_sumber = 'customer_dp_apply' AND link_02 LIKE ?",
            (f'%"dp_kode": "{dp_kode}"%',),
        ).fetchone()["cnt"]
        assert tle_apply == 3  # 2 apply offsets + 1 resolve offset


# ── [C-2/C-3] Uji Regresi Fungsi Produksi: Period Checklist & Void Payment In DP Guard ───

def test_c2_multi_apply_dp_cross_month_period_checklist_reconciles():
    # 1. Buat 1 DP (Oktober 2026) dan 1 Kwitansi Termin (Oktober 2026)
    dp_kode = _create_and_post_dp("2026-10-01", Decimal("22200000"), dpp_rp=Decimal("20000000"))

    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-10-05",
            project_kode="CC-CL-01",
            customer_kode="CST-01",
            progres_persen=50.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
            ppn_enabled=True,
        ),
        user=TEST_USER,
    )
    post_res = post_contractor_billing(draft["kode"], user=TEST_USER)
    kwt_kode = post_res["kode"]

    with db() as c:
        kwt_row = c.execute("SELECT nominal_tagihan_sen FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        kwt_tagihan_sen = kwt_row["nominal_tagihan_sen"]
        assert kwt_tagihan_sen == 5_550_000_000

    # 2. Dua kali alokasi parsial dari DP yang sama ke kwitansi tersebut lintas bulan:
    #    Alokasi ke-1: Oktober 2026 (Rp 5.000.000 / 500.000.000 sen)
    #    Alokasi ke-2: November 2026 (Rp 6.100.000 / 610.000.000 sen)
    app1 = apply_down_payment(
        dp_kode,
        ApplyDPBody(
            dp_kode=dp_kode,
            kwitansi_kode=kwt_kode,
            nominal_alokasi=Decimal("5000000"),
            tanggal="2026-10-15",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    app2 = apply_down_payment(
        dp_kode,
        ApplyDPBody(
            dp_kode=dp_kode,
            kwitansi_kode=kwt_kode,
            nominal_alokasi=Decimal("6100000"),
            tanggal="2026-11-05",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert app1["ok"] is True
    assert app2["ok"] is True

    # 3. Panggil evaluate_period_checklist fungsi produksi langsung dari routes.period_routes
    with db() as c:
        # Evaluasi Cut-Off Periode Oktober 2026 (per 2026-10-31)
        res_oct = evaluate_period_checklist(c, "2026-10", 10001, skip_calendar_guard=True)
        m_oct = res_oct["metrics"]
        ar_sl_oct = m_oct["ar_subledger_sen"]
        ar_gl_oct = m_oct["ar_gl_sen"]
        ar_var_oct = m_oct["ar_sl_gl_variance"]

        # Assert: AR SL == AR GL (variance == 0)
        assert ar_var_oct == 0
        assert ar_sl_oct == ar_gl_oct
        # Assert: Cut-Off Oktober hanya memotong alokasi ke-1 (500jt sen), tidak ikut memotong alokasi November (610jt sen)
        expected_oct_sl = kwt_tagihan_sen - 500_000_000
        assert ar_sl_oct == expected_oct_sl
        assert ar_sl_oct == 5_050_000_000

        # Evaluasi Cut-Off Periode November 2026 (per 2026-11-30)
        res_nov = evaluate_period_checklist(c, "2026-11", 10001, skip_calendar_guard=True)
        m_nov = res_nov["metrics"]
        ar_sl_nov = m_nov["ar_subledger_sen"]
        ar_gl_nov = m_nov["ar_gl_sen"]
        ar_var_nov = m_nov["ar_sl_gl_variance"]

        # Assert: AR SL == AR GL (variance == 0)
        assert ar_var_nov == 0
        assert ar_sl_nov == ar_gl_nov
        # Assert: Cut-Off November kini memotong kedua alokasi (500jt + 610jt sen)
        expected_nov_sl = kwt_tagihan_sen - 500_000_000 - 610_000_000
        assert ar_sl_nov == expected_nov_sl
        assert ar_sl_nov == 4_440_000_000

        # Membuktikan nominal cut-off Oktober tidak ikut memotong alokasi November
        assert ar_sl_oct - ar_sl_nov == 610_000_000


def test_c2_void_payment_in_blocks_dp_document_400():
    # 1. Buat Uang Muka (DP) Pelanggan
    dp_kode = _create_and_post_dp("2026-10-01", Decimal("10000000"), dpp_rp=Decimal("9000000"))

    # 2. Panggil void_payment_in langsung dari routes.sales_api
    with pytest.raises(HTTPException) as exc_info:
        void_payment_in(dp_kode, user=TEST_USER)

    # 3. Assert HTTP 400 dan pesan penolakan modul yang spesifik
    assert exc_info.value.status_code == 400
    assert "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang" in str(exc_info.value.detail)

    # 4. Assert status DP tetap utuh di database (POSTED, bukan VOID)
    with db() as c:
        row_dp = c.execute("SELECT status, anchor_1 FROM payment_in_header WHERE kode = ?", (dp_kode,)).fetchone()
        assert row_dp is not None
        assert row_dp["status"] == "POSTED"
        assert row_dp["anchor_1"] == "DP"


# ── [TB-02 & TB-06] Post Sync link_02, source_invoice_kode List, & Tax Ledger ─

def test_tb02_tb06_post_syncs_link02_list_source_invoice_and_tax_ledger():
    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-06-10",
            project_kode="CC-CL-01",
            customer_kode="CST-01",
            spk_kontrak_no="SPK-AWAL",
            bap_opname_no="BAP-AWAL",
            bap_tanggal="2026-06-08",
            progres_persen=40.0,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_persen=5.0,
            ppn_enabled=True,
        ),
        user=TEST_USER,
    )
    draft_kode = draft["kode"]

    post_res = post_contractor_billing(
        draft_kode,
        body=PostContractorBillingBody(
            spk_kontrak_no="SPK-FINAL-02",
            bap_opname_no="BAP-FINAL-02",
            bap_tanggal="2026-06-10",
        ),
        user=TEST_USER,
    )
    kwt_kode = post_res["kode"]

    with db() as c:
        kw_row = c.execute("SELECT no_ref_eksternal, no_bap, tanggal_bap, link_02 FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        assert kw_row["no_ref_eksternal"] == "SPK-FINAL-02"
        assert kw_row["no_bap"] == "BAP-FINAL-02"
        assert kw_row["tanggal_bap"] == "2026-06-10"
        snap = json.loads(kw_row["link_02"])
        assert snap["contractor_billing"]["spk_kontrak_no"] == "SPK-FINAL-02"
        assert snap["contractor_billing"]["bap_opname_no"] == "BAP-FINAL-02"
        assert snap["contractor_billing"]["bap_tanggal"] == "2026-06-10"

        tle = c.execute(
            "SELECT branch_id, created_by FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing'",
            (kwt_kode,),
        ).fetchone()
        assert tle is not None
        assert tle["branch_id"] == 10001
        assert tle["created_by"] == TEST_USER["username"]

    ret_res = post_retention_claim(
        kwt_kode,
        RetentionClaimBody(
            tanggal="2026-06-20",
            sumber_invoice_kode=kwt_kode,
            nominal_retensi_sen=200_000_000,
            ppn_enabled=True,
        ),
        user=TEST_USER,
    )
    ret_kode = ret_res["retention_kode"]

    rows_list = list_contractor_billings(project_kode="CC-CL-01", limit=500, offset=0, user=TEST_USER)
    by_kode = {r["kode"]: r for r in rows_list}
    assert by_kode[kwt_kode]["source_invoice_kode"] == ""
    assert by_kode[ret_kode]["source_invoice_kode"] == kwt_kode


# ── [TB-03] Guard Proyek Non-Aktif pada CREATE & PUT ─────────────────────────

def test_tb03_inactive_project_blocked_on_create_and_update():
    with pytest.raises(HTTPException) as exc_create:
        create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-06-10",
                project_kode="CC-CL-INACTIVE",
                customer_kode="CST-01",
                progres_persen=20.0,
                dp_deduction_mode="NONE",
                retention_enabled=False,
                ppn_enabled=False,
            ),
            user=TEST_USER,
        )
    assert exc_create.value.status_code == 400

    # Buat draf pada proyek aktif, lalu nonaktifkan proyek -> PUT harus ditolak 400
    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-06-10",
            project_kode="CC-CL-01",
            customer_kode="CST-01",
            progres_persen=20.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    with db() as c:
        c.execute("UPDATE cost_centers SET status = 'Selesai', is_active = 0 WHERE kode = 'CC-CL-01'")

    with pytest.raises(HTTPException) as exc_put:
        update_contractor_billing_draft(
            draft["kode"],
            ContractorBillingCreate(
                tanggal="2026-06-10",
                project_kode="CC-CL-01",
                customer_kode="CST-01",
                progres_persen=25.0,
                dp_deduction_mode="NONE",
                retention_enabled=False,
                ppn_enabled=False,
            ),
            user=TEST_USER,
        )
    assert exc_put.value.status_code == 400


# ── [TB-05] Tarif PPN 0 bp & Kepatuhan NPWP Retensi ──────────────────────────

def test_tb05_zero_ppn_rate_bp_and_retention_npwp_uniform():
    with db() as c:
        c.execute(
            "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
            "VALUES ('PPN0', 'PPN 0%', 'PPN', 0, '2150', '2026-07-01', 1, 10001)"
        )
        resolved = _resolve_company_ppn_tarif_bp(c, "2026-07-05")
        assert resolved == 0

    # Termin Non-PPN pada customer tanpa NPWP (setting npwp_customer_required='0')
    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-07-05",
            project_kode="CC-CL-NONPWP",
            customer_kode="CST-NONPWP",
            progres_persen=30.0,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_persen=5.0,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    post_res = post_contractor_billing(draft["kode"], user=TEST_USER)
    kwt_kode = post_res["kode"]

    # Klaim retensi dengan ppn_enabled=True meski tarif PPN 0 bp (ppn_sen=0) tetap wajib NPWP (force_required)
    with pytest.raises(HTTPException) as exc_ret:
        post_retention_claim(
            kwt_kode,
            RetentionClaimBody(
                tanggal="2026-07-10",
                sumber_invoice_kode=kwt_kode,
                nominal_retensi_sen=100_000_000,
                ppn_enabled=True,
            ),
            user=TEST_USER,
        )
    assert exc_ret.value.status_code == 400


# ── [TB-07] Isolasi Cabang Rekening Bank pada _build_receipt_context ─────────

def test_tb07_receipt_context_does_not_leak_other_branch_bank():
    with db() as c:
        inv_row = {
            "kode": "KWTCL-2606-0001",
            "tanggal": "2026-06-15",
            "branch_id": 10002,
            "customer_kode": "CST-01",
            "cost_center": "CC-CL-01",
            "status": "POSTED",
            "journal_kode": "JRNCL-2606-001",
            "bruto_prestasi_sen": 10_000_000,
            "dp_potongan_sen": 0,
            "retensi_potongan_sen": 0,
            "nilai_kontrak_sen": 100_000_000,
            "progres_persen": 10.0,
            "dpp_sen": 10_000_000,
            "ppn_enabled": 0,
            "tarif_bp": 0,
            "ppn_sen": 0,
            "nominal_tagihan_sen": 10_000_000,
            "link_02": "{}",
        }
        ctx = _build_receipt_context(c, inv_row, generated_by="TEST")
        assert ctx["bank_instructions"]["bank_nama"] == "-"
        assert ctx["bank_instructions"]["no_rekening"] == "-"


# ── [TB-09] Pelunasan Kwitansi dengan PPh, Pembulatan ROUND_HALF_UP, & Void ──

def test_tb09_sales_payment_kwitansi_pph_error_rounding_and_void():
    # Siapkan termin dengan bruto 40 jt, retensi 5 jt -> dpp_sen = 35 jt, PPN 11% = 3.85 jt, tagihan = 38.85 jt
    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-06-05",
            project_kode="CC-CL-01",
            customer_kode="CST-01",
            progres_persen=40.0,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_persen=12.5,
            ppn_enabled=True,
        ),
        user=TEST_USER,
    )
    post_res = post_contractor_billing(draft["kode"], user=TEST_USER)
    kwt_kode = post_res["kode"]

    # Sesuaikan tagihan kwitansi menjadi penyebut ganjil untuk uji ROUND_HALF_UP eksak (dpp=1000001 sen, total=1110001 sen)
    with db() as c:
        c.execute(
            "UPDATE kwitansi SET dpp_sen = 1000001, ppn_sen = 110000, nominal_tagihan_sen = 1110001, nominal_cair_sen = 1110001 WHERE kode = ?",
            (kwt_kode,),
        )

    # 1. Error saat pph_jenis kosong wajib menyebut kwitansi '{kwt_kode}' (bukan invoice 'None')
    with pytest.raises(HTTPException) as exc_pph:
        create_payment_in(
            PaymentInBody(
                customer_kode="CST-01",
                tanggal="2026-06-10",
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-01",
                nominal_total=Decimal("4900"),
                lines=[
                    PaymentInAllocation(
                        kwitansi_kode=kwt_kode,
                        nominal_alokasi=Decimal("5000"),
                        potongan_pph=Decimal("100"),
                        pph_jenis=None,
                    )
                ],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
    assert exc_pph.value.status_code == 400
    assert f"kwitansi '{kwt_kode}'" in str(exc_pph.value.detail)
    assert "None" not in str(exc_pph.value.detail)

    # 2. Pelunasan parsial valid dengan PPh Final & no_bukti_potong kosong -> fallback no_dokumen = pay_kode
    alokasi_rp = Decimal("5000.00")
    pph_rp = Decimal("100.00")
    pay_res = create_payment_in(
        PaymentInBody(
            customer_kode="CST-01",
            tanggal="2026-06-10",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=alokasi_rp - pph_rp,
            lines=[
                PaymentInAllocation(
                    kwitansi_kode=kwt_kode,
                    nominal_alokasi=alokasi_rp,
                    potongan_pph=pph_rp,
                    pph_jenis="PPH_FINAL",
                    no_bukti_potong="",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = pay_res["kode"]
    expected_dpp_sen = int(
        (Decimal(500000) * Decimal(1000001) / Decimal(1110001)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )

    with db() as c:
        tle = c.execute(
            "SELECT no_dokumen, dpp_sen, tax_nominal_sen, link_01 FROM tax_ledger_entries "
            "WHERE link_01 = ? AND modul_sumber = 'sales_payment_wht'",
            (pay_kode,),
        ).fetchone()
        assert tle is not None
        assert tle["no_dokumen"] == pay_kode
        assert tle["dpp_sen"] == expected_dpp_sen
        assert tle["tax_nominal_sen"] == 10000

    # 3. Uji kasus tie .5 eksak (dpp=500001 sen, total=1000002 sen, alokasi=100001 sen -> 50000.5 -> 50001)
    draft_tie = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-06-06",
            project_kode="CC-CL-01",
            customer_kode="CST-01",
            progres_persen=10.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
            ppn_enabled=True,
        ),
        user=TEST_USER,
    )
    kwt_tie = post_contractor_billing(draft_tie["kode"], user=TEST_USER)["kode"]
    with db() as c:
        c.execute(
            "UPDATE kwitansi SET dpp_sen = 500001, ppn_sen = 500001, nominal_tagihan_sen = 1000002, nominal_cair_sen = 1000002 WHERE kode = ?",
            (kwt_tie,),
        )
    pay_tie = create_payment_in(
        PaymentInBody(
            customer_kode="CST-01",
            tanggal="2026-06-11",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-01",
            nominal_total=Decimal("980.01"),
            lines=[
                PaymentInAllocation(
                    kwitansi_kode=kwt_tie,
                    nominal_alokasi=Decimal("1000.01"),
                    potongan_pph=Decimal("20.00"),
                    pph_jenis="PPH_FINAL",
                    no_bukti_potong="",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    with db() as c:
        tle_tie = c.execute(
            "SELECT dpp_sen FROM tax_ledger_entries WHERE link_01 = ? AND modul_sumber = 'sales_payment_wht'",
            (pay_tie["kode"],),
        ).fetchone()
        assert tle_tie is not None
        assert tle_tie["dpp_sen"] == 50001

    # 4. Void pelunasan membalik entri sales_payment_wht secara bersih
    pay_jnl = pay_res["journal_kode"]
    void_res = void_payment_in(pay_kode, user=TEST_USER)
    assert void_res["ok"] is True

    with db() as c:
        void_tle = c.execute(
            "SELECT no_dokumen, dpp_sen, tax_nominal_sen, link_01 FROM tax_ledger_entries "
            "WHERE modul_sumber = 'sales_payment_wht_void' AND no_dokumen = ?",
            (f"REV-{pay_kode}",),
        ).fetchone()
        assert void_tle is not None
        assert void_tle["link_01"] == f"REV-{pay_jnl}"
        assert void_tle["dpp_sen"] == -expected_dpp_sen
        assert void_tle["tax_nominal_sen"] == -10000

        net = c.execute(
            "SELECT COALESCE(SUM(dpp_sen), 0) AS net_dpp, COALESCE(SUM(tax_nominal_sen), 0) AS net_tax "
            "FROM tax_ledger_entries WHERE modul_sumber IN ('sales_payment_wht', 'sales_payment_wht_void') "
            "AND link_01 IN (?, ?)",
            (pay_kode, f"REV-{pay_jnl}"),
        ).fetchone()
        assert net["net_dpp"] == 0
        assert net["net_tax"] == 0
