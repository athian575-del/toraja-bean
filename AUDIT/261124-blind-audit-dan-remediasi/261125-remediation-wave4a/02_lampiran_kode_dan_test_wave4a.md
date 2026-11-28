# Lampiran Verbatim Kode Produksi, Berkas Uji & Output Pytest — Wave 4A

## 1. Isi Akhir Verbatim `routes/inventory_api.py` (Baris 1065–1592)

```python
@router.post("/movements")
def create_movement(
    body: MovementInput,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):
    actor = user.get("username", "system")
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        if body.jenis not in ("IN", "OUT", "ADJ+", "ADJ-", "TRANSFER"):
            raise HTTPException(status_code=400, detail=f"Jenis movement '{body.jenis}' tidak valid.")
            
        try:
            datetime.strptime(body.tgl_transaksi, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="tgl_transaksi harus berformat YYYY-MM-DD")
            
        if not body.lines:
            raise HTTPException(status_code=400, detail="Lines tidak boleh kosong")
            
        if body.jenis == "TRANSFER":
            if not body.target_location_kode:
                raise HTTPException(status_code=400, detail="target_location_kode wajib diisi untuk TRANSFER")
            if body.location_kode.strip() == body.target_location_kode.strip():
                raise HTTPException(status_code=400, detail="Lokasi asal dan lokasi tujuan TRANSFER tidak boleh sama.")
            if (body.cost_center and body.cost_center.strip()) or (body.target_cost_center and body.target_cost_center.strip()):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Mutasi TRANSFER hanya untuk perpindahan fisik antar-gudang (tidak boleh mengisi cost_center atau target_cost_center). "
                        "Pemakaian barang ke proyek wajib melalui mutasi OUT, dan pengembalian sisa utuh lewat modul Pengembalian Material Proyek."
                    ),
                )

        def _do_action():
            _check_period_lock(c, body.tgl_transaksi)
            
            # [FIX-AUDIT] Zombie Entity Transact (location_kode and target_location_kode)
            loc = c.execute("SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1", (body.location_kode, branch_id)).fetchone()  # [FIX-02] branch_id filter
            if not loc:
                raise HTTPException(status_code=400, detail=f"Lokasi asal '{body.location_kode}' tidak valid, tidak aktif, atau bukan milik cabang ini.")
                
            if body.target_location_kode:
                tloc = c.execute("SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1", (body.target_location_kode, branch_id)).fetchone()  # [FIX-02] branch_id filter
                if not tloc:
                    raise HTTPException(status_code=400, detail=f"Lokasi tujuan '{body.target_location_kode}' tidak valid, tidak aktif, atau bukan milik cabang ini.")

            movement_kode = generate_kode(c, 'inv_movement', transaction_date=body.tgl_transaksi)
            now_str = get_current_time_str()
            
            link_01 = None
            if body.jenis == "TRANSFER":
                import json
                link_01 = json.dumps({
                    "target_location_kode": body.target_location_kode,
                    "target_cost_center": body.target_cost_center
                })
            
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, keterangan, created_at, created_by, branch_id, location_kode, link_01) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (movement_kode, body.tgl_transaksi, body.jenis, body.ref_dokumen, 'POSTED', body.cost_center, body.keterangan, now_str, user["username"], branch_id, body.location_kode, link_01)
            )
        
            jnl_lines = []
        
            line_id_counter = 0  # [FIX-07] Counter global unik per INSERT (bukan per baris input)
            for index, line in enumerate(body.lines, start=1):
                if line.qty <= 0:
                    raise HTTPException(status_code=400, detail=f"Quantity must be greater than 0. Found {line.qty} for item {line.inv_item_kode}")
                
                item = c.execute(
                    "SELECT id, kode, nama, category_kode, harga_beli_wa, jenis FROM inv_items WHERE kode = ? AND is_active = 1",
                    (line.inv_item_kode,)
                ).fetchone()
            
                if not item:
                    raise HTTPException(status_code=404, detail=f"Item {line.inv_item_kode} tidak ditemukan atau tidak aktif")

                # [FIX-AUDIT] JASA Bypass: item bertipe JASA tidak boleh dimutasi sebagai stok fisik
                if item["jenis"] == "JASA":
                    raise HTTPException(
                        status_code=400,
                        detail=f"Item '{item['nama']}' bertipe JASA tidak dapat dimutasi sebagai stok fisik. "
                               f"Item JASA hanya boleh masuk ke Jurnal biaya/pengeluaran."
                    )
                
                coa_persediaan, coa_hpp = resolve_accounts(c, item["category_kode"])
                if not coa_persediaan or not coa_hpp:
                    raise HTTPException(status_code=400, detail=f"Akun Persediaan/HPP tidak terkonfigurasi untuk item {line.inv_item_kode}")
                
                assert_leaf_coa(c, coa_persediaan, "Akun Persediaan")
                assert_leaf_coa(c, coa_hpp, "Akun HPP")
                
                # Fetch current stock at location
                stock_row = c.execute(
                    "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    (item["kode"], body.location_kode, branch_id)
                ).fetchone()
                current_stok_location = stock_row["stok_qty"] if stock_row else 0.0

                c.lock_transaction_key(f"inventory-val:{branch_id}:{item['kode']}")

                # Global stock for WA calculation
                total_stok_row = c.execute(
                    "SELECT SUM(stok_qty) as total FROM inv_stock_balances WHERE inv_item_kode = ? AND branch_id = ?",
                    (item["kode"], branch_id)
                ).fetchone()
                current_qty = total_stok_row["total"] if total_stok_row and total_stok_row["total"] else 0.0
                
                harga_satuan_sen = to_sen(line.harga_satuan) if line.harga_satuan is not None else 0
                line_total_sen = multiply_money(harga_satuan_sen, line.qty)
            
                if body.jenis in ("IN", "ADJ+"):
                    if line.harga_satuan is None or line.harga_satuan < 0:
                        raise HTTPException(status_code=400, detail=f"harga_satuan wajib diisi untuk penerimaan. Found {line.harga_satuan}")
                    
                    no_lot = line.no_lot.strip() if line.no_lot and line.no_lot.strip() else ""
                    if no_lot:
                        lot = c.execute(
                            "SELECT id, qty_awal, qty_sisa, branch_id FROM inv_lots WHERE inv_item_kode = ? AND no_lot = ?",
                            (item["kode"], no_lot),
                        ).fetchone()
                        if lot and int(lot["branch_id"]) != int(branch_id):
                            raise HTTPException(status_code=409, detail=f"Lot '{no_lot}' untuk item '{item['kode']}' sudah terdaftar pada cabang lain")
                    
                        if lot:
                            adjust_lot_balance(
                                c,
                                lot_id=lot["id"],
                                branch_id=branch_id,
                                qty_delta=line.qty,
                                also_adjust_initial=True,
                                expired_date=line.expired_date,
                            )
                            lot_id = lot["id"]
                        else:
                            lot_id = c.execute(
                                "INSERT INTO inv_lots (inv_item_kode, no_lot, expired_date, qty_awal, qty_sisa, created_at, created_by, branch_id) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                                (item["kode"], no_lot, line.expired_date, float(line.qty), float(line.qty), now_str, user["username"], branch_id)
                            ).scalar()
                    else:
                        lot_id = None
                    
                    incoming_qty = float(line.qty)
                    # Valuasi perpetual persediaan (F05)
                    apply_receipt(c, item_kode=item["kode"], branch_id=branch_id, qty=incoming_qty, total_cost_sen=line_total_sen)
                
                    line_id_counter += 1  # [FIX-07] Increment untuk IN/ADJ+
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], lot_id, float(line.qty), harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                    )
                    
                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.location_kode,
                        branch_id=branch_id,
                        qty_delta=line.qty,
                        updated_at=now_str,
                    )
                
                    credit_coa = _resolve_surplus_coa(c) if body.jenis == "ADJ+" else coa_hpp
                    jnl_lines.append(JournalLine(coa_kode=coa_persediaan, debit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                    jnl_lines.append(JournalLine(coa_kode=credit_coa, kredit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                
                elif body.jenis in ("OUT", "ADJ-"):
                    qty_needed = float(line.qty)
                    qty_needed_dec = line.qty if isinstance(line.qty, Decimal) else Decimal(str(qty_needed))
                    no_lot = line.no_lot.strip() if line.no_lot and line.no_lot.strip() else ""
                    lot_id = None
                    if no_lot:
                        lot = c.execute(
                            "SELECT id, no_lot, qty_sisa FROM inv_lots WHERE inv_item_kode = ? AND no_lot = ? AND branch_id = ?",
                            (item["kode"], no_lot, branch_id),
                        ).fetchone()
                        if not lot:
                            raise HTTPException(
                                status_code=400,
                                detail=f"Lot '{no_lot}' untuk item '{item['nama']}' tidak ditemukan pada cabang aktif.",
                            )
                        adjust_lot_balance(
                            c,
                            lot_id=lot["id"],
                            branch_id=branch_id,
                            qty_delta=-qty_needed_dec,
                            insufficient_status_code=409,
                            insufficient_detail=f"Sisa stok di lot '{lot['no_lot']}' tidak mencukupi. Diminta: {qty_needed_dec}.",
                        )
                        lot_id = lot["id"]

                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.location_kode,
                        branch_id=branch_id,
                        qty_delta=-qty_needed_dec,
                        updated_at=now_str,
                        require_existing=True,
                        insufficient_status_code=400,
                        insufficient_detail=f"Stok fisik item '{item['nama']}' di lokasi '{body.location_kode}' tidak mencukupi atau kosong saat diproses.",
                        missing_detail=f"Stok fisik item '{item['nama']}' di lokasi '{body.location_kode}' tidak mencukupi atau kosong saat diproses.",
                    )

                    # Valuasi perpetual persediaan (F05)
                    val_res = apply_issue(c, item_kode=item["kode"], branch_id=branch_id, qty=qty_needed)
                    line_total_sen = val_res["cogs_sen"]
                    harga_satuan_sen = _display_wa(line_total_sen, qty_needed_dec) if qty_needed_dec > 0 else 0

                    line_id_counter += 1  # [FIX-07] Increment untuk OUT/ADJ-
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], lot_id, float(qty_needed_dec), harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                    )
                
                    debit_coa = _resolve_selisih_coa(c, item["category_kode"], coa_hpp) if body.jenis == "ADJ-" else coa_hpp
                    jnl_lines.append(JournalLine(coa_kode=debit_coa, debit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                    jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                
                elif body.jenis == "TRANSFER":
                    # Transfer antar-lokasi SAMA branch: TIDAK menyentuh valuasi item–branch (§8.6).
                    qty_dec = line.qty if isinstance(line.qty, Decimal) else Decimal(str(line.qty))
                    qty_val = float(qty_dec)
                    tq, tv = get_branch_valuation(c, item["kode"], branch_id)
                    if tq > 0 and qty_dec < tq:
                        line_total_sen = _round_half_up_sen((Decimal(tv) * qty_dec) / tq)
                    elif tq > 0:
                        line_total_sen = tv
                    else:
                        line_total_sen = 0
                    harga_satuan_sen = _display_wa(line_total_sen, qty_dec)
                
                    line_id_counter += 1  # [FIX-07] Increment untuk TRANSFER
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], None, qty_val, harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                    )
                    
                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.location_kode,
                        branch_id=branch_id,
                        qty_delta=-qty_dec,
                        updated_at=now_str,
                        require_existing=True,
                        insufficient_status_code=409,
                        insufficient_detail=f"Race condition: Stok transfer '{item['nama']}' tidak mencukupi saat diproses.",
                        missing_detail=f"Race condition: Stok transfer '{item['nama']}' tidak mencukupi saat diproses.",
                    )
                    adjust_location_stock_balance(
                        c,
                        item_kode=item["kode"],
                        location_kode=body.target_location_kode,
                        branch_id=branch_id,
                        qty_delta=qty_dec,
                        updated_at=now_str,
                    )
                    
            if jnl_lines:
                payload = JournalPayload(created_by=actor, tanggal=body.tgl_transaksi,
                    no_dokumen=movement_kode,
                    modul=SystemModule.INVENTORY,
                    keterangan=body.keterangan or f"Inventory Movement {body.jenis} - {movement_kode}",
                    cost_center=body.cost_center or "",
                    source_type="inv_movements",
                    source_kode=movement_kode,
                    lines=jnl_lines
                )
                write_journal(c, payload)
            
            return {"ok": True, "kode": movement_kode}

        return ensure_idempotency(c, idempotency_key, _do_action)


# ──────────────────────────────────────────
#  VOID MOVEMENT
# ──────────────────────────────────────────

class VoidBody(BaseModel):
    void_reason: str


def _is_paired_ghost_movement(c, mv: dict, branch_id: int) -> bool:
    """Deteksi Ghost Movement berpasangan IN <-> OUT secara relasional."""
    jenis = str(mv.get("jenis") or "").upper()
    if jenis not in ("IN", "OUT"):
        return False
    ref = str(mv.get("ref_dokumen") or "").strip()
    cc = str(mv.get("cost_center") or "").strip()
    loc = str(mv.get("location_kode") or "").strip()
    if not ref or not cc or not loc:
        return False
    opposite = "OUT" if jenis == "IN" else "IN"
    partner = c.execute(
        "SELECT 1 FROM inv_movements "
        "WHERE kode <> ? AND jenis = ? AND ref_dokumen = ? AND branch_id = ? "
        "AND location_kode = ? AND cost_center = ? AND status IN ('POSTED', 'VOID') "
        "LIMIT 1",
        (mv["kode"], opposite, ref, branch_id, loc, cc),
    ).fetchone()
    return partner is not None


def _void_movement_core(
    c,
    movement_kode: str,
    void_reason: str,
    branch_id: int,
    void_by: str = 'system',
    allow_source_cascade: bool = False,
) -> None:
    now = get_current_time_str()
    c.lock_transaction_key(f"inv-movement:{movement_kode}")

    c.execute("SELECT * FROM inv_movements WHERE kode = ? AND branch_id = ?", (movement_kode, branch_id))
    mv = row(c.fetchone())
    if not mv:
        raise HTTPException(status_code=404, detail="Movement tidak ditemukan")

    if not allow_source_cascade and mv.get("ref_dokumen"):
        ref = str(mv["ref_dokumen"]).strip()
        st_row = c.execute(
            "SELECT kode FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
            (ref, branch_id),
        ).fetchone()
        if st_row:
            raise HTTPException(
                status_code=409,
                detail=f"Movement ini dihasilkan oleh Stock Opname '{ref}'. Lakukan pembatalan melalui modul Stock Opname.",
            )
        if ref == f"RETURN-{mv['kode']}" or ref.startswith("RETURN-"):
            raise HTTPException(
                status_code=409,
                detail=f"Movement ini dihasilkan oleh Pengembalian Material Proyek '{ref}'. Lakukan pembatalan melalui modul Pengembalian Material Proyek.",
            )

        candidates = [ref]
        for pfx in ("PINV-", "SINV-", "INV-", "POS-"):
            if ref.startswith(pfx):
                stripped = ref[len(pfx):]
                if stripped and stripped not in candidates:
                    candidates.append(stripped)

        for doc_kode in candidates:
            pinv = c.execute(
                "SELECT kode FROM purchase_invoices WHERE kode = ? AND branch_id = ?",
                (doc_kode, branch_id),
            ).fetchone()
            if pinv:
                raise HTTPException(
                    status_code=409,
                    detail=f"Movement ini dihasilkan oleh Faktur Pembelian '{ref}'. Lakukan pembatalan melalui modul Faktur Pembelian.",
                )
            sinv = row(c.execute(
                "SELECT kode, anchor_1 FROM sales_invoices WHERE kode = ? AND branch_id = ?",
                (doc_kode, branch_id),
            ).fetchone())
            if sinv:
                is_direct_cash = (str(sinv.get("anchor_1") or "").strip().upper() == "DIRECT_CASH")
                if not is_direct_cash:
                    pay_dc = c.execute(
                        "SELECT 1 FROM payment_in_lines pil "
                        "JOIN payment_in_header pih ON pih.kode = pil.header_kode "
                        "WHERE pil.sales_invoice_kode = ? AND pil.branch_id = ? "
                        "AND pih.branch_id = ? AND UPPER(COALESCE(pih.anchor_1, '')) = 'DIRECT_CASH' "
                        "LIMIT 1",
                        (sinv["kode"], branch_id, branch_id),
                    ).fetchone()
                    is_direct_cash = pay_dc is not None
                if is_direct_cash:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Movement ini dihasilkan oleh Penjualan Kas Langsung (POS) '{ref}'. Lakukan pembatalan melalui modul Penjualan Kas Langsung.",
                    )
                raise HTTPException(
                    status_code=409,
                    detail=f"Movement ini dihasilkan oleh Faktur Penjualan '{ref}'. Lakukan pembatalan melalui modul Faktur Penjualan.",
                )
    
    _check_period_lock(c, mv.get("tgl_transaksi") or "")

    if mv["status"] == TransactionStatus.VOID.value:
        raise HTTPException(status_code=400, detail="Movement sudah di-void")

    c.execute("SELECT * FROM inv_movement_lines WHERE header_kode = ? AND branch_id = ?", (movement_kode, branch_id))
    mv_lines = rows(c.fetchall())
    jenis = mv["jenis"]
    header_location_kode = mv["location_kode"]

    # Pre-validate reversal untuk IN
    if jenis in ("IN", "ADJ+"):
        for ln in mv_lines:
            line_qty_dec = _quantize_qty(ln["qty"])
            c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?", (ln["inv_item_kode"], header_location_kode, branch_id))
            stock = row(c.fetchone())
            stok_qty_dec = _quantize_qty(stock["stok_qty"] if stock else 0)
            if stok_qty_dec - line_qty_dec < 0:
                raise HTTPException(status_code=400, detail=f"Stok item {ln['inv_item_kode']} di lokasi {header_location_kode} tidak cukup untuk reversal void")
            if ln["lot_id"]:
                c.execute("SELECT qty_sisa FROM inv_lots WHERE id = ? AND branch_id = ?", (ln["lot_id"], branch_id))
                lot = row(c.fetchone())
                if lot and _quantize_qty(lot["qty_sisa"]) - line_qty_dec < 0:
                    raise HTTPException(status_code=400, detail=f"Stok lot {ln['lot_id']} tidak cukup untuk reversal void")

    # Reversal valuasi persediaan historis F05 (exact movement total, tanpa clamp)
    # Ghost Movement berpasangan tidak pernah menyentuh inv_valuation_balances.
    if not _is_paired_ghost_movement(c, mv, branch_id):
        reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)

    for ln in mv_lines:
        line_qty_dec = _quantize_qty(ln["qty"])
        if jenis in ("IN", "ADJ+"):
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=header_location_kode,
                branch_id=branch_id,
                qty_delta=-line_qty_dec,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi {header_location_kode} tidak cukup untuk reversal void",
                missing_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi {header_location_kode} tidak cukup untuk reversal void",
            )
            if ln["lot_id"]:
                adjust_lot_balance(
                    c,
                    lot_id=ln["lot_id"],
                    branch_id=branch_id,
                    qty_delta=-line_qty_dec,
                    insufficient_status_code=409,
                    insufficient_detail=f"Race condition: Stok lot {ln['lot_id']} tidak cukup untuk reversal void",
                    missing_status_code=409,
                    missing_detail=f"Race condition: Stok lot {ln['lot_id']} tidak cukup untuk reversal void",
                )

        elif jenis in ("OUT", "ADJ-"):
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=header_location_kode,
                branch_id=branch_id,
                qty_delta=line_qty_dec,
                require_existing=True,
            )
            if ln["lot_id"]:
                adjust_lot_balance(
                    c,
                    lot_id=ln["lot_id"],
                    branch_id=branch_id,
                    qty_delta=line_qty_dec,
                )
                
        elif jenis == "TRANSFER":
            import json
            target_loc = None
            if mv["link_01"]:
                try:
                    meta = json.loads(mv["link_01"])
                    target_loc = meta.get("target_location_kode")
                except:
                    pass
            if not target_loc:
                raise HTTPException(status_code=400, detail="Target location untuk TRANSFER tidak ditemukan dalam metadata (link_01)")
            
            # Reverse: add stock back to origin, deduct from target
            c.execute("SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?", (ln["inv_item_kode"], target_loc, branch_id))
            target_stock = row(c.fetchone())
            if target_stock and _quantize_qty(target_stock["stok_qty"]) - line_qty_dec < 0:
                raise HTTPException(status_code=400, detail=f"Stok item {ln['inv_item_kode']} di lokasi target {target_loc} tidak cukup untuk direverse (sudah terpakai)")

            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=target_loc,
                branch_id=branch_id,
                qty_delta=-line_qty_dec,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi target {target_loc} tidak cukup untuk direverse (sudah terpakai)",
                missing_detail=f"Race condition: Stok item {ln['inv_item_kode']} di lokasi target {target_loc} tidak cukup untuk direverse (sudah terpakai)",
            )
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=header_location_kode,
                branch_id=branch_id,
                qty_delta=line_qty_dec,
                require_existing=True,
            )

    c.execute(
        "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
        (TransactionStatus.VOID.value, void_reason, now, void_by, movement_kode, branch_id),
    )
    if c.rowcount != 1:
        raise HTTPException(status_code=409, detail="Movement sudah di-void atau berubah status secara konkuren.")
    void_journal(c, mv["kode"], void_reason, void_by, require_journal=False)
    write_audit(
        c,
        "inv_movements",
        movement_kode,
        "UPDATE",
        old_value={"status": "POSTED"},
        new_value={
            "status": TransactionStatus.VOID.value,
            "void_reason": void_reason,
            "void_by": void_by,
        },
        user=void_by,
    )


@router.post("/movements/{kode}/void")
def void_movement(kode: str, body: VoidBody, user: dict = Depends(get_current_user)):
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        _void_movement_core(c, movement_kode=kode, void_reason=body.void_reason, branch_id=branch_id, void_by=user["username"])
        return {"ok": True}
```

---

## 2. Isi Akhir Verbatim `core/inventory_valuation.py`

### A. Baris 401–420 (Pasca-penghapusan `apply_stocktake`)

```python
def apply_issue(c, item_kode: str, branch_id: int, qty: float) -> dict:
    """Wrapper untuk backward compatibility dengan issue_value."""
    val_sen = issue_value(c, item_kode, branch_id, qty)
    val = get_or_create_valuation(c, item_kode, branch_id)
    return {
        "item_kode": item_kode,
        "branch_id": branch_id,
        "qty_issued": float(qty),
        "cogs_sen": val_sen,
        "new_qty": float(val["qty_on_hand"]),
        "new_value_sen": int(val["inventory_value_sen"]),
        "is_jasa": is_jasa_item(c, item_kode)
    }


def reconcile_valuation_balances(c, branch_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Rekonsiliasi F05 — REPORT-ONLY (tanpa menulis saldo/jurnal), §8.11."""
```

### B. Baris 925–1279 (`execute_invoice_inventory_flow`)

```python
def execute_invoice_inventory_flow(
    c, *,
    direction: str,                # 'IN' (Purchase) atau 'OUT' (Sales)
    invoice_kode: str,
    tanggal: str,
    location_kode: str,
    lines_data: list,
    actor: str = 'system',
    journal_lines: Optional[list] = None,
    ref_prefix: str = "INV"
) -> List[str]:
    """
    Mengelola siklus lengkap pergerakan inventori faktur dan Ghost Movement proyek:
    1. Bypass item jenis JASA (tidak memotong saldo fisik atau valuasi).
    2. Pergerakan FISIK normal (IN/OUT) dengan upsert/update inv_stock_balances dan inv_lots.
    3. Ghost Movement jika FISIK dibeli untuk Proyek/Cost Center (IN langsung OUT tanpa jurnal atau valuasi).
    4. Integrasi Valuasi Moving Weighted Average (PSAK 14) via apply_receipt / issue_value.
    5. Pencatatan jurnal inventori:
       - Purchase non-proyek: DR Persediaan, CR HPP via write_journal.
       - Sales: DR HPP, CR Persediaan dialirkan ke journal_lines sink.
    Mengembalikan daftar kode dokumen pergerakan (inv_movements.kode) yang dibuat.
    """
    if not is_inventory_enabled(c):
        return []

    branch_id = get_current_branch_id(c)
    now_str = get_current_time_str()
    movement_codes: List[str] = []

    if direction == 'IN':
        for line in lines_data:
            item_kode = line.get("inv_item_kode")
            if not item_kode:
                continue

            item = line.get("item_data")
            if not item:
                item = row(c.execute(
                    "SELECT kode, nama, category_kode, jenis, harga_beli_wa FROM inv_items WHERE kode = ?",
                    (item_kode,)
                ).fetchone())

            if not item or item.get("jenis") == 'JASA':
                continue

            qty_in = line.get("qty") or 0
            if qty_in <= 0:
                continue

            line_id = line.get("line_id", 1)
            lot_id = line.get("lot_id")
            cost_center = line.get("cost_center")
            header_cost_center = line.get("header_cost_center")

            # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-05 / T-12)]
            # Catatan Audit: Pada DBV-87, validasi qty > 0 dan total_line >= 0 pada inv_movement_lines
            # ditegakkan di lapisan aplikasi Python. Penambahan CHECK constraint fisik di DDL
            # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
            total_line = line.get("total_line")
            if total_line is None:
                nom_sen = line.get("nom_sen", 0)
                diskon_sen = line.get("diskon_sen", 0)
                absorb_sen = line.get("absorb_sen", 0)
                if not absorb_sen and "line_taxes" in line:
                    company_is_pkp = line.get("company_is_pkp", True)
                    absorb_sen = sum(
                        t
                        for _tk, t, _tr in line["line_taxes"]
                        if str(_tr.get("jenis") or "").strip().upper() == "PB1"
                        or (str(_tr.get("jenis") or "").strip().upper() == "PPN" and not company_is_pkp)
                    )
                total_line = (nom_sen - diskon_sen) + absorb_sen
            if int(total_line or 0) < 0:
                raise HTTPException(400, f"Total nilai baris inventori '{item['kode']}' tidak boleh negatif.")

            harga_satuan = int((Decimal(int(total_line)) / _to_decimal_qty(qty_in)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_in > 0 else 0

            cc_val = cost_center or header_cost_center
            if not cc_val:
                # 2. Wire Valuasi Persediaan PSAK 14 (Hanya jika BUKAN proyek)
                apply_receipt(
                    c,
                    item_kode=item["kode"],
                    branch_id=branch_id,
                    qty=qty_in,
                    total_cost_sen=total_line,
                )

                # 3. Resolve COA
                coa_persediaan = line.get("coa_persediaan")
                coa_hpp = line.get("coa_hpp")
                if not coa_persediaan or not coa_hpp:
                    coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
                if not coa_persediaan or not coa_hpp:
                    raise HTTPException(400, "COA inventori belum dikonfigurasi")

                # 4. Generate no_dokumen movement
                no_mv = generate_kode(c, "inv_movement", transaction_date=tanggal)

                # 5. INSERT inv_movements
                c.execute(
                    """INSERT INTO inv_movements
                           (kode, tgl_transaksi, jenis,
                            ref_dokumen, status, cost_center,
                            keterangan, location_kode, created_at, created_by, branch_id)
                       VALUES (?, ?, 'IN', ?, 'POSTED', ?,
                               ?, ?, ?, 'system', ?)""",
                    (no_mv, tanggal,
                     f"{ref_prefix}-{invoice_kode}",
                     header_cost_center or None,
                     f"Auto dari invoice {invoice_kode}", location_kode,
                     now_str, branch_id)
                )

                # 6. INSERT inv_movement_lines (NET per PSAK 14)
                c.execute(
                    """INSERT INTO inv_movement_lines
                           (header_kode, id, inv_item_kode, lot_id,
                            qty, harga_satuan, total, keterangan, location_kode, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                    (no_mv, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, location_kode, branch_id)
                )

                # 7. Update stok_qty di inv_stock_balances
                upsert_stock_balance(
                    c,
                    item_kode=item["kode"],
                    location_kode=location_kode,
                    branch_id=branch_id,
                    qty_delta=qty_in
                )

                # 8. Update qty_sisa di inv_lots jika lot_id ada
                if lot_id is not None:
                    adjust_lot_balance(
                        c,
                        lot_id=lot_id,
                        branch_id=branch_id,
                        qty_delta=qty_in,
                    )

                # 9. Jurnal mutasi gudang ditiadakan (PSAK 14 / WORKPLAN 2026-10-13):
                # Faktur pembelian gudang kini langsung mendebit Persediaan (DR Persediaan, CR Hutang).
                # Mutasi fisik gudang murni mencatat logistik & valuasi tanpa membuat jurnal semu DR Persediaan / CR HPP.
                movement_codes.append(no_mv)
            else:
                # 10. GHOST MOVEMENT: IN lalu OUT ke Proyek (Fisik keluar, tanpa jurnal atau valuator)
                no_mv_in = generate_kode(c, "inv_movement", transaction_date=tanggal)
                c.execute(
                    """INSERT INTO inv_movements
                           (kode, tgl_transaksi, jenis,
                            ref_dokumen, status, cost_center,
                            keterangan, location_kode, created_at, created_by, branch_id)
                       VALUES (?, ?, 'IN', ?, 'POSTED', ?,
                               ?, ?, ?, 'system', ?)""",
                    (no_mv_in, tanggal,
                     f"{ref_prefix}-{invoice_kode}", cc_val,
                     f"Auto dari invoice {invoice_kode}", location_kode,
                     now_str, branch_id)
                )
                c.execute(
                    """INSERT INTO inv_movement_lines
                           (header_kode, id, inv_item_kode, lot_id,
                            qty, harga_satuan, total, keterangan, location_kode, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                    (no_mv_in, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, location_kode, branch_id)
                )
                upsert_stock_balance(
                    c,
                    item_kode=item["kode"],
                    location_kode=location_kode,
                    branch_id=branch_id,
                    qty_delta=qty_in
                )
                if lot_id is not None:
                    adjust_lot_balance(
                        c,
                        lot_id=lot_id,
                        branch_id=branch_id,
                        qty_delta=qty_in,
                    )
                movement_codes.append(no_mv_in)

                no_mv_out = generate_kode(c, "inv_movement", transaction_date=tanggal)
                c.execute(
                    """INSERT INTO inv_movements
                           (kode, tgl_transaksi, jenis,
                            ref_dokumen, status, cost_center,
                            keterangan, location_kode, created_at, created_by, branch_id)
                       VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                               ?, ?, ?, 'system', ?)""",
                    (no_mv_out, tanggal,
                     f"{ref_prefix}-{invoice_kode}", cc_val,
                     f"Auto issue ke Proyek {cc_val} (Ghost)", location_kode,
                     now_str, branch_id)
                )
                c.execute(
                    """INSERT INTO inv_movement_lines
                           (header_kode, id, inv_item_kode, lot_id,
                            qty, harga_satuan, total, keterangan, location_kode, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                    (no_mv_out, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, location_kode, branch_id)
                )
                adjust_location_stock_balance(
                    c,
                    item_kode=item["kode"],
                    location_kode=location_kode,
                    branch_id=branch_id,
                    qty_delta=-_to_decimal_qty(qty_in),
                    require_existing=True,
                )
                if lot_id is not None:
                    adjust_lot_balance(
                        c,
                        lot_id=lot_id,
                        branch_id=branch_id,
                        qty_delta=-_to_decimal_qty(qty_in),
                    )
                movement_codes.append(no_mv_out)

    elif direction == 'OUT':
        for line in lines_data:
            item_kode = line.get("inv_item_kode")
            if not item_kode:
                continue

            # 1. Validasi item ada
            item = row(c.execute(
                "SELECT kode, harga_beli_wa, category_kode, jenis "
                "FROM inv_items WHERE kode = ? AND is_active = 1",
                (item_kode,)
            ).fetchone())
            if not item:
                raise HTTPException(400, f"Item kode={item_kode} tidak ditemukan atau tidak aktif")

            if item.get("jenis") == 'JASA':
                continue

            qty_out = line.get("qty") or 0
            if qty_out <= 0:
                continue

            line_id = line.get("line_id", 1)
            lot_id = line.get("lot_id")
            cost_center = line.get("cost_center")
            header_cost_center = line.get("header_cost_center")

            # Ambil stok dari location_kode yang dipilih
            stock_bal = row(c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                (item["kode"], location_kode, branch_id)
            ).fetchone())

            stok_lama_dec = _quantize_qty(stock_bal["stok_qty"] if stock_bal else 0)
            qty_out_dec = _to_decimal_qty(qty_out)
            wa_lama = get_valuation_unit_cost_sen(c, item["kode"], branch_id)

            if stok_lama_dec < qty_out_dec:
                raise HTTPException(
                    400,
                    f"Stok tidak cukup untuk {item_kode} di lokasi {location_kode}. Tersedia: {stok_lama_dec}, Dibutuhkan: {qty_out_dec}"
                )

            if wa_lama <= 0 and str(item.get("jenis") or "").upper() in ("FISIK", "RAKITAN"):
                raise HTTPException(
                    400,
                    f"Item '{item['kode']}' memiliki Nilai Perolehan Rata-Rata (WA) Rp 0 pada cabang aktif. Tidak dapat membukukan HPP Persediaan fisik tanpa valuasi."
                )

            # 3. Resolve COA
            coa_persediaan = line.get("coa_persediaan")
            coa_hpp = line.get("coa_hpp")
            if not coa_persediaan or not coa_hpp:
                coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
            if not coa_persediaan or not coa_hpp:
                raise HTTPException(400, "COA inventori belum dikonfigurasi")

            # 4. Generate no_dokumen movement
            no_mv = generate_kode(c, "inv_movement", transaction_date=tanggal)

            # 5. INSERT inv_movements
            c.execute(
                """INSERT INTO inv_movements
                       (kode, tgl_transaksi, jenis,
                        ref_dokumen, status, cost_center,
                        keterangan, location_kode, created_at, created_by, branch_id)
                   VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                           ?, ?, ?, 'system', ?)""",
                (no_mv, tanggal,
                 f"{ref_prefix}-{invoice_kode}",
                 cost_center or header_cost_center or None,
                 f"Auto dari sales invoice {invoice_kode}", location_kode,
                 now_str, branch_id)
            )

            # 6. Drain Valuation Balance via core.inventory_valuation (PSAK 14)
            hpp_line = issue_value(c, item["kode"], branch_id, qty_out, source_type="sales", source_kode=invoice_kode, actor=actor)
            harga_satuan_cogs = int((Decimal(int(hpp_line)) / _to_decimal_qty(qty_out)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if qty_out > 0 else 0

            # 7. INSERT inv_movement_lines (HPP)
            c.execute(
                """INSERT INTO inv_movement_lines
                       (header_kode, id, inv_item_kode, lot_id,
                        qty, harga_satuan, total, keterangan, location_kode, branch_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)""",
                (no_mv, line_id, item["kode"], lot_id,
                 qty_out, harga_satuan_cogs, hpp_line, location_kode, branch_id)
            )

            # 8. Update stok_qty di inv_stock_balances (Anti-TOCTOU Concurrency Guard berbasis Decimal)
            adjust_location_stock_balance(
                c,
                item_kode=item["kode"],
                location_kode=location_kode,
                branch_id=branch_id,
                qty_delta=-qty_out_dec,
                require_existing=True,
                insufficient_status_code=400,
                insufficient_detail=f"Stok item '{item['kode']}' di lokasi '{location_kode}' tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
                missing_detail=f"Stok item '{item['kode']}' di lokasi '{location_kode}' tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
            )

            if lot_id is not None:
                adjust_lot_balance(
                    c,
                    lot_id=lot_id,
                    branch_id=branch_id,
                    qty_delta=-qty_out_dec,
                    insufficient_status_code=400,
                    insufficient_detail=f"Sisa kuota lot ID {lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
                    missing_status_code=400,
                    missing_detail=f"Sisa kuota lot ID {lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard).",
                )

            # 9. Add HPP Jurnal lines ke journal_lines sink jika disediakan
            if journal_lines is not None:
                journal_lines.append(JournalLine(
                    coa_kode=coa_hpp,
                    debit=from_sen(hpp_line),
                    keterangan=f"HPP Penjualan: {ref_prefix}-{invoice_kode}",
                    cost_center=header_cost_center or cost_center
                ))
                journal_lines.append(JournalLine(
                    coa_kode=coa_persediaan,
                    kredit=from_sen(hpp_line),
                    keterangan=f"Persediaan Keluar: {ref_prefix}-{invoice_kode}",
                    cost_center=header_cost_center or cost_center
                ))

            movement_codes.append(no_mv)

    return movement_codes
```

---

## 3. Isi Utuh `tests/test_wave4a_inventory_lot_transfer_void_ghost.py` (Baris 1–684)

```python
import json
from decimal import Decimal
import pytest
from fastapi import HTTPException

from core.db_adapter import db, invalidate_schema_cache, row
from core.version import SCHEMA_VERSION_INT
from core.inventory_valuation import (
    execute_invoice_inventory_flow,
    get_branch_valuation,
    receive_value,
    upsert_stock_balance,
)
from migrations.runner import _create_database
from routes.inventory_api import (
    MovementInput,
    MovementLineInput,
    VoidBody,
    _void_movement_core,
    create_movement,
    void_movement,
)


BRANCH_ID = 10001
ACTOR = {"id": 1, "username": "executor_w4a", "role": "admin"}


def _setup_synthetic_db(db_path: str) -> None:
    """Bangun DB kosong murni dari _create_database (0 _seed_data) dengan COA/master/prefix sintetik."""
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO schema_version (version, notes) VALUES (?, ?)",
            (SCHEMA_VERSION_INT, "wave4a-zero-contamination"),
        )
        c.execute(
            "INSERT INTO branches (branch_id, kode, nama, is_active) VALUES (?, 'CAB-SYN', 'Cabang Sintetik', 1)",
            (BRANCH_ID,),
        )
        settings_rows = [
            ("current_branch_id", str(BRANCH_ID)),
            ("head_branch_id", str(BRANCH_ID)),
            ("inv_enabled", "1"),
            ("inv_coa_persediaan", "9101"),
            ("inv_coa_hpp", "9501"),
            ("akun_beban_selisih_persediaan", "9601"),
            ("akun_pendapatan_lain", "9401"),
            ("akun_pendapatan_utama", "9401"),
        ]
        for k, v in settings_rows:
            c.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (k, v))

        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (901, 'CAT-BS-D', 'Aset Sintetik', 'D', 'BS', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (902, 'CAT-PL-D', 'Beban Sintetik', 'D', 'PL', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (903, 'CAT-PL-K', 'Pendapatan Sintetik', 'K', 'PL', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO coa_categories (id, kode, nama, normal_balance, report_type, branch_id) "
            "VALUES (904, 'CAT-BS-K', 'Liabilitas Sintetik', 'K', 'BS', ?)",
            (BRANCH_ID,),
        )

        coa_rows = [
            ("9101", "Persediaan Sintetik", 901, None),
            ("9501", "HPP Sintetik", 902, "ROLE_COGS"),
            ("9601", "Beban Selisih Sintetik", 902, None),
            ("9401", "Pendapatan Lain Sintetik", 903, "ROLE_REVENUE_OTHER"),
            ("9201", "Hutang Usaha Sintetik", 904, None),
        ]
        for kode, nama, cat_id, anchor_1 in coa_rows:
            c.execute(
                "INSERT INTO coa (kode, nama, category_id, is_leaf, is_active, branch_id, anchor_1) "
                "VALUES (?, ?, ?, 1, 1, ?, ?)",
                (kode, nama, cat_id, BRANCH_ID, anchor_1),
            )

        rules = [
            ("inv_movement", "Inventory Movement", "XMV", 4, "monthly", "inv_movements", "kode"),
            ("inv_stocktake", "Stock Opname", "XOP", 4, "monthly", "inv_stocktakes", "kode"),
            ("journal", "Jurnal", "XJR", 4, "monthly", "journal_header", "kode"),
            ("purchase_invoice", "Faktur Beli", "XPB", 4, "monthly", "purchase_invoices", "kode"),
            ("sales_invoice", "Faktur Jual", "XPJ", 4, "monthly", "sales_invoices", "kode"),
            ("payment", "Payment", "XPY", 4, "monthly", "journal_header", "kode"),
        ]
        for ent, lbl, pfx, pad, ptype, tbl, col in rules:
            c.execute(
                "INSERT INTO numbering_rules "
                "(entity_name, label, prefix, sequence_padding, period_type, table_name, column_name, is_active) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
                (ent, lbl, pfx, pad, ptype, tbl, col),
            )

        c.execute(
            "INSERT INTO inv_categories (kode, nama, coa_persediaan_kode, coa_hpp_kode, coa_penjualan_barang_kode, branch_id) "
            "VALUES ('KAT-SYN', 'Kategori Sintetik', '9101', '9501', '9401', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-A', 'Gudang A Sintetik', 'GUDANG_UTAMA', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_locations (kode, nama, jenis_lokasi, is_active, branch_id) "
            "VALUES ('LOC-B', 'Gudang B Sintetik', 'GUDANG_CABANG', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-FISIK', 'Barang Fisik Sintetik', 'FISIK', 'KAT-SYN', 'UNIT', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO inv_items (kode, nama, jenis, category_kode, satuan, is_active, branch_id) "
            "VALUES ('ITM-RAKIT', 'Barang Rakitan Sintetik', 'RAKITAN', 'KAT-SYN', 'SET', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO cost_centers (kode, nama, status, is_active, branch_id) "
            "VALUES ('PRY-01', 'Proyek Sintetik 01', 'Aktif', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO vendors (kode, nama, is_active, branch_id) "
            "VALUES ('SUP-SYN', 'Vendor Sintetik', 1, ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO customers (kode, nama, is_active, branch_id) "
            "VALUES ('CLN-SYN', 'Customer Sintetik', 1, ?)",
            (BRANCH_ID,),
        )


@pytest.fixture()
def env_db(tmp_path, monkeypatch):
    db_file = tmp_path / "wave4a_synth.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    invalidate_schema_cache()

    import sqlite3
    from core.db_adapter import _SQLiteAdapter

    conn = sqlite3.connect(str(db_file))
    conn.execute("PRAGMA foreign_keys = ON")
    adapter = _SQLiteAdapter(conn)
    _create_database(adapter)
    conn.commit()
    conn.close()

    invalidate_schema_cache()
    _setup_synthetic_db(str(db_file))
    yield str(db_file)
    invalidate_schema_cache()


def test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot(env_db):
    res_in = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-10",
            jenis="IN",
            location_kode="LOC-A",
            lines=[
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("5"),
                    harga_satuan=Decimal("10000"),
                    no_lot=None,
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR,
    )
    res_adj = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-10",
            jenis="ADJ+",
            location_kode="LOC-A",
            lines=[
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("2"),
                    harga_satuan=Decimal("10000"),
                    no_lot="   ",
                )
            ],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with db() as c:
        lot_count = c.execute("SELECT COUNT(*) FROM inv_lots").scalar()
        assert lot_count == 0
        line_in = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_in["kode"],)
        ).fetchone())
        line_adj = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_adj["kode"],)
        ).fetchone())
        assert line_in["lot_id"] is None
        assert line_adj["lot_id"] is None
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("7")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("7")
        assert vv == 7_000_000


def test_02_out_and_adj_minus_without_lot_on_non_lot_stock(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("10"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("10"), total_value_sen=10_000_000)

    res_out = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-11",
            jenis="OUT",
            location_kode="LOC-A",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("4"), no_lot=None)],
        ),
        idempotency_key=None,
        user=ACTOR,
    )
    res_adj = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-11",
            jenis="ADJ-",
            location_kode="LOC-A",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("1"), no_lot="   ")],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with db() as c:
        assert c.execute("SELECT COUNT(*) FROM inv_lots").scalar() == 0
        line_out = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_out["kode"],)
        ).fetchone())
        line_adj = row(c.execute(
            "SELECT lot_id FROM inv_movement_lines WHERE header_kode = ?", (res_adj["kode"],)
        ).fetchone())
        assert line_out["lot_id"] is None
        assert line_adj["lot_id"] is None
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("5")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("5")
        assert vv == 5_000_000


def test_03_out_with_explicit_lot_validation_and_atomicity(env_db):
    create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-12",
            jenis="IN",
            location_kode="LOC-A",
            lines=[
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("6"),
                    harga_satuan=Decimal("10000"),
                    no_lot="LOT-EXP-01",
                ),
                MovementLineInput(
                    inv_item_kode="ITM-FISIK",
                    qty=Decimal("10"),
                    harga_satuan=Decimal("10000"),
                    no_lot="LOT-EXP-02",
                ),
            ],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with pytest.raises(HTTPException) as exc_missing:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-12",
                jenis="OUT",
                location_kode="LOC-A",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"), no_lot="LOT-TIDAK-ADA")],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc_missing.value.status_code in (400, 409)

    with pytest.raises(HTTPException) as exc_insufficient:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-12",
                jenis="OUT",
                location_kode="LOC-A",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("8"), no_lot="LOT-EXP-01")],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc_insufficient.value.status_code in (400, 409)

    with db() as c:
        lot1 = row(c.execute("SELECT qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-01'").fetchone())
        lot2 = row(c.execute("SELECT qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-02'").fetchone())
        assert Decimal(str(lot1["qty_sisa"])) == Decimal("6")
        assert Decimal(str(lot2["qty_sisa"])) == Decimal("10")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("16")
        assert vv == 16_000_000

    res_ok = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-12",
            jenis="OUT",
            location_kode="LOC-A",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("4"), no_lot="LOT-EXP-01")],
        ),
        idempotency_key=None,
        user=ACTOR,
    )
    with db() as c:
        lot1 = row(c.execute("SELECT id, qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-01'").fetchone())
        lot2 = row(c.execute("SELECT qty_sisa FROM inv_lots WHERE no_lot='LOT-EXP-02'").fetchone())
        ln = row(c.execute("SELECT lot_id FROM inv_movement_lines WHERE header_kode=?", (res_ok["kode"],)).fetchone())
        assert Decimal(str(lot1["qty_sisa"])) == Decimal("2")
        assert Decimal(str(lot2["qty_sisa"])) == Decimal("10")
        assert ln["lot_id"] == lot1["id"]


def test_04_transfer_same_location_rejected(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)

    with pytest.raises(HTTPException) as exc:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-13",
                jenis="TRANSFER",
                location_kode="LOC-A",
                target_location_kode="LOC-A",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"))],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc.value.status_code == 400


def test_05_transfer_with_cost_center_or_target_cost_center_rejected(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)

    with pytest.raises(HTTPException) as exc1:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-13",
                jenis="TRANSFER",
                location_kode="LOC-A",
                target_location_kode="LOC-B",
                cost_center="PRY-01",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"))],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc1.value.status_code == 400
    assert "OUT" in exc1.value.detail and "Pengembalian Material Proyek" in exc1.value.detail

    with pytest.raises(HTTPException) as exc2:
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-13",
                jenis="TRANSFER",
                location_kode="LOC-A",
                target_location_kode="LOC-B",
                target_cost_center="PRY-01",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("2"))],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    assert exc2.value.status_code == 400
    assert "OUT" in exc2.value.detail and "Pengembalian Material Proyek" in exc2.value.detail


def test_06_transfer_valid_zero_gl_journal(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("10"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("10"), total_value_sen=10_000_000)

    res = create_movement(
        body=MovementInput(
            tgl_transaksi="2026-11-14",
            jenis="TRANSFER",
            location_kode="LOC-A",
            target_location_kode="LOC-B",
            lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("4"))],
        ),
        idempotency_key=None,
        user=ACTOR,
    )

    with db() as c:
        stk_a = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        stk_b = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-B' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk_a["stok_qty"])) == Decimal("6")
        assert Decimal(str(stk_b["stok_qty"])) == Decimal("4")
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("10")
        assert vv == 10_000_000
        jnl_count = c.execute(
            "SELECT COUNT(*) FROM journal_header WHERE source_type='inv_movements' AND source_kode=?",
            (res["kode"],),
        ).scalar()
        assert jnl_count == 0


def test_07_void_movement_relational_parent_guards_and_audit_log(env_db):
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("20"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("20"), total_value_sen=20_000_000)

        # Parent records dengan prefix sintetik non-standar
        c.execute(
            "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, location_kode, branch_id) "
            "VALUES ('XOP-2611-001', '2026-11-15', 'POSTED', 'LOC-A', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, status, location_kode, branch_id) "
            "VALUES ('XPB-2611-001', '2026-11-15', 'SUP-SYN', 'OUTSTANDING', 'LOC-A', ?)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO sales_invoices (kode, tanggal, customer_kode, status, location_kode, branch_id, anchor_1) "
            "VALUES ('XPJ-2611-001', '2026-11-15', 'CLN-SYN', 'OUTSTANDING', 'LOC-A', ?, NULL)",
            (BRANCH_ID,),
        )
        c.execute(
            "INSERT INTO sales_invoices (kode, tanggal, customer_kode, status, location_kode, branch_id, anchor_1) "
            "VALUES ('XPJ-2611-002', '2026-11-15', 'CLN-SYN', 'LUNAS', 'LOC-A', ?, 'DIRECT_CASH')",
            (BRANCH_ID,),
        )

        # Movements linked to those parent docs + manual movement
        parent_mvs = [
            ("XMV-STK", "ADJ-", "XOP-2611-001"),
            ("XMV-RET", "IN", "RETURN-XMV-RET"),
            ("XMV-PINV", "IN", "INV-XPB-2611-001"),
            ("XMV-SINV", "OUT", "INV-XPJ-2611-001"),
            ("XMV-POS", "OUT", "INV-XPJ-2611-002"),
            ("XMV-MAN", "OUT", "MANUAL-NOTE-01"),
        ]
        for mk, jns, ref in parent_mvs:
            c.execute(
                "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, location_kode, branch_id) "
                "VALUES (?, '2026-11-15', ?, ?, 'POSTED', 'LOC-A', ?)",
                (mk, jns, ref, BRANCH_ID),
            )
            c.execute(
                "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, location_kode, branch_id) "
                "VALUES (?, 1, 'ITM-FISIK', NULL, 1, 1000000, 1000000, 'LOC-A', ?)",
                (mk, BRANCH_ID),
            )

    expected_blocks = [
        ("XMV-STK", "Stock Opname"),
        ("XMV-RET", "Pengembalian Material Proyek"),
        ("XMV-PINV", "Faktur Pembelian"),
        ("XMV-SINV", "Faktur Penjualan"),
        ("XMV-POS", "Penjualan Kas Langsung"),
    ]
    for mk, expected_phrase in expected_blocks:
        with pytest.raises(HTTPException) as exc:
            void_movement(mk, VoidBody(void_reason="Coba void langsung"), user=ACTOR)
        assert exc.value.status_code == 409
        assert expected_phrase in exc.value.detail

    # Manual movement void succeeds and writes audit_log
    res = void_movement("XMV-MAN", VoidBody(void_reason="Koreksi manual"), user=ACTOR)
    assert res == {"ok": True}

    with db() as c:
        mv_row = row(c.execute("SELECT status, void_reason, void_by FROM inv_movements WHERE kode='XMV-MAN'").fetchone())
        assert mv_row["status"] == "VOID"
        aud = row(c.execute(
            "SELECT table_name, record_id, action, old_value, new_value, user "
            "FROM audit_log WHERE table_name='inv_movements' AND record_id='XMV-MAN'"
        ).fetchone())
        assert aud is not None
        assert aud["action"] == "UPDATE"
        assert aud["user"] == ACTOR["username"]
        assert json.loads(aud["old_value"]) == {"status": "POSTED"}
        new_val = json.loads(aud["new_value"])
        assert new_val["status"] == "VOID"
        assert new_val["void_reason"] == "Koreksi manual"
        assert new_val["void_by"] == ACTOR["username"]


def test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock(env_db):
    # Case A: stok gudang 0 saat ghost movement diposting
    with db() as c:
        mvs_zero = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="XPB-2611-101",
            tanggal="2026-11-16",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 3.0,
                    "cost_center": "PRY-01",
                    "total_line": 9_900_000,
                }
            ],
            actor="executor_w4a",
        )
        assert len(mvs_zero) == 2

    with db() as c:
        # Void urutan LIFO (OUT lalu IN)
        for mk in reversed(mvs_zero):
            _void_movement_core(
                c,
                movement_kode=mk,
                void_reason="Cascade void faktur proyek nol stok",
                branch_id=BRANCH_ID,
                void_by="executor_w4a",
                allow_source_cascade=True,
            )
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("0")
        assert vv == 0
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("0")

    # Case B: ada stok gudang lain (5 unit @ Rp 10.000 = 5_000_000 sen),
    # sedangkan ghost movement bernilai lebih besar (9_900_000 sen).
    with db() as c:
        upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
        receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)
        mvs_nonzero = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="XPB-2611-102",
            tanggal="2026-11-16",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 3.0,
                    "cost_center": "PRY-01",
                    "total_line": 9_900_000,
                }
            ],
            actor="executor_w4a",
        )
        assert len(mvs_nonzero) == 2

    with db() as c:
        # Void urutan IN dulu baru OUT (uji bebas urutan saat stok gudang mencukupi)
        for mk in mvs_nonzero:
            _void_movement_core(
                c,
                movement_kode=mk,
                void_reason="Cascade void faktur proyek dengan stok gudang lain",
                branch_id=BRANCH_ID,
                void_by="executor_w4a",
                allow_source_cascade=True,
            )
        vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
        assert vq == Decimal("5")
        assert vv == 5_000_000
        stk = row(c.execute(
            "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
            (BRANCH_ID,),
        ).fetchone())
        assert Decimal(str(stk["stok_qty"])) == Decimal("5")


def test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard(env_db):
    with db() as c:
        mvs_in = execute_invoice_inventory_flow(
            c,
            direction="IN",
            invoice_kode="XPB-2611-201",
            tanggal="2026-11-17",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 5.0,
                    "total_line": 5_000_000,
                },
                {
                    "line_id": 2,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 2.0,
                    "cost_center": "PRY-01",
                    "total_line": 2_000_000,
                },
            ],
            actor="executor_w4a",
        )
        jnl_sink = []
        mvs_out = execute_invoice_inventory_flow(
            c,
            direction="OUT",
            invoice_kode="XPJ-2611-201",
            tanggal="2026-11-17",
            location_kode="LOC-A",
            lines_data=[
                {
                    "line_id": 1,
                    "inv_item_kode": "ITM-FISIK",
                    "qty": 2.0,
                }
            ],
            actor="executor_w4a",
            journal_lines=jnl_sink,
        )
        all_mvs = mvs_in + mvs_out
        assert len(all_mvs) == 4
        for mk in all_mvs:
            ln = row(c.execute(
                "SELECT location_kode FROM inv_movement_lines WHERE header_kode = ?", (mk,)
            ).fetchone())
            assert ln["location_kode"] == "LOC-A"

        # Item RAKITAN dengan stok fisik 3 tapi valuasi Rp 0 wajib ditolak HTTP 400
        upsert_stock_balance(c, item_kode="ITM-RAKIT", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("3"))
        with pytest.raises(HTTPException) as exc_rakit:
            execute_invoice_inventory_flow(
                c,
                direction="OUT",
                invoice_kode="XPJ-2611-202",
                tanggal="2026-11-17",
                location_kode="LOC-A",
                lines_data=[
                    {
                        "line_id": 1,
                        "inv_item_kode": "ITM-RAKIT",
                        "qty": 1.0,
                    }
                ],
                actor="executor_w4a",
                journal_lines=[],
            )
        assert exc_rakit.value.status_code == 400
```

---

## 4. Output Mentah Penuh Pytest — Foto Sebelum

Perintah:
```powershell
py -m pytest tests/test_wave4a_inventory_lot_transfer_void_ghost.py -v
```

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 9 items

tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot FAILED [ 11%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_02_out_and_adj_minus_without_lot_on_non_lot_stock FAILED [ 22%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_03_out_with_explicit_lot_validation_and_atomicity FAILED [ 33%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_04_transfer_same_location_rejected FAILED [ 44%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_05_transfer_with_cost_center_or_target_cost_center_rejected FAILED [ 55%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_06_transfer_valid_zero_gl_journal PASSED [ 66%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_07_void_movement_relational_parent_guards_and_audit_log FAILED [ 77%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock FAILED [ 88%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard FAILED [100%]

================================== FAILURES ===================================
________ test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot _________

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_01_in_and_adj_plus_withou0\\wave4a_synth.db'

    def test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot(env_db):
        res_in = create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-10",
                jenis="IN",
                location_kode="LOC-A",
                lines=[
                    MovementLineInput(
                        inv_item_kode="ITM-FISIK",
                        qty=Decimal("5"),
                        harga_satuan=Decimal("10000"),
                        no_lot=None,
                    )
                ],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
        res_adj = create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-10",
                jenis="ADJ+",
                location_kode="LOC-A",
                lines=[
                    MovementLineInput(
                        inv_item_kode="ITM-FISIK",
                        qty=Decimal("2"),
                        harga_satuan=Decimal("10000"),
                        no_lot="   ",
                    )
                ],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    
        with db() as c:
            lot_count = c.execute("SELECT COUNT(*) FROM inv_lots").scalar()
>           assert lot_count == 0
E           assert 1 == 0

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:206: AssertionError
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9501' (Beban Sintetik) normal balance DEBIT, tapi diisi KREDIT.
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave4a_inventory_lot_transfer_void_ghost.py", line 206, in test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot
    assert lot_count == 0
AssertionError: assert 1 == 0
___________ test_02_out_and_adj_minus_without_lot_on_non_lot_stock ____________

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_02_out_and_adj_minus_with0\\wave4a_synth.db'

    def test_02_out_and_adj_minus_without_lot_on_non_lot_stock(env_db):
        with db() as c:
            upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("10"))
            receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("10"), total_value_sen=10_000_000)
    
>       res_out = create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-11",
                jenis="OUT",
                location_kode="LOC-A",
                lines=[MovementLineInput(inv_item_kode="ITM-FISIK", qty=Decimal("4"), no_lot=None)],
            ),
            idempotency_key=None,
            user=ACTOR,
        )

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:230: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
routes\inventory_api.py:1346: in create_movement
    return ensure_idempotency(c, idempotency_key, _do_action)
core\idempotency.py:26: in ensure_idempotency
    return execute_fn()
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

    def _do_action():
        _check_period_lock(c, body.tgl_transaksi)
    
        # [FIX-AUDIT] Zombie Entity Transact (location_kode and target_location_kode)
        loc = c.execute("SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1", (body.location_kode, branch_id)).fetchone()  # [FIX-02] branch_id filter
        if not loc:
            raise HTTPException(status_code=400, detail=f"Lokasi asal '{body.location_kode}' tidak valid, tidak aktif, atau bukan milik cabang ini.")
    
        if body.target_location_kode:
            tloc = c.execute("SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1", (body.target_location_kode, branch_id)).fetchone()  # [FIX-02] branch_id filter
            if not tloc:
                raise HTTPException(status_code=400, detail=f"Lokasi tujuan '{body.target_location_kode}' tidak valid, tidak aktif, atau bukan milik cabang ini.")
    
        movement_kode = generate_kode(c, 'inv_movement', transaction_date=body.tgl_transaksi)
        now_str = get_current_time_str()
    
        link_01 = None
        if body.jenis == "TRANSFER":
            import json
            link_01 = json.dumps({
                "target_location_kode": body.target_location_kode,
                "target_cost_center": body.target_cost_center
            })
    
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, keterangan, created_at, created_by, branch_id, location_kode, link_01) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (movement_kode, body.tgl_transaksi, body.jenis, body.ref_dokumen, 'POSTED', body.cost_center, body.keterangan, now_str, user["username"], branch_id, body.location_kode, link_01)
        )
    
        jnl_lines = []
    
        line_id_counter = 0  # [FIX-07] Counter global unik per INSERT (bukan per baris input)
        for index, line in enumerate(body.lines, start=1):
            if line.qty <= 0:
                raise HTTPException(status_code=400, detail=f"Quantity must be greater than 0. Found {line.qty} for item {line.inv_item_kode}")
    
            item = c.execute(
                "SELECT id, kode, nama, category_kode, harga_beli_wa, jenis FROM inv_items WHERE kode = ? AND is_active = 1",
                (line.inv_item_kode,)
            ).fetchone()
    
            if not item:
                raise HTTPException(status_code=404, detail=f"Item {line.inv_item_kode} tidak ditemukan atau tidak aktif")
    
            # [FIX-AUDIT] JASA Bypass: item bertipe JASA tidak boleh dimutasi sebagai stok fisik
            if item["jenis"] == "JASA":
                raise HTTPException(
                    status_code=400,
                    detail=f"Item '{item['nama']}' bertipe JASA tidak dapat dimutasi sebagai stok fisik. "
                           f"Item JASA hanya boleh masuk ke Jurnal biaya/pengeluaran."
                )
    
            coa_persediaan, coa_hpp = resolve_accounts(c, item["category_kode"])
            if not coa_persediaan or not coa_hpp:
                raise HTTPException(status_code=400, detail=f"Akun Persediaan/HPP tidak terkonfigurasi untuk item {line.inv_item_kode}")
    
            assert_leaf_coa(c, coa_persediaan, "Akun Persediaan")
            assert_leaf_coa(c, coa_hpp, "Akun HPP")
    
            # Fetch current stock at location
            stock_row = c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                (item["kode"], body.location_kode, branch_id)
            ).fetchone()
            current_stok_location = stock_row["stok_qty"] if stock_row else 0.0
    
            c.lock_transaction_key(f"inventory-val:{branch_id}:{item['kode']}")
    
            # Global stock for WA calculation
            total_stok_row = c.execute(
                "SELECT SUM(stok_qty) as total FROM inv_stock_balances WHERE inv_item_kode = ? AND branch_id = ?",
                (item["kode"], branch_id)
            ).fetchone()
            current_qty = total_stok_row["total"] if total_stok_row and total_stok_row["total"] else 0.0
    
            harga_satuan_sen = to_sen(line.harga_satuan) if line.harga_satuan is not None else 0
            line_total_sen = multiply_money(harga_satuan_sen, line.qty)
    
            if body.jenis in ("IN", "ADJ+"):
                if line.harga_satuan is None or line.harga_satuan < 0:
                    raise HTTPException(status_code=400, detail=f"harga_satuan wajib diisi untuk penerimaan. Found {line.harga_satuan}")
    
                no_lot = line.no_lot.strip() if line.no_lot and line.no_lot.strip() else f"LOT-{item['kode']}"
                lot = c.execute(
                    "SELECT id, qty_awal, qty_sisa, branch_id FROM inv_lots WHERE inv_item_kode = ? AND no_lot = ?",
                    (item["kode"], no_lot),
                ).fetchone()
                if lot and int(lot["branch_id"]) != int(branch_id):
                    raise HTTPException(status_code=409, detail=f"Lot '{no_lot}' untuk item '{item['kode']}' sudah terdaftar pada cabang lain")
    
                if lot:
                    adjust_lot_balance(
                        c,
                        lot_id=lot["id"],
                        branch_id=branch_id,
                        qty_delta=line.qty,
                        also_adjust_initial=True,
                        expired_date=line.expired_date,
                    )
                    lot_id = lot["id"]
                else:
                    lot_id = c.execute(
                        "INSERT INTO inv_lots (inv_item_kode, no_lot, expired_date, qty_awal, qty_sisa, created_at, created_by, branch_id) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                        (item["kode"], no_lot, line.expired_date, float(line.qty), float(line.qty), now_str, user["username"], branch_id)
                    ).scalar()
    
                incoming_qty = float(line.qty)
                # Valuasi perpetual persediaan (F05)
                apply_receipt(c, item_kode=item["kode"], branch_id=branch_id, qty=incoming_qty, total_cost_sen=line_total_sen)
    
                line_id_counter += 1  # [FIX-07] Increment untuk IN/ADJ+
                c.execute(
                    "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (movement_kode, line_id_counter, item["kode"], lot_id, float(line.qty), harga_satuan_sen, line_total_sen, line.keterangan, branch_id, body.location_kode)
                )
    
                adjust_location_stock_balance(
                    c,
                    item_kode=item["kode"],
                    location_kode=body.location_kode,
                    branch_id=branch_id,
                    qty_delta=line.qty,
                    updated_at=now_str,
                )
    
                credit_coa = _resolve_surplus_coa(c) if body.jenis == "ADJ+" else coa_hpp
                jnl_lines.append(JournalLine(coa_kode=coa_persediaan, debit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
                jnl_lines.append(JournalLine(coa_kode=credit_coa, kredit=from_sen(line_total_sen), keterangan=f"Inv {body.jenis}: {item['nama']}", cost_center=body.cost_center or ""))
    
            elif body.jenis in ("OUT", "ADJ-"):
                qty_needed = float(line.qty)
                # Valuasi perpetual persediaan (F05)
                val_res = apply_issue(c, item_kode=item["kode"], branch_id=branch_id, qty=qty_needed)
                line_total_sen = val_res["cogs_sen"]
                harga_satuan_sen = _display_wa(line_total_sen, Decimal(str(qty_needed))) if qty_needed > 0 else 0
    
                lots_rows = c.execute(
                    "SELECT id, no_lot, qty_sisa FROM inv_lots WHERE inv_item_kode = ? AND branch_id = ? AND qty_sisa > 0 "
                    "ORDER BY CASE WHEN expired_date IS NULL OR expired_date = '' THEN 1 ELSE 0 END, expired_date ASC, id ASC",
                    (item["kode"], branch_id)
                ).fetchall()
    
                qty_needed_dec = line.qty if isinstance(line.qty, Decimal) else Decimal(str(qty_needed))
                remaining_dec = qty_needed_dec
                allocated_sen = 0
                for lot in lots_rows:
                    if remaining_dec <= 0: break
                    lot_qty_dec = _quantize_qty(lot["qty_sisa"] or 0)
                    if lot_qty_dec <= 0: continue
    
                    deduct_dec = lot_qty_dec if remaining_dec >= lot_qty_dec else remaining_dec
                    remaining_dec -= deduct_dec
                    if remaining_dec > 0:
                        lot_sen = _round_half_up_sen((Decimal(line_total_sen) * deduct_dec) / qty_needed_dec)
                    else:
                        # Lot terakhir menyerap sisa agar total movement line = exact issued value.
                        lot_sen = line_total_sen - allocated_sen
                    allocated_sen += lot_sen
                    deduct_qty = float(deduct_dec)
                    adjust_lot_balance(
                        c,
                        lot_id=lot["id"],
                        branch_id=branch_id,
                        qty_delta=-deduct_dec,
                        insufficient_status_code=409,
                        insufficient_detail=f"Race condition: Sisa stok di lot '{lot['no_lot']}' tidak mencukupi saat diproses.",
                    )
    
                    line_id_counter += 1  # [FIX-07] Increment untuk OUT/ADJ-
                    c.execute(
                        "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (movement_kode, line_id_counter, item["kode"], lot["id"], deduct_qty, harga_satuan_sen, lot_sen, line.keterangan, branch_id, body.location_kode)
                    )
    
                if remaining_dec > 0:
>                   raise HTTPException(status_code=400, detail=f"Stok fisik item '{item['nama']}' tidak mencukupi di seluruh LOT. Kurang: {remaining_dec}")
E                   fastapi.exceptions.HTTPException: 400: Stok fisik item 'Barang Fisik Sintetik' tidak mencukupi di seluruh LOT. Kurang: 4

routes\inventory_api.py:1268: HTTPException
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py", line 1346, in create_movement
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py", line 1268, in _do_action
    raise HTTPException(status_code=400, detail=f"Stok fisik item '{item['nama']}' tidak mencukupi di seluruh LOT. Kurang: {remaining_dec}")
fastapi.exceptions.HTTPException: 400: Stok fisik item 'Barang Fisik Sintetik' tidak mencukupi di seluruh LOT. Kurang: 4
___________ test_03_out_with_explicit_lot_validation_and_atomicity ____________

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_03_out_with_explicit_lot_0\\wave4a_synth.db'

    def test_03_out_with_explicit_lot_validation_and_atomicity(env_db):
        create_movement(
            body=MovementInput(
                tgl_transaksi="2026-11-12",
                jenis="IN",
                location_kode="LOC-A",
                lines=[
                    MovementLineInput(
                        inv_item_kode="ITM-FISIK",
                        qty=Decimal("6"),
                        harga_satuan=Decimal("10000"),
                        no_lot="LOT-EXP-01",
                    ),
                    MovementLineInput(
                        inv_item_kode="ITM-FISIK",
                        qty=Decimal("10"),
                        harga_satuan=Decimal("10000"),
                        no_lot="LOT-EXP-02",
                    ),
                ],
            ),
            idempotency_key=None,
            user=ACTOR,
        )
    
>       with pytest.raises(HTTPException) as exc_missing:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:296: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9501' (Beban Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '9501' (Beban Sintetik) normal balance DEBIT, tapi diisi KREDIT.
WARNING  core.journal_service:journal_service.py:385 COA '9101' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
___________________ test_04_transfer_same_location_rejected ___________________

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_04_transfer_same_location0\\wave4a_synth.db'

    def test_04_transfer_same_location_rejected(env_db):
        with db() as c:
            upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
            receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)
    
>       with pytest.raises(HTTPException) as exc:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:355: Failed
______ test_05_transfer_with_cost_center_or_target_cost_center_rejected _______

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_05_transfer_with_cost_cen0\\wave4a_synth.db'

    def test_05_transfer_with_cost_center_or_target_cost_center_rejected(env_db):
        with db() as c:
            upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
            receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)
    
>       with pytest.raises(HTTPException) as exc1:
E       Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:375: Failed
------------------------------ Captured log call ------------------------------
WARNING  core.journal_service:journal_service.py:385 COA '9101' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
________ test_07_void_movement_relational_parent_guards_and_audit_log _________

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_07_void_movement_relation0\\wave4a_synth.db'

    def test_07_void_movement_relational_parent_guards_and_audit_log(env_db):
        with db() as c:
            upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("20"))
            receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("20"), total_value_sen=20_000_000)
    
            # Parent records dengan prefix sintetik non-standar
            c.execute(
                "INSERT INTO inv_stocktakes (kode, tgl_stocktake, status, location_kode, branch_id) "
                "VALUES ('XOP-2611-001', '2026-11-15', 'POSTED', 'LOC-A', ?)",
                (BRANCH_ID,),
            )
            c.execute(
                "INSERT INTO purchase_invoices (kode, tanggal, vendor_kode, status, location_kode, branch_id) "
                "VALUES ('XPB-2611-001', '2026-11-15', 'SUP-SYN', 'OUTSTANDING', 'LOC-A', ?)",
                (BRANCH_ID,),
            )
            c.execute(
                "INSERT INTO sales_invoices (kode, tanggal, customer_kode, status, location_kode, branch_id, anchor_1) "
                "VALUES ('XPJ-2611-001', '2026-11-15', 'CLN-SYN', 'OUTSTANDING', 'LOC-A', ?, NULL)",
                (BRANCH_ID,),
            )
            c.execute(
                "INSERT INTO sales_invoices (kode, tanggal, customer_kode, status, location_kode, branch_id, anchor_1) "
                "VALUES ('XPJ-2611-002', '2026-11-15', 'CLN-SYN', 'LUNAS', 'LOC-A', ?, 'DIRECT_CASH')",
                (BRANCH_ID,),
            )
    
            # Movements linked to those parent docs + manual movement
            parent_mvs = [
                ("XMV-STK", "ADJ-", "XOP-2611-001"),
                ("XMV-RET", "IN", "RETURN-XMV-RET"),
                ("XMV-PINV", "IN", "INV-XPB-2611-001"),
                ("XMV-SINV", "OUT", "INV-XPJ-2611-001"),
                ("XMV-POS", "OUT", "INV-XPJ-2611-002"),
                ("XMV-MAN", "OUT", "MANUAL-NOTE-01"),
            ]
            for mk, jns, ref in parent_mvs:
                c.execute(
                    "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, location_kode, branch_id) "
                    "VALUES (?, '2026-11-15', ?, ?, 'POSTED', 'LOC-A', ?)",
                    (mk, jns, ref, BRANCH_ID),
                )
                c.execute(
                    "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, location_kode, branch_id) "
                    "VALUES (?, 1, 'ITM-FISIK', NULL, 1, 1000000, 1000000, 'LOC-A', ?)",
                    (mk, BRANCH_ID),
                )
    
        expected_blocks = [
            ("XMV-STK", "Stock Opname"),
            ("XMV-RET", "Pengembalian Material Proyek"),
            ("XMV-PINV", "Faktur Pembelian"),
            ("XMV-SINV", "Faktur Penjualan"),
            ("XMV-POS", "Penjualan Kas Langsung"),
        ]
        for mk, expected_phrase in expected_blocks:
>           with pytest.raises(HTTPException) as exc:
E           Failed: DID NOT RAISE <class 'fastapi.exceptions.HTTPException'>

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:502: Failed
_____ test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock _____

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_08_void_paired_ghost_move0\\wave4a_synth.db'

    def test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock(env_db):
        # Case A: stok gudang 0 saat ghost movement diposting
        with db() as c:
            mvs_zero = execute_invoice_inventory_flow(
                c,
                direction="IN",
                invoice_kode="XPB-2611-101",
                tanggal="2026-11-16",
                location_kode="LOC-A",
                lines_data=[
                    {
                        "line_id": 1,
                        "inv_item_kode": "ITM-FISIK",
                        "qty": 3.0,
                        "cost_center": "PRY-01",
                        "total_line": 9_900_000,
                    }
                ],
                actor="executor_w4a",
            )
            assert len(mvs_zero) == 2
    
        with db() as c:
            # Void urutan LIFO (OUT lalu IN)
            for mk in reversed(mvs_zero):
                _void_movement_core(
                    c,
                    movement_kode=mk,
                    void_reason="Cascade void faktur proyek nol stok",
                    branch_id=BRANCH_ID,
                    void_by="executor_w4a",
                    allow_source_cascade=True,
                )
            vq, vv = get_branch_valuation(c, "ITM-FISIK", BRANCH_ID)
            assert vq == Decimal("0")
            assert vv == 0
            stk = row(c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode='ITM-FISIK' AND location_kode='LOC-A' AND branch_id=?",
                (BRANCH_ID,),
            ).fetchone())
            assert Decimal(str(stk["stok_qty"])) == Decimal("0")
    
        # Case B: ada stok gudang lain (5 unit @ Rp 10.000 = 5_000_000 sen),
        # sedangkan ghost movement bernilai lebih besar (9_900_000 sen).
        with db() as c:
            upsert_stock_balance(c, item_kode="ITM-FISIK", location_kode="LOC-A", branch_id=BRANCH_ID, qty_delta=Decimal("5"))
            receive_value(c, item_kode="ITM-FISIK", branch_id=BRANCH_ID, qty=Decimal("5"), total_value_sen=5_000_000)
            mvs_nonzero = execute_invoice_inventory_flow(
                c,
                direction="IN",
                invoice_kode="XPB-2611-102",
                tanggal="2026-11-16",
                location_kode="LOC-A",
                lines_data=[
                    {
                        "line_id": 1,
                        "inv_item_kode": "ITM-FISIK",
                        "qty": 3.0,
                        "cost_center": "PRY-01",
                        "total_line": 9_900_000,
                    }
                ],
                actor="executor_w4a",
            )
            assert len(mvs_nonzero) == 2
    
        with db() as c:
            # Void urutan IN dulu baru OUT (uji bebas urutan saat stok gudang mencukupi)
            for mk in mvs_nonzero:
>               _void_movement_core(
                    c,
                    movement_kode=mk,
                    void_reason="Cascade void faktur proyek dengan stok gudang lain",
                    branch_id=BRANCH_ID,
                    void_by="executor_w4a",
                    allow_source_cascade=True,
                )

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:597: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
routes\inventory_api.py:1429: in _void_movement_core
    reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

c = <core.db_adapter._SQLiteAdapter object at 0x0000025A164F38F0>
original_movement_kode = 'XMV-2611-0003', actor = 'executor_w4a'

    def reverse_movement_value(c, original_movement_kode: str, actor: str = 'system'):
        """
        Membalikkan (reversal) pergerakan nilai persediaan sesuai dokumen movement historis asli.
        - Reversal IN: Mengeluarkan exact original receipt value.
        - Reversal OUT: Mengembalikan exact original issue value.
        """
        mv = row(c.execute("SELECT * FROM inv_movements WHERE kode = ?", (original_movement_kode,)).fetchone())
        if not mv:
            raise HTTPException(404, f"Movement '{original_movement_kode}' tidak ditemukan")
    
        branch_id = mv["branch_id"]
        jenis = mv["jenis"]
        lines = rows(c.execute("SELECT * FROM inv_movement_lines WHERE header_kode = ?", (original_movement_kode,)).fetchall())
    
        for ln in lines:
            item_kode = ln["inv_item_kode"]
            if is_jasa_item(c, item_kode):
                continue
    
            c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
            val = get_or_create_valuation(c, item_kode, branch_id)
            q0 = _quantize_qty(val["qty_on_hand"])
            v0 = int(val["inventory_value_sen"])
            cur_ver = int(val["version"])
    
            line_qty = _quantize_qty(ln["qty"])
            line_val = int(ln["total"])
    
            if jenis in ("IN", "ADJ+"):
                # Membatalkan receipt -> kurangi exact line_qty dan line_val (tanpa clamp)
                q1 = (q0 - line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
                v1 = v0 - line_val
                if q1 < 0:
                    raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo kuantitas negatif untuk item '{item_kode}' (exact reversal ditolak)")
                if v1 < 0:
>                   raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item '{item_kode}' (exact reversal ditolak, total asli {line_val} sen)")
E                   fastapi.exceptions.HTTPException: 400: Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item 'ITM-FISIK' (exact reversal ditolak, total asli 9900000 sen)

core\inventory_valuation.py:349: HTTPException
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave4a_inventory_lot_transfer_void_ghost.py", line 597, in test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock
    _void_movement_core(
    ~~~~~~~~~~~~~~~~~~~^
        c,
        ^^
    ...<4 lines>...
        allow_source_cascade=True,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py", line 1429, in _void_movement_core
    reverse_movement_value(c, original_movement_kode=movement_kode, actor=void_by)
    ~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py", line 349, in reverse_movement_value
    raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item '{item_kode}' (exact reversal ditolak, total asli {line_val} sen)")
fastapi.exceptions.HTTPException: 400: Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item 'ITM-FISIK' (exact reversal ditolak, total asli 9900000 sen)
___ test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard ____

env_db = 'C:\\Users\\athia\\AppData\\Local\\Temp\\pytest-of-athia\\pytest-370\\test_09_execute_invoice_invent0\\wave4a_synth.db'

    def test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard(env_db):
        with db() as c:
            mvs_in = execute_invoice_inventory_flow(
                c,
                direction="IN",
                invoice_kode="XPB-2611-201",
                tanggal="2026-11-17",
                location_kode="LOC-A",
                lines_data=[
                    {
                        "line_id": 1,
                        "inv_item_kode": "ITM-FISIK",
                        "qty": 5.0,
                        "total_line": 5_000_000,
                    },
                    {
                        "line_id": 2,
                        "inv_item_kode": "ITM-FISIK",
                        "qty": 2.0,
                        "cost_center": "PRY-01",
                        "total_line": 2_000_000,
                    },
                ],
                actor="executor_w4a",
            )
            jnl_sink = []
            mvs_out = execute_invoice_inventory_flow(
                c,
                direction="OUT",
                invoice_kode="XPJ-2611-201",
                tanggal="2026-11-17",
                location_kode="LOC-A",
                lines_data=[
                    {
                        "line_id": 1,
                        "inv_item_kode": "ITM-FISIK",
                        "qty": 2.0,
                    }
                ],
                actor="executor_w4a",
                journal_lines=jnl_sink,
            )
            all_mvs = mvs_in + mvs_out
            assert len(all_mvs) == 4
            for mk in all_mvs:
                ln = row(c.execute(
                    "SELECT location_kode FROM inv_movement_lines WHERE header_kode = ?", (mk,)
                ).fetchone())
>               assert ln["location_kode"] == "LOC-A"
E               AssertionError: assert None == 'LOC-A'

tests\test_wave4a_inventory_lot_transfer_void_ghost.py:663: AssertionError
------------------------------ Captured log call ------------------------------
ERROR    core.db_adapter:db_adapter.py:198 Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\tests\test_wave4a_inventory_lot_transfer_void_ghost.py", line 663, in test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard
    assert ln["location_kode"] == "LOC-A"
AssertionError: assert None == 'LOC-A'
============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_02_out_and_adj_minus_without_lot_on_non_lot_stock
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_03_out_with_explicit_lot_validation_and_atomicity
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_04_transfer_same_location_rejected
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_05_transfer_with_cost_center_or_target_cost_center_rejected
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_07_void_movement_relational_parent_guards_and_audit_log
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock
FAILED tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard
================= 8 failed, 1 passed, 1074 warnings in 10.88s =================
```

---

## 5. Output Mentah Penuh Pytest — Foto Sesudah

Perintah:
```powershell
py -m pytest tests/test_wave4a_inventory_lot_transfer_void_ghost.py -v
```

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 9 items

tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot PASSED [ 11%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_02_out_and_adj_minus_without_lot_on_non_lot_stock PASSED [ 22%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_03_out_with_explicit_lot_validation_and_atomicity PASSED [ 33%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_04_transfer_same_location_rejected PASSED [ 44%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_05_transfer_with_cost_center_or_target_cost_center_rejected PASSED [ 55%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_06_transfer_valid_zero_gl_journal PASSED [ 66%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_07_void_movement_relational_parent_guards_and_audit_log PASSED [ 77%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock PASSED [ 88%]
tests/test_wave4a_inventory_lot_transfer_void_ghost.py::test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 9 passed, 1074 warnings in 10.20s ======================
```
