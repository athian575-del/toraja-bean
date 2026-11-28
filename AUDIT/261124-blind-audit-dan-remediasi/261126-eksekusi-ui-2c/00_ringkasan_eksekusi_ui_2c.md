# RINGKASAN EKSEKUSI TAHAP 3 — SUB-WAVE UI-2C (coffeecoGL DBV-87)

**Target:** Pintu input `vendor_kode` *data-blind* pada `KasKeluarPage.jsx` & `JournalPage.jsx` (`P2P-02B-01`) + Penyelarasan RBAC `FIN-02` (`journal`)  
**Paket Disahkan Pemilik:** Opsi 1A + 2A + 3A + 4B

---

## 1. Indeks Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Klaim Utama yang Dibuktikan |
|---|---|
| [00_ringkasan_eksekusi_ui_2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2c/00_ringkasan_eksekusi_ui_2c.md) | Indeks 3 berkas, Bukti Uji Kesetaraan helper bersama (`validation_engine\rules.py`) dan guard RBAC (`routes\__init__.py` & `routes\transactions_api.py`), Gerbang Keselamatan Awal & Akhir (SHA-256 DB produksi, `IsReadOnly`, `git status --short`, `git diff --stat`), Matriks Foto Sebelum vs Foto Sesudah (1A, 2A, 3A, 4B), serta output mentah utuh Foto Sebelum, Verifikasi Terisolasi (a–e), `vite build`, dan `pytest`. |
| | [01_lampiran_kode_backend_ui_2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2c/01_lampiran_kode_backend_ui_2c.md) | Kutipan akhir verbatim bernomor baris eksak pada `validation_engine\rules.py` (L85–188), `routes\transactions_api.py` (L16–21, L145–241, L346–448), `routes\__init__.py` (L1–10, L67–80, L119–156, L284–314, L431), dan `core\auth.py` (`require_any_module_write` L400–452). |
| [02_lampiran_kode_frontend_ui_2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_ui_2c/02_lampiran_kode_frontend_ui_2c.md) | Kutipan akhir verbatim bernomor baris eksak pada `frontend-v2\src\api\journal.js` (L20–27), `frontend-v2\src\api\cash.js` (L22–29), `frontend-v2\src\pages\KasKeluarPage.jsx` (L4–18, L53–118, L191–284, L360–381, L453–470, L510–526, L586–614), `frontend-v2\src\pages\JournalPage.jsx` (L4–17, L48–126, L203–286, L448–469, L588–612, L652–671, L730–752), dan `frontend-v2\src\components\CashDocumentPreviewModal.jsx` (L174–193). |

---

## 2. Bukti Uji Kesetaraan

### 2.1 Helper Bersama `validation_engine\rules.py` (`_load_subledger_context` & `_is_same_or_descendant_node`)
- **Alasan Berubah:** Menghilangkan duplikasi traversal `parent_id` antara validasi backend V-04 (`check_subledger`) dan endpoint metadata UI (`GET /api/transactions/subledger-coa-rules` via `resolve_subledger_coa_rules(c)`), sekaligus memastikan UI *data-blind* mendeteksi tepat himpunan COA vendor yang sama dengan yang ditegakkan V-04 tanpa hardcode kode akun.
- **Efek Akuntansi:** Nol perubahan aturan akuntansi maupun validasi V-04:
  - `_load_subledger_context(c)` memuat 5 kunci `settings` yang identik (`akun_um_vendor`, `akun_hutang`, `akun_uang_muka_customer`, `akun_piutang`, `akun_kas_kecil`) dan seluruh baris `coa(id, kode, parent_id, is_active)`.
  - `_is_same_or_descendant_node(kode, ancestor_kode, coa_by_kode, coa_by_id)` mempertahankan semantik identik dengan `_is_same_or_descendant` lama (mengembalikan `True` jika `kode == ancestor_kode` atau `ancestor_kode` ditemukan di rantai `parent_id`, aman terhadap siklus via `visited`).
  - `check_subledger(c, payload)` mempertahankan urutan evaluasi yang identik (`akun_um_vendor` -> `vendor`, `akun_uang_muka_customer` -> `customer`, `akun_kas_kecil` -> `person`, `akun_piutang` -> `customer`, `akun_hutang` -> `vendor`) dan pesan `JournalValidationError("V-04", ...)` yang identik.
  - `resolve_subledger_coa_rules(c)` memfilter `is_active == 1` terhadap `_is_same_or_descendant_node(..., akun_um_vendor)` atau `_is_same_or_descendant_node(..., akun_hutang)` sehingga daftar `vendor_coa_kodes` untuk UI selalu 100% setara dengan himpunan COA aktif yang memicu `req == 'vendor'` di V-04.
- **Kontrak Pemanggil:**
  - `validate_journal_payload(c, payload)` tetap memanggil `check_subledger(c, payload)` dengan signature `(c, payload) -> None`.
  - `routes/transactions_api.py` memanggil `resolve_subledger_coa_rules(c) -> {"vendor_coa_kodes": [...], "akun_um_vendor_kode": str, "akun_hutang_kode": str}`.
- **Sinkronisasi Perubahan:** Satu-satunya sumber traversal berada di `_is_same_or_descendant_node` pada `validation_engine\rules.py`. Terverifikasi pada skrip terisolasi Langkah 7.1(a) dan (d) dengan kode sintetik `1991001`, `1991001-SUB1`, `2991001`, `2991001-SUB1`, serta `1991001-OFF` (nonaktif tidak ikut di `vendor_coa_kodes`).

### 2.2 Guard RBAC `FIN-02` (`routes\__init__.py` & `routes\transactions_api.py`)
- **Alasan Berubah:** `menuModules.js` memetakan `FIN-02` (`JournalPage.jsx`) ke modul `journal`, sedangkan `transactions_router` sebelumnya mengunci semua metode tulis ke `journal_entry` dan GET `/api/transactions/next-number` ke `journal_entry`.
- **Efek Akuntansi & Keamanan:** Nol perubahan efek akuntansi; penyelarasan izin dilakukan secara *fail-closed* tanpa membuka eskalasi hak akses:
  - Di `routes\__init__.py`: `(transactions_router, "journal_entry")` diubah menjadi `(transactions_router, None)` dan seluruh rute pada `transactions_router` dipasangi guard eksplisit:
    - GET `/api/transactions/next-number` & `/api/transactions/subledger-coa-rules` -> `require_any_module_view("journal_entry", "journal")`.
    - GET lainnya -> `require_any_module_view("journal_entry", "journal", "reports")`.
    - WRITE `/api/transactions` (POST) & `/api/transactions/{id}` (DELETE) -> `require_any_module_write("journal_entry", "journal")`.
    - WRITE lainnya (`/cash-receipt-print`, `/cash-disbursement-print`) -> tetap `require_module("journal_entry")`.
  - Di `routes\transactions_api.py`: `_assert_module_write_permission(c, user, "journal_entry", ...)` menegakkan isolasi domain pada `post_transaction` bila `(b.modul or '').strip().upper() != 'JU'` (`can_create`) dan pada `del_transaction` bila `h.get('modul') not in ('JU', 'GENERAL') and h.get('source_type') != 'journal_api'` (`can_delete`).
- **Kontrak Pemanggil & Sinkronisasi:** Pemegang izin `journal` dapat mengakses fitur `FIN-02` (`JU`), pemegang izin `journal_entry` tetap dapat mengakses `KK`/`KM`/`JU` & cetak kas, pemegang izin `reports` tetap hanya boleh baca (`GET`) dan ditolak `403` saat tulis, dan pemegang izin `journal` ditolak `403` saat mencoba `POST`/`DELETE` modul `KK`/`KM`. Terverifikasi pada Langkah 7.1(e).

---

## 3. Gerbang Keselamatan Awal & Akhir

### 3.1 Hash Database Produksi (`dbx\coffee - REMBRANDT.db`)
- **Baseline Wajib:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Awal (Langkah 1.1):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **Akhir (Langkah 7.4):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### 3.2 Status `IsReadOnly` Awal pada 8 Berkas Target
```text
FullName                                                                                    IsReadOnly
--------                                                                                    ----------
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKeluarPage.jsx                      False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\JournalPage.jsx                        False
C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py                                   False
C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py                                   False
C:\Users\athia\Documents\00CEPLOK 1\routes\__init__.py                                           False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\journal.js                               False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\cash.js                                  False
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\CashDocumentPreviewModal.jsx      False
```

### 3.3 `git status --short` & `git diff --stat` (Akhir)
```text
 M TEMPLATES/slip_klip_nota_a5.html
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/cash.js
 M frontend-v2/src/api/enums.js
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/journal.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/components/CashDocumentPreviewModal.jsx
 M frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SlipKlipPreviewModal.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/JournalPage.jsx
 M frontend-v2/src/pages/KasKeluarPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M routes/__init__.py
 M routes/purchase_api.py
 M routes/report_pdf_api.py
 M routes/transactions_api.py
 M validation_engine/rules.py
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

 frontend-v2/src/api/cash.js                        |   2 +
 frontend-v2/src/api/journal.js                     |   2 +
 .../src/components/CashDocumentPreviewModal.jsx    |   9 +-
 frontend-v2/src/pages/JournalPage.jsx              | 119 +++++++++++++++++---
 frontend-v2/src/pages/KasKeluarPage.jsx            |  98 ++++++++++++++--
 routes/__init__.py                                 |  48 ++++++--
 routes/transactions_api.py                         |  47 +++++++-
 validation_engine/rules.py                         | 123 ++++++++++++++-------
 8 files changed, 378 insertions(+), 70 deletions(-)
```
*(Direktori `?? audit_reports/eksekusi_ui_2c/` ditambahkan sebagai output laporan resmi UI-2C.)*

---

## 4. Matriks Foto Sebelum vs Foto Sesudah (1A, 2A, 3A, 4B)

| Paket | Aspek | Foto Sebelum | Foto Sesudah |
|---|---|---|---|
| **1A** | Sumber aturan akun wajib vendor (data-blind) | `GET /api/settings` untuk user `journal` tanpa `settings` mengembalikan `keys: []` (`has_akun_um_vendor: false`, `has_akun_hutang: false`). | `GET /api/transactions/subledger-coa-rules` mengembalikan `200 OK` dengan `vendor_coa_kodes` dinamis dari `settings` + traversal `parent_id` aktif (`["1991001", "1991001-SUB1", "2991001", "2991001-SUB1"]`) tanpa membuka `settings` sensitif. |
| **1A** | Nama vendor pada detail transaksi | `GET /api/transactions/{kode}` mengembalikan `vendor_kode: "VND-SYN-01"`, tetapi `vendor_nama` tidak tersedia (`null`). | `GET /api/transactions` dan `GET /api/transactions/{kode}` me-`LEFT JOIN vendors v ON v.kode = jl.vendor_kode` dan mengembalikan `vendor_nama` (terbukti `"PT Kopi Sintetik Satu"`). |
| **2A** | Input & validasi `vendor_kode` di `KasKeluarPage.jsx` & `JournalPage.jsx` + preview | `emptyLine` belum memiliki `vendor_kode`; form tidak menampilkan pemilih vendor kondisional; `CashDocumentPreviewModal.jsx` hanya menampilkan `coa_nama`. | `emptyLine` memiliki `vendor_kode: ''`; pemilih `<SearchableSelect />` vendor tampil kondisional saat COA berada dalam `vendorCoaSet` dengan auto-clear saat berpindah ke COA non-vendor; validasi memblokir nominal > 0 tanpa vendor; modal detail & `CashDocumentPreviewModal.jsx` menampilkan `Vendor: {nama} ({kode})`; setor DP via KK/JU langsung terbaca di `GET /api/purchase/vendor-dp-balance` dan dapat dipotong via `POTONG_DP`. |
| **3A** | Zero-hardcode & tanpa ubah berkas terlarang | — | Tidak ada kode COA hardcoded maupun role hardcoded baru; 0 perubahan pada `purchase_api.py`, `settings_api.py`, `journal_api.py`, `partner_api.py`, `coa_api.py`, `models.py`, `core/auth.py`, `main.py`, `migrations/runner.py`. |
| **4B** | Penyelarasan RBAC `FIN-02` (`journal`) & anti-eskalasi | User `journal` (tanpa `journal_entry`) tertolak `403` pada `GET /api/transactions/next-number?modul=JU` dan `POST /api/transactions` (`modul='JU'`). | User `journal` memperoleh `200 OK` pada `subledger-coa-rules`, `next-number`, `GET /api/transactions`, `POST /api/transactions` (`JU`), dan `DELETE /api/transactions/{ju_kode}`; tetap tertolak `403` pada `POST`/`DELETE` modul `KK`. User `journal_entry` tetap `200 OK` untuk `KK`; user `reports` tetap `200 OK` untuk `GET` dan `403` untuk `POST`. |

---

## 5. Output Mentah Utuh

### 5.1 Foto Sebelum (Langkah 1.3 — SQLite Temp DDL Kosong)
```text
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\core\auth.py", line 310, in _guard
    raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
fastapi.exceptions.HTTPException: 403: Akses Ditolak: Anda tidak terdaftar di modul 'journal_entry'.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\core\auth.py", line 277, in _guard
    raise HTTPException(status_code=403, detail=f"Akses Ditolak: Anda tidak terdaftar di modul '{module_key}'.")
fastapi.exceptions.HTTPException: 403: Akses Ditolak: Anda tidak terdaftar di modul 'journal_entry'.
{
  "user_jurnal_get_settings": {
    "status": 200,
    "keys": [],
    "has_akun_um_vendor": false,
    "has_akun_hutang": false
  },
  "user_jurnal_get_next_number": {
    "status": 403,
    "body": {
      "detail": "Akses Ditolak: Anda tidak terdaftar di modul 'journal_entry'."
    }
  },
  "user_jurnal_post_ju": {
    "status": 403,
    "body": {
      "detail": "Akses Ditolak: Anda tidak terdaftar di modul 'journal_entry'."
    }
  },
  "admin_get_transaction_detail": {
    "status": 200,
    "line_0_keys": [
      "branch_id",
      "coa_kode",
      "coa_nama",
      "cost_center",
      "created_at",
      "created_by",
      "customer_kode",
      "debit",
      "employee_kode",
      "header_kode",
      "id",
      "keterangan",
      "kredit",
      "link_01",
      "link_02",
      "updated_at",
      "updated_by",
      "vendor_kode",
      "worker_kode"
    ],
    "vendor_kode": "VND-SYN-01",
    "vendor_nama": null
  }
}
```

### 5.2 Verifikasi Python Terisolasi Sesudah (Langkah 7.1 a–e)
```text
COA '1990001' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '1991001' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '2991001' (Kewajiban Sintetik) normal balance KREDIT, tapi diisi DEBIT.
COA '1990001' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 1991001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 1991001): Wajib mengisi Vendor.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 419, in _validate
    validate_journal_payload(c, payload)
    ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 201, in validate_journal_payload
    check_subledger(c, payload)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\validation_engine\rules.py", line 185, in check_subledger
    raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
validation_engine.errors.JournalValidationError: [V-04] Baris 1 (COA 1991001): Wajib mengisi Vendor.

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 416, in post_transaction
    return ensure_idempotency(c, idempotency_key, _do_action)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\idempotency.py", line 26, in ensure_idempotency
    return execute_fn()
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 414, in _do_action
    hid = write_journal(c, payload)
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 74, in write_journal
    _validate(c, payload)
    ~~~~~~~~~^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\core\journal_service.py", line 425, in _validate
    raise HTTPException(400, e.message)
fastapi.exceptions.HTTPException: 400: Baris 1 (COA 1991001): Wajib mengisi Vendor.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 377, in post_transaction
    _assert_module_write_permission(c, user, "journal_entry", "can_create", "CREATE")
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 366, in _assert_module_write_permission
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 403: Akses Ditolak: Tindakan CREATE untuk modul ini memerlukan izin 'journal_entry'.
Unhandled exception
Traceback (most recent call last):
  File "C:\Users\athia\Documents\00CEPLOK 1\core\db_adapter.py", line 195, in db
    yield adapter
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 431, in del_transaction
    _assert_module_write_permission(c, user, "journal_entry", "can_delete", "DELETE")
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\athia\Documents\00CEPLOK 1\routes\transactions_api.py", line 366, in _assert_module_write_permission
    raise HTTPException(
    ...<2 lines>...
    )
fastapi.exceptions.HTTPException: 403: Akses Ditolak: Tindakan DELETE untuk modul ini memerlukan izin 'journal_entry'.
COA '1991001' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '1990001' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
COA '5990001' (Beban Sintetik) normal balance DEBIT, tapi diisi KREDIT.
{
  "write_routes_audit": [
    {
      "path": "/api/transactions/{kode}/cash-receipt-print",
      "methods": [
        "POST"
      ],
      "dep_count": 1
    },
    {
      "path": "/api/transactions/{kode}/cash-disbursement-print",
      "methods": [
        "POST"
      ],
      "dep_count": 1
    },
    {
      "path": "/api/transactions",
      "methods": [
        "POST"
      ],
      "dep_count": 1
    },
    {
      "path": "/api/transactions/{id}",
      "methods": [
        "DELETE"
      ],
      "dep_count": 1
    }
  ],
  "a_subledger_rules": {
    "status": 200,
    "body": {
      "vendor_coa_kodes": [
        "1991001",
        "1991001-SUB1",
        "2991001",
        "2991001-SUB1"
      ],
      "akun_um_vendor_kode": "1991001",
      "akun_hutang_kode": "2991001"
    },
    "user_jurnal_get_settings_keys": []
  },
  "b_kk_dp_potong_dp": {
    "kk_create_status": 200,
    "kk_create_body": {
      "ok": true,
      "id": "SYK-2611-001",
      "no_dokumen": "SYK-2611-001"
    },
    "kk_detail_status": 200,
    "kk_detail_lines_vendor": [
      {
        "coa_kode": "1990001",
        "vendor_kode": null,
        "vendor_nama": null
      },
      {
        "coa_kode": "1991001",
        "vendor_kode": "VND-SYN-01",
        "vendor_nama": "PT Kopi Sintetik Satu"
      }
    ],
    "dp_balance_after_kk": {
      "ok": true,
      "vendor_kode": "VND-SYN-01",
      "saldo": 150000,
      "saldo_sen": 15000000
    },
    "potong_dp_status": 200,
    "potong_dp_body": {
      "ok": true,
      "kode": "SYP-2611-001",
      "journal_kode": "SYP-2611-001"
    },
    "dp_balance_after_potong": {
      "ok": true,
      "vendor_kode": "VND-SYN-01",
      "saldo": 50000,
      "saldo_sen": 5000000
    },
    "gl_imbalance": []
  },
  "c_ju_dp_vendor": {
    "ju_create_status": 200,
    "ju_create_body": {
      "ok": true,
      "id": "SYJ-2611-001",
      "no_dokumen": "SYJ-2611-001"
    },
    "dp_balance_vnd2": {
      "ok": true,
      "vendor_kode": "VND-SYN-02",
      "saldo": 250000,
      "saldo_sen": 25000000
    }
  },
  "d_guard_v04_fail_closed": {
    "vendor_none": {
      "status": 400,
      "body": {
        "detail": "Baris 1 (COA 1991001): Wajib mengisi Vendor."
      }
    },
    "vendor_empty": {
      "status": 400,
      "body": {
        "detail": "Baris 1 (COA 1991001): Wajib mengisi Vendor."
      }
    }
  },
  "e_rbac_matrix_4b": {
    "user_jurnal_rules": 200,
    "user_jurnal_next_number": {
      "status": 200,
      "body": {
        "modul": "JU",
        "next_number": "SYJ-2611-002"
      }
    },
    "user_jurnal_get_transactions": 200,
    "user_jurnal_post_ju": 200,
    "user_jurnal_post_kk": {
      "status": 403,
      "body": {
        "detail": "Akses Ditolak: Tindakan CREATE untuk modul ini memerlukan izin 'journal_entry'."
      }
    },
    "user_jurnal_delete_kk": {
      "status": 403,
      "body": {
        "detail": "Akses Ditolak: Tindakan DELETE untuk modul ini memerlukan izin 'journal_entry'."
      }
    },
    "user_jurnal_delete_ju": {
      "status": 200,
      "body": {
        "ok": true
      }
    },
    "user_kas_rules": {
      "status": 200,
      "body": {
        "vendor_coa_kodes": [
          "1991001",
          "1991001-SUB1",
          "2991001",
          "2991001-SUB1"
        ],
        "akun_um_vendor_kode": "1991001",
        "akun_hutang_kode": "2991001"
      }
    },
    "user_kas_post_kk": {
      "status": 200,
      "body": {
        "ok": true,
        "id": "SYK-2611-002",
        "no_dokumen": "SYK-2611-002"
      }
    },
    "user_kas_delete_kk": {
      "status": 200,
      "body": {
        "ok": true
      }
    },
    "user_reports_get_transactions": 200,
    "user_reports_post_ju": {
      "status": 403,
      "body": {
        "detail": "Akses Ditolak: Anda tidak memiliki izin tulis pada modul ['journal_entry', 'journal']."
      }
    }
  }
}
```

### 5.3 Build Frontend Vite (`npm --prefix frontend-v2 run build`)
```text
> frontend-v2@0.0.0 build
> vite build

vite v8.3.7 building client environment for production...
transforming...
✓ 920 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                                                                                               0.48 kB │ gzip:   0.32 kB
dist/assets/index-CAIJgYnT.css                                                                                              215.86 kB │ gzip:  29.05 kB
dist/assets/index-BQACQvSp.js                                                                                             2,983.95 kB │ gzip: 662.67 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
[INEFFECTIVE_DYNAMIC_IMPORT] src/api/client.js is dynamically imported by src/layouts/Sidebar.jsx but also statically imported by src/api/admin.js, src/api/annualClosing.js, src/api/asset.js, src/api/auth.js, src/api/bank.js, ..., dynamic import will not move module into another chunk.

✓ built in 3.77s
[PLUGIN_TIMINGS] JavaScript callbacks ran for 2.3s of this 3.8s build (60%).
The slowest callbacks, timed inside each callback (the wait before a callback starts is excluded, the time it awaits is included):
  - plugin vite:prepare-out-dir renderStart (29%, 1.1s, 1 call)
Additional callback time came from the callbacks below and from callbacks under 1s.
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:asset load (174 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.
```
*(Log lengkap termasuk daftar seluruh 171 aset gambar `dist/assets/*.jpg|png` tersimpan di log eksekusi command `steps/124/output.txt`, exit code 0.)*

### 5.4 Regresi CLI (`python -m pytest tests/test_wave3c_purchase_integrity.py`)
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collected 8 items

tests\test_wave3c_purchase_integrity.py ........                         [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 539 warnings
tests/test_wave3c_purchase_integrity.py: 96 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 539 warnings
tests/test_wave3c_purchase_integrity.py: 182 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave3c_purchase_integrity.py::test_create_invoice_po_vendor_mismatch_rejected
tests/test_wave3c_purchase_integrity.py::test_manual_coa_override_guard_and_inventory_parity
tests/test_wave3c_purchase_integrity.py::test_vendor_dp_balance_cutoff_and_anti_negative
tests/test_wave3c_purchase_integrity.py::test_foreign_currency_fail_closed_guard
tests/test_wave3c_purchase_integrity.py::test_anti_regression_ppn_non_pkp_pb1_inventory_parity
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 8 passed, 1361 warnings in 15.91s ======================
```

---

## 6. Penutupan HOLD — Verifikasi RBAC Per-Flag, Modul Non-Aktif, & Gerbang Keselamatan Akhir

### 6.1 Verifikasi RBAC Per-Flag & Modul `journal` Non-Aktif (SQLite Temp DDL Kosong, 0 `_seed_data`)
```text
COA '1990001' (Aset Sintetik) normal balance DEBIT, tapi diisi KREDIT.
{
  "case_a_view_only_post_ju": {
    "status": 403,
    "body": {
      "detail": "Akses Ditolak: Anda tidak memiliki izin tulis pada modul ['journal_entry', 'journal']."
    }
  },
  "case_b_create_no_del": {
    "post_ju": {
      "status": 200,
      "body": {
        "ok": true,
        "id": "SYJ-2611-001",
        "no_dokumen": "SYJ-2611-001"
      }
    },
    "delete_ju": {
      "status": 403,
      "body": {
        "detail": "Akses Ditolak: Anda tidak memiliki izin tulis pada modul ['journal_entry', 'journal']."
      }
    }
  },
  "case_c_module_journal_inactive_post_ju": {
    "status": 403,
    "body": {
      "detail": "Akses Ditolak: Anda tidak memiliki izin tulis pada modul ['journal_entry', 'journal']."
    }
  }
}
```

### 6.2 Gerbang Keselamatan Akhir (`Get-FileHash`, `git status --short`, & Verifikasi Root Workspace)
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
 M frontend-v2/src/api/enums.js
 M frontend-v2/src/api/inventory.js
 M frontend-v2/src/api/journal.js
 M frontend-v2/src/api/purchase_order.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/components/CashDocumentPreviewModal.jsx
 M frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SlipKlipPreviewModal.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/JournalPage.jsx
 M frontend-v2/src/pages/KasKeluarPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/PurchaseOrdersPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M routes/__init__.py
 M routes/purchase_api.py
 M routes/report_pdf_api.py
 M routes/transactions_api.py
 M validation_engine/rules.py
?? audit_reports/eksekusi_ui_1a/
?? audit_reports/eksekusi_ui_1b/
?? audit_reports/eksekusi_ui_1c/
?? audit_reports/eksekusi_ui_2a/
?? audit_reports/eksekusi_ui_2b/
?? audit_reports/eksekusi_ui_2c/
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

Name                    
----                    
main.py                 
pack_from_anchor_full.py
run_coffee_graphify.py  
run_graphify_build.py   
run_graphify_detect.py  
run_graphify_extract.py 
run_graphify_step9.py   
seed_pilar_settings.py  
```
*(Tidak ada skrip uji sementara di root/workspace; berkas uji sementara berada di direktori scratch terpisah dan menggunakan SQLite temp yang otomatis dibersihkan.)*
