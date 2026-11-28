# Laporan Eksekusi Wave 3A — Eliminasi Hardcode `npwp_ada=1` pada Upah & Gaji (F-05A-07 / SOP-05A-02)

## 1. Indeks Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Isi | Klaim yang Dibuktikan |
|---|---|---|
| `audit_reports/remediation_wave3a/01_laporan_wave3a.md` | Laporan ringkas terstruktur Wave 3A | Verifikasi baseline DB (`SHA256`), status `frozen_list.txt` & otorisasi pengguna, peta pemanggil, jalur `npwp_ada` di `pph21_calculator.py`, bukti hardcode sebelum edit, dan perbandingan Foto Sebelum vs Foto Sesudah (`0` selisih tak terduga). |
| `audit_reports/remediation_wave3a/02_lampiran_kode_dan_test_wave3a.md` | Lampiran verbatim utuh kode & output uji | Isi akhir utuh fungsi `_calculate_line` pada `payroll/services/upah_service.py` (baris 229–492) & `payroll/services/gaji_service.py` (baris 287–550), isi utuh `tests/test_wave3a_payroll_npwp_master.py` (baris 1–507), output mentah utuh `pytest` Foto Sebelum & Foto Sesudah, dan hasil pemindaian anti-hardcode. |

---

## 2. Verifikasi Lingkungan, Database Produksi, dan Status Frozen

### 2.1 SHA256 Database Produksi (`dbx\coffee - REMBRANDT.db`)
- **Awal (Sebelum Eksekusi):**
```text
Algorithm       Hash                                                                   Path
---------       ----                                                                   ----
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...
```
- **Akhir (Setelah Eksekusi & Verifikasi):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **Status:** Identik 100% dengan baseline (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`).

### 2.2 Cek `00_SYSTEMATRIBUT\frozen_list.txt` & Otorisasi
Perintah:
```powershell
Select-String -Path "00_SYSTEMATRIBUT\frozen_list.txt" -Pattern "upah_service|gaji_service"
Get-Item "payroll\services\upah_service.py","payroll\services\gaji_service.py" | Format-List FullName,IsReadOnly,Attributes
```
Output mentah:
```text
00_SYSTEMATRIBUT\frozen_list.txt:21:payroll\services\upah_service.py
00_SYSTEMATRIBUT\frozen_list.txt:30:payroll\services\gaji_service.py

FullName   : C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py
IsReadOnly : False
Attributes : Archive

FullName   : C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py
IsReadOnly : False
Attributes : Archive
```
Catatan prosedur: Pada Langkah 1, agen menjalankan **HARD STOP** karena kedua file masih terdaftar di `00_SYSTEMATRIBUT\frozen_list.txt` (baris 21 dan 30) dan memiliki header `# [FULL FROZEN FILE]`, meskipun atribut OS sudah `IsReadOnly : False`. Pengguna memberikan otorisasi eksplisit (`"frozen sudah dibuka"`), sehingga modifikasi bedah hanya dilakukan pada fungsi `_calculate_line` di kedua file tersebut (`0` file `IsReadOnly : True` disentuh, `0` perubahan DDL).

### 2.3 `git status --short` & `git diff --stat` (Akhir)
```text
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/journal_service.py
 M core/reconciliation_service.py
 M frontend-v2/src/pages/KasbonPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M gl_engine/reports.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/upah_service.py
 M routes/dashboard_api.py
 M routes/petty_cash_api.py
 M routes/purchase_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/remediation_wave1a/
?? audit_reports/remediation_wave1b/
?? audit_reports/remediation_wave2a/
?? audit_reports/remediation_wave2b1/
?? audit_reports/remediation_wave2b2/
?? audit_reports/remediation_wave2b3/
?? audit_reports/remediation_wave2c/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b3_petty_cash_refund_and_desc.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave2c_payment_method_dynamic.py
?? tests/test_wave3a_payroll_npwp_master.py
```
`git diff --stat`:
```text
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          | 172 +++--
 core/journal_service.py                            |  28 +-
 core/reconciliation_service.py                     | 178 +++--
 frontend-v2/src/pages/KasbonPage.jsx               | 264 ++++++-
 frontend-v2/src/pages/PurchasePaymentsPage.jsx     |  81 +-
 gl_engine/reports.py                               |  33 +-
 payroll/services/gaji_mingguan_service.py          |  62 ++
 payroll/services/gaji_service.py                   |  86 ++-
 payroll/services/kasbon_service.py                 | 231 ++++--
 payroll/services/upah_service.py                   |  89 ++-
 routes/dashboard_api.py                            |  44 +-
 routes/petty_cash_api.py                           | 468 +++++++++++-
 routes/purchase_api.py                             |  79 +-
 routes/saldo_awal_api.py                           |   4 +-
 routes/sales_api.py                                |   9 +-
 17 files changed, 2348 insertions(+), 390 deletions(-)
```
(File produksi yang dimodifikasi pada Wave 3A hanya `payroll/services/upah_service.py` dan `payroll/services/gaji_service.py`; berkas `M` dan `??` lainnya sudah ada sejak pra-eksis Wave 3A.)

---

## 3. Peta Pemanggil, Jalur `npwp_ada` di Kalkulator, dan Temuan Verbatim Sebelum Edit

### 3.1 DDL Aktual (`migrations/runner.py`, READ-ONLY)
- `employees` (`migrations/runner.py:893-895`):
  ```sql
        no_ktp                 TEXT DEFAULT '',
        npwp                   TEXT DEFAULT '',
        npwp_ada               INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
  ```
- `workers` (`migrations/runner.py:945-947`):
  ```sql
        no_ktp              TEXT DEFAULT '',
        npwp                TEXT DEFAULT '',
        npwp_ada            INTEGER NOT NULL DEFAULT 0 CHECK (npwp_ada IN (0,1)),
  ```
- `tax_rates` (`migrations/runner.py:1323-1339`), `tax_ptkp` (`1341-1350`), `tax_brackets` (`1352-1362`), `tax_ter_rates` (`2430-2447`), `payroll_pph21_results` (`2514-2585`).

### 3.2 Peta Pemanggil `UpahService` dan `GajiService`
Hasil pemindaian `Select-String` pada `payroll\services\*.py`, `payroll\routes\*.py`, `routes\*.py`, `core\*.py`:
1. **`payroll/routes/payroll_api_router.py`**:
   - Upah: `get_upah` (`:613`), `get_upah_detail` (`:617`), `calculate_upah` (`:621`), `post_upah` (`:631`), `del_upah` (`:638`), `put_upah` (`:648`).
   - Gaji: `get_gaji` (`:660`), `generate_draft_gaji` (`:664`), `calculate_draft_gaji` (`:668`), `post_gaji` (`:678`), `del_gaji` (`:685`), `put_gaji` (`:695`).
2. **`payroll/routes/pdf_api_router.py`**: `UpahService.get_upah_detail` (`:206`, `:237`).
3. **`routes/field_api.py`**: `UpahService.put_upah` (`:462`), `UpahService.post_upah` (`:473`).

Semua jalur kalkulasi preview (`calculate_upah`, `calculate_draft_gaji`), create (`post_upah`, `post_gaji`), dan update (`put_upah`, `put_gaji`) bermuara ke `_calculate_lines` -> `_calculate_line` di masing-masing service.

### 3.3 Jalur `npwp_ada` di `payroll/domain/payroll_orchestrator.py` & `payroll/domain/pph21_calculator.py` (READ-ONLY)
1. **`payroll/domain/payroll_orchestrator.py`**:
   - `calculate_all` menerima `npwp_ada: int` (`:48`), memasukkannya ke `pph21_hash_payload["npwp_ada"]` (`:126`), dan saat `hitung_pph21=True` meneruskannya ke `calculate_pph21(..., npwp_ada=npwp_ada, ...)` (`:146`).
2. **`payroll/domain/pph21_calculator.py`**:
   - Jika `source_type == "GAJI_MINGGUAN"` (`:261-274`): return `DEFERRED_TO_MONTHLY` dengan `pot_pph21_sen=0` sebelum membaca `npwp_ada`.
   - Pada semua jalur PPh 21 aktif (`:278-279`):
     ```python
     non_npwp_factor_bp = _get_statutory_tax_rate(c, "PPH21_NON_NPWP_FACTOR", tanggal)
     npwp_numerator = (non_npwp_factor_bp // 100) if npwp_ada != 1 else 100
     ```
   - `npwp_numerator` diterapkan pada **5 cabang metode pajak aktif**:
     1. `PASAL_17_REKONSILIASI` (`source_type == "UPAH"`, `jenis_pegawai in ("Tidak Tetap", "Harian")`, `total_bruto_bulan_ini > upah_bulanan_max_sen`) — baris `306`: `pajak_setahun = pajak_setahun * npwp_numerator // 100`.
     2. `PASAL_17_50_PERSEN_HARIAN` (`source_type == "UPAH"`, `jenis_pegawai in ("Tidak Tetap", "Harian")`, `avg_sehari > ter_harian_max_sen`) — baris `330`: `pot = int(Decimal(pajak_harian_sen) * hari_pajak_dec) * npwp_numerator // 100`.
     3. `TER_HARIAN` (`source_type == "UPAH"`, `jenis_pegawai in ("Tidak Tetap", "Harian")`, `avg_sehari <= ter_harian_max_sen`) — baris `347`: `pot = (bruto_pph_sen * rate_bp // 10000) * npwp_numerator // 100`.
     4. `PASAL_17_REKONSILIASI` (`masa_terakhir and jenis_pegawai == "Tetap" and source_type == "GAJI"`) — baris `374`: `pajak_setahun = pajak_setahun * npwp_numerator // 100`.
     5. `TER_BULANAN` (Default: Jan–Nov `Tetap`, semua masa `Tidak Tetap` pada `GAJI`, serta `UPAH` dengan `jenis_pegawai == "Tetap"`) — baris `426`: `pajak_bulanan = (bruto_bulanan * rate_bp // 10000) * npwp_numerator // 100`.
   - Fungsi `_ter_kategori(status_ptkp: str, npwp_ada: int)` (`:183-198`) menerima parameter `npwp_ada` tetapi kategori (`A`/`B`/`C`) murni ditentukan dari `status_ptkp`.

### 3.4 Temuan Verbatim Hardcode `npwp_ada=1` Sebelum Edit
- **`payroll/services/upah_service.py`**:
  - Query `_load_worker` (baris 80) dan `_calculate_lines` (baris 499) **sudah menyeleksi `w.npwp_ada`** dari tabel `workers`.
  - Namun `_calculate_line` baris 330 mengabaikan kolom tersebut dan men-hardcode:
    ```python
            status_ptkp=effective_ptkp,
            npwp_ada=1,
            hitung_pph21=is_withholder,
    ```
- **`payroll/services/gaji_service.py`**:
  - Query `_load_employee` (baris 75) dan `_calculate_lines` (baris 572) **sudah menyeleksi `npwp_ada`** dari tabel `employees`.
  - Namun `_calculate_line` baris 385 mengabaikan kolom tersebut dan men-hardcode:
    ```python
            status_ptkp=effective_ptkp,
            npwp_ada=1,
            hitung_pph21=is_withholder,
    ```
- Pemanggilan di `gaji_mingguan_service.py` tidak memiliki hardcode `npwp_ada=1` (sudah membaca `npwp_ada` dari `employees` pada baris 64).

---

## 4. Perbandingan Foto Sebelum vs Foto Sesudah

| Kasus Uji (`tests/test_wave3a_payroll_npwp_master.py`) | Foto Sebelum (Baseline) | Foto Sesudah (Setelah Perbaikan) |
|---|---|---|
| `test_gaji_non_npwp_master_applied_and_dynamic_factor` | **FAILED** (`EMP-NON` mendapat `pot_pph21 = 20_000_000` sen sama dengan `EMP-NPWP`, padahal `npwp_ada=0` dan `PPH21_NON_NPWP_FACTOR=13500`) | **PASSED** (`EMP-NPWP = 20_000_000` sen; `EMP-NON = 27_000_000` sen meski `no_ktp` terisi; saat faktor diubah ke `10000` bp di `tax_rates`, `EMP-NON` otomatis menjadi `20_000_000` sen) |
| `test_upah_non_npwp_master_preview_draft_put_and_dynamic_factor` | **FAILED** (`WRK-NON` pada preview mendapat `pot_pph21 = 1_000_000` sen sama dengan `WRK-NPWP`) | **PASSED** (`WRK-NPWP = 1_000_000` sen dengan argumen `npwp_ada=1`; `WRK-NON = 1_350_000` sen dengan argumen `npwp_ada=0` pada `calculate_upah`, `post_upah` Draft, dan `put_upah` Posted; saat faktor diubah ke `10000` bp, `WRK-NON = 1_000_000` sen) |
| `test_posting_gl_parity_gaji_and_upah` | **FAILED** (`gaji_lines` untuk `EMP-NON` tertulis `20_000_000` sen, bukan `27_000_000` sen) | **PASSED** (`SUM(debit) == SUM(kredit)` pada GL Gaji & Upah; `gaji_lines` / `upah_lines` == `payroll_pph21_results.pot_pph21_sen` == `journal_lines.kredit` akun PPh 21 sintetik `920201` dengan `0` selisih sen) |
| `test_non_pemotong_mode_zero_pph21_for_both_npwp` | **PASSED** (`status_pemotong_pph21='0'` -> `pot_pph21 = 0` untuk `npwp_ada=0` dan `npwp_ada=1`) | **PASSED** (`pot_pph21 = 0` untuk kedua nilai `npwp_ada` pada Gaji & Upah) |
| `test_fail_closed_invalid_or_unlinked_npwp_master` | **FAILED** (`npwp_ada=None` tidak memicu `HTTPException 400` karena diam-diam ditimpa `npwp_ada=1`) | **PASSED** (`member_id=199` tanpa `workers` valid ditolak `400`; `npwp_ada=None` pada worker dan employee ditolak `400` fail-closed tanpa fallback ke `1`) |

- **Selisih tak terduga pada pemanggil lain:** `0`.
- **Sisa hardcode `npwp_ada=1` di `upah_service.py` dan `gaji_service.py`:** `0`.
