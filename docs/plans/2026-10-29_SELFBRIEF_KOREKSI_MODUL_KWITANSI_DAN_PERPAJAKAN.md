# SELFBRIEF: KOREKSI SISTEMATIK MODUL KWITANSI, UANG MUKA, DAN SIKLUS PEMBALIKAN PAJAK
> **Dokumen Panduan Eksekusi untuk Sesi Chat Baru**  
> **Dasar Kepatuhan:** `TUNDUK REVIEW.MD`, `TUNDUK EKSEKUSI.md`, `AGENT_RULES.md`, `AGENTS.md`  
> **Status Skema DB:** `FROZEN SCHEMA (DBV-86)` — DILARANG BUMP DBV / DILARANG UBAH `migrations/runner.py`.

---

## 1. TUJUAN & LATAR BELAKANG PEKERJAAN

Dokumen ini disusun sebagai instruksi kerja mandiri (*self-brief*) yang detail, terukur, dan berbasis bukti fisik (*evidence-based*) untuk sesi kerja perbaikan di chat baru. 

Pekerjaan ini bertujuan menuntaskan 5 temuan cacat implementasi yang tersisa dari audit Sign-Off tanggal 29 Oktober 2026 pada modul:
1. **Kwitansi Termin Kontraktor (`ContractorBilling`)**
2. **Uang Muka Pelanggan (`CustomerDP`)**
3. **Pencatatan & Pembalikan Pajak Komersial (`tax_ledger_entries`)**

---

## 2. KONSENSUS ARSITEKTUR & PRINSIP DESAIN (WAJIB DIPATUHI)

Sesuai arahan `TUNDUK REVIEW.MD` dan konsensus yang telah dikunci bersama Pengguna:

1. **Prinsip "Decision-Blind System":**
   - Sistem ERP internal **bukan** cabang server kantor pajak (DJP). Sistem bertugas mencatat administrasi usaha secara jujur dan transparan.
   - Sistem **dilarang mengambil keputusan sepihak di belakang layar**, dilarang mengubah hitungan secara siluman, dan dilarang menjebak pengguna di antarmuka (UI) dengan state residu tersembunyi.
   - Setiap pemotongan pajak (PPN/PPh) harus menunggu instruksi/pilihan eksplisit dari pengguna. Jika pengguna membatalkan pilihan pajak, sistem harus secara bersih membersihkan datanya (*auto-clear*).

2. **Pembedaan Tegas 4 Instrumen Transaksi:**
   - **Faktur Penjualan (`sales_invoices` itemized):** Tagihan penjualan barang fisik (Qty $\times$ Harga Satuan, memotong persediaan).
   - **Kwitansi Tagihan Termin (`sales_invoices` dengan `anchor_1 = 'KWITANSI_TERMIN'`):** Tagihan progres/jasa proyek (Nilai Kontrak, Bruto Prestasi, Amortisasi DP, Retensi). Disimpan di `sales_invoices`, detail di `link_02`.
   - **Kwitansi Tanda Terima Uang Muka (`payment_in_header` dengan `anchor_1 = 'DP'`):** Tanda terima kas masuk di muka sebelum penyerahan pekerjaan. Diakui sebagai Utang Uang Muka, bukan omzet.
   - **Kwitansi Pelunasan Kas/Bank (`payment_in_header` pelunasan piutang):** Realisasi kas masuk pelunasan faktur/termin.

3. **Prinsip Pembatalan (VOID) Komersial vs Fiskal:**
   - Pembatalan transaksi sebelum pelaporan SPT Masa dan sebelum penyetoran kas ke negara adalah **koreksi pembukuan komersial biasa**.
   - **Dilarang keras:** `DELETE FROM tax_ledger_entries` (merusak rantai audit).
   - **Wajib:** Menggunakan baris pembalik (*Reversal Entry*) bertanda negatif (`allow_offset=True`), nomor dokumen berprefiks `REV-...`, dan menautkan kolom `link_01` (atau `journal_kode`) ke **kode jurnal pembalik** (`REV-JRN-...`), bukan ke jurnal asli yang dibatalkan.

---

## 3. RINCIAN 5 AREA KOREKSI FISIK (SURGICAL TARGETS)

Setiap agen pelaksana di sesi chat baru **hanya boleh menyentuh berkas-berkas di bawah ini** dengan presisi bedah:

---

### TARGET 1: Backend Pembalikan Void DP & Pembersihan Dead Code
- **Berkas Target:** [`routes/customer_dp_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py)
- **Lokasi & Masalah Fisik:**
  1. Pada baris 1193–1201, fungsi `_void_dp_tax_ledger_reversal` saat ini dipanggil **sebelum** `void_journal`:
     ```python
     # KODE SAAT INI (CACAT):
     _void_dp_tax_ledger_reversal(c, dp_hdr, void_date, branch_id, username)
     if dp_hdr["journal_kode"]:
         rev_kode = void_journal(c, dp_hdr["journal_kode"], ...)
     ```
     Akibatnya, fungsi reversal pajak tersebut menyimpan `"journal_kode": dp_hdr.get("journal_kode")` (jurnal lama yang batal), bukan kode jurnal pembalik (`rev_kode`).
  2. Pada baris 1118–1121, query pembacaan pajak di `_void_dp_tax_ledger_reversal` tidak mengecualikan baris yang sudah pernah di-reverse:
     ```sql
     WHERE doc_kode = ? AND modul_sumber IN ('customer_dp', 'customer_dp_wht', 'customer_dp_apply')
     ```
     Jika ada baris `REV-...`, query ini berisiko memicu *double-reversal*.
  3. Pada baris 1203–1206, terdapat eksekusi *dead query* bekas penghapusan `DELETE`:
     ```python
     c.execute(
         "SELECT 1 WHERE 1=0 AND (? IS NULL OR ? IS NULL OR ? IS NULL)",
         (dp_kode, dp_kode, f'%"dp_kode": "{dp_kode}"%'),
     )
     ```
- **Tindakan Perbaikan:**
  1. Pindahkan pemanggilan `_void_dp_tax_ledger_reversal` ke **setelah** blok `void_journal` dan oper parameter `reversal_journal_kode=rev_kode`. Simpan `rev_kode` ke kolom `journal_kode` pada payload `record_tax_ledger_entry`.
  2. Tambahkan klausa `AND (doc_nomor IS NULL OR doc_nomor NOT LIKE 'REV-%')` pada query `_void_dp_tax_ledger_reversal`.
  3. Hapus bersih blok *dead query* `SELECT 1 WHERE 1=0 ...`.

---

### TARGET 2: Backend Idempotensi Pembalikan Pajak Kwitansi Termin
- **Berkas Target:** [`routes/contractor_billing_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py)
- **Lokasi & Masalah Fisik:**
  Pada fungsi `void_contractor_billing` di baris 1672–1675, 1947–1950, dan 1990–1993, query pembacaan baris pajak yang akan di-offset belum memiliki proteksi terhadap baris reversal.
- **Tindakan Perbaikan:**
  Tambahkan filter `AND (no_dokumen NOT LIKE 'REV-%')` (atau `AND (doc_nomor NOT LIKE 'REV-%')`) pada setiap query pembacaan pajak sebelum memanggil `record_tax_ledger_entry(..., allow_offset=True)` untuk menjamin integritas idempotent.

---

### TARGET 3: Frontend Kwitansi Termin — Auto-Clear State & Anti-Residu PPN
- **Berkas Target:** [`frontend-v2/src/pages/ContractorBillingPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx)
- **Lokasi & Masalah Fisik:**
  1. Pada baris 155–186, checkbox PPN memiliki properti:
     ```jsx
     checked={canApplyPpn && ppnEnabled}
     disabled={!canApplyPpn}
     ```
     Jika pengguna mencentang PPN saat tanggal valid (`ppnEnabled = true`), lalu menggeser `tanggal` ke luar masa berlaku PKP (`canApplyPpn = false`), checkbox menjadi terkunci dan tampak tidak tercentang di layar. Namun state internal `ppnEnabled` **tetap `true`**.
  2. Saat pengguna menekan **Simpan Draf**, validasi di baris 390–405:
     ```javascript
     if (ppnEnabled) {
       if (!isPkpIntervalValid) {
         addToast('error', 'Tanggal kwitansi berada di luar masa efektif PKP...');
         return;
       }
     }
     ```
     menolak penyimpanan draf, sementara pengguna tidak bisa mematikan centang PPN karena kontrolnya terkunci (*disabled*).
  3. Hal yang sama terjadi pada modal pencairan retensi: `retentionPpnEnabled` di baris 670–692 dan baris 2285–2291.
- **Tindakan Perbaikan:**
  1. Tambahkan efek reaktif: ketika `canApplyPpn` bernilai `false`, otomatis jalankan `setPpnEnabled(false)`.
  2. Ketika `canApplyRetentionPpn` bernilai `false`, otomatis jalankan `setRetentionPpnEnabled(false)`.
  3. Pastikan pada `handleSaveDraft` dan `handleConfirmClaimRetention`, evaluasi validasi PPN hanya aktif jika `canApplyPpn && ppnEnabled` bernilai benar.

---

### TARGET 4: Frontend Uang Muka DP — Auto-Clear DPP/PPh & Modal Konfirmasi Posting
- **Berkas Target:** [`frontend-v2/src/pages/CustomerDownPaymentsPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/CustomerDownPaymentsPage.jsx)
- **Lokasi & Masalah Fisik:**
  1. Pada baris 543–573, dropdown `form.pph_jenis` jika diubah kembali ke `""` (`— Tanpa Potongan PPh —`), nilai `form.potongan_pph` dan `form.no_bukti_potong` tidak dibersihkan (*tidak auto-clear*), sehingga memicu validasi error di baris 186 saat klik Simpan Draf.
  2. Pada baris 510–515, jika `canApplyPpn` menjadi `false`, input `form.dpp` tampak kosong di layar (`value={canApplyPpn ? form.dpp : ''}`), namun state `form.dpp` tetap menyimpan angka lama dan ditolak di baris 161.
  3. Modal **Konfirmasi Penerimaan Uang Muka** (`openPost` / `postForm` / `handlePost`) pada baris 89–120 dan 748–841 belum memiliki kolom input untuk memotong PPh (`pph_jenis`, `potongan_pph`, `no_bukti_potong`) saat pencairan dana, padahal kontrak backend [`PostCustomerDPBody`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L132-L141) sudah siap menerimanya.
- **Tindakan Perbaikan:**
  1. Pada `onChange` dropdown `pph_jenis`, jika nilai yang dipilih adalah `""`, otomatis set `potongan_pph: ''` dan `no_bukti_potong: ''`.
  2. Jika `canApplyPpn` menjadi `false`, otomatis bersihkan `form.dpp = ''`.
  3. Tambahkan field opsional potongan PPh (`pph_jenis`, `potongan_pph`, `no_bukti_potong`) pada modal `postForm` saat konfirmasi penerimaan dana, sehingga pengguna dapat mencatat pemotongan PPh yang baru diketahui saat bukti transfer kasir masuk.

---

### TARGET 5: Penyelarasan Dokumen Sign-Off & Skrip Uji
- **Berkas Target:**
  1. [`tests/test_kwitansi_tax_profile_compliance.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_kwitansi_tax_profile_compliance.py)
  2. [`docs/sign_offs/2026-10-29_Kwitansi_Dan_Kepatuhan_Profil_Pajak.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/sign_offs/2026-10-29_Kwitansi_Dan_Kepatuhan_Profil_Pajak.md)
- **Tindakan Perbaikan:**
  1. Bersihkan manipulasi SQL manual pada pengujian void termin; uji alur posting dan void riil.
  2. Perbarui dokumen Sign-Off dengan log eksekusi `pytest` yang otentik dan cuplikan kode (*code snippets*) yang 100% cocok dengan kode fisik aktual.

---

## 4. NEXT TARGETS / BACKLOG (DI LUAR CAKUPAN TUGAS INI)

Sesuai aturan `TUNDUK REVIEW.MD` (Single-Issue Focus), anomali sekunder berikut dicatat sebagai backlog dan **tidak boleh dieksekusi pada sesi ini**:
- **[`gl_engine/policy.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/gl_engine/policy.py#L45-L47):** Filter `SourcePolicy` pada `sales_invoices` saat ini membaca seluruh invoice selain `VOID`. Perlu pembaruan terpisah agar mengecualikan `status = 'DRAFT'` agar draf kwitansi termin tidak masuk ke rekapitulasi pajak komersial sebelum disahkan.

---

## 5. INSTRUKSI MULAI UNTUK CHAT BARU

Saat membuka sesi chat baru, berikan instruksi berikut:
```text
BACA FILE INI TERLEBIH DAHULU:
1. TUNDUK REVIEW.MD
2. TUNDUK EKSEKUSI.md
3. docs/plans/2026-10-29_SELFBRIEF_KOREKSI_MODUL_KWITANSI_DAN_PERPAJAKAN.md

Perbaiki ke-5 target koreksi yang tertulis di dalam Selfbrief tersebut secara surgical.
Dilarang mengubah runner.py dan dilarang bump DBV.
```

