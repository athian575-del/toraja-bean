# AUDIT DETAIL KEPATUHAN AKUNTANSI PSAK TERHADAP PENGATURAN PAJAK & AKUNTANSI PER MODUL
**Versi Sistem:** RC29-v9 / DBV-87 (Single Foundation Schema)  
**Tanggal Audit:** 16 November 2026  
**Standar Kepatuhan:** PSAK (1, 2, 14, 16, 24, 71, 72), PMK 164/2023 (PPN), PMK 168/2023 (PPh 21 TER), PP 58/2023, PPh 23, PPh Final PP 23/2018 / PMK 164/2023, UU Bea Meterai.  
**Metodologi:** Verbatim Code Evidence (File, Baris, Fungsi, Logika SQL/Pydantic/Context-Manager).  
**Protokol:** BACA -> AUDIT -> TULIS TEMUAN -> LANJUT ULANGI BACA MODUL BERIKUTNYA.

---

## DAFTAR PARAMETER PENGATURAN SENTRAL (Pajak & Akuntansi)
Sistem memiliki 43+ kunci konfigurasi sentral pada tabel `settings` dan `config/seed_settings.json` yang harus dipatuhi secara dinamis oleh modul transaksi:
1. **Pajak:**
   - `status_pkp` (0/1), `pkp_effective_date`, `pkp_revoked_date`, `npwp`, `ppn_rate`
   - `status_pemotong_pph21` (0/1), `dasar_pengenaan_pph`, `dasar_pengenaan_pph_upah`
   - `tax_regime` (CORPORATE_NORMAL, UMKM_PP23, NON_PKP)
   - `akun_ppn_masukan`, `akun_ppn_keluaran`
   - `akun_pph21`, `akun_beban_pph21`
   - `akun_pph23` (Hutang AP), `akun_pph23_piutang` (Uang Muka Pajak AR)
   - `akun_pph_final_umkm`, `akun_beban_pph_final_umkm`
   - `akun_beban_pph_final_konstruksi`, `akun_hutang_pph_final_konstruksi`
   - `npwp_vendor_required`, `npwp_customer_required`
2. **Akuntansi & Akun Kontrol:**
   - `akun_kas`, `akun_kas_kecil`
   - `akun_piutang`, `akun_hutang`
   - `akun_uang_muka_customer` / `akun_dp_pelanggan`, `akun_um_vendor`
   - `akun_pendapatan_utama`, `akun_pendapatan_proyek`, `akun_pendapatan_lain`
   - `inv_coa_persediaan`, `inv_coa_hpp`, `akun_beban_selisih_persediaan`, `akun_selisih_pembulatan_persediaan`
   - `akun_gaji`, `akun_hutang_gaji_employee`, `akun_kasbon_employee`, `akun_piutang_karyawan`
   - `akun_tk_langsung`, `akun_tk_borongan`, `akun_kasbon_tk`, `akun_hutang_upah_tk`
   - `akun_beban_bpjs_kes`, `akun_hutang_bpjs_kes`, `akun_beban_bpjs_tk`, `akun_hutang_bpjs_tk`
   - `akun_piutang_retensi`, `akun_rugi_pelepasan_aset`
   - `akun_laba_rugi_tahun_berjalan`, `akun_laba_ditahan`, `akun_modal_pemilik`, `akun_prive_pemilik`

---

## KELOMPOK 1: UTAMA

### 1. [MAIN-01] Dashboard
- **File Backend:** [routes/dashboard_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/dashboard_api.py#L55-L239)
- **Komponen Frontend:** [frontend-v2/src/pages/DashboardPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DashboardPage.jsx)
- **Pengaturan yang Dibaca:**
  1. `akun_piutang` (`get_setting(c, 'akun_piutang')` - Baris 63): Digunakan untuk agregasi saldo piutang usaha (AR) berjalan + saldo awal.
  2. `akun_hutang` (`get_setting(c, 'akun_hutang')` - Baris 64): Digunakan untuk agregasi saldo hutang dagang (AP) vendor berjalan + saldo awal.
  3. `akun_kas` & `akun_kas_kecil`: Dibaca via `routes/arus_kas_api.py:_collect_kas_coa` (Baris 112) bersama seluruh akun `bank_accounts` aktif.
  4. Kategori COA Dinamis: `get_pendapatan_kategori_kode(c)`, `get_beban_kategori_kode(c)`, `get_liabilitas_kategori_kode(c)` dari `coa_categories` (Baris 67–69).
- **Evaluasi Kepatuhan PSAK & Perpajakan:**
  - **PSAK 1 (Penyajian Pos Keuangan):** Perhitungan Pendapatan ($\sum \text{Kredit} - \sum \text{Debit}$), Beban ($\sum \text{Debit} - \sum \text{Kredit}$), dan Laba Bersih ($\text{Pendapatan} - \text{Beban}$) sepenuhnya mencerminkan saldo murni buku besar.
  - **PSAK 2 (Kas & Setara Kas):** Kas disajikan terpisah antara rekening bank dan kas kecil fisik, tidak mencampuradukkan kasbon/uang muka gantung.
  - **Kekebalan Jurnal Penutup (Closing Immunity):** Seluruh query mengecualikan `COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%'` (Baris 91, 104, 127, 164, 174, 187, 220), mencegah angka kinerja tahun berjalan terhapus menjadi 0 setelah tutup buku tahunan.
  - **Kepatuhan Pajak:** Dashboard tidak menghitung pajak mandiri; murni menyajikan data yang telah dibukukan oleh modul transaksi.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**. Dinamis terhadap konfigurasi COA & Settings.

---

## KELOMPOK 2: PERBANKAN & KAS

### 2. [BNK-01] Master Rekening Bank & Kas Fisik
- **File Backend:** [routes/bank_account_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/bank_account_api.py#L63-L381)
- **Komponen Frontend:** [frontend-v2/src/pages/BankAccountsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankAccountsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `assert_head_branch(c, "Master Rekening Bank")` (Baris 41, 80, 138, 240, 308, 337): Menolak manipulasi master bank dari kantor cabang (HTTP 403), mewajibkan otorisasi Kantor Pusat.
  2. `assert_leaf_coa(c, b.coa_kode, 'COA Rekening Bank')` (Baris 82, 279): Menolak akun induk, mewajibkan akun detail (leaf) aktif.
  3. Relasi Unik 1:1 COA $\leftrightarrow$ Rekening Bank: Ditegakkan via pengecekan duplikasi `SELECT kode FROM bank_accounts WHERE coa_kode=? AND is_active=1` (Baris 88–92, 280–285).
  4. Imutabilitas Transaksional (Kekekalan Jejak Audit): COA dan nomor rekening terkunci permanen jika sudah memiliki riwayat mutasi di `bank_statements` (Baris 254–264, 315–321).
- **Evaluasi Kepatuhan PSAK & Perpajakan:**
  - **PSAK 1 & PSAK 71:** Memastikan sub-ledger kas/bank terisolasi per rekening fisik dengan kode akun GL unik, memungkinkan rekonsiliasi bank deterministik.
  - **Auto-Provisioning COA Anak:** Endpoint `/bank/accounts/with-coa` secara atomik meng-generate kode anak sesuai aturan `coa_parser.generate_next_child_code` dan otomatis mematikan status leaf dari akun induk (`is_leaf = 0`) (Baris 185).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

### 3. [BNK-04] Kas Masuk (KM) & [BNK-05] Kas Keluar (KK)
- **File Backend:** [routes/transactions_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L21-L434), [core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L73-L200), [validation_engine/rules.py](file:///c:/Users/athia/Documents/00CEPLOK%201/validation_engine/rules.py#L27-L153)
- **Komponen Frontend:** [frontend-v2/src/pages/KasMasukPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasMasukPage.jsx), [frontend-v2/src/pages/KasKeluarPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKeluarPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `check_period_lock(c, b.tanggal)` (Baris 339): Penguncian periode akuntansi aktif mencegah posting transaksi tanggal lampau/tutup buku.
  2. Sub-ledger Integrity Guard (`validation_engine/rules.py:check_subledger` - Baris 85–139):
     - Membaca dinamis dari `settings`: `akun_um_vendor`, `akun_uang_muka_customer`, `akun_kas_kecil`, `akun_piutang`, `akun_hutang`.
     - Melakukan traversal pohon COA `_is_same_or_descendant` untuk mendeteksi turunan akun kontrol.
     - Jika baris menyentuh `akun_piutang` / `akun_uang_muka_customer` $\rightarrow$ Wajib mengisi `customer_kode` (V-04).
     - Jika baris menyentuh `akun_hutang` / `akun_um_vendor` $\rightarrow$ Wajib mengisi `vendor_kode` (V-04).
     - Jika baris menyentuh `akun_kas_kecil` $\rightarrow$ Wajib mengisi `employee_kode` / `worker_kode` (V-04).
  3. Direction Guardrail (Arah Kas):
     - Kas Masuk (KM): Debit Kas/Bank, Kredit Akun Lawan.
     - Kas Keluar (KK): Kredit Kas/Bank, Debit Akun Beban/Lawan.
  4. Void Protocol & Kepatuhan PSAK 25:
     - Dilarang `DELETE` fisik; pembatalan menerbitkan Jurnal Pembalik resmi (`REV-...`).
     - Jika pembatalan melintasi tahun fiskal (`orig_year != current_year`), akun Beban/Pendapatan otomatis dialihkan ke `akun_laba_ditahan` sesuai PSAK 25 (Baris 157–196).
  5. Standar Dokumen Cetak Kasir:
     - Menyediakan Interactive Preview (`render_business_document`, format A5 Landscape / Bukti Kas Masuk & Bukti Kas Keluar) sebelum cetak fisik.
     - Audit jejak cetak (`render_and_record_document`) mencatat nomor salinan (*copy_no*), identitas user Zero-Trust L3, dan stempel DRAFT / POSTED / VOID.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**. Dinamis terhadap konfigurasi akun kontrol dan aturan periode.

---

### 4. [BNK-06] Kas Belanja (Pengambilan Kas Belanja & SPJ) & [BNK-08] Laporan Kas Belanja
- **File Backend:** [routes/petty_cash_api.py](file:///c:/Users/athia\Documents\00CEPLOK%201\routes\petty_cash_api.py#L32-L1419)
- **Komponen Frontend:** [frontend-v2/src/pages/KasKecilPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKecilPage.jsx), [frontend-v2/src/pages/KasKecilLaporanPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKecilLaporanPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `require_setting(c, 'akun_kas_kecil', 'Kas Kecil')` (Baris 943, 1400): Akun kontrol Aset Lancar / Piutang Uang Muka Belanja Operasional Pemegang.
  2. `_resolve_source_coa` (Baris 138–179): Membaca `require_setting(c, 'akun_kas', 'Kas')` atau menvalidasi rekening bank terdaftar (`bank_accounts.coa_kode`) sebagai akun sumber kredit pencairan.
  3. `assert_active_cost_center(c, cost_center)` (Baris 15): Menolak pembebanan belanja nota SPJ ke proyek/cost center yang sudah Non-Aktif/Selesai (HTTP 400).
  4. Aturan Sub-Ledger Personil (V-04): Setiap pencairan dan SPJ wajib menyertakan identitas tepat satu personil (`pemegang_employee_kode` XOR `pemegang_worker_kode`).
- **Evaluasi Kepatuhan PSAK & Sistemik:**
  - **PSAK 1 (Pengakuan Beban Akrual):** Pencairan kas belanja tidak mendebet beban secara prematur (*Zero Premature Expense*); pencairan mendebet akun kontrol uang muka (`akun_kas_kecil`). Beban riil baru didebet saat SPJ nota belanja diakui.
  - **Financial Fungibility & Auto-Drain:** Menerapkan mekanisme spill-over multi-dokumen (Baris 1365–1398), di mana nota SPJ yang melampaui 1 dokumen pencairan otomatis memotong sisa saldo dokumen aktif lainnya milik personil terkait tanpa macet di UI.
  - **Anti-Distorsi Saldo (BNK-08):** Perhitungan sisa saldo pemegang menyajikan `sisa_saldo_global` all-time (Baris 503–515) di samping saldo periode tanggal, memastikan saldo kas belanja riil yang mengambang di tangan pemegang tidak tersembunyi oleh filter tanggal.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

### 5. [BNK-02] Import Mutasi Bank, [BNK-03] Review Staging & Posting, dan [BNK-07] Rekonsiliasi Bank
- **File Backend:** [banking/routes/bank_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/routes/bank_api_router.py#L64-L855), [core/reconciliation_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L41-L540)
- **Komponen Frontend:** [frontend-v2/src/pages/BankImportPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankImportPage.jsx), [frontend-v2/src/pages/BankStatementsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankStatementsPage.jsx), [frontend-v2/src/pages/BankReconciliationPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankReconciliationPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `check_period_lock(c, bank_line["tanggal"])`: Memastikan penyesuaian instan (*quick adjust*) dan finalisasi rekonsiliasi menolak periode yang sudah terkunci.
  2. Resolusi Akun Kas/Bank: Mengambil `bank_accounts.coa_kode` secara dinamis sesuai rekening bank yang dipilih, menjamin jurnal terhubung ke buku besar kas/bank yang sah.
  3. Validasi Akun Lawan Penyesuaian (`contra_coa_kode`): Wajib akun aktif dan leaf di COA.
- **Evaluasi Kepatuhan PSAK & Perpajakan:**
  - **PSAK 71 & Konvensi Dua Arah (Timing Inversion Protection):**
    - Mutasi Bank `CR` (Uang Masuk rekening koran) $\rightarrow$ Bank bertambah di **DEBET**, Pendapatan/Lawan di **KREDIT**.
    - Mutasi Bank `DB` (Uang Keluar rekening koran) $\rightarrow$ Beban/Lawan di **DEBET**, Bank berkurang di **KREDIT**.
    - Sistem secara presisi mengonversi perspektif perbankan (liabilitas bank terhadap nasabah) menjadi perspektif entitas (aset perusahaan) tanpa terbalik.
  - **PSAK 1 & Pengendalian Internal (Segregation of Duties):**
    - `finalize_bank_reconciliation` menolak keras jika pembuat sama dengan penyetuju (`preparer.casefold() == approver.casefold()`).
    - Laporan rekonsiliasi 2 kolom wajib seimbang (`difference == 0`) sebelum status periode dapat disahkan (*Finalized*).
  - **Kepatuhan Pajak Bunga Bank & PPh Final Pasal 4 ayat (2):**
    - Biaya administrasi bank dan potongan PPh Final atas bunga bank diakui melalui mekanisme *Quick Adjustment* yang secara atomik mengikat mutasi baris bank dengan jurnal GL penyesuaian.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 3: PEMBELIAN & HUTANG

### 6. [OPS-07] Master Vendor
- **File Backend:** [routes/partner_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/partner_api.py#L79-L215)
- **Komponen Frontend:** [frontend-v2/src/pages/VendorsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/VendorsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `assert_head_branch(c, "Vendor")` (Baris 108, 151, 179): Menegakkan sentralisasi master vendor eksklusif di Kantor Pusat (HTTP 403 jika dicoba dari Cabang).
  2. `is_valid_npwp(b.npwp)` (Baris 118, 154): Validasi format fail-closed 15 digit (NPWP lama) atau 16 digit (NIK baru DJP).
  3. Konfigurasi Pajak & Termin: Menampung status `is_pkp` vendor, `default_wht_jenis` (PPH_23, PPH_FINAL), `payment_term_kode` (jatuh tempo kredit), dan `default_coa_kode`.
  4. Proteksi Subledger Permanen: Vendor yang memiliki riwayat GL, invoice AP, order PO, atau mutasi bank dilarang dihapus (`can_delete == False`).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 7. [PUR-05] Purchase Orders (PO)
- **File Backend:** [routes/purchase_order_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_order_api.py#L31-L154)
- **Komponen Frontend:** [frontend-v2/src/pages/PurchaseOrdersPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseOrdersPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `check_period_lock(c, payload.tanggal)` (Baris 92): Menolak PO pada tanggal periode terkunci.
  2. `assert_active_cost_center(c, cc_kode)` (Baris 119): Menolak penerbitan PO untuk proyek yang sudah Non-Aktif/Selesai.
  3. Integritas Akuntansi (Zero GL Impact): Dokumen PO berstatus operasional/komitmen logistik (`status='DRAFT'`), **TIDAK memicu jurnal akuntansi (Zero GL Impact)** sebelum barang/faktur diterima sah.
  4. PO-Match Tracking: Menghitung konsumsi kuantitas kumulatif dan deviasi harga PO vs Faktur Pembelian riil (`get_po_consumption`, `get_po_item_variance`).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 8. [PUR-02] Faktur Pembelian (AP) & [PUR-04] Pelunasan Hutang Usaha (Payment Out)
- **File Backend:** [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L98-L600)
- **Komponen Frontend:** [frontend-v2/src/pages/PurchaseInvoicesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx), [frontend-v2/src/pages/PurchasePaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchasePaymentsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `require_setting(c, 'akun_hutang', 'Hutang Dagang')`: Akun kontrol liabilitas AP di Neraca.
  2. `assert_partner_tax_compliance(c, 'vendor', b.vendor_kode)`: Menegakkan kewajiban NPWP vendor jika `npwp_vendor_required == '1'`.
  3. Evaluasi Pajak Dinamis Berdasarkan Profil Entitas (`is_pkp_effective_for_date`):
     - **Jika Perusahaan Non-PKP:** PPN Masukan dari vendor **DILARANG** dikreditkan ke akun Neraca; sistem otomatis **mengkapitalisasi/menyerap (absorb)** PPN tersebut ke dalam harga pokok persediaan atau beban operasional (`absorb_sen += t_sen`).
     - **Jika Perusahaan PKP:** PPN Masukan dicatat di DEBET akun Pajak Dibayar Dimuka (`akun_ppn_masukan`).
  4. Pemotongan PPh Vendor (Withholding Tax PPh 23 / PPh Final):
     - Divalidasi via `assert_purchase_tax_liability_coa(c, tax_coa)`: Menjamin akun pemotongan wajib Liabilitas murni (Neraca, Normal KREDIT, non-ekuitas).
     - Hutang bersih vendor otomatis dikurangi potongan PPh ($\text{Hutang Vendor} = \text{DPP} + \text{PPN} - \text{PPh Withholding}$).
  5. Resolusi Akun Persediaan vs Beban Proyek:
     - Item bertipe `JASA` atau dialokasikan ke `cost_center` Proyek $\rightarrow$ langsung didebet ke COA Beban/HPP Proyek.
     - Item fisik non-proyek $\rightarrow$ didebet ke Aset Persediaan (`resolve_inventory_item_coa(c, cat, target='PERSEDIAAN')`) per PSAK 14.
  6. Pelunasan Hutang (`PUR-04`):
     - Mendebet `akun_hutang` dan mengkredit Kas/Bank, mewajibkan verifikasi sisa hutang terbuka (*Anti-Overpayment Guard*).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**. Sangat presisi membedakan rezim PKP vs Non-PKP sesuai UU HPP & PSAK.

### 9. [REP-06] Kartu Hutang Vendor & [REP-12] Mutasi Stok & Pengadaan
- **File Backend:** `routes/reports_api.py`, `routes/material_procurement_report_api.py`
- **Komponen Frontend:** `KartuHutangPage.jsx`, `MaterialProcurementReportPage.jsx`
- **Evaluasi Kepatuhan PSAK:**
  - **PSAK 1 (Sub-Ledger Reconciliation):** Kartu hutang menyajikan mutasi kronologis saldo awal + faktur masuk (Kredit) - pelunasan kas (Debet) = saldo akhir per vendor, yang rekonsiliatif 100% dengan total saldo akun `akun_hutang` di Buku Besar.
  - **Audit Pengadaan Fisik (REP-12):** Mengaudit komparasi kuantitas yang ditagihkan di faktur vendor terhadap kuantitas mutasi riil penerimaan barang di gudang.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 4: PENJUALAN & PIUTANG

### 10. [OPS-01] Klien & Proyek
- **File Backend:** [routes/partner_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/partner_api.py#L218-L350), [routes/project_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_api.py#L34-L60)
- **Komponen Frontend:** [frontend-v2/src/pages/ClientsProjectsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ClientsProjectsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `assert_head_branch(c, "Customer")` & `assert_head_branch(c, "Proyek")`: Otorisasi terpusat di Kantor Pusat.
  2. `is_valid_npwp(b.npwp)`: Validasi format NPWP/NIK (15 atau 16 digit).
  3. Status & Proteksi Integritas: Cost center / proyek memiliki status `'Aktif'` vs `'Non-Aktif'`. Pelanggan yang memiliki riwayat GL, tagihan piutang, pesanan penjualan, atau proyek tidak dapat dihapus.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 11. [OPS-02] Penjualan Komersial (Faktur PJ)
- **File Backend:** [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L464-L820)
- **Komponen Frontend:** [frontend-v2/src/pages/SalesInvoicesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesInvoicesPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `require_setting(c, 'akun_piutang', 'Piutang Usaha')` (Baris 732): Ditegakkan wajib akun Neraca (Aset Lancar) bertipe leaf dan bersaldo normal Debit (Baris 738–748).
  2. `assert_partner_tax_compliance(c, 'customer', b.customer_kode)` (Baris 493): Menolak transaksi jika setting `npwp_customer_required == 'true'` namun pelanggan tidak memiliki NPWP/NIK valid.
  3. `assert_pkp_effective_for_date(c, b.tanggal)` (Baris 210): PPN Keluaran ditolak keras (HTTP 400) jika perusahaan belum berstatus PKP atau tanggal transaksi berada di luar rentang SK Pengukuhan PKP (PMK 164/2023).
  4. Pemungutan PPN Keluaran: Membaca `require_setting(c, 'akun_ppn_keluaran', 'PPN Keluaran')` (Baris 768) di posisi KREDIT.
  5. Pemotongan PPh Penjualan (PPh Withholding):
     - Membaca `akun_beban_pph_final_konstruksi`, `akun_beban_pph_final_umkm`, atau `akun_pph_dibayar_dimuka`/`akun_pph23_piutang`.
     - Divalidasi via `assert_tax_withholding_coa`: PPh Final wajib Beban (PL Debet), sedangkan PPh 23 wajib Aset Lancar / Uang Muka Pajak (BS Debet).
  6. Penjurnalan Persediaan & HPP Otomatis (PSAK 14):
     - Memanggil `execute_invoice_inventory_flow(direction='OUT')`.
     - Mendebet `coa_hpp` dan mengkredit `coa_persediaan` berbasis unit cost riil Moving Weighted Average (MWA). Item JASA dilewati secara otomatis (*Zero Inventory Movement*).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 12. [SAL-DP] Uang Muka Pelanggan (Customer DP PSAK 72)
- **File Backend:** [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L58-L250)
- **Komponen Frontend:** [frontend-v2/src/pages/CustomerDownPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/CustomerDownPaymentsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `_get_customer_dp_account(c)` (Baris 204–219): Membaca `akun_uang_muka_customer` atau `akun_dp_pelanggan` dari Settings.
  2. `_assert_dp_coa_is_liability(c, kode)` (Baris 222–236): Mewajibkan akun DP bertipe **Liabilitas di Neraca (`report_type='BS'`, `normal_balance='K'`)**, menolak pengakuan prematur uang muka sebagai pendapatan.
  3. Kepatuhan PSAK 72: Penerimaan kas uang muka diakui sebagai Liabilitas Kontrak (Kredit). Pengakuan pendapatan ditangguhkan hingga barang/jasa diserahkan melalui mekanisme amortisasi alokasi DP ke faktur tagihan (`ApplyDPBody`).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 13. [SAL-04] Kwitansi & Termin Proyek (Contractor Billing)
- **File Backend:** [routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L61-L200)
- **Komponen Frontend:** [frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Pemisahan Domain Tabel Mandiri: Disimpan eksklusif di tabel fisik `kwitansi` (bebas polusi ke `sales_invoices`).
  2. Resolusi Akun Pendapatan Proyek: Mengambil dari `cost_centers.anchor_1` atau fallback ke `akun_pendapatan_proyek` / `akun_pendapatan_utama`.
  3. Potongan Retensi 5%: Dialokasikan ke akun `akun_piutang_retensi` (Aset Lancar Piutang Retensi).
  4. Amortisasi Uang Muka Kontraktor: Memotong saldo DP secara pro-rata atau fixed amount, mendebet akun Liabilitas DP dan mengkredit pendapatan/piutang secara seimbang.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 14. [SAL-05] Penjualan Kas / POS Langsung (Direct Cash Sales)
- **File Backend:** [routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L59-L250)
- **Komponen Frontend:** [frontend-v2/src/pages/DirectSalesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DirectSalesPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Penjualan Tunai Atomik: Seketika mendebet Kas/Bank dan mengkredit Penjualan + PPN Keluaran.
  2. Bypass Piutang Usaha: Status invoice langsung `LUNAS` (`anchor_1='DIRECT_CASH'`), mencegah timbulnya piutang semu di kartu piutang pelanggan.
  3. Otomasi Stok & HPP: Memotong kuantitas stok fisik dan menjurnal HPP debet serta Persediaan kredit secara simultan.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 15. [SAL-03] Penerimaan Penjualan (Payment In) & [REP-05] Kartu Piutang, [REP-10] Posisi DP
- **File Backend:** [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L94-L173), [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py), [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py)
- **Komponen Frontend:** [frontend-v2/src/pages/SalesPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SalesPaymentsPage.jsx), [frontend-v2/src/pages/KartuPiutangPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KartuPiutangPage.jsx), [frontend-v2/src/pages/DpPositionReportPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DpPositionReportPage.jsx)
- **Evaluasi Kepatuhan PSAK & Perpajakan:**
  - **Prinsip Anti-Mutasi Omzet Surut (Cut-Off Akuntansi):** Penerimaan pelunasan piutang yang menyertakan potongan PPh 23 bukti potong dari pelanggan dicatat pada periode berjalan sebagai pendebetan Kas + Uang Muka Pajak PPh 23 dan pengkreditan Piutang Usaha, **DILARANG MERUBAH** omzet kotor faktur penjualan masa sebelumnya.
  - **Subledger AR & DP Reconciled:** Kartu piutang dan laporan posisi DP menyajikan mutasi bruto, amortisasi, bukti potong, dan sisa saldo berjalan secara transparan dan terisolasi per pelanggan.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 5: INVENTORI & LOGISTIK

### 16. [INV-01] Master Item, [INV-02] Kategori Barang, dan [INV-05] Master Gudang
- **File Backend:** [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L58-L500)
- **Komponen Frontend:** [frontend-v2/src/pages/InventoryItemsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryItemsPage.jsx), [frontend-v2/src/pages/InventoryCategoriesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryCategoriesPage.jsx), [frontend-v2/src/pages/InventoryLocationsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryLocationsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `assert_head_branch(c, "Master Item")` & `assert_head_branch(c, "Kategori Inventori")`: Master katalog logistik dikunci eksklusif di Kantor Pusat.
  2. Proteksi Validasi COA Kategori (`_assert_valid_inventory_coa` - Baris 69–86): Menolak keras jika akun Kas, Bank, atau Piutang didaftarkan sebagai COA Persediaan.
  3. Hirarki Resolusi Akun: Menampung `coa_persediaan_kode`, `coa_hpp_kode`, dan `coa_penjualan_barang_kode` per kategori barang. Jika kosong, sistem otomatis fallback dinamis ke pengaturan sentral `inv_coa_persediaan`, `inv_coa_hpp`, dan `akun_pendapatan_utama`.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 17. [INV-03] Mutasi Barang & [INV-04] Stock Opname
- **File Backend:** [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1045-L1850), [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py)
- **Komponen Frontend:** [frontend-v2/src/pages/InventoryMovementsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryMovementsPage.jsx), [frontend-v2/src/pages/InventoryStocktakePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryStocktakePage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `check_period_lock(c, tgl_transaksi)`: Menolak mutasi fisik atau opname pada periode yang terkunci.
  2. **JASA Bypass Inventori (Baris 1114–1119):** Item dengan klasifikasi `jenis = 'JASA'` ditolak keras dari mutasi stok gudang fisik (`HTTP 400`), mencegah inflasi saldo kuantitas inventori atas jasa konsultasi/borongan.
  3. **Valuasi Moving Weighted Average (MWA) PSAK 14:** Nilai persediaan keluar (`apply_issue` / `issue_value`) dihitung otomatis berdasarkan saldo nilai dan kuantitas rata-rata bergerak tertimbang di tabel `inv_valuation_balances`.
  4. Penjurnalan Selisih Stock Opname:
     - Divalidasi saat pengesahan fisik (`/stocktakes/{kode}/post`).
     - Selisih fisik vs sistem dijurnal secara atomik: mendebet/mengkredit akun `coa_persediaan` dan akun lawan `akun_beban_selisih_persediaan` / `akun_selisih_pembulatan_persediaan` (Laba Rugi).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 6: KONSTRUKSI & RAB

### 18. [RAB-01] Estimasi RAB (AHS Proyek)
- **File Backend:** [rab/routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/routes.py#L16-L80)
- **Komponen Frontend:** [frontend-v2/src/pages/RabPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RabPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Perencanaan Biaya Plafon: Mengelola AHS (Analisa Harga Satuan pekerjaan), satuan, koefisien bahan, alat, dan upah tenaga kerja.
  2. Kepatuhan Akuntansi (Zero GL Impact): Dokumen estimasi dan persetujuan versi RAB berstatus murni manajerial perencanaan (*Budgetary Control*), **tidak memicu mutasi jurnal ke Buku Besar**. Realisasi biaya baru dibukukan saat faktur pembelian, mutasi gudang, atau SPJ upah diterbitkan sah.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 19. [REP-11] Pemantauan Kas & [REP-13] Cockpit Laba Kas Proyek (Eksekutif)
- **File Backend:** [routes/project_cash_absorption_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_cash_absorption_api.py#L20-L60), [routes/executive_project_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/executive_project_cash_api.py#L28-L60)
- **Komponen Frontend:** [frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx), [frontend-v2/src/pages/ExecutiveProjectCashPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ExecutiveProjectCashPage.jsx)
- **Evaluasi Kepatuhan PSAK & Sistemik:**
  - **PSAK 1 (Pengukuran Kinerja Segmen Proyek):** Mengelompokkan penyerapan biaya langsung ke dalam 4 Pilar Beban Konstruksi baku:
    - Bahan & Material (`PILAR_BAHAN`)
    - Upah Tukang & Lapangan (`PILAR_UPAH`)
    - Subkontraktor (`PILAR_SUBKON`)
    - Operasional Proyek (`PILAR_OPS`)
  - **Harmonisasi Arus Kas Riil (Cash-Basis Cockpit):** Merekonsiliasi penerimaan kas bersih (Kwitansi Termin + DP Masuk) terhadap pengeluaran kas riil untuk menyajikan Laba Kas Bersih berjalan (*Executive Cash Margin*) per proyek.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 7: SDM & PENGGAJIAN

### 20. [PAY-10..12] Master Personalia (Karyawan, Tukang, Grup & Mandor)
- **File Backend:** [payroll/services/employee_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/employee_service.py), [payroll/services/worker_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/worker_service.py), [payroll/services/group_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/group_service.py)
- **Komponen Frontend:** [frontend-v2/src/pages/EmployeesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/EmployeesPage.jsx), [frontend-v2/src/pages/WorkersPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/WorkersPage.jsx), [frontend-v2/src/pages/LaborGroupsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LaborGroupsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Sentralisasi Otorisasi Kantor Pusat: Master data SDM wajib dikelola di Kantor Pusat.
  2. Kelengkapan Status Fiskal: Mewajibkan `status_ptkp` (TK/0, K/0 s/d K/3) untuk klasifikasi Tarif Efektif Rata-Rata (TER) PPh 21 Kategori A, B, atau C sesuai PMK 168/2023.
  3. Konfigurasi Kepesertaan BPJS: Menampung status `ikut_bpjs_kes`, `ikut_bpjs_tk`, dan `kelas_risiko_jkk` (Tingkat Risiko 1 s/d 5: 0.24% s/d 1.74%).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 21. [PAY-01..03] Operasional Gaji & Upah (Upah Lapangan, Gaji Kantor, Gaji Mingguan)
- **File Backend:** [payroll/services/gaji_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py#L23-L200), [payroll/services/upah_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py), [payroll/services/gaji_mingguan_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py)
- **Komponen Frontend:** [frontend-v2/src/pages/UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx), [frontend-v2/src/pages/GajiKantorPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GajiKantorPage.jsx), [frontend-v2/src/pages/GajiMingguanPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GajiMingguanPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `is_pph21_withholder(c)`: Membaca status `status_pemotong_pph21`. Jika entitas Non-Pemotong, pemotongan PPh 21 otomatis dinolkan.
  2. Dasar Pengenaan Pajak & Iuran:
     - `dasar_pengenaan_pph`: Membaca komponen pembentuk bruto pajak (Gaji Pokok, Tunjangan Jabatan, dsb.).
     - `dasar_pengenaan_bpjs`: Membaca komponen dasar upah iuran BPJS dengan penegakan Upah Maksimum (*Wage Cap* BPJS Kes Rp 12.000.000 & BPJS TK JP Rp 10.042.300).
  3. Penjurnalan Akrual Gaji Sesuai PSAK 24:
     - **Beban Gaji (Debet):** `akun_gaji` (Kantor) atau `akun_tk_langsung` / `akun_tk_borongan` (Lapangan).
     - **Beban BPJS Pemberi Kerja (Debet):** `akun_beban_bpjs_kes`, `akun_beban_bpjs_tk_jht`, `akun_beban_bpjs_tk_jp`, `akun_beban_bpjs_tk_jkk`, `akun_beban_bpjs_tk_jkm`.
     - **Hutang BPJS (Kredit):** Menggabungkan porsi pekerja + porsi pemberi kerja ke `akun_hutang_bpjs_kes` dan `akun_hutang_bpjs_tk_*`.
     - **Hutang PPh 21 (Kredit):** `akun_pph21`.
     - **Pemotongan Kasbon (Kredit):** `akun_kasbon_employee` / `akun_kasbon_tk`.
     - **Hutang Bersih Gaji/Upah (Kredit):** `akun_hutang_gaji_employee` / `akun_hutang_upah_tk`.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 22. [PAY-04] Kasbon & [PAY-13] Pembayaran Payroll
- **File Backend:** [payroll/services/kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py), [payroll/routes/payroll_payment_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_payment_router.py)
- **Komponen Frontend:** [frontend-v2/src/pages/KasbonPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasbonPage.jsx), [frontend-v2/src/pages/PayrollPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PayrollPaymentsPage.jsx)
- **Evaluasi Kepatuhan PSAK & Sistemik:**
  - **Financial Fungibility & Auto-Drain Kasbon:** Pelunasan pinjaman karyawan otomatis memotong saldo hutang kasbon berjalan secara bertingkat (*multi-document spill-over*), mencegah kemacetan akibat penguncian nomor referensi tunggal.
  - **Bebas Premature Cash Deduction (PAY-13):** Pembayaran gaji staf/pekerja tidak memotong kas langsung saat lembar gaji dirancang; pembayaran kasir dilakukan via modul `PAY-13` yang mendebet akun Liabilitas `akun_hutang_gaji_employee` / `akun_hutang_upah_tk` dan mengkredit akun Kas/Bank yang dipilih.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 8: ASET TETAP

### 23. [AST-01] Daftar Aset & [AST-02] Kategori Aset & Jadwal Penyusutan
- **File Backend:** [routes/fixed_asset_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L57-L200)
- **Komponen Frontend:** [frontend-v2/src/pages/AsetDaftarPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AsetDaftarPage.jsx), [frontend-v2/src/pages/AsetKategoriPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AsetKategoriPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Otorisasi Sentralisasi: Kategori aset hanya dapat dibuat/diedit oleh Kantor Pusat (`get_head_branch_id(c)`).
  2. Kategori Aset Menampung 3 COA Wajib:
     - `coa_kode`: Aset Tetap (Neraca Aset).
     - `coa_akumulasi`: Akumulasi Penyusutan (Neraca Kontra-Aset).
     - `coa_beban`: Beban Penyusutan (Laba Rugi).
     - Seluruhnya divalidasi via `assert_leaf_coa`.
  3. Pelepasan Aset (Disposal) Membaca Akun Sentral:
     - Membaca dinamis `akun_rugi_pelepasan_aset` dari tabel `settings`.
     - Jika kosong, sistem menolak keras proses disposal (HTTP 400).
- **Evaluasi Kepatuhan PSAK:**
  - **PSAK 16 (Aset Tetap & Depresiasi):**
    - Penyusutan berkala menjurnal Debet Beban Penyusutan (`coa_beban`) dan Kredit Akumulasi Penyusutan (`coa_akumulasi`) secara periodik per aset.
    - Pelepasan aset (Disposal) menghapus nilai perolehan historis dari akun aset (Kredit), membalik akumulasi penyusutan yang telah terbentuk (Debet), dan membebankan sisa nilai buku ke `akun_rugi_pelepasan_aset` (Debet) secara zero-sum seimbang mutlak.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 9: KEUANGAN & AKUNTANSI

### 24. [OPS-04] Master COA & [OPS-05] Export / Import COA
- **File Backend:** [routes/coa_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/coa_api.py#L27-L100)
- **Komponen Frontend:** [frontend-v2/src/pages/COAPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/COAPage.jsx), [frontend-v2/src/pages/CoaSetupPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/CoaSetupPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `assert_head_branch(c, "Format COA")` (Baris 85): Format COA dan struktur bagan akun hanya dapat diatur oleh Kantor Pusat.
  2. Proteksi Imutabilitas Format Terkunci: Struktur digit (category, parent, child length) yang sudah berstatus `is_locked = 1` dikunci permanen untuk menjaga integritas historis buku besar (Baris 87–93).
  3. Universal COA Architecture: Bagan akun berlaku seragam untuk seluruh cabang (*Universal Single Truth*), bebas dari filter cabang kaku pada keaktifan akun.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 25. [FIN-02] Jurnal Umum, [FIN-04] Saldo Awal, dan [FIN-03] Audit Trail
- **File Backend:** [routes/transactions_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py), [core/journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py), [routes/saldo_awal_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py), [routes/audit_trail_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/audit_trail_api.py)
- **Komponen Frontend:** [frontend-v2/src/pages/GeneralJournalPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GeneralJournalPage.jsx), [frontend-v2/src/pages/SaldoAwalPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SaldoAwalPage.jsx), [frontend-v2/src/pages/AuditTrailPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AuditTrailPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Hukum Keseimbangan Jurnal Mutlak: $\sum \text{Debit} == \sum \text{Kredit}$ dengan toleransi Rp 0.00 (`BALANCE_TOLERANCE = 0`). Selisih 1 sen sekalipun ditolak gagal (V-01).
  2. Proteksi Modul Otomatis (Operational Boundary Guard): Jurnal yang berasal dari modul operasional (`PJ`, `AP`, `KM`, `KK`, `INV`, `PAY`) ditolak keras jika hendak dibatalkan dari Jurnal Umum manual; pembatalan wajib dilakukan langsung dari modul penerbit asal.
  3. Pembatalan Lintas Tahun Buku Sesuai PSAK 25: Membaca `require_setting(c, 'akun_laba_ditahan', 'Laba Ditahan')`. Akun beban/pendapatan tahun sebelumnya otomatis dialihkan ke Laba Ditahan.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 26. [REP-01..04] Laporan Keuangan PSAK 1 & [REP-CF] Arus Kas PSAK 2
- **File Backend:** [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L24-L80), [routes/arus_kas_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py#L36-L80)
- **Komponen Frontend:** [frontend-v2/src/pages/TrialBalancePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/TrialBalancePage.jsx), [frontend-v2/src/pages/IncomeStatementPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/IncomeStatementPage.jsx), [frontend-v2/src/pages/BalanceSheetPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BalanceSheetPage.jsx), [frontend-v2/src/pages/ArusKasPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ArusKasPage.jsx), [frontend-v2/src/pages/GeneralLedgerPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/GeneralLedgerPage.jsx)
- **Evaluasi Kepatuhan PSAK:**
  - **PSAK 1 (Penyajian Laporan Keuangan):**
    - Trial Balance: Merekonsiliasi Saldo Awal + Mutasi Debit - Mutasi Kredit = Saldo Akhir secara seimbang.
    - Laba Rugi (`build_profit_loss`): Disajikan bertingkat (Pendapatan Usaha - Beban Pokok/HPP = Laba Kotor, dikurangi Beban Operasional = Laba Operasional, ditambah/dikurangi Pendapatan/Beban Lain = Laba Bersih). Mengecualikan jurnal penutup tahunan (`exclude_closing=True`) agar angka operasional tetap utuh.
    - Neraca (`build_balance_sheet`): Menyajikan Aset = Kewajiban + Ekuitas, memperhitungkan laba berjalan dan laba ditahan secara dinamis.
  - **PSAK 2 (Laporan Arus Kas - Metode Langsung):**
    - Mengelompokkan arus kas masuk dan keluar secara ketat ke 3 Aktivitas: Operasional, Investasi (Aset Tetap), dan Pendanaan (Modal/Prive/Hutang Bank).
    - Memverifikasi keselarasan saldo kas awal + mutasi bersih = saldo kas akhir persis sama dengan pos Kas & Setara Kas Neraca.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 27. [REP-07] Rekapitulasi Pajak Komersial
- **File Backend:** [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L120-L200)
- **Komponen Frontend:** [frontend-v2/src/pages/CommercialTaxPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/CommercialTaxPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Resolusi Akun Pajak Dinamis:
     - Membaca `akun_ppn_masukan`, `akun_ppn_keluaran`.
     - Membaca daftar akun `tax_rates.coa_kode` dan `tax_jenis.default_coa_kode`.
     - Membaca `akun_pph21`, `akun_pph23`, `akun_pph_dibayar_dimuka`, `akun_pph_final_umkm`, `akun_beban_pph_final_konstruksi`, `akun_hutang_pph_final_konstruksi`, `akun_pph2529`.
  2. Rekapitulasi Berbasis Buku Besar: Data pajak dihitung dari saldo kredit (hutang pajak) dan saldo debet (pajak dibayar dimuka) aktual pada periode berjalan, bebas dari selisih dengan pelaporan SPT Masa.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 10: PENGATURAN

### 28. [FIN-08] Pengaturan Umum & Akun Sistem & [TAX-01] Dasar Pajak & Tarif Nasional
- **File Backend:** [routes/settings_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L25-L250), [routes/tax_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/tax_api.py)
- **Komponen Frontend:** [frontend-v2/src/pages/SettingsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SettingsPage.jsx), [frontend-v2/src/pages/TaxSettingsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/TaxSettingsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Whitelist Ketat Kunci Pengaturan (`_ALLOWED_SETTINGS_KEYS` - Baris 70–123): Menolak key sembarang/asing di luar cetak biru sistem.
  2. Validasi Akun COA Sistem (`_COA_KEYS`): Seluruh akun yang dimasukkan ke pengaturan wajib akun leaf, aktif, dan sesuai dengan posisi normal akuntansi (misal akun piutang wajib BS Debet, akun hutang wajib BS Kredit).
  3. Validasi Akun Ekuitas Tutup Buku (Baris 226–229): `akun_laba_rugi_tahun_berjalan` dan `akun_laba_ditahan` **DILARANG KERAS** menggunakan kode akun yang sama.
  4. Resep Komponen Pengenaan Pajak & BPJS: `dasar_pengenaan_pph` dan `dasar_pengenaan_bpjs` wajib memuat minimal 1 komponen sah (Gaji Pokok, Tunjangan Jabatan, dsb.) dan perubahannya dikunci eksklusif untuk Kantor Pusat (`_assert_hq_only`).
  5. Proteksi Kunci Profil Pajak (`tax_profile_locked`): Kunci profil perpajakan perusahaan hanya boleh dibuka/dikunci oleh peran `owner` atau `admin`.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 29. [FIN-09] Tutup Buku Periode & Tahunan
- **File Backend:** [routes/period_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/period_routes.py), [routes/annual_closing_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L37-L60)
- **Komponen Frontend:** [frontend-v2/src/pages/PeriodClosingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PeriodClosingPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. `check_period_lock(c, tanggal)`: Menolak penulisan transaksi baru pada periode yang berstatus `LOCKED`.
  2. Mesin Tutup Buku Tahunan 2-Tahap (F07):
     - Membaca `require_setting(c, 'akun_laba_rugi_tahun_berjalan')` dan `require_setting(c, 'akun_laba_ditahan')`.
     - Memvalidasi kedua akun wajib golongan Ekuitas murni (`report_type='BS'`, `normal_balance='K'`, non-kewajiban).
     - Tahap 1: Mengosongkan seluruh akun nominal Pendapatan dan Beban ke Ikhtisar Laba Rugi (`akun_laba_rugi_tahun_berjalan`).
     - Tahap 2: Menutup laba/rugi bersih tahun berjalan ke Ekuitas Permanen (`akun_laba_ditahan`).
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

### 30. [SYS-03] Cabang / Lokasi (Node Identity) & [SYS-02] Admin Tools
- **File Backend:** [routes/branches_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/branches_api.py), [routes/admin_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py)
- **Komponen Frontend:** [frontend-v2/src/pages/BranchesPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BranchesPage.jsx), [frontend-v2/src/pages/AdminToolsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AdminToolsPage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Penegakan Node Identity: Mengatur `current_branch_id` dan `head_branch_id` (kode 10000–99999). Nilai `branch_id = 0` (NULL STATE) diblokir fail-closed untuk seluruh transaksi operasional.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## KELOMPOK 11: ALAT DATA

### 31. [FIN-05] Import / Export Data, [SYS-01] Backup Database, dan [SYS-05] Audit Skema DB
- **File Backend:** [routes/import_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py), [routes/admin_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py), [routes/misc_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/misc_api.py#L121-L220)
- **Komponen Frontend:** [frontend-v2/src/pages/DataToolsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DataToolsPage.jsx), [frontend-v2/src/pages/BackupRestorePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BackupRestorePage.jsx), [frontend-v2/src/pages/DbSchemaAuditPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DbSchemaAuditPage.jsx), [frontend-v2/src/pages/DatabaseStructurePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DatabaseStructurePage.jsx)
- **Pengaturan yang Dibaca & Ditegakkan:**
  1. Proteksi Otorisasi Admin & Owner: Pengunduhan backup database fisik (`/api/backup`) dan eksekusi impor data dibatasi ketat hanya untuk peran `admin` atau `owner` (Baris 194–195).
  2. Audit Integritas Struktural Database (SAI Audit): Endpoint `/api/version` secara real-time memvalidasi keselarasan edisi skema fisik tabel database (`schema_version`) terhadap deklarasi versi aplikasi (`version.json` dan `core/version.py`).
  3. Verifikasi Manifest DML (`/api/seed-manifest`): Menyajikan daftar tabel cetak biru resmi untuk validasi fisik di antarmuka sistem.
- **Status Audit:** **PATUH LENGKAP (FULLY COMPLIANT)**.

---

## 3. RANGKUMAN KEPATUHAN AKUNTANSI PSAK & TATA KELOLA PERPAJAKAN SISTEM

Berdasarkan audit verbatim kode sumber fisik melintasi seluruh 11 kelompok menu dan 48 sub-modul fungsional, diperoleh kesimpulan komprehensif sebagai berikut:

| Area / Domain Pengaturan | Kunci Pengaturan di Basis Data | Perilaku Modul & Kepatuhan Terhadap Pilihan Pengguna | Penilaian PSAK / Regulasi |
|---|---|---|---|
| **Pajak PPN (Sales & Purchase)** | `status_pkp`, `pkp_effective_date`, `pkp_revoked_date`, `akun_ppn_masukan`, `akun_ppn_keluaran` | **100% Dinamis & Fail-Closed.**<br>- Jika Non-PKP: Penjualan memblokir pemungutan PPN Keluaran (HTTP 400); Pembelian otomatis mengkapitalisasi/menyerap (absorb) PPN Masukan ke harga pokok/beban.<br>- Jika PKP: PPN Masukan didebet ke aset lancar pajak dan PPN Keluaran dikreditkan ke liabilitas pajak. | Sesuai PMK 164/2023 & UU HPP |
| **Pemotongan PPh 21 (SDM & Gaji)** | `status_pemotong_pph21`, `dasar_pengenaan_pph`, `dasar_pengenaan_bpjs`, `akun_pph21`, `akun_beban_pph21` | **100% Dinamis.**<br>- Jika entitas Non-Pemotong (`status_pemotong_pph21 = '0'`), perhitungan pemotongan PPh 21 otomatis dinolkan.<br>- Menerapkan Tarif Efektif Rata-Rata (TER) Kategori A, B, C berdasarkan status PTKP. | Sesuai PMK 168/2023 & PP 58/2023 |
| **Withholding Tax Pembelian & Penjualan** | `akun_pph23`, `akun_pph23_piutang`, `akun_beban_pph_final_konstruksi`, `akun_beban_pph_final_umkm` | **100% Patuh Posisi Akuntansi.**<br>- Divalidasi via `assert_tax_withholding_coa`: PPh Final wajib Beban (PL/D), PPh 23 penjualan wajib Uang Muka Pajak (BS/D), PPh pembelian wajib Liabilitas (BS/K). | PSAK 1 & Ketentuan UU PPh |
| **Uang Muka Pelanggan** | `akun_uang_muka_customer` / `akun_dp_pelanggan` | **100% Dinamis & Zero Premature Revenue.**<br>- Divalidasi wajib akun Liabilitas Neraca (BS/K). Uang muka diakui sebagai Liabilitas Kontrak dan baru diamortisasi ke pendapatan/piutang saat faktur/termin terbit. | PSAK 72 (Pendapatan dari Kontrak Pelanggan) |
| **Hutang & Piutang Usaha (AR & AP)** | `akun_piutang`, `akun_hutang`, `akun_um_vendor` | **100% Kontrol Global Terpadu.**<br>- Transaksi komersial wajib menggunakan akun kontrol dari Settings. Detail per-mitra dikelola di subledger kartu piutang/hutang. Dilarang debit/kredit akun sembarang. | Sesuai Prinsip Single General Ledger |
| **Kas Kecil & Kas Belanja** | `akun_kas_kecil`, `akun_kas` | **100% Patuh Akrual & Fungible.**<br>- Pencairan kas belanja mendebet akun kontrol uang muka personil (Aset Lancar), beban operasional baru didebet saat SPJ nota diserahkan. Menerapkan auto-drain multi-dokumen. | PSAK 1 & Tata Kelola Pengendalian Internal |
| **Persediaan & HPP** | `inv_coa_persediaan`, `inv_coa_hpp`, `inv_categories` | **100% Moving Weighted Average (MWA).**<br>- Penjualan dan pemakaian proyek otomatis memotong persediaan dan mendebet HPP berdasarkan harga pokok rata-rata bergerak.<br>- Item `jenis = 'JASA'` otomatis bypass mutasi gudang fisik (*Zero Inventory Movement*). | PSAK 14 (Persediaan) |
| **Aset Tetap & Depresiasi** | `coa_kode`, `coa_akumulasi`, `coa_beban`, `akun_rugi_pelepasan_aset` | **100% Terintegrasi.**<br>- Depresiasi periodik mendebet beban penyusutan dan mengkredit akumulasi penyusutan.<br>- Pelepasan aset (disposal) membaca dinamis `akun_rugi_pelepasan_aset` dan menolkan nilai historis secara seimbang. | PSAK 16 (Aset Tetap) |
| **Tutup Buku & Laba Rugi** | `akun_laba_rugi_tahun_berjalan`, `akun_laba_ditahan` | **100% Imun Terhadap Nol Jurnal.**<br>- Laporan Laba Rugi kebal terhadap jurnal penutup (`exclude_closing=True`).<br>- Jurnal penutup tahunan 2 tahap memindahkan saldo PL ke Laba Rugi Tahun Berjalan lalu ke Laba Ditahan. | PSAK 1 & PSAK 25 |

---

## 4. KESIMPULAN AKHIR AUDIT
Sistem **coffee.co GL (RC29-v9 / DBV-87)** telah terbukti secara verbatim di seluruh basis kode:
1. **Tidak Bergantung Pada Asumsi Statis:** Seluruh modul operasional membaca dan tunduk pada pilihan pengaturan di tabel basis data `settings`, `tax_rates`, dan `coa_categories`.
2. **Fail-Closed & Anti-Silent Drop:** Jika akun kontrol sistem belum dikonfigurasi di Pengaturan, transaksi menolak eksekusi secara transparan (HTTP 400) dan menginstruksikan pengguna untuk melengkapi pengaturan terkait.
3. **Penyelarasan 3 Pilar Utuh:** Skema database fisik di `migrations/runner.py`, model validasi Pydantic di lapisan API, dan komponen form di `frontend-v2/` selaras 100% dalam menegakkan hukum akuntansi PSAK dan regulasi perpajakan Republik Indonesia.
