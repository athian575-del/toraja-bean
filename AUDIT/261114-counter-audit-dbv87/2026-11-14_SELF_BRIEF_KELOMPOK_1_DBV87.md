# SELF-BRIEF EKSEKUSI: PERBAIKAN KELOMPOK 1 LANJUTAN (`DBV-87` — TANPA UBAH DDL)

> **Status:** `6 / 6 SELESAI (SEMUA SELESAI)` (Seluruh berkas `FROZEN` §1 telah dibuka & Keputusan Desain §2 telah dikunci oleh Pengguna. `K1-01` s.d. `K1-06` selesai dan lulus verifikasi menyeluruh `20 / 20 PASSED`)  
> **Lingkup Skema:** `DBV-87` / `RC29-v9` (sumber tunggal versi: `core/version.py` & `version.json`). **ZERO DDL CHANGES** (`migrations/runner.py` tetap utuh dan tidak disentuh).  
> **Posisi Terhadap Pekerjaan Lain:**
> - **Gelombang 1 (`W1-01` s.d. `W1-05`):** Sudah **5/5 SELESAI & TERVERIFIKASI** — lihat `docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md` dan `AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md`.
> - **Kelompok 2 (Butuh DDL / Tabel Baru `DBV-88`):** Sudah diparkir ke `docs/PARKED_TASKS.md` (**Task 11 — Paket Upgrade Skema DBV-88**). Jangan kerjakan item Kelompok 2 dalam self-brief ini.

---

## Cara Pakai di Chat Baru (Wajib Dibaca Agen Pertama Kali)

Di chat baru, instruksikan agen AI untuk:
1. Membaca dokumen ini (`AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md`), `MASTER_INDEX.txt`, `.agents/rules/AGENT_PROTOCOL.md`, `.agents/rules/ERP_DOMAIN_CONTRACTS.md`, dan `00_SYSTEMATRIBUT/frozen_list.txt`.
2. **Mode Awal Read-Only:** Mengonfirmasi **Keputusan Desain (§2)** dan memberitahu pengguna daftar berkas **FROZEN (§1)** yang perlu di-unlock sebelum menyentuh kode target terkait.
3. **One Fix, One Target (`K1-01` -> `K1-06`):** Untuk setiap target secara berurutan:
   - Membaca kode sumber aktual (`read_file` pada range target) dan mengekstrak DDL tabel terkait secara verbatim dari `migrations/runner.py`.
   - Menyajikan **Pre-Task Declaration + Schema Extraction + 5 Elemen Verbatim Planning** (`AGENT_PROTOCOL.md` §4).
   - Menunggu kata perintah eksplisit pengguna (`Perbaiki` / `Edit`) sebelum mengedit berkas.
   - Menulis / memperbarui regression test sesuai **6 Ketetapan Baku** (`AGENT_PROTOCOL.md` §7), lalu memverifikasi via `py -m pytest <file_test> -v` (`BypassSandbox: true`).
   - Memperbarui tabel **Counter Progres (§0)** di dokumen ini setelah setiap target lulus verifikasi.
4. **Larangan Keras:** Dilarang menjalankan `attrib`, membaca file DB biner (`*.db`/`*.sqlite`), inspeksi `git log`/`git diff`, mengubah DDL `migrations/runner.py`, men-hardcode kode akun COA / versi, atau menyimpan temuan sampingan ke `docs/PARKED_TASKS.md` (catat temuan baru saat eksekusi di `## TEMUAN BARU SAAT EKSEKUSI` di bagian bawah dokumen ini).

---

## 0. Counter Progres Kelompok 1 (`6 / 6 SELESAI`)

| ID | Paket Target | Kode Audit Tercakup | Status Berkas | Status | File Uji / Verifikasi |
|---|---|---|---|---|---|
| `K1-01` | Aset Tetap (`branch_id`), Dashboard Laba Rugi, Arus Kas & Trial Balance | `D-1`, `D-2`, `D-4` | **Ada FROZEN** | `SELESAI & TERVERIFIKASI` | `tests/test_k1_01_fa_dashboard_cf_tb.py` (3/3 PASSED) + `test_w1_04` (4/4) + `test_trial_balance_cumulative` (7/7) |
| `K1-02` | Project Cashflow & Serapan Kas Proyek | `D-3` | **0 FROZEN (All Editable)** | `SELESAI & TERVERIFIKASI` | `tests/test_k1_02_project_cashflow_and_absorption.py` (3/3 PASSED) |
| `K1-03` | Integritas "1 Angka Dasar Final" Omzet Komersial, Konstruksi & Customer DP | `B-1`, `B-2`, `B-3` | **Ada FROZEN** | `SELESAI & TERVERIFIKASI` | `tests/test_k1_03_turnover_dp_vat_and_tax_reports.py` (2/2 PASSED) + `test_w1_01` (3/3) + `test_task6` (7/7) + `test_tax_remediation` (8/8) |
| `K1-04` | POS/Direct Sales, Presisi Pembulatan 3 Pilar, UI Faktur & Void Inventory | `B-4`, `B-5`, `B-6`, `B-7` | **Ada FROZEN** | `SELESAI & TERVERIFIKASI` | `tests/test_k1_04_pos_pph_rounding_and_inv_void.py` (4/4 PASSED) + `test_commercial_sales_invoice` (2/2) + `test_k1_03` (2/2) |
| `K1-05` | Payroll, BPJS 4-Sub-Akun, Konsolidasi Mingguan, Upah Harian & Laporan Pajak Gaji | `C-1`, `C-2`, `C-3`, `C-4` | **Ada FROZEN** | `SELESAI & TERVERIFIKASI` | `tests/test_k1_05_payroll_bpjs_consolidation_and_tax_report.py` (4/4 PASSED) |
| `K1-06` | Settings/COA Alignment (`PPh 23`, Inventory Picker), `DasarPajakPage`, NTPN Passthrough | `A-1`, `A-2`, `A-3` | **Ada FROZEN** | `SELESAI & TERVERIFIKASI` | `tests/test_k1_06_settings_dasar_pajak_and_ntpn.py` (4/4 PASSED) + Regresi `K1-01..K1-06` (20/20 PASSED) |

> **Saran Urutan Eksekusi Cepat:** Jika ingin langsung bekerja sambil menunggu unlock berkas frozen, target **`K1-02`** tidak memiliki berkas berstatus `FROZEN` sama sekali. Namun urutan default yang disarankan tetap `K1-01` -> `K1-06` agar fondasi GL/Closing/TB beres terlebih dahulu sebelum rekonsiliasi omzet & pajak.

---

## 1. Daftar Berkas `FROZEN` yang Perlu Di-Unlock (`00_SYSTEMATRIBUT/frozen_list.txt`)

Agen **DILARANG KERAS** menjalankan perintah OS `attrib` (`AGENT_PROTOCOL.md` §6.B). Sebelum mengeksekusi target yang mengandung file `FROZEN`, pengguna membuka kunci secara manual memakai **`06_UNLOCK_FOR_EDIT.bat`** atau **`07_INTERACTIVE_LOCK.bat`**.

### Ringkasan File `FROZEN` per Target (Total 14 Berkas)

1. **`K1-01` (2 FROZEN):**
   - `routes\fixed_asset_api.py` (`frozen_list.txt` baris `#L41`)
   - `routes\dashboard_api.py` (`frozen_list.txt` baris `#L77`)
   - *(Non-frozen: `routes\arus_kas_api.py`, `frontend-v2\src\pages\TrialBalancePage.jsx`)*
2. **`K1-02` (0 FROZEN):**
   - *(Semua non-frozen: `routes\executive_project_cash_api.py`, `routes\project_cash_absorption_api.py`)*
3. **`K1-03` (1 FROZEN):**
   - `gl_engine\reports.py` (`frozen_list.txt` baris `#L43`)
   - *(Non-frozen: `routes\contractor_billing_api.py`, dan `routes\sales_api.py` yang sudah tercantum di K1-04/FROZEN `#L39` — lihat catatan K1-03 jika perbaikan WHT `dpp_potongan_sen` menyentuh `sales_api.py`)*
4. **`K1-04` (4 FROZEN):**
   - `routes\sales_api.py` (`frozen_list.txt` baris `#L39`)
   - `routes\inventory_api.py` (`frozen_list.txt` baris `#L23`)
   - `frontend-v2\src\pages\PurchaseInvoicesPage.jsx` (`frozen_list.txt` baris `#L73`)
   - `frontend-v2\src\pages\SalesInvoicesPage.jsx` (`frozen_list.txt` baris `#L65`)
   - *(Non-frozen: `routes\direct_sales_api.py`, `frontend-v2\src\pages\DirectSalesPage.jsx`)*
5. **`K1-05` (3 FROZEN):**
   - `payroll\services\gaji_service.py` (`frozen_list.txt` baris `#L30`)
   - `payroll\services\upah_service.py` (`frozen_list.txt` baris `#L21`)
   - `payroll\repositories\worker_repo.py` (`frozen_list.txt` baris `#L13`)
   - *(Non-frozen: `core\tax_settlement_service.py`, `payroll\repositories\gaji_mingguan_repo.py`, `payroll\repositories\upah_repo.py`, `routes\field_api.py`, `routes\payroll_tax_report_api.py`, `frontend-v2\src\pages\LaporanPajakGajiPage.jsx`)*
6. **`K1-06` (4 FROZEN):**
   - `routes\settings_api.py` (`frozen_list.txt` baris `#L79`)
   - `routes\reports_api.py` (`frozen_list.txt` baris `#L42`)
   - `routes\tax_api.py` (`frozen_list.txt` baris `#L31`)
   - `frontend-v2\src\pages\DasarPajakPage.jsx` (`frozen_list.txt` baris `#L57`)
   - *(Non-frozen: `routes\customer_dp_api.py`, `core\tax_settlement_service.py`, `frontend-v2\src\components\settings\ModulesSettingsTab.jsx`, `frontend-v2\src\components\settings\AccountingSettingsTab.jsx`, `frontend-v2\src\pages\RekapPajakPage.jsx`)*

---

## 2. Keputusan Desain yang Sudah Dikonfirmasi & Dikunci User (`[TERKUNCI]`)

Keputusan final berbasis otoritas hukum akuntansi/perpajakan Indonesia dan praktik riil operasional telah dikunci oleh pengguna untuk seluruh target terkait:

1. **`K1-03` (`B-1`) — Basis Omzet Komersial & Laporan 2 Metode (`[TERKUNCI]`):**
   - **Single Truth Transaksi ("1 Angka Dasar Final"):** Seluruh transaksi komersial (`sales_api.py` `total_before_tax` & `dpp_potongan_sen`, `direct_sales_api.py`, Kredit Revenue GL) wajib menggunakan **Netto setelah diskon baris (`nom_sen - diskon_sen`)** sesuai PSAK 72 Par. 47–52, UU PPN Pasal 1(18), dan PP 55/2022.
   - **Tampilan Laporan Pajak 2 Metode:** Laporan di `gl_engine/reports.py` & `routes/reports_api.py` menyajikan berdampingan: (a) **Metode Default Legal (Netto/DPP Final == Kredit Revenue GL)** untuk dasar PP 55/UMKM 0.5% & PPh 23, dan (b) **Metode Tambahan Rekonsiliasi Bruto (Omzet Bruto Pre-Diskon & Total Diskon Faktur)**.
2. **`K1-03` (`B-2` & `B-3`) — Pengakuan Omzet Konstruksi & Split PPN DP Proyek (`kwitansi`) (`[TERKUNCI]`):**
   - Sesuai PSAK 72 & PP 9/2022: (a) `post_contractor_billing` & `_get_project_active_dp_sen` wajib memecah amortisasi DP PKP ke `base_share` (`akun_dp`) + `vat_share` (`akun_ppn_keluaran`) dan mencatat `customer_dp_apply` di `tax_ledger_entries` secara simetris dengan `void_contractor_billing`; (b) rekap `konstruksi_dpp_sen` menggunakan **akrual prestasi fisik bruto (`kwitansi.bruto_prestasi_sen` == Kredit Revenue GL)** sebagai dasar pajak utama, sementara **penagihan termin bersih (`dpp_sen`)** ditampilkan sebagai informasi pendamping.
3. **`K1-05` (`C-2`) — Batas Ruang Lingkup Konsolidasi Mingguan pada `DBV-87` (`[TERKUNCI]`):**
   - Sesuai PP 58/2023 & PMK 168/2023: diaktifkan penuh pada `DBV-87` untuk **`BULANAN_TUNJANGAN_MINGGUAN`** (mengaktifkan `get_consolidatable_headers` dan pemfilteran `exclude_weekly_kodes` di `_load_mtd`), sedangkan `MINGGUAN_MURNI` tetap diparkir di `DBV-88` (`docs/PARKED_TASKS.md` Task 11).
4. **`K1-06` (`A-1` & `A-3`) — Kanonisasi Kunci PPh 23 Dibayar Dimuka & Penampungan Sementara `ntpn_billing` (`[TERKUNCI]`):**
   - (`A-1`) **`akun_pph_dibayar_dimuka`** ditetapkan sebagai satu-satunya kunci kanonik UI & backend (dengan fallback baca ke `akun_pph23_piutang` hanya untuk data lama).
   - (`A-3`) Sesuai PMK 242/PMK.03/2014, larang *silent drop* `ntpn_billing`: teruskan dari `routes/tax_api.py` ke `core/tax_settlement_service.py` dan simpan pada kolom non-DDL `DBV-87` yang sudah tersedia (`tax_settlement_header.link_01` + `keterangan` header & memo jurnal GL `NTPN: <nomor>`).

---

## 3. Rincian Verbatim 6 Target (`K1-01` s.d. `K1-06`)

> Catatan: Setiap referensi berkas & baris di bawah ini merupakan hasil audit fisik kode sumber per `2026-11-14`. Saat mengeksekusi masing-masing target, agen WAJIB membaca ulang blok fungsi terkait plus DDL tabel di `migrations/runner.py` untuk menyusun **Pre-Task Declaration + 5 Elemen Verbatim Planning**.

---

### Target `K1-01`: Aset Tetap (`branch_id`), Dashboard Laba Rugi, Arus Kas & Trial Balance (`D-1`, `D-2`, `D-4`)

- **Modul / Domain:** `FIN` / `GL` / `FA`
- **Berkas Disentuh:**
  - `routes/fixed_asset_api.py` (**FROZEN**)
  - `routes/dashboard_api.py` (**FROZEN**)
  - `routes/arus_kas_api.py` (Non-Frozen)
  - `frontend-v2/src/pages/TrialBalancePage.jsx` (Non-Frozen)
  - *(Baca juga `routes/period_routes.py` `#L255-L295` dan `gl_engine/reports.py` `#L145-L185` sebagai acuan read-only — `gl_engine/reports.py` baru disentuh di K1-03 jika diperlukan)*
- **Temuan Fakta Verbatim:**
  1. **`D-1` (Fixed Asset Depreciation Schedule tanpa `branch_id`):**
     - `routes/fixed_asset_api.py` (`generate_schedule`, `#L421-L426`): perintah `INSERT INTO depreciation_schedule` tidak mengisi `branch_id`.
     - Akibatnya berbenturan dengan gerbang tutup buku bulanan di `routes/period_routes.py` (`#L265-L276`) yang memfilter `depreciation_schedule WHERE periode = ? AND branch_id = ? AND status != 'VOID'`. Penyusutan cabang/pusat bisa terlewat dari validasi tutup buku atau terbaca `NULL`/`0`.
  2. **`D-2` (Dashboard & Arus Kas Tidak Kebal `annual_closing%` + Akumulasi `saldo_awal` Tahunan Ganda):**
     - `routes/dashboard_api.py`: query agregasi pendapatan/beban tidak menyaring `AND jh.source_type NOT LIKE 'annual_closing%'` (`#L45-L68`, `#L184-L195`), sehingga tutup buku tahunan mendistorsi metrik Laba Rugi dashboard; selain itu mengambil `SUM` atas `saldo_awal` dengan kondisi `YYYY OR YYYY-01` (`#L90-L93`, `#L130-L133`, `#L143-L146`, `#L160-L167`), berisiko menggandakan saldo awal bila kedua baris periode (`YYYY` & `YYYY-01`) eksis.
     - `routes/arus_kas_api.py`: `INVESTASI_SOURCES` (`#L74-L84`), filter void tulisan tangan (`#L223-L237`, `#L446-L460`, `#L488-L502`) rawan tidak selaras dengan standar `journal_headers` & `annual_closing%`, serta pola `SUM` pada `saldo_awal` `(YYYY OR YYYY-01)` (`#L428-L435`, `#L471-L478`).
  3. **`D-4` (Trial Balance Frontend Mengabaikan `saldo_awal_periode`):**
     - `gl_engine/reports.py` (`trial_balance`, `#L145-L185`) mengembalikan field `saldo_awal` dan `saldo_awal_periode`, `debit`, `kredit`, `saldo_akhir`.
     - `frontend-v2/src/pages/TrialBalancePage.jsx` (`#L122`) merender `row.saldo_awal` alih-alih `row.saldo_awal_periode` (periksa semantik periode bulanan/range vs tahunan di `trial_balance` terlebih dahulu saat planning!).
- **Arah Perbaikan Bedah:**
  - Suntikkan `branch_id` aktif node (mengambil node `current_branch_id` / `branch_id` aset terkait — **DILARANG** `0`) ke `INSERT INTO depreciation_schedule` di `routes/fixed_asset_api.py`, sesuai kontrak Node Identity.
  - Terapkan filter standar anti-void & `AND jh.source_type NOT LIKE 'annual_closing%'` secara konsisten di `routes/dashboard_api.py` dan `routes/arus_kas_api.py`, serta ganti `SUM` `saldo_awal` `(YYYY OR YYYY-01)` dengan resolusi saldo awal deterministik tanpa double-counting.
  - Selaraskan `TrialBalancePage.jsx` agar menampilkan saldo awal periode sesuai rentang filter aktif (`saldo_awal_periode` vs `saldo_awal`), dan pastikan format akuntansi kurung untuk nilai minus tetap terjaga.
- **Target Verifikasi (`pytest`):**
  - Uji `generate_schedule` menyimpan `branch_id` valid dan terdeteksi gerbang tutup buku `period_routes.py`.
  - Uji `dashboard_api` dan `arus_kas_api` setelah adanya jurnal `annual_closing%` dan mutasi `YYYY` + `YYYY-01` menghasilkan angka identik dengan Laba Rugi / Neraca resmi tanpa distorsi penutupan atau saldo ganda.

---

### Target `K1-02`: Project Cashflow & Serapan Kas Proyek (`D-3`)

- **Modul / Domain:** `PRJ` / `FIN`
- **Berkas Disentuh:**
  - `routes/executive_project_cash_api.py` (Non-Frozen)
  - `routes/project_cash_absorption_api.py` (Non-Frozen)
- **Temuan Fakta Verbatim:**
  1. `routes/executive_project_cash_api.py`:
     - Query overhead proyek (`#L67-L120`) tidak menyaring `NOT LIKE 'annual_closing%'`.
     - Uang muka pelanggan terbuka (`dp_open`) ditarik per pelanggan secara menyeluruh (`customer`-wide, `#L153-L165`, `#L214-L230`), menduplikasi saldo DP di setiap proyek milik pelanggan yang sama!
     - Perhitungan termin/pemasukan proyek hanya membaca `sales_invoices` dan mengabaikan tabel domain konstruksi `kwitansi` (`ContractorBilling`), lalu memakai heuristik `max(..., gl_rev)` (`#L194`, `#L265`).
     - Pengurangan ganda `unpaid_ap_sen` (`#L460-L467`).
  2. `routes/project_cash_absorption_api.py`:
     - Mengalami cacat kembar: `dp_open` ditarik `customer`-wide (`#L44-L58`), termin hanya membaca `sales_invoices` tanpa `kwitansi`, serta memakai heuristik `max(kas_subtotal, gl_rev_in)` (`#L92`).
- **Arah Perbaikan Bedah:**
  - Pisahkan tegas domain proyek dari `sales_invoices` (ikuti `ERP_DOMAIN_CONTRACTS.md` §3.4: tagihan termin kontraktor berada eksklusif di `kwitansi` / `ContractorBilling`, sementara pembayaran/penerimaan kas mengacu transaksi riil proyek tersebut).
  - Isolasi `dp_open` agar diatribusikan tepat per `project_kode` (atau proporsional berbasis alokasi proyek bila DP terikat proyek — cek DDL `customer_dp` / `payment_in` / `kwitansi` di `migrations/runner.py`), tidak pernah dihitung ganda ke seluruh proyek pelanggan yang sama.
  - Hilangkan heuristik `max(kas_subtotal, gl_rev)` yang merusak integritas PSAK & Decision-Blind Reporting, hapus pengurangan ganda `unpaid_ap_sen`, dan tambahkan `NOT LIKE 'annual_closing%'` pada overhead GL.
- **Target Verifikasi (`pytest`):**
  - Uji multi-proyek untuk 1 pelanggan yang sama dengan 1 DP aktif tidak menduplikasi `dp_open`.
  - Uji proyek dengan termin di `kwitansi` (termasuk setelah tutup buku tahunan `annual_closing%`) menghasilkan angka kas masuk, serapan biaya, dan `unpaid_ap_sen` akurat tanpa double-deduct.

---

### Target `K1-03`: Integritas "1 Angka Dasar Final" Omzet Komersial, Konstruksi & Customer DP (`B-1`, `B-2`, `B-3`)

- **Modul / Domain:** `TAX` / `SAL` / `PRJ` / `GL`
- **Berkas Disentuh:**
  - `gl_engine/reports.py` (**FROZEN**)
  - `routes/contractor_billing_api.py` (Non-Frozen)
  - `routes/sales_api.py` (**FROZEN** — baca & sinkronisasi dengan `K1-04` untuk `B-1` terkait `total_before_tax` & `dpp_potongan_sen`)
- **Temuan Fakta Verbatim:**
  1. **`B-1` & `B-2` (Rekonsiliasi "1 Angka Dasar Final" Omzet Komersial & Konstruksi):**
     - `routes/sales_api.py`: `total_before_tax += nom_sen` (`#L561`, pre-diskon), sedangkan jurnal kredit Revenue menggunakan `nom_sen - diskon_sen` (`#L756`), dan WHT saat pelunasan (`#L1294-L1299`) menghitung `dpp_potongan_sen` berbasis `total_before_tax` (pre-diskon).
     - `gl_engine/reports.py` (`commercial_tax_summary` `#L1095-L1230` & `_query_period_turnover_components` / `compute_canonical_turnover_and_tax_base` `#L1330-L1619`): verifikasi apakah `commercial_tax_summary` hanya membaca 3 sumber (`purchase`, `sales`, `sales_payment_wht`) sehingga melewatkan POS (`direct_sales` / `POS-`), serta apakah omzet komersial (`UMKM_FINAL`) dan `konstruksi_dpp_sen` selaras dengan diskon faktur penjualan dan amortisasi `dp_deduction_sen` pada `kwitansi`.
  2. **`B-3` (Asimetri Pengakuan & Void DP Pelanggan di `contractor_billing_api.py`):**
     - `_get_project_active_dp_sen` (`routes/contractor_billing_api.py` `#L150-L185`) memakai `ph.nominal_total` (bruto termasuk PPN bila ada).
     - `post_contractor_billing` (`#L1200-L1375`) mendebit `akun_dp` sebesar penuh `dp_deduction_sen` tanpa memecah porsi `base_share` (`akun_dp`) vs `vat_share` (`akun_ppn_keluaran`) dan **tidak menulis** baris/mutasi `customer_dp_apply`.
     - Sebaliknya, `void_contractor_billing` (`#L1845-L1875`) melakukan query dengan `modul_sumber = 'customer_dp_apply'`.
- **Arah Perbaikan Bedah:**
  - Sesuai keputusan desain §2 butir 1 & 2: selaraskan `compute_canonical_turnover_and_tax_base` dan `commercial_tax_summary` di `gl_engine/reports.py` (serta `total_before_tax` / DPP / `dpp_potongan_sen` di `sales_api.py`) sehingga **1 Angka Dasar Final** omzet komersial & konstruksi konsisten end-to-end dengan GL Pendapatan (tanpa bocor diskon atau missing POS).
  - Pada `routes/contractor_billing_api.py`: perbaiki `_get_project_active_dp_sen`, `post_contractor_billing`, dan `void_contractor_billing` agar porsi `base_share` vs `vat_share` dipecah presisi (mengikuti pola `customer_dp_api.py` / status PKP transaksi), mutasi `customer_dp_apply` tercatat saat posting, dan pembalikannya bersih 100% saat void (memenuhi Sunken Flaw #6 *Residual Blindspot*).
- **Target Verifikasi (`pytest`):**
  - Uji faktur penjualan dengan diskon menghasilkan DPP pajak == Kredit Revenue GL == `dpp_potongan_sen` WHT == `compute_canonical_turnover_and_tax_base`.
  - Uji `kwitansi` dengan `dp_deduction_sen` (PKP & non-PKP): saldo DP tersisa berkurang akurat, jurnal `akun_dp` & `akun_ppn_keluaran` seimbang, dan `void_contractor_billing` mengembalikan saldo DP + jurnal ke nol bersih.

---

### Target `K1-04`: POS/Direct Sales, Presisi Pembulatan 3 Pilar, Detail UI Faktur & Void Inventory (`B-4`, `B-5`, `B-6`, `B-7`)

- **Modul / Domain:** `SAL` / `PUR` / `INV`
- **Berkas Disentuh:**
  - `routes/direct_sales_api.py` (Non-Frozen)
  - `routes/sales_api.py` (**FROZEN**)
  - `routes/inventory_api.py` (**FROZEN**)
  - `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (**FROZEN**)
  - `frontend-v2/src/pages/DirectSalesPage.jsx` (Non-Frozen)
  - `frontend-v2/src/pages/SalesInvoicesPage.jsx` (**FROZEN**)
- **Temuan Fakta Verbatim:**
  1. **`B-4` (Direct Sales / POS Hardcode Akun PPh & Perlakuan PPh):**
     - `routes/direct_sales_api.py` (`ref_prefix="POS"` `#L395`): routing PPh langsung memakai `akun_pph_dibayar_dimuka` secara hardcoded/langsung (`#L430-L440`), tidak memanggil `classify_commercial_pph_treatment` (`core/tax_helper.py`) sebagaimana `routes/sales_api.py` (`#L772-L823`), dan perlu diverifikasi keselarasan `line net` + pembulatan pajak serta inklusi POS di rekap pajak.
  2. **`B-5` (Simulasi Pembulatan Pajak Frontend vs Backend):**
     - `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (`#L377`, `#L384`): memakai `Math.round((lineNet * ...) / 10000)`.
     - `frontend-v2/src/pages/DirectSalesPage.jsx` (`#L275`): memakai `Math.round((lineNet * ppnTarifBp) / 10000)`.
     - Periksa perbedaan perilaku rounding JS `Math.round` (dan urutan hitung sen vs rupiah) terhadap kalkulasi backend (`core/money.py` / `bp` integer division / round-half-up) agar preview UI 100% identik dengan nominal yang disimpan API & GL.
  3. **`B-6` (Detail Modal Faktur Penjualan Menyembunyikan Diskon):**
     - `frontend-v2/src/pages/SalesInvoicesPage.jsx` (`#L594`): merender `detailData.total_before_tax` dengan label `Subtotal` tanpa baris Diskon terpisah maupun subtotal bersih sebelum pajak (`DPP`).
  4. **`B-7` (Prefix Guard Salah di `_void_movement_core`):**
     - `routes/inventory_api.py` (`#L1317-L1320`): `_void_movement_core` memeriksa prefix `'PINV-'` / `'SINV-'`, padahal prefix riil faktur/POS sesuai penomoran adalah `'INV-'` / `'POS-'` (verifikasi `config/numbering_defaults.json` & dokumen sumber faktur saat planning).
- **Arah Perbaikan Bedah:**
  - Terapkan `classify_commercial_pph_treatment` + setting PPh kanonik pada `routes/direct_sales_api.py` (serta pastikan tidak ada *silent mismatch* antara `sales_api.py` dan `direct_sales_api.py`).
  - Samakan helper pembulatan basis point (`bp`) di `PurchaseInvoicesPage.jsx` & `DirectSalesPage.jsx` dengan rumus eksak backend (gunakan fungsi pembantu tunggal, anti-duplikasi).
  - Tambahkan tampilan baris Diskon & DPP Bersih secara eksplisit di detail modal `SalesInvoicesPage.jsx` (pakai bahasa awam bisnis Indonesia sesuai §7 `ERP_DOMAIN_CONTRACTS.md`).
  - Perbaiki pengecekan prefix sumber pada `_void_movement_core` (`routes/inventory_api.py`) agar memblokir void manual gerakan stok yang berasal dari faktur (`INV-`, `POS-`, dan prefix faktur pembelian aktual di `numbering_defaults.json`), bukan prefix fiktif `PINV-`/`SINV-`.
- **Target Verifikasi (`pytest`):**
  - Uji `direct_sales_api` dengan berbagai skenario PPh (`PPH23`, `UMKM`, dll.) mengikuti `classify_commercial_pph_treatment`.
  - Uji `_void_movement_core` menolak void manual atas movement bernomor sumber faktur pembelian/penjualan/POS aktif, dan tetap mengizinkan movement manual biasa.
  - Uji/verifikasi presisi angka UI rounding `bp` terhadap backend untuk kasus tepi `.5` sen.

---

### Target `K1-05`: Payroll, BPJS 4-Sub-Akun, Konsolidasi Mingguan, Upah Harian & Terminologi Pajak Gaji (`C-1`, `C-2`, `C-3`, `C-4`)

- **Modul / Domain:** `PAY` / `FIN` / `TAX`
- **Berkas Disentuh:**
  - `core/tax_settlement_service.py` (Non-Frozen)
  - `payroll/repositories/gaji_mingguan_repo.py` (Non-Frozen)
  - `payroll/services/gaji_service.py` (**FROZEN**)
  - `payroll/services/upah_service.py` (**FROZEN**)
  - `payroll/repositories/upah_repo.py` (Non-Frozen)
  - `payroll/repositories/worker_repo.py` (**FROZEN**)
  - `routes/field_api.py` (Non-Frozen)
  - `routes/payroll_tax_report_api.py` (Non-Frozen)
  - `frontend-v2/src/pages/LaporanPajakGajiPage.jsx` (Non-Frozen)
- **Temuan Fakta Verbatim:**
  1. **`C-1` (Ketimpangan Sub-Akun Hutang BPJS TK Saat Setor vs Jurnal Gaji):**
     - `payroll/services/gaji_service.py` (`_journal_accounts` / `_append_journal_lines`, `#L534-L590`) mengkredit **4 akun terpisah** (`akun_hutang_bpjs_tk_jht`, `_jp`, `_jkk`, `_jkm`).
     - `core/tax_settlement_service.py` (`#L578-L580`) saat menyetor hanya mendebit **1 akun tunggal** (`akun_hutang_bpjs_tk` atau `akun_hutang_bpjs_tk_jht`) untuk seluruh `tot_bpjs_tk_sen`! Akibatnya saldo sub-akun `_jp`, `_jkk`, `_jkm` terus menggantung menjadi hutang abadi sementara akun tunggal menjadi minus!
  2. **`C-2` (Konsolidasi Mingguan `gaji_mingguan` & Double-Count MTD):**
     - `payroll/repositories/gaji_mingguan_repo.py` (`#L50-L52`): `get_consolidatable_headers` mengembalikan `[]` secara hardcoded.
     - `payroll/services/gaji_service.py`: `_load_mtd` (`#L95-L109`, `#L139-L140`) menjumlahkan seluruh `gaji_mingguan_lines` tanpa mengecualikan `exclude_weekly_kodes`, sementara `_calculate_line` (`#L306-L307`) menambahkan `weekly_bruto`.
  3. **`C-3` (Anomali PPh 21, `worker_kode` Upah Harian, Overwrite `berlaku_mulai` & `kasbon_outstanding`):**
     - `payroll/services/gaji_service.py` (`#L332`) & `payroll/services/upah_service.py` (`#L246`): masih memeriksa `if tax_profile["npwp"]` / `npwp_ada=1 if tax_profile["npwp"] else 0` (padahal sejak PMK 168/2023 + TER tidak ada lagi sanksi kenaikan tarif +20% non-NPWP — cek fungsi engine tarif PPh 21 sebelum mengubah argumen).
     - `payroll/services/upah_service.py` (`#L249-L254`): men-hardcode `masa_terakhir=False` tanpa memanggil/menghitung `_load_ytd` (Desember / masa pajak terakhir berisiko salah hitung).
     - `payroll/repositories/upah_repo.py` (`#L49-L63`): `create_line` sudah menyimpan `pot_bpjs_tk_jht` dan `pot_bpjs_tk_jp`, tetapi **tidak mengisi `worker_kode`** pada `INSERT INTO upah_lines` (mengharuskan join rapuh ke `labor_members.worker_kode`).
     - `payroll/repositories/worker_repo.py` (`#L196-L212`): `mulai_date = getattr(b, "tgl_masuk", None) or now[:10]` menimpa `personnel_tax_profiles.berlaku_mulai` setiap kali worker diperbarui!
     - `routes/field_api.py` (`#L175`): men-hardcode `"kasbon_outstanding": 0.0` alih-alih membaca saldo kasbon aktif sebenarnya.
  4. **`C-4` (Salah Kaprah Terminologi & Rumus "Diterima Bersih" pada Laporan Pajak Gaji):**
     - `routes/payroll_tax_report_api.py` (`#L274`): `netto_dec = bruto_dec - pph21_dec` (tidak mengurangkan iuran BPJS pekerja, kasbon, maupun potongan lain).
     - `frontend-v2/src/pages/LaporanPajakGajiPage.jsx` (`#L451`, `#L518`): menampilkan `emp.total_netto` dengan header kolom `"Diterima Bersih"`, yang menyesatkan staf karena berbeda dengan Slip Gaji / Take-Home Pay riil!
- **Arah Perbaikan Bedah:**
  - Di `core/tax_settlement_service.py`: pecah debit pelunasan BPJS TK secara presisi ke 4 sub-akun (`_jht`, `_jp`, `_jkk`, `_jkm`) sesuai komponen sumber dari payroll (dengan fallback terukur jika ada saldo lama pada akun agregat).
  - Di `gaji_mingguan_repo.py` & `gaji_service.py`: aktifkan `get_consolidatable_headers` untuk mode yang disetujui di §2 butir 3 dan pastikan `_load_mtd` menghormati `exclude_weekly_kodes` tanpa *double-counting*.
  - Di `upah_repo.py`, `upah_service.py`, `gaji_service.py`, `worker_repo.py`, dan `field_api.py`: sertakan `worker_kode` pada `INSERT INTO upah_lines`, lindungi `berlaku_mulai` saat edit worker agar histori profil pajak tidak rusak, tarik `kasbon_outstanding` riil di `field_api.py`, selaraskan kalkulasi masa terakhir (`_load_ytd` / Desember) & hapus penalti tarif non-NPWP bila masih aktif di engine.
  - Di `payroll_tax_report_api.py` & `LaporanPajakGajiPage.jsx`: ganti label `"Diterima Bersih"` menjadi istilah akuntansi pajak yang jujur (mis. `"Bruto Dikurangi PPh 21"`) atau tampilkan potongan BPJS karyawan secara utuh sehingga transparan terhadap slip gaji.
- **Target Verifikasi (`pytest`):**
  - Uji siklus penuh: Posting Gaji (kredit 4 akun BPJS TK) -> Settlement Pajak BPJS TK -> saldo ke-4 akun hutang BPJS TK di Neraca/TB menjadi **0 tepat**.
  - Uji konsolidasi gaji bulanan + tunjangan mingguan dengan `exclude_weekly_kodes` tidak menggandakan `weekly_bruto` pada MTD.
  - Uji `worker_repo` update profil worker tidak merusak `berlaku_mulai` pada `personnel_tax_profiles`.
  - Uji `upah_repo.create_line` menyimpan `worker_kode` dan `field_api` mengembalikan `kasbon_outstanding` riil.

---

### Target `K1-06`: Settings/COA Alignment (`PPh 23`, Inventory Picker), `DasarPajakPage` & `ntpn_billing` Passthrough (`A-1`, `A-2`, `A-3`)

- **Modul / Domain:** `SYS` / `TAX` / `INV`
- **Berkas Disentuh:**
  - `routes/settings_api.py` (**FROZEN**)
  - `routes/reports_api.py` (**FROZEN**)
  - `routes/tax_api.py` (**FROZEN**)
  - `routes/customer_dp_api.py` (Non-Frozen)
  - `core/tax_settlement_service.py` (Non-Frozen)
  - `frontend-v2/src/pages/DasarPajakPage.jsx` (**FROZEN**)
  - `frontend-v2/src/components/settings/ModulesSettingsTab.jsx` (Non-Frozen)
  - `frontend-v2/src/components/settings/AccountingSettingsTab.jsx` (Non-Frozen)
  - `frontend-v2/src/pages/RekapPajakPage.jsx` (Non-Frozen)
- **Temuan Fakta Verbatim:**
  1. **`A-1` (Ketidakseragaman Settings Kunci COA & Raw Text Input Inventori):**
     - Kunci PPh 23 Prepaid terbelah: `routes/reports_api.py` (`#L223`, `#L395`), `routes/sales_api.py` (`#L1142-L1147`), dan `routes/customer_dp_api.py` (`#L316-L321`) memprioritaskan `akun_pph23_piutang` sebelum `akun_pph_dibayar_dimuka`, sedangkan UI `AccountingSettingsTab.jsx` dan `direct_sales_api.py` memakai `akun_pph_dibayar_dimuka`. Juga periksa kelengkapan `_COA_KEYS` (`routes/settings_api.py` `#L25-L57`, termasuk `akun_pajak_resto` & `akun_service_charge`) vs `_ALLOWED_SETTINGS_KEYS` (`#L70-L122`) dan eksposurnya di `AccountingSettingsTab.jsx`.
     - `frontend-v2/src/components/settings/ModulesSettingsTab.jsx` (`#L134-L140`, `#L145-L151`) masih memakai `<input type="text">` mentah untuk `inv_coa_persediaan` dan `inv_coa_hpp`, alih-alih COA picker yang memvalidasi akun aktif & *leaf*.
  2. **`A-2` (`DasarPajakPage.jsx` Salah Format Nilai Threshold Pajak):**
     - `frontend-v2/src/pages/DasarPajakPage.jsx` (`#L89-L97`): daftar `STATUTORY_AMOUNT_PREFIXES` tidak mencantumkan `PPH_UMKM_PRIBADI_THRESHOLD` dan `PPH_UMKM_PLAFON_OMZET`, sehingga nilai batas Rp 500 juta / Rp 4,8 miliar berpotensi tampil tidak terformat sebagai Rupiah (atau terkena faktor 100x).
  3. **`A-3` (`ntpn_billing` Diterima API lalu Dibuang Diam-Diam):**
     - `routes/tax_api.py`: `TaxSettlementPostPaymentBody` menerima field `ntpn_billing` (`#L625`), namun `post_settlement_execute_endpoint` (`#L676-L683`) tidak meneruskannya ke `core/tax_settlement_service.py` (karena kolom tabel `tax_settlement_header.ntpn_billing` belum ada di `DBV-87` dan diparkir ke `DBV-88`). Perlu selaras dengan UI `RekapPajakPage.jsx` dan keputusan desain §2 butir 4!
- **Arah Perbaikan Bedah:**
  - Kanonisasi 1 sumber kunci setting PPh 23 Prepaid (`akun_pph_dibayar_dimuka` sesuai keputusan §2 butir 4) di `settings_api.py`, `reports_api.py`, `sales_api.py`, `customer_dp_api.py`, dan `direct_sales_api.py`, serta tampilkan seluruh `_COA_KEYS` relevan secara rapi di `AccountingSettingsTab.jsx`.
  - Ganti `<input type="text">` untuk `inv_coa_persediaan` dan `inv_coa_hpp` di `ModulesSettingsTab.jsx` dengan komponen COA picker standar aplikasi (hanya akun aktif & *leaf*, bahasa awam).
  - Tambahkan `PPH_UMKM_PRIBADI_THRESHOLD` dan `PPH_UMKM_PLAFON_OMZET` ke `STATUTORY_AMOUNT_PREFIXES` pada `DasarPajakPage.jsx`.
  - Terapkan keputusan §2 butir 4 untuk `ntpn_billing` pada `tax_api.py` + `core/tax_settlement_service.py` + `RekapPajakPage.jsx` tanpa mengubah DDL `DBV-87` (hilangkan *silent field drop*).
- **Target Verifikasi (`pytest`):**
  - Uji perubahan setting `akun_pph_dibayar_dimuka` (atau kunci kanonik terpilih) langsung terbaca seragam di `reports_api`, `sales_api`, `customer_dp_api`, dan `direct_sales_api`.
  - Uji `tax_api` `post_settlement_execute_endpoint` menyimpan/mencatat `ntpn_billing` sesuai kontrak non-DDL (tanpa *silent drop*).

---

## 4. Checklist Penutupan Kelompok 1

Setelah seluruh target **`K1-01` s.d. `K1-06`** berstatus `SELESAI`:
1. Pastikan seluruh suite pytest baru dan regresi terkait lulus bersih (`py -m pytest ... -v` dengan `BypassSandbox: true`, 0 skipped/relaxed assertions).
2. Minta pengguna mengunci kembali berkas `FROZEN` melalui **`01_LOCK_AI.bat`**.
3. Bila pengguna memberi perintah `sign off`, buat laporan penutupan resmi di `docs/sign_offs/YYYY-MM-DD_Kelompok_1_Audit_Arsitektur.md` sesuai `AGENT_PROTOCOL.md` §8.B.

---

## TEMUAN BARU SAAT EKSEKUSI

*(Kosong — catat di sini secara verbatim beserta file, nomor baris, dan dampaknya jika menemukan bug baru selama pengerjaan `K1-01..K1-06`. Dilarang memperbaiki di luar mandat tanpa instruksi eksplisit pengguna, dan dilarang mencatat temuan non-DDL ke `docs/PARKED_TASKS.md`.)*
