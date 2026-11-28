# RENCANA ARSITEKTUR & BLUEPRINT REKONSILIASI BANK MANY-TO-ONE / SPLIT MATCHING
> **Dokumen Perencanaan Masa Depan (Future Architecture Roadmap)**  
> **Status:** RATIFIED PROPOSAL FOR DBV-NEXT  
> **Target Rilis:** Rencana Rekonstruksi Skema Basis Data Lanjutan  
> **Referensi Temuan:** Audit Verbatim [`2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/selfbriefs/2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md)  

---

## 1. LATAR BELAKANG & BATASAN ARSITEKTUR SAAT INI

Dalam audit teknis tanggal 09 November 2026, ditemukan bahwa sistem saat ini memiliki hambatan struktural yang menyebabkan pembayaran gelondongan (*lump-sum*) tidak dapat direkonsiliasikan jika kasir mentransfer secara eceran di rekening koran bank:

1. **Indeks Unik DDL Mengunci Relasi 1-to-1:**  
   Pada skema fisik [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L879-L881), indeks unik `idx_brl_unique_journal_line` mengunci kolom `(matched_journal_kode, matched_journal_line_id)`. Satu baris jurnal GL hanya boleh muncul tepat di satu baris tabel `bank_reconciliation_lines`.
2. **Mesin Klaim Tunggal (*Single Claim Pointer*):**  
   Pada [`core/reconciliation_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py#L306-L312) dan tabel `bank_statements`, klaim jurnal disimpan pada kolom tunggal `link_02` (berisi ID baris jurnal). Begitu mutasi bank pertama mengklaim baris jurnal tersebut, mutasi bank berikutnya ditolak dengan galat *"Jurnal sudah terpakai"*.
3. **Validasi Kesamaan Nominal Mutlak:**  
   Mesin pencocokan manual dan otomatis mewajibkan `nominal bank == nominal baris jurnal`.

Karena tingkat kesulitan merombak arsitektur ini mencapai skor **88/100** dan memerlukan pembaruan skema DDL berstatus *Single Foundation*, fitur ini diparkir untuk rilis database masa depan (*DBV-Next*), sementara operasional saat ini diamankan menggunakan **Guardrail Pisah Batas** dan **SOP Paritas 1:1**.

---

## 2. CETAK BIRU PERUBAHAN ARSITEKTUR (FUTURE DBV-NEXT BLUEPRINT)

Untuk mewujudkan mesin rekonsiliasi yang mendukung pencocokan banyak mutasi bank melawan satu jurnal GL (*Many-to-One*) atau sebaliknya (*One-to-Many*), berikut adalah 5 pilar perbaikan yang akan dieksekusi:

### Pilar 1: Refactoring Skema DDL & Tabel Alokasi Rekonsiliasi
1. **Pelepasan Indeks Unik Kaku:**  
   Menghapus `idx_brl_unique_journal_line` pada `bank_reconciliation_lines` atau menggantinya dengan indeks majemuk yang menyertakan nomor baris mutasi bank.
2. **Penyediaan Tabel Sub-Alokasi (`bank_reconciliation_allocations`):**  
   Menciptakan tabel perantara untuk mencatat porsi klaim nominal jika satu jurnal dipecah ke beberapa mutasi bank:
   ```sql
   CREATE TABLE IF NOT EXISTS bank_reconciliation_allocations (
       id                      INTEGER PRIMARY KEY AUTOINCREMENT,
       recon_header_kode       TEXT NOT NULL REFERENCES bank_reconciliation_header(kode),
       statement_index_id      TEXT NOT NULL REFERENCES bank_statements(index_id),
       journal_kode            TEXT NOT NULL,
       journal_line_id         INTEGER NOT NULL,
       allocated_nominal       INTEGER NOT NULL CHECK(allocated_nominal > 0),
       created_at              TEXT DEFAULT CURRENT_TIMESTAMP,
       branch_id               INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
       FOREIGN KEY (journal_kode, journal_line_id) REFERENCES journal_lines(header_kode, id)
   );
   ```

---

### Pilar 2: Mesin Pencocokan Agregat (*Subset-Sum Matching Engine*)
Pada [`core/reconciliation_service.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py):
1. **Fungsi Baru `execute_group_match(statement_index_ids: list[str], journal_kode: str, journal_line_id: int)`:**
   * Menghitung total nominal mutasi bank yang dipilih:
     $$\text{Total Bank} = \sum_{i=1}^{n} \text{statement}[i].\text{nominal}$$
   * Mengambil saldo baris jurnal GL yang dituju: `journal_line.kredit` (atau `debit`).
   * Memvalidasi invariant akuntansi:
     $$\text{Total Bank} == \text{Nominal Baris Jurnal}$$
   * Jika nilai seimbang, seluruh $n$ mutasi bank ditandai `POSTED` dalam satu transaksi atomik (`db().begin_write()`).
2. **Saran Pencocokan Agregat Otomatis (*Smart Group Auto-Suggest*):**  
   Algoritma pemindai cerdas yang mendeteksi jika kombinasi 2 hingga 10 mutasi bank dalam rentang tanggal $\pm 5$ hari menghasilkan total yang klop dengan 1 jurnal pengeluaran kas/bank yang belum direkon.

---

### Pilar 3: Protokol Pembatalan Kaskade (*Group Unmatch / Rollback*)
1. Jika pengguna membatalkan pencocokan (*unmatch*) pada salah satu mutasi bank yang tergabung dalam grup Many-to-One:
   * Sistem mendeteksi relasi grup via `bank_reconciliation_allocations`.
   * **Pilihan Perilaku Sistem:**
     - *Mode Full Group Rollback (Direkomendasikan):* Membatalkan seluruh $n$ mutasi bank di grup tersebut kembali menjadi `STAGING`, dan mengembalikan status jurnal menjadi *unreconciled*. Ini mencegah sisa saldo jurnal menjadi yatim piatu (*orphaned fractional balance*).

---

### Pilar 4: Penanganan Mutasi Lintas Periode (*Cross-Period Carry-Forward*)
1. Pada antarmuka dan query pengambilan mutasi belum rekon (`get_unreconciled_bank_lines`):
   * Menambahkan parameter opsional `include_prior_unreconciled: bool = True`.
   * Sistem secara otomatis menarik mutasi bank bulan-bulan sebelumnya yang berstatus `STAGING` (belum pernah difinalisasi di periode asalnya) agar dapat dipasangkan dengan jurnal pelunasan di periode berjalan.
2. Memperbarui validasi finalisasi baris 328 di `reconciliation_service.py` agar mengizinkan mutasi bulan lalu yang berstatus carry-forward untuk difinalisasikan pada periode berjalan.

---

### Pilar 5: Desain Antarmuka Pengguna (Frontend-V2 / React Workbench)
Pada [`frontend-v2/src/pages/BankReconciliationPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BankReconciliationPage.jsx):
1. **Panel Kiri (Mutasi Bank):**
   * Menambahkan kotak centang (*checkbox*) multi-pilih pada setiap baris mutasi bank.
   * Menampilkan kartu mengambang (*floating tally box*):
     - *Jumlah Baris Bank Dipilih:* $N$ baris
     - *Total Nominal Bank Dipilih:* Rp XX.XXX.XXX
2. **Panel Kanan (Jurnal GL):**
   * Menampilkan radio button untuk memilih 1 baris jurnal GL target.
3. **Kalkulator Selisih Live:**
   * Menampilkan kotak status:
     $$\text{Selisih} = \text{Total Bank Dipilih} - \text{Nominal Jurnal GL}$$
   * Tombol **`Cocokkan Grup (Group Match)`** hanya aktif (*enabled*) jika $\text{Selisih} == \text{Rp } 0$.

---

## 3. CHECKLIST PRASYARAT SEBELUM EKSEKUSI (GATEWAY CRITERIA)

Sebelum rencana ini diimplementasikan pada basis kode:
- [ ] Versi database aktif dinaikkan secara resmi ke edisi DBV berikutnya.
- [ ] Pengujian regresi penuh suite pengujian kas dan bank (`test_bank_reconciliation_*.py`) disiapkan.
- [ ] Prosedur migrasi data historis disiapkan agar snapshot rekonsiliasi yang sudah `FINALIZED` tidak mengalami perubahan saldo atau kerusakan audit trail.

