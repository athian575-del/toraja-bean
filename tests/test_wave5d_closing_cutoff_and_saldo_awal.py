import sqlite3
from contextlib import contextmanager
from decimal import Decimal

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

import core as core_pkg
import core.auth as auth_mod
import core.db_adapter as da
import core.reconciliation_service as recon_mod
import core.utils as utils_mod
from core.db_adapter import _SQLiteAdapter
from gl_engine.reports import trial_balance
from migrations.runner import _create_database
import routes.annual_closing_routes as ac_mod
import routes.period_routes as pr_mod
import routes.reports_api as rep_mod
import routes.saldo_awal_api as sa_mod


BRANCH_SYN = 88401
OTHER_BRANCH_SYN = 88402


def _setup_synthetic_db(monkeypatch):
    """Bangun DB in-memory 100% Zero-Seed (_create_database saja, 0 _seed_data)."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.commit()

    @contextmanager
    def mem_db():
        a = _SQLiteAdapter(conn)
        try:
            yield a
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    for mod in (core_pkg, da, auth_mod, recon_mod, sa_mod, pr_mod, ac_mod, rep_mod):
        if hasattr(mod, "db"):
            monkeypatch.setattr(mod, "db", mem_db)

    with mem_db() as c:
        c.execute("INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (0, 'SYS-ROOT', 'Root', 0)")
        c.execute("INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (?, 'CAB-88A', 'Cabang Sintetik A', 1)", (BRANCH_SYN,))
        c.execute("INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (?, 'CAB-88B', 'Cabang Sintetik B', 1)", (OTHER_BRANCH_SYN,))

        settings_rows = [
            ("current_branch_id", str(BRANCH_SYN)),
            ("head_branch_id", str(BRANCH_SYN)),
            ("entity_legal_type", "PRIBADI"),
            ("akun_hutang", "2910-Z"),
            ("akun_piutang", "1920-Z"),
            ("akun_kas_kecil", "1930-Z"),
            ("akun_kasbon", "1940-Z"),
            ("akun_kasbon_karyawan", "1940-Z"),
            ("akun_kasbon_tukang", "1940-Z"),
            ("akun_modal_pemilik", "3910-Z"),
            ("akun_prive_pemilik", "3920-Z"),
            ("akun_laba_rugi_tahun_berjalan", "3930-Z"),
            ("inv_enabled", "1"),
            ("inv_coa_persediaan", "1950-Z"),
            ("inv_coa_hpp", "5910-Z"),
        ]
        for k, v in settings_rows:
            c.execute("INSERT INTO settings(key, value) VALUES (?, ?)", (k, v))

        c.execute("INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES ('KARYAWAN', 'Karyawan', 'akun_kasbon_karyawan')")
        c.execute("INSERT INTO personnel_types(kode, label, settings_key_kasbon) VALUES ('TUKANG', 'Tukang', 'akun_kasbon_tukang')")
        c.execute("INSERT INTO module_registry(module_key, label, is_active, branch_id) VALUES ('coa_saldo_awal', 'Saldo Awal', 1, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO module_registry(module_key, label, is_active, branch_id) VALUES ('settings', 'Pengaturan', 1, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO module_registry(module_key, label, is_active, branch_id) VALUES ('reports', 'Laporan', 1, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) VALUES ('journal', 'Jurnal', 'ZJR', 3, 'monthly', 'journal_header', 'kode')")
        c.execute("INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) VALUES ('annual_closing', 'Annual Closing', 'ZAC', 3, 'monthly', 'annual_closings', 'kode')")
        c.execute("INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name) VALUES ('bank_reconciliation', 'Rekon Bank', 'ZBR', 3, 'monthly', 'bank_reconciliation_header', 'kode')")

        cats = [
            ("ZC-A", "Aset Sintetik", "D", "BS", 1),
            ("ZC-L", "Liabilitas Sintetik", "K", "BS", 2),
            ("ZC-E", "Ekuitas Sintetik", "K", "BS", 3),
            ("ZC-R", "Pendapatan Sintetik", "K", "PL", 4),
            ("ZC-X", "Beban Sintetik", "D", "PL", 5),
        ]
        cat_ids = {}
        for ck, cn, nb, rt, ur in cats:
            cat_ids[ck] = c.execute(
                "INSERT INTO coa_categories(kode, nama, normal_balance, report_type, urutan, branch_id) VALUES (?,?,?,?,?,?) RETURNING id",
                (ck, cn, nb, rt, ur, BRANCH_SYN),
            ).scalar()

        coas = [
            ("1910-Z", "Bank Z", cat_ids["ZC-A"], 0, 1, None),
            ("1920-Z", "Piutang Z", cat_ids["ZC-A"], 0, 1, None),
            ("1930-Z", "Kas Kecil Z", cat_ids["ZC-A"], 0, 1, None),
            ("1940-Z", "Kasbon Z", cat_ids["ZC-A"], 0, 1, None),
            ("1950-Z", "Persediaan Z", cat_ids["ZC-A"], 0, 1, None),
            ("1999-Z", "Aset Nonaktif Z", cat_ids["ZC-A"], 0, 0, None),
            ("2910-Z", "Hutang Z", cat_ids["ZC-L"], 0, 1, None),
            ("3910-Z", "Modal Pemilik Z", cat_ids["ZC-E"], 0, 1, None),
            ("3920-Z", "Prive Pemilik Z", cat_ids["ZC-E"], 1, 1, "ROLE_EQUITY_PRIVE"),
            ("3930-Z", "Laba Berjalan Z", cat_ids["ZC-E"], 0, 1, None),
            ("4910-Z", "Pendapatan Z", cat_ids["ZC-R"], 0, 1, None),
            ("5910-Z", "HPP Z", cat_ids["ZC-X"], 0, 1, None),
        ]
        for ck, cn, cid, ic, ia, anc in coas:
            c.execute(
                "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) VALUES (?,?,?,1,?,?,?,?)",
                (ck, cn, cid, ic, ia, anc, BRANCH_SYN),
            )

        c.execute("INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, branch_id) VALUES ('ZBNK-01', 'Bank Z', '9001', 'Rek Z', '1910-Z', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO vendors(kode, nama, branch_id) VALUES ('ZVEND-01', 'Vendor Z', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO customers(kode, nama, branch_id) VALUES ('ZCUST-01', 'Customer Z', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO cost_centers(kode, nama, branch_id) VALUES ('ZPRJ-01', 'Proyek Z', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO payment_methods(kode, label, is_active) VALUES ('ZPM', 'Tunai Z', 1)")
        c.execute("INSERT INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, branch_id) VALUES ('ZICAT', 'Kat Inv Z', '1950-Z', '5910-Z', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_locations(kode, nama, branch_id) VALUES ('ZLOC-01', 'Gudang Z', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_items(kode, nama, category_kode, satuan, branch_id) VALUES ('ZITM-01', 'Barang Z', 'ZICAT', 'unit', ?)", (BRANCH_SYN,))

    return mem_db, conn


def _make_saldo_awal_client(user_holder: dict):
    app = FastAPI()
    app.include_router(sa_mod.router, dependencies=[Depends(auth_mod.require_module("coa_saldo_awal"))])
    app.dependency_overrides[auth_mod.get_current_user] = lambda: user_holder["user"]
    return TestClient(app)


# ─────────────────────────────────────────────────────────────────────────────
# F-05B-03: Lookup Saldo Awal (YYYY -> YYYY-01), Lock Pending, & Unlock API
# ─────────────────────────────────────────────────────────────────────────────

def test_f05b03_saldo_awal_yyyy01_parity_and_priority_no_double_count(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        # Hanya YYYY-01 tersedia untuk 1910-Z, 3910-Z, 3920-Z
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "1910-Z", "2026-01", 250000, 0))
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "3910-Z", "2026-01", 0, 290000))
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "3920-Z", "2026-01", 40000, 0))

        # 1. trial_balance bulanan (05 & 09) membaca YYYY-01 sama persis dengan tahunan
        tb_m5 = {r["kode"]: r for r in trial_balance(c, "2026", "05", branch_id=BRANCH_SYN)}
        tb_m9 = {r["kode"]: r for r in trial_balance(c, "2026", "09", branch_id=BRANCH_SYN)}
        tb_ann = {r["kode"]: r for r in trial_balance(c, "2026", None, branch_id=BRANCH_SYN)}
        assert tb_m5["1910-Z"]["saldo_awal"] == Decimal("2500")
        assert tb_m9["1910-Z"]["saldo_awal"] == Decimal("2500")
        assert tb_ann["1910-Z"]["saldo_awal"] == Decimal("2500")

        # 2. period_routes checklist membaca YYYY-01
        chk = pr_mod.evaluate_period_checklist(c, "2026-01", BRANCH_SYN, skip_calendar_guard=True)
        assert chk["tb_cumulative_dr"] == 290000
        assert chk["tb_cumulative_cr"] == 290000
        assert chk["is_cumulative_tb_balanced"] is True

        # 3. annual_closing_routes prive & rollover membaca YYYY-01
        assert ac_mod._compute_prive_net_debit_sen(c, "3920-Z", 2026, BRANCH_SYN) == 40000
        roll_cnt = ac_mod._rollover_balance_sheet_to_next_year(c, 2026, BRANCH_SYN, "ZAC-26-Y01", "owner_z", "2026-12-31 23:59:59")
        assert roll_cnt == 3
        roll_1910 = c.execute("SELECT debit, kredit FROM saldo_awal WHERE branch_id=? AND coa_kode='1910-Z' AND periode='2027'", (BRANCH_SYN,)).fetchone()
        assert int(roll_1910["debit"]) == 250000 and int(roll_1910["kredit"]) == 0
        c.execute("DELETE FROM saldo_awal WHERE branch_id=? AND periode='2027'", (BRANCH_SYN,))

        # 4. reconciliation_service membaca YYYY-01
        rep = recon_mod.get_reconciliation_report(c, account_id=1, periode="2026-01", branch_id=BRANCH_SYN)
        assert rep["summary"]["book_opening_balance_sen"] == 250000

        # 5. Prioritas YYYY menang atas YYYY-01 tanpa double-counting
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "1910-Z", "2026", 310000, 0))
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "3910-Z", "2026", 0, 350000))
        assert utils_mod.get_saldo_awal_totals_sen(c, BRANCH_SYN, "2026", "1910-Z") == (310000, 0)
        assert utils_mod.get_saldo_awal_totals_sen(c, BRANCH_SYN, "2026", "3920-Z") == (40000, 0)
        assert utils_mod.get_saldo_awal_totals_sen(c, BRANCH_SYN, "2026") == (350000, 350000)

        tb_m5_override = {r["kode"]: r for r in trial_balance(c, "2026", "05", branch_id=BRANCH_SYN)}
        assert tb_m5_override["1910-Z"]["saldo_awal"] == Decimal("3100")


def test_f05b03_check_annual_period_lock_rejects_pending_and_locked(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-03', ?, 'PENDING_APPROVAL')", (BRANCH_SYN,))
        with pytest.raises(HTTPException) as exc_p:
            utils_mod.check_annual_period_lock(c, "2026", BRANCH_SYN, must_all_locked=False)
        assert exc_p.value.status_code == 400

        c.execute("UPDATE period_lock SET status='LOCKED' WHERE periode='2026-03' AND branch_id=?", (BRANCH_SYN,))
        with pytest.raises(HTTPException) as exc_l:
            utils_mod.check_annual_period_lock(c, "2026", BRANCH_SYN, must_all_locked=False)
        assert exc_l.value.status_code == 400

        c.execute("UPDATE period_lock SET status='OPEN' WHERE periode='2026-03' AND branch_id=?", (BRANCH_SYN,))
        utils_mod.check_annual_period_lock(c, "2026", BRANCH_SYN, must_all_locked=False)


def test_f05b03_saldo_awal_unlock_endpoint_and_annual_closing_guards(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    user_holder = {"user": {"username": "owner_z", "role": "owner"}}
    client = _make_saldo_awal_client(user_holder)

    # Batch initial saldo awal & lock
    r1 = client.post("/api/saldo-awal/batch", json={
        "periode": "2026",
        "items": [
            {"coa_kode": "1910-Z", "debit": "5000.00", "kredit": "0.00"},
            {"coa_kode": "3910-Z", "debit": "0.00", "kredit": "5000.00"},
        ],
    })
    assert r1.status_code == 200
    r_lock = client.post("/api/saldo-awal/lock?periode=2026")
    assert r_lock.status_code == 200

    # Role tanpa izin period_unlock ditolak 403
    with mem_db() as c:
        c.execute("INSERT INTO users(username, nama, role, is_active, branch_id) VALUES ('TPL:ViewerZ', 'ViewerZ', 'template', 0, ?)", (BRANCH_SYN,))
        uid = c.execute("SELECT id FROM users WHERE username='TPL:ViewerZ'").scalar()
        c.execute("INSERT INTO user_permissions(user_id, module_key, branch_id, can_view, can_create) VALUES (?, 'coa_saldo_awal', ?, 1, 1)", (uid, BRANCH_SYN))
    user_holder["user"] = {"username": "staff_z", "role": "ViewerZ"}
    r_forbid = client.post("/api/saldo-awal/unlock?periode=2026", json={"unlock_reason": "Alasan cukup panjang dari staff"})
    assert r_forbid.status_code == 403

    user_holder["user"] = {"username": "owner_z", "role": "owner"}
    # Alasan < 10 karakter ditolak 400
    r_short = client.post("/api/saldo-awal/unlock?periode=2026", json={"unlock_reason": "   pendek  "})
    assert r_short.status_code == 400

    # Ditolak jika ada bulan PENDING_APPROVAL atau LOCKED
    with mem_db() as c:
        c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-01', ?, 'PENDING_APPROVAL')", (BRANCH_SYN,))
    r_pend = client.post("/api/saldo-awal/unlock?periode=2026", json={"unlock_reason": "Koreksi saldo awal tahun fiskal"})
    assert r_pend.status_code == 400

    with mem_db() as c:
        c.execute("UPDATE period_lock SET status='OPEN' WHERE periode='2026-01' AND branch_id=?", (BRANCH_SYN,))
        c.execute("INSERT INTO annual_closings(kode, fiscal_year, branch_id, status) VALUES ('ZAC-26', 2026, ?, 'PENDING_APPROVAL')", (BRANCH_SYN,))
    r_ac = client.post("/api/saldo-awal/unlock?periode=2026", json={"unlock_reason": "Koreksi saldo awal tahun fiskal"})
    assert r_ac.status_code == 400

    # Juga ditolak pada post/del/lock saat annual closing aktif
    r_lock_ac = client.post("/api/saldo-awal/lock?periode=2026")
    assert r_lock_ac.status_code == 400

    # Bersihkan annual closing -> unlock sukses + audit trail + bisa edit lagi
    with mem_db() as c:
        c.execute("DELETE FROM annual_closings WHERE kode='ZAC-26'")
    r_ok = client.post("/api/saldo-awal/unlock?periode=2026", json={"unlock_reason": "Koreksi saldo awal disetujui direksi"})
    assert r_ok.status_code == 200
    assert r_ok.json()["locked"] is False

    with mem_db() as c:
        audit = c.execute(
            "SELECT new_value FROM audit_log WHERE table_name='settings' AND record_id=? ORDER BY id DESC LIMIT 1",
            (f"saldo_awal_locked:{BRANCH_SYN}:2026",),
        ).fetchone()
        assert audit is not None
        assert "Koreksi saldo awal disetujui direksi" in audit["new_value"]

    r_edit = client.post("/api/saldo-awal/batch", json={
        "periode": "2026",
        "items": [
            {"coa_kode": "1910-Z", "debit": "6000.00", "kredit": "0.00"},
            {"coa_kode": "3910-Z", "debit": "0.00", "kredit": "6000.00"},
        ],
    })
    assert r_edit.status_code == 200


# ─────────────────────────────────────────────────────────────────────────────
# F-05B-10: Checklist Proyek, Bank Recon FINALIZED (Opsi 4B), & Tanggal Akhir Bulan
# ─────────────────────────────────────────────────────────────────────────────

def test_f05b10_checklist_kwitansi_addendum_bank_recon_and_feb_end_date(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-01', ?, 'LOCKED')", (BRANCH_SYN,))
        c.execute("INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) VALUES ('ZKWT-1', '2026-02-10', 'ZPRJ-01', 'ZCUST-01', 'TERMIN', 10000, 0, 10000, 10000, 'DRAFT', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO project_contract_addendums(kode, cost_center, adendum_ke, tanggal, tipe, nominal_perubahan_sen, status, branch_id) VALUES ('ZADD-1', 'ZPRJ-01', 1, '2026-02-12', 'KERJA_TAMBAH', 50000, 'DRAFT', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, ref_module, ref_kode, posted_at, branch_id) VALUES ('ZBS-01', 1, '2026-02-15', 'Setoran Z', 5000, 'CR', 5000, 'POSTED', '2026-02', 'manual', 'ZREF-1', '2026-02-15 09:00:00', ?)", (BRANCH_SYN,))

        captured_as_of = []
        orig_kasbon = pr_mod.ReportRepository.kasbon_outstanding

        def spy_kasbon(cur, as_of_date=None, **kw):
            captured_as_of.append(as_of_date)
            return orig_kasbon(cur, as_of_date=as_of_date, **kw)

        monkeypatch.setattr(pr_mod.ReportRepository, "kasbon_outstanding", staticmethod(spy_kasbon))

        chk = pr_mod.evaluate_period_checklist(c, "2026-02", BRANCH_SYN, skip_calendar_guard=True)
        assert chk["can_lock"] is False
        assert chk["metrics"]["draft_kwitansi"] == 1
        assert chk["metrics"]["draft_contract_addendums"] == 1
        assert chk["metrics"]["unfinalized_bank_reconciliations"] == 1
        assert captured_as_of == ["2026-02-28"]
        assert any("Kwitansi Proyek berstatus DRAFT" in b for b in chk["blockers"])
        assert any("FINALIZED" in b for b in chk["blockers"])
        assert not any("Adendum" in b for b in chk["blockers"])
        assert any("Adendum" in w for w in chk["warnings"])

        # Post/void kwitansi & finalisasi rekonsiliasi bank -> adendum DRAFT tetap tidak memblokir!
        c.execute("UPDATE kwitansi SET status='VOID' WHERE kode='ZKWT-1'")
        c.execute(
            "INSERT INTO bank_reconciliation_header(kode, account_id, periode, period_start, period_end, status, prepared_at, prepared_by, branch_id) "
            "VALUES ('ZBR-01', 1, '2026-02', '2026-02-01', '2026-02-28', 'FINALIZED', '2026-02-28 18:00:00', 'owner_z', ?)",
            (BRANCH_SYN,),
        )
        chk_after = pr_mod.evaluate_period_checklist(c, "2026-02", BRANCH_SYN, skip_calendar_guard=True)
        assert chk_after["can_lock"] is True
        assert chk_after["metrics"]["draft_kwitansi"] == 0
        assert chk_after["metrics"]["draft_contract_addendums"] == 1
        assert chk_after["metrics"]["unfinalized_bank_reconciliations"] == 0

        # Bulan tanpa bank_statements (0 baris) -> lolos tanpa blocker bank recon
        c.execute("UPDATE period_lock SET status='LOCKED' WHERE periode='2026-01' AND branch_id=?", (BRANCH_SYN,))
        c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-02', ?, 'LOCKED')", (BRANCH_SYN,))
        chk_m3 = pr_mod.evaluate_period_checklist(c, "2026-03", BRANCH_SYN, skip_calendar_guard=True)
        assert chk_m3["can_lock"] is True
        assert chk_m3["metrics"]["unfinalized_bank_reconciliations"] == 0


def test_f05b10_annual_preconditions_light_catches_kwitansi_payroll_tax_draft(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        for m in range(1, 13):
            c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'LOCKED')", (f"2026-{m:02d}", BRANCH_SYN))
        c.execute("INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) VALUES ('ZKWT-DR', '2026-06-01', 'ZPRJ-01', 'ZCUST-01', 'TERMIN', 1000, 0, 1000, 1000, 'DRAFT', ?)", (BRANCH_SYN,))
        with pytest.raises(HTTPException) as ex:
            ac_mod._validate_annual_preconditions_light(c, 2026, BRANCH_SYN)
        assert ex.value.status_code == 400


# ─────────────────────────────────────────────────────────────────────────────
# F-05B-11: Cut-off Void Pembayaran AP & Isolasi Cabang AP/AR
# ─────────────────────────────────────────────────────────────────────────────

def test_f05b11_ap_payment_cross_month_void_cutoff_and_branch_isolation(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        for m in range(1, 9):
            c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'LOCKED')", (f"2026-{m:02d}", BRANCH_SYN))

        # Faktur AP 2026-09 Rp 500 (50000 sen)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode) VALUES ('ZJ-PI1', '2026-09-10', 'PURCHASE', 'PI', 0, ?, 'purchase_invoices', 'ZZPI-901')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-PI1', 1, '5910-Z', 50000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-PI1', 2, '2910-Z', 0, 50000, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, journal_kode, branch_id) VALUES ('ZZPI-901', '2026-09-10', 'ZVEND-01', 50000, 0, 50000, 'OUTSTANDING', 'ZJ-PI1', ?)", (BRANCH_SYN,))

        # Pembayaran AP di 2026-09, lalu di-VOID pada 2026-10
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode) VALUES ('ZJ-PO1', '2026-09-20', 'PURCHASE_PAYMENT', 'PO', 1, ?, 'payment_out_header', 'ZZPO-901')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-PO1', 1, '2910-Z', 50000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-PO1', 2, '1910-Z', 0, 50000, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode, reversal_of_kode) VALUES ('ZJ-PO1-R', '2026-10-04', 'PURCHASE_PAYMENT', 'REV PO', 0, ?, 'payment_out_reversal', 'ZZPO-901', 'ZJ-PO1')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-PO1-R', 1, '1910-Z', 50000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-PO1-R', 2, '2910-Z', 0, 50000, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, nominal_total, journal_kode, status, branch_id) VALUES ('ZZPO-901', '2026-09-20', 'ZVEND-01', 'ZPM', 50000, 'ZJ-PO1', 'VOID', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) VALUES ('ZZPO-901', 1, 'ZZPI-901', 50000, ?)", (BRANCH_SYN,))

        # Pembayaran cabang lain ke faktur yang sama tidak boleh mencemari SL cabang aktif
        c.execute("INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) VALUES ('ZZPO-OTH', '2026-09-21', 'ZVEND-01', 'ZPM', 50000, 'POSTED', ?)", (OTHER_BRANCH_SYN,))
        c.execute("INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) VALUES ('ZZPO-OTH', 1, 'ZZPI-901', 50000, ?)", (OTHER_BRANCH_SYN,))

        chk_09 = pr_mod.evaluate_period_checklist(c, "2026-09", BRANCH_SYN, skip_calendar_guard=True)
        assert chk_09["metrics"]["ap_subledger_sen"] == 0
        assert chk_09["metrics"]["ap_gl_sen"] == 0
        assert chk_09["metrics"]["ap_sl_gl_variance"] == 0

        c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-09', ?, 'LOCKED')", (BRANCH_SYN,))
        chk_10 = pr_mod.evaluate_period_checklist(c, "2026-10", BRANCH_SYN, skip_calendar_guard=True)
        assert chk_10["metrics"]["ap_subledger_sen"] == 50000
        assert chk_10["metrics"]["ap_gl_sen"] == 50000
        assert chk_10["metrics"]["ap_sl_gl_variance"] == 0


# ─────────────────────────────────────────────────────────────────────────────
# F-04-04: Mutasi Persediaan Ber-Prefix Non-Konvensional Void Lintas Bulan
# ─────────────────────────────────────────────────────────────────────────────

def test_f0404_inventory_custom_prefix_cross_month_void(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        for m in range(1, 9):
            c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'LOCKED')", (f"2026-{m:02d}", BRANCH_SYN))

        # 1. Pembelian dengan kode sintetik ZZBUY-001 & ref_dokumen CUSTOMBUY-ZZBUY-001 (void bulan 10)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode) VALUES ('ZJ-B1', '2026-09-05', 'PURCHASE', 'Buy', 1, ?, 'purchase_invoices', 'ZZBUY-001')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-B1', 1, '1950-Z', 80000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-B1', 2, '1910-Z', 0, 80000, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode, reversal_of_kode) VALUES ('ZJ-B1-R', '2026-10-05', 'PURCHASE', 'Rev Buy', 0, ?, 'purchase_invoices_void', 'ZZBUY-001', 'ZJ-B1')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-B1-R', 1, '1910-Z', 80000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-B1-R', 2, '1950-Z', 0, 80000, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_movements(kode, tgl_transaksi, jenis, ref_dokumen, status, location_kode, void_at, branch_id) VALUES ('ZMV-B1', '2026-09-05', 'IN', 'CUSTOMBUY-ZZBUY-001', 'VOID', 'ZLOC-01', '2026-10-05 11:00:00', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_movement_lines(header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) VALUES ('ZMV-B1', 1, 'ZITM-01', 2, 40000, 80000, 'ZLOC-01', ?)", (BRANCH_SYN,))

        # 2. Penjualan dengan kode sintetik ZZSEL-001 & ref_dokumen CUSTOMSEL-ZZSEL-001 (void bulan 10)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode) VALUES ('ZJ-S1', '2026-09-12', 'SALES', 'Sell', 1, ?, 'sales_invoices', 'ZZSEL-001')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-S1', 1, '5910-Z', 30000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-S1', 2, '1950-Z', 0, 30000, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode, reversal_of_kode) VALUES ('ZJ-S1-R', '2026-10-08', 'SALES', 'Rev Sell', 0, ?, 'sales_invoices_void', 'ZZSEL-001', 'ZJ-S1')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-S1-R', 1, '1950-Z', 30000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-S1-R', 2, '5910-Z', 0, 30000, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_movements(kode, tgl_transaksi, jenis, ref_dokumen, status, location_kode, void_at, branch_id) VALUES ('ZMV-S1', '2026-09-12', 'OUT', 'CUSTOMSEL-ZZSEL-001', 'VOID', 'ZLOC-01', '2026-10-08 11:00:00', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_movement_lines(header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) VALUES ('ZMV-S1', 1, 'ZITM-01', 1, 30000, 30000, 'ZLOC-01', ?)", (BRANCH_SYN,))

        chk_09 = pr_mod.evaluate_period_checklist(c, "2026-09", BRANCH_SYN, skip_calendar_guard=True)
        assert chk_09["metrics"]["inv_subledger_sen"] == 50000
        assert chk_09["metrics"]["inv_gl_sen"] == 50000
        assert chk_09["metrics"]["inv_sl_gl_variance"] == 0

        c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2026-09', ?, 'LOCKED')", (BRANCH_SYN,))
        chk_10 = pr_mod.evaluate_period_checklist(c, "2026-10", BRANCH_SYN, skip_calendar_guard=True)
        assert chk_10["metrics"]["inv_subledger_sen"] == 0
        assert chk_10["metrics"]["inv_gl_sen"] == 0
        assert chk_10["metrics"]["inv_sl_gl_variance"] == 0

        # 3. Ghost Movement berpasangan IN+OUT tanpa jurnal GL, void_at di bulan 10
        c.execute("INSERT INTO inv_movements(kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, location_kode, void_at, branch_id) VALUES ('ZMV-G1', '2026-09-14', 'IN', 'GHOST-ZZPRJ-01', 'VOID', 'ZPRJ-01', 'ZLOC-01', '2026-10-09 12:00:00', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_movement_lines(header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) VALUES ('ZMV-G1', 1, 'ZITM-01', 1, 25000, 25000, 'ZLOC-01', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_movements(kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, location_kode, void_at, branch_id) VALUES ('ZMV-G2', '2026-09-14', 'OUT', 'GHOST-ZZPRJ-01', 'VOID', 'ZPRJ-01', 'ZLOC-01', '2026-10-09 12:00:00', ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO inv_movement_lines(header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) VALUES ('ZMV-G2', 1, 'ZITM-01', 1, 25000, 25000, 'ZLOC-01', ?)", (BRANCH_SYN,))
        chk_09_ghost = pr_mod.evaluate_period_checklist(c, "2026-09", BRANCH_SYN, skip_calendar_guard=True)
        assert chk_09_ghost["metrics"]["inv_sl_gl_variance"] == 0


# ─────────────────────────────────────────────────────────────────────────────
# F-05B-12: Guard State Machine Tutup Buku Tahunan & Unlock Bulanan
# ─────────────────────────────────────────────────────────────────────────────

def test_f05b12_annual_and_monthly_state_machine_guards(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        for m in range(1, 13):
            c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES (?, ?, 'LOCKED')", (f"2026-{m:02d}", BRANCH_SYN))
        c.execute("INSERT INTO annual_closings(kode, fiscal_year, branch_id, status) VALUES ('ZAC-26', 2026, ?, 'REOPEN_PENDING_APPROVAL')", (BRANCH_SYN,))
        c.execute("INSERT INTO annual_closings(kode, fiscal_year, branch_id, status) VALUES ('ZAC-27', 2027, ?, 'PENDING_APPROVAL')", (BRANCH_SYN,))

    u_owner = {"username": "owner_z", "role": "owner"}

    # 1. request_annual_closing ditolak saat REOPEN_PENDING_APPROVAL
    with pytest.raises(HTTPException) as ex1:
        ac_mod.request_annual_closing(ac_mod.AnnualClosingRequest(fiscal_year=2026), user=u_owner)
    assert ex1.value.status_code == 400

    # 2. unlock_period ditolak saat annual closing berstatus PENDING_APPROVAL
    with mem_db() as c:
        c.execute("UPDATE annual_closings SET status='PENDING_APPROVAL' WHERE fiscal_year=2026 AND branch_id=?", (BRANCH_SYN,))
    with pytest.raises(HTTPException) as ex2:
        pr_mod.unlock_period("2026-12", pr_mod.PeriodUnlock(unlock_reason="Buka buku bulan desember alasan valid"), user=u_owner)
    assert ex2.value.status_code == 400

    # 3. request_annual_reopen ditolak saat tahun fy+1 berstatus PENDING_APPROVAL
    with mem_db() as c:
        c.execute("UPDATE annual_closings SET status='CLOSED' WHERE fiscal_year=2026 AND branch_id=?", (BRANCH_SYN,))
    with pytest.raises(HTTPException) as ex3:
        ac_mod.request_annual_reopen(
            2026,
            ac_mod.AnnualClosingReopenRequest(reopen_reason="Alasan reopen tahun 2026 minimal 15 char", reopen_evidence="ZEV-1"),
            user=u_owner,
        )
    assert ex3.value.status_code == 400


# ─────────────────────────────────────────────────────────────────────────────
# F-05B-13: Rollover Guard Ketat, Akun BS Nonaktif, & rep_tb exclude_closing
# ─────────────────────────────────────────────────────────────────────────────

def test_f05b13_rollover_includes_inactive_bs_and_guards_next_year(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        # 1999-Z memiliki is_active = 0 dan bersaldo debit 50000 sen
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "1999-Z", "2026", 50000, 0))
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "1910-Z", "2026", 30000, 0))
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "3910-Z", "2026", 0, 80000))

        cnt = ac_mod._rollover_balance_sheet_to_next_year(c, 2026, BRANCH_SYN, "ZAC-26", "owner_z", "2026-12-31 23:59:59")
        assert cnt == 3
        sums = c.execute("SELECT COALESCE(SUM(debit),0) AS dr, COALESCE(SUM(kredit),0) AS cr FROM saldo_awal WHERE branch_id=? AND periode='2027'", (BRANCH_SYN,)).fetchone()
        assert int(sums["dr"]) == 80000 and int(sums["cr"]) == 80000

        # Guard 1: Tolak 409 jika sudah ada saldo awal manual non-nol di 2027
        c.execute("DELETE FROM saldo_awal WHERE branch_id=? AND periode='2027'", (BRANCH_SYN,))
        c.execute("INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (?,?,?,?,?)", (BRANCH_SYN, "1910-Z", "2027", 10000, 0))
        with pytest.raises(HTTPException) as ex_man:
            ac_mod._rollover_balance_sheet_to_next_year(c, 2026, BRANCH_SYN, "ZAC-26", "owner_z", "2026-12-31 23:59:59")
        assert ex_man.value.status_code == 409

        # Guard 2: Tolak 409 jika saldo awal 2027 dikunci
        c.execute("DELETE FROM saldo_awal WHERE branch_id=? AND periode='2027'", (BRANCH_SYN,))
        c.execute("INSERT INTO settings(key, value) VALUES (?, '1')", (f"saldo_awal_locked:{BRANCH_SYN}:2027",))
        with pytest.raises(HTTPException) as ex_lock_sa:
            ac_mod._rollover_balance_sheet_to_next_year(c, 2026, BRANCH_SYN, "ZAC-26", "owner_z", "2026-12-31 23:59:59")
        assert ex_lock_sa.value.status_code == 409
        with pytest.raises(HTTPException) as ex_rev_lock:
            ac_mod._revert_next_year_rollover(c, 2026, BRANCH_SYN, "owner_z", "2026-12-31 23:59:59")
        assert ex_rev_lock.value.status_code == 409

        # Guard 3: Tolak 400 jika ada bulan 2027 LOCKED/PENDING_APPROVAL
        c.execute("DELETE FROM settings WHERE key=?", (f"saldo_awal_locked:{BRANCH_SYN}:2027",))
        c.execute("INSERT INTO period_lock(periode, branch_id, status) VALUES ('2027-01', ?, 'PENDING_APPROVAL')", (BRANCH_SYN,))
        with pytest.raises(HTTPException) as ex_p_27:
            ac_mod._rollover_balance_sheet_to_next_year(c, 2026, BRANCH_SYN, "ZAC-26", "owner_z", "2026-12-31 23:59:59")
        assert ex_p_27.value.status_code == 400


def test_f05b13_rep_tb_exclude_closing_parameter(monkeypatch):
    mem_db, _ = _setup_synthetic_db(monkeypatch)
    with mem_db() as c:
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode) VALUES ('ZJ-OP', '2026-06-15', 'SALES', 'Sales', 0, ?, 'sales_invoices', 'ZS-1')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-OP', 1, '1910-Z', 100000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-OP', 2, '4910-Z', 0, 100000, ?)", (BRANCH_SYN,))

        c.execute("INSERT INTO journal_header(kode, tanggal, modul, keterangan, is_void, branch_id, source_type, source_kode) VALUES ('ZJ-CL1', '2026-12-31', 'YEAR_END_CLOSING', 'Close J1', 0, ?, 'annual_closing_j1', 'ZAC-26')", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-CL1', 1, '4910-Z', 100000, 0, ?)", (BRANCH_SYN,))
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('ZJ-CL1', 2, '3930-Z', 0, 100000, ?)", (BRANCH_SYN,))

    res_default = rep_mod.rep_tb(year="2026")
    res_excl = rep_mod.rep_tb(year="2026", exclude_closing=True)

    rows_def = {r["kode"]: r for r in res_default["rows"]}
    rows_exc = {r["kode"]: r for r in res_excl["rows"]}
    assert rows_def["4910-Z"]["saldo_akhir"] == Decimal("0")
    assert rows_exc["4910-Z"]["saldo_akhir"] == Decimal("1000")
    assert "3930-Z" not in rows_exc
