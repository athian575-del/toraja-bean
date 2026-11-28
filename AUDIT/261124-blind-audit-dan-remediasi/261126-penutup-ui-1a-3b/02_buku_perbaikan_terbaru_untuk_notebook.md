# BUKU PERBAIKAN DAN STATUS WAVE — `coffee.co GL` (`RC29-v9 / DBV-87`)
> **Dokumen Sinkronisasi Notebook (`00_BUKU_PERBAIKAN_DAN_STATUS_WAVE.md`)**  
> **Tanggal Pemutakhiran:** 2026-11-26  
> **Status Utama:** **Wave 1A–5D PASSED (23 Suite / 164 Tes, 0 Failed)** | **Sub-Wave Frontend UI-1A s/d UI-3B PASSED (9/9)** | **Vite Production Build PASSED (922 Modul)** | **DDL `DBV-87` Utuh (0 Perubahan DDL)**

---

## 1. Identitas Sistem & Baseline Verifikasi Penutup

| Parameter | Nilai Terverifikasi |
|---|---|
| Aplikasi / Skema DB Aktif | `RC29-v9` / `DBV-87` (`migrations/runner.py` — 0 perubahan DDL) |
| Database Produksi (`READ-ONLY`) | `dbx\coffee - REMBRANDT.db` |
| SHA-256 Baseline & Akhir | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (identik sebelum & sesudah penutupan) |
| Sapu Bersih Regresi Serentak (23 Suite Resmi) | **164 passed, 0 failed, 0 skipped, 0 errors** (`PYTEST_EXIT_CODE=0`, durasi `304.29s`) |
| Build Produksi Frontend (`frontend-v2`) | `npm --prefix frontend-v2 run build` → `BUILD_EXIT_CODE=0` (`✓ 922 modules transformed`, `✓ built in 14.23s`, `0 error`) |
| Sumber Log Mentah Lengkap | [`audit_reports/penutup_ui_1a_3b/01_log_pytest_dan_build_mentah.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/penutup_ui_1a_3b/01_log_pytest_dan_build_mentah.md) |

---

## 2. Status Remediasi Backend & Domain — Wave 1A s/d 5D (`23/23 Suite PASSED`, `164/164 Tes`)

Seluruh 23 gelombang remediasi backend/domain telah diselesaikan tanpa perubahan DDL (`DBV-87` tetap utuh) dan lulus 100% dalam uji regresi serentak penutup:

| Wave | Fokus Perbaikan & Berkas Inti | Suite Uji Resmi (`tests/`) | Hasil |
|---|---|---|---|
| **Wave 1A** | Penyeragaman filter reversal `REV-*` (`reconciliation_service.py`, `dashboard_api.py`, `saldo_awal_api.py`, `gl_engine/reports.py`) | `test_wave1a_reversal_filter_parity.py` | 5/5 PASSED |
| **Wave 1B** | Batasan fallback `cost_center` hanya untuk akun Laba Rugi (`PL`), bukan Neraca (`BS`) (`journal_service.py`, `reconciliation_service.py`) | `test_wave1b_cost_center_pl_only.py` | 5/5 PASSED |
| **Wave 2A** | *Dual-unclaim* mutasi bank saat void & unmatch + blokade HTTP 409 periode rekonsiliasi `FINALIZED` (`kasbon_service.py`, `petty_cash_api.py`, `purchase_api.py`, `reconciliation_service.py`) | `test_wave2a_bank_unclaim_void_parity.py` | 8/8 PASSED |
| **Wave 2B1** | Guard void O2C (`O2C C-01`: tolak void penerimaan direct cash) & P2P AP (`P2P-03A-01/03/04`: duplikat faktur, cutoff tanggal amplop kas kecil, blokade void payroll dari BKK) | `test_wave2b1_sales_purchase_guards.py` | 4/4 PASSED |
| **Wave 2B2** | Guard keras anti-kasbon minus pada Upah, Gaji Kantor, dan Gaji Mingguan termasuk promosi draft, multi-baris pekerja sama, & backdate deduction (`upah_service.py`, `gaji_service.py`, `gaji_mingguan_service.py`) | `test_wave2b2_payroll_kasbon_guard.py` | 15/15 PASSED |
| **Wave 2B3** | Penghapusan akhiran `" nd"` pertanggungjawaban kas kecil & integritas refund global kas kecil beserta cascade void & rekonsiliasi GL/SL (`petty_cash_api.py`) | `test_wave2b3_petty_cash_refund_and_desc.py` | 6/6 PASSED |
| **Wave 2C** | Resolusi metode pembayaran dinamis & penghapusan hardcode `'CASH'` (`kasbon_service.py`, `PurchasePaymentsPage.jsx`, `KasbonPage.jsx`) | `test_wave2c_payment_method_dynamic.py` | 4/4 PASSED |
| **Wave 3A** | Penghapusan hardcode `npwp_ada=1` pada Gaji & Upah — patuh penuh master NPWP pekerja/karyawan & mode non-pemotong (`upah_service.py`, `gaji_service.py`) | `test_wave3a_payroll_npwp_master.py` | 5/5 PASSED |
| **Wave 3B** | PDF PO semua status, paritas status `sync_po_status`, pencocokan PO vs DPP, presisi pembulatan Decimal, & guard vendor PO (`purchase_order_api.py`, `po_match_service.py`) | `test_wave3b_po_and_match_integrity.py` | 5/5 PASSED |
| **Wave 3C** | Integritas faktur pembelian, tunai langsung, cutoff DP vendor anti-negatif, & FX *fail-closed* (`purchase_api.py`) | `test_wave3c_purchase_integrity.py` | 8/8 PASSED |
| **Wave 3D** | FX *fail-closed* O2C & keseragaman gerbang NPWP PKP untuk penjualan dan DP pelanggan (`sales_api.py`, `customer_dp_api.py`) | `test_wave3d_sales_fx_and_npwp_guards.py` | 6/6 PASSED |
| **Wave 3E** | Validasi FK master vendor, import atomik *all-or-nothing*, soft-deactivate/reactivate, & guard cabang pusat (`partner_api.py`) | `test_wave3e_partner_vendor_integrity.py` | 6/6 PASSED |
| **Wave 3F1** | Kunci periode PO (void tetap diizinkan sesuai kebijakan vs blok create/update/post) & jejak aktor `created_by` (`purchase_order_api.py`) | `test_wave3f1_po_period_and_audit.py` | 5/5 PASSED |
| **Wave 3F2** | Validasi diskon penuh/nominal nol, tolak pajak duplikat/multi-PPN per baris, & pembersihan `link_01` yatim saat void pembayaran (`purchase_api.py`) | `test_wave3f2_purchase_line_tax_and_links.py` | 5/5 PASSED |
| **Wave 3F3** | Guard *append-only* pada `update_petty_cash` (hanya `DRAFT`/`PENDING`; status aktif diarahkan `VOID` lalu buat baru) (`petty_cash_api.py`) | `test_wave3f3_petty_cash_update_append_only.py` | 5/5 PASSED |
| **Wave 4A** | Lot opsional tanpa lot sintetis, mutasi `TRANSFER` zero-GL, void relasional, & mutasi berpasangan *ghost movement* proyek (`inventory_api.py`, `inventory_valuation.py`) | `test_wave4a_inventory_lot_transfer_void_ghost.py` | 9/9 PASSED |
| **Wave 4B** | Integritas Retur Material Proyek (`RETURN-*`, valuasi cabang, fallback harga keluar terakhir, batas atas PSAK 14, & JSON void reversal) (`inventory_return_api.py`) | `test_wave4b_project_material_return.py` | 6/6 PASSED |
| **Wave 4C** | Validasi qty faktur & penjualan tunai O2C serta guard HTTP 409 void penerimaan PPh UMKM bila settlement pajak aktif (`sales_api.py`, `direct_sales_api.py`, `commercial_tax_settlement_service.py`) | `test_wave4c_o2c_qty_and_wht_void_guard.py` | 7/7 PASSED |
| **Wave 4D** | PDF mutasi seluruh 5 tipe, filter `location_kode` item, `jumlah_item` stocktake, & kontrak UI POS/Stocktake (`report_pdf_api.py`, `inventory_api.py`, `DirectSalesPage.jsx`, `InventoryStocktakePage.jsx`) | `test_wave4d_pdf_and_ui_contracts.py` | 4/4 PASSED |
| **Wave 5A** | Isolasi multi-cabang pada repositori Payroll (Upah/Gaji/Mingguan), Kasbon, & AP (`upah_repo`, `gaji_repo`, `gaji_mingguan_repo`, `kasbon_service`, `purchase_api`) | `test_wave5a_multibranch_payroll_kasbon_ap.py` | 6/6 PASSED |
| **Wave 5B** | Isolasi cabang & akurasi Laporan Proyek (Profitabilitas, Penyerapan Kas, Eksekutif), Arus Kas PSAK 2, & Posisi DP (`project_profitability_api`, `project_cash_absorption_api`, `executive_project_cash_api`, `arus_kas_api`, `reports_api`) | `test_wave5b_project_reports_cashflow_dp.py` | 5/5 PASSED |
| **Wave 5C** | Validasi `rab_komponen_kode` di PO & Pembelian (`validate_rab_komponen_link`) + akurasi Laporan Realisasi & Varians RAB (`po_match_service`, `purchase_order_api`, `purchase_api`, `rab/`) | `test_wave5c_rab_validation_and_variance.py` | 25/25 PASSED |
| **Wave 5D** | Tutup buku bulanan/tahunan, cutoff lintas bulan, paritas `saldo_awal` `YYYY-01` tanpa *double count*, & endpoint `unlock` (`core/utils`, `gl_engine/reports`, `reconciliation_service`, `saldo_awal_api`, `reports_api`, `period_routes`, `annual_closing_routes`) | `test_wave5d_closing_cutoff_and_saldo_awal.py` | 10/10 PASSED |

---

## 3. Status Penuntasan Frontend — Sub-Wave `UI-1A` s/d `UI-3B` (`9/9 PASSED`)

Seluruh **9 Agenda Tindak Lanjut UI** yang terbuka pasca Wave 1A–5D telah **SELESAI (PASSED)** dan diverifikasi dengan build Vite (`✓ 922 modules transformed`, exit code `0`):

### Ringkasan Eksekusi per Sub-Wave UI
1. **Sub-Wave `UI-1A` — UI Retur Material Proyek (`INV-06` / `M-146`) [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/pages/InventoryProjectReturnsPage.jsx`, `frontend-v2/src/api/inventory.js`, `frontend-v2/src/pages/InventoryMovementsPage.jsx`, `frontend-v2/src/App.jsx`, `frontend-v2/src/layouts/Sidebar.jsx`, `frontend-v2/src/config/menuModules.js`, `config/sidebar.json`.
   - **Hasil:** Formulir & daftar Retur Material Proyek (`RETURN-*`) beserta *cross-screen void protection* pada `InventoryMovementsPage.jsx` yang memblokir void langsung mutasi berawalan `'RETURN-'` dan mengarahkan operator ke halaman Retur Material Proyek.

2. **Sub-Wave `UI-1B` — UI Buka Kunci Saldo Awal (`FIN-04`) [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/pages/SaldoAwalPage.jsx`.
   - **Hasil:** Penambahan aksi & modal buka kunci saldo awal memanggil `unlockSaldoAwal` $\rightarrow$ `POST /api/saldo-awal/unlock?periode=...` dengan validasi alasan minimal **10 karakter non-spasi**, hak akses dinamis berdasarkan `settings.permission_period_unlock` (tanpa *hardcode* peran statis di UI), dan indikator periode terkunci.

3. **Sub-Wave `UI-1C` — Tautan `rab_komponen_kode` PO/Faktur & Laporan Realisasi RAB (`PUR-01`, `PUR-02`, `REP-07`) [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/pages/RabRealizationReportPage.jsx`, `frontend-v2/src/pages/PurchaseOrdersPage.jsx`, `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`, `frontend-v2/src/api/purchase_order.js`, `frontend-v2/src/api/rab.js`, `routes/__init__.py`.
   - **Hasil & Keputusan Otorisasi:** Dropdown `rab_komponen_kode` kontekstual berdasarkan proyek (`cost_center`) pada PO & Faktur Pembelian serta halaman laporan Realisasi vs Anggaran RAB. Pada `routes/__init__.py`, RBAC baca master/komponen RAB dibuka untuk `('rab', 'kasbon', 'purchase', 'reports')` dan endpoint laporan realisasi RAB dibuka untuk `('purchase', 'reports', 'rab')`.

4. **Sub-Wave `UI-2A` — Pelunasan AP & Pratinjau BKK (`PUR-03`) [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/pages/PurchasePaymentsPage.jsx`, `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx`, `routes/__init__.py`.
   - **Hasil & Keputusan Otorisasi:** Filter periode/status/pencarian di `PurchasePaymentsPage.jsx`, pratinjau saldo berjalan `KAS_KECIL`, penghapusan dead code `handleDisbursement`, serta modal pratinjau BKK WYSIWYG (sinkronisasi `no_ref_eksternal`, `window.print()`, tombol eksplisit `⬇ Unduh PDF`, dan callback `onPrinted`). Pada `routes/__init__.py`, RBAC `GET /api/petty-cash/summary` dibuka untuk `('kasbon', 'purchase')`.
   - **Item yang Diparkir:** Input multi-faktur dalam 1 BKK diparkir ke backlog lanjutan / `DBV-88` (UI saat ini 1 faktur per BKK; penyelarasan izin router-level `report_pdf_router` untuk non-`reports` saat cetak BKK dicatat di `PARKED_TASKS.md`).

5. **Sub-Wave `UI-2B` — Diskon Baris (`nominal_diskon` sen) & Nota Fisik 3-Status (`BELUM`/`ADA`/`HILANG`) (`PUR-02`) [SELESAI / PASSED]:**
   - **Berkas:** `routes/purchase_api.py`, `routes/report_pdf_api.py`, `templates/slip_klip_nota_a5.html`, `frontend-v2/src/config/enums.js`, `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`, `frontend-v2/src/components/SlipKlipPreviewModal.jsx`, `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx`.
   - **Hasil:** `POST` (`InvoiceBody` & `InstantCashBody`) maupun `PATCH` pada `routes/purchase_api.py` memvalidasi bahwa status nota fisik `'HILANG'` wajib menyertakan `nota_fisik_catatan` non-kosong; default saat create faktur baru tetap `'BELUM'`; input diskon per baris dinormalisasi ke integer sen; pratinjau & cetak slip klip A5 mencerminkan 3 status dan catatan nota fisik.

6. **Sub-Wave `UI-2C` — Input `vendor_kode` Kas Keluar & Jurnal Umum + Penyelarasan RBAC `FIN-02` (`FIN-01`, `FIN-02`) [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/pages/KasKeluarPage.jsx`, `frontend-v2/src/pages/JournalPage.jsx`, `frontend-v2/src/components/CashDocumentPreviewModal.jsx`, `validation_engine/rules.py`, `routes/transactions_api.py`, `routes/__init__.py`.
   - **Hasil & Keputusan Kebijakan:** Input `vendor_kode` *data-blind* tersedia di `KasKeluarPage.jsx` dan `JournalPage.jsx` menggunakan aturan subledger bersama `resolve_subledger_coa_rules` (konsisten 100% dengan `check_subledger` di backend) serta ditampilkan di `CashDocumentPreviewModal.jsx`. RBAC modul `FIN-02` (`journal`) diselaraskan agar hanya mengizinkan penulisan Jurnal Umum (`JU`) dengan blokade **anti-eskalasi HTTP 403** pada tipe `KK`/`KM` via `_assert_module_write_permission` di `routes/transactions_api.py`.

7. **Sub-Wave `UI-2D` — Modal Alasan Void O2C (`SAL-01`, `SAL-02`, `SAL-03`) [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/components/VoidReasonModal.jsx`, `frontend-v2/src/api/purchase.js`, `frontend-v2/src/api/customer_dp.js`, `frontend-v2/src/pages/SalesInvoicesPage.jsx`, `frontend-v2/src/pages/SalesPaymentsPage.jsx`, `frontend-v2/src/pages/CustomerDownPaymentsPage.jsx`, `routes/sales_api.py`, `routes/customer_dp_api.py`.
   - **SOP & Keputusan Pemilik yang Disahkan:**
     - **Hapus Draf DP (`CustomerDownPaymentsPage.jsx`)** memakai `requireReason={false}` (tanpa alasan wajib) dan tetap dapat dieksekusi bersih pada status `DRAFT`.
     - **Void Dokumen O2C (`POSTED`)** pada Faktur Penjualan, Pelunasan Piutang, dan DP Pelanggan memakai `requireReason={true}` (wajib alasan). Alasan disimpan pada `journal_header.void_reason`, `inv_movements.void_reason`, serta JSON `audit_log.new_value`.
     - Respons `HTTP 409 NEEDS_RESOLUTION` memicu *auto-refresh* daftar & modal detail DP agar operator langsung melihat status terbaru.

8. **Sub-Wave `UI-3A` — Pratinjau Cetak *Screen-First* pada 7 Halaman [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/components/PdfPreviewModal.jsx`, `frontend-v2/src/api/client.js` (`fetchPdfBlob`), `frontend-v2/src/api/reports.js` (6 helper `fetch*PdfBlob`), `NeracaPage.jsx`, `LabaRugiPage.jsx`, `TrialBalancePage.jsx`, `BukuBesarPage.jsx`, `SaldoAwalPage.jsx`, `KasKecilLaporanPage.jsx`, `UpahLapanganPage.jsx`.
   - **SOP & Keputusan Pemilik yang Disahkan:**
     - Menghilangkan paksaan pengunduhan file PDF langsung; seluruh 7 halaman kini menampilkan `PdfPreviewModal` interaktif terlebih dahulu dengan tombol unduh PDF eksplisit.
     - Khusus **`UpahLapanganPage.jsx`**: tombol pratinjau memanggil endpoint *read-only* `GET /payroll/upah/{kode}/print` dengan `allowFramePrint={false}` (aman untuk dokumen `DRAFT` dan **tidak memutasi `copy_no` / `document_prints`**), sedangkan tombol unduh/cetak resmi memanggil `POST /payroll/upah/{kode}/slip-print` (teraudit, dinonaktifkan untuk `DRAFT` dan `VOID`).

9. **Sub-Wave `UI-3B` — Pembersihan *Dead Exports* `410 Gone` di `bank.js` [SELESAI / PASSED]:**
   - **Berkas:** `frontend-v2/src/api/bank.js`.
   - **Hasil:** Penghapusan ekspor mati `postStatements` dan `recallStatements` (`-2` baris, persetujuan override bagian terkunci line 61).

### Verifikasi Status 9 Agenda Tindak Lanjut UI Lama
| No | Agenda Tindak Lanjut UI Lama | Sub-Wave | Status Terkini |
|---|---|---|---|
| 1 | UI Retur Material Proyek | `UI-1A` | **SELESAI (PASSED)** |
| 2 | UI Buka Kunci Saldo Awal | `UI-1B` | **SELESAI (PASSED)** |
| 3 | Tautan `rab_komponen_kode` & Laporan Realisasi RAB | `UI-1C` | **SELESAI (PASSED)** |
| 4 | UI Pelunasan AP & Pratinjau BKK | `UI-2A` | **SELESAI (PASSED)** |
| 5 | UI Diskon Baris & Nota Fisik 3-Status (`HILANG`) | `UI-2B` | **SELESAI (PASSED)** |
| 6 | Pintu Input `vendor_kode` (`KK`/`JU`) & RBAC `FIN-02` | `UI-2C` | **SELESAI (PASSED)** |
| 7 | Modal Alasan Void O2C | `UI-2D` | **SELESAI (PASSED)** |
| 8 | Pratinjau Cetak *Screen-First* pada 7 Halaman | `UI-3A` | **SELESAI (PASSED)** |
| 9 | Pembersihan Ekspor `410 Gone` di `bank.js` | `UI-3B` | **SELESAI (PASSED)** |

---

## 4. Penyelarasan Perilaku Kolom `DBV-87` (Nol Perubahan DDL)

Tanpa mengubah satupun definisi tabel/kolom/FK/indeks pada `migrations/runner.py` (`DBV-87`), dokumen kamus (`docs/DATABASE_DICTIONARY.md` §18 & `docs/MASTER_MAP_DB.md`) telah diselaraskan dengan perilaku runtime aktual berikut:
1. `purchase_invoices.nota_fisik_status` & `nota_fisik_catatan`: Dikelola penuh dalam 3 status (`BELUM`, `ADA`, `HILANG`) di UI (`BELUM` default saat create) serta tervalidasi di **`POST` dan `PATCH`** (`HILANG` mewajibkan catatan non-kosong).
2. `purchase_invoice_lines.nominal_diskon` & `rab_komponen_kode`: Kini dapat diisi langsung dari UI `PurchaseInvoicesPage.jsx` dan tervalidasi sesuai aturan sen & komponen RAB proyek (`Wave 5C`).
3. `journal_lines.vendor_kode`: Kini dapat diisi secara *data-blind* dari `KasKeluarPage.jsx` dan `JournalPage.jsx` mengikuti `validation_engine/rules.py` (`resolve_subledger_coa_rules`).
4. `audit_log.new_value`: Kini turut menyimpan field JSON `void_reason` untuk setiap aksi void dokumen O2C (bersamaan dengan `journal_header.void_reason` dan `inv_movements.void_reason`).
5. `inv_movements` (`RETURN-*` Retur Material Proyek): Kini terkelola penuh melalui antarmuka `InventoryProjectReturnsPage.jsx` dengan proteksi void lintas layar.

---

## 5. Rencana Peningkatan `DBV-88` & Zona Parkir Sadar (`docs/PARKED_TASKS.md`)

Seluruh 9 item UI-1A s/d UI-3B telah dikeluarkan/ditandai tuntas. Daftar peningkatan resmi menuju **`DBV-88`** dan gelombang berikutnya terkonsolidasi utuh di [`docs/PARKED_TASKS.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/PARKED_TASKS.md):

1. **Skema & Modul Baru `DBV-88` (`migrations/runner.py` + `core/version.py`):**
   - Implementasi penuh modul/router/UI untuk **`project_contract_addendums`**, **`vendor_contracts` & `vendor_contract_billings`**, dan **`vendor_bank_accounts`**.
   - **Subledger DP Vendor penuh** (termasuk dukungan multi sub-akun DP Vendor bila kelak dibutuhkan).
   - Modul/laporan **AR Aging** dan mekanisme **Kompensasi PPN Lebih Bayar**.
   - Pemisahan kolom **`purchase_invoices.total_tax`** menjadi kolom eksplisit **PPN vs PPh**.
   - Penambahan kolom fisik **`void_reason`, `void_at`, dan `void_by`** pada tabel **`sales_invoices` & `payment_in_header`**.
   - Penegakan constraint fisik DDL `DDL-01..DDL-08` (termasuk `CHECK` constraint `saldo_awal` (`debit >= 0, kredit >= 0`), `bank_statements`, `rab_version`, `depreciation_schedule`, `inv_movement_lines`, `rab_item`, `payment_in_lines`, `labor_members.foto_ktp`).
   - Penambahan kolom **`location_kode`** pada tabel **`inv_lots`** untuk pelacakan lot per gudang.
   - Dokumen & laporan khusus **Pemberian Cuma-Cuma (Kode Faktur Pajak 040)**.
   - Item inti Task 11 sebelumnya: eliminasi JSON `link_02` DP Pelanggan (`payment_in_header`) & `tax_ledger_entries`, kolom `ntpn_billing` pada `tax_settlement_header`, `tax_ptkp.kategori_ter` & SCD Type 2 tarif komersial, kolom refund `tax_settlement_lines`, mesin Laba Fiskal `CORPORATE_NORMAL` + seksi PPh Badan PSAK 46 di Laba Rugi, siklus penuh Aset Tetap `PSAK-03`, skema `MINGGUAN_MURNI`, penguncian FK `journal_kode` & `sales_invoices.location_kode`, serta standarisasi `rab_*.created_by` & `_kode` (melalui metode migrasi offline *4-Stage Clone-and-Pour* pada `PARKED_TASKS.md` §11.B).

2. **Fitur Bisnis Lanjutan yang Sengaja Diparkir (Bukan Bug `DBV-87`):**
   - Modul **Transfer Antar-Kas/Bank** khusus.
   - **Integrasi Aset Tetap $\leftrightarrow$ Pembelian ("COA Non-Item")**.
   - **Unapply DP Pelanggan (`O2C C-03`)**.
   - **Short-Close PO `PARTIAL`**.
   - Ekspos parameter **`cross_year_approved` & `tanggal_void` PSAK 25** pada API & UI Void O2C (`O2C C-02` / `O2C C-04`).
   - Input **multi-faktur dalam 1 BKK** (`UI-2A` parkir di `PurchasePaymentsPage.jsx`).
   - Penyelarasan izin router-level **`report_pdf_router`** untuk akses cetak BKK oleh pengguna non-`reports`.

3. **Gelombang Khusus Portabilitas SQL Lintas-RDBMS (PostgreSQL):**
   - Normalisasi fungsi & sintaks SQLite (`substr`, `INSTR`, operator `||`, `strftime`, `datetime('now')`, `INSERT OR IGNORE`) di seluruh modul agar siap jalan pada PostgreSQL maupun SQLite (Task 2 & `PARKED_TASKS.md` Task 11 Butir 11).

4. **Task Parkir Lainnya (Tetap Terkendali):**
   - Task 1 (`sqlcipher3` enkripsi file DB), Task 3 (`Published / Certified Seal` PSAK 25), Task 5 (Hard-Reset DB Testing), Task 6 & 8.4 (Mobile Field Capture & OCR Nota), Task 7 (Granularitas RBAC 72 Sub-Menu), Task 8.2–8.5 (Wajib `inv_item_kode`, riwayat multi-interval PKP, batas waktu lisensi pasca Juni 2027), Task 9 (Rekonsiliasi Bank Many-to-One), Task 10 (`sales_orders`, isolasi multi-tenant `idempotency_keys`, legacy `void_journals_like`). Task 2 (auto-sync bidirectional) & Task 4 (auto-mapping mutasi bank ke transaksi) berstatus **DIANULIR PERMANEN**.

---

## 6. Catatan Operasional Data Sampel Database Produksi (Bukan Bug Kode `DBV-87`)

Temuan data historis pada `dbx\coffee - REMBRANDT.db` bersifat kondisi data/operasional (bukan cacat kode aplikasi):
1. **`DFT-KWT-2611-001`:** Dokumen kwitansi masih berstatus `DRAFT` (Zero-GL); sahkan atau hapus sebelum penutupan periode terkait.
2. **`TKGRMB-WAR003`:** Pekerja memiliki saldo kasbon negatif warisan data sampel pra-guard anti-kasbon minus (`Wave 2B2`); lakukan penyesuaian data operasional jika akun dipakai kembali.
3. **`REV-KKRMB-2609-004`:** Mutasi/transaksi reversal periode `2026-09` merupakan jejak pembalikan historis yang sah dan otomatis tersaring oleh logika `REV-*` (`Wave 1A`).
4. **Prosedur Unlock Periode Berurutan Sebelum Input `saldo_awal` 2026:** Periode terkunci sampai `2026-03`; wajib dibuka berurutan mundur **`2026-03` $\rightarrow$ `2026-02` $\rightarrow$ `2026-01`** sebelum mengubah/mengisi ulang `saldo_awal` 2026.
