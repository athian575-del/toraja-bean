import shutil
import sqlite3
from datetime import date
from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.database as core_database
import routes.misc_api as misc_api
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.reconciliation_service import (
    execute_manual_match,
    execute_unmatch,
    finalize_bank_reconciliation,
)
from migrations.runner import _create_database, _seed_data
from payroll.routes.payroll_api_router import KasbonBody
from payroll.services.kasbon_service import KasbonService
from routes.petty_cash_api import (
    PettyCashBody,
    PettyCashDisburseBody,
    PettyCashGlobalRefundBody,
    cascade_void_petty_cash,
    create_petty_cash,
    del_petty_cash,
    disburse_petty_cash,
    refund_global,
    update_petty_cash,
)
from routes.purchase_api import (
    InstantCashBody,
    InvoiceBody as PurchaseInvoiceBody,
    InvoiceLineBody as PurchaseInvoiceLineBody,
    PaymentAllocation,
    PaymentOutBody,
    create_instant_cash,
    create_invoice as create_purchase_invoice,
    create_payment_out,
    void_payment_out,
)

TEST_USER = {"id": 1, "username": "akuntan_w2a", "role": "owner"}
TODAY = date.today().isoformat()
PERIODE = TODAY[:7]
TAHUN = TODAY[:4]


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10001, 'PSTW2A', 'Kantor Pusat Wave2A', 1)"
    )
    adapter.execute("UPDATE users SET branch_id = 10001 WHERE id = 1")
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'W2A' WHERE is_active = 1")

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

    coas = [
        ("1101", "Kas Utama", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("1105", "Kas Kecil", cat_ids["AST"], "ROLE_PETTY_CASH"),
        ("1110", "Bank Operasional", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("1130", "Kasbon Karyawan", cat_ids["AST"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1131", "Kasbon Pekerja", cat_ids["AST"], "ROLE_ADVANCE_EMPLOYEE"),
        ("2101", "Hutang Usaha", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("4101", "Pendapatan Penjualan", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("6101", "Beban Operasional", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
    ]
    for kode, nama, cid, anc1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cid, anc1),
        )

    settings_kv = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("inv_enabled", "0"),
        ("status_pkp", "0"),
        ("is_pkp", "0"),
        ("npwp_vendor_required", "0"),
        ("akun_kas", "1101"),
        ("akun_kas_kecil", "1105"),
        ("akun_kasbon_employee", "1130"),
        ("akun_kasbon_tk", "1131"),
        ("akun_hutang", "2101"),
    ]
    for sk, sv in settings_kv:
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (sk, sv))

    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-W2A-01', 'Bank Uji W2A', '1234567890', 'PT Wave2A', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, status, is_active, branch_id) "
        "VALUES ('EMP-W2A', 'Budi Karyawan', 'Staf', 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, is_pkp, is_active, branch_id) "
        "VALUES ('VND-W2A', 'Vendor Wave2A', 0, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods(kode, label, akun_debet_default, akun_kredit_default, is_non_cash, is_active) "
        "VALUES ('TRANSFER', 'Transfer Bank', '1110', '1110', 0, 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods(kode, label, akun_debet_default, akun_kredit_default, is_non_cash, is_active) "
        "VALUES ('TUNAI', 'Tunai', '1101', '1101', 0, 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-JASA', 'Layanan Jasa', NULL, '6101', '4101', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-JASA', 'Jasa Operasional', 'JASA', 'CAT-JASA', 'PKT', 0, 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("wave2a_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_wave2a.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _insert_bank_stmt(
    index_id: str,
    nominal_sen: int,
    arah: str = "DB",
    saldo_setelah_sen: int = 50_000_000,
    tanggal: str = TODAY,
) -> None:
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES (?, 1, ?, ?, ?, ?, ?, 'STAGING', ?, 10001)",
            (index_id, tanggal, f"Mutasi {index_id}", nominal_sen, arah, saldo_setelah_sen, tanggal[:7]),
        )


def _get_bank_line_id(journal_kode: str, coa_kode: str = "1110") -> int:
    with db() as c:
        r = c.execute(
            "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=?",
            (journal_kode, coa_kode),
        ).fetchone()
        assert r is not None, f"Baris jurnal {journal_kode} untuk COA {coa_kode} tidak ditemukan"
        return int(r["id"])


def _assert_reversal_balanced(journal_kode: str) -> None:
    with db() as c:
        orig = c.execute(
            "SELECT kode, is_void FROM journal_header WHERE kode=?", (journal_kode,)
        ).fetchone()
        assert orig is not None and int(orig["is_void"]) == 1
        rev = c.execute(
            "SELECT kode, is_void, reversal_of_kode FROM journal_header WHERE reversal_of_kode=?",
            (journal_kode,),
        ).fetchone()
        assert rev is not None and int(rev["is_void"]) == 0
        sums = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS td, COALESCE(SUM(kredit), 0) AS tk "
            "FROM journal_lines WHERE header_kode=?",
            (rev["kode"],),
        ).fetchone()
        assert int(sums["td"]) > 0
        assert int(sums["td"]) == int(sums["tk"])


def _assert_bank_staging_clean(index_id: str) -> None:
    with db() as c:
        bs = c.execute(
            "SELECT status, ref_module, ref_kode, link_02 FROM bank_statements WHERE index_id=?",
            (index_id,),
        ).fetchone()
        assert bs is not None
        assert bs["status"] == "STAGING"
        assert (bs["ref_module"] or "") == ""
        assert (bs["ref_kode"] or "") == ""
        assert bs["link_02"] is None


# ── (a) Kasbon tanpa ref_bank_index -> match via Rekonsiliasi -> void KasbonService ──


def test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided():
    nominal_rp = Decimal("500000")
    nominal_sen = 50_000_000
    _insert_bank_stmt("BS-KSB-M1", nominal_sen, arah="DB")

    with db() as c:
        res = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=nominal_rp,
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kasbon tanpa ref_bank_index",
            ),
            actor="akuntan_w2a",
        )
    ksb_kode = res["kode"]
    jl_id = _get_bank_line_id(ksb_kode)

    assert execute_manual_match("BS-KSB-M1", ksb_kode, jl_id) is True

    with db() as c:
        bs = c.execute("SELECT ref_module, ref_kode, status FROM bank_statements WHERE index_id='BS-KSB-M1'").fetchone()
        assert bs["ref_module"] == "journal" and bs["ref_kode"] == ksb_kode and bs["status"] == "POSTED"

    with db() as c:
        void_res = KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")
    assert void_res["ok"] is True

    with db() as c:
        kb = c.execute("SELECT status, is_active FROM kasbon WHERE kode=?", (ksb_kode,)).fetchone()
        assert kb["status"] == "VOID" and int(kb["is_active"]) == 0
    _assert_reversal_balanced(ksb_kode)
    _assert_bank_staging_clean("BS-KSB-M1")


# ── (b) Kas Kecil (petty_cash KELUAR) tanpa ref_bank_index -> match -> void & update ──


def test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided():
    nominal_rp = Decimal("300000")
    nominal_sen = 30_000_000
    _insert_bank_stmt("BS-KKC-M1", nominal_sen, arah="DB")

    # Jalur 2-langkah: PENDING -> disburse_petty_cash (journal_kode != index_id)
    draft = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=nominal_rp,
            bank_account_kode="BNK-W2A-01",
            is_direct_disburse=False,
            keterangan="Kas kecil tanpa ref_bank_index",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = draft["index_id"]
    disb = disburse_petty_cash(
        pc_id,
        PettyCashDisburseBody(bank_account_kode="BNK-W2A-01"),
        idempotency_key=None,
        user=TEST_USER,
    )
    jnl_kode = disb["journal_kode"]
    jl_id = _get_bank_line_id(jnl_kode)

    assert execute_manual_match("BS-KKC-M1", jnl_kode, jl_id) is True

    # Uji del_petty_cash -> cascade_void_petty_cash
    del_res = del_petty_cash(pc_id, user=TEST_USER)
    assert del_res["ok"] is True

    with db() as c:
        pc = c.execute("SELECT status, is_void FROM petty_cash WHERE index_id=?", (pc_id,)).fetchone()
        assert pc["status"] == "VOID" and int(pc["is_void"]) == 1
    _assert_reversal_balanced(jnl_kode)
    _assert_bank_staging_clean("BS-KKC-M1")


def test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation():
    nominal_rp = Decimal("400000")
    nominal_sen = 40_000_000
    _insert_bank_stmt("BS-KKC-M2", nominal_sen, arah="DB")

    pc_dir = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=nominal_rp,
            bank_account_kode="BNK-W2A-01",
            is_direct_disburse=True,
            keterangan="Kas kecil direct untuk cascade void",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = pc_dir["index_id"]
    jl_id = _get_bank_line_id(pc_id)
    assert execute_manual_match("BS-KKC-M2", pc_id, jl_id) is True

    # Uji cascade_void_petty_cash saat refund_global juga dicocokkan via Rekonsiliasi Bank (ref_module='journal')
    _insert_bank_stmt("BS-KKC-REF", 10_000_000, arah="CR")
    refund_global(
        PettyCashGlobalRefundBody(
            pemegang_employee_kode="EMP-W2A",
            akun_tujuan_kode="1110",
            nominal=Decimal("100000"),
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    with db() as c:
        ref_line = c.execute(
            "SELECT no_nota FROM petty_cash_lines WHERE petty_cash_index_id=? AND link_02='REFUND'",
            (pc_id,),
        ).fetchone()
        assert ref_line is not None
        refund_jnl = ref_line["no_nota"]
    ref_jl_id = _get_bank_line_id(refund_jnl)
    assert execute_manual_match("BS-KKC-REF", refund_jnl, ref_jl_id) is True

    with db() as c:
        c.begin_write()
        casc = cascade_void_petty_cash(c, pc_id, 10001, "akuntan_w2a", reason="Void kaskade uji")
        assert casc["ok"] is True

    _assert_reversal_balanced(pc_id)
    _assert_reversal_balanced(refund_jnl)
    _assert_bank_staging_clean("BS-KKC-M2")
    _assert_bank_staging_clean("BS-KKC-REF")


def test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source():
    # Verifikasi kontrak resmi SOP-3F3-01 (Append-Only):
    # PUT /api/petty-cash/{index_id} atas dokumen OUTSTANDING wajib ditolak HTTP 400
    # dengan pesan panduan Void + buat dokumen baru, bank_statements tetap utuh
    # (tidak ter-unclaim), dan journal_header tidak ter-void.
    nominal_rp = Decimal("400000")
    nominal_sen = 40_000_000
    _insert_bank_stmt("BS-KKC-UPD", nominal_sen, arah="DB")

    pc_dir = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=nominal_rp,
            bank_account_kode="BNK-W2A-01",
            is_direct_disburse=True,
            keterangan="Kas kecil direct untuk uji edit",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = pc_dir["index_id"]
    jl_id = _get_bank_line_id(pc_id)
    assert execute_manual_match("BS-KKC-UPD", pc_id, jl_id) is True

    with pytest.raises(HTTPException) as exc_upd:
        update_petty_cash(
            pc_id,
            PettyCashBody(
                tanggal=TODAY,
                tipe="KELUAR",
                pemegang_employee_kode="EMP-W2A",
                nominal=Decimal("450000"),
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kas kecil diedit setelah match",
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
    assert exc_upd.value.status_code == 400
    detail_lower = str(exc_upd.value.detail).lower()
    assert "outstanding" in detail_lower
    assert "void" in detail_lower
    assert "baru" in detail_lower

    with db() as c:
        bs_row = c.execute(
            "SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-KKC-UPD'"
        ).fetchone()
        assert bs_row["status"] == "POSTED"
        assert bs_row["ref_module"] == "journal"
        assert bs_row["ref_kode"] == pc_id

        jh_row = c.execute(
            "SELECT is_void FROM journal_header WHERE kode=?",
            (pc_id,),
        ).fetchone()
        assert int(jh_row["is_void"]) == 0

        pc_row = c.execute(
            "SELECT status, nominal, keterangan FROM petty_cash WHERE index_id=?",
            (pc_id,),
        ).fetchone()
        assert pc_row["status"] == "OUTSTANDING"
        assert int(pc_row["nominal"]) == nominal_sen
        assert pc_row["keterangan"] == "Kas kecil direct untuk uji edit"


# ── (c) Pembayaran AP (payment_out_header TRANSFER) tanpa ref_bank_index -> match -> void ──


def test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided():
    nominal_rp = Decimal("400000")
    nominal_sen = 40_000_000
    _insert_bank_stmt("BS-PAY-M1", nominal_sen, arah="DB")

    inv = create_purchase_invoice(
        PurchaseInvoiceBody(
            no_invoice="PINV-W2A-01",
            tanggal=TODAY,
            vendor_kode="VND-W2A",
            default_coa_kode="6101",
            keterangan="Pembelian kredit uji W2A",
            lines=[
                PurchaseInvoiceLineBody(
                    inv_item_kode="ITM-JASA",
                    coa_kode="6101",
                    nominal=nominal_rp,
                    keterangan="Material uji",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    inv_kode = inv["kode"]

    pay = create_payment_out(
        PaymentOutBody(
            tanggal=TODAY,
            vendor_kode="VND-W2A",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-W2A-01",
            nominal_total=nominal_rp,
            keterangan="Bayar AP tanpa ref_bank_index",
            lines=[PaymentAllocation(invoice_kode=inv_kode, nominal_alokasi=nominal_rp)],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = pay["kode"]
    pay_jnl = pay["journal_kode"]
    jl_id = _get_bank_line_id(pay_jnl)

    assert execute_manual_match("BS-PAY-M1", pay_jnl, jl_id) is True

    void_res = void_payment_out(pay_kode, user=TEST_USER)
    assert void_res["ok"] is True

    with db() as c:
        ph = c.execute("SELECT status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()
        assert ph["status"] == "VOID"
    _assert_reversal_balanced(pay_jnl)
    _assert_bank_staging_clean("BS-PAY-M1")


# ── (d) Jalur klaim langsung tetap lepas saat void & periode finalisasi menolak fail-closed ──


def test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules():
    # 1. Kasbon direct ref_bank_index
    _insert_bank_stmt("BS-DIR-KSB", 20_000_000, arah="DB")
    with db() as c:
        kb_res = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("200000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                ref_bank_index="BS-DIR-KSB",
                is_direct_disburse=True,
                keterangan="Kasbon direct bank",
            ),
            actor="akuntan_w2a",
        )
    with db() as c:
        assert c.execute("SELECT ref_module FROM bank_statements WHERE index_id='BS-DIR-KSB'").fetchone()["ref_module"] == "kasbon"
        KasbonService.del_kasbon(c, kb_res["kode"], actor="akuntan_w2a")
    _assert_reversal_balanced(kb_res["kode"])
    _assert_bank_staging_clean("BS-DIR-KSB")

    # 2. Petty cash direct ref_bank_index
    _insert_bank_stmt("BS-DIR-KKC", 15_000_000, arah="DB")
    pc_res = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=Decimal("150000"),
            ref_bank_index="BS-DIR-KKC",
            is_direct_disburse=True,
            keterangan="Kas kecil direct bank",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    with db() as c:
        assert c.execute("SELECT ref_module FROM bank_statements WHERE index_id='BS-DIR-KKC'").fetchone()["ref_module"] == "petty_cash"
    del_petty_cash(pc_res["index_id"], user=TEST_USER)
    _assert_reversal_balanced(pc_res["index_id"])
    _assert_bank_staging_clean("BS-DIR-KKC")

    # 3. Payment Out (Instant Cash Purchase) direct ref_bank_index
    _insert_bank_stmt("BS-DIR-PAY", 25_000_000, arah="DB")
    ic_res = create_instant_cash(
        InstantCashBody(
            no_invoice="PINV-W2A-IC-01",
            tanggal=TODAY,
            tanggal_bayar=TODAY,
            vendor_kode="VND-W2A",
            default_coa_kode="6101",
            payment_method_kode="TRANSFER",
            ref_bank_index="BS-DIR-PAY",
            keterangan="Beli tunai direct bank",
            lines=[PurchaseInvoiceLineBody(inv_item_kode="ITM-JASA", coa_kode="6101", nominal=Decimal("250000"), keterangan="Beban langsung")],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = ic_res["pay_kode"]
    with db() as c:
        ph = c.execute("SELECT journal_kode FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()
        assert c.execute("SELECT ref_module FROM bank_statements WHERE index_id='BS-DIR-PAY'").fetchone()["ref_module"] == "payment_out_header"
    void_payment_out(pay_kode, user=TEST_USER)
    _assert_reversal_balanced(ph["journal_kode"])
    _assert_bank_staging_clean("BS-DIR-PAY")


def test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed():
    # Setup: saldo awal bank 100.000.000 sen, 3 mutasi DB (30jt kasbon + 20jt petty cash + 10jt payment_out) -> saldo akhir 40jt
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (10001, '1110', ?, 100000000, 0)",
            (TAHUN,),
        )
    _insert_bank_stmt("BS-FIN-01", 30_000_000, arah="DB", saldo_setelah_sen=70_000_000)
    _insert_bank_stmt("BS-FIN-02", 20_000_000, arah="DB", saldo_setelah_sen=50_000_000)
    _insert_bank_stmt("BS-FIN-03", 10_000_000, arah="DB", saldo_setelah_sen=40_000_000)

    with db() as c:
        kb = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("300000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kasbon untuk finalisasi bank",
            ),
            actor="akuntan_w2a",
        )
    ksb_kode = kb["kode"]
    assert execute_manual_match("BS-FIN-01", ksb_kode, _get_bank_line_id(ksb_kode)) is True

    pc_res = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=Decimal("200000"),
            ref_bank_index="BS-FIN-02",
            is_direct_disburse=True,
            keterangan="Kas kecil finalisasi bank",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = pc_res["index_id"]

    ic_res = create_instant_cash(
        InstantCashBody(
            no_invoice="PINV-FIN-03",
            tanggal=TODAY,
            tanggal_bayar=TODAY,
            vendor_kode="VND-W2A",
            default_coa_kode="6101",
            payment_method_kode="TRANSFER",
            ref_bank_index="BS-FIN-03",
            keterangan="Payment out finalisasi bank",
            lines=[PurchaseInvoiceLineBody(inv_item_kode="ITM-JASA", coa_kode="6101", nominal=Decimal("100000"), keterangan="Jasa")],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = ic_res["pay_kode"]

    fin = finalize_bank_reconciliation(
        account_id=1,
        periode=PERIODE,
        prepared_by="akuntan_w2a",
        approved_by="auditor_w2a",
        notes="Finalisasi W2A",
    )
    assert fin["difference"] == 0

    # execute_unmatch WAJIB ditolak
    with pytest.raises(ValueError, match="difinalisasi"):
        execute_unmatch("BS-FIN-01", void_by="akuntan_w2a")

    # Ketiga jalur void modul asal WAJIB menolak fail-closed
    with pytest.raises(HTTPException) as exc_kb:
        with db() as c:
            KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")
    assert exc_kb.value.status_code in (400, 409)

    with pytest.raises(HTTPException) as exc_pc:
        del_petty_cash(pc_id, user=TEST_USER)
    assert exc_pc.value.status_code in (400, 409)

    with pytest.raises(HTTPException) as exc_po:
        void_payment_out(pay_kode, user=TEST_USER)
    assert exc_po.value.status_code in (400, 409)

    with db() as c:
        for idx in ("BS-FIN-01", "BS-FIN-02", "BS-FIN-03"):
            bs = c.execute("SELECT status FROM bank_statements WHERE index_id=?", (idx,)).fetchone()
            assert bs["status"] == "POSTED"


# ── (e) Pengujian execute_unmatch pada skenario manual match vs klaim modul asal ──


def test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard():
    # 1. Manual match atas jurnal Kasbon (ref_module='journal') -> bisa di-unmatch via execute_unmatch,
    #    jurnal Kasbon TIDAK ikut di-void (karena bukan Quick Adjustment), lalu Kasbon bisa di-void normal.
    _insert_bank_stmt("BS-UNM-01", 20_000_000, arah="DB")
    with db() as c:
        kb = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("200000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kasbon uji unmatch",
            ),
            actor="akuntan_w2a",
        )
    ksb_kode = kb["kode"]
    jl_id = _get_bank_line_id(ksb_kode)
    assert execute_manual_match("BS-UNM-01", ksb_kode, jl_id) is True

    assert execute_unmatch("BS-UNM-01", void_by="akuntan_w2a") is True
    _assert_bank_staging_clean("BS-UNM-01")
    with db() as c:
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode=?", (ksb_kode,)).fetchone()
        assert int(jh["is_void"]) == 0

    # 2. Klaim langsung modul asal (ref_module='kasbon') -> execute_unmatch WAJIB menolak agar integritas modul asal terjaga
    _insert_bank_stmt("BS-UNM-02", 15_000_000, arah="DB")
    with db() as c:
        kb_dir = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("150000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                ref_bank_index="BS-UNM-02",
                is_direct_disburse=True,
                keterangan="Kasbon direct guard unmatch",
            ),
            actor="akuntan_w2a",
        )
    with pytest.raises(ValueError, match="modul lain"):
        execute_unmatch("BS-UNM-02", void_by="akuntan_w2a")

    with db() as c:
        bs = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-UNM-02'").fetchone()
        assert bs["status"] == "POSTED" and bs["ref_module"] == "kasbon" and bs["ref_kode"] == kb_dir["kode"]
