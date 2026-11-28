# LAPORAN AUDIT TAHAP 3 — BLIND DEBUG RADIUS AUDIT (STRICT READ-ONLY)
## FOKUS: AUDIT HULU PILAR KOMERSIAL & PENJUALAN KAS LANGSUNG (FAKTUR PENJUALAN, MULTI-PAJAK, DISKON, HPP PERSEDIAAN & POS)
## ARSIP: `audit_reports/blind_o2c_radius/02B_audit_hulu_komersial_pos.md`

---

## BAGIAN 1 — BUKTI INTEGRITAS AWAL (SHA256 DB PRODUCTION SEBELUM)

Pemeriksaan hash SHA256 pada basis data produksi fisik `dbx\coffee - REMBRANDT.db` dilakukan sebelum audit dimulai untuk menjamin status 100% Read-Only tanpa mutasi data:

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
Status    : MATCH IDENTIK DENGAN BASELINE GOLDEN MASTER
```

---

## BAGIAN 2 — BEDAH VERBATIM KODE HULU BACKEND

Audit hulu backend mencakup `routes/sales_api.py`, `routes/direct_sales_api.py`, `core/inventory_valuation.py`, `core/tax_policy.py`, `core/money.py`, dan skema DDL di `migrations/runner.py`.

### 1. Model Pydantic & Presisi Moneter (`qty` REAL, Diskon & Multi-Pajak)

#### A. Model Input `SalesInvoiceLineBody` & `SalesInvoiceBody` (`routes/sales_api.py:41-98`)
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

#### B. Model Input POS `DirectSaleLineBody` & `DirectSaleCreateBody` (`routes/direct_sales_api.py:62-115`)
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

#### C. Kalkulasi DPP, Diskon, Multi-Pajak & Pembulatan Sen di `sales_api.py:654-694`
```python
                nom_sen = to_sen(line.nominal)
                diskon_sen = to_sen(line.nominal_diskon)
                net_sen = nom_sen - diskon_sen

                line_taxes = []
                line_tax_sen = 0

                for tax_id_val in line.taxes:
                    tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="SALES")
                    try:
                        tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                    except ValueError as exc:
                        raise HTTPException(400, str(exc)) from exc
                    t_sen = calc_commercial_tax(net_sen, tax_rate_obj['tarif_bp'])
                    if tax_nature == 'PPN':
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
```

Fungsi pembantu `calc_commercial_tax` memanggil `calc_tax_bp` di `core/money.py:99-106`:
```python
def calc_tax_bp(nominal_sen: int, tarif_bp: int) -> int:
    """
    Hitung pajak: nominal_sen * tarif_bp / 10000.
    Menggunakan Decimal dengan pembulatan ROUND_HALF_UP ke integer sen terdekat.
    """
    d_nom = Decimal(str(nominal_sen))
    d_bp  = Decimal(str(tarif_bp))
    return int((d_nom * d_bp / Decimal("10000")).quantize(_QUANTIZE, rounding=ROUND_HALF_UP))
```

**Temuan Analisis Poin 1:**
1. **Dasar Pengenaan Pajak (DPP):** Pajak dihitung atas `net_sen = nom_sen - diskon_sen` (nominal setelah diskon). Hal ini 100% selaras dengan UU PPN / Pasal 1 angka 17 UU HPP (Nilai Penggantian dikurangi potongan harga yang tercantum dalam Faktur Pajak).
2. **Pencegahan Diskon Ilegal:** Pydantic validator `prevent_negative_money` dan `prevent_discount_overflow` secara ketat memblokir nominal negatif ($< 0$) dan diskon yang melebihi nominal baris ($v > nom$).
3. **Penyelarasan Pajak Lintas Tabel:**
   - Pajak per baris disimpan di `sales_invoice_line_taxes` (`t_sen`).
   - Penjumlahan per jenis (`total_ppn_sen`, `total_pb1_sen`, `total_pph_sen`) masuk ke baris `JournalLine` kredit `akun_ppn_keluaran` / PB1 dan debit `akun_pph_dibayar_dimuka`.
   - Masing-masing entri baris pajak dicatat secara individu ke `tax_ledger_entries` melalui `record_tax_ledger_entry` (`sales_api.py:1050-1065`) dengan mencantumkan `link_02` berisi metadata `tax_rate_kode`, `coa_kode`, dan `tax_nature`.
   - Dengan pembulatan `ROUND_HALF_UP` di tingkat baris dan akumulasi presisi sen bulat, total kredit PPN di jurnal sama persis dengan jumlah di `tax_ledger_entries`.

---

### 2. Integritas Jurnal Ganda Penjualan + HPP Persediaan (`core/inventory_valuation.py`)

#### A. Eksekusi Atomik & Transaksi Database Tunggal
Di `sales_api.py:859-875` dan `direct_sales_api.py:403-414`, pemotongan persediaan didelegasikan ke `execute_invoice_inventory_flow` dengan mengoper `journal_lines=jnl_lines`:
```python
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
Di dalam fungsi ini (`core/inventory_valuation.py:1208-1336`), pemotongan saldo fisik (`inv_stock_balances`), pengurangan kuota lot (`inv_lots`), pengeluaran nilai perolehan (`issue_value`), dan pembuatan entri jurnal HPP (`Dr Beban HPP / Cr Persediaan Barang Dagang`) dijalankan di bawah **koneksi `c` yang sama** dalam satu transaksi database atomik:
```python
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
```

#### B. Perilaku Saat Stok Tidak Cukup atau HPP Rp 0 (Fail-Closed vs Silent Fallback)
Kutipan verbatim `core/inventory_valuation.py:1240-1255`:
```python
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
```
Sistem bersikap **100% Fail-Closed**:
1. Jika stok fisik kurang dari kuantitas yang diminta, sistem menolak transaksi dengan `HTTPException(400, "Stok tidak cukup...")`. Stok fisik tidak diizinkan minus.
2. Jika item berjenis `FISIK` tetapi memiliki nilai perolehan rata-rata (WA) Rp 0, sistem menolak transaksi dengan `HTTPException(400, "...memiliki Nilai Perolehan Rata-Rata (WA) Rp 0...")`. Sistem tidak membiarkan HPP 0 senyap yang melanggar PSAK 14.
3. Item berjenis `JASA` secara eksplisit dilewati (`if item.get("jenis") == 'JASA': continue`) sehingga tidak memotong stok fisik atau memicu jurnal HPP.

---

### 3. Keseimbangan Jurnal & Isolasi Jalur Penjualan Kas Langsung (`direct_sales_api.py`)

#### A. Konstruksi Jurnal Tunggal Atomik di `direct_sales_api.py:417-533`
```python
            # (DR) Kas / Bank
            jnl_lines.append(JournalLine(
                coa_kode=debet_coa,
                debit=from_sen(total_sen),
                keterangan=f"Penerimaan Penjualan Kas: {no_inv}",
                customer_kode=cust_kode,
                cost_center=b.cost_center
            ))

            # (CR) Pendapatan Penjualan per baris
            for p_line in prepared_lines:
                jnl_lines.append(JournalLine(
                    coa_kode=p_line["rev_coa"],
                    kredit=from_sen(p_line["net_sen"]),
                    keterangan=p_line["line"].keterangan or b.keterangan or f"Penjualan Kas: {no_inv}",
                    cost_center=p_line["line"].cost_center or b.cost_center,
                    customer_kode=cust_kode
                ))

            # (CR) PPN Keluaran
            if total_ppn_sen > 0:
                akun_ppn = require_setting(c, "akun_ppn_keluaran", "PPN Keluaran")
                assert_leaf_coa(c, akun_ppn, "Akun PPN Keluaran")
                jnl_lines.append(JournalLine(
                    coa_kode=akun_ppn,
                    kredit=from_sen(total_ppn_sen),
                    keterangan=f"PPN Keluaran: {no_inv}",
                    customer_kode=cust_kode,
                    cost_center=b.cost_center
                ))

            # (CR) Utang Pajak Daerah PB1
            if total_pb1_sen > 0:
                ...
                for pb1_coa_k, pb1_nom_sen in pb1_lines_by_coa.items():
                    jnl_lines.append(JournalLine(
                        coa_kode=pb1_coa_k,
                        kredit=from_sen(pb1_nom_sen),
                        keterangan=f"Pajak Daerah (PB1): {no_inv}",
                        customer_kode=cust_kode,
                        cost_center=b.cost_center
                    ))

            # (DR) PPh Pemotongan jika ada
            ...

            # Verifikasi Balance Journal (Debit == Kredit)
            check_lines = [
                {"debit": to_sen(l.debit), "kredit": to_sen(l.kredit)}
                for l in jnl_lines
            ]
            if not verify_journal_balance(check_lines):
                raise HTTPException(400, "Jurnal penjualan kas langsung tidak seimbang.")
```

#### B. Audit Hubungan Tabel & Proteksi Double-Counting di POS (`direct_sales_api.py:548-636`)
Di dalam `direct_sales_api.py`:
1. `sales_invoices` ditulis dengan `status = 'LUNAS'` dan `anchor_1 = 'DIRECT_CASH'`.
2. `payment_in_header` ditulis dengan `status = 'POSTED'` dan `anchor_1 = 'DIRECT_CASH'`.
3. `payment_in_lines` mencatat baris alokasi pelunasan langsung ke faktur tersebut.
4. **Isolasi GL:** Transaksi hanya menulis **1 jurnal GL (`jnl_kode`)**. `payment_in_header.journal_kode` diisi dengan `jnl_kode` yang sama (bukan membuat jurnal kedua).
5. Pada `routes/sales_api.py:328-437` (`get_invoices`), tagihan yang berstatus `'LUNAS'` dan `anchor_1 = 'DIRECT_CASH'` dikecualikan dari filter tagihan belum lunas (`OUTSTANDING` / `PARTIAL`), sehingga saldo piutang `sisa_piutang` adalah 0 dan tidak menciptakan piutang hantu.

---

### 4. Mata Uang Asing & Kurs (`mata_uang_kode`, `kurs`)

#### A. Penanganan Kurs di Backend `sales_api.py:740-753`
```python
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
```
#### B. Penanganan Kurs di `direct_sales_api.py:548-560`
```python
            c.execute(
                """INSERT INTO sales_invoices
                   (kode, tanggal, tanggal_jatuh, customer_kode, cost_center,
                    mata_uang_kode, kurs, total_before_tax, total_tax, total,
                    status, location_kode, keterangan, no_ref_eksternal,
                    journal_kode, created_by, branch_id, anchor_1)
                   VALUES (?, ?, ?, ?, ?, 'IDR', '1.00', ?, ?, ?, 'LUNAS', ?, ?, ?, ?, ?, ?, 'DIRECT_CASH')""",
                (
                    no_inv, b.tanggal, b.tanggal, cust_kode, b.cost_center,
                    total_before_tax, total_tax_sen, total_sen,
                    loc_kode, b.keterangan or "Penjualan Kas Langsung (POS)",
                    b.no_ref_eksternal or "", jnl_kode, actor, branch_id
                )
            )
```
**Temuan Analisis Poin 4 (Valas):**
- Pada `direct_sales_api.py`, mata uang di-hardcode ke `'IDR'` dan kurs `'1.00'` (aman dari distorsi valas).
- Pada `sales_api.py`, payload `b.mata_uang_kode` dan `b.kurs` diterima dan disimpan ke database `sales_invoices`, namun **seluruh angka `line.nominal`, jurnal GL (`jnl_lines`), dan `tax_ledger_entries` dihitung langsung dari angka input tanpa dikalikan `b.kurs`**.
- Jika pengguna mengirim `mata_uang_kode = 'USD'` dan `kurs = '15750'`, sistem backend tidak menolak (tidak *fail-closed*), melainkan mencatat nominal tersebut langsung sebagai Rupiah di GL.

---

### 5. Validasi Taksonomi COA, NPWP, Period Lock, Status Aktif & DDL Drift

#### A. Taksonomi Akun Piutang & Pendapatan (`sales_api.py:651-653, 886-902`)
```python
                # Validasi akun pendapatan aktif dan bertipe leaf
                assert_leaf_coa(c, line.coa_kode, f"Akun Pendapatan baris ke-{i+1}")
...
            akun_piutang = require_setting(c, 'akun_piutang', 'Piutang Usaha')
            assert_leaf_coa(c, akun_piutang, 'Akun Piutang (akun_piutang)')
            _ar_cat = c.execute(
                "SELECT cat.report_type, cat.normal_balance FROM coa c "
                "JOIN coa_categories cat ON cat.id = c.category_id WHERE c.kode = ?",
                (akun_piutang,)
            ).fetchone()
            if not _ar_cat or _ar_cat['report_type'] != 'BS' or _ar_cat['normal_balance'] != 'D':
                raise HTTPException(
                    400,
                    f"Akun Piutang '{akun_piutang}' harus merupakan akun Neraca (Aset) dengan saldo normal Debit."
                )
```
Akun piutang divalidasi `assert_leaf_coa` serta wajib Neraca (`report_type = 'BS'`) dan saldo normal Debit (`normal_balance = 'D'`). Hal ini mencegah kesalahan debit ke akun pendapatan/modal.

#### B. Period Lock & Kepatuhan Pajak Partner (`sales_api.py:573-596`)
```python
            current_branch = get_current_branch_id(c)
            inv_enabled = is_inventory_enabled(c)
            check_period_lock(c, b.tanggal)
            # Validasi customer
            cust = row(c.execute("SELECT kode, npwp, default_coa_kode, payment_term_kode FROM customers WHERE kode=? AND is_active=1", (b.customer_kode,)).fetchone())
            if not cust:
                raise HTTPException(400, f"Customer '{b.customer_kode}' tidak ditemukan atau tidak aktif")
            cust_npwp = cust.get('npwp', '')
            assert_partner_tax_compliance(c, 'customer', b.customer_kode, cust_npwp)
```
- `check_period_lock` memeriksa apakah tanggal transaksi berada di periode akuntansi yang telah ditutup/dikunci.
- `assert_partner_tax_compliance` memeriksa apakah NPWP pelanggan wajib ada jika setting `npwp_customer_required` aktif.

#### C. Isolasi Multi-Cabang (`branch_id`)
- Baik `sales_api.py` maupun `direct_sales_api.py` mengambil `branch_id = get_current_branch_id(c)`.
- Seluruh baris transaksi, jurnal, mutasi barang, dan audit log diinjeksi dengan `branch_id` cabang aktif.
- Pada `sales_api.py:1098-1104`, operasi VOID dilindungi guard isolasi cabang (`inv.get('branch_id') != current_branch` menghasilkan 403 Forbidden).

---

## BAGIAN 3 — BEDAH VERBATIM KODE HULU FRONTEND

Bedah kode antarmuka pada `frontend-v2/src/pages/SalesInvoicesPage.jsx` dan `frontend-v2/src/pages/DirectSalesPage.jsx`.

### 1. `SalesInvoicesPage.jsx`: Kalkulasi & Validasi Form (`lines 254-289, 353-368`)
```javascript
  const totalGross = form.lines.reduce((s, l) => s + (parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0)), 0);
  const totalDiskon = form.lines.reduce((s, l) => s + (parseFloat(l.nominal_diskon || 0)), 0);
  const subtotal = Math.max(0, totalGross - totalDiskon);

  const { totalPpn, totalPb1, totalPph } = useMemo(() => {
    let ppnSumSen = 0;
    let pb1SumSen = 0;
    let pphSumSen = 0;
    form.lines.forEach((l) => {
      if (!l.tax_rate_kode) return;
      const t = (taxRates || []).find((tr) => tr.kode === l.tax_rate_kode);
      if (!t) return;
      const lineNom = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
      const lineDiskon = parseFloat(l.nominal_diskon || 0);
      const lineNet = Math.max(0, lineNom - lineDiskon);
      const rateBp = Number(t.tarif_bp || 0);
      const taxSen = calcTaxBpSen(lineNet, rateBp);
      const jenis = String(t.jenis || '').toUpperCase();
      if (jenis === 'PPN') {
        ppnSumSen += taxSen;
      } else if (jenis === 'PB1') {
        pb1SumSen += taxSen;
      } else if (jenis === 'PPH') {
        pphSumSen += taxSen;
      }
    });
    return {
      totalPpn: ppnSumSen / 100,
      totalPb1: pb1SumSen / 100,
      totalPph: pphSumSen / 100,
    };
  }, [form.lines, taxRates]);

  const grandTotal = useMemo(() => {
    return Math.max(0, subtotal + totalPpn + totalPb1 - totalPph);
  }, [subtotal, totalPpn, totalPb1, totalPph]);
```
Payload submit:
```javascript
        lines: form.lines.map((l) => {
          const effectiveTaxRate = availableTaxRates.some((t) => t.kode === l.tax_rate_kode)
            ? l.tax_rate_kode
            : null;
          return {
            keterangan: l.deskripsi || '',
            nominal: parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0),
            nominal_diskon: parseFloat(l.nominal_diskon || 0),
            coa_kode: l.coa_kode || '',
            cost_center: form.cost_center || null,
            inv_item_kode: l.inv_item_kode || null,
            qty: parseFloat(l.jumlah || 0),
            satuan: l.satuan || '',
            taxes: effectiveTaxRate ? [effectiveTaxRate] : [],
          };
        }),
```

### 2. `DirectSalesPage.jsx`: Kalkulasi Kasir POS (`lines 281-303, 418-444`)
```javascript
  const subtotalBeforeDiscount = cartLines.reduce((acc, l) => {
    return acc + (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0);
  }, 0);

  const totalDiscount = cartLines.reduce((acc, l) => {
    return acc + (Number(l.nominal_diskon) || 0);
  }, 0);

  const totalAdditiveTax = activePosTax
    ? cartLines.reduce((acc, l) => {
        if (!l.is_taxable) return acc;
        const lineNet = Math.max(
          0,
          (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0) - (Number(l.nominal_diskon) || 0)
        );
        return acc + calcTaxBpSen(lineNet, activeTaxBp);
      }, 0) / 100
    : 0;

  const totalTagihan = Math.max(0, subtotalBeforeDiscount - totalDiscount + totalAdditiveTax);
  const kembalian = Math.max(0, Number(bayarNominal || 0) - totalTagihan);
  const kurangNominal = Math.max(0, totalTagihan - Number(bayarNominal || 0));
```

**Analisis Keselarasan Frontend vs Backend:**
1. **Helper `calcTaxBpSen`:** Kedua antarmuka menggunakan helper terpusat `calcTaxBpSen(net, bp)` di `frontend-v2/src/utils/format.js` yang menghitung pajak hingga satuan sen integer, lalu membaginya dengan 100 untuk display. Hal ini selaras 100% dengan `calc_tax_bp` di Python backend.
2. **Kuantitas Pecahan & Pembulatan:** Pada baris item, `nominal` yang dikirim ke backend adalah hasil perkalian `jumlah * harga_satuan`. Jika `qty` bernilai pecahan (misal `3.33`), nilai perkalian adalah floating number (misal `3.33 * 10000 = 33300.0`). Saat dikirim ke backend, `to_sen(line.nominal)` mengalikan dengan 100 dan mengkuantisasi dengan `ROUND_HALF_UP` sehingga tidak terjadi kebocoran desimal di database.

---

## BAGIAN 4 — DAFTAR TEMUAN & ANALISIS RISIKO HULU KOMERSIAL & POS

### A. CACAT / ANOMALI NYATA
1. **[ANOMALI-02B-01] Kerentanan Input Mata Uang Non-IDR Tanpa Konversi Kurs (Silent Currency Ignorance):**
   - **Lokasi:** `routes/sales_api.py:740-753`, `routes/sales_api.py:904-930`.
   - **Deskripsi:** Skema tabel `sales_invoices` menyimpan `mata_uang_kode` dan `kurs`. Model `SalesInvoiceBody` menerima kedua field ini. Namun, logika posting jurnal GL (`write_journal`) dan `sales_invoice_lines.nominal` membukukan angka `nominal` langsung sebagai Rupiah (IDR) tanpa mengalikan dengan nilai `kurs`.
   - **Dampak Finansial:** Bila pengguna atau integrasi API mengirim invoice sebesar $1,000 USD dengan kurs 15,750, GL membukukan piutang sebesar Rp 1.000 (bukan Rp 15.750.000). Sistem tidak menolak (*not fail-closed*).
   - **Tingkat Keparahan:** Medium (karena UI saat ini membatasi mata uang ke IDR, namun API layer terbuka).

### B. RISIKO KONDISIONAL / EDGE CASE
1. **[RISIKO-02B-01] Potensi Drift Nominal Baris Antara Frontend vs Backend Pada Qty Pecahan Berharga Ganjil:**
   - **Lokasi:** `frontend-v2/src/pages/SalesInvoicesPage.jsx:359` vs `routes/sales_api.py:654`.
   - **Deskripsi:** Frontend menghitung `nominal = parseFloat(l.jumlah) * parseFloat(l.harga_satuan)` dalam format float Javascript (`Number`), lalu mengirimnya ke backend. Jika kombinasi `qty` dan harga menghasilkan angka dengan residu desimal biner (misal `3.333333 * 15555 = 51850.00311...`), backend mengonversinya via `to_sen(line.nominal)`.
   - **Mitigasi:** `core/money.py:46` melakukan `(Decimal(str(value)) * 100).quantize(1, ROUND_HALF_UP)`, sehingga angka selalu jatuh ke integer sen terdekat. Namun, disarankan frontend melakukan pembulatan eksplisit pada field `nominal` sebelum transmisi payload.
2. **[RISIKO-02B-02] Penjualan Kasir POS Menggunakan Fallback Akun Kas Default Jika `bank_account_kode` Kosong:**
   - **Lokasi:** `routes/direct_sales_api.py:194-201`.
   - **Deskripsi:** Jika metode bayar `TUNAI` dipilih dan tidak ada akun debet spesifik di `payment_methods`, backend mengambil setting `akun_kas`. Jika setting ini kosong, transaksi gagal dengan 400.
   - **Status:** Aman & Terproteksi (Sistem menolak dengan pesan informatif dan tidak melakukan fallback ke akun sembarangan).

### C. KONFIRMASI AMAN / SELARAS
1. **[AMAN-02B-01] Integritas Atomik Jurnal Penjualan & Valuasi Persediaan (PSAK 14):**
   - Pengurangan stok fisik, pemotongan kuota lot, kalkulasi HPP Moving Average, dan jurnal GL (`Dr Piutang / Cr Penjualan` + `Dr HPP / Cr Persediaan`) tereksekusi 100% dalam satu transaksi database tunggal.
2. **[AMAN-02B-02] Penolakan Stok Kurang & Valuasi Nol (Strict Fail-Closed):**
   - Transaksi penjualan barang fisik langsung ditolak seketika (HTTP 400) jika stok fisik di gudang kurang atau jika nilai perolehan rata-rata bernilai Rp 0.
3. **[AMAN-02B-03] Isolasi Zero-AR Penjualan Kasir Retail (POS):**
   - `direct_sales_api.py` membukukan kas langsung mendebet Kas/Bank dan mengkredit Penjualan/PPN tanpa menyentuh akun piutang usaha (Zero-AR) dan tanpa menciptakan jurnal ganda di `payment_in_header`.

---

## BAGIAN 5 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (5 SKENARIO KONKRET)

### Simulasi 2B-1: Faktur Komersial Multi-Baris, `qty` Pecahan `REAL`, Diskon & Multi-Pajak
1. **Skenario & Input Angka Konkret:**
   - Pelanggan: `CUST-CORP-01` (Memiliki NPWP valid).
   - Baris 1: `qty = 3.33`, harga satuan = Rp 100.000, Diskon = Rp 33.000. Pajak: PPN 12% (`tarif_bp = 1200`).
   - Baris 2: `qty = 1.75`, harga satuan = Rp 200.000, Diskon = Rp 0. Pajak: PPN 12% (`tarif_bp = 1200`).
2. **Ekspektasi PSAK & UU PPN:**
   - Baris 1: Bruto = Rp 333.000 (33.300.000 sen). Diskon = Rp 33.000 (3.300.000 sen). DPP Netto = Rp 300.000 (30.000.000 sen).
     PPN Baris 1 = $30.000.000 \times 1200 / 10000 = 3.600.000\text{ sen}$ (Rp 36.000).
   - Baris 2: Bruto = Rp 350.000 (35.000.000 sen). Diskon = Rp 0. DPP Netto = Rp 350.000 (35.000.000 sen).
     PPN Baris 2 = $35.000.000 \times 1200 / 10000 = 4.200.000\text{ sen}$ (Rp 42.000).
   - Total DPP Netto = Rp 650.000 (65.000.000 sen).
   - Total PPN = Rp 78.000 (7.800.000 sen).
   - Grand Total Tagihan (Piutang) = Rp 728.000 (72.800.000 sen).
   - Jurnal GL:
     - (Dr) Piutang Usaha = Rp 728.000 (72.800.000 sen)
     - (Cr) Pendapatan Baris 1 = Rp 300.000 (30.000.000 sen)
     - (Cr) Pendapatan Baris 2 = Rp 350.000 (35.000.000 sen)
     - (Cr) Utang PPN Keluaran = Rp 78.000 (7.800.000 sen)
     - Saldo Jurnal: $\sum\text{Dr} (728.000) == \sum\text{Cr} (728.000)$ (Balance Nol).
3. **Trace Baris-per-Baris Perilaku Aktual Kode:**
   - Frontend `SalesInvoicesPage.jsx:266-270`: `lineNom` Baris 1 = `333000`, `lineDiskon` = `33000`, `lineNet` = `300000`. `calcTaxBpSen(300000, 1200)` menghasilkan `3600000 sen` (Rp 36.000).
   - Backend `sales_api.py:654-677`:
     - Baris 1: `nom_sen = 33300000`, `diskon_sen = 3300000`, `net_sen = 30000000`.
       `calc_commercial_tax(30000000, 1200)` $\rightarrow$ `3600000 sen`.
     - Baris 2: `nom_sen = 35000000`, `diskon_sen = 0`, `net_sen = 35000000`.
       `calc_commercial_tax(35000000, 1200)` $\rightarrow$ `4200000 sen`.
     - `total_before_tax = 65000000`, `total_ppn_sen = 7800000`, `total_sen = 72800000`.
   - `sales_invoice_line_taxes`: Baris 1 mencatat `3600000`, Baris 2 mencatat `4200000`.
   - `tax_ledger_entries`: Masing-masing baris mencatat `dpp_sen = 30000000` & `35000000` dengan pajak `3600000` & `4200000`.
   - `journal_lines`: Jurnal tercipta seimbang sempurna: Debit Piutang 72.800.000 sen, Kredit Pendapatan 30.000.000 sen & 35.000.000 sen, Kredit PPN Keluaran 7.800.000 sen.
4. **Vonis:** **SELARAS (PERFECT MATCH).**

---

### Simulasi 2B-2: Penjualan Barang Persediaan & HPP — Stok Cukup vs Stok Kurang
1. **Skenario & Input Angka Konkret:**
   - Item: `BRG-KOPI-01` (Jenis `FISIK`, WA Unit Cost = Rp 40.000 / 4.000.000 sen).
   - Kasus A: Stok di Gudang Utama = 10 Pcs. Penjualan `qty = 4 Pcs`.
   - Kasus B: Stok di Gudang Utama = 2 Pcs. Penjualan `qty = 5 Pcs`.
2. **Ekspektasi PSAK 14 & Tata Kelola ERP:**
   - Kasus A: Transaksi berhasil. Stok berkurang 4 Pcs (sisa 6 Pcs). Terbentuk dokumen pergerakan `inv_movements` jenis `OUT`. Jurnal HPP tercipta:
     - (Dr) Beban Pokok Pendapatan (HPP) = $4 \times \text{Rp } 40.000 = \text{Rp } 160.000$ (16.000.000 sen)
     - (Cr) Persediaan Barang Dagang = Rp 160.000 (16.000.000 sen)
   - Kasus B: Transaksi ditolak (*fail-closed*). Stok tidak boleh minus. Tidak ada jurnal atau mutasi persediaan yang terbentuk.
3. **Trace Baris-per-Baris Perilaku Aktual Kode:**
   - Kasus A:
     - `core/inventory_valuation.py:1240-1248`: `stok_lama_dec = 10`, `qty_out_dec = 4`. Validasi lolos.
     - `adjust_location_stock_balance`: Mengurangi `stok_qty` sebesar 4 di `inv_stock_balances`.
     - `issue_value`: Menghitung nilai keluar sebesar 16.000.000 sen dari `inv_valuation_balances`.
     - `inv_movements` dibuat dengan jenis `OUT`, `ref_dokumen = 'INV-[no_inv]'`.
     - `journal_lines` menambahkan Dr HPP 16.000.000 sen dan Cr Persediaan 16.000.000 sen. Transaksi commit utuh.
   - Kasus B:
     - `core/inventory_valuation.py:1245-1248`: `stok_lama_dec = 2`, `qty_out_dec = 5`.
     - Kondisi `stok_lama_dec < qty_out_dec` terpenuhi.
     - Kode mengeksekusi `raise HTTPException(400, "Stok tidak cukup untuk BRG-KOPI-01 di lokasi GUD-UTAMA. Tersedia: 2, Dibutuhkan: 5")`.
     - Transaksi dibatalkan (rollback), tidak ada baris yang tersimpan.
4. **Vonis:** **SELARAS (FAIL-CLOSED INTEGRITY TERPENUHI).**

---

### Simulasi 2B-3: Penjualan Kas Langsung / POS (`direct_sales_api.py`) dengan Item Persediaan + PPN
1. **Skenario & Input Angka Konkret:**
   - Transaksi kasir POS: Item `BRG-ROAST-01` (FISIK, WA Cost = Rp 50.000).
   - Qty = 2 Pcs, Harga Jual = Rp 80.000 / Pcs. Pajak = PPN 12% (`tarif_bp = 1200`). Metode = `TUNAI`.
2. **Ekspektasi Akuntansi & Pelaporan Kasir:**
   - DPP Netto = Rp 160.000 (16.000.000 sen).
   - PPN Keluaran = Rp 19.200 (1.920.000 sen).
   - Total Diterima Kasir = Rp 179.200 (17.920.000 sen).
   - HPP Persediaan = $2 \times \text{Rp } 50.000 = \text{Rp } 100.000$ (10.000.000 sen).
   - Konstruksi Jurnal Finansial Tunggal:
     - (Dr) Kas Toko / Kasir = Rp 179.200 (17.920.000 sen)
     - (Cr) Pendapatan Penjualan = Rp 160.000 (16.000.000 sen)
     - (Cr) Utang PPN Keluaran = Rp 19.200 (1.920.000 sen)
     - (Dr) Beban Pokok Pendapatan = Rp 100.000 (10.000.000 sen)
     - (Cr) Persediaan Barang Dagang = Rp 100.000 (10.000.000 sen)
     - Saldo Jurnal: $\sum\text{Dr} (279.200) == \sum\text{Cr} (279.200)$.
   - Bebas dari Saldo Piutang Usaha (Zero-AR).
3. **Trace Baris-per-Baris Perilaku Aktual Kode:**
   - `direct_sales_api.py:388-414`: Memanggil `execute_invoice_inventory_flow` dengan `direction='OUT'`, memotong stok 2 Pcs dan menambahkan Dr HPP / Cr Persediaan ke `jnl_lines`.
   - `direct_sales_api.py:417-446`: Menambahkan Dr Kas (`debet_coa`) 17.920.000 sen, Cr Pendapatan 16.000.000 sen, dan Cr PPN 1.920.000 sen.
   - `direct_sales_api.py:531`: `verify_journal_balance` memverifikasi balance seimbang.
   - `direct_sales_api.py:535`: `write_journal` memposting jurnal tunggal ke GL.
   - `direct_sales_api.py:548-562`: `sales_invoices` ditulis dengan `status = 'LUNAS'` dan `anchor_1 = 'DIRECT_CASH'`.
   - `direct_sales_api.py:616-636`: `payment_in_header` & `lines` mencatat tanda terima pembayaran yang mereferensikan `journal_kode` yang sama tanpa membuat jurnal duplikat.
4. **Vonis:** **SELARAS (ZERO-AR & ZERO-DOUBLE-COUNTING).**

---

### Simulasi 2B-4: Uji Mata Uang Non-IDR / Kurs != 1.00 & Input Batas Ekstrem
1. **Skenario & Input Angka Konkret:**
   - Kasus A (Valas): Payload invoice mengirim `mata_uang_kode = 'USD'`, `kurs = '15750'`, `nominal = 1000`.
   - Kasus B (Diskon $\ge$ Nominal): Payload mengirim `nominal = 100000`, `nominal_diskon = 150000`.
   - Kasus C (Faktur Kosong / Nominal 0): Payload mengirim `lines = []` atau `nominal = 0`.
2. **Ekspektasi PSAK & Sistem ERP:**
   - Kasus A: Jika valas didukung, GL harus membukukan dalam IDR ($1.000 \times 15.750 = \text{Rp } 15.750.000$). Jika tidak didukung, API wajib *fail-closed* menolak transaksi mata uang selain IDR.
   - Kasus B: Ditolak dengan validasi diskon tidak boleh melebihi nominal.
   - Kasus C: Ditolak dengan validasi minimal 1 baris item dan nominal $> 0$.
3. **Trace Baris-per-Baris Perilaku Aktual Kode:**
   - Kasus A:
     - `sales_api.py:82-83`: Model Pydantic menerima `mata_uang_kode: str = 'IDR'` dan `kurs: str = '1.00'`.
     - `sales_api.py:748`: Nilai `b.mata_uang_kode` dan `b.kurs` disimpan ke database `sales_invoices`.
     - Namun pada baris 904-930, angka `total_sen` langsung dibukukan ke jurnal GL tanpa dikalikan dengan kurs (`b.kurs`). Jurnal mencatat Dr Piutang Rp 1.000 dan Cr Pendapatan Rp 1.000. **Terjadi distorsi mata uang (Silent Currency Ignorance).**
   - Kasus B:
     - Pydantic validator `prevent_discount_overflow` di `sales_api.py:70-75` mendeteksi `v > nom` dan langsung melempar `ValueError("Nominal diskon tidak boleh melebihi nominal baris item.")`. Request ditolak dengan HTTP 422.
   - Kasus C:
     - `sales_api.py:565`: `if not b.lines: raise HTTPException(400, "Minimal 1 baris item")`.
     - `direct_sales_api.py:290`: `if nom_sen <= 0: raise HTTPException(400, f"Baris ke-{i+1}: Nominal harus lebih besar dari 0.")`.
4. **Vonis:**
   - Kasus A: **ANOMALI / CACAT (Input valas tidak dikonversi ke IDR dan tidak ditolak fail-closed).**
   - Kasus B & C: **SELARAS (Pencegahan boundary error bekerja sempurna).**

---

### Simulasi 2B-5: Fail-Closed Guard Lintas Pilar Komersial & POS
1. **Skenario & Input Angka Konkret:**
   - Kasus A: Transaksi dilakukan pada tanggal periode terkunci (`period_lock`).
   - Kasus B: Akun Piutang (`akun_piutang`) atau Kas (`akun_kas`) belum dikonfigurasi di `settings`.
   - Kasus C: Pelanggan berstatus non-aktif (`is_active = 0`).
   - Kasus D: Gudang yang dipilih bukan milik cabang aktif (`loc.branch_id != current_branch`).
2. **Ekspektasi ERP Modern & Governance:**
   - Seluruh kasus di atas wajib ditolak seketika (*fail-closed*) sebelum mutasi database atau jurnal terjadi.
3. **Trace Baris-per-Baris Perilaku Aktual Kode:**
   - Kasus A:
     - `sales_api.py:573` & `direct_sales_api.py:264`: `check_period_lock(c, b.tanggal)` melempar `HTTPException(400, "Periode akuntansi ... telah ditutup")`.
   - Kasus B:
     - `sales_api.py:886`: `require_setting(c, 'akun_piutang', 'Piutang Usaha')` melempar `HTTPException(400, "Pengaturan 'akun_piutang' belum dikonfigurasi.")`.
     - `direct_sales_api.py:197`: Melempar `HTTPException(400, "Akun Kas/Bank untuk metode pembayaran '...' belum dikonfigurasi.")`.
   - Kasus C:
     - `sales_api.py:575`: Query memeriksa `is_active = 1`. Jika `is_active = 0`, `cust` bernilai `None` dan kode melempar `HTTPException(400, "Customer '...' tidak ditemukan atau tidak aktif")`.
     - `direct_sales_api.py:130`: `if cust.get("is_active") == 0: raise HTTPException(400, "Customer '...' tidak aktif.")`.
   - Kasus D:
     - `sales_api.py:733` & `direct_sales_api.py:233`: `if int(loc.get("branch_id") or 0) != int(branch_id): raise HTTPException(400, "Lokasi persediaan '...' bukan milik cabang aktif.")`.
4. **Vonis:** **SELARAS (SEMUA GUARD FAIL-CLOSED BEKERJA KETAT).**

---

## BAGIAN 6 — BUKTI INTEGRITAS AKHIR (SHA256 DB PRODUCTION SESUDAH & STATUS WORKSPACE)

### 1. Verifikasi SHA256 Database Produksi Sesudah Audit
Verifikasi hash SHA256 pada `dbx\coffee - REMBRANDT.db` sesudah seluruh proses audit selesai dilakukan:

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
Status    : 100% IDENTIK DENGAN HASH AWAL (TIDAK ADA PERUBAHAN BIT PADA DATABASE)
```

### 2. Output Terminal Mentah Verbatim `git status --short`
```text
?? audit_reports/blind_o2c_radius/02B_audit_hulu_komersial_pos.md
```
*(Workspace 100% bersih; satu-satunya file baru yang tercipta adalah laporan audit ini).*
