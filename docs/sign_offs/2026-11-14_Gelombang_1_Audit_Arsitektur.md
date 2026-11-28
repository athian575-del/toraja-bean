# SIGN OFF REPORT — PERBAIKAN GELOMBANG 1 AUDIT ARSITEKTUR (`RC29-v9` / `DBV-87`)

- **Tanggal Sign Off:** 2026-11-14
- **Versi Aplikasi & Skema DB:** `RC29-v9` / `DBV-87` (`schema_version_int: 87`, tanpa modifikasi DDL `migrations/runner.py`)
- **Dokumen Acuan:**
  - `AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md`
  - `AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md`
- **Cakupan Target:** **W1-01** (`TAX-01`, `TAX-02`), **W1-02** (`TAX-03`), **W1-03** (`PSAK-02`), **W1-04** (`PSAK-01`), **W1-05** (`TAX-04`, `ERP-02`)

---

## Ringkasan Status Eksekusi Gelombang 1 (`5 / 5 SELESAI`)

| Target | Temuan | Berkas Dimodifikasi | Berkas Uji Baru |
|---|---|---|---|
| **W1-01** | `TAX-01` & `TAX-02` | `gl_engine/reports.py`, `routes/reports_api.py` | `tests/test_w1_01_tax_base_aggregator.py` |
| **W1-02** | `TAX-03` | `core/tax_settlement_service.py`, `routes/payroll_tax_report_api.py`, `frontend-v2/src/pages/RekapPajakPage.jsx` | `tests/test_w1_02_pph21_single_source_of_truth.py` |
| **W1-03** | `PSAK-02` | `routes/customer_dp_api.py`, `frontend-v2/src/pages/CustomerDownPaymentsPage.jsx`, `frontend-v2/src/api/customer_dp.js` | `tests/test_w1_03_dp_apply_effective_date.py` |
| **W1-04** | `PSAK-01` | `gl_engine/policy.py`, `gl_engine/reports.py`, `routes/annual_closing_routes.py`, `routes/period_routes.py`, `tests/test_report_policy.py`, `tests/test_tax_report_contract.py` | `tests/test_w1_04_historical_cutoff_void.py` |
| **W1-05** | `TAX-04` & `ERP-02` | `core/tax_helper.py`, `routes/sales_api.py`, `routes/customer_dp_api.py`, `payroll/core/tax_calculator.py`, `payroll/services/gaji_service.py`, `payroll/services/upah_service.py` | `tests/test_w1_05_tax_rounding_and_deprecation.py` |

---

## Target W1-01 (`TAX-01` & `TAX-02`): Mesin Tunggal Tax Base Aggregator (Omzet, Plafon Rp 4,8 M & Paritas Endpoint Pajak)

### 1. Alasan & Latar Belakang
- Jurnal termin proyek pada `routes/contractor_billing_api.py` mengkredit `ROLE_REVENUE_MAIN` sebesar `bruto_sen`, sementara laporan pajak menghitung omzet GL mandiri melalui pengurangan `omzet_gl_total_sen = rev_sen - SUM(kwitansi.dpp_sen)` (di mana `dpp_sen = bruto_sen - dp_deduction_sen - retention_sen`). Selisih potongan DP dan retensi proyek bocor menjadi omzet UMKM.
- Dua endpoint laporan pajak (`rep_pajak` `/api/reports/rekap-pajak` dan `rep_tax_summary` `/api/reports/tax-summary`) memakai rumus berbeda untuk rezim `KONSTRUKSI_FINAL`, serta mencampur omzet bulanan dan akumulasi YTD dalam pemantauan plafon Rp 4,8 miliar.

### 2. Logika Sistem
- Menetapkan satu fungsi aggregator otoritatif di `gl_engine/reports.py`: `_query_period_turnover_components`, `_combine_umkm_turnover_components`, dan `compute_canonical_turnover_and_tax_base`.
- Memisahkan tiga komponen omzet secara *mutually exclusive*: `konstruksi_dpp_sen` (dari `kwitansi`), `faktur_*` (dari `sales_invoices` + `sales_invoice_lines`), dan `gl_standalone_sen` (jurnal `ROLE_REVENUE_MAIN` yang diisolasi via `journal_header.source_type` dan `NOT EXISTS` ke jurnal subledger `sales_invoices`/`kwitansi`).
- Pemantauan plafon tahunan Rp 4,8 miliar selalu memakai `ytd_bruto_sen + ytd_konstruksi_kwitansi_sen` (`YYYY-01-01..end_date`) untuk `PRIBADI` maupun `BADAN`, dan `rep_pajak` serta `rep_tax_summary` di `routes/reports_api.py` memanggil fungsi tunggal tersebut.

### 3. Perbandingan (Old vs New)

```python
# OLD (routes/reports_api.py#L205-L212, #L334-L335 — terdokumentasi di audit pra-W1-01):
konstr_row = c.execute(
    f"SELECT COALESCE(SUM(k.dpp_sen), 0) AS sen "
    f"FROM kwitansi k "
    f"WHERE {kwitansi_filter.sql} AND (k.branch_id = ? OR ? = 0)",
    kwitansi_filter.params + (branch_id, branch_id),
).fetchone()
omzet_konstruksi_sen = int(konstr_row["sen"] if konstr_row else 0)
...
omzet_gl_total_sen = max(0, int(gl_main_row["rev_sen"] if gl_main_row else 0) - omzet_konstruksi_sen)
omzet_gl_standalone_sen = max(0, omzet_gl_total_sen - faktur_netto_curr_sen)
```

```python
# NEW (gl_engine/reports.py#L1399-L1402, #L1524-L1592 & routes/reports_api.py#L192-L208):
# 1. gl_standalone_sen diisolasi via source_type & subledger NOT EXISTS di _query_period_turnover_components
# 2. Aggregator tunggal dipakai oleh /api/reports/rekap-pajak dan /api/reports/tax-summary:
canon = compute_canonical_turnover_and_tax_base(
    c,
    start_date=month_start_date,
    end_date=end_date,
    branch_id=branch_id,
    tax_regime=tax_regime,
    entity_legal_type=entity_legal_type,
)
omzet_bruto = from_sen(canon["omzet_bruto_sen"])
omzet_konstruksi = from_sen(canon["omzet_konstruksi_effective_sen"])
```

---

## Target W1-02 (`TAX-03`): 1 Sumber Kebenaran PPh 21 (`payroll_pph21_results` & `payroll_bpjs_results`)

### 1. Alasan & Latar Belakang
- `core/tax_settlement_service.py` dan `routes/payroll_tax_report_api.py` sebelumnya hanya menjumlahkan `gaji_lines.pot_pph21` dan `upah_lines.pot_pph21`. Akibatnya PPh 21 skema `NETT` (yang ditanggung pemberi kerja dan masuk GL `akun_pph21`, dengan `gl.pot_pph21 = 0`) tidak terbaca pada penyetoran dan SPT, serta kelebihan bayar Desember (`pph21_refund_sen`) tidak mengkompensasi setoran masa pajak.
- Skema `tax_settlement_lines` pada `DBV-87` memiliki kendala `CHECK (pot_pph21_sen >= 0)`.

### 2. Logika Sistem
- `core/tax_settlement_service.py` (`get_settlement_preview`) dan `routes/payroll_tax_report_api.py` (`_fetch_tax_report_data`) membaca `payroll_pph21_results` (`is_void = 0`) dan `payroll_bpjs_results` (`is_void = 0`) sebagai sumber kebenaran tunggal (mencakup skema `GROSS`, `NETT`, mingguan terkonsolidasi tanpa penggandaan, dan fallback aman ke kolom slip historis).
- `_apply_pph21_refund_compensation` mengkompensasikan total `pph21_refund_sen` Desember secara berurutan ke baris bertagihan positif sehingga setiap baris memenuhi `CHECK (pot_pph21_sen >= 0)` sementara `SUM(pot_pph21_sen)` selaras dengan liabilitas neto `akun_pph21` di GL.

### 3. Perbandingan (Old vs New)

```python
# OLD (core/tax_settlement_service.py & routes/payroll_tax_report_api.py — terdokumentasi di audit pra-W1-02):
# Hanya membaca COALESCE(gl.pot_pph21, 0) AS pot_pph21_sen tanpa LEFT JOIN payroll_pph21_results,
# tanpa pph21_refund_sen, dan tanpa PPh 21 NETT / konsolidasi mingguan.
```

```python
# NEW (core/tax_settlement_service.py#L120-L150 & routes/payroll_tax_report_api.py#L96-L117):
# LEFT JOIN payroll_pph21_results ppr (ppr.is_void = 0) & payroll_bpjs_results pbr (pbr.is_void = 0):
COALESCE(ppr.pot_pph21_sen, gl.pot_pph21, 0) AS pot_pph21_gross_sen,
COALESCE(ppr.pph21_refund_sen, gl.pph21_refund_sen, 0) AS pph21_refund_sen,
# Diikuti _apply_pph21_refund_compensation(lines) untuk menjaga CHECK (pot_pph21_sen >= 0).
# Pada SPT (_fetch_tax_report_data):
SUM(COALESCE(
    ppr.pot_pph21_sen - ppr.pph21_refund_sen,
    COALESCE(gl.pot_pph21, 0) - COALESCE(gl.pph21_refund_sen, 0)
)) as pph21_sen
```

---

## Target W1-03 (`PSAK-02`): Tanggal Efektif & Period Lock Alokasi DP Pelanggan

### 1. Alasan & Latar Belakang
- `_apply_dp_core` di `routes/customer_dp_api.py` sebelumnya mengecek kunci periode dan membukukan jurnal alokasi menggunakan `dp_hdr["tanggal"]` (tanggal terima DP awal). Jika periode terima DP sudah dikunci sementara faktur terbit pada periode berikutnya, alokasi DP gagal terblokir *period lock* atau membukukan pelunasan sebelum tanggal faktur terbit.

### 2. Logika Sistem
- Menambahkan field opsional `tanggal: Optional[str] = None` pada `ApplyDPBody` (backward-compatible).
- Menetapkan `min_effective_date = max(dp_tgl, inv_tgl)` dan `tanggal_alokasi = _require_iso_date(raw_tgl) if raw_tgl else min_effective_date`, menolak HTTP `400` apabila `tanggal_alokasi < min_effective_date`, lalu menerapkan `check_period_lock(c, tanggal_alokasi)` serta `write_journal(..., tanggal=tanggal_alokasi)`.
- Menyelaraskan lapisan UI (`frontend-v2/src/pages/CustomerDownPaymentsPage.jsx` & `frontend-v2/src/api/customer_dp.js`) dengan menambahkan input `Tanggal Alokasi (Efektif Jurnal)` pada modal alokasi (default otomatis `max(dp.tanggal, selectedInvoice.tanggal)`, batas minimum `minAllocDate`, validasi klien, dan meneruskan `tanggal` ke endpoint `/apply`), memperluas perbaikan yang sama pada alur Resolusi DP (`ResolveDPBody.tanggal`, `resolve_down_payment` meneruskan `metode_pembayaran` & `tanggal`, modal Resolusi UI), menampilkan `alloc_tanggal` (`journal_header.tanggal`) di tabel detail alokasi, membersihkan 2 error ESLint pra-eksis, menampilkan banner info kompensasi refund & peringatan gaji mingguan belum terkonsolidasi pada `frontend-v2/src/pages/RekapPajakPage.jsx`, serta melengkapi fixture COA `'2130'` pada `tests/test_w1_03_dp_apply_effective_date.py`.

### 3. Perbandingan (Old vs New)

```python
# OLD (routes/customer_dp_api.py#L900, #L1027-L1039 — sebelum W1-03):
check_period_lock(c, dp_hdr["tanggal"])
...
jnl_kode = write_journal(
    c,
    JournalPayload(
        tanggal=dp_hdr["tanggal"],
        ...
    ),
)
```

```python
# NEW (routes/customer_dp_api.py#L156-L160, #L898-L910, #L1037-L1049):
class ApplyDPBody(BaseModel):
    dp_kode: str
    invoice_kode: str
    nominal_alokasi: Decimal
    tanggal: Optional[str] = None
...
dp_tgl = _require_iso_date(str(dp_hdr["tanggal"] or "")[:10])
inv_tgl = _require_iso_date(str(inv["tanggal"] or "")[:10])
min_effective_date = max(dp_tgl, inv_tgl)
raw_tgl = (b.tanggal or "").strip()
tanggal_alokasi = _require_iso_date(raw_tgl) if raw_tgl else min_effective_date
if tanggal_alokasi < min_effective_date:
    raise HTTPException(
        400,
        f"Tanggal alokasi ({tanggal_alokasi}) tidak boleh lebih awal dari tanggal penerimaan DP "
        f"({dp_tgl}) dan tanggal faktur ({inv_tgl}).",
    )

check_period_lock(c, tanggal_alokasi)
...
jnl_kode = write_journal(
    c,
    JournalPayload(
        tanggal=tanggal_alokasi,
        no_dokumen=apply_source_kode,
        modul=SystemModule.SALES_RECEIPT,
        keterangan=f"Alokasi DP {b.dp_kode} ke Invoice {b.invoice_kode}",
        source_type="dp_apply",
        source_kode=apply_source_kode,
        customer_kode=dp_hdr["customer_kode"],
        lines=journal_lines,
        created_by=actor,
    ),
)
```

---

## Target W1-04 (`PSAK-01`): Penyeragaman Cut-Off Void Lintas Periode

### 1. Alasan & Latar Belakang
- `gl_engine/policy.py` dan J1 penutupan tahunan di `routes/annual_closing_routes.py` sebelumnya mengecualikan seluruh jurnal void (`is_void = 0 AND COALESCE(reversal_of_kode,'') = ''`) tanpa memeriksa tanggal jurnal pembalik (`jrev.tanggal`). Sementara itu, `_rollover_balance_sheet_to_next_year` dan `routes/period_routes.py` memakai predikat *as-of-date*. Ketidaksamaan ini merusak cut-off laporan historis bulan $M$ saat void terjadi di bulan $M+1$, serta membuat tutup buku J1/Neraca tahun $N$ tidak identik dengan rollover tahun $N+1$.

### 2. Logika Sistem
- Menetapkan **Historical Cut-Off (*as-of-date reversal*)** secara tunggal di `gl_engine/policy.py` (`_journal_cutoff_clause` + parameter `end_exclusive: bool = False`):
  - Jurnal normal non-void non-reversal selalu tampil pada rentang tanggalnya.
  - Jurnal yang di-void tetap tampil di periode asalnya apabila jurnal pembalik aktifnya (`jrev.reversal_of_kode`) jatuh di luar rentang tanggal.
  - Jurnal pembalik tampil pada rentangnya apabila jurnal asalnya berada di luar rentang atau berupa pembalikan *append-only* aktif (`jorig.is_void = 0 AND COALESCE(jorig.void_at,'') = ''`, mis. `approve_annual_reopen`). Pembatalan di periode yang sama saling menihilkan (`net-zero`) tanpa menggelembungkan mutasi/omzet/pajak.
- Menyeragamkan seluruh query `prior_filter` (`end_exclusive=True`) di `gl_engine/reports.py`, checklist & `_gl_control_balance` di `routes/period_routes.py`, serta `_validate_annual_preconditions`, `_rollover_balance_sheet_to_next_year`, dan `approve_annual_closing` Tahap 1 di `routes/annual_closing_routes.py` ke `build_report_filter("journal_header", ...)`.

### 3. Perbandingan (Old vs New)

```python
# OLD (gl_engine/policy.py#L30-L40 — sebelum W1-04):
"journal_header": SourcePolicy(
    "journal_header",
    (("is_void", "=", 0), ("is_active", "=", 1)),
    "tanggal",
    extra_sql="COALESCE({p}void_at,'') = '' AND COALESCE({p}reversal_of_kode,'') = ''",
),
```

```python
# NEW (gl_engine/policy.py#L94-L128):
def _journal_cutoff_clause(
    prefix: str,
    outer: str,
    start: str,
    end: str,
    *,
    end_exclusive: bool,
) -> tuple[str, tuple[str, ...]]:
    """Build historical cut-off predicate for journal_header across period boundaries."""
    after_op = ">=" if end_exclusive else ">"
    sql = (
        "("
        f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
        f"AND COALESCE({prefix}reversal_of_kode,'') = '')"
        " OR "
        f"(({prefix}is_void = 1 OR COALESCE({prefix}void_at,'') <> '') AND EXISTS ("
        "SELECT 1 FROM journal_header jrev "
        f"WHERE jrev.reversal_of_kode = {outer}kode "
        "AND jrev.is_void = 0 AND COALESCE(jrev.is_active, 1) = 1 "
        f"AND jrev.branch_id = {outer}branch_id "
        f"AND (jrev.tanggal < ? OR jrev.tanggal {after_op} ?)"
        "))"
        " OR "
        f"({prefix}is_void = 0 AND COALESCE({prefix}void_at,'') = '' "
        f"AND COALESCE({prefix}reversal_of_kode,'') <> '' AND EXISTS ("
        "SELECT 1 FROM journal_header jorig "
        f"WHERE jorig.kode = {outer}reversal_of_kode "
        "AND COALESCE(jorig.is_active, 1) = 1 "
        f"AND jorig.branch_id = {outer}branch_id "
        "AND ((jorig.is_void = 0 AND COALESCE(jorig.void_at,'') = '') "
        f"OR jorig.tanggal < ? OR jorig.tanggal {after_op} ?)"
        "))"
        ")"
    )
    return sql, (start, end, start, end)
```

---

## Target W1-05 (`TAX-04` Pembulatan Komersial/WHT & `ERP-02` Deprekasi Kalkulator Lama)

### 1. Alasan & Latar Belakang
- `core/tax_helper.py` (`calculate_wht`) dan *reverse-bps* pada `routes/sales_api.py` sebelumnya memakai pembagian floor `(x * 10000) // y`, bertolak belakang dengan standar `ROUND_HALF_UP` pada `core/money.py` (`calc_tax_bp`) dan `routes/customer_dp_api.py` (`_calc_effective_bps`).
- `payroll/core/tax_calculator.py` (kalkulator PPh 21 lama non-TER dengan penalti Non-NPWP hardcoded `12000 // 10000`) masih diimpor oleh `payroll/services/gaji_service.py` dan `payroll/services/upah_service.py` meskipun kalkulasi aktif sudah bermigrasi ke `payroll.domain.payroll_orchestrator.calculate_all` (`PMK 168/2023`).

### 2. Logika Sistem
- `core/tax_helper.calculate_wht` mendelegasikan pembulatan ke `core.money.calc_tax_bp` (`ROUND_HALF_UP`) setelah validasi non-negatif, dan mengekspor satu helper kanonik `calc_effective_bps(tax_sen, base_sen)` (`ROUND_HALF_UP` integer) yang dipakai bersama oleh `routes/sales_api.py` (`create_payment_in`) dan `routes/customer_dp_api.py` (`_calc_effective_bps = calc_effective_bps`).
- `payroll/core/tax_calculator.py` ditandai deprecated (`__deprecated__ = True`) dengan guard runtime `_warn_legacy_usage` (`DeprecationWarning` + log warning) pada `calculate_tax_deductions` dan `_slice_pkp_progressive`, sedangkan `payroll/services/gaji_service.py` dan `payroll/services/upah_service.py` dibersihkan dari impor dan kueri mati modul lama tersebut.
- `payroll/domain/pph21_calculator.py` dibiarkan mengikuti aturan pembulatan ribuan Pasal 17 ayat 4 / TER sesuai DJP.

### 3. Perbandingan (Old vs New)

```python
# OLD:
# core/tax_helper.py#L57-L60
return (nominal_sen * tarif_bp) // 10000

# routes/sales_api.py#L1301
tarif_bps = (potongan_sen * 10000) // dpp_potongan_sen if dpp_potongan_sen > 0 else 0

# payroll/services/gaji_service.py#L18-L23 & upah_service.py#L18-L23
from payroll.core.tax_calculator import (
    calculate_tax_deductions, get_active_tax_rates, get_ptkp_nominal, get_tax_brackets,
)
```

```python
# NEW:
# core/tax_helper.py#L53-L66
if nominal_sen < 0 or tarif_bp < 0:
    raise ValueError("nominal_sen dan tarif_bp harus non-negative")

return calc_tax_bp(nominal_sen, tarif_bp)


def calc_effective_bps(tax_sen: int, base_sen: int) -> int:
    """
    Hitung tarif pajak efektif (reverse-bps) dalam basis points dengan
    pembulatan ROUND_HALF_UP murni integer.
    """
    if base_sen <= 0 or tax_sen <= 0:
        return 0
    return (int(tax_sen) * 10000 + (int(base_sen) // 2)) // int(base_sen)

# routes/sales_api.py#L1301 & routes/customer_dp_api.py#L296
tarif_bps = calc_effective_bps(potongan_sen, dpp_potongan_sen)

# payroll/core/tax_calculator.py#L10-L22, #L52-L55, #L91
__deprecated__ = True
def _warn_legacy_usage(func_name: str) -> None:
    msg = f"{func_name}: {_DEPRECATION_MSG}"
    warnings.warn(msg, DeprecationWarning, stacklevel=3)
    _logger.warning(msg)
```

---

## Bukti Verifikasi Pengujian (Pytest)

1. **Suite Gabungan Gelombang 1 (`W1-01` s.d. `W1-05` + Closing & Payroll Hardening — 10 berkas uji):**
   - Perintah:
     `py -m pytest tests/test_w1_01_tax_base_aggregator.py tests/test_w1_02_pph21_single_source_of_truth.py tests/test_w1_03_dp_apply_effective_date.py tests/test_w1_04_historical_cutoff_void.py tests/test_w1_05_tax_rounding_and_deprecation.py tests/test_f07_annual_closing.py tests/test_tax_remediation_fiscal_flow.py tests/test_payroll_task9_hardening.py tests/test_payroll_put_void_guard_task8.py tests/test_payroll_disbursement_slip_task4.py -v`
   - Hasil: **`38 passed, 2137 warnings in 6.00s` (exit code `0`)**.

2. **Suite Regresi W1-04 Historical Cut-Off & Reporting (12 berkas uji):**
   - Perintah:
     `py -m pytest tests/test_w1_04_historical_cutoff_void.py tests/test_report_policy.py tests/test_trial_balance_cumulative.py tests/test_void_reversal_integrity.py tests/test_f07_annual_closing.py tests/test_arus_kas_reversal.py tests/test_f06_period_lock_exceptions.py tests/test_buku_besar_header_recap.py tests/test_saldo_awal_cross_cutting_contract.py tests/test_dashboard_neraca_arus_kas_reconciliation.py tests/test_tax_report_contract.py tests/test_task6_dynamic_tax_regime.py -v`
   - Hasil: **`60 passed, 2132 warnings in 7.45s` (exit code `0`)**.

3. **Suite Regresi W1-05 Rounding, Sales WHT, DP & PPh 21 (12 berkas uji):**
   - Perintah:
     `py -m pytest tests/test_w1_05_tax_rounding_and_deprecation.py tests/test_tax_rounding_harmonization.py tests/test_graphify_gap_closure.py tests/test_tax_dpp_and_rounding_alignment.py tests/test_task6_dynamic_tax_regime.py tests/test_sales_tax_routing_fix.py tests/test_customer_dp_tax_withholding.py tests/test_payroll_pmk168_orchestrator.py tests/test_pph21_ytd_task6.py tests/test_pph21_refund_nett_task7.py tests/test_w1_02_pph21_single_source_of_truth.py tests/test_w1_03_dp_apply_effective_date.py -v`
   - Hasil: **`54 passed, 1074 warnings in 4.23s` (exit code `0`)**.

---

## Catatan Out-of-Scope & Rencana Gelombang 2 (`DBV-88`)
1. **Temuan Pra-Eksis di Luar Cakupan Gelombang 1 (Read-Only):**
   - `tests/test_task1_full_verification.py`: memiliki kegagalan pra-eksis pada alur `post_contractor_billing` (`link_02` / `sl_agt`) dan tidak dimodifikasi dalam Gelombang 1.
   - `tests/test_tax_comprehensive_audit_closure.py`: sesuai Discovery Ledger di `AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md` §5, tercatat 4 kegagalan pra-eksis di luar cakupan Gelombang 1 terkait perubahan skema `DBV-87`.
2. **Agenda Gelombang 2 (`DBV-88`, membutuhkan perubahan DDL):**
   - `TAX-04` Laba Fiskal (`CORPORATE_NORMAL` Koreksi Fiskal Positif/Negatif & PMK 72/2023), `ERP-01` & `ERP-03` (`tax_ledger_entries.tanggal`/`is_void`, kolom `tax_settlement_lines`, serta normalisasi `anchor_1`/`anchor_2` DP), dan `PSAK-03` (siklus penuh perolehan & pelepasan aset tetap di `routes/fixed_asset_api.py` & `frontend-v2/src/pages/AsetDaftarPage.jsx`).

---

## Tindakan Penutupan Operasional
- Kunci ulang seluruh berkas berstatus `[FULL FROZEN FILE]` di OS menggunakan `01_LOCK_AI.bat`.

