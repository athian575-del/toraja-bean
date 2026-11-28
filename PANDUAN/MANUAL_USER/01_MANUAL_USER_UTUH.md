
# MANUAL PENGGUNA UTUH - coffee.co GL (Lima Telor Ceplok - Comfort Lunch)
### RC29-v7 | DBV-84 | Diverifikasi ke kode: 2026-09-18

> Dirakit dari 11 file bagian + PoC FIN-02, semuanya sudah diverifikasi ke kode (doctrine: kode = sumber kebenaran; dokumen lama tidak dipercaya utuh).
> Tanda kamera = butuh screenshot. Kotak "⚠️ Catatan Pembaruan" = koreksi atas panduan lama yang outdated (satu-satunya tempat klaim lama diizinkan).

## DAFTAR ISI
- Bab 1-6: Memulai, Login/Peran, Pengaturan Awal, Dasbor, Kode Dokumen
- Bab 7-13: Perbankan & Kas (BNK)
- Bab 14-16: Pembelian & Penjualan
- Bab 17-21: Akuntansi (FIN)
- Bab 22-26: Master Data
- Bab 27: Persediaan
- Bab 28-30: Penggajian
- Bab 31: RAB
- Bab 32-35: Laporan (REP)
- Bab 36-38: Perawatan & FAQ
- Lampiran L1 Glosarium | L2 Rujukan Test | L3 Peta Kode Menu

---

## MANUAL BOOK PENGGUNA — BAGIAN 1-2: MEMULAI & NAVIGASI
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

---

## MANUAL BOOK PENGGUNA — BAGIAN 3: PERBANKAN & KAS (BNK)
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



---

## MANUAL BOOK PENGGUNA — BAGIAN 4: PEMBELIAN & PENJUALAN (PUR/SAL)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/purchase_api.py` (12 EP), `routes/purchase_order_api.py` (10 EP), `routes/purchase_report_api.py`, `routes/sales_api.py` (9 EP), `routes/customer_dp_api.py` + halaman `PurchaseOrdersPage/PurchaseInvoicesPage/PurchasePaymentsPage/SalesInvoicesPage/SalesPaymentsPage/CustomerDownPaymentsPage.jsx` + test `tests/test_po_invoice_match.py`.*

---

## BAB 14 — PURCHASE ORDERS (PUR-05)

### 1. Lokasi Modul
* **Kode Modul**: `PUR-05` | Halaman: `PurchaseOrdersPage.jsx` | API: 10 endpoint
* Form berisi: Vendor, Tanggal, **Tanggal Jatuh Tempo**, **Tanggal Target Kirim**, Keterangan, **Alamat Pengiriman**, Cost Center, baris item. 📷

### 2. Prinsip Dasar
PO = pesanan resmi ke vendor SEBELUM barang datang. PO menjadi pagar belanja:
faktur pembelian (Bab 15) akan **dicocokkan ke PO** — sistem menghitung sisa
belum-terfaktur dan otomatis menutup PO saat lunas faktur.

> [!IMPORTANT]
> - PO berstatus **DRAFT** belum berpengaruh ke pembukuan. Klik **Post** untuk
>   mengaktifkannya sebagai pesanan sah.
> - Membatalkan faktur yang menempel pada PO akan **membuka kembali sisa PO**
>   otomatis (terverifikasi test `test_void_invoice_reopens_po`).
> - PO bisa di-Post **parsial**: faktur datang bertahap, PO menutup otomatis
>   setelah seluruh nilai terfaktur (`test_po_lifecycle_partial_then_close`).

### 3. Langkah Kerja 📷
1. Buka **Purchase Orders** → buat PO baru: pilih Vendor, isi tanggal, target kirim, alamat, dan baris item (boleh dikaitkan ke Cost Center/proyek).
2. Simpan → status DRAFT (nomor `PUR-YYMM-###`). Perbaiki bila perlu (edit).
3. Klik **Post** → PO aktif, siap dicocokkan dengan faktur.
4. Cetak dokumen PO (`po-preview` / `po-print`) untuk dikirim ke vendor.
5. Barang datang + faktur dari vendor → lanjut ke **Tagihan Pembelian** (Bab 15) dan tautkan ke PO ini.
6. Pantau sisa PO; laporan **Realisasi vs RAB** tersedia (`/purchase/reports/rab-realization`) untuk mengontrol anggaran proyek.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Belanja kecil tanpa pesanan | Lewati PO — pakai **Tagihan Pembelian** tanpa PO atau **Instant Cash** (Bab 15) |
| PO sudah Post tapi salah | Gunakan **Void** PO (tercatat, tidak dihapus) |
| Faktur vendor melebihi sisa PO | Sistem MENOLAK secara struktural (`test_po_link_structural_reject`) — cek kuantitas/harga |

---

## BAB 15 — TAGIHAN PEMBELIAN (PUR-02) & PEMBAYARAN HUTANG (PUR-04)

### 1. Lokasi Modul
* **Kode**: `PUR-02` (Tagihan) — halaman `PurchaseInvoicesPage.jsx`; `PUR-04` (Pembayaran) — halaman `PurchasePaymentsPage.jsx` 📷
* Kolom faktur: **Tanggal, No. Faktur, Vendor, Total, PPN, PPh, Status, Nota Fisik**
* Kolom pembayaran: **Tanggal, No Dokumen, Alokasi Faktur, Vendor, Nominal, Metode, Status**

### 2. Prinsip Dasar
Faktur vendor = sumber hutang. Tiga konsep kunci di layar ini:
1. **PPN & PPh otomatis** — sistem menghitung pajak masukan/potongan sesuai tarif
   di menu Dasar Pajak (TAX-01).
2. **Nota Fisik** — status bukti kertas dari vendor (`BELUM` → tercatat). Prinsip
   resmi sistem: *nota fisik = bukti sementara, data digital = bukti utama* (SOP 2026-09-16).
3. **Alokasi pembayaran** — satu pembayaran bisa melunasi beberapa faktur sekaligus.

> [!IMPORTANT]
> - **Instant Cash Purchase**: belanja tunai langsung (tanpa PO, tanpa nunggu
>   faktur) tersedia sebagai jalur cepat — barang masuk stok + kas keluar dalam
>   satu langkah. Gunakan hanya untuk pembelian kontan sederhana.
> - Pembayaran hutang WAJIB lewat faktur yang sudah ada — sistem menolak uang
>   keluar tanpa alokasi faktur (anti penyalahgunaan).
> - DP ke vendor (uang muka) dicek saldonya via endpoint khusus dan otomatis
>   dipertanggungkan saat faktur final.

### 3. Langkah Kerja 📷
**A. Catat faktur pembelian:**
1. Buka **Tagihan Pembelian** → tambah faktur: pilih Vendor, isi baris item + PPN/PPh.
2. Saat memilih akun COA pada baris belanja, sistem otomatis menyaring **hanya akun Debet** (Beban Operasional, HPP, Persediaan, Aset). Akun pendapatan, modal, atau hutang disembunyikan otomatis agar terhindar dari salah pilih.
3. (Bila ada PO) **tautkan ke nomor PO** — sistem memvalidasi nilai vs sisa PO.
4. Tentukan penempatan barang: **lokasi gudang** (wajib bila barang fisik) dan **cost center** (wajib bila beban proyek).
5. Simpan → nomor faktur `INV-YYMM-###`.

**B. Bayar hutang vendor (PUR-04):**
6. Buka **Pembayaran Hutang** → klik **+ Catat Pembayaran** → pilih faktur tagihan yang akan dibayar.
7. **Kotak Ringkasan Finansial (Financial Clue Box)** akan langsung muncul otomatis menampilkan:
   - **Total Tagihan**: Nilai asli faktur vendor.
   - **Sudah Dibayar**: Riwayat pembayaran yang sudah masuk sebelumnya.
   - **Sisa Hutang**: Kewajiban yang masih harus dibayar.
8. **Pengisian Nominal (Lunas vs Cicilan)**:
   - Ingin langsung lunas? Klik tombol **⚡ Bayar Lunas 100%**, nominal sisa akan terisi otomatis tanpa perlu mengetik manual.
   - Ingin mencicil? Ketik nominal yang dibayarkan saat ini. Sistem secara langsung memberikan petunjuk simulasi sisa hutang berikutnya dan status faktur otomatis menjadi `PARTIAL`.
9. **Metode Pembayaran**:
   - **Transfer Bank**: Wajib memilih rekening bank pembayar (BCA, Mandiri, dll.).
   - **Kas Tunai**: Jika perusahaan memiliki lebih dari satu brankas fisik kasir, pilih **Brankas Kas** yang mengeluarkan uang tunai.
   - **Potong Uang Muka (DP)**: Otomatis memotong saldo DP vendor yang sudah tercatat.
   - **Kas Kecil**: Pilih pemegang kas kecil (Karyawan/Tukang) yang membayarkan.
10. Simpan & Posting → jurnal tercatat dan sisa hutang berkurang otomatis.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Belanja kontan kecil, barang langsung habis | **Instant Cash** (satu langkah) |
| Barang datang sesuai PO | Faktur + tautkan PO |
| Faktur ditolak "tanpa lokasi" | Isi lokasi gudang penempatan barang |
| Ingin bayar lunas tanpa repot ketik angka | Klik tombol **⚡ Bayar Lunas 100%** di kotak ringkasan faktur |
| Membayar hutang secara bertahap (dicicil) | Isi nominal cicilan; lihat simulasi sisa hutang langsung di bawah kotak input |
| Bayar tunai dari brankas kasir tertentu | Pilih metode **Kas Tunai** lalu tentukan brankas kas fisik pengeluaran |
| Vendor kasih DP dulu | Catat DP vendor, sistem yang menghitung sisa saat faktur datang |
| Nota fisik belum ada | Boleh input faktur; tandai status Nota Fisik = BELUM, lengkapi belakangan |

---

## BAB 16 — PENJUALAN (OPS-02), PELUNASAN & UANG MUKA PELANGGAN

### 1. Lokasi Modul
* **Kode**: `OPS-02` (Penjualan) — `SalesInvoicesPage.jsx` (judul: **Tagihan Penjualan (AR)**); pelunasan: `SalesPaymentsPage.jsx`; DP: `CustomerDownPaymentsPage.jsx` 📷
* Kolom faktur: **Tanggal, No Invoice, Customer, Total, Sisa Piutang, Status**
* Kolom DP: **Tanggal, No. Uang Muka, Customer, Nominal, No. Ref. Transfer, Status, No. Faktur** (tautan faktur tujuan)

### 2. Prinsip Dasar
Faktur penjualan membentuk **piutang**; pelunasan mengalokasikan uang masuk ke
faktur (bisa 1 uang masuk ke banyak faktur). Uang muka (DP) pelanggan dicatat
terpisah dan **menempel otomatis ke faktur** yang terbit kemudian.

> [!IMPORTANT]
> - Nomor faktur `SI-YYMM-####`, pelunasan `SP-YYMM-####`, DP `DP-YYMM-####`.
> - Kwitansi uang muka punya cetakan resmi sendiri (WS-4).
> - Pembayaran dapat dicicil bertahap; faktur otomatis berstatus `PARTIAL` hingga seluruh nilai piutang lunas (`LUNAS`).

### 3. Langkah Kerja 📷
**A. Faktur penjualan:** buka **Penjualan** → pilih customer → isi item/PPN → simpan.

**B. Catat penerimaan pembayaran (AR):**
1. Buka **Penerimaan Penjualan** → klik **+ Catat Penerimaan**.
2. Pilih Tagihan (Invoice) pelanggan yang outstanding.
3. **Kotak Ringkasan Finansial** langsung menampilkan **Total Faktur**, **Sudah Diterima**, dan **Sisa Piutang**.
4. Tentukan nominal pembayaran:
   - Klik **⚡ Bayar Lunas 100%** untuk pelunasan penuh seketika.
   - Atau ketik nominal cicilan untuk pembayaran bertahap; sistem otomatis menghitung sisa piutang baru secara real-time.
5. Tentukan metode penerimaan:
   - **Transfer Bank**: Pilih akun rekening bank penerima.
   - **Kas Tunai**: Jika ada lebih dari satu kasir/brankas, pilih brankas kas penerima uang fisik.
   - **Potong Uang Muka (DP)**: Otomatis memotong akun DP pelanggan tanpa transaksi bank.
   - **Settlement Non-Kas / Titipan**: Untuk pelunasan barter atau kliring penampung; kotak pilihan COA otomatis menyaring akun kliring dan titipan neraca yang sah (akun pendapatan/modal diblokir otomatis).
6. Simpan & Posting → kwitansi siap dicetak/preview.

**C. Uang muka (DP):** buka **Uang Muka Pelanggan** → pilih customer + nominal + No. Ref. Transfer → simpan → saat faktur nanti terbit, DP dipakai otomatis sebagai potongan.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Pelanggan bayar sebelum faktur terbit | Catat **Uang Muka (DP)** dulu, bukan pelunasan |
| Pelanggan membayar lunas sekaligus | Pilih faktur lalu klik **⚡ Bayar Lunas 100%** |
| Pelanggan mencicil pembayaran | Isi nominal cicilan yang diterima nyata; pantau proyeksi sisa piutang di layar |
| Pelanggan membayar uang tunai ke kasir | Pilih metode **Kas Tunai** dan tentukan brankas penerima |
| Pelunasan via barter / titipan non-kas | Gunakan metode **Settlement Non-Kas** lalu pilih akun penampung sah |
| Satu transfer melunasi banyak faktur | Satu pembayaran, alokasikan ke semua faktur |
| Faktur salah | Void via daftar faktur — sistem batal-berantai dengan jejak (`tests/test_sales_invoice_void_cascade.py`) |
| Butuh kuitansi resmi penjualan | Klik tombol Cetak/Preview kwitansi resmi di tabel daftar penerimaan |
| Piutang macet | Pantau kolom **Sisa Piutang** + laporan Kartu Piutang (REP-05) |

---
*Selesai Bagian 4 Pembelian & Penjualan (bab 14–16). Berikutnya otomatis: Bagian 6 Master Data + Bagian 7 Persediaan (OPS/INV/AST).*



---

## BAB 17 — JURNAL UMUM (FIN-02) — VERSI MANUAL USER
### Untuk Operator Keuangan & Akunting — coffee.co GL

### Modul: Jurnal Umum (FIN-02)

### 1. Lokasi Modul & Akses Menu
* **Kode Modul**: `FIN-02`
* **Nama Menu**: Jurnal Umum (grup menu Akuntansi di sidebar kiri)
📷 *[PERLU SCREENSHOT: sidebar + halaman Jurnal Umum]*

### 2. Prinsip Dasar & Mengapa Ini Penting
Jurnal Umum adalah pintu gerbang penyesuaian akuntansi (akrual, reklas, koreksi).
Transaksi harian (beli/jual/bayar) TIDAK lewat sini — sistem men-jurnal-nya otomatis.

> [!IMPORTANT]
> - Jurnal yang sudah tersimpan **tidak bisa diedit atau dihapus**. Salah angka? Gunakan tombol **Void** — sistem otomatis membuat "Jurnal Pembalik" berawalan `REV-` yang menetralkan jurnal lama secara transparan.
> - Jurnal pembalik `REV-` sendiri **tidak bisa dibatalkan**.
> - Sistem **menolak** selisih walau 1 rupiah: Total Debit harus persis sama dengan Total Kredit.

### 3. Alur Langkah Kerja 📷
1. Buka menu **Jurnal Umum** → klik tombol tambah jurnal baru.
2. Isi **Tanggal**. Sistem menampilkan nomor dokumen otomatis berawalan `JU`.
   *Jika bulan sudah di-tutup-buku, sistem menolak — pilih tanggal periode aktif.*
3. Isi **Keterangan** yang jelas (mis. "Koreksi selisih pembulatan gaji Sept").
4. Isi baris jurnal (minimal 2 baris tersedia otomatis):
   * Pilih **Akun COA** — hanya akun detail yang bisa dipilih, akun induk tidak ada di daftar.
   * Isi **Debit ATAU Kredit** (bukan keduanya) per baris.
   * Jika akun tergolong Piutang/Hutang/Uang Muka/Kas Kecil, sistem **mewajibkan** Anda menautkan Customer/Vendor/Personil sebelum bisa menyimpan (Layer 2 UI + Layer 3 database).
5. Perhatikan ringkasan bawah: status **Balance** harus hijau (selisih 0). Sistem memblokir tombol simpan jika belum seimbang atau ada baris kosong/negatif.
6. Klik **Simpan**. Nomor `JU-…` Anda langsung tercatat di daftar (kolom: Tanggal, No Dokumen, Modul, Keterangan, Total Debit, …).

### 4. Cara Aplikasi Memproses Data (tanpa kode)
* **Pipa Uang**: setiap angka dikonversi ke satuan "sen" integer — tidak ada selisih desimal koma.
* **Anti Ganda**: nomor dokumen yang sudah pernah ada tidak bisa dipakai lagi (V-03); pengiriman ganda karena jaringan juga dicegah (idempotensi).
* **Penutupan Periode**: sebelum menyimpan, sistem memeriksa apakah tanggal jatuh di bulan yang sudah dikunci; ya → ditolak.
* **Jejak Audit**: setiap jurnal & void tercatat siapa, kapan, dan alasannya.

### 5. Matriks Pengambilan Keputusan
| Kondisi di Lapangan | Yang Harus Dilakukan |
| :--- | :--- |
| Salah input nominal setelah tersimpan | Klik **Void** pada baris jurnal (beri alasan); buat jurnal baru yang benar |
| Jurnal ke akun Piutang ditolak | Pilih/tautkan **Customer** pada baris tersebut |
| Tanggal ditolak "periode terkunci" | Gunakan tanggal di periode aktif, atau minta admin buka periode (FIN-09) |
| Butuh pembatalan atas dokumen `REV-…` | Tidak bisa — minta buat jurnal koreksi baru |

---
*Kategori: Panduan Operator — Akuntansi | Verifikasi kode: RC29-v7 / DBV-84*

---

## MANUAL BOOK PENGGUNA — BAGIAN 5: AKUNTANSI (FIN)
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



---

## MANUAL BOOK PENGGUNA — BAGIAN 6: MASTER DATA (OPS/PAY/AST)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/partner_api.py` (17 EP), `routes/project_api.py` (8 EP), `routes/fixed_asset_api.py` (13 EP), payroll router (PAY-10..12), halaman `ClientsProjectsPage/VendorsPage/COAPage/EmployeesPage/WorkersPage/LaborGroupsPage/AsetDaftarPage/AsetKategoriPage.jsx`.*

---

## BAB 22 — MASTER DATA TERPADU (OPS-01): VENDOR, CUSTOMER & PROYEK

### 1. Lokasi Modul
* **Kode Modul**: `OPS-01` | Halaman: `ClientsProjectsPage.jsx`, `VendorsPage.jsx` 📷
* API: partner (17 EP: vendor & customer CRUD + precheck + template + impor/ekspor), project (8 EP: cost center CRUD + status + impor/ekspor)

### 2. Prinsip Dasar
Vendor, customer, dan proyek adalah **pihak yang menempel pada jurnal** (sub-ledger):
ingat aturan V-04 — akun Piutang WAJIB menautkan customer, Hutang WAJIB vendor,
beban proyek WAJIB cost center. Daftar di menu inilah sumber pilihan itu.

> [!IMPORTANT]
> - Nomor otomatis: `SUP-AAA###` (vendor), `CLN-AAA###` (customer), `PRY-AAA###`
>   (proyek) — 3 huruf diambil dari nama entitas, urut global.
> - "Hapus" = nonaktifkan. Sistem mengecek dulu (precheck) apakah pihak ini sudah
>   punya transaksi; yang sudah bertransaksi tidak bisa dihapus — hanya dinonaktifkan.
> - Template impor tersedia (unduh template → isi → unggah) untuk data banyak.

### 3. Langkah Kerja 📷
1. Buka **Master Data Terpadu** → pilih tab (Vendor / Customer / Proyek).
2. Tambah: isi data identitas, kontak, dan (untuk vendor/customer) termin pembayaran.
3. Proyek (Cost Center): buat proyek + status aktif/tutup (`/status`); proyek nonaktif
   tidak bisa dipilih di transaksi baru.
4. Impor massal: unduh template (`template-vendor`/`template-customer`/`template`) → isi → impor → cek hasil.
5. Ekspor kapan pun untuk cadangan/audit (`export-vendor`/`export-customer`/`export`).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Pihak ditolak dihapus | Sudah bertransaksi — nonaktifkan saja, buat baru bila perlu |
| Vendor/customer baru dgn data Excel | Pakai template impor, bukan ketik satu-satu |
| Proyek selesai | Ubah status (tutup), jangan hapus — riwayat beban proyek tetap terbaca |

---

## BAB 23 — MASTER COA (OPS-04) & EXPORT/IMPORT COA (OPS-04A)

### 1. Lokasi Modul
* **Kode**: `OPS-04` / `OPS-04A` | Halaman: `COAPage.jsx`, `CoaSetupPage.jsx` 📷
* API: 15 endpoint (lihat Manual Teknis C-11.1) — CRUD akun + kategori + format kode

### 2. Prinsip Dasar
COA = daftar "keranjang uang" hierarkis. **Akun induk (parent) hanya pengelompok;
hanya akun detail (leaf) yang bisa dipakai transaksi** (aturan V-02, ditegakkan
di semua modul). Kategori akun menentukan posisi laporan (neraca/laba rugi) dan
saldo normal (debit/kredit).

> [!IMPORTANT]
> - **Universal COA (Kantor Pusat Only)**: Sesuai PSAK dan prinsip ERP konsolidasi,
>   Bagan Akun berlaku seragam untuk seluruh cabang bisnis. Penambahan akun baru,
>   perubahan nama, maupun impor Excel COA **hanya boleh dan hanya bisa dilakukan
>   di Kantor Pusat (HQ)**. Staf di Kantor Cabang dilarang mengedit/mengimpor COA
>   (sistem akan menolak dengan status *403 Terlarang*). Transaksi cabang dibedakan
>   oleh dimensi cabang (`branch_id`), bukan oleh pemisahan akun.
> - **Akun Daun (Leaf)**: Hanya akun detail berstatus `Leaf` yang boleh dipilih
>   pada transaksi jurnal, kas, bank, maupun pemetaan akun default di Control Panel.
> - **Pemetaan Akun Kunci Awal**: Sebelum operasional dimulai, pastikan seluruh akun
>   penampung default (Kas, Bank, Piutang, Hutang, PPN, dan Payroll) telah selesai
>   dibuat dan dipetakan di Control Panel (FIN-08).
> - Menonaktifkan akun berisi saldo/transaksi ditolak oleh precheck.
> - Format kode COA (mask/panjang) diatur via endpoint format — jangan mengarang
>   pola sendiri agar laporan tetap rapi.

### 3. Langkah Kerja 📷
1. Buka **Master COA** (pastikan login di Kantor Pusat) → tambah akun: pilih induk/kategori, isi kode + nama.
2. Cek **precheck** sebelum menonaktifkan (sistem menampilkan dampaknya).
3. Salah nonaktifkan? **Reactivate** tersedia.
4. **OPS-04A**: ekspor COA → sunting di spreadsheet → impor kembali (setup massal awal di Kantor Pusat).

---

## BAB 24 — MASTER KARYAWAN (PAY-10), TUKANG (PAY-11) & GRUP/MANDOR (PAY-12)

### 1. Lokasi Modul
* **Kode**: `PAY-10`, `PAY-11`, `PAY-12` | Halaman: `EmployeesPage.jsx`, `WorkersPage.jsx`, `LaborGroupsPage.jsx` 📷
* API: di dalam payroll router (53 EP berbagi modul `payroll`)

### 2. Prinsip Dasar
Dua jenis pekerja: **Karyawan kantor** (`EMP-AAA###`) dan **Tukang lapangan**
(`TKG-AAA###`). Keduanya wajib didata penuh karena gaji/upah menarik pajak
(PPh 21) dan transfer bank. Tukang dikelompokkan ke **Grup** (`GRP-AAA###`)
yang dipimpin mandor — upah lapangan (PAY-01) dibayar per grup.

> [!IMPORTANT]
> Form master karyawan/tukang punya 4 tab wajib: **Identitas, Kontak & Alamat,
> Profil Pajak, Kompensasi & Bank** (karyawan) / **Upah & Bank** (tukang).
> Tanpa data bank & pajak, slip gaji tidak bisa diproses benar.

### 3. Langkah Kerja 📷
1. Buka **Master Karyawan** (atau Master Tukang) → tambah → isi 4 tab secara berurutan.
2. **Grup & Mandor**: buat grup, pilih mandor penanggung jawab, masukkan anggota tukang + keahlian masing-masing.
3. Keanggotaan grup inilah yang dipakai menu **Upah Lapangan (PAY-01)** saat hitung mingguan.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Orang sama kadang karyawan kadang diborongan | Pilih SATU kategori dominan — sistem memisahkan alur gaji vs upah |
| Tukang pindah grup | Pindahkan keanggotaan; riwayat upah grup lama tidak berubah |
| NPWP/NIK belum lengkap | Tetap isi tab Profil Pajak (boleh diperbarui), slip tidak akan valid sampai lengkap |

---

## BAB 25 — DAFTAR ASET (AST-01) & KATEGORI ASET (AST-02)

### 1. Lokasi Modul
* **Kode**: `AST-01` / `AST-02` | Halaman: `AsetDaftarPage.jsx`, `AsetKategoriPage.jsx` 📷
* API: 13 endpoint — kategori (CRUD+precheck), aset (CRUD+precheck), **jadwal penyusutan** (`schedule`, `generate-schedule`), **posting penyusutan** (`post-depreciation`)

### 2. Prinsip Dasar
Aset tetap dicatat satu per satu (`AST-AAA###`, urut global) dengan masa manfaat;
sistem membuat **jadwal penyusutan bulanan** dan men-jurnal-nya per periode.

> [!IMPORTANT]
> - Jadwal penyusutan **PENDING (belum diposting) MEMBLOKIR tutup buku periode**
>   (checklist FIN-09 #12) — posting penyusutan wajib tiap bulan.
> - Kolom tabel jadwal: **Periode, Nilai Buku Awal, Beban Penyusutan, Akumulasi,
>   Nilai Buku Akhir, Status, No. Jurnal** — setiap baris menautkan jurnal aslinya.

### 3. Langkah Kerja 📷
1. **Kategori Aset** dulu: tentukan kategori + masa manfaat/metode penyusutan bila diatur per kategori.
2. **Daftar Aset**: tambah aset (nama, tanggal perolehan, harga, kategori, lokasi/cost center).
3. Klik **generate-schedule** → sistem menyusun jadwal penyusutan seluruh masa manfaat.
4. Tiap akhir bulan: **post-depreciation** → jurnal penyusutan terbit otomatis (nomor jurnal muncul di kolom No. Jurnal).
5. Aset habis dihapus/jual? Gunakan nonaktifkan + koreksi jurnal manual (FIN-02).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Tutup buku terblokir "penyusutan PENDING" | Buka Daftar Aset → post-depreciation periode tsb |
| Harga perolehan salah | Ubah aset → regenerate jadwal → posting ulang sesuai arahan (jejak audit) |
| Aset untuk proyek tertentu | Isi cost center saat membuat aset agar beban menempel proyek |

---

## BAB 26 — MASTER ITEM (INV-01), KATEGORI & LOKASI (INV-02)

### 1. Lokasi Modul
* **Kode**: `INV-01` / `INV-02` | Halaman: `InventoryItemsPage.jsx`, `InventoryCategoriesPage.jsx`, `InventoryLocationsPage.jsx` 📷
* API: item CRUD + **lot** (batch) + **stock** (posisi stok) + kategori + lokasi (34 EP total bersama bab 27)

### 2. Prinsip Dasar
Item punya 3 jenis (badge warna di layar): **Fisik** (barang), **Jasa** (tanpa stok),
**Rakitan** (bisa dibangun dari item lain). Item fisik dilacak per **lot/batch**
(nomor batch + kedaluwarsa bila ada) dan per **lokasi gudang**.

> [!IMPORTANT]
> - Nomor otomatis: `ITM-####` (item), `KAT-###` (kategori), `LOC-###` (lokasi) — urut global.
> - **Penautan Akun COA Kategori**: Saat setup awal, setiap Kategori Barang wajib
>   menautkan Akun COA Persediaan dan Akun COA HPP agar faktur pembelian dan penjualan
>   dapat membentuk jurnal secara otomatis tanpa macet.
> - Item **Jasa tidak punya stok** (Jasa Bypass) — langsung dibukukan ke beban/HPP
>   tanpa menggerakkan mutasi fisik gudang.
> - **Pergerakan Bayangan (Ghost Movement)**: Barang fisik yang dibeli dengan tujuan
>   proyek/cost center otomatis dicatat masuk lalu langsung keluar (IN lalu OUT),
>   sehingga beban proyek tercatat tepat tanpa menggelembungkan persediaan gudang.
> - HPP dihitung FIFO per lot — tanggal masuk lot menentukan harga pokok penjualan.

### 3. Langkah Kerja 📷
1. Buat **Kategori** dulu (kelompok barang), lalu **Lokasi** (gudang/gerai).
2. Buat **Item**: jenis (Fisik/Jasa/Rakitan), kategori, satuan, harga standar.
3. Posisi stok dilihat real-time via tab **stock** (per item: semua lot + lokasinya).
4. Barang datang → stok terisi otomatis lewat faktur pembelian/instant cash (Bab 15).

---
*Selesai Bagian 6 Master Data (bab 22–26).*



---

## MANUAL BOOK PENGGUNA — BAGIAN 7: PERSEDIAAN (INV)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/inventory_api.py` (34 EP), `routes/inventory_return_api.py` (4 EP, WS-7), halaman `InventoryItemsPage/InventoryCategoriesPage/InventoryLocationsPage/InventoryMovementsPage/InventoryStocktakePage.jsx`, test `test_no_negative_inventory.py`.*

---

## BAB 27 — MUTASI BARANG (INV-03) & STOCK OPNAME (INV-04)

### 1. Lokasi Modul
* **Kode**: `INV-03` / `INV-04` | Halaman: `InventoryMovementsPage.jsx`, `InventoryStocktakePage.jsx` 📷
* Kolom mutasi: **Tanggal, No. Mutasi, (badge jenis), item, lokasi** — kolom stocktake: **Tanggal, No Dokumen, Lokasi, Jumlah Item, Status, Catatan**

### 2. Prinsip Dasar
Semua perpindahan barang terekam sebagai **mutasi** (`IVM-YYMM-#####`) dengan 5 jenis
resmi (badge warna di layar):

| Badge | Arti | Efek Stok |
|---|---|---|
| **Barang Masuk (IN)** | Penerimaan barang | Stok + |
| **Barang Keluar (OUT)** | Pengeluaran/penjualan/proyek | Stok − |
| **Adjust Masuk (ADJ+)** | Koreksi kelebihan hasil opname | Stok + |
| **Adjust Keluar (ADJ−)** | Koreksi kekurangan/kehilangan | Stok − |
| **Transfer Gudang** | Pindah lokasi | Stok pindah, total tetap |

Stock Opname (`STK-YYMM-#####`) = penghitungan fisik per lokasi → selisih jadi
ADJ+/ADJ− setelah di-Post.

> [!IMPORTANT]
> - **Stok tidak boleh negatif** — sistem menolak pengeluaran melebihi stok
>   (terverifikasi `tests/test_no_negative_inventory.py`).
> - Stocktake berstatus DRAFT bisa disunting; setelah **Post**, selisih menjadi
>   jurnal/penyesuaian resmi. Stocktake DRAFT juga MEMBLOKIR tutup buku (checklist FIN-09).
> - Mutasi proyek bisa **dikembalikan** lewat menu retur material proyek (WS-7) —
>   barang kembali ke stok dengan jejak dokumen.

### 3. Langkah Kerja 📷
**A. Mutasi manual:**
1. Buka **Mutasi Barang** → tambah → pilih jenis (IN/OUT/ADJ/TRANSFER).
2. Pilih item + lot + lokasi asal/tujuan + kuantitas → simpan (nomor `IVM-…` otomatis).
3. Salah catat? **Void** mutasi (tercatat; stok dikembalikan).

**B. Stock Opname:**
4. Buka **Stock Opname** → buat dokumen baru per lokasi → sistem menyiapkan daftar item lokasi tsb.
5. (Alternatif massal) unduh **template stocktake** → isi hitungan fisik → impor.
6. Cocokkan hitungan fisik vs sistem → klik **Post** → selisih otomatis jadi ADJ+/ADJ−.
7. Setelah Posting, stocktake terkunci; **Void** khusus tersedia bila salah posting (jejak tetap ada).

### 4. Logika di Balik Layar (tanpa kode)
* **FIFO**: keluaran barang mengambil lot tertua dulu — HPP penjualan mengikuti harga lot tertua.
* **Anti-stok-negatif**: setiap pengeluaran dicek dulu terhadap stok tersedia per lokasi.
* **Konsistensi nilai**: endpoint rekonsiliasi valuasi (`valuation/reconcile`) menyandingkan
  nilai stok sistem vs penjumlahan lot — bahan audit nilai persediaan (REP-08).

### 5. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Barang keluar ditolak "stok kurang" | Cek stok per lot/lokasi; transfer antar-gudang dulu bila salah lokasi |
| Stok sistem ≠ fisik | Jangan ADJ manual asal — buat Stock Opname, sistem yang menghitung selisihnya |
| Barang proyek dikembalikan ke gudang | Menu retur material proyek (WS-7), bukan mutasi IN manual |
| Nilai persediaan curiga | Cek REP-08 (Nilai Persediaan) + valuation/reconcile |
| Tutup buku terblokir stocktake DRAFT | Posting atau void stocktake itu dulu |

---
*Selesai Bagian 7 Persediaan (bab 27). Berikutnya otomatis: Bagian 8 Penggajian (PAY-01..04).*

---

## MANUAL BOOK PENGGUNA — BAGIAN 8: PENGGAJIAN (PAY)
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


---

## MANUAL BOOK PENGGUNA — BAGIAN 9: RAB (RAB-01)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `rab/routes.py` (31 EP), `rab/services.py`, halaman `RabPage.jsx`, plus laporan realisasi dari `purchase_order_api.py` (`/purchase/reports/rab-realization`).*

> [!NOTE]
> Sidebar hanya menampilkan 1 menu (`RAB-01 Estimasi RAB`), tetapi di baliknya ada
> hierarki lengkap: **Proyek → Versi → Fase → Kelompok Pekerjaan → Item → Komponen**.
> Master resep **AHS** (Analisa Harga Satuan) dan **Satuan** juga dikelola di sini.

---

## BAB 31 — ESTIMASI RAB (RAB-01)

### 1. Lokasi Modul
* **Kode Modul**: `RAB-01` | Halaman: `RabPage.jsx` 📷
* Konsep di layar: **Kode Versi, No Versi** (RAB ber-versioning — setiap revisi tersimpan sebagai versi baru)

### 2. Prinsip Dasar
RAB = anggaran belanja proyek dari hulu ke hilir. Struktur (semua via API riil):
1. **Proyek RAB** (`RAB-YYMM-###`) — bisa terpisah/diikat ke cost center OPS-01.
2. **Versi** — setiap revisi anggaran jadi versi baru (nomor versi naik); versi
   tertentu bisa **di-approve** (mengunci versi sebagai dasar).
3. **Fase** → **Kelompok Pekerjaan** → **Item Pekerjaan** → **Komponen** (material/upah
   per item).
4. **AHS** (Analisa Harga Satuan) = "resep" standar per m² / m³ / unit — dipanggil
   ke item via `import-ahs`, boleh diaktifkan/nonaktifkan (toggle).
5. **Rekap** versi = ringkasan total per fase/kelompok.
6. **Realisasi**: laporan `rab-realization` menyandingkan anggaran vs belanja nyata
   (dari PO/faktur proyek).

> [!IMPORTANT]
> - Jangan edit versi yang sudah **approve** — buat versi baru sebagai revisi.
> - Kontrol proyek: bandingkan **rekap anggaran vs realisasi** secara rutin;
>   belanja tanpa anggaran akan terlihat di sini.

### 3. Langkah Kerja 📷
1. Buka **Estimasi RAB** → buat **Proyek RAB** (atau pilih yang ada).
2. Buat **Versi** pertama → susun **Fase** → **Kelompok** → **Item**.
3. Isi item manual ATAU panggil **AHS** (`import-ahs`) agar komponen material/upah terisi otomatis.
4. Cek **Rekap** versi → yakin? **Approve** versi (anggaran resmi proyek).
5. Revisi = buat versi baru (versi lama tetap terbaca sebagai riwayat).
6. Saat proyek berjalan: pantau **Realisasi vs RAB** dari sisi pembelian (Bab 14).

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Anggaran berubah di tengah proyek | Versi baru + approve ulang — jangan ubah versi terkunci |
| Item pekerjaan berulang antar proyek | Simpan sebagai AHS (resep) lalu panggil `import-ahs` |
| Proyek membengkak | Cek rekap per fase untuk melokalisasi pembengkakan + bandingkan realisasi |

---
*Selesai Bagian 9 RAB (bab 31).*

---

## MANUAL BOOK PENGGUNA — BAGIAN 10: LAPORAN (REP)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/reports_api.py` (17 EP), `routes/report_pdf_api.py` (33 EP cetak PDF), `gl_engine/reports.py`, `payroll` laporan (PAY-05..09), halaman `TrialBalancePage/LabaRugiPage/NeracaPage/BukuBesarPage/KartuPiutangPage/KartuHutangPage/RekapPajakPage` + halaman `LapRep*.jsx`.*

---

## BAB 32 — LAPORAN INTI: TRIAL BALANCE, LABA RUGI, NERACA (REP-01/02/03)

### 1. Lokasi Modul
* **REP-01** Trial Balance (`TrialBalancePage.jsx`), **REP-02** Laba Rugi (`LabaRugiPage.jsx`), **REP-03** Neraca (`NeracaPage.jsx`) 📷
* API: `trial-balance`, `laba-rugi`, `neraca`; cetak via report_pdf_api (33 endpoint PDF)

### 2. Prinsip Dasar
Ketiganya dibaca langsung dari jurnal (real-time) dengan saldo pembuka dari
**Saldo Awal tahunan (FIN-04)**:
* **Trial Balance**: daftar saldo semua akun; Debit total HARUS = Kredit total.
* **Laba Rugi**: akun pendapatan & beban (kategori report_type pendapatan/beban) → untung/rugi periode.
* **Neraca**: aset = kewajiban + ekuitas pada titik tanggal.

> [!IMPORTANT]
> - Laporan otomatis mengabaikan jurnal VOID. Baris void tampil tercoret di Buku Besar.
> - Selisih TB = indikasi masalah data — jangan pernah "paksa balance" dengan
>   jurnal asal; telusuri lewat Buku Besar akun yang berselisih.

### 3. Langkah Kerja 📷
1. Pilih periode/tanggal → buka laporan.
2. TB: pastikan ΣD = ΣK. Laba Rugi: baca laba bersih. Neraca: pastikan seimbang.
3. Cetak/PDF dari halaman masing-masing untuk lampiran pajak/management.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| TB tidak seimbang | Telusuri Buku Besar akun selisih → cek jurnal VOID/reversal |
| Laba rugi aneh melonjak | Cek jurnal manual FIN-02 di periode tsb (sering dari koreksi) |
| Neraca beda jauh dari kenyataan | Cek saldo awal (FIN-04) + penyusutan aset (AST) sudah posting |

---

## BAB 33 — BUKU BESAR & KARTU PIUTANG/HUTANG (REP-04/05/06)

### 1. Lokasi Modul
* **REP-04** Buku Besar (`BukuBesarPage.jsx`), **REP-05** Kartu Piutang (`KartuPiutangPage.jsx`), **REP-06** Kartu Hutang (`KartuHutangPage.jsx`) 📷
* Kartu (piutang/hutang) menampilkan ringkasan: **Total Tagihan, Total Dibayar, Sisa** (merah bila masih ada sisa)

### 2. Prinsip Dasar
* **Buku Besar** = riwayat mutasi satu akun (semua jurnal yang menyentuh akun tsb).
* **Kartu Piutang/Hutang** = riwayat per **customer/vendor**: tagihan → pelunasan → sisa.
  (Inilah buku pembantu yang WAJIB ditautkan di jurnal — aturan V-04.)

### 3. Langkah Kerja 📷
1. Buku Besar: pilih akun + periode → baca mutasi; baris void tampil tercoret.
2. Kartu Piutang: pilih customer (dropdown `KODE - Nama`) → ringkasan + rincian faktur/pelunasan.
3. Kartu Hutang: sama, per vendor.
4. PDF cetak tersedia untuk penagihan/konfirmasi saldo vendor.

---

## BAB 34 — REKAP PAJAK, NILAI PERSEDIAAN & KARTU STOK (REP-07/08/09)

### 1. Lokasi Modul
* **REP-07** Rekap Pajak (`RekapPajakPage.jsx`), **REP-08** Nilai Persediaan, **REP-09** Kartu Stok Gudang 📷
* API: `rekap-pajak`, `tax-summary`, `inventory/stock-value`, `inventory/stock-card`

### 2. Prinsip Dasar
* **Rekap Pajak** (judul di layar memakai "TAX-01"): kartu ringkasan **PPN Masukan,
  PPN Keluaran, selisih kurang/lebih bayar, PPh terutang** — bahan SPT Masa.
* **Nilai Persediaan**: total nilai stok (FIFO per lot) per periode — cocok dengan
  Neraca (posisi persediaan).
* **Kartu Stok**: mutasi per item per gudang (IN/OUT/ADJ/TRANSFER — badge sama dengan INV-03).

### 3. Langkah Kerja 📷
1. Rekap Pajak: pilih periode pajak → baca kartu ringkasan → ekspor/PDF.
2. Nilai Persediaan: pilih periode → bandingkan dengan akun persediaan di Neraca.
3. Kartu Stok: pilih item/lokasi → telusuri mutasinya.

### 4. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| PPN keluaran < masukan terus-menerus | Periksa faktur penjualan belum terinput / DP belum dipakai |
| Nilai persediaan beda dengan Neraca | Jalankan valuation/reconcile (INV) → posting penyesuaian |
| Butuh riwayat stok satu item | Kartu Stok (REP-09), bukan menebak dari mutasi manual |

---

## BAB 35 — LAPORAN PENGGAJIAN (PAY-05 s.d. PAY-09)

### 1. Lokasi Modul
* **PAY-05** Per Grup, **PAY-06** Per Proyek, **PAY-07** Histori Individu, **PAY-08** Outstanding Kasbon, **PAY-09** Biaya TK — halaman `LapRepGrupPage/LapRepProyekPage/LapRepIndividuPage/LapRepKasbonPage/LapRepBiayaPage.jsx` 📷

### 2. Prinsip Dasar & Cara Pakai 📷
| Laporan | Gunanya |
|---|---|
| Per Grup (PAY-05) | Rekap upah per grup tukang per periode — kontrol pembayaran mandor |
| Per Proyek (PAY-06) | Total beban tenaga kerja per proyek (cocok dengan cost center) |
| Histori Individu (PAY-07) | Riwayat upah/gaji satu orang — bahan pengesahan/konfirmasi |
| Outstanding Kasbon (PAY-08) | Daftar kasbon belum lunas per orang — kontrol piutang karyawan |
| Biaya TK (PAY-09) | Beban tenaga kerja menyeluruh (gaji+upah+beban terkait) |

Semua laporan payroll punya versi PDF (router PDF payroll) untuk lampiran.

---
*Selesai Bagian 10 Laporan (bab 32–35). Berikutnya otomatis: Bagian 1-2 (Memulai & Navigasi) + Bagian 11 (Perawatan/SYS).*

---

## MANUAL BOOK PENGGUNA — BAGIAN 11: PERAWATAN & TROUBLESHOOT (SYS/FIN)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18
*Sumber: `routes/misc_api.py`, `routes/admin_routes.py` (20 EP), `routes/import_routes.py` (13 EP), `routes/annual_closing_routes.py` (7 EP), halaman `ImportExportPage/DbStructPage` + alat recovery `tools/superadmin.py` + test `test_tutup_buku_ui_auth.py`.*

---

## BAB 36 — BACKUP (SYS-01), AUDIT SKEMA (SYS-02), IMPORT/EXPORT (FIN-05), STRUKTUR DB (FIN-06)

### 1. Lokasi Modul
* **SYS-01 Backup Database**, **SYS-02 Audit Skema DB** — di Control Panel (admin)
* **FIN-05 Import/Export** (`ImportExportPage.jsx` — judul: *Import / Export Alat Data*), **FIN-06 Struktur Database** (`DbStructPage.jsx`) 📷

### 2. Prinsip Dasar & Langkah 📷
* **Backup**: unduh salinan database terenkripsi (`.db`). **Lakukan sebelum input
  data besar atau update aplikasi.** Simpan salinan di luar komputer (flashdisk/cloud).
  * ⚠️ Catatan kejujuran: ada indikasi teknis pada fitur ini (lihat BUG_FOUND.md
    BUG-01..03) — sementara ini disarankan backup dilakukan saat tidak ada yang
    sedang menginput transaksi.
* **Audit Skema DB**: baca status struktur database vs blueprint resmi; unduh
  hasil audit (read-only). **Terapkan patch hanya dengan arahan** (endpoint apply-patch khusus admin).
* **Import/Export (FIN-05)**: ekspor data master & transaksi ke Excel; impor dengan
  template resmi. Import sync offline khusus perangkat sinkronisasi (wajib user berizin `admin`).
* **Struktur Database (FIN-06)**: peta tabel & isinya — read-only, untuk verifikasi data masuk.

### 3. Matriks Keputusan
| Kondisi | Yang Harus Dilakukan |
| :--- | :--- |
| Sebelum input massal / update app | BACKUP dulu (SYS-01) |
| Ganti komputer | Backup → pasang aplikasi di komputer baru → pulihkan file DB (bantuan admin/panduan teknis) |
| Audit skema menampilkan ketidaksesuaian | Jangan patch mandiri — catat & konsultasikan |

---

## BAB 37 — PANDUAN BAWAAN APLIKASI (FIN-07)

Menu **Panduan** membuka buku panduan bawaan (`PANDUAN/`): Buku Panduan Utama,
kamus COA, dan materi bantuan — tersedia offline. *(File panduan internal ini
sedang diperbarui bertahap oleh proyek Manual Book ini — bila ada perbedaan dengan
perilaku aplikasi, ikuti perilaku aplikasi & dokumen MANUAL_BOOKS.)*

---

## BAB 38 — MASALAH UMUM & SOLUSI (FAQ)

| Masalah | Penyebab umum | Solusi |
| :--- | :--- | :--- |
| Lupa password user | — | Admin → user → reset-password. Admin hilang? Recovery via `tools/superadmin.py` di komputer tsb |
| Tanggal transaksi ditolak | Periode sudah dikunci (FIN-09) | Gunakan tanggal periode aktif atau minta buka kunci (beralasan) |
| Tombol simpan jurnal nonaktif | Belum balance / baris kosong / nominal 0 | Lengkapi Debit=Kredit, isi semua baris (V-01/02/05) |
| Jurnal ke Piutang/Hutang ditolak | Belum taut customer/vendor (V-04) | Pilih pihak pada baris tsb |
| Faktur pembelian ditolak "PO melampaui sisa" | Nilai faktur > sisa PO | Cek kuantitas/harga atau perbesar PO (versi/edit) |
| Stok tidak boleh keluar | Stok kurang (anti-negatif) | Transfer antar gudang / opname koreksi |
| Menu tidak muncul | Peran belum diberi izin lihat modul | Minta admin centang modul di template peran (ingat: persediaan = kunci `M-146`) |
| Tutup buku terblokir | 15 pemeriksaan (draft/pending/uns reconciled) | Baca pesan blocker → selesaikan di modul sumber → ulangi |
| Data tidak muncul di cabang | Node berbeda belum sinkron | Pastikan alur sync offline berjalan (user sync berizin admin) |
| Aplikasi error mendadak | — | Jangan panik: data terenkripsi & tiap aksi tercatat. Cek pesan, jalankan ulang; bila berulang laporkan (log terdapat di folder aplikasi) |

---
*Selesai Bagian 11 — SELURUH 38 BAB MANUAL PENGGUNA kini tertulis.*
*Antrian berikutnya: penyusunan ulang menjadi buku utuh + Manual Teknis blok berikutnya (BNK/PUR).*

---

## LAMPIRAN L1 — GLOSARIUM
| Istilah | Arti |
|---|---|
| COA | Chart of Accounts — daftar akun/keranjang uang berhierarki; akun induk hanya pengelompok, hanya akun detail (leaf) bisa ditransaksikan |
| Sub-ledger / Buku Pembantu | Rincian pihak yang menempel pada jurnal: customer (piutang), vendor (hutang), personil (kasbon), proyek (cost center) |
| Zero-sum / Balance | Total Debit = Total Kredit; toleransi nol absolut |
| Pipa uang (sen) | Semua nominal disimpan satuan sen (integer) — tanpa selisih desimal |
| Staging | Baris mutasi bank hasil impor yang BELUM menjadi jurnal |
| Posting | Mengaktifkan staging/draft menjadi transaksi resmi berjurnal |
| Void | Pembatalan resmi dengan dokumen pembalik `REV-`; tidak ada hapus fisik |
| Period Lock / Tutup Buku | Penguncian bulan pembukuan; semua modul otomatis menolak backdate |
| Exception (Tutup Buku) | Izin terkendali menutup periode walau ada selisih (hanya: bank belum rekonsiliasi / kasbon outstanding) |
| Dual Control | Pembuat dokumen ≠ pencair (kas kecil); identitas pelaku terekam |
| FIFO | Barang keluar memakai lot tertua dulu → HPP mengikuti lot tertua |
| Node | Identitas komputer: PUSAT (GLOBAL) atau CABANG (LOCAL) + kode cabang |
| Saldo Mengambang | Dana kas kecil masih di tangan pemegang (belum dipertanggungjawabkan) |
| Template Peran | Matriks izin bernama (lihat/ubah/hapus/posting/void per modul) yang dipakai user |
| THP | Take Home Pay — total bersih yang dibayar |

## LAMPIRAN L2 — RUJUKAN TEST (bukti perilaku)
Buku ini bersandar pada test suite berikut (semua ada di `tests/`):
`test_menu_module_map` · `test_role_templates` · `test_sidebar_contract` ·
`test_journal_subledger_validation` · `test_journal_voucher_print` ·
`test_po_invoice_match` · `test_purchase_payment_controls` ·
`test_purchase_nota_fisik` · `test_purchase_ap_voucher_register` ·
`test_purchase_disbursement_slip` · `test_purchase_valuation_wiring` ·
`test_purchase_project_inventory_flow` · `test_sales_invoice_void_cascade` ·
`test_sales_payment_input_integrity` · `test_official_sales_receipt` ·
`test_ws4_customer_dp` · `test_petty_cash_dual_control` ·
`test_petty_cash_daily_register` · `test_petty_cash_expense_slip` ·
`test_petty_cash_funding_voucher` · `test_kasbon_lifecycle` ·
`test_payroll_payment_integrity` · `test_payroll_report_outputs` ·
`test_no_negative_inventory` · `test_project_material_return` ·
`test_profit_loss_contract` · `test_tax_report_contract` ·
`test_report_policy` · `test_saldo_awal_money_contract` ·
`test_saldo_awal_cross_cutting_contract` · `test_wizard_handover` ·
`test_tutup_buku_ui_auth` · `test_phase6`.

## LAMPIRAN L3 — PETA KODE MENU ↔ BAB
| Kode | Menu | Bab |
|---|---|---|
| FIN-01..07, FIN-09 | Dasbor, Jurnal Umum, Riwayat, Saldo Awal, ImpEx, Struktur DB, Panduan, Tutup Buku | 5, 17–21, 37 |
| BNK-01..08 | Perbankan & Kas | 7–13 |
| PUR-02/04/05, OPS-02 | Pembelian, Hutang, PO, Penjualan | 14–16 |
| OPS-01, OPS-04/04A | Master Data Terpadu, Master COA | 22–23 |
| PAY-01..12 | Upah, Gaji, Kasbon, Master Pekerja | 24, 28–30, 35 |
| AST-01/02 | Aset Tetap | 25 |
| INV-01..04 | Persediaan | 26–27 |
| RAB-01 | Estimasi RAB | 31 |
| REP-01..09 | Laporan Keuangan | 32–34 |
| TAX-01, SYS-01..03 | Pajak, Backup, Audit Skema, Cabang | 4, 34, 36 |
| FIN-08 | Control Panel | 4 |

*Peta nomor dokumen (38 prefix): lihat `TEMUAN/01_PETA_PENOMORAN.md`.*

---

