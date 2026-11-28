# Standar Operasional Prosedur (SOP) Kas Kecil (Berdasarkan PSAK & ERP Modern)

Dokumen ini adalah panduan mutlak bagi pengguna dan admin dalam mengelola Kas Kecil di sistem. Sistem ini dirancang secara ketat mengikuti standar akuntansi (PSAK) dan arsitektur *Enterprise Resource Planning* (ERP) Modern.

---

## 1. Konsep Dasar Kas Kecil
Dalam sistem ERP ini, Kas Kecil **BUKANLAH** tempat untuk mencatat pembelian atau biaya. Kas Kecil yang dipegang oleh karyawan (seperti mandor atau staf operasional) secara finansial berstatus sebagai **"Kolam Piutang Karyawan" (Floating Balance)**.

**Prinsip Utama:**
- Modul Kas Kecil hanya bertugas mencatat perpindahan uang fisik (Pencairan / Kas Masuk ke tangan karyawan).
- Bukti pengeluaran (seperti nota beli bensin, paku, makan siang) **TIDAK DICATAT** secara langsung dari dalam Modul Kas Kecil.
- Pengeluaran dicatat melalui **Modul Pembelian (Purchase / Expense)**. Modul Kas Kecil secara pasif akan memotong saldonya secara otomatis (*Auto-Drain*).

---

## 2. Prosedur Pencairan (Uang Keluar ke Karyawan)
Prosedur ini dilakukan saat perusahaan memberikan sejumlah uang tunai atau transfer ke karyawan/mandor sebagai pegangan operasional.

1. Buka Modul **Kas Kecil**.
2. Klik tombol **Catat Kas Kecil**.
3. Pilih **Tipe: Pencairan Kas Keluar**.
4. Pilih **Nama Karyawan/Pekerja** yang menerima dana.
5. Masukkan **Nominal** dan **Keterangan**.
6. Simpan. Sistem akan otomatis menjurnal: `(Dr) Piutang Karyawan` pada `(Cr) Kas/Bank`.

---

## 3. Prosedur Pelaporan Penggunaan Uang (Pertanggungjawaban)
Saat karyawan membawa nota/bon pembelian, admin wajib memisahkan antara *Biaya* dan *Uang*.

1. Buka Modul **Pembelian (Purchase Invoices)**.
2. Buat dokumen pembelian baru. Masukkan daftar barang/biaya (Bensin, Paku, dll) beserta nominal dan tanggal notanya (Tanggal terjadinya biaya untuk Laporan Laba/Rugi).
3. Setelah dokumen tersimpan, lakukan **Pembayaran (Payment Out)**.
4. Pada metode pembayaran, pilih **Metode: Kas Kecil**.
5. Pilih **Nama Karyawan** yang menyerahkan nota.
6. Simpan. Sistem akan secara otomatis:
   - Melunasi tagihan di Modul Pembelian.
   - Mengirim sinyal ke Modul Kas Kecil untuk mengurangi sisa saldo gantung (*Auto-Drain*) milik karyawan tersebut.

---

## 4. Prosedur Koreksi Salah Input (VOID)
Jika admin salah menginput pencairan (misal typo nominal 1 juta menjadi 10 juta, atau salah memilih karyawan), sistem **DILARANG KERAS MENGHAPUS (DELETE)** dokumen tersebut. 

Langkah Koreksi:
1. Buka Modul **Kas Kecil**, masuk ke Daftar Dokumen.
2. Temukan dokumen pencairan yang salah input.
3. Klik tombol **VOID (Batalkan)**.
4. **Syarat Void:**
   - Void hanya bisa dilakukan jika **uang tersebut belum pernah dipakai sama sekali** untuk membayar nota pembelian.
   - Void hanya diizinkan jika dilakukan pada hari yang sama dengan tanggal transaksi.
5. Sistem akan otomatis membatalkan status pencairan dan men-*generate* **Jurnal Pembalik (Reversal)** agar saldo kembali normal tanpa menghilangkan jejak kesalahan/audit.

---

## 5. Prosedur Pengembalian Sisa Uang Fisik (REFUND)
Jika proyek selesai, atau karyawan ingin menutup laporannya tetapi masih memiliki uang sisa tunai (misal cair 1 juta, dipakai 800 ribu, sisa 200 ribu dikembalikan ke kantor).

**Penting:** Sisa 200 ribu ini **TIDAK BOLEH DIVOID**. Dokumen yang sebagian sudah terpakai haram untuk dibatalkan.

Langkah Koreksi:
1. Buka Modul **Kas Kecil**, masuk ke Daftar Dokumen.
2. Pilih dokumen pencairan yang berstatus `PARTIAL` (sebagian terpakai) atau `OUTSTANDING` yang memiliki saldo sisa.
3. Klik tombol **Kembalikan Sisa**.
4. Masukkan nominal uang yang benar-benar dikembalikan ke perusahaan secara fisik.
5. Pilih **Akun Bank/Kas Laci** tujuan tempat uang sisa itu disimpan kembali.
6. Simpan. Sistem akan memotong sisa hutang karyawan dan menambah saldo laci/bank perusahaan melalui mutasi otomatis. Status dokumen kas kecil akan berubah menjadi `LUNAS` jika saldonya habis.

---

## Rangkuman Urutan Tanggal
Dalam membaca laporan, harap dibedakan:
- **Tanggal Nota (Tanggal Pengakuan Biaya):** Kapan nota dicetak oleh toko. Digunakan murni sebagai referensi pengakuan Laba/Rugi.
- **Tanggal Sistem (Tanggal Pertanggungjawaban):** Kapan admin menginput dan melunasi dokumen tersebut di sistem. Di Buku Kas Kecil (*Sub-Ledger*), semua urutan transaksi diurutkan secara absolut menggunakan **Tanggal Sistem** agar *running balance* (kalkulasi saldo dari atas ke bawah) akurat dan mudah direkonsiliasi tanpa data "menyelip" ke masa lalu.
