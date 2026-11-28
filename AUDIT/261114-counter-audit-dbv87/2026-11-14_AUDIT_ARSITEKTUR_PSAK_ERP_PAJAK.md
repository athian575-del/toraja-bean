# AUDIT ARSITEKTUR: AKUNTANSI PSAK – ERP MODERN – TATA KELOLA PAJAK ("1 ANGKA FINAL")

- **Tanggal Audit:** 2026-11-14
- **Versi Sistem:** `RC29-v9` / `DBV-87` (`schema_version_int: 87`, `Lima Telor Ceplok - Comfort Lunch`, `core/version.py` & `version.json`)
- **Mode:** Audit Arsitektur *Read-Only* (Verifikasi Langsung Kode Sumber & DDL `migrations/runner.py`)
- **Fokus Evaluasi:**
  1. Kepatuhan terhadap **Akuntansi PSAK**
  2. Kepatuhan terhadap standar **ERP Modern**
  3. Kepatuhan prinsip **Tata Kelola Pajak Dinamis dengan 1 Angka Final** (mesin pembukuan menghasilkan 1 angka dasar yang bersih dan tunggal agar aturan/tarif pajak yang dinamis selalu menghasilkan pajak yang benar)

---

## 1. RINGKASAN EKSEKUTIF (VERDICT)

| Pilar | Status | Kesimpulan Arsitektural |
|---|---|---|
| **1. Akuntansi PSAK** | **Kuat di Inti GL, Bocor di Cut-Off Void & Siklus Aset** | Presisi sen integer, jurnal tunggal *zero-sum*, *append-only reversal* + PSAK 25 lintas tahun, MWA PSAK 14, dan DP PSAK 72 sudah kokoh. Celah utama terdapat pada asimetri filter `void` lintas periode (TB/P&L vs Rollover/Arus Kas), *backdating* tanggal jurnal alokasi DP ke tanggal terima DP, dan siklus perolehan/pelepasan aset tetap yang belum utuh. |
| **2. ERP Modern** | **Kuat di Fondasi, Masih Ada Fragmentasi Subledger Pajak** | *Single Foundation* DDL (`DBV-87`), relasi `_kode`, isolasi node cabang vs kantor pusat, COA universal, *4-eyes closing*, dan *idempotency* sudah berjalan baik. Celah ada pada `tax_ledger_entries` yang belum menjadi subledger pajak tunggal, sisa kode kalkulator pajak payroll lama, serta masih dipakainya kolom generik `anchor_1`/`anchor_2`/`link_02` untuk state transaksi DP. |
| **3. Pajak ("1 Angka Final" + Aturan Dinamis)** | **Aturan Dinamis Sudah Baik, Tetapi "1 Angka Final" Terkorupsi di 4 Titik Kritis** | Parameter tarif/PTKP/TER/plafon sudah dinamis berbasis tanggal (`berlaku_mulai`). Namun prinsip **1 angka final** gagal dijaga secara konsisten pada: (1) kebocoran DP & retensi proyek ke omzet UMKM, (2) perbedaan angka omzet antar-endpoint laporan pajak & pencampuran periode bulanan vs YTD, (3) pemutusan `payroll_pph21_results` oleh modul penyetoran & SPT PPh 21 (`NETT`, refund Desember, gaji mingguan), dan (4) pembulatan tidak seragam serta ketiadaan mesin Laba Fiskal (koreksi fiskal PPh Badan). |

---

## 2. PILAR 1: AKUNTANSI PSAK

### A. Elemen yang Sudah Memenuhi Standar
1. **Presisi Moneter Integer (`sen`) Tanpa `float`:**
   - `core/money.py` (#L28-L107): Seluruh penyimpanan moneter memakai satuan terkecil `INTEGER` sen (`1 Rupiah = 100 sen`), dengan konversi `Decimal` (`ROUND_HALF_UP`) hanya pada lapisan batas.
   - `migrations/runner.py` (#L589-L590, #L1464-L1466, #L2731-L2751): Kolom moneter pada `journal_lines`, `sales_invoices`, `kwitansi`, dll. dideklarasikan sebagai `INTEGER`.
2. **Gerbang Jurnal Tunggal (*Zero-Sum* & *Append-Only Reversal*):**
   - `core/journal_service.py` (#L73-L596): `write_journal` menolak jurnal yang tidak seimbang ($\sum \text{Debet} \neq \sum \text{Kredit}$), memblokir akun non-*leaf* / non-aktif (`_check_coa_lines`), dan menegakkan kunci periode (`check_period_lock`).
   - `void_journal` membuat entri pembalik `REV-` (*append-only*, tanpa `DELETE`), termasuk *PSAK 25 cross-year reroute* ke `akun_laba_ditahan` jika pembalikan melintasi tahun buku yang sudah tutup buku.
3. **Persediaan Moving Weighted Average (PSAK 14) & Penyusutan (PSAK 16):**
   - `core/inventory_valuation.py` (#L1-L450): MWA dalam sen integer, proteksi stok/nilai negatif, *full-drain* saat `q_out == q0` (mencegah residu pembulatan tertinggal), bypass inventori untuk item `JASA`, serta pembalikan eksak saat void.
   - `routes/fixed_asset_api.py` (#L409-L488): Sisa pembulatan penyusutan diserap pada periode terakhir agar nilai buku tepat ke nilai residu, dan `post_depreciation` memblokir akumulasi melebihi `(nilai_perolehan - nilai_residu)`.
4. **Pengakuan Uang Muka Pelanggan (PSAK 72) & Non-PKP Absorption:**
   - `routes/customer_dp_api.py` (#L220-L233, #L501-L533, #L940-L1020): Akun DP wajib bertipe Neraca Kredit (`BS`/`K`). Saat alokasi DP ke faktur (`_apply_dp_core`), sistem mendebet porsi `akun_ppn_keluaran` secara proporsional (`vat_share`) untuk mencegah *double-counting* PPN Keluaran.
   - `routes/purchase_api.py` (#L849-L875): Untuk entitas Non-PKP, PPN faktur vendor diserap ke akun beban/HPP/nilai persediaan (`absorb_sen`), tanpa membukukan `PPN Masukan`.

### B. Temuan Celah Arsitektural PSAK

#### [PSAK-01] Asimetri Filter `void` Lintas Periode (Merusak Cut-Off & Konsistensi TB/P&L vs Rollover)
- **Lokasi & Bukti Verbatim:**
  - `gl_engine/policy.py` (#L30-L40):
    ```python
    "journal_header": SourcePolicy(
        "journal_header",
        (("is_void", "=", 0), ("is_active", "=", 1)),
        "tanggal",
        extra_sql="COALESCE({p}void_at,'') = '' AND COALESCE({p}reversal_of_kode,'') = ''",
    ),
    ```
  - `routes/annual_closing_routes.py` (#L173-L194 vs #L460): `_rollover_balance_sheet_to_next_year` memakai inklusi *reversal* berbasis tanggal, sedangkan `approve_annual_closing` (J1 tutup buku P&L) di baris #L460 memakai `is_void=0 AND reversal_of_kode=''`. Hal serupa terjadi antara `trial_balance` (`gl_engine/reports.py`) vs `_gl_control_balance` (`routes/period_routes.py`) dan `routes/arus_kas_api.py`.
- **Dampak:** Jika transaksi Bulan $M$ di-void pada Bulan $M+1$, laporan *Trial Balance* dan *Laba Rugi* historis Bulan $M$ kehilangan transaksi tersebut secara surut (melanggar *cut-off* akuntansi). Jika void terjadi lintas tahun buku (tahun $N+1$ atas jurnal tahun $N$), angka penutupan J1/Neraca tahun $N$ tidak identik dengan basis *rollover* saldo awal tahun $N+1$.

#### [PSAK-02] Tanggal Jurnal Alokasi DP Mengikuti Tanggal Terima DP Awal
- **Lokasi & Bukti Verbatim:** `routes/customer_dp_api.py` (#L900, #L1027-L1039):
  ```python
  check_period_lock(c, dp_hdr["tanggal"])
  ...
  jnl_kode = write_journal(
      c,
      JournalPayload(
          tanggal=dp_hdr["tanggal"],
  ```
- **Dampak:** Pelunasan piutang dari faktur yang terbit pada periode lebih akhir dijurnal mundur ke tanggal penerimaan DP awal (`dp_hdr["tanggal"]`). Jika periode terima DP sudah dikunci, alokasi DP ke faktur baru gagal terblokir *period lock*; jika periode belum dikunci, pengurangan piutang muncul sebelum tanggal terbit piutangnya.

#### [PSAK-03] Siklus Perolehan & Pelepasan Aset Tetap Belum Utuh
- **Lokasi & Bukti Verbatim:** `routes/fixed_asset_api.py` (#L182-L217, #L254-L314).
- **Dampak:**
  - `post_fixed_asset` mendaftarkan aset baru ke `fixed_assets` tanpa opsi/tautan pembuatan jurnal perolehan ke `journal_kode` (kolom DDL `fixed_assets.journal_kode` tersedia di `migrations/runner.py` #L1650).
  - `del_fixed_asset` hanya mendukung penghapusan/write-off (`nilai_buku > 0` didebet ke `akun_rugi_pelepasan_aset` dengan tanggal `date.today()`), belum mendukung skema penjualan aset tetap (pengakuan kas masuk dan laba/rugi pelepasan sesuai PSAK 16).

---

## 3. PILAR 2: ERP MODERN

### A. Elemen yang Sudah Memenuhi Standar
1. **Single Foundation Schema (`DBV-87`) & Audit Immutability:** `migrations/runner.py` menjadi satu-satunya cetak biru DDL dengan `PRAGMA foreign_keys = ON`, relasi antar-domain memakai kode bisnis `_kode`, serta tabel sensitif (`document_print_log` #L662-L666, `bank_reconciliation_header` #L840-L848) dilindungi trigger SQLite *anti-update/anti-delete*.
2. **Isolasi Node Cabang vs Kantor Pusat & Universal COA:** `core/settings.py` (#L128-L166, #L424-L434) memblokir `branch_id = 0` (`SYSTEM_ROOT`), mengunci CRUD master data di Kantor Pusat (contoh: `routes/fixed_asset_api.py` #L70-L71), dan menjaga COA universal tanpa filter `branch_id`.
3. **Tutup Buku Berjenjang & 4-Eyes Principle:** `routes/period_routes.py` dan `routes/annual_closing_routes.py` memverifikasi keseimbangan TB kumulatif, nol *draft* tertinggal, cakupan penyusutan aset aktif, kesamaan subledger-vs-GL (AP/AR/Kas Kecil), serta pemisahan pemohon vs penyetuju.
4. **Idempotency & Guardrails COA Pajak:** Mutasi utama memakai `ensure_idempotency`; `assert_tax_withholding_coa` & `assert_purchase_tax_liability_coa` (`core/settings.py` #L196-L295) mencegah pemotongan PPh membukukan sisi Debet/Kredit ke golongan akun yang salah; `kwitansi` proyek (`migrations/runner.py` #L2716-L2785) dipisahkan secara eksplisit dari `sales_invoices` (#L1456-L1490).

### B. Temuan Celah Arsitektural ERP Modern

#### [ERP-01] `tax_ledger_entries` Belum Berfungsi Sebagai Subledger Pajak Tunggal
- **Lokasi & Bukti Verbatim:** `migrations/runner.py` (#L1364-L1379):
  ```sql
  CREATE TABLE IF NOT EXISTS tax_ledger_entries (
      id                  INTEGER PRIMARY KEY AUTOINCREMENT,
      no_dokumen          TEXT NOT NULL,
      modul_sumber        TEXT DEFAULT '',
      partner_kode        TEXT DEFAULT '',
      npwp_saat_transaksi TEXT DEFAULT '',
      dpp_sen             INTEGER NOT NULL DEFAULT 0,
      tarif_bps           INTEGER NOT NULL DEFAULT 0,
      tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
      tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
      created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
      created_by          TEXT DEFAULT 'system',
      branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
      link_01 TEXT DEFAULT NULL,
      link_02 TEXT DEFAULT NULL
  );
  ```
- **Dampak:** Tabel ini tidak memiliki kolom `tanggal` transaksi dan `is_void`, tidak mencatat seluruh domain transaksi secara seragam, dan tidak dijadikan sumber laporan oleh `gl_engine/reports.py` (`tax_gl_recap`, `commercial_tax_summary`) maupun `routes/reports_api.py`.

#### [ERP-02] Sisa Kode Mesin Pajak Payroll Lama (`payroll/core/tax_calculator.py`)
- **Lokasi & Bukti Verbatim:** `payroll/services/gaji_service.py` (#L329-L351) sudah memanggil `payroll.domain.payroll_orchestrator.calculate_all` -> `payroll.domain.pph21_calculator.calculate_pph21` (PMK 168/2023 TER + Rekonsiliasi Desember). Namun `payroll/core/tax_calculator.py` (#L41, #L97-L98, #L111-L151 — kalkulasi tahunan non-TER dengan penalti Non-NPWP hardcoded `12000 // 10000`) masih berada di repositori.

#### [ERP-03] Ketergantungan Kolom Generik (`anchor_1`/`anchor_2`/`link_02`) pada Customer DP
- **Lokasi & Bukti Verbatim:** `routes/customer_dp_api.py` (#L5-L16, #L261-L267, #L447-L455).
- **Dampak:** State machine DP (`WAITING_PAYMENT`, `OPEN`, `APPLIED`, `NEEDS_RESOLUTION`), penanda jenis (`anchor_1 = 'DP'`), dan metadata pajak (`dpp_sen`, `ppn_sen`, `potongan_pph_sen` dalam JSON `link_02`) masih ditumpangkan di `payment_in_header` serta memerlukan filter teks pengecualian `KWITANSI_TERMIN` / `KWITANSI_DP_AMORTIZATION` di kueri pembayaran faktur.

---

## 4. PILAR 3: TATA KELOLA PAJAK ("1 ANGKA FINAL" & ATURAN DINAMIS)

### A. Elemen Aturan Dinamis yang Sudah Baik
1. **Resolusi Tarif Statutori Berbasis Tanggal (`SCD Type 2`):** `core/tax_policy.py` (#L89-L176) melalui `resolve_statutory_rate` mengambil tarif/cap/plafon pajak dari `tax_rates` berdasarkan `berlaku_mulai <= clean_date` (*fail-closed* bila kosong).
2. **Batas Temporal Status PKP (PMK 164/2023):** `core/settings.py` (#L42-L125) memastikan PPN Keluaran hanya dapat dipungut dalam rentang `[pkp_effective_date, pkp_revoked_date)`.
3. **Engine PPh 21 PMK 168/2023 (`payroll/domain/`):** `payroll/domain/payroll_orchestrator.py` (#L97-L161) dan `payroll/domain/pph21_calculator.py` (#L183-L413) membentuk 1 angka Bruto PPh (`bruto_pph_sen + premi JKK/JKM/BPJS Kes pemberi kerja` + konsolidasi mingguan), lalu menerapkan `tax_ter_rates` (Bulanan/Harian), `tax_ptkp`, dan rekonsiliasi Pasal 17 (`tax_brackets`) di Desember / saat resign.

### B. 4 Titik Kritis Rusaknya Prinsip "1 Angka Final"

#### [TAX-01] KRITIS — Kebocoran Amortisasi DP & Retensi Proyek ke Omzet Bruto UMKM
- **Lokasi & Bukti Verbatim:**
  - `routes/contractor_billing_api.py` (#L687-L703, #L1229-L1237):
    ```python
    dpp_sen = bruto_sen - dp_deduction_sen - retention_sen
    ...
    journal_lines.append(
        JournalLine(
            coa_kode=revenue_coa,
            kredit=from_sen(bruto_sen),
    ```
  - `routes/reports_api.py` (#L205-L212, #L334-L335):
    ```python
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
- **Akar Masalah & Dampak pada Angka Final:**
  Jurnal GL mengkredit `ROLE_REVENUE_MAIN` sebesar **`bruto_sen`**, tetapi laporan pajak mengurangkannya dengan **`kwitansi.dpp_sen`** (`bruto_sen - dp_deduction_sen - retention_sen`). Selisihnya sebesar `dp_deduction_sen + retention_sen` otomatis tersisa di `omzet_gl_standalone_sen` dan ikut dijumlahkan menjadi `omzet_bruto` UMKM. Akibatnya, DP yang sudah dipotong atau retensi yang ditahan ikut menggelembungkan dasar pengenaan pajak UMKM Final.

#### [TAX-02] KRITIS — Dua Endpoint Pajak Menghasilkan Omzet Berbeda & Mencampur Periode Bulanan vs YTD
- **Lokasi & Bukti Verbatim:**
  - `routes/reports_api.py` (#L443-L446 — `/api/reports/rekap-pajak`):
    ```python
    elif tax_regime == 'KONSTRUKSI_FINAL':
        tb = trial_balance(c, year, month, branch_id=branch_id, exclude_closing=True)
        pl = build_profit_loss(tb)
        omzet_konstruksi = pl.get("pendapatan", {}).get("total", from_sen(0))
    ```
  - `routes/reports_api.py` (#L708-L712 — `/api/reports/tax-summary`):
    ```python
    elif tax_regime == 'KONSTRUKSI_FINAL':
        sales_dpp = int(res.get("sales_line_base_sen", 0))
        res["omzet_konstruksi_sen"] = sales_dpp + omzet_konstruksi_sen
    ```
  - `routes/reports_api.py` (#L476-L478 — monitor plafon Rp 4,8 Miliar):
    ```python
    "total_omzet_tahunan_gabungan": from_sen(ytd_konstruksi_sen + (int(ytd_omzet_fiskal * 100) if entity_legal_type == 'PRIBADI' and sumber_omzet != 'NIHIL' else int(omzet_bruto * 100))),
    ```
  - `routes/reports_api.py` (#L715-L716) juga menjumlahkan `current_ytd_bruto + omzet_konstruksi_sen` (di mana `omzet_konstruksi_sen` berasal dari periode aktif, dan `current_ytd_bruto` jatuh ke `omzet_bruto_sen` bulanan untuk entitas non-PRIBADI).
  - `routes/reports_api.py` (#L331-L349) memakai bruto sebelum diskon (`sil.nominal`) untuk `omzet_bruto`, sedangkan `routes/sales_api.py` (#L850-L860) mencatat `tax_ledger_entries.dpp_sen = nom_sen - diskon_sen` (netto).
- **Akar Masalah & Dampak pada Angka Final:** Tidak ada 1 angka omzet yang otoritatif: endpoint `/rekap-pajak` dan `/tax-summary` memproduksi angka berbeda pada rezim `KONSTRUKSI_FINAL`, evaluasi plafon Rp 4,8 M mencampur YTD dengan angka bulanan pada entitas non-PRIBADI, dan ekstraksi GL berbasis `anchor_1 = 'ROLE_REVENUE_MAIN'` tidak kebal terhadap akun pendapatan `4xxx` lain maupun retur/nota kredit.

#### [TAX-03] KRITIS — Putusnya Sumber Kebenaran PPh 21 (`payroll_pph21_results` vs Penyetoran & SPT)
- **Lokasi & Bukti Verbatim:**
  - `payroll/services/gaji_service.py` (#L268-L283, #L360-L392, #L599-L605): Menyimpan PPh 21 sah ke `payroll_pph21_results`. Untuk skema **`NETT`**, `pot_pph_potong_karyawan = 0` (`gaji_lines.pot_pph21 = 0`) dan `pot_pph_beban_perusahaan = pot_pph_real` (dikreditkan ke `akun_pph21` di GL). Untuk lebih bayar Desember (`pph21_refund_sen`), GL mendebet `akun_pph21`.
  - `core/tax_settlement_service.py` (#L79-L148): `get_settlement_preview` hanya membaca `COALESCE(gl.pot_pph21, 0) AS pot_pph21_sen` dari `gaji_lines` dan `upah_lines` — tidak membaca `payroll_pph21_results`, tidak membaca PPh 21 `NETT` (`pot_pph21_er`), tidak mengurangi `pph21_refund_sen`, dan tidak memeriksa `gaji_mingguan` yang tidak punya slip bulanan.
  - `migrations/runner.py` (#L2697): `tax_settlement_lines` mengunci `CHECK (pot_pph21_sen >= 0)`.
  - `routes/payroll_tax_report_api.py` (#L85-L141): Laporan SPT PPh 21 hanya membaca `SUM(COALESCE(gl.pot_pph21, 0))` dari `gaji_lines` (tanpa PPh `NETT`, tanpa pengurangan `pph21_refund_sen`, tanpa membaca `payroll_pph21_results`) dan menjumlahkan `gaji_mingguan_lines` dengan `0 as pph21_sen`.
- **Dampak pada Angka Final:** Karyawan dengan skema **`NETT`** tercatat memiliki utang PPh 21 di Neraca GL, tetapi muncul sebagai **Rp 0** di menu Penyetoran Pajak & Laporan SPT PPh 21. Pengembalian pajak Desember (`pph21_refund_sen`) juga tidak otomatis mengurangi angka setoran pajak.

#### [TAX-04] Pembulatan Tidak Seragam & Ketiadaan Mesin Laba Fiskal (PPh Badan)
- **Lokasi & Bukti Verbatim:**
  - `core/money.py` (#L107) & `core/tax_policy.py` memakai `ROUND_HALF_UP`.
  - `core/tax_helper.py` (#L60) memakai *floor* `(nominal_sen * tarif_bp) // 10000`; `payroll/domain/pph21_calculator.py` (#L146, #L317, #L396) memakai `// 10000`; `routes/sales_api.py` (#L1296-L1319) menginversi `tarif_bps = (potongan_sen * 10000) // dpp_potongan_sen`.
  - Untuk rezim `CORPORATE_NORMAL`, alur laporan & tutup buku (`gl_engine/statements.py` & `routes/annual_closing_routes.py`) berhenti pada **Laba Komersial PSAK**. Tidak ditemukan modul pemetaan **Koreksi Fiskal Positif/Negatif** (beda tetap & beda waktu, misal beban *non-deductible*, pemisahan penghasilan PPh Final, dan selisih penyusutan fiskal PMK 72/2023 vs komersial) untuk memproduksi **1 angka final Laba Fiskal (PKP Badan)** sebagai dasar tarif PPh Badan (22% / fasilitas Pasal 31E).

---

## 5. REKOMENDASI ARSITEKTURAL TERPRIORITAS

1. **Tetapkan 1 Mesin Tunggal "Tax Base Aggregator" untuk Omzet & PPN:**
   - Hentikan penghitungan omzet GL manual dengan rumus pengurangan `GL_REVENUE - kwitansi.dpp_sen`. Pisahkan jurnal pendapatan manual (`source_type` non-invoice/non-kwitansi/non-POS) secara langsung via `journal_header.source_type`, bukan pengurangan nominal terhadap `bruto_sen`.
   - Satukan sumber logika `/api/reports/rekap-pajak` dan `/api/reports/tax-summary` agar selalu memancarkan 1 angka omzet yang sama per rezim, dan pisahkan tegas angka **Masa Pajak Bulanan** vs **Akumulasi YTD (Plafon Rp 4,8 M & Rp 500 Juta OP)**.
2. **Pulihkan 1 Sumber Kebenaran PPh 21 (`payroll_pph21_results`):**
   - Arahkan `core/tax_settlement_service.py` dan `routes/payroll_tax_report_api.py` untuk membaca neto PPh 21 (`pot_pph21_sen - pph21_refund_sen`) dari `payroll_pph21_results` sehingga skema `GROSS`, `NETT`, maupun kompensasi lebih bayar Desember konsisten dengan saldo utang `akun_pph21` di GL.
3. **Seragamkan Cut-Off Void & Tanggal Jurnal Alokasi DP:**
   - Seragamkan semantik *as-of-date reversal* antara `gl_engine/policy.py`, J1 penutupan tahunan, dan *rollover* saldo awal tahun berikutnya.
   - Pada `routes/customer_dp_api.py` (`_apply_dp_core`), gunakan tanggal efektif alokasi / tanggal faktur untuk `write_journal` dan `check_period_lock`, bukan tanggal penerimaan DP historis.
4. **Lengkapi Lapisan Rekonsiliasi Fiskal (Off-Ledger Worksheet) untuk `CORPORATE_NORMAL`:**
   - Bangun lembar rekonsiliasi fiskal terpisah di atas Laba Rugi Komersial PSAK (tanpa mencemari Buku Besar PSAK) untuk menghasilkan **1 angka final Laba Fiskal** sebelum menerapkan tarif dinamis PPh Badan dan Pasal 31E, serta lengkapi siklus perolehan/pelepasan aset tetap di `routes/fixed_asset_api.py`.

---

## 6. PETA RENCANA EKSEKUSI PERBAIKAN (GELOMBANG 1 VS GELOMBANG 2)

Sesuai kontrak *Single Foundation* pada `migrations/runner.py` (#L22-L35) dan daftar kunci OS pada `00_SYSTEMATRIBUT/frozen_list.txt`, eksekusi perbaikan dibagi menjadi **2 Gelombang**:

### Gelombang 1 — Perbaikan Logika Aplikasi pada `DBV-87` (Tanpa Ubah Skema DDL)
Fokus menutup 100% celah yang merusak **1 angka final pajak**, **cut-off PSAK**, dan **rekonsiliasi penyetoran/SPT** tanpa mengubah struktur tabel `migrations/runner.py`:

| Urutan | Kode Temuan | Ruang Lingkup Perbaikan | File Target & Status `00_SYSTEMATRIBUT/frozen_list.txt` |
|---|---|---|---|
| **1** | `TAX-01`, `TAX-02` | Satukan sumber hitung omzet (`rep_pajak` vs `rep_tax_summary`), isolasi GL manual via `journal_header.source_type` (hentikan `GL - kwitansi.dpp_sen`), pisahkan Bulanan vs YTD pada plafon Rp 4,8 M | `routes/reports_api.py` (**FROZEN** #L42), `gl_engine/reports.py` (**FROZEN** #L43) |
| **2** | `TAX-03` | Hubungkan `tax_settlement_service.py` dan `payroll_tax_report_api.py` ke `payroll_pph21_results` (mencakup `GROSS`, `NETT`, kompensasi refund Desember, dan deteksi mingguan tanpa slip bulanan) | `core/tax_settlement_service.py` (Terbuka), `routes/payroll_tax_report_api.py` (Terbuka) |
| **3** | `PSAK-02` | Gunakan tanggal efektif alokasi / tanggal faktur (bukan `dp_hdr["tanggal"]`) saat `_apply_dp_core` menjalankan `check_period_lock` & `write_journal` | `routes/customer_dp_api.py` (Terbuka) |
| **4** | `PSAK-01` | Seragamkan semantik *as-of-date reversal* lintas periode antara TB/P&L/Neraca, J1 tahunan, dan *rollover* saldo awal tahun berikutnya | `gl_engine/policy.py` (Terbuka), `routes/annual_closing_routes.py` (Terbuka), `gl_engine/reports.py` (**FROZEN** #L43), `routes/period_routes.py` (**FROZEN** #L44) |
| **5** | `TAX-04` (Pembulatan) & `ERP-02` | Evaluasi/seragamkan pembulatan pajak (`ROUND_HALF_UP` vs floor `// 10000`) & deprekasi modul lama `payroll/core/tax_calculator.py` | `core/tax_helper.py` (**FROZEN** #L38), `routes/sales_api.py` (**FROZEN** #L39), `payroll/domain/pph21_calculator.py` (**FROZEN** #L46), `payroll/core/tax_calculator.py` (**FROZEN** #L20) |

### Gelombang 2 — Perubahan Struktural & Siklus `DBV-88` (Butuh Bump Versi + Rebuild DB)
Dikerjakan sebagai paket *bump* skema terpadu (`migrations/runner.py`, `config/seed_schema_version.json`, `core/version.py`, `version.json`):
1. **`TAX-04` (Mesin Laba Fiskal `CORPORATE_NORMAL`):** Tambah lapisan/tabel **Koreksi Fiskal Positif/Negatif** (beda tetap & beda waktu, termasuk penyusutan fiskal PMK 72/2023) untuk menghasilkan **1 angka final Laba Fiskal** sebagai dasar PPh Badan (22% / Pasal 31E).
2. **`ERP-01` & `ERP-03` (Refaktor DDL Pajak & DP):** Tambahkan kolom `tanggal` transaksi dan `is_void` pada `tax_ledger_entries`, izinkan penyesuaian/kredit refund pada `tax_settlement_lines` (atau kolom `pot_pph21_er_sen` / `pph21_refund_sen`), dan promosikan penanda `anchor_1`/`anchor_2` DP pada `payment_in_header` menjadi kolom eksplisit.
3. **`PSAK-03` (Siklus Penuh Aset Tetap):** Lengkapi perolehan aset tetap tertaut jurnal pembelian serta fitur penjualan/pelepasan aset (kas masuk + laba/rugi pelepasan) di `routes/fixed_asset_api.py` (**FROZEN** #L41) dan `frontend-v2/src/pages/AsetDaftarPage.jsx` (**FROZEN** #L55).

---

## 7. PROTOKOL EKSEKUSI WAJIB SEBELUM MEMULAI KOREKSI

1. **Kunci 4 Keputusan Desain Terlebih Dahulu:**
   - **Semantik `PSAK-01`:** Konfirmasi aturan tampilan historis Bulan $M$ jika void terjadi di Bulan $M+1$ (tetap tampil di Bulan $M$ dan dibalik di Bulan $M+1$, atau ikut hilang di kedua bulan, serta keseragamannya dengan J1 dan *rollover* tahunan).
   - **Tanggal Jurnal Alokasi DP (`PSAK-02`):** Pakai `inv["tanggal"]` / tanggal alokasi eksplisit (`tanggal_alokasi` atau `max(dp_hdr["tanggal"], inv["tanggal"])`), bukan tanggal terima DP awal.
   - **Penanganan `pph21_refund_sen` di `tax_settlement_service.py` (`TAX-03`):** Karena `tax_settlement_lines` memiliki `CHECK (pot_pph21_sen >= 0)`, konfirmasi apakah refund Desember dikompensasi di level agregat setoran masa pajak (atau per karyawan di-clamp 0 dan sisa lebih bayar dicatat/dikompensasi pada tingkat total setoran) sampai DBV-88.
   - **Standar Pembulatan (`TAX-04`):** Tetapkan aturan tunggal per jenis pajak (`ROUND_HALF_UP` komersial vs *floor* ribuan/aturan DJP untuk PPh 21).
2. **Unlock File Terkunci Secara Manual oleh Pengguna:** Untuk file yang tercatat di `00_SYSTEMATRIBUT/frozen_list.txt`, buka kunci via `06_UNLOCK_FOR_EDIT.bat` atau `07_INTERACTIVE_LOCK.bat` sebelum agen mengedit (agen dilarang menjalankan `attrib`).
3. **Eksekusi Bertahap (*One Fix, One Target*):** Mulai dengan *5 Elemen Verbatim Planning* + *Schema Extraction* dari `migrations/runner.py` untuk 1 target, eksekusi setelah perintah `Perbaiki` / `Edit`, lalu buktikan lewat `py -m pytest <file_test> -v`.
4. **Kunci Ulang & Sign Off:** Setelah lulus uji, kunci ulang file via `01_LOCK_AI.bat` dan terbitkan laporan resmi `sign off` di `docs/sign_offs/`.
5. **Self-Brief Siap Pakai untuk Chat Eksekusi Gelombang 1:** Lihat [2026-11-14_SELF_BRIEF_GELOMBANG_1.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md).

