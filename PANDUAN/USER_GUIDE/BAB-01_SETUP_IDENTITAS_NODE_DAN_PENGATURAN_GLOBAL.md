# BAB 1: SETUP IDENTITAS NODE & PENGATURAN GLOBAL PERUSAHAAN
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN FONDASI SISTEM

Sebelum satu rupiah pun uang dicatat, atau satu sak semen pun dibeli, sistem informasi akuntansi membutuhkan **Fondasi Kelahiran** yang kokoh. 

Di dalam dunia nyata, sebuah perusahaan tidak bisa bertransaksi tanpa memiliki akte pendirian, NPWP, domisili, dan penetapan tahun buku. Demikian pula di dalam sistem ini: seluruh modul transaksi hilir (Pembelian, Penjualan, Upah, dan Pembukuan) bergantung mutlak pada profil perusahaan dan identitas node yang ditentukan di awal.

### 1.1 Konsep Node Identitas: Kantor Pusat vs Cabang Lapangan
Sistem ini menggunakan arsitektur **Node Identity** untuk membedakan peran komputer tempat aplikasi dijalankan:
- **Kantor Pusat (Head Office Node):** Berperan sebagai pemegang kebenaran tunggal (*Single Corporate Truth*). Hanya di Kantor Pusat Anda diperbolehkan membuat dan mengatur Bagan Akun (Chart of Accounts / COA), master rekening bank korporat, aturan pajak, dan kategori barang persediaan.
- **Kantor Cabang / Kantor Lapangan Proyek (Branch Node):** Berperan sebagai node operasional lokal. Cabang menggunakan bagan akun seragam dari pusat untuk mencatat nota pembelian lapangan, kas kecil, dan upah tukang, yang nantinya disinkronkan kembali ke pusat.

> *Analogi Bahasa Awam (Akte Kelahiran Komputer):*  
> Saat sistem pertama kali dijalankan dari kondisi kosong (*blank slate*), aplikasi ini seperti komputer yang baru lahir—dia belum tahu apakah dirinya bertindak sebagai "Kantor Pusat yang memegang stempel induk" atau "Pos Lapangan Cabang". Penetapan ini hanya dilakukan **sekali di awal**, dan setelah dikunci, identitas ini menjadi pagar pengaman agar cabang tidak sengaja mengacak-acak bagan akun korporat.

### 1.2 Tanggal Garis Awal Pembukuan (Cutover Date)
Menentukan tanggal resmi kapan pembukuan manual/lama dihentikan dan sistem ini mulai aktif mencatat transaksi (*Go-Live Cutover Date*).
- Seluruh harta, piutang, hutang, dan sisa modal masa lalu sebelum tanggal cutover akan dimasukkan melalui pintu **Saldo Awal**.
- Seluruh transaksi setelah tanggal cutover wajib dicatat melalui modul transaksi operasional berjalan.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang bab fondasi ini, kita menetapkan identitas korporat baku yang berlaku untuk seluruh perusahaan:

| Data Identitas | Nilai Baku Seragam | Keterangan Fungsional |
| :--- | :--- | :--- |
| **Nama Perusahaan** | **PT Bangun Prima Mandiri** | Nama resmi badan usaha kontraktor |
| **Bentuk Badan Usaha** | Perseroan Terbatas (PT) | Badan hukum swasta nasional |
| **NPWP Perusahaan** | `01.234.567.8-012.000` | Status Pengusaha Kena Pajak (PKP) |
| **Alamat Kantor Pusat** | Jl. M.H. Thamrin Kav. 12, Lantai 5, Jakarta Pusat | Alamat domisili resmi kop surat |
| **Nomor Telepon & Email** | `(021) 390-1234` / `finance@bangunprima.co.id` | Kontak resmi penagihan & invoice |
| **Peran Komputer Utama** | **Kantor Pusat (Branch ID: 10000)** | Node Induk Pemegang Kebijakan |
| **Mata Uang Utama** | **Rupiah (IDR)** | Mata uang fungsional pembukuan |
| **Tanggal Cutover Sistem** | **01 Januari 2026** | Tanggal resmi sistem mulai digunakan |
| **Administrator Penanggung Jawab** | **Budi Santoso** | Admin Sistem & Pemegang Kunci Setup |

---

## 3. PINTU PRASYARAT SEBELUM MEMULAI (DEPENDENCY GATE)

Sebelum membuka menu Setup, pastikan dokumen fisik berikut ada di meja Anda:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Keputusan Manajemen: Kepastian apakah instalasi komputer ini sebagai Kantor Pusat atau Cabang.
[ ] 2. Berkas Legalitas: Salinan NPWP Perusahaan dan Surat Pengukuhan Pengusaha Kena Pajak (SPPKP).
[ ] 3. Data Rekening Resmi: Nomor rekening bank utama yang akan dicetak di faktur penagihan klien.
[ ] 4. Keputusan Tanggal Cutover: Kesepakatan tanggal tutup buku lama untuk memulai saldo awal di sistem.
```

---

## 4. PANDUAN LANGKAH SETUP IDENTITAS PERUSAHAAN (STEP-BY-STEP WORKFLOW)

Alur penyiapan fondasi awal dilakukan dalam 3 langkah berurutan:

```mermaid
graph LR
    A[Langkah 1: Setup Node Awal] --> B[Langkah 2: Lengkapi Profil Usaha]
    B --> C[Langkah 3: Kunci Kebijakan Pembukuan]
```

---

### Langkah 1: Aktivasi Identitas Node (First-Run Node Setup)
Saat pertama kali membuka aplikasi setelah instalasi baru, sistem menampilkan wizard aktivasi node:

1. Buka browser dan akses alamat aplikasi lokal Anda.
2. Jika database masih dalam kondisi baru (*Blank Slate*), sistem otomatis mengarahkan ke layar **Aktivasi Node Baru**.
3. Pilih Jenis Node:
   - Pilih opsi **`Kantor Pusat (Head Office)`**.
4. Masukkan Kode Identitas:
   - Masukkan ID Cabang Pusat: `10000` (atau biarkan default yang disarankan sistem).
   - Masukkan Kode Singkatan: `PUSAT`.
   - Nama Node: `Kantor Pusat Jakarta`.
5. Klik tombol **`Kunci Identitas Node Ini`**.
6. Sistem akan mengunci identitas ini secara permanen ke dalam basis data. Kini aplikasi Anda sah bertindak sebagai Kantor Pusat yang berhak mengelola bagan akun dan konfigurasi master.

---

### Langkah 2: Mengisi Profil Resmi Perusahaan (Company Identity)
Data profil ini akan ditarik secara otomatis oleh sistem untuk dicetak pada kop surat Invoice Penjualan, Kwitansi Termin Proyek, Surat Jalan, dan Slip Gaji Karyawan.

1. Buka menu **Pengaturan ▸ Pengaturan Sistem** (atau navigasi ke `/settings`).
2. Masuk ke tab **Profil Perusahaan**.
3. Isi rincian perusahaan sesuai data persona baku:
   - **Nama Perusahaan:** `PT Bangun Prima Mandiri`
   - **NPWP Perusahaan:** `01.234.567.8-012.000`
   - **Alamat Kantor:** `Jl. M.H. Thamrin Kav. 12, Lantai 5, Jakarta Pusat`
   - **Nomor Telepon:** `(021) 390-1234`
   - **Email Resmi:** `finance@bangunprima.co.id`
4. Unggah Logo Perusahaan (opsional): Klik tombol *Pilih Logo* untuk menyertakan gambar logo beresolusi jelas agar kwitansi dan invoice tampak profesional.
5. Klik **`Simpan Profil Perusahaan`**.
6. Buka tab **Pengaturan Akuntansi** untuk menetapkan profil hukum dan fiskal usaha:
   - **Bentuk Entitas Operasional:** Pilih **`Badan Usaha`** (PT / CV / Yayasan / Koperasi) atau **`Usaha Perorangan`** (Orang Pribadi / UMKM Pribadi).
     - *Badan Usaha:* Tutup buku tahunan dan koreksi lintas tahun menggunakan **Akun Laba Ditahan**.
     - *Usaha Perorangan (SAK EMKM Bab 3):* Kolom **Akun Laba Ditahan** otomatis dimatikan; wajib mengisi **Akun Modal Pemilik** dan **Akun Prive Pemilik** (meski saldo Prive sepanjang tahun Rp 0), serta berhak atas fasilitas omzet UMKM bebas PPh Rp 500 Juta/tahun (PP 55/2022) bila memilih rezim `UMKM_FINAL`.
   - **Status PPN (`PKP` / `Non-PKP`) & Tanggal Pengukuhan PKP:** Mengikuti surat pengukuhan resmi (PMK 164/2023).
   - **Kalkulasi PPh 21 Payroll:** Aktifkan bila entitas berstatus Pemotong PPh 21.
   - Setelah konfigurasi fiskal sesuai, klik **`Kunci Profil Perpajakan`** agar pengaturan tersebut tidak berubah secara tidak sengaja selama tahun berjalan.

---

### Langkah 3: Menetapkan Format Penomoran Dokumen (Numbering Rules)
Sistem ini menggunakan format penomoran dokumen otomatis berstandar bulanan agar nota transaksi rapi, mudah dilacak oleh auditor, dan tidak bentrok antar cabang.

1. Pada menu **Pengaturan ▸ Pengaturan Sistem**, buka tab **Aturan Penomoran (Numbering)**.
2. Periksa format standar yang telah dikonfigurasi:
   - **Faktur Pembelian (PUR):** `[PUR]-[YYMM]-[SEQ]` $\rightarrow$ Contoh nota: `PUR-2601-001`
   - **Kwitansi Termin Proyek (KW):** `[KW]-[YYMM]-[SEQ]` $\rightarrow$ Contoh kwitansi: `KW-2601-001`
   - **Jurnal Umum (JRN):** `[JRN]-[YYMM]-[SEQ]` $\rightarrow$ Contoh jurnal: `JRN-2601-001`
   - **Bukti Kas Keluar (KK):** `[KK]-[YYMM]-[SEQ]` $\rightarrow$ Contoh kas keluar: `KK-2601-001`
   - **Bukti Kas Masuk (KM):** `[KM]-[YYMM]-[SEQ]` $\rightarrow$ Contoh kas masuk: `KM-2601-001`
3. Standar nomor ini mereset urutan nomor dari `001` di setiap pergantian bulan kalender berdasarkan tanggal transaksi nota. Biarkan pengaturan ini tetap pada konfigurasi standarnya untuk menjamin keteraturan audit.

---

## 5. PENCEGAHAN KESALAHAN & ATURAN MUTLAK (GUARDRAILS)

1. **Dilarang Mengubah Peran Kantor Pusat Menjadi Cabang Setelah Ada Transaksi:**  
   Identitas node yang sudah mengikat transaksi jurnal tidak boleh diubah sembarangan karena akan memutus integritas nomor cabang pada audit trail database.
2. **Kesesuaian NPWP dengan Faktur Pajak Elektronik:**  
   Pastikan nomor NPWP yang diinput pada profil perusahaan persis 15/16 digit sesuai kartu NPWP resmi. Sistem menggunakan nomor ini untuk memvalidasi kepatuhan pembuatan Faktur Pembelian dan Kwitansi Proyek.
3. **Penyimpanan Kunci Admin:**  
   Menu Pengaturan Sistem hanya boleh diakses oleh pemilik usaha (*Owner*) atau Administrator Akuntansi yang berwenang. Staf operasional biasa (kasir, logistik, mandor) tidak diberikan izin akses ke menu ini demi keamanan data.
