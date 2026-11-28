import asyncio
import io
import shutil
import sqlite3
from decimal import Decimal

import openpyxl
import pytest
from starlette.datastructures import Headers, UploadFile

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.po_match_service import get_variance_report
from core.settings_hygiene import apply_settings_hygiene, audit_settings_hygiene
from migrations.runner import _create_database, _seed_data
from payroll.repositories.payroll_payment_repo import PayrollPaymentRepository
from routes.contractor_billing_api import get_project_billing_context
from routes.import_routes import import_karyawan, import_tukang
from routes.petty_cash_api import (
    PettyCashLineModel,
    PettyCashPertjwbBody,
    cascade_void_petty_cash,
    pertanggungjawaban,
)
from routes.purchase_api import (
    InvoiceBody,
    InvoiceLineBody,
    PaymentAllocation,
    PaymentOutBody,
    create_invoice,
    create_payment_out,
)


TEST_USER = {"username": "auditor_t12", "role": "admin"}
XLSX_CT = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _make_xlsx_upload(headers: list[str], rows_data: list[list], filename: str = "test.xlsx") -> UploadFile:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for row_vals in rows_data:
        ws.append(row_vals)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return UploadFile(
        file=buf,
        filename=filename,
        headers=Headers({"content-type": XLSX_CT}),
    )


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10001, 'PST', 'Kantor Pusat Test', 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10002, 'CBG', 'Cabang Test', 1)"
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
        ("1101", "Kas Kecil Operasional", cat_ids["ASSET"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1102", "Kas Utama Pusat", cat_ids["ASSET"], "ROLE_CASH_PHYSICAL"),
        ("1110", "Bank Operasional", cat_ids["ASSET"], "ROLE_BANK_ACCOUNT"),
        ("1120", "Piutang Usaha", cat_ids["ASSET"], "ROLE_RECEIVABLE_TRADE"),
        ("1125", "Piutang Retensi", cat_ids["ASSET"], "ROLE_RECEIVABLE_RETENTION"),
        ("2101", "Hutang Dagang", cat_ids["LIABILITY"], "ROLE_PAYABLE_TRADE"),
        ("2105", "Uang Muka Pelanggan", cat_ids["LIABILITY"], "ROLE_CUSTOMER_DP"),
        ("4101", "Pendapatan Proyek Konstruksi", cat_ids["REVENUE"], "ROLE_REVENUE_MAIN"),
        ("5101", "HPP Jasa Proyek", cat_ids["COGS"], "ROLE_COGS"),
        ("6103", "Beban Operasional Lapangan", cat_ids["EXPENSE"], "ROLE_EXPENSE_OPERATIONAL"),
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
        "status_pkp": "0",
        "status_pemotong_pph21": "0",
        "inv_enabled": "0",
        "npwp_vendor_required": "0",
        "npwp_customer_required": "0",
        "akun_kas_kecil": "1101",
        "akun_kas": "1102",
        "akun_piutang": "1120",
        "akun_piutang_retensi": "1125",
        "akun_hutang": "2101",
        "akun_uang_muka_customer": "2105",
        "akun_pendapatan_proyek": "4101",
        "akun_pendapatan_utama": "4101",
        "inv_coa_hpp": "5101",
        "ppn_rate": "11",
    }
    for k, v in settings_updates.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'PST' WHERE is_active = 1")

    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-01', 'Bank Test Pusat', '111222333', 'PT Test', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-02', 'Bank Test Cabang', '444555666', 'PT Test Cabang', '1110', 1, 10002)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, npwp, is_active, branch_id) "
        "VALUES ('CUST-T12', 'Klien Proyek Test', '0123456789012345', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, npwp, is_pkp, is_active, branch_id) "
        "VALUES ('VND-T12', 'Vendor Jasa Test', '0123456789012345', 0, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, nilai_kontrak, customer_kode, anchor_1, branch_id) "
        "VALUES ('CC-T12', 'Proyek Test T12', 'Aktif', 1, 10000000000, 'CUST-T12', '4101', 10001)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_hpp_kode, is_active, branch_id) "
        "VALUES ('CAT-JASA', 'Jasa Proyek', '5101', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
        "VALUES ('ITM-JASA-01', 'Jasa Pekerjaan Sipil', 'JASA', 'CAT-JASA', 'LS', 1, 10001)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, jenis_pegawai, status_ptkp, status, is_active, branch_id) "
        "VALUES ('EMP-PC-T12', 'Pemegang Kas Kecil Test', 'Admin', 'Tetap', NULL, 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO petty_cash(index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, keterangan, status, is_void, is_active, branch_id) "
        "VALUES ('PC-OUT-T12-1', '2026-11-01', 'KELUAR', 'EMP-PC-T12', 'EMP', 500000000, 'Kas Kecil Pusat', 'OUTSTANDING', 0, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO petty_cash(index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, keterangan, status, is_void, is_active, branch_id) "
        "VALUES ('PC-OUT-T12-2', '2026-11-01', 'KELUAR', 'EMP-PC-T12', 'EMP', 500000000, 'Kas Kecil Cabang Lain', 'OUTSTANDING', 0, 1, 10002)"
    )

    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups(id, kode, nama, is_active, branch_id) "
        "VALUES (1, 'GRP-T12-A', 'Tim Sipil A', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups(id, kode, nama, is_active, branch_id) "
        "VALUES (2, 'GRP-T12-B', 'Tim Sipil B', 1, 10001)"
    )

    satuan_id = adapter.execute("SELECT id FROM rab_satuan LIMIT 1").fetchone()["id"]
    adapter.execute(
        "INSERT OR IGNORE INTO rab_project(kode, nama_proyek, cost_center, status, created_by, branch_id) "
        "VALUES ('PRJ-RAB-T12', 'Proyek RAB T12', 'CC-T12', 'ACTIVE', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_version(kode, project_kode, nomor_versi, label, status, is_active, created_by, branch_id) "
        "VALUES ('VER-T12-APP', 'PRJ-RAB-T12', 1, 'V1 Approved', 'APPROVED', 1, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_fase(kode, version_kode, nama, urutan, created_by, branch_id) "
        "VALUES ('FASE-T12', 'VER-T12-APP', 'Struktur', 1, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_kelompok(kode, fase_kode, nama, urutan, is_active, created_by, branch_id) "
        "VALUES ('KEL-T12', 'FASE-T12', 'Pekerjaan Pondasi', 1, 1, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_item(kode, kelompok_kode, uraian, satuan_id, volume, harga_satuan, total_harga, created_by, branch_id) "
        "VALUES ('ITEM-T12', 'KEL-T12', 'Galian & Cor', ?, 1, 100000000, 100000000, 1, 10001)",
        (satuan_id,),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO rab_komponen(kode, item_kode, tipe, uraian, satuan_id, koefisien, harga_satuan, total, created_by, branch_id) "
        "VALUES ('KOMP-T12-1', 'ITEM-T12', 'JASA', 'Upah & Jasa Pondasi', ?, 1, 100000000, 100000000, 1, 10001)",
        (satuan_id,),
    )

    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t12_template")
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


# ── 1. F-07: Context Billing Branch Isolation & resolved_revenue_coa ──────────

def test_f07_project_billing_context_branch_isolation_and_coa_key():
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, nominal_total, status, anchor_1, anchor_2, link_01, branch_id) "
            "VALUES ('DP-PST-001', '2026-11-02', 'CUST-T12', 'TRANSFER', 'BNK-01', 1000000000, 'POSTED', 'DP', 'OPEN', 'CC-T12', 10001)"
        )
        c.execute(
            "INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, nominal_total, status, anchor_1, anchor_2, link_01, branch_id) "
            "VALUES ('DP-CBG-999', '2026-11-02', 'CUST-T12', 'TRANSFER', 'BNK-02', 5000000000, 'POSTED', 'DP', 'OPEN', 'CC-T12', 10002)"
        )
        c.execute(
            "INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES ('KWT-PST-001', '2026-11-05', 'CC-T12', 'CUST-T12', 'TERMIN', 2000000000, 2000000000, 2000000000, 2000000000, 'POSTED', 10001)"
        )
        c.execute(
            "INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES ('KWT-CBG-999', '2026-11-05', 'CC-T12', 'CUST-T12', 'TERMIN', 9000000000, 9000000000, 9000000000, 9000000000, 'POSTED', 10002)"
        )

    res = get_project_billing_context("CC-T12", user=TEST_USER)
    assert res["project"]["resolved_revenue_coa"] == "4101"
    assert "coa_revenue_kode" not in res["project"]

    recap_kodes = [item["payment_kode"] for item in res["payment_recap"]]
    assert recap_kodes == ["DP-PST-001"]
    assert res["total_paid_bank_sen"] == 1000000000

    assert res["billing_summary"]["total_posted_termin_count"] == 1
    assert res["billing_summary"]["total_invoiced_bruto_sen"] == 2000000000


# ── 2. F-27: get_variance_report + petty_cash_lines (Anti-Draft/Void/Double) ──

def test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags():
    with db() as c:
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) "
            "VALUES ('PO-T12-001', '2026-11-01', 'VND-T12', 'CC-T12', 80000000, 'OUTSTANDING', 10001)"
        )
        c.execute(
            "INSERT INTO purchase_order_lines(header_kode, id, coa_kode, cost_center, keterangan, inv_item_kode, qty, harga, rab_komponen_kode) "
            "VALUES ('PO-T12-001', 1, '5101', 'CC-T12', 'Komitmen Jasa', 'ITM-JASA-01', 1, 80000000, 'KOMP-T12-1')"
        )

    inv_res = create_invoice(
        InvoiceBody(
            no_invoice="PI-T12-001",
            tanggal="2026-11-05",
            vendor_kode="VND-T12",
            cost_center="CC-T12",
            po_kode="PO-T12-001",
            lines=[
                InvoiceLineBody(
                    inv_item_kode="ITM-JASA-01",
                    coa_kode="5101",
                    cost_center="CC-T12",
                    nominal=Decimal("300000"),
                    rab_komponen_kode="KOMP-T12-1",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert inv_res["kode"] == "PI-T12-001"

    # Bayar faktur pembelian via KAS_KECIL (auto-drain menyisipkan petty_cash_lines -> wajib TIDAK double-count)
    pay_res = create_payment_out(
        PaymentOutBody(
            tanggal="2026-11-06",
            vendor_kode="VND-T12",
            employee_kode="EMP-PC-T12",
            payment_method_kode="KAS_KECIL",
            nominal_total=Decimal("300000"),
            keterangan="Bayar faktur via kas kecil",
            lines=[PaymentAllocation(invoice_kode="PI-T12-001", nominal_alokasi=Decimal("300000"))],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    assert pay_res["ok"] is True

    # (a) SPJ Draft PENDING -> wajib TIDAK masuk realisasi
    pertanggungjawaban(
        PettyCashPertjwbBody(
            tanggal="2026-11-07",
            petty_cash_index_id="PC-OUT-T12-1",
            keterangan="Draf SPJ RAB",
            is_draft=True,
            lines=[
                PettyCashLineModel(
                    tanggal_nota="2026-11-07",
                    keterangan="Nota draf",
                    nominal=Decimal("150000"),
                    coa_kode="6103",
                    cost_center="CC-T12",
                    rab_komponen_kode="KOMP-T12-1",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )

    # (b) SPJ Posted LUNAS lalu di-VOID -> wajib TIDAK masuk realisasi
    void_spj = pertanggungjawaban(
        PettyCashPertjwbBody(
            tanggal="2026-11-08",
            petty_cash_index_id="PC-OUT-T12-1",
            keterangan="SPJ akan divoid",
            is_draft=False,
            lines=[
                PettyCashLineModel(
                    tanggal_nota="2026-11-08",
                    keterangan="Nota batal",
                    nominal=Decimal("200000"),
                    coa_kode="6103",
                    cost_center="CC-T12",
                    rab_komponen_kode="KOMP-T12-1",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    with db() as c:
        cascade_void_petty_cash(c, void_spj["settlement_id"], 10001, "auditor_t12", "Uji void")

    # (c) SPJ Posted LUNAS valid -> wajib MASUK realisasi_petty_cash
    pertanggungjawaban(
        PettyCashPertjwbBody(
            tanggal="2026-11-09",
            petty_cash_index_id="PC-OUT-T12-1",
            keterangan="SPJ valid 1",
            is_draft=False,
            lines=[
                PettyCashLineModel(
                    tanggal_nota="2026-11-09",
                    keterangan="Material lapangan",
                    nominal=Decimal("250000"),
                    coa_kode="6103",
                    cost_center="CC-T12",
                    rab_komponen_kode="KOMP-T12-1",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )

    # (d) SPJ dari cabang lain (10002) -> wajib TIDAK masuk proyek 10001
    with db() as c:
        c.execute(
            "INSERT INTO petty_cash(index_id, tanggal, tipe, employee_kode, pemegang_inisial, nominal, keterangan, status, is_void, is_active, branch_id) "
            "VALUES ('PCJ-CBG-999', '2026-11-09', 'PERTANGGUNGJAWABAN', 'EMP-PC-T12', 'EMP', 40000000, 'SPJ Cabang Lain', 'LUNAS', 0, 1, 10002)"
        )
        c.execute(
            "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, link_02) "
            "VALUES ('PC-OUT-T12-2', 1, '2026-11-09', 'NT-CBG', 'Bocor cabang', 40000000, '6103', 'CC-T12', 'KOMP-T12-1', 'PCJ-CBG-999')"
        )

    with db() as c:
        rep_ok = get_variance_report(c, "PRJ-RAB-T12")

    assert len(rep_ok["components"]) == 1
    comp = rep_ok["components"][0]
    assert comp["pagu"] == 100000000
    assert comp["komitmen_po"] == 80000000
    assert comp["realisasi_invoice"] == 30000000
    assert comp["realisasi_petty_cash"] == 25000000
    assert comp["realisasi_total"] == 55000000
    assert comp["deviasi_pagu_vs_realisasi"] == -45000000
    assert comp["flag"] == "OK"
    assert rep_ok["total"] == {
        "pagu": 100000000,
        "komitmen_po": 80000000,
        "realisasi_invoice": 30000000,
        "realisasi_petty_cash": 25000000,
        "realisasi_total": 55000000,
    }

    # Tambah SPJ valid kedua Rp 600.000 -> total realisasi Rp 1.150.000 > pagu Rp 1.000.000 -> flag OVER
    pertanggungjawaban(
        PettyCashPertjwbBody(
            tanggal="2026-11-10",
            petty_cash_index_id="PC-OUT-T12-1",
            keterangan="SPJ valid 2 over pagu",
            is_draft=False,
            lines=[
                PettyCashLineModel(
                    tanggal_nota="2026-11-10",
                    keterangan="Tambahan biaya",
                    nominal=Decimal("600000"),
                    coa_kode="6103",
                    cost_center="CC-T12",
                    rab_komponen_kode="KOMP-T12-1",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )

    with db() as c:
        rep_over = get_variance_report(c, "PRJ-RAB-T12")

    comp_over = rep_over["components"][0]
    assert comp_over["realisasi_invoice"] == 30000000
    assert comp_over["realisasi_petty_cash"] == 85000000
    assert comp_over["realisasi_total"] == 115000000
    assert comp_over["deviasi_pagu_vs_realisasi"] == 15000000
    assert comp_over["flag"] == "OVER"


# ── 3. F-23: Import Karyawan & Tukang + Sync personnel_tax_profiles ──────────

def test_f23_import_karyawan_dan_tukang_ptkp_sync():
    emp_headers = [
        "kode*", "nama*", "jabatan", "divisi", "no_ktp", "npwp", "no_telp", "alamat",
        "gaji_pokok", "tgl_masuk (YYYY-MM-DD)", "status (Aktif/Non-Aktif)",
        "bpjs_kes", "bpjs_tk", "email", "status_ptkp", "bank_nama", "bank_rekening",
    ]
    wrk_headers_12 = [
        "group_kode*", "nama*", "jabatan*", "no_ktp", "npwp", "no_telp",
        "alamat", "tgl_lahir", "bank_nama", "bank_rekening", "is_active", "bank_atas_nama",
    ]
    wrk_headers_13 = wrk_headers_12 + ["status_ptkp (opsional jika non-pemotong)"]

    # Skenario A: Non-Pemotong (status_pemotong_pph21 = '0')
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('status_pemotong_pph21', '0')")

    up_emp_non = _make_xlsx_upload(
        emp_headers,
        [
            ["KRY-T12-01", "Pegawai Non Pemotong", "Staf", "Ops", "3201010101900011", "112233445566778", "0812", "Jl 1", "5000000", "2026-01-10", "Aktif", "", "", "a@b.c", "", "BCA", "123"],
            ["KRY-T12-BAD", "Pegawai PTKP Salah", "Staf", "Ops", "3201010101900012", "", "0812", "Jl 2", "5000000", "2026-01-10", "Aktif", "", "", "bad@b.c", "NGACO", "BCA", "124"],
        ],
    )
    res_emp_non = asyncio.run(import_karyawan(up_emp_non, user=TEST_USER))
    assert res_emp_non["imported"] == 1
    assert res_emp_non["skipped"] == 1
    assert "NGACO" in res_emp_non["errors"][0]

    with db() as c:
        e_row = c.execute("SELECT status_ptkp, npwp_ada, branch_id FROM employees WHERE kode = 'KRY-T12-01'").fetchone()
        p_row = c.execute("SELECT status_ptkp, npwp, berlaku_mulai, branch_id FROM personnel_tax_profiles WHERE person_kode = 'KRY-T12-01' AND kat_emp = 'EMPLOYEE'").fetchone()
    assert e_row["status_ptkp"] is None
    assert e_row["npwp_ada"] == 1
    assert p_row["status_ptkp"] == "-"
    assert p_row["berlaku_mulai"] == "2026-01-10"
    assert p_row["branch_id"] == 10001

    # Re-import KRY-T12-01 dengan PTKP K/1 -> update kedua tabel tanpa duplikat profil
    up_emp_re = _make_xlsx_upload(
        emp_headers,
        [
            ["KRY-T12-01", "Pegawai Non Pemotong", "Staf", "Ops", "3201010101900011", "112233445566778", "0812", "Jl 1", "5500000", "2026-01-10", "Aktif", "", "", "a@b.c", "K/1", "BCA", "123"],
        ],
    )
    res_emp_re = asyncio.run(import_karyawan(up_emp_re, user=TEST_USER))
    assert res_emp_re["imported"] == 1
    with db() as c:
        e_re = c.execute("SELECT status_ptkp FROM employees WHERE kode = 'KRY-T12-01'").fetchone()
        p_cnt = c.execute("SELECT COUNT(*) FROM personnel_tax_profiles WHERE person_kode = 'KRY-T12-01'").scalar()
        p_re = c.execute("SELECT status_ptkp, branch_id FROM personnel_tax_profiles WHERE person_kode = 'KRY-T12-01' AND is_active = 1").fetchone()
    assert e_re["status_ptkp"] == "K/1"
    assert p_cnt == 1
    assert p_re["status_ptkp"] == "K/1"
    assert p_re["branch_id"] == 10001

    # Import Tukang 12-kolom legacy saat Non-Pemotong -> sah (NULL di workers, '-' di profil, npwp_ada=1)
    up_wrk_12 = _make_xlsx_upload(
        wrk_headers_12,
        [
            ["GRP-T12-A", "Tukang Legacy", "Tukang", "3201010101900021", "998877665544332", "0813", "Jl 3", "1990-01-01", "BCA", "555", 1, "Tukang Legacy"],
        ],
    )
    res_wrk_12 = asyncio.run(import_tukang(up_wrk_12, user=TEST_USER))
    assert res_wrk_12["imported"] == 1
    with db() as c:
        w_12 = c.execute("SELECT kode, status_ptkp, npwp_ada FROM workers WHERE no_ktp = '3201010101900021'").fetchone()
        pw_12 = c.execute("SELECT status_ptkp, branch_id FROM personnel_tax_profiles WHERE person_kode = ? AND kat_emp = 'WORKER'", (w_12["kode"],)).fetchone()
    assert w_12["status_ptkp"] is None
    assert w_12["npwp_ada"] == 1
    assert pw_12["status_ptkp"] == "-"
    assert pw_12["branch_id"] == 10001

    # Set status_ptkp worker eksisting ke K/2 lalu re-import 12-kolom ke grup B -> status_ptkp K/2 wajib bertahan
    with db() as c:
        c.execute("UPDATE workers SET status_ptkp = 'K/2' WHERE kode = ?", (w_12["kode"],))
    up_wrk_re12 = _make_xlsx_upload(
        wrk_headers_12,
        [
            ["GRP-T12-B", "Tukang Legacy", "Mandor", "3201010101900021", "998877665544332", "0813", "Jl 3", "1990-01-01", "BCA", "555", 1, "Tukang Legacy"],
        ],
    )
    res_wrk_re12 = asyncio.run(import_tukang(up_wrk_re12, user=TEST_USER))
    assert res_wrk_re12["imported"] == 1
    with db() as c:
        w_re12 = c.execute("SELECT status_ptkp FROM workers WHERE kode = ?", (w_12["kode"],)).fetchone()
        pw_re12 = c.execute("SELECT status_ptkp FROM personnel_tax_profiles WHERE person_kode = ? AND is_active = 1", (w_12["kode"],)).fetchone()
    assert w_re12["status_ptkp"] == "K/2"
    assert pw_re12["status_ptkp"] == "K/2"

    # Skenario B: Pemotong PPh 21 (status_pemotong_pph21 = '1')
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('status_pemotong_pph21', '1')")

    up_emp_pem = _make_xlsx_upload(
        emp_headers,
        [
            ["KRY-T12-02", "Pegawai Tanpa PTKP", "Staf", "Ops", "3201010101900031", "", "", "", "5000000", "2026-02-01", "Aktif", "", "", "", "", "", ""],
            ["KRY-T12-03", "Pegawai Sah TK0", "Staf", "Ops", "3201010101900032", "", "", "", "6000000", "2026-02-01", "Aktif", "", "", "", "TK/0", "", ""],
        ],
    )
    res_emp_pem = asyncio.run(import_karyawan(up_emp_pem, user=TEST_USER))
    assert res_emp_pem["imported"] == 1
    assert res_emp_pem["skipped"] == 1
    assert "Status PTKP wajib diisi" in res_emp_pem["errors"][0]

    with db() as c:
        assert c.execute("SELECT 1 FROM employees WHERE kode = 'KRY-T12-02'").fetchone() is None
        e_03 = c.execute("SELECT status_ptkp FROM employees WHERE kode = 'KRY-T12-03'").fetchone()
        p_03 = c.execute("SELECT status_ptkp, branch_id FROM personnel_tax_profiles WHERE person_kode = 'KRY-T12-03'").fetchone()
    assert e_03["status_ptkp"] == "TK/0"
    assert p_03["status_ptkp"] == "TK/0"
    assert p_03["branch_id"] == 10001

    up_wrk_pem = _make_xlsx_upload(
        wrk_headers_13,
        [
            ["GRP-T12-A", "Tukang Tanpa PTKP", "Tukang", "3201010101900041", "", "", "", "", "", "", 1, "", ""],
            ["GRP-T12-A", "Tukang Sah K0", "Tukang", "3201010101900042", "", "", "", "", "", "", 1, "", "K/0"],
        ],
    )
    res_wrk_pem = asyncio.run(import_tukang(up_wrk_pem, user=TEST_USER))
    assert res_wrk_pem["imported"] == 1
    assert res_wrk_pem["skipped"] == 1
    assert "Status PTKP wajib diisi" in res_wrk_pem["errors"][0]

    with db() as c:
        assert c.execute("SELECT 1 FROM workers WHERE no_ktp = '3201010101900041'").fetchone() is None
        w_ok = c.execute("SELECT kode, status_ptkp FROM workers WHERE no_ktp = '3201010101900042'").fetchone()
        pw_ok = c.execute("SELECT status_ptkp, branch_id FROM personnel_tax_profiles WHERE person_kode = ?", (w_ok["kode"],)).fetchone()
    assert w_ok["status_ptkp"] == "K/0"
    assert pw_ok["status_ptkp"] == "K/0"
    assert pw_ok["branch_id"] == 10001


# ── 4. F-21 Poin 2: Portabilitas ensure_corporate_sources ─────────────────────

def test_f21_ensure_corporate_sources_idempotent():
    with db() as c:
        PayrollPaymentRepository.ensure_corporate_sources(c, 10001)
        PayrollPaymentRepository.ensure_corporate_sources(c, 10001)

        rows_sd = c.execute("SELECT kode, jenis, coa_kode, branch_id FROM sumber_dana ORDER BY kode").fetchall()
        kodes = [r["kode"] for r in rows_sd]
        assert "SD-KAS" in kodes
        assert "SD-BNK-01" in kodes
        assert "SD-BNK-02" in kodes
        assert len(kodes) == len(set(kodes))


# ── 5. F-62: settings_hygiene Deteksi & Pembersihan pajak_resto_aktif ─────────

def test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif():
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('pajak_resto_aktif', '0')")

        audit_before = audit_settings_hygiene(c)
        matched = [item for item in audit_before["items"] if item["key"] == "pajak_resto_aktif"]
        assert len(matched) == 1
        assert matched[0]["classification"] == "DEAD_ORPHAN"
        assert matched[0]["clear_mode"] == "DELETE_ROW"
        assert matched[0]["action"] == "DELETE_DEAD_ORPHAN"

        res = apply_settings_hygiene(c, actor="tester_t12")
        applied_keys = [a["key"] for a in res["applied"]]
        assert "pajak_resto_aktif" in applied_keys
        assert c.execute("SELECT 1 FROM settings WHERE key = 'pajak_resto_aktif'").fetchone() is None
        assert not any(item["key"] == "pajak_resto_aktif" for item in res["after"]["items"])

        audit_del = c.execute(
            "SELECT action FROM audit_log WHERE table_name = 'settings' AND record_id = 'pajak_resto_aktif' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        assert audit_del is not None
        assert audit_del["action"] == "DELETE"
