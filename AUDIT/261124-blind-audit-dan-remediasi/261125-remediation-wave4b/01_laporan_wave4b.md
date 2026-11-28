# Laporan Eksekusi Wave 4B — Integritas Pengembalian Material Proyek

## 1. Indeks Berkas & Klaim yang Dibuktikan

| Berkas | Klaim / Bukti yang Dimuat |
|---|---|
| `audit_reports/remediation_wave4b/01_laporan_wave4b.md` | Pra-cek SHA-256 baseline & akhir, status `IsReadOnly`, hasil `Select-String` pemanggil lintas `routes/`, `core/`, `frontend-v2/src/`, ringkasan perubahan bedah A–D beserta baris eksak pada `routes/inventory_return_api.py`, ringkasan Foto Sebelum vs Foto Sesudah, dan output `git status --short`. |
| `audit_reports/remediation_wave4b/02_lampiran_kode_dan_test_wave4b.md` | Isi akhir verbatim utuh seluruh bagian berubah `routes/inventory_return_api.py` (baris 1–484), isi verbatim utuh `tests/test_wave4b_project_material_return.py` (baris 1–641), serta output mentah penuh pytest Foto Sebelum (6 failed) dan Foto Sesudah (6 passed). |
| `routes/inventory_return_api.py` | Implementasi produksi target tunggal Wave 4B. |
| `tests/test_wave4b_project_material_return.py` | Suite uji Zero-Contamination baru (DDL `_create_database` murni, 0 `_seed_data`, data sintetik 2 cabang). |

---

## 2. Pra-Cek & Integritas File Target

### A. SHA-256 `dbx\coffee - REMBRANDT.db` (Awal & Akhir)

Baseline yang ditetapkan: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.

Output Pra-Cek Awal (`Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List` & `Get-Item "routes\inventory_return_api.py" | Select-Object FullName, IsReadOnly`):

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db




FullName                                                           IsReadOnly
--------                                                           ----------
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_return_api.py      False
```

Output Verifikasi Akhir (`Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List`):

```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Status: Hash SHA-256 DB identik sebelum dan sesudah eksekusi; `IsReadOnly = False`.

### B. Hasil `Select-String` Pemanggil (`routes/`, `core/`, `frontend-v2/src/`)

Perintah 1:
`Select-String -Path "routes\*.py","core\*.py" -Pattern "project-returns|void_project_material_return"; Get-ChildItem -Path "frontend-v2\src" -Recurse -File -ErrorAction SilentlyContinue | Select-String -Pattern "project-returns|void_project_material_return"`

```text
routes\inventory_return_api.py:83:@router.post("/inventory/project-returns")
routes\inventory_return_api.py:312:@router.post("/inventory/project-returns/{mv_kode}/void")
routes\inventory_return_api.py:313:def void_project_material_return(
routes\inventory_return_api.py:426:@router.get("/inventory/project-returns")
routes\inventory_return_api.py:482:@router.get("/inventory/project-returns/{mv_kode}")
```

Perintah 2 (verifikasi impor router/fungsi modul):
`Select-String -Path "*.py","routes\*.py","core\*.py" -Pattern "inventory_return_api|create_project_material_return|void_project_material_return"`

```text
routes\inventory_return_api.py:1:# routes/inventory_return_api.py — WS-7: Project Material Return-to-Stock
routes\inventory_return_api.py:84:def create_project_material_return(
routes\inventory_return_api.py:313:def void_project_material_return(
routes\__init__.py:47:from .inventory_return_api import router as inventory_return_router  # WS-7
```

Kesimpulan Pra-Cek: Tidak ada pemanggil aktif di backend (`routes/`, `core/`) maupun `frontend-v2/src/` yang bergantung pada query param `void_reason` pada `void_project_material_return`.

---

## 3. Ringkasan Perubahan Bedah pada `routes/inventory_return_api.py`

1. **SOP A — Valuasi Per Cabang + Fallback `OUT` Terakhir + Override Opsional Berpagar PSAK 14:**
   - Baris 47–66: Menambahkan field opsional `harga_satuan: Optional[Decimal] = None` beserta validator `harga_satuan_must_be_positive` (menolak non-finite atau `<= 0`) pada `MaterialReturnLineBody`.
   - Baris 150–159: Menghapus pembacaan `inv_items.harga_beli_wa` dan filter `AND branch_id=?` pada query `inv_items` (`WHERE kode=? AND is_active=1`).
   - Baris 167–191: Menentukan `ref_cost_sen` secara berurutan: Prioritas 1 via `get_valuation_unit_cost_sen(c, item["kode"], branch_id)`; Prioritas 2 (jika `<= 0`) via mutasi `OUT` `POSTED` terakhir cabang aktif dengan prioritas `m.cost_center = ?`, urutan `m.tgl_transaksi DESC, m.kode DESC, ml.id DESC LIMIT 1`.
   - Baris 193–220: Resolusi `unit_cost_sen` & Pagar Batas Atas PSAK 14: tanpa override dan `ref_cost_sen <= 0` ditolak HTTP 400; dengan override dikonversi via `to_sen(line.harga_satuan)`, ditolak HTTP 400 jika `override_sen <= 0`, dan ditolak HTTP 400 jika `ref_cost_sen > 0` serta `override_sen > ref_cost_sen`.
   - Baris 221–230: Menghitung `total_sen = _round_half_up_sen(Decimal(unit_cost_sen) * qty_dec)` dan menolak HTTP 400 bila `total_sen <= 0`.

2. **SOP B — Validasi Master, Tanggal, & Resolusi COA Lintas Kategori:**
   - Baris 116: Memvalidasi `body.tanggal` wajib format kalender `YYYY-MM-DD` via `_require_iso_date(body.tanggal)` (menolak HTTP 400 bila tidak valid).
   - Baris 126–145: Menambahkan `AND is_active=1` pada validasi `cost_centers` dan `inv_locations`.
   - Baris 234–242: Menghapus pemblokiran awal atas settings global `inv_coa_persediaan`/`inv_coa_hpp`, menyelesaikan COA per baris melalui `resolve_inventory_item_accounts(c, item.get("category_kode"))`, menolak HTTP 400 bila kosong, dan memanggil `assert_leaf_coa` pada kedua akun.

3. **SOP C — Kebenaran Jurnal Balik Proyek & Jejak Aktor:**
   - Baris 324–335: Baris `DR Persediaan` (BS) diset `cost_center=""` (tersimpan `NULL` di `journal_lines`), dan baris `CR HPP` (PL) diset `cost_center=body.cost_center`.
   - Baris 339–349: Meneruskan `created_by=actor` pada `JournalPayload`.

4. **SOP D — Kontrak `void_project_material_return`:**
   - Baris 365–386: Mengubah parameter endpoint menjadi `body: VoidReturnBody` (menghapus query param `void_reason: str = ""`) dan menolak HTTP 400 jika `body.void_reason.strip()` kosong.
   - Baris 461–481: Meneruskan `void_reason` ter-strip ke `void_journal`, memperbarui `updated_at`, `updated_by`, dan `version = version + 1` pada `inv_movements`, serta mencatat `void_reason` ter-strip pada `write_audit`.

---

## 4. Ringkasan Foto Sebelum vs Foto Sesudah

Perintah: `py -m pytest tests/test_wave4b_project_material_return.py -v`

- **Foto Sebelum** (sebelum perubahan `routes/inventory_return_api.py`):
  `6 failed, 1164 warnings in 27.98s` (exit code 1). Seluruh 6 pengujian gagal karena filter `inv_items ... AND branch_id=?` serta pengecekan awal settings global COA sebelum membaca COA kategori.
- **Foto Sesudah** (setelah perubahan final `routes/inventory_return_api.py`):
  `6 passed, 1174 warnings in 8.01s` (exit code 0). Seluruh 6 skenario pengujian lulus.

---

## 5. Output `git status --short`

```text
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
 M core/inventory_valuation.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
```
