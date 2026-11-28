# RINGKASAN OBSERVASI TAHAP 1 (STRICT READ-ONLY) — SUB-WAVE UI-2C

**Target:** Pintu input `vendor_kode` pada `KasKeluarPage.jsx` dan `JournalPage.jsx` agar Setoran DP Vendor (`DR akun_um_vendor` / `CR Kas atau Bank`) dapat dicatat dari UI, lolos validasi subledger `V-04`, dan terbaca oleh `POTONG_DP` (`PurchasePaymentsPage.jsx`).  
**Mode:** STRICT READ-ONLY (0 byte mutasi kode produksi, konfigurasi, berkas tes, maupun database produksi).

---

## 1. Indeks Berkas Observasi & Klaim yang Dibuktikan

| Berkas | Klaim Utama yang Dibuktikan |
|---|---|
| [00_ringkasan_observasi_ui_2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2c/00_ringkasan_observasi_ui_2c.md) | Indeks bukti, Gerbang Keselamatan Awal & Akhir (SHA-256 DB & `git status`), Tabel Status `FROZEN`/`IsReadOnly`, Matriks Temuan Area A–F (termasuk Status Hard Stop), Analisis Blast Radius, dan Opsi Keputusan Tahap 2. |
| [01_lampiran_backend_rbac_ui_2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2c/01_lampiran_backend_rbac_ui_2c.md) | Kutipan verbatim DDL `coa`/`vendors`/`journal_header`/`journal_lines`, `TrxBody`/`JLine`, `POST /api/transactions`, `POST /api/journal`, `core/journal_service.py`, `check_subledger` (V-04), `_get_vendor_dp_balance_sen`, `POTONG_DP`, `GET /api/vendors`, `GET /api/settings`, `GET /api/coa`, serta matriks RBAC (`routes/__init__.py`, `main.py`, `core/auth.py`). |
| [02_lampiran_frontend_ui_2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2c/02_lampiran_frontend_ui_2c.md) | Output mentah utuh `Select-String` pada `frontend-v2/src`, kutipan verbatim `KasKeluarPage.jsx`, `JournalPage.jsx`, `CoaSelect.jsx`, klien API (`journal.js`, `cash.js`, `partner.js`, `settings.js`, `coa.js`, `purchase.js`), `menuModules.js`, dan jalur `POTONG_DP` di `PurchasePaymentsPage.jsx`. |

---

## 2. Gerbang Keselamatan Awal & Akhir (LANGKAH 1.1 & 6.3)

### Baseline & Verifikasi Hash Database Produksi (`dbx\coffee - REMBRANDT.db`)
- **Baseline Wajib:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Hash Awal (Langkah 1.1):**
  ```text
  Algorithm : SHA256
  Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
  Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
  ```
- **Hash Akhir (Langkah 6.3):**
  ```text
  Algorithm : SHA256
  Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
  Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
  ```
- **Status Hash:** **IDENTIK** (0 byte perubahan pada database produksi).

### Status Git (`git status --short`)
Satu-satunya entri baru dari sesi observasi ini adalah direktori laporan `?? audit_reports/observasi_ui_2c/` (entri `M`/`??` lain merupakan state pra-observasi):
```text
 M TEMPLATES/slip_klip_nota_a5.html
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/enums.js
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SlipKlipPreviewModal.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M routes/__init__.py
 M routes/purchase_api.py
 M routes/report_pdf_api.py
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? audit_reports/observasi_ui_2b/
?? audit_reports/observasi_ui_2c/
?? database.sqlite
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? frontend-v2/src/pages/RabRealizationReportPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

---

## 3. Tabel Status `FROZEN` & `IsReadOnly` (LANGKAH 1.2)

Sumber: `00_SYSTEMATRIBUT\frozen_list.txt` dan `Get-Item` OS attribute.

| Berkas | Status `frozen_list.txt` (Baris Eksak) | Header Internal | `IsReadOnly` (OS) | `Length` (bytes) | `LastWriteTime` | Status |
|---|---|---|---|---|---|---|
| `migrations\runner.py` | Terdaftar (L7) | — | `True` | — | — | **FROZEN** |
| `core\models.py` | Terdaftar (L74) | `[FULL FROZEN FILE]` (L1) | `False` | — | — | **FROZEN** |
| `routes\transactions_api.py` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `routes\journal_api.py` | Terdaftar (L75) | `[FULL FROZEN FILE]` (L3) | `False` | — | — | **FROZEN** |
| `core\journal_service.py` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `validation_engine\rules.py` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `routes\purchase_api.py` | Terdaftar (L40) | `[FULL FROZEN FILE]` (L1), `[FROZEN SECTION]` (L1544) | `False` | — | — | **FROZEN** |
| `routes\partner_api.py` | Terdaftar (L18) | `[FULL FROZEN FILE]` (L3) | `False` | — | — | **FROZEN** |
| `routes\settings_api.py` | Terdaftar (L79) | `[FROZEN SECTION]` (L644) | `False` | — | — | **FROZEN** |
| `routes\coa_api.py` | Terdaftar (L32) | `[FULL FROZEN FILE]` (L3) | `False` | — | — | **FROZEN** |
| `routes\__init__.py` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `main.py` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\pages\KasKeluarPage.jsx` | Terdaftar (L53) | `// [FULL FROZEN FILE]` (L4) | `False` | — | — | **FROZEN** |
| `frontend-v2\src\pages\JournalPage.jsx` | Terdaftar (L83) | — | `False` | — | — | **FROZEN** |
| `frontend-v2\src\components\CoaSelect.jsx` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\api\journal.js` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\api\cash.js` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\api\partner.js` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\api\settings.js` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\api\coa.js` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\api\purchase.js` | Terdaftar (L64) | `// [FULL FROZEN FILE]` (L1) | `False` | — | — | **FROZEN** |
| `frontend-v2\src\pages\PurchasePaymentsPage.jsx` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |
| `frontend-v2\src\data\menuModules.js` | Tidak terdaftar | — | `False` | — | — | **TERBUKA** |

*(Catatan: nilai `Length` dan `LastWriteTime` tidak tercetak di tabel terminal `Format-Table -AutoSize` karena lebar kolom `FullName`; yang terverifikasi langsung di output `Get-Item` adalah `Name`, `FullName`, dan `IsReadOnly`.)*

---

## 4. Matriks Temuan Terverifikasi (Area A–F)

### Area A — Kontrak Backend, V-04, & Hilir `_get_vendor_dp_balance_sen`
1. **Penerusan `vendor_kode` (`core\models.py`, `routes\transactions_api.py`, `routes\journal_api.py`, `core\journal_service.py`):**
   - `TrxBody` (`core/models.py` L177) dan `JLine` (`core/models.py` L153) sudah memiliki `vendor_kode: Optional[str] = None` beserta validator `empty_str_to_none`.
   - `POST /api/transactions` (`routes/transactions_api.py` L353, L366) dan `POST /api/journal` (`routes/journal_api.py` L138, L151) meneruskan `vendor_kode` baik di header maupun per baris ke `JournalPayload`/`JournalLine`. Kedua halaman FE (`KasKeluarPage.jsx` via `createCashTransaction` di `api/cash.js` L32 dan `JournalPage.jsx` via `createJournal` di `api/journal.js` L14) memanggil `POST /api/transactions`.
   - `core/journal_service.py` `_insert()` L662 menulis `vk = l.vendor_kode or payload.vendor_kode or None` ke `journal_lines.vendor_kode` (L666–671).
   - **Penting — Tanpa Fallback Header pada Validasi V-04:** `check_subledger` (`validation_engine/rules.py` L135) memeriksa `if req == 'vendor' and not line.vendor_kode:` sebelum `_insert()` berjalan. Mengisi `header.vendor_kode` saja tanpa mengisi `lines[i].vendor_kode` akan ditolak V-04. Jadi FE wajib mengirim `vendor_kode` di level baris (`lines[i].vendor_kode`).
2. **Penanganan `ref_bank_index` / `bank_statements`:**
   - `TrxBody` (`core/models.py` L171–189) tidak memiliki field `ref_bank_index`. `POST /api/transactions` dan `core/journal_service.py` tidak membuat/mengklaim baris `bank_statements`. Satu-satunya relasi `bank_statements` di `journal_service.py` adalah guard `void_journal` (L113–119) yang menolak void jurnal jika `bank_statements.ref_kode = no_dokumen AND status = 'POSTED'`.
3. **Validasi Vendor Aktif & Isolasi `branch_id`:**
   - `_check_zombie_entities` (`core/journal_service.py` L307, L321–325) memblokir `vendors.is_active = 0` dengan HTTP 400 (`Zombie Entity`).
   - DDL `journal_lines.vendor_kode REFERENCES vendors(kode) ON DELETE RESTRICT` (`migrations/runner.py` L594) menolak kode vendor fiktif.
   - `journal_header.branch_id` dan `journal_lines.branch_id` diisi otomatis dari `get_current_branch_id(c)` (`core/journal_service.py` L613, L622, L670).
4. **Peta Kunci `settings` di `check_subledger` V-04 (`validation_engine/rules.py` L85–138):**
   - Wajib **Vendor** (`req = 'vendor'`): `akun_um_vendor` (L127) dan `akun_hutang` (L131) — keduanya dicek via `_is_same_or_descendant(kode, ...)` (traversal `parent_id` di tabel `coa`).
   - Kunci lain di fungsi yang sama (konteks/peta risiko): `akun_uang_muka_customer` (L128 → `customer`), `akun_piutang` (L130 → `customer`), dan `akun_kas_kecil` (L129 → `person`: `employee_kode` XOR `worker_kode`).
5. **TEMUAN SINKRONISASI (V-04 vs `_get_vendor_dp_balance_sen`) — STATUS HARD STOP #2:**
   - `check_subledger` V-04 (`validation_engine/rules.py` L127) menerima akun `settings.akun_um_vendor` **DAN seluruh akun turunannya** (`_is_same_or_descendant`).
   - Sebaliknya, `_get_vendor_dp_balance_sen` (`routes/purchase_api.py` L1545–1567) hanya menghitung **`WHERE jl.coa_kode = ?`** (`akun_um`, *exact match* tanpa traversal keturunan), dengan filter `jl.vendor_kode=?`, `jl.branch_id=?`, `jh.branch_id=?`, `jh.is_void=0`, `COALESCE(jh.reversal_of_kode,'')=''`, dan opsional `jh.tanggal <= as_of_date`.
   - Meskipun saat konfigurasi di `PUT /api/settings` (`routes/settings_api.py` L586), `akun_um_vendor` divalidasi dengan `assert_leaf_coa` (sehingga pada kondisi normal `akun_um_vendor` adalah leaf dan tidak memiliki turunan aktif), ketidaksinkronan logika kode antara V-04 (`same_or_descendant`) dan `_get_vendor_dp_balance_sen` (exact `jl.coa_kode = akun_um`) **nyata ada di kode aktif** dan perlu dicatat sebagai kondisi Hard Stop #2 / batasan desain: jika terdapat sub-akun di bawah `akun_um_vendor`, jurnal akan lolos V-04 tetapi **tidak terbaca** oleh `POTONG_DP`.
6. **Respons Detail `GET /api/transactions` & `GET /api/transactions/{kode}` (`routes/transactions_api.py` L187–194, L218–227):**
   - Keduanya memakai `SELECT jl.*, coa.nama AS coa_nama FROM journal_lines jl JOIN coa ...` sehingga **`vendor_kode` sudah dikembalikan**, tetapi **`vendor_nama` belum di-join dari tabel `vendors`**.

---

### Area B — Audit RBAC & Kontrak Endpoint Pendukung
1. **`GET /api/vendors` (`routes/partner_api.py` L206–229, `routes/__init__.py` L95 & L401–405):**
   - `partner_router` terdaftar dengan `require_module("admin")` (hanya memblokir metode tulis `POST/PUT/DELETE/PATCH`, lihat `core/auth.py` L259).
   - Pada `_apply_t06_get_guards()` (`routes/__init__.py` L401–405), `/api/vendors` **eksplisit berada di `exclude_paths`**.
   - **Kesimpulan:** User modul `journal_entry` atau `journal` **TIDAK** terkena `403 Forbidden` pada `GET /api/vendors`. Endpoint menerima `q`, `include_inactive` (default `False` → `AND is_active=1`), `limit` (default `500`, max `2000`), `offset`, dan mengembalikan **array JSON langsung**.
2. **`GET /api/settings` (`routes/settings_api.py` L164–197, `routes/__init__.py` L71) — TEMUAN KRITIS DATA-BLIND:**
   - `GET /api/settings` tidak mengembalikan `403 Forbidden`, **tetapi memfilter respons** berdasarkan izin `settings.can_view` / role `owner`/`admin`.
   - Untuk user yang **hanya** memiliki izin `journal_entry` atau `journal` (tanpa `settings.can_view`), `is_privileged` bernilai `False` (`routes/settings_api.py` L179–185), sehingga handler hanya mengembalikan `_PUBLIC_OPERATIONAL_SETTINGS_KEYS` (L165–170).
   - **Akibatnya, `akun_um_vendor` dan `akun_hutang` TIDAK dikembalikan oleh `GET /api/settings` bagi user non-`settings`!** Jika FE mendeteksi akun wajib vendor dengan memanggil `GET /api/settings`, fitur ini akan **diam-diam gagal mendeteksi akun DP Vendor** untuk kasir/staf jurnal yang tidak punya izin `settings`.
3. **`GET /api/coa` (`routes/coa_api.py` L164–205, `routes/__init__.py` L73 & L396–400):**
   - `GET /api/coa` terbuka bagi semua user terautentikasi (`200 OK`; `_attach_get_guard` hanya mengunci `/info` dan `/precheck`).
   - Mengembalikan `id`, `parent_id`, `kode`, `nama`, `is_leaf`, `is_active`, `anchor_1`, `normal_balance`, `report_type`. Cukup untuk melakukan traversal `parent_id` di FE secara data-blind asalkan daftar kode `ancestor` (atau tanda `requires_vendor` per COA) tersedia.
4. **Temuan Tambahan RBAC `JournalPage.jsx` vs `transactions_router`:**
   - Di `menuModules.js` L36, `FIN-02` (Jurnal Umum) dipetakan ke modul **`journal`**, sedangkan `JournalPage.jsx` memanggil `api/journal.js` (`GET/POST/DELETE /api/transactions*`) yang di `routes/__init__.py` L75 & L287–295 dikunci oleh modul **`journal_entry`** (bukan `journal`). User dengan izin `journal` saja tanpa `journal_entry` akan terkena `403` saat membuka/menyimpan di `JournalPage.jsx`.

---

### Area C — `KasKeluarPage.jsx` [FROZEN L53] & `CoaSelect.jsx`
1. **Struktur Form & Payload:**
   - `emptyLine` (`KasKeluarPage.jsx` L53) hanya `{ coa_kode: '', debit: '', kredit: '', keterangan: '' }`.
   - Baris `0` dikunci sebagai Sumber Kas/Bank (kredit murni, `filterType="CASH_BANK"`), sedangkan baris `1+` adalah Alokasi (debit murni, `filterType="CASH_OUT_ALLOCATION"`) (`KasKeluarPage.jsx` L173–180, L525–529).
   - `handleSave` (L212–243) mengirim `POST /api/transactions` tanpa `vendor_kode`.
2. **Filter `CASH_OUT_ALLOCATION` di `CoaSelect.jsx` (L151–160):**
   - Hanya memblokir `ROLE_CASH_PHYSICAL`, `ROLE_BANK_ACCOUNT`, dan Pendapatan (`report_type === 'PL' && normal_balance === 'K'`).
   - Jadi akun `akun_um_vendor` (BS Debet) dan `akun_hutang` (BS Kredit) **sudah diizinkan tampil dan dipilih**.
3. **Ergonomi Tabel & Modal Detail:**
   - Tabel baris memiliki 5 kolom (`Pilih Akun` minWidth 280, `Debit` 150, `Kredit` 150, `Keterangan` 220, `Hapus` 45).
   - Pemilihan vendor paling natural ditempatkan **per baris alokasi (`idx > 0`) secara kondisional** (muncul/wajib hanya ketika COA baris membutuhkan vendor) agar tidak membebani pengeluaran operasional biasa dan 100% sesuai aturan V-04 per baris.
   - Modal detail (`KasKeluarPage.jsx` L392–427) dan `CashDocumentPreviewModal.jsx` (L163–197) belum menampilkan `vendor_kode` / `vendor_nama` per baris, serta modal detail belum menampilkan badge/catatan `is_void`.

---

### Area D — `JournalPage.jsx` [FROZEN L83]
1. **Endpoint & Struktur Form:**
   - Memanggil `createJournal(body)` → `POST /api/transactions` (`api/journal.js` L14), modul `'JU'`.
   - `emptyLine` (`JournalPage.jsx` L48) sudah memiliki `cost_center: ''` per baris, tetapi belum memiliki `vendor_kode`. `handleSave` (L214–226) hanya mengirim `cost_center: l.cost_center || null`.
2. **Layout Tabel & Modal Detail:**
   - Tabel di modal Create (`lg:col-span-8`, `Modal size="xl"`) sudah memiliki 6 kolom (`Akun (COA)` 200, `Proyek` 150, `Debit` 130, `Kredit` 130, `Keterangan` 150, `Hapus` 36).
   - Menambahkan selector `Vendor` per baris secara kondisional (mis. di sub-baris/kontrol di bawah dropdown COA atau kolom kondisional yang aktif saat COA baris termasuk akun wajib vendor, disertai auto-clear `vendor_kode: ''` saat COA berubah ke non-vendor) menghindari penyempitan kolom horizontal dan menjaga kepatuhan 4 Pilar Ergonomi UI.
   - Modal Detail (`JournalPage.jsx` L517–560) belum menampilkan `vendor_kode` / `vendor_nama` per baris.

---

### Area E — Hilir `PurchasePaymentsPage.jsx` (`POTONG_DP`)
- `PurchasePaymentsPage.jsx` L286 memanggil `getVendorDpBalance(requestedVendorKode)` → `GET /api/purchase/vendor-dp-balance?vendor_kode=...` (`api/purchase.js` L75–78) tanpa `as_of_date` untuk pratinjau banner.
- Saat submit `POST /api/purchase/payments-out` dengan `payment_method_kode: 'POTONG_DP'`, backend (`routes/purchase_api.py` L1652–1682) memeriksa `dp_balance_as_of_sen` (`jh.tanggal <= b.tanggal`) dan `dp_balance_total_sen`, lalu mengkredit `akun_um_vendor` dengan `vendor_kode = b.vendor_kode`.
- Dengan demikian, setoran DP Vendor dari `KasKeluarPage.jsx` atau `JournalPage.jsx` yang mendebet `settings.akun_um_vendor` + `vendor_kode` pada baris jurnal akan **langsung terakumulasi** di `_get_vendor_dp_balance_sen` dan dapat langsung dipotong di `POTONG_DP` (selama tanggal setoran `<=` tanggal pelunasan AP dan COA yang dipilih tepat `settings.akun_um_vendor`).

---

## 5. Cara Deteksi *Data-Blind* COA Wajib Vendor & Opsi Keputusan Tahap 2

### Masalah yang Harus Diselesaikan di Tahap 2
Karena `GET /api/settings` tidak mengembalikan `akun_um_vendor` dan `akun_hutang` untuk user non-`settings` (`routes/settings_api.py` L165–197), FE tidak bisa mendeteksi akun wajib vendor hanya dengan memanggil `GET /api/settings` tanpa perubahan backend.

### Opsi Desain Bedah Minimalis (Zero-Hardcode & Data-Blind)
1. **Opsi A (Direkomendasikan — Backend-driven & Minim Sentuh File Frozen):**
   - Tambahkan field/metadata read-only atau endpoint kecil pada router **TERBUKA** `routes/transactions_api.py` (mis. `GET /api/transactions/subledger-coa-rules` dengan guard `require_any_module_view("journal_entry", "journal", "reports")` — atau gunakan `GET /api/transactions/next-number` tetap terpisah) yang mengembalikan mapping `{ vendor_coa_kodes: [...], customer_coa_kodes: [...], person_coa_kodes: [...] }` atau daftar `root_kodes` untuk `vendor` (`akun_um_vendor`, `akun_hutang`) + hasil resolusi keturunan via `parent_id` dari DB.
   - Kelebihan:
     - **0 perubahan pada file frozen backend** (`settings_api.py`, `coa_api.py`, `partner_api.py`, `models.py`, `purchase_api.py`, `journal_api.py` tetap tidak disentuh).
     - Menghormati `routes/settings_api.py` L165–197 (tidak membocorkan seluruh settings).
     - Menjamin 100% sinkronisasi dengan `check_subledger` V-04 (karena resolusi `parent_id` menggunakan logika yang sama persis).
   - Opsional di `routes/transactions_api.py` (TERBUKA): tambahkan `LEFT JOIN vendors v ON v.kode = jl.vendor_kode` (`v.nama AS vendor_nama`) pada `GET /api/transactions` dan `GET /api/transactions/{kode}` agar modal detail menampilkan nama vendor, bukan hanya kode.
2. **Opsi B (Alternatif — Tambah kunci ke `_PUBLIC_OPERATIONAL_SETTINGS_KEYS` di `settings_api.py`):**
   - Memerlukan pembukaan kunci `[FULL FROZEN]` pada `routes/settings_api.py` dan memaksa FE melakukan traversal `parent_id` sendiri dari `GET /api/coa`. Kurang bersih dibanding Opsi A karena menyentuh file frozen backend.

### Blast Radius & Daftar Berkas `FROZEN` yang Memerlukan Otorisasi Pemilik Sebelum Tahap 3
Untuk merealisasikan UI-2C secara minimal dan presisi:
1. **`frontend-v2\src\pages\KasKeluarPage.jsx`** — **FROZEN** (`frozen_list.txt` L53, `// [FULL FROZEN FILE]` L4): menambah state `vendor_kode` pada baris alokasi (`idx > 0`), selector vendor kondisional berbasis deteksi data-blind, pengiriman `vendor_kode` di `handleSave`, serta tampilan `vendor_kode`/`vendor_nama` di modal detail.
2. **`frontend-v2\src\pages\JournalPage.jsx`** — **FROZEN** (`frozen_list.txt` L83): menambah state `vendor_kode` per baris, selector vendor kondisional berbasis deteksi data-blind (dengan auto-clear saat COA berubah ke non-vendor), pengiriman `vendor_kode` di `handleSave`, serta tampilan `vendor_kode`/`vendor_nama` di modal detail.
3. **Catatan Putusan Pemilik Terkait Hard Stop #2 & RBAC `JournalPage`:**
   - **Hard Stop #2 (`check_subledger` V-04 vs `_get_vendor_dp_balance_sen`):** Jika terdapat/direncanakan sub-akun turunan di bawah `akun_um_vendor`, apakah `_get_vendor_dp_balance_sen` (`routes/purchase_api.py` L1545 [FROZEN SECTION]) akan diselaraskan di wave terpisah atau cukup dibatasi bahwa DP Vendor memakai tepat akun leaf `settings.akun_um_vendor`?
   - **RBAC `FIN-02` (`JournalPage.jsx`):** Konfirmasi apakah gap antara `menuModules.js` (`FIN-02: "journal"`) dan `routes/__init__.py` (`transactions_router: "journal_entry"`) berada di luar scope UI-2C atau ikut ditangani.
