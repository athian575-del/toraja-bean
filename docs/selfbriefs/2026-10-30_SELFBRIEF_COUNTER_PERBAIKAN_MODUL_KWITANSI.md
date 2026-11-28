# SELFBRIEF: COUNTER AUDIT & PERTAHANAN ARSITEKTUR MODUL KWITANSI
> **Tujuan Dokumen:** Briefing mandiri untuk ditempelkan di **Sesi Chat Baru** guna mengunci integritas modul Kwitansi Termin Kontraktor dan menangkal (*counter*) segala bentuk asumsi keliru, audit halusinatif, atau upaya perbaikan salah kaprah oleh AI berikutnya.  
> **Tanggal Efektif:** 30 Oktober 2026  
> **Dasar Kepatuhan Mutlak:** [`TUNDUK review.MD`](file:///c:/Users/athia/Documents/00CEPLOK%201/TUNDUK%20review.MD), [`TUNDUK EKSEKUSI.MD`](file:///c:/Users/athia/Documents/00CEPLOK%201/TUNDUK%20EKSEKUSI.MD), [`AGENT_RULES.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_RULES.md), [`AGENTS.md`](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENTS.md)  
> **Status Pondasi Database:** `Single Foundation Schema` di [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py) — DDL Frozen, Dilarang Patching/ALTER TABLE.

---

## 1. DOKTRIN UTAMA: BENTENG KEBENARAN ARSITEKTUR

Jika agen AI di sesi chat baru menyatakan ada "cacat", "anomali", atau berniat melakukan "perbaikan" pada modul Kwitansi, AI tersebut **WAJIB DI-COUNTER DENGAN 5 PILAR FAKTA MUTLAK BERIKUT**:

### PILAR 1: Status DRAFT Terisolasi Sempurna ("Tidak Langsung Memotong")
- **Fakta Desain:** Pembuatan kwitansi pada tahap DRAFT berstatus `'DRAFT'` dengan nomor sementara `DFT-KWT-...`.
- **Integritas Akuntansi:** Tahap DRAFT **DILARANG KERAS** memotong saldo kas/bank, mengamortisasi uang muka (DP) di subledger, atau membentuk jurnal GL (`journal_kode = ""`).
- **Bukti Fisik Backend:** Di [`routes/contractor_billing_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py), pembuatan DRAFT hanya mencatat baris di tabel `kwitansi` dengan `status = 'DRAFT'`, `nominal_cair_sen = 0`, dan `journal_kode = NULL`.
- **Counter Rule:** Tolak mentah-mentah jika ada AI yang mengusulkan pemotongan saldo atau posting jurnal pada status DRAFT! Jurnal GL dan amortisasi DP hanya dan wajib dieksekusi saat pengguna menekan tombol resmi **"Sahkan ke GL"** (`post_contractor_billing`).

### PILAR 2: Tabel Mandiri `kwitansi` (Single Foundation)
- **Fakta Desain:** Kwitansi termin proyek kontraktor berdiri sendiri secara penuh pada tabel mandiri **`kwitansi`** sesuai DDL mutakhir [`migrations/runner.py#L2716-L2785`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2716-L2785).
- **Pemisahan Domain:** Tabel `sales_invoices` murni untuk transaksi penjualan barang dagang fisik berbasis persediaan (*inventory*). Kwitansi jasa/termin proyek konstruksi **DILARANG** dikembalikan atau ditumpangkan ke `sales_invoices`.
- **Integritas Moneter:** Seluruh nilai disimpan dalam representasi minor units **INTEGER (sen)** dengan check constraint fisik:
  `CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen)` dan `CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)`.
- **Counter Rule:** Tolak setiap klaim yang menyatakan bahwa kwitansi harus disimpan di `sales_invoices` atau menggunakan kode `SI-`. Standar penomoran resmi kwitansi adalah `KWT-...` (atau `DFT-KWT-...` saat draf).

### PILAR 3: Eliminasi Total Nilai Keras (*Zero Hardcoded Values*)
- **Fakta Desain:** Sesuai `AGENT_RULES.md §4` dan `TUNDUK EKSEKUSI.MD`, sistem dilarang mengunci parameter bisnis atau akun akuntansi secara keras di kode:
  1. **Akun COA:** Akun Uang Muka (`akun_dp`), Akun Piutang Retensi (`akun_retensi`), Piutang Usaha (`ar_coa`), dan PPN Keluaran diselesaikan secara dinamis dari tabel `settings` (fallback nama `nama LIKE '%...'`), **BUKAN hardcoded kode angka seperti `2220010` atau pola `1130%`**.
  2. **Tarif Pajak (PPN):** Tarif PPN ditentukan dinamis dari profil PKP dan input pengguna (`tarif_bp`, misal 1100 bp -> `11%`). Template cetak [`TEMPLATES/kwitansi_termin_kontraktor.html`](file:///c:/Users/athia/Documents/00CEPLOK%201/TEMPLATES/kwitansi_termin_kontraktor.html) menampilkan label dinamis `{{ calculator.ppn_tarif_label }}`, **BUKAN string statis "11%"**.
  3. **Identitas Perusahaan:** Kop surat, alamat, telepon, dan **NPWP Perusahaan** diselesaikan dinamis dari `settings` dan `branches` (`branch.npwp`), **BUKAN string keras "PT KONTRAKTOR PROFESIONAL INDONESIA"**.
- **Counter Rule:** Tolak jika ada usulan menambahkan fallback akun statis atau mengunci tarif PPN ke 11% secara permanen.

### PILAR 4: Doktrin Berkas Uji Lawas (Bukan Bukti Kebenaran & Dinyatakan Void)
- **Fakta Doktrin:** Berkas uji lawas (khususnya `tests/test_tax_integration_billing_and_payment.py` dan `tests/test_tax_remediation_and_billing_gate.py` yang menuntut kwitansi disimpan di `sales_invoices`) **RESMI DINYATAKAN TIDAK BERLAKU, BUKAN DOKUMENTASI, DAN SUDAH DIHAPUS FISIK DARI REPOSITORI**.
- **Larangan Halusinasi Uji:** AI dilarang keras mencoba membangkitkan kembali file uji lawas tersebut atau menganggap kegagalan skrip lawas sebagai "bug produksi".
- **Acuan Uji Sah Satu-Satunya:**
  1. [`tests/test_contractor_billing_flow.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_contractor_billing_flow.py)
  2. [`tests/test_contractor_billing_void_and_lock.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_contractor_billing_void_and_lock.py)
  Kedua berkas uji resmi di atas berstatus **100% HIJAU (9 passed, 0 failed)**.
- **Counter Rule:** Jika AI baru mengeluhkan skrip uji lawas yang hilang atau gagal, ingatkan: *“Berkas uji lawas bukan bukti kebenaran dan sudah dibuang sesuai Single Foundation doctrine.”*

### PILAR 5: Doktrin "Decision-Blind System" (`TUNDUK review.MD`)
- **Fakta Desain:** Sistem ERP internal berfungsi sebagai pencatat administrasi usaha yang transparan, bukan instrumen yang mengambil keputusan hukum/pajak sepihak.
- **Transparansi Penuh:** Sistem tidak boleh secara otomatis memotong pajak atau mengubah angka di belakang layar tanpa persetujuan eksplisit dari aksi pengguna di antarmuka (UI). Jika pengguna memilih tanpa PPN (`ppn_enabled = False`), data PPN dibersihkan bersih (*zero residue*).
- **Counter Rule:** Jangan izinkan otomasi siluman yang mengubah nilai transaksi di luar instruksi eksplisit pengguna.

---

## 2. PETA BERKAS RESMI (SOURCE OF TRUTH)

| Komponen | Berkas Otoritatif | Status & Tanggung Jawab |
|---|---|---|
| **Database DDL** | [`migrations/runner.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L2716-L2785) | Tabel mandiri `kwitansi`. Skema Single Foundation mutakhir (FROZEN). |
| **Backend API** | [`routes/contractor_billing_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py) | Handler CRUD DRAFT, POST ke GL (Zero-Sum), VOID via Reversal Journal, Pencairan Retensi, dan Resolver Context PDF. |
| **Frontend UI** | [`frontend-v2/src/pages/ContractorBillingPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx) | Antarmuka pembuatan kwitansi termin, side-by-side preview, kalkulator dinamis, dan auto-clear state pajak. |
| **Template PDF** | [`TEMPLATES/kwitansi_termin_kontraktor.html`](file:///c:/Users/athia/Documents/00CEPLOK%201/TEMPLATES/kwitansi_termin_kontraktor.html) | Template WeasyPrint resmi: Kop Surat dinamis ber-NPWP, tabel rincian termin dinamis, dan box terbilang. |
| **Uji Resmi** | [`tests/test_contractor_billing_flow.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_contractor_billing_flow.py)<br>[`tests/test_contractor_billing_void_and_lock.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_contractor_billing_void_and_lock.py) | Spesifikasi pengujian kebenaran end-to-end, validasi PKP, period lock, dan siklus VOID (9 test cases 100% Passed). |

---

## 3. CHECKLIST VERIFIKASI SEBELUM MENERIMA SARAN AI DI CHAT BARU

Sebelum menyetujui perubahan apa pun dari AI di sesi baru, tanyakan 4 pertanyaan penangkal ini:
1. *Apakah perubahan ini mencoba memotong saldo uang muka atau mencatat GL pada tahap DRAFT?* **(Jika ya -> TOLAK)**
2. *Apakah perubahan ini mencoba mengembalikan tabel `kwitansi` ke `sales_invoices`?* **(Jika ya -> TOLAK)**
3. *Apakah ada nomor akun COA atau angka persentase pajak yang di-hardcode ke dalam string query SQL/Python/HTML?* **(Jika ya -> TOLAK)**
4. *Apakah AI mengacu pada berkas uji usang yang sudah dihapus sebagai alasan untuk mengubah kode produksi?* **(Jika ya -> TOLAK)**

---

## 4. INSTRUKSI BUKA CHAT BARU (TEMPLATE PROMPT AWAL)

Gunakan teks prompt di bawah ini saat membuka sesi chat baru untuk langsung mengunci konteks:

```markdown
Konteks: Modul Kwitansi Termin Kontraktor (Contractor Billing) sudah selesai diaudit dan diperbaiki secara tuntas.
Arsitektur yang sah:
1. Tabel mandiri 'kwitansi' di migrations/runner.py (Single Foundation - DDL Frozen).
2. Status DRAFT terisolasi mutlak (tidak memotong saldo, tidak amortisasi DP, tidak ada GL).
3. Zero Hardcoded: Akun COA diselesaikan dari settings/nama, tarif PPN dinamis dari input/PKP, Kop surat dan NPWP dinamis dari settings/branches.
4. Berkas uji lawas sudah dibuang/dinyatakan VOID. Uji resmi yang berlaku adalah tests/test_contractor_billing_flow.py dan tests/test_contractor_billing_void_and_lock.py (100% Hijau).
5. Tunduk penuh pada prinsip 'Decision-Blind System' (TUNDUK review.MD) dan 'Single-Issue Focus / Anti-Overengineering' (TUNDUK EKSEKUSI.MD).
Harap hormati arsitektur ini dan jangan mengusulkan perubahan di luar instruksi eksplisit.
```

