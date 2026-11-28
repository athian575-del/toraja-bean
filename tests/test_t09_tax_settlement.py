import json
import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

import core.database as core_database
import routes.misc_api as misc_api
from core.auth import get_current_user, is_csrf_violation, require_module
from core.auth_login import create_token, hash_password
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.money import from_sen
from core.permissions import ensure_default_templates
from core.tax_helper import record_tax_ledger_entry, reverse_tax_ledger_entries
from core.tax_settlement_service import (
    create_settlement,
    get_settlement,
    get_settlement_preview,
    post_settlement_payment,
    void_settlement,
)
from gl_engine.reports import commercial_tax_summary
from migrations.runner import _create_database, _seed_data
from payroll.services.gaji_service import GajiService
from payroll.services.upah_service import UpahService
from routes import AUTH_ROUTER, GL_ROUTERS
from routes.tax_api import TaxSettlementCreateBody, TaxSettlementLineCreate

SECRET_KEY = "test-secret-t09-hmac-key-0123456789abcdef"


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    # Multi-branch netral: HQ=20001, Cabang=20002
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20001, "HQX", "Kantor Pusat Sintetik", 1),
    )
    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (?, ?, ?, ?)",
        (20002, "BRY", "Cabang Sintetik", 1),
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '20001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('auth_secret', ?)", (SECRET_KEY,))

    ensure_default_templates(adapter)

    # Template non-reserved kustom: hanya diberi izin payroll (view+create)
    adapter.execute(
        """INSERT OR IGNORE INTO users
           (username, nama, password_hash, role, is_active, branch_id, created_by)
           VALUES ('TPL:TaxPayrollOperator', 'TaxPayrollOperator', '', 'template', 0, 20001, 'system')"""
    )
    tpl_row = adapter.execute("SELECT id FROM users WHERE username = 'TPL:TaxPayrollOperator'").fetchone()
    adapter.execute(
        """INSERT OR IGNORE INTO user_permissions
           (user_id, module_key, branch_id, can_view, can_create, can_edit, can_delete, can_post, can_void, created_by)
           VALUES (?, 'payroll', 20001, 1, 1, 1, 0, 1, 1, 'system')""",
        (tpl_row["id"],),
    )

    # COA sintetik netral (bebas hardcode nomor DB Production)
    cats = [
        ("AST", "Aset", "D", "BS", 1),
        ("LIA", "Liabilitas", "K", "BS", 2),
        ("REV", "Pendapatan", "K", "PL", 3),
        ("EXP", "Beban", "D", "PL", 4),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 20001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {r["kode"]: r["id"] for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()}

    coas = [
        ("SYN-CASH", "Kas Sintetik", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("SYN-BANK-A", "Bank Cabang A", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-BANK-B", "Bank Cabang B", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-BANK-HQ", "Bank Universal HQ", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("SYN-AR", "Piutang Usaha", cat_ids["AST"], "ROLE_RECEIVABLE_TRADE"),
        ("SYN-PPH23-PRE", "PPh 23 Dibayar Dimuka", cat_ids["AST"], None),
        ("SYN-PPN-OUT", "PPN Keluaran", cat_ids["LIA"], None),
        ("SYN-HUT-GAJI", "Hutang Gaji", cat_ids["LIA"], None),
        ("SYN-HUT-UPAH", "Hutang Upah", cat_ids["LIA"], None),
        ("SYN-PPH21", "Hutang PPh 21", cat_ids["LIA"], None),
        ("SYN-BPJS-KES", "Hutang BPJS Kesehatan", cat_ids["LIA"], None),
        ("SYN-BPJS-TK", "Hutang BPJS TK Agregat", cat_ids["LIA"], None),
        ("SYN-BPJS-JHT", "Hutang BPJS TK JHT", cat_ids["LIA"], None),
        ("SYN-BPJS-JP", "Hutang BPJS TK JP", cat_ids["LIA"], None),
        ("SYN-BPJS-JKK", "Hutang BPJS TK JKK", cat_ids["LIA"], None),
        ("SYN-BPJS-JKM", "Hutang BPJS TK JKM", cat_ids["LIA"], None),
        ("SYN-SALES", "Pendapatan Jasa", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("SYN-EXP-GAJI", "Beban Gaji", cat_ids["EXP"], None),
    ]
    for kode, nama, cat_id, anchor_1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 20001)",
            (kode, nama, cat_id, anchor_1),
        )

    settings_map = {
        "akun_piutang": "SYN-AR",
        "akun_ppn_keluaran": "SYN-PPN-OUT",
        "akun_pph_dibayar_dimuka": "SYN-PPH23-PRE",
        "akun_hutang_gaji_employee": "SYN-HUT-GAJI",
        "akun_hutang_upah_tk": "SYN-HUT-UPAH",
        "akun_gaji": "SYN-EXP-GAJI",
        "akun_pph21": "SYN-PPH21",
        "akun_hutang_bpjs_kes": "SYN-BPJS-KES",
        "akun_hutang_bpjs_tk": "SYN-BPJS-TK",
        "akun_hutang_bpjs_tk_jht": "SYN-BPJS-JHT",
        "akun_hutang_bpjs_tk_jp": "SYN-BPJS-JP",
        "akun_hutang_bpjs_tk_jkk": "SYN-BPJS-JKK",
        "akun_hutang_bpjs_tk_jkm": "SYN-BPJS-JKM",
    }
    for k, v in settings_map.items():
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (k, v))

    # Rekening Bank: BNK-A (branch 20001), BNK-B (branch 20002), BNK-HQ (universal branch 0)
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-A', 'Bank Sintetik A', '1110001', 'Rek A', 'SYN-BANK-A', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-B', 'Bank Sintetik B', '2220002', 'Rek B', 'SYN-BANK-B', 1, 20002)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES ('BNK-HQ', 'Bank Universal', '9990009', 'Rek HQ', 'SYN-BANK-HQ', 1, 0)"
    )

    # Master karyawan, tukang, grup, & member tim (tanpa worker_kode)
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, gaji_pokok, status, is_active, branch_id) "
        "VALUES ('EMP-S1', 'Siti Karyawan', 'Staf', 1000000000, 'Aktif', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, gaji_pokok, status, is_active, branch_id) "
        "VALUES ('EMP-S2', 'Budi Refund', 'Staf', 600000000, 'Aktif', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO workers(kode, nama, keahlian, upah_harian, status, is_active, branch_id) "
        "VALUES ('WRK-M1', 'Mandor Lap', 'Mandor', 20000000, 'Aktif', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_groups(id, kode, nama, mandor_worker_kode, is_active, branch_id) "
        "VALUES (1, 'GRP-S1', 'Tim Sintetik', 'WRK-M1', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO labor_members(id, group_id, worker_kode, nama, jabatan, is_active, branch_id) "
        "VALUES (77, 1, NULL, 'Anggota Tim Tujuh Puluh Tujuh', 'Tukang', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('CC-SYN', 'Proyek Sintetik', 'Aktif', 1, 20001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO customers(kode, nama, is_active, branch_id) "
        "VALUES ('CUST-SYN', 'Klien Sintetik', 1, 20001)"
    )

    # Users untuk matrix RBAC
    pw = hash_password("Password123!")
    test_users = [
        ("boss_admin", "Boss Admin", "admin", None),
        ("tax_payroll_op", "Operator Pajak Payroll", "TaxPayrollOperator", None),
        ("kasir_ro", "Kasir Read Only", "Kasir", None),
        ("mandor_field", "Mandor Lapangan", "Mandor Lapangan", "WRK-M1"),
    ]
    for uname, nama, role, anchor_1 in test_users:
        adapter.execute(
            """INSERT OR IGNORE INTO users
               (username, nama, password_hash, role, is_active, branch_id, anchor_1, created_by)
               VALUES (?, ?, ?, ?, 1, 20001, ?, 'system')""",
            (uname, nama, pw, role, anchor_1),
        )

    conn.commit()
    conn.close()


def _create_test_app() -> FastAPI:
    test_app = FastAPI(title="coffee.co GL (T-09 Test)")

    @test_app.middleware("http")
    async def _csrf_mw(request, call_next):
        if is_csrf_violation(request):
            return JSONResponse(status_code=403, content={"detail": "CSRF validation failed."})
        return await call_next(request)

    for item in GL_ROUTERS:
        if isinstance(item, tuple):
            router, module_key = item
            if getattr(router, "prefix", "") == "/api/health":
                test_app.include_router(router)
                continue
            deps = [Depends(get_current_user)]
            if module_key:
                deps.append(Depends(require_module(module_key)))
            test_app.include_router(router, dependencies=deps)
        else:
            test_app.include_router(item, dependencies=[Depends(get_current_user)])

    test_app.include_router(AUTH_ROUTER)
    return test_app


app = _create_test_app()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("t09_tax_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_t09.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _auth_headers(username: str) -> dict[str, str]:
    with db() as c:
        token = create_token(
            username,
            SECRET_KEY,
            device_id="pytest-t09",
            user_agent="pytest",
            c=c,
        )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


def _seed_posted_gaji_with_statutory(
    c,
    *,
    kode: str = "GAJ-2610-001",
    periode: str = "2026-10",
    tanggal: str = "2026-10-31",
    branch_id: int = 20001,
    include_refund_emp: bool = True,
) -> None:
    """Siapkan 1 dokumen GAJI Posted lengkap dengan jurnal GL, PPh 21 (termasuk refund), & BPJS TK sub-akun."""
    jref = kode
    # Hitung total kredit liabilitas untuk jurnal seimbang
    # EMP-S1: PPh21 gross=100_000, refund=0; BPJS Kes EE=10_000, ER=40_000;
    #         BPJS TK JHT EE=20_000, ER=37_000; JP EE=10_000, ER=20_000; JKK ER=12_700; JKM ER=3_000
    # EMP-S2: PPh21 gross=0, refund=30_000 (sehingga PPh21 neto = 70_000)
    pph_s1 = 100_000
    kes_ee = 10_000
    kes_er = 40_000
    jht_ee = 20_000
    jht_er = 37_000
    jp_ee = 10_000
    jp_er = 20_000
    jkk_er = 12_700
    jkm_er = 3_000
    refund_s2 = 30_000 if include_refund_emp else 0

    c.execute(
        """INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, source_type, source_kode, branch_id, created_by)
           VALUES (?, ?, 'GAJI', 'Akrual Gaji Sintetik', 0, 'gaji_header', ?, ?, 'boss_admin')""",
        (jref, tanggal, kode, branch_id),
    )
    # Minimal seimbang: debit SYN-EXP-GAJI & SYN-PPH21 (refund), kredit liabilitas pajak/BPJS & SYN-HUT-GAJI
    total_credit = (
        pph_s1 + kes_ee + kes_er + jht_ee + jht_er + jp_ee + jp_er + jkk_er + jkm_er + 1_000_000
    )
    total_debit = total_credit - refund_s2
    jlines = [
        ("SYN-EXP-GAJI", total_debit, 0),
        ("SYN-PPH21", refund_s2, pph_s1),
        ("SYN-BPJS-KES", 0, kes_ee + kes_er),
        ("SYN-BPJS-JHT", 0, jht_ee + jht_er),
        ("SYN-BPJS-JP", 0, jp_ee + jp_er),
        ("SYN-BPJS-JKK", 0, jkk_er),
        ("SYN-BPJS-JKM", 0, jkm_er),
        ("SYN-HUT-GAJI", 0, 1_000_000),
    ]
    for idx, (coa_k, dr, cr) in enumerate(jlines, start=1):
        if dr == 0 and cr == 0:
            continue
        c.execute(
            "INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, keterangan, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 'Sintetik', ?)",
            (jref, idx, coa_k, dr, cr, branch_id),
        )

    c.execute(
        """INSERT INTO gaji_header(kode, periode, tanggal, status, journal_ref_posting_kode, branch_id, created_by)
           VALUES (?, ?, ?, 'Posted', ?, ?, 'boss_admin')""",
        (kode, periode, tanggal, jref, branch_id),
    )
    c.execute(
        """INSERT INTO gaji_lines(header_kode, id, employee_kode, gaji_pokok, pot_bpjs_kes, pot_bpjs_tk, pot_pph21, pph21_refund_sen, branch_id)
           VALUES (?, 1, 'EMP-S1', 1000000000, ?, ?, ?, 0, ?)""",
        (kode, kes_ee, jht_ee + jp_ee, pph_s1, branch_id),
    )
    c.execute(
        """INSERT INTO payroll_pph21_results
           (source_type, source_kode, line_id, person_type, person_kode, regulation_version, input_hash,
            status, is_void, posted_at, journal_ref_kode, metode_pajak, current_bruto_sen, current_dpp_sen,
            pot_pph21_sen, pph21_refund_sen, branch_id, gaji_header_kode)
           VALUES ('GAJI', ?, 1, 'EMPLOYEE', 'EMP-S1', 'PP58-2023', 'h1', 'Posted', 0, ?, ?, 'TER_BULANAN', 1000000000, 1000000000, ?, 0, ?, ?)""",
        (kode, tanggal, jref, pph_s1, branch_id, kode),
    )
    c.execute(
        """INSERT INTO payroll_bpjs_results
           (source_type, source_kode, line_id, person_type, person_kode, regulation_version, input_hash,
            status, is_void, posted_at, journal_ref_kode, bruto_bpjs_sen,
            pot_bpjs_kes_sen, pot_bpjs_tk_jht_sen, pot_bpjs_tk_jp_sen,
            pot_bpjs_kes_er_sen, pot_bpjs_tk_jht_er_sen, pot_bpjs_tk_jp_er_sen, pot_bpjs_tk_jkk_er_sen, pot_bpjs_tk_jkm_er_sen,
            branch_id, gaji_header_kode)
           VALUES ('GAJI', ?, 1, 'EMPLOYEE', 'EMP-S1', 'BPJS-2024', 'b1', 'Posted', 0, ?, ?, 1000000000, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (kode, tanggal, jref, kes_ee, jht_ee, jp_ee, kes_er, jht_er, jp_er, jkk_er, jkm_er, branch_id, kode),
    )
    if include_refund_emp:
        c.execute(
            """INSERT INTO gaji_lines(header_kode, id, employee_kode, gaji_pokok, pot_bpjs_kes, pot_bpjs_tk, pot_pph21, pph21_refund_sen, branch_id)
               VALUES (?, 2, 'EMP-S2', 600000000, 0, 0, 0, ?, ?)""",
            (kode, refund_s2, branch_id),
        )
        c.execute(
            """INSERT INTO payroll_pph21_results
               (source_type, source_kode, line_id, person_type, person_kode, regulation_version, input_hash,
                status, is_void, posted_at, journal_ref_kode, metode_pajak, current_bruto_sen, current_dpp_sen,
                pot_pph21_sen, pph21_refund_sen, branch_id, gaji_header_kode)
               VALUES ('GAJI', ?, 2, 'EMPLOYEE', 'EMP-S2', 'PP58-2023', 'h2', 'Posted', 0, ?, ?, 'PASAL_17_REKONSILIASI', 600000000, 600000000, 0, ?, ?, ?)""",
            (kode, tanggal, jref, refund_s2, branch_id, kode),
        )


def _seed_posted_upah_member_multiline(c, *, kode: str = "UPH-2610-001", periode: str = "2026-10", tanggal: str = "2026-10-20") -> None:
    """Siapkan dokumen UPAH dengan 2 baris untuk member_id=77 (tanpa worker_kode) untuk uji agregasi multi-line tanpa LIMIT 1."""
    jref = kode
    c.execute(
        """INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, source_type, source_kode, branch_id, created_by)
           VALUES (?, ?, 'UPAH', 'Akrual Upah Sintetik', 0, 'upah_header', ?, 20001, 'boss_admin')""",
        (jref, tanggal, kode),
    )
    # 2 baris masing-masing JHT EE=5_000, JHT ER=10_000, JP EE=3_000 -> total TK = 36_000
    c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES (?, 1, 'SYN-EXP-GAJI', 36000, 0, 20001)", (jref,))
    c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES (?, 2, 'SYN-BPJS-JHT', 0, 30000, 20001)", (jref,))
    c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES (?, 3, 'SYN-BPJS-JP', 0, 6000, 20001)", (jref,))

    c.execute(
        """INSERT INTO upah_header(kode, tanggal, group_id, cost_center, status, journal_ref_posting_kode, branch_id, created_by)
           VALUES (?, ?, 1, 'CC-SYN', 'Posted', ?, 20001, 'boss_admin')""",
        (kode, tanggal, jref),
    )
    for lid in (1, 2):
        c.execute(
            """INSERT INTO upah_lines(header_kode, id, member_id, worker_kode, upah_pokok, pot_bpjs_tk, branch_id)
               VALUES (?, ?, 77, NULL, 10000000, 8000, 20001)""",
            (kode, lid),
        )
        c.execute(
            """INSERT INTO payroll_bpjs_results
               (source_type, source_kode, line_id, person_type, person_kode, regulation_version, input_hash,
                status, is_void, posted_at, journal_ref_kode, bruto_bpjs_sen,
                pot_bpjs_tk_jht_sen, pot_bpjs_tk_jp_sen, pot_bpjs_tk_jht_er_sen, branch_id, upah_header_kode)
               VALUES ('UPAH', ?, ?, 'WORKER', '77', 'BPJS-2024', ?, 'Posted', 0, ?, ?, 10000000, 5000, 3000, 10000, 20001, ?)""",
            (kode, lid, f"u{lid}", tanggal, jref, kode),
        )


def test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name():
    """
    Siklus lengkap Preview -> Draft -> Post -> Void:
    - Kompensasi refund PPh 21 mengurangi neto PPh 21 dari 100.000 sen -> 70.000 sen
    - Agregasi multi-line BPJS TK tanpa LIMIT 1 (UPAH member_id=77 2 baris -> JHT 30.000 + JP 6.000)
    - Resolusi person_nama untuk labor_members (tidak NULL)
    - post_settlement_payment menyinkronkan tax_settlement_header.tanggal = payment_date
    - Jurnal GL seimbang zero-sum (debit == credit dalam integer sen)
    - Void non-destructive membentuk REV-... & mengembalikan kandidat preview
    """
    with db() as c:
        _seed_posted_gaji_with_statutory(c, kode="GAJ-2610-001", periode="2026-10", tanggal="2026-10-31")
        _seed_posted_upah_member_multiline(c, kode="UPH-2610-001", periode="2026-10", tanggal="2026-10-20")

        preview = get_settlement_preview(c, "2026-10", 20001)
        assert preview["metrics"]["total_pph21_gross_sen"] == 100_000
        assert preview["metrics"]["total_pph21_refund_sen"] == 30_000
        assert preview["metrics"]["total_pph21_sen"] == 70_000
        assert preview["metrics"]["total_bpjs_kes_sen"] == 50_000
        # GAJI TK (20k+37k+10k+20k+12.7k+3k = 102.700) + UPAH 2 baris (36.000) = 138.700
        assert preview["metrics"]["total_bpjs_tk_sen"] == 138_700
        assert preview["metrics"]["grand_total_sen"] == 258_700
        assert isinstance(preview["metrics"]["grand_total"], Decimal)

        # Buat Draft dengan custom kode dari klien (harus diabaikan, terbit kode resmi server)
        draft_res = create_settlement(
            c,
            TaxSettlementCreateBody(
                tanggal="2026-11-01",
                periode="2026-10",
                kode="HACK-CUSTOM-001",
                keterangan="Setoran Oktober",
                is_direct_post=False,
            ),
            "tax_payroll_op",
            20001,
        )
        assert draft_res["status"] == "Draft"
        assert draft_res["kode"] != "HACK-CUSTOM-001"
        kode = draft_res["kode"]

        # Preview ulang wajib kosong (kandidat sudah dikunci Draft)
        preview_after = get_settlement_preview(c, "2026-10", 20001)
        assert preview_after["lines"] == []

        # Cek resolusi person_nama member tim pada get_settlement
        detail = get_settlement(c, kode, 20001)
        member_lines = [l for l in detail["lines"] if l["source_type"] == "UPAH" and l["person_kode"] == "77"]
        assert len(member_lines) == 2
        assert all(l["person_nama"] == "Anggota Tim Tujuh Puluh Tujuh" for l in member_lines)

        # Post pembayaran di tanggal 2026-11-10
        post_res = post_settlement_payment(
            c, kode, "BNK-A", None, "tax_payroll_op", 20001,
            payment_date="2026-11-10", ntpn_billing="NTPN-2610-XYZ",
        )
        assert post_res["status"] == "Posted"
        assert post_res["tanggal"] == "2026-11-10"
        jnl_kode = post_res["journal_ref_posting_kode"]

        # Verifikasi tanggal header tersinkron ke payment_date
        tsh = c.execute("SELECT tanggal, status, link_01 FROM tax_settlement_header WHERE kode = ?", (kode,)).fetchone()
        assert tsh["tanggal"] == "2026-11-10"
        assert tsh["status"] == "Posted"
        assert tsh["link_01"] == "NTPN-2610-XYZ"

        # Verifikasi Jurnal GL Zero-Sum dan kecocokan 1:1 sub-akun BPJS TK (multi-line UPAH teragregasi penuh)
        jlines = c.execute("SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode = ?", (jnl_kode,)).fetchall()
        assert sum(r["debit"] for r in jlines) == sum(r["kredit"] for r in jlines) == 258_700
        by_coa = {r["coa_kode"]: (r["debit"], r["kredit"]) for r in jlines}
        assert by_coa["SYN-PPH21"] == (70_000, 0)
        assert by_coa["SYN-BPJS-KES"] == (50_000, 0)
        assert by_coa["SYN-BPJS-JHT"] == (57_000 + 30_000, 0)  # GAJI 57k + UPAH 2 baris 30k!
        assert by_coa["SYN-BPJS-JP"] == (30_000 + 6_000, 0)    # GAJI 30k + UPAH 2 baris 6k!
        assert by_coa["SYN-BPJS-JKK"] == (12_700, 0)
        assert by_coa["SYN-BPJS-JKM"] == (3_000, 0)
        assert by_coa["SYN-BANK-A"] == (0, 258_700)

        # Void settlement (non-destructive)
        void_res = void_settlement(c, kode, "Salah rekening bank", "tax_payroll_op", 20001)
        assert void_res["status"] == "Void"
        assert void_res["reversal_journal"] == f"REV-{jnl_kode}"

        # Baris header & lines tetap ada (non-destructive) dan kandidat preview pulih kembali
        assert c.execute("SELECT COUNT(*) AS n FROM tax_settlement_lines WHERE header_kode = ?", (kode,)).fetchone()["n"] == 4
        assert len(get_settlement_preview(c, "2026-10", 20001)["lines"]) == 4


def test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal():
    """
    Zero silent fallback:
    - Jika setting akun sub-komponen BPJS TK (JP) kosong saat sumber memakai sub-akun, wajib gagal HTTP 400
    - Jika dokumen berstatus Posted tidak memiliki journal_ref_posting_kode, void wajib gagal HTTP 409
    """
    with db() as c:
        _seed_posted_gaji_with_statutory(c, kode="GAJ-2610-002", periode="2026-10", tanggal="2026-10-31")
        draft = create_settlement(
            c,
            TaxSettlementCreateBody(tanggal="2026-11-02", periode="2026-10", is_direct_post=False),
            "boss_admin",
            20001,
        )
        kode = draft["kode"]

        # Kosongkan setting akun_hutang_bpjs_tk_jp -> tidak boleh diam-diam jatuh ke akun agregat/JHT
        c.execute("UPDATE settings SET value = '' WHERE key = 'akun_hutang_bpjs_tk_jp'")
        with pytest.raises(Exception) as exc:
            post_settlement_payment(c, kode, "BNK-A", None, "boss_admin", 20001, payment_date="2026-11-05")
        assert getattr(exc.value, "status_code", None) == 400
        assert "JP" in str(getattr(exc.value, "detail", ""))

        # Simulasikan dokumen korup Posted tanpa journal_ref_posting_kode -> harus tolak 409
        c.execute("UPDATE tax_settlement_header SET status = 'Posted', journal_ref_posting_kode = NULL WHERE kode = ?", (kode,))
        with pytest.raises(Exception) as exc2:
            void_settlement(c, kode, "Coba void tanpa jurnal", "boss_admin", 20001)
        assert getattr(exc2.value, "status_code", None) == 409


def test_t09_03_anti_double_settlement_and_payload_integrity():
    """
    Anti double-settlement & validasi payload manual:
    - Nominal negatif ditolak (422 di Pydantic / 400 di service)
    - Duplikasi key pada payload.lines ditolak (400)
    - Rekayasa nominal yang tidak cocok dengan data server ditolak (400)
    - Pengiriman manual baris yang sudah disetor ditolak (409)
    """
    with db() as c:
        _seed_posted_gaji_with_statutory(c, kode="GAJ-2610-003", periode="2026-10", tanggal="2026-10-31", include_refund_emp=False)
        preview = get_settlement_preview(c, "2026-10", 20001)
        valid_line = preview["lines"][0]

        # 1. Negative money via service (bypass Pydantic) ditolak HTTP 400 (no max(0, ...))
        class _RawLine:
            def model_dump(self):
                return {**valid_line, "pot_pph21_sen": -500}

        class _RawBody:
            tanggal = "2026-11-02"
            periode = "2026-10"
            keterangan = "Negatif"
            kode = None
            bank_account_kode = None
            sumber_dana_kode = None
            is_direct_post = False
            ntpn_billing = None
            lines = [_RawLine()]

        with pytest.raises(Exception) as exc_neg:
            create_settlement(c, _RawBody(), "boss_admin", 20001)
        assert getattr(exc_neg.value, "status_code", None) == 400

        # 2. Duplikasi baris dalam satu payload.lines ditolak HTTP 400
        dup_line = TaxSettlementLineCreate(**{k: valid_line[k] for k in TaxSettlementLineCreate.model_fields})
        with pytest.raises(Exception) as exc_dup:
            create_settlement(
                c,
                TaxSettlementCreateBody(tanggal="2026-11-02", periode="2026-10", lines=[dup_line, dup_line]),
                "boss_admin",
                20001,
            )
        assert getattr(exc_dup.value, "status_code", None) == 400

        # 3. Fabrikasi nominal pada payload.lines ditolak HTTP 400
        tampered = dup_line.model_copy(update={"pot_pph21_sen": dup_line.pot_pph21_sen + 1000})
        with pytest.raises(Exception) as exc_tamp:
            create_settlement(
                c,
                TaxSettlementCreateBody(tanggal="2026-11-02", periode="2026-10", lines=[tampered]),
                "boss_admin",
                20001,
            )
        assert getattr(exc_tamp.value, "status_code", None) == 400

        # 4. Buat settlement sah, lalu coba kirim ulang baris yang sama via manual payload.lines -> HTTP 409
        create_settlement(
            c,
            TaxSettlementCreateBody(tanggal="2026-11-02", periode="2026-10", lines=[dup_line]),
            "boss_admin",
            20001,
        )
        with pytest.raises(Exception) as exc_double:
            create_settlement(
                c,
                TaxSettlementCreateBody(tanggal="2026-11-03", periode="2026-10", lines=[dup_line]),
                "boss_admin",
                20001,
            )
        assert getattr(exc_double.value, "status_code", None) == 409


def test_t09_04_branch_isolation():
    """
    Isolasi cabang (branch_id):
    - Dokumen cabang 20001 tidak dapat diakses/diposting/di-void dari cabang 20002 (HTTP 404)
    - Rekening bank milik cabang 20002 tidak dapat dipakai cabang 20001 (HTTP 403)
    - Rekening bank universal (branch_id=0) diizinkan
    """
    with db() as c:
        _seed_posted_gaji_with_statutory(c, kode="GAJ-2610-004", periode="2026-10", tanggal="2026-10-31", branch_id=20001)
        draft = create_settlement(
            c,
            TaxSettlementCreateBody(tanggal="2026-11-02", periode="2026-10", is_direct_post=False),
            "boss_admin",
            20001,
        )
        kode = draft["kode"]

        # Cabang 20002 dilarang get/post/void dokumen cabang 20001
        for fn in (
            lambda: get_settlement(c, kode, 20002),
            lambda: post_settlement_payment(c, kode, "BNK-B", None, "boss_admin", 20002, payment_date="2026-11-05"),
            lambda: void_settlement(c, kode, "Lintas cabang", "boss_admin", 20002),
        ):
            with pytest.raises(Exception) as exc:
                fn()
            assert getattr(exc.value, "status_code", None) == 404

        # Cabang 20001 mencoba memakai bank cabang 20002 -> ditolak 403
        with pytest.raises(Exception) as exc_bank:
            post_settlement_payment(c, kode, "BNK-B", None, "boss_admin", 20001, payment_date="2026-11-05")
        assert getattr(exc_bank.value, "status_code", None) == 403

        # Rekening bank universal HQ (branch_id=0) sah dipakai
        ok_post = post_settlement_payment(c, kode, "BNK-HQ", None, "boss_admin", 20001, payment_date="2026-11-05")
        assert ok_post["status"] == "Posted"


def test_t09_05_period_lock_and_payroll_void_guards():
    """
    Guard Period Lock & Void Payroll (selaras Sunken Flaw #9 — DRAFT bebas period lock):
    - create_settlement (is_direct_post=True) pada tanggal periode LOCKED ditolak HTTP 400
    - void_settlement pada dokumen Posted yang periodenya sudah LOCKED ditolak HTTP 400
    - GajiService.del_gaji & UpahService.del_upah ditolak HTTP 409 bila sudah masuk settlement aktif,
      dan kembali diizinkan setelah settlement di-void.
    """
    with db() as c:
        _seed_posted_gaji_with_statutory(c, kode="GAJ-2610-005", periode="2026-10", tanggal="2026-10-31")
        _seed_posted_upah_member_multiline(c, kode="UPH-2610-005", periode="2026-10", tanggal="2026-10-20")

        # Kunci periode 2026-09 -> direct post (memposting GL) wajib ditolak HTTP 400
        c.execute("INSERT INTO period_lock(periode, status, branch_id) VALUES ('2026-09', 'LOCKED', 20001)")
        with pytest.raises(Exception) as exc_lock_create:
            create_settlement(
                c,
                TaxSettlementCreateBody(
                    tanggal="2026-09-30",
                    periode="2026-10",
                    is_direct_post=True,
                    bank_account_kode="BNK-A",
                ),
                "boss_admin",
                20001,
            )
        assert getattr(exc_lock_create.value, "status_code", None) == 400

        # Buat & Post di periode terbuka 2026-11
        res = create_settlement(
            c,
            TaxSettlementCreateBody(
                tanggal="2026-11-05", periode="2026-10",
                is_direct_post=True, bank_account_kode="BNK-A",
            ),
            "boss_admin",
            20001,
        )
        kode = res["kode"]

        # Selama settlement aktif (Posted/Draft), void gaji/upah wajib ditolak 409
        with pytest.raises(Exception) as exc_vg:
            GajiService.del_gaji(c, "GAJ-2610-005", actor="boss_admin")
        assert getattr(exc_vg.value, "status_code", None) == 409

        with pytest.raises(Exception) as exc_vu:
            UpahService.del_upah(c, "UPH-2610-005", actor="boss_admin")
        assert getattr(exc_vu.value, "status_code", None) == 409

        # Kunci periode 2026-11 -> void_settlement wajib ditolak 400
        c.execute("INSERT INTO period_lock(periode, status, branch_id) VALUES ('2026-11', 'LOCKED', 20001)")
        with pytest.raises(Exception) as exc_lock_void:
            void_settlement(c, kode, "Periode sudah dikunci", "boss_admin", 20001)
        assert getattr(exc_lock_void.value, "status_code", None) == 400

        # Buka kembali 2026-11 -> void settlement berhasil -> void gaji & upah berhasil
        c.execute("UPDATE period_lock SET status = 'OPEN' WHERE periode = '2026-11' AND branch_id = 20001")
        void_settlement(c, kode, "Pembetulan", "boss_admin", 20001)
        assert GajiService.del_gaji(c, "GAJ-2610-005", actor="boss_admin")["ok"] is True
        assert UpahService.del_upah(c, "UPH-2610-005", actor="boss_admin")["ok"] is True


def test_t09_06_rbac_user_permissions_and_input_validation(client):
    """
    RBAC 100% berbasis user_permissions & validasi input HTTP:
    - Kasir (hanya reports.can_view=1): GET /settlements* = 200, POST /settlements* = 403
    - User non-reserved ber-izin payroll (tax_payroll_op): GET & POST /settlements* = 200, POST /rates = 403
    - Mandor Lapangan: GET & POST /settlements* = 403
    - Format periode/tanggal/reason/nominal invalid ditolak 422 (dan bulan 13 -> 400)
    """
    with db() as c:
        _seed_posted_gaji_with_statutory(c, kode="GAJ-2610-006", periode="2026-10", tanggal="2026-10-31")

    kasir_h = _auth_headers("kasir_ro")
    payroll_h = _auth_headers("tax_payroll_op")
    mandor_h = _auth_headers("mandor_field")

    # 1. Mandor Lapangan ditolak mutlak
    assert client.get("/api/tax/settlements", headers=mandor_h).status_code == 403
    assert client.get("/api/tax/settlements/preview?periode=2026-10", headers=mandor_h).status_code == 403
    assert client.post("/api/tax/settlements", headers=mandor_h, json={"tanggal": "2026-11-05", "periode": "2026-10"}).status_code == 403

    # 2. Kasir (read-only reports) bisa GET, ditolak POST
    assert client.get("/api/tax/settlements", headers=kasir_h).status_code == 200
    assert client.get("/api/tax/settlements/preview?periode=2026-10", headers=kasir_h).status_code == 200
    r_kasir_post = client.post(
        "/api/tax/settlements",
        headers=kasir_h,
        json={"tanggal": "2026-11-05", "periode": "2026-10"},
    )
    assert r_kasir_post.status_code == 403

    # 3. Operator dengan izin tulis payroll (tanpa admin): GET & POST settlement lolos, master /rates tetap 403
    assert client.get("/api/tax/settlements/preview?periode=2026-10", headers=payroll_h).status_code == 200
    r_create = client.post(
        "/api/tax/settlements",
        headers=payroll_h,
        json={"tanggal": "2026-11-05", "periode": "2026-10", "is_direct_post": False},
    )
    assert r_create.status_code == 200, r_create.text
    kode = r_create.json()["kode"]

    assert client.get(f"/api/tax/settlements/{kode}", headers=payroll_h).status_code == 200
    r_post = client.post(
        f"/api/tax/settlements/{kode}/post",
        headers=payroll_h,
        json={"bank_account_kode": "BNK-A", "tanggal": "2026-11-06"},
    )
    assert r_post.status_code == 200, r_post.text

    r_void = client.post(
        f"/api/tax/settlements/{kode}/void",
        headers=payroll_h,
        json={"reason": "Uji RBAC operator payroll"},
    )
    assert r_void.status_code == 200, r_void.text

    # Master /api/tax/rates tetap terkunci ke modul admin
    r_master = client.post(
        "/api/tax/rates",
        headers=payroll_h,
        json={"kode": "TST-RATE", "nama": "Tes", "jenis": "PPH", "tarif_bp": 200, "coa_kode": "SYN-PPH21", "berlaku_mulai": "2026-01-01"},
    )
    assert r_master.status_code == 403

    # 4. Validasi input invalid
    assert client.get("/api/tax/settlements/preview?periode=202610", headers=payroll_h).status_code == 422
    assert client.get("/api/tax/settlements/preview?periode=2026-13", headers=payroll_h).status_code == 400
    assert client.post("/api/tax/settlements", headers=payroll_h, json={"tanggal": "2026-02-30", "periode": "2026-10"}).status_code == 422
    assert client.post(
        "/api/tax/settlements",
        headers=payroll_h,
        json={
            "tanggal": "2026-11-05",
            "periode": "2026-10",
            "lines": [{"source_type": "GAJI", "source_kode": "X", "person_kode": "Y", "pot_pph21_sen": -1}],
        },
    ).status_code == 422
    assert client.post(f"/api/tax/settlements/{kode}/void", headers=payroll_h, json={"reason": "   "}).status_code == 422


def test_t09_07_commercial_tax_summary_signed_offset_not_abs():
    """
    gl_engine/reports.py commercial_tax_summary (F-53):
    Baris offset/reversal negatif pada tax_ledger_entries harus MENGURANGI total COA,
    bukan dibalik tanda oleh abs(tax_sen).
    """
    with db() as c:
        c.execute(
            """INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, source_type, source_kode, branch_id, created_by)
               VALUES ('JNL-PI-01', '2026-11-05', 'KM', 'Pelunasan PPh 23', 0, 'payment_in_header', 'PAY-01', 20001, 'boss_admin')"""
        )
        c.execute(
            """INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, bank_account_kode, nominal_total, status, journal_kode, branch_id)
               VALUES ('PAY-01', '2026-11-05', 'CUST-SYN', 'TRANSFER', 'BNK-A', 1000000, 'POSTED', 'JNL-PI-01', 20001)"""
        )
        # Entri positif +100.000 sen dan entri offset negatif -40.000 sen pada COA SYN-PPH23-PRE
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": "BP-01",
                "modul_sumber": "sales_payment_wht",
                "partner_kode": "CUST-SYN",
                "dpp_sen": 5000000,
                "tarif_bps": 200,
                "tax_nominal_sen": 100000,
                "tax_jenis_kode": "PPH",
                "branch_id": 20001,
                "link_01": "PAY-01",
                "link_02": json.dumps({"pph_jenis": "PPH_23", "pph_coa_kode": "SYN-PPH23-PRE"}),
            },
        )
        record_tax_ledger_entry(
            c,
            {
                "no_dokumen": "ADJ-BP-01",
                "modul_sumber": "sales_payment_wht",
                "partner_kode": "CUST-SYN",
                "dpp_sen": -2000000,
                "tarif_bps": 200,
                "tax_nominal_sen": -40000,
                "tax_jenis_kode": "PPH",
                "branch_id": 20001,
                "link_01": "PAY-01",
                "link_02": json.dumps({"pph_jenis": "PPH_23", "pph_coa_kode": "SYN-PPH23-PRE"}),
            },
            allow_offset=True,
        )

        summary = commercial_tax_summary(
            c, start_date="2026-11-01", end_date="2026-11-30", branch_id=20001
        )
        recon_map = {r["coa_kode"]: r for r in summary["reconciliation"]}
        # Sebelum fix: abs(100000) + abs(-40000) = 140000. Sesudah fix: 100000 + (-40000) = 60000.
        assert recon_map["SYN-PPH23-PRE"]["commercial_tax_sen"] == 60000
