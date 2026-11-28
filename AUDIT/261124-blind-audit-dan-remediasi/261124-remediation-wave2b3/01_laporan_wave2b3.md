# Laporan Eksekusi Wave 2B-3 — Integritas Refund Global Kas Kecil & Hapus Suffix `" nd"` (F-05A-05 & F-05A-11)

## 1. Indeks Berkas Laporan & Peta Klaim yang Dibuktikan

| Berkas | Bagian | Klaim yang Dibuktikan |
|---|---|---|
| `01_laporan_wave2b3.md` | §2 | Integritas DB produksi (`dbx\coffee - REMBRANDT.db`) tidak tersentuh (SHA256 sebelum == sesudah). |
| `01_laporan_wave2b3.md` | §3 | Status atribut OS `routes\petty_cash_api.py` (`IsReadOnly=False`) dan peta pemanggil pada kode produksi aktif (`routes/`, `core/`, `payroll/`, `banking/`, `frontend-v2/src/`). |
| `01_laporan_wave2b3.md` | §4 | Ringkasan perubahan bedah pada `routes/petty_cash_api.py` (F-05A-11 & F-05A-05). |
| `01_laporan_wave2b3.md` | §5 | Perbandingan Foto Sebelum vs Foto Sesudah seluruh 6 kasus uji (dibuktikan dari DDL kosong `_create_database` tanpa `_seed_data`). |
| `01_laporan_wave2b3.md` | §6 | Output mentah `git status --short` dan `git diff --stat -- routes/petty_cash_api.py` (hanya 1 file produksi diubah). |
| `01_laporan_wave2b3.md` | §7 | Instruksi penguncian ulang `routes\petty_cash_api.py` sebagai teks untuk pengguna. |
| `02_lampiran_kode_dan_test_wave2b3.md` | §1 | Isi akhir verbatim utuh seluruh fungsi yang diubah/ditambahkan pada `routes/petty_cash_api.py`. |
| `02_lampiran_kode_dan_test_wave2b3.md` | §2 | Isi utuh `tests/test_wave2b3_petty_cash_refund_and_desc.py` (0 panggilan `_seed_data`, COA sintetik non-konvensional). |
| `02_lampiran_kode_dan_test_wave2b3.md` | §3 | Output mentah penuh `py -m pytest tests/test_wave2b3_petty_cash_refund_and_desc.py -v` Foto Sebelum (6 failed) & Foto Sesudah (6 passed). |

---

## 2. Bukti Hash SHA256 Database Produksi (Sebelum & Sesudah)

### Sebelum Eksekusi:
Perintah:
```powershell
Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List
```
Output mentah:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### Sesudah Eksekusi:
Perintah:
```powershell
Get-FileHash 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256 | Format-List
```
Output mentah:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

---

## 3. Bukti Cek Atribut OS & Peta Pemanggil Kode Produksi

### Atribut OS `routes\petty_cash_api.py`:
Perintah:
```powershell
Get-Item 'routes\petty_cash_api.py' | Select-Object FullName, IsReadOnly, Attributes | Format-Table -AutoSize
```
Output mentah:
```text
FullName                                                     IsReadOnly Attributes
--------                                                     ---------- ----------
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py      False    Archive
```

### Peta Pemanggil Fungsi Target (Hanya Direktori Produksi):
Perintah:
```powershell
Select-String -Path 'routes\*.py','core\*.py','payroll\**\*.py','banking\**\*.py','frontend-v2\src\**\*.js','frontend-v2\src\**\*.jsx','frontend-v2\src\**\*.ts','frontend-v2\src\**\*.tsx' -Pattern 'refund-global|petty_cash_refund|_active_petty_cash_used_sen|_resolve_source_coa|cascade_void_petty_cash|/api/petty-cash/refund|pertanggungjawaban' | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line.Trim())" }
```
Pemanggil lintas-modul & internal yang ditemukan di kode produksi aktif:
- `_active_petty_cash_used_sen`:
  - `routes/petty_cash_api.py`: baris 159 (`_has_active_petty_cash_settlement`), 826 (`get_petty_cash`), 1406 (`pertanggungjawaban`), 1625 (`konversi`), 1714 (`refund_global`), 1863 (`cascade_void_petty_cash`) — nomor baris sebelum edit.
- `_resolve_source_coa`:
  - `routes/petty_cash_api.py`: baris 997 (`create_petty_cash`), 1090 (`update_petty_cash`), 1250 (`disburse_petty_cash`).
- `cascade_void_petty_cash`:
  - `routes/petty_cash_api.py`: baris 2071 (`del_petty_cash`).
- `pertanggungjawaban` (`/api/petty-cash/pertanggungjawaban`):
  - `frontend-v2/src/api/petty_cash.js:50`: `export const settlePettyCash = (body) => POST('/petty-cash/pertanggungjawaban', body);`
- `refund_global` (`/api/petty-cash/refund-global`):
  - `frontend-v2/src/api/petty_cash.js:71`: `export const refundGlobal = (body) => POST('/petty-cash/refund-global', body);`
- `petty_cash_refund`:
  - `routes/period_routes.py:641`: `AND (jh.kode = pcl.no_nota OR (jh.source_type = 'petty_cash_refund' AND jh.source_kode = pcl.no_nota)))`
  - `frontend-v2/src/pages/BankReconciliationPage.jsx:44`: `if (refModule === 'petty_cash' || refModule === 'petty_cash_refund') {`
  - `frontend-v2/src/pages/BankStatementsPage.jsx:129`: `const moduleLabel = row.ref_module === 'petty_cash' || row.ref_module === 'petty_cash_refund' ? 'Kas Kecil'`

---

## 4. Ringkasan Perubahan Bedah (`routes/petty_cash_api.py`)

1. **F-05A-11 (`pertanggungjawaban`, baris 1496–1497):**
   - Menghapus pemaksaan suffix `" nd"` baik saat `b.keterangan` diisi maupun kosong:
     `final_desc = raw_desc if raw_desc else f"Pertanggungjawaban Kas Kecil: {pemegang_inisial}"`.
2. **F-05A-05 (a) Period Lock & Cut-Off Tanggal (`PettyCashGlobalRefundBody` & `refund_global`, baris 107–120, 1687–1846):**
   - Menambahkan field opsional `tanggal: Optional[str] = None` pada `PettyCashGlobalRefundBody` (mundur-kompatibel: jatuh kembali ke `get_current_date_str()` bila kosong).
   - Memanggil `check_period_lock(c, refund_date)` sebelum mutasi apa pun.
   - Memfilter `open_docs` dengan `AND tanggal <= ?` (`refund_date`) agar refund tidak menyedot amplop masa depan.
   - Mengembalikan `"kode": jnl_kode` dan `"journal_kode": jnl_kode` bersama `"ok"` dan `"pesan"`.
3. **F-05A-05 (b) Resolusi Dinamis Akun Tujuan Kas/Bank (`refund_global`, baris 1704–1750, 1796–1797):**
   - Memvalidasi `coa` berjoin `coa_categories` (`is_active=1`, `is_leaf=1`, `is_contra=0`, `report_type='BS'`, `normal_balance='D'`, bukan `akun_kas_kecil`).
   - Menerima COA milik rekening aktif di `bank_accounts` (`is_active=1`) ATAU COA Kas Fisik aktif (`anchor_1 == 'ROLE_CASH_PHYSICAL'`, atau cocok dengan `settings.akun_kas`, atau `sumber_dana` aktif bertipe `CASH`).
   - Menolak fail-closed HTTP 400 untuk COA non-kas/bank dan saat `b.ref_bank_index` tidak cocok dengan `akun_tujuan_kode`.
4. **F-05A-05 (c) Void Refund Non-Destructive & Sinkronisasi Parent (`void_petty_cash_refund`, `_has_active_petty_cash_settlement`, `cascade_void_petty_cash`):**
   - Menambahkan endpoint `DELETE /api/petty-cash/refund/{refund_kode}` (baris 1849–2025) dengan urutan 10 langkah fail-closed: cek `journal_header` (`source_type='petty_cash_refund'`, `branch_id`, 404/400), `check_period_lock(c, jh["tanggal"])`, validasi baris `petty_cash_lines` (`link_02='REFUND'`, nominal > 0, belum ada `REV-{refund_kode}` -> 409), lock pemegang dana `petty-cash-settlement:{branch_id}:{holder}`, guard finalisasi `bank_reconciliation_header` (409), dual-unclaim `bank_statements` (`petty_cash_refund` & `journal` + `link_02 = NULL`), `void_journal(...)`, sisip baris kontra append-only negatif (`no_nota = f"REV-{refund_kode}"`, `link_02 = ""`), hitung ulang status induk via `_active_petty_cash_used_sen`, dan `write_audit(...)`.
   - Memperbarui `_has_active_petty_cash_settlement` (baris 158–183) agar baris `REFUND` lama yang jurnalnya sudah `is_void = 1` dan sudah memiliki baris `REV-` tidak memblokir void induk `KELUAR` melalui `DELETE /api/petty-cash/{index_id}`.
   - Memperbarui `cascade_void_petty_cash` (baris 2132–2190) agar melewati `refund_jnl` yang sudah berstatus `is_void = 1` (menghindari error double-void saat induk `KELUAR` di-void setelah refund di-void terpisah).

---

## 5. Tabel Perbandingan Foto Sebelum vs Foto Sesudah

| ID Uji | Skenario | Foto Sebelum (2026-11-24) | Foto Sesudah (2026-11-24) |
|---|---|---|---|
| `test_f05a11_pertanggungjawaban_clean_description_no_nd_suffix` | Pertanggungjawaban dengan keterangan `"Beli ATK"` dan `""` | **FAILED** (`AssertionError: assert 'Beli ATK nd' == 'Beli ATK'`) | **PASSED** (`'Beli ATK'` dan `'Pertanggungjawaban Kas Kecil: EMP'` tanpa suffix `" nd"` di `petty_cash` & `journal_header`) |
| `test_f05a05_refund_global_physical_cash_and_non_cash_guards` | Refund ke `X-KAS-FISIK` (`ROLE_CASH_PHYSICAL`), `X-KAS-SET`, `X-KAS-SD`, tolak COA non-kas/bank & mismatch `ref_bank_index` | **FAILED** (`HTTP 400: Rekening tujuan tidak valid. Harap pilih akun Bank/Kas aktif.` untuk `X-KAS-FISIK`) | **PASSED** (Kas fisik & bank aktif diterima dengan jurnal seimbang; 7 COA invalid & mismatch mutasi bank ditolak HTTP 400) |
| `test_f05a05_refund_global_period_lock_and_date_cutoff` | Refund pada periode `2026-09` berstatus `LOCKED` & cut-off terhadap amplop masa depan `2026-11-20` | **FAILED** (`HTTP 200` lolos pada periode terkunci karena field `tanggal` tidak diproses dan memakai tanggal sistem) | **PASSED** (periode terkunci ditolak HTTP 400 tanpa efek samping; amplop `2026-11-20` tidak tersedot oleh refund `2026-10-15`) |
| `test_f05a05_void_refund_non_destructive_fifo_bank_unclaim_and_gl_sl_reconcile` | Void refund FIFO 2 amplop + `ref_bank_index`, append-only `REV-`, pulih status, GL-SL 0 sen, double-void 400, lalu void/PTJWB induk | **FAILED** (`KeyError: 'kode'` & endpoint `DELETE /api/petty-cash/refund/{refund_kode}` belum ada) | **PASSED** (`REV-` jurnal & subledger terbentuk, baris asli utuh, `BS-CR-01` kembali `STAGING`, GL == SL selisih 0 sen, double-void 400, `env2` di-void 200, `env1` dilunasi 200) |
| `test_f05a05_void_refund_journal_recon_unclaim_and_finalized_period_guard` | Guard 409 untuk rekonsiliasi bank terfinalisasi + unclaim `ref_module='journal'` (`link_02 = NULL`) | **FAILED** (`KeyError: 'kode'`) | **PASSED** (periode terfinalisasi ditolak HTTP 409; periode non-finalisasi melepaskan klaim `journal` & `link_02 = NULL`) |
| `test_f05a05_cascade_void_parent_after_separate_refund_void` | `cascade_void_petty_cash` atas induk `KELUAR` setelah refund-nya di-void terpisah | **FAILED** (`HTTP 400` saat refund ke `X-KAS-FISIK`) | **PASSED** (`cascade_void_petty_cash` melewati `refund_jnl` yang sudah `is_void=1` tanpa double-void error; GL-SL 0 sen) |

---

## 6. Output Mentah `git status --short` & `git diff --stat -- routes/petty_cash_api.py`

Perintah:
```powershell
git status --short; git diff --stat -- routes/petty_cash_api.py
```
Output mentah:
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
?? audit_reports/remediation_wave2b2/
?? database.sqlite
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b3_petty_cash_refund_and_desc.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
 routes/petty_cash_api.py | 468 +++++++++++++++++++++++++++++++++++++++++++----
 1 file changed, 430 insertions(+), 38 deletions(-)
```
*(Catatan: Perubahan berkas produksi pada Wave 2B-3 hanya `routes/petty_cash_api.py`; berkas `M` dan `??` lainnya adalah perubahan pra-eksis dari wave sebelumnya sebelum Wave 2B-3 dimulai.)*

---

## 7. Instruksi Penguncian Ulang Berkas Terbeku (Untuk Pengguna)

Jalankan perintah berikut secara manual di PowerShell / Command Prompt dari root repositori untuk mengunci ulang atribut read-only pada `routes\petty_cash_api.py`:

```powershell
attrib +r "routes\petty_cash_api.py"
```
atau jalankan skrip penguncian resmi repositori:
```bat
01_LOCK_AI.bat
```
