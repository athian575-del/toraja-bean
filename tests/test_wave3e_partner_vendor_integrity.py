import io
import os
import sqlite3
from decimal import Decimal

import openpyxl
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.auth import get_current_user
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from migrations.runner import _create_database
from routes.partner_api import router as partner_router


VENDOR_EXCEL_HEADERS = [
    "kode*",
    "nama*",
    "kontak_nama",
    "kontak_jabatan",
    "payment_term_kode",
    "nominal_limit_kredit",
    "npwp",
    "no_telp",
    "email",
    "alamat",
    "kota",
    "provinsi",
    "kode_pos",
    "bank_nama",
    "bank_rekening",
    "bank_atas_nama",
    "default_coa_kode",
    "is_pkp (1/0)",
    "default_wht_jenis",
]


def _make_vendor_xlsx(rows_data: list[list]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Vendor"
    ws.append(VENDOR_EXCEL_HEADERS)
    for row_vals in rows_data:
        ws.append(row_vals)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


@pytest.fixture()
def isolated_partner_client(tmp_path, monkeypatch):
    db_file = tmp_path / "wave3e_empty_ddl.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    raw_conn = sqlite3.connect(str(db_file), isolation_level="IMMEDIATE")
    try:
        raw_conn.execute("PRAGMA foreign_keys = ON")
        adapter = _SQLiteAdapter(raw_conn)
        _create_database(adapter)
        raw_conn.commit()
    finally:
        raw_conn.close()

    with db() as c:
        c.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, ?)",
            (10001, "HQSYN", "Kantor Pusat Sintetik", 1),
        )
        c.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, ?)",
            (20002, "BRSYN", "Cabang Sintetik", 1),
        )
        c.execute("INSERT INTO settings(key, value) VALUES(?, ?)", ("current_branch_id", "10001"))
        c.execute("INSERT INTO settings(key, value) VALUES(?, ?)", ("head_branch_id", "10001"))

        c.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            (1, "CAT-SYN-K", "Liabilitas Sintetik", "K", "BS", 1, 10001),
        )
        c.execute(
            "INSERT INTO coa(id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (1, "HDR-SYN-00", "Header Utang Sintetik", 1, None, 0, 1, 10001),
        )
        c.execute(
            "INSERT INTO coa(id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (2, "AP-SYN-01", "Utang Usaha Sintetik", 1, 1, 1, 1, 10001),
        )
        c.execute(
            "INSERT INTO coa(id, kode, nama, category_id, parent_id, is_leaf, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (3, "INACT-SYN-01", "Akun Nonaktif Sintetik", 1, 1, 1, 0, 10001),
        )

        c.execute(
            "INSERT INTO payment_terms(kode, hari_jatuh_tempo) VALUES(?, ?)",
            ("TERM-SYN-30", 30),
        )
        c.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("vendor", "Vendor Sintetik", "VSYN", 3, "none", "vendors", "kode", 0, "", 1),
        )
        c.execute(
            "INSERT INTO module_registry(module_key, label, is_active, branch_id) VALUES(?, ?, ?, ?)",
            ("admin", "Admin Sintetik", 1, 10001),
        )

    app = FastAPI()
    app.include_router(partner_router)
    app.dependency_overrides[get_current_user] = lambda: {"username": "wave3e_tester", "role": "admin"}
    client = TestClient(app)

    try:
        yield client
    finally:
        invalidate_schema_cache()


def test_post_and_put_vendor_fk_validation_and_no_error_masking(isolated_partner_client):
    client = isolated_partner_client

    # 1. post_vendor dengan payment_term_kode tidak ada -> HTTP 400 menyebut termin
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-001",
            "nama": "Vendor Termin Salah",
            "payment_term_kode": "TERM-GHOST",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 400
    detail_low = str(resp.json()["detail"]).lower()
    assert "termin" in detail_low
    assert "sudah ada" not in detail_low

    # 2. post_vendor dengan default_coa_kode tidak ada / non-leaf / non-aktif -> HTTP 400 menyebut COA/akun
    for bad_coa in ("COA-GHOST", "HDR-SYN-00", "INACT-SYN-01"):
        resp = client.post(
            "/api/vendors",
            json={
                "kode": "VSYN-002",
                "nama": "Vendor COA Salah",
                "payment_term_kode": "TERM-SYN-30",
                "default_coa_kode": bad_coa,
            },
        )
        assert resp.status_code == 400
        detail_low = str(resp.json()["detail"]).lower()
        assert ("coa" in detail_low) or ("akun" in detail_low)
        assert "sudah ada" not in detail_low

    # 3. post_vendor valid
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-001",
            "nama": "Vendor Valid Pertama",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
            "nominal_limit_kredit": "250000.00",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["kode"] == "VSYN-001"

    # 4. post_vendor duplikat kode -> HTTP 400 menyebut duplikat
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-001",
            "nama": "Vendor Duplikat",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 400
    assert "sudah ada" in str(resp.json()["detail"]).lower()

    # 5. put_vendor kode tidak ada -> HTTP 404 (0 audit_log ditulis)
    resp = client.put(
        "/api/vendors/VSYN-404",
        json={"nama": "Tidak Ada"},
    )
    assert resp.status_code == 404
    with db() as c:
        cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id='VSYN-404'"
        ).fetchone()["cnt"]
        assert cnt == 0

    # 6. put_vendor dengan termin invalid atau COA invalid/non-leaf/non-aktif -> HTTP 400 (bukan 500)
    resp = client.put(
        "/api/vendors/VSYN-001",
        json={
            "nama": "Update Termin Invalid",
            "payment_term_kode": "TERM-GHOST",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 400

    for bad_coa in ("COA-GHOST", "HDR-SYN-00", "INACT-SYN-01"):
        resp = client.put(
            "/api/vendors/VSYN-001",
            json={
                "nama": "Update COA Invalid",
                "payment_term_kode": "TERM-SYN-30",
                "default_coa_kode": bad_coa,
            },
        )
        assert resp.status_code == 400

    # 7. put_vendor valid
    resp = client.put(
        "/api/vendors/VSYN-001",
        json={
            "nama": "Vendor Valid Updated",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
            "nominal_limit_kredit": "500000.00",
        },
    )
    assert resp.status_code == 200


def test_import_vendor_atomic_all_or_nothing_and_validation(isolated_partner_client):
    client = isolated_partner_client

    # Pre-seed 1 vendor existing untuk uji duplikat terhadap DB
    resp = client.post(
        "/api/vendors",
        json={
            "kode": "VSYN-EX01",
            "nama": "Vendor Existing DB",
            "payment_term_kode": "TERM-SYN-30",
            "default_coa_kode": "AP-SYN-01",
        },
    )
    assert resp.status_code == 200

    def _valid_row(kode_val="", nama_val="Vendor Auto Baris 1"):
        return [
            kode_val,
            nama_val,
            "Kontak",
            "Staff",
            "TERM-SYN-30",
            100000,
            "01.234.567.8-901.000",
            "021-111",
            "a@syn.test",
            "Jl Sintetik",
            "Kota",
            "Prov",
            "10001",
            "Bank A",
            "123",
            "PT A",
            "AP-SYN-01",
            1,
            "",
        ]

    # Semua skenario error: 1 baris valid (kode kosong -> auto-number) + 1 baris error
    error_cases = [
        # (a) format NPWP invalid saat diisi
        [
            _valid_row("", "Valid Sebelum NPWP Error"),
            ["VSYN-ERR1", "Vendor NPWP Salah", "", "", "TERM-SYN-30", 0, "12345", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (b) format kode invalid
        [
            _valid_row("", "Valid Sebelum Kode Error"),
            ["SALAH-001", "Vendor Kode Salah", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (c1) nominal_limit_kredit negatif
        [
            _valid_row("", "Valid Sebelum Limit Negatif"),
            ["VSYN-ERR2", "Vendor Limit Negatif", "", "", "TERM-SYN-30", -1500, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (c2) nominal_limit_kredit non-angka
        [
            _valid_row("", "Valid Sebelum Limit Teks"),
            ["VSYN-ERR3", "Vendor Limit Teks", "", "", "TERM-SYN-30", "bukan-angka", "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (d) payment_term_kode tidak terdaftar
        [
            _valid_row("", "Valid Sebelum Termin Error"),
            ["VSYN-ERR4", "Vendor Termin Tidak Ada", "", "", "TERM-NOPE", 0, "", "", "", "", "", "", "", "", "", "", "AP-SYN-01", 0, ""],
        ],
        # (e1) default_coa_kode tidak terdaftar
        [
            _valid_row("", "Valid Sebelum COA Tidak Ada"),
            ["VSYN-ERR5", "Vendor COA Tidak Ada", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "COA-NOPE", 0, ""],
        ],
        # (e2) default_coa_kode non-leaf
        [
            _valid_row("", "Valid Sebelum COA Non-Leaf"),
            ["VSYN-ERR6", "Vendor COA Non-Leaf", "", "", "TERM-SYN-30", 0, "", "", "", "", "", "", "", "", "", "", "HDR-SYN-00", 0, ""],
        ],
        # (f1) duplikat kode antar-baris dalam file (case-insensitive)
        [
            _valid_row("", "Valid Sebelum Duplikat File"),
            _valid_row("vsyn-dup1", "Vendor Dup A"),
            _valid_row("VSYN-DUP1", "Vendor Dup B"),
        ],
        # (f2) duplikat kode terhadap DB
        [
            _valid_row("", "Valid Sebelum Duplikat DB"),
            _valid_row("vsyn-ex01", "Vendor Tabrak DB"),
        ],
    ]

    for idx, rows_data in enumerate(error_cases):
        xlsx_bytes = _make_vendor_xlsx(rows_data)
        resp = client.post(
            "/api/import-vendor",
            files={"file": (f"err_{idx}.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert resp.status_code == 400, f"Kasus error ke-{idx} harus ditolak HTTP 400, dapat {resp.status_code}: {resp.text}"
        with db() as c:
            cnt = c.execute("SELECT COUNT(*) AS cnt FROM vendors").fetchone()["cnt"]
            seq = c.execute("SELECT current_sequence FROM numbering_rules WHERE entity_name='vendor'").fetchone()["current_sequence"]
            assert cnt == 1, f"Partial commit terdeteksi pada kasus ke-{idx}: vendors count={cnt}"
            assert seq == 0, f"Sequence counter terbakar pada kasus ke-{idx}: current_sequence={seq}"

    # Batch 100% valid: campuran kode manual lowercase + kode kosong auto-generate
    valid_xlsx = _make_vendor_xlsx([
        _valid_row("vsyn-man01", "Vendor Manual Lowercase"),
        _valid_row("", "Vendor Auto Numbered"),
    ])
    resp = client.post(
        "/api/import-vendor",
        files={"file": ("valid.xlsx", valid_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["imported"] == 2

    with db() as c:
        all_vendors = c.execute("SELECT kode, nama, nominal_limit_kredit FROM vendors ORDER BY kode").fetchall()
        kodes = [r["kode"] for r in all_vendors]
        assert "VSYN-EX01" in kodes
        assert "VSYN-MAN01" in kodes
        auto_kodes = [k for k in kodes if k not in ("VSYN-EX01", "VSYN-MAN01")]
        assert len(auto_kodes) == 1
        assert auto_kodes[0].startswith("VSYN-")
        for k in ("VSYN-MAN01", auto_kodes[0]):
            aud_cnt = c.execute(
                "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id=? AND action='INSERT'",
                (k,),
            ).fetchone()["cnt"]
            assert aud_cnt == 1


def test_del_vendor_and_precheck_404_and_active_references(isolated_partner_client):
    client = isolated_partner_client

    # 1. del_vendor kode fiktif -> HTTP 404 (0 audit_log ditulis)
    resp = client.delete("/api/vendors/VSYN-FIKTIF")
    assert resp.status_code == 404
    with db() as c:
        cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id='VSYN-FIKTIF'"
        ).fetchone()["cnt"]
        assert cnt == 0

    # Buat 4 vendor untuk masing-masing skenario referensi
    for k in ("VSYN-PAY", "VSYN-CON", "VSYN-BIL", "VSYN-VOID"):
        r = client.post("/api/vendors", json={"kode": k, "nama": f"Nama {k}"})
        assert r.status_code == 200

    with db() as c:
        c.execute(
            "INSERT INTO cost_centers(kode, nama, branch_id) VALUES(?, ?, ?)",
            ("CC-SYN-01", "Proyek Sintetik", 10001),
        )
        c.execute(
            "INSERT INTO payment_methods(kode, label, is_active) VALUES(?, ?, ?)",
            ("PM-SYN", "Transfer Sintetik", 1),
        )

        # Vendor dengan payment_out_header (status='POSTED')
        c.execute(
            "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            ("PAY-SYN-01", "2026-10-01", "VSYN-PAY", "PM-SYN", 100000, "POSTED", 10001),
        )

        # Vendor dengan vendor_contracts (status='AKTIF')
        c.execute(
            "INSERT INTO vendor_contracts(kode, tanggal, vendor_kode, cost_center, uraian, nilai_kontrak_sen, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            ("SPK-SYN-01", "2026-10-01", "VSYN-CON", "CC-SYN-01", "Kontrak Sintetik", 500000, "AKTIF", 10001),
        )

        # Vendor dengan vendor_contract_billings (status='POSTED')
        c.execute(
            "INSERT INTO vendor_contracts(kode, tanggal, vendor_kode, cost_center, uraian, nilai_kontrak_sen, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            ("SPK-SYN-02", "2026-10-01", "VSYN-BIL", "CC-SYN-01", "Kontrak Void Utk Billing", 500000, "VOID", 10001),
        )
        c.execute(
            "INSERT INTO vendor_contract_billings(kode, tanggal, vendor_contract_kode, vendor_kode, cost_center, tipe, "
            "dpp_sen, ppn_sen, potongan_pph_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("KWS-SYN-01", "2026-10-02", "SPK-SYN-02", "VSYN-BIL", "CC-SYN-01", "TERMIN", 100000, 0, 0, 100000, 100000, "POSTED", 10001),
        )

        # Vendor yang HANYA memiliki purchase_invoices status='VOID' dan purchase_orders status='VOID'
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            ("PI-VOID-01", "2026-10-01", "VSYN-VOID", 100000, "VOID", 10001),
        )
        c.execute(
            "INSERT INTO purchase_orders(kode, tanggal, vendor_kode, total, status, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            ("PO-VOID-01", "2026-10-01", "VSYN-VOID", 100000, "VOID", 10001),
        )

    # Cek precheck & DELETE untuk masing-masing vendor aktif
    for k in ("VSYN-PAY", "VSYN-CON", "VSYN-BIL"):
        pre = client.get(f"/api/vendors/{k}/precheck")
        assert pre.status_code == 200
        assert pre.json()["can_delete"] is False

        d = client.delete(f"/api/vendors/{k}")
        assert d.status_code == 400

    # Cek precheck & DELETE untuk vendor yang hanya punya VOID
    pre_void = client.get("/api/vendors/VSYN-VOID/precheck")
    assert pre_void.status_code == 200
    assert pre_void.json()["can_delete"] is True

    del_void = client.delete("/api/vendors/VSYN-VOID")
    assert del_void.status_code == 200
    with db() as c:
        row_v = c.execute("SELECT is_active FROM vendors WHERE kode='VSYN-VOID'").fetchone()
        assert row_v["is_active"] == 0


def test_vendor_soft_deactivate_and_reactivate_lifecycle(isolated_partner_client):
    client = isolated_partner_client

    assert client.post("/api/vendors", json={"kode": "VSYN-LIFE", "nama": "Vendor Lifecycle"}).status_code == 200

    # Soft deactivate
    assert client.delete("/api/vendors/VSYN-LIFE").status_code == 200
    with db() as c:
        v_row = c.execute("SELECT kode, is_active FROM vendors WHERE kode='VSYN-LIFE'").fetchone()
        assert v_row is not None
        assert v_row["is_active"] == 0

    # Default GET /api/vendors tidak menampilkan vendor non-aktif
    active_list = client.get("/api/vendors").json()
    assert all(v["kode"] != "VSYN-LIFE" for v in active_list)

    # GET /api/vendors?include_inactive=true menampilkan vendor non-aktif dengan is_active=0
    all_list = client.get("/api/vendors?include_inactive=true").json()
    matched = [v for v in all_list if v["kode"] == "VSYN-LIFE"]
    assert len(matched) == 1
    assert matched[0]["is_active"] == 0

    # POST /api/vendors/{kode}/reactivate -> HTTP 200, is_active=1, audit_log tercatat
    re_resp = client.post("/api/vendors/VSYN-LIFE/reactivate")
    assert re_resp.status_code == 200
    with db() as c:
        v_row = c.execute("SELECT is_active FROM vendors WHERE kode='VSYN-LIFE'").fetchone()
        assert v_row["is_active"] == 1
        aud_cnt = c.execute(
            "SELECT COUNT(*) AS cnt FROM audit_log WHERE table_name='vendors' AND record_id='VSYN-LIFE' AND action='UPDATE'"
        ).fetchone()["cnt"]
        assert aud_cnt >= 2  # deactivate + reactivate

    # Muncul kembali di default GET /api/vendors
    active_after = client.get("/api/vendors").json()
    assert any(v["kode"] == "VSYN-LIFE" and v["is_active"] == 1 for v in active_after)

    # Reaktivasi kode fiktif -> HTTP 404
    assert client.post("/api/vendors/VSYN-NOPE/reactivate").status_code == 404


def test_vendor_write_and_reactivate_head_branch_guard(isolated_partner_client):
    client = isolated_partner_client

    assert client.post("/api/vendors", json={"kode": "VSYN-HQ01", "nama": "Vendor HQ"}).status_code == 200

    # Pindah posisi ke cabang non-HQ (20002)
    with db() as c:
        c.execute("UPDATE settings SET value='20002' WHERE key='current_branch_id'")

    assert client.post("/api/vendors", json={"kode": "VSYN-BR01", "nama": "Vendor Cabang"}).status_code == 403
    assert client.put("/api/vendors/VSYN-HQ01", json={"nama": "Edit Cabang"}).status_code == 403
    assert client.delete("/api/vendors/VSYN-HQ01").status_code == 403

    xlsx_bytes = _make_vendor_xlsx([["VSYN-BR02", "Import Cabang"]])
    imp_resp = client.post(
        "/api/import-vendor",
        files={"file": ("cabang.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert imp_resp.status_code == 403

    assert client.post("/api/vendors/VSYN-HQ01/reactivate").status_code == 403


def test_anti_regression_vendor_crud_and_export(isolated_partner_client):
    client = isolated_partner_client

    payload = {
        "kode": "vsyn-full1",
        "nama": "PT Vendor Lengkap",
        "kontak_nama": "Andi",
        "kontak_jabatan": "Direktur",
        "npwp": "01.234.567.8-901.000",
        "no_telp": "021-555000",
        "email": "andi@vendor.test",
        "alamat": "Jl. Merdeka 1",
        "kota": "Jakarta",
        "provinsi": "DKI Jakarta",
        "kode_pos": "10110",
        "bank_nama": "Bank Sintetik",
        "bank_rekening": "99887766",
        "bank_atas_nama": "PT Vendor Lengkap",
        "default_coa_kode": "AP-SYN-01",
        "payment_term_kode": "TERM-SYN-30",
        "nominal_limit_kredit": "1250000.50",
        "is_pkp": 1,
        "default_wht_jenis": "PPh23",
    }
    create_resp = client.post("/api/vendors", json=payload)
    assert create_resp.status_code == 200
    assert create_resp.json()["kode"] == "VSYN-FULL1"

    # Edit
    edit_payload = dict(payload)
    edit_payload["nama"] = "PT Vendor Lengkap Revisi"
    edit_payload["nominal_limit_kredit"] = "2500000.75"
    assert client.put("/api/vendors/VSYN-FULL1", json=edit_payload).status_code == 200

    # List
    listed = client.get("/api/vendors?q=VSYN-FULL1").json()
    assert len(listed) == 1
    v = listed[0]
    assert v["kode"] == "VSYN-FULL1"
    assert v["nama"] == "PT Vendor Lengkap Revisi"
    assert v["default_coa_kode"] == "AP-SYN-01"
    assert v["payment_term_kode"] == "TERM-SYN-30"
    assert v["nominal_limit_kredit"] == pytest.approx(2500000.75)
    assert v["is_pkp"] == 1

    # Export
    exp_resp = client.get("/api/export-vendor")
    assert exp_resp.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(exp_resp.content))
    ws = wb.active
    exported_rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(exported_rows) == 1
    assert exported_rows[0][0] == "VSYN-FULL1"
    assert exported_rows[0][1] == "PT Vendor Lengkap Revisi"
    assert exported_rows[0][5] == pytest.approx(2500000.75)

    # Precheck -> Deactivate -> Reactivate
    assert client.get("/api/vendors/VSYN-FULL1/precheck").json()["can_delete"] is True
    assert client.delete("/api/vendors/VSYN-FULL1").status_code == 200
    assert client.post("/api/vendors/VSYN-FULL1/reactivate").status_code == 200
    listed_after = client.get("/api/vendors?q=VSYN-FULL1").json()
    assert len(listed_after) == 1
    assert listed_after[0]["nama"] == "PT Vendor Lengkap Revisi"
    assert listed_after[0]["default_coa_kode"] == "AP-SYN-01"
