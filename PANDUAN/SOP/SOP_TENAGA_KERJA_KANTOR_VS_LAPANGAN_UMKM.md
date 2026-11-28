# Panduan Praktis: Pengaturan Akun & Pembayaran Gaji Karyawan Kantor vs. Upah Tukang Harian vs. Borongan Proyek
### Solusi Lengkap Pemetaan COA, Alur Upah Lapangan, serta Aturan BPJS, Pajak PPh 21 & Kasbon (Sektor UMKM)

> **Panduan ini menjawab pertanyaan:**
> - *Mengapa akun tenaga kerja terlihat banyak / terpisah di menu Pengaturan?*
> - *Kapan memakai akun Gaji Kantor (Kepala 6), Upah Tukang Harian (Kepala 5), dan Borongan Mandor (Kepala 5)?*
> - *Bagaimana perlakuan BPJS dan Pajak PPh 21 untuk pekerja harian lepas/non-formal?*
> - *Bagaimana alur pencatatan kasbon tukang dan pencairan upah mingguan lapangan?*
> - *Bagaimana membedakan Uang Makan Harian (kehadiran) vs. Tunjangan/Uang Saku Insidental Lapangan?*

---

## 1. Inti Masalah: Mengapa Akun Tenaga Kerja Terlihat Dobel?

Di menu **Pengaturan ▸ Akuntansi & Pajak**, Anda melihat akun gaji/upah dan BPJS muncul di dua kelompok berbeda. Ini **bukan duplikasi atau kesalahan sistem**, melainkan pemisahan wajib menurut standar **Akuntansi Biaya (Cost Accounting)** serta standar **PSAK & SAK EMKM**:
1. **Biaya Operasional Kantor (OPEX — Kepala 6):** Biaya rutin untuk menggaji staf kantor/manajemen yang nilainya tetap, ada maupun tidak ada proyek.
2. **Harga Pokok Proyek (HPP / Biaya Langsung — Kepala 5):** Biaya tenaga kerja fisik (tukang/borongan) yang langsung mengerjakan pesanan proyek klien.

---

## 2. Perlakuan Pekerja Proyek Lepas / Non-Formal di Sektor UMKM

Banyak pelaku UMKM khawatir karena tukang atau kuli bangunan bekerja secara lepas, tidak memiliki kontrak kerja formal, dan sering berganti-ganti orang.

Berikut prinsip kepatuhan akuntansi dan pajaknya:

### A. Prinsip *Substance over Form* (Substansi Mengungguli Bentuk)
Dalam PSAK & SAK EMKM, status hubungan kerja formal atau non-formal **tidak mengubah hakikat pembebanan**:
- Karena fisik pekerjaan mereka langsung membangun/mengerjakan pesanan klien, maka seluruh upah yang dibayarkan **wajib masuk ke Pos HPP Proyek (Kepala 5)**, bukan beban kantor (Kepala 6).
- **Dampak jika salah catat:** Jika upah tukang dimasukkan ke beban kantor, laporan laba rugi proyek akan terlihat "untung besar secara semu", sementara operasional kantor terlihat membengkak/rugi besar.

### B. Urusan BPJS: Perusahaan Formal vs. UMKM / Pekerja Mengurus Sendiri

Terdapat dua skenario umum dalam dunia usaha terkait BPJS:

| Skenario | Skema BPJS | Pengaturan di Master Pekerja | Perlakuan di Sistem & Jurnal |
| :--- | :--- | :--- | :--- |
| **Skenario 1: UMKM / Pekerja Mandiri**<br>*(Tukang mengurus & membayar BPJS sendiri)* | **Bukan Penerima Upah (BPU)** / BPJS Mandiri.<br>Pekerja membayar premi dari dompet pribadi. | Opsi `Ikut BPJS` diisi **TIDAK / Non-Aktif (0)**. | • Perusahaan membayar upah penuh 100% tanpa potongan.<br>• Sistem **TIDAK MEMBUAT JURNAL BPJS** sama sekali.<br>• Akun BPJS di menu Pengaturan tetap terpasang, namun berstatus **idle (saldo Rp 0 / tidak bermutasi)**. |
| **Skenario 2: Perusahaan Formal (PT)**<br>*(Perusahaan mendaftarkan pekerja & memotong upah)* | **Penerima Upah (PU)** / Kolektif Perusahaan.<br>Perusahaan menanggung porsi pemberi kerja dan memotong porsi pekerja. | Opsi `Ikut BPJS` diisi **YA / Aktif (1)**. | • Sistem otomatis menghitung potongan pekerja & tanggungan perusahaan.<br>• Sistem mencatat: `(D) Beban BPJS` dan `(K) Hutang BPJS`.<br>• Saat tagihan BPJS dibayar via Bank, sistem mencatat pelunasan Hutang BPJS. |
| **Skenario 3: Proyek Tender / Konstruksi**<br>*(Asuransi Jasa Konstruksi / Jakon)* | **BPJS Ketenagakerjaan Jasa Konstruksi**.<br>Premi dibayarkan per-paket kontrak proyek. | Didaftarkan per-kontrak proyek. | • Premi dibayarkan langsung sebagai **Beban BPJS Lapangan HPP (`5-5000-19`)**.<br>• Mengurangi laba kotor proyek bersangkutan secara otomatis. |

> [!TIP]
> **Kesimpulan:** Jika bisnis Anda adalah UMKM di mana tukang mengurus BPJS secara mandiri, Anda **TIDAK PERLU MENGHAPUS ATAU MENGUBAH AKUN BPJS DI SETTING**. Cukup pastikan data Master Pekerja diatur `Ikut BPJS = Tidak`. Sistem otomatis membebaskan Anda dari segala perhitungan dan jurnal BPJS.

### C. Urusan Pajak Penghasilan (PPh 21 Harian Lepas)
- Berdasarkan regulasi perpajakan (**PMK 168/2023** mengenai Pegawai Tidak Tetap / Upah Harian):
  - Upah harian yang dibayarkan hingga batas tertentu (umumnya sampai dengan **Rp 450.000 per hari**, dan total sebulan belum melebihi ambang batas PTKP bulanan) **tidak dikenakan potongan PPh 21 (PPh 21 = Rp 0)**.
  - Mayoritas tukang harian UMKM berada di bawah ambang batas ini, sehingga tukang menerima upah bersih tanpa potongan pajak.

### D. Bukti Transaksi Sah Menurut Akuntansi
Anda tidak memerlukan slip gaji korporat yang rumit. Dokumen sah untuk pembukuan UMKM adalah:
1. **Rekap Absensi Lapangan:** Catatan kehadiran tukang per hari/minggu.
2. **Kuitansi / Tanda Terima Pembayaran Upah:** Bukti tanda tangan/paraf tukang atau mandor saat menerima uang.

---

## 3. Matriks Perbandingan Tiga Kategori Tenaga Kerja

| Parameter | 1. Karyawan Kantor | 2. Tukang Harian Proyek | 3. Mandor / Borongan Proyek |
| :--- | :--- | :--- | :--- |
| **Status Hubungan** | Karyawan Tetap / Kontrak Bulanan | Pekerja Harian Lepas (Pemberian Upah Mingguan) | Perorangan / Subkontraktor Jasa Borongan |
| **Contoh Posisi** | Admin, HRD, Keuangan, Estimator, Direksi | Tukang batu, tukang cat, tukang kayu, kenek | Mandor pasang atap, borongan plafon, subkon besi |
| **Dasar Perhitungan** | Gaji bulanan + tunjangan jabatan/makan | Hari kehadiran $\times$ tarif harian + lembur | Kesepakatan borongan volume kerja ($m^2$, unit, atau termin progres) |
| **Klasifikasi Akuntansi** | **Beban Operasional Kantor (OPEX)** | **Beban Tenaga Kerja Langsung (HPP Proyek)** | **Beban Subkontraktor / Borongan (HPP Proyek)** |
| **Akun Beban (L/R)** | `6-6200-10` Beban Gaji Karyawan | `5-5000-11` Beban Upah Tukang Harian | `5-5000-18` Beban Upah Borongan Proyek |
| **Akun Kewajiban** | `2-2400-10` Hutang Gaji Karyawan | `2-2400-16` Hutang Upah Pekerja Lapangan | `2-2400-16` Hutang Upah Pekerja Lapangan |
| **Modul yang Dipakai** | **Penggajian Bulanan (`PAY-01`)** | **Upah Lapangan (`PAY-03`)** | **Upah Lapangan (`PAY-03`)** |

---

## 4. Peta Pengaturan Akun (Settings Key) di Aplikasi

Sistem membaca pemetaan akun secara otomatis dari menu **Pengaturan ▸ Akuntansi & Pajak**:

```
[ MODUL PENGGAJIAN KANTOR ]
├── Beban Gaji Kantor        : akun_gaji                 -> 6-6200-10 (Beban Gaji & Upah Karyawan)
├── Hutang Gaji Kantor       : akun_hutang_gaji_employee -> 2-2400-10 (Hutang Gaji Karyawan)
├── Beban BPJS Kantor        : akun_beban_bpjs_xxx       -> 6-6200-12 s/d 16 (Beban Operasional)
└── Hutang BPJS Kantor       : akun_hutang_bpjs_xxx      -> 2-2400-11 s/d 15 (Kewajiban Jangka Pendek)

[ MODUL UPAH LAPANGAN PROYEK ]
├── Upah Harian Lapangan     : akun_tk_langsung          -> 5-5000-11 (Beban Pokok Tenaga Kerja Proyek)
├── Upah Borongan Lapangan   : akun_tk_borongan          -> 5-5000-18 (Beban Pokok Borongan Proyek)
├── Hutang Upah Lapangan     : akun_hutang_upah_tk       -> 2-2400-16 (Hutang Upah Pekerja Lapangan)
├── Beban BPJS Lapangan (HPP): akun_beban_bpjs_tk        -> 5-5000-19 (Beban Pokok BPJS TK Proyek)
└── Hutang BPJS Lapangan     : akun_hutang_bpjs_tk       -> 2-2400-17 (Hutang BPJS TK Pekerja Lapangan)

[ PENAMPUNG PINJAMAN BERSAMA ]
└── Piutang Kasbon Pekerja   : akun_kasbon_tk            -> 1-1250-10 (Piutang Kasbon Karyawan & Tukang)
```

> [!NOTE]
> **Mengapa Piutang Kasbon Menggunakan Akun yang Sama (`1-1250-10`)?**  
> Kasbon adalah aset (uang muka pinjaman). Sistem CoffeecoGL melacak saldo kasbon per-individu melalui **Subledger (Nama Pekerja)**. Sehingga akuntansi tidak perlu memecah nomor akun kasbon menjadi berpuluh-puluh akun.

---

## 5. Alur Kerja Operasional Lapangan (Step-by-Step)

### Skenario 1: Pembayaran Upah Tukang Harian (Mingguan)
*Contoh: Mandor menyerahkan rekap 4 tukang untuk proyek "Renovasi Kafe Sudirman" periode Senin–Sabtu.*

1. **Buka Menu:** `Upah & Tenaga Kerja ▸ Upah Lapangan` (`PAY-03`).
2. **Klik Tombol:** `+ Buat Rekap Upah`.
3. **Isi Data Header:**
   - **Tanggal:** Tanggal pembayaran / rekap (misal: Sabtu sore).
   - **Cost Center / Proyek:** Pilih proyek bersangkutan (contoh: `PRJ-SDRMN`).
   - **Tipe Upah:** Pilih `HARIAN`.
   - **Periode:** Tanggal Mulai s/d Tanggal Selesai (rentang 1 minggu).
4. **Isi Daftar Tukang (Lines):**
   - Centang checklist (`✓`) pada tukang yang bekerja minggu ini.
   - Masukkan jumlah hari kerja (misal: 6 hari) dan uang makan/lembur jika ada.
   - Jika tukang memiliki kasbon minggu lalu yang harus dipotong, masukkan nominalnya di kolom **Potongan Kasbon**.
   - Kolom BPJS: Biarkan Rp 0 jika tidak ada kepesertaan asuransi proyek.
5. **Klik Simpan (Posting):**
   - **Jurnal Otomatis yang Terbentuk:**
     - `(D) 5-5000-11` Beban Upah Tukang Harian: Sebesar total upah kotor.
     - `(K) 1-1250-10` Piutang Kasbon: Sebesar potongan kasbon (mengurangi saldo pinjaman tukang).
     - `(K) 2-2400-16` Hutang Upah Pekerja Lapangan: Sebesar uang bersih yang harus dibayar (*Take Home Pay*).

---

### Skenario 2: Pembayaran Upah Borongan (Termin / Progres Mandor)
*Contoh: Mandor borongan menyelesaikan pekerjaan pasang granit lantai 1 (Termin 50%) senilai Rp 15.000.000.*

1. **Buka Menu:** `Upah & Tenaga Kerja ▸ Upah Lapangan` (`PAY-03`).
2. **Klik Tombol:** `+ Buat Rekap Upah`.
3. **Isi Data Header:**
   - **Cost Center / Proyek:** Pilih proyek tujuan.
   - **Tipe Upah:** Pilih `BORONGAN`.
4. **Isi Rincian:**
   - Pilih nama Mandor/Pekerja Borongan.
   - Masukkan nominal borongan yang disetujui (Rp 15.000.000).
   - Masukkan potongan kasbon mandor jika ada.
5. **Klik Simpan (Posting):**
   - **Jurnal Otomatis yang Terbentuk:**
     - `(D) 5-5000-18` Beban Upah Borongan Proyek: Rp 15.000.000
     - `(K) 2-2400-16` Hutang Upah Pekerja Lapangan: Rp 15.000.000 (atau sisa bersih setelah kasbon).

---

### Skenario 3: Pencairan Uang Upah (Pembagian Amplop Tunai / Transfer Bank)

Setelah rekap upah di-posting, statusnya tercatat sebagai kewajiban di akun `2-2400-16` (Hutang Upah Pekerja Lapangan). Ketika uang kasir diserahkan atau ditransfer:

1. **Pencairan lewat Kas Operasional / Kasir:**
   - Saat amplop uang tunai diserahkan ke tukang:
     - `(D) 2-2400-16` Hutang Upah Pekerja Lapangan: Mengurangi hutang.
     - `(K) 1-1000-10` Kas Operasional / Kasir: Uang fisik keluar dari laci.
2. **Hasil Akhir di Buku Besar:**
   - Saldo akun Hutang Upah kembali menjadi **Rp 0** (Lunas).
   - Biaya proyek sudah tercatat rapi di Kepala 5 (`5-5000-11` atau `5-5000-18`).
   - Saldo uang kas berkurang sesuai realita fisik.

---

## 6. Tanya-Jawab Praktis (FAQ)

### Q1: Bagaimana jika ada tukang yang minggu ini pulang kampung / libur?
> **Jawab:** Di halaman Upah Lapangan, Anda tidak perlu menghapus nama tukang tersebut dari database. Cukup **hilangkan centang (`✓`)** pada baris tukang tersebut. Baris akan otomatis redup dan tidak akan dicatat ke database maupun jurnal transaksi minggu tersebut.

### Q2: Tukang minta kasbon hari Rabu, gajian hari Sabtu. Bagaimana mencatatnya?
> **Jawab:** 
> 1. Pada hari Rabu saat uang kasbon diberikan: Catat pengeluaran kas dengan lawan akun `1-1250-10` (Piutang Kasbon) atas nama tukang tersebut.
> 2. Pada hari Sabtu saat rekap upah: Masukkan angka kasbon tersebut di kolom **Potongan Kasbon**. Sistem akan otomatis memotong upah tukang dan memulihkan saldo kasbon menjadi lunas.

### Q3: Apakah saya harus membuat akun COA baru untuk setiap proyek?
> **Jawab:** **TIDAK PERLU.** Akun COA tetap satu (`5-5000-11` untuk Upah Harian). Yang membedakan antar-proyek adalah **Cost Center** yang Anda pilih pada dokumen. Laporan Laba Rugi proyek akan otomatis memisahkan rincian per proyek tanpa mengotori bagan akun (COA).

### Q4: Bagaimana jika ada uang makan tambahan, uang saku lembur, atau uang rokok/ngopi lapangan?
> **Jawab:** 
> Gunakan kolom **Tunjangan Lain-Lain** (`uang_lain`).
> Jangan memaksakan memasukkan uang insidental tersebut ke kolom **Uang Makan Harian**.
> *Uang Makan Harian* hanya untuk jatah makan tetap yang dikalikan dengan hari kehadiran fisik. Uang tambahan di luar itu sifatnya insidental dan bebas digunakan pekerja (makan, minum, rokok). Dengan memasukkannya ke Tunjangan Lain-Lain, uang kas tetap keluar tercatat secara sah, dan standar tarif harian pekerja tidak rusak.

---

## 7. SOP Tata Kelola: Uang Makan Reguler vs. Tambahan Insidental Lapangan

Prinsip dasar sistem CoffeecoGL dalam menangani biaya lapangan adalah:
> **"Menjaga uang keluar tetap keluar secara sah dan tercatat di pembukuan, tanpa merusak fakta dan parameter dasar hubungan kerja."**

Jika manajemen atau perusahaan di lapangan memiliki kebijakan internal yang berbeda, hal tersebut tidak menjadi masalah. Namun, berikut adalah panduan tata kelola (*best practice*) yang disarankan agar pembukuan tetap tertib dan bebas distorsi:

### A. Uang Makan Harian (Bersifat Tetap & Melekat Kehadiran)
* **Karakteristik:** Merupakan bagian dari struktur kesepakatan kerja harian.
* **Perhitungan:** Otomatis dikalikan dengan presensi kehadiran fisik (`Hari Kerja × Tarif Makan`).
* **Penggunaan:** Hanya diisi jika pekerja memang memiliki hak uang makan reguler per hari hadir. Jika pekerja tidak hadir, hak tidak timbul.

### B. Tambahan Insidental Lapangan (Uang Saku, Lembur Mendadak, Uang Rokok/Kopi)
* **Karakteristik:** Bersifat tidak tetap, situasional, dan berbasis diskresi mandor/manajemen proyek di lapangan (misalnya kompensasi kerja lembur sampai malam, medan proyek yang berat, atau uang saku tugas khusus).
* **Kolom Input:** Masukkan ke kolom **Tunjangan Lain-Lain** (`uang_lain`) atau **Uang Transport** (`uang_transport`).
* **Prinsip Bebas Penggunaan:** Perusahaan memberikan uang tersebut secara lepas (*lumpsum*). Mau dipakai makan, minum, atau rokok adalah hak pekerja. Perusahaan tidak perlu meminta nota pembuktian menu makanan atau memaksakan uang tersebut masuk ke rumus kehadiran harian.
* **Keuntungan Akuntansi:** Uang kas tetap keluar dan diakui sebagai Beban HPP Proyek bersangkutan, hak pajak PPh 21 tetap terpenuhi secara bruto, dan tidak merusak baseline tarif upah harian pekerja di master data.

