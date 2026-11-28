# Eksekusi Tahap 3 — Sub-Wave UI-3A (`coffeecoGL`)

**Target:** Pratinjau Cetak *Screen-First* (`PdfPreviewModal.jsx` + `fetchPdfBlob`) Mengganti *Forced PDF Download* pada 7 Halaman Laporan (`F-05A-15` & `F-05B-15`).  
**Rancangan Disahkan Pemilik:** Opsi A — 100% Frontend (0 Perubahan Backend, 0 DDL).

---

## 1. Indeks 3 Berkas Laporan Eksekusi UI-3A

| Berkas | Klaim yang Dibuktikan |
|---|---|
| [00_ringkasan_eksekusi_ui_3a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_3a/00_ringkasan_eksekusi_ui_3a.md) | Bukti Uji Kesetaraan (`client.js`, `reports.js`, `PdfPreviewModal.jsx`), Gerbang Keselamatan Awal & Akhir (SHA-256 DB produksi, `IsReadOnly`, `git status --short`, `git diff --stat`), Matriks Foto Sebelum vs Foto Sesudah untuk 7 halaman target, serta output mentah utuh `Select-String` Foto Sebelum/Sesudah, verifikasi ekspor `reports.js`, dan `npm --prefix frontend-v2 run build`. |
| [01_lampiran_api_modal_ui_3a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_3a/01_lampiran_api_modal_ui_3a.md) | Isi akhir file VERBATIM bernomor baris eksak pada `frontend-v2\src\api\client.js` (baris 305–470), `frontend-v2\src\api\reports.js` (baris 1–249), dan `frontend-v2\src\components\PdfPreviewModal.jsx` (utuh baris 1–208). |
| [02_lampiran_kode_7_pages_ui_3a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_3a/02_lampiran_kode_7_pages_ui_3a.md) | Isi akhir file VERBATIM bernomor baris eksak pada seluruh blok yang diubah di 7 halaman target: `NeracaPage.jsx`, `LabaRugiPage.jsx`, `TrialBalancePage.jsx`, `BukuBesarPage.jsx`, `SaldoAwalPage.jsx`, `KasKecilLaporanPage.jsx`, dan `UpahLapanganPage.jsx`. |

---

## 2. Bukti Uji Kesetaraan (`client.js`, `reports.js`, & `PdfPreviewModal.jsx`)

### A. Ekstraksi Helper Blob & Unduh di `frontend-v2\src\api\client.js`
- **Alasan Berubah:** Menghindari duplikasi logika penguraian header `Content-Disposition` dan penanganan error HTTP *fail-closed* antara `saveDownloadResponse` (jalur unduh lama) dan `fetchPdfBlob` / `saveBlobDownload` (jalur pratinjau *screen-first* baru).
- **Efek Akuntansi:** **Nol.** Tidak mengubah payload angka, query GL, tabel jurnal, maupun skema DDL; hanya memisahkan proses pengambilan `Blob` PDF dari tindakan pemicu unduh browser (`a.click()`).
- **Kontrak Pemanggil:**
  - `downloadFile` (`client.js:405-433`) dan `postDownloadFile` (`client.js:435-469`) mempertahankan signature, parameter default, penanganan `401` + `_performSilentRefresh()`, dan pemanggilan `saveDownloadResponse` yang identik.
  - `saveDownloadResponse` (`client.js:348-353`) kini memanggil `_assertBlobResponseOk`, `_extractDownloadFilename`, dan `saveBlobDownload`. Perubahan perilaku error hanya pada respons non-JSON/HTML gagal: `_assertBlobResponseOk` mengekstrak teks non-HTML atau mengembalikan `${fallbackMsg} (HTTP ${r.status})` alih-alih string `"{}"` saat JSON kosong.
  - `fetchPdfBlob` (`client.js:355-403`) mengirim `credentials: 'include'`, `Authorization: Bearer ...`, `X-Device-Id`, menangani `401` silent refresh sekali, memvalidasi `blob.size > 0`, dan mengembalikan `{ blob, filename, contentType }` tanpa memicu `a.click()`.
- **Sinkronisasi Perubahan:** Seluruh pemanggil `downloadFile` dan `postDownloadFile` di luar ruang lingkup tetap berfungsi tanpa perubahan; pemanggil baru di `reports.js`, `KasKecilLaporanPage.jsx`, `UpahLapanganPage.jsx`, dan `PdfPreviewModal.jsx` terkompilasi bersih pada `npm --prefix frontend-v2 run build`.

### B. Penambahan 6 Helper `fetch*PdfBlob` di `frontend-v2\src\api\reports.js`
- **Alasan Berubah:** Menyediakan fungsi pratinjau PDF untuk 5 halaman laporan terbuka (`NeracaPage`, `LabaRugiPage`, `TrialBalancePage`, `BukuBesarPage`, `SaldoAwalPage`) sambil mengekstrak `build*PdfSpec` agar URL dan nama file antara `download*` dan `fetch*PdfBlob` tunggal dan identik.
- **Efek Akuntansi:** **Nol.** Path URL, query string, dan nama file keluaran 100% identik dengan fungsi `download*` eksisting.
- **Kontrak Pemanggil:** Seluruh 6 fungsi lama (`downloadLabaRugiPdf`, `downloadNeracaPdf`, `downloadTrialBalancePdf`, `downloadBukuBesarPdf`, `exportMasterDataPdf`, `downloadProjectProfitabilityPdf`) dipertahankan dengan nama, parameter, dan return value `downloadFile(...)` yang identik sehingga 9 halaman master data lain di luar UI-3A (seperti `VendorsPage`, `WorkersPage`, `COAPage`, dll.) tidak terdampak.
- **Sinkronisasi Perubahan:** Terverifikasi oleh output `Select-String` pada `reports.js` (seluruh 6 fungsi lama + 6 fungsi baru diekspor) dan build Vite exit code 0.

### C. Komponen Reusable `PdfPreviewModal.jsx` & Pemisahan Audit Cetak (`UpahLapanganPage.jsx`)
- **Alasan Berubah:** Mengganti *forced PDF download* dengan modal pratinjau layar penuh (`size="full"`, `fullHeight={true}`) berbasis `URL.createObjectURL(blob)` + `<iframe>` + pelepasan memori `URL.revokeObjectURL`.
- **Efek Akuntansi & Audit Cetak:**
  - Untuk 6 halaman laporan *read-only*, modal memuat PDF via `GET` satu kali, menyediakan tombol `🖨️ Cetak` dari frame dan `⬇ Unduh PDF` dari Blob di memori (0 hit ulang ke server).
  - Untuk `UpahLapanganPage.jsx`, pratinjau menggunakan endpoint **read-only** `GET /payroll/upah/{kode}/print` (aman untuk Draft dengan watermark `DRAFT — BUKAN BUKTI SAH`, 0 mutasi `copy_no` / `document_prints`), `allowFramePrint={false}` agar cetak resmi tidak memintas audit trail, serta `onOfficialDownload` memanggil `POST /payroll/upah/{kode}/slip-print` hanya saat pengguna menekan `⬇ Unduh Slip Resmi (PDF)` pada dokumen berstatus non-Draft/non-Void.
- **Sinkronisasi Perubahan:** Terintegrasi pada seluruh 7 halaman target UI-3A dan lulus `vite build`.

---

## 3. Gerbang Keselamatan Awal & Akhir

### A. Gerbang Keselamatan Awal & Cek `IsReadOnly` (Sebelum Modifikasi)
Perintah:
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status --short; @(
  "frontend-v2\src\pages\UpahLapanganPage.jsx",
  "frontend-v2\src\pages\KasKecilLaporanPage.jsx",
  "frontend-v2\src\api\client.js",
  "frontend-v2\src\api\reports.js",
  "frontend-v2\src\pages\NeracaPage.jsx",
  "frontend-v2\src\pages\LabaRugiPage.jsx",
  "frontend-v2\src\pages\TrialBalancePage.jsx",
  "frontend-v2\src\pages\BukuBesarPage.jsx",
  "frontend-v2\src\pages\SaldoAwalPage.jsx"
) | ForEach-Object { Get-Item $_ | Select-Object FullName, IsReadOnly, Length } | Format-Table -AutoSize
```

Output mentah utuh (Hash & `IsReadOnly`):
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
```text
FullName                                                                          IsReadOnly Length
--------                                                                          ---------- ------
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx         False  96377
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx      False  23758
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\client.js                      False  16977
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js                     False   6962
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx               False  11509
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx             False  42595
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx         False   5664
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx            False  20632
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx            False  25403
```

### B. Gerbang Keselamatan Akhir (Setelah Modifikasi & Build)
Perintah:
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status --short; git diff --stat
```

Output mentah utuh:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M TEMPLATES/slip_klip_nota_a5.html
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/cash.js
 M frontend-v2/src/api/client.js
 M frontend-v2/src/api/customer_dp.js
 M frontend-v2/src/api/enums.js
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/journal.js
 M frontend-v2/src/api/purchase.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/api/reports.js
 M frontend-v2/src/components/CashDocumentPreviewModal.jsx
 M frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SlipKlipPreviewModal.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/BukuBesarPage.jsx
 M frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/JournalPage.jsx
 M frontend-v2/src/pages/KasKecilLaporanPage.jsx
 M frontend-v2/src/pages/KasKeluarPage.jsx
 M frontend-v2/src/pages/LabaRugiPage.jsx
 M frontend-v2/src/pages/NeracaPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M frontend-v2/src/pages/SalesInvoicesPage.jsx
 M frontend-v2/src/pages/SalesPaymentsPage.jsx
 M frontend-v2/src/pages/TrialBalancePage.jsx
 M frontend-v2/src/pages/UpahLapanganPage.jsx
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
?? frontend-v2/src/components/PdfPreviewModal.jsx
?? frontend-v2/src/components/VoidReasonModal.jsx
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? frontend-v2/src/pages/RabRealizationReportPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
warning: in the working copy of 'TEMPLATES/slip_klip_nota_a5.html', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/App.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/api/enums.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/api/reports.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/components/CashDocumentPreviewModal.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/components/SlipKlipPreviewModal.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/data/menuModules.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/layouts/Sidebar.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/BukuBesarPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/CustomerDownPaymentsPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/InventoryMovementsPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/KasKecilLaporanPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/LabaRugiPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/NeracaPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/PurchaseInvoicesPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/SaldoAwalPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/TrialBalancePage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend-v2/src/pages/UpahLapanganPage.jsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/__init__.py', LF will be replaced by CRLF the next time Git touches it
 TEMPLATES/slip_klip_nota_a5.html                   |  19 +
 frontend-v2/src/App.jsx                            |   4 +
 frontend-v2/src/api/cash.js                        |   2 +
 frontend-v2/src/api/client.js                      | 108 +++-
 frontend-v2/src/api/customer_dp.js                 |   7 +-
 frontend-v2/src/api/enums.js                       |   7 +
 frontend-v2/src/api/inventory.js                   |  13 +
 frontend-v2/src/api/journal.js                     |   2 +
 frontend-v2/src/api/purchase.js                    |  14 +-
 frontend-v2/src/api/purchase_order.js              |   3 +
 frontend-v2/src/api/rab.js                         |  51 ++
 frontend-v2/src/api/reports.js                     | 102 +++-
 .../src/components/CashDocumentPreviewModal.jsx    |   9 +-
 .../PurchaseDisbursementPreviewModal.jsx           |  32 +-
 .../src/components/PurchaseVoucherPreviewModal.jsx |  22 +-
 .../src/components/SlipKlipPreviewModal.jsx        |  57 ++-
 frontend-v2/src/data/menuModules.js                |   2 +
 frontend-v2/src/data/sidebar.json                  |  28 ++
 frontend-v2/src/layouts/Sidebar.jsx                |   6 +-
 frontend-v2/src/pages/BukuBesarPage.jsx            |  36 +-
 frontend-v2/src/pages/CustomerDownPaymentsPage.jsx |  79 ++-
 frontend-v2/src/pages/InventoryMovementsPage.jsx   |  31 +-
 frontend-v2/src/pages/JournalPage.jsx              | 119 ++++-
 frontend-v2/src/pages/KasKecilLaporanPage.jsx      |  21 +-
 frontend-v2/src/pages/KasKeluarPage.jsx            |  98 +++-
 frontend-v2/src/pages/LabaRugiPage.jsx             |  64 ++-
 frontend-v2/src/pages/NeracaPage.jsx               |  29 +-
 frontend-v2/src/pages/PurchaseInvoicesPage.jsx     | 557 ++++++++++++++++++---
 frontend-v2/src/pages/PurchaseOrdersPage.jsx       |  91 +++-
 frontend-v2/src/pages/PurchasePaymentsPage.jsx     | 304 +++++++++--
 frontend-v2/src/pages/SaldoAwalPage.jsx            | 148 +++++-
 frontend-v2/src/pages/SalesInvoicesPage.jsx        |  56 ++-
 frontend-v2/src/pages/SalesPaymentsPage.jsx        |  59 ++-
 frontend-v2/src/pages/TrialBalancePage.jsx         |  30 +-
 frontend-v2/src/pages/UpahLapanganPage.jsx         |  44 +-
 routes/__init__.py                                 |  48 +-
 routes/customer_dp_api.py                          |  20 +-
 routes/purchase_api.py                             |  52 ++
 routes/report_pdf_api.py                           |   9 +
 routes/sales_api.py                                |  30 +-
 routes/transactions_api.py                         |  47 +-
 validation_engine/rules.py                         | 123 +++--
 42 files changed, 2177 insertions(+), 406 deletions(-)
```
Terbukti bila dibandingkan dengan `git status --short` awal: tepat **9 berkas eksisting** (`client.js`, `reports.js`, `NeracaPage.jsx`, `LabaRugiPage.jsx`, `TrialBalancePage.jsx`, `BukuBesarPage.jsx`, `SaldoAwalPage.jsx`, `KasKecilLaporanPage.jsx`, `UpahLapanganPage.jsx`) + **1 berkas baru** (`PdfPreviewModal.jsx`) yang bertambah/berubah di kode produksi, **0 berkas backend disentuh**, dan **0 skrip sementara tertinggal**.

---

## 4. Matriks Foto Sebelum vs Foto Sesudah (7 Halaman Target)

| Halaman | Foto Sebelum (Pemicu Unduh Langsung) | Foto Sesudah (*Screen-First* via `PdfPreviewModal`) | Pemisahan Read-Only vs Audit-Write & Kontrak Terjaga |
|---|---|---|---|
| `NeracaPage.jsx` | `handleDownloadPdf` -> `downloadNeracaPdf(filter)` -> `downloadFile` (`L49`, `L67-69`) | `setPdfPreviewOpen(true)` -> `PdfPreviewModal` -> `fetchNeracaPdfBlob(filter)` (`L56-58`, `L212-218`) | Tombol `🖨️ Cetak` (`window.print()`) tetap utuh (`L55`). Endpoint `GET /reports/pdf/balance-sheet` read-only. |
| `LabaRugiPage.jsx` (Tab `entity` & `project`) | Tab `entity`: `downloadLabaRugiPdf(filter)` (`L102`, `L149-151`)<br>Tab `project`: 2 tombol memanggil `downloadProjectProfitabilityPdf(selectedProject)` (`L115`, `L155`, `L390`) | Tab `entity`: `setPdfPreviewMode('entity')` -> `fetchLabaRugiPdfBlob(filter)` (`L124-126`, `L787`)<br>Tab `project`: kedua tombol memanggil `setPdfPreviewMode('project')` -> `fetchProjectProfitabilityPdfBlob(selectedProject)` (`L130-132`, `L362-367`, `L786`) | Tombol `🖨️ Cetak` Tab `entity` tetap utuh (`L123`). Kedua endpoint read-only. |
| `TrialBalancePage.jsx` | `handleDownloadPdf` -> `downloadTrialBalancePdf({ tahun: year, bulan: month })` (`L53`, `L73-75`) | `setPdfPreviewOpen(true)` -> `PdfPreviewModal` -> `fetchTrialBalancePdfBlob({ tahun: year, bulan: month })` (`L61-63`, `L136-142`) | Tombol `🖨️ Cetak` (`window.print()`) tetap utuh (`L58`). Endpoint `GET /reports/pdf/trial-balance` read-only. |
| `BukuBesarPage.jsx` | `handleDownloadPdf` -> `downloadBukuBesarPdf(filter.coa_kode, year, month)` (`L157`, `L275-277`) | `setPdfPreviewOpen(true)` -> `PdfPreviewModal` -> `fetchBukuBesarPdfBlob(filter.coa_kode, year, month)` (`L261-263`, `L476-486`) | Tombol `🖨️ Cetak Layar` (`handlePrintFull`) & logika header/child tetap utuh (`L258-261`, `isHeaderMode` tetap disabled). |
| `SaldoAwalPage.jsx` | Tombol `📄 Ekspor Saldo Awal` -> `exportMasterDataPdf('saldo-awal')` (`L430-436`) | Tombol `📄 Pratinjau PDF` -> `setPdfPreviewOpen(true)` -> `fetchMasterDataPdfBlob('saldo-awal')` (`L432`, `L626-632`) | Fitur UI-1B (Buka Kunci Saldo Awal, lock, edit, simpan batch) utuh; `exportMasterDataPdf` di `reports.js` tidak berubah untuk 9 pemanggil lain. |
| `KasKecilLaporanPage.jsx` [**FROZEN L90**] | `downloadReport('pdf')` -> `downloadFile('/reports/kaskecil/pdf?...', ...)` (`L76-79`, `L191-198`) | Tombol `📄 Pratinjau PDF` -> `setPdfPreviewOpen(true)` -> `fetchPdfBlob('/reports/kaskecil/pdf?...', ...)` (`L193-200`, `L546-555`) | Tombol `📊 Unduh Excel` (`downloadReport('excel')` -> `downloadFile` `.xlsx`) tetap berjalan persis seperti semula (`L76-79`, `L201-208`). |
| `UpahLapanganPage.jsx` [**FROZEN L22**] | Tombol `Cetak Slip Resmi (PDF)` -> langsung memanggil `postDownloadFile('/payroll/upah/${kode}/slip-print', ...)` (`L745-759`) | Tombol `Pratinjau & Cetak Slip (PDF)` -> `setSlipPdfPreviewOpen(true)` (`L747-755`):<br>• `loadPdf`: `fetchPdfBlob('/payroll/upah/${kode}/print', ...)` (**GET read-only**, 0 audit write, boleh dibuka saat Draft)<br>• `allowFramePrint={false}`<br>• `onOfficialDownload`: `postDownloadFile('/payroll/upah/${kode}/slip-print', ...)` (nonaktif jika Draft/Void) (`L1567-1593`) | `Batalkan Dokumen (VOID)`, `Print Layar (Rekap)` (`window.print()`), `#print-recap-container`, dan modal `Slip & Counter Audit` utuh. Pratinjau tidak pernah membakar `copy_no` / `document_prints`. |

---

## 5. Output Mentah Utuh Verifikasi

### A. Foto Sebelum `Select-String` pada 7 Halaman Target
Perintah:
```powershell
Select-String -Path @(
  "frontend-v2\src\pages\NeracaPage.jsx",
  "frontend-v2\src\pages\LabaRugiPage.jsx",
  "frontend-v2\src\pages\TrialBalancePage.jsx",
  "frontend-v2\src\pages\BukuBesarPage.jsx",
  "frontend-v2\src\pages\SaldoAwalPage.jsx",
  "frontend-v2\src\pages\UpahLapanganPage.jsx",
  "frontend-v2\src\pages\KasKecilLaporanPage.jsx"
) -Pattern "downloadNeracaPdf|downloadLabaRugiPdf|downloadProjectProfitabilityPdf|downloadTrialBalancePdf|downloadBukuBesarPdf|exportMasterDataPdf|downloadFile|postDownloadFile" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```
Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:6: import { getNeraca, downloadNeracaPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:49:       await downloadNeracaPdf(filter);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:5: import { getLabaRugi, downloadLabaRugiPdf, getProjectProfitability, downloadProjectProfitabilityPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:102:       await downloadLabaRugiPdf(filter);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:115:       await downloadProjectProfitabilityPdf(selectedProject);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:4: import { downloadTrialBalancePdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:53:       await downloadTrialBalancePdf({ tahun: year, bulan: month });
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:7: import { getBukuBesar, downloadBukuBesarPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:157:       await downloadBukuBesarPdf(filter.coa_kode, year, month);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:11: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:432:               await exportMasterDataPdf('saldo-awal');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:16: import { postDownloadFile } from '../api/client';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:748:                         await postDownloadFile(`/payroll/upah/${encodeURIComponent(detailData.kode)}/slip-print`, `slip_upah_${detailData.kode}.pdf`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:3: import { GET, downloadFile } from '../api/client';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:76:       await downloadFile(
```

### B. Foto Sesudah `Select-String` pada 7 Halaman Target
Perintah:
```powershell
Select-String -Path @(
  "frontend-v2\src\pages\NeracaPage.jsx",
  "frontend-v2\src\pages\LabaRugiPage.jsx",
  "frontend-v2\src\pages\TrialBalancePage.jsx",
  "frontend-v2\src\pages\BukuBesarPage.jsx",
  "frontend-v2\src\pages\SaldoAwalPage.jsx",
  "frontend-v2\src\pages\UpahLapanganPage.jsx",
  "frontend-v2\src\pages\KasKecilLaporanPage.jsx"
) -Pattern "downloadNeracaPdf|downloadLabaRugiPdf|downloadProjectProfitabilityPdf|downloadTrialBalancePdf|downloadBukuBesarPdf|exportMasterDataPdf|downloadFile|postDownloadFile|fetchNeracaPdfBlob|fetchLabaRugiPdfBlob|fetchProjectProfitabilityPdfBlob|fetchTrialBalancePdfBlob|fetchBukuBesarPdfBlob|fetchMasterDataPdfBlob|fetchPdfBlob|PdfPreviewModal" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```
Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:6: import { getNeraca, fetchNeracaPdfBlob } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:7: import PdfPreviewModal from '../components/PdfPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:212:       <PdfPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:217:         loadPdf={() => fetchNeracaPdfBlob(filter)}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:5: import { getLabaRugi, fetchLabaRugiPdfBlob, getProjectProfitability, fetchProjectProfitabilityPdfBlob } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:7: import PdfPreviewModal from '../components/PdfPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:771:       <PdfPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:786:             ? fetchProjectProfitabilityPdfBlob(selectedProject)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:787:             : fetchLabaRugiPdfBlob(filter)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:4: import { fetchTrialBalancePdfBlob } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:5: import PdfPreviewModal from '../components/PdfPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:136:       <PdfPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:141:         loadPdf={() => fetchTrialBalancePdfBlob({ tahun: year, bulan: month })}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:7: import { getBukuBesar, fetchBukuBesarPdfBlob } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:9: import PdfPreviewModal from '../components/PdfPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:476:       <PdfPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:484:           return fetchBukuBesarPdfBlob(filter.coa_kode, year, month);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:11: import { fetchMasterDataPdfBlob } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:12: import PdfPreviewModal from '../components/PdfPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:626:       <PdfPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:631:         loadPdf={() => fetchMasterDataPdfBlob('saldo-awal')}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:16: import { fetchPdfBlob, postDownloadFile } from '../api/client';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:17: import PdfPreviewModal from '../components/PdfPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:1567:       <PdfPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:1572:         loadPdf={() => fetchPdfBlob(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:1578:           await postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:3: import { GET, downloadFile, fetchPdfBlob } from '../api/client';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:8: import PdfPreviewModal from '../components/PdfPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:78:       await downloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:546:       <PdfPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:551:         loadPdf={() => fetchPdfBlob(
```

### C. Verifikasi Ekspor `frontend-v2\src\api\reports.js`
Perintah:
```powershell
Select-String -Path "frontend-v2\src\api\reports.js" -Pattern "^export const " | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```
Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:18: export const getTrialBalance = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:23: export const getLabaRugi = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:37: export const downloadLabaRugiPdf = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:42: export const fetchLabaRugiPdfBlob = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:47: export const getNeraca = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:61: export const downloadNeracaPdf = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:66: export const fetchNeracaPdfBlob = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:80: export const downloadTrialBalancePdf = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:85: export const fetchTrialBalancePdfBlob = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:90: export const getBukuBesar = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:105: export const downloadBukuBesarPdf = (coaKode, year, month = null) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:110: export const fetchBukuBesarPdfBlob = (coaKode, year, month = null) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:115: export const getKartuPiutang = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:120: export const downloadKartuPiutangPdf = (customerKode, startDate, endDate) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:125: export const getKartuHutang = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:130: export const downloadKartuHutangPdf = (vendorKode, startDate, endDate) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:135: export const getRekapPajak = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:140: export const getArusKas = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:145: export const downloadPayrollRekapGaji = (startDate, endDate) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:148: export const downloadPayrollBpjs = (startDate, endDate) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:151: export const downloadPayrollPph21 = (startDate, endDate) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:154: export const downloadPayrollKasbon = (endDate) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:162: export const exportMasterDataPdf = (domain) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:167: export const fetchMasterDataPdfBlob = (domain) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:172: export const getProjectProfitability = (costCenter) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:180: export const downloadProjectProfitabilityPdf = (costCenter) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:185: export const fetchProjectProfitabilityPdfBlob = (costCenter) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:190: export const getMaterialProcurementReport = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:199: export const downloadMaterialProcurementExcel = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:208: export const getPayrollTaxReport = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:217: export const downloadPayrollTaxCsv = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:227: export const downloadPayrollTaxPdf = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:237: export const downloadPayrollTaxExcel = (params = {}) => {
```

### D. Output Mentah Utuh `npm --prefix frontend-v2 run build`
Perintah:
```powershell
npm --prefix frontend-v2 run build
```
Output mentah utuh (exit code `0`):
```text
> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 922 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.32 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-blur-background-focus-DVvdrNgX.jpg     153.38 kB
dist/assets/image_20261119_155742-add-a-close-up-of-the-two-tea-cups-clinking-in-the-BGUsL9ZA.jpg                           180.93 kB
dist/assets/image_20261119_135924_1-C--wXhRF.jpg                                                                            229.12 kB
dist/assets/image_20261119_140131-DRowY6EB.jpg                                                                              244.62 kB
dist/assets/image_20261119_155742-CcxKzDaT.jpg                                                                              258.46 kB
dist/assets/image_20261119_231604-DEDlgsro.jpg                                                                              270.40 kB
dist/assets/image_20261119_140212-Dbx0Rvz6.jpg                                                                              280.40 kB
dist/assets/image_20261119_135924-p8XJzPX7.jpg                                                                              290.18 kB
dist/assets/image_20261119_141230-nxQJYz7e.jpg                                                                              316.87 kB
dist/assets/image_20261119_155617-CJ5asAqs.jpg                                                                              358.60 kB
dist/assets/image_20261119_135925-0j4B_fxR.jpg                                                                              370.02 kB
dist/assets/Gemini_Generated_Image_7d18m07d18m07d18-DAgsWxvy.jpg                                                            796.35 kB
dist/assets/login-scene-5-D8ZY47Qf.jpg                                                                                    1,871.23 kB
dist/assets/login-scene-4-CBt9snUZ.jpg                                                                                    2,375.77 kB
dist/assets/login-scene-2-BdnkPa_f.jpg                                                                                    2,386.32 kB
dist/assets/Gemini_Generated_Image_xx3iajxx3iajxx3i-EaplkFd4.jpg                                                          2,463.80 kB
dist/assets/ceplok-hero-DuhDSLPo.jpg                                                                                      2,529.57 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae-Cv1ifEqw.jpg                                                          2,584.23 kB
dist/assets/Gemini_Generated_Image_4t9qxd4t9qxd4t9q-JxWBsAtc.jpg                                                          2,589.74 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (1)-CRPWrYLQ.jpg                                                      2,591.98 kB
dist/assets/Gemini_Generated_Image_i2rb3fi2rb3fi2rb-DhL67wSK.jpg                                                          2,610.08 kB
dist/assets/login-scene-1-BUSTzPPg.jpg                                                                                    2,610.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (1)-DrhaJdqg.jpg                                                      2,626.07 kB
dist/assets/Gemini_Generated_Image_shneooshneooshne-BrWFnAHS.jpg                                                          2,722.60 kB
dist/assets/Gemini_Generated_Image_14ae3414ae3414ae (3)-Cv0Ng9ff.jpg                                                      2,723.31 kB
dist/assets/Gemini_Generated_Image_wq599lwq599lwq59-Bzg-GbP5.jpg                                                          2,748.14 kB
dist/assets/Gemini_Generated_Image_f5i4gxf5i4gxf5i4-CMEFi_Ts.jpg                                                          2,751.97 kB
dist/assets/Gemini_Generated_Image_kjn2jekjn2jekjn2-B9MzfYyQ.jpg                                                          2,753.67 kB
dist/assets/Gemini_Generated_Image_n7powmn7powmn7po-CCOchP6F.jpg                                                          2,768.29 kB
dist/assets/Gemini_Generated_Image_rjy3s1rjy3s1rjy3-D4MXQpNJ.jpg                                                          2,790.14 kB
dist/assets/Gemini_Generated_Image_45f41l45f41l45f4-DhQaKev5.jpg                                                          2,799.38 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex-CY_zQF22.jpg                                                          2,805.99 kB
dist/assets/Gemini_Generated_Image_f2jwvpf2jwvpf2jw-Dwfcrj3a.jpg                                                          2,813.20 kB
dist/assets/login-scene-6-CBw68QGL.jpg                                                                                    2,822.70 kB
dist/assets/login-scene-10-Dy2sFC1R.jpg                                                                                   2,842.29 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a-CHubcTjU.jpg                                                          2,847.54 kB
dist/assets/Gemini_Generated_Image_67ov9b67ov9b67ov-DN-dKxTR.jpg                                                          2,855.61 kB
dist/assets/Gemini_Generated_Image_86y5tn86y5tn86y5-Cd6am2ci.jpg                                                          2,880.40 kB
dist/assets/login-scene-11-DNimG9C_.jpg                                                                                   2,890.04 kB
dist/assets/login-scene-8-H4rZNB78.jpg                                                                                    2,898.98 kB
dist/assets/Gemini_Generated_Image_hi7o2zhi7o2zhi7o-9IdUXVd1.jpg                                                          2,901.85 kB
dist/assets/Gemini_Generated_Image_kd41qbkd41qbkd41-hmigp_Uz.jpg                                                          2,911.35 kB
dist/assets/Gemini_Generated_Image_4lwsvi4lwsvi4lws-CIhI2urR.jpg                                                          2,917.68 kB
dist/assets/Gemini_Generated_Image_psqxx3psqxx3psqx-B5X78vLT.jpg                                                          2,935.91 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (3)-B7jBbo2f.jpg                                                      2,940.98 kB
dist/assets/Gemini_Generated_Image_11qfs511qfs511qf-CzhZun0h.jpg                                                          2,963.26 kB
dist/assets/Gemini_Generated_Image_2wyofu2wyofu2wyo-fv0t1S1u.jpg                                                          2,963.45 kB
dist/assets/login-scene-9-BSBDNEYA.jpg                                                                                    2,969.15 kB
dist/assets/login-scene-7-CL_1lyEy.jpg                                                                                    2,978.26 kB
dist/assets/login-scene-14-CSyMCLU7.jpg                                                                                   2,989.72 kB
dist/assets/Gemini_Generated_Image_8ngi558ngi558ngi-y3MeJ3-W.jpg                                                          3,001.41 kB
dist/assets/Gemini_Generated_Image_wmm27qwmm27qwmm2-DSTp6vXc.jpg                                                          3,008.98 kB
dist/assets/Gemini_Generated_Image_k0euxuk0euxuk0eu-6Wsw9zHx.jpg                                                          3,012.27 kB
dist/assets/Gemini_Generated_Image_i30e3yi30e3yi30e-1aFkXj6O.jpg                                                          3,013.95 kB
dist/assets/Gemini_Generated_Image_b6tncub6tncub6tn-CIUirxlv.jpg                                                          3,019.83 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (3)-BGxpjiVO.jpg                                                      3,020.40 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (2)-D86UHTuC.jpg                                                      3,027.08 kB
dist/assets/Gemini_Generated_Image_6i57p36i57p36i57-BLph11iz.jpg                                                          3,029.11 kB
dist/assets/Gemini_Generated_Image_33y3kh33y3kh33y3-Czaf5bAS.jpg                                                          3,039.40 kB
dist/assets/Gemini_Generated_Image_110ain110ain110a (1)-1SaCqWLZ.jpg                                                      3,043.56 kB
dist/assets/login-scene-12-BQygVYiK.jpg                                                                                   3,053.37 kB
dist/assets/Gemini_Generated_Image_j3s41mj3s41mj3s4-iD9P9FEf.jpg                                                          3,065.96 kB
dist/assets/Gemini_Generated_Image_xffr7sxffr7sxffr-B0Kev4qZ.jpg                                                          3,066.83 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (3)-DmaG2FKm.jpg                                                      3,074.44 kB
dist/assets/Gemini_Generated_Image_uiex8puiex8puiex (1)-faTPFv-s.jpg                                                      3,088.02 kB
dist/assets/Gemini_Generated_Image_rbc9mlrbc9mlrbc9-Bs_X5VCa.jpg                                                          3,091.61 kB
dist/assets/login-scene-15-bEPuA9wp.jpg                                                                                   3,091.92 kB
dist/assets/Gemini_Generated_Image_r3ivmhr3ivmhr3iv-aorx-Wq2.jpg                                                          3,102.46 kB
dist/assets/Gemini_Generated_Image_l63eyrl63eyrl63e-qJU7Kk_1.jpg                                                          3,106.05 kB
dist/assets/Gemini_Generated_Image_4wshps4wshps4wsh-DDJINhJY.jpg                                                          3,109.84 kB
dist/assets/Gemini_Generated_Image_xvenraxvenraxven-CJMdIeBX.jpg                                                          3,112.43 kB
dist/assets/Gemini_Generated_Image_edqhk5edqhk5edqh-fpxYXUBK.jpg                                                          3,112.63 kB
dist/assets/Gemini_Generated_Image_ug55uuug55uuug55-DQeKA-wj.jpg                                                          3,135.22 kB
dist/assets/Gemini_Generated_Image_l3bjgil3bjgil3bj-C0kD-56s.jpg                                                          3,135.64 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js (2)-DntKRMlk.jpg                                                      3,149.93 kB
dist/assets/Gemini_Generated_Image_xk14qtxk14qtxk14-DiwEeODv.jpg                                                          3,154.55 kB
dist/assets/login-scene-3-olZkB6ZK.jpg                                                                                    3,156.06 kB
dist/assets/Gemini_Generated_Image_giialagiialagiia-BR8e-mho.jpg                                                          3,165.26 kB
dist/assets/Gemini_Generated_Image_gnegcjgnegcjgneg-DCvJn2U9.jpg                                                          3,173.66 kB
dist/assets/Gemini_Generated_Image_ossmr3ossmr3ossm-B92S-C0K.jpg                                                          3,180.01 kB
dist/assets/login-scene-13-Ciklg5MQ.jpg                                                                                   3,181.37 kB
dist/assets/Gemini_Generated_Image_zanrc7zanrc7zanr-Bil2eKvr.jpg                                                          3,205.89 kB
dist/assets/Gemini_Generated_Image_fb6x5bfb6x5bfb6x-C4y5bsES.jpg                                                          3,211.57 kB
dist/assets/Gemini_Generated_Image_yerri2yerri2yerr-DItGhknq.jpg                                                          3,215.85 kB
dist/assets/Gemini_Generated_Image_2qzwn02qzwn02qzw-BBtPrZkJ.jpg                                                          3,218.69 kB
dist/assets/Gemini_Generated_Image_mo9g68mo9g68mo9g-D9PawHaN.jpg                                                          3,228.88 kB
dist/assets/Gemini_Generated_Image_nag83bnag83bnag8-Bf1uqvTf.jpg                                                          3,232.96 kB
dist/assets/Gemini_Generated_Image_r64k74r64k74r64k-DEPigmp2.jpg                                                          3,236.67 kB
dist/assets/Gemini_Generated_Image_q0zlkqq0zlkqq0zl-bdFDtus4.jpg                                                          3,241.00 kB
dist/assets/Gemini_Generated_Image_mhvdymmhvdymmhvd-D24F-fJ3.jpg                                                          3,241.27 kB
dist/assets/Gemini_Generated_Image_cpnlm7cpnlm7cpnl-uW8CY7Is.jpg                                                          3,256.32 kB
dist/assets/Gemini_Generated_Image_8v6hu48v6hu48v6h-pmkpCq8Q.jpg                                                          3,260.96 kB
dist/assets/Gemini_Generated_Image_m1vbpqm1vbpqm1vb-jER1XtG-.jpg                                                          3,285.81 kB
dist/assets/Gemini_Generated_Image_os10s4os10s4os10-D_fLIU5J.jpg                                                          3,287.07 kB
dist/assets/Gemini_Generated_Image_vv2bb2vv2bb2vv2b-j54WYpod.jpg                                                          3,287.63 kB
dist/assets/Gemini_Generated_Image_8pn9ty8pn9ty8pn9-DzaCnjIy.jpg                                                          3,289.60 kB
dist/assets/Gemini_Generated_Image_g906ekg906ekg906-Dh6q4tVp.jpg                                                          3,299.43 kB
dist/assets/Gemini_Generated_Image_reutdpreutdpreut-D23FdAt5.jpg                                                          3,303.66 kB
dist/assets/Gemini_Generated_Image_2lzb4z2lzb4z2lzb-Cwtd3xgS.jpg                                                          3,314.68 kB
dist/assets/Gemini_Generated_Image_k4py6ik4py6ik4py-BrNR0FGV.jpg                                                          3,343.85 kB
dist/assets/Gemini_Generated_Image_h2fcsjh2fcsjh2fc-Hpu3imC5.jpg                                                          3,360.30 kB
dist/assets/Gemini_Generated_Image_1zoljg1zoljg1zol-DfMiiVS3.jpg                                                          3,366.31 kB
dist/assets/Gemini_Generated_Image_trug71trug71trug-Bt_sHFnL.jpg                                                          3,366.40 kB
dist/assets/Gemini_Generated_Image_rv695rrv695rrv69-DsCqWvnB.jpg                                                          3,370.70 kB
dist/assets/Gemini_Generated_Image_r9z7c8r9z7c8r9z7-DdXYXu_r.jpg                                                          3,384.55 kB
dist/assets/Gemini_Generated_Image_4ax6kv4ax6kv4ax6-ByucDtll.jpg                                                          3,385.84 kB
dist/assets/Gemini_Generated_Image_khdldwkhdldwkhdl-CGhSv22f.jpg                                                          3,386.63 kB
dist/assets/Gemini_Generated_Image_43pt0443pt0443pt-Bz-kt88q.jpg                                                          3,387.65 kB
dist/assets/Gemini_Generated_Image_u91hz6u91hz6u91h-D-ZrHLbH.jpg                                                          3,397.26 kB
dist/assets/Gemini_Generated_Image_u6jsjdu6jsjdu6js-BFmR_U8-.jpg                                                          3,398.97 kB
dist/assets/Gemini_Generated_Image_uqp3n7uqp3n7uqp3-C1DPx6zM.jpg                                                          3,406.17 kB
dist/assets/Gemini_Generated_Image_t5vwfbt5vwfbt5vw-CL47yFTC.jpg                                                          3,416.02 kB
dist/assets/Gemini_Generated_Image_2s1aay2s1aay2s1a-CaAriglQ.jpg                                                          3,442.26 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (2)-C1FKO6wm.jpg                                                      3,443.20 kB
dist/assets/Gemini_Generated_Image_28jldy28jldy28jl-CUqxOEj3.jpg                                                          3,444.25 kB
dist/assets/Gemini_Generated_Image_53l27253l27253l2-CWC5nn7w.jpg                                                          3,454.06 kB
dist/assets/Gemini_Generated_Image_q129yyq129yyq129-1sLlwad-.jpg                                                          3,454.97 kB
dist/assets/Gemini_Generated_Image_2ntxym2ntxym2ntx-5bdhLJWk.jpg                                                          3,461.98 kB
dist/assets/Gemini_Generated_Image_tjpvgwtjpvgwtjpv-D9nBLRRT.jpg                                                          3,465.89 kB
dist/assets/Gemini_Generated_Image_6hzzxp6hzzxp6hzz-BylStLB_.jpg                                                          3,471.47 kB
dist/assets/Gemini_Generated_Image_ytf2v0ytf2v0ytf2-y8sPUbVR.jpg                                                          3,471.91 kB
dist/assets/Gemini_Generated_Image_yk837syk837syk83-BC6alKO9.jpg                                                          3,495.68 kB
dist/assets/Gemini_Generated_Image_gxuqn0gxuqn0gxuq-ns_cf9tI.jpg                                                          3,511.80 kB
dist/assets/Gemini_Generated_Image_cao49tcao49tcao4-DCT041AN.jpg                                                          3,525.49 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl-DAIMW5RV.jpg                                                          3,530.73 kB
dist/assets/Gemini_Generated_Image_93beyo93beyo93be-BFjKakrJ.jpg                                                          3,537.06 kB
dist/assets/Gemini_Generated_Image_bl2llnbl2llnbl2l-DxJLRkO3.jpg                                                          3,544.19 kB
dist/assets/Gemini_Generated_Image_fyplxafyplxafypl (1)-DFmGU1fk.jpg                                                      3,553.62 kB
dist/assets/Gemini_Generated_Image_rgp4gkrgp4gkrgp4-DCo46Lqk.jpg                                                          3,554.52 kB
dist/assets/Gemini_Generated_Image_xifu9jxifu9jxifu-NWGVECc4.jpg                                                          3,562.21 kB
dist/assets/Gemini_Generated_Image_b6jl3ab6jl3ab6jl-HnJ3ep7L.jpg                                                          3,571.77 kB
dist/assets/Gemini_Generated_Image_nn3qmfnn3qmfnn3q-BFqLAFES.jpg                                                          3,587.25 kB
dist/assets/Gemini_Generated_Image_tzuc74tzuc74tzuc-L7FTmIij.jpg                                                          3,593.64 kB
dist/assets/Gemini_Generated_Image_pz3f1ipz3f1ipz3f-BaqVdL8f.jpg                                                          3,599.00 kB
dist/assets/Gemini_Generated_Image_ylvxm1ylvxm1ylvx-TDOHJBQV.jpg                                                          3,603.35 kB
dist/assets/Gemini_Generated_Image_hliv7bhliv7bhliv-C16YzIwO.jpg                                                          3,608.80 kB
dist/assets/Gemini_Generated_Image_6wfejd6wfejd6wfe-dcdpU0sw.jpg                                                          3,611.49 kB
dist/assets/Gemini_Generated_Image_mmg1rrmmg1rrmmg1-CKZNzZbv.jpg                                                          3,650.24 kB
dist/assets/Gemini_Generated_Image_79xwaf79xwaf79xw-DeYY4xZj.jpg                                                          3,656.78 kB
dist/assets/Gemini_Generated_Image_j2g7epj2g7epj2g7-DIt0AePF.jpg                                                          3,659.15 kB
dist/assets/Gemini_Generated_Image_k6hyxzk6hyxzk6hy-B-_EQSdn.jpg                                                          3,676.34 kB
dist/assets/Gemini_Generated_Image_skk11uskk11uskk1-CiE8m0jU.jpg                                                          3,677.91 kB
dist/assets/Gemini_Generated_Image_ebfbnpebfbnpebfb-DYdnD-AD.jpg                                                          3,682.23 kB
dist/assets/Gemini_Generated_Image_casrhwcasrhwcasr-DIfCD6QW.jpg                                                          3,684.68 kB
dist/assets/Gemini_Generated_Image_idtxggidtxggidtx-Cd2HRhb0.jpg                                                          3,688.87 kB
dist/assets/Gemini_Generated_Image_scxbvhscxbvhscxb-BZ1NMEpW.jpg                                                          3,689.73 kB
dist/assets/Gemini_Generated_Image_cu3fwxcu3fwxcu3f-31gcs4zj.jpg                                                          3,691.79 kB
dist/assets/Gemini_Generated_Image_vf0h93vf0h93vf0h-CvF_5lGs.jpg                                                          3,696.53 kB
dist/assets/Gemini_Generated_Image_iwvvbniwvvbniwvv-DZi33tEH.jpg                                                          3,704.29 kB
dist/assets/Gemini_Generated_Image_51pwor51pwor51pw-DYov8K10.jpg                                                          3,721.75 kB
dist/assets/Gemini_Generated_Image_qf1wy5qf1wy5qf1w-Cf5WYJGO.jpg                                                          3,728.59 kB
dist/assets/Gemini_Generated_Image_22c47s22c47s22c4-DZVEmvms.jpg                                                          3,742.48 kB
dist/assets/Gemini_Generated_Image_gdyepegdyepegdye-BGr29QQv.jpg                                                          3,745.38 kB
dist/assets/Gemini_Generated_Image_fzad8vfzad8vfzad-Bf6znfxu.jpg                                                          3,801.44 kB
dist/assets/Gemini_Generated_Image_e1b7m1e1b7m1e1b7-BRCu2LSH.jpg                                                          3,807.49 kB
dist/assets/Gemini_Generated_Image_938rdg938rdg938r-Bc1ux2sI.jpg                                                          3,818.18 kB
dist/assets/Gemini_Generated_Image_7552217552217552-DxooVSxd.jpg                                                          3,851.72 kB
dist/assets/Gemini_Generated_Image_2xvldg2xvldg2xvl-DOji-qG3.jpg                                                          3,896.05 kB
dist/assets/Gemini_Generated_Image_vlvft2vlvft2vlvf-CyIOg0iv.jpg                                                          3,906.62 kB
dist/assets/Gemini_Generated_Image_dfn2qodfn2qodfn2-B9hfNrx-.jpg                                                          3,920.09 kB
dist/assets/Gemini_Generated_Image_nk607vnk607vnk60-DYNcI-aG.jpg                                                          3,959.11 kB
dist/assets/Gemini_Generated_Image_uwi0hiuwi0hiuwi0-CcyOtQj8.jpg                                                          3,977.08 kB
dist/assets/Gemini_Generated_Image_nou01nou01nou01n-DospFZw7.jpg                                                          3,982.30 kB
dist/assets/Gemini_Generated_Image_g4nmlqg4nmlqg4nm-Dk4O8v7r.jpg                                                          3,982.37 kB
dist/assets/Gemini_Generated_Image_n7ptk9n7ptk9n7pt-Cc8AqvKG.jpg                                                          3,983.99 kB
dist/assets/Gemini_Generated_Image_nuu0o1nuu0o1nuu0-CRO_wSQB.jpg                                                          3,989.29 kB
dist/assets/Gemini_Generated_Image_stk6j0stk6j0stk6-aiyXo8d-.jpg                                                          3,993.49 kB
dist/assets/Gemini_Generated_Image_skxlh0skxlh0skxl-DOzF3nPA.jpg                                                          4,025.78 kB
dist/assets/Gemini_Generated_Image_6yxw036yxw036yxw-DE1AvwGb.jpg                                                          4,034.25 kB
dist/assets/Gemini_Generated_Image_txijxitxijxitxij-DEuZ6RHz.jpg                                                          4,083.58 kB
dist/assets/Gemini_Generated_Image_q2r8f7q2r8f7q2r8-ClEuY2di.png                                                         12,703.89 kB
dist/assets/index-MXqii6AQ.css                                                                                              216.07 kB │ gzip:  29.06 kB
dist/assets/index-COE4JmSH.js                                                                                             2,995.29 kB │ gzip: 666.10 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 3.76s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 2.5s of this 3.7s build (66%).
The slowest callbacks, timed inside each callback (the wait before a callback starts is excluded, the time it awaits is included):
  - plugin vite:prepare-out-dir renderStart (34%, 1.3s, 1 call)
Additional callback time came from the callbacks below and from callbacks under 1s.
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (174 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```

---

## 6. Instruksi Kunci Ulang Berkas `FROZEN` (Jalankan Manual)
Karena perintah OS penguncian berkas berada di luar batas eksekusi agen, kunci kembali 2 berkas `FROZEN` yang telah dimodifikasi melalui skrip resmi proyek:
```bat
01_LOCK_AI.bat
```
Run this manually and paste the output if verification is needed.
