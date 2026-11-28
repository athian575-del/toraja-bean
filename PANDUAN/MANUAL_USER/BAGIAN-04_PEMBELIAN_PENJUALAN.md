# MANUAL BOOK PENGGUNA — BAGIAN 4: PEMBELIAN & PENJUALAN (PUR/SAL)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/purchase_api.py` (12 EP), `routes/purchase_order_api.py` (10 EP), `routes/purchase_report_api.py`, `routes/sales_api.py` (9 EP), `routes/customer_dp_api.py` + halaman `PurchaseOrdersPage/PurchaseInvoicesPage/PurchasePaymentsPage/SalesInvoicesPage/SalesPaymentsPage/CustomerDownPaymentsPage.jsx` + test `tests/test_po_invoice_match.py`.*

---

## BAB 14 — PURCHASE ORDERS (PUR-05)

### 1. Lokasi Modul
* **Kode Modul**: `PUR-05` | Halaman: `PurchaseOrdersPage.jsx` | API: 10 endpoint
* Form berisi: Vendor, Tanggal, **Tanggal Jatuh Tempo**, **Tanggal Target Kirim**, Keterangan, **Alamat Pengiriman**, Cost Center, baris item. 📷

### 2. Prinsip Dasar
PO = pesanan resmi ke vendor SEBELUM barang datang. PO menjadi pagar belanja:
faktur pembelian (Bab 15) akan **dicocokkan ke PO** — sistem menghitung sisa
belum-terfaktur dan otomatis menutup PO saat lunas faktur.

> [!IMPORTANT]
> - PO berstatus **DRAFT** belum berpengaruh ke pembukuan. Klik **Post** untuk
>   mengaktifkannya sebagai pesanan sah.
> - Membatalkan faktur yang menempel pada PO akan **membuka kembali sisa PO**
>   otomatis (terverifikasi test `test_void_invoice_reopens_po`).
> - PO bisa di-Post **parsial**: faktur datang bertahap, PO menutup otomatis
>   setelah seluruh nilai terfaktur (`test_po_lifecycle_partial_then_close`).

### 3. Langkah Kerja 📷
1. Buka **Purchase Orders** → buat PO baru: pilih Vendor, isi tanggal, target kirim, alamat, dan baris item (boleh dikaitkan ke Cost Center/proyek).
2. Simpan → status DRAFT (nomor `PUR-YYMM-###`). Perbaiki bila perlu (edit).
3. Klik **Post** → PO aktif, siap dicocokkan dengan faktur.
4. Cetak dokumen PO (`po-preview` / `po-print`) untuk dikirim ke vendor.
5. Barang datang + faktur dari vendor → lanjut ke **Tagihan Pembelian** (Bab 15) dan tautkan ke PO ini.
6. Pantau sisa PO; laporan **Realisasi vs RAB** tersedia (`/purchase/reports/rab-realization`) untuk mengontrol anggaran proyek.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Belanja kecil tanpa pesanan | Lewati PO — pakai **Tagihan Pembelian** tanpa PO atau **Instant Cash** (Bab 15) |
| PO sudah Post tapi salah | Gunakan **Void** PO (tercatat, tidak dihapus) |
| Faktur vendor melebihi sisa PO | Sistem MENOLAK secara struktural (`test_po_link_structural_reject`) — cek kuantitas/harga |

---

## BAB 15 — TAGIHAN PEMBELIAN (PUR-02) & PEMBAYARAN HUTANG (PUR-04)

### 1. Lokasi Modul
* **Kode**: `PUR-02` (Tagihan) — halaman `PurchaseInvoicesPage.jsx`; `PUR-04` (Pembayaran) — halaman `PurchasePaymentsPage.jsx` 📷
* Kolom faktur: **Tanggal, No. Faktur, Vendor, Total, PPN, PPh, Status, Nota Fisik**
* Kolom pembayaran: **Tanggal, No Dokumen, Alokasi Faktur, Vendor, Nominal, Metode, Status**

### 2. Prinsip Dasar
Faktur vendor = sumber hutang. Tiga konsep kunci di layar ini:
1. **PPN & PPh otomatis** — sistem menghitung pajak masukan/potongan sesuai tarif
   di menu Dasar Pajak (TAX-01).
2. **Nota Fisik** — status bukti kertas dari vendor (`BELUM` → tercatat). Prinsip
   resmi sistem: *nota fisik = bukti sementara, data digital = bukti utama* (SOP 2026-09-16).
3. **Alokasi pembayaran** — satu pembayaran bisa melunasi beberapa faktur sekaligus.

> [!IMPORTANT]
> - **Instant Cash Purchase**: belanja tunai langsung (tanpa PO, tanpa nunggu
>   faktur) tersedia sebagai jalur cepat — barang masuk stok + kas keluar dalam
>   satu langkah. Gunakan hanya untuk pembelian kontan sederhana.
> - Pembayaran hutang WAJIB lewat faktur yang sudah ada — sistem menolak uang
>   keluar tanpa alokasi faktur (anti penyalahgunaan).
> - DP ke vendor (uang muka) dicek saldonya via endpoint khusus dan otomatis
>   dipertanggungkan saat faktur final.

### 3. Langkah Kerja 📷
**A. Catat faktur pembelian:**
1. Buka **Tagihan Pembelian** → tambah faktur: pilih Vendor, isi baris item + PPN/PPh.
2. Saat memilih akun COA pada baris belanja, sistem otomatis menyaring **hanya akun Debet** (Beban Operasional, HPP, Persediaan, Aset). Akun pendapatan, modal, atau hutang disembunyikan otomatis agar terhindar dari salah pilih.
3. (Bila ada PO) **tautkan ke nomor PO** — sistem memvalidasi nilai vs sisa PO.
4. Tentukan penempatan barang: **lokasi gudang** (wajib bila barang fisik) dan **cost center** (wajib bila beban proyek).
5. Simpan → nomor faktur `INV-YYMM-###`.

**B. Bayar hutang vendor (PUR-04):**
6. Buka **Pembayaran Hutang** → klik **+ Catat Pembayaran** → pilih faktur tagihan yang akan dibayar.
7. **Kotak Ringkasan Finansial (Financial Clue Box)** akan langsung muncul otomatis menampilkan:
   - **Total Tagihan**: Nilai asli faktur vendor.
   - **Sudah Dibayar**: Riwayat pembayaran yang sudah masuk sebelumnya.
   - **Sisa Hutang**: Kewajiban yang masih harus dibayar.
8. **Pengisian Nominal (Lunas vs Cicilan)**:
   - Ingin langsung lunas? Klik tombol **⚡ Bayar Lunas 100%**, nominal sisa akan terisi otomatis tanpa perlu mengetik manual.
   - Ingin mencicil? Ketik nominal yang dibayarkan saat ini. Sistem secara langsung memberikan petunjuk simulasi sisa hutang berikutnya dan status faktur otomatis menjadi `PARTIAL`.
9. **Metode Pembayaran**:
   - **Transfer Bank**: Wajib memilih rekening bank pembayar (BCA, Mandiri, dll.).
   - **Kas Tunai**: Jika perusahaan memiliki lebih dari satu brankas fisik kasir, pilih **Brankas Kas** yang mengeluarkan uang tunai.
   - **Potong Uang Muka (DP)**: Otomatis memotong saldo DP vendor yang sudah tercatat.
   - **Kas Kecil**: Pilih pemegang kas kecil (Karyawan/Tukang) yang membayarkan.
10. Simpan & Posting → jurnal tercatat dan sisa hutang berkurang otomatis.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Belanja kontan kecil, barang langsung habis | **Instant Cash** (satu langkah) |
| Barang datang sesuai PO | Faktur + tautkan PO |
| Faktur ditolak "tanpa lokasi" | Isi lokasi gudang penempatan barang |
| Ingin bayar lunas tanpa repot ketik angka | Klik tombol **⚡ Bayar Lunas 100%** di kotak ringkasan faktur |
| Membayar hutang secara bertahap (dicicil) | Isi nominal cicilan; lihat simulasi sisa hutang langsung di bawah kotak input |
| Bayar tunai dari brankas kasir tertentu | Pilih metode **Kas Tunai** lalu tentukan brankas kas fisik pengeluaran |
| Vendor kasih DP dulu | Catat DP vendor, sistem yang menghitung sisa saat faktur datang |
| Nota fisik belum ada | Boleh input faktur; tandai status Nota Fisik = BELUM, lengkapi belakangan |

---

## BAB 16 — PENJUALAN (OPS-02), PELUNASAN & UANG MUKA PELANGGAN

### 1. Lokasi Modul
* **Kode**: `OPS-02` (Penjualan) — `SalesInvoicesPage.jsx` (judul: **Tagihan Penjualan (AR)**); pelunasan: `SalesPaymentsPage.jsx`; DP: `CustomerDownPaymentsPage.jsx` 📷
* Kolom faktur: **Tanggal, No Invoice, Customer, Total, Sisa Piutang, Status**
* Kolom DP: **Tanggal, No. Uang Muka, Customer, Nominal, No. Ref. Transfer, Status, No. Faktur** (tautan faktur tujuan)

### 2. Prinsip Dasar
Faktur penjualan membentuk **piutang**; pelunasan mengalokasikan uang masuk ke
faktur (bisa 1 uang masuk ke banyak faktur). Uang muka (DP) pelanggan dicatat
terpisah dan **menempel otomatis ke faktur** yang terbit kemudian.

> [!IMPORTANT]
> - Nomor faktur `SI-YYMM-####`, pelunasan `SP-YYMM-####`, DP `DP-YYMM-####`.
> - Kwitansi uang muka punya cetakan resmi sendiri (WS-4).
> - Pembayaran dapat dicicil bertahap; faktur otomatis berstatus `PARTIAL` hingga seluruh nilai piutang lunas (`LUNAS`).

### 3. Langkah Kerja 📷
**A. Faktur penjualan:** buka **Penjualan** → pilih customer → isi item/PPN → simpan.

**B. Catat penerimaan pembayaran (AR):**
1. Buka **Penerimaan Penjualan** → klik **+ Catat Penerimaan**.
2. Pilih Tagihan (Invoice) pelanggan yang outstanding.
3. **Kotak Ringkasan Finansial** langsung menampilkan **Total Faktur**, **Sudah Diterima**, dan **Sisa Piutang**.
4. Tentukan nominal pembayaran:
   - Klik **⚡ Bayar Lunas 100%** untuk pelunasan penuh seketika.
   - Atau ketik nominal cicilan untuk pembayaran bertahap; sistem otomatis menghitung sisa piutang baru secara real-time.
5. Tentukan metode penerimaan:
   - **Transfer Bank**: Pilih akun rekening bank penerima.
   - **Kas Tunai**: Jika ada lebih dari satu kasir/brankas, pilih brankas kas penerima uang fisik.
   - **Potong Uang Muka (DP)**: Otomatis memotong akun DP pelanggan tanpa transaksi bank.
   - **Settlement Non-Kas / Titipan**: Untuk pelunasan barter atau kliring penampung; kotak pilihan COA otomatis menyaring akun kliring dan titipan neraca yang sah (akun pendapatan/modal diblokir otomatis).
6. Simpan & Posting → kwitansi siap dicetak/preview.

**C. Uang muka (DP):** buka **Uang Muka Pelanggan** → pilih customer + nominal + No. Ref. Transfer → simpan → saat faktur nanti terbit, DP dipakai otomatis sebagai potongan.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Pelanggan bayar sebelum faktur terbit | Catat **Uang Muka (DP)** dulu, bukan pelunasan |
| Pelanggan membayar lunas sekaligus | Pilih faktur lalu klik **⚡ Bayar Lunas 100%** |
| Pelanggan mencicil pembayaran | Isi nominal cicilan yang diterima nyata; pantau proyeksi sisa piutang di layar |
| Pelanggan membayar uang tunai ke kasir | Pilih metode **Kas Tunai** dan tentukan brankas penerima |
| Pelunasan via barter / titipan non-kas | Gunakan metode **Settlement Non-Kas** lalu pilih akun penampung sah |
| Satu transfer melunasi banyak faktur | Satu pembayaran, alokasikan ke semua faktur |
| Faktur salah | Void via daftar faktur — sistem batal-berantai dengan jejak (`tests/test_sales_invoice_void_cascade.py`) |
| Butuh kuitansi resmi penjualan | Klik tombol Cetak/Preview kwitansi resmi di tabel daftar penerimaan |
| Piutang macet | Pantau kolom **Sisa Piutang** + laporan Kartu Piutang (REP-05) |

---
*Selesai Bagian 4 Pembelian & Penjualan (bab 14–16). Berikutnya otomatis: Bagian 6 Master Data + Bagian 7 Persediaan (OPS/INV/AST).*


