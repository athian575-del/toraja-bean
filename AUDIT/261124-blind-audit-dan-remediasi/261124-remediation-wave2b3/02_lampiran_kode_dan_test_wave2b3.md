# Lampiran Kode Verbatim & Eksekusi Uji Wave 2B-3 (F-05A-05 & F-05A-11)

## 1. Isi Akhir Verbatim Utuh Fungsi yang Diubah/Ditambahkan pada `routes/petty_cash_api.py`

### A. `PettyCashGlobalRefundBody` (`routes/petty_cash_api.py` baris 107–120)
```python
class PettyCashGlobalRefundBody(BaseModel):
    pemegang_employee_kode: Optional[str] = None
    pemegang_worker_kode: Optional[str] = None
    akun_tujuan_kode: str
    nominal: Decimal = Field(gt=0, description="Wajib bernilai positif")
    ref_bank_index: Optional[str] = None
    tanggal: Optional[str] = None

    @field_validator('pemegang_employee_kode', 'pemegang_worker_kode', 'ref_bank_index', 'tanggal', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v
```

### B. `_has_active_petty_cash_settlement` (`routes/petty_cash_api.py` baris 158–183)
```python
def _has_active_petty_cash_settlement(c, petty_cash_index_id: str) -> bool:
    """Cek apakah dokumen KELUAR masih memiliki pertanggungjawaban/pemakaian aktif."""
    if _active_petty_cash_used_sen(c, petty_cash_index_id) > 0:
        return True
    active_child = _scalar(
        c,
        "SELECT 1 FROM petty_cash_lines pl "
        "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
        "LEFT JOIN journal_header jh_ref ON jh_ref.kode = pl.no_nota AND COALESCE(pl.link_02, '') = 'REFUND' "
        "WHERE pl.petty_cash_index_id = ? "
        "AND ("
        "  (pc_ptj.index_id IS NOT NULL AND pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID') "
        "  OR ("
        "    COALESCE(pl.link_02, '') = 'REFUND' "
        "    AND COALESCE(jh_ref.is_void, 0) = 0 "
        "    AND NOT EXISTS ("
        "      SELECT 1 FROM petty_cash_lines rev "
        "      WHERE rev.petty_cash_index_id = pl.petty_cash_index_id "
        "      AND rev.no_nota = 'REV-' || pl.no_nota"
        "    )"
        "  )"
        ") "
        "LIMIT 1",
        (petty_cash_index_id,),
    )
    return bool(active_child)
```

### C. `pertanggungjawaban` (`routes/petty_cash_api.py` baris 1291–1592)
```python
@router.post("/pertanggungjawaban")
def pertanggungjawaban(
    b: PettyCashPertjwbBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = _actor_username(user)
    with db() as c:
        def _do_action():
            branch_id = get_current_branch_id(c)
            if not (b.petty_cash_index_id or '').strip():
                emp_p = (b.pemegang_employee_kode or '').strip() or None
                wrk_p = (b.pemegang_worker_kode or '').strip() or None
                if not (bool(emp_p) ^ bool(wrk_p)):
                    raise HTTPException(400, "Wajib menyertakan petty_cash_index_id ATAU tepat satu pemegang (pemegang_employee_kode / pemegang_worker_kode)")
                cond_h = "employee_kode=?" if emp_p else "worker_kode=?"
                h_val = emp_p or wrk_p
                pc_trigger = row(c.execute(f"SELECT * FROM petty_cash WHERE {cond_h} AND branch_id=? AND tipe='KELUAR' AND status IN ('OUTSTANDING','PARTIAL') AND is_void=0 AND is_active=1 ORDER BY tanggal ASC, created_at ASC LIMIT 1", (h_val, branch_id)).fetchone())
                if not pc_trigger:
                    raise HTTPException(404, "Tidak ditemukan voucher dana kas kecil terbuka untuk pemegang ini pada cabang aktif")
                b.petty_cash_index_id = pc_trigger['index_id']
            else:
                pc_trigger = row(c.execute(
                    "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? "
                    "AND tipe='KELUAR' AND is_void=0 AND is_active=1",
                    (b.petty_cash_index_id, branch_id),
                ).fetchone())
                if not pc_trigger:
                    raise HTTPException(404, "Kas kecil tidak ditemukan pada cabang aktif")
            if not b.is_draft:
                check_period_lock(c, b.tanggal)
            else:
                _require_iso_date(b.tanggal)
            if pc_trigger['status'] not in (
                TransactionStatus.OUTSTANDING.value,
                TransactionStatus.PARTIAL.value,
            ):
                raise HTTPException(
                    400,
                    f"Kas kecil berstatus {pc_trigger['status']} tidak dapat dipertanggungjawabkan.",
                )
            if any(line.tanggal_nota > b.tanggal for line in b.lines):
                raise HTTPException(400, "Tanggal nota tidak boleh melewati tanggal pertanggungjawaban")

            pemegang_emp = pc_trigger['employee_kode']
            pemegang_worker = pc_trigger['worker_kode']
            if bool(pemegang_emp) == bool(pemegang_worker):
                raise HTTPException(409, "Dokumen kas kecil harus memiliki tepat satu pemegang")
            pemegang_inisial = get_pemegang_inisial(pemegang_emp, pemegang_worker)
            holder_lock = f"EMP:{pemegang_emp}" if pemegang_emp else f"WRK:{pemegang_worker}"
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")

            for line in b.lines:
                coa = row(c.execute(
                    "SELECT kode FROM coa WHERE kode=? AND is_active=1 AND is_leaf=1",
                    (line.coa_kode,),
                ).fetchone())
                if not coa:
                    raise HTTPException(400, f"COA beban {line.coa_kode} tidak valid atau tidak aktif")

                if line.cost_center:
                    # ==============================================================================
                    # [CONSOLIDATED TO core.settings.assert_active_cost_center]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # cc = row(c.execute("SELECT status, is_active FROM cost_centers WHERE kode = ?", (line.cost_center,)).fetchone())
                    # if cc and (cc.get('status') == 'Non-Aktif' or cc.get('is_active') == 0):
                    #     raise HTTPException(400, f"Proyek '{line.cost_center}' sudah berstatus Non-Aktif/Selesai. Transaksi biaya baru ditolak.")
                    # ==============================================================================
                    assert_active_cost_center(c, line.cost_center, context="Transaksi biaya")

                if line.rab_komponen_kode:
                    if not line.cost_center:
                        raise HTTPException(
                            400,
                            f"Baris nota yang menaut komponen RAB '{line.rab_komponen_kode}' wajib memilih Pusat Biaya / Proyek.",
                        )
                    valid_rab = c.execute(
                        """
                        SELECT rk.kode
                        FROM rab_komponen rk
                        JOIN rab_item ri ON ri.kode = rk.item_kode
                        JOIN rab_kelompok rkel ON rkel.kode = ri.kelompok_kode
                        JOIN rab_fase rf ON rf.kode = rkel.fase_kode
                        JOIN rab_version rv ON rv.kode = rf.version_kode
                        JOIN rab_project rp ON rp.kode = rv.project_kode
                        WHERE rk.kode = :komponen_kode
                          AND rp.cost_center = :cost_center
                          AND rp.branch_id = :branch_id
                          AND rv.status = 'APPROVED'
                          AND COALESCE(rv.is_active, 1) = 1
                        """,
                        {
                            "komponen_kode": line.rab_komponen_kode,
                            "cost_center": line.cost_center,
                            "branch_id": branch_id,
                        },
                    ).fetchone()
                    if not valid_rab:
                        raise HTTPException(
                            400,
                            f"Komponen RAB '{line.rab_komponen_kode}' tidak ditemukan, belum APPROVED, atau bukan milik proyek '{line.cost_center}'.",
                        )

            total_nota_dec = sum((l.nominal for l in b.lines), from_sen(0))
            total_nota_sen = sum(to_sen(l.nominal) for l in b.lines)

            # ── AUTO-DRAIN / SPILL-OVER LOGIC (FUNGIBLE PIUTANG POOL) ──
            if pemegang_emp:
                cond = "employee_kode=?"
                param = pemegang_emp
            else:
                cond = "worker_kode=?"
                param = pemegang_worker
            
            open_docs = c.execute(f"""
                SELECT index_id, nominal, tanggal 
                FROM petty_cash 
                WHERE {cond} 
                  AND tipe='KELUAR' 
                  AND status IN ('OUTSTANDING', 'PARTIAL') 
                  AND is_void=0 AND is_active=1 AND branch_id=?
                ORDER BY tanggal ASC, created_at ASC
            """, (param, branch_id)).fetchall()

            docs_with_sisa = []
            global_sisa = 0
            for doc in open_docs:
                dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
                doc_sisa = doc['nominal'] - dana_terpakai
                if doc_sisa > 0:
                    docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
                    global_sisa += doc_sisa

            if b.is_draft:
                if b.draft_id:
                    existing_draft = row(c.execute(
                        "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? AND tipe='PERTANGGUNGJAWABAN' AND status='PENDING' AND is_void=0",
                        (b.draft_id, branch_id)
                    ).fetchone())
                    if not existing_draft:
                        raise HTTPException(404, "Draf pertanggungjawaban tidak ditemukan atau sudah tidak aktif")
                    ptjwb_id = b.draft_id
                    c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id=?", (ptjwb_id,))
                    c.execute(
                        "UPDATE petty_cash SET tanggal=?, nominal=?, keterangan=?, updated_at=CURRENT_TIMESTAMP, updated_by=? "
                        "WHERE index_id=? AND branch_id=?",
                        (b.tanggal, total_nota_sen, b.keterangan or '', actor, ptjwb_id, branch_id)
                    )
                else:
                    ts_compact = re.sub(r"\D", "", get_current_time_str())[:14] or get_current_date_str().replace("-", "")
                    ptjwb_id = f"DRF-PTJWB-{ts_compact}"
                    c.execute(
                        "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
                        "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id,link_02) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
                            pemegang_worker, pemegang_inisial, total_nota_sen,
                            b.keterangan or '', TransactionStatus.PENDING.value,
                            actor, '', '', branch_id, b.petty_cash_index_id
                        )
                    )

                for idx, line in enumerate(b.lines):
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            ptjwb_id, idx + 1, line.tanggal_nota, line.no_nota or '',
                            line.keterangan, to_sen(line.nominal), line.coa_kode, line.cost_center,
                            line.rab_komponen_kode, line.rab_ref_meta or '', actor, b.petty_cash_index_id
                        )
                    )

                return {
                    "ok": True,
                    "draft_id": ptjwb_id,
                    "is_draft": True,
                    "total_nota": str(total_nota_dec),
                    "total_nota_sen": total_nota_sen,
                    "pesan": "Draf pertanggungjawaban berhasil disimpan sebagai catatan kerja.",
                }

            if total_nota_sen > global_sisa:
                raise HTTPException(
                    400,
                    f"Total nota melebihi sisa dana kas kecil gabungan ({from_sen(global_sisa)}). "
                    "Auto-Drain dibatalkan karena plafon tidak cukup."
                )

            if b.draft_id:
                existing_draft = row(c.execute(
                    "SELECT * FROM petty_cash WHERE index_id=? AND branch_id=? AND tipe='PERTANGGUNGJAWABAN' AND status='PENDING' AND is_void=0",
                    (b.draft_id, branch_id)
                ).fetchone())
                if not existing_draft:
                    raise HTTPException(404, "Draf pertanggungjawaban tidak ditemukan atau sudah tidak aktif")
                draft_id = b.draft_id
                c.execute("DELETE FROM petty_cash_lines WHERE petty_cash_index_id=?", (draft_id,))
                c.execute("DELETE FROM petty_cash WHERE index_id=? AND branch_id=?", (draft_id, branch_id))
            
            ptjwb_id = generate_kode(c, 'petty_cash_pertanggungjawaban', transaction_date=b.tanggal)
            posted_at = get_current_time_str()

            raw_desc = (b.keterangan or '').strip()
            final_desc = raw_desc if raw_desc else f"Pertanggungjawaban Kas Kecil: {pemegang_inisial}"
            c.execute(
                "INSERT INTO petty_cash(index_id,tanggal,tipe,employee_kode,worker_kode,"
                "pemegang_inisial,nominal,keterangan,status,created_by,posted_at,posted_by,branch_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    ptjwb_id, b.tanggal, 'PERTANGGUNGJAWABAN', pemegang_emp,
                    pemegang_worker, pemegang_inisial, total_nota_sen,
                    final_desc, TransactionStatus.LUNAS.value,
                    actor, posted_at, actor, branch_id,
                ),
            )
            beban_lines = []
            
            remaining_lines = [
                {
                    "tanggal_nota": l.tanggal_nota,
                    "no_nota": l.no_nota,
                    "keterangan": l.keterangan,
                    "coa_kode": l.coa_kode,
                    "cost_center": l.cost_center,
                    "rab_komponen_kode": l.rab_komponen_kode,
                    "rab_ref_meta": l.rab_ref_meta or '',
                    "nominal_sen": to_sen(l.nominal),
                }
                for l in b.lines
            ]
            
            for doc in docs_with_sisa:
                if not remaining_lines:
                    break
                
                doc_sisa = doc['sisa']
                used_in_this_doc = 0
                max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
                
                while remaining_lines and doc_sisa > 0:
                    line = remaining_lines[0]
                    alloc_amount = min(line['nominal_sen'], doc_sisa)
                    
                    max_id += 1
                    c.execute(
                        "INSERT INTO petty_cash_lines(petty_cash_index_id,id,tanggal_nota,no_nota,"
                        "keterangan,nominal,coa_kode,cost_center,rab_komponen_kode,rab_ref_meta,"
                        "created_by,link_02) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            doc['index_id'], max_id, line['tanggal_nota'], line['no_nota'],
                            line['keterangan'], alloc_amount, line['coa_kode'], line['cost_center'],
                            line['rab_komponen_kode'], line['rab_ref_meta'], actor, ptjwb_id,
                        ),
                    )
                    
                    beban_lines.append(JournalLine(
                        coa_kode=line['coa_kode'], debit=from_sen(alloc_amount), 
                        keterangan=line['keterangan'], cost_center=line['cost_center']
                    ))
                    
                    used_in_this_doc += alloc_amount
                    doc_sisa -= alloc_amount
                    line['nominal_sen'] -= alloc_amount
                    
                    if line['nominal_sen'] <= 0:
                        remaining_lines.pop(0)

                # Update doc status
                dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
                new_terpakai = dana_terpakai_sebelumnya + used_in_this_doc
                status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
                c.execute(
                    "UPDATE petty_cash SET status=?,updated_at=CURRENT_TIMESTAMP,updated_by=? "
                    "WHERE index_id=? AND branch_id=?",
                    (status, actor, doc['index_id'], branch_id),
                )
                if c.rowcount != 1:
                    raise HTTPException(409, "Status sumber dana berubah saat pertanggungjawaban diproses")

            # 3. JURNAL GLOBAL SPILL-OVER
            beban_lines.append(JournalLine(require_setting(c, 'akun_kas_kecil', 'Kas Kecil'), kredit=total_nota_dec,
                                           employee_kode=pemegang_emp, worker_kode=pemegang_worker))

            write_journal(c, JournalPayload(tanggal=b.tanggal, no_dokumen=ptjwb_id, modul=SystemModule.KAS_KECIL,
                keterangan=final_desc,
                source_type='petty_cash',
                source_kode=ptjwb_id,
                created_by=actor,
                lines=beban_lines
            ))

            return {
                "ok": True,
                "settlement_id": ptjwb_id,
                "total_nota": str(total_nota_dec),
                "total_nota_sen": total_nota_sen,
                "pesan": "Pertanggungjawaban berhasil diproses",
            }
        return ensure_idempotency(c, idempotency_key, _do_action)
```

### D. `refund_global` (`routes/petty_cash_api.py` baris 1687–1846)
```python
@router.post("/refund-global")
def refund_global(b: PettyCashGlobalRefundBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    if bool(b.pemegang_employee_kode) == bool(b.pemegang_worker_kode):
        raise HTTPException(400, "Isi tepat satu pemegang: pemegang_employee_kode ATAU pemegang_worker_kode.")
    
    actor = _actor_username(user)
    
    with db() as c:
        def _do_action():
            branch_id = get_current_branch_id(c)
            head_branch_id = get_head_branch_id(c)
            holder_lock = f"EMP:{b.pemegang_employee_kode}" if b.pemegang_employee_kode else f"WRK:{b.pemegang_worker_kode}"
            c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holder_lock}")

            refund_date = (b.tanggal or "").strip() or get_current_date_str()
            check_period_lock(c, refund_date)

            # 1. Validasi Akun Bank/Kas Tujuan (Data-Blind, Zero-Hardcode)
            akun_kk = require_setting(c, "akun_kas_kecil", "Kas Kecil")
            target_coa_kode = (b.akun_tujuan_kode or "").strip()
            if not target_coa_kode:
                raise HTTPException(400, "Akun tujuan pengembalian kas kecil wajib diisi.")
            if target_coa_kode == akun_kk:
                raise HTTPException(400, "Akun tujuan tidak boleh sama dengan akun Kas Kecil.")

            coa_row = row(c.execute(
                "SELECT c.kode, c.is_active, c.is_leaf, c.is_contra, "
                "COALESCE(c.anchor_1, '') AS anchor_1, "
                "cat.report_type, cat.normal_balance "
                "FROM coa c JOIN coa_categories cat ON cat.id = c.category_id "
                "WHERE c.kode = ?",
                (target_coa_kode,),
            ).fetchone())
            if (
                not coa_row
                or int(coa_row.get("is_active") or 0) != 1
                or int(coa_row.get("is_leaf") or 0) != 1
                or int(coa_row.get("is_contra") or 0) != 0
                or coa_row.get("report_type") != "BS"
                or coa_row.get("normal_balance") != "D"
            ):
                raise HTTPException(
                    400,
                    "Rekening/akun tujuan tidak valid. Harap pilih akun Kas/Bank aktif (leaf, non-kontra).",
                )

            is_active_bank_coa = bool(row(c.execute(
                "SELECT id FROM bank_accounts WHERE coa_kode = ? AND is_active = 1 AND branch_id = ?",
                (target_coa_kode, head_branch_id),
            ).fetchone()))
            akun_kas_setting = (get_setting(c, "akun_kas", "") or "").strip()
            is_sumber_dana_cash = bool(_scalar(
                c,
                "SELECT 1 FROM sumber_dana WHERE coa_kode = ? AND is_active = 1 "
                "AND UPPER(jenis) = 'CASH' AND branch_id IN (?, ?) LIMIT 1",
                (target_coa_kode, branch_id, head_branch_id),
            ))
            is_cash_physical = (
                coa_row["anchor_1"] == "ROLE_CASH_PHYSICAL"
                or (akun_kas_setting != "" and target_coa_kode == akun_kas_setting)
                or is_sumber_dana_cash
            )
            if not (is_active_bank_coa or is_cash_physical):
                raise HTTPException(400, "Rekening tujuan tidak valid. Harap pilih akun Bank atau Kas Fisik aktif.")
            
            # 2. Identifikasi Entitas (Pemegang Kas)
            if b.pemegang_employee_kode:
                cond, param = "employee_kode=?", b.pemegang_employee_kode
                pemegang_inisial = get_pemegang_inisial(b.pemegang_employee_kode, None)
            else:
                cond, param = "worker_kode=?", b.pemegang_worker_kode
                pemegang_inisial = get_pemegang_inisial(None, b.pemegang_worker_kode)

            # 3. Kumpulkan Seluruh Dokumen yang Masih Terbuka (Floating Pool) s.d. tanggal refund
            open_docs = c.execute(f"""
                SELECT index_id, nominal, tanggal 
                FROM petty_cash 
                WHERE {cond} AND tipe='KELUAR' AND status IN ('OUTSTANDING', 'PARTIAL') AND is_void=0 AND is_active=1 AND branch_id=? AND tanggal <= ?
                ORDER BY tanggal ASC, created_at ASC
            """, (param, branch_id, refund_date)).fetchall()

            docs_with_sisa = []
            global_sisa = 0
            for doc in open_docs:
                dana_terpakai = _active_petty_cash_used_sen(c, doc['index_id'])
                doc_sisa = doc['nominal'] - dana_terpakai
                if doc_sisa > 0:
                    docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
                    global_sisa += doc_sisa

            pengembalian_sen = to_sen(b.nominal)
            if pengembalian_sen > global_sisa:
                raise HTTPException(400, f"Nominal pengembalian (Rp {b.nominal}) melebihi sisa aktual gabungan (Rp {from_sen(global_sisa)}).")

            from core.numbering import generate_kode
            
            # 4. Generate Kode Pembayaran (Payment Receipt) untuk Jurnal Pelunasan
            jnl_kode = generate_kode(c, 'payment', transaction_date=refund_date)

            if b.ref_bank_index:
                from core.audit_links import verify_and_claim_bank_statement
                bank_info = verify_and_claim_bank_statement(
                    c,
                    index_id=b.ref_bank_index,
                    ref_module='petty_cash_refund',
                    ref_kode=jnl_kode,
                    nominal_sen=pengembalian_sen,
                    arah='CR',
                )
                if bank_info.get('coa_kode') != target_coa_kode:
                    raise HTTPException(400, f"Akun tujuan ({target_coa_kode}) tidak sesuai dengan COA rekening bank mutasi ({bank_info.get('coa_kode')}).")

            # 5. Logika Auto-Drain & Injeksi Virtual Line (Anti-Silent Mutation)
            remaining_refund = pengembalian_sen
            for doc in docs_with_sisa:
                if remaining_refund <= 0: break
                
                doc_sisa = doc['sisa']
                alloc_amount = min(remaining_refund, doc_sisa)
                
                max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
                
                # INJEKSI VIRTUAL LINE AGAR RUMUS SUBLEDGER SINKRON
                c.execute(
                    "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by, link_02) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (doc['index_id'], max_id + 1, refund_date, jnl_kode, 'Pengembalian Sisa (Refund Fisik)', alloc_amount, target_coa_kode, None, None, b.ref_bank_index or '', actor, 'REFUND')
                )
                
                # UPDATE STATUS
                new_terpakai = (doc['nominal'] - doc_sisa) + alloc_amount
                new_status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
                c.execute(
                    "UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=? AND status IN ('OUTSTANDING', 'PARTIAL')",
                    (new_status, doc['index_id'], branch_id),
                )
                if c.rowcount != 1:
                    raise HTTPException(409, f"Status kasbon '{doc['index_id']}' berubah secara konkuren.")
                remaining_refund -= alloc_amount

            # 6. Pembuatan Jurnal Pembukuan Otomatis
            from core.journal_service import JournalPayload, JournalLine, write_journal
            from core.enums import SystemModule
            
            write_journal(c, JournalPayload(created_by=actor, tanggal=refund_date, no_dokumen=jnl_kode, modul=SystemModule.KAS_KECIL,
                keterangan=f"Refund Global Kas Kecil: {pemegang_inisial}",
                source_type='petty_cash_refund', source_kode=jnl_kode,
                lines=[
                    JournalLine(target_coa_kode, debit=b.nominal),
                    JournalLine(akun_kk, kredit=b.nominal, employee_kode=b.pemegang_employee_kode, worker_kode=b.pemegang_worker_kode)
                ]
            ))

            return {
                "ok": True,
                "kode": jnl_kode,
                "journal_kode": jnl_kode,
                "pesan": f"Global Refund Rp {b.nominal} berhasil diproses via Auto-Drain.",
            }
        return ensure_idempotency(c, idempotency_key, _do_action)
```

### E. `void_petty_cash_refund` (`routes/petty_cash_api.py` baris 1849–2025)
```python
@router.delete("/refund/{refund_kode}")
def void_petty_cash_refund(
    refund_kode: str,
    reason: str = "Void Refund Kas Kecil",
    user: dict = Depends(get_current_user),
):
    actor = _actor_username(user)
    eff_reason = (reason or "").strip() or f"Void Refund Kas Kecil {refund_kode}"
    with db() as c:
        branch_id = get_current_branch_id(c)

        # 1. Verifikasi jurnal sumber ada dan belum di-void
        jh = row(c.execute(
            "SELECT * FROM journal_header "
            "WHERE kode = ? AND source_type = 'petty_cash_refund' AND branch_id = ?",
            (refund_kode, branch_id),
        ).fetchone())
        if not jh:
            raise HTTPException(404, f"Dokumen refund kas kecil '{refund_kode}' tidak ditemukan pada cabang aktif.")
        if int(jh.get("is_void") or 0) == 1:
            raise HTTPException(400, f"Refund kas kecil '{refund_kode}' sudah dibatalkan sebelumnya.")

        # 2. Check period lock pada tanggal jurnal sumber
        check_period_lock(c, jh["tanggal"])

        # 3. Ambil baris asli subledger refund & pastikan konsisten fail-closed
        orig_lines = rows(c.execute(
            "SELECT pcl.*, pc.employee_kode, pc.worker_kode, pc.nominal AS parent_nominal, "
            "pc.is_void AS parent_is_void, pc.status AS parent_status "
            "FROM petty_cash_lines pcl "
            "JOIN petty_cash pc ON pc.index_id = pcl.petty_cash_index_id "
            "WHERE pcl.no_nota = ? AND COALESCE(pcl.link_02, '') = 'REFUND' AND pc.branch_id = ? "
            "ORDER BY pcl.petty_cash_index_id ASC, pcl.id ASC",
            (refund_kode, branch_id),
        ).fetchall())
        if not orig_lines:
            raise HTTPException(409, f"Baris subledger untuk refund '{refund_kode}' tidak ditemukan; pembatalan ditolak.")
        if any(int(line.get("nominal") or 0) <= 0 for line in orig_lines):
            raise HTTPException(409, f"Nominal baris subledger refund '{refund_kode}' tidak valid; pembatalan ditolak.")

        existing_rev = _scalar(
            c,
            "SELECT COUNT(*) FROM petty_cash_lines pcl "
            "JOIN petty_cash pc ON pc.index_id = pcl.petty_cash_index_id "
            "WHERE pcl.no_nota = ? AND pc.branch_id = ?",
            (f"REV-{refund_kode}", branch_id),
        )
        if int(existing_rev or 0) > 0:
            raise HTTPException(409, f"Baris pembalik subledger 'REV-{refund_kode}' sudah ada; pembatalan ditolak.")

        holders = sorted({
            (f"EMP:{line['employee_kode']}" if line.get("employee_kode") else f"WRK:{line.get('worker_kode')}")
            for line in orig_lines
        })
        if len(holders) != 1 or holders[0].endswith(":None"):
            raise HTTPException(409, "Pemegang dana pada baris subledger refund tidak konsisten.")

        # 4. Lock transaksi pemegang dana konsisten dengan refund_global & del_petty_cash
        c.lock_transaction_key(f"petty-cash-settlement:{branch_id}:{holders[0]}")

        # 5. Guard finalisasi rekonsiliasi bank (petty_cash_refund & journal)
        finalized_bs = c.execute(
            "SELECT bs.index_id, substr(bs.tanggal, 1, 7) AS periode "
            "FROM bank_statements bs "
            "JOIN bank_reconciliation_header brh "
            "  ON brh.account_id = bs.account_id "
            " AND brh.periode = substr(bs.tanggal, 1, 7) "
            " AND brh.branch_id = bs.branch_id "
            "WHERE bs.branch_id = ? AND bs.status = 'POSTED' "
            "  AND bs.ref_module IN ('petty_cash_refund', 'journal') "
            "  AND bs.ref_kode = ? LIMIT 1",
            (branch_id, refund_kode),
        ).fetchone()
        if finalized_bs:
            raise HTTPException(
                409,
                f"Tidak dapat membatalkan refund {refund_kode}: mutasi bank '{finalized_bs['index_id']}' "
                f"berada pada periode rekonsiliasi bank ({finalized_bs['periode']}) yang sudah difinalisasi.",
            )

        # 6. Dual-unclaim bank_statements sebelum void_journal
        from core.audit_links import unclaim_bank_statement_by_ref
        for mod in ("petty_cash_refund", "journal"):
            matched_bs = c.execute(
                "SELECT index_id FROM bank_statements WHERE ref_module = ? AND ref_kode = ? AND branch_id = ?",
                (mod, refund_kode, branch_id),
            ).fetchone()
            if unclaim_bank_statement_by_ref(c, ref_module=mod, ref_kode=refund_kode) and matched_bs:
                c.execute(
                    "UPDATE bank_statements SET link_02 = NULL WHERE index_id = ? AND branch_id = ? AND status = 'STAGING'",
                    (matched_bs["index_id"], branch_id),
                )

        # 7. Void jurnal refund (membuat jurnal balik REV-{refund_kode})
        rev_journal_kode = void_journal(c, no_dokumen=refund_kode, reason=eff_reason, void_by=actor)

        # 8. Catat pembatalan subledger secara append-only (baris kontra negatif)
        affected_doc_ids = []
        seen_docs = set()
        for orig in orig_lines:
            pid = orig["petty_cash_index_id"]
            if pid not in seen_docs:
                seen_docs.add(pid)
                affected_doc_ids.append(pid)
            max_id = _scalar(
                c,
                "SELECT COALESCE(MAX(id), 0) FROM petty_cash_lines WHERE petty_cash_index_id = ?",
                (pid,),
            )
            c.execute(
                "INSERT INTO petty_cash_lines("
                "petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, "
                "coa_kode, cost_center, rab_komponen_kode, rab_ref_meta, created_by, link_02"
                ") VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    pid,
                    int(max_id) + 1,
                    orig["tanggal_nota"],
                    f"REV-{refund_kode}",
                    f"Reversal void refund kas kecil {refund_kode}",
                    -int(orig["nominal"]),
                    orig["coa_kode"],
                    orig.get("cost_center"),
                    orig.get("rab_komponen_kode"),
                    orig.get("rab_ref_meta") or "",
                    actor,
                    "",
                ),
            )

        # 9. Hitung ulang status setiap petty_cash induk terdampak
        for pid in affected_doc_ids:
            parent = row(c.execute(
                "SELECT nominal, status, is_void FROM petty_cash WHERE index_id = ? AND branch_id = ?",
                (pid, branch_id),
            ).fetchone())
            if not parent or int(parent.get("is_void") or 0) == 1:
                raise HTTPException(409, f"Dokumen kas kecil induk '{pid}' tidak ditemukan atau sudah VOID.")
            used_sen = _active_petty_cash_used_sen(c, pid)
            if used_sen < 0:
                raise HTTPException(409, f"Saldo pemakaian kas kecil '{pid}' menjadi negatif; pembatalan ditolak.")
            if used_sen == 0:
                new_status = TransactionStatus.OUTSTANDING.value
            elif used_sen < int(parent["nominal"]):
                new_status = TransactionStatus.PARTIAL.value
            else:
                new_status = TransactionStatus.LUNAS.value
            c.execute(
                "UPDATE petty_cash SET status = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? "
                "WHERE index_id = ? AND branch_id = ?",
                (new_status, actor, pid, branch_id),
            )
            if c.rowcount != 1:
                raise HTTPException(409, f"Gagal memperbarui status dokumen kas kecil '{pid}'.")

        # 10. Audit trail
        write_audit(
            c,
            table="journal_header",
            record_id=refund_kode,
            action="UPDATE",
            old_value=jh,
            new_value={
                "is_void": 1,
                "reversal_kode": rev_journal_kode,
                "affected_petty_cash": affected_doc_ids,
            },
            user=actor,
        )

        return {
            "ok": True,
            "refund_kode": refund_kode,
            "reversal_kode": rev_journal_kode,
            "affected_petty_cash": affected_doc_ids,
            "pesan": f"Refund kas kecil {refund_kode} berhasil dibatalkan.",
        }
```

### F. `cascade_void_petty_cash` (`routes/petty_cash_api.py` baris 2027–2233)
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
                active_ref = c.execute(
                    "SELECT 1 FROM journal_header WHERE kode = ? AND branch_id = ? AND is_void = 0",
                    (ch['no_nota'], branch_id),
                ).fetchone()
                if active_ref:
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
                    refund_jh = c.execute(
                        "SELECT is_void FROM journal_header WHERE kode = ? AND branch_id = ?",
                        (refund_jnl, branch_id),
                    ).fetchone()
                    if refund_jh and int(refund_jh['is_void'] or 0) == 1:
                        continue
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
```

---

## 2. Isi Utuh `tests/test_wave2b3_petty_cash_refund_and_desc.py` (0 Panggilan `_seed_data`)

```python
import os
import sqlite3
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import db, db_adapter
from core.auth import get_current_user
from migrations.runner import _create_database
from routes import petty_cash_api


def _sum_gl_balance_sen(c, coa_kode: str, branch_id: int) -> int:
    row = c.execute(
        "SELECT COALESCE(SUM(jl.debit - jl.kredit), 0) AS bal "
        "FROM journal_lines jl "
        "JOIN journal_header jh ON jh.kode = jl.header_kode "
        "WHERE jl.coa_kode = ? AND jh.branch_id = ?",
        (coa_kode, branch_id),
    ).fetchone()
    return int(row["bal"] or 0) if row else 0


def _sum_petty_cash_subledger_open_sen(c, branch_id: int) -> int:
    docs = c.execute(
        "SELECT index_id, nominal FROM petty_cash "
        "WHERE branch_id = ? AND tipe = 'KELUAR' AND is_void = 0 AND is_active = 1 "
        "AND status IN ('OUTSTANDING', 'PARTIAL', 'LUNAS')",
        (branch_id,),
    ).fetchall()
    total = 0
    for d in docs:
        used = petty_cash_api._active_petty_cash_used_sen(c, d["index_id"])
        total += int(d["nominal"]) - int(used)
    return total


@pytest.fixture()
def clean_env(tmp_path, monkeypatch):
    db_file = tmp_path / "wave2b3_clean.db"
    db_url = f"sqlite:///{db_file}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setattr(db_adapter, "DATABASE_URL", db_url)
    db_adapter.invalidate_schema_cache()

    conn = sqlite3.connect(str(db_file), isolation_level="IMMEDIATE")
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = db_adapter._SQLiteAdapter(conn)
    _create_database(adapter)

    branch_id = 10001
    adapter.execute(
        "INSERT INTO branches(branch_id, kode, nama, is_active) VALUES(?, ?, ?, 1)",
        (branch_id, "CAB-SYN", "Cabang Sintetik"),
    )
    settings_rows = [
        ("current_branch_id", str(branch_id)),
        ("head_branch_id", str(branch_id)),
        ("akun_kas", "X-KAS-SET"),
        ("akun_kas_kecil", "X-KKC-01"),
    ]
    for k, v in settings_rows:
        adapter.execute("INSERT INTO settings(key, value) VALUES(?, ?)", (k, v))

    categories = [
        (1, "CAT-AST", "Aset Lancar Sintetik", "D", "BS", 1, branch_id),
        (2, "CAT-HTG", "Liabilitas Sintetik", "K", "BS", 1, branch_id),
        (3, "CAT-BBN", "Beban Sintetik", "D", "PL", 1, branch_id),
    ]
    for cid, kode, nama, nb, rt, active, bid in categories:
        adapter.execute(
            "INSERT INTO coa_categories(id, kode, nama, normal_balance, report_type, is_active, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?)",
            (cid, kode, nama, nb, rt, active, bid),
        )

    coas = [
        ("X-KKC-01", "Kas Kecil Sintetik", 1, None, 1, 0, 1, "ROLE_PETTY_CASH", branch_id),
        ("X-KAS-FISIK", "Kas Fisik Operasional", 1, None, 1, 0, 1, "ROLE_CASH_PHYSICAL", branch_id),
        ("X-KAS-SET", "Kas Utama Settings", 1, None, 1, 0, 1, None, branch_id),
        ("X-KAS-SD", "Kas Sumber Dana", 1, None, 1, 0, 1, None, branch_id),
        ("X-BANK-01", "Bank Sintetik Aktif", 1, None, 1, 0, 1, "ROLE_BANK_ACCOUNT", branch_id),
        ("X-BANK-OFF", "Bank Nonaktif", 1, None, 1, 0, 1, None, branch_id),
        ("X-BBN-01", "Beban Operasional Sintetik", 3, None, 1, 0, 1, None, branch_id),
        ("X-HTG-01", "Hutang Dagang Sintetik", 2, None, 1, 0, 1, None, branch_id),
        ("X-IND-01", "Akun Induk Non Leaf", 1, None, 0, 0, 1, "ROLE_CASH_PHYSICAL", branch_id),
        ("X-KTR-01", "Akun Kontra Kas", 1, None, 1, 1, 1, "ROLE_CASH_PHYSICAL", branch_id),
        ("X-NON-01", "Akun Kas Nonaktif", 1, None, 1, 0, 0, "ROLE_CASH_PHYSICAL", branch_id),
    ]
    for kode, nama, cat_id, pid, leaf, contra, active, a1, bid in coas:
        adapter.execute(
            "INSERT INTO coa(kode, nama, category_id, parent_id, is_leaf, is_contra, is_active, anchor_1, branch_id) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (kode, nama, cat_id, pid, leaf, contra, active, a1, bid),
        )

    adapter.execute(
        "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES(1, 'BA-SYN-01', 'Bank Sintetik', '9990001', 'PT Sintetik', 'X-BANK-01', 1, ?)",
        (branch_id,),
    )
    adapter.execute(
        "INSERT INTO bank_accounts(id, kode, bank_nama, no_rekening, nama_rekening, coa_kode, is_active, branch_id) "
        "VALUES(2, 'BA-SYN-OFF', 'Bank Nonaktif', '9990002', 'PT Sintetik', 'X-BANK-OFF', 0, ?)",
        (branch_id,),
    )
    adapter.execute(
        "INSERT INTO sumber_dana(kode, nama, jenis, coa_kode, is_active, branch_id) "
        "VALUES('SD-CASH-01', 'Brankas Tunai Sintetik', 'CASH', 'X-KAS-SD', 1, ?)",
        (branch_id,),
    )
    adapter.execute(
        "INSERT INTO employees(kode, nama, status, is_active, branch_id) "
        "VALUES('EMP-SYN-01', 'Pegawai Sintetik', 'Aktif', 1, ?)",
        (branch_id,),
    )

    rules = [
        ("kas_kecil", "Kas Kecil", "ZKK", 3, "monthly", "petty_cash", "index_id"),
        ("petty_cash_pertanggungjawaban", "PTJ Kas Kecil", "ZPTJ", 3, "monthly", "petty_cash", "index_id"),
        ("journal", "Jurnal Umum", "ZJRN", 3, "monthly", "journal_header", "kode"),
        ("payment", "Pembayaran", "ZPAY", 3, "monthly", "journal_header", "kode"),
    ]
    for ename, lbl, pfx, pad, pt, tbl, col in rules:
        adapter.execute(
            "INSERT INTO numbering_rules(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, current_sequence, last_period, is_active) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, 0, '', 1)",
            (ename, lbl, pfx, pad, pt, tbl, col),
        )

    conn.commit()
    conn.close()

    monkeypatch.setattr(petty_cash_api, "get_current_date_str", lambda: "2026-10-20")
    monkeypatch.setattr("core.journal_service.get_current_date_str", lambda: "2026-10-20")

    app = FastAPI()
    app.include_router(petty_cash_api.router)
    app.dependency_overrides[get_current_user] = lambda: {"username": "tester_w2b3", "role": "admin"}
    client = TestClient(app)
    yield client, branch_id

    db_adapter.invalidate_schema_cache()


def _create_and_disburse_advance(client: TestClient, tanggal: str, nominal: int, keterangan: str = "Uang muka") -> str:
    res = client.post(
        "/api/petty-cash",
        json={
            "tanggal": tanggal,
            "tipe": "KELUAR",
            "pemegang_employee_kode": "EMP-SYN-01",
            "nominal": nominal,
            "keterangan": keterangan,
            "sumber_coa_kode": "X-BANK-01",
            "is_direct_disburse": True,
        },
    )
    assert res.status_code == 200, res.text
    return res.json()["index_id"]


def test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix(clean_env):
    client, branch_id = clean_env
    pc_id = _create_and_disburse_advance(client, "2026-10-05", 200000)

    r1 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-06",
            "petty_cash_index_id": pc_id,
            "keterangan": "Beli ATK",
            "lines": [
                {
                    "tanggal_nota": "2026-10-06",
                    "no_nota": "N-001",
                    "keterangan": "Kertas A4",
                    "nominal": 50000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r1.status_code == 200, r1.text
    s1 = r1.json()["settlement_id"]

    r2 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-07",
            "petty_cash_index_id": pc_id,
            "keterangan": "",
            "lines": [
                {
                    "tanggal_nota": "2026-10-07",
                    "no_nota": "N-002",
                    "keterangan": "Tinta",
                    "nominal": 50000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r2.status_code == 200, r2.text
    s2 = r2.json()["settlement_id"]

    with db() as c:
        pc1 = c.execute("SELECT keterangan FROM petty_cash WHERE index_id=? AND branch_id=?", (s1, branch_id)).fetchone()
        jh1 = c.execute("SELECT keterangan FROM journal_header WHERE kode=? AND branch_id=?", (s1, branch_id)).fetchone()
        pc2 = c.execute("SELECT keterangan FROM petty_cash WHERE index_id=? AND branch_id=?", (s2, branch_id)).fetchone()
        jh2 = c.execute("SELECT keterangan FROM journal_header WHERE kode=? AND branch_id=?", (s2, branch_id)).fetchone()

    assert pc1["keterangan"] == "Beli ATK"
    assert jh1["keterangan"] == "Beli ATK"
    assert not pc2["keterangan"].lower().endswith(" nd")
    assert not jh2["keterangan"].lower().endswith(" nd")
    assert pc2["keterangan"] == "Pertanggungjawaban Kas Kecil: EMP"
    assert jh2["keterangan"] == "Pertanggungjawaban Kas Kecil: EMP"


def test_f05a05_refund_global_physical_cash_and_non_cash_guards(clean_env):
    client, branch_id = clean_env
    _create_and_disburse_advance(client, "2026-10-05", 300000)

    # 1. Refund ke Kas Fisik berbasis ROLE_CASH_PHYSICAL (tidak ada di bank_accounts)
    r_phys = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-FISIK",
            "nominal": 50000,
        },
    )
    assert r_phys.status_code == 200, r_phys.text
    body_phys = r_phys.json()
    assert body_phys["ok"] is True
    assert body_phys["kode"] == body_phys["journal_kode"]
    jnl_phys = body_phys["journal_kode"]

    # 2. Refund ke Kas Utama (settings.akun_kas) dan sumber_dana CASH
    r_set = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-SET",
            "nominal": 25000,
        },
    )
    assert r_set.status_code == 200, r_set.text

    r_sd = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-SD",
            "nominal": 25000,
        },
    )
    assert r_sd.status_code == 200, r_sd.text

    with db() as c:
        lines_phys = c.execute(
            "SELECT coa_kode, debit, kredit FROM journal_lines WHERE header_kode=? ORDER BY id",
            (jnl_phys,),
        ).fetchall()
        assert len(lines_phys) == 2
        assert lines_phys[0]["coa_kode"] == "X-KAS-FISIK"
        assert lines_phys[0]["debit"] == 5000000 and lines_phys[0]["kredit"] == 0
        assert lines_phys[1]["coa_kode"] == "X-KKC-01"
        assert lines_phys[1]["debit"] == 0 and lines_phys[1]["kredit"] == 5000000
        assert _sum_gl_balance_sen(c, "X-KKC-01", branch_id) == _sum_petty_cash_subledger_open_sen(c, branch_id)

    # 3. Guard fail-closed untuk COA non-kas/bank
    for bad_coa in ("X-BBN-01", "X-HTG-01", "X-IND-01", "X-KTR-01", "X-NON-01", "X-KKC-01", "X-BANK-OFF"):
        r_bad = client.post(
            "/api/petty-cash/refund-global",
            json={
                "pemegang_employee_kode": "EMP-SYN-01",
                "akun_tujuan_kode": bad_coa,
                "nominal": 10000,
            },
        )
        assert r_bad.status_code == 400, f"Expected 400 for {bad_coa}, got {r_bad.status_code}: {r_bad.text}"

    # 4. Guard mismatch ref_bank_index vs akun_tujuan_kode
    with db() as c:
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, periode, branch_id) "
            "VALUES('BS-MISMATCH-01', 1, '2026-10-10', 'Setor mismatch', 1000000, 'CR', 1000000, '2026-10', ?)",
            (branch_id,),
        )
    r_mm = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-FISIK",
            "nominal": 10000,
            "ref_bank_index": "BS-MISMATCH-01",
        },
    )
    assert r_mm.status_code == 400, r_mm.text
    with db() as c:
        bs = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-MISMATCH-01'").fetchone()
        assert bs["status"] == "STAGING" and bs["ref_module"] == "" and bs["ref_kode"] == ""


def test_f05a05_refund_global_period_lock_and_date_cutoff(clean_env):
    client, branch_id = clean_env
    env_sep = _create_and_disburse_advance(client, "2026-09-10", 100000, "Uang muka Sep")
    with db() as c:
        c.execute(
            "INSERT INTO period_lock(periode, branch_id, status) VALUES('2026-09', ?, 'LOCKED')",
            (branch_id,),
        )

    r_locked = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 50000,
            "tanggal": "2026-09-15",
        },
    )
    assert r_locked.status_code in (400, 403), r_locked.text
    with db() as c:
        pc_sep = c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env_sep,)).fetchone()
        assert pc_sep["status"] == "OUTSTANDING"
        assert c.execute("SELECT COUNT(*) AS cnt FROM petty_cash_lines WHERE petty_cash_index_id=?", (env_sep,)).fetchone()["cnt"] == 0
        assert c.execute("SELECT COUNT(*) AS cnt FROM journal_header WHERE source_type='petty_cash_refund'").fetchone()["cnt"] == 0

    # Cut-off tanggal: amplop masa depan (2026-11-20) tidak boleh tersedot oleh refund 2026-10-15
    env_nov = _create_and_disburse_advance(client, "2026-11-20", 100000, "Uang muka Nov")
    r_over = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 150000,
            "tanggal": "2026-10-15",
        },
    )
    assert r_over.status_code == 400, r_over.text

    r_ok = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 100000,
            "tanggal": "2026-10-15",
        },
    )
    assert r_ok.status_code == 200, r_ok.text
    with db() as c:
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env_sep,)).fetchone()["status"] == "LUNAS"
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env_nov,)).fetchone()["status"] == "OUTSTANDING"
        assert c.execute("SELECT COUNT(*) AS cnt FROM petty_cash_lines WHERE petty_cash_index_id=?", (env_nov,)).fetchone()["cnt"] == 0


def test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile(clean_env):
    client, branch_id = clean_env
    env1 = _create_and_disburse_advance(client, "2026-10-02", 100000, "Amplop 1")
    env2 = _create_and_disburse_advance(client, "2026-10-03", 100000, "Amplop 2")

    # Pertanggungjawaban 30.000 pada env1 -> sisa env1 70.000, env2 100.000
    r_ptj = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-04",
            "petty_cash_index_id": env1,
            "keterangan": "Beli solar",
            "lines": [
                {
                    "tanggal_nota": "2026-10-04",
                    "no_nota": "N-SLR",
                    "keterangan": "Solar",
                    "nominal": 30000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r_ptj.status_code == 200, r_ptj.text

    with db() as c:
        c.execute(
            "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, periode, branch_id) "
            "VALUES('BS-CR-01', 1, '2026-10-10', 'Refund KK', 12000000, 'CR', 12000000, '2026-10', ?)",
            (branch_id,),
        )

    r_ref = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 120000,
            "ref_bank_index": "BS-CR-01",
            "tanggal": "2026-10-10",
        },
    )
    assert r_ref.status_code == 200, r_ref.text
    refund_kode = r_ref.json()["kode"]

    with db() as c:
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env1,)).fetchone()["status"] == "LUNAS"
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env2,)).fetchone()["status"] == "PARTIAL"
        bs_before = c.execute("SELECT status, ref_module, ref_kode FROM bank_statements WHERE index_id='BS-CR-01'").fetchone()
        assert bs_before["status"] == "POSTED" and bs_before["ref_module"] == "petty_cash_refund" and bs_before["ref_kode"] == refund_kode

    # Void refund via endpoint resmi
    r_void = client.delete(f"/api/petty-cash/refund/{refund_kode}")
    assert r_void.status_code == 200, r_void.text

    with db() as c:
        jh_orig = c.execute("SELECT is_void FROM journal_header WHERE kode=? AND branch_id=?", (refund_kode, branch_id)).fetchone()
        jh_rev = c.execute("SELECT kode, is_void, reversal_of_kode FROM journal_header WHERE kode=? AND branch_id=?", (f"REV-{refund_kode}", branch_id)).fetchone()
        assert jh_orig["is_void"] == 1
        assert jh_rev is not None and jh_rev["is_void"] == 0 and jh_rev["reversal_of_kode"] == refund_kode

        rev_jl = c.execute(
            "SELECT COALESCE(SUM(debit),0) AS d, COALESCE(SUM(kredit),0) AS k FROM journal_lines WHERE header_kode=?",
            (f"REV-{refund_kode}",),
        ).fetchone()
        assert rev_jl["d"] == 12000000 and rev_jl["k"] == 12000000

        # Append-only petty_cash_lines: baris asli masih ada + baris kontra negatif ada dengan link_02=''
        orig_pl = c.execute(
            "SELECT petty_cash_index_id, nominal, link_02 FROM petty_cash_lines WHERE no_nota=? ORDER BY petty_cash_index_id",
            (refund_kode,),
        ).fetchall()
        rev_pl = c.execute(
            "SELECT petty_cash_index_id, nominal, link_02 FROM petty_cash_lines WHERE no_nota=? ORDER BY petty_cash_index_id",
            (f"REV-{refund_kode}",),
        ).fetchall()
        assert [(r["petty_cash_index_id"], r["nominal"], r["link_02"]) for r in orig_pl] == [
            (env1, 7000000, "REFUND"),
            (env2, 5000000, "REFUND"),
        ]
        assert [(r["petty_cash_index_id"], r["nominal"], r["link_02"]) for r in rev_pl] == [
            (env1, -7000000, ""),
            (env2, -5000000, ""),
        ]

        # Status amplop pulih & GL-SL 0 sen
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env1,)).fetchone()["status"] == "PARTIAL"
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env2,)).fetchone()["status"] == "OUTSTANDING"
        gl_bal = _sum_gl_balance_sen(c, "X-KKC-01", branch_id)
        sl_bal = _sum_petty_cash_subledger_open_sen(c, branch_id)
        assert gl_bal == 17000000
        assert sl_bal == 17000000
        assert gl_bal - sl_bal == 0

        # Klaim bank_statements kembali STAGING
        bs_after = c.execute("SELECT status, ref_module, ref_kode, link_02 FROM bank_statements WHERE index_id='BS-CR-01'").fetchone()
        assert bs_after["status"] == "STAGING" and bs_after["ref_module"] == "" and bs_after["ref_kode"] == "" and bs_after["link_02"] is None

        # Audit log tercatat
        aud = c.execute(
            "SELECT action FROM audit_log WHERE table_name='journal_header' AND record_id=?",
            (refund_kode,),
        ).fetchone()
        assert aud is not None and aud["action"] == "UPDATE"

    # Double-void ditolak 400
    r_double = client.delete(f"/api/petty-cash/refund/{refund_kode}")
    assert r_double.status_code == 400, r_double.text

    # Setelah refund di-void, env2 (OUTSTANDING) bisa di-void normal dan env1 bisa dipertanggungjawabkan lagi
    r_del_env2 = client.delete(f"/api/petty-cash/{env2}")
    assert r_del_env2.status_code == 200, r_del_env2.text

    r_ptj2 = client.post(
        "/api/petty-cash/pertanggungjawaban",
        json={
            "tanggal": "2026-10-12",
            "petty_cash_index_id": env1,
            "keterangan": "Pelunasan sisa",
            "lines": [
                {
                    "tanggal_nota": "2026-10-12",
                    "no_nota": "N-002",
                    "keterangan": "Oli",
                    "nominal": 70000,
                    "coa_kode": "X-BBN-01",
                }
            ],
        },
    )
    assert r_ptj2.status_code == 200, r_ptj2.text
    with db() as c:
        assert c.execute("SELECT status FROM petty_cash WHERE index_id=?", (env1,)).fetchone()["status"] == "LUNAS"
        assert _sum_gl_balance_sen(c, "X-KKC-01", branch_id) == 0
        assert _sum_petty_cash_subledger_open_sen(c, branch_id) == 0


def test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard(clean_env):
    client, branch_id = clean_env
    _create_and_disburse_advance(client, "2026-10-04", 80000, "Advance Okt")
    r_ref_oct = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 80000,
            "tanggal": "2026-10-12",
        },
    )
    assert r_ref_oct.status_code == 200, r_ref_oct.text
    ref_oct_kode = r_ref_oct.json()["kode"]

    with db() as c:
        c.execute(
            "INSERT INTO bank_statements("
            "index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, "
            "ref_module, ref_kode, status, periode, posted_at, link_02, branch_id"
            ") VALUES("
            "'BS-JNL-OCT', 1, '2026-10-12', 'Matched via Recon', 8000000, 'CR', 8000000, "
            "'journal', ?, 'POSTED', '2026-10', '2026-10-12 10:00:00', 'RECON-MATCH', ?)",
            (ref_oct_kode, branch_id),
        )
        c.execute(
            "INSERT INTO bank_reconciliation_header("
            "kode, account_id, periode, period_start, period_end, status, prepared_at, prepared_by, branch_id"
            ") VALUES('BRH-2026-10', 1, '2026-10', '2026-10-01', '2026-10-31', 'FINALIZED', '2026-10-31 17:00:00', 'admin', ?)",
            (branch_id,),
        )

    r_fin = client.delete(f"/api/petty-cash/refund/{ref_oct_kode}")
    assert r_fin.status_code == 409, r_fin.text

    # Periode non-finalized: matched via ref_module='journal' + link_02 harus ter-unclaim bersih
    _create_and_disburse_advance(client, "2026-11-04", 60000, "Advance Nov")
    r_ref_nov = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-BANK-01",
            "nominal": 60000,
            "tanggal": "2026-11-12",
        },
    )
    assert r_ref_nov.status_code == 200, r_ref_nov.text
    ref_nov_kode = r_ref_nov.json()["kode"]

    with db() as c:
        c.execute(
            "INSERT INTO bank_statements("
            "index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, "
            "ref_module, ref_kode, status, periode, posted_at, link_02, branch_id"
            ") VALUES("
            "'BS-JNL-NOV', 1, '2026-11-12', 'Matched Recon Nov', 6000000, 'CR', 6000000, "
            "'journal', ?, 'POSTED', '2026-11', '2026-11-12 10:00:00', 'RECON-MATCH', ?)",
            (ref_nov_kode, branch_id),
        )

    r_void_nov = client.delete(f"/api/petty-cash/refund/{ref_nov_kode}")
    assert r_void_nov.status_code == 200, r_void_nov.text
    with db() as c:
        bs_nov = c.execute("SELECT status, ref_module, ref_kode, link_02 FROM bank_statements WHERE index_id='BS-JNL-NOV'").fetchone()
        assert bs_nov["status"] == "STAGING" and bs_nov["ref_module"] == "" and bs_nov["ref_kode"] == "" and bs_nov["link_02"] is None


def test_f05a05_cascade_void_parent_after_separate_refund_void(clean_env):
    client, branch_id = clean_env
    env = _create_and_disburse_advance(client, "2026-10-05", 90000, "Advance cascade")
    r_ref = client.post(
        "/api/petty-cash/refund-global",
        json={
            "pemegang_employee_kode": "EMP-SYN-01",
            "akun_tujuan_kode": "X-KAS-FISIK",
            "nominal": 90000,
            "tanggal": "2026-10-06",
        },
    )
    assert r_ref.status_code == 200, r_ref.text
    ref_kode = r_ref.json()["kode"]

    r_vref = client.delete(f"/api/petty-cash/refund/{ref_kode}")
    assert r_vref.status_code == 200, r_vref.text

    with db() as c:
        res_cas = petty_cash_api.cascade_void_petty_cash(c, env, branch_id, "tester_w2b3", reason="Cascade test")
        assert res_cas["ok"] is True
        assert c.execute("SELECT is_void, status FROM petty_cash WHERE index_id=?", (env,)).fetchone()["is_void"] == 1
        assert _sum_gl_balance_sen(c, "X-KKC-01", branch_id) == 0
        assert _sum_petty_cash_subledger_open_sen(c, branch_id) == 0
```

---

## 3. Output Mentah Penuh Eksekusi `pytest` (Foto Sebelum & Foto Sesudah)

### Foto Sebelum (`py -m pytest tests/test_wave2b3_petty_cash_refund_and_desc.py -v`, exit code 1):
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix FAILED [ 16%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_physical_cash_and_non_cash_guards FAILED [ 33%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_period_lock_and_date_cutoff FAILED [ 50%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile FAILED [ 66%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard FAILED [ 83%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_cascade_void_parent_after_separate_refund_void FAILED [100%]

================================== FAILURES ===================================
________ test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix ________

clean_env = (<starlette.testclient.TestClient object at 0x000001BE15791010>, 10001)

    def test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix(clean_env):
        client, branch_id = clean_env
        pc_id = _create_and_disburse_advance(client, "2026-10-05", 200000)
    
        r1 = client.post(
            "/api/petty-cash/pertanggungjawaban",
            json={
                "tanggal": "2026-10-06",
                "petty_cash_index_id": pc_id,
                "keterangan": "Beli ATK",
                "lines": [
                    {
                        "tanggal_nota": "2026-10-06",
                        "no_nota": "N-001",
                        "keterangan": "Kertas A4",
                        "nominal": 50000,
                        "coa_kode": "X-BBN-01",
                    }
                ],
            },
        )
        assert r1.status_code == 200, r1.text
        s1 = r1.json()["settlement_id"]
    
        r2 = client.post(
            "/api/petty-cash/pertanggungjawaban",
            json={
                "tanggal": "2026-10-07",
                "petty_cash_index_id": pc_id,
                "keterangan": "",
                "lines": [
                    {
                        "tanggal_nota": "2026-10-07",
                        "no_nota": "N-002",
                        "keterangan": "Tinta",
                        "nominal": 50000,
                        "coa_kode": "X-BBN-01",
                    }
                ],
            },
        )
        assert r2.status_code == 200, r2.text
        s2 = r2.json()["settlement_id"]
    
        with db() as c:
            pc1 = c.execute("SELECT keterangan FROM petty_cash WHERE index_id=? AND branch_id=?", (s1, branch_id)).fetchone()
            jh1 = c.execute("SELECT keterangan FROM journal_header WHERE kode=? AND branch_id=?", (s1, branch_id)).fetchone()
            pc2 = c.execute("SELECT keterangan FROM petty_cash WHERE index_id=? AND branch_id=?", (s2, branch_id)).fetchone()
            jh2 = c.execute("SELECT keterangan FROM journal_header WHERE kode=? AND branch_id=?", (s2, branch_id)).fetchone()
    
>       assert pc1["keterangan"] == "Beli ATK"
E       AssertionError: assert 'Beli ATK nd' == 'Beli ATK'
E         
E         - Beli ATK
E         + Beli ATK nd
E         ?         +++

tests\test_wave2b3_petty_cash_refund_and_desc.py:215: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-BANK-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KKC-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KKC-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
_________ test_f05a05_refund_global_physical_cash_and_non_cash_guards _________

clean_env = (<starlette.testclient.TestClient object at 0x000001BE157BD090>, 10001)

    def test_f05a05_refund_global_physical_cash_and_non_cash_guards(clean_env):
        client, branch_id = clean_env
        _create_and_disburse_advance(client, "2026-10-05", 300000)
    
        # 1. Refund ke Kas Fisik berbasis ROLE_CASH_PHYSICAL (tidak ada di bank_accounts)
        r_phys = client.post(
            "/api/petty-cash/refund-global",
            json={
                "pemegang_employee_kode": "EMP-SYN-01",
                "akun_tujuan_kode": "X-KAS-FISIK",
                "nominal": 50000,
            },
        )
>       assert r_phys.status_code == 200, r_phys.text
E       AssertionError: {"detail":"Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave2b3_petty_cash_refund_and_desc.py:236: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-BANK-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1789, in refund_global
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1693, in _do_action
    raise HTTPException(400, "Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif.")
fastapi.exceptions.HTTPException: 400: Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif.
____________ test_f05a05_refund_global_period_lock_and_date_cutoff ____________

clean_env = (<starlette.testclient.TestClient object at 0x000001BE144974D0>, 10001)

    def test_f05a05_refund_global_period_lock_and_date_cutoff(clean_env):
        client, branch_id = clean_env
        env_sep = _create_and_disburse_advance(client, "2026-09-10", 100000, "Uang muka Sep")
        with db() as c:
            c.execute(
                "INSERT INTO period_lock(periode, branch_id, status) VALUES('2026-09', ?, 'LOCKED')",
                (branch_id,),
            )
    
        r_locked = client.post(
            "/api/petty-cash/refund-global",
            json={
                "pemegang_employee_kode": "EMP-SYN-01",
                "akun_tujuan_kode": "X-BANK-01",
                "nominal": 50000,
                "tanggal": "2026-09-15",
            },
        )
>       assert r_locked.status_code in (400, 403), r_locked.text
E       AssertionError: {"ok":true,"pesan":"Global Refund Rp 50000 berhasil diproses via Auto-Drain."}
E       assert 200 in (400, 403)
E        +  where 200 = <Response [200 OK]>.status_code

tests\test_wave2b3_petty_cash_refund_and_desc.py:327: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-BANK-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KKC-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
_ test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile _

clean_env = (<starlette.testclient.TestClient object at 0x000001BE155F1480>, 10001)

    def test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile(clean_env):
        client, branch_id = clean_env
        env1 = _create_and_disburse_advance(client, "2026-10-02", 100000, "Amplop 1")
        env2 = _create_and_disburse_advance(client, "2026-10-03", 100000, "Amplop 2")
    
        # Pertanggungjawaban 30.000 pada env1 -> sisa env1 70.000, env2 100.000
        r_ptj = client.post(
            "/api/petty-cash/pertanggungjawaban",
            json={
                "tanggal": "2026-10-04",
                "petty_cash_index_id": env1,
                "keterangan": "Beli solar",
                "lines": [
                    {
                        "tanggal_nota": "2026-10-04",
                        "no_nota": "N-SLR",
                        "keterangan": "Solar",
                        "nominal": 30000,
                        "coa_kode": "X-BBN-01",
                    }
                ],
            },
        )
        assert r_ptj.status_code == 200, r_ptj.text
    
        with db() as c:
            c.execute(
                "INSERT INTO bank_statements(index_id, account_id, tanggal, keterangan, nominal, arah, saldo_setelah, periode, branch_id) "
                "VALUES('BS-CR-01', 1, '2026-10-10', 'Refund KK', 12000000, 'CR', 12000000, '2026-10', ?)",
                (branch_id,),
            )
    
        r_ref = client.post(
            "/api/petty-cash/refund-global",
            json={
                "pemegang_employee_kode": "EMP-SYN-01",
                "akun_tujuan_kode": "X-BANK-01",
                "nominal": 120000,
                "ref_bank_index": "BS-CR-01",
                "tanggal": "2026-10-10",
            },
        )
        assert r_ref.status_code == 200, r_ref.text
>       refund_kode = r_ref.json()["kode"]
E       KeyError: 'kode'

tests\test_wave2b3_petty_cash_refund_and_desc.py:406: KeyError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-BANK-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-BANK-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KKC-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KKC-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
__ test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard ___

clean_env = (<starlette.testclient.TestClient object at 0x000001BE159F42B0>, 10001)

    def test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard(clean_env):
        client, branch_id = clean_env
        _create_and_disburse_advance(client, "2026-10-04", 80000, "Advance Okt")
        r_ref_oct = client.post(
            "/api/petty-cash/refund-global",
            json={
                "pemegang_employee_kode": "EMP-SYN-01",
                "akun_tujuan_kode": "X-BANK-01",
                "nominal": 80000,
                "tanggal": "2026-10-12",
            },
        )
        assert r_ref_oct.status_code == 200, r_ref_oct.text
>       ref_oct_kode = r_ref_oct.json()["kode"]
E       KeyError: 'kode'

tests\test_wave2b3_petty_cash_refund_and_desc.py:513: KeyError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-BANK-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA 'X-KKC-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
_________ test_f05a05_cascade_void_parent_after_separate_refund_void __________

clean_env = (<starlette.testclient.TestClient object at 0x000001BE1560E8D0>, 10001)

    def test_f05a05_cascade_void_parent_after_separate_refund_void(clean_env):
        client, branch_id = clean_env
        env = _create_and_disburse_advance(client, "2026-10-05", 90000, "Advance cascade")
        r_ref = client.post(
            "/api/petty-cash/refund-global",
            json={
                "pemegang_employee_kode": "EMP-SYN-01",
                "akun_tujuan_kode": "X-KAS-FISIK",
                "nominal": 90000,
                "tanggal": "2026-10-06",
            },
        )
>       assert r_ref.status_code == 200, r_ref.text
E       AssertionError: {"detail":"Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif."}
E       assert 400 == 200
E        +  where 400 = <Response [400 Bad Request]>.status_code

tests\test_wave2b3_petty_cash_refund_and_desc.py:579: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA 'X-BANK-01' (Aset Lancar Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1789, in refund_global
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py", line 1693, in _do_action
    raise HTTPException(400, "Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif.")
fastapi.exceptions.HTTPException: 400: Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif.
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 535 warnings
tests/test_wave2b3_petty_cash_refund_and_desc.py: 108 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 535 warnings
tests/test_wave2b3_petty_cash_refund_and_desc.py: 146 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix
FAILED tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_physical_cash_and_non_cash_guards
FAILED tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_period_lock_and_date_cutoff
FAILED tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile
FAILED tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard
FAILED tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_cascade_void_parent_after_separate_refund_void
====================== 6 failed, 1324 warnings in 10.49s ======================
```

### Foto Sesudah (`py -m pytest tests/test_wave2b3_petty_cash_refund_and_desc.py -v`, exit code 0):
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix PASSED [ 16%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_physical_cash_and_non_cash_guards PASSED [ 33%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_refund_global_period_lock_and_date_cutoff PASSED [ 50%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile PASSED [ 66%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard PASSED [ 83%]
tests/test_wave2b3_petty_cash_refund_and_desc.py::test_f05a05_cascade_void_parent_after_separate_refund_void PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 536 warnings
tests/test_wave2b3_petty_cash_refund_and_desc.py: 114 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 536 warnings
tests/test_wave2b3_petty_cash_refund_and_desc.py: 162 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
====================== 6 passed, 1348 warnings in 9.93s =======================
```
