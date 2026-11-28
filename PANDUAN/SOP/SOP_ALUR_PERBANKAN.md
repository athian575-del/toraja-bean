# SOP Alur Perbankan ERP

## 1. Prinsip Pengendalian (Internal Control)

Statement bank (Rekening Koran) adalah **bukti eksternal pihak ketiga** atas pergerakan rekening. 
* Import statement bank berstatus `STAGING` dan **TIDAK menciptakan transaksi bisnis** secara otomatis di Buku Besar (*General Ledger*).
* Statement bank dilarang menjadi jalur pintas untuk memilih COA langsung, melunasi invoice sepihak, atau membentuk split jurnal liar tanpa dokumen transaksi internal berotorisasi.

---

## 2. Transaksi Bisnis (Core Business)

Seluruh penerimaan pelanggan, pembayaran pemasok, penggajian, kas kecil, kasbon, dan transaksi operasional wajib dibuat pada **modul sumber resminya** (Penjualan, Pembelian, Payroll, Kasbon, Kas Kecil). Modul tersebut menghasilkan jurnal dan memperbarui subledger terkait secara otomatis.

Setelah rekening koran diimpor:
1. Masuk ke modul **Rekonsiliasi Bank**.
2. Pasangkan mutasi `STAGING` di panel kiri dengan tepat satu baris akun bank jurnal yang sesuai di panel kanan (*Matching*).
3. Status mutasi berubah menjadi `POSTED` sebagai bukti sah bahwa jurnal internal benar-benar terealisasi pada rekening bank.

---

## 3. Transaksi Bank-Native (Biaya Admin Bank & Bunga Bank)

Transaksi yang inisiatornya berasal langsung dari pihak bank (Biaya Administrasi, Jasa Giro/Bunga Bank, Pajak Bunga) diperlakukan sebagai berikut:

### A. Alur Pencatatan & Rekonsiliasi
1. **Pencatatan Internal:** Catat transaksi melalui menu **Kas Keluar (`KK`)** untuk biaya admin/pajak bunga, atau menu **Kas Masuk (`KM`)** untuk pendapatan bunga (dapat juga menggunakan **Jurnal Umum (`JU`)**).
2. **Kriteria Pencocokan Sistem (Matching Criteria):**
   Backend rekonsiliasi mencari baris jurnal dengan **6 parameter matematis wajib**:
   * Akun COA Bank sama persis dengan rekening koran (`jl.coa_kode`).
   * Arah mutasi berlawanan secara akuntansi: Mutasi Keluar (`DB/OUT`) mencocokkan jurnal Kredit Bank; Mutasi Masuk (`CR/IN`) mencocokkan jurnal Debet Bank.
   * Nominal angka sama persis hingga satuan sen.
   * Tanggal jurnal berada dalam rentang toleransi tanggal mutasi bank (`start_date` s/d `end_date`).
   * Berada di cabang yang sama (`branch_id`) dan status jurnal aktif (`is_void = 0`).
   * Baris jurnal belum pernah diklaim oleh mutasi bank lain.
3. **Eksekusi Match:** Pilih mutasi di panel kiri Rekonsiliasi Bank → pilih kandidat jurnal di panel kanan → Klik **Match**.

### B. Kasus Kerja Mundur (Backdating / Catch-Up Data)
Saat melakukan pencatatan mundur (misal mencatat data Januari pada bulan Agustus):
* **Tanggal Dokumen Kas Keluar/Masuk WAJIB disamakan dengan tanggal mutasi e-statement** (misal `2026-01-31`).
* Jangan biarkan tanggal dokumen terisi tanggal sistem hari ini, karena jika selisih tanggal melampaui batas toleransi (default ±5 hari), sistem otomatis menolak menampilkan kandidat jurnal di layar rekonsiliasi.

---

## 4. Penanganan Jeda Waktu & Giro Bilyet (Outstanding Cheques)

Sistem membedakan antara **Biaya Instan** dengan **Instrumen Pembayaran Menggantung (Giro/Cek)**:
* **Biaya Admin Bank (Instan):** Terpotong seketika di hari yang sama pada mutasi bank, sehingga tanggal kas keluar harus persis sama dengan tanggal bank.
* **Giro Bilyet / Cek Berjangka:**
  * Saat giro diterbitkan (Januari): Dicatat dengan akun perantara `GIRO_CLEARING` / Hutang Giro (`(Dr) Beban/Hutang` vs `(Cr) Hutang Giro`). Saldo Bank riil **belum berkurang**.
  * Saat giro dicairkan oleh penerima di bank (Februari): Dicatat pencairan giro (`(Dr) Hutang Giro` vs `(Cr) Rekening Bank`). Jurnal pemotong bank ini bertanggal Februari, sehingga saat direkonsiliasi dengan e-statement Februari, **tanggalnya langsung klop**.

---

## 5. Koreksi Salah Taut (Unmatch)

Salah taut adalah kondisi di mana mutasi bank terhubung ke jurnal transaksi yang keliru:
1. Finance Control membandingkan statement dengan dokumen sumber, rekening, arah mutasi, nominal, tanggal, dan bukti pendukung.
2. Catat alasan koreksi pada jejak audit koreksi.
3. Lepaskan tautan statement–transaksi secara berotorisasi (*Unmatch*). Mutasi kembali menjadi `STAGING`; jurnal sumber tetap utuh.
4. Rekonsiliasikan kembali statement dengan transaksi yang benar.
5. Dilarang menghapus statement bank atau menggunakan void/recall jurnal sebagai pengganti unmatch.

---

## 6. Larangan Mutlak

* **DILARANG** mengklasifikasikan COA dari teks narasi mutasi atau riwayat narasi secara otomatis tanpa dokumen transaksi internal.
* **DILARANG** mengimpor spreadsheet untuk mengisi COA lawan pada staging secara bypass.
* **DILARANG** membuat jurnal apa pun langsung dari statement bank.
* **DILARANG** membatalkan/void jurnal melalui statement bank.
