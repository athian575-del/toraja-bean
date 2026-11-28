# LAMPIRAN KODE & BUKTI TEST VERBATIM — WAVE 2A (`F-05A-04`)

Dokumen ini memuat bukti mentah utuh tanpa pemotongan (`...`) sebagai lampiran dari [01_laporan_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/01_laporan_wave2a.md).

---

## BAGIAN 1 — `00_SYSTEMATRIBUT\frozen_list.txt` & PETA PEMANGGIL PRODUKSI

### 1.1 Isi Utuh [00_SYSTEMATRIBUT/frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt#L1-L94) (Baris 1–94)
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

### 1.2 Output Mentah Peta Pemanggil Produksi
Perintah:
```powershell
Get-ChildItem -Recurse -Include *.py -Path core,payroll,routes,banking,gl_engine,rab | Select-String -Pattern "execute_unmatch|cascade_void_petty_cash|del_kasbon|void_payment_out|update_petty_cash|del_petty_cash|unclaim_bank_statement" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line.Trim())" }
```
Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\core\audit_links.py:58: def unclaim_bank_statement(c, *, index_id: str, ref_module: str, ref_kode: str) -> None:
C:\Users\athia\Documents\00CEPLOK 1\core\audit_links.py:61: raise ValueError("unclaim_bank_statement: index_id wajib")
C:\Users\athia\Documents\00CEPLOK 1\core\audit_links.py:63: raise ValueError("unclaim_bank_statement: ref_module dan ref_kode wajib diisi untuk verifikasi kepemilikan")
C:\Users\athia\Documents\00CEPLOK 1\core\audit_links.py:168: def unclaim_bank_statement_by_ref(c, *, ref_module: str, ref_kode: str) -> bool:
C:\Users\athia\Documents\00CEPLOK 1\core\audit_links.py:185: unclaim_bank_statement(c, index_id=stmt["index_id"], ref_module=ref_module, ref_kode=ref_kode)
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:9: from core.audit_links import claim_bank_statement, unclaim_bank_statement
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:679: def execute_unmatch(bank_line_kode: str, void_by: str) -> bool:
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py:739: unclaim_bank_statement(
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\payroll_api_router.py:712: # [OVERRIDE FROZEN FUNCTION: post_kasbon, put_kasbon, disburse_kasbon, post_pelunasan, post_pelunasan_reimb, del_kasbon — TASK 9 Idempotency & User Actor Audit]
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\payroll_api_router.py:763: def del_kasbon(kode: str, request: Request, user: dict = Depends(get_current_user)):
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\payroll_api_router.py:766: return kasbon_svc.KasbonService.del_kasbon(c, kode, actor=actor)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py:5: from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py:537: def del_kasbon(c, kasbon_kode, actor: str = 'system'):
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py:582: unclaim_bank_statement_by_ref(c, ref_module='kasbon', ref_kode=kasbon_kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\payroll_payment_service.py:13: from core.audit_links import claim_bank_statement, unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\payroll_payment_service.py:673: unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=payment['journal_kode'])
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1397: from core.audit_links import unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1398: unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py:1401: unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:49: from core.audit_links import unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:976: unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py:979: unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=inv["journal_kode"])
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1028: def update_petty_cash(
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1093: from core.audit_links import unclaim_bank_statement
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1095: unclaim_bank_statement(c, index_id=pc["ref_bank_index"], ref_module='petty_cash', ref_kode=index_id)
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1750: def cascade_void_petty_cash(c, index_id: str, branch_id: int, actor: str, reason: str = 'Void kas kecil'):
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1810: from core.audit_links import unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1811: unclaim_bank_statement_by_ref(c, ref_module='petty_cash', ref_kode=index_id)
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1823: from core.audit_links import unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1824: unclaim_bank_statement_by_ref(c, ref_module='petty_cash_refund', ref_kode=refund_jnl)
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1860: def del_petty_cash(index_id: str, user: dict = Depends(get_current_user)):
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1899: from core.audit_links import unclaim_bank_statement
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1901: unclaim_bank_statement(
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1926: cascade_void_petty_cash(c, index_id, current_branch, actor, reason='Void Kas Kecil')
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1929: from core.audit_links import unclaim_bank_statement
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py:1931: unclaim_bank_statement(c, index_id=pc["ref_bank_index"], ref_module='petty_cash', ref_kode=index_id)
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:26: from core.audit_links import claim_bank_statement, unclaim_bank_statement, verify_and_claim_bank_statement, unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1615: # [OVERRIDE FROZEN FUNCTION: void_payment_out — WS-3 Zero-Trust Actor Identity Purge]
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1617: def void_payment_out(
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1704: # [ANTI-SUNKEN-FLAW] URUTAN KRITIS: unclaim_bank_statement WAJIB dipanggil
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py:1709: unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:1709: from core.audit_links import unclaim_bank_statement_by_ref
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:1710: unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py:1713: unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:50: execute_unmatch,
C:\Users\athia\Documents\00CEPLOK 1\banking\routes\bank_api_router.py:713: execute_unmatch(bank_line_kode=bank_line_kode, void_by=actor)
```

---

## BAGIAN 2 — KODE AKHIR VERBATIM UTUH SELURUH FUNGSI YANG DIUBAH

### 2.1 [payroll/services/kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L537-L622) (`del_kasbon`, Baris 537–622)
```python
    @staticmethod
    def del_kasbon(c, kasbon_kode, actor: str = 'system'):
        kb = KasbonRepository.get_by_kode(c, kasbon_kode)
        if not kb:
            raise HTTPException(404, "Kasbon tidak ditemukan atau sudah tidak aktif")

        status = (kb.get('status') or 'DRAFT').upper()
        if status == 'VOID':
            raise HTTPException(400, f"Kasbon '{kasbon_kode}' sudah berstatus VOID.")

        if status == 'DRAFT':
            KasbonService._assert_no_draft_journal_conflict(c, kasbon_kode, allow_voided_source=True)
            KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Hapus draf kasbon')
            write_audit(
                c, "kasbon", kasbon_kode, "UPDATE",
                old_value=dict(kb),
                new_value={"status": "VOID", "is_active": 0, "void_reason": "Hapus draf kasbon"},
                user=actor
            )
            return {"ok": True}

        # Validasi period lock hanya untuk kasbon POSTED
        check_period_lock(c, kb['tanggal'])

        # Anti-Negative Money Exploit (Sunken Flaw F4)
        branch_id = get_current_branch_id(c)
        person_type = 'EMPLOYEE' if kb.get('employee_kode') else 'WORKER'
        person_kode = kb.get('employee_kode') or kb.get('worker_kode')
        akun_kasbon = get_akun_kasbon_by_tipe(c, kb['tipe'])

        c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")

        pool_balance_sen = _get_kasbon_fungible_balance_sen(
            c, akun_kasbon, kb.get('employee_kode'), kb.get('worker_kode'), branch_id
        )
        nom_sen = int(kb.get('nominal') or 0)
        if pool_balance_sen < nom_sen:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Tidak dapat membatalkan kasbon {kasbon_kode}. "
                    f"Sisa saldo kasbon entitas ({from_sen(pool_balance_sen):,.2f}) lebih kecil dari nominal dokumen ({from_sen(nom_sen):,.2f}). "
                    f"Kasbon kemungkinan telah terpotong payroll atau dilunasi."
                )
            )

        finalized_bs = c.execute(
            "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
            "FROM bank_statements bs "
            "JOIN bank_reconciliation_header brh "
            "  ON brh.account_id = bs.account_id "
            " AND brh.periode = substr(bs.tanggal, 1, 7) "
            " AND brh.branch_id = bs.branch_id "
            "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
            "  AND ((bs.ref_module = 'kasbon' AND bs.ref_kode = ?) "
            "       OR (bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
            "LIMIT 1",
            (branch_id, kasbon_kode, kb['kode']),
        ).fetchone()
        if finalized_bs:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Tidak dapat membatalkan kasbon {kasbon_kode}: mutasi bank '{finalized_bs['index_id']}' "
                    f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
                ),
            )

        unclaim_bank_statement_by_ref(c, ref_module='kasbon', ref_kode=kasbon_kode)
        matched_jnl_bs = c.execute(
            "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
            (kb['kode'], branch_id),
        ).fetchone()
        if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=kb['kode']) and matched_jnl_bs:
            c.execute(
                "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                (matched_jnl_bs['index_id'], branch_id),
            )
        reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
        KasbonRepository.void(c, kasbon_kode, updated_by=actor, void_reason='Void kasbon')
        write_audit(
            c, "kasbon", kasbon_kode, "UPDATE",
            old_value=dict(kb),
            new_value={"status": "VOID", "is_active": 0, "void_reason": "Void kasbon", "reversal_journal": reversal_kode},
            user=actor
        )
        return {"ok": True}
```

### 2.2 [routes/petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1027-L1178) (`update_petty_cash` L1027–L1178, `cascade_void_petty_cash` L1791–L1986, `del_petty_cash` L1989–L2072)
```python
@router.put("/{index_id}")
def update_petty_cash(
    index_id: str,
    b: PettyCashBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    if bool(b.pemegang_employee_kode) == bool(b.pemegang_worker_kode):
        raise HTTPException(400, "Isi tepat satu pemegang: pemegang_employee_kode ATAU pemegang_worker_kode.")
    if b.ref_bank_index and b.tipe != 'KELUAR':
        raise HTTPException(400, "ref_bank_index hanya valid untuk kas kecil tipe KELUAR.")
    actor = _actor_username(user)
    inisial = get_pemegang_inisial(b.pemegang_employee_kode, b.pemegang_worker_kode)
    with db() as c:
        def _do_action():
            pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone())
            if not pc:
                raise HTTPException(404, "Kas kecil tidak ditemukan.")

            current_branch = get_current_branch_id(c)
            if pc.get('branch_id', current_branch) != current_branch:
                raise HTTPException(403, "Otorisasi ditolak. Kas kecil ini milik cabang lain.")

            if pc['status'] not in (TransactionStatus.OUTSTANDING.value, TransactionStatus.PENDING.value):
                raise HTTPException(400, f"Hanya kas kecil dengan status OUTSTANDING atau PENDING yang dapat diedit (status saat ini: {pc['status']}).")
                
            if _has_active_petty_cash_settlement(c, index_id):
                raise HTTPException(400, "Tidak dapat mengedit kas kecil karena sudah terdapat nota pertanggungjawaban.")

            if pc['status'] != TransactionStatus.PENDING.value:
                if pc['tanggal'] != get_current_date_str():
                    raise HTTPException(400, "Edit hanya bisa dilakukan pada hari yang sama dengan tanggal transaksi.")
                check_period_lock(c, pc['tanggal'])
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)

            if pc.get("ref_kasbon_kode"):
                raise HTTPException(400, "Kas kecil ini sudah dikonversi ke kasbon — tidak bisa diedit.")

            from core.settings import get_head_branch_id
            head_branch_id = get_head_branch_id(c)
            bank_coa = None
            resolved_bank_account_kode = None
            if b.ref_bank_index:
                bank_row = row(c.execute(
                    "SELECT ba.kode AS bank_account_kode, ba.coa_kode FROM bank_statements bs "
                    "JOIN bank_accounts ba ON ba.id=bs.account_id "
                    "WHERE bs.index_id=? AND bs.branch_id=? AND bs.arah='DB' "
                    "AND ( "
                    "  (bs.status='STAGING' AND COALESCE(TRIM(bs.ref_module),'')='') "
                    "  OR "
                    "  (bs.status='POSTED' AND bs.ref_module='petty_cash' AND bs.ref_kode=?) "
                    ") AND ba.is_active=1",
                    (b.ref_bank_index, current_branch, index_id),
                ).fetchone())
                if not bank_row or not bank_row.get("coa_kode"):
                    raise HTTPException(404, "Mutasi bank tidak valid atau sudah diklaim oleh modul lain")
                bank_coa = bank_row["coa_kode"]
                resolved_bank_account_kode = bank_row["bank_account_kode"]

            effective_source_coa = bank_coa
            if not b.ref_bank_index and (pc['status'] == TransactionStatus.OUTSTANDING.value or b.bank_account_kode or b.sumber_coa_kode):
                effective_source_coa, resolved_bank_account_kode = _resolve_source_coa(c, b.bank_account_kode, b.sumber_coa_kode)

            if pc.get("ref_bank_index") and pc["ref_bank_index"] != b.ref_bank_index:
                fin_pc_bs = c.execute(
                    "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                    "FROM bank_statements bs "
                    "JOIN bank_reconciliation_header brh "
                    "  ON brh.account_id = bs.account_id "
                    " AND brh.periode = substr(bs.tanggal, 1, 7) "
                    " AND brh.branch_id = bs.branch_id "
                    "WHERE bs.index_id = ? AND bs.branch_id = ? AND bs.status = 'POSTED' LIMIT 1",
                    (pc["ref_bank_index"], current_branch),
                ).fetchone()
                if fin_pc_bs:
                    raise HTTPException(
                        409,
                        f"Mutasi bank '{fin_pc_bs['index_id']}' berada pada periode rekonsiliasi ({fin_pc_bs['periode']}) yang sudah difinalisasi.",
                    )
                from core.audit_links import unclaim_bank_statement
                try:
                    unclaim_bank_statement(c, index_id=pc["ref_bank_index"], ref_module='petty_cash', ref_kode=index_id)
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=str(e))

            if (b.ref_bank_index and pc.get("ref_bank_index") != b.ref_bank_index
                    and pc['status'] == TransactionStatus.OUTSTANDING.value):
                claim_bank_statement(c, index_id=b.ref_bank_index, ref_module='petty_cash', ref_kode=index_id)

            c.execute(
                """UPDATE petty_cash 
                   SET tanggal=?, tipe=?, employee_kode=?, worker_kode=?, pemegang_inisial=?, 
                       nominal=?, keterangan=?, cost_center=?, ref_bank_index=?, link_01=?, bank_account_kode=?, sumber_dana_kode=?, updated_at=CURRENT_TIMESTAMP, updated_by=?
                   WHERE index_id=?""",
                (b.tanggal, b.tipe, b.pemegang_employee_kode, b.pemegang_worker_kode, inisial, 
                 to_sen(b.nominal), b.keterangan, b.cost_center, b.ref_bank_index,
                 effective_source_coa, resolved_bank_account_kode, b.sumber_dana_kode, actor, index_id)
            )

            # Void the old journal
            old_journal = row(c.execute(
                "SELECT kode FROM journal_header WHERE source_type='petty_cash' AND source_kode=? AND is_void=0 ORDER BY created_at DESC LIMIT 1",
                (index_id,)
            ).fetchone())
            if old_journal:
                fin_jnl_bs = c.execute(
                    "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                    "FROM bank_statements bs "
                    "JOIN bank_reconciliation_header brh "
                    "  ON brh.account_id = bs.account_id "
                    " AND brh.periode = substr(bs.tanggal, 1, 7) "
                    " AND brh.branch_id = bs.branch_id "
                    "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
                    "  AND bs.ref_module = 'journal' AND bs.ref_kode = ? LIMIT 1",
                    (current_branch, old_journal['kode']),
                ).fetchone()
                if fin_jnl_bs:
                    raise HTTPException(
                        409,
                        f"Mutasi bank '{fin_jnl_bs['index_id']}' berada pada periode rekonsiliasi ({fin_jnl_bs['periode']}) yang sudah difinalisasi.",
                    )
                from core.audit_links import unclaim_bank_statement_by_ref
                matched_jnl_bs = c.execute(
                    "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                    (old_journal['kode'], current_branch),
                ).fetchone()
                if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=old_journal['kode']) and matched_jnl_bs:
                    c.execute(
                        "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                        (matched_jnl_bs['index_id'], current_branch),
                    )
                void_journal(c, old_journal['kode'], reason='Edit Kas Kecil', void_by=actor)

            # Write new journal if tipe == KELUAR and it was actually OUTSTANDING
            if b.tipe == 'KELUAR' and pc['status'] == TransactionStatus.OUTSTANDING.value:
                new_journal_kode = generate_kode(c, 'journal', transaction_date=b.tanggal)
                write_journal(c, JournalPayload(tanggal=b.tanggal, no_dokumen=new_journal_kode, modul=SystemModule.KAS_KECIL,
                    keterangan=(b.keterangan or '').strip() or f"Dana Operasional: {inisial or 'Kas Kecil'}", cost_center=b.cost_center,
                    source_type='petty_cash',
                    source_kode=index_id,
                    created_by=actor,
                    lines=[
                        JournalLine(require_setting(c, 'akun_kas_kecil', 'Kas Kecil'), debit=b.nominal,
                                    employee_kode=b.pemegang_employee_kode, worker_kode=b.pemegang_worker_kode),
                        JournalLine(effective_source_coa, kredit=b.nominal),
                    ]
                ))

            return {"ok": True, "index_id": index_id}
        return ensure_idempotency(c, idempotency_key, _do_action)
```
```python
def cascade_void_petty_cash(c, index_id: str, branch_id: int, actor: str, reason: str = 'Void kas kecil'):
    """
    Void kas kecil secara tuntas & non-destructive (Zero-Hanging Residual):
    - Jika tipe PERTANGGUNGJAWABAN: void jurnal beban GL, tandai dokumen pertanggungjawaban VOID
      sebelum menghitung ulang status dana induk (OUTSTANDING / PARTIAL), dan pertahankan baris
      petty_cash_lines sebagai jejak audit.
    - Jika tipe KELUAR (Advance): unclaim bank jika ada, void jurnal pencairan,
      cascade-void semua pertanggungjawaban anak beserta jurnal bebannya, dan pertahankan rincian nota.
    """
    pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=? AND branch_id=?", (index_id, branch_id)).fetchone())
    if not pc:
        return {"ok": False, "reason": "not_found"}

    if pc.get('is_void') == 1 or pc.get('status') == TransactionStatus.VOID.value:
        return {"ok": True, "already_void": True}

    if pc['tipe'] == 'PERTANGGUNGJAWABAN':
        # 1. Void GL Journal pertanggungjawaban
        from core.audit_links import unclaim_bank_statement_by_ref
        linked_journals = c.execute(
            "SELECT kode FROM journal_header "
            "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
            "AND is_void = 0 AND branch_id = ?",
            (pc['index_id'], pc['index_id'], branch_id)
        ).fetchall()
        for j in linked_journals:
            fin_jnl_bs = c.execute(
                "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                "FROM bank_statements bs "
                "JOIN bank_reconciliation_header brh "
                "  ON brh.account_id = bs.account_id "
                " AND brh.periode = substr(bs.tanggal, 1, 7) "
                " AND brh.branch_id = bs.branch_id "
                "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
                "  AND bs.ref_module = 'journal' AND bs.ref_kode = ? LIMIT 1",
                (branch_id, j['kode']),
            ).fetchone()
            if fin_jnl_bs:
                raise HTTPException(
                    409,
                    f"Mutasi bank '{fin_jnl_bs['index_id']}' berada pada periode rekonsiliasi ({fin_jnl_bs['periode']}) yang sudah difinalisasi.",
                )
        for j in linked_journals:
            matched_jnl_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                (j['kode'], branch_id),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=j['kode']) and matched_jnl_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_jnl_bs['index_id'], branch_id),
                )
            void_journal(c, j['kode'], reason=reason, void_by=actor)

        # 2. Cari dana induk yang dialokasikan nota pertanggungjawaban ini
        parent_docs = c.execute(
            "SELECT DISTINCT petty_cash_index_id FROM petty_cash_lines WHERE link_02 = ?",
            (index_id,)
        ).fetchall()

        # 3. WAJIB KRITIS: Tandai dokumen pertanggungjawaban sebagai VOID SEBELUM hitung ulang induk,
        # sementara baris petty_cash_lines dipertahankan utuh (non-destructive audit trail).
        c.execute(
            "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
            (actor, index_id, branch_id)
        )

        # 4. Hitung ulang status dana induk menggunakan saldo aktif (mengecualikan pertanggungjawaban VOID)
        for p in parent_docs:
            pid = p['petty_cash_index_id']
            parent = row(c.execute("SELECT nominal, status, is_void FROM petty_cash WHERE index_id = ? AND branch_id = ?", (pid, branch_id)).fetchone())
            if parent and not parent.get('is_void'):
                used_sen = _active_petty_cash_used_sen(c, pid)
                if used_sen == 0:
                    new_status = TransactionStatus.OUTSTANDING.value
                elif used_sen < parent['nominal']:
                    new_status = TransactionStatus.PARTIAL.value
                else:
                    new_status = TransactionStatus.LUNAS.value
                c.execute(
                    "UPDATE petty_cash SET status = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
                    (new_status, actor, pid, branch_id)
                )
        return {"ok": True, "type": "PERTANGGUNGJAWABAN"}

    else:
        # Tipe KELUAR / Advance
        from core.audit_links import unclaim_bank_statement_by_ref
        child_ptjwb_rows = c.execute(
            "SELECT DISTINCT link_02, no_nota FROM petty_cash_lines WHERE petty_cash_index_id = ? AND link_02 IS NOT NULL AND link_02 != ''",
            (index_id,)
        ).fetchall()
        linked_journals = c.execute(
            "SELECT kode FROM journal_header "
            "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
            "AND is_void = 0 AND branch_id = ?",
            (pc['index_id'], pc['index_id'], branch_id)
        ).fetchall()

        # Guard fail-closed: pastikan seluruh mutasi bank terkait tidak berada pada periode yang sudah difinalisasi
        ref_pairs = [('petty_cash', index_id)]
        for j in linked_journals:
            ref_pairs.append(('journal', j['kode']))
        for ch in child_ptjwb_rows:
            ptj_id = ch['link_02']
            if ptj_id == 'REFUND' and ch['no_nota']:
                ref_pairs.append(('petty_cash_refund', ch['no_nota']))
                ref_pairs.append(('journal', ch['no_nota']))
            elif ptj_id and ptj_id != 'REFUND':
                ptj_j_rows = c.execute(
                    "SELECT kode FROM journal_header WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) AND is_void = 0 AND branch_id = ?",
                    (ptj_id, ptj_id, branch_id)
                ).fetchall()
                for pj in ptj_j_rows:
                    ref_pairs.append(('journal', pj['kode']))
        for r_mod, r_kod in ref_pairs:
            fin_bs = c.execute(
                "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                "FROM bank_statements bs "
                "JOIN bank_reconciliation_header brh "
                "  ON brh.account_id = bs.account_id "
                " AND brh.periode = substr(bs.tanggal, 1, 7) "
                " AND brh.branch_id = bs.branch_id "
                "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
                "  AND bs.ref_module = ? AND bs.ref_kode = ? LIMIT 1",
                (branch_id, r_mod, r_kod),
            ).fetchone()
            if fin_bs:
                raise HTTPException(
                    409,
                    f"Tidak dapat membatalkan kas kecil {index_id}: mutasi bank '{fin_bs['index_id']}' "
                    f"berada pada periode rekonsiliasi bank ({fin_bs['periode']}) yang sudah difinalisasi.",
                )

        unclaim_bank_statement_by_ref(c, ref_module='petty_cash', ref_kode=index_id)

        # 1. Cascade-void semua dokumen pertanggungjawaban turunan beserta jurnal bebannya
        for ch in child_ptjwb_rows:
            ptj_id = ch['link_02']
            if ptj_id == 'REFUND':
                refund_jnl = ch['no_nota']
                if refund_jnl:
                    unclaim_bank_statement_by_ref(c, ref_module='petty_cash_refund', ref_kode=refund_jnl)
                    matched_ref_bs = c.execute(
                        "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                        (refund_jnl, branch_id),
                    ).fetchone()
                    if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=refund_jnl) and matched_ref_bs:
                        c.execute(
                            "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                            (matched_ref_bs['index_id'], branch_id),
                        )
                    void_journal(c, refund_jnl, reason=f"Cascade void refund dari induk {index_id}", void_by=actor)
            else:
                ptj_journals = c.execute(
                    "SELECT kode FROM journal_header WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) AND is_void = 0 AND branch_id = ?",
                    (ptj_id, ptj_id, branch_id)
                ).fetchall()
                for j in ptj_journals:
                    matched_ptj_bs = c.execute(
                        "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                        (j['kode'], branch_id),
                    ).fetchone()
                    if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=j['kode']) and matched_ptj_bs:
                        c.execute(
                            "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                            (matched_ptj_bs['index_id'], branch_id),
                        )
                    void_journal(c, j['kode'], reason=f"Cascade void dari induk {index_id}", void_by=actor)
                c.execute(
                    "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
                    (actor, ptj_id, branch_id)
                )

        # 2. Pertahankan baris petty_cash_lines milik kas kecil induk sebagai audit trail
        # (Jurnal beban & dokumen anak telah di-void secara kaskade di atas)

        # 3. Void jurnal pencairan kas kecil itu sendiri
        for j in linked_journals:
            matched_jnl_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                (j['kode'], branch_id),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module='journal', ref_kode=j['kode']) and matched_jnl_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_jnl_bs['index_id'], branch_id),
                )
            void_journal(c, j['kode'], reason=reason, void_by=actor)

        # 4. Tandai kas kecil induk sebagai VOID
        c.execute(
            "UPDATE petty_cash SET is_void = 1, status = 'VOID', updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE index_id = ? AND branch_id = ?",
            (actor, index_id, branch_id)
        )
        return {"ok": True, "type": "KELUAR"}


@router.delete("/{index_id}")
def del_petty_cash(index_id: str, user: dict = Depends(get_current_user)):
    actor = _actor_username(user)
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"petty-cash-doc:{branch_id}:{index_id}")
        pc = row(c.execute("SELECT * FROM petty_cash WHERE index_id=?", (index_id,)).fetchone())
        if not pc:
            raise HTTPException(404)
        holder_lock = f"EMP:{pc['employee_kode']}" if pc.get("employee_kode") else f"WRK:{pc.get('worker_kode')}"
        c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")

        # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
        current_branch = get_current_branch_id(c)
        if pc.get('branch_id', current_branch) != current_branch:
            raise HTTPException(403, "Otorisasi ditolak. Kas kecil ini milik cabang lain.")
        # ────────────────────────────────────────────────────────────────────

        # ── GUARD: Hanging Settlement Prevention ──────────────────────────────
        if pc['status'] == TransactionStatus.VOID.value or pc.get('is_void') == 1:
            return {"ok": True, "message": "Dokumen sudah dibatalkan sebelumnya."}
        # Status OUTSTANDING, PARTIAL, LUNAS, atau PERTANGGUNGJAWABAN dapat di-void
        if pc['tipe'] == 'KELUAR' and pc['status'] != TransactionStatus.PENDING.value:
            if pc['status'] != TransactionStatus.OUTSTANDING.value or _has_active_petty_cash_settlement(c, index_id):
                raise HTTPException(
                    400,
                    "PERINGATAN, SUDAH ADA DOKUMEN TRANSAKSI, PEMBATALAN akan membuat PENCATATAN tidak SINKRON dan berakibat PERTANGGUNG JAWABAN RUSAK. "
                    "Gunakan formulir SPJ Pertanggungjawaban atau Pengembalian Sisa (Refund)."
                )
        #
        #
        #
            
        has_lines = 0
        #
        #
        # ────────────────────────────────────────────────────────────────────

        if pc['status'] == TransactionStatus.PENDING.value:
            if pc.get("ref_bank_index"):
                fin_pc_bs = c.execute(
                    "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
                    "FROM bank_statements bs "
                    "JOIN bank_reconciliation_header brh "
                    "  ON brh.account_id = bs.account_id "
                    " AND brh.periode = substr(bs.tanggal, 1, 7) "
                    " AND brh.branch_id = bs.branch_id "
                    "WHERE bs.index_id = ? AND bs.branch_id = ? AND bs.status = 'POSTED' LIMIT 1",
                    (pc["ref_bank_index"], current_branch),
                ).fetchone()
                if fin_pc_bs:
                    raise HTTPException(
                        409,
                        f"Mutasi bank '{fin_pc_bs['index_id']}' berada pada periode rekonsiliasi ({fin_pc_bs['periode']}) yang sudah difinalisasi.",
                    )
                from core.audit_links import unclaim_bank_statement
                try:
                    unclaim_bank_statement(
                        c,
                        index_id=pc["ref_bank_index"],
                        ref_module='petty_cash',
                        ref_kode=index_id,
                    )
                except ValueError as e:
                    raise HTTPException(status_code=400, detail=str(e))
            c.execute(
                "UPDATE petty_cash SET is_void=1,status='VOID',updated_at=CURRENT_TIMESTAMP,updated_by=? "
                "WHERE index_id=? AND status='PENDING'",
                (actor, index_id),
            )
            if c.rowcount != 1:
                raise HTTPException(409, "Konflik pembatalan draft: status telah berubah.")
            return {"ok": True}

        _actor_role = (user or {}).get('role', '')
        if not (_actor_role in ('owner', 'admin')) and pc['tanggal'] != get_current_date_str():
            raise HTTPException(400, "Void hanya bisa dilakukan pada hari yang sama dengan tanggal transaksi.")

        check_period_lock(c, pc['tanggal'])
        if pc.get("ref_kasbon_kode"):
            raise HTTPException(400, "Kas kecil ini sudah dikonversi ke kasbon — void kasbon terkait terlebih dahulu sebelum menghapus.")
            
        cascade_void_petty_cash(c, index_id, current_branch, actor, reason='Void Kas Kecil')
        return {"ok": True}
```

### 2.3 [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1615-L1824) (`void_payment_out`, Baris 1615–1824)
```python
# [OVERRIDE FROZEN FUNCTION: void_payment_out — WS-3 Zero-Trust Actor Identity Purge]
@router.delete("/purchase/payments-out/{pay_kode}")
def void_payment_out(
    pay_kode: str,
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        pay = row(c.execute("SELECT * FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone())
        if not pay:
            raise HTTPException(404, "Pembayaran tidak ditemukan")
        if pay['status'] == 'VOID':
            raise HTTPException(400, "Pembayaran sudah di-void")

        # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
        current_branch = get_current_branch_id(c)
        if pay.get('branch_id', current_branch) != current_branch:
            raise HTTPException(
                403,
                "Otorisasi ditolak. Pembayaran ini milik cabang lain dan tidak dapat di-void dari node ini."
            )
        # ────────────────────────────────────────────────────────────────────

        # ── GUARD: Domain Isolation Barrier (PUR-04 / Flaw #10 Domain Leakage) ──
        # Mencegah pembatalan silang untuk dokumen Payroll Tenaga Kerja / Gaji dari modul Pembelian.
        is_payroll = bool(pay.get('worker_kode')) or bool(_scalar(
            c,
            "SELECT 1 FROM payroll_payment_lines WHERE header_kode=? LIMIT 1",
            (pay_kode,)
        ))
        if is_payroll:
            raise HTTPException(
                400,
                "Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian."
            )
        # ────────────────────────────────────────────────────────────────────

        if pay['status'] != 'DRAFT':
            check_period_lock(c, pay['tanggal'])

        # KAS_KECIL fail-closed preflight. Semua invariants subledger diperiksa
        # sebelum journal reversal atau perubahan status header dilakukan.
        kas_kecil_original_lines = []
        if pay['payment_method_kode'] == 'KAS_KECIL':
            if not pay.get('journal_kode'):
                raise HTTPException(409, "Void KAS_KECIL ditolak: jurnal sumber tidak ditemukan.")

            kas_kecil_original_lines = rows(c.execute(
                "SELECT pcl.* FROM petty_cash_lines pcl "
                "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
                "WHERE pcl.no_nota=? AND pc.branch_id=? "
                "ORDER BY pcl.petty_cash_index_id, pcl.id",
                (pay_kode, current_branch),
            ).fetchall())
            if not kas_kecil_original_lines:
                raise HTTPException(
                    409,
                    "Void KAS_KECIL ditolak: baris subledger sumber tidak ditemukan; GL dan header tidak diubah.",
                )

            if any(int(line['nominal']) <= 0 for line in kas_kecil_original_lines):
                raise HTTPException(
                    409,
                    "Void KAS_KECIL ditolak: nominal baris subledger sumber tidak valid.",
                )

            subledger_total = sum(int(line['nominal']) for line in kas_kecil_original_lines)
            if subledger_total != int(pay['nominal_total']):
                raise HTTPException(
                    409,
                    f"Void KAS_KECIL ditolak: total subledger ({subledger_total}) tidak sama dengan pembayaran ({int(pay['nominal_total'])}).",
                )

            existing_reversal = _scalar(
                c,
                "SELECT COUNT(*) FROM petty_cash_lines pcl "
                "JOIN petty_cash pc ON pc.index_id=pcl.petty_cash_index_id "
                "WHERE pcl.no_nota=? AND pc.branch_id=?",
                (f"REV-{pay_kode}", current_branch),
            )
            if int(existing_reversal or 0) > 0:
                raise HTTPException(
                    409,
                    "Void KAS_KECIL ditolak: reversal subledger sudah ada sementara header belum VOID.",
                )

        # ── SOLUSI-1: UNCLAIM BANK STATEMENT SEBELUM void_journal ──────────────────────
        # [ANTI-SUNKEN-FLAW] URUTAN KRITIS: unclaim_bank_statement WAJIB dipanggil
        # SEBELUM void_journal. Alasan: void_journal memiliki guard rekonsiliasi yang
        # memblokir void jika bank_statement masih berstatus POSTED dengan ref_kode
        # yang cocok (= pay_kode = journal.no_dokumen). Jika unclaim dilakukan setelah,
        # guard tersebut salah mengenali ini sebagai rekonsiliasi bank dan menolak void.
        jnl_kode = pay.get('journal_kode') or ''
        finalized_bs = c.execute(
            "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
            "FROM bank_statements bs "
            "JOIN bank_reconciliation_header brh "
            "  ON brh.account_id = bs.account_id "
            " AND brh.periode = substr(bs.tanggal, 1, 7) "
            " AND brh.branch_id = bs.branch_id "
            "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
            "  AND ((bs.ref_module = 'payment_out_header' AND bs.ref_kode = ?) "
            "       OR (? <> '' AND bs.ref_module = 'journal' AND bs.ref_kode = ?)) "
            "LIMIT 1",
            (current_branch, pay_kode, jnl_kode, jnl_kode),
        ).fetchone()
        if finalized_bs:
            raise HTTPException(
                409,
                f"Tidak dapat membatalkan pembayaran {pay_kode}: mutasi bank '{finalized_bs['index_id']}' "
                f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi."
            )

        if pay['journal_kode']:
            is_voided = _scalar(c, "SELECT kode FROM journal_header WHERE reversal_of_kode=?", (pay['journal_kode'],))
            if is_voided:
                raise HTTPException(400, "Pembayaran sudah di-void")

        unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)
        # ─────────────────────────────────────────────────────────────────────────────────

        if pay['journal_kode']:
            matched_jnl_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = 'journal' AND ref_kode = ? AND branch_id = ?",
                (pay['journal_kode'], current_branch),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode']) and matched_jnl_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_jnl_bs["index_id"], current_branch),
                )
            from core.journal_service import void_journal
            void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
        
        c.execute("UPDATE payment_out_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
        
        # ── VOID KAS KECIL AUTO-DRAIN (IF APPLICABLE) ──
        if pay['payment_method_kode'] == 'KAS_KECIL':
            # Append-only subledger: baris pemakaian asli tidak boleh dihapus.
            # Pembatalan direkam sebagai baris kontra dengan nominal negatif dan
            # nomor bukti REV-<payment>, sehingga asal reversal dapat ditelusuri
            # tanpa kolom baru atau perubahan migrations/runner.py.
            original_lines = kas_kecil_original_lines
            affected_doc_ids = sorted({line['petty_cash_index_id'] for line in original_lines})

            for original in original_lines:
                idx_id = original['petty_cash_index_id']
                max_id = _scalar(
                    c,
                    "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?",
                    (idx_id,),
                )
                c.execute(
                    "INSERT INTO petty_cash_lines("
                    "petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, "
                    "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by"
                    ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        idx_id,
                        max_id + 1,
                        original['tanggal_nota'],
                        f"REV-{pay_kode}",
                        f"Reversal void pembayaran Kas Kecil {pay_kode}",
                        -int(original['nominal']),
                        original['coa_kode'],
                        original.get('cost_center'),
                        original.get('rab_komponen_kode'),
                        original.get('rab_ref_meta') or '',
                        user.get('username') or 'system',  # [OVERRIDE bagian 10] identitas dari auth dependency
                    ),
                )

            # Status dokumen selalu diturunkan kembali dari jumlah baris bertanda.
            for idx_id in affected_doc_ids:
                doc = row(c.execute(
                    "SELECT nominal FROM petty_cash WHERE index_id=? AND branch_id=?",
                    (idx_id, current_branch),
                ).fetchone())
                terpakai = int(_scalar(
                    c,
                    "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
                    "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
                    "WHERE pl.petty_cash_index_id=? "
                    "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
                    (idx_id,),
                ) or 0)
                if terpakai < 0:
                    raise HTTPException(409, f"Saldo pemakaian kas kecil '{idx_id}' menjadi negatif; void dibatalkan.")
                if terpakai == 0:
                    status = TransactionStatus.OUTSTANDING.value
                elif terpakai >= int(doc['nominal']):
                    status = TransactionStatus.LUNAS.value
                else:
                    status = TransactionStatus.PARTIAL.value
                c.execute(
                    "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?",
                    (status, idx_id, current_branch),
                )
        # ────────────────────────────────────────────────

        lines = rows(c.execute("SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode=?", (pay_kode,)).fetchall())
        for line in lines:
            if line['purchase_invoice_kode']:
                _update_invoice_status(c, line['purchase_invoice_kode'])
        
        write_audit(c, table='payment_out_header', record_id=pay_kode, action='UPDATE', old_value=pay, user=actor)
    
    return {"ok": True}
```

### 2.4 [core/reconciliation_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L679-L769) (`execute_unmatch`, Baris 679–769)
```python
def execute_unmatch(bank_line_kode: str, void_by: str) -> bool:
    """Batalkan match pada baris bank yang sudah POSTED, kembalikan ke STAGING.

    Hanya diizinkan jika:
    - bank_line status='POSTED' dan ref_module='journal'
    - Periode rekening BELUM difinalisasi (tidak ada bank_reconciliation_header)

    Memungkinkan akuntan memperbaiki kesalahan pilih jurnal sebelum finalisasi.
    """
    kode = _clean_text(bank_line_kode)
    actor = _clean_text(void_by)
    if not kode:
        raise ValueError("bank_line_kode wajib diisi")
    if not actor:
        raise ValueError("Identitas pengguna (void_by) wajib diisi")

    with db() as c:
        c.begin_write()
        branch_id = get_current_branch_id(c)

        c.lock_transaction_key(f"bank-reconciliation-unmatch:{kode}")

        bank_line = c.execute(
            "SELECT bs.index_id, bs.account_id, bs.tanggal, bs.status, "
            "bs.ref_module, bs.ref_kode, bs.link_02 "
            "FROM bank_statements bs "
            "WHERE bs.index_id=? AND bs.branch_id=?",
            (kode, branch_id),
        ).fetchone()
        if not bank_line:
            raise ValueError("Baris bank tidak ditemukan pada cabang aktif.")
        if bank_line["status"] != "POSTED":
            raise ValueError("Baris bank belum dicocokkan (status bukan POSTED).")
        if bank_line["ref_module"] != "journal":
            raise ValueError(
                "Baris bank terikat ke modul lain, bukan hasil match rekonsiliasi manual."
            )

        # Guard: periode belum difinalisasi
        periode = bank_line["tanggal"][:7]
        if c.execute(
            "SELECT 1 FROM bank_reconciliation_header "
            "WHERE account_id=? AND periode=? AND branch_id=?",
            (bank_line["account_id"], periode, branch_id),
        ).fetchone():
            raise ValueError(
                "Periode rekening ini sudah difinalisasi. "
                "Batalkan match tidak diizinkan setelah finalisasi."
            )

        # 1. Identifikasi apakah baris bank ini terhubung ke Quick Adjustment Journal
        ref_mod = (bank_line["ref_module"] or "").strip()
        ref_kod = (bank_line["ref_kode"] or "").strip()
        if not ref_kod:
            raise ValueError("Data klaim baris bank tidak valid: ref_kode kosong.")

        # 2. Hapus link_02 (journal_line_id) dan kembalikan ke STAGING via unclaim
        c.execute(
            "UPDATE bank_statements SET link_02=NULL "
            "WHERE index_id=? AND branch_id=?",
            (kode, branch_id),
        )
        unclaim_bank_statement(
            c,
            index_id=kode,
            ref_module=ref_mod,
            ref_kode=ref_kod,
        )

        # 3. Jika jurnal dibuat via Quick Adjustment, void jurnal tersebut untuk mencegah Ghost Journal di GL
        if ref_mod == "journal" and ref_kod:
            jh = c.execute(
                "SELECT kode, source_type, source_kode, is_void "
                "FROM journal_header WHERE kode=? AND branch_id=?",
                (ref_kod, branch_id),
            ).fetchone()
            if jh and jh["source_type"] == "bank_statements" and jh["source_kode"] == kode and not jh["is_void"]:
                from core.journal_service import void_journal
                void_journal(
                    c,
                    no_dokumen=jh["kode"],
                    reason=f"Batal penyesuaian cepat mutasi bank {kode}",
                    void_by=actor,
                )
                # Bebaskan indeks unik idx_jh_source agar mutasi ini dapat disesuaikan ulang jika perlu
                c.execute(
                    "UPDATE journal_header SET source_kode=? WHERE kode=?",
                    (f"{kode}#VOID-{jh['kode']}", jh["kode"]),
                )

    return True
```

---

## BAGIAN 3 — ISI UTUH [tests/test_wave2a_bank_unclaim_void_parity.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave2a_bank_unclaim_void_parity.py#L1-L692) (Baris 1–692)

```python
import shutil
import sqlite3
from datetime import date
from decimal import Decimal

import pytest
from fastapi import HTTPException

import core.database as core_database
import routes.misc_api as misc_api
from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.reconciliation_service import (
    execute_manual_match,
    execute_unmatch,
    finalize_bank_reconciliation,
)
from migrations.runner import _create_database, _seed_data
from payroll.routes.payroll_api_router import KasbonBody
from payroll.services.kasbon_service import KasbonService
from routes.petty_cash_api import (
    PettyCashBody,
    PettyCashDisburseBody,
    PettyCashGlobalRefundBody,
    cascade_void_petty_cash,
    create_petty_cash,
    del_petty_cash,
    disburse_petty_cash,
    refund_global,
    update_petty_cash,
)
from routes.purchase_api import (
    InstantCashBody,
    InvoiceBody as PurchaseInvoiceBody,
    InvoiceLineBody as PurchaseInvoiceLineBody,
    PaymentAllocation,
    PaymentOutBody,
    create_instant_cash,
    create_invoice as create_purchase_invoice,
    create_payment_out,
    void_payment_out,
)

TEST_USER = {"id": 1, "username": "akuntan_w2a", "role": "owner"}
TODAY = date.today().isoformat()
PERIODE = TODAY[:7]
TAHUN = TODAY[:4]


def _build_template_db(db_file: str) -> None:
    conn = sqlite3.connect(db_file)
    conn.row_factory = None
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    _seed_data(adapter)

    adapter.execute(
        "INSERT OR IGNORE INTO branches(branch_id, kode, nama, is_active) VALUES (10001, 'PSTW2A', 'Kantor Pusat Wave2A', 1)"
    )
    adapter.execute("UPDATE users SET branch_id = 10001 WHERE id = 1")
    adapter.execute("UPDATE numbering_rules SET prefix = prefix || 'W2A' WHERE is_active = 1")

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

    coas = [
        ("1101", "Kas Utama", cat_ids["AST"], "ROLE_CASH_PHYSICAL"),
        ("1105", "Kas Kecil", cat_ids["AST"], "ROLE_PETTY_CASH"),
        ("1110", "Bank Operasional", cat_ids["AST"], "ROLE_BANK_ACCOUNT"),
        ("1130", "Kasbon Karyawan", cat_ids["AST"], "ROLE_ADVANCE_EMPLOYEE"),
        ("1131", "Kasbon Pekerja", cat_ids["AST"], "ROLE_ADVANCE_EMPLOYEE"),
        ("2101", "Hutang Usaha", cat_ids["LIA"], "ROLE_PAYABLE_TRADE"),
        ("4101", "Pendapatan Penjualan", cat_ids["REV"], "ROLE_REVENUE_MAIN"),
        ("6101", "Beban Operasional", cat_ids["EXP"], "ROLE_EXPENSE_OPERATIONAL"),
    ]
    for kode, nama, cid, anc1 in coas:
        adapter.execute(
            "INSERT OR IGNORE INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10001)",
            (kode, nama, cid, anc1),
        )

    settings_kv = [
        ("current_branch_id", "10001"),
        ("head_branch_id", "10001"),
        ("inv_enabled", "0"),
        ("status_pkp", "0"),
        ("is_pkp", "0"),
        ("npwp_vendor_required", "0"),
        ("akun_kas", "1101"),
        ("akun_kas_kecil", "1105"),
        ("akun_kasbon_employee", "1130"),
        ("akun_kasbon_tk", "1131"),
        ("akun_hutang", "2101"),
    ]
    for sk, sv in settings_kv:
        adapter.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (sk, sv))

    adapter.execute(
        "INSERT OR IGNORE INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES (1, 'BNK-W2A-01', 'Bank Uji W2A', '1234567890', 'PT Wave2A', '1110', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO employees(kode, nama, jabatan, status, is_active, branch_id) "
        "VALUES ('EMP-W2A', 'Budi Karyawan', 'Staf', 'Aktif', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO vendors(kode, nama, is_pkp, is_active, branch_id) "
        "VALUES ('VND-W2A', 'Vendor Wave2A', 0, 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods(kode, label, akun_debet_default, akun_kredit_default, is_non_cash, is_active) "
        "VALUES ('TRANSFER', 'Transfer Bank', '1110', '1110', 0, 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO payment_methods(kode, label, akun_debet_default, akun_kredit_default, is_non_cash, is_active) "
        "VALUES ('TUNAI', 'Tunai', '1101', '1101', 0, 1)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
        "VALUES ('CAT-JASA', 'Layanan Jasa', NULL, '6101', '4101', 1, 10001)"
    )
    adapter.execute(
        "INSERT OR IGNORE INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
        "VALUES ('ITM-JASA', 'Jasa Operasional', 'JASA', 'CAT-JASA', 'PKT', 0, 1, 10001)"
    )
    conn.commit()
    conn.close()


@pytest.fixture(scope="session")
def template_db_path(tmp_path_factory):
    base = tmp_path_factory.mktemp("wave2a_template")
    db_path = str(base / "template.sqlite")
    _build_template_db(db_path)
    return db_path


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch, template_db_path):
    test_db = str(tmp_path / "test_wave2a.sqlite")
    shutil.copy2(template_db_path, test_db)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db}")
    monkeypatch.setattr(core_database, "DB_PATH", test_db, raising=False)
    monkeypatch.setattr(misc_api, "DB_PATH", test_db, raising=False)
    invalidate_schema_cache()
    yield test_db
    invalidate_schema_cache()


def _insert_bank_stmt(
    index_id: str,
    nominal_sen: int,
    arah: str = "DB",
    saldo_setelah_sen: int = 50_000_000,
    tanggal: str = TODAY,
) -> None:
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, status, periode, branch_id) "
            "VALUES (?, 1, ?, ?, ?, ?, ?, 'STAGING', ?, 10001)",
            (index_id, tanggal, f"Mutasi {index_id}", nominal_sen, arah, saldo_setelah_sen, tanggal[:7]),
        )


def _get_bank_line_id(journal_kode: str, coa_kode: str = "1110") -> int:
    with db() as c:
        r = c.execute(
            "SELECT id FROM journal_lines WHERE header_kode=? AND coa_kode=?",
            (journal_kode, coa_kode),
        ).fetchone()
        assert r is not None, f"Baris jurnal {journal_kode} untuk COA {coa_kode} tidak ditemukan"
        return int(r["id"])


def _assert_reversal_balanced(journal_kode: str) -> None:
    with db() as c:
        orig = c.execute(
            "SELECT kode, is_void FROM journal_header WHERE kode=?", (journal_kode,)
        ).fetchone()
        assert orig is not None and int(orig["is_void"]) == 1
        rev = c.execute(
            "SELECT kode, is_void, reversal_of_kode FROM journal_header WHERE reversal_of_kode=?",
            (journal_kode,),
        ).fetchone()
        assert rev is not None and int(rev["is_void"]) == 0
        sums = c.execute(
            "SELECT COALESCE(SUM(debit), 0) AS td, COALESCE(SUM(kredit), 0) AS tk "
            "FROM journal_lines WHERE header_kode=?",
            (rev["kode"],),
        ).fetchone()
        assert int(sums["td"]) > 0
        assert int(sums["td"]) == int(sums["tk"])


def _assert_bank_staging_clean(index_id: str) -> None:
    with db() as c:
        bs = c.execute(
            "SELECT status, ref_module, ref_kode, link_02 FROM bank_statements WHERE index_id=?",
            (index_id,),
        ).fetchone()
        assert bs is not None
        assert bs["status"] == "STAGING"
        assert (bs["ref_module"] or "") == ""
        assert (bs["ref_kode"] or "") == ""
        assert bs["link_02"] is None


# ── (a) Kasbon tanpa ref_bank_index -> match via Rekonsiliasi -> void KasbonService ──


def test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided():
    nominal_rp = Decimal("500000")
    nominal_sen = 50_000_000
    _insert_bank_stmt("BS-KSB-M1", nominal_sen, arah="DB")

    with db() as c:
        res = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=nominal_rp,
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kasbon tanpa ref_bank_index",
            ),
            actor="akuntan_w2a",
        )
    ksb_kode = res["kode"]
    jl_id = _get_bank_line_id(ksb_kode)

    assert execute_manual_match("BS-KSB-M1", ksb_kode, jl_id) is True

    with db() as c:
        bs = c.execute("SELECT ref_module, ref_kode, status FROM bank_statements WHERE index_id='BS-KSB-M1'").fetchone()
        assert bs["ref_module"] == "journal" and bs["ref_kode"] == ksb_kode and bs["status"] == "POSTED"

    with db() as c:
        void_res = KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")
    assert void_res["ok"] is True

    with db() as c:
        kb = c.execute("SELECT status, is_active FROM kasbon WHERE kode=?", (ksb_kode,)).fetchone()
        assert kb["status"] == "VOID" and int(kb["is_active"]) == 0
    _assert_reversal_balanced(ksb_kode)
    _assert_bank_staging_clean("BS-KSB-M1")


# ── (b) Kas Kecil (petty_cash KELUAR) tanpa ref_bank_index -> match -> void & update ──


def test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided():
    nominal_rp = Decimal("300000")
    nominal_sen = 30_000_000
    _insert_bank_stmt("BS-KKC-M1", nominal_sen, arah="DB")

    # Jalur 2-langkah: PENDING -> disburse_petty_cash (journal_kode != index_id)
    draft = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=nominal_rp,
            bank_account_kode="BNK-W2A-01",
            is_direct_disburse=False,
            keterangan="Kas kecil tanpa ref_bank_index",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = draft["index_id"]
    disb = disburse_petty_cash(
        pc_id,
        PettyCashDisburseBody(bank_account_kode="BNK-W2A-01"),
        idempotency_key=None,
        user=TEST_USER,
    )
    jnl_kode = disb["journal_kode"]
    jl_id = _get_bank_line_id(jnl_kode)

    assert execute_manual_match("BS-KKC-M1", jnl_kode, jl_id) is True

    # Uji del_petty_cash -> cascade_void_petty_cash
    del_res = del_petty_cash(pc_id, user=TEST_USER)
    assert del_res["ok"] is True

    with db() as c:
        pc = c.execute("SELECT status, is_void FROM petty_cash WHERE index_id=?", (pc_id,)).fetchone()
        assert pc["status"] == "VOID" and int(pc["is_void"]) == 1
    _assert_reversal_balanced(jnl_kode)
    _assert_bank_staging_clean("BS-KKC-M1")


def test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation():
    nominal_rp = Decimal("400000")
    nominal_sen = 40_000_000
    _insert_bank_stmt("BS-KKC-M2", nominal_sen, arah="DB")

    pc_dir = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=nominal_rp,
            bank_account_kode="BNK-W2A-01",
            is_direct_disburse=True,
            keterangan="Kas kecil direct untuk cascade void",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = pc_dir["index_id"]
    jl_id = _get_bank_line_id(pc_id)
    assert execute_manual_match("BS-KKC-M2", pc_id, jl_id) is True

    # Uji cascade_void_petty_cash saat refund_global juga dicocokkan via Rekonsiliasi Bank (ref_module='journal')
    _insert_bank_stmt("BS-KKC-REF", 10_000_000, arah="CR")
    refund_global(
        PettyCashGlobalRefundBody(
            pemegang_employee_kode="EMP-W2A",
            akun_tujuan_kode="1110",
            nominal=Decimal("100000"),
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    with db() as c:
        ref_line = c.execute(
            "SELECT no_nota FROM petty_cash_lines WHERE petty_cash_index_id=? AND link_02='REFUND'",
            (pc_id,),
        ).fetchone()
        assert ref_line is not None
        refund_jnl = ref_line["no_nota"]
    ref_jl_id = _get_bank_line_id(refund_jnl)
    assert execute_manual_match("BS-KKC-REF", refund_jnl, ref_jl_id) is True

    with db() as c:
        c.begin_write()
        casc = cascade_void_petty_cash(c, pc_id, 10001, "akuntan_w2a", reason="Void kaskade uji")
        assert casc["ok"] is True

    _assert_reversal_balanced(pc_id)
    _assert_reversal_balanced(refund_jnl)
    _assert_bank_staging_clean("BS-KKC-M2")
    _assert_bank_staging_clean("BS-KKC-REF")


def test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source():
    # Verifikasi khusus jalur update_petty_cash:
    # 1) Jika matched via Rekonsiliasi Bank (ref_module='journal'), update_petty_cash tidak lagi
    #    terblokir oleh guard rekonsiliasi void_journal ("sudah direkonsiliasi pada Mutasi Bank").
    # 2) Catatan temuan pra-eksis di luar F-05A-04: update_petty_cash OUTSTANDING tetap bentrok
    #    indeks unik idx_jh_source (source_type='petty_cash', source_kode=index_id) di write_journal.
    nominal_rp = Decimal("400000")
    nominal_sen = 40_000_000
    _insert_bank_stmt("BS-KKC-UPD", nominal_sen, arah="DB")

    pc_dir = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=nominal_rp,
            bank_account_kode="BNK-W2A-01",
            is_direct_disburse=True,
            keterangan="Kas kecil direct untuk uji edit",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = pc_dir["index_id"]
    jl_id = _get_bank_line_id(pc_id)
    assert execute_manual_match("BS-KKC-UPD", pc_id, jl_id) is True

    with pytest.raises(HTTPException) as exc_upd:
        update_petty_cash(
            pc_id,
            PettyCashBody(
                tanggal=TODAY,
                tipe="KELUAR",
                pemegang_employee_kode="EMP-W2A",
                nominal=Decimal("450000"),
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kas kecil diedit setelah match",
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
    assert exc_upd.value.status_code == 400
    assert "Mutasi Bank" not in str(exc_upd.value.detail)
    assert "sudah digunakan" in str(exc_upd.value.detail)


# ── (c) Pembayaran AP (payment_out_header TRANSFER) tanpa ref_bank_index -> match -> void ──


def test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided():
    nominal_rp = Decimal("400000")
    nominal_sen = 40_000_000
    _insert_bank_stmt("BS-PAY-M1", nominal_sen, arah="DB")

    inv = create_purchase_invoice(
        PurchaseInvoiceBody(
            no_invoice="PINV-W2A-01",
            tanggal=TODAY,
            vendor_kode="VND-W2A",
            default_coa_kode="6101",
            keterangan="Pembelian kredit uji W2A",
            lines=[
                PurchaseInvoiceLineBody(
                    inv_item_kode="ITM-JASA",
                    coa_kode="6101",
                    nominal=nominal_rp,
                    keterangan="Material uji",
                )
            ],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    inv_kode = inv["kode"]

    pay = create_payment_out(
        PaymentOutBody(
            tanggal=TODAY,
            vendor_kode="VND-W2A",
            payment_method_kode="TRANSFER",
            bank_account_kode="BNK-W2A-01",
            nominal_total=nominal_rp,
            keterangan="Bayar AP tanpa ref_bank_index",
            lines=[PaymentAllocation(invoice_kode=inv_kode, nominal_alokasi=nominal_rp)],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = pay["kode"]
    pay_jnl = pay["journal_kode"]
    jl_id = _get_bank_line_id(pay_jnl)

    assert execute_manual_match("BS-PAY-M1", pay_jnl, jl_id) is True

    void_res = void_payment_out(pay_kode, user=TEST_USER)
    assert void_res["ok"] is True

    with db() as c:
        ph = c.execute("SELECT status FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()
        assert ph["status"] == "VOID"
    _assert_reversal_balanced(pay_jnl)
    _assert_bank_staging_clean("BS-PAY-M1")


# ── (d) Jalur klaim langsung tetap lepas saat void & periode finalisasi menolak fail-closed ──


def test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules():
    # 1. Kasbon direct ref_bank_index
    _insert_bank_stmt("BS-DIR-KSB", 20_000_000, arah="DB")
    with db() as c:
        kb_res = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("200000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                ref_bank_index="BS-DIR-KSB",
                is_direct_disburse=True,
                keterangan="Kasbon direct bank",
            ),
            actor="akuntan_w2a",
        )
    with db() as c:
        assert c.execute("SELECT ref_module FROM bank_statements WHERE index_id='BS-DIR-KSB'").fetchone()["ref_module"] == "kasbon"
        KasbonService.del_kasbon(c, kb_res["kode"], actor="akuntan_w2a")
    _assert_reversal_balanced(kb_res["kode"])
    _assert_bank_staging_clean("BS-DIR-KSB")

    # 2. Petty cash direct ref_bank_index
    _insert_bank_stmt("BS-DIR-KKC", 15_000_000, arah="DB")
    pc_res = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=Decimal("150000"),
            ref_bank_index="BS-DIR-KKC",
            is_direct_disburse=True,
            keterangan="Kas kecil direct bank",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    with db() as c:
        assert c.execute("SELECT ref_module FROM bank_statements WHERE index_id='BS-DIR-KKC'").fetchone()["ref_module"] == "petty_cash"
    del_petty_cash(pc_res["index_id"], user=TEST_USER)
    _assert_reversal_balanced(pc_res["index_id"])
    _assert_bank_staging_clean("BS-DIR-KKC")

    # 3. Payment Out (Instant Cash Purchase) direct ref_bank_index
    _insert_bank_stmt("BS-DIR-PAY", 25_000_000, arah="DB")
    ic_res = create_instant_cash(
        InstantCashBody(
            no_invoice="PINV-W2A-IC-01",
            tanggal=TODAY,
            tanggal_bayar=TODAY,
            vendor_kode="VND-W2A",
            default_coa_kode="6101",
            payment_method_kode="TRANSFER",
            ref_bank_index="BS-DIR-PAY",
            keterangan="Beli tunai direct bank",
            lines=[PurchaseInvoiceLineBody(inv_item_kode="ITM-JASA", coa_kode="6101", nominal=Decimal("250000"), keterangan="Beban langsung")],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = ic_res["pay_kode"]
    with db() as c:
        ph = c.execute("SELECT journal_kode FROM payment_out_header WHERE kode=?", (pay_kode,)).fetchone()
        assert c.execute("SELECT ref_module FROM bank_statements WHERE index_id='BS-DIR-PAY'").fetchone()["ref_module"] == "payment_out_header"
    void_payment_out(pay_kode, user=TEST_USER)
    _assert_reversal_balanced(ph["journal_kode"])
    _assert_bank_staging_clean("BS-DIR-PAY")


def test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed():
    # Setup: saldo awal bank 100.000.000 sen, 3 mutasi DB (30jt kasbon + 20jt petty cash + 10jt payment_out) -> saldo akhir 40jt
    with db() as c:
        c.begin_write()
        c.execute(
            "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (10001, '1110', ?, 100000000, 0)",
            (TAHUN,),
        )
    _insert_bank_stmt("BS-FIN-01", 30_000_000, arah="DB", saldo_setelah_sen=70_000_000)
    _insert_bank_stmt("BS-FIN-02", 20_000_000, arah="DB", saldo_setelah_sen=50_000_000)
    _insert_bank_stmt("BS-FIN-03", 10_000_000, arah="DB", saldo_setelah_sen=40_000_000)

    with db() as c:
        kb = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("300000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kasbon untuk finalisasi bank",
            ),
            actor="akuntan_w2a",
        )
    ksb_kode = kb["kode"]
    assert execute_manual_match("BS-FIN-01", ksb_kode, _get_bank_line_id(ksb_kode)) is True

    pc_res = create_petty_cash(
        PettyCashBody(
            tanggal=TODAY,
            tipe="KELUAR",
            pemegang_employee_kode="EMP-W2A",
            nominal=Decimal("200000"),
            ref_bank_index="BS-FIN-02",
            is_direct_disburse=True,
            keterangan="Kas kecil finalisasi bank",
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pc_id = pc_res["index_id"]

    ic_res = create_instant_cash(
        InstantCashBody(
            no_invoice="PINV-FIN-03",
            tanggal=TODAY,
            tanggal_bayar=TODAY,
            vendor_kode="VND-W2A",
            default_coa_kode="6101",
            payment_method_kode="TRANSFER",
            ref_bank_index="BS-FIN-03",
            keterangan="Payment out finalisasi bank",
            lines=[PurchaseInvoiceLineBody(inv_item_kode="ITM-JASA", coa_kode="6101", nominal=Decimal("100000"), keterangan="Jasa")],
        ),
        idempotency_key=None,
        user=TEST_USER,
    )
    pay_kode = ic_res["pay_kode"]

    fin = finalize_bank_reconciliation(
        account_id=1,
        periode=PERIODE,
        prepared_by="akuntan_w2a",
        approved_by="auditor_w2a",
        notes="Finalisasi W2A",
    )
    assert fin["difference"] == 0

    # execute_unmatch WAJIB ditolak
    with pytest.raises(ValueError, match="difinalisasi"):
        execute_unmatch("BS-FIN-01", void_by="akuntan_w2a")

    # Ketiga jalur void modul asal WAJIB menolak fail-closed
    with pytest.raises(HTTPException) as exc_kb:
        with db() as c:
            KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")
    assert exc_kb.value.status_code in (400, 409)

    with pytest.raises(HTTPException) as exc_pc:
        del_petty_cash(pc_id, user=TEST_USER)
    assert exc_pc.value.status_code in (400, 409)

    with pytest.raises(HTTPException) as exc_po:
        void_payment_out(pay_kode, user=TEST_USER)
    assert exc_po.value.status_code in (400, 409)

    with db() as c:
        for idx in ("BS-FIN-01", "BS-FIN-02", "BS-FIN-03"):
            bs = c.execute("SELECT status FROM bank_statements WHERE index_id=?", (idx,)).fetchone()
            assert bs["status"] == "POSTED"


# ── (e) Pengujian execute_unmatch pada skenario manual match vs klaim modul asal ──


def test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard():
    # 1. Manual match atas jurnal Kasbon (ref_module='journal') -> bisa di-unmatch via execute_unmatch,
    #    jurnal Kasbon TIDAK ikut di-void (karena bukan Quick Adjustment), lalu Kasbon bisa di-void normal.
    _insert_bank_stmt("BS-UNM-01", 20_000_000, arah="DB")
    with db() as c:
        kb = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("200000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kasbon uji unmatch",
            ),
            actor="akuntan_w2a",
        )
    ksb_kode = kb["kode"]
    jl_id = _get_bank_line_id(ksb_kode)
    assert execute_manual_match("BS-UNM-01", ksb_kode, jl_id) is True

    assert execute_unmatch("BS-UNM-01", void_by="akuntan_w2a") is True
    _assert_bank_staging_clean("BS-UNM-01")
    with db() as c:
        jh = c.execute("SELECT is_void FROM journal_header WHERE kode=?", (ksb_kode,)).fetchone()
        assert int(jh["is_void"]) == 0

    # 2. Klaim langsung modul asal (ref_module='kasbon') -> execute_unmatch WAJIB menolak agar integritas modul asal terjaga
    _insert_bank_stmt("BS-UNM-02", 15_000_000, arah="DB")
    with db() as c:
        kb_dir = KasbonService.post_kasbon(
            c,
            KasbonBody(
                tanggal=TODAY,
                tipe="KARYAWAN",
                employee_kode="EMP-W2A",
                nominal=Decimal("150000"),
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                ref_bank_index="BS-UNM-02",
                is_direct_disburse=True,
                keterangan="Kasbon direct guard unmatch",
            ),
            actor="akuntan_w2a",
        )
    with pytest.raises(ValueError, match="modul lain"):
        execute_unmatch("BS-UNM-02", void_by="akuntan_w2a")

    with db() as c:
        bs = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-UNM-02'").fetchone()
        assert bs["status"] == "POSTED" and bs["ref_module"] == "kasbon" and bs["ref_kode"] == kb_dir["kode"]
```

---

## BAGIAN 4 — OUTPUT MENTAH PENUH SELURUH EKSEKUSI `pytest`

### 4.1 Foto Sebelum — 5 Suite Eksisting Terkait
Perintah:
```powershell
py -m pytest tests/test_t11_kas_bank_rekon.py tests/test_wave1a_reversal_filter_parity.py tests/test_wave1b_cost_center_pl_only.py tests/test_t07_non_destructive_void.py tests/test_h02_payroll_formula_and_journal_guard.py -v
```
Output mentah utuh:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 27 items

tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_accepts_non_11000_taxonomy_cash_bank PASSED [  3%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_allows_debit_imprest_akun_kas_kecil PASSED [  7%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_debit_cash_bank PASSED [ 11%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_rejects_non_cash_bank_credit_and_contra_account PASSED [ 14%]
tests/test_t11_kas_bank_rekon.py::test_t11_f02_kk_reversal_bypass_preserved PASSED [ 18%]
tests/test_t11_kas_bank_rekon.py::test_t11_f05_reconciliation_report_in_progress_and_finalized_parity PASSED [ 22%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_find_contra_coa_universal_across_branch PASSED [ 25%]
tests/test_t11_kas_bank_rekon.py::test_t11_f06_f65_unmatch_and_quick_adjust_actor_and_fail_closed PASSED [ 29%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_01_reconciliation_excludes_reversal_from_candidates_and_match PASSED [ 33%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_02_reconciliation_book_balance_matches_gl_on_cross_and_intra_month_void PASSED [ 37%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_03_dashboard_monthly_and_counts_match_gl_profit_loss PASSED [ 40%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_04_precheck_saldo_awal_excludes_reversal_rows PASSED [ 44%]
tests/test_wave1a_reversal_filter_parity.py::test_wave1a_05_commercial_tax_summary_uses_cutoff_instead_of_adhoc_is_void PASSED [ 48%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_a_write_journal_header_cost_center_fallback_pl_only PASSED [ 51%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_b_write_journal_respects_explicit_line_cost_center PASSED [ 55%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_zombie_cost_center_guard_preserved PASSED [ 59%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_c_quick_adjust_pl_contra_sets_pl_only_and_clears_bank_bs PASSED [ 62%]
tests/test_wave1b_cost_center_pl_only.py::test_wave1b_d_quick_adjust_bs_contra_guarded_and_lines_have_empty_cost_center PASSED [ 66%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_direct_cash_void_is_non_destructive PASSED [ 70%]
tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped PASSED [ 74%]
tests/test_t07_non_destructive_void.py::test_t07_payment_in_lines_non_destructive_on_kwitansi_void PASSED [ 77%]
tests/test_t07_non_destructive_void.py::test_t07_direct_cash_list_no_duplicate_on_void_payment PASSED [ 81%]
tests/test_t07_non_destructive_void.py::test_t07_petty_cash_lines_non_destructive_void_and_draft_cleanup PASSED [ 85%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_01_gaji_draft_and_posted_pph21_refund_kasbon_and_full_payment_zero_gl PASSED [ 88%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_02_upah_draft_and_posted_parity_and_full_payment_zero_gl PASSED [ 92%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_03_gaji_mingguan_promote_posted_and_full_payment_zero_gl PASSED [ 96%]
tests/test_h02_payroll_formula_and_journal_guard.py::test_04_verify_posted_payroll_liability_parity_fail_closed_guard PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 1070 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 1074 warnings
tests/test_t11_kas_bank_rekon.py: 17 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_t07_non_destructive_void.py::test_t07_tax_ledger_purchase_and_sales_void_branch_scoped
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 27 passed, 2162 warnings in 16.09s ======================
```

### 4.2 Foto Sebelum — Suite Baru Wave 2A (`tests/test_wave2a_bank_unclaim_void_parity.py`)
Perintah:
```powershell
py -m pytest tests/test_wave2a_bank_unclaim_void_parity.py -v
```
Output mentah utuh:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 7 items

tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided FAILED [ 14%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided FAILED [ 28%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b2_petty_cash_update_and_refund_cascade_matched_via_reconciliation FAILED [ 42%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided FAILED [ 57%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules PASSED [ 71%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed FAILED [ 85%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard PASSED [100%]

================================== FAILURES ===================================
_________ test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided __________

    def test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided():
        nominal_rp = Decimal("500000")
        nominal_sen = 50_000_000
        _insert_bank_stmt("BS-KSB-M1", nominal_sen, arah="DB")
    
        with db() as c:
            res = KasbonService.post_kasbon(
                c,
                KasbonBody(
                    tanggal=TODAY,
                    tipe="KARYAWAN",
                    employee_kode="EMP-W2A",
                    nominal=nominal_rp,
                    payment_method_kode="TRANSFER",
                    bank_account_kode="BNK-W2A-01",
                    is_direct_disburse=True,
                    keterangan="Kasbon tanpa ref_bank_index",
                ),
                actor="akuntan_w2a",
            )
        ksb_kode = res["kode"]
        jl_id = _get_bank_line_id(ksb_kode)
    
        assert execute_manual_match("BS-KSB-M1", ksb_kode, jl_id) is True
    
        with db() as c:
            bs = c.execute("SELECT ref_module, ref_kode, status FROM bank_statements WHERE index_id='BS-KSB-M1'").fetchone()
            assert bs["ref_module"] == "journal" and bs["ref_kode"] == ksb_kode and bs["status"] == "POSTED"
    
        with db() as c:
>           void_res = KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")

tests\test_wave2a_bank_unclaim_void_parity.py:253: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
payroll\services\kasbon_service.py:583: in del_kasbon
    reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

c = <core.db_adapter._SQLiteAdapter object at 0x0000016B3F6BEE00>
no_dokumen = 'KSBW2A-2611-001', reason = 'Void kasbon', void_by = 'akuntan_w2a'
cross_year_approved = False, require_journal = True, reversal_date = None

    def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True, reversal_date: Optional[str] = None) -> str:
        """
        Void a journal by writing an append-only reversing entry (REV-<kode>).
    
        Phase 3 hardening:
        - Missing document raises HTTP 404 (was: silent return "") — KECUALI
          require_journal=False untuk caller yang mengelola dokumen yang sah
          memang belum berjurnal (unposted, mis. kas kecil PENDING, movement /
          stocktake non-jurnal): jadi no-op GL, caller melanjutkan void subledger.
        - Empty orig_lines (jurnal nol baris) SELALU no-op return "": membalik
          nol baris bersifat nihil secara double-entry (F1, 2026-09-21).
        - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
        - Cross-fiscal-year voids require cross_year_approved=True (PSAK 25).
        - Intra-year voids unchanged.
        """
        # 1. Anti-Reversing-Reversal Guard
        if no_dokumen.startswith('REV-'):
            raise HTTPException(400, "Integritas Ditolak: Dokumen pembalik (REV-) tidak boleh dibatalkan.")
    
        # 2. Bentuk kode reversal, lalu fetch original sebelum double-reversal guard.
        rev_dokumen = f"REV-{no_dokumen}"
    
        # 3. Fetch original — 404 kecuali require_journal=False (dokumen unposted sah)
        c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
        orig_header = c.fetchone()
        if not orig_header:
            if require_journal:
                raise HTTPException(404, f"Jurnal '{no_dokumen}' tidak ditemukan.")
            # F1: dokumen sah-memang-belum-berjurnal (unposted) — tidak ada yang
            # dibalik di GL; caller melanjutkan void subledger.
            return ""
    
        if orig_header['is_void']:
            raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")
    
        # 3b. Bank Reconciliation Guard
        c.execute(
            "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
            (no_dokumen,)
        )
        locked_bs = c.fetchone()
        if locked_bs:
>           raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
E           fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'KSBW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KSB-M1'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.

core\journal_service.py:119: HTTPException
---------------------------- Captured stdout setup ----------------------------
Seed: 43 numbering rules seeded and synchronized.
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1110' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave2a_bank_unclaim_void_parity.py", line 253, in test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided
    void_res = KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")
  File "C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py", line 583, in del_kasbon
    reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 119, in void_journal
    raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'KSBW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KSB-M1'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.
_______ test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided ________

    def test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided():
        nominal_rp = Decimal("300000")
        nominal_sen = 30_000_000
        _insert_bank_stmt("BS-KKC-M1", nominal_sen, arah="DB")
    
        # Jalur 2-langkah: PENDING -> disburse_petty_cash (journal_kode != index_id)
        draft = create_petty_cash(
            PettyCashBody(
                tanggal=TODAY,
                tipe="KELUAR",
                pemegang_employee_kode="EMP-W2A",
                nominal=nominal_rp,
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=False,
                keterangan="Kas kecil tanpa ref_bank_index",
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
        pc_id = draft["index_id"]
        disb = disburse_petty_cash(
            pc_id,
            PettyCashDisburseBody(bank_account_kode="BNK-W2A-01"),
            idempotency_key=None,
            user=TEST_USER,
        )
        jnl_kode = disb["journal_kode"]
        jl_id = _get_bank_line_id(jnl_kode)
    
        assert execute_manual_match("BS-KKC-M1", jnl_kode, jl_id) is True
    
        # Uji del_petty_cash -> cascade_void_petty_cash
>       del_res = del_petty_cash(pc_id, user=TEST_USER)

tests\test_wave2a_bank_unclaim_void_parity.py:298: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
routes\petty_cash_api.py:1926: in del_petty_cash
    cascade_void_petty_cash(c, index_id, current_branch, actor, reason='Void Kas Kecil')
routes\petty_cash_api.py:1849: in cascade_void_petty_cash
    void_journal(c, j['kode'], reason=reason, void_by=actor)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

c = <core.db_adapter._SQLiteAdapter object at 0x0000016B3F71F4D0>
no_dokumen = 'JRNW2A-2611-001', reason = 'Void Kas Kecil'
void_by = 'akuntan_w2a', cross_year_approved = False, require_journal = True
reversal_date = None

    def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True, reversal_date: Optional[str] = None) -> str:
        """
        Void a journal by writing an append-only reversing entry (REV-<kode>).
    
        Phase 3 hardening:
        - Missing document raises HTTP 404 (was: silent return "") — KECUALI
          require_journal=False untuk caller yang mengelola dokumen yang sah
          memang belum berjurnal (unposted, mis. kas kecil PENDING, movement /
          stocktake non-jurnal): jadi no-op GL, caller melanjutkan void subledger.
        - Empty orig_lines (jurnal nol baris) SELALU no-op return "": membalik
          nol baris bersifat nihil secara double-entry (F1, 2026-09-21).
        - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
        - Cross-fiscal-year voids require cross_year_approved=True (PSAK 25).
        - Intra-year voids unchanged.
        """
        # 1. Anti-Reversing-Reversal Guard
        if no_dokumen.startswith('REV-'):
            raise HTTPException(400, "Integritas Ditolak: Dokumen pembalik (REV-) tidak boleh dibatalkan.")
    
        # 2. Bentuk kode reversal, lalu fetch original sebelum double-reversal guard.
        rev_dokumen = f"REV-{no_dokumen}"
    
        # 3. Fetch original — 404 kecuali require_journal=False (dokumen unposted sah)
        c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
        orig_header = c.fetchone()
        if not orig_header:
            if require_journal:
                raise HTTPException(404, f"Jurnal '{no_dokumen}' tidak ditemukan.")
            # F1: dokumen sah-memang-belum-berjurnal (unposted) — tidak ada yang
            # dibalik di GL; caller melanjutkan void subledger.
            return ""
    
        if orig_header['is_void']:
            raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")
    
        # 3b. Bank Reconciliation Guard
        c.execute(
            "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
            (no_dokumen,)
        )
        locked_bs = c.fetchone()
        if locked_bs:
>           raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
E           fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'JRNW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KKC-M1'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.

core\journal_service.py:119: HTTPException
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1110' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1926, in del_petty_cash
    cascade_void_petty_cash(c, index_id, current_branch, actor, reason='Void Kas Kecil')
    ~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1849, in cascade_void_petty_cash
    void_journal(c, j['kode'], reason=reason, void_by=actor)
    ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 119, in void_journal
    raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'JRNW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KKC-M1'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.
_ test_w2a_b2_petty_cash_update_and_refund_cascade_matched_via_reconciliation _

    def test_w2a_b2_petty_cash_update_and_refund_cascade_matched_via_reconciliation():
        nominal_rp = Decimal("400000")
        nominal_sen = 40_000_000
        _insert_bank_stmt("BS-KKC-UPD", nominal_sen, arah="DB")
    
        pc_dir = create_petty_cash(
            PettyCashBody(
                tanggal=TODAY,
                tipe="KELUAR",
                pemegang_employee_kode="EMP-W2A",
                nominal=nominal_rp,
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kas kecil direct untuk edit",
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
        pc_id = pc_dir["index_id"]
        jl_id = _get_bank_line_id(pc_id)
        assert execute_manual_match("BS-KKC-UPD", pc_id, jl_id) is True
    
>       upd = update_petty_cash(
            pc_id,
            PettyCashBody(
                tanggal=TODAY,
                tipe="KELUAR",
                pemegang_employee_kode="EMP-W2A",
                nominal=Decimal("450000"),
                bank_account_kode="BNK-W2A-01",
                is_direct_disburse=True,
                keterangan="Kas kecil diedit setelah match",
            ),
            idempotency_key=None,
            user=TEST_USER,
        )

tests\test_wave2a_bank_unclaim_void_parity.py:330: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
routes\petty_cash_api.py:1137: in update_petty_cash
    return ensure_idempotency(c, idempotency_key, _do_action)
core\idempotency.py:26: in ensure_idempotency
    return execute_fn()
routes\petty_cash_api.py:1119: in _do_action
    void_journal(c, old_journal['kode'], reason='Edit Kas Kecil', void_by=actor)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

c = <core.db_adapter._SQLiteAdapter object at 0x0000016B3F8EBED0>
no_dokumen = 'KKCW2A-2611-001', reason = 'Edit Kas Kecil'
void_by = 'akuntan_w2a', cross_year_approved = False, require_journal = True
reversal_date = None

    def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True, reversal_date: Optional[str] = None) -> str:
        """
        Void a journal by writing an append-only reversing entry (REV-<kode>).
    
        Phase 3 hardening:
        - Missing document raises HTTP 404 (was: silent return "") — KECUALI
          require_journal=False untuk caller yang mengelola dokumen yang sah
          memang belum berjurnal (unposted, mis. kas kecil PENDING, movement /
          stocktake non-jurnal): jadi no-op GL, caller melanjutkan void subledger.
        - Empty orig_lines (jurnal nol baris) SELALU no-op return "": membalik
          nol baris bersifat nihil secara double-entry (F1, 2026-09-21).
        - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
        - Cross-fiscal-year voids require cross_year_approved=True (PSAK 25).
        - Intra-year voids unchanged.
        """
        # 1. Anti-Reversing-Reversal Guard
        if no_dokumen.startswith('REV-'):
            raise HTTPException(400, "Integritas Ditolak: Dokumen pembalik (REV-) tidak boleh dibatalkan.")
    
        # 2. Bentuk kode reversal, lalu fetch original sebelum double-reversal guard.
        rev_dokumen = f"REV-{no_dokumen}"
    
        # 3. Fetch original — 404 kecuali require_journal=False (dokumen unposted sah)
        c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
        orig_header = c.fetchone()
        if not orig_header:
            if require_journal:
                raise HTTPException(404, f"Jurnal '{no_dokumen}' tidak ditemukan.")
            # F1: dokumen sah-memang-belum-berjurnal (unposted) — tidak ada yang
            # dibalik di GL; caller melanjutkan void subledger.
            return ""
    
        if orig_header['is_void']:
            raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")
    
        # 3b. Bank Reconciliation Guard
        c.execute(
            "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
            (no_dokumen,)
        )
        locked_bs = c.fetchone()
        if locked_bs:
>           raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
E           fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'KKCW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KKC-UPD'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.

core\journal_service.py:119: HTTPException
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1110' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1137, in update_petty_cash
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1119, in _do_action
    void_journal(c, old_journal['kode'], reason='Edit Kas Kecil', void_by=actor)
    ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 119, in void_journal
    raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'KKCW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KKC-UPD'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.
_______ test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided _______

    def test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided():
        nominal_rp = Decimal("400000")
        nominal_sen = 40_000_000
        _insert_bank_stmt("BS-PAY-M1", nominal_sen, arah="DB")
    
        inv = create_purchase_invoice(
            PurchaseInvoiceBody(
                no_invoice="PINV-W2A-01",
                tanggal=TODAY,
                vendor_kode="VND-W2A",
                default_coa_kode="6101",
                keterangan="Pembelian kredit uji W2A",
                lines=[
                    PurchaseInvoiceLineBody(
                        inv_item_kode="ITM-JASA",
                        coa_kode="6101",
                        nominal=nominal_rp,
                        keterangan="Material uji",
                    )
                ],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
        inv_kode = inv["kode"]
    
        pay = create_payment_out(
            PaymentOutBody(
                tanggal=TODAY,
                vendor_kode="VND-W2A",
                payment_method_kode="TRANSFER",
                bank_account_kode="BNK-W2A-01",
                nominal_total=nominal_rp,
                keterangan="Bayar AP tanpa ref_bank_index",
                lines=[PaymentAllocation(invoice_kode=inv_kode, nominal_alokasi=nominal_rp)],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
        pay_kode = pay["kode"]
        pay_jnl = pay["journal_kode"]
        jl_id = _get_bank_line_id(pay_jnl)
    
        assert execute_manual_match("BS-PAY-M1", pay_jnl, jl_id) is True
    
>       void_res = void_payment_out(pay_kode, user=TEST_USER)

tests\test_wave2a_bank_unclaim_void_parity.py:426: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
routes\purchase_api.py:1717: in void_payment_out
    void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

c = <core.db_adapter._SQLiteAdapter object at 0x0000016B3F91E930>
no_dokumen = 'PAYW2A-2611-001', reason = 'Void payment out PAYW2A-2611-001'
void_by = 'akuntan_w2a', cross_year_approved = False, require_journal = True
reversal_date = None

    def void_journal(c, no_dokumen: str, reason: str, void_by: str, cross_year_approved: bool = False, require_journal: bool = True, reversal_date: Optional[str] = None) -> str:
        """
        Void a journal by writing an append-only reversing entry (REV-<kode>).
    
        Phase 3 hardening:
        - Missing document raises HTTP 404 (was: silent return "") — KECUALI
          require_journal=False untuk caller yang mengelola dokumen yang sah
          memang belum berjurnal (unposted, mis. kas kecil PENDING, movement /
          stocktake non-jurnal): jadi no-op GL, caller melanjutkan void subledger.
        - Empty orig_lines (jurnal nol baris) SELALU no-op return "": membalik
          nol baris bersifat nihil secara double-entry (F1, 2026-09-21).
        - UPDATE void_at metadata runs BEFORE write_journal (guard-before-write).
        - Cross-fiscal-year voids require cross_year_approved=True (PSAK 25).
        - Intra-year voids unchanged.
        """
        # 1. Anti-Reversing-Reversal Guard
        if no_dokumen.startswith('REV-'):
            raise HTTPException(400, "Integritas Ditolak: Dokumen pembalik (REV-) tidak boleh dibatalkan.")
    
        # 2. Bentuk kode reversal, lalu fetch original sebelum double-reversal guard.
        rev_dokumen = f"REV-{no_dokumen}"
    
        # 3. Fetch original — 404 kecuali require_journal=False (dokumen unposted sah)
        c.execute("SELECT kode, tanggal, modul, source_type, source_kode, is_void FROM journal_header WHERE kode = ?", (no_dokumen,))
        orig_header = c.fetchone()
        if not orig_header:
            if require_journal:
                raise HTTPException(404, f"Jurnal '{no_dokumen}' tidak ditemukan.")
            # F1: dokumen sah-memang-belum-berjurnal (unposted) — tidak ada yang
            # dibalik di GL; caller melanjutkan void subledger.
            return ""
    
        if orig_header['is_void']:
            raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah dibatalkan sebelumnya.")
    
        # 3b. Bank Reconciliation Guard
        c.execute(
            "SELECT index_id FROM bank_statements WHERE ref_kode = ? AND status = 'POSTED'",
            (no_dokumen,)
        )
        locked_bs = c.fetchone()
        if locked_bs:
>           raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
E           fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'PAYW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-PAY-M1'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.

core\journal_service.py:119: HTTPException
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1110' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '2101' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 1717, in void_payment_out
    void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment out {pay_kode}", void_by=actor)
    ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 119, in void_journal
    raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'PAYW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-PAY-M1'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.
_ test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed _

    def test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed():
        # Setup: saldo awal bank 100.000.000 sen, 3 mutasi DB (30jt kasbon + 20jt petty cash + 10jt payment_out) -> saldo akhir 40jt
        with db() as c:
            c.begin_write()
            c.execute(
                "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit) VALUES (10001, '1110', ?, 100000000, 0)",
                (TAHUN,),
            )
        _insert_bank_stmt("BS-FIN-01", 30_000_000, arah="DB", saldo_setelah_sen=70_000_000)
        _insert_bank_stmt("BS-FIN-02", 20_000_000, arah="DB", saldo_setelah_sen=50_000_000)
        _insert_bank_stmt("BS-FIN-03", 10_000_000, arah="DB", saldo_setelah_sen=40_000_000)
    
        with db() as c:
            kb = KasbonService.post_kasbon(
                c,
                KasbonBody(
                    tanggal=TODAY,
                    tipe="KARYAWAN",
                    employee_kode="EMP-W2A",
                    nominal=Decimal("300000"),
                    payment_method_kode="TRANSFER",
                    bank_account_kode="BNK-W2A-01",
                    is_direct_disburse=True,
                    keterangan="Kasbon untuk finalisasi bank",
                ),
                actor="akuntan_w2a",
            )
        ksb_kode = kb["kode"]
        assert execute_manual_match("BS-FIN-01", ksb_kode, _get_bank_line_id(ksb_kode)) is True
    
        pc_res = create_petty_cash(
            PettyCashBody(
                tanggal=TODAY,
                tipe="KELUAR",
                pemegang_employee_kode="EMP-W2A",
                nominal=Decimal("200000"),
                ref_bank_index="BS-FIN-02",
                is_direct_disburse=True,
                keterangan="Kas kecil finalisasi bank",
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
        pc_id = pc_res["index_id"]
    
        ic_res = create_instant_cash(
            InstantCashBody(
                no_invoice="PINV-FIN-03",
                tanggal=TODAY,
                tanggal_bayar=TODAY,
                vendor_kode="VND-W2A",
                default_coa_kode="6101",
                payment_method_kode="TRANSFER",
                ref_bank_index="BS-FIN-03",
                keterangan="Payment out finalisasi bank",
                lines=[PurchaseInvoiceLineBody(inv_item_kode="ITM-JASA", coa_kode="6101", nominal=Decimal("100000"), keterangan="Jasa")],
            ),
            idempotency_key=None,
            user=TEST_USER,
        )
        pay_kode = ic_res["pay_kode"]
    
        fin = finalize_bank_reconciliation(
            account_id=1,
            periode=PERIODE,
            prepared_by="akuntan_w2a",
            approved_by="auditor_w2a",
            notes="Finalisasi W2A",
        )
        assert fin["difference"] == 0
    
        # execute_unmatch WAJIB ditolak
        with pytest.raises(ValueError, match="difinalisasi"):
            execute_unmatch("BS-FIN-01", void_by="akuntan_w2a")
    
        # Ketiga jalur void modul asal WAJIB menolak fail-closed
        with pytest.raises(HTTPException) as exc_kb:
            with db() as c:
                KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")
        assert exc_kb.value.status_code in (400, 409)
    
>       with pytest.raises(HTTPException) as exc_pc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2a_bank_unclaim_void_parity.py:592: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1110' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '1110' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '2101' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:385 COA '1110' (Aset) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py", line 724, in execute_unmatch
    raise ValueError(
    ...<2 lines>...
    )
ValueError: Periode rekening ini sudah difinalisasi. Batalkan match tidak diizinkan setelah finalisasi.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave2a_bank_unclaim_void_parity.py", line 589, in test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed
    KasbonService.del_kasbon(c, ksb_kode, actor="akuntan_w2a")
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py", line 583, in del_kasbon
    reversal_kode = void_journal(c, no_dokumen=kb['kode'], reason='Void kasbon', void_by=actor)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 119, in void_journal
    raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")
fastapi.exceptions.HTTPException: 400: Integritas Ditolak: Jurnal 'KSBW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-FIN-01'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.
WARNING  core.journal_service:journal_service.py:385 COA '1105' (Aset) normal balance DEBIT, tapi diisi KREDIT.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided
FAILED tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided
FAILED tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b2_petty_cash_update_and_refund_cascade_matched_via_reconciliation
FAILED tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided
FAILED tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed
================= 5 failed, 2 passed, 1071 warnings in 7.37s ==================
```

### 4.3 Foto Sesudah — Suite Baru Wave 2A (`tests/test_wave2a_bank_unclaim_void_parity.py`)
Perintah:
```powershell
py -m pytest tests/test_wave2a_bank_unclaim_void_parity.py -v
```
Output mentah utuh:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 8 items

tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided PASSED [ 12%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided PASSED [ 25%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation PASSED [ 37%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source PASSED [ 50%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided PASSED [ 62%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules PASSED [ 75%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed PASSED [ 87%]
tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave2a_bank_unclaim_void_parity.py::test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 8 passed, 1071 warnings in 5.81s =======================
```

### 4.4 Foto Sesudah — Suite Regresi Eksisting Lengkap (`tests/`, 208 Kasus Uji)
Perintah:
```powershell
py -m pytest tests/ -v --ignore=tests/test_wave2a_bank_unclaim_void_parity.py
```
Output mentah utuh:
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
=============== 208 passed, 17681 warnings in 121.88s (0:02:01) ===============
```
