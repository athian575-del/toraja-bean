# Ringkasan Detail Kebijakan Bisnis & Hukum Teknis Aplikasi (coffeecoGL)

Berdasarkan dokumen arsitektur inti (`MASTER_MAP_FLOW.md`, `DATABASE_DICTIONARY.md`, dan `MASTER_MAP_MODULES.md`), berikut adalah ringkasan mendetail mengenai kebijakan bisnis, serta hukum teknis untuk Backend dan API.

---

## 1. Kebijakan & Logika Bisnis (Business Policies)

Aplikasi ini beroperasi dengan mengedepankan integritas akuntansi, otomatisasi jurnal, dan pembatasan wewenang.

1. **Titik Masuk Utama (Entry Point):** Alur kas bermula dari *Upload* Rekening Koran Bank. Transaksi nyata berbasis pergerakan uang yang divalidasi dengan rekening koran (Staging & Posting).
2. **Zero-Sum Journal:** Semua jurnal transaksi WAJIB seimbang (*Balance*). Total Debit harus sama persis dengan Total Kredit (dalam satuan sen). Sistem akan menolak transaksi yang tidak *balance*.
3. **Sistem Penguncian Periode (Period Lock):** Transaksi dan koreksi bebas dilakukan pada periode terbuka (*Open Period*). Setelah *Hard Close* dilakukan, dilarang keras melakukan *backdating*. Koreksi wajib menggunakan jurnal penyesuaian (*Adjusting Entry*) di periode berjalan.
4. **Reversal, Bukan Hapus (The "Never Delete" Rule):** 
   - Dokumen finansial/jurnal **tidak boleh dihapus** (`DELETE`). Pembatalan menggunakan metode Reversal (Jurnal Pembalik otomatis dengan prefix `REV-`).
   - Data master dilarang dihapus (menghindari kerusakan *Foreign Key*); dinonaktifkan menggunakan status *Soft Delete* (`is_active = 0`).
5. **Manajemen Cabang & Offline Sync:** 
   - Pusat memiliki otoritas eksklusif pembuatan Master Data (Karyawan, Vendor, COA, dll). Cabang hanya berfokus pada data operasional harian/transaksi.
   - Sinkronisasi Offline didukung lewat *Merge Engine* dengan protokol keamanan PSAK 1 (validasi *zero-sum* lokal sebelum cabang mengekspor data bundle ke server).
6. **Ghost Movement & Jasa Bypass:** Untuk modul inventori, item berjenis `JASA` tidak akan memicu perpindahan stok gudang (langsung ke jurnal). Item fisik yang dibeli namun langsung dialokasikan ke proyek (Cost Center) mengalami *Ghost Movement* (stok masuk dan keluar di waktu yang sama agar beban terekam tanpa merusak jumlah stok gudang).
7. **Pemisahan Wewenang (Tier Akses):** Data rahasia (Gaji Kantor, Tutup Buku, Pemasukan Client) hanya bisa diakses oleh *Owner*, sementara operasional (Kasbon, Upah Tukang, Kas Kecil) dapat didelegasikan ke operator/staf.

---

## 2. Hukum Teknis Backend (Backend Technical Laws)

Aturan-aturan di bawah ini bersifat mutlak (*hard stop*) dan dilarang dilanggar selama pengembangan sistem:

1. **Single Foundation Schema:** Sistem menganut doktrin satu fondasi. File `migrations/runner.py` adalah SUMBER KEBENARAN TERTINGGI untuk DDL. Dilarang melakukan *patching* atau `ALTER TABLE`. Skema dipastikan menggunakan *CREATE* murni di versi mutakhir.
2. **Uang Wajib INTEGER (Sen):** Semua nilai moneter di database **WAJIB** disimpan sebagai `INTEGER` dalam skala sen (1 Rupiah = 100 sen). Dilarang keras menggunakan tipe `FLOAT`, `REAL`, atau `DECIMAL` untuk uang demi mencegah *floating-point error*. Operasi uang dikendalikan oleh helper `core/money.py`.
3. **Kuantitas & Waktu Boleh REAL:** Durasi (jam kerja) atau kuantitas barang boleh menggunakan `REAL`/`FLOAT`. Jika ada perkalian uang dan waktu, harus diproses menggunakan fungsi pembulatan resmi `multiply_money(int_sen, float_qty)`.
4. **Semantic Key (String Opaque):** 
   - Eliminasi penggunaan `id` AUTOINCREMENT pada tabel transaksi dan entitas utama. Sebagai gantinya, tabel menggunakan **Semantic Key** (kolom `kode` bertipe `TEXT`, misal `INV-2023-001`).
   - Tabel anak (Lines) menggunakan *Composite Key* (`header_kode`, `id`), di mana `id` adalah nomor urut baris (1, 2, 3...), bukan auto-increment global.
5. **No Hardcode:** Semua nominal, akun COA, dan tipe data terkait bisnis dilarang ditanamkan langsung di kode (`hardcode`). Nilai harus diselesaikan (*resolved*) melalui konfigurasi database (seperti Master Karyawan, `coa_categories`, dsb).
6. **Universal Audit Trail & Optimistic Locking:** 
   - Seluruh tabel transaksi & master wajib memiliki 8 kolom infrastruktur (termasuk `created_by`, `updated_at`, `branch_id`).
   - Tabel kritis wajib menerapkan kolom `version` untuk *optimistic locking* dalam mencegah bentrokan manipulasi data secara berbarengan.
7. **Foreign Keys (PRAGMA):** Integritas data dipaksa dengan Foreign Keys (ON) pada setiap koneksi. Relasi referensi sistem eksternal menggunakan akhiran `_kode` (contoh: `customer_kode`, bukan `customer_id`).

---

## 3. Hukum Teknis API & Integrasi (API Technical Laws)

Sistem menggunakan FastAPI dan membagi modul melalui struktur endpoint yang tegas:

1. **Kontrak Keselarasan Pydantic:** Payload JSON (Frontend API) harus memetakan 1:1 propertinya dengan skema *Backend Pydantic*. Dilarang menciptakan "field palsu" di antarmuka UI jika tidak diakomodasi di backend (contoh: memaksa input `hari_kerja_aktual` jika backend menghitung pajak tersendiri).
2. **Response Rupiah vs Store Sen:** Semua endpoint API *response* (GET) akan secara otomatis mengonversi format *INTEGER sen* ke format *Decimal Rupiah* menggunakan `from_sen()` agar frontend siap pakai. Sebaliknya, endpoint *request* (POST/PUT) mengonversi rupiah yang masuk menjadi sen lewat `to_sen()`.
3. **Journal Gateway Contract:** Modul apapun yang berinteraksi dengan API Jurnal wajib menyediakan:
   - `tanggal` (Format `YYYY-MM-DD`)
   - `no_dokumen`
   - `modul` (SystemModule Enum)
   - `keterangan`
   - `source_type` (Tabel sumber, misal `purchase_invoices`)
   - `source_kode` (ID Dokumen Semantic Key asal)
4. **Struktur Modul Terisolasi:** Domain bisnis dipisahkan melalui prefix API yang solid, misalnya:
   - `FIN`: Akuntansi Utama, Jurnal, COA (`routes/coa_api.py`, `journal_api.py`).
   - `PAY`: Payroll, Upah, Pekerja, Kasbon (`payroll/routes/...`).
   - `BNK`: Perbankan, Rekonsiliasi, Kas Kecil.
   - `OPS`, `PUR`, `SAL`: Proyek, Vendor, Pembelian, Penjualan.
5. **Statutory Engine Decoupling:** Pajak dan BPJS dipisahkan dari pencatatan layer operasional penggajian (Upah Tukang). Proses perpajakan diselesaikan pada layer *Statutory* pada saat *Posting* yang akan mencari identitas murni pekerja (`person_kode`) untuk dibekukan.
6. **Anti-Cache Development:** Semua layanan statis (`.js`/`.css`) dari API diinstruksikan membawa header `Cache-Control: no-store` demi mencegah *browser cache* mengganggu siklus development aplikasi front-end yang berbasis monolitis.
