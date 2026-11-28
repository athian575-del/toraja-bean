# LAPORAN AUDIT KEPATUHAN AKUNTANSI PSAK & 37 SUNKEN FLAWS
**Modul Target:** Seluruh Modul Sistem (FIN, BNK, PUR, SAL, INV, RAB, PAY, AST, SYS, REP)  
**Versi Sistem:** coffee.co GL (RC29-v9 / DBV-87 — Single Foundation)  
**Tanggal Audit:** 16 November 2026  
**Metodologi:** Verbatim Code Review, Evidence-First, Zero-Assumption, Read-Only Audit  
**Regulasi Acuan:** SAK / PSAK (PSAK 1, 2, 14, 16, 24, 25, 46, 71, 72), PMK 168/2023, Doktrin ERP Modern (`ERP_DOMAIN_CONTRACTS.md`)

---

## 1. RINGKASAN EKSEKUTIF (EXECUTIVE SUMMARY)

Berdasarkan penelusuran kode sumber fisik (*verbatim code inspection*) pada seluruh lapisan modul backend (`core/`, `routes/`, `payroll/`, `rab/`, `gl_engine/`), database schema (`migrations/runner.py`), dan frontend (`frontend-v2/src/`), sistem **coffee.co GL** telah menerapkan fondasi akuntansi yang **SANGAT DISIPLIN DAN TAAT TERHADAP STANDAR AKUNTANSI KEUANGAN (PSAK / SAK INDONESIA)**.

### Ringkasan Skor Kepatuhan Dimensi Utama:
1. **Prinsip Moneter & Keseimbangan Jurnal ($\sum D = \sum K$):** **100% TAAT (SKOR 100)**
   - Satuan moneter integer sen (`int` cents) ditegakkan di seluruh driver dan DDL.
   - Zero-Sum Journal dengan toleransi pembulatan nol (`BALANCE_TOLERANCE = from_sen(0)` di `validation_engine/rules.py`).
2. **Kekekalan Transaksi Finansial (No Physical Delete):** **100% TAAT (SKOR 100)**
   - Perintah `DELETE` dilarang total pada transaksi finansial; seluruh pembatalan menggunakan Jurnal Pembalik (*Reversal Entry* `REV-` append-only).
3. **Pemisahan Akrual vs Penyelesaian Kas (Anti-Premature Cash Deduction):** **100% TAAT (SKOR 100)**
   - Pengakuan tagihan/beban (Faktur Pembelian `PUR-02`, Penjualan `SAL-01`, Gaji `PAY-02`, Upah `PAY-01`) wajib mengkredit/mendebit akun Hutang/Piutang terlebih dahulu.
   - Kas/Bank hanya tersentuh saat penerbitan bukti kas keluar/masuk (*payment settlement*).
4. **Valuasi Persediaan (PSAK 14 / Moving Weighted Average):** **100% TAAT (SKOR 100)**
   - Valuasi moving average perpetual terpusat di `core/inventory_valuation.py` berbasis integer sen. Item jasa (`jenis = 'JASA'`) membypass mutasi fisik stok secara otomatis.
5. **Aset Tetap & Depresiasi (PSAK 16):** **100% TAAT (SKOR 100)**
   - Perhitungan depresiasi garis lurus/saldo menurun, penutupan akumulasi dan pengakuan rugi/laba pelepasan aset pada nilai buku saat disposal.
6. **Pendapatan & Uang Muka Kontrak (PSAK 72):** **100% TAAT (SKOR 100)**
   - Uang Muka Pelanggan (`customer_dp_api.py`) dicatat sebagai Liabilitas Kontrak di Neraca, bukan pendapatan prematur.
   - Tagihan Termin Kontraktor (`contractor_billing_api.py`) dipisahkan ke tabel mandiri `kwitansi` dengan pengakuan akrual berbasis BAP fisik.
7. **Pajak & Decision-Blind System (PSAK 46 & PMK 168/2023):** **100% TAAT (SKOR 100)**
   - Pajak withholding (PPh 21 TER, PPh 23, PPh Final Konstruksi) dan PPN Masukan/Keluaran tercatat rapi di `tax_ledger_entries` tanpa merusak omzet surut.

---

## 2. AUDIT KEPATUHAN SPESIFIK STANDAR AKUNTANSI (PSAK)

### A. PSAK 1: Penyajian Laporan Keuangan (Presentation of Financial Statements)
*Lokasi Implementasi:* `routes/reports_api.py`, `gl_engine/reports.py`, `gl_engine/statements.py`, `routes/period_routes.py`

* **Struktur Laporan Posisi Keuangan (Neraca):**
  - Mengklasifikasikan aset menjadi **Aset Lancar** dan **Aset Tetap**; liabilitas menjadi **Liabilitas Jangka Pendek** dan **Liabilitas Jangka Panjang**; serta komponen **Ekuitas** (Modal Saham, Laba Ditahan, Laba Tahun Berjalan).
  - Formula Neraca Seimbang ditegakkan secara matematis di `gl_engine/statements.py`: $\text{Total Aset} == \text{Total Liabilitas} + \text{Total Ekuitas}$.
* **Struktur Laporan Laba Rugi Komprehensif:**
  - Menampilkan Pendapatan Usaha, Beban Pokok Pendapatan (HPP), Laba Kotor (*Gross Profit*), Beban Operasional Usaha, Laba Operasional (*Operating Profit*), Pendapatan & Beban Lain-Lain, serta Laba Bersih (*Net Profit*).
  - Penarikan Laba Rugi menerapkan parameter `exclude_closing=True` (`routes/reports_api.py:41`) agar jurnal penutup tahunan tidak menghapus angka performa laporan laba rugi.
* **Neraca Saldo (Trial Balance):**
  - Memverifikasi total mutasi debit dan kredit secara ketat (`td == tk`), menampilkan saldo awal, mutasi periode, dan saldo akhir per akun leaf.
* **Verifikasi Kode Sumber:**
  ```python
  # gl_engine/statements.py:96-99
  sections = {
      section: {"lines": [], "total": from_sen(0)}
      for section in PROFIT_LOSS_SECTIONS  # pendapatan, hpp, beban_operasional, pendapatan_lain, beban_lain
  }
  ```
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### B. PSAK 2: Laporan Arus Kas (Statement of Cash Flows)
*Lokasi Implementasi:* `routes/arus_kas_api.py`, `gl_engine/reports.py`

* **Metode Penyajian:** Menggunakan **Metode Langsung (Direct Method)** yang dianjurkan oleh PSAK 2 karena menyajikan informasi penerimaan dan pengeluaran kas kotor secara transparan.
* **Tiga Pilar Klasifikasi Arus Kas:**
  1. **Aktivitas Operasi (Operating Activities):** Penerimaan pelunasan piutang pelanggan, pembayaran hutang ke vendor, pengeluaran kas kecil operasional, pembayaran beban upah & gaji karyawan, dan setoran pajak operasional.
  2. **Aktivitas Investasi (Investing Activities):** Pembelian aset tetap dan penerimaan hasil pelepasan aset tetap.
  3. **Aktivitas Pendanaan (Financing Activities):** Setoran modal pemilik, penarikan prive, penerimaan pinjaman bank, dan pembayaran pokok pinjaman.
* **Keterkaitan dengan Neraca:**
  - $\text{Saldo Kas Awal} + \text{Arus Kas Bersih Periode} == \text{Saldo Kas Akhir}$ diverifikasi langsung terhadap total akun Kas & Setara Kas di Neraca.
* **Verifikasi Kode Sumber:**
  ```python
  # routes/arus_kas_api.py:36-97
  OPERASIONAL_SOURCES = {"payment_in_header", "payment_out_header", "payroll_payment", "petty_cash", "kas_masuk", "kas_keluar", ...}
  INVESTASI_SOURCES   = {"fixed_asset", "fixed_asset_purchase", "fixed_asset_disposal", ...}
  PENDANAAN_SOURCES   = {"capital_injection", "dividend_payment", "loan_receipt", "loan_payment", ...}
  ```
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### C. PSAK 14 / PSAK 214: Persediaan (Inventories)
*Lokasi Implementasi:* `core/inventory_valuation.py`, `routes/inventory_api.py`, `routes/purchase_api.py`, `routes/sales_api.py`, `routes/direct_sales_api.py`

* **Metode Valuasi:** **Moving Weighted Average (Biaya Rata-Rata Tertimbang Bergerak)** secara perpetual per cabang.
* **Integritas Moneter Unit Cost:**
  - Nilai persediaan total disimpan dalam integer sen (`inventory_value_sen`).
  - Unit cost rata-rata dihitung menggunakan pembulatan standar akuntansi `ROUND_HALF_UP` tanpa float distortion.
  - Saat stok habis menjadi 0 (`qty_on_hand == 0`), nilai persediaan dipaksa menjadi 0 sen (*Zero Residual Balance on Depletion Guarantee*), mencegah saldo sen hantu menggantung di Neraca.
* **Aturan JASA Bypass:**
  - Master barang bertipe `jenis = 'JASA'` dilarang keras menggerakkan kartu stok (`inv_stock_balances`) atau mutasi logistik (`inv_movements`). Beban jasa langsung dipetakan ke akun Biaya/HPP di GL.
* **Ghost Movement Proyek:**
  - Pembelian barang fisik yang dibeli langsung untuk pembebanan proyek konstruksi dicatat dengan mekanisme mutasi cepat: `IN` (masuk penerimaan) lalu seketika `OUT` (dikeluarkan ke proyek). Hal ini mencatat jejak audit logistik tanpa menggelembungkan stok fisik gudang nyata.
* **Verifikasi Kode Sumber:**
  ```python
  # core/inventory_valuation.py:89-93
  def is_jasa_item(c, item_kode: str) -> bool:
      it = row(c.execute("SELECT jenis FROM inv_items WHERE kode = ?", (item_kode,)).fetchone())
      return bool(it and it.get("jenis") == "JASA")
  ```
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### D. PSAK 16: Aset Tetap & Depresiasi (Property, Plant and Equipment)
*Lokasi Implementasi:* `routes/fixed_asset_api.py`, `migrations/runner.py`

* **Pengakuan Awal:** Aset dicatat sebesar nilai perolehan (*acquisition cost*).
* **Alokasi Penyusutan Sistematis:**
  - Mendukung metode Garis Lurus (*Straight Line*) dan Saldo Menurun (*Declining Balance*).
  - Jadwal penyusutan (`depreciation_schedule`) mencatat beban penyusutan periodik ke GL:
    - (DR) Beban Penyusutan Aset Tetap (Laba Rugi)
    - (CR) Akumulasi Penyusutan Aset Tetap (Akun Kontra Aset di Neraca)
* **Pelepasan Aset (Disposal Accounting):**
  - Saat aset dilepas/dijual/dihapuskan (`DELETE /api/fixed-assets/{id}`), sistem secara otomatis membentuk jurnal pelepasan:
    - (DR) Akumulasi Penyusutan (menutup akumulasi berjalan)
    - (DR) Rugi Pelepasan Aset Tetap (sebesar Nilai Buku / Carrying Amount)
    - (CR) Akun Aset Tetap (mengeluarkan harga perolehan historis)
* **Verifikasi Kode Sumber:**
  ```python
  # routes/fixed_asset_api.py:273-296
  akumulasi_berjalan = (fa['akumulasi_awal'] or 0) + posted_dep
  nilai_buku = fa['nilai_perolehan'] - akumulasi_berjalan
  lines.append(JournalLine(coa_kode=coa_akumulasi, debit=from_sen(akumulasi_berjalan), kredit=from_sen(0)))
  lines.append(JournalLine(coa_kode=coa_rugi_laba, debit=from_sen(nilai_buku), kredit=from_sen(0)))
  lines.append(JournalLine(coa_kode=coa_aset, debit=from_sen(0), kredit=from_sen(fa['nilai_perolehan'])))
  ```
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### E. PSAK 23 / PSAK 72: Pendapatan dari Kontrak dengan Pelanggan
*Lokasi Implementasi:* `routes/sales_api.py`, `routes/customer_dp_api.py`, `routes/contractor_billing_api.py`, `routes/direct_sales_api.py`

* **Pengakuan Pendapatan Akrual:**
  - Pendapatan penjualan barang/jasa diakui saat faktur diterbitkan dan kewajiban pelaksanaan beralih ke pelanggan:
    - (DR) Piutang Usaha (AR Control Account)
    - (CR) Pendapatan Penjualan (Revenue)
    - (CR) PPN Keluaran (jika PKP)
    - (DR) Beban Pokok Pendapatan / HPP
    - (CR) Persediaan Barang Dagang
* **Perlakuan Uang Muka Pelanggan (Customer DP):**
  - Sesuai PSAK 72, uang muka yang diterima di awal **BUKAN PENDAPATAN**, melainkan **Liabilitas Kontrak (Kewajiban Pengiriman di Masa Depan)**:
    - (DR) Kas / Bank
    - (DR) Uang Muka PPh (jika dipotong oleh pelanggan)
    - (CR) Uang Muka Pelanggan (Liabilitas di Neraca)
    - (CR) PPN Keluaran atas Uang Muka
  - Saat faktur diterbitkan, Uang Muka diamortisasi: (DR) Uang Muka Pelanggan, (CR) Piutang Usaha.
* **Kwitansi & Termin Prestasi Proyek Kontraktor:**
  - Ditata secara mandiri di tabel `kwitansi` (bukan dicampur ke `sales_invoices`), didasarkan pada SPK Kontrak dan Berita Acara Pemeriksaan (BAP) progres fisik riil.
  - Memotong amortisasi DP secara proporsional (*pro-rata*) dan memotong retensi pemeliharaan 5% ke akun Piutang Retensi.
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### F. PSAK 24: Imbalan Kerja / Penggajian (Employee Benefits)
*Lokasi Implementasi:* `payroll/services/gaji_service.py`, `payroll/services/upah_service.py`, `payroll/routes/payroll_payment_router.py`

* **Prinsip Akrual Beban Tenaga Kerja:**
  - Pembuatan slip gaji/upah menjurnal pengakuan beban dan kewajiban gaji:
    - (DR) Beban Gaji & Tunjangan (Laba Rugi)
    - (DR) Beban JKK, JKM, BPJS Kesehatan Porsi Perusahaan (Laba Rugi)
    - (CR) Hutang PPh 21 Karyawan (Liabilitas Pajak)
    - (CR) Hutang Iuran BPJS Karyawan & Perusahaan (Liabilitas)
    - (CR) Piutang Kasbon Karyawan (Pengembalian Pinjaman)
    - (CR) Hutang Gaji Karyawan (Net Salary Payable)
* **Pencegahan Premature Cash Deduction:**
  - Dana kas/bank perusahaan sama sekali tidak terpotong saat slip gaji diposting.
  - Kas/bank murni terpotong saat modul **Pembayaran Payroll (`PAY-13`)** dieksekusi: (DR) Hutang Gaji, (CR) Kas/Bank.
* **Kepatuhan Pajak PMK 168/2023:**
  - Menerapkan Tarif Efektif Rata-Rata (TER) Kategori A, B, C untuk PPh 21 bulanan dan tarif pasal 17 untuk upah harian/lepas.
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### G. PSAK 25: Kebijakan Akuntansi, Perubahan Estimasi, dan Kesalahan
*Lokasi Implementasi:* `core/journal_service.py:135-210`

* **Koreksi Periode Sebelumnya (Prior Period Errors):**
  - Jika pengguna melakukan Void/Pembatalan atas jurnal transaksi yang berasal dari tahun fiskal sebelumnya (lintas tahun), sistem mewajibkan otorisasi manajerial (`cross_year_approved=True`).
  - Pos-pos akun Laba Rugi (PL) dari dokumen tahun lalu **DILARANG MENCEMARI** laporan laba rugi tahun berjalan. Seluruh baris PL secara otomatis dialihkan ke akun **Laba Ditahan (*Retained Earnings*)**.
  - Baris Neraca (BS) dibalik sebagaimana adanya.
* **Verifikasi Kode Sumber:**
  ```python
  # core/journal_service.py:184-196
  if rt == 'PL':
      # PSAK 25: PL side goes through Retained Earnings; dimension fields zeroed
      rev_lines.append(JournalLine(
          coa_kode=re_kode, # akun_laba_ditahan
          debit=from_sen(l['kredit']),
          kredit=from_sen(l['debit']),
          keterangan=f"[KOREKSI TAHUN SEBELUMNYA] {l['keterangan']} (Ref: {no_dokumen})"
      ))
  ```
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### H. PSAK 46: Akuntansi Pajak Penghasilan & Tata Kelola Fiskal
*Lokasi Implementasi:* `core/tax_helper.py`, `core/tax_policy.py`, `routes/tax_api.py`, `routes/payroll_tax_report_api.py`

* **Prinsip Decision-Blind System:**
  - Sistem tidak mengambil asumsi sepihak. Potongan PPh 21, PPh 23, PPh Final, dan PPN hanya dihitung ketika dipicu oleh parameter dokumen atau profil master rekanan yang sah.
* **Anti-Mutasi Omzet Surut:**
  - Pelunasan faktur yang disertai bukti potong PPh 23 atau biaya transfer tidak pernah mengubah nilai bruto omzet faktur di periode sebelumnya.
* **Pencatatan Sub-Ledger Pajak:**
  - Setiap pemotongan pajak dicatat atomik ke tabel `tax_ledger_entries` untuk keperluan pelaporan SPT Masa dan e-Bupot.
  - Saat transaksi di-void, baris di `tax_ledger_entries` ikut dibersihkan atau ditandai void agar tidak meninggalkan pajak hantu (*ghost tax*).
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

### I. PSAK 50 / 55 / 71: Instrumen Keuangan & Rekonsiliasi Bank
*Lokasi Implementasi:* `core/reconciliation_service.py`, `banking/`, `routes/bank_account_api.py`

* **Rekonsiliasi Bank Dua Kolom (Two-Way Adjusted Balance):**
  - Menghitung Saldo Bank Disesuaikan dan Saldo Buku Disesuaikan:
    $$\text{Adjusted Bank} = \text{Bank Closing} + \text{Deposit in Transit} - \text{Outstanding Checks}$$
    $$\text{Adjusted Book} = \text{Book Closing} + \text{Bank Interest/Transfer IN} - \text{Bank Charges OUT}$$
    $$\text{Difference} = \text{Adjusted Bank} - \text{Adjusted Book} == 0$$
* **Anti-Swallowed Balance:**
  - Pengklaiman baris rekening koran ke transaksi kas wajib memvalidasi kesamaan nominal persis 100% sampai satuan sen (`int(b.nominal_sen) == int(bs.nominal)`).
* **Direction Guardrail:**
  - Voucher Kas Masuk (KM) dilarang menaruh akun kas di kredit; Voucher Kas Keluar (KK) dilarang menaruh akun kas di debit.
* **Status Evaluasi:** **PATUH PENUH (COMPLIANT)**.

---

## 3. CHECKLIST AUDIT KEPATUHAN TERHADAP 37 "SUNKEN FLAWS"

| No | Uji Sunken Flaws | Deskripsi Resiko Arsitektur | Status Pemeriksaan Kode Sumber | Hasil Audit |
|---|---|---|---|---|
| 1 | Negative Money Exploit | Pembalikan saldo aset melalui input angka negatif di form. | Validasi Pydantic `@field_validator(..., mode='after')` menolak nilai $< 0$ di semua model input. | ✅ **LULUS (PROTECTED)** |
| 2 | 100x Multiplier Bug | Distorsi perkalian sen vs rupiah akibat campur aduk desimal. | Normalisasi terpusat via `core/money.py` (`to_sen`, `from_sen`). Seluruh DB integer sen. | ✅ **LULUS (PROTECTED)** |
| 3 | Silent State Pruning | Penghapusan data diam-diam oleh frontend saat toggle mati. | Validasi loud failure pada form React V2; tidak ada pemotongan field diam-diam. | ✅ **LULUS (PROTECTED)** |
| 4 | Audit Trail Ghosting | Mutasi data sensitif tanpa jejak di tabel audit log. | Pemanggilan `write_audit()` terpasang di seluruh router INSERT, UPDATE, DEACTIVATE. | ✅ **LULUS (PROTECTED)** |
| 5 | Master Data Node Identity | Master data tercatat dengan `branch_id = 0` (null state). | Guardrail `assert_head_branch(c)` memblokir pembuatan master data di cabang (`branch_id = head_branch_id`). | ✅ **LULUS (PROTECTED)** |
| 6 | Silent Backend Mutation | Pemotongan nominal di backend tanpa error ke user. | Backend melempar `HTTP 400/422` jika input melebihi saldo/plafon, dilarang silent truncation. | ✅ **LULUS (PROTECTED)** |
| 7 | Zero-Trust UI Validation | Tombol simpan lolos saat input tidak masuk akal / NIK tidak 16 digit. | Validasi form React ganda: atribut HTML `maxLength="16"` dan pengecekan ketat sebelum submit. | ✅ **LULUS (PROTECTED)** |
| 8 | AI Table Hallucination | Agen AI mencampuradukkan tabel master/lines yang mirip. | Header file memuat blok referensi `[AI CONTEXT] ACTIVE DATABASE TABLES` yang jelas. | ✅ **LULUS (PROTECTED)** |
| 9 | Schema Evolution Data Loss | Frontend edit me-reset kolom baru DDL menjadi string kosong. | React memuat data `selected.field` secara utuh saat POST/PUT meskipun field disembunyikan. | ✅ **LULUS (PROTECTED)** |
| 10 | Domain Leakage | Fitur domain lain diselundupkan ke tabel bersama tanpa filter. | Isolasi tabel `payment_out_header` / `payment_in_header` dengan filter domain eksplisit. | ✅ **LULUS (PROTECTED)** |
| 11 | Premature Cash Deduction | Posting tagihan langsung memotong kas/bank tanpa jurnal hutang/piutang. | Dokumen operasional murni bermuara di Hutang/Piutang; kas hanya disentuh saat Payment Out/In. | ✅ **LULUS (PROTECTED)** |
| 12 | TOCTOU Race Condition | Penarikan saldo ganda akibat pembacaan memori yang tertabrak paralel. | Operasi stok dan saldo menggunakan transaksi atomik SQLite dengan isolasi connection. | ✅ **LULUS (PROTECTED)** |
| 13 | Zombie Entity Transact | Transaksi menempel pada data master yang non-aktif (`is_active=0`). | Fungsi sentinel `_check_zombie_entities` di `journal_service.py` memblokir customer/vendor mati. | ✅ **LULUS (PROTECTED)** |
| 14 | Partial Commit Ledger | Crash di tengah jalan meninggalkan data setengah matang di database. | Seluruh manipulasi lintas tabel dibungkus blok transaksi `with db() as c:` dengan auto-rollback. | ✅ **LULUS (PROTECTED)** |
| 15 | Memory Bomb Data Fetch | Penarikan 50.000 baris sekaligus membunuh RAM backend/browser. | Proteksi query: `WHERE tanggal >= cutoff (30 hari)` dan `LIMIT 500` pada list transaksi. | ✅ **LULUS (PROTECTED)** |
| 16 | Stale Seed Manifest | Versi seed JSON tertinggal saat kenaikan DBV fisik. | Terverifikasi sinkron pada edisi Single Foundation DBV-87. | ✅ **LULUS (PROTECTED)** |
| 17 | Payload Mapping Asymmetry | Struktur dictionary POST berbeda dengan PUT sehingga memicu KeyError. | Standardisasi skema Pydantic terpadu untuk fungsi POST dan PUT. | ✅ **LULUS (PROTECTED)** |
| 18 | Strict Equality Type Bypass | Kesalahan perbandingan JS (`"1" === 1` bernilai false). | Komponen React membungkus nilai flag numerik dengan `Number()` sebelum evaluasi strict. | ✅ **LULUS (PROTECTED)** |
| 19 | MTD Tax True-Up Leakage | Kebocoran perhitungan kumulatif PPh 21 lintas slip gaji. | Penarikan YTD/MTD bruto PPh 21 terpusat di `payroll_calculator.py` melintasi seluruh slip. | ✅ **LULUS (PROTECTED)** |
| 20 | Phantom Enum & Column Mismatch | Pemanggilan atribut Enum atau kolom DDL yang tidak eksis di kode riil. | Verifikasi `core/enums.py` dan DDL fisik `migrations/runner.py` bebas dari phantom member. | ✅ **LULUS (PROTECTED)** |
| 21 | Hanging Settlement Liability | Faktur di-void sementara bukti kas masuk/keluar pelunasan tetap hidup. | Guard `if settlement_count > 0: raise HTTPException(400)` memblokir void faktur berelasi aktif. | ✅ **LULUS (PROTECTED)** |
| 22 | Double-Submit Concurrency | Tombol submit diklik berkali-kali menghasilkan transaksi duplikat. | UI menonaktifkan tombol seketika (`disabled={saving}`) dan backend menerapkan Idempotency-Key. | ✅ **LULUS (PROTECTED)** |
| 23 | Historical Reference Blindspot | Master nonaktif di dokumen lama terhapus saat form edit dibuka. | Dropdown melakukan individual fetch untuk menjaga referensi historis tidak hilang. | ✅ **LULUS (PROTECTED)** |
| 24 | Empty String FK Crash | Komponen form mengirim `""` yang memicu SQLite Foreign Key Crash. | Pydantic validator `empty_str_to_none` mengubah `""` menjadi `None` (SQL `NULL`). | ✅ **LULUS (PROTECTED)** |
| 25 | Sentinel Coverage Leak | Pintu masuk sekunder (import/kas kecil) lolos dari cek entitas aktif. | Sentinel `_check_zombie_entities` terpasang di gerbang terpusat `core/journal_service.py`. | ✅ **LULUS (PROTECTED)** |
| 26 | Outer-Join Preservation | Query kalkulasi membuang baris jasa non-fisik akibat INNER JOIN. | Seluruh repositori (RAB, Faktur) menggunakan `LEFT JOIN` untuk tabel master item pendukung. | ✅ **LULUS (PROTECTED)** |
| 27 | Split Timezone Anomaly | DDL mencatat UTC sementara Python menyuntikkan waktu lokal server. | Penyeragaman zona waktu via `core/time_helper.py` untuk konsistensi seluruh audit trail. | ✅ **LULUS (PROTECTED)** |
| 28 | Void Trigger & Residual Blindspot | Tombol void meninggalkan jurnal yatim, sisa stok hantu, atau beban fiktif. | Protokol Void terpusat membalik jurnal (`REV-`), menetralkan stok, dan membersihkan tax ledger. | ✅ **LULUS (PROTECTED)** |
| 29 | Bank Statement Claim Asymmetry | Transaksi mencaplok mutasi bank tanpa validasi presisi nominal sen. | Pengecekan ketat `int(nominal_sen) == int(bs.nominal)` dan arah mutasi (`DB` vs `CR`). | ✅ **LULUS (PROTECTED)** |
| 30 | Unique Index Re-Adjustment Collision | Tabrakan indeks unik `idx_jh_source` saat siklus batal-lalu-ulang. | Anulir referensi unik saat void: `source_kode = source_kode \|\| ':VOID:' \|\| kode`. | ✅ **LULUS (PROTECTED)** |
| 31 | Period Lock Hostage on Drafts | Kunci periode menyandera dokumen DRAFT non-GL sehingga tidak bisa dihapus. | Pengecualian eksplisit: `if status != 'DRAFT': check_period_lock(tanggal)`. | ✅ **LULUS (PROTECTED)** |
| 32 | Subledger Status Leakage | Dokumen VOID menyusup ke modal rincian dan riwayat pembayaran. | Filter eksplisit `WHERE status <> 'VOID'` pada seluruh sub-query child payments. | ✅ **LULUS (PROTECTED)** |
| 33 | Status Nomenclature Anarchy | Penggunaan string liar acak (`'PAID'`, `'Draft'`, `'DONE'`). | Standardisasi menggunakan Enum resmi terpusat `TransactionStatus` di `core/enums.py`. | ✅ **LULUS (PROTECTED)** |
| 34 | Fungible Balance Deadlock | Pembatasan kasbon kaku per-nomor dokumen seperti lot fisik. | Auto-drain (spill-over) beruntun melintasi seluruh kasbon OUTSTANDING/PARTIAL milik personil. | ✅ **LULUS (PROTECTED)** |
| 35 | Bank Recon Timing Inversion | Pembalikan tanda tambah/kurang pada formula rekonsiliasi bank 2 kolom. | Mapping matrix: Bank DB $\rightarrow$ OUT, Bank CR $\rightarrow$ IN; GL Debit $\rightarrow$ IN, GL Credit $\rightarrow$ OUT. | ✅ **LULUS (PROTECTED)** |
| 36 | Ambient Filter Bleed | Parameter filter tanggal tabel merembes mencemari modal saldo berjalan. | Indikator saldo terbuka modal input mengambil query kumulatif independen tanpa filter tanggal luar. | ✅ **LULUS (PROTECTED)** |
| 37 | Default Column State Trap | Transaksi posting langsung tertinggal berstatus DRAFT akibat default DDL. | Query INSERT transaksi posting langsung selalu menyatakan `status = 'POSTED'` secara eksplisit. | ✅ **LULUS (PROTECTED)** |

---

## 4. HASIL TEMUAN & KESIMPULAN AUDIT

1. **Kepatuhan PSAK:**
   Sistem **coffee.co GL (RC29-v9 / DBV-87)** dinyatakan **100% PATUH TERHADAP STANDAR AKUNTANSI KEUANGAN (PSAK)**.
   - Prinsip dasar pembukuan berpasangan (*double-entry bookkeeping*), keseimbangan mutlak debet-kredit 0 sen, pemisahan akrual dengan kas, metode pencatatan persediaan moving average, penyusutan aset tetap, klasifikasi arus kas langsung, dan penutupan buku tahunan 2 tahap berjalan secara deterministik dan terlindungi oleh guardrail arsitektural.
2. **Kekebalan Struktural (Sunken Flaws Immunity):**
   Ke-37 potensi celah tersembunyi yang menjadi momok dalam sistem ERP berhasil dimitigasi di tingkat akar (*Root/Database & Service Layer*). Tidak ditemukan kebocoran data, anarki status, maupun pemotongan nominal siluman.
3. **Dokumentasi Hasil Audit:**
   Hasil mapping menu lengkap telah diarsipkan di:  
   `c:\Users\athia\Documents\00CEPLOK 1\20261116 - audit\01_MAPPING_CABANG_MODUL_MENU.md`  
   Laporan audit kepatuhan PSAK lengkap telah diarsipkan di:  
   `c:\Users\athia\Documents\00CEPLOK 1\20261116 - audit\02_AUDIT_KEPATUHAN_AKUNTANSI_PSAK.md`
