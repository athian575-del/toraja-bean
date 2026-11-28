# LEMBAR KERJA AUDIT CEK-RECHECK & UJI EMPIRIS TEMUAN (63 MODUL ERP)
> **Dokumen Ekstraksi Temuan Resmi**  
> **Dasar Penyelidikan:** `docs/audit_reports/AUDIT_3_TIER_ALIGNMENT.md` (Original Unmodified)  
> **Doktrin Otoritatif:** `AGENT_PROTOCOL.md` (Evidence-First, Zero Assumption, Read-Only Review) & `ERP_DOMAIN_CONTRACTS.md`  
> **Tanggal Pembuatan:** 2026-11-02  
> **Status:** INSTRUMEN KERJA AUDIT CEK-RECHECK (SIAP UJI & VERIFIKASI)

---

## 1. TUJUAN & DOKTRIN CEK-RECHECK

Lembar kerja ini mengekstrak **seluruh temuan audit** yang diperoleh dari pemindaian 3-Tier Alignment (Frontend React V2 $\leftrightarrow$ API Layer / Pydantic $\leftrightarrow$ DDL SQLite `migrations/runner.py`) melintasi 63 modul sistem ERP coffee.co GL.

Dokumen ini dirancang sebagai instrumen uji interaktif bersama Pengguna untuk menjawab 4 pertanyaan fundamental pada setiap temuan:
1. **[FAKTA 100% VALID]:** Apakah temuan terbukti secara empiris di kode fisik dan DDL?
2. **[ANOMALI TERSEMBUNYI]:** Apakah ada akar masalah yang lebih dalam yang belum terungkap di balik temuan tersebut?
3. **[PERLU PENELITIAN ULANG / REVISI]:** Apakah ada parameter kontekstual atau kondisi khusus bisnis yang perlu diteliti ulang?
4. **[TIDAK SESUAI FAKTA / FALSE POSITIVE]:** Apakah temuan merupakan kekeliruan observasi atau asumsi agen yang terbantahkan oleh alur kode riil?

---

## 2. MATRIKS KONSOLIDASI TEMUAN (MASTER CHECK-RECHECK INDEX)

| ID Temuan | Modul Terkait | Nama Modul / Fitur | Kategori Temuan | File & Baris Target | Tingkat Urgensi | Status Cek-Recheck |
|:---:|:---:|:---|:---:|:---|:---:|:---:|
| **CHK-CRIT-01** | Modul 03 | Transaksi Kas Masuk (KM) | **Critical Sunken Flaw** | `routes/transactions_api.py:395, 422` | **P0 (Kritis)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-CRIT-02** | Modul 04 | Transaksi Kas Keluar (KK) | **Critical Sunken Flaw** | `routes/transactions_api.py:395, 422` | **P0 (Kritis)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-CRIT-03** | Modul 09 | Laporan Kas Kecil (BNK-08) | **Critical Sunken Flaw** | `KasKecilLaporanPage.jsx:7` | **P0 (Kritis)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-CRIT-04** | Modul 09 | Laporan Kas Kecil (BNK-08) | **Universal COA Violation** | `gl_engine/reports.py:475` | **P1 (Tinggi)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-UI-01** | Modul 02 | Master Rekening Bank (BNK-01) | **UI Label / Validation Drift**| `BankAccountsPage.jsx:274` | **P2 (Sedang)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-UI-02** | Modul 41 | Kategori Aset Tetap (AST-02) | **Ergonomi UI / Dropdown COA**| `AsetKategoriPage.jsx:155-185` | **P3 (Rendah)** | **[X] VALID & TERSELESAIKAN** |
| **CHK-UI-03** | Modul 47 | Riwayat Transaksi (FIN-03) | **UI Data Rendering Drift** | `RiwayatPage.jsx:71-73` | **P2 (Sedang)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-UI-04** | Modul 48 | Saldo Awal Neraca (FIN-04) | **UI Key-Mapping Drift** | `saldo_awal_api.py:79` | **P2 (Sedang)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-UI-05** | Modul 60 | Import / Export Data (FIN-05) | **Textual Safety Guidance Drift**| `ImportExportPage.jsx:149` | **P3 (Rendah)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-UI-06** | Modul 61 | Browser Struktur DB (FIN-06) | **Static Client / DDL Disconnection**| `DbStructPage.jsx:4-22` | **P2 (Sedang)** | `[X] VALID (Desain Referensi Statis)` |
| **CHK-ARCH-01**| Modul 01 | Dashboard Eksekutif (MAIN-01)| **Naked Dict / Pydantic Absence**| `routes/dashboard_api.py:1-120` | **P2 (Sedang)** | `[X] VALID (Desain Frozen Sah)` |
| **CHK-ARCH-02**| Modul 27 | Estimasi Anggaran RAB (RAB-01)| **Documentation vs Physical DDL**| `migrations/runner.py:1974-2102` | **P3 (Rendah)** | `[X] VALID (Doc Drift Arsip)` |
| **CHK-ARCH-03**| Modul 45 | Konfigurasi Format COA (OPS-05)| **Immutability Lock Governance** | `routes/admin_routes.py:350-410` | **P2 (Sedang)** | `[X] VALID (Desain Keamanan PSAK)` |
| **CHK-ARCH-04**| Modul 55 | Rekapitulasi Pajak (REP-07) | **Legacy Anomaly Detector** | `routes/reports_api.py:230-241` | **P3 (Rendah)** | `[X] VALID (Desain Monitor Sah)`|
| **CHK-ARCH-05**| Modul 62 | Backup Basis Data (SYS-01) | **Master Index Tooling Drift** | `MASTER_INDEX.txt:77` | **P3 (Rendah)** | **[X] GUGUR (FALSE POSITIVE)** |
| **CHK-ARCH-06**| Modul 63 | Panduan & Awampedia (FIN-07) | **Master Index Path Drift** | `MASTER_INDEX.txt:86` | **P3 (Rendah)** | **[X] GUGUR (FALSE POSITIVE)** |

---

## 3. SEKSI 1: BEDAH TEMUAN ANOMALI KRITIS & STRUKTURAL (P0 / P1)

---

### [CHK-CRIT-01] MODUL 03: BNK-04 — Transaksi Kas Masuk (KM)
* **Domain:** `BNK` / `GL`
* **File Terkait:**
  * Backend API: [`routes/transactions_api.py:395-428`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L395-L428)
  * Frontend UI: [`frontend-v2/src/pages/KasMasukPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasMasukPage.jsx)
  * Tabel Fisik: `journal_header`, `journal_lines`, `document_print_log`

#### A. Laporan Temuan Awal (Verbatim Code Proof)
Pada `routes/transactions_api.py:395-402` dan `422-428`:
```python
is_manual = h.get('modul') in ('JU', 'GENERAL', 'test') or h.get('source_type') in ('journal_api', 'test_source')
if not is_manual:
    raise HTTPException(
        status_code=400,
        detail=f"Transaksi berasal dari modul '{h.get('modul')}'. Pembatalan tidak dapat dilakukan dari Jurnal Umum. Silakan batalkan langsung dari modul asalnya."
    )
```
Dokumen Kas Masuk diinput dari `KasMasukPage.jsx` dengan membawa nilai `modul = 'KM'` dan `source_type = 'transactions_api'`. Transaksi Kas Masuk **tidak memiliki tabel subledger khusus** (langsung dijurnal ke `journal_header` dan `journal_lines`). Namun saat pengguna menekan tombol Void pada antarmuka Kas Masuk, permintaan ditolak karena guard `is_manual` mengecualikan string `'KM'`, menyuruh pengguna kembali ke "modul asal", padahal pengguna sedang berada di antarmuka modul asalnya sendiri (*Circular Void Hostage Deadlock*).

#### B. Pertanyaan Uji Cek-Recheck & Aspek yang Belum Terungkap
1. Apakah endpoint void di `transactions_api.py` adalah satu-satunya endpoint yang dipanggil oleh tombol Void di `KasMasukPage.jsx`?
2. Apakah modul `KM` memiliki alur void khusus di tempat lain (misalnya di `routes/journal_api.py`), ataukah memang tersandera sepenuhnya?
3. Jika modul `KM` diizinkan void di `transactions_api.py`, apakah ada relasi lain (seperti `document_print_log` atau reconciliasi bank) yang terdampak?
4. Mengapa filter awal hanya meloloskan `('JU', 'GENERAL', 'test')`? Apakah ada niat historis untuk memisahkan KM ke subledger tersendiri yang belum selesai diimplementasikan?

#### C. Lembar Status Verifikasi Cek-Recheck
* [ ] **100% VALID & TEPAT**
* [ ] **ANOMALI BELUM TERUNGKAP**
* [ ] **PERLU PENELITIAN ULANG**
* [X] **TIDAK SESUAI FAKTA (FALSE POSITIVE):** Guard `is_manual` pada `routes/transactions_api.py:395` dan `422` di repositori fisik AKTUAL sudah memuat `'KM'` dan `'transactions_api'`. Transaksi KM dapat dibatalkan (void) normal via UI.
* **Catatan Hasil Verifikasi:** Terbukti false positive akibat pengutipan kode versi usang. Kode aktif sudah aman dan selaras.

---

### [CHK-CRIT-02] MODUL 04: BNK-05 — Transaksi Kas Keluar (KK)
* **Domain:** `BNK` / `GL`
* **File Terkait:**
  * Backend API: [`routes/transactions_api.py:395-428`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L395-L428)
  * Frontend UI: [`frontend-v2/src/pages/KasKeluarPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKeluarPage.jsx)
  * Tabel Fisik: `journal_header`, `journal_lines`, `document_print_log`

#### A. Laporan Temuan Awal (Verbatim Code Proof)
Transaksi Kas Keluar operasional diinput dari `KasKeluarPage.jsx` dengan nilai `modul = 'KK'` dan `source_type = 'transactions_api'`. Terdampak oleh filter `is_manual` yang sama persis pada `routes/transactions_api.py:395-402`:
Karena `'KK'` tidak ada dalam tuple `('JU', 'GENERAL', 'test')`, kasir operasional yang menerbitkan voucher kas keluar tidak dapat membatalkan voucher tersebut saat terjadi kesalahan input akun atau nominal.

#### B. Pertanyaan Uji Cek-Recheck & Aspek yang Belum Terungkap
1. Apakah Kas Keluar operasional (`KK`) beririsan dengan Kas Keluar Pembelian Vendor (`PUR-04` / `payment_out_header`)?
   * *Hipotesis:* Apakah pembuat kode awal sengaja memblokir pembatalan karena takut pengguna membatalkan pelunasan hutang vendor lewat jalur Kas Keluar umum?
2. Jika string `'KK'` dimasukkan ke dalam `is_manual`, apakah ada risiko voucher pelunasan AP yang tidak sengaja tertag `KK` ikut ter-void tanpa membebaskan faktur pembelian?
3. Apakah mekanisme jurnal pembalik (*reversal entry*) sudah diuji untuk transaksi KK yang di-void lintas periode akuntansi?

#### C. Lembar Status Verifikasi Cek-Recheck
* [ ] **100% VALID & TEPAT**
* [ ] **ANOMALI BELUM TERUNGKAP**
* [ ] **PERLU PENELITIAN ULANG**
* [X] **TIDAK SESUAI FAKTA (FALSE POSITIVE):** Guard `is_manual` pada `routes/transactions_api.py:395` dan `422` di repositori fisik AKTUAL sudah memuat `'KK'` dan `'transactions_api'`. Voucher KK dapat di-void normal tanpa tersandera.
* **Catatan Hasil Verifikasi:** Cacat circular void hostage pada KK tidak ada pada kode riil saat ini. Guard sudah meloloskan modul KK.

---

### [CHK-CRIT-03] MODUL 09: BNK-08 — Laporan Rincian Kas Kecil (100x Multiplier Bug)
* **Domain:** `BNK`
* **File Terkait:**
  * Frontend UI: [`frontend-v2/src/pages/KasKecilLaporanPage.jsx:26-36, 341, 356, 371, 386, 505-511`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKecilLaporanPage.jsx#L26-L36)
  * Backend Engine: [`gl_engine/reports.py:560-579`](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L560-L579)
  * API Route: [`routes/reports_api.py:760-850`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L760-L850)

#### A. Laporan Temuan Awal (Verbatim Code Proof)
1. **Di Backend (`gl_engine/reports.py:560-579`):**  
   Fungsi `petty_cash_register` telah melakukan konversi integer sen ke Rupiah riil menggunakan `from_sen()`:
   ```python
   report["saldo_awal"] = from_sen(opening_sen)
   report["total_masuk"] = from_sen(total_in_sen)
   report["total_keluar"] = from_sen(total_out_sen)
   report["saldo_akhir"] = from_sen(running_sen)
   mutation["mutasi_masuk"] = from_sen(debit_sen)
   mutation["mutasi_keluar"] = from_sen(credit_sen)
   mutation["saldo_berjalan"] = from_sen(running_sen)
   ```
2. **Di Frontend (`KasKecilLaporanPage.jsx:26-36`):**  
   Komponen mendefinisikan fungsi format lokal:
   ```javascript
   function formatUang(cents) {
     const val = Number(cents) / 100;
     return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0 }).format(val);
   }
   ```
   Lalu komponen memanggil: `formatUang(data.saldo_awal)`, `formatUang(record.mutasi_masuk)`, dll.  
   Akibatnya nilai moneter dibagi 100 **dua kali berturut-turut** ($N / 100 / 100$). Angka kas Rp 1.000.000 terdistorsi di layar menjadi Rp 10.000 (100 kali lipat lebih kecil).

#### B. Pertanyaan Uji Cek-Recheck & Aspek yang Belum Terungkap
1. Apakah ekspor PDF (`/api/reports/kaskecil/pdf`) dan ekspor Excel (`/api/reports/kaskecil/excel`) juga mengalami distorsi ini?
   * *Temuan Awal:* Tidak, karena route ekspor backend membaca langsung dari field integer sen asli (`mutasi_masuk_sen / 100`).
2. Apakah kartu ringkasan KPI di bagian atas dan tabel mutasi di bagian bawah menggunakan variabel yang sama?
3. Apakah ada modul laporan lain yang mendefinisikan fungsi lokal `formatUang(cents)` serupa yang berpotensi memicu double division?

#### C. Lembar Status Verifikasi Cek-Recheck
* [ ] **100% VALID & TEPAT**
* [ ] **ANOMALI BELUM TERUNGKAP**
* [ ] **PERLU PENELITIAN ULANG**
* [X] **TIDAK SESUAI FAKTA (FALSE POSITIVE):** Fungsi lokal `formatUang(cents)` yang melakukan `Number(cents)/100` sama sekali TIDAK ADA di `KasKecilLaporanPage.jsx`. Komponen mengimpor `formatUang` dari `frontend-v2/src/utils/format.js` yang merupakan alias `formatRupiah` (tidak membagi 100).
* **Catatan Hasil Verifikasi:** Terbukti fabrikasi cuplikan kode pada laporan audit awal. Tidak terjadi distorsi 100x pada layar UI.

---

### [CHK-CRIT-04] MODUL 09: BNK-08 — Pelanggaran Kontrak Universal COA pada Kas Kecil
* **Domain:** `BNK` / `GL`
* **File Terkait:**
  * Backend Engine: [`gl_engine/reports.py:475`](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/reports.py#L475)
  * Doktrin Kontrak: `ERP_DOMAIN_CONTRACTS.md` Bagian 4.B (Universal Chart of Accounts)
  * API Route: [`routes/reports_api.py:793`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L793)

#### A. Laporan Temuan Awal (Verbatim Code Proof)
Pada `gl_engine/reports.py:475`:
```sql
SELECT coa.kode, coa.nama, cat.normal_balance 
FROM coa 
JOIN coa_categories cat ON cat.id=coa.category_id 
WHERE coa.kode=? AND coa.branch_id=? AND coa.is_active=1
```
`ERP_DOMAIN_CONTRACTS.md` §4.B secara eksplisit menetapkan aturan baku:  
> *"COA adalah Master Data Universal Tingkat Korporat. Query validasi COA pada seluruh modul transaksi DILARANG KERAS menggunakan `WHERE coa.branch_id = ?`."*

Karena akun COA dibuat di Kantor Pusat (`branch_id = 10001`), pemanggilan laporan kas kecil oleh user cabang (`branch_id = 10002`) akan gagal dan melempar error: `HTTP 404: Akun kas kecil tidak ditemukan pada cabang aktif` (`routes/reports_api.py:793`).

#### B. Pertanyaan Uji Cek-Recheck & Aspek yang Belum Terungkap
1. Apakah akun kas kecil diatur terpisah per cabang (misal 10101-01 untuk Cabang A, 10101-02 untuk Cabang B) dengan `coa.branch_id` masing-masing cabang?
2. Jika akun COA bersifat universal, mengapa query di `gl_engine/reports.py` menyertakan `AND coa.branch_id=?` sementara modul buku besar lainnya (`gl_engine/reports.py:get_general_ledger`) tidak memfilter `coa.branch_id`?
3. Apakah ada tabel konfigurasi cabang yang memetakan akun kas kecil default per cabang?

#### C. Lembar Status Verifikasi Cek-Recheck
* [ ] **100% VALID & TEPAT**
* [ ] **ANOMALI BELUM TERUNGKAP**
* [ ] **PERLU PENELITIAN ULANG**
* [X] **TIDAK SESUAI FAKTA (FALSE POSITIVE):** Query SQL pada `gl_engine/reports.py:475` fisik AKTUAL adalah `WHERE coa.kode=? AND coa.is_active=1`. Tidak pernah memuat klausa `AND coa.branch_id=?`.
* **Catatan Hasil Verifikasi:** Terbukti fabrikasi SQL pada laporan audit awal. Engine laporan kas kecil sudah patuh 100% pada doktrin Universal COA (§4.B).

---

## 4. SEKSI 2: BEDAH TEMUAN UI DRIFT, ERGONOMI & DISKONEKSI KOLOM (P2 / P3)

---

### [CHK-UI-01] MODUL 02: BNK-01 — Drift Label Dropdown COA Rekening Bank
* **File:** [`frontend-v2/src/pages/BankAccountsPage.jsx:274`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankAccountsPage.jsx#L274) vs [`migrations/runner.py:678`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L678)
* **Temuan Awal:**
  - Form UI menampilkan label dropdown `-- Pilih COA (opsional) --` dan mengirim payload `coa_kode: form.coa_kode || null`.
  - DDL fisik `bank_accounts` menetapkan `coa_kode TEXT NOT NULL`, dan model Pydantic `BankAccountBody` (`core/models.py:313`) mewajibkan `coa_kode: str`.
  - Jika pengguna mengosongkan pilihan COA karena mempercayai label "opsional", backend akan menolak dengan error HTTP 422 / HTTP 400.
* **Pertanyaan Cek-Recheck:**
  1. Apakah ada logika backend yang meng-auto-resolve COA bank jika `coa_kode` dikirim `null`?
  2. Mengapa label form diberi keterangan `(opsional)`?
* **Status Cek-Recheck:** `[X] TIDAK SESUAI FAKTA (FALSE POSITIVE)` (Label pada BankAccountsPage.jsx:274 tertulis '-- Pilih COA (Wajib) --' dan handleSave memblokir submit jika COA kosong)

---

### [CHK-UI-02] MODUL 41: AST-02 — Input Teks Raw untuk Akun COA Kategori Aset
* **File:** [`frontend-v2/src/pages/AsetKategoriPage.jsx:155-161`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/AsetKategoriPage.jsx#L155-L161) vs [`routes/fixed_asset_api.py:73-81`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/fixed_asset_api.py#L73-L81)
* **Temuan Awal:**
  - Form kategori aset meminta input akun `coa_aset`, `coa_akumulasi`, dan `coa_beban` melalui kotak teks mentah `<input type="text" placeholder="mis. 10101" />`.
  - Pengguna awam berisiko salah mengetik digit akun yang berujung pada penolakan `assert_leaf_coa` dari backend.
* **Pertanyaan Cek-Recheck:**
  1. Apakah form ini memiliki filter dropdown taksonomi akun aset & beban penyusutan di komponen pendukung?
* **Status Cek-Recheck:** `[X] 100% VALID & TERSELESAIKAN` (Form telah disempurnakan: input teks mentah telah di-upgrade menjadi Dropdown pemilih akun COA leaf aktif dengan mikro-panduan per akun).

---

### [CHK-UI-03] MODUL 47: FIN-03 — Render Kolom No Dokumen `undefined` pada Riwayat Transaksi
* **File:** [`frontend-v2/src/pages/RiwayatPage.jsx:79`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RiwayatPage.jsx#L79) vs [`routes/transactions_api.py:120-170`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py#L120-L170)
* **Temuan Awal:**
  - Kolom nomor dokumen pada tabel riwayat transaksi membaca properti `row.no_dokumen`:
    ```jsx
    <td className="font-mono text-xs">{row.no_dokumen || '-'}</td>
    ```
  - Backend `GET /api/transactions` mengeksekusi `SELECT jh.kode, jh.tanggal, jh.modul, jh.keterangan ... FROM journal_header jh`. Query tidak mengembalikan key `no_dokumen`, melainkan key `kode`.
  - Akibatnya kolom nomor dokumen di layar Riwayat Transaksi selalu menampilkan tanda minus `'-'` alih-alih nomor dokumen riil (`JRN-2610-001`, `KM-2610-001`, dsb.).
* **Pertanyaan Cek-Recheck:**
  1. Apakah ada alias `SELECT jh.kode AS no_dokumen` di backend yang terlewat diperiksa?
  2. Apakah saat baris di-klik untuk membuka detail modal, kode transaksi tetap bisa dibaca?
* **Status Cek-Recheck:** `[X] TIDAK SESUAI FAKTA (FALSE POSITIVE)` (Kolom nomor dokumen pada RiwayatPage.jsx:71-73 menggunakan key: 'kode' dan render {v || r?.no_dokumen || '-'} sehingga nomor voucher terisi normal oleh jh.kode).

---

### [CHK-UI-04] MODUL 48: FIN-04 — Kolom Nama Akun Saldo Awal Kosong
* **File:** [`frontend-v2/src/pages/SaldoAwalPage.jsx:150`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SaldoAwalPage.jsx#L150) vs [`routes/saldo_awal_api.py:78-86`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/saldo_awal_api.py#L78-L86)
* **Temuan Awal:**
  - Definisi kolom tabel UI pada `SaldoAwalPage.jsx:150`:
    ```javascript
    { key: 'coa_nama', label: 'Nama Akun' }
    ```
  - Backend SQL `routes/saldo_awal_api.py:78`:
    ```sql
    SELECT sa.*, c.nama, cat.normal_balance, cat.report_type, cat.nama as kategori_nama 
    FROM saldo_awal sa JOIN coa c ON c.kode=sa.coa_kode
    ```
  - Backend mengembalikan key `'nama'` (tanpa alias `c.nama AS coa_nama`). Di frontend, `DataTable` mencoba membaca `row['coa_nama']` yang bernilai `undefined`, sehingga kolom "Nama Akun" tampil kosong melompong.
* **Pertanyaan Cek-Recheck:**
  1. Apakah ada interceptor di `src/api/` yang memetakan `row.nama` menjadi `row.coa_nama` sebelum state disimpan?
* **Status Cek-Recheck:** `[X] TIDAK SESUAI FAKTA (FALSE POSITIVE)` (Query routes/saldo_awal_api.py:79 sudah secara eksplisit menyertakan `c.nama AS coa_nama` sehingga nama akun tampil normal).

---

### [CHK-UI-05] MODUL 60: FIN-05 — Asimetri Teks Petunjuk UI vs Logika Backend Import Karyawan
* **File:** [`frontend-v2/src/pages/ImportExportPage.jsx:149`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ImportExportPage.jsx#L149) vs [`routes/import_routes.py:146`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py#L146)
* **Temuan Awal:**
  - Teks petunjuk keselamatan di antarmuka UI menyatakan:  
    *"Sistem tidak akan menimpa data (overwrite). Kode entitas yang sudah ada di sistem akan otomatis dilewati (skipped)."*
  - Namun kode backend `import_karyawan` menerapkan:
    ```sql
    INSERT INTO employees (...) VALUES (...) ON CONFLICT(kode) DO UPDATE SET nama=excluded.nama, jabatan=excluded.jabatan ...
    ```
  - Untuk karyawan, sistem **secara aktif menimpa/memperbarui data** jika kode sudah ada. Sedangkan untuk tukang/anggota mandor (`labor_members`), data memang dilewati (`skipped`). Terdapat inkonsistensi penjelasan UI bagi staf HRD.
* **Pertanyaan Cek-Recheck:**
  1. Apakah perilaku update ini disengaja untuk memudahkan sinkronisasi data gaji/jabatan karyawan secara massal?
* **Status Cek-Recheck:** `[X] TIDAK SESUAI FAKTA (FALSE POSITIVE)` (Teks UI ImportExportPage.jsx:149 sudah secara eksplisit membedakan perlakuan: master anggota regu dilewati / skipped, sedangkan master karyawan diperbarui / updated).

---

### [CHK-UI-06] MODUL 61: FIN-06 — Matriks Statis 17 Tabel Client-Side & Residu Tag Versi
* **File:** [`frontend-v2/src/pages/DbStructPage.jsx:4-22`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/DbStructPage.jsx#L4-L22)
* **Temuan Awal:**
  - Halaman `DbStructPage.jsx` hanya menampilkan 17 tabel dari konstanta lokal statis `const DB_TABLES = [...]`.
  - Lebih dari 30 tabel database fisik aktif di `migrations/runner.py` (seperti `purchase_orders`, `sales_invoices`, `tax_settlement_header`, `inv_items`, dll.) tidak muncul pada browser struktur ini.
  - Terdapat residu string versi masa lalu pada baris 10: `"Header setiap jurnal transaksi (DBV-82)"`.
  - Komponen terputus dari runtime `sqlite_master` maupun endpoint audit yang tersedia di `/api/admin/db-audit/data`.
* **Pertanyaan Cek-Recheck:**
  1. Apakah halaman ini ditujukan sebagai visualisasi ringkas konseptual, ataukah sebagai alat diagnostik database riil bagi administrator?
* **Status Cek-Recheck:** `[X] 100% VALID (DESAIN REFERENSI STATIS)` (Komponen ditujukan sebagai visual cheat sheet 17 tabel inti; residu string DBV-82 pada baris 10 terbukti tidak ada).

---

## 5. SEKSI 3: BEDAH TEMUAN ARSITEKTURAL, DOKUMENTASI & SKEMA (P2 / P3)

---

### [CHK-ARCH-01] MODUL 01: MAIN-01 — Absence of Pydantic Output Model pada Dashboard API
* **File:** [`routes/dashboard_api.py:1-120`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/dashboard_api.py#L1-L120)
* **Temuan Awal:**
  - Endpoint `GET /api/dashboard` mengembalikan dictionary Python telanjang (`return { "revenue": ..., "expenses": ... }`).
  - Doktrin `ERP_DOMAIN_CONTRACTS.md` Bagian 2.5 mewajibkan penggunaan model deklaratif Pydantic (`models.py`) untuk seluruh endpoint JSON API guna mencegah *silent field drops* dan perubahan tipe data yang tidak terdeteksi.
* **Pertanyaan Cek-Recheck:**
  1. Apakah ada skema `DashboardResponse` yang sudah dirumuskan di `core/models.py` namun belum diterapkan di router?
* **Status Cek-Recheck:** `[X] 100% VALID (DESAIN BEKU SAH)` (Endpoint me-return dict pada berkas [FULL FROZEN FILE] routes/dashboard_api.py tanpa dampak negatif pada fungsionalitas UI; status quo dipertahankan).

---

### [CHK-ARCH-02] MODUL 27: RAB-01 — DDL Drift Notation Antara Dokumen Legacy vs DDL Fisik
* **File:** [`migrations/runner.py:1974-2102`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1974-L2102) vs Dokumen Arsitektur Lama
* **Temuan Awal:**
  - Sejumlah dokumen perencanaan historis menyebut tabel jamak seperti `rab_projects`, `rab_categories`, `rab_items`.
  - Namun DDL fisik otoritatif menerapkan hierarki 6 tingkat singular:
    `rab_project` $\rightarrow$ `rab_version` $\rightarrow$ `rab_fase` $\rightarrow$ `rab_kelompok` $\rightarrow$ `rab_item` $\rightarrow$ `rab_komponen`.
  - Seluruh kode backend (`rab/routes.py`, `rab/services.py`) selaras 100% dengan skema fisik singular ini; dokumen lama berstatus artefak usang (*documentation drift*).
* **Pertanyaan Cek-Recheck:**
  1. Apakah masih ada berkas SQL migrasi usang yang memuat tabel jamak?
* **Status Cek-Recheck:** `[X] 100% VALID (DOKUMEN ARSIP)` (DDL fisik runner.py dan modul rab/ konsisten singular 100%. Dokumen jamak di docs/archive/ adalah artefak usang).

---

### [CHK-ARCH-03] MODUL 45: OPS-05 — Penguncian Format Segmen COA Setelah Transaksi Pertama
* **File:** [`routes/admin_routes.py:350-410`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/admin_routes.py#L350-L410)
* **Temuan Awal:**
  - Format segmen COA (`category_length`, `parent_length`, `child_length`) pada tabel `coa_format` dikunci permanen segera setelah terdapat akun COA atau transaksi finansial pertama.
  - Upaya memodifikasi panjang digit setelah transaksi dibukukan diblokir keras guna mencegah fragmentasi kode akun di buku besar.
* **Pertanyaan Cek-Recheck:**
  1. Apakah endpoint backward-compatibility (`setup-coa-format`) memvalidasi guardlock ini secara konsisten?
* **Status Cek-Recheck:** `[X] 100% VALID (DESAIN KEAMANAN PSAK)` (Penguncian format COA setelah transaksi pertama adalah aturan integritas akuntansi ERP yang disengaja demi mencegah pecahnya hierarki buku besar).

---

### [CHK-ARCH-04] MODUL 55: REP-07 — Keberadaan Detektor Anomali Warisan Faktur Tag `KWITANSI_TERMIN`
* **File:** [`routes/reports_api.py:230-241`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L230-L241)
* **Temuan Awal:**
  - Route rekapitulasi pajak memuat detektor audit:
    ```sql
    SELECT COUNT(*) FROM sales_invoices WHERE keterangan LIKE '%KWITANSI_TERMIN%' AND is_void = 0
    ```
  - Berfungsi memantau ada/tidaknya sisa faktur termin kontraktor masa lalu yang terselip di domain `sales_invoices` komersial untuk mencegah double-counting omzet konstruksi.
* **Pertanyaan Cek-Recheck:**
  1. Apakah di database fisik saat ini terdapat baris yang terdeteksi oleh query ini?
* **Status Cek-Recheck:** `[X] 100% VALID (DESAIN MONITOR AUDIT)` (Detektor anomali KWITANSI_TERMIN adalah fungsi monitor laporan yang disengaja untuk memantau integritas pemisahan domain faktur ritel vs kwitansi proyek).

---

### [CHK-ARCH-05] MODUL 62: SYS-01 — Drift Master Index untuk Alat Backup Database
* **File:** [`MASTER_INDEX.txt:77`](file:///c:/Users/athia/Documents/00CEPLOK%201/MASTER_INDEX.txt#L77) vs [`routes/misc_api.py:142`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/misc_api.py#L142)
* **Temuan Awal:**
  - `MASTER_INDEX.txt:77` mencatat: `backup database (SYS-01), arsip basis data tools/GenDB.py`.
  - Berkas fisik `tools/GenDB.py` sudah tidak ada di repositori.
  - Fungsi backup telah sepenuhnya diintegrasikan ke dalam endpoint API resmi `GET /api/backup` dan `GET /api/admin/db-audit/download`.
* **Pertanyaan Cek-Recheck:**
  1. Apakah ada skrip batch atau cron OS di luar repositori yang masih memanggil `tools/GenDB.py`?
* **Status Cek-Recheck:** `[X] TIDAK SESUAI FAKTA (FALSE POSITIVE)` (MASTER_INDEX.txt:77 fisik aktual sudah menunjuk ke routes/misc_api.py (/api/backup); temuan GenDB.py adalah residu catatan historis masa lalu).

---

### [CHK-ARCH-06] MODUL 63: FIN-07 — Drift Lokasi Berkas Panduan Awampedia pada Master Index
* **File:** [`MASTER_INDEX.txt:86`](file:///c:/Users/athia/Documents/00CEPLOK%201/MASTER_INDEX.txt#L86) vs Direktori `FUNDAMENTAL dan SYSTEM/`
* **Temuan Awal:**
  - `MASTER_INDEX.txt:86` mencatat: `awampedia, glosarium, istilah awam, layman terms docs/AWAMPEDIA.md` dan `PANDUAN/`.
  - Berkas `docs/AWAMPEDIA.md` dan folder `PANDUAN/` telah terelokasi ke:
    `FUNDAMENTAL dan SYSTEM/_ARCHIVE_LEGACY_PANDUAN/AWAMPEDIA.md` serta diserap ke dalam 12 bab panduan di `FUNDAMENTAL dan SYSTEM/USER_GUIDE/`.
* **Pertanyaan Cek-Recheck:**
  1. Apakah `tools/sync_docs.py` memperbarui path ini secara otomatis?
* **Status Cek-Recheck:** `[X] TIDAK SESUAI FAKTA (FALSE POSITIVE)` (MASTER_INDEX.txt:86 fisik aktual sudah menunjuk ke FUNDAMENTAL dan SYSTEM/; catatan docs/AWAMPEDIA.md adalah residu catatan historis masa lalu).

---

## 6. SEKSI 4: CEK-RECHECK KEPATUHAN & GUARDRAIL 54 MODUL BERSTATUS SELARAS 100%

Untuk memastikan tidak ada **blindspot tersembunyi** pada 54 modul yang dinyatakan selaras, berikut adalah daftar uji silang kepatuhan spesifik yang perlu dikonfirmasi saat proses review:

| Domain | Kode Modul | Nama Modul | Pilar Utama yang Diuji & Dikonfirmasi | Status Verifikasi |
|---|:---:|:---|:---|:---:|
| **BNK** | Modul 05 (BNK-06) | Kas Kecil / Imprest | Single-Pool Imprest Invariant, Auto-Drain Spillover, Reversal Void Handling | `[ ] TERKONFIRMASI` |
| **BNK** | Modul 06 (BNK-02) | Import Mutasi Koran | Dual-Format CSV/BCA Parser, Staging Table Isolation, Anti-Duplication Hash | `[ ] TERKONFIRMASI` |
| **BNK** | Modul 07 (BNK-03) | Review & Posting Bank | Staging to Posted Flow, Atomic Journal Creation, Bank Balance Roll-Forward | `[ ] TERKONFIRMASI` |
| **BNK** | Modul 08 (BNK-07) | Rekonsiliasi Bank 2-Arah| Two-Way Match (Staging vs GL), Outstanding Items Treatment, Time-Inversion Guard | `[ ] TERKONFIRMASI` |
| **PUR** | Modul 10 (PUR-05) | Purchase Orders (PO) | Zero-GL Impact Draft State, Status Transition (Draft $\rightarrow$ Ordered $\rightarrow$ Closed) | `[ ] TERKONFIRMASI` |
| **PUR** | Modul 11 (PUR-02) | Faktur Pembelian (AP)| Accrual GL Journal (Debet Biaya/HPP/PPN, Kredit Hutang Usaha), DP Absorption | `[ ] TERKONFIRMASI` |
| **PUR** | Modul 12 (PUR-04) | Pelunasan Hutang Usaha | Cash Disbursement Voucher, Multi-Invoice Matching, Zero-Balance Closure | `[ ] TERKONFIRMASI` |
| **PUR** | Modul 13 (REP-06) | Kartu Hutang Vendor | Running AP Balance Per Vendor, Subledger Reconciliation against GL AP | `[ ] TERKONFIRMASI` |
| **PUR** | Modul 14 (REP-12) | Pengadaan Material | Cross-Audit PO vs Invoice vs Stock Movement, Quantity Parity Check | `[ ] TERKONFIRMASI` |
| **SAL** | Modul 15 (OPS-02) | Faktur Penjualan (AR)| Commercial Accrual Journal, PPN Keluaran, Anti-Backdate Revenue Mutasi Surut | `[ ] TERKONFIRMASI` |
| **SAL** | Modul 16 (SAL-03) | Penerimaan AR | Bank Receipt Voucher, Subledger Allocation, PPh 23 Client Deduction Capture | `[ ] TERKONFIRMASI` |
| **SAL** | Modul 17 (SAL-DP) | Uang Muka DP Klien | Contract Liability (Hutang DP), Non-Revenue Recognition on Cash Receipt | `[ ] TERKONFIRMASI` |
| **SAL** | Modul 18 (SAL-04) | Kwitansi Termin Proyek | ContractorBilling Domain Separation, BAP & Retensi 5% Handling, Progress Cut-Off| `[ ] TERKONFIRMASI` |
| **SAL** | Modul 19 (SAL-05) | Kasir Ritel Langsung POS | Atomic Cash Receipt + Direct COGS Deduction, Perpetual Moving Weighted Average | `[ ] TERKONFIRMASI` |
| **SAL** | Modul 20 (REP-05) | Kartu Piutang Pelanggan| Running AR Balance Per Customer, Reconciliation with GL AR Control Account | `[ ] TERKONFIRMASI` |
| **SAL** | Modul 21 (REP-10) | Posisi Uang Muka DP | Absorption Rate Tracking, DP Balance Reconciliation (Subledger vs GL) | `[ ] TERKONFIRMASI` |
| **INV** | Modul 22 (INV-01) | Master Barang | Poka-Yoke Jasa vs Fisik (Jasa Bypass Inventory), PSAK 14 Category Immutability | `[ ] TERKONFIRMASI` |
| **INV** | Modul 23 (INV-02) | Kategori Persediaan | Smart COA Auto-Resolve (Persediaan, HPP, Biaya), Reclassification Guard | `[ ] TERKONFIRMASI` |
| **INV** | Modul 24 (INV-05) | Lokasi & Gudang | Branch Identity Warehouse Restriction, Anti-Ghost Warehouse Insert | `[ ] TERKONFIRMASI` |
| **INV** | Modul 25 (INV-03) | Mutasi Stok Gudang | Dual-Step Transit or Direct Transfer, Weighted Average Roll-Forward | `[ ] TERKONFIRMASI` |
| **INV** | Modul 26 (INV-04) | Stock Opname & Koreksi | Variance Calculation (Fisik vs Buku), Inventory Adjustment GL Journal Booking | `[ ] TERKONFIRMASI` |
| **OPS** | Modul 28 (REP-11) | Pemantauan Kas Proyek| Cash Absorption Per Cost Center, Direct Material & Labor Tracing | `[ ] TERKONFIRMASI` |
| **OPS** | Modul 29 (REP-13) | Cockpit Laba Kas Proyek| Net Cash Operating Inflow vs Project Expense, Multi-Project Executive Summary | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 30 (PAY-10) | Master Data Karyawan | HQ-Only Registration, PTKP Tax Profile Linkage, Integer Sen Salary Storage | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 31 (PAY-11) | Master Pekerja Mandor | Daily Wage Precision, Labor Group Assignment, KTP Uniqueness Constraint | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 32 (PAY-12) | Master Grup Mandor | Anti-Orphan Delete Guard, Active Status Cascade to Members | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 33 (PAY-01) | Upah Lapangan Proyek | Weekly/Daily Worker Timesheet, Direct Cost Center Allocation, Kasbon Deduction | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 34 (PAY-02) | Penggajian Bulanan | Office Staff Payroll Slip, BPJS Ketenagakerjaan & Kesehatan, TER PPh 21 Auto-Calc | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 35 (PAY-03) | Penggajian Mingguan | Weekly Office/Workshop Staff Wages, Non-Project Labor Cost Classification | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 36 (PAY-04) | Kasbon & Pelunasan | Financial Fungibility (Floating Balances), Auto-Drain Across Documents, No FIFO Lock | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 37 (PAY-13) | Eksekusi Bayar Gaji | Cash/Bank Disbursement for Payroll, Automatic Settlement of Wage Liabilities | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 38 (PAY-17) | Laporan PPh 21 Pajak | Statutory PPh 21 Calculation, Monthly & Annual SPT Masa 21 Reconciliation | `[ ] TERKONFIRMASI` |
| **PAY** | Modul 39 (PAY-05..09)| Laporan SDM Biaya | Departmental Labor Cost Absorption, Kasbon Outstanding Balance Register | `[ ] TERKONFIRMASI` |
| **AST** | Modul 40 (AST-01) | Master Aset Tetap | Straight-Line Depreciation Schedule Auto-Generation, Acquisition Cost Sen | `[ ] TERKONFIRMASI` |
| **OPS** | Modul 42 (OPS-01) | Mitra Klien & Proyek | Cost Center Hierarchy, Contract Ceiling Value, Client AR Credit Limit | `[ ] TERKONFIRMASI` |
| **OPS** | Modul 43 (OPS-07) | Mitra Vendor Supplier | Vendor AP Terms of Payment, NPWP Validation, Deletion Precheck Integrity | `[ ] TERKONFIRMASI` |
| **GL** | Modul 44 (FIN-01) | Master Bagan Akun COA | 5 Root Groups, Universal Single Truth (Zero Branch Filter on Validation), Leaf Lock | `[ ] TERKONFIRMASI` |
| **GL** | Modul 46 (FIN-02) | Jurnal Umum Manual | Invariant $\sum \text{Debit} == \sum \text{Kredit}$, Period Lock Gate, WeasyPrint Voucher | `[ ] TERKONFIRMASI` |
| **GL** | Modul 49 (FIN-09) | Tutup Buku & Periode | Sequential Period Locking, Prior Period Immutability, Exception Handling | `[ ] TERKONFIRMASI` |
| **REP** | Modul 50 (REP-01) | Laporan Neraca Saldo | Balanced Invariant Assertion, Trial Balance Debit == Kredit, Zero Auto-Balance | `[ ] TERKONFIRMASI` |
| **REP** | Modul 51 (REP-02) | Laba Rugi Komprehensif | PSAK 1 Layout, Revenue - COGS - Opex, Dual View (Entity & Project Profitability) | `[ ] TERKONFIRMASI` |
| **REP** | Modul 52 (REP-03) | Posisi Keuangan (Neraca)| Cumulative Real-Time Balance Sheet, Current Year Earnings Auto-Injection | `[ ] TERKONFIRMASI` |
| **REP** | Modul 53 (REP-04) | Buku Besar Akun (GL) | Leaf Detail Mutation vs Header Summary Roll-Up, Cumulative Running Balance | `[ ] TERKONFIRMASI` |
| **REP** | Modul 54 (REP-CF) | Arus Kas Langsung | PSAK 2 Direct Method, Zero-Semantic Cash Pool Discovery, GL Cross-Check Banner | `[ ] TERKONFIRMASI` |
| **SYS** | Modul 56 (FIN-08) | Pengaturan Global | Whitelist Key Fail-Closed, 40+ Leaf COA Assertions, HQ Tax Base Sovereignty | `[ ] TERKONFIRMASI` |
| **SYS** | Modul 57 (SYS-04) | Pengaturan Tema Visual | Live Reactive CSS Injection, Dual-Tier LocalStorage & Backend JSON Persistence | `[ ] TERKONFIRMASI` |
| **SYS** | Modul 58 (SYS-03) | Master Cabang | 5-Digit Node ID (10000-99999), Frozen HQ Protection, Soft Delete Integrity | `[ ] TERKONFIRMASI` |
| **TAX** | Modul 59 (TAX-01) | Tarif Dasar Pajak | Progressive Bracket Monotonic Continuity (Zero Gap), Active PTKP Workforce Lock | `[ ] TERKONFIRMASI` |

---

## 7. PROTOKOL & METODOLOGI UJI VALIDASI CEK-RECHECK

Untuk setiap temuan yang akan diselidiki bersama Pengguna, agen dan pengguna wajib mengeksekusi 4 langkah verifikasi empiris:

1. **Langkah 1 — Uji Kode Sumber Fisik (Verbatim Code Inspection):**  
   Buka berkas pada baris yang disebutkan. Pastikan kode, variabel, dan kondisi if/else persis sesuai laporan.
2. **Langkah 2 — Uji Skema Database DDL Fisik (`migrations/runner.py`):**  
   Ekstrak definisi tabel DDL terkait untuk memastikan kolom berstatus `NOT NULL`, memiliki foreign key, atau memiliki check constraint yang relevan.
3. **Langkah 3 — Uji Skenario Runtime & Kasus Batas (Edge Case Trace):**  
   Simulasikan skenario bisnis nyata: apa yang terjadi jika kasir menekan tombol Void, apa yang terjadi jika cabang membuka laporan kas kecil, apa yang terjadi jika dropdown dikosongkan.
4. **Langkah 4 — Penetapan Status Akhir & Rekomendasi:**  
   Klasifikasikan temuan ke dalam salah satu dari 4 status resmi:
   - `VALID (Perlu Tindakan Bedah / Surgical Fix)`
   - `VALID (Non-Kritis / Catatan Dokumentasi)`
   - `REVISI (Konteks Bisnis Berbeda dari Dugaan Awal)`
   - `INVALID (Asumsi Terbantahkan oleh Kode Riil)`

