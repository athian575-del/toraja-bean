# RINGKASAN OBSERVASI TAHAP 1 — SUB-WAVE UI-3B (`F-05A-15`)

**Target:** Verifikasi fungsi mati `postStatements` & `recallStatements` (`410 Gone`) pada `frontend-v2\src\api\bank.js` (`F-05A-15`) dan peta pemanggil di `frontend-v2\src`.  
**Mode:** STRICT READ-ONLY (0 byte mutasi kode produksi, konfigurasi, atau database).

---

## 1. Indeks Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Klaim Utama yang Dibuktikan |
|---|---|
| [00_ringkasan_observasi_ui_3b.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_3b/00_ringkasan_observasi_ui_3b.md) | Ringkasan verifikasi gerbang keselamatan, status `FROZEN`, matriks 14 ekspor `bank.js` vs endpoint backend & pemanggil frontend, serta rekomendasi bedah Tahap 2. |
| [01_lampiran_bukti_ui_3b.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_3b/01_lampiran_bukti_ui_3b.md) | Bukti verbatim bernomor baris `frontend-v2\src\api\bank.js` (L1–L40), handler `410 Gone` di `banking\routes\bank_api_router.py` (L272–L286), status `frozen_list.txt` & `Get-Item`, serta output mentah utuh `Select-String` di `frontend-v2\src`, `banking\`, dan `routes\`. |

---

## 2. Gerbang Keselamatan Awal & Akhir

| Pemeriksaan | Awal Observasi | Akhir Observasi | Baseline / Ketentuan |
|---|---|---|---|
| `Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | Identik baseline (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`) |
| `git status --short` | 0 mutasi oleh sesi ini (hanya perubahan pra-eksisting repo) | Hanya bertambah `?? audit_reports/observasi_ui_3b/` (0 perubahan berkas produksi/konfigurasi/DB) | Tidak ada berkas produksi/konfigurasi/DB yang disentuh; hanya bertambah `audit_reports/observasi_ui_3b/` |

---

## 3. Tabel Status `FROZEN` & `IsReadOnly`

| Berkas | Baris di `00_SYSTEMATRIBUT\frozen_list.txt` | Header `[FULL FROZEN FILE]` | Atribut OS `IsReadOnly` | Keterangan |
|---|---|---|---|---|
| `frontend-v2\src\api\bank.js` | Baris 61 | Tidak ada (baris 1: `import { GET, POST, PUT, DEL, uploadFile, downloadFile } from './client';`) | `False` | Baris 32 memuat komentar `[OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 31 / BUG M-2: Auth Bearer Download]`. Tercatat di `frozen_list.txt`, wajib otorisasi pemilik sebelum modifikasi Tahap 2. |
| `banking\routes\bank_api_router.py` | Baris 60 | Tidak dicek penuh (bukan target edit) | — | Hanya dibaca *read-only* sebagai verifikasi endpoint backend `410 Gone`. |
| `frontend-v2\src\pages\BankStatementsPage.jsx` | Baris 50 | Tidak ada (baris 1: `import { formatRupiah } from '../utils/format';`) | — | Tidak mengimpor/memanggil `postStatements` maupun `recallStatements` (hanya mengimpor `getBankStatements, getBankAccounts, printBankStatementReport` di baris 6). |

*(Tidak ada berkas pemanggil `postStatements` atau `recallStatements` di seluruh `frontend-v2\src`, sehingga tidak ada berkas tambahan yang perlu dimasukkan ke daftar target edit.)*

---

## 4. Matriks Seluruh Ekspor `frontend-v2\src\api\bank.js` vs Backend & Pemanggil Frontend

| Baris | Nama Ekspor | Metode & Path Frontend (`bank.js`) | Status Endpoint Backend | Lokasi Definisi Backend | Jumlah Berkas Pemanggil FE | Berkas Pemanggil FE |
|---:|---|---|---|---|---:|---|
| 3 | `getBankAccounts` | `GET /bank/accounts` | Aktif | `routes\bank_account_api.py:93` | 11 | `CommercialInvoicePreviewModal.jsx`, `BankAccountsPage.jsx`, `BankImportPage.jsx`, `BankReconciliationPage.jsx`, `BankStatementsPage.jsx`, `CustomerDownPaymentsPage.jsx`, `KasbonPage.jsx`, `KasKecilPage.jsx`, `PurchasePaymentsPage.jsx`, `RekapPajakPage.jsx`, `SalesPaymentsPage.jsx` |
| 4 | `createBankAccount` | `POST /bank/accounts` | Aktif | `routes\bank_account_api.py:107` | 1 | `BankAccountsPage.jsx` |
| 5 | `updateBankAccount` | `PUT /bank/accounts/${kode}` | Aktif | `routes\bank_account_api.py:273` | 1 | `BankAccountsPage.jsx` |
| 6 | `deleteBankAccount` | `DEL /bank/accounts/${kode}` | Aktif | `routes\bank_account_api.py:354` | 1 | `BankAccountsPage.jsx` |
| 7 | `reactivateBankAccount` | `PUT /bank/accounts/${kode}/reactivate` | Aktif | `routes\bank_account_api.py:393` | 1 | `BankAccountsPage.jsx` |
| 9 | `getBankImportLogs` | `GET /bank/import-logs` | Aktif | `banking\routes\bank_api_router.py:388` | 1 | `BankImportPage.jsx` |
| 10 | `importBankCsv` | `POST /bank/import-csv/${kode}` (upload) | Aktif | `banking\routes\bank_api_router.py:181` | 1 | `BankImportPage.jsx` |
| 12 | `getBankStatements` | `GET /bank/statements` | Aktif | `banking\routes\bank_api_router.py:207` | 3 | `BankStatementsPage.jsx`, `KasKecilPage.jsx`, `PurchaseInvoicesPage.jsx` |
| 21 | `updateStatement` | `PUT /bank/statements/${id}` | Aktif (bukan `410`) | `banking\routes\bank_api_router.py:238` | 0 | — *(tidak dipanggil FE; endpoint backend masih aktif)* |
| 22 | `splitStatement` | `POST /bank/statements/${id}/split` | Aktif (bukan `410`) | `banking\routes\bank_api_router.py:249` | 0 | — *(tidak dipanggil FE; endpoint backend masih aktif)* |
| 23 | **`postStatements`** | `POST /bank/statements/post` | **`410 Gone`** | `banking\routes\bank_api_router.py:272-278` | **0** | **— (fungsi mati `410 Gone`)** |
| 24 | **`recallStatements`** | `POST /bank/statements/recall` | **`410 Gone`** | `banking\routes\bank_api_router.py:280-286` | **0** | **— (fungsi mati `410 Gone`)** |
| 31 | `printBankStatementReport` | `GET /reports/pdf/bank-statement` (download) | Aktif | `routes\report_pdf_api.py:1860` | 1 | `BankStatementsPage.jsx` |
| 33 | `exportStatementsFull` | `GET /bank/statements/export-full` (download) | Aktif | `banking\routes\bank_api_router.py:297` | 1 | `BankExportPanel.jsx` |

### Catatan Tambahan Hasil Verifikasi `410` di Backend Bank
- Selain `/statements/post` (L272) dan `/statements/recall` (L280), `banking\routes\bank_api_router.py` juga memiliki dua endpoint `410 Gone` lain, yaitu `@router.get("/export-delegate")` (L288–L295) dan `@router.post("/import-delegate")` (L374–L380). Keduanya **tidak** diekspor maupun dipanggil di `frontend-v2\src\api\bank.js`.
- Seluruh 12 ekspor lain di `frontend-v2\src\api\bank.js` mengarah ke endpoint backend yang masih aktif (bukan `410 Gone`).

---

## 5. Rekomendasi Bedah Minimalis Tahap 2 & Otorisasi `FROZEN`

1. **Target Perubahan Tunggal (`frontend-v2\src\api\bank.js`):**
   - Hapus hanya 2 baris ekspor fungsi mati `410 Gone`:
     - Baris 23: `export const postStatements  = (ids)      => POST('/bank/statements/post', { ids });`
     - Baris 24: `export const recallStatements = (ids)     => POST('/bank/statements/recall', { ids });`
   - Tidak ada berkas pemanggil di `frontend-v2\src` yang perlu dimodifikasi (0 pemanggil, 0 *broken import* pada `BankStatementsPage.jsx` maupun 12 berkas pemanggil `api/bank` lainnya).
   - `updateStatement` (baris 21) dan `splitStatement` (baris 22) tidak memiliki pemanggil FE saat ini, tetapi endpoint backend-nya masih aktif (bukan `410 Gone`), sehingga **dipertahankan** agar tetap di dalam batas scope UI-3B (`410 Gone`).
2. **Daftar Eksplisit Berkas `FROZEN` yang Membutuhkan Otorisasi Pemilik sebelum Tahap 2:**
   - `frontend-v2\src\api\bank.js` (terdaftar pada `00_SYSTEMATRIBUT\frozen_list.txt` baris 61; `IsReadOnly = False`).
