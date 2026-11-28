# BAB 8: SIKLUS PENGGAJIAN, UPAH LAPANGAN, & KASBON (HIRE-TO-PAY / H2P)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Di dalam industri kontraktor konstruksi, pengelolaan ketenagakerjaan (*Hire-to-Pay / H2P*) memiliki kompleksitas yang jauh lebih tinggi daripada kantor korporat biasa:
* **Staf Kantor:** Menerima gaji bulanan tetap melalui transfer bank dengan perhitungan pajak penghasilan teratur.
* **Tukang & Mandor Lapangan:** Mengandalkan upah harian berbasis kehadiran fisik di lapangan, uang lembur pengecoran malam, uang makan harian, dan kebiasaan **mengajukan kasbon di tengah minggu** sebelum hari gajian tiba.

Jika pembukuan tenaga kerja tidak tertib:
- Kasbon mandor lupa dipotong saat hari gajian tiba, mengakibatkan kebocoran kas perusahaan.
- Pajak PPh 21 TER salah hitung, menimbulkan risiko denda pemeriksaan pajak.
- Biaya upah tukang bercampur dengan biaya kantor, menyebabkan estimasi keuntungan proyek menjadi fiktif.

---

### 1.1 Siklus 3-Tahap Akuntansi Penggajian (Accrual Payroll Lifecycle)
Sistem ini mematuhi standar akuntansi akrual murni melalui 3 tahapan yang terpisah secara tegas:

```mermaid
graph TD
    A[Tahap 1: Pencairan Kasbon / Uang Muka] --> B[Tahap 2: Pengakuan Beban & Hutang Upah Mingguan]
    B --> C[Tahap 3: Penyelesaian Pembayaran / Kasir Disbursal]
```

#### Tahap 1: Pencairan Kasbon Karyawan / Pekerja (Pre-Disbursement Float)
Saat Mandor Somad meminta kasbon Rp 1.000.000 pada hari Rabu untuk pegangan operasional:
* **(Debet)** `1-140-01 (Piutang Kasbon Pekerja)` $\rightarrow$ Aset piutang bertambah.
* **(Kredit)** `1-110-01 (Kas Tunai Operasional)` $\rightarrow$ Saldo uang kas fisik berkurang.
> ⚠️ **Kaidah Emas Akuntansi (PSAK 1):**  
> Kasbon **BUKAN BIAYA** saat dicairkan! Uang kas perusahaan hanya bertukar wujud menjadi tagihan piutang kepada mandor. Belum ada biaya proyek yang terjadi karena pekerjaan belum diserahkan.

#### Tahap 2: Pengakuan Beban & Hutang Upah Mingguan (Payroll Accrual)
Pada hari Sabtu sore, rekapitulasi kehadiran tukang ditutup dan disahkan:
* Nilai upah kotor hak pekerja dihitung penuh sesuai hari kerja dan lembur.
* Kasbon Rp 1.000.000 yang dipinjam hari Rabu ditarik kembali sebagai pengurang upah.
* Pajak PPh 21 TER dihitung otomatis.
* Sisa uang bersih (*Take-Home Pay*) diakui sebagai **Hutang Upah Pekerja**.
* **Jurnal Akuntansi Otomatis:**
  - **(Debet)** `5-100-02 (Beban Upah Tukang Lapangan)`: Nilai bruto upah $\rightarrow$ *Membebani Proyek PRJ-01 secara riil*.
  - **(Kredit)** `1-140-01 (Piutang Kasbon Pekerja)`: Nilai kasbon terpotong $\rightarrow$ *Saldo kasbon mandor lunas*.
  - **(Kredit)** `2-130-01 (Hutang Pajak PPh 21)`: Nilai pajak dipotong $\rightarrow$ *Titipan pajak untuk negara*.
  - **(Kredit)** `2-120-02 (Hutang Upah Pekerja)`: Nilai upah bersih yang belum dibayarkan.

#### Tahap 3: Penyelesaian Pembayaran Kas / Bank (Settlement Disbursal)
Kasir kantor menyerahkan amplop uang tunai atau mentransfer upah bersih kepada pekerja:
* **(Debet)** `2-120-02 (Hutang Upah Pekerja)` $\rightarrow$ Kewajiban upah gugur/lunas.
* **(Kredit)** `1-110-01 (Kas Tunai Operasional)` atau `1-110-02 (Bank Mandiri)` $\rightarrow$ Uang riil keluar.

---

### 1.2 Regulasi Pajak PPh 21 TER & Batas Bebas Pajak Harian
Sistem telah menanamkan mesin kalkulator otomatis sesuai PP 58/2023 dan PMK 168/2023:
* **Tukang Harian Lepas:**  
  Jika upah harian tidak melebihi **Rp 450.000 / hari**, tarif pemotongan PPh 21 adalah **0% (Bebas Pajak)**. Potongan pajak baru berlaku jika upah harian melampaui Rp 450.000 atau kumulatif sebulan melampaui batas PTKP.
* **Karyawan Kantor Bulanan (Kepatuhan PMK 168/2023):**  
  - Dikenakan Tarif Efektif Bulanan (Kategori TER A, B, atau C) berdasarkan status PTKP (`TK/0`, `K/0`, `K/1`, dst.) atas total **Penghasilan Bruto PPh 21**.
  - **Akumulasi Premi Pemberi Kerja (PMK 168/2023 Pasal 5 ayat 2):** Sesuai regulasi fiskal resmi, premi asuransi kesehatan dan kecelakaan kerja yang ditanggung/dibayarkan oleh pemberi kerja (**BPJS Kesehatan Kantor 4%**, **JKK**, dan **JKM**) diakui sebagai penghasilan bruto bagi karyawan dan **wajib diakumulasikan ke dalam Bruto PPh 21**. Iuran JHT dan JP pemberi kerja dikecualikan.
  - **Integritas Sistem Adaptif:** Jika karyawan belum/tidak diikutsertakan BPJS (`ikut_bpjs = 0`) atau perusahaan berstatus Non-Pemotong PPh 21 (misal UMKM Final PP 55/2022 di mana `status_pemotong_pph21 = '0'`), nilai premi penambah otomatis bernilai Rp 0 sehingga potongan pajak tetap Rp 0 tanpa membebani pegawai secara sepihak.
  - **Prinsip Gaji Pokok Utuh (Non-Prorated Base):** Gaji Pokok bulanan adalah hak kontraktual tetap dan tidak dipotong otomatis dengan rumus pro-rata hari kerja. Pemotongan kehadiran harian hanya berlaku pada tunjangan makan & transport harian, sedangkan sanksi alpa/mangkir pada gaji pokok dicatat secara transparan pada kolom potongan lain-lain (`pot_lain`).

---

### 1.3 Doktrin Keluwesan Finansial Kasbon (Financial Fungibility)
Menurut PSAK, uang bukanlah barang persediaan berwujud. Kasbon adalah kolam piutang finansial:
* **Auto-Drain (Spill-Over):** Jika seorang pekerja memiliki beberapa dokumen kasbon yang belum lunas, sistem secara otomatis memotong kasbon terlama terlebih dahulu.
* Jika upah minggu ini tidak mencukupi untuk melunasi seluruh kasbon, sistem memotong sebagian (*partial deduction*) dan menyisakan saldo kasbon untuk dipotong di minggu berikutnya tanpa memblokir proses gajian di lapangan.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang modul ini, kita menggunakan studi kasus terpadu milik **PT Bangun Prima Mandiri**:

### 2.1 Personil yang Terlibat
| Entitas | Identitas Baku | Peran dalam Kasus |
| :--- | :--- | :--- |
| **Pusat Biaya / Proyek** | **`PRJ-01 (Proyek Ruko Bisnis Thamrin)`** | Objek pembebanan biaya upah tukang |
| **Komponen Anggaran RAB** | **Pengecoran Kolom K1 (`ITM-01` / Upah Tukang)** | Pagu komponen RAB Bab 6 yang akan diserap |
| **Kepala Regu Kerja** | **Mandor Somad (`WRK-001`)** | Penerima kasbon & pimpinan regu kerja `GRP-01` |
| **Tukang Senior** | **Tukang Joko (`WRK-002`)** | Tukang besi/cor (Upah: Rp 140.000, Makan: Rp 25.000, Lembur: Rp 25.000/jam) |
| **Pembantu Tukang** | **Slamet (`WRK-003`)** | Kenek galian/cor (Upah: Rp 100.000, Makan: Rp 20.000, Lembur: Rp 20.000/jam) |
| **Staf Kantor Pusat** | **Siti Rahma (`EMP-001`)** | Akuntan Kantor Pusat (Gaji Pokok: Rp 7.000.000, Tunjangan: Rp 1.500.000) |
| **Sumber Dana Pembayaran** | **Kas Tunai Operasional (`1-110-01`)** | Pembayaran amplop upah tunai lapangan |
| **Sumber Dana Gaji Kantor** | **Bank Mandiri Operasional (`1-110-02`)** | Transfer payroll staf kantor bulanan |

---

## 3. PINTU PRASYARAT SEBELUM TRANSAKSI (DEPENDENCY GATE)

Sebelum mencatat kasbon atau memproses upah mingguan, pastikan prasyarat ini terpenuhi:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Bab 1 Selesai: Identitas Node Kantor Pusat aktif.
[ ] 2. Bab 2 Selesai: Akun Kas Tunai (1-110-01), Bank Mandiri (1-110-02), Piutang Kasbon (1-140-01), dan Beban Upah (5-100-02) aktif di COA.
[ ] 3. Bab 3 Selesai: Proyek Ruko Bisnis Thamrin (PRJ-01) aktif.
[ ] 4. Bab 5 Selesai: Mandor Somad, Tukang Joko, dan Kenek Slamet terdaftar di dalam Regu Kerja GRP-01.
[ ] 5. Bab 6 Selesai: Versi 1 RAB Proyek Thamrin telah berstatus "APPROVED".
[ ] 6. Surat Absensi / Presensi Fisik: Lembar rekapitulasi kehadiran mingguan bertandatangan mandor dan site manager tersedia.
```

---

## 4. PANDUAN LANGKAH OPERASIONAL HARIAN (STEP-BY-STEP WORKFLOW)

Siklus H2P terbagi menjadi 4 alur operasional:

```mermaid
graph LR
    A[Langkah 1: Pengajuan & Pencairan Kasbon] --> B[Langkah 2: Rekapitulasi & Posting Upah Lapangan]
    B --> C[Langkah 3: Pemrosesan Payroll Gaji Staf Kantor]
    C --> D[Langkah 4: Pembayaran / Pencairan Kasir]
```

---

### Langkah 1: Mencatat & Mencairkan Kasbon Pekerja (Kasbon Disbursal)

#### Studi Kasus Riil:
> *Rabu pagi, Mandor Somad mengajukan kasbon sebesar **Rp 1.000.000** untuk uang saku darurat regu kerjanya di Proyek Thamrin. Disetujui dan dicairkan tunai oleh kasir.*

1. Buka menu **SDM & Penggajian ▸ Kasbon (PAY-04)** (navigasi ke `/labor/kasbon`).
2. Klik tombol **`+ Pengajuan Kasbon Baru`**.
3. Lengkapi formulir pengajuan:
   - **Tanggal:** Masukkan tanggal hari ini.
   - **Tipe Penerima:** Pilih `Tenaga Kerja / Pekerja Lapangan`.
   - **Nama Pekerja:** Pilih `Mandor Somad (WRK-001)`.
   - **Alokasi Proyek:** Pilih `PRJ-01 (Proyek Ruko Bisnis Thamrin)`.
   - **Nominal Kasbon:** Ketik `1000000` *(Rp 1.000.000)*.
   - **Keterangan:** `Kasbon operasional regu kerja pengecoran lantai 1`.
4. Klik **`Simpan Draf`**. Status kasbon menjadi `DRAFT`.
5. Klik tombol **`Setujui & Cairkan Kasbon (Disburse)`**:
   - **Sumber Dana:** Pilih `Kas Tunai Operasional (1-110-01)`.
   - Masukkan tanggal pencairan kas $\rightarrow$ Klik **Konfirmasi Pencairan**.
6. Status kasbon berubah menjadi **`OUTSTANDING`** (Aktif menunggu pemotongan upah). Saldo kas fisik berkurang Rp 1.000.000 dan saldo piutang Mandor Somad bertambah Rp 1.000.000 di buku piutang.

---

### Langkah 2: Rekapitulasi & Pengesahan Upah Mingguan Lapangan

#### Studi Kasus Riil (Minggu Kerja 1):
> *Sabtu sore, Budi Santoso merekap absensi Regu Mandor Somad untuk periode kerja 6 hari (Senin s.d. Sabtu) di Proyek Thamrin:*
> - *Mandor Somad: 6 Hari Kerja @ Rp 180.000 + Makan Rp 30.000 = Rp 1.260.000.*
> - *Tukang Joko: 6 Hari Kerja @ Rp 140.000 + Makan Rp 25.000 + Lembur 4 Jam @ Rp 25.000 = Rp 1.090.000.*
> - *Slamet (Kenek): 6 Hari Kerja @ Rp 100.000 + Makan Rp 20.000 + Lembur 4 Jam @ Rp 20.000 = Rp 800.000.*
> - *Total Upah Kotor Regu: **Rp 3.150.000**.*
> - *Potongan Kasbon Mandor Somad: **-Rp 1.000.000**.*
> - *Sisa Upah Bersih yang Wajib Dibayarkan: **Rp 2.150.000**.*

1. Buka menu **SDM & Penggajian ▸ Upah Lapangan (PAY-01)** (navigasi ke `/labor/upah`).
2. Klik tombol **`+ Buat Dokumen Upah Baru`**.
3. Lengkapi data kepala dokumen:
   - **Tanggal Dokumen:** Masukkan tanggal hari Sabtu (akhir minggu kerja).
   - **Kelompok Kerja (Regu):** Pilih `GRP-01 (Regu Struktur & Beton Somad)`.
   - **Alokasi Proyek:** Pilih `PRJ-01 (Proyek Ruko Bisnis Thamrin)`.
   - **Periode Kerja:** Masukkan tanggal Senin s.d. Sabtu minggu ini.
4. Sistem secara otomatis memanggil seluruh anggota regu:
   - **Mandor Somad:** Ketik Hari Kerja `6`, Uang Makan otomatis terisi Rp 180.000.
   - **Tukang Joko:** Ketik Hari Kerja `6`, Lembur Jam `4`.
   - **Slamet:** Ketik Hari Kerja `6`, Lembur Jam `4`.
5. **Pemotongan Kasbon Otomatis:**
   - Pada baris Mandor Somad, sistem memunculkan indikator: *"Pekerja memiliki kasbon aktif Rp 1.000.000"*.
   - Kolom **Potongan Kasbon** otomatis terisi `Rp 1.000.000`.
6. **Perhitungan Pajak PPh 21 TER Harian:**
   - Rata-rata upah harian masing-masing pekerja masih di bawah Rp 450.000/hari, sehingga potongan PPh 21 adalah **Rp 0 (Bebas Pajak)**.
7. **Pemeriksaan Nilai Akhir:**
   - Total Bruto Upah Proyek: `Rp 3.150.000`
   - Total Potongan Kasbon: `Rp 1.000.000`
   - **Total Bersih yang Harus Dicairkan:** **`Rp 2.150.000`**.
8. Klik **`Simpan & Posting Upah Lapangan`**.
   - Dokumen berstatus **`Posted`** dan status pembayaran **`Unpaid`**.
   - Beban Proyek Thamrin (`5-100-02`) bertambah Rp 3.150.000.
   - Kasbon Mandor Somad resmi berstatus **`LUNAS`**.

---

### Langkah 3: Pemrosesan Gaji Karyawan Kantor Bulanan

#### Studi Kasus Riil:
> *Akhir bulan, Siti Rahma memproses penggajian kantor bulanan untuk dirinya sendiri (Akuntan) dan Budi Santoso (Admin Proyek).*

1. Buka menu **SDM & Penggajian ▸ Gaji Kantor (PAY-02)** (navigasi ke `/labor/gaji`).
2. Klik tombol **`+ Proses Gaji Bulanan Baru`** untuk membuka panel Setup Batch Gaji.
3. **Inisialisasi Otomatis Formulir Setup (Non-Destructive Auto-Fill):**
   - **Periode Penggajian:** Pilih periode bulan berjalan, misal `2026-01` (Januari 2026).
   - Begitu periode dipilih, sistem secara otomatis mengisi:
     * **Tanggal Pengakuan Utang (`tanggal`):** Default otomatis ke tanggal 25 (`2026-01-25`, batas cut-off payroll baku). Sedia tombol pintas 1-klik: `[Tgl 25]`, `[Akhir Bulan]`, dan `[Hari Ini]`.
     * **Keterangan Dokumen (`keterangan`):** Default otomatis ke `Gaji Bulan Januari 2026`.
     * *Guard Non-Destructive:* Jika operator sengaja mengetik keterangan atau memilih tanggal khusus, sistem tidak akan menimpa perubahan manual operator.
4. Klik **`Lanjut ke Review Gaji`**. Sistem memuat data staf dari Master Karyawan ke dalam tabel berstandar ergonomi 6 kelompok kolom:
   - **Grup 1: Identitas Staf** (`Nama Staf / Jabatan`).
   - **Grup 2: Pendapatan Tetap Bulanan** (`Gaji Pokok`, `Tunj. Jabatan`):
     * Gaji Pokok staf bulanan bersifat hak kontraktual tetap dan **tidak dipotong pro-rata oleh hari kerja**.
   - **Grup 3: Kehadiran & Tunjangan Harian** (`Hari Kerja ✎`, `Makan/Hr ✎`, `Trans/Hr ✎`):
     * Input hari kerja diletakkan tepat bersanding dengan tarif tunjangan makan & transport harian yang dikalikannya.
   - **Grup 4: Lembur & Tunjangan Lain** (`Lembur ✎`, `Tunj. Lain ✎`).
   - **Grup 5: Potongan** (`Kasbon`, `BPJS`, `PPh 21`, `Pot. Lain / Alpa ✎`):
     * Sanksi pemotongan gaji akibat ketidakhadiran/mangkir tanpa keterangan dicatat transparan di kolom `Pot. Lain / Alpa`.
     * **Perhitungan PPh 21 PMK 168/2023:** Premi asuransi pemberi kerja (BPJS Kesehatan Kantor 4%, JKK, JKM) otomatis diakumulasikan ke Bruto PPh 21 sebelum dikenakan tarif TER Bulanan.
   - **Grup 6: Take-Home Pay** (`Total THP`).
5. **Validasi Presensi Cerdas (Anti-False Alarm):**
   - Kotak `Hari Kerja = 0` hanya disorot warna oranye untuk karyawan yang memiliki tarif tunjangan harian (`tunj_makan_standar > 0` atau `tunj_transport_standar > 0`).
   - Untuk karyawan dengan skema tunjangan mingguan proyek (seperti status `BULANAN_TUNJANGAN_MINGGUAN`) atau staf tanpa tunjangan harian, input `0` hari kerja ditampilkan normal tanpa border peringatan dan tidak memicu pop-up konfirmasi posting yang mengganggu.
6. **Rincian Perhitungan Kasus:**
   - **Siti Rahma (`EMP-001`):**
     * Gaji Pokok: `Rp 7.000.000` | Tunjangan: `Rp 1.500.000` | Total Kas: `Rp 8.500.000`.
     * Premi Asuransi Pemberi Kerja (PMK 168): BPJS Kes 4% (`Rp 280.000`) + JKK/JKM (`Rp 21.000`) = `Rp 301.000`.
     * Bruto PPh 21: `Rp 8.801.000` $\rightarrow$ TER Kategori A (1,5%): `Rp 132.015`.
     * Potongan BPJS Karyawan: `Rp 255.000`.
     * **Gaji Bersih (Take-Home Pay):** **`Rp 8.112.985`**.
   - **Budi Santoso (`EMP-002`):**
     * Gaji Pokok: `Rp 5.000.000` | Tunjangan: `Rp 1.000.000` | Bruto Kas: `Rp 6.000.000`.
     * Ditambah premi asuransi pemberi kerja $\rightarrow$ Dikenakan tarif TER Kategori A.
     * **Gaji Bersih (THP):** Diterima via transfer bank.
7. Klik **`Simpan & Posting Gaji Kantor`**. Dokumen berstatus `Posted` dan `Unpaid`. Beban G&A Kantor Pusat bertambah secara akrual.

---

### Langkah 4: Pencairan dan Pembayaran Gaji / Upah (Payroll Disbursement)
Ini adalah langkah akhir di mana uang riil diserahkan ke pekerja.

1. Buka menu **SDM & Penggajian ▸ Pembayaran Payroll (PAY-13)** (navigasi ke `/payroll/payments`).
2. Layar menyajikan daftar kewajiban gaji/upah yang berstatus `Unpaid`.

#### A. Membayar Upah Lapangan Regu Mandor Somad (Tunai):
1. Pada tab **Upah Lapangan (Per Dokumen)**, pilih dokumen upah Regu Somad senilai `Rp 2.150.000`.
2. Klik tombol **`Bayar Dokumen Ini`**.
3. Masukkan rincian pencairan:
   - **Tanggal Bayar:** Masukkan tanggal hari ini.
   - **Metode Pembayaran:** Pilih `KAS TUNAI`.
   - **Sumber Dana:** Pilih `Kas Tunai Operasional (1-110-01)`.
   - **Keterangan:** `Pembayaran amplop upah mingguan Proyek Thamrin`.
4. Klik **`Konfirmasi & Posting Pembayaran`**.
   - Status dokumen upah berubah menjadi **`Paid (Lunas)`**.
   - Saldo Kas Tunai berkurang Rp 2.150.000.
   - Jurnal pengeluaran kas otomatis menutup akun `Hutang Upah Pekerja`.

#### B. Membayar Gaji Karyawan Kantor (Transfer Bank Mandiri):
1. Pada tab **Gaji Karyawan**, pilih daftar gaji staf periode Januari 2026.
2. Klik tombol **`Bayar Gaji Karyawan`**.
3. Pilih Metode: `TRANSFER BANK` $\rightarrow$ Pilih Sumber Dana: `Bank Mandiri Operasional (1-110-02)`.
4. Masukkan nomor referensi transfer m-Banking $\rightarrow$ Klik **Posting Pembayaran**.
   - Status gaji staf berubah menjadi **`Paid`**.
   - Saldo rekening Bank Mandiri berkurang dan kewajiban hutang gaji kantor resmi lunas.

---

## 5. PENCEGAHAN KESALAHAN & PENGAMANAN SISTEM (GUARDRAILS)

1. **Proteksi Integritas Kasbon (Anti-Ghost Loan):**  
   Pekerja dilarang mencairkan kasbon baru jika nominal kasbon melampaui batas kebijakan perusahaan. Saat form upah lapangan dibuka, seluruh saldo kasbon aktif langsung dipanggil otomatis untuk mencegah kasbon lupa dipotong.
2. **Kunci Pembatalan Dokumen Upah/Gaji yang Sudah Cair:**  
   Sistem mengunci tombol *Void* pada dokumen upah/gaji yang berstatus **`Paid`**. Jika terjadi kesalahan hari kerja atau lembur, kasir wajib membatalkan bukti pembayaran kas/bank terlebih dahulu di menu *Pembayaran Gaji & Upah*. Setelah statusnya kembali menjadi `Unpaid`, barulah dokumen upah dapat dibatalkan melalui Jurnal Pembalik (`REV-`).
3. **Pemisahan Jalur Alokasi Akuntansi:**  
   Sistem secara otomatis menolak pengisian alokasi proyek pada Gaji Kantor Siti Rahma (wajib akun G&A `5-200-01`), dan mewajibkan alokasi proyek pada Upah Tukang Mandor Somad (wajib akun HPP Proyek `5-100-02`).
4. **Pencegahan Take-Home Pay Negatif:**  
   Jika potongan kasbon lebih besar dari total hak upah yang diterima tukang pada minggu tersebut, sistem secara otomatis membatasi potongan kasbon maksimal sebesar upah yang diperoleh, dan menyisakan sisa kasbon untuk dipotong di minggu berikutnya (*No Negative Payout*).
5. **Larangan Pembayaran Gelondongan Lintas Periode Bulan (*Cross-Month Bundling Prohibition*):**  
   Admin payroll dan kasir **DILARANG KERAS** menimbun slip pembayaran gaji/upah dari bulan sebelumnya dan bulan berjalan untuk diposting sekaligus dalam 1 transaksi pengeluaran bank bertanggal bulan baru. Pelanggaran ini merusak pisah batas akuntansi (*cut-off violation*), menyebabkan saldo bank dan hutang upah di neraca bulan sebelumnya menjadi *overstated*, serta memicu kegagalan rekonsiliasi bank otomatis. Pembayaran wajib dipisahkan minimal per periode kalender transfer kasir.
   * **Pengamanan Sistem Berlapis (Active Dual-Layer Guardrails):**
     - **Tingkat Antarmuka (Frontend Ergonomics - `PayrollPaymentsPage.jsx`):**
       * Begitu operator memilih 1 slip atau dokumen (misal periode `2026-10`), sistem mengunci filter periode aktif dengan penanda visual **`Bulan: 2026-10`** pada bilah ringkasan.
       * Seluruh slip dan dokumen dari bulan yang berbeda (misal `2026-11`) tombolnya otomatis dimatikan (*disabled*) dan berganti label menjadi **`Beda Bulan`**.
       * Pada jendela konfirmasi pencairan (Modal), input tanggal pembayaran divalidasi ketat: jika diubah ke luar bulan slip terpilih, sistem memunculkan peringatan merah dan menonaktifkan tombol simpan.
     - **Tingkat Logika Backend (`payroll_payment_service.py`):**
       * Fungsi `create_draft` dan `post_payment` memvalidasi `target['tanggal'][:7] == body.tanggal[:7]`.
       * Jika terdeteksi penyatuan slip lintas bulan kalender, sistem menolak keras dengan respon:  
         `❌ HTTP 400 Bad Request: Pelanggaran Pisah Batas (Cut-Off): Item payroll [KODE] (periode YYYY-MM) tidak boleh dibayarkan pada tanggal YYYY-MM-DD. Pembayaran lintas bulan kalender dilarang digabung dalam satu dokumen kas/bank.`
   * **Penanganan Jeda Waktu Kasir (*Cash-Lag Handling* via Rekening Transit):**
     - Jika dokumen payroll disetujui pada akhir bulan (31 Oktober), namun pemotongan riil oleh bank baru terjadi di awal bulan baru (02 November), gunakan **Sumber Dana Kliring / Transit (`jenis = 'GIRO_CLEARING'`)** dengan akun perantara `1-110-99 (Kas/Bank Transit)`.
     - Hutang gaji terhapus tepat pada 31 Oktober, sementara akun bank fisik (`1-110-02`) baru berkurang pada 02 November saat pencairan kliring dijurnal, sehingga rekonsiliasi bank di kedua bulan tetap klop Rp 0 selisih (lihat panduan mitigasi lengkap di [BAB 10 Seksi 7.5](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md#L470-L504)).
6. **Penanganan Selisih Nominal Pembayaran Gaji vs Rekening Koran Bank (*Intra-Year Discrepancy SOP*):**  
   Jika ditemukan perbedaan nominal antara catatan pembayaran sistem dengan uang riil yang dipotong bank (misal: selisih Rp 150.000 pada gaji September yang disadari di bulan November saat periode September belum ditutup buku):
   - **Prinsip Utama:** Karena status periode September belum dikunci (*OPEN*), perbaikan intra-tahun wajib diselesaikan pada periode asal (September) agar tidak merusak neraca dan tidak menggantung saat rekonsiliasi bank.
   - **Tindakan Berdasarkan Sumber Selisih:**
     1. *Jika slip upah di sistem yang salah:* Void pembayaran September $\rightarrow$ perbaiki dokumen upah asal $\rightarrow$ posting ulang pembayaran September dengan nominal sama persis dengan bank.
     2. *Jika kasir bank salah transfer:* Kelebihan bayar diakui sebagai Kasbon/Piutang Karyawan bertanggal September (dipotong pada gaji berjalan November); sedangkan kekurangan bayar dicatat sebagai pelunasan parsial di September dan sisanya dilunasi via transfer susulan di November.
     3. *Jika biaya admin bank:* Gunakan fitur *Quick Adjustment* di Rekonsiliasi Bank langsung ke akun `6-100-09 (Beban Administrasi Bank)`.
   - Panduan visual dan alur lengkap tersedia di [BAB 10 Seksi 7.6](file:///c:/Users/athia/Documents/00CEPLOK%201/FUNDAMENTAL%20dan%20SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md#L506-L612).



7. **Proteksi Integritas Gaji Pokok & Eliminasi False-Alarm Absensi:**  
   - **Gaji Pokok Tetap Utuh:** Sistem membatasi keterkaitan input hari kerja hanya terhadap tunjangan kehadiran harian (Uang Makan & Transportasi). Gaji pokok bulanan staf kantor tidak dikalikan hari kerja, mencegah kesalahan pemotongan upah staf secara sepihak. Sanksi mangkir/alpa wajib dimasukkan transparan di kolom `Potongan Lain`.
   - **Penyaringan Kontekstual Presensi:** Sistem tidak membunyikan peringatan atau memblokir posting untuk karyawan yang tidak memiliki tunjangan harian atau berstatus tunjangan mingguan (seperti staf proyek `BULANAN_TUNJANGAN_MINGGUAN`), menghilangkan kepanikan operator terhadap alarm palsu absensi `0 hari kerja`.
8. **SOP Versi DBV-87 — Verifikasi Peringatan Gaji Mingguan Sebelum Setor PPh 21:**  
   - Jika pada layar **Rekap Pajak** muncul peringatan kuning mengenai adanya **dokumen gaji mingguan yang belum dikonsolidasi**, tunda pembuatan setoran pajak PPh 21 final dan gabungkan/verifikasi dulu penghasilan gaji mingguan tersebut agar perhitungan TER bulanan PMK 168/2023 tepat.
   - Jika di akhir tahun terjadi **Lebih Bayar PPh 21**, kelola kompensasinya ke masa pajak berikutnya di sistem DJP/Coretax sesuai informasi lebih bayar di Rekap Pajak (lihat panduan lengkap di **BAB 12 Seksi 7.5**).
