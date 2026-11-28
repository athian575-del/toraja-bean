import contextlib
import sqlite3
from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi import HTTPException

import routes.arus_kas_api as arus_kas_api
import routes.executive_project_cash_api as executive_project_cash_api
import routes.project_cash_absorption_api as project_cash_absorption_api
import routes.project_profitability_api as project_profitability_api
import routes.reports_api as reports_api
from core.db_adapter import _SQLiteAdapter
from migrations.runner import _create_database


def _build_zero_seed_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)

    # Dua cabang sintetik non-konvensional
    adapter.execute("INSERT INTO branches(branch_id, kode, nama) VALUES (30500, 'CAB-ALPHA', 'Cabang Utama Sintetik')")
    adapter.execute("INSERT INTO branches(branch_id, kode, nama) VALUES (30600, 'CAB-BETA', 'Cabang Kedua Sintetik')")

    # Settings dinamis (NON-PKP sebelum 2026-06-01, PKP sejak 2026-06-01)
    settings_rows = [
        ("current_branch_id", "30500"),
        ("head_branch_id", "30500"),
        ("status_pkp", "1"),
        ("pkp_effective_date", "2026-06-01"),
        ("akun_tk_langsung", "ACC_UPAH_DIR"),
        ("akun_tk_borongan", "ACC_UPAH_BOR"),
        ("akun_gaji", "ACC_GAJI_ZEBRA"),
        ("akun_beban_bpjs_kes", "ACC_BPJS_KTR"),
        ("akun_beban_pph21", "ACC_PPH21_KTR"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings(key, value) VALUES (?, ?)", (k, v))

    # Kategori sintetik non-konvensional (TANPA prefix "4"/"5"/"6")
    categories = [
        (1, "CAT_KAS", "Kas Bank Sintetik", "D", "BS", "ROLE_CASH_PHYSICAL"),
        (2, "CAT_PIU", "Piutang Sintetik", "D", "BS", "ROLE_RECEIVABLE_TRADE"),
        (3, "CAT_AST", "Aset Tetap Sintetik", "D", "BS", "ROLE_FIXED_ASSET"),
        (4, "CAT_HUT", "Hutang Sintetik", "K", "BS", "ROLE_PAYABLE_TRADE"),
        (5, "CAT_PINJ", "Pinjaman Sintetik", "K", "BS", "ROLE_LOAN_PAYABLE"),
        (6, "CAT_MOD", "Modal Sintetik", "K", "BS", "ROLE_EQUITY_CAPITAL"),
        (7, "CAT_PRV", "Prive Sintetik", "D", "BS", "ROLE_EQUITY_PRIVE"),
        (8, "CAT_REV", "Pendapatan Sintetik", "K", "PL", "ROLE_REVENUE_MAIN"),
        (9, "CAT_HPP", "HPP Sintetik", "D", "PL", "ROLE_COGS"),
        (10, "CAT_OPS", "Beban Ops Sintetik", "D", "PL", "ROLE_EXPENSE_OPERATIONAL"),
        (11, "CAT_CTR", "Kontra Beban Sintetik", "D", "PL", "ROLE_EXPENSE_CONTRA"),
    ]
    for cid, kode, nama, nb, rt, a1 in categories:
        adapter.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, branch_id, anchor_1) "
            "VALUES (?, ?, ?, ?, ?, 30500, ?)",
            (cid, kode, nama, nb, rt, a1),
        )

    # COA sintetik non-konvensional (TANPA 1110010/5510013/6620010)
    coas = [
        ("ACC_KAS_A", "Kas Tunai Alpha", 1, 0, "ROLE_CASH_PHYSICAL", None),
        ("ACC_BNK_A", "Bank Alpha", 1, 0, "ROLE_BANK_ACCOUNT", None),
        ("ACC_BNK_B", "Bank Beta Cabang Lain", 1, 0, "ROLE_BANK_ACCOUNT", None),
        ("ACC_PIU_A", "Piutang Usaha Sintetik", 2, 0, "ROLE_RECEIVABLE_TRADE", None),
        ("ACC_PPN_IN", "PPN Masukan Sintetik", 2, 0, "ROLE_TAX_PREPAID", None),
        ("ACC_AST_MSN", "Mesin & Peralatan", 3, 0, "ROLE_FIXED_ASSET", None),
        ("ACC_HUT_A", "Hutang Usaha Sintetik", 4, 0, "ROLE_PAYABLE_TRADE", None),
        ("ACC_PINJ_B", "Pinjaman Bank Jangka Panjang", 5, 0, "ROLE_LOAN_PAYABLE", None),
        ("ACC_MOD_1", "Modal Pemilik Disetor", 6, 0, "ROLE_EQUITY_CAPITAL", None),
        ("ACC_PRV_1", "Prive Pemilik", 7, 1, "ROLE_EQUITY_PRIVE", None),
        ("ACC_REV_PRJ", "Pendapatan Kontrak Proyek", 8, 0, "ROLE_REVENUE_MAIN", None),
        ("ACC_MAT_PRJ", "Material Proyek", 9, 0, "ROLE_COGS", "PILAR_BAHAN"),
        ("ACC_SUB_PRJ", "Subkontraktor Proyek", 9, 0, "ROLE_COGS", "PILAR_SUBKON"),
        ("ACC_UPAH_DIR", "Tenaga Kerja Langsung", 9, 0, "ROLE_COGS", "PILAR_UPAH"),
        ("ACC_UPAH_BOR", "Tenaga Kerja Borongan", 9, 0, "ROLE_COGS", "PILAR_UPAH"),
        ("ACC_WKS_OPS", "Utilitas Workshop Proyek", 9, 0, "ROLE_COGS", "PILAR_OPS"),
        ("ACC_RTL_COGS", "HPP Penjualan Ritel", 9, 0, "ROLE_COGS", None),
        ("ACC_OPS_LAP", "Biaya Lapangan", 10, 0, "ROLE_EXPENSE_OPERATIONAL", "PILAR_OPS"),
        ("ACC_GAJI_ZEBRA", "Honor Zebra Eksekutif", 10, 0, "ROLE_EXPENSE_OPERATIONAL", None),
        ("ACC_BPJS_KTR", "Iuran Kesehatan Kantor", 10, 0, "ROLE_EXPENSE_OPERATIONAL", None),
        ("ACC_PPH21_KTR", "PPh21 Ditanggung", 10, 0, "ROLE_EXPENSE_OPERATIONAL", None),
        ("ACC_GAJI_PALSU", "Biaya Gaji Palsu Operasional", 10, 0, "ROLE_EXPENSE_OPERATIONAL", None),
        ("ACC_OPS_KTR", "Listrik & Internet Kantor", 10, 0, "ROLE_EXPENSE_OPERATIONAL", None),
        ("ACC_CTR_EXP", "Potongan / Retur Pembelian Kontra", 11, 1, "ROLE_EXPENSE_CONTRA", None),
    ]
    for kode, nama, cid, contra, a1, a2 in coas:
        adapter.execute(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, anchor_2, branch_id) "
            "VALUES (?, ?, ?, 1, ?, 1, ?, ?, 30500)",
            (kode, nama, cid, contra, a1, a2),
        )

    adapter.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, branch_id) "
        "VALUES ('BA-305', 'Bank Alpha', '9001', 'Alpha', 'ACC_BNK_A', 30500)"
    )
    adapter.execute(
        "INSERT INTO bank_accounts(kode, bank_nama, no_rekening, nama_rekening, coa_kode, branch_id) "
        "VALUES ('BA-306', 'Bank Beta', '9002', 'Beta', 'ACC_BNK_B', 30600)"
    )

    adapter.execute("INSERT INTO customers(kode, nama, branch_id) VALUES ('CL-01', 'Pelanggan Alpha', 30500)")
    adapter.execute("INSERT INTO customers(kode, nama, branch_id) VALUES ('CL-02', 'Pelanggan Beta', 30600)")
    adapter.execute("INSERT INTO vendors(kode, nama, branch_id) VALUES ('VN-01', 'Pemasok Alpha', 30500)")
    adapter.execute("INSERT INTO payment_methods(kode, label, is_non_cash, default_coa_kode) VALUES ('CASH', 'Tunai', 0, 'ACC_KAS_A')")
    adapter.execute("INSERT INTO payment_methods(kode, label, is_non_cash, default_coa_kode) VALUES ('BANK', 'Transfer', 1, 'ACC_BNK_A')")

    adapter.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PPN', 'PPN', 1)")
    adapter.execute("INSERT INTO tax_jenis(kode, label, requires_pkp) VALUES ('PB1', 'PB1', 0)")
    adapter.execute("INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, berlaku_mulai, branch_id) VALUES ('TX-PPN', 'PPN 11%', 'PPN', 1100, '2025-01-01', 30500)")
    adapter.execute("INSERT INTO tax_rates(kode, nama, jenis, tarif_bp, berlaku_mulai, branch_id) VALUES ('TX-PB1', 'PB1 10%', 'PB1', 1000, '2025-01-01', 30500)")

    conn.commit()
    return conn, adapter


@contextlib.contextmanager
def _patched_db(adapter, *modules):
    @contextlib.contextmanager
    def _fake_db():
        yield adapter

    patches = [patch.object(m, "db", _fake_db) for m in modules]
    for p in patches:
        p.start()
    try:
        yield
    finally:
        for p in patches:
            p.stop()


def test_project_profitability_isolation_closing_bs_taxonomy_pi_tax_and_pdf():
    conn, c = _build_zero_seed_db()
    try:
        c.execute("INSERT INTO cost_centers(kode, nama, nilai_kontrak, customer_kode, branch_id) VALUES ('CC-A1', 'Proyek Alpha 1', 10000000, 'CL-01', 30500)")
        c.execute("INSERT INTO cost_centers(kode, nama, nilai_kontrak, customer_kode, branch_id) VALUES ('CC-B1', 'Proyek Beta 1', 5000000, 'CL-02', 30600)")
        c.execute("INSERT INTO labor_groups(id, kode, nama, branch_id) VALUES (1, 'LG-A', 'Mandor Alpha', 30500)")
        c.execute("INSERT INTO labor_groups(id, kode, nama, branch_id) VALUES (2, 'LG-B', 'Mandor Beta', 30600)")
        c.execute("INSERT INTO labor_members(id, group_id, nama, branch_id) VALUES (1, 1, 'Tukang A', 30500)")
        c.execute("INSERT INTO labor_members(id, group_id, nama, branch_id) VALUES (2, 2, 'Tukang B', 30600)")

        # Jurnal aktif cabang 30500 untuk CC-A1:
        # - Pendapatan REV: 800,000 sen
        # - Material MAT (ROLE_COGS+PILAR_BAHAN): 121,000 sen (PI Non-PKP: DPP 100k + PPN 11k + PB1 10k)
        # - Workshop WKS (ROLE_COGS+PILAR_OPS): 25,000 sen -> Opsi 2A harus masuk HPP (total HPP = 146,000)
        # - Upah DIR: 40,000 sen
        # - Ops Lapangan retur/koreksi kredit: -15,000 sen (kredit 15k)
        # - Akun BS Piutang: 50,000 sen -> TIDAK boleh masuk 'lainnya'
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-A1', '2026-05-10', 'PRJ', 30500, 'manual', 'M-A1')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-A1', 1, 'ACC_REV_PRJ', 0, 800000, 'CC-A1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-A1', 2, 'ACC_MAT_PRJ', 121000, 0, 'CC-A1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-A1', 3, 'ACC_WKS_OPS', 25000, 0, 'CC-A1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-A1', 4, 'ACC_UPAH_DIR', 40000, 0, 'CC-A1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-A1', 5, 'ACC_OPS_LAP', 0, 15000, 'CC-A1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-A1', 6, 'ACC_PIU_A', 50000, 0, 'CC-A1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-A1', 7, 'ACC_KAS_A', 579000, 0, 30500)")

        # Annual closing (wajib di-exclude)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-CLS', '2026-05-31', 'CLS', 30500, 'annual_closing_1', 'AC-305')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-CLS', 1, 'ACC_REV_PRJ', 800000, 0, 'CC-A1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-CLS', 2, 'ACC_MOD_1', 0, 800000, 'CC-A1', 30500)")

        # Kebocoran lintas cabang (30600 memakai cost_center CC-A1)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-LEAK', '2026-05-12', 'PRJ', 30600, 'manual', 'M-LEAK')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-LEAK', 1, 'ACC_MAT_PRJ', 999999, 0, 'CC-A1', 30600)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-LEAK', 2, 'ACC_BNK_B', 0, 999999, 30600)")

        # Sales Invoice & Kwitansi (valid vs DRAFT/SUPERSEDED/cabang lain)
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-OK', '2026-05-10', 'CL-01', 'CC-A1', 500000, 'POSTED', 1, 30500)")
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-DFT', '2026-05-11', 'CL-01', 'CC-A1', 100000, 'DRAFT', 1, 30500)")
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-SUP', '2026-05-11', 'CL-01', 'CC-A1', 100000, 'SUPERSEDED', 1, 30500)")
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-B', '2026-05-11', 'CL-02', 'CC-A1', 100000, 'POSTED', 1, 30600)")
        c.execute("INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) VALUES ('KW-OK', '2026-05-15', 'CC-A1', 'CL-01', 'TERMIN', 300000, 0, 300000, 300000, 'POSTED', 30500)")
        c.execute("INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) VALUES ('KW-B', '2026-05-15', 'CC-A1', 'CL-02', 'TERMIN', 200000, 0, 200000, 200000, 'POSTED', 30600)")

        # Purchase Invoice:
        # 1) PI-NONPKP (2026-05-10, sebelum 2026-06-01): DPP 100k + PPN 11k + PB1 10k -> total_proyek = 121,000 sen
        # 2) PI-PKP (2026-07-10, setelah 2026-06-01): DPP 200k + PPN 22k + PB1 20k -> total_proyek = 220,000 sen (PPN kreditabel tidak masuk!)
        # 3) PI-DRAFT & PI-OTHER-BRANCH: tidak boleh masuk
        c.execute("INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, branch_id) VALUES ('PI-NONPKP', '2026-05-10', 'VN-01', 'CC-A1', 100000, 21000, 121000, 'POSTED', 30500)")
        c.execute("INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, branch_id) VALUES ('PI-NONPKP', 1, 'ACC_MAT_PRJ', 'CC-A1', 100000, 0, 30500)")
        c.execute("INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES ('PI-NONPKP', 1, 'TX-PPN', 11000)")
        c.execute("INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES ('PI-NONPKP', 1, 'TX-PB1', 10000)")

        c.execute("INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, branch_id) VALUES ('PI-PKP', '2026-07-10', 'VN-01', 'CC-A1', 200000, 42000, 242000, 'POSTED', 30500)")
        c.execute("INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, branch_id) VALUES ('PI-PKP', 1, 'ACC_MAT_PRJ', 'CC-A1', 200000, 0, 30500)")
        c.execute("INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES ('PI-PKP', 1, 'TX-PPN', 22000)")
        c.execute("INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES ('PI-PKP', 1, 'TX-PB1', 20000)")

        c.execute("INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) VALUES ('PI-DFT', '2026-05-10', 'VN-01', 'CC-A1', 50000, 'DRAFT', 30500)")
        c.execute("INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total, status, branch_id) VALUES ('PI-BRB', '2026-05-10', 'VN-01', 'CC-A1', 50000, 'POSTED', 30600)")

        # Upah & Petty Cash lintas cabang (harus terisolasi ke 30500)
        c.execute("INSERT INTO upah_header(kode, tanggal, group_id, cost_center, status, branch_id) VALUES ('UP-A', '2026-05-10', 1, 'CC-A1', 'Posted', 30500)")
        c.execute("INSERT INTO upah_lines(header_kode, id, member_id, upah_pokok, branch_id) VALUES ('UP-A', 1, 1, 40000, 30500)")
        c.execute("INSERT INTO upah_header(kode, tanggal, group_id, cost_center, status, branch_id) VALUES ('UP-B', '2026-05-10', 2, 'CC-A1', 'Posted', 30600)")
        c.execute("INSERT INTO upah_lines(header_kode, id, member_id, upah_pokok, branch_id) VALUES ('UP-B', 1, 2, 77777, 30600)")

        c.execute("INSERT INTO petty_cash(index_id, tanggal, tipe, nominal, cost_center, status, is_void, branch_id) VALUES ('PC-A', '2026-05-10', 'KELUAR', 10000, 'CC-A1', 'LUNAS', 0, 30500)")
        c.execute("INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, keterangan, nominal, coa_kode, cost_center) VALUES ('PC-A', 1, '2026-05-10', 'Nota A', 10000, 'ACC_OPS_LAP', 'CC-A1')")
        c.execute("INSERT INTO petty_cash(index_id, tanggal, tipe, nominal, cost_center, status, is_void, branch_id) VALUES ('PC-B', '2026-05-10', 'KELUAR', 99999, 'CC-A1', 'LUNAS', 0, 30600)")
        c.execute("INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, keterangan, nominal, coa_kode, cost_center) VALUES ('PC-B', 1, '2026-05-10', 'Nota B', 99999, 'ACC_OPS_LAP', 'CC-A1')")

        conn.commit()

        captured = {}

        def _fake_pdf(payload, **kwargs):
            captured["payload"] = payload
            class _R:
                content = b"%PDF"
                mime_type = "application/pdf"
                renderer_version = "1"
            return _R()

        with _patched_db(c, project_profitability_api), \
             patch.object(project_profitability_api, "render_business_document", _fake_pdf):
            with pytest.raises(HTTPException) as exc_info:
                project_profitability_api.get_project_profitability("CC-B1")
            assert exc_info.value.status_code == 404

            res = project_profitability_api.get_project_profitability("CC-A1")
            assert res["summary"]["total_pendapatan_sen"] == 800000
            assert res["summary"]["total_hpp_sen"] == 146000  # 121k material + 25k workshop (Opsi 2A)
            assert res["summary"]["total_upah_sen"] == 40000
            assert res["summary"]["total_operasional_sen"] == -15000
            assert res["summary"]["total_biaya_sen"] == 171000
            assert res["summary"]["laba_bersih_sen"] == 629000
            assert res["sections"]["lainnya"]["total_sen"] == 0

            assert [x["kode"] for x in res["transactions"]["sales_invoices"]] == ["SI-OK"]
            assert [x["kode"] for x in res["transactions"]["contractor_billings"]] == ["KW-OK"]
            assert [x["kode"] for x in res["transactions"]["upah_slips"]] == ["UP-A"]
            assert [x["petty_cash_index_id"] for x in res["transactions"]["petty_cash_expenses"]] == ["PC-A"]

            pi_map = {pi["kode"]: pi for pi in res["transactions"]["purchase_invoices"]}
            assert list(sorted(pi_map.keys())) == ["PI-NONPKP", "PI-PKP"]
            assert pi_map["PI-NONPKP"]["total_proyek"] == 121000
            assert pi_map["PI-PKP"]["total_proyek"] == 220000

            project_profitability_api.get_project_profitability_pdf("CC-A1")
            row_by_coa = {r["kode"]: r["nominal"] for r in captured["payload"]["rows"]}
            assert row_by_coa["ACC_OPS_LAP"] == 15000  # koreksi/retur biaya negatif -> tampil +15000 (pengurang biaya)
            assert sum(row_by_coa.values()) == res["summary"]["laba_bersih_sen"]
    finally:
        conn.close()


def test_executive_project_cash_overhead_unallocated_cogs_contra_rounding_and_float_drift():
    conn, c = _build_zero_seed_db()
    try:
        c.execute("INSERT INTO cost_centers(kode, nama, nilai_kontrak, customer_kode, branch_id) VALUES ('CC-1', 'Proyek Satu', 1000000, 'CL-01', 30500)")
        c.execute("INSERT INTO cost_centers(kode, nama, nilai_kontrak, customer_kode, branch_id) VALUES ('CC-2', 'Proyek Dua', 1000000, 'CL-01', 30500)")
        c.execute("INSERT INTO cost_centers(kode, nama, nilai_kontrak, customer_kode, branch_id) VALUES ('CC-3', 'Proyek Tiga', 1000000, 'CL-01', 30500)")

        # Prior period (2026-06) with net negative overhead pool (test no max(0, ...) clamping on prior!)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-P6', '2026-06-15', 'EXP', 30500, 'manual', 'P6')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-P6', 1, 'ACC_MAT_PRJ', 10000, 0, 'CC-1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-P6', 2, 'ACC_MAT_PRJ', 10000, 0, 'CC-2', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-P6', 3, 'ACC_MAT_PRJ', 10000, 0, 'CC-3', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-P6', 4, 'ACC_CTR_EXP', 0, 1000, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-P6', 5, 'ACC_RTL_COGS', 7000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-P6', 6, 'ACC_KAS_A', 0, 36000, 30500)")

        # Current period (2026-07):
        # Direct costs: CC-1 = 10 sen (0.10), CC-2 = 30 sen (0.30), CC-3 = 20 sen (0.20) -> 0.10 + 0.20 + 0.30 float-drift trap!
        # Plus CC-1 has 1000 sen on ACC_OPS_LAP? Let's keep CC-1=10, CC-2=30, CC-3=20 so weights=10,30,20 (total 60) -> 0.10 + 0.30 + 0.20 = 0.60 exact!
        # Unassigned PL (cost_center IS NULL):
        # - ACC_GAJI_ZEBRA (setting akun_gaji): +10,000 sen -> Pool Gaji
        # - ACC_BPJS_KTR (setting akun_beban_bpjs_kes): +5,001 sen -> Pool Gaji (total Pool Gaji = 15,001 sen, ganjil!)
        # - ACC_GAJI_PALSU (nama mengandung "Gaji", bukan setting & bukan PILAR_GAJI_KANTOR): +4,000 sen -> Pool Ops
        # - ACC_WKS_OPS (ROLE_COGS + PILAR_OPS): +3,000 sen -> Pool Ops
        # - ACC_CTR_EXP (ROLE_EXPENSE_CONTRA, kredit 999 sen): -999 sen -> Pool Ops (total Pool Ops = 6,001 sen)
        # - ACC_RTL_COGS (ROLE_COGS tanpa pilar): +50,000 sen -> unallocated_cogs (TIDAK masuk overhead proyek!)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-C7', '2026-07-10', 'EXP', 30500, 'manual', 'C7')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-C7', 1, 'ACC_MAT_PRJ', 10, 0, 'CC-1', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-C7', 2, 'ACC_MAT_PRJ', 30, 0, 'CC-2', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-C7', 3, 'ACC_MAT_PRJ', 20, 0, 'CC-3', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C7', 4, 'ACC_GAJI_ZEBRA', 10000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C7', 5, 'ACC_BPJS_KTR', 5001, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C7', 6, 'ACC_GAJI_PALSU', 4000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C7', 7, 'ACC_WKS_OPS', 3000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C7', 8, 'ACC_CTR_EXP', 0, 999, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C7', 9, 'ACC_RTL_COGS', 50000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C7', 10, 'ACC_BNK_A', 0, 71062, 30500)")
        conn.commit()

        with _patched_db(c, executive_project_cash_api, project_cash_absorption_api):
            res = executive_project_cash_api.rep_executive_project_cash(mode="monthly", year="2026", month="7")

        s = res["summary"]
        assert s["pool_overhead_gaji"] == 150.01
        assert s["pool_overhead_ops"] == 60.01
        assert s["total_pool_overhead"] == 210.02
        assert s["unallocated_cogs"] == 500.0
        assert s["prior_unallocated_cogs"] == 70.0
        assert s["grand_prior_overhead"] == -10.0  # tidak di-clamp ke 0
        assert s["grand_overhead_gaji"] == 150.01
        assert s["grand_overhead_ops"] == 60.01
        assert s["grand_overhead_allocated"] == 210.02
        assert s["grand_total_direct"] == 0.6
        assert res["clients"][0]["subtotal_total_direct"] == 0.6
        # Total GL PL expense 2026-07: 60 (direct) + 15001 (gaji) + 6001 (ops) + 50000 (unallocated cogs) = 71062 sen = 710.62
        assert s["total_gl_expense_reconciled"] == 710.62

        # Verifikasi distribusi fallback saat bobot direct == 0 (periode 2026-09 punya overhead tanpa direct cost)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-C9', '2026-09-10', 'EXP', 30500, 'manual', 'C9')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C9', 1, 'ACC_OPS_KTR', 100, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-C9', 2, 'ACC_BNK_A', 0, 100, 30500)")
        conn.commit()
        with _patched_db(c, executive_project_cash_api, project_cash_absorption_api):
            res_zero = executive_project_cash_api.rep_executive_project_cash(mode="monthly", year="2026", month="9")
        assert res_zero["summary"]["pool_overhead_ops"] == 1.0
        assert res_zero["summary"]["grand_overhead_ops"] == 1.0
        assert sum(round(p["ovh_ops"] * 100) for p in res_zero["projects"]) == 100
    finally:
        conn.close()


def test_cash_absorption_and_executive_pkp_unpaid_ap_expense_partial_and_unpaid():
    conn, c = _build_zero_seed_db()
    try:
        c.execute("INSERT INTO cost_centers(kode, nama, nilai_kontrak, customer_kode, branch_id) VALUES ('CC-PKP', 'Proyek PKP', 10000000, 'CL-01', 30500)")

        # Faktur 1 PKP 2026-07-05: DPP 100,000 sen + PPN 11,000 sen = Total 111,000 sen (100% belum dibayar)
        c.execute("INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, branch_id) VALUES ('PI-P1', '2026-07-05', 'VN-01', 'CC-PKP', 100000, 11000, 111000, 'OUTSTANDING', 30500)")
        c.execute("INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, branch_id) VALUES ('PI-P1', 1, 'ACC_MAT_PRJ', 'CC-PKP', 100000, 0, 30500)")
        c.execute("INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES ('PI-P1', 1, 'TX-PPN', 11000)")

        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-PI1', '2026-07-05', 'PUR', 30500, 'purchase_invoice', 'PI-P1')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-PI1', 1, 'ACC_MAT_PRJ', 100000, 0, 'CC-PKP', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-PI1', 2, 'ACC_PPN_IN', 11000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, vendor_kode, branch_id) VALUES ('JH-PI1', 3, 'ACC_HUT_A', 0, 111000, 'VN-01', 30500)")

        # Faktur 2 PKP 2026-07-06: 2 baris (100,000 + 50,000 DPP; total 166,500 incl PPN), dibayar 1/3 (55,500)
        c.execute("INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, cost_center, total_before_tax, total_tax, total, status, branch_id) VALUES ('PI-P2', '2026-07-06', 'VN-01', 'CC-PKP', 150000, 16500, 166500, 'PARTIAL', 30500)")
        c.execute("INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, branch_id) VALUES ('PI-P2', 1, 'ACC_MAT_PRJ', 'CC-PKP', 100000, 0, 30500)")
        c.execute("INSERT INTO purchase_invoice_lines(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, branch_id) VALUES ('PI-P2', 2, 'ACC_OPS_LAP', 'CC-PKP', 50000, 0, 30500)")
        c.execute("INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES ('PI-P2', 1, 'TX-PPN', 11000)")
        c.execute("INSERT INTO purchase_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES ('PI-P2', 2, 'TX-PPN', 5500)")

        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-PI2', '2026-07-06', 'PUR', 30500, 'purchase_invoice', 'PI-P2')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-PI2', 1, 'ACC_MAT_PRJ', 100000, 0, 'CC-PKP', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-PI2', 2, 'ACC_OPS_LAP', 50000, 0, 'CC-PKP', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-PI2', 3, 'ACC_PPN_IN', 16500, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, vendor_kode, branch_id) VALUES ('JH-PI2', 4, 'ACC_HUT_A', 0, 166500, 'VN-01', 30500)")

        c.execute("INSERT INTO payment_out_header(kode, tanggal, vendor_kode, payment_method_kode, nominal_total, status, branch_id) VALUES ('PO-P2', '2026-07-07', 'VN-01', 'CASH', 55500, 'POSTED', 30500)")
        c.execute("INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, nominal_alokasi, branch_id) VALUES ('PO-P2', 1, 'PI-P2', 55500, 30500)")

        # Biaya kas langsung Rp 200 (20,000 sen)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-CASH', '2026-07-08', 'PAY', 30500, 'kas_keluar', 'KK-1')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, cost_center, branch_id) VALUES ('JH-CASH', 1, 'ACC_UPAH_DIR', 20000, 0, 'CC-PKP', 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-CASH', 2, 'ACC_KAS_A', 0, 20000, 30500)")
        conn.commit()

        with _patched_db(c, project_cash_absorption_api, executive_project_cash_api):
            abs_res = project_cash_absorption_api.rep_project_cash_absorption()
            exec_res = executive_project_cash_api.rep_executive_project_cash(mode="all")

        p_abs = abs_res["projects"][0]
        assert p_abs["total_incurred"] == 2700.0
        assert p_abs["unpaid_ap"] == 2220.0
        assert p_abs["unpaid_ap_expense"] == 2000.0
        assert p_abs["kas_keluar_riil"] == 700.0
        assert p_abs["sisa_kas_murni"] == -700.0

        p_exec = exec_res["projects"][0]
        assert p_exec["unpaid_ap"] == 2220.0
        assert p_exec["unpaid_ap_expense"] == 2000.0
        assert p_exec["kas_keluar_riil"] == 700.0
    finally:
        conn.close()


def test_arus_kas_branch_isolation_and_psak2_counter_account_classification():
    conn, c = _build_zero_seed_db()
    try:
        # 1. Setor modal via kas_masuk (+500,000 sen)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-MOD', '2026-08-01', 'TX', 30500, 'kas_masuk', 'KM-1')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-MOD', 1, 'ACC_BNK_A', 500000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-MOD', 2, 'ACC_MOD_1', 0, 500000, 30500)")

        # 2. Prive pemilik via kas_keluar (-50,000 sen)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-PRV', '2026-08-02', 'TX', 30500, 'kas_keluar', 'KK-1')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-PRV', 1, 'ACC_PRV_1', 50000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-PRV', 2, 'ACC_BNK_A', 0, 50000, 30500)")

        # 3. Beli aset tetap via manual (-200,000 sen)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-AST', '2026-08-03', 'FA', 30500, 'manual', 'MN-1')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-AST', 1, 'ACC_AST_MSN', 200000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-AST', 2, 'ACC_BNK_A', 0, 200000, 30500)")

        # 4. Jurnal majemuk: bayar pokok pinjaman (-100,000) + biaya ops (-25,000)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-CMP', '2026-08-04', 'TX', 30500, 'kas_keluar', 'KK-2')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-CMP', 1, 'ACC_PINJ_B', 100000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-CMP', 2, 'ACC_OPS_KTR', 25000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-CMP', 3, 'ACC_BNK_A', 0, 125000, 30500)")

        # 5. Transfer antar rekening kas <-> bank (harus netral di Operasional)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-TRF', '2026-08-05', 'BNK', 30500, 'kas_keluar', 'KK-3')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-TRF', 1, 'ACC_KAS_A', 30000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-TRF', 2, 'ACC_BNK_A', 0, 30000, 30500)")

        # 6. Annual closing (excluded) & cabang lain (isolated)
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-CLS8', '2026-08-31', 'CLS', 30500, 'annual_closing_1', 'AC-8')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-CLS8', 1, 'ACC_BNK_A', 99000, 0, 30500)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-CLS8', 2, 'ACC_MOD_1', 0, 99000, 30500)")

        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode) VALUES ('JH-B8', '2026-08-06', 'TX', 30600, 'kas_masuk', 'KM-B')")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-B8', 1, 'ACC_BNK_B', 888000, 0, 30600)")
        c.execute("INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, branch_id) VALUES ('JH-B8', 2, 'ACC_MOD_1', 0, 888000, 30600)")
        conn.commit()

        with _patched_db(c, arus_kas_api):
            ak = arus_kas_api.rep_arus_kas(year="2026", month="08")

        akun_codes = {x["coa_kode"] for x in ak["akun_kas"]}
        assert "ACC_BNK_A" in akun_codes
        assert "ACC_KAS_A" in akun_codes
        assert "ACC_BNK_B" not in akun_codes

        assert ak["pendanaan"]["total"] == Decimal("3500.00")  # +5000 modal - 500 prive - 1000 pinjaman
        assert ak["investasi"]["total"] == Decimal("-2000.00")  # -2000 mesin
        assert ak["operasional"]["total"] == Decimal("-250.00")  # -250 bunga ops (+300-300 transfer netral)
        assert ak["kenaikan_kas_bersih"] == Decimal("1250.00")
        assert ak["is_verified"] is True
        assert ak["selisih_verifikasi"] == Decimal("0.00")
    finally:
        conn.close()


def test_dp_position_hardening_draft_waiting_resolved_cross_branch_and_void_dp_apply():
    conn, c = _build_zero_seed_db()
    try:
        c.execute("INSERT INTO cost_centers(kode, nama, nilai_kontrak, customer_kode, branch_id) VALUES ('CC-DP', 'Proyek DP', 1000000, 'CL-01', 30500)")

        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-P', '2026-07-01', 'CL-01', 'CC-DP', 100000, 'POSTED', 1, 30500)")
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-D', '2026-07-02', 'CL-01', 'CC-DP', 50000, 'DRAFT', 1, 30500)")
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-S', '2026-07-02', 'CL-01', 'CC-DP', 50000, 'SUPERSEDED', 1, 30500)")
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-VA', '2026-07-03', 'CL-01', 'CC-DP', 50000, 'POSTED', 1, 30500)")
        c.execute("INSERT INTO sales_invoices(kode, tanggal, customer_kode, cost_center, total, status, is_active, branch_id) VALUES ('SI-B', '2026-07-03', 'CL-02', 'CC-DP', 50000, 'POSTED', 1, 30600)")

        c.execute("INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) VALUES ('KW-P', '2026-07-04', 'CC-DP', 'CL-01', 'TERMIN', 200000, 0, 200000, 200000, 'POSTED', 30500)")
        c.execute("INSERT INTO kwitansi(kode, tanggal, cost_center, customer_kode, tipe, dpp_sen, ppn_sen, nominal_tagihan_sen, nominal_cair_sen, status, branch_id) VALUES ('KW-D', '2026-07-04', 'CC-DP', 'CL-01', 'TERMIN', 90000, 0, 90000, 90000, 'DRAFT', 30500)")

        # dp_apply voided for SI-VA
        c.execute("INSERT INTO journal_header(kode, tanggal, modul, branch_id, source_type, source_kode, is_void) VALUES ('JH-VAPP', '2026-07-03', 'AR', 30500, 'dp_apply', 'DP-1-SI-VA', 1)")

        # Valid open DP (100,000 sen)
        c.execute("INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, anchor_1, anchor_2, branch_id) VALUES ('DP-1', '2026-07-01', 'CL-01', 'CASH', 100000, 'POSTED', 'DP', 'OPEN', 30500)")
        c.execute("INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, branch_id) VALUES ('DP-1', 1, 'SI-P', 25000, 30500)")
        c.execute("INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, branch_id) VALUES ('DP-1', 2, 'SI-D', 10000, 30500)")
        c.execute("INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, branch_id) VALUES ('DP-1', 3, 'SI-S', 10000, 30500)")
        c.execute("INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, branch_id) VALUES ('DP-1', 4, 'SI-VA', 15000, 30500)")
        c.execute("INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, nominal_alokasi, branch_id) VALUES ('DP-1', 5, 'SI-B', 10000, 30500)")
        c.execute("INSERT INTO payment_in_lines(header_kode, id, link_01, link_02, nominal_alokasi, branch_id) VALUES ('DP-1', 6, 'KW-P', 'KWITANSI_DP_AMORTIZATION', 15000, 30500)")
        c.execute("INSERT INTO payment_in_lines(header_kode, id, link_01, link_02, nominal_alokasi, branch_id) VALUES ('DP-1', 7, 'KW-D', 'KWITANSI_DP_AMORTIZATION', 10000, 30500)")

        # Invalid/Ghost DPs (must NOT appear in documents or customers)
        c.execute("INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, anchor_1, anchor_2, branch_id) VALUES ('DP-DFT', '2026-07-02', 'CL-01', 'CASH', 80000, 'DRAFT', 'DP', 'OPEN', 30500)")
        c.execute("INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, anchor_1, anchor_2, branch_id) VALUES ('DP-WAIT', '2026-07-02', 'CL-01', 'CASH', 70000, 'POSTED', 'DP', 'WAITING_PAYMENT', 30500)")
        c.execute("INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, anchor_1, anchor_2, branch_id) VALUES ('DP-RES', '2026-07-02', 'CL-01', 'CASH', 60000, 'POSTED', 'DP', 'RESOLVED', 30500)")
        c.execute("INSERT INTO payment_in_header(kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, anchor_1, anchor_2, branch_id) VALUES ('DP-BRB', '2026-07-02', 'CL-02', 'CASH', 50000, 'POSTED', 'DP', 'OPEN', 30600)")
        conn.commit()

        with _patched_db(c, reports_api):
            res = reports_api.rep_dp_position()

        assert [d["kode"] for d in res["documents"]] == ["DP-1"]
        assert res["documents"][0]["allocated"] == Decimal("400")  # 250 (SI-P) + 150 (KW-P)
        assert res["documents"][0]["sisa"] == Decimal("600")
        assert len(res["customers"]) == 1
        assert res["customers"][0]["total"] == Decimal("1000")
        assert res["customers"][0]["allocated"] == Decimal("400")
        assert res["customers"][0]["sisa"] == Decimal("600")

        assert len(res["projects"]) == 1
        assert res["projects"][0]["dp_applied"] == Decimal("400")
        assert res["projects"][0]["invoiced_value"] == Decimal("3500")  # SI-P (1000) + SI-VA (500) + KW-P (2000), tanpa SI-D/SI-S/KW-D/SI-B
    finally:
        conn.close()
