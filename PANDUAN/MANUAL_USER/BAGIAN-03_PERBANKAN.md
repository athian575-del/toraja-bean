# MANUAL BOOK PENGGUNA — BAGIAN 3: PERBANKAN & KAS (BNK)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Mencakup bab 7–13 Outline User Manual. Sumber: `banking/routes/bank_api_router.py` (20 EP), `routes/bank_account_api.py` (6 EP), `routes/petty_cash_api.py` (15 EP), halaman `BankAccountsPage/BankImportPage/BankStatementsPage/BankReconciliationPage/KasKecilPage/KasMasukPage/KasKeluarPage.jsx`.*

---

## BAB 7 — MASTER REKENING BANK (BNK-01)

### 1. Lokasi Modul
* **Kode Modul**: `BNK-01` | Halaman: `BankAccountsPage.jsx` | API: 6 endpoint
* Kolom tabel: **Kode, Bank, No. Rekening, Atas Nama, COA Terkait** 📷

### 2. Prinsip Dasar
Rekening bank yang terdaftar di sini menjadi "dompet resmi" — setiap mutasi bank
dan rekonsiliasi selalu merujuk rekening ini, dan setiap rekening WAJIB terhubung
ke satu akun COA (opsi **buat sekaligus dengan COA** tersedia).

> [!IMPORTANT]
> - Menghapus rekening hanya menonaktifkannya (riwayat mutasi tetap utuh). Rekening nonaktif bisa diaktifkan kembali.
> - **Prasyarat Go-Live**: Seluruh rekening bank fisik yang aktif digunakan wajib
>   didaftarkan sebelum transaksi harian dimulai, ditautkan ke akun COA Bank masing-masing
>   (wajib akun bertipe `Leaf`), dan saldo riil awal per tanggal cut-off wajib
>   dicocokkan dengan Saldo Awal (FIN-04).

### 3. Langkah Kerja 📷
1. Buka **Master Rekening Bank** → klik tambah.
2. Isi: nama bank, **No. Rekening**, **Atas Nama**, dan pilih/buat **COA Terkait**.
3. Simpan. Kode rekening otomatis berawalan `BNK-` (urut global, segmen nama).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Rekening sudah tidak dipakai | Nonaktifkan (jangan hapus-hapus) |
| Rekening ditolak duplikat | Cek daftar — no. rekening harus unik |

---

## BAB 8 — IMPORT MUTASI BANK (BNK-02)

### 1. Lokasi Modul
* **Kode Modul**: `BNK-02` | Halaman: `BankImportPage.jsx` | API: `import-csv/{rekening}`, `import-logs`, delegasi ekspor/impor
* Kolom log: **Waktu, Rekening, File, Baris Baru, Dilewati, Total Baris** 📷

### 2. Prinsip Dasar
Menu ini mengunduh mutasi dari internet banking (CSV) ke dalam sistem. Hasilnya
disebut **staging** (draft mutasi) — BELUM menjadi jurnal sampai di-Posting di BNK-03.

> [!IMPORTANT]
> Impor TIDAK otomatis membuat jurnal. Periksa dulu di BNK-03, baru Posting.
> Baris yang pernah terimpor akan **dilewati** (anti ganda) — lihat kolom "Dilewati".

### 3. Langkah Kerja 📷
1. Buka **Import Mutasi Bank** → pilih **Rekening** tujuan → unggah file CSV.
2. Sistem menampilkan ringkasan: baris baru vs yang dilewati (duplikat).
3. Setiap baris mutasi diberi nomor `BSL-YYMM-###` otomatis.
4. Riwayat semua impor terekam di log impor (audit).

### 4. Logika di Balik Layar (tanpa kode)
* Deteksi ganda: baris yang sama (rekening+tanggal+nominal+referensi) tidak diimpor dua kali.
* Ada jalur *delegate* ekspor/impor untuk perangkat sync offline cabang.

---

## BAB 9 — REVIEW STAGING & POSTING (BNK-03)

### 1. Lokasi Modul
* **Kode Modul**: `BNK-03` | Halaman: `BankStatementsPage.jsx` (judul: **Mutasi Bank**) 📷
* Kolom: **Tanggal/Referensi (dgn kode BSL), Keterangan bank, Mutasi (+masuk/−keluar), Status**

### 2. Prinsip Dasar
Ini meja review: putuskan setiap baris mutasi bank → Posting (jadikan jurnal resmi),
pecah (split) bila satu baris berisi beberapa transaksi, atau tarik kembali (recall).

> [!IMPORTANT]
> Status **"Tertaut ke jurnal"** berarti baris sudah menjadi transaksi pembukuan —
> tidak bisa diedit lagi, hanya bisa di-recall oleh yang berwenang.

### 3. Langkah Kerja 📷
1. Buka **Review Staging & Posting** → filter baris "Menunggu rekonsiliasi".
2. Periksa keterangan bank vs bukti fisik Anda.
3. (Bila perlu) **Split**: pecah satu baris jadi beberapa bagian nominal.
4. Klik **Posting** → sistem membuat jurnal otomatis (debit/kredit ke COA rekening & lawannya).
5. Salah posting? **Recall** → kembali ke staging.
6. Cetak **Laporan Mutasi Bank per Rekening** dari modal cetak bila perlu.

---

## BAB 10 — REKONSILIASI BANK (BNK-07)

### 1. Lokasi Modul
* **Kode Modul**: `BNK-07` | Halaman: `BankReconciliationPage.jsx` 📷
* API: daftar rekonsiliasi, finalize, cetak, dan pencocokan baris (`unreconciled` → `candidates` → `match`)

### 2. Prinsip Dasar
Rekonsiliasi = mencocokkan buku Anda vs rekening koran bank sampai nol selisih.
Sistem membantu mencari kandidat pasangan otomatis.

> [!IMPORTANT]
> Rekonsiliasi yang sudah **Finalize** mengunci periode pengecekannya. Ini juga
> prasyarat tutup buku: mutasi bank yang belum direkonsiliasi akan MEMBLOKIR
> penguncian periode (kecuali ada Exception resmi — lihat Bab 21).

### 3. Langkah Kerja 📷
1. Buka **Rekonsiliasi Bank** → sistem menampilkan baris yang belum cocok (`unreconciled`).
2. Untuk tiap baris, sistem menawarkan **kandidat** jurnal/mutasi yang cocok.
3. Cocokkan (**match**) → atau tandai sebagai beda (biaya admin bank, bunga, dsb.).
4. Jika semua sudah cocok dan saldo sesuai koran → **Finalize** (nomor `BRC-YYMM-####`).
5. Cetak pratinjau rekonsiliasi sebagai lampiran dokumentasi.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Ada mutasi di koran tapi tidak di sistem | Impor dulu (BNK-02), jangan buat jurnal manual asal |
| Ada selisih kecil permanen (adm. bank) | Cocokkan sebagai beda — sistem men-jurnal biaya bank |
| Periode tidak bisa tutup buku | Selesaikan rekonsiliasi atau ajukan Exception |

---

## BAB 11 — KAS MASUK (BNK-04) & KAS KELUAR (BNK-05)

### 1. Lokasi Modul
* **Kode**: `BNK-04` (Kas Masuk), `BNK-05` (Kas Keluar) | Halaman: `KasMasukPage.jsx`, `KasKeluarPage.jsx` 📷
* Kolom tabel (sama di keduanya): **Tanggal, No Dokumen, Keterangan, Total Debit, Total Kredit**

### 2. Prinsip Dasar
Mencatat penerimaan/pengeluaran uang tunai langsung (bukan lewat bank).
Nomor dokumen otomatis: **`KM-YYMM-###`** (kas masuk), **`KK-YYMM-###`** (kas keluar).

> [!IMPORTANT]
> Sama seperti jurnal: total Debit harus = total Kredit. Bukti cetak tersedia
> (Kuitansi Penerimaan / Bukti Pengeluaran) lewat menu Riwayat (FIN-03).

### 3. Langkah Kerja 📷
1. Buka **Kas Masuk** / **Kas Keluar** → tambah dokumen baru.
2. Isi tanggal + keterangan + baris akun COA (penerima dari mana / dipakai untuk apa).
3. Pastikan balance → simpan → nomor `KM-…`/`KK-…` terbit otomatis.
4. Butuh bukti cetak? Buka **Riwayat & Audit Trail (FIN-03)** → cari nomor dokumen → pratinjau cetak.

---

## BAB 12 — KAS KECIL (BNK-06)

### 1. Lokasi Modul
* **Kode Modul**: `BNK-06` | Halaman: `KasKecilPage.jsx` 📷
* API: 15 endpoint — voucher pendanaan, slip pengeluaran, pertanggungjawaban, konversi kasbon, refund global
* Kolom utama: **Nama Pemegang, Total Pencairan, Total Terpakai, Saldo Mengambang**

### 2. Prinsip Dasar
Kas kecil = uang imprest: diberikan ke pemegang (karyawan/tukang), dipakai, lalu
**dipertanggungjawabkan** dengan bukti. Sistem memantau "saldo mengambang"
(uang yang masih di tangan pemegang).

> [!IMPORTANT]
> - **Dual control (terverifikasi test suite)**: **pembuat dokumen (maker) tidak
>   bisa mencairkan sendiri** — pencairan (disburse) harus oleh pihak lain (checker),
>   dan identitas pelaku posting terekam. (`tests/test_petty_cash_dual_control.py`)
> - Dana ke kas kecil dikeluarkan lewat **Voucher Pendanaan** (bukan langsung tunai).
> - Kas kecil yang tidak dipakai dikembalikan lewat **Refund** atau **dikonversi jadi kasbon**.

### 3. Langkah Kerja 📷
1. **Buat kas kecil**: pilih pemegang + nominal → sistem terbitkan **Voucher Pendanaan** (`KKC-…`, cetak).
2. **Cairkan** (disburse) oleh yang berwenang → dana keluar dari kas/bank.
3. Pemegang belanja → catat via **Slip Pengeluaran** (cetak per slip).
4. **Pertanggungjawaban**: kumpulkan bukti → ajukan pelaporan pemakaian.
5. Sisa dana: **Refund** (kembali ke kas) atau **Konversi Kasbon** (jadi utang kasbon resmi).
6. Pantau kolom **Saldo Mengambang** — harus nol setelah pertanggungjawaban selesai.

---

## BAB 13 — LAPORAN KAS KECIL (BNK-08)

### 1. Lokasi Modul
* **Kode Modul**: `BNK-08` | Halaman: `KasKecilLaporanPage.jsx` 📷
* Sumber data: `petty_cash_api` (ringkasan `summary`, buku besar per pemegang `entity-ledger`, ekspor per pemegang)

### 2. Prinsip Dasar
Laporan posisi kas kecil: berapa dana sudah dicairkan, terpakai, dan saldo
mengambang per pemegang — bahan kontrol mingguan/bulanan.

> [!IMPORTANT]
> Kas kecil berstatus **PENDING/OUTSTANDING akan MEMBLOKIR tutup buku periode**
> (checklist FIN-09). Laporkan dan selesaikan pertanggungjawaban sebelum akhir bulan.

### 3. Langkah Kerja 📷
1. Buka **Laporan Kas Kecil** → pilih periode/pemegang.
2. Baca kartu per pemegang: pencairan vs terpakai vs saldo mengambang.
3. Ekspor buku besar per pemegang bila perlu lampiran.

---
*Selesai Bagian 3 Perbankan & Kas (bab 7–13). Berikutnya otomatis: Bagian 4 Pembelian & Penjualan (PUR/OPS-02).*


