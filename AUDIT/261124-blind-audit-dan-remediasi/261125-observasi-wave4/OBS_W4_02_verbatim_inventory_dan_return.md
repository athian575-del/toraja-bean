# OBSERVASI WAVE 4 (02): VERBATIM INVENTORY & PROJECT RETURN

Dokumen ini berisi kutipan kode sumber aktif **verbatim utuh** (tanpa pemotongan `...`) untuk Ruang Lingkup B (`routes/inventory_api.py`), C (`core/inventory_valuation.py`), dan D (`routes/inventory_return_api.py`).

---

## RUANG LINGKUP B — `routes/inventory_api.py`

### B.1. `list_items` (`routes/inventory_api.py`, baris 408–425)

```python
@router.get("/items")
def list_items(q: str = Query("", max_length=100), limit: int = Query(1000, ge=1, le=1000)):
    with db() as c:
        branch_id = get_current_branch_id(c)
        search = f"%{q.strip()}%"
        c.execute("""
            SELECT i.*, COALESCE(SUM(s.stok_qty), 0) as stok_qty 
            FROM inv_items i 
            LEFT JOIN inv_stock_balances s ON i.kode = s.inv_item_kode AND s.branch_id = ? 
            WHERE (? = '' OR LOWER(i.kode) LIKE LOWER(?) OR LOWER(i.nama) LIKE LOWER(?))
            GROUP BY i.kode 
            ORDER BY i.kode LIMIT ?
        """, (branch_id, q.strip(), search, search, limit))
        result = rows(c.fetchall())
    for r in result:
        r["harga_beli_wa"] = from_sen(r["harga_beli_wa"])
    return result
```

### B.2. Model Input, Helper COA Penyesuaian, & `create_movement` (`routes/inventory_api.py`, baris 927–1347)

```python
class MovementLineInput(BaseModel):
    inv_item_kode: str
    qty: Decimal
    harga_satuan: Optional[Decimal] = None
    no_lot: Optional[str] = None
    expired_date: Optional[str] = None
    keterangan: Optional[str] = None


class MovementInput(BaseModel):
    tgl_transaksi: str
    jenis: str  # IN, OUT, ADJ+, ADJ-, TRANSFER
    location_kode: str
    target_location_kode: Optional[str] = None
    ref_dokumen: Optional[str] = None
    cost_center: Optional[str] = None
    target_cost_center: Optional[str] = None
    keterangan: Optional[str] = None
    lines: List[MovementLineInput]

    @field_validator('cost_center', 'target_cost_center', 'target_location_kode', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

# ── HELPER FUNCTIONS ──────────────────────────────────────────────────────────

# ==============================================================================
# [CONSOLIDATED TO core.settings.resolve_inventory_item_accounts]
# KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
# def resolve_accounts(c, category_kode: str):
#     """Resolve akun COA persediaan dan HPP dari category_kode.
#     Fallback ke settings global jika category tidak dikonfigurasi atau None.
#     """
#     if not category_kode:
#         return (
#             get_setting(c, "inv_coa_persediaan", ""),
#             get_setting(c, "inv_coa_hpp", "")
#         )
#     cat = c.execute("SELECT coa_persediaan_kode, coa_hpp_kode FROM inv_categories WHERE kode = ?", (category_kode,)).fetchone()
#     coa_persediaan = cat["coa_persediaan_kode"] if cat else None
#     coa_hpp = cat["coa_hpp_kode"] if cat else None
# 
#     if not coa_persediaan:
#         coa_persediaan = get_setting(c, "inv_coa_persediaan", "")
#     if not coa_hpp:
#         coa_hpp = get_setting(c, "inv_coa_hpp", "")
# 
#     return coa_persediaan, coa_hpp
# ==============================================================================
resolve_accounts = resolve_inventory_item_accounts


def _resolve_selisih_coa(c, category_kode: Optional[str], coa_hpp_fallback: str) -> str:
    """Resolve akun beban selisih/penyesuaian persediaan (PSAK 14) dengan fallback ke HPP."""
    coa_selisih = resolve_inventory_item_coa(c, category_kode, target="SELISIH") or coa_hpp_fallback
    has_selisih_setting = bool(str(get_setting(c, "akun_beban_selisih_persediaan", "") or "").strip())
    assert_expense_coa(
        c,
        coa_selisih,
        "Akun Selisih Persediaan",
        allow_hpp=not has_selisih_setting,
    )
    return coa_selisih


def _resolve_surplus_coa(c) -> str:
    """Resolve akun pendapatan lain-lain untuk surplus penyesuaian persediaan ADJ+ (PSAK 1)."""
    coa_surplus = resolve_inventory_item_coa(c, None, target="SURPLUS")
    if not coa_surplus:
        raise HTTPException(
            400,
            "Akun Pendapatan Lain-Lain belum dikonfigurasi di Settings untuk mencatat surplus penyesuaian stok (ADJ+).",
        )
    assert_revenue_coa(c, coa_surplus, "Akun Pendapatan Surplus Persediaan")
    return coa_surplus


# ── INV MOVEMENTS (TASK-03-4E) ────────────────────────────────────────────────

@router.get("/movements")
def list_movements(
    from_: str = Query(None, alias="from"),
    to:    str = Query(None),
    jenis: str = Query(None),
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        sql = (
            "SELECT kode, tgl_transaksi, jenis, location_kode, "
            "cost_center, keterangan, status, ref_dokumen "
            "FROM inv_movements WHERE branch_id = ?"
        )
        params: list = [branch_id]
        if from_:
            sql += " AND tgl_transaksi >= ?"
            params.append(from_)
        if to:
            sql += " AND tgl_transaksi <= ?"
            params.append(to)
        if jenis:
            sql += " AND jenis = ?"
            params.append(jenis)
        sql += " ORDER BY tgl_transaksi DESC, created_at DESC LIMIT 500"
        return rows(c.execute(sql, params).fetchall())


@router.get("/movements/{kode}")
def get_movement(
    kode: str,
):
    with db() as c:
        branch_id = get_current_branch_id(c)
        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode = ? AND branch_id = ?", (kode, branch_id)
        ).fetchone())
        if not mv:
            raise HTTPException(404, "Movement tidak ditemukan")
        raw_lines = rows(c.execute(
            "SELECT ml.id, ml.inv_item_kode, ml.lot_id, ml.qty, "
            "ml.harga_satuan, ml.total, ml.keterangan, "
            "ii.nama AS item_nama, il.no_lot "
            "FROM inv_movement_lines ml "
            "LEFT JOIN inv_items ii ON ii.kode = ml.inv_item_kode "
            "LEFT JOIN inv_lots il  ON il.id = ml.lot_id "
            "WHERE ml.header_kode = ? AND ml.branch_id = ?",
            (kode, branch_id),
        ).fetchall())
        # [FIX-AUDIT] 100x Multiplier Bug: konversi harga_satuan & total dari sen ke Rupiah
        for ln in raw_lines:
            ln["harga_satuan"] = str(from_sen(ln["harga_satuan"] or 0))
            ln["total"]        = str(from_sen(ln["total"] or 0))
        mv["lines"] = raw_lines
        return mv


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
            
        if body.jenis == "TRANSFER" and not body.target_location_kode:
            raise HTTPException(status_code=400, detail="target_location_kode wajib diisi untuk TRANSFER")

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
                        raise HTTPException(status_code=400, detail=f"Stok fisik item '{item['nama']}' tidak mencukupi di seluruh LOT. Kurang: {remaining_dec}")
                    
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
                
                    if body.cost_center != body.target_cost_center:
                        jnl_lines.append(JournalLine(coa_kode=coa_persediaan, debit=from_sen(line_total_sen), keterangan=f"Transfer: {item['nama']} to {body.target_cost_center}", cost_center=body.target_cost_center or ""))
                        jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(line_total_sen), keterangan=f"Transfer: {item['nama']} from {body.cost_center}", cost_center=body.cost_center or ""))
                    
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
```

### B.3. `VoidBody`, `_void_movement_core`, & `void_movement` (`routes/inventory_api.py`, baris 1353–1528)

```python
class VoidBody(BaseModel):
    void_reason: str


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
        if ref.startswith("STK-"):
            raise HTTPException(status_code=409, detail=f"Movement ini dihasilkan oleh Stock Opname '{ref}'. Lakukan pembatalan melalui modul Stock Opname.")
        elif ref.startswith("POS-"):
            raise HTTPException(status_code=409, detail=f"Movement ini dihasilkan oleh Penjualan Kas Langsung (POS) '{ref}'. Lakukan pembatalan melalui modul Penjualan Kas Langsung.")
        elif ref.startswith(("PINV-", "SINV-", "INV-", "SI-")):
            doc_kode = ref[5:] if ref.startswith(("PINV-", "SINV-")) else (ref[4:] if ref.startswith("INV-") else ref)
            is_purchase = ref.startswith("PINV-")
            is_sales = ref.startswith(("SINV-", "SI-"))
            if not is_purchase and not is_sales:
                is_purchase = c.execute(
                    "SELECT 1 FROM purchase_invoices WHERE kode = ? AND branch_id = ?",
                    (doc_kode, branch_id),
                ).fetchone() is not None
                is_sales = not is_purchase and (
                    c.execute(
                        "SELECT 1 FROM sales_invoices WHERE kode = ? AND branch_id = ?",
                        (doc_kode, branch_id),
                    ).fetchone() is not None
                )
                if not is_purchase and not is_sales:
                    if doc_kode.startswith("SI-"):
                        is_sales = True
                    elif doc_kode.startswith("INV-") or mv.get("jenis") == "IN":
                        is_purchase = True
            if is_purchase:
                raise HTTPException(status_code=409, detail=f"Movement ini dihasilkan oleh Faktur Pembelian '{ref}'. Lakukan pembatalan melalui modul Faktur Pembelian.")
            raise HTTPException(status_code=409, detail=f"Movement ini dihasilkan oleh Faktur Penjualan '{ref}'. Lakukan pembatalan melalui modul Faktur Penjualan.")
    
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


@router.post("/movements/{kode}/void")
def void_movement(kode: str, body: VoidBody, user: dict = Depends(get_current_user)):
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        _void_movement_core(c, movement_kode=kode, void_reason=body.void_reason, branch_id=branch_id, void_by=user["username"])
        return {"ok": True}
```

### B.4. `list_stocktakes`, `_post_stocktake_core`, `post_stocktake`, & `void_stocktake` (`routes/inventory_api.py`, baris 1565–1571, 1740–1934, 1961–2061)

```python
@router.get("/stocktakes")
def list_stocktakes():
    with db() as c:
        branch_id = get_current_branch_id(c)
        c.execute("SELECT * FROM inv_stocktakes WHERE branch_id = ? ORDER BY tgl_stocktake DESC, created_at DESC LIMIT 500", (branch_id,))
        return rows(c.fetchall())
```

```python
def _post_stocktake_core(c, st: dict, st_lines: list, actor: str, branch_id: int, now: str) -> dict:
    """Post stocktake melalui satu alur exact-value untuk UI reguler dan import."""
    require_inventory_enabled(c)
    if st["status"] != "DRAFT":
        raise HTTPException(status_code=400, detail="Hanya stocktake DRAFT yang bisa di-post")
    if not st_lines:
        raise HTTPException(status_code=400, detail="Stocktake tidak memiliki baris")

    location_kode = st.get("location_kode")
    location = row(c.execute(
        "SELECT kode FROM inv_locations WHERE kode = ? AND branch_id = ? AND is_active = 1",
        (location_kode, branch_id),
    ).fetchone())
    if not location:
        raise HTTPException(status_code=400, detail=f"Lokasi stocktake '{location_kode}' tidak valid untuk cabang {branch_id}")

    _check_period_lock(c, st.get("tgl_stocktake") or "")

    item_kodes = sorted({str(ln["inv_item_kode"]) for ln in st_lines})
    for item_kode in item_kodes:
        c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")

    plans = []
    seen_lines = set()
    item_modes = {}
    for ln in st_lines:
        item_kode = str(ln["inv_item_kode"])
        lot_id = ln.get("lot_id")
        line_loc = _resolve_stocktake_line_location(ln.get("location_kode"), location_kode)
        line_key = (item_kode, lot_id)
        if line_key in seen_lines:
            raise HTTPException(status_code=400, detail=f"Baris stocktake duplikat untuk item '{item_kode}' dan lot '{lot_id}'")
        seen_lines.add(line_key)

        mode = "LOT" if lot_id is not None else "ITEM"
        previous_mode = item_modes.setdefault(item_kode, mode)
        if previous_mode != mode:
            raise HTTPException(status_code=400, detail=f"Item '{item_kode}' tidak boleh mencampur baris per-item dan per-lot dalam satu stocktake")

        item = row(c.execute(
            "SELECT kode, category_kode, jenis FROM inv_items WHERE kode = ? AND is_active = 1",
            (item_kode,),
        ).fetchone())
        if not item:
            raise HTTPException(status_code=404, detail=f"Item {item_kode} tidak ditemukan atau tidak aktif")
        if item["jenis"] == "JASA":
            raise HTTPException(status_code=400, detail=f"Item {item_kode} berjenis JASA tidak diizinkan di stocktake")

        captured_qty = _quantize_qty(ln["qty_sistem"] or 0)
        physical_qty = _quantize_qty(ln["qty_fisik"] or 0)
        if physical_qty < 0:
            raise HTTPException(status_code=400, detail=f"qty_fisik tidak boleh negatif untuk item {item_kode}")

        if lot_id is not None:
            current = row(c.execute(
                "SELECT qty_sisa FROM inv_lots WHERE id = ? AND inv_item_kode = ? AND branch_id = ?",
                (lot_id, item_kode, branch_id),
            ).fetchone())
            if not current:
                raise HTTPException(status_code=404, detail=f"lot_id {lot_id} tidak valid untuk item {item_kode}")
            current_qty = _quantize_qty(current["qty_sisa"] or 0)
        else:
            current = row(c.execute(
                "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                (item_kode, location_kode, branch_id),
            ).fetchone())
            current_qty = _quantize_qty(current["stok_qty"] or 0) if current else _quantize_qty(0)

        if current_qty != captured_qty:
            raise HTTPException(
                status_code=409,
                detail=f"Stocktake item '{item_kode}' sudah stale: qty saat draft {captured_qty}, qty saat posting {current_qty}. Hitung ulang stocktake.",
            )

        diff = physical_qty - captured_qty
        if diff > 0:
            raise HTTPException(
                status_code=409,
                detail=f"Stocktake naik (surplus fisik {diff}) untuk item '{item_kode}' ditolak karena belum ada nilai perolehan yang diotorisasi. Gunakan mutasi IN resmi.",
            )
        if diff == 0:
            continue

        qty_out = abs(diff)
        if qty_out > current_qty:
            raise HTTPException(status_code=400, detail=f"Penyesuaian negatif melebihi stok item '{item_kode}'")

        coa_persediaan, coa_hpp = resolve_accounts(c, item["category_kode"])
        if not coa_persediaan or not coa_hpp:
            raise HTTPException(status_code=400, detail=f"COA Persediaan/HPP belum dikonfigurasi untuk item {item_kode}")
        assert_leaf_coa(c, coa_persediaan, "Akun Persediaan")
        assert_leaf_coa(c, coa_hpp, "Akun HPP")
        coa_selisih = _resolve_selisih_coa(c, item["category_kode"], coa_hpp)
        plans.append((ln, item_kode, lot_id, qty_out, coa_persediaan, coa_selisih))

    movement_kode = None
    journal_lines = []
    if plans:
        movement_kode = generate_kode(c, "inv_movement", transaction_date=st["tgl_stocktake"])
        c.execute(
            "INSERT INTO inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, keterangan, location_kode, created_at, created_by, branch_id) "
            "VALUES (?, ?, 'ADJ-', ?, 'POSTED', ?, ?, ?, ?, ?)",
            (movement_kode, st["tgl_stocktake"], st["kode"], st.get("keterangan"), location_kode, now, actor, branch_id),
        )

        for movement_line_id, (ln, item_kode, lot_id, qty_out, coa_persediaan, coa_selisih) in enumerate(plans, start=1):
            amount_sen = issue_value(
                c, item_kode, branch_id, qty_out,
                source_type="inv_stocktakes", source_kode=st["kode"],
                source_line_id=int(ln["id"]), actor=actor,
            )
            display_unit_sen = _display_wa(amount_sen, qty_out)
            c.execute(
                "INSERT INTO inv_movement_lines (header_kode, id, inv_item_kode, lot_id, qty, harga_satuan, total, keterangan, branch_id, location_kode) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (movement_kode, movement_line_id, item_kode, lot_id, float(qty_out), display_unit_sen,
                 amount_sen, ln.get("keterangan"), branch_id, location_kode),
            )

            adjust_location_stock_balance(
                c,
                item_kode=item_kode,
                location_kode=location_kode,
                branch_id=branch_id,
                qty_delta=-qty_out,
                updated_at=now,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Stok lokasi item '{item_kode}' berubah atau tidak mencukupi saat posting",
                missing_detail=f"Stok lokasi item '{item_kode}' berubah atau tidak mencukupi saat posting",
            )

            if lot_id is not None:
                adjust_lot_balance(
                    c,
                    lot_id=lot_id,
                    branch_id=branch_id,
                    qty_delta=-qty_out,
                    insufficient_status_code=409,
                    insufficient_detail=f"Stok lot {lot_id} berubah atau tidak mencukupi saat posting",
                    missing_status_code=409,
                    missing_detail=f"Stok lot {lot_id} berubah atau tidak mencukupi saat posting",
                )

            journal_lines.extend([
                JournalLine(coa_kode=coa_selisih, debit=from_sen(amount_sen), kredit=from_sen(0), keterangan=f"Stocktake defisit item {item_kode}"),
                JournalLine(coa_kode=coa_persediaan, debit=from_sen(0), kredit=from_sen(amount_sen), keterangan=f"Stocktake defisit item {item_kode}"),
            ])

    if journal_lines:
        write_journal(c, JournalPayload(
            created_by=actor,
            no_dokumen=st["kode"],
            tanggal=st["tgl_stocktake"],
            keterangan=st.get("keterangan") or f"Stocktake {st['kode']}",
            modul=SystemModule.INVENTORY,
            lines=journal_lines,
            source_type="inv_stocktakes",
            source_kode=st["kode"],
        ))

    c.execute(
        "UPDATE inv_stocktakes SET status='POSTED', updated_at=?, updated_by=?, version=version+1 "
        "WHERE kode=? AND branch_id=? AND status='DRAFT'",
        (now, actor, st["kode"], branch_id),
    )
    if c.rowcount == 0:
        raise HTTPException(status_code=409, detail="Status stocktake berubah saat posting")

    return {"ok": True, "movement_kode": movement_kode}


@router.post("/stocktakes/{kode}/post")
def post_stocktake(kode: str, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    actor = user.get("username", "system")
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        now = get_current_time_str()

        def _do_action():
            st = row(c.execute(
                "SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?",
                (kode, branch_id),
            ).fetchone())
            if not st:
                raise HTTPException(status_code=404, detail="Stocktake tidak ditemukan")
            st_lines = rows(c.execute(
                "SELECT * FROM inv_stocktake_lines WHERE header_kode = ? AND branch_id = ? ORDER BY id",
                (kode, branch_id),
            ).fetchall())
            return _post_stocktake_core(c, st, st_lines, actor, branch_id, now)

        return ensure_idempotency(c, idempotency_key, _do_action)
```

```python
@router.post("/stocktakes/{kode}/void")
def void_stocktake(kode: str, body: StocktakeVoidBody, user: dict = Depends(get_current_user)):
    actor = user.get("username", "system")
    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        now = get_current_time_str()
        c.lock_transaction_key(f"inv-stocktake:{kode}")

        c.execute("SELECT * FROM inv_stocktakes WHERE kode = ? AND branch_id = ?", (kode, branch_id))
        st = row(c.fetchone())
        if not st:
            raise HTTPException(status_code=404, detail="Stocktake tidak ditemukan")
            
        if st["status"] == "VOID":
            raise HTTPException(status_code=400, detail="Stocktake sudah berstatus VOID")
        if st["status"] != "DRAFT":
            _check_period_lock(c, st.get("tgl_stocktake") or "")
        
        if not body.void_reason or not body.void_reason.strip():
            raise HTTPException(status_code=400, detail="Alasan void wajib diisi")

        if st["status"] == "DRAFT":
            c.execute(
                "UPDATE inv_stocktakes SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
                "WHERE kode=? AND branch_id=? AND status='DRAFT'",
                (TransactionStatus.VOID.value, body.void_reason.strip(), now, actor, now, actor, kode, branch_id),
            )
            if c.rowcount == 0:
                raise HTTPException(status_code=409, detail="Status stocktake berubah saat void")
            write_audit(c, "inv_stocktakes", kode, "UPDATE", old_value={"status": "DRAFT"}, new_value={"status": "VOID", "void_reason": body.void_reason.strip()}, user=actor)
            return {"ok": True}

        if st["status"] != "POSTED":
            raise HTTPException(status_code=400, detail="Hanya stocktake POSTED yang bisa di-void")
        header_location_kode = st["location_kode"]

        c.execute("SELECT * FROM inv_stocktake_lines WHERE header_kode = ? AND branch_id = ? ORDER BY id", (kode, branch_id))
        st_lines = rows(c.fetchall())
        adjustments = [ln for ln in st_lines if Decimal(str(ln["qty_fisik"] or 0)) != Decimal(str(ln["qty_sistem"] or 0))]
        movements = rows(c.execute(
            "SELECT kode, jenis FROM inv_movements WHERE ref_dokumen=? AND branch_id=? AND status='POSTED' ORDER BY kode",
            (kode, branch_id),
        ).fetchall())
        if adjustments and not movements:
            raise HTTPException(status_code=409, detail="Movement exact-value stocktake tidak ditemukan; void ditolak agar saldo valuasi tidak rusak")
        if any(mv["jenis"] != "ADJ-" for mv in movements):
            raise HTTPException(status_code=409, detail="Stocktake memiliki movement selain ADJ-; void otomatis ditolak")

        for mv in movements:
            reverse_movement_value(c, original_movement_kode=mv["kode"], actor=actor)

        for ln in adjustments:
            diff = _quantize_qty(ln["qty_fisik"] or 0) - _quantize_qty(ln["qty_sistem"] or 0)
            if diff >= 0:
                raise HTTPException(status_code=409, detail="Stocktake surplus tanpa nilai otoritatif tidak dapat di-void otomatis")
            qty_restore = abs(diff)
            line_loc = _resolve_stocktake_line_location(ln.get("location_kode"), header_location_kode)
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=line_loc,
                branch_id=branch_id,
                qty_delta=qty_restore,
                updated_at=now,
                require_existing=True,
                insufficient_status_code=409,
                missing_detail=f"Saldo lokasi item '{ln['inv_item_kode']}' tidak ditemukan saat void",
            )
            if ln["lot_id"] is not None:
                adjust_lot_balance(
                    c,
                    lot_id=ln["lot_id"],
                    branch_id=branch_id,
                    qty_delta=qty_restore,
                    missing_status_code=409,
                    missing_detail=f"Lot {ln['lot_id']} tidak ditemukan saat void",
                )

        for mv in movements:
            c.execute(
                "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
                "WHERE kode=? AND branch_id=? AND status='POSTED'",
                (TransactionStatus.VOID.value, body.void_reason.strip(), now, actor, now, actor, mv["kode"], branch_id),
            )
            if c.rowcount == 0:
                raise HTTPException(status_code=409, detail=f"Status movement {mv['kode']} berubah saat void")

        c.execute(
            "UPDATE inv_stocktakes SET status=?, void_reason=?, void_at=?, void_by=?, updated_at=?, updated_by=?, version=version+1 "
            "WHERE kode=? AND branch_id=? AND status='POSTED'",
            (TransactionStatus.VOID.value, body.void_reason.strip(), now, actor, now, actor, kode, branch_id),
        )
        if c.rowcount == 0:
            raise HTTPException(status_code=409, detail="Status stocktake berubah saat void")

        void_journal(c, st["kode"], body.void_reason.strip(), actor, require_journal=False)
        write_audit(c, "inv_stocktakes", kode, "UPDATE", old_value={"status": "POSTED"}, new_value={"status": "VOID", "void_reason": body.void_reason.strip()}, user=actor)

        return {"ok": True}
```

---

## RUANG LINGKUP C — `core/inventory_valuation.py`

### C.1. `receive_value`, `issue_value`, `reverse_movement_value`, `apply_receipt`, `apply_issue`, `apply_stocktake` (`core/inventory_valuation.py`, baris 190–473)

```python
def receive_value(c, item_kode: str, branch_id: int, qty: Any, total_value_sen: int,
                  source_type: Optional[str] = None, source_kode: Optional[str] = None,
                  source_line_id: Optional[int] = None, actor: str = 'system') -> dict:
    """
    Memproses penerimaan nilai perolehan persediaan (IN).
    Formula:
        q1 = q0 + qin
        v1 = v0 + vin
    """
    if is_jasa_item(c, item_kode):
        return {
            "item_kode": item_kode,
            "branch_id": branch_id,
            "qty_added": 0.0,
            "cost_added_sen": 0,
            "new_qty": 0.0,
            "new_value_sen": 0,
            "is_jasa": True
        }

    q_in = _to_decimal_qty(qty)
    v_in = _require_money_sen(total_value_sen, "Total value penerimaan")
    if v_in < 0:
        raise HTTPException(400, f"Total value penerimaan tidak boleh negatif. Diterima: {v_in}")

    c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
    val = get_or_create_valuation(c, item_kode, branch_id)
    
    q0 = _quantize_qty(val["qty_on_hand"])
    v0 = int(val["inventory_value_sen"])
    cur_ver = int(val["version"])

    q1 = (q0 + q_in).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
    v1 = v0 + v_in

    new_qty_float = float(q1)

    c.execute(
        "UPDATE inv_valuation_balances SET "
        "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
        "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
        (new_qty_float, v1, item_kode, branch_id, cur_ver)
    )
    if c.rowcount == 0:
        raise HTTPException(409, f"Konflik konkurensi valuasi persediaan untuk item '{item_kode}' di branch {branch_id}")

    if new_qty_float > 0:
        display_wa = _display_wa(v1, q1)
        c.execute(
            "UPDATE inv_items SET harga_beli_wa = ?, updated_at = CURRENT_TIMESTAMP WHERE kode = ?",
            (display_wa, item_kode)
        )

    assert_valuation_invariant(c, item_kode, branch_id)

    return {
        "item_kode": item_kode,
        "branch_id": branch_id,
        "qty_added": float(q_in),
        "cost_added_sen": v_in,
        "new_qty": new_qty_float,
        "new_value_sen": v1,
        "is_jasa": False
    }


def issue_value(c, item_kode: str, branch_id: int, qty: Any,
                source_type: Optional[str] = None, source_kode: Optional[str] = None,
                source_line_id: Optional[int] = None, actor: str = 'system') -> int:
    """
    Memproses pengeluaran nilai persediaan (OUT) dan menghasilkan issued_value_sen (COGS integer sen).
    Formula:
        1. Jika qout > q0 -> Tolak (Insufficient Inventory)
        2. Jika qout == q0 -> issued_value_sen = v0 (Full drain, no residual!)
        3. Selain itu -> issued_value_sen = ROUND_HALF_UP(v0 * qout / q0)
    """
    if is_jasa_item(c, item_kode):
        return 0

    q_out = _to_decimal_qty(qty)

    c.lock_transaction_key(f"inventory-val:{branch_id}:{item_kode}")
    val = get_or_create_valuation(c, item_kode, branch_id)
    
    q0 = _quantize_qty(val["qty_on_hand"])
    v0 = int(val["inventory_value_sen"])
    cur_ver = int(val["version"])

    if q_out > q0:
        raise HTTPException(
            409,
            f"Stok persediaan tidak mencukupi untuk item '{item_kode}' di cabang {branch_id}. "
            f"Tersedia: {q0}, Diminta: {q_out}"
        )

    if q_out == q0:
        # Full drain exact: habiskan saldo sen hingga 0 murni
        issued_value_sen = v0
        q1 = Decimal('0')
        v1 = 0
    else:
        # Formula murni §8.4 — tanpa clamp
        issued_val_dec = (Decimal(v0) * q_out) / q0
        issued_value_sen = _round_half_up_sen(issued_val_dec)
        v1 = v0 - issued_value_sen
        q1 = (q0 - q_out).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)

    new_qty_float = float(q1)

    c.execute(
        "UPDATE inv_valuation_balances SET "
        "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
        "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
        (new_qty_float, v1, item_kode, branch_id, cur_ver)
    )
    if c.rowcount == 0:
        raise HTTPException(409, f"Konflik konkurensi valuasi persediaan untuk item '{item_kode}' di branch {branch_id}")

    # [FIX-AUDIT] Nilai WA per cabang dipertahankan murni di inv_valuation_balances, jangan cemari tabel master global.

    assert_valuation_invariant(c, item_kode, branch_id)
    return issued_value_sen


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
                raise HTTPException(400, f"Void pergerakan IN akan menyebabkan saldo nilai persediaan negatif untuk item '{item_kode}' (exact reversal ditolak, total asli {line_val} sen)")
        elif jenis in ("OUT", "ADJ-"):
            # Membatalkan issue -> kembalikan exact line_qty dan line_val
            q1 = (q0 + line_qty).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
            v1 = v0 + line_val
        elif jenis == "TRANSFER":
            # Transfer antar lokasi dalam cabang yang sama tidak mengubah saldo valuasi cabang
            continue
        else:
            continue

        new_qty_float = float(q1)
        c.execute(
            "UPDATE inv_valuation_balances SET "
            "qty_on_hand = ?, inventory_value_sen = ?, version = version + 1, updated_at = CURRENT_TIMESTAMP "
            "WHERE inv_item_kode = ? AND branch_id = ? AND version = ?",
            (new_qty_float, v1, item_kode, branch_id, cur_ver)
        )
        if c.rowcount == 0:
            raise HTTPException(409, f"Konflik konkurensi saat reversal valuasi persediaan item '{item_kode}'")

        display_wa = _display_wa(v1, q1)
        c.execute(
            "UPDATE inv_items SET harga_beli_wa = ?, updated_at = CURRENT_TIMESTAMP WHERE kode = ?",
            (display_wa, item_kode)
        )
        assert_valuation_invariant(c, item_kode, branch_id)


# ── COMPATIBILITY WRAPPERS ───────────────────────────────────────────────────

def apply_receipt(c, item_kode: str, branch_id: int, qty: float, total_cost_sen: int) -> dict:
    """Wrapper untuk backward compatibility dengan receive_value."""
    res = receive_value(c, item_kode, branch_id, qty, total_cost_sen)
    if res.get("is_jasa"):
        return {
            **res,
            "qty_on_hand": 0.0,
            "inventory_value_sen": 0,
            "moving_avg_cost_sen": 0
        }
    new_qty = res["new_qty"]
    new_val = res["new_value_sen"]
    avg_cost = _display_wa(int(new_val), Decimal(str(new_qty))) if new_qty > 0 else 0
    return {
        **res,
        "qty_on_hand": new_qty,
        "inventory_value_sen": new_val,
        "moving_avg_cost_sen": avg_cost
    }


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


def apply_stocktake(c, item_kode: str, branch_id: int, physical_qty: float, coa_adjustment_override: Optional[str] = None) -> dict:
    """Penyesuaian stok opname: hanya stocktake turun yang diizinkan; stocktake naik ditolak via route."""
    if is_jasa_item(c, item_kode):
        return {
            "item_kode": item_kode,
            "branch_id": branch_id,
            "old_qty": 0.0,
            "new_qty": 0.0,
            "diff_qty": 0.0,
            "diff_value_sen": 0,
            "is_jasa": True
        }

    val = get_or_create_valuation(c, item_kode, branch_id)
    old_qty = Decimal(str(val["qty_on_hand"]))
    target_qty = Decimal(str(physical_qty))
    if target_qty < 0:
        raise HTTPException(400, f"qty_fisik tidak boleh negatif untuk item '{item_kode}'")
    diff_qty = target_qty - old_qty

    coa_adjustment = coa_adjustment_override
    if not coa_adjustment:
        item_row = c.execute("SELECT category_kode FROM inv_items WHERE kode = ?", (item_kode,)).fetchone()
        cat_kode = item_row["category_kode"] if item_row else None
        coa_adjustment = resolve_inventory_item_coa(c, cat_kode, target='SELISIH')

    if diff_qty < 0:
        if not coa_adjustment or not str(coa_adjustment).strip():
            raise HTTPException(400, f"Akun beban selisih/penyesuaian persediaan belum dikonfigurasi untuk item '{item_kode}'.")
        cogs_sen = issue_value(c, item_kode, branch_id, abs(diff_qty))
        return {
            "item_kode": item_kode,
            "branch_id": branch_id,
            "old_qty": float(old_qty),
            "new_qty": float(target_qty),
            "diff_qty": float(diff_qty),
            "diff_value_sen": -cogs_sen,
            "coa_adjustment": coa_adjustment,
            "is_jasa": False
        }
    elif diff_qty == 0:
        return {
            "item_kode": item_kode,
            "branch_id": branch_id,
            "old_qty": float(old_qty),
            "new_qty": float(target_qty),
            "diff_qty": 0.0,
            "diff_value_sen": 0,
            "coa_adjustment": coa_adjustment,
            "is_jasa": False
        }
    else:
        raise HTTPException(
            409,
            f"Stocktake naik (surplus fisik {diff_qty}) untuk item '{item_kode}' ditolak "
            "karena belum ada penetapan nilai perolehan otorisasi. Gunakan mutasi IN resmi."
        )
```

### C.2. `execute_invoice_inventory_flow` (`core/inventory_valuation.py`, baris 984–1338)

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
                            qty, harga_satuan, total, keterangan, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    (no_mv, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, branch_id)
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
                            qty, harga_satuan, total, keterangan, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    (no_mv_in, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, branch_id)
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
                            qty, harga_satuan, total, keterangan, branch_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    (no_mv_out, line_id, item["kode"], lot_id,
                     qty_in, harga_satuan, total_line, branch_id)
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

            if wa_lama <= 0 and item.get("jenis") == 'FISIK':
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
                        qty, harga_satuan, total, keterangan, branch_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                (no_mv, line_id, item["kode"], lot_id,
                 qty_out, harga_satuan_cogs, hpp_line, branch_id)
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

## RUANG LINGKUP D — `routes/inventory_return_api.py` (UTUH, baris 1–515)

```python
# routes/inventory_return_api.py — WS-7: Project Material Return-to-Stock
# ══════════════════════════════════════════════════════════════════════════════
# Merekam pengembalian material proyek ke gudang sebagai transaksi inventori
# resmi: movement IN → stok bertambah → valuator diperbarui → jurnal seimbang.
# Valuation basis: qty × harga_beli_wa saat ini (owner decision 2026-09-04).
# Actor: Depends(get_current_user) — Zero-Trust, fail-closed.
# Immutable once POSTED; void hanya via endpoint /void.
# ══════════════════════════════════════════════════════════════════════════════

from typing import List, Optional
from datetime import datetime
from core.time_helper import get_current_time_str
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, field_validator

from core.db_adapter import db, row, rows
from core.auth import get_current_user
from core.money import from_sen
from core.settings import get_setting, get_current_branch_id, resolve_inventory_item_accounts, require_inventory_enabled
from core.numbering import generate_kode
from core.utils import check_period_lock, normalize_limit_offset
from core.audit_service import write_audit
from core.journal_service import write_journal, void_journal, JournalPayload, JournalLine
from core.enums import SystemModule, TransactionStatus
from core.inventory_valuation import (
    _quantize_qty,
    _round_half_up_sen,
    adjust_location_stock_balance,
    apply_receipt,
    reverse_movement_value,
    upsert_stock_balance,
)

router = APIRouter(prefix="/api", tags=["inventory_return"])


# ── PYDANTIC MODELS ───────────────────────────────────────────────────────────

class MaterialReturnLineBody(BaseModel):
    inv_item_kode: str
    qty: float
    keterangan: str = ""

    @field_validator("qty")
    @classmethod
    def qty_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Kuantitas harus lebih besar dari 0.")
        return v


class MaterialReturnBody(BaseModel):
    kode: str = ""                      # kosong = auto-generate
    tanggal: str
    cost_center: str                    # Proyek sumber pengembalian (wajib)
    location_kode: str                  # Gudang tujuan (wajib)
    keterangan: str = ""
    lines: List[MaterialReturnLineBody]

    @field_validator("cost_center", "location_kode", mode="before")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field ini tidak boleh kosong.")
        return v.strip()

    @field_validator("lines")
    @classmethod
    def lines_must_not_be_empty(cls, v: List) -> List:
        if not v:
            raise ValueError("Minimal satu baris item harus disertakan.")
        return v


class VoidReturnBody(BaseModel):
    void_reason: str = ""


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

@router.post("/inventory/project-returns")
def create_project_material_return(
    body: MaterialReturnBody,
    user: dict = Depends(get_current_user),
):
    """Buat transaksi Pengembalian Material Proyek ke Gudang.

    Efek wajib (atomic, fail-closed):
      1. INSERT inv_movements (jenis=IN, POSTED, cost_center=proyek sumber)
      2. INSERT inv_movement_lines (qty, total=qty × harga_beli_wa)
      3. UPDATE inv_stock_balances (stok bertambah)
      4. apply_receipt → inv_valuation_balances (WA diperbarui)
      5. write_journal DR Persediaan / CR HPP/Proyek
    """
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")

    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)

        # ── GUARD: Periode lock ───────────────────────────────────────────────
        check_period_lock(c, body.tanggal)

        # ── GUARD: Cost center (proyek sumber) harus ada ─────────────────────
        cc = row(c.execute(
            "SELECT kode FROM cost_centers WHERE kode=? AND branch_id=?",
            (body.cost_center, branch_id),
        ).fetchone())
        if not cc:
            raise HTTPException(
                400,
                f"Cost center / proyek '{body.cost_center}' tidak ditemukan di cabang ini.",
            )

        # ── GUARD: Lokasi gudang tujuan harus ada ────────────────────────────
        loc = row(c.execute(
            "SELECT kode FROM inv_locations WHERE kode=? AND branch_id=?",
            (body.location_kode, branch_id),
        ).fetchone())
        if not loc:
            raise HTTPException(
                400,
                f"Lokasi gudang '{body.location_kode}' tidak ditemukan di cabang ini.",
            )

        # ── Resolve COA persediaan dan HPP ────────────────────────────────────
        coa_persediaan = get_setting(c, "inv_coa_persediaan")
        coa_hpp = get_setting(c, "inv_coa_hpp")
        if not coa_persediaan or not coa_hpp:
            raise HTTPException(
                400,
                "COA Persediaan atau COA HPP belum dikonfigurasi di Pengaturan. "
                "Harap isi 'inv_coa_persediaan' dan 'inv_coa_hpp'.",
            )

        # ── Validasi semua baris sebelum memulai mutasi ───────────────────────
        prepared: list = []
        for line in body.lines:
            item = row(c.execute(
                "SELECT kode, nama, jenis, harga_beli_wa, category_kode "
                "FROM inv_items WHERE kode=? AND is_active=1 AND branch_id=?",
                (line.inv_item_kode, branch_id),
            ).fetchone())
            if not item:
                raise HTTPException(
                    400,
                    f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif di cabang ini.",
                )
            if item["jenis"] == "JASA":
                raise HTTPException(
                    400,
                    f"Item '{line.inv_item_kode}' berjenis JASA dan tidak memiliki stok fisik. "
                    "Pengembalian JASA tidak diizinkan.",
                )

            wa_sen: int = int(item["harga_beli_wa"] or 0)
            qty_dec = _quantize_qty(line.qty)
            qty = float(qty_dec)
            total_sen: int = _round_half_up_sen(Decimal(wa_sen) * qty_dec)

            # ── GUARD: total nilai > 0 ────────────────────────────────────────
            if total_sen <= 0:
                raise HTTPException(
                    400,
                    f"Total nilai pengembalian item '{line.inv_item_kode}' adalah 0. "
                    "Perbarui Harga Beli WA item sebelum mencatat pengembalian.",
                )

            harga_satuan = wa_sen  # unit cost = current WA

            # Resolve item-level COA (category override jika ada)
            # ==============================================================================
            # [CONSOLIDATED TO core.settings.resolve_inventory_item_accounts]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # item_coa_persediaan = coa_persediaan
            # item_coa_hpp = coa_hpp
            # if item.get("category_kode"):
            #     cat = row(c.execute(
            #         "SELECT coa_persediaan_kode, coa_hpp_kode FROM inv_categories WHERE kode=?",
            #         (item["category_kode"],),
            #     ).fetchone())
            #     if cat:
            #         item_coa_persediaan = cat.get("coa_persediaan_kode") or coa_persediaan
            #         item_coa_hpp = cat.get("coa_hpp_kode") or coa_hpp
            # ==============================================================================
            cat_persediaan, cat_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
            item_coa_persediaan = cat_persediaan or coa_persediaan
            item_coa_hpp = cat_hpp or coa_hpp

            prepared.append({
                "item": item,
                "qty": qty,
                "total_sen": total_sen,
                "harga_satuan": harga_satuan,
                "coa_persediaan": item_coa_persediaan,
                "coa_hpp": item_coa_hpp,
                "keterangan": line.keterangan or body.keterangan,
            })

        # ── Generate kode movement ────────────────────────────────────────────
        mv_kode = body.kode.strip() if body.kode.strip() else generate_kode(
            c, "inv_movement", transaction_date=body.tanggal
        )

        now_str = get_current_time_str()

        # ── INSERT inv_movements header ───────────────────────────────────────
        c.execute(
            """INSERT INTO inv_movements
                   (kode, tgl_transaksi, jenis, ref_dokumen, status,
                    cost_center, keterangan, location_kode,
                    created_at, created_by, branch_id)
               VALUES (?, ?, 'IN', ?, 'POSTED', ?, ?, ?, ?, ?, ?)""",
            (
                mv_kode, body.tanggal,
                f"RETURN-{mv_kode}",        # ref_dokumen — self-referencing return
                body.cost_center,
                body.keterangan,
                body.location_kode,
                now_str, actor, branch_id,
            ),
        )

        # ── Per-line mutations ────────────────────────────────────────────────
        jnl_lines: list = []
        total_value_sen = 0

        for idx, p in enumerate(prepared, start=1):
            item_kode = p["item"]["kode"]
            qty = p["qty"]
            total_sen = p["total_sen"]
            harga_satuan = p["harga_satuan"]

            # INSERT inv_movement_lines
            c.execute(
                """INSERT INTO inv_movement_lines
                       (header_kode, id, inv_item_kode, qty,
                        harga_satuan, total, keterangan, branch_id, location_kode)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    mv_kode, idx, item_kode, qty,
                    harga_satuan, total_sen,
                    p["keterangan"], branch_id, body.location_kode,
                ),
            )

            # ==============================================================================
            # [CONSOLIDATED TO core.inventory_valuation.upsert_stock_balance]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # c.execute(
            #     "INSERT INTO inv_stock_balances "
            #     "(inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?,?,?,?) "
            #     "ON CONFLICT(inv_item_kode, location_kode, branch_id) "
            #     "DO UPDATE SET stok_qty = stok_qty + ?",
            #     (item_kode, body.location_kode, branch_id, qty, qty),
            # )
            # ==============================================================================
            upsert_stock_balance(
                c,
                item_kode=item_kode,
                location_kode=body.location_kode,
                branch_id=branch_id,
                qty_delta=qty,
            )

            # Valuator: apply_receipt (WS-2 wiring — receive_value → WA update)
            apply_receipt(c, item_kode=item_kode, branch_id=branch_id, qty=qty, total_cost_sen=total_sen)

            # Accumulate journal lines
            jnl_lines.append(JournalLine(
                coa_kode=p["coa_persediaan"],
                debit=from_sen(total_sen),
                keterangan=f"Pengembalian material proyek {body.cost_center}",
            ))
            jnl_lines.append(JournalLine(
                coa_kode=p["coa_hpp"],
                kredit=from_sen(total_sen),
                keterangan=f"Balik biaya proyek {body.cost_center}: {item_kode}",
            ))
            total_value_sen += total_sen

        # ── Write balanced journal ────────────────────────────────────────────
        jnl_kode = write_journal(c, JournalPayload(
            tanggal=body.tanggal,
            no_dokumen=mv_kode,
            modul=SystemModule.INVENTORY,
            keterangan=f"Return material proyek {body.cost_center} → gudang {body.location_kode}",
            cost_center=body.cost_center,
            source_type="inv_movements",
            source_kode=mv_kode,
            lines=jnl_lines,
        ))

        write_audit(
            c, table="inv_movements", record_id=mv_kode,
            action="INSERT", new_value={"kode": mv_kode, "jenis": "IN", "status": "POSTED"},
            user=actor,
        )

        return {
            "ok": True,
            "movement_kode": mv_kode,
            "journal_kode": jnl_kode,
            "total_value": from_sen(total_value_sen),
        }


@router.post("/inventory/project-returns/{mv_kode}/void")
def void_project_material_return(
    mv_kode: str,
    void_reason: str = "",
    user: dict = Depends(get_current_user),
):
    """Void sebuah Pengembalian Material Proyek yang sudah POSTED.

    Reversal (atomic, fail-closed):
      1. Validasi movement ada, POSTED, milik cabang ini
      2. reverse_movement_value → valuation dikembalikan
      3. inv_stock_balances dikurangi kembali
      4. void_journal → jurnal dibatalkan
      5. Status movement → VOID
    """
    actor = user.get("username") if isinstance(user, dict) else None
    if not actor:
        raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")

    with db() as c:
        require_inventory_enabled(c)
        branch_id = get_current_branch_id(c)
        c.lock_transaction_key(f"inv-movement:{mv_kode}")

        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode=?", (mv_kode,)
        ).fetchone())
        if not mv:
            raise HTTPException(404, f"Movement '{mv_kode}' tidak ditemukan.")

        # ── GUARD: Branch isolation ───────────────────────────────────────────
        if mv.get("branch_id") != branch_id:
            raise HTTPException(
                403,
                "Void ditolak. Return movement ini milik cabang lain dan tidak dapat "
                "di-void dari node ini.",
            )

        if mv["status"] == TransactionStatus.VOID.value:
            raise HTTPException(400, "Movement sudah di-void.")

        # Hanya izinkan void movement yang merupakan return (ref_dokumen berformat RETURN-*)
        if not (mv.get("ref_dokumen") or "").startswith("RETURN-"):
            raise HTTPException(
                400,
                "Endpoint ini hanya dapat mem-void transaksi Pengembalian Material Proyek.",
            )

        check_period_lock(c, mv["tgl_transaksi"])

        mv_lines = rows(c.execute(
            "SELECT * FROM inv_movement_lines WHERE header_kode=? AND branch_id=?",
            (mv_kode, branch_id),
        ).fetchall())

        location_kode = mv.get("location_kode") or ""

        # ── GUARD: Pre-validate reversal — cek stok cukup ────────────────────
        for ln in mv_lines:
            stk = row(c.execute(
                "SELECT stok_qty FROM inv_stock_balances "
                "WHERE inv_item_kode=? AND location_kode=? AND branch_id=?",
                (ln["inv_item_kode"], location_kode, branch_id),
            ).fetchone())
            available = _quantize_qty(stk["stok_qty"] if stk else 0)
            needed = _quantize_qty(ln["qty"])
            if available - needed < Decimal("0"):
                raise HTTPException(
                    400,
                    f"Stok item '{ln['inv_item_kode']}' di lokasi '{location_kode}' "
                    f"tidak mencukupi untuk reversal (tersedia: {available}, dibutuhkan: {needed}).",
                )

        # ── Reversal valuasi exact dari movement historis ─────────────────────
        reverse_movement_value(c, original_movement_kode=mv_kode, actor=actor)

        # ── Kurangi stock balance ─────────────────────────────────────────────
        for ln in mv_lines:
            needed = _quantize_qty(ln["qty"])
            adjust_location_stock_balance(
                c,
                item_kode=ln["inv_item_kode"],
                location_kode=location_kode,
                branch_id=branch_id,
                qty_delta=-needed,
                require_existing=True,
                insufficient_status_code=409,
                insufficient_detail=f"Race condition: stok item '{ln['inv_item_kode']}' berubah saat proses void.",
                missing_detail=f"Race condition: stok item '{ln['inv_item_kode']}' berubah saat proses void.",
            )

        # ── Void jurnal terkait ───────────────────────────────────────────────
        void_journal(c, mv_kode, void_reason or f"Void return {mv_kode}", actor)

        # ── Update status movement ────────────────────────────────────────────
        now = get_current_time_str()
        c.execute(
            "UPDATE inv_movements SET status=?, void_reason=?, void_at=?, void_by=? WHERE kode=? AND branch_id=? AND status='POSTED'",
            (TransactionStatus.VOID.value, void_reason, now, actor, mv_kode, branch_id),
        )
        if c.rowcount != 1:
            raise HTTPException(409, "Retur material proyek sudah di-void atau berubah status secara konkuren.")

        write_audit(
            c, table="inv_movements", record_id=mv_kode,
            action="UPDATE",
            old_value={"status": "POSTED"},
            new_value={"status": "VOID", "void_by": actor, "void_reason": void_reason},
            user=actor,
        )

        return {"ok": True, "movement_kode": mv_kode}


@router.get("/inventory/project-returns")
def list_project_material_returns(
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    cost_center: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):
    """Daftar transaksi Pengembalian Material Proyek milik cabang aktif."""
    from fastapi.params import Param
    if isinstance(from_date, Param):
        from_date = from_date.default
    if isinstance(to_date, Param):
        to_date = to_date.default
    if isinstance(cost_center, Param):
        cost_center = cost_center.default
    limit, offset = normalize_limit_offset(limit, offset, default_limit=500, max_limit=2000)
    with db() as c:
        branch_id = get_current_branch_id(c)
        params: list = [branch_id]
        filters = ["m.branch_id = ?", "m.ref_dokumen LIKE 'RETURN-%'"]

        if from_date:
            filters.append("m.tgl_transaksi >= ?")
            params.append(from_date)
        if to_date:
            filters.append("m.tgl_transaksi <= ?")
            params.append(to_date)
        if cost_center:
            filters.append("m.cost_center = ?")
            params.append(cost_center)

        where = " AND ".join(filters)
        sql = f"""
            SELECT m.kode, m.tgl_transaksi, m.status, m.cost_center,
                   m.location_kode, m.keterangan, m.created_by,
                   COALESCE(SUM(ml.total), 0) AS total_value_sen
              FROM inv_movements m
              LEFT JOIN inv_movement_lines ml ON ml.header_kode = m.kode
             WHERE {where}
             GROUP BY m.kode
             ORDER BY m.tgl_transaksi DESC, m.kode DESC
             LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        result = rows(c.execute(sql, params).fetchall())
        return [
            {
                **dict(r),
                "total_value": from_sen(r["total_value_sen"]),
            }
            for r in result
        ]


@router.get("/inventory/project-returns/{mv_kode}")
def get_project_material_return(
    mv_kode: str,
    user: dict = Depends(get_current_user),
):
    """Detail satu transaksi Pengembalian Material Proyek."""
    with db() as c:
        branch_id = get_current_branch_id(c)
        mv = row(c.execute(
            "SELECT * FROM inv_movements WHERE kode=? AND branch_id=? AND ref_dokumen LIKE 'RETURN-%'",
            (mv_kode, branch_id),
        ).fetchone())
        if not mv:
            raise HTTPException(404, f"Return movement '{mv_kode}' tidak ditemukan.")

        mv_lines = rows(c.execute(
            """SELECT ml.*, i.nama AS item_nama, i.satuan
                 FROM inv_movement_lines ml
                 JOIN inv_items i ON i.kode = ml.inv_item_kode
                WHERE ml.header_kode = ? AND ml.branch_id = ?""",
            (mv_kode, branch_id),
        ).fetchall())

        return {
            **dict(mv),
            "lines": [
                {
                    **dict(ln),
                    "total_display": from_sen(ln["total"]),
                    "harga_satuan_display": from_sen(ln["harga_satuan"]),
                }
                for ln in mv_lines
            ],
        }
```
