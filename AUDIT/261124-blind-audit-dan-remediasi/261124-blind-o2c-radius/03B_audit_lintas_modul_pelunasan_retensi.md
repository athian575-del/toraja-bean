# LAPORAN AUDIT TAHAP 5: BLIND DEBUG RADIUS AUDIT (STRICT READ-ONLY)
## FOKUS: AUDIT INTERAKSI LINTAS MODUL BAGIAN B — PELUNASAN PIUTANG KAS/BANK, PEMOTONGAN PPH PROPORSIONAL & PENCAIRAN RETENSI
**Target Dokumen:** `audit_reports/blind_o2c_radius/03B_audit_lintas_modul_pelunasan_retensi.md`  
**Siklus Domain:** Order-to-Cash (O2C) & Contractor Billing Settlement Radius  
**Mode Operasi:** Strict Read-Only (0 mutasi kode, 0 mutasi DB, 0 migrasi skema)  
**Database Production Target:** `dbx/coffee - REMBRANDT.db` (Akses eksklusif URI `mode=ro`)

---

## BAGIAN 1 — BUKTI INTEGRITAS AWAL (SHA256 DB PRODUCTION SEBELUM)

Pemeriksaan integritas hash SHA256 pada basis data biner produksi dilakukan sebelum audit dimulai untuk menjamin status *zero-mutation*:

- **File Path:** `dbx\coffee - REMBRANDT.db`
- **Metode Hash:** SHA256 (`powershell Get-FileHash -Algorithm SHA256`)
- **Timestamp Pemeriksaan Awal:** 2026-11-23T21:47:28+07:00
- **Hash SHA256 SEBELUM Audit:**
  ```text
  1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
  ```
- **Status Integritas:** **IDENTIK 100%** dengan baseline resmi proyek.

---

## BAGIAN 2 — BEDAH VERBATIM KODE LINTAS MODUL BACKEND

### 1. Perhitungan Sisa Piutang (*Outstanding*), Dualitas Target (`sales_invoices` vs `kwitansi`) & Anti-Double-Settlement

Sistem menangani dua entitas penagihan piutang usaha yang berbeda secara struktural:
1. Faktur Komersial Ritel/Barang (`sales_invoices`)
2. Kwitansi Termin Prestasi & Retensi Proyek (`kwitansi`)

#### A. Model Input `PaymentInAllocation` & `PaymentInBody` pada `routes/sales_api.py`
Model Pydantic menegakkan validasi eksklusif pada target piutang agar tidak terjadi kerancuan rujukan:

Kutipan verbatim `routes/sales_api.py` Baris 100–151:
```python
class PaymentInAllocation(BaseModel):
    invoice_kode: Optional[str] = None
    kwitansi_kode: Optional[str] = None
    nominal_alokasi: Decimal
    keterangan: str = ''
    potongan_pph: Optional[Decimal] = Decimal(0)
    pph_coa_kode: Optional[str] = None
    no_bukti_potong: Optional[str] = ""
    pph_jenis: Optional[str] = None
    # Nilai yang diizinkan:
    #   'PPH_FINAL'        — PPh Final Konstruksi (PP 9/2021). Dibukukan sebagai Beban Operasional (Laba Rugi).
    #   'PPH_23'           — PPh Pasal 23 (jasa/sewa non-konstruksi). Dibukukan sebagai Uang Muka Pajak (Aset Lancar).
    #   'PPH_FINAL_UMKM'   — PPh Final UMKM 0.5% (PP 55/2022).

    # [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
    # Izinkan pelunasan ke sales_invoices (invoice_kode) ATAU kwitansi proyek (kwitansi_kode) secara eksklusif.
    @model_validator(mode='after')
    def validate_exclusive_receivable_target(self):
        inv = (self.invoice_kode or '').strip()
        kwt = (self.kwitansi_kode or '').strip()
        if not inv and not kwt:
            raise ValueError("Alokasi wajib menunjuk tepat satu target: 'invoice_kode' atau 'kwitansi_kode'.")
        if inv and kwt:
            raise ValueError("Tidak boleh mengisi 'invoice_kode' dan 'kwitansi_kode' secara bersamaan pada satu baris alokasi.")
        self.invoice_kode = inv or None
        self.kwitansi_kode = kwt or None
        return self

    @field_validator('nominal_alokasi', mode='after')
    @classmethod
    def prevent_negative_money(cls, v: Decimal):
        if v <= 0:
            raise ValueError("Nominal alokasi harus lebih besar dari 0.")
        return v

    @field_validator('potongan_pph', mode='after')
    @classmethod
    def prevent_negative_pph(cls, v: Optional[Decimal]):
        if v is not None and v < 0:
            raise ValueError("Potongan PPh tidak boleh negatif.")
        return v or Decimal(0)

    @field_validator('pph_jenis', mode='after')
    @classmethod
    def validate_pph_jenis(cls, v: Optional[str]):
        if not v or not str(v).strip():
            return None
        allowed = {"PPH_FINAL", "PPH_23", "PPH_FINAL_UMKM", "UMKM_FINAL"}
        val = str(v).upper().strip()
        if val not in allowed:
            raise ValueError(f"pph_jenis harus salah satu dari: {', '.join(allowed)}. Diterima: '{v}'")
        return val
```

#### B. Logika Verifikasi Sisa Piutang `sales_invoices` via `core/journal_service.py`
Helper `verify_invoice_outstanding` mengunci baris faktur dan menghitung sisa tagihan:

Kutipan verbatim `core/journal_service.py` Baris 696–729:
```python
def verify_invoice_outstanding(c, invoice_table: str, line_table: str, fk_col: str, invoice_kode: str, alokasi_sen: int) -> int:
    """
    Memverifikasi saldo sisa tagihan/piutang dalam transaksi aktif untuk mencegah
    Overpayment / Negative Outstanding Balance (Sunken Flaw #1 & #5).
    [UPDATED - BUG-PUR-SLS-OVP-01]: Mengecualikan pembayaran berstatus 'VOID'.
    [CONTRACTOR BILLING NETTO AMORTIZATION]: Untuk kwitansi termin kontraktor (anchor_1='KWITANSI_TERMIN'),
    nilai tagihan total sudah berupa Netto (potongan DP sudah diamortisasi langsung ke GL).
    Baris alokasi DP (h.anchor_1 = 'DP') di subledger tidak boleh memotong saldo piutang untuk kedua kalinya.
    """
    c.lock_transaction_key(f"inv_lock_{invoice_kode}")
    cols = "kode, total, status, anchor_1" if invoice_table == "sales_invoices" else "kode, total, status"
    inv = c.execute(f"SELECT {cols} FROM {invoice_table} WHERE kode=?", (invoice_kode,)).fetchone()
    if not inv or inv['status'] == 'VOID':
        raise HTTPException(404, f"Invoice {invoice_kode} tidak ditemukan/void")
    header_table = line_table.replace('_lines', '_header')
    extra_filter = (
        "AND NOT ("
        "  COALESCE(l.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "  OR (COALESCE(h.anchor_1, '') = 'DP' "
        "      AND COALESCE(l.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")"
    ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
    paid_row = c.execute(
        f"SELECT COALESCE(SUM(l.nominal_alokasi),0) AS paid_amount "
        f"FROM {line_table} l "
        f"JOIN {header_table} h ON h.kode = l.header_kode "
        f"WHERE l.{fk_col}=? AND h.status <> 'VOID' {extra_filter}",
        (invoice_kode,)
    ).fetchone()
    paid = int(paid_row['paid_amount']) if paid_row else 0
    sisa = int(inv['total']) - paid
    if alokasi_sen > sisa:
        raise HTTPException(400, f"Alokasi ({from_sen(alokasi_sen)}) melebihi sisa outstanding invoice {invoice_kode} ({from_sen(sisa)}).")
    return sisa
```

#### C. Logika Verifikasi Sisa Piutang `kwitansi` via `routes/contractor_billing_api.py`
Helper `verify_kwitansi_outstanding` dan `_get_kwitansi_paid_map` melakukan penguncian atomik dan pengecualian baris amortisasi DP:

Kutipan verbatim `routes/contractor_billing_api.py` Baris 430–487:
```python
def _get_kwitansi_paid_map(
    c,
    branch_id: int,
    kw_kodes: Optional[List[str]] = None,
) -> Dict[str, int]:
    """Hitung total pelunasan aktif (kas/bank/settlement/PPh + KWITANSI_DP_APPLY) per kwitansi.

    Amortisasi DP awal penerbitan ('KWITANSI_DP_AMORTIZATION') dikecualikan agar tidak
    memotong piutang netto (`nominal_tagihan_sen`) untuk kedua kalinya.
    """
    # [PARKED DBV-88 — docs/PARKED_TASKS.md Task 11 Butir 10 (DDL-07 / T-02, T-35)]
    # Catatan Audit: Pada DBV-87, alokasi pembayaran kwitansi termin memakai payment_in_lines.link_01
    # dan penanda amortisasi DP memakai payment_in_lines.link_02 / keterangan. Promosi ke kolom
    # eksplisit (kwitansi_kode REFERENCES kwitansi(kode) & is_dp_amortization) beserta indeksnya
    # sudah tercatat di docs/PARKED_TASKS.md Task 11 (DBV-88) — JANGAN dilaporkan ulang sebagai temuan baru.
    base_where = [
        "ph.branch_id = ?",
        "UPPER(COALESCE(ph.status, '')) <> 'VOID'",
        "UPPER(COALESCE(ph.status, '')) <> 'DRAFT'",
        "pl.link_01 IS NOT NULL",
        "pl.link_01 <> ''",
        "NOT ("
        "    COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "    OR (COALESCE(ph.anchor_1, '') = 'DP' "
        "        AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")",
    ]
    if kw_kodes is not None:
        clean_kodes = [k for k in dict.fromkeys(kw_kodes) if k]
        if not clean_kodes:
            return {}
        out: Dict[str, int] = {}
        for chunk in iter_chunks(clean_kodes, 500):
            placeholders = ",".join("?" for _ in chunk)
            where_parts = base_where + [f"pl.link_01 IN ({placeholders})"]
            agg_rows = rows(c.execute(
                f"""SELECT pl.link_01 AS kw_kode, COALESCE(SUM(pl.nominal_alokasi), 0) AS paid_sen
                    FROM payment_in_lines pl
                    JOIN payment_in_header ph ON pl.header_kode = ph.kode
                    WHERE {" AND ".join(where_parts)}
                    GROUP BY pl.link_01""",
                (branch_id, *chunk),
            ).fetchall())
            for r in agg_rows:
                if r.get("kw_kode"):
                    out[r["kw_kode"]] = int(r["paid_sen"] or 0)
        return out

    agg_rows = rows(c.execute(
        f"""SELECT pl.link_01 AS kw_kode, COALESCE(SUM(pl.nominal_alokasi), 0) AS paid_sen
            FROM payment_in_lines pl
            JOIN payment_in_header ph ON pl.header_kode = ph.kode
            WHERE {" AND ".join(base_where)}
            GROUP BY pl.link_01""",
        (branch_id,),
    ).fetchall())
    return {r["kw_kode"]: int(r["paid_sen"] or 0) for r in agg_rows if r.get("kw_kode")}
```

Kutipan verbatim `routes/contractor_billing_api.py` Baris 500–542:
```python
def verify_kwitansi_outstanding(
    c,
    kw_kode: str,
    alloc_sen: int,
    branch_id: int,
) -> dict:
    """Validasi keabsahan & sisa piutang kwitansi proyek secara atomik (lock_transaction_key)."""
    c.lock_transaction_key(f"kwt_lock_{kw_kode}")
    kw = row(c.execute(
        "SELECT * FROM kwitansi WHERE kode = ?",
        (kw_kode,),
    ).fetchone())
    if not kw:
        raise HTTPException(404, f"Kwitansi proyek '{kw_kode}' tidak ditemukan.")
    if not int(kw.get("is_active") if kw.get("is_active") is not None else 1):
        raise HTTPException(400, f"Kwitansi '{kw_kode}' tidak aktif.")
    if int(kw.get("branch_id") or 0) != int(branch_id):
        raise HTTPException(400, f"Kwitansi '{kw_kode}' bukan milik cabang aktif.")
    if kw.get("tipe") not in _KWITANSI_RECEIVABLE_TYPES:
        raise HTTPException(
            400,
            f"Kwitansi '{kw_kode}' bertipe '{kw.get('tipe')}' tidak dapat dilunasi sebagai piutang.",
        )
    if (kw.get("status") or "").upper() != "POSTED":
        raise HTTPException(
            400,
            f"Kwitansi '{kw_kode}' berstatus '{kw.get('status')}' — hanya kwitansi berstatus POSTED yang dapat dilunasi.",
        )

    paid_sen = _get_kwitansi_paid_map(c, branch_id, [kw_kode]).get(kw_kode, 0)
    total_sen = int(kw.get("nominal_tagihan_sen") or 0)
    sisa_sen = max(0, total_sen - paid_sen)
    if alloc_sen > sisa_sen:
        raise HTTPException(
            400,
            f"Alokasi ({from_sen(alloc_sen)}) melebihi sisa piutang kwitansi {kw_kode} ({from_sen(sisa_sen)}).",
        )
    return {
        **kw,
        "total_paid_sen": paid_sen,
        "sisa_piutang_sen": sisa_sen,
    }
```

#### D. Penanganan Status Dokumen (`_update_sales_invoice_status` vs `_derive_kwitansi_payment_status`)
Pada `sales_invoices`, status dimutasi secara fisik di tabel:
Kutipan verbatim `routes/sales_api.py` Baris 261–298:
```python
def _update_sales_invoice_status(c, invoice_kode: str):
    inv = row(c.execute(
        "SELECT total, status, anchor_1 FROM sales_invoices WHERE kode=?", (invoice_kode,)
    ).fetchone())
    if not inv or inv['status'] == TransactionStatus.VOID.value:
        return
    # [CONTRACTOR BILLING NETTO AMORTIZATION]
    # For kwitansi termin (anchor_1='KWITANSI_TERMIN'), total is already Netto (DP already deducted at issuance).
    # Only the initial DP amortization row (marked by link_02='KWITANSI_DP_AMORTIZATION' or legacy keterangan)
    # is excluded. Subsequent DP allocations and bank/cash count as settlement payments.
    dp_filter = (
        "AND NOT ("
        "  COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
        "  OR (COALESCE(ph.anchor_1, '') = 'DP' "
        "      AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
        ")"
    ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
    paid = _scalar(c,
        f"SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_in_lines pl "
        f"JOIN payment_in_header ph ON pl.header_kode = ph.kode "
        f"WHERE pl.sales_invoice_kode=? AND ph.status <> 'VOID' {dp_filter}",
        (invoice_kode,)
    )
    if paid >= inv['total']:
        new_status = TransactionStatus.LUNAS.value
    elif paid > 0:
        new_status = TransactionStatus.PARTIAL.value
    else:
        new_status = (
            TransactionStatus.POSTED.value
            if inv.get('anchor_1') == 'KWITANSI_TERMIN'
            else TransactionStatus.OUTSTANDING.value
        )
    c.execute(
        "UPDATE sales_invoices SET status=? WHERE kode=?",
        (new_status, invoice_kode)
    )
```

Sedangkan pada tabel `kwitansi`, kolom `kwitansi.status` memiliki batasan fisik DDL:
`CHECK (status IN ('DRAFT', 'POSTED', 'VOID'))`.
Oleh sebab itu, `create_payment_in` **tidak** melakukan `UPDATE kwitansi SET status = 'LUNAS'` melainkan status pelunasannya diturunkan secara kalkulatif dinamis saat pembacaan:

Kutipan verbatim `routes/contractor_billing_api.py` Baris 489–497:
```python
def _derive_kwitansi_payment_status(doc_status: Optional[str], total_sen: int, paid_sen: int) -> str:
    """Turunkan status pelunasan dinamis tanpa mutasi CHECK constraint kwitansi.status."""
    if (doc_status or "").upper() != "POSTED":
        return "NONE"
    if total_sen <= 0 or paid_sen >= total_sen:
        return "LUNAS"
    if paid_sen > 0:
        return "PARTIAL"
    return "OUTSTANDING"
```

---

### 2. Pemotongan PPh Proporsional, Anti-Double-Withholding PPh & Uji Celah `sales_invoices.total_tax`

#### A. Guard Anti-Double-Withholding PPh pada `create_payment_in`
Pada `routes/sales_api.py`, sistem memasang guard pemblokiran PPh ganda:
1. Untuk `sales_invoices`: memeriksa apakah faktur sudah dikenai baris pajak berjenis `PPH` pada `sales_invoice_line_taxes`.
2. Untuk `kwitansi`: memeriksa apakah kwitansi sudah memiliki `potongan_pph_sen > 0` saat penerbitan.

Kutipan verbatim `routes/sales_api.py` Baris 1324–1339:
```python
        if clean_inv:
            # [T-07] Guard Double Withholding: Tolak potongan PPh kas jika faktur telah memotong PPh
            if potongan_sen > 0:
                has_invoice_pph = c.execute(
                    "SELECT 1 FROM sales_invoice_line_taxes silt "
                    "JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode "
                    "WHERE silt.invoice_kode = ? AND UPPER(tr.jenis) = 'PPH' LIMIT 1",
                    (clean_inv,)
                ).fetchone()
                if has_invoice_pph:
                    raise HTTPException(
                        400,
                        f"Faktur '{clean_inv}' sudah memotong PPh pada saat penerbitan faktur. "
                        "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
                    )
```

Dan untuk kwitansi:
Kutipan verbatim `routes/sales_api.py` Baris 1385–1392:
```python
            # Guard Anti-Double-Booking PPh: tolak PPh kas bila kwitansi sudah mencatat potongan_pph_sen
            if potongan_sen > 0 and int(kwitansi_meta[clean_kwt].get('potongan_pph_sen') or 0) > 0:
                raise HTTPException(
                    400,
                    f"Kwitansi '{clean_kwt}' sudah memiliki potongan PPh saat penerbitan. "
                    "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
                )
```

#### B. Perhitungan Proporsional DPP PPh & Pencatatan ke `tax_ledger_entries`
Kutipan verbatim `routes/sales_api.py` Baris 1560–1618:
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

#### C. Keseimbangan Jurnal & Rekonsiliasi Multitarget
Kutipan verbatim `routes/sales_api.py` Baris 1483–1514:
```python
    for line in b.lines:
        target_kode = (line.invoice_kode or '').strip() or (line.kwitansi_kode or '').strip()
        kwt_cc = kwitansi_meta.get(target_kode, {}).get("cost_center") if line.kwitansi_kode else None
        journal_lines.append(
            JournalLine(
                coa_kode=akun_piutang,
                kredit=line.nominal_alokasi,
                keterangan=f"Pelunasan {target_kode}",
                customer_kode=b.customer_kode,
                cost_center=kwt_cc,
            )
        )

    if sum_alokasi_sen != (nominal_total_sen + total_potongan_pph_sen):
        raise HTTPException(
            400,
            f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak seimbang dengan "
            f"nominal kas bayar ({from_sen(nominal_total_sen)}) + total potongan PPh ({from_sen(total_potongan_pph_sen)})"
        )

    jnl_kode = write_journal(c, JournalPayload(
        tanggal=b.tanggal,
        no_dokumen=pay_kode,
        modul=SystemModule.SALES_RECEIPT,
        keterangan=f"Payment In: {b.keterangan}",
        source_type='payment_in_header',
        source_kode=pay_kode,
        lines=journal_lines,
        mata_uang_kode=b.mata_uang_kode,
        kurs=b.kurs
    ))
```

#### D. Penulisan Kolom `payment_in_lines.link_01` dan `link_02`
Kutipan verbatim `routes/sales_api.py` Baris 1535–1556:
```python
    for idx, line in enumerate(b.lines, start=1):
        alokasi_sen = to_sen(line.nominal_alokasi)
        clean_inv = (line.invoice_kode or '').strip() or None
        clean_kwt = (line.kwitansi_kode or '').strip() or None
        potongan_sen = to_sen(line.potongan_pph or 0)
        link_02_val = None
        if potongan_sen > 0 or (line.no_bukti_potong or '').strip():
            raw_jenis = normalize_pph_jenis(line.pph_jenis)
            pph_jenis = raw_jenis
            resolved_line_coa = line_pph_target_coa.get(idx) or (line.pph_coa_kode or '').strip() or default_pph_final_coa
            link_02_val = json.dumps({
                "potongan_pph_sen": potongan_sen,
                "pph_coa_kode": resolved_line_coa,
                "no_bukti_potong": (line.no_bukti_potong or '').strip(),
                "pph_jenis": pph_jenis,
            })

        c.execute(
            "INSERT INTO payment_in_lines(header_kode, id, sales_invoice_kode, link_01, nominal_alokasi, keterangan, branch_id, link_02) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (pay_kode, idx, clean_inv, clean_kwt, alokasi_sen, line.keterangan, get_current_branch_id(c), link_02_val)
        )
```

---

### 3. Audit Penuh Pencairan / Klaim Retensi (`post_retention_claim` di `contractor_billing_api.py`)

Kutipan verbatim `routes/contractor_billing_api.py` Baris 2797–2858:
```python
@router.post("/api/sales/contractor-billings/{kode}/retention-claim")
def post_retention_claim(
    kode: str,
    body: RetentionClaimBody,
    user: dict = Depends(get_current_user),
):
    """
    Mencairkan saldo retensi atas kwitansi termin kontraktor yang telah POSTED pada tabel kwitansi.

    Jurnal GL (Zero-Sum):
      Dr  Piutang Usaha      = dpp_retensi + ppn_retensi
      Cr  Piutang Retensi    = dpp_retensi
      Cr  Utang PPN Keluaran = ppn_retensi  (jika ppn_enabled)
    """
    actor = user.get("username", "system") if isinstance(user, dict) else "system"

    with db() as c:
        c.lock_transaction_key(f"kwt_lock_{kode}")
        branch_id = get_current_branch_id(c)

        # 1. Guard: Dokumen sumber harus POSTED & merupakan kwitansi termin
        inv = row(c.execute(
            """SELECT kw.*, cc.anchor_1 as project_anchor, cc.kode as project_kode,
                      cust.npwp as customer_npwp
               FROM kwitansi kw
               LEFT JOIN cost_centers cc ON kw.cost_center = cc.kode
               LEFT JOIN customers cust ON kw.customer_kode = cust.kode
               WHERE kw.kode = ? AND kw.tipe IN ('TERMIN', 'LANGSUNG')""",
            (kode,),
        ).fetchone())

        if not inv:
            raise HTTPException(404, f"Kwitansi termin '{kode}' tidak ditemukan.")
        if int(inv.get("branch_id") or 0) != branch_id:
            raise HTTPException(403, f"Kwitansi termin '{kode}' bukan milik cabang aktif.")
        if (inv.get("status") or "").upper() not in ("POSTED", "OUTSTANDING", "PARTIAL"):
            raise HTTPException(
                400,
                f"Kwitansi '{kode}' berstatus '{inv.get('status')}'. "
                "Pencairan retensi hanya dapat dilakukan atas kwitansi yang sudah POSTED ke GL.",
            )

        # 2. Guard: Validasi nominal retensi & saldo retensi parsial tersisa
        if body.nominal_retensi_sen <= 0:
            raise HTTPException(400, "Nominal retensi harus lebih besar dari nol.")
        retensi_total_sen = int(inv.get("retensi_potongan_sen") or 0)
        if int(inv.get("retensi_enabled") or 0) != 1 or retensi_total_sen <= 0:
            raise HTTPException(400, "Termin sumber tidak memiliki potongan retensi yang dapat diklaim.")

        already_claimed_sen = _get_active_retention_claimed_sen(c, kode, branch_id)
        remaining_retention_sen = max(0, retensi_total_sen - already_claimed_sen)
        if remaining_retention_sen <= 0:
            raise HTTPException(
                409,
                f"Seluruh saldo retensi kwitansi '{kode}' sudah dicairkan.",
            )
        if int(body.nominal_retensi_sen) > remaining_retention_sen:
            raise HTTPException(
                400,
                f"Nominal klaim retensi ({from_sen(int(body.nominal_retensi_sen)):,.2f}) melebihi sisa saldo retensi "
                f"yang tersedia ({from_sen(remaining_retention_sen):,.2f}).",
            )
```

Perhitungan PPN Retensi, Resolusi COA, dan Kepatuhan Pajak Rekanan:
Kutipan verbatim `routes/contractor_billing_api.py` Baris 2859–2935:
```python
        # 3. Hitung Komponen Moneter (Integer Sen) & Validasi Tarif PPN per Tanggal
        dpp_sen = int(body.nominal_retensi_sen)
        if body.ppn_enabled:
            assert_pkp_effective_for_date(c, body.tanggal)
            resolved_tarif_bp = _resolve_company_ppn_tarif_bp(c, body.tanggal)
            if (
                body.ppn_tarif_bp is not None
                and int(body.ppn_tarif_bp) > 0
                and int(body.ppn_tarif_bp) != resolved_tarif_bp
            ):
                raise HTTPException(
                    400,
                    f"Tarif PPN yang dikirim ({int(body.ppn_tarif_bp)} bp) tidak sesuai dengan tarif PPN aktif "
                    f"pada tanggal {body.tanggal} ({resolved_tarif_bp} bp).",
                )
            ppn_tarif_bp = resolved_tarif_bp
            ppn_sen = calc_commercial_tax(dpp_sen, ppn_tarif_bp)
        else:
            ppn_tarif_bp = 0
            ppn_sen = 0
        total_tagihan_sen = dpp_sen + ppn_sen

        # 4. Resolve COA — semua wajib ada di settings
        ar_coa = require_setting(c, "akun_piutang", "Piutang Usaha")
        assert_leaf_coa(c, ar_coa, "Akun Piutang Usaha")

        retention_ar_coa = _resolve_retention_ar_coa(c)

        ppn_out_coa = None
        if ppn_sen > 0:
            assert_pkp_effective_for_date(c, body.tanggal)
            ppn_out_coa = require_setting(c, "akun_ppn_keluaran", "Utang PPN Keluaran")
            assert_leaf_coa(c, ppn_out_coa, "Akun Utang PPN Keluaran")

        # 5. Cek Period Lock
        check_period_lock(c, body.tanggal)

        # 6. Bangun Journal Lines (Zero-Sum: debit == kredit)
        ket_base = body.keterangan.strip() or f"Pencairan Retensi Termin {kode}"

        journal_lines = [
            # Dr Piutang Usaha = DPP Retensi + PPN
            JournalLine(
                coa_kode=ar_coa,
                debit=from_sen(total_tagihan_sen),
                keterangan=f"{ket_base} — Piutang",
                customer_kode=inv["customer_kode"],
            ),
            # Cr Piutang Retensi = DPP Retensi (kliring akun neraca)
            JournalLine(
                coa_kode=retention_ar_coa,
                kredit=from_sen(dpp_sen),
                keterangan=f"{ket_base} — Kliring Retensi",
                customer_kode=inv["customer_kode"],
            ),
        ]
        cust_row = row(c.execute("SELECT npwp FROM customers WHERE kode = ?", (inv["customer_kode"],)).fetchone())
        cust_npwp = (cust_row["npwp"] if cust_row and cust_row["npwp"] else "") or ""
        assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=(bool(body.ppn_enabled) or ppn_sen > 0))
        if ppn_sen > 0:
            journal_lines.append(
                JournalLine(
                    coa_kode=ppn_out_coa,
                    kredit=from_sen(ppn_sen),
                    keterangan=f"{ket_base} — PPN Keluaran",
                    customer_kode=inv["customer_kode"],
                )
            )

        # Invariant guard: total debit wajib = total kredit
        check_lines = [
            {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
            for l in journal_lines
        ]
        if not verify_journal_balance(check_lines):
            raise HTTPException(400, f"Jurnal pencairan retensi {kode} tidak seimbang.")
```

Penyisipan Dokumen Kwitansi Bertipe `'RETENSI'` dan Pembaruan Bendera Termin Induk:
Kutipan verbatim `routes/contractor_billing_api.py` Baris 2975–3032:
```python
        c.execute(
            """INSERT INTO kwitansi (
                kode, tanggal, customer_kode, cost_center, tipe, termin_ke,
                source_kwitansi_kode, no_ref_eksternal, keterangan,
                nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
                dp_mode, dp_potongan_persen, dp_potongan_sen,
                retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
                dpp_sen, ppn_enabled, tarif_bp, ppn_sen,
                nominal_tagihan_sen, nominal_cair_sen, status, journal_kode,
                posted_at, posted_by, branch_id, anchor_1, anchor_2, link_01, link_02, created_by
            ) VALUES (
                ?, ?, ?, ?, 'RETENSI', 1,
                ?, ?, ?,
                0, 0, 0,
                'NONE', 0, 0,
                0, 0, 0, 0,
                ?, ?, ?, ?,
                ?, ?, 'POSTED', ?,
                CURRENT_TIMESTAMP, ?, ?, 'KWITANSI_TERMIN', 'POSTED', ?, ?, ?
            )""",
            (
                retention_kode, body.tanggal, inv["customer_kode"], inv.get("cost_center"),
                kode, inv.get("no_ref_eksternal") or "", ket_base,
                dpp_sen, 1 if body.ppn_enabled else 0, ppn_tarif_bp if body.ppn_enabled else 0, ppn_sen,
                total_tagihan_sen, total_tagihan_sen, jnl_kode,
                actor, branch_id, kode, json.dumps(retention_snap), actor,
            ),
        )

        # 10. Rekam di Tax Ledger (PPN Keluaran atas Retensi)
        if ppn_sen > 0:
            record_tax_ledger_entry(c, {
                "no_dokumen": retention_kode,
                "modul_sumber": "contractor_billing_retention",
                "partner_kode": inv.get("customer_kode") or "",
                "npwp_saat_transaksi": cust_npwp,
                "dpp_sen": dpp_sen,
                "tarif_bps": ppn_tarif_bp,
                "tax_nominal_sen": ppn_sen,
                "tax_jenis_kode": "PPN",
                "branch_id": branch_id,
                "journal_kode": jnl_kode,
                "link_02": json.dumps({"source_invoice": kode}),
                "created_by": actor,
            })

        # 11. Tandai kwitansi termin sumber hanya jika sisa retensi menyentuh 0 (retensi parsial)
        new_claimed_sen = already_claimed_sen + dpp_sen
        new_remaining_sen = max(0, retensi_total_sen - new_claimed_sen)
        new_is_claimed = 1 if new_remaining_sen == 0 else 0
        c.execute(
            "UPDATE kwitansi SET is_retensi_claimed = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ? "
            "WHERE kode = ?",
            (new_is_claimed, actor, kode),
        )
        if c.rowcount != 1:
            raise HTTPException(409, f"Kwitansi sumber '{kode}' berubah secara konkuren.")
```

---

### 4. Mata Uang Asing (`mata_uang_kode`, `kurs`) & Agregasi `get_sales_summary`

#### A. Celah Valas Pass-Through pada `create_payment_in`
Pada model `PaymentInBody`, terdapat field `mata_uang_kode: str = 'IDR'` dan `kurs: str = '1.00'` (Baris 160–161).
Namun pada `_create_payment_in_core`:
- Nominal dibaca sebagai integer sen: `nominal_total_sen = to_sen(b.nominal_total)` (Baris 1229) tanpa perkalian kurs.
- Tidak terdapat guard fail-closed yang menolak mata uang non-IDR atau kurs non-1.00.
- String kurs dan kode valas langsung diteruskan ke `write_journal` dan `payment_in_header`, namun baris GL mendebit dan mengkredit nominal mentah tersebut seolah-olah bernilai IDR. Celah ini identik dengan temuan `ANOMALI-02B-01` pada faktur penjualan komersial.

#### B. Agregasi Penjualan Komersial & Kwitansi Proyek pada `get_sales_summary`
Kutipan verbatim `routes/sales_api.py` Baris 1868–1919:
```python
        data = rows(c.execute(
            f"SELECT "
            f"  si.customer_kode, "
            f"  cu.nama AS customer_nama, "
            f"  COUNT(si.kode) AS jumlah_invoice, "
            f"  COALESCE(SUM(si.total), 0) AS total_invoice_sen, "
            f"  COALESCE(SUM(paid_agg.paid), 0) AS total_paid_sen "
            f"FROM sales_invoices si "
            f"LEFT JOIN customers cu ON si.customer_kode=cu.kode "
            f"LEFT JOIN ( "
            f"    SELECT pl.sales_invoice_kode, SUM(pl.nominal_alokasi) AS paid "
            f"    FROM payment_in_lines pl "
            f"    JOIN payment_in_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
            f"    JOIN sales_invoices paid_si ON paid_si.kode=pl.sales_invoice_kode "
            f"    WHERE NOT (COALESCE(paid_si.anchor_1, '') = 'KWITANSI_TERMIN' AND ("
            f"        COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
            f"        OR (COALESCE(ph.anchor_1, '') = 'DP' "
            f"            AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
            f"    )) "
            f"    GROUP BY pl.sales_invoice_kode "
            f") paid_agg ON paid_agg.sales_invoice_kode=si.kode "
            f"WHERE {' AND '.join(wheres)} "
            f"GROUP BY si.customer_kode, cu.nama "
            f"ORDER BY cu.nama",
            tuple(params)
        ).fetchall())

        from routes.contractor_billing_api import (
            _KWITANSI_RECEIVABLE_TYPES,
            _derive_kwitansi_payment_status,
            _get_kwitansi_paid_map,
        )
        kw_wheres = [
            "kw.branch_id = ?",
            "COALESCE(kw.is_active, 1) = 1",
            "kw.status = 'POSTED'",
            f"kw.tipe IN ({','.join('?' for _ in _KWITANSI_RECEIVABLE_TYPES)})",
        ]
        kw_params: list = [branch_id, *_KWITANSI_RECEIVABLE_TYPES]
        if periode:
            kw_wheres.append("kw.tanggal LIKE ?")
            kw_params.append(f"{periode}%")

        kw_rows = rows(c.execute(
            f"SELECT kw.kode, kw.customer_kode, cu.nama AS customer_nama, kw.nominal_tagihan_sen, kw.status "
            f"FROM kwitansi kw "
            f"LEFT JOIN customers cu ON kw.customer_kode = cu.kode "
            f"WHERE {' AND '.join(kw_wheres)}",
            tuple(kw_params),
        ).fetchall())
        kw_paid_map = _get_kwitansi_paid_map(c, branch_id, [kr["kode"] for kr in kw_rows]) if kw_rows else {}
```

---

## BAGIAN 3 — BEDAH VERBATIM KODE FRONTEND

### 1. Paritas Logika Pelunasan Piutang pada `SalesPaymentsPage.jsx`

#### A. Penyaringan Tagihan Outstanding & Normalisasi Kwitansi
Kutipan verbatim `frontend-v2/src/pages/SalesPaymentsPage.jsx` Baris 94–119:
```javascript
        const seenSales = new Set();
        const normalizedSales = [];
        for (const inv of [...outArr, ...partArr]) {
          const key = String(inv.kode || inv.id);
          if (!key || seenSales.has(key)) continue;
          seenSales.add(key);
          normalizedSales.push({
            ...inv,
            doc_type: 'SALES_INVOICE',
            ui_key: `SALES_INVOICE:${key}`,
            doc_badge_label: 'Faktur Sales',
          });
        }
        const kwtArr = (Array.isArray(kwtBillings) ? kwtBillings : (kwtBillings?.data || []))
          .filter((kw) => kw.status === 'POSTED' && kw.tipe !== 'DP' && Number(kw.sisa_piutang_sen ?? 0) > 0)
          .map((kw) => ({
            ...kw,
            doc_type: 'KWITANSI',
            ui_key: `KWITANSI:${kw.kode}`,
            doc_badge_label: kw.tipe === 'RETENSI' ? 'Klaim Retensi' : 'Kwitansi Proyek',
            total: Number(kw.total ?? ((kw.total_sen || 0) / 100)),
            total_paid: Number(kw.total_paid ?? ((kw.total_paid_sen || 0) / 100)),
            sisa_piutang: Number(kw.sisa_piutang ?? ((kw.sisa_piutang_sen || 0) / 100)),
            status: kw.payment_status === 'PARTIAL' ? TX.PARTIAL : (kw.payment_status || 'BELUM_LUNAS'),
          }));
        setInvoices([...normalizedSales, ...kwtArr]);
```

#### B. Validasi Total Alokasi (Kas Netto + PPh) terhadap Sisa Piutang
Kutipan verbatim `frontend-v2/src/pages/SalesPaymentsPage.jsx` Baris 208–261:
```javascript
    const nom = parseFloat(form.nominal || 0);
    const potPph = parseFloat(form.potongan_pph || 0);
    const totalAlokasi = nom + potPph;
    if (isNaN(nom) || nom <= 0) {
      toast('Nominal penerimaan kas harus lebih besar dari 0', 'error'); return;
    }
    if (potPph < 0) {
      toast('Potongan PPh tidak boleh negatif', 'error'); return;
    }
    if (potPph > 0 && !form.pph_jenis) {
      toast('Pilih Jenis Pemotongan Pajak terlebih dahulu', 'error'); return;
    }
    setSaving(true);
    try {
      const selectedInv = invoices.find(inv => (inv.ui_key || String(inv.kode || inv.id)) === String(form.invoice_id) || String(inv.kode || inv.id) === String(form.invoice_id));
      if (!selectedInv) { toast('Dokumen tagihan tidak valid', 'error'); return; }
      const nomSen = Math.round(Number(nom || 0) * 100);
      const potPphSen = Math.round(Number(potPph || 0) * 100);
      const totalAlokasiSen = nomSen + potPphSen;
      const sisaPiutangSen = selectedInv.sisa_piutang_sen !== undefined
        ? Math.round(Number(selectedInv.sisa_piutang_sen || 0))
        : Math.round(Number(selectedInv.sisa_piutang || 0) * 100);
      if (selectedInv.sisa_piutang !== undefined && totalAlokasiSen > sisaPiutangSen) {
        toast(`Total alokasi (Kas + PPh: ${formatRp(totalAlokasiSen / 100)}) melebihi sisa piutang (${formatRp(selectedInv.sisa_piutang)})`, 'error');
        setSaving(false);
        return;
      }

      const isKwitansi = selectedInv.doc_type === 'KWITANSI';
      const linePayload = {
        ...(isKwitansi
          ? { kwitansi_kode: selectedInv.kode }
          : { invoice_kode: selectedInv.kode || selectedInv.no_invoice }),
        nominal_alokasi: totalAlokasi,
        potongan_pph: potPph,
        no_bukti_potong: form.no_bukti_potong || '',
        pph_jenis: potPph > 0 ? (form.pph_jenis || null) : null,
        keterangan: form.keterangan || (isKwitansi ? `Pelunasan kwitansi proyek ${selectedInv.kode}` : `Pelunasan piutang`),
      };

      await createSalesPayment({
        customer_kode: selectedInv.customer_kode,
        tanggal: form.tanggal,
        payment_method_kode: form.metode,
        bank_account_kode: isTransfer ? form.bank_account_kode : null,
        settlement_coa_kode: isSettlement
          ? form.settlement_coa_kode
          : (isCash && form.settlement_coa_kode ? form.settlement_coa_kode : null),
        nominal_total: nom,
        keterangan: form.keterangan || form.no_referensi || '',
        no_ref_eksternal: form.no_referensi || null,
        lines: [linePayload],
      });
```

### 2. Logika Modal Klaim Retensi pada `ContractorBillingPage.jsx`

#### A. Sinkronisasi Tanggal & Tarif PPN Server-Driven
Kutipan verbatim `frontend-v2/src/pages/ContractorBillingPage.jsx` Baris 272–293:
```javascript
  // Segarkan tarif PPN modal retensi mengikuti tanggal penagihan retensi dari sumber server
  useEffect(() => {
    const projKode = selectedRetentionItem?.project_kode;
    if (!retentionModalOpen || !projKode || !retentionTanggal) return;
    let cancelled = false;
    getProjectBillingContext(projKode, retentionTanggal)
      .then((data) => {
        if (cancelled) return;
        const resolvedBp =
          data?.company_tax?.company_ppn_tarif_bp ??
          data?.company_ppn_tarif_bp ??
          data?.company_tax?.resolved_ppn_tarif_bp ??
          null;
        setRetentionPpnTarifBp(resolvedBp);
      })
      .catch(() => {
        if (!cancelled) setRetentionPpnTarifBp(null);
      });
    return () => {
      cancelled = true;
    };
  }, [retentionModalOpen, selectedRetentionItem?.project_kode, retentionTanggal]);
```

#### B. Konfirmasi Klaim & Proteksi Batas Saldo Retensi
Kutipan verbatim `frontend-v2/src/pages/ContractorBillingPage.jsx` Baris 1080–1097:
```javascript
  const handleConfirmClaimRetention = async () => {
    if (!selectedRetentionItem) return;
    const retTotalSen = Number(selectedRetentionItem.retention_sen || 0);
    const retRemainingSen = selectedRetentionItem.retention_remaining_sen !== undefined
      ? Number(selectedRetentionItem.retention_remaining_sen)
      : (selectedRetentionItem.retention_claimed_at ? 0 : retTotalSen);
    const claimNominalSen = rpInputToSen(retentionNominalInput);
    if (claimNominalSen <= 0) {
      toast('Masukkan nominal klaim retensi yang sah (> Rp 0).', 'warning');
      return;
    }
    if (claimNominalSen > retRemainingSen) {
      toast(
        `Nominal klaim retensi (${formatRp(claimNominalSen / 100)}) melebihi sisa retensi tersedia (${formatRp(retRemainingSen / 100)}).`,
        'error'
      );
      return;
    }
```

---

## BAGIAN 4 — DAFTAR TEMUAN & ANALISIS RISIKO PELUNASAN & RETENSI

### A. CACAT / ANOMALI NYATA
1. **ANOMALI-03B-01: Valas Pass-Through Ambiguity pada `create_payment_in`**
   - **Lokasi Kode:** `routes/sales_api.py` Baris 160–161, Baris 1229, Baris 1511, Baris 1530.
   - **Deskripsi Masalah:** `PaymentInBody` menerima parameter `mata_uang_kode: str = 'IDR'` dan `kurs: str = '1.00'` tanpa validasi fail-closed jika kasir mengirim valas (misal `USD` dengan kurs `15,750`). Backend langsung mengonversi `nominal_total` ke integer sen (`to_sen(b.nominal_total)`) tanpa perkalian kurs, sehingga $1,000 USD dicatat sebagai 100,000 sen (Rp 1,000.00). Jurnal GL dan tabel `payment_in_header` menyimpan nilai moneter terdistorsi sebesar 15,750 kali lipat di bawah nilai riilnya.
   - **Dampak Finansial:** Kerugian pencatatan buku besar (understatement kas & piutang) bila transaksi valas diproses melalui API.

### B. RISIKO KONDISIONAL / EDGE CASE
1. **RISIKO-03B-01: Rounding Drift (±1 Sen) pada Multi-Stage Partial Settlement dengan Pemotongan PPh**
   - **Lokasi Kode:** `routes/sales_api.py` Baris 1589–1594.
   - **Deskripsi Masalah:** Rumus DPP pemotongan PPh `dpp_potongan_sen = int((Decimal(alokasi_sen) * Decimal(inv_dpp) / Decimal(inv_total)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))` dihitung secara independen per transaksi pelunasan tanpa memeriksa akumulasi DPP yang telah dicatat di `tax_ledger_entries` pada pelunasan sebelumnya. Pada pelunasan parsial bertahap 3 tahap atau lebih dengan nilai ganjil, pembulatan independen berpotensi menyisakan selisih drift sebesar ±1 sen dari DPP asli tagihan.
   - **Dampak Finansial:** Selisih nominal tidak material (±Rp 0.01) pada pelaporan subledger pajak.
2. **RISIKO-03B-02: Kebijakan Asimetris PPN Retensi terhadap Termin Induk**
   - **Lokasi Kode:** `routes/contractor_billing_api.py` Baris 2861–2878.
   - **Deskripsi Masalah:** Fungsi `post_retention_claim` tidak memvalidasi keselarasan parameter `body.ppn_enabled` dengan status PPN termin induk (`inv.ppn_enabled`). Secara teknis API mengizinkan pencairan retensi tanpa PPN atas termin induk yang ber-PPN, atau sebaliknya.
   - **Dampak Finansial:** Potensi sengketa faktur pajak jika staf operasional salah mencentang opsi PPN saat mengajukan klaim retensi.
3. **RISIKO-03B-03: Ketiadaan Mutasi Status Fisik pada Tabel `kwitansi`**
   - **Lokasi Kode:** `routes/sales_api.py` Baris 1557 vs `routes/contractor_billing_api.py` Baris 489–497.
   - **Deskripsi Masalah:** Saat `sales_invoices` dilunasi, fungsi `_update_sales_invoice_status` memutasi kolom `status` menjadi `PARTIAL` atau `LUNAS`. Pada tabel `kwitansi`, batasan CHECK constraint DDL `status IN ('DRAFT', 'POSTED', 'VOID')` mencegah mutasi status, sehingga status pelunasan kwitansi hanya dihitung secara komputasi runtime (`_derive_kwitansi_payment_status`). Query langsung pihak ketiga ke tabel `kwitansi` tanpa join ke `payment_in_lines` tidak dapat membedakan kwitansi yang sudah lunas atau belum.

### C. KONFIRMASI AMAN / SELARAS
1. **Pencegahan Double-Withholding PPh:**
   - Faktur komersial `sales_invoices` yang telah memotong PPh di hulu (`sales_invoice_line_taxes`) di-reject seketika oleh guard Baris 1326–1338 (`HTTP 400`).
   - Kwitansi proyek `kwitansi` yang sudah memotong PPh saat penerbitan di-reject seketika oleh guard Baris 1386–1391 (`HTTP 400`).
2. **Isolasi Amortisasi DP Termin:**
   - `_get_kwitansi_paid_map` mengecualikan baris `KWITANSI_DP_AMORTIZATION` sehingga DP yang telah memotong DPP termin di hulu tidak memotong saldo piutang netto untuk kedua kalinya.
   - Baris `KWITANSI_DP_APPLY` (alokasi DP tambahan pasca-terbit) dihitung secara sah mengurangi sisa piutang.
3. **Pencegahan Overpayment & Race Condition:**
   - `verify_invoice_outstanding` dan `verify_kwitansi_outstanding` menerapkan transaction locking (`lock_transaction_key`) dan validasi akumulasi intra-payload, memblokir pembayaran berlebih dan kondisi balapan (*race condition*) antar-kasir.
4. **Pencegahan Double-Counting Pendapatan & Plafon Proyek atas Klaim Retensi:**
   - Kwitansi klaim retensi diterbitkan dengan `tipe = 'RETENSI'`, `bruto_prestasi_sen = 0`, dan `progres_persen = 0`.
   - Modul `get_project_billing_context` memfilter `tipe IN ('TERMIN', 'LANGSUNG')`, sehingga pencairan retensi tidak menambah nilai bruto prestasi proyek atau melipatgandakan pengakuan progres fisik.
5. **Zero Hardcoded COA:**
   - Seluruh akun akuntansi (Kas, Bank, Piutang Usaha, Piutang Retensi, Utang PPN Keluaran, Beban PPh Final Konstruksi, Uang Muka PPh 23, Beban PPh UMKM) diselesaikan dinamis melalui `settings` sistem dengan validasi tipe akun daun (*assert leaf*) dan posisi neraca yang ketat.

---

## BAGIAN 5 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (5 SKENARIO KONKRET)

### Simulasi 3B-1: Pelunasan Parsial 2 Tahap Non-Bulat + PPh Final Konstruksi atas Kwitansi Termin Ber-Amortisasi DP

#### 1. Skenario & Input Angka Konkret
- **Termin Induk:**
  - Bruto Prestasi: Rp 50.000.000 (5.000.000.000 sen).
  - Amortisasi DP: Rp 10.000.000 (1.000.000.000 sen) via `KWITANSI_DP_AMORTIZATION`.
  - Potongan Retensi 5%: Rp 2.500.000 (250.000.000 sen).
  - DPP Netto Tagihan: Rp 37.500.000 (3.750.000.000 sen).
  - PPN 11%: Rp 4.125.000 (412.500.000 sen).
  - Nominal Tagihan Bersih (`nominal_tagihan_sen`): Rp 41.625.000 (4.162.500.000 sen).
  - `potongan_pph_sen` saat terbit: 0 (PPh dipotong klien saat pelunasan kas).
- **Pelunasan Tahap 1:**
  - Alokasi Bruto Piutang: Rp 25.000.000 (2.500.000.000 sen).
  - Tarif PPh Final Konstruksi: 2,65% (klien menyertakan bukti potong).
- **Pelunasan Tahap 2 (Pelunasan Akhir):**
  - Alokasi Bruto Piutang: Rp 16.625.000 (1.662.500.000 sen).
  - Tarif PPh Final Konstruksi: 2,65%.

#### 2. Ekspektasi PSAK & ERP Modern
1. Amortisasi DP awal (Rp 10.000.000) tidak boleh memotong piutang netto Rp 41.625.000 dua kali.
2. DPP PPh Tahap 1 proporsional: $25.000.000 \times \frac{37.500.000}{41.625.000} = \text{Rp } 22.522.522,52$ (2.252.252.252 sen).
3. PPh Tahap 1 (2,65%): Rp 596.846,85 (59.684.685 sen). Kas masuk netto: Rp 24.403.153,15 (2.440.315.315 sen).
4. DPP PPh Tahap 2 proporsional: $16.625.000 \times \frac{37.500.000}{41.625.000} = \text{Rp } 14.977.477,48$ (1.497.747.748 sen).
5. Akumulasi DPP diakui: $2.252.252.252 + 1.497.747.748 = 3.750.000.000\text{ sen}$ (Rp 37.500.000,00 persis).
6. Jurnal kedua tahap wajib seimbang nol (Zero-Sum).

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Tahap 1:**
  - `routes/sales_api.py` L1403 memanggil `verify_kwitansi_outstanding(c, kwt_kode, 2500000000, branch_id)`.
  - `routes/contractor_billing_api.py` L451–455 mengecualikan `KWITANSI_DP_AMORTIZATION`. `paid_sen` awal = 0. Sisa piutang = 4.162.500.000 sen. Alokasi 2.500.000.000 $\le$ 4.162.500.000 $\rightarrow$ Lolos.
  - L1589–1594 menghitung DPP: `(Decimal(2500000000) * Decimal(3750000000) / Decimal(4162500000)).quantize(Decimal("1"), ROUND_HALF_UP)` = 2.252.252.252 sen.
  - L1474–1481 menambahkan baris Dr Beban PPh Final Konstruksi (59.684.685 sen).
  - L1285 menambahkan Dr Kas/Bank (2.440.315.315 sen).
  - L1487 menambahkan Cr Piutang Usaha (2.500.000.000 sen).
  - Total Debet (2.500.000.000 sen) == Total Kredit (2.500.000.000 sen).
  - `_derive_kwitansi_payment_status` menghasilkan `PARTIAL`.
- **Tahap 2:**
  - `paid_sen` sebelumnya = 2.500.000.000 sen. Sisa piutang = 1.662.500.000 sen.
  - Alokasi 1.662.500.000 $\le$ 1.662.500.000 $\rightarrow$ Lolos.
  - DPP dihitung: `(Decimal(1662500000) * Decimal(3750000000) / Decimal(4162500000)).quantize(Decimal("1"), ROUND_HALF_UP)` = 1.497.747.748 sen.
  - Total DPP kedua tahap = 2.252.252.252 + 1.497.747.748 = 3.750.000.000 sen (Sempurna 100%).
  - Total terbayar = 4.162.500.000 sen. Sisa piutang = 0 sen.
  - `_derive_kwitansi_payment_status` menghasilkan `LUNAS`.

#### 4. Penilaian & Vonis
**Vonis: SELARAS.**  
Logika pemisahan amortisasi DP, perhitungan proporsionalitas DPP PPh, dan penyeimbangan GL bekerja dengan presisi sen tanpa cacat.

---

### Simulasi 3B-2: Uji Celah Double-Withholding PPh & `total_tax` pada Faktur Komersial `sales_invoices`

#### 1. Skenario & Input Angka Konkret
- **Faktur Komersial:**
  - DPP: Rp 10.000.000 (1.000.000.000 sen).
  - PPN 11%: Rp 1.100.000 (110.000.000 sen).
  - PPh 23 (2%): Rp 200.000 (20.000.000 sen).
  - Total Tagihan Bersih di Faktur: Rp 10.900.000 (1.090.000.000 sen).
  - Pajak PPh 23 sudah dipotong saat penerbitan faktur (`sales_invoice_line_taxes`).
- **Tindakan Kasir:**
  - Kasir membuka menu Penerimaan Penjualan, memilih faktur di atas, dan mencoba mengisi potongan PPh 23 lagi sebesar Rp 200.000 saat pencatatan pelunasan kas.

#### 2. Ekspektasi PSAK & ERP Modern
1. Sistem wajib memblokir upaya pemotongan PPh kedua kalinya (*anti-double-withholding*).
2. Jika tidak ada pemotongan ganda, alokasi pembayaran kas penuh Rp 10.900.000 harus melunasi faktur ke status `LUNAS`.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- Payload masuk ke `_create_payment_in_core`.
- Pada `routes/sales_api.py` Baris 1326–1338:
  ```python
  if clean_inv:
      # [T-07] Guard Double Withholding: Tolak potongan PPh kas jika faktur telah memotong PPh
      if potongan_sen > 0:
          has_invoice_pph = c.execute(
              "SELECT 1 FROM sales_invoice_line_taxes silt "
              "JOIN tax_rates tr ON tr.kode = silt.tax_rate_kode "
              "WHERE silt.invoice_kode = ? AND UPPER(tr.jenis) = 'PPH' LIMIT 1",
              (clean_inv,)
          ).fetchone()
          if has_invoice_pph:
              raise HTTPException(
                  400,
                  f"Faktur '{clean_inv}' sudah memotong PPh pada saat penerbitan faktur. "
                  "Pemotongan PPh ganda pada pelunasan pembayaran tidak diizinkan."
              )
  ```
- Eksekusi terhenti seketika dengan `HTTP 400`. Transaksi di-rollback tanpa mutasi GL.
- Saat kasir mengirim `potongan_pph = 0` dan `nominal_total = 10.900.000`:
  - `verify_invoice_outstanding` meloloskan alokasi 1.090.000.000 sen.
  - Jurnal GL: Dr Kas/Bank 10.900.000 / Cr Piutang Usaha 10.900.000.
  - Baris 1558 mengeksekusi `_update_sales_invoice_status(c, clean_inv)`.
  - Status `sales_invoices.status` dimutasi dari `OUTSTANDING` menjadi `LUNAS`.

#### 4. Penilaian & Vonis
**Vonis: SELARAS.**  
Guard anti-double-withholding PPh bekerja secara ketat (*fail-closed*) dan status faktur termutasi akurat.

---

### Simulasi 3B-3: Siklus Penuh Klaim Retensi -> Pelunasan Retensi + PPh -> Cek Anti-Double-Counting Pendapatan/Plafon

#### 1. Skenario & Input Angka Konkret
- **Termin Induk:**
  - Bruto Prestasi Proyek: Rp 50.000.000 (5.000.000.000 sen).
  - Potongan Retensi 5%: Rp 2.500.000 (250.000.000 sen).
  - PPN 11% Termin: Rp 5.225.000 (dpp = 47.500.000).
- **Klaim Retensi via `post_retention_claim`:**
  - Tanggal klaim: 2026-11-23 (masa pemeliharaan usai).
  - Tarif PPN aktif saat tanggal klaim: 12% (1200 bp).
  - Pokok Retensi (DPP): Rp 2.500.000 (250.000.000 sen).
  - PPN 12%: Rp 300.000 (30.000.000 sen).
  - Total Tagihan Retensi: Rp 2.800.000 (280.000.000 sen).
- **Percobaan Klaim Kedua:**
  - Mengajukan klaim kedua atas termin induk yang sama.
- **Pelunasan Kwitansi Retensi via `create_payment_in`:**
  - Alokasi: Rp 2.800.000 (280.000.000 sen).
  - Potongan PPh Final Konstruksi 2,65% atas pokok retensi: Rp 66.250 (6.625.000 sen).
  - Kas bersih masuk bank: Rp 2.733.750 (273.375.000 sen).

#### 2. Ekspektasi PSAK & ERP Modern
1. Klaim retensi mengkliring akun `Piutang Retensi` (Aset) ke `Piutang Usaha` (Aset) dan mengakui Utang PPN Keluaran. Saldo akun Piutang Retensi menjadi Rp 0.
2. Klaim retensi **dilarang keras** menambah pengakuan pendapatan proyek atau menambah persentase progres fisik di `get_project_billing_context`.
3. Upaya klaim retensi kedua kali wajib ditolak (*HTTP 409 Conflict*).
4. Pelunasan kas kwitansi retensi mencatat PPh Final Konstruksi atas DPP retensi (Rp 2.500.000) dan menuntaskan sisa tagihan menjadi 0.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Eksekusi `post_retention_claim`:**
  - `routes/contractor_billing_api.py` L2845–2857 memvalidasi `remaining_retention_sen = 250.000.000`.
  - L2863 `_resolve_company_ppn_tarif_bp` membaca tarif 1200 bp per tanggal klaim. `ppn_sen = 30.000.000`.
  - L2899–2926 membentuk jurnal GL:
    - Dr Piutang Usaha: Rp 2.800.000 (280.000.000 sen)
    - Cr Piutang Retensi Proyek: Rp 2.500.000 (250.000.000 sen)
    - Cr Utang PPN Keluaran: Rp 300.000 (30.000.000 sen)
  - L2975 menyisipkan dokumen kwitansi baru dengan `tipe = 'RETENSI'`, `bruto_prestasi_sen = 0`, `nilai_kontrak_sen = 0`, `progres_persen = 0`.
  - L3026 mengupdate `is_retensi_claimed = 1` pada termin sumber karena `new_remaining_sen == 0`.
- **Percobaan Klaim Kedua:**
  - L2845 `_get_active_retention_claimed_sen` menghasilkan 250.000.000 sen.
  - L2846 `remaining_retention_sen = max(0, 250000000 - 250000000) = 0`.
  - L2848–2851 menolak dengan `HTTP 409`: `"Seluruh saldo retensi kwitansi '...' sudah dicairkan."` $\rightarrow$ Sukses terblokir.
- **Pengecekan Double-Counting Context:**
  - `routes/contractor_billing_api.py` L1118–1119 hanya menghitung akumulasi prestasi dari `UPPER(COALESCE(tipe, '')) IN ('TERMIN', 'LANGSUNG')`.
  - Kwitansi `RETENSI` dikecualikan total dari penambahan prestasi bruto maupun progres fisik proyek.
- **Pelunasan Kwitansi Retensi:**
  - Kwitansi `RETENSI` diterima di `create_payment_in` melalui `_KWITANSI_RECEIVABLE_TYPES`.
  - `inv_total = 280.000.000 sen`, `inv_dpp = 250.000.000 sen`.
  - DPP PPh dihitung tepat 250.000.000 sen (Rp 2.500.000).
  - Jurnal GL: Dr Kas/Bank Rp 2.733.750 + Dr Beban PPh Final Rp 66.250 / Cr Piutang Usaha Rp 2.800.000.
  - Sisa piutang retensi kliring sempurna menjadi Rp 0.

#### 4. Penilaian & Vonis
**Vonis: SELARAS.**  
Alur kliring retensi garansi, pencegahan klaim ganda, penyesuaian tarif PPN dinamis, dan perlindungan anti-double-counting pendapatan beroperasi dengan integritas penuh.

---

### Simulasi 3B-4: Pelunasan Multi-Tagihan Campuran + Uji Overpayment + Uji Valas `kurs != 1.00`

#### 1. Skenario & Input Angka Konkret
- **Payload Campuran 3 Target:**
  - Baris 1: `invoice_kode = 'SI-001'`, nominal alokasi Rp 10.000.000 (sisa Rp 10.000.000).
  - Baris 2: `kwitansi_kode = 'KWT-TRM-001'`, nominal alokasi Rp 20.000.000 (sisa Rp 20.000.000).
  - Baris 3: `kwitansi_kode = 'KWT-RET-001'`, nominal alokasi Rp 5.000.000 (sisa Rp 5.000.000).
  - Total Kas Diterima (`nominal_total`): Rp 35.000.000.
- **Uji Overpayment (+Rp 1 / +100 sen):**
  - Baris 1 dikirim sebesar Rp 10.000.001.
- **Uji Valas:**
  - Payload dikirim dengan `mata_uang_kode = 'USD'`, `kurs = '15750'`, `nominal_total = 1000` (USD 1,000).

#### 2. Ekspektasi PSAK & ERP Modern
1. Pelunasan multi-tagihan campuran wajib divalidasi ke masing-masing subledger dan menghasilkan jurnal GL yang seimbang.
2. Alokasi melebihi sisa tagihan meskipun hanya Rp 1 wajib ditolak (*HTTP 400*).
3. Transaksi valas wajib dikonversi ke IDR ($1,000 \times 15.750 = \text{Rp } 15.750.000$) atau ditolak fail-closed jika sistem belum mendukung revaluasi selisih kurs otomatis.

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
- **Pelunasan Campuran Normal:**
  - `routes/sales_api.py` L1300–1301 mengelompokkan `intra_si_alloc` dan `intra_kwt_alloc`.
  - L1398–1403 memvalidasi outstanding masing-masing dokumen.
  - L1285 mendebit Kas/Bank Rp 35.000.000.
  - L1487 mengkredit Piutang Usaha: SI-001 (Rp 10.000.000) + KWT-TRM-001 (Rp 20.000.000) + KWT-RET-001 (Rp 5.000.000).
  - Debet == Kredit (Rp 35.000.000). Berhasil terposting.
- **Uji Overpayment (+Rp 1):**
  - Pada `core/journal_service.py` L727–728: `if alokasi_sen > sisa: raise HTTPException(400, ...)` mendeteksi $1.000.000.100 > 1.000.000.000$.
  - Ditolak seketika dengan `HTTP 400: Alokasi (Rp 10,000,001.00) melebihi sisa outstanding...`.
- **Uji Valas (`USD`, `kurs = 15750`):**
  - `routes/sales_api.py` L1229: `nominal_total_sen = to_sen(b.nominal_total)` menghasilkan 100.000 sen (Rp 1.000,00).
  - L1511–1512 mengirimkan valas dan kurs ke `write_journal`.
  - Jurnal GL mendebit Kas sebesar Rp 1.000 dan mengkredit Piutang sebesar Rp 1.000.
  - Nilai riil transaksi $1,000 USD (setara Rp 15.750.000) tidak pernah dikalikan kurs dan tidak ditolak.

#### 4. Penilaian & Vonis
**Vonis: ANOMALI / CACAT NYATA (pada aspek Valas).**  
Sistem meloloskan pelunasan multi-target dan memblokir overpayment dengan sempurna (`SELARAS`), namun meloloskan transaksi valas tanpa konversi kurs yang mendistorsi nilai pembukuan kas/piutang (`ANOMALI-03B-01`).

---

### Simulasi 3B-5: Fail-Closed Guard Lintas Modul: Kunci Periode, NPWP Klaim Retensi, Status `VOID` Dokumen Target, & Isolasi Cabang

#### 1. Skenario & Input Angka Konkret
Empat uji integritas struktural:
1. **Kunci Periode:** Mencatat pelunasan atau klaim retensi pada tanggal di periode akuntansi yang telah ditutup (`period_lock`).
2. **Kepatuhan Pajak NPWP:** Mengajukan klaim retensi ber-PPN atas pelanggan yang NPWP-nya kosong atau dummy.
3. **Dokumen Target Berstatus `VOID` / `DRAFT`:** Mencoba melunasi faktur atau kwitansi yang berstatus `VOID` atau masih `DRAFT`.
4. **Isolasi Cabang (*Multi-Branch Barrier*):** Kasir Cabang A mencoba melunasi faktur atau kwitansi milik Cabang B.

#### 2. Ekspektasi PSAK & ERP Modern
Seluruh skenario wajib ditolak secara mutlak (*Fail-Closed*) dengan kode status `HTTP 400` atau `HTTP 403` tanpa menyisakan efek samping (*side-effects*).

#### 3. Trace Baris-per-Baris Perilaku Aktual Kode (Verbatim)
1. **Kunci Periode:**
   - `create_payment_in`: `routes/sales_api.py` L1227 memanggil `check_period_lock(c, b.tanggal)`.
   - `post_retention_claim`: `routes/contractor_billing_api.py` L2894 memanggil `check_period_lock(c, body.tanggal)`.
   - Reaksi: Periode terkunci langsung memicu eksepsi `HTTP 400: Periode transaksi telah dikunci`.
2. **Kepatuhan Pajak NPWP:**
   - `post_retention_claim`: `routes/contractor_billing_api.py` L2917 memanggil `assert_partner_tax_compliance(c, 'customer', inv["customer_kode"], cust_npwp, force_required=(bool(body.ppn_enabled) or ppn_sen > 0))`.
   - Reaksi: Jika NPWP pelanggan tidak valid saat PPN aktif, sistem melempar `HTTP 400: Customer wajib memiliki NPWP/NIK valid`.
3. **Dokumen Target `VOID` / `DRAFT`:**
   - `create_payment_in`:
     - Untuk `sales_invoices`: Baris 1353–1354 memeriksa `if inv.get('status') == 'VOID': raise HTTPException(400)`.
     - Untuk `kwitansi`: Baris 1377–1378 memeriksa `if (kwt.get('status') or '').upper() != 'POSTED': raise HTTPException(400)`. Status `DRAFT` dan `VOID` ditolak seketika.
   - `post_retention_claim`: Baris 2831–2836 memeriksa `if (inv.get("status") or "").upper() not in ("POSTED", "OUTSTANDING", "PARTIAL"): raise HTTPException(400)`. Status `DRAFT` dan `VOID` ditolak seketika.
4. **Isolasi Cabang:**
   - `create_payment_in`:
     - Baris 1356: `if inv['branch_id'] != branch_id: raise HTTPException(400)`.
     - Baris 1379: `if int(kwt['branch_id']) != branch_id: raise HTTPException(400)`.
   - `post_retention_claim`:
     - Baris 2829: `if int(inv.get("branch_id") or 0) != branch_id: raise HTTPException(403)`.
   - Reaksi: Seluruh operasi lintas cabang terblokir dengan kode error yang tepat.

#### 4. Penilaian & Vonis
**Vonis: SELARAS.**  
Seluruh guardrail struktural (Period Lock, NPWP Compliance, Void/Draft Guard, Cross-Branch Barrier) berfungsi 100% fail-closed.

---

## BAGIAN 6 — BUKTI INTEGRITAS AKHIR (RAW VERBATIM TERMINAL OUTPUT)

Verifikasi eksekusi terminal Windows mentah membuktikan bahwa selama proses audit berlangsung tidak ada satupun mutasi pada berkas database biner produksi dan tidak ada mutasi kode selain pembuatan dokumen audit ini.

### 1. Hash SHA256 Basis Data Produksi SESUDAH Audit
```text
PS C:\Users\athia\Documents\00CEPLOK 1> powershell -Command "Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Select-Object -ExpandProperty Hash"
1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
```
- **Komparasi Integritas Hash:**
  - Hash SEBELUM : `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
  - Hash SESUDAH : `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
  - **Status:** **IDENTIK 100% (ZERO MUTATION CONFIRMED).**

### 2. Output Mentah `git status --short`
```text
PS C:\Users\athia\Documents\00CEPLOK 1> git status --short
?? audit_reports/blind_o2c_radius/03B_audit_lintas_modul_pelunasan_retensi.md
```
- **Status Workspace:** Bersih sempurna. Tidak ada skrip bantu sementara yang tertinggal dan tidak ada berkas produksi yang termutasi.
