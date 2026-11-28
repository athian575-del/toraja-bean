# SELFBRIEF: CUTOVER MODUL KWITANSI PROYEK KE TABEL MANDIRI `kwitansi` (`DBV-87`)
> **Dokumen Panduan Kerja untuk Sesi Chat Baru**  
> **Dasar Kepatuhan:** [`TUNDUK EKSEKUSI.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/TUNDUK%20EKSEKUSI.md), [`AGENT_RULES.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_RULES.md), [`AGENTS.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENTS.md), [`docs/DATABASE_DICTIONARY.md` §17](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/DATABASE_DICTIONARY.md#L684-L741)  
> **Status Skema DB:** `DBV-87` SUDAH AKTIF di [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2715-L2787) — **DILARANG BUMP DBV LAGI & DILARANG UBAH `migrations/runner.py`**.

---

## 1. KONTEKS & TUJUAN UTAMA (SINGLE-ISSUE FOCUS)

Pada sesi sebelumnya, skema database telah dinaikkan secara resmi ke **`DBV-87`** di [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2715-L2787) dengan menambahkan tabel mandiri **`kwitansi`** (serta `project_contract_addendums`, `vendor_contracts`, `vendor_contract_billings`).

**Masalah Saat Ini:**  
Backend [`routes/contractor_billing_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) masih menumpang pada tabel penjualan barang (`sales_invoices` dengan `anchor_1 = 'KWITANSI_TERMIN'`, `sales_invoice_lines`, `sales_invoice_line_taxes`, dan menyimpan angka kalkulator di dalam JSON `link_02`).

**Tujuan Tunggal Sesi Ini:**  
Memindahkan (*cutover*) pembacaan dan penulisan modul **Kwitansi Proyek** di [`routes/contractor_billing_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) beserta skrip ujinya di [`tests/test_kwitansi_tax_profile_compliance.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_kwitansi_tax_profile_compliance.py) agar **100% menggunakan kolom-kolom fisik tabel `kwitansi`** dan **berhenti menyentuh `sales_invoices` / `sales_invoice_lines` / `sales_invoice_line_taxes`**.

> **BATASAN KETAT (`TUNDUK EKSEKUSI.md` — ANTI-OVERENGINEERING):**
> 1. **Fokus Tunggal pada `kwitansi`:** Jangan membuat API/UI baru untuk `project_contract_addendums`, `vendor_contracts`, atau `vendor_contract_billings` pada sesi ini. Tabel-tabel tersebut adalah pondasi masa depan yang sudah disiapkan di `DBV-87`.
> 2. **Jangan Merombak Kontrak URL Endpoint jika Tidak Perlu:** Pertahankan route path yang sudah dikonsumsi oleh [`frontend-v2/src/pages/ContractorBillingPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx) (`/api/sales/contractor-billings...`) agar UI tetap berjalan mulus tanpa perubahan spekulatif.
> 3. **Jangan Sentuh Modul Penjualan Barang (`routes/sales_api.py`):** `sales_invoices` murni milik modul Penjualan Barang (dengan bukti barang terjual). Kwitansi Proyek berdiri mandiri di tabel `kwitansi`.

---

## 2.FAKTA FISIK SKEMA TABEL `kwitansi` DI `migrations/runner.py` (`DBV-87`)

Berikut adalah definisi fisik tabel `kwitansi` yang sudah tertanam di [`migrations/runner.py` baris 2715–2787](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2715-L2787):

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
```

Aturan penomoran resmi di [`config/numbering_defaults.json`](file:///c:/Users/athia/Documents/00CEPLOK%201/config/numbering_defaults.json#L337-L344):
- `entity_name = "kwitansi"` $\rightarrow$ `prefix = "KWT"`, `table_name = "kwitansi"`, `column_name = "kode"` (Format: `KWT-YYMM-XXXX`).

---

## 3. KONSENSUS LOGIKA BISNIS & AKUNTANSI YANG WAJIB DITEGAKKAN

1. **Siklus `DRAFT` $\rightarrow$ `POSTED` $\rightarrow$ `VOID` pada Tabel `kwitansi`:**
   - **Saat `DRAFT` (Simulasi *Real-Case* Tanpa Jurnal GL):**
     - Menyimpan seluruh angka hasil perhitungan ke kolom fisik `kwitansi` (`nilai_kontrak_sen`, `progres_persen`, `bruto_prestasi_sen`, `dp_mode`, `dp_potongan_persen`, `dp_potongan_sen`, `retensi_enabled`, `retensi_persen`, `retensi_potongan_sen`, `dpp_sen`, `ppn_enabled`, `tarif_bp`, `ppn_sen`, `nominal_tagihan_sen`, `nominal_cair_sen`).
     - Mengurangi sisa plafon nilai kontrak proyek saat validasi anti *over-billing* (`WHERE cost_center = ? AND tipe IN ('TERMIN','LANGSUNG') AND status IN ('DRAFT','POSTED')`).
     - Menggunakan nomor draf `DFT-KWT-YYMM-XXX` tanpa membakar nomor urut resmi `KWT-YYMM-XXXX` dan **tanpa membuat baris di `journal_header` (`journal_kode = NULL`)**.
   - **Saat `POSTED` (Pengesahan ke GL):**
     - Menerbitkan nomor urut resmi via `generate_kode(c, "kwitansi", transaction_date=...)` (`KWT-YYMM-XXXX`).
     - Meng-update baris `kwitansi` dari kode draf menjadi `official_kode` (atau `UPDATE kwitansi SET kode = ?, status = 'POSTED', journal_kode = ?, posted_at = ?, posted_by = ? WHERE kode = ?`) — **tidak perlu lagi membuat baris sampah `status = 'SUPERSEDED'` atau re-parenting `sales_invoice_lines` / `sales_invoice_line_taxes`**, karena `kwitansi` tidak memiliki tabel anak `sales_invoice_lines`. Simpan kode draf asal di `link_01` jika diperlukan untuk jejak audit.
     - Membukukan jurnal komposit zero-sum ke `journal_header` / `journal_lines` dengan `source_type = "kwitansi"` dan `source_kode = official_kode`.
     - Mencatat PPN (jika `ppn_enabled = 1` dan `ppn_sen > 0`) ke `tax_ledger_entries`.
     - Jika ada bukti catatan bank (`bank_account_kode`, `sumber_dana_kode`, `ref_bank_index`), simpan ke kolom fisik `kwitansi`.
   - **Saat `VOID` (Pembatalan Dokumen `POSTED`):**
     - Memvalidasi belum ada pencairan retensi aktif (`SELECT kode FROM kwitansi WHERE source_kwitansi_kode = ? AND tipe = 'RETENSI' AND status != 'VOID'`) dan belum ada mutasi bank aktif (`bank_statements WHERE ref_kode = ?`).
     - Membukukan jurnal pembalik (*Reversal Entry*), mengisi `status = 'VOID'`, `reversal_journal_kode = rev_jnl_kode`, `void_at`, `void_by`, `void_reason`, serta membalikkan `tax_ledger_entries` dengan nomor `REV-...` dan `journal_kode = rev_jnl_kode`.
     - Jika yang di-void adalah dokumen `tipe = 'RETENSI'`, pulihkan flag `is_retensi_claimed = 0` pada kwitansi termin induk (`WHERE kode = source_kwitansi_kode`).

2. **Pemetaan Nilai `dp_mode` (Seragam 1 Bahasa):**
   - Di tabel `kwitansi`, kolom `dp_mode` memiliki constraint `CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL'))`.
   - Buat helper pemetaan dua arah di `routes/contractor_billing_api.py` agar tetap kompatibel dengan payload UI `ContractorBillingCreate.dp_deduction_mode`:
     - `'PRO_RATA'` / `'DP_AMORTISASI'` $\rightarrow$ `'DP_AMORTISASI'`
     - `'CUSTOM_PERCENT'` / `'DP_SEBAGAI_TERMIN'` $\rightarrow$ `'DP_SEBAGAI_TERMIN'`
     - `'FIXED_AMOUNT'` / `'CUSTOM_NOMINAL'` $\rightarrow$ `'CUSTOM_NOMINAL'`
     - `'NONE'` $\rightarrow$ `'NONE'`

3. **Pemotongan DP Proyek Tanpa Bergantung pada FK `sales_invoices`:**
   - Perhatikan bahwa `payment_in_lines.sales_invoice_kode` di `migrations/runner.py` memiliki constraint `REFERENCES sales_invoices(kode) ON DELETE RESTRICT`.
   - Karena `kwitansi` sekarang berada di tabel `kwitansi` (bukan `sales_invoices`), saat `post_contractor_billing` memotong saldo DP aktif dari `payment_in_header`:
     - **JANGAN** mengisi `sales_invoice_kode = official_kode` pada `payment_in_lines` (karena `official_kode` ada di tabel `kwitansi`, bukan `sales_invoices`, sehingga akan melanggar FK `payment_in_lines.sales_invoice_kode -> sales_invoices.kode`!).
     - Sebagai gantinya, pada `payment_in_lines`, biarkan `sales_invoice_kode = NULL`, isi `link_01 = official_kode` (kode kwitansi), dan `link_02 = 'KWITANSI_DP_AMORTIZATION'`.
     - Perbarui query `_get_project_active_dp_sen` dan `get_project_billing_context` agar menghitung alokasi DP dari `WHERE pl.header_kode = ph.kode AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')`.
     - Saat `void_contractor_billing`, pulihkan baris `payment_in_lines` dengan filter `WHERE (link_01 = ? OR sales_invoice_kode = ?) AND link_02 = 'KWITANSI_DP_AMORTIZATION'`.

---

## 4. RINCIAN TARGET PERUBAHAN FISIK (SURGICAL TARGETS)

### TARGET 1: Cutover Penuh `routes/contractor_billing_api.py` ke Tabel `kwitansi`
- **Berkas:** [`routes/contractor_billing_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py)
- **Daftar Fungsi yang Diubah:**
  1. `_build_receipt_context(c, kw_row: dict, generated_by: str = "")`:
     - Baca langsung kolom fisik `kw_row["nilai_kontrak_sen"]`, `kw_row["progres_persen"]`, `kw_row["bruto_prestasi_sen"]`, `kw_row["dp_potongan_sen"]`, `kw_row["dp_mode"]`, `kw_row["retensi_enabled"]`, `kw_row["retensi_persen"]`, `kw_row["retensi_potongan_sen"]`, `kw_row["dpp_sen"]`, `kw_row["ppn_enabled"]`, `kw_row["tarif_bp"]`, `kw_row["ppn_sen"]`, `kw_row["nominal_tagihan_sen"]`, `kw_row["no_ref_eksternal"]`, `kw_row["no_bap"]`, `kw_row["tanggal_bap"]`, `kw_row["kontak_nama"]`, `kw_row["kontak_jabatan"]`, `kw_row["lokasi"]`.
     - Gunakan `link_02` hanya untuk metadata opsional cetak (`payment_recap`, `custom_notes`).
  2. `get_project_billing_context(project_kode, user)`:
     - Baca riwayat termin dari `SELECT * FROM kwitansi WHERE cost_center = ? AND tipe IN ('TERMIN','LANGSUNG') AND status = 'POSTED' ORDER BY tanggal ASC, kode ASC`.
     - Hitung `total_invoiced_bruto_sen`, `total_invoiced_netto_sen`, `total_dp_amortized_sen`, `total_retention_accumulated_sen`, dan `cumulative_progres_persen` langsung dari kolom fisik tabel `kwitansi`.
  3. `create_contractor_billing(body, user)`:
     - Cek plafon anti *over-billing* dari `SELECT COALESCE(SUM(bruto_prestasi_sen), 0) FROM kwitansi WHERE cost_center = ? AND tipe IN ('TERMIN','LANGSUNG') AND status IN ('DRAFT', 'POSTED')`.
     - Buat nomor draf `DFT-KWT-YYMM-XXX` dengan mengecek tabel `kwitansi`.
     - Lakukan `INSERT INTO kwitansi (...)` dengan `status = 'DRAFT'`, `tipe = 'TERMIN'`, mengisi seluruh kolom fisik secara lengkap.
     - Hapus seluruh `INSERT INTO sales_invoices`, `INSERT INTO sales_invoice_lines`, dan `INSERT INTO sales_invoice_line_taxes`.
  4. `update_contractor_billing_draft(kode, body, user)`:
     - Baca dan validasi draf dari `SELECT * FROM kwitansi WHERE kode = ?`.
     - Lakukan `UPDATE kwitansi SET ... WHERE kode = ?`.
     - Hapus seluruh operasi ke `sales_invoices`, `sales_invoice_lines`, dan `sales_invoice_line_taxes`.
  5. `post_contractor_billing(kode, body, user)`:
     - Baca draf dari `SELECT * FROM kwitansi WHERE kode = ?`.
     - Ambil seluruh angka moneter langsung dari kolom fisik `kwitansi`.
     - Terbitkan nomor resmi `official_kode = generate_kode(c, "kwitansi", transaction_date=kw["tanggal"])`.
     - Tulis jurnal GL dengan `source_type = "kwitansi"` dan `source_kode = official_kode`.
     - Update baris `kwitansi` menjadi `kode = official_kode`, `status = 'POSTED'`, `journal_kode = jnl_kode`, `posted_at = ...`, `posted_by = actor`, `link_01 = kode` (menyimpan nomor draf asal tanpa membuat baris duplikat `SUPERSEDED`).
     - Saat memotong DP di `payment_in_lines`, simpan `sales_invoice_kode = NULL`, `link_01 = official_kode`, `link_02 = 'KWITANSI_DP_AMORTIZATION'`.
  6. `void_contractor_billing(kode, body, user)`:
     - Baca dokumen dari `SELECT * FROM kwitansi WHERE kode = ?`.
     - Bedakan cabang `kw["tipe"] == "RETENSI"` vs `kw["tipe"] in ("TERMIN", "LANGSUNG")` langsung dari kolom fisik `tipe`.
     - Untuk `TERMIN`, cek apakah `kw["is_retensi_claimed"] == 1` atau ada baris `kwitansi` bertipe `'RETENSI'` dengan `source_kwitansi_kode = kode` dan `status != 'VOID'`.
     - Update `kwitansi SET status = 'VOID', reversal_journal_kode = ?, void_at = ?, void_by = ?, void_reason = ? WHERE kode = ?`.
     - Jika `kw["tipe"] == "RETENSI"` dan memiliki `source_kwitansi_kode`, pulihkan `UPDATE kwitansi SET is_retensi_claimed = 0 WHERE kode = ?`.
  7. `delete_contractor_billing_draft(kode, user)`:
     - Hapus draf berstatus `DRAFT` dan belum ber-jurnal dari tabel `kwitansi` (`DELETE FROM kwitansi WHERE kode = ?`).
  8. `list_contractor_billings(project_kode, customer_kode, user)`:
     - Query langsung dari `FROM kwitansi kw LEFT JOIN customers cust ... LEFT JOIN cost_centers cc ... WHERE kw.branch_id = ?`.
     - Kembalikan struktur response JSON yang kompatibel penuh dengan `ContractorBillingPage.jsx` (termasuk `retention_claimed_at` / `retention_claim_kode` yang di-resolve dari sub-query atau `is_retensi_claimed`).
  9. `preview_contractor_billing_receipt(kode, output_format, user)`:
     - Baca dari `kwitansi` dan catat `record_document_print(..., source_table="kwitansi", ...)`.
  10. `post_retention_claim(kode, body, user)`:
      - Baca kwitansi termin induk dari `SELECT * FROM kwitansi WHERE kode = ? AND tipe IN ('TERMIN','LANGSUNG')`.
      - Cek `if int(inv.get("is_retensi_claimed") or 0) == 1: raise HTTPException(409, ...)`.
      - Generate nomor resmi `retention_kode = generate_kode(c, "kwitansi", transaction_date=body.tanggal)`.
      - `INSERT INTO kwitansi` dengan `tipe = 'RETENSI'`, `source_kwitansi_kode = kode`, `dpp_sen = dpp_sen`, `ppn_enabled = 1 if body.ppn_enabled else 0`, `tarif_bp = ppn_tarif_bp`, `ppn_sen = ppn_sen`, `nominal_tagihan_sen = total_tagihan_sen`, `nominal_cair_sen = total_tagihan_sen`, `status = 'POSTED'`, `journal_kode = jnl_kode`.
      - Tandai kwitansi induk: `UPDATE kwitansi SET is_retensi_claimed = 1, updated_at = CURRENT_TIMESTAMP, updated_by = ? WHERE kode = ?`.

---

### TARGET 2: Penyesuaian `routes/customer_dp_api.py` (Alokasi DP ke Tabel `kwitansi`)
- **Berkas:** [`routes/customer_dp_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py)
- **Tindakan:**
  - Periksa query perhitungan `allocated_sen` pada `customer_dp_api.py` (sekitar baris 295, 360, 1020, 1130) yang sebelumnya memfilter `WHERE pl.sales_invoice_kode IS NOT NULL`: pastikan juga memperhitungkan baris amortisasi kwitansi proyek (`OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION'`) dan saat mengecek status dokumen yang menyerap DP, periksa baik di `sales_invoices` maupun di `kwitansi` (`pl.link_01`).

---

### TARGET 3: Pembaruan Skrip Uji `tests/test_kwitansi_tax_profile_compliance.py`
- **Berkas:** [`tests/test_kwitansi_tax_profile_compliance.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_kwitansi_tax_profile_compliance.py)
- **Tindakan:**
  - Sesuaikan seluruh query verifikasi pengujian termin & retensi yang sebelumnya membaca `FROM sales_invoices WHERE kode = ?` menjadi `FROM kwitansi WHERE kode = ?`.
  - Verifikasi bahwa kolom fisik `kwitansi` (`tipe`, `dp_mode`, `bruto_prestasi_sen`, `dp_potongan_sen`, `retensi_potongan_sen`, `is_retensi_claimed`, `dpp_sen`, `ppn_sen`, `nominal_tagihan_sen`, `nominal_cair_sen`, `status`, `journal_kode`, `reversal_journal_kode`) terisi secara akurat.
  - Jalankan `pytest tests/test_kwitansi_tax_profile_compliance.py` hingga 100% PASSED.

---

## 5. INSTRUKSI PROMPT UNTUK MEMULAI CHAT BARU

Salin dan tempel perintah berikut di sesi chat baru:

```text
BACA FILE INI TERLEBIH DAHULU:
1. TUNDUK EKSEKUSI.md
2. docs/plans/2026-10-29_SELFBRIEF_CUTOVER_TABEL_MANDIRI_KWITANSI_DBV87.md
3. docs/DATABASE_DICTIONARY.md (Seksi 17)

Eksekusi TARGET 1, TARGET 2, dan TARGET 3 di dalam Selfbrief tersebut secara literal, presisi, dan bebas overengineering.
Skema DBV-87 sudah aktif di migrations/runner.py — dilarang mengubah runner.py atau melakukan bump DBV lagi.
```

---

## 6. PANDUAN MODUL-MODUL TAMBAHAN DBV-87 & ALUR PEMBAYARAN VENDOR / SUBKONTRAKTOR

Tiga tabel baru yang disiapkan pada skema fisik `DBV-87` di `migrations/runner.py` adalah fondasi masa depan (*enhancement*) dan tidak menghambat operasional akuntansi maupun pembayaran vendor/subkontraktor yang saat ini sudah berjalan.

### A. Modul Addendum Kontrak CCO Proyek (`project_contract_addendums`)
- **Tabel Fisik:** `project_contract_addendums` (`migrations/runner.py` baris 2795–2828).
- **Fungsi:** Mencatat riwayat Addendum Kontrak Awal (`adendum_ke = 0`) dan pekerjaan tambah/kurang / *Change Contract Order* (`'KERJA_TAMBAH'`, `'KERJA_KURANG'`, `'PERPANJANGAN_WAKTU'`) per-proyek.
- **Status Operasional:** Plafon nilai kontrak aktif saat ini langsung dibaca dari `cost_centers.nilai_kontrak`.

### B. Modul Kontrak & Tagihan Subkontraktor (`vendor_contracts` & `vendor_contract_billings`)
- **Tabel Fisik:** 
  - `vendor_contracts` (`migrations/runner.py` baris 2830–2874): Master SPK / Kontrak Kerja Subkontraktor & Vendor Borongan.
  - `vendor_contract_billings` (`migrations/runner.py` baris 2876–2946): Tagihan opname termin subkontraktor (pasangan simetris 1:1 dari tabel `kwitansi` untuk sisi Hutang Kontrak Pekerjaan).
- **Fungsi:** Mengakomodasi penerbitan SPK formal kepada subkontraktor borongan dengan masa pemeliharaan garansi, pemotongan uang muka subkon, dan penahanan retensi tukang.

### C. 4 Jalur Resmi Pembayaran Vendor & Subkontraktor Eksisting (100% Aktif)
Operasional pembayaran vendor material maupun jasa borongan subkontraktor saat ini berjalan normal tanpa hambatan melalui:
1. **Faktur Pembelian & Pelunasan Kas/Bank (`PUR-01` / `purchase_invoices` & `PAY-01` / `payment_out`):**
   - Tagihan vendor/subkontraktor dicatat pada Faktur Pembelian bertipe baris `JASA` dan dikaitkan ke kode proyek (`cost_center`).
   - Pembayaran hutang via Kas atau Bank diproses melalui menu Pelunasan Hutang (*Payment Out*).
2. **Kasbon Kerja Mandor / Subkontraktor (`KAS-01` / `kasbon`):**
   - Uang muka kerja operasional mandor/subkon yang dipertanggungjawabkan memotong tagihan borongannya.
3. **Kas Kecil Lapangan (`OPS-01` / `petty_cash`):**
   - Biaya operasional langsung tukang di lapangan.
4. **Payroll Upah Tenaga Kerja & Mandor (`PAY-03` / `upah_lines` & `labor_groups`):**
   - Pembayaran upah harian atau borongan tenaga kerja lapangan per kelompok kerja.


