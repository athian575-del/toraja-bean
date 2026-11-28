"""Integration tests for Wave 1 Hardening: Contractor Billing VOID, Retention Tax Ledger, & NPWP Compliance."""

import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException

from core.commercial_tax_settlement_service import get_commercial_settlement_preview
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from gl_engine.reports import commercial_tax_summary
from migrations.runner import _create_database, _seed_data
from routes.contractor_billing_api import (
    ContractorBillingCreate,
    RetentionClaimBody,
    VoidContractorBillingBody,
    create_contractor_billing,
    post_contractor_billing,
    post_retention_claim,
    update_contractor_billing_draft,
    void_contractor_billing,
)
from routes.customer_dp_api import (
    CustomerDPBody,
    ResolveDPBody,
    create_down_payment,
    resolve_down_payment,
)

TEST_USER = {"id": 1, "username": "auditor_wave1", "role": "owner"}


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10001, "PST", "Kantor Pusat Wave1", 1),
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

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'W1' WHERE is_active = 1")
    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods(kode, label, default_coa_kode, is_active) "
        "VALUES ('TRANSFER', 'Transfer Bank', '1110', 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-01', 'BCA', '123456', 'Operasional', '1110', 1, 10001)"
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
        "VALUES ('CC-W1-01', 'Proyek Uji Wave 1', 'Aktif', 1, 10001, 10000000000, 'CST-01', '4102')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id, nilai_kontrak, customer_kode, anchor_1) "
        "VALUES ('CC-W1-NONPWP', 'Proyek Uji Non NPWP', 'Aktif', 1, 10001, 10000000000, 'CST-NONPWP', '4102')"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('PPN11', 'PPN 11%', 'PPN', 1100, '2150', '2020-01-01', 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("wave1_template")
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


def _create_and_post_dp(tanggal: str, nominal_rp: Decimal, *, project_kode: str = "CC-W1-01", dpp_rp: Decimal | None = None) -> str:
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


def _create_and_post_termin(
    *,
    tanggal: str = "2026-06-10",
    project_kode: str = "CC-W1-01",
    customer_kode: str = "CST-01",
    progres_persen: float = 40.0,
    dp_deduction_mode: str = "NONE",
    dp_deduction_sen: int = 0,
    retention_enabled: bool = False,
    retention_persen: float = 0.0,
    ppn_enabled: bool = True,
) -> dict:
    draft = create_contractor_billing(
        ContractorBillingCreate(
            tanggal=tanggal,
            project_kode=project_kode,
            customer_kode=customer_kode,
            progres_persen=progres_persen,
            dp_deduction_mode=dp_deduction_mode,
            dp_deduction_sen=dp_deduction_sen,
            retention_enabled=retention_enabled,
            retention_persen=retention_persen,
            ppn_enabled=ppn_enabled,
        ),
        user=TEST_USER,
    )
    return post_contractor_billing(draft["kode"], user=TEST_USER)


# ── (a) VOID termin dengan DP terkait sudah RESOLVED -> HTTP 409, nol mutasi ──

def test_a_void_termin_blocked_when_dp_resolved_409():
    # DP Rp 20 jt (non-PPN / non-PKP dpp=total agar bisa diuji sederhana; PKP DP ber-PPN juga sama)
    dp_kode = _create_and_post_dp("2026-06-01", Decimal("22200000"), dpp_rp=Decimal("20000000"))

    # Termin 1 amortisasi Rp 10 jt dari DP 22.2 jt (DP tetap OPEN karena masih ada sisa)
    post_res = _create_and_post_termin(
        tanggal="2026-06-10",
        progres_persen=50.0,
        dp_deduction_mode="FIXED_AMOUNT",
        dp_deduction_sen=1_000_000_000,
        retention_enabled=False,
        ppn_enabled=True,
    )
    kwt_kode = post_res["kode"]
    jnl_kode = post_res["journal_kode"]

    # Transisikan DP ke NEEDS_RESOLUTION lalu resolve (REFUND) -> anchor_2 menjadi 'RESOLVED'
    with db() as c:
        c.execute("UPDATE payment_in_header SET anchor_2 = 'NEEDS_RESOLUTION' WHERE kode = ?", (dp_kode,))

    resolve_down_payment(
        dp_kode,
        ResolveDPBody(
            dp_kode=dp_kode,
            action="REFUND",
            keterangan="Pengembalian sisa DP",
            bank_account_kode="BNK-01",
            metode_pembayaran="TRANSFER",
            tanggal="2026-06-15",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )

    with pytest.raises(HTTPException) as exc:
        void_contractor_billing(
            kwt_kode,
            VoidContractorBillingBody(alasan="Coba void saat DP resolved", tanggal_void="2026-06-20"),
            user=TEST_USER,
        )
    assert exc.value.status_code == 409
    assert dp_kode in str(exc.value.detail)

    with db() as c:
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        assert jh["is_void"] == 0
        rev = c.execute("SELECT COUNT(*) AS cnt FROM journal_header WHERE kode LIKE 'REV-%' AND reversal_of_kode = ?", (jnl_kode,)).fetchone()
        assert rev["cnt"] == 0
        kw = c.execute("SELECT status FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        assert kw["status"] == "POSTED"
        dp = c.execute("SELECT anchor_2 FROM payment_in_header WHERE kode = ?", (dp_kode,)).fetchone()
        assert dp["anchor_2"] == "RESOLVED"


# ── (b) VOID termin dengan DP terkait berstatus VOID -> HTTP 409, nol mutasi ──

def test_b_void_termin_blocked_when_dp_void_409():
    dp_kode = _create_and_post_dp("2026-06-01", Decimal("11100000"), dpp_rp=Decimal("10000000"))

    post_res = _create_and_post_termin(
        tanggal="2026-06-10",
        progres_persen=40.0,
        dp_deduction_mode="FIXED_AMOUNT",
        dp_deduction_sen=500_000_000,
        retention_enabled=False,
        ppn_enabled=True,
    )
    kwt_kode = post_res["kode"]
    jnl_kode = post_res["journal_kode"]

    # Simulasikan header DP terkait sudah berstatus VOID
    with db() as c:
        c.execute("UPDATE payment_in_header SET status = 'VOID' WHERE kode = ?", (dp_kode,))

    with pytest.raises(HTTPException) as exc:
        void_contractor_billing(
            kwt_kode,
            VoidContractorBillingBody(alasan="Coba void saat DP void", tanggal_void="2026-06-20"),
            user=TEST_USER,
        )
    assert exc.value.status_code == 409
    assert dp_kode in str(exc.value.detail)

    with db() as c:
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        assert jh["is_void"] == 0
        rev = c.execute("SELECT COUNT(*) AS cnt FROM journal_header WHERE kode LIKE 'REV-%' AND reversal_of_kode = ?", (jnl_kode,)).fetchone()
        assert rev["cnt"] == 0
        kw = c.execute("SELECT status FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        assert kw["status"] == "POSTED"


# ── (c) VOID termin & VOID retensi dalam tahun sama -> full void_journal + tax summary 0 ──

def test_c_void_retention_and_termin_same_year_atomic_and_zero_tax_summary():
    dp_kode = _create_and_post_dp("2026-06-01", Decimal("10000000"), dpp_rp=Decimal("10000000"))  # tanpa PPN agar PPN summary murni dari kwitansi & retensi
    # Agar DP non-PPN bisa diamortisasi dengan kwitansi ber-PPN: DP total 10 jt (dpp=None -> dp_vat_share=0)
    post_res = _create_and_post_termin(
        tanggal="2026-06-10",
        progres_persen=50.0,  # Bruto 50 jt
        dp_deduction_mode="FIXED_AMOUNT",
        dp_deduction_sen=1_000_000_000,  # DP 10 jt -> menghabiskan seluruh DP -> anchor_2='APPLIED'
        retention_enabled=True,
        retention_persen=5.0,  # Retensi 2.5 jt
        ppn_enabled=True,
    )
    kwt_kode = post_res["kode"]
    kwt_jnl = post_res["journal_kode"]

    with db() as c:
        dp_after_post = c.execute("SELECT anchor_2 FROM payment_in_header WHERE kode = ?", (dp_kode,)).fetchone()
        assert dp_after_post["anchor_2"] == "APPLIED"

    # Klaim retensi penuh (2.5 jt) ber-PPN
    ret_res = post_retention_claim(
        kwt_kode,
        RetentionClaimBody(
            tanggal="2026-06-15",
            sumber_invoice_kode=kwt_kode,
            nominal_retensi_sen=250_000_000,
            ppn_enabled=True,
            keterangan="Cair retensi 5%",
        ),
        user=TEST_USER,
    )
    ret_kode = ret_res["retention_kode"]
    ret_jnl = ret_res["journal_kode"]

    # 1. Void klaim retensi di tahun yang sama
    void_ret = void_contractor_billing(
        ret_kode,
        VoidContractorBillingBody(alasan="Revisi berita acara retensi", tanggal_void="2026-06-18"),
        user=TEST_USER,
    )
    assert void_ret["status_billing"] == "VOID"
    assert void_ret["reversal_journal_kode"] == f"REV-{ret_jnl}"

    with db() as c:
        jh_ret = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (ret_jnl,)).fetchone()
        assert jh_ret["is_void"] == 1
        rev_hdr_ret = c.execute(
            "SELECT kode, reversal_of_kode, tanggal FROM journal_header WHERE kode = ?",
            (f"REV-{ret_jnl}",),
        ).fetchone()
        assert rev_hdr_ret is not None
        assert rev_hdr_ret["reversal_of_kode"] == ret_jnl
        assert rev_hdr_ret["tanggal"] == "2026-06-18"

        sums_ret = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode = ?",
            (f"REV-{ret_jnl}",),
        ).fetchone()
        assert sums_ret["dr"] == sums_ret["cr"] and sums_ret["dr"] > 0

        rev_tle_ret = c.execute(
            "SELECT no_dokumen, modul_sumber, link_01, tax_nominal_sen "
            "FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing_retention_void'",
            (f"REV-{ret_kode}",),
        ).fetchone()
        assert rev_tle_ret is not None
        assert rev_tle_ret["link_01"] == f"REV-{ret_jnl}"
        assert rev_tle_ret["tax_nominal_sen"] < 0

        src_kw = c.execute("SELECT is_retensi_claimed FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        assert src_kw["is_retensi_claimed"] == 0

    # 2. Void kwitansi termin di tahun yang sama
    void_term = void_contractor_billing(
        kwt_kode,
        VoidContractorBillingBody(alasan="Pembatalan termin uji", tanggal_void="2026-06-20"),
        user=TEST_USER,
    )
    assert void_term["status_billing"] == "VOID"
    assert void_term["reversal_journal_kode"] == f"REV-{kwt_jnl}"

    with db() as c:
        jh_term = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (kwt_jnl,)).fetchone()
        assert jh_term["is_void"] == 1
        rev_hdr_term = c.execute(
            "SELECT kode, reversal_of_kode, tanggal FROM journal_header WHERE kode = ?",
            (f"REV-{kwt_jnl}",),
        ).fetchone()
        assert rev_hdr_term is not None
        assert rev_hdr_term["reversal_of_kode"] == kwt_jnl
        assert rev_hdr_term["tanggal"] == "2026-06-20"

        sums_term = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode = ?",
            (f"REV-{kwt_jnl}",),
        ).fetchone()
        assert sums_term["dr"] == sums_term["cr"] and sums_term["dr"] > 0

        # Subledger DP pulih ke OPEN
        dp_after_void = c.execute("SELECT anchor_2 FROM payment_in_header WHERE kode = ?", (dp_kode,)).fetchone()
        assert dp_after_void["anchor_2"] == "OPEN"

        # Tax ledger non-destructive reversal
        rev_tle_term = c.execute(
            "SELECT no_dokumen, modul_sumber, link_01, tax_nominal_sen "
            "FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing_void'",
            (f"REV-{kwt_kode}",),
        ).fetchone()
        assert rev_tle_term is not None
        assert rev_tle_term["link_01"] == f"REV-{kwt_jnl}"
        assert rev_tle_term["tax_nominal_sen"] < 0

        # commercial_tax_summary -> PPN bersih == 0 & rekonsiliasi GL == 0
        summary = commercial_tax_summary(c, "2026-06-01", "2026-06-30", branch_id=10001)
        assert summary["is_reconciled"] is True
        assert sum(int(item["total_pajak_sen"]) for item in summary["summary"]) == 0
        assert sum(int(r["commercial_tax_sen"]) for r in summary["reconciliation"]) == 0
        assert sum(int(r["gl_net_sen"]) for r in summary["reconciliation"]) == 0


# ── (d) VOID termin lintas tahun fiskal -> HTTP 403 PSAK 25, nol mutasi ───────

def test_d_void_termin_cross_fiscal_year_rejected_403():
    post_res = _create_and_post_termin(tanggal="2025-12-20", progres_persen=20.0, ppn_enabled=True)
    kwt_kode = post_res["kode"]
    jnl_kode = post_res["journal_kode"]

    with pytest.raises(HTTPException) as exc:
        void_contractor_billing(
            kwt_kode,
            VoidContractorBillingBody(alasan="Void beda tahun", tanggal_void="2026-01-05"),
            user=TEST_USER,
        )
    assert exc.value.status_code == 403
    assert "PSAK 25" in str(exc.value.detail)

    with db() as c:
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        assert jh["is_void"] == 0
        rev = c.execute("SELECT COUNT(*) AS cnt FROM journal_header WHERE reversal_of_kode = ?", (jnl_kode,)).fetchone()
        assert rev["cnt"] == 0
        kw = c.execute("SELECT status FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        assert kw["status"] == "POSTED"


# ── (e) VOID termin dengan tanggal_void < tanggal dokumen -> HTTP 400, nol mutasi ──

def test_e_void_termin_before_doc_date_rejected_400():
    post_res = _create_and_post_termin(tanggal="2026-06-15", progres_persen=20.0, ppn_enabled=True)
    kwt_kode = post_res["kode"]
    jnl_kode = post_res["journal_kode"]

    with pytest.raises(HTTPException) as exc:
        void_contractor_billing(
            kwt_kode,
            VoidContractorBillingBody(alasan="Tanggal void mundur", tanggal_void="2026-06-10"),
            user=TEST_USER,
        )
    assert exc.value.status_code == 400

    with db() as c:
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        assert jh["is_void"] == 0
        rev = c.execute("SELECT COUNT(*) AS cnt FROM journal_header WHERE reversal_of_kode = ?", (jnl_kode,)).fetchone()
        assert rev["cnt"] == 0
        kw = c.execute("SELECT status FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        assert kw["status"] == "POSTED"


# ── (f) VOID termin saat ada RETENSI aktif walau is_retensi_claimed=0 -> HTTP 400 ──

def test_f_void_termin_blocked_when_active_retention_exists_despite_zero_flag():
    post_res = _create_and_post_termin(
        tanggal="2026-06-10",
        progres_persen=40.0,
        retention_enabled=True,
        retention_persen=5.0,
        ppn_enabled=True,
    )
    kwt_kode = post_res["kode"]
    jnl_kode = post_res["journal_kode"]

    ret_res = post_retention_claim(
        kwt_kode,
        RetentionClaimBody(
            tanggal="2026-06-15",
            sumber_invoice_kode=kwt_kode,
            nominal_retensi_sen=200_000_000,
            ppn_enabled=True,
        ),
        user=TEST_USER,
    )
    ret_kode = ret_res["retention_kode"]

    # Simulasikan flag is_retensi_claimed = 0 (inkonsisten) pada kwitansi induk
    with db() as c:
        c.execute("UPDATE kwitansi SET is_retensi_claimed = 0 WHERE kode = ?", (kwt_kode,))

    with pytest.raises(HTTPException) as exc:
        void_contractor_billing(
            kwt_kode,
            VoidContractorBillingBody(alasan="Void induk saat flag 0", tanggal_void="2026-06-20"),
            user=TEST_USER,
        )
    assert exc.value.status_code == 400
    assert ret_kode in str(exc.value.detail)

    with db() as c:
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode = ?", (jnl_kode,)).fetchone()
        assert jh["is_void"] == 0
        kw = c.execute("SELECT status FROM kwitansi WHERE kode = ?", (kwt_kode,)).fetchone()
        assert kw["status"] == "POSTED"


# ── (g) post_retention_claim ber-PPN -> tax_ledger_entries.link_01 == jnl_kode ──

def test_g_retention_claim_tax_ledger_links_journal_kode_for_settlement():
    post_res = _create_and_post_termin(
        tanggal="2026-07-05",
        progres_persen=30.0,
        retention_enabled=True,
        retention_persen=5.0,
        ppn_enabled=True,
    )
    kwt_kode = post_res["kode"]

    ret_res = post_retention_claim(
        kwt_kode,
        RetentionClaimBody(
            tanggal="2026-07-12",
            sumber_invoice_kode=kwt_kode,
            nominal_retensi_sen=150_000_000,
            ppn_enabled=True,
            keterangan="Klaim retensi ber-PPN",
        ),
        user=TEST_USER,
    )
    ret_kode = ret_res["retention_kode"]
    ret_jnl = ret_res["journal_kode"]

    with db() as c:
        tle = c.execute(
            "SELECT link_01, created_by FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing_retention'",
            (ret_kode,),
        ).fetchone()
        assert tle is not None
        assert tle["link_01"] == ret_jnl
        assert tle["created_by"] == TEST_USER["username"]

        preview = get_commercial_settlement_preview(c, "2026-07", "PPN", branch_id=10001)
        ret_lines = [l for l in preview["lines"] if l["source_kode"] == ret_kode]
        assert len(ret_lines) == 1
        assert ret_lines[0]["journal_kode_sumber"] == ret_jnl


# ── (h) Kepatuhan NPWP saat PPN Off ───────────────────────────────────────────

def test_h_npwp_compliance_enforced_when_ppn_off_and_setting_required():
    # 1) npwp_customer_required = '1', ppn_enabled = False, customer tanpa NPWP -> seluruh titik ditolak HTTP 400
    with db() as c:
        c.execute("UPDATE settings SET value = '1' WHERE key = 'npwp_customer_required'")

    # POST draft ditolak
    with pytest.raises(HTTPException) as exc_create:
        create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-08-05",
                project_kode="CC-W1-NONPWP",
                customer_kode="CST-NONPWP",
                progres_persen=20.0,
                dp_deduction_mode="NONE",
                retention_enabled=True,
                retention_persen=5.0,
                ppn_enabled=False,
            ),
            user=TEST_USER,
        )
    assert exc_create.value.status_code == 400

    # Buat draft & termin saat npwp_customer_required = '0' dulu untuk menguji PUT, POST sahkan GL, & POST retensi saat setting='1'
    with db() as c:
        c.execute("UPDATE settings SET value = '0' WHERE key = 'npwp_customer_required'")

    draft_res = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-08-05",
            project_kode="CC-W1-NONPWP",
            customer_kode="CST-NONPWP",
            progres_persen=20.0,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_persen=5.0,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    draft_kode = draft_res["kode"]

    # Aktifkan kembali npwp_customer_required = '1' -> PUT draft ditolak
    with db() as c:
        c.execute("UPDATE settings SET value = '1' WHERE key = 'npwp_customer_required'")

    with pytest.raises(HTTPException) as exc_put:
        update_contractor_billing_draft(
            draft_kode,
            ContractorBillingCreate(
                tanggal="2026-08-05",
                project_kode="CC-W1-NONPWP",
                customer_kode="CST-NONPWP",
                progres_persen=25.0,
                dp_deduction_mode="NONE",
                retention_enabled=True,
                retention_persen=5.0,
                ppn_enabled=False,
            ),
            user=TEST_USER,
        )
    assert exc_put.value.status_code == 400

    # POST sahkan GL ditolak
    with pytest.raises(HTTPException) as exc_post:
        post_contractor_billing(draft_kode, user=TEST_USER)
    assert exc_post.value.status_code == 400

    # Sahkan saat setting='0', lalu uji POST klaim retensi (ppn_enabled=False) saat setting='1'
    with db() as c:
        c.execute("UPDATE settings SET value = '0' WHERE key = 'npwp_customer_required'")
    posted = post_contractor_billing(draft_kode, user=TEST_USER)
    posted_kode = posted["kode"]

    with db() as c:
        c.execute("UPDATE settings SET value = '1' WHERE key = 'npwp_customer_required'")

    with pytest.raises(HTTPException) as exc_ret:
        post_retention_claim(
            posted_kode,
            RetentionClaimBody(
                tanggal="2026-08-10",
                sumber_invoice_kode=posted_kode,
                nominal_retensi_sen=100_000_000,
                ppn_enabled=False,
            ),
            user=TEST_USER,
        )
    assert exc_ret.value.status_code == 400

    # 2) npwp_customer_required = '0', ppn_enabled = False, customer tanpa NPWP -> seluruh titik lolos
    with db() as c:
        c.execute("UPDATE settings SET value = '0' WHERE key = 'npwp_customer_required'")

    draft2 = create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-08-12",
            project_kode="CC-W1-NONPWP",
            customer_kode="CST-NONPWP",
            progres_persen=15.0,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_persen=5.0,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    upd2 = update_contractor_billing_draft(
        draft2["kode"],
        ContractorBillingCreate(
            tanggal="2026-08-12",
            project_kode="CC-W1-NONPWP",
            customer_kode="CST-NONPWP",
            progres_persen=18.0,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_persen=5.0,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    assert upd2["billing_status"] == "DRAFT"

    post2 = post_contractor_billing(draft2["kode"], user=TEST_USER)
    assert post2["billing_status"] == "POSTED"

    ret2 = post_retention_claim(
        post2["kode"],
        RetentionClaimBody(
            tanggal="2026-08-15",
            sumber_invoice_kode=post2["kode"],
            nominal_retensi_sen=90_000_000,
            ppn_enabled=False,
        ),
        user=TEST_USER,
    )
    assert ret2["ppn_sen"] == 0
    assert ret2["total_tagihan_sen"] == 90_000_000
