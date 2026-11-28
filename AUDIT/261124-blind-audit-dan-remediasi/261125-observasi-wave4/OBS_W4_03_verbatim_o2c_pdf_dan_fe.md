# OBSERVASI WAVE 4 (03): VERBATIM O2C, PDF & FRONTEND

Dokumen ini berisi kutipan kode sumber aktif **verbatim utuh** (tanpa pemotongan `...`) untuk Ruang Lingkup E (`routes/sales_api.py`, `routes/direct_sales_api.py`, serta referensi langsung `core/commercial_tax_settlement_service.py`) dan F (`routes/report_pdf_api.py`, `frontend-v2/src/pages/DirectSalesPage.jsx`, `frontend-v2/src/pages/InventoryStocktakePage.jsx`).

---

## RUANG LINGKUP E — `routes/sales_api.py`, `core/commercial_tax_settlement_service.py`, & `routes/direct_sales_api.py`

### E.1. `routes/sales_api.py`: `SalesInvoiceLineBody`, `SalesInvoiceBody` (baris 41–99)

```python
class SalesInvoiceLineBody(BaseModel):
    coa_kode: str = ''
    cost_center: Optional[str] = None
    nominal: Decimal          # DPP sebelum pajak
    nominal_diskon: Decimal = 0
    diskon_id: Optional[int] = None
    taxes: List[str] = []
    keterangan: str = ''
    # --- INV integration (optional) ---
    inv_item_kode : str | None = None
    lot_id  : int | None = None
    qty     : float | None = None
    satuan  : str | None = None

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('nominal', 'nominal_diskon', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v < 0:
            raise ValueError("Nominal tidak boleh negatif.")
        return v

    @field_validator('nominal_diskon', mode='after')
    @classmethod
    def prevent_discount_overflow(cls, v: Decimal, info):
        nom = info.data.get('nominal', Decimal(0))
        if v > nom:
            raise ValueError("Nominal diskon tidak boleh melebihi nominal baris item.")
        return v

class SalesInvoiceBody(BaseModel):
    no_invoice: str           # kosong string = AUTO via generate_kode
    tanggal: str
    tanggal_jatuh: str = ''
    customer_kode: str
    mata_uang_kode: str = 'IDR'
    kurs: str = '1.00'
    cost_center: Optional[str] = None
    default_coa_kode: str = ''
    keterangan: str = ''
    no_surat_jalan: str = ''
    no_ref_eksternal: str = ''
    no_faktur_pajak: str = ''
    location_kode: str = ''
    lines: List[SalesInvoiceLineBody]

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v
```

### E.2. `routes/sales_api.py`: `create_invoice` — Validasi `JASA` vs `FISIK`, `location_kode`, & Pemanggilan `execute_invoice_inventory_flow` (baris 591–892)

```python
@router.post("/sales/invoices")
def create_invoice(b: SalesInvoiceBody, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"), user: dict = Depends(get_current_user)):
    if not b.lines:
        raise HTTPException(400, "Minimal 1 baris item")

    with db() as c:
        def _do_action():
            # [OVERRIDE FROZEN FILE: create_invoice — T-05 K-08: Kepatuhan inv_enabled (Opsi 1 Ketat) & Validasi Gudang]
            current_branch = get_current_branch_id(c)
            inv_enabled = is_inventory_enabled(c)
            check_period_lock(c, b.tanggal)
            _validate_base_currency_and_kurs(c, b.mata_uang_kode, b.kurs)
            # Validasi customer
            cust = row(c.execute("SELECT kode, npwp, default_coa_kode, payment_term_kode FROM customers WHERE kode=? AND is_active=1", (b.customer_kode,)).fetchone())
            if not cust:
                raise HTTPException(400, f"Customer '{b.customer_kode}' tidak ditemukan atau tidak aktif")
            cust_npwp = cust.get('npwp', '')

            # Hitung total
            total_before_tax = 0
            total_tax = 0
            total_diskon_sen = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            has_ppn = False
            prepared_lines = []
            has_physical_items = False

            for i, line in enumerate(b.lines):
                item_data = None
                if line.inv_item_kode:
                    item_data = row(c.execute(
                        "SELECT kode, nama, jenis, category_kode FROM inv_items WHERE kode=? AND is_active=1",
                        (line.inv_item_kode,),
                    ).fetchone())
                    if not item_data:
                        raise HTTPException(400, f"Item '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
                    jenis_item = str(item_data.get('jenis') or 'FISIK').upper()
                    if jenis_item in ('FISIK', 'RAKITAN'):
                        has_physical_items = True
                        if not inv_enabled:
                            raise HTTPException(
                                400,
                                "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
                                "Untuk transaksi non-gudang, gunakan item JASA atau baris non-item (misal Pendapatan Lain-Lain).",
                            )
                        if (line.qty or 0) <= 0:
                            raise HTTPException(
                                400,
                                f"Baris ke-{i+1}: Item fisik '{item_data.get('nama') or line.inv_item_kode}' wajib memiliki qty > 0 saat modul inventori aktif.",
                            )

                if not line.coa_kode:
                    if item_data:
                        coa_penjualan = resolve_inventory_item_coa(c, item_data['category_kode'], target='PENJUALAN')
                        if not coa_penjualan:
                            raise HTTPException(400, f"Kategori dari item '{line.inv_item_kode}' tidak memiliki COA Penjualan Barang yang dikonfigurasi.")
                        line.coa_kode = coa_penjualan
                    else:
                        default_coa = (
                            b.default_coa_kode
                            or cust.get('default_coa_kode', '')
                            or get_setting(c, 'akun_pendapatan_utama', '')
                            or get_setting(c, 'akun_pendapatan_jasa_default', '')
                        )
                        if not default_coa:
                            raise HTTPException(
                                400,
                                f"Baris ke-{i+1} memerlukan Akun COA, harap isi Akun Pendapatan Utama di Header/Pengaturan Sistem atau pilih Item Barang/Jasa."
                            )
                        line.coa_kode = default_coa

                # Validasi akun pendapatan aktif dan bertipe leaf
                assert_leaf_coa(c, line.coa_kode, f"Akun Pendapatan baris ke-{i+1}")

                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon)
                net_sen = nom_sen - diskon_sen

                line_taxes = []
                line_tax_sen = 0

                for tax_id_val in line.taxes:
                    # ==============================================================================
                    # [CONSOLIDATED TO core.tax_policy.get_commercial_tax_rate]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # tax_rate_obj = _get_tax_rate(c, tax_id_val, b.tanggal)
                    # ==============================================================================
                    tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="SALES")
                    # ==============================================================================
                    # [CONSOLIDATED TO core.tax_policy.calc_commercial_tax]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # t_sen = _calc_tax(net_sen, tax_rate_obj['tarif_bp'])
                    # ==============================================================================
                    try:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                    except ValueError as exc:
                        raise HTTPException(400, str(exc)) from exc
                    t_sen = calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])
                    if tax_nature == 'PPN':
                        has_ppn = True
                        total_ppn_sen += t_sen
                    elif tax_nature == 'PB1':
                        total_pb1_sen += t_sen
                    else:
                        total_pph_sen += t_sen

                    line_taxes.append((tax_id_val, t_sen, tax_rate_obj))
                    line_tax_sen += t_sen

                total_before_tax += net_sen
                total_diskon_sen += diskon_sen
                total_tax += line_tax_sen
                prepared_lines.append((line, nom_sen, diskon_sen, line_tax_sen, line_taxes))

            total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            has_ppn = has_ppn or (total_ppn_sen > 0)
            assert_partner_tax_compliance(c, 'customer', b.customer_kode, cust_npwp, force_required=has_ppn)

            no_inv = b.no_invoice.strip()
            if not no_inv:
                no_inv = generate_kode(c, 'sales_invoice', transaction_date=b.tanggal)

            actor = user.get('username', 'system') if isinstance(user, dict) else 'system'
            # ==============================================================================
            # [CONSOLIDATED TO core.time_helper.calculate_due_date]
            # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
            # b.tanggal_jatuh langsung dipassing ke INSERT INTO sales_invoices
            # ==============================================================================
            tanggal_jatuh = calculate_due_date(c, b.tanggal, b.tanggal_jatuh, cust.get('payment_term_kode'))

            raw_loc = (b.location_kode or '').strip()
            if not inv_enabled:
                effective_location_kode = ''
            elif has_physical_items:
                if not raw_loc:
                    raise HTTPException(400, "Gudang pengeluaran (location_kode) wajib dipilih untuk penjualan barang fisik.")
                loc_row = row(c.execute(
                    "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
                    (raw_loc,),
                ).fetchone())
                if not loc_row:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak ditemukan.")
                if int(loc_row.get('is_active') or 0) != 1:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak aktif.")
                if int(loc_row.get('branch_id') or 0) != int(current_branch):
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' bukan milik cabang aktif.")
                effective_location_kode = loc_row['kode']
            elif raw_loc:
                loc_row = row(c.execute(
                    "SELECT kode, is_active, branch_id FROM inv_locations WHERE kode = ?",
                    (raw_loc,),
                ).fetchone())
                if not loc_row:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak ditemukan.")
                if int(loc_row.get('is_active') or 0) != 1:
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' tidak aktif.")
                if int(loc_row.get('branch_id') or 0) != int(current_branch):
                    raise HTTPException(400, f"Lokasi gudang '{raw_loc}' bukan milik cabang aktif.")
                effective_location_kode = loc_row['kode']
            else:
                effective_location_kode = ''

            c.execute(
                "INSERT INTO sales_invoices"
                "(kode, tanggal, tanggal_jatuh, customer_kode, cost_center, "
                "mata_uang_kode, kurs, "
                "total_before_tax, total_tax, total, keterangan, no_surat_jalan, no_ref_eksternal, no_faktur_pajak, "
                "status, location_kode, created_by, branch_id) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    no_inv, b.tanggal, tanggal_jatuh,
                    b.customer_kode, b.cost_center, b.mata_uang_kode, str(b.kurs),
                    total_before_tax, total_tax, total_sen,
                    b.keterangan, b.no_surat_jalan, b.no_ref_eksternal, b.no_faktur_pajak,
                    TransactionStatus.OUTSTANDING.value, effective_location_kode, actor, current_branch
                )
            )

            jnl_lines = []
            
            for index, (line, nom_sen, diskon_sen, line_tax_sen, line_taxes) in enumerate(prepared_lines, start=1):
                c.execute(
                    "INSERT INTO sales_invoice_lines"
                    "(header_kode, id, coa_kode, cost_center, nominal, nominal_diskon, diskon_id, keterangan, inv_item_kode, lot_id, qty, satuan, branch_id) "
                    "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        no_inv, index, line.coa_kode, line.cost_center or b.cost_center,
                        nom_sen, diskon_sen, line.diskon_id, line.keterangan,
                        line.inv_item_kode, line.lot_id, line.qty, line.satuan or '',
                        get_current_branch_id(c)
                    )
                )

                for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                    c.execute(
                        "INSERT INTO sales_invoice_line_taxes(invoice_kode, line_id, tax_rate_kode, tax_nominal) VALUES(?,?,?,?)",
                        (no_inv, index, tax_id_val, t_sen)
                    )

                # --- INV auto-movement (jenis=OUT) ---
                if inv_enabled and line.inv_item_kode is not None:
                    # ==============================================================================
                    # [CONSOLIDATED TO core.inventory_valuation.execute_invoice_inventory_flow]
                    # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
                    # item = row(c.execute(
                    #     "SELECT kode, harga_beli_wa, category_kode, jenis "
                    #     "FROM inv_items WHERE kode = ? AND is_active = 1",
                    #     (line.inv_item_kode,)
                    # ).fetchone())
                    # if not item:
                    #     raise HTTPException(400, f"Item kode={line.inv_item_kode} tidak ditemukan atau tidak aktif")
                    # if item.get("jenis") == 'JASA':
                    #     continue
                    # stock_bal = row(c.execute(
                    #     "SELECT stok_qty FROM inv_stock_balances WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
                    #     (item["kode"], b.location_kode, get_current_branch_id(c))
                    # ).fetchone())
                    # stok_lama = stock_bal["stok_qty"] if stock_bal else 0
                    # qty_out   = line.qty or 0
                    # wa_lama   = item["harga_beli_wa"] or 0
                    # if wa_lama <= 0:
                    #     wa_lama = get_valuation_unit_cost_sen(c, item["kode"], get_current_branch_id(c))
                    # if stok_lama < qty_out:
                    #     raise HTTPException(400, f"Stok tidak cukup untuk {line.inv_item_kode} di lokasi {b.location_kode}. Tersedia: {stok_lama}, Dibutuhkan: {qty_out}")
                    # if wa_lama <= 0 and item.get("jenis") == 'FISIK':
                    #     raise HTTPException(
                    #         400,
                    #         f"Item '{item['kode']}' memiliki Nilai Perolehan Rata-Rata (WA) Rp 0. Tidak dapat membukukan HPP Persediaan fisik tanpa valuasi."
                    #     )
                    # coa_persediaan, coa_hpp = resolve_inventory_item_accounts(c, item.get("category_kode"))
                    # if not coa_persediaan or not coa_hpp:
                    #     raise HTTPException(400, "COA inventori belum dikonfigurasi")
                    # now_str   = get_current_time_str()
                    # no_mv     = generate_kode(c, "inv_movement", transaction_date=b.tanggal)
                    # c.execute(
                    #     """INSERT INTO inv_movements
                    #            (kode, tgl_transaksi, jenis,
                    #             ref_dokumen, status, cost_center,
                    #             keterangan, location_kode, created_at, created_by, branch_id)
                    #        VALUES (?, ?, 'OUT', ?, 'POSTED', ?,
                    #                ?, ?, ?, 'system', ?)""",
                    #     (no_mv, b.tanggal,
                    #      f"INV-{no_inv}",
                    #      line.cost_center or b.cost_center or None,
                    #      f"Auto dari sales invoice {no_inv}", b.location_kode,
                    #      now_str, get_current_branch_id(c))
                    # )
                    # actor_id = str(user.get('id', actor)) if isinstance(user, dict) else actor
                    # hpp_line = issue_value(c, item["kode"], get_current_branch_id(c), qty_out, source_type="sales", source_kode=no_inv, actor=actor_id)
                    # harga_satuan_cogs = int(round(hpp_line / qty_out)) if qty_out > 0 else 0
                    # c.execute(
                    #     """INSERT INTO inv_movement_lines
                    #            (header_kode, id, inv_item_kode, lot_id,
                    #             qty, harga_satuan, total, keterangan, branch_id)
                    #        VALUES (?, ?, ?, ?, ?, ?, ?, '', ?)""",
                    #     (no_mv, index, item["kode"], line.lot_id,
                    #      qty_out, harga_satuan_cogs, hpp_line, get_current_branch_id(c))
                    # )
                    # c.execute(
                    #     "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
                    #     "WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ? AND stok_qty >= ?",
                    #     (qty_out, item["kode"], b.location_kode, get_current_branch_id(c), qty_out)
                    # )
                    # if c.rowcount == 0:
                    #     raise HTTPException(
                    #         400,
                    #         f"Stok item '{item['kode']}' di lokasi '{b.location_kode}' tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard)."
                    #     )
                    # if line.lot_id is not None:
                    #     c.execute(
                    #         "UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ? AND qty_sisa >= ?",
                    #         (qty_out, line.lot_id, qty_out)
                    #     )
                    #     if c.rowcount == 0:
                    #         raise HTTPException(
                    #             400,
                    #             f"Sisa kuota lot ID {line.lot_id} tidak mencukupi saat proses penyimpanan (dicegat oleh konkurensi guard)."
                    #         )
                    # jnl_lines.append(JournalLine(coa_kode=coa_hpp, debit=from_sen(hpp_line), keterangan=f"HPP Penjualan: INV-{no_inv}", cost_center=b.cost_center))
                    # jnl_lines.append(JournalLine(coa_kode=coa_persediaan, kredit=from_sen(hpp_line), keterangan=f"Persediaan Keluar: INV-{no_inv}", cost_center=b.cost_center))
                    # ==============================================================================
                    actor_id = str(user.get('id', actor)) if isinstance(user, dict) else actor
                    execute_invoice_inventory_flow(
                        c,
                        direction='OUT',
                        invoice_kode=no_inv,
                        tanggal=b.tanggal,
                        location_kode=effective_location_kode,
                        lines_data=[{
                            "line_id": index,
                            "inv_item_kode": line.inv_item_kode,
                            "qty": line.qty or 0,
                            "lot_id": line.lot_id,
                            "cost_center": line.cost_center or b.cost_center or None,
                            "header_cost_center": b.cost_center,
                        }],
                        actor=actor_id,
                        journal_lines=jnl_lines,
                    )
```

### E.3. `routes/sales_api.py`: Rekaman `sales_payment_wht` & `void_payment_in` (baris 1577–1635, 1653–1768)

```python
        # Rekam ke tax_ledger_entries jika ada withholding tax
        if potongan_sen > 0:
            # [PSAK & UU PPH COMPLIANT DPP RESOLUTION]
            # DPP pemotongan PPh adalah DPP netto sebelum PPN (setelah diskon baris).
            # Jika pelunasan parsial, DPP dihitung secara proporsional terhadap total tagihan.
            # [ARCHITECTURAL & TAX INVARIANT — DILARANG UBAH KE bruto_prestasi_sen]
            # Pada kwitansi termin konstruksi, Pendapatan (PSAK 72) memang diakui penuh di
            # bruto_prestasi_sen, TETAPI dasar pemotongan PPh (withholding tax) pada pelunasan kas
            # WAJIB menggunakan kwitansi.dpp_sen (NETTO setelah amortisasi DP & potongan retensi):
            #   1. Porsi DP sudah menjadi objek potong PPh saat pembayaran Uang Muka diterima.
            #   2. Porsi Retensi belum dibayar dan akan dipotong PPh saat dokumen RETENSI dicairkan.
            #   3. Total DPP PPh siklus proyek tetap = 100% Nilai Kontrak (DP + Termin Netto + Retensi).
            # Mengubah inv_dpp ke bruto_prestasi_sen akan memicu PPh BERGANDA (double-withholding)
            # atas DP & Retensi serta merusak rasio proporsional pelunasan parsial karena
            # bruto_prestasi_sen dapat melebihi nominal_tagihan_sen.
            # (Khusus dokumen tipe='RETENSI', bruto_prestasi_sen=0 dan dpp_sen = nominal klaim retensi.)
            if clean_kwt:
                kwt_ref = kwitansi_meta.get(clean_kwt) or {}
                inv_total = int(kwt_ref.get("nominal_tagihan_sen") or 0)
                inv_dpp = int(kwt_ref.get("dpp_sen") or 0) or inv_total
                target_bupot_no = (line.no_bukti_potong or '').strip() or pay_kode
                target_meta = {"kwitansi_kode": clean_kwt}
            else:
                inv_ref = invoice_meta.get(clean_inv) or {}
                inv_total = inv_ref.get("total") or 0
                inv_dpp = inv_ref.get("net_dpp_sen") or inv_ref.get("total_before_tax") or 0
                target_bupot_no = (line.no_bukti_potong or '').strip() or pay_kode
                target_meta = {"invoice_kode": clean_inv or ""}

            if inv_total > 0 and inv_dpp > 0:
                dpp_potongan_sen = int(
                    (
                        Decimal(alokasi_sen) * Decimal(inv_dpp) / Decimal(inv_total)
                    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
                )
            else:
                dpp_potongan_sen = alokasi_sen

            tarif_bps = calc_effective_bps(potongan_sen, dpp_potongan_sen)
            cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (b.customer_kode,)).fetchone()) if b.customer_kode else None
            record_tax_ledger_entry(c, {
                "no_dokumen": target_bupot_no,
                "modul_sumber": "sales_payment_wht",
                "partner_kode": b.customer_kode or "",
                "npwp_saat_transaksi": (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or "",
                "dpp_sen": dpp_potongan_sen,
                "tarif_bps": tarif_bps,
                "tax_nominal_sen": potongan_sen,
                "tax_jenis_kode": "PPH",
                "branch_id": get_current_branch_id(c),
                "link_01": pay_kode,
                "link_02": json.dumps({
                    "pph_jenis": pph_jenis,
                    "pph_coa_kode": resolved_line_coa,
                    "no_bukti_potong": (line.no_bukti_potong or '').strip(),
                    **target_meta,
                })
            })
```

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

### E.4. `core/commercial_tax_settlement_service.py`: Kategori Pajak Komersial & `assert_commercial_tax_not_settled` (referensi aktif dipanggil langsung oleh `void_payment_in`, baris 34–39 & 1500–1579)

```python
COMMERCIAL_TAX_CATEGORIES = ("PPN", "PPH_AP", "PB1", "UMKM_FINAL")
_PPN_OUTPUT_BASE_MODULS = ("sales", "customer_dp", "customer_dp_apply", "contractor_billing", "contractor_billing_retention")
_PPN_OUTPUT_MODULS = _PPN_OUTPUT_BASE_MODULS + tuple(f"{m}_void" for m in _PPN_OUTPUT_BASE_MODULS)
_PPN_INPUT_MODULS = ("purchase", "purchase_void")
_PPH_AP_MODULS = ("purchase", "purchase_void")
_PB1_MODULS = ("sales", "sales_void")
```

```python
def assert_commercial_tax_not_settled(
    c,
    branch_id: int,
    *,
    no_dokumen: str,
    tanggal: str,
    has_ppn: bool = False,
    affects_umkm: bool = False,
) -> None:
    """Tolak void dokumen hulu (HTTP 409) bila pajaknya atau masa pajak terkait sudah masuk setoran aktif."""
    clean_doc = (no_dokumen or "").strip()
    if clean_doc:
        settled_line = c.execute(
            """
            SELECT tsh.kode, tsh.status, tsh.anchor_2 AS category
            FROM tax_settlement_lines tsl
            JOIN tax_settlement_header tsh ON tsh.kode = tsl.header_kode
            WHERE UPPER(COALESCE(tsh.anchor_1, '')) = 'COMMERCIAL'
              AND tsh.branch_id = ?
              AND UPPER(tsh.status) IN ('DRAFT', 'POSTED')
              AND tsl.source_kode = ?
            LIMIT 1
            """,
            (branch_id, clean_doc),
        ).fetchone()
        if settled_line:
            raise HTTPException(
                409,
                f"Dokumen '{clean_doc}' tidak dapat dibatalkan karena pajaknya sudah masuk dalam dokumen setoran pajak "
                f"'{settled_line['kode']}' ({settled_line['category']} / {settled_line['status']}). "
                f"Batalkan (void) dokumen setoran pajak tersebut terlebih dahulu.",
            )

    periode = str(tanggal or "")[:7]
    if len(periode) == 7 and periode[4] == "-":
        if has_ppn:
            ppn_settled = c.execute(
                """
                SELECT kode, status
                FROM tax_settlement_header
                WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
                  AND UPPER(COALESCE(anchor_2, '')) = 'PPN'
                  AND branch_id = ?
                  AND periode = ?
                  AND UPPER(status) IN ('DRAFT', 'POSTED')
                LIMIT 1
                """,
                (branch_id, periode),
            ).fetchone()
            if ppn_settled:
                raise HTTPException(
                    409,
                    f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa PPN {periode} sudah memiliki "
                    f"dokumen setoran PPN aktif '{ppn_settled['kode']}' ({ppn_settled['status']}). "
                    f"Batalkan setoran PPN tersebut terlebih dahulu.",
                )

        if affects_umkm:
            regime = (get_setting(c, "tax_regime", "CORPORATE_NORMAL") or "CORPORATE_NORMAL").strip().upper()
            if regime == "UMKM_FINAL":
                umkm_settled = c.execute(
                    """
                    SELECT kode, status
                    FROM tax_settlement_header
                    WHERE UPPER(COALESCE(anchor_1, '')) = 'COMMERCIAL'
                      AND UPPER(COALESCE(anchor_2, '')) = 'UMKM_FINAL'
                      AND branch_id = ?
                      AND periode = ?
                      AND UPPER(status) IN ('DRAFT', 'POSTED')
                    LIMIT 1
                    """,
                    (branch_id, periode),
                ).fetchone()
                if umkm_settled:
                    raise HTTPException(
                        409,
                        f"Dokumen '{clean_doc or periode}' tidak dapat dibatalkan karena masa pajak {periode} sudah memiliki "
                        f"dokumen setoran PPh Final UMKM aktif '{umkm_settled['kode']}' ({umkm_settled['status']}). "
                        f"Batalkan setoran PPh Final UMKM tersebut terlebih dahulu.",
                    )
```

### E.5. `routes/direct_sales_api.py`: `DirectSaleLineBody`, `DirectSaleCreateBody`, & `create_direct_cash_sale` (baris 62–115, 240–414)

```python
class DirectSaleLineBody(BaseModel):
    inv_item_kode: Optional[str] = None
    coa_kode: Optional[str] = ""
    nominal: Decimal
    nominal_diskon: Decimal = Decimal(0)
    qty: Optional[float] = 1.0
    satuan: Optional[str] = ""
    taxes: List[str] = Field(default_factory=list)
    cost_center: Optional[str] = None
    keterangan: Optional[str] = ""

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v

    @field_validator('nominal', 'nominal_diskon', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v < 0:
            raise ValueError("Nominal tidak boleh negatif.")
        return v

    @field_validator('nominal_diskon', mode='after')
    @classmethod
    def prevent_discount_overflow(cls, v: Decimal, info):
        nom = info.data.get('nominal', Decimal(0))
        if v > nom:
            raise ValueError("Nominal diskon tidak boleh melebihi nominal baris item.")
        return v


class DirectSaleCreateBody(BaseModel):
    no_invoice: Optional[str] = ""
    tanggal: str
    customer_kode: Optional[str] = None
    payment_method_kode: str = "TUNAI"
    bank_account_kode: Optional[str] = None
    debet_coa_kode: Optional[str] = None
    location_kode: Optional[str] = ""
    cost_center: Optional[str] = None
    keterangan: Optional[str] = ""
    no_ref_eksternal: Optional[str] = ""
    lines: List[DirectSaleLineBody]

    @field_validator('cost_center', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        if v == '':
            return None
        return v
```

```python
@router.post("/sales/direct-cash")
def create_direct_cash_sale(
    b: DirectSaleCreateBody,
    idempotency_key: Optional[str] = Header(None),
    user: dict = Depends(get_current_user),
):
    """
    Mencatat dan memposting Penjualan Kas Langsung / Retail POS dalam 1 langkah atomik:
    - Zero Account Receivable (tidak menyentuh akun piutang usaha).
    - Memotong stok fisik dan membukukan valuasi persediaan Moving Weighted Average.
    - Menghasilkan jurnal seimbang tunggal: (Dr) Kas/Bank, (Cr) Pendapatan, (Cr) PPN, (Dr) HPP, (Cr) Persediaan.
    - Status faktur langsung 'LUNAS'.
    """
    if not b.lines:
        raise HTTPException(400, "Penjualan kas langsung harus memiliki minimal 1 baris item.")

    with db() as c:
        def _do_action():
            c.begin_write()
            branch_id = get_current_branch_id(c)
            actor = user.get("username", "system") if isinstance(user, dict) else "system"
            actor_id = str(user.get("id", actor)) if isinstance(user, dict) else actor

            # 1. Period Lock Check
            check_period_lock(c, b.tanggal)

            # 2. Resolve Customer & Akun Kas/Bank (Lokasi divalidasi setelah cek jenis item & inv_enabled)
            inv_enabled = is_inventory_enabled(c)
            cust_kode = _resolve_or_create_cash_customer(c, b.customer_kode, branch_id)
            cust = row(c.execute("SELECT * FROM customers WHERE kode = ?", (cust_kode,)).fetchone())
            cust_npwp = cust.get("npwp", "") if cust else ""

            debet_coa = _resolve_debet_account(c, b.payment_method_kode, b.bank_account_kode, b.debet_coa_kode)

            # 3. Cek Status PKP jika ada pajak
            status_pkp = str(get_setting(c, "status_pkp", "0") or "0").strip()

            # 4. Process Lines & Taxes
            prepared_lines = []
            total_before_tax = 0
            total_diskon_sen = 0
            total_ppn_sen = 0
            total_pb1_sen = 0
            total_pph_sen = 0
            has_physical_items = False

            for i, line in enumerate(b.lines):
                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon)
                net_sen = nom_sen - diskon_sen
                if nom_sen <= 0:
                    raise HTTPException(400, f"Baris ke-{i+1}: Nominal harus lebih besar dari 0.")

                item_data = None
                rev_coa = ""

                if line.inv_item_kode:
                    item_data = row(c.execute(
                        "SELECT kode, nama, category_kode, jenis, harga_beli_wa FROM inv_items WHERE kode=? AND is_active=1",
                        (line.inv_item_kode,)
                    ).fetchone())
                    if not item_data:
                        raise HTTPException(400, f"Item inventori '{line.inv_item_kode}' tidak ditemukan atau tidak aktif.")
                    
                    if str(item_data.get("jenis") or "FISIK").upper() in ("FISIK", "RAKITAN"):
                        has_physical_items = True
                        if not inv_enabled:
                            raise HTTPException(
                                400,
                                "Penjualan barang fisik memerlukan modul Inventori aktif (inv_enabled = 1). "
                                "Untuk transaksi non-gudang, gunakan item JASA atau item kustom non-stok.",
                            )
                        if (line.qty or 0) <= 0:
                            raise HTTPException(400, f"Baris ke-{i+1}: Kuantitas barang fisik harus lebih besar dari 0.")

                    rev_coa = resolve_inventory_item_coa(c, item_data["category_kode"], target="PENJUALAN")
                    if not rev_coa:
                        raise HTTPException(400, f"Kategori dari item '{line.inv_item_kode}' tidak memiliki COA Penjualan yang dikonfigurasi.")
                else:
                    rev_coa = (
                        line.coa_kode
                        or cust.get("default_coa_kode", "")
                        or get_setting(c, "akun_pendapatan_utama", "")
                    )
                    if not rev_coa:
                        raise HTTPException(400, f"Baris ke-{i+1} memerlukan Akun COA Pendapatan.")

                assert_leaf_coa(c, rev_coa, f"Akun Pendapatan baris ke-{i+1}")

                # Pajak komersial
                line_taxes = []
                line_tax_sen = 0
                for tax_id in line.taxes:
                    tax_rate_obj = get_commercial_tax_rate(c, tax_id, b.tanggal, context="SALES")
                    try:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get("jenis"))
                    except ValueError as exc:
                        raise HTTPException(400, str(exc)) from exc
                    t_sen = calc_commercial_tax(net_sen, tax_rate_obj["tarif_bp"])
                    if tax_nature == "PPN":
                        assert_pkp_effective_for_date(c, b.tanggal)
                        # Penjualan eceran POS (B2C) tidak memvalidasi NPWP pembeli (Faktur Pajak Digunggung)
                        total_ppn_sen += t_sen
                    elif tax_nature == "PB1":
                        total_pb1_sen += t_sen
                    else:
                        total_pph_sen += t_sen

                    line_taxes.append((tax_id, t_sen, tax_rate_obj))
                    line_tax_sen += t_sen

                total_before_tax += net_sen
                total_diskon_sen += diskon_sen
                prepared_lines.append({
                    "line": line,
                    "item_data": item_data,
                    "rev_coa": rev_coa,
                    "nom_sen": nom_sen,
                    "diskon_sen": diskon_sen,
                    "net_sen": net_sen,
                    "line_tax_sen": line_tax_sen,
                    "line_taxes": line_taxes,
                })

            total_tax_sen = total_ppn_sen + total_pb1_sen + total_pph_sen
            total_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
            if total_sen <= 0:
                raise HTTPException(400, "Total penerimaan penjualan harus lebih besar dari 0.")

            raw_loc = (b.location_kode or "").strip()
            if not inv_enabled:
                loc_kode = ""
            elif has_physical_items:
                loc_kode = _validate_explicit_location(c, raw_loc, branch_id)
            elif raw_loc:
                loc_kode = _validate_explicit_location(c, raw_loc, branch_id)
            else:
                loc_kode = ""

            # 5. Generate Nomor Faktur
            no_inv = b.no_invoice.strip() if b.no_invoice else ""
            if not no_inv:
                no_inv = generate_kode(c, "sales_invoice", transaction_date=b.tanggal)

            # 6. GL Journal Lines Sink
            jnl_lines: List[JournalLine] = []

            # 7. Inventory Out Flow (untuk barang FISIK/RAKITAN saat inv_enabled=True)
            if has_physical_items and inv_enabled:
                inv_lines_data = []
                for index, p_line in enumerate(prepared_lines, start=1):
                    item = p_line["item_data"]
                    if item and str(item.get("jenis") or "").upper() in ("FISIK", "RAKITAN"):
                        inv_lines_data.append({
                            "line_id": index,
                            "inv_item_kode": item["kode"],
                            "qty": p_line["line"].qty,
                            "lot_id": getattr(p_line["line"], "lot_id", None),
                            "cost_center": p_line["line"].cost_center or b.cost_center,
                            "header_cost_center": b.cost_center,
                        })

                if inv_lines_data:
                    execute_invoice_inventory_flow(
                        c,
                        direction='OUT',
                        invoice_kode=no_inv,
                        tanggal=b.tanggal,
                        location_kode=loc_kode,
                        lines_data=inv_lines_data,
                        actor=actor_id,
                        journal_lines=jnl_lines,
                        ref_prefix="POS",
                    )
```

---

## RUANG LINGKUP F — `routes/report_pdf_api.py`, `DirectSalesPage.jsx`, & `InventoryStocktakePage.jsx`

### F.1. `routes/report_pdf_api.py`: `_inventory_movement_context`, `_movement_voucher_response`, `preview_movement_voucher`, `_stocktake_worksheet_context`, `get_stocktake_worksheet_pdf`, `print_movement_voucher` (baris 1431–1657)

```python
def _inventory_movement_context(c, movement_kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    mov = row(c.execute(
        """SELECT m.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota, b.telp as branch_telp, b.hp as branch_hp
           FROM inv_movements m 
           JOIN branches b ON m.branch_id = b.branch_id
           WHERE m.kode = ? AND m.branch_id = ?""", (movement_kode, branch_id)
    ).fetchone())
    
    if not mov:
        raise HTTPException(404, "Data mutasi tidak ditemukan")
        
    branch_ctx = {
        "name": mov["branch_nama"],
        "address": "\n".join(value for value in (mov.get("branch_alamat"), mov.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (mov.get("branch_telp"), mov.get("branch_hp")) if value),
    }
    
    printable_rows = []
    
    lines = c.execute(
        """SELECT l.*, i.nama as item_nama, i.satuan
           FROM inv_movement_lines l
           JOIN inv_items i ON l.inv_item_kode = i.kode
           WHERE l.header_kode = ? AND l.branch_id = ?
           ORDER BY l.id""", (movement_kode, branch_id)
    ).fetchall()
    
    for l in lines:
        r = row(l)
        printable_rows.append({
            "kode_barang": r['inv_item_kode'],
            "nama_barang": r.get('item_nama') or "-",
            "lokasi": r.get('location_kode') or "-",
            "qty": r['qty'],
            "satuan": r.get('satuan') or "",
            "keterangan": r.get('keterangan') or "-"
        })

    is_out = mov.get('jenis') == 'OUT'
    
    return {
        "branch": branch_ctx,
        "document": {
            "type": "DELIVERY_NOTE" if is_out else "RECEIVING_NOTE",
            "title": "Surat Jalan (Mutasi Keluar)" if is_out else "Bukti Penerimaan Barang (Mutasi Masuk)",
            "subtitle": f"Ref: {mov.get('ref_dokumen') or '-'}",
            "number": mov['kode'],
            "date": mov['tgl_transaksi'][:10] if mov.get('tgl_transaksi') else get_current_date_str(),
            "status": mov.get('status') or 'POSTED',
            "metadata": [
                {"label": "Jenis Mutasi", "value": "KELUAR" if is_out else "MASUK"},
                {"label": "Keterangan", "value": mov.get('keterangan') or "-"},
            ],
        },
        "columns": [
            {"key": "kode_barang", "label": "Kode Barang", "width": "35mm"},
            {"key": "nama_barang", "label": "Nama Barang"},
            {"key": "lokasi", "label": "Lokasi", "width": "25mm"},
            {"key": "qty", "label": "Qty", "align": "right", "width": "20mm"},
            {"key": "satuan", "label": "Satuan", "width": "20mm"},
            {"key": "keterangan", "label": "Keterangan", "width": "40mm"},
        ],
        "rows": printable_rows,
        "totals": [],
        "notes": "Barang yang sudah dikirim/diterima telah diperiksa dan sesuai dengan dokumen ini.",
        "signatures": [
            {"role": "Disetujui Oleh", "name": ""},
            {"role": "Gudang / Pengirim", "name": generated_by or "System"},
            {"role": "Penerima", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

def _movement_voucher_response(rendered, audit, kode: str, disposition: str):
    import re
    safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "mutasi-barang"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{safe_kode}{rendered.extension}"',
        "X-Renderer-Version": rendered.renderer_version,
    }
    if audit:
        headers["X-Print-Copy-No"] = str(audit["copy_no"])
        headers["X-Print-Kind"] = audit["print_kind"]
    return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)

@router.get("/api/inventory/movements/{kode}/voucher-preview")
def preview_movement_voucher(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _inventory_movement_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            return _movement_voucher_response(rendered, None, kode, "inline")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

# ── LEMBAR KERJA STOCK OPNAME (Task 3.1) ──────────────────────────────────────

def _stocktake_worksheet_context(c, kode: str, generated_by: str = "") -> dict:
    branch_id = get_current_branch_id(c)
    st = row(c.execute(
        """SELECT s.*, b.nama as branch_nama, b.alamat as branch_alamat, b.kota as branch_kota, b.telp as branch_telp, b.hp as branch_hp,
                  l.nama as location_nama
           FROM inv_stocktakes s 
           JOIN branches b ON s.branch_id = b.branch_id
           LEFT JOIN inv_locations l ON s.location_kode = l.kode
           WHERE s.kode = ? AND s.branch_id = ?""", (kode, branch_id)
    ).fetchone())
    
    if not st:
        raise HTTPException(404, "Data stock opname tidak ditemukan")
        
    branch_ctx = {
        "name": st["branch_nama"],
        "address": "\n".join(value for value in (st.get("branch_alamat"), st.get("branch_kota")) if value),
        "contact": " / ".join(value for value in (st.get("branch_telp"), st.get("branch_hp")) if value),
    }
    
    printable_rows = []
    
    lines = c.execute(
        """SELECT l.*, i.nama as item_nama, i.satuan
           FROM inv_stocktake_lines l
           JOIN inv_items i ON l.inv_item_kode = i.kode
           WHERE l.header_kode = ? AND l.branch_id = ?
           ORDER BY l.id""", (kode, branch_id)
    ).fetchall()
    
    for l in lines:
        r = row(l)
        sys_qty = float(r['qty_sistem'])
        fisik_qty = float(r['qty_fisik'])
        diff = fisik_qty - sys_qty
        printable_rows.append({
            "kode_barang": r['inv_item_kode'],
            "nama_barang": r.get('item_nama') or "-",
            "satuan": r.get('satuan') or "",
            "location_kode": r.get('location_kode') or st.get('location_kode') or "-",
            "qty_sistem": sys_qty,
            "qty_fisik": fisik_qty,
            "selisih": diff,
            "keterangan": r.get('keterangan') or "-"
        })
        
    return {
        "branch": branch_ctx,
        "document": {
            "type": "STOCKTAKE_WORKSHEET",
            "title": "Lembar Kerja Stock Opname",
            "subtitle": f"Lokasi: {st.get('location_nama') or st.get('location_kode') or 'Semua Lokasi'}",
            "number": st['kode'],
            "date": st['tgl_stocktake'][:10] if st.get('tgl_stocktake') else get_current_date_str(),
            "status": st.get('status') or 'DRAFT',
            "metadata": [
                {"label": "Keterangan", "value": st.get('keterangan') or "-"},
                {"label": "Lokasi Fisik", "value": st.get('location_nama') or st.get('location_kode') or "-"},
            ],
        },
        "columns": [
            {"key": "kode_barang", "label": "Kode Barang", "width": "30mm"},
            {"key": "nama_barang", "label": "Nama Barang"},
            {"key": "satuan", "label": "Satuan", "width": "15mm"},
            {"key": "qty_sistem", "label": "Qty Sistem", "align": "right", "width": "20mm"},
            {"key": "qty_fisik", "label": "Qty Fisik", "align": "right", "width": "20mm"},
            {"key": "selisih", "label": "Selisih", "align": "right", "width": "15mm"},
            {"key": "keterangan", "label": "Keterangan", "width": "30mm"},
        ],
        "rows": printable_rows,
        "totals": [],
        "notes": "Gunakan lembar ini sebagai referensi perhitungan fisik di gudang.",
        "signatures": [
            {"role": "Disetujui Oleh", "name": ""},
            {"role": "Dibuat Oleh", "name": generated_by or "System"},
            {"role": "Pemeriksa Fisik", "name": ""},
        ],
        "generated_at": get_current_time_str(),
        "generated_by": generated_by,
    }

@router.get("/api/reports/pdf/inventory/stocktake/{kode}")
def get_stocktake_worksheet_pdf(kode: str, output_format: str = "PDF"):
    with db() as c:
        try:
            context = _stocktake_worksheet_context(c, kode, generated_by="PREVIEW")
            rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
            
            safe_kode = re.sub(r"[^A-Za-z0-9._-]+", "-", kode).strip("-") or "stocktake"
            headers = {
                "Content-Disposition": f'inline; filename="SO-{safe_kode}{rendered.extension}"',
                "X-Renderer-Version": rendered.renderer_version,
            }
            return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")

@router.post("/api/inventory/movements/{kode}/voucher-print")
def print_movement_voucher(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):
    from core.audit_service import render_and_record_document
    actor = user.get("username", "system")
    with db() as c:
        try:
            branch_id = get_current_branch_id(c)
            context = _inventory_movement_context(c, kode, generated_by=actor)
            rendered, audit = render_and_record_document(
                c,
                source_table="inv_movements",
                document_type="INV_MOVEMENT_VOUCHER",
                document_kode=kode,
                branch_id=branch_id,
                printed_by=actor,
                output_format=output_format,
                render_callback=lambda copy_no: render_business_document(
                    context, output_format=output_format, preview=False, copy_no=copy_no
                ),
            )
            return _movement_voucher_response(rendered, audit, kode, "inline")
        except HTTPException:
            raise
        except LookupError as e:
            raise HTTPException(404, str(e))
        except Exception as e:
            raise HTTPException(500, f"Error PDF: {str(e)}")
```

### F.2. `frontend-v2/src/pages/DirectSalesPage.jsx`

#### F.2.a. `loadMasterData`, `handleItemTap`, `handleAddCustomItem` (`DirectSalesPage.jsx`, baris 78–218)

```jsx
  const loadMasterData = useCallback(async () => {
    try {
      const settingsRes = await GET('/settings').catch(() => ({}));
      const invActive = String(settingsRes?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';

      const [custRes, bankRes, locRes, itemRes, taxRes, catRes] = await Promise.all([
        GET('/customers').catch(() => []),
        GET('/bank/accounts').catch(() => []),
        invActive ? GET('/inv/locations').catch(() => []) : Promise.resolve([]),
        GET('/inv/items').catch(() => []),
        GET('/sales/tax-rates').catch(() => []),
        GET('/inv/categories').catch(() => []),
      ]);

      const custList = Array.isArray(custRes) ? custRes : (custRes?.data || custRes?.customers || []);
      const bankList = Array.isArray(bankRes) ? bankRes : (bankRes?.data || []);
      const locList = Array.isArray(locRes) ? locRes : (locRes?.data || []);
      const itemList = Array.isArray(itemRes) ? itemRes : (itemRes?.data || itemRes?.items || []);
      const taxList = Array.isArray(taxRes) ? taxRes : (taxRes?.data || []);
      const catList = Array.isArray(catRes) ? catRes : (catRes?.data || []);

      setCustomers(custList);
      setBankAccounts(bankList);
      setLocations(locList);
      setInventoryItems(itemList);
      setTaxRates(taxList);
      setCategories(catList);
      setSettings(settingsRes || {});
    } catch (err) {
      console.error('Failed to load master data', err);
    }
  }, [appSettings?.inv_enabled]);

  // Load Sales History
  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listDirectSales({ limit: 50 });
      setHistoryList(res?.data || []);
    } catch (err) {
      toast(err?.message || 'Gagal memuat riwayat penjualan', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadMasterData();
  }, [loadMasterData]);

  useEffect(() => {
    if (activeTab === 'history') {
      loadHistory();
    }
  }, [activeTab, loadHistory]);

  // ── Touch Catalog Action: Tap Item to Add or Increment ──
  const handleItemTap = (item) => {
    const existingIndex = cartLines.findIndex((l) => l.inv_item_kode === item.kode);
    if (existingIndex >= 0) {
      const updated = [...cartLines];
      updated[existingIndex] = {
        ...updated[existingIndex],
        qty: (Number(updated[existingIndex].qty) || 0) + 1,
      };
      setCartLines(updated);
    } else {
      setCartLines([
        ...cartLines,
        {
          inv_item_kode: item.kode,
          item_nama: item.nama,
          item_jenis: item.jenis || 'FISIK',
          coa_kode: '',
          qty: 1,
          satuan: item.satuan || item.satuan_standar || 'Pcs',
          harga_satuan: item.harga_jual ? Number(item.harga_jual) : (item.harga_beli_wa ? Number(item.harga_beli_wa) : 0),
          nominal_diskon: 0,
          is_taxable: false,
          keterangan: item.nama,
        },
      ]);
    }
  };

  // ── Cart Stepper: + / - Qty ──
  const handleQtyChange = (index, delta) => {
    const updated = [...cartLines];
    const currentQty = Number(updated[index].qty) || 0;
    const newQty = currentQty + delta;
    if (newQty <= 0) {
      setCartLines(cartLines.filter((_, i) => i !== index));
    } else {
      updated[index] = { ...updated[index], qty: newQty };
      setCartLines(updated);
    }
  };

  const updateLine = (index, field, value) => {
    const updated = [...cartLines];
    updated[index] = { ...updated[index], [field]: value };
    setCartLines(updated);
  };

  const removeLine = (index) => {
    setCartLines(cartLines.filter((_, i) => i !== index));
  };

  const clearCart = () => {
    setCartLines([]);
    setBayarNominal(0);
  };

  // ── Add Custom Non-Inventory Item ──
  const handleAddCustomItem = () => {
    if (!customItemForm.nama.trim()) {
      toast('Nama item kustom wajib diisi.', 'warning');
      return;
    }
    if ((Number(customItemForm.harga) || 0) <= 0) {
      toast('Harga item kustom harus lebih dari 0.', 'warning');
      return;
    }
    setCartLines([
      ...cartLines,
      {
        inv_item_kode: null,
        item_nama: customItemForm.nama.trim(),
        coa_kode: '',
        qty: Number(customItemForm.qty) || 1,
        satuan: customItemForm.satuan || 'Pcs',
        harga_satuan: Number(customItemForm.harga) || 0,
        nominal_diskon: 0,
        is_taxable: !!customItemForm.is_taxable,
        keterangan: customItemForm.nama.trim(),
      },
    ]);
    setCustomItemForm({ nama: '', qty: 1, harga: 0, satuan: 'Pcs', is_taxable: false });
    setCustomItemModalOpen(false);
  };
```

#### F.2.b. `handleCheckout` (`DirectSalesPage.jsx`, baris 358–459)

```jsx
  const handleCheckout = async () => {
    if (cartLines.length === 0) {
      toast('Keranjang belanja masih kosong.', 'error');
      return;
    }

    const hasPhysicalInCart = cartLines.some(
      (l) => l.inv_item_kode && String(l.item_jenis || 'FISIK').toUpperCase() !== 'JASA'
    );
    if (!invEnabled && hasPhysicalInCart) {
      toast('Penjualan barang fisik membutuhkan modul Inventori aktif. Hapus barang fisik atau gunakan Jasa / Item Bebas.', 'error');
      return;
    }
    if (invEnabled && hasPhysicalInCart && !locationKode) {
      toast('Harap pilih Gudang / Lokasi Pengeluaran Stok terlebih dahulu.', 'error');
      return;
    }

    for (let i = 0; i < cartLines.length; i++) {
      const l = cartLines[i];
      if (!l.inv_item_kode && !l.coa_kode) {
        toast(`Baris ke-${i + 1}: Harap pilih barang/jasa.`, 'error');
        return;
      }
      if ((Number(l.qty) || 0) <= 0) {
        toast(`Baris ke-${i + 1}: Kuantitas harus lebih dari 0.`, 'error');
        return;
      }
      if ((Number(l.harga_satuan) || 0) <= 0) {
        toast(`Baris ke-${i + 1}: Harga satuan harus lebih dari 0.`, 'error');
        return;
      }
    }

    const hasTaxableLine = cartLines.some((l) => l.is_taxable);
    if (hasTaxableLine && !activePosTax) {
      toast('Tarif pajak penjualan (PPN/PB1) belum aktif atau COA utang pajak belum dikonfigurasi.', 'error');
      return;
    }

    if (hasTaxableLine && activeTaxJenis === 'PPN' && !isPkp) {
      toast('Perusahaan belum berstatus PKP. Nonaktifkan PPN sebelum menyimpan transaksi.', 'error');
      return;
    }

    if (hasTaxableLine && activeTaxJenis === 'PPN' && !isPkpDateValid) {
      toast(
        `Tanggal transaksi (${tanggal}) mendahului tanggal pengukuhan PKP (${settings.pkp_effective_date}). PPN tidak dapat dipungut.`,
        'error'
      );
      return;
    }

    if (paymentMethod === 'TRANSFER' && !bankAccountKode) {
      toast('Harap pilih Rekening Bank tujuan untuk pembayaran non-tunai.', 'error');
      return;
    }

    setSubmitting(true);
    try {
      const payloadLines = cartLines.map((l) => {
        const lineTotalGross = (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0);
        const lineTaxable = Boolean(l.is_taxable && activePosTax);
        return {
          inv_item_kode: l.inv_item_kode || null,
          coa_kode: l.coa_kode || '',
          qty: Number(l.qty) || 1,
          satuan: l.satuan || 'Pcs',
          nominal: lineTotalGross,
          nominal_diskon: Number(l.nominal_diskon) || 0,
          taxes: lineTaxable ? [activePosTax.kode] : [],
          keterangan: l.keterangan || l.item_nama || '',
        };
      });

      const body = {
        tanggal,
        customer_kode: customerKode || null,
        payment_method_kode: paymentMethod,
        bank_account_kode: paymentMethod === 'TRANSFER' ? bankAccountKode : null,
        location_kode: invEnabled ? (locationKode || null) : null,
        keterangan: keterangan || 'Penjualan Kasir / POS',
        no_ref_eksternal: noRefEksternal || '',
        lines: payloadLines,
      };

      const res = await createDirectSale(body);
      toast(res?.message || 'Transaksi kasir berhasil disimpan dan diposting!', 'success');

      // Reset form
      setCartLines([]);
      setBayarNominal(0);
      setNoRefEksternal('');
      setKeterangan('');
      setMobileView('catalog');
      setActiveTab('history');
    } catch (err) {
      toast(err?.message || 'Gagal menyimpan transaksi kasir.', 'error');
    } finally {
      setSubmitting(false);
    }
  };
```

#### F.2.c. Search Bar, Tombol Item Bebas, & Product Grid (`DirectSalesPage.jsx`, baris 677–786)

```jsx
                <button
                  type="button"
                  onClick={() => setCustomItemModalOpen(true)}
                  className="shrink-0 px-3 py-2 text-xs font-bold bg-[var(--color-bg)] hover:bg-[var(--color-border)]/50 border border-[var(--color-border)] text-[var(--color-text)] rounded-lg transition-colors flex items-center gap-1.5"
                  title="Tambah Item Bebas / Non-Inventori"
                >
                  <span className="text-sm font-bold text-emerald-600">＋</span>
                  <span className="hidden sm:inline">Item Bebas</span>
                </button>
              </div>

              {/* Category Pills (1-Tap Filter) */}
              {!invEnabled && (
                <div className="px-3 py-1.5 text-[11px] bg-amber-50 dark:bg-amber-950/30 border-b border-amber-200 dark:border-amber-800/60 text-amber-800 dark:text-amber-300 shrink-0">
                  Mode Gudang Nonaktif — hanya item <strong>Jasa</strong> &amp; <strong>Item Bebas</strong> yang tersedia di kasir.
                </div>
              )}
              <div className="p-2 border-b border-[var(--color-border)] overflow-x-auto flex items-center gap-1.5 shrink-0 no-scrollbar bg-[var(--color-bg)]/10">
                <button
                  type="button"
                  onClick={() => setSelectedCategory('')}
                  className={`px-3 py-1.5 text-xs font-bold rounded-lg shrink-0 transition-colors ${
                    selectedCategory === ''
                      ? 'bg-[var(--color-blue-light)] text-white shadow-xs'
                      : 'bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
                  }`}
                >
                  Semua ({catalogItems.length})
                </button>
                {categories.map((cat) => {
                  const count = catalogItems.filter((i) => i.category_kode === cat.kode).length;
                  if (!invEnabled && count === 0) return null;
                  const isSelected = selectedCategory === cat.kode;
                  return (
                    <button
                      key={cat.kode}
                      type="button"
                      onClick={() => setSelectedCategory(isSelected ? '' : cat.kode)}
                      className={`px-3 py-1.5 text-xs font-bold rounded-lg shrink-0 transition-colors ${
                        isSelected
                          ? 'bg-[var(--color-blue-light)] text-white shadow-xs'
                          : 'bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
                      }`}
                    >
                      {cat.nama} {count > 0 && `(${count})`}
                    </button>
                  );
                })}
              </div>

              {/* Product Grid (Touch-friendly Tiles) */}
              <div className="flex-1 min-h-0 overflow-y-auto p-3">
                {filteredItems.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center p-8 text-center text-[var(--color-text-muted)]">
                    <span className="text-4xl mb-2">☕</span>
                    <p className="text-sm font-semibold">Tidak ada produk ditemukan.</p>
                    <p className="text-xs mt-1">Coba kata kunci lain atau gunakan tombol "+ Item Bebas".</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-4 gap-2.5">
                    {filteredItems.map((item) => {
                      const inCart = cartLines.find((l) => l.inv_item_kode === item.kode);
                      const price = item.harga_jual ? Number(item.harga_jual) : (item.harga_beli_wa ? Number(item.harga_beli_wa) : 0);
                      return (
                        <div
                          key={item.kode}
                          onClick={() => handleItemTap(item)}
                          className={`group relative flex flex-col justify-between p-3 rounded-xl border text-left cursor-pointer select-none transition-all duration-150 active:scale-[0.97] hover:shadow-sm ${
                            inCart
                              ? 'bg-blue-50/70 dark:bg-blue-950/30 border-[var(--color-blue-light)] shadow-xs'
                              : 'bg-[var(--color-bg)] border-[var(--color-border)] hover:border-[var(--color-text-muted)]/50'
                          }`}
                        >
                          {/* In-Cart Badge */}
                          {inCart && (
                            <div className="absolute -top-1.5 -right-1.5 bg-emerald-600 text-white font-extrabold text-[11px] px-2 py-0.5 rounded-full shadow-sm">
                              {inCart.qty}×
                            </div>
                          )}

                          <div>
                            <div className="flex items-center justify-between gap-1 mb-1">
                              <span className="text-[10px] font-mono text-[var(--color-text-muted)] truncate">
                                {item.kode}
                              </span>
                              {invEnabled && item.stok_tersedia !== undefined && (
                                <span className={`text-[10px] font-semibold ${Number(item.stok_tersedia) <= 0 ? 'text-amber-500' : 'text-[var(--color-text-muted)]'}`}>
                                  Stok: {item.stok_tersedia}
                                </span>
                              )}
                            </div>
                            <h3 className="text-xs md:text-sm font-bold text-[var(--color-text)] line-clamp-2 leading-snug">
                              {item.nama}
                            </h3>
                          </div>

                          <div className="mt-2.5 pt-2 border-t border-[var(--color-border)]/50 flex items-center justify-between">
                            <span className="text-xs font-black text-emerald-600 dark:text-emerald-400">
                              {formatRp(price)}
                            </span>
                            <span className="text-[10px] text-[var(--color-text-muted)] uppercase">
                              {item.satuan || 'Pcs'}
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
```

#### F.2.d. Modal 4: Tambah Item Kustom / Non-Inventori (`DirectSalesPage.jsx`, baris 1500–1593)

```jsx
      {/* ── Modal 4: Tambah Item Kustom / Non-Inventori ── */}
      <Modal
        isOpen={customItemModalOpen}
        onClose={() => setCustomItemModalOpen(false)}
        title="Tambah Item Bebas / Jasa Kustom"
      >
        <div className="space-y-3 text-xs">
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
              Nama Barang / Jasa <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              value={customItemForm.nama}
              onChange={(e) => setCustomItemForm({ ...customItemForm, nama: e.target.value })}
              placeholder="Contoh: Ongkos Kirim / Jasa Giling Kopi"
              className={inputClass}
              autoFocus
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                Kuantitas (Qty)
              </label>
              <input
                type="number"
                min="1"
                value={customItemForm.qty}
                onChange={(e) =>
                  setCustomItemForm({
                    ...customItemForm,
                    qty: Math.max(1, Number(e.target.value) || 1),
                  })
                }
                className={inputClass}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
                Satuan
              </label>
              <input
                type="text"
                value={customItemForm.satuan}
                onChange={(e) => setCustomItemForm({ ...customItemForm, satuan: e.target.value })}
                placeholder="Pcs / Jam / Paket"
                className={inputClass}
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
              Harga Satuan (Rp) <span className="text-rose-500">*</span>
            </label>
            <CurrencyInput
              value={customItemForm.harga}
              onChange={(v) => setCustomItemForm({ ...customItemForm, harga: v })}
              placeholder="0"
              className={inputClass}
            />
          </div>
          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="custom-taxable"
              disabled={!activePosTax}
              checked={Boolean(activePosTax && customItemForm.is_taxable)}
              onChange={(e) => setCustomItemForm({ ...customItemForm, is_taxable: e.target.checked })}
              className={`rounded border-[var(--color-border)] text-[var(--color-blue-light)] focus:ring-0 ${
                !activePosTax ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
              }`}
            />
            <label
              htmlFor="custom-taxable"
              className={`text-xs font-medium ${
                !activePosTax ? 'text-[var(--color-text-muted)] cursor-not-allowed' : 'cursor-pointer'
              }`}
            >
              {activePosTax
                ? `Kenakan ${activeTaxShortLabel} (${activeTaxPersen}%)`
                : 'Pajak Penjualan belum tersedia (butuh PKP untuk PPN atau COA Utang PB1)'}
            </label>
          </div>
          <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
            <Button variant="secondary" onClick={() => setCustomItemModalOpen(false)}>
              Batal
            </Button>
            <Button variant="primary" onClick={handleAddCustomItem}>
              Tambah ke Pesanan
            </Button>
          </div>
        </div>
      </Modal>
```

### F.3. `frontend-v2/src/pages/InventoryStocktakePage.jsx`

#### F.3.a. Kolom Daftar Stock Opname (`InventoryStocktakePage.jsx`, baris 151–200)

```jsx
  const columns = [
    { key: 'tgl_stocktake', label: 'Tanggal', width: '110px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(v)}</span> },
    { key: 'kode', label: 'No Dokumen', width: '150px', render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-primary)]">{v || '—'}</span> },
    { key: 'location_kode', label: 'Lokasi', width: '150px', render: (v) => <span className="text-xs font-medium">{locMap[v]?.nama || v || '—'}</span> },
    { key: 'jumlah_item', label: 'Jumlah Item', width: '110px', render: (v) => <span className="font-mono-num text-[var(--color-muted)]">{v ?? '—'}</span> },
    {
      key: 'status', label: 'Status', width: '110px',
      render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider uppercase ${STATUS_COLORS[v] || STATUS_COLORS.DRAFT}`}>{v || 'DRAFT'}</span>,
    },
    { key: 'keterangan', label: 'Catatan', render: (v) => <span className="text-sm text-[var(--color-muted)]">{v || '—'}</span> },
    {
      key: '_actions', label: '', width: '260px',
      render: (_, row) => (
        <div className="flex gap-1 justify-end items-center w-full">
          <Button size="sm" variant="ghost" className="text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)] mr-1"
            onClick={async () => {
              try { await getStocktakeWorksheetPDF(row.kode); }
              catch (e) { toast(e?.message || 'Gagal cetak worksheet', 'error'); }
            }}
          >📄 Cetak</Button>
          {row.status !== 'VOID' && (
            <Button size="sm" variant="ghost" className="text-[var(--color-red)] hover:bg-[var(--color-red-light)] mr-1"
              onClick={() => { setVoidTarget(row); setVoidReason(''); }}
            >Batal</Button>
          )}
          {row.status === 'DRAFT' && (
            finalizing === row.kode ? (
              <Button size="sm" variant="ghost" loading={true} className="text-[var(--color-green)]">Finalisasi</Button>
            ) : confirmFinalize === row.kode ? (
              <div className="flex gap-1 items-center fade-in">
                <button
                  className="text-xs font-semibold text-[var(--color-green-dark)] bg-[var(--color-green-light)] hover:bg-[var(--color-green-light)] px-2 py-1.5 rounded transition-colors whitespace-nowrap"
                  onClick={() => handleFinalize(row)}
                >Ya, Finalisasi</button>
                <button
                  className="text-xs font-semibold text-[var(--color-muted)] hover:text-[var(--color-text)] px-2 py-1.5 rounded transition-colors"
                  onClick={() => setConfirmFinalize(null)}
                >Batal</button>
              </div>
            ) : (
              <Button size="sm" variant="secondary" onClick={() => setConfirmFinalize(row.kode)} 
                className="text-xs border-[var(--color-green-light)] text-[var(--color-green-dark)] hover:bg-[var(--color-green-light)] hover:text-[var(--color-green-dark)]">
                Finalisasi
              </Button>
            )
          )}
        </div>
      ),
    },
  ];
```

#### F.3.b. Tabel Input Stock Opname (`InventoryStocktakePage.jsx`, baris 260–347)

```jsx
          <div>
            <div className="flex items-center justify-between mb-2">
              <div>
                <span className="text-sm font-semibold text-[var(--color-text)]">Hasil Perhitungan Fisik Item</span>
                <span className="ml-2 text-[11px] font-medium text-[var(--color-primary)] bg-[var(--color-primary-light)] px-2 py-0.5 rounded">
                  Item JASA otomatis disaring • Kalkulasi selisih otomatis
                </span>
              </div>
              <Button size="sm" variant="secondary" onClick={addLine}>+ Tambah Baris</Button>
            </div>
            <div className="overflow-x-auto rounded border border-[var(--color-border)]">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item <span className="text-[var(--color-error)]">*</span></th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 130 }}>Stok Sistem</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 140 }}>Qty Fisik <span className="text-[var(--color-error)]">*</span></th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 130 }}>Selisih (+/-)</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Catatan Baris</th>
                    <th className="px-2 py-2 border-b border-[var(--color-border)]" style={{ width: 40 }}></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {form.lines.map((line, idx) => {
                    const selItem = items.find((i) => String(i.kode) === String(line.inv_item_kode));
                    const stokSistem = selItem ? parseFloat(selItem.stok_qty ?? 0) : 0;
                    const qtyFisikVal = line.qty_fisik !== '' ? parseFloat(line.qty_fisik) : null;
                    const selisih = qtyFisikVal !== null && !isNaN(qtyFisikVal) ? qtyFisikVal - stokSistem : null;
                    return (
                      <tr key={idx} className="hover:bg-[var(--color-bg)] transition-colors">
                        <td className="px-2 py-2">
                          <SearchableSelect 
                            value={line.inv_item_kode || ''}
                            onChange={(val) => setLine(idx, 'inv_item_kode', val)}
                            options={items
                              .filter(i => i.is_active !== 0 && i.jenis !== INV_JENIS.JASA)
                              .map(i => ({ value: String(i.kode), label: `${i.kode} - ${i.nama} (${i.stok_qty ?? 0} ${i.satuan || ''})` }))}
                            placeholder="-- Pilih Item Fisik --"
                          />
                        </td>
                        <td className="px-2 py-2 text-right font-mono-num text-[var(--color-muted)] text-xs">
                          {selItem ? (
                            <span title="⚠️ Nilai ini adalah total semua lokasi cabang, bukan stok khusus lokasi yang sedang dihitung.">
                              {selItem.stok_qty ?? '0'} <span className="text-[10px]">{selItem.satuan}</span>
                              <span className="ml-1 text-[9px] text-amber-500">*</span>
                            </span>
                          ) : '—'}
                        </td>
                        <td className="px-2 py-2 relative">
                          <CurrencyInput  min="0" step="any" className={`${inputBase} text-right font-mono-num pr-8`}
                            value={line.qty_fisik} placeholder="0"
                            onChange={(e) => setLine(idx, 'qty_fisik', e.target.value)} />
                          {selItem?.satuan && <span className="absolute right-4 top-1/2 -translate-y-1/2 text-[10px] text-[var(--color-muted)]">{selItem.satuan}</span>}
                        </td>
                        <td className="px-2 py-2 text-right font-mono-num text-xs">
                          {selisih !== null ? (
                            <span className={`inline-block px-1.5 py-0.5 rounded font-bold ${
                              selisih > 0 ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' :
                              selisih < 0 ? 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]' :
                              'bg-[var(--color-bg-alt)] text-[var(--color-muted)]'
                            }`}>
                              {selisih > 0 ? `+${selisih}` : selisih} {selItem?.satuan || ''}
                            </span>
                          ) : '—'}
                        </td>
                        <td className="px-2 py-2">
                          <input type="text" className={inputBase} placeholder="Alasan selisih..."
                            value={line.keterangan || ''}
                            onChange={(e) => setLine(idx, 'keterangan', e.target.value)} />
                        </td>
                        <td className="px-2 py-2 text-center">
                          {form.lines.length > 1 && (
                            <button className="text-[var(--color-red)] opacity-50 hover:opacity-100 hover:bg-[var(--color-red-light)] p-1.5 rounded-md transition-all" 
                              onClick={() => removeLine(idx)} title="Hapus baris">
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className="text-[10px] text-[var(--color-muted)] mt-2 italic font-medium">
              * Draft dapat diubah. Stok sistem akan disesuaikan secara fisik setelah dokumen di-Finalisasi. Selisih (+/-) dihitung langsung dan masuk ke jurnal penyesuaian.
            </p>
          </div>
```
