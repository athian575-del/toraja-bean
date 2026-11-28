import sqlite3
from decimal import Decimal
import pytest

from core import db_adapter
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.purchase_order_models import PurchaseOrderPayload, PurchaseOrderLineModel
from routes.purchase_order_api import (
    create_purchase_order,
    update_purchase_order,
    post_purchase_order,
    void_purchase_order,
    list_purchase_orders,
    preview_po_pdf,
    print_po_pdf,
    _po_voucher_context,
    get_rab_realization_report,
)
from routes.purchase_api import (
    InvoiceBody,
    InvoiceLineBody,
    create_invoice,
    void_purchase_invoice,
)
from core.po_match_service import (
    PO_MATCHABLE_STATUSES,
    validate_po_link,
    get_po_consumption,
    sync_po_status,
    get_variance_report,
)


SYN_BRANCH_ID = 71001
SYN_OTHER_BRANCH_ID = 72002
SYN_DATE = "2026-11-25"
SYN_USER = {"username": "tester_w3b", "role": "admin"}


def _build_empty_ddl_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = db_adapter._SQLiteAdapter(conn)
    _create_database(adapter)

    # Branches sintetik
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (SYN_BRANCH_ID, "BR-SYN-01", "Cabang Sintetik Alpha", "Jl. Uji No. 1", "021-90001"),
    )
    conn.execute(
        "INSERT INTO branches(branch_id, kode, nama, alamat, telp, is_active) VALUES (?, ?, ?, ?, ?, 1)",
        (SYN_OTHER_BRANCH_ID, "BR-SYN-02", "Cabang Sintetik Beta", "Jl. Uji No. 2", "021-90002"),
    )

    # Settings sintetik
    settings_rows = [
        ("current_branch_id", str(SYN_BRANCH_ID)),
        ("head_branch_id", str(SYN_BRANCH_ID)),
        ("inv_enabled", "1"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2026-01-01"),
        ("npwp_vendor_required", "0"),
        ("akun_hutang", "COA-AP-SYN"),
        ("akun_ppn_masukan", "COA-PPN-IN-SYN"),
    ]
    conn.executemany("INSERT INTO settings(key, value) VALUES (?, ?)", settings_rows)

    # Users sintetik (diperlukan FK rab_project / rab_* created_by INTEGER)
    conn.execute(
        "INSERT INTO users(id, username, nama, role, is_active, branch_id) VALUES (1, ?, ?, 'admin', 1, ?)",
        ("tester_w3b", "Tester Wave 3B", SYN_BRANCH_ID),
    )

    # Period lock OPEN untuk bulan uji
    conn.execute(
        "INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'OPEN')",
        (SYN_DATE[:7], SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'OPEN')",
        (SYN_DATE[:7], SYN_OTHER_BRANCH_ID),
    )

    # Numbering rules non-konvensional (bukan prefix bawaan pabrik)
    numbering_rows = [
        ("purchase_order", "PO Sintetik", "POX", 4, "monthly", "purchase_orders", "kode", 0, "", 1),
        ("purchase_invoice", "Faktur Sintetik", "PIN", 4, "monthly", "purchase_invoices", "kode", 0, "", 1),
        ("inv_movement", "Mutasi Sintetik", "MVX", 5, "monthly", "inv_movements", "kode", 0, "", 1),
    ]
    conn.executemany(
        """INSERT INTO numbering_rules
           (entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        numbering_rows,
    )

    # COA categories & COA sintetik
    coa_cats = [
        (1, "CAT-AST", "Aset Lancar Sintetik", "D", "BS", 1, SYN_BRANCH_ID),
        (2, "CAT-LIA", "Liabilitas Sintetik", "K", "BS", 2, SYN_BRANCH_ID),
        (3, "CAT-EXP", "Beban Sintetik", "D", "PL", 3, SYN_BRANCH_ID),
    ]
    conn.executemany(
        "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, branch_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        coa_cats,
    )
    coas = [
        ("COA-AP-SYN", "Hutang Usaha Sintetik", 2, 1, 1, SYN_BRANCH_ID),
        ("COA-PPN-IN-SYN", "PPN Masukan Sintetik", 1, 1, 1, SYN_BRANCH_ID),
        ("COA-INV-SYN", "Persediaan Sintetik", 1, 1, 1, SYN_BRANCH_ID),
        ("COA-HPP-SYN", "HPP Material Sintetik", 3, 1, 1, SYN_BRANCH_ID),
    ]
    conn.executemany(
        "INSERT INTO coa(kode, nama, category_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, ?, ?, ?)",
        coas,
    )

    # Vendors sintetik
    conn.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES (?, ?, 1, 1, ?)",
        ("VND-SYN-A", "Pemasok Sintetik Alpha", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO vendors(kode, nama, is_pkp, is_active, branch_id) VALUES (?, ?, 1, 1, ?)",
        ("VND-SYN-B", "Pemasok Sintetik Beta", SYN_BRANCH_ID),
    )

    # Cost center sintetik
    conn.execute(
        "INSERT INTO cost_centers(kode, nama, status, is_active, branch_id) VALUES (?, ?, 'Aktif', 1, ?)",
        ("CC-SYN-01", "Proyek Sintetik Satu", SYN_BRANCH_ID),
    )

    # Inventory category, location, items sintetik
    conn.execute(
        "INSERT INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, is_active, branch_id) VALUES (?, ?, ?, ?, 1, ?)",
        ("ICAT-SYN", "Kategori Material Uji", "COA-INV-SYN", "COA-HPP-SYN", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_UTAMA', 1, ?)",
        ("LOC-SYN-1", "Gudang Sintetik 1", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_locations(kode, nama, jenis_lokasi, is_active, branch_id) VALUES (?, ?, 'GUDANG_UTAMA', 1, ?)",
        ("LOC-SYN-2", "Gudang Sintetik 2", SYN_OTHER_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'UNIT', 1, ?)",
        ("ITM-SYN-A", "Material Uji Alpha", "ICAT-SYN", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'FISIK', ?, 'UNIT', 1, ?)",
        ("ITM-SYN-B", "Material Uji Beta", "ICAT-SYN", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) VALUES (?, ?, 'JASA', ?, 'LS', 1, ?)",
        ("ITM-SYN-JASA", "Jasa Uji Gamma", "ICAT-SYN", SYN_BRANCH_ID),
    )

    # Tax jenis & tax rate PPN 11% sintetik
    conn.execute(
        "INSERT INTO tax_jenis(kode, label, requires_pkp, is_active, default_coa_kode) VALUES ('PPN', 'PPN Masukan', 1, 1, 'COA-PPN-IN-SYN')"
    )
    conn.execute(
        "INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, coa_kode, berlaku_mulai, is_active, branch_id) VALUES (?, ?, 'PPN', 1100, 'COA-PPN-IN-SYN', '2025-01-01', 1, ?)",
        ("TAX-PPN-11", "PPN 11% Sintetik", SYN_BRANCH_ID),
    )

    # RAB APPROVED sintetik untuk pengujian get_variance_report
    conn.execute(
        "INSERT INTO rab_satuan(id, kode, nama, is_active, created_by, branch_id) VALUES (1, 'UNIT', 'Unit', 1, 1, ?)",
        (SYN_BRANCH_ID,),
    )
    conn.execute(
        "INSERT INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) VALUES (?, ?, ?, 'ACTIVE', 1, ?)",
        ("PRJ-SYN-01", "Proyek RAB Sintetik", "CC-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_version(kode, project_kode, nomor_versi, label, status, total_rab, created_by, is_active, branch_id) VALUES (?, ?, 1, 'V1', 'APPROVED', 100000000, 1, 1, ?)",
        ("RV-SYN-01", "PRJ-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_fase(kode, version_kode, nama, urutan, subtotal, created_by, branch_id) VALUES (?, ?, 'Fase Uji', 1, 100000000, 1, ?)",
        ("RF-SYN-01", "RV-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_kelompok(kode, fase_kode, nama, urutan, subtotal, created_by, is_active, branch_id) VALUES (?, ?, 'Kelompok Uji', 1, 100000000, 1, 1, ?)",
        ("RKEL-SYN-01", "RF-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_item(kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, mode_biaya, total_harga, created_by, branch_id) VALUES (?, ?, 'Pekerjaan Uji', 1, 1, 100000000, 'BAHAN', 100000000, 1, ?)",
        ("RBIT-SYN-01", "RKEL-SYN-01", SYN_BRANCH_ID),
    )
    conn.execute(
        "INSERT INTO rab_komponen(kode, item_kode, tipe, uraian, inv_item_kode, satuan_id, koefisien, harga_satuan, total, created_by, branch_id) VALUES (?, ?, 'BAHAN', 'Komponen Bahan Uji', 'ITM-SYN-A', 1, 1, 100000000, 100000000, 1, ?)",
        ("RKOMP-SYN-01", "RBIT-SYN-01", SYN_BRANCH_ID),
    )

    conn.commit()
    conn.close()


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3b_isolated.db"
    _build_empty_ddl_db(str(db_file))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    db_adapter.invalidate_schema_cache()
    yield str(db_file)
    db_adapter.invalidate_schema_cache()


def _create_po(lines, vendor_kode="VND-SYN-A", cost_center=None):
    payload = PurchaseOrderPayload(
        tanggal=SYN_DATE,
        tanggal_jatuh=SYN_DATE,
        vendor_kode=vendor_kode,
        cost_center=cost_center,
        keterangan="PO Uji Wave 3B",
        lines=lines,
    )
    res = create_purchase_order(payload=payload, idempotency_key=None, user=SYN_USER)
    return res["kode"]


def _create_inv(po_kode, lines, no_invoice="", vendor_kode="VND-SYN-A", cost_center=None, location_kode="LOC-SYN-1"):
    body = InvoiceBody(
        no_invoice=no_invoice,
        tanggal=SYN_DATE,
        tanggal_jatuh=SYN_DATE,
        vendor_kode=vendor_kode,
        cost_center=cost_center,
        location_kode=location_kode,
        po_kode=po_kode,
        keterangan="Faktur Uji Wave 3B",
        lines=lines,
    )
    return create_invoice(b=body, idempotency_key=None, user=SYN_USER)


# 1. P2P-02A-01: Preview & Print PDF PO untuk seluruh status (DRAFT, OUTSTANDING, PARTIAL, CLOSED, VOID)
def test_p2p_02a_01_preview_and_print_po_pdf_all_statuses(isolated_db):
    po_kode = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material A",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=10.0,
            satuan="UNIT",
        )
    ])

    # DRAFT: preview & print
    prev_draft = preview_po_pdf(po_kode)
    assert prev_draft.status_code == 200
    assert prev_draft.body.startswith(b"%PDF")

    with db_adapter.db() as c:
        cnt_before = c.execute("SELECT print_count FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert cnt_before == 0

    prt_draft = print_po_pdf(po_kode, user=SYN_USER)
    assert prt_draft.status_code == 200
    assert prt_draft.body.startswith(b"%PDF")

    with db_adapter.db() as c:
        cnt_after_1 = c.execute("SELECT print_count FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert cnt_after_1 == 1

    # OUTSTANDING
    post_purchase_order(po_kode, user=SYN_USER)
    prev_out = preview_po_pdf(po_kode)
    assert prev_out.body.startswith(b"%PDF")
    prt_out = print_po_pdf(po_kode, user=SYN_USER)
    assert prt_out.body.startswith(b"%PDF")

    # PARTIAL (faktur 4 unit)
    _create_inv(po_kode, [
        InvoiceLineBody(
            nominal=Decimal("400000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=4.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_partial = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert st_partial == "PARTIAL"
    assert preview_po_pdf(po_kode).body.startswith(b"%PDF")
    assert print_po_pdf(po_kode, user=SYN_USER).body.startswith(b"%PDF")

    # CLOSED (faktur sisa 6 unit)
    _create_inv(po_kode, [
        InvoiceLineBody(
            nominal=Decimal("600000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=6.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_closed = c.execute("SELECT status, print_count FROM purchase_orders WHERE kode=?", (po_kode,)).fetchone()
    assert st_closed["status"] == "CLOSED"
    assert preview_po_pdf(po_kode).body.startswith(b"%PDF")
    assert print_po_pdf(po_kode, user=SYN_USER).body.startswith(b"%PDF")

    with db_adapter.db() as c:
        final_cnt = c.execute("SELECT print_count FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
        log_cnt = c.execute("SELECT COUNT(*) FROM document_print_log WHERE document_kode=?", (po_kode,)).scalar()
    assert final_cnt == 4
    assert log_cnt == 4

    # VOID
    po_void = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material Void",
            harga=Decimal("50000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    post_purchase_order(po_void, user=SYN_USER)
    void_purchase_order(po_void, user=SYN_USER)
    assert preview_po_pdf(po_void).body.startswith(b"%PDF")
    assert print_po_pdf(po_void, user=SYN_USER).body.startswith(b"%PDF")


# 2. P2P-02A-03: Status OUTSTANDING vs OPEN setelah void invoice & filter list_purchase_orders
def test_p2p_02a_03_sync_po_status_and_filter_outstanding_after_void(isolated_db):
    po_kode = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material Siklus",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=5.0,
            satuan="UNIT",
        )
    ])
    post_purchase_order(po_kode, user=SYN_USER)

    inv_res = _create_inv(po_kode, [
        InvoiceLineBody(
            nominal=Decimal("200000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=2.0,
            satuan="UNIT",
        )
    ])
    inv_kode = inv_res["kode"]

    with db_adapter.db() as c:
        assert c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar() == "PARTIAL"

    void_purchase_invoice(inv_kode, user=SYN_USER)

    with db_adapter.db() as c:
        st_after_void = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert st_after_void == "OUTSTANDING"

    outstanding_list = list_purchase_orders(status="OUTSTANDING")
    assert any(r["kode"] == po_kode for r in outstanding_list)

    # Kompatibilitas data legacy berstatus 'OPEN'
    assert "OPEN" in PO_MATCHABLE_STATUSES
    legacy_po = _create_po([
        PurchaseOrderLineModel(
            keterangan="Legacy OPEN",
            harga=Decimal("50000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        c.execute("UPDATE purchase_orders SET status='OPEN' WHERE kode=?", (legacy_po,))
        po_dict = validate_po_link(c, legacy_po, SYN_BRANCH_ID)
        assert po_dict["status"] == "OPEN"

    outstanding_with_legacy = list_purchase_orders(status="OUTSTANDING")
    assert any(r["kode"] == legacy_po for r in outstanding_with_legacy)


# 3. P2P-02A-05: Matching PO vs DPP (total_before_tax), konsistensi item qty, dan isolasi cabang
def test_p2p_02a_05_matching_po_vs_dpp_and_branch_isolation(isolated_db):
    # A. Jebakan PPN 11%: DPP = 950.000 < PO 1.000.000, tapi gross + PPN = 1.054.500 >= 1.000.000
    po_ppn = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material PPN",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=10.0,
            satuan="UNIT",
        )
    ])
    post_purchase_order(po_ppn, user=SYN_USER)

    _create_inv(po_ppn, [
        InvoiceLineBody(
            nominal=Decimal("950000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=9.5,
            satuan="UNIT",
            taxes=["TAX-PPN-11"],
        )
    ])
    with db_adapter.db() as c:
        cons = get_po_consumption(c, po_ppn)
        st = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_ppn,)).scalar()
    assert cons["total_po"] == 100_000_000
    assert cons["total_ditagih"] == 95_000_000  # DPP murni, bukan 105.450.000
    assert st == "PARTIAL"

    # B. Multi-item PO: Item A ditagih 2x harga (DPP = total PO), Item B belum ditagih -> tetap PARTIAL
    po_multi = _create_po([
        PurchaseOrderLineModel(
            keterangan="Item A",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        ),
        PurchaseOrderLineModel(
            keterangan="Item B",
            harga=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-B",
            qty=1.0,
            satuan="UNIT",
        ),
    ])
    post_purchase_order(po_multi, user=SYN_USER)
    _create_inv(po_multi, [
        InvoiceLineBody(
            nominal=Decimal("200000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_multi = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_multi,)).scalar()
    assert st_multi == "PARTIAL"

    # Setelah Item B ditagih -> baru CLOSED
    _create_inv(po_multi, [
        InvoiceLineBody(
            nominal=Decimal("100000.00"),
            inv_item_kode="ITM-SYN-B",
            qty=1.0,
            satuan="UNIT",
        )
    ])
    with db_adapter.db() as c:
        st_multi_done = c.execute("SELECT status FROM purchase_orders WHERE kode=?", (po_multi,)).scalar()
    assert st_multi_done == "CLOSED"

    # C. PO Non-item (tanpa inv_item_kode) ber-PPN: DPP 950.000 < 1.000.000, gross 1.054.500 >= 1.000.000 -> PARTIAL
    po_nonitem = _create_po([
        PurchaseOrderLineModel(
            keterangan="Jasa Non-Item",
            harga=Decimal("1000000.00"),
            inv_item_kode=None,
            qty=1.0,
            satuan="LS",
        )
    ])
    post_purchase_order(po_nonitem, user=SYN_USER)
    with db_adapter.db() as c:
        c.execute(
            """INSERT INTO purchase_invoices
               (kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, po_kode, is_active, branch_id)
               VALUES (?, ?, 'VND-SYN-A', 95000000, 10450000, 105450000, 'OUTSTANDING', ?, 1, ?)""",
            ("PIN-SYN-NONITEM-1", SYN_DATE, po_nonitem, SYN_BRANCH_ID),
        )
        new_st = sync_po_status(c, po_nonitem)
    assert new_st == "PARTIAL"

    # D. Isolasi branch_id di get_po_consumption: faktur cabang lain tidak boleh masuk konsumsi PO ini
    with db_adapter.db() as c:
        c.execute(
            """INSERT INTO purchase_invoices
               (kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, po_kode, is_active, branch_id)
               VALUES (?, ?, 'VND-SYN-A', 5000000, 0, 5000000, 'OUTSTANDING', ?, 1, ?)""",
            ("PIN-OTHER-BR-1", SYN_DATE, po_ppn, SYN_OTHER_BRANCH_ID),
        )
        c.execute(
            """INSERT INTO purchase_invoice_lines
               (header_kode, id, coa_kode, nominal, inv_item_kode, qty, satuan, branch_id)
               VALUES (?, 1, 'COA-HPP-SYN', 5000000, 'ITM-SYN-A', 0.5, 'UNIT', ?)""",
            ("PIN-OTHER-BR-1", SYN_OTHER_BRANCH_ID),
        )
        cons_after = get_po_consumption(c, po_ppn)
    assert cons_after["total_ditagih"] == 95_000_000
    assert cons_after["items"]["ITM-SYN-A"]["qty_ditagih"] == pytest.approx(9.5)


# 4. P2P-02A-06: Presisi Decimal ROUND_HALF_UP identik di PO, PDF context, consumption, & variance report
def test_p2p_02a_06_decimal_round_half_up_precision(isolated_db):
    # Kasus 1: harga = 333.31 (33331 sen) * qty 1.5 = 49996.5 -> ROUND_HALF_UP = 49997 (float round() = 49996!)
    # Kasus 2: harga = 333.33 (33333 sen) * qty 1.5 = 49999.5 -> ROUND_HALF_UP = 50000 (int truncation = 49999!)
    # Total eksak per baris = 49997 + 50000 = 99997 sen
    po_kode = _create_po(
        [
            PurchaseOrderLineModel(
                keterangan="Baris Half-Even Trap",
                harga=Decimal("333.31"),
                inv_item_kode="ITM-SYN-A",
                qty=1.5,
                satuan="UNIT",
                cost_center="CC-SYN-01",
                rab_komponen_kode="RKOMP-SYN-01",
            ),
            PurchaseOrderLineModel(
                keterangan="Baris Truncation Trap",
                harga=Decimal("333.33"),
                inv_item_kode="ITM-SYN-B",
                qty=1.5,
                satuan="UNIT",
                cost_center="CC-SYN-01",
                rab_komponen_kode="RKOMP-SYN-01",
            ),
        ],
        cost_center="CC-SYN-01",
    )

    # Uji juga update_purchase_order pada kasus qty pecahan 3.333 * 100.05 (10005 sen * 3.333 = 33346.665 -> 33347)
    # lalu kembalikan ke pasangan uji 49997 + 50000 = 99997
    update_purchase_order(
        po_kode,
        PurchaseOrderPayload(
            tanggal=SYN_DATE,
            tanggal_jatuh=SYN_DATE,
            vendor_kode="VND-SYN-A",
            cost_center="CC-SYN-01",
            lines=[
                PurchaseOrderLineModel(
                    keterangan="Pecahan 3.333",
                    harga=Decimal("100.05"),
                    inv_item_kode="ITM-SYN-A",
                    qty=3.333,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                )
            ],
        ),
        user=SYN_USER,
    )
    with db_adapter.db() as c:
        upd_tot = c.execute("SELECT total FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
    assert upd_tot == 33347

    # Kembalikan ke dua baris jebakan .5 sen untuk cek seluruh 4 titik secara serempak
    update_purchase_order(
        po_kode,
        PurchaseOrderPayload(
            tanggal=SYN_DATE,
            tanggal_jatuh=SYN_DATE,
            vendor_kode="VND-SYN-A",
            cost_center="CC-SYN-01",
            lines=[
                PurchaseOrderLineModel(
                    keterangan="Baris Half-Even Trap",
                    harga=Decimal("333.31"),
                    inv_item_kode="ITM-SYN-A",
                    qty=1.5,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                ),
                PurchaseOrderLineModel(
                    keterangan="Baris Truncation Trap",
                    harga=Decimal("333.33"),
                    inv_item_kode="ITM-SYN-B",
                    qty=1.5,
                    satuan="UNIT",
                    cost_center="CC-SYN-01",
                    rab_komponen_kode="RKOMP-SYN-01",
                ),
            ],
        ),
        user=SYN_USER,
    )
    post_purchase_order(po_kode, user=SYN_USER)

    with db_adapter.db() as c:
        po_total = c.execute("SELECT total FROM purchase_orders WHERE kode=?", (po_kode,)).scalar()
        ctx = _po_voucher_context(c, SYN_BRANCH_ID, po_kode)
        cons = get_po_consumption(c, po_kode)
        var = get_variance_report(c, "PRJ-SYN-01")

    assert po_total == 99997
    assert ctx["rows"][0]["total"] == 49997
    assert ctx["rows"][1]["total"] == 50000
    assert ctx["total_sen"] == 99997
    assert cons["items"]["ITM-SYN-A"]["nilai_po"] == 49997
    assert cons["items"]["ITM-SYN-B"]["nilai_po"] == 50000
    assert cons["total_po"] == 99997
    assert var["components"][0]["komitmen_po"] == 99997


# 5. P2P-02A-08: Guard vendor_kode pada validate_po_link (fail-closed + kompatibel mundur)
def test_p2p_02a_08_validate_po_link_vendor_guard(isolated_db):
    po_kode = _create_po([
        PurchaseOrderLineModel(
            keterangan="Material Vendor A",
            harga=Decimal("75000.00"),
            inv_item_kode="ITM-SYN-A",
            qty=2.0,
            satuan="UNIT",
        )
    ], vendor_kode="VND-SYN-A")
    post_purchase_order(po_kode, user=SYN_USER)

    with db_adapter.db() as c:
        # Pemanggil lama tanpa argumen vendor_kode tetap kompatibel mundur
        po_compat = validate_po_link(c, po_kode, SYN_BRANCH_ID)
        assert po_compat["kode"] == po_kode
        assert po_compat["vendor_kode"] == "VND-SYN-A"

        # Vendor cocok -> lolos
        po_match = validate_po_link(c, po_kode, SYN_BRANCH_ID, vendor_kode="VND-SYN-A")
        assert po_match["kode"] == po_kode

        # Vendor berbeda -> wajib ditolak ValueError (fail-closed)
        with pytest.raises(ValueError, match="vendor"):
            validate_po_link(c, po_kode, SYN_BRANCH_ID, vendor_kode="VND-SYN-B")
