# LAMPIRAN KODE AKHIR, TEST BERSIH & OUTPUT PYTEST WAVE 2B-1

---

## Lampiran A — Isi Akhir Verbatim Utuh Fungsi yang Berubah

### A.1 `routes/sales_api.py` — `void_payment_in` (Baris 1636–1751)

```python
# [OVERRIDE FROZEN FUNCTION: void_payment_in — WS-3 Zero-Trust Actor Identity Purge]
@router.delete("/sales/payments-in/{pay_kode}")
def void_payment_in(pay_kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        pay = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (pay_kode,)).fetchone())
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

        # ── GUARD: Domain Isolation Barrier (SLS-03 / Flaw #10 Domain Leakage) ──
        # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
        # Mencegah pembatalan silang untuk dokumen non-customer; mengizinkan pelunasan sales_invoices maupun kwitansi.
        anchor_1_norm = str(pay.get("anchor_1") or "").strip().upper()
        if anchor_1_norm == "DP":
            raise HTTPException(
                400,
                "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. "
                "Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP."
            )
        if anchor_1_norm == "DIRECT_CASH":
            raise HTTPException(
                400,
                "Pembayaran Penjualan Kas Langsung (POS) tidak dapat dibatalkan secara terpisah lewat endpoint Pelunasan Piutang. "
                "Gunakan modul Penjualan Kas Langsung (POS) untuk membatalkan transaksi secara utuh."
            )

        has_sales_lines = bool(_scalar(
            c,
            "SELECT 1 FROM payment_in_lines pl "
            "LEFT JOIN kwitansi k ON k.kode = pl.link_01 "
            "WHERE pl.header_kode = ? "
            "  AND (pl.sales_invoice_kode IS NOT NULL OR (pl.link_01 IS NOT NULL AND k.kode IS NOT NULL)) "
            "LIMIT 1",
            (pay_kode,)
        ))
        if not pay.get('customer_kode') and not has_sales_lines and pay.get('status') != 'DRAFT':
            raise HTTPException(
                400,
                "Dokumen ini bukan penerimaan penjualan pelanggan dan tidak dapat dibatalkan dari modul Penjualan."
            )

        # ────────────────────────────────────────────────────────────────────

        # [OVERRIDE FROZEN FUNCTION: void_payment_in — COUNTER-AUDIT C-05 / Flaw #31]
        # Dokumen DRAFT belum mempengaruhi GL atau saldo riil, sehingga bebas dihapus
        # tanpa terblokir oleh kunci periode (konsisten dengan void_invoice baris 746).
        if pay.get('status') != 'DRAFT':
            check_period_lock(c, pay['tanggal'])
            # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Pelunasan AR ber-WHT UMKM]
            has_pay_wht = bool(_scalar(
                c,
                "SELECT 1 FROM tax_ledger_entries "
                "WHERE link_01 = ? AND branch_id = ? AND modul_sumber = 'sales_payment_wht' LIMIT 1",
                (pay_kode, current_branch),
            ))
            if has_pay_wht:
                from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
                assert_commercial_tax_not_settled(
                    c,
                    current_branch,
                    no_dokumen="",
                    tanggal=str(pay.get("tanggal") or ""),
                    has_ppn=False,
                    affects_umkm=True,
                )
        
        # ── Pelepasan Mutasi Bank Terkait (Anti-Deadlock Bank Reconciliation Guard) ──
        from core.audit_links import unclaim_bank_statement_by_ref
        unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
        rev_jnl_kode = ""
        if pay['journal_kode']:
            unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=pay['journal_kode'])
            from core.journal_service import void_journal
            rev_jnl_kode = void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)
        
        c.execute("UPDATE payment_in_header SET status=? WHERE kode=?", (TransactionStatus.VOID.value, pay_kode))
        
        lines = rows(c.execute("SELECT sales_invoice_kode FROM payment_in_lines WHERE header_kode=?", (pay_kode,)).fetchall())
        for line in lines:
            if line['sales_invoice_kode']:
                _update_sales_invoice_status(c, line['sales_invoice_kode'])
        
        # [OVERRIDE FROZEN FUNCTION: void_payment_in — T-07 K-10 Append-Only Tax Ledger Reversal]
        # Netralisir residu subledger bukti potong secara non-destructive (tanpa DELETE FROM).
        tax_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("sales_payment_wht",),
            branch_id=current_branch,
            link_01=pay_kode,
            reversal_ref=rev_jnl_kode or pay_kode,
            created_by=actor,
        )

        write_audit(
            c,
            table='payment_in_header',
            record_id=pay_kode,
            action='UPDATE',
            old_value={**pay, "tax_ledger_entries_reversed": tax_rows_reversed},
            user=actor,
        )
    
    return {"ok": True}
```

### A.2 `routes/purchase_api.py` — `create_payment_out`, `_create_payment_out_core`, & `void_payment_out` (Baris 1304–1845)

```python
# [OVERRIDE FROZEN FUNCTION: create_payment_out — WS-3 Zero-Trust Actor Identity Purge]
@router.post("/purchase/payments-out")
def create_payment_out(
    b: PaymentOutBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        def _do_payment():
            return _create_payment_out_core(c, b, actor)
        return ensure_idempotency(c, idempotency_key, _do_payment)


def _create_payment_out_core(c, b: PaymentOutBody, actor: str):
    check_period_lock(c, b.tanggal)
    nominal_total_sen = to_sen(b.nominal_total)
    if nominal_total_sen <= 0:
        raise HTTPException(400, "Nominal pembayaran harus > 0")

    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris alokasi (lines)")

    seen_invoice_kodes = set()
    for line in b.lines:
        clean_inv = (line.invoice_kode or '').strip()
        if clean_inv:
            norm_inv = clean_inv.upper()
            if norm_inv in seen_invoice_kodes:
                raise HTTPException(
                    400,
                    f"Duplikasi invoice '{clean_inv}' dalam satu payload pembayaran tidak diizinkan."
                )
            seen_invoice_kodes.add(norm_inv)

    if any(line.invoice_kode for line in b.lines) and not b.vendor_kode:
        raise HTTPException(
            400,
            "Pembayaran invoice pembelian membutuhkan vendor_kode pada header.",
        )

    branch_id = get_current_branch_id(c)

    pm = row(c.execute(
        "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
        (b.payment_method_kode,)
    ).fetchone())
    if not pm:
        raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid")

    # MASTER CONTRACT: POTONG_DP dan KAS_KECIL adalah internal settlement.
    # is_non_cash=1 berarti event payment-out ini tidak membuat mutasi rekening
    # bank/kas baru; saldo yang dikredit berasal dari aset/subledger yang sudah
    # terbentuk sebelumnya. Ini bukan klasifikasi jenis COA yang dikredit.
    if b.payment_method_kode in {'POTONG_DP', 'KAS_KECIL'} and int(pm.get('is_non_cash') or 0) != 1:
        raise HTTPException(
            409,
            f"Konfigurasi master '{b.payment_method_kode}' tidak valid: internal settlement wajib is_non_cash=1.",
        )

    from core.numbering import generate_kode
    pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal)

    docs_with_sisa = []
    stored_bank_kode = None

    if b.payment_method_kode == 'POTONG_DP':
        if not b.vendor_kode:
            raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
        if b.bank_account_kode or b.employee_kode or b.worker_kode:
            raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
        for line in b.lines:
            if not line.invoice_kode or line.kasbon_kode:
                raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")

        akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
        c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")

        dp_balance_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id)
        if dp_balance_sen <= 0 or nominal_total_sen > dp_balance_sen:
            raise HTTPException(
                400,
                f"Saldo uang muka vendor ({from_sen(dp_balance_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
            )

        credit_line = JournalLine(
            coa_kode=akun_um,
            kredit=b.nominal_total,
            keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
            vendor_kode=b.vendor_kode
        )

    elif b.payment_method_kode == 'KAS_KECIL':
        if not (bool(b.employee_kode) ^ bool(b.worker_kode)):
            raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan tepat satu pemegang: employee_kode ATAU worker_kode.")
        if not b.vendor_kode:
            raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan vendor_kode.")
        for line in b.lines:
            if not line.invoice_kode or line.kasbon_kode:
                raise HTTPException(400, "Alokasi pembayaran Kas Kecil hanya untuk tagihan pembelian.")

        pemegang_emp = b.employee_kode
        pemegang_worker = b.worker_kode
        person_type = 'EMPLOYEE' if pemegang_emp else 'WORKER'
        person_kode = pemegang_emp if pemegang_emp else pemegang_worker

        c.lock_transaction_key(f"petty-cash-balance:{branch_id}:{person_type}:{person_kode}")

        akun_kk = require_setting(c, 'akun_kas_kecil', 'Kas Kecil')
        credit_line = JournalLine(
            coa_kode=akun_kk,
            kredit=b.nominal_total,
            keterangan=f"Pembayaran via Kas Kecil: {pay_kode}",
            employee_kode=pemegang_emp,
            worker_kode=pemegang_worker
        )

        cond = "employee_kode=?" if pemegang_emp else "worker_kode=?"
        open_docs = c.execute(f"""
            SELECT index_id, nominal, tanggal 
            FROM petty_cash 
            WHERE {cond} 
              AND tipe='KELUAR' 
              AND status IN ('OUTSTANDING', 'PARTIAL') 
              AND is_void=0
              AND is_active=1
              AND branch_id=?
              AND tanggal <= ?
            ORDER BY tanggal ASC, created_at ASC, index_id ASC
        """, (person_kode, branch_id, b.tanggal)).fetchall()

        global_sisa = 0
        for doc in open_docs:
            dana_terpakai = _scalar(
                c,
                "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
                "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
                "WHERE pl.petty_cash_index_id=? "
                "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
                (doc['index_id'],),
            )
            doc_sisa = doc['nominal'] - dana_terpakai
            if doc_sisa > 0:
                docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
                global_sisa += doc_sisa

        if nominal_total_sen > global_sisa:
            raise HTTPException(
                400,
                f"Total pembayaran melebihi sisa dana kas kecil gabungan ({from_sen(global_sisa)})."
            )

    else:
        # Multi-Brankas (Kas Fisik) atau Bank
        if b.payment_method_kode in ('CASH', 'TUNAI') and (b.settlement_coa_kode or '').strip():
            cash_coa = b.settlement_coa_kode.strip()
            assert_leaf_coa(c, cash_coa, "Akun Kas")
            credit_coa = cash_coa
            stored_bank_kode = None
        else:
            credit_coa = resolve_bank_coa(
                c, b.bank_account_kode, pm['akun_debet_default'], payment_method_kode=b.payment_method_kode
            )
            stored_bank_kode = b.bank_account_kode

        credit_line = JournalLine(
            coa_kode=credit_coa,
            kredit=b.nominal_total,
            keterangan=f"Pembayaran Keluar {pay_kode}"
        )

    # Validasi alokasi & invoice ownership (Finding X-04)
    sum_alokasi_sen = 0
    debit_lines = []
    akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')

    for line in b.lines:
        alokasi_sen = to_sen(line.nominal_alokasi)
        if alokasi_sen <= 0:
            raise HTTPException(400, "Nominal alokasi baris harus > 0")
        sum_alokasi_sen += alokasi_sen

        if line.invoice_kode:
            clean_inv = line.invoice_kode.strip()
            inv = row(c.execute(
                "SELECT kode, vendor_kode, branch_id, is_active, status, tanggal FROM purchase_invoices WHERE kode=?",
                (clean_inv,)
            ).fetchone())
            if not inv or inv.get('is_active', 1) != 1 or inv.get('branch_id', branch_id) != branch_id:
                raise HTTPException(400, f"Invoice '{clean_inv}' tidak valid atau bukan milik cabang aktif.")
            if inv.get('status') == 'VOID':
                raise HTTPException(400, f"Invoice '{clean_inv}' telah di-void.")
            if inv.get('vendor_kode') != b.vendor_kode:
                raise HTTPException(400, f"Invoice '{clean_inv}' milik vendor '{inv.get('vendor_kode')}', tidak cocok dengan vendor pembayaran '{b.vendor_kode}'.")
            if inv.get('tanggal') and inv['tanggal'] > b.tanggal:
                raise HTTPException(
                    400,
                    f"Pelanggaran Kronologis (Cut-Off): Invoice '{clean_inv}' bertanggal {inv['tanggal']} tidak boleh dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
                )

            verify_invoice_outstanding(c, 'purchase_invoices', 'payment_out_lines', 'purchase_invoice_kode', clean_inv, alokasi_sen)

            debit_lines.append(
                JournalLine(
                    coa_kode=akun_hutang,
                    debit=line.nominal_alokasi,
                    keterangan=f"Pelunasan {clean_inv}",
                    vendor_kode=b.vendor_kode or inv.get('vendor_kode')
                )
            )
        elif line.kasbon_kode:
            tipe_kasbon = 'TUKANG' if getattr(b, 'worker_kode', None) else 'KARYAWAN'
            emp_k = getattr(b, 'employee_kode', None)
            wrk_k = getattr(b, 'worker_kode', None)
            kb = c.execute("SELECT tipe, employee_kode, worker_kode, tanggal FROM kasbon WHERE kode=?", (line.kasbon_kode,)).fetchone()
            if kb:
                if kb["tipe"]:
                    tipe_kasbon = kb["tipe"]
                if not emp_k and kb["employee_kode"]:
                    emp_k = kb["employee_kode"]
                if not wrk_k and kb["worker_kode"]:
                    wrk_k = kb["worker_kode"]
                if kb["tanggal"] and kb["tanggal"] > b.tanggal:
                    raise HTTPException(
                        400,
                        f"Pelanggaran Kronologis (Cut-Off): Kasbon '{line.kasbon_kode}' bertanggal {kb['tanggal']} tidak boleh dicairkan/dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
                    )
            from payroll.services.kasbon_service import get_akun_kasbon_by_tipe
            akun_kasbon = get_akun_kasbon_by_tipe(c, tipe_kasbon)
            debit_lines.append(
                JournalLine(
                    coa_kode=akun_kasbon,
                    debit=line.nominal_alokasi,
                    keterangan=f"Kasbon {line.kasbon_kode}",
                    employee_kode=emp_k,
                    worker_kode=wrk_k
                )
            )
        else:
            raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kasbon_kode")

    if sum_alokasi_sen != nominal_total_sen:
        raise HTTPException(400, f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak sama dengan nominal bayar ({from_sen(nominal_total_sen)})")

    journal_lines = [credit_line] + debit_lines

    jnl_kode = write_journal(c, JournalPayload(
        tanggal=b.tanggal,
        no_dokumen=pay_kode,
        modul=SystemModule.PURCHASE_PAYMENT,
        keterangan=f"Payment Out: {b.keterangan}",
        source_type='payment_out_header',
        source_kode=pay_kode,
        lines=journal_lines,
        mata_uang_kode=b.mata_uang_kode,
        kurs=b.kurs
    ))

    clean_vendor = (b.vendor_kode or '').strip() or None
    clean_employee = (b.employee_kode or '').strip() or None
    clean_worker = (b.worker_kode or '').strip() or None
    clean_bank = (stored_bank_kode or '').strip() or None

    # ==============================================================================
    # [FROZEN SECTION OVERRIDE — Sunken Flaw #37 Fix: Explicit 'POSTED' status on payment_out_header]
    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS (Celah: status tidak di-insert -> fallback DDL 'DRAFT'):
    # c.execute(
    #     "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, journal_kode, branch_id) "
    #     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
    #     (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', jnl_kode, branch_id)
    # )
    # ==============================================================================
    c.execute(
        "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, status, journal_kode, branch_id) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', 'POSTED', jnl_kode, branch_id)
    )

    for idx, line in enumerate(b.lines, start=1):
        alokasi_sen = to_sen(line.nominal_alokasi)
        clean_inv = (line.invoice_kode or '').strip() or None
        clean_kasbon = (line.kasbon_kode or '').strip() or None
        c.execute(
            "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, kasbon_kode, nominal_alokasi, keterangan, branch_id) "
            "VALUES(?,?,?,?,?,?,?)",
            (pay_kode, idx, clean_inv, clean_kasbon, alokasi_sen, line.keterangan, branch_id)
        )
        if clean_inv:
            _update_invoice_status(c, clean_inv)

    # ── EKSEKUSI AUTO-DRAIN KAS KECIL (VIRTUAL PERTANGGUNGJAWABAN) ──
    if b.payment_method_kode == 'KAS_KECIL':
        remaining_alloc = nominal_total_sen
        for doc in docs_with_sisa:
            if remaining_alloc <= 0:
                break

            doc_sisa = doc['sisa']
            alloc_amount = min(remaining_alloc, doc_sisa)

            max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))

            # Insert virtual receipt representing this purchase payment
            c.execute(
                "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)",
                (doc['index_id'], max_id + 1, b.tanggal, pay_kode, f"Bayar Pembelian via Kas Kecil: {pay_kode}", alloc_amount, akun_hutang, None, None, '')
            )

            # Update status
            dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
            new_terpakai = dana_terpakai_sebelumnya + alloc_amount
            status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
            c.execute("UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?", (status, doc['index_id'], branch_id))

            remaining_alloc -= alloc_amount
    # ────────────────────────────────────────────────────────────────

    # Audit Trail
    write_audit(c, table='payment_out_header', record_id=pay_kode, action='INSERT', new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(), user=actor)

    return {"ok": True, "kode": pay_kode, "journal_kode": jnl_kode}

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
        has_payroll_lines = bool(_scalar(
            c,
            "SELECT 1 FROM payroll_payment_lines WHERE header_kode=? LIMIT 1",
            (pay_kode,)
        ))
        has_ap_lines = bool(_scalar(
            c,
            "SELECT 1 FROM payment_out_lines WHERE header_kode=? LIMIT 1",
            (pay_kode,)
        ))
        is_ap_payment = bool((pay.get('vendor_kode') or '').strip()) or has_ap_lines
        is_payroll = has_payroll_lines or (bool(pay.get('worker_kode')) and not is_ap_payment)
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

---

## Lampiran B — Isi Utuh `tests/test_wave2b1_sales_purchase_guards.py` (0 Panggilan `_seed_data`)

```python
from decimal import Decimal
import sqlite3
import pytest
from fastapi import HTTPException

from core.db_adapter import _SQLiteAdapter, db, invalidate_schema_cache
from core.version import SCHEMA_VERSION_INT
from migrations.runner import _create_database
from routes.direct_sales_api import (
    DirectSaleCreateBody,
    DirectSaleLineBody,
    create_direct_cash_sale,
)
from routes.purchase_api import (
    PaymentAllocation,
    PaymentOutBody,
    create_payment_out,
    void_payment_out,
)
from routes.sales_api import (
    PaymentInAllocation,
    PaymentInBody,
    create_payment_in,
    void_payment_in,
)


ACTOR_USER = {"username": "tester_w2b1"}


@pytest.fixture()
def clean_db(tmp_path, monkeypatch):
    db_path = tmp_path / "wave2b1_clean.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    invalidate_schema_cache()

    raw_conn = sqlite3.connect(str(db_path))
    raw_conn.execute("PRAGMA foreign_keys = OFF")
    adapter = _SQLiteAdapter(raw_conn)
    _create_database(adapter)
    raw_conn.commit()
    raw_conn.close()

    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO schema_version(version, notes) VALUES (?, ?)",
            (SCHEMA_VERSION_INT, "clean-ddl-wave2b1"),
        )
        c.execute(
            "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES (10000, 'TST', 'Cabang Uji', 1)"
        )
        settings_rows = [
            ("current_branch_id", "10000"),
            ("head_branch_id", "10000"),
            ("inv_enabled", "1"),
            ("status_pkp", "0"),
            ("akun_kas", "1100010"),
            ("akun_kas_kecil", "1125020"),
            ("akun_piutang", "1130010"),
            ("akun_hutang", "2200010"),
            ("akun_um_vendor", "1150010"),
            ("akun_pendapatan_utama", "4100010"),
        ]
        c.executemany("INSERT INTO settings(key, value) VALUES (?, ?)", settings_rows)

        c.executemany(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, urutan, is_active, branch_id) "
            "VALUES (?, ?, ?, ?, ?, ?, 1, 10000)",
            [
                (1, "ASET", "Aset", "D", "BS", 1),
                (2, "LIAB", "Liabilitas", "K", "BS", 2),
                (3, "PEND", "Pendapatan", "K", "PL", 3),
                (4, "BEBAN", "Beban/HPP", "D", "PL", 4),
            ],
        )
        c.executemany(
            "INSERT INTO coa(kode, nama, category_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES (?, ?, ?, 1, 0, 1, ?, 10000)",
            [
                ("1100010", "Kas Operasional", 1, "ROLE_CASH_PHYSICAL"),
                ("1125020", "Kas Kecil Pemegang", 1, "ROLE_ADVANCE_EMPLOYEE"),
                ("1130010", "Piutang Usaha", 1, "ROLE_AR"),
                ("1140010", "Persediaan Barang", 1, None),
                ("1150010", "Uang Muka Vendor", 1, None),
                ("2200010", "Hutang Dagang", 2, "ROLE_AP"),
                ("4100010", "Pendapatan Penjualan", 3, None),
                ("5100010", "Beban Pokok Penjualan", 4, None),
                ("6100010", "Beban Operasional", 4, None),
            ],
        )
        c.executemany(
            "INSERT INTO payment_methods(kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash) "
            "VALUES (?, ?, 1, ?, '', ?)",
            [
                ("TUNAI", "Tunai", "1100010", 0),
                ("KAS_KECIL", "Kas Kecil", "", 1),
                ("POTONG_DP", "Potong DP", "", 1),
            ],
        )
        c.executemany(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) "
            "VALUES (?, ?, ?, 3, 'monthly', ?, ?, 0, '', 1)",
            [
                ("sales_invoice", "Faktur Penjualan", "TSTSAL", "sales_invoices", "kode"),
                ("payment", "Pembayaran", "TSTPAY", "payment_in_header", "kode"),
                ("inv_movement", "Mutasi Stok", "TSTMOV", "inv_movements", "kode"),
            ],
        )
        c.execute(
            "INSERT INTO customers(kode, nama, is_active, branch_id) VALUES ('CUST-01', 'Pelanggan Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO vendors(kode, nama, is_active, branch_id) VALUES ('VND-01', 'Vendor Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO employees(kode, nama, is_active, branch_id) VALUES ('EMP-01', 'Pegawai Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO workers(kode, nama, is_active, branch_id) VALUES ('WRK-01', 'Tukang Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_categories(kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, is_active, branch_id) "
            "VALUES ('CAT-01', 'Barang Dagang', '1140010', '5100010', '4100010', 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_locations(kode, nama, is_active, branch_id) VALUES ('LOC-01', 'Gudang Uji', 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_items(kode, nama, jenis, category_kode, satuan, harga_beli_wa, is_active, branch_id) "
            "VALUES ('ITM-01', 'Kopi Uji', 'FISIK', 'CAT-01', 'KG', 5000000, 1, 10000)"
        )
        c.execute(
            "INSERT INTO inv_stock_balances(inv_item_kode, location_kode, branch_id, stok_qty) "
            "VALUES ('ITM-01', 'LOC-01', 10000, 10.0)"
        )
        c.execute(
            "INSERT INTO inv_valuation_balances(inv_item_kode, branch_id, qty_on_hand, inventory_value_sen) "
            "VALUES ('ITM-01', 10000, 10.0, 50000000)"
        )

    yield db_path
    invalidate_schema_cache()


def test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar(clean_db):
    pos_res = create_direct_cash_sale(
        DirectSaleCreateBody(
            tanggal="2026-10-10",
            customer_kode="CUST-01",
            payment_method_kode="TUNAI",
            location_kode="LOC-01",
            lines=[
                DirectSaleLineBody(
                    inv_item_kode="ITM-01",
                    nominal=Decimal("200000"),
                    qty=2.0,
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    pos_inv_kode = pos_res["kode"]
    pos_pay_kode = pos_res["payment_kode"]
    pos_jnl_kode = pos_res["journal_kode"]

    with pytest.raises(HTTPException) as exc_info:
        void_payment_in(pos_pay_kode, user=ACTOR_USER)
    assert exc_info.value.status_code == 400

    with db() as c:
        pay_row = c.execute(
            "SELECT status, anchor_1 FROM payment_in_header WHERE kode=?",
            (pos_pay_kode,),
        ).fetchone()
        inv_row = c.execute(
            "SELECT status, anchor_1 FROM sales_invoices WHERE kode=?",
            (pos_inv_kode,),
        ).fetchone()
        jnl_row = c.execute(
            "SELECT is_void FROM journal_header WHERE kode=?",
            (pos_jnl_kode,),
        ).fetchone()
        stk_row = c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-01' AND location_kode='LOC-01' AND branch_id=10000"
        ).fetchone()
        mv_row = c.execute(
            "SELECT status FROM inv_movements WHERE ref_dokumen=?",
            (f"POS-{pos_inv_kode}",),
        ).fetchone()

    assert pay_row["anchor_1"] == "DIRECT_CASH"
    assert pay_row["status"] == "POSTED"
    assert inv_row["status"] == "LUNAS"
    assert jnl_row["is_void"] == 0
    assert stk_row["stok_qty"] == 8.0
    assert mv_row["status"] == "POSTED"

    # Pelunasan AR reguler (non-DIRECT_CASH, non-DP) tetap dapat di-void normal
    with db() as c:
        c.execute(
            "INSERT INTO journal_header(kode, tanggal, modul, keterangan, source_type, source_kode, branch_id) "
            "VALUES ('JRN-AR-001', '2026-10-11', 'SALES', 'Faktur AR Uji', 'sales_invoices', 'SI-AR-001', 10000)"
        )
        c.executemany(
            "INSERT INTO journal_lines(header_kode, id, coa_kode, debit, kredit, customer_kode, branch_id) "
            "VALUES ('JRN-AR-001', ?, ?, ?, ?, 'CUST-01', 10000)",
            [
                (1, "1130010", 10000000, 0),
                (2, "4100010", 0, 10000000),
            ],
        )
        c.execute(
            "INSERT INTO sales_invoices(kode, tanggal, tanggal_jatuh, customer_kode, total_before_tax, total_tax, total, status, journal_kode, branch_id) "
            "VALUES ('SI-AR-001', '2026-10-11', '2026-10-11', 'CUST-01', 10000000, 0, 10000000, 'OUTSTANDING', 'JRN-AR-001', 10000)"
        )

    ar_res = create_payment_in(
        PaymentInBody(
            customer_kode="CUST-01",
            tanggal="2026-10-12",
            payment_method_kode="TUNAI",
            nominal_total=Decimal("100000"),
            lines=[
                PaymentInAllocation(
                    invoice_kode="SI-AR-001",
                    nominal_alokasi=Decimal("100000"),
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    ar_pay_kode = ar_res["kode"]
    ar_jnl_kode = ar_res["journal_kode"]

    void_res = void_payment_in(ar_pay_kode, user=ACTOR_USER)
    assert void_res == {"ok": True}

    with db() as c:
        ar_pay = c.execute("SELECT status FROM payment_in_header WHERE kode=?", (ar_pay_kode,)).fetchone()
        ar_inv = c.execute("SELECT status FROM sales_invoices WHERE kode='SI-AR-001'").fetchone()
        ar_jnl = c.execute("SELECT is_void FROM journal_header WHERE kode=?", (ar_jnl_kode,)).fetchone()
        rev_sum = c.execute(
            "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k "
            "FROM journal_lines WHERE header_kode=?",
            (f"REV-{ar_jnl_kode}",),
        ).fetchone()

    assert ar_pay["status"] == "VOID"
    assert ar_inv["status"] == "OUTSTANDING"
    assert ar_jnl["is_void"] == 1
    assert rev_sum["d"] == rev_sum["k"] == 10000000


def test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out(clean_db):
    with db() as c:
        c.executemany(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES (?, '2026-10-05', 'VND-01', ?, 0, ?, 'OUTSTANDING', 1, 10000)",
            [
                ("PI-DUP-001", 100000000, 100000000),
                ("PI-DUP-002", 50000000, 50000000),
            ],
        )

    # Skenario A: Duplikasi dengan total melebihi sisa hutang (over-alokasi)
    with pytest.raises(HTTPException) as exc_over:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-10",
                vendor_kode="VND-01",
                payment_method_kode="TUNAI",
                nominal_total=Decimal("1200000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("600000")),
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("600000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_over.value.status_code == 400

    # Skenario B: Duplikasi dengan spasi tepi (setelah trim tetap sama)
    with pytest.raises(HTTPException) as exc_trim:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-10",
                vendor_kode="VND-01",
                payment_method_kode="TUNAI",
                nominal_total=Decimal("400000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("200000")),
                    PaymentAllocation(invoice_kode=" PI-DUP-001 ", nominal_alokasi=Decimal("200000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_trim.value.status_code == 400

    # Skenario C: Duplikasi dengan total <= sisa hutang (tetap harus ditolak)
    with pytest.raises(HTTPException) as exc_under:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-10",
                vendor_kode="VND-01",
                payment_method_kode="TUNAI",
                nominal_total=Decimal("400000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("200000")),
                    PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("200000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_under.value.status_code == 400

    with db() as c:
        cnt_hdr = c.execute("SELECT COUNT(*) AS n FROM payment_out_header").fetchone()["n"]
        cnt_line = c.execute("SELECT COUNT(*) AS n FROM payment_out_lines").fetchone()["n"]
        cnt_jnl = c.execute("SELECT COUNT(*) AS n FROM journal_header").fetchone()["n"]
        pi1_status = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-DUP-001'").fetchone()["status"]
    assert cnt_hdr == 0
    assert cnt_line == 0
    assert cnt_jnl == 0
    assert pi1_status == "OUTSTANDING"

    # Skenario C: 2 faktur berbeda dalam 1 payload tetap berhasil normal
    ok_res = create_payment_out(
        PaymentOutBody(
            tanggal="2026-10-10",
            vendor_kode="VND-01",
            payment_method_kode="TUNAI",
            nominal_total=Decimal("1500000"),
            lines=[
                PaymentAllocation(invoice_kode="PI-DUP-001", nominal_alokasi=Decimal("1000000")),
                PaymentAllocation(invoice_kode="PI-DUP-002", nominal_alokasi=Decimal("500000")),
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    assert ok_res["ok"] is True
    with db() as c:
        st1 = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-DUP-001'").fetchone()["status"]
        st2 = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-DUP-002'").fetchone()["status"]
    assert st1 == "LUNAS"
    assert st2 == "LUNAS"


def test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff(clean_db):
    with db() as c:
        c.executemany(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES (?, '2026-10-01', 'VND-01', ?, 0, ?, 'OUTSTANDING', 1, 10000)",
            [
                ("PI-KK-001", 50000000, 50000000),
                ("PI-KK-002", 30000000, 30000000),
            ],
        )
        c.executemany(
            "INSERT INTO petty_cash(index_id, tanggal, tipe, employee_kode, nominal, status, is_void, is_active, branch_id) "
            "VALUES (?, ?, 'KELUAR', 'EMP-01', ?, 'OUTSTANDING', 0, 1, 10000)",
            [
                ("KK-A", "2026-10-02", 30000000),
                ("KK-B", "2026-10-15", 40000000),
            ],
        )

    # Pembayaran tgl 2026-10-08 sebesar Rp 500.000 dilarang menyedot Amplop B tgl 2026-10-15
    with pytest.raises(HTTPException) as exc_info:
        create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-08",
                vendor_kode="VND-01",
                employee_kode="EMP-01",
                payment_method_kode="KAS_KECIL",
                nominal_total=Decimal("500000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-KK-001", nominal_alokasi=Decimal("500000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
    assert exc_info.value.status_code == 400

    with db() as c:
        kk_a = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-A'").fetchone()["status"]
        kk_b = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-B'").fetchone()["status"]
        pcl_cnt = c.execute("SELECT COUNT(*) AS n FROM petty_cash_lines").fetchone()["n"]
    assert kk_a == "OUTSTANDING"
    assert kk_b == "OUTSTANDING"
    assert pcl_cnt == 0

    # Pembayaran tgl 2026-10-08 sebesar Rp 300.000 berhasil menyedot Amplop A saja
    ok_res = create_payment_out(
        PaymentOutBody(
            tanggal="2026-10-08",
            vendor_kode="VND-01",
            employee_kode="EMP-01",
            payment_method_kode="KAS_KECIL",
            nominal_total=Decimal("300000"),
            lines=[
                PaymentAllocation(invoice_kode="PI-KK-002", nominal_alokasi=Decimal("300000")),
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    assert ok_res["ok"] is True

    with db() as c:
        kk_a_after = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-A'").fetchone()["status"]
        kk_b_after = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-B'").fetchone()["status"]
        lines_a = c.execute("SELECT nominal FROM petty_cash_lines WHERE petty_cash_index_id='KK-A'").fetchall()
        lines_b = c.execute("SELECT nominal FROM petty_cash_lines WHERE petty_cash_index_id='KK-B'").fetchall()
    assert kk_a_after == "LUNAS"
    assert kk_b_after == "OUTSTANDING"
    assert len(lines_a) == 1 and lines_a[0]["nominal"] == 30000000
    assert len(lines_b) == 0


def test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll(clean_db):
    with db() as c:
        c.execute(
            "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
            "VALUES ('PI-WRK-001', '2026-10-05', 'VND-01', 25000000, 0, 25000000, 'OUTSTANDING', 1, 10000)"
        )
        c.execute(
            "INSERT INTO petty_cash(index_id, tanggal, tipe, worker_kode, nominal, status, is_void, is_active, branch_id) "
            "VALUES ('KK-WRK-01', '2026-10-02', 'KELUAR', 'WRK-01', 25000000, 'OUTSTANDING', 0, 1, 10000)"
        )

    ap_res = create_payment_out(
        PaymentOutBody(
            tanggal="2026-10-10",
            vendor_kode="VND-01",
            worker_kode="WRK-01",
            payment_method_kode="KAS_KECIL",
            nominal_total=Decimal("250000"),
            lines=[
                PaymentAllocation(invoice_kode="PI-WRK-001", nominal_alokasi=Decimal("250000")),
            ],
        ),
        idempotency_key=None,
        user=ACTOR_USER,
    )
    ap_pay_kode = ap_res["kode"]
    ap_jnl_kode = ap_res["journal_kode"]

    # Pembayaran AP sah via KAS_KECIL dengan pemegang Tukang wajib dapat di-void normal
    void_res = void_payment_out(ap_pay_kode, user=ACTOR_USER)
    assert void_res == {"ok": True}

    with db() as c:
        pay_row = c.execute("SELECT status FROM payment_out_header WHERE kode=?", (ap_pay_kode,)).fetchone()
        orig_jnl = c.execute("SELECT is_void FROM journal_header WHERE kode=?", (ap_jnl_kode,)).fetchone()
        rev_sum = c.execute(
            "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k "
            "FROM journal_lines WHERE header_kode=?",
            (f"REV-{ap_jnl_kode}",),
        ).fetchone()
        rev_pcl = c.execute(
            "SELECT no_nota, nominal FROM petty_cash_lines WHERE petty_cash_index_id='KK-WRK-01' AND no_nota=?",
            (f"REV-{ap_pay_kode}",),
        ).fetchone()
        kk_row = c.execute("SELECT status FROM petty_cash WHERE index_id='KK-WRK-01'").fetchone()
        pi_row = c.execute("SELECT status FROM purchase_invoices WHERE kode='PI-WRK-001'").fetchone()

    assert pay_row["status"] == "VOID"
    assert orig_jnl["is_void"] == 1
    assert rev_sum["d"] == rev_sum["k"] == 25000000
    assert rev_pcl is not None and rev_pcl["nominal"] == -25000000
    assert kk_row["status"] == "OUTSTANDING"
    assert pi_row["status"] == "OUTSTANDING"

    # Dokumen Payroll (memiliki baris payroll_payment_lines) tetap diblokir HTTP 400
    with db() as c:
        c.execute(
            "INSERT INTO cost_centers(kode, nama, branch_id) VALUES ('CC-01', 'Proyek Uji', 10000)"
        )
        c.execute(
            "INSERT INTO labor_groups(id, kode, nama, branch_id) VALUES (1, 'LG-01', 'Kelompok Uji', 10000)"
        )
        c.execute(
            "INSERT INTO labor_members(id, group_id, worker_kode, nama, branch_id) VALUES (1, 1, 'WRK-01', 'Tukang Uji', 10000)"
        )
        c.execute(
            "INSERT INTO upah_header(kode, tanggal, group_id, cost_center, status, branch_id) "
            "VALUES ('UPH-001', '2026-10-12', 1, 'CC-01', 'Posted', 10000)"
        )
        c.execute(
            "INSERT INTO upah_lines(header_kode, id, member_id, worker_kode, upah_pokok, branch_id) "
            "VALUES ('UPH-001', 1, 1, 'WRK-01', 30000000, 10000)"
        )
        c.execute(
            "INSERT INTO payment_out_header(kode, tanggal, worker_kode, payment_method_kode, nominal_total, status, branch_id) "
            "VALUES ('PAY-PRL-001', '2026-10-13', 'WRK-01', 'TUNAI', 30000000, 'POSTED', 10000)"
        )
        c.execute(
            "INSERT INTO payroll_payment_lines(header_kode, id, upah_header_kode, line_id, nominal, branch_id) "
            "VALUES ('PAY-PRL-001', 1, 'UPH-001', 1, 30000000, 10000)"
        )

    with pytest.raises(HTTPException) as exc_prl:
        void_payment_out("PAY-PRL-001", user=ACTOR_USER)
    assert exc_prl.value.status_code == 400

    with db() as c:
        prl_status = c.execute("SELECT status FROM payment_out_header WHERE kode='PAY-PRL-001'").fetchone()["status"]
    assert prl_status == "POSTED"
```

---

## Lampiran C — Output Mentah Penuh Eksekusi Pytest

### C.1 Foto Sebelum (Sebelum Perbaikan)
Perintah:
```powershell
py -m pytest tests/test_wave2b1_sales_purchase_guards.py -v
```
Output mentah penuh:
```text
Command exited with code 1.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 4 items

tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar FAILED [ 25%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out FAILED [ 50%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff FAILED [ 75%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll FAILED [100%]

================================== FAILURES ===================================
___ test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar ____

clean_db = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-328/test_o2c_c01_void_payment_in_r0/wave2b1_clean.db')

    def test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar(clean_db):
        pos_res = create_direct_cash_sale(
            DirectSaleCreateBody(
                tanggal="2026-10-10",
                customer_kode="CUST-01",
                payment_method_kode="TUNAI",
                location_kode="LOC-01",
                lines=[
                    DirectSaleLineBody(
                        inv_item_kode="ITM-01",
                        nominal=Decimal("200000"),
                        qty=2.0,
                    )
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
        pos_inv_kode = pos_res["kode"]
        pos_pay_kode = pos_res["payment_kode"]
        pos_jnl_kode = pos_res["journal_kode"]
    
>       with pytest.raises(HTTPException) as exc_info:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b1_sales_purchase_guards.py:167: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1140010' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '5100010' (Beban/HPP) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '1100010' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '4100010' (Pendapatan) normal balance KREDIT, tapi diisi DEBIT.
________ test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out ________

clean_db = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-328/test_p2p_03a_01_rejects_duplic0/wave2b1_clean.db')

    def test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out(clean_db):
        with db() as c:
            c.executemany(
                "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
                "VALUES (?, '2026-10-05', 'VND-01', ?, 0, ?, 'OUTSTANDING', 1, 10000)",
                [
                    ("PI-DUP-001", 100000000, 100000000),
                    ("PI-DUP-002", 50000000, 50000000),
                ],
            )
    
        # Skenario A: Duplikasi dengan total melebihi sisa hutang (over-alokasi)
>       with pytest.raises(HTTPException) as exc_over:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b1_sales_purchase_guards.py:268: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1100010' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '2200010' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
WARNING  core.journal_service:journal_service.py:387 COA '2200010' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
______ test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff ______

clean_db = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-328/test_p2p_03a_03_kas_kecil_auto0/wave2b1_clean.db')

    def test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff(clean_db):
        with db() as c:
            c.executemany(
                "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
                "VALUES (?, '2026-10-01', 'VND-01', ?, 0, ?, 'OUTSTANDING', 1, 10000)",
                [
                    ("PI-KK-001", 50000000, 50000000),
                    ("PI-KK-002", 30000000, 30000000),
                ],
            )
            c.executemany(
                "INSERT INTO petty_cash(index_id, tanggal, tipe, employee_kode, nominal, status, is_void, is_active, branch_id) "
                "VALUES (?, ?, 'KELUAR', 'EMP-01', ?, 'OUTSTANDING', 0, 1, 10000)",
                [
                    ("KK-A", "2026-10-02", 30000000),
                    ("KK-B", "2026-10-15", 40000000),
                ],
            )
    
        # Pembayaran tgl 2026-10-08 sebesar Rp 500.000 dilarang menyedot Amplop B tgl 2026-10-15
>       with pytest.raises(HTTPException) as exc_info:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave2b1_sales_purchase_guards.py:374: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1125020' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '2200010' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
_ test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll _

clean_db = WindowsPath('C:/Users/athia/AppData/Local/Temp/pytest-of-athia/pytest-328/test_p2p_03a_04_void_payment_o0/wave2b1_clean.db')

    def test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll(clean_db):
        with db() as c:
            c.execute(
                "INSERT INTO purchase_invoices(kode, tanggal, vendor_kode, total_before_tax, total_tax, total, status, is_active, branch_id) "
                "VALUES ('PI-WRK-001', '2026-10-05', 'VND-01', 25000000, 0, 25000000, 'OUTSTANDING', 1, 10000)"
            )
            c.execute(
                "INSERT INTO petty_cash(index_id, tanggal, tipe, worker_kode, nominal, status, is_void, is_active, branch_id) "
                "VALUES ('KK-WRK-01', '2026-10-02', 'KELUAR', 'WRK-01', 25000000, 'OUTSTANDING', 0, 1, 10000)"
            )
    
        ap_res = create_payment_out(
            PaymentOutBody(
                tanggal="2026-10-10",
                vendor_kode="VND-01",
                worker_kode="WRK-01",
                payment_method_kode="KAS_KECIL",
                nominal_total=Decimal("250000"),
                lines=[
                    PaymentAllocation(invoice_kode="PI-WRK-001", nominal_alokasi=Decimal("250000")),
                ],
            ),
            idempotency_key=None,
            user=ACTOR_USER,
        )
        ap_pay_kode = ap_res["kode"]
        ap_jnl_kode = ap_res["journal_kode"]
    
        # Pembayaran AP sah via KAS_KECIL dengan pemegang Tukang wajib dapat di-void normal
>       void_res = void_payment_out(ap_pay_kode, user=ACTOR_USER)

tests\test_wave2b1_sales_purchase_guards.py:456: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

pay_kode = 'TSTPAY-2610-001', user = {'username': 'tester_w2b1'}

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
>               raise HTTPException(
                    400,
                    "Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian."
                )
E               fastapi.exceptions.HTTPException: 400: Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian.

routes\purchase_api.py:1648: HTTPException
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '1125020' (Aset) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:387 COA '2200010' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py", line 1648, in void_payment_out
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 400: Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar
FAILED tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out
FAILED tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff
FAILED tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll
====================== 4 failed, 1070 warnings in 55.96s ======================
```

### C.2 Foto Sesudah (Setelah Perbaikan)
Perintah:
```powershell
py -m pytest tests/test_wave2b1_sales_purchase_guards.py -v
```
Output mentah penuh:
```text
Command exited with code 0.

Command output:
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 4 items

tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar PASSED [ 25%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out PASSED [ 50%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff PASSED [ 75%]
tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
PASSED tests/test_wave2b1_sales_purchase_guards.py::test_o2c_c01_void_payment_in_rejects_direct_cash_and_allows_regular_ar
PASSED tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_01_rejects_duplicate_invoice_kode_in_payment_out
PASSED tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_03_kas_kecil_autodrain_respects_envelope_date_cutoff
PASSED tests/test_wave2b1_sales_purchase_guards.py::test_p2p_03a_04_void_payment_out_allows_ap_worker_kas_kecil_and_blocks_payroll
================= 4 passed, 1070 warnings in 64.26s (0:01:04) =================
```
