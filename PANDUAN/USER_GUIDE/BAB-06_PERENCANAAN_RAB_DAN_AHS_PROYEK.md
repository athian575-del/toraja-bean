# BAB 6: PERENCANAAN ANGGARAN BIAYA (RAB 4-TINGKAT) & ANALISA HARGA SATUAN (AHS)
### Buku Panduan Pemakai Sistem ERP Terpadu (Edisi Standar Operasional)

---

## 1. PENDAHULUAN & LANDASAN AKUNTANSI (ACCOUNTING-FIRST)

Di dalam akuntansi kontraktor dan proyek, **Rencana Anggaran Biaya (RAB)** bukan sekadar coretan estimasi teknik sipil di Excel, melainkan **Kompas Finansial dan Pagu Pengendalian Biaya (*Budgetary Control Ceiling*)**.

---

### 1.1 Mengapa RAB Adalah "Nafas Hidup" Akuntansi Kontraktor?
Berbeda dengan bisnis retail/dagang di mana harga beli barang sudah pasti sejak awal:
* Pada bisnis kontraktor, **harga jual kontrak disepakati di muka** (misal: Kontrak Proyek Ruko Thamrin senilai `Rp 1.500.000.000`).
* Biaya produksi riil (semen, pasir, besi, dan upah ratusan tukang) baru akan dikeluarkan selama berbulan-bulan ke depan di tengah fluktuasi harga pasar.

> ⚠️ **Risiko Buta Finansial Tanpa RAB:**  
> Tanpa RAB yang terintegrasi ke sistem akuntansi, manajemen tidak tahu apakah proyek sedang meraup keuntungan atau sedang menuju kebangkrutan (*cost overrun*), sampai seluruh uang kas di bank habis dan proyek mangkrak.

RAB berfungsi sebagai **Pagu Anggaran Maksimum**. Setiap kali manajer logistik menerbitkan surat pesanan (PO) semen atau mandor menagih upah tukang, sistem menandingkan biaya riil tersebut dengan pagu RAB:
$$\text{Sisa Pagu Anggaran} = \text{Pagu Komponen RAB} - \text{Realisasi Belanja Riil}$$
Jika realisasi belanja mendekati atau melampaui pagu RAB, sistem membunyikan alarm peringatan kepada manajemen.

---

### 1.2 Prinsip Analisa Harga Satuan (AHS): Standar Koefisien Pekerjaan
Untuk menghasilkan angka estimasi yang ilmiah dan tahan uji, sistem menerapkan metode **Analisa Harga Satuan (AHS)** berbasis standar nasional (SNI / Kementerian PUPR).

AHS memecah **1 satuan pekerjaan jadi** ke dalam rumus koefisien pembentuknya:
> *Contoh:* Untuk menyelesaikan **1 m³ Pengecoran Beton Kolom K-250**, secara teknis dibutuhkan:
> - **Koefisien Bahan:** 8,24 sak Semen + 0,54 m³ Pasir Beton + 0,81 m³ Batu Pecah.
> - **Koefisien Upah:** 0,275 hari kerja Tukang Batu + 1,65 hari kerja Kenek + 0,083 hari kerja Mandor.
> - **Koefisien Alat:** 0,1 hari sewa Mesin Molen.

#### 💡 Manfaat Luar Biasa Integrasi AHS ke Master Barang & Tenaga Kerja:
Saat harga semen naik dari Rp 68.000 ke Rp 72.000 per sak, Anda tidak perlu menghitung ulang ribuan meter persegi bangunan dari nol!
Cukup perbarui harga di master barang, dan sistem secara otomatis menghitung ulang harga pokok seluruh item pekerjaan yang mengandung semen di seluruh proyek.

---

### 1.3 Struktur Hirarki RAB 4-Tingkat (Work Breakdown Structure / WBS)
Sistem ini menggunakan arsitektur pohon 4-tingkat yang mencerminkan tahapan kerja lapangan:

```mermaid
graph TD
    A[Level 1: Fase Proyek / Phase] --> B[Level 2: Kelompok Pekerjaan / Work Group]
    B --> C[Level 3: Item Pekerjaan / Bill of Item]
    C --> D[Level 4: Komponen Biaya / AHS Cost Elements]
```

1. **Level 1: Fase Proyek (*Phase*):**  
   Pembagian tahapan waktu konstruksi besar.  
   *(Contoh: `Fase 1: Pekerjaan Struktur`, `Fase 2: Pekerjaan Finishing`, `Fase 3: Pekerjaan Mekanikal & Elektrikal`).*
2. **Level 2: Kelompok Pekerjaan (*Work Group*):**  
   Rombongan lingkup kerja sejenis di dalam satu fase.  
   *(Contoh di bawah Struktur: `Pekerjaan Pondasi & Tanah`, `Pekerjaan Kolom & Balok`, `Pekerjaan Plat Lantai`).*
3. **Level 3: Item Pekerjaan (*Bill of Item*):**  
   Satuan pekerjaan fisik terukur yang memiliki volume dan harga satuan yang ditagihkan ke klien.  
   *(Contoh: `Pengecoran Kolom K1 (30x30 cm)` $\rightarrow$ Volume: 25 m³).*
4. **Level 4: Komponen Biaya (*Cost Element / AHS Breakdown*):**  
   Unsur belanja riil pembentuk harga yang **terkoneksi langsung** dengan master barang Bab 4 (`inv_items`) dan tenaga kerja Bab 5 (`workers`).  
   *(Contoh: Semen Tiga Roda, Besi D10, Pasir Pasang, Upah Tukang Joko, Sewa Molen).*

---

### 1.4 Siklus Hidup Versi RAB: DRAFT vs APPROVED
Anggaran bukanlah dokumen statis. Di lapangan, perubahan desain dan addendum kontrak (*Variation Order*) adalah keniscayaan:

* **Status `DRAFT`:**  
  Masa penyusunan, perhitungan volume, dan negosiasi internal oleh estimator. Pada status ini, volume, koefisien, dan harga masih bebas diubah dan diperbaiki.
* **Status `APPROVED` (Disahkan):**  
  Persetujuan resmi oleh Direktur / Pimpinan Proyek. Saat status berubah menjadi `APPROVED`:
  - Seluruh angka **DIKUNCI MUTLAK** (*Frozen Budget*). Tidak ada staf yang boleh mengubah pagu secara diam-diam.
  - Modul hilir (Pembelian Bahan dan Upah Lapangan) hanya boleh menyerap anggaran dari versi yang berstatus `APPROVED`.
* **Siklus Addendum / Revisi (Versi 2, Versi 3):**  
  Jika klien meminta penambahan lantai atau perubahan spesifikasi, sistem melarang mengedit versi lama. Pengguna wajib membuat **Versi Baru** (mewarisi Versi 1). Ini menjaga jejak audit (*Audit Trail*) agar manajemen dapat membandingkan anggaran awal tender vs anggaran addendum akhir.

---

## 2. ENTITAS PERSONA BAKU UNTUK CONTOH KASUS

Sepanjang bab ini, kita menyusun RAB baku untuk **PT Bangun Prima Mandiri**:

### 2.1 Objek Proyek & Target Anggaran
* **Proyek:** `PRJ-01 (Proyek Ruko Bisnis Thamrin)`
* **Nilai Kontrak Klien (Bruto):** `Rp 1.500.000.000` (Dari Bab 3)
* **Target Total Anggaran RAB Biaya Langsung (HPP):** **`Rp 1.150.000.000`**
* **Target Laba Kotor Proyek:** `Rp 350.000.000` *(Margin ~23,3% dari nilai kontrak)*.

### 2.2 Contoh Konstruksi Pohon 4-Tingkat (Item Uji Kasus)
| Tingkat Hirarki | Kode | Nama Lingkup / Uraian Pekerjaan | Volume & Satuan | Harga Satuan (Rp) | Subtotal (Rp) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Level 1 (Fase)** | `FASE-01` | **Pekerjaan Struktur Utama Lantai 1** | — | — | Rp 30.000.000 |
| **Level 2 (Kelompok)** | `KLP-01` | **Pekerjaan Kolom & Balok Beton** | — | — | Rp 30.000.000 |
| **Level 3 (Item)** | `ITM-01` | **Pengecoran Beton Kolom K1 (30x30 cm)** | **25 m³** | **Rp 1.200.000** | **Rp 30.000.000** |

#### Level 4 (Rincian Komponen Biaya / AHS untuk 25 m³ Kolom K1):
| Tipe | Kode Sumber | Uraian Komponen | Volume Dibutuhkan | Harga Satuan (Rp) | Total Anggaran (Rp) |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **BAHAN** | `MAT-SMN-01` | Semen Tiga Roda 50kg | 200 Sak | Rp 70.000 | Rp 14.000.000 |
| **BAHAN** | `MAT-PAS-01` | Pasir Pasang Muntilan | 15 M³ | Rp 350.000 | Rp 5.250.000 |
| **BAHAN** | `MAT-BSI-10` | Besi Beton Ulir D10 | 80 Batang | Rp 85.000 | Rp 6.800.000 |
| **JASA** | `WRK-002` | Tukang Joko (Tukang Cor & Besi) | 15 Hari Kerja | Rp 140.000 | Rp 2.100.000 |
| **JASA** | `WRK-003` | Slamet (Kenek Pembantu Cor) | 15 Hari Kerja | Rp 100.000 | Rp 1.500.000 |
| **ALAT** | `JAS-SEW-MLN` | Sewa Mesin Molen Cor Beton | 1,4 Hari | Rp 250.000 | Rp 350.000 |
| **TOTAL** | — | **Total Komponen Biaya Item ITM-01** | — | — | **Rp 30.000.000** |

---

## 3. PINTU PRASYARAT SEBELUM MENYUSUN RAB (DEPENDENCY GATE)

Sebelum Anda menyusun struktur RAB dan mengesahkannya di sistem, pastikan prasyarat ini terpenuhi:

```text
[DAFTAR PERIKSA PRASYARAT]
[ ] 1. Bab 1 Selesai: Identitas Perusahaan PT Bangun Prima Mandiri aktif.
[ ] 2. Bab 2 Selesai: Akun Beban Material (5-100-01) dan Beban Upah (5-100-02) aktif di COA.
[ ] 3. Bab 3 Selesai: Proyek Ruko Bisnis Thamrin (PRJ-01) dengan nilai kontrak Rp 1,5 M terdaftar.
[ ] 4. Bab 4 Selesai: Master barang Semen (MAT-SMN-01), Besi (MAT-BSI-10), Pasir, dan Sewa Molen sudah terdaftar.
[ ] 5. Bab 5 Selesai: Pekerja Tukang Joko (WRK-002) dan Slamet (WRK-003) sudah terdaftar dengan tarif harian resmi.
[ ] 6. Berkas Bill of Quantities (BQ) Fisik: Gambar DED dan perhitungan volume fisik bangunan tersedia.
```

---

## 4. PANDUAN LANGKAH OPERASIONAL HARIAN (STEP-BY-STEP WORKFLOW)

Penyusunan dan pengesahan RAB dilakukan dalam 5 tahap berurutan:

```mermaid
graph TD
    A[Langkah 1: Hubungkan Proyek ke Modul Estimasi RAB] --> B[Langkah 2: Buat Draf Versi 1 RAB]
    B --> C[Langkah 3: Bangun Pohon Hierarki: Fase, Kelompok, & Item]
    C --> D[Langkah 4: Rinci Komponen Biaya Bahan, Upah, & Alat]
    D --> E[Langkah 5: Evaluasi Margin Laba & Sahkan / Approve Versi RAB]
```

---

### Langkah 1: Menautkan Proyek ke Modul Estimasi RAB
Setiap RAB diikat pada Pusat Biaya Proyek (`PRJ-01`).

1. Buka menu **Konstruksi & RAB ▸ Estimasi RAB (`RAB-01`)** (navigasi ke `/rab`).
2. Klik tombol **`+ Proyek RAB Baru`**.
3. Lengkapi formulir:
   - **Kode Proyek RAB:** Ketik `RAB-PRJ01`.
   - **Nama Proyek:** `Proyek Ruko Bisnis Thamrin`.
   - **Tautkan ke Pusat Biaya (Cost Center):** Pilih `PRJ-01 (Proyek Ruko Bisnis Thamrin)`.
   - **Tipe Bangunan:** `Ruko Komersial 3 Lantai`.
   - **Jumlah Lantai:** `3`.
   - **Luas Bangunan:** `450` m².
4. Klik **`Simpan Proyek RAB`**.

---

### Langkah 2: Membuat Draf Versi 1 RAB
Setelah proyek RAB terdaftar, buka lembar kerja versi pertama.

1. Pada daftar proyek RAB, klik baris **Proyek Ruko Bisnis Thamrin (`RAB-PRJ01`)**.
2. Panel laci detail (*Drawer Detail*) akan terbuka di sebelah kanan.
3. Klik tombol **`+ Tambah Versi RAB`**.
4. Isi data versi:
   - **Label Versi:** Ketik `Versi 1: Rencana Anggaran Awal Proyek Thamrin`.
   - **Catatan / Dasar Estimasi:** `Disusun berdasarkan Gambar Arsitektur Rev-02 dan Hasil Survey Toko Semen Makmur`.
5. Klik **`Simpan Versi`**. Sistem membuat draf versi 1 dengan nomor urut `1` dan status `DRAFT`.

---

### Langkah 3: Membangun Struktur Pohon 3-Tingkat (Fase, Kelompok, & Item)
Klik nama versi 1 untuk masuk ke dalam lembar kerja editor hierarki.

1. **Membuat Level 1 (Fase):**
   - Klik **`+ Tambah Fase`**.
   - **Nama Fase:** `Pekerjaan Struktur Utama Lantai 1`.
   - Klik **Simpan**.
2. **Membuat Level 2 (Kelompok Pekerjaan):**
   - Di bawah Fase Struktur Lantai 1, klik **`+ Tambah Kelompok`**.
   - **Nama Kelompok:** `Pekerjaan Kolom & Balok Beton`.
   - Klik **Simpan**.
3. **Membuat Level 3 (Item Pekerjaan):**
   - Di bawah Kelompok Kolom & Balok, klik **`+ Tambah Item Pekerjaan`**.
   - **Uraian Pekerjaan:** `Pengecoran Beton Kolom K1 (30x30 cm)`.
   - **Satuan:** Pilih `m³`.
   - **Volume Pekerjaan:** Ketik `25`.
   - **Harga Satuan Target:** Ketik `1200000` *(Rp 1.200.000)*.
   - Klik **Simpan**. Baris item terpasang dengan total nilai `Rp 30.000.000`.

---

### Langkah 4: Merinci Komponen Biaya (Level 4: Bahan, Upah, & Alat)
Ini adalah langkah menghubungkan rencana teknik sipil dengan master logistik dan ketenagakerjaan.

1. Klik tombol **Rincian Komponen** pada baris item `Pengecoran Beton Kolom K1`.
2. **Memasukkan Komponen Bahan:**
   - Klik **`+ Tambah Komponen`**.
   - **Tipe:** Pilih `BAHAN`.
   - **Pilih dari Master Barang:** Pilih `MAT-SMN-01 (Semen Tiga Roda 50kg)`.
   - **Volume Kebutuhan:** Ketik `200` *(Sak)*.
   - **Harga Satuan:** Otomatis terisi `Rp 70.000` $\rightarrow$ Total: `Rp 14.000.000`. Klik **Simpan**.
   - *(Ulangi langkah yang sama untuk Pasir Pasang 15 m³ dan Besi D10 80 Batang).*
3. **Memasukkan Komponen Upah Tenaga Kerja:**
   - Klik **`+ Tambah Komponen`**.
   - **Tipe:** Pilih `JASA`.
   - **Pilih dari Master Pekerja:** Pilih `WRK-002 (Tukang Joko)`.
   - **Volume (Hari Orang Kerja / HOK):** Ketik `15`.
   - **Tarif Harian:** Otomatis terisi `Rp 140.000` $\rightarrow$ Total: `Rp 2.100.000`. Klik **Simpan**.
   - *(Ulangi langkah yang sama untuk Kenek Slamet 15 HOK @ Rp 100.000).*
4. **Memasukkan Komponen Alat:**
   - Klik **`+ Tambah Komponen`**.
   - **Tipe:** Pilih `ALAT`.
   - **Pilih dari Master Jasa:** Pilih `JAS-SEW-MLN (Sewa Mesin Molen Cor Beton)`.
   - **Volume:** `1.4` Hari $\rightarrow$ Total: `Rp 350.000`. Klik **Simpan**.

---

### Langkah 5: Evaluasi Margin Laba & Menyetujui (Approve) Versi RAB

1. Periksa ringkasan kalkulator di bagian atas lembar kerja RAB:
   - **Nilai Kontrak Klien (Pendapatan):** `Rp 1.500.000.000`
   - **Total Pagu Anggaran RAB (Biaya Pokok):** `Rp 1.150.000.000`
   - **Estimasi Laba Kotor:** `Rp 350.000.000 (23,3% — Margin Sehat)`
2. Jika seluruh fase, kelompok, dan item telah lengkap dan diperiksa:
3. Klik tombol **`Sahkan RAB (Approve)`**.
4. Sistem meminta konfirmasi pimpinan:
   > *"Apakah Anda yakin ingin mengesahkan Versi 1? Setelah disahkan, angka anggaran akan dikunci dan menjadi acuan resmi penyerapan belanja proyek."*
5. Masukkan catatan persetujuan: `Disetujui untuk pelaksanaan proyek per 01 Januari 2026` $\rightarrow$ Klik **Konfirmasi Pengesahan**.
6. Status versi resmi berubah menjadi **`APPROVED`**.

---

## 5. PENCEGAHAN KESALAHAN & PENGAMANAN SISTEM (GUARDRAILS)

1. **Penguncian Anggaran Mutlak (*Approved Version Lock*):**  
   Begitu versi RAB berstatus `APPROVED`, seluruh tombol edit, hapus, dan penambahan item dinonaktifkan. Tidak ada staf yang dapat merubah anggaran secara sepihak untuk menutupi pemborosan belanja di lapangan.
2. **Keterlacakan Belanja Riil (*Budget Ceiling Enforcement*):**  
   Mulai detik ini, saat staf logistik membuat **Faktur Pembelian Material (Bab 7)** atau mandor mengajukan **Upah Mingguan (Bab 8)**, formulir transaksi menyediakan kolom **Tautkan ke Komponen RAB**. Jika belanja melebihi pagu komponen bersangkutan, sistem memunculkan indikator peringatan lonjakan anggaran (*Budget Overrun Warning*).
3. **Pencegahan Margin Negatif:**  
   Jika total pagu belanja yang disusun estimator melebihi nilai kontrak klien (Laba negatif / Rugi), sistem memunculkan peringatan merah tebal di layar dan membatasi pengesahan tanpa otorisasi tingkat direksi.
4. **Pemisahan Jalur Versi Addendum:**  
   Perubahan item pekerjaan di tengah jalan wajib dibuat sebagai **Versi 2 (Addendum)**. Versi 1 tetap utuh sebagai bukti historis penawaran awal saat audit proyek dilakukan.
