"""Regression tests for Target 1: Project Contract Revision & Plafon Guards (DBV-87)."""

from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.db_adapter as db_adapter
from core.db_adapter import db, invalidate_schema_cache
from core.models import CCBody
from routes import contractor_billing_api, project_api
from routes.contractor_billing_api import ContractorBillingCreate, RetentionClaimBody

OWNER_USER = {"id": 99, "username": "owner1", "role": "owner"}


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "target1_contract_rev.db"
    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10001, 'PST', 'Kantor Pusat', 1)"
        )
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('head_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('setup_completed', '1')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('status_pkp', '0')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('ppn_rate', '11')")
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (99, 'owner1', 'Owner Satu', 'owner', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (1, 'AST', 'Aset', 'BS', 'D')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (2, 'LIA', 'Liabilitas', 'BS', 'K')"
        )
        c.execute(
            "INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) "
            "VALUES (4, 'REV', 'Pendapatan', 'PL', 'K')"
        )
        for kode, nama, cat_id in (
            ("1-1100", "Bank BCA", 1),
            ("1-1300", "Piutang Usaha", 1),
            ("1-1350", "Piutang Retensi Proyek", 1),
            ("2-1200", "Uang Muka Pelanggan", 2),
            ("4-1000", "Pendapatan Proyek", 4),
        ):
            c.execute(
                "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) "
                "VALUES (?, ?, ?, 1, 1, 10001)",
                (kode, nama, cat_id),
            )
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_piutang', '1-1300')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_piutang_retensi', '1-1350')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_uang_muka_customer', '2-1200')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_pendapatan_proyek', '4-1000')")
        c.execute(
            "INSERT OR IGNORE INTO payment_methods (kode, label, default_coa_kode, is_active) "
            "VALUES ('TRANSFER', 'Transfer Bank', '1-1100', 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
            "VALUES ('BNK-001', 'BCA', '12345678', 'PT Uji', '1-1100', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO customers (kode, nama, is_active, branch_id) "
            "VALUES ('CST-001', 'PT Klien Proyek', 1, 10001)"
        )
        c.execute("UPDATE numbering_rules SET prefix = 'T' || SUBSTR(prefix, 1, 5)")

    yield str(db_file)
    invalidate_schema_cache()


def _create_project(nama: str, nilai_kontrak_rp: Decimal) -> str:
    res = project_api.post_cc(
        CCBody(
            kode=None,
            nama=nama,
            status="Aktif",
            nilai_kontrak=nilai_kontrak_rp,
            customer_kode="CST-001",
            anchor_1="4-1000",
        ),
        user=OWNER_USER,
    )
    assert res["ok"] is True
    return res["kode"]


def test_contract_revision_down_allows_100pct_completion_and_guards_master_update(isolated_db):
    prj_kode = _create_project("Proyek Revisi 1", Decimal("100000000"))

    # Termin 1 = 40% dari 100jt = 40jt -> POST
    d1 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj_kode,
            progres_persen=40.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    p1 = contractor_billing_api.post_contractor_billing(d1["kode"], user=OWNER_USER)
    assert p1["bruto_sen"] == 4_000_000_000

    # Guard: revisi nilai kontrak lebih rendah dari total POSTED (40jt) -> ditolak 400
    with pytest.raises(HTTPException) as exc_low:
        project_api.put_cc(
            prj_kode,
            CCBody(
                nama="Proyek Revisi 1",
                status="Aktif",
                nilai_kontrak=Decimal("35000000"),
                customer_kode="CST-001",
                anchor_1="4-1000",
            ),
            user=OWNER_USER,
        )
    assert exc_low.value.status_code == 400

    # Revisi sah turun menjadi 80jt (>= 40jt)
    upd = project_api.put_cc(
        prj_kode,
        CCBody(
            nama="Proyek Revisi 1",
            status="Aktif",
            nilai_kontrak=Decimal("80000000"),
            customer_kode="CST-001",
            anchor_1="4-1000",
        ),
        user=OWNER_USER,
    )
    assert upd["ok"] is True

    ctx = contractor_billing_api.get_project_billing_context(prj_kode, user=OWNER_USER)
    assert ctx["billing_summary"]["nilai_kontrak_sen"] == 8_000_000_000
    assert ctx["billing_summary"]["remaining_contract_bruto_sen"] == 4_000_000_000
    assert ctx["billing_summary"]["cumulative_progres_persen"] == 50.0
    assert ctx["billing_summary"]["remaining_progres_persen"] == 50.0

    # Mengajukan 60% atas 80jt (48jt) melebihi sisa plafon 40jt -> ditolak 400
    with pytest.raises(HTTPException) as exc_over:
        contractor_billing_api.create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-05-20",
                project_kode=prj_kode,
                progres_persen=60.0,
                dp_deduction_mode="NONE",
                retention_enabled=False,
            ),
            user=OWNER_USER,
        )
    assert exc_over.value.status_code == 400

    # Mengajukan 50% atas kontrak aktif 80jt (40jt) -> lolos dan mencapai 100% proyek
    d2 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-20",
            project_kode=prj_kode,
            progres_persen=50.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    p2 = contractor_billing_api.post_contractor_billing(d2["kode"], user=OWNER_USER)
    assert p2["bruto_sen"] == 4_000_000_000

    ctx_after = contractor_billing_api.get_project_billing_context(prj_kode, user=OWNER_USER)
    assert ctx_after["billing_summary"]["total_invoiced_bruto_sen"] == 8_000_000_000
    assert ctx_after["billing_summary"]["remaining_contract_bruto_sen"] == 0
    assert ctx_after["billing_summary"]["cumulative_progres_persen"] == 100.0
    assert ctx_after["billing_summary"]["remaining_progres_persen"] == 0.0


def test_post_draft_revalidates_active_contract_ceiling_and_active_dp(isolated_db):
    prj_guard = _create_project("Proyek Guard Plafon", Decimal("100000000"))

    # Skenario A: Draft dibuat sebelum kontrak direvisi turun, harus ditolak saat POST
    draft_60 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj_guard,
            progres_persen=60.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    # Kontrak direvisi turun jadi 50jt (diizinkan karena belum ada yang POSTED)
    project_api.put_cc(
        prj_guard,
        CCBody(
            nama="Proyek Guard Plafon",
            status="Aktif",
            nilai_kontrak=Decimal("50000000"),
            customer_kode="CST-001",
            anchor_1="4-1000",
        ),
        user=OWNER_USER,
    )
    with pytest.raises(HTTPException) as exc_plafon:
        contractor_billing_api.post_contractor_billing(draft_60["kode"], user=OWNER_USER)
    assert exc_plafon.value.status_code == 400
    assert any(term in str(exc_plafon.value.detail).lower() for term in ("plafon", "nilai kontrak"))

    # Skenario B: Dua draft paralel mengklaim saldo DP yang sama
    prj_dp = _create_project("Proyek Guard DP", Decimal("100000000"))
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_header "
            "(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, anchor_1, anchor_2, link_01, branch_id, created_by) "
            "VALUES ('PIN-DP-01', '2026-05-01', 'CST-001', 'TRANSFER', 2000000000, 'POSTED', 'DP', 'OPEN', ?, 10001, 'owner1')",
            (prj_dp,),
        )

    da = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj_dp,
            progres_persen=50.0,
            dp_deduction_mode="FIXED_AMOUNT",
            dp_deduction_sen=1_500_000_000,  # 15jt dari 20jt DP aktif
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    db_second = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-11",
            project_kode=prj_dp,
            progres_persen=50.0,
            dp_deduction_mode="FIXED_AMOUNT",
            dp_deduction_sen=1_500_000_000,  # 15jt juga (saat draft dibuat, DP belum terpotong)
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )

    contractor_billing_api.post_contractor_billing(da["kode"], user=OWNER_USER)

    # Draft kedua sekarang harus ditolak saat POST karena sisa DP aktif tinggal 5jt (< 15jt)
    with pytest.raises(HTTPException) as exc_dp:
        contractor_billing_api.post_contractor_billing(db_second["kode"], user=OWNER_USER)
    assert exc_dp.value.status_code == 400
    assert "dp" in str(exc_dp.value.detail).lower()


def test_exact_remaining_bruto_closes_non_round_contract_revision_and_retention_blocks_close(isolated_db):
    prj_ret = _create_project("Proyek Retensi NonRound", Decimal("100000000"))

    # Guard anti-kontradiksi: mengirim retention_persen=5.0 sekaligus retention_sen=300jt (7.5% dari 40jt) -> wajib ditolak 400
    with pytest.raises(HTTPException) as exc_ret_conflict:
        contractor_billing_api.create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-05-10",
                project_kode=prj_ret,
                progres_persen=40.0,
                dp_deduction_mode="NONE",
                retention_enabled=True,
                retention_persen=5.0,
                retention_sen=300_000_000,
            ),
            user=OWNER_USER,
        )
    assert exc_ret_conflict.value.status_code == 400

    # Termin 1 = 40% (40jt) dengan retensi nominal kesepakatan Rp 3jt (Amount-First tanpa mengirim retention_persen)
    d1 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj_ret,
            progres_persen=40.0,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_sen=300_000_000,
        ),
        user=OWNER_USER,
    )
    p1 = contractor_billing_api.post_contractor_billing(d1["kode"], user=OWNER_USER)

    # Revisi kontrak menjadi 70jt (sisa 30jt -> 42.8571% non-bulat)
    project_api.put_cc(
        prj_ret,
        CCBody(
            nama="Proyek Retensi NonRound",
            status="Aktif",
            nilai_kontrak=Decimal("70000000"),
            customer_kode="CST-001",
            anchor_1="4-1000",
        ),
        user=OWNER_USER,
    )

    # Sisa penuh dikirim dengan bruto_prestasi_sen = 30jt persis (tanpa error pembulatan)
    d2 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-20",
            project_kode=prj_ret,
            progres_persen=42.86,
            bruto_prestasi_sen=3_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    p2 = contractor_billing_api.post_contractor_billing(d2["kode"], user=OWNER_USER)
    assert p2["bruto_sen"] == 3_000_000_000

    ctx = contractor_billing_api.get_project_billing_context(prj_ret, user=OWNER_USER)
    assert ctx["billing_summary"]["remaining_contract_bruto_sen"] == 0
    assert ctx["billing_summary"]["cumulative_progres_persen"] == 100.0

    # Lunasi kedua tagihan termin (Piutang Netto) tetapi retensi Rp 3jt BELUM diklaim
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_header "
            "(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, branch_id, created_by) "
            "VALUES ('PIN-PAY-1', '2026-05-25', 'CST-001', 'TRANSFER', 6700000000, 'POSTED', 10001, 'owner1')"
        )
        c.execute(
            "INSERT INTO payment_in_lines (header_kode, id, link_01, nominal_alokasi, branch_id) "
            "VALUES ('PIN-PAY-1', 1, ?, 3700000000, 10001)",
            (p1["kode"],),
        )
        c.execute(
            "INSERT INTO payment_in_lines (header_kode, id, link_01, nominal_alokasi, branch_id) "
            "VALUES ('PIN-PAY-1', 2, ?, 3000000000, 10001)",
            (p2["kode"],),
        )

    # Tutup / selesaikan proyek saat retensi masih mengendap -> wajib ditolak 400
    with pytest.raises(HTTPException) as exc_ret_lock:
        project_api.put_cc(
            prj_ret,
            CCBody(
                nama="Proyek Retensi NonRound",
                status="Selesai",
                nilai_kontrak=Decimal("70000000"),
                customer_kode="CST-001",
                anchor_1="4-1000",
            ),
            user=OWNER_USER,
        )
    assert exc_ret_lock.value.status_code == 400
    assert "retensi" in str(exc_ret_lock.value.detail).lower()

    # Klaim retensi dan lunasi tagihan retensinya
    ret_claim = contractor_billing_api.post_retention_claim(
        p1["kode"],
        RetentionClaimBody(
            tanggal="2026-06-01",
            sumber_invoice_kode=p1["kode"],
            nominal_retensi_sen=300_000_000,
            ppn_enabled=False,
        ),
        user=OWNER_USER,
    )
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_header "
            "(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, branch_id, created_by) "
            "VALUES ('PIN-PAY-RET', '2026-06-05', 'CST-001', 'TRANSFER', 300000000, 'POSTED', 10001, 'owner1')"
        )
        c.execute(
            "INSERT INTO payment_in_lines (header_kode, id, link_01, nominal_alokasi, branch_id) "
            "VALUES ('PIN-PAY-RET', 1, ?, 300000000, 10001)",
            (ret_claim["retention_kode"],),
        )

    # Setelah retensi diklaim dan dilunasi, penutupan proyek berhasil
    closed = project_api.set_cc_status(
        prj_ret,
        project_api.CCStatusBody(status="Selesai"),
        user=OWNER_USER,
    )
    assert closed["ok"] is True


def test_contract_revision_up_draft_update_gl_balance_and_dp_project_isolation(isolated_db):
    # 1. Revisi kontrak NAIK (100jt -> 150jt) + update draft + verifikasi GL Debet == Kredit
    prj_up = _create_project("Proyek Adendum Tambah", Decimal("100000000"))
    d1 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj_up,
            progres_persen=80.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    contractor_billing_api.post_contractor_billing(d1["kode"], user=OWNER_USER)

    project_api.put_cc(
        prj_up,
        CCBody(
            nama="Proyek Adendum Tambah",
            status="Aktif",
            nilai_kontrak=Decimal("150000000"),
            customer_kode="CST-001",
            anchor_1="4-1000",
        ),
        user=OWNER_USER,
    )

    # Buat draft lalu perbarui via update_contractor_billing_draft dengan nominal bulat 70jt (0% explicit -> dihitung dari bruto bulat)
    d2 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-20",
            project_kode=prj_up,
            progres_persen=20.0,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    # Mismatch kontradiktif progres_persen vs bruto_prestasi_sen harus ditolak 400 (termasuk selisih 0.5% > toleransi 0.05%)
    for mismatch_pct in (10.0, 46.16):
        with pytest.raises(HTTPException) as exc_mismatch:
            contractor_billing_api.update_contractor_billing_draft(
                d2["kode"],
                ContractorBillingCreate(
                    tanggal="2026-05-20",
                    project_kode=prj_up,
                    progres_persen=mismatch_pct,
                    bruto_prestasi_sen=7_000_000_000,
                    dp_deduction_mode="NONE",
                    retention_enabled=False,
                ),
                user=OWNER_USER,
            )
        assert exc_mismatch.value.status_code == 400

    # Update sah menggunakan nominal bulat 70jt (progres_persen=0.0 agar dihitung bulat dari bruto)
    upd_d2 = contractor_billing_api.update_contractor_billing_draft(
        d2["kode"],
        ContractorBillingCreate(
            tanggal="2026-05-20",
            project_kode=prj_up,
            progres_persen=0.0,
            bruto_prestasi_sen=7_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    assert upd_d2["total_sen"] == 7_000_000_000

    p2 = contractor_billing_api.post_contractor_billing(d2["kode"], user=OWNER_USER)
    with db() as c:
        gl = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS dr, COALESCE(SUM(kredit), 0) AS cr "
            "FROM journal_lines WHERE header_kode = ?",
            (p2["journal_kode"],),
        ).fetchone()
    assert int(gl["dr"]) == 7_000_000_000
    assert int(gl["cr"]) == 7_000_000_000

    # 2. Isolasi DP antar proyek milik customer yang sama (DP proyek A tidak bocor ke proyek B)
    prj_a = _create_project("Proyek A DP Khusus", Decimal("100000000"))
    prj_b = _create_project("Proyek B Tanpa DP", Decimal("100000000"))
    with db() as c:
        c.execute(
            "INSERT INTO payment_in_header "
            "(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, anchor_1, anchor_2, link_01, branch_id, created_by) "
            "VALUES ('PIN-DP-PRJA', '2026-05-01', 'CST-001', 'TRANSFER', 1000000000, 'POSTED', 'DP', 'OPEN', ?, 10001, 'owner1')",
            (prj_a,),
        )

    ctx_a = contractor_billing_api.get_project_billing_context(prj_a, user=OWNER_USER)
    ctx_b = contractor_billing_api.get_project_billing_context(prj_b, user=OWNER_USER)
    assert ctx_a["total_active_dp_sen"] == 1_000_000_000
    assert ctx_b["total_active_dp_sen"] == 0


def test_amount_first_bruto_wins_without_progres_persen_and_tight_mismatch_guard(isolated_db):
    prj = _create_project("Proyek Amount First 70jt", Decimal("70000000"))

    # Termin 1: Rp 40.000.000 dikirim murni lewat bruto_prestasi_sen tanpa progres_persen
    d1 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj,
            bruto_prestasi_sen=4_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    assert d1["progres_persen"] == 57.1429
    p1 = contractor_billing_api.post_contractor_billing(d1["kode"], user=OWNER_USER)
    assert p1["bruto_sen"] == 4_000_000_000

    # Guard ketat (0.01%): selisih 0.02% (42.88% vs 42.8571% untuk 30jt/70jt) ditolak 400
    with pytest.raises(HTTPException) as exc_tight:
        contractor_billing_api.create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-05-20",
                project_kode=prj,
                progres_persen=42.88,
                bruto_prestasi_sen=3_000_000_000,
                dp_deduction_mode="NONE",
                retention_enabled=False,
            ),
            user=OWNER_USER,
        )
    assert exc_tight.value.status_code == 400

    # Termin 2: Sisa persis Rp 30.000.000 tanpa progres_persen -> angka mutlak menang, tutup kontrak tepat Rp 0
    d2 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-20",
            project_kode=prj,
            bruto_prestasi_sen=3_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    assert d2["progres_persen"] == 42.8571
    p2 = contractor_billing_api.post_contractor_billing(d2["kode"], user=OWNER_USER)
    assert p2["bruto_sen"] == 3_000_000_000

    ctx = contractor_billing_api.get_project_billing_context(prj, user=OWNER_USER)
    assert ctx["billing_summary"]["total_invoiced_bruto_sen"] == 7_000_000_000
    assert ctx["billing_summary"]["remaining_contract_bruto_sen"] == 0
    assert ctx["billing_summary"]["cumulative_progres_persen"] == 100.0


def test_amount_first_retention_derives_visual_percent_and_guards_over_bruto(isolated_db):
    prj = _create_project("Proyek Retensi Amount First", Decimal("100000000"))

    # Guard: nominal retensi >= bruto harus ditolak 400
    with pytest.raises(HTTPException) as exc_over:
        contractor_billing_api.create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-05-10",
                project_kode=prj,
                bruto_prestasi_sen=3_000_000_000,
                dp_deduction_mode="NONE",
                retention_enabled=True,
                retention_persen=0.0,
                retention_sen=3_000_000_000,
            ),
            user=OWNER_USER,
        )
    assert exc_over.value.status_code == 400

    # Amount-First Retensi: Rp 2.000.000 dari bruto Rp 30.000.000 tanpa persen -> nominal dikunci tepat, persen visual = 6.67%
    d1 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj,
            bruto_prestasi_sen=3_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_persen=0.0,
            retention_sen=200_000_000,
        ),
        user=OWNER_USER,
    )
    assert d1["dpp_sen"] == 2_800_000_000
    assert d1["total_sen"] == 2_800_000_000

    with db() as c:
        row_kwt = c.execute(
            "SELECT bruto_prestasi_sen, retensi_persen, retensi_potongan_sen, keterangan FROM kwitansi WHERE kode = ?",
            (d1["kode"],),
        ).fetchone()
    assert int(row_kwt["bruto_prestasi_sen"]) == 3_000_000_000
    assert int(row_kwt["retensi_potongan_sen"]) == 200_000_000
    assert float(row_kwt["retensi_persen"]) == 6.67
    assert "30.0%" in row_kwt["keterangan"]


def test_amount_first_retention_omits_persen_and_guards_100pct_and_whitespace_keterangan(isolated_db):
    prj = _create_project("Proyek CA2 CA6 Lengkap", Decimal("100000000"))

    # 1. Default schema retention_persen wajib 0.0 (bukan 5.0)
    payload_omitted = ContractorBillingCreate(
        tanggal="2026-05-10",
        project_kode=prj,
        bruto_prestasi_sen=3_000_000_000,
        dp_deduction_mode="NONE",
        retention_enabled=True,
        retention_sen=200_000_000,
        keterangan="   ",
    )
    assert payload_omitted.retention_persen == 0.0

    # 2. Amount-First murni: TANPA mengirim field retention_persen sama sekali + keterangan hanya spasi
    d1 = contractor_billing_api.create_contractor_billing(payload_omitted, user=OWNER_USER)
    assert d1["dpp_sen"] == 2_800_000_000
    assert d1["total_sen"] == 2_800_000_000

    with db() as c:
        row_d1 = c.execute(
            "SELECT * FROM kwitansi WHERE kode = ?",
            (d1["kode"],),
        ).fetchone()
        receipt_ctx = contractor_billing_api._build_receipt_context(c, row_d1, generated_by="TEST")
    assert float(row_d1["retensi_persen"]) == 6.67
    assert int(row_d1["retensi_potongan_sen"]) == 200_000_000
    assert row_d1["keterangan"] == "Draft Termin Fisik 30.0% - Proyek CA2 CA6 Lengkap"
    assert receipt_ctx["calculator"]["retention_persen"] == 6.67
    assert receipt_ctx["calculator"]["retention_sen"] == 200_000_000

    # 3. Update draft dengan keterangan="   " juga wajib jatuh ke teks default (bukan "")
    u1 = contractor_billing_api.update_contractor_billing_draft(
        d1["kode"],
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj,
            bruto_prestasi_sen=4_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_sen=200_000_000,
            keterangan="   \t\n  ",
        ),
        user=OWNER_USER,
    )
    assert u1["progres_persen"] == 40.0
    with db() as c:
        row_u1 = c.execute(
            "SELECT retensi_persen, retensi_potongan_sen, keterangan FROM kwitansi WHERE kode = ?",
            (d1["kode"],),
        ).fetchone()
    assert float(row_u1["retensi_persen"]) == 5.0
    assert int(row_u1["retensi_potongan_sen"]) == 200_000_000
    assert row_u1["keterangan"] == "Draft Termin Fisik 40.0% - Proyek CA2 CA6 Lengkap"

    # 4. Guard simetris: retention_enabled=True + retention_persen=100.0 wajib ditolak HTTP 400
    with pytest.raises(HTTPException) as exc_100:
        contractor_billing_api.create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-05-15",
                project_kode=prj,
                bruto_prestasi_sen=1_000_000_000,
                dp_deduction_mode="NONE",
                retention_enabled=True,
                retention_persen=100.0,
            ),
            user=OWNER_USER,
        )
    assert exc_100.value.status_code == 400

    # 5. Kontradiksi retention_persen=5.0 + retention_sen=300jt atas bruto 4M -> ditolak HTTP 400
    with pytest.raises(HTTPException) as exc_conflict:
        contractor_billing_api.create_contractor_billing(
            ContractorBillingCreate(
                tanggal="2026-05-15",
                project_kode=prj,
                bruto_prestasi_sen=4_000_000_000,
                dp_deduction_mode="NONE",
                retention_enabled=True,
                retention_persen=5.0,
                retention_sen=300_000_000,
            ),
            user=OWNER_USER,
        )
    assert exc_conflict.value.status_code == 400


def test_project_billing_context_open_drafts_isolation_and_post_transition(isolated_db):
    prj_1 = _create_project("Proyek Konteks Draft 1", Decimal("100000000"))
    prj_2 = _create_project("Proyek Konteks Draft 2", Decimal("100000000"))

    # Draft A (dengan retensi fisik 1jt & faktur pajak kosong) dan Draft B (tanpa retensi) pada prj_1
    d_a = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj_1,
            bruto_prestasi_sen=2_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=True,
            retention_sen=100_000_000,
            no_faktur_pajak="010.000-26.00000001",
            keterangan="Draft Termin A",
        ),
        user=OWNER_USER,
    )
    d_b = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-11",
            project_kode=prj_1,
            bruto_prestasi_sen=3_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
            keterangan="Draft Termin B",
        ),
        user=OWNER_USER,
    )

    # Dokumen POSTED & VOID pada prj_1 (tidak boleh masuk open_drafts)
    d_c_posted = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-12",
            project_kode=prj_1,
            bruto_prestasi_sen=1_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    contractor_billing_api.post_contractor_billing(d_c_posted["kode"], user=OWNER_USER)

    d_d_void = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-13",
            project_kode=prj_1,
            bruto_prestasi_sen=1_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    p_d_void = contractor_billing_api.post_contractor_billing(d_d_void["kode"], user=OWNER_USER)
    contractor_billing_api.void_contractor_billing(
        p_d_void["kode"],
        contractor_billing_api.VoidContractorBillingBody(alasan="Batal uji isolasi open_drafts", tanggal_void="2026-05-14"),
        user=OWNER_USER,
    )

    # Draft pada proyek lain (prj_2) tidak boleh bocor ke prj_1
    contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-15",
            project_kode=prj_2,
            bruto_prestasi_sen=2_500_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )

    # Draft pada cabang lain (branch_id=10002) tidak boleh bocor ke cabang aktif (10001)
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10002, 'CBG', 'Cabang Dua', 1)"
        )
        c.execute(
            """INSERT INTO kwitansi (
                kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
                bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen,
                status, branch_id, link_02
            ) VALUES (
                'DFT-KWT-2605-999', '2026-05-16', ?, 'CST-001', 'TERMIN', 1,
                500000000, 500000000, 500000000, 500000000,
                'DRAFT', 10002, '{}'
            )""",
            (prj_1,),
        )

    ctx = contractor_billing_api.get_project_billing_context(prj_1, user=OWNER_USER)
    listed = contractor_billing_api.list_contractor_billings(project_kode=prj_1, user=OWNER_USER)

    open_drafts = ctx["open_drafts"]
    assert {d["kode"] for d in open_drafts} == {d_a["kode"], d_b["kode"]}
    assert {d["kode"] for d in open_drafts} == {b["kode"] for b in listed if b["status"] == "DRAFT"}

    drafts_by_kode = {d["kode"]: d for d in open_drafts}
    for dk in (d_a["kode"], d_b["kode"]):
        dr = drafts_by_kode[dk]
        assert dr["project_kode"] == prj_1
        assert dr["status"] == "DRAFT"
        assert isinstance(dr["snapshot"], dict)
        assert "contractor_billing" in dr["snapshot"]
        for req_key in (
            "kode", "project_kode", "tanggal", "status", "progres_persen",
            "bruto_sen", "total_sen", "retention_sen", "keterangan",
            "spk_no", "no_faktur_pajak", "snapshot",
        ):
            assert req_key in dr

    assert drafts_by_kode[d_a["kode"]]["retention_sen"] == 100_000_000
    assert drafts_by_kode[d_a["kode"]]["no_faktur_pajak"] == "010.000-26.00000001"
    assert drafts_by_kode[d_b["kode"]]["retention_sen"] == 0
    assert ctx["billing_summary"]["remaining_contract_bruto_sen"] == 9_000_000_000

    listed_by_kode = {b["kode"]: b for b in listed}
    assert listed_by_kode[d_a["kode"]]["no_faktur_pajak"] == "010.000-26.00000001"
    assert listed_by_kode[d_b["kode"]]["no_faktur_pajak"] == ""

    # Setelah posting d_a, open_drafts langsung menyusut & remaining_contract_bruto_sen berkurang
    posted_a = contractor_billing_api.post_contractor_billing(d_a["kode"], user=OWNER_USER)
    ctx_after = contractor_billing_api.get_project_billing_context(prj_1, user=OWNER_USER)
    assert [d["kode"] for d in ctx_after["open_drafts"]] == [d_b["kode"]]
    assert ctx_after["billing_summary"]["remaining_contract_bruto_sen"] == 7_000_000_000

    listed_after = contractor_billing_api.list_contractor_billings(project_kode=prj_1, user=OWNER_USER)
    listed_after_by_kode = {b["kode"]: b for b in listed_after}
    assert listed_after_by_kode[posted_a["kode"]]["no_faktur_pajak"] == "010.000-26.00000001"

    # Draf non-termin (DP, RETENSI) dan draf non-aktif (is_active=0) pada proyek & cabang yang sama
    # tidak boleh bocor ke open_drafts
    with db() as c:
        for bad_kode, bad_tipe, bad_active in (
            ("DFT-KWT-DP-001", "DP", 1),
            ("DFT-KWT-RET-001", "RETENSI", 1),
            ("DFT-KWT-INACT-001", "TERMIN", 0),
        ):
            c.execute(
                """INSERT INTO kwitansi (
                    kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
                    bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen,
                    status, is_active, branch_id, link_02
                ) VALUES (
                    ?, '2026-05-17', ?, 'CST-001', ?, 1,
                    500000000, 500000000, 500000000, 500000000,
                    'DRAFT', ?, 10001, '{}'
                )""",
                (bad_kode, prj_1, bad_tipe, bad_active),
            )

    ctx_filtered = contractor_billing_api.get_project_billing_context(prj_1, user=OWNER_USER)
    assert [d["kode"] for d in ctx_filtered["open_drafts"]] == [d_b["kode"]]
    open_draft_kodes = {d["kode"] for d in ctx_filtered["open_drafts"]}
    for bad_kode in ("DFT-KWT-DP-001", "DFT-KWT-RET-001", "DFT-KWT-INACT-001"):
        assert bad_kode not in open_draft_kodes


def test_inactive_kwitansi_draft_and_posted_excluded_from_plafon_and_context(isolated_db):
    prj = _create_project("Proyek Isolasi is_active Nol", Decimal("100000000"))

    # Termin 1 aktif & POSTED senilai 40jt -> sisa plafon 60jt
    d1 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-10",
            project_kode=prj,
            bruto_prestasi_sen=4_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    contractor_billing_api.post_contractor_billing(d1["kode"], user=OWNER_USER)

    # Sisipkan baris kwitansi is_active = 0 (DRAFT dan POSTED) masing-masing 50jt pada proyek & cabang aktif
    with db() as c:
        c.execute(
            """INSERT INTO kwitansi (
                kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
                bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen,
                status, is_active, branch_id, link_02
            ) VALUES (
                'DFT-KWT-INACT-PLAFON', '2026-05-11', ?, 'CST-001', 'TERMIN', 2,
                5000000000, 5000000000, 5000000000, 5000000000,
                'DRAFT', 0, 10001, '{}'
            )""",
            (prj,),
        )
        c.execute(
            """INSERT INTO kwitansi (
                kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
                bruto_prestasi_sen, dpp_sen, nominal_tagihan_sen, nominal_cair_sen,
                status, is_active, branch_id, link_02
            ) VALUES (
                'KWT-INACT-POSTED-001', '2026-05-12', ?, 'CST-001', 'LANGSUNG', 3,
                5000000000, 5000000000, 5000000000, 5000000000,
                'POSTED', 0, 10001, '{}'
            )""",
            (prj,),
        )

    # 1. get_project_billing_context tidak boleh menghitung baris is_active = 0 ke plafon maupun open_drafts
    ctx = contractor_billing_api.get_project_billing_context(prj, user=OWNER_USER)
    assert ctx["billing_summary"]["total_invoiced_bruto_sen"] == 4_000_000_000
    assert ctx["billing_summary"]["remaining_contract_bruto_sen"] == 6_000_000_000
    assert ctx["open_drafts"] == []

    # 2. Create draf baru 50jt wajib diterima (_resolve_and_validate_billing_bruto tidak terpotong is_active = 0)
    d2 = contractor_billing_api.create_contractor_billing(
        ContractorBillingCreate(
            tanggal="2026-05-15",
            project_kode=prj,
            bruto_prestasi_sen=5_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    assert d2["total_sen"] == 5_000_000_000

    # 3. Update draf menjadi penuh sisa plafon 60jt wajib diterima
    upd_d2 = contractor_billing_api.update_contractor_billing_draft(
        d2["kode"],
        ContractorBillingCreate(
            tanggal="2026-05-15",
            project_kode=prj,
            bruto_prestasi_sen=6_000_000_000,
            dp_deduction_mode="NONE",
            retention_enabled=False,
        ),
        user=OWNER_USER,
    )
    assert upd_d2["total_sen"] == 6_000_000_000

    # 4. Post draf 60jt wajib diterima (post_contractor_billing mengabaikan POSTED is_active = 0)
    p2 = contractor_billing_api.post_contractor_billing(d2["kode"], user=OWNER_USER)
    assert p2["bruto_sen"] == 6_000_000_000

    ctx_after = contractor_billing_api.get_project_billing_context(prj, user=OWNER_USER)
    assert ctx_after["billing_summary"]["total_invoiced_bruto_sen"] == 10_000_000_000
    assert ctx_after["billing_summary"]["remaining_contract_bruto_sen"] == 0
    assert ctx_after["billing_summary"]["cumulative_progres_persen"] == 100.0





