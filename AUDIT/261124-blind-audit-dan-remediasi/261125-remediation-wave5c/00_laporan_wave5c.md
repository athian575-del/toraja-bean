# LAPORAN REMEDIASI WAVE 5C — VALIDASI RAB & AKURASI REALISASI RAB-PO-PI

**Proyek:** `coffeecoGL` (DBV-87)
**Tanggal:** 2026-11-25
**Akar Masalah:**
1. **F-03B-09:** Ketiadaan/lemahnya validasi relasional `rab_komponen_kode` terhadap proyek (`cost_center`), cabang aktif (`branch_id`), dan status versi RAB `APPROVED` (`is_active = 1`) pada modul PO (`routes/purchase_order_api.py`) serta Faktur Pembelian & Instant Cash (`routes/purchase_api.py`).
2. **P2P-02A-13 (Backend):** Cacat metrik realisasi dan eksposur komitmen di `core/po_match_service.py:get_variance_report` (`realisasi_invoice` memakai `pil.nominal` bruto tanpa diskon & tanpa pajak diserap Non-PKP/PB1; `flag == 'RISK'` mengabaikan eksposur gabungan sisa komitmen PO terbuka + realisasi non-PO/kas kecil; serta belum adanya isolasi `branch_id` di endpoint `rab-realization`).

---

## 1. Indeks Berkas Laporan

| No | Berkas | Klaim yang Dibuktikan |
|---|---|---|
| 1 | `audit_reports/remediation_wave5c/00_laporan_wave5c.md` | Status Hard Stop (SHA-256 DB, `git status --short`, `git diff --stat`), verifikasi pemanggil, Uji Kesetaraan `validate_rab_komponen_link`, Foto Sebelum vs Foto Sesudah (in-memory Zero-Seed), dan output mentah utuh `pytest`. |
| 2 | `audit_reports/remediation_wave5c/01_kode_akhir_wave5c.md` | Kutipan isi akhir verbatim bernomor baris untuk seluruh blok berubah pada `core/po_match_service.py`, `routes/purchase_order_api.py`, dan `routes/purchase_api.py`. |
| 3 | `tests/test_wave5c_rab_validation_and_variance.py` | Suite uji Zero-Seed (25 test cases) yang membangun database langsung dari `_create_database` tanpa `_seed_data`. |

---

## 2. Status Hard Stop & Ruang Lingkup

| Pemeriksaan | Hasil | Status |
|---|---|---|
| SHA-256 Awal `dbx\coffee - REMBRANDT.db` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | IDENTIK BASELINE |
| SHA-256 Akhir `dbx\coffee - REMBRANDT.db` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | IDENTIK BASELINE |
| Pemanggil `get_variance_report` & `_validate_po_payload_refs` | Hanya `routes/purchase_order_api.py` (L24, L32, L161, L245, L494) | AMAN (tidak ada pemanggil lain) |
| Modifikasi Kode Produksi | Hanya `core/po_match_service.py`, `routes/purchase_order_api.py`, `routes/purchase_api.py` | SESUAI RUANG LINGKUP |
| Berkas Terlarang (`frontend-v2/`, `migrations/runner.py`, `routes/petty_cash_api.py`, DB fisik) | Tidak disentuh | AMAN |

### Output Verifikasi Pemanggil Aktif

Perintah:
```powershell
py -c "
import pathlib
root = pathlib.Path('.')
for p in root.rglob('*.py'):
    parts = p.parts
    if any(x in parts for x in ('tests', 'audit_reports', '.venv', 'venv', '__pycache__', '.git')):
        continue
    if any(part.startswith('.pytest') for part in parts):
        continue
    txt = p.read_text(encoding='utf-8', errors='ignore')
    for i, line in enumerate(txt.splitlines(), 1):
        if 'get_variance_report' in line or '_validate_po_payload_refs' in line:
            print(f'{p}:{i}:{line}')
"
```

Output mentah utuh:
```text
core\po_match_service.py:363:# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-12 K-15: Integrasi realisasi petty_cash_lines ke get_variance_report]
core\po_match_service.py:364:# [OVERRIDE FROZEN FILE: core/po_match_service.py — T-13 K-16: Guard status/branch_id komitmen PO & realisasi invoice pada get_variance_report]
core\po_match_service.py:365:def get_variance_report(c, project_kode: str) -> dict:
routes\purchase_order_api.py:24:from core.po_match_service import get_po_consumption, get_po_item_variance, get_variance_report  # [PO-MATCH F3]
routes\purchase_order_api.py:32:def _validate_po_payload_refs(c, payload: PurchaseOrderPayload, branch_id: int) -> None:
routes\purchase_order_api.py:161:            _validate_po_payload_refs(c, payload, branch_id)
routes\purchase_order_api.py:245:        _validate_po_payload_refs(c, payload, branch_id)
routes\purchase_order_api.py:494:            return get_variance_report(c, project_kode)
```

### Output Mentah Utuh `Get-FileHash`, `git status --short`, dan `git diff --stat` (Akhir)

```text
Algorithm       Hash                                                                   Path                            
---------       ----                                                                   ----                            
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...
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
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M core/po_match_service.py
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
 M routes/purchase_order_api.py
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
?? audit_reports/remediation_wave5a/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py
?? tests/test_wave5c_rab_validation_and_variance.py
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          | 172 +++--
 core/commercial_tax_settlement_service.py          |  85 ++-
 core/inventory_valuation.py                        |  85 +--
 core/po_match_service.py                           | 209 +++++-
 frontend-v2/src/pages/DirectSalesPage.jsx          |  32 +-
 frontend-v2/src/pages/InventoryStocktakePage.jsx   |  31 +-
 payroll/repositories/gaji_mingguan_repo.py         |  23 +-
 payroll/repositories/gaji_repo.py                  |  15 +-
 payroll/repositories/upah_repo.py                  |  25 +-
 payroll/services/kasbon_service.py                 |  52 +-
 routes/direct_sales_api.py                         |   9 +-
 routes/inventory_api.py                            | 312 +++++---
 routes/inventory_return_api.py                     | 164 +++--
 routes/purchase_api.py                             |  72 +-
 routes/purchase_order_api.py                       |  25 +-
 routes/report_pdf_api.py                           |  50 +-
 routes/sales_api.py                                |  34 +-
 19 files changed, 1853 insertions(+), 452 deletions(-)
```
*(Berkas selain `core/po_match_service.py`, `routes/purchase_order_api.py`, `routes/purchase_api.py`, dan `tests/test_wave5c_rab_validation_and_variance.py` adalah perubahan kerja yang sudah ada sebelum Wave 5C dimulai.)*

---

## 3. Bukti Uji Kesetaraan — `validate_rab_komponen_link`

Helper terpusat `validate_rab_komponen_link(c, rab_komponen_kode, cost_center, branch_id, *, line_idx=None)` di `core/po_match_service.py` (L171-214) dipakai bersama oleh 3 titik masuk transaksi:
1. `routes/purchase_order_api.py:_validate_po_payload_refs` (L57-68, dipanggil oleh `create_purchase_order` L173 dan `update_purchase_order` L257).
2. `routes/purchase_api.py:create_invoice` (L892-901).
3. `routes/purchase_api.py:create_instant_cash` (L2276-2285).

| Aspek Uji Kesetaraan | Rincian |
|---|---|
| **Alasan Berubah** | Sebelumnya, PO hanya memeriksa `SELECT kode FROM rab_komponen WHERE kode = ?` tanpa memeriksa `cost_center`, `branch_id`, `rv.status = 'APPROVED'`, maupun `rv.is_active = 1`. Sementara `create_invoice` dan `create_instant_cash` tidak memvalidasi `rab_komponen_kode` sama sekali (kode tidak ada jatuh menjadi `sqlite3.IntegrityError` / HTTP 500, sedangkan kode lintas proyek / lintas cabang / `DRAFT` lolos ke database). |
| **Efek Akuntansi** | Nol mutasi jurnal maupun tabel akuntansi pada fungsi validasi (`validate_rab_komponen_link` murni *read-only* `SELECT` fail-closed). Dengan menegakkan aturan relasional identik dengan `routes/petty_cash_api.py:1361-1392`, hanya komponen RAB pada versi `APPROVED` aktif milik proyek (`rp.cost_center`) dan cabang (`rp.branch_id`) yang dapat ditautkan ke komitmen PO maupun realisasi faktur pembelian/tunai, mencegah pencemaran laporan realisasi RAB dan kesalahan atribusi biaya proyek. |
| **Kontrak Pemanggil** | Input: `(c, rab_komponen_kode: Optional[str], cost_center: Optional[str], branch_id: int, *, line_idx: Optional[int] = None) -> None`. Mengembalikan `None` jika `rab_komponen_kode` kosong/`None`. Mengangkat `ValueError` jika `cost_center` kosong atau join `rab_komponen -> rab_item -> rab_kelompok -> rab_fase -> rab_version -> rab_project` gagal memenuhi `rk.kode = :komponen_kode`, `rp.cost_center = :cost_center`, `rp.branch_id = :branch_id`, `UPPER(rv.status) = 'APPROVED'`, `COALESCE(rv.is_active, 1) = 1`. Ketiga route menangkap `ValueError` dan menerjemahkannya ke `HTTPException(400, str(ve))`. *(Catatan urutan eksekusi pada `create_invoice` & `create_instant_cash`: karena `inv_item_kode` wajib dan `validate_placement` tetap dipertahankan di Langkah A L805/L2209, payload dengan `rab_komponen_kode` tanpa `cost_center` masih ditolak lebih awal oleh `validate_placement` dengan HTTP 422, sedangkan `validate_rab_komponen_link` di loop baris menolak kasus non-existent / lintas proyek / lintas cabang / `DRAFT` / nonaktif dengan HTTP 400).* |
| **Sinkronisasi Perubahan** | Seluruh aturan validasi relasional komponen RAB di PO, Purchase Invoice, dan Instant Cash kini dikendalikan satu pintu di `core/po_match_service.py:validate_rab_komponen_link`, selaras 100% dengan kontrak `routes/petty_cash_api.py:1361-1392`. Perubahan aturan di masa depan pada helper ini otomatis sinkron untuk seluruh jalur P2P. |

---

## 4. Foto Sebelum vs Foto Sesudah (In-Memory Zero-Seed)

Dijalankan menggunakan skrip in-memory Zero-Seed (`_create_database` saja, 0 `_seed_data`) terhadap cabang sintetik `10101` (`CC-A1`, proyek `PRJ-A1` pagu `100000000` sen = Rp 1.000.000), proyek lain `PRJ-A2` (`CC-A2`, cabang `10101`), dan proyek cabang lain `PRJ-B1` (`CC-B1`, cabang `20202`).

### Foto Sebelum (Output Mentah Utuh)

Perintah: `py "C:\Users\athia\.gemini\antigravity\brain\6416f7c8-a594-48d2-bd5d-705b6f0c023c\scratch\foto_sebelum.py"`

```text
C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
  PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
  return self.__pydantic_serializer__.to_python(
COA 'SYN-AP-01' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
COA 'SYN-BNK-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
COA 'SYN-AP-01' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
COA 'SYN-BNK-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
COA 'SYN-AP-01' (Liabilitas) normal balance KREDIT, tapi diisi DEBIT.
COA 'SYN-BNK-01' (Aset) normal balance DEBIT, tapi diisi KREDIT.
=== 1. PO _validate_po_payload_refs ===
PO cross-project RK-A2-APP: LOLOS
PO cross-branch RK-B1-APP: LOLOS
PO DRAFT version RK-A1-DFT: LOLOS
=== 2. create_invoice ===
Invoice invalid RK-NONEXIST: ERROR IntegrityError (): FOREIGN KEY constraint failed
Invoice cross-project RK-A2-APP: LOLOS -> {'ok': True, 'kode': 'XPI-2610-001', 'total': Decimal('100000')}
Invoice cross-branch RK-B1-APP: LOLOS -> {'ok': True, 'kode': 'XPI-2610-002', 'total': Decimal('100000')}
Invoice DRAFT RK-A1-DFT: LOLOS -> {'ok': True, 'kode': 'XPI-2610-003', 'total': Decimal('100000')}
=== 3. create_instant_cash ===
InstantCash invalid RK-NONEXIST: ERROR IntegrityError (): FOREIGN KEY constraint failed
InstantCash cross-project RK-A2-APP: LOLOS -> {'ok': True, 'inv_kode': 'XPI-2610-004', 'pay_kode': 'XPY-2610-001'}
InstantCash cross-branch RK-B1-APP: LOLOS -> {'ok': True, 'inv_kode': 'XPI-2610-005', 'pay_kode': 'XPY-2610-002'}
InstantCash DRAFT RK-A1-DFT: LOLOS -> {'ok': True, 'inv_kode': 'XPI-2610-006', 'pay_kode': 'XPY-2610-003'}
=== 4. get_variance_report ===
PRJ-A1 Variance BEFORE: {
  "project_kode": "PRJ-A1",
  "nama_proyek": "PRJ-A1",
  "cost_center": "CC-A1",
  "components": [
    {
      "komponen_kode": "RK-A1-APP",
      "uraian": "Komp A1",
      "tipe": "JASA",
      "inv_item_kode": null,
      "pagu": 100000000,
      "komitmen_po": 60000000,
      "realisasi_invoice": 50000000,
      "realisasi_petty_cash": 0,
      "realisasi_total": 50000000,
      "deviasi_pagu_vs_realisasi": -50000000,
      "flag": "OK"
    }
  ],
  "total": {
    "pagu": 100000000,
    "komitmen_po": 60000000,
    "realisasi_invoice": 50000000,
    "realisasi_petty_cash": 0,
    "realisasi_total": 50000000
  }
}
PRJ-B1 cross-branch BEFORE: LOLOS -> {'project_kode': 'PRJ-B1', 'nama_proyek': 'PRJ-B1', 'cost_center': 'CC-B1', 'components': [], 'total': {'pagu': 0, 'komitmen_po': 0, 'realisasi_invoice': 0, 'realisasi_petty_cash': 0, 'realisasi_total': 0}}
```

### Foto Sesudah (Output Mentah Utuh)

Perintah: `py "C:\Users\athia\.gemini\antigravity\brain\6416f7c8-a594-48d2-bd5d-705b6f0c023c\scratch\foto_sebelum.py"`

```text
=== 1. PO _validate_po_payload_refs ===
PO cross-project RK-A2-APP: REJECTED HTTPException (400): 400: Baris 1: Komponen RAB 'RK-A2-APP' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
PO cross-branch RK-B1-APP: REJECTED HTTPException (400): 400: Baris 1: Komponen RAB 'RK-B1-APP' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
PO DRAFT version RK-A1-DFT: REJECTED HTTPException (400): 400: Baris 1: Komponen RAB 'RK-A1-DFT' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
=== 2. create_invoice ===
Invoice invalid RK-NONEXIST: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-NONEXIST' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
Invoice cross-project RK-A2-APP: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-A2-APP' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
Invoice cross-branch RK-B1-APP: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-B1-APP' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
Invoice DRAFT RK-A1-DFT: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-A1-DFT' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
=== 3. create_instant_cash ===
InstantCash invalid RK-NONEXIST: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-NONEXIST' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
InstantCash cross-project RK-A2-APP: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-A2-APP' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
InstantCash cross-branch RK-B1-APP: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-B1-APP' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
InstantCash DRAFT RK-A1-DFT: ERROR HTTPException (400): 400: Baris 1: Komponen RAB 'RK-A1-DFT' tidak ditemukan, belum berstatus APPROVED pada versi aktif, atau bukan milik proyek 'CC-A1' pada cabang aktif.
=== 4. get_variance_report ===
PRJ-A1 Variance BEFORE: {
  "project_kode": "PRJ-A1",
  "nama_proyek": "PRJ-A1",
  "cost_center": "CC-A1",
  "components": [
    {
      "komponen_kode": "RK-A1-APP",
      "uraian": "Komp A1",
      "tipe": "JASA",
      "inv_item_kode": null,
      "pagu": 100000000,
      "komitmen_po": 60000000,
      "komitmen_sisa_po": 60000000,
      "realisasi_invoice": 48400000,
      "realisasi_petty_cash": 0,
      "realisasi_total": 48400000,
      "eksposur_total": 108400000,
      "deviasi_pagu_vs_realisasi": -51600000,
      "flag": "RISK"
    }
  ],
  "total": {
    "pagu": 100000000,
    "komitmen_po": 60000000,
    "komitmen_sisa_po": 60000000,
    "realisasi_invoice": 48400000,
    "realisasi_petty_cash": 0,
    "realisasi_total": 48400000,
    "eksposur_total": 108400000
  }
}
PRJ-B1 cross-branch BEFORE: ERROR -> 404: Proyek RAB 'PRJ-B1' tidak ditemukan pada cabang aktif.
```

---

## 5. Output Mentah Utuh Pytest (`tests/test_wave5c_rab_validation_and_variance.py`)

Perintah: `py -m pytest tests/test_wave5c_rab_validation_and_variance.py -v --tb=short`

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 25 items

tests/test_wave5c_rab_validation_and_variance.py::test_validate_rab_komponen_link_helper PASSED [  4%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA-CC-X1] PASSED [  8%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-APP-None] PASSED [ 12%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X2-APP-CC-X1] PASSED [ 16%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-Y1-APP-CC-X1] PASSED [ 20%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-DFT-CC-X1] PASSED [ 24%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_rejects_invalid_rab_komponen_http_400[RK-X1-INA-CC-X1] PASSED [ 28%]
tests/test_wave5c_rab_validation_and_variance.py::test_po_accepts_valid_approved_rab_komponen PASSED [ 32%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA] PASSED [ 36%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X2-APP] PASSED [ 40%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-Y1-APP] PASSED [ 44%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X1-DFT] PASSED [ 48%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_invalid_rab_komponen_http_400[RK-X1-INA] PASSED [ 52%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_rejects_missing_cost_center_with_rab_komponen PASSED [ 56%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_and_instant_cash_accept_valid_rab_komponen PASSED [ 60%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-TIDAK-ADA] PASSED [ 64%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X2-APP] PASSED [ 68%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-Y1-APP] PASSED [ 72%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X1-DFT] PASSED [ 76%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_invalid_rab_komponen_http_400[RK-X1-INA] PASSED [ 80%]
tests/test_wave5c_rab_validation_and_variance.py::test_create_instant_cash_rejects_missing_cost_center_with_rab_komponen PASSED [ 84%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_open_po_plus_non_po_invoice_risk PASSED [ 88%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_realization_net_discount_and_tax_absorption_non_pkp_vs_pkp PASSED [ 92%]
tests/test_wave5c_rab_validation_and_variance.py::test_variance_report_combined_exposure_risk_partial_closed_and_over PASSED [ 96%]
tests/test_wave5c_rab_validation_and_variance.py::test_rab_realization_endpoint_branch_isolation PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

tests/test_wave5c_rab_validation_and_variance.py::test_create_invoice_and_instant_cash_accept_valid_rab_komponen
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\pydantic\main.py:464: UserWarning: Pydantic serializer warnings:
    PydanticSerializationUnexpectedValue(Expected `decimal` - serialized value may not be as expected [field_name='nominal_diskon', input_value=0, input_type=int])
    return self.__pydantic_serializer__.to_python(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 25 passed, 1075 warnings in 2.68s ======================
```
