# LAPORAN REMEDIASI WAVE 3F-1 — PENUTUP INTEGRITAS PO (`P2P-02A-07` & `P2P-02A-15`)

- **ID Temuan:** `P2P-02A-07`, `P2P-02A-15`
- **Target Produksi Tunggal:** `routes/purchase_order_api.py` (`FROZEN L85`)
- **File Uji Terisolasi (DDL Kosong, 0 `_seed_data`):** `tests/test_wave3f1_po_period_and_audit.py`
- **Status Akhir:** **SELESAI & TERVERIFIKASI** (`5 passed` pada Foto Sesudah, SHA-256 DB produksi tidak berubah)

---

## 1. INDEKS RINGKAS BUKTI

| Bagian / Berkas | Klaim yang Dibuktikan |
|---|---|
| `WAVE3F1_01_laporan_wave3f1.md` §2 | Status Hard Stop nihil (`IsReadOnly: False`), proses aktif aman, SHA-256 awal `dbx\coffee - REMBRANDT.db` cocok baseline |
| `WAVE3F1_01_laporan_wave3f1.md` §3 | Observasi Langkah 1 verbatim atas kode aktif, model Pydantic, DDL aktual `migrations/runner.py`, dan temuan `02A` |
| `WAVE3F1_01_laporan_wave3f1.md` §4 | Uji Kesetaraan untuk ekstraksi & pemakaian bersama helper `_validate_po_payload_refs` |
| `WAVE3F1_01_laporan_wave3f1.md` §5–6 | Perbandingan Foto Sebelum vs Foto Sesudah, SHA-256 akhir DB, `git status --short`, dan `git diff --stat -- routes/purchase_order_api.py` |
| `WAVE3F1_02_lampiran_kode_dan_test_wave3f1.md` §1 | Isi akhir verbatim seluruh blok/fungsi berubah di `routes/purchase_order_api.py` dengan rentang nomor baris eksak |
| `WAVE3F1_02_lampiran_kode_dan_test_wave3f1.md` §2 | Isi penuh verbatim `tests/test_wave3f1_po_period_and_audit.py` (L1–L401) |
| `WAVE3F1_02_lampiran_kode_dan_test_wave3f1.md` §3–4 | Output mentah utuh `py -m pytest tests/test_wave3f1_po_period_and_audit.py -v` Foto Sebelum dan Foto Sesudah |

---

## 2. LANGKAH 0 — KESELAMATAN DB, PROSES AKTIF & STATUS KUNCI FROZEN

### Perintah Pemeriksaan
```powershell
Get-Process python,uvicorn,node,vite -ErrorAction SilentlyContinue | Select-Object ProcessName,Id,Path; Get-FileHash -Algorithm SHA256 "dbx\coffee - REMBRANDT.db" | Format-List; (Get-Item "routes\purchase_order_api.py").IsReadOnly; Get-Item "routes\purchase_order_api.py" | Select-Object FullName,Attributes,IsReadOnly | Format-List
```

### Output Mentah Utuh
```text

ProcessName    Id Path                                                                                                 
-----------    -- ----                                                                                                 
node         3504 C:\Program Files\nodejs\node.exe                                                                     
node        12372 C:\Program Files\nodejs\node.exe                                                                     
node        23616 C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9...
python       2480 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                    
python      14932 C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                    




Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db



False


FullName   : C:\Users\athia\Documents\00CEPLOK 1\routes\purchase_order_api.py
Attributes : Archive
IsReadOnly : False
```

### Kutipan `00_SYSTEMATRIBUT\frozen_list.txt` (Baris 80–90)
```text
80: payroll\repositories\report_repo.py
81: routes\report_pdf_api.py
82: frontend-v2\src\pages\SalesPaymentsPage.jsx
83: frontend-v2\src\pages\JournalPage.jsx
84: routes\purchase_report_api.py
85: routes\purchase_order_api.py
86: routes\saldo_awal_api.py
87: core\po_match_service.py
88: routes\project_profitability_api.py
89: frontend-v2\src\api\petty_cash.js
90: frontend-v2\src\pages\KasKecilLaporanPage.jsx
```

**Evaluasi Hard Stop:**
1. Tidak ada proses `uvicorn` maupun `vite` yang berjalan.
2. Hash SHA-256 awal `dbx\coffee - REMBRANDT.db` = `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (cocok 100% dengan baseline).
3. `routes/purchase_order_api.py` terdaftar pada `00_SYSTEMATRIBUT\frozen_list.txt:85`, namun atribut fisiknya `IsReadOnly : False` (`Attributes : Archive`), sehingga tidak memicu Hard Stop dan dapat disunting secara bedah dalam ruang lingkup.

---

## 3. LANGKAH 1 — OBSERVASI KODE AKTIF & DDL AKTUAL (SEBELUM PERUBAHAN)

### A. `routes/purchase_order_api.py` (Pasca-Wave 3B, Sebelum Wave 3F-1)

- **Import & Helper (`routes/purchase_order_api.py:1-30`):**
  - Baris 16 mengimpor `to_sen, multiply_money` dari `core.money`.
  - Baris 18 mengimpor `_scalar, check_period_lock` dari `core.utils`.
  - Baris 20 mengimpor `get_current_branch_id, assert_active_cost_center` dari `core.settings` (`assert_leaf_coa` belum diimpor).
- **`create_purchase_order` (`routes/purchase_order_api.py:85-157`):**
  - Baris 92 membaca `actor = user.get("username") if isinstance(user, dict) else "system"`.
  - Baris 95 memanggil `check_period_lock(c, payload.tanggal)`.
  - Baris 124 memanggil `po_kode = generate_po_number(c, payload.tanggal)` **sebelum** validasi `payment_term_kode`, `coa_kode`, `inv_item_kode`, `rab_komponen_kode`, `lot_id`, dan `qty`.
  - Baris 125 menghitung `total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)` (pagar Wave 3B).
  - Baris 127–137 `INSERT INTO purchase_orders` **tidak menyertakan kolom `created_by`**, sehingga DB mengisi default `'system'`.
- **`update_purchase_order` (`routes/purchase_order_api.py:159-240`):**
  - Baris 175–177 memanggil `check_period_lock(c, po['tanggal'])` dan `check_period_lock(c, payload.tanggal)` bila tanggal berubah.
  - Baris 206 menghitung `total_sen = sum(multiply_money(to_sen(line.harga), line.qty) for line in payload.lines if line.qty)` (pagar Wave 3B).
  - Tidak ada pra-validasi `payment_term_kode`, `qty`, `coa_kode`, `inv_item_kode`, `rab_komponen_kode`, maupun `lot_id`.
- **`post_purchase_order` (`routes/purchase_order_api.py:264-288`):**
  - Baris 276 memanggil `check_period_lock(c, po['tanggal'])`.
  - Baris 284 menetapkan `status='OUTSTANDING'`.
- **`void_purchase_order` (`routes/purchase_order_api.py:290-309`):**
  - Baris 299–302 menolak status `'VOID'`, `'PARTIAL'`, `'CLOSED'`.
  - Baris 304 memanggil `check_period_lock(c, po['tanggal'])`, sehingga PO `DRAFT`/`OUTSTANDING`/`OPEN` di periode `LOCKED` tidak dapat dibatalkan (`P2P-02A-07`).
- **`_po_voucher_context` (`routes/purchase_order_api.py:311-392`):**
  - Baris 386 membaca `"name": po.get("created_by", "")` untuk penanda tangan `"Dibuat Oleh"`, yang sebelumnya selalu `'system'` akibat kelalaian INSERT di `create_purchase_order`.

### B. `routes/purchase_order_models.py` (READ-ONLY, Baris 1–76)
- `PurchaseOrderLineModel` (`L5-46`): `qty: Optional[float] = None` dengan `clean_qty` mengembalikan `None` bila kosong/`None` (sehingga `qty=None` lolos validasi Pydantic), dan `harga: Decimal = Decimal('0.00')`.
- `PurchaseOrderPayload` (`L49-76`): `payment_term_kode: Optional[str] = None`, `lines: List[PurchaseOrderLineModel]`.

### C. Helper Aktif Terkait (READ-ONLY)
- `core/settings.py:166-181`: `get_current_branch_id(c)` memvalidasi branch aktif bukan `0` dan terdaftar di `branches`.
- `core/settings.py:219-231`: `assert_leaf_coa(c, kode, label='COA')` menolak akun yang tidak ditemukan / `is_active != 1` / `is_leaf != 1` dengan `HTTPException(400, ...)`.
- `core/settings.py:605-631`: `assert_active_cost_center(...)` menolak cost center non-aktif/selesai.
- `core/utils/__init__.py:73-87`: `check_period_lock(c, tanggal)` menolak periode berstatus `LOCKED` / `PENDING_APPROVAL` dengan `HTTPException(400, f"Periode {periode} (Cabang {branch_id}) sudah ditutup ({status_val}). Transaksi tidak diizinkan.")`.

### D. DDL Aktual di `migrations/runner.py` (STRICT READ-ONLY)
- `period_lock` (`L250-268`): `PRIMARY KEY (periode, branch_id)`, `status CHECK (status IN ('OPEN','PENDING_APPROVAL','LOCKED'))`.
- `coa` (`L424-444`): `kode TEXT UNIQUE NOT NULL`, `is_leaf INTEGER DEFAULT 1`, `is_active INTEGER DEFAULT 1`.
- `payment_terms` (`L476-480`): `kode TEXT PRIMARY KEY NOT NULL`, `hari_jatuh_tempo INTEGER NOT NULL DEFAULT 0`.
- `purchase_orders` (`L1536-1559`): `payment_term_kode REFERENCES payment_terms(kode)`, `created_by TEXT DEFAULT 'system'`.
- `purchase_order_lines` (`L1561-1576`): `coa_kode REFERENCES coa(kode) ON DELETE SET NULL`, `inv_item_kode REFERENCES inv_items(kode) ON DELETE SET NULL`, `lot_id INTEGER REFERENCES inv_lots(id)`, `qty REAL`, `rab_komponen_kode REFERENCES rab_komponen(kode) ON DELETE SET NULL`.
- `rab_komponen` (`L2080-2102`): `kode TEXT PRIMARY KEY NOT NULL`.
- `inv_items` (`L2168-2191`): `kode TEXT NOT NULL UNIQUE`, `is_active INTEGER NOT NULL DEFAULT 1`.
- `inv_lots` (`L2193-2209`): `id INTEGER PRIMARY KEY AUTOINCREMENT`, `inv_item_kode REFERENCES inv_items(kode)`, `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)`.

### E. Rujukan Temuan Audit (`02A_hulu_master_vendor_po_dan_kodrat_wadah.md:1964, 1972`)
- `P2P-02A-07`: `check_period_lock` menyandera `post` & `void` PO non-GL (`routes/purchase_order_api.py:273, 280, 301` sebelum Wave 3B); sesuai Ketetapan SOP Pemilik pada tugas Wave 3F-1 (`SOP-P2P-02A-07`), `void_purchase_order` dibebaskan dari `check_period_lock` (selama status bukan `PARTIAL`/`CLOSED`/`VOID`), sedangkan `create_purchase_order`, `update_purchase_order`, dan `post_purchase_order` tetap memanggil `check_period_lock`.
- `P2P-02A-15`: `create_purchase_order` tidak mengisi `created_by` sehingga selalu `'system'`, tidak memvalidasi `payment_term_kode`/`coa_kode`/`inv_item_kode`/`rab_komponen_kode`/`lot_id` sebelum `INSERT`, dan `qty` boleh `None` di Pydantic.

---

## 4. BUKTI UJI KESETARAAN (ATURAN WAJIB #5)

Untuk ekstraksi helper bersama `_validate_po_payload_refs(c, payload, branch_id)` di `routes/purchase_order_api.py:32-66`:

1. **Alasan Berubah:** Menghindari duplikasi logika pra-validasi 6 referensi (`payment_term_kode`, `qty`, `coa_kode`, `inv_item_kode`, `rab_komponen_kode`, `lot_id`) antara `create_purchase_order` dan `update_purchase_order`, serta memastikan validasi berjalan **sebelum** `generate_po_number` pada `create_purchase_order` agar sequence `numbering_rules` tidak ikut naik saat input ditolak.
2. **Efek Akuntansi:** Nihil perubahan pada pencatatan Buku Besar / GL (PO adalah dokumen komitmen non-GL). Secara integritas data komitmen, mencegah terbentuknya baris `purchase_order_lines` dengan `qty = NULL` (total 0) dan mengubah kegagalan FK mentah (`sqlite3.IntegrityError` -> HTTP 500) menjadi penolakan terstruktur `HTTPException(400)`.
3. **Kontrak Pemanggil:** Hanya memiliki 2 pemanggil di dalam ruang lingkup:
   - `create_purchase_order` (`routes/purchase_order_api.py:161`)
   - `update_purchase_order` (`routes/purchase_order_api.py:245`)
   Keduanya sudah memegang adapter transaksi `c`, `payload: PurchaseOrderPayload`, dan `branch_id: int` dari `get_current_branch_id(c)`, serta memvalidasi `vendor_kode` dan `cost_center` terlebih dahulu sebelum memanggil `_validate_po_payload_refs(c, payload, branch_id)`.
4. **Sinkronisasi Perubahan:** Seluruh 2 pemanggil disinkronkan dalam satu edit pada `routes/purchase_order_api.py` dengan perilaku penolakan HTTP 400 yang identik dan 0 pemanggil di modul lain.

---

## 5. PERBANDINGAN FOTO SEBELUM VS FOTO SESUDAH

Perintah uji terisolasi (DDL kosong `_create_database`, 0 panggilan `_seed_data`, master & prefix sintetik `'POSYN'`):
```powershell
py -m pytest tests/test_wave3f1_po_period_and_audit.py -v
```

| Skenario Uji | Foto Sebelum | Foto Sesudah | Keterangan Verifikasi |
|---|---|---|---|
| `test_po_void_allowed_in_locked_period_while_create_update_post_blocked` | **FAILED** (HTTP 400 saat `void` PO `OUTSTANDING` di periode `2026-09` `LOCKED`) | **PASSED** | `create`/`update`/`post` di periode `LOCKED` tetap ditolak HTTP 400; `void` atas `OUTSTANDING` & `DRAFT` lolos HTTP 200 (`VOID` + `audit_log`); `void` atas `PARTIAL` & `CLOSED` tetap ditolak HTTP 400 |
| `test_po_create_records_actual_actor_created_by` | **FAILED** (`created_by == 'system'`, bukan `'staf_po_sintetik'`) | **PASSED** | `purchase_orders.created_by`, endpoint detail PO, dan `_po_voucher_context` menampilkan `'staf_po_sintetik'` |
| `test_po_create_and_update_prevalidate_fk_and_qty_fail_closed` | **FAILED** (HTTP 500 `sqlite3.IntegrityError` pada `payment_term_invalid` di `create_purchase_order`) | **PASSED** | Seluruh 11 kasus invalid pada `create` dan `update` ditolak HTTP 400; jumlah `purchase_orders` dan `numbering_rules.current_sequence` tidak bertambah |
| `test_po_valid_create_update_with_all_refs_and_rab` | **PASSED** | **PASSED** | Create & update valid dengan `payment_term_kode`, `coa_kode`, `inv_item_kode`, `lot_id`, `rab_komponen_kode`, dan `qty > 0` tersimpan tepat |
| `test_anti_regression_wave3b_po_decimal_and_outstanding_preserved` | **PASSED** | **PASSED** | Pembulatan `Decimal` `ROUND_HALF_UP` (`333.33 * 1.5 -> 50000` sen), status `'OUTSTANDING'`, dan kontrak PDF `po-preview` terjaga |

---

## 6. BUKTI INTEGRITAS DB AKHIR & STATUS GIT

### Output Mentah Utuh `git status --short`, `git diff --stat`, dan `Get-FileHash` Akhir
```text
=== GIT_STATUS ===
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
 M core/po_match_service.py
 M core/reconciliation_service.py
 M frontend-v2/src/pages/KasbonPage.jsx
 M frontend-v2/src/pages/PurchasePaymentsPage.jsx
 M gl_engine/reports.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/upah_service.py
 M routes/customer_dp_api.py
 M routes/dashboard_api.py
 M routes/partner_api.py
 M routes/petty_cash_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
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
?? audit_reports/remediation_wave3a/
?? audit_reports/remediation_wave3b/
?? audit_reports/remediation_wave3c/
?? audit_reports/remediation_wave3d/
?? audit_reports/remediation_wave3e/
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
?? tests/test_wave3b_po_and_match_integrity.py
?? tests/test_wave3c_purchase_integrity.py
?? tests/test_wave3d_sales_fx_and_npwp_guards.py
?? tests/test_wave3e_partner_vendor_integrity.py
?? tests/test_wave3f1_po_period_and_audit.py
=== GIT_DIFF_STAT ===
 routes/purchase_order_api.py | 108 +++++++++++++++++++++++++++++++++++--------
 1 file changed, 88 insertions(+), 20 deletions(-)
=== DB_HASH ===


Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

*(Catatan: `routes/purchase_order_api.py` merupakan satu-satunya file produksi yang disentuh pada Wave 3F-1; `git diff --stat` mencakup seluruh delta working tree atas berkas tersebut termasuk perubahan Wave 3B yang belum di-commit.)*
