# MANUAL BOOK PENGGUNA — BAGIAN 8: PENGGAJIAN (PAY)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `payroll/routes/payroll_api_router.py` (53 EP, prefix `/api/payroll`), `payroll_payment_router.py` (11 EP), `pdf_api_router.py` (9 EP), halaman `UpahLapanganPage/GajiKantorPage/GajiMingguanPage/KasbonPage.jsx`, test `tests/test_kasbon_lifecycle.py`.*

> ⚠️ **Koreksi dokumen lama**: file `payroll/core/kasbon_fifo.py` sudah DI-DEPREKASI
> sejak DBV-54 — pelunasan kasbon **TIDAK memakai FIFO** (isi file kini hanya 2 baris
> komentar). Yang berlaku: **saldo kasbon bersifat gabungan (fungible)** per orang —
> dipotong dari saldo total, bukan per-dokumen tertua. (Bukti: komentar file + test
> `test_kasbon_settlement_and_fungible_balance`.)

---

## BAB 28 — UPAH LAPANGAN (PAY-01)

### 1. Lokasi Modul
* **Kode Modul**: `PAY-01` | Halaman: `UpahLapanganPage.jsx` (judul: **Upah Lapangan**) 📷
* Kolom tabel: **Tanggal, No Dokumen, Penerima Grup, Proyek, Total Bayar, Status**
* API: `upah/calculate` (hitung draft), `upah` (simpan), ubah/hapus, daftar

### 2. Prinsip Dasar
Upah lapangan dibayar **per grup tukang** (bukan per orang): pilih grup, masukkan
rekap hari kerja/hasil, sistem menghitung total bayar per anggota dan total yang
dibayarkan ke mandor. Beban otomatis menempel **proyek** (cost center) yang dipilih.

> [!IMPORTANT]
> - Nomor dokumen `UPH-YYMM-###`. Dokumen berstatus DRAFT bisa disunting; setelah
>   posting/terbayar, gunakan pembatalan resmi (jejak audit).
> - Jika pekerja punya **kasbon outstanding**, pembayaran upah/gaji yang bersangkutan
>   dapat dialokasikan untuk melunasi kasbon lewat alur pelunasan (`kasbon-lunas`,
>   nomor `LNS-…`) — potongan tercatat rapi, bukan "uang hilang".
> - **Status Entitas Non-Pemotong PPh 21 (UMKM)**: Jika di *Pengaturan ▸ Profil*, sakelar
>   pemotong PPh 21 dinonaktifkan (Usaha Perorangan), sistem otomatis mem-bypass potongan
>   PPh 21 menjadi Rp 0 sehingga tukang/pekerja menerima upah utuh tanpa hutang pajak fiktif.

### 3. Langkah Kerja 📷
1. Buka **Upah Lapangan** → mulai hitung: pilih **grup** + **proyek** + periode mingguan/harian.
2. Klik **Hitung** (calculate) → sistem menyusun draft per anggota grup.
3. Periksa draft (hari kerja, tarif, potongan) → **Simpan** → nomor `UPH-…` terbit.
4. Proses pembayaran ke mandor → status berubah terbayar; bukti cetak tersedia (PDF payroll).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Upah sudah disimpan tapi salah angka | Edit selama DRAFT; setelah final → void + buat ulang (jejak) |
| Beban upah tidak muncul di proyek | Pastikan kolom Proyek terisi saat menyimpan dokumen |
| Tukang pindah grup di tengah minggu | Masukkan di grup yang benar saat hitung; riwayat grup lama tidak berubah |

---

## BAB 29 — GAJI KANTOR (PAY-02) & GAJI MINGGUAN (PAY-03)

### 1. Lokasi Modul
* **Kode**: `PAY-02` (Gaji Kantor) — `GajiKantorPage.jsx`; `PAY-03` (Gaji Mingguan) — `GajiMingguanPage.jsx` (judul: **Gaji / Insentif Mingguan**) 📷
* Kolom gaji kantor: **Periode, No Dokumen, Tgl Pencatatan, Keterangan, Pegawai, Total THP, Status**
* Kolom gaji mingguan: **No Dokumen, Tgl Pencatatan, Jml Karyawan, Total Utang Bersih, Status**
* API: `gaji/calculate`, `gaji/draft`, `gaji-mingguan`, `gaji-mingguan/consolidatable` (konsolidasi mingguan)

### 2. Prinsip Dasar
**PAY-02** = payroll bulanan karyawan tetap (gaji pokok + tunjangan → Total THP).
**PAY-03** = gaji/insentif mingguan (mis. staf komisi & pembayaran mingguan) — bisa
menggabungkan beberapa minggu menjadi satu dokumen (konsolidasi).

> ⚠️ **Catatan Pembaruan**: Panduan lama menyebut PAY-03 = "Gaji Karyawan Tetap".
> Yang benar: **PAY-02 = Gaji Kantor, PAY-03 = Gaji Mingguan**.

> [!IMPORTANT]
> - Nomor dokumen: `GAJ-YYMM-###` (bulanan), `GJM-YYMM-###` (mingguan).
> - **Pajak PPh 21 (Pemotong vs Non-Pemotong)**:
>   * Jika entitas berstatus **Pemotong PPh 21 (PT/CV)**: Engine menghitung tarif TER PP 58/2023 & PMK 168/2023, mencatat potongan pada slip, dan membukukan kewajiban ke akun `Cr. Hutang PPh 21`.
>   * Jika entitas berstatus **Non-Pemotong PPh 21 (UMKM / Usaha Perorangan)**: Sistem mengaktifkan *Clean Zero Bypass* (potongan PPh 21 Rp 0, THP diterima utuh 100%, dan neraca bebas dari hutang pajak fiktif).
> - Dokumen DRAFT bebas disunting; final → pembatalan lewat jalur resmi.

### 3. Langkah Kerja 📷
**A. Gaji Kantor bulanan:**
1. Buka **Gaji Kantor** → **Hitung** (calculate) untuk periode bulan berjalan.
2. Sistem menyusun draft per pegawai (data dari Master Karyawan PAY-10: gaji pokok, tunjangan, bank).
3. Periksa → **Simpan** → nomor `GAJ-…`; proses pembayaran lewat alur pembayaran payroll.
4. Slip gaji per pegawai tersedia cetak (PDF payroll router).

**B. Gaji Mingguan:**
5. Buka **Gaji Mingguan** → buat dokumen mingguan; jika ada beberapa minggu menumpuk,
   gunakan daftar **consolidatable** untuk menggabungkan jadi satu dokumen.
6. Simpan → nomor `GJM-…` → proses pembayaran.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Pegawai baru/b resign di tengah bulan | Kelola di Master Karyawan dulu, lalu hitung ulang draft gaji |
| Potongan pajak belum terlihat | Tax Engine memproses pasca-posting; cek Rekap Pajak (REP-07); koreksi manual via FIN-02 bila perlu |
| 4 minggu gaji mingguan ingin jadi 1 pembayaran | Gunakan konsolidasi (`consolidatable`) |

---

## BAB 30 — KASBON (PAY-04)

### 1. Lokasi Modul
* **Kode Modul**: `PAY-04` | Halaman: `KasbonPage.jsx` (judul: **Kasbon & Pinjaman**) 📷
* Kolom: **Tanggal, No Dokumen, Peminjam (Lapangan/Kantor), Pinjaman, Sisa/Outstanding, Status**
* API: kasbon CRUD, `kasbon-lunas` (pelunasan `LNS-…`), `kasbon-lunas-reimb` (reimbursement `RMB-…`)

### 2. Prinsip Dasar
Kasbon bisa diberikan ke **karyawan kantor** maupun **tukang lapangan** (kolom
Peminjam menandai jenisnya). Saldo kasbon per orang bersifat **gabungan (fungible)**:
pelunasan memotong sisa total, tidak terikat dokumen tertua.

> [!IMPORTANT]
> - Tiga cara kasbon berkurang: (1) **potongan otomatis** saat upah/gaji dibayar,
>   (2) **pelunasan manual** (`LNS-YYMM-###`), (3) **reimbursement** (`RMB-YYMM-###`
>   — pengembalian dana yang tadinya dikeluarkan pribadi).
> - Kasbon dari KAS KECIL bisa **dikonversi jadi kasbon resmi** (lihat Bab 12).
> - Kasbon outstanding ikut diperiksa saat tutup buku (Exception `KASBON_OUTSTANDING`).

### 3. Langkah Kerja 📷
1. Buka **Kasbon** → tambah: pilih peminjam (karyawan/tukang) + nominal → simpan (nomor `KSB-…`).
2. Dana disalurkan; sisa/outstanding tampil real-time di kolom **Sisa/Outstanding**.
3. Pelunasan: otomatis (potongan upah/gaji) atau manual via **kasbon-lunas**.
4. Salah catat kasbon? Void tersedia dengan jejak (`test_kasbon_void_lifecycle`).
5. Pantau Outstanding Kasbon di laporan (REP/PAY-08).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Peminjam resign/mundur dengan kasbon jalan | Lunasi manual (LNS) atau potong penuh di upah terakhir |
| Kasbon dibuat dari kas kecil | Gunakan konversi kasbon di BNK-06 — jangan catat ganda |
| Dana kembali dari pengeluaran pribadi | Reimbursement (RMB), bukan pelunasan biasa |
| Sisa kasbon di akhir tahun | Sertakan dalam pengecualian tutup buku bila belum lunas |

---
*Selesai Bagian 8 Penggajian (bab 28–30). Berikutnya otomatis: Bagian 9 RAB + Bagian 10 Laporan (REP).*

