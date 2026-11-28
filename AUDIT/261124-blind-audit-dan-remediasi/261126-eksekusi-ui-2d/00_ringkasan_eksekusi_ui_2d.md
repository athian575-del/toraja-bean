# Ringkasan Eksekusi Tahap 3 — Sub-Wave UI-2D

**Target:** Penggantian `window.confirm` polos dengan Modal Konfirmasi & Alasan Void O2C pada `SalesInvoicesPage.jsx`, `SalesPaymentsPage.jsx`, dan `CustomerDownPaymentsPage.jsx`, komponen reusable `VoidReasonModal.jsx`, klien API `purchase.js` & `customer_dp.js`, serta penyimpanan alasan void pada `routes\sales_api.py` & `routes\customer_dp_api.py`.

---

## 1. Indeks 3 Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Klaim Utama yang Dibuktikan |
|---|---|
| [00_ringkasan_eksekusi_ui_2d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2d/00_ringkasan_eksekusi_ui_2d.md) | Bukti Uji Kesetaraan (`VoidReasonModal.jsx` & `_normalize_void_reason`), Gerbang Keselamatan Awal & Akhir (SHA-256 DB, `git status --short`, `git diff --stat`, 0 skrip sementara), Matriks Foto Sebelum vs Sesudah, serta output mentah utuh Foto Sebelum, Verifikasi Python Terisolasi, `Select-String`, `vite build`, dan `pytest` 2 suite. |
| [01_lampiran_kode_backend_ui_2d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2d/01_lampiran_kode_backend_ui_2d.md) | Isi akhir verbatim bernomor baris eksak pada seluruh blok yang diubah di `routes\sales_api.py` dan `routes\customer_dp_api.py`. |
| [02_lampiran_kode_frontend_ui_2d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2d/02_lampiran_kode_frontend_ui_2d.md) | Isi akhir verbatim bernomor baris eksak pada seluruh blok yang diubah/dibuat di `purchase.js`, `customer_dp.js`, `VoidReasonModal.jsx`, `SalesInvoicesPage.jsx`, `SalesPaymentsPage.jsx`, dan `CustomerDownPaymentsPage.jsx`. |

---

## 2. Bukti Uji Kesetaraan (Aturan Wajib #5)

### 2.1 Helper `_normalize_void_reason(reason: Optional[str]) -> Optional[str]` (`routes\sales_api.py:1115-1116`)
- **Alasan Berubah:** Ketiga endpoint (`void_invoice`, `void_payment_in`, `void_down_payment`/`_void_dp_core`) membutuhkan normalisasi input opsional `reason` yang aman baik ketika dipanggil lewat FastAPI HTTP `Query(None)` maupun jika ada pemanggilan fungsi Python langsung (di mana parameter default `Query(None)` bisa berupa objek `fastapi.params.Query`, bukan `str`).
- **Efek Akuntansi:** Nihil (hanya melakukan `.strip()` pada string non-kosong atau mengembalikan `None` untuk jatuh ke string fallback identik sebelumnya `f"Void invoice {inv['kode']}"` / `f"Void payment in {pay_kode}"` / `f"Void DP {dp_kode}"`). Seluruh jurnal debet/kredit, validasi periode, guard pajak, dan pembalikan saldo tetap identik 100%.
- **Kontrak Pemanggil:** Dipanggil oleh `void_invoice` (`sales_api.py:1125`), `void_payment_in` (`sales_api.py:1686`), serta diimpor langsung oleh `routes\customer_dp_api.py:58` dan dipanggil di `_void_dp_core` (`customer_dp_api.py:1321`) dan `void_down_payment` (`customer_dp_api.py:1867`). Seluruh pemanggil lama yang tidak mengirim `reason` menerima hasil `None` -> fallback teks default identik sebelum perubahan.
- **Sinkronisasi Perubahan:** Satu sumber kebenaran di `routes\sales_api.py:1115-1116` (pola impor lintas-modul sama dengan `_validate_base_currency_and_kurs` di `customer_dp_api.py:58`).

### 2.2 Komponen Reusable `VoidReasonModal.jsx` (`frontend-v2\src\components\VoidReasonModal.jsx:1-70`)
- **Alasan Berubah:** Menggantikan 3 `window.confirm` polos pada 3 halaman O2C (`SalesInvoicesPage.jsx`, `SalesPaymentsPage.jsx`, `CustomerDownPaymentsPage.jsx`) dengan modal konfirmasi yang mendukung dua mode eksplisit sesuai Ketetapan Pemilik: `requireReason={true}` (alasan wajib diisi untuk dokumen terposting) dan `requireReason={false}` (konfirmasi hapus draf DP tanpa kolom alasan).
- **Efek Akuntansi:** Nihil di frontend; komponen murni lapisan UI presentasi yang membungkus `<Modal>` & `<Button>` eksisting dan mendelegasikan aksi ke `onConfirm` milik masing-masing halaman.
- **Kontrak Pemanggil:**
  - `SalesInvoicesPage.jsx:1254-1270` (`requireReason={true}`, dipicu setelah pre-guard `TX.PARTIAL` / `TX.LUNAS` lolos).
  - `SalesPaymentsPage.jsx:937-953` (`requireReason={true}`, dipicu dari tombol `Batal` pada Riwayat Penerimaan).
  - `CustomerDownPaymentsPage.jsx:1123-1155` (`requireReason={!Boolean(voidModalTarget?.isDraft)}`: `false` saat klik `Hapus` pada `DRAFT`/`WAITING_PAYMENT`, `true` saat klik `Void` pada dokumen non-draf di tabel maupun modal detail).
- **Sinkronisasi Perubahan:** Setiap halaman tetap memegang state `voidModalTarget`, `voidReason`, loading state masing-masing, serta callback toast/refresh/error handler spesifik domainnya (termasuk sinkronisasi HTTP 409 `NEEDS_RESOLUTION` pada `CustomerDownPaymentsPage.jsx:391-398`).

---

## 3. Gerbang Keselamatan Awal & Akhir

### 3.1 Gerbang Keselamatan Awal
- **Hash SHA-256 `dbx\coffee - REMBRANDT.db`:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (IDENTIK baseline).
- **Atribut `IsReadOnly` pada 7 berkas eksisting di RUANG LINGKUP:** Seluruhnya `False`.

### 3.2 Gerbang Keselamatan Akhir
**Perintah:**
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status --short; git diff --stat -- routes/sales_api.py routes/customer_dp_api.py frontend-v2/src/api/purchase.js frontend-v2/src/api/customer_dp.js frontend-v2/src/pages/SalesInvoicesPage.jsx frontend-v2/src/pages/SalesPaymentsPage.jsx frontend-v2/src/pages/CustomerDownPaymentsPage.jsx; Get-ChildItem -File -Filter "*tmp*" -ErrorAction SilentlyContinue | Select-Object Name
```
**Output Mentah Utuh:**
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
?? database.sqlite
?? frontend-v2/src/components/VoidReasonModal.jsx
?? frontend-v2/src/pages/InventoryProjectReturnsPage.jsx
?? frontend-v2/src/pages/RabRealizationReportPage.jsx
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
warning: in the working copy of 'frontend-v2/src/pages/CustomerDownPaymentsPage.jsx', LF will be replaced by CRLF the next time Git touches it
 frontend-v2/src/api/customer_dp.js                 |  7 +-
 frontend-v2/src/api/purchase.js                    | 14 +++-
 frontend-v2/src/pages/CustomerDownPaymentsPage.jsx | 79 ++++++++++++++++++++--
 frontend-v2/src/pages/SalesInvoicesPage.jsx        | 56 ++++++++++++---
 frontend-v2/src/pages/SalesPaymentsPage.jsx        | 59 +++++++++++++---
 routes/customer_dp_api.py                          | 20 ++++--
 routes/sales_api.py                                | 30 ++++++--
 7 files changed, 225 insertions(+), 40 deletions(-)

Name                   
----                   
tmp_favicon_preview.png
```
*(Catatan: 0 skrip uji sementara tertinggal di workspace; `tmp_favicon_preview.png` sudah ada sebelum sesi. Hanya 7 berkas eksisting + 1 berkas baru `VoidReasonModal.jsx` yang berubah di kode produksi.)*

---

## 4. Matriks Foto Sebelum vs Foto Sesudah

| Jalur / Aspek | Foto Sebelum (Baseline Kode Lama) | Foto Sesudah (Setelah UI-2D) |
|---|---|---|
| `DELETE /api/sales/invoices/{kode}?reason=Salah+input+pelanggan` | `200 OK`; `journal_header.void_reason = 'Void invoice INV-SYN-1'`; `audit_log.new_value = None` | `200 OK`; `journal_header.void_reason = 'Salah input pelanggan'`; `inv_movements.void_reason = 'Cascade void dari invoice INV-SYN-1: Salah input pelanggan'`; `audit_log.new_value = '{"status": "VOID", "void_reason": "Salah input pelanggan"}'` |
| `DELETE /api/sales/invoices/{kode}` (tanpa `reason`) | `200 OK` | `200 OK` (backward compatible); fallback `'Void invoice INV-SYN-2'` |
| `DELETE /api/sales/payments-in/{kode}?reason=Salah+rekening+bank` | `200 OK`; `journal_header.void_reason = 'Void payment in PAY-SYN-1'`; `audit_log.new_value = None` | `200 OK`; `journal_header.void_reason = 'Salah rekening bank'`; `audit_log.new_value = '{"status": "VOID", "void_reason": "Salah rekening bank"}'` |
| `DELETE /api/sales/payments-in/{kode}` (tanpa `reason` & guard `DP`/`DIRECT_CASH`) | `200 OK` / `400` | Tanpa `reason`: `200 OK` (fallback `'Void payment in PAY-SYN-2'`); guard `anchor_1='DP'` & `'DIRECT_CASH'` tetap menolak `400` |
| `DELETE /api/sales/down-payments/{kode}` (`DRAFT`) | `200 OK` (`action='DELETED'`) | `200 OK` (`action='DELETED'`) tanpa perlu `reason`; modal frontend mode `Hapus Draf` tanpa kolom alasan |
| `DELETE /api/sales/down-payments/{kode}?reason=Batal+pesanan` (`POSTED` non-alokasi) | `200 OK`; `journal_header.void_reason = 'Void DP DP-SYN-1'`; `audit_log.new_value = None` | `200 OK`; `journal_header.void_reason = 'Batal pesanan'`; `audit_log.new_value = '{"status": "VOID", "anchor_2": "RESOLVED", "void_reason": "Batal pesanan"}'` |
| `DELETE /api/sales/down-payments/{kode}?reason=Pelanggan+mundur` (`POSTED` alokasi aktif) | `409`; `anchor_2 = 'NEEDS_RESOLUTION'`; FE tidak refresh daftar/detail | `409`; `anchor_2 = 'NEEDS_RESOLUTION'`; `audit_log.new_value` mencatat `"requested_void_reason": "Pelanggan mundur"`; FE otomatis tutup modal void + panggil `load()` & `openDetail(kode)` |
| `window.confirm` pada 3 halaman O2C | 3 `window.confirm` void (`SalesInvoicesPage:403`, `SalesPaymentsPage:287`, `CustomerDownPaymentsPage:359`) + 1 `handleResolve` (`404`) | **0** `window.confirm` pada alur void (hanya tersisa `handleResolve` di `CustomerDownPaymentsPage:435`) |

---

## 5. Output Mentah Utuh Bukti Eksekusi

### 5.1 Foto Sebelum (SQLite Temp dari DDL Kosong `_create_database`, 0 `_seed_data`)
```text
COA '1902' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '4901' (Rev Sintetik) normal balance KREDIT, tapi diisi DEBIT.
COA '1901' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '1901' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '2901' (Liab Sintetik) normal balance KREDIT, tapi diisi DEBIT.
RESP_INV: 200 {'ok': True}
RESP_PAY: 200 {'ok': True}
RESP_DP : 200 {'ok': True, 'kode': 'DP-SYN-1', 'action': 'VOID'}
JOURNAL_HEADER: [{'kode': 'JRN-DP-1', 'is_void': 1, 'void_reason': 'Void DP DP-SYN-1'}, {'kode': 'JRN-INV-1', 'is_void': 1, 'void_reason': 'Void invoice INV-SYN-1'}, {'kode': 'JRN-PAY-1', 'is_void': 1, 'void_reason': 'Void payment in PAY-SYN-1'}]
AUDIT_LOG: [{'table_name': 'sales_invoices', 'record_id': 'INV-SYN-1', 'action': 'UPDATE', 'new_value': None}, {'table_name': 'payment_in_header', 'record_id': 'PAY-SYN-1', 'action': 'UPDATE', 'new_value': None}, {'table_name': 'payment_in_header', 'record_id': 'DP-SYN-1', 'action': 'UPDATE', 'new_value': None}]
```

### 5.2 Foto Sesudah — Verifikasi Python Terisolasi (a–c)
```text
COA '1902' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '4901' (Rev Sintetik) normal balance KREDIT, tapi diisi DEBIT.
COA '1902' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '4901' (Rev Sintetik) normal balance KREDIT, tapi diisi DEBIT.
COA '1901' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '1901' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py", line 1708, in void_payment_in
    raise HTTPException(
    ...<3 lines>...
    )
fastapi.exceptions.HTTPException: 400: Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py", line 1714, in void_payment_in
    raise HTTPException(
    ...<3 lines>...
    )
fastapi.exceptions.HTTPException: 400: Pembayaran Penjualan Kas Langsung (POS) tidak dapat dibatalkan secara terpisah lewat endpoint Pelunasan Piutang. Gunakan modul Penjualan Kas Langsung (POS) untuk membatalkan transaksi secara utuh.
COA '1901' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '2901' (Liab Sintetik) normal balance KREDIT, tapi diisi DEBIT.
COA '1901' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '2901' (Liab Sintetik) normal balance KREDIT, tapi diisi DEBIT.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py", line 1896, in void_down_payment
    return _void_dp_core(c, dp_kode, actor, reason=reason_clean)
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\customer_dp_api.py", line 1396, in _void_dp_core
    raise HTTPException(
    ...<4 lines>...
    )
fastapi.exceptions.HTTPException: 409: DP 'DP-SYN-3' memiliki alokasi aktif sebesar 300. Status diubah menjadi 'NEEDS_RESOLUTION'. Lakukan refund atau forfeit melalui endpoint /resolve.
INV_WITH_REASON: 200 {'ok': True}
INV_NO_REASON: 200 {'ok': True}
PAY_WITH_REASON: 200 {'ok': True}
PAY_NO_REASON: 200 {'ok': True}
PAY_GUARD_DP: 400 {'detail': 'Dokumen Uang Muka (DP) Pelanggan tidak dapat dibatalkan lewat endpoint Pelunasan Piutang. Gunakan modul Uang Muka Pelanggan untuk pembatalan atau resolusi DP.'}
PAY_GUARD_POS: 400 {'detail': 'Pembayaran Penjualan Kas Langsung (POS) tidak dapat dibatalkan secara terpisah lewat endpoint Pelunasan Piutang. Gunakan modul Penjualan Kas Langsung (POS) untuk membatalkan transaksi secara utuh.'}
DP_DRAFT_DELETE: 200 {'ok': True, 'kode': 'DP-DRAFT-1', 'action': 'DELETED'}
DP_POSTED_WITH_REASON: 200 {'ok': True, 'kode': 'DP-SYN-1', 'action': 'VOID'}
DP_POSTED_NO_REASON: 200 {'ok': True, 'kode': 'DP-SYN-2', 'action': 'VOID'}
DP_ACTIVE_ALLOC_409: 409 {'detail': "DP 'DP-SYN-3' memiliki alokasi aktif sebesar 300. Status diubah menjadi 'NEEDS_RESOLUTION'. Lakukan refund atau forfeit melalui endpoint /resolve."}
JOURNAL_HEADER: [{'kode': 'JRN-DP-1', 'is_void': 1, 'void_reason': 'Batal pesanan'}, {'kode': 'JRN-DP-2', 'is_void': 1, 'void_reason': 'Void DP DP-SYN-2'}, {'kode': 'JRN-DP-3', 'is_void': 0, 'void_reason': ''}, {'kode': 'JRN-INV-1', 'is_void': 1, 'void_reason': 'Salah input pelanggan'}, {'kode': 'JRN-INV-2', 'is_void': 1, 'void_reason': 'Void invoice INV-SYN-2'}, {'kode': 'JRN-PAY-1', 'is_void': 1, 'void_reason': 'Salah rekening bank'}, {'kode': 'JRN-PAY-2', 'is_void': 1, 'void_reason': 'Void payment in PAY-SYN-2'}]
INV_MOVEMENTS: [{'kode': 'MOV-SYN-1', 'status': 'VOID', 'void_reason': 'Cascade void dari invoice INV-SYN-1: Salah input pelanggan'}]
DP_STATES: [{'kode': 'DP-SYN-1', 'status': 'VOID', 'anchor_2': 'RESOLVED'}, {'kode': 'DP-SYN-2', 'status': 'VOID', 'anchor_2': 'RESOLVED'}, {'kode': 'DP-SYN-3', 'status': 'POSTED', 'anchor_2': 'NEEDS_RESOLUTION'}]
AUDIT_LOG: [{'table_name': 'inv_movements', 'record_id': 'MOV-SYN-1', 'action': 'UPDATE', 'new_value': '{"status": "VOID", "void_reason": "Cascade void dari invoice INV-SYN-1: Salah input pelanggan", "void_by": "audit_tester"}'}, {'table_name': 'sales_invoices', 'record_id': 'INV-SYN-1', 'action': 'UPDATE', 'new_value': '{"status": "VOID", "void_reason": "Salah input pelanggan"}'}, {'table_name': 'sales_invoices', 'record_id': 'INV-SYN-2', 'action': 'UPDATE', 'new_value': '{"status": "VOID", "void_reason": "Void invoice INV-SYN-2"}'}, {'table_name': 'payment_in_header', 'record_id': 'PAY-SYN-1', 'action': 'UPDATE', 'new_value': '{"status": "VOID", "void_reason": "Salah rekening bank"}'}, {'table_name': 'payment_in_header', 'record_id': 'PAY-SYN-2', 'action': 'UPDATE', 'new_value': '{"status": "VOID", "void_reason": "Void payment in PAY-SYN-2"}'}, {'table_name': 'payment_in_header', 'record_id': 'DP-DRAFT-1', 'action': 'DELETE', 'new_value': None}, {'table_name': 'payment_in_header', 'record_id': 'DP-SYN-1', 'action': 'UPDATE', 'new_value': '{"status": "VOID", "anchor_2": "RESOLVED", "void_reason": "Batal pesanan"}'}, {'table_name': 'payment_in_header', 'record_id': 'DP-SYN-2', 'action': 'UPDATE', 'new_value': '{"status": "VOID", "anchor_2": "RESOLVED", "void_reason": "Void DP DP-SYN-2"}'}, {'table_name': 'payment_in_header', 'record_id': 'DP-SYN-3', 'action': 'UPDATE', 'new_value': '{"action": "dp_void_blocked", "reason": "active_allocation", "requested_void_reason": "Pelanggan mundur"}'}]
```

### 5.3 `Select-String` `confirm(` pada 3 Halaman Target & `vite build`
**Perintah:**
```powershell
Select-String -Path "frontend-v2\src\pages\SalesInvoicesPage.jsx","frontend-v2\src\pages\SalesPaymentsPage.jsx","frontend-v2\src\pages\CustomerDownPaymentsPage.jsx" -Pattern "confirm\("; npm --prefix frontend-v2 run build
```
**Output Mentah Utuh:**
```text
frontend-v2\src\pages\CustomerDownPaymentsPage.jsx:435:    if (!window.confirm(`Yakin ${resolveForm.action === 
'REFUND' ? 'MENGEMBALIKAN' : 'MENGHANGUSKAN'} sisa uang muka ${detail.kode}? Tindakan ini memposting jurnal 
permanen.`)) return;

> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 921 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.31 kB
dist/assets/index-CAIJgYnT.css                                                                                              215.86 kB │ gzip:  29.05 kB
dist/assets/index-CATWC0sM.js                                                                                             2,988.26 kB │ gzip: 663.95 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 3.33s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 2.3s of this 3.3s build (69%).
The slowest callbacks, timed inside each callback (the wait before a callback starts is excluded, the time it awaits is included):
  - plugin vite:prepare-out-dir renderStart (35%, 1.2s, 1 call)
Additional callback time came from the callbacks below and from callbacks under 1s.
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (174 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```
*(Catatan: daftar 171 baris aset gambar `.jpg`/`.png` `dist/assets/*.jpg` pada output `vite build` tidak disertakan di ringkasan di atas; ringkasan build `✓ 921 modules transformed`, `dist/index.html`, `dist/assets/index-*.css`, `dist/assets/index-*.js`, dan `✓ built in 3.33s` tercantum utuh dengan exit code `0`.)*

### 5.4 Regresi CLI `pytest` (2 Suite O2C Resmi)
**Perintah:**
```powershell
python -m pytest tests/test_wave3d_sales_fx_and_npwp_guards.py tests/test_wave4c_o2c_qty_and_wht_void_guard.py
```
**Output Mentah Utuh:**
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collected 13 items

tests\test_wave3d_sales_fx_and_npwp_guards.py ......                     [ 46%]
tests\test_wave4c_o2c_qty_and_wht_void_guard.py .......                  [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 96 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 91 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
tests/test_wave3d_sales_fx_and_npwp_guards.py: 158 warnings
tests/test_wave4c_o2c_qty_and_wht_void_guard.py: 145 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3d_sales_fx_and_npwp_guards.py::test_sales_invoice_npwp_required_when_pkp_and_ppn_applied
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement
tests/test_wave4c_o2c_qty_and_wht_void_guard.py::test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
===================== 13 passed, 1574 warnings in 58.15s ======================
```
