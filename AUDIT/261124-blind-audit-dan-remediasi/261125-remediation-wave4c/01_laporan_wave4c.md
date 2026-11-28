# Laporan Eksekusi Wave 4C — Validasi `qty` Jasa/Non-Item & Guard WHT `void_payment_in`

Tanggal: 2026-11-25  
Ruang Lingkup: O2C (`routes/sales_api.py`, `routes/direct_sales_api.py`, `core/commercial_tax_settlement_service.py`)

---

## 1. Indeks Berkas & Klaim yang Dibuktikan

| Berkas | Isi & Klaim yang Dibuktikan |
|---|---|
| [01_laporan_wave4c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave4c/01_laporan_wave4c.md) | Ringkasan pra-cek SHA-256 & `IsReadOnly`, temuan sumber tunggal WHT UMKM, bukti ketiadaan *dead code* `PPH_AP` di `void_payment_in`, Uji Kesetaraan, ringkasan perubahan bedah, Foto Sebelum vs Foto Sesudah, dan `git status --short`. |
| [02_lampiran_kode_dan_test_wave4c.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave4c/02_lampiran_kode_dan_test_wave4c.md) | Kutipan verbatim utuh sumber aturan UMKM WHT di `core/commercial_tax_settlement_service.py`, blok kode akhir utuh di `routes/sales_api.py` dan `routes/direct_sales_api.py`, isi utuh `tests/test_wave4c_o2c_qty_and_wht_void_guard.py`, serta output mentah penuh `pytest` Foto Sebelum dan Foto Sesudah. |
| [core/commercial_tax_settlement_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/commercial_tax_settlement_service.py#L473-L589) | Sumber tunggal aturan WHT UMKM (`_umkm_customer_withholding_sen` & predikat murni `is_sales_payment_wht_umkm`). |
| [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L592-L656) | Validasi `qty` pada `create_invoice` (item `FISIK`/`RAKITAN` wajib `qty` finite `> 0`; item `JASA` & non-item izinkan `None`, tolak HTTP 400 jika `not math.isfinite` atau `<= 0`). |
| [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1667-L1747) | Guard `void_payment_in` menggunakan `is_sales_payment_wht_umkm` sebelum memanggil `assert_commercial_tax_not_settled(..., affects_umkm=True)`. |
| [routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L241-L262) | Validasi `qty` pada `create_direct_cash_sale` untuk seluruh baris (`FISIK`, `RAKITAN`, `JASA`, non-item) sebelum menyentuh DB (`None`, non-finite, atau `<= 0` -> HTTP 400). `void_direct_cash_sale` tidak disentuh. |
| [tests/test_wave4c_o2c_qty_and_wht_void_guard.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave4c_o2c_qty_and_wht_void_guard.py) | Suite uji Zero-Contamination (`_create_database` saja, 0 `_seed_data`, master/COA/prefix sintetik) yang memverifikasi seluruh skenario 1–7. |

---

## 2. Pra-Cek Integritas Database & Status `IsReadOnly`

### A. Hash SHA-256 `dbx\coffee - REMBRANDT.db`
- **Baseline:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- **Awal (Pra-Cek):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
- **Akhir (Pasca-Eksekusi):**
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
Status: **IDENTIK** (0 perubahan pada database target).

### B. Status `IsReadOnly` File Target Produksi
```text
FullName                                                                      IsReadOnly
--------                                                                      ----------
C:\Users\athia\Documents\00CEPLOK 1\routes\sales_api.py                            False
C:\Users\athia\Documents\00CEPLOK 1\routes\direct_sales_api.py                     False
C:\Users\athia\Documents\00CEPLOK 1\core\commercial_tax_settlement_service.py      False
```
Seluruh file target berstatus `IsReadOnly = False`.

---

## 3. Temuan Verbatim Sumber Tunggal Aturan WHT UMKM & Pemetaan Kode

1. **DDL `sales_invoice_lines`** (`migrations/runner.py` baris 1492–1509):
   Kolom `qty` didefinisikan sebagai `qty REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0)`.
   Hasil `Select-String` pada `routes/sales_api.py` membuktikan satu-satunya lokasi `INSERT`/`UPDATE` ke `sales_invoice_lines` adalah `create_invoice` (baris 775 sebelum edit). Tidak ada endpoint lain di `routes/sales_api.py` yang menyisipkan atau memperbarui `sales_invoice_lines`.
2. **Sumber aturan WHT UMKM di `core/commercial_tax_settlement_service.py`**:
   - Dalam `get_commercial_settlement_preview` (baris 760–768 sebelum edit; baris 843–851 sesudah edit), setoran kategori `UMKM_FINAL` mengurangi kewajiban setor dari potongan pelanggan melalui `_umkm_customer_withholding_sen(c, akun_beban_umkm=akun_beban_umkm, start_date=start_date, end_date=end_date, branch_id=branch_id)`.
   - `_umkm_customer_withholding_sen` (baris 473–505 sebelum edit) menghitung `COALESCE(SUM(jl.debit - jl.kredit), 0)` pada `journal_lines` yang bergabung dengan `journal_header` (`build_report_filter("journal_header", ...)`), difilter secara eksklusif pada `jl.coa_kode = akun_beban_umkm` (`get_setting(c, "akun_beban_pph_final_umkm", "").strip()`), dengan pengecualian `source_type <> 'commercial_tax_settlement'` dan `NOT LIKE 'annual_closing%'`.
   - Tidak ada fungsi di `core/commercial_tax_settlement_service.py` yang membaca `tax_ledger_entries.link_02` untuk klasifikasi `UMKM_FINAL`; `sales_payment_wht` di `core/commercial_tax_settlement_service.py` hanya tercantum pada cabang resolusi tanggal di `_resolve_ledger_entries` (baris 196 & 234) yang hanya dipanggil oleh kategori `PPN`, `PPH_AP`, dan `PB1`.
   - Oleh karena itu, kriteria tunggal yang 100% konsisten dengan `_umkm_customer_withholding_sen` — baik untuk entri `link_02` JSON maupun entri legacy `link_02 = NULL` — adalah: pembayaran memiliki entri aktif `sales_payment_wht` bernilai (`tax_nominal_sen > 0`, milik `branch_id` aktif, belum dibalik `sales_payment_wht_void`), DAN jurnal pembayaran terkait (`pay["journal_kode"]`) mencatat net debit `> 0` pada akun `akun_beban_pph_final_umkm` menurut filter kanonik `_umkm_customer_withholding_sen`.
   - Pada `create_payment_in` (`routes/sales_api.py` baris 1454–1499), potongan `PPH_23` diarahkan ke `akun_pph_dibayar_dimuka` (validasi aset BS/D oleh `assert_tax_withholding_coa`), potongan `PPH_FINAL` konstruksi ke `akun_beban_pph_final_konstruksi`, sedangkan `PPH_FINAL_UMKM` ke `akun_beban_pph_final_umkm`.
3. **Pengecekan *Dead Code* `PPH_AP` pada `void_payment_in`**:
   Pembacaan verbatim `routes/sales_api.py` baris 1712–1731 (sebelum edit) membuktikan **tidak ada** sisa kode maupun komentar *dead code* terkait `PPH_AP` pada blok guard `void_payment_in` (lampiran verbatim tersedia pada berkas 02).

---

## 4. Uji Kesetaraan (Perluasan `_umkm_customer_withholding_sen` & Ekstraksi `is_sales_payment_wht_umkm`)

- **Alasan berubah:** `void_payment_in` sebelumnya hanya memeriksa `EXISTS ... modul_sumber = 'sales_payment_wht'` tanpa membedakan WHT UMKM vs PPh non-UMKM, sehingga salah memblokir HTTP 409 atas pelunasan berpotongan PPh 23 / PPh Final konstruksi ketika ada setoran `UMKM_FINAL` aktif.
- **Efek akuntansi:** **Nol perubahan** pada `get_commercial_settlement_preview`, `create_commercial_settlement`, `post_commercial_settlement_payment`, maupun `void_commercial_settlement`. Nilai `dipotong_pelanggan_sen` dan `sisa_setor_sen` untuk setoran `UMKM_FINAL` tetap identik 100%.
- **Kontrak pemanggil:**
  - Pemanggil lama (`get_commercial_settlement_preview` baris 844) tetap memanggil `_umkm_customer_withholding_sen(c, akun_beban_umkm=..., start_date=..., end_date=..., branch_id=...)` dengan `journal_kode=None` (default), menghasilkan SQL dan parameter yang identik.
  - Pemanggil baru (`is_sales_payment_wht_umkm` yang dipanggil oleh `void_payment_in`) terlebih dahulu memverifikasi keberadaan entri `tax_ledger_entries` `modul_sumber = 'sales_payment_wht'` yang aktif (`tax_nominal_sen > 0`, `branch_id = current_branch`, belum dibalik oleh `sales_payment_wht_void`), lalu memanggil `_umkm_customer_withholding_sen(..., journal_kode=clean_jnl) > 0`.
- **Sinkronisasi perubahan:** Hanya 1 sumber kebenaran di `core/commercial_tax_settlement_service.py` yang diimpor langsung oleh `routes/sales_api.py` (`void_payment_in`).

---

## 5. Ringkasan Perubahan Bedah

1. **`core/commercial_tax_settlement_service.py`**:
   - Menambahkan parameter opsional `journal_kode: Optional[str] = None` pada `_umkm_customer_withholding_sen` (baris 473–513).
   - Menambahkan predikat murni `is_sales_payment_wht_umkm` (baris 516–588) yang mengecek entri aktif `sales_payment_wht` (`tax_nominal_sen > 0`, belum di-reversal `sales_payment_wht_void`) di `branch_id` aktif dan mengklasifikasikannya melalui `_umkm_customer_withholding_sen`.
2. **`routes/sales_api.py`**:
   - Menambahkan `import math` (baris 8).
   - Pada `create_invoice` (baris 639–655):
     - `FISIK`/`RAKITAN`: menolak HTTP 400 bila `line.qty is None or not math.isfinite(line.qty) or line.qty <= 0` dengan menyebut `Baris ke-{i+1}`.
     - `JASA` & baris non-item (`inv_item_kode` kosong/None): tetap mengizinkan `line.qty is None`, namun menolak HTTP 400 (`Baris ke-{i+1}`) bila `line.qty is not None and (not math.isfinite(line.qty) or line.qty <= 0)`.
   - Pada `void_payment_in` (baris 1727–1746): mengganti query mentah `has_pay_wht` dengan pemanggilan `is_sales_payment_wht_umkm(...)` sebelum memanggil `assert_commercial_tax_not_settled(..., has_ppn=False, affects_umkm=True)`.
3. **`routes/direct_sales_api.py`**:
   - Menambahkan `import math` (baris 21).
   - Pada `create_direct_cash_sale` (baris 256–261 & baris 319): menolak fail-closed HTTP 400 (`Baris ke-{i+1}`) sebelum menyentuh DB bila `line.qty is None or not math.isfinite(line.qty) or line.qty <= 0` untuk seluruh baris (`FISIK`, `RAKITAN`, `JASA`, dan non-item), sambil mempertahankan default `DirectSaleLineBody.qty = 1.0`.
   - `void_direct_cash_sale` **tidak diubah**.

---

## 6. Ringkasan Foto Sebelum vs Foto Sesudah

Perintah uji: `py -m pytest tests/test_wave4c_o2c_qty_and_wht_void_guard.py -v`

| Kasus Uji | Foto Sebelum | Foto Sesudah |
|---|---|---|
| `test_1_create_invoice_jasa_and_non_item_rejects_zero_and_negative_qty_http_400` | **FAILED** (`sqlite3.IntegrityError: CHECK constraint failed: qty IS NULL OR qty > 0`) | **PASSED** |
| `test_2_create_invoice_jasa_and_non_item_allows_none_and_positive_qty` | **PASSED** | **PASSED** |
| `test_3_direct_cash_sale_qty_validation_jasa_and_non_item` | **FAILED** (`sqlite3.IntegrityError: CHECK constraint failed: qty IS NULL OR qty > 0`) | **PASSED** |
| `test_4_void_payment_in_non_umkm_wht_allowed_even_when_umkm_settlement_active` | **FAILED** (HTTP 409 pada `PPH_23`) | **PASSED** |
| `test_5_void_payment_in_umkm_wht_blocked_http_409_when_umkm_settlement_active` | **PASSED** | **PASSED** |
| `test_6_void_payment_in_umkm_wht_allowed_when_no_active_umkm_settlement` | **PASSED** | **PASSED** |
| `test_7_void_payment_in_legacy_null_link02_consistent_with_umkm_withholding_rule` | **FAILED** (HTTP 409 pada `link_02 = NULL` non-UMKM) | **PASSED** |

Ringkasan akhir `pytest`: **`7 passed`**, 0 failed.

---

## 7. Output `git status --short`

```text
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M routes/direct_sales_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/sales_api.py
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
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
```
