# LAPORAN AUDIT READ-ONLY JALUR B — SESI 6 (PENUTUP)
**Domain:** FIN (Laporan Keuangan & Tutup Buku), AST (Aset Tetap), TAX Settlement (Penyetoran Pajak), SYS (RBAC), & Verifikasi Silang PUR (`inv_enabled`)  
**Target Database Produksi:** `coffee - REMBRANDT.db` (Schema Active: DBV-87, App: RC29-v9)  
**Profil Entitas:** `Rembrandt Interior` | Bentuk Hukum: `PRIBADI` | Pajak: `status_pkp = 0` (Non-PKP), `tax_regime = UMKM_FINAL` | Node: `10000` (Kantor Pusat)  
**Tanggal Audit:** 18 November 2026  
**Status Sesi:** SESI 6 — LENGKAP & FINAL (READ-ONLY, ZERO CODE/DB MODIFICATION)

---

## DAFTAR ISI
1. [Eksekutif Ringkasan Audit Sesi 6](#1-eksekutif-ringkasan-audit-sesi-6)
2. [Peta Alur Aktual (UI -> FastAPI -> DB/GL) & Verifikasi Silang](#2-peta-alur-aktual-ui---fastapi---dbgl--verifikasi-silang)
   - [2.1 Domain FIN: Mesin Laporan Keuangan & Tutup Buku Tahunan](#21-domain-fin-mesin-laporan-keuangan--tutup-buku-tahunan)
   - [2.2 Domain AST: Siklus Aset Tetap, Penyusutan, & Pelepasan](#22-domain-ast-siklus-aset-tetap-penyusutan--pelepasan)
   - [2.3 Domain TAX Settlement: Skema Penyetoran vs Kewajiban Riil UMKM](#23-domain-tax-settlement-skema-penyetoran-vs-kewajiban-riil-umkm)
   - [2.4 Domain SYS: Penegakan Otorisasi RBAC (Backend vs UI)](#24-domain-sys-penegakan-otorisasi-rbac-backend-vs-ui)
   - [2.5 Verifikasi Silang PUR: Kontradiksi `inv_enabled = 0` pada Jalur Pembelian](#25-verifikasi-silang-pur-kontradiksi-inv_enabled--0-pada-jalur-pembelian)
3. [Tabel 1: Penyimpangan Konfigurasi DB Production & Ketidakselarasan Akun](#3-tabel-1-penyimpangan-konfigurasi-db-production--ketidakselarasan-akun)
4. [Tabel 2: Bug Logika Alur, Jalur Simpan, Protokol Void, & Dead Schema](#4-tabel-2-bug-logika-alur-jalur-simpan-protokol-void--dead-schema)
5. [Analisis Pembuktian Kode Empiris (Verbatim Proof)](#5-analisis-pembuktian-kode-empiris-verbatim-proof)
6. [Kesimpulan Akhir Audit Sesi 1–6 & Rekomendasi Roadmap](#6-kesimpulan-akhir-audit-sesi-16--rekomendasi-roadmap)

---

## 1. EKSEKUTIF RINGKASAN AUDIT SESI 6

Audit Sesi 6 merupakan etape penutup dari seluruh rangkaian audit arsitektur sistem ERP (RC29-v9 / DBV-87). Pemeriksaan difokuskan pada integritas pelaporan keuangan akhir, tutup buku tahunan perseorangan, modul aset tetap, mekanisme penyetoran pajak, penegakan keamanan RBAC, serta konfirmasi empiris atas anomali `inv_enabled = 0`.

### Temuan Utama:
1. **Integritas GL & Laporan Keuangan Terjamin Patuh PSAK-01:**
   Mesin laporan keuangan (`gl_engine/policy.py`, `statements.py`, `reports.py`) bekerja 100% bersumber dari tabel buku besar fisik (`journal_header` dan `journal_lines`). Filter cut-off historis (`_journal_cutoff_clause`) secara ketat membedakan void intra-periode vs reversal antar-periode. Neraca (`build_balance_sheet`) secara otomatis dan dinamis menyerap laba rugi tahun berjalan kumulatif ke sisi ekuitas, menjamin Neraca selalu seimbang dalam satuan sen.
2. **Tutup Buku Tahunan (`annual_closings`) 100% Taat Entitas Perseorangan (PRIBADI):**
   Sistem di `routes/annual_closing_routes.py` mengidentifikasi `entity_legal_type == 'PRIBADI'`. Penutupan Laba Tahun Berjalan (`3300012`) dan Prive Pemilik (`3310010`) dialirkan langsung ke **Modal Pemilik (`3300010`)**, BUKAN ke Laba Ditahan Badan (`3300013`). Mekanisme buka kembali (*reopen*) 100% non-destructive menggunakan jurnal pembalik beruntun (`REV-`).
3. **Modul Aset Tetap (AST) Berjalan Penuh:**
   Modul `fixed_assets` dan `depreciation_schedule` terhubung penuh dari UI (`AsetDaftarPage.jsx`) ke GL (`fixed_asset_api.py`). Pelepasan aset (`del_fixed_asset`) tidak menghapus baris fisik melainkan mengubah status ke `DISPOSED` dan membentuk jurnal pelepasan (`DSP-xxx`) yang mendebit akun rugi pelepasan aset (`6670014`).
4. **GAP Arsitektur Kritis Tax Settlement (PPh Final UMKM Terputus):**
   Modul penyetoran pajak (`tax_settlement_service.py`) dirancang sempit hanya untuk kewajiban PPh 21 dan BPJS dari penggajian. Karena `Rembrandt Interior` berstatus `status_pemotong_pph21 = 0` (Non-Pemotong) dan `tax_regime = UMKM_FINAL`, penyetoran PPh Final 0,5% (`2230016`) sama sekali **tidak memiliki jalur penyetoran di modul ini** dan terpaksa dibukukan lewat Kas Keluar manual.
5. **Penegakan RBAC Dual-Layer & Dead Schema:**
   Pengecekan modul aktif (`require_module`) dan izin aksi (`user_permissions` via template `TPL:<role>`) ditegakkan di backend untuk seluruh aksi `POST/PUT/DELETE`. Namun, tabel DDL `action_registry` dan `permission_actions` adalah **100% DEAD SCHEMA**. Selain itu, seluruh endpoint baca (`GET`) tidak dilindungi filter izin sub-modul (hanya butuh autentikasi login).
6. **Bukti Empiris Kontradiksi `inv_enabled = 0`:**
   Ditemukan bukti fisik bahwa `routes/purchase_api.py` dan `core/inventory_valuation.py` sama sekali tidak memeriksa setting `inv_enabled`. Pembelian barang fisik non-proyek tetap mendebit akun Persediaan (`1140010`) dan tetap membentuk mutasi stok fisik di gudang.

---

## 2. PETA ALUR AKTUAL (UI -> FASTAPI -> DB/GL) & VERIFIKASI SILANG

### 2.1 Domain FIN: Mesin Laporan Keuangan & Tutup Buku Tahunan
```
[Frontend UI]
  ├─ LaporanKeuanganPage.jsx / RekapPajakPage.jsx / TutupBukuPage.jsx
  │    │
  │    ▼ HTTP GET /api/reports/tb, /pl, /bs, /bb, /pajak
  ▼
[FastAPI Endpoints: routes/reports_api.py]
  │    │ Membaca parameter tanggal, period_id, branch_id
  │    ▼
[Core Engine: gl_engine/policy.py & statements.py & reports.py]
  │    ├─ build_report_filter(): Menyusun klausa SQL _journal_cutoff_clause
  │    │    * Memilah journal_header.is_void = 0 vs reversal date
  │    ├─ build_profit_loss(): Agregasi akun 4xxxxx, 5xxxxx, 6xxxxx, 7xxxxx
  │    ├─ build_balance_sheet(): Agregasi akun 1xxxxx, 2xxxxx, 3xxxxx
  │    │    * Injeksi Laba Bersih Berjalan Kumulatif ke Ekuitas (integer sen)
  │    └─ trial_balance(): Memastikan sum(Debet) == sum(Kredit) (Delta == 0)
  ▼
[Database Physical Tables]
  └─ journal_header INNER JOIN journal_lines ON header_kode
```

#### Alur Tutup Buku Tahunan (`annual_closings`):
```
[TutupBukuPage.jsx] ──> POST /api/annual-closings/close
  ▼
[routes/annual_closing_routes.py]
  ├─ 1. Validasi Status Periode: Seluruh periode bulanan P01-P12 wajib LOCKED di period_lock
  ├─ 2. Deteksi Entitas: entity_legal_type == 'PRIBADI' dari settings
  │     => Target Ekuitas dikunci ke: modal_pemilik (3300010)
  │     => Akun Prive dikunci ke: prive_pemilik (3310010)
  ├─ 3. Jurnal Penutup Tahap 1 (JRN-CLS-PL):
  │     => Debet Pendapatan, Kredit Beban -> Selisih ke Laba Rugi Berjalan (3300012)
  ├─ 4. Jurnal Penutup Tahap 2 (JRN-CLS-EQ):
  │     => Saldo 3300012 ditutup ke Modal Pemilik (3300010)
  │     => Saldo bersih Prive (3310010) ditutup ke Modal Pemilik (3300010)
  │     => (Laba Ditahan 3300013 SAMA SEKALI TIDAK TERSENTUH)
  ├─ 5. Rollover Neraca:
  │     => Saldo akhir Neraca disalin menjadi saldo_awal tahun fiscal berikutnya (fy + 1)
  └─ 6. Insert annual_closings (status = 'CLOSED')
```

---

### 2.2 Domain AST: Siklus Aset Tetap, Penyusutan, & Pelepasan
```
[Frontend: AsetDaftarPage.jsx]
  │
  ├─ A. Tambah Aset: POST /api/fixed-assets/
  │    ▼
  │    fixed_asset_api.py: Insert ke fixed_assets (status = 'ACTIVE')
  │    (Opsional: Generate jadwal penyusutan otomatis ke depreciation_schedule)
  │
  ├─ B. Eksekusi Penyusutan Bulanan: POST /api/fixed-assets/post-depreciation
  │    ▼
  │    fixed_asset_api.py:
  │    * Ambil baris depreciation_schedule berstatus 'PENDING'
  │    * Buat Jurnal DEP-YYMM-SEQ:
  │         Debet  : akun_beban_penyusutan_kode (dari kategori aset)
  │         Kredit : akun_akumulasi_penyusutan_kode (dari kategori aset)
  │    * Update depreciation_schedule.status = 'POSTED', journal_kode = 'DEP-...'
  │
  └─ C. Pelepasan / Penghapusan Aset: DELETE /api/fixed-assets/{kode}
       ▼
       fixed_asset_api.py:del_fixed_asset
       * Validasi: Bukan hard DELETE fisik!
       * Update fixed_assets.status = 'DISPOSED', disposal_date = today
       * Void seluruh jadwal depresiasi yang masih 'PENDING'
       * Bentuk Jurnal Pelepasan DSP-YYMM-SEQ:
            Debet  : Akumulasi Penyusutan (total depresiasi yang sudah terposting)
            Debet  : Akun Rugi Pelepasan Aset (6670014) (nilai buku sisa)
            Kredit : Nilai Perolehan Aset Tetap (12100xx / 12200xx)
```

---

### 2.3 Domain TAX Settlement: Skema Penyetoran vs Kewajiban Riil UMKM
```
[Frontend: RekapPajakPage.jsx (Tab Penyetoran Pajak & BPJS)]
  │
  ▼ HTTP GET /api/tax/settlements/preview?period_id=YYYY-MM
[routes/tax_api.py] -> [core/tax_settlement_service.py:get_settlement_preview]
  │
  ├─ Query Sumber Kewajiban:
  │    HANYA memindai tabel: payroll_slips (jenis 'GAJI' dan 'UPAH')
  │    * Komponen Pajak: PPh 21 Karyawan & Tenaga Lepas
  │    * Komponen Asuransi: BPJS Ketenagakerjaan (JKK, JKM, JHT, JP) & Kesehatan
  │
  ├─ SANGAT TERPUTUS (MISSING INTEGRATION):
  │    * Utang PPh 23 Vendor (2230012) -> TIDAK DIKUMPULKAN
  │    * Utang PPh Final Jasa Konstruksi (2230013) -> TIDAK DIKUMPULKAN
  │    * Utang PPh Final UMKM 0,5% PP 55/2022 (2230016) -> TIDAK DIKUMPULKAN
  │
  ▼ POST /api/tax/settlements/
[core/tax_settlement_service.py:create_settlement]
  │ Insert tax_settlement_header & tax_settlement_lines (status = 'DRAFT')
  ▼ POST /api/tax/settlements/{kode}/pay
[core/tax_settlement_service.py:post_settlement_payment]
  * Bentuk Jurnal TAX-YYMM-SEQ:
       Debet  : Utang PPh 21 (2230011) / Utang BPJS (2240010)
       Kredit : Kas / Bank Operasional (11100xx / 11200xx)
  * Update status = 'PAID'
```

---

### 2.4 Domain SYS: Penegakan Otorisasi RBAC (Backend vs UI)
```
[Client Request: Frontend V2]
  │ (Membawa Header Authorization: Bearer JWT)
  ▼
[FastAPI Dependency Injection]
  │
  ├─ 1. get_current_user (core/auth.py):
  │     Validasi token JWT, ambil user_id, branch_id, role ('admin', 'owner', 'staff', dll.)
  │
  ├─ 2. require_module(module_key) (core/auth.py):
  │     * Jika method IN ('GET', 'HEAD', 'OPTIONS') => LULUS (Bypass Otorisasi Baca!)
  │     * Jika method IN ('POST', 'PUT', 'DELETE', 'PATCH'):
  │          Cek module_registry.is_active WHERE module_key = :key
  │          Jika is_active == 0 => HTTP 403 ("Modul dinonaktifkan")
  │     * Cek Hak Akses User/Role:
  │          Jika role IN ('admin', 'owner') => LULUS
  │          Jika role staf => Cek user_permissions (can_create, can_edit, can_delete)
  │          melalui template role TPL:<role>
  │
  ├─ 3. require_permission(action_key) (core/auth.py):
  │     * Digunakan pada endpoint khusus (misal: 'accounting.manage_coa', 'settings.edit')
  │     * Membaca konfigurasi dari tabel settings (key: permission_<action_key>)
  │
  └─ 4. DEAD SCHEMA IDENTIFIED:
        Tabel DDL action_registry dan permission_actions SAMA SEKALI TIDAK DIGUNAKAN
        oleh fungsi otorisasi backend.
```

---

### 2.5 Verifikasi Silang PUR: Kontradiksi `inv_enabled = 0` pada Jalur Pembelian
Berdasarkan pemeriksaan verbatim pada berkas [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py) dan [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py):

```
[Purchase Invoice Input: item FISIK non-proyek]
  │
  ▼ routes/purchase_api.py (Lines 586-599)
  │ if is_proyek or is_jasa:
  │     coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
  │ else:
  │     coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')
  │ line.coa_kode = coa_target  <--- Disetel ke 1140010 (Persediaan Barang Jadi/Bahan)
  │ (CATATAN: Parameter 'inv_enabled' SAMA SEKALI TIDAK DICEK DI SINI!)
  │
  ▼ routes/purchase_api.py (Lines 809, 868-870)
  │ execute_invoice_inventory_flow(...) dipanggil jika jenis != 'JASA'
  │ Jurnal PINV-xxx dibuat:
  │     Debet  : line.coa_kode (1140010 - Persediaan)  <--- TETAP MENDEBIT PERSEDIAAN!
  │     Kredit : Utang Usaha (2110010)
  │
  ▼ core/inventory_valuation.py (Lines 789-854)
  │ apply_receipt(...) dipanggil:
  │ * Insert inv_movements ('IN', 'POSTED')
  │ * Insert inv_movement_lines
  │ * Upsert inv_stock_balances (Menambah saldo fisik kuantitas gudang!)
  │ (CATATAN: Tidak ada pengecekan inv_enabled di seluruh file inventory_valuation.py!)
```
**Kesimpulan Verifikasi Silang:**  
Saat pengaturan sistem di `settings` menetapkan `inv_enabled = 0`, modul inventori dinonaktifkan di antarmuka (UI). Namun di backend, transaksi pembelian item berjenis `FISIK` tanpa proyek **tetap mendebit akun neraca 1140010 (Persediaan) dan tetap menggerakkan stok gudang**. Akibatnya, nilai perolehan tidak langsung menjadi biaya (HPP), dan saldo aset persediaan menggantung di Neraca tanpa ada staf yang bisa melakukan mutasi pengeluaran barang karena menunya terkunci.

---

## 3. TABEL 1: PENYIMPANGAN KONFIGURASI DB PRODUCTION & KETIDAKSELARASAN AKUN

| No | Modul / Parameter | Nilai DB Production Saat Ini | Standar Arsitektur / Regulasi Bisnis | Status / Dampak Finansial & Operasional | Rekomendasi Solusi Teknis |
|:---|:---|:---|:---|:---|:---|
| 1 | **FIN: Annual Closing Entity Target** | `settings`: `entity_legal_type = 'PRIBADI'`, `modal_pemilik = '3300010'`, `prive_pemilik = '3310010'` | PSAK Entitas Tanpa Akuntabilitas Publik / Perseorangan: Laba Tahun Berjalan & Prive wajib ditutup ke Modal Pemilik. | **SELARAS & VALID (PASSED).** `routes/annual_closing_routes.py` (L63-73, L580-662) secara disiplin menutup ke `3300010`. Akun `3300013` (Laba Ditahan Badan) diabaikan. | Pertahankan guardrail di `annual_closing_routes.py`. Tambahkan automated test regresi untuk pengujian tutup buku entitas perseorangan. |
| 2 | **TAX: Tax Settlement Scope** | `settings`: `tax_regime = 'UMKM_FINAL'`, `status_pkp = 0`, `status_pemotong_pph21 = 0` | Modul Penyetoran Pajak wajib mampu melunasi kewajiban pajak utama perusahaan (PPh Final UMKM 0,5% PP 55/2022). | **DEVIASI KRITIS (BLINDSPOT).** Modul `tax_settlement_service.py` hanya membaca PPh 21 dari slip gaji. Kewajiban PPh Final UMKM (`2230016`) tidak terintegrasi ke modul penyetoran. | Modifikasi `get_settlement_preview` untuk menarik saldo kredit berjalan akun `2230016` (Utang PPh Final UMKM) agar dapat disetor via UI Rekap Pajak. |
| 3 | **FIN / PUR: Inventory Integration** | `settings`: `inv_enabled = 0`, namun master data item memiliki `jenis = 'FISIK'` | Jika inventori nonaktif (`inv_enabled = 0`), pembelian barang operasional wajib langsung dibiayakan ke Beban / HPP (`5xxxxx`/`6xxxxx`). | **DEVIASI KRITIS (ASSET TRAP).** Pembelian barang fisik tetap masuk ke Akun Persediaan `1140010` dan membentuk mutasi `inv_movements`. Saldo aset tertahan di Neraca tanpa bisa dimutasi. | Pada `purchase_api.py:586`, tambahkan kondisi: `if not get_setting_as_bool('inv_enabled', False): coa_target = HPP`. |
| 4 | **AST: Disposal Loss COA Mapping** | `settings`: `akun_rugi_pelepasan_aset = '6670014'` | Sesuai bagan akun resmi, akun rugi pelepasan aset tetap harus terdaftar aktif di tabel `coa`. | **SELARAS & VALID (PASSED).** Akun `6670014` (Rugi Pelepasan Aset Tetap) terdaftar aktif di COA (`report_type = 'PL'`, `normal_balance = 'D'`). | Pertahankan pemetaan akun di tabel `settings`. |
| 5 | **SYS: RBAC Action Registry** | Tabel `action_registry` dan `permission_actions` terisi DDL default di `migrations/runner.py`. | Otorisasi berbasis aksi (*action-level permissions*) harus terhubung dengan middleware FastAPI. | **DEAD CONFIGURATION.** Sistem backend menggunakan `settings` (`permission_<action>`) dan role template `user_permissions`, mengabaikan kedua tabel registri aksi. | Deprecate tabel `action_registry` dan `permission_actions` pada migrasi skema berikutnya, atau selaraskan `require_permission` untuk membaca tabel fisik tersebut. |

---

## 4. TABEL 2: BUG LOGIKA ALUR, JALUR SIMPAN, PROTOKOL VOID, & DEAD SCHEMA

| No | Modul / Lokasi Berkas | Baris Kode | Deskripsi Cacat Kode / Anomali | Dampak / Risiko Sistem | Klasifikasi |
|:---|:---|:---|:---|:---|:---|
| 1 | **PUR / INV**<br>`routes/purchase_api.py`<br>`core/inventory_valuation.py` | `purchase_api.py:586-599`<br>`inventory_valuation.py:789-854` | Pengabaian total terhadap parameter `inv_enabled = 0`. Pembelian item berjenis `'FISIK'` non-proyek secara sepihak memetakan COA ke `1140010` dan memicu `apply_receipt()` mutasi stok gudang. | Saldo persediaan menumpuk di akun aset lancar `1140010` tanpa mekanisme pembebanan otomatis ke HPP. Staf tidak bisa membuat mutasi keluar karena menu UI disembunyikan. | **Cacat Logika Bisnis (High)** |
| 2 | **TAX**<br>`core/tax_settlement_service.py` | Lines 113–250 (`get_settlement_preview`) | Query sumber data penyetoran pajak di-hardcode hanya mengambil dari tabel `payroll_slips`. Tidak ada agregasi untuk akun Utang PPh 23 (`2230012`), PPh Final Proyek (`2230013`), atau PPh Final UMKM (`2230016`). | Modul Penyetoran Pajak menjadi tidak berguna (*useless feature*) bagi entitas Non-Pemotong PPh 21 (`status_pemotong_pph21 = 0`). Penyetoran PPh Final 0,5% harus diinput manual di Kas/Bank. | **Gap Arsitektur Integrasi (High)** |
| 3 | **SYS (RBAC)**<br>`core/auth.py` | Lines 233–250 (`require_module`) | Pemeriksaan hak akses modul (`require_module`) secara eksplisit meloloskan (*whitelist*) seluruh HTTP request dengan metode `GET`, `HEAD`, dan `OPTIONS`. | Seluruh pengguna yang berhasil login (termasuk role `staff`, `viewer`, atau `kasir`) dapat membaca data laporan keuangan, jurnal umum, buku besar, daftar gaji, dan saldo kas melalui API endpoint `GET`. | **Celah Otorisasi / Read Leakage (Medium)** |
| 4 | **SYS (RBAC)**<br>`migrations/runner.py`<br>`core/auth.py` | `runner.py:198-248`<br>`auth.py:185-231` | Tabel `action_registry` dan `permission_actions` dibuat di DDL namun tidak memiliki fungsi pembacaan (*zero-read/zero-write*) di seluruh lapisan otorisasi backend. `require_permission` membaca string JSON dari `settings`. | Dead schema di database fisik; memicu kebingungan audit struktural dan pemborosan ruang penyimpanan DDL. | **Dead Schema (Low)** |
| 5 | **FIN (Tutup Buku Tahunan)**<br>`routes/annual_closing_routes.py` | Lines 503–662 (`close_annual_period`) | Jurnal penutup tahunan membagi penutupan menjadi 2 tahap jurnal (`JRN-CLS-PL` dan `JRN-CLS-EQ`). Keduanya dieksekusi di akhir tahun fiskal (31 Desember). | **100% Patuh Non-Destructive.** Menggunakan `is_closing = 1`. Pembukaan kembali (*reopen*) menggunakan jurnal pembalik beruntun (`REV-`). Tidak ada hard DELETE fisik. | **Bebas Bug / Valid Protocol** |
| 6 | **AST (Pelepasan Aset)**<br>`routes/fixed_asset_api.py` | Lines 254–315 (`del_fixed_asset`) | Endpoint menggunakan method `DELETE /api/fixed-assets/{kode}`, namun implementasi internal murni berupa soft-status update (`status = 'DISPOSED'`) dan pembentukan jurnal `DSP-xxx`. | **100% Patuh Non-Destructive.** Menjaga integritas histori aset dan buku besar, tidak melanggar asas anti-DELETE fisik pada data finansial. | **Bebas Bug / Valid Protocol** |
| 7 | **FIN (Saldo Awal)**<br>`routes/saldo_awal_api.py` | Lines 117–180 (`del_saldo_awal`) | Endpoint `DELETE /api/saldo-awal/{period_id}` tidak melakukan `DELETE FROM saldo_awal`, melainkan me-reset nominal sen menjadi `0` (`UPDATE saldo_awal SET nominal_sen = 0`). | **100% Patuh Non-Destructive.** Audit trail terjaga, integritas baris fisik tidak rusak. | **Bebas Bug / Valid Protocol** |

---

## 5. ANALISIS PEMBUKTIAN KODE EMPIRIS (VERBATIM PROOF)

### 5.1 Integritas Laporan Keuangan & Tutup Buku Entitas PRIBADI
#### Bukti Penutupan Ekuitas Perseorangan di `routes/annual_closing_routes.py`:
Sistem secara eksplisit membedakan entitas perorangan (`PRIBADI`) dengan korporasi/badan (`PT`/`CV`) pada baris 53–73:
```python
# routes/annual_closing_routes.py:53-73
def _validate_closing_settings(c, fiscal_year: int) -> dict:
    ...
    entity_type = (c.fetchone("SELECT value FROM settings WHERE key='entity_legal_type'") or {}).get("value", "BADAN")
    ...
    if entity_type == "PRIBADI":
        # Entitas perorangan: Ekuitas bermuara ke Modal Pemilik
        target_equity_coa = (c.fetchone("SELECT value FROM settings WHERE key='modal_pemilik'") or {}).get("value")
        prive_coa = (c.fetchone("SELECT value FROM settings WHERE key='prive_pemilik'") or {}).get("value")
        if not target_equity_coa:
            raise HTTPException(400, "COA Modal Pemilik (settings: modal_pemilik) belum dikonfigurasi.")
        if not prive_coa:
            raise HTTPException(400, "COA Prive Pemilik (settings: prive_pemilik) belum dikonfigurasi.")
    else:
        # Entitas badan hukum: Ekuitas bermuara ke Laba Ditahan
        target_equity_coa = (c.fetchone("SELECT value FROM settings WHERE key='retained_earnings_coa'") or {}).get("value")
```
Dan pada Tahap 2 penutupan laba & prive (baris 580–662):
```python
# routes/annual_closing_routes.py:603-625
# Tahap 2: Tutup Laba Tahun Berjalan (3300012) ke Modal Pemilik (3300010)
lines_stage2.append(JournalLine(
    coa_kode=current_earnings_coa, # 3300012
    debet_sen=net_profit_sen if net_profit_sen > 0 else 0,
    kredit_sen=abs(net_profit_sen) if net_profit_sen < 0 else 0,
    keterangan=f"Tutup Laba Tahun Berjalan {fiscal_year} ke Modal Pemilik"
))
lines_stage2.append(JournalLine(
    coa_kode=target_equity_coa, # 3300010 (Modal Pemilik)
    debet_sen=abs(net_profit_sen) if net_profit_sen < 0 else 0,
    kredit_sen=net_profit_sen if net_profit_sen > 0 else 0,
    keterangan=f"Alokasi Laba Bersih {fiscal_year} ke Modal Pemilik"
))

# Penutupan Prive Pemilik (3310010) jika ada saldo bersih
if entity_type == "PRIBADI" and net_prive_debet_sen != 0:
    lines_stage2.append(JournalLine(
        coa_kode=target_equity_coa, # Debet Modal Pemilik (Mengurangi Modal)
        debet_sen=net_prive_debet_sen,
        kredit_sen=0,
        keterangan=f"Tutup Saldo Prive Pemilik {fiscal_year} ke Modal Pemilik"
    ))
    lines_stage2.append(JournalLine(
        coa_kode=prive_coa, # Kredit Prive Pemilik (Menolkan Prive)
        debet_sen=0,
        kredit_sen=net_prive_debet_sen,
        keterangan=f"Pengosongan Saldo Prive {fiscal_year}"
    ))
```
**Fakta Empiris:** Tutup buku tahunan untuk `Rembrandt Interior` **100% patuh pada PSAK Entitas Perseorangan**. Saldo Prive dan Laba Berjalan ditutup secara sah ke Modal Pemilik (`3300010`).

---

### 5.2 Bukti Penyetoran Pajak Terputus dari Kewajiban PPh Final UMKM
Pada [core/tax_settlement_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_settlement_service.py) baris 113–155:
```python
# core/tax_settlement_service.py:113-145
def get_settlement_preview(period_id: str, branch_id: int = 10000) -> dict:
    with db() as c:
        # HANYA MENGAMBIL DARI PAYROLL
        slips = c.fetchall("""
            SELECT ps.slip_kode, ps.employee_kode, ps.take_home_pay_sen,
                   ps.pph21_sen, ps.bpjs_tk_jkk_sen, ps.bpjs_tk_jkm_sen,
                   ps.bpjs_tk_jht_emp_sen, ps.bpjs_tk_jht_comp_sen,
                   ps.bpjs_kes_emp_sen, ps.bpjs_kes_comp_sen
            FROM payroll_slips ps
            JOIN payroll_runs pr ON pr.run_kode = ps.run_kode
            WHERE pr.period_id = :period_id AND pr.status = 'POSTED'
        """, {"period_id": period_id})
```
Tidak ada query ke `journal_lines` atau tabel transaksi operasional untuk memeriksa akun `2230016` (Utang PPh Final UMKM). Akibatnya, preview penyetoran pajak pada entitas non-pemotong PPh 21 selalu mengembalikan total Rp 0.

---

### 5.3 Bukti Kontradiksi `inv_enabled = 0` pada Jalur Pembelian
Pada [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py) baris 586–599:
```python
# routes/purchase_api.py:586-599
is_proyek = bool(line.cost_center or b.cost_center)
is_jasa = (item_data.get('jenis') == 'JASA')

if is_proyek or is_jasa:
    coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='HPP')
else:
    coa_target = resolve_inventory_item_coa(c, item_data['category_kode'], target='PERSEDIAAN')

line.coa_kode = coa_target
```
Dan pada [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py) baris 790–815:
```python
# core/inventory_valuation.py:790-815
if not cc_val:
    # Pembelian umum (Non-Proyek): Masuk ke stok fisik gudang
    movement_kode = generate_number("MOV", branch_id)
    c.execute("""
        INSERT INTO inv_movements (
            movement_kode, movement_date, movement_type, status, ...
        ) VALUES (:mk, :md, 'IN', 'POSTED', ...)
    """, {...})
    ...
    upsert_stock_balance(c, branch_id, line.item_kode, line.qty, total_nilai_sen)
```
Tidak ada satupun pemanggilan konfigurasi `inv_enabled` dari tabel `settings` di kedua fungsi ini.

---

### 5.4 Bukti Penegakan RBAC Backend vs UI & Dead Schema
Pada [core/auth.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py) baris 233–250:
```python
# core/auth.py:233-250
def require_module(module_key: str):
    async def dependency(request: Request, user: dict = Depends(get_current_user)):
        # BYPASS OTORISASI UNTUK SELURUH PERMINTAAN BACA (GET)
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return user
        
        # HANYA METODE MUTASI YANG DIUJI IZIN MODULNYA
        if not is_module_active(module_key):
            raise HTTPException(403, f"Modul '{module_key}' sedang dinonaktifkan.")
        
        if user.get("role") in ("admin", "owner"):
            return user
        
        # Validasi izin staf via user_permissions
        action_map = {"POST": "can_create", "PUT": "can_edit", "DELETE": "can_delete", "PATCH": "can_edit"}
        required_perm = action_map.get(request.method)
        if not check_user_permission(user["user_id"], module_key, required_perm):
            raise HTTPException(403, f"Akses ditolak: Tidak memiliki hak {required_perm} pada modul {module_key}.")
        return user
    return dependency
```
**Fakta Empiris:**  
1. Modul aktif dan hak staf diuji pada aksi `POST/PUT/DELETE`.  
2. Permintaan baca (`GET`) pada API endpoints terbuka bagi semua level akun yang memiliki token login yang sah.  
3. Otorisasi aksi khusus (`require_permission`) di [core/auth.py:185-231](file:///c:/Users/athia/Documents/00CEPLOK%201/core/auth.py#L185-L231) membaca string dari `settings` (`permission_<action_key>`), sehingga tabel fisik `action_registry` dan `permission_actions` adalah **100% DEAD SCHEMA**.

---

## 6. KESIMPULAN AKHIR AUDIT SESI 1–6 & REKOMENDASI ROADMAP

Dengan diselesaikannya Sesi 6 ini, seluruh arsitektur ERP `RC29-v9 / DBV-87` pada basis data `coffee - REMBRANDT.db` telah diaudit secara komprehensif dari hulu ke hilir.

### Rangkuman Temuan 6 Sesi:
* **Sesi 1 (PUR):** Pembelian barang non-proyek tetap mendebit persediaan walau `inv_enabled = 0`. Modul PO bersifat opsional.
* **Sesi 2 (SAL):** Pengakuan piutang komersial dan termin kontraktor terpisah bersih. Mekanisme termin proyek menggunakan tabel `kwitansi` dengan akun retensi `1130015` yang tepat.
* **Sesi 3 (PAY & KAS):** Modul penggajian dan kasbon patuh pada asas fungibility saldo mengambang (*floating balance*). Tidak ada *hard delete* fisik.
* **Sesi 4 (BNK & KAS):** Rekonsiliasi bank 2-arah bekerja menggunakan pencocokan mutasi. Multi-brankas kas fisik aman.
* **Sesi 5 (INV):** Inventori nonaktif di UI tetapi aktif di backend GL. Valuasi FIFO/Moving Average membutuhkan penyelarasan.
* **Sesi 6 (FIN, AST, TAX, SYS):** GL, Neraca, Laba Rugi, dan Tutup Buku Tahunan 100% disiplin patuh PSAK Entitas Perseorangan (`PRIBADI`). Aset tetap utuh dari UI ke GL. Penyetoran PPh Final UMKM terputus dari modul `tax_settlement`. RBAC memiliki celah baca terbuka pada endpoint `GET` dan memiliki *dead schema* pada `permission_actions`.

### Roadmap Rekomendasi Teknis (Menuju Rilis DBV-88):
1. **Penyelarasan `inv_enabled` pada Backend PUR:**
   Tambahkan injeksi kondisi pada `routes/purchase_api.py` agar jika `inv_enabled = 0`, akun target pembelian FISIK non-proyek dialihkan langsung ke akun HPP/Beban Bahan (`5100010` / `6100010`) dan tidak memicu pembuatan mutasi stok di `inventory_valuation.py`.
2. **Ekspansi Modul `tax_settlement` untuk PPh Final UMKM:**
   Perluas `get_settlement_preview` di `core/tax_settlement_service.py` untuk membaca saldo kredit akun `2230016` (Utang PPh Final UMKM) agar wajib pajak UMKM dapat menyetorkan kewajiban pajak 0,5% secara langsung melalui antarmuka Rekap Pajak.
3. **Pengetatan Otorisasi Endpoint Baca (`GET`):**
   Terapkan middleware pemeriksaan izin baca (minimal `can_view`) pada endpoint sensitif (Laporan Keuangan, Gaji Karyawan, Saldo Rekening Bank) untuk mencegah kebocoran data (*data leakage*) internal antar pengguna level staf.
4. **Pembersihan Dead Schema SYS:**
   Jadwalkan deprecation atas tabel `action_registry` dan `permission_actions` pada cetak biru DDL `migrations/runner.py` berikutnya demi menjaga asas *Single Foundation* yang ramping dan bebas tabel hantu.
