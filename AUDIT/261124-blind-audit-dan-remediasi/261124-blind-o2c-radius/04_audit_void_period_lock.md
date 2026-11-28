# AUDIT RADIUS 04: MEKANISME PEMBATALAN (VOID / REVERSAL), KUNCI PERIODE, PSAK 25 LINTAS TAHUN & CUT-OFF TUTUP BUKU (SELURUH PILAR O2C)
**Target Berkas:** `audit_reports/blind_o2c_radius/04_audit_void_period_lock.md`  
**Domain:** Order-to-Cash (O2C) / Revenue & Receivables Cycle — Financial Integrity, Period Closing & Reversals  
**Modul Terdampak:** `M-001` (Bagan Akun/COA), `M-006` (Period Lock & Annual Closing), `M-007` (Kwitansi & Termin Proyek), `M-008` (Faktur Komersial & Kasir POS), `M-009` (Uang Muka Pelanggan / Customer DP)  
**Tabel Database Terkait:** `journal_header`, `journal_lines`, `period_lock`, `annual_closings`, `kwitansi`, `sales_invoices`, `payment_in_header`, `payment_in_lines`, `inv_movements`, `inv_movement_lines`, `inv_stock_balances`, `inv_lots`, `inv_valuation_balances`, `tax_ledger_entries`, `bank_statements`  
**Status Audit:** STRICT READ-ONLY / EVIDENCE-FIRST (Tanpa Mutasi Database & Tanpa Modifikasi Kode Aplikasi)  
**Tanggal Evaluasi:** 2026-11-23  

---

## BAGIAN 1 — BUKTI INTEGRITAS AWAL (SHA256 DB PRODUCTION SEBELUM)

Pemeriksaan integritas kriptografis fisik berkas database produksi `dbx/coffee - REMBRANDT.db` sebelum audit dimulai menghasilkan checksum SHA256 yang identik dengan baseline otorisasi `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`:

```text
Algorithm       Hash                                                                   Path
---------       ----                                                                   ----
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Sistem beroperasi dalam mode pembacaan biner murni (`file:dbx/coffee - REMBRANDT.db?mode=ro`, `uri=True`). Tidak ada mutasi skema (DBV-87 terkunci) dan tidak ada modifikasi data produksi selama audit berlangsung.

---

## BAGIAN 2 — BEDAH VERBATIM MESIN JURNAL BALIK & KUNCI PERIODE (`core/journal_service.py`, `check_period_lock`, `routes/period_routes.py`)

### 1. Mesin Inti Pembalikan Jurnal (`core/journal_service.py:void_journal`)
Implementasi fungsi `void_journal` merupakan gerbang tunggal pembatalan transaksi finansial di Buku Besar Umum (GL). Fungsi ini sepenuhnya non-destructive (append-only reversing entry) tanpa eksekusi `DELETE`:

```python
# File: core/journal_service.py | Baris: 77-280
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
        raise HTTPException(400, f"Integritas Ditolak: Jurnal '{no_dokumen}' sudah direkonsiliasi pada Mutasi Bank '{locked_bs['index_id']}'. Batalkan rekonsiliasi terlebih dahulu sebelum melakukan Void.")

    # 4. Double Reversal Guard
    c.execute("SELECT kode FROM journal_header WHERE kode = ?", (rev_dokumen,))
    check_rev = c.fetchone()
    if check_rev:
        raise HTTPException(400, f"Dokumen '{no_dokumen}' sudah pernah dibatalkan oleh '{rev_dokumen}'.")

    # 5. Fetch original lines — jurnal nol baris = no-op (F1)
    c.execute("SELECT * FROM journal_lines WHERE header_kode = ?", (orig_header['kode'],))
    orig_lines = c.fetchall()
    if not orig_lines:
        # F1: jurnal nol baris bersifat nihil secara double-entry — tidak ada
        # yang dibalik. Selalu no-op (bukan error), tanpa tergantung flag.
        return ""

    # 6. Phase 3.3 — Cross-fiscal-year guard (PSAK 25 prior-period adjustment)
    rev_date_clean = (reversal_date or "").strip() if reversal_date is not None else ""
    if rev_date_clean:
        try:
            eff_date = datetime.strptime(rev_date_clean, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                400,
                f"Format tanggal pembatalan tidak valid: '{reversal_date}'. Gunakan format YYYY-MM-DD."
            )
        orig_tanggal = str(orig_header['tanggal'])[:10]
        if eff_date < orig_tanggal:
            raise HTTPException(
                400,
                f"Tanggal pembatalan ({eff_date}) tidak boleh mendahului tanggal jurnal asli ({orig_tanggal})."
            )
    else:
        eff_date = get_current_date_str()

    orig_year = str(orig_header['tanggal'])[:4]
    current_year = eff_date[:4]
    cross_year = (orig_year != current_year)

    if cross_year and not cross_year_approved:
        raise HTTPException(
            403,
            f"Void lintas tahun fiskal memerlukan otorisasi manajerial "
            f"(PSAK 25 - Koreksi Periode Sebelumnya). "
            f"Dokumen '{no_dokumen}' berasal dari tahun {orig_year}, "
            f"tahun berjalan {current_year}."
        )

    # 7. Enforce Period Lock on Both Original Document and Effective Reversal Date
    _check_period_lock(c, str(orig_header['tanggal'])[:10])
    _check_period_lock(c, eff_date)

    # 8. Build Reversal Lines
    # For cross-year void: PL lines are rerouted through Retained Earnings (PSAK 25).
    # BS lines are reversed as-is in both cases. Intra-year: all lines reversed as-is.
    if cross_year and cross_year_approved:
        from core.settings import get_entity_legal_type, require_setting, assert_leaf_coa
        entity_legal_type = get_entity_legal_type(c)
        if entity_legal_type == 'PRIBADI':
            re_kode = require_setting(c, 'akun_modal_pemilik', 'Modal Pemilik')
            assert_leaf_coa(c, re_kode, 'Modal Pemilik')
        else:
            re_kode = require_setting(c, 'akun_laba_ditahan', 'Laba Ditahan')
            assert_leaf_coa(c, re_kode, 'Laba Ditahan')

        # Get report_type for all unique COA codes in the original lines
        unique_coa = list({l['coa_kode'] for l in orig_lines})
        placeholders = ','.join(['?'] * len(unique_coa))
        coa_rows = c.execute(
            f"SELECT c.kode, cat.report_type "
            f"FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
            f"WHERE c.kode IN ({placeholders})",
            tuple(unique_coa)
        ).fetchall()
        report_type_map = {r['kode']: r['report_type'] for r in coa_rows}

        rev_lines = []
        for l in orig_lines:
            rt = report_type_map.get(l['coa_kode'])
            if rt is None:
                # D3: fail-closed — unknown/inactive COA must not silently route as BS.
                raise HTTPException(
                    400,
                    f"Void lintas tahun: COA '{l['coa_kode']}' tidak ditemukan atau tidak aktif "
                    f"di master akun cabang ini. Tidak dapat menentukan jenis laporan (BS/PL). "
                    f"Hubungi Admin untuk memeriksa master akun sebelum melanjutkan."
                )
            if rt == 'PL':
                # PSAK 25: PL side goes through Retained Earnings; dimension fields zeroed
                rev_lines.append(JournalLine(
                    coa_kode=re_kode,
                    debit=from_sen(l['kredit']),
                    kredit=from_sen(l['debit']),
                    keterangan=f"[KOREKSI TAHUN SEBELUMNYA] {l['keterangan'] or ''} (Ref: {no_dokumen} COA:{l['coa_kode']})",
                    cost_center='',
                    customer_kode='',
                    vendor_kode='',
                    employee_kode='',
                    worker_kode=''
                ))
            else:
                # BS: reversed as-is
                rev_lines.append(JournalLine(
                    coa_kode=l['coa_kode'],
                    debit=from_sen(l['kredit']),
                    kredit=from_sen(l['debit']),
                    keterangan=l['keterangan'],
                    cost_center=l['cost_center'],
                    customer_kode=l['customer_kode'],
                    vendor_kode=l['vendor_kode'],
                    employee_kode=l['employee_kode'],
                    worker_kode=l['worker_kode']
                ))
    else:
        # Intra-year: all lines reversed as-is (existing correct behavior — unchanged)
        rev_lines = []
        for l in orig_lines:
            rev_lines.append(JournalLine(
                coa_kode=l['coa_kode'],
                debit=from_sen(l['kredit']),
                kredit=from_sen(l['debit']),
                keterangan=l['keterangan'],
                cost_center=l['cost_center'],
                customer_kode=l['customer_kode'],
                vendor_kode=l['vendor_kode'],
                employee_kode=l['employee_kode'],
                worker_kode=l['worker_kode']
            ))

    rev_payload = JournalPayload(
        tanggal=eff_date,
        no_dokumen=rev_dokumen,
        modul=orig_header['modul'],
        lines=rev_lines,
        keterangan=f"[REVERSAL] {reason} (Ref: {no_dokumen})",
        source_type='reversal',
        source_kode=orig_header['kode'],
        created_by=void_by,
        reversal_of_kode=orig_header['kode']
    )

    # 9. Phase 3.2 — Guard-before-write: UPDATE void_at BEFORE write_journal
    # Eliminates orphan-reversal hazard (was: write first, then update).
    # F-13 (TASK-02, 2026-09-23): SET is_void=1 — kolom fisik wajib ikut
    # ditandai, bukan hanya metadata void_at/void_by/void_reason. Tanpa ini
    # checklist Trial Balance (filter jh.is_void=0 di routes/period_routes.py)
    # dan kueri sistem lain tetap menganggap jurnal aktif selamanya.
    now = get_current_time_str()
    c.execute(
        "UPDATE journal_header "
        "SET is_void=1, void_at=?, void_by=?, void_reason=? "
        "WHERE kode=? AND is_void=0",
        (now, void_by, reason, no_dokumen),
    )
    if c.rowcount != 1:
        raise HTTPException(400, f"Jurnal '{no_dokumen}' tidak dapat ditandai void atau sudah di-void.")

    # 10. Write Reversal (passes through _validate and _insert) — LAST
    rev_hid = write_journal(c, rev_payload)

    return rev_hid
```

### 2. Pemeriksaan Kunci Periode (`core/utils/__init__.py:check_period_lock`)
Pemeriksaan kunci periode dievaluasi secara terpusat, deterministik (*fail-closed*), dan terisolasi per-cabang:

```python
# File: core/utils/__init__.py | Baris: 60-88
def is_period_locked(c, tanggal: str) -> bool:
    _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return False`
    periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
    from core.settings import get_current_branch_id
    branch_id = get_current_branch_id(c)
    row = c.execute(
        "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
    ).fetchone()
    if row and row["status"] in ("LOCKED", "PENDING_APPROVAL"):
        return True
    return False


def check_period_lock(c, tanggal: str):
    _require_iso_date(tanggal)          # Phase 1: fail-closed — was: `if not tanggal: return`
    periode = str(tanggal)[:7]          # Safe: guaranteed YYYY-MM-DD after validation
    from core.settings import get_current_branch_id
    branch_id = get_current_branch_id(c)
    c.lock_transaction_key(f"accounting-period:{branch_id}:{periode}")
    if is_period_locked(c, tanggal):
        row = c.execute(
            "SELECT status FROM period_lock WHERE periode=? AND branch_id=?", (periode, branch_id)
        ).fetchone()
        status_val = row["status"] if row else "LOCKED"
        raise HTTPException(
            status_code=400,
            detail=f"Periode {periode} (Cabang {branch_id}) sudah ditutup ({status_val}). Transaksi tidak diizinkan."
        )
```

### 3. Validasi Batas Tanggal Cut-Off pada Penguncian Periode (`routes/period_routes.py`)
Kunci periode bulanan memvalidasi batas kalender (bulan berjalan/masa depan dilarang ditutup) serta urutan sekuensial:

```python
# File: routes/period_routes.py | Baris: 79-87, 1164-1175
    # 0. Validasi Batas Kalender Periode (Bulan berjalan atau masa depan dilarang tutup buku)
    from core.time_helper import get_current_date_str
    current_month = get_current_date_str()[:7]
    if not skip_calendar_guard and periode >= current_month:
        blockers.append(
            f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
            f"Tutup buku bulanan hanya dapat dilakukan setelah masa periode berakhir (maksimal periode bulan sebelumnya)."
        )

# Pada endpoint /approve:
        current_month = get_current_date_str()[:7]
        if periode >= current_month:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Prosedur Tutup Buku: Periode {periode} adalah bulan berjalan atau masa depan yang belum berakhir. "
                    f"Persetujuan tutup buku hanya dapat dilakukan setelah masa periode berakhir secara kalender."
                )
            )
```

---

## BAGIAN 3 — BEDAH VERBATIM SELURUH HANDLER VOID O2C & CEK UI

### 1. Pembatalan Kwitansi Proyek (`routes/contractor_billing_api.py:void_contractor_billing`)
Handler menangani pembatalan bertipe `RETENSI` maupun `TERMIN` resmi:

```python
# File: routes/contractor_billing_api.py | Baris: 2118-2412
@router.post("/api/sales/contractor-billings/{kode}/void")
def void_contractor_billing(
    kode: str,
    body: VoidContractorBillingBody,
    user: dict = Depends(get_current_user),
):
    actor = user.get("username", "system") if isinstance(user, dict) else "system"
    with db() as c:
        c.lock_transaction_key(f"kwt_lock_{kode}")
        branch_id = get_current_branch_id(c)

        # 1. Fetch dokumen kwitansi
        inv = row(c.execute(
            "SELECT * FROM kwitansi WHERE kode = ?",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")

        if inv["branch_id"] != branch_id:
            raise HTTPException(403, f"Kwitansi termin '{kode}' tidak ditemukan pada cabang aktif.")

        # Guard: Sudah di-void
        if inv["status"] == "VOID" or inv["status"] == TransactionStatus.VOID.value:
            raise HTTPException(400, f"Kwitansi termin '{kode}' sudah dibatalkan (VOID) sebelumnya.")

        if inv["status"] != "POSTED":
            raise HTTPException(
                400,
                f"Hanya kwitansi termin resmi berstatus 'POSTED' yang dapat dibatalkan via VOID (Status: {inv['status']}). "
                "Untuk draf sementara (DFT-...), gunakan menu Hapus Draf.",
            )

        orig_journal_kode = (inv.get("journal_kode") or "").strip()
        if not orig_journal_kode:
            raise HTTPException(
                400,
                f"Kwitansi termin '{kode}' berstatus POSTED tetapi tidak memiliki journal_kode sumber. "
                "Pembatalan ditolak (fail-closed)."
            )

        # 2. Guard: Cek pelunasan kas/bank aktif dan alokasi DP lanjutan
        active_settlement = c.execute(
            """SELECT COUNT(*) as cnt FROM payment_in_lines pl
               JOIN payment_in_header ph ON pl.header_kode = ph.kode
               WHERE (pl.sales_invoice_kode = ? OR pl.link_01 = ?)
                 AND ph.branch_id = ?
                 AND UPPER(COALESCE(ph.status, '')) <> 'VOID'
                 AND NOT (
                     COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                     OR (COALESCE(ph.anchor_1, '') = 'DP'
                         AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                 )""",
            (kode, kode, branch_id),
        ).fetchone()["cnt"]

        if active_settlement > 0:
            raise HTTPException(
                400,
                "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki transaksi pembayaran/pelunasan bank atau alokasi DP lanjutan yang aktif. "
                "Batalkan penerimaan pelunasan bank atau alokasi DP terlebih dahulu sebelum membatalkan kwitansi termin.",
            )

        # Guard: Mutasi Bank (Bank Statements)
        bank_stmt_count = c.execute(
            "SELECT COUNT(*) as cnt FROM bank_statements WHERE ref_kode = ? AND branch_id = ?",
            (kode, branch_id),
        ).fetchone()["cnt"]
        if bank_stmt_count > 0:
            raise HTTPException(
                400,
                "Kwitansi termin tidak dapat dibatalkan karena sudah memiliki mutasi bank aktif yang tertaut. "
                "Batalkan pelunasan Bank terlebih dahulu.",
            )

        # Guard Setoran Pajak Komersial (T-14 / K-17)
        from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
        assert_commercial_tax_not_settled(
            c,
            branch_id,
            no_dokumen=kode,
            tanggal=str(inv.get("tanggal") or ""),
            has_ppn=(int(inv.get("ppn_sen") or 0) > 0),
            affects_umkm=(str(inv.get("tipe") or "").upper() in ("TERMIN", "LANGSUNG")),
        )

        # 3. Validasi tanggal void (format YYYY-MM-DD jika diisi; period lock & PSAK 25 ditegakkan di void_journal)
        raw_tgl_void = (body.tanggal_void or "").strip()
        if raw_tgl_void:
            try:
                tgl_void = datetime.strptime(raw_tgl_void, "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                raise HTTPException(
                    400,
                    f"Format tanggal_void tidak valid: '{body.tanggal_void}'. Gunakan format YYYY-MM-DD."
                )
            reversal_date_arg: Optional[str] = tgl_void
        else:
            tgl_void = get_current_date_str()
            reversal_date_arg = None

        # ── CABANG 1: Dokumen adalah Pencairan Retensi (tipe = 'RETENSI') ───
        if inv["tipe"] == "RETENSI":
            source_kw_kode = inv.get("source_kwitansi_kode") or inv.get("link_01") or ""

            # Bukukan Jurnal Pembalik via gateway resmi void_journal (PSAK 25 + period lock + guard-before-write)
            rev_jnl_kode = void_journal(
                c,
                no_dokumen=orig_journal_kode,
                reason=f"Pembatalan (VOID) Klaim Retensi {kode} — {body.alasan.strip()}",
                void_by=actor,
                cross_year_approved=False,
                reversal_date=reversal_date_arg,
            )

            # Update kwitansi status menjadi VOID
            c.execute(
                """UPDATE kwitansi
                   SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
                       void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
                       updated_at = CURRENT_TIMESTAMP, updated_by = ?
                   WHERE kode = ? AND status = 'POSTED'""",
                (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"Klaim retensi '{kode}' sudah dibatalkan secara konkuren.")

            # Reversal audit trail subledger pajak saat klaim retensi di-void (non-destructive)
            reverse_tax_ledger_entries(
                c,
                modul_sumber_in=("contractor_billing_retention",),
                branch_id=branch_id,
                no_dokumen=kode,
                reversal_ref=rev_jnl_kode,
                created_by=actor,
            )

            # Pulihkan status kwitansi termin induk sumber berdasarkan sisa retensi aktif
            if source_kw_kode:
                src_row = row(c.execute(
                    "SELECT retensi_potongan_sen FROM kwitansi WHERE kode = ? AND branch_id = ?",
                    (source_kw_kode, branch_id),
                ).fetchone())
                src_retensi_sen = int(src_row.get("retensi_potongan_sen") or 0) if src_row else 0
                remaining_claimed_sen = _get_active_retention_claimed_sen(c, source_kw_kode, branch_id)
                restored_flag = 1 if (src_retensi_sen > 0 and remaining_claimed_sen >= src_retensi_sen) else 0
                c.execute(
                    "UPDATE kwitansi SET is_retensi_claimed = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?",
                    (restored_flag, actor, source_kw_kode),
                )

            write_audit(
                c,
                table="kwitansi",
                record_id=kode,
                action="UPDATE",
                old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
                new_value={"status": "VOID", "reversal_journal_kode": rev_jnl_kode, "void_reason": body.alasan.strip()},
                user=actor,
            )

            return {
                "status": "success",
                "message": (
                    f"Dokumen pencairan retensi '{kode}' berhasil dibatalkan (VOID). "
                    f"Saldo retensi pada kwitansi termin '{source_kw_kode}' telah dipulihkan."
                ),
                "kode": kode,
                "status_billing": "VOID",
                "reversal_journal_kode": rev_jnl_kode,
                "source_invoice_kode": source_kw_kode,
            }

        # ── CABANG 2: Dokumen adalah Kwitansi Termin Biasa ('TERMIN' / 'LANGSUNG') ──
        # [HIGH-1 Guard VOID]: Selalu cek dokumen RETENSI aktif tanpa bergantung pada flag is_retensi_claimed
        active_ret_claim = c.execute(
            "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'",
            (kode, branch_id),
        ).fetchone()
        if active_ret_claim:
            ret_claim_kode = active_ret_claim["kode"]
            raise HTTPException(
                400,
                f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena retensinya telah dicairkan "
                f"pada dokumen '{ret_claim_kode}'. "
                f"Batalkan terlebih dahulu dokumen klaim retensi '{ret_claim_kode}' sebelum membatalkan kwitansi termin ini."
            )

        # [CRITICAL-1b Guard DP RESOLVED/VOID — WAJIB SEBELUM void_journal]
        affected_dp_rows = rows(c.execute(
            """SELECT DISTINCT ph.kode, ph.status, ph.anchor_2
               FROM payment_in_lines pl
               JOIN payment_in_header ph ON pl.header_kode = ph.kode
               WHERE (pl.link_01 = ? OR pl.sales_invoice_kode = ?)
                 AND ph.branch_id = ?
                 AND ph.anchor_1 = 'DP'
                 AND (
                     COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
                     OR (COALESCE(ph.anchor_1, '') = 'DP'
                         AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
                 )""",
            (kode, kode, branch_id),
        ).fetchall())

        for dp_row in affected_dp_rows:
            dp_status = str(dp_row.get("status") or "").strip().upper()
            dp_anchor2 = str(dp_row.get("anchor_2") or "").strip().upper()
            if dp_status == "VOID" or dp_anchor2 == "RESOLVED":
                raise HTTPException(
                    409,
                    f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena dokumen uang muka (DP) terkait "
                    f"'{dp_row['kode']}' berstatus '{dp_status}' / '{dp_anchor2}'. "
                    "Membatalkan kwitansi ini dapat memicu saldo hantu pada subledger DP."
                )

        # 5. Bukukan Jurnal Pembalik ke GL via void_journal (PSAK 25 + period lock + guard-before-write)
        rev_jnl_kode = void_journal(
            c,
            no_dokumen=orig_journal_kode,
            reason=f"Pembatalan (VOID) Kwitansi Termin {kode} — {body.alasan.strip()}",
            void_by=actor,
            cross_year_approved=False,
            reversal_date=reversal_date_arg,
        )

        # 6. Update Status Dokumen Kwitansi menjadi 'VOID'
        c.execute(
            """UPDATE kwitansi
               SET status = 'VOID', anchor_2 = 'VOID', reversal_journal_kode = ?,
                   void_at = CURRENT_TIMESTAMP, void_by = ?, void_reason = ?,
                   updated_at = CURRENT_TIMESTAMP, updated_by = ?
               WHERE kode = ? AND status = 'POSTED'""",
            (rev_jnl_kode, actor, body.alasan.strip(), actor, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Kwitansi '{kode}' sudah dibatalkan secara konkuren.")

        # 7. Pemulihan Subledger Uang Muka (DP) Klien (seluruhnya sudah dijamin non-VOID & non-RESOLVED)
        affected_headers = [r["kode"] for r in affected_dp_rows]
        if affected_headers:
            # Pertahankan baris payment_in_lines sebagai jejak audit non-destructive;
            # status kwitansi yang kini 'VOID' mengecualikan amortisasi pada seluruh agregasi saldo DP.
            for dp_hdr_kode in affected_headers:
                c.execute(
                    "UPDATE payment_in_header SET anchor_2 = 'OPEN' "
                    "WHERE kode = ? AND branch_id = ? AND UPPER(COALESCE(status, '')) <> 'VOID' AND UPPER(COALESCE(anchor_2, '')) <> 'RESOLVED'",
                    (dp_hdr_kode, branch_id),
                )

        # 8. Reversal audit trail subledger pajak saat kwitansi termin di-void (non-destructive)
        reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("contractor_billing",),
            branch_id=branch_id,
            no_dokumen=kode,
            reversal_ref=rev_jnl_kode,
            created_by=actor,
        )

        # 9. Audit Trail
        write_audit(
            c,
            table="kwitansi",
            record_id=kode,
            action="UPDATE",
            old_value={"status": inv["status"], "journal_kode": inv.get("journal_kode")},
            new_value={
                "status": "VOID",
                "reversal_journal_kode": rev_jnl_kode,
                "reason": body.alasan.strip(),
                "void_date": tgl_void,
            },
            user=actor,
        )

        return {
            "status": "success",
            "message": f"Kwitansi termin '{kode}' berhasil dibatalkan (VOID). Jurnal pembalik '{rev_jnl_kode}' telah dibukukan ke GL dan saldo DP Klien telah dipulihkan.",
            "kode": kode,
            "status_billing": "VOID",
            "reversal_journal_kode": rev_jnl_kode,
        }
```

### 2. Pembatalan Faktur Komersial (`routes/sales_api.py:void_invoice`)
```python
# File: routes/sales_api.py | Baris: 1087-1209
@router.delete("/sales/invoices/{inv_kode}")
def void_invoice(inv_kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        inv = row(c.execute("SELECT * FROM sales_invoices WHERE kode=?", (inv_kode,)).fetchone())
        if not inv:
            raise HTTPException(404, "Invoice tidak ditemukan")

        # ── GUARD: Cross-Branch Void Prevention ──────────────────────────────
        current_branch = get_current_branch_id(c)
        if inv.get('branch_id', current_branch) != current_branch:
            raise HTTPException(
                403,
                "Otorisasi ditolak. Invoice ini milik cabang lain dan tidak dapat di-void dari node ini."
            )
        # ────────────────────────────────────────────────────────────────────

        if inv['status'] != 'DRAFT':
            check_period_lock(c, inv['tanggal'])
        if inv['status'] == TransactionStatus.VOID.value:
            raise HTTPException(400, "Invoice sudah di-void")
        if inv['status'] in (TransactionStatus.PARTIAL.value, TransactionStatus.LUNAS.value):
            raise HTTPException(400, "Tidak bisa void invoice yang sudah ada pembayaran. Void pembayaran dulu.")

        settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_in_lines pl JOIN payment_in_header ph ON pl.header_kode = ph.kode WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID'", (inv_kode,))
        if settlement_count > 0:
            raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")

        # ── GUARD: Hanging Settlement Liability ──────────────────────────────
        bank_settlement_count = _scalar(c, "SELECT COUNT(*) FROM bank_statements WHERE ref_kode=?", (inv_kode,))
        if bank_settlement_count > 0:
            raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.")

        # [OVERRIDE FROZEN FILE — TIKET T-14 K-17: Guard Void Hulu Setoran Pajak Komersial]
        from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
        has_ppn_ledger = bool(_scalar(
            c,
            "SELECT 1 FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
            (inv_kode, current_branch),
        ))
        assert_commercial_tax_not_settled(
            c,
            current_branch,
            no_dokumen=inv_kode,
            tanggal=str(inv.get("tanggal") or ""),
            has_ppn=has_ppn_ledger,
            affects_umkm=(inv.get("status") != "DRAFT"),
        )


        # ── GUARD A: Cek jurnal lanjutan aktif dari movement terkait ──────
        active_followup_journals = _scalar(c,
            """SELECT COUNT(*) FROM journal_header
               WHERE source_type = 'inv_movements'
                 AND source_kode IN (
                     SELECT kode FROM inv_movements
                     WHERE ref_dokumen = ?
                 )
                 AND is_void = 0""",
            (f"INV-{inv_kode}",)
        )
        if active_followup_journals > 0:
            raise HTTPException(400,
                "Void gagal: invoice ini sudah memiliki jurnal lanjutan "
                "yang aktif. Void jurnal terkait terlebih dahulu."
            )

        # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
        movements_to_void = rows(
            c.execute(
                "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED'",
                (f"INV-{inv_kode}",)
            ).fetchall()
        )
        for mv in movements_to_void:
            # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 29 / BUG K-1]
            # FIX: _void_movement_core mewajibkan positional argument 'branch_id'.
            # Tanpa passing branch_id, void sales invoice ber-pergerakan barang crash
            # dengan TypeError (HTTP 500). Diselaraskan dengan routes/purchase_api.py:841.
            _void_movement_core(
                c,
                movement_kode=mv["kode"],
                void_reason=f"Cascade void dari invoice {inv['kode']}",
                branch_id=inv.get('branch_id', current_branch),
                void_by=actor,
                allow_source_cascade=True
            )

        rev_jnl_kode = ""
        if inv['journal_kode']:
            rev_jnl_kode = void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)

        # [OVERRIDE FROZEN FUNCTION: void_invoice — T-07 K-10 Append-Only Tax Ledger Reversal]
        # Netralisir residu subledger pajak secara non-destructive (tanpa DELETE FROM).
        tax_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("sales",),
            branch_id=current_branch,
            no_dokumen=inv_kode,
            reversal_ref=rev_jnl_kode or inv_kode,
            created_by=actor,
        )
        tax_dp_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("customer_dp_apply",),
            branch_id=current_branch,
            link_01=inv_kode,
            reversal_ref=rev_jnl_kode or inv_kode,
            created_by=actor,
        )
        all_tax_reversed = tax_rows_reversed + tax_dp_rows_reversed

        now = get_current_time_str()
        c.execute(
            "UPDATE sales_invoices SET status=?, updated_at=?, updated_by=? WHERE kode=?",
            (TransactionStatus.VOID.value, now, actor, inv_kode)
        )
        write_audit(c, table='sales_invoices', record_id=inv_kode, action='UPDATE',
                    old_value={**inv, "tax_ledger_entries_reversed": all_tax_reversed}, user=actor)
    return {"ok": True}
```

### 3. Pembatalan Pelunasan Piutang (`routes/sales_api.py:void_payment_in`)
```python
# File: routes/sales_api.py | Baris: 1637-1744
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
        if str(pay.get("anchor_1") or "").strip().upper() == "DP":
            raise HTTPException(
                400,
                "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. "
                "Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP."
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

### 4. Pembatalan Penjualan Kas Langsung POS (`routes/direct_sales_api.py:void_direct_cash_sale`)
```python
# File: routes/direct_sales_api.py | Baris: 896-1018
@router.post("/sales/direct-cash/{kode}/void")
def void_direct_cash_sale(
    kode: str,
    reason: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
):
    """
    Membatalkan (VOID) penjualan kas langsung secara utuh:
    - Membatalkan jurnal transaksi (void_journal).
    - Mengembalikan stok fisik & valuasi persediaan (_void_movement_core).
    - Membatalkan sales_invoices dan linked payment_in_header.
    - Mereversal rekaman ledger pajak secara non-destructive (tax_ledger_entries).
    """
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"direct-sale:{kode}")
        actor = user.get("username", "system") if isinstance(user, dict) else "system"

        inv = row(c.execute(
            "SELECT * FROM sales_invoices WHERE kode = ? AND anchor_1 = 'DIRECT_CASH'",
            (kode,)
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Penjualan langsung '{kode}' tidak ditemukan.")

        if inv.get("branch_id") != branch_id:
            raise HTTPException(403, "Otorisasi ditolak. Dokumen milik cabang lain.")

        if inv.get("status") == TransactionStatus.VOID.value:
            raise HTTPException(400, "Dokumen sudah berstatus VOID.")

        # Period Lock Guard
        check_period_lock(c, inv["tanggal"])

        # Guard Setoran Pajak Komersial (T-14 / K-17)
        from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
        has_ppn_ledger = bool(_scalar(
            c,
            "SELECT 1 FROM tax_ledger_entries "
            "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'sales' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
            (kode, branch_id),
        ))
        assert_commercial_tax_not_settled(
            c,
            branch_id,
            no_dokumen=kode,
            tanggal=str(inv.get("tanggal") or ""),
            has_ppn=has_ppn_ledger,
            affects_umkm=True,
        )

        # ── Bank Statement & Settlement Extraction ───────────────────────────
        pay_row = row(c.execute(
            "SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ? LIMIT 1",
            (kode,)
        ).fetchone())
        pay_kode = pay_row["header_kode"] if pay_row else None

        now_str = get_current_time_str()
        void_msg = reason or f"Void penjualan langsung {kode} oleh {actor}"

        # 1. Cascade Void Movements
        movements_to_void = rows(c.execute(
            "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'",
            (f"POS-{kode}", branch_id)
        ).fetchall())

        for mv in movements_to_void:
            _void_movement_core(
                c,
                movement_kode=mv["kode"],
                void_reason=void_msg,
                branch_id=branch_id,
                void_by=actor,
                allow_source_cascade=True,
            )

        # 2. Unclaim Bank Statement & Void Journal (Anti-Deadlock Bank Reconciliation Guard)
        if pay_kode:
            unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=pay_kode)
        rev_jnl_kode = ""
        if inv.get("journal_kode"):
            unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=inv["journal_kode"])
            rev_jnl_kode = void_journal(c, no_dokumen=inv["journal_kode"], reason=void_msg, void_by=actor)

        # 3. Reversal Non-Destructive Tax Ledger Entries (Append-Only Audit Trail)
        tax_rows_reversed = reverse_tax_ledger_entries(
            c,
            modul_sumber_in=("sales",),
            branch_id=branch_id,
            no_dokumen=kode,
            reversal_ref=rev_jnl_kode or kode,
            created_by=actor,
        )

        # 4. Void Linked Payment In Header
        c.execute(
            """UPDATE payment_in_header SET status = 'VOID'
               WHERE kode IN (
                   SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ?
               )""",
            (kode,)
        )

        # 5. Void Sales Invoice
        c.execute(
            "UPDATE sales_invoices SET status = 'VOID', updated_at = ?, updated_by = ? WHERE kode = ? AND status != 'VOID'",
            (now_str, actor, kode)
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Penjualan langsung '{kode}' sudah dibatalkan secara konkuren.")

        write_audit(
            c,
            table="sales_invoices",
            record_id=kode,
            action="UPDATE",
            old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed},
            user=actor
        )

        return {"ok": True, "message": f"Penjualan langsung {kode} berhasil dibatalkan (VOID)."}
```

### 5. Pembatalan Uang Muka Pelanggan (`routes/customer_dp_api.py:void_down_payment` & `_void_dp_core`)
```python
# File: routes/customer_dp_api.py | Baris: 1316-1428, 1852-1886
@router.delete("/sales/down-payments/{dp_kode}")
def void_down_payment(dp_kode: str, user: dict = Depends(get_current_user)):
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
    with db() as c:
        c.lock_transaction_key(f"customer-dp:{dp_kode}")
        dp_hdr = row(c.execute("SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)).fetchone())
        if not dp_hdr or dp_hdr.get("anchor_1") != "DP":
            raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
        current_branch = get_current_branch_id(c)
        if dp_hdr.get("branch_id") != current_branch:
            raise HTTPException(403, "Otorisasi ditolak. DP milik cabang lain tidak bisa dihapus dari node ini.")

        # Draf belum terjurnal: hapus bersih tanpa residu jurnal
        if dp_hdr["status"] == "DRAFT" and not dp_hdr.get("journal_kode"):
            c.execute("DELETE FROM payment_in_lines WHERE header_kode=?", (dp_kode,))
            c.execute(
                "DELETE FROM payment_in_header WHERE kode=? AND status='DRAFT' AND COALESCE(journal_kode, '') = ''",
                (dp_kode,),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"DP '{dp_kode}' berubah status secara konkuren.")
            write_audit(
                c,
                table="payment_in_header",
                record_id=dp_kode,
                action="DELETE",
                old_value=dp_hdr,
                user=actor,
            )
            return {"ok": True, "kode": dp_kode, "action": "DELETED"}

        return _void_dp_core(c, dp_kode, actor)


def _void_dp_core(c, dp_kode: str, actor: str) -> dict:
    """Fase 3a: Void DP. Jika ada alokasi aktif → 409 + NEEDS_RESOLUTION."""
    c.lock_transaction_key(f"customer-dp:{dp_kode}")
    dp_hdr = row(c.execute(
        "SELECT * FROM payment_in_header WHERE kode=?", (dp_kode,)
    ).fetchone())
    if not dp_hdr:
        raise HTTPException(404, f"DP '{dp_kode}' tidak ditemukan.")
    if dp_hdr.get("anchor_1") != "DP":
        raise HTTPException(400, f"'{dp_kode}' bukan transaksi Down Payment.")
    if dp_hdr["status"] == "VOID":
        raise HTTPException(400, "DP sudah di-void.")

    # ── Guard: cross-branch ───────────────────────────────────────────────────
    current_branch = get_current_branch_id(c)
    if dp_hdr.get("branch_id") != current_branch:
        raise HTTPException(
            403,
            "Otorisasi ditolak. DP ini milik cabang lain dan tidak bisa di-void dari node ini.",
        )

    check_period_lock(c, dp_hdr["tanggal"])

    # Guard Setoran Pajak Komersial (T-14 / K-17)
    from core.commercial_tax_settlement_service import assert_commercial_tax_not_settled
    has_dp_ppn = bool(c.execute(
        "SELECT 1 FROM tax_ledger_entries "
        "WHERE no_dokumen = ? AND branch_id = ? AND modul_sumber = 'customer_dp' AND UPPER(COALESCE(tax_jenis_kode, '')) = 'PPN' LIMIT 1",
        (dp_kode, current_branch),
    ).fetchone())
    dp_jnl = (dp_hdr.get("journal_kode") or "").strip()
    has_dp_wht = bool(c.execute(
        "SELECT 1 FROM tax_ledger_entries "
        "WHERE branch_id = ? AND modul_sumber = 'customer_dp_wht' "
        "  AND (no_dokumen = ? OR link_01 = ? OR (? <> '' AND link_01 = ?) OR link_02 LIKE ?) LIMIT 1",
        (current_branch, dp_kode, dp_kode, dp_jnl, dp_jnl, f'%"dp_kode": "{dp_kode}"%'),
    ).fetchone())
    assert_commercial_tax_not_settled(
        c,
        current_branch,
        no_dokumen=dp_kode,
        tanggal=str(dp_hdr.get("tanggal") or ""),
        has_ppn=has_dp_ppn,
        affects_umkm=has_dp_wht,
    )

    # ── Cek alokasi aktif ─────────────────────────────────────────────────────
    active_alloc_row = c.execute(
        "SELECT COALESCE(SUM(pl.nominal_alokasi), 0) AS total FROM payment_in_lines pl "
        "LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode "
        "LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01 "
        "WHERE pl.header_kode=? AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 IN ('KWITANSI_DP_AMORTIZATION', 'KWITANSI_DP_APPLY')) "
        "AND (si_chk.kode IS NULL OR COALESCE(UPPER(si_chk.status), '') <> 'VOID') "
        "AND (kw_chk.kode IS NULL OR COALESCE(UPPER(kw_chk.status), '') <> 'VOID')",
        (dp_kode,),
    ).fetchone()
    active_alloc = active_alloc_row["total"] if active_alloc_row else 0

    if active_alloc > 0:
        # Ada alokasi aktif — tidak bisa void langsung; perlu resolusi owner
        c.execute(
            "UPDATE payment_in_header SET anchor_2='NEEDS_RESOLUTION' WHERE kode=?",
            (dp_kode,),
        )
        write_audit(
            c,
            table="payment_in_header",
            record_id=dp_kode,
            action="UPDATE",
            new_value={"action": "dp_void_blocked", "reason": "active_allocation"},
            user=actor,
        )
        c.raw_conn().commit()
        raise HTTPException(
            409,
            f"DP '{dp_kode}' memiliki alokasi aktif sebesar {from_sen(active_alloc)}. "
            f"Status diubah menjadi 'NEEDS_RESOLUTION'. "
            f"Lakukan refund atau forfeit melalui endpoint /resolve.",
        )

    # ── Void: reverse journal, update status ──────────────────────────────────
    from core.audit_links import unclaim_bank_statement_by_ref
    unclaim_bank_statement_by_ref(c, ref_module="payment_in_header", ref_kode=dp_kode)
    rev_kode = ""
    if dp_hdr["journal_kode"]:
        unclaim_bank_statement_by_ref(c, ref_module="journal", ref_kode=dp_hdr["journal_kode"])
        rev_kode = void_journal(
            c,
            no_dokumen=dp_hdr["journal_kode"],
            reason=f"Void DP {dp_kode}",
            void_by=actor,
        )

    _void_dp_tax_ledger_reversal(c, dp_kode, dp_hdr, current_branch, reversal_journal_kode=rev_kode)

    c.execute(
        "UPDATE payment_in_header SET status='VOID', anchor_2='RESOLVED' WHERE kode=? AND status != 'VOID'",
        (dp_kode,),
    )
    if c.rowcount != 1:
        raise HTTPException(409, f"DP '{dp_kode}' sudah dibatalkan secara konkuren.")

    write_audit(
        c,
        table="payment_in_header",
        record_id=dp_kode,
        action="UPDATE",
        old_value=dp_hdr,
        user=actor,
    )

    return {"ok": True, "kode": dp_kode, "action": "VOID"}
```

### 6. Cek Singkat Guard UI Tombol VOID pada Frontend V2
Evaluasi pada 5 halaman antarmuka React di `frontend-v2/src/pages/`:
1. `ContractorBillingPage.jsx` (baris 982-1010): Menyediakan modal input alasan pembatalan (`alasan`), namun tidak menyediakan isian `tanggal_void` maupun flag `cross_year_approved`. Payload yang dikirimkan murni `{ alasan: voidReason.trim() }`.
2. `SalesInvoicesPage.jsx` (baris 394-415): Menggunakan dialog konfirmasi bawaan `window.confirm`. Tidak ada modal alasan, tidak ada input tanggal, dan memanggil HTTP `DELETE /sales/invoices/{id}` tanpa body maupun query param.
3. `SalesPaymentsPage.jsx` (baris 285-300): Menggunakan dialog konfirmasi `window.confirm`. Memanggil HTTP `DELETE /sales/payments-in/{row.kode}` tanpa body maupun query param.
4. `CustomerDownPaymentsPage.jsx` (baris 358-371): Menggunakan `window.confirm`. Memanggil HTTP `DELETE /sales/down-payments/{kode}` tanpa body. Fitur penyelesaian owner (`resolve`) memiliki modal terpisah (`openResolve` / `handleResolve`), tetapi tidak untuk void langsung.
5. `DirectSalesPage.jsx` (baris 473-489): Menyediakan modal alasan pembatalan dan mengirim `POST /sales/direct-cash/{kode}/void?reason=...`. Tidak ada opsi tanggal void maupun otorisasi lintas tahun.

---

## BAGIAN 4 — DAFTAR TEMUAN & ANALISIS RISIKO VOID, PERIOD LOCK & CUT-OFF

### A. CACAT / ANOMALI NYATA

#### 1. [TEMUAN CACAT C-01] Cross-Type Void Vulnerability pada `void_payment_in` (`anchor_1 = 'DIRECT_CASH'`)
- **Lokasi Kode:** `routes/sales_api.py:1661-1682`
- **Tingkat Keparahan:** KRITIS (Integritas Subledger & Persediaan Rusak)
- **Fakta Kode:**
  Pada baris 1661-1666, `void_payment_in` memiliki guard domain barrier:
  ```python
  if str(pay.get("anchor_1") or "").strip().upper() == "DP":
      raise HTTPException(
          400,
          "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. "
          "Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP."
      )
  ```
  Guard ini **HANYA** memeriksa `anchor_1 == "DP"`. Guard **TIDAK MEMERIKSA** apakah dokumen memiliki `anchor_1 == "DIRECT_CASH"`.
  Pada penjualan kas langsung POS (`routes/direct_sales_api.py:615-629`), sistem membuat header penerimaan di `payment_in_header` dengan `anchor_1 = 'DIRECT_CASH'`, serta baris alokasi di `payment_in_lines` dengan `sales_invoice_kode = no_inv`.
  Jika pengguna memanggil `DELETE /sales/payments-in/{pay_kode}` pada kode penerimaan POS tersebut:
  1. Guard lolos (karena `anchor_1 != 'DP'` dan `has_sales_lines` bernilai `True`).
  2. Jurnal GL transaksi dibatalkan via `void_journal`.
  3. `payment_in_header` diubah statusnya menjadi `VOID`.
  4. Baris 1719-1722 mengeksekusi `_update_sales_invoice_status(c, line['sales_invoice_kode'])`. Karena pembayaran kini `VOID`, faktur penjualan POS yang awalnya `LUNAS` seketika **BERMUTASI MENJADI `OUTSTANDING` (PIUTANG AKTIF)**!
  5. Faktur penjualan `sales_invoices` **TIDAK DI-VOID**.
  6. Pergerakan barang (`inv_movements`), saldo gudang (`inv_stock_balances`), kuota lot (`inv_lots`), dan valuasi persediaan (`inv_valuation_balances`) **TIDAK DIPULIHKAN** karena `_void_movement_core` hanya dipanggil di `void_direct_cash_sale`, bukan di `void_payment_in`.
- **Dampak Akuntansi & Operasional:**
  Tercipta piutang hantu (*phantom AR*) pada kartu piutang pelanggan untuk transaksi yang secara operasional telah lunas tunai di meja kasir. Jurnal piutang tidak seimbang dengan GL (jurnal pembalik membatalkan pendapatan/kas, tetapi faktur operasional berstatus piutang tak tertagih).

#### 2. [TEMUAN CACAT C-02] Hardcoded `cross_year_approved=False` pada Seluruh Jalur `void_contractor_billing`
- **Lokasi Kode:** `routes/contractor_billing_api.py:2242, 2352`
- **Tingkat Keparahan:** TINGGI (Blokir Permanen Otorisasi Lintas Tahun PSAK 25)
- **Fakta Kode:**
  Pada baris 2242 (pembatalan dokumen `RETENSI`) dan baris 2352 (pembatalan dokumen `TERMIN`/`LANGSUNG`), fungsi `void_journal` dipanggil dengan parameter statis:
  ```python
  cross_year_approved=False,
  ```
  Skema payload `VoidContractorBillingBody` (baris 90-93) hanya menerima field `alasan` dan `tanggal_void`, tanpa field otorisasi manajerial `cross_year_approved`.
- **Dampak Akuntansi & Operasional:**
  Jika kwitansi termin atau retensi diterbitkan pada tahun fiskal sebelumnya (misal Desember 2025) dan hendak dibatalkan pada tahun berjalan (2026) dengan persetujuan manajerial resmi, sistem **SELALU GAGAL** dan melempar HTTP 403:
  `"Void lintas tahun fiskal memerlukan otorisasi manajerial (PSAK 25 - Koreksi Periode Sebelumnya)..."`.
  Kwitansi proyek tahun lalu terkunci permanen dan tidak dapat dibatalkan melalui antarmuka aplikasi.

#### 3. [TEMUAN CACAT C-03] Ketiadaan Endpoint Pembatalan Alokasi DP (`Unapply DP`) & Deadlock Alokasi Aktif
- **Lokasi Kode:** `routes/customer_dp_api.py:1363-1394, 1852-1886` & `routes/sales_api.py:1113-1115`
- **Tingkat Keparahan:** TINGGI (Deadlock Alur Kerja Operasional)
- **Fakta Kode:**
  Tidak tersedia endpoint `unapply` atau pembatalan parsial baris alokasi DP di `payment_in_lines`.
  Ketika Uang Muka telah dialokasikan ke faktur penjualan komersial via `apply_down_payment`:
  1. Faktur penjualan tidak dapat dibatalkan melalui `void_invoice` karena baris 1113-1115 mendeteksi alokasi aktif di `payment_in_lines` dan melempar HTTP 400.
  2. Uang Muka tidak dapat dibatalkan melalui `void_down_payment` karena baris 1374-1394 mendeteksi alokasi aktif, otomatis mengubah status DP menjadi `NEEDS_RESOLUTION`, melakukan komit transaksi paksa (`c.raw_conn().commit()`), dan melempar HTTP 409.
- **Dampak Akuntansi & Operasional:**
  Jika terjadi salah alokasi DP ke faktur yang keliru, staf penagihan tidak memiliki mekanisme pemulihan standar. Satu-satunya jalan keluar yang disediakan sistem adalah memicu penyelesaian owner (`REFUND` atau `FORFEIT`), yang secara keliru mengeluarkan uang kas/bank atau mengakui pendapatan lain-lain, alih-alih sekadar membatalkan pemotongan piutang pada faktur.

#### 4. [TEMUAN CACAT C-04] Ketiadaan Parameter `cross_year_approved` dan Tanggal Reversal pada 4 dari 5 Endpoint Void O2C
- **Lokasi Kode:**
  - `routes/sales_api.py:1088` (`void_invoice`)
  - `routes/sales_api.py:1638` (`void_payment_in`)
  - `routes/direct_sales_api.py:897` (`void_direct_cash_sale`)
  - `routes/customer_dp_api.py:1853` (`void_down_payment`)
- **Tingkat Keparahan:** SEDANG s.d. TINGGI (Inkonsistensi Arsitektur PSAK 25)
- **Fakta Kode:**
  Keempat endpoint ini dirancang sebagai HTTP `DELETE` (atau `POST` tanpa payload di POS) yang tidak menerima parameter body/query untuk `cross_year_approved` maupun `reversal_date`.
  Di dalam kodenya, `void_journal` dipanggil dengan nilai default: `cross_year_approved=False` dan `reversal_date=None` (yang otomatis mengambil `get_current_date_str()`).
- **Dampak Akuntansi & Operasional:**
  Hanya modul kwitansi termin yang memiliki field `tanggal_void`, sementara 4 modul O2C lainnya memaksakan tanggal reversal = hari ini dan menolak seluruh pembatalan lintas tahun fiskal tanpa jalan keluar otorisasi.

---

### B. RISIKO KONDISIONAL / EDGE CASE

#### 1. [RISIKO R-01] Asimetri Laporan Jika Kueri Ad-Hoc Tidak Memakai Historical Cut-Off Engine
- **Lokasi Kode:** `core/journal_service.py:152, 249` vs `gl_engine/policy.py:102-128`
- **Kondisi Terjadinya:**
  Ketika transaksi bulan Januari (misal `2026-01-20`) di-void pada bulan Februari (misal `2026-02-10`) saat periode Januari masih `OPEN`:
  Jurnal pembalik `REV-...` dicatat dengan tanggal `2026-02-10`.
  Pada jurnal asli `journal_header`, kolom `is_void` diubah menjadi `1`.
  `gl_engine` telah menerapkan predikat filter pemotongan historis (`_build_historical_cutoff_predicate`) yang memperhitungkan `jrev.tanggal > end` agar transaksi asli tetap muncul pada Trial Balance per 31 Januari.
  Namun, kueri custom, ekspor data eksternal, atau laporan ad-hoc yang hanya menyaring `WHERE jh.is_void = 0 AND jh.tanggal BETWEEN ...` akan menghilangkan mutasi Januari tanpa memunculkan pembaliknya di Januari, menghasilkan distorsi saldo neraca berjalan pada pelaporan di luar engine resmi.

#### 2. [RISIKO R-02] Recalculation Moving Average Non-Retrospektif pada Pembatalan Faktur Persediaan
- **Lokasi Kode:** `core/inventory_valuation.py:350-354` & `routes/inventory_api.py:1428-1430`
- **Kondisi Terjadinya:**
  Saat faktur penjualan persediaan di-void, kuantitas dan nilai dikembalikan utuh berdasarkan exact issue value asli (`v1 = v0 + line_val`, `q1 = q0 + line_qty`).
  Jika setelah faktur tersebut diterbitkan telah terjadi transaksi penjualan lain untuk barang yang sama, transaksi antara tersebut telah memotong HPP berdasarkan Moving Average yang berlaku saat itu. Reversal tidak menghitung ulang secara retrospektif harga pokok penjualan antara tersebut, sehingga marjin laba kotor pada transaksi subsequent berpotensi mengalami pergeseran tipis.

#### 3. [RISIKO R-03] Ketiadaan Konfirmasi Otorisasi Lintas Tahun pada Seluruh Form UI
- **Lokasi Kode:** Seluruh berkas halaman React O2C (`frontend-v2/src/pages/`)
- **Kondisi Terjadinya:**
  Antarmuka UI hanya memicu dialog sederhana bawaan peramban (`window.confirm`). Pengguna tidak diberikan indikasi apakah dokumen yang dibatalkan melintasi batas bulan atau tahun buku, dan tidak ada formulir untuk memasukkan nomor otorisasi manajerial/PSAK 25.

---

### C. KONFIRMASI AMAN / SELARAS

#### 1. [SELARAS S-01] Integritas Non-Destructive GL & Zero-Delete Invariant
- **Lokasi Kode:** `core/journal_service.py:77-280`
- **Evaluasi:**
  Mesin GL tidak pernah mengeksekusi `DELETE` pada `journal_header` maupun `journal_lines`. Pembatalan selalu membukukan entri pembalik `REV-...`, menukar debet dan kredit 1:1, dan menyalin utuh 6 dimensi analitik (`cost_center`, `customer_kode`, `vendor_kode`, `employee_kode`, `worker_kode`, `branch_id`).

#### 2. [SELARAS S-02] Penegakan Guard-Before-Write & Urutan Eksekusi
- **Lokasi Kode:** `core/journal_service.py:93-170, 267-277`
- **Evaluasi:**
  Seluruh pemeriksaan integritas (anti-reversing reversal, validasi status void, rekonsiliasi mutasi bank, double-reversal check, line emptiness, period lock pada tanggal asli dan tanggal reversal, serta otorisasi PSAK 25) dijalankan sebelum satu baris pun ditulis ke database. Pembaruan metadata `UPDATE journal_header SET is_void=1` dieksekusi sebelum penulisan jurnal baru (`write_journal`), meniadakan bahaya *orphan reversal*.

#### 3. [SELARAS S-03] Mekanisme Rerouting Akun Laba Rugi ke Ekuitas pada Koreksi Lintas Tahun (PSAK 25)
- **Lokasi Kode:** `core/journal_service.py:174-232`
- **Evaluasi:**
  Jika pembatalan lintas tahun disetujui (`cross_year_approved=True`), seluruh baris akun bertipe `PL` (Laba Rugi) secara cerdas dialihkan ke `akun_laba_ditahan` (untuk entitas BADAN) atau `akun_modal_pemilik` (untuk entitas PRIBADI) dengan teks keterangan `[KOREKSI TAHUN SEBELUMNYA]`, dan dimensi analitik dikosongkan. Akun neraca (`BS`) dibalik 1:1. Hal ini sepenuhnya selaras dengan PSAK 25 (Penyajian Kembali Saldo Laba Awal).

#### 4. [SELARAS S-04] Proteksi Menyeluruh Klaim Retensi Parsial pada `void_contractor_billing`
- **Lokasi Kode:** `routes/contractor_billing_api.py:2306-2317`
- **Evaluasi:**
  Sistem secara eksplisit memeriksa keberadaan dokumen anak bertipe `RETENSI` yang masih berstatus non-VOID (`SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND tipe = 'RETENSI' AND status <> 'VOID'`). Sistem menolak void termin induk tanpa memedulikan apakah flag `is_retensi_claimed` bernilai 0 atau 1.

#### 5. [SELARAS S-05] Proteksi Deadlock Subledger DP pada `void_contractor_billing`
- **Lokasi Kode:** `routes/contractor_billing_api.py:2320-2345`
- **Evaluasi:**
  Sebelum memanggil `void_journal`, sistem memeriksa seluruh dokumen DP terkait amortisasi termin. Jika ada DP yang berstatus `VOID` atau `anchor_2 == 'RESOLVED'`, void termin DITOLAK seketika (HTTP 409), mencegah timbulnya saldo DP mengambang/hantu.

#### 6. [SELARAS S-06] Proteksi Setoran Pajak Komersial Terpadu (T-14 / K-17)
- **Lokasi Kode:** Seluruh 5 handler memanggil `assert_commercial_tax_not_settled`.
- **Evaluasi:**
  Jika masa pajak dokumen telah disetorkan/dilaporkan ke kas negara (SPT Masa PPN atau PPh Final), transaksi void DITOLAK keras.

#### 7. [SELARAS S-07] Isolasi Multi-Cabang (`branch_id`) & Portabilitas ANSI-SQL
- **Lokasi Kode:** Seluruh 5 handler memvalidasi `branch_id` dokumen terhadap `current_branch_id` dan menggunakan query ANSI-SQL standar yang sepenuhnya portabel.

---

## BAGIAN 5 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (5 SKENARIO KONKRET)

### SIMULASI 4-1: Void Termin Induk dengan Klaim Retensi Parsial Aktif + Void Kwitansi Retensi + Pemulihan DP
#### 1. Skenario & Input Konkret
- **Kasus A:** Proyek P-01 memiliki termin induk `KWT-2610-001` (Nilai Bruto Rp 50.000.000, Retensi 5% = Rp 2.500.000, Amortisasi DP Rp 10.000.000, Netto Piutang Rp 37.500.000). Retensi baru diklaim secara parsial sebesar Rp 1.000.000 lewat `KWT-2611-002` (tipe `RETENSI`, status `POSTED`). Karena klaim baru parsial, flag `is_retensi_claimed` pada termin induk masih bernilai `0`. Staf proyek mencoba membatalkan termin induk `KWT-2610-001`.
- **Kasus B:** Dokumen klaim retensi `KWT-2611-002` (Rp 1.000.000) di-void terlebih dahulu. Setelah klaim retensi berhasil di-void, staf mem-void termin induk `KWT-2610-001`. Dokumen DP terkait `DP-2610-001` saat ini berstatus `status='POSTED', anchor_2='APPLIED'`.

#### 2. Ekspektasi PSAK & ERP Modern
- **Kasus A:** Termin induk **WAJIB DITOLAK** dari pembatalan. Adanya dokumen turunan klaim retensi yang aktif di GL mengikat termin induk; pembatalan termin induk akan menyebabkan klaim retensi kehilangan referensi pendapatan dan saldo piutang retensi di GL menjadi minus.
- **Kasus B:** 
  1. Void `KWT-2611-002`: Jurnal pembalik retensi terbentuk (`REV-...`), status retensi menjadi `VOID`, `tax_ledger_entries` retensi dibalik, dan saldo retensi pada termin induk dipulihkan (`is_retensi_claimed = 0`).
  2. Void `KWT-2610-001`: Jurnal pembalik termin terbentuk (`REV-...`), status termin menjadi `VOID`, saldo subledger DP `DP-2610-001` dipulihkan dari `anchor_2='APPLIED'` kembali ke `anchor_2='OPEN'`, dan baris pemotongan DP di `payment_in_lines` diabaikan dari kalkulasi saldo DP tanpa penghapusan fisik (*non-destructive*).

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Kasus A:**
  1. Staf memanggil `POST /api/sales/contractor-billings/KWT-2610-001/void`.
  2. Eksekusi masuk ke `routes/contractor_billing_api.py:2306-2317`:
     ```python
     active_ret_claim = c.execute(
         "SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND branch_id = ? AND tipe = 'RETENSI' AND UPPER(COALESCE(status, '')) <> 'VOID'",
         (kode, branch_id),
     ).fetchone()
     if active_ret_claim:
         ret_claim_kode = active_ret_claim["kode"]
         raise HTTPException(
             400,
             f"Kwitansi termin '{kode}' tidak dapat dibatalkan karena retensinya telah dicairkan "
             f"pada dokumen '{ret_claim_kode}'. "
             f"Batalkan terlebih dahulu dokumen klaim retensi '{ret_claim_kode}' sebelum membatalkan kwitansi termin ini."
         )
     ```
  3. Kueri mendeteksi `KWT-2611-002` (`status='POSTED' <> 'VOID'`). Sistem seketika menolak eksekusi dan melempar HTTP 400. Flag `is_retensi_claimed = 0` tidak dihiraukan.
- **Kasus B:**
  1. Void `KWT-2611-002` diproses di Cabang 1 (`inv["tipe"] == "RETENSI"`, baris 2233-2303).
  2. `void_journal` dipanggil untuk jurnal retensi (baris 2237-2244).
  3. `kwitansi` di-update menjadi `status='VOID', anchor_2='VOID'` (baris 2247-2254).
  4. Baris 2275-2280 menghitung ulang retensi aktif tersisa via `_get_active_retention_claimed_sen(c, 'KWT-2610-001', branch_id)`. Hasilnya `0 < 250000000 sen`, sehingga `restored_flag = 0`. Kolom `is_retensi_claimed` di termin induk di-update menjadi `0`.
  5. Void `KWT-2610-001` kemudian diproses di Cabang 2 (baris 2304-2412).
  6. Guard retensi aktif kini bersih (`active_ret_claim` bernilai `None`).
  7. Baris 2320-2344 memeriksa status DP: `DP-2610-001` berstatus `POSTED` dan `anchor_2='APPLIED'` (bukan `VOID` dan bukan `RESOLVED`), sehingga guard lolos.
  8. `void_journal` membukukan pembalik pendapatan, piutang, dan titipan DP (baris 2347-2354).
  9. Baris 2374-2378 mengeksekusi:
     ```python
     c.execute(
         "UPDATE payment_in_header SET anchor_2 = 'OPEN' "
         "WHERE kode = ? AND branch_id = ? AND UPPER(COALESCE(status, '')) <> 'VOID' AND UPPER(COALESCE(anchor_2, '')) <> 'RESOLVED'",
         (dp_hdr_kode, branch_id),
     )
     ```
  10. Status DP `DP-2610-001` kembali menjadi `OPEN`. Baris amortisasi di `payment_in_lines` dipertahankan sebagai jejak audit fisik.
  11. `reverse_tax_ledger_entries` membalik catatan pajak PPN/PPh Final proyek.

#### 4. Penilaian & Vonis
**VONIS: SELARAS (Kecuali Cacat C-02 jika transaksi lintas tahun)**. Logika penanganan retensi parsial dan pemulihan DP pada kwitansi proyek terbukti tangguh, non-destructive, dan kebal terhadap celah flag `is_retensi_claimed = 0`.

---

### SIMULASI 4-2: Cross-Type Void Attack pada `void_payment_in` + Void Pelunasan Ber-PPh WHT
#### 1. Skenario & Input Konkret
- **Kasus A:** Penyerang atau staf keliru memanggil endpoint `DELETE /sales/payments-in/{pay_kode}`:
  1. Percobaan 1: Menggunakan kode DP `DP-2610-001` (`anchor_1='DP'`).
  2. Percobaan 2: Menggunakan kode penerimaan kasir POS `PAY-POS-2610-001` (`anchor_1='DIRECT_CASH'`).
- **Kasus B:** Staf mem-void pelunasan piutang komersial reguler `PAY-2610-005` yang memiliki potongan PPh Pasal 23 / PPh Final UMKM sebesar Rp 596.847 (`sales_payment_wht`). Uji apakah sistem memverifikasi setoran pajak dan memulihkan saldo sisa tagihan faktur secara akurat.

#### 2. Ekspektasi PSAK & ERP Modern
- **Kasus A:** Kedua percobaan wajib ditolak (*fail-closed*). Endpoint pelunasan piutang komersial tidak boleh membatalkan dokumen DP maupun POS kasir yang memiliki mekanisme siklus hidup sendiri.
- **Kasus B:** Sistem wajib mengecek apakah bukti potong PPh sudah disetorkan ke negara via SPT Masa. Jika belum disetor, jurnal kas/piutang/WHT dibalik via `REV-...`, rekaman `tax_ledger_entries` dibalik dengan tanda negatif, dan status faktur komersial pulih dari `LUNAS` kembali ke `PARTIAL` atau `OUTSTANDING`.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Kasus A.1 (Kode DP):**
  1. `void_payment_in` dijalankan (`routes/sales_api.py:1661-1666`).
  2. Sistem membaca `pay.get("anchor_1") == "DP"`.
  3. Baris 1662 melempar: `HTTPException(400, "Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang...")`.
  4. Penolakan berhasil (*Safe / Fail-Closed*).
- **Kasus A.2 (Kode DIRECT_CASH POS):**
  1. `void_payment_in` dijalankan (`routes/sales_api.py:1661`).
  2. `pay.get("anchor_1")` adalah `"DIRECT_CASH"`. Kondisi `== "DP"` bernilai `False`!
  3. Baris 1668-1676 memeriksa `has_sales_lines`: bernilai `True` karena baris `payment_in_lines` terhubung ke `sales_invoice_kode`.
  4. `check_period_lock` lolos.
  5. `void_journal` membatalkan jurnal transaksi kasir (baris 1715).
  6. `payment_in_header` di-update menjadi `VOID` (baris 1717).
  7. Baris 1720-1722 memanggil `_update_sales_invoice_status(c, line['sales_invoice_kode'])`. Faktur penjualan POS bermutasi menjadi `OUTSTANDING`!
  8. Movement barang `POS-...` **TIDAK DIBATALKAN**. Valuasi persediaan tidak dipulihkan.
  9. Terjadi kerusakan data serius (Temuan Cacat C-01).
- **Kasus B (Pelunasan Ber-PPh WHT):**
  1. Baris 1691-1706 memeriksa keberadaan entri `tax_ledger_entries` untuk `sales_payment_wht`.
  2. `assert_commercial_tax_not_settled` dipanggil. Jika pajak belum disetor, proses berlanjut.
  3. `void_journal` membalik entri kas, piutang, dan hutang/uang muka PPh WHT.
  4. `payment_in_header` diubah menjadi `VOID`.
  5. `_update_sales_invoice_status` menghitung ulang sisa alokasi dan memulihkan status faktur ke `OUTSTANDING`/`PARTIAL`.
  6. Baris 1726-1733 memanggil `reverse_tax_ledger_entries(..., modul_sumber_in=("sales_payment_wht",), ...)` secara *append-only*.

#### 4. Penilaian & Vonis
**VONIS: ANOMALI / CACAT (Pada Kasus A.2 — Cacat C-01) & SELARAS (Pada Kasus A.1 dan Kasus B)**. Lubang keamanan domain leakage pada dokumen `DIRECT_CASH` membuka celah desinkronisasi fatal antara kasir POS dan modul piutang.

---

### SIMULASI 4-3: Void Faktur Komersial & POS yang Mengandung Barang Persediaan + HPP + PPN
#### 1. Skenario & Input Konkret
- **Kasus A:** Faktur penjualan komersial `SINV-2610-001` menjual barang persediaan (Kopi Bubuk 250g, `qty=4`, WA Cost Rp 40.000/pack = HPP Rp 160.000, Harga Jual Rp 60.000 = Subtotal Rp 240.000, PPN 12% Rp 28.800). Faktur telah membentuk movement `OUT` di gudang (`INV-SINV-2610-001`). Belum ada pembayaran. Faktur dicoba di-void.
- **Kasus B:** Faktur komersial `SINV-2610-002` telah menerima alokasi Uang Muka Pelanggan sebesar Rp 100.000 (`apply_down_payment`). Faktur dicoba di-void via `DELETE /sales/invoices/SINV-2610-002`.
- **Kasus C:** Penjualan langsung POS `POS-2610-001` (`qty=2`, HPP Rp 80.000) dicoba di-void via `POST /sales/direct-cash/POS-2610-001/void`.

#### 2. Ekspektasi PSAK & ERP Modern
- **Kasus A:** Void faktur wajib secara atomik membatalkan pengakuan piutang/penjualan/PPN di GL, membalik pergerakan stok gudang `OUT` menjadi penambahan kembali stok fisik dan kuota lot, memulihkan saldo nilai persediaan di `inv_valuation_balances` sebesar exact Rp 160.000, membalik catatan PPN keluaran di `tax_ledger_entries`, dan menandai faktur `VOID`.
- **Kasus B:** Void faktur **WAJIB DITOLAK** karena memiliki pemotongan piutang aktif dari Uang Muka.
- **Kasus C:** Void POS wajib secara serentak membatalkan jurnal kas/penjualan/HPP/persediaan, mengembalikan stok fisik dan lot, membatalkan `sales_invoices` dan `payment_in_header`, serta membalik catatan PPN.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Kasus A:**
  1. `void_invoice` dijalankan (`routes/sales_api.py:1088-1209`).
  2. Period lock dan settlement check (baris 1107, 1113-1120) lolos.
  3. `assert_commercial_tax_not_settled` (baris 1123-1137) memverifikasi PPN belum disetor.
  4. Baris 1158-1176 mendeteksi movement `INV-SINV-2610-001` dan memanggil `_void_movement_core(..., allow_source_cascade=True)`.
  5. `_void_movement_core` (`routes/inventory_api.py:1429`) memanggil `reverse_movement_value`:
     `inv_valuation_balances` ditambah `line_qty = 4` dan `line_val = 16000000 sen` (exact reversal).
  6. Baris 1458-1472 (`adjust_location_stock_balance` dan `adjust_lot_balance`) menambahkan kembali `stok_qty += 4` dan `qty_sisa += 4` pada lot asal.
  7. `void_journal` membalik jurnal piutang/penjualan/PPN dan jurnal HPP/persediaan.
  8. `reverse_tax_ledger_entries` membalik PPN keluaran.
  9. `sales_invoices` di-update menjadi `status='VOID'`.
- **Kasus B:**
  1. Baris 1113-1115 memeriksa:
     ```python
     settlement_count = _scalar(c, "SELECT COUNT(*) FROM payment_in_lines pl JOIN payment_in_header ph ON pl.header_kode = ph.kode WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID'", (inv_kode,))
     if settlement_count > 0:
         raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")
     ```
  2. Alokasi DP tercatat di `payment_in_lines` dengan `sales_invoice_kode = 'SINV-2610-002'` dan `ph.status = 'POSTED' <> 'VOID'`.
  3. Sistem menolak pembatalan dan melempar HTTP 400. Namun, karena tidak ada fitur unapply DP, pengguna mengalami deadlock (Temuan Cacat C-03).
- **Kasus C:**
  1. `void_direct_cash_sale` dijalankan (`routes/direct_sales_api.py:896-1018`).
  2. Period lock dan tax check lolos.
  3. Baris 959-972 mem-void movement `POS-POS-2610-001`, mengembalikan 2 unit barang ke gudang dan memulihkan valuasi persediaan.
  4. Baris 980 memanggil `void_journal` untuk jurnal kas/penjualan/HPP.
  5. Baris 993-999 meng-update `payment_in_header SET status = 'VOID'`.
  6. Baris 1002-1005 meng-update `sales_invoices SET status = 'VOID'`.
  7. Kedua entitas dokumen berstatus `VOID` secara atomik dalam satu transaksi database.

#### 4. Penilaian & Vonis
**VONIS: SELARAS (Pada Kasus A dan C) & ANOMALI WORKFLOW (Pada Kasus B — Cacat C-03)**. Penanganan cascading movement dan valuasi persediaan pada pembatalan faktur komersial dan POS berjalan dengan presisi dan matematis.

---

### SIMULASI 4-4: Uji Cut-Off Lintas Bulan & Lintas Tahun Fiskal PSAK 25 + Kunci Periode
#### 1. Skenario & Input Konkret
Transaksi penjualan komersial `POSTED` tertanggal `2025-12-20` (Tahun Fiskal 2025) dicoba di-void pada tanggal `2026-01-15` (Tahun Fiskal 2026):
- **Kasus A:** Periode `2025-12` telah berstatus `LOCKED`.
- **Kasus B:** Periode `2025-12` masih berstatus `OPEN`, tetapi dipanggil tanpa persetujuan lintas tahun (`cross_year_approved = False`).
- **Kasus C:** Periode `2025-12` masih `OPEN`, dan dipanggil dengan persetujuan lintas tahun (`cross_year_approved = True`).

#### 2. Ekspektasi PSAK & ERP Modern
- **Kasus A:** Void **WAJIB DITOLAK** keras. Periode yang telah ditutup tidak boleh dimutasi kembali tanpa otorisasi pembukaan periode (*period unlock*).
- **Kasus B:** Void **WAJIB DITOLAK** (HTTP 403) sesuai PSAK 25. Pembatalan lintas tahun buku yang telah tutup periode mempengaruhi saldo awal ekuitas tahun berjalan.
- **Kasus C:** Void disetujui. Jurnal pembalik `REV-...` dicatat pada tahun berjalan (`2026-01-15`), di mana baris akun Laba Rugi (Pendapatan Penjualan) **TIDAK BOLEH MEMPENGARUHI LABA RUGI BERJALAN 2026**, melainkan dialihkan (*rerouted*) ke akun Neraca Laba Ditahan / Modal Pemilik (*Prior Period Adjustment*). Saldo Neraca per 31 Desember 2025 tetap utuh, dan penyesuaian diakui pada Saldo Laba Awal 2026.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Kasus A:**
  1. `void_invoice` memanggil `check_period_lock(c, '2025-12-20')` pada baris 1107.
  2. `core/utils/__init__.py:79-87` mengevaluasi `is_period_locked(c, '2025-12-20')`. Status periode `2025-12` adalah `LOCKED`.
  3. Sistem melempar `HTTPException(400, "Periode 2025-12 (Cabang ...) sudah ditutup (LOCKED). Transaksi tidak diizinkan.")`.
  4. Transaksi digagalkan seketika sebelum menyentuh GL.
- **Kasus B:**
  1. `check_period_lock(c, '2025-12-20')` lolos karena periode `OPEN`.
  2. `void_journal` dipanggil (`core/journal_service.py:154-165`):
     ```python
     orig_year = str(orig_header['tanggal'])[:4]      # '2025'
     current_year = eff_date[:4]                       # '2026'
     cross_year = (orig_year != current_year)          # True

     if cross_year and not cross_year_approved:
         raise HTTPException(
             403,
             f"Void lintas tahun fiskal memerlukan otorisasi manajerial "
             f"(PSAK 25 - Koreksi Periode Sebelumnya). "
             f"Dokumen '{no_dokumen}' berasal dari tahun {orig_year}, "
             f"tahun berjalan {current_year}."
         )
     ```
  3. Karena `void_invoice` tidak meneruskan `cross_year_approved`, parameternya default `False`.
  4. Sistem melempar HTTP 403.
- **Kasus C:**
  1. Jika dipanggil langsung pada level mesin GL (`void_journal(..., cross_year_approved=True)`):
  2. Baris 168-169 memeriksa kunci periode untuk `2025-12-20` dan `2026-01-15`. Keduanya lolos.
  3. Baris 174-218 membaca konfigurasi `akun_laba_ditahan`.
  4. Akun Pendapatan Penjualan (bertipe `PL`) dialihkan ke `akun_laba_ditahan`:
     `JournalLine(coa_kode=re_kode, debit=total, kredit=0, keterangan='[KOREKSI TAHUN SEBELUMNYA]...')`.
  5. Akun Piutang Usaha (bertipe `BS`) dibalik normal:
     `JournalLine(coa_kode=akun_piutang, debit=0, kredit=total)`.
  6. Jurnal pembalik `REV-...` bertanggal `2026-01-15`.
  7. Laba Rugi tahun 2026 bersih dari distorsi pendapatan tahun 2025.
  8. **Namun pada level API O2C:** Kasus C mustahil tercapai via endpoint `DELETE /sales/invoices/{inv_kode}` karena ketiadaan parameter penerus flag (Temuan Cacat C-04).

#### 4. Penilaian & Vonis
**VONIS: SELARAS PADA CORE GL & CACAT KETERSEDIAAN PADA API LAYER (Cacat C-02 & C-04)**. Mesin jurnal core sangat patuh pada PSAK 25, namun lapisan API O2C memutus kemampuan pengguna untuk mengaktifkan fitur ini.

---

### SIMULASI 4-5: Uji Double-Void, Setoran Pajak Sudah Lunas & Isolasi Cabang di 5 Jalur Void
#### 1. Skenario & Input Konkret
- **Uji 1 (Anti-Double-Void):** Dokumen yang sudah berstatus `VOID` dicoba dibatalkan untuk kedua kalinya pada kelima endpoint O2C.
- **Uji 2 (Setoran Pajak Sudah Lunas):** Dokumen penjualan/kwitansi komersial yang PPN atau PPh-nya telah dimasukkan ke dalam berkas penyelesaian pajak (`tax_settlement_header` berstatus `POSTED`) dicoba di-void.
- **Uji 3 (Isolasi Cabang / Cross-Branch Attack):** Pengguna yang terotentikasi pada Cabang A (`branch_id = 10001`) mencoba mem-void dokumen milik Cabang B (`branch_id = 10002`) pada kelima endpoint O2C.

#### 2. Ekspektasi PSAK & ERP Modern
- **Uji 1:** Transaksi wajib ditolak seketika (HTTP 400).
- **Uji 2:** Transaksi wajib ditolak seketika (HTTP 400) demi mencegah manipulasi kewajiban perpajakan negara yang telah dilaporkan.
- **Uji 3:** Transaksi wajib ditolak seketika (HTTP 403 Forbidden). Node cabang dilarang memanipulasi buku cabang lain.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Uji 1 (Anti-Double-Void):**
  1. `void_contractor_billing`: Baris 2154 memeriksa `if inv["status"] == "VOID": raise HTTPException(400, "Kwitansi termin '...' sudah dibatalkan (VOID) sebelumnya.")`.
  2. `void_invoice`: Baris 1108 memeriksa `if inv['status'] == TransactionStatus.VOID.value: raise HTTPException(400, "Invoice sudah di-void")`.
  3. `void_payment_in`: Baris 1646 memeriksa `if pay['status'] == 'VOID': raise HTTPException(400, "Pembayaran sudah di-void")`.
  4. `void_direct_cash_sale`: Baris 925 memeriksa `if inv.get("status") == TransactionStatus.VOID.value: raise HTTPException(400, "Dokumen sudah berstatus VOID.")`.
  5. `void_down_payment`: Baris 1326 memeriksa `if dp_hdr["status"] == "VOID": raise HTTPException(400, "DP sudah di-void.")`.
  6. Selain itu, mesin `void_journal` (baris 93, 109, 121, 273) memiliki 4 lapisan proteksi anti-double-void dan kueri `UPDATE journal_header ... WHERE kode=? AND is_void=0` yang mewajibkan `c.rowcount == 1`.
  7. Seluruh 5 jalur 100% aman dan menolak void ganda.
- **Uji 2 (Setoran Pajak Sudah Lunas):**
  1. Kelima endpoint memanggil fungsi resmi `assert_commercial_tax_not_settled` dari `core/commercial_tax_settlement_service.py`.
  2. Fungsi memeriksa apakah masa pajak dokumen telah terkunci dalam dokumen tax settlement `POSTED`. Jika ya, melempar HTTP 400.
  3. Seluruh 5 jalur 100% aman dan melindungi kepatuhan pajak DJP.
- **Uji 3 (Isolasi Cabang / Cross-Branch Attack):**
  1. `void_contractor_billing`: Baris 2150 `if inv["branch_id"] != branch_id: raise HTTPException(403, ...)`.
  2. `void_invoice`: Baris 1099 `if inv.get('branch_id', current_branch) != current_branch: raise HTTPException(403, ...)`.
  3. `void_payment_in`: Baris 1651 `if pay.get('branch_id', current_branch) != current_branch: raise HTTPException(403, ...)`.
  4. `void_direct_cash_sale`: Baris 922 `if inv.get("branch_id") != branch_id: raise HTTPException(403, ...)`.
  5. `void_down_payment`: Baris 1331 `if dp_hdr.get("branch_id") != current_branch: raise HTTPException(403, ...)`.
  6. Seluruh 5 jalur 100% aman dan menolak mutasi lintas cabang tanpa otorisasi.

#### 4. Penilaian & Vonis
**VONIS: SELARAS (100% SAFE / COMPLIANT)**. Seluruh 5 jalur void O2C memiliki pertahanan berlapis terhadap eksekusi ganda, setoran pajak yang sudah dilaporkan, dan pelanggaran batas yurisdiksi node cabang.

---

## BAGIAN 6 — BUKTI INTEGRITAS AKHIR (OUTPUT TERMINAL MENTAH VERBATIM)

Berikut adalah output terminal mentah verbatim dari pemeriksaan SHA256 berkas database produksi `dbx/coffee - REMBRANDT.db` setelah seluruh proses audit selesai, beserta status kebersihan workspace (`git status --short`):

```text
PS C:\Users\athia\Documents\00CEPLOK 1> powershell -Command "Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256; git status --short"

Algorithm       Hash                                                                   Path                                                                                     
---------       ----                                                                   ----                                                                                     
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db                           
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M Build-Server.ps1
 M "FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md"
 M MASTER_INDEX.txt
 M TEMPLATES/kwitansi_termin_kontraktor.html
 D TOOLKITs/DOC_Data_Seeding_Engine.md
 D TOOLKITs/DOC_Standalone_DB_Switcher.md
 D TOOLKITs/GITBACKUP.bat
 D TOOLKITs/README.md
 M banking/routes/bank_api_router.py
 M banking/services/import_service.py
 M config/module-registry.json
 M config/seed_inventory.json
 M config/seed_manifest.json
 M config/seed_module_registry.json
 M config/seed_settings.json
 M core/auth.py
 M core/db_adapter.py
 M core/idempotency.py
 M core/inventory_valuation.py
 M core/journal_service.py
 M core/numbering.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M core/settings.py
 M core/tax_helper.py
 M core/tax_policy.py
 M core/tax_settlement_service.py
 M core/utils/__init__.py
 M docs/CHANGELOG.md
 M docs/MASTER_MAP_DB.md
 M docs/MASTER_MAP_FLOW.md
 M docs/MASTER_MAP_MODULES.md
 M docs/PARKED_TASKS.md
 M frontend-v2/index.html
 M frontend-v2/package-lock.json
 M frontend-v2/package.json
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/bank_reconciliation.js
 M frontend-v2/src/api/cash.js
 M frontend-v2/src/api/coa.js
 M frontend-v2/src/api/contractor_billing.js
 M frontend-v2/src/api/customer_dp.js
 M frontend-v2/src/api/payroll.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/api/tax.js
 M frontend-v2/src/components/CoaSelect.jsx
 M frontend-v2/src/components/CommercialInvoicePreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SalesReceiptPreviewModal.jsx
 M frontend-v2/src/components/settings/AccountingSettingsTab.jsx
 M frontend-v2/src/components/settings/ModulesSettingsTab.jsx
 M frontend-v2/src/components/ui/CurrencyInput.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/index.css
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/layouts/Topbar.jsx
 M frontend-v2/src/pages/AsetDaftarPage.jsx
 M frontend-v2/src/pages/BankAccountsPage.jsx
 M frontend-v2/src/pages/BankImportPage.jsx
 M frontend-v2/src/pages/BankReconciliationPage.jsx
 M frontend-v2/src/pages/COAPage.jsx
 M frontend-v2/src/pages/ContractorBillingPage.jsx
 M frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
 M frontend-v2/src/pages/DasarPajakPage.jsx
 M frontend-v2/src/pages/DbStructPage.jsx
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/EmployeePage.jsx
 M frontend-v2/src/pages/FixedAssetsDepreciationPage.jsx
 M frontend-v2/src/pages/FixedAssetsDisposalPage.jsx
 M frontend-v2/src/pages/GeneralLedgerPage.jsx
 M frontend-v2/src/pages/InventoryItemsPage.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/InventoryStockBalancesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakesPage.jsx
 M frontend-v2/src/pages/KasBonStaffPage.jsx
 M frontend-v2/src/pages/KasKecilPage.jsx
 M frontend-v2/src/pages/MasterProyekPage.jsx
 M frontend-v2/src/pages/PayrollOfficeHistoryPage.jsx
 M frontend-v2/src/pages/PayrollOfficePage.jsx
 M frontend-v2/src/pages/PayrollWeeklyHistoryPage.jsx
 M frontend-v2/src/pages/PayrollWeeklyPage.jsx
 M frontend-v2/src/pages/PeriodLockPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/RABPage.jsx
 M frontend-v2/src/pages/ReportsPage.jsx
 M frontend-v2/src/pages/SalesInvoicesPage.jsx
 M frontend-v2/src/pages/SalesPaymentsPage.jsx
 M frontend-v2/src/pages/SettingsPage.jsx
 M frontend-v2/src/pages/StocktakeHistoryPage.jsx
 M frontend-v2/src/pages/TaxReportsPage.jsx
 M frontend-v2/src/pages/TaxSettlementHistoryPage.jsx
 M frontend-v2/src/pages/TaxSettlementPage.jsx
 M frontend-v2/src/pages/UpahHarianHistoryPage.jsx
 M frontend-v2/src/pages/UpahHarianPage.jsx
 M frontend-v2/src/pages/UsersPage.jsx
 M frontend-v2/src/pages/VendorsPage.jsx
 M frontend-v2/src/pages/WorkerMandorPage.jsx
 M gl_engine/policy.py
 M gl_engine/reports.py
 M migrations/runner.py
 M models.py
 M payroll/repositories/report_repo.py
 M routes/annual_closing_routes.py
 M routes/auth_api.py
 M routes/bank_accounts_api.py
 M routes/cash_api.py
 M routes/coa_api.py
 M routes/contractor_billing_api.py
 M routes/customer_dp_api.py
 M routes/direct_sales_api.py
 M routes/fixed_assets_api.py
 M routes/inventory_api.py
 M routes/partner_api.py
 M routes/period_routes.py
 M routes/petty_cash_api.py
 M routes/project_api.py
 M routes/purchase_api.py
 M routes/rab_api.py
 M routes/sales_api.py
 M routes/settings_api.py
 M routes/tax_api.py
 M routes/tax_settlement_api.py
 D tools/README.md
 D tools/accounting_audit.py
 D tools/analyze_all_routes.py
 D tools/analyze_asset_routes.py
 D tools/analyze_missing_routes.py
 D tools/analyze_petty_cash_coa.py
 D tools/analyze_routes.py
 D tools/apply_dbv82.py
 D tools/archive_redundant_files.py
 D tools/audit_ap_settlement_system.py
 D tools/audit_bank_import_live.py
 D tools/audit_bank_recon_flow.py
 D tools/audit_bank_recon_strict.py
 D tools/audit_bank_transactions.py
 D tools/audit_closing_workflow.py
 D tools/audit_coa_anomalies.py
 D tools/audit_coa_taxonomy.py
 D tools/audit_contractor_billing_flow.py
 D tools/audit_direct_sales_anomalies.py
 D tools/audit_frontend_v2.py
 D tools/audit_gaji_office.py
 D tools/audit_hardcoded_coa.py
 D tools/audit_inventory_valuation_live.py
 D tools/audit_journal_integrity.py
 D tools/audit_journal_types.py
 D tools/audit_kas_bank_drift.py
 D tools/audit_kasbon_mechanics.py
 D tools/audit_mitra_integrity.py
 D tools/audit_module_registry.py
 D tools/audit_p1_completeness.py
 D tools/audit_payroll_components.py
 D tools/audit_payroll_full.py
 D tools/audit_petty_cash_system.py
 D tools/audit_project_absorptions.py
 D tools/audit_purchase_invoice_live.py
 D tools/audit_rab_detail.py
 D tools/audit_reconciliation_live.py
 D tools/audit_reconciliation_system.py
 D tools/audit_reconciliation_workflow.py
 D tools/audit_routes.py
 D tools/audit_sales_system.py
 D tools/audit_stock_valuation.py
 D tools/audit_stocktake_system.py
 D tools/audit_system_accounts.py
 D tools/audit_tax_flow.py
 D tools/audit_upah_lapangan.py
 D tools/audit_v74_compliance.py
 D tools/check_all_syntax.py
 D tools/check_broken_routes.py
 D tools/check_db_schema.py
 D tools/check_db_v70.py
 D tools/check_env.py
 D tools/check_frontend_parity.py
 D tools/check_integrity.py
 D tools/check_menu_parity.py
 D tools/check_missing_routes.py
 D tools/check_payroll_routes.py
 D tools/check_plugin_parity.py
 D tools/check_prerequisites.py
 D tools/check_routes_syntax.py
 D tools/check_schema.py
 D tools/check_stock_balances.py
 D tools/check_syntax.py
 D tools/check_unposted.py
 D tools/clean_backup_files.py
 D tools/cleanup_redundant_files.py
 D tools/compare_dbv73.py
 D tools/compare_schema.py
 D tools/db_cleanup.py
 D tools/deep_clean.py
 D tools/deep_inspect_payroll.py
 D tools/doc_generator.py
 D tools/dump_schema.py
 D tools/export_schema_docs.py
 D tools/fix_corrupt_transactions.py
 D tools/fix_dbv73_migration.py
 D tools/generate_accounting_docs.py
 D tools/generate_active_code_map.py
 D tools/generate_data_dictionary.py
 D tools/generate_erd.py
 D tools/generate_master_map_flow.py
 D tools/generate_sample_payroll_data.py
 D tools/generate_schema_diff.py
 D tools/inspect_bank_import_state.py
 D tools/inspect_db.py
 D tools/inspect_petty_cash_schema.py
 D tools/inspect_purchase_schema.py
 D tools/inspect_reconciliation_state.py
 D tools/inspect_routes.py
 D tools/inspect_system.py
 D tools/interactive_lock.py
 D tools/migrate_sqlite_to_dbv73.py
 D tools/migrate_to_dbv74.py
 D tools/normalize_db_paths.py
 D tools/patch_inventory_nulls.py
 D tools/preflight_audit.py
 D tools/rebuild_indexes.py
 D tools/rebuild_sqlite_adapter.py
 D tools/rebuild_views.py
 D tools/reconstruct_tax_settings.py
 D tools/refactor_journal_mapper.py
 D tools/reindex_modules.py
 D tools/remediate_bank_staging_to_reconciliation.py
 D tools/remediate_kas_kecil_coa_live.py
 D tools/remediate_kas_kecil_payment_method.py
 D tools/remediate_payment_draft_status_live.py
 D tools/remediate_production_anomalies.py
 D tools/remediate_void_orphan_settlements.py
 D tools/repair_fixed_assets_numbering_seed.py
 D tools/repair_kasbon_journal_desc.py
 D tools/repair_payroll_dbv74.py
 D tools/repair_required_tax_settings.py
 D tools/repair_tax_rates.py
 D tools/restore_autodrain_descriptions.py
 D tools/restore_real_kas_kecil_transactions.py
 D tools/sample_ter_2024.csv
 D tools/sanitize_master_casing.py
 D tools/sanitize_tax_orphan_data.py
 D tools/seed_coa_anchor2_pillars.py
 D tools/seed_coa_from_excel.py
 D tools/seed_coa_taxonomy.py
 D tools/superadmin.py
 D tools/sync_dbv80.py
 D tools/sync_docs.py
 D tools/sync_numbering_db.py
 D tools/sync_period_sod_settings.py
 D tools/sync_schema_depreciation.py
 D tools/sync_schema_fixed_assets.py
 D tools/sync_sidebar.py
 D tools/test_coa.py
 D tools/test_preflight_2026_09.py
 D tools/test_t009.py
 D tools/upgrade_dbv64.py
 D tools/verify_data_integrity.py
 D tools/verify_period_checklist.py
 D tools/verify_unbalanced_journals.py
?? "20261116 - audit/"
?? AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md
?? AUDIT/2026-11-14_MASTER_BLUEPRINT_UPGRADE_DBV88_FINAL.md
?? AUDIT/2026-11-14_SELF_BRIEF_COUNTER_AUDIT_LANJUTAN_DBV87.md
?? AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md
?? AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md
?? AUDIT/261123_01_OBSERVASI_TAHAP0_PRECHECK_DAN_TITIK1_DP.md
?? AUDIT/261123_02_OBSERVASI_TAHAP0_TITIK2_KWITANSI_TAGIHAN_NOL.md
?? AUDIT/261123_03_OBSERVASI_TAHAP0_TITIK3_REVISI_KONTRAK_PUT.md
?? AUDIT/261123_04_OBSERVASI_TAHAP0_TITIK4_RETENSI.md
?? AUDIT/261123_05_OBSERVASI_TAHAP0_TITIK5_VOID_JOURNAL_DAN_PPN.md
?? AUDIT/261123_06_OBSERVASI_TAHAP0_POSTCHECK_INTEGRITAS.md
?? AUDIT/261123_07_LAPORAN_EKSEKUSI_GELOMBANG_1_CONTRACTOR_BILLING.md
?? AUDIT/261123_08_LAPORAN_GELOMBANG_2_3_DAN_BLAST_RADIUS.md
?? AUDIT/2611AUDIT/
?? PANDUAN/
?? "audit bundle studio - old.pyw"
?? "audit bundle studio.pyw"
?? "audit_bundler_core - Copy/"
?? audit_bundler_core/
?? audit_reports/
?? core/commercial_tax_settlement_service.py
?? core/settings_hygiene.py
?? database.sqlite
?? docs/2026-11-12_SELFBRIEF_REFACTOR_PAYROLL_B_DAN_C.md
?? docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md
?? docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md
?? docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md
?? docs/audit_reports/2026-11-09_ANALISIS_PEMAHAMAN_KODE_WORKSPACE.md
?? docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_RENCANA_PERBAIKAN_GUARDRAIL_VOID_DAN_PERIOD_LOCK.md
?? docs/sign_offs/2026-11-09_Audit_Kesiapan_Produksi_dan_Konsolidasi_Baseline_ERP.md
?? docs/sign_offs/2026-11-10_Bank_Import_Balance_Chain_Lock_And_Hash_Diff_Approval.md
?? docs/sign_offs/2026-11-12_Refactor_Payroll_PMK168_Dan_Ergonomi_Gaji_Kantor.md
?? docs/sign_offs/2026-11-13_Hardening_Import_Routes_Dan_Sync_Atomicity.md
?? docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md
?? docs/sign_offs/2026-11-16_Annual_Closing_Pribadi_SAK_EMKM.md
?? docs/sign_offs/2026-11-16_Overhaul_Halaman_Login_Dan_About_Modal.md
?? docs/sign_offs/2026-11-17_Perbaikan_Terpadu_Sumber_Dana_COA_Dan_Kasbon.md
?? docs/sign_offs/2026-11-21_Hardening_Aliran_Data_DBV87_H01_H02_H03.md
?? "dokumentasi project/"
?? frontend-v2/public/assets/
?? frontend-v2/src/api/annualClosing.js
?? frontend-v2/src/components/AboutModal.jsx
?? frontend-v2/src/components/CeplokHeroAnimation.jsx
?? frontend-v2/src/components/periods/
?? pack_from_anchor_full.bat
?? pack_from_anchor_full.py
?? tests/test_contractor_billing_closure.py
?? tests/test_contractor_billing_wave1.py
?? tests/test_counter_audit_track_a.py
?? tests/test_h01_inventory_decimal_parity.py
?? tests/test_h02_payroll_formula_and_journal_guard.py
?? tests/test_h03_period_close_subledger_recon.py
?? tests/test_t04_k07_verification.py
?? tests/test_t05_inventory_compliance.py
?? tests/test_t06_rbac_get_guards.py
?? tests/test_t07_non_destructive_void.py
?? tests/test_t08_kwitansi_ar_settlement.py
?? tests/test_t09_tax_settlement.py
?? tests/test_t10_f10_f12.py
?? tests/test_t11_kas_bank_rekon.py
?? tests/test_t12_sapu_bersih.py
?? tests/test_t13_sapu_bersih.py
?? tests/test_t14_commercial_tax_settlement.py
?? tests/test_t15_commercial_tax_summary.py
?? tests/test_t16_master_coa.py
?? tests/test_t17_worker_deactivate.py
?? tests/test_target1_contractor_contract_revision.py
?? tests/test_target2_saldo_awal_batch_guards.py
?? tests/test_wave1a_remediation.py
?? tests/test_wave1b_remediation.py
?? tests/test_wave1c_remediation.py
?? tests/test_wave2_remediation.py
?? tests/test_wave3_remediation.py
?? tests/test_wave4_remediation.py
```
