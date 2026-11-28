from decimal import Decimal
import json
import sqlite3
import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.purchase_api import (
    InstantCashBody,
    InvoiceBody,
    InvoiceLineBody,
    _assert_instant_cash_bank_payment_method,
    create_instant_cash,
    create_invoice,
    void_purchase_invoice,
)


def _setup_synthetic_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.commit()

    # Nonaktifkan FK sementara hanya untuk menyisipkan fixture kotor whitespace pada default_coa_kode
    # (simulasi data historis sebelum validasi FK ketat), lalu aktifkan kembali FK.
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute(
        "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (10001, "PUSAT-B3", "Kantor Pusat Sintetik B3", 1),
    )

    settings_rows = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("mata_uang_dasar", "IDR"),
        ("inv_enabled", "1"),
        ("npwp_vendor_required", "0"),
        ("status_pkp", "0"),
        ("akun_hutang", "2110001"),
        ("akun_kas", "1110001"),
        ("inv_coa_persediaan", "1140001"),
        ("inv_coa_hpp", "5110001"),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        settings_rows,
    )

    conn.executemany(
        "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, "ASET", "Aset Lancar", "D", "BS", 10001),
            (2, "HUTANG", "Kewajiban Lancar", "K", "BS", 10001),
            (3, "HPP", "Beban Pokok", "D", "PL", 10001),
        ],
    )

    conn.executemany(
        "INSERT INTO coa (kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            ("1110001", "Kas Fisik B3", 1, 1, 0, 1, "ROLE_CASH_PHYSICAL", 10001),
            ("1120001", "Bank Aktif Satu B3", 1, 1, 0, 1, "ROLE_BANK_ACCOUNT", 10001),
            ("1120002", "Bank Aktif Dua B3", 1, 1, 0, 1, "ROLE_BANK_ACCOUNT", 10001),
            ("1120099", "Bank Non-Aktif B3", 1, 1, 0, 0, "ROLE_BANK_ACCOUNT", 10001),
            ("1140001", "Persediaan Bahan B3", 1, 1, 0, 1, None, 10001),
            ("2110001", "Hutang Dagang B3", 2, 1, 0, 1, "ROLE_PAYABLE_TRADE", 10001),
            ("5110001", "HPP Bahan B3", 3, 1, 0, 1, "ROLE_COGS", 10001),
        ],
    )

    conn.executemany(
        "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) VALUES (?, ?, ?, ?, ?, ?)",
        [("CAT-B3", "Kategori Fisik B3", "1140001", "5110001", 1, 10001)],
    )
    conn.executemany(
        "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, ?, ?, ?)",
        [("GUD-B3", "Gudang Utama B3", "GUDANG_UTAMA", 1, 10001)],
    )
    conn.executemany(
        "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [("ITM-B3", "Biji Kopi Sintetik B3", "FISIK", "CAT-B3", "KG", 1, 10001)],
    )
    conn.executemany(
        "INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES (?, ?, ?, ?)",
        [("VND-B3", "Vendor Sintetik B3", 1, 10001)],
    )

    conn.executemany(
        "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            ("purchase_invoice", "Purchase Invoice", "PINVB3", 3, "monthly", "purchase_invoices", "kode", 0, "", 1),
            ("payment", "Payment", "PAYB3", 3, "monthly", "journal_header", "kode", 0, "", 1),
            ("inv_movement", "Inventory Movement", "IVMB3", 5, "monthly", "inv_movements", "kode", 0, "", 1),
        ],
    )

    conn.executemany(
        "INSERT INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (1, "BNK-B3-01", "Bank Satu", "1001-001", "PT Sintetik B3", "1120001", 1, 10001),
            (2, "BNK-B3-02", "Bank Dua", "2002-002", "PT Sintetik B3", "1120002", 1, 10001),
            (3, "BNK-B3-99", "Bank Non-Aktif", "9999-099", "PT Sintetik B3", "1120099", 0, 10001),
        ],
    )

    conn.execute(
        "INSERT INTO bank_statements (index_id, account_id, tanggal, keterangan, nama_pihak, nominal, arah, saldo_setelah, status, periode, branch_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("BS-B3-002", 2, "2026-11-26", "Pembayaran Instan B3", "Vendor Sintetik B3", 15000000, "DB", 85000000, "STAGING", "2026-11", 10001),
    )

    conn.executemany(
        "INSERT INTO payment_methods (kode, label, is_active, is_non_cash, akun_kredit_default, default_coa_kode, akun_debet_default) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            ("PM-WS-A", "Kasus A Whitespace Kredit -> Kas Fisik", 1, 0, "   ", None, "1110001"),
            ("PM-WS-B", "Kasus B Tab Kredit -> Default Kas Fisik", 1, 0, " \t ", "1110001", None),
            ("PM-WS-C", "Kasus C Whitespace -> Bank Non-Aktif", 1, 0, "   ", "  ", "1120099"),
            ("PM-WS-D", "Kasus D Whitespace -> Bank Aktif #1", 1, 0, "   ", None, "1120001"),
            ("PM-WS-E", "Kasus E Semua Kosong/Whitespace Multi-Bank", 1, 0, "   ", "", None),
        ],
    )

    conn.commit()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.close()


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "b3_synthetic.db"
    _setup_synthetic_db(str(db_file))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()
    try:
        yield str(db_file)
    finally:
        invalidate_schema_cache()


def test_p2p03_void_purchase_invoice_cascade_stock_records_actual_actor(isolated_db):
    created = create_invoice(
        InvoiceBody(
            no_invoice="",
            tanggal="2026-11-26",
            vendor_kode="VND-B3",
            location_kode="GUD-B3",
            keterangan="Pembelian stok fisik B3",
            lines=[
                InvoiceLineBody(
                    inv_item_kode="ITM-B3",
                    qty=5,
                    satuan="KG",
                    nominal=Decimal("100000"),
                )
            ],
        ),
        idempotency_key=None,
        user={"username": "creator_b3"},
    )
    assert created["ok"] is True
    inv_kode = created["kode"]

    with db() as c:
        inv_before = c.execute(
            "SELECT kode, status, journal_kode FROM purchase_invoices WHERE kode = ?",
            (inv_kode,),
        ).fetchone()
        assert inv_before is not None
        assert inv_before["status"] == "OUTSTANDING"
        orig_jnl_kode = inv_before["journal_kode"]
        assert orig_jnl_kode

        mv_before = c.execute(
            "SELECT kode, status FROM inv_movements WHERE ref_dokumen = ?",
            (f"INV-{inv_kode}",),
        ).fetchall()
        assert len(mv_before) == 1
        assert mv_before[0]["status"] == "POSTED"
        mv_kode = mv_before[0]["kode"]

    void_res = void_purchase_invoice(
        inv_kode=inv_kode,
        user={"username": "auditor_p2p_b3"},
    )
    assert void_res == {"ok": True}

    with db() as c:
        mv_after = c.execute(
            "SELECT kode, status, void_by, updated_by, updated_at FROM inv_movements WHERE kode = ?",
            (mv_kode,),
        ).fetchone()
        assert mv_after is not None
        assert mv_after["status"] == "VOID"
        assert mv_after["void_by"] == "auditor_p2p_b3"
        assert mv_after["updated_by"] == "auditor_p2p_b3"
        assert mv_after["updated_at"]

        mv_audit = c.execute(
            "SELECT user, action, new_value FROM audit_log "
            "WHERE table_name = 'inv_movements' AND record_id = ? AND action = 'UPDATE' "
            "ORDER BY id DESC LIMIT 1",
            (mv_kode,),
        ).fetchone()
        assert mv_audit is not None
        assert mv_audit["user"] == "auditor_p2p_b3"
        assert json.loads(mv_audit["new_value"])["void_by"] == "auditor_p2p_b3"

        inv_after = c.execute(
            "SELECT status, updated_by FROM purchase_invoices WHERE kode = ?",
            (inv_kode,),
        ).fetchone()
        assert inv_after is not None
        assert inv_after["status"] == "VOID"
        assert inv_after["updated_by"] == "auditor_p2p_b3"

        orig_jnl = c.execute(
            "SELECT is_void, void_by FROM journal_header WHERE kode = ?",
            (orig_jnl_kode,),
        ).fetchone()
        assert orig_jnl is not None
        assert orig_jnl["is_void"] == 1
        assert orig_jnl["void_by"] == "auditor_p2p_b3"

        rev_jnl = c.execute(
            "SELECT created_by, reversal_of_kode FROM journal_header WHERE kode = ?",
            (f"REV-{orig_jnl_kode}",),
        ).fetchone()
        assert rev_jnl is not None
        assert rev_jnl["created_by"] == "auditor_p2p_b3"
        assert rev_jnl["reversal_of_kode"] == orig_jnl_kode


@pytest.mark.parametrize(
    ("pm_kode", "expected_coa"),
    [
        ("PM-WS-A", "1110001"),
        ("PM-WS-B", "1110001"),
        ("PM-WS-C", "1120099"),
    ],
)
def test_pm_coa_whitespace_blocks_non_bank_and_inactive_bank_coa(isolated_db, pm_kode, expected_coa):
    with db() as c:
        with pytest.raises(HTTPException) as exc_info:
            _assert_instant_cash_bank_payment_method(c, pm_kode, 10001, 10001)
    assert exc_info.value.status_code == 400
    assert expected_coa in str(exc_info.value.detail)


def test_pm_coa_whitespace_allows_valid_bank_cross_bank_and_multibank(isolated_db):
    with db() as c:
        # Kasus D: akun_kredit_default="   ", akun_debet_default="1120001" (Bank Aktif #1)
        _assert_instant_cash_bank_payment_method(c, "PM-WS-D", 10001, 10001)
        # Kasus E: semua kolom COA whitespace/kosong ("   ", "", None) -> lolos untuk multi-rekening DBV-87
        _assert_instant_cash_bank_payment_method(c, "PM-WS-E", 10001, 10001)

    # Uji silang multi-bank: metode terikat ke Bank #1 (1120001), tetapi mutasi bank memakai Bank #2 (BS-B3-002 / BNK-B3-02)
    res = create_instant_cash(
        InstantCashBody(
            no_invoice="",
            tanggal="2026-11-26",
            tanggal_bayar="2026-11-26",
            vendor_kode="VND-B3",
            location_kode="GUD-B3",
            payment_method_kode="PM-WS-D",
            ref_bank_index="BS-B3-002",
            keterangan="Instant cash uji silang multi-bank",
            lines=[
                InvoiceLineBody(
                    inv_item_kode="ITM-B3",
                    qty=2,
                    satuan="KG",
                    nominal=Decimal("150000"),
                )
            ],
        ),
        idempotency_key=None,
        user={"username": "kasir_b3"},
    )
    assert res["ok"] is True

    with db() as c:
        pay_row = c.execute(
            "SELECT kode, payment_method_kode, bank_account_kode, status FROM payment_out_header WHERE kode = ?",
            (res["pay_kode"],),
        ).fetchone()
        assert pay_row is not None
        assert pay_row["payment_method_kode"] == "PM-WS-D"
        assert pay_row["bank_account_kode"] == "BNK-B3-02"
        assert pay_row["status"] == "POSTED"

        bs_row = c.execute(
            "SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id = ?",
            ("BS-B3-002",),
        ).fetchone()
        assert bs_row is not None
        assert bs_row["status"] == "POSTED"
        assert bs_row["ref_module"] == "payment_out_header"
        assert bs_row["ref_kode"] == res["pay_kode"]
