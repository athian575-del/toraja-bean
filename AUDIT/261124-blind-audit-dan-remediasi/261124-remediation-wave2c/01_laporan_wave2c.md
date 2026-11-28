# LAPORAN REMEDIASI WAVE 2C — ELIMINASI HARDCODE METODE PEMBAYARAN `'CASH'` (`P2P-03A-02` & `F-05A-08`)

**Tanggal:** 2026-11-24  
**Target Akar Masalah:** Hardcode string metode pembayaran `'CASH'` dan fallback diam-diam pada modul Kasbon (BE & FE) serta Pelunasan Pembelian AP (FE).  
**Status:** `SELESAI — TERVERIFIKASI` (`0` file `FROZEN` disentuh, `0` perubahan DDL, `0` mutasi DB produksi).

---

## 1. Indeks Berkas Laporan & Klaim yang Dibuktikan

| Berkas | Bagian | Klaim / Fakta yang Dibuktikan |
|---|---|---|
| [01_laporan_wave2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2c/01_laporan_wave2c.md) | §2 | Integritas DB produksi (`SHA256` awal & akhir identik), verifikasi `0` file `FROZEN` di [frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt), `git status --short` awal & akhir, dan `git diff --stat`. |
| [01_laporan_wave2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2c/01_laporan_wave2c.md) | §3 | DDL aktual (`payment_methods`, `sumber_dana`, `bank_accounts`, `kasbon`, `payment_out_header`, `payment_out_lines`), peta pemanggil langsung, dan seluruh titik hardcode `'CASH'` verbatim sebelum perbaikan. |
| [01_laporan_wave2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2c/01_laporan_wave2c.md) | §4 | Perbandingan Foto Sebelum (`4 failed`) vs Foto Sesudah (`4 passed`), status build frontend, dan batasan verifikasi runtime UI browser. |
| [02_lampiran_kode_dan_test_wave2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2c/02_lampiran_kode_dan_test_wave2c.md) | §1 | Isi akhir verbatim utuh rentang fungsi/komponen yang berubah pada [kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py), [PurchasePaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchasePaymentsPage.jsx), dan [KasbonPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasbonPage.jsx) (tanpa pemotongan `...`). |
| [02_lampiran_kode_dan_test_wave2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2c/02_lampiran_kode_dan_test_wave2c.md) | §2 | Isi utuh [test_wave2c_payment_method_dynamic.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave2c_payment_method_dynamic.py) (`_create_database` saja, `0` panggilan `_seed_data`, COA sintetik). |
| [02_lampiran_kode_dan_test_wave2c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave2c/02_lampiran_kode_dan_test_wave2c.md) | §3 | Output mentah utuh `pytest` Foto Sebelum, `pytest` Foto Sesudah, pemindaian anti-hardcode `'CASH'`, dan `npm --prefix frontend-v2 run build`. |

---

## 2. Bukti Lingkungan, Status `FROZEN`, `SHA256`, `git status`, & `git diff --stat`

### 2.1 Verifikasi Status `NON-FROZEN` pada [frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt)
Ketiga file target produksi yang dimodifikasi telah diverifikasi **TIDAK ADA** pada 94 baris [frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt):
1. `payroll/services/kasbon_service.py` — **NON-FROZEN**
2. `frontend-v2/src/pages/PurchasePaymentsPage.jsx` — **NON-FROZEN**
3. `frontend-v2/src/pages/KasbonPage.jsx` — **NON-FROZEN**

### 2.2 Verifikasi `SHA256` `dbx\coffee - REMBRANDT.db` (Awal & Akhir Identik 100%)
Perintah:
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```
- **Baseline:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **SHA256 Awal (Langkah 1):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **SHA256 Akhir (Langkah 5):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

### 2.3 `git status --short` Awal vs Akhir & `git diff --stat` Akhir
**`git status --short` Awal (pra-eksis sebelum edit Wave 2C):**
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
?? audit_reports/remediation_wave2b2/
?? audit_reports/remediation_wave2b3/
?? database.sqlite
?? tests/test_wave1a_reversal_filter_parity.py
?? tests/test_wave1b_cost_center_pl_only.py
?? tests/test_wave2a_bank_unclaim_void_parity.py
?? tests/test_wave2b1_sales_purchase_guards.py
?? tests/test_wave2b2_payroll_kasbon_guard.py
?? tests/test_wave2b3_petty_cash_refund_and_desc.py
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
```

**`git status --short` Akhir & `git diff --stat` Akhir (Lampiran mentah penuh di berkas `02`):**
Penambahan di luar pra-eksis hanya berada pada ruang lingkup Wave 2C:
- Modifikasi: `payroll/services/kasbon_service.py`, `frontend-v2/src/pages/PurchasePaymentsPage.jsx`, `frontend-v2/src/pages/KasbonPage.jsx`.
- Berkas baru: `tests/test_wave2c_payment_method_dynamic.py`, `audit_reports/remediation_wave2c/01_laporan_wave2c.md`, `audit_reports/remediation_wave2c/02_lampiran_kode_dan_test_wave2c.md`.

---

## 3. DDL Aktual, Peta Pemanggil, & Temuan Verbatim Sebelum Edit

### 3.1 Kontrak DDL Aktual (`migrations/runner.py`, READ-ONLY)
1. **`payment_methods`** ([runner.py:L349-362](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L349-L362)): kolom `kode PK`, `label`, `is_active`, `akun_debet_default`, `akun_kredit_default`, `is_non_cash`, `default_coa_kode REFERENCES coa(kode)`.
2. **`bank_accounts`** ([runner.py:L672-687](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L672-L687)): kolom `kode UNIQUE`, `bank_nama`, `no_rekening`, `nama_rekening`, `coa_kode REFERENCES coa(kode)`, `is_active`, `branch_id`.
3. **`kasbon`** ([runner.py:L1202-1244](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1202-L1244)): kolom `bank_account_kode REFERENCES bank_accounts(kode)`, `sumber_dana_kode REFERENCES sumber_dana(kode)`, `link_02` (menyimpan `payment_method_kode`), `ref_bank_index`, `branch_id`.
4. **`payment_out_header` & `payment_out_lines`** ([runner.py:L1689-1729](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1689-L1729)): `payment_method_kode NOT NULL REFERENCES payment_methods(kode)`, `bank_account_kode REFERENCES bank_accounts(kode)`, `sumber_dana_kode REFERENCES sumber_dana(kode)`.
5. **`sumber_dana`** ([runner.py:L1733-1749](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1733-L1749)): `kode PK`, `nama`, `jenis CHECK(jenis IN ('CASH','BANK','EWALLET','GIRO_CLEARING'))`, `coa_kode REFERENCES coa(kode)`, `bank_account_kode REFERENCES bank_accounts(kode)`, `is_active`, `branch_id`. *(Catatan: `'CASH'` pada `sumber_dana.jenis` adalah nilai enum skema DDL aktual, bukan `payment_method_kode`.)*

### 3.2 Peta Pemanggil Langsung & Kontrak API
1. **`KasbonService` ([kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py)):**
   - Dipanggil langsung oleh [payroll_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_api_router.py#L698-L767):
     - `GET /api/payroll/kasbon` -> `KasbonService.get_kasbon`
     - `POST /api/payroll/kasbon` (`KasbonBody`: wajib `payment_method_kode: str`, mendukung `bank_account_kode` & `sumber_dana_kode`, validator `TRANSFER` wajib `bank_account_kode`) -> `KasbonService.post_kasbon`
     - `PUT /api/payroll/kasbon/{kode}` (`KasbonBody`) -> `KasbonService.put_kasbon`
     - `POST /api/payroll/kasbon/{kode}/disburse` (`KasbonDisburseBody`: opsional `tanggal`, `payment_method_kode`, `bank_account_kode`, `sumber_dana_kode`) -> `KasbonService.disburse_kasbon`
     - `POST /api/payroll/kasbon-lunas` (`PelunasanBody`: `kasbon_kode`, `tanggal`, `nominal`, `payment_method_kode`, `bank_account_kode`; tidak memiliki field `sumber_dana_kode`) -> `KasbonService.post_pelunasan`
     - `DELETE /api/payroll/kasbon/{kode}` -> `KasbonService.del_kasbon`
   - Mengakses tabel via [kasbon_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/kasbon_repo.py) dan jurnal via [journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py).
2. **`PurchasePaymentsPage.jsx` ([PurchasePaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchasePaymentsPage.jsx)):**
   - Memanggil `getPaymentMethods()` ([settings.js:L7](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/settings.js#L7) -> `GET /api/settings/payment-methods` di [settings_api.py:L1148-1151](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py#L1148-L1151)) yang mengembalikan `SELECT kode, label, is_active, akun_debet_default, akun_kredit_default, is_non_cash FROM payment_methods WHERE is_active=1 ORDER BY kode`.
   - Memanggil `createPurchasePayment()` ([purchase.js:L63](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/purchase.js#L63) -> `POST /api/purchase/payments-out` -> `_create_payment_out_core` di [purchase_api.py:L1320-1627](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1320-L1627)) yang memeriksa `payment_methods WHERE kode=? AND is_active=1`, menangani `POTONG_DP`, `KAS_KECIL`, `settlement_coa_kode` untuk `TUNAI`, serta `resolve_bank_coa` untuk `TRANSFER` / `CASH_BANK`.
3. **`KasbonPage.jsx` ([KasbonPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasbonPage.jsx)):**
   - Memanggil API kasbon di [payroll.js:L70-80](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/payroll.js#L70-L80), `getBankAccounts()` ([bank.js:L3](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/bank.js#L3)), serta setelah remediasi juga memanggil `getPaymentMethods()` ([settings.js:L7](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/settings.js#L7)) dan `getSumberDana()` ([payroll.js:L109-110](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/payroll.js#L109-L110) -> `GET /api/payroll/sumber-dana` di [payroll_payment_router.py:L182-190](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/payroll_payment_router.py#L182-L190)).

### 3.3 Temuan Verbatim Seluruh Titik Hardcode `'CASH'` Sebelum Edit

1. **`payroll/services/kasbon_service.py` (sebelum edit):**
   - **Baris 210 (`_resolve_credit_coa`):** `elif getattr(b, 'payment_method_kode', None) in ('CASH', 'TUNAI'): return require_setting(c, 'akun_kas', 'Kas')` — menerima `'CASH'` tanpa validasi ke tabel `payment_methods`, dan mengabaikan `sumber_dana_kode`.
   - **Baris 214-215 (`_resolve_credit_coa`):** `if not pm_kode: return require_setting(c, 'akun_kas', 'Kas')` — fallback diam-diam saat `payment_method_kode` kosong.
   - **Baris 386 (`disburse_kasbon`):** `payment_method_kode = (b.payment_method_kode if b and b.payment_method_kode else None) or kb.get('link_02') or ('TRANSFER' if bank_account_kode else 'CASH')` — fallback paksa ke `'CASH'`.
   - **Baris 470-471 (`post_pelunasan`):** `elif b.payment_method_kode in ('CASH', 'TUNAI'): akun_kas = require_setting(c, 'akun_kas', 'Kas')` — hardcode `'CASH'`/`'TUNAI'`, dan cabang `else` (baris 473-475) gagal pada metode tunai dinamis yang `akun_debet_default`-nya kosong.
   - **Baris 273 & 344 (`post_kasbon` draft & `put_kasbon`):** tidak memvalidasi `payment_method_kode` & `sumber_dana_kode` sebelum insert/update (rawan `IntegrityError` FK atau draft invalid).

2. **`frontend-v2/src/pages/PurchasePaymentsPage.jsx` (sebelum edit):**
   - **Baris 268-276 (`allMethods`):**
     ```javascript
     const validCodes = ['TRANSFER', 'CASH', 'POTONG_DP', 'KAS_KECIL'];
     const filtered = (methods || []).filter(m => validCodes.includes(m.kode) && m.is_active);
     const map = new Map(filtered.map(m => [m.kode, m]));
     return [
       map.get('TRANSFER') || { kode: 'TRANSFER', label: 'Transfer Bank', is_non_cash: 0 },
       map.get('CASH') || map.get('TUNAI') || { kode: 'CASH', label: 'Kas Tunai (Kas Kantor / Brankas)', is_non_cash: 0 },
       map.get('POTONG_DP') || { kode: 'POTONG_DP', label: 'Potong Uang Muka (DP Vendor)', is_non_cash: 1 },
       map.get('KAS_KECIL') || { kode: 'KAS_KECIL', label: 'Kas Kecil (Petty Cash)', is_non_cash: 1 },
     ];
     ```
     `validCodes` membuang metode `'TUNAI'` & `'CASH_BANK'` dari master DB dan selalu jatuh ke objek fallback `kode: 'CASH'`.
   - **Baris 175 (`handleMethodChange`):** `} else if (newMethod === 'CASH' || newMethod === 'TUNAI') {`
   - **Baris 310 (`handleSave`):** `if (form.metode === 'CASH' && cashAccounts.length > 1 && !form.settlement_coa_kode)`
   - **Baris 350-351 (`createPurchasePayment`):** `bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || form.metode === 'CASH') ? null : ...` dan `settlement_coa_kode: (form.metode === 'CASH' && form.settlement_coa_kode) ? form.settlement_coa_kode : null`
   - **Baris 685 (`disabled` tombol Simpan):** `(form.metode === 'CASH' && cashAccounts.length > 1 && !form.settlement_coa_kode)`
   - **Baris 829 (JSX Kas Tunai):** `{(form.metode === 'CASH' || form.metode === 'TUNAI') && (`

3. **`frontend-v2/src/pages/KasbonPage.jsx` (sebelum edit):**
   - **Tidak memanggil `getPaymentMethods()` maupun `getSumberDana()`**; seluruh dropdown modal di-hardcode.
   - **Baris 124 (`openEditDraft`):** `payment_method_kode: row.link_02 || (row.bank_account_kode ? 'TRANSFER' : 'CASH')`
   - **Baris 194 (`openDisburse`):** `payment_method_kode: row.link_02 || (row.bank_account_kode ? 'TRANSFER' : 'CASH')`
   - **Baris 294 (`draftColumns`) & Baris 319 (`postedColumns`):** `row.link_02 === 'CASH' ? 'Kas Tunai' : (row.link_02 || 'Kas Tunai')`
   - **Baris 425-426 (`Modal Disburse`):** `<option value="TRANSFER">Transfer Bank</option><option value="CASH">Kas Tunai Fisik</option>`
   - **Baris 512-514 (`Modal Pelunasan`):** `<option value="TRANSFER">Transfer</option><option value="CASH">Tunai / Cash</option><option value="CEK">Cek / Giro</option>`
   - **Baris 560-561 (`Modal Create/Edit`):** `<option value="TRANSFER">Transfer Bank</option><option value="CASH">Tunai / Cash</option>`

---

## 4. Perbandingan Foto Sebelum vs Foto Sesudah

| Aspek Pengujian / Verifikasi | Foto Sebelum (Baseline Gagal) | Foto Sesudah (Setelah Perbaikan Surgical) |
|---|---|---|
| `test_reject_hardcoded_cash_when_missing_from_payment_methods` | **FAILED** — `KasbonService.post_kasbon` menerima `'CASH'` yang tidak ada di `payment_methods` dan memposting jurnal. | **PASSED** — ditolak `HTTP 400`, `0` baris di `kasbon` dan `journal_header`. |
| `test_reject_disburse_without_method_and_pelunasan_with_cash` | **FAILED** — `disburse_kasbon` jatuh ke fallback `'CASH'` saat `link_02` kosong dan memposting jurnal. | **PASSED** — `disburse_kasbon` tanpa metode ditolak `HTTP 400`, dan `post_pelunasan` dengan `'CASH'` ditolak `HTTP 400`. |
| `test_dynamic_tunai_and_bank_disburse_and_pelunasan_zero_hardcode` | **FAILED** — `KasbonService.post_kasbon` gagal `400` pada `'MET_TUNAI'` + `sumber_dana_kode='SD-KAS-91'` karena mengabaikan `sumber_dana` dan mengharuskan `akun_debet_default`. | **PASSED** — pencairan tunai (`SD-KAS-91`), pencairan draft via bank (`SD-BNK-92`), dan pelunasan tunai/bank sukses dengan COA sintetik (`9101-KAS`, `9102-BNK`, `9125-TKG`, `9125-KSB`) dan `Debit == Kredit`. |
| `test_fail_closed_invalid_sumber_dana_bank_and_inactive_method` | **FAILED** — draft invalid `sumber_dana_kode='SD-TIDAK-ADA'` lolos sampai `INSERT` dan memicu `sqlite3.IntegrityError: FOREIGN KEY constraint failed`. | **PASSED** — seluruh kasus metode nonaktif, `sumber_dana` invalid/nonaktif, `bank_accounts` nonaktif, dan mismatch `SD-KAS-91` + `BNK-SYN-01` ditolak `HTTP 400` dengan `0` efek samping. |
| Pemindaian `'CASH'` sebagai `payment_method_kode` pada 3 file target | Ada di seluruh 3 file target. | **`0` sisa** hardcode `'CASH'` sebagai `payment_method_kode`. Satu-satunya literal `'CASH'` pada kode SQL backend adalah `sumber_dana.jenis='CASH'` ([kasbon_service.py:L281](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py#L281)) sesuai DDL `migrations/runner.py:L1736`; sedangkan `'CASH_BANK'` pada FE adalah kode resmi master `payment_methods`. |
| Build Frontend (`npm --prefix frontend-v2 run build`) | Tidak dijalankan sebelum edit. | **SUKSES (`built in 14.12s`, exit code `0`, 918 modules transformed)**. |
| Selisih tak terduga pada pemanggil lain | N/A | **0 selisih.** Kontrak `KasbonBody`, `KasbonDisburseBody`, `PelunasanBody`, dan `PaymentOutBody` tetap kompatibel 100%. |
| Batasan verifikasi | — | Pengujian perilaku interaktif halaman React di browser (`PurchasePaymentsPage.jsx`, `KasbonPage.jsx`) belum dijalankan melalui sesi browser aktif; yang terverifikasi empiris adalah kompilasi/bundling Vite (`npm --prefix frontend-v2 run build`) serta seluruh alur backend/API melalui `pytest`. |
