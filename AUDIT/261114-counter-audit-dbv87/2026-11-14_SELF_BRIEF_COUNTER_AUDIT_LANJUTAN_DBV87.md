# SELF-BRIEF EKSEKUSI LANJUTAN: PASCA-COUNTER-AUDIT KELOMPOK 1 (`DBV-87` — ZERO DDL)

> **Tanggal Pembuatan:** `2026-11-14`  
> **Lingkup Skema:** `DBV-87` / `RC29-v9` (sumber tunggal versi: `core/version.py` & `version.json`). **ZERO DDL CHANGES** (`migrations/runner.py` berstatus `FROZEN` dan tidak boleh disentuh).  
> **Posisi Terhadap Dokumen Sebelumnya:**
> - [2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md) (yang menandai `K1-01` s.d. `K1-06` berstatus `6 / 6 SELESAI`) **dinyatakan kedaluwarsa / tidak valid lagi** oleh hasil *Counter-Audit* menyeluruh dan tetap disimpan sebagai arsip (jangan dihapus/ditimpa).
> - **Gelombang 1 (`W1-01` s.d. `W1-05`):** Sudah selesai (`docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md`).
> - **Kelompok 2 (`DBV-88`):** Tetap diparkir di `docs/PARKED_TASKS.md` (Task 11). Jangan kerjakan item butuh DDL/tabel baru dalam brief ini.

---

## 0. Status Ringkas & Urutan Eksekusi

| Paket | Fokus Utama | Status Saat Ini | Urutan Prioritas | Kebutuhan Unlock `FROZEN` |
|---|---|---|---|---|
| **`K1-03` (`B-3`)** | Amortisasi DP PKP Kontraktor, pembulatan `ROUND_HALF_UP`, kunci saklar PPN saat potong DP PKP, breakdown `billing_summary` | **SELESAI & TERVERIFIKASI** (`26/26 passed` + `vite build` sukses) | Selesai (Jangan dibongkar ulang) | Tidak ada (selesai) |
| **`K1-02` (`D-3`)** | Laporan Arus & Penyerapan Kas Proyek (`REP-11`, `REP-13`): *historical cut-off*, basis overhead pra-filter, waterfall UI, sinkron mode `'murni'` | **SIAP EKSEKUSI (#1)** *(Cek ulang detail & rencana 5-elemen verbatim sudah lolos review)* | **Prioritas #1** | **0 Berkas FROZEN** (langsung eksekusi bila diberi izin) |
| **`K1-01` (`D-1, D-2, D-4`)** | Aset tetap (`branch_id` schedule), Dashboard `recent` (`annual_closing%`), Arus Kas (`_collect_kas_coa` & source), Trial Balance PDF & `sa_mon` | **BELUM SELESAI** (4 temuan sisa terverifikasi) | **Prioritas #2** | Perlu unlock 3–4 berkas `FROZEN` |
| **`K1-03 Sisa` (`B-1, B-2`)** | Retensi dobel-hitung di `omzet_konstruksi`, `commercial_tax_summary` kurang `kwitansi`/`dp`, `gl_standalone_sen`, `DELETE tax_ledger_entries` → append-only reversal, WHT `dpp_potongan_sen` saat ada DP | **BELUM SELESAI** (4–5 temuan sisa terverifikasi) | **Prioritas #3** | Perlu unlock 3 berkas `FROZEN` |
| **`K1-04` (`B-4..B-7`)** | PPh Final syarat `akun_pph_dibayar_dimuka`, validasi `qty > 0` & `branch_id` POS, residual rounding UI (`SalesInvoicesPage` / `format.js`), `_void_movement_core` prefix (`RETURN-` / `inv_stocktakes` / faktur nyata) | **BELUM SELESAI** (5 temuan sisa terverifikasi) | **Prioritas #4** | Perlu unlock 3 berkas `FROZEN` |
| **`K1-05` (`C-1..C-4`)** | Ambiguitas `ORDER BY line_id LIMIT 1` BPJS TK & fallback, `weekly_kodes` cross-month/void/BPJS, non-NPWP `1.2x` (`npwp_ada=1` masking), typo `upah_repo` `hari_kerja_aktual`, `field_api` `worker_kode` kosong, PDF kolom & `branch_id` `personnel_tax_profiles` | **BELUM SELESAI** (6 temuan terverifikasi) | **Prioritas #5** | Perlu unlock 6 berkas `FROZEN` |
| **`K1-06` (`A-1..A-3`)** | Fallback legacy `akun_pph23_piutang`, duplikasi input `inv_coa_*` di Settings, Poka-Yoke banner `%` sen di `DasarPajakPage`, input Draft `ntpn_billing` & guard `""` timpa `link_01` | **BELUM SELESAI** (4 temuan sisa terverifikasi) | **Prioritas #6** | Perlu unlock 3 berkas `FROZEN` |

---

## 1. Prinsip Kerja Terkunci (Mandat Pengguna)

Semua pekerjaan lanjutan pada chat baru **WAJIB** mematuhi 3 prinsip kunci berikut (selain `.agents/rules/AGENT_PROTOCOL.md` & `.agents/rules/ERP_DOMAIN_CONTRACTS.md`):

1. **Laporan Tetap Laporan (*Read-Only Snapshot*, Anti-Forced-Close):**
   - Laporan operasional & keuangan adalah alat observasi, **bukan** gerbang penutup transaksi.
   - Dilarang memaksa sisa `dp_open`, `unpaid_ap`, atau dokumen *outstanding* dianggap harus tutup/lunas agar laporan terlihat "selesai".
   - Dilarang memaksa kolom opsional seperti `payment_in_header.link_01` (`cost_center`) wajib diisi pada Uang Muka Pelanggan karena secara PSAK 72 DP sah dicatat di level pelanggan (*customer-level*).
2. **Saldo Historis Tidak Mundur Setelah Tutup Buku (*Strict Point-in-Time Cut-Off*):**
   - Setelah bulan `M` berakhir/ditutup, transaksi, amortisasi, *refund*/*forfeit*, atau *void* yang terjadi pada bulan `M+1` **dilarang menggeser surut** angka bulan `M` maupun `saldo_bawaan` awal bulan `M+1`.
   - Status dokumen pada laporan historis (`as_of = end_date`) harus mengevaluasi tanggal efektif dokumen dan tanggal jurnal reversal/resolusi (`jrev.tanggal > end_date`), **bukan** status mutakhir (`live status`).
   - Mutasi pajak (`tax_ledger_entries`) wajib mengikuti prinsip *append-only* PSAK (koreksi via jurnal/entri pembalik saat `VOID`, bukan fisik `DELETE`).
   - Aturan pajak/saklar PPN mengikuti hukum nyata (`dp_vat_share > 0` + PKP aktif mengunci `ppn_enabled=True`; potongan pajak mengikuti bukti potong/transaksi aktual, bukan asumsi sepihak).
3. **Anti-Over-Engineering & Bedah Presisi (`ZERO DDL`):**
   - Jangan menambah fitur di luar mandat `DBV-87` (contoh: dilarang membangun modul *Sales Return/Credit Note* baru, membongkar fallback COA historis yang aman, atau menghapus field JSON *backward-compatible* jika tidak merusak kebenaran data).
   - Setiap target dikerjakan dengan prinsip **One Fix, One Target**, hanya memperbaiki cacat nyata yang terbukti di kode sumber fisik.

---

## 2. Daftar Berkas `FROZEN` per Paket (Acuan `00_SYSTEMATRIBUT/frozen_list.txt`)

> **Larangan Mutlak OS `attrib` (`AGENT_PROTOCOL.md` §6.B):** Agen **DILARANG KERAS** menjalankan perintah `attrib` di terminal. Jika perlu mengubah berkas berstatus `FROZEN`, agen wajib **STOP**, mencantumkan daftar file target secara eksplisit, dan meminta pengguna membuka kunci manual via **`06_UNLOCK_FOR_EDIT.bat`** / **`07_INTERACTIVE_LOCK.bat`**. Setelah paket selesai, minta pengguna mengunci ulang via **`01_LOCK_AI.bat`**.

- **`K1-02` (`D-3`) — 0 Berkas FROZEN (Siap Eksekusi Langsung):**
  - Non-Frozen semua: `routes/project_cash_absorption_api.py`, `routes/executive_project_cash_api.py`, `frontend-v2/src/pages/ExecutiveProjectCashPage.jsx`, `frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx`, `tests/test_k1_02_project_cashflow_and_absorption.py`.
- **`K1-01` (`D-1, D-2, D-4`) — FROZEN yang relevan:**
  - `routes\fixed_asset_api.py` (baris 41 `frozen_list.txt`)
  - `routes\dashboard_api.py` (baris 77)
  - `gl_engine\reports.py` (baris 43)
  - `routes\report_pdf_api.py` (baris 81 — bila memperbaiki `pdf_trial_balance`)
  - *(Non-Frozen: `routes/arus_kas_api.py`, `frontend-v2/src/pages/TrialBalancePage.jsx`. Catatan: `routes\period_routes.py` baris 44 FROZEN — read-only.)*
- **`K1-03 Sisa` (`B-1, B-2`) — FROZEN yang relevan:**
  - `gl_engine\reports.py` (baris 43)
  - `routes\reports_api.py` (baris 42)
  - `routes\sales_api.py` (baris 39)
  - *(Non-Frozen: `routes/direct_sales_api.py`, `routes/customer_dp_api.py`. Catatan: `core\tax_helper.py` baris 38 FROZEN — cek saat planning apakah perlu disentuh.)*
- **`K1-04` (`B-4..B-7`) — FROZEN yang relevan:**
  - `routes\sales_api.py` (baris 39)
  - `routes\inventory_api.py` (baris 23)
  - `frontend-v2\src\pages\SalesInvoicesPage.jsx` (baris 65)
  - *(Terkait read-only check saat planning: `frontend-v2\src\pages\PurchaseInvoicesPage.jsx` baris 73, `core\tax_helper.py` baris 38. Non-Frozen: `routes/direct_sales_api.py`, `frontend-v2/src/pages/DirectSalesPage.jsx`, `frontend-v2/src/utils/format.js`, `core/tax_policy.py`, `core/inventory_valuation.py`.)*
- **`K1-05` (`C-1..C-4`) — FROZEN yang relevan:**
  - `payroll\services\gaji_service.py` (baris 30)
  - `payroll\services\upah_service.py` (baris 21)
  - `payroll\services\gaji_mingguan_service.py` (baris 29)
  - `payroll\domain\pph21_calculator.py` (baris 46)
  - `payroll\repositories\worker_repo.py` (baris 13)
  - `payroll\repositories\employee_repo.py` (baris 12)
  - *(Cek juga saat planning: `payroll\repositories\report_repo.py` baris 80. Non-Frozen: `core/tax_settlement_service.py`, `payroll/repositories/gaji_mingguan_repo.py`, `payroll/repositories/upah_repo.py`, `routes/field_api.py`, `routes/payroll_tax_report_api.py`, `frontend-v2/src/pages/LaporanPajakGajiPage.jsx`.)*
- **`K1-06` (`A-1..A-3`) — FROZEN yang relevan:**
  - `gl_engine\reports.py` (baris 43)
  - `routes\reports_api.py` (baris 42)
  - `frontend-v2\src\pages\DasarPajakPage.jsx` (baris 57)
  - *(Cek saat planning: `routes\settings_api.py` baris 79, `routes\tax_api.py` baris 31 — ubahan hanya jika perlu. Non-Frozen: `core/tax_settlement_service.py`, `frontend-v2/src/pages/RekapPajakPage.jsx`, `frontend-v2/src/components/settings/ModulesSettingsTab.jsx`, `frontend-v2/src/components/settings/AccountingSettingsTab.jsx`.)*

---

## 3. Baseline yang Sudah Selesai (`K1-03 B-3` — Jangan Diulang)

Pekerjaan `K1-03 B-3` berikut sudah diselesaikan pada sesi counter-audit dan lulus pengujian:
1. **Split DP PKP FIFO & Pembulatan Legal `ROUND_HALF_UP`:**
   - Backend: [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L296-L445) (`_round_half_up_ratio_sen`, `_calc_percent_of_sen`, `_resolve_dp_header_base_info`, `_plan_dp_amortization_splits`) memisahkan `dp_base_share_sen` vs `dp_vat_share_sen` secara deterministik FIFO berbasis integer sen `ROUND_HALF_UP`, dan termin terakhir yang menghabiskan sisa DP menyerap tepat `sisa_base_sen` agar saldo `akun_dp` nol bersih.
   - Frontend: [frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L23-L43) (`roundHalfUpRatioSen`, `calcPercentOfSen`, `calcCommercialTaxSen` berbasis `BigInt`) & simulasi FIFO DP (`#L360-L407`) selaras 100% dengan backend.
2. **Kunci Saklar PPN pada DP PKP:**
   - Backend (`_calculate_kwitansi_monetary` `#L214-220` & `post_contractor_billing` `#L1467-1473`) menolak `HTTP 400` jika `dp_vat_share > 0`, `ppn_enabled=False`, dan `is_pkp_effective_for_date(c, tanggal)` aktif; UI mengunci checkbox via `isLockedMandatoryPpn` & menyalakan PPN secara default untuk PKP aktif.
3. **Kejelasan Summary DP Proyek:**
   - `get_project_billing_context` (`#L710-736`, `#L829-905`) mempertahankan `total_dp_amortized_sen` sekaligus mengekspos `total_dp_amortized_base_sen`, `total_dp_amortized_vat_sen`, `total_active_dp_base_sen`, `total_active_dp_vat_sen`, dan panel UI Ringkasan Uang Muka Proyek (`#L2577-2631`).
4. **Verifikasi Terakhir:**
   - `py -m pytest tests/test_k1_03_turnover_dp_vat_and_tax_reports.py tests/test_contractor_billing_flow.py tests/test_contractor_billing_void_and_lock.py tests/test_kwitansi_tax_profile_compliance.py tests/test_w1_01_tax_base_aggregator.py -v` -> **`26 passed`**.
   - `cd frontend-v2; npm run build` (`sync_sidebar.py --check` + `vite build`) -> **sukses `exit 0` (`1.16s`)**.
   - *Catatan jujur:* Dua file uji lawas pra-pemisahan tabel `kwitansi` (`tests/test_task1_full_verification.py` dan `tests/test_tax_comprehensive_audit_closure.py`) masih gagal pada batch uji awal sebelum fix akhir karena fixture-nya masih memakai asumsi tabel `sales_invoices` untuk `kwitansi` & `DELETE tax_ledger_entries`.

---

## 4. Rincian Verbatim 6 Target Kerja Tersisa

> **Protokol Wajib Sebelum Mengedit Target Apa Pun (`AGENT_PROTOCOL.md` §1.A & §4):**
> - Kecuali untuk **`K1-02`** (yang DDL & rencananya tinggal diverifikasi ulang singkat dan 0 berkas FROZEN bila pengguna langsung memerintahkan `Perbaiki K1-02`), untuk **setiap target berikutnya (`K1-01` s.d. `K1-06`)**:
>   1. Mulai di **MODE REVIEW** (baca langsung range kode sumber asli & ekstrak DDL `CREATE TABLE` dari `migrations/runner.py`).
>   2. Pastikan berkas `FROZEN` target sudah diminta unlock ke pengguna jika perlu diedit.
>   3. Susun **Pre-Task Declaration + Schema Extraction + 5 Elemen Verbatim Planning**.
>   4. Tunggu perintah eksplisit pengguna (`Buatkan` / `Edit` / `Perbaiki` / `Laksanakan`), edit secara bedah presisi, lalu verifikasi `py -m pytest ... -v` (`BypassSandbox: true`).

---

### Target #1 (Prioritas Utama): `K1-02` (`D-3`) — Laporan Arus & Penyerapan Kas Proyek (`REP-11`, `REP-13`)

- **Module Registry (`MASTER_INDEX.txt`):** `M-505` (`routes/executive_project_cash_api.py`), `M-506` (`routes/project_cash_absorption_api.py`)
- **Domain:** `REP` (Context: `RAB`), `FE` | **Cross-Domain:** Ya (*Read-Only* membaca `OPS`, `FIN`, `SAL`, `PUR`)
- **Berkas Disentuh (0 FROZEN):**
  - `routes/project_cash_absorption_api.py`
  - `routes/executive_project_cash_api.py`
  - `frontend-v2/src/pages/ExecutiveProjectCashPage.jsx`
  - `frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx`
  - `tests/test_k1_02_project_cashflow_and_absorption.py`
- **Cacat Nyata Terverifikasi (Wajib Diperbaiki):**
  1. **Pelanggaran *Historical Cut-Off* (`project_cash_absorption_api.py` & `executive_project_cash_api.py`):**
     - `project_cash_absorption_api.py#L62`: filter status live `COALESCE(UPPER(ph.anchor_2), 'OPEN') NOT IN ('RESOLVED', 'WAITING_PAYMENT', 'VOID')` dan `ph.status = 'POSTED'` menghapus histori DP bulan Januari (`open_dp_prior_map` / `saldo_bawaan`) jika DP baru di-`RESOLVED` (`REFUND`/`FORFEIT`) atau di-`VOID` pada bulan Februari. Selain itu pada `FORFEIT`, uang tidak pernah keluar dari bank sehingga tidak boleh menghapus kas masuk proyek pada mode `all`.
     - `project_cash_absorption_api.py#L77-L87`: subquery `allocated_sen` di `_allocate_open_dp_by_project` **tidak punya batas tanggal cut-off** (`kw.tanggal` / jurnal `dp_apply.tanggal` / `si.tanggal <= end_date`), sehingga amortisasi bulan Feb menyusutkan mundur `dp_open` bulan Jan & `saldo_bawaan` Feb.
     - `project_cash_absorption_api.py#L149`: `_calc_project_dp_applied` memfilter `_dp_date_clauses` memakai `ph.tanggal` (tanggal terima DP) bukan tanggal alokasi (`COALESCE(kw.tanggal, jh_apply.tanggal, si.tanggal)`), dan tanpa pengecekan cut-off reversal tanggal efektif. Akibatnya pada `mode="monthly"` (`executive_project_cash_api.py#L188-L216`), periode Feb kehilangan DP yang diterima Jan namun diamortisasi di Feb — **hati-hati saat memperbaiki agar `curr_dp_app_sen` tidak *double-count* kas masuk baru dari DP yang sudah tercatat di `saldo_bawaan`!** (Pisahkan kas DP baru diterima di periode berjalan vs metrik pemotongan DP).
     - `project_cash_absorption_api.py#L177-L200` (`_calc_project_termin_in`) & `executive_project_cash_api.py#L312-L350` (`ap_q`): mengecek status live (`status = 'POSTED'` / `NOT IN ('VOID','DRAFT')`) tanpa mengabaikan void lintas periode (`jrev.tanggal > end_date`); serta `ap_q` hanya memfilter `pi.cost_center = ?` (melewatkan alokasi baris `purchase_invoice_lines.cost_center` saat header `NULL`/multi-proyek di `purchase_api.py#L490-L496`).
  2. **Distorsi Filter Overhead & Campur Periode `kas_keluar_riil_sen` (`executive_project_cash_api.py`):**
     - `#L53-L69, #L175-L178, #L382-L411`: filter `?cost_center=` dan `?customer_kode=` dipasang pada query awal `raw_projects` *sebelum* menghitung `total_direct_curr_all_sen`, `total_direct_prior_all_sen`, dan `active_projects_count`, sehingga memfilter 1 proyek membuat proyek tersebut seolah menanggung **100% overhead kantor**. Perbaikan: hitung portofolio & pro-rata overhead di seluruh proyek cabang dulu, baru saring hasil akhir `final_projects` & `executive_summary` (tambahkan `grand_overhead_gaji` dan `grand_overhead_ops` proyek terfilter).
     - `#L434`: dalam `mode="monthly"`, `kas_keluar_riil_sen = max(0, curr_direct - p["unpaid_ap_sen"])` mencampur biaya langsung 1 bulan (`curr_direct`) dengan hutang kumulatif (`unpaid_ap_sen`). Selaraskan menjadi basis kumulatif `(prior_direct + curr_direct) - unpaid_ap_sen` agar konsisten dengan `sisa_kas_murni_sen = saldo_nett_sen + unpaid_ap_sen`.
     - Minor cleanup proporsional: `cat.kode NOT LIKE '5%'` (`#L110, #L145`) & string literal COA/nama akun (`#L124`) bila berisiko salah klasifikasi kategori; validasi eksplisit parameter `mode`/`month` (atau tetap aman tanpa *silent wrong month*).
  3. **Kontradiksi Aritmatika UI (`ExecutiveProjectCashPage.jsx` & `ProjectCashAbsorptionPage.jsx`):**
     - `ExecutiveProjectCashPage.jsx#L237-L239`: tampilan konsolidasi memakai `summary.pool_overhead_gaji` & `pool_overhead_ops` (total pool) di atas `total_overhead: summary.grand_overhead_allocated` (sum teralokasi).
     - `ExecutiveProjectCashPage.jsx#L901-L950`: Section IV (*Forward Runway*) merender `saldo_nett` lalu dikurangi `(unpaid_ap)` menghasilkan `sisa_kas_bebas` (yang nilainya sama dengan `saldo_nett`), padahal seharusnya `sisa_kas_murni` (`Saldo Kas Fisik Sebelum Bayar Hutang Tempo`) `- unpaid_ap` `= sisa_kas_bebas` (`= saldo_nett`).
     - `ProjectCashAbsorptionPage.jsx#L81, #L120-L125, #L536-L537, #L718-L726`: default `metricMode = 'murni'` menghitung `isDanger` dari `sisa_kas_murni`, tapi saat `isDanger` aktif tetap menampilkan `p.talangan_internal` (yang berasal dari `sisa_kas_bebas`) dan menyembunyikan risiko jika `sisa_kas_murni >= 0 > sisa_kas_bebas`. Tambahkan pula keterangan jelas bahwa laporan ini hanya mengukur biaya langsung 4 Pilar lapangan (sebelum alokasi overhead kantor).
- **DITOLAK (Over-Engineering / Melanggar Prinsip User):**
  - Jangan memaksa `customer_dp` (`link_01`) wajib isi `cost_center`.
  - Jangan memaksa sisa `dp_open` atau `unpaid_ap` ditutup di laporan.
  - Jangan menghapus daftar kode COA fallback pengaman di bawah prioritas `anchor_2`/`anchor_1`.
  - Jangan mengubah logika backend `sisa_kas_bebas_sen = saldo_nett_sen` atau pipa `from_sen`.

---

### Target #2: `K1-01` (`D-1`, `D-2`, `D-4`) — Aset Tetap, Dashboard Laba Rugi, Arus Kas & Trial Balance

- **Module Registry (`MASTER_INDEX.txt`):** `M-250` (`routes/fixed_asset_api.py`), `M-501` (`routes/dashboard_api.py`), `M-502` (`gl_engine/reports.py`), `M-504` (`routes/arus_kas_api.py`)
- **Domain:** `OPS`/`AST`, `FIN`, `REP`, `FE`
- **Berkas FROZEN:** `routes\fixed_asset_api.py`, `routes\dashboard_api.py`, `gl_engine\reports.py`, `routes\report_pdf_api.py`
- **Berkas Non-Frozen:** `routes/arus_kas_api.py`, `frontend-v2/src/pages/TrialBalancePage.jsx`
- **Cacat Nyata Terverifikasi:**
  1. `routes/dashboard_api.py#L204-L208`: query `recent` & `cnt_val` tidak mengecualikan `annual_closing%` dan tidak memakai `build_report_filter` (bisa membocorkan jurnal penutupan tahunan / salah hitung void).
  2. `routes/arus_kas_api.py#L342-L398`: `_collect_kas_coa` tidak memeriksa `c.is_active = 1` maupun `ba.branch_id` pada `bank_accounts`, serta pola `if not has_taxonomy:` melewatkan akun kas dari `settings` (`akun_kas_kecil`, `akun_kas`) jika sudah ada 1 COA ber-`ROLE_CASH_PHYSICAL`; selain itu `#L36-L76, #L120-L162` belum memetakan `source_type` `'sales_invoices'`, `'kwitansi'`, `'dp_apply'`, `'dp_resolve'` (dan labelnya), `#L294` mengurutkan nominal dengan `float`, serta cek akurasi/kejujuran flag `is_verified` (`#L473-L496`).
  3. `routes/report_pdf_api.py#L63-L108` (`pdf_trial_balance`): menghilangkan kolom `saldo_awal_periode` dan `saldo_akhir` (hanya mencetak sebagian data).
  4. `gl_engine/reports.py#L106` vs `#L142`: pada mode bulanan (`month`), fallback `sa_mon` memakai `YYYY-MM` alih-alih `YYYY-01` ketika saldo awal disimpan pada bulan pembukaan tahun (`YYYY-01`).
  5. `routes/fixed_asset_api.py#L366, #L394-L396, #L445-L448`: query `depreciation_schedule` masih bergantung pada pengecekan parent `fa` tanpa guard eksplisit `branch_id = ?`, dan cakupan tes `post_depreciation` (plus perbaikan fixture `test_d1` yang memakai kode COA `'1110'` salah tipe) perlu dilengkapi.
- **DITOLAK (Over-Engineering):**
  - Jangan mengubah `routes/period_routes.py` tanpa bukti bug nyata.
  - Jangan menambah kolom/tabel DB untuk `is_verified` Arus Kas; selaraskan verifikasi terhadap mutasi kas GL yang sudah ada atau buat jelas batas metriknya.

---

### Target #3: `K1-03 Sisa` (`B-1`, `B-2`, & Void Pajak Komersial) — Omzet, PPN Komersial/Konstruksi & Append-Only Void

- **Module Registry (`MASTER_INDEX.txt`):** `M-500` (`routes/reports_api.py`), `M-502` (`gl_engine/reports.py`), `M-350` (`routes/sales_api.py`), `M-353` (`routes/direct_sales_api.py`), `M-352` (`routes/customer_dp_api.py`)
- **Domain:** `REP`, `SAL`, `FIN`/`TAX`
- **Berkas FROZEN:** `gl_engine\reports.py`, `routes\reports_api.py`, `routes\sales_api.py` *(Catatan: `contractor_billing_api.py` `B-3` SUDAH SELESAI — jangan disentuh lagi kecuali sekadar baca read-only!)*
- **Berkas Non-Frozen:** `routes/direct_sales_api.py`, `routes/customer_dp_api.py`
- **Cacat Nyata Terverifikasi:**
  1. `gl_engine/reports.py#L1404-L1420`: pada `kwitansi` bertipe `'RETENSI'` (`bruto_prestasi_sen = 0`, `dpp_sen > 0`), cabang `CASE` jatuh ke `k.dpp_sen` sehingga pencairan retensi ikut dihitung ganda ke dalam `omzet_konstruksi` & `termin_dpp`.
  2. `gl_engine/reports.py#L1097-L1140`: `commercial_tax_summary` belum mengikutsertakan `contractor_billing`, `contractor_billing_retention`, `customer_dp`, dan `customer_dp_apply`, sehingga total PPN Keluaran di ringkasan komersial tidak sinkron dengan GL PPN Keluaran.
  3. `gl_engine/reports.py#L1452-L1477, #L1582-L1589` & `routes/reports_api.py#L270, #L395-L402`: `gl_standalone_sen` dapat membocorkan jurnal reversal/forfeit/pendapatan campuran, sementara `selisih_pendapatan_gl_subledger` belum memperhitungkan `gl_standalone_sen`.
  4. `routes/sales_api.py#L976-L983, #L1410-L1413` & `routes/direct_sales_api.py#L855-L858`: saat void masih mengeksekusi **`DELETE FROM tax_ledger_entries`** secara fisik! Ini melanggar hukum kekekalan PSAK (*append-only*) dan merusak *historical cut-off* laporan pajak bulan tertutup apabila dokumen bulan `M` baru di-void pada bulan `M+1`. Ganti memakai pola entri pembalik kontra (`_void_dp_tax_ledger_reversal` seperti pada `customer_dp_api.py` + sesuaikan pembacaan di `reports_api`/`gl_engine`). Cek juga interaksi void antara `sales_invoices` + aplikasi DP jika terjadi kebuntuan alur void.
  5. `routes/sales_api.py#L1305-L1313`: pada pelunasan faktur penjualan setelah sebelumnya dipotong DP pelanggan tanpa WHT, rumus `(alokasi_sen * inv_dpp + ...) // inv_total` memotong proporsi `dpp_potongan_sen` menjadi hanya sisa tagihan sehingga mengecilkan `dpp_sen` dan membesarkan `tarif_bps` pada `tax_ledger_entries`.
- **DITOLAK (Over-Engineering):**
  - Jangan membongkar ulang `K1-03 B-3` di `contractor_billing_api.py` & `ContractorBillingPage.jsx` yang sudah terverifikasi `26/26 passed` & `vite build` sukses.
  - Jangan memodifikasi `CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen)` di `migrations/runner.py`.

---

### Target #4: `K1-04` (`B-4..B-7`) — POS/Sales PPh, Validasi Qty & Cabang, Paritas Pembulatan UI & Guard Void Stok

- **Module Registry (`MASTER_INDEX.txt`):** `M-350` (`routes/sales_api.py`), `M-353` (`routes/direct_sales_api.py`), `M-146` (`routes/inventory_api.py`)
- **Domain:** `SAL`, `INV`, `PUR`, `FE`
- **Berkas FROZEN:** `routes\sales_api.py`, `routes\inventory_api.py`, `frontend-v2\src\pages\SalesInvoicesPage.jsx`
- **Berkas Non-Frozen:** `routes/direct_sales_api.py`, `routes/inventory_return_api.py`, `frontend-v2/src/pages/DirectSalesPage.jsx`, `frontend-v2/src/utils/format.js`, `core/tax_policy.py`, `core/inventory_valuation.py`
- **Cacat Nyata Terverifikasi:**
  1. `routes/direct_sales_api.py#L432-L437` & `routes/sales_api.py#L777-L782`: mewajibkan setting `akun_pph_dibayar_dimuka` secara dini bahkan untuk faktur `PPH_FINAL` murni (plus cabang mati `PPH_FINAL_UMKM` karena `core/tax_policy.py#L46-L50` menandainya *statutory*).
  2. `routes/direct_sales_api.py#L64-L65, #L380`: model `DirectSaleLineBody.qty` belum memiliki validator `> 0` (`qty <= 0` melewati pemotongan stok di `core/inventory_valuation.py#L941`).
  3. `routes/direct_sales_api.py#L225-L240`: `_resolve_default_location` belum memfilter `branch_id = ?`.
  4. `frontend-v2/src/pages/DirectSalesPage.jsx#L373, #L1210-L1212` & `get_direct_cash_sale_detail` (`#L754-L777`): fallback kode pajak hardcoded `'PPN11'`, dan tampilan/detail tidak menyajikan rincian `total_bruto`/`total_diskon` secara lengkap. *(Saat Pre-Task Planning, tinjau secara proporsional apakah jalur POS perlu PPh UI atau PPh dikhususkan faktur B2B agar tidak over-engineering.)*
  5. `frontend-v2/src/pages/SalesInvoicesPage.jsx#L211, #L1082, #L1144-L1148` & `frontend-v2/src/utils/format.js#L97`: masih ada sisa pembulatan `Math.round((netLine * ...) / 100)` dan `%` diskon berbasis `Math.round`, serta helper `format.js` rawan *float-to-sen drift* (`1.005 * 100 + 0.5`). Samakan dengan pembantu `ROUND_HALF_UP` integer sen.
  6. `routes/inventory_api.py#L1320-L1348` (`_void_movement_core`): melewatkan dokumen retur `RETURN-` (`routes/inventory_return_api.py#L211`), mengecek literal `'STK-'` tanpa query ke tabel `inv_stocktakes` (patah bila prefix *numbering* dikustomisasi), dan salah memblokir *movement* manual yang `ref_dokumen`-nya kebetulan berawalan `'INV-'` meski tidak merujuk baris nyata di `purchase_invoices` / `sales_invoices`.
- **DITOLAK (Over-Engineering):**
  - Jangan membangun fitur baru *Sales Return / Credit Note* dalam lingkup perbaikan `DBV-87`.
  - Jangan memaksakan fitur pajak PPh rumit di kasir ritel tunai (`DirectSalesPage.jsx`) jika tidak dibutuhkan secara alur bisnis kasir POS (cukup konsistensi aturan API/UI).

---

### Target #5: `K1-05` (`C-1..C-4`) — BPJS 4-Sub-Akun, Konsolidasi Mingguan, Non-NPWP PMK 168/2023, Upah & Pajak Gaji

- **Module Registry (`MASTER_INDEX.txt`):** `M-152`, `M-154`, `M-155`, `M-157`, `M-160`, `M-166`, `M-172`, `M-174`, `M-175`
- **Domain:** `PAY`, `FIN`/`TAX`, `FE`
- **Berkas FROZEN:** `payroll\services\gaji_service.py`, `payroll\services\upah_service.py`, `payroll\services\gaji_mingguan_service.py`, `payroll\domain\pph21_calculator.py`, `payroll\repositories\worker_repo.py`, `payroll\repositories\employee_repo.py` *(plus cek `payroll\repositories\report_repo.py`)*
- **Berkas Non-Frozen:** `core/tax_settlement_service.py`, `payroll/repositories/gaji_mingguan_repo.py`, `payroll/repositories/upah_repo.py`, `routes/field_api.py`, `routes/payroll_tax_report_api.py`, `frontend-v2/src/pages/LaporanPajakGajiPage.jsx`
- **Cacat Nyata Terverifikasi:**
  1. **`C-1` (`core/tax_settlement_service.py#L618-L653` & `payroll/services/upah_service.py#L517-L519`):** Query `payroll_bpjs_results` memakai `ORDER BY line_id ASC LIMIT 1` sehingga ambigu bila satu dokumen memiliki >1 baris untuk `person_kode` yang sama; periksa pula keselarasan fallback `akun_hutang_bpjs_tk` vs 4 sub-akun ketat.
  2. **`C-2` (Konsolidasi Mingguan ke Gaji Bulanan):**
     - `payroll/services/gaji_service.py#L153-L155, #L306-L307`: `weekly_bruto` dijumlahkan tanpa filter ke `bruto_bpjs_sen` (termasuk komponen non-BPJS mingguan).
     - `post_gaji` / `put_gaji` (`#L750-L758, #L832-L841`) belum memvalidasi status `weekly_kodes` (bisa membawa Draft/Void); `del_gaji_mingguan` (`payroll/services/gaji_mingguan_service.py#L362-L364`) dapat mem-void slip mingguan yang sudah terikat `payroll_consolidation_events` aktif.
     - `routes/payroll_tax_report_api.py#L170`: risiko hitung ganda lintas bulan jika slip mingguan akhir Januari dikonsolidasi ke gaji bulanan Februari. Plus cek UI penyambungan `weekly_kodes` di `frontend-v2/`.
  3. **Non-NPWP PMK 168/2023 (`C-1..C-3`):** `gaji_service.py#L333` dan `upah_service.py#L283` menyamarkan bug dengan hardcode `npwp_ada=1`, sementara `config/seed_tax.json#L61-L65` & `payroll/domain/pph21_calculator.py#L249-L250` masih membawa/memakai `PPH21_NON_NPWP_FACTOR` `12000` (`1.2x`). Perbaiki di akar kalkulator sesuai aturan PMK 168/2023 (tarif efektif TER tidak lagi membedakan pengali 120% Non-NPWP). *(Saat Pre-Task Planning, verifikasi dulu aturan PMK 168/2023 untuk upah harian tidak tetap agar tidak memaksa rekonsiliasi Desember pegawai tetap ke tukang harian secara keliru!)*
  4. **`C-3` (`payroll/repositories/upah_repo.py#L58` & `routes/field_api.py#L153, #L170`):**
     - `upah_repo.py#L58`: bug salah kolom menyimpan `l.hari_kerja, l.hari_kerja` dua kali sehingga nilai `hari_kerja_aktual` terbuang!
     - `routes/field_api.py#L153, #L170`: `kasbon_outstanding` mengembalikan `0.0` bila `lm.worker_kode` kosong meskipun sudah di-join via nama ke `workers w`.
  5. **`C-4` & `branch_id` Profile (`routes/payroll_tax_report_api.py#L839-L847`, `worker_repo.py#L196-L228`, `employee_repo.py#L111, #L213-L227`):**
     - PDF laporan pajak payroll (`#L839-L847`) masih menghilangkan kolom `Bruto Setelah PPh 21` & `Hari Kerja` (cek juga key JSON ganda `total_netto` / `grand_total_bruto_setelah_pph21`).
     - `worker_repo` & `employee_repo` tidak menyaring `branch_id` pada `personnel_tax_profiles`.
- **DITOLAK (Over-Engineering):**
  - Jangan mengaktifkan `MINGGUAN_MURNI` pada `DBV-87` (tetap diparkir di `DBV-88` / Task 11 `docs/PARKED_TASKS.md`).
  - Jangan memaksa pegawai tidak tetap/tukang harian masuk skema perhitungan rekonsiliasi Desember Pasal 17 pegawai tetap jika bertentangan dengan desain PMK 168/2023.

---

### Target #6: `K1-06` (`A-1`, `A-2`, `A-3`) — Kanonisasi PPh 23 Dibayar Dimuka, Banner Dasar Pajak & `ntpn_billing`

- **Module Registry (`MASTER_INDEX.txt`):** `M-500` (`routes/reports_api.py`), `M-502` (`gl_engine/reports.py`), `M-006` (`routes/settings_api.py`), `M-303` (`routes/tax_api.py`), `M-350`, `M-352`, `M-353`
- **Domain:** `SYS`, `FIN`/`TAX`, `PUR`, `SAL`, `FE`
- **Berkas FROZEN:** `gl_engine\reports.py`, `routes\reports_api.py`, `frontend-v2\src\pages\DasarPajakPage.jsx` *(cek `settings_api.py`/`tax_api.py` jika perlu)*
- **Berkas Non-Frozen:** `core/tax_settlement_service.py`, `frontend-v2/src/pages/RekapPajakPage.jsx`, `frontend-v2/src/components/settings/ModulesSettingsTab.jsx`, `frontend-v2/src/components/settings/AccountingSettingsTab.jsx`
- **Cacat Nyata Terverifikasi:**
  1. **`A-1` Fallback Legacy & Duplikasi UI Settings:**
     - `gl_engine/reports.py#L1011, #L1187` dan `routes/reports_api.py#L146` belum melakukan fallback baca ke kunci legacy `akun_pph23_piutang` saat DB lama belum mengisi kunci kanonik `akun_pph_dibayar_dimuka`.
     - Duplikasi input `inv_coa_*` masih muncul di dua tab sekaligus: `AccountingSettingsTab.jsx#L479-L481` dan `ModulesSettingsTab.jsx#L158-L175`.
  2. **`A-2` Format Banner Dasar Pajak:**
     - `frontend-v2/src/pages/DasarPajakPage.jsx#L1326`: banner Poka-Yoke daftar tarif aktif masih membagi nilai *threshold* berbasis sen dengan `tarif_bp / 100` dan menampilkan akhiran `%` (mis. batas Rp 500 juta tampil `500000000%`), belum mengikuti klasifikasi Rupiah (`STATUTORY_AMOUNT_PREFIXES`).
  3. **`A-3` `ntpn_billing` di Mode Draft & Empty-String Overwrite:**
     - `frontend-v2/src/pages/RekapPajakPage.jsx#L180, #L756`: input `ntpn_billing` disembunyikan pada modal mode Draft, sehingga pengguna tidak bisa mengisinya sebelum posting meski backend mendukung.
     - `core/tax_settlement_service.py#L740`: mengirim `ntpn_billing=""` saat posting menimpa dan menghapus nilai `link_01` / NTPN yang sudah diisi pada tahap Draft.
- **DITOLAK (Over-Engineering):**
  - Jangan menghapus jejak `link_01` / catatan audit historis di settlement yang sudah di-VOID.
  - Jangan menambah kolom/tabel DDL baru untuk NTPN pada `DBV-87`.

---

## 5. Checklist Penutupan Setelah Seluruh Target (`K1-02`, `K1-01`, `K1-03 Sisa`, `K1-04`, `K1-05`, `K1-06`) Selesai

1. Jalankan seluruh suite regresi terkait secara bersih: `py -m pytest <file_test> -v` (`BypassSandbox: true`, 0 skipped/relaxed assertions).
2. Verifikasi kompilasi frontend produksi secara manual oleh pengguna: `cd frontend-v2; npm run build` (`sync_sidebar.py --check` + `vite build`).
3. Minta pengguna mengunci kembali seluruh berkas `FROZEN` melalui **`01_LOCK_AI.bat`**.
4. Bila pengguna memerintahkan **`sign off`**, susun laporan penutupan resmi di `docs/sign_offs/YYYY-MM-DD_Kelompok_1_Audit_Arsitektur.md` sesuai `AGENT_PROTOCOL.md` §8.B (mencantumkan bukti kode literal *Old vs New*).

---

## 6. Template Prompt Siap Pakai di Chat Baru

Salin dan tempel teks di bawah ini sebagai pesan pembuka di chat baru:

```text
Baca dokumen berikut secara berurutan dan ikuti aturannya secara ketat:
1. AUDIT/2026-11-14_SELF_BRIEF_COUNTER_AUDIT_LANJUTAN_DBV87.md
2. .agents/rules/AGENT_PROTOCOL.md
3. .agents/rules/ERP_DOMAIN_CONTRACTS.md
4. MASTER_INDEX.txt
5. 00_SYSTEMATRIBUT/frozen_list.txt

Aturan kerja wajib di sesi ini:
- Pegang 3 mandat utama: (1) Laporan tetap laporan (read-only observer, jangan memaksa DP terbuka / unpaid AP ditutup); (2) Saldo historis tidak boleh mundur setelah tutup buku (point-in-time cut-off & append-only void tanpa DELETE tax_ledger_entries); (3) Anti-over-engineering & ZERO DDL changes (DBV-87).
- Jangan ulangi K1-03 B-3 (ContractorBilling) karena sudah selesai & terverifikasi.
- Kerjakan bertahap One Fix, One Target mulai dari Prioritas #1 = K1-02 (D-3) karena memiliki 0 berkas FROZEN.

Tugas pertama Anda (MODE REVIEW / read-only dulu):
Tinjau ringkas verifikasi akhir target K1-02 (D-3) beserta rencana bedah presisinya, atau tanyakan konfirmasi singkat bila perlu, lalu tunggu perintah eksplisit "Perbaiki" dari saya sebelum mengedit berkas apa pun. Untuk paket berikutnya (K1-01, K1-03 Sisa, K1-04, K1-05, K1-06), selalu laporkan daftar berkas FROZEN terlebih dahulu agar saya buka via 06_UNLOCK_FOR_EDIT.bat.
```
