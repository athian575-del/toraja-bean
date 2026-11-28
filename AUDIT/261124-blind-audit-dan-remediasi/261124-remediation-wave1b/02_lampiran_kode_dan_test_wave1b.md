# LAMPIRAN KODE & BUKTI TEST VERBATIM — WAVE 1B

Dokumen ini memuat bukti mentah utuh tanpa pemotongan (`...`) sebagai lampiran dari [01_laporan_wave1b.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave1b/01_laporan_wave1b.md).

---

## BAGIAN 1 — ISI UTUH `00_SYSTEMATRIBUT\frozen_list.txt` (BARIS 1–94)

Sumber: [00_SYSTEMATRIBUT/frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt#L1-L94)

```text
# PROTOKOL OTORISASI FROZEN: 
# Jika agen menemukan status frozen pada file di daftar ini, dan ada detail yang harus diperbaiki/refactor,
# AGEN DILARANG MENGABAIKAN ATAU SKIP. Agen WAJIB melaporkan detail cacat tersebut 
# dan MEMINTA OTORISASI dari pengguna (user) terlebih dahulu sebelum memodifikasinya.
# File yang masuk daftar ini dikunci oleh OS (attrib +r).
core\numbering.py
migrations\runner.py
frontend-v2\src\pages\WorkersPage.jsx
frontend-v2\src\pages\LaborGroupsPage.jsx
frontend-v2\src\pages\EmployeesPage.jsx
payroll\routes\payroll_api_router.py
payroll\repositories\employee_repo.py
payroll\repositories\worker_repo.py
payroll\repositories\group_repo.py
payroll\repositories\member_repo.py
frontend-v2\src\pages\VendorsPage.jsx
frontend-v2\src\pages\ClientsProjectsPage.jsx
routes\partner_api.py
routes\project_api.py
payroll\core\tax_calculator.py
payroll\services\upah_service.py
frontend-v2\src\pages\UpahLapanganPage.jsx
routes\inventory_api.py
frontend-v2\src\pages\InventoryItemsPage.jsx
banking\models.py
banking\repositories\account_repo.py
banking\repositories\statement_repo.py
frontend-v2\src\pages\GajiMingguanPage.jsx
payroll\services\gaji_mingguan_service.py
payroll\services\gaji_service.py
routes\tax_api.py
routes\coa_api.py
frontend-v2\src\pages\BankAccountsPage.jsx
frontend-v2\src\pages\TutupBukuPage.jsx
frontend-v2\src\pages\InventoryCategoriesPage.jsx
frontend-v2\src\pages\InventoryMovementsPage.jsx
frontend-v2\src\pages\InventoryStocktakePage.jsx
core\tax_helper.py
routes\sales_api.py
routes\purchase_api.py
routes\fixed_asset_api.py
routes\reports_api.py
gl_engine\reports.py
routes\period_routes.py
payroll\domain\bpjs_calculator.py
payroll\domain\pph21_calculator.py
payroll\domain\payroll_orchestrator.py
payroll\repositories\statutory_repo.py
frontend-v2\src\api\payroll.js
frontend-v2\src\pages\BankStatementsPage.jsx
frontend-v2\src\api\enums.js
frontend-v2\src\pages\KasKecilPage.jsx
frontend-v2\src\pages\KasKeluarPage.jsx
frontend-v2\src\pages\KasMasukPage.jsx
frontend-v2\src\pages\AsetDaftarPage.jsx
frontend-v2\src\pages\GajiKantorPage.jsx
frontend-v2\src\pages\DasarPajakPage.jsx
rab\repositories.py
rab\routes.py
banking\routes\bank_api_router.py
frontend-v2\src\api\bank.js
frontend-v2\src\components\BankExportPanel.jsx
routes\petty_cash_api.py
frontend-v2\src\api\purchase.js
frontend-v2\src\pages\SalesInvoicesPage.jsx
frontend-v2\src\api\inventory.js
frontend-v2\src\pages\BankReconciliationPage.jsx
frontend-v2\src\api\bank_reconciliation.js
payroll\routes\pdf_api_router.py
frontend-v2\src\pages\PayrollPaymentsPage.jsx
version.json
core\version.py
frontend-v2\src\pages\PurchaseInvoicesPage.jsx
core\models.py
routes\journal_api.py
routes\bank_account_api.py
routes\dashboard_api.py
routes\branches_api.py
routes\settings_api.py
payroll\repositories\report_repo.py
routes\report_pdf_api.py
frontend-v2\src\pages\SalesPaymentsPage.jsx
frontend-v2\src\pages\JournalPage.jsx
routes\purchase_report_api.py
routes\purchase_order_api.py
routes\saldo_awal_api.py
core\po_match_service.py
routes\project_profitability_api.py
frontend-v2\src\api\petty_cash.js
frontend-v2\src\pages\KasKecilLaporanPage.jsx
frontend-v2\src\pages\DpPositionReportPage.jsx
frontend-v2\src\services\MutationRepository.js
frontend-v2\src\services\MutationEngine.js
frontend-v2\src\components\SyncQueueModal.jsx
```

---

## BAGIAN 2 — OUTPUT MENTAH PETA PEMANGGIL `JournalPayload`

Output mentah pemindaian AST terhadap seluruh file `.py` (di luar `.venv`, `__pycache__`, `backup`, `scratch`, `tests`, `graphify-out`):

```text
AUDIT\2026-09-24_VERBATIM_ERP_AUDIT\_tools\test_journal_validation.py:23: cost_center=<NOT SET> | modul='test' | source_type=?
AUDIT\2026-09-24_VERBATIM_ERP_AUDIT\_tools\test_journal_validation.py:29: cost_center=<NOT SET> | modul='test' | source_type=?
AUDIT\2026-09-24_VERBATIM_ERP_AUDIT\_tools\test_journal_validation.py:35: cost_center=<NOT SET> | modul='test' | source_type=?
AUDIT\2026-09-24_VERBATIM_ERP_AUDIT\_tools\test_journal_validation.py:43: cost_center=<NOT SET> | modul='test' | source_type=?
AUDIT\muse_2026-09-24_VERBATIM_ERP_AUDIT\_tools\logic_probes.py:36: cost_center=<NOT SET> | modul='test' | source_type=?
core\commercial_tax_settlement_service.py:1365: cost_center=<NOT SET> | modul=SystemModule.TAX | source_type='commercial_tax_settlement'
core\journal_service.py:248: cost_center=<NOT SET> | modul=orig_header['modul'] | source_type='reversal'
core\reconciliation_service.py:607: cost_center=cost_center or '' | modul='JU' | source_type='bank_statements'
core\tax_settlement_service.py:942: cost_center=<NOT SET> | modul=SystemModule.TAX | source_type='tax_settlement'
payroll\services\gaji_mingguan_service.py:202: cost_center=<NOT SET> | modul=SystemModule.GAJI_MINGGUAN | source_type='gaji_mingguan_header'
payroll\services\gaji_mingguan_service.py:299: cost_center=<NOT SET> | modul=SystemModule.GAJI_MINGGUAN | source_type='gaji_mingguan_header'
payroll\services\gaji_service.py:1049: cost_center=<NOT SET> | modul=SystemModule.GAJI | source_type='gaji_header'
payroll\services\gaji_service.py:1139: cost_center=<NOT SET> | modul=SystemModule.GAJI | source_type='gaji_header'
payroll\services\kasbon_service.py:298: cost_center=<NOT SET> | modul=SystemModule.KASBON | source_type='kasbon'
payroll\services\kasbon_service.py:414: cost_center=<NOT SET> | modul=SystemModule.KASBON | source_type='kasbon'
payroll\services\kasbon_service.py:486: cost_center=<NOT SET> | modul=SystemModule.KASBON | source_type='kasbon_pelunasan'
payroll\services\kasbon_service.py:527: cost_center=<NOT SET> | modul=SystemModule.KASBON | source_type='kasbon_reimbursement'
payroll\services\payroll_payment_service.py:630: cost_center=<NOT SET> | modul=SystemModule.PAYROLL_PAYMENT | source_type='payment_out_header'
payroll\services\upah_service.py:915: cost_center=<NOT SET> | modul=SystemModule.UPAH | source_type='upah_header'
payroll\services\upah_service.py:1012: cost_center=<NOT SET> | modul=SystemModule.UPAH | source_type='upah_header'
routes\annual_closing_routes.py:667: cost_center=<NOT SET> | modul=SystemModule.YEAR_END_CLOSING | source_type='annual_closing_j1'
routes\annual_closing_routes.py:750: cost_center=<NOT SET> | modul=SystemModule.YEAR_END_CLOSING | source_type='annual_closing_j2'
routes\annual_closing_routes.py:891: cost_center=<NOT SET> | modul=SystemModule.YEAR_END_CLOSING | source_type='annual_closing_reversal_j2'
routes\annual_closing_routes.py:919: cost_center=<NOT SET> | modul=SystemModule.YEAR_END_CLOSING | source_type='annual_closing_reversal_j1'
routes\contractor_billing_api.py:1988: cost_center=inv['cost_center'] | modul='PJ' | source_type='kwitansi'
routes\contractor_billing_api.py:2943: cost_center=inv.get('cost_center') | modul='PJ' | source_type='kwitansi'
routes\customer_dp_api.py:631: cost_center=<NOT SET> | modul=SystemModule.SALES_RECEIPT | source_type='payment_in_header'
routes\customer_dp_api.py:881: cost_center=<NOT SET> | modul=SystemModule.SALES_RECEIPT | source_type='payment_in_header'
routes\customer_dp_api.py:1178: cost_center=kwt_cc | modul=SystemModule.SALES_RECEIPT | source_type='dp_apply'
routes\customer_dp_api.py:1603: cost_center=<NOT SET> | modul=SystemModule.SALES_RECEIPT | source_type='dp_resolve'
routes\direct_sales_api.py:535: cost_center=b.cost_center | modul=SystemModule.SALES | source_type='sales_invoices'
routes\fixed_asset_api.py:317: cost_center=<NOT SET> | modul=SystemModule.ASSET | source_type='disposal'
routes\fixed_asset_api.py:533: cost_center=<NOT SET> | modul=SystemModule.ASSET | source_type='depreciation'
routes\inventory_api.py:1890: cost_center=<NOT SET> | modul=SystemModule.INVENTORY | source_type='inv_stocktakes'
routes\inventory_api.py:1333: cost_center=body.cost_center or '' | modul=SystemModule.INVENTORY | source_type='inv_movements'
routes\inventory_return_api.py:287: cost_center=body.cost_center | modul=SystemModule.INVENTORY | source_type='inv_movements'
routes\journal_api.py:133: cost_center=b.cost_center or None | modul=b.modul | source_type='journal_api'
routes\petty_cash_api.py:1223: cost_center=pc['cost_center'] | modul=SystemModule.KAS_KECIL | source_type='petty_cash'
routes\petty_cash_api.py:1527: cost_center=<NOT SET> | modul=SystemModule.KAS_KECIL | source_type='petty_cash'
routes\petty_cash_api.py:1620: cost_center=pc['cost_center'] or '' | modul=SystemModule.KASBON | source_type='kasbon'
routes\petty_cash_api.py:1738: cost_center=<NOT SET> | modul=SystemModule.KAS_KECIL | source_type='petty_cash_refund'
routes\petty_cash_api.py:1012: cost_center=b.cost_center | modul=SystemModule.KAS_KECIL | source_type='petty_cash'
routes\petty_cash_api.py:1124: cost_center=b.cost_center | modul=SystemModule.KAS_KECIL | source_type='petty_cash'
routes\purchase_api.py:1538: cost_center=<NOT SET> | modul=SystemModule.PURCHASE_PAYMENT | source_type='payment_out_header'
routes\purchase_api.py:986: cost_center=b.cost_center | modul=SystemModule.PURCHASE | source_type='purchase_invoices'
routes\purchase_api.py:2331: cost_center=b.cost_center | modul=SystemModule.PURCHASE | source_type='purchase_invoices'
routes\purchase_api.py:2382: cost_center=b.cost_center | modul=SystemModule.PURCHASE | source_type='payments'
routes\sales_api.py:1503: cost_center=<NOT SET> | modul=SystemModule.SALES_RECEIPT | source_type='payment_in_header'
routes\sales_api.py:1017: cost_center=b.cost_center | modul=SystemModule.SALES | source_type='sales_invoices'
routes\transactions_api.py:348: cost_center=(b.cost_center or '').strip() or None | modul=b.modul | source_type='transactions_api'
```

*(Catatan: nomor baris `core\reconciliation_service.py:607` adalah posisi sebelum perbaikan; setelah penambahan `_build_quick_adjust_lines`, `JournalPayload` tersebut berada di `core\reconciliation_service.py:635`.)*

---

## BAGIAN 3 — ISI AKHIR VERBATIM FUNGSI YANG BERUBAH PADA KEDUA FILE PRODUKSI

### 3.1 `core/journal_service.py` — `_insert` (Baris 597–679)
Sumber: [core/journal_service.py:597-679](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L597-L679)

```python
def _insert(c, payload: JournalPayload) -> str:
    normalized_lines = [
        (line, to_sen(line.debit), to_sen(line.kredit))
        for line in payload.lines
    ]
    total_debit = sum(debit_sen for _, debit_sen, _ in normalized_lines)
    total_kredit = sum(kredit_sen for _, _, kredit_sen in normalized_lines)

    if total_debit != total_kredit:
        raise HTTPException(
            400,
            f"Jurnal tidak seimbang setelah konversi sen! "
            f"Total Debit: {from_sen(total_debit)}, Total Kredit: {from_sen(total_kredit)}"
        )

    try:
        branch_id = get_current_branch_id(c)
        ext_ref = payload.no_ref_eksternal.strip() if payload.no_ref_eksternal else ""
        rev_kode = payload.reversal_of_kode if payload.reversal_of_kode else None
        source_kode = payload.source_kode if payload.source_kode else ""
        c.execute(
            """INSERT INTO journal_header
               (kode,tanggal,modul,keterangan,source_type,source_kode,created_by,branch_id,no_ref_eksternal,reversal_of_kode)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (payload.no_dokumen, payload.tanggal, payload.modul, payload.keterangan,
             payload.source_type, source_kode, payload.created_by, branch_id, ext_ref, rev_kode)
        )

        # BUG-009 fix: blok UPDATE ini dihapus — source_kode sekarang selalu diisi
        # oleh caller (journal_api.py) sebelum masuk ke _insert().
        # Menghilangkan 2-round-trip dan potensi state inkonsisten jika UPDATE gagal.


        header_cc = (payload.cost_center or "").strip() or None
        fallback_report_types: dict[str, str] = {}
        if header_cc:
            fallback_coas = list({
                l.coa_kode
                for l, debit_sen, kredit_sen in normalized_lines
                if (debit_sen != 0 or kredit_sen != 0)
                and not (l.cost_center or "").strip()
                and l.coa_kode
            })
            if fallback_coas:
                placeholders = ",".join(["?"] * len(fallback_coas))
                rt_rows = c.execute(
                    f"SELECT c.kode, cat.report_type "
                    f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
                    f"WHERE c.kode IN ({placeholders})",
                    tuple(fallback_coas),
                ).fetchall()
                fallback_report_types = {r["kode"]: r["report_type"] for r in rt_rows}

        line_id = 0
        for l, debit_sen, kredit_sen in normalized_lines:
            if debit_sen != 0 or kredit_sen != 0:
                line_id += 1
                line_cc = (l.cost_center or "").strip() or None
                if line_cc is not None:
                    cc = line_cc
                elif header_cc is not None and fallback_report_types.get(l.coa_kode) == "PL":
                    cc = header_cc
                else:
                    cc = None
                ck = l.customer_kode or payload.customer_kode or None
                vk = l.vendor_kode or payload.vendor_kode or None
                ek = l.employee_kode or None
                wk = l.worker_kode or None

                c.execute(
                    """INSERT INTO journal_lines
                       (header_kode,id,coa_kode,debit,kredit,keterangan,cost_center,customer_kode,vendor_kode,employee_kode,worker_kode,branch_id)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (payload.no_dokumen, line_id, l.coa_kode, debit_sen, kredit_sen, l.keterangan, cc, ck, vk, ek, wk, branch_id)
                )

        return payload.no_dokumen

    except c.integrity_error() as e:
        if 'no_dokumen' in str(e) or 'kode' in str(e):
            raise HTTPException(400, f"No. Dokumen '{payload.no_dokumen}' sudah digunakan.")
        raise
```

### 3.2 `core/reconciliation_service.py` — `_build_quick_adjust_lines` & `execute_quick_adjustment` (Baris 449–676)
Sumber: [core/reconciliation_service.py:449-676](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L449-L676)

```python
def _build_quick_adjust_lines(
    *,
    arah: str,
    bank_coa_kode: str,
    contra_coa_kode: str,
    contra_report_type: str,
    nominal_dec: Any,
    memo: str,
    cost_center: str | None = None,
) -> list[Any]:
    """Susun baris jurnal Quick Adjustment: baris bank (BS) tanpa cost_center,
    dan akun lawan hanya diberi cost_center jika report_type == 'PL'."""
    from core.journal_service import JournalLine

    clean_cc = _clean_text(cost_center)
    contra_cc = clean_cc if contra_report_type == "PL" and clean_cc else ""
    if arah == "CR":
        return [
            JournalLine(
                coa_kode=bank_coa_kode,
                debit=nominal_dec,
                kredit=from_sen(0),
                keterangan=memo,
                cost_center="",
            ),
            JournalLine(
                coa_kode=contra_coa_kode,
                debit=from_sen(0),
                kredit=nominal_dec,
                keterangan=memo,
                cost_center=contra_cc,
            ),
        ]
    return [
        JournalLine(
            coa_kode=contra_coa_kode,
            debit=nominal_dec,
            kredit=from_sen(0),
            keterangan=memo,
            cost_center=contra_cc,
        ),
        JournalLine(
            coa_kode=bank_coa_kode,
            debit=from_sen(0),
            kredit=nominal_dec,
            keterangan=memo,
            cost_center="",
        ),
    ]


def execute_quick_adjustment(
    *,
    bank_line_kode: str,
    contra_coa_kode: str,
    keterangan: str = "",
    cost_center: str | None = None,
    user_name: str,
) -> dict[str, Any]:
    """Buat jurnal penyesuaian instan untuk baris bank yang belum memiliki pencatatan di GL

    Contoh: Biaya administrasi bank, pendapatan bunga / jasa giro, atau pajak bunga.
    Menghasilkan Jurnal Umum (JU) resmi via write_journal() dan langsung mengaitkannya
    secara atomik dengan mutasi bank tersebut.
    """
    kode = _clean_text(bank_line_kode)
    contra_coa = _clean_text(contra_coa_kode)
    actor = _clean_text(user_name)
    if not kode:
        raise ValueError("bank_line_kode wajib diisi")
    if not contra_coa:
        raise ValueError("contra_coa_kode (COA lawan penyesuaian) wajib diisi")
    if not actor:
        raise ValueError("Identitas pengguna (user_name) wajib diisi")

    with db() as c:
        c.begin_write()
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"bank-reconcile-adjust:{kode}")

        # 1. Pastikan bank line masih STAGING
        bank_line = c.execute(
            "SELECT bs.index_id, bs.account_id, ba.coa_kode AS bank_coa_kode, "
            "bs.tanggal, bs.arah, bs.nominal, bs.keterangan "
            "FROM bank_statements bs JOIN bank_accounts ba "
            "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
            "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
            (kode, branch_id),
        ).fetchone()
        if not bank_line:
            raise ValueError("Baris bank tidak ditemukan atau sudah direkonsiliasi.")

        # 2. Pastikan periode belum difinalisasi dan tidak terkunci
        periode = bank_line["tanggal"][:7]
        check_period_lock(c, bank_line["tanggal"])
        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header WHERE account_id=? AND periode=? AND branch_id=?",
            (bank_line["account_id"], periode, branch_id),
        ).fetchone():
            raise ValueError("Periode rekening ini sudah difinalisasi.")

        # 3. Validasi contra_coa: aktif, leaf, non-contra, bukan rekening bank sendiri,
        # sesuai arah mutasi, dan bukan akun modul bisnis/pajak/gaji/HPP.
        if contra_coa == bank_line["bank_coa_kode"]:
            raise ValueError("COA lawan tidak boleh sama dengan COA rekening bank yang direkonsiliasi.")

        target_coa = c.execute(
            "SELECT c.kode, c.nama, c.is_leaf, c.is_contra, "
            "COALESCE(c.anchor_1, '') AS anchor_1, "
            "cat.report_type, cat.normal_balance "
            "FROM coa c "
            "JOIN coa_categories cat ON cat.id = c.category_id "
            "WHERE c.kode=? AND c.is_active=1",
            (contra_coa,),
        ).fetchone()
        if not target_coa:
            raise ValueError(f"COA lawan {contra_coa} tidak ditemukan atau tidak aktif.")
        if int(target_coa["is_leaf"] or 0) != 1:
            raise ValueError(f"COA lawan {contra_coa} adalah akun induk dan tidak dapat dipakai dalam transaksi.")
        if int(target_coa["is_contra"] or 0) != 0:
            raise ValueError(f"COA lawan {contra_coa} adalah akun kontra dan tidak diizinkan untuk penyesuaian bank.")

        if bank_line["arah"] == "CR":
            if (
                target_coa["report_type"] != "PL"
                or target_coa["normal_balance"] != "K"
                or target_coa["anchor_1"] != "ROLE_REVENUE_OTHER"
            ):
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi masuk. "
                    "Hanya akun Pendapatan Non-Operasional/Bunga Bank (ROLE_REVENUE_OTHER) yang diizinkan."
                )
        else:
            if (
                target_coa["report_type"] != "PL"
                or target_coa["normal_balance"] != "D"
                or target_coa["anchor_1"] not in ("ROLE_EXPENSE_OPERATIONAL", "ROLE_EXPENSE_OTHER")
            ):
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' ditolak untuk Quick Adjustment mutasi keluar. "
                    "Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan."
                )

            blocked_expense_keys = (
                "akun_gaji",
                "akun_beban_pph21",
                "akun_beban_pph_final_umkm",
                "akun_beban_pph_final_konstruksi",
                "inv_coa_hpp",
            )
            placeholders_b = ",".join("?" for _ in blocked_expense_keys)
            blocked_rows = c.execute(
                f"SELECT key, value FROM settings "
                f"WHERE key IN ({placeholders_b}) AND COALESCE(value, '') <> ''",
                blocked_expense_keys,
            ).fetchall()
            blocked_coas = {r["value"]: r["key"] for r in blocked_rows if r["value"]}
            if contra_coa in blocked_coas:
                raise ValueError(
                    f"COA '{contra_coa} — {target_coa['nama']}' terikat pengaturan modul "
                    f"({blocked_coas[contra_coa]}) dan tidak diizinkan untuk Quick Adjustment rekonsiliasi bank."
                )

        # 4. Buat JournalPayload untuk write_journal
        from core.journal_service import JournalPayload, write_journal
        from core.money import from_sen
        from core.numbering import generate_kode

        jh_kode = generate_kode(c, "journal", transaction_date=bank_line["tanggal"])
        memo = _clean_text(keterangan) or bank_line["keterangan"] or f"Penyesuaian rekonsiliasi {kode}"
        nominal_dec = from_sen(bank_line["nominal"])
        clean_cc = _clean_text(cost_center)

        # Bank arah CR = Uang Masuk ke Bank (Bank DEBIT, Pendapatan/Lawan KREDIT)
        # Bank arah DB = Uang Keluar dari Bank (Beban/Lawan DEBIT, Bank KREDIT)
        # Baris akun bank (BS) tidak boleh menerima cost_center; akun lawan hanya menerima cost_center jika PL.
        lines = _build_quick_adjust_lines(
            arah=bank_line["arah"],
            bank_coa_kode=bank_line["bank_coa_kode"],
            contra_coa_kode=contra_coa,
            contra_report_type=target_coa["report_type"],
            nominal_dec=nominal_dec,
            memo=memo,
            cost_center=clean_cc,
        )

        payload = JournalPayload(
            tanggal=bank_line["tanggal"],
            no_dokumen=jh_kode,
            modul="JU",
            lines=lines,
            keterangan=memo,
            cost_center=clean_cc,
            source_type="bank_statements",
            source_kode=kode,
            created_by=actor,
        )
        write_journal(c, payload)

        # 5. Dapatkan journal_lines.id untuk baris akun bank
        jl_bank = c.execute(
            "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=? AND branch_id=?",
            (jh_kode, bank_line["bank_coa_kode"], branch_id),
        ).fetchone()
        if not jl_bank:
            raise ValueError("Gagal memetakan baris jurnal akun bank.")

        # 6. Kaitkan bank_statements via Central Single Gatekeeper (verifikasi nominal & arah atomik)
        from core.audit_links import verify_and_claim_bank_statement
        verify_and_claim_bank_statement(
            c,
            index_id=kode,
            ref_module="journal",
            ref_kode=jh_kode,
            nominal_sen=int(bank_line["nominal"]),
            arah=bank_line["arah"],
        )
        c.execute(
            "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
            (str(jl_bank["id"]), kode, branch_id),
        )

        return {
            "bank_line_kode": kode,
            "journal_kode": jh_kode,
            "journal_line_id": jl_bank["id"],
        }
```

---

## BAGIAN 4 — ISI UTUH `tests/test_wave1b_cost_center_pl_only.py` (BARIS 1–329)

Sumber: [tests/test_wave1b_cost_center_pl_only.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave1b_cost_center_pl_only.py#L1-L329)

```python
import shutil
import sqlite3
from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.database as core_database
import core.reconciliation_service as recon_svc
import routes.misc_api as misc_api
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.journal_service import JournalLine, JournalPayload, write_journal
from core.reconciliation_service import execute_quick_adjustment
from migrations.runner import _create_database, _seed_data


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) "
        "VALUES (10001, 'HQ1B', 'Kantor Pusat Wave 1B', 1)"
    )
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('current_branch_id', '10001')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('head_branch_id', '10001')")
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'W1B' WHERE is_active = 1")

    cats = [
        ("AST", "Aset", "D", "BS", 1),
        ("LIA", "Liabilitas", "K", "BS", 2),
        ("REV", "Pendapatan", "K", "PL", 3),
        ("EXP", "Beban", "D", "PL", 4),
    ]
    for kode, nama, nb, rt, ur in cats:
        adapter.execute(
            "INSERT OR IGNORE INTO coa_categories(kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, 1, 10001)",
            (kode, nama, nb, rt, ur),
        )
    cat_ids = {r["kode"]: r["id"] for r in adapter.execute("SELECT id, kode FROM coa_categories").fetchall()}

    # Sengaja menyertakan kode COA non-konvensional ('9101' BS dan '1801' PL) untuk
    # memastikan penentuan BS vs PL berasal dari coa_categories.report_type, bukan prefix digit.
    coas = [
        ("10201", "Bank Operasional", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("11501", "PPN Masukan", cat_ids["AST"], None),
        ("20101", "Hutang Usaha", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("9101", "Aset Titipan Non-Prefix", cat_ids["AST"], None),
        ("40101", "Pendapatan Proyek", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("40201", "Pendapatan Jasa Giro", cat_ids["REV"], "ROLE_REVENUE_OTHER"),
        ("60101", "Beban Administrasi Bank", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
        ("1801", "Beban Proyek Non-Prefix", cat_ids["EXP"], "ROLE_EXPENSE_OTHER"),
    ]
    for kode, nama, cid, anc1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cid, anc1),
        )

    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_kas', '10201')")
    adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES ('akun_hutang', '20101')")

    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRJ-ACT', 'Proyek Aktif', 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRJ-EXP', 'Proyek Eksplisit', 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO cost_centers(kode, nama, status, is_active, branch_id) "
        "VALUES ('PRJ-ZMB', 'Proyek Nonaktif', 'Selesai', 0, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, is_active, branch_id) "
        "VALUES ('VND-W1B', 'Vendor Uji W1B', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-W1B-01', 'Bank Uji W1B', '10101010', 'PT Wave 1B', '10201', 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("wave1b_pl_cc_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_wave1b_cc.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def test_wave1b_a_write_journal_header_cost_center_fallback_pl_only():
    """(a) Fallback payload.cost_center hanya mengisi baris COA bertipe report_type == 'PL', bukan 'BS'."""
    with db() as c:
        c.begin_write()
        j_kode = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-15",
                no_dokumen="JRN-W1B-MIX",
                modul="AP",
                keterangan="Faktur campur PL & BS",
                cost_center="PRJ-ACT",
                source_type="purchase_invoices",
                source_kode="PI-W1B-01",
                created_by="akuntan_w1b",
                lines=[
                    JournalLine(coa_kode="1801", debit=Decimal("1000000.00"), keterangan="Beban PL non-prefix"),
                    JournalLine(coa_kode="11501", debit=Decimal("110000.00"), keterangan="PPN Masukan BS"),
                    JournalLine(coa_kode="20101", kredit=Decimal("900000.00"), keterangan="Hutang BS", vendor_kode="VND-W1B"),
                    JournalLine(coa_kode="9101", kredit=Decimal("110000.00"), keterangan="Titipan BS non-prefix"),
                    JournalLine(coa_kode="40101", kredit=Decimal("100000.00"), keterangan="Pendapatan PL"),
                ],
            ),
        )
        rows = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (j_kode,),
        ).fetchall()

    by_coa = {r["coa_kode"]: r["cost_center"] for r in rows}
    assert by_coa["1801"] == "PRJ-ACT"
    assert by_coa["40101"] == "PRJ-ACT"
    assert by_coa["11501"] is None
    assert by_coa["20101"] is None
    assert by_coa["9101"] is None


def test_wave1b_b_write_journal_respects_explicit_line_cost_center():
    """(b) line.cost_center eksplisit tetap dihormati; hanya fallback kosong yang dibatasi ke PL."""
    with db() as c:
        c.begin_write()
        j_kode = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-15",
                no_dokumen="JRN-W1B-EXP",
                modul="JU",
                keterangan="Baris eksplisit vs fallback",
                cost_center="PRJ-ACT",
                source_type="journal_api",
                source_kode="JRN-W1B-EXP",
                created_by="akuntan_w1b",
                lines=[
                    JournalLine(coa_kode="60101", debit=Decimal("500000.00"), cost_center="PRJ-EXP", keterangan="PL eksplisit"),
                    JournalLine(coa_kode="1801", debit=Decimal("200000.00"), cost_center="", keterangan="PL fallback"),
                    JournalLine(coa_kode="10201", kredit=Decimal("400000.00"), cost_center="PRJ-EXP", keterangan="BS eksplisit"),
                    JournalLine(coa_kode="9101", kredit=Decimal("300000.00"), cost_center="", keterangan="BS fallback kosong"),
                ],
            ),
        )
        rows = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (j_kode,),
        ).fetchall()

    by_coa = {r["coa_kode"]: r["cost_center"] for r in rows}
    assert by_coa["60101"] == "PRJ-EXP"
    assert by_coa["1801"] == "PRJ-ACT"
    assert by_coa["10201"] == "PRJ-EXP"
    assert by_coa["9101"] is None


def test_wave1b_zombie_cost_center_guard_preserved():
    """Guard zombie cost_center tetap aktif untuk payload.cost_center (meski semua baris BS) maupun line.cost_center."""
    with db() as c:
        with pytest.raises(HTTPException) as exc_hdr:
            write_journal(
                c,
                JournalPayload(
                    tanggal="2026-11-15",
                    no_dokumen="JRN-W1B-ZMB1",
                    modul="JU",
                    keterangan="Zombie header pada baris BS",
                    cost_center="PRJ-ZMB",
                    source_type="journal_api",
                    source_kode="JRN-W1B-ZMB1",
                    created_by="akuntan_w1b",
                    lines=[
                        JournalLine(coa_kode="9101", debit=Decimal("100000.00")),
                        JournalLine(coa_kode="10201", kredit=Decimal("100000.00")),
                    ],
                ),
            )
        assert exc_hdr.value.status_code == 400
        assert "Zombie" in str(exc_hdr.value.detail)

        with pytest.raises(HTTPException) as exc_line:
            write_journal(
                c,
                JournalPayload(
                    tanggal="2026-11-15",
                    no_dokumen="JRN-W1B-ZMB2",
                    modul="JU",
                    keterangan="Zombie line",
                    source_type="journal_api",
                    source_kode="JRN-W1B-ZMB2",
                    created_by="akuntan_w1b",
                    lines=[
                        JournalLine(coa_kode="60101", debit=Decimal("100000.00"), cost_center="PRJ-ZMB"),
                        JournalLine(coa_kode="10201", kredit=Decimal("100000.00")),
                    ],
                ),
            )
        assert exc_line.value.status_code == 400
        assert "Zombie" in str(exc_line.value.detail)


def test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs():
    """(c) Quick Adjust dengan cost_center ke akun lawan PL: baris PL mendapat cost_center, baris Bank BS kosong."""
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-W1B-CR', 1, '2026-11-15', 'Jasa Giro Proyek', 5000000, 'CR', 105000000, 'STAGING', '2026-11', 10001)"
        )
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-W1B-DB', 1, '2026-11-16', 'Biaya Admin Transfer Proyek', 2500000, 'DB', 102500000, 'STAGING', '2026-11', 10001)"
        )

    res_cr = execute_quick_adjustment(
        bank_line_kode="STMT-W1B-CR",
        contra_coa_kode="40201",
        keterangan="Jasa giro",
        cost_center="PRJ-ACT",
        user_name="akuntan_w1b",
    )
    res_db = execute_quick_adjustment(
        bank_line_kode="STMT-W1B-DB",
        contra_coa_kode="60101",
        keterangan="Biaya admin",
        cost_center="PRJ-ACT",
        user_name="akuntan_w1b",
    )

    with db() as c:
        rows_cr = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_cr["journal_kode"],),
        ).fetchall()
        rows_db = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (res_db["journal_kode"],),
        ).fetchall()

    map_cr = {r["coa_kode"]: r["cost_center"] for r in rows_cr}
    map_db = {r["coa_kode"]: r["cost_center"] for r in rows_db}
    assert map_cr["10201"] is None
    assert map_cr["40201"] == "PRJ-ACT"
    assert map_db["10201"] is None
    assert map_db["60101"] == "PRJ-ACT"


def test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center():
    """(d) Quick Adjust menolak akun lawan BS via guard, dan pembentuk baris Quick Adjust untuk BS mengosongkan cost_center pada kedua baris."""
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES ('STMT-W1B-BS', 1, '2026-11-17', 'Mutasi akun BS', 1000000, 'DB', 101500000, 'STAGING', '2026-11', 10001)"
        )

    # Guard Quick Adjust tetap menolak akun lawan BS
    with pytest.raises(ValueError, match="ditolak untuk Quick Adjustment"):
        execute_quick_adjustment(
            bank_line_kode="STMT-W1B-BS",
            contra_coa_kode="9101",
            keterangan="Harus ditolak guard",
            cost_center="PRJ-ACT",
            user_name="akuntan_w1b",
        )

    # Pembentuk baris Quick Adjust terhadap report_type='BS' wajib mengosongkan cost_center di kedua baris
    build_fn = getattr(recon_svc, "_build_quick_adjust_lines", None)
    assert build_fn is not None, "_build_quick_adjust_lines harus tersedia untuk penegakan BS vs PL eksplisit"
    lines_bs = build_fn(
        arah="DB",
        bank_coa_kode="10201",
        contra_coa_kode="9101",
        contra_report_type="BS",
        nominal_dec=Decimal("10000.00"),
        memo="Uji BS contra",
        cost_center="PRJ-ACT",
    )
    with db() as c:
        c.begin_write()
        j_kode = write_journal(
            c,
            JournalPayload(
                tanggal="2026-11-17",
                no_dokumen="JRN-W1B-QABS",
                modul="JU",
                lines=lines_bs,
                keterangan="Uji BS contra",
                cost_center="PRJ-ACT",
                source_type="bank_statements",
                source_kode="STMT-W1B-BS-SIM",
                created_by="akuntan_w1b",
            ),
        )
        rows = c.execute(
            "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
            (j_kode,),
        ).fetchall()

    map_bs = {r["coa_kode"]: r["cost_center"] for r in rows}
    assert map_bs["10201"] is None
    assert map_bs["9101"] is None
```

---

## BAGIAN 5 — OUTPUT MENTAH PENUH EKSEKUSI `pytest` (FOTO SEBELUM & FOTO SESUDAH)

### 5.1 Foto Sebelum — `py -m pytest tests/test_wave1b_cost_center_pl_only.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only FAILED [ 20%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center FAILED [ 40%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [ 60%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs FAILED [ 80%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center FAILED [100%]

================================== FAILURES ===================================
_______ test_wave1b_a_write_journal_header_cost_center_fallback_pl_only _______

    def test_wave1b_a_write_journal_header_cost_center_fallback_pl_only():
        """(a) Fallback payload.cost_center hanya mengisi baris COA bertipe report_type == 'PL', bukan 'BS'."""
        with db() as c:
            c.begin_write()
            j_kode = write_journal(
                c,
                JournalPayload(
                    tanggal="2026-11-15",
                    no_dokumen="JRN-W1B-MIX",
                    modul="AP",
                    keterangan="Faktur campur PL & BS",
                    cost_center="PRJ-ACT",
                    source_type="purchase_invoices",
                    source_kode="PI-W1B-01",
                    created_by="akuntan_w1b",
                    lines=[
                        JournalLine(coa_kode="1801", debit=Decimal("1000000.00"), keterangan="Beban PL non-prefix"),
                        JournalLine(coa_kode="11501", debit=Decimal("110000.00"), keterangan="PPN Masukan BS"),
                        JournalLine(coa_kode="20101", kredit=Decimal("900000.00"), keterangan="Hutang BS", vendor_kode="VND-W1B"),
                        JournalLine(coa_kode="9101", kredit=Decimal("110000.00"), keterangan="Titipan BS non-prefix"),
                        JournalLine(coa_kode="40101", kredit=Decimal("100000.00"), keterangan="Pendapatan PL"),
                    ],
                ),
            )
            rows = c.execute(
                "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
                (j_kode,),
            ).fetchall()
    
        by_coa = {r["coa_kode"]: r["cost_center"] for r in rows}
        assert by_coa["1801"] == "PRJ-ACT"
        assert by_coa["40101"] == "PRJ-ACT"
>       assert by_coa["11501"] is None
E       AssertionError: assert 'PRJ-ACT' is None

tests\test_wave1b_cost_center_pl_only.py:144: AssertionError
---------------------------- Captured stdout setup ----------------------------
Seed: 43 numbering rules seeded and synchronized.
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9101' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_______ test_wave1b_b_write_journal_respects_explicit_line_cost_center ________

    def test_wave1b_b_write_journal_respects_explicit_line_cost_center():
        """(b) line.cost_center eksplisit tetap dihormati; hanya fallback kosong yang dibatasi ke PL."""
        with db() as c:
            c.begin_write()
            j_kode = write_journal(
                c,
                JournalPayload(
                    tanggal="2026-11-15",
                    no_dokumen="JRN-W1B-EXP",
                    modul="JU",
                    keterangan="Baris eksplisit vs fallback",
                    cost_center="PRJ-ACT",
                    source_type="journal_api",
                    source_kode="JRN-W1B-EXP",
                    created_by="akuntan_w1b",
                    lines=[
                        JournalLine(coa_kode="60101", debit=Decimal("500000.00"), cost_center="PRJ-EXP", keterangan="PL eksplisit"),
                        JournalLine(coa_kode="1801", debit=Decimal("200000.00"), cost_center="", keterangan="PL fallback"),
                        JournalLine(coa_kode="10201", kredit=Decimal("400000.00"), cost_center="PRJ-EXP", keterangan="BS eksplisit"),
                        JournalLine(coa_kode="9101", kredit=Decimal("300000.00"), cost_center="", keterangan="BS fallback kosong"),
                    ],
                ),
            )
            rows = c.execute(
                "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
                (j_kode,),
            ).fetchall()
    
        by_coa = {r["coa_kode"]: r["cost_center"] for r in rows}
        assert by_coa["60101"] == "PRJ-EXP"
        assert by_coa["1801"] == "PRJ-ACT"
        assert by_coa["10201"] == "PRJ-EXP"
>       assert by_coa["9101"] is None
E       AssertionError: assert 'PRJ-ACT' is None

tests\test_wave1b_cost_center_pl_only.py:181: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '9101' (Aset) normal balance DEBIT, tapi diisi KREDIT.
____ test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs _____

    def test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs():
        """(c) Quick Adjust dengan cost_center ke akun lawan PL: baris PL mendapat cost_center, baris Bank BS kosong."""
        with db() as c:
            c.begin_write()
            c.execute(
                "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
                "VALUES ('STMT-W1B-CR', 1, '2026-11-15', 'Jasa Giro Proyek', 5000000, 'CR', 105000000, 'STAGING', '2026-11', 10001)"
            )
            c.execute(
                "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
                "VALUES ('STMT-W1B-DB', 1, '2026-11-16', 'Biaya Admin Transfer Proyek', 2500000, 'DB', 102500000, 'STAGING', '2026-11', 10001)"
            )
    
        res_cr = execute_quick_adjustment(
            bank_line_kode="STMT-W1B-CR",
            contra_coa_kode="40201",
            keterangan="Jasa giro",
            cost_center="PRJ-ACT",
            user_name="akuntan_w1b",
        )
        res_db = execute_quick_adjustment(
            bank_line_kode="STMT-W1B-DB",
            contra_coa_kode="60101",
            keterangan="Biaya admin",
            cost_center="PRJ-ACT",
            user_name="akuntan_w1b",
        )
    
        with db() as c:
            rows_cr = c.execute(
                "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
                (res_cr["journal_kode"],),
            ).fetchall()
            rows_db = c.execute(
                "SELECT coa_kode, cost_center FROM journal_lines WHERE header_kode=? ORDER BY id",
                (res_db["journal_kode"],),
            ).fetchall()
    
        map_cr = {r["coa_kode"]: r["cost_center"] for r in rows_cr}
        map_db = {r["coa_kode"]: r["cost_center"] for r in rows_db}
>       assert map_cr["10201"] is None
E       AssertionError: assert 'PRJ-ACT' is None

tests\test_wave1b_cost_center_pl_only.py:269: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '10201' (Aset) normal balance DEBIT, tapi diisi KREDIT.
_ test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center _

    def test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center():
        """(d) Quick Adjust menolak akun lawan BS via guard, dan pembentuk baris Quick Adjust untuk BS mengosongkan cost_center pada kedua baris."""
        with db() as c:
            c.begin_write()
            c.execute(
                "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
                "VALUES ('STMT-W1B-BS', 1, '2026-11-17', 'Mutasi akun BS', 1000000, 'DB', 101500000, 'STAGING', '2026-11', 10001)"
            )
    
        # Guard Quick Adjust tetap menolak akun lawan BS
        with pytest.raises(ValueError, match="ditolak untuk Quick Adjustment"):
            execute_quick_adjustment(
                bank_line_kode="STMT-W1B-BS",
                contra_coa_kode="9101",
                keterangan="Harus ditolak guard",
                cost_center="PRJ-ACT",
                user_name="akuntan_w1b",
            )
    
        # Pembentuk baris Quick Adjust terhadap report_type='BS' wajib mengosongkan cost_center di kedua baris
        build_fn = getattr(recon_svc, "_build_quick_adjust_lines", None)
>       assert build_fn is not None, "_build_quick_adjust_lines harus tersedia untuk penegakan BS vs PL eksplisit"
E       AssertionError: _build_quick_adjust_lines harus tersedia untuk penegakan BS vs PL eksplisit
E       assert None is not None

tests\test_wave1b_cost_center_pl_only.py:296: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py", line 536, in execute_quick_adjustment
    raise ValueError(
    ...<2 lines>...
    )
ValueError: COA '9101 — Aset Titipan Non-Prefix' ditolak untuk Quick Adjustment mutasi keluar. Hanya akun Beban Operasional/Lain-lain non-HPP yang diizinkan.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only
FAILED tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center
FAILED tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs
FAILED tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center
================= 4 failed, 1 passed, 1070 warnings in 4.51s ==================
```

### 5.2 Foto Sebelum — `py -m pytest tests/ --ignore=tests/test_wave1b_cost_center_pl_only.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 203 items

tests/test_contractor_billing_closure.py::test_tb01_multi_apply_partial_dp_to_same_kwitansi_and_void PASSED [  0%]
tests/test_contractor_billing_closure.py::test_c2_multi_apply_dp_cross_month_period_checklist_reconciles PASSED [  0%]
tests/test_contractor_billing_closure.py::test_c2_void_payment_in_blocks_dp_document_400 PASSED [  1%]
tests/test_contractor_billing_closure.py::test_tb02_tb06_post_syncs_link02_list_source_invoice_and_tax_ledger PASSED [  1%]
tests/test_contractor_billing_closure.py::test_tb03_inactive_project_blocked_on_create_and_update PASSED [  2%]
tests/test_contractor_billing_closure.py::test_tb05_zero_ppn_rate_bp_and_retention_npwp_uniform PASSED [  2%]
tests/test_contractor_billing_closure.py::test_tb07_receipt_context_does_not_leak_other_branch_bank PASSED [  3%]
tests/test_contractor_billing_closure.py::test_tb09_sales_payment_kwitansi_pph_error_rounding_and_void PASSED [  3%]
tests/test_contractor_billing_wave1.py::test_a_void_termin_blocked_when_dp_resolved_409 PASSED [  4%]
tests/test_contractor_billing_wave1.py::test_b_void_termin_blocked_when_dp_void_409 PASSED [  4%]
tests/test_contractor_billing_wave1.py::test_c_void_retention_and_termin_same_year_atomic_and_zero_tax_summary PASSED [  5%]
tests/test_contractor_billing_wave1.py::test_d_void_termin_cross_fiscal_year_rejected_403 PASSED [  5%]
tests/test_contractor_billing_wave1.py::test_e_void_termin_before_doc_date_rejected_400 PASSED [  6%]
tests/test_contractor_billing_wave1.py::test_f_void_termin_blocked_when_active_retention_exists_despite_zero_flag PASSED [  6%]
tests/test_contractor_billing_wave1.py::test_g_retention_claim_tax_ledger_links_journal_kode_for_settlement PASSED [  7%]
tests/test_contractor_billing_wave1.py::test_h_npwp_compliance_enforced_when_ppn_off_and_setting_required PASSED [  7%]
tests/test_counter_audit_track_a.py::test_t1_1_saldo_awal_zero_sum_lock_and_delete PASSED [  8%]
tests/test_counter_audit_track_a.py::test_t1_2_inventory_stock_card_location_closing_balance PASSED [  8%]
tests/test_counter_audit_track_a.py::test_t1_3_payroll_orchestrator_negative_bruto_guard PASSED [  9%]
tests/test_counter_audit_track_a.py::test_t1_4_fixed_asset_ddb_remaining_months_and_put_guard PASSED [  9%]
tests/test_counter_audit_track_a.py::test_t2_1_customer_dp_void_anchor_guard PASSED [ 10%]
tests/test_counter_audit_track_a.py::test_t2_2_petty_cash_summary_cte PASSED [ 10%]
tests/test_counter_audit_track_a.py::test_t2_3_draft_gaji_mingguan_kode_sequence PASSED [ 11%]
tests/test_counter_audit_track_a.py::test_t2_4_get_or_create_valuation_idempotent PASSED [ 11%]
tests/test_counter_audit_track_a.py::test_t3_1_rab_atomic_approve_and_negative_ahs_guard PASSED [ 12%]
tests/test_counter_audit_track_a.py::test_t3_2_report_pdf_rab_status_and_slip_klip_cap PASSED [ 12%]
tests/test_counter_audit_track_a.py::test_t3_3_annual_closing_light_check_and_period_range PASSED [ 13%]
tests/test_counter_audit_track_a.py::test_t3_4_labor_matrix_fail_closed_and_material_report_posted_only PASSED [ 13%]
tests/test_counter_audit_track_a.py::test_t4_1_contractor_billing_pydantic_guards PASSED [ 14%]
tests/test_counter_audit_track_a.py::test_t4_1b_contractor_billing_list_over_500_chunk_250 PASSED [ 14%]
tests/test_counter_audit_track_a.py::test_t4_1c_contractor_billing_retention_and_dp_authoritative_guards PASSED [ 15%]
tests/test_counter_audit_track_a.py::test_t4_2_update_foto_removes_old_file_and_keeps_same_file PASSED [ 15%]
tests/test_counter_audit_track_a.py::test_t4_3_inventory_negative_total_line_and_stock_value_limit PASSED [ 16%]
tests/test_counter_audit_track_a.py::test_t5_1_fixed_asset_disposal_no_name_error PASSED [ 16%]
tests/test_counter_audit_track_a.py::test_t5_2_delete_tax_rate_no_name_error PASSED [ 17%]
tests/test_h01_inventory_decimal_parity.py::test_01_create_movement_fractional_drain_no_float_drift PASSED [ 17%]
tests/test_h01_inventory_decimal_parity.py::test_02_multi_warehouse_fractional_transfer_and_void_reconcile_clean PASSED [ 18%]
tests/test_h01_inventory_decimal_parity.py::test_03_invoice_inventory_flow_and_ghost_movement_decimal_parity PASSED [ 18%]
tests/test_h01_inventory_decimal_parity.py::test_04_self_heals_legacy_ieee754_residual_and_void_stocktake PASSED [ 19%]
tests/test_h01_inventory_decimal_parity.py::test_05_guards_reject_over_issue_and_excess_decimal_scale PASSED [ 19%]
tests/test_h01_inventory_decimal_parity.py::test_06_project_material_return_and_void_fractional_decimal_parity PASSED [ 20%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_01_gaji_draft_and_posted_pph21_refund_kasbon_and_full_payment_zero_gl PASSED [ 20%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_02_upah_draft_and_posted_parity_and_full_payment_zero_gl PASSED [ 21%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_03_gaji_mingguan_promote_posted_and_full_payment_zero_gl PASSED [ 21%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_04_verify_posted_payroll_liability_parity_fail_closed_guard PASSED [ 22%]
tests/test_h03_period_close_subledger_recon.py::test_01_normal_inventory_and_payroll_lifecycle_reconciles_clean_and_can_lock PASSED [ 22%]
tests/test_h03_period_close_subledger_recon.py::test_02_inventory_manual_gl_drift_blocks_period_close PASSED [ 23%]
tests/test_h03_period_close_subledger_recon.py::test_03_payroll_manual_gl_drift_blocks_period_close PASSED [ 23%]
tests/test_h03_period_close_subledger_recon.py::test_04_historical_cutoff_post_period_void_and_inv_disabled_bypass PASSED [ 24%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [ 24%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [ 25%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 25%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 26%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 26%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 27%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 27%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 28%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 28%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 29%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 29%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 30%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 30%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 31%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 31%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 32%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 32%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 33%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 33%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 33%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 34%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 34%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 35%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 35%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 36%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 36%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 37%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 37%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 38%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 38%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 39%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 39%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 41%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 41%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 42%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 42%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 43%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 43%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 44%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 44%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 46%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 46%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 48%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 48%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 49%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 49%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 50%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 50%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 51%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 51%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 52%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 52%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 53%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 53%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 54%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 54%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 55%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 55%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 56%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 56%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 57%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 57%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 58%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 58%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 59%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 59%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 60%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 60%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 61%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 61%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 62%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 62%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 63%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [ 63%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 64%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 64%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 65%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 65%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 66%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 66%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 66%]
tests/test_t16_master_coa.py::test_01_hard_delete_zero_trace_success PASSED [ 67%]
tests/test_t16_master_coa.py::test_02_hard_delete_fail_closed_guardrails PASSED [ 67%]
tests/test_t16_master_coa.py::test_03_soft_deactivate_behavior PASSED    [ 68%]
tests/test_t16_master_coa.py::test_04_rbac_enforcement PASSED            [ 68%]
tests/test_t17_worker_deactivate.py::test_01_deactivate_worker_and_employee_success PASSED [ 69%]
tests/test_t17_worker_deactivate.py::test_02_deactivate_active_mandor_rejected_400 PASSED [ 69%]
tests/test_t17_worker_deactivate.py::test_03_deactivate_worker_and_employee_rbac_403 PASSED [ 70%]
tests/test_t17_worker_deactivate.py::test_04_reactivate_worker_and_employee_lifecycle_and_rbac PASSED [ 70%]
tests/test_t17_worker_deactivate.py::test_05_active_only_filter_on_employees_and_workers PASSED [ 71%]
tests/test_t17_worker_deactivate.py::test_06_deactivate_missing_404_and_double_deactivate_400 PASSED [ 71%]
tests/test_t17_worker_deactivate.py::test_07_mandor_lapangan_blocked_403_on_deactivate_and_reactivate PASSED [ 72%]
tests/test_t17_worker_deactivate.py::test_08_audit_actor_updated_by_and_audit_log_for_deactivate_and_reactivate PASSED [ 72%]
tests/test_target1_contractor_contract_revision.py::test_contract_revision_down_allows_100pct_completion_and_guards_master_update PASSED [ 73%]
tests/test_target1_contractor_contract_revision.py::test_post_draft_revalidates_active_contract_ceiling_and_active_dp PASSED [ 73%]
tests/test_target1_contractor_contract_revision.py::test_exact_remaining_bruto_closes_non_round_contract_revision_and_retention_blocks_close PASSED [ 74%]
tests/test_target1_contractor_contract_revision.py::test_contract_revision_up_draft_update_gl_balance_and_dp_project_isolation PASSED [ 74%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_bruto_wins_without_progres_persen_and_tight_mismatch_guard PASSED [ 75%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_retention_derives_visual_percent_and_guards_over_bruto PASSED [ 75%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_retention_omits_persen_and_guards_100pct_and_whitespace_keterangan PASSED [ 76%]
tests/test_target1_contractor_contract_revision.py::test_project_billing_context_open_drafts_isolation_and_post_transition PASSED [ 76%]
tests/test_target1_contractor_contract_revision.py::test_inactive_kwitansi_draft_and_posted_excluded_from_plafon_and_context PASSED [ 77%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b2_get_saldo_awal_returns_locked_metadata PASSED [ 77%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b5_rejects_empty_items_and_duplicate_coa_kode PASSED [ 78%]
tests/test_wave1a_remediation.py::test_k24_get_item_inside_db_session PASSED [ 78%]
tests/test_wave1a_remediation.py::test_t38_branches_crud_toggle_and_audit PASSED [ 79%]
tests/test_wave1a_remediation.py::test_k25_rab_movement_print_and_bank_statement_branch PASSED [ 79%]
tests/test_wave1a_remediation.py::test_k26_all_master_data_domains_hq_and_branch PASSED [ 80%]
tests/test_wave1a_remediation.py::test_t43_slip_klip_print_filter_and_render PASSED [ 80%]
tests/test_wave1a_remediation.py::test_k27_rab_delete_item_recalculates_totals PASSED [ 81%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [ 81%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [ 82%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [ 82%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [ 83%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [ 83%]
tests/test_wave1b_remediation.py::test_k12_static_uploads_config_and_db_test_hardening PASSED [ 84%]
tests/test_wave1b_remediation.py::test_t25_r05_s37_upload_magic_bytes_and_cleanup PASSED [ 84%]
tests/test_wave1b_remediation.py::test_k13_t26_session_revocation_commit_rotation_and_lockout PASSED [ 85%]
tests/test_wave1b_remediation.py::test_k15_t39_settings_and_numbering_rbac_key_scoping PASSED [ 85%]
tests/test_wave1b_remediation.py::test_k16_k17_backup_snapshot_and_raw_sql_patch_disabled PASSED [ 86%]
tests/test_wave1c_remediation.py::test_k05_k06_t03_customer_dp_negative_pph_and_draft_delete_guard PASSED [ 86%]
tests/test_wave1c_remediation.py::test_k06_customer_dp_draft_delete_with_lock PASSED [ 87%]
tests/test_wave1c_remediation.py::test_k14_s28_contractor_billing_negative_and_retention_cap PASSED [ 87%]
tests/test_wave1c_remediation.py::test_k18_k02_k04_saldo_awal_period_scoped_lock_and_import[asyncio] PASSED [ 88%]
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock PASSED [ 88%]
tests/test_wave1c_remediation.py::test_k07_k22_k23_petty_cash_hq_bank_fixed_asset_and_same_cc_transfer PASSED [ 89%]
tests/test_wave2_remediation.py::test_k10_inventory_valuation_branch_isolation PASSED [ 89%]
tests/test_wave2_remediation.py::test_t21_project_labor_matrix_no_cartesian_and_remaining_kasbon PASSED [ 90%]
tests/test_wave2_remediation.py::test_t22_material_procurement_report_real_partial_payment_and_branch PASSED [ 90%]
tests/test_wave2_remediation.py::test_t23_payroll_tax_report_and_pdf_branch_master_join PASSED [ 91%]
tests/test_wave2_remediation.py::test_t24_fixed_asset_double_declining_balance PASSED [ 91%]
tests/test_wave2_remediation.py::test_t27_gaji_mingguan_void_blocked_when_consolidated PASSED [ 92%]
tests/test_wave2_remediation.py::test_t29_t40_cross_branch_idor_guards PASSED [ 92%]
tests/test_wave2_remediation.py::test_t42_payroll_pdf_readonly_get_and_draft_guard PASSED [ 93%]
tests/test_wave2_remediation.py::test_t44_payroll_master_actor_audit_trail PASSED [ 93%]
tests/test_wave2_remediation.py::test_t37_import_ter_branch_guard_audit_and_import_sync PASSED [ 94%]
tests/test_wave2_remediation.py::test_t05_t16_t17_t18_no_like_refund_and_dynamic_coa_taxonomy PASSED [ 94%]
tests/test_wave3_remediation.py::test_helpers_chunk_and_normalize PASSED [ 95%]
tests/test_wave3_remediation.py::test_unchunked_in_above_1000_items PASSED [ 95%]
tests/test_wave3_remediation.py::test_lock_contention_t32_s33_s34 PASSED [ 96%]
tests/test_wave3_remediation.py::test_unbounded_lists_pagination PASSED  [ 96%]
tests/test_wave3_remediation.py::test_t28_commercial_tax_cross_month_void PASSED [ 97%]
tests/test_wave3_remediation.py::test_n_plus_1_eliminations_constant_queries PASSED [ 97%]
tests/test_wave3_remediation.py::test_t34_gaji_and_upah_batched_calculate_lines PASSED [ 98%]
tests/test_wave4_remediation.py::test_s07_s09_s18_draft_allowed_in_locked_period_while_direct_post_blocked PASSED [ 98%]
tests/test_wave4_remediation.py::test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports PASSED [ 99%]
tests/test_wave4_remediation.py::test_s23_s25_s29_s35_branch_isolation_and_coa_403_not_500 PASSED [ 99%]
tests/test_wave4_remediation.py::test_s05_s10_s11_s15_s30_s32_s36_r02_r08_wave4 PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 4860 warnings
tests/test_t15_commercial_tax_summary.py: 3745 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 4896 warnings
tests/test_h01_inventory_decimal_parity.py: 8 warnings
tests/test_t06_rbac_get_guards.py: 72 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
tests/test_t15_commercial_tax_summary.py: 3789 warnings
tests/test_t16_master_coa.py: 33 warnings
tests/test_t17_worker_deactivate.py: 33 warnings
tests/test_wave1b_remediation.py: 38 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t12_sapu_bersih.py: 1 warning
tests/test_t14_commercial_tax_settlement.py: 7 warnings
tests/test_t15_commercial_tax_summary.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 3 warnings
tests/test_t12_sapu_bersih.py: 18 warnings
tests/test_wave1c_remediation.py: 9 warnings
tests/test_wave2_remediation.py: 9 warnings
tests/test_wave4_remediation.py: 9 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 1 warning
tests/test_t12_sapu_bersih.py: 6 warnings
tests/test_wave1c_remediation.py: 3 warnings
tests/test_wave2_remediation.py: 3 warnings
tests/test_wave4_remediation.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:109: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    project = svc.create_project(conn, b.dict(), user['id'], user['branch_id'])

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:177: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    version = svc.create_version(conn, project_kode, b.dict(), user['id'], user['branch_id'])

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=============== 203 passed, 17681 warnings in 128.90s (0:02:08) ===============
```

### 5.3 Foto Sesudah — `py -m pytest tests/test_wave1b_cost_center_pl_only.py -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only PASSED [ 20%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center PASSED [ 40%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [ 60%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs PASSED [ 80%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 5 passed, 1070 warnings in 4.12s =======================
```

### 5.4 Foto Sesudah — `py -m pytest tests/ -v`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 208 items

tests/test_contractor_billing_closure.py::test_tb01_multi_apply_partial_dp_to_same_kwitansi_and_void PASSED [  0%]
tests/test_contractor_billing_closure.py::test_c2_multi_apply_dp_cross_month_period_checklist_reconciles PASSED [  0%]
tests/test_contractor_billing_closure.py::test_c2_void_payment_in_blocks_dp_document_400 PASSED [  1%]
tests/test_contractor_billing_closure.py::test_tb02_tb06_post_syncs_link02_list_source_invoice_and_tax_ledger PASSED [  1%]
tests/test_contractor_billing_closure.py::test_tb03_inactive_project_blocked_on_create_and_update PASSED [  2%]
tests/test_contractor_billing_closure.py::test_tb05_zero_ppn_rate_bp_and_retention_npwp_uniform PASSED [  2%]
tests/test_contractor_billing_closure.py::test_tb07_receipt_context_does_not_leak_other_branch_bank PASSED [  3%]
tests/test_contractor_billing_closure.py::test_tb09_sales_payment_kwitansi_pph_error_rounding_and_void PASSED [  3%]
tests/test_contractor_billing_wave1.py::test_a_void_termin_blocked_when_dp_resolved_409 PASSED [  4%]
tests/test_contractor_billing_wave1.py::test_b_void_termin_blocked_when_dp_void_409 PASSED [  4%]
tests/test_contractor_billing_wave1.py::test_c_void_retention_and_termin_same_year_atomic_and_zero_tax_summary PASSED [  5%]
tests/test_contractor_billing_wave1.py::test_d_void_termin_cross_fiscal_year_rejected_403 PASSED [  5%]
tests/test_contractor_billing_wave1.py::test_e_void_termin_before_doc_date_rejected_400 PASSED [  6%]
tests/test_contractor_billing_wave1.py::test_f_void_termin_blocked_when_active_retention_exists_despite_zero_flag PASSED [  6%]
tests/test_contractor_billing_wave1.py::test_g_retention_claim_tax_ledger_links_journal_kode_for_settlement PASSED [  7%]
tests/test_contractor_billing_wave1.py::test_h_npwp_compliance_enforced_when_ppn_off_and_setting_required PASSED [  7%]
tests/test_counter_audit_track_a.py::test_t1_1_saldo_awal_zero_sum_lock_and_delete PASSED [  8%]
tests/test_counter_audit_track_a.py::test_t1_2_inventory_stock_card_location_closing_balance PASSED [  8%]
tests/test_counter_audit_track_a.py::test_t1_3_payroll_orchestrator_negative_bruto_guard PASSED [  9%]
tests/test_counter_audit_track_a.py::test_t1_4_fixed_asset_ddb_remaining_months_and_put_guard PASSED [  9%]
tests/test_counter_audit_track_a.py::test_t2_1_customer_dp_void_anchor_guard PASSED [ 10%]
tests/test_counter_audit_track_a.py::test_t2_2_petty_cash_summary_cte PASSED [ 10%]
tests/test_counter_audit_track_a.py::test_t2_3_draft_gaji_mingguan_kode_sequence PASSED [ 11%]
tests/test_counter_audit_track_a.py::test_t2_4_get_or_create_valuation_idempotent PASSED [ 11%]
tests/test_counter_audit_track_a.py::test_t3_1_rab_atomic_approve_and_negative_ahs_guard PASSED [ 12%]
tests/test_counter_audit_track_a.py::test_t3_2_report_pdf_rab_status_and_slip_klip_cap PASSED [ 12%]
tests/test_counter_audit_track_a.py::test_t3_3_annual_closing_light_check_and_period_range PASSED [ 12%]
tests/test_counter_audit_track_a.py::test_t3_4_labor_matrix_fail_closed_and_material_report_posted_only PASSED [ 13%]
tests/test_counter_audit_track_a.py::test_t4_1_contractor_billing_pydantic_guards PASSED [ 13%]
tests/test_counter_audit_track_a.py::test_t4_1b_contractor_billing_list_over_500_chunk_250 PASSED [ 14%]
tests/test_counter_audit_track_a.py::test_t4_1c_contractor_billing_retention_and_dp_authoritative_guards PASSED [ 14%]
tests/test_counter_audit_track_a.py::test_t4_2_update_foto_removes_old_file_and_keeps_same_file PASSED [ 15%]
tests/test_counter_audit_track_a.py::test_t4_3_inventory_negative_total_line_and_stock_value_limit PASSED [ 15%]
tests/test_counter_audit_track_a.py::test_t5_1_fixed_asset_disposal_no_name_error PASSED [ 16%]
tests/test_counter_audit_track_a.py::test_t5_2_delete_tax_rate_no_name_error PASSED [ 16%]
tests/test_h01_inventory_decimal_parity.py::test_01_create_movement_fractional_drain_no_float_drift PASSED [ 17%]
tests/test_h01_inventory_decimal_parity.py::test_02_multi_warehouse_fractional_transfer_and_void_reconcile_clean PASSED [ 17%]
tests/test_h01_inventory_decimal_parity.py::test_03_invoice_inventory_flow_and_ghost_movement_decimal_parity PASSED [ 18%]
tests/test_h01_inventory_decimal_parity.py::test_04_self_heals_legacy_ieee754_residual_and_void_stocktake PASSED [ 18%]
tests/test_h01_inventory_decimal_parity.py::test_05_guards_reject_over_issue_and_excess_decimal_scale PASSED [ 19%]
tests/test_h01_inventory_decimal_parity.py::test_06_project_material_return_and_void_fractional_decimal_parity PASSED [ 19%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_01_gaji_draft_and_posted_pph21_refund_kasbon_and_full_payment_zero_gl PASSED [ 20%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_02_upah_draft_and_posted_parity_and_full_payment_zero_gl PASSED [ 20%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_03_gaji_mingguan_promote_posted_and_full_payment_zero_gl PASSED [ 21%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_04_verify_posted_payroll_liability_parity_fail_closed_guard PASSED [ 21%]
tests/test_h03_period_close_subledger_recon.py::test_01_normal_inventory_and_payroll_lifecycle_reconciles_clean_and_can_lock PASSED [ 22%]
tests/test_h03_period_close_subledger_recon.py::test_02_inventory_manual_gl_drift_blocks_period_close PASSED [ 22%]
tests/test_h03_period_close_subledger_recon.py::test_03_payroll_manual_gl_drift_blocks_period_close PASSED [ 23%]
tests/test_h03_period_close_subledger_recon.py::test_04_historical_cutoff_post_period_void_and_inv_disabled_bypass PASSED [ 23%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [ 24%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [ 24%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 25%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 25%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 25%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 26%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 26%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 27%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 27%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [ 28%]
tests/test_t05_inventory_compliance.py::test_01_inv_enabled_truth_source_and_settings_api PASSED [ 28%]
tests/test_t05_inventory_compliance.py::test_02_purchase_when_inv_disabled_expenses_to_hpp_and_skips_warehouse PASSED [ 29%]
tests/test_t05_inventory_compliance.py::test_03_purchase_when_inv_enabled_validates_location_and_qty PASSED [ 29%]
tests/test_t05_inventory_compliance.py::test_04_void_historical_purchase_with_movements_succeeds_when_inv_disabled PASSED [ 30%]
tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1 PASSED [ 30%]
tests/test_t05_inventory_compliance.py::test_06_sales_and_pos_when_inv_enabled_require_explicit_valid_location PASSED [ 31%]
tests/test_t05_inventory_compliance.py::test_07_write_freeze_403_vs_catalog_and_readonly_200 PASSED [ 31%]
tests/test_t06_rbac_get_guards.py::test_get_settings_strips_auth_secret_and_session_username_enforced PASSED [ 32%]
tests/test_t06_rbac_get_guards.py::test_admin_and_infra_sensitive_get_guards PASSED [ 32%]
tests/test_t06_rbac_get_guards.py::test_mandor_lapangan_field_isolation_and_office_block PASSED [ 33%]
tests/test_t06_rbac_get_guards.py::test_kasir_blocked_from_forbidden_modules_and_keeps_operational_access PASSED [ 33%]
tests/test_t06_rbac_get_guards.py::test_report_pdf_cross_domain_and_master_data_guards PASSED [ 34%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 34%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 35%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 35%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 36%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 36%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_payment_in_kwitansi_partial_lunas_pph_and_void_cycle PASSED [ 37%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f48_retention_claim_payment_cycle PASSED [ 37%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f49_dp_apply_to_kwitansi_vs_issuance_amortization PASSED [ 37%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f50_period_checklist_cut_off_kwitansi_settlement_dp_apply_and_void PASSED [ 38%]
tests/test_t08_kwitansi_ar_settlement.py::test_t08_f51_reports_guards_and_summaries_include_kwitansi PASSED [ 38%]
tests/test_t09_tax_settlement.py::test_t09_01_full_lifecycle_preview_draft_post_void_multiline_and_member_name PASSED [ 39%]
tests/test_t09_tax_settlement.py::test_t09_02_zero_silent_fallback_bpjs_tk_and_void_missing_journal PASSED [ 39%]
tests/test_t09_tax_settlement.py::test_t09_03_anti_double_settlement_and_payload_integrity PASSED [ 40%]
tests/test_t09_tax_settlement.py::test_t09_04_branch_isolation PASSED    [ 40%]
tests/test_t09_tax_settlement.py::test_t09_05_period_lock_and_payroll_void_guards PASSED [ 41%]
tests/test_t09_tax_settlement.py::test_t09_06_rbac_user_permissions_and_input_validation PASSED [ 41%]
tests/test_t09_tax_settlement.py::test_t09_07_commercial_tax_summary_signed_offset_not_abs PASSED [ 42%]
tests/test_t10_f10_f12.py::test_t_f10_01_ap_create_invoice_total_before_tax_net_and_parity PASSED [ 42%]
tests/test_t10_f10_f12.py::test_t_f10_02_ap_instant_cash_total_before_tax_net_and_gl_balance PASSED [ 43%]
tests/test_t10_f10_f12.py::test_t_f10_03_f61_detail_register_and_pdf_discount_totals PASSED [ 43%]
tests/test_t10_f10_f12.py::test_t_f12_01_pb1_coa_policy_and_tax_master_validation PASSED [ 44%]
tests/test_t10_f10_f12.py::test_t_f12_02_sales_and_pos_fail_closed_when_pb1_coa_missing PASSED [ 44%]
tests/test_t10_f10_f12.py::test_t_f12_03_ar_and_pos_non_pkp_pb1_credits_liability_and_reconciles PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f12_04_ap_pb1_absorbed_into_expense_and_inventory_no_wht PASSED [ 45%]
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed PASSED [ 46%]
tests/test_t10_f10_f12.py::test_t_f12_06_purchase_excel_register_9cols_pb1_total_and_merge PASSED [ 46%]
tests/test_t10_f10_f12.py::test_t_f12_07_register_pdf_ap_and_ar_with_pb1 PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph PASSED [ 47%]
tests/test_t10_f10_f12.py::test_t_f12_09_commercial_tax_summary_pb1_negative_no_credit_line_and_coa_fallback PASSED [ 48%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [ 48%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [ 49%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 49%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 50%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 50%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 50%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 51%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 51%]
tests/test_t12_sapu_bersih.py::test_f07_project_billing_context_branch_isolation_and_coa_key PASSED [ 52%]
tests/test_t12_sapu_bersih.py::test_f27_variance_report_petty_cash_anti_draft_anti_void_anti_double_count_and_flags PASSED [ 52%]
tests/test_t12_sapu_bersih.py::test_f23_import_karyawan_dan_tukang_ptkp_sync PASSED [ 53%]
tests/test_t12_sapu_bersih.py::test_f21_ensure_corporate_sources_idempotent PASSED [ 53%]
tests/test_t12_sapu_bersih.py::test_f62_settings_hygiene_detects_and_clears_pajak_resto_aktif PASSED [ 54%]
tests/test_t13_sapu_bersih.py::test_f66_project_context_returns_tanggal_mulai_and_selesai PASSED [ 54%]
tests/test_t13_sapu_bersih.py::test_f66_create_and_update_plafon_and_termin_ke_isolated_by_branch PASSED [ 55%]
tests/test_t13_sapu_bersih.py::test_f69_void_delete_and_list_kwitansi_isolated_from_cross_branch PASSED [ 55%]
tests/test_t13_sapu_bersih.py::test_f67_list_payments_uses_exists_without_group_by_and_no_duplicates PASSED [ 56%]
tests/test_t13_sapu_bersih.py::test_f67_table_exists_sqlite_and_postgresql_dialect PASSED [ 56%]
tests/test_t13_sapu_bersih.py::test_f67_f69_variance_report_excludes_draft_void_and_cross_branch PASSED [ 57%]
tests/test_t13_sapu_bersih.py::test_f68_employee_and_worker_tax_profile_branch_id_and_self_healing PASSED [ 57%]
tests/test_t14_commercial_tax_settlement.py::test_t14_01_ppn_pkp_kurang_bayar_draft_post_void_and_dp_offset PASSED [ 58%]
tests/test_t14_commercial_tax_settlement.py::test_t14_02_ppn_lebih_bayar_and_non_pkp_guards PASSED [ 58%]
tests/test_t14_commercial_tax_settlement.py::test_t14_03_pph_ap_multi_coa_and_ar_prepaid_isolation PASSED [ 59%]
tests/test_t14_commercial_tax_settlement.py::test_t14_04_pb1_and_empty_coa_rejection PASSED [ 59%]
tests/test_t14_commercial_tax_settlement.py::test_t14_05_umkm_final_withholding_subtraction_and_rep_pajak_f73 PASSED [ 60%]
tests/test_t14_commercial_tax_settlement.py::test_t14_06_rev_pairing_same_month_and_cross_month PASSED [ 60%]
tests/test_t14_commercial_tax_settlement.py::test_t14_07_upstream_void_guards_409_across_5_modules PASSED [ 61%]
tests/test_t14_commercial_tax_settlement.py::test_t14_08_two_way_payroll_isolation_period_lock_branch_and_rbac PASSED [ 61%]
tests/test_t14_commercial_tax_settlement.py::test_t14_09_assert_asset_coa_ppn_in_and_retention_void_umkm PASSED [ 62%]
tests/test_t15_commercial_tax_summary.py::test_t15_01_dp_ppn_and_apply_to_sales_invoice_same_month_zero_double_count PASSED [ 62%]
tests/test_t15_commercial_tax_summary.py::test_t15_02_dp_ppn_and_apply_cross_month_negative_gl_offset_reconciled PASSED [ 62%]
tests/test_t15_commercial_tax_summary.py::test_t15_03_dp_and_contractor_billing_amortization_no_double_count PASSED [ 63%]
tests/test_t15_commercial_tax_summary.py::test_t15_04_contractor_retention_claim_with_ppn PASSED [ 63%]
tests/test_t15_commercial_tax_summary.py::test_t15_05_customer_dp_wht_new_and_legacy_link02_null_and_tax_filter PASSED [ 64%]
tests/test_t15_commercial_tax_summary.py::test_t15_06_void_same_month_vs_cross_month_and_f74_dp_wht_guard PASSED [ 64%]
tests/test_t15_commercial_tax_summary.py::test_t15_07_branch_isolation_and_rep_tax_summary_and_pdf_endpoints PASSED [ 65%]
tests/test_t16_master_coa.py::test_01_hard_delete_zero_trace_success PASSED [ 65%]
tests/test_t16_master_coa.py::test_02_hard_delete_fail_closed_guardrails PASSED [ 66%]
tests/test_t16_master_coa.py::test_03_soft_deactivate_behavior PASSED    [ 66%]
tests/test_t16_master_coa.py::test_04_rbac_enforcement PASSED            [ 67%]
tests/test_t17_worker_deactivate.py::test_01_deactivate_worker_and_employee_success PASSED [ 67%]
tests/test_t17_worker_deactivate.py::test_02_deactivate_active_mandor_rejected_400 PASSED [ 68%]
tests/test_t17_worker_deactivate.py::test_03_deactivate_worker_and_employee_rbac_403 PASSED [ 68%]
tests/test_t17_worker_deactivate.py::test_04_reactivate_worker_and_employee_lifecycle_and_rbac PASSED [ 69%]
tests/test_t17_worker_deactivate.py::test_05_active_only_filter_on_employees_and_workers PASSED [ 69%]
tests/test_t17_worker_deactivate.py::test_06_deactivate_missing_404_and_double_deactivate_400 PASSED [ 70%]
tests/test_t17_worker_deactivate.py::test_07_mandor_lapangan_blocked_403_on_deactivate_and_reactivate PASSED [ 70%]
tests/test_t17_worker_deactivate.py::test_08_audit_actor_updated_by_and_audit_log_for_deactivate_and_reactivate PASSED [ 71%]
tests/test_target1_contractor_contract_revision.py::test_contract_revision_down_allows_100pct_completion_and_guards_master_update PASSED [ 71%]
tests/test_target1_contractor_contract_revision.py::test_post_draft_revalidates_active_contract_ceiling_and_active_dp PASSED [ 72%]
tests/test_target1_contractor_contract_revision.py::test_exact_remaining_bruto_closes_non_round_contract_revision_and_retention_blocks_close PASSED [ 72%]
tests/test_target1_contractor_contract_revision.py::test_contract_revision_up_draft_update_gl_balance_and_dp_project_isolation PASSED [ 73%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_bruto_wins_without_progres_persen_and_tight_mismatch_guard PASSED [ 73%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_retention_derives_visual_percent_and_guards_over_bruto PASSED [ 74%]
tests/test_target1_contractor_contract_revision.py::test_amount_first_retention_omits_persen_and_guards_100pct_and_whitespace_keterangan PASSED [ 74%]
tests/test_target1_contractor_contract_revision.py::test_project_billing_context_open_drafts_isolation_and_post_transition PASSED [ 75%]
tests/test_target1_contractor_contract_revision.py::test_inactive_kwitansi_draft_and_posted_excluded_from_plafon_and_context PASSED [ 75%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b2_get_saldo_awal_returns_locked_metadata PASSED [ 75%]
tests/test_target2_saldo_awal_batch_guards.py::test_2b5_rejects_empty_items_and_duplicate_coa_kode PASSED [ 76%]
tests/test_wave1a_remediation.py::test_k24_get_item_inside_db_session PASSED [ 76%]
tests/test_wave1a_remediation.py::test_t38_branches_crud_toggle_and_audit PASSED [ 77%]
tests/test_wave1a_remediation.py::test_k25_rab_movement_print_and_bank_statement_branch PASSED [ 77%]
tests/test_wave1a_remediation.py::test_k26_all_master_data_domains_hq_and_branch PASSED [ 78%]
tests/test_wave1a_remediation.py::test_t43_slip_klip_print_filter_and_render PASSED [ 78%]
tests/test_wave1a_remediation.py::test_k27_rab_delete_item_recalculates_totals PASSED [ 79%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [ 79%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [ 80%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [ 80%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [ 81%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [ 81%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only PASSED [ 82%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center PASSED [ 82%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [ 83%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs PASSED [ 83%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center PASSED [ 84%]
tests/test_wave1b_remediation.py::test_k12_static_uploads_config_and_db_test_hardening PASSED [ 84%]
tests/test_wave1b_remediation.py::test_t25_r05_s37_upload_magic_bytes_and_cleanup PASSED [ 85%]
tests/test_wave1b_remediation.py::test_k13_t26_session_revocation_commit_rotation_and_lockout PASSED [ 85%]
tests/test_wave1b_remediation.py::test_k15_t39_settings_and_numbering_rbac_key_scoping PASSED [ 86%]
tests/test_wave1b_remediation.py::test_k16_k17_backup_snapshot_and_raw_sql_patch_disabled PASSED [ 86%]
tests/test_wave1c_remediation.py::test_k05_k06_t03_customer_dp_negative_pph_and_draft_delete_guard PASSED [ 87%]
tests/test_wave1c_remediation.py::test_k06_customer_dp_draft_delete_with_lock PASSED [ 87%]
tests/test_wave1c_remediation.py::test_k14_s28_contractor_billing_negative_and_retention_cap PASSED [ 87%]
tests/test_wave1c_remediation.py::test_k18_k02_k04_saldo_awal_period_scoped_lock_and_import[asyncio] PASSED [ 88%]
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock PASSED [ 88%]
tests/test_wave1c_remediation.py::test_k07_k22_k23_petty_cash_hq_bank_fixed_asset_and_same_cc_transfer PASSED [ 89%]
tests/test_wave2_remediation.py::test_k10_inventory_valuation_branch_isolation PASSED [ 89%]
tests/test_wave2_remediation.py::test_t21_project_labor_matrix_no_cartesian_and_remaining_kasbon PASSED [ 90%]
tests/test_wave2_remediation.py::test_t22_material_procurement_report_real_partial_payment_and_branch PASSED [ 90%]
tests/test_wave2_remediation.py::test_t23_payroll_tax_report_and_pdf_branch_master_join PASSED [ 91%]
tests/test_wave2_remediation.py::test_t24_fixed_asset_double_declining_balance PASSED [ 91%]
tests/test_wave2_remediation.py::test_t27_gaji_mingguan_void_blocked_when_consolidated PASSED [ 92%]
tests/test_wave2_remediation.py::test_t29_t40_cross_branch_idor_guards PASSED [ 92%]
tests/test_wave2_remediation.py::test_t42_payroll_pdf_readonly_get_and_draft_guard PASSED [ 93%]
tests/test_wave2_remediation.py::test_t44_payroll_master_actor_audit_trail PASSED [ 93%]
tests/test_wave2_remediation.py::test_t37_import_ter_branch_guard_audit_and_import_sync PASSED [ 94%]
tests/test_wave2_remediation.py::test_t05_t16_t17_t18_no_like_refund_and_dynamic_coa_taxonomy PASSED [ 94%]
tests/test_wave3_remediation.py::test_helpers_chunk_and_normalize PASSED [ 95%]
tests/test_wave3_remediation.py::test_unchunked_in_above_1000_items PASSED [ 95%]
tests/test_wave3_remediation.py::test_lock_contention_t32_s33_s34 PASSED [ 96%]
tests/test_wave3_remediation.py::test_unbounded_lists_pagination PASSED  [ 96%]
tests/test_wave3_remediation.py::test_t28_commercial_tax_cross_month_void PASSED [ 97%]
tests/test_wave3_remediation.py::test_n_plus_1_eliminations_constant_queries PASSED [ 97%]
tests/test_wave3_remediation.py::test_t34_gaji_and_upah_batched_calculate_lines PASSED [ 98%]
tests/test_wave4_remediation.py::test_s07_s09_s18_draft_allowed_in_locked_period_while_direct_post_blocked PASSED [ 98%]
tests/test_wave4_remediation.py::test_s13_s17_s20_s21_branch_hq_universal_coa_and_precision_imports PASSED [ 99%]
tests/test_wave4_remediation.py::test_s23_s25_s29_s35_branch_isolation_and_coa_403_not_500 PASSED [ 99%]
tests/test_wave4_remediation.py::test_s05_s10_s11_s15_s30_s32_s36_r02_r08_wave4 PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 4860 warnings
tests/test_t15_commercial_tax_summary.py: 3745 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 4896 warnings
tests/test_h01_inventory_decimal_parity.py: 8 warnings
tests/test_t06_rbac_get_guards.py: 72 warnings
tests/test_t09_tax_settlement.py: 12 warnings
tests/test_t10_f10_f12.py: 28 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
tests/test_t14_commercial_tax_settlement.py: 46 warnings
tests/test_t15_commercial_tax_summary.py: 3789 warnings
tests/test_t16_master_coa.py: 33 warnings
tests/test_t17_worker_deactivate.py: 33 warnings
tests/test_wave1b_remediation.py: 38 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t05_inventory_compliance.py: 4 warnings
tests/test_t07_non_destructive_void.py: 1 warning
tests/test_t08_kwitansi_ar_settlement.py: 1 warning
tests/test_t10_f10_f12.py: 5 warnings
tests/test_t12_sapu_bersih.py: 1 warning
tests/test_t14_commercial_tax_settlement.py: 7 warnings
tests/test_t15_commercial_tax_summary.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t05_inventory_compliance.py::test_05_sales_and_pos_when_inv_disabled_strict_option1
tests/test_t10_f10_f12.py::test_t_f12_05_combined_three_taxes_and_unknown_jenis_fail_closed
tests/test_t10_f10_f12.py::test_t_f12_08_project_unpaid_ap_distribution_pb1_vs_pph
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 3 warnings
tests/test_t12_sapu_bersih.py: 18 warnings
tests/test_wave1c_remediation.py: 9 warnings
tests/test_wave2_remediation.py: 9 warnings
tests/test_wave4_remediation.py: 9 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\packaging\core.py:99: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    now = datetime.datetime.utcnow()

tests/test_t06_rbac_get_guards.py: 6 warnings
tests/test_t10_f10_f12.py: 1 warning
tests/test_t12_sapu_bersih.py: 6 warnings
tests/test_wave1c_remediation.py: 3 warnings
tests/test_wave2_remediation.py: 3 warnings
tests/test_wave4_remediation.py: 3 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\openpyxl\writer\excel.py:292: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    workbook.properties.modified = datetime.datetime.utcnow()

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:109: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    project = svc.create_project(conn, b.dict(), user['id'], user['branch_id'])

tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
tests/test_wave1c_remediation.py::test_k28_rab_branch_isolation_and_single_approved_lock
  C:\Users\athia\Documents\00CEPLOK 1\rab\routes.py:177: PydanticDeprecatedSince20: The `dict` method is deprecated; use `model_dump` instead. Deprecated in Pydantic V2.0 to be removed in V3.0. See Pydantic V2 Migration Guide at https://errors.pydantic.dev/2.12/migration/
    version = svc.create_version(conn, project_kode, b.dict(), user['id'], user['branch_id'])

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=============== 208 passed, 17681 warnings in 116.93s (0:01:56) ===============
```
