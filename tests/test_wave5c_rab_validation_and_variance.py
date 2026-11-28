import sqlite3
from contextlib import contextmanager
from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.db_adapter as dba
from core.po_match_service import get_variance_report, validate_rab_komponen_link
from migrations.runner import _create_database
import routes.purchase_api as p_api
from routes.purchase_api import InstantCashBody, InvoiceBody, InvoiceLineBody
import routes.purchase_order_api as po_api
from routes.purchase_order_models import PurchaseOrderLineModel, PurchaseOrderPayload


@pytest.fixture()
def wave5c_env(monkeypatch):
    """Bangun DB SQLite in-memory murni dari DDL _create_database tanpa _seed_data."""
    conn = sqlite3.connect(":memory:")
    adapter = dba._SQLiteAdapter(conn)
    _create_database(adapter)
    conn.execute("PRAGMA foreign_keys = ON")

    # Cabang & user sintetik non-konvensional
    adapter.execute("INSERT INTO branches (branch_id, kode, nama) VALUES (10101, 'BR-X1', 'Cabang X1')")
    adapter.execute("INSERT INTO branches (branch_id, kode, nama) VALUES (20202, 'BR-X2', 'Cabang X2')")
    adapter.execute("INSERT INTO users (id, username, nama, branch_id) VALUES (1, 'auditor_x', 'Auditor X', 10101)")

    # Settings minimal (default Non-PKP)
    for k, v in [
        ("current_branch_id", "10101"),
        ("head_branch_id", "10101"),
        ("mata_uang_dasar", "IDR"),
        ("npwp_vendor_required", "0"),
        ("status_pkp", "0"),
        ("pkp_effective_date", ""),
        ("inv_enabled", "0"),
        ("akun_hutang", "X-2101"),
        ("akun_ppn_masukan", "X-1151"),
    ]:
        adapter.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

    # Numbering rules sintetik
    for ent, tbl, col, pfx in [
        ("purchase_order", "purchase_orders", "kode", "XPO"),
        ("purchase_invoice", "purchase_invoices", "kode", "XPI"),
        ("payment", "payment_out_header", "kode", "XPY"),
        ("journal", "journal_header", "kode", "XJN"),
    ]:
        adapter.execute(
            "INSERT INTO numbering_rules (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) "
            "VALUES (?, ?, ?, 3, 'monthly', ?, ?)",
            (ent, ent, pfx, tbl, col),
        )

    # COA sintetik non-konvensional
    adapter.execute("INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (1, 'XCAT-AST', 'Aset X', 'D', 'BS', 10101)")
    adapter.execute("INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (2, 'XCAT-LIA', 'Liabilitas X', 'K', 'BS', 10101)")
    adapter.execute("INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) VALUES (3, 'XCAT-EXP', 'Beban X', 'D', 'PL', 10101)")

    adapter.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, anchor_1, branch_id) VALUES ('X-1101', 'Bank X', 1, 1, 'ROLE_BANK_ACCOUNT', 10101)")
    adapter.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, anchor_1, branch_id) VALUES ('X-1151', 'PPN Masukan X', 1, 1, 'ROLE_TAX_PREPAID', 10101)")
    adapter.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, branch_id) VALUES ('X-2101', 'Hutang Usaha X', 2, 1, 10101)")
    adapter.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, branch_id) VALUES ('X-2152', 'Utang PPh X', 2, 1, 10101)")
    adapter.execute("INSERT INTO coa (kode, nama, category_id, is_leaf, branch_id) VALUES ('X-5101', 'Beban Proyek X', 3, 1, 10101)")

    # Master Bank, Payment Method, Vendor, Cost Center, Inventory Item, Employee
    adapter.execute("INSERT INTO bank_accounts (id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, branch_id) VALUES (1, 'XBA-01', 'Bank X', '888', 'Rek X', 'X-1101', 10101)")
    adapter.execute("INSERT INTO payment_methods (kode, label, is_active, akun_kredit_default, is_non_cash, default_coa_kode) VALUES ('XTRF', 'Transfer X', 1, 'X-1101', 0, 'X-1101')")
    adapter.execute("INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES ('CC-X1', 'Proyek X1', 'Aktif', 1, 10101)")
    adapter.execute("INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES ('CC-X2', 'Proyek X2', 'Aktif', 1, 10101)")
    adapter.execute("INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) VALUES ('CC-Y1', 'Proyek Y1', 'Aktif', 1, 20202)")
    adapter.execute("INSERT INTO vendors (kode, nama, is_pkp, is_active, branch_id) VALUES ('XVND-1', 'Vendor X1', 1, 1, 10101)")
    adapter.execute("INSERT INTO employees (kode, nama, branch_id) VALUES ('XEMP-1', 'Pegawai X1', 10101)")
    adapter.execute("INSERT INTO inv_categories (kode, nama, coa_hpp_kode, coa_persediaan_kode, branch_id) VALUES ('XICAT', 'Kat X', 'X-5101', 'X-1101', 10101)")
    adapter.execute("INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES ('XITM-JASA', 'Jasa X', 'JASA', 'XICAT', 'LS', 1, 10101)")

    # Tarif pajak komersial sintetik (PPN, PB1, PPH)
    adapter.execute("INSERT INTO tax_jenis (kode, label, requires_pkp) VALUES ('PPN', 'PPN', 1)")
    adapter.execute("INSERT INTO tax_jenis (kode, label, requires_pkp) VALUES ('PB1', 'PB1', 0)")
    adapter.execute("INSERT INTO tax_jenis (kode, label, requires_pkp) VALUES ('PPH', 'PPH', 0)")
    adapter.execute("INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, berlaku_mulai, is_active, branch_id) VALUES ('X-PPN11', 'PPN 11%', 'PPN', 1100, '2025-01-01', 1, 10101)")
    adapter.execute("INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) VALUES ('X-PB1', 'PB1 10%', 'PB1', 1000, 'X-2101', '2025-01-01', 1, 10101)")
    adapter.execute("INSERT INTO tax_rates (kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) VALUES ('X-PPH23', 'PPh 23 2%', 'PPH', 200, 'X-2152', '2025-01-01', 1, 10101)")

    # Hierarki RAB sintetik:
    # - PRJ-X1 (branch 10101, CC-X1): APPROVED aktif (RK-X1-APP, pagu 1_000_000 Rp = 100_000_000 sen), DRAFT (RK-X1-DFT), APPROVED nonaktif (RK-X1-INA)
    # - PRJ-X2 (branch 10101, CC-X2): APPROVED aktif (RK-X2-APP)
    # - PRJ-Y1 (branch 20202, CC-Y1): APPROVED aktif (RK-Y1-APP)
    adapter.execute("INSERT INTO rab_satuan (id, kode, nama, created_by, branch_id) VALUES (1, 'LS', 'Lump Sum', 1, 10101)")
    for pk, cck, bid in [("PRJ-X1", "CC-X1", 10101), ("PRJ-X2", "CC-X2", 10101), ("PRJ-Y1", "CC-Y1", 20202)]:
        adapter.execute(
            "INSERT INTO rab_project (kode, nama_proyek, cost_center, status, created_by, branch_id) VALUES (?, ?, ?, 'ACTIVE', 1, ?)",
            (pk, pk, cck, bid),
        )

    versions = [
        ("RV-X1-APP", "PRJ-X1", 1, "APPROVED", 1, 10101, "RK-X1-APP"),
        ("RV-X1-DFT", "PRJ-X1", 2, "DRAFT", 1, 10101, "RK-X1-DFT"),
        ("RV-X1-INA", "PRJ-X1", 3, "APPROVED", 0, 10101, "RK-X1-INA"),
        ("RV-X2-APP", "PRJ-X2", 1, "APPROVED", 1, 10101, "RK-X2-APP"),
        ("RV-Y1-APP", "PRJ-Y1", 1, "APPROVED", 1, 20202, "RK-Y1-APP"),
    ]
    for vk, pk, nv, st, act, bid, ck in versions:
        adapter.execute(
            "INSERT INTO rab_version (kode, project_kode, nomor_versi, status, is_active, created_by, branch_id) VALUES (?, ?, ?, ?, ?, 1, ?)",
            (vk, pk, nv, st, act, bid),
        )
        fk, kk, ik = f"RF-{vk}", f"RKL-{vk}", f"RI-{vk}"
        adapter.execute("INSERT INTO rab_fase (kode, version_kode, nama, created_by, branch_id) VALUES (?, ?, ?, 1, ?)", (fk, vk, fk, bid))
        adapter.execute("INSERT INTO rab_kelompok (kode, fase_kode, nama, created_by, branch_id) VALUES (?, ?, ?, 1, ?)", (kk, fk, kk, bid))
        adapter.execute("INSERT INTO rab_item (kode, kelompok_kode, uraian, satuan_id, created_by, branch_id) VALUES (?, ?, ?, 1, 1, ?)", (ik, kk, ik, bid))
        adapter.execute(
            "INSERT INTO rab_komponen (kode, item_kode, tipe, uraian, satuan_id, total, created_by, branch_id) VALUES (?, ?, 'JASA', ?, 1, 100000000, 1, ?)",
            (ck, ik, ck, bid),
        )

    conn.commit()

    @contextmanager
    def _mem_db():
        try:
            yield adapter
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    monkeypatch.setattr(po_api, "db", _mem_db)
    monkeypatch.setattr(p_api, "db", _mem_db)

    yield conn, adapter
    conn.close()


def test_validate_rab_komponen_link_helper(wave5c_env):
    _, c = wave5c_env

    # Opsional (None / kosong) -> lolos
    validate_rab_komponen_link(c, None, None, 10101)
    validate_rab_komponen_link(c, "  ", None, 10101)

    # Cocok proyek, cabang, versi APPROVED aktif -> lolos
    validate_rab_komponen_link(c, "RK-X1-APP", "CC-X1", 10101, line_idx=1)

    # Tanpa cost_center -> ValueError
    with pytest.raises(ValueError, match="Pusat Biaya"):
        validate_rab_komponen_link(c, "RK-X1-APP", None, 10101, line_idx=1)

    # Kode tidak ada, proyek lain, cabang lain, DRAFT, nonaktif -> ValueError
    for bad_rk in ("RK-TIDAK-ADA", "RK-X2-APP", "RK-Y1-APP", "RK-X1-DFT", "RK-X1-INA"):
        with pytest.raises(ValueError, match="APPROVED"):
            validate_rab_komponen_link(c, bad_rk, "CC-X1", 10101, line_idx=1)


@pytest.mark.parametrize(
    "rab_kode,header_cc",
    [
        ("RK-TIDAK-ADA", "CC-X1"),
        ("RK-X1-APP", None),
        ("RK-X2-APP", "CC-X1"),
        ("RK-Y1-APP", "CC-X1"),
        ("RK-X1-DFT", "CC-X1"),
        ("RK-X1-INA", "CC-X1"),
    ],
)
def test_po_rejects_invalid_rab_komponen_http_400(wave5c_env, rab_kode, header_cc):
    payload = PurchaseOrderPayload(
        tanggal="2026-10-05",
        vendor_kode="XVND-1",
        cost_center=header_cc,
        lines=[
            PurchaseOrderLineModel(
                keterangan="Jasa Proyek",
                harga=Decimal("100000"),
                qty=1,
                rab_komponen_kode=rab_kode,
            )
        ],
    )
    with pytest.raises(HTTPException) as exc:
        po_api.create_purchase_order(payload, idempotency_key=None, user={"username": "auditor_x"})
    assert exc.value.status_code == 400


def test_po_accepts_valid_approved_rab_komponen(wave5c_env):
    payload = PurchaseOrderPayload(
        tanggal="2026-10-05",
        vendor_kode="XVND-1",
        cost_center="CC-X1",
        lines=[
            PurchaseOrderLineModel(
                keterangan="Jasa Proyek",
                harga=Decimal("250000"),
                qty=2,
                rab_komponen_kode="RK-X1-APP",
            )
        ],
    )
    res = po_api.create_purchase_order(payload, idempotency_key=None, user={"username": "auditor_x"})
    assert res["kode"].startswith("XPO-2610-")


@pytest.mark.parametrize(
    "rab_kode",
    ["RK-TIDAK-ADA", "RK-X2-APP", "RK-Y1-APP", "RK-X1-DFT", "RK-X1-INA"],
)
def test_create_invoice_rejects_invalid_rab_komponen_http_400(wave5c_env, rab_kode):
    body = InvoiceBody(
        no_invoice="",
        tanggal="2026-10-05",
        vendor_kode="XVND-1",
        cost_center="CC-X1",
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("100000"),
                rab_komponen_kode=rab_kode,
            )
        ],
    )
    with pytest.raises(HTTPException) as exc:
        p_api.create_invoice(body, idempotency_key=None, user={"username": "auditor_x"})
    assert exc.value.status_code == 400


def test_create_invoice_rejects_missing_cost_center_with_rab_komponen(wave5c_env):
    body = InvoiceBody(
        no_invoice="",
        tanggal="2026-10-05",
        vendor_kode="XVND-1",
        cost_center=None,
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("100000"),
                rab_komponen_kode="RK-X1-APP",
            )
        ],
    )
    # Catatan: inv_item_kode wajib di create_invoice sehingga validate_placement menangkap
    # cost_center kosong lebih dahulu (422) sebelum loop baris (400).
    with pytest.raises(HTTPException) as exc:
        p_api.create_invoice(body, idempotency_key=None, user={"username": "auditor_x"})
    assert exc.value.status_code in (400, 422)


def test_create_invoice_and_instant_cash_accept_valid_rab_komponen(wave5c_env):
    _, c = wave5c_env
    inv_body = InvoiceBody(
        no_invoice="",
        tanggal="2026-10-05",
        vendor_kode="XVND-1",
        cost_center="CC-X1",
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("100000"),
                rab_komponen_kode="RK-X1-APP",
            )
        ],
    )
    res_inv = p_api.create_invoice(inv_body, idempotency_key=None, user={"username": "auditor_x"})
    assert res_inv["ok"] is True

    c.execute(
        "INSERT INTO bank_statements (index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
        "VALUES ('XBS-OK', 1, '2026-10-05', 'Bayar X', 10000000, 'DB', 90000000, 'STAGING', '2026-10', 10101)"
    )
    ic_body = InstantCashBody(
        no_invoice="",
        tanggal="2026-10-05",
        tanggal_bayar="2026-10-05",
        vendor_kode="XVND-1",
        cost_center="CC-X1",
        payment_method_kode="XTRF",
        ref_bank_index="XBS-OK",
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("100000"),
                rab_komponen_kode="RK-X1-APP",
            )
        ],
    )
    res_ic = p_api.create_instant_cash(ic_body, idempotency_key=None, user={"username": "auditor_x"})
    assert res_ic["ok"] is True


@pytest.mark.parametrize(
    "rab_kode",
    ["RK-TIDAK-ADA", "RK-X2-APP", "RK-Y1-APP", "RK-X1-DFT", "RK-X1-INA"],
)
def test_create_instant_cash_rejects_invalid_rab_komponen_http_400(wave5c_env, rab_kode):
    _, c = wave5c_env
    bs_id = f"XBS-{rab_kode}"
    c.execute(
        "INSERT INTO bank_statements (index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
        "VALUES (?, 1, '2026-10-05', 'Bayar X', 10000000, 'DB', 90000000, 'STAGING', '2026-10', 10101)",
        (bs_id,),
    )
    body = InstantCashBody(
        no_invoice="",
        tanggal="2026-10-05",
        tanggal_bayar="2026-10-05",
        vendor_kode="XVND-1",
        cost_center="CC-X1",
        payment_method_kode="XTRF",
        ref_bank_index=bs_id,
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("100000"),
                rab_komponen_kode=rab_kode,
            )
        ],
    )
    with pytest.raises(HTTPException) as exc:
        p_api.create_instant_cash(body, idempotency_key=None, user={"username": "auditor_x"})
    assert exc.value.status_code == 400


def test_create_instant_cash_rejects_missing_cost_center_with_rab_komponen(wave5c_env):
    _, c = wave5c_env
    c.execute(
        "INSERT INTO bank_statements (index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
        "VALUES ('XBS-NOCC', 1, '2026-10-05', 'Bayar X', 10000000, 'DB', 90000000, 'STAGING', '2026-10', 10101)"
    )
    body = InstantCashBody(
        no_invoice="",
        tanggal="2026-10-05",
        tanggal_bayar="2026-10-05",
        vendor_kode="XVND-1",
        cost_center=None,
        payment_method_kode="XTRF",
        ref_bank_index="XBS-NOCC",
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("100000"),
                rab_komponen_kode="RK-X1-APP",
            )
        ],
    )
    with pytest.raises(HTTPException) as exc:
        p_api.create_instant_cash(body, idempotency_key=None, user={"username": "auditor_x"})
    assert exc.value.status_code in (400, 422)


def test_variance_report_open_po_plus_non_po_invoice_risk(wave5c_env):
    conn, c = wave5c_env
    # PO terbuka Rp 600rb (belum difakturkan) + Faktur Non-PO Rp 500rb -> pagu Rp 1jt -> RISK
    c.execute(
        "INSERT INTO purchase_orders (kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
        "VALUES ('XPO-OPEN-NP', '2026-10-01', 'XVND-1', 'CC-X1', 60000000, 'OUTSTANDING', 10101)"
    )
    c.execute(
        "INSERT INTO purchase_order_lines (header_kode, id, keterangan, harga, qty, rab_komponen_kode) "
        "VALUES ('XPO-OPEN-NP', 1, 'PO Jasa', 60000000, 1, 'RK-X1-APP')"
    )
    c.execute(
        "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, po_kode, branch_id) "
        "VALUES ('XPI-NONPO-1', '2026-10-02', 'XVND-1', 'CC-X1', 50000000, 0, 50000000, 'OUTSTANDING', NULL, 10101)"
    )
    c.execute(
        "INSERT INTO purchase_invoice_lines (header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, rab_komponen_kode, branch_id) "
        "VALUES ('XPI-NONPO-1', 1, 'X-5101', 'CC-X1', 50000000, 0, 'RK-X1-APP', 10101)"
    )
    conn.commit()

    rep = get_variance_report(c, "PRJ-X1", branch_id=10101)
    comp = rep["components"][0]
    assert comp["realisasi_invoice"] == 50_000_000
    assert comp["realisasi_total"] == 50_000_000
    assert comp["komitmen_po"] == 60_000_000
    assert comp["komitmen_sisa_po"] == 60_000_000
    assert comp["eksposur_total"] == 110_000_000
    assert comp["flag"] == "RISK"


def test_variance_report_realization_net_discount_and_tax_absorption_non_pkp_vs_pkp(wave5c_env):
    conn, c = wave5c_env

    # Faktur Non-PKP tanggal 2026-10-05:
    # nominal 500rb, diskon 100rb -> net 400rb (40_000_000 sen)
    # PPN 11% = 44rb (4_400_000 sen) -> diserap Non-PKP
    # PB1 10% = 40rb (4_000_000 sen) -> selalu diserap
    # PPh 23 2% = 8rb (800_000 sen) -> TIDAK diserap sebagai biaya
    # Ekspektasi realisasi Non-PKP = 400rb + 44rb + 40rb = 484rb (48_400_000 sen)
    inv_non_pkp = InvoiceBody(
        no_invoice="XPI-NONPKP-1",
        tanggal="2026-10-05",
        vendor_kode="XVND-1",
        cost_center="CC-X1",
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("500000"),
                nominal_diskon=Decimal("100000"),
                taxes=["X-PPN11", "X-PB1", "X-PPH23"],
                rab_komponen_kode="RK-X1-APP",
            )
        ],
    )
    p_api.create_invoice(inv_non_pkp, idempotency_key=None, user={"username": "auditor_x"})

    rep_non_pkp = get_variance_report(c, "PRJ-X1", branch_id=10101)
    comp = rep_non_pkp["components"][0]
    assert comp["realisasi_invoice"] == 48_400_000
    assert comp["realisasi_total"] == 48_400_000
    assert comp["eksposur_total"] == 48_400_000
    assert comp["flag"] == "OK"

    # Aktifkan PKP mulai 2026-10-10 -> faktur kedua tanggal 2026-10-12 bersifat PKP
    c.execute("UPDATE settings SET value = '1' WHERE key = 'status_pkp'")
    c.execute("UPDATE settings SET value = '2026-10-10' WHERE key = 'pkp_effective_date'")
    conn.commit()

    # Faktur PKP tanggal 2026-10-12:
    # nominal 300rb, diskon 50rb -> net 250rb (25_000_000 sen)
    # PPN 11% = 27.5rb -> kreditabel (TIDAK masuk biaya realisasi RAB)
    # PB1 10% = 25rb (2_500_000 sen) -> tetap diserap
    # Ekspektasi tambahan = 250rb + 25rb = 275rb (27_500_000 sen)
    # Total kumulatif = 48_400_000 + 27_500_000 = 75_900_000 sen
    inv_pkp = InvoiceBody(
        no_invoice="XPI-PKP-2",
        tanggal="2026-10-12",
        vendor_kode="XVND-1",
        cost_center="CC-X1",
        lines=[
            InvoiceLineBody(
                inv_item_kode="XITM-JASA",
                qty=1,
                nominal=Decimal("300000"),
                nominal_diskon=Decimal("50000"),
                taxes=["X-PPN11", "X-PB1"],
                rab_komponen_kode="RK-X1-APP",
            )
        ],
    )
    p_api.create_invoice(inv_pkp, idempotency_key=None, user={"username": "auditor_x"})

    rep_pkp = get_variance_report(c, "PRJ-X1", branch_id=10101)
    comp2 = rep_pkp["components"][0]
    assert comp2["realisasi_invoice"] == 75_900_000
    assert rep_pkp["total"]["realisasi_invoice"] == 75_900_000


def test_variance_report_combined_exposure_risk_partial_closed_and_over(wave5c_env):
    conn, c = wave5c_env

    # Pagu RK-X1-APP = 100_000_000 sen (Rp 1jt)
    # 1) PO terbuka Rp 600rb (60_000_000 sen), belum difakturkan
    c.execute(
        "INSERT INTO purchase_orders (kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
        "VALUES ('XPO-OPEN-1', '2026-10-01', 'XVND-1', 'CC-X1', 60000000, 'OUTSTANDING', 10101)"
    )
    c.execute(
        "INSERT INTO purchase_order_lines (header_kode, id, keterangan, harga, qty, rab_komponen_kode) "
        "VALUES ('XPO-OPEN-1', 1, 'PO Terbuka', 60000000, 1, 'RK-X1-APP')"
    )

    # 2) Realisasi kas kecil (SPJ PERTANGGUNGJAWABAN LUNAS) Rp 500rb (50_000_000 sen)
    c.execute(
        "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, nominal, keterangan, cost_center, status, is_void, is_active, branch_id) "
        "VALUES ('XPC-OUT-1', '2026-10-02', 'KELUAR', 'XEMP-1', 50000000, 'Kas Keluar', 'CC-X1', 'LUNAS', 0, 1, 10101)"
    )
    c.execute(
        "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, nominal, keterangan, cost_center, status, is_void, is_active, branch_id) "
        "VALUES ('XPC-PTJ-1', '2026-10-03', 'PERTANGGUNGJAWABAN', 'XEMP-1', 50000000, 'SPJ Lunas', 'CC-X1', 'LUNAS', 0, 1, 10101)"
    )
    c.execute(
        "INSERT INTO petty_cash_lines (petty_cash_index_id, id, tanggal_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, link_02) "
        "VALUES ('XPC-OUT-1', 1, '2026-10-03', 'Nota Proyek', 50000000, 'X-5101', 'CC-X1', 'RK-X1-APP', 'XPC-PTJ-1')"
    )
    conn.commit()

    rep_risk = get_variance_report(c, "PRJ-X1", branch_id=10101)
    comp = rep_risk["components"][0]
    assert comp["realisasi_petty_cash"] == 50_000_000
    assert comp["realisasi_total"] == 50_000_000
    assert comp["komitmen_po"] == 60_000_000
    assert comp["komitmen_sisa_po"] == 60_000_000
    assert comp["eksposur_total"] == 110_000_000
    assert comp["flag"] == "RISK"
    assert rep_risk["total"]["komitmen_sisa_po"] == 60_000_000
    assert rep_risk["total"]["eksposur_total"] == 110_000_000

    # 3) Faktur PO-OPEN-1 sebesar Rp 400rb -> PO menjadi PARTIAL:
    #    komitmen_sisa_po = 600rb - 400rb = 200rb; realisasi_total = 500rb + 400rb = 900rb;
    #    eksposur_total = 900rb + 200rb = 1.1jt -> masih RISK (tanpa double-counting 400rb!)
    c.execute("UPDATE purchase_orders SET status = 'PARTIAL' WHERE kode = 'XPO-OPEN-1'")
    c.execute(
        "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, po_kode, branch_id) "
        "VALUES ('XPI-PO-1', '2026-10-04', 'XVND-1', 'CC-X1', 40000000, 0, 40000000, 'OUTSTANDING', 'XPO-OPEN-1', 10101)"
    )
    c.execute(
        "INSERT INTO purchase_invoice_lines (header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, rab_komponen_kode, branch_id) "
        "VALUES ('XPI-PO-1', 1, 'X-5101', 'CC-X1', 40000000, 0, 'RK-X1-APP', 10101)"
    )
    conn.commit()

    rep_partial = get_variance_report(c, "PRJ-X1", branch_id=10101)
    comp_p = rep_partial["components"][0]
    assert comp_p["komitmen_po"] == 60_000_000
    assert comp_p["komitmen_sisa_po"] == 20_000_000
    assert comp_p["realisasi_invoice"] == 40_000_000
    assert comp_p["realisasi_total"] == 90_000_000
    assert comp_p["eksposur_total"] == 110_000_000
    assert comp_p["flag"] == "RISK"

    # 4) PO ditutup (CLOSED) setelah termin kedua Rp 200rb:
    #    komitmen_sisa_po wajib 0 (tidak dihitung ganda), realisasi_total = 1.1jt -> OVER
    c.execute("UPDATE purchase_orders SET status = 'CLOSED' WHERE kode = 'XPO-OPEN-1'")
    c.execute(
        "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, po_kode, branch_id) "
        "VALUES ('XPI-PO-2', '2026-10-05', 'XVND-1', 'CC-X1', 20000000, 0, 20000000, 'OUTSTANDING', 'XPO-OPEN-1', 10101)"
    )
    c.execute(
        "INSERT INTO purchase_invoice_lines (header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, rab_komponen_kode, branch_id) "
        "VALUES ('XPI-PO-2', 1, 'X-5101', 'CC-X1', 20000000, 0, 'RK-X1-APP', 10101)"
    )
    conn.commit()

    rep_closed = get_variance_report(c, "PRJ-X1", branch_id=10101)
    comp_c = rep_closed["components"][0]
    assert comp_c["komitmen_sisa_po"] == 0
    assert comp_c["realisasi_invoice"] == 60_000_000
    assert comp_c["realisasi_total"] == 110_000_000
    assert comp_c["eksposur_total"] == 110_000_000
    assert comp_c["flag"] == "OVER"


def test_rab_realization_endpoint_branch_isolation(wave5c_env):
    # Cabang aktif 10101: PRJ-X1 berhasil, PRJ-Y1 (cabang 20202) ditolak HTTP 404
    rep_ok = po_api.get_rab_realization_report("PRJ-X1")
    assert rep_ok["project_kode"] == "PRJ-X1"

    with pytest.raises(HTTPException) as exc:
        po_api.get_rab_realization_report("PRJ-Y1")
    assert exc.value.status_code == 404
