# MANUAL BOOK PENGGUNA — BAGIAN 5: AKUNTANSI (FIN)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Mencakup bab 18–21 Outline User Manual. Bab 17 (FIN-02 Jurnal Umum) ada di `../02_POC_MODUL_FIN-02_JURNAL_UMUM.md`.*

---

## BAB 18 — RIWAYAT & AUDIT TRAIL (FIN-03)

### 1. Lokasi Modul & Akses Menu
* **Kode Modul**: `FIN-03` (sidebar: "Riwayat & Audit Trail", grup Akuntansi)
* **Halaman**: `RiwayatPage.jsx` — API: `routes/transactions_api.py`
📷 *[PERLU SCREENSHOT: daftar riwayat transaksi]*

### 2. Prinsip Dasar
Menu ini adalah **arsip semua dokumen transaksi** yang pernah masuk sistem —
bukan hanya jurnal manual, tetapi juga kuitansi kas masuk/keluar dan dokumen
dari modul lain. Gunakan menu ini untuk **mencari, memeriksa, dan membatalkan (Void)**.

> [!IMPORTANT]
> Pembatalan (Void) TIDAK menghapus catatan. Sistem menerbitkan dokumen pembalik
> agar jejak asli tetap terbaca — inilah yang menjaga laporan tetap sah untuk audit.

### 3. Alur Langkah Kerja 📷
1. Buka **Riwayat & Audit Trail**. Tabel menampilkan kolom: **Tanggal, No Dokumen,
   Modul, Keterangan, Debit, Kredit, Status** (Status membedakan dokumen aktif/void).
2. Gunakan kolom pencarian/filter untuk menemukan dokumen (per nomor, tanggal, atau modul).
3. Klik baris dokumen untuk melihat detail dan pratinjau cetak:
   * Dokumen kas masuk → pratinjau **Kuitansi Penerimaan Kas**.
   * Dokumen kas keluar → pratinjau **Bukti Pengeluaran Kas**.
4. Untuk membatalkan dokumen yang salah: gunakan aksi **Void**, isi alasan.
   Jurnal pembalik berawalan `REV-` akan dibuat otomatis (lihat Bab 17).

### 4. Logika di Balik Layar (tanpa kode)
* Satu pintu pencarian untuk semua modul — nomor dokumen selalu unik, jadi tidak ada duplikasi.
* Pratinjau & cetak menghasilkan dokumen resmi dengan kop cabang Anda (nama, alamat, kontak) otomatis.
* Setiap akses dan pembatalan terekam sebagai jejak audit.

### 5. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Butuh bukti cetak ulang kuitansi | Buka dokumen → pratinjau cetak (bukan input ulang!) |
| Transaksi ganda terlihat | Void dokumen yang salah, bukan hapus |
| Nomor `REV-…` muncul di daftar | Itu dokumen pembalik otomatis — jangan diutak-atik |

---

## BAB 19 — SALDO AWAL & KOREKSI (FIN-04)

### 1. Lokasi Modul & Akses Menu
* **Kode Modul**: `FIN-04` (sidebar: "Saldo Awal & Koreksi", grup Akuntansi)
* **Halaman**: `SaldoAwalPage.jsx` — API: `routes/saldo_awal_api.py`
📷 *[PERLU SCREENSHOT: tabel saldo awal + tombol kunci]*

### 2. Prinsip Dasar
Menu ini dipakai **saat go-live** untuk memindahkan posisi keuangan dari pembukuan
lama (Excel/manual) ke sistem, dan **hanya untuk periode tahun buku (format 4 digit, mis. `2026`)**.

> [!IMPORTANT]
> - Setelah Anda menekan **Kunci Saldo Awal**, data ini **tidak bisa diubah/ditambah lagi**.
> - Sistem menolak penguncian jika total Debit ≠ total Kredit — harus balance persis.

> ⚠️ **Catatan Pembaruan**: Panduan lama menyebut Saldo Awal berkode `FIN-02`.
> Kode resmi saat ini: **Jurnal Umum = FIN-02, Saldo Awal & Koreksi = FIN-04**.
> Ikuti kode pada buku ini.

### 3. Alur Langkah Kerja 📷
1. Buka **Saldo Awal & Koreksi**.
2. Isi formulir: **Tahun buku (YYYY)**, **Akun COA** (wajib akun detail), **Debit (Rp)** atau **Kredit (Rp)**.
3. Ulangi untuk setiap pos: kas, bank, piutang pelanggan, hutang vendor, ekuitas, dst.
4. Periksa kolom **Debit (Rp)** dan **Kredit (Rp)** — total keduanya harus sama.
5. Jika ada entri salah sebelum dikunci, nol-kan lewat aksi hapus baris
   (sistem mengecek dulu apakah akun itu sudah punya transaksi di tahun tersebut — *precheck*).
6. Ketika yakin sudah benar: tekan **Kunci Saldo Awal**. Selesai — laporan tahun berjalan
   akan membuka saldo dari sini.

### 4. Logika di Balik Layar (tanpa kode)
* Angka disimpan dalam satuan sen (tanpa selisih desimal).
* Satu akun + satu tahun = satu baris; mengisi ulang akun yang sama **memperbarui** angkanya, tidak menduplikasi.
* Penguncian disimpan per cabang — saldo awal pusat dan cabang bisa berbeda.
* Tombol hapus aman: sistem menghitung dulu berapa transaksi sudah menempel di akun itu dan menolak bila berisiko.

### 5. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Saldo awal sudah terkunci tapi ternyata salah | Jangan koreksi lewat sini — buat **Jurnal Umum (FIN-02)** penyesuaian |
| Penguncian ditolak "tidak seimbang" | Cari akun yang Debit/Kredit-nya masuk sebelah; selisih ditampilkan persis |
| Akun tidak muncul saat memilih | Itu akun induk — pilih akun detail di bawahnya (atau buat dulu di OPS-04) |

---

## BAB 20 — IMPORT/EXPORT (FIN-05) & STRUKTUR DATABASE (FIN-06)

### 1. Lokasi Modul & Akses Menu
* **Kode Modul**: `FIN-05` ("Import / Export"), `FIN-06` ("Struktur Database")
* **Halaman**: `ImportExportPage.jsx`, `DbStructPage.jsx`
📷 *[PERLU SCREENSHOT kedua halaman]*

### 2. Prinsip Dasar
FIN-05 = pintu masuk/keluar data massal (ekspor-impor). FIN-06 = peta isi database
anda sendiri (tabel, jumlah baris) untuk keperluan pemeriksaan — **read-only, aman**.

> [!IMPORTANT]
> Impor data massal bersifat teknis: siapkan file sesuai format template dulu,
> jangan mengarang kolom. Satu kolom salah = satu tabel berantakan.

### 3. Alur Langkah Kerja 📷
1. **Ekspor**: pilih jenis data → unduh file → periksa di spreadsheet.
2. **Impor**: unduh template → isi → unggah → periksa ringkasan validasi sistem → konfirmasi.
3. **Struktur Database (FIN-06)**: buka menu → telusuri daftar tabel untuk memastikan data masuk; tidak ada tombol edit di sini (by design).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Banyak data master lama | Impor via FIN-05 dengan template, bukan input satu-satu |
| Curiga data tidak masuk | Cek FIN-06 (struktur/jumlah) lalu cek di menu modulnya |

---

## BAB 21 — TUTUP BUKU & PERIODE (FIN-09)

### 1. Lokasi Modul & Akses Menu
* **Kode Modul**: `FIN-09` (sidebar: "Tutup Buku & Periode")
* **Halaman**: `TutupBukuPage.jsx` — API: `routes/period_routes.py`
📷 *[PERLU SCREENSHOT: daftar periode + tombol Kunci/Setujui]*

### 2. Prinsip Dasar
Tutup buku = **mengunci satu bulan pembukuan** agar tidak bisa diubah lagi. Ini
menjaga keabsahan laporan & pajak bulan tersebut.

> [!IMPORTANT]
> - Penguncian **bertahap**: bulan ini hanya bisa dikunci setelah bulan sebelumnya
>   (N-1) sudah terkunci. Tidak bisa melompat.
> - Membuka kembali (Unlock) **wajib memberi alasan** dan memerlukan hak akses
>   khusus — sistem mencatat siapa dan mengapa.

### 3. Alur Langkah Kerja 📷
1. Buka **Tutup Buku & Periode**. Daftar periode tampil dengan statusnya.
2. Sebelum mengunci, pastikan checklist sistem bersih. Sistem memeriksa **15 kondisi**
   otomatis, antara lain:
   * Trial Balance seimbang (Debit = Kredit);
   * tidak ada dokumen DRAFT: faktur pembelian, faktur penjualan, mutasi persediaan,
     stock opname, penerimaan & pengeluaran pembayaran, upah lapangan, gaji bulanan,
     gaji mingguan;
   * tidak ada transaksi Kas Kecil PENDING/OUTSTANDING;
   * tidak ada jadwal penyusutan aset yang belum diposting;
   * tidak ada mutasi bank belum rekonsiliasi (kecuali sudah ada persetujuan
     **Exception** resmi);
   * konfigurasi saldo kasbon valid.
3. Klik **Kunci periode** → konfirmasi → sistem mengajukan persetujuan.
4. Pihak berwenang klik **Setujui** (pastikan periode sebelumnya sudah terkunci).
5. Jika darurat (mis. ada koreksi wajib): **Buka Kembali** dengan mengisi alasan.

### 4. Logika di Balik Layar (tanpa kode)
* Begitu periode terkunci, SEMUA modul otomatis menolak transaksi backdate ke bulan itu
  — pengecekan dilakukan di mesin tulis jurnal sentral, bukan di tiap menu.
* Pengecualian (Exception) hanya untuk 2 jenis: **bank belum rekonsiliasi** atau
  **kasbon masih outstanding** — diajukan dengan bukti dan keputusan (setuju/tolak) tercatat.

### 5. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Ada transaksi DRAFT di bulan tsb | Posting/void dulu di modulnya, baru tutup buku |
| Bank belum rekonsiliasi tapi ingin tutup | Ajukan Exception dengan bukti, tunggu persetujuan |
| Periode tidak bisa dikunci | Pastikan periode N-1 sudah terkunci dulu |
| Sudah terkunci, perlu koreksi | Buka kembali dengan alasan jelas → koreksi → kunci lagi |

---
*Selesai Bagian 5 Akuntansi. Berikutnya: Bagian 3 Perbankan (BNK) atau Bagian 4 Pembelian (PUR).*


