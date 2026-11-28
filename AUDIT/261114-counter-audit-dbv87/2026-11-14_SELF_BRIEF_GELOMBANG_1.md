# SELF-BRIEF EKSEKUSI: PERBAIKAN GELOMBANG 1 (`DBV-87` — TANPA UBAH DDL)

> **STATUS ARSIP — GELOMBANG 1 SUDAH 5/5 SELESAI & TERVERIFIKASI (`2026-11-14`):** Seluruh target **W1-01 s.d. W1-05** telah rampung dan disahkan dalam [docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md).
>
> **LANJUTAN AKTIF `DBV-87`:** Untuk mengerjakan temuan **Kelompok 1 Lanjutan (`K1-01` s.d. `K1-06`)** pada skema `DBV-87` tanpa ubah DDL, gunakan self-brief aktif di **[AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md)**. Sedangkan item **Kelompok 2** (butuh perubahan DDL/tabel baru `DBV-88`) telah diparkir ke `docs/PARKED_TASKS.md` (**Task 11**).

---

## 0. COUNTER PROGRES PERBAIKAN GELOMBANG 1 (`5 / 5 SELESAI`)

| Urutan | Target ID | Deskripsi Singkat | Status | File Disentuh | Verifikasi Pytest |
|---|---|---|---|---|---|
| 1 | **W1-01 (`TAX-01` & `TAX-02`)** | Mesin Tunggal Tax Base Aggregator (Omzet UMKM, Plafon Rp 4,8 M YTD, Paritas `rekap-pajak` vs `tax-summary`) | **SELESAI & TERVERIFIKASI** | `gl_engine/reports.py`, `routes/reports_api.py`, `tests/test_w1_01_tax_base_aggregator.py` | `test_w1_01_tax_base_aggregator.py` (**3/3 PASSED**) |
| 2 | **W1-02 (`TAX-03`)** | 1 Sumber Kebenaran PPh 21 (`payroll_pph21_results` & `payroll_bpjs_results`) di Penyetoran & Laporan SPT | **SELESAI & TERVERIFIKASI** | `core/tax_settlement_service.py`, `routes/payroll_tax_report_api.py`, `tests/test_w1_02_pph21_single_source_of_truth.py` | `test_w1_02_pph21_single_source_of_truth.py` (**3/3 PASSED**) |
| 3 | **W1-03 (`PSAK-02`)** | Tanggal Efektif & Period Lock Alokasi DP Pelanggan (Backend + UI Modal Alokasi + Fixture PKP `2130`) | **SELESAI & TERVERIFIKASI** | `routes/customer_dp_api.py`, `frontend-v2/src/pages/CustomerDownPaymentsPage.jsx`, `frontend-v2/src/api/customer_dp.js`, `tests/test_w1_03_dp_apply_effective_date.py` | `test_w1_03_dp_apply_effective_date.py` (**3/3 PASSED**) + 26/26 regresi DP |
| 4 | **W1-04 (`PSAK-01`)** | Penyeragaman Cut-Off Void Lintas Periode (`policy.py`, `reports.py`, Tutup Buku & Rollover) | **SELESAI & TERVERIFIKASI** | `gl_engine/policy.py`, `gl_engine/reports.py`, `routes/annual_closing_routes.py`, `routes/period_routes.py`, `tests/test_w1_04_historical_cutoff_void.py` | `test_w1_04_historical_cutoff_void.py` (**4/4 PASSED**) |
| 5 | **W1-05 (`TAX-04` & `ERP-02`)** | Standardisasi Pembulatan WHT & Guard Deprekasi Kalkulator Lama | **SELESAI & TERVERIFIKASI** | `core/tax_helper.py`, `routes/sales_api.py`, `routes/customer_dp_api.py`, `payroll/core/tax_calculator.py`, `payroll/services/gaji_service.py`, `payroll/services/upah_service.py`, `tests/test_w1_05_tax_rounding_and_deprecation.py` | `test_w1_05_tax_rounding_and_deprecation.py` (**4/4 PASSED**) |

---

## 1. KONTEKS, BATASAN & ATURAN MAIN EKSEKUSI

- **Workspace:** `c:\Users\athia\Documents\00CEPLOK 1`
- **Versi Aktif:** `RC29-v9` / `DBV-87` (`schema_version_int: 87` di `core/version.py` & `version.json`).
- **Status Lock Berkas:** User mengonfirmasi **seluruh berkas target Gelombang 1 sudah di-unlock** (*"1. sudah dibuka semua"*). Tetap patuhi `AGENT_PROTOCOL.md` §6.B (dilarang menjalankan `attrib`; bila mendapati `PermissionError`, minta user membuka lewat `06_UNLOCK_FOR_EDIT.bat`).
- **Batasan Keras Gelombang 1:**
  1. **TIDAK BOLEH mengubah DDL di `migrations/runner.py`** (tetap `DBV-87`; perubahan skema tabel masuk paket Gelombang 2 / `DBV-88`).
  2. **Semua nilai moneter WAJIB INTEGER `sen`** melalui `core/money.py` (`to_sen`, `from_sen`, `calc_tax_bp`); dilarang `float`/`REAL`.
  3. **Query SQL baru dilarang memakai placeholder `?`** (gunakan parameter bernama `:param_name` sesuai kontrak DB adapter/`text()` dan `ERP_DOMAIN_CONTRACTS.md` §2.5).
  4. **Anti-Overengineering & Patuh Akuntansi Mutlak / ERP Modern:** Perbaikan harus bedah presisi pada target mandat tanpa menambah kompleksitas di luar kebutuhan.
  5. **Wajib Pre-Task Declaration + Schema Extraction + 5 Elemen Verbatim Planning** dari `migrations/runner.py` sebelum mengedit tiap target, menunggu perintah `Perbaiki`, lalu verifikasi dengan `py -m pytest <file_test> -v`.

---

## 2. EMPAT KEPUTUSAN DESAIN (SUDAH DIKONFIRMASI & DISETUJUI USER)

User telah menyetujui seluruh 4 keputusan desain berikut dengan prinsip **patuh aturan mutlak akuntansi & ERP modern dan tidak over-engineering**:

1. **[UNTUK W1-02 / `TAX-03` — SUDAH TERIMPLEMENTASI]:**
   - `tax_settlement_lines` (`migrations/runner.py` #L2697) tetap mempertahankan `CHECK (pot_pph21_sen >= 0)` di `DBV-87`.
   - `get_settlement_preview` menormalkan `pot_pph21_sen >= 0` per baris dan mengkompensasikan total `pph21_refund_sen` Desember secara berurutan pada kumpulan baris agar `SUM(pot_pph21_sen) == max(0, total_pph21_gross - total_pph21_refund)` selaras dengan saldo neto `akun_pph21` di Buku Besar.
2. **[UNTUK W1-03 / `PSAK-02` — TERKUNCI UNTUK EKSEKUSI]:**
   - `ApplyDPBody` menerima field opsional `tanggal: Optional[str] = None` (backward-compatible bila tidak dikirim) dengan nilai default `max(dp_hdr["tanggal"], inv["tanggal"])`.
   - Validasi bahwa `tanggal_alokasi >= max(dp_hdr["tanggal"], inv["tanggal"])`, lalu gunakan `tanggal_alokasi` tersebut untuk `check_period_lock` dan `write_journal`.
3. **[UNTUK W1-04 / `PSAK-01` — TERKUNCI UNTUK EKSEKUSI]:**
   - Standar resmi proyek menggunakan **Historical Cut-Off** (*as-of-date reversal*): transaksi Bulan $M$ yang di-void di Bulan $M+1$ tetap muncul di TB/P&L Bulan $M$ dan jurnal pembaliknya muncul di Bulan $M+1$.
   - Seluruh jalur (`gl_engine/policy.py`, `gl_engine/reports.py` TB/P&L, J1 tahunan di `routes/annual_closing_routes.py`, `_rollover_balance_sheet_to_next_year`, dan `_gl_control_balance` di `routes/period_routes.py`) harus menggunakan predikat tanggal *reversal* yang seragam.
4. **[UNTUK W1-05 / `TAX-04` & `ERP-02` — TERKUNCI UNTUK EKSEKUSI]:**
   - Pembulatan pajak komersial/WHT (`core/tax_helper.py` dan *reverse-bps* di `routes/sales_api.py`) diseragamkan ke `ROUND_HALF_UP` (`calc_tax_bp` / rounding tengah ke atas) agar tidak bertolak belakang dengan `core/money.py` dan `customer_dp_api.py`, serta beri guard deprekasi / pengalihan yang jelas pada kalkulator lama `payroll/core/tax_calculator.py` tanpa memutus test yang masih mengimpornya secara sah.

---

## 3. RINCIAN TARGET EKSEKUSI GELOMBANG 1 (5 TARGET)

### TARGET W1-01 (`TAX-01` & `TAX-02`): Mesin Tunggal "Tax Base Aggregator" untuk Omzet & Plafon Rp 4,8 M — **[SELESAI & TERVERIFIKASI — JANGAN DIUBAH ULANG]**

- **Ringkasan Realisasi:**
  - `gl_engine/reports.py` (#L1348-L1576): Menambahkan `_query_period_turnover_components`, `_combine_umkm_turnover_components`, dan `compute_canonical_turnover_and_tax_base`. Omzet manual (`omzet_gl_standalone_sen`) dihitung langsung berdasarkan `jh.source_type` (bukan pengurangan aritmetika terhadap `SUM(kwitansi.dpp_sen)`), seluruh UMKM/Konstruksi/Korporat ditarik lewat satu sumber angka kanonik, dan pemantauan plafon Rp 4,8 M selalu menjumlahkan YTD `YYYY-01-01..end_date`.
  - `routes/reports_api.py` (#L190-L405): Endpoint `rep_pajak` (`/api/reports/rekap-pajak`) dan `rep_tax_summary` (`/api/reports/tax-summary`) memanggil `compute_canonical_turnover_and_tax_base`.
  - Test baru: `tests/test_w1_01_tax_base_aggregator.py` (**3/3 PASSED**); `tests/test_task6_dynamic_tax_regime.py` (**7/7 PASSED**); `tests/test_tax_remediation_fiscal_flow.py` (**8/8 PASSED**).

---

### TARGET W1-02 (`TAX-03`): Pulihkan 1 Sumber Kebenaran PPh 21 (`payroll_pph21_results`) di Penyetoran & Laporan SPT — **[SELESAI & TERVERIFIKASI — JANGAN DIUBAH ULANG]**

- **Ringkasan Realisasi:**
  - `core/tax_settlement_service.py` (#L74-L310, #L487-L520): Menambahkan `_apply_pph21_refund_compensation`, memperbarui `get_settlement_preview` agar membaca `payroll_pph21_results` & `payroll_bpjs_results` (`is_void = 0`, fallback kolom slip untuk data historis), memperbaiki `uh.periode` $\rightarrow$ `substr(uh.tanggal, 1, 7)`, mendeteksi `unconsolidated_weekly_kodes`, dan meng-clamp `max(0, int(...))` sebelum `INSERT INTO tax_settlement_lines` di `create_settlement`.
  - `routes/payroll_tax_report_api.py` (#L83-L265): `_fetch_tax_report_data` membaca `payroll_pph21_results.current_bruto_sen` dan `pot_pph21_sen - pph21_refund_sen` (fallback ke `gaji_lines`/`upah_lines`) serta memfilter `gm_rows` terhadap `payroll_consolidation_events` yang terhubung ke `payroll_pph21_results` (`GAJI`) dalam rentang laporan guna mencegah *double-counting*.
  - Test baru: `tests/test_w1_02_pph21_single_source_of_truth.py` (**3/3 PASSED**); `tests/test_payroll_tax_report.py` (**4/4 PASSED**); `tests/test_tax_settlement_bank_standardization.py` (**4/4 PASSED**); `tests/test_pph21_refund_nett_task7.py` (**2/2 PASSED**).

---

### TARGET W1-03 (`PSAK-02`): Perbaikan Tanggal Jurnal & Period Lock pada Alokasi DP Pelanggan — **[NEXT TARGET]**

- **File Target & Status Kunci:**
  - `routes/customer_dp_api.py` — **TERBUKA** (tidak ada di `frozen_list.txt`).
- **Bukti Cacat Saat Ini (Verbatim):**
  - `routes/customer_dp_api.py` (#L156-L167, #L900, #L1027-L1039): `_apply_dp_core` menjalankan `check_period_lock(c, dp_hdr["tanggal"])` dan `write_journal(..., tanggal=dp_hdr["tanggal"])`.
- **Rencana Perbaikan Bedah (Sesuai Keputusan Desain #2):**
  1. Tambahkan field opsional `tanggal: Optional[str] = None` pada `ApplyDPBody` (#L156-L167) jika belum ada (jaga backward compatibility payload lama tanpa field `tanggal`).
  2. Tetapkan tanggal posting jurnal alokasi `tanggal_alokasi = b.tanggal or max(dp_hdr["tanggal"], inv["tanggal"])`, validasi bahwa `tanggal_alokasi >= max(dp_hdr["tanggal"], inv["tanggal"])`, lalu panggil `check_period_lock(c, tanggal_alokasi)` serta kirim `tanggal=tanggal_alokasi` ke `write_journal`.
- **Kontrak Pengujian W1-03:**
  - DP diterima pada Bulan 1, lalu Bulan 1 dikunci (`period_locks`). Faktur terbit pada Bulan 2, lalu `apply_dp` dijalankan pada Bulan 2: wajib **BERHASIL** (tidak tertolak kunci periode Bulan 1) dan jurnal alokasi tercatat di Bulan 2 dengan saldo Piutang Usaha & Liabilitas DP tepat nol.

---

### TARGET W1-04 (`PSAK-01`): Penyeragaman Cut-Off Void Lintas Periode (TB/P&L vs Tutup Buku & Rollover)

- **File Target & Status Kunci:**
  - `gl_engine/policy.py` — **TERBUKA**.
  - `routes/annual_closing_routes.py` — **TERBUKA**.
  - `gl_engine/reports.py` — **Sudah di-unlock oleh user** (sebelumnya `frozen_list.txt` #L43).
  - `routes/period_routes.py` — **Sudah di-unlock oleh user** (sebelumnya `frozen_list.txt` #L44).
- **Bukti Cacat Saat Ini (Verbatim):**
  - `gl_engine/policy.py` (#L30-L40): mengecualikan `is_void = 0 AND COALESCE(void_at,'') = '' AND COALESCE(reversal_of_kode,'') = ''` tanpa batas tanggal *cutoff*.
  - `routes/annual_closing_routes.py` (#L459-L460): J1 memakai filter yang sama dengan `policy.py`, sedangkan `_rollover_balance_sheet_to_next_year` (#L181-L192) dan `routes/period_routes.py` (#L363-L374) memakai aturan *as-of-date reversal*.
- **Rencana Perbaikan Bedah (Sesuai Keputusan Desain #3):**
  1. Pastikan seluruh engine laporan (`gl_engine/policy.py`, `gl_engine/reports.py`, `annual_closing_routes.py` J1 + rollover, `period_routes.py`) memakai satu semantik **Historical Cut-Off (*as-of-date reversal*)** yang seragam.
  2. Verifikasi seluruh test *regression* existing untuk `trial_balance`, `general_ledger`, `arus_kas`, dan `test_f07_annual_closing.py` tetap lulus tanpa merusak void di periode yang sama (*intra-period void* tetap net-zero).
- **Kontrak Pengujian W1-04:**
  - Transaksi Bulan 1 (Januari) di-void di Bulan 2 (Februari): cek laporan cut-off Januari vs Februari, cek rekonsiliasi tutup buku Januari & Februari, serta cek *cross-year void* (jurnal Des tahun $N$ di-void Jan tahun $N+1$) antara hasil J1 tahun $N$ dan `saldo_awal` rollover tahun $N+1$.

---

### TARGET W1-05 (`TAX-04` Pembulatan & `ERP-02` Deprekasi Kalkulator Lama)

- **File Target & Status Kunci:**
  - `core/tax_helper.py` — **Sudah di-unlock oleh user** (`frozen_list.txt` #L38).
  - `routes/sales_api.py` — **Sudah di-unlock oleh user** (`frozen_list.txt` #L39).
  - `payroll/core/tax_calculator.py` — **Sudah di-unlock oleh user** (`frozen_list.txt` #L20).
- **Bukti Cacat Saat Ini (Verbatim):**
  - `core/tax_helper.py` (#L60): `(nominal_sen * tarif_bp) // 10000` berbeda dengan `core/money.py` (#L107) `ROUND_HALF_UP`.
  - `routes/sales_api.py` (#L1301): `(potongan_sen * 10000) // dpp_potongan_sen` (pembulatan ke bawah pada *reverse-bps*, berbeda dengan `_calc_effective_bps` di `customer_dp_api.py` #L294-L298 yang memakai `(tax_sen * 10000 + (base_sen // 2)) // base_sen`).
  - `payroll/core/tax_calculator.py`: masih menyimpan kalkulator lama non-TER dengan `12000 // 10000`.
- **Rencana Perbaikan Bedah (Sesuai Keputusan Desain #4):**
  1. Audit seluruh pemanggil `payroll/core/tax_calculator.py` di codebase (gunakan `graphify query` atau `read_file` pada `gaji_service.py` / test yang mengimpornya). Jangan hapus fungsi yang masih dipakai test tanpa migrasi/izin; beri penanda deprekasi yang jelas atau arahkan ke `pph21_calculator.py` jika masih ada jalur aktif yang memakainya.
  2. Seragamkan fungsi pembulatan WHT & *effective bps* ke `ROUND_HALF_UP`.

---

## 4. CHECKLIST PENUTUPAN GELOMBANG 1

Setelah W1-03 s.d. W1-05 selesai:
1. Jalankan suite pengujian baru + suite existing terkait (`py -m pytest ... -v`).
2. Pastikan tidak ada regresi pada *37 Sunken Flaws* (`test_task6_dynamic_tax_regime.py`, `test_f07_annual_closing.py`, `test_task1_full_verification.py`).
3. Kunci ulang seluruh file *FROZEN* melalui `01_LOCK_AI.bat`.
4. Jalankan perintah `sign off` untuk menghasilkan laporan penutupan resmi di `docs/sign_offs/2026-11-XX_Gelombang_1_Audit_Arsitektur.md`.

---

## 5. TEMUAN BARU SAAT EKSEKUSI (DISCOVERY LEDGER — READ-ONLY)

Saat menjalankan regresi W1-01 pada `tests/test_tax_comprehensive_audit_closure.py`, tercatat 4 kegagalan *pre-existing* di luar cakupan W1-01 (tidak dimodifikasi agar patuh *Zero-Touch Beyond Scope*):
1. `test_customer_dp_records_tax_ledger_and_cleans_on_void`: `void_down_payment` menyisakan 1 baris di `tax_ledger_entries` (`assert 1 == 0`).
2. `test_contractor_billing_tax_rate_query_effective_date`: pengujian lama pra-`DBV-87` mengkueri `sales_invoice_line_taxes` untuk draf `kwitansi`.
3. `test_contractor_billing_retention_claim_inserts_sales_invoice_line_taxes`: pengujian lama pra-`DBV-87` menyisipkan `KWITANSI_TERMIN` ke `sales_invoices` alih-alih `kwitansi` (`404` saat `post_retention_claim`).
4. `test_contractor_billing_reparents_sales_invoice_line_taxes_without_requery`: pengujian lama pra-`DBV-87` mengkueri `sales_invoice_line_taxes` untuk draf `kwitansi`.


