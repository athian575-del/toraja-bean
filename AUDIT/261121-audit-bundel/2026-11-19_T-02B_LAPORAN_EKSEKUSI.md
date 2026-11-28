# LAPORAN EKSEKUSI — TIKET T-02B (PENYELESAIAN F-11, F-14, F-15, F-16)

**Tanggal Eksekusi:** 2026-11-19  
**Otorisasi:** Disetujui eksplisit oleh User (Keputusan `K-05`, termasuk override `[FULL FROZEN FILE]` khusus `get_invoice` pada `routes/purchase_api.py` dan `routes/sales_api.py`).  
**Status Akhir:** **SELESAI & TERVERIFIKASI** (`py_compile`, uji *in-memory* Python, `npx vite build`, dan ESLint 0 error baru pada baris editan; database production `coffee - REMBRANDT.db` tidak disentuh).

---

## 1. RINGKASAN PERUBAHAN (8 FILE)

### A. Backend Detail API (Satuan Rupiah via `from_sen`, Zero Hardcode, ANSI-SQL Portabel)
1. **`routes/purchase_api.py`** (`get_invoice`, `L33, L408-496`):
   - Mengimpor `resolve_invoice_tax_split` dari `routes/purchase_report_api.py`.
   - Menghitung `total_bruto_sen`, `total_diskon_sen`, `dpp_net_sen` dalam integer sen sebelum konversi `_money_response`.
   - Query `purchase_invoice_line_taxes` kini melakukan `LEFT JOIN tax_rates` & `LEFT JOIN tax_jenis` untuk menyertakan `UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis` pada `lines[].taxes`.
   - Memisahkan `ppn` dan `pph` via `resolve_invoice_tax_split` serta mengembalikan `total_bruto`, `total_diskon`, `dpp_net`, `ppn`, `pph` dalam Rupiah, sambil menjaga penuh `total_before_tax`, `total_tax`, dan `total` untuk *backward compatibility*.
2. **`routes/sales_api.py`** (`get_invoice`, `L28, L383-463`):
   - Mengimpor `resolve_invoice_tax_split` dari `routes/purchase_report_api.py`.
   - Query `sales_invoice_line_taxes` kini menyertakan `UPPER(COALESCE(tj.kode, tr.jenis, '')) AS jenis` via `LEFT JOIN tax_rates` & `LEFT JOIN tax_jenis`.
   - Mengembalikan `dpp_net`, `ppn`, dan `pph` dalam Rupiah (selain `total_bruto`, `total_diskon`, `total_before_tax`, `total_tax`, `total`).
3. **`routes/direct_sales_api.py`** (`get_direct_cash_sale_detail`, `L52, L708-799`):
   - Mengimpor `resolve_invoice_tax_split` dari `routes/purchase_report_api.py`.
   - Menghitung `total_bruto_sen`, `total_diskon_sen`, dan `dpp_net_sen` dari `lines` mentah (satuan sen) **sebelum** konversi `formatted_lines` via `from_sen`.
   - Query `sales_invoice_line_taxes` melakukan `LEFT JOIN tax_rates` & `LEFT JOIN tax_jenis`, mengembalikan `tax_kode`, `tax_nama`, `tarif_bp`, `jenis`, dan `tax_nominal` (`from_sen`).
   - Mengembalikan `total_bruto`, `total_diskon`, `dpp_net`, `ppn`, dan `pph` dalam Rupiah di samping `total_before_tax`, `total_tax`, `total`.

### B. Frontend Modal Detail & Pratinjau WYSIWYG
4. **`frontend-v2/src/components/CommercialInvoicePreviewModal.jsx`** (`L77-92, L255-263, L326-360`):
   - Memisahkan perhitungan `totalBruto`, `totalDiskon`, `subtotal` (`dpp_net`), `ppn`, `pph`, dan `total` (`subtotal + ppn - pph`).
   - Menghapus label menyesatkan `"PPN / Pajak:"` dan menggantinya dengan baris terpisah `PPN` (`+{formatRp(ppn)}`, hanya tampil saat `ppn > 0` — bersih pada Non-PKP) serta `Potongan PPh` (`-{formatRp(pph)}`, hanya tampil saat `pph > 0`).
   - Menampilkan `Total Bruto`, `Potongan Diskon`, serta rincian diskon per baris saat `nominal_diskon > 0`.
5. **`frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx`** (`L37-52, L176-184, L213-246`):
   - Memisahkan `totalBruto`, `totalDiskon`, `subtotal` (`dpp_net`), `ppn`, `pph`, dan `total` (`subtotal + ppn - pph`).
   - Mengganti label `"Pajak (PPN/PPh):"` menjadi baris terpisah `PPN` (`+...` bila `ppn > 0`) dan `Potongan PPh` (`-...` bila `pph > 0`), serta menampilkan `Total Bruto`, `Diskon`, dan catatan diskon per baris saat `nominal_diskon > 0`.
6. **`frontend-v2/src/pages/PurchaseInvoicesPage.jsx`** (`L782-827`):
   - Menampilkan catatan diskon baris & footer `Total Harga Kotor` / `Potongan Diskon` saat `total_diskon > 0`, memakai `dpp_net ?? total_before_tax` untuk `Subtotal Bersih (DPP)`.
   - Memisahkan `Pajak` menjadi label netral **`+ PPN`** (`ppn > 0`, selaras PKP & Non-PKP) dan **`- Potongan PPh`** (`pph > 0`).
7. **`frontend-v2/src/pages/SalesInvoicesPage.jsx`** (`L612-620`):
   - Menggunakan `dpp_net ?? total_before_tax` untuk `Subtotal Bersih (DPP)`, dan memisahkan **`+ PPN`** (hanya saat `ppn > 0`) serta **`- Potongan PPh`** (hanya saat `pph > 0`).
8. **`frontend-v2/src/pages/DirectSalesPage.jsx`** (`L1150-1244, L1282, L1350, L1385, L1424`):
   - Memperbaiki `open=` -> `isOpen=` pada keenam `<Modal>` (`F-14`).
   - Memperbaiki label kolom `"Harga"` -> `"Jumlah Kotor"` serta menambahkan ringkasan lengkap `Total Kotor`, `Potongan Diskon` (bila `> 0`), `Subtotal (DPP)`, `+ PPN` (bila `ppn > 0`), `- Potongan PPh` (bila `pph > 0`), dan `Total Akhir` menggunakan CSS variables valid dari `frontend-v2/src/index.css` (`--color-muted`, `--color-amber`, `--color-red`, `--color-green-dark`, `--color-border`).

---

## 2. BUKTI VERIFIKASI

### 2.1 Compile & Uji In-Memory Backend (Zero Touch DB Production)
1. **Syntax & Bytecode Check:**
   ```
   py -m py_compile routes/purchase_api.py routes/sales_api.py routes/direct_sales_api.py
   -> Exit code: 0
   ```
2. **Uji In-Memory SQLite (`migrations.runner._create_database` + mock `db()`):**
   Memanggil langsung `purchase_api.get_invoice`, `sales_api.get_invoice`, dan `direct_sales_api.get_direct_cash_sale_detail` untuk 4 skenario:
   - `PI-TEST-01` (AP Bruto Rp 1.000.000, Diskon Rp 100.000, PPN 11% Rp 99.000, PPh 23 2% Rp 18.000):
     `total_bruto=1000000`, `total_diskon=100000`, `dpp_net=900000`, `ppn=99000`, `pph=18000`, `total=981000` (`total_before_tax=1000000`, `total_tax=117000`, `lines[0].taxes[].jenis={'PPN','PPH'}`).
   - `PI-LEGACY-01` (AP legacy tanpa baris `line_taxes`, fallback `resolve_invoice_tax_split`):
     `dpp_net=100000`, `ppn=11000`, `pph=2000`, `total=109000`.
   - `SI-TEST-NONPKP` (AR Non-PKP Bruto Rp 550.000, Diskon Rp 50.000, PPh 23 2% Rp 10.000):
     `total_bruto=550000`, `total_diskon=50000`, `dpp_net=500000`, `ppn=0`, `pph=10000`, `total=490000` (`lines[0].taxes[0].jenis='PPH'`).
   - `DC-TEST-01` (POS Direct Cash Bruto Rp 200.000, Diskon Rp 20.000, PPN 11% Rp 19.800, PPh 2% Rp 3.600):
     `total_bruto=200000`, `total_diskon=20000`, `dpp_net=180000`, `ppn=19800`, `pph=3600`, `total=196200` (`lines[0].taxes[].jenis={'PPN','PPH'}`, `tax_nama='PPN 11%'`).
   - Output aktual:
     ```
     IN_MEMORY_VERIFICATION_OK
     AP: 1000000 100000 900000 99000 18000 981000
     AP_LEGACY: 100000 11000 2000 109000
     AR_NONPKP: 550000 50000 500000 0 10000 490000
     POS: 200000 20000 180000 19800 3600 196200
     ```

### 2.2 Build & Lint Frontend (`frontend-v2`)
1. **Production Build (`npx vite build`):**
   - `✓ 885 modules transformed.`
   - `✓ built in 3.28s` (`BUILD_EXIT=0`).
2. **ESLint Lokal (`.\node_modules\.bin\eslint.cmd`):**
   - `PurchaseVoucherPreviewModal.jsx`: **0 error**.
   - `CommercialInvoicePreviewModal.jsx`: **0 error baru** (1 error pre-existing pada `L56` `react-hooks/set-state-in-effect`).
   - `DirectSalesPage.jsx`: **0 error baru** (5 error pre-existing pada `L2, L123, L128, L327, L328`).
   - `PurchaseInvoicesPage.jsx`: **0 error baru** (7 error pre-existing pada `L68, L94, L119, L120, L228, L1343, L1344`).
   - `SalesInvoicesPage.jsx`: **0 error baru** (3 error pre-existing pada `L89, L191, L359`).

---

## 3. STATUS LOG & CATATAN RESIDUAL
- `00_LOG_TEMUAN_DAN_KEPUTUSAN.md` telah diperbarui: `K-05` dikunci; `F-11`, `F-14`, `F-15`, dan `F-16` berstatus `SELESAI (T-02B, 2026-11-19)`.
- `F-10` (`purchase_invoices.total_before_tax` bruto pada `INSERT`) dan `F-12` (klasifikasi `PB1`) tetap `OPEN` sesuai skop T-02B.
- *Keterbatasan Verifikasi:* Modal preview dan modal detail React belum diverifikasi secara visual di sesi browser interaktif; disarankan inspeksi visual singkat pada faktur pembelian berdiskon + PPN + PPh, faktur penjualan Non-PKP, serta modal detail POS kasir.
