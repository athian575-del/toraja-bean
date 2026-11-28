# SIGN OFF: Hardening Integritas Perhitungan & Aliran Data (`DBV-87` — Zero DDL Change: `H-01`, `H-02`, `H-03`, & `inventory_return_api.py`)

- **Tanggal:** `2026-11-21`
- **Lingkup Skema:** `DBV-87` / `RC29-v9` (`migrations/runner.py` dan database produksi `dbx\coffee - REMBRANDT.db` berstatus **ZERO-TOUCH**)
- **Dokumen Acuan:** `AUDIT/2611AUDIT/2026-11-21_SELF_BRIEF_HARDENING_ALIRAN_DATA_DBV87.md`, `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md` (`K-22`, `K-23`, `K-24`)
- **Berkas Uji Regresi:**
  - `tests/test_h01_inventory_decimal_parity.py` (`6` kasus)
  - `tests/test_h02_payroll_formula_and_journal_guard.py` (`4` kasus)
  - `tests/test_h03_period_close_subledger_recon.py` (`4` kasus)
  - **Hasil Uji Terakhir:** `py -m pytest tests/test_h01_inventory_decimal_parity.py tests/test_h02_payroll_formula_and_journal_guard.py tests/test_h03_period_close_subledger_recon.py -v` -> **`14 / 14` item `PASSED` (`[100%]`)**.

---

## 1. Alasan & Latar Belakang

Sebelum perbaikan ini dilakukan pada skema aktif `DBV-87` (`Zero DDL Change`), terdapat tiga kelompok celah integritas perhitungan dan aliran data lintas modul:

1. **`H-01` — Asimetri Float IEEE 754 (`REAL`) vs `Decimal` pada Persediaan & Retur Material Proyek (`core/inventory_valuation.py`, `routes/inventory_api.py`, `routes/inventory_return_api.py`):**
   - Lapisan valuasi (`inv_valuation_balances`) menghitung kuantitas dengan `Decimal`, sedangkan mutasi saldo lokasi (`inv_stock_balances.stok_qty`) dan kuota lot (`inv_lots.qty_sisa`) dieksekusi dengan aritmetika SQLite `REAL` (`stok_qty = stok_qty +/- ?` dan guard `AND stok_qty >= ?`) serta perkalian/perbandingan `float` di `routes/inventory_return_api.py`.
   - Urutan transaksi pecahan (misalnya masuk `1.2`, keluar `0.4`, keluar `0.8`) meninggalkan residu float `0.7999999999999999` sehingga pengeluaran sisa stok terakhir ditolak (`400`/`409`) atau memicu selisih palsu `1e-16` di `reconcile_valuation_balances`.
2. **`H-02` — Duplikasi Formula Take-Home Pay, Hilangnya `pph21_refund_sen` di Draft Payroll, & Ketiadaan Guard Paritas Post-Posting (`payroll/services/*`):**
   - Rumus SQL `nominal_hak` ditulis terpisah di tiga tempat pada `payroll/services/payroll_payment_service.py` sementara perhitungan kredit Hutang Gaji/Upah GL berasal dari `cash_out_sen` pada layanan akrual (`gaji_service.py`, `upah_service.py`, `gaji_mingguan_service.py`).
   - Pada `gaji_service.py` dan `upah_service.py`, `UPDATE ... SET pph21_refund_sen = ?` hanya dijalankan di cabang `Posted` sehingga dokumen `Draft` kehilangan nilai `pph21_refund_sen`, dan belum ada pemeriksaan *fail-closed* pasca-posting bahwa `SUM(nominal_hak)` baris subledger sama persis dengan saldo kredit GL akun Hutang Gaji/Upah dan `journal_ref_posting_kode` terisi valid.
3. **`H-03` — Celah Gate Tutup Buku Bulanan (`routes/period_routes.py`):**
   - `evaluate_period_checklist` baru merekonsiliasi subledger Hutang Usaha (`AP`), Piutang Usaha (`AR`), dan Kas Kecil (`PK`, metrik non-blocking), namun belum merekonsiliasi saldo subledger **Persediaan (`PSAK 14`)** terhadap COA persediaan di GL dan **Hutang Gaji/Upah (`PSAK 24`)** terhadap `akun_hutang_gaji_employee` / `akun_hutang_upah_tk`.
   - *Catatan Batasan `DBV-87`:* Rekonsiliasi *historical cut-off* penuh untuk **Uang Muka Pelanggan (`Customer DP — PSAK 72`)** sengaja **ditangguhkan ke `DBV-88`** karena pada `DBV-87` kolom `payment_in_header.nominal_total` & `payment_in_lines.nominal_alokasi` menyimpan angka **gross (DPP + PPN)** sedangkan GL mencatat pokok (`dpp_sen`) yang berada di JSON `link_02`, serta `payment_in_lines` belum memiliki kolom `tanggal` dan `_resolve_dp_core` (`REFUND`/`FORFEIT`) tidak membuat baris subledger/tanggal resolusi tersendiri. Di `DBV-87`, guard blocker `NEEDS_RESOLUTION` pada `routes/period_routes.py:216-226` tetap dipertahankan.

---

## 2. Logika Sistem

### A. Paket `H-01` (+ Penyelesaian `routes/inventory_return_api.py`)
- Menambahkan helper kuantisasi tunggal `_QTY_QUANTIZE = Decimal("0.000001")`, `_quantize_qty`, dan `_to_signed_decimal_delta` di `core/inventory_valuation.py`.
- Memusatkan seluruh mutasi `inv_stock_balances` dan `inv_lots` melalui helper atomik `adjust_location_stock_balance` dan `adjust_lot_balance` di bawah `c.lock_transaction_key(...)`, menghitung `new_qty = (old_qty + delta).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)` dan menolak saldo minus dengan kode status terparameterisasi (`400`/`409`).
- Mengarahkan `upsert_stock_balance`, `execute_invoice_inventory_flow` (`core/inventory_valuation.py`), `create_movement`, `_void_movement_core`, `_post_stocktake_core`, `void_stocktake` (`routes/inventory_api.py`), serta `create_project_material_return` (`_round_half_up_sen(Decimal(wa_sen) * _quantize_qty(line.qty))`) dan `void_project_material_return` (`_quantize_qty` + `adjust_location_stock_balance`) pada `routes/inventory_return_api.py` ke jalur `Decimal` terpusat.

### B. Paket `H-02`
- Menyatukan definisi rumus SQL take-home pay ke satu kamus & fungsi kanonik `_SQL_LINE_NETTO_FORMULA` / `_sql_line_netto_formula(target_key)` di `payroll/services/payroll_payment_service.py` (dipakai lintas `_line_nominal`, `_sync_source_payment_status`, `verify_posted_payroll_liability_parity`, dan juga diimpor langsung oleh `routes/period_routes.py` untuk `4b.5`).
- Menambahkan `verify_posted_payroll_liability_parity(c, target_key, header_kode, expected_liability_sen)` yang melakukan guard *fail-closed* `HTTP 500` apabila header `Posted` tidak memiliki `journal_ref_posting_kode` valid & non-void, atau apabila `SUM(formula)` baris subledger != `expected_liability_sen` != kredit neto (`kredit - debit`) pada `journal_lines` akun kontrol hutang payroll.
- Menyimpan `pph21_refund_sen` tepat setelah pembuatan setiap baris pada `gaji_service.py` dan `upah_service.py` (berlaku seragam untuk `Draft` maupun `Posted`), serta memasang pemanggilan `verify_posted_payroll_liability_parity` setelah `write_journal` di `gaji_service.py`, `upah_service.py`, dan `gaji_mingguan_service.py`.

### C. Paket `H-03`
- Menambahkan seksi **`4b.4` Persediaan Barang (`INV — PSAK 14`)** di `routes/period_routes.py` (`evaluate_period_checklist`): ketika `is_inventory_enabled(c)` atau terdapat saldo aktif pada `inv_valuation_balances`/`inv_stock_balances`, menjumlahkan pergerakan `inv_movement_lines` + `inv_movements` non-`JASA` per *historical cut-off* `period_end_date` (memperhitungkan void pasca-cutoff `jrev.tanggal > period_end_date`) per COA persediaan kategori/fallback `inv_coa_persediaan`, lalu membandingkannya dengan `_gl_control_balance(coa_kode, 'D')`. Varians `> 0` menjadi *blocker* tutup buku.
- Menambahkan seksi **`4b.5` Hutang Gaji & Upah (`Payroll Payable — PSAK 24`)** di `routes/period_routes.py`: menghitung kewajiban dari `gaji_lines` + `gaji_mingguan_lines` serta `upah_lines` dengan `_sql_line_netto_formula(...)` pada header non-Draft s.d. `period_end_date` yang melewati `payroll_payment_cutover_tanggal` (memperhitungkan void pasca-cutoff), dikurangi alokasi `payroll_payment_lines` berstatus non-Draft/non-Void s.d. `period_end_date`, lalu merekonsiliasikannya terhadap `_gl_control_balance(akun_hutang_gaji, 'K')` dan `_gl_control_balance(akun_hutang_upah, 'K')`. Varians `> 0` menjadi *blocker* tutup buku.
- Menambahkan metrik komplementer secara *additive* pada `checklist["metrics"]` (`inv_sl_gl_variance`, `inv_subledger_sen`, `inv_gl_sen`, `payroll_ap_sl_gl_variance`, `payroll_gaji_sl_gl_variance`, `payroll_upah_sl_gl_variance`, dan pasangan saldo SL/GL masing-masing).

---

## 3. Perbandingan (Old vs New)

### 3.1 `H-01` & `inventory_return_api.py` (Float SQL / `float()` vs `Decimal` Terkuantisasi)

**Kode Lama (Arsip Historis di `routes/inventory_return_api.py:253-260` & jalur `void_project_material_return` sebelum perbaikan):**
```python
# Mutasi langsung di level SQL REAL float:
c.execute(
    "INSERT INTO inv_stock_balances "
    "(inv_item_kode, location_kode, branch_id, stok_qty) VALUES (?,?,?,?) "
    "ON CONFLICT(inv_item_kode, location_kode, branch_id) "
    "DO UPDATE SET stok_qty = stok_qty + ?",
    (item_kode, body.location_kode, branch_id, qty, qty),
)

# Guard & pengurangan void sebelumnya memakai IEEE 754 float:
available = float(stk["stok_qty"]) if stk else 0.0
if available - float(ln["qty"]) < 0:
    raise HTTPException(400, ...)
c.execute(
    "UPDATE inv_stock_balances SET stok_qty = stok_qty - ? "
    "WHERE inv_item_kode=? AND location_kode=? AND branch_id=? AND stok_qty >= ?",
    (ln["qty"], ln["inv_item_kode"], location_kode, branch_id, ln["qty"]),
)
```

**Kode Baru (`core/inventory_valuation.py:747-804` & `routes/inventory_return_api.py:160-163, 368-400`):**
```python
# core/inventory_valuation.py:764-804 (adjust_location_stock_balance)
    delta = _to_signed_decimal_delta(qty_delta)
    c.lock_transaction_key(f"inventory-stock:{branch_id}:{location_kode}:{item_kode}")

    existing = row(c.execute(
        "SELECT stok_qty FROM inv_stock_balances "
        "WHERE inv_item_kode = ? AND location_kode = ? AND branch_id = ?",
        (item_kode, location_kode, branch_id),
    ).fetchone())
    if require_existing and not existing:
        raise HTTPException(
            insufficient_status_code,
            missing_detail or f"Saldo lokasi item '{item_kode}' di lokasi '{location_kode}' tidak ditemukan.",
        )

    old_qty = _quantize_qty(existing["stok_qty"] if existing else 0)
    new_qty = (old_qty + delta).quantize(_QTY_QUANTIZE, rounding=ROUND_HALF_UP)
    if new_qty < Decimal("0"):
        raise HTTPException(
            insufficient_status_code,
            insufficient_detail
            or f"Stok fisik item '{item_kode}' di lokasi '{location_kode}' tidak mencukupi. Tersedia: {old_qty}, Diminta: {abs(delta)}",
        )

    new_qty_float = float(new_qty)
    # ... INSERT ... ON CONFLICT DO UPDATE SET stok_qty = ?

# routes/inventory_return_api.py:160-163 (create_project_material_return)
            wa_sen: int = int(item["harga_beli_wa"] or 0)
            qty_dec = _quantize_qty(line.qty)
            qty = float(qty_dec)
            total_sen: int = _round_half_up_sen(Decimal(wa_sen) * qty_dec)

# routes/inventory_return_api.py:369-400 (void_project_material_return)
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
        # ...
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
```

---

### 3.2 `H-02` (Formula Tunggal, Persistensi Draft `pph21_refund_sen`, & Guard Paritas Payroll)

**Masalah Kode Lama (Terverifikasi sebelum perbaikan di `AUDIT/2611AUDIT/2026-11-21_SELF_BRIEF_HARDENING_ALIRAN_DATA_DBV87.md:100-114`):**
```python
# Sebelum H-02:
# 1) Formula SQL nominal_hak disalin manual di 3 fungsi terpisah pada payroll_payment_service.py (L63-67, L132-138, L192).
# 2) Pada gaji_service.py (post_gaji / put_gaji) dan upah_service.py (post_upah / put_upah):
#    UPDATE gaji_lines/upah_lines SET pph21_refund_sen=? hanya dijalankan di cabang else: (status == 'Posted'),
#    sehingga baris Draft menyimpan pph21_refund_sen = 0.
# 3) Tidak ada verify_posted_payroll_liability_parity() setelah write_journal.
```

**Kode Baru (`payroll/services/payroll_payment_service.py:29-112` & `payroll/services/gaji_service.py:761-795`):**
```python
# payroll/services/payroll_payment_service.py:29-112
_SQL_LINE_NETTO_FORMULA = {
    "gaji_header_kode": (
        "gaji_pokok+tunj_jabatan+tunj_makan+tunj_transport+lembur+tunj_lain"
        "-pot_bpjs_kes-pot_bpjs_tk-pot_pph21-pot_kasbon-pot_lain+pph21_refund_sen"
    ),
    "upah_header_kode": (
        "upah_pokok+lembur+uang_makan+uang_transport+uang_lain"
        "-pot_kasbon-pot_lain-pot_bpjs_kes-pot_bpjs_tk-pot_pph21+pph21_refund_sen"
    ),
    "gaji_mingguan_header_kode": (
        "total_insentif+bbm_parkir+total_lembur-pot_kasbon-pot_lain"
    ),
}


def _sql_line_netto_formula(target_key: str) -> str:
    """Sumber tunggal kanonik rumus SQL nominal_hak (take-home pay) per tipe payroll."""
    if target_key not in _SQL_LINE_NETTO_FORMULA:
        raise HTTPException(400, f"Target payroll tidak dikenal: {target_key}")
    return _SQL_LINE_NETTO_FORMULA[target_key]


def verify_posted_payroll_liability_parity(
    c,
    target_key: str,
    header_kode: str,
    expected_liability_sen: int,
) -> None:
    header_table, line_table, liability_setting_key, _, _ = _TARGETS[target_key]
    header_row = c.execute(
        f"SELECT status, journal_ref_posting_kode FROM {header_table} WHERE kode=?",
        (header_kode,),
    ).fetchone()
    if not header_row:
        raise HTTPException(500, f"Invariant Violation: Header payroll '{header_kode}' tidak ditemukan saat verifikasi parity.")
    j_kode = str(header_row["journal_ref_posting_kode"] or "").strip()
    if (header_row["status"] or "") != "Posted" or not j_kode:
        raise HTTPException(500, f"Invariant Violation: Dokumen payroll '{header_kode}' berstatus '{header_row['status']}' tanpa journal_ref_posting_kode yang valid.")

    j_hdr = c.execute("SELECT kode, is_void FROM journal_header WHERE kode=?", (j_kode,)).fetchone()
    if not j_hdr or int(j_hdr["is_void"] or 0) != 0:
        raise HTTPException(500, f"Invariant Violation: Jurnal posting '{j_kode}' untuk dokumen '{header_kode}' tidak ditemukan atau berstatus void.")

    formula = _sql_line_netto_formula(target_key)
    sub_row = c.execute(
        f"SELECT COALESCE(SUM({formula}), 0) AS total_hak FROM {line_table} WHERE header_kode=?",
        (header_kode,),
    ).fetchone()
    subledger_sen = int(sub_row["total_hak"] or 0) if sub_row else 0
    expected_sen = int(expected_liability_sen or 0)
    if subledger_sen != expected_sen:
        raise HTTPException(500, f"Invariant Violation: Total subledger baris payroll ({subledger_sen} sen) tidak sama dengan jurnal Hutang Gaji/Upah ({expected_sen} sen) untuk '{header_kode}'.")

    liability_coa = require_setting(c, liability_setting_key)
    gl_row = c.execute(
        "SELECT COALESCE(SUM(kredit - debit), 0) AS gl_sen FROM journal_lines WHERE header_kode=? AND coa_kode=?",
        (j_kode, liability_coa),
    ).fetchone()
    gl_sen = int(gl_row["gl_sen"] or 0) if gl_row else 0
    if gl_sen != subledger_sen:
        raise HTTPException(500, f"Invariant Violation: Total subledger baris payroll ({subledger_sen} sen) tidak sama dengan jurnal Hutang Gaji/Upah ({gl_sen} sen) pada '{j_kode}'.")

# payroll/services/gaji_service.py:761-795 (pph21_refund_sen ditulis di Draft & Posted + guard pasca-posting)
        for index, item in enumerate(calculated, start=1):
            GajiRepository.create_line(c, header_kode, index, item["line"], item["components"])
            refund_emp = item["tax"].get("pph21_refund_employee") or 0
            c.execute(
                "UPDATE gaji_lines SET pph21_refund_sen=? WHERE header_kode=? AND id=?",
                (refund_emp, header_kode, index),
            )
        # ... pada cabang Posted:
            expected_liability_sen = sum(int(item["result"].get("cash_out_sen") or 0) for item in calculated)
            verify_posted_payroll_liability_parity(c, "gaji_header_kode", header_kode, expected_liability_sen)
```

---

### 3.3 `H-03` (Gate Rekonsiliasi Tutup Buku `4b.4` Persediaan & `4b.5` Hutang Payroll)

**Kode Lama (`routes/period_routes.py` sebelum `H-03`):**
```python
# Sebelum H-03, setelah 4b.3 Kas Kecil (L658-662):
# Tidak ada evaluasi rekonsiliasi 4b.4 (Persediaan vs COA Persediaan) maupun
# 4b.5 (Subledger Hutang Gaji/Upah vs akun_hutang_gaji_employee & akun_hutang_upah_tk);
# eksekusi langsung meloncat ke "# 5. Berkas Penyelesaian Pajak Draft".
```

**Kode Baru (`routes/period_routes.py:664-753, 754-836`):**
```python
    # 4b.4 Persediaan Barang (INV — PSAK 14): SL per COA Persediaan vs saldo GL akun kontrol.
    inv_enabled = is_inventory_enabled(c)
    has_active_inv = c.execute(
        """
        SELECT 1 FROM inv_valuation_balances
        WHERE branch_id = ? AND (qty_on_hand <> 0 OR inventory_value_sen <> 0)
        UNION ALL
        SELECT 1 FROM inv_stock_balances
        WHERE branch_id = ? AND (stok_qty <> 0 OR stok_booking <> 0)
        LIMIT 1
        """,
        (branch_id, branch_id),
    ).fetchone() is not None

    sl_inv = 0
    gl_inv = 0
    inv_variance = 0
    if inv_enabled or has_active_inv:
        default_inv_coa = (get_setting(c, "inv_coa_persediaan") or "").strip()
        # ... agregasi inv_movement_lines JOIN inv_movements per cutoff period_end_date
        #     termasuk void pasca-cutoff (substr(jrev.tanggal, 1, 10) > ?)
        for coa_kode in inv_coas:
            sl_coa = inv_sl_by_coa.get(coa_kode, 0)
            gl_coa = _gl_control_balance(coa_kode, 'D')
            coa_var = abs(sl_coa - gl_coa)
            sl_inv += sl_coa
            gl_inv += gl_coa
            inv_variance += coa_var
            if coa_var > 0:
                blockers.append(
                    f"Rekonsiliasi Buku Pembantu (INV Persediaan - {coa_kode}): Saldo buku pembantu "
                    f"(Rp {from_sen(sl_coa)}) tidak sama dengan saldo akun kontrol buku besar '{coa_kode}' "
                    f"(Rp {from_sen(gl_coa)}), selisih Rp {from_sen(coa_var)}. Rekonsiliasi terlebih dahulu sebelum tutup buku."
                )

    # 4b.5 Hutang Gaji & Upah (Payroll Payable — PSAK 24): SL per cutoff dikurangi pembayaran POSTED vs GL.
    payroll_cutover = (get_setting(c, 'payroll_payment_cutover_tanggal', '') or '').strip()[:10]
    akun_hutang_gaji = get_setting(c, 'akun_hutang_gaji_employee')
    akun_hutang_upah = get_setting(c, 'akun_hutang_upah_tk')

    def _compute_payroll_subledger_payable(target_key: str, header_table: str, line_table: str) -> int:
        formula = _sql_line_netto_formula(target_key)
        # ... SUM(formula) header POSTED/non-Draft >= cutover <= period_end_date (termasuk void > cutoff)
        #     dikurangi SUM(ppl.nominal) payment_out_header non-Draft <= period_end_date
        return accrual_sen - paid_sen

    sl_payroll_gaji = (
        _compute_payroll_subledger_payable("gaji_header_kode", "gaji_header", "gaji_lines")
        + _compute_payroll_subledger_payable("gaji_mingguan_header_kode", "gaji_mingguan_header", "gaji_mingguan_lines")
    )
    gl_payroll_gaji, payroll_gaji_variance, payroll_gaji_blocker = _reconcile_subledger(
        'Hutang Gaji Karyawan', sl_payroll_gaji, akun_hutang_gaji, 'K', 'akun_hutang_gaji_employee'
    )
    if payroll_gaji_blocker:
        blockers.append(payroll_gaji_blocker)

    sl_payroll_upah = _compute_payroll_subledger_payable("upah_header_kode", "upah_header", "upah_lines")
    gl_payroll_upah, payroll_upah_variance, payroll_upah_blocker = _reconcile_subledger(
        'Hutang Upah Pekerja', sl_payroll_upah, akun_hutang_upah, 'K', 'akun_hutang_upah_tk'
    )
    if payroll_upah_blocker:
        blockers.append(payroll_upah_blocker)

    payroll_ap_variance = payroll_gaji_variance + payroll_upah_variance
```
