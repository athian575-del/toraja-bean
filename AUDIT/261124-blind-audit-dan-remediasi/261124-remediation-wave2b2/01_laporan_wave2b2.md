# LAPORAN REMEDIASI WAVE 2B-2 — HARD GUARD ANTI-SALDO KASBON MINUS LINTAS PAYROLL (`F-05A-02`)

**Status:** `SELESAI & TERVERIFIKASI`  
**Cakupan Perbaikan:** Hanya 3 berkas layanan payroll target (`payroll/services/upah_service.py`, `payroll/services/gaji_mingguan_service.py`, `payroll/services/gaji_service.py`).  
**Database Produksi (`dbx\coffee - REMBRANDT.db`):** Tidak disentuh (`0` mutasi, hash SHA256 identik awal & akhir).

---

## 1. Indeks Berkas Laporan & Peta Klaim Terbukti

| Berkas / Bagian | Klaim yang Dibuktikan |
|---|---|
| `01_laporan_wave2b2.md` §2 | SHA256 DB produksi sebelum & sesudah identik (`1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`). |
| `01_laporan_wave2b2.md` §3 | Atribut OS ke-3 file target (`IsReadOnly=False`) & peta lengkap pemanggil dari kode produksi (`payroll/`, `core/`, `routes/`). |
| `01_laporan_wave2b2.md` §4 | Uji Kesetaraan pemakaian fungsi bersama `_get_kasbon_fungible_balance_sen` & `get_akun_kasbon_by_tipe` serta verifikasi rumus saldo kasbon as-of bebas bias `REV-*`, isolasi `branch_id`, lock per personil, dan guard lintas tanggal. |
| `01_laporan_wave2b2.md` §5 | Tabel perbandingan **Foto Sebelum** (`12 failed, 3 passed`) vs **Foto Sesudah** (`15 passed`) untuk 15 kasus uji bersih tanpa `_seed_data`. |
| `01_laporan_wave2b2.md` §6 | Output mentah `git status --short` & `git diff --stat -- ...` yang membuktikan hanya 3 file target yang diubah pada kode produksi. |
| `01_laporan_wave2b2.md` §7 | Instruksi teks perintah penguncian ulang (`attrib +R` / `01_LOCK_AI.bat`) untuk pengguna. |
| [02_lampiran_kode_dan_test_wave2b2.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2b2/02_lampiran_kode_dan_test_wave2b2.md) §1 | Isi akhir verbatim utuh seluruh fungsi yang ditambah/diubah pada `upah_service.py`, `gaji_mingguan_service.py`, dan `gaji_service.py`. |
| [02_lampiran_kode_dan_test_wave2b2.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2b2/02_lampiran_kode_dan_test_wave2b2.md) §2 | Isi utuh `tests/test_wave2b2_payroll_kasbon_guard.py` (`0` panggilan `_seed_data`, dibangun dari `_create_database(c)` dengan COA sintetik `X-*`). |
| [02_lampiran_kode_dan_test_wave2b2.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2b2/02_lampiran_kode_dan_test_wave2b2.md) §3 | Output mentah utuh pytest **Foto Sebelum** dan **Foto Sesudah**. |

---

## 2. Bukti Integritas Database Produksi (SHA256 Awal & Akhir)

### Output Mentah Awal (`Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List`)
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### Output Mentah Akhir (`Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List`)
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 3. Bukti Cek Atribut OS & Peta Pemanggil Kode Produksi

### A. Output Mentah Atribut OS Awal
Perintah:
`Get-Item 'payroll\services\upah_service.py','payroll\services\gaji_mingguan_service.py','payroll\services\gaji_service.py' | Select-Object FullName, IsReadOnly, Attributes | Format-Table -AutoSize`

```text
FullName                                                                      IsReadOnly Attributes
--------                                                                      ---------- ----------
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\upah_service.py               False    Archive
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_mingguan_service.py      False    Archive
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\gaji_service.py               False    Archive
```

### B. Peta Pemanggil dari Direktori Kode Produksi (`payroll/`, `core/`, `routes/`)
Perintah:
`Get-ChildItem -Path 'payroll','core','routes' -Recurse -Filter '*.py' | Select-String -Pattern 'UpahService|GajiService|GajiMingguanService|_get_kasbon_fungible_balance_sen|get_akun_kasbon_by_tipe' | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line.Trim())" }`

1. **`UpahService`:**
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L613): `UpahService.get_upah` (read-only)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L617): `UpahService.get_upah_detail` (read-only)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L621): `UpahService.calculate_upah` (preview read-only — tetap non-blocking)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L631): `UpahService.post_upah` (jalur direct post & Draft — hard guard aktif saat `status == "Posted"`)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L638): `UpahService.del_upah` (void)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L648): `UpahService.put_upah` (jalur edit/promote Draft — hard guard aktif saat `status == "Posted"`)
   - [payroll/routes/pdf_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/pdf_api_router.py#L206): `UpahService.get_upah_detail` (`:206`, `:237`, read-only)
   - [routes/field_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/field_api.py#L462): `UpahService.put_upah` (`:462`) dan `UpahService.post_upah` (`:473`) — keduanya hard-locked `status="Draft"` (`:455`) sehingga tetap dapat mengajukan draf mandor dan baru tervalidasi keras saat kantor mem-promote ke `Posted`.
2. **`GajiService`:**
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L660): `GajiService.get_gaji` (read-only)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L664): `GajiService.generate_draft_gaji` (read-only)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L668): `GajiService.calculate_draft_gaji` (preview read-only — tetap non-blocking)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L678): `GajiService.post_gaji` (direct post & Draft — hard guard aktif saat `status == "Posted"`)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L685): `GajiService.del_gaji` (void)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L695): `GajiService.put_gaji` (edit/promote Draft — hard guard aktif saat `status == "Posted"`)
3. **`GajiMingguanService`:**
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L777): `GajiMingguanService.get_gaji_mingguan` (read-only)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L791): `GajiMingguanService.post_gaji_mingguan` (direct post & Draft — hard guard aktif saat `status == "Posted"`)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L798): `GajiMingguanService.del_gaji_mingguan` (void)
   - [payroll/routes/payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L807): `GajiMingguanService.put_gaji_mingguan` (edit/promote Draft — hard guard aktif saat `status == "Posted"`)

---

## 4. Uji Kesetaraan Fungsi Bersama & Verifikasi Rumus Saldo Kasbon

### A. Verifikasi Rumus Saldo Kasbon (`payroll/services/kasbon_service.py:20-78`)
Fungsi kanonik `_get_kasbon_fungible_balance_sen` dan `get_akun_kasbon_by_tipe` di `payroll/services/kasbon_service.py` diperiksa langsung:
1. **Data-blind / Zero-hardcode COA:** `get_akun_kasbon_by_tipe(c, "TUKANG" | "KARYAWAN")` membaca `personnel_types.settings_key_kasbon` -> `require_setting(c, key)` secara dinamis dari DB (terbukti lulus dengan COA sintetik `X-KSB-TK` dan `X-KSB-EMP`).
2. **Isolasi `branch_id`:** Memfilter `AND jl.branch_id = ? AND jh.branch_id = ?` (terbukti pada uji lintas cabang `10000` vs `20000`).
3. **Bebas bias `REV-*`:** Memfilter `AND jh.is_void = 0 AND COALESCE(jh.void_at,'') = '' AND COALESCE(jh.reversal_of_kode,'') = ''`. Dokumen asal yang di-void (`is_void=1`) dan dokumen pembalik `REV-*` (`reversal_of_kode != ''`) sama-sama dikecualikan sehingga pembatalan tidak menggandakan saldo (terbukti pada `test_void_restores_kasbon_balance_without_rev_bias_across_modules`).
4. **Cut-off As-Of & Anti Salah-Potong Lintas Tanggal (Backdate):**
   `_enforce_kasbon_post_guard` pada ketiga service memeriksa **keduanya**:
   - `saldo_as_of = _get_kasbon_fungible_balance_sen(..., as_of_date=tanggal, exclude_source_kode=exclude_header)` -> memblokir pemotongan kasbon yang baru cair di masa depan (`jh.tanggal > tanggal_payroll`).
   - `saldo_total = _get_kasbon_fungible_balance_sen(..., as_of_date=None, exclude_source_kode=exclude_header)` -> memblokir payroll backdated yang mencoba memotong ulang saldo kasbon yang sudah terpotong di tanggal berikutnya (`test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated`).
5. **Lock Transaksi Per Personil & Anti Bypass Pecah Baris:**
   - Total `pot_kasbon` per personil dijumlahkan lintas seluruh baris (`pot_by_worker` / `pot_by_emp`).
   - Kunci transaksi `c.lock_transaction_key(f"kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}")` (identik dengan format lock di `kasbon_service.py:451, 512, 566`) dipasang berurutan secara deterministik (`sorted(...)`) sebelum verifikasi saldo dan sebelum `generate_kode` / `create_header` / `DELETE ..._lines` / `write_journal`.

### B. Bukti Uji Kesetaraan Pemakaian Fungsi Bersama Lintas 3 Layanan
1. **Alasan Dipakai Bersama:** Ketiga service (`upah_service.py`, `gaji_service.py`, `gaji_mingguan_service.py`) kini seluruhnya memanggil `get_akun_kasbon_by_tipe` dan `_get_kasbon_fungible_balance_sen` dari `payroll/services/kasbon_service.py` (tidak menduplikasi query SQL baru untuk hard guard dan tidak mengubah `kasbon_service.py`).
2. **Efek Akuntansi:**
   - `upah_service.py` memakai tipe `'TUKANG'` -> memetakan `worker_kode` pada akun aset kasbon tukang (`akun_kasbon_tk`).
   - `gaji_service.py` & `gaji_mingguan_service.py` memakai tipe `'KARYAWAN'` -> memetakan `employee_kode` pada akun aset kasbon karyawan (`akun_kasbon_employee`).
   - Ketika `pot_kasbon` sah (`<= saldo_as_of` dan `<= saldo_total`), jurnal tetap mengkredit akun kasbon dengan `worker_kode` / `employee_kode` masing-masing secara seimbang (`SUM(debit) == SUM(kredit)`). Ketika melebihi, `HTTPException(400)` dilempar **sebelum** mutasi `numbering_rules`, header, lines, ataupun jurnal (`0` efek samping).
3. **Kontrak Pemanggil:**
   - Jalur preview read-only (`UpahService.calculate_upah` dan `GajiService.calculate_draft_gaji`) tetap non-blocking dengan indikator `is_kasbon_exceeded` & `kasbon_warning` (ditingkatkan agar juga memperhitungkan total multi-baris per personil di preview).
   - Jalur `Draft` (`post_upah`, `put_upah`, `post_gaji`, `put_gaji`, `post_gaji_mingguan`, `put_gaji_mingguan` dengan `status='Draft'`), termasuk `routes/field_api.py`, tetap dapat menyimpan/memperbarui draf.
   - Seluruh jalur posting ke GL (`status == "Posted"`, baik direct post maupun promote dari Draft) mengeksekusi `_enforce_kasbon_post_guard` terhadap saldo DB aktual saat eksekusi.
4. **Sinkronisasi:** Aturan kunci `kasbon-balance:{branch_id}:{person_type}:{person_kode}:{akun_kasbon}` dan rumus saldo as-of di ketiga service kini 100% sinkron dengan `KasbonService.post_pelunasan`, `KasbonService.post_pelunasan_reimb`, dan `KasbonService.del_kasbon`.

---

## 5. Perbandingan Foto Sebelum vs Foto Sesudah (`tests/test_wave2b2_payroll_kasbon_guard.py`)

| # | Nama Skenario Uji | Foto Sebelum (Pra-Fix) | Foto Sesudah (Pasca-Fix) |
|---|---|---|---|
| 1 | `test_upah_direct_post_exceeds_zero_and_partial_balance_blocked` | **FAILED** (`DID NOT RAISE HTTPException`; memposting jurnal Kredit `X-KSB-TK` hingga minus) | **PASSED** (`HTTP 400`, `0` header/lines/jurnal, saldo `X-KSB-TK` utuh) |
| 2 | `test_upah_promote_draft_exceeds_and_stale_draft_reverified_blocked` | **FAILED** (`DID NOT RAISE HTTPException`; promote Draft & Draft basi lolos) | **PASSED** (`HTTP 400`, status tetap `Draft`, `0` jurnal, re-verifikasi live saat promote) |
| 3 | `test_upah_multiline_same_worker_aggregation_blocked` | **FAILED** (`DID NOT RAISE HTTPException`; 2 baris @ 150rb lolos melebihi saldo 200rb) | **PASSED** (`HTTP 400`, agregasi multi-baris per `worker_kode` memblokir) |
| 4 | `test_upah_cutoff_future_kasbon_blocked` | **FAILED** (`DID NOT RAISE HTTPException`; kasbon `2026-10-15` terpotong oleh upah `2026-10-08`) | **PASSED** (`HTTP 400`, cut-off `tanggal <= tanggal_payroll` ditegakkan) |
| 5 | `test_upah_valid_deduction_and_preview_warning` | **PASSED** | **PASSED** (Potongan sah `Posted` seimbang; preview tetap beri warning non-blocking) |
| 6 | `test_gaji_direct_post_exceeds_zero_and_partial_balance_blocked` | **FAILED** (`DID NOT RAISE HTTPException`) | **PASSED** (`HTTP 400`, `0` efek samping) |
| 7 | `test_gaji_promote_draft_exceeds_balance_blocked` | **FAILED** (`DID NOT RAISE HTTPException`) | **PASSED** (`HTTP 400`, status tetap `Draft`, `0` jurnal) |
| 8 | `test_gaji_multiline_and_cutoff_blocked` | **FAILED** (`DID NOT RAISE HTTPException`) | **PASSED** (`HTTP 400` untuk cut-off & agregasi multi-baris) |
| 9 | `test_gaji_valid_deduction_and_preview_warning` | **PASSED** | **PASSED** (Potongan sah `Posted` seimbang; preview tetap beri warning non-blocking) |
| 10 | `test_gaji_mingguan_direct_post_exceeds_zero_and_partial_balance_blocked` | **FAILED** (`DID NOT RAISE HTTPException`) | **PASSED** (`HTTP 400`, `0` efek samping) |
| 11 | `test_gaji_mingguan_promote_draft_exceeds_balance_blocked` | **FAILED** (`DID NOT RAISE HTTPException`) | **PASSED** (`HTTP 400`, status tetap `Draft`, `kode` tetap `DFT-GJM-*`, `0` jurnal) |
| 12 | `test_gaji_mingguan_multiline_and_cutoff_blocked` | **FAILED** (`DID NOT RAISE HTTPException`) | **PASSED** (`HTTP 400` untuk cut-off & agregasi multi-baris) |
| 13 | `test_gaji_mingguan_valid_deduction_posts_balanced` | **PASSED** | **PASSED** (Potongan sah `Posted` seimbang) |
| 14 | `test_void_restores_kasbon_balance_without_rev_bias_across_modules` | **FAILED** (`DID NOT RAISE HTTPException` pada potongan 250rb pasca-void) | **PASSED** (Void memulihkan tepat 200rb bebas bias `REV-*`, 250rb ditolak 400, 200rb sah berhasil) |
| 15 | `test_backdate_deduction_after_later_deduction_blocked_and_branch_isolated` | **FAILED** (`DID NOT RAISE HTTPException` pada lintas cabang & backdate) | **PASSED** (`HTTP 400` pada kasbon cabang `20000` & backdate `2026-10-08` setelah potong `2026-10-15`) |

**Ringkasan:** Foto Sebelum = **12 failed, 3 passed** -> Foto Sesudah = **15 passed, 0 failed**.

---

## 6. Output Mentah `git status --short` & `git diff --stat`

```text
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/journal_service.py
 M core/reconciliation_service.py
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
?? database.sqlite
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
 payroll/services/gaji_mingguan_service.py | 62 ++++++++++++++++++++++++
 payroll/services/gaji_service.py          | 75 +++++++++++++++++++++++++++--
 payroll/services/upah_service.py          | 78 +++++++++++++++++++++++++++++--
 3 files changed, 209 insertions(+), 6 deletions(-)
```

*(Catatan: File yang diubah oleh Wave 2B-2 hanyalah 3 file target produksi `payroll/services/upah_service.py`, `payroll/services/gaji_mingguan_service.py`, `payroll/services/gaji_service.py`, 1 file tes bersih `tests/test_wave2b2_payroll_kasbon_guard.py`, serta 2 laporan di `audit_reports/remediation_wave2b2/`.)*

---

## 7. Instruksi Penguncian Ulang 3 File FROZEN (Untuk Pengguna)

Jalankan perintah berikut secara manual untuk mengunci kembali atribut Read-Only pada ke-3 berkas `FROZEN`:

```powershell
attrib +R "payroll\services\upah_service.py"
attrib +R "payroll\services\gaji_mingguan_service.py"
attrib +R "payroll\services\gaji_service.py"
```

Atau jalankan skrip pengunci resmi repositori:

```bat
01_LOCK_AI.bat
```
