from decimal import Decimal
import pytest
from fastapi import HTTPException

from core.db_adapter import db, invalidate_schema_cache
from core.journal_service import JournalLine, JournalPayload, void_journal, write_journal
from core.models import JLine, SettingsBody, TrxBody
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.journal_api import post_journal
from routes.settings_api import get_settings, put_settings
from routes.transactions_api import get_subledger_coa_rules, post_transaction


BRANCH_ID = 50001
USER_OWNER = {"username": "b6_owner", "role": "owner", "branch_id": BRANCH_ID}

# Kode COA 100% sintetik non-produksi
COA_KAS = "9100001"
COA_BANK = "9100002"
COA_KAS_KECIL = "9100003"
COA_PIUTANG = "9110001"
COA_PIUTANG_RETENSI = "9110002"
COA_KASBON_EMP = "9120001"
COA_KASBON_TK = "9120002"
COA_KASBON_ANCHOR_ONLY = "9120003"
COA_UM_VENDOR = "9130001"
COA_PERSEDIAAN_SET = "9140001"
COA_PERSEDIAAN_ANCHOR_ONLY = "9140002"

COA_HUTANG = "9210001"
COA_HUTANG_GAJI = "9220001"
COA_HUTANG_UPAH = "9220002"
COA_DP_CUSTOMER = "9230001"

COA_MODAL = "9310001"

COA_PENDAPATAN_UTAMA = "9410001"
COA_PENDAPATAN_PROYEK = "9410002"
COA_PENDAPATAN_LAIN = "9420001"

COA_BEBAN_OPS = "9510001"


@pytest.fixture
def b6_env(tmp_path, monkeypatch):
    db_file = tmp_path / "b6_synthetic.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    import sqlite3
    raw = sqlite3.connect(str(db_file))
    try:
        from core.db_adapter import _SQLiteAdapter
        adapter = _SQLiteAdapter(raw)
        _create_database(adapter)
        raw.execute(
            "INSERT OR IGNORE INTO schema_version (version, notes) VALUES (?, 'B6 Synthetic Schema')",
            (SCHEMA_VERSION_INT,),
        )
        raw.commit()
    finally:
        raw.close()

    invalidate_schema_cache()

    with db() as c:
        c.execute(
            "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, 'B6H', 'HQ Synthetic', 1)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO module_registry (module_key, label, is_active, branch_id) "
            "VALUES ('journal_entry', 'Jurnal', 1, ?)",
            (BRANCH_ID,),
        )

        settings_rows = [
            ("current_branch_id", str(BRANCH_ID)),
            ("head_branch_id", str(BRANCH_ID)),
            ("company_name", "PT Sintetik Uji B6"),
            ("status_pkp", "0"),
            ("status_pemotong_pph21", "1"),
            ("tax_regime", "CORPORATE_NORMAL"),
            ("akun_kas", COA_KAS),
            ("akun_kas_kecil", COA_KAS_KECIL),
            ("akun_piutang", COA_PIUTANG),
            ("akun_piutang_retensi", COA_PIUTANG_RETENSI),
            ("akun_kasbon_employee", COA_KASBON_EMP),
            ("akun_kasbon_tk", COA_KASBON_TK),
            ("akun_um_vendor", COA_UM_VENDOR),
            ("inv_coa_persediaan", COA_PERSEDIAAN_SET),
            ("akun_hutang", COA_HUTANG),
            ("akun_hutang_gaji_employee", COA_HUTANG_GAJI),
            ("akun_hutang_upah_tk", COA_HUTANG_UPAH),
            ("akun_uang_muka_customer", COA_DP_CUSTOMER),
            ("akun_pendapatan_utama", COA_PENDAPATAN_UTAMA),
            ("akun_pendapatan_proyek", COA_PENDAPATAN_PROYEK),
            ("akun_pendapatan_lain", COA_PENDAPATAN_LAIN),
        ]
        for k, v in settings_rows:
            c.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

        categories = [
            (1, "AST", "Aset", "D", "BS", 1),
            (2, "LIA", "Liabilitas", "K", "BS", 2),
            (3, "EQT", "Ekuitas", "K", "BS", 3),
            (4, "REV", "Pendapatan", "K", "PL", 4),
            (5, "EXP", "Beban", "D", "PL", 5),
        ]
        for cid, kode, nama, nb, rt, ur in categories:
            c.execute(
                "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
                "VALUES (?, ?, ?, ?, ?, ?, 1, ?)",
                (cid, kode, nama, nb, rt, ur, BRANCH_ID),
            )

        coa_rows = [
            (COA_KAS, "Kas Sintetik", 1, "ROLE_CASH_PHYSICAL"),
            (COA_BANK, "Bank Sintetik", 1, "ROLE_BANK_ACCOUNT"),
            (COA_KAS_KECIL, "Kas Kecil Sintetik", 1, "ROLE_CASH_PHYSICAL"),
            (COA_PIUTANG, "Piutang Usaha Sintetik", 1, "ROLE_RECEIVABLE_TRADE"),
            (COA_PIUTANG_RETENSI, "Piutang Retensi Sintetik", 1, "ROLE_RECEIVABLE_RETENTION"),
            (COA_KASBON_EMP, "Kasbon Karyawan Sintetik", 1, "ROLE_ADVANCE_EMPLOYEE"),
            (COA_KASBON_TK, "Kasbon Tukang Sintetik", 1, "ROLE_ADVANCE_EMPLOYEE"),
            (COA_KASBON_ANCHOR_ONLY, "Kasbon Anchor Only Sintetik", 1, "ROLE_ADVANCE_EMPLOYEE"),
            (COA_UM_VENDOR, "Uang Muka Vendor Sintetik", 1, "ROLE_PREPAYMENT_VENDOR"),
            (COA_PERSEDIAAN_SET, "Persediaan Settings Sintetik", 1, "ROLE_INVENTORY"),
            (COA_PERSEDIAAN_ANCHOR_ONLY, "Persediaan Anchor Only Sintetik", 1, "ROLE_INVENTORY"),
            (COA_HUTANG, "Hutang Usaha Sintetik", 2, "ROLE_PAYABLE_TRADE"),
            (COA_HUTANG_GAJI, "Hutang Gaji Sintetik", 2, "ROLE_PAYROLL_PAYABLE"),
            (COA_HUTANG_UPAH, "Hutang Upah Sintetik", 2, "ROLE_WAGE_PAYABLE"),
            (COA_DP_CUSTOMER, "Uang Muka Pelanggan Sintetik", 2, "ROLE_CUSTOMER_DP"),
            (COA_MODAL, "Modal Disetor Sintetik", 3, "ROLE_EQUITY_CAPITAL"),
            (COA_PENDAPATAN_UTAMA, "Pendapatan Utama Sintetik", 4, "ROLE_REVENUE_MAIN"),
            (COA_PENDAPATAN_PROYEK, "Pendapatan Proyek Sintetik", 4, "ROLE_REVENUE_MAIN"),
            (COA_PENDAPATAN_LAIN, "Pendapatan Lain Sintetik", 4, "ROLE_REVENUE_OTHER"),
            (COA_BEBAN_OPS, "Beban Operasional Sintetik", 5, "ROLE_EXPENSE_OPERATIONAL"),
        ]
        for kode, nama, cid, anchor_1 in coa_rows:
            c.execute(
                "INSERT INTO coa (kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
                "VALUES (?, ?, ?, NULL, 1, 0, 1, ?, ?)",
                (kode, nama, cid, anchor_1, BRANCH_ID),
            )

        c.execute(
            "INSERT INTO bank_accounts (kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
            "VALUES ('BNK-B6-01', 'Bank Sintetik', '99001122', 'PT Sintetik B6', ?, 1, ?)",
            (COA_BANK, BRANCH_ID),
        )
        c.execute(
            "INSERT INTO vendors (kode, nama, is_active, branch_id) VALUES ('VND-B6-01', 'Vendor Sintetik B6', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO employees (kode, nama, status, is_active, branch_id) "
            "VALUES ('EMP-B6-01', 'Pegawai Sintetik B6', 'Aktif', 1, ?)",
            (BRANCH_ID,),
        )

        numbering_rows = [
            ("KK", "Kas Keluar", "KKB6H"),
            ("KM", "Kas Masuk", "KMB6H"),
            ("JU", "Jurnal Umum", "JUB6H"),
            ("journal", "Jurnal Memorial", "JRNB6H"),
        ]
        for ent, lbl, pfx in numbering_rows:
            c.execute(
                "INSERT INTO numbering_rules "
                "(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) "
                "VALUES (?, ?, ?, 3, 'monthly', 'journal_header', 'kode', 0, '', 1)",
                (ent, lbl, pfx),
            )

    yield db_file
    invalidate_schema_cache()


def _count_journals() -> int:
    with db() as c:
        return int(c.execute("SELECT COUNT(*) FROM journal_header").scalar() or 0)


def _post_trx(modul: str, lines: list[JLine], tanggal: str = "2026-11-10"):
    body = TrxBody(
        tanggal=tanggal,
        modul=modul,
        keterangan=f"Uji {modul}",
        lines=lines,
    )
    return post_transaction(body, idempotency_key=None, user=USER_OWNER)


def _post_ju_api(lines: list[JLine], tanggal: str = "2026-11-10"):
    body = TrxBody(
        tanggal=tanggal,
        modul="JU",
        keterangan="Uji JU API",
        lines=lines,
    )
    return post_journal(body, idempotency_key=None, user=USER_OWNER)


@pytest.mark.parametrize(
    "blocked_coa, expected_target",
    [
        (COA_KASBON_EMP, "Payroll → Kasbon"),
        (COA_KASBON_TK, "Payroll → Kasbon"),
        (COA_KASBON_ANCHOR_ONLY, "Payroll → Kasbon"),
        (COA_KAS_KECIL, "Kas Kecil"),
        (COA_HUTANG_GAJI, "Payroll → Gaji / Upah & Pembayaran Payroll"),
        (COA_HUTANG_UPAH, "Payroll → Gaji / Upah & Pembayaran Payroll"),
        (COA_HUTANG, "Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)"),
        (COA_PIUTANG, "Penjualan / Kwitansi Proyek → Penerimaan Piutang"),
        (COA_PIUTANG_RETENSI, "Penjualan / Kwitansi Proyek → Penerimaan Piutang"),
        (COA_DP_CUSTOMER, "Penjualan → Uang Muka (DP) Pelanggan"),
        (COA_PERSEDIAAN_SET, "Pembelian / Penjualan / Modul Inventori"),
        (COA_PERSEDIAAN_ANCHOR_ONLY, "Pembelian / Penjualan / Modul Inventori"),
    ],
)
def test_kk_rejects_subledger_control_accounts_with_explicit_module_guidance(
    b6_env, blocked_coa, expected_target
):
    before_count = _count_journals()
    lines = [
        JLine(coa_kode=COA_KAS, kredit=Decimal("100000"), keterangan="Keluar kas"),
        JLine(coa_kode=blocked_coa, debit=Decimal("100000"), keterangan="Subledger terlarang"),
    ]
    with pytest.raises(HTTPException) as exc:
        _post_trx("KK", lines)
    assert exc.value.status_code == 400
    assert expected_target in exc.value.detail
    assert "Kas Keluar (KK)" in exc.value.detail
    assert _count_journals() == before_count


def test_kk_allows_operational_expense_and_vendor_dp_and_rejects_cash_vs_cash(b6_env):
    # 1. Beban operasional biasa (Dr Beban / Cr Kas) -> 200
    res_exp = _post_trx(
        "KK",
        [
            JLine(coa_kode=COA_KAS, kredit=Decimal("50000")),
            JLine(coa_kode=COA_BEBAN_OPS, debit=Decimal("50000")),
        ],
    )
    assert res_exp["ok"] is True

    # 2. DP Vendor dengan vendor_kode wajib -> 200 (SOP UI-2C)
    res_dp = _post_trx(
        "KK",
        [
            JLine(coa_kode=COA_KAS, kredit=Decimal("75000")),
            JLine(coa_kode=COA_UM_VENDOR, debit=Decimal("75000"), vendor_kode="VND-B6-01"),
        ],
    )
    assert res_dp["ok"] is True

    # 3. DP Vendor tanpa vendor_kode tetap ditolak V-04 HTTP 400
    with pytest.raises(HTTPException) as exc_v04:
        _post_trx(
            "KK",
            [
                JLine(coa_kode=COA_KAS, kredit=Decimal("25000")),
                JLine(coa_kode=COA_UM_VENDOR, debit=Decimal("25000")),
            ],
        )
    assert exc_v04.value.status_code == 400
    assert "Vendor" in exc_v04.value.detail

    # 4. Kas-lawan-Kas di KK ditolak dan diarahkan ke Jurnal Umum (JU)
    with pytest.raises(HTTPException) as exc_cash:
        _post_trx(
            "KK",
            [
                JLine(coa_kode=COA_KAS, kredit=Decimal("100000")),
                JLine(coa_kode=COA_BANK, debit=Decimal("100000")),
            ],
        )
    assert exc_cash.value.status_code == 400
    assert "Jurnal Umum (JU)" in exc_cash.value.detail


@pytest.mark.parametrize(
    "blocked_coa, expected_target",
    [
        (COA_KASBON_EMP, "Payroll → Kasbon"),
        (COA_KAS_KECIL, "Kas Kecil"),
        (COA_PIUTANG, "Penjualan / Kwitansi Proyek → Penerimaan Piutang"),
        (COA_DP_CUSTOMER, "Penjualan → Uang Muka (DP) Pelanggan"),
        (COA_HUTANG, "Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)"),
        (COA_PENDAPATAN_UTAMA, "Penjualan / POS / Kwitansi Proyek"),
        (COA_PENDAPATAN_PROYEK, "Penjualan / POS / Kwitansi Proyek"),
        (COA_PERSEDIAAN_SET, "Pembelian / Penjualan / Modul Inventori"),
    ],
)
def test_km_rejects_subledger_and_main_revenue_with_module_guidance(
    b6_env, blocked_coa, expected_target
):
    before_count = _count_journals()
    with pytest.raises(HTTPException) as exc:
        _post_trx(
            "KM",
            [
                JLine(coa_kode=COA_KAS, debit=Decimal("100000")),
                JLine(coa_kode=blocked_coa, kredit=Decimal("100000")),
            ],
        )
    assert exc.value.status_code == 400
    assert expected_target in exc.value.detail
    assert _count_journals() == before_count


def test_km_allows_capital_and_other_revenue_and_rejects_cash_vs_cash(b6_env):
    res_modal = _post_trx(
        "KM",
        [
            JLine(coa_kode=COA_KAS, debit=Decimal("500000")),
            JLine(coa_kode=COA_MODAL, kredit=Decimal("500000")),
        ],
    )
    assert res_modal["ok"] is True

    res_other = _post_trx(
        "KM",
        [
            JLine(coa_kode=COA_BANK, debit=Decimal("150000")),
            JLine(coa_kode=COA_PENDAPATAN_LAIN, kredit=Decimal("150000")),
        ],
    )
    assert res_other["ok"] is True

    with pytest.raises(HTTPException) as exc_cash:
        _post_trx(
            "KM",
            [
                JLine(coa_kode=COA_KAS, debit=Decimal("100000")),
                JLine(coa_kode=COA_BANK, kredit=Decimal("100000")),
            ],
        )
    assert exc_cash.value.status_code == 400
    assert "Jurnal Umum (JU)" in exc_cash.value.detail


@pytest.mark.parametrize(
    "blocked_coa, expected_target",
    [
        (COA_KASBON_EMP, "Payroll → Kasbon"),
        (COA_KASBON_TK, "Payroll → Kasbon"),
        (COA_KASBON_ANCHOR_ONLY, "Payroll → Kasbon"),
        (COA_KAS_KECIL, "Kas Kecil"),
        (COA_HUTANG_GAJI, "Payroll → Gaji / Upah & Pembayaran Payroll"),
        (COA_HUTANG_UPAH, "Payroll → Gaji / Upah & Pembayaran Payroll"),
        (COA_HUTANG, "Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)"),
        (COA_PIUTANG, "Penjualan / Kwitansi Proyek → Penerimaan Piutang"),
        (COA_PIUTANG_RETENSI, "Penjualan / Kwitansi Proyek → Penerimaan Piutang"),
        (COA_DP_CUSTOMER, "Penjualan → Uang Muka (DP) Pelanggan"),
        (COA_PERSEDIAAN_SET, "Pembelian / Penjualan / Modul Inventori"),
        (COA_PERSEDIAAN_ANCHOR_ONLY, "Pembelian / Penjualan / Modul Inventori"),
    ],
)
@pytest.mark.parametrize("side", ["debit", "kredit"])
@pytest.mark.parametrize("caller_kind", ["transactions_api", "journal_api"])
def test_ju_rejects_subledger_on_both_sides_and_both_endpoints(
    b6_env, blocked_coa, expected_target, side, caller_kind
):
    before_count = _count_journals()
    if side == "debit":
        lines = [
            JLine(coa_kode=blocked_coa, debit=Decimal("120000")),
            JLine(coa_kode=COA_KAS, kredit=Decimal("120000")),
        ]
    else:
        lines = [
            JLine(coa_kode=COA_KAS, debit=Decimal("120000")),
            JLine(coa_kode=blocked_coa, kredit=Decimal("120000")),
        ]

    with pytest.raises(HTTPException) as exc:
        if caller_kind == "transactions_api":
            _post_trx("JU", lines)
        else:
            _post_ju_api(lines)

    assert exc.value.status_code == 400
    assert expected_target in exc.value.detail
    assert "Jurnal Umum (JU)" in exc.value.detail
    assert _count_journals() == before_count


def test_ju_allows_cash_bank_transfer_vendor_dp_and_general_adjustments(b6_env):
    # 1. Transfer antar-kas/bank (via POST /api/transactions modul JU)
    res_xfer = _post_trx(
        "JU",
        [
            JLine(coa_kode=COA_BANK, debit=Decimal("300000")),
            JLine(coa_kode=COA_KAS, kredit=Decimal("300000")),
        ],
    )
    assert res_xfer["ok"] is True

    # 2. Setor DP Vendor via JU (via POST /api/journal)
    res_dp = _post_ju_api(
        [
            JLine(coa_kode=COA_UM_VENDOR, debit=Decimal("200000"), vendor_kode="VND-B6-01"),
            JLine(coa_kode=COA_BANK, kredit=Decimal("200000")),
        ]
    )
    assert res_dp["ok"] is True

    # 3. Penyesuaian non-subledger (Beban vs Ekuitas)
    res_adj = _post_ju_api(
        [
            JLine(coa_kode=COA_BEBAN_OPS, debit=Decimal("45000")),
            JLine(coa_kode=COA_MODAL, kredit=Decimal("45000")),
        ]
    )
    assert res_adj["ok"] is True


def test_subledger_coa_rules_endpoint_backward_compatible_and_exports_blocked_rules(b6_env):
    rules = get_subledger_coa_rules()
    assert "vendor_coa_kodes" in rules
    assert COA_UM_VENDOR in rules["vendor_coa_kodes"]
    assert rules["akun_um_vendor_kode"] == COA_UM_VENDOR
    assert rules["akun_hutang_kode"] == COA_HUTANG

    blocked = rules.get("blocked_manual_coas")
    assert isinstance(blocked, dict)
    by_mod = blocked["by_module"]
    for mod in ("KK", "KM", "JU"):
        assert COA_KASBON_EMP in by_mod[mod]
        assert COA_KASBON_ANCHOR_ONLY in by_mod[mod]
        assert COA_KAS_KECIL in by_mod[mod]
        assert COA_HUTANG_GAJI in by_mod[mod]
        assert COA_HUTANG in by_mod[mod]
        assert COA_PIUTANG in by_mod[mod]
        assert COA_DP_CUSTOMER in by_mod[mod]
        assert COA_PERSEDIAAN_ANCHOR_ONLY in by_mod[mod]
        assert COA_UM_VENDOR not in by_mod[mod]

    assert COA_PENDAPATAN_UTAMA in by_mod["KM"]
    assert COA_PENDAPATAN_UTAMA not in by_mod["KK"]
    assert COA_PENDAPATAN_UTAMA not in by_mod["JU"]
    assert by_mod["KK"][COA_KASBON_EMP]["target_module"] == "Payroll → Kasbon"
    assert by_mod["JU"][COA_HUTANG]["target_module"] == "Pembelian → Faktur Pembelian / Pelunasan Hutang (AP)"


def test_operational_modules_and_reversals_are_never_blocked(b6_env):
    with db() as c:
        kode_kb = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-10",
                no_dokumen="KB-B6-001",
                modul="KASBON",
                source_type="kasbon",
                source_kode="KB-B6-001",
                created_by="b6_owner",
                lines=[
                    JournalLine(coa_kode=COA_KASBON_EMP, debit=Decimal("100000"), employee_kode="EMP-B6-01"),
                    JournalLine(coa_kode=COA_KAS, kredit=Decimal("100000")),
                ],
            ),
        )
        kode_pc = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-10",
                no_dokumen="PC-B6-001",
                modul="KASKECIL",
                source_type="petty_cash",
                source_kode="PC-B6-001",
                created_by="b6_owner",
                lines=[
                    JournalLine(coa_kode=COA_KAS_KECIL, debit=Decimal("50000"), employee_kode="EMP-B6-01"),
                    JournalLine(coa_kode=COA_KAS, kredit=Decimal("50000")),
                ],
            ),
        )
        kode_pi = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-10",
                no_dokumen="PI-B6-001",
                modul="PURCHASE",
                source_type="purchase_invoice",
                source_kode="PI-B6-001",
                created_by="b6_owner",
                lines=[
                    JournalLine(coa_kode=COA_PERSEDIAAN_SET, debit=Decimal("250000")),
                    JournalLine(coa_kode=COA_HUTANG, kredit=Decimal("250000"), vendor_kode="VND-B6-01"),
                ],
            ),
        )
        rev_kode = void_journal(c, kode_pi, reason="Void uji B6", void_by="b6_owner")

    assert kode_kb == "KB-B6-001"
    assert kode_pc == "PC-B6-001"
    assert kode_pi == "PI-B6-001"
    assert rev_kode == "REV-PI-B6-001"


def test_fundamental_tax_settings_lock_behavior(b6_env):
    # 1. DB bersih (0 transaksi): bebas ubah status_pkp, status_pemotong_pph21, tax_regime
    initial = get_settings(user=USER_OWNER)
    assert initial["tax_settings_locked"] is False
    assert set(initial["tax_locked_keys"]) == {"status_pkp", "status_pemotong_pph21", "tax_regime"}

    res_ok = put_settings(
        SettingsBody(
            data={
                "status_pkp": "1",
                "pkp_effective_date": "2026-01-01",
                "status_pemotong_pph21": "0",
                "tax_regime": "UMKM_FINAL",
            }
        ),
        user=USER_OWNER,
    )
    assert res_ok == {"ok": True}

    after_clean = get_settings(user=USER_OWNER)
    assert after_clean["tax_settings_locked"] is False
    assert after_clean["status_pkp"] == "1"
    assert after_clean["status_pemotong_pph21"] == "0"
    assert after_clean["tax_regime"] == "UMKM_FINAL"

    # 2. Posting 1 transaksi jurnal aktif
    _post_trx(
        "KK",
        [
            JLine(coa_kode=COA_KAS, kredit=Decimal("25000")),
            JLine(coa_kode=COA_BEBAN_OPS, debit=Decimal("25000")),
        ],
    )

    locked_state = get_settings(user=USER_OWNER)
    assert locked_state["tax_settings_locked"] is True
    assert locked_state["tax_lock_reason"]

    # 3. Mengubah salah satu dari 3 setelan pajak fundamental ke nilai berbeda -> HTTP 409
    attempts = [
        {"status_pkp": "0", "pkp_revoked_date": "2026-11-10"},
        {"status_pemotong_pph21": "1"},
        {"tax_regime": "CORPORATE_NORMAL"},
    ]
    for payload in attempts:
        with pytest.raises(HTTPException) as exc:
            put_settings(SettingsBody(data=payload), user=USER_OWNER)
        assert exc.value.status_code == 409
        assert "tidak dapat diubah" in exc.value.detail

    # Nilai di DB tidak boleh berubah
    still_locked = get_settings(user=USER_OWNER)
    assert still_locked["status_pkp"] == "1"
    assert still_locked["status_pemotong_pph21"] == "0"
    assert still_locked["tax_regime"] == "UMKM_FINAL"

    # 4. Batch save non-pajak bersamaan dengan nilai SAMA untuk 3 key pajak -> TETAP 200
    res_batch = put_settings(
        SettingsBody(
            data={
                "company_name": "PT Sintetik Uji B6 Updated",
                "status_pkp": "1",
                "status_pemotong_pph21": "0",
                "tax_regime": "UMKM_FINAL",
            }
        ),
        user=USER_OWNER,
    )
    assert res_batch == {"ok": True}
    updated = get_settings(user=USER_OWNER)
    assert updated["company_name"] == "PT Sintetik Uji B6 Updated"
