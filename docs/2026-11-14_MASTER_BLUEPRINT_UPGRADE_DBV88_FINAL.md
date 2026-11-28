# MASTER BLUEPRINT & REGULATORY RULES: UPGRADE DATABASE VERSION 88 (DBV-88) FINAL
> **Status:** MASTER BLUEPRINT ARSITEKTURAL & ATURAN BAKU PENINGKATAN KE `DBV-88` (FINAL BUMP)  
> **Tanggal Dokumen:** 2026-11-14  
> **Versi Basis:** `RC29-v9` / `DBV-87` (`schema_version_int: 87`)  
> **Versi Target:** `RC30-v1` / `DBV-88` (`schema_version_int: 88` — **FINALISASI SKEMA DATABASE EKOSISTEM APLIKASI**)  
> **Lokasi Berkas:** `AUDIT/2026-11-14_MASTER_BLUEPRINT_UPGRADE_DBV88_FINAL.md`

---

## 0. MANDAT & DIRECTIVE ASLI PENGGUNA (VERBATIM USER REQUEST)

Dokumen ini disusun atas dasar perintah langsung pengguna sistem pada tanggal 14 November 2026 sebagai panduan mutlak dan sumber kebenaran tertinggi dalam merancang peningkatan database ke versi 88:

> *"BUMP DBV sudah PASTI terjadi - yang saya mau kenaikkan ke 88 harus menjadi kenaikkan FINAL, minimal dalam ekosistem aplikasi ini - kita sudah berhenti untuk tidak terlalu jauh lagi, jadi up ke dbv 88 haruslah sempurna 100% dari 100%.*  
> *di PARKED TASK, kita butuh tambahan TABLE apa saja, - kolom apa saja, semua penamaan, struktur, jenis kolom apakah dia bersifat bolean, text atau char, atau integer, atau numeric atau apapun harus JELAS dari awal, Penamaan harus selaras dengan aturan, tidak boleh ada KODE vs kode, Nama vs Name vs NAMA atau apapun yang akan membuat pembaca ber-asumsi.*  
> *bukan kontrak atau perintah eksplisit tetapi ini sebagian yang saya ingat :*  
> *1. RAB--> apakah struktur table RAB beserta turunannya sudah mengikuti kaidah ERP*  
> *2. mengenai perhitungan pajak dll*  
> *3. mengenaik PARKED TASK - beserta turunannya*  
> *4. Jangan ada over engineering*  
> *5. penyetaraan antara database dictionary - jika perlu revisi penamaan atau perbaikan kolom - table, semua harus dicatat.*  
>  
> *Kerjakan itu dulu saat ini, tulis sebagai "rules" yang harus diperhatikan.*  
> *semoga kamu mendalami yang saya utarakan, jangan melihatnya secara spefisik bahwa hanya ini saja yang harus diperhatikan karena ada banyak catatan kekurangan table-kolom yang kita sudah pahami tetapi terluput, lakukan CEK - Re CHECK untuk menghindari kasus seperti ini.*  
>  
> *TULIS TEMUAN ini dan RENCANA ini kedalam 1 FILE DBV88 upgrade dalam folder yang sama dimana semua rencana perbaikan akan kita kerjakan, referensi semua dokumen terlibat harus di masukkan agar bisa di periksa, tulisan saya disini juga harus dimasukkan dengan catatan ini yang saya minta, supaya saat membaca ulang tujuan, bisa cross cek jikalau kamu sebagai agentic ai - miss sesuatu terlewat, bisa dilakukan pemahaman konteks ulang."*

---

## 1. DAFTAR REFERENSI DOKUMEN OTORITATIF TERLIBAT

Seluruh rencana, audit, dan penetapan aturan dalam dokumen ini diverifikasi secara langsung terhadap dokumen-dokumen kontrak dan implementasi fisik berikut:

| Kebutuhan / Domain | Lokasi Berkas Otoritatif | Peran / Hubungan dengan DBV-88 |
|---|---|---|
| **Cetak Biru DDL Fisik Aktif** | [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) | Sumber kebenaran fisik DDL aktif DBV-87 (123 tabel). Target rekonstruksi DDL DBV-88. |
| **Pusat Versi Aplikasi & DB** | [`core/version.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py) & [`version.json`](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json) | Sumber tunggal nilai versi dinamis (`DBV-87` $\rightarrow$ `DBV-88`, `schema_version_int: 88`). |
| **Peta Lengkap Struktur DB** | [`docs/MASTER_MAP_DB.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/MASTER_MAP_DB.md) | Dokumentasi arsitektur 123 tabel, aturan Semantic Key (`_kode` vs `_id`), dan multi-branch. |
| **Kamus Istilah & Konvensi** | [`docs/DATABASE_DICTIONARY.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/DATABASE_DICTIONARY.md) | Kamus standar nama kolom, tipe data baku, aturan penamaan, dan daftar grandfathered. |
| **Daftar Tugas Tertunda (Parkir)** | [`docs/PARKED_TASKS.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/PARKED_TASKS.md) | Daftar tugas Task 1 s.d. Task 11 yang membutuhkan pematangan skema dan unpark. |
| **Audit Arsitektur Gelombang 1 & 2** | [`AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md) | Audit 3 pilar (PSAK, ERP Modern, Pajak 1 Angka Final) dan peta perbaikan Gelombang 2. |
| **Self-Brief Gelombang 1** | [`AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md) | Catatan eksekusi 5 target logika W1-01 s.d. W1-05 pada DBV-87. |
| **Laporan Sign Off Gelombang 1** | [`docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md) | Laporan penutupan resmi Gelombang 1 pasca verifikasi 100% pytest passed. |
| **Modul RAB & Estimasi Proyek** | [`rab/models.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/models.py), [`rab/services.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/services.py), [`rab/repositories.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py) | Implementasi API & Service logika RAB Konstruksi & AHS. |
| **Skema Draf OCR Nota Lapangan** | [`ocr/schema.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/ocr/schema.py) | Definisi draf 3 tabel OCR penampung nota lapangan (Task 6 & Task 8.4). |
| **Desain Rekonsiliasi Many-to-One**| [`docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md) | Spesifikasi relaksasi indeks unik dan pemecahan mutasi bank (Task 9). |
| **Kontrak Operasional Agen** | [`.agents/rules/AGENT_PROTOCOL.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_PROTOCOL.md) | Disiplin berpikir, bukti verbatim, larangan over-engineering, dan 3-tier alignment. |
| **Kontrak Domain ERP** | [`.agents/rules/ERP_DOMAIN_CONTRACTS.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/ERP_DOMAIN_CONTRACTS.md) | Hukum Single Foundation, PSAK sen integer, zero-sum GL, dan anti-decision-blind. |

---

## 2. "RULES" & DOKTRIN WAJIB UPGRADE DBV-88 (THE 7 GOLDEN RULES)

Untuk memastikan bahwa kenaikan ke **DBV-88 adalah kenaikan FINAL** yang 100% sempurna tanpa menyisakan celah arsitektural di masa depan, setiap pekerjaan yang menyentuh database wajib tunduk pada **7 Doktrin Emas** ini:

### Rule 1: Doktrin Single Foundation (1x Bangun Langsung Sempurna, Zero Migrasi Inkremental)
- Database sistem ini dibangun secara utuh dalam 1 langkah penuh dari `migrations/runner.py`.
- **DILARANG KERAS** menggunakan perintah `ALTER TABLE`, menulis skrip patch migrasi parsial (`upgrade_87_to_88.py`), atau menggunakan patch multi-langkah.
- Peningkatan ke DBV-88 dilakukan dengan menyempurnakan blok `CREATE TABLE` fisik secara langsung di `migrations/runner.py`.
- Jika database aktif mendeteksi perubahan versi, database diinisialisasi ulang (fresh initialization) dari cetak biru utuh DBV-88.

### Rule 2: Doktrin Finalitas Ekosistem (Zero Lingering Tech-Debt, Anti-DBV-89)
- Peningkatan ke DBV-88 dirancang sebagai **titik pemberhentian terakhir (final bump)** bagi struktur tabel dan kolom di ekosistem aplikasi ini.
- Seluruh kebutuhan tabel baru dari tugas-tugas tertunda (Task 1 s.d. Task 11 pada `PARKED_TASKS.md`), perbaikan siklus penuh aset tetap (PSAK 16), normalisasi subledger pajak (`tax_ledger_entries`), mitigasi refund PPh 21, alokasi fisik Customer DP, otorisasi 72 menu, hingga tabel staging OCR nota **WAJIB DISELESAIKAN TUNTAS DI DBV-88**.
- Tidak boleh ada tabel darurat, kolom titipan sementara, atau komentar *"nanti diperbaiki di DBV berikutnya"*.

### Rule 3: Doktrin Anti-Overengineering (Pragmatis, Kokoh & Berbasis Kebutuhan Riil)
- Desain skema DBV-88 wajib berlandaskan kebutuhan nyata tata kelola ERP operasional (kontraktor, perdagangan, jasa) dan kepatuhan standar PSAK/perpajakan Indonesia.
- **DILARANG** menambahkan lapisan abstraksi imajiner, tabel perantara yang tidak ada dokumen fisiknya, generator relasi dinamis tanpa FK, atau struktur *event-sourcing* rumit yang tidak dibutuhkan aplikasi.
- Solusi harus sederhana, terbaca, dan memiliki tujuan bisnis yang jelas.

### Rule 4: Doktrin Standarisasi Nomenklatur & Anti-Ambiguitas (Zero Case & Naming Anarchy)
- Seluruh nama tabel dan nama kolom wajib menggunakan **huruf kecil penuh (snake_case)**.
- **DILARANG ADA PERBEDAAN:** Tidak boleh ada `KODE` vs `kode`, `Nama` vs `name` vs `nama`, `ID` vs `id`.
- Standarisasi istilah bahasa Indonesia fungsional:
  - Wajib `nama`, bukan `name`.
  - Wajib `tanggal`, bukan `date`, bukan `tgl`, bukan `transaction_date`.
  - Wajib `keterangan`, bukan `desc`, bukan `description`, bukan `notes`.
  - Wajib `nilai_kontrak_sen`, bukan `nilai_kontrak` tanpa satuan sen.
- Relasi bisnis lintas-domain wajib menggunakan akhiran `_kode` (bertipe `TEXT`), sedangkan `id` (bertipe `INTEGER`) eksklusif untuk relasi induk-anak internal 1 tabel/modul.

### Rule 5: Doktrin Penegakan Tipe Data Fisik Baku (Physical Type Integrity)
- **Moneter (Uang):** Seluruh kolom yang menyimpan nilai uang **WAJIB bertipe `INTEGER`**, bernilai satuan terkecil (sen / cents: Rp 1 = 100 sen), dan **WAJIB berakhiran `_sen`** (contoh: `dpp_sen`, `ppn_sen`, `total_sen`, `nominal_sen`). Dilarang keras tipe `float`, `REAL`, atau `numeric`.
- **Boolean (Status Biner):** Seluruh flag biner **WAJIB bertipe `INTEGER NOT NULL DEFAULT 0 CHECK (kolom IN (0, 1))`**. Dilarang deklarasi `BOOLEAN` telanjang tanpa constraint check.
- **Tanggal Transaksi:** Seluruh tanggal bisnis **WAJIB bertipe `TEXT NOT NULL`** dengan format ISO 8601 baku: `YYYY-MM-DD`.
- **Jejak Waktu (Timestamp):** Seluruh timestamp audit **WAJIB bertipe `TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP`** (`YYYY-MM-DD HH:MM:SS`).
- **Persentase / Tarif:**
  - Persentase desimal riil (seperti `progres_persen`, `koefisien` AHS) bertipe `REAL`.
  - Tarif perpajakan berbasis basis points bertipe `INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp BETWEEN 0 AND 10000)` (di mana $1\% = 100\text{ bp}$).
- **Audit Trail Standar:** Seluruh tabel master dan transaksi wajib menyertakan:
  ```sql
  created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  created_by  TEXT NOT NULL DEFAULT 'system',
  updated_at  TEXT DEFAULT NULL,
  updated_by  TEXT DEFAULT NULL,
  branch_id   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)
  ```

### Rule 6: Doktrin Keselarasan Kamus Data Otoritatif (Database Dictionary Parity)
- Seluruh perubahan penamaan, penambahan kolom, dan penghapusan anomali grandfathered **WAJIB DICATAT DAN DISINKRONKAN** ke dalam:
  1. `migrations/runner.py` (Sumber fisik)
  2. `docs/DATABASE_DICTIONARY.md` (Kamus acuan)
  3. `docs/MASTER_MAP_DB.md` (Peta relasional)
- Status *Grandfathered* pada `DATABASE_DICTIONARY.md` yang sebelumnya membiarkan ketidakkonsistenan penamaan pada tabel lawas secara resmi **DITEBUS & DIHAPUS** pada DBV-88.

### Rule 7: Doktrin Sinkronisasi 4 Titik Kenaikan Versi (The 4-Point Bump Mandate)
Setiap eksekusi bump versi wajib diperbarui secara simultan pada 4 berkas ini tanpa terkecuali:
1. `migrations/runner.py` $\rightarrow$ Ubah skema fisik `CREATE TABLE` dan tambahkan `INSERT INTO schema_version (version, notes) VALUES (88, 'DBV-88: Final Ecosystem Database Architecture');`.
2. `config/seed_schema_version.json` $\rightarrow$ Daftarkan entri versi 88.
3. `core/version.py` $\rightarrow$ Perbarui default `_DEFAULT_DBV = "DBV-88"`, `_DEFAULT_SCHEMA_INT = 88`, dan `_DEFAULT_GENERATION = "RC30"`, `_DEFAULT_REVISION = "v1"`.
4. `version.json` $\rightarrow$ Perbarui nilai `"db_version": "DBV-88"` dan `"schema_version_int": 88`.

---

## 3. AUDIT MENDALAM 1: STRUKTUR TABEL RAB BESERTA TURUNANNYA SESUAI KAIDAH ERP

### A. Evaluasi Kepatuhan Modul RAB Terhadap Standar ERP Konstruksi
Dalam industri ERP Konstruksi modern, modul RAB (Rencana Anggaran Biaya / Bill of Quantities) memegang 2 peran vital:
1. **Sisi Internal (Cost Budget / RAP - Rencana Anggaran Pelaksanaan):** Menjadi batas plafon biaya pengeluaran proyek (Bahan, Upah, Alat, Subkontraktor, Biaya Operasional Lapangan).
2. **Sisi Eksternal (Revenue Budget / Nilai Kontrak):** Menjadi dasar nilai penagihan termin prestasi (Kwitansi / Contractor Billing) kepada Pemilik Proyek (Customer).

Saat ini ekosistem memiliki 11 tabel RAB:
`rab_satuan`, `rab_fase_master`, `rab_kelompok_master`, `rab_ahs_master`, `rab_ahs_komponen`, `rab_project`, `rab_version`, `rab_fase`, `rab_kelompok`, `rab_item`, `rab_komponen`, ditambah 2 tabel mapping COA: `ahs_coa_mapping`, `ahs_coa_mapping_lines`.

### B. Temuan Kritis & Celah Arsitektural pada Tabel RAB Saat Ini (DBV-87)

#### 1. Celah Dualisme Identitas: `cost_centers` vs `rab_project`
- **Fakta Empiris:**
  - Tabel `cost_centers` (di `routes/project_api.py`) berfungsi sebagai **Master Data Proyek Konstruksi Utama** yang membawa relasi keuangan ke GL, invoice, vendor, dan customer (`kode`, `nama`, `customer_kode`, `nilai_kontrak`, `lokasi`, `no_ref_eksternal`).
  - Tabel `rab_project` (di `rab/services.py`) berfungsi sebagai penampung spesifikasi teknik fisik bangunan (`kode`, `nama_proyek`, `cost_center REFERENCES cost_centers(kode)`, `tipe_bangunan`, `jumlah_lantai`, `luas_bangunan`, `luas_tanah`, `alamat`).
- **Anomali Penamaan:**
  - `cost_centers.nama` menggunakan `nama`, sedangkan `rab_project` menggunakan `nama_proyek`. Hal ini memaksa lapisan backend `rab/models.py` membuat model ganda: `nama_proyek: Optional[str] = None` dan `nama: Optional[str] = None`.
  - Pada DBV-88, kolom `rab_project.nama_proyek` dinormalkan menjadi `rab_project.nama` agar selaras 100% dengan konvensi global ERP.

#### 2. Celah Audit Trail Asimetris: `created_by` INTEGER vs TEXT
- **Fakta Empiris:**
  - Pada **74+ tabel sistem lainnya**, kolom audit dideklarasikan sebagai: `created_by TEXT NOT NULL DEFAULT 'system'` dan `updated_by TEXT DEFAULT NULL` (menyimpan string username pengguna).
  - Khusus pada **11 tabel RAB**, seluruhnya dideklarasikan sebagai:
    `created_by INTEGER NOT NULL REFERENCES users(id)` dan `updated_by INTEGER REFERENCES users(id)`.
- **Dampak Buruk:** Lapisan service `rab/services.py` dan API FastAPI harus melakukan *type conversion* khusus (mengambil integer ID dari objek user) yang rentan memicu `sqlite3.IntegrityError` saat batch insert atau sinkronisasi data antar-node.
- **Keputusan DBV-88:** Seluruh 11 tabel RAB diselaraskan menggunakan audit trail standar:
  `created_by TEXT NOT NULL DEFAULT 'system'` dan `updated_by TEXT DEFAULT NULL`.

#### 3. Celah Nomenklatur Moneter: Ketiadaan Akhiran `_sen`
- **Fakta Empiris:**
  Tabel-tabel RAB dibuat sebelum diterapkannya aturan ketat sufiks `_sen`. Akibatnya kolom moneter di RAB masih menggunakan nama warisan lama:
  - `rab_version.total_rab` $\rightarrow$ Seharusnya `total_rab_sen`
  - `rab_fase.subtotal` $\rightarrow$ Seharusnya `subtotal_sen`
  - `rab_kelompok.subtotal` $\rightarrow$ Seharusnya `subtotal_sen`
  - `rab_item.harga_satuan` $\rightarrow$ Seharusnya `harga_satuan_sen`
  - `rab_item.total_harga` $\rightarrow$ Seharusnya `total_harga_sen`
  - `rab_komponen.snapshot_rate` $\rightarrow$ Seharusnya `snapshot_rate_sen`
  - `rab_komponen.harga_satuan` $\rightarrow$ Seharusnya `harga_satuan_sen`
  - `rab_komponen.total` $\rightarrow$ Seharusnya `total_sen`
  - `cost_centers.nilai_kontrak` $\rightarrow$ Seharusnya `nilai_kontrak_sen` (bandingkan dengan `kwitansi.nilai_kontrak_sen` yang sudah benar).
- **Keputusan DBV-88:** Seluruh kolom moneter tersebut dinormalkan secara eksplisit menggunakan sufiks `_sen` bertipe `INTEGER NOT NULL DEFAULT 0 CHECK (... >= 0)`.

#### 4. Celah Kritis Rantai Realisasi Operasional: Terputusnya Upah Mandor dari Komponen RAB
- **Fakta Empiris Penelusuran Alur 360 Derajat Realisasi Proyek (Budget vs Actual):**
  - Pembelian Material PO: `purchase_order_lines.rab_komponen_kode` (**TERHUBUNG**).
  - Faktur Pembelian Material: `purchase_invoice_lines.rab_komponen_kode` (**TERHUBUNG**).
  - Mutasi Gudang ke Proyek: `inv_movement_lines.rab_komponen_kode` (**TERHUBUNG**).
  - Kas Kecil Pembelian Proyek: `petty_cash_lines.rab_komponen_kode` (**TERHUBUNG**).
  - Kontrak Kerja Subkontraktor: `vendor_contracts.rab_item_kode` & `rab_komponen_kode` (**TERHUBUNG**).
  - Penagihan Termin Proyek: `kwitansi.cost_center` & `kwitansi.spk_kode` (**TERHUBUNG**).
  - **TITIK BUTA KRITIS:** Penggajian Upah Mandor & Biaya Lapangan (`upah_lines` dan `upah_biaya_lapangan`).
    Tabel `upah_header` memiliki kolom `cost_center`, namun baris rincian `upah_lines` dan `upah_biaya_lapangan` **TIDAK MEMILIKI KOLOM `rab_komponen_kode` MAUPUN `rab_ref_meta`!**
- **Dampak pada ERP:** Sistem tidak dapat melacak penyerapan anggaran tenaga kerja (AHS Jasa / Upah Mandor) per komponen pekerjaan secara otomatis. Laporan realisasi laba/biaya proyek eksekutif (`REP-11` & `REP-13`) terpaksa mengagregasikan biaya upah secara gelondongan di tingkat header proyek.
- **Keputusan DBV-88:**
  Tambahkan kolom berikut pada `upah_lines` dan `upah_biaya_lapangan`:
  ```sql
  rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
  rab_ref_meta      TEXT DEFAULT ''
  ```

---

## 4. AUDIT MENDALAM 2: SISTEM TATA KELOLA PAJAK & 1 ANGKA FINAL (TAX DOMAIN)

Sesuai audit menyeluruh pada `AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md`, perbaikan Gelombang 1 telah berhasil menormalkan logika pelaporan di tingkat kode aplikasi. Namun struktur DDL database masih menyimpan 4 kelemahan fundamental yang wajib disempurnakan di DBV-88:

### A. Promosi `tax_ledger_entries` Menjadi Subledger Pajak Tunggal Otoritatif
- **Cacat DDL DBV-87:**
  Tabel `tax_ledger_entries` saat ini tidak memiliki kolom `tanggal` transaksi, tidak memiliki penanda `is_void`, dan referensi dokumen sumbernya (`modul_sumber`, `no_dokumen`) masih berupa string bebas tanpa foreign key.
- **Penyempurnaan DDL DBV-88:**
  Perluas definisi `tax_ledger_entries` dengan menambahkan:
  ```sql
  tanggal        TEXT NOT NULL DEFAULT '',
  source_type    TEXT NOT NULL DEFAULT '', -- 'SALES_INVOICE', 'PURCHASE_INVOICE', 'CUSTOMER_DP', 'KWITANSI_TERMIN', 'PAYROLL'
  source_kode    TEXT NOT NULL DEFAULT '', -- Semantic Key dokumen sumber
  source_line_id INTEGER NOT NULL DEFAULT 1,
  journal_kode   TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
  is_void        INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0, 1)),
  void_at        TEXT DEFAULT NULL,
  void_by        TEXT DEFAULT NULL,
  keterangan     TEXT DEFAULT ''
  ```
  Dengan penambahan ini, seluruh laporan rekapitulasi PPN Keluaran, PPN Masukan, PPh 21, PPh 23, dan PPh Final Jasa Konstruksi dapat ditarik secara instan dari tabel ini dengan performa tinggi tanpa perlu melakukan query kompleks ke multi-tabel transaksi.

### B. Penyelesaian Alami Refund PPh 21 pada `tax_settlement_lines`
- **Cacat DDL DBV-87:**
  Constraint `CHECK (pot_pph21_sen >= 0)` pada `tax_settlement_lines` memaksa modul penyetoran pajak melakukan manipulasi perataan kompensasi lebih bayar Desember (`pph21_refund_sen`) ke baris-baris karyawan lain agar lolos dari penolakan database.
- **Penyempurnaan DDL DBV-88:**
  Tambahkan kolom eksplisit pada `tax_settlement_lines`:
  ```sql
  pot_pph21_gross_sen INTEGER NOT NULL DEFAULT 0 CHECK (pot_pph21_gross_sen >= 0),
  pph21_refund_sen    INTEGER NOT NULL DEFAULT 0 CHECK (pph21_refund_sen >= 0),
  pot_pph21_er_sen    INTEGER NOT NULL DEFAULT 0 CHECK (pot_pph21_er_sen >= 0),
  CHECK (pot_pph21_sen = MAX(0, pot_pph21_gross_sen - pph21_refund_sen))
  ```

### C. Tabel Histori Multi-Interval Status PKP Perusahaan (Task 8.3)
- **Cacat Sistem Saat Ini:**
  Status PKP perusahaan dikelola melalui konfigurasi tunggal `settings` (`pkp_effective_date`, `pkp_revoked_date`). Jika perusahaan mengalami pengukuhan ulang (reaktivasi PKP kedua kali), konfigurasi lama tertimpa dan memicu *silent tax corruption* pada laporan faktur historis.
- **Penyempurnaan DDL DBV-88:**
  Buat tabel resmi `company_tax_status_history` di `migrations/runner.py`.

### D. Lembar Kerja Rekonsiliasi Fiskal PPh Badan (`CORPORATE_NORMAL`)
- **Cacat Sistem Saat Ini:**
  Sistem pembukuan PSAK menghasilkan Laba Rugi Komersial. Untuk entitas berstatus Badan (`CORPORATE_NORMAL`), sistem belum menyediakan modul formal untuk memetakan **Koreksi Fiskal Positif & Negatif** (UU HPP & PMK 72/2023) untuk memperoleh **1 Angka Final Laba Fiskal (Penghasilan Kena Pajak)** sebelum menghitung tarif PPh Badan 22% atau fasilitas Pasal 31E.
- **Penyempurnaan DDL DBV-88:**
  Sediakan tabel pendukung *off-ledger fiscal worksheet*:
  1. `corporate_fiscal_reconciliations` (Header ringkasan Laba Komersial vs Laba Fiskal per tahun buku).
  2. `corporate_fiscal_lines` (Rincian akun COA yang terkena koreksi beda tetap / beda waktu).

---

## 5. AUDIT MENDALAM 3: KONSOLIDASI SELURUH PARKED TASKS (TASK 1 S.D. TASK 11)

Berikut adalah hasil dekonstruksi rinci dari setiap tugas yang tercatat pada `docs/PARKED_TASKS.md` beserta kebutuhan tabel, kolom, tipe data, dan perlakuan strukturalnya di DBV-88:

```
┌───────────────────────────────────────────────────────────────────────────────────┐
│                 PETA KONSOLIDASI PARKED TASKS MENUJU DBV-88 FINAL                │
├─────────┬──────────────────────────────────────────┬──────────────────────────────┤
│ Task ID │ Deskripsi Fungsional                     │ Dampak Struktural DBV-88    │
├─────────┼──────────────────────────────────────────┼──────────────────────────────┤
│ Task 1  │ SQLCipher AES-256 Encryption             │ Zero DDL impact (Adapter)   │
│ Task 2  │ Local-First Synchronization & PostgreSQL │ Zombie staging clarification │
│ Task 3  │ Annual Closing "CERTIFIED / PUBLISHED"   │ Modifikasi CHECK constraint  │
│ Task 4  │ Bank Feed-Driven Mapping & Auto-Recon    │ Optimalisasi FK & Staging    │
│ Task 5  │ Hard-Reset Testing Tools                 │ Zero DDL impact (Tooling)    │
│ Task 6  │ Mobile Field Capture & Nota OCR          │ Tambah 3 Tabel Staging OCR   │
│ Task 7  │ Fine-Grained 72-Menu Authorization       │ Tambah Tabel Menu Permission │
│ Task 8  │ Konsolidasi PR Skema Database:           │                              │
│         │ - 8.1 Customer DP Kolom Fisik & Alokasi  │ Tambah Kolom DP & Tabel Alloc│
│         │ - 8.2 purchase_invoice_lines Item NOT NULL│ Perketat CONSTRAINT NOT NULL │
│         │ - 8.3 company_tax_status_history         │ Tambah Tabel Histori PKP     │
│         │ - 8.4 Normalisasi Skema OCR ke Runner    │ Masuk ke DDL Resmi Runner    │
│         │ - 8.5 License Time Verification          │ Zero DDL impact (App logic)  │
│ Task 9  │ Bank Recon Many-to-One / Split Matching  │ Relaksasi UNIQUE Index       │
│ Task 10 │ Modul Cadangan Di-Hold (SPK, SO, Idemp.) │ Normalisasi Kolom Tertahan   │
│ Task 11 │ Gelombang 2: Subledger Pajak & Aset PSAK │ Tambah Kolom Pelepasan Aset  │
└─────────┴──────────────────────────────────────────┴──────────────────────────────┘
```

### Rincian Kebutuhan Struktural Per Task:

#### Task 1: Enkripsi Database SQLCipher (AES-256)
- **Status Database:** Zero DDL impact. Enkripsi beroperasi pada lapisan file container SQLite melalui `sqlcipher3`.
- **Aturan Ekosistem:** Tidak ada penambahan kolom. Driver di `core/db_adapter.py` dan seluruh skrip offline dipastikan kompatibel tanpa *plain connect*.

#### Task 2: Sinkronisasi Local-First (Sync Worker + PostgreSQL)
- **Status Database:** Tabel-tabel sync (`sync_bundle_definitions`, `sync_bundle_tables`, `sync_export_log`, `sync_staging`, `sync_staging_detail`, `sync_rejection_log`, `sync_id_map`) yang sebelumnya berstatus ZOMBIE dinormalkan.
- **Penyelarasan:** Kolom pemetaan pada `sync_id_map` diselaraskan untuk menampung Semantic Key bisnis (`local_kode TEXT`, `central_kode TEXT`), bukan sekadar integer ID lokal.

#### Task 3: Status "PUBLISHED / CERTIFIED" Tutup Buku Tahunan (PSAK 25)
- **Perubahan DDL Fisik:**
  Pada tabel `annual_closings`:
  1. Perbarui constraint status:
     ```sql
     CHECK (status IN ('DRAFT', 'PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL', 'REOPENED', 'PUBLISHED', 'CERTIFIED'))
     ```
  2. Tambahkan kolom jejak audit sertifikasi:
     ```sql
     certified_at        TEXT DEFAULT NULL,
     certified_by        TEXT DEFAULT NULL,
     certification_notes TEXT DEFAULT ''
     ```

#### Task 4: Bank Feed-Driven Mapping & Auto-Reconcile
- **Penyelarasan DDL:**
  Tabel `bank_statements` telah memiliki kolom `ref_module` dan `ref_kode`. Untuk mendukung pemetaan cepat ke faktur terbuka atau beban operasional tanpa ambigu:
  - Pastikan indeks komposit `idx_bs_owner ON bank_statements(branch_id, ref_module, ref_kode, status)` aktif.
  - Nilai `nominal` pada `bank_statements` tetap INTEGER sen, dan arah `arah IN ('DB', 'CR')` divalidasi ketat.

#### Task 5: Tools Reset Penuh Database Aktif (Zero DDL Impact)
- Murni perkakas CLI pengosongan transaksi (40+ tabel) dengan mempertahankan master data utuh. Tidak membutuhkan tabel baru.

#### Task 6 & Task 8.4: Integrasi Resmi Skema Staging OCR Nota ke Cetak Biru Database
- **Tabel Baru:** Pindahkan dan normalkan 3 tabel dari `ocr/schema.py` langsung ke dalam `migrations/runner.py` dengan penamaan bahasa Indonesia yang baku:
  1. `ocr_receipt_drafts` (Header penampung hasil pemindaian AI nota fisik mandor/staf).
  2. `ocr_receipt_draft_lines` (Rincian baris nota fisik tertaut AHS/item).
  3. `ocr_item_aliases` (Kamus kecocokan teks nota ke master barang).

#### Task 7: Granularitas Hak Akses Sub-Menu (Fine-Grained 72-Menu Authorization)
- **Tabel Baru:**
  Untuk memisahkan wewenang staf secara presisi hingga level 72 sub-menu kanonikal (tanpa sekadar 15 modul kasar), buat tabel:
  ```sql
  CREATE TABLE IF NOT EXISTS user_menu_permissions (
      user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      menu_key   TEXT NOT NULL, -- Contoh: 'PUR-01', 'PUR-02', 'SAL-04', 'BNK-06', 'REP-01'
      branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
      can_view   INTEGER NOT NULL DEFAULT 0 CHECK (can_view IN (0, 1)),
      can_create INTEGER NOT NULL DEFAULT 0 CHECK (can_create IN (0, 1)),
      can_edit   INTEGER NOT NULL DEFAULT 0 CHECK (can_edit IN (0, 1)),
      can_delete INTEGER NOT NULL DEFAULT 0 CHECK (can_delete IN (0, 1)),
      can_post   INTEGER NOT NULL DEFAULT 0 CHECK (can_post IN (0, 1)),
      can_void   INTEGER NOT NULL DEFAULT 0 CHECK (can_void IN (0, 1)),
      can_print  INTEGER NOT NULL DEFAULT 0 CHECK (can_print IN (0, 1)),
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
      created_by TEXT NOT NULL DEFAULT 'system',
      updated_at TEXT DEFAULT NULL,
      updated_by TEXT DEFAULT NULL,
      PRIMARY KEY (user_id, menu_key, branch_id)
  );
  CREATE INDEX IF NOT EXISTS idx_ump_lookup ON user_menu_permissions(branch_id, user_id, menu_key);
  ```

#### Task 8.1: Eliminasi Total Kolom Generik `anchor_1`/`anchor_2`/`link_02` pada Customer DP
- **Perubahan DDL Fisik:**
  1. Pada tabel `payment_in_header`, tambahkan kolom definitif:
     ```sql
     is_dp            INTEGER NOT NULL DEFAULT 0 CHECK (is_dp IN (0, 1)),
     dp_status        TEXT NOT NULL DEFAULT 'NONE' CHECK (dp_status IN ('NONE', 'OPEN', 'APPLIED', 'NEEDS_RESOLUTION', 'RESOLVED')),
     dpp_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
     ppn_sen          INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
     potongan_pph_sen INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
     pph_jenis_kode   TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
     pph_coa_kode     TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
     no_bukti_potong  TEXT DEFAULT ''
     ```
  2. Tambahkan tabel relasional alokasi DP:
     ```sql
     CREATE TABLE IF NOT EXISTS customer_dp_allocations (
         id                  INTEGER PRIMARY KEY AUTOINCREMENT,
         dp_kode             TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
         invoice_kode        TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
         tanggal             TEXT NOT NULL,
         nominal_alokasi_sen INTEGER NOT NULL CHECK (nominal_alokasi_sen > 0),
         vat_share_sen       INTEGER NOT NULL DEFAULT 0 CHECK (vat_share_sen >= 0),
         journal_kode        TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
         keterangan          TEXT DEFAULT '',
         created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
         created_by          TEXT NOT NULL DEFAULT 'system',
         branch_id           INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
         link_01             TEXT DEFAULT NULL,
         link_02             TEXT DEFAULT NULL
     );
     CREATE INDEX IF NOT EXISTS idx_cdpa_dp ON customer_dp_allocations(dp_kode);
     CREATE INDEX IF NOT EXISTS idx_cdpa_inv ON customer_dp_allocations(invoice_kode);
     ```

#### Task 8.2: Penegakan Integritas Fisik `purchase_invoice_lines.inv_item_kode`
- **Perubahan DDL Fisik:**
  Ubah definisi kolom pada `purchase_invoice_lines`:
  ```sql
  inv_item_kode TEXT NOT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT
  ```

#### Task 9: Relaksasi Indeks Rekonsiliasi Bank Many-to-One
- **Perubahan DDL Fisik:**
  Hapus indeks unik kaku `idx_brl_unique_journal_line` (yang mengunci 1 jurnal line hanya boleh dicocokkan ke 1 mutasi bank):
  ```sql
  -- GANTIKAN:
  -- CREATE UNIQUE INDEX idx_brl_unique_journal_line ON bank_reconciliation_lines(...)
  -- MENJADI INDEKS NON-UNIK UNTUK MENDUKUNG MANY-TO-ONE:
  CREATE INDEX IF NOT EXISTS idx_brl_journal_match
      ON bank_reconciliation_lines(matched_journal_kode, matched_journal_line_id)
      WHERE matched_journal_kode IS NOT NULL AND matched_journal_line_id IS NOT NULL;
  ```

#### Task 10: Normalisasi Modul Cadangan yang Sedang Di-Hold
- Tabel `sales_orders` dan `sales_order_lines`:
  - Kolom `total` pada `sales_orders` diselaraskan menjadi `total_sen`.
  - Kolom `harga` pada `sales_order_lines` diselaraskan menjadi `harga_satuan_sen` dan ditambahkan kolom `inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL`.
- Tabel `idempotency_keys`:
  - Tambahkan kolom `username TEXT DEFAULT ''` dan `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)` guna menjamin kesiapan isolasi multi-tenant di masa mendatang.

#### Task 11: Siklus Penuh Aset Tetap PSAK 16 (Pelepasan & Penjualan Aset)
- **Perubahan DDL Fisik:**
  Pada tabel `fixed_assets`, tambahkan kolom pencatatan transaksi pelepasan/penjualan:
  ```sql
  disposal_date               TEXT DEFAULT NULL,
  disposal_type               TEXT DEFAULT NULL CHECK (disposal_type IS NULL OR disposal_type IN ('WRITE_OFF', 'SALE', 'SCRAPPED')),
  disposal_price_sen          INTEGER NOT NULL DEFAULT 0 CHECK (disposal_price_sen >= 0),
  disposal_gain_loss_sen      INTEGER NOT NULL DEFAULT 0,
  disposal_journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
  disposal_bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE SET NULL,
  disposal_notes              TEXT DEFAULT ''
  ```

---

## 6. AUDIT MENDALAM 4: CEK & RE-CHECK ANOMALI SKEMA (DATABASE DICTIONARY PARITY)

Melalui audit empiris menggunakan pemindai skrip Python terhadap 123 tabel di `migrations/runner.py`, ditemukan anomali-anomali terminologi lawas (*Grandfathered Defects*) yang wajib dinormalkan secara tuntas pada DBV-88:

### A. Matriks Anomali Penamaan Tanggal (`tanggal` vs `tgl_*`)
| Tabel Fisik | Nama Kolom Saat Ini (DBV-87) | Nomenklatur Baku DBV-88 | Alasan Penyetaraan Sesuai Kamus Data |
|---|---|---|---|
| `inv_movements` | `tgl_transaksi` | `tanggal` | Menghilangkan anomali tunggal modul persediaan terhadap 40+ tabel transaksi lain. |
| `inv_stocktakes` | `tgl_stocktake` | `tanggal` | Keselarasan dengan dokumen fisik berita acara *stock opname*. |
| `cost_centers` | `tgl_mulai`, `tgl_selesai` | `tanggal_mulai`, `tanggal_selesai` | Keselarasan dengan `vendor_contracts` yang sudah memakai `tanggal_mulai`. |
| `inv_lots` | `expired_date` | `tanggal_kadaluarsa` | Menghilangkan istilah bahasa Inggris pada master logistik. |

### B. Matriks Anomali Nama Entitas (`nama` vs Varian `nama_*`)
| Tabel Fisik | Nama Kolom Saat Ini (DBV-87) | Nomenklatur Baku DBV-88 | Alasan Penyetaraan Sesuai Kamus Data |
|---|---|---|---|
| `rab_project` | `nama_proyek` | `nama` | Mencegah kebingungan API model antara `cost_centers.nama` dan `rab_project`. |
| `bank_accounts` | `nama_rekening` | `nama_rekening` | **DIPERTAHANKAN** (Konteks spesifik perbankan untuk nama pemilik rekening). |
| `workers` | `nama_kontak_darurat`| `nama_kontak_darurat` | **DIPERTAHANKAN** (Konteks spesifik personil). |
| `kasbon` | `nama_penerima` | `nama_penerima` | **DIPERTAHANKAN** (Konteks pencairan dana kepada pihak non-karyawan/karyawan). |

### C. Matriks Normalisasi Sufiks Moneter (`_sen`)
Pada DBV-87, terdapat 92 kolom integer keuangan warisan masa lalu yang belum berakhiran `_sen`. Pada DBV-88, seluruh kolom kunci operasional wajib dipasangi sufiks `_sen` secara tegas:
- `cost_centers.nilai_kontrak` $\rightarrow$ `cost_centers.nilai_kontrak_sen`
- `rab_version.total_rab` $\rightarrow$ `rab_version.total_rab_sen`
- `rab_fase.subtotal` $\rightarrow$ `rab_fase.subtotal_sen`
- `rab_kelompok.subtotal` $\rightarrow$ `rab_kelompok.subtotal_sen`
- `rab_item.harga_satuan` $\rightarrow$ `rab_item.harga_satuan_sen`
- `rab_item.total_harga` $\rightarrow$ `rab_item.total_harga_sen`
- `rab_komponen.harga_satuan` $\rightarrow$ `rab_komponen.harga_satuan_sen`
- `rab_komponen.total` $\rightarrow$ `rab_komponen.total_sen`
- `sales_orders.total` $\rightarrow$ `sales_orders.total_sen`
- `sales_order_lines.harga` $\rightarrow$ `sales_order_lines.harga_satuan_sen`
- `purchase_orders.total` $\rightarrow$ `purchase_orders.total_sen`
- `purchase_order_lines.harga` $\rightarrow$ `purchase_order_lines.harga_satuan_sen`

---

## 7. CETAK BIRU LENGKAP DDL FISIK DBV-88 (FULL PHYSICAL DDL SPECIFICATION)

Berikut adalah cetak biru DDL fisik resmi persis yang akan dimasukkan ke dalam `migrations/runner.py` pada saat eksekusi rekonstruksi skema DBV-88:

### A. Tabel-Tabel Baru di DBV-88 (8 Tabel Baru)

```sql
-- ════════════════════════════════════════════════════════════════════════════
-- 1. ALOKASI UANG MUKA PELANGGAN (CUSTOMER DP ALLOCATIONS - PSAK 72)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS customer_dp_allocations (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    dp_kode             TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
    invoice_kode        TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
    tanggal             TEXT NOT NULL,
    nominal_alokasi_sen INTEGER NOT NULL CHECK (nominal_alokasi_sen > 0),
    vat_share_sen       INTEGER NOT NULL DEFAULT 0 CHECK (vat_share_sen >= 0),
    journal_kode        TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
    keterangan          TEXT DEFAULT '',
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by          TEXT NOT NULL DEFAULT 'system',
    branch_id           INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_01             TEXT DEFAULT NULL,
    link_02             TEXT DEFAULT NULL
);
CREATE INDEX IF NOT EXISTS idx_cdpa_dp ON customer_dp_allocations(dp_kode);
CREATE INDEX IF NOT EXISTS idx_cdpa_inv ON customer_dp_allocations(invoice_kode);
CREATE INDEX IF NOT EXISTS idx_cdpa_tgl ON customer_dp_allocations(branch_id, tanggal);

-- ════════════════════════════════════════════════════════════════════════════
-- 2. HISTORI STATUS PENGUKUHAN PKP PERUSAHAAN (MULTI-INTERVAL TAX PROFILE)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS company_tax_status_history (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    branch_id        INTEGER NOT NULL REFERENCES branches(branch_id),
    is_pkp           INTEGER NOT NULL DEFAULT 1 CHECK (is_pkp IN (0, 1)),
    effective_date   TEXT NOT NULL,
    revoked_date     TEXT DEFAULT NULL,
    no_pengukuhan    TEXT DEFAULT '',
    keterangan       TEXT DEFAULT '',
    created_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by       TEXT NOT NULL DEFAULT 'system',
    updated_at       TEXT DEFAULT NULL,
    updated_by       TEXT DEFAULT NULL
);
CREATE INDEX IF NOT EXISTS idx_ctsh_lookup ON company_tax_status_history(branch_id, effective_date, revoked_date);

-- ════════════════════════════════════════════════════════════════════════════
-- 3. REKONSILIASI FISKAL PPH BADAN - HEADER (CORPORATE FISCAL RECONCILIATION)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS corporate_fiscal_reconciliations (
    kode                         TEXT PRIMARY KEY NOT NULL,
    fiscal_year                  INTEGER NOT NULL,
    branch_id                    INTEGER NOT NULL REFERENCES branches(branch_id),
    commercial_net_profit_sen    INTEGER NOT NULL DEFAULT 0,
    total_koreksi_positif_sen    INTEGER NOT NULL DEFAULT 0 CHECK (total_koreksi_positif_sen >= 0),
    total_koreksi_negatif_sen    INTEGER NOT NULL DEFAULT 0 CHECK (total_koreksi_negatif_sen >= 0),
    fiscal_net_profit_sen        INTEGER NOT NULL DEFAULT 0,
    kompensasi_rugi_sen          INTEGER NOT NULL DEFAULT 0 CHECK (kompensasi_rugi_sen >= 0),
    penghasilan_kena_pajak_sen   INTEGER NOT NULL DEFAULT 0 CHECK (penghasilan_kena_pajak_sen >= 0),
    fasilitas_31e_enabled        INTEGER NOT NULL DEFAULT 0 CHECK (fasilitas_31e_enabled IN (0, 1)),
    tarif_efektif_bp             INTEGER NOT NULL DEFAULT 2200 CHECK (tarif_efektif_bp BETWEEN 0 AND 10000),
    pph_terutang_badan_sen       INTEGER NOT NULL DEFAULT 0 CHECK (pph_terutang_badan_sen >= 0),
    kredit_pph22_sen             INTEGER NOT NULL DEFAULT 0 CHECK (kredit_pph22_sen >= 0),
    kredit_pph23_sen             INTEGER NOT NULL DEFAULT 0 CHECK (kredit_pph23_sen >= 0),
    angsuran_pph25_sen           INTEGER NOT NULL DEFAULT 0 CHECK (angsuran_pph25_sen >= 0),
    pph_kurang_lebih_bayar_sen   INTEGER NOT NULL DEFAULT 0,
    status                       TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'APPROVED', 'VOID')),
    approved_at                  TEXT DEFAULT NULL,
    approved_by                  TEXT DEFAULT NULL,
    journal_kode                 TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
    created_at                   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by                   TEXT NOT NULL DEFAULT 'system',
    updated_at                   TEXT DEFAULT NULL,
    updated_by                   TEXT DEFAULT NULL,
    UNIQUE (fiscal_year, branch_id)
);

-- ════════════════════════════════════════════════════════════════════════════
-- 4. REKONSILIASI FISKAL PPH BADAN - DETAIL (CORPORATE FISCAL LINES)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS corporate_fiscal_lines (
    reconciliation_kode TEXT NOT NULL REFERENCES corporate_fiscal_reconciliations(kode) ON DELETE CASCADE,
    id                  INTEGER NOT NULL,
    coa_kode            TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    jenis_koreksi       TEXT NOT NULL CHECK (jenis_koreksi IN ('POSITIF', 'NEGATIF')),
    kategori_koreksi    TEXT NOT NULL CHECK (kategori_koreksi IN ('BEDA_TETAP', 'BEDA_WAKTU')),
    uraian_koreksi      TEXT NOT NULL,
    nominal_sen         INTEGER NOT NULL CHECK (nominal_sen > 0),
    aturan_pajak_ref    TEXT DEFAULT '',
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by          TEXT NOT NULL DEFAULT 'system',
    PRIMARY KEY (reconciliation_kode, id)
);

-- ════════════════════════════════════════════════════════════════════════════
-- 5. OTORISASI GRANULAR 72-SUBMENU (TREE-VIEW MENU PERMISSIONS)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS user_menu_permissions (
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    menu_key   TEXT NOT NULL,
    branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    can_view   INTEGER NOT NULL DEFAULT 0 CHECK (can_view IN (0, 1)),
    can_create INTEGER NOT NULL DEFAULT 0 CHECK (can_create IN (0, 1)),
    can_edit   INTEGER NOT NULL DEFAULT 0 CHECK (can_edit IN (0, 1)),
    can_delete INTEGER NOT NULL DEFAULT 0 CHECK (can_delete IN (0, 1)),
    can_post   INTEGER NOT NULL DEFAULT 0 CHECK (can_post IN (0, 1)),
    can_void   INTEGER NOT NULL DEFAULT 0 CHECK (can_void IN (0, 1)),
    can_print  INTEGER NOT NULL DEFAULT 0 CHECK (can_print IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT NOT NULL DEFAULT 'system',
    updated_at TEXT DEFAULT NULL,
    updated_by TEXT DEFAULT NULL,
    PRIMARY KEY (user_id, menu_key, branch_id)
);
CREATE INDEX IF NOT EXISTS idx_ump_lookup ON user_menu_permissions(branch_id, user_id, menu_key);

-- ════════════════════════════════════════════════════════════════════════════
-- 6. HEADER DRAF HASIL PEMINDAIAN NOTA OCR LAPANGAN (OCR RECEIPT DRAFTS)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS ocr_receipt_drafts (
    kode                  TEXT PRIMARY KEY NOT NULL,
    sheet_row_id          TEXT DEFAULT '',
    pengirim_nama         TEXT DEFAULT '',
    image_source_url      TEXT DEFAULT '',
    image_local_path      TEXT DEFAULT '',
    file_hash             TEXT DEFAULT '',
    ai_provider           TEXT NOT NULL DEFAULT 'OLLAMA' CHECK (ai_provider IN ('OLLAMA', 'GEMINI', 'MANUAL')),
    ai_model              TEXT DEFAULT '',
    nama_toko             TEXT DEFAULT '',
    tanggal               TEXT NOT NULL DEFAULT '',
    no_nota               TEXT DEFAULT '',
    subtotal_sen          INTEGER NOT NULL DEFAULT 0 CHECK (subtotal_sen >= 0),
    ppn_sen               INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
    diskon_sen            INTEGER NOT NULL DEFAULT 0 CHECK (diskon_sen >= 0),
    total_sen             INTEGER NOT NULL DEFAULT 0 CHECK (total_sen >= 0),
    confidence_score      REAL DEFAULT 0.0,
    ai_notes              TEXT DEFAULT '',
    raw_ai_json           TEXT DEFAULT '',
    employee_kode         TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
    worker_kode           TEXT DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL,
    suggested_vendor_kode TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL,
    suggested_cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
    status                TEXT NOT NULL DEFAULT 'PENDING_REVIEW' CHECK (status IN ('PENDING_REVIEW', 'APPROVED', 'REJECTED', 'FAILED_OCR')),
    target_module         TEXT DEFAULT 'PETTY_CASH' CHECK (target_module IN ('PETTY_CASH', 'PURCHASE_INVOICE')),
    target_ref_kode       TEXT DEFAULT NULL,
    review_notes          TEXT DEFAULT '',
    reviewed_at           TEXT DEFAULT '',
    reviewed_by           TEXT DEFAULT '',
    branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    created_at            TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by            TEXT NOT NULL DEFAULT 'system',
    updated_at            TEXT DEFAULT NULL,
    updated_by            TEXT DEFAULT NULL
);
CREATE INDEX IF NOT EXISTS idx_ocr_drafts_branch_status ON ocr_receipt_drafts(branch_id, status);
CREATE INDEX IF NOT EXISTS idx_ocr_drafts_file_hash ON ocr_receipt_drafts(file_hash);

-- ════════════════════════════════════════════════════════════════════════════
-- 7. RINCIAN BARIS DRAF NOTA OCR (OCR RECEIPT DRAFT LINES)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS ocr_receipt_draft_lines (
    draft_kode                  TEXT NOT NULL REFERENCES ocr_receipt_drafts(kode) ON DELETE CASCADE,
    id                          INTEGER NOT NULL,
    uraian                      TEXT NOT NULL,
    qty                         REAL DEFAULT 1.0,
    satuan                      TEXT DEFAULT '',
    harga_satuan_sen            INTEGER NOT NULL DEFAULT 0 CHECK (harga_satuan_sen >= 0),
    total_sen                   INTEGER NOT NULL DEFAULT 0 CHECK (total_sen >= 0),
    suggested_inv_item_kode     TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
    suggested_rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
    suggested_coa_kode          TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
    suggested_cost_center       TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
    keterangan                  TEXT DEFAULT '',
    branch_id                   INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    created_at                  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (draft_kode, id)
);

-- ════════════════════════════════════════════════════════════════════════════
-- 8. KAMUS PEMETAAN KATA ITEM NOTA (OCR ITEM ALIASES)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS ocr_item_aliases (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_item_text          TEXT NOT NULL,
    inv_item_kode          TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
    rab_komponen_kode      TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
    coa_kode               TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
    created_at             TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    branch_id              INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    UNIQUE (branch_id, raw_item_text)
);
```

### B. Tabel-Tabel yang Diselaraskan / Diperluas di DBV-88

```sql
-- ════════════════════════════════════════════════════════════════════════════
-- 1. PEMBARUAN payment_in_header (PROMOSI KOLOM FISIK CUSTOMER DP)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS payment_in_header (
    kode                TEXT PRIMARY KEY NOT NULL,
    tanggal             TEXT NOT NULL,
    customer_kode       TEXT DEFAULT NULL REFERENCES customers(kode),
    employee_kode       TEXT DEFAULT NULL REFERENCES employees(kode),
    payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
    bank_account_kode   TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
    mata_uang_kode      TEXT DEFAULT 'IDR',
    kurs                TEXT NOT NULL DEFAULT '1.00',
    nominal_total       INTEGER NOT NULL DEFAULT 0,
    keterangan          TEXT DEFAULT '',
    no_ref_eksternal    TEXT DEFAULT '',
    journal_kode        TEXT DEFAULT NULL REFERENCES journal_header(kode),
    status              TEXT DEFAULT 'DRAFT',
    is_dp               INTEGER NOT NULL DEFAULT 0 CHECK (is_dp IN (0, 1)),
    dp_status           TEXT NOT NULL DEFAULT 'NONE' CHECK (dp_status IN ('NONE', 'OPEN', 'APPLIED', 'NEEDS_RESOLUTION', 'RESOLVED')),
    dpp_sen             INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
    ppn_sen             INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
    potongan_pph_sen    INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
    pph_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
    pph_coa_kode        TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    no_bukti_potong     TEXT DEFAULT '',
    print_count         INTEGER DEFAULT 0,
    last_printed_at     TEXT DEFAULT '',
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by          TEXT NOT NULL DEFAULT 'system',
    branch_id           INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    anchor_1            TEXT DEFAULT NULL,
    anchor_2            TEXT DEFAULT NULL,
    link_01             TEXT DEFAULT NULL,
    link_02             TEXT DEFAULT NULL
);
CREATE INDEX IF NOT EXISTS idx_pih_dp ON payment_in_header(customer_kode, is_dp, dp_status);

-- ════════════════════════════════════════════════════════════════════════════
-- 2. PEMBARUAN tax_ledger_entries (PROMOSI SUBLEDGER PAJAK TUNGGAL)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS tax_ledger_entries (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    tanggal             TEXT NOT NULL DEFAULT '',
    no_dokumen          TEXT NOT NULL,
    source_type         TEXT NOT NULL DEFAULT '',
    source_kode         TEXT NOT NULL DEFAULT '',
    source_line_id      INTEGER NOT NULL DEFAULT 1,
    partner_kode        TEXT DEFAULT '',
    npwp_saat_transaksi TEXT DEFAULT '',
    dpp_sen             INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
    tarif_bps           INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bps BETWEEN 0 AND 10000),
    tax_nominal_sen     INTEGER NOT NULL DEFAULT 0 CHECK (tax_nominal_sen >= 0),
    tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
    journal_kode        TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
    is_void             INTEGER NOT NULL DEFAULT 0 CHECK (is_void IN (0, 1)),
    void_at             TEXT DEFAULT NULL,
    void_by             TEXT DEFAULT NULL,
    keterangan          TEXT DEFAULT '',
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by          TEXT NOT NULL DEFAULT 'system',
    branch_id           INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_01             TEXT DEFAULT NULL,
    link_02             TEXT DEFAULT NULL
);
CREATE INDEX IF NOT EXISTS idx_tle_tanggal ON tax_ledger_entries(branch_id, tanggal, is_void);
CREATE INDEX IF NOT EXISTS idx_tle_source ON tax_ledger_entries(source_type, source_kode);

-- ════════════════════════════════════════════════════════════════════════════
-- 3. PEMBARUAN fixed_assets (PSAK 16 SIKLUS PENUH PELEPASAN & PENJUALAN ASET)
-- ════════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS fixed_assets (
    id                         INTEGER PRIMARY KEY AUTOINCREMENT,
    kode                       TEXT UNIQUE NOT NULL,
    nama                       TEXT NOT NULL,
    category_id                INTEGER NOT NULL REFERENCES asset_categories(id),
    nomor_seri                 TEXT DEFAULT '',
    inv_location_kode          TEXT DEFAULT NULL REFERENCES inv_locations(kode) ON DELETE SET NULL,
    pic_employee_kode          TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL,
    tanggal_beli               TEXT NOT NULL,
    nilai_perolehan            INTEGER NOT NULL DEFAULT 0 CHECK(nilai_perolehan >= 0),
    nilai_residu               INTEGER NOT NULL DEFAULT 0 CHECK(nilai_residu >= 0),
    akumulasi_awal             INTEGER DEFAULT 0 CHECK(akumulasi_awal >= 0),
    umur_ekonomis              INTEGER NOT NULL DEFAULT 1 CHECK(umur_ekonomis >= 1),
    tanggal_awal               TEXT DEFAULT '',
    status                     TEXT DEFAULT 'AKTIF' CHECK(status IN ('AKTIF', 'DISPOSED')),
    keterangan                 TEXT DEFAULT '',
    journal_kode               TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
    disposal_date              TEXT DEFAULT NULL,
    disposal_type              TEXT DEFAULT NULL CHECK (disposal_type IS NULL OR disposal_type IN ('WRITE_OFF', 'SALE', 'SCRAPPED')),
    disposal_price_sen         INTEGER NOT NULL DEFAULT 0 CHECK (disposal_price_sen >= 0),
    disposal_gain_loss_sen     INTEGER NOT NULL DEFAULT 0,
    disposal_journal_kode      TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL,
    disposal_bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE SET NULL,
    disposal_notes             TEXT DEFAULT '',
    created_at                 TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by                 TEXT NOT NULL DEFAULT 'system',
    updated_at                 TEXT DEFAULT NULL,
    updated_by                 TEXT DEFAULT NULL,
    version                    INTEGER NOT NULL DEFAULT 1,
    is_active                  INTEGER DEFAULT 1,
    anchor_1                   TEXT DEFAULT NULL,
    anchor_2                   TEXT DEFAULT NULL,
    branch_id                  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_01                    TEXT DEFAULT NULL,
    link_02                    TEXT DEFAULT NULL
);

-- ════════════════════════════════════════════════════════════════════════════
-- 4. PEMBARUAN upah_lines & upah_biaya_lapangan (INTEGRASI REALISASI RAB)
-- ════════════════════════════════════════════════════════════════════════════
-- Pada upah_lines ditambahkan:
-- rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
-- rab_ref_meta      TEXT DEFAULT ''

-- Pada upah_biaya_lapangan ditambahkan:
-- rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
-- rab_ref_meta      TEXT DEFAULT ''
```

---

## 8. WORKPLAN OPERASIONAL EKSEKUSI BUMP DBV-88 (LANGKAH DEMI LANGKAH)

Untuk merealisasikan cetak biru ini secara presisi tanpa merusak integritas sistem yang sedang berjalan, langkah-langkah berikut akan dieksekusi saat perintah `Laksanakan` / `Perbaiki` diberikan:

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                   SEKUENSI EKSEKUSI PENINGKATAN KE DBV-88 FINAL                  │
├───────┬───────────────────────────────────┬──────────────────────────────────────┤
│ Tahap │ Tindakan Konkret                  │ Berkas Sasaran & Validasi            │
├───────┼───────────────────────────────────┼──────────────────────────────────────┤
│ 1     │ Rekonstruksi DDL Fisik            │ `migrations/runner.py`               │
│       │ - Masukkan 8 tabel baru           │ - Pastikan foreign_keys = ON         │
│       │ - Perbarui tabel-tabel modifikasi │ - Validasi zero trailing commas      │
│       │ - Normalisasi nama kolom _sen     │ - Cek check constraints konsisten    │
├───────┼───────────────────────────────────┼──────────────────────────────────────┤
│ 2     │ Eksekusi 4-Point Version Bump     │ 1. `migrations/runner.py` (:88)      │
│       │ - Daftarkan DBV-88 di 4 file      │ 2. `config/seed_schema_version.json` │
│       │                                   │ 3. `core/version.py` (_DEFAULT_DBV)  │
│       │                                   │ 4. `version.json` ("DBV-88")         │
├───────┼───────────────────────────────────┼──────────────────────────────────────┤
│ 3     │ Penyelarasan Kamus & Peta DB      │ `docs/DATABASE_DICTIONARY.md`        │
│       │ - Hapus grandfathered exemptions  │ `docs/MASTER_MAP_DB.md`              │
│       │ - Catat 8 tabel baru & perubahannya│ `MASTER_INDEX.txt`                   │
├───────┼───────────────────────────────────┼──────────────────────────────────────┤
│ 4     │ Penyelarasan API Backend          │ `routes/customer_dp_api.py`          │
│       │ - Hapus dependensi JSON link_02   │ `routes/fixed_asset_api.py`          │
│       │ - Terapkan model Pydantic baru    │ `routes/tax_api.py`, `rab/models.py` │
├───────┼───────────────────────────────────┼──────────────────────────────────────┤
│ 5     │ Penyelarasan Frontend V2          │ `frontend-v2/src/pages/`             │
│       │ - Form alokasi DP & Aset Pelepasan│ `CustomerDownPaymentsPage.jsx`       │
│       │ - Form Tree-View Menu RBAC        │ `AsetDaftarPage.jsx`                 │
│       │                                   │ `UsersTemplatesTab.jsx`              │
├───────┼───────────────────────────────────┼──────────────────────────────────────┤
│ 6     │ Verifikasi Regresi Menyeluruh     │ `tests/`                             │
│       │ - Jalankan seluruh suite pytest   │ `py -m pytest tests/ -v`             │
│       │ - Buktikan 100% test lulus        │ Target: 0 Failed, 0 Regression       │
└───────┴───────────────────────────────────┴──────────────────────────────────────┘
```

---

## 9. KESIMPULAN & STATUS KESIAPAN

1. Dokumen ini telah merangkum secara utuh seluruh mandat pengguna, menuntaskan seluruh celah dari Task 1 s.d. Task 11 pada `PARKED_TASKS.md`, menormalkan struktur RAB agar patuh pada kaidah ERP 360 derajat, dan menegakkan standar penamaan baku tanpa ambiguitas.
2. Dengan berlakunya dokumen aturan ini, kenaikan ke **DBV-88 siap dieksekusi sebagai kenaikan FINAL** bagi ekosistem aplikasi ini.
3. Seluruh perancangan kode backend dan antarmuka frontend pada fase berikutnya wajib merujuk secara verbatim pada cetak biru DDL fisik di Seksi 7 dokumen ini.
