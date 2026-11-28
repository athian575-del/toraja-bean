### 2026-10-29 - Remediasi PPN Pembelian, Tax Summary PSAK 202, Instant Cash Tax Ledger, Wajib Master Item, dan Temporalitas Status PKP (F-01, F-02, F-03, F-04)

> **Catatan Disambiguasi Dokumen Sign-Off:**  
> Dokumen ini mencakup 4 butir temuan dari dokumen perencanaan [`docs/plans/2026-10-28_BRIEF_PERBAIKAN_TEMUAN_PAJAK_PEMBELIAN_DAN_STATUS_PKP.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/plans/2026-10-28_BRIEF_PERBAIKAN_TEMUAN_PAJAK_PEMBELIAN_DAN_STATUS_PKP.md).  
> Dokumen ini **BERBEDA** dari sign-off sebelumnya [`docs/sign_offs/2026-10-28_Tax_Fiscal_Flow_And_Silent_Clamping_Remediation.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/sign_offs/2026-10-28_Tax_Fiscal_Flow_And_Silent_Clamping_Remediation.md) yang mengacu pada 4 butir audit fiskal/penjualan yang berbeda (Silent Clamping, Transparansi Diskon, Basis Omzet GL, dan Tampilan Fasilitas UMKM).

---

### 1. Alasan & Latar Belakang

1. **F-01 (Rekonsiliasi Pajak Komersial vs GL & PSAK 202):**
   - **Masalah:** Fungsi `commercial_tax_summary` di [`gl_engine/reports.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py) mencampuradukkan PPN dokumen vendor dengan saldo debit PPN Masukan GL. Pada entitas Non-PKP, PPN dokumen vendor diserap ke biaya persediaan/beban (PSAK 202) dan tidak pernah diposting ke akun PPN Masukan GL. Sebelum perbaikan, laporan komersial mengasumsikan seluruh baris pajak dokumen adalah mutasi akun PPN Masukan GL, sehingga memicu selisih semu pada rekonsiliasi.
   - **Bug Agregasi:** Pada iterasi awal, variabel `total_ppn_diserap_sen` dinaikkan untuk baris apa pun yang `ppn_terposting == False`, yang secara keliru menelan transaksi `BELUM_DIPOSTING` dan `SELISIH_JURNAL`. Akibatnya, ringkasan PDF menggelembungkan angka pajak terserap biaya meski jurnal belum membuktikannya.

2. **F-02 (Baris Pajak Nol pada Tax Ledger Instant Cash):**
   - **Masalah:** Jalur pembelian `create_instant_cash` di [`routes/purchase_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py) memanggil `record_tax_ledger_entry` tanpa memeriksa apakah nominal pajak `t_sen > 0`. Hal ini menyebabkan pencatatan baris buku pembantu pajak (`tax_ledger_entries`) dengan nominal nol pada transaksi bertarif 0% atau diskon penuh, sementara jalur `create_invoice` sudah membatasi pencatatan hanya untuk nominal positif.

3. **F-03 (Penegakan Wajib Master Item pada API Pembelian):**
   - **Masalah:** Meskipun Frontend sudah memvalidasi pengisian item, backend API pembelian (`create_invoice` dan `create_instant_cash`) masih mengizinkan payload tanpa `inv_item_kode` atau menerima string kosong/None dan jatuh ke akun biaya default (fallback). Hal ini membuka celah bypassing melalui integrasi API langsung atau manipulasi payload. Sesuai instruksi owner (`lanjut perbaiki F03`), penegakan server-side fail-closed wajib diterapkan.

4. **F-04 (Temporalitas Status PKP & Guard Dokumen Posted):**
   - **Masalah:** Form pengaturan akuntansi menghapus `pkp_effective_date` saat status PKP disetel ke Non-PKP (`0`), menghilangkan jejak pengukuhan masa lalu. Helper `is_pkp_effective_for_date` langsung mengembalikan `False` tanpa memeriksa apakah transaksi terjadi dalam rentang pengukuhan historis. Selain itu, guard perubahan tanggal sebelumnya terlalu luas (memblokir dokumen `DRAFT`) atau terlalu sempit (melewatkan fixture tanpa `journal_kode`).

---

### 2. Logika Sistem

1. **F-01 (Rekonsiliasi Jurnal PPN Pembelian & PSAK 202):**
   - Membaca jurnal faktur aktual (`purchase_invoices.journal_kode`) dari `journal_lines` pada baris transaksi.
   - Mengelompokkan status pembebanan PPN menjadi 4 kuadran tegas:
     - `DIKREDITKAN_GL`: Terposting di akun PPN Masukan GL (Kreditabel).
     - `DISERAP_BIAYA`: Terposting langsung ke Biaya Persediaan/Beban (Non-GL PPN Masukan, PSAK 202).
     - `BELUM_DIPOSTING`: Faktur belum membentuk jurnal GL.
     - `SELISIH_JURNAL`: Nilai debit GL tidak seimbang dengan nilai PPN dokumen vendor.
   - Nilai `total_ppn_diserap_sen` HANYA bertambah jika `status_pembebanan == 'DISERAP_BIAYA'`.
   - Laporan PDF (`routes/report_pdf_api.py`) menampilkan breakdown PPN Masukan Kreditabel, PPN Diserap Beban, serta memisahkan dokumen belum diposting dan selisih jurnal secara transparan.

2. **F-02 (Zero-Nominal Tax Ledger Suppression):**
   - Pada `create_instant_cash`, helper `record_tax_ledger_entry` hanya dipanggil jika `t_sen > 0` dan `tax_rate_obj` tersedia.
   - Snapshot detail tarif dan nominal tetap tercatat secara utuh pada `purchase_invoice_line_taxes`.

3. **F-03 (Fail-Closed Master Item Validation):**
   - Pada kedua gerbang API pembelian (`create_invoice` dan `create_instant_cash`), setiap baris divalidasi:
     - Wajib memiliki `inv_item_kode` (menolak `None`, string kosong, whitespace).
     - Kode item wajib terdaftar di tabel `inv_items`.
     - Status item wajib aktif (`is_active == 1`).
     - Mendukung item fisik (`jenis = 'FISIK'`) dan item jasa (`jenis = 'JASA'`).
   - Pelanggaran langsung menghasilkan error `400 Bad Request` yang menyebutkan indeks baris fisik dan membatalkan transaksi secara atomis (rollback).
   - **Batas DDL:** Sesuai prinsip Single Foundation (DBV-86), skema DDL fisik di `migrations/runner.py` tetap mempertahankan kolom `inv_item_kode` nullable (`ON DELETE SET NULL`), dan integritas ditegakkan 100% fail-closed di API gateway.

4. **F-04 (Model 1 Interval Status PKP & Guard Transaksi Posted):**
   - Struktur Key-Value di tabel `settings`:
     - `status_pkp`: Status operasional saat ini (`1` = PKP, `0` = Non-PKP).
     - `pkp_effective_date`: Tanggal pengukuhan PKP (mulai berlaku).
     - `pkp_revoked_date`: Tanggal efektif pencabutan PKP (berhenti berlaku).
   - Rentang legalitas PKP didefinisikan sebagai interval setengah terbuka: `[pkp_effective_date, pkp_revoked_date)`.
   - Transisi ke Non-PKP wajib mencantumkan `pkp_revoked_date`. Nilai `pkp_effective_date` DILARANG dihapus saat status beralih ke Non-PKP.
   - Pergeseran tanggal mulai atau penetapan tanggal pencabutan yang memotong dokumen historis yang mengikat pembukuan ditolak dengan `400 Bad Request`.
   - Dokumen berstatus `DRAFT` dan `VOID` dikecualikan secara eksplisit dari penghitungan guard karena tidak mengikat pembukuan. Transaksi berstatus `POSTED`, `LUNAS`, `OUTSTANDING`, atau `PARTIAL` dihitung sebagai transaksi yang mengikat.

---

### 3. Perbandingan (Old vs New)

#### F-01: Agregasi PPN Diserap Beban & Pembacaan Jurnal di `gl_engine/reports.py`

**KODE LAMA (Sebelum Perbaikan):**
```python
# LAMA: Seluruh transaksi yang bukan ppn_terposting langsung diasumsikan DISERAP_BIAYA,
# menelan transaksi BELUM_DIPOSTING dan SELISIH_JURNAL ke dalam total_ppn_diserap_sen
if ppn_terposting:
    total_ppn_masukan_gl_sen += ppn_gl_sen
else:
    # BUG: Menggelembungkan PPN Diserap Biaya untuk transaksi unposted / selisih!
    total_ppn_diserap_sen += tax_amount_sen
```

**KODE BARU (Setelah Perbaikan):**
```python
# BARU: Agregasi ketat 4 kuadran sesuai PSAK 202 dan verifikasi jurnal aktual
if status_pembebanan == "DIKREDITKAN_GL":
    total_ppn_masukan_gl_sen += ppn_gl_sen
elif status_pembebanan == "DISERAP_BIAYA":
    total_ppn_diserap_sen += tax_amount_sen
elif status_pembebanan == "BELUM_DIPOSTING":
    total_ppn_belum_diposting_sen += tax_amount_sen
elif status_pembebanan == "SELISIH_JURNAL":
    total_ppn_selisih_gl_sen += abs(tax_amount_sen - ppn_gl_sen)
```

---

#### F-02: Pencegahan Baris Nol Tax Ledger di `routes/purchase_api.py`

**KODE LAMA (Sebelum Perbaikan):**
```python
# LAMA: Langsung mencatat tax ledger tanpa memeriksa nominal positif
if tax_rate_obj:
    record_tax_ledger_entry(
        c,
        tax_type=tax_rate_obj.get("tax_type", "PPN"),
        rate=tax_rate_obj.get("rate", 0),
        tax_amount_sen=t_sen, # Bisa bernilai 0 sen!
        # ...
    )
```

**KODE BARU (Setelah Perbaikan):**
```python
# BARU: Hanya mencatat tax_ledger_entries jika t_sen > 0 (pencegahan baris mubazir)
# Snapshot purchase_invoice_line_taxes tetap menyimpan tarif dan nilai 0 sen
if tax_rate_obj and t_sen > 0:
    record_tax_ledger_entry(
        c,
        tax_type=tax_rate_obj.get("tax_type", "PPN"),
        rate=tax_rate_obj.get("rate", 0),
        tax_amount_sen=t_sen,
        # ...
    )
```

---

#### F-03: Penegakan Wajib Master Item di `routes/purchase_api.py`

**KODE LAMA (Sebelum Perbaikan):**
```python
# LAMA: Mengizinkan line tanpa inv_item_kode dan fallback ke COA header/vendor
item_kode = getattr(line, "inv_item_kode", None)
if item_kode:
    # verifikasi item
    pass
else:
    # Membiarkan item kosong dan langsung memakai fallback COA biaya!
    line_coa = default_coa_kode
```

**KODE BARU (Setelah Perbaikan):**
```python
# BARU: Fail-closed gatekeeper di create_invoice dan create_instant_cash
item_kode = (getattr(line, "inv_item_kode", None) or "").strip()
if not item_kode:
    raise HTTPException(
        status_code=400,
        detail=f"Baris ke-{idx + 1}: Kode master barang/jasa (inv_item_kode) wajib diisi."
    )

item_row = c.execute(
    "SELECT kode, nama, jenis, is_active, category_kode FROM inv_items WHERE kode = ?",
    (item_kode,)
).fetchone()

if not item_row:
    raise HTTPException(
        status_code=400,
        detail=f"Baris ke-{idx + 1}: Master barang/jasa '{item_kode}' tidak ditemukan di sistem."
    )

if not item_row["is_active"]:
    raise HTTPException(
        status_code=400,
        detail=f"Baris ke-{idx + 1}: Master barang/jasa '{item_kode}' ({item_row['nama']}) berstatus NON-AKTIF."
    )
```

---

#### F-04: Interval Status PKP & Pengecualian Draft di `routes/settings_api.py`

**KODE LAMA (Sebelum Perbaikan):**
```python
# LAMA: Hanya mengecek status != 'VOID', sehingga dokumen DRAFT ikut terhitung memblokir
cond_s = "status != 'VOID'"
cond_p = "status != 'VOID'"
cond_dp = "anchor_1 = 'DP' AND status != 'VOID'"
```

**KODE BARU (Setelah Perbaikan):**
```python
# BARU: Mengecualikan DRAFT dan VOID secara tegas; dokumen yang mengikat pembukuan tetap terlindungi
cond_s = "status NOT IN ('DRAFT', 'VOID')"
cond_p = "status NOT IN ('DRAFT', 'VOID')"
cond_dp = "anchor_1 = 'DP' AND status NOT IN ('DRAFT', 'VOID')"
```

---

### 4. Bukti Verifikasi Pengujian (Raw Test Output)

Eksekusi 12 test suite terintegrasi (mencakup verifikasi temporal PKP, integritas pembelian, sunken flaws phase 2, bank claims, tax rounding, contract report, dan comprehensive audit closure) menghasilkan **100% GREEN (83 Passed, 0 Failed)**:

```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collected 83 items

tests\test_brief_20261028_tax_and_pkp_fixes.py .......                   [  8%]
tests\test_tax_purchase_and_pkp_temporal_verification.py ........        [ 18%]
tests\test_pkp_toggle_matrix.py ......................                   [ 44%]
tests\test_purchase_sunken_flaws_phase2.py ........                      [ 54%]
tests\test_purchase_instant_cash_bank_claim.py ....                      [ 59%]
tests\test_f09_f08_instant_cash_purchase.py ....                         [ 63%]
tests\test_purchase_step1_integrity.py ...                               [ 67%]
tests\test_purchase_step3_dual_tax.py ..                                 [ 69%]
tests\test_purchase_step4_tax_void.py .                                  [ 71%]
tests\test_tax_report_contract.py ..                                     [ 73%]
tests\test_tax_remediation_strict.py ..........                          [ 85%]
tests\test_tax_comprehensive_audit_closure.py ............               [100%]

===================== 83 passed, 2149 warnings in 13.24s ======================
```

---

### 5. File yang Dimodifikasi

1. [`gl_engine/reports.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py): Agregasi PPN Diserap Beban (PSAK 202) terpisah dari transaksi unposted/selisih GL.
2. [`routes/report_pdf_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py): Tampilan rekonsiliasi dan laporan pajak PDF memisahkan kreditabel vs diserap biaya vs unposted.
3. [`routes/purchase_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py): Guard nominal positif `t_sen > 0` pada tax ledger instant cash (F-02) dan validasi fail-closed master item aktif pada seluruh baris faktur pembelian (F-03).
4. [`routes/settings_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py): Temporalitas interval status PKP `[pkp_effective_date, pkp_revoked_date)` dan guard dokumen posted (mengecualikan DRAFT dan VOID) (F-04).
5. [`docs/plans/2026-10-28_BRIEF_PERBAIKAN_TEMUAN_PAJAK_PEMBELIAN_DAN_STATUS_PKP.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/plans/2026-10-28_BRIEF_PERBAIKAN_TEMUAN_PAJAK_PEMBELIAN_DAN_STATUS_PKP.md): Sinkronisasi status implementasi F-01 s.d. F-04 dan catatan batas DDL Single Foundation.
6. [`tests/test_tax_report_contract.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_tax_report_contract.py): Sinkronisasi ekspektasi kontrak `commercial_tax_summary` yang kini menyertakan `tax_breakdown`.
7. [`tests/test_tax_purchase_and_pkp_temporal_verification.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_tax_purchase_and_pkp_temporal_verification.py): Suite pengujian mendalam untuk verifikasi F-01, F-02, F-03, F-04, dan parsing PDF via PyPDF.

