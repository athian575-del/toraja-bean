# BUSINESS_DOC.md

## Bagian B1 — Gambaran Aplikasi
Aplikasi ini merupakan sistem manajemen keuangan, akuntansi, dan buku besar (General Ledger) komprehensif yang dirancang untuk mengelola berbagai aktivitas operasional bisnis. Secara fungsional, sistem ini memfasilitasi pencatatan transaksi harian, pemrosesan data perbankan (termasuk rekonsiliasi rekening koran), serta pengelolaan operasional sumber daya manusia seperti penggajian (payroll), upah pekerja mingguan, dan pencatatan kasbon. Data yang dikelola meliputi struktur bagan akun (Chart of Accounts/COA), profil karyawan, transaksi jurnal, laporan pajak, dan laporan saldo akhir yang diproses secara otomatis oleh mesin validasi aplikasi.

## Bagian B2 — Flow Bisnis / Logika Akuntansi

```text
CARA MEMBACA CHART INI:
  [ ]  = modul atau fitur aplikasi
  ( )  = aksi yang dilakukan pengguna atau sistem
  -->  = urutan proses
  ?    = titik keputusan (ya/tidak)

(Pengguna input Setup Master: COA, Pekerja)
        |
        v
(Pengguna input Transaksi: Bank/Payroll/Jurnal)
        |
        v
[Mesin Validasi & Aturan Bisnis]
        |
    ----+----
    |       |
  GAGAL   LULUS
    |       |
(Error)  [Posting ke Buku Besar / Database]
              |
              v
         [Update Saldo Akun / Kasbon Pekerja]
              |
              v
         [Laporan Tersedia (Buku Besar, Slip Gaji, dll)]
```

## Bagian B3 — Rekomendasi Urutan Input Awal

URUTAN SETUP AWAL:
1. **[Master Akun / COA (Chart of Accounts)]** — Karena seluruh transaksi finansial bermuara pada pencatatan akuntansi, bagan akun harus didaftarkan pertama kali agar sistem tahu ke mana mutasi dana dialokasikan.
   *Contoh data yang dibutuhkan:* Kode Akun, Nama Akun, Tipe Akun.

2. **[Data Master Pekerja & Relasi]** — Sebelum melakukan operasi payroll atau pencatatan kasbon, sistem membutuhkan profil individu atau grup pekerja yang valid.
   *Contoh data yang dibutuhkan:* Data Karyawan, Departemen, Grup.

3. **[Setup Akun Bank & Saldo Awal]** — Setelah struktur COA terbentuk, akun bank riil dan saldo awal tiap akun didaftarkan agar rekonsiliasi dan transaksi berjalan akurat sejak hari pertama.
   *Contoh data yang dibutuhkan:* Rekening Bank, Integrasi Saldo Awal.

AKIBAT JIKA URUTAN SALAH:
- Jika **[Transaksi Jurnal/Banking]** diisi sebelum **[Master Akun / COA]** → Validasi sistem akan menolak transaksi karena referensi kode akun tidak ditemukan (Error Dependensi COA).
- Jika **[Payroll / Kasbon]** diproses sebelum **[Data Master Pekerja]** → Transaksi penggajian gagal dikaitkan dan ditolak oleh sistem karena tidak adanya entitas penerima dana.

## Bagian B4 — Modul Mana yang Bisa Mulai Duluan

| Modul / Fitur              | Bisa dipakai tanpa modul lain? | Butuh apa dulu?             |
|----------------------------|--------------------------------|-----------------------------|
| Master Akun (COA)          | YA                             | —                           |
| Master Karyawan / Pekerja  | YA                             | —                           |
| Posting Jurnal (GL)        | TIDAK                          | Master Akun (COA)           |
| Banking / Rekonsiliasi     | TIDAK                          | Master Akun (COA)           |
| Payroll / Kasbon           | TIDAK                          | Master Karyawan, Master COA |
| Penyusunan Laporan         | TIDAK                          | Jurnal, COA                 |

## Bagian B5 — Prosedur Onboarding Instalasi Baru (The Golden Sequence)

Sejak implementasi protokol **"Blank Slate"** (Kanvas Kosong), aplikasi yang baru dipasang tidak memiliki identitas maupun data turunan. Implementor wajib membimbing *User* untuk melewati urutan berantai berikut tanpa melompat:

1. **Setup Identitas Node:** Mendeklarasikan aplikasi sebagai Kantor Pusat (Global) atau Cabang (Local). Jika dilewati, layar UI utama akan terkunci total.
2. **Setup Chart of Accounts (COA):** Pendaftaran master akun akuntansi. (Wajib pertama).
3. **Konfigurasi Akun Default (Control Panel):** Mengisi rujukan `settings` yang masih kosong (seperti akun kas bon, akun PPh21, akun persediaan barang).
4. **Pendaftaran Master Bank & Master Partner:** Menyediakan dompet (rekening) dan subjek transaksi (Vendor/Customer/Pekerja).
5. **Input Saldo Awal (Opening Balance):** Pemutakhiran posisi keuangan.
6. **GO-LIVE Operasional:** Modul transaksional seperti Impor Bank, Invoicing, dan Penggajian siap digunakan dengan jaminan keamanan data penuh.

## Bagian B6 — Konsekuensi Backend: Constraint & Mekanisme Penolakan (Panduan Implementor)

Jika *User* mencoba menginput data manual atau mengimpor data di luar prosedur di atas (misalnya langsung melakukan *Import Bank Statement* pada sistem yang baru menyala), berikut adalah panduan silang relasi dan aksi yang dilakukan *Backend*:

### 1. Pagar Mutlak: `PRAGMA foreign_keys = ON`
Sistem ini menganut aturan integritas tingkat rendah (SQLite). Backend **TIDAK** melakukan validasi manual pakai kode IF/ELSE. Backend murni "melempar" objek ke database, dan **Database Engine** akan secara brutal menolaknya jika ada pelanggaran.

### 2. Tabrakan Foreign Key pada COA
Setiap transaksi jurnal (`journal_lines`) dan pengaturan kas/bank (`bank_accounts`) bergantung pada satu nyawa: `coa_kode TEXT NOT NULL REFERENCES coa(kode)`.
- **Apa yang Backend lakukan saat gagal?**
  Jika transaksi dikirim namun COA belum disetup, SQLite melempar error *IntegrityError: FOREIGN KEY constraint failed*. Backend akan membungkusnya sebagai **HTTP 400 Bad Request** atau **HTTP 500 Internal Server Error**, dan operasi tersebut batal (*rollback*) sepenuhnya. Tidak ada satu baris pun data yang ditulis.
- **Tugas Implementor:** Pastikan *dropdown* pilihan akun pada UI dikunci atau diwajibkan, dan edukasi pengguna bahwa "Sistem tidak akan mengizinkan pencatatan uang jika tas (Bagan Akun) belum dibuat".

### 3. Ketergantungan Akun Default (System Settings)
Saat pengguna memposting Faktur Pembelian, sistem wajib membuat *Journal* otomatis untuk pajak PPN dan Hutang.
- **Apa yang Backend lakukan saat gagal?**
  Backend akan menarik nilai dari tabel `settings` (misalnya `akun_hutang_vendor`). Jika nilai ini masih *string* kosong `""` (karena implementor lupa melakukan Setup Tahap 3), skrip jurnal akan melempar *KeyError* atau melempar jurnal dengan `coa_kode = ""` yang otomatis ditolak (crash) oleh Foreign Key database.
- **Tugas Implementor:** Harus menyisir seluruh tab pada menu **Settings -> Accounting** dan memetakan setiap akun default (PPh, BPJS, HPP, UM) sebelum transaksi otomatis dieksekusi.

### 4. Pelacakan Traceability (Branch ID & Link 01)
Pada skema V2 (DBV-56), setiap entitas transaksional memiliki kolom mandatori `branch_id INTEGER NOT NULL`. 
- **Apa yang Backend lakukan?**
  Setiap *request* HTTP akan ditarik ID cabangnya secara otomatis oleh *Backend API* dan disematkan ke dalam rekaman transaksi. 
- **Tugas Implementor:** Implementor cukup memastikan di awal bahwa **Setup Node** berjalan sukses, sehingga identitas ini menempel abadi di database. Pengguna tidak perlu mengisi `branch_id` secara manual saat input transaksi; sistem mengambil alih tugas *fingerprinting* ini di belakang layar.

### 5. Prinsip Zero-Sum (Jurnal Keseimbangan)
Semua entri finansial yang bermuara ke *General Ledger* (`journal_lines`) diikat oleh hukum akuntansi ganda (*double-entry*).
- **Apa yang Backend lakukan?**
  Sebelum *commit* ke database, Backend menjumlahkan total Debit dan total Kredit dalam satu dokumen. Jika selisihnya tidak persis sama dengan `0`, transaksi ditolak seketika (*Balanced Journal Exception*). Tidak ada fitur "auto-balancing" atau pembulatan siluman.
- **Tugas Implementor:** Jika mengembangkan integrasi atau impor manual melalui API, pastikan skrip selalu mendistribusikan nilai hingga *balance*.

### 6. Isolasi Periode Finansial (Tutup Buku)
Aplikasi memiliki mekanisme *Period Lock* yang kedap air.
- **Apa yang Backend lakukan?**
  Meski *User* memiliki status Super Admin, jika transaksi yang diinput jatuh pada bulan yang sudah di- *lock* atau di luar tahun fiskal berjalan, Backend akan secara sepihak menggugurkan *request* tersebut dan menampilkan pesan penolakan *Out of Period/Locked*.
- **Tugas Implementor:** Jika pengguna mengeluh "kenapa tanggal ini tidak bisa disimpan?", pastikan memeriksa tabel `settings` (kolom `fiscal_year`) dan status bulan di tabel penguncian.

### 7. Enkapsulasi Mata Uang (Lowest Denomination Rule)
Tidak ada format pecahan (desimal/Float) dalam *database* saat merekam uang.
- **Apa yang Backend lakukan?**
  Semua uang disimpan dalam *Integer* (Cents/Sen) untuk menghindari kebocoran pembulatan presisi desimal *Float*. Jika pengguna mengetik `10.50` di layar, *Frontend* mengalikannya 100 sebelum mengirim ke *Backend*. Jika ada *API Endpoint* dipukul langsung dengan angka desimal, Pydantic (Backend validator) akan menolak tipe datanya.
- **Tugas Implementor:** Menjaga bahwa input massal (seperti impor CSV) harus selalu dikonversi ke nilai *Integer* murni tanpa titik.

### 8. Jejak Audit Paksa (Audit Trail)
- **Apa yang Backend lakukan?**
  Tanpa intervensi pengguna, setiap operasi sisip (INSERT) atau ubah (UPDATE) dicatat di `audit_log` dengan *timestamp*, *User ID*, dan asal Cabang. SQLite Trigger secara pasif mengawal gerbang ini dari belakang, menjamin tidak ada yang bisa memutasi data tanpa meninggalkan "sidik jari".

### 9. Kunci Wajib Penomoran (The Factory Prefix Guard)
Ini adalah jebakan (*trap*) terbesar bagi implementor pada instalasi baru. Meskipun COA, Rekening Bank, dan Identitas Node sudah dikonfigurasi sempurna, **Backend tetap akan menolak semua transaksi** (termasuk *Import Bank Statement*) jika kunci ini dilewati.
- **Apa yang Backend lakukan?**
  Setiap transaksi baru memanggil fungsi `generate_kode()`. Fungsi ini memiliki *guard* absolut: `validate_prefix_is_configured()`. Ia akan membandingkan *Prefix* penomoran di *database* dengan konfigurasi bawaan pabrik (`numbering_defaults.json`). Jika *Prefix* **belum diubah** dari bawaan pabrik (misal masih menggunakan "BS" untuk Bank Statement), Backend langsung menggagalkan transaksi dengan status HTTP 400: *"Konfigurasi penomoran masih menggunakan prefix bawaan pabrik..."*.
- **Tujuan dari Kunci Ini:** Karena aplikasi beroperasi pada arsitektur terdesentralisasi (Offline-to-Online), cabang tidak boleh memakai penomoran "BS-2606-0001" jika cabang lain juga memakainya. Kunci ini memaksa Implementor masuk ke menu **Settings -> Penomoran** dan mengubah *prefix* menjadi unik per cabang (contoh: `JKT-BS` atau `SBY-BS`) sebelum transaksi apa pun bisa diciptakan.
