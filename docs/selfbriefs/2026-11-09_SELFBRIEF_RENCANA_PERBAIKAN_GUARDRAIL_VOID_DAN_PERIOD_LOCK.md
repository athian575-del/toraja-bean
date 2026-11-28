# DOKUMEN SELF-BRIEF & RENCANA PERBAIKAN BEDAH: PENGUNCIAN MUTLAK FITUR VOID SETELAH TUTUP BUKU (PERIOD LOCK ENFORCEMENT)
> **Tanggal Evaluasi:** 09 November 2026  
> **Status Dokumen:** RATIFIED WORKPLAN & ARCHITECTURAL BLUEPRINT  
> **Dasar Hukum & Kepatuhan:** PSAK 1 (Penyajian Laporan Keuangan), PSAK 25 (Kebijakan Akuntansi, Perubahan Estimasi, dan Kesalahan), Doktrin Single Foundation DBV-87, AGENT_PROTOCOL.md §4  

---

## 1. PRE-TASK DECLARATION & SCHEMA EXTRACTION

Sesuai dengan `AGENT_PROTOCOL.md` §4, sebelum perbaikan kode dieksekusi, agen mendeklarasikan parameter teknis dan mengekstrak skema fisik DDL dari `migrations/runner.py`.

### A. Metadata Parameter
* **Modules:** `M-006` (Period Lock & Financial Closing), `FIN-01` (General Ledger & Journal Service), `PAY-03` (Payroll Payment Service), `SAL-01` (Contractor Billing / Kwitansi), `TAX-01` (Tax Settlement).
* **Domain:** `FIN`, `PAY`, `SAL`, `TAX`.
* **DB Tables:** `journal_header`, `payment_out_header`, `kwitansi`, `tax_settlement_header`, `period_lock`.
* **Cross-Domain:** Ya (Guardrail period lock adalah proteksi lintas-domain yang mengunci seluruh transaksi pembukuan).

### B. Verbatim Schema Extraction (DDL Fisik dari `migrations/runner.py`)
```sql
=== journal_header ===
CREATE TABLE IF NOT EXISTS journal_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        modul       TEXT NOT NULL,
        keterangan  TEXT DEFAULT '',
        created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        is_void     INTEGER DEFAULT 0,
        void_at     TEXT DEFAULT '',
        void_by     TEXT DEFAULT '',
        void_reason TEXT DEFAULT '',
        approved_by TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced   INTEGER NOT NULL DEFAULT 0,
        synced_at   TEXT DEFAULT NULL,
        source_type TEXT DEFAULT '',
        source_kode TEXT DEFAULT '',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        no_ref_eksternal TEXT NOT NULL DEFAULT '',
        reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
        version     INTEGER NOT NULL DEFAULT 1,
        is_active   INTEGER DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
);

=== payment_out_header ===
CREATE TABLE IF NOT EXISTS payment_out_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
        status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
                           CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        anchor_1 TEXT DEFAULT NULL,
        anchor_2 TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
);

=== kwitansi ===
CREATE TABLE IF NOT EXISTS kwitansi (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
        status                   TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','POSTED','VOID')),
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        -- (Kolom moneter integer sen, potongan termin, pajak & audit trail)
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
);

=== tax_settlement_header ===
CREATE TABLE IF NOT EXISTS tax_settlement_header (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        periode                  TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        status                   TEXT DEFAULT 'Draft',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        version                  INTEGER NOT NULL DEFAULT 1,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)
);

=== period_lock ===
CREATE TABLE IF NOT EXISTS period_lock (
        periode       TEXT NOT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        status        TEXT DEFAULT 'OPEN' CHECK (status IN ('OPEN','PENDING_APPROVAL','LOCKED')),
        locked_by     TEXT DEFAULT '',
        locked_at     TEXT DEFAULT '',
        approved_by   TEXT DEFAULT '',
        approved_at   TEXT DEFAULT '',
        PRIMARY KEY (periode, branch_id)
);
```

---

## 2. LANDASAN BISNIS & TEORI AKUNTANSI (PSAK & ERP GOVERNANCE)

### A. Doktrin 2 Fase Transaksi: Sebelum vs Sesudah Tutup Buku
1. **Fase 1: Sebelum Tutup Buku (`status = 'OPEN'`)**
   * Buku besar dan neraca saldo periode berjalan masih bersifat dinamis (*liquid*).
   * **VOID adalah jalan keluar terbaik, sah, dan dianjurkan** jika terjadi kesalahan input atau pembatalan transaksi bisnis.
   * Mekanisme pembatalan wajib mematuhi aturan akuntansi *Append-Only Reversal Entry* (`REV-`), memulihkan status tagihan/hak subledger, dan menautkan audit trail lengkap tanpa menghapus data fisik (*Zero Hard-Delete*).
2. **Fase 2: Setelah Tutup Buku (`status = 'LOCKED'`)**
   * Buku besar, neraca saldo, dan laporan keuangan periode tersebut telah dibekukan (*frozen*), disahkan pimpinan, dan menjadi dasar pelaporan eksternal (pajak/auditor).
   * **SELURUH FITUR VOID WAJIB TERKUNCI MUTLAK.**
   * Mengubah status dokumen periode terkunci menjadi `VOID` akan memicu **Mutasi Surut Retroaktif (*Retroactive Tampering*)**, yang merusak saldo awal periode berikutnya dan membatalkan hasil audit buku besar.
   * Koreksi atas transaksi periode terkunci **HANYA SAH** melalui:
     - **Jurnal Penyesuaian (Adjustment Entry)** di periode aktif berjalan, atau
     - **Koreksi Periode Lalu (Prior Period Adjustment)** sesuai PSAK 25 untuk kesalahan material antar-tahun buku.

---

## 3. AUDIT BUKTI VERBATIM KODE LAMA & IDENTIFIKASI CELAH (VERBATIM PROOFS)

### A. Area yang SUDAH Terkunci Rapat
Kode eksisting telah mengunci aksi VOID pada:
1. `routes/sales_api.py: void_invoice` (Baris 746):
   `if inv['status'] != 'DRAFT': check_period_lock(c, inv['tanggal'])`
2. `routes/sales_api.py: void_payment_in` (Baris 1379-1380):
   `if pay.get('status') != 'DRAFT': check_period_lock(c, pay['tanggal'])`
3. `routes/purchase_api.py: void_purchase_invoice` (Baris 854):
   `if inv['status'] != 'DRAFT': check_period_lock(c, inv['tanggal'])`
4. `routes/purchase_api.py: void_payment_out` (Baris 1528-1529):
   `if pay['status'] != 'DRAFT': check_period_lock(c, pay['tanggal'])`
5. `routes/direct_sales_api.py: void_direct_cash_sale` (Baris 771):
   `check_period_lock(c, inv["tanggal"])`
6. `routes/customer_dp_api.py: _void_dp_core` (Baris 1168):
   `check_period_lock(c, dp_hdr["tanggal"])`
7. `routes/inventory_api.py: _void_movement_core` (Baris 1322):
   `_check_period_lock(c, mv.get("tgl_transaksi") or "")`

---

### B. Celah Kritis yang Belum Terlindungi (The 4 Vulnerabilities)

#### 1. Jantung Mesin Jurnal GL: `core/journal_service.py` (Baris 150–151)
```python
# KODE SAAT INI (BERBAHAYA):
current_date = get_current_date_str()
...
# 7. Enforce Current Date Period Lock
_check_period_lock(c, current_date)
```
* **Masalah:** Fungsi `void_journal()` hanya memvalidasi `current_date` (tanggal hari ini di bulan berjalan). Fungsi **TIDAK PERNAH** memeriksa `_check_period_lock(c, orig_header['tanggal'])`.
* **Dampak:** Jika September `LOCKED` dan November `OPEN`, pemanggilan `void_journal` untuk dokumen September tetap lolos! Baris 245 mengeksekusi `UPDATE journal_header SET is_void=1 WHERE kode=?`, merusak buku besar September yang sudah ditutup!

#### 2. Layanan Pembayaran Payroll: `payroll/services/payroll_payment_service.py` (Baris 439–462)
```python
# KODE SAAT INI (BERBAHAYA):
def void(c, kode, user_id=None):
    ...
    payment = Repo.get_payment(c, kode, get_current_branch_id(c))
    ...
    if payment['status'] == 'POSTED':
        void_journal(c, payment['journal_kode'], 'Void pembayaran payroll', user_id)
    c.execute("UPDATE payment_out_header SET status='VOID' WHERE kode=?", (kode,))
```
* **Masalah:** Tidak ada pemanggilan `check_period_lock(c, payment['tanggal'])`.
* **Dampak:** Pembayaran gaji dari bulan yang sudah `LOCKED` bebas di-void, slip gaji dikembalikan menjadi `UNPAID`, dan kas keluar dibatalkan surut.

#### 3. Kwitansi Termin Prestasi: `routes/contractor_billing_api.py` (Baris 1474–1476)
```python
# KODE SAAT INI (BERBAHAYA):
tgl_void = (body.tanggal_void or "").strip() or get_current_date_str()
check_period_lock(c, tgl_void)
```
* **Masalah:** Hanya memvalidasi `tgl_void` (tanggal eksekusi pembatalan hari ini), **TIDAK** memvalidasi tanggal terbit kwitansi asli `inv['tanggal']`.
* **Dampak:** Kwitansi termin proyek dari bulan yang sudah ditutup dapat di-void di bulan baru.

#### 4. Penyelesaian Pajak: `core/tax_settlement_service.py` (Baris 487–505)
```python
# KODE SAAT INI (BERBAHAYA):
def void_settlement(c, kode: str, reason: str, username: str, branch_id: int) -> dict:
    ...
    if header["status"] == "Posted" and header.get("journal_ref_posting_kode"):
        rev_jnl = void_journal(...)
    c.execute("UPDATE tax_settlement_header SET status = 'Void' ...")
```
* **Masalah:** Tidak ada pengecekan status period lock pada `header['tanggal']` atau `header['periode']`.

---

## 4. RENCANA EKSEKUSI BEDAH PRESISI (SURGICAL WORKPLAN)

Perbaikan akan dieksekusi dengan pendekatan 3 lapis proteksi:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        LAPISAN 1: FRONTEND UI                          │
│ Tombol VOID otomatis DISABLED + Tooltip jika tanggal dokumen LOCKED   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                    LAPISAN 2: SERVICE & ROUTE GATE                     │
│ check_period_lock(c, doc['tanggal']) menolak 400 sebelum mutasi status │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│                  LAPISAN 3: KERNEL GL (SINGLE CHOKEPOINT)              │
│ void_journal menolak 400 mutlak jika orig_header['tanggal'] LOCKED     │
└────────────────────────────────────────────────────────────────────────┘
```

### Langkah 1: Kunci Universal di Jantung Mesin GL (`core/journal_service.py`)
Pada fungsi `void_journal()`:
1. Sisipkan validasi tanggal dokumen asli tepat setelah pengecekan tanggal saat ini:
   ```python
   # 7. Enforce Period Lock on Both Original Document and Current Reversal Date
   _check_period_lock(c, str(orig_header['tanggal']))  # TOLAK jika periode asal sudah LOCKED
   _check_period_lock(c, current_date)                 # TOLAK jika periode reversal saat ini LOCKED
   ```
2. Dampak: Sebagai *single chokepoint*, penolakan di `void_journal` akan secara otomatis melindungi seluruh pemanggil yang mencoba mereversal jurnal dari periode terkunci.

### Langkah 2: Kunci Operasional pada Payroll Payment Service (`payroll/services/payroll_payment_service.py`)
Pada method `PayrollPaymentService.void()`:
1. Sebelum memanggil `void_journal` dan sebelum mengupdate status `payment_out_header`:
   ```python
   if payment['status'] != 'DRAFT':
       check_period_lock(c, str(payment['tanggal']))
   ```

### Langkah 3: Kunci Operasional pada Kwitansi Termin Proyek (`routes/contractor_billing_api.py`)
Pada fungsi `void_contractor_billing()`:
1. Validasi kedua tanggal:
   ```python
   # 3. Validasi Period Lock untuk Tanggal Terbit Asli dan Tanggal Void
   check_period_lock(c, str(inv['tanggal']))  # Kunci dokumen asal jika periode sudah ditutup
   tgl_void = (body.tanggal_void or "").strip() or get_current_date_str()
   check_period_lock(c, tgl_void)             # Kunci transaksi hari ini jika periode hari ini ditutup
   ```

### Langkah 4: Kunci Operasional pada Penyelesaian Pajak (`core/tax_settlement_service.py`)
Pada fungsi `void_settlement()`:
1. Validasi tanggal dokumen settlement pajak:
   ```python
   from core.utils import check_period_lock
   if header.get("tanggal"):
       check_period_lock(c, str(header["tanggal"]))
   elif header.get("periode"):
       check_period_lock(c, f"{header['periode']}-01")
   ```

### Langkah 5: Proteksi Antarmuka Pengguna Frontend V2 (`frontend-v2/`)
Pada halaman pembayaran payroll ([PayrollPaymentsPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/PayrollPaymentsPage.jsx)) dan halaman terkait:
1. Baca status periode aktif dari query context period lock.
2. Jika tanggal pembayaran berada pada bulan yang berstatus `LOCKED`:
   - Nonaktifkan tombol `Batal (VOID)` (`disabled={isPeriodLocked}`).
   - Tampilkan badge / tooltip: *"Periode transaksi ini sudah ditutup (LOCKED). Pembatalan dokumen dilarang; gunakan Jurnal Penyesuaian."*

### Langkah 6: Pembuatan Suite Uji Regresi Otomatis (`tests/test_void_period_lock_enforcement.py`)
Buat pengujian komprehensif deterministik yang menguji:
1. Dokumen bertanggal pada periode `LOCKED` mencoba di-VOID $\rightarrow$ Ditolak `HTTP 400 (Periode sudah ditutup)`.
2. Dokumen bertanggal pada periode `OPEN` mencoba di-VOID $\rightarrow$ Berhasil `200 OK` (jurnal pembalik `REV-` terbit).
3. Dokumen `DRAFT` bertanggal pada periode `LOCKED` dihapus/divoid $\rightarrow$ Diizinkan (karena nol dampak GL, anti-hostage).
4. Pengujian lintas modul: Journal GL, Payroll Payment, Contractor Billing, dan Tax Settlement.

---

## 5. PETA KOMPONEN YANG DISENTUH (ZERO-TOUCH BEYOND SCOPE)

| Berkas | Fungsi / Komponen | Tindakan Bedah |
|---|---|---|
| `core/journal_service.py` | `void_journal()` | Tambah `_check_period_lock(c, str(orig_header['tanggal']))` |
| `payroll/services/payroll_payment_service.py` | `PayrollPaymentService.void()` | Tambah `check_period_lock(c, str(payment['tanggal']))` |
| `routes/contractor_billing_api.py` | `void_contractor_billing()` | Tambah `check_period_lock(c, str(inv['tanggal']))` |
| `core/tax_settlement_service.py` | `void_settlement()` | Tambah `check_period_lock(c, str(header['tanggal']))` |
| `frontend-v2/src/pages/PayrollPaymentsPage.jsx` | Tombol Void Action | Tambah kondisi `disabled` & tooltip jika periode transaksi `LOCKED` |
| `tests/test_void_period_lock_enforcement.py` | Test Suite Baru | Verifikasi deterministik 4 skenario proteksi period lock pada VOID |

> **Prinsip Zero-Touch:** Seluruh baris di luar fungsi pembatalan (seperti pembuatan transaksi baru, matching bank, dan pencetakan) berstatus *read-only* mutlak.

---

## 6. PENYELARASAN 3 PILAR (3-TIER ALIGNMENT CHECK)

1. **Database Tier (`migrations/runner.py`):**
   - Kolom `period_lock.status` (`'OPEN'`, `'PENDING_APPROVAL'`, `'LOCKED'`) menjadi referensi validasi fail-closed.
   - Tidak ada modifikasi skema DDL yang diperlukan (arsitektur Single Foundation sudah lengkap).
2. **Backend & API Layer (`core/` & `routes/`):**
   - Mengembalikan respon standar `HTTP 400 Bad Request` dengan detail baku: `Periode {periode} (Cabang {bid}) sudah ditutup ({status}). Transaksi tidak diizinkan.`
   - Memastikan tidak ada eksepsi 500 atau unhandled rollback.
3. **Frontend Layer (`frontend-v2/`):**
   - Memberikan *ergonomic feedback* visual yang mencegah staf mengeklik tombol yang pasti ditolak backend.

---
**Status Dokumen:** Siap dieksekusi begitu pengguna memberikan perintah **`PERBAIKI`**.

