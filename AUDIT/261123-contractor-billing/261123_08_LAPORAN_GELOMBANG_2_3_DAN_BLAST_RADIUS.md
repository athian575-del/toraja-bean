# LAPORAN EKSEKUSI TAHAP C (GELOMBANG 2 & 3) SERTA COUNTER-AUDIT BLAST RADIUS — MODUL KWITANSI & TERMIN KONTRAKTOR

- **Tanggal Laporan:** 2026-11-23
- **Konteks Sistem:** `coffeecoGL` (`RC29-v9` / `DBV-87`)
- **Tahap:** Eksekusi Gelombang 2 & 3 + Counter-Audit Blast Radius (Bagian 1 s/d 5)
- **Referensi Seri Sebelumnya:** [261123_07_LAPORAN_EKSEKUSI_GELOMBANG_1_CONTRACTOR_BILLING.md](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/261123_07_LAPORAN_EKSEKUSI_GELOMBANG_1_CONTRACTOR_BILLING.md)

---

## 1. BASELINE INTEGRITAS DB PRODUKSI & KEBIJAKAN VERIFIKASI

### A. Integritas DB Produksi (`dbx\coffee - REMBRANDT.db`)
- **Mode Akses:** `STRICT READ-ONLY`, nol perubahan DDL (`migrations/runner.py` tetap terkunci).
- **Verifikasi SHA256:**
  ```text
  1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
  ```
- **Titik Pengecekan:** Terverifikasi identik 100% sebelum & sesudah Gelombang 2, sebelum & sesudah Gelombang 3, serta sebelum & sesudah query read-only `sqlite_master` (`sqlite3` URI `mode=ro`) pada Counter-Audit Bagian 1.

### B. Aturan Verifikasi Sesi
- Tidak membuat, mengedit, atau menjalankan file `pytest` (`.py` test).
- Verifikasi berbasis penelusuran logika kode verbatim bernomor baris, pemeriksaan pembulatan integer sen, keseimbangan jurnal, `py_compile`, pencarian teks penolakan sisa pola lama (`//` dan `'11%'`), serta `npm run build`.
- File terlarang / berstatus FROZEN (`routes/project_api.py`, `routes/settings_api.py`, `routes/sales_api.py`, `migrations/runner.py`) tidak disentuh.

---

## 2. GELOMBANG 2 — CROSS-MODULE DP PARITY (`PASSED`)

### A. Cakupan File Terotorisasi (Tepat 2 File)
1. [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py)
   - `L28`: Menambahkan `from decimal import Decimal, ROUND_HALF_UP`.
   - `L325-334`: Menambahkan helper `_round_half_up_ratio_sen` dengan pembulatan `ROUND_HALF_UP` berbasis integer sen agar identik dengan modul `contractor_billing_api.py`.
   - `L337-387`: Menambahkan helper `_resolve_dp_base_and_prev_share` dengan urutan deterministik portabel SQL (`ORDER BY pl.id ASC`), fallback berantai (`journal_lines -> link_02 -> dp_nominal_sen`), serta pembatasan langkah demi langkah terhadap `rem_dpp` sehingga bebas dari drift 1 sen maupun *floor division* (`//`).
   - `L1104-1125`: Memperbarui `_apply_dp_core` agar menggunakan helper paritas DP tersebut.
   - `L1494-1499`: Memperbarui `_resolve_dp_core` agar memakai perhitungan basis DP & PPN yang selaras.
2. [frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx)
   - Memperbarui denominator simulasi DP `PRO_RATA` dari `nilaiKontrakSen` menjadi `remainingContractBrutoSen > 0` (`L536-539` pada snapshot Gelombang 2; bergeser ke [L581-585](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L581-L585) pasca-Gelombang 3).

### B. Hasil Verifikasi Gelombang 2
- Grep operator pembagian bulat `//` pada `routes/customer_dp_api.py` (`Select-String -Path 'routes\customer_dp_api.py' -Pattern '//'`): **0 kecocokan**.
- Kompilasi sintaks Python (`py -m py_compile routes\customer_dp_api.py`): **exit 0**.
- Build frontend (`npm run build`): **`✓ built in 3.70s` (exit 0)**.
- **Status Gelombang 2:** **PASSED**.

---

## 3. GELOMBANG 3 — RETENSI PARSIAL, TARIF PPN PER TANGGAL, GUARD REVISI KONTRAK, & TERMIN NETTO RP 0

### A. Cakupan File Diubah (Tepat 3 File)
1. [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py)
2. [frontend-v2/src/api/contractor_billing.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/contractor_billing.js)
3. [frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx)

### B. Rincian Implementasi 4 Jalur Perbaikan

#### 1. Retensi Parsial
- **Backend ([routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py)):**
  - `_get_active_retention_claimed_sen` ([L385-396](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L385-L396)): Menjumlahkan `dpp_sen` (bukan `nominal_tagihan_sen`) dari dokumen `RETENSI` aktif yang terhubung ke termin induk melalui `source_kwitansi_kode`, sehingga PPN pada klaim retensi tidak menggerus kuota pokok retensi.
  - `post_retention_claim` ([L2769-3031](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2769-L3031)): Menambahkan validasi nominal klaim parsial terhadap sisa kuota retensi (`L2811-2830`) dan hanya menyetel `is_retensi_claimed = 1` pada termin induk saat `new_remaining_sen == 0` (`L2994-3004`).
  - `void_contractor_billing` ([L2145-2352](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2145-L2352)): Pada cabang `RETENSI` (`L2241-2254`), memulihkan status `is_retensi_claimed` secara dinamis dengan menghitung ulang via `_get_active_retention_claimed_sen`.
  - `list_contractor_billings` ([L2565-2672](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2565-L2672)): Melakukan batch lookup klaim retensi aktif dan mengembalikan field `retention_claimed_sen`, `retention_remaining_sen`, `retention_claim_count`, `retention_claim_kodes`, `retention_claimed_at`, serta `retention_claim_kode` per baris.
- **Frontend ([frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx)):**
  - Penambahan state `retentionNominalInput` & `retentionPpnTarifBp`, pembaruan aksi klaim retensi parsial pada baris tabel kwitansi, serta pembaruan modal klaim retensi menggunakan `CurrencyInput`.

#### 2. Tarif PPN per Tanggal (Single Source of Truth Backend + UI)
- **Latar Belakang Teknis:** Pada observasi pra-Gelombang 3, endpoint `/api/sales/tax-rates` di [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L308-L326) tidak mengurutkan `berlaku_mulai DESC` dan tidak memiliki fallback ke `settings.ppn_rate`.
- **Backend:**
  - `get_project_billing_context` ([L942-947](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L942-L947), [L1216-1221](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1216-L1221), [L1269-1275](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1269-L1275)): Menambahkan parameter query opsional `?tanggal=` yang langsung memanggil `_resolve_company_ppn_tarif_bp(c, tanggal)`.
  - `_calculate_kwitansi_monetary` ([L298-374](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L298-L374)): Saat PPN nonaktif mengembalikan tarif `0` (aman untuk entitas Non-PKP / tanggal sebelum berlaku); saat PPN aktif (`ppn_enabled`), me-resolve tarif server dan menolak override bebas `> 0` dari client (fail-closed, `L354-371`).
  - `post_contractor_billing` ([L1857-1883](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1857-L1883)) dan `post_retention_claim` ([L2833-2852](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2833-L2852)): Menegakkan resolusi tarif PPN per tanggal transaksi saat posting.
- **Frontend:**
  - [frontend-v2/src/api/contractor_billing.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/contractor_billing.js#L5-L8): Memperbarui `getProjectBillingContext(projectKode, tanggal = null)` untuk meneruskan parameter `?tanggal=`.
  - [frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx): Menambahkan `useEffect` penyegar tarif PPN berbasis tanggal untuk form utama dan modal retensi, menyinkronkan `refreshProjectContext` / `handleProjectChange` / `handleStartEditDraft`, dan menghapus seluruh hardcode teks `'11%'`.

#### 3. Guard Revisi Kontrak di POST
- **Backend ([routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1781-L1788)):** Menambahkan pemeriksaan pada `post_contractor_billing` terhadap ketidaksesuaian `draft_nilai_kontrak_sen != active_nilai_kontrak_sen` dari `cost_centers` sebelum jurnal diposting.

#### 4. Termin Netto DPP = Rp 0 (100% Tertutup DP)
- **Backend ([routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py)):**
  - `_calculate_kwitansi_monetary` ([L340](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L340)): Mengubah guard ke `dpp_sen < 0` sehingga `dpp_sen == 0` diizinkan.
  - `_first_not_none` ([L377-382](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L377-L382)), `_resolve_kwitansi_stored_totals` ([L399-423](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L399-L423)), dan `_build_receipt_context` ([L794-819](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L794-L819)): Memperbaiki pemeriksaan nilai tersimpan dari evaluasi falsy (`if not dpp_sen`) ke `is not None` / `_first_not_none` agar nilai tersimpan `dpp_sen = 0` tidak tertimpa rumus `bruto - dp_deduction - retention` (yang berisiko minus jika DP mengandung komponen PPN).
  - `post_contractor_billing`: Mengecualikan `dpp_sen == 0` pada guard DP-PPN (`L1845-1854`), memakai `force_required=(ppn_enabled_flag or ppn_sen > 0)` pada validasi NPWP (`L1889-1895`), hanya menulis baris GL Piutang Usaha (`AR`) jika `total_billing_sen > 0` (`L1907-1917`), dan menjaga guard defensif `if not journal_lines:` (`L1963-1964`).
- **Frontend ([frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx)):** Memisahkan `rawDppSen` untuk validasi `< 0` sehingga tagihan netto Rp 0 dapat diproses tanpa terblokir oleh guard nominal negatif.

### C. Hasil Verifikasi Gelombang 3
- Kompilasi sintaks Python (`py -m py_compile routes\contractor_billing_api.py`): **exit 0**.
- Grep hardcode teks `'11%'` pada `ContractorBillingPage.jsx` (`Select-String -Path 'frontend-v2\src\pages\ContractorBillingPage.jsx' -Pattern '11%'`): **0 kecocokan**.
- Build frontend (`npm run build`): **`✓ built in 3.44s` (exit 0)** menghasilkan `dist/assets/index-Dx3F5CUU.css` dan `dist/assets/index-DxjMQ__d.js`.

---

## 4. HASIL COUNTER-AUDIT BLAST RADIUS GELOMBANG 3 (BAGIAN 1 s/d 5)

Audit dilakukan secara `STRICT READ-ONLY` pasca-eksekusi Gelombang 3 untuk memverifikasi keselarasan DDL database aktual, jalur lintas modul backend, serta perilaku komponen antarmuka.

### A. Bagian 1 — Paritas DDL DBV-87 (`sqlite_master` vs `migrations/runner.py`)
- Query read-only `sqlite_master` (`mode=ro`) pada `dbx\coffee - REMBRANDT.db` untuk tabel `kwitansi` (beserta indeks `idx_kwitansi_cc`, `idx_kwitansi_cust`, `idx_kwitansi_source`) dan tabel `tax_rates` terkonfirmasi **selaras 100%** dengan definisi DDL pada [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2716-L2789) dan [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1323-L1339).
- SHA256 `dbx\coffee - REMBRANDT.db` sebelum dan sesudah pemeriksaan tetap identik: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.

### B. Bagian 2 s/d 5 — Matriks Kesiapan Lintas Modul

| Area / Modul | Lokasi Verbatim | Status | Ringkasan Temuan Audit |
|---|---|---|---|
| **Master & Deaktivasi Proyek** | [routes/project_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_api.py#L214-L283) | `AMAN` | Guard dan alur revisi proyek selaras dengan guard kontrak saat `POST`. |
| **Profitabilitas Proyek** | [routes/project_profitability_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L141-L181) | `AMAN` | Agregasi `contractor_billings` dan proteksi pembagian margin nol aman terhadap tagihan netto Rp 0 maupun retensi parsial. |
| **Cutoff Periode & Rekonsiliasi AR** | [routes/period_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py#L505-L566) | `AMAN` | Rekonsiliasi piutang menyertakan domain `kwitansi` secara konsisten. |
| **Laporan Posisi DP & Tagihan** | [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L925-L1052) | `AMAN` | Konsumsi `rep_dp_position` dan `invoiced_kwt_map` tetap akurat dengan potongan DP & klaim retensi parsial. |
| **Integrasi Penjualan / Tax Rates** | [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1364-L1403) & [L1870-1961](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1870-L1961) | `AMAN` | Domain faktur ritel terpisah bersih dari `kwitansi`; isu pengurutan `/api/sales/tax-rates` dihindari dengan endpoint konteks tanggal di modul kwitansi. |
| **Laporan Omzet Konstruksi GL** | [gl_engine/reports.py](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L1953-L1970) | `AMAN` | Fallback `bruto_prestasi_sen` / `dpp_sen` aman terhadap nilai `0`. |
| **Internal Kwitansi Kontraktor** | [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1748-L1754), [L2292-2352](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2292-L2352), [L2950](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2950), [L2959](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L2959) | `AMAN` | Alur `post_contractor_billing`, pemulihan DP saat `void_contractor_billing`, serta pencatatan klaim retensi terverifikasi konsisten. |
| **UI Pembayaran & DP Pelanggan** | [SalesPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesPaymentsPage.jsx#L107-L118), [CustomerDownPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/CustomerDownPaymentsPage.jsx#L815-L820), [format.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/utils/format.js#L85-L90) | `AMAN` | Konsumsi halaman pembayaran/DP serta utilitas `terbilangRupiah` untuk angka `0` aman tanpa regresi. |
| **UI Guard Tarif PPN Form Utama** | [ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L756-L790) & [L2199-2207](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L2199-L2207) | `BERISIKO / PERLU PERBAIKAN (Tahap C-2)` | Lihat rincian temuan di Sub-bagian C di bawah. |

### C. Temuan Terbuka (`BERISIKO / PERLU PERBAIKAN — Tahap C-2`)
- **Lokasi:**
  - `handleSaveDraft` pada [ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L756-L790)
  - Properti `disabled` tombol submit utama pada [ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L2199-L2207)
- **Akar Masalah:**
  - Tombol submit pada modal klaim retensi ([L3021](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L3021)) sudah memblokir pengajuan apabila PPN aktif namun tarif PPN belum tersedia / bernilai `<= 0`.
  - Sebaliknya, pada form utama tagihan termin, baik `handleSaveDraft` maupun status `disabled` tombol submit utama belum memeriksa kondisi `effectivePpnEnabled && (!ppnTarifBp || Number(ppnTarifBp) <= 0)`.
- **Dampak:** Apabila PPN perusahaan aktif tetapi tarif PPN untuk tanggal yang dipilih gagal ter-resolve atau bernilai `<= 0`, pengguna masih dapat menekan tombol simpan/posting dari UI (yang baru akan tertolak di backend saat validasi).

---

## 5. STATUS AKHIR & REKOMENDASI LANGKAH LANJUT

1. **Gelombang 2 (Cross-Module DP Parity):** Selesai & terverifikasi (`PASSED`).
2. **Gelombang 3 (Backend & API + DDL + Lintas Modul):** Selesai & terverifikasi `AMAN` pada seluruh jalur backend, DDL `kwitansi` / `tax_rates`, serta modul laporan terkait.
3. **Tindak Lanjut (Menunggu Otorisasi Pengguna — Tahap C-2):**
   - Menambahkan guard frontend pada `handleSaveDraft` dan tombol submit utama di [ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx) untuk kondisi `effectivePpnEnabled && (!ppnTarifBp || Number(ppnTarifBp) <= 0)` agar paritas dengan modal klaim retensi terjaga.
