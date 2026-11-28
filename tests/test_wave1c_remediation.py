import io
import openpyxl
import pytest
from decimal import Decimal
from fastapi import HTTPException, UploadFile
from pydantic import ValidationError

import core.db_adapter as db_adapter
from core.db_adapter import db, invalidate_schema_cache
from core.models import SaldoAwalBody
from rab.models import ProjectCreate, VersionApprove, VersionCreate
from rab.routes import (
    approve_version,
    create_project,
    create_version,
    get_full_rab_hierarchy,
    get_project_detail,
    get_rekap_rab,
)
from routes.admin_routes import import_saldo_awal
from routes.contractor_billing_api import (
    ContractorBillingCreate,
    RetentionClaimBody,
    post_retention_claim,
)
from routes.customer_dp_api import (
    CustomerDPBody,
    PostCustomerDPBody,
    create_down_payment,
    void_down_payment,
)
from routes.fixed_asset_api import del_fixed_asset, generate_schedule, post_depreciation
from routes.inventory_api import VoidBody, void_movement
from routes.petty_cash_api import PettyCashGlobalRefundBody, refund_global
from routes.saldo_awal_api import SaldoAwalBatchBody, SaldoAwalItem, lock_saldo_awal, post_saldo_awal


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave1c_test.db"
    monkeypatch.setattr(db_adapter, "_get_active_db_path", lambda: str(db_file))
    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10001, 'PST', 'Kantor Pusat', 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO branches (branch_id, kode, nama, is_active) VALUES (10002, 'CBG1', 'Cabang Satu', 1)"
        )
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('current_branch_id', '10001')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('head_branch_id', '10001')")
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (1, 'owner1', 'Owner Satu', 'owner', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO users (id, username, nama, role, is_active, branch_id) "
            "VALUES (2, 'cabang1', 'Admin Cabang', 'admin', 1, 10002)"
        )
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (1, 'AST', 'Aset', 'BS', 'D')")
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (2, 'LIA', 'Liabilitas', 'BS', 'K')")
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (4, 'REV', 'Pendapatan', 'PL', 'K')")
        c.execute("INSERT OR IGNORE INTO coa_categories (id, kode, nama, report_type, normal_balance) VALUES (5, 'EXP', 'Beban', 'PL', 'D')")

        for kode, nama, cat_id in (
            ("1110", "Bank BCA", 1),
            ("1120", "Kas Kecil", 1),
            ("1130", "Piutang Usaha", 1),
            ("1135", "Piutang Retensi", 1),
            ("1210", "Kendaraan", 1),
            ("1211", "Akumulasi Penyusutan", 1),
            ("2110", "Hutang Usaha", 2),
            ("2120", "Uang Muka Pelanggan", 2),
            ("4100", "Pendapatan Proyek", 4),
            ("5100", "Beban Penyusutan", 5),
            ("5200", "Rugi Pelepasan Aset", 5),
        ):
            c.execute(
                "INSERT OR IGNORE INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id) VALUES (?, ?, ?, 1, 1, 10001)",
                (kode, nama, cat_id),
            )

        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_piutang', '1130')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_piutang_retensi', '1135')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_uang_muka_customer', '2120')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_pendapatan_proyek', '4100')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_kas_kecil', '1120')")
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('akun_rugi_pelepasan_aset', '5200')")
        c.execute(
            "INSERT OR IGNORE INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
            "VALUES ('BNK-001', 'BCA', '123456', 'CoffeeCo', '1110', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO payment_methods (kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash) "
            "VALUES ('TRANSFER', 'Transfer Bank', 1, '1110', '1110', 1)"
        )
        c.execute(
            "INSERT OR IGNORE INTO customers (kode, nama, is_active, branch_id) VALUES ('CST-001', 'Klien Satu', 1, 10001)"
        )
        c.execute(
            "INSERT OR IGNORE INTO cost_centers (kode, nama, nilai_kontrak, customer_kode, is_active, branch_id) "
            "VALUES ('PRJ-001', 'Proyek Kopi', 100000000, 'CST-001', 1, 10001)"
        )
        c.execute("UPDATE numbering_rules SET prefix = 'T' || SUBSTR(prefix, 1, 5)")

    yield str(db_file)
    invalidate_schema_cache()


def test_k05_k06_t03_customer_dp_negative_pph_and_draft_delete_guard():
    with pytest.raises(ValidationError):
        PostCustomerDPBody(potongan_pph=Decimal("-50"))


def test_k06_customer_dp_draft_delete_with_lock(isolated_db):
    actor = {"id": 1, "username": "owner1", "branch_id": 10001}
    res = create_down_payment(
        CustomerDPBody(
            customer_kode="CST-001",
            tanggal="2026-11-21",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-001",
            nominal_total=Decimal("1000000"),
            is_draft=True,
        ),
        idempotency_key=None,
        user=actor,
    )
    dp_kode = res["kode"]
    del_res = void_down_payment(dp_kode, user=actor)
    assert del_res["action"] == "DELETED"

    with pytest.raises(HTTPException) as exc:
        void_down_payment(dp_kode, user=actor)
    assert exc.value.status_code == 404


def test_k14_s28_contractor_billing_negative_and_retention_cap(isolated_db):
    with pytest.raises(ValidationError):
        ContractorBillingCreate(
            tanggal="2026-11-21",
            project_kode="PRJ-001",
            progres_persen=10.0,
            dp_deduction_sen=-1,
        )
    with pytest.raises(ValidationError):
        ContractorBillingCreate(
            tanggal="2026-11-21",
            project_kode="PRJ-001",
            progres_persen=10.0,
            retention_sen=-100,
        )

    actor = {"id": 1, "username": "owner1", "branch_id": 10001}
    with db() as c:
        c.execute(
            "INSERT INTO kwitansi (kode, tanggal, customer_kode, cost_center, tipe, retensi_enabled, retensi_potongan_sen, is_retensi_claimed, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES ('KWT-NO-RET', '2026-11-21', 'CST-001', 'PRJ-001', 'TERMIN', 0, 0, 0, 1000000, 0, 1000000, 1000000, 'POSTED', 10001)"
        )
        c.execute(
            "INSERT INTO kwitansi (kode, tanggal, customer_kode, cost_center, tipe, retensi_enabled, retensi_potongan_sen, is_retensi_claimed, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) "
            "VALUES ('KWT-WITH-RET', '2026-11-21', 'CST-001', 'PRJ-001', 'TERMIN', 1, 500000, 0, 9500000, 0, 9500000, 9500000, 'POSTED', 10001)"
        )

    with pytest.raises(HTTPException) as no_ret_exc:
        post_retention_claim(
            "KWT-NO-RET",
            RetentionClaimBody(
                tanggal="2026-11-21",
                sumber_invoice_kode="KWT-NO-RET",
                nominal_retensi_sen=100000,
                ppn_enabled=False,
            ),
            user=actor,
        )
    assert no_ret_exc.value.status_code == 400

    with pytest.raises(HTTPException) as over_ret_exc:
        post_retention_claim(
            "KWT-WITH-RET",
            RetentionClaimBody(
                tanggal="2026-11-21",
                sumber_invoice_kode="KWT-WITH-RET",
                nominal_retensi_sen=600000,
                ppn_enabled=False,
            ),
            user=actor,
        )
    assert over_ret_exc.value.status_code == 400

    ok_claim = post_retention_claim(
        "KWT-WITH-RET",
        RetentionClaimBody(
            tanggal="2026-11-21",
            sumber_invoice_kode="KWT-WITH-RET",
            nominal_retensi_sen=500000,
            ppn_enabled=False,
        ),
        user=actor,
    )
    assert ok_claim["status"] == "success"

    with pytest.raises(HTTPException) as dup_exc:
        post_retention_claim(
            "KWT-WITH-RET",
            RetentionClaimBody(
                tanggal="2026-11-21",
                sumber_invoice_kode="KWT-WITH-RET",
                nominal_retensi_sen=500000,
                ppn_enabled=False,
            ),
            user=actor,
        )
    assert dup_exc.value.status_code == 409


@pytest.mark.anyio
async def test_k18_k02_k04_saldo_awal_period_scoped_lock_and_import(isolated_db):
    actor = {"id": 1, "username": "owner1", "role": "owner", "branch_id": 10001}

    # Post balanced 2025 via batch (PSAK Zero-Sum K-02) & lock 2025
    post_saldo_awal(
        SaldoAwalBatchBody(
            periode="2025",
            items=[
                SaldoAwalItem(coa_kode="1110", debit=Decimal("1000"), kredit=Decimal("0")),
                SaldoAwalItem(coa_kode="2110", debit=Decimal("0"), kredit=Decimal("1000")),
            ],
        ),
        idempotency_key=None,
        user=actor,
    )
    lock_saldo_awal(periode="2025", idempotency_key=None, user=actor)

    # 2025 is locked, 2026 remains editable (wajib seimbang)
    with pytest.raises(HTTPException) as exc_2025:
        post_saldo_awal(
            SaldoAwalBatchBody(
                periode="2025",
                items=[
                    SaldoAwalItem(coa_kode="1110", debit=Decimal("2000"), kredit=Decimal("0")),
                    SaldoAwalItem(coa_kode="2110", debit=Decimal("0"), kredit=Decimal("2000")),
                ],
            ),
            idempotency_key=None,
            user=actor,
        )
    assert exc_2025.value.status_code == 400

    with pytest.raises(HTTPException) as exc_unbal_2026:
        post_saldo_awal(
            SaldoAwalBody(coa_kode="1110", periode="2026", debit=Decimal("500"), kredit=Decimal("0")),
            idempotency_key=None,
            user=actor,
        )
    assert exc_unbal_2026.value.status_code == 400

    res_2026 = post_saldo_awal(
        SaldoAwalBatchBody(
            periode="2026",
            items=[
                SaldoAwalItem(coa_kode="1110", debit=Decimal("500"), kredit=Decimal("0")),
                SaldoAwalItem(coa_kode="2110", debit=Decimal("0"), kredit=Decimal("500")),
            ],
        ),
        idempotency_key=None,
        user=actor,
    )
    assert res_2026["ok"] is True

    def _make_xlsx(rows_data):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["COA", "Nama", "Periode", "Debit", "Kredit"])
        for r in rows_data:
            ws.append(r)
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return UploadFile(filename="sa.xlsx", file=buf)

    # Unbalanced import for 2026 -> HTTP 400 and rollback
    with pytest.raises(HTTPException) as unbal_exc:
        await import_saldo_awal(_make_xlsx([["1110", "Bank", "2026", 1000, 0]]), user=actor)
    assert unbal_exc.value.status_code == 400

    # Balanced import for 2027 succeeds & records audit_log with username
    imp_ok = await import_saldo_awal(
        _make_xlsx([["1110", "Bank", "2027", 2500, 0], ["2110", "Hutang", "2027", 0, 2500]]),
        user=actor,
    )
    assert imp_ok["imported"] == 2

    # Locked period_lock on 2028 blocks import
    with db() as c:
        c.execute("INSERT INTO period_lock (periode, branch_id, status) VALUES ('2028-01', 10001, 'LOCKED')")
    with pytest.raises(HTTPException) as lock_exc:
        await import_saldo_awal(
            _make_xlsx([["1110", "Bank", "2028", 1000, 0], ["2110", "Hutang", "2028", 0, 1000]]),
            user=actor,
        )
    assert lock_exc.value.status_code == 400


def test_k28_rab_branch_isolation_and_single_approved_lock(isolated_db):
    hq_user = {"id": 1, "username": "owner1", "branch_id": 10001}
    cbg_user = {"id": 2, "username": "cabang1", "branch_id": 10002}

    proj = create_project(ProjectCreate(nama_proyek="Proyek HQ", cost_center="PRJ-001"), user=hq_user)["data"]
    p_kode = proj["kode"]
    v1 = create_version(p_kode, VersionCreate(label="V1"), user=hq_user)["data"]
    v2 = create_version(p_kode, VersionCreate(label="V2"), user=hq_user)["data"]

    # Cross-branch access rejected with 403
    for fn, arg in (
        (get_project_detail, p_kode),
        (get_full_rab_hierarchy, v1["kode"]),
        (get_rekap_rab, v1["kode"]),
    ):
        with pytest.raises(HTTPException) as exc:
            fn(arg, user=cbg_user)
        assert exc.value.status_code == 403

    with pytest.raises(HTTPException) as exc_cv:
        create_version(p_kode, VersionCreate(label="V3"), user=cbg_user)
    assert exc_cv.value.status_code == 403

    with pytest.raises(HTTPException) as exc_av:
        approve_version(v1["kode"], VersionApprove(catatan="hack"), user=cbg_user)
    assert exc_av.value.status_code == 403

    # Approve V1 ok, V2 rejected
    approve_version(v1["kode"], VersionApprove(catatan="ok"), user=hq_user)
    with pytest.raises(HTTPException) as exc_dup_app:
        approve_version(v2["kode"], VersionApprove(catatan="dup"), user=hq_user)
    assert exc_dup_app.value.status_code == 400


def test_k07_k22_k23_petty_cash_hq_bank_fixed_asset_and_same_cc_transfer(isolated_db):
    actor = {"id": 1, "username": "owner1", "branch_id": 10001}

    # K-07: Cabang 10002 refund_global resolves HQ bank_accounts (10001)
    with db() as c:
        c.execute("UPDATE settings SET value='10002' WHERE key='current_branch_id'")
        c.execute("INSERT INTO employees (kode, nama, is_active, branch_id) VALUES ('EMP-001', 'Budi', 1, 10001)")
        c.execute(
            "INSERT INTO petty_cash (index_id, tanggal, tipe, employee_kode, nominal, keterangan, status, is_void, is_active, branch_id) "
            "VALUES ('PC-001', '2026-11-21', 'KELUAR', 'EMP-001', 100000, 'Panjar', 'OUTSTANDING', 0, 1, 10002)"
        )
    ref_res = refund_global(
        PettyCashGlobalRefundBody(
            tanggal="2026-11-21",
            pemegang_employee_kode="EMP-001",
            akun_tujuan_kode="1110",
            nominal=Decimal("500"),
            keterangan="Refund sisa",
        ),
        idempotency_key=None,
        user={"id": 2, "username": "cabang1"},
    )
    assert ref_res["ok"] is True

    # Restore HQ branch for K-22 & K-23
    with db() as c:
        c.execute("UPDATE settings SET value='10001' WHERE key='current_branch_id'")
        c.execute(
            "INSERT INTO asset_categories (id, nama, coa_kode, coa_akumulasi, coa_beban, metode, branch_id) "
            "VALUES (1, 'Kendaraan', '1210', '1211', '5100', 'SL', 10001)"
        )
        c.execute(
            "INSERT INTO fixed_assets (id, kode, nama, category_id, tanggal_beli, nilai_perolehan, nilai_residu, umur_ekonomis, status, branch_id) "
            "VALUES (1, 'FA-001', 'Mobil', 1, '2026-01-01', 12000000, 0, 1, 'AKTIF', 10001)"
        )

    assert generate_schedule("1", umur_tahun=1, idempotency_key=None, user=actor)["ok"] is True
    assert post_depreciation("1", periode="2026-01", idempotency_key=None, user=actor)["ok"] is True
    assert del_fixed_asset("1", user=actor) == {"ok": True}

    with pytest.raises(HTTPException) as disp_gen:
        generate_schedule("1", umur_tahun=1, idempotency_key=None, user=actor)
    assert disp_gen.value.status_code == 400
    with pytest.raises(HTTPException) as disp_dep:
        post_depreciation("1", periode="2026-02", idempotency_key=None, user=actor)
    assert disp_dep.value.status_code == 400

    # K-23: same-CC TRANSFER void succeeds once and second call returns 400
    with db() as c:
        c.execute("INSERT INTO inv_categories (kode, nama, branch_id) VALUES ('CAT-1', 'Mat', 10001)")
        c.execute("INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) VALUES ('ITM-1', 'Paku', 'FISIK', 'CAT-1', 'KG', 10000, 1, 10001)")
        c.execute("INSERT INTO inv_locations (kode, nama, branch_id) VALUES ('LOC-A', 'Gudang A', 10001)")
        c.execute("INSERT INTO inv_locations (kode, nama, branch_id) VALUES ('LOC-B', 'Gudang B', 10001)")
        c.execute("INSERT INTO inv_stock_balances (inv_item_kode, location_kode, stok_qty, branch_id) VALUES ('ITM-1', 'LOC-A', 5, 10001)")
        c.execute("INSERT INTO inv_stock_balances (inv_item_kode, location_kode, stok_qty, branch_id) VALUES ('ITM-1', 'LOC-B', 5, 10001)")
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, status, cost_center, location_kode, link_01, branch_id) "
            "VALUES ('MOV-TRF-1', '2026-11-21', 'TRANSFER', 'POSTED', 'PRJ-001', 'LOC-A', '{\"target_location_kode\": \"LOC-B\"}', 10001)"
        )
        c.execute(
            "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, qty, harga_satuan, total, location_kode, branch_id) "
            "VALUES ('MOV-TRF-1', 1, 'ITM-1', 2, 10000, 20000, 'LOC-A', 10001)"
        )

    assert void_movement("MOV-TRF-1", VoidBody(void_reason="Salah pindah"), user=actor) == {"ok": True}
    with pytest.raises(HTTPException) as dup_void:
        void_movement("MOV-TRF-1", VoidBody(void_reason="Double void"), user=actor)
    assert dup_void.value.status_code == 400
