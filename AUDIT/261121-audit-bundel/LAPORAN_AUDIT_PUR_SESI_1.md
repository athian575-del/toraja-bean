# LAPORAN AUDIT READ-ONLY JALUR B — DOMAIN PUR (PENGADAAN & HUTANG)
**Sesi 1: Penelusuran Alur Kode (UI -> FastAPI -> DB), Kepatuhan PSAK, & Over-Engineering**

* **Mode Operasional:** AUDIT READ-ONLY (Evidence-First)
* **Tanggal Audit:** 18 November 2026
* **Domain Target:** PUR (Purchase Orders, Purchase Invoices, Payment Out, Tax Split, GL Impact)
* **Acuan Konfigurasi Fisik:** `coffee - REMBRANDT.db` (DBV-87, `entity_legal_type=PRIBADI`, `status_pkp=0`, `inv_enabled=0`)
* **Acuan Regulasi Bisnis:** `AUDIT_SPEC.md` & `ERP_DOMAIN_CONTRACTS.md`

---

## 1. PEMETAAN ALUR DATA & SIKLUS HIDUP TRANSAKSI (END-TO-END FLOW)

```
[Purchase Order (PO)]
       │
       ▼ (Status: DRAFT -> OUTSTANDING / Tanpa Jurnal GL)
[Purchase Invoice (Tagihan Masuk)]
       │
       ├─► 1. Auto-Resolve Akun:
       │      • Item FISIK non-proyek -> Akun Persediaan (1140010/1140012)
       │      • Item JASA atau Proyek -> Akun HPP (5510010/5500010)
       │
       ├─► 2. Logika Perpajakan:
       │      • PPN Masukan (Jika Vendor PKP): Diserap (absorbed) ke HPP/Persediaan (karena Perusahaan Non-PKP).
       │      • PPh 23 / 4(2): Dikreditkan ke Utang PPh (2230012/2230013), mengurangi Hutang AP bersih.
       │
       ├─► 3. GL Posting:
       │      Debit : Persediaan / HPP (DPP + PPN Terserap)
       │      Kredit: Hutang Dagang (DPP + PPN - PPh Potongan)
       │      Kredit: Utang PPh 23 / 4(2) (Nominal Pemotongan)
       │
       ▼ (Status: OUTSTANDING / PARTIAL / LUNAS)
[Payment Out (Pelunasan Hutang)]
       │
       ├─► Validasi Alokasi: sum(nominal_alokasi) == nominal_total
       ├─► Metode Bayar:
       │      • TRANSFER: Kredit Bank BCA (1110010), Debet Hutang Dagang (2200010)
       │      • CASH: Kredit Kas Fisik, Debet Hutang Dagang
       │      • POTONG_DP: Kredit Uang Muka Vendor (1150010), Debet Hutang Dagang
       │      • KAS_KECIL: Kredit Kas Kecil (1125020), Debet Hutang Dagang (Auto-drain FIFO)
       │
       ▼ (Status: POSTED)
[Void Protocol]
       • Void Payment Out: Jurnal Pembalik (REV-), Unclaim Mutasi Bank, Restore Status Invoice.
       • Void Purchase Invoice: Jurnal Pembalik (REV-), Cascade Void Mutasi Stok (LIFO), Hapus Tax Ledger.
```

---

## 2. TABEL 1: PENYIMPANGAN TERHADAP KONFIGURASI DB PRODUCTION

Tabel ini merinci ketidaksesuaian logika kode terhadap parameter konfigurasi aktif di Database Production:

| No | Parameter DB Production | Nilai Aktif di DB | Perilaku Logika Kode Saat Ini | Lokasi Kode (Berkas & Baris) | Dampak Bisnis & Akuntansi | Tingkat Resiko |
|---|---|---|---|---|---|---|
| 1 | **Status Modul Stok (`inv_enabled`)** | `0` (Modul Inventori Non-Aktif) | Kode backend **sama sekali tidak membaca parameter `inv_enabled`**. Pada pembelian barang FISIK non-proyek, kode tetap memaksa mendebit Akun Persediaan (`1140010`) dan memperbarui tabel `inv_stock_balances` serta `inv_valuation_balances`. | [routes/purchase_api.py#L595-L599](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L595-L599)<br>[core/inventory_valuation.py#L791-L854](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L791-L854) | **Saldo Aset Menggantung (Floating Trapped Asset):** Saldo akun `1140010` bertambah di Neraca, namun staf operasional tidak dapat mengeluarkan stok karena menu inventori mati. Pembelian retail/kantor non-proyek terperangkap di aset dan tidak pernah diakui sebagai beban HPP. | **TINGGI (CRITICAL)** |
| 2 | **Status PPN (`status_pkp`)** | `0` (Non-PKP) | Di Buku Besar (GL), PPN masukan vendor berhasil diserap ke HPP/Aset (tidak muncul di akun `1150012`). **NAMUN pada subledger pajak, fungsi `record_tax_ledger_entry` tetap mencatat PPN tersebut dengan `tax_jenis_kode='PPN'`**. | [routes/purchase_api.py#L908-L924](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L908-L924) | **Distorsi Pelaporan Fiskal:** Buku pembantu pajak (`tax_ledger_entries`) mencatat mutasi PPN Masukan seolah-olah perusahaan berstatus PKP yang berhak mengkreditkan pajak. | **SEDANG** |
| 3 | **Pemisahan Akun PPh Final Konstruksi (`tax_rates.coa_kode`)** | `2230013` (Utang PPh Final Konstruksi) | Pemotongan PPh 4(2) konstruksi vendor dikreditkan ke `2230013` sesuai konfigurasi DB `tax_rates`. | [routes/purchase_api.py#L287-L295](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L287-L295) | **PATUH:** Kode membaca kolom `coa_kode` dari tabel `tax_rates` secara dinamis tanpa hardcode nomor akun. | **VALID (PATUH)** |
| 4 | **Metode Internal Settlement (`payment_methods.is_non_cash`)** | `POTONG_DP` & `KAS_KECIL` (`is_non_cash=1`) | Kode memvalidasi bahwa `POTONG_DP` dan `KAS_KECIL` tidak boleh mencairkan kas/bank baru dan mengunci akun pengurang ke `akun_um_vendor` (`1150010`) dan `akun_kas_kecil` (`1125020`). | [routes/purchase_api.py#L1226-L1230](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1226-L1230) | **PATUH:** Integritas uang muka dan kas kecil terjaga bebas mutasi bank semu. | **VALID (PATUH)** |

---

## 3. TABEL 2: BUG LOGIKA ALUR, JALUR SIMPAN & OVER-ENGINEERING DI KODE

Tabel ini memetakan temuan bug empiris pada berkas UI React dan router/service FastAPI untuk Domain PUR:

| No | Kategori Cacat | Nama Cacat / Anomali | Uraian Masalah & Bukti Kode Empiris | Lokasi Berkas & Baris | Dampak Sistem & Rekomendasi Solusi |
|---|---|---|---|---|---|
| 1 | **Bug Jalur Save (UI vs BE Mismatch)** | **Validasi Penempatan Gudang (`location_kode`) Tabrakan** | Di UI [PurchaseInvoicesPage.jsx#L427](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L427), item fisik diizinkan simpan tanpa `location_kode` asalkan `cost_center` terisi (`!form.location_kode && !form.cost_center`). **NAMUN di Backend [core/po_match_service.py#L29-L37](file:///c:/Users/athia/Documents/00CEPLOK%201/core/po_match_service.py#L29-L37), fungsi `validate_placement` menolak keras jika `location_kode` kosong (`qty_f > 0 and jenis in JENIS_STOCK_MANAGED and not lok -> raise ValueError`)**. | [frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L427-L430](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L427-L430)<br>[core/po_match_service.py#L29-L37](file:///c:/Users/athia/Documents/00CEPLOK%201/core/po_match_service.py#L29-L37) | **Crash HTTP 422 saat Simpan:** Pengguna yang mengisi proyek tanpa memilih gudang penerima akan diloloskan oleh form UI tetapi langsung ditolak oleh backend dengan galat validasi penempatan. |
| 2 | **Bug Perhitungan & Pajak (Fatal)** | **Asumsi Siluman `total_tax` Menggandakan PPh di Laporan Register Faktur** | Di database, kolom `purchase_invoices.total_tax` menyimpan **Total Pajak Keseluruhan (PPN + PPh)**. Pada modul laporan [purchase_report_api.py#L79-L81](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_report_api.py#L79-L81) dan [report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py), kode membuat asumsi cacat: `ppn = int(r["total_tax"])` dan `pph = dpp + ppn - total`. Secara matematis: `dpp + (PPN + PPh) - (dpp + PPN - PPh) = 2 * PPh`. Nilai PPh terhitung **Dua Kali Lipat (2x)** dan PPN tergelembung sebesar nilai PPh! | [routes/purchase_report_api.py#L78-L82](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_report_api.py#L78-L82)<br>[routes/report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py) | **Laporan Keuangan & Pajak Rusak:** Nilai rekapitulasi PPN dan PPh pada Register Faktur Pembelian (JSON, Excel, dan PDF) sepenuhnya salah hitung saat faktur memiliki potongan PPh 23 / 4(2). |
| 3 | **Bug Jalur Save (Silent Field Drop)** | **Kolom DDL `sumber_dana_kode` Tidak Pernah Disimpan** | DDL tabel `payment_out_header` memiliki kolom `sumber_dana_kode`. Namun pada Pydantic model `PaymentOutBody` field ini tidak ada, dan pada query `INSERT INTO payment_out_header` kolom ini sengaja dilewati, menyisakan nilai `NULL` permanen. | [routes/purchase_api.py#L1435-L1439](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1435-L1439)<br>[migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) | **Data Hilang Diam-Diam:** Klasifikasi sumber pendanaan kas/bank terputus di tingkat header pembayaran. |
| 4 | **Bug Jalur Save (UI Omission)** | **Kolom Diskon Baris (`nominal_diskon`, `diskon_id`) Ditinggalkan di UI** | Skema DDL dan Pydantic Backend mendukung diskon per baris item pembelian (`nominal_diskon`, `diskon_id`). Namun di antarmuka `PurchaseInvoicesPage.jsx`, tidak ada kotak isian maupun kalkulasi diskon baris sama sekali. | [frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L450-L466](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchaseInvoicesPage.jsx#L450-L466) | **Fitur Terpotong:** Pengguna tidak dapat mencatat diskon faktur dari vendor secara transparan per item. |
| 5 | **Bug Integritas Finansial (Hukum PSAK)** | **Penghapusan Fisik (`DELETE`) pada `tax_ledger_entries` Saat Void Faktur** | Sesuai kontrak ERP `ERP_DOMAIN_CONTRACTS.md` §2, seluruh pembatalan transaksi finansial dilarang menggunakan perintah `DELETE`. Namun pada fungsi `void_purchase_invoice`, kode mengeksekusi `DELETE FROM tax_ledger_entries WHERE no_dokumen = ?`. | [routes/purchase_api.py#L1044-L1047](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1044-L1047) | **Pelanggaran Jejak Audit (Sunken Flaw):** Riwayat subledger pajak terhapus permanen dari basis data, bertentangan dengan prinsip pembukuan akuntansi berbasis *reversal entry*. |
| 6 | **Over-Engineering & Dead Code** | **Template `ahs_coa_mapping` Terputus dari Pembelian** | DDL menyediakan tabel `ahs_coa_mapping` dan `ahs_coa_mapping_lines` untuk memetakan komponen RAB ke akun COA. Baris pembelian juga memiliki kolom `rab_komponen_kode`. Namun di kode resolver `resolve_inventory_item_coa`, pemetaan AHS **sama sekali tidak pernah dipanggil** (hanya mengecek `inv_categories` lalu fallback ke `settings`). | [core/settings.py#L420-L485](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L420-L485)<br>[routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py) | **Kompleksitas Semu (Dead Architecture):** Struktur tabel AHS mapping membebani DDL namun tidak difungsikan dalam alur pengadaan riil. |
| 7 | **Keterbatasan Ergonomi Alur Pelunasan** | **UI Mengunci Pelunasan 1-to-1 (Tanpa Multi-Invoice Payment)** | Tabel `payment_out_lines` dirancang menampung banyak baris faktur dalam satu kali transfer bank. Namun modal di `PurchasePaymentsPage.jsx` hanya mengizinkan pelunasan 1 faktur per satu transaksi pembayaran. | [frontend-v2/src/pages/PurchasePaymentsPage.jsx#L357-L364](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PurchasePaymentsPage.jsx#L357-L364) | **Ketidakefisienan Operasional:** Pengguna yang membayar 5 tagihan vendor sekaligus dengan 1 bukti transfer harus membuat 5 transaksi pembayaran terpisah dan menanggung selisih pencocokan mutasi bank. |
| 8 | **Kekakuan Transaksi Finansial** | **Ketiadaan Pos Biaya Transfer Bank di Payment Out** | Backend `_create_payment_out_core` memberlakukan aturan kaku `sum(nominal_alokasi) == nominal_total`. Jika transfer bank dikenakan biaya admin (misal BI-FAST Rp 6.500), pengguna tidak dapat memasukkan pos biaya admin pada formulir pelunasan hutang. | [routes/purchase_api.py#L1404-L1406](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1404-L1406) | **Selisih Mutasi Bank:** Nilai mutasi bank yang terbit di rekening koran berbeda dengan nilai pembayaran yang dicatat di sistem. |

---

## 4. KESIMPULAN AUDIT SESI 1 (DOMAIN PUR)

1. **Integritas Transaksi & GL Atomicity:** Sangat kokoh. Pembentukan dokumen faktur pembelian dan pelunasan dibungkus dalam blok `with db() as c:` dengan mekanisme rollback otomatis jika terjadi kegagalan saldo atau penolakan periode kunci.
2. **Kepatuhan Non-PKP:** Logika penyerapan PPN ke HPP/Persediaan pada saat perusahaan Non-PKP berjalan dengan benar di Buku Besar (`akun_ppn_masukan` tidak didebit).
3. **Temuan Kritis yang Memerlukan Perbaikan:**
   * **Cacat Hitung Pajak Laporan (No. 2):** Rumus kalkulasi PPh pada `purchase_report_api.py` dan `report_pdf_api.py` wajib segera dikoreksi agar tidak lagi menggandakan nilai PPh ($2\times$) dan menggelembungkan PPN.
   * **Benturan Validasi Gudang (No. 1):** Selaraskan validasi UI `PurchaseInvoicesPage.jsx` dengan backend `validate_placement` agar pengguna tidak mengalami galat HTTP 422 saat memilih proyek tanpa memilih gudang.
   * **Paradoks `inv_enabled = 0` (No. 1 Tabel 1):** Sistem perlu mempertimbangkan bypass persediaan langsung ke HPP jika pengguna secara sadar mematikan modul inventori.
