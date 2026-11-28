# 📋 Template Audit: Pendeteksi 37 "Sunken Flaws" (Celah Tenggelam) Lintas Modul

Gunakan dokumen ini sebagai kerangka baku (*template*) setiap kali Anda mengaudit modul baru (Partner, Proyek, Buku Besar, dll) atau saat Anda ingin menguji hasil pekerjaan AI lain. Template ini berfokus pada **Celah Struktural (Systemic Flaws)** yang sering terlewat karena tidak menghasilkan *Error* di layar, melainkan merusak integritas data perlahan-lahan.

---

## 1. Uji "Negative Money Exploit" (Reverse Asset)
Modul finansial (Pembayaran, Kasbon, Upah, Penjualan, Pembelian) rentan dimanipulasi dengan input angka minus.
- [ ] **Frontend Check:** Apakah ada pengecekan `if (nominal < 0)` yang memblokir proses `handleSave()`?
- [ ] **Pydantic Check:** Apakah API Model (`Body`/`Line`) menggunakan `@field_validator(..., mode='after')` untuk `raise ValueError` jika variabel bernilai `< 0`?
- [ ] **Testing:** Coba input `-5000000`. Jika tembus, Jurnal akan tidak seimbang (Hutang berubah jadi Piutang). Modul tersebut GAGAL.

## 2. Uji "100x Multiplier Bug" (Integer vs Float)
ERP ini mewajibkan **seluruh uang disimpan dalam bentuk sen (Integer)** di SQLite.
- [ ] **Write Check (`to_sen`):** Apakah di dalam repositori (`repo.py`), semua parameter berbau uang dibungkus dengan `to_sen(b.nominal)` sebelum di-`INSERT`/`UPDATE`?
- [ ] **Read Check (`from_sen`):** Apakah di dalam fungsi `get_all` dan `get_by_kode`, nilai yang di-`SELECT` dari database diurai kembali menggunakan `from_sen(r['nominal'])` sebelum dilempar ke React?
- [ ] **Testing:** Input angka `5.000.000` di UI. Simpan. Edit lagi. Simpan lagi. Jika angka berubah menjadi `500.000.000`, fungsi `from_sen` pasti tertinggal. Modul GAGAL.

## 3. Uji "Silent State Pruning" (Penghapusan Paksa oleh UI)
React seringkali secara agresif menghapus (*wipe*) nilai di dalam formulir jika sebuah *toggle* dimatikan.
- [ ] **Frontend Check:** Cari blok `if (toggle === false) { payload.field = ''; }` di dalam fungsi `handleSave`. 
- [ ] **Evaluasi Bisnis:** Tanyakan, apakah wajar data tersebut dibunuh tanpa sepengetahuan pengguna? (Kasus PTKP: Tidak wajar karena menyalahi PPh 21).
- [ ] **Solusi Wajib (Loud Failure):** Jangan diam-diam mereset data. Ganti menjadi: `if (!payload.field) return toast('Harap isi data', 'error');`

## 4. Uji "Audit Trail Ghosting" (Penyembunyian Jejak)
Data transaksi dan data master yang sensitif wajib masuk ke `audit_logs`.
- [ ] **Backend Check:** Buka repositori `update()` dan `deactivate()`. 
- [ ] **Validator:** Apakah ada pemanggilan `write_audit(c, 'nama_table', kode, 'UPDATE', old_data, new_data)`?
- [ ] **Testing:** Edit nama vendor/pekerja. Cek tabel `audit_logs`. Jika kosong, sistem akuntabilitas telah dibongkar. Modul GAGAL.

## 5. Uji Otorisasi Data Master vs Transaksi (`branch_id` Node Identity)
Sesuai arsitektur Node Identity, `branch_id = 0` adalah `SYSTEM_ROOT` / NULL STATE (database belum diaktivasi), **BUKAN Kantor Pusat**. Kantor Pusat adalah node di mana `current_branch_id == head_branch_id` (keduanya bernilai 10000–99999).
- [ ] **Master Data Check:** Data Master (COA, Bank, Employee, Vendor, Customer) wajib ber-`branch_id = current_branch_id` Kantor Pusat (DILARANG hardcode 0). Backend wajib memiliki guardrail `if current_branch != head_branch_id: raise HTTPException(403)`. Di form UI React, DILARANG menyediakan input `branch_id` manual.
- [ ] **Transactional Check:** Transaksi bisnis (Jurnal, Kasbon, Penjualan, Pembelian) **SELALU** mengikat `branch_id` node aktif (`payload.branch_id = session.branch_id`) dan DILARANG keras ber-`branch_id = 0`.

## 6. Uji "Silent Backend Mutation" (Pemotongan Siluman)
Jika Frontend sudah mengotorisasi sebuah nilai (contoh: pemotongan kasbon atau upah), Backend **dilarang keras** mengubah/menganulir angka tersebut secara sepihak tanpa mengembalikan *error* ke *user*.
- [ ] **Backend Check:** Cari manipulasi *variable assignment* seperti `if val > limit: val = limit` di *Service layer*.
- [ ] **Solusi:** Hapus limitasi sepihak tersebut. Backend harus memproses (walau hasilnya *negative balance*) atau menolak (mereturn `400 Bad Request` / `422 Unprocessable Entity`), bukan mengubah angka secara diam-diam.

## 7. Uji "Zero-Trust UI Validation" (Lolosan Logika Kosong & Batas Kritis)
Sistem tidak boleh mengizinkan *user* menekan tombol simpan jika kombinasi logikanya tidak masuk akal, atau format data identitas tidak valid secara nasional, meskipun tidak melanggar tipe data.
- [ ] **Frontend Identity Check (NIK/KTP):** Pastikan field `no_ktp` atau `nik` memiliki proteksi ganda: atribut HTML `maxLength="16"` dan pencegat `if (val.length !== 16)` dengan *Loud Failure* (Toast Error) sebelum melakukan `POST/PUT`. Jangan asumsikan *Backend* yang memblokirnya.
- [ ] **Frontend Logic Check:** Apakah ada logika pengaman (contoh: Peringatan jika Hari Kerja = 0 tapi ada input Tunjangan Makan)?
- [ ] **Solusi:** Pasang atribut HTML pembatas (*maxLength/min*), peringatan visual (*Loud Failure*), dan **Confirmation Modal Barrier** sebelum melempar *payload* ke API.

## 8. Uji "AI Table Hallucination" (Hilangnya Guardrails Konteks)
Agen AI rentan mengarang atau mencampuradukkan tabel (contoh: *workers* vs *employees*) jika file tidak memiliki jangkar referensi yang kuat.
- [ ] **Code Check:** Apakah di bagian atas berkas (*header file*) terdapat blok khusus `[AI CONTEXT] ACTIVE DATABASE TABLES`?
- [ ] **Solusi:** Wajibkan setiap modul (baik `.jsx`, `.py` service, maupun `.py` router) memiliki blok komentar yang mendeklarasikan *Master Reference*, *Transaction Header*, dan *Transaction Lines*.

## 9. Uji "Schema Evolution Data Loss" (Celah Pembaruan Skema)
Sering terjadi ketika struktur *Database* diperbarui (contoh: transisi DBV-63 ke DBV-65 dengan penambahan field *COA Mapping*), namun *Frontend* lama tidak ikut diperbarui untuk menampung field baru tersebut dalam `INITIAL_FORM`.
- [ ] **Data Drift Check:** Pastikan semua field baru dari `runner.py` (seperti `coa_beban_gaji_kode`, `anchor_1`, dll.) telah diregistrasi ke dalam `INITIAL_FORM` dan objek *payload* (bahkan jika tidak ditampilkan di UI).
- [ ] **Silent Wipe Danger:** Jika *Frontend* mengirimkan objek *Edit* tanpa menyertakan variabel baru, *Pydantic* akan meresetnya menjadi kosong/`None`. Repositori SQLite akan membabi-buta menjalankan `UPDATE SET coa_... = ''`, menyebabkan seluruh konfigurasi Admin terhapus permanen setiap kali *user* mengklik "Simpan".
- [ ] **Solusi:** Di sisi React, saat memuat data (*fetch*), ambil variabel baru tersebut (`payload.field_baru = selected.field_baru || ''`) dan **kembalikan secara utuh** saat *POST/PUT* meskipun field tersebut disembunyikan dari layar UI.

## 10. Uji "Domain Leakage" (Penyelundupan Fitur Lintas Modul & Kebocoran Tabel Bersama)
Seringkali karena alasan "kepraktisan", sebuah formulir dipaksa menelan entitas dari domain lain (Contoh: Bon pengeluaran material disusupkan ke dalam dokumen Gaji Pekerja), ATAU query modul spesifik domain (PUR / SLS) membaca langsung tabel transaksi *shared* (`payment_out_header`, `payment_in_header`) tanpa menyaring kolom identitas domain (`vendor_kode` / `customer_kode` / alokasi faktur).
- [ ] **Architecture Check:** Apakah ada tabel *child* atau kolom input yang secara esensi akuntansi/bisnis berbeda alam dengan *parent*-nya? (HRD vs Petty Cash).
- [ ] **Shared Table Read Isolation Check:** Apakah endpoint modul spesifik domain (`GET /purchase/payments-out`, `GET /sales/payments-in`) membaca tabel pengeluaran/penerimaan kas bersama secara terbuka tanpa filter penanda domain? Dokumen Payroll/Gaji/Upah yang masuk ke `payment_out_header` TIDAK BOLEH bocor ke layar Pembelian Vendor dengan kolom alokasi faktur `-` dan vendor kosong.
- [ ] **Cross-Domain Void Barrier Check:** Apakah endpoint Void modul (mis. `DELETE /purchase/payments-out/{kode}`) memiliki proteksi pencegahan pembatalan silang agar staf Pembelian tidak dapat secara tidak sengaja membatalkan slip upah tukang / gaji karyawan yang tersimpan di header yang sama?
- [ ] **Impact Warning:** Pemaksaan domain atau ketiadaan isolasi tabel bersama menyebabkan data lintas divisi bocor ke register kerja, membingungkan kasir/operator, serta membuka celah kecelakaan pembatalan (Void) transaksi divisi lain.
- [ ] **Solusi Wajib:** 
  1. *Input Level:* Pisahkan input di modul masing-masing (Modul A dan Modul B), catat sebagai `Hutang (Account Payable)`, lalu lunasi di modul *Kas Keluar (Bulk Payment)*.
  2. *Query Read Level:* Wajibkan klausul `(p.vendor_kode IS NOT NULL OR EXISTS (SELECT 1 FROM payment_out_lines ...))` pada seluruh endpoint pembacaan pembayaran pembelian.
  3. *Action Void Level:* Pasang *guard barrier* yang menolak pembatalan jika dokumen berelasi ke `worker_kode` / `payroll_payment_lines`.

## 11. Uji "Premature Cash Deduction" (Bypass Jurnal Akrual/Hutang)
Kesalahan arsitektur fatal di mana tombol "POSTING" pada dokumen *Invoice/Payroll* di-*hardcode* untuk langsung menambah/memotong saldo Kas/Bank.
- [ ] **Backend Check:** Buka logika pembuatan `JournalLine`. Apakah saat pengakuan dokumen (Posting), sistem langsung mendebit/mengkredit **Akun Bank/Kas**?
- [ ] **Impact Warning:** Melanggar standar PSAK (Akuntansi Akrual). Menghancurkan Modul Rekonsiliasi Bank karena sistem akan mencetak mutasi bank kecil-kecil, sementara mutasi riil di rekening koran hanya ada 1 baris *Bulk Transfer*.
- [ ] **Solusi Wajib:** Tombol *Posting* pada dokumen operasional **HANYA BOLEH** bermuara di akun Hutang/Piutang (Pengakuan Beban). Saldo Kas/Bank murni **HANYA BOLEH** tersentuh saat ada Bukti Transfer (Resi) yang dieksekusi via Modul *Payment / Receipt*.

## 12. Uji "TOCTOU Race Condition" (Penarikan Saldo Ganda)
Kesalahan membaca saldo di memori Python, lalu memberi jeda sebelum memotong tabel, yang rentan ditabrak oleh *request* paralel.
- [ ] **Concurrency Check:** Cari blok logika yang membaca sisa stok/saldo (via `fetchone`), lalu menggunakan blok `if`, dan mengakhirinya dengan `UPDATE SET qty = qty - X`.
- [ ] **Impact Warning:** Jika 2 tombol ditekan di milidetik yang sama, keduanya akan membaca saldo lama dan sukses melakukan pemotongan ganda (Uji *Negative Asset* jebol via *backdoor*).
- [ ] **Solusi Wajib:** Logika pemotongan harus dilakukan sepenuhnya di tingkat *Database* dalam satu nafas: `UPDATE items SET qty = qty - X WHERE id=? AND qty >= X`.

## 13. Uji "Zombie Entity Transact" (Transaksi pada Objek Mati)
Kesalahan logika di mana transaksi dibolehkan menempel pada Data Master yang sudah dihapus (*Soft Delete* / `is_active=0`).
- [ ] **Referential Integrity Check:** Buka pembuatan transaksi (misal: Slip Gaji, PO). Apakah API *Backend* melakukan validasi eksplisit `SELECT is_active FROM master_table` sebelum melegalkan referensi `kode`?
- [ ] **Impact Warning:** Karyawan terpecat bisa menerima gaji. SQLite *Foreign Key* hanya mencegat ID yang tidak ada, namun tidak peduli pada flag `is_active=0`.
- [ ] **Solusi Wajib:** Suntikkan pengecekan `is_active=1` untuk seluruh target `Foreign Key` sebelum *INSERT* transaksi.

## 14. Uji "Partial Commit Ledger" (Gagal Jantung Transaksi)
Kondisi di mana modul yang menyentuh banyak tabel tidak menggunakan *strict transaction block*, sehingga data tertinggal setengah matang jika terjadi *error*.
- [ ] **Transactional Check:** Apakah repositori memiliki urutan `BEGIN TRANSACTION`, diikuti rentetan *INSERT* (Header, Line, Journal), dan diakhiri `COMMIT` dengan *exception* yang melakukan `ROLLBACK`?
- [ ] **Impact Warning:** Jika *INSERT* *Line* gagal (misalnya karena limit constraint), tapi *Header* sudah tersimpan duluan, Kas/Bank akan rusak dan Jurnal menjadi tidak seimbang.
- [ ] **Solusi Wajib:** Bungkus seluruh kueri manipulatif lintas tabel dengan `try...except` dan `rollback()` eksplisit.

## 15. Uji "Memory Bomb Data Fetch" (Bunuh Diri Skalabilitas)
Fungsi penarikan data transaksi dilakukan secara brutal tanpa *Pagination* atau *Filter* waktu, yang berpotensi membunuh memori Python/React.
- [ ] **Query Load Check:** Buka `get_all()` di Repositori Transaksional (Jurnal, Penjualan). Apakah kueri mengandung `LIMIT` atau rentang `WHERE tanggal >=`?
- [ ] **Impact Warning:** Menarik 50.000 baris sekaligus ke dalam `fetchone/fetchall` akan membuat *Backend* mengalami *Out-Of-Memory* (OOM) dan *Browser* macet total.
- [ ] **Solusi Wajib:** Wajibkan *Pagination* di API atau batasi pengambilan otomatis hanya ke 30 hari terakhir.

## 16. Uji "Stale Seed Manifest" (Ketertinggalan Versi Injeksi)
*(HANYA DIKERJAKAN JIKA tugas melibatkan peningkatan/perubahan versi fisik DBV atau `runner.py`. Abaikan uji ini jika hanya perbaikan UI/UX atau logika rutin agar AI tidak membuang waktu mengeceknya secara membabi buta).*
- [ ] **Config Check:** Jika `DBV` di `core/version.py` atau struktur `migrations/runner.py` ditingkatkan, apakah `config/seed_schema_version.json` dan `config/seed_manifest.json` juga sudah di-update angkanya?
- [ ] **Impact Warning:** Jika *seed* tertinggal, *database* yang baru lahir akan mendapat cap versi fisik yang kedaluwarsa, menyebabkan *Transfer Engine* tertipu dan sistem menolak siklus sinkronisasi.
- [ ] **Solusi Wajib:** Wajib sinkronkan angka versi di seluruh JSON *seed config* setiap kali terjadi mutasi angka *DBV*.

## 17. Uji "Payload Mapping Asymmetry" (Kunci Hilang di Fungsi Kembar)
Fungsi `POST` (Create) dan `PUT` (Update) seringkali memanggil repositori bantuan yang sama (contoh: `create_line()`), tetapi dibangun secara terpisah oleh agen AI.
- [ ] **Dictionary Key Check:** Apakah *dictionary/payload* (misal `comps`) yang dibentuk di fungsi `post_` memiliki struktur kunci yang sama persis 100% dengan fungsi `put_`?
- [ ] **Impact Warning:** Jika ada variabel pelengkap (contoh: `default_wage`) yang ditulis di `put_` tapi terlewat di `post_`, sistem akan meledak menjadi `KeyError` (HTTP 500) saat *user* menekan *Save as Draft* pertama kali.
- [ ] **Solusi Wajib:** Ekstrak pembentukan *dictionary* ke fungsi *helper* tunggal, atau pastikan dengan presisi bahwa pembentukan data di baris POST identik dengan baris PUT.

## 18. Uji "Strict Equality Type Bypass" (Bypass Validasi Tipe Data JS)
Sistem *Zero-Trust Validation* di backend seringkali memblokir penyimpanan (HTTP 400) karena kesalahan *Type Coercion* di perhitungan sisi *Frontend* (JavaScript).
- [ ] **Frontend Check (`===`):** Cari evaluasi *flag* seperti `if (npwp_ada === 1)` atau `if (ikut_bpjs === 0)`.
- [ ] **Impact Warning:** API atau mutasi form dapat mendistorsi variabel menjadi *string* (`"1"` atau `"0"`). Di JavaScript, `"1" === 1` adalah **FALSE**. Akibatnya, logika vital seperti penambahan penalti pajak PPh21 20% terlewati tanpa *error*, namun ditolak keras oleh *Backend* yang menghitung dengan benar.
- [ ] **Solusi Wajib:** Wajib membungkus variabel referensial dengan `Number()` sebelum membandingkan secara *strict*, misal: `if (Number(npwp_ada) === 1)`.

## 19. Uji "MTD Tax True-Up Leakage" (Kebocoran Pajak Lintas Dokumen)
Khusus untuk modul Payroll/Gaji. Regulasi pajak PPh21 dan BPJS dihitung kumulatif secara MTD (Month-To-Date) terhadap semua penghasilan di bulan yang sama untuk satu NIK, terlepas dari jenis slip gajinya.
- [ ] **Cross-Module Check:** Apakah kalkulator pajak mengambil riwayat YTD (Year-To-Date / Month-To-Date) dari tabel slip gaji *lain* (misal: mengambil data `gaji_mingguan_lines` di dalam modul `gaji_service`)?
- [ ] **Settings Injection:** Apakah variabel dasar pengenaan BPJS (`base_bpjs`) dibaca dari `get_setting()` secara dinamis, atau di-hardcode? (Hardcoding akan membuat perhitungan slip A dan slip B berbeda standar).
- [ ] **Solusi Wajib:** Semua potongan pajak harus tersentralisasi. `ytd_bruto_bpjs` dan `ytd_bruto_pph` wajib ditarik dari gabungan tabel historis bulan tersebut, bukan hanya tabel dokumen itu sendiri.

## 20. Uji "Phantom Enum & Config-DDL Mismatch" (Referensi Hantu ke Entitas Tidak Ada)
Kode sumber yang mereferensikan member Enum atau nama kolom yang **tidak pernah ada** pada definisi aktual (baik di `core/enums.py` maupun DDL `runner.py`). Error ini bersifat *latent* — tidak terdeteksi oleh IDE karena Python Enum adalah dynamic attribute, dan hanya meledak saat jalur kode tersebut benar-benar dieksekusi di produksi.
- [ ] **Enum Phantom Check:** Grep seluruh pemanggilan `SystemModule.XXXX` di codebase (`routes/`, `payroll/`, `core/`). Cross-check setiap member yang digunakan terhadap definisi aktual di `core/enums.py`. Jika ada member yang tidak terdaftar (contoh nyata: `SystemModule.FIXED_ASSETS`, `SystemModule.SALES_INVOICE`), itu adalah **crash produksi tertunda** (`AttributeError`).
- [ ] **Config-DDL Column Mismatch:** Periksa seluruh entri di `config/numbering_defaults.json`. Pastikan setiap `column_name` benar-benar eksis sebagai kolom fisik pada `table_name` yang ditunjuk di DDL `runner.py`. Ketidaksesuaian (contoh nyata: `sales_invoice` → `column_name: "no_invoice"` tapi tabel `sales_invoices` PK-nya `kode`) menyebabkan `sqlite3.OperationalError: no such column` saat auto-numbering pertama kali dipanggil.
- [ ] **Impact Warning:** Kedua pola ini **lolos dari seluruh pengujian unit yang tidak menguji jalur auto-generate** — hanya meledak saat user pertama kali membuat dokumen baru tanpa mengisi nomor manual.
- [ ] **Solusi Wajib:** (a) Sweep `SystemModule.*` → validasi terhadap `core/enums.py`. (b) Sweep `numbering_defaults.json` → validasi setiap `column_name` terhadap DDL fisik `runner.py`. (c) Buat tes otomatis yang menguji alur auto-numbering (`no_invoice=""` atau `kode="[AUTO]"`) untuk setiap entity yang terdaftar di `numbering_rules`.

## 21. Uji "Hanging Settlement Liability" (Anomali Void Dokumen Induk Tanpa Cek Pelunasan)
Sering terjadi pada Modul Finansial Umum (Invoice Penjualan, Faktur Pembelian, Kasbon, dan Pengeluaran Kas). Dokumen induk dibatalkan (*Void*), namun transaksi pelunasan/pembayaran yang sudah terjadi tidak ikut dicegah atau dibatalkan.
- [ ] **Settlement Integrity Check:** Apakah fungsi `void()` di *Service/Repository* memeriksa adakah dokumen turunan (misal `payment_in`, `payment_out`, atau pemotongan kasbon) yang mengikat dokumen induk tersebut?
- [ ] **Impact Warning:** Jika faktur dibatalkan sementara bukti kas keluar/masuk tetap hidup, neraca saldo akan memiliki **Hutang/Piutang Gantung (Orphaned Balance)** dan pengeluaran kas melayang tanpa dasar tagihan.
- [ ] **Solusi Wajib:** Pasang penghalang eksplisit sebelum eksekusi void: `if settlement_count > 0: raise HTTPException(400, "Dokumen tidak dapat divoid karena sudah memiliki transaksi pembayaran/pelunasan aktif. Void pembayaran terkait terlebih dahulu.")`

## 22. Uji "Double-Submit Concurrency" (Duplikasi Transaksi Akibat Network Lag / Double Click)
Sering terjadi pada seluruh tombol Submit/Posting di UI ketika koneksi jaringan lambat sehingga pengguna menekan tombol berkali-kali.
- [ ] **Frontend Lock Check:** Apakah tombol Submit mengunci state secara reaktif (`disabled={saving}` dan `loading={saving}`) tepat pada milidetik pertama *event* klik terjadi?
- [ ] **Backend Idempotency Check:** Apakah tabel transaksi memiliki constraint `UNIQUE(no_dokumen)` atau pengecekan *idempotency token* di dalam blok transaksi SQLite?
- [ ] **Impact Warning:** Jika kedua proteksi ini absen, dua *request* HTTP identik dapat masuk bersamaan dan menghasilkan 2 dokumen dengan nomor/nominal yang sama serta mutasi kas/beban ganda.
- [ ] **Solusi Wajib:** UI wajib me-nonaktifkan tombol seketika saat submit, dan Backend wajib menolak *request* duplikat dengan `409 Conflict` / `sqlite3.IntegrityError`.

## 23. Uji "Historical Reference Blindspot" (Wipe Siluman akibat Pagination / Arsip Master)
Sering terjadi pada modul form Edit yang memakai Dropdown/SearchableSelect (Partner, COA, Gudang, Karyawan) dengan batasan kuota *fetch* (`LIMIT 50` atau hanya `status='AKTIF'`).
- [ ] **Dropdown Hydration Check:** Saat membuka dokumen bersejarah di mode Edit, apakah Frontend memeriksa apakah `selected.kode` ada di dalam array *dropdown* yang dimuat?
- [ ] **Impact Warning:** Jika referensi lama (contoh: Vendor yang sudah dinonaktifkan 6 bulan lalu) tidak ada di array *dropdown*, komponen Select mereset nilainya menjadi `undefined`/`""`. Saat user menyimpan pengeditan kecil (misal ubah keterangan), **referensi Vendor bersejarah terhapus permanen menjadi string kosong!**
- [ ] **Solusi Wajib:** Jika `selected.kode` tidak ada dalam daftar aktif *dropdown*, Frontend **WAJIB** melakukan fetch individual (`getById(selected.kode)`) dan menyuntikkannya ke opsi *dropdown* agar referensi sejarah tidak pernah ter-reset siluman.

## 24. Uji "Empty String Foreign Key Crash" (`""` vs SQL `NULL`)
Sering terjadi pada komponen formulir React V2 (`<SearchableSelect>`, input opsional `cost_center`, `no_ref_eksternal`, `bank_account_kode`) yang mengirimkan *string kosong* (`""`) alih-alih `null`/`None` ke API Backend.
- [ ] **Pydantic Model Check:** Apakah model input memiliki `@field_validator` atau pembersih otomatis yang mengonversi `val == ""` menjadi `None`?
- [ ] **Impact Warning:** SQLite menganggap `""` sebagai nilai nyata (bukan `NULL`). Jika kolom tersebut memiliki constraint `REFERENCES parent_table(kode)`, SQLite akan melempar `500 Foreign Key Violation` karena mencari entitas dengan kode string kosong `""`.
- [ ] **Solusi Wajib:** Wajib pasang validator di Pydantic atau sanitasi di Service layer: `if not val: val = None` sebelum dieksekusi ke database.

## 25. Uji "Cross-Module Zombie Sentinel Coverage" (Kebocoran Pintu Masuk Transaksi)
Fungsi pencegat entitas mati (`_check_zombie_entities` / `is_active=0`) seringkali hanya disuntikkan pada formulir faktur utama, namun bocor pada jalur masuk sekunder (Kas Masuk/Keluar, Jurnal Penyesuaian, Impor Mutasi Bank, atau Mutasi Inventori).
- [ ] **Entry-Point Sweep Check:** Periksa seluruh endpoint mutasi finansial & stok: [transactions_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py), [inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py), [import_routes.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/import_routes.py), dan [purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py).
- [ ] **Impact Warning:** User yang diblokir membuat Faktur Pembelian untuk Vendor nonaktif masih bisa menyelundupkan transaksi via Kas Keluar Langsung atau Impor Mutasi Bank.
- [ ] **Solusi Wajib:** Pastikan sentinel `is_active` dievaluasi di level terpusat (`core/journal_service.py` atau middleware transaksi), bukan hanya di satu file router.

## 26. Uji "Outer-Join Preservation on Hybrid Components" (Hilangnya Baris Non-Fisik/Jasa)
Pada modul yang mengolah komponen campuran (seperti RAB, AHS, atau Pembelian Hybrid Barang & Jasa), query kalkulasi rentan melenyapkan komponen non-fisik jika salah menggunakan klausa relasi database.
- [ ] **SQL Query Check:** Periksa query kalkulasi di Repositori (misal [rab/repositories.py](file:///c:/Users/athia/Documents/00CEPLOK%201/rab/repositories.py)). Apakah menggunakan `INNER JOIN` ke tabel master barang fisik (`inv_items`)?
- [ ] **Impact Warning:** Penggunaan `INNER JOIN` akan membuang seluruh baris komponen upah, sewa alat, dan jasa subkontraktor yang tidak memiliki `inv_item_kode`, sehingga total estimasi biaya menjadi terpotong tanpa ada error.
- [ ] **Solusi Wajib:** Selalu gunakan `LEFT JOIN` untuk tabel master pendukung dan pastikan penanganan nilai `NULL` tidak merusak fungsi agregasi `SUM()`.

## 27. Uji "Split Timezone Anomaly" (Zona Waktu Terbelah Antara DB dan API)
Sering terjadi ketika struktur DDL database mencatat waktu secara native (misal: `DEFAULT CURRENT_TIMESTAMP` yang berbasis UTC), namun kode Python API menyuntikkan waktu lokal server (misal: `datetime.now()`).
- [ ] **Python Datetime Check:** Grep kode sumber Python. Apakah terdapat penggunaan `datetime.now()` secara langsung di dalam *service* atau *router* untuk mengisi kolom `created_at` atau `updated_at`?
- [ ] **Impact Warning:** Jika DDL menggunakan UTC sedangkan API menggunakan Lokal (misal WIB UTC+7), kronologi audit trail akan hancur total. Sebuah *invoice* yang divoid 5 detik setelah dibuat akan tercatat divoid 7 jam di masa depan.
- [ ] **Solusi Wajib:** Standar arsitektur ERP internasional adalah "Store in UTC, Display in Local". DDL `runner.py` wajib mempertahankan `CURRENT_TIMESTAMP` (standar ANSI SQL global). Di sisi Python API, **dilarang keras** memanggil `datetime.now()`. Wajib memanggil fungsi tersentralisasi (contoh: `core.time_helper.get_utc_now_str()`) untuk konsistensi seluruh aplikasi.

## 28. Uji "UI/API Void Trigger & Residual Blindspot" (Audit Mandatori Tombol 'Void' & Anomali Pembatalan Setengah Jalan)
**Prinsip Mutlak:** Jika ditemukan tombol "Void" atau aksi pembatalan transaksi pada antarmuka (UI) maupun endpoint API (`DELETE` / `POST /void`), audit mandatori Void **WAJIB DIJALANKAN**. Keberadaan tombol Void adalah pintu masuk utama anomali residual data (*ghost residuals*) yang merusak neraca saldo dan buku besar tanpa memunculkan error di layar.

- [ ] **1. Downstream Cascading Void Check (Pemberantasan Beban / Jurnal Hantu):**
  - Apakah pembatalan dokumen induk (contoh: pencairan kas kecil, faktur pembelian, uang muka) otomatis membatalkan seluruh dokumen anak (pertanggungjawaban/nota/pelunasan) beserta jurnal GL-nya?
  - **Kasus Nyata (Anti-Pattern):** Jurnal pencairan kas kecil dibatalkan, tetapi jurnal pertanggungjawaban `PTJRMB` dibiarkan aktif di GL. Dampaknya: Saldo bank netral, tetapi Neraca Saldo (Trial Balance) mencatat Beban Hantu Rp 1.700.000 tanpa uang keluar!
  - **Solusi Wajib:** Terapkan `cascade_void` otomatis yang membalik seluruh jurnal turunan via `REV-` dan men-set status dokumen anak menjadi `is_void = 1, status = 'VOID'`.

- [ ] **2. Subledger Lines & Aggregate Query Cleanliness (Pembersihan Baris Rincian):**
  - Saat dokumen di-void, apakah baris rincian di tabel anak (contoh: `petty_cash_lines`, `purchase_invoice_lines`, `inv_movements`) dihapus atau dianulir?
  - Apakah fungsi kalkulasi ringkasan (`summary`, `floating balance`, `total_terpakai`) memiliki filter eksplisit `WHERE p.is_void = 0`?
  - **Impact Warning:** Jika baris rincian dibiarkan hidup atau query summary lupa memeriksa `is_void = 0`, dashboard dan buku pembantu akan terus menghitung nominal transaksi yang sudah dibatalkan sebagai saldo aktif pemegang.

- [ ] **3. Asymmetry of Reversibility (Status Deadlock di Antarmuka):**
  - Periksa seluruh tabel data di UI (`KasKecilPage`, `KasKeluarPage`, `InvoicesPage`, dll.). Apakah tombol "Void" hanya muncul pada status awal (misal hanya `OUTSTANDING`) dan menghilang saat dokumen berstatus `PARTIAL` atau `LUNAS`?
  - **Impact Warning:** Jika pengguna salah input tanggal atau rincian pada dokumen yang sudah terlanjur berelasi, hilangnya tombol Void atau blokir kaku di backend (`status not in ('OUTSTANDING')`) memaksa pengguna menemui jalan buntu (*deadlock*).
  - **Solusi Wajib:** UI harus menyediakan tombol Void untuk seluruh status yang sah (`OUTSTANDING`, `PARTIAL`, `LUNAS`) dengan dialog konfirmasi berantai (*Cascading Confirmation Barrier*), dan status baris yang dibatalkan wajib menampilkan badge visual yang tegas (`BATAL / VOID`).

- [ ] **4. Unreleased Resource Claims (Pelepasan Kunci Eksternal/Sub-Sistem):**
  - Apakah dokumen yang di-void sebelumnya mengklaim mutasi bank (`ref_bank_index` / status `POSTED` di `bank_statements`), kasbon (`ref_kasbon_kode`), alokasi stok lot (`inv_lots`), atau komponen RAB (`rab_komponen`)?
  - **Solusi Wajib:** Logika pembatalan wajib memanggil `unclaim_bank_statement` dan melepaskan seluruh kunci alokasi agar rekening bank atau kasbon dapat digunakan kembali tanpa terkunci permanen.

- [ ] **5. General Ledger Bypass Disconnect (Sinkronisasi Void Buku Besar vs Subledger):**
  - Periksa endpoint pembatalan transaksi di Buku Besar / Jurnal Umum (`routes/transactions_api.py:del_transaction`). Apakah saat jurnal dengan `source_type != ''` dibatalkan dari Buku Besar, backend otomatis memicu pembatalan berantai ke dokumen subledger asalnya (`source_kode`)?
  - **Impact Warning:** Jika Buku Besar di-void tetapi Subledger tidak di-void (atau sebaliknya), terjadi desinkronisasi fatal antara laporan keuangan formal dan pencatatan operasional harian.

- [ ] **6. Withholding & Tax Ledger Cleanliness (Netralisasi Subledger Pajak saat Void):**
  - Apakah pembatalan dokumen transaksi ber-pajak (contoh: Faktur Pembelian `PUR-02` atau Penjualan `SAL-01` dengan PPN/PPh) otomatis membersihkan catatan di `tax_ledger_entries`?
  - **Kasus Nyata (Anti-Pattern):** Faktur pembelian ber-PPN Rp 1.100.000 dan PPh 23 Rp 200.000 di-void. Jurnal umum berhasil dibalik via `void_journal`, tetapi baris di tabel `tax_ledger_entries` dibiarkan hidup. Dampaknya: Laporan SPT masa, rekapitulasi withholding tax (e-Bupot), dan tax ledger mencatat pajak hantu (*ghost tax*) dari dokumen yang sebenarnya sudah dibatalkan di GL!
  - **Solusi Wajib:** Di dalam fungsi void transaksi, eksekusi pembersihan catatan pajak sebelum commit: `DELETE FROM tax_ledger_entries WHERE no_dokumen = ?`.

## 29. Uji "Bank Statement Claim Asymmetry & Swallowed Balance" (Audit Presisi Moneter & Siklus Mutasi Bank Lintas Modul)
**Prinsip Mutlak:** Setiap kali sebuah transaksi bisnis (Pembelian, Kas Kecil, Kasbon, Payroll, Penjualan, dll.) menautkan, mencocokkan, atau mengklaim baris rekening koran/mutasi bank (`bank_statements` via `ref_bank_index` atau matching), audit integritas kas/bank **WAJIB DIJALANKAN LINTAS SIKLUS (Simpan $\leftrightarrow$ Batal)**.

- [ ] **1. Validasi Presisi Moneter (Anti-Swallowed Balance):**
  - Apakah backend memvalidasi secara ketat bahwa nominal total transaksi **PERSIS SAMA DENGAN NOMINAL MUTASI BANK** (`int(b.nominal_sen) == int(bs.nominal)`)?
  - **Impact Warning:** Jika backend mengklaim mutasi bank tanpa memeriksa nominal, transaksi senilai Rp 1.000.000 dapat mengklaim mutasi Rp 5.000.000. Mutasi langsung berubah `POSTED`, dan sisa saldo Rp 4.000.000 tertelan tanpa jejak pembukuan (*swallowed balance*).
  - **Solusi Wajib:** Wajib tolak dengan `400 Bad Request` jika ada perbedaan 1 sen pun: `if total != int(bs['nominal']): raise HTTPException(400, "Nominal transaksi tidak sama dengan mutasi bank")`.

- [ ] **2. Validasi Arah & Status Mutasi (Direction & Stage Guard):**
  - Apakah query verifikasi memastikan mutasi berada pada status `STAGING`, belum memiliki pemilik (`ref_module = '' AND ref_kode = ''`), dan arahnya tepat (`arah = 'DB'` untuk pengeluaran belanja/kas keluar; `arah = 'CR'` untuk penerimaan piutang/penjualan)?
  - **Impact Warning:** Jika filter arah absen, staf pembelian dapat mencaplok uang masuk dari transfer klien (*client DP*), mengacaukan neraca piutang dan kas sekaligus.

- [ ] **3. Urutan Eksekusi Void Kritis (Order-of-Operations Guard):**
  - Saat transaksi yang mengklaim bank dibatalkan (VOID), apakah fungsi `unclaim_bank_statement` dipanggil **SEBELUM `void_journal`**?
  - **Impact Warning (Self-Blocking Deadlock):** Bank Reconciliation Guard pada GL (`core/journal_service.py`) akan memeriksa apakah ada mutasi bank berstatus `POSTED` yang terikat ke nomor dokumen tersebut. Jika `void_journal` dipanggil terlebih dahulu sebelum mutasi di-unclaim, sistem akan memblokir dirinya sendiri dan membatalkan proses void.
  - **Solusi Wajib:** Urutan eksekusi mutlak: (a) Lepas klaim bank via `unclaim_bank_statement` $\rightarrow$ (b) Void jurnal via `void_journal` $\rightarrow$ (c) Update status dokumen transaksi menjadi `VOID`.

- [ ] **4. Anti-Deadlock Void Path (Bebas Rute Zombie):**
  - Apakah fungsi pembatalan membebaskan mutasi bank secara mandiri, bukan melempar pesan error yang menuntut pengguna memanggil rute yang sudah tidak ada (seperti `/recall` yang sudah dipensiunkan/HTTP 410)?
  - **Solusi Wajib:** Jalur pembatalan harus mandiri (*self-reversing*) dalam satu transaksi atomik SQLite.

- [ ] **5. Kepatuhan Single Gatekeeper (`core/audit_links.py`):**
  - Apakah modul pemanggil memanfaatkan fungsi terpusat `verify_and_claim_bank_statement` dan `unclaim_bank_statement_by_ref` alih-alih merakit query join `bank_statements` + `bank_accounts` secara ad-hoc?

## 30. Uji "Unique Index Re-Adjustment Collision" (Cacat Tabrakan Indeks Unik saat Siklus Batal-Lalu-Ulang)
- **Akar Masalah Fisik:**
  Di DDL `migrations/runner.py:98-100`, terpasang constraint:
  ```sql
  CREATE UNIQUE INDEX IF NOT EXISTS idx_jh_source
      ON journal_header(source_type, source_kode)
      WHERE source_type != '' AND source_kode != '';
  ```
  Indeks unik ini **TIDAK memiliki predikat `AND is_void = 0`**.
- **Skenario Ledakan di Produksi:**
  1. Pengguna melakukan penyesuaian langsung (*Quick Adjustment*) atas baris mutasi bank `BS-2610-001` ke akun beban operasional (`source_type='bank_statements', source_kode='BS-2610-001'`). Terbit jurnal `JU-2610-001`.
  2. Pengguna menyadari salah memilih akun beban, lalu menekan tombol **"Batalkan Match / Unmatch"**.
  3. Sistem mem-void `JU-2610-001` (`is_void = 1`), namun `source_kode` pada `journal_header` tetap dibiarkan `'BS-2610-001'`.
  4. Pengguna mencoba menekan tombol *Quick Adjustment* lagi untuk mengoreksi ke akun yang benar.
  5. **BOOM!** Sistem meledak dengan `sqlite3.IntegrityError: UNIQUE constraint failed: journal_header.source_type, journal_header.source_kode` (HTTP 500). Mutasi bank tersebut menjadi "terkutuk" (*cursed item*) dan tidak pernah bisa diproses lagi seumur hidup database berjalan!
- **Checklist Audit Mandatori:**
  - [ ] **DDL Index Check:** Cek apakah tabel transaksi memiliki indeks unik berpasangan (`source_type`, `source_kode`) atau `no_ref_eksternal`.
  - [ ] **Void Handler Check:** Buka fungsi pembatalan/unmatch (seperti `execute_unmatch` di `core/reconciliation_service.py` atau `void_journal`). Apakah saat `is_void = 1` diset, referensi unik dinetralkan?
- **Resep Solusi Presisi (Wajib diterapkan pada Handler Void):**
  Sebelum atau saat men-set `is_void = 1`, netralkan kolom unik sumber agar tidak memblokir penyesuaian ulang:
  ```python
  # Resep: Anulir indeks unik pada jurnal yang dibatalkan
  c.execute(
      "UPDATE journal_header "
      "SET is_void=1, void_at=?, void_by=?, void_reason=?, "
      "    source_kode = source_kode || ':VOID:' || kode "
      "WHERE kode = ?",
      (now, user, reason, target_journal_kode)
  )
  ```
  Dengan menambahkan `:VOID:[kode]`, riwayat jejak audit tetap utuh di database, namun constraint unik `idx_jh_source` tidak akan pernah bertabrakan saat transaksi baru dibuat untuk `source_kode` asli yang sama.

## 31. Uji "Period Lock Hostage on Unposted Drafts" (Penyanderaan Dokumen DRAFT oleh Kunci Periode)
- **Akar Masalah Fisik:**
  Fungsi gerbang tutup buku `check_period_lock(c, tanggal)` dipanggil secara buta (*blind gatekeeper*) di baris pertama fungsi hapus/batal tanpa memeriksa status dokumen.
  Contoh di kode lama `routes/purchase_api.py:842` dan `routes/sales_api.py:705`:
  ```python
  # KODE SALAH (Menyandera Draft):
  check_period_lock(c, inv['tanggal'])  # Dieksekusi untuk semua status!
  if inv['status'] == 'DRAFT':
      # Hapus draft
  ```
- **Skenario Ledakan di Produksi:**
  1. Staf administrasi membuat Draf Faktur Penjualan atau Pembelian pada tanggal 28 September (`status='DRAFT'`). Dokumen ini murni coretan: belum ada jurnal di GL, belum memotong kas/bank, belum menggerakkan stok gudang.
  2. Tanggal 1 Oktober, Akuntan menutup buku bulan September (*Period Closing*).
  3. Tanggal 2 Oktober, staf admin ingin membatalkan atau menghapus draf 28 September tersebut karena transaksi dibatalkan oleh pihak lawan.
  4. **BOOM!** Sistem melempar `HTTP 400: Periode transaksi telah ditutup`.
  5. Pengguna tersandera (*hostage deadlock*). Draf sampah tidak bisa dihapus selamanya kecuali akuntan membuka kembali (*reopen*) tutup buku seluruh perusahaan!
- **Checklist Audit Mandatori:**
  - [ ] **Status Guard Exemption:** Buka seluruh endpoint `DELETE` atau `POST /void` di `routes/purchase_api.py`, `routes/sales_api.py`, `payroll/`, `rab/`.
  - [ ] Apakah pemanggilan `check_period_lock` memiliki pengecualian eksplisit untuk status non-GL (`DRAFT`)?
- **Resep Solusi Presisi:**
  ```python
  # Resep Benar: Bebaskan draf dari jeratan kunci periode
  if inv['status'] != TransactionStatus.DRAFT.value:
      check_period_lock(c, inv['tanggal'])
  ```
  Hukum Akuntansi: Kunci periode murni menjaga integritas Laporan Keuangan (GL, Trial Balance, Neraca). Entitas non-GL berhak dibersihkan tanpa mengganggu pembukuan resmi.

## 32. Uji "Subledger Status Leakage" (Penyusupan Dokumen VOID ke Tampilan Rincian & Riwayat Pembayaran)
- **Akar Masalah Fisik:**
  Query pembaca relasi anak (*child relations*) di modal rincian atau fungsi detail hanya memfilter ID induk tanpa mengecualikan status dokumen anak yang sudah dibatalkan.
  Contoh di kode lama `routes/purchase_api.py:381` dan `routes/sales_api.py:329`:
  ```sql
  -- QUERY SALAH (Data VOID Bocor):
  SELECT p.* FROM payment_in_header p
  JOIN payment_in_lines pl ON pl.payment_kode = p.kode
  WHERE pl.invoice_kode = ?
  ```
- **Skenario Kekacauan di Produksi:**
  1. Faktur Penjualan Rp 10.000.000 dibayar Rp 10.000.000 via cek giro. Status faktur menjadi `LUNAS`.
  2. Giro ditolak/batal, kasir membatalkan (*Void*) pembayaran tersebut. Status pembayaran menjadi `status='VOID'`. Status faktur kembali menjadi `POSTED` (sisa tagihan Rp 10.000.000).
  3. Ketika manajer membuka tombol "Lihat Rincian Faktur" di UI, di tabel bawah "Riwayat Pembayaran" baris pembayaran Rp 10.000.000 tadi tetap muncul mentereng!
  4. Pengguna bingung dan staf penagihan mengira klien sudah bayar, padahal transaksi kasnya sudah batal di GL.
- **Checklist Audit Mandatori:**
  - [ ] **Modal Detail Query Check:** Periksa seluruh sub-query `payments`, `allocations`, `deductions`, `items` di fungsi `get_invoice_detail`, `get_kasbon_detail`, dll.
  - [ ] Apakah kueri mengandung filter `AND p.status <> 'VOID'` dan `AND COALESCE(p.is_void, 0) = 0`?
- **Resep Solusi Presisi:**
  ```python
  # Resep Benar: Filter keras dokumen mati dari riwayat aktif
  payments = row_list(c.execute(
      "SELECT p.kode, p.tanggal, p.nominal_total, p.payment_method_kode, p.status "
      "FROM payment_in_header p "
      "JOIN payment_in_lines pl ON pl.payment_kode = p.kode "
      "WHERE pl.invoice_kode = ? AND p.status <> 'VOID' "
      "ORDER BY p.tanggal ASC",
      (invoice_kode,)
  ).fetchall())
  ```

## 33. Uji "Status Nomenclature Anarchy" (Anarki String Status Transaksi: 'PAID' vs 'LUNAS')
- **Akar Masalah Fisik:**
  Inkonsistensi penulisan status transaksi oleh developer/AI yang menggunakan string liar ad-hoc (contoh: `'PAID'`, `'Draft'`, `'DONE'`) alih-alih mengimpor enum resmi dari `core/enums.py`.
  Contoh di kode lama `routes/purchase_api.py:57`:
  ```python
  # SALAH: String liar bahasa Inggris
  c.execute("INSERT INTO purchase_invoices (...) VALUES(..., 'PAID', ...)")
  ```
- **Skenario Rusaknya Sistem di Produksi:**
  1. Faktur instan dibuat dan di-insert dengan status `'PAID'`.
  2. Di UI React, tab filter berbunyi `tabs = ['DRAFT', 'POSTED', 'PARTIAL', 'LUNAS']`. Faktur dengan status `'PAID'` hilang dari layar kerja (menjadi dokumen siluman / ghost document).
  3. Pada modul Tutup Buku Akhir Tahun (*Annual Closing*), query memverifikasi: `SELECT COUNT(*) FROM purchase_invoices WHERE status NOT IN ('DRAFT', 'LUNAS', 'VOID')`. Sistem menemukan status `'PAID'`, menganggap transaksi belum selesai, dan memblokir tutup buku tahunan tanpa alasan yang jelas bagi pengguna!
- **Checklist Audit Mandatori:**
  - [ ] **Grep Status Liar:** Grep seluruh codebase Python untuk kata `'PAID'`, `'PENDING'`, `'DONE'` pada kolom `status`.
  - [ ] **Enum Import Check:** Pastikan file router mengimpor `from core.enums import TransactionStatus`.
- **Resep Solusi Presisi:**
  ```python
  # Resep Benar: Gunakan Enum Resmi Terpusat
  from core.enums import TransactionStatus

  # Selalu panggil .value resmi:
  status_resmi = TransactionStatus.LUNAS.value   # Bernilai 'LUNAS'
  status_draft = TransactionStatus.DRAFT.value   # Bernilai 'DRAFT'
  status_batal = TransactionStatus.VOID.value    # Bernilai 'VOID'
  ```

## 34. Uji "Fungible Floating Balance Deadlock" (Kekakuan Lot Logistik pada Saldo Finansial)
- **Akar Masalah Fisik:**
  Menerapkan paradigma inventori fisik (Lot FIFO/LIFO) pada saldo moneter (Kasbon, Uang Muka, Kas Kecil), yaitu membatasi pertanggungjawaban hanya boleh memotong maksimal sisa dari **1 nomor dokumen spesifik**.
- **Skenario Deadlock di Produksi:**
  1. Karyawan Budi memegang 2 kasbon: Kasbon-001 (sisa Rp 200.000) dan Kasbon-002 (sisa Rp 800.000). Total saldo piutang di tangan Budi adalah Rp 1.000.000.
  2. Budi menyerahkan nota belanja material proyek senilai Rp 500.000.
  3. Kasir memilih Kasbon-001 di form. Sistem menolak dengan `HTTP 400: Pengeluaran Rp 500.000 melebihi sisa kasbon Rp 200.000`.
  4. Kasir memilih Kasbon-002. Sistem menolak sisa nota, sehingga kasir terpaksa memecah 1 kuitansi belanja toko menjadi 2 kuitansi palsu (Rp 200.000 dan Rp 300.000) demi menyenangkan validasi kaku komputer!
- **Checklist Audit Mandatori:**
  - [ ] **Single-Doc Hard Limit Check:** Cari validasi seperti `if nominal_pakai > kasbon['sisa']: raise HTTPException(400, "Melebihi sisa kasbon")`.
  - [ ] **Auto-Drain Availability:** Apakah modul memiliki logika *Spill-Over* otomatis untuk menyerap beban melintasi seluruh dokumen `OUTSTANDING` atau `PARTIAL` milik personil tersebut?
- **Resep Solusi Presisi (Auto-Drain Algorithm):**
  ```python
  # Resep Benar: Auto-Drain (Spill-Over) Berantai
  remaining_expense = total_nota_sen
  open_kasbons = c.execute(
      "SELECT kode, sisa_sen FROM employee_kasbons "
      "WHERE employee_kode = ? AND status IN ('OUTSTANDING', 'PARTIAL') "
      "ORDER BY tanggal ASC, id ASC",
      (employee_kode,)
  ).fetchall()

  for kb in open_kasbons:
      if remaining_expense <= 0:
          break
      drain_amount = min(remaining_expense, kb['sisa_sen'])
      new_sisa = kb['sisa_sen'] - drain_amount
      new_status = 'LUNAS' if new_sisa == 0 else 'PARTIAL'
      c.execute(
          "UPDATE employee_kasbons SET sisa_sen=?, status=? WHERE kode=?",
          (new_sisa, new_status, kb['kode'])
      )
      remaining_expense -= drain_amount

  if remaining_expense > 0:
      raise HTTPException(400, f"Total pengeluaran melebihi seluruh saldo kasbon karyawan (kurang Rp {remaining_expense/100:,.2f})")
  ```

## 35. Uji "Two-Way Bank Reconciliation Timing Inversion" (Pembalikan Tanda & Sisi Rekonsiliasi Bank)
- **Akar Masalah Fisik:**
  Perbedaan sudut pandang arah moneter antara bank dan pembukuan internal:
  - **Sisi Bank:** `DB` = Uang Keluar (Beban Bank / Tarikan), `CR` = Uang Masuk (Setoran).
  - **Sisi Buku (GL):** `Debit` = Uang Masuk (Penambahan Kas), `Kredit` = Uang Keluar (Pengurangan Kas).
  Ketika merangkai formula rekonsiliasi 2 kolom (*Two-Way Adjusted Balance*), tanda penambahan dan pengurangan seringkali terbalik atau tertukar sisi.
- **Skenario Kegagalan di Produksi:**
  Pada `core/reconciliation_service.py:895-897`:
  ```python
  adjusted_bank = bank_closing + book_timing_in - book_timing_out
  adjusted_book = book_closing + bank_timing_in - bank_timing_out
  difference = adjusted_bank - adjusted_book
  ```
  1. Perusahaan mencatat setoran dalam perjalanan (*Deposit in Transit*) Rp 10.000.000 (`book_timing_in`). Uang ini sudah ada di buku perusahaan, tetapi belum muncul di rekening koran bank. Untuk menyamakan, sisi bank harus ditambah `+ book_timing_in`.
  2. Perusahaan menerbitkan cek yang belum dicairkan (*Outstanding Check*) Rp 4.000.000 (`book_timing_out`). Sisi bank harus dikurang `- book_timing_out`.
  3. Bank mendebit biaya administrasi Rp 50.000 (`bank_timing_out`). Di sisi buku perusahaan harus dikurang `- bank_timing_out`.
  4. **Celah:** Jika mapper snapshot salah mendefinisikan `tipe_mutasi` (misal mutasi bank `arah='DB'` dipetakan menjadi `IN` alih-alih `OUT`), maka `adjusted_book` akan bertambah Rp 50.000 alih-alih berkurang! Selisih rekonsiliasi yang harusnya 0 justru menjadi Rp 100.000, dan proses Finalize memblokir tutup buku bulanan selamanya.
- **Checklist Audit Mandatori:**
  - [ ] **Direction Mapping Matrix Check:** Periksa fungsi pemetaan baris mutasi ke timing lines:
    - Rekening Koran `DB` $\rightarrow$ Wajib `tipe_mutasi = 'OUT'` (Beban/Pengurangan Buku).
    - Rekening Koran `CR` $\rightarrow$ Wajib `tipe_mutasi = 'IN'` (Pendapatan/Penambahan Buku).
    - Jurnal GL `debit > 0` $\rightarrow$ Wajib `tipe_mutasi = 'IN'` (Setoran dalam Perjalanan).
    - Jurnal GL `credit > 0` $\rightarrow$ Wajib `tipe_mutasi = 'OUT'` (Cek Beredar).
  - [ ] **Zero-Difference Guard Check:** Apakah fungsi `finalize_reconciliation` memeriksa `if difference != 0:` dan menyajikan rincian selisih secara transparan?
- **Resep Solusi Presisi (Snapshot Mapping Matrix Baku):**
  ```python
  # Resep Pemetaan Baku Mutasi Bank (Sisi Buku):
  tipe_mutasi_bank = "OUT" if stmt["arah"] == "DB" else "IN"

  # Resep Pemetaan Baku Jurnal GL (Sisi Bank):
  tipe_mutasi_buku = "IN" if row["debit"] > 0 else "OUT"

  # Formula Baku Rekonsiliasi 2 Kolom (Standar Akuntansi Keuangan):
  # 1. Saldo Bank Disesuaikan:
  #    Saldo Bank Riil + Setoran Dalam Perjalanan (Book IN) - Cek Beredar (Book OUT)
  adjusted_bank = bank_closing + book_timing_in - book_timing_out

  # 2. Saldo Buku Disesuaikan:
  #    Saldo GL Riil + Pendapatan Jasa Giro/Transfer Masuk (Bank IN) - Biaya Admin/Pajak Bank (Bank OUT)
  adjusted_book = book_closing + bank_timing_in - bank_timing_out

  difference = adjusted_bank - adjusted_book
  if difference != 0:
      raise ValueError(f"Rekonsiliasi tidak seimbang: selisih {difference} sen.")
  ```

## 36. Uji "Date-Bound Balance Distortion & Ambient Filter Bleed" (Distorsi Saldo Kumulatif Akibat Kebocoran Filter Tanggal Transaksional)
- **Akar Masalah Fisik:**
  Mencampuradukkan konsep *Mutasi Periode* (aliran debit/kredit dalam jendela waktu $[t_1, t_2]$) dengan *Saldo Berjalan* (akumulasi status hak/kewajiban terbuka *as of now*). Terjadi ketika API atau UI menghitung saldo terbuka (kasbon, uang muka operasional, saldo bank, piutang, hutang) dengan menyematkan filter `WHERE tanggal >= start_date AND tanggal <= end_date` yang dipinjam secara serampangan dari filter tampilan tabel transaksi di latar belakang.
- **Logika Akuntansi & Arsitektur ERP:**
  1. **Pemisahan Konteks (Pengajuan vs Audit):**
     - **Pada Posisi Pengajuan Uang (*Operational Request / Disbursement*):** Angka global kumulatif (*All-Time Unsettled Balance*) jauh lebih penting. Uang muka adalah akun Neraca (Aset Lancar/Piutang), bukan akun Laba Rugi. Hak/kewajiban tidak pernah kedaluwarsa hanya karena pergantian bulan kalender. Seluruh dokumen terbuka (`OUTSTANDING`, `PARTIAL`) wajib dihitung hingga detik ini untuk mengevaluasi eksposur risiko kas secara hati-hati (*Prudence Principle*).
     - **Pada Posisi Audit / Rekonsiliasi (*Subledger Inquiry*):** Filter rentang tanggal $[t_1, t_2]$ sangat wajar dan tepat untuk menguji arus mutasi (Saldo Awal + Masuk - Keluar = Saldo Akhir).
  2. **Larangan Kebocoran Filter (*Ambient Filter Bleed*):**
     Parameter filter tanggal dari tabel luar DILARANG KERAS merembes dan mencemari modal/dialog formulir pencairan uang baru atau validasi batas pertanggungjawaban nota.
- **Skenario Ledakan di Produksi:**
  1. Karyawan Anton menerima uang muka operasional Rp 5.000.000 pada tanggal 25 September (status `OUTSTANDING`).
  2. Tanggal 9 Oktober, admin membuka halaman "Kas Kecil". Filter tanggal tabel di layar secara default membatasi tampilan ke bulan berjalan (`2026-10-01` s/d `2026-10-09`).
  3. Admin mengklik tombol "+ Catat Uang Muka Baru" dan memilih Anton.
  4. Komponen modal membaca state `rows` tabel yang terpotong filter tanggal. Indikator modal menampilkan: `Sisa Uang Dipegang Saat Ini: Rp 0` (karena pencairan 25 September tereliminasi dari query).
  5. Admin tertipu (*misinformation*), mengira Anton bersih dari kewajiban, lalu mencairkan lagi Rp 5.000.000. Anton kini memegang Rp 10.000.000 tanpa batas kontrol.
  6. Saat admin menekan tombol "Semua Periode" di luar modal, angka tiba-tiba melonjak menjadi Rp 10.000.000. Informasi sistem menjadi tidak konsisten dan bergantung pada riwayat navigasi layar (*phantom state*).
- **Checklist Audit Mandatori:**
  - [ ] **Modal State Independence Check:** Apakah indikator saldo pada modal input/dialog transaksi mengambil data dari *ambient table state* yang terfilter, atau dari sumber data independen yang bersifat *up-to-date*?
  - [ ] **API Balance Query Exemption:** Apakah query kalkulasi sisa saldo terbuka (`OUTSTANDING`, `PARTIAL`, `sisa_saldo`, `floating_balance`) dikecualikan dari klausa pemotongan `start_date`?
  - [ ] **Dual-Metric Transparency Check:** Apakah sistem membedakan secara visual dan semantik antara *Mutasi Periode* (pencairan & pengeluaran di rentang tanggal) dengan *Saldo Kumulatif Up-To-Date* (total kas di tangan pemegang per saat ini)?
- **Resep Solusi Presisi:**
  - **Backend Layer:** Pisahkan kalkulasi mutasi periode dari saldo terbuka kumulatif. Endpoint penyedia saldo pemegang (`/summary` atau `/holders-balance`) wajib mengakumulasikan seluruh dokumen `OUTSTANDING` dan `PARTIAL` sepanjang sejarah aktif (`is_void = 0`) tanpa klausa pemotong tanggal awal ketika menghitung sisa saldo terbuka up-to-date.
  - **Frontend Layer:** Modal pencairan uang muka baru dan form pertanggungjawaban WAJIB mengambil data saldo pemegang dari query saldo kumulatif independen (`holderBalancesUpToDate`), bukan meminjam array `rows` yang tunduk pada filter tabel transaksional.

## 37. Uji "Default Column State Trap on Immediate Posting" (Jebakan Status Draf Senyap pada Transaksi Posting Langsung)
- **Akar Masalah Fisik:**
  Modul transaksi yang menganut alur kerja *Immediate Posting* (sekaligus menjurnal ke Buku Besar / GL dan memotong subledger kas/bank pada saat disimpan) tidak menyertakan kolom `status` bernilai `'POSTED'` secara eksplisit pada pernyataan SQL `INSERT INTO [table_header]`. Akibatnya, mesin SQLite secara diam-diam mengisi kolom tersebut dengan nilai bawaan dari DDL skema: `status TEXT DEFAULT 'DRAFT'`.
- **Logika Akuntansi & Arsitektur ERP:**
  1. **Inkonsistensi Status Dokumen vs Buku Besar:**
     Dokumen transaksi tersimpan dengan status `'DRAFT'`, padahal Jurnal Umum telah diposting (`journal_header` aktif dan seimbang) serta saldo subledger (kas/bank/kas kecil) telah berkurang. Dokumen menjadi "zombie draft" yang membingungkan staf keuangan dan auditor.
  2. **Kelumpuhan Siklus Void (Void Barrier Deadlock):**
     Antarmuka pengguna (UI) dan guard backend yang melindungi integritas transaksi umumnya memeriksa `{row.status === 'POSTED'}` untuk menampilkan tombol `[Void]`. Karena statusnya tertinggal sebagai `'DRAFT'`, tombol Void lenyap dari UI dan dokumen tidak dapat dibatalkan jika terjadi kesalahan manusia.
- **Skenario Ledakan di Produksi:**
  1. Kasir membayar faktur pembelian senilai Rp 40.000 via Kas Kecil (`PAYRMB-2610-005`).
  2. Jurnal terbentuk (`Debit Hutang Rp 40.000 / Kredit Kas Kecil Rp 40.000`), subledger kas kecil terpotong, faktur pembelian berubah menjadi `LUNAS`.
  3. Namun `payment_out_header.status` terisi `'DRAFT'` karena query INSERT tidak menyebutkan kolom status.
  4. Di antarmuka, bukti kas keluar bertuliskan badge biru "DRAFT" dan tombol Void hilang permanen. Pengguna mengira pembayaran belum sah.
- **Checklist Audit Mandatori:**
  - [ ] **Explicit Insert Status Check:** Apakah seluruh query `INSERT INTO` untuk dokumen transaksi transaksional (seperti `payment_out_header`, `payment_in_header`, `purchase_invoices`) menyertakan kolom `status` bernilai `'POSTED'` secara eksplisit jika dokumen langsung menjurnal GL?
  - [ ] **DDL vs API State Alignment:** Pastikan tidak ada asumsi bahwa default DDL (`DEFAULT 'DRAFT'`) cocok untuk transaksi yang tidak melalui siklus draf terpisah.
- **Resep Solusi Presisi:**
  - **Backend Layer:** Selalu nyatakan `status = 'POSTED'` secara eksplisit pada query `INSERT` untuk seluruh dokumen pembayaran yang langsung memposting jurnal.
  - **Data Remediasi:** Perbarui dokumen historis yang memiliki `journal_kode` aktif namun statusnya masih `'DRAFT'` menjadi `'POSTED'`.

---
### 🛠️ Cara Menggunakan Template Ini Untuk Menguji Agen AI:
Jika AI mengklaim telah memperbaiki / membuat modul baru, copy template di atas dan berikan prompt: 
> *"Saya tidak percaya begitu saja. Audit ulang pekerjaanmu sendiri menggunakan **Template Audit Sunken Flaws** yang ada di `docs/Template_Audit_Sunken_Flaws.md`. Tunjukkan snippet code untuk membuktikan kamu lulus ke-37 tes di atas!"*

