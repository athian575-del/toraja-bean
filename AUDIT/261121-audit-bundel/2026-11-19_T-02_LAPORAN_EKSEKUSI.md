# LAPORAN EKSEKUSI TIKET T-02 — TAHAP C (3 FILE BACKEND + VERIFIKASI IN-MEMORY)

> **Tanggal:** 2026-11-19  
> **Status:** **SELESAI & TERVERIFIKASI** (DB Production tidak disentuh / *strict read-only*)  
> **Otorisasi:** Override `[FULL FROZEN FILE]` & `[FROZEN SECTION]` diberikan eksplisit oleh User sesuai Keputusan **K-04**.

---

## 1. PENGECEKAN PRA-EDIT WAJIB

1. **Tipe Kembalian `get_commercial_tax_rate` (`core/tax_policy.py:347-374` & `core/db_adapter.py:389-390`):**
   - `row()` mengembalikan `dict | None` (hasil `_SQLiteAdapter.fetchone()` membentuk dict kolom-nilai), dan `get_commercial_tax_rate` sudah mengembalikan `dict` dengan kolom `tj.requires_pkp` dan `tr.jenis`.
   - Sebagai pengamanan tambahan di `routes/purchase_api.py` (`_is_pkp_creditable_tax`), objek dikonversi aman via `tax_rate_obj if isinstance(tax_rate_obj, dict) else dict(tax_rate_obj)` sebelum `.get(...)`.
2. **Formatter `"kind": "money"` untuk Bilangan Negatif (`core/pdf_generator.py:45-55`):**
   - `_format_sen(value)` mendukung integer negatif secara eksplisit (`sign = "-" if value < 0 else ""`), sehingga `-pph_sen` pada `"Potongan PPh"` terformat menjadi `-190.000,00` (dibuktikan langsung lewat render HTML `render_business_document`).

---

## 2. RINGKASAN PERUBAHAN KODE (HANYA 3 FILE BACKEND)

### File 1: `routes/purchase_report_api.py` (Target 1A)
- Menambahkan helper `resolve_invoice_tax_split(...)` (`L46-69`) untuk memisahkan PPN vs PPh secara eksak dari tabel baris pajak, dengan *fallback* deterministik untuk faktur historis tanpa baris di `*_invoice_line_taxes` (`tax_row_count == 0` dan `total_tax > 0`), termasuk pemulihan eksak kombinasi PPN + PPh historis (`est_ppn = (total_tax_hdr + diff_sen) // 2`, `est_pph = (total_tax_hdr - diff_sen) // 2` jika valid).
- Memperbarui `_load_purchase_register` (`L74-168`):
  - Menggunakan ANSI-SQL portabel (`COALESCE`, `CASE WHEN`, `<> 'VOID'`, *derived table* `ln` dari `purchase_invoice_lines` untuk `net_dpp_sen` dan *derived table* `tx` dari `purchase_invoice_line_taxes JOIN tax_rates JOIN tax_jenis` untuk `ppn_sen` & `pph_sen`).
  - `_purchase_register_excel` (`L170+`) otomatis selaras 100% karena mengonsumsi hasil `(rows_data, summary)` dari `_load_purchase_register`.

### File 2: `routes/report_pdf_api.py` (Target 1B, 1C, 1D)
- Mengimpor `resolve_invoice_tax_split` dari `routes.purchase_report_api` (`L41`) dan mengekstrak helper `_resolve_single_invoice_tax_breakdown(...)` (`L46-77`) agar tidak ada duplikasi kueri pajak satuan.
- **`get_sales_invoice_register_pdf` (`L1583-1730`):** Query diganti ke ANSI-SQL *derived tables* (`sales_invoice_lines` + `sales_invoice_line_taxes JOIN tax_rates JOIN tax_jenis`), memisahkan kolom `PPN` (`ppn_sen`) dan `PPh` (`pph_sen`), orientasi `"landscape"`, serta ringkasan `Total DPP`, `Total PPN`, `Total PPh`, `Total Penjualan`.
- **`_purchase_invoice_voucher_context` (`L2147-2255`):** Menggunakan `_resolve_single_invoice_tax_breakdown` (`L2202`) dengan `dpp_sen = line_net` (bila ada baris), memvalidasi `total_sen == line_net + ppn_sen - pph_sen`, dan menampilkan `"PPN"` bila `ppn_sen > 0` serta `"Potongan PPh"` (`-pph_sen`) bila `pph_sen > 0`.
- **`_sales_invoice_context` (`L2490-2600`):** Menggunakan `_resolve_single_invoice_tax_breakdown` (`L2547`) dengan `dpp_sen = lines_net_sen` (bila ada baris), menampilkan `"PPN"` hanya jika `ppn_sen > 0` dan `"Potongan PPh"` (`-pph_sen`) hanya jika `pph_sen > 0`.
- **`get_purchase_invoice_register_pdf` (`L2828-2970`):** Query diganti ke ANSI-SQL *derived tables* (`purchase_invoice_lines` + `purchase_invoice_line_taxes JOIN tax_rates JOIN tax_jenis`), memisahkan kolom `PPN` (`ppn_sen`) dan `PPh` (`pph_sen`), orientasi `"landscape"`, serta ringkasan `Total DPP`, `Total PPN`, `Total PPh`, `Total Pembelian`.

### File 3: `routes/purchase_api.py` (Target 2)
- Menambahkan helper `_is_pkp_creditable_tax(tax_rate_obj)` (`L298-303`) berbasis atribut dinamis `requires_pkp` / `jenis == 'PPN'` (tanpa hardcode kode tarif maupun COA).
- Menambahkan guard pada **`create_invoice`** (`L920-926`) dan **`create_instant_cash`** (`L2220-2226`) tepat sebelum `record_tax_ledger_entry`:
  ```python
  if not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj):
      continue
  ```
  Logika pencatatan WHT (PPh 23 / PPh 4(2)) pada `[FROZEN SECTION]` tidak diubah dan tetap tercatat normal.

**Skop Dijaga Ketat:** Tidak ada file lain yang diubah. `F-11` ditunda ke `T-02B`, sementara `F-10` dan `F-12` tetap `OPEN`.

---

## 3. BUKTI VERIFIKASI TEKNIS (IN-MEMORY, TANPA SENTUH DB PRODUCTION)

1. **Kompilasi & Import Modul:**
   ```powershell
   py -m py_compile routes/purchase_report_api.py routes/report_pdf_api.py routes/purchase_api.py
   py -c "import routes.purchase_report_api, routes.report_pdf_api, routes.purchase_api; print('IMPORT_OK')"
   ```
   **Hasil:** `IMPORT_OK` (exit code `0`).

2. **Pengujian Logika Murni In-Memory (`sqlite3.connect(":memory:")`):**
   - **Kasus 1 (Faktur Pembelian DPP 10.000.000, Diskon 500.000 -> Net DPP 9.500.000, PPN 11% = 1.045.000, PPh 23 2% = 190.000, Total = 10.355.000, dengan `total_before_tax` header sengaja GROSS 10.000.000):**
     - `_load_purchase_register`: `dpp=9500000.00`, `ppn=1045000.00`, `pph=190000.00`, `total=10355000.00` (identitas `DPP + PPN - PPh == Total` terpenuhi, bug `2x PPh` hilang).
     - `_purchase_register_excel`: sel `E7=9500000.0`, `F7=1045000.0`, `G7=190000.0`, `H7=10355000.0`.
     - `_purchase_invoice_voucher_context` + HTML render: `DPP=950000000`, `PPN=104500000`, `Potongan PPh=-19000000` (terformat `-190.000,00` di HTML), `Total Tagihan=1035500000`.
     - `get_purchase_invoice_register_pdf` (`HTML`): memuat `9.500.000,00`, `1.045.000,00`, `190.000,00`, `10.355.000,00`, orientasi `landscape`.
   - **Kasus 2 (Faktur Penjualan Non-PKP dengan PPh 23 saja: DPP 5.000.000, PPh 23 = 100.000, Total = 4.900.000):**
     - `_sales_invoice_context`: `DPP=500000000`, `Potongan PPh=-10000000`, `Total Tagihan=490000000` (tanpa baris `PPN`).
     - `get_sales_invoice_register_pdf` (`HTML`): memuat `5.000.000,00`, `100.000,00`, `4.900.000,00`, orientasi `landscape`.
   - **Kasus 3 (Legacy Fallback `resolve_invoice_tax_split`):**
     - `(1_000_000, 110_000, 1_110_000, 0, 0, 0) -> (110_000, 0)`
     - `(1_000_000, 20_000, 980_000, 0, 0, 0) -> (0, 20_000)`
   - **Kasus 4 (Guard Non-PKP ke `tax_ledger_entries`):**
     - Dengan `status_pkp='0'` (`company_is_pkp=False`), `_is_pkp_creditable_tax` mengembalikan `True` untuk `PPN` dan `False` untuk `PPH23-JASA` & `PPH4A2-KONSTR-KECIL`.
     - Simulasi loop pencatatan men-skip `PPN` dan tetap mencatat 2 baris `PPH` (`tarif_bps=200` senilai `19000000` sen dan `tarif_bps=175` senilai `16625000` sen) ke `tax_ledger_entries`.
   - **Hasil:** `ALL_IN_MEMORY_VERIFICATIONS_PASSED` (exit code `0`).
