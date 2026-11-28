import sqlite3
from decimal import Decimal
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.enums import SystemModule
from core.journal_service import JournalLine, JournalPayload, write_journal
from core.money import from_sen, to_sen
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.purchase_api import router as purchase_router


def _build_test_client() -> TestClient:
    app = FastAPI()
    app.include_router(purchase_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "username": "wave3c_tester",
        "role": "admin",
    }
    return TestClient(app)


def _init_empty_ddl_db(db_path: str) -> None:
    """Bangun DB uji murni dari _create_database tanpa _seed_data."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.execute(
        "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
        (SCHEMA_VERSION_INT, "wave3c empty-ddl synthetic test"),
    )
    conn.commit()
    conn.close()


def _insert_synthetic_master(c, *, inv_enabled: str = "1", status_pkp: str = "0") -> None:
    """Isi master sintetik non-konvensional (0 _seed_data)."""
    c.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (10000, 'HQSYN', 'Pusat Sintetik', 1)"
    )
    c.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (20000, 'BRSYN', 'Cabang Sintetik', 1)"
    )

    settings_rows = [
        ("current_branch_id", "10000"),
        ("head_branch_id", "10000"),
        ("status_pkp", status_pkp),
        ("pkp_effective_date", "2026-01-01" if status_pkp == "1" else ""),
        ("npwp_vendor_required", "0"),
        ("inv_enabled", inv_enabled),
        ("akun_hutang", "AP-SYN-01"),
        ("akun_um_vendor", "DPV-SYN-01"),
        ("akun_ppn_masukan", "PPN-SYN-01"),
        ("inv_coa_persediaan", "STK-SYN-01"),
        ("inv_coa_hpp", "EXP-SYN-01"),
        ("akun_kas", "CAS-SYN-01"),
        ("akun_kas_kecil", "PTC-SYN-01"),
        ("akun_laba_ditahan", "EQT-SYN-01"),
        ("akun_modal_pemilik", "EQT-SYN-01"),
    ]
    for k, v in settings_rows:
        c.execute("INSERT INTO settings(key, value) VALUES (?, ?)", (k, v))

    c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-10', 10000, 'OPEN')")
    c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-10', 20000, 'OPEN')")
    c.execute(
        "INSERT INTO module_registry(module_key, label, is_active, branch_id) VALUES ('purchase', 'Pembelian Sintetik', 1, 10000)"
    )

    cat_rows = [
        (1, "CAT-AST", "Aset Sintetik", "D", "BS"),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS"),
        (3, "CAT-EXP", "Beban Sintetik", "D", "PL"),
        (4, "CAT-REV", "Pendapatan Sintetik", "K", "PL"),
        (5, "CAT-EQT", "Ekuitas Sintetik", "K", "BS"),
    ]
    for cid, ck, cn, nb, rt in cat_rows:
        c.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id) VALUES (?, ?, ?, ?, ?, 10000)",
            (cid, ck, cn, nb, rt),
        )

    coa_rows = [
        ("HDR-SYN-00", "Induk Beban Sintetik", 3, 0, 0, 1),
        ("AP-SYN-01", "Hutang Dagang Sintetik", 2, 1, 0, 1),
        ("EXP-SYN-01", "Beban HPP Sintetik", 3, 1, 0, 1),
        ("EXP-SYN-02", "Beban Operasional Sintetik", 3, 1, 0, 1),
        ("STK-SYN-01", "Persediaan Sintetik Satu", 1, 1, 0, 1),
        ("STK-SYN-02", "Persediaan Sintetik Dua", 1, 1, 0, 1),
        ("DPV-SYN-01", "Uang Muka Vendor Sintetik", 1, 1, 0, 1),
        ("BNK-SYN-01", "Bank Sintetik", 1, 1, 0, 1),
        ("CAS-SYN-01", "Kas Sintetik", 1, 1, 0, 1),
        ("PTC-SYN-01", "Kas Kecil Sintetik", 1, 1, 0, 1),
        ("PPN-SYN-01", "PPN Masukan Sintetik", 1, 1, 0, 1),
        ("PB1-SYN-01", "Beban Pajak Daerah Sintetik", 3, 1, 0, 1),
        ("WHT-SYN-01", "Utang PPh Sintetik", 2, 1, 0, 1),
        ("REV-SYN-01", "Pendapatan Sintetik", 4, 1, 0, 1),
        ("EQT-SYN-01", "Ekuitas Sintetik", 5, 1, 0, 1),
        ("CTR-SYN-01", "Kontra Beban Sintetik", 3, 1, 1, 1),
    ]
    for kode, nama, cat_id, is_leaf, is_contra, is_active in coa_rows:
        c.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, branch_id) VALUES (?, ?, ?, ?, ?, ?, 10000)",
            (kode, nama, cat_id, is_leaf, is_contra, is_active),
        )

    rules = [
        ("purchase_invoice", "Faktur Pembelian", "PINVS", 3, "monthly", "purchase_invoices", "kode"),
        ("payment", "Pembayaran Keluar", "PAYS", 3, "monthly", "payment_out_header", "kode"),
        ("journal", "Jurnal Umum", "JRNS", 3, "monthly", "journal_header", "kode"),
        ("inv_movement", "Mutasi Stok", "IVMS", 5, "monthly", "inv_movements", "kode"),
    ]
    for ent, lbl, pref, pad, ptype, tbl, col in rules:
        c.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (ent, lbl, pref, pad, ptype, tbl, col),
        )

    pm_rows = [
        ("TRANSFER", "Transfer Bank Sintetik", 0, "BNK-SYN-01"),
        ("POTONG_DP", "Potong DP Sintetik", 1, ""),
        ("TUNAI", "Tunai Sintetik", 0, "CAS-SYN-01"),
    ]
    for kode, label, is_nc, akun_def in pm_rows:
        c.execute(
            "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, is_non_cash) VALUES (?, ?, 1, ?, ?)",
            (kode, label, akun_def, is_nc),
        )

    c.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PPN', 'PPN Sintetik', 1)")
    c.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PB1', 'PB1 Sintetik', 0)")
    c.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PPH', 'PPh Sintetik', 0)")

    c.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('TAX-PPN-SYN', 'PPN 11% Sintetik', 'PPN', 1100, 'PPN-SYN-01', '2025-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('TAX-PB1-SYN', 'PB1 10% Sintetik', 'PB1', 1000, 'PB1-SYN-01', '2025-01-01', 1, 10000)"
    )
    c.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) "
        "VALUES ('TAX-PPH-SYN', 'PPh 2% Sintetik', 'PPH', 200, 'WHT-SYN-01', '2025-01-01', 1, 10000)"
    )

    c.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-SYN-A', 'Vendor Sintetik A', 1, 1, 10000)"
    )
    c.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES ('VND-SYN-B', 'Vendor Sintetik B', 1, 1, 10000)"
    )

    c.execute(
        "INSERT INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, branch_id) "
        "VALUES ('CAT-SYN-1', 'Kategori Sintetik 1', 'STK-SYN-01', 'EXP-SYN-01', 10000)"
    )
    c.execute(
        "INSERT INTO inv_locations(kode, nama, is_active, branch_id) VALUES ('LOC-SYN-1', 'Gudang Sintetik 1', 1, 10000)"
    )
    c.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
        "VALUES ('ITM-FIS-01', 'Barang Fisik Sintetik', 'FISIK', 'CAT-SYN-1', 'pcs', 1, 10000)"
    )
    c.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
        "VALUES ('ITM-JAS-01', 'Jasa Sintetik', 'JASA', 'CAT-SYN-1', 'ls', 1, 10000)"
    )
    c.execute(
        "INSERT INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRY-SYN-01', 'Proyek Sintetik 01', 'Aktif', 1, 10000)"
    )
    c.execute(
        "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BA-SYN-01', 'Bank Sintetik', '9990001', 'Rek Sintetik', 'BNK-SYN-01', 1, 10000)"
    )


def _insert_bank_stmt(c, index_id: str, nominal_sen: int, tanggal: str = "2026-10-10", branch_id: int = 10000) -> None:
    c.execute(
        "INSERT INTO bank_statements("
        "index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, "
        "ref_module, ref_kode, status, periode, posted_at, branch_id"
        ") VALUES (?, 1, ?, ?, ?, 'DB', 0, '', '', 'STAGING', ?, '', ?)",
        (index_id, tanggal, f"Mutasi {index_id}", nominal_sen, tanggal[:7], branch_id),
    )


def _insert_po(
    c,
    po_kode: str,
    vendor_kode: str,
    *,
    status: str = "OUTSTANDING",
    branch_id: int = 10000,
    qty: float = 2.0,
    harga_sen: int = 10_000_000,
    item_kode: str = "ITM-FIS-01",
) -> None:
    total_sen = int(Decimal(harga_sen) * Decimal(str(qty)))
    c.execute(
        "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, total, status, branch_id) "
        "VALUES (?, '2026-10-01', ?, ?, ?, ?)",
        (po_kode, vendor_kode, total_sen, status, branch_id),
    )
    c.execute(
        "INSERT INTO purchase_order_lines(header_kode, id, keterangan, harga, inv_item_kode, qty, satuan) "
        "VALUES (?, 1, 'Baris PO Sintetik', ?, ?, ?, 'pcs')",
        (po_kode, harga_sen, item_kode, qty),
    )


@pytest.fixture
def client_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3c_isolated.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()
    _init_empty_ddl_db(str(db_file))
    invalidate_schema_cache()
    with db() as c:
        _insert_synthetic_master(c, inv_enabled="1", status_pkp="0")
    client = _build_test_client()
    yield client
    invalidate_schema_cache()


# ── SKENARIO 1: P2P-02A-02 / PO vendor mismatch di create_invoice ──────────────

def test_create_invoice_po_vendor_mismatch_rejected(client_env):
    with db() as c:
        _insert_po(c, "PO-SYN-A01", "VND-SYN-A", status="OUTSTANDING", branch_id=10000, qty=2.0, harga_sen=10_000_000)

    bad_payload = {
        "no_invoice": "INV-SYN-BAD-01",
        "tanggal": "2026-10-10",
        "vendor_kode": "VND-SYN-B",
        "location_kode": "LOC-SYN-1",
        "po_kode": "PO-SYN-A01",
        "lines": [
            {
                "inv_item_kode": "ITM-FIS-01",
                "qty": 2,
                "nominal": "200000.00",
                "keterangan": "Beda vendor",
            }
        ],
    }
    resp_bad = client_env.post("/api/purchase/invoices", json=bad_payload)
    assert resp_bad.status_code == 422, resp_bad.text

    with db() as c:
        cnt = c.execute("SELECT COUNT(*) AS n FROM purchase_invoices WHERE kode='INV-SYN-BAD-01'").fetchone()["n"]
        assert cnt == 0

    good_payload = {
        **bad_payload,
        "no_invoice": "INV-SYN-OK-01",
        "vendor_kode": "VND-SYN-A",
        "lines": [
            {
                "inv_item_kode": "ITM-FIS-01",
                "qty": 1,
                "nominal": "100000.00",
                "keterangan": "Sesuai vendor parsial",
            }
        ],
    }
    resp_ok = client_env.post("/api/purchase/invoices", json=good_payload)
    assert resp_ok.status_code == 200, resp_ok.text

    with db() as c:
        po = c.execute("SELECT status FROM purchase_orders WHERE kode='PO-SYN-A01'").fetchone()
        assert po["status"] == "PARTIAL"


# ── SKENARIO 2: P2P-02A-02 & P2P-02B-03 / PO validation & sync di instant-cash ─

def test_instant_cash_po_link_validation_and_sync(client_env):
    with db() as c:
        _insert_po(c, "PO-SYN-VND-A", "VND-SYN-A", status="OUTSTANDING", branch_id=10000, qty=2.0, harga_sen=10_000_000)
        _insert_po(c, "PO-SYN-OTHER-BR", "VND-SYN-A", status="OUTSTANDING", branch_id=20000, qty=1.0, harga_sen=10_000_000)
        _insert_po(c, "PO-SYN-VOID", "VND-SYN-A", status="VOID", branch_id=10000, qty=1.0, harga_sen=10_000_000)
        _insert_po(c, "PO-SYN-CLOSED", "VND-SYN-A", status="CLOSED", branch_id=10000, qty=1.0, harga_sen=10_000_000)
        _insert_bank_stmt(c, "BS-IC-EMPTY-PO", 5_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-BAD-PO", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-GOOD-PO", 20_000_000, "2026-10-10")

    # 1. po_kode="" dinormalisasi menjadi None (tidak crash FK)
    resp_empty_po = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-EMPTY-PO",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "po_kode": "",
            "ref_bank_index": "BS-IC-EMPTY-PO",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "50000.00"}],
        },
    )
    assert resp_empty_po.status_code == 200, resp_empty_po.text
    with db() as c:
        inv_row = c.execute("SELECT po_kode FROM purchase_invoices WHERE kode='IC-SYN-EMPTY-PO'").fetchone()
        assert inv_row["po_kode"] is None

    # 2. PO vendor lain / cabang lain / VOID / CLOSED -> ditolak HTTP 422 (0 efek samping)
    invalid_cases = [
        ("VND-SYN-B", "PO-SYN-VND-A"),
        ("VND-SYN-A", "PO-SYN-OTHER-BR"),
        ("VND-SYN-A", "PO-SYN-VOID"),
        ("VND-SYN-A", "PO-SYN-CLOSED"),
    ]
    for idx, (vnd, po_k) in enumerate(invalid_cases, start=1):
        resp_bad = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-SYN-BAD-{idx}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": vnd,
                "location_kode": "LOC-SYN-1",
                "po_kode": po_k,
                "ref_bank_index": "BS-IC-BAD-PO",
                "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert resp_bad.status_code == 422, f"Expected 422 for {po_k}/{vnd}, got {resp_bad.status_code}: {resp_bad.text}"

    with db() as c:
        assert c.execute("SELECT COUNT(*) AS n FROM purchase_invoices WHERE kode LIKE 'IC-SYN-BAD-%'").fetchone()["n"] == 0
        bs_bad = c.execute("SELECT status, ref_kode FROM bank_statements WHERE index_id='BS-IC-BAD-PO'").fetchone()
        assert bs_bad["status"] == "STAGING"
        assert bs_bad["ref_kode"] == ""

    # 3. PO valid milik vendor & cabang sama -> lolos & sync_po_status -> CLOSED
    resp_good = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-GOOD-PO",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "po_kode": "PO-SYN-VND-A",
            "ref_bank_index": "BS-IC-GOOD-PO",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 2, "nominal": "200000.00"}],
        },
    )
    assert resp_good.status_code == 200, resp_good.text
    with db() as c:
        po_after = c.execute("SELECT status FROM purchase_orders WHERE kode='PO-SYN-VND-A'").fetchone()
        assert po_after["status"] == "CLOSED"


# ── SKENARIO 3: P2P-02B-05 / source_type & modul jurnal pelunasan instant-cash ─

def test_instant_cash_payment_journal_source_type_and_module(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-MOD", 10_000_000, "2026-10-10")

    resp = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-MOD-01",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "ref_bank_index": "BS-IC-MOD",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
        },
    )
    assert resp.status_code == 200, resp.text
    pay_kode = resp.json()["pay_kode"]

    with db() as c:
        pay_hdr = c.execute("SELECT journal_kode, status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()
        assert pay_hdr["status"] == "POSTED"
        jnl = c.execute(
            "SELECT modul, source_type, source_kode FROM journal_header WHERE kode=?",
            (pay_hdr["journal_kode"],),
        ).fetchone()
        assert jnl["source_type"] == "payment_out_header"
        assert jnl["source_kode"] == pay_kode
        assert jnl["modul"] == SystemModule.PURCHASE_PAYMENT.value

    resp_void = client_env.delete(f"/api/purchase/payments-out/{pay_kode}")
    assert resp_void.status_code == 200, resp_void.text

    with db() as c:
        bs_after = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-IC-MOD'").fetchone()
        assert bs_after["status"] == "STAGING"
        assert bs_after["ref_module"] == ""
        assert bs_after["ref_kode"] == ""
        inv_after = c.execute("SELECT status FROM purchase_invoices WHERE kode='IC-SYN-MOD-01'").fetchone()
        assert inv_after["status"] == "OUTSTANDING"


# ── SKENARIO 4: P2P-02B-08 / tanggal_bayar < tanggal di instant-cash ───────────

def test_instant_cash_rejects_payment_date_before_invoice_date(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-CHRONO", 10_000_000, "2026-10-05")

    resp = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-SYN-CHRONO-01",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-05",
            "vendor_kode": "VND-SYN-A",
            "ref_bank_index": "BS-IC-CHRONO",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
        },
    )
    assert resp.status_code == 400, resp.text

    with db() as c:
        assert c.execute("SELECT COUNT(*) AS n FROM purchase_invoices WHERE kode='IC-SYN-CHRONO-01'").fetchone()["n"] == 0
        assert c.execute("SELECT COUNT(*) AS n FROM payment_out_header").fetchone()["n"] == 0
        assert c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"] == 0
        bs = c.execute("SELECT status, ref_kode FROM bank_statements WHERE index_id='BS-IC-CHRONO'").fetchone()
        assert bs["status"] == "STAGING"
        assert bs["ref_kode"] == ""


# ── SKENARIO 5: P2P-02B-07 / Guard manual override line.coa_kode ──────────────

def test_manual_coa_override_guard_and_inventory_parity(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-COA-BAD", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-COA-OK-1", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-COA-OK-2", 10_000_000, "2026-10-10")

    bad_coas = [
        ("AP-SYN-01", "akun_hutang"),
        ("HDR-SYN-00", "non_leaf"),
        ("REV-SYN-01", "normal_balance_K_revenue"),
        ("EQT-SYN-01", "normal_balance_K_equity"),
        ("CTR-SYN-01", "contra_account"),
    ]
    for bad_coa, tag in bad_coas:
        r_inv = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": f"INV-COA-{tag}",
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": bad_coa}],
            },
        )
        assert r_inv.status_code == 400, f"create_invoice accepted {bad_coa} ({tag}): {r_inv.text}"

        r_ic = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-COA-{tag}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "ref_bank_index": "BS-IC-COA-BAD",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": bad_coa}],
            },
        )
        assert r_ic.status_code == 400, f"create_instant_cash accepted {bad_coa} ({tag}): {r_ic.text}"

    # inv_enabled=1 + FISIK non-proyek + manual override ke COA selain STK-SYN-01 -> ditolak 400
    r_div_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-COA-DIV",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_div_inv.status_code == 400, r_div_inv.text

    r_div_ic = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-COA-DIV",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "ref_bank_index": "BS-IC-COA-BAD",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "STK-SYN-02"}],
        },
    )
    assert r_div_ic.status_code == 400, r_div_ic.text

    # Jalur sah 1: Item JASA manual override EXP-SYN-02 di create_invoice & create_instant_cash
    r_ok_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-COA-OK-JASA",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_ok_inv.status_code == 200, r_ok_inv.text

    r_ok_ic = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-COA-OK-JASA",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "ref_bank_index": "BS-IC-COA-OK-1",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_ok_ic.status_code == 200, r_ok_ic.text

    # Jalur sah 2: Item FISIK proyek (cost_center terisi) manual override EXP-SYN-02
    r_ok_pry = client_env.post(
        "/api/purchase/instant-cash",
        json={
            "no_invoice": "IC-COA-OK-PRY",
            "tanggal": "2026-10-10",
            "tanggal_bayar": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "cost_center": "PRY-SYN-01",
            "ref_bank_index": "BS-IC-COA-OK-2",
            "lines": [{"inv_item_kode": "ITM-FIS-01", "qty": 1, "nominal": "100000.00", "coa_kode": "EXP-SYN-02"}],
        },
    )
    assert r_ok_pry.status_code == 200, r_ok_pry.text

    with db() as c:
        for inv_k in ("INV-COA-OK-JASA", "IC-COA-OK-JASA", "IC-COA-OK-PRY"):
            j_row = c.execute(
                "SELECT SUM(jl.debit) AS td, SUM(jl.kredit) AS tk "
                "FROM journal_lines jl JOIN purchase_invoices pi ON pi.journal_kode = jl.header_kode "
                "WHERE pi.kode = ?",
                (inv_k,),
            ).fetchone()
            assert j_row["td"] == j_row["tk"] == 10_000_000


# ── SKENARIO 6: P2P-02B-02 / Cut-off DP Vendor & anti-negative ────────────────

def test_vendor_dp_balance_cutoff_and_anti_negative(client_env):
    # Skenario A: Anti Future-DP
    with db() as c:
        write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-15",
                no_dokumen="DP-FUTURE-01",
                modul=SystemModule.BANK,
                keterangan="Setor DP Vendor 15 Okt",
                source_type="manual_dp",
                source_kode="DP-FUTURE-01",
                lines=[
                    JournalLine(coa_kode="DPV-SYN-01", debit=from_sen(10_000_000), vendor_kode="VND-SYN-A"),
                    JournalLine(coa_kode="BNK-SYN-01", kredit=from_sen(10_000_000)),
                ],
            ),
        )

    r_inv_a = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-DP-A",
            "tanggal": "2026-10-04",
            "vendor_kode": "VND-SYN-A",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
        },
    )
    assert r_inv_a.status_code == 200, r_inv_a.text

    r_pay_a = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-05",
            "vendor_kode": "VND-SYN-A",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "100000.00",
            "lines": [{"invoice_kode": "INV-DP-A", "nominal_alokasi": "100000.00"}],
        },
    )
    assert r_pay_a.status_code == 400, r_pay_a.text

    # Skenario B & C: Gunakan Vendor B yang bersih dari DP Skenario A
    with db() as c:
        write_journal(
            c,
            JournalPayload(
                tanggal="2026-10-01",
                no_dokumen="DP-BASE-01",
                modul=SystemModule.BANK,
                keterangan="Setor DP Vendor B 01 Okt",
                source_type="manual_dp",
                source_kode="DP-BASE-01",
                lines=[
                    JournalLine(coa_kode="DPV-SYN-01", debit=from_sen(10_000_000), vendor_kode="VND-SYN-B"),
                    JournalLine(coa_kode="BNK-SYN-01", kredit=from_sen(10_000_000)),
                ],
            ),
        )

    # Cek GET vendor-dp-balance tanpa & dengan as_of_date
    r_bal_no_date = client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B")
    assert r_bal_no_date.status_code == 200, r_bal_no_date.text
    assert r_bal_no_date.json()["saldo_sen"] == 10_000_000

    r_bal_before = client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B&as_of_date=2026-09-30")
    assert r_bal_before.status_code == 200, r_bal_before.text
    assert r_bal_before.json()["saldo_sen"] == 0

    r_bal_after = client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B&as_of_date=2026-10-10")
    assert r_bal_after.status_code == 200, r_bal_after.text
    assert r_bal_after.json()["saldo_sen"] == 10_000_000

    # Buat 2 faktur untuk Vendor B: satu untuk POTONG_DP sah (50.000), satu untuk POTONG_DP #1 (50.000) & percobaan backdate
    for inv_k, tgl, nom in [("INV-DP-B1", "2026-10-08", "50000.00"), ("INV-DP-B2", "2026-10-18", "50000.00"), ("INV-DP-B3", "2026-10-09", "50000.00")]:
        res = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": inv_k,
                "tanggal": tgl,
                "vendor_kode": "VND-SYN-B",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": nom}],
            },
        )
        assert res.status_code == 200, res.text

    # Skenario C (Sah): potong 50.000 pada 2026-10-10 -> sisa total = 50.000
    r_pay_c = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-B",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "50000.00",
            "lines": [{"invoice_kode": "INV-DP-B1", "nominal_alokasi": "50000.00"}],
        },
    )
    assert r_pay_c.status_code == 200, r_pay_c.text

    # POTONG_DP #1 tanggal 2026-10-20 memakai sisa 50.000 -> total saldo menjadi 0
    r_pay_b1 = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-20",
            "vendor_kode": "VND-SYN-B",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "50000.00",
            "lines": [{"invoice_kode": "INV-DP-B2", "nominal_alokasi": "50000.00"}],
        },
    )
    assert r_pay_b1.status_code == 200, r_pay_b1.text
    assert client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B").json()["saldo_sen"] == 0
    assert client_env.get("/api/purchase/vendor-dp-balance?vendor_kode=VND-SYN-B&as_of_date=2026-10-10").json()["saldo_sen"] == 5_000_000

    # Skenario B (Anti Negative-Total): backdate tanggal 2026-10-10 sebesar 50.000 harus ditolak HTTP 400
    r_pay_b2 = client_env.post(
        "/api/purchase/payments-out",
        json={
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-B",
            "payment_method_kode": "POTONG_DP",
            "nominal_total": "50000.00",
            "lines": [{"invoice_kode": "INV-DP-B3", "nominal_alokasi": "50000.00"}],
        },
    )
    assert r_pay_b2.status_code == 400, r_pay_b2.text


# ── SKENARIO 7: P2P-02B-10 / Fail-closed guard valas & kurs ───────────────────

def test_foreign_currency_fail_closed_guard(client_env):
    with db() as c:
        _insert_bank_stmt(c, "BS-IC-FX-BAD", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-FX-OK-1", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-FX-OK-2", 10_000_000, "2026-10-10")
        _insert_bank_stmt(c, "BS-IC-FX-OK-3", 10_000_000, "2026-10-10")

    # Faktur baseline IDR untuk uji payment_out
    r_base_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-FX-BASE",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "500000.00"}],
        },
    )
    assert r_base_inv.status_code == 200, r_base_inv.text

    invalid_fx = [
        ("USD", "15750"),
        ("USD", "1.00"),
        ("IDR", "1.50"),
        ("IDR", "0"),
        ("IDR", "-1"),
        ("IDR", "INVALID"),
    ]
    for idx, (ccy, kurs) in enumerate(invalid_fx, start=1):
        r_inv = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": f"INV-FX-BAD-{idx}",
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_inv.status_code == 400, f"create_invoice accepted ({ccy}, {kurs}): {r_inv.text}"

        r_ic = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-FX-BAD-{idx}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "ref_bank_index": "BS-IC-FX-BAD",
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_ic.status_code == 400, f"create_instant_cash accepted ({ccy}, {kurs}): {r_ic.text}"

        r_pay = client_env.post(
            "/api/purchase/payments-out",
            json={
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": ccy,
                "kurs": kurs,
                "nominal_total": "100000.00",
                "lines": [{"invoice_kode": "INV-FX-BASE", "nominal_alokasi": "100000.00"}],
            },
        )
        assert r_pay.status_code == 400, f"create_payment_out accepted ({ccy}, {kurs}): {r_pay.text}"

    valid_kurs = [("1", "BS-IC-FX-OK-1"), ("1.00", "BS-IC-FX-OK-2"), ("1.0000", "BS-IC-FX-OK-3")]
    for idx, (kurs_ok, bs_id) in enumerate(valid_kurs, start=1):
        r_inv_ok = client_env.post(
            "/api/purchase/invoices",
            json={
                "no_invoice": f"INV-FX-OK-{idx}",
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_inv_ok.status_code == 200, r_inv_ok.text

        r_ic_ok = client_env.post(
            "/api/purchase/instant-cash",
            json={
                "no_invoice": f"IC-FX-OK-{idx}",
                "tanggal": "2026-10-10",
                "tanggal_bayar": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "ref_bank_index": bs_id,
                "lines": [{"inv_item_kode": "ITM-JAS-01", "qty": 1, "nominal": "100000.00"}],
            },
        )
        assert r_ic_ok.status_code == 200, r_ic_ok.text

        r_pay_ok = client_env.post(
            "/api/purchase/payments-out",
            json={
                "tanggal": "2026-10-10",
                "vendor_kode": "VND-SYN-A",
                "payment_method_kode": "TRANSFER",
                "bank_account_kode": "BA-SYN-01",
                "mata_uang_kode": "IDR",
                "kurs": kurs_ok,
                "nominal_total": "100000.00",
                "lines": [{"invoice_kode": "INV-FX-BASE", "nominal_alokasi": "100000.00"}],
            },
        )
        assert r_pay_ok.status_code == 200, r_pay_ok.text


# ── SKENARIO 8: P2P-02B-15 / Anti-regresi PPN Non-PKP & PB1 parity ────────────

def test_anti_regression_ppn_non_pkp_pb1_inventory_parity(client_env):
    # DPP = Rp 1.000.000 (100_000_000 sen), PPN 11% = 11_000_000 sen, PB1 10% = 10_000_000 sen
    # Non-PKP + inv_enabled=1 -> nilai Persediaan GL & inv_valuation_balances harus sama-sama 121_000_000 sen
    r_inv = client_env.post(
        "/api/purchase/invoices",
        json={
            "no_invoice": "INV-SYN-PARITY-01",
            "tanggal": "2026-10-10",
            "vendor_kode": "VND-SYN-A",
            "location_kode": "LOC-SYN-1",
            "lines": [
                {
                    "inv_item_kode": "ITM-FIS-01",
                    "qty": 10,
                    "nominal": "1000000.00",
                    "taxes": ["TAX-PPN-SYN", "TAX-PB1-SYN"],
                }
            ],
        },
    )
    assert r_inv.status_code == 200, r_inv.text

    with db() as c:
        inv = c.execute("SELECT journal_kode, total FROM purchase_invoices WHERE kode='INV-SYN-PARITY-01'").fetchone()
        assert inv["total"] == 121_000_000

        val = c.execute(
            "SELECT qty_on_hand, inventory_value_sen FROM inv_valuation_balances "
            "WHERE inv_item_kode='ITM-FIS-01' AND branch_id=10000"
        ).fetchone()
        assert val is not None
        assert float(val["qty_on_hand"]) == 10.0

        gl_stk = c.execute(
            "SELECT COALESCE(SUM(debit),0) - COALESCE(SUM(kredit),0) AS net_debit "
            "FROM journal_lines WHERE header_kode=? AND coa_kode='STK-SYN-01'",
            (inv["journal_kode"],),
        ).fetchone()["net_debit"]
        assert gl_stk == val["inventory_value_sen"] == 121_000_000

        jnl_bal = c.execute(
            "SELECT SUM(debit) AS td, SUM(kredit) AS tk FROM journal_lines WHERE header_kode=?",
            (inv["journal_kode"],),
        ).fetchone()
        assert jnl_bal["td"] == jnl_bal["tk"] == 121_000_000
