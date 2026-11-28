# Observasi Tahap 1 (Strict Read-Only) — Sub-Wave UI-3A (`coffeecoGL`)

**Target:** Pratinjau Cetak *Screen-First* (Mengganti *Forced PDF Download*) pada 7 Halaman Laporan (`NeracaPage.jsx`, `LabaRugiPage.jsx`, `TrialBalancePage.jsx`, `BukuBesarPage.jsx`, `SaldoAwalPage.jsx`, `UpahLapanganPage.jsx`, `KasKecilLaporanPage.jsx`).  
**Mode:** `STRICT READ-ONLY` (0 byte mutasi kode produksi, konfigurasi, atau database).

---

## 1. Indeks Berkas Observasi UI-3A

| Berkas | Klaim yang Dibuktikan |
|---|---|
| [00_ringkasan_observasi_ui_3a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_3a/00_ringkasan_observasi_ui_3a.md) | Hasil Gerbang Keselamatan Awal & Akhir (SHA-256 DB produksi & `git status --short`), status `FROZEN` & `IsReadOnly` seluruh berkas kandidat, matriks lengkap 7 halaman target (tombol, endpoint, sifat read-only vs audit-write), analisis opsi desain *screen-first*, dan daftar berkas `FROZEN` yang membutuhkan otorisasi pemilik. |
| [01_lampiran_api_backend_ui_3a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_3a/01_lampiran_api_backend_ui_3a.md) | Output mentah `Select-String` pemanggil PDF di `frontend-v2\src`, output mentah `Select-String` audit/`print_count` di router PDF backend, kutipan verbatim `client.js` (`saveDownloadResponse`, `downloadFile`, `postDownloadFile`), `reports.js`, `payroll.js`, `Modal.jsx`, `PurchaseDisbursementPreviewModal.jsx`, `CashDocumentPreviewModal.jsx`, serta seluruh handler endpoint PDF backend yang dipanggil oleh 7 halaman target. |
| [02_lampiran_frontend_7_pages_ui_3a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_3a/02_lampiran_frontend_7_pages_ui_3a.md) | Kutipan verbatim bernomor baris eksak bagian impor, state, handler cetak/unduh, dan JSX tombol cetak/unduh pada ketujuh halaman target, plus kutipan verbatim aturan `@media print` di `frontend-v2\src\index.css`. |

---

## 2. Gerbang Keselamatan Awal & Akhir

### A. Gerbang Keselamatan Awal (Sebelum Membaca Kode)
Perintah:
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status --short
```
Output mentah utuh (bagian hash):
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
Baseline SHA-256 cocok **100%** (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).

### B. Gerbang Keselamatan Akhir (Setelah Penulisan Laporan)
Perintah:
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status --short
```
Output mentah utuh:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
`git status --short` hanya bertambah `?? audit_reports/observasi_ui_3a/` (seluruh daftar `M` / `??` lainnya identik dengan kondisi Gerbang Keselamatan Awal, 0 perubahan berkas produksi/konfigurasi/DB):
```text
 M TEMPLATES/slip_klip_nota_a5.html
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/cash.js
 M frontend-v2/src/api/customer_dp.js
 M frontend-v2/src/api/enums.js
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/journal.js
 M frontend-v2/src/api/purchase.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/components/CashDocumentPreviewModal.jsx
 M frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SlipKlipPreviewModal.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/JournalPage.jsx
 M frontend-v2/src/pages/KasKeluarPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M frontend-v2/src/pages/SalesInvoicesPage.jsx
 M frontend-v2/src/pages/SalesPaymentsPage.jsx
 M routes/__init__.py
 M routes/customer_dp_api.py
 M routes/purchase_api.py
 M routes/report_pdf_api.py
 M routes/sales_api.py
 M routes/transactions_api.py
 M validation_engine/rules.py
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? audit_reports/eksekusi_ui_2c/
?? audit_reports/eksekusi_ui_2d/
?? audit_reports/observasi_ui_1a/
?? audit_reports/observasi_ui_1b/
?? audit_reports/observasi_ui_1c/
?? audit_reports/observasi_ui_2a/
?? audit_reports/observasi_ui_2b/
?? audit_reports/observasi_ui_2c/
?? audit_reports/observasi_ui_2d/
?? audit_reports/observasi_ui_3a/
?? database.sqlite
?? frontend-v2/src/components/VoidReasonModal.jsx
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? frontend-v2/src/pages/RabRealizationReportPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

---

## 3. Status `FROZEN` & Atribut OS `IsReadOnly` Berkas Kandidat UI-3A

Sumber: `00_SYSTEMATRIBUT\frozen_list.txt` dan output perintah:
```powershell
$files = @(
  "frontend-v2\src\pages\NeracaPage.jsx",
  "frontend-v2\src\pages\LabaRugiPage.jsx",
  "frontend-v2\src\pages\TrialBalancePage.jsx",
  "frontend-v2\src\pages\BukuBesarPage.jsx",
  "frontend-v2\src\pages\SaldoAwalPage.jsx",
  "frontend-v2\src\pages\UpahLapanganPage.jsx",
  "frontend-v2\src\pages\KasKecilLaporanPage.jsx",
  "frontend-v2\src\api\client.js",
  "frontend-v2\src\api\reports.js",
  "frontend-v2\src\api\payroll.js",
  "frontend-v2\src\components\ui\Modal.jsx",
  "frontend-v2\src\index.css",
  "routes\report_pdf_api.py",
  "routes\reports_api.py",
  "routes\project_profitability_api.py",
  "payroll\routes\pdf_api_router.py",
  "routes\petty_cash_api.py",
  "routes\saldo_awal_api.py"
);
$files | ForEach-Object { Get-Item $_ | Select-Object FullName, IsReadOnly, Length } | Format-Table -AutoSize
```

Output mentah `Get-Item`:
```text
FullName                                                                          IsReadOnly Length
--------                                                                          ---------- ------
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx               False  11509
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx             False  42595
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx         False   5664
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx            False  20632
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx            False  25403
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx         False  96377
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx      False  23758
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\client.js                      False  16977
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js                     False   6962
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\payroll.js                     False  10479
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\ui\Modal.jsx            False   4125
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\index.css                          False  13717
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py                           False 160764
C:\Users\athia\Documents\00CEPLOK 1\routes\reports_api.py                              False  56717
C:\Users\athia\Documents\00CEPLOK 1\routes\project_profitability_api.py                False  22016
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py                   False  31753
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py                           False 118893
C:\Users\athia\Documents\00CEPLOK 1\routes\saldo_awal_api.py                           False  16678
```

Ringkasan status `FROZEN` tiap berkas:

| Berkas | Baris `frozen_list.txt` | Header Internal | `IsReadOnly` | Status |
|---|---|---|---|---|
| `frontend-v2\src\pages\NeracaPage.jsx` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\pages\LabaRugiPage.jsx` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\pages\TrialBalancePage.jsx` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\pages\BukuBesarPage.jsx` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\pages\SaldoAwalPage.jsx` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\pages\UpahLapanganPage.jsx` | Baris 22 | Baris 12: `// [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.` | `False` | **FROZEN (Wajib Izin)** |
| `frontend-v2\src\pages\KasKecilLaporanPage.jsx` | Baris 90 | Tidak ada | `False` | **FROZEN (Wajib Izin)** |
| `frontend-v2\src\api\client.js` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\api\reports.js` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\api\payroll.js` | Baris 49 | Baris 1: `// [FULL FROZEN FILE] - Do not modify without OVERRIDE FROZEN FUNCTION` | `False` | **FROZEN (Wajib Izin jika diubah)** |
| `frontend-v2\src\components\ui\Modal.jsx` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `frontend-v2\src\index.css` | Tidak tercantum | Tidak ada | `False` | Tidak Frozen |
| `routes\report_pdf_api.py` | Baris 81 | Baris 1: `# [FULL FROZEN FILE]` + Baris 2-22 `# [OVERRIDE ...]` | `False` | **FROZEN** |
| `routes\reports_api.py` | Baris 42 | Baris 2: `# [FULL FROZEN FILE]` + Baris 3-6 `# [OVERRIDE ...]` | `False` | **FROZEN** |
| `routes\project_profitability_api.py` | Baris 88 | Baris 1: `# [OVERRIDE ...]` + Baris 3: `# [FULL FROZEN FILE]` | `False` | **FROZEN** |
| `payroll\routes\pdf_api_router.py` | Baris 69 | Tidak ada | `False` | **FROZEN** |
| `routes\petty_cash_api.py` | Baris 63 | Tidak diperiksa penuh (tidak dipanggil 7 halaman) | `False` | **FROZEN** |
| `routes\saldo_awal_api.py` | Baris 86 | Baris 2-3: `# [OVERRIDE FROZEN FILE ...]` | `False` | **FROZEN** |

---

## 4. Matriks Lengkap 7 Halaman Target (Area A, B, C)

### A. Akar Masalah *Forced PDF Download* di `frontend-v2\src\api\client.js`
Seluruh tombol PDF pada 7 halaman target berujung memanggil `downloadFile` (`client.js:335-363`) atau `postDownloadFile` (`client.js:365-399`), yang keduanya memanggil `saveDownloadResponse(r, defaultFilename)` (`client.js:305-333`).  
`saveDownloadResponse` selalu membuat elemen `<a download={filename}>` dan memicu `a.click()`, sehingga **mengabaikan `Content-Disposition: inline`** yang sudah dikembalikan sebagian endpoint backend (`/master-data/saldo-awal`, `/kaskecil/pdf`, `/project-profitability/{cost_center}/pdf`).  
Saat ini **belum ada** helper `fetchBlob` / `fetchPdfBlob` di `client.js` yang mengembalikan `{ blob, filename, contentType, headers }` tanpa memicu `a.click()`.  
Catatan tambahan di `client.js`: `downloadFile` dan `postDownloadFile` mengirim `Authorization: Bearer ...` dan `credentials: 'include'` serta menangani refresh token `401`, namun belum mengirim header `X-Device-Id` (tidak seperti `_apiCallInner` di `client.js:133-134`), dan `postDownloadFile` tidak mengirim `Idempotency-Key`.

### B. Matriks Tombol & Endpoint 7 Halaman

| # | Halaman | Tab / Konteks | Label Tombol & Baris | Punya `window.print()`? | Fungsi API Frontend | Endpoint Backend & Metode | Header `Content-Disposition` Backend | Parameter `output_format` / `preview` | Sifat Endpoint (Read-Only vs Audit/`print_count`) | Pasangan `-preview` vs `-print` |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `NeracaPage.jsx` | Utama | `🖨️ Cetak` (baris 66)<br>`📄 Unduh PDF Resmi` (baris 67-69) | **Ya** (baris 42-44, 66) | `downloadNeracaPdf(filter)` (`reports.js:39-43`) -> `downloadFile` | `GET /api/reports/pdf/balance-sheet` (`report_pdf_api.py:230-324`) | `attachment; filename="neraca-{end_date}.pdf"` | Tidak ada (`render_business_document(..., output_format="PDF", preview=False, copy_no=1)`) | **100% Read-Only** (tanpa `write_audit` / `print_count`) | Tidak ada (murni laporan) |
| 2a | `LabaRugiPage.jsx` | Tab 1 (`entity`) | `🖨️ Cetak` (baris 148)<br>`📄 Unduh PDF Resmi` (baris 149-151) | **Ya** (baris 131-133, 148) | `downloadLabaRugiPdf(filter)` (`reports.js:28-32`) -> `downloadFile` | `GET /api/reports/pdf/profit-loss` (`report_pdf_api.py:165-228`) | `attachment; filename="laba-rugi-{start_date}-{end_date}.pdf"` | Tidak ada (`render_business_document(..., output_format="PDF", preview=False, copy_no=1)`) | **100% Read-Only** (tanpa `write_audit` / `print_count`) | Tidak ada (murni laporan) |
| 2b | `LabaRugiPage.jsx` | Tab 2 (`project`) | `📄 Unduh PDF Resmi` (baris 154-158, header)<br>`📄 Cetak Laporan PDF` (baris 387-393, selector card) | **Tidak** (Tab `project` tidak memanggil `window.print()`) | `downloadProjectProfitabilityPdf(selectedProject)` (`reports.js:111-112`) -> `downloadFile` | `GET /api/reports/project-profitability/{cost_center}/pdf` (`project_profitability_api.py:392-503`) | `inline; filename=Laba_Rugi_Proyek_{kode}.pdf` | Tidak ada (`render_business_document(doc_payload)`) | **100% Read-Only** (tanpa `write_audit` / `print_count`) | Tidak ada (murni laporan) |
| 3 | `TrialBalancePage.jsx` | Utama | `🖨️ Cetak` (baris 70-72)<br>`📄 Unduh PDF Resmi` (baris 73-75) | **Ya** (baris 45-47, 70) | `downloadTrialBalancePdf({ tahun: year, bulan: month })` (`reports.js:45-49`) -> `downloadFile` | `GET /api/reports/pdf/trial-balance` (`report_pdf_api.py:105-163`) | `attachment; filename="trial-balance-{start_date}-{end_date}.pdf"` | Tidak ada (`render_business_document(..., output_format="PDF", preview=False, copy_no=1)`) | **100% Read-Only** (tanpa `write_audit` / `print_count`) | Tidak ada (murni laporan) |
| 4 | `BukuBesarPage.jsx` | Utama (Anak & Induk) | `🖨️ Cetak Layar` (baris 272-274)<br>`📄 Unduh PDF Resmi` (baris 275-277, disabled jika `isHeaderMode`) | **Ya** (`handlePrintFull`: set `pageSize=0` lalu `window.print()`, baris 142-149) | `downloadBukuBesarPdf(filter.coa_kode, year, month)` (`reports.js:56-61`) -> `downloadFile` | `GET /api/reports/pdf/general-ledger` (`report_pdf_api.py:326-387`) | `attachment; filename="general-ledger-{coa_kode}-{start_date}-{end_date}.pdf"` | Tidak ada (`render_business_document(..., output_format="PDF", preview=False, copy_no=1)`) | **100% Read-Only** (tanpa `write_audit` / `print_count`) | Tidak ada (murni laporan) |
| 5 | `SaldoAwalPage.jsx` | Utama | `📄 Ekspor Saldo Awal` (baris 430-436) | **Tidak** | `exportMasterDataPdf('saldo-awal')` (`reports.js:105-106`) -> `downloadFile` | `GET /api/reports/pdf/master-data/{domain}` (`report_pdf_api.py:2238-2302`) | `inline; filename="{domain}-list{ext}"` | Ada `output_format: str = "PDF"` (`preview=True, copy_no=0`) | **100% Read-Only** (tanpa `write_audit` / `print_count`) | Tidak ada (murni daftar master) |
| 6 | `UpahLapanganPage.jsx` (**FROZEN**) | Detail Modal (`detailOpen`) & Create Modal | `Print Layar (Rekap)` (baris 741-744)<br>`Cetak Slip Resmi (PDF)` (baris 745-759, disabled jika `Draft`)<br>*(Modal non-PDF: tombol ikon `Lihat Slip Pekerja` baris 855 & `📄 Slip` baris 1347 -> modal `Slip & Counter Audit`)* | **Ya** (baris 741 `window.print()` mencetak `#print-recap-container`) | `postDownloadFile('/payroll/upah/' + kode + '/slip-print', ...)` (`UpahLapanganPage.jsx:748`) | **Dipanggil sekarang:** `POST /api/payroll/upah/{kode}/slip-print` (`pdf_api_router.py:224-286`)<br>**Tersedia di backend (belum dipanggil FE):** `GET /api/payroll/upah/{kode}/print` (`pdf_api_router.py:202-221`) | `slip-print`: `attachment; filename=slip_upah_{kode}.pdf`<br>`/print`: `inline; filename=slip_upah_{kode}.pdf` | `slip-print`: `output_format: str = "PDF"`<br>`/print`: tidak ada (selalu PDF inline) | **`slip-print`: AUDIT-WRITE (`render_and_record_document` -> naikkan `copy_no`, catat `document_prints`, tolak Draft/Void 409)**<br>**`GET /upah/{kode}/print`: 100% Read-Only** (Draft diberi watermark `DRAFT — BUKAN BUKTI SAH`) | **ADA pasangan di backend:**<br>Preview: `GET /api/payroll/upah/{kode}/print`<br>Official print: `POST /api/payroll/upah/{kode}/slip-print` |
| 7 | `KasKecilLaporanPage.jsx` (**FROZEN**) | Utama | `📄 Unduh PDF` (baris 191-198)<br>`📊 Unduh Excel` (baris 199-206, ekspor `.xlsx`) | **Tidak** | `downloadFile('/reports/kaskecil/' + kind + '?' + reportQuery(), ...)` (`KasKecilLaporanPage.jsx:76-79`) | `GET /api/reports/kaskecil/pdf` (`reports_api.py:815-837`)<br>`GET /api/reports/kaskecil/excel` (`reports_api.py:840-849`) | `/pdf`: `inline` (jika `preview=True`) atau `attachment` (jika `preview=False`) | `/pdf`: `preview: bool = Query(True)` (`copy_no=0 if preview else 1`) | **100% Read-Only** (tanpa `write_audit` / `print_count`) | Parameter `preview=true/false` pada 1 endpoint `GET` |

### C. Temuan Kritis & Catatan Teknis Tambahan dari Observasi
1. **Temuan Kritis #1 — `UpahLapanganPage.jsx` langsung memanggil endpoint bermutasi audit (`POST .../slip-print`):**
   - Di `UpahLapanganPage.jsx:748`, tombol `Cetak Slip Resmi (PDF)` langsung memanggil `postDownloadFile('/payroll/upah/${kode}/slip-print', ...)`.
   - Di `payroll\routes\pdf_api_router.py:224-286`, `POST /upah/{kode}/slip-print` memanggil `render_and_record_document(...)` yang mengunci dan menaikkan `copy_no` di tabel audit cetak (`document_prints`) serta menyisipkan watermark `COPY / REPRINT` pada cetakan ke-2 dst.
   - Di file yang sama (`pdf_api_router.py:202-221`), **sudah tersedia** endpoint `GET /api/payroll/upah/{kode}/print` yang 100% *read-only* (mengembalikan PDF inline, memberi watermark `DRAFT — BUKAN BUKTI SAH` jika Draft, dan tidak mencatat audit cetak).
   - **Implikasi Desain:** Jika pratinjau *screen-first* di `UpahLapanganPage.jsx` memanggil `POST .../slip-print` saat modal dibuka, `copy_no` akan terbakar sebelum pengguna mencetak/mengunduh resmi! Pratinjau wajib mengambil PDF dari `GET /payroll/upah/{kode}/print`, dan hanya memanggil `POST /payroll/upah/{kode}/slip-print` ketika pengguna secara eksplisit menekan tombol cetak/unduh resmi di dalam modal pratinjau (dan tombol resmi tersebut tetap nonaktif untuk status `Draft`/`Void`).
2. **Temuan #2 — Pemanggil lain fungsi `exportMasterDataPdf` di `reports.js`:**
   - Hasil `Select-String` membuktikan `exportMasterDataPdf` dipakai oleh **10 halaman** (`AsetDaftarPage`, `BankAccountsPage`, `ClientsProjectsPage` [2x], `COAPage`, `EmployeesPage`, `InventoryItemsPage`, `LaborGroupsPage`, `SaldoAwalPage`, `VendorsPage`, `WorkersPage`).
   - Karena itu, `exportMasterDataPdf` di `reports.js` **jangan diubah kontraknya secara sepihak** untuk halaman di luar ruang lingkup UI-3A; tambahkan fungsi baru (misal `fetchMasterDataPdfBlob(domain)`) atau helper preview khusus tanpa mematahkan 9 pemanggil master data lain.
3. **Temuan #3 — Inkonsistensi minor parameter filter pada `BukuBesarPage.jsx` & `SaldoAwalPage.jsx` (Catatan Observasi, di luar modifikasi GL/DDL):**
   - `BukuBesarPage.jsx:155-157` hanya mengambil `year` dan `month` dari `filter.start_date` saat memanggil `downloadBukuBesarPdf(filter.coa_kode, year, month)`, bukan rentang `start_date`..`end_date`.
   - `SaldoAwalPage.jsx:432` memanggil `exportMasterDataPdf('saldo-awal')` tanpa parameter `periode`, dan `report_pdf_api.py:2220-2235, 2268` mengambil seluruh baris `saldo_awal` untuk `branch_id` tanpa filter `periode`.
4. **Temuan #4 — Opsi `0 Perubahan Backend` terpenuhi 100%:**
   - Seluruh 7 endpoint backend sudah menghasilkan `application/pdf` via GET (termasuk `GET /api/payroll/upah/{kode}/print` untuk pratinjau slip upah).
   - Karena browser tidak menghormati header `Content-Disposition: attachment` pada permintaan `fetch()`, helper `fetchPdfBlob` di `client.js` dapat membaca `Blob` PDF dari endpoint GET yang ada (termasuk yang `Content-Disposition: attachment` seperti `/trial-balance`, `/profit-loss`, `/balance-sheet`, `/general-ledger`) dan menampilkannya di modal pratinjau lewat `URL.createObjectURL(blob)`!

---

## 5. Analisis Opsi Desain *Screen-First* (Area D & E)

### Opsi A (Direkomendasikan): Komponen Reusable `PdfPreviewModal.jsx` Berbasis Blob + `<iframe>` (0 Perubahan Backend)
1. **Lapisan API (`frontend-v2\src\api\client.js` + `reports.js`):**
   - Tambahkan helper `fetchPdfBlob(path)` di `client.js` (meniru mekanisme auth `Bearer`, `X-Device-Id`, `credentials: 'include'`, refresh token `401` sekali, dan error parsing fail-closed dari `saveDownloadResponse`/`_apiCallInner`) yang mengembalikan `{ blob, blobUrl, filename }` tanpa memicu `a.click()`.
   - Tambahkan helper `fetch*PdfBlob` di `reports.js` (`fetchNeracaPdfBlob`, `fetchLabaRugiPdfBlob`, `fetchProjectProfitabilityPdfBlob`, `fetchTrialBalancePdfBlob`, `fetchBukuBesarPdfBlob`, `fetchMasterDataPdfBlob`) tanpa mengubah atau menghapus fungsi `download*Pdf` / `exportMasterDataPdf` yang ada (menjaga kompatibilitas penuh pemanggil di luar UI-3A seperti 9 halaman master data).
   - Tambahkan helper `saveBlobDownload(blob, filename)` di `client.js` untuk mengunduh dari Blob yang sudah dimuat (untuk 6 laporan read-only, tidak perlu hit server dua kali!).
2. **Komponen UI Baru (`frontend-v2\src\components\PdfPreviewModal.jsx`):**
   - Memakai `<Modal size="full" fullHeight={true} closeOnBackdrop={false}>` (`Modal.jsx:6-100`) sesuai konvensi `PurchaseDisbursementPreviewModal.jsx` dan `CashDocumentPreviewModal.jsx`, memakai token CSS `--color-*`.
   - Menampilkan state loading, pesan error *fail-closed* yang jelas, serta `<iframe ref={iframeRef} src={blobUrl} className="w-full h-full flex-1 rounded border border-[var(--color-border)] bg-white" title={title} />`.
   - Footer menyediakan tombol:
     - `Tutup` (menutup modal & wajib memanggil `URL.revokeObjectURL(blobUrl)` pada cleanup/close agar bebas kebocoran memori).
     - `🖨️ Cetak` (untuk laporan read-only: memanggil `iframeRef.current?.contentWindow?.print()`, dengan fallback instruksi jika browser memblokir print frame).
     - `⬇ Unduh PDF` (untuk laporan read-only: memicu `saveBlobDownload(blob, filename)` secara sadar oleh user; untuk `UpahLapanganPage.jsx`: memanggil `postDownloadFile('/payroll/upah/${kode}/slip-print', ...)` agar audit trail `render_and_record_document` tetap tercatat persis saat unduh/cetak resmi, dan dinonaktifkan bila status `Draft`/`Void`).
3. **Keterkaitan 7 Halaman Target:**
   - `NeracaPage.jsx`, `LabaRugiPage.jsx` (kedua tombol di Tab `entity` dan Tab `project`), `TrialBalancePage.jsx`, `BukuBesarPage.jsx`, `SaldoAwalPage.jsx`, `KasKecilLaporanPage.jsx`: tombol PDF membuka `PdfPreviewModal` via `fetchPdfBlob` (tombol `Unduh Excel` di `KasKecilLaporanPage.jsx` tetap download `.xlsx`, tombol `window.print()` eksisting tetap dipertahankan).
   - `UpahLapanganPage.jsx`: tombol `Cetak Slip Resmi (PDF)` membuka `PdfPreviewModal` dengan sumber pratinjau `GET /payroll/upah/{kode}/print` (read-only, aman untuk Draft/Posted), dan aksi resmi di footer modal memicu `POST /payroll/upah/{kode}/slip-print` (hanya jika bukan Draft/Void).

### Opsi B (Tidak Direkomendasikan untuk UI-3A): Pratinjau HTML (`output_format="HTML"`) dari Backend
- Membutuhkan perubahan backend pada `routes\report_pdf_api.py` (4 endpoint: `trial-balance`, `profit-loss`, `balance-sheet`, `general-ledger` belum menerima parameter `output_format`), `routes\project_profitability_api.py` (belum menerima `output_format`), dan `payroll\routes\pdf_api_router.py` (`/upah/{kode}/print` hanya menghasilkan bytes PDF via `generate_payslip_pdf`).
- Menyentuh 4 berkas backend berstatus `[FULL FROZEN FILE]` dan menambah risiko regresi `render_business_document` / `index.css` `@media print`.

### Daftar Eksplisit Berkas `FROZEN` yang Membutuhkan Otorisasi Pemilik untuk Eksekusi UI-3A
Jika memilih **Opsi A**:
1. **Backend (0 berkas disentuh):** Tidak ada berkas backend `FROZEN` yang perlu diubah.
2. **Frontend `FROZEN` yang perlu izin eksplisit pemilik sebelum modifikasi:**
   - [UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx) (`frozen_list.txt` baris 22, header baris 12 `[FULL FROZEN FILE]`)
   - [KasKecilLaporanPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKecilLaporanPage.jsx) (`frozen_list.txt` baris 90)
   - *(Opsional jika menambah helper di `payroll.js` alih-alih impor `fetchPdfBlob` langsung di `UpahLapanganPage.jsx`)*: [payroll.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/payroll.js) (`frozen_list.txt` baris 49, header baris 1 `[FULL FROZEN FILE]`).
