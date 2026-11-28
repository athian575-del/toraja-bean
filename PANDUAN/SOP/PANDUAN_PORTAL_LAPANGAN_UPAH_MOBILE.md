# PANDUAN PENGGUNAAN PORTAL LAPANGAN: LAPORAN ABSENSI & UPAH HARIAN TUKANG (VERSI HP / MOBILE)

> **Untuk:** Mandor Lapangan, Pengawas Proyek, dan Staf Site  
> **Akses Menu:** Portal Lapangan ▸ **Absensi & Upah Harian**  
> **Perangkat:** Smartphone / HP Android & iOS, Tablet, atau Laptop  

---

## 1. Mengenal Portal Upah Mobile & Filosofi Keamanan

Portal Lapangan dirancang khusus agar **Mandor di lapangan dapat melaporkan kehadiran dan upah harian tukang langsung dari layar HP**, tanpa perlu membawa buku catatan kertas atau bolak-balik ke kantor.

### Keamanan Mutlak: Dokumen Berstatus "Draf Lapangan"
Seluruh laporan yang dikirim dari HP berstatus **DRAF (Konsep Sementara)**:
- **Aman & Tidak Mengurangi Uang Kantor Langsung:** Draf laporan belum memotong kas kecil, kasbon, atau saldo rekening bank.
- **Pemeriksaan Kantor:** Draf laporan akan diperiksa dan diverifikasi terlebih dahulu oleh Staf Administrasi / Kasir Kantor sebelum pembayaran dicairkan.
- **Isolasi Mandor:** Mandor hanya dapat melihat dan mengisi anggota kelompok kerjanya sendiri.

---

## 2. Tampilan Layar & Menu Utama (Alur Kerja Lapangan)

Saat membuka menu dari browser HP Anda:

```text
┌────────────────────────────────────────────────────────┐
│  PORTAL LAPANGAN : UPAH HARIAN                         │
│  [ Input Harian ]         [ Riwayat Draf ]             │
├────────────────────────────────────────────────────────┤
│  📅 Tanggal     : [ 2026-10-10 ]                       │
│  🏗️ Proyek      : [ PRJ-001 - Renovasi Ruko Lt 2 ]    │
│  👥 Kelompok    : [ Tim Tukang Kayu - Pak Joko ]       │
│  📝 Keterangan  : [ Lembur cor dak depan ]             │
├────────────────────────────────────────────────────────┤
│  Aksi Cepat:                                           │
│  [ ✓ Hadir Semua ]           [ Kosongkan (Libur) ]     │
├────────────────────────────────────────────────────────┤
│  DAFTAR TUKANG:                                        │
│  ☑️ #1 IMAMUDIN (Mandor)       • 1 Hari • Lembur 2 Jam │
│     Kotor: Rp 210.000          Bersih: Rp 210.000      │
│     [⚙️ Rincian]                                       │
│                                                        │
│  ☐ #2 BAMBANG (Tukang)        • Libur (Rp 0)          │
│     Kotor: Rp 0                Bersih: Rp 0            │
│     [⚙️ Rincian]                                       │
├────────────────────────────────────────────────────────┤
│  RINGKASAN BAWAH LAYAR:                                │
│  Hadir: 1 Org | Lembur: 2 Jam | Total: Rp 210.000      │
│  [ 💾 KIRIM DRAF KE KANTOR ]                           │
└────────────────────────────────────────────────────────┘
```

---

## 3. Langkah Demi Langkah Pengisian Kehadiran

### Langkah 1: Atur Tanggal, Proyek, dan Catatan
1. **Tanggal:** Secara otomatis terisi hari ini. Ubah jika Anda sedang merekap hari kemarin yang tertunda.
2. **Proyek:** Pilih nama proyek tempat kelompok Anda bekerja hari ini.
3. **Keterangan:** Tuliskan catatan ringkas pekerjaan hari ini (misal: *"Pengecoran balok lantai 2"* atau *"Pasang keramik kamar mandi"*).

---

### Langkah 2: Status Tercentang Awal & Pengisian Hari Kerja

1. **Default Terbuka:**  
   Saat pertama kali membuka formulir atau memilih kelompok, **seluruh tukang otomatis tercentang (☑️)**.
2. **Kuantitas Tetap 0 (Tidak Otomatis 1 Hari):**  
   Seluruh isian kerja (`Hari Kerja`, `Lembur`, dll.) **bernilai 0** (kosong). Hanya tarif standar master kantor yang muncul.
3. **Fakta Kehadiran Ditentukan oleh Total Akhir (Substance Over Form):**  
   Meskipun tercentang, **jika kolom Hari Kerja dan Lembur bernilai 0 maka total upah = Rp 0**. Sistem secara fakta akuntansi menganggap tukang tersebut **TIDAK HADIR / LIBUR**. Tukang yang bernilai Rp 0 otomatis tidak akan ditagihkan ke draf kantor.
4. **Cara Mengisi Hari Kerja:**  
   - Cukup ketik angka kehadiran langsung pada kotak **`Hari: [ 1 ] hr`** di kartu tukang (atau ketik `0.5` jika setengah hari).
   - Nilai upah pokok, uang makan, dan total bersih langsung terkalkulasi seketika.
5. **Tombol Bantuan di Atas Daftar:**  
   - **`[✓ Centang Semua]`**: Memastikan seluruh tukang aktif tercentang tanpa mengubah nilai kerja menjadi 1 hari secara sepihak.
   - **`[Kosongkan (Libur)]`**: Melepas seluruh centang dan mengosongkan semua isian bagi tukang yang libur massal.

---

### Langkah 3: Mengisi Lembur & Tambahan Uang (Tombol `⚙️ Rincian`)

Secara default, kartu tukang menampilkan garis besar (Hari Kerja, Jam Lembur, dan Total Bersih).  
Jika ada lembur, uang transport/BBM, uang makan khusus, atau kasbon, ketuk tombol **`[⚙️ Rincian]`** pada tukang bersangkutan:

```text
┌────────────────────────────────────────────────────────┐
│  ⚙️ Rincian Komponen Upah (BAMBANG SUGIARTO)            │
│  Semua satuan dalam Rupiah                             │
│                                                        │
│  Hari Kerja (Desimal)    : [ 1.0   ] (cth: 0.5 jika 1/2 hari)
│  Tarif Upah Harian       : [ 150000 ] (Default Master) │
│  Jam Lembur              : [ 2.0   ]                   │
│  Tarif Lembur / Jam      : [ 25000  ] (Default Master) │
│  Uang Makan Harian       : [ 25000  ]                  │
│  Uang Transport / BBM    : [ 20000  ]                  │
│  Uang Lain-lain          : [ 0      ] Ket: [         ] │
│  Potongan Kasbon         : [ 50000  ] (Sisa: Rp 150.000)│
│  Potongan Lain           : [ 0      ] Ket: [         ] │
│                                                        │
│  Pokok: Rp 150.000 • Lembur: Rp 50.000 • Makan: Rp 25.000
│  Transport: Rp 20.000 • Potongan: Rp 50.000            │
│  Total Bersih: Rp 195.000                              │
└────────────────────────────────────────────────────────┘
```

#### Komponen yang Bisa Diisi:
1. **Hari Kerja (Desimal):** Bisa diisi angka pecahan (misal: `0.5` jika tukang izin pulang setengah hari).
2. **Jam Lembur:** Masukkan jumlah jam kerja tambahan (misal: `1.5` atau `2`).
3. **Tarif Harian & Tarif Lembur:** Otomatis muncul sesuai standar dari kantor. Mandor **bisa mengubah tarif ini** jika ada kesepakatan khusus harian di lapangan.
4. **Uang Transport / BBM:** Tambahan uang bensin jika tukang disuruh belanja bahan atau survei lokasi.
5. **Uang Lain & Keterangan:** Insentif khusus (misal: bonus kejar tayang malam). Wajib sertakan keterangan ringkas.
6. **Potongan Kasbon:** Jika tukang mencicil hutang kasbonnya dari upah hari ini. Kotak informasi akan menampilkan sisa saldo kasbon tukang saat ini.
7. **Potongan Lain & Keterangan:** Potongan denda atau ganti rugi (misal: memecahkan alat kerja).

---

## 4. Kasus Khusus Lapangan: Tukang Masuk Tanpa Fisik (*Substance Over Form*)

Sistem menerapkan prinsip **Kejadian Finansial Nyata**:

> [!NOTE]
> **Pertanyaan Lapangan:**  
> *"Bagaimana jika tukang tidak bekerja fisik (Hari Kerja = 0, Lembur = 0), tapi dia ditugaskan menjaga bedeng proyek semalaman atau disuruh beli material memakai motor pribadinya dan diberi uang bensin Rp 50.000?"*

**Cara Pengisian di Sistem:**
1. Biarkan **Hari Kerja = 0** dan **Lembur = 0**.
2. Buka **`[⚙️ Rincian]`**, lalu isi di kolom **Uang Transport / BBM** = `50000` (atau isi di kolom **Uang Lain**).
3. **Hasil:** Sistem secara cerdas mengenali bahwa tukang ini **berhak menerima uang Rp 50.000**. Kartu akan tetap aktif dan tersimpan ke dalam draf pengajuan kantor.

---

## 5. Fitur Pengaman Otomatis (Pencegah Kesalahan Mandor)

### 1. Filter Otomatis Tukang yang Libur (Total Rp 0)
- Jika ada tukang yang tidak masuk kerja dan total uangnya Rp 0, kartunya akan bertuliskan *"Libur / Tidak Ada Upah (Rp 0)"*.
- Saat Anda menekan tombol simpan, **tukang yang bernilai Rp 0 otomatis tidak akan dikirim ke kantor**. Anda tidak perlu repot menghapus kartu mereka.

### 2. Pencegahan Saldo Minus (Potongan Terlalu Besar)
- Sistem melarang potongan kasbon/denda melebihi jumlah uang yang diterima tukang pada hari tersebut.
- Jika total menjadi minus, sistem akan memberi peringatan merah dan menahan tombol kirim agar mandor memperbaiki nominal cicilan kasbon.

### 3. Memori Penyimpanan Cadangan Otomatis (Anti-Hilang saat Sinyal Putus)
- Setiap kali Anda mengetik di layar HP, isian disimpan secara otomatis di memori sementara browser HP Anda.
- Jika HP Anda kehabisan baterai, browser tertutup tidak sengaja, atau sinyal internet tiba-tiba hilang di tengah lapangan, **data isian Anda tidak akan hilang saat browser dibuka kembali**.
- Terdapat tombol **`[Pulihkan Default Master]`** di sudut atas jika Anda ingin membatalkan semua editan dan kembali ke kondisi bersih awal.

---

## 6. Mengirim Laporan ke Kantor & Melihat Riwayat

### Mengirim Draf
1. Periksa kotak ringkasan di bagian bawah layar HP Anda:
   - Pastikan **Jumlah Tukang Hadir**, **Total Jam Lembur**, dan **Total Uang Bersih** sudah sesuai dengan kenyataan di lapangan.
2. Ketuk tombol hijau besar: **`[ 💾 Kirim Draf ke Kantor ]`**.
3. Sistem akan memproses dan menampilkan pesan sukses:
   > *"Draf absensi/upah lapangan berhasil disimpan. Menunggu verifikasi kantor."*

---

### Melihat Riwayat Laporan Sebelumnya
1. Ketuk tab **`[ Riwayat Draf ]`** di bagian atas layar.
2. Anda akan melihat daftar laporan absensi yang telah Anda kirim beserta nomor dokumennya:
   - Dokumen berstatus **Draft** menandakan laporan sudah masuk ke komputer kantor dan sedang menunggu verifikasi kasir.
   - Ketuk kartu dokumen untuk meninjau rincian orang dan nominal yang telah dilaporkan.

---

## 7. Tanya Jawab Cepat Mandor (FAQ)

**Q: Mengapa saat saya pertama kali membuka form, kotak centang tercentang tetapi angka upah Rp 0?**  
*A: Setiap tukang defaultnya aktif tercentang, namun kolom hari kerja sengaja bernilai 0 agar sistem tidak memaksakan kehadiran 1 hari secara sepihak. Tukang baru dihitung hadir secara fakta jika mandor telah mengisikan hari kerjanya pada kotak `Hari: [ 1 ] hr`. Jika dibiarkan 0, tukang tersebut otomatis dianggap libur dan tidak dikirim ke kantor.*

**Q: Jika tarif tukang di master kantor Rp 150.000, tapi hari ini mandor menjanjikan Rp 175.000 karena kerja berat di ketinggian, apakah bisa diubah?**  
*A: Sangat bisa. Buka `[⚙️ Rincian]`, lalu ketik angka `175000` di kolom Tarif Upah Harian. Kantor akan menerima angka tersebut pada draf pengajuan.*

**Q: Tukang saya izin pulang jam 12 siang (hanya kerja setengah hari), bagaimana mengisinya?**  
*A: Buka `[⚙️ Rincian]`, lalu pada kolom `Hari Kerja (Desimal)` ganti angka `1` menjadi `0.5`. Upah pokok dan uang makan otomatis dihitung setengahnya.*

**Q: Apakah menekan tombol "Kirim Draf" berarti uang kasbon tukang langsung berkurang saat itu juga?**  
*A: Belum. Pengurangan kasbon dan pencairan kas baru terjadi setelah staf administrasi/keuangan kantor menyetujui dan memposting dokumen tersebut.*
