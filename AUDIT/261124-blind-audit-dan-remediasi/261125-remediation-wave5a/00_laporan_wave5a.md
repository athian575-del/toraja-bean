# LAPORAN EKSEKUSI REMEDIASI WAVE 5A — ISOLASI MULTI-CABANG PAYROLL, KASBON & AP

## 1. Indeks Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Isi & Klaim yang Dibuktikan |
|---|---|
| `audit_reports/remediation_wave5a/00_laporan_wave5a.md` | Status Hard Stop (SHA-256 awal/akhir `dbx\coffee - REMBRANDT.db` & `git status`), hasil verifikasi kontrak pemanggil + DDL `upah_biaya_lapangan` + `kasbon_repo.py`, Foto Sebelum vs Foto Sesudah mentah in-memory, serta output mentah utuh `pytest tests/test_wave5a_multibranch_payroll_kasbon_ap.py`. |
| `audit_reports/remediation_wave5a/01_kode_akhir_wave5a.md` | Kutipan ISI AKHIR verbatim utuh bernomor baris (tanpa pemotongan) untuk `payroll/repositories/upah_repo.py` (L1-86), `payroll/repositories/gaji_repo.py` (L1-62), `payroll/repositories/gaji_mingguan_repo.py` (L1-95), seluruh fungsi yang diubah di `payroll/services/kasbon_service.py`, dan seluruh 4 fungsi yang diubah di `routes/purchase_api.py`. |

---

## 2. Status Hard Stop & Gerbang Keselamatan

- **Baseline SHA-256 (`dbx\coffee - REMBRANDT.db`):** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **SHA-256 Awal:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (IDENTIK)
- **SHA-256 Akhir:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (IDENTIK)
- **Hard Stop Kontrak Pemanggil:** TIDAK TERPICU — seluruh pemanggil langsung (`upah_service.py`, `gaji_service.py`, `gaji_mingguan_service.py`, `pdf_api_router.py`, `payroll_api_router.py`) menangani `None` / `[]` dengan aman.
- **Hard Stop `kasbon_repo.py`:** TIDAK TERPICU — seluruh query operasional di `payroll/repositories/kasbon_repo.py` sudah memfilter `branch_id = get_current_branch_id(c)`.
- **Hard Stop Tes / Selisih Tak Terduga:** TIDAK TERPICU — seluruh 6 skenario uji pada `tests/test_wave5a_multibranch_payroll_kasbon_ap.py` lulus (`6 passed`).

### Output Mentah `Get-FileHash` & `git status --short` + `git diff --stat` (Akhir)

```text
Algorithm       Hash                                                                   Path
---------       ----                                                                   ----
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...

 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/gaji_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/services/kasbon_service.py
 M routes/direct_sales_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/purchase_api.py
 M routes/report_pdf_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/observasi_wave5/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py

 payroll/repositories/gaji_mingguan_repo.py | 23 +++++++++----
 payroll/repositories/gaji_repo.py          | 15 ++++++---
 payroll/repositories/upah_repo.py          | 25 ++++++++++----
 payroll/services/kasbon_service.py         | 52 +++++++++++++++++++++++-------
 routes/purchase_api.py                     | 49 ++++++++++++++++++++--------
 5 files changed, 124 insertions(+), 40 deletions(-)
```

---

## 3. Verifikasi DDL, `kasbon_repo.py`, dan Kontrak Pemanggil (Langkah 1.2)

### 3.1. DDL `upah_biaya_lapangan` (`migrations/runner.py` L1082-1091)

```sql
    CREATE TABLE IF NOT EXISTS upah_biaya_lapangan (
        header_kode TEXT NOT NULL REFERENCES upah_header(kode) ON DELETE RESTRICT,
        id         INTEGER NOT NULL,
        kategori   TEXT NOT NULL CHECK(kategori IN('BBM_PARKIR','KONSUMSI','LAIN_LAIN')),
        nominal    INTEGER NOT NULL DEFAULT 0,
        coa_kode   TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        keterangan TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```

**Kesimpulan Fakta DDL:** `upah_biaya_lapangan` **tidak memiliki kolom `branch_id`**. Oleh karena itu `UpahRepository.get_biaya_lapangan` diisolasi melalui `JOIN upah_header uh ON uh.kode=ubl.header_kode WHERE ubl.header_kode=? AND uh.branch_id=?` (tanpa `ubl.branch_id`).

### 3.2. Audit `payroll/repositories/kasbon_repo.py` (L1-131)

- `get_all` (L9-22): menggunakan `branch_id = get_current_branch_id(c)` dan `WHERE k.branch_id=? AND k.is_active=1`.
- `create` (L25-39): menyuntikkan `branch_id = get_current_branch_id(c)` pada `INSERT INTO kasbon(...)`.
- `update` (L42-59): menggunakan `WHERE kode=? AND branch_id=? AND status='DRAFT' AND is_active=1`.
- `disburse` (L62-84): menggunakan `WHERE kode=? AND branch_id=? AND status='DRAFT' AND is_active=1`.
- `get_by_kode` (L94-96): menggunakan `WHERE kode=? AND branch_id=? AND is_active=1`.
- `get_voucher_data` (L99-116): menggunakan `WHERE k.kode = ? AND k.branch_id = ?`.
- `void` (L119-130): menggunakan `WHERE kode=? AND branch_id=? AND is_active=1`.
- `get_last_kode` (L87-91): `SELECT kode FROM kasbon WHERE kode LIKE ? ORDER BY kode DESC LIMIT 1` tidak memfilter `branch_id` karena `kasbon.kode` adalah `PRIMARY KEY` global dan tidak dipanggil di `kasbon_service.py` / `payroll_api_router.py` (penomoran menggunakan `generate_kode`).
- **Catatan Kontrak `get_by_kode` vs `KasbonService`:** Karena `KasbonRepository.get_by_kode` sudah memfilter `branch_id=?`, pemanggilan langsung terhadap `get_by_kode` untuk kasbon cabang lain mengembalikan `None` (sebelumnya memicu HTTP 404 pada `post_pelunasan`, `post_pelunasan_reimb`, dan `del_kasbon`). Sesuai spesifikasi Langkah 3.3 dan Langkah 5.1 agar 3 operasi tersebut menolak HTTP 403 untuk kasbon milik cabang lain tanpa mengubah `kasbon_repo.py`, `kasbon_service.py` memeriksa keberadaan `SELECT branch_id FROM kasbon WHERE kode=? AND is_active=1` saat `kb` bernilai `None` lalu melempar HTTP 403 `"Otorisasi ditolak. Kasbon milik cabang lain."`, sekaligus tetap mempertahankan guard `if kb.get('branch_id', branch_id) != branch_id: raise HTTPException(403, ...)`.

### 3.3. Verifikasi Kontrak Pemanggil Langsung (READ-ONLY)

| Pemanggil | Pemanggilan Repo & Penanganan `None` / `[]` | Status Kontrak |
|---|---|---|
| `payroll/services/upah_service.py` | `get_upah` (L910) iterasi hasil `get_headers`; `get_upah_detail` (L923-925) melempar `HTTPException(404)` bila `None`; `put_upah` (L1024-1026) melempar `HTTPException(404)` bila `None`; `del_upah` (L1125-1127) mengembalikan `{"ok": True}` bila `not header`. | AMAN / TIDAK PECAH |
| `payroll/services/gaji_service.py` | `get_gaji` (L1060) iterasi hasil `get_headers`; `put_gaji` (L1167-1169) melempar `HTTPException(404)` bila `None`; `del_gaji` (L1260-1262) mengembalikan `{"ok": True}` bila `not header`; `calculate_draft_gaji`/`post_gaji`/`put_gaji` (L1052, L1096, L1181) membaca `weekly_bruto_map.get(emp_kode, 0)`. | AMAN / TIDAK PECAH |
| `payroll/services/gaji_mingguan_service.py` | `get_gaji_mingguan` (L201) iterasi hasil `get_headers`; `put_gaji_mingguan` (L290-292) melempar `HTTPException(404)` bila `None`; `del_gaji_mingguan` (L390-392) mengembalikan `{"ok": True}` bila `not header`. | AMAN / TIDAK PECAH |
| `payroll/routes/pdf_api_router.py` | `print_upah_pdf` (L206) & `print_upah_slip_official` (L237) memanggil `get_upah_detail` (404 bila `None`); `preview_gaji_pdf` (L293-295) & `print_gaji_pdf` (L308-310) melempar 404 bila `None`; `preview_gaji_mingguan_pdf` (L327-329) & `print_gaji_mingguan_pdf` (L343-345) melempar 404 bila `None`. | AMAN / TIDAK PECAH |
| `payroll/routes/payroll_api_router.py` | `get_gaji_mingguan_consolidatable` (L782) langsung mengembalikan `GajiMingguanRepository.get_consolidatable_headers(c)` (`list`). | AMAN / TIDAK PECAH |

---

## 4. Foto Sebelum vs Foto Sesudah (In-Memory Zero-Seed)

### 4.1. Output Mentah Foto Sebelum (Sebelum Perbaikan)

```text
UPAH_HEADERS_LEAK: ['UPH-B2']
UPAH_LINES_LEAK: 1
UPAH_BL_LEAK: 1
UPAH_BY_KODE_LEAK: UPH-B2
GAJI_HEADERS_LEAK: ['GAJ-B2']
GAJI_LINES_LEAK: 1
GAJI_BY_KODE_LEAK: GAJ-B2
GJM_HEADERS_LEAK: ['GJM-B2']
GJM_LINES_LEAK: 1
GJM_BY_KODE_LEAK: GJM-B2
GJM_CONSOLIDATABLE_10101: []
GJM_CONSOLIDATABLE_BRANCH0_LEAK: ['GJM-B2']
GJM_BRUTO_LEAK: {'EMP-Z1': 2800000}
KASBON_BS_BRANCH_FAIL: 404 Mutasi bank tidak ditemukan atau rekening bank tidak aktif pada cabang.
KASBON_CROSS_CC_LEAK: {'ok': True, 'kode': 'ZKS-2610-001', 'status': 'DRAFT'}
KASBON_post_pelunasan_CROSS_BRANCH: 404 Kasbon tidak ditemukan atau tidak aktif
KASBON_post_pelunasan_reimb_CROSS_BRANCH: 404 Kasbon tidak ditemukan atau tidak aktif
KASBON_del_kasbon_CROSS_BRANCH: 404 Kasbon tidak ditemukan atau sudah tidak aktif
AP_UPDATE_STATUS_LEAK: LUNAS
AP_GET_INVOICES_LEAK: [('PINV-101', 12000.0, -2000.0)]
AP_GET_INVOICE_PAYMENTS_LEN_AND_PAID: 4 12000.0 [None, None, 'BS-DUP-1', 'BS-DUP-2']
AP_VOID_INV_BLOCKED_LEAK: 400 Dokumen tidak dapat divoid karena sudah memiliki mutasi bank (Bank Statement) aktif yang tertaut. Batalkan pelunasan Bank terlebih dahulu.
```

### 4.2. Output Mentah Foto Sesudah (Sesudah Perbaikan)

```text
UPAH_HEADERS_AFTER: []
UPAH_LINES_AFTER: 0
UPAH_BL_AFTER: 0
UPAH_BY_KODE_AFTER: None
GAJI_HEADERS_AFTER: []
GAJI_LINES_AFTER: 0
GAJI_BY_KODE_AFTER: None
GJM_HEADERS_AFTER: []
GJM_LINES_AFTER: 0
GJM_BY_KODE_AFTER: None
GJM_CONSOLIDATABLE_10101: []
GJM_CONSOLIDATABLE_BRANCH0_AFTER: []
GJM_BRUTO_AFTER: {}
KASBON_BS_BRANCH_AFTER: BS-101-1 BNK-101 8102001
KASBON_CROSS_CC_AFTER: 400 Proyek 'PRJ-202' tidak ditemukan pada cabang aktif.
KASBON_post_pelunasan_CROSS_BRANCH_AFTER: 403 Otorisasi ditolak. Kasbon milik cabang lain.
KASBON_post_pelunasan_reimb_CROSS_BRANCH_AFTER: 403 Otorisasi ditolak. Kasbon milik cabang lain.
KASBON_del_kasbon_CROSS_BRANCH_AFTER: 403 Otorisasi ditolak. Kasbon milik cabang lain.
AP_UPDATE_STATUS_AFTER: PARTIAL
AP_GET_INVOICES_AFTER: [('PINV-101', 2000.0, 8000.0)]
AP_GET_INVOICE_PAYMENTS_LEN_AND_PAID_AFTER: 1 2000.0 ['BS-DUP-1']
AP_VOID_INV_AFTER: {'ok': True} VOID
```

---

## 5. Output Mentah Utuh Pengujian Zero-Seed

Perintah: `py -m pytest tests/test_wave5a_multibranch_payroll_kasbon_ap.py -v --tb=short`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 6 items

tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_upah_repo_branch_isolation PASSED [ 16%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_gaji_repo_branch_isolation PASSED [ 33%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_gaji_mingguan_repo_branch_isolation PASSED [ 50%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_kasbon_service_non_head_bank_and_draft_conflict PASSED [ 66%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_kasbon_service_cross_branch_guards_and_cost_center PASSED [ 83%]
tests/test_wave5a_multibranch_payroll_kasbon_ap.py::test_purchase_api_ap_branch_and_ref_module_isolation PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 316; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 316; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 6 passed, 1074 warnings in 2.26s =======================
```
