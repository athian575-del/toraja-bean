# Ringkasan Observasi Tahap 1 (Strict Read-Only) — Sub-Wave UI-2D

**Target:** Penggantian `window.confirm` polos dengan Modal Konfirmasi + Alasan Void O2C pada `SalesInvoicesPage.jsx`, `SalesPaymentsPage.jsx`, dan `CustomerDownPaymentsPage.jsx` serta penyimpanan alasan void secara konsisten pada backend tanpa melonggarkan guard yang ada.
**Mode:** STRICT READ-ONLY (0 byte mutasi kode produksi, konfigurasi, atau database).

---

## 1. Indeks Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Klaim Utama yang Dibuktikan |
|---|---|
| [00_ringkasan_observasi_ui_2d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2d/00_ringkasan_observasi_ui_2d.md) | Status gerbang keselamatan awal/akhir (SHA-256 DB & `git status --short`), status `FROZEN` & `IsReadOnly` seluruh kandidat, matriks temuan Area A–F, analisis backward-compatibility, peta pemanggil, dan opsi keputusan Tahap 2. |
| [01_lampiran_backend_ddl_ui_2d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2d/01_lampiran_backend_ddl_ui_2d.md) | Bukti DDL `journal_header` (memiliki `void_reason`), `sales_invoices` & `payment_in_header` (tidak memiliki `void_reason`), kontrak endpoint `void_invoice`, `void_payment_in`, `void_down_payment`, `_void_dp_core`, `get_payments_in`, `void_journal`, dan `write_audit`. |
| [02_lampiran_frontend_ui_2d.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/observasi_ui_2d/02_lampiran_frontend_ui_2d.md) | Output mentah `Select-String`, implementasi `DEL` (`client.js`), fungsi API (`purchase.js`, `customer_dp.js`, ketiadaan `sales.js`), konstanta `TX` (`enums.js`), alur void `SalesInvoicesPage.jsx`, `SalesPaymentsPage.jsx`, `CustomerDownPaymentsPage.jsx`, serta referensi `DirectSalesPage.jsx`, `ContractorBillingPage.jsx`, dan `Modal.jsx`. |

---

## 2. Gerbang Keselamatan Awal & Akhir

### 2.1 Gerbang Keselamatan Awal
**Perintah:**
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
git status --short
```
**Output Mentah:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
*Verifikasi Baseline:* Hash SHA-256 **IDENTIK** dengan baseline `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.
`git status --short` awal menunjukkan perubahan pra-sesi eksisting (`TEMPLATES/slip_klip_nota_a5.html`, dll.) dan belum ada direktori `audit_reports/observasi_ui_2d/`.

### 2.2 Gerbang Keselamatan Akhir
**Perintah:**
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List; git status --short
```
**Output Mentah:**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
**Status:**
- Hash SHA-256 DB produksi **100% IDENTIK** dengan baseline (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).
- `git status --short` hanya bertambah `?? audit_reports/observasi_ui_2d/` (0 perubahan berkas produksi, konfigurasi, atau database).

---

## 3. Tabel Status `FROZEN` & Atribut OS `IsReadOnly` (Area F)

Diperiksa langsung melalui `00_SYSTEMATRIBUT\frozen_list.txt` (baris 1–94), header internal tiap berkas, dan `Get-Item`:

| Berkas Kandidat | Baris `frozen_list.txt` | Header Internal (`[FULL FROZEN FILE]` / `[FROZEN SECTION]` / `[OVERRIDE ...]`) | OS `IsReadOnly` | Butuh Otorisasi Pemilik di Tahap 2? |
|---|---|---|---|---|
| `routes\sales_api.py` | Baris 39 | Baris 1: `# [FULL FROZEN FILE]`, plus `# [OVERRIDE FROZEN FUNCTION: void_invoice ...]`, `# [OVERRIDE FROZEN FUNCTION: void_payment_in ...]` | `False` | **YA** (terdaftar di `frozen_list.txt` & `[FULL FROZEN FILE]`) |
| `routes\customer_dp_api.py` | *Tidak ada* | *Tidak ada* | `False` | Tidak (non-frozen) |
| `core\journal_service.py` | *Tidak ada* | *Tidak ada* | `False` | Tidak perlu diubah (sudah menerima `reason`) |
| `migrations\runner.py` | Baris 7 | (Read-only DDL; 0 perubahan DDL) | `True` | Tidak disentuh (read-only) |
| `frontend-v2\src\pages\SalesInvoicesPage.jsx` | Baris 65 | Baris 1: `// [OVERRIDE FROZEN FILE — TIKET T-10 K-13 ...]` | `False` | **YA** (terdaftar di `frozen_list.txt`) |
| `frontend-v2\src\pages\SalesPaymentsPage.jsx` | Baris 82 | Baris 1: `// [OVERRIDE FROZEN FILE — TIKET T-08 / K-11 ...]` | `False` | **YA** (terdaftar di `frozen_list.txt`) |
| `frontend-v2\src\pages\CustomerDownPaymentsPage.jsx` | *Tidak ada* | *Tidak ada* | `False` | Tidak (non-frozen) |
| `frontend-v2\src\api\client.js` | *Tidak ada* | *Tidak ada* | `False` | Tidak perlu diubah jika pakai query string `?reason=...` |
| `frontend-v2\src\api\sales.js` | *N/A* | *(Berkas tidak ada di repositori)* | *N/A* | *N/A* |
| `frontend-v2\src\api\purchase.js` | Baris 64 | Baris 1: `// [FULL FROZEN FILE]` | `False` | **YA** (jika mengubah `voidSalesInvoice` & `voidSalesPayment`) |
| `frontend-v2\src\api\customer_dp.js` | *Tidak ada* | *Tidak ada* | `False` | Tidak (non-frozen) |
| `frontend-v2\src\api\enums.js` | Baris 51 | Baris 1: `// [FULL FROZEN FILE]` | `False` | Tidak perlu diubah (`TX.VOID` sudah ada di baris 27) |

---

## 4. Matriks Temuan Terverifikasi (Area A–E)

### Area A — Kontrak 3 Endpoint Void O2C di Backend & DDL
1. **Belum menerima parameter `reason` / `alasan` dari klien (3/3 endpoint):**
   - `void_invoice(inv_kode: str, user: dict = Depends(get_current_user))` (`routes\sales_api.py:1116-1117`): **belum** menerima `reason`. Memanggil `_void_movement_core(..., void_reason=f"Cascade void dari invoice {inv['kode']}", ...)` (baris 1198–1205) dan `void_journal(c, no_dokumen=inv['journal_kode'], reason=f"Void invoice {inv['kode']}", void_by=actor)` (baris 1209).
   - `void_payment_in(pay_kode: str, user: dict = Depends(get_current_user))` (`routes\sales_api.py:1667-1668`): **belum** menerima `reason`. Memanggil `void_journal(c, no_dokumen=pay['journal_kode'], reason=f"Void payment in {pay_kode}", void_by=actor)` (baris 1755).
   - `void_down_payment(dp_kode: str, user: dict = Depends(get_current_user))` & `_void_dp_core(c, dp_kode: str, actor: str)` (`routes\customer_dp_api.py:1855-1856, 1319`): **belum** menerima `reason`. Memanggil `void_journal(c, no_dokumen=dp_hdr["journal_kode"], reason=f"Void DP {dp_kode}", void_by=actor)` (baris 1405–1410).
2. **Keberadaan kolom DDL (`migrations\runner.py`):**
   - `journal_header` (baris 551–554): **memiliki** `is_void`, `void_at`, `void_by`, dan `void_reason`. Fungsi `void_journal` (`core\journal_service.py:253, 267-272`) menulis `reason` ke `journal_header.void_reason` dan ke `keterangan` jurnal reversal (`[REVERSAL] {reason} (Ref: {no_dokumen})`).
   - `sales_invoices` (baris 1456–1490): **tidak memiliki** kolom `void_reason`, `void_at`, maupun `void_by`.
   - `payment_in_header` (baris 1779–1802): **tidak memiliki** kolom `void_reason`, `void_at`, maupun `void_by`.
   - *Implikasi tanpa perubahan DDL:* Alasan void dari pengguna dapat disimpan ke:
     1) `journal_header.void_reason` & jurnal reversal via `void_journal(..., reason=...)` (untuk dokumen yang memiliki `journal_kode`),
     2) `inv_movements.void_reason` via `_void_movement_core(..., void_reason=...)` (pada `void_invoice` bila ada movement), dan
     3) `audit_log.new_value` via `write_audit(..., new_value={"status": "VOID", "void_reason": ...})` (`core\audit_service.py:37-69`) — termasuk untuk dokumen tanpa jurnal (mis. `DRAFT` pada DP atau `payment_in` tanpa `journal_kode`). Saat ini ketiga endpoint hanya mengisi `old_value` dan tidak mengisi `new_value` pada `write_audit` void (`sales_api.py:1236-1237, 1775-1782`, `customer_dp_api.py:1421-1428, 1878-1885`).
3. **Analisis Backward Compatibility (`reason: Optional[str] = Query(None)`):**
   - Ketiga endpoint menggunakan HTTP `DELETE` (`/sales/invoices/{inv_kode}`, `/sales/payments-in/{pay_kode}`, `/sales/down-payments/{dp_kode}`).
   - Jika backend menambahkan parameter opsional `reason: Optional[str] = Query(None)` (atau `Optional[str] = Query(default=None)`):
     - Pemanggil lama/tes regresi yang memanggil `DELETE` **tanpa** query parameter `reason` maupun tanpa JSON body tetap lolos 100% (`reason` bernilai `None`), karena FastAPI mengizinkan `Query(None)` tidak dikirim; backend kemudian memakai teks fallback bawaan (mis. `f"Void invoice {inv['kode']}"` / `f"Void payment in {pay_kode}"` / `f"Void DP {dp_kode}"`).
     - Pemanggil Python langsung (jika ada yang memanggil fungsi handler secara langsung tanpa FastAPI) juga aman jika `reason: Optional[str] = None` (atau dengan `Query(None)` — catatan: di FastAPI, jika ada pemanggilan fungsi handler Python langsung, nilai default `Query(None)` adalah objek `fastapi.params.Query`, BUKAN `str`/`None`; lihat pola aman `reason_clean = reason.strip() if isinstance(reason, str) and reason.strip() else None` atau `isinstance(reason, str)` agar aman baik via HTTP maupun direct call).
     - `Query` sudah diimpor di `routes\sales_api.py:13` dan `routes\customer_dp_api.py:30`.
     - Klien frontend (`client.js:303`) mendefinisikan `export const DEL = (path) => apiCall('DELETE', path);` yang tidak meneruskan argumen `body` ke `apiCall`. Oleh karena itu, jalur query string `?reason=${encodeURIComponent(...)}` kompatibel langsung dengan `DEL` di `client.js` tanpa menyentuh `client.js` (selaras dengan pola `voidDirectSale` di `direct_sales.js:19-22`).

### Area B — Klien API & Peta Pemanggil
- `frontend-v2\src\api\sales.js` **tidak ada**.
- `voidSalesInvoice` (`purchase.js:101`) & `voidSalesPayment` (`purchase.js:124`) saat ini hanya menerima `(kode)` dan memanggil `DEL(...)` tanpa `reason`.
- `voidDownPayment` (`customer_dp.js:21`) saat ini hanya menerima `(kode)` dan memanggil `DEL(...)` tanpa `reason` (dan tanpa `encodeURIComponent(kode)`).
- Hasil `Select-String` di seluruh `frontend-v2\src` memastikan **hanya ada 1 pemanggil UI** untuk masing-masing fungsi API void O2C tersebut:
  1. `voidSalesInvoice`: `SalesInvoicesPage.jsx:406`
  2. `voidSalesPayment`: `SalesPaymentsPage.jsx:291`
  3. `voidDownPayment`: `CustomerDownPaymentsPage.jsx:362`
- Hasil `Select-String` untuk `confirm(` pada 3 halaman target hanya menemukan:
  - `SalesInvoicesPage.jsx:403` (void invoice)
  - `SalesPaymentsPage.jsx:287` (void payment in)
  - `CustomerDownPaymentsPage.jsx:359` (void DP)
  - `CustomerDownPaymentsPage.jsx:404` (konfirmasi *resolve* REFUND/FORFEIT — **bukan** aksi void awal)

### Area C — `SalesInvoicesPage.jsx`
- **Dua titik pemicu void:**
  1. Tombol `Void` pada kolom `_actions` tabel (`SalesInvoicesPage.jsx:457-468`), memanggil `handleVoid(row)`.
  2. Tombol `Void` pada footer Modal Detail (`SalesInvoicesPage.jsx:553-563`), memanggil `handleVoid(detailData)`.
- **Pre-guard frontend (`handleVoid`, baris 394–403):** Jika `rowStatus` adalah `PARTIAL` atau `LUNAS`, halaman memunculkan `alert(...)` instruktif agar user membatalkan pembayaran dulu di Sales Payments, lalu keluar (`return`). Jika lolos, baru muncul `window.confirm(...)` (baris 403).
- **Loading & Disabled:** Menggunakan `voidLoading` (`useState(null)` di baris 91) yang di-pass ke prop `loading={voidLoading === ...}` pada tombol tabel dan detail modal.
- **Status `TX.VOID` vs string mentah:** Sudah mengimpor `TX` (`baris 16`), namun di baris 398, 457, dan 553 masih menulis kondisi ganda (`row.status !== TX.VOID && row.status !== 'VOID'`).
- **Penanganan error backend (`baris 410-411`):** Semua error (`400` pelunasan/bank/periode terkunci, `403` lintas cabang atau lintas tahun PSAK 25 dari `void_journal`) ditangkap di `catch (e)` dan ditampilkan via `toast(e?.message || 'Gagal void', 'error')`.

### Area D — `SalesPaymentsPage.jsx`
- **Satu titik pemicu void:** Tombol `Batal` pada kolom `actions` tab *Riwayat Penerimaan* (`SalesPaymentsPage.jsx:346-356`), memanggil `handleVoid(row)`. Tidak ada Modal Detail pada halaman ini.
- **Loading & Disabled:** Menggunakan `voidingKode` (`useState('')` di baris 61), di-pass ke `loading={voidingKode === row.kode}` dan `disabled={voidingKode === row.kode}`.
- **Perlakuan `anchor_1 === 'DP'` dan `anchor_1 === 'DIRECT_CASH'`:**
  - Di backend `get_payments_in` (`routes\sales_api.py:1814-1815`), baris `anchor_1 = 'DP'` disaring keluar jika `include_dp=False` (default).
  - Namun `anchor_1 = 'DIRECT_CASH'` **tidak** disaring di `get_payments_in`. Jika ada transaksi POS (`DIRECT_CASH`) yang memiliki `customer_kode` atau line penjualan, baris tersebut tampil di *Riwayat Penerimaan* dan tombol `Batal` muncul untuk `!isVoid`. Di UI `SalesPaymentsPage.jsx` tidak ada filter khusus `anchor_1`; jika user mengklik `Batal` pada dokumen `DIRECT_CASH` atau `DP`, guard backend di `void_payment_in` (`routes\sales_api.py:1691-1703`) langsung menolak dengan HTTP `400` dan pesan instruksi yang jelas, lalu ditampilkan oleh `toast(e?.message || 'Gagal membatalkan penerimaan', 'error')` (`baris 296`).
- **Status `TX.VOID` vs string mentah:** Mengimpor `TX` (`baris 16`), namun di baris 324 dan 335 masih menulis `v === TX.VOID || v === 'VOID'`.

### Area E — `CustomerDownPaymentsPage.jsx` & Pola Modal Referensi
- **Tiga titik pemicu `handleVoid` (`CustomerDownPaymentsPage.jsx`):**
  1. Tombol `Hapus` pada baris `DRAFT` / `WAITING_PAYMENT` (`baris 476-478`), memanggil `handleVoid(row.kode)`. (Di backend `void_down_payment` baris 1870–1886, `DRAFT` tanpa `journal_kode` di-`DELETE` permanen).
  2. Tombol `Void` pada baris non-draft saat `row.dp_status !== 'RESOLVED' && row.status !== TX.VOID` (`baris 488-491`), memanggil `handleVoid(row.kode)`.
  3. Tombol `Void` pada Modal Detail saat `detail.dp_status !== 'RESOLVED' && detail.status !== TX.VOID` (`baris 781-785`), memanggil `handleVoid(detail.kode)`.
- **Temuan Kritis Interaksi HTTP 409 (`NEEDS_RESOLUTION`):**
  - Di backend `_void_dp_core` (`routes\customer_dp_api.py:1377-1397`), jika DP memiliki alokasi aktif (`active_alloc > 0`), backend mengubah `anchor_2 = 'NEEDS_RESOLUTION'`, melakukan `commit()`, lalu melempar **HTTP 409** dengan pesan bahwa status diubah menjadi `'NEEDS_RESOLUTION'` dan resolusi dilakukan via `/resolve`.
  - Di frontend `CustomerDownPaymentsPage.jsx` (`baris 361-370`), saat `voidDownPayment(kode)` melempar error 409, eksekusi masuk ke `catch (e)`: hanya memanggil `toast(e?.message || 'Gagal void', 'error')` dan **tidak memanggil `load()` maupun `openDetail(kode)`**! Akibatnya daftar dan modal detail masih menampilkan status lama (`OPEN` / `APPLIED`) dan belum memunculkan tombol `Resolusi (Refund / Forfeit)` sampai user menutup/menyegarkan manual.
  - Pada saat mengganti `window.confirm` dengan modal alasan void di Tahap 2, jika terjadi `409` (`e?.status === 409`): modal alasan void harus ditutup, daftar (`load()`) harus di-refresh, dan jika `detail?.kode === kode`, `openDetail(kode)` harus dipanggil agar tombol `Resolusi (Refund / Forfeit)` langsung muncul!
- **Perbandingan Pola Modal Referensi (`DirectSalesPage.jsx` vs `ContractorBillingPage.jsx` vs `Modal.jsx`):**
  - `DirectSalesPage.jsx` (baris 1339–1372): `Modal` dengan peringatan konsekuensi + `<textarea rows={3}>`, alasan opsional (tombol konfirmasi tidak disabled, namun tidak menampilkan `loading` state pada tombol konfirmasi).
  - `ContractorBillingPage.jsx` (baris 2801–2861): `Modal` `size="md"` dengan kotak peringatan merah (`bg-[var(--color-red-light)]`), `<textarea rows={3}>`, label wajib `*`, tombol Batal (`disabled={voidingLoading}`), dan tombol `variant="danger"` (`loading={voidingLoading}`, `disabled={!voidReason.trim()}`).
  - **Perhatian `Modal.jsx` (`baris 23-28, 74-86`):** `Modal` memiliki guard internal `isDirty` yang memunculkan `window.confirm("Terdapat isian atau perubahan yang belum disimpan...")` jika user mengetik di `<textarea>` lalu menutup modal via tombol `X` atau `Escape`. Tombol `Batal` di dalam modal yang memanggil handler `close` sendiri tidak memicu guard tersebut. Selain itu, mengirim `loading={...}` ke `<Modal>` otomatis mengunci backdrop, tombol `X`, dan `<fieldset>` selama request berlangsung.

---

## 5. Peta Pemanggil & Rencana Bedah Minimalis Tahap 2

### 5.1 Peta Pemanggil Lengkap
- Backend `DELETE /api/sales/invoices/{inv_kode}` ← `voidSalesInvoice` (`purchase.js:101`) ← `SalesInvoicesPage.jsx:406`
- Backend `DELETE /api/sales/payments-in/{pay_kode}` ← `voidSalesPayment` (`purchase.js:124`) ← `SalesPaymentsPage.jsx:291`
- Backend `DELETE /api/sales/down-payments/{dp_kode}` ← `voidDownPayment` (`customer_dp.js:21`) ← `CustomerDownPaymentsPage.jsx:362`

### 5.2 Opsi Desain Bedah Minimalis (Untuk Persetujuan Tahap 2)
1. **Backend (0 perubahan DDL, 100% backward compatible):**
   - Tambahkan `reason: Optional[str] = Query(None)` pada `void_invoice`, `void_payment_in`, dan `void_down_payment` (serta parameter opsional `reason: Optional[str] = None` pada `_void_dp_core`).
   - Normalisasi aman: `reason_clean = reason.strip() if isinstance(reason, str) and reason.strip() else None`.
   - Teruskan `reason_clean or f"Void ... {kode}"` ke `void_journal(..., reason=...)` dan `_void_movement_core(..., void_reason=...)`.
   - Simpan `{"status": "VOID", "void_reason": reason_clean}` (atau `"action": "DELETED", "void_reason": reason_clean` untuk DRAFT DP) pada `new_value` di `write_audit(...)` agar tetap tercatat di `audit_log` meskipun kolom `void_reason` belum ada di `sales_invoices` / `payment_in_header` (atau bila dokumen tidak berjurnal).
2. **API Klien Frontend:**
   - Ubah `voidSalesInvoice(kode, reason = '')`, `voidSalesPayment(kode, reason = '')` di `purchase.js`, dan `voidDownPayment(kode, reason = '')` di `customer_dp.js` agar mengirim `?reason=${encodeURIComponent(reason.trim())}` bila tidak kosong.
3. **Frontend Modal Alasan Void (3 Halaman):**
   - Ganti `window.confirm` pada `SalesInvoicesPage.jsx:403`, `SalesPaymentsPage.jsx:287`, dan `CustomerDownPaymentsPage.jsx:359` dengan Modal Konfirmasi + Alasan Void (`textarea` wajib diisi, validasi `trim().length > 0`, kotak peringatan konsekuensi akuntansi, tombol `Batal` & `variant="danger"` dengan `loading`).
   - Pertahankan guard `PARTIAL`/`LUNAS` di `SalesInvoicesPage.jsx:398-401` sebelum membuka modal void (tidak melonggarkan guard).
   - Pada `CustomerDownPaymentsPage.jsx`: untuk baris `DRAFT`/`WAITING_PAYMENT` (`Hapus`) bisa tetap memakai modal konfirmasi dengan alasan (atau label `Hapus Draf`), dan pada `catch (e)` saat `e?.status === 409`: tutup modal void, panggil `load()`, dan jika `detail?.kode === kode` panggil `openDetail(kode)` agar status `NEEDS_RESOLUTION` & tombol `Resolusi` langsung tampil.

### 5.3 Daftar Eksplisit Berkas `FROZEN` yang Memerlukan Otorisasi Pemilik Sebelum Tahap 2
1. `routes\sales_api.py` (`frozen_list.txt` baris 39 — `[FULL FROZEN FILE]` / `[OVERRIDE FROZEN FUNCTION]`)
2. `frontend-v2\src\api\purchase.js` (`frozen_list.txt` baris 64 — `[FULL FROZEN FILE]`)
3. `frontend-v2\src\pages\SalesInvoicesPage.jsx` (`frozen_list.txt` baris 65 — `[OVERRIDE FROZEN FILE]`)
4. `frontend-v2\src\pages\SalesPaymentsPage.jsx` (`frozen_list.txt` baris 82 — `[OVERRIDE FROZEN FILE]`)

*(Berkas non-frozen yang juga disentuh pada Tahap 2: `routes\customer_dp_api.py`, `frontend-v2\src\api\customer_dp.js`, `frontend-v2\src\pages\CustomerDownPaymentsPage.jsx`.)*
