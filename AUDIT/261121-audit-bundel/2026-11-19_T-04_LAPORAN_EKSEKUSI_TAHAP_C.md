# LAPORAN EKSEKUSI TAHAP C — TIKET T-04 (KEPUTUSAN K-07)

**Tanggal:** 2026-11-19  
**Keputusan Terkunci:** `K-07`  
**Status Eksekusi:** `SELESAI & TERVERIFIKASI`

---

## 1. RINGKASAN PERUBAHAN PER TARGET (24 FILE PRODUKSI + 1 FILE TEST)

### Target 1 — Relaksasi PTKP Non-Pemotong PPh 21 (`F-22`, `F-23`, `F-29`)
- **`payroll/core/validation.py`:** Menambahkan `validate_ptkp_for_entity(c, status_ptkp)` dan `parse_json_list_setting(c, key, label)`. Jika `is_pph21_withholder(c) == True`, `status_ptkp` wajib diisi dan terverifikasi aktif di tabel `tax_ptkp`. Jika `is_pph21_withholder(c) == False`, `status_ptkp` kosong/`None` diizinkan (`None`), sedangkan jika tetap diisi nilainya tetap divalidasi ke `tax_ptkp`.
- **`payroll/routes/payroll_api_router.py`:** `WorkerBody` (`L95-99`) dan `EmployeeBody` (`L210-214`) mengganti `validate_ptkp_not_empty` menjadi `normalize_ptkp` (mengubah string kosong/spasi menjadi `None`).
- **`payroll/services/employee_service.py` & `payroll/services/worker_service.py`:** `post_employee`, `put_employee`, `post_worker`, dan `put_worker` memanggil `validate_ptkp_for_entity(c, ...)`.
- **`payroll/repositories/employee_repo.py` & `payroll/repositories/worker_repo.py`:** Menghapus *silent fallback* `"TK/0"`; `employees.status_ptkp` & `workers.status_ptkp` menyimpan `NULL` saat kosong, sedangkan `personnel_tax_profiles.status_ptkp` (`TEXT NOT NULL` di DDL) menyimpan `"-"`.
- **`payroll/domain/payroll_orchestrator.py`:** Menambahkan parameter `hitung_pph21: bool = True` pada `calculate_all`. Saat `False`, pemanggilan `calculate_pph21` (`_get_ptkp`) dilewati dan mengembalikan nilai nol (`pot_pph21_sen=0`, `metode_pajak="NON_PEMOTONG"`, `kategori_ter="-"`, `rate_kode="NON_PEMOTONG"`).
- **`payroll/services/gaji_service.py` & `payroll/services/upah_service.py`:** Mengevaluasi `is_withholder = is_pph21_withholder(c)` sebelum `calculate_all`, menolak `HTTP 400` jika `is_withholder == True` dan `status_ptkp` kosong/None/`"-"`, meneruskan `hitung_pph21=is_withholder`, serta memetakan `metode_pajak="NON_PEMOTONG"` saat insert ke `payroll_pph21_results` agar sesuai `CHECK` constraint DDL dengan tetap mempertahankan `rate_kode="NON_PEMOTONG"`.
- **`routes/payroll_tax_report_api.py` & `frontend-v2/src/pages/LaporanPajakGajiPage.jsx`:** Mengganti seluruh fallback `'TK/0'` menjadi `'-'`.
- **`frontend-v2/src/pages/EmployeesPage.jsx` & `frontend-v2/src/pages/WorkersPage.jsx`:** Memuat `status_pemotong_pph21` dari `GET /api/settings` (default konservatif `'1'` sebelum termuat), menyesuaikan label/validasi submit, mengirim `status_ptkp: form.status_ptkp || null`, dan meneruskan `ptkpList` serta `isPemotongPPh21` ke `EditPanel`.
- **Sisa `OPEN` (`F-23` luar skop):** `routes/import_routes.py` tidak disentuh sesuai batas K-07.

### Target 2 — Guard BPJS Anti HTTP 500 & Zero Silent Fallback (`F-24`)
- **`payroll/core/validation.py` (`parse_json_list_setting`):** Mengurai JSON array setting tanpa *silent fallback*; mengembalikan pesan error terstruktur apabila setting kosong, JSON rusak, atau bukan array non-kosong.
- **`payroll/services/gaji_service.py` & `payroll/services/upah_service.py`:**
  - Peserta non-BPJS (`ikut_bpjs_kes == 0` dan `ikut_bpjs_tk == 0`) tidak diblokir oleh setting/tarif/COA BPJS yang kosong.
  - Peserta BPJS (`ikut_bpjs_kes == 1` atau `ikut_bpjs_tk == 1`) ditolak dengan `HTTP 400` jika `dasar_pengenaan_bpjs` / `dasar_pengenaan_bpjs_upah` kosong/rusak/kosong-array (`[]`) — tanpa fallback ke `["gaji_pokok"]` / `["upah_pokok"]`.
  - Jika `ikut_bpjs_tk == 1` dan `kelas_risiko_jkk` tidak berada di `{"1","2","3","4","5"}`, ditolak `HTTP 400` tanpa fallback `"4"`.
  - Menangkap `(ValueError, TypeError)` dari `calculate_all` dan mengubahnya menjadi `HTTP 400`.
  - Pada `upah_service._journal_accounts` (`L540-543`): mencabut fallback ke akun JHT; jika komponen BPJS TK > 0 maka `akun_hutang_bpjs_tk` dan `akun_beban_bpjs_tk` wajib terisi (`HTTP 400` bila kosong).
- **`payroll/domain/bpjs_calculator.py`:** *Early return* komponen BPJS = `0` saat `bruto_bpjs_sen <= 0` tanpa men-query `tax_rates`.

### Target 3 — Hapus Field Siluman `payment_method_kode` di Akrual Payroll (`F-25`)
- **`payroll/routes/payroll_api_router.py`:** Menghapus `payment_method_kode` dari `UpahBody` (`L248-256`), `GajiBody` (`L279-288`), dan `GajiMingguanBody` (`L385-392`); `StrictBaseModel` mempertahankan `extra='ignore'` demi *backward compatibility* payload lama.
- **`payroll/services/gaji_service.py` (`generate_draft_gaji`) & `routes/field_api.py` (`submit_field_upah_draft`):** Menghapus penyisipan `"payment_method_kode": "TRANSFER"` / `payment_method_kode="TUNAI"`.
- **`frontend-v2/src/pages/GajiKantorPage.jsx`, `UpahLapanganPage.jsx`, `GajiMingguanPage.jsx`:** Menghapus state/payload `payment_method_kode`, serta mengubah label `GajiMingguanPage.jsx:1219` menjadi `Status: Belum Dibayar (Utang)`.

### Target 4A — Persistensi `rab_komponen_kode` pada `petty_cash_lines` (`F-26`, `F-27`)
- **`routes/petty_cash_api.py`:** Menambahkan `rab_komponen_kode: Optional[str] = None` dan `rab_ref_meta: str = ''` pada `PettyCashLineModel` (`L73-88`); validasi `cost_center` wajib ada & komponen terhubung pada versi `rab_version.status = 'APPROVED'` milik `cost_center` dan `branch_id` aktif via query ANSI-SQL (`L1234-1265`); menyimpan `rab_komponen_kode` dan `rab_ref_meta` pada jalur Draft (`L1328-1335`) dan Posted (`L1393`, `L1414-1421`); serta menambahkan `pl.rab_komponen_kode` pada `_petty_cash_expense_context` (`L333, L354, L365`).
- **`frontend-v2/src/api/rab.js` & `frontend-v2/src/pages/KasKecilPage.jsx`:** Menambahkan `getRabVersionFull` dan pemilih komponen RAB `APPROVED` kondisional berbasis `cost_center` baris (otomatis dibersihkan saat `cost_center` berubah) serta mengirimnya pada Draft dan Post.
- **Sisa `OPEN` (`F-27` luar skop):** `core/po_match_service.py` (`get_variance_report`) tidak disentuh sesuai batas K-07.

### Target 4B — Persistensi `location_kode` pada `inv_stocktake_lines` (`F-28`)
- **`routes/inventory_api.py`:** Menambahkan `location_kode: str | None = None` pada `StocktakeLineBody` (`L1465-1470`) dan helper `_resolve_stocktake_line_location` (`L1473-1481`, melempar `HTTP 400` bila `location_kode` baris tidak kosong dan berbeda dengan header); menyimpan `location_kode` pada `create_stocktake` (`L1547`), `update_stocktake`, dan `import_stocktake`; serta menegakkan konsistensi lokasi pada `_post_stocktake_core` dan `void_stocktake` (`L1930`).
- **`routes/report_pdf_api.py` (`L1499`):** Meneruskan `location_kode` pada `_stocktake_worksheet_context`.
- **`frontend-v2/src/pages/InventoryStocktakePage.jsx`:** Menyertakan `location_kode: form.location_kode` pada setiap item `lines` saat submit.

---

## 2. STATUS `[FULL FROZEN FILE]` & ATTRIBUT OS `IsReadOnly`

Seluruh 24 berkas terverifikasi `IsReadOnly=False` saat pemeriksaan akhir; berkas bertanda `[FULL FROZEN FILE]` dengan override bedah sesuai mandat K-07 meliputi:
- `payroll/routes/payroll_api_router.py` (`L2`, marker `L94`)
- `payroll/repositories/employee_repo.py` (`L3`)
- `payroll/repositories/worker_repo.py` (`L3`)
- `payroll/domain/payroll_orchestrator.py` (`L1`, marker `L32`)
- `payroll/domain/bpjs_calculator.py` (`L1`, marker `L51`)
- `payroll/services/gaji_service.py` (`L1`, marker `L57`)
- `payroll/services/upah_service.py` (`L6`, marker `L62`)
- `routes/petty_cash_api.py` (`L2`, marker `L72`)
- `routes/inventory_api.py` (`L3`, marker `L1464`)
- `routes/report_pdf_api.py` (`L1`, `L2`)
- `frontend-v2/src/pages/EmployeesPage.jsx` (`L3`, marker `L813`), `WorkersPage.jsx` (`L4`), `GajiKantorPage.jsx` (`L4`, marker `L311`), `UpahLapanganPage.jsx` (`L12`, marker `L188`), `GajiMingguanPage.jsx` (`L3`), `InventoryStocktakePage.jsx` (`L3`).

---

## 3. HASIL VERIFIKASI EMPIRIS (PASCA-EDIT FINAL)

1. **Syntax Check Python (`py -m py_compile`):**
   - Seluruh 15 file `.py` yang dimodifikasi lulus kompilasi dengan exit code `0`.
2. **Backend Regression Test Suite (`py -m pytest tests/test_t04_k07_verification.py -v`):**
   - **9/9 PASSED (0 FAILED, 0 SKIPPED)** dalam `4.68s` menggunakan database SQLite terisolasi di direktori temporer (`tmp_path` dari `migrations/runner.py`):
     - `test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21` — PASSED
     - `test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code` — PASSED
     - `test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing` — PASSED
     - `test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa` — PASSED
     - `test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback` — PASSED
     - `test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500` — PASSED
     - `test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat` — PASSED
     - `test_t4a_petty_cash_persists_and_validates_rab_komponen_kode` — PASSED
     - `test_t4b_stocktake_persists_validates_and_voids_line_location_kode` — PASSED
3. **Frontend Production Build (`frontend-v2`: `npx vite build`):**
   - `885 modules transformed`, `built in 3.35s`, exit code `0`, 0 error.
4. **Integritas Database Production (`dbx\coffee - REMBRANDT.db`):**
   - `Length`: `2428928` (baseline: `2428928`)
   - `LastWriteTime`: `11/17/2026 23:43:08` (baseline: `11/17/2026 11:43:08 PM`)
   - `SHA256`: `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01` (100% identik dengan baseline pra-eksekusi).

---

## 4. PATCH PENUTUP T-04 — GUARD `chk_pph21_harian_days` (`payroll/services/upah_service.py`)

### Potongan Verbatim `_insert_statutory_snapshot` (`payroll/services/upah_service.py:198-225`)

```python
# [OVERRIDE FROZEN FUNCTION: _insert_statutory_snapshot — T-04 K-07 Non-Pemotong Snapshot]
def _insert_statutory_snapshot(c, header, journal_kode, line_id, calculated):
    orch = calculated["orch_res"]
    bpjs_snap = dict(orch["bpjs"])
    if bpjs_snap.get("jkk_risk_class") not in {"1", "2", "3", "4", "5"}:
        bpjs_snap["jkk_risk_class"] = "4"

    pph21_snap = dict(orch["pph21"])
    if pph21_snap.get("metode_pajak") == "NON_PEMOTONG":
        # DDL payroll_pph21_results membatasi metode_pajak pada daftar CHECK; rate_kode='NON_PEMOTONG' menandai non-pemotong.
        jenis_pegawai = calculated["worker"].get("jenis_pegawai") or "Harian"
        hari_pajak = float(pph21_snap.get("jumlah_hari_pajak") or 0)
        pph21_snap["metode_pajak"] = "TER_HARIAN" if (jenis_pegawai != "Tetap" and hari_pajak > 0) else "TER_BULANAN"

    statutory_repo.insert_posted(
        c,
        source_type="UPAH",
        source_kode=header["kode"],
        line_id=line_id,
        person_type="WORKER",
        person_kode=calculated["worker"]["worker_kode"],
        branch_id=header["branch_id"],
        journal_ref_kode=journal_kode,
        bpjs_data=bpjs_snap,
        pph21_data=pph21_snap,
        bpjs_hash=orch["bpjs_input_hash"],
        pph21_hash=orch["pph21_input_hash"],
    )
```

### Output Mentah Pytest Pasca-Patch (`py -m pytest tests/test_t04_k07_verification.py -v`)

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 10 items

tests/test_t04_k07_verification.py::test_t1a_non_pemotong_allows_empty_ptkp_and_calculates_zero_pph21 PASSED [ 10%]
tests/test_t04_k07_verification.py::test_t1a_non_pemotong_harian_zero_days_no_check_constraint_crash PASSED [ 20%]
tests/test_t04_k07_verification.py::test_t1b_pemotong_enforces_ptkp_and_rejects_invalid_code PASSED [ 30%]
tests/test_t04_k07_verification.py::test_t1c_tax_report_displays_dash_never_tk0_when_ptkp_missing PASSED [ 40%]
tests/test_t04_k07_verification.py::test_t2a_non_bpjs_succeeds_even_with_empty_bpjs_config_rates_and_coa PASSED [ 50%]
tests/test_t04_k07_verification.py::test_t2b_bpjs_participant_rejects_missing_config_with_400_no_silent_fallback PASSED [ 60%]
tests/test_t04_k07_verification.py::test_t2c_bpjs_participant_with_zero_bruto_bpjs_returns_zero_without_500 PASSED [ 70%]
tests/test_t04_k07_verification.py::test_t3a_payroll_bodies_remove_payment_method_kode_with_backward_compat PASSED [ 80%]
tests/test_t04_k07_verification.py::test_t4a_petty_cash_persists_and_validates_rab_komponen_kode PASSED [ 90%]
tests/test_t04_k07_verification.py::test_t4b_stocktake_persists_validates_and_voids_line_location_kode PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 525 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 525 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 10 passed, 1050 warnings in 4.39s ======================
```

### Verifikasi Integritas DB Production Pasca-Patch (`dbx\coffee - REMBRANDT.db`)
- `Length`: `2428928`
- `LastWriteTime`: `11/17/2026 23:43:08`
- `SHA256`: `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01`
