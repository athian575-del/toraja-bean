## CHANGELOG
| DATE_REQUEST | DATE_SOLVED | STATUS | DESCRIPTION |
| 2026-11-26   | 2026-11-26  | SOLVED | **Penutup Final Remediasi Backend Wave 1A–5D & Sub-Wave Frontend UI-1A s/d UI-3B (9/9 PASSED, DBV-87 — 0 Perubahan DDL):** (1) **Sapu Bersih Regresi Serentak Backend:** 23 berkas uji resmi Wave 1A–5D lulus 100% (**164 passed, 0 failed, 0 skipped, 0 errors**; exit code `0`) serta build produksi `frontend-v2` (`npm --prefix frontend-v2 run build`) lulus (`✓ 922 modules transformed`, exit code `0`, 0 error). (2) **Penuntasan 9/9 Sub-Wave UI-1A s/d UI-3B:** **UI-1A** UI Retur Material Proyek (`InventoryProjectReturnsPage.jsx`, link proteksi void `'RETURN-'` di `InventoryMovementsPage.jsx`, menu `INV-06`/`M-146`); **UI-1B** Buka Kunci Saldo Awal (`SaldoAwalPage.jsx` memanggil `POST /api/saldo-awal/unlock`, minimal 10 karakter non-spasi, izin dinamis `settings.permission_period_unlock`); **UI-1C** Tautan `rab_komponen_kode` di PO & Faktur Pembelian serta `RabRealizationReportPage.jsx` + pembukaan RBAC baca RAB untuk `('rab','kasbon','purchase','reports')` dan laporan varians untuk `('purchase','reports','rab')` di `routes/__init__.py`; **UI-2A** Filter periode/status/search & pratinjau saldo `KAS_KECIL` di `PurchasePaymentsPage.jsx` (dead code `handleDisbursement` dihapus), pratinjau BKK `PurchaseDisbursementPreviewModal.jsx` (sinkron `no_ref_eksternal`, WYSIWYG, unduh PDF eksplisit, `onPrinted`), serta RBAC `GET /api/petty-cash/summary` untuk `('kasbon','purchase')`; **UI-2B** Diskon baris `nominal_diskon` (sen) & Nota Fisik 3-status (`BELUM`/`ADA`/`HILANG` + validasi wajib catatan saat `HILANG` pada `POST` & `PATCH` di `routes/purchase_api.py`, `enums.js`, `PurchaseInvoicesPage.jsx`, `SlipKlipPreviewModal.jsx`, `PurchaseVoucherPreviewModal.jsx`); **UI-2C** Input `vendor_kode` data-blind di `KasKeluarPage.jsx` & `JournalPage.jsx`, `CashDocumentPreviewModal.jsx`, aturan subledger bersama `resolve_subledger_coa_rules` di `validation_engine/rules.py`, dan penyelarasan RBAC `FIN-02` `journal` (`JU` saja, anti-eskalasi HTTP 403 `KK`/`KM` via `_assert_module_write_permission` di `routes/transactions_api.py` & `routes/__init__.py`); **UI-2D** Modal alasan void O2C `VoidReasonModal.jsx` pada `SalesInvoicesPage.jsx`, `SalesPaymentsPage.jsx`, & `CustomerDownPaymentsPage.jsx` (keputusan SOP Owner: Hapus Draf DP `requireReason={false}` tanpa alasan vs Void posted `requireReason={true}` wajib alasan, tersimpan ke `journal_header.void_reason`, `inv_movements.void_reason`, dan `audit_log.new_value`, serta auto-refresh saat 409 `NEEDS_RESOLUTION`); **UI-3A** Pratinjau cetak *screen-first* (`PdfPreviewModal.jsx`, `fetchPdfBlob`, 6 helper `reports.js`) menggantikan unduh PDF paksa di 7 halaman (`NeracaPage`, `LabaRugiPage`, `TrialBalancePage`, `BukuBesarPage`, `SaldoAwalPage`, `KasKecilLaporanPage`, `UpahLapanganPage` — dengan keputusan SOP Owner: pratinjau `UpahLapanganPage` read-only via `GET /payroll/upah/{kode}/print` tanpa mutasi `copy_no`, unduh resmi teraudit via `POST /payroll/upah/{kode}/slip-print` nonaktif untuk Draft/Void); **UI-3B** Pembersihan 2 ekspor dead `410 Gone` (`postStatements`, `recallStatements`) di `frontend-v2/src/api/bank.js`. Seluruh 9 agenda UI lama dinyatakan **SELESAI (PASSED)**; item DDL & lanjutan terkonsolidasi ke agenda `DBV-88` di `docs/PARKED_TASKS.md`. Bukti penutup: `audit_reports/penutup_ui_1a_3b/`. |
| 2026-11-12   | 2026-11-12  | SOLVED | Payroll Fiscal & UI Ergonomics Refactor (RC29-v9 / DBV-87): Implementasi kepatuhan penuh PMK 168/2023 Pasal 5(2) dan PP 58/2023 pada `payroll/domain/payroll_orchestrator.py` dengan mengakumulasikan premi asuransi pemberi kerja (BPJS Kesehatan 4%, JKK, JKM) ke dalam Bruto PPh 21 sebelum perhitungan TER Bulanan secara adaptif. Penyempurnaan ergonomi UI/UX `GajiKantorPage.jsx` meliputi: inisialisasi otomatis formulir setup (default tanggal cut-off 25 & keterangan bahasa Indonesia non-destructive) disertai preset chips `[Tgl 25]`, `[Akhir Bulan]`, `[Hari Ini]`; restrukturisasi tabel input ke dalam 6 kelompok hierarki tegas; penegasan asas Gaji Pokok utuh bulanan tanpa rumus pro-rata hari kerja (alpa dicatat transparan via `pot_lain`); serta eliminasi total false-alarm border oranye dan popup blocking absensi 0 hari kerja pada karyawan yang tidak memiliki tunjangan harian atau berstatus tunjangan mingguan proyek. Pembuatan sign-off resmi `docs/sign_offs/2026-11-12_Refactor_Payroll_PMK168_Dan_Ergonomi_Gaji_Kantor.md`. |
| 2026-08-13   | 2026-08-13  | SOLVED | Sunken Flaws & Concurrency Hardening (RC29-v6 / DBV-74): Injeksi `c.begin_write()` terpusat di `core/journal_service.py` untuk mengamankan TOCTOU Race Condition pada `verify_invoice_outstanding`, penguatan sentinel `_check_zombie_entities` untuk memblokir transaksi entitas nonaktif (`is_active=0`), implementasi Void Safety Guard pada faktur AP/AR (`sales_api.py`, `purchase_api.py`) untuk mencegah *Hanging Settlement Liability*, refaktorisasi query RAB (`rab/repositories.py`), audit Test Coverage lintas modul (GL Engine, Migrations, Routes, Payroll, Void Safety), serta penegasan bahwa `migrations/runner.py` adalah SUMBER KEBENARAN TERTINGGI (Single Foundation Blueprint). Pembuatan 10 laporan sign-off resmi di `docs/sign_offs/`. |
| 2026-08-11   | 2026-08-11  | SOLVED | DBV-74 Schema Integrity Hardening & Extreme Bank Refactor (RC29-v6 / DBV-74): Hardening schema integritas DBV-74 pada `migrations/runner.py` (sumber kebenaran fisik tertinggi), penegakan Semantic Key dan kepemilikan `branch_id`, perbaikan foreign key `tax_rates` dan `client_projects` (Zero-Trust Schema), serta isolasi mutasi staging bank (`banking/services/posting_service.py`) untuk mencegah race condition. Sinkronisasi dokumen `MASTER_MAP_DB.md`, `DATABASE_DICTIONARY.md`, dan `core/version.py`. |
| 2026-08-07   | 2026-08-07  | SOLVED | Client Project & Tax Rates Zero-Trust Schema Fix (RC29-v6 / DBV-73): Penyelarasan skema `client_projects` dan `tax_rates` untuk menghapus anomali tipe data foreign key dan menjamin integritas relasi multi-cabang. Pembuatan dokumen sign-off resmi di `docs/sign_offs/`. |
| 2026-08-06   | 2026-08-06  | SOLVED | DBV-73 Single Foundation (No Patching) — Rekonstruksi struktur database (Payroll Tax & Upah) dari nol (CREATE) sebagai Single Foundation. Memastikan `migrations/runner.py` bersifat *full blueprint* dan tidak ada *patching/ALTER TABLE*. Referensi `DBV-xx` sebelum DBV-73 adalah histori absolut. Update dokumentasi. |
| 2026-07-26   | 2026-07-26  | SOLVED | Modul Manajemen Pajak & Bukti Pajak (Tax Ledger & WHT - TAX-01 / M-010) Audit & Repair (DBV-69): Perbaikan logika pemungutan/pemotongan pajak (Withholding Tax - WHT) pada `record_tax_ledger_entry` (`core/tax_helper.py`) agar otomatis menyimpan referensi kode jurnal GL pada kolom `link_01` (menutup celah terputusnya audit trail jurnal) serta menyelesaikan resolusi `branch_id` secara dinamis melalui `get_current_branch_id(c)` (mencegah pencatatan transaksi operasional ke node `0` SYSTEM_ROOT). Perbaikan pada agregasi laporan rekap pajak (`rep_pajak` di `routes/reports_api.py`) dengan menambahkan filter `jh.is_void = 0` (mencegah jurnal pembatalan memuat saldo pajak palsu) dan menyertakan akun COA default dari tabel master `tax_jenis` (`default_coa_kode`). Perombakan dan peningkatan ergonomi UI/UX React V2 (`DasarPajakPage.jsx`) ke dalam tiga tab navigasi (PTKP & Progresif, Jenis Pajak PKP & COA, dan Tarif Pajak Rates) dengan penambahan kendali interaktif untuk Prasyarat PKP (`requires_pkp`), mapping Akun COA Default (`default_coa_kode`), serta pengelolaan persentase tarif pajak yang terkonversi akurat ke Basis Points (`// 10000`). Pembuatan dokumen sign-off resmi di `docs/sign_offs/2026-07-26_Tax_Ledger_Audit_SignOff.md`. |
| 2026-07-26   | 2026-07-26  | SOLVED | Modul Faktur Pembelian & Penjualan (Invoicing - PUR-02 & SL-01) Remediation Audit (DBV-69): Pembersihan 6 (enam) halusinasi skema dan 3 (tiga) guardrail salah tempat pada `routes/sales_api.py` dan `routes/purchase_api.py` sesuai rekomendasi `/code-reviewer`. (1) Menghapus kolom fiktif (`inv_item_kode`, `lot_id`, `qty`, `satuan`) dari query `INSERT INTO sales_invoice_lines` agar 100% sesuai DDL DBV-69 di `runner.py`. (2) Memperbaiki query relasional master `inv_items` dan `inv_categories` agar menggunakan Semantic Key (`is_active`, `category_kode`, `coa_persediaan_kode`, `coa_hpp_kode`, `coa_penjualan_barang_kode`), menghapus penggunaan `aktif=1` dan `_id` lawas. (3) Memperbaiki guardrail mutasi inventori keluar (`inv_movements` OUT) agar tidak memblokir item yang memiliki `cost_center`, melainkan mematuhi aturan akuntansi `jenis != 'JASA'`. (4) Menambahkan Loud Failure Guard PSAK 14 untuk menolak penjualan item `FISIK` dengan `harga_beli_wa <= 0` (mencegah HPP Rp 0 siluman). (5) Memperbaiki penulisan empty string pada referensi FK `cost_center` di `inv_movements` IN/OUT menjadi `None` untuk mencegah pelanggaran Foreign Key constraint di SQLite. |
| 2026-07-26   | 2026-07-26  | SOLVED | Modul Pembayaran Hutang & Penerimaan Piutang (Payments & Receipts - AP/AR) Audit & Repair (DBV-69): Perbaikan rute API Client di `frontend-v2/src/api/purchase.js` dari `/sales/payments` ke `/sales/payments-in` untuk mengatasi 404 pada pencatatan penerimaan piutang. Perbaikan resolusi COA Bank pada `create_payment_in` (`routes/sales_api.py`) agar mengkueri `coa_kode` dari master `bank_accounts` (menutup celah Uji #5 di mana jurnal debit selalu jatuh ke kas default). Hardening model Pydantic (`PaymentOutBody`, `PaymentInBody`) melalui `@model_validator(mode='before')` yang secara agresif menolak input `bank_account_id` integer. Penambahan validasi sisa hutang/piutang aktual pada level backend (`create_payment_out`, `create_payment_in`) untuk memblokir pembayaran yang melebihi tagihan faktur, disertai pencegahan nilai moneter negatif/nol (*Negative Money Exploit* Uji #1). Penerapan *Poka-Yoke* dan konsolidasi *Semantic Key* invoice pada antarmuka React V2 (`PurchasePaymentsPage.jsx`, `SalesPaymentsPage.jsx`). Pembuatan dokumen sign-off resmi di `docs/sign_offs/2026-07-26_Payments_Receipts_Audit_SignOff.md`. |
| 2026-07-26   | 2026-07-26  | SOLVED | Modul Faktur Pembelian & Penjualan (Invoicing - PUR-02 & SL-01) Audit & Repair (DBV-69): Perbaikan kontrak tipe data `kurs` dari Decimal ke `str` pada model Pydantic (`InvoiceBody`, `SalesInvoiceBody`). Penghapusan ghost columns (`total_before_tax`, `total_tax`) dari query `INSERT INTO sales_invoices` agar 100% selaras dengan fisik tabel DBV-69 di `runner.py`. Penambahan kolom dan handling RAB (`rab_komponen_kode`, `rab_ref_meta`) pada baris invoice pembelian (`purchase_invoice_lines`). Penambahan validator `prevent_discount_overflow` untuk menutup celah *100x Multiplier / Negative Money Bug #2* (diskon melebihi nominal baris). Penyempurnaan logika Auto-Resolve `default_coa_kode` dari master Vendor dan Customer. Peningkatan ergonomi UI/UX React V2 (`PurchaseInvoicesPage.jsx`, `SalesInvoicesPage.jsx`) dengan penerapan komponen `<SearchableSelect>` untuk pemilihan Vendor/Customer serta input teks moneter untuk `kurs`. Pembuatan laporan sign-off resmi di `docs/sign_offs/2026-07-26_Invoicing_Module_Audit_SignOff.md`. |

| 2026-07-25   | 2026-07-25  | SOLVED | DDL Hardening Inventory Domain (DBV-69): Perbaikan tiga hutang teknis DDL pada domain Inventory. (1) Penambahan FK constraint `REFERENCES coa(kode) ON DELETE RESTRICT` pada tiga kolom COA di `inv_categories` (`coa_persediaan_kode`, `coa_hpp_kode`, `coa_penjualan_barang_kode`) — mencegah Orphaned COA Reference jika kode COA dihapus. (2) Standarisasi `created_by` dan `updated_by` dari `INTEGER REFERENCES users(id)` menjadi `TEXT DEFAULT 'system'` pada lima tabel master inventory (`inv_categories`, `inv_locations`, `inv_items`, `inv_lots`, `inv_stocktakes`) — menyelaraskan tipe data audit trail dengan standar seluruh sistem ERP. (3) Injeksi kolom `link_01 TEXT DEFAULT NULL` pada tabel `inv_stock_balances` yang sebelumnya hanya memiliki `link_02` (melanggar mandat Universal Expansion Field DBV-66/68). |
| 2026-07-24   | 2026-07-24  | SOLVED | Schema Hardening (DBV-68/RC29-v4): Perbaikan fatal kolom `lembur_jam` pada `gaji_lines` dari INTEGER menjadi `REAL` untuk presisi perhitungan jam. Injeksi Node Identity (`branch_id`) pada 4 tabel turunan master lokal (`vendor_bank_accounts`, `customer_bank_accounts`, `employee_bank_accounts`, `worker_bank_accounts`). Injeksi ekspansi `link_02` pada 9 tabel inventory dan staging. Melakukan *revert* sukses atas Sunken Flaw (injeksi ilegal `branch_id` pada 5 tabel master global) berdasarkan pengecualian ketat dari Database Dictionary. |

| 2026-07-14   | 2026-07-14  | SOLVED | Security & Architecture Audit (DBV-63/RC29-v3): Penutupan celah Zero-Sum bypass (PSAK 1) pada Offline Sync Replication di `routes/import_routes.py` menggunakan gerbang validasi Total Debit == Total Kredit secara mandiri. Perbaikan inkonsistensi arsitektur *hardcoded path* `__file__` pada `core/numbering.py` dan `core/version.py` dialihkan sepenuhnya ke `app_paths.BASE_DIR` agar tahan terhadap kompilasi Executable (Nuitka). Penyeragaman konversi desimal pada Reversal Entry menggunakan `core.money.from_sen()` di `core/journal_service.py`. Pembersihan 185 baris duplikat redundan pada `routes/settings_api.py`. |
| 2026-07-12   | 2026-07-12  | SOLVED | Financial Core & API Contract Hardening (DBV-63/RC29-v3): Pembersihan masif pelanggaran tipe data uang (`float`) di seluruh basis kode (`reports_api.py`, `transactions_api.py`, `purchase_api.py`, `sales_api.py`, `dashboard_api.py`). Mengembalikan seluruh perhitungan dan _JSON response_ ke tipe `Decimal` murni dan Integer Sen untuk menjamin kepatuhan absolut pada kontrak _No Float/REAL for Money_. Mencabut _anti-pattern_ manipulasi payload `[AUTO]` pada _Frontend React_ (Kas Masuk, Kas Keluar, Jurnal Umum, dan modul Payroll) dan merombak `TrxBody.no_dokumen` menjadi `Optional[str]` di Backend, sehingga penomoran dokumen sepenuhnya diotomatisasi secara RESTful dan murni di server. Pembersihan _dead-code comments_ sisa agen lama yang memberikan ilusi penyelesaian masalah _float_. |
| 2026-07-12   | 2026-07-12  | SOLVED | Semantic Key Migration (Pajak Transaksional): Audit dan resolusi kerentanan relasional pada arsitektur perpajakan. Mengonversi `tax_rate_id` (INTEGER) menjadi `tax_rate_kode` (TEXT) pada tabel `purchase_invoice_line_taxes` dan `sales_invoice_line_taxes` (`migrations/runner.py`) serta melengkapinya dengan Foreign Key REFERENCES ke `tax_rates(kode)`. Merombak *UNION query* pada `reports_api.py` yang sebelumnya melakukan JOIN buta pada `invoice_id` dan gagal membaca pajak secara proporsional. Memperbaiki *fatal bug* pada *endpoint* `INSTANT CASH PURCHASE` (`purchase_api.py`) yang tersembunyi dan masih menulis parameter usang `tax_id` / `tax_nominal` secara paksa ke dalam tabel `purchase_invoice_lines`. Pembersihan residu `tax_rate_id` di Payload Pydantic dan _Frontend React_ (`SalesInvoicesPage.jsx`, `PurchaseInvoicesPage.jsx`) diganti sepenuhnya menggunakan pengiriman *string kode* pajak murni. Dokumen teknis `MASTER_MAP_DB.md` dan `DATABASE_DICTIONARY.md` telah disinkronkan. |
| 2026-07-11   | 2026-07-11  | SOLVED | Tech-Debt Resolution (DBV-64): Refactored `saldo_awal` table dari kolom tunggal `saldo` menjadi `debit` dan `kredit` (Double-entry) untuk menambal ambiguitas Contra Account. Menambahkan FK `REFERENCES coa(kode) ON DELETE SET NULL` pada `bank_statements.coa_lawan` disertai Pydantic `@field_validator` untuk konversi empty string. Memperbaiki *bug* rendering timezone UTC di frontend-v2 (`BankImportPage.jsx` & `SaldoAwalPage.jsx`) dengan *native* JavaScript `new Date(val + 'Z').toLocaleString()`. |
| 2026-07-10   | 2026-07-10  | SOLVED | Subledger Integrity Hardening (DBV-62): Menambahkan FK `REFERENCES coa(kode)` pada `bank_accounts`, `bank_statement_lines`, `purchase_invoice_lines`, dan `sales_invoice_lines`. Melakukan nullifikasi kolom opsional (konversi `DEFAULT ''` menjadi `DEFAULT NULL`) untuk `cost_center` beserta penambahan FK ke `cost_centers` pada seluruh tabel Subledger. Mengubah nilai default pada kolom partner (`customer_kode`, `vendor_kode`, `employee_kode`, `worker_kode`) di tabel *Bank Statement* menjadi `NULL`. Menginjeksi kolom traceability (`branch_id`, `created_at`) pada seluruh tabel `_lines` transaksi secara eksplisit untuk menjamin kepemilikan data cabang (Post-Audit Fix). Menyatukan penamaan "referensi luar" (sebelumnya `external_ref`, `external_reference`) menjadi `no_ref_eksternal` secara absolut pada seluruh DDL, Pydantic Model, dan _API Routes_ (`sales`, `project`, `import`) untuk menghapus asumsi (*assumptive naming*). Memperbaiki **CRITICAL P0 Crash** pada `sales_api.py` yang sebelumnya melemparkan `external_reference` & forex data ke `JournalPayload` (berpotensi _TypeError 500_). Memperbaiki **P0 Crash** pada `reports_api.py` (Laporan Operasional) akibat pemanggilan nama kolom _legacy_ `m.referensi` di SQLite. Penyelarasan Pydantic Payload di sisi **Frontend React (V2)** pada halaman `SalesPaymentsPage`, `PurchasePaymentsPage`, dan `InventoryMovementsPage` (`no_referensi` \u2192 `no_ref_eksternal` / `ref_dokumen`) agar parameter tersambung secara mulus ke API tanpa terabaikan. Di sisi backend, model Pydantic difaktor ulang untuk otomatis mengonversi *empty string* menjadi `None` menggunakan `@field_validator` demi menjaga integritas data ke DB. |
| 2026-07-10   | 2026-07-10  | SOLVED | PPh 21 Progressive Refactor (DBV-61): Mengganti logika perhitungan PPh 21 dari *flat-rate* menjadi *metode disetahunkan* dengan lapisan tarif progresif (5%, 15%, 25%, 30%, 35%) di `payroll/core/tax_calculator.py`. Update skema tabel `gaji_lines` dan `upah_lines` di `MASTER_MAP_DB.md` dan `migrations/runner.py` untuk mengakomodasi detail potongan BPJS (JKK, JKM, JHT, JP). Termasuk perbaikan *dead code* di `payroll_calculator.py` dan perbaikan `bruto_sen` logic. Sinkronisasi dokumen `MASTER_MAP_FLOW.md` dan versi ke DBV-61. |
| 2026-07-09   | 2026-07-09  | SOLVED | Database Admin Toolkit (SYS-02) Migration: Pemisahan dan isolasi logika kritis administrasi database (Auditor Skema dan Inisialisasi DB) dari aplikasi utama ke dalam *standalone toolkit* (`ADMIN TOOLS/db_admin_toolkit.pyw`). Toolkit ini mengemas kode sumber `migrations/runner.py` beserta UI `DB_TEST.HTML` menjadi satu kesatuan (Air-gapped Logic). Dilengkapi dengan skrip `build_toolkit.py` untuk perakitan otomatis dan server web lokal (FastAPI) bawaan untuk menyajikan antarmuka *Schema Drift Auditor* secara mandiri, sehingga meminimalkan beban *routing* dan menutup celah keamanan dari *endpoint* eksperimental di aplikasi operasional. Pembuatan dokumentasi khusus `PANDUAN_TOOLKIT.md`. |
| 2026-07-08   | 2026-07-08  | SOLVED | Node Provisioning & Main Valve Integration: Penyatuan fungsionalitas *DB Switcher* dan *Module Lock* ke dalam satu ekosistem mandiri `master_setup_wizard.py`. Perbaikan antarmuka (Dark Theme GUI) untuk Manajemen Hak Akses Modul cabang yang membaca langsung struktur SQLite. Penyusunan dokumentasi komprehensif `SYSTEM_ARCHITECTURE_PRD.md`, *Visual Flowchart*, dan `PANDUAN_ADMIN_TOOLS.md`. Dokumentasi arsitektur perihal keputusan penundaan gembok API backend didaftarkan ke `TECHNICAL_DEBT.md` demi efisiensi operasional *offline-first database* tanpa enkripsi. |
| 2026-07-05   | 2026-07-05  | SOLVED | Backend ALM & Production Readiness: Migrasi "Ghost Process" protection dari file lock `.lock` lama dan *taskkill* usang ke OS-Level Mutex yang kokoh (menggunakan `ctypes.windll.kernel32.CreateMutexW`) pada `main.py` dan `run_coffee.pyw`. Implementasi *State Machine* (`LifecycleManager`) via `core/context.py` yang dilindungi dengan `threading.Lock()` untuk menjamin integritas transisi saat *booting*. Penambahan infrastruktur *observability* modern di `routes/health_api.py` (`/live`, `/ready`, `/version`) yang terkoneksi langsung dengan status *Lifecycle*. Pembuatan *Test Suite* perilaku (*Behavioral Testing*) komprehensif menggunakan `pytest` untuk *Thread Safety* (1 Writer, 100 Reader), Crash Recovery (simulasi OS Mutex release), dan *Health Endpoint Matrix*. Penambahan Pipeline CI/CD `.github/workflows/pytest.yml`. Tidak ada logika bisnis (*routes/*) maupun struktur database (*schema*) yang dimodifikasi. |
| 2026-07-03   | 2026-07-03  | SOLVED | Pre-Lock DDL Hardening (DBV-60): Resolusi pelanggaran *Semantic Key* lintas-domain pada `payment_out_header` dan `payment_in_header` dengan mengubah `bank_account_id` (INTEGER) menjadi `bank_account_kode` (TEXT). Memperbaiki *silent data loss* kritis pada `payment_in_header` di mana kolom bank hilang dari skema fisik. Normalisasi seluruh parameter query *seed functions* (`runner.py`) dari *positional* (`?`) menjadi *named parameters* (`:param_name`). Pembaruan menjangkau 8 file *backend* dan *frontend* (React V2 & Vanilla V1). |
| 2026-07-02   | 2026-07-02  | SOLVED | Database Integrity & BSL Data Corruption Fixes (DBV-60): Menambahkan Foreign Key constraint pada `purchase_orders.vendor_kode`, `sales_orders.customer_kode`, dan `payment_out_header.bank_account_id` di `runner.py`. Memperbaiki critical bug (P0) di `banking/services/statement_service.py` — *positional argument* (`id_line`) terlewat saat memanggil `insert_statement_line`, menyebabkan *silent data corruption* pada kolom `id` dan `index_id` di `bank_statement_lines`. Memperbaiki bug *variable name* (`stmt_id` → `stmt_index_id`) pada 4 fungsi di `statement_repo.py` yang menyebabkan *NameError*. Mengubah `void_statement_lines` dari *soft delete* (`UPDATE SET is_void=1`) ke *hard delete* (`DELETE`) untuk mencegah *PK collision* saat *re-split*. Menghapus *hyphen* dari *suffix split* BSL (`BSSBY2606001A` bukan `BSSBY2606001-A`) sesuai konvensi format tanpa *hyphen* di database. |
| 2026-07-02   | 2026-07-02  | SOLVED | Full Documentation Audit & Sync (DBV-60): Melakukan audit komprehensif pada struktur modul backend (rute API), aliran data bisnis (MASTER_MAP_FLOW), dan tata letak frontend-v2. Memperbarui `MASTER_MAP_DB.md`, `DATABASE_DICTIONARY.md`, `MASTER_MAP_MODULES.md`, dan `MASTER_MAP_FLOW.md` agar 100% selaras dengan implementasi `migrations/runner.py` dan arsitektur RC29-v2. Memastikan pembaruan untuk Modul Inventori, Rekonsiliasi Bank, dan logika *tax deduction* tergambar dengan benar di dokumentasi operasional. |
| 2026-06-30   | 2026-06-30  | SOLVED | Master Data Relational UI Refactoring & Frontend UX (DBV-60): Konsolidasi masalah `id` vs `kode` pada seluruh form relasional (Foreign Key). Menghapuskan entri input teks bebas secara tuntas dari seluruh form master data (Vendor, Customer, Proyek, Kategori Aset, dll) menjadi `<select>` yang diikat kuat dengan `kode` untuk menjaga referential integrity. Khusus pada transaksi bervolume baris besar seperti *Journal*, *Purchase Invoices*, dan *Sales Invoices*, mengimplementasikan komponen baru kustom `<SearchableSelect>` untuk mengeliminasi siksaan *scrolling* ratusan entitas. Menambahkan *Auto-add row on Tab* dan *Sticky Table Header* untuk percepatan operasional *Data Entry*. Meluruskan arsitektur data agar seluruh input di antarmuka patuh secara absolut kepada konvensi *Semantic Key* backend. |
| 2026-06-30   | 2026-06-30  | SOLVED | Smart COA Auto-Resolve Fatal Bug Fixes & JASA Bypass: Melakukan eksekusi perbaikan kritis pada `routes/purchase_api.py` terkait skema `inv_categories` dan `inv_items`. Menyelaraskan query kolom FK dari integer `id` menjadi `kode` (TEXT), memperbaiki pengecekan `aktif=1` menjadi `is_active=1`, serta menggabungkan *duplicate query* data item menjadi satu query yang solid (*single pass*) yang diteruskan melalui struktur `prepared_lines` hingga ke modul jurnal dan inventori (Ghost Movement). Menambahkan filter cerdas `jenis != 'JASA'` pada blok mutasi gudang agar item layanan/jasa tidak pernah tercatat ke dalam `inv_movements` atau stok fisik, melainkan langsung menjadi beban/HPP. Poka-Yoke COA Filtering juga diimplementasikan pada `PurchaseInvoicesPage.jsx` untuk membatasi opsi *dropdown* Akun Biaya Utama hanya pada akun aktif tingkat akhir (*leaf*) yang berawalan 5 (HPP), 6 (Beban), 8 (Pendapatan/Beban Lain), dan 9, mencegah salah entri kas/bank/hutang. |
| 2026-06-29   | 2026-06-29  | SOLVED | Node Architecture & Whitelist Audit Remediation: Perbaikan masif pada struktur *Branch ID* dan *Semantic Key*. Endpoint `branches_api.py` diperketat dengan validasi otorisasi `get_head_branch_id` dan penambahan field `kode`, `pic_employee_kode`, `zona_waktu`. Perbaikan bug *semantic key corruption* pada `settings_api.py` (insersi `safe_code`). Pada UI `BranchesPage.jsx`, form di-update dan akses mutasi (Create, Edit, Toggle) dikunci menggunakan variabel `isGlobalNode` (Loud Failure UI Guard). Selain itu, aturan *The Semantic Key Override Rule* ditambahkan ke `.agents/AGENTS.md` untuk mencegah AI berasumsi keliru terhadap `AUTOINCREMENT` pada ekosistem *offline-first distributed database*. |
| 2026-06-26   | 2026-06-26  | SOLVED | Laporan Solusi Audit Eksternal & Counter-Audit (DBV-60): Peningkatan integritas sistem dan kepatuhan akuntansi secara menyeluruh. DDL diperketat: ON DELETE CASCADE dihapus dari seluruh tabel transaksi finansial (journal_lines, gaji_lines, upah_lines, payment_out_lines, purchase_invoice_lines, sales_invoice_lines, dll) dan diganti menjadi RESTRICT. Referensi entitas di GL dan subledger (customer_kode, vendor_kode, employee_kode, worker_kode, cost_center) diubah dari SET NULL ke RESTRICT. Presisi mata uang: Kolom `kurs` pada tabel invoice dan payment diubah dari tipe `REAL` (floating point) menjadi `TEXT` untuk menghindari _loss of precision_, didukung dengan _helper_ baru `kurs_to_decimal()` di `core/money.py`. Logika aplikasi (purchase_api, sales_api, project_api) di-patch: Memperbaiki bug kegagalan void jurnal akibat referensi fiktif, menginjeksi Guard A pada Sales Invoice Void, dan memperbaiki bug guard hapus proyek (`journal_lines`). Versi rilis ditingkatkan ke RC29-v2 / DBV-60. |
| 2026-06-25   | 2026-06-25  | SOLVED | Semantic Key Migration (DBV-59): Eliminasi total `INTEGER PRIMARY KEY AUTOINCREMENT` dari seluruh tabel transaksi (journal, inventory_movements, payroll, petty_cash, kasbon). Penerapan Semantic Key (`kode`) untuk Header dan Composite Key (`header_kode`, `id`) untuk Lines. **Pengecualian**: `petty_cash` dan `bank_statements` tetap menggunakan `index_id` sebagai PK (bukan `kode`), sesuai kontrak Legacy Semantic Key di DATABASE_DICTIONARY.md. Termasuk pembaruan routing API dan Service layer untuk membuang ketergantungan `id` (int). |
| 2026-06-25   | 2026-06-25  | SOLVED | Semantic Key Semantic Cleanup & Audit (DBV-56): Pembersihan ekstensif kode legacy (kolom `id` integer) pada backend modul *Sales* dan *Purchase*. Parameter API disesuaikan dari `invoice_id` menjadi `invoice_kode`. Seluruh kueri relasional tabel anak dan _payments_ di-patch menggunakan _Composite Key_ yang benar (header_kode, invoice_kode). Relasi rekonsiliasi kas/bank di _Purchase_ dan _Sales_ dikoreksi ke `bank_statement_index_id`. Termasuk mencabut logika asumsi tabel `receipts` yang salah merujuk kolom fiktif `bank_coa` dan `bank_statement_id` demi kepatuhan ketat pada DDL DBV-56. |
| 2026-06-25   | 2026-06-25  | SOLVED | Semantic Key UI/UX Remediation: Penyelarasan ekstensif antara Pydantic Models (Backend) vs React Payload (Frontend) pada modul Kas Kecil dan Kasbon. Penghapusan variabel fiktif/asumsi form di UI (seperti `coa_kode` pada Kas Kecil, `target_type` & `bank_account_id` pada Kasbon) agar sesuai kontrak backend. Serta mengikat endpoint API frontend (`payroll.js`) sepenuhnya ke `kode` alih-alih `id` (integer) peninggalan versi lawas. |
| 2026-06-24   | 2026-06-24  | SOLVED | Semantic Key Migration (DBV-56): Eliminasi total `INTEGER PRIMARY KEY AUTOINCREMENT` dari seluruh tabel transaksi (journal, inventory_movements, payroll, petty_cash, kasbon). Penerapan Semantic Key (`kode`) untuk Header dan Composite Key (`header_kode`, `id`) untuk Lines, demi integritas audit trail, clean architecture, dan persiapan transisi database di masa depan. **Pengecualian**: `petty_cash` dan `bank_statements` tetap menggunakan `index_id` sebagai PK (bukan `kode`), sesuai kontrak Legacy Semantic Key. Termasuk pembaruan routing API dan Service layer untuk membuang ketergantungan `id` (int). |
| 2026-06-24   | 2026-06-24  | SOLVED | Node Identity Setup (DBV-56): Implementasi "Blank Slate Protocol" dan Loud Failure Guard UI (Gatekeeper Frontend). Injeksi endpoint /api/setup-node. Integrasi arsitektur Offline-to-Online Sync untuk penentuan Pusat/Cabang secara otonom tanpa merubah DDL fisik. |
| 2026-06-23   | 2026-06-23  | SOLVED | Branch Architecture & DDL Refactor (DBV-56): Resolusi `SYSTEM_ROOT` 00000, implementasi perlindungan operasional *Loud Failure*, injeksi otorisasi pusat pada Master Data, serta migrasi DDL `runner.py` masif untuk `access_scope` dan `link_01` (40+ tabel transaksional). |
| 2026-06-21   | 2026-06-21  | SOLVED | T009-A: Memperbaiki kerentanan *Silent Data Loss* pada *Partial PUT* di `BankStatementsPage.jsx`. Modifikasi payload frontend agar mengekstrak dan mengirimkan ke-8 *field* wajib (`coa_lawan`, `cost_center`, `flag_export`, `nama_pihak`, dll) beserta `version` secara eksplisit, memenuhi aturan ketat `StrictBaseModel` (extra='forbid') backend dan mencegah penghapusan data secara diam-diam. |
| 2026-06-21   | 2026-06-21  | SOLVED | T009-B: Formating Nominal Bank Statements — Mengembalikan render nominal (angka) dengan signage matematis (+/-) sesuai arah arus kas (CR/DB), dipadukan styling warna hijau/merah dinamis, selaras dengan standard display React v1. |
| 2026-06-21   | 2026-06-21  | SOLVED | UI/UX & API: Resolusi "COA Jurnal" dan "Menu Lambat" — Implementasi *Promise Caching* pada `frontend-v2/src/api/coa.js` untuk mengatasi fenomena "N+1 Bottleneck" yang membombardir backend dengan puluhan request simultan saat merender `<CoaSelect>`. |
| 2026-06-19   | 2026-06-19  | SOLVED | UI/UX Impeccable Phase Refactor — Perombakan antarmuka React V2 secara masif ke desain "Impeccable" (Modal Side-by-side, high-density tabular input, font tabular 13px, tema warna Fantastic 4 2025) pada seluruh halaman transaksi utama (Jurnal Umum, Kas Masuk/Keluar, Kas Kecil, Tagihan Pembelian/Penjualan, dan Penggajian). Penambahan shortcut dinamis Dashboard, serta proxy Vite untuk Audit DB (/db-test). |
| 2026-06-19   | 2026-06-19  | SOLVED | UI/UX V2 API Sync & Routing Fixes — Sinkronisasi path API frontend ke backend (Inventory, Petty Cash, Tax, Project), penambahan proxy Vite untuk `/inv`, perbaikan bug leading-slash React Router di `App.jsx`, dan mapping parameter query laporan keuangan. |
| 2026-06-18   | 2026-06-18  | SOLVED | UI/UX V2: Jurnal Umum (FIN-02) — Implementasi antarmuka frontend-v2 Jurnal Umum lengkap dengan integrasi backend, filter pencarian, dan void flow. |
| 2026-06-18   | 2026-06-18  | SOLVED | UI/UX V2: T009-A Remediation — Menerapkan Optimistic Locking, Patch Semantics Backend, dan Controlled React Inputs untuk eliminasi risiko lost-update. |
| 2026-06-17   | 2026-06-17  | SOLVED | 6-TASK Audit Remediation: Resolusi 100% false-positive scanner statis, migrasi hard delete ke soft delete (Inventory), perbaikan kelengkapan `source_type`/`source_id` jurnal Kasbon (Payroll), injeksi guardrail validasi versi hapus (RAB), dan penciptaan Database Dictionary sebagai pengawal standar teknis backend. |
| 2026-06-17   | 2026-06-17  | SOLVED | Import Mutasi Bank (T008): Implementasi fitur upload CSV mutasi bank (BCA Bisnis) ke tabel staging `bank_statements` (BNK-02). Meliputi filter akun aktif, parse dan insert mutasi, serta tabel riwayat log import. Termasuk perbaikan *prop contract* pada komponen `DataTable.jsx` (`header`/`accessor` dikoreksi menjadi `label`/`key`/`render(value)`). |
| 2026-06-16   | 2026-06-16  | SOLVED | T007-FOLLOWUP: DataTable.jsx ditambahkan prop rowStyle untuk mendukung void/inactive row styling tanpa custom table markup. Diterapkan pertama kali di BankAccountsPage.jsx. |
| 2026-06-16   | 2026-06-16  | SOLVED | Master Rekening Bank (T007): Implementasi UI list rekening bank, form Create & Edit, Soft Delete (Void) & Reactivate. Didesain frontend-only mematuhi kontrol ERP tanpa opsi "Buat COA Baru". |
| 2026-06-15   | 2026-06-15  | SOLVED | COA Void System: Menghapus hard delete pada master COA dan menggantinya dengan logika penonaktifan akun (void system), penambahan filter hide/show akun tidak aktif, fungsi reactivate akun, serta penyesuaian UI. |
| 2026-06-11   | 2026-06-11  | SOLVED | Core Layer Fix: Perbaikan fatal import di reconciliation_service, log NameError di db_adapter, IntegrityError pada void_journal, database driver-agnostic di idempotency.py, dan field orphan pada model AssetCategoryBody. |
| 2026-06-11   | 2026-06-11  | SOLVED | DBV-54 Comprehensive Refactor: Standardisasi `TransactionStatus` ke `str, Enum`, koreksi 31 hardcoded SQL strings menjadi UPPERCASE, integrasi `ROUND_HALF_UP` dan `from_sen(0)` pada `money.py`, migrasi identitas lintas domain Payroll (`_id` ke `_kode`), implementasi logger pada 50+ bare exceptions, upgrade Pydantic v2 (`@field_validator`), aktivasi SQLite WAL Mode (`isolation_level="IMMEDIATE"`), serta penghapusan logika usang `kasbon_fifo.py` demi kepatuhan PSAK. |
| 2026-06-10   | 2026-06-10  | SOLVED | UI/UX & ERP Guardrails: Perbaikan filter COA Staging Bank (Kategori 2 Liabilitas CR) & perhitungan tab dinamis. Sinkronisasi panduan operasional agar sejalan dengan Modul AR. |
| 2026-06-09   | 2026-06-09  | SOLVED | GAP 1 Phase A-C: RAB Cross-Domain Linkage — Ditambahkan field `inv_item_kode` dan `source_worker_kode` pada model, rute, service, dan repositori modul RAB (`rab_komponen`, `rab_ahs_komponen`) untuk integrasi ke modul Inventory dan Payroll (RC25-v5 / DBV-54). |
| 2026-06-08   | 2026-06-08  | SOLVED | DBV-50 Hotfix: Perbaikan sanitasi employee_kode & worker_kode pada service jurnal, pemulihan diagnostics IntegrityError (anti-swallowing), dan pembersihan orphan journal_header. |
| 2026-06-08   | 2026-06-08  | SOLVED | System Assessment & Hardening: Period lock injection, transaction concurrency fix, and endpoint protection. |
| 2026-06-08   | 2026-06-08  | SOLVED | DBV-50 Hotfix: Poka-Yoke Bug Fixes — Perbaikan dropdown filter kasbon report (_kode), remap merge_engine (worker_kode), dan duplikasi import models.py. |
| 2026-06-07   | 2026-06-07  | SOLVED | DBV-50 Hotfix: Validation Engine V-04 (Subledger Personalia) — Perbaikan atribut employee_kode dan worker_kode pada rules.py akibat sisa migrasi DBV-50. |
| 2026-06-05   | 2026-06-05  | SOLVED | FASE 1 & 2: Inventory & RAB UI/UX Polish — Centralized autonumbering for RAB Projects & Inventory Master (Category, Location, Item). UI/UX enhancements on modal forms (disabled input with [Otomatis] placeholder, text-transform). |
| 2026-06-04   | 2026-06-04  | SOLVED | RC25-v2: Logic Bugfixes — Perbaikan insert total Stocktake (M-147) & missing worker columns export (M-051). |
| 2026-06-02   | 2026-06-02  | SOLVED | DBV-47: The _id vs _kode Contract Fixes — Migrasi employee_id ke employee_kode dan member_id ke worker_kode lintas domain transaksi. |
| 2026-06-02   | 2026-06-02  | SOLVED | TASK-10: Schema Drift Auditor Fix — Sinkronisasi dynamic DBV versioning pada verifier.py agar akurat mendeteksi perubahan DBV-47. |
| 2026-05-31   | 2026-05-31  | SOLVED | Runner & Merge Engine Stabilization: Eksekusi patching runner.py dan merge_engine.py menggunakan utility ad-hoc. Penguatan test suite (test_schema, test_tax). |
| 2026-05-30   | 2026-05-30  | SOLVED | Petty Cash Reports: Implementasi Laporan Kas Kecil & Ekspor Excel via routes/reports_api.py. |
| 2026-05-30   | 2026-05-30  | SOLVED | Bundle & Staging System: Implemented sync_bundle and sync_staging schema, sync_id_map for persistent ID mapping, and updated Merge Engine for staging workflows. |
| 2026-05-30   | 2026-05-30  | SOLVED | Poka-Yoke COA Filtering: Implemented strict COA selection filters (by prefix) in aset.js and global account settings (settings.js). Integrated Subledger principles and updated Awampedia (materi.js) documentation. |
| 2026-05-29   | 2026-05-29  | SOLVED | Merge Engine Safety Audit (DBV-46): Phase 1 Schema Hardening (Invoice duplicate protection with UNIQUE(branch_id, no_invoice)) and Phase 2 Pre-flight Conflict Detection + Prefix Validation guard in generate_kode(). |
| 2026-05-29   | 2026-05-29  | SOLVED | Multi-Branch Offline Sync (Merge Engine): Finished full architecture and UI integration (T-003 to T-011). Implemented export-sync, import-sync via SQLite Attach DB, branches UI CRUD, sidebar navigation, and created SOP_MULTI_BRANCH_OFFLINE.md. (RC25-v1 / DBV-45). |
| 2026-05-28   | 2026-05-28  | SOLVED | DBV Informational Sync: Aligned all static comments and logs in runner.py and verifier.py to current physical version DBV-44 (RC25). Updated config/seed_manifest.json required_values for schema_version to include 40, 41, 42, 44 to reflect all successfully seeded versions and ensure robust DML verification without impacting code execution or schema structure. |
| 2026-05-27   | 2026-05-27  | SOLVED | Accounting System Integrity: Fix bare except, scalar refactor, and added TODO [AUTH-PENDING] marker for void_by tracking pending auth system implementation. |
| 2026-05-26   | 2026-05-26  | SOLVED | GAP 1: Validasi D=K pada Saldo Awal — Endpoint lock dan update saldo=0 untuk kepatuhan No Delete. |
| 2026-05-26   | 2026-05-26  | SOLVED | GAP 2: Traceability Dokumen (DBV-43) — Kolom no_ref_eksternal dan no_faktur_pajak untuk purchase/sales invoices. |
| 2026-05-26   | 2026-05-26  | SOLVED | GAP 3: Cegah Kebocoran Biaya via Period Lock — Validasi status 'PENDING' pada depreciation_schedule sebelum tutup buku. |
| 2026-05-26   | 2026-05-26  | SOLVED | RC25-v1 Release (DBV-42): Lanjutan integrasi & arsitektur enterprise. Pilar 1 (Tax Base/DPP Ledger), Pilar 3 (Idempotency API), dan Pilar 4 (Perpetual Inventory to GL) terintegrasi penuh tanpa hambatan. |
| 2026-05-26   | 2026-05-26  | SOLVED | Hybrid ID Sync (DBV-41): `journal_header.external_reference` ditambah untuk menyimpan ID offline asli. `no_dokumen` pusat di-generate via `generate_kode` (JRN-YYMM-XXX). Duplicate check import sync dialihkan ke `external_reference`. `source_type` hardcoded `'OFFLINE_SYNC'` pada semua import dari offline node. |
| 2026-05-26   | 2026-05-26  | SOLVED | Tax Foundation (RC24-v79 / DBV-40): PPh 23 & PPh 4 ayat 2 implementation via BY FLAG strategy — Added `is_pkp`, `default_wht_jenis` to vendors; `tax_rate_id`, `wht_nominal`, `wht_flag` to purchase_invoice_lines. Core module `tax_helper.py` with 5 functions (calculate_wht, generate_tax_journal_lines, verify_journal_balance, get_default_tax_coa). Double-entry journal auto-generated saat posting. |
| 2026-05-26   | 2026-05-26  | SOLVED | Bank Reconciliation Module (Tahap 2, RC24-v79 / DBV-40): Auto-match engine, manual match UI, CSV import service. API endpoints `/api/bank-lines/unreconciled`, `/api/bank-lines/{id}/candidates`, `/api/bank-lines/match`. Backend service `core/reconciliation_service.py` with 5 functions. Frontend split-view (views/bank_reconciliation.html + static/js/bank_reconciliation.js). |
| 2026-05-24   | 2026-05-24  | SOLVED | Sales & AR Finalization (TASK 14, FASE 1–5): final endpoint `/api/sales/payments` + `/api/sales/summary`, registrasi `sales_router`, integrasi `GL_SALES`, dan seluruh bug validasi ditutup tanpa pending. |
| 2026-05-23   | 2026-05-23  | SOLVED | Offline Delegation Sync — Added export-sync and import-sync endpoints for offline delegation/branch data sync (RC24-v78 / DBV-40). |
| 2026-05-21   | 2026-05-21  | SOLVED | UI/UX Guardrails: TUGAS 1–4 selesai — Aturan Emas Frontend (AGENT_RULES.md), Try-Catch Safe Router (core.js), Namespace GL_* pada 10 JS canonical, Layout lock (index.html) (RC24-v77 / DBV-38). |
| 2026-05-19   | 2026-05-19  | SOLVED | TASK-01: Transaction Status Enum — Definisi core/enums.py & migrasi kolom status_int kasbon (RC24-v77 / DBV-35). |
| 2026-05-19   | 2026-05-19  | SOLVED | TASK-00: Scan & Mapping Struktur — Pemetaan arsitektur codebase refactoring. |
| 2026-05-19   | 2026-05-19  | SOLVED | PUR: Vendor DP Payment Method — Potong Uang Muka flow, saldo check via GL, endpoint vendor-dp-balance (RC24-v77). |
| 2026-05-19   | 2026-05-19  | SOLVED | TASK_04: Instant Cash Purchase — atomic endpoint POST /api/purchase/instant-cash, InstantCashBody, claim_bank_statement, frontend modal ⚡ (RC24-v77). |
| 2026-05-19   | 2026-05-19  | SOLVED | Milestone Release: Completed all core tasks (TASK_01-05), integrated bank staging, dynamic COA with 3 parameters, COA cleanup, and activated DBV-34. |
| 2026-05-18   | 2026-05-18  | SOLVED | Future Dev: Structured future backlog logging and cleaned up completed procurement draft (RC24-v74). |
| 2026-05-17   | 2026-05-17  | SOLVED | Duplicate File Resolution (Session B): Renamed 6 files, updated imports (RC24-v73). |
| 2026-05-16   | 2026-05-16  | SOLVED | Bug Fix: Added missing is_void column to petty_cash (RC24-v70). |
| 2026-05-16   | 2026-05-16  | SOLVED | Architecture: Numbering System Redesign (Final) (RC24-v69). |
| 2026-05-16   | 2026-05-16  | SOLVED | Modul Kas Kecil (Petty Cash) Integration & Audit (RC24-v68). |
| 2026-05-16   | 2026-05-16  | SOLVED | System Integration Audit: Fixed Gaji Mingguan seeds & RAB validation (RC24-v67). |
| 2026-05-16   | 2026-05-16  | SOLVED | System Integration Audit: Cross-module numbering & registry verification (RC24-v66). |
| 2026-05-15   | 2026-05-15  | SOLVED | Frontend Architecture: Expanded RAB script loading (RC24-v65). |
| 2026-05-14   | 2026-05-14  | SOLVED | Frontend Architecture: Monolithic "Gold Bootstrap" Finalization (RC24-v61). |
| 2026-05-14   | 2026-05-14  | SOLVED | Frontend Refactor: Modular UI Standards (Session 2: #9–11) (RC24-v60). |
| 2026-05-14   | 2026-05-14  | SOLVED | Frontend Refactor: Modular UI Standards (Session 1: #1–8) (RC24-v59). |
| 2026-05-13   | 2026-05-13  | SOLVED | Frontend Architecture: ES Module Migration (Full) (RC24-v58). |
| 2026-05-13   | 2026-05-13  | SOLVED | Modular RAB Construction & Core Integration (Final) (RC24-v57). |
| 2026-05-11   | 2026-05-11  | SOLVED | Master Data Integrity Remediation: REM-01 to REM-05 alignment (RC24-v51). |
| 2026-05-11   | 2026-05-11  | SOLVED | Documentation Archive: Cleanup of solved trackers and investigation briefs (RC24-v50). |
| 2026-05-11   | 2026-05-11  | SOLVED | SAI: Structural Integrity Auditor (RC24-v49) — implemented automated schema parity cross-validation between runner.py and physical DB. |
| 2026-05-11   | 2026-05-11  | SOLVED | SAI: Strict Accounting Intelligence & Master-Driven COA (RC24-v48) — implemented strict contextual filtering and default COA mapping for partners. |
| 2026-05-11   | 2026-05-11  | SOLVED | Architecture: Hybrid Numbering Logic (RC24-v47) — implemented persistent counter with last_period tracking for robust sequential numbering across periods. |
| 2026-05-11   | 2026-05-11  | SOLVED | BNK-02-FILTERS: Reactive Bank Staging Filters (RC24-v46) — implemented client-side real-time filtering for description, direction (D/K), and nominal. |
| 2026-05-11   | 2026-05-11  | SOLVED | Architecture: Monthly Reset Numbering (YYMM-XXXX) — implemented for Bank Staging & Journal for better continuity (RC24-v45). |
| 2026-05-11   | 2026-05-11  | SOLVED | UI: Advanced Numbering Settings — added sequence padding configuration and manual counter reset (RC24-v44). |
| 2026-05-11   | 2026-05-11  | SOLVED | Architecture: Master Data Numbering Logic Sync (SDM-02) — prevent duplicate codes by checking index table (RC24-v43). |
| 2026-05-11   | 2026-05-11  | SOLVED | Frontend: Fix financial reports (REP-02, REP-03) — mapping adaptive to latest API (RC24-v43). |
| 2026-05-11   | 2026-05-11  | SOLVED | Navigation: Restore missing 'Pembelian' link and standardize module index mapping (RC24-v43). |
| 2026-05-11   | 2026-05-11  | SOLVED | Frontend: Wire trx-refactored modules ke index.html (RC24-v42) — fix broken app state akibat trx.js dihapus tanpa update HTML. |
| 2026-05-11   | 2026-05-11  | SOLVED | Frontend: Resolve modal conflict — hapus showModal/closeModal duplikat dari core.js, single source of truth di trx-refactored/modal.js. |
| 2026-05-11   | 2026-05-11  | SOLVED | Bug Fix: removePurchaseLine di purchase.js — ganti addPurchaseLine() ke _renderPurchaseInvoiceModal() (RC24-v42). |
| 2026-05-11   | 2026-05-11  | SOLVED | Bug Fix: Hapus dead code v1 di import.js (openCOAPreviewModal, toggleAllCOARows, confirmCommitCOA, importCOA-v1, commitImportCOA-v1) — v2 sudah aktif (RC24-v42). |
| 2026-05-11   | 2026-05-11  | SOLVED | Frontend: Transaction Module Refactor (trx.js) into 18 specialized modules (RC24-v41). |
| 2026-05-11   | 2026-05-11  | SOLVED | Frontend: Bank Module Decomposition into 4 specialized modules (bank_master, bank_import, bank_staging, bank_kaskecil). |
| 2026-05-11   | 2026-05-11  | SOLVED | Banking Refactor: Modularized Bank Staging & Posting Logic into banking/ package (RC24/v39). |
| 2026-05-11   | 2026-05-11  | SOLVED | BNK-02 Refactor: Entity-First Staging Logic & Smart COA Filtering (RC24/v38). |
| 2026-05-11   | 2026-05-11  | SOLVED | BNK-02 Audit Fix: 7-Item Integrity Remediation — is_void filter, Sub-Ledger Selector, Split CC, Journal Context (RC24/v37). |
| 2026-05-11   | 2026-05-11  | SOLVED | Accounting: Sub-Ledger Guard & Petty Cash Cost-Center Precision (RC24/v36). |
| 2026-05-10   | 2026-05-10  | SOLVED | Architecture: New Numbering Standard [PREFIX]-[YYMMDD]-[SEQ] (RC24/v35.1). |
| 2026-05-10   | 2026-05-10  | SOLVED | Trial Live: Documentation Consolidation & Forensic Closure (RC24/v34). |
| 2026-05-10   | 2026-05-10  | SOLVED | API Architecture: Standardized Router Prefixes & Frontend Helper Cleanup (404 Resolution). |
| 2026-05-10   | 2026-05-10  | SOLVED | Payroll Architecture: "Deactivate" Refactor (Never DELETE Compliance — ISSUE-008). |
| 2026-05-10   | 2026-05-10  | SOLVED | DIGSCAN: Forensic Audit Remediation (ISSUE-011 to ISSUE-021). |
| 2026-05-10   | 2026-05-10  | SOLVED | Payroll Fix: Resolved SyntaxError (walrus subscript) in upah_service.py. |
| 2026-05-09   | 2026-05-09  | SOLVED | RC26 Architecture: Completed domain-specific modularization (Partner, Project, Tax, Bank Account, Petty Cash). |

| 2026-05-09   | 2026-05-09  | SOLVED | Payroll Refactor: Domain-Driven Modular Refactoring (Group 8). |
| 2026-05-09   | 2026-05-09  | SOLVED | PostgreSQL Future-Proofing: Standardized DDL timestamps in runner.py. |
| 2026-05-09   | 2026-05-09  | SOLVED | Accounting Integrity: Implemented Period Lock API & Auth Stubs (Group 6.A). |
| 2026-05-09   | 2026-05-09  | SOLVED | Accounting Integrity: Implemented Strict Journal Gateway & Advanced Reversal Protocol. |
| 2026-05-08   | 2026-05-08  | SOLVED | Documentation Audit: Added ## CHANGELOG headers to all core docs. |
| 2026-05-08   | 2026-05-08  | SOLVED | PPh 23 Logic: Verified fix in v20 and aligned spec/bug tracker status. |
| 2026-05-08   | 2026-05-08  | SOLVED | Session Update: Added tax_jenis table and synced tax_rates schema. |
| 2026-05-08   | 2026-05-08  | SOLVED | Session Update: Finalized documentation audit and header sync.    |
| 2026-05-08   | 2026-05-08  | SOLVED | COA Refactor: Implemented 2-pass Excel import and on-demand category seeding. |
| 2026-05-08   | 2026-05-08  | SOLVED | Session Update: Synced COA schema (keterangan column) and redesigned tree-view UI. |
| 2026-05-08   | 2026-05-08  | SOLVED | UI Refactor: Redesigned sidebar for better categorization and operational flow. |
| 2026-05-08   | 2026-05-08  | SOLVED | UI Optimization: Enhanced COA list with hover-reveal actions and hierarchical borders. |
| 2026-05-08   | 2026-05-08  | SOLVED | COA Import/Export: Improved Excel string parsing, fixed parent lookup, and overhauled export_coa with category JOIN and hyphenated parent codes. |
| 2026-05-08   | 2026-05-08  | SOLVED | Architecture: Established 'Import & Export Protocol' as a fixed law in PROTOCOL.md. |
| 2026-05-08   | 2026-05-08  | SOLVED | Payroll Refactor: Implemented Integer Sen Contract and fixed Mandor-loan liability bug in post_upah. |
| 2026-05-08   | 2026-05-08  | SOLVED | Payroll Tax: Centralized PPh21/BPJS logic and implemented soft-delete audit trail. |
| 2026-05-08   | 2026-05-08  | SOLVED | DB Sync: Synchronized upah_lines and gaji_lines schemas in MASTER_MAP_DB.md. |
| 2026-05-08   | 2026-05-08  | SOLVED | DB Sync: Updated upah tables schema and registered upah_biaya_lapangan in MASTER_MAP_DB.md. |
| 2026-05-08   | 2026-05-08  | SOLVED | Code Cleanup: Fixed escaped triple quotes in payroll_routes.py docstrings. |
| 2026-05-08   | 2026-05-08  | SOLVED | UI Layout: Reorganized Master Data sidebar into Referensi, SDM, and COA sub-sections. |
| 2026-05-08   | 2026-05-08  | SOLVED | Payroll QA: Implemented Group 4 (Extreme Testing & Logic) with robust internal engine and netto-minus debt conversion. |

---

# Changelog: coffee.co GL

## [RC26-v1] (DBV-56) - 2026-06-24
### Added & Fixed
- **Node Identity Setup (The Blank Slate Protocol):** Mengimplementasikan antarmuka *Setup Wizard* (Frontend Gatekeeper) untuk mencegat inisialisasi awal aplikasi yang baru di-generate. Aplikasi mengadopsi prinsip "Blank Slate" (Netral) hingga dikonfigurasi menjadi Pusat atau Cabang secara otonom melalui rute `POST /api/setup-node`. Konfigurasi ini mengunci parameter `current_branch_id` pada *database* lokal, memungkinkan *Offline-to-Online Sync* berjalan sempurna tanpa perlu merusak struktur *DDL* (`PRAGMA foreign_keys = ON` tetap dikawal 100%).
- **Branch Architecture (SYSTEM_ROOT 00000):** Menghapuskan secara utuh nilai *hardcode* `10000` dari seluruh sistem (`config/seed_branches.json` dan `config/seed_settings.json`). Sistem kini bermula dengan `SYSTEM_ROOT (0)`, menggugurkan kewajiban asumsi posisi awal, sekaligus melonggarkan ikatan absolut dari batasan *Foreign Key constraint* SQLite saat inisialisasi awal (*bootstrapping*).
- **Loud Failure Guard (Settings API):** Memperkuat utilitas `core/settings.py` dengan injeksi _Loud Failure Protocol_ pada `get_current_branch_id(c)` dan `get_head_branch_id(c)`. Apabila `branch_id` operasional masih membaca `0` (Sistem Kosong/Belum Terkonfigurasi), seluruh request transaksi akan langsung ditolak (HTTP 400).
- **Audit Logger Pathway:** Modifikasi fungsi internal `write_audit` di `core/audit_service.py` untuk menggunakan `get_current_branch_id_raw(c)` agar log instalasi dan *bootstrapping* dapat ditoreh ke database tanpa memicu *deadlock foreign key* terkait status "cabang tidak valid".
- **Global Catalog Authorization (HQ Exclusive):** Menambal seluruh jalur *Creation API* pada `routes/coa_api.py` dan `routes/partner_api.py` (termasuk modul impor Excel massal). Kini pembuatan COA, Customer, dan Vendor secara ketat memverifikasi kesamaan `current_branch_id` dengan `head_branch_id`, menegaskan kepemilikan mutlak terpusat tanpa kelonggaran *hardcoded* nol.
- **Strict DDL Refactor & Access Scope (Runner.py):** Perombakan masif skema *Database DDL* (`migrations/runner.py`). Sekitar 40+ tabel transaksi dipaksa menggunakan `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)` (sebelumnya tanpa REFERENCES). Menambahkan `link_01 TEXT DEFAULT NULL` di seluruh tabel transaksional, dan menyisipkan `access_scope TEXT DEFAULT 'LOCAL' CHECK (access_scope IN ('LOCAL','GLOBAL'))` spesifik pada tabel `users`.

## [RC25-v7] (DBV-55) - 2026-06-20 / 2026-06-21
### Added & Fixed
- **UI/UX V2 (Bank Statements):** Mengembalikan render nominal (angka) dengan signage matematis (+/-) sesuai arah arus kas (CR/DB), dipadukan styling warna hijau (`var(--color-green)`) dan merah (`var(--color-red)`) dinamis.
- **Frontend N+1 API Bottleneck:** Resolusi "COA Jurnal tidak bisa diakses" dan "Menu navigasi lambat". Mengimplementasikan *Promise Caching / Request Deduping* pada `frontend-v2/src/api/coa.js`. Memangkas jumlah *fetch* `GET /api/coa` beruntun pada render massal tabel grid (contoh: 50 baris mutasi) dari 50 request koneksi jaringan menjadi hanya 1 *single request*. *Invalidate cache* otomatis diaktifkan pada setiap fungsi mutasi (Create/Update/Delete/Reactivate) demi menjamin sinkronisasi data *real-time*.
- **T009-A (Bank Statements Partial PUT):** Memperbaiki kerentanan *Silent Data Loss* pada *Partial PUT* di `BankStatementsPage.jsx`. Memodifikasi *payload* *frontend* agar mengekstrak dan mengirimkan ke-8 *field* wajib (`coa_lawan`, `cost_center`, `flag_export`, `nama_pihak`, dll) beserta `version` secara eksplisit, guna mematuhi *StrictBaseModel* backend. Menambahkan *prop* `disabled={loading || disabled}` secara persisten pada `CoaSelect`, menutup celah *race condition* akibat interaksi dobel *user* selama operasi asinkron.
- **Fix MONEY-BUG-01**: Refactored `inventory_api.py:667` to use `multiply_money` instead of Python's banker's `round()`, fixing 1-sen rounding discrepancy for decimal quantities.
- **Fix ENUM-01**: Replaced string literals `'OUTSTANDING'` dan `'LUNAS'` with `TransactionStatus` enum in `petty_cash_api.py`.
- **Fix B3-01**: Added `_log.warning(...)` to catch block in `core/numbering.py` for silent sequence calculation swallows.
- **Fix B1-01, B1-02, B1-03**: Split bare `except:` blocks into `except c.integrity_error():` and `except Exception as e:` (HTTP 500) with logging across `employee_repo.py`, `worker_repo.py`, and `group_repo.py` to prevent duplicate key masking.
- **Fix B2**: Corrected naive string duplicate detection across `inventory_api.py`, `partner_api.py`, `project_api.py`, `bank_account_api.py`, `coa_api.py`, and `fixed_asset_api.py`. Swapped to `c.integrity_error()` and threw proper HTTP 500s for non-database-conflict exceptions.

## [RC25-v6] (DBV-55) - 2026-06-19
### Added
- **Banking: Historical Heuristic Auto-Match (BNK-02)**
  - Menambahkan `guess_coa_lawan_by_keterangan` pada `statement_repo.py` untuk mengotomatisasi pemetaan COA lawan berdasarkan riwayat deskripsi (`keterangan`) dari transaksi bank yang sudah di-posting.
  - Mengintegrasikan heuristik ke dalam siklus `import_service.py` agar transaksi baru langsung terpetakan jika ada histori yang identik.
- **Reporting: Client-Side Export & UI/UX V2 Density**
  - Menginjeksi *table class* bergaya "Impeccable" (tabular `13px` kepadatan tinggi) ke komponen laporan.
  - Menambahkan dukungan unduh ke format CSV murni dari antarmuka React.
- **Backend: Negative Payment Entry Protocol**
  - Mengimplementasikan mekanisme entri nominal negatif untuk fitur *Void Payment* pada modul Hutang dan Piutang guna meniadakan larangan keras atas perintah `DELETE`.

### Fixed
- **Banking: Posting NoneType Handling**
  - Memperbaiki kelemahan *runtime* pada proses *posting* rekening bank di `posting_service.py` di mana `coa_lawan` kosong dapat memicu atribut *error* jika tak dibersihkan secara eksplisit (`bool((s.get('coa_lawan') or '').strip())`).
- **UI/UX V2: Sinkronisasi API & React Router (M-085)**
  - **API Path Sync**: Memperbaiki routing *endpoint* pada `src/api/inventory.js` (`/inv`), `petty_cash.js` (`/petty-cash`), `purchase.js` (`/tax/rates`), `project.js` (`/cost-centers`), dan `partner.js` (`/vendors`) agar secara presisi cocok dengan *prefix* FastAPI *backend*.
  - **Vite Proxy Bypass**: Menambahkan proxy `/inv` pada `vite.config.js` untuk mengatasi *error* `unexpected token` (HTML fallback) dari Vite dev server.
  - **Dynamic Routing App.jsx**: Menghapus tanda hubung pembuka (*leading slash*) absolut `/` dari iterasi `goItems.map` di `App.jsx` agar sesuai dengan spesifikasi rute relatif pada React Router v6. Ini menyelesaikan *bug* "halaman kosong / hilang / tanpa link" untuk sub-menu dinamis (cth: `settings/tax-base`).
  - **Laporan Laba Rugi & Neraca**: Menambahkan pemetaan parameter secara terpusat di `api/reports.js` (`tahun` menjadi `year`, `bulan` menjadi `month`) guna mengatasi penolakan *Validation Error (Field required)* dari FastAPI backend.

## [RC25-v6] (DBV-55) - 2026-06-18
### Added
- **UI/UX V2: Jurnal Umum (FIN-02)**
  - Mengimplementasikan `JournalPage.jsx` dengan fitur _DataTable_ lengkap, pencarian rentang tanggal, *read-only detail modal*, dan antarmuka *void* menggunakan integrasi _precheck_.
  - Membangun modal pembuatan jurnal dinamis dengan `<CoaSelect>`, input nominal seimbang (kepatuhan D=K), dan pemanggilan *auto-numbering* di latar belakang.
  - Membungkus seluruh komunikasi HTTP ke dalam wrapper khusus API (`src/api/journal.js`) dan mendaftarkan *route* `trx/JU` di `App.jsx` untuk menjaga kekakuan spesifikasi *frontend-v2*.

### Fixed
- **UI/UX V2: T009-A Remediation (Bank Statements)**
  - Menerapkan mekanisme Optimistic Locking (kolom `version` di database) untuk mencegah *lost-update* pada mutasi bank.
  - Modifikasi Pydantic API Model (`StatementUpdateBody`) agar mematuhi murni *PATCH semantics* dengan mengesampingkan argumen yang kosong (`exclude_unset=True`).
  - Mengonversi `frontend-v2` dari "Echo Payload" ke "Controlled React Inputs" mandiri (`<EditableInput>`) untuk menangani potensi *stale state* asinkron.

## [RC25-v5] (DBV-54) - 2026-06-17
### Fixed
- **System Audit Remediation (6-TASK Scanner)**
  - **Inventory Soft Delete**: Mengganti `DELETE FROM` menjadi `UPDATE ... SET aktif=0` pada `routes/inventory_api.py` untuk penghapusan master Barang, Kategori, dan Lokasi demi menjaga integritas *foreign key*.
  - **Payroll Journal Gateway**: Memperbaiki fungsi `post_kasbon` pada `payroll/services/kasbon_service.py` untuk secara eksplisit mengirimkan parameter `source_type='kasbon'` dan `source_id` agar memenuhi kontrak ketat *General Ledger*.
  - **RAB Guardrails**: Menambahkan utilitas `assert_version_is_draft` pada `rab/routes.py` untuk secara proaktif memblokir operasi manipulasi/penghapusan pada komponen RAB yang versinya sudah dikunci (*locked*).
  - **False Positives Resolution**: Menganalisis dan menolak peringatan keliru (*false alarms*) dari pemindai statis pada modul Petty Cash, Fixed Asset, Banking, dan COA, di mana pemindai tanpa sengaja mendeteksi teks komentar riwayat (`# Old code: DELETE`).

### Added
- **Database Dictionary**: Menciptakan artefak dokumentasi `docs/DATABASE_DICTIONARY.md` yang merangkum standarisasi penamaan kolom teknis (`tanggal`, `modul`), aturan tipe data (*Integer Sen*), konvensi akhiran `_kode`, dan instruksi kepatuhan absolut (*Never Delete Rule*).

## [RC25-v5] (DBV-54) - 2026-06-11
### Fixed
- **Core Layer - Reconciliation & Journal Service Fixes**
  - **`core/reconciliation_service.py`**: Memperbaiki fatal import swap (`from __future__ import annotations` dan `import logging`).
  - **`core/db_adapter.py`**: Memperbaiki komentar terpotong dan menambahkan `import logging` untuk mencegah NameError pada `_log`.
  - **`core/journal_service.py`**: Mengubah `source_id` menjadi `0` pada payload reversal jurnal (`void_journal()`) untuk menghindari pelanggaran UNIQUE INDEX `idx_jh_source` pada database.
  - **`core/idempotency.py`**: Menghapus dependensi langsung ke `sqlite3`, menghilangkan type-hint `sqlite3.Cursor`, dan menggunakan exception generic `c.integrity_error()` agar kompatibel dengan PostgreSQL/driver-agnostic.
  - **`core/models.py`**: Menghapus field orphan `umur_ekonomis` dan `nilai_sisa_persen` pada Pydantic model `AssetCategoryBody` untuk menyelaraskannya dengan skema fisik tabel `asset_categories`.

## [RC25-v5] (DBV-54) - 2026-06-10
### Fixed
- **UI/UX & ERP Guardrails: Bank Staging (`banking.js`)**
  - **COA Filter Logic:** Membuka akses Kategori 2 (Liabilitas/Hutang) untuk arah Uang Masuk (CR) guna mengakomodasi pencatatan pencairan pinjaman bank yang diinstruksikan oleh SOP. Kategori 1 (Piutang) tetap terkunci rapat (wajib lewat Modul AR).
  - **Dynamic Tab Counter:** Menyuntikkan perhitungan `baseStmts` yang merespons filter aktif (pencarian & dropdown) sehingga angka pada tab `Semua (X)` dan `Pending (Y)` menjadi akurat dan otomatis diperbarui secara seketika (*real-time*).
  - **Dokumentasi Operasional:** Menghapus instruksi usang pada `PANDUAN_IMPORT_DAN_STAGING_PERBANKAN_BNK.md` yang sebelumnya melegalkan bypass penjurnalan Piutang via Staging, serta menghapus keterangan "*(Planned)*" pada Modul Penjualan (AR) di matriks rujukan.

## [RC25-v5] (DBV-54) - 2026-06-09
### Added
- **GAP 1 Phase A-C: RAB Cross-Domain Backend Integration**
  - Pembaruan `rab/models.py`, `rab/repositories.py`, `rab/routes.py`, dan `rab/services.py` untuk menerima, memvalidasi, dan menyimpan referensi `inv_item_kode` dan `source_worker_kode` ke dalam database tanpa mengubah skema tabel (kolom telah ada di DBV-54).
  - Ini memungkinkan penelusuran biaya komponen RAB secara langsung ke item di gudang dan ke data master tukang/mandor di penggajian.

### Fixed
- **Eksekusi Sisa Pelanggaran Lintas-Domain (_id vs _kode)**
  - Mengonversi `pic_employee_id`, `mandor_worker_id`, `worker_id`, dan `item_id` menjadi `_kode` pada tabel `branches`, `labor_groups`, `labor_members`, `purchase_order_lines`, `purchase_invoice_lines`, `rab_ahs_komponen`, dan `rab_komponen` untuk memastikan referensi eksternal tetap terjamin dan dapat disinkronisasi lintas node offline.
  - RAB Integration & Schema Fix: Memperbaiki `source_worker_id` menjadi `source_worker_kode` di `rab_komponen`.

## [RC25-v3] (DBV-52) - 2026-06-09
### Added
- **Pemisahan Jaminan Sosial Tenaga Kerja (DBV-52)**
  - **Tabel `gaji_lines`**: Menambahkan kolom `lembur_jam`, `hari_kerja_aktual`, `pot_bpjs_tk_jht`, dan `pot_bpjs_tk_jp` (INTEGER/TEXT).
  - **Tabel `bank_reconciliation_lines`**: Menambahkan 1 kolom tambahan.
  - **Arsitektur Pydantic**: Memperbarui skema `GajiLine` untuk menangkap atribut secara native.
  - **Konfigurasi Akuntansi (`seed_settings.json` & `seed_tax.json`)**: Memisahkan komponen beban JHT, JP, JKK, JKM untuk *Employer Share*, dan JHT, JP untuk *Employee Share*, dengan mendefinisikan masing-masing 8 akun jurnal dinamis.
  - **Payroll Logic (`tax_calculator.py` & `gaji_service.py`)**: Logika kalkulasi diperbarui untuk mematuhi limit batas upah (`BPJS_TK_JP_CAP`), membagi potongan ke akun berbeda, dan menetapkan `p_btk = 0` guna menghindari redundansi pada engine lawas.

## [RC25-v3] (DBV-50) - 2026-06-08
### Fixed & Hardened
- **Data Integrity & Diagnostics: Orphan Journal & FK Violation Shield**
  - **Orphan Data Remediation**: Penghapusan data jurnal cangkang (`journal_header` tanpa `journal_lines`) peninggalan bug sistem terdahulu (contoh: ID 1 / BSL099-2601-053) agar status *bank statement* dapat ditarik mundur (unposted) dengan aman dan diposting ulang.
  - **Data Sanitization**: Penambahan filter validasi tipe (sanitasi `''` menjadi `None`) untuk `employee_kode` dan `worker_kode` saat menyusun parameter `journal_lines` di dalam `_insert` (core/journal_service.py). Mencegah SQLite memuntahkan kegagalan *FOREIGN KEY constraint* secara internal.
  - **Exception Diagnostics**: Memperbaiki blok `except c.integrity_error()` pada `journal_service.py` agar hanya mengevaluasi violation `no_dokumen` yang spesifik (sebagai duplikat faktur). Kegagalan FK atau integritas lain kini di-*re-raise* murni, menghentikan kebingungan diagnostik akibat error *swallowing*.
- **System Assessment & Audit Remediation (ASAP_SYSTEM_ASSESSMENT_20260607)**
  - **Period Lock Bypass Prevention**: Menambahkan `check_period_lock` sebagai pre-execution guard ke seluruh modul transaksional (`sales_api.py`, `purchase_api.py`, `petty_cash_api.py`, `transactions_api.py`, `journal_api.py`, `payroll_api_router.py`, `fixed_asset_api.py`, `bank_api_router.py`). Perubahan ini memperbaiki kelemahan arsitektur di mana user dapat mengabaikan period lock (tutup buku) dengan mengirimkan *direct request* (contoh: via Postman), karena API endpoint sebelumnya tidak memvalidasi status tutup buku ke database sebelum eksekusi DML dilakukan. Solusi `check_period_lock` dipilih karena *lightweight* dan tersentralisasi di *core utils*.
  - **Transaction Concurrency (Race Condition)**: Menambahkan instruksi `c.execute("BEGIN EXCLUSIVE")` pada blok di `banking/services/posting_service.py`. Perbaikan ini menjamin transaksi majemuk yang menulis ke *database* dipaksa antri secara atomik, menutupi kelemahan driver SQLite (yang tidak memiliki `SELECT ... FOR UPDATE`) yang sebelumnya dapat menyebabkan inkonsistensi saldo (sen) akibat *dirty read* saat *batch posting* mutasi.
  - **Data Type Integrity (Money Law)**: Memaksa validasi `Decimal` dan sanitasi *MIME-type* secara eksplisit pada rute impor di `routes/import_routes.py`. Ini menutup celah *binary float drift* di mana angka desimal *float* dari file Excel menembus *backend* dan menyebabkan nilai pecahan *sen* tidak presisi di SQLite. Tipe data `hari_kerja` di modul Payroll dipertahankan sebagai `REAL` sesuai standar karena bukan merupakan nilai moneter.
  - **Endpoint Authorization (Backup)**: Menambahkan *dependency* pengamanan `get_current_user` beserta verifikasi `if current_user.role != 'admin'` pada rute `GET /api/backup` di `routes/misc_api.py`. Mengatasi status rute yang sebelumnya *open/public access*, yang bisa dimanfaatkan *attacker* untuk mengunduh seluruh fisik *database* tanpa autentikasi.

## [RC25-v3] (DBV-50) - 2026-06-07
### Fixed
- **Validation Engine: Subledger Personalia (V-04) Bugfix**
  - **Identitas Pekerja**: Memperbaiki fungsi `check_subledger()` di `validation_engine/rules.py` yang sebelumnya masih memanggil atribut usang `employee_id` dan `member_id`. Telah diubah secara presisi menjadi `employee_kode` dan `worker_kode` agar selaras dengan skema Pydantic `JournalLineRequest` dan arsitektur DBV-50.
  - **Pencegahan Error**: Menutup potensi Fatal Error (AttributeError 500) atau penolakan validasi jurnal (False Rejection) saat *user* melakukan transaksi Kasbon, Kas Kecil, atau Uang Muka.

## [RC25-v2] (DBV-50) - 2026-06-04
### Added
- **Audit Log & Reversal Traceability (DBV-50)**
  - **`audit_log` Table**: Penambahan tabel pelacakan perubahan terpusat (append-only) untuk mengaudit *state* sebelum/sesudah operasi INSERT/UPDATE/DELETE pada data master (COA, Karyawan, Kasbon).
  - **`reversal_of_id` (journal_header)**: Jurnal pembalik kini secara eksplisit mencatat relasi `reversal_of_id` yang merujuk pada `journal_header.id` transaksi asli.
  - **`core/audit_service.py`**: Modul logging fire-and-forget yang tidak akan memblokir (*never-blocking*) operasi utama bisnis aplikasi jika audit gagal.
  - **Integrasi Audit Trail**: Pengikatan _hook_ audit ke rute COA (`coa_api.py`), Pembuatan COA via Bank Account (`bank_account_api.py`), Employee Update/Deactivate (`employee_repo.py`), serta Perubahan Status Kasbon (`kasbon_fifo.py`).

## [RC25-v2] (DBV-49) - 2026-06-04
### Fixed
- **Modul Stocktake (`routes/inventory_api.py`)**: Menyelaraskan kueri INSERT data mutasi inventori (`inv_movement_lines`) pada fungsi `import_stocktake` dengan mengubah kolom `amount` menjadi `total` sesuai skema fisik database pada `runner.py`.
- **Modul Ekspor Tukang (`routes/import_routes.py`)**: Menyempurnakan ekspor data Tukang pada fungsi `export_tukang` dengan menambahkan kolom detail penting (`tgl_lahir`, `bank_nama`, `bank_rekening`, `bank_atas_nama`) agar data hasil ekspor lebih informatif dan lengkap untuk backup atau integrasi offline.

## [RC25-v1] (DBV-49) - 2026-06-03
### Fixed
- **Architectural Celah Validasi (Deep Audit Findings)**
  - **Type Safety di Dataclass (`core/journal_service.py`)**: Menambahkan validasi `__post_init__` pada `JournalLine` untuk memaksa tipe data mutlak `Decimal` (Rupiah). Menolak injeksi integer kotor secara *runtime*, menutup kerentanan *Money Law*.
  - **Aset Tetap (`routes/fixed_asset_api.py`)**: Memperbaiki modul Penyusutan Aset Tetap yang sebelumnya secara ilegal menyuntikkan integer langsung ke Pydantic (menyebabkan pembengkakan jurnal 100x). Mengubahnya agar menggunakan dekoder `from_sen()` kembali ke Rupiah.
  - **API Petty Cash (`routes/petty_cash_api.py`)**: Memperbaiki anomali I/O di mana API Kas Kecil tidak mengimplementasikan pengonversi *to_sen* / *from_sen*. Kini data Pydantic `Decimal` diproses dengan presisi 100% *sen* saat IN/OUT SQLite.
  - **Revisi Dokumentasi `core/money.py`**: Meluruskan *docstring* `to_sen()` yang menyesatkan agar memperingatkan pengguna mengenai perilaku otomatis pengalian `* 100` pada semua angka termasuk `int`.

## [RC25-v1] (DBV-47) - 2026-06-02
### Fixed
- **Payroll UI/UX & API Routing Bugfixes**
  - **Bug Double /api**: Memperbaiki bug *routing* pada `static/js/payroll.js` di mana panggilan `api('GET', '/api/tax-base/ptkp')` menyebabkan *request* ganda menjadi `/api/api/tax-base/ptkp` (HTTP 404), yang menghentikan eksekusi JavaScript dan mencegah modal "Tambah Karyawan" serta "Tambah Tukang" muncul di layar.
  - **DJP Compliance UI**: Menambahkan field kepatuhan pajak (DJP) seperti Kota, Provinsi, Kode Pos, dan dropdown Status PTKP pada form Karyawan dan Tukang.
  - **API Schema Alignment**: Menyesuaikan `EmployeeBody` dan `WorkerBody` pada `payroll_api_router.py`, `employee_repo.py`, dan `worker_repo.py` agar sinkron dengan struktur DBV-47 (menampung field `kota`, `provinsi`, `kode_pos`, `jenis_pegawai`, `status_ptkp`, `tgl_masuk`, `tgl_keluar`, `alasan_keluar`).
- **The _id vs _kode Contract Fixes (DBV-47)**
  - **Identitas Pekerja (Cross-Domain)**: Melakukan migrasi relasi `employee_id` menjadi `employee_kode` dan `member_id` menjadi `worker_kode` pada tabel transaksional (`kasbon`, `petty_cash`, `bank_statements`, `bank_statement_lines`, `gaji_lines`, `gaji_mingguan_lines`) untuk mematuhi aturan baku identitas *General Ledger* (GL).
- **Schema Drift Auditor Fix**
  - Mengubah logika validasi skema fisik pada `core/database/verifier.py` agar secara dinamis menyesuaikan nilai `core.version.DBV`.
  - Menghentikan metode "kosmetika" validasi statis dan memastikan sistem audit mendeteksi relasi kolom `_kode` di DBV-47 secara presisi.

## [RC25-v6] (DBV-46) - 2026-06-01
### Fixed
- **Kasbon Architecture: Rollback `kode` to `id` & GL-as-SSOT**
  - **Identitas Pekerja (Rollback)**: Mengembalikan field identitas relasional untuk Karyawan dan Tukang dari `_kode` (TEXT) kembali menjadi `_id` (INTEGER) pada seluruh tabel dasar (terutama `kasbon`, `journal_lines`, `petty_cash`, `bank_statement_lines`) di `migrations/runner.py`. Hal ini membatalkan bias arsitektur dan mengembalikan kepatuhan pada `MASTER_MAP_DB.md`.
  - **Pembersihan Shim**: Menghapus logika konversi ID-ke-Kode (Compatibility Shim) *on-the-fly* pada `payroll_api_router.py`. Seluruh query filter pada frontend (UI select) dan reporting (`report_repo.py`) kini natively menggunakan `employee_id` dan `member_id`.
  - **GL-as-SSOT (Penghapusan FIFO & kasbon_pelunasan)**: Mengubah fondasi bisnis pelunasan kasbon. Tabel `kasbon_pelunasan` dan skema pelunasan berbasis FIFO dihentikan sepenuhnya. Pelacakan saldo (Hutang/Sisa) secara dinamis menggunakan *Running Balance* murni dari *General Ledger* (`SUM(debit) - SUM(kredit)` pada `journal_lines`) berbasiskan filter `coa_kode` dan `employee_id/member_id`.
  - **Status Kolom Dihapus**: Menghapus kolom `status` dan `status_int` dari tabel `kasbon` karena kasbon tidak lagi melacak status Lunas/Belum, melainkan ditarik dinamis dari buku besar.

## [RC25-v5] (DBV-46) - 2026-05-31
### Fixed
- **Migration Runner Patch & Merge Engine Sync**
  - Patching dan pembersihan (cleanup) struktur `migrations/runner.py` secara agresif melalui serangkaian skrip utilitas _ad-hoc_ (`clean_runner.py`, `patch_runner.py`, `inspect.py`, `check_runner.py`) untuk menjamin kompatibilitas total DDL DBV-46.
  - Penyempurnaan `tools/merge_engine.py` untuk mengamankan sinkronisasi staging dan menyelaraskan mapping ID lintas-batch secara ketat, mencegah korupsi data saat import cabang.
- **Schema & Tax Integrity Tests**
  - Implementasi dan sinkronisasi _test suite_ di `test_schema.py` dan `test_tax.py` untuk menjamin logika perhitungan perpajakan dan integritas DB tidak regresi.

## [RC25-v4.1] (DBV-46) - 2026-05-30
### Added
- **Petty Cash Reporting (Reports API)**
  - Penambahan endpoint `GET /api/petty-cash/reports` dan `GET /api/petty-cash/reports/export` di `routes/reports_api.py` untuk menyediakan rekapitulasi operasional kas kecil secara utuh (filter pemegang, cost center, status) beserta fasilitas ekspor simetris ke Excel.

## [RC25-v4] (DBV-46) - 2026-05-30
### Added
- **Bundle & Staging System (Merge Engine)**
  - Schema Hardening: Penambahan 7 tabel baru untuk ekspor bundle dan zona staging (`sync_bundle_definitions`, `sync_bundle_tables`, `sync_export_log`, `sync_staging`, `sync_staging_detail`, `sync_rejection_log`, `sync_id_map`).
  - Merge Engine Update: Modifikasi parameter `staging_id` di `tools/merge_engine.py` untuk mengarahkan dokumen ke zona approval (staging) sebelum di-commit.
  - Persistent ID Mapping: Mengintegrasikan tabel `sync_id_map` ke dalam proses merge untuk merekam histori pemetaan ID offline ke online, memungkinkan fitur referensial lintas batch (contoh: pelunasan kasbon lintas-sync) di masa depan.

## [RC25-v3] (DBV-46) - 2026-05-30
### Added
- **Poka-Yoke COA Filtering (Front-End & Settings)**
  - Implementasi *strict prefix matching* pada `static/js/aset.js` (`coaOpts` dan `_akatModal`) untuk memastikan pendaftaran Aset Tetap hanya bisa memilih akun Aset (Prefix 1) dan penyusutan ke akun Beban (Prefix 5).
  - Integrasi arsitektur *Subledger* dan *Poka-Yoke* di `static/js/settings.js` pada fungsi `renderAkunGroup`. Pemetaan akun global sekarang dikunci secara native: Hutang Usaha (2), Piutang Usaha & Kas (1), Beban Gaji (5).
  - Update dokumentasi *Awampedia* (`PANDUAN/materi.js`) dengan seksi khusus `[SYS-02]` yang menjelaskan kepada end-user perihal tata laksana pemetaan akun terpusat.

## [RC25-v2] (DBV-46) - 2026-05-29
### Added
- **Merge Engine Safety Hardening (Fase 1 & 2)**
  - Schema Hardening: Penambahan `branch_id` pada tabel `sales_invoices` dan proteksi `UNIQUE(branch_id, no_invoice)` pada kedua tabel faktur pembelian dan penjualan untuk mencegah duplikasi lintas cabang secara atomik di database.
  - Prefix Validation Guard: Penambahan `validate_prefix_is_configured()` di `core/numbering.py` untuk memastikan dokumen tidak di-generate jika prefix cabang masih menggunakan nilai bawaan (default).
  - Pre-flight Conflict Detection: Menambahkan fungsi `_preflight_check()` di `tools/merge_engine.py` untuk memblokir proses merge jika terdapat ID konflik (entitas berbeda dengan kode sama) pada tabel Kategori A (Master Data) sebelum `BEGIN TRANSACTION` dimulai.

## [RC25-v1] (DBV-45) - 2026-05-29
### Added
- **Multi-Branch Offline Sync (Merge Engine)**
  - Mengimplementasikan `tools/merge_engine.py` (TOL-003) untuk menggabungkan database cabang secara aman (`ATTACH DATABASE`) tanpa tabrakan ID (Remapping).
  - Menyempurnakan API sinkronisasi: `export-sync` (enkripsi parsial payload berdasarkan `last_sync`) dan `import-sync` (menggunakan Merge Engine secara langsung via modul).
  - Merancang User Interface (UI) untuk Master Data Cabang/Lokasi (`branches_api.py` dan `settings.js`) beserta akses Sidebar Config.
  - Mempublikasikan panduan operasional final `SOP_MULTI_BRANCH_OFFLINE.md`.

## [RC25-v1] (DBV-44) - 2026-05-28
### Fixed
- **DBV Informational Sync & Seeding Audit Alignment**
  - **runner.py & verifier.py:** Penyelarasan informasi visual dan komentar dari statis lama (`DBV-41` / `DBV-43`) menjadi skema riil aktif saat ini (`DBV-44` / `RC25`) untuk mencegah kebingungan pengembang saat inisialisasi database dari NOL.
  - **seed_manifest.json:** Menambahkan versi `40`, `41`, `42`, dan `44` ke dalam daftar `required_values` skema versi. Menjamin keabsahan audit data seeding penuh untuk rilis `DBV-44` tanpa dampak operasional pada eksekusi kode backend.

## [RC25-v1] (DBV-43) - 2026-05-27
### Fixed
- **Accounting System Integrity: Exception Handling & DB Access**
  - Mengubah generic `except Exception:` menjadi `except c.integrity_error():` pada `routes/bank_account_api.py` untuk menghindari tertutupnya pesan error non-integrity (silent fail).
  - Refactor pengambilan hasil tunggal menggunakan `.scalar()` menggantikan pola lama `fetchone_raw()` pada `routes/transactions_api.py`.
- **Accounting System Integrity: Void Trail Auth Marker**
  - **[PENDING]** Pencatatan audit trail `void_by` pada jurnal transaksi dan invoice (saat ini hardcoded `'system'`). Ditambahkan TODO marker `[AUTH-PENDING]` pada `routes/transactions_api.py` dan `routes/purchase_api.py`. Perbaikan wajib dikerjakan segera setelah infrastruktur Authentication (Lapis 3) sistem diaktifkan guna menjamin identitas user pada audit trail void akuntansi terekam sempurna.

---

## [RC25-v1] (DBV-43) - 2026-05-26
### Added
- **GAP 1: Validasi D=K Saldo Awal**
  - Endpoint `POST /api/saldo-awal/lock` untuk memvalidasi neraca awal balance (D=K).
  - Hard-block modifikasi saldo awal apabila sudah dikunci.
  - Perbaikan endpoint hapus `DELETE /api/saldo-awal` menggunakan `UPDATE saldo=0` demi kepatuhan prinsip audit *No Delete*.
- **GAP 2: Traceability Fisik & Pajak**
  - Migrasi skema `DBV-43` menambahkan `no_ref_eksternal` dan `no_faktur_pajak` ke tabel `purchase_invoices` dan `sales_invoices`.
- **GAP 3: Period Lock Integrity**
  - Endpoint `PUT /periods/{periode}/lock` kini mengecek `depreciation_schedule`. Apabila terdapat penyusutan aset berstatus `PENDING` di periode tersebut, maka transisi *Period Lock* akan diblokir otomatis.

---

## [RC25-v1] (DBV-42) - 2026-05-26
### Added
- **Pilar 1: Tax Base (DPP) Ledger**
  - Schema `tax_ledger_entries` ditambahkan ke `migrations/runner.py`.
  - Service helper perpajakan mandiri `record_tax_ledger_entry` ditambahkan ke `core/tax_helper.py`.
  - Integrasi ledger perpajakan ke `routes/purchase_api.py` dan `routes/sales_api.py` untuk pencatatan detail DPP, tarif, NPWP, dan data subledger pihak ketiga secara terdekopel dari GL.
- **Pilar 3: Idempotency API**
  - Schema `idempotency_keys` ditambahkan ke `migrations/runner.py`.
  - Utilitas idempotency berkinerja tinggi `core/idempotency.py` ditambahkan untuk mencegah request ganda pada transaksi penting.
  - Integrasi idempotensi pada API kritis di `payroll/routes/payroll_api_router.py`, `routes/journal_api.py`, dan `routes/purchase_api.py`.
  - Pengiriman Header HTTP `Idempotency-Key` (UUID v4) otomatis di sisi frontend fetch wrapper pada `static/js/core.js`.
- **Pilar 4: Perpetual Inventory to GL**
  - Integrasi trigger jurnal GL otomatis saat pergerakan keluar persediaan barang (`OUT`) pada `routes/inventory_api.py` (Debit Beban Proyek/HPP vs Kredit Persediaan).
  - Pilihan Cost Center terstruktur menggunakan `ccSelect` dropdown pada `static/js/inventory/movements.js` menggantikan model input teks bebas.

---

## [DBV-41] — 2026-05-26
### Added
- `journal_header.external_reference` (TEXT NOT NULL DEFAULT '') — menyimpan ID offline asli saat import sync
- Hybrid ID System: `no_dokumen` pusat di-generate via `generate_kode` (JRN-YYMM-XXX), ID offline disimpan di `external_reference`
- Duplicate check import sync dialihkan dari `no_dokumen` ke `external_reference`
- `source_type` hardcoded `'OFFLINE_SYNC'` pada semua import dari offline node

---

## [RC24-v79] (DBV-40) - 2026-05-26
### Bank Reconciliation Module (Tahap 2) — Auto-Match & Manual Match Engine

**Pencapaian Utama:**

#### Backend Services (`core/reconciliation_service.py`):
- **Fungsi `import_bank_statement()`**: Parser CSV dengan normalisasi tanggal/keterangan, konversi nominal ke INTEGER (sen), deteksi arah mutasi (IN/OUT), dan storage ke staging `bank_statement_lines` dengan status `is_reconciled = 0`.
- **Fungsi `run_auto_match()`**: Engine pencocokan otomatis mencari kandidat tunggal berdasarkan `coa_kode` identik, nominal eksak, dan toleransi tanggal H-2 s.d. H+2.
- **Fungsi `get_unreconciled_bank_lines()`**: Retrieve daftar transaksi bank yang menggantung (belum terekonsiliasi).
- **Fungsi `get_manual_match_candidates()`**: Provide rekomendasi `journal_lines` dengan filter: nominal eksak, `coa_kode` sesuai, rentang tanggal toleransi.
- **Fungsi `execute_manual_match()`**: Eksekusi penautan rekonsiliasi manual dengan validasi COALESCE untuk mencegah modifikasi pada data yang sudah terekonsiliasi.

#### API Routes (`banking/routes/bank_api_router.py`):
- **`GET /api/bank-lines/unreconciled`**: Return daftar baris transaksi bank yang belum divalidasi.
- **`GET /api/bank-lines/{id}/candidates?tolerance_days=5`**: Return kandidat jurnal valid; `referensi` dipetakan ke `journal_header.no_dokumen`.
- **`POST /api/bank-lines/match`**: Execute penautan rekonsiliasi manual (payload: bank line ID + journal ID).

#### Frontend UI (`views/bank_reconciliation.html` + `static/js/bank_reconciliation.js`):
- **Split-View Modul**: Panel kiri menampilkan tabel transaksi bank menggantung; panel kanan menampilkan detail kandidat jurnal.
- **JavaScript Logic** (`ReconciliationAPI` namespace): Fetch API murni dengan fungsi `loadBankLines()`, `loadCandidates()`, `executeMatch()`.
- **Zero-Conflict Integration**: Modul terisolasi tanpa memengaruhi routing atau skrip global yang sudah ada.

#### Kepatuhan Sistem:
- **Frozen Schema**: Tidak ada `ALTER TABLE`. Tabel staging sudah ada di DBV-40.
- **Anti-Float**: Seluruh nominal dalam INTEGER (sen). Tidak ada manipulasi desimal.
- **Read-Only Audit Trail**: Modul hanya baca dari `journal_lines` & `journal_header`. Double-entry integrity tetap utuh.

**File yang ditambahkan/diubah:**
- `core/reconciliation_service.py` (NEW)
- `banking/routes/bank_api_router.py` (UPDATED: tambah 3 endpoint baru)
- `banking/models.py` (UPDATED: tambah `ManualMatchBody` schema)
- `views/bank_reconciliation.html` (NEW)
- `static/js/bank_reconciliation.js` (NEW)
- `routes/__init__.py` (UPDATED: registrasi `/api/bank-lines/*`)

---

## [RC24-v78] (DBV-40) - 2026-05-23
### Smart Sync: Offline Delegation / Branch Sync

**Pencapaian Utama:**
- **GET `/api/import/export-sync`**: Menambahkan endpoint ekspor data transaksi (jurnal) berdasarkan prefix dan rentang tanggal untuk sinkronisasi offline kantor cabang/delegasi.
- **POST `/api/import/import-sync`**: Menambahkan endpoint impor data payload JSON transaksi dari delegasi dengan validasi zero-sum balance, pengecekan no_dokumen duplikat (audit trail), dan ID re-mapping otomatis untuk mencegah collision SQLite Primary Key Auto-Increment di database pusat.

---

## [RC24-v77] (DBV-38) - 2026-05-21
### JS: UI/UX Guardrails — Frontend Safety Lock (TUGAS 1–4)

**Pencapaian Utama:**
- **TUGAS 1 — Aturan Emas Frontend (AGENT_RULES.md)**: Menambahkan 5 guardrail wajib frontend ke `AGENT_RULES.md`: (1) larangan file JS baru di luar 10 file canonical, (2) larangan modifikasi global state `S` tanpa analisis dampak, (3) wajib try-catch pada routing modul baru, (4) larangan modifikasi elemen layout luar secara dinamis dari JS modul, (5) wajib deklarasi modul JS yang disentuh di Pre-Task Declaration.
- **TUGAS 2 — Try-Catch Safe Router (core.js)**: Membungkus seluruh blok eksekusi modul di dalam fungsi `window.go()` (M-085) dengan try-catch yang menampilkan pesan error informatif ke `#main-content`, mencegah crash beruntun akibat satu modul yang error.
- **TUGAS 3 — Namespace Terisolasi GL_* (10 JS canonical)**: Setiap file JS canonical kini mengekspor seluruh fungsi publiknya ke namespace `window.GL_*` yang terisolasi: `GL_COA`, `GL_MASTER`, `GL_SETTINGS`, `GL_TRX`, `GL_BANKING`, `GL_ASET`, `GL_PAYROLL`, `GL_PURCHASE`, `GL_REPORTS`, `GL_SIDEBAR`. Mencegah polusi scope global dan konflik nama fungsi antar modul.
- **TUGAS 4 — Layout Lock (index.html)**: Menambahkan 3 guardrail ke `static/index.html`: (a) error boundary `#app-error-boundary` untuk menangkap crash fatal, (b) komentar blok `STATIC LAYOUT LOCK` di elemen layout luar (sidebar, navbar, grid) agar tidak dimodifikasi dari JS modul, (c) blok komentar Script Registry yang mencatat 10 file JS canonical beserta namespace-nya.

**File yang diubah:** `AGENT_RULES.md`, `static/js/core.js`, `static/js/coa.js`, `static/js/master.js`, `static/js/settings.js`, `static/js/trx.js`, `static/js/banking.js`, `static/js/aset.js`, `static/js/payroll.js`, `static/js/purchase.js`, `static/js/reports.js`, `static/js/sidebar.js`, `static/index.html`

**Namespace Canonical Registry:**
| Namespace | File | Module |
|-----------|------|--------|
| `window.GL_COA` | coa.js | M-086 |
| `window.GL_MASTER` | master.js | M-090 |
| `window.GL_SETTINGS` | settings.js | M-094 |
| `window.GL_TRX` | trx.js | M-087 |
| `window.GL_BANKING` | banking.js | M-088 |
| `window.GL_ASET` | aset.js | M-089 |
| `window.GL_PAYROLL` | payroll.js | M-091 |
| `window.GL_PURCHASE` | purchase.js | M-092 |
| `window.GL_REPORTS` | reports.js | M-093 |
| `window.GL_SIDEBAR` | sidebar.js | M-095 |

**Kepatuhan Protokol:**
- **No Schema Change**: DBV-38 tetap frozen — murni perubahan JS frontend & dokumentasi.
- **Scope Bersih**: Tidak ada perubahan backend Python, tidak ada perubahan DB.
- **Naming Convention**: Semua kode modul menggunakan format hyphen (M-085 s/d M-095).

---

## [RC24-v77] (DBV-35) - 2026-05-19
### REF: Transaction Status Enum & Database Migration

**Pencapaian Utama:**
- **Definisi Enum Terpusat**: Membuat `core/enums.py` yang mendefinisikan kelas enum `TransactionStatus` (IntEnum) yang merujuk status outstanding, partial, lunas, dan void secara terstandar di python.
- **Migrasi Kolom Database (DBV-35)**:
  - Memodifikasi `migrations/runner.py` untuk mengintegrasikan `status_int INTEGER DEFAULT 0` ke dalam skema tabel `kasbon` secara native dan mendaftarkan seed metadata versi 35.
  - Membuat berkas DDL `migrations/v35_kasbon_status.sql` untuk referensi perubahan struktur database.
  - Mengimplementasikan `migrations/apply_v35.py` sebagai skrip migrasi database aktif yang secara atomic menambahkan kolom `status_int`, mengonversi seluruh data historis string ke integer enum, dan memperbarui schema version database ke versi 35.

**File yang diubah:** `core/enums.py`, `migrations/runner.py`, `migrations/v35_kasbon_status.sql`, `migrations/apply_v35.py`, `version.json`

---

## [RC24-v77] - 2026-05-19
### PUR: Instant Cash Purchase & Vendor DP Payment Method

**Pencapaian Utama:**
- **Instant Cash Purchase (TASK_04)**: Endpoint `POST /api/purchase/instant-cash` — satu blok `with db() as c:` yang atomik mencakup validasi vendor + bank staging, hitung pajak, INSERT invoice (status `PAID`), INSERT lines, dua `write_journal` (pembelian & pembayaran), INSERT payments, dan `claim_bank_statement` dengan `ref_module='purchase_instant'`. Frontend: tombol ⚡ *Beli Tunai via Bank* di toolbar, modal lengkap dengan dropdown staging-cr.
- **Vendor DP Payment Method**: Field `payment_method` ditambah ke `PaymentBody`. Handler `create_payment` mendukung flow `'Potong Uang Muka'` — validasi saldo DP dari `journal_lines`, jurnal DR Hutang / CR akun_um_vendor, INSERT payment, early return tanpa menyentuh bank staging. Endpoint `GET /api/purchase/vendor-dp-balance` untuk cek saldo realtime. Frontend: dropdown metode + helper `_fetchDpBalance()`.

**File yang diubah:** `routes/purchase_api.py`, `static/js/purchase.js`

---

## [RC24/v76] - 2026-05-19
### Milestone Release: Complete System Audit, Cleanup, & Staging Integration (TASK_01 - TASK_05)
Integrasi bank staging untuk Kas Kecil dan Kasbon, pembersihan redundansi data master COA, dan pembagian fisik database operasional (DBV-34).

**Pencapaian Utama:**
- **Staging Integration (TASK_01 & TASK_02)**: Menambahkan dropdown staging bank mutations pada form Petty Cash & Kasbon baru, memetakan secara dinamis akun kredit COA dari rekening bank terkait, dan mengotomasi `claim_bank_statement` untuk menutup ghost transactions.
- **COA Tab Cleanup (TASK_03)**: Menghapus redundansi tab COA di Master Data Hub (`static/js/master.js`) demi ketaatan *Single Source of Truth* navigasi di Master COA (`OPS-04`).
- **Instant Cash Purchase (TASK_04)**: Mengimplementasikan backend API dan validasi komprehensif pembelian tunai instan terhubung langsung ke mutasi bank staging.
- **Vendor Downpayment & DBV-34 (TASK_05)**: Pembagian database fisik antara akuntansi utama (`coffeecoGL.db`) dengan operasional (`coffeecoGL_ops.db`) untuk safety GL.
- **3-Parameter require_setting Rule**: Memperbaiki seluruh panggilan global helper `require_setting` di backend untuk mematuhi parameter `(c, key, label)` secara ketat guna menghindari crash runtime.

---

## [RC24/v74] - 2026-05-18
### Future Dev: Backlog Standardization & Planning Cleanup
Standardisasi sistem pencatatan backlog dan pembersihan draf perencanaan operasional yang telah selesai.

**Pencapaian Utama:**
- **Backlog Standardization**: Membuat sistem pencatatan backlog masa depan di folder `future_dev/` (`1_SEGERA.md`, `2_MENUNGGU.md`, `3_DBV.md`) dengan kewajiban menyertakan tanggal permintaan, rencana pengerjaan, deskripsi, serta blueprint teknis/pemikiran awal.
- **Draft Cleanup**: Membersihkan file `procurement_ops_draft.md` menjadi penanda selesai (`# DONE future dev`) karena seluruh skema operasional telah sukses diimplementasikan di versi produksi `DBV-33`.

---

## [RC24/v74] - 2026-05-17
### Phase 2: Worker Management Refinements & Schema Alignment
Penyempurnaan modul manajemen Pekerja (Tukang) dan penyelarasan skema database (DBV-33) untuk go-live yang aman.

**Pencapaian Utama:**
- **UI Refinement**: Menambahkan kolom input NPWP, checkbox verifikasi NPWP, kontak (telepon & alamat), serta informasi detail bank penerima pada form utama Tukang.
- **Backend Schema Sync (DBV-33)**: Menambahkan tabel `ahs_coa_mapping` untuk validasi relasi AHS-COA secara strict, menambahkan `parent_version_id` pada `rab_version`, serta field `source_worker_id` dan `snapshot_rate` di `rab_komponen`.
- **Integrasi Backend**: Mengimplementasikan `multiply_money` di rute API mutasi komponen dan validasi `assert_version_is_draft` di seluruh rute mutasi RAB.

---

## [RC24/v73] - 2026-05-17
### System Refactoring: Duplicate File Resolution
Penyelesaian duplikasi nama file di dalam codebase untuk menghilangkan ambiguitas arsitektural.

**Pencapaian Utama:**
- **File Renaming**: Mengubah nama 6 file redundan (3 pasang file) menjadi nama yang lebih spesifik sesuai perannya (Active vs Legacy).
- **Import Correction**: Memperbarui seluruh pemetaan import yang merujuk pada nama file lama di seluruh codebase.
- **Legacy Marking**: Menambahkan baris komentar deprecation sebagai baris pertama pada 3 file legacy.
- **Integritas Dokumen**: Memperbarui registri modul pada `MASTER_INDEX.txt` untuk mencerminkan perubahan lokasi file yang sesungguhnya.

---

## [RC24/v70] - 2026-05-16
### Bug Fix: Petty Cash Schema Integrity
Perbaikan bug pada skema database Kas Kecil untuk mendukung fitur pembatalan (void).

**Pencapaian Utama:**
- **Schema Fix**: Menambahkan kolom `is_void` yang terlewat pada tabel `petty_cash` di `migrations/runner.py`.
- **Integritas Dokumentasi**: Sinkronisasi seluruh peta database (`MASTER_MAP_DB.md`) dengan skema riil untuk entitas `numbering_rules` dan `petty_cash`.

**Kepatuhan Protokol:**
- **DBV-30**: Menaikkan versi skema database untuk memastikan kolom `is_void` terdistribusi ke seluruh environment.

---

## [RC24/v69] - 2026-05-16
### Architecture: Numbering System Redesign (Final)
Desain ulang menyeluruh sistem penomoran dokumen untuk menghilangkan hardcode dan mendukung konfigurasi dinamis berbasis database.

**Pencapaian Utama:**
- **Dynamic Registry**: Implementasi `config/numbering_defaults.json` sebagai sumber konfigurasi default untuk 23 entitas sistem.
- **Schema Overhaul**: Rebuild tabel `numbering_rules` dengan dukungan untuk pemetaan tabel fisik (`table_name`), kolom (`column_name`), dan tipe periodisitas (`period_type`).
- **Logic Refactor**: Pembaruan `core/numbering.py` untuk menjadi fully dynamic; fungsi `generate_kode` kini mendeteksi alur penomoran dan validasi keunikan langsung dari database.
- **Shared Table Accuracy**: Implementasi filter prefix pada *uniqueness scan* untuk mencegah tabrakan nomor pada tabel yang digunakan bersama (e.g., Jurnal Umum, Kas Masuk, Pembelian).
- **API Compatibility**: Penyesuaian `settings_api.py` untuk mendukung skema baru tanpa merusak fungsionalitas UI Settings yang sudah ada.

**Kepatuhan Protokol:**
- **DBV-29**: Menaikkan versi skema database karena perubahan struktural pada tabel `numbering_rules`.
- **Zero Hardcode**: Menghapus seluruh konstanta mapping statis dari core engine.

---

## [RC24/v68] - 2026-05-16
### Modul Kas Kecil (Petty Cash) Integration
Integrasi modul Kas Kecil ke dalam sistem penomoran terpusat dan perbaikan audit trail pemegang dana.

**Pencapaian Utama:**
- **Centralized Numbering**: Menghapus logika penomoran manual `KK{INISIAL}` di modul Kas Kecil dan menggantinya dengan `generate_kode()` terpusat.
- **Data Integrity**: Menambahkan kolom `pemegang_inisial` pada tabel `petty_cash` untuk menyimpan inisial pemegang sebagai data audit, memisahkannya dari nomor dokumen.
- **Legacy Cleanup**: Menghapus fungsi penomoran manual dan pattern `KK%` dari API Kas Kecil.

---

## [RC24/v67] - 2026-05-16
### System Integration Remediation: RAB & Payroll
Perbaikan langsung terhadap temuan audit sesi sebelumnya untuk menjamin integritas penomoran dokumen.

**Pencapaian Utama:**
- **Seed Remediation**: Menambahkan rule penomoran `gaji_mingguan` (GJM) ke dalam `migrations/runner.py`.
- **RAB Integration**: Mendaftarkan entitas `rab` ke dalam core numbering engine (`VALID_DAILY_TRX_ENTITIES`) dan memetakan tabel `rab_project`.
- **Cross-Check Verification**: Memastikan KM (MOD-08), KK (MOD-09), dan Penjualan (MOD-14) telah sinkron dengan sistem penomoran bulanan terpusat.
- **Prefix Collision Discovery**: Mengidentifikasi konflik prefix `KK` antara Kas Keluar dan Kas Kecil.

**Kepatuhan Protokol:**
- **Centralized Sequence**: Memastikan semua modul transaksi diarahkan ke `core/numbering.py` untuk menghindari *duplicate sequence*.

---

## [RC24/v66] - 2026-05-16
### System Integration Audit: Numbering & Registry Verification
Audit komprehensif terhadap integritas integrasi lintas modul (Frontend ↔ Backend ↔ Database) pasca-refaktor arsitektur penomoran dokumen.

**Pencapaian Utama:**
- **Cross-Module Verification**: Audit terhadap 27 modul sistem untuk memastikan sinkronisasi antara Sidebar UI, Router Backend, dan Aturan Penomoran.
- **Identification Code (MOD-XX)**: Standardisasi kode identifikasi modul (MOD-01 s/d MOD-27) untuk dokumentasi teknis dan audit.
- **Gap Identification**: Penemuan inkonsistensi pada modul Kas Kecil (logic manual), Gaji Mingguan (missing seed data), dan RAB (missing code validation).
- **Compliance Evidence**: Penyusunan laporan teknis detail (`laporan_integrasi_internal.md`) dan ringkasan eksekutif (`laporan_integrasi_ringkas.md`).

**Kepatuhan Protokol:**
- **Zero Logic Regression**: Verifikasi bahwa KM/KK/JU tetap menggunakan sistem penomoran server-side yang atomik.
- **Documentation Accuracy**: Sinkronisasi peta modul sistem (MASTER_MAP_MODULES) dengan status riil di codebase.

---

## [RC24/v65] - 2026-05-15
### Frontend Architecture: RAB Module Script Expansion
Ekspansi pemuatan skrip modul RAB di `index.html` untuk mendukung struktur modular baru (Master, AHS, Project, Editor, Laporan).

**Pencapaian Utama:**
- **Sequential RAB Loading**: Pemecahan pemuatan `rab-main.js` menjadi 6 bagian sekuensial: `rab-master.js`, `rab-ahs.js`, `rab-project.js`, `rab-editor.js`, `rab-laporan.js`, dan `rab-main.js` (sebagai orkestrator).
- **Dependency Management**: Memastikan seluruh fungsi dari modul pendukung tersedia di scope global sebelum diinisialisasi oleh `rab-main.js`.
- **Bug Fix — Router Integration**: Memperbaiki `static/js/core.js` dengan menambahkan `await` pada pemanggilan `pageRAB()`. Sebelumnya, fungsi `async` ini dipanggil tanpa `await` yang menyebabkan halaman gagal merender (hanya menghasilkan Promise kosong).
- **Bug Fix — Backend Auth Stub**: Memperbaiki `KeyError: 'branch_id'` di `core/auth.py` dengan menambahkan field `id` dan `branch_id` pada dummy user. Hal ini diperlukan karena modul RAB menggunakan field tersebut untuk memfilter data per cabang dan mencatat jejak audit.
- **Gold Bootstrap Compliance**: Menyelaraskan modul RAB dengan standar pemuatan monolitik sekuensial sistem coffee.co GL.

**Kepatuhan Protokol:**
- **No Schema Change**: Tetap pada DBV-27.
- **Ordered Loading**: Menjamin integritas pemanggilan fungsi lintas file JS.

---

## [RC24/v64] - 2026-05-15
### Architecture: Configuration Access & Documentation Sync
Implementasi akses langsung ke file konfigurasi registry dari frontend dan sinkronisasi otomatis dokumentasi sistem.

**Pencapaian Utama:**
- **Static Mount `/config`**: Penambahan mount point `/config` di `main.py` untuk mengizinkan frontend membaca file JSON di folder `config/` (Registry-based Configuration).
- **Config Cleanup**: Pembersihan dan sinkronisasi `module-registry.json`, `sidebar.json`, dan `groups.json`. Pemindahan indeks `M-089` ke `AST-01/02`, penyembunyian `FIN-06`, dan pelabelan modul `partial`/`ghost`.
- **Automated Sync**: Eksekusi `sync_docs.py` untuk menyelaraskan versi, tanggal, dan metadata di seluruh dokumen inti (`MASTER_INDEX`, `MASTER_MAP_*`).
- **Log Reconciliation**: Pembaruan `version.json` dan `CHANGELOG.md` untuk mencatat kemajuan sesi terbaru.

**Kepatuhan Protokol:**
- **Zero Schema Change**: Tetap pada DBV-27.
- **Modular Config**: Mendukung arsitektur registry-driven untuk menu dan pengaturan modul.

---

## [RC24/v63] - 2026-05-15
### Sidebar Architecture: Registry & Navigation Gaps Fix
Standardisasi arsitektur sidebar dan sinkronisasi registry modul untuk memastikan konsistensi menu navigasi.

**Pencapaian Utama:**
- **Sidebar Module Standardization**: Pembersihan konflik indeks pada menu navigasi dan penyelarasan dengan domain taxonomy (Perbankan, Pembelian, Keuangan, dll).
- **Registry Alignment**: Sinkronisasi `config/module_registry.json` sebagai source of truth tunggal untuk otorisasi dan tampilan menu.
- **Ghost Module Resolution**: Penghapusan entri menu yatim piatu dan perbaikan link yang mengarah ke file legacy.
- **System Integrity Audit**: Verifikasi konsistensi antara skema backend dan interface frontend pasca-refaktor monolitik.

**Kepatuhan Protokol:**
- **Registry-First**: Navigasi kini sepenuhnya dikendalikan oleh konfigurasi registry.
- **Standardized Indexing**: Penggunaan kode FIN, BNK, OPS, PAY yang konsisten.

---

## [RC24/v62] - 2026-05-14
### Frontend Architecture: Stabilization Audit & Reconciliation
Pembersihan teknis menyeluruh (Technical Debt Purge) dan rekonsiliasi dokumentasi untuk memastikan sistem berjalan di atas "Gold Bootstrap" yang bersih tanpa residu legacy.

**Pencapaian Utama:**
- **Critical Bug Fix**: Resolusi `ReferenceError: lockCOAFormat` di `coa.js` melalui perbaikan penamaan fungsi dan sinkronisasi global scope.
- **Global Exposure Reconciliation**: Audit dan perbaikan 10 file JS untuk memastikan seluruh event handler (`onclick`) memiliki akses ke fungsi yang relevan (khususnya pada modul Payroll dan COA Category).
- **Backend Proxy Decommissioning**: Pelepasan (unregistration) 3 file router redundan (`master_api.py`, `bank_routes.py`, `payroll_routes.py`) yang telah digantikan oleh sistem modular.
- **Documentation Normalization**: Pemisahan inventaris "History" dari "Current" di `MASTER_MAP_MODULES.md` untuk mencegah kebingungan audit di masa depan.
- **Sidebar Navigation Bridge**: Implementasi bridge `_go_real` di `core.js` untuk menjamin konektivitas navigasi sidebar dari `index.html`.

**Kepatuhan Protokol:**
- **Single Source of Truth**: Dokumentasi kini hanya mengakui 10 file JS monolitik sebagai aset aktif.
- **Frozen Schema Compliance**: Tidak ada perubahan skema (DBV-27).

---

## [RC24/v61] - 2026-05-14
### Frontend Architecture: Monolithic "Gold Bootstrap" Finalization
Konsolidasi seluruh modul frontend menjadi 10 file domain-spesifik monolitik untuk menghilangkan ketergantungan pada ESM/Bundler dan memastikan stabilitas runtime browser-native.

**Pencapaian Utama:**
- **Monolithic Domain Hubs**: Penggabungan 30+ file kecil menjadi 10 file utama (`core.js`, `coa.js`, `master.js`, `settings.js`, `trx.js`, `banking.js`, `payroll.js`, `aset.js`, `purchase.js`, `reports.js`).
- **Entry Point Restoration**: Penghapusan `app.js` (ESM) dan pengembalian inisialisasi aplikasi ke `window.onload` di `core.js`.
- **Sequential Script Loading**: Pembaruan `index.html` untuk memuat seluruh skrip secara sekuensial guna menjamin ketersediaan scope global.
- **Reporting Centralization**: Penyatuan seluruh logika laporan keuangan ke dalam `reports.js` dan laporan tenaga kerja ke dalam `payroll.js`.
- **Cleanup & Decommissioning**: Penghapusan direktori `static/js/src/` dan file-file ESM yang redundan untuk membersihkan codebase.

**Kepatuhan Protokol:**
- **Zero ESM Reliance**: Aplikasi kini berjalan sepenuhnya menggunakan skrip browser standar.
- **Global Scope Availability**: Semua fungsi utama telah diekspos ke objek `window` untuk kompatibilitas handler HTML.

---

## [RC24/v60] - 2026-05-14
### Frontend Refactor: Modular UI Standards (Session 2: #9–11)
Penyelesaian refaktor tahap kedua pada modul operasional (Upah, Pekerja, dan Aset Tetap) untuk standarisasi arsitektur "Gold Bootstrap".

**Pencapaian Utama:**
- **Modular UI Helpers**: Ekstraksi helper rendering baris (`_upahRiwayatRow`, `_workerRow`, `_asetRow`, `_jadwalRow`) untuk mengurangi duplikasi kode.
- **Persistent DOM Modals**: Pemisahan template modal (`_akatModal`, `_asetModal`) dari fungsi utama halaman untuk performa rendering yang lebih stabil.
- **Shared Worker Utilities**: Implementasi `_workerOptions` di `workers.js` sebagai pusat mapping dropdown pekerja lintas modul.
- **Logic Decoupling**: Pemisahan validasi data dan pengumpulan biaya lapangan dari alur CRUD utama.
- **Constant Definition**: Standarisasi daftar statis seperti `BIAYA_LABEL` dan `JENIS_PEKERJAAN_LIST`.

**Kepatuhan Protokol:**
- **Integer Sen Compliance**: Menjamin seluruh input moneter (upah, nilai perolehan aset) tetap dalam standar integer sen.
- **Frozen Schema Integrity**: Tidak ada perubahan pada skema database (DBV-27 tetap).

---

## [RC24/v59] - 2026-05-14
### Frontend Refactor: Modular UI Standards (Session 1: #1–8)
Refaktor tahap pertama pada modul-modul frontend utama (Payroll, Purchase, Master Data) untuk meningkatkan keterbacaan kode, modularitas UI, dan konsistensi estetik "Gold Bootstrap".

**Pencapaian Utama:**
- **Modular UI Helpers**: Implementasi helper row dan badge (`_employeeRow`, `_kasbonRow`, `_invoiceListRow`, dll) untuk memisahkan logika rendering dari orkestrasi halaman.
- **Strict DOM Separation**: Pemisahan pengambilan data form (`empData`, `_getEmpFormData`) dari logika bisnis API untuk memudahkan unit testing dan debugging.
- **Template Literal Indentation**: Standarisasi indentasi HTML dalam string template JavaScript untuk struktur kode yang lebih visual.
- **Sectionized Documentation**: Penambahan header seksi (───) dan komentar JSDoc pada file `payroll.js`, `saldo_awal.js`, `employees.js`, `kasbon.js`, dan `purchase.js`.
- **Logic Cleanup**: Pemecahan baris kode panjang (one-liners) menjadi blok logika yang deskriptif dan penghapusan redundansi pada modal rendering.

**Kepatuhan Protokol:**
- **Zero Functionality Regression**: Menjamin fitur CRUD dan integrasi jurnal tetap berjalan 100% sesuai spesifikasi.
- **ESM Alignment**: Penyelarasan gaya penulisan dengan standar ES Modules (RC24-v58).

---

## [RC24/v58] - 2026-05-13
### Frontend Architecture: ES Module Migration (Full)
Refaktor besar-besaran arsitektur frontend dari sistem monolitik berbasis tag `<script>` menjadi sistem **ES Modules (ESM)** dengan entry point tunggal untuk meningkatkan performa, skalabilitas, dan maintainability.

**Pencapaian Utama:**
- **Single Entry Point**: Implementasi `static/js/app.js` sebagai pusat inisialisasi aplikasi (RC24-v58).
- **Domain-Driven Modularization**: Pemisahan seluruh fitur aplikasi ke dalam direktori `static/js/src/modules/` (Banking, Payroll, Transactions, Assets, Reports, RAB, dll).
- **Core Package Isolation**: Sentralisasi logika inti ke dalam `static/js/src/core/` (API, Router, State, Helpers).
- **Shared Utilities**: Pembuatan library bersama di `static/js/src/shared/` untuk konsistensi UI (COA Selects, Partner Selects, Trx Utils).
- **Legacy Compatibility**: Implementasi `window exposure` untuk menjaga fungsionalitas handler `onclick` pada HTML lama tanpa merusak arsitektur modul.
- **Full Scope Refactor**: Migrasi 100% fitur termasuk modul RAB yang baru saja dibangun ke dalam standar ESM.

**Kepatuhan Protokol:**
- **Zero Logic Change**: Refaktor murni pada struktur tanpa mengubah logika bisnis akuntansi.
- **Namespace Cleanliness**: Eliminasi polusi variabel global melalui sistem import/export eksplisit.

---
