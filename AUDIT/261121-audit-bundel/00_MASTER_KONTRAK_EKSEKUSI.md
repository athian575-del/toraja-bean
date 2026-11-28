# 00_MASTER_KONTRAK_EKSEKUSI.md — CETAK BIRU BEDAH KODE ERP (RC29-v9 / DBV-87)

## 1. KOMANDO OPERASIONAL MUTLAK (WAJIB DIPATUHI AI)
1. **PEMEGANG KENDALI:** AI memimpin jalannya perbaikan secara berurutan (1 Tiket = 1 Sesi), tidak melompat-lompat, dan tidak bertanya arah secara mengambang.
2. **NO ASSUMPTION (HARAM BERASUMSI):** Sebelum mengusulkan perubahan kode pada tiket mana pun, wajib membaca isi baris kode aktual pada file target. Jika ada variabel/fungsi yang belum terlihat, minta/baca file-nya dulu—dilarang menebak.
3. **NO HARDCODED (HARAM HARDCODE):** Dilarang keras menulis string kode COA (misal `'1140010'`), tarif pajak, atau ambang batas secara statis di kode Python maupun React. Semua nilai wajib ditarik dinamis via helper resmi (`require_setting`, `get_setting`, tabel `tax_rates`, `inv_categories`, `bank_accounts`).
4. **NO OVER-ENGINEERING:** Dilarang membuat tabel baru, abstraksi class baru, atau fungsi pembungkus berbelit-belit. Perbaiki tepat pada titik cabang logika yang salah dengan perubahan seminimal dan sebersih mungkin.
5. **PROSEDUR EKSEKUSI:**
   - Tahap A: Baca baris kode aktual di file target.
   - Tahap B: Tampilkan perbandingan `[KODE SAAT INI]` vs `[USULAN KODE PERBAIKAN]` beserta alasan teknisnya.
   - Tahap C: **BERHENTI TOTAL.** Tunggu otorisasi eksplisit dari User sebelum mengubah file apa pun.

---

## 2. FAKTA KONFIGURASI DATABASE PRODUCTION (`coffee - REMBRANDT.db` / DBV-87)
- **Entitas & Cabang:** `Rembrandt Interior` | `current_branch_id = 10000` (`head_branch_id = 10000`) | `entity_legal_type = 'PRIBADI'`
- **Status Pajak & Inventori:** `status_pkp = 0` (NON-PKP) | `tax_regime = 'UMKM_FINAL'` (PP 55/2022) | `status_pemotong_pph21 = 0` (Non-Pemotong) | `inv_enabled = 0` (Modul Inventori Nonaktif)
- **Standar Sistem:** Nilai uang wajib **INTEGER SEN** (1 Rp = 100 sen, zero float). Relasi lintas domain wajib memakai kode bisnis `_kode` (TEXT). Mutasi finansial yang sudah masuk GL/Subledger **HARAM DI-DELETE FISIK** (wajib Reversal `REV-` atau `is_void = 1`).
- **Key Tabel `settings` Aktual:**
  - Kas & Bank: `akun_kas` (`1100010`), `akun_kas_kecil` (`1125020`), `akun_kasbon_employee` (`1125010`), `akun_kasbon_tk` (`1125010`), Rekening BCA (`BNKRMB-BCA001` -> `1110010`).
  - Piutang & Uang Muka: `akun_piutang` (`1120010`), `akun_piutang_retensi` (`1130010`), `akun_um_vendor` (`1150010`), `akun_uang_muka_customer` (`2220010`).
  - Pajak: `akun_ppn_masukan` (`1150012` - TERKUNCI), `akun_ppn_keluaran` (`2230010` - TERKUNCI), `akun_pph_dibayar_dimuka` (`1150017`), `akun_pph21` (`2230011`), `akun_pph23` (`2230012`), `akun_hutang_pph_final_konstruksi` (`2230013`), `akun_pph_final_umkm` (`2230016`), `akun_beban_pph21` (`6660010`), `akun_beban_pph_final_konstruksi` (`6660018`), `akun_beban_pph_final_umkm` (`6660020`).
  - Hutang & Ekuitas: `akun_hutang` (`2200010`), `akun_hutang_gaji_employee` (`2240010`), `akun_hutang_upah_tk` (`2240016`), `akun_modal_pemilik` (`3300010`), `akun_prive_pemilik` (`3310010`), `akun_laba_rugi_tahun_berjalan` (`3300012`), `akun_laba_ditahan` (`3300013`).
  - Pendapatan, Persediaan & Beban: `akun_pendapatan_utama` (`4400010`), `akun_pendapatan_proyek` (`4400011`), `akun_pendapatan_lain` (`4420011`), `inv_coa_persediaan` (`1140010`), `inv_coa_hpp` (`5510010`), `akun_tk_langsung` (`5500011`), `akun_tk_borongan` (`5500018`), `akun_gaji` (`6620010`), `akun_beban_selisih_persediaan` (`6670024`), `akun_rugi_pelepasan_aset` (`6670014`).
- **Katalog `tax_rates` Aktual:** `PPN` (`1100 bp`), `PPH23-JASA` (`200 bp` -> `2230012`), `PPH4A2-KONSTR-KECIL` (`175 bp` -> `2230013`), `PPH4A2-KONSTR-NON` (`400 bp` -> `2230013`), `PPH_FINAL_UMKM` (`50 bp` -> `2230016`), `PPH_UMKM_PRIBADI_THRESHOLD` (`50.000.000.000 sen`), `PPH_UMKM_PLAFON_OMZET` (`480.000.000.000 sen`).

---

## 3. ANTREAN TIKET PERBAIKAN TERVERIFIKASI (URUTAN PASTI — JANGAN DILOMPATI)

### KELOMPOK 1: KEPATUHAN KONFIGURASI INTI, PAJAK, & BUKU BESAR (PRIORITAS TERTINGGI)
- **TIKET 01 — Kepatuhan `inv_enabled = 0` di Pembelian, Penjualan, & Inventori:**
  - *Bukti Lokasi:* `routes/purchase_api.py#L586-L599` & `L809`, `core/inventory_valuation.py#L789-L854`, `routes/sales_api.py#L623-L640`, `routes/direct_sales_api.py#L381-L393`, `routes/inventory_api.py#L380-L400` & `L614-L640`.
  - *Masalah:* Saat `inv_enabled = 0`, pembelian item FISIK non-proyek tetap mendebit akun Persediaan (aset menggantung), penjualan barang fisik crash `HTTP 400: Stok tidak cukup`, dan endpoint mutasi/opname di `inventory_api.py` tidak memiliki guard.
  - *Target Bedah:* Baca `inv_enabled` secara dinamis dari `settings`. Jika `0`, arahkan pembelian FISIK ke target `'HPP'` via `resolve_inventory_item_coa`, lewati mutasi stok fisik di pembelian & penjualan, dan kunci endpoint mutasi/stocktake.

- **TIKET 02 — Perbaikan Rumus Pajak Laporan (`2x PPh`), Subledger PPN Non-PKP, & Blokir `PPH_FINAL_UMKM`:**
  - *Bukti Lokasi:* `routes/purchase_report_api.py#L78-L82`, `routes/report_pdf_api.py#L1596` & `L2525`, `routes/purchase_api.py#L908-L924`, `core/tax_policy.py#L11-L68`, `routes/sales_api.py#L551` & `L801-L809`.
  - *Masalah:* Laporan mengasumsikan `ppn = total_tax` padahal `total_tax = PPN + PPh`, sehingga `pph = dpp + ppn - total` menghasilkan `2x PPh`. Selain itu, `record_tax_ledger_entry` di pembelian tetap menulis baris PPN saat `status_pkp = 0`, dan `core/tax_policy.py` memblokir `PPH_FINAL_UMKM` di invoice penjualan.
  - *Target Bedah:* Ambil rincian PPN vs PPh secara eksak dari tabel pajak baris, hentikan pencatatan PPN ke `tax_ledger_entries` jika bukan PKP efektif, dan buka blokir `PPH_FINAL_UMKM` pada transaksi penjualan.

- **TIKET 03 — Pembukaan Sandera Gaji Lintas Bulan (Cut-Off Hostage) & Auto-Cap Kasbon:**
  - *Bukti Lokasi:* `payroll/services/payroll_payment_service.py#L370-L377` & `L447-L453`, `frontend-v2/src/pages/PayrollPaymentsPage.jsx#L668-L670`, `payroll/services/gaji_service.py#L447-L451`, `payroll/services/upah_service.py#L390-L395`.
  - *Masalah:* Validasi `if target_period != payment_period` menolak pembayaran gaji akhir bulan yang ditransfer pada awal bulan berikutnya (HTTP 400). Selain itu, potongan kasbon di gaji & upah tidak di-cap otomatis ke saldo berjalan sehingga akun aset kasbon bisa minus.
  - *Target Bedah:* Izinkan pelunasan hutang akrual gaji/upah lintas bulan selama tanggal bayar >= tanggal akrual, dan samakan logika auto-cap kasbon `max(0, saldo_as_of)` seperti di `gaji_mingguan_service.py#L106-L108`.

### KELOMPOK 2: PENYAMBUNGAN ALUR TRANSAKSI TERPUTUS & PENCEGAHAN DOUBLE-BOOKING
- **TIKET 04 — Penyambungan Pelunasan `kwitansi` Proyek & Pencegahan Double-Booking Omzet di Bank:**
  - *Bukti Lokasi:* `routes/sales_api.py#L1126-L1132` & `L1480-L1505`, `frontend-v2/src/pages/SalesPaymentsPage.jsx#L78`, `frontend-v2/src/pages/ContractorBillingPage.jsx#L1687`, `frontend-v2/src/components/CoaSelect.jsx#L125`, `core/reconciliation_service.py#L512-L528`.
  - *Masalah:* Tabel `kwitansi` menjurnal piutang akrual tetapi tidak bisa dilunasi di `SalesPaymentsPage` (HTTP 404), diabaikan oleh `get_sales_summary`, memiliki banner UI yang salah di `ContractorBillingPage.jsx`, dan akun pendapatan proyek dapat dipilih bebas di Kas Masuk / Quick Adjust (memicu omzet ganda 200%).
  - *Target Bedah:* Sambungkan pelunasan dan rekap piutang `kwitansi`, koreksi banner UI, serta saring akun pendapatan proyek/utama dari input Kas Masuk langsung dan Quick Adjustment rekonsiliasi bank.

- **TIKET 05 — Integrasi Penyetoran Pajak (`tax_settlement_service.py`) dengan Utang Pajak Aktual:**
  - *Bukti Lokasi:* `core/tax_settlement_service.py#L113-L250`.
  - *Masalah:* Hanya membaca tabel `payroll_slips`, sehingga kewajiban Utang PPh Final UMKM (`akun_pph_final_umkm`), PPh 23 (`akun_pph23`), dan PPh Final Konstruksi (`akun_hutang_pph_final_konstruksi`) tidak bisa disetor lewat modul ini.
  - *Target Bedah:* Tarik saldo kewajiban pajak secara dinamis berdasarkan akun pajak yang terdaftar di `settings` dan `tax_rates`.

### KELOMPOK 3: PENGHAPUSAN PERINTAH FISIK `DELETE` PADA PROTOKOL VOID (NON-DESTRUCTIVE)
- **TIKET 06 — Penggantian 6 Titik `DELETE FROM` Fisik menjadi Mekanisme Non-Destructive:**
  - *Bukti Lokasi:*
    1. `routes/purchase_api.py#L1044-L1047` (`DELETE FROM tax_ledger_entries`)
    2. `routes/sales_api.py#L973-L979` (`DELETE FROM tax_ledger_entries`)
    3. `routes/sales_api.py#L1402-L1404` (`DELETE FROM tax_ledger_entries`)
    4. `routes/direct_sales_api.py#L847` (`DELETE FROM tax_ledger_entries`)
    5. `routes/contractor_billing_api.py#L2080-L2082` (`DELETE FROM payment_in_lines`)
    6. `routes/petty_cash_api.py#L1656` (`DELETE FROM petty_cash_lines`)

### KELOMPOK 4: PENYELARASAN VALIDASI FORM UI VS BACKEND & RBAC
- **TIKET 07 — Penyelarasan Validasi Gudang (`location_kode`) & Relaksasi PTKP Non-Pemotong PPh 21:**
  - *Bukti Lokasi:* `frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L427-L430` vs `core/po_match_service.py#L29-L37`; `frontend-v2/src/pages/EmployeesPage.jsx#L911`, `WorkersPage.jsx#L939`, `payroll/services/gaji_service.py#L281`, serta guard BPJS di `gaji_service.py#L532-L555` & `upah_service.py#L498-L515`.
- **TIKET 08 — Perbaikan Silent Field Drops, Kolom `payment_method_kode` Siluman di Payroll, & Proteksi Baca RBAC:**
  - *Bukti Lokasi:* `payroll/routes/payroll_api_router.py#L249` & `L279`, `routes/field_api.py#L391`, `routes/petty_cash_api.py#L1297`, `routes/inventory_api.py#L187-L210` & `L552-L557`, `core/auth.py#L233-L250`.