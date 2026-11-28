# BAB 5: MASTER KETENAGAKERJAAN (PERSONALIA KANTOR, TUKANG HARIAN, & REGU MANDOR)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Di dalam akuntansi kontraktor dan proyek, tenaga kerja terbelah menjadi dua kutub yang memiliki perlakuan hukum, pajak, dan jurnal akuntansi yang sangat berbeda:
1. **Personalia Kantor (Karyawan Bulanan Tetap / Tidak Tetap):** Menjalankan operasional manajemen perusahaan.
2. **Tenaga Kerja Lapangan (Mandor, Tukang Ahli, dan Kenek Harian):** Bekerja langsung di lokasi fisik proyek pembangunan.

---

### 1.1 Pemisahan Mutlak: Beban Operasional Kantor (G&A) vs Beban Pokok Proyek (Direct Labor)
Memahami pemisahan ini adalah syarat mutlak agar Laba Rugi proyek tidak terdistorsi:

* **Staf Kantor Pusat (Direksi, Akuntan, HRD, Admin Logistik):**
  - **Klasifikasi Akuntansi:** Beban Umum & Administrasi (*General & Administrative Expenses / G&A*).
  - **Akun Jurnal:** `5-200-01 (Beban Gaji Staf Kantor)`.
  - **Sifat:** Beban berkala (*fixed period cost*). Ada atau tidak ada proyek yang berjalan, gaji staf kantor tetap wajib dibayar dan **TIDAK BOLEH dibebankan langsung ke kontrak fisik proyek klien**.
  
* **Tukang & Mandor Lapangan (Tukang Batu, Tukang Besi, Tukang Kayu, Kenek):**
  - **Klasifikasi Akuntansi:** Beban Pokok Proyek (*Direct Labor / Cost of Goods Sold*).
  - **Akun Jurnal:** `5-100-02 (Beban Upah Tukang Lapangan)`.
  - **Sifat:** Beban langsung proyek. Upah mereka wajib dilekatkan ke kode proyek bersangkutan (misal: `PRJ-01 Proyek Thamrin`) agar biaya riil fisik bangunan dapat ditandingkan dengan omset termin proyek (*Matching Principle*).

---

### 1.2 Hirarki Ketenagakerjaan Konstruksi: Kelompok Kerja Mandor (Labor Groups)
Dalam praktiknya, kontraktor tidak mengelola puluhan pekerja lapangan satu per satu:
- Kontraktor merekrut **Mandor Lapangan** sebagai kepala regu kerja.
- Mandor memimpin sejumlah **Tukang Ahli** dan **Pembantu Tukang (Kenek)**.
- Sistem mencatat struktur ini melalui **Regu Mandor (*Labor Groups*)**:
  - Memungkinkan pelaporan absensi dan pengajuan upah secara terpusat per regu mandor.
  - Memastikan pencatatan identitas perorangan (NIK KTP dan NPWP) tetap tersimpan untuk kebutuhan pelaporan bukti potong pajak penghasilan masing-masing tukang.

---

### 1.3 Perpajakan Ketenagakerjaan: Tarif Efektif Rata-Rata (TER PPh 21) & PTKP
Sistem telah menerapkan regulasi perpajakan nasional terbaru (PP 58/2023 dan PMK 168/2023):

#### A. Status Penghasilan Tidak Kena Pajak (PTKP)
Status keluarga menentukan batas penghasilan bebas pajak:
* `TK/0` (Tidak Kawin, 0 Tanggungan): Batas PTKP Rp 54.000.000 / tahun.
* `K/0` (Kawin, 0 Tanggungan): Batas PTKP Rp 58.500.000 / tahun.
* `K/1` (Kawin, 1 Tanggungan): Batas PTKP Rp 63.000.000 / tahun.
* `K/2`, `K/3`, dst.

#### B. Mekanisme TER Bulanan vs TER Harian (Kepatuhan PMK 168/2023)
* **Karyawan Kantor Bulanan:** Dikenakan Tarif Efektif Bulanan (Kategori TER A, B, atau C berdasarkan status PTKP) atas total **Penghasilan Bruto PPh 21**. Sesuai **PMK 168/2023 Pasal 5 ayat (2)**, premi asuransi yang dibayarkan oleh pemberi kerja (BPJS Kesehatan 4%, JKK, dan JKM) diakui sebagai penghasilan bruto dan wajib diakumulasikan ke dasar pengenaan PPh 21.
* **Tukang Harian Lepas:** Dikenakan TER Harian:
  - Upah harian s.d. **Rp 450.000 / hari** $\rightarrow$ Tarif Pajak **0%** (bebas potong pajak).
  - Upah harian di atas Rp 450.000 s.d. Rp 2.500.000 / hari $\rightarrow$ Dikenakan tarif efektif harian sesuai regulasi.

#### C. Skema Pemotongan: GROSS vs NETT
* **Skema GROSS (Standar):** Pajak PPh 21 dipotong langsung dari nominal gaji/upah pekerja. Nominal yang diterima pekerja di rekening/tangan (*take-home pay*) berkurang sebesar nilai pajak.
* **Skema NETT:** Perusahaan menanggung pajak pekerja. Sistem secara otomatis memberikan tunjangan pajak sehingga nilai *take-home pay* pekerja utuh sesuai kesepakatan awal.

---

### 1.4 Jaminan Sosial Tenaga Kerja (BPJS Kesehatan & Ketenagakerjaan)
Pekerjaan konstruksi memiliki risiko keselamatan kerja tinggi:
* **BPJS Ketenagakerjaan:**
  - **JKK (Jaminan Kecelakaan Kerja):** Ditentukan berdasarkan tingkat risiko lingkungan kerja (Kontraktor konstruksi umumnya berada di Kelas Risiko 4 atau 5).
  - **JKM (Jaminan Kematian), JHT (Jaminan Hari Tua), dan JP (Jaminan Pensiun).**
* **Prinsip Jurnal BPJS & Kaitan Fiskal (PMK 168/2023):**
  - Iuran porsi perusahaan diakui sebagai **Beban Tunjangan BPJS Perusahaan**. Premi JKK, JKM, dan BPJS Kesehatan kantor menjadi penambah Bruto PPh 21 bagi karyawan.
  - Iuran porsi pekerja dipotong dari gaji dan ditampung di akun **Kewajiban / Titipan Hutang BPJS** sampai disetorkan ke kas negara. Porsi JHT dan JP karyawan menjadi pengurang bruto dalam perhitungan tahunan (Desember).

---

### 1.5 Doktrin Kasbon Pekerja: Uang Adalah Saldo Finansial Cair (PSAK 1)
Banyak kekeliruan fatal di mana staf mencatat kasbon langsung sebagai biaya saat uang diserahkan ke mandor:

> ⚠️ **Kaidah Baku Akuntansi (Financial Fungibility):**  
> **Kasbon BUKAN Biaya saat dicairkan!**  
> Kasbon adalah **Piutang Karyawan (Aset Lancar `1-140-01`)**. Saat kas keluar untuk kasbon Mandor Somad, kas perusahaan berkurang dan piutang bertambah (Aset bertukar Aset). Perusahaan belum mengeluarkan biaya apapun karena pekerjaan belum diserahkan.  
> Kasbon baru sah dipotong dan berubah menjadi biaya saat rekapitulasi daftar upah mingguan disahkan.

Sistem menganut prinsip **Financial Fungibility**: Kasbon bersifat cair (*floating pool*). Jika Mandor Somad memiliki sisa kasbon lama, sistem mengizinkan pemotongan bertahap melintasi periode penggajian berikutnya secara fleksibel tanpa mengunci dokumen secara kaku.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang bab ini dan modul penggajian berikutnya, kita menggunakan data ketenagakerjaan baku milik **PT Bangun Prima Mandiri**:

### 2.1 Staf Kantor Pusat (Employees)
| Kode Staf | Nama Staf | Jabatan & Divisi | Gaji Pokok & Tunjangan | Status PTKP | Jaminan Sosial |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`EMP-001`** | **Siti Rahma** | Akuntan / Keuangan | Pokok: Rp 7.000.000<br>Tunjangan: Rp 1.500.000 | `K/0` | BPJS Kesehatan & Ketenagakerjaan Aktif |
| **`EMP-002`** | **Budi Santoso** | Admin Proyek & Logistik | Pokok: Rp 5.000.000<br>Tunjangan: Rp 1.000.000 | `TK/0` | BPJS Kesehatan & Ketenagakerjaan Aktif |

### 2.2 Tenaga Kerja Lapangan (Workers)
| Kode Tukang | Nama Pekerja | Peran Lapangan & Keahlian | Upah Harian & Makan | Lembur / Jam | Status PTKP |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **`WRK-001`** | **Mandor Somad** | Kepala Regu Kerja / Mandor Struktur | Upah: Rp 180.000 / hari<br>Makan: Rp 30.000 / hari | — | `TK/0` |
| **`WRK-002`** | **Tukang Joko** | Tukang Senior Pembesian & Cor | Upah: Rp 140.000 / hari<br>Makan: Rp 25.000 / hari | Rp 25.000 / jam | `K/1` |
| **`WRK-003`** | **Slamet** | Pembantu Tukang / Kenek Galian | Upah: Rp 100.000 / hari<br>Makan: Rp 20.000 / hari | Rp 20.000 / jam | `TK/0` |

### 2.3 Regu Kerja Mandor (Labor Group)
| Kode Regu | Nama Regu Kerja | Mandor Penanggung Jawab | Anggota Terdaftar | Alokasi Proyek Utama |
| :--- | :--- | :--- | :--- | :--- |
| **`GRP-01`** | **Regu Struktur & Beton Somad** | **Mandor Somad (`WRK-001`)** | Tukang Joko (`WRK-002`)<br>Slamet (`WRK-003`) | `PRJ-01 Proyek Thamrin` |

---

## 3. PINTU PRASYARAT SEBELUM MENGISI MASTER KETENAGAKERJAAN (DEPENDENCY GATE)

Sebelum mendaftarkan staf, tukang, dan regu mandor ke dalam sistem, pastikan prasyarat ini terpenuhi:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Bab 1 Selesai: Identitas Perusahaan PT Bangun Prima Mandiri aktif.
[ ] 2. Bab 2 Selesai: Akun Gaji Kantor (5-200-01), Upah Lapangan (5-100-02), dan Piutang Kasbon (1-140-01) aktif di COA.
[ ] 3. Bab 3 Selesai: Proyek Ruko Bisnis Thamrin (PRJ-01) terdaftar sebagai objek alokasi kerja.
[ ] 4. Dokumen Kependudukan Fisik: Fotokopi KTP pekerja tersedia untuk pengisian NIK dan status keluarga PTKP.
```

---

## 4. PANDUAN LANGKAH OPERASIONAL HARIAN (STEP-BY-STEP WORKFLOW)

Penyusunan data ketenagakerjaan dilakukan dalam 4 tahap berurutan:

```mermaid
graph TD
    A[Langkah 1: Daftarkan Staf Kantor Tetap] --> B[Langkah 2: Daftarkan Tukang Harian Lapangan]
    B --> C[Langkah 3: Bentuk Regu Kerja Mandor]
    C --> D[Langkah 4: Masukkan Tukang ke dalam Regu Mandor]
```

---

### Langkah 1: Mendaftarkan Karyawan Kantor Tetap (Employees)

#### Studi Kasus Riil:
> *Mendaftarkan **Siti Rahma** sebagai staf Akuntan Kantor Pusat dengan gaji pokok Rp 7.000.000 dan tunjangan tetap Rp 1.500.000.*

1. Buka menu **SDM & Penggajian ▸ Master Karyawan (`PAY-10`)** (navigasi ke `/labor/employees`).
2. Klik tombol **`+ Tambah Karyawan`**.
3. Di panel formulir sebelah kanan, lengkapi data profil:
   - **Nama Lengkap:** `Siti Rahma`.
   - **Jabatan:** `Akuntan`.
   - **Divisi:** `Keuangan & Akuntansi`.
   - **No. KTP (NIK):** `3171015504920003` *(Sistem otomatis memformat tampilan dengan tanda hubung)*.
   - **No. Telepon / WhatsApp:** `0813-8899-7711`.
   - **Email Resmi:** `siti.rahma@bangunprima.co.id`.
4. Kompensasi & Perpajakan:
   - **Jenis Pegawai:** Pilih `Tetap`.
   - **Status PTKP:** Pilih `K/0 (Kawin, 0 Tanggungan)`.
   - **Skema Pemotongan Pajak:** Pilih `GROSS`.
   - **Gaji Pokok Bulanan:** Ketik `7000000` *(Rp 7.000.000)*.
   - **Tunjangan Jabatan / Standar:** Ketik `1500000` *(Rp 1.500.000)*.
5. Jaminan Sosial (BPJS):
   - **Ikut BPJS Kesehatan?:** Pilih **Ya** $\rightarrow$ Isi No. BPJS: `0001234567891`.
   - **Ikut BPJS Ketenagakerjaan?:** Pilih **Ya** $\rightarrow$ Isi No. BPJS: `18023456789`.
   - **Kelas Risiko JKK:** Pilih `Tingkat 4 (Tinggi)`.
6. Klik **`Simpan Karyawan`**.

---

### Langkah 2: Mendaftarkan Tukang Harian Lapangan (Workers)

#### Studi Kasus Riil:
> *Budi Santoso mendaftarkan **Mandor Somad** dan **Tukang Joko** sebagai tenaga kerja lapangan harian.*

1. Buka menu **SDM & Penggajian ▸ Master Tukang (`PAY-11`)** (navigasi ke `/labor/workers`).
2. Klik tombol **`+ Tambah Pekerja`**.
3. Daftarkan Mandor Somad:
   - **Nama Lengkap:** `Mandor Somad`.
   - **Keahlian Utama:** `Mandor Struktur & Pembesian`.
   - **No. KTP:** `3201021408800005`.
   - **No. Telepon:** `0852-1122-3344`.
   - **Jenis Pegawai:** Pilih `Harian`.
   - **Status PTKP:** Pilih `TK/0`.
   - **Upah Pokok Harian:** Ketik `180000` *(Rp 180.000 / hari)*.
   - **Uang Makan Harian:** Ketik `30000` *(Rp 30.000 / hari)*.
   - Klik **`Simpan Pekerja`**.
4. Daftarkan Tukang Joko:
   - Klik **`+ Tambah Pekerja`** lagi.
   - **Nama Lengkap:** `Tukang Joko`.
   - **Keahlian Utama:** `Tukang Besi Senior`.
   - **No. KTP:** `3302051203850002`.
   - **Jenis Pegawai:** `Harian` | **Status PTKP:** `K/1`.
   - **Upah Pokok Harian:** `140000` *(Rp 140.000)* | **Uang Makan:** `25000` *(Rp 25.000)* | **Upah Lembur / Jam:** `25000` *(Rp 25.000)*.
   - Klik **`Simpan Pekerja`**.

---

### Langkah 3: Membentuk Regu Kerja Mandor (Labor Groups)
Regu mandor dibentuk agar penugasan kerja di Proyek Thamrin terkoordinasi rapi.

1. Buka menu **SDM & Penggajian ▸ Grup & Mandor (`PAY-12`)** (navigasi ke `/labor/groups`).
2. Klik tombol **`+ Tambah Regu Mandor`**.
3. Lengkapi data regu:
   - **Kode Regu:** Ketik `GRP-01`.
   - **Nama Regu:** `Regu Struktur & Beton Somad`.
   - **Mandor Penanggung Jawab:** Pilih `Mandor Somad (WRK-001)`.
   - **Keterangan:** `Kelompok kerja pembesian, bekisting, dan pengecoran lantai Proyek PRJ-01`.
4. Klik **`Simpan Regu`**.

---

### Langkah 4: Menugaskan Anggota Tukang ke dalam Regu Mandor
Setelah regu dibentuk, daftarkan tukang-tukang yang bekerja di bawah mandor tersebut.

1. Pada halaman **Regu Mandor**, klik baris **Regu Struktur & Beton Somad (`GRP-01`)**.
2. Di panel sebelah kanan pada tab **Anggota Regu**, klik tombol **`+ Tambah Anggota Tukang`**.
3. Pilih pekerja:
   - Pilih `Tukang Joko (WRK-002)` $\rightarrow$ Klik **Tambahkan**.
   - Pilih `Slamet (WRK-003)` $\rightarrow$ Klik **Tambahkan**.
4. Daftar anggota kelompok langsung terbentuk. Saat mandor mengajukan absensi atau upah mingguan lapangan, seluruh anggota ini otomatis terpanggil secara terpadu.

---

## 5. PENCEGAHAN KESALAHAN & PENGAMANAN SISTEM (GUARDRAILS)

1. **Rantai Ketergantungan Logika BPJS (Auto-Clear State):**  
   Jika opsi "Ikut BPJS" diubah menjadi **Tidak**, sistem secara otomatis mengosongkan dan menyembunyikan kotak nomor BPJS untuk mencegah residu nomor kartu siluman tersimpan di database.
2. **Proteksi Integritas Kasbon Karyawan:**  
   Pekerja atau karyawan yang masih memiliki **saldo kasbon menggantung (Outstanding)** dilarang dihapus atau dinonaktifkan dari sistem. Seluruh kasbon wajib dilunasi terlebih dahulu melalui pemotongan upah atau pengembalian tunai.
3. **Pemisahan Beban Gaji Kantor vs Kontrak Proyek:**  
   Sistem secara otomatis mengunci jalur pembukuan: Gaji Siti Rahma tidak bisa ditempeli kode proyek kontraktor untuk mencegah pembengkakan biaya proyek yang salah.
4. **Proteksi Penomoran NIK & NPWP:**  
   Format isian NIK KTP (16 digit) dan NPWP diverifikasi otomatis untuk mencegah kesalahan ketik yang berakibat pada penolakan pelaporan SPT Masa PPh 21 di portal pajak pemerintah.
