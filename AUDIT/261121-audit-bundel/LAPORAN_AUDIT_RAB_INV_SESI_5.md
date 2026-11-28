# LAPORAN AUDIT READ-ONLY JALUR B — SESI 5
## DOMAIN RENCANA ANGGARAN BIAYA (RAB) & INVENTORI (INV)

**Tanggal Audit:** 2026-11-18  
**Auditor:** Antigravity AI — Mode Review (100% Read-Only)  
**Lingkup Audit:** 23 Tabel Fisik DDL (`runner.py`) mencakup Domain RAB (13 Tabel) dan Domain INV (10 Tabel).  
**Konteks Entitas Production:**
- `entity_legal_type`: `PRIBADI`
- `status_pkp`: `0` (NON-PKP)
- `inv_enabled`: `0` (Modul Inventori Dinonaktifkan di Pengaturan Sistem)
- `akun_beban_selisih_persediaan`: `6670024` (Selisih Persediaan)
- `inv_coa_persediaan`: `1140010` (Persediaan Material Workshop)
- `inv_coa_hpp`: `5510010` (Beban Pokok Pendapatan Material)

---

## 1. PEMETAAN ALUR DATA & SIKLUS HIDUP TRANSAKSI (END-TO-END)

```
========================================================================================================
ALUR KERJA AKTUAL DOMAIN RAB (ANGGARAN) VS BIAYA RIIL OPERASIONAL
========================================================================================================

+------------------------------------------------------------------------------------------------------+
| 1. MASTER TEMPLATE AHS (READ-ONLY CATALOG)                                                           |
|    rab_satuan  -->  rab_fase_master  -->  rab_kelompok_master  -->  rab_ahs_master  -->  rab_ahs_komponen|
+------------------------------------------------------------------------------------------------------+
                                                  | (Disalin ke Project)
                                                  v
+------------------------------------------------------------------------------------------------------+
| 2. STRUKTUR HIERARKI PROYEK RAB (ESTIMASI ANGGARAN)                                                  |
|    rab_project (Header Proyek: estimasi_durasi_hari, markup_default)                                |
|        |                                                                                             |
|        +--> rab_version (DRAFT -> APPROVED; Total Pagu = total_rab [sen])                           |
|                 |                                                                                    |
|                 +--> rab_fase (Fase 1..n)                                                            |
|                          |                                                                           |
|                          +--> rab_kelompok (Pekerjaan Tanah, Struktur, Finishing, dll.)              |
|                                   |                                                                  |
|                                   +--> rab_item (Volume, Satuan, Total AHS)                          |
|                                            |                                                         |
|                                            +--> rab_komponen (UPAH, MATERIAL, ALAT, SUBKONT)         |
|                                                                                                      |
|    [!] SIKLUS GL: 100% ZERO GL IMPACT (Tidak ada pembuatan jurnal debit/kredit saat Save / Approve). |
+------------------------------------------------------------------------------------------------------+
                                                  |
                                                  | [KONTRAK PUTUS / BLINDSPOT]
                                                  | Pagu total_rab TIDAK PERNAH diagregasikan
                                                  | terhadap realisasi aktual!
                                                  v
+------------------------------------------------------------------------------------------------------+
| 3. REALISASI BIAYA AKTUAL OPERASIONAL (GENERAL LEDGER & TRANSAKSI)                                  |
|                                                                                                      |
|    [A] Pembelian Material (purchase_invoice_lines):                                                  |
|        - Kolom `rab_komponen_kode` disimpan di DB tapi TIDAK PERNAH diagregasikan ke laporan proyek. |
|        - Penjurnalan: Beban Proyek / Persediaan vs Hutang Dagang (diikat via `cost_center`).         |
|                                                                                                      |
|    [B] Kas Kecil Proyek (petty_cash_lines):                                                          |
|        - `rab_komponen_kode` DIHARDCODE `None` di backend (`routes/petty_cash_api.py`).               |
|        - Penjurnalan: Beban Operasional vs Kas Kecil (hanya diikat via `cost_center`).               |
|                                                                                                      |
|    [C] Upah Kerja (payroll_transaksi / upah_header):                                                 |
|        - Diikat ke `cost_center`, tidak memiliki breakdown ke `rab_komponen_kode`.                   |
|                                                                                                      |
|    [D] Laporan Eksekutif Proyek (Project Profitability / Cash Absorption):                           |
|        - Realisasi dihitung murni dari: `journal_lines WHERE cost_center = ?`                        |
|        - Dibandingkan terhadap `cost_centers.nilai_kontrak` (Nilai Kontrak Klien / SPK),             |
|          BUKAN terhadap `rab_version.total_rab`!                                                     |
+------------------------------------------------------------------------------------------------------+


========================================================================================================
ALUR KERJA AKTUAL DOMAIN INVENTORI (INV) DENGAN KONDISI inv_enabled = 0
========================================================================================================

+------------------------------------------------------------------------------------------------------+
| PENGATURAN PRODUCTION: settings.inv_enabled = 0 (MODUL NONAKTIF)                                     |
+------------------------------------------------------------------------------------------------------+
                                                  |
               +----------------------------------+----------------------------------+
               |                                                                     |
               v                                                                     v
+----------------------------------------------+      +----------------------------------------------+
| A. MODUL PEMBELIAN (PURCHASE INVOICE)        |      | B. MODUL MUTASI & STOCKTAKE (INV DIRECT)     |
|    purchase_invoices (POSTED)                |      |    routes/inventory_api.py                   |
+----------------------------------------------+      +----------------------------------------------+
| - `routes/purchase_api.py` memeriksa:        |      | [!] TIDAK ADA GUARD PENGECEKAN `inv_enabled`!|
|   `if inv_enabled: create_movement()`        |      |                                              |
| - Karena `inv_enabled = 0`:                  |      | - Endpoint `/inv/movements` (POST) &         |
|   Mutasi fisik `inv_movements` & saldo       |      |   `/inv/stocktakes/{kode}/post` (POST)       |
|   `inv_stock_balances` TIDAK TERBENTUK.      |      |   tetap terbuka dan dapat dieksekusi bebas!  |
| - Pembelian barang non-jasa langsung dicatat |      |                                              |
|   sebagai Beban Operasional / HPP.           |      | - Jika Stocktake Defisit diposting:          |
|                                              |      |   Sistem TETAP MEMBENTUK JURNAL ke GL:       |
|                                              |      |   Debet : 6670024 (Selisih Persediaan)       |
|                                              |      |   Kredit: 1140010 (Persediaan Workshop)      |
|                                              |      |                                              |
| [Status: PATUH PADA PEMBELIAN]               |      | [Status: CACAT SISTEMIK / TIDAK PATUH]       |
+----------------------------------------------+      +----------------------------------------------+
```

---

## 2. TABEL 1: PENYIMPANGAN TERHADAP KONFIGURASI DB PRODUCTION

Tabel berikut memetakan perilaku aktual kode terhadap konfigurasi resmi database production (`inv_enabled = 0`, `status_pkp = 0`, `entity_legal_type = 'PRIBADI'`).

| No | Parameter DB Production | Nilai DB Production | Implementasi Kode Aktual | Lokasi Kode & Berkas | Status Paritas | Dampak Bisnis / Akuntansi |
|---|---|---|---|---|---|---|
| 1 | `settings.inv_enabled` | `0` (Modul Inventori Mati) | **Ketiadaan Guard Backend pada Endpoint Mutasi & Stocktake.** Endpoint `POST /inv/movements` dan `POST /inv/stocktakes/{kode}/post` sama sekali tidak memeriksa `settings.inv_enabled`. Hanya modul `purchase_api.py` yang memiliki guard `if inv_enabled:`. | [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L380-L400), [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L614-L640) | **PENYIMPANGAN KRITIS** | Saat modul inventori diatur nonaktif (`inv_enabled = 0`), pengguna atau API caller tetap dapat mengeksekusi mutasi stok dan stock opname. Ini memicu mutasi stok fisik hantu (*ghost movement*) dan posting jurnal penyesuaian persediaan ke GL tanpa kontrol manajemen. |
| 2 | `settings.inv_enabled` | `0` (Modul Inventori Mati) | **Ketiadaan Guard UI pada Halaman Inventori.** Halaman `InventoryMovementsPage.jsx` dan `InventoryStocktakePage.jsx` tidak memeriksa nilai `inv_enabled` dari setting backend. Form input tetap aktif jika route diakses langsung via URL (`/inventory/movements`, `/inventory/stocktakes`). Di sidebar, modul hanya disembunyikan jika `module_registry.is_active = 0` pada kode modul `M-146`. | [InventoryMovementsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryMovementsPage.jsx#L1-L50), [InventoryStocktakePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/InventoryStocktakePage.jsx#L1-L50) | **PENYIMPANGAN TINGGI** | Staf operasional dapat mengisi dan mengirim data mutasi/opname langsung melalui antarmuka browser meskipun konfigurasi perusahaan adalah jasa/non-inventori. |
| 3 | `settings.status_pkp` & `entity_legal_type` | `0` (NON-PKP) & `PRIBADI` | **Valuasi Rata-Rata Bergerak Menyerap PPN Masukan (Grossed-Up Inventory Valuation).** Pada fungsi `record_purchase_movement()`, perhitungan biaya perolehan persediaan memeriksa `is_pkp = settings.get("status_pkp", 0) == 1`. Karena bernilai `0`, pajak masukan vendor otomatis diserap ke nilai persediaan (`total_line = (nom_sen - diskon_sen) + absorb_sen`). | [inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L274-L310) | **SESUAI (PATUH)** | Perhitungan biaya perolehan material di inventori patuh pada PSAK 14 / perlakuan entitas Non-PKP (pajak masukan yang tidak dapat dikreditkan menjadi penambah harga perolehan persediaan). |
| 4 | `settings.akun_beban_selisih_persediaan` | `6670024` (Selisih Persediaan) | **Posting Selisih Opname Mengambil COA dari Pengaturan.** Pada fungsi `post_stocktake()`, selisih negatif (defisit) mendebet `akun_selisih` yang diambil dari `settings["akun_beban_selisih_persediaan"]` (default `6670024`), dan mengkredit akun persediaan kategori/setting. | [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L664-L675) | **SESUAI (SECARA TEKNIS AKUNTANSI)** | Sesuai dengan pemetaan COA production, namun terancam oleh Penyimpangan #1 (jurnal ini seharusnya tidak boleh tercipta saat `inv_enabled = 0`). |
| 5 | `settings.inv_coa_persediaan` | `1140010` (Persediaan Workshop) | **Auto-Resolve Akun Persediaan dari Kategori ke Pengaturan.** Fungsi `resolve_inventory_item_coa()` mengecek `inv_categories.coa_persediaan_kode`, jika kosong fallback ke `settings["inv_coa_persediaan"]`. | [settings.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L29-L38) | **SESUAI (PATUH)** | Resolusi hierarki COA berjalan deterministik dan konsisten. |

---

## 3. TABEL 2: TEMUAN BUG KODE, VOID PROTOCOL, & DEAD SCHEMA

Tabel berikut mendokumentasikan temuan audit kode secara rinci berdasarkan 5 kriteria pengujian.

| No | Kategori Temuan | Deskripsi Cacat Kode & Logika | Bukti Fisik Baris Kode (Verbatim Proof) | Dampak Bisnis, Akuntansi, & Integritas Data | Rekomendasi Solusi Teknis |
|---|---|---|---|---|---|
| 1 | **Kontrak Akuntansi / Pagu Realisasi** | **Pagu RAB Terisolasi Penuh dari Laporan Realisasi Proyek (Blindspot Pagu Anggaran).** Seluruh laporan profitabilitas proyek (`routes/project_profitability_api.py` dan `routes/executive_project_cash_api.py`) membandingkan realisasi beban (`journal_lines WHERE cost_center = ?`) terhadap `cost_centers.nilai_kontrak` (kontrak penjualan ke pemilik proyek). Pagu biaya internal `rab_version.total_rab` sama sekali tidak pernah ditarik atau dibandingkan. | [project_profitability_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L75-L105):<br>```python
# Realisasi ditarik murni dari GL vs Nilai Kontrak
c.execute("""
    SELECT cc.cost_center, cc.nama, cc.nilai_kontrak, ...
    FROM cost_centers cc
    LEFT JOIN (SELECT cost_center, SUM(debet - kredit) as beban ...
               FROM journal_lines WHERE coa_kode LIKE '5%' ... GROUP BY cost_center) jl
""")
``` | Manajemen proyek tidak dapat memantau *Cost Overrun* terhadap Rencana Anggaran Biaya (RAB). Pembuatan RAB menjadi dokumen estimasi administratif semata tanpa fungsi kontrol realisasi anggaran. | Hubungkan tabel `cost_centers` ke `rab_project.kode` atau buat view perbandingan 3 arah: `Nilai Kontrak Klien` (Revenue) vs `Pagu RAB Approved` (Budget) vs `Realisasi GL` (Actual Cost). |
| 2 | **Silent Drop / Data Loss** | **Silent Drop Field `rab_komponen_kode` pada Modul Kas Kecil (Petty Cash).** Kolom `petty_cash_lines.rab_komponen_kode` tersedia di skema DDL (`migrations/runner.py`), namun di backend `routes/petty_cash_api.py`, nilai field ini dihardcode `None`. Selain itu, model Pydantic `PettyCashLineModel` di `models.py` sama sekali tidak memiliki atribut `rab_komponen_kode`. | [petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1297-L1301):<br>```python
# rab_komponen_kode dihardcode None saat INSERT
None,  # rab_komponen_kode (baris 1297 & 1371)
```<br>[models.py](file:///c:/Users/athia/Documents/00CEPLOK%201/models.py#L1246-L1255):<br>```python
class PettyCashLineModel(BaseModel):
    coa_kode: str
    deskripsi: str
    nominal: int
    cost_center: Optional[str] = None
    # rab_komponen_kode TIDAK ADA DALAM MODEL PYDANTIC!
``` | Seluruh pengeluaran biaya proyek operasional lapangan yang dibayarkan melalui Kas Kecil kehilangan tautan ke rincian komponen RAB. | Tambahkan `rab_komponen_kode: Optional[str] = None` ke `PettyCashLineModel`, terima dari payload UI, dan simpan ke database alih-alih `None`. |
| 3 | **Silent Drop / Data Loss** | **Field `rab_komponen_kode` di Pembelian Menjadi Dead Write.** Pada `purchase_invoices`, input `rab_komponen_kode` diterima pada `purchase_invoice_lines` dan disimpan ke DB. Namun, tidak ada satupun query di backend yang membaca kembali atau mengagregasi nilai ini ke tabel komponen RAB maupun laporan proyek. | [purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L559-L565):<br>```python
line.rab_komponen_kode, # Disimpan ke DB
```<br>[repositories.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py#L1-L200):<br>Tidak ada query yang membaca `purchase_invoice_lines.rab_komponen_kode`. | Data yang diinput staf purchasing di form pembelian tersimpan di database tetapi menjadi *dark data* yang tidak memberikan manfaat operasional. | Buat query rekapitulasi realisasi per komponen RAB (`rab_komponen_kode`) menggabungkan `purchase_invoice_lines` dan `petty_cash_lines`. |
| 4 | **Dead Schema / Ghost Tables** | **Tabel `ahs_coa_mapping` dan `ahs_coa_mapping_lines` 100% Dead Schema.** Kedua tabel ini didefinisikan secara lengkap di DDL `migrations/runner.py` (L2043-L2070), namun sama sekali tidak ada router, endpoint API, model Pydantic, modul service, maupun komponen frontend yang menggunakannya. | [runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2043-L2070):<br>```sql
CREATE TABLE IF NOT EXISTS ahs_coa_mapping (...);
CREATE TABLE IF NOT EXISTS ahs_coa_mapping_lines (...);
```<br>Pencarian codebase: `0 references` di seluruh folder `rab/`, `routes/`, dan `frontend-v2/`. | Menggelembungkan skema database, menimbulkan kebingungan arsitektur, dan menjadi beban pemeliharaan skema masa depan. | Masukkan kedua tabel ini ke dalam agenda deprecation / pembersihan skema DDL versi berikutnya. |
| 5 | **UI Stub / Incomplete Feature** | **Hierarki Rincian RAB (`rab_fase`, `rab_kelompok`, `rab_item`, `rab_komponen`) Berstatus "Ghost Hierarchy" di Frontend.** Frontend `frontend-v2/src/pages/RabPage.jsx` hanya memiliki antarmuka untuk membuat Header Proyek (`rab_project`) dan Versi (`rab_version`). Tabel rincian pekerjaan dan AHS di bawah versi sama sekali belum memiliki UI (hanya berupa stub). Modul dicatat di `module-registry.json` dengan keterangan: *"Halaman RAB (Work in progress / Stub mode)"*. | [module-registry.json](file:///c:/Users/athia/Documents/00CEPLOK%201/config/module-registry.json#L77-L80):<br>```json
"notes": "Halaman RAB (Work in progress / Stub mode). Header RAB berjalan."
```<br>[RabPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RabPage.jsx#L150-L220):<br>UI hanya merender modal pembuatan proyek dan versi, tanpa ada tabel rincian item AHS. | Pengguna operasional tidak dapat menyusun rincian anggaran biaya pekerjaan sipil/proyek via antarmuka web, sehingga nilai `total_rab` pada `rab_version` hanya bisa bernilai 0 atau diedit via backend langsung. | Kembangkan antarmuka hierarki tree-view di `RabPage.jsx` untuk mengelola fase, kelompok pekerjaan, item, dan komponen AHS. |
| 6 | **Silent Drop UI** | **Form Modal Tambah Proyek RAB Mengabaikan Parameter Proyek Sipil.** DDL `rab_project` memiliki kolom `jumlah_lantai`, `luas_bangunan`, `luas_tanah`. Namun pada modal input `RabPage.jsx`, ketiga kolom ini tidak disediakan kolom isiannya, dan payload JSON ke endpoint `POST /rab/projects` selalu mengirim nilai `0` atau default DDL. | [RabPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RabPage.jsx#L340-L375):<br>Hanya ada input `kode`, `nama`, `kategori`, `lokasi`, `klien_nama`, `klien_kontak`, `estimasi_durasi_hari`, `markup_default`. Input luas tanah/bangunan dan lantai ditiadakan. | Informasi profil fisik konstruksi bangunan proyek tidak dapat disimpan staf operasional dari antarmuka pengguna. | Tambahkan field input untuk `jumlah_lantai`, `luas_bangunan`, dan `luas_tanah` pada modal form di `RabPage.jsx`. |
| 7 | **Silent Drop / Incomplete Insert** | **Silent Drop Field `rab_komponen_kode` pada Mutasi Stok (`inv_movement_lines`).** Kolom `rab_komponen_kode` tersedia di DDL `inv_movement_lines` (L2242), namun skema Pydantic `MovementLineInput` dan query INSERT di `routes/inventory_api.py` mengabaikan field ini. | [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L380-L400):<br>```python
c.execute("""
    INSERT INTO inv_movement_lines (line_id, movement_kode, item_kode,
        qty, unit_cost, total_cost, location_kode, note)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
""", ...)
# rab_komponen_kode TIDAK DISERTAKAN DALAM QUERY INSERT!
``` | Jika mutasi keluar barang dialokasikan untuk pekerjaan RAB tertentu, keterkaitannya terputus di tingkat database. | Sertakan `rab_komponen_kode` pada Pydantic model dan query INSERT `inv_movement_lines`. |
| 8 | **Silent Drop / Incomplete Insert** | **Nilai `location_kode` pada Baris Stocktake (`inv_stocktake_lines`) Tidak Pernah Disimpan.** Tabel `inv_stocktake_lines` memiliki kolom `location_kode` di DDL, namun saat `create_stocktake()` maupun `update_stocktake()` di `routes/inventory_api.py`, query INSERT baris hanya menyimpan 7 kolom tanpa menyertakan `location_kode` (bernilai `NULL` secara permanen). | [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L552-L557):<br>```python
c.execute("""
    INSERT INTO inv_stocktake_lines (
        line_id, stocktake_kode, item_kode, qty_system,
        qty_actual, unit_cost, note
    ) VALUES (?, ?, ?, ?, ?, ?, ?)
""", ...)
# location_kode DILEWATKAN SEHINGGA BERISI NULL!
``` | Informasi lokasi gudang per item baris opname hilang, sehingga riwayat audit fisik kehilangan jejak lokasi penyimpanan saat stocktake multi-lokasi. | Masukkan `line.location_kode or payload.location_kode` ke dalam query INSERT `inv_stocktake_lines`. |
| 9 | **Inkonsistensi Identifier (_kode vs _id)** | **Pelanggaran Identifier Standard pada Master Gudang (`inv_locations`).** Endpoint update dan delete gudang di `routes/inventory_api.py` menggunakan integer `id` (`PUT /locations/{id}`, `DELETE /locations/{id}`), padahal seluruh relasi operasional dan pelaporan transaksi menggunakan `location_kode` (TEXT). | [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L187-L210):<br>```python
@router.put("/locations/{id}")
def update_location(id: int, payload: LocationInput, ...):
    c.execute("UPDATE inv_locations SET ... WHERE id = ?", (..., id))

@router.delete("/locations/{id}")
def delete_location(id: int, ...):
    c.execute("DELETE FROM inv_locations WHERE id = ?", (id,))
``` | Melanggar Ketetapan Fondasi ERP #6. Jika frontend menggunakan `location_kode` sebagai key navigasi, aksi update/delete gagal atau memerlukan lookup ekstra. Master gudang berisiko dihapus fisik padahal kodenya terikat pada mutasi historis. | Ubah endpoint menjadi `/locations/{location_kode}` dan berikan proteksi integritas referensial (tolak hapus jika sudah ada mutasi terikat). |
| 10 | **Protokol Void / Integritas Transaksi** | **Penghapusan Fisik `DELETE FROM` pada Versi RAB Draft Tanpa Jejak Audit.** Pada `rab/repositories.py`, versi RAB berstatus `DRAFT` dihapus secara fisik menggunakan `DELETE FROM rab_version` beserta seluruh baris hierarkinya via relasi ON DELETE CASCADE. | [repositories.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py#L150-L165):<br>```python
c.execute("DELETE FROM rab_version WHERE kode = ?", (version_kode,))
``` | Sesuai dengan aturan bahwa dokumen DRAFT bebas diedit/dihapus (Zero GL Impact), namun penghapusan fisik menghilangkan jejak histori drafting estimasi arsitektur. | Pertahankan aturan DRAFT bebas hapus, namun pertimbangkan soft-delete / status `CANCELLED` untuk retensi histori estimasi biaya. |
| 11 | **Kepatuhan Protokol Void (Haram DELETE)** | **Integritas Void Mutasi & Stocktake POSTED Berjalan Patuh (Non-Destructive).** Pada `inv_movements` dan `inv_stocktakes`, fungsi void tidak pernah menjalankan `DELETE FROM` fisik. Status diubah menjadi `'VOID'`, saldo fisik dan valuasi rata-rata bergerak dibalikkan (`reverse_movement_value`), dan jurnal GL dibatalkan melalui fungsi `void_journal()` dengan jejak audit utuh. | [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L460-L490), [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L710-L750) | **SESUAI (PATUH 100%)** | Menjaga prinsip kekekalan data transaksi finansial dan keterlacakan jejak audit (*audit trail*). | Pertahankan mekanisme non-destructive void ini. |

---

## 4. AUDIT 23 TABEL FISIK (DOMAIN RAB & INV)

Berikut adalah status aktif, relasi, dan klasifikasi seluruh 23 tabel fisik DDL dari `migrations/runner.py`:

| No | Nama Tabel Fisik | Domain | Status Operasional | Relasi Parent / Referensi | Keterangan & Kondisi Lapangan |
|---|---|---|---|---|---|
| 1 | `rab_satuan` | RAB | **AKTIF** | Master Data (Standalone) | Master satuan unit pengukuran (m, m2, m3, kg, bh, dll.). |
| 2 | `rab_fase_master` | RAB | **AKTIF** | Master Data (Standalone) | Katalog master tahapan/fase pekerjaan konstruksi. |
| 3 | `rab_kelompok_master` | RAB | **AKTIF** | `rab_fase_master.kode` | Master kelompok pekerjaan (Sub-fase). |
| 4 | `rab_ahs_master` | RAB | **AKTIF** | `rab_kelompok_master.kode` | Katalog template Analisis Harga Satuan (AHS). |
| 5 | `rab_ahs_komponen` | RAB | **AKTIF** | `rab_ahs_master.kode` | Rincian komponen biaya AHS (Upah, Material, Alat, Subkon). |
| 6 | `rab_project` | RAB | **AKTIF (Header UI)** | Master Data (Standalone) | Header proyek RAB (Kategori, Lokasi, Klien, Markup Default). |
| 7 | `rab_version` | RAB | **AKTIF (Header UI)** | `rab_project.kode` | Versi anggaran (`DRAFT`, `APPROVED`). Total pagu disimpan di `total_rab` [sen]. |
| 8 | `rab_fase` | RAB | **GHOST HIERARCHY (Backend Only)** | `rab_version.kode` | Fase spesifik dalam proyek. CRUD backend aktif, UI frontend belum ada. |
| 9 | `rab_kelompok` | RAB | **GHOST HIERARCHY (Backend Only)** | `rab_fase.kode` | Kelompok pekerjaan dalam proyek. CRUD backend aktif, UI frontend belum ada. |
| 10 | `rab_item` | RAB | **GHOST HIERARCHY (Backend Only)** | `rab_kelompok.kode` | Item pekerjaan proyek beserta volume & satuan. CRUD backend aktif, UI frontend belum ada. |
| 11 | `rab_komponen` | RAB | **GHOST HIERARCHY (Backend Only)** | `rab_item.kode` | Rincian komponen biaya proyek. CRUD backend aktif, UI frontend belum ada. |
| 12 | `ahs_coa_mapping` | RAB | **100% DEAD SCHEMA** | - | Tabel pemetaan AHS ke akun GL. Tidak pernah dipakai di kode aplikasi. |
| 13 | `ahs_coa_mapping_lines` | RAB | **100% DEAD SCHEMA** | `ahs_coa_mapping.kode` | Rincian pemetaan AHS ke baris COA. Tidak pernah dipakai di kode aplikasi. |
| 14 | `inv_categories` | INV | **AKTIF** | Master Data (Standalone) | Kategori barang, pemetaan default COA persediaan & HPP. |
| 15 | `inv_locations` | INV | **AKTIF** | Master Data (Standalone) | Lokasi gudang (Master fisik). Masih terdapat bug ID integer pada update/delete. |
| 16 | `inv_items` | INV | **AKTIF** | `inv_categories.kode` | Master barang persediaan/material (jenis FISIK vs JASA). |
| 17 | `inv_lots` | INV | **AKTIF (Skema Terpasang)** | `inv_items.kode` | Penelusuran lot / batch persediaan (opsional). |
| 18 | `inv_movements` | INV | **AKTIF TAPI BYPASSED** | Transaksi Mutasi | Header pergerakan fisik gudang (IN, OUT, ADJ). Terbuka saat `inv_enabled=0`. |
| 19 | `inv_movement_lines` | INV | **AKTIF TAPI BYPASSED** | `inv_movements.movement_kode` | Baris rincian mutasi. Kolom `rab_komponen_kode` mengalami silent drop. |
| 20 | `inv_stock_balances` | INV | **AKTIF TAPI TIDAK TERISI** | `inv_items.kode` + `inv_locations.kode` | Saldo kuantitas fisik persediaan per gudang. |
| 21 | `inv_valuation_balances` | INV | **AKTIF TAPI TIDAK TERISI** | `inv_items.kode` | Saldo nilai dan kuantitas rata-rata bergerak (Moving Average) dalam sen. |
| 22 | `inv_stocktakes` | INV | **AKTIF TAPI BYPASSED** | Transaksi Opname | Header stock opname fisik. Terbuka dan dapat memposting GL saat `inv_enabled=0`. |
| 23 | `inv_stocktake_lines` | INV | **AKTIF TAPI BYPASSED** | `inv_stocktakes.stocktake_kode` | Baris hasil hitung fisik opname. Kolom `location_kode` mengalami silent drop. |

---

## 5. KESIMPULAN & REKOMENDASI AUDIT SESI 5

1. **Integritas Batas Akuntansi RAB (Zero GL Impact):**  
   Prinsip akuntansi RAB terpenuhi dengan baik: pembuatan, penyesuaian, dan persetujuan versi RAB berstatus **100% Zero GL Impact** (bebas dari penciptaan jurnal semu). Namun, terdapat jurang arsitektural (*budgetary blindspot*) di mana pagu biaya `rab_version.total_rab` tidak pernah dibandingkan terhadap realisasi aktual GL pada laporan proyek manapun.
2. **Kepatuhan Status Production `inv_enabled = 0`:**  
   Modul inventori **tidak memiliki guardrail ketat** pada lapisan endpoint direct API (`routes/inventory_api.py`) maupun antarmuka pengguna (`frontend-v2/`). Meskipun modul pembelian (`purchase_api.py`) patuh membypass pencatatan persediaan fisik, celah pada endpoint mutasi dan stocktake memungkinkan staf atau sistem luar memicu mutasi stok dan posting jurnal selisih persediaan ke Buku Besar.
3. **Presisi Moneter & Valuasi Rata-Rata Bergerak:**  
   Mesin valuasi persediaan di `core/inventory_valuation.py` terbukti sangat disiplin: 100% menggunakan integer sen, zero floating-point, dan patuh terhadap rezim perpajakan `status_pkp = 0` (PPN Masukan diserap utuh ke dalam harga perolehan persediaan sesuai kaidah PSAK 14).
4. **Kebersihan Skema & Antarmuka Pengguna:**  
   Dua tabel (`ahs_coa_mapping` dan `ahs_coa_mapping_lines`) terkonfirmasi sebagai **100% Dead Schema** yang tidak terpakai sama sekali. Sementara itu, 4 tabel hierarki penyusun AHS proyek (`rab_fase`, `rab_kelompok`, `rab_item`, `rab_komponen`) berstatus **Ghost Hierarchy** karena hanya aktif di tingkat backend tanpa tersedianya antarmuka input pada frontend React V2.
