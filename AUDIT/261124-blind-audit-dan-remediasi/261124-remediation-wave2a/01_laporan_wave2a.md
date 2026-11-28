# LAPORAN EKSEKUSI WAVE 2A — PENYERAGAMAN DUAL-UNCLAIM MUTASI BANK SAAT VOID & UNMATCH (`F-05A-04`)

- **Status:** `SIAP COUNTER-AUDIT`
- **Tanggal:** 2026-11-24
- **Lampiran Bukti Verbatim Penuh:** [02_lampiran_kode_dan_test_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/02_lampiran_kode_dan_test_wave2a.md)

---

## 1. INDEKS BERKAS LAPORAN & KLAIM YANG DIBUKTIKAN

| Berkas / Bagian | Klaim Teknis yang Dibuktikan | Bukti Fisik Utama |
|---|---|---|
| [01_laporan_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/01_laporan_wave2a.md) §2 | Database produksi `dbx\coffee - REMBRANDT.db` tidak dimutasi (`SHA256` sebelum == sesudah). | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` |
| [01_laporan_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/01_laporan_wave2a.md) §3 & Lampiran Bag. 1 | Ke-4 berkas target berstatus `IsReadOnly=False`, status `frozen_list.txt` diverifikasi, seluruh pemanggil produksi dipetakan. | `Get-Item`, `00_SYSTEMATRIBUT\frozen_list.txt` L40 & L63, scan pemanggil |
| [01_laporan_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/01_laporan_wave2a.md) §4 | Kontrak `execute_unmatch` (`ref_module == 'journal'` vs modul asal) & dual-unclaim + guard `bank_reconciliation_header` terverifikasi terhadap kode aktif. | `reconciliation_service.py`, `bank_api_router.py`, `BankReconciliationPage.jsx`, `audit_links.py` |
| [01_laporan_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/01_laporan_wave2a.md) §5 & Lampiran Bag. 4 | Foto Sebelum vs Foto Sesudah: 5 kasus uji gagal menjadi 8/8 lulus di suite Wave 2A; 208/208 suite eksisting lulus tanpa regresi. | `pytest` Foto Sebelum & Foto Sesudah |
| [02_lampiran_kode_dan_test_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/02_lampiran_kode_dan_test_wave2a.md) Bag. 2 | Isi akhir verbatim utuh seluruh fungsi yang diubah pada ke-4 berkas produksi (tanpa `...`). | `kasbon_service.py`, `petty_cash_api.py`, `purchase_api.py`, `reconciliation_service.py` |
| [02_lampiran_kode_dan_test_wave2a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2a/02_lampiran_kode_dan_test_wave2a.md) Bag. 3 | Isi utuh suite pengujian terisolasi `tests/test_wave2a_bank_unclaim_void_parity.py`. | `tests/test_wave2a_bank_unclaim_void_parity.py` (L1–L692) |

---

## 2. OUTPUT MENTAH SHA256 DATABASE PRODUKSI (SEBELUM & SESUDAH)

Database produksi `dbx\coffee - REMBRANDT.db` tidak disentuh dan tidak dimutasi satu byte pun.

### 2.1 SHA256 SEBELUM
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

### 2.2 SHA256 SESUDAH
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

## 3. BUKTI CEK ATRIBUT OS, `frozen_list.txt`, & PETA PEMANGGIL

### 3.1 Status Atribut OS & `00_SYSTEMATRIBUT\frozen_list.txt`
Perintah:
```powershell
Get-Item 'payroll\services\kasbon_service.py','routes\petty_cash_api.py','routes\purchase_api.py','core\reconciliation_service.py' | Select-Object FullName, IsReadOnly, Attributes | Format-Table -AutoSize
```
Output mentah:
```text
FullName                                                               IsReadOnly Attributes
--------                                                               ---------- ----------
C:\Users\athia\Documents\00CEPLOK 1\payroll\services\kasbon_service.py      False    Archive
C:\Users\athia\Documents\00CEPLOK 1\routes\petty_cash_api.py                False    Archive
C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_api.py                  False    Archive
C:\Users\athia\Documents\00CEPLOK 1\core\reconciliation_service.py          False    Archive
```
Hasil pemeriksaan langsung [00_SYSTEMATRIBUT/frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt#L1-L94) (isi utuh 94 baris dilampirkan di Bag. 1 lampiran):
- Baris 40: `routes\purchase_api.py` (sudah dibuka pengguna: `IsReadOnly=False`).
- Baris 63: `routes\petty_cash_api.py` (sudah dibuka pengguna: `IsReadOnly=False`).
- `payroll\services\kasbon_service.py` dan `core\reconciliation_service.py` tidak tercantum di `frozen_list.txt` (`IsReadOnly=False`).

### 3.2 Peta Pemanggil Fungsi yang Diubah di Direktori Produksi
Hasil pemindaian langsung pada `core/`, `payroll/`, `routes/`, `banking/`, `gl_engine/`, `rab/` (output mentah lengkap pada Bag. 1 lampiran):

| Fungsi Target | Lokasi Definisi | Pemanggil di Kode Produksi |
|---|---|---|
| `KasbonService.del_kasbon` | [payroll/services/kasbon_service.py:537](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L537) | [payroll/routes/payroll_api_router.py:766](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L766) (`DELETE /kasbon/{kode}`) |
| `update_petty_cash` | [routes/petty_cash_api.py:1028](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1028) | FastAPI route `PUT /api/petty-cash/{index_id}` |
| `cascade_void_petty_cash` | [routes/petty_cash_api.py:1791](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1791) | [routes/petty_cash_api.py:2071](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L2071) (`del_petty_cash`) |
| `del_petty_cash` | [routes/petty_cash_api.py:1990](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1990) | FastAPI route `DELETE /api/petty-cash/{index_id}` |
| `void_payment_out` | [routes/purchase_api.py:1617](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1617) | FastAPI route `DELETE /api/purchase/payments-out/{pay_kode}` |
| `execute_unmatch` | [core/reconciliation_service.py:679](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L679) | [banking/routes/bank_api_router.py:713](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/routes/bank_api_router.py#L713) (`DELETE /api/bank-lines/{bank_line_kode}/match`) |

---

## 4. RINGKASAN KONTRAK & PERUBAHAN (`F-05A-04`)

1. **Dual-Unclaim + Pembersihan `link_02` + Guard Finalisasi Rekonsiliasi Bank (`bank_reconciliation_header`):**
   - **[payroll/services/kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L582-L614) (`del_kasbon`):** Sebelum `void_journal(c, no_dokumen=kb['kode'], ...)`, memeriksa bahwa mutasi bank terkait `(ref_module='kasbon', ref_kode=kasbon_kode)` maupun `(ref_module='journal', ref_kode=kb['kode'])` tidak berada pada periode `bank_reconciliation_header` yang sudah difinalisasi (HTTP 409 fail-closed). Selanjutnya melepas klaim baik `ref_module='kasbon'` maupun `ref_module='journal'` serta mengosongkan `link_02=NULL` pada baris yang dilepas dari `'journal'`.
   - **[routes/petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1092-L1161) (`update_petty_cash`, `cascade_void_petty_cash`, `del_petty_cash`):**
     - `update_petty_cash` (L1092–L1161): memeriksa `bank_reconciliation_header` sebelum unclaim `ref_bank_index` maupun sebelum `void_journal(c, old_journal['kode'], ...)`, serta melepas klaim `ref_module='journal'` (`ref_kode=old_journal['kode']`) + membersihkan `link_02=NULL` sebelum `void_journal`.
     - `cascade_void_petty_cash` (L1807–L1986): baik untuk tipe `PERTANGGUNGJAWABAN` maupun `KELUAR` (termasuk anak `REFUND` `petty_cash_refund` & jurnal anak), memeriksa `bank_reconciliation_header` di awal sebelum mutasi apa pun (HTTP 409 fail-closed), lalu melepas klaim `ref_module` asal (`'petty_cash'` / `'petty_cash_refund'`) DAN `ref_module='journal'` untuk setiap kode jurnal yang di-void + membersihkan `link_02=NULL`.
     - `del_petty_cash` (L2027–L2072): menambahkan guard `bank_reconciliation_header` pada cabang `PENDING` yang melepas `ref_bank_index`, sedangkan cabang aktif mendelegasikan penuh ke `cascade_void_petty_cash`.
   - **[routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1709-L1750) (`void_payment_out`):** Memeriksa `bank_reconciliation_header` untuk `(ref_module='payment_out_header', ref_kode=pay_kode)` dan `(ref_module='journal', ref_kode=pay['journal_kode'])` (HTTP 409 fail-closed), memvalidasi `is_voided` terlebih dahulu, lalu melepas `ref_module='payment_out_header'` DAN `ref_module='journal'` (+ membersihkan `link_02=NULL`) sebelum `void_journal`.
2. **Pembuktian Kontrak `execute_unmatch` dari Kode Aktif ([core/reconciliation_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L679-L769)):**
   - **Kontrak resmi lintas Backend–API–UI:**
     - `core/reconciliation_service.py:682-685, 712-715`: `execute_unmatch` secara eksplisit hanya mengizinkan `status == 'POSTED'` dan `ref_module == 'journal'` (pencocokan manual, batch match, quick adjustment, atau `match_bank`).
     - `banking/routes/bank_api_router.py:707-709`: mendokumentasikan guard endpoint `DELETE /api/bank-lines/{bank_line_kode}/match` wajib `ref_module='journal'` dan periode belum difinalisasi.
     - `frontend-v2/src/pages/BankReconciliationPage.jsx:40-54, 1225, 1256-1284`: UI mengunci seluruh baris dengan `ref_module != 'journal'` (`🔒 Terkunci`, tanpa tombol `Batalkan Match`) dengan keterangan eksplisit *"Tautan dibuat otomatis oleh modul operasional. Pembatalan mutasi ini wajib dilakukan melalui dokumen aslinya di modul terkait."*
     - Integritas modul asal: Saat modul asal (`kasbon`, `petty_cash`, `payment_out_header`, `payment_in_header`) mengklaim langsung via `ref_bank_index`, dokumen asal menyimpan tautan (`kasbon.ref_bank_index`, `petty_cash.ref_bank_index`, `payment_out_header.link_01`) dan me-resolve COA kredit/debit dari mutasi bank tersebut. Mengizinkan `execute_unmatch` melepas `ref_module != 'journal'` tanpa membatalkan dokumen asal akan meninggalkan dokumen asal aktif dengan `ref_bank_index` menunjuk ke baris `STAGING` yang bisa diklaim ganda.
   - **Penyelarasan pada `execute_unmatch` (L730–L754):** Menambahkan guard `if not ref_kod: raise ValueError(...)` sebelum mengosongkan `link_02=NULL` + `unclaim_bank_statement(...)`, dan menambahkan filter `AND branch_id=?` pada lookup `journal_header` Quick Adjustment. Mutasi transaksi operasional yang dicocokkan lewat Rekonsiliasi Bank (`ref_module='journal'`) tetap dapat di-unmatch lewat `execute_unmatch` (mengembalikan mutasi ke `STAGING` dengan `link_02=NULL` tanpa mem-void jurnal modul asal).

### TEMUAN BARU SAAT EKSEKUSI (Pra-Eksis di Luar `F-05A-04`, Tidak Ditambal)
- **`routes/petty_cash_api.py:1129-1175` (`update_petty_cash` pada status `OUTSTANDING`) vs `idx_jh_source` ([migrations/runner.py:577-579](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L577-L579)):**
  - Ketika `update_petty_cash` mengedit kas kecil berstatus `OUTSTANDING`, kode lama mem-void jurnal lama via `void_journal(c, old_journal['kode'], ...)` (yang membiarkan `source_type='petty_cash', source_kode=index_id` pada baris void), lalu langsung memanggil `write_journal(..., source_type='petty_cash', source_kode=index_id)` (baris 1165–1169). Karena `journal_header` memiliki indeks unik `idx_jh_source ON journal_header(source_type, source_kode) WHERE source_type != '' AND source_kode != ''`, `write_journal` selalu gagal `sqlite3.IntegrityError: UNIQUE constraint failed: journal_header.source_type, journal_header.source_kode` (diterjemahkan oleh `journal_service.py:677` menjadi `HTTPException 400: No. Dokumen '...' sudah digunakan.`).
  - Temuan ini merupakan bug pra-eksis pada siklus edit `OUTSTANDING` di `update_petty_cash` (bukan disebabkan oleh Wave 2A). Setelah perbaikan Wave 2A, `update_petty_cash` tidak lagi tertahan di guard rekonsiliasi bank `void_journal` (`core/journal_service.py:119`), dan gagal tepat pada temuan pra-eksis `idx_jh_source` tersebut — dicatat sesuai protokol untuk ditangani pada siklus tersendiri jika dimandatkan.

---

## 5. PERBANDINGAN FOTO SEBELUM VS FOTO SESUDAH

### 5.1 Suite Baru Wave 2A (`tests/test_wave2a_bank_unclaim_void_parity.py`)

| Kasus Uji | Foto Sebelum (Baseline) | Foto Sesudah (Post-Fix) | Status Selisih |
|---|---|---|---|
| `test_w2a_a_kasbon_matched_via_reconciliation_can_be_voided` | **GAGAL**: `HTTPException 400: Integritas Ditolak: Jurnal 'KSBW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KSB-M1'` | **LULUS**: Kasbon `VOID`, reversal seimbang, `BS-KSB-M1` kembali `STAGING` (`ref_module=''`, `ref_kode=''`, `link_02=None`) | Selisih diharapkan (menutup `F-05A-04` Kasbon) |
| `test_w2a_b_petty_cash_matched_via_reconciliation_can_be_voided` | **GAGAL**: `HTTPException 400: Integritas Ditolak: Jurnal 'JRNW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-KKC-M1'` | **LULUS**: Petty cash `VOID`, reversal `JRNW2A-2611-001` seimbang, `BS-KKC-M1` kembali `STAGING` | Selisih diharapkan (menutup `F-05A-04` Kas Kecil 2-langkah) |
| `test_w2a_b2_cascade_void_petty_cash_and_refund_matched_via_reconciliation` | **GAGAL** *(sebelum dipecah)*: `HTTPException 400` di `void_journal` (`BS-KKC-UPD` / deadlock bank) | **LULUS**: `cascade_void_petty_cash` mem-void jurnal induk & jurnal `refund_global`, keduanya kembali `STAGING` (`BS-KKC-M2` & `BS-KKC-REF`) | Selisih diharapkan (menutup `F-05A-04` cascade & refund) |
| `test_w2a_b3_update_petty_cash_passes_bank_unclaim_before_preexisting_idx_jh_source` | *(Diuji sebelum fix di `test_w2a_b2`)*: gagal di guard rekonsiliasi bank `void_journal` | **LULUS**: Lolos dari guard rekonsiliasi bank `void_journal` (`"Mutasi Bank"` tidak lagi muncul); gagal hanya pada bug pra-eksis `idx_jh_source` | Selisih diharapkan (unclaim berhasil; bug pra-eksis dicatat) |
| `test_w2a_c_payment_out_matched_via_reconciliation_can_be_voided` | **GAGAL**: `HTTPException 400: Integritas Ditolak: Jurnal 'PAYW2A-2611-001' sudah direkonsiliasi pada Mutasi Bank 'BS-PAY-M1'` | **LULUS**: `payment_out_header` berstatus `VOID`, reversal seimbang, `BS-PAY-M1` kembali `STAGING` | Selisih diharapkan (menutup `F-05A-04` Payment Out AP) |
| `test_w2a_d1_direct_bank_claim_unclaims_on_void_for_all_three_modules` | **LULUS**: Jalur klaim langsung (`ref_module='kasbon'/'petty_cash'/'payment_out_header'`) terlepas saat void | **LULUS**: Jalur klaim langsung tetap terlepas ke `STAGING` dan reversal seimbang | Tidak ada regresi |
| `test_w2a_d2_finalized_bank_reconciliation_rejects_unclaim_and_void_fail_closed` | **GAGAL**: `del_petty_cash` pada periode bank yang sudah difinalisasi tidak menolak (tetap meng-unclaim & void) | **LULUS**: `execute_unmatch` (`ValueError`) dan ketiga jalur void (`del_kasbon`, `del_petty_cash`, `void_payment_out` -> HTTP 409) menolak fail-closed; seluruh `bank_statements` tetap `POSTED` | Selisih diharapkan (menutup celah fail-closed finalisasi bank) |
| `test_w2a_e_execute_unmatch_allows_manual_match_and_preserves_origin_guard` | **LULUS**: `execute_unmatch` melepas match manual (`ref_module='journal'`) tanpa mem-void kasbon dan menolak `ref_module='kasbon'` | **LULUS**: Perilaku konsisten 100% terjaga | Tidak ada regresi |

### 5.2 Suite Regresi Eksisting (`tests/`, 30 File Eksisting — 208 Kasus Uji)
- **Foto Sebelum (5 Suite Target Eksisting):** `py -m pytest tests/test_t11_kas_bank_rekon.py tests/test_wave1a_reversal_filter_parity.py tests/test_wave1b_cost_center_pl_only.py tests/test_t07_non_destructive_void.py tests/test_h02_payroll_formula_and_journal_guard.py -v` -> **`27 passed, 2162 warnings in 16.09s`**
- **Foto Sesudah (Seluruh Suite Eksisting `tests/` tanpa `test_wave2a`):** `py -m pytest tests/ -v --ignore=tests/test_wave2a_bank_unclaim_void_parity.py` -> **`208 passed, 17681 warnings in 121.88s (0:02:01)`**
- **Foto Sesudah (Suite Baru Wave 2A):** `py -m pytest tests/test_wave2a_bank_unclaim_void_parity.py -v` -> **`8 passed, 1071 warnings in 5.81s`**
- **Total Lulus Pasca-Edit Akhir:** `208 + 8 = 216 passed, 0 failed` (selisih tak terduga pada pemanggil lain = `0`).

---

## 6. OUTPUT MENTAH `git status --short` & `git diff --stat`

Perintah:
```powershell
git status --short
git diff --stat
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
 M payroll/services/kasbon_service.py
 M routes/dashboard_api.py
 M routes/petty_cash_api.py
 M routes/purchase_api.py
 M routes/saldo_awal_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/remediation_wave1a/
?? audit_reports/remediation_wave1b/
?? database.sqlite
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'routes/saldo_awal_api.py', LF will be replaced by CRLF the next time Git touches it
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          | 172 +++--
 core/journal_service.py                            |  28 +-
 core/reconciliation_service.py                     | 178 +++--
 gl_engine/reports.py                               |  33 +-
 payroll/services/kasbon_service.py                 |  31 +
 routes/dashboard_api.py                            |  44 +-
 routes/petty_cash_api.py                           | 165 ++++-
 routes/purchase_api.py                             |  36 +-
 routes/saldo_awal_api.py                           |   4 +-
 11 files changed, 1394 insertions(+), 207 deletions(-)
```
*(Catatan: Perubahan pada `audit_reports/blind_payroll_cash_bank_radius/*`, `core/journal_service.py`, `gl_engine/reports.py`, `routes/dashboard_api.py`, `routes/saldo_awal_api.py`, serta bagian lain `core/reconciliation_service.py` berasal dari siklus Wave 1A/1B sebelumnya di working tree dan tidak disentuh pada Wave 2A. Laporan Wave 2A berada di `audit_reports/remediation_wave2a/`.)*

---

## 7. INSTRUKSI PENGUNCIAN ULANG FILE FROZEN (UNTUK DIJALANKAN PENGGUNA SETELAH COUNTER-AUDIT)

Sesuai batas eksekusi (agen dilarang menjalankan `attrib` atau `01_LOCK_AI.bat`), jalankan perintah berikut secara manual setelah counter-audit selesai:
```powershell
attrib +r "routes\purchase_api.py"
attrib +r "routes\petty_cash_api.py"
```
atau jalankan skrip penguncian resmi proyek:
```cmd
01_LOCK_AI.bat
```
