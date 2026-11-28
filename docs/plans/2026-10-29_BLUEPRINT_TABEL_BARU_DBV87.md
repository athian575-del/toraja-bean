# BLUEPRINT & MAPPING TABEL BARU DATABASE (DBV-87)
> **Status Dokumen:** Draft Blueprint Arsitektur DDL & Rencana Migrasi Database Produksi  
> **Target Versi:** `DBV-86` $\rightarrow$ `DBV-87` (Single Foundation Schema di `migrations/runner.py`)  
> **Acuan Standar:** `migrations/runner.py`, `docs/DATABASE_DICTIONARY.md`, `docs/MASTER_MAP_DB.md`

---

## 1. PRINSIP DESAIN & ATURAN KONSISTENSI KOLOM (AUDIT SILANG DENGAN `runner.py`)

Seluruh tabel baru dalam dokumen ini telah dicocokkan baris demi baris terhadap tabel eksisting di [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) dan aturan baku di [`docs/DATABASE_DICTIONARY.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/DATABASE_DICTIONARY.md):

1. **Koreksi Ketidakselarasan Nama Kolom terhadap `runner.py` (Hasil Pencocokan):**
   - ❌ `tgl_bap_opname`, `tgl_mulai`, `tgl_selesai`, `tgl_cair` $\rightarrow$ **DILARANG** oleh `DATABASE_DICTIONARY.md` §1 (singkatan `tgl_` dilarang untuk tabel baru).  
     ✅ **Diperbaiki menjadi:** `tanggal_bap`, `tanggal_mulai`, `tanggal_selesai`, `tanggal_cair`.
   - ❌ `tipe_kwitansi`, `tipe_tagihan`, `tipe_perubahan` $\rightarrow$ **TIDAK KONSISTEN** dengan `cost_centers.tipe` ([L459](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L459)), `kasbon.tipe` ([L1205](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1205)), `petty_cash.tipe` ([L1249](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1249)), `discounts.tipe` ([L1524](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1524)), dan `rab_komponen.tipe` ([L2082](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2082)).  
     ✅ **Diperbaiki menjadi:** `tipe` di seluruh tabel baru.
   - ❌ `pic_nama`, `pic_jabatan` $\rightarrow$ **TIDAK KONSISTEN** dengan tabel `customers` ([L515-L516](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L515-L516)) dan `vendors` ([L485-L486](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L485-L486)).  
     ✅ **Diperbaiki menjadi:** `kontak_nama`, `kontak_jabatan` (sama persis dengan `customers` & `vendors`).
   - ❌ `lokasi_proyek` $\rightarrow$ **TIDAK KONSISTEN** dengan tabel `cost_centers` ([L461](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L461)).  
     ✅ **Diperbaiki menjadi:** `lokasi` (sama persis dengan `cost_centers.lokasi`).
   - ❌ `uraian_pekerjaan` $\rightarrow$ **TIDAK KONSISTEN** dengan `rab_item.uraian` ([L2062](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2062)) dan `rab_komponen.uraian` ([L2087](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2087)).  
     ✅ **Diperbaiki menjadi:** `uraian` (sama persis dengan `rab_item.uraian`).
   - ❌ `coa_beban_kode` $\rightarrow$ **TIDAK KONSISTEN** dengan `purchase_invoice_lines.coa_kode` ([L1428](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1428)) dan `DATABASE_DICTIONARY.md` §2.  
     ✅ **Diperbaiki menjadi:** `coa_kode`.
   - ❌ `no_spk_kontrak` / `no_spk_eksternal` $\rightarrow$ **TIDAK KONSISTEN** dengan `cost_centers` ([L462](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L462)), `sales_invoices` ([L1473](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1473)), dan `kasbon` ([L1215](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1215)).  
     ✅ **Diperbaiki menjadi:** `no_ref_eksternal` untuk nomor referensi eksternal/mutasi/SPK, serta `no_bap` untuk nomor Berita Acara Pemeriksaan.
   - ❌ `pph_jenis` / `wht_tax_jenis_kode` $\rightarrow$ **TIDAK KONSISTEN** dengan `tax_ledger_entries.tax_jenis_kode` ([L1373](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1373)).  
     ✅ **Diperbaiki menjadi:** `tax_jenis_kode TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT` (sama persis dengan `tax_ledger_entries.tax_jenis_kode`).
   - ❌ Perbedaan nama kolom antara `kwitansi` dan `vendor_contract_billings` (`is_retensi_claimed` vs `is_retensi_released`, `nominal_cair_sen` vs `nominal_bayar_sen`, `tanggal_cair` vs `tanggal_bayar`).  
     ✅ **Diseragamkan 100%** menggunakan `is_retensi_claimed`, `nominal_cair_sen`, dan `tanggal_cair` pada kedua tabel agar simetris dan tidak mengotori memori.

2. **Disiplin Tipe Data (Zero Text-Boolean & Zero Float-Money):**
   - **Uang (Moneter):** Seluruhnya `INTEGER NOT NULL DEFAULT 0` (satuan **sen**, $1\text{ Rupiah} = 100\text{ sen}$).
   - **Boolean (True/False):** Seluruhnya `INTEGER NOT NULL DEFAULT 0 CHECK (nama_kolom IN (0,1))` (atau `DEFAULT 1` untuk `is_active`). **Dilarang keras** menggunakan `TEXT` (`'true'`/`'false'`).
   - **Persentase / Kuantitas Fisik:** `REAL NOT NULL DEFAULT 0` (hanya untuk bobot progres `%` dan koefisien).
   - **Tarif Pajak:** `INTEGER NOT NULL DEFAULT 0` dalam satuan **Basis Points (`tarif_bp`)** sesuai `tax_rates.tarif_bp` ([L1328](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1328)), contoh: $11\% = 1100\text{ bp}$.
   - **Foreign Key Opsional:** Wajib `TEXT DEFAULT NULL REFERENCES nama_tabel(kode) ON DELETE ...` (dilarang `DEFAULT ''` pada kolom FK).

---

## 2. MATRIKS KESELARASAN FOREIGN KEY (FK) TERHADAP `migrations/runner.py`

Setiap kolom referensi pada tabel baru **wajib** memakai nama yang seragam dengan tabel induknya di `migrations/runner.py`:

| Tabel Sasaran (di `runner.py`) | PK Sasaran | Nama Kolom FK Baku pada Tabel Baru | Aturan `ON DELETE` |
| :--- | :--- | :--- | :--- |
| `branches` ([L133](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L133)) | `branch_id` (`INTEGER`) | `branch_id` | `REFERENCES branches(branch_id)` |
| `cost_centers` ([L451](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L451)) | `kode` (`TEXT`) | `cost_center` | `REFERENCES cost_centers(kode) ON DELETE RESTRICT` |
| `customers` ([L513](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L513)) | `kode` (`TEXT`) | `customer_kode` | `REFERENCES customers(kode) ON DELETE RESTRICT` |
| `vendors` ([L482](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L482)) | `kode` (`TEXT`) | `vendor_kode` | `REFERENCES vendors(kode) ON DELETE RESTRICT` |
| `coa` ([L424](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L424)) | `kode` (`TEXT`) | `coa_kode` | `REFERENCES coa(kode) ON DELETE RESTRICT` |
| `journal_header` ([L544](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L544)) | `kode` (`TEXT`) | `journal_kode` / `reversal_journal_kode` | `REFERENCES journal_header(kode) ON DELETE RESTRICT` |
| `bank_accounts` ([L672](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L672)) | `kode` (`TEXT`) | `bank_account_kode` | `REFERENCES bank_accounts(kode) ON DELETE RESTRICT` |
| `sumber_dana` ([L1733](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1733)) | `kode` (`TEXT`) | `sumber_dana_kode` | `REFERENCES sumber_dana(kode) ON DELETE RESTRICT` |
| `payment_methods` ([L349](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L349)) | `kode` (`TEXT`) | `payment_method_kode` | `REFERENCES payment_methods(kode) ON DELETE RESTRICT` |
| `bank_statements` ([L689](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L689)) | `(index_id, branch_id)` | `(ref_bank_index, branch_id)` | `REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT` |
| `tax_jenis` ([L1308](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L1308)) | `kode` (`TEXT`) | `tax_jenis_kode` | `REFERENCES tax_jenis(kode) ON DELETE RESTRICT` |
| `rab_item` ([L2058](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2058)) | `kode` (`TEXT`) | `rab_item_kode` | `REFERENCES rab_item(kode) ON DELETE SET NULL` |
| `rab_komponen` ([L2079](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2079)) | `kode` (`TEXT`) | `rab_komponen_kode` | `REFERENCES rab_komponen(kode) ON DELETE SET NULL` |

---

## 3. SPESIFIKASI LENGKAP DDL TABEL BARU (`DBV-87`)

Total terdapat **4 Tabel Baru** yang terbagi ke dalam:
1. **`kwitansi`**: Tabel mandiri untuk seluruh siklus penagihan & pencairan proyek klien (DP, Termin, Langsung, Retensi) — terpisah 100% dari `sales_invoices` (modul penjualan barang).
2. **`project_contract_addendums`**: Tabel riwayat nilai kontrak awal & addendum kerja tambah/kurang (CCO) proyek terhadap `cost_centers`.
3. **`vendor_contracts`**: Tabel master perjanjian/SPK kontrak kerja subkontraktor/borongan vendor (Plafon Hutang Kontrak Pekerjaan).
4. **`vendor_contract_billings`**: Tabel transaksi tagihan/kwitansi termin subkontraktor, uang muka subkon, dan pencairan hutang retensi subkon (pasangan simetris dari tabel `kwitansi` untuk sisi Hutang Kontrak Pekerjaan).

---

### TABEL BARU 1: `kwitansi` (Tagihan & Penerimaan Kontrak Proyek Klien)
Menggantikan pemakaian `sales_invoices` (`anchor_1='KWITANSI_TERMIN'`) dan `payment_in_header` (`anchor_1='DP'`) agar tidak bercampur dengan modul Penjualan Barang.
- Saat **`status = 'DRAFT'`**: Bekerja sebagai kalkulator *real-case* (memotong plafon kontrak aktif, menghitung progres, potongan DP, potongan retensi, PPN, dan PPh) **tanpa menjurnal ke GL (`journal_kode IS NULL`)**.
- Saat **`status = 'POSTED'`**: Dieksekusi ketika dana cair / pasti beserta bukti catatan bank (`bank_account_kode` / `ref_bank_index`), menghasilkan jurnal GL dan entri pajak.

```sql
    CREATE TABLE IF NOT EXISTS kwitansi (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        customer_kode            TEXT NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_kwitansi_kode     TEXT DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        kontak_nama              TEXT DEFAULT '',
        kontak_jabatan           TEXT DEFAULT '',
        lokasi                   TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    );

    CREATE INDEX IF NOT EXISTS idx_kwitansi_cc ON kwitansi(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_kwitansi_cust ON kwitansi(customer_kode, status);
    CREATE INDEX IF NOT EXISTS idx_kwitansi_source ON kwitansi(source_kwitansi_kode);
```

---

### TABEL BARU 2: `project_contract_addendums` (Riwayat Kontrak Awal & Addendum CCO Proyek)
Menyimpan riwayat nilai kontrak awal maupun perubahan kontrak (Kerja Tambah / Kerja Kurang) pada `cost_centers` secara terstruktur tanpa menimpa histori awal.

```sql
    CREATE TABLE IF NOT EXISTS project_contract_addendums (
        kode                     TEXT PRIMARY KEY NOT NULL,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        adendum_ke               INTEGER NOT NULL DEFAULT 0 CHECK (adendum_ke >= 0),
        tanggal                  TEXT NOT NULL,
        no_ref_eksternal         TEXT DEFAULT '',
        tipe                     TEXT NOT NULL CHECK (tipe IN ('KONTRAK_AWAL','KERJA_TAMBAH','KERJA_KURANG','PERPANJANGAN_WAKTU')),
        nominal_perubahan_sen    INTEGER NOT NULL DEFAULT 0,
        tanggal_selesai_baru     TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','APPROVED','VOID')),
        approved_at              TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        UNIQUE (cost_center, adendum_ke)
    );

    CREATE INDEX IF NOT EXISTS idx_pca_cc ON project_contract_addendums(cost_center, status);
```

---

### TABEL BARU 3: `vendor_contracts` (Master Kontrak Kerja / SPK Subkontraktor & Vendor Borongan)
Menyimpan perjanjian kontrak pekerjaan kepada pihak ketiga (Subkontraktor / Vendor Borongan) sebagai dasar plafon **Hutang Kontrak Pekerjaan**.

```sql
    CREATE TABLE IF NOT EXISTS vendor_contracts (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        tanggal_mulai            TEXT DEFAULT '',
        tanggal_selesai          TEXT DEFAULT '',
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        rab_item_kode            TEXT DEFAULT NULL REFERENCES rab_item(kode) ON DELETE SET NULL,
        rab_komponen_kode        TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        coa_kode                 TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        uraian                   TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen > 0),
        dp_persen                REAL NOT NULL DEFAULT 0 CHECK (dp_persen >= 0 AND dp_persen <= 100),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        masa_pemeliharaan_hari   INTEGER NOT NULL DEFAULT 0 CHECK (masa_pemeliharaan_hari >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','AKTIF','SELESAI','VOID')),
        approved_at              TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_vc_cc ON vendor_contracts(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_vc_vendor ON vendor_contracts(vendor_kode, status);
```

---

### TABEL BARU 4: `vendor_contract_billings` (Siklus Tagihan & Pembayaran Kontrak Subkontraktor: DP, Termin, Retensi)
Pasangan simetris dari tabel `kwitansi`, khusus untuk mencatat **Hutang Kontrak Pekerjaan** kepada Subkontraktor/Vendor Borongan (mulai dari `DRAFT` simulasi opname progres subkon $\rightarrow$ `POSTED` saat disahkan/dibayar dengan bukti catatan bank).

```sql
    CREATE TABLE IF NOT EXISTS vendor_contract_billings (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        vendor_contract_kode     TEXT NOT NULL REFERENCES vendor_contracts(kode) ON DELETE RESTRICT,
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_billing_kode      TEXT DEFAULT NULL REFERENCES vendor_contract_billings(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    );

    CREATE INDEX IF NOT EXISTS idx_vcb_contract ON vendor_contract_billings(vendor_contract_kode, status);
    CREATE INDEX IF NOT EXISTS idx_vcb_cc ON vendor_contract_billings(cost_center, status);
    CREATE INDEX IF NOT EXISTS idx_vcb_vendor ON vendor_contract_billings(vendor_kode, status);
```

---

## 4. RENCANA MIGRASI DATABASE PRODUCTION (`DBV-86` $\rightarrow$ `DBV-87`)

**Pertanyaan: Apakah Database Production (`coffee.db`) bisa ikut di-upgrade dengan aman tanpa kehilangan data?**  
**Jawaban: SANGAT BISA (100% Aman, Atomik, dan Mematuhi Doktrin *Single Foundation* `runner.py`).**

Sesuai aturan `AGENT_RULES.md` §4 (*"DB lama → bangun DB FRESH pada DBV saat ini + import data SATU ARAH dengan pemetaan eksplisit"*) dan `MASTER_MAP_DB.md`, berikut adalah prosedur migrasi database produksi yang akan dieksekusi melalui skrip mandiri `tools/migrate_production_dbv87.py`:

### Tahapan Kerja Skrip Migrasi Produksi:
1. **Pre-Flight Backup & Checksum Snapshot (`DBV-86`):**
   - Membuat salinan cadangan utuh `coffee.db.backup_dbv86_[TIMESTAMP]` sebelum menyentuh satu byte pun.
   - Menghitung *checksum* jumlah baris di seluruh 78 tabel lama serta total agregat `SUM(debit)` dan `SUM(kredit)` pada `journal_lines`.
2. **Pembangunan Database Fresh `DBV-87` dari `migrations/runner.py`:**
   - Membangun file `coffee_dbv87_staging.db` kosong murni dari `_create_database()` di `migrations/runner.py` (`DBV-87`), sehingga seluruh `CREATE TABLE`, `INDEX`, dan `TRIGGER` terbentuk 100% murni dari cetak biru terbaru (bukan `ALTER TABLE` tambal sulam).
3. **Penyalinan Data 78 Tabel Eksisting (1:1 Topological Copy):**
   - Menyalin seluruh baris dari 78 tabel di database produksi lama ke `coffee_dbv87_staging.db` dengan `PRAGMA foreign_keys = OFF` sementara selama penyalinan bulk, lalu mengaktifkan kembali `PRAGMA foreign_keys = ON` dan menjalankan `PRAGMA foreign_key_check`.
4. **Transformasi & Migrasi Otomatis Data Kwitansi Lama ke Tabel `kwitansi` Baru (Jika Ada Data Termin/DP Proyek di DB Produksi):**
   - Baris di `sales_invoices` lama yang memiliki `anchor_1 IN ('KWITANSI_TERMIN', 'RETENTION_CLAIM')` diekstrak JSON `link_02`-nya (`bruto_prestasi_sen`, `progres_persen`, `dp_deduction_sen`, `retention_sen`, `bap_opname_no`, dll.) dan dimasukkan secara utuh ke kolom-kolom fisik tabel `kwitansi` baru.
   - Baris di `payment_in_header` lama yang memiliki `anchor_1 = 'DP'` dan terikat ke proyek diekstrak JSON `link_02`-nya (`dpp_sen`, `ppn_sen`, `potongan_pph_sen`, `pph_jenis`, `no_bukti_potong`) ke tabel `kwitansi` (`tipe = 'DP'`), lengkap dengan tautan `journal_kode`-nya.
5. **Verifikasi Integritas Pasca-Migrasi (*DNA Test*):**
   - Menjalankan `verify_physical_schema("coffee_dbv87_staging.db")` dari `core/database/verifier.py`.
   - Memastikan `PRAGMA integrity_check` = `ok`, `PRAGMA foreign_key_check` = `0 pelanggaran`, dan saldo `SUM(debit) == SUM(kredit)` di `journal_lines` 100% identik hingga 1 sen dengan database sebelum migrasi.
6. **Atomic Swap:**
   - Menggantikan `coffee.db` aktif dengan `coffee_dbv87_staging.db` yang telah lulus verifikasi.

---

## 5. DAFTAR BERKAS YANG AKAN DISENTUH SAAT EKSEKUSI BUMP `DBV-87`

Setelah Anda menyetujui Blueprint ini dan membuka kunci (*unlock*) file frozen terkait:
1. [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) — Menambahkan 4 `CREATE TABLE` di atas + registrasi `INSERT OR IGNORE INTO schema_version(version, notes) VALUES(87, ...)`
2. [`core/database/verifier.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/database/verifier.py) — Menambahkan pemeriksaan fisik ke-4 tabel baru ke dalam `expected_schema`
3. [`core/version.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py) & [`version.json`](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json) — Menaikkan `_DEFAULT_DBV = "DBV-87"` dan `_DEFAULT_SCHEMA_INT = 87`
4. `config/seed_schema_version.json` & `config/numbering_defaults.json` — Menambahkan versi `87` serta aturan penomoran (`kwitansi`, `project_contract_addendum`, `vendor_contract`, `vendor_contract_billing`)
5. [`docs/DATABASE_DICTIONARY.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/DATABASE_DICTIONARY.md) & [`docs/MASTER_MAP_DB.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/MASTER_MAP_DB.md) — Memperbarui kamus database dan peta tabel dengan ke-4 tabel baru serta memensiunkan pemakaian JSON `link_02` pada `sales_invoices`.
