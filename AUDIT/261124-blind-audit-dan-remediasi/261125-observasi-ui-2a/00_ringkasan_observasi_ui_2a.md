# Ringkasan Observasi Tahap 1 — Sub-Wave UI-2A (Pelunasan AP & Pratinjau BKK)

**Tanggal Observasi:** 2026-11-25  
**Mode Kerja:** Strict Read-Only Observasi Tahap 1 (tanpa mutasi kode produksi, konfigurasi, maupun database).  
**Cakupan:** Halaman Pembayaran Pembelian (`PurchasePaymentsPage.jsx`), Modal Pratinjau BKK (`PurchaseDisbursementPreviewModal.jsx`), kontrak API backend (`purchase_api.py`, `petty_cash_api.py`, `report_pdf_api.py`), pagar RBAC (`routes/__init__.py`, `main.py`, `core/auth.py`), serta skema DDL terkait di `migrations/runner.py`.

---

## 1. Indeks Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Isi & Klaim yang Dibuktikan |
|---|---|
| [00_ringkasan_observasi_ui_2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2a/00_ringkasan_observasi_ui_2a.md) | Indeks laporan, bukti gerbang keselamatan SHA-256 & `git status --short`, status `FROZEN`/`TERBUKA` & `IsReadOnly`, matriks temuan A–E, peta pemanggil & analisis RBAC lintas modul, serta Opsi Keputusan Tahap 2. |
| [01_lampiran_backend_dan_rbac_ui_2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2a/01_lampiran_backend_dan_rbac_ui_2a.md) | Kutipan verbatim bernomor baris eksak untuk `routes/purchase_api.py`, `routes/petty_cash_api.py`, `routes/report_pdf_api.py`, `routes/__init__.py`, `main.py`, `core/auth.py`, `routes/settings_api.py`, `core/journal_service.py`, `core/audit_service.py`, dan DDL `migrations/runner.py`. |
| [02_lampiran_frontend_ui_2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2a/02_lampiran_frontend_ui_2a.md) | Kutipan verbatim utuh bernomor baris eksak untuk `PurchasePaymentsPage.jsx`, `PurchaseDisbursementPreviewModal.jsx`, `purchase.js`, `petty_cash.js`, `enums.js`, referensi `PurchaseVoucherPreviewModal.jsx` & `SalesReceiptPreviewModal.jsx`, hasil pencarian pemanggil, `frozen_list.txt`, dan output `Get-Item`. |

---

## 2. Gerbang Keselamatan (Sebelum & Sesudah Observasi)

- **Baseline SHA-256 `dbx\coffee - REMBRANDT.db`:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Pengecekan Awal:**
  - Perintah: `Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`
  - Hasil: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (**IDENTIK BASELINE**)
- **Pengecekan Akhir:**
  - Perintah: `Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`
  - Hasil: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (**IDENTIK BASELINE**)
- **Status Working Tree (`git status --short`):**
  - Seluruh perubahan pra-sesi tidak tersentuh; satu-satunya berkas baru yang dibuat selama sesi ini adalah 3 berkas laporan di `audit_reports/observasi_ui_2a/`.

---

## 3. Status FROZEN (`00_SYSTEMATRIBUT\frozen_list.txt`) & Atribut `IsReadOnly`

Bukti mentah lengkap tercantum pada [02_lampiran_frontend_ui_2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2a/02_lampiran_frontend_ui_2a.md).

| Berkas di Ruang Lingkup | Status `frozen_list.txt` | Baris di `frozen_list.txt` | Atribut OS `IsReadOnly` | Header Inline File |
|---|---|---:|---|---|
| `frontend-v2/src/pages/PurchasePaymentsPage.jsx` | **TERBUKA** | *(tidak terdaftar)* | `False` | Tidak ada |
| `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx` | **TERBUKA** | *(tidak terdaftar)* | `False` | Tidak ada |
| `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx` | **TERBUKA** | *(tidak terdaftar)* | `False` | Tidak ada |
| `frontend-v2/src/components/SalesReceiptPreviewModal.jsx` | **TERBUKA** | *(tidak terdaftar)* | `False` | Tidak ada |
| `routes/__init__.py` | **TERBUKA** | *(tidak terdaftar)* | `False` | Tidak ada |
| `frontend-v2/src/api/purchase.js` | **FROZEN** | 64 | `False` | `// [FULL FROZEN FILE]` (baris 1) |
| `frontend-v2/src/api/petty_cash.js` | **FROZEN** | 89 | `False` | Tidak ada |
| `frontend-v2/src/api/enums.js` | **FROZEN** | 51 | `False` | `// [FULL FROZEN FILE]` (baris 1) |
| `routes/purchase_api.py` | **FROZEN** | 40 | `False` | `# [FULL FROZEN FILE]` (baris 1) |
| `routes/petty_cash_api.py` | **FROZEN** | 63 | `False` | `# [FULL FROZEN FILE]` (baris 2) |
| `routes/report_pdf_api.py` | **FROZEN** | 81 | `False` | `# [FULL FROZEN FILE]` (baris 1) |
| `migrations/runner.py` | **FROZEN** | 7 | `True` | DDL Master |

---

## 4. Matriks Temuan Terverifikasi (A s/d E)

| ID | Topik Observasi | Status | Fakta Terverifikasi (Kode Aktif & Baris Eksak) |
|---|---|---|---|
| **A** | Filter periode / riwayat pembayaran >30 hari pada tab Riwayat Pembayaran (`PurchasePaymentsPage.jsx` vs `GET /api/purchase/payments-out`) | **CACAT TERVERIFIKASI** | `PurchasePaymentsPage.jsx:89` memanggil `getPurchasePayments()` tanpa parameter. Tab `history` (`PurchasePaymentsPage.jsx:622, 661-686`) tidak memiliki toolbar filter `periode`, `status`, `vendor_kode`, maupun pencarian (`unpaidSearch` hanya dirender saat `activeTab === 'unpaid'`). Di sisi backend, `routes/purchase_api.py:2086-2107` hanya menerima `vendor_kode`, `status`, `periode` (`p.tanggal LIKE '{periode}%'`); apabila ketiganya kosong, backend menerapkan `[ANTI-OOM GUARD]` memotong data ke `30` hari terakhir (`p.tanggal >= cutoff`, max `LIMIT 500` di baris 2133). Kontrak backend tidak menyediakan parameter `tanggal_dari` / `tanggal_sampai` maupun `search`. |
| **B** | Preview saldo `KAS_KECIL` pemegang (`employee`/`worker`) saat metode `KAS_KECIL` di `PurchasePaymentsPage.jsx` vs `routes/petty_cash_api.py` & RBAC `routes/__init__.py` | **CACAT TERVERIFIKASI + BLOCKER RBAC** | 1) Di `PurchasePaymentsPage.jsx:889-936`, ketika `form.metode === 'KAS_KECIL'` dan pemegang dipilih, tidak ada pemanggilan ke `getPettyCashSummary` dan tidak ada banner pratinjau saldo kas kecil pemegang (berbeda dengan `POTONG_DP` di baris `217-274, 763-778`).<br>2) `GET /api/petty-cash/summary` (`routes/petty_cash_api.py:475-599`) menerima `start_date`, `end_date` dan mengembalikan array per pemegang dengan `employee_kode`, `worker_kode`, `target_type`, `nama`, `total_nominal`, `total_terpakai`, `sisa_saldo`, `sisa_saldo_global`, `unreconciled_amount` — **seluruh angka uang sudah dikonversi ke Rupiah via `from_sen`** (baris `592-596`).<br>3) **Blocker RBAC:** `routes/__init__.py:339` memasang `_attach_get_guard(petty_cash_router, Depends(require_module_view("kasbon")))`. Pengguna yang hanya memiliki akses modul `"purchase"` tanpa `"kasbon"` akan menerima **HTTP 403** saat memanggil `GET /api/petty-cash/summary`.<br>4) **Perbedaan Logika Hitung:** `_create_payment_out_core` (`routes/purchase_api.py:1658-1689`) memvalidasi saldo dari dokumen `petty_cash` berstatus `('OUTSTANDING', 'PARTIAL')` dengan `tanggal <= b.tanggal`, sedangkan `get_petty_cash_summary` (`routes/petty_cash_api.py:489-492`) juga mengikutsertakan dokumen `LUNAS` dengan refund belum rekonsiliasi. Karena itu, tampilan di UI bersifat pratinjau informatif dan otoritas validasi tetap di backend. |
| **C** | Sinkronisasi field `no_ref_eksternal` vs `no_referensi` | **CACAT TERVERIFIKASI** | 1) DDL `payment_out_header` (`migrations/runner.py:1701`) hanya memiliki kolom `no_ref_eksternal`.<br>2) `PaymentOutBody` (`routes/purchase_api.py:176`) & `_create_payment_out_core` (`routes/purchase_api.py:1815`) menyimpan `no_ref_eksternal`; `get_payments_out` (`routes/purchase_api.py:2126`) mengembalikan `p.*` (yakni `no_ref_eksternal`, bukan `no_referensi`); `_purchase_payment_disbursement_context` (`routes/report_pdf_api.py:2573`) juga membaca `pmt.get("no_ref_eksternal")`.<br>3) Di `PurchasePaymentsPage.jsx:82, 372`, state `form.no_referensi` dipetakan dengan benar ke `no_ref_eksternal` saat `POST`, namun kolom `columns` riwayat (`baris 514-554`) tidak menampilkan `no_ref_eksternal`.<br>4) **Bug:** `PurchaseDisbursementPreviewModal.jsx:150` membaca `pmt.no_referensi`, padahal objek `row` dari `getPurchasePayments()` hanya berisi `no_ref_eksternal`. Akibatnya `No. Ref:` di modal pratinjau BKK **tidak pernah tampil** (selalu falsy/kosong). Sebagai pembanding, `SalesReceiptPreviewModal.jsx:173` sudah benar membaca `pmt.no_ref_eksternal`. |
| **D** | Mekanisme pratinjau & cetak BKK (`PurchaseDisbursementPreviewModal.jsx`) vs `routes/report_pdf_api.py`, `purchase.js`, & modal pembanding | **TEMUAN ARSITEKTUR + BLOCKER RBAC + DEAD CODE** | 1) `PurchaseDisbursementPreviewModal.jsx:26-28` hanya memanggil `window.print()` (identik dengan `PurchaseVoucherPreviewModal.jsx:26-28`) dan **tidak** memanggil `printPurchasePaymentDisbursement` maupun menyediakan tombol `⬇ Unduh PDF` + `onPrinted` seperti `SalesReceiptPreviewModal.jsx:33-48, 77-79`.<br>2) `PurchasePaymentsPage.jsx:9, 391-406` mengimpor `previewPurchasePaymentDisbursement, printPurchasePaymentDisbursement` dan mendefinisikan `handleDisbursement`, namun fungsi tersebut **tidak pernah dipanggil** (*dead code*).<br>3) Di `routes/report_pdf_api.py:2597-2647`: `GET /api/purchase/payments-out/{kode}/disbursement-preview` dan `POST /api/purchase/payments-out/{kode}/disbursement-print` mengembalikan raw binary PDF/HTML (`Response`). Hanya endpoint `POST .../disbursement-print` yang mencatat `document_print_log` dan memperbarui `payment_out_header.print_count` / `last_printed_at` via `render_and_record_document` (`core/audit_service.py:131-181, 259-283`).<br>4) **Blocker RBAC:** Di `routes/__init__.py:107`, `(report_pdf_router, "reports")` didaftarkan ke `main.py:233-235` dengan router-level dependency `require_module("reports")`. Sementara `_apply_t06_get_guards` (`routes/__init__.py:245-263`) hanya membuka **GET** `/disbursement-preview` untuk `("reports", "purchase")`, **POST** `/disbursement-print` tetap terkunci pada `require_module("reports")` (`can_create` modul `reports`). Pengguna yang hanya memiliki modul `"purchase"` akan ditolak **HTTP 403** saat memanggil `POST .../disbursement-print`.<br>5) Catatan tambahan BKK: `PurchaseDisbursementPreviewModal.jsx:148-150` belum menampilkan identitas pemegang kas kecil (`employee_kode`/`worker_kode`) pada pembayaran `KAS_KECIL`, dan `payment_out_header` (`migrations/runner.py:1689-1716`) tidak menyimpan kolom `settlement_coa_kode`. Selain itu, `PurchasePaymentsPage.jsx:544` memiliki literal `&amp;` di atribut `title="..."` yang tampil mentah di tooltip HTML. |
| **E** | Lintas-verifikasi hardcode `'CASH'` vs `'TUNAI'` dan pembacaan master `payment_methods` | **BERSIH (AMAN)** | `PurchasePaymentsPage.jsx:92, 134-136, 813-818` sudah membaca daftar metode pembayaran secara dinamis dari `GET /api/settings/payment-methods` (`routes/settings_api.py:1148-1151`). Fungsi `isCashMethod(kode)` (`PurchasePaymentsPage.jsx:142-147`) menentukan metode kas tunai berdasarkan `Number(found.is_non_cash || 0) === 0` (fallback `kode === 'TUNAI'` hanya bila tidak ditemukan di `allMethods`, sedangkan validasi submit baris `318` mewajibkan `kode` terdaftar di `allMethods`). Di backend, `routes/purchase_api.py:197, 1694` menerima `('CASH', 'TUNAI')` secara simetris. Catatan minor: kode struktural `'TRANSFER'`, `'POTONG_DP'`, `'KAS_KECIL'`, `'CASH_BANK'` masih digunakan di `PurchasePaymentsPage.jsx` untuk percabangan input UI karena `GET /api/settings/payment-methods` tidak mengembalikan kolom klasifikasi alur selain `is_non_cash`. |

---

## 5. Peta Pemanggil & Cek RBAC Lintas Modul

### A. Peta Pemanggil (Hasil `Select-String` pada `frontend-v2/src/`)
1. **`PurchaseDisbursementPreviewModal`:**
   - `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx:7` (definisi)
   - `frontend-v2/src/pages/PurchasePaymentsPage.jsx:17, 947` (satu-satunya pemanggil UI)
2. **`previewPurchasePaymentDisbursement` & `printPurchasePaymentDisbursement`:**
   - `frontend-v2/src/api/purchase.js:65, 71` (definisi wrapper `downloadFile` & `postDownloadFile`)
   - `frontend-v2/src/pages/PurchasePaymentsPage.jsx:9, 395, 396` (diimpor dan diletakkan dalam `handleDisbursement` yang **tidak pernah dipanggil**)
3. **`getPurchasePayments`:**
   - `frontend-v2/src/api/purchase.js:59` (definisi)
   - `frontend-v2/src/pages/PurchasePaymentsPage.jsx:8, 89` (satu-satunya pemanggil UI, tanpa argumen)
4. **`getPettyCashSummary`:**
   - `frontend-v2/src/api/petty_cash.js:10` (definisi)
   - `frontend-v2/src/pages/KasKecilPage.jsx:10, 167, 175, 217, 226` (satu-satunya pemanggil saat ini)
5. **Pembanding Modal Cetak (`PurchaseVoucherPreviewModal` & `SalesReceiptPreviewModal`):**
   - `PurchaseVoucherPreviewModal` (`PurchaseInvoicesPage.jsx:26, 1022`): murni `window.print()`; `PurchaseInvoicesPage.jsx:239` masih memiliki `handleVoucher` (memanggil `printPurchaseInvoiceVoucher`) yang terpisah dari tombol modal.
   - `SalesReceiptPreviewModal` (`SalesPaymentsPage.jsx:18, 909`): menyediakan tombol `Cetak ke Printer (A5)` (`window.print()`) **dan** `⬇ Unduh PDF` (`printSalesReceipt` / `previewSalesReceipt` + `onPrinted`); `SalesPaymentsPage.jsx:271` masih memiliki `handleReceipt`.

### B. Ringkasan Cek RBAC Lintas Modul untuk Pengguna Khusus Modul `"purchase"`

| Endpoint | Method | Router & Guard Berlaku | Lolos untuk User Khusus `"purchase"`? |
|---|---|---|---|
| `GET /api/purchase/payments-out` | `GET` | `purchase_router` -> `require_module_view("purchase")` (`routes/__init__.py:348-353`) | **YA** |
| `POST /api/purchase/payments-out` | `POST` | `purchase_router` -> `require_module("purchase")` (`routes/__init__.py:88`, `main.py:234`) | **YA** |
| `GET /api/petty-cash/summary` | `GET` | `petty_cash_router` -> `require_module_view("kasbon")` (`routes/__init__.py:339`) | **TIDAK (HTTP 403)** |
| `GET /api/purchase/payments-out/{kode}/disbursement-preview` | `GET` | `report_pdf_router` -> `require_any_module_view("reports", "purchase")` (`routes/__init__.py:247, 263`) | **YA** |
| `POST /api/purchase/payments-out/{kode}/disbursement-print` | `POST` | `report_pdf_router` -> `require_module("reports")` di level router (`routes/__init__.py:107`, `main.py:234`) | **TIDAK (HTTP 403)** |

---

## 6. Opsi Keputusan untuk Tahap 2 (Rencana Bedah Minimalis UI-2A)

> **Catatan Batas Scope:** Pembayaran multi-faktur dalam 1 BKK sudah didukung kontrak backend (`PaymentOutBody.lines`), tetapi UI `PurchasePaymentsPage.jsx` saat ini hanya mendukung 1 faktur per form. Untuk menjaga fokus bedah UI-2A tetap minimalis, dukungan input multi-faktur **diparkir** di luar cakupan UI-2A.

1. **Keputusan A — Filter Riwayat Pembayaran (`PurchasePaymentsPage.jsx`):**
   - **Opsi A1 (Disarankan, Zero-Frozen Touch):** Tambah kontrol filter pada tab `Riwayat Pembayaran` menggunakan query params yang sudah tersedia di backend: `periode` (bulan `YYYY-MM`, atau opsi `"30 Hari Terakhir"` saat kosong), `status` (`""` / `POSTED` / `VOID`), dan pencarian lokal (`historySearch`) atas `kode`, `vendor_nama`, `first_invoice_kode`, dan `no_ref_eksternal`. **Tanpa menyentuh `routes/purchase_api.py`**.
   - **Opsi A2 (Butuh Izin FROZEN `routes/purchase_api.py`):** Menambah filter rentang tanggal `tanggal_dari` / `tanggal_sampai` di `GET /api/purchase/payments-out`.

2. **Keputusan B — Pratinjau Saldo `KAS_KECIL` Pemegang (`PurchasePaymentsPage.jsx` + `routes/__init__.py`):**
   - **Opsi B1 (Disarankan jika pemegang modul `purchase` boleh melihat saldo kas kecil pemegang):**
     - Di `routes/__init__.py` (TERBUKA): kecualikan `/api/petty-cash/summary` dari `require_module_view("kasbon")` dan pasang `require_any_module_view("kasbon", "purchase")` khusus untuk `/api/petty-cash/summary`.
     - Di `PurchasePaymentsPage.jsx` (TERBUKA): ambil `getPettyCashSummary({ end_date: form.tanggal })` saat `form.metode === 'KAS_KECIL'` dan tampilkan banner saldo informatif (`sisa_saldo` / `sisa_saldo_global`, ditandai sebagai pratinjau sebelum validasi final server). Tangani error 403 secara aman tanpa memecah form.
   - **Opsi B2 (Zero-Backend Touch):** Hanya ubah `PurchasePaymentsPage.jsx` memanggil `getPettyCashSummary` dengan graceful fallback bila kena HTTP 403 (pengguna tanpa modul `kasbon` tetap bisa bayar dan divalidasi backend saat simpan).

3. **Keputusan C — Sinkronisasi `no_ref_eksternal` (`PurchaseDisbursementPreviewModal.jsx` + `PurchasePaymentsPage.jsx`):**
   - **Opsi C1 (Wajib/Disarankan, Zero-Frozen Touch):** Perbaiki `PurchaseDisbursementPreviewModal.jsx:150` agar membaca `pmt.no_ref_eksternal || pmt.no_referensi`, serta tampilkan `no_ref_eksternal` pada tabel Riwayat Pembayaran (dan bersihkan atribut `title="... &amp; ..."` di `PurchasePaymentsPage.jsx:544`).

4. **Keputusan D — Mekanisme Cetak BKK & Audit Log (`PurchaseDisbursementPreviewModal.jsx` + RBAC `disbursement-print`):**
   - **Opsi D1 (Selaras `SalesReceiptPreviewModal.jsx`, tambah tombol `⬇ Unduh PDF` + `onPrinted`):**
     - Pertahankan `Cetak ke Printer (A5)` via `window.print()` agar tidak memaksa unduh PDF saat preview.
     - Tambah tombol eksplisit `⬇ Unduh PDF` yang memanggil `printPurchasePaymentDisbursement` (untuk `POSTED`) / `previewPurchasePaymentDisbursement` (non-`POSTED`) guna mencatat audit `document_print_log` & `print_count`, dan hapus dead code `handleDisbursement` di `PurchasePaymentsPage.jsx`.
     - **Keputusan Turunan RBAC (SOP TIDAK DIDEFINISIKAN untuk user non-`reports`):** Bila user khusus modul `purchase` (tanpa hak tulis `reports`) harus dapat menekan `⬇ Unduh PDF` (POST `/disbursement-print`), perlu keputusan pemilik untuk memindahkan `report_pdf_router` atau memecah dependency router-level `require_module("reports")` di `routes/__init__.py` / `main.py` agar `POST /api/purchase/payments-out/{kode}/disbursement-print` memakai `require_any_module_write("reports", "purchase")`. (Catatan teknis: `main.py` tidak ada di `frozen_list.txt` maupun RUANG LINGKUP saat ini, namun menempelkan `Depends(require_module("reports"))` pada `app.include_router(report_pdf_router, ...)` sehingga bypass di `routes/__init__.py` saja tidak cukup selama `(report_pdf_router, "reports")` ada di `GL_ROUTERS`).
   - **Opsi D2 (Murni Layar WYSIWYG seperti `PurchaseVoucherPreviewModal.jsx`):**
     - Biarkan hanya `window.print()`, hapus dead code `handleDisbursement` dan import tak terpakai di `PurchasePaymentsPage.jsx`. Tidak ada catatan ke `document_print_log` / `print_count`.

5. **Daftar Eksplisit Berkas FROZEN (Jika Memilih Opsi yang Menyentuhnya):**
   - Jika memilih **Opsi A1, B1/B2, C1, dan D1 (tanpa ubah PDF/backend) / D2**: **NOL (0) berkas FROZEN yang perlu disentuh** — seluruh perubahan berada pada berkas TERBUKA (`PurchasePaymentsPage.jsx`, `PurchaseDisbursementPreviewModal.jsx`, dan opsional `routes/__init__.py`).
   - Jika memilih **Opsi A2** (`tanggal_dari`/`tanggal_sampai`): butuh izin pemilik untuk `routes/purchase_api.py` (`frozen_list.txt` baris 40).
   - Perubahan skema/DDL (`migrations/runner.py` baris 7, `IsReadOnly=True`): **TIDAK DIPERLUKAN** untuk UI-2A (kecuali di luar UI-2A ingin menambah kolom `settlement_coa_kode` di `payment_out_header`).
