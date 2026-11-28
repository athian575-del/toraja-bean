# SOP & Panduan Kas Operasional

Panduan ini mengatur standar pencatatan pengeluaran dan penerimaan kas sehari-hari, matriks pemisahan modul ERP, pengelolaan bukti fisik (nota/bon), mekanisme anti-fraud cetak ganda, serta skenario operasional khusus.

---

## A. Manajemen Bukti Fisik (Filing System)

Sistem ERP ini mengandalkan **Sistem Referensi Silang (Cross-Referencing)** untuk pembuktian fisik agar database tetap ringan, cepat, dan mudah diaudit:

1. **Dari Sistem ke Fisik (Filing Binder):**
   Setiap kali Anda menekan tombol simpan pada transaksi Kas, sistem mengeluarkan **No Dokumen** unik (misal: `KK-2608-001`). Tuliskan nomor dokumen ini di pojok kanan atas nota fisik menggunakan pulpen. Simpan nota tersebut di dalam *Bantex/Binder* khusus (misal: "KAS KELUAR - AGUSTUS 2026") secara berurutan.
2. **Dari Fisik ke Sistem (Referensi Eksternal):**
   Jika dokumen dari luar sudah memiliki nomor seri sendiri (misal: Tagihan PLN `INV-PLN-0899` atau Berita Acara `BAST/001`), ketik nomor tersebut ke dalam kolom **Keterangan Header / No Ref Eksternal** di aplikasi (contoh: *"Bayar Listrik Kantor, ref: INV-PLN-0899"*).

---

## B. Matriks Peruntukan Modul Pengeluaran (Kapan Pakai Apa?)

ERP memisahkan pintu pencatatan transaksi kas berdasarkan dampaknya terhadap kartu pembantu (*subledger*):

| Modul ERP | Jenis Transaksi | Contoh Kasus | Dampak Subledger / Jurnal |
| :--- | :--- | :--- | :--- |
| **Kas Keluar (`KK`)** | Pengeluaran kas/bank langsung selesai seketika (*Direct / Final Expense*). | Biaya Admin Bank, Listrik/Air/Internet, Bensin, ATK langsung habis, Retribusi, Konsumsi. | Langsung memotong akun Kas/Bank dan mendebet akun Beban terkait (tanpa subledger piutang/hutang). |
| **Kas Masuk (`KM`)** | Penerimaan kas/bank langsung tuntas seketika (*Direct / Other Revenue*). | Pendapatan Bunga Bank, Jasa Giro, Setoran Modal Pemilik, Pengembalian Biaya. | Langsung menambah akun Kas/Bank dan mengkredit akun Pendapatan/Modal terkait. |
| **Modul Pembelian (*Purchase*)** | Pembelian barang, bahan baku, atau jasa vendor dengan invoice/hutang. | Beli persediaan kopi, bayar supplier kemasan, sewa alat. | Memperbarui **Kartu Hutang Vendor** dan menambah saldo stok persediaan secara otomatis. |
| **Modul Penjualan (*Sales*)** | Penjualan produk/jasa ke pelanggan. | Tagihan ke klien, invoice penjualan kafe/katering. | Memperbarui **Kartu Piutang Pelanggan** dan mengurangi stok persediaan secara otomatis. |
| **Modul Payroll** | Pembayaran gaji, upah borongan/harian, dan insentif. | Gaji bulanan kantor, upah tukang lapangan. | Menghitung PPh 21, BPJS, potong kasbon, dan memotong Hutang Gaji. |
| **Modul Kasbon** | Pinjaman uang muka / pinjaman dana oleh karyawan. | Kasbon pribadi karyawan, uang muka dinas. | Mencatat **Kartu Piutang Kasbon Karyawan** untuk dipotong di payroll atau disetor tunai. |
| **Modul Kas Kecil (*Petty Cash*)** | Dana taktis operasional kasir/mandor (*Imprest*). | Plafon kasir toko, uang pegangan mandor. | Dikelola via sistem pertanggungjawaban nota belanja & reimbursement (*Auto-Drain*). |
| **Jurnal Umum (`JU`)** | Penyesuaian akuntansi murni non-kas (*Adjusting Entries*). | Beban Penyusutan Aset Tetap, Amortisasi, Reklasifikasi akun, Koreksi saldo buku besar. | Membentuk mutasi buku besar umum tanpa melibatkan uang kas/bank riil. |

> ⚠️ **Aturan Disiplin ERP:** Dilarang mencatat Penjualan, Pembelian, atau Gaji langsung lewat Jurnal Umum (`JU`), karena kartu hutang, piutang, dan saldo stok barang tidak akan ter-update otomatis.

---

## C. Pengendalian Cetak Ganda & Anti-Fraud Pengambilan Kas (*Print Audit Trail*)

Untuk mencegah duplikasi pencairan uang fisik ke kasir (*double cash withdrawal fraud*), sistem menanamkan kontrol fisik di database:

1. **Pondasi Kolom Database:**  
   Tabel `journal_header` (`KK`), `kasbon_headers`, `petty_cash_expenses`, dan `payment_out_header` memiliki kolom fisik `print_count` dan `last_printed_at`.
2. **Aturan Watermark & Counter Otomatis:**
   * **Cetakan Pertama (`print_count = 0` → `1`):** Dokumen dicetak dengan status **"ASLI / ORIGINAL"**. Database mencatat waktu cetak pertama.
   * **Cetakan Kedua dan Seterusnya (`print_count > 1`):** Sistem secara otomatis membubuhkan watermark tegas: **`"DUPLIKAT (COPY KE-N) — Pernah dicetak pada: [Timestamp]"`**.
3. **SOP Meja Kasir:**
   * Kasir **HANYA BERHAK** mencairkan uang tunai jika disodori lembar voucher berstatus **"ASLI / ORIGINAL"**.
   * Jika ada staf menyodorkan lembar bertuliskan **"DUPLIKAT"**, kasir wajib menolak pencairan untuk mencegah klaim ganda.

---

## D. Skenario Khusus Pengeluaran & Penerimaan Operasional

### 1. Pembelian Material Langsung via Bank
*Kantor pusat langsung mentransfer uang ke Toko dari rekening bank perusahaan untuk menyuplai operasional/proyek.*
* **Cara Mencatat (Kas Keluar):**
  - **Kredit:** Bank Operasional (Misal: BCA/Mandiri)
  - **Debit:** Biaya Material / Operasional (Pilih *Cost Center* proyek terkait jika berlaku)
  - *SOP Fisik:* Nota/Faktur toko dilampirkan bersama struk transfer bank.

### 2. Dropping Dana Kasbon Mandor / Staf (Modul Kasbon vs Kas Kecil)
* **Pemberian Dana Awal:** Dicatat melalui **Modul Kasbon** (atau **Pencairan Kas Kecil**) agar tercatat sebagai piutang gantung atas nama personel bersangkutan.
* **Pertanggungjawaban Nota Belanja:** Dicatat melalui modul pengakuan biaya/pembelian untuk memotong saldo gantung (*Auto-Drain*) milik personel tersebut.

### 3. Cicilan Leasing / Hutang Bank (Pokok + Bunga)
*Pembayaran angsuran bulanan yang memuat porsi pokok dan porsi bunga.*
* **Cara Mencatat (Kas Keluar):**
  - **Kredit:** Bank Operasional (Total Uang Keluar: Misal Rp 15.000.000)
  - **Debit (Baris 1):** Hutang Leasing / Pinjaman Bank (Porsi Pokok: Rp 12.000.000)
  - **Debit (Baris 2):** Biaya Bunga Bank / Leasing (Porsi Bunga: Rp 3.000.000)

### 4. Talangan Klien / Pihak Ketiga (Reimbursement)
*Perusahaan menalangi biaya pihak luar yang akan diganti kemudian.*
* **Tahap 1: Talangan Dibayar (Kas Keluar):**
  - **Kredit:** Bank Operasional
  - **Debit:** Piutang Titipan Klien *(Bukan akun Beban Operasional, agar tidak menggelembungkan beban perusahaan).*
* **Tahap 2: Uang Talangan Diganti (Kas Masuk):**
  - **Debit:** Bank Operasional
  - **Kredit:** Piutang Titipan Klien *(Saldo piutang kembali Rp 0).*
