# SOP Multi-Branch Local-First: Penomoran Node Server & Kepatuhan Prosedur Akuntansi

**Dokumen Kontrak:** Standar Operasional Prosedur (SOP) & Mitigasi Risiko Operasional ERP  
**Kategori:** Tata Kelola Arsitektur Multi-Cabang, Penomoran Dokumen, dan Integritas Pelaporan Keuangan  
**Referensi Terkait:** [docs/ADR_OFFLINE_BRANCH.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/ADR_OFFLINE_BRANCH.md), [docs/NODE_IDENTITY_SETUP.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/NODE_IDENTITY_SETUP.md), [core/numbering.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/numbering.py)

---

## 1. Latar Belakang & Topologi Arsitektur

Sistem ERP **coffee.co GL** dirancang untuk mendukung operasional multi-cabang yang kebal terhadap gangguan internet melalui arsitektur **Local-First dengan Node Server Cabang**.

### A. Topologi Fisik yang Ditetapkan
* **1 Kantor Cabang Fisik = 1 Node Server Lokal:** Menjalankan mesin backend FastAPI dan basis data SQLite lokal (`coffee.db`).
* **Workstation Cabang (PC Kasir, Admin, Gudang):** Berperan sebagai *thin client* (browser) yang terhubung ke Node Server Cabang melalui Jaringan Area Lokal (LAN / Wi-Fi Intranet toko).
* **Server Pusat (Cloud / HQ):** Menerima unggahan data transaksi dari masing-masing Node Server Cabang ketika koneksi internet aktif.

```text
[ Workstation 1 (Browser) ] ──┐
[ Workstation 2 (Browser) ] ──┼──(LAN/Intranet)──> [ 1 NODE SERVER CABANG ]
[ Workstation 3 (Browser) ] ──┘                    │ (FastAPI + SQLite Lokal)
                                                   │ - Memegang identitas current_branch_id
                                                   │ - Mengawal urutan sequence numbering lokal
                                                   │ - Menangani konkurensi antar workstation
                                                   ▼
                                            [ INTERNET AKTIF ]
                                                   │
                                                   ▼
                                          [ 1 SERVER PUSAT / CLOUD ]
                                            - Konsolidasi Jurnal & Pelaporan
                                            - Verifikasi keunikan transaksi global
```

### B. Larangan Mutlak: "Pure Desktop Local-First"
Dilarang keras memasang database SQLite mandiri pada tiap-tiap laptop/komputer kasir perorangan. Menjalankan banyak database di cabang yang sama akan memecah urutan sekuens atomik, memicu tabrakan nomor faktur (*primary key collision*), dan menghancurkan integritas pelaporan saat data diunggah ke Cloud.

---

## 2. Aturan Baku Penomoran Dokumen (Prefix Numbering Ketat)

### A. Struktur Primary Key Database
Di dalam skema database mutakhir ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py)), seluruh tabel header transaksi (`journal_header`, `sales_invoices`, `purchase_invoices`, `kasbon`, dll.) menggunakan kolom **`kode TEXT PRIMARY KEY NOT NULL`**.
Kolom `branch_id` hadir sebagai atribut data dan pemegang relasi hak akses, bukan sebagai komponen kunci primer komposit.

### B. Kewajiban Prefix Unik per Node Server
Agar tidak terjadi penolakan `UNIQUE constraint failed: [table].kode` saat data dari berbagai cabang disinkronkan ke Cloud, **setiap Node Server Cabang WAJIB mengonfigurasi prefix yang menyematkan kode cabang**.

* **Format Transaksi Standar:** `[KODE_CABANG]-[PREFIX_MODUL]-[YYMM]-[SEQ]`
* **Contoh Implementasi:**
  * Cabang Jakarta (ID `10001`): `JKT-PJ-2609-001`, `JKT-JRN-2609-001`, `JKT-KK-2609-001`
  * Cabang Surabaya (ID `10002`): `SBY-PJ-2609-001`, `SBY-JRN-2609-001`, `SBY-KK-2609-001`
  * Kantor Pusat (ID `10000`): `PST-PJ-2609-001`, `PST-JRN-2609-001`

### C. Satpam Sistem (Built-in Guardrail)
Sistem secara aktif memblokir pembuatan transaksi jika prefix belum dikonfigurasi. Berdasarkan [core/numbering.py baris 94–117](file:///c:/Users/athia/Documents/00CEPLOK%201/core/numbering.py#L94-L117), fungsi `validate_prefix_is_configured` akan melempar `HTTP 400` jika prefix masih menggunakan nilai bawaan pabrik (contoh: `PJ`, `JRN`, `KM` tanpa pembeda cabang).

---

## 3. Mitigasi 5 Cacat Kritis: Operasional & Kepatuhan Akuntansi Baku

Meskipun sistem penomoran prefix menyelesaikan bentrokan identitas teknis, operasional di lapangan wajib mematuhi 5 mitigasi prosedur baku berikut:

### 1. Masalah Pisah Batas (*Period Cut-Off Dilemma*)
* **Kepatuhan:** PSAK 1 (Penyajian Laporan Keuangan) & Standar Audit SA 500.
* **Risiko Riil:** Cabang offline selama beberapa hari di akhir bulan (misal 28–30 September). Pada 1 Oktober, Kantor Pusat melakukan **Tutup Buku Bulanan (Period Closing)** dan status periode `2026-09` di tabel `period_lock` menjadi `LOCKED`. Saat cabang online pada 3 Oktober, transaksi September dari cabang terancam ditolak atau merusak laporan keuangan September yang sudah ditandatangani.
* **Prosedur Mitigasi Baku:**
  1. Transaksi cabang yang tiba terlambat melintasi tanggal cut-off **tidak boleh ditolak mentah-mentah** yang menyebabkan kas/piutang hilang dari pencatatan.
  2. Transaksi tersebut diterima oleh sistem staging dan dialihkan pengakuannya secara akuntansi ke **Periode Berjalan (Bulan Berjalan)** melalui mekanisme *Adjustment Entry / Transaksi Penyesuaian*, dengan tetap mencatat tanggal fisik nota pada kolom keterangan dan audit trail.

### 2. Kepatuhan Faktur Pajak DJP (PER-03/PJ/2022 jo PER-11/PJ/2022)
* **Kepatuhan:** Regulasi PPN dan E-Faktur DJP.
* **Risiko Riil:** DJP mewajibkan Nomor Seri Faktur Pajak (NSFP) 16 digit terpusat. Cabang yang offline tidak boleh sembarangan membuat nomor faktur pajak sendiri atau membagi kuota NSFP secara serampangan yang memicu nomor faktur pajak bolong (*gap sequence*).
* **Prosedur Mitigasi Baku:**
  1. Nomor ber-prefix cabang (misal `SBY-PJ-2609-001`) difungsikan mutlak sebagai **Nomor Faktur Komersial (Commercial Invoice)**.
  2. Penerbitan Faktur Pajak resmi (E-Faktur DJP) disentralisasi di Kantor Pusat. Tim Pajak Pusat akan meng-generate NSFP resmi setelah data penjualan cabang tersinkronisasi ke Cloud.

### 3. Proteksi Hardware Node Server: Anti-SPOF (*Single Point of Failure*)
* **Risiko Riil:** Cabang tidak memiliki staf IT. Jika PC Server Cabang mati listrik, kabel LAN tersenggol, atau IP berubah akibat DHCP router toko, seluruh kasir cabang lumpuh.
* **Prosedur Mitigasi Baku:**
  1. **IP Statis Wajib:** PC Node Server Cabang wajib disetel menggunakan IP Lokal Statis permanen (contoh: `192.168.1.50`), bukan DHCP dinamis.
  2. **Dukungan Daya Cadangan:** PC Node Server Cabang wajib terhubung ke UPS (*Uninterruptible Power Supply*) minimal 600–1200 VA untuk mencegah database SQLite corrupt saat listrik padam mendadak.
  3. **Auto-Start Service:** Aplikasi FastAPI di server cabang dipasang sebagai Windows Service / Task Scheduler otomatis yang langsung aktif saat komputer dinyalakan tanpa perlu login manual.

### 4. Integritas Dokumen Fisik (*Paper Trail*) vs Transaksi Gagal Sync
* **Kepatuhan:** Pengendalian Internal COSO.
* **Risiko Riil:** Struk/nota komersial fisik sudah dicetak dan dibawa pulang oleh pembeli, namun saat disinkronkan ke Cloud, data ditolak karena ada master data yang tidak cocok di pusat.
* **Prosedur Mitigasi Baku:**
  1. Kertas fisik yang sudah keluar ke pelanggan adalah bukti hukum primer yang tidak bisa ditarik kembali.
  2. Jika terjadi kegagalan sinkronisasi, data tersebut masuk ke antrean `sync_rejection_log`. Admin Pusat wajib mereview dan melakukan *re-mapping* akun atau item di pusat, **BUKAN menghapus data cabang**.

### 5. Rekening Koran Antar-Kantor (*Inter-Office / R/K Accounts*)
* **Kepatuhan:** Standar Akuntansi Keuangan Entitas Privat (SAK EP) Bab 9.
* **Risiko Riil:** Transaksi pembayaran utang cabang yang dibayari langsung oleh Pusat, atau pengisian kas kecil cabang dari Pusat, menimbulkan saldo menggantung (*hanging balance*) jika cabang tidak menerima arus balik informasi pelunasan.
* **Prosedur Mitigasi Baku:**
  1. Menggunakan akun perantara **R/K Kantor Pusat** di buku cabang, dan **R/K Cabang** di buku pusat.
  2. Mengaktifkan sinkronisasi dua arah: data transaksi cabang naik ke pusat (*inbound*), dan status pelunasan dokumen turun dari pusat ke cabang (*outbound resolution*) sesuai ketentuan [docs/ADR_OFFLINE_BRANCH.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/ADR_OFFLINE_BRANCH.md).

---

## 4. Checklist Prosedur Deployment Cabang Baru

Sebelum sebuah kantor cabang baru dinyatakan siap beroperasi (*Go-Live*):

- [ ] **1. Setup Identitas Node:** Buka halaman setup node, pilih mode `LOCAL`, masukkan `branch_id` resmi (rentang `10001`–`99999`).
- [ ] **2. Konfigurasi Prefix:** Masuk ke Pengaturan $\rightarrow$ Penomoran, pastikan seluruh 38 entitas telah disematkan prefix cabang (contoh: `[KODE_CABANG]-[PREFIX]`).
- [ ] **3. Kunci IP Server:** Tetapkan IP statis pada adapter jaringan PC Server Cabang.
- [ ] **4. Uji Konektivitas LAN:** Buka browser dari PC Kasir dan PC Gudang, arahkan ke `http://[IP_STATIC_SERVER]:8000`, pastikan form login muncul normal.
- [ ] **5. Uji Coba Transaksi Perdana:** Input 1 transaksi kas masuk/jurnal percobaan untuk memastikan validasi `validate_prefix_is_configured` lolos.
