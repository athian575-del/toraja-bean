# MANUAL BOOK PENGGUNA — BAGIAN 1-2: MEMULAI & NAVIGASI
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/auth_api.py` (9 EP), `FirstRunWizardPage.jsx`, `LoginPage.jsx`, `SettingsPage.jsx` (Control Panel), `config/sidebar.json`, `core/permissions.py`, test `tests/test_role_templates.py` (437 baris) & `tests/test_sidebar_contract.py`.*

---

## BAB 1 — PENGENALAN APLIKASI

**coffee.co GL** adalah aplikasi pembukuan & ERP desktop offline-first: data
tersimpan lokal (terenkripsi), antarmuka berjalan di jendela aplikasi, dan setiap
transaksi otomatis membentuk jurnal berimbang.

Tiga jaminan inti sistem (semua ditegakkan mesin validasi):
1. **Jurnal selalu berimbang** — selisih 1 rupiah pun ditolak (V-01, toleransi 0).
2. **Nomor dokumen unik & otomatis** — anti ganda, termasuk saat jaringan berkirim ulang (V-03 + idempotensi).
3. **Buku pembantu wajib menempel** — piutang→customer, hutang→vendor, beban→proyek (V-04).

---

## BAB 2 — INSTALASI & MENJALANKAN PERTAMA KALI 📷

1. Ekstrak folder distribusi (`Build_Output/main.dist`) ke komputer.
2. Jalankan **main.exe**. Aplikasi membuka jendela sendiri (tanpa console).
3. **First Run Wizard** muncul 2 langkah (judul persis di layar):
   * **Langkah 1 dari 2: Penetapan Pemegang Kunci (Superadmin)** — buat akun superadmin pertama.
   * **Langkah 2 dari 2: Identitas Node & Format Penomoran** — tetapkan node ini
     PUSAT atau CABANG + kode cabang + format penomoran dokumen.
4. Setelah selesai → masuk ke halaman **Sistem Autentikasi** (login).

> [!IMPORTANT]
> Identitas node menentukan penandaan semua dokumen komputer ini. Salah set
> pusat/cabang = nomor dokumen bentrok saat sinkron. Hati-hati di langkah 2.

---

## BAB 3 — LOGIN, PERAN & HAK AKSES 📷

### Prinsip Dasar
* Login di halaman **Sistem Autentikasi** (nama pengguna + kata sandi).
* Dua peran tertinggi bawaan: **owner** dan **admin** (akses penuh `*`).
* Peran lain mengikuti **Template Peran**: matriks izin per modul dengan 6 bendera:
  `lihat, buat, ubah, hapus, posting, void` (can_view/create/edit/delete/post/void).
* Template dikelola admin di Admin Tools; contoh bawaan ada Owner template (terkunci).

### Aturan penting (terverifikasi test role templates)
| Kondisi | Perilaku Sistem |
| :--- | :--- |
| Modul tak diberi izin lihat | Menu disembunyikan + API menolak (403) |
| Boleh lihat tapi tidak boleh buat | Tombol simpan terkunci; POST ditolak 403 |
| Peran owner/admin | Lewat semua guard (reserved) |
| Kata sandi lupa | Reset via admin; kalau admin hilang → recovery `tools/superadmin.py` (jalankan di komputer tsb, butuh akses fisik) |

### Kunci modul yang perlu Anda tahu (dari registry router — sumber resmi)
| Modul | Kunci izin | Catatan |
|---|---|---|
| Jurnal Umum | `journal` | FIN-02 |
| Riwayat/Kuitansi | `journal_entry` | FIN-03 |
| Saldo Awal | `coa_saldo_awal` | FIN-04 |
| Master COA | `coa` | OPS-04 |
| Laporan & Dasbor | `reports` | REP + FIN-01 (dasbor dijaga khusus view reports) |
| Perbankan | `bank` | BNK |
| Penggajian | `payroll` | PAY semua |
| Pembelian | `purchase` | PUR semua |
| Penjualan & DP | `sales` | OPS-02 + DP pelanggan |
| **Persediaan** | **`M-146`** ⚠️ | Kunci memakai ID registry, bukan kata — saat buat template peran, centang kunci persis `M-146` untuk modul inventori |
| Kas Kecil | `kasbon` | Menempel modul kasbon (satu kunci dua modul) |
| Master Data/Pajak/Cabang | `admin` | Satu kunci dengan user management |
| Aset Tetap | `fixed_asset` | AST |
| RAB | `rab` | RAB-01 |
| Pengaturan & Tutup Buku | `settings` | FIN-08 + FIN-09 |

---

## BAB 4 — PENGATURAN AWAL (FIN-08, TAX-01, SYS-03)

### 1. Lokasi Modul
* **FIN-08 Pengaturan** — halaman `SettingsPage.jsx` (judul: **Control Panel**) 📷
* **TAX-01 Dasar Pajak** (`DasarPajakPage.jsx`), **SYS-03 Cabang/Lokasi** (`BranchesPage.jsx`)

### 2. Isi Penting Tiap Menu & Parameter Operasional Awal
* **Control Panel (FIN-08) ▸ Tab Profil Perusahaan**:
  1. **Identitas & Kop Surat**: Nama Perusahaan (PT/CV/Pemilik), Nama Brand/Usaha, NPWP (16 digit), Alamat, dan Tahun Fiskal aktif berjalan.
  2. **Sakelar Status Pemotong PPh 21 (Badan Hukum vs UMKM)**:
     - **Aktif (Centang)**: Jika entitas berstatus Badan Hukum (PT, CV, Yayasan). Penggajian wajib memotong PPh 21 karyawan/pekerja sesuai tarif TER PP 58/2023 & PMK 168/2023 dan membukukan akun `Cr. Hutang PPh 21`.
     - **Nonaktif (Tanpa Centang)**: Jika entitas berstatus UMKM / Usaha Perorangan. Sesuai UU PPh Pasal 21, UMKM bukan pemotong pajak. Sistem mengaktifkan *Clean Zero Bypass*: potongan PPh 21 otomatis Rp 0, upah pekerja diterima utuh tanpa potongan pajak, dan neraca perusahaan bersih dari hutang pajak fiktif.
  3. **Sakelar Pengusaha Kena Pajak (PKP) & Tanggal Efektif (PMK 164/2023)**:
     - **Non-PKP**: Dibiarkan tidak dicentang (default). Penjualan dan uang muka dilarang memungut PPN.
     - **PKP**: Wajib dicentang dan **wajib mengisi Tanggal Efektif SK PKP**. Sistem secara otomatis menolak penerbitan faktur penjualan ber-PPN sebelum masa pajak tanggal efektif tersebut (*PKP Temporal Guard*).
* **Control Panel (FIN-08) ▸ Tab Akuntansi & Penomoran**:
  - Pemetaan akun COA default untuk Kas, Bank, Piutang, Hutang, PPN, dan Payroll.
  - Tanggal Cutover Payroll (`payroll_payment_cutover_tanggal`): Batas awal go-live pembayaran gaji (wajib 1x isi dan dilarang dimajukan di tengah jalan).
  - Format penomoran dokumen (`numbering-rules`): Pola bulanan `[PREFIX]-[YYMM]-[SEQ]`.
* **Dasar Pajak (TAX-01)**: Jenis pajak, akun utang pemotongan, PTKP, dan bracket tarif TER PPh 21.
* **Cabang/Lokasi (SYS-03)**: ID Cabang (5 digit), Kode Cabang (prefix), Kota, dan Status.

### 3. Checklist Keberhasilan Setup Awal (Go-Live Readiness)
Sebelum menginput transaksi operasional harian, pastikan checklist berikut terpenuhi:
1. [x] **Node Identitas**: Ditetapkan sebagai PUSAT (HQ) atau CABANG (ID 5 digit).
2. [x] **Profil & Pajak**: Sakelar Pemotong PPh 21 (PT vs UMKM) & Status PKP (+ Tgl Efektif) disetel sesuai status legal.
3. [x] **Master COA**: Akun operasional universal aktif dan bertipe `Leaf`.
4. [x] **Pemetaan Akun Default**: Seluruh akun kunci di Tab Akuntansi terisi akun COA yang sah.
5. [x] **Rekening Bank**: Rekening fisik terdaftar dan ditautkan ke akun COA Bank masing-masing.
6. [x] **Saldo Awal**: Saldo neraca per tanggal cut-off dimasukkan dan terbukti imbang (Debit = Kredit).

> [!IMPORTANT]
> Pajak dipakai otomatis oleh faktur beli/jual (PPN/PPh) dan modul payroll — ubah tarif/bracket
> hanya di awal tahun pajak atau saat regulasi berubah, dan catat alasannya.

---

## BAB 5 — DASBOR (FIN-01) 📷
Ringkasan kondisi usaha real-time (menarik dari laporan). Akses dijaga izin
`reports` — tanpa izin laporan, dasbor tidak tampil.

## BAB 6 — CARA BACA KODE & NOMOR DOKUMEN

### Cara baca kode & nomor (ringkasan — detail di dokumen Peta Penomoran)
| Contoh | Arti |
|---|---|
| `JU-2609-001` | Jurnal Umum, periode Sep 2026, urutan 1 |
| `SI-2609-0001` | Faktur penjualan (4 digit urut) |
| `SUP-PTA001` | Vendor "PT A..." (3 huruf nama + urut global) |
| `REV-JU-2609-001` | Dokumen pembalik dari jurnal tsb |
| `FIN-02`, `BNK-06`, dst. | Kode menu (FIN=Akuntansi, BNK=Bank, PUR=Beli, SAL/Jual=OPS-02, PAY=Gaji, INV=Stok, AST=Aset, RAB=Anggaran, REP=Laporan, SYS/TAX=Sistem) |

---
*Selesai Bagian 1-2 (bab 1–6).*
