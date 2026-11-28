# DATABASE DICTIONARY & STANDARD TERMINOLOGY
*(coffee.co GL - RC29-v9 / DBV-87 — Single Foundation)*

Dokumen ini adalah kamus standar (*Data Dictionary*) yang memuat daftar istilah, penamaan kolom, dan aturan tipe data yang **WAJIB** dipatuhi di seluruh modul (API maupun Frontend) untuk mencegah kegagalan *runtime* dan ketidakselarasan dengan *Journal Gateway*.

> **Urutan otoritas DBV-87 (SUMBER KEBENARAN TERTINGGI):** `migrations/runner.py` adalah satu-satunya SUMBER KEBENARAN TERTINGGI dan blueprint fisik mutlak untuk database. Dokumen ini adalah kontrak normatif untuk membaca DDL tersebut; bila keduanya berbeda, `migrations/runner.py` MENANG dan perbedaan itu adalah defect dokumentasi yang wajib diselaraskan, bukan alasan untuk menebak struktur. `dbx/coffee.db` tidak boleh diubah atau dianggap kompatibel hanya berdasarkan angka `schema_version`. Startup DBV-87 memverifikasi angka versi **dan** marker fisik schema; database lama ditolak dengan loud failure. Tidak ada auto-migration atau fallback diam-diam.

> **ATURAN DEKODING DBV (NOMOR EDISI, BUKAN NOMOR LANGKAH):** `DBV` adalah **NOMOR EDISI, bukan nomor langkah**. `migrations/runner.py` membangun SELURUH skema database dari nol dalam **SATU kali eksekusi** pada edisi terbaru (saat ini **DBV-87**). DBV-87 bukan upgrade dari DBV-86; ia blueprint lengkap yang **SUPERSEDES** (menggantikan) DBV-86. Tidak ada chain migrasi, tidak ada path eksekusional antar edisi — dilarang keras menulis skrip "upgrade dari DBV-X ke DBV-Y", dilarang ALTER/DROP/patch. File historis bernomor DBV hanya arkeologi, bukan instruksi. DB lama yang tidak kompatibel adalah artefak asing: bangun DB FRESH pada DBV saat ini lalu jalankan import data SATU ARAH dengan pemetaan eksplisit. Rencana yang memerlukan lebih dari SATU langkah struktural = rencana SALAH oleh definisi.

---

## 1. Terminologi Kolom Standar

Dilarang keras menyingkat, meng-inggris-kan, atau mengubah istilah baku berikut ini:

| Istilah Baku | Istilah Terlarang / Salah Kaprah | Konteks Penggunaan |
| :--- | :--- | :--- |
| **`tanggal`** | `tgl`, `date`, `tgl_transaksi` | Semua *payload* transaksi, parameter URL, dan *field database* yang menyimpan tanggal transaksi. |
| **`modul`** | `module` | Referensi ke modul asal (`SystemModule`) pada *payload* jurnal. |
| **`nominal`** | `amount`, `total`, `harga` | Jumlah uang. Wajib menggunakan `to_sen()` atau integer *sen* murni di level *database*. |
| **`debit` / `kredit`** | `saldo` (tunggal) | Standar untuk saldo atau posisi akhir akun. Dilarang menggunakan 1 kolom saldo tunggal demi kepatuhan _double-entry_. |
| **`keterangan`** | `deskripsi`, `notes`, `desc` | Catatan transaksi. |
| **`pot_bpjs_*` / `pot_pph21`** | `potongan_bpjs`, `bpjs`, `tax`, `pajak` | Standar awalan untuk potongan khusus asuransi (BPJS Kesehatan, BPJS Ketenagakerjaan: JHT, JP, JKK, JKM) dan Pajak (PPh 21) pada tabel payroll/upah. |
| **`is_active` / `is_void` / `status`** | `is_deleted` | Penanda *Soft Delete* bergantung konteks tabel. Data master umumnya `is_active=0` (kecuali SDM `status='Non-Aktif'`). Data transaksional menggunakan `is_void=1` atau `status` ('Draft', 'Posted', 'VOID'). Status 'Draft' tidak masuk jurnal GL. |
| **`version`** | `rev`, `revision` | Penanda *Optimistic Locking* pada data yang kritis (seperti `bank_statements`) untuk mencegah inkonsistensi *lost-update*. |
| **`no_ref_eksternal`** | `external_ref`, `external_reference` | Penanda nomor referensi dari entitas/pihak ketiga (nomor nota vendor asli, nomor slip transfer bank, dsb). Dilarang menggunakan singkatan atau bahasa Inggris. |
| **`print_count`** | `cetak_ke`, `jumlah_cetak`, `is_print` | Pelacakan jumlah cetakan dokumen (Audit Trail/Copy/Reprint watermark). Selalu `DEFAULT 0`. |
| **`last_printed_at`** | `tgl_cetak`, `waktu_print` | Jejak waktu (*timestamp*) kapan dokumen terakhir dicetak. Selalu `DEFAULT ''`. |
| **`anchor_1` / `anchor_2`** | `flag`, `tipe_custom`, `tag` | Kolom jangkar/metadata polimorfik lintas domain. Wajib merujuk pada pendaftaran resmi di Seksi 15. Dilarang *silent claiming*. |
| **`link_01` / `link_02`** | `link`, `ref_link`, `extra_link` | Kolom penaut relasional fleksibel lintas tabel / metadata integrasi lanjutan. |

### Pengecualian Khusus (Domain Payroll)
**Pengecualian Terminologi (DBV-66):** Khusus pada domain pengupahan dan gaji (`upah_header`, `gaji_header`), penggunaan atribut `tgl_mulai` dan `tgl_akhir` **DIHALALKAN** dan tidak dianggap sebagai singkatan terlarang. Hal ini demi mematuhi kontrak *1:1 Mapping* dengan objek `INITIAL_FORM` dan variabel *state* UI *Frontend React* yang telah terkunci *(locked)*. Aturan ini disahkan demi transparansi agar tabel baru tidak perlu memalsukan status *Grandfathered*.

**Otoritas Backend & `hari_kerja_aktual` (DBV-73 V5):** Sistem menerapkan *Trust-Zero Backend* pada modul Gaji dan Upah. Frontend dilarang keras menentukan pajak, PPh21, atau nominal tunjangan hasil perkalian; UI hanya sebagai penginput `hari_kerja`. Pydantic API tidak lagi membaca atribut redundan `hari_kerja_aktual` dari UI.

**ATURAN ABSOLUT: SINGLE FOUNDATION SCHEMA (runner.py = SUMBER KEBENARAN TERTINGGI)**
Database versi terbaru (DBV-86) dikelola sepenuhnya secara *Single Foundation* di `migrations/runner.py`. Tidak ada perintah `ALTER TABLE` atau mekanisme _patching_ skema database secara inkremental. Semua perubahan struktural harus direpresentasikan sebagai struktur `CREATE TABLE` murni pada `runner.py`, dan tidak di-patching berjenjang. Referensi versi lama (DBV-xx) murni hanyalah sejarah.

### Kebijakan Grandfathering (Tabel Pra-DD)

Aturan terminologi di atas berlaku **wajib untuk seluruh tabel dan kolom baru** yang dibuat **setelah** dokumen ini dideklarasikan.

Tabel-tabel yang dibuat **sebelum** DD ini resmi berlaku (pre-DD) dan sudah terlanjur menggunakan istilah terlarang (contoh: `tgl_lahir`, `tgl_masuk`, `tgl_keluar`, `tgl_mulai`, `tgl_akhir`, `tgl_transaksi`, `tgl_stocktake`, `total_insentif`, `total_lembur`, `harga_satuan`, `harga_beli_wa`, dll.) dikecualikan dari kewajiban rename. Kolom-kolom tersebut **DIBEKUKAN** dalam kondisi semula dan tidak boleh disentuh tanpa instruksi eksplisit dari developer.

**Tabel pre-DD yang masuk kategori grandfathered:**
`employees`, `workers`, `cost_centers`, `gaji_mingguan_header`, `gaji_mingguan_lines`, `inv_movements`, `inv_movement_lines`, `inv_items`, `inv_stocktakes`, `inv_stocktake_lines`, `purchase_invoices`, `purchase_invoice_lines`, `purchase_orders`, `purchase_order_lines`, `sales_invoices`, `sales_order_lines`, `sales_orders`, `payment_in_header`, `payment_out_header`, `rab_item`, `rab_fase`, `rab_kelompok`, `rab_komponen`, `rab_version`.

---

## 2. Referensi Identitas Eksternal

Semua relasi atau referensi ke pihak ketiga/entitas master **harus menggunakan akhiran `_kode`**, BUKAN `_id`. Kolom `_id` hanya digunakan untuk identitas *Primary Key* internal tabel.

| Istilah Baku | Istilah Terlarang / Salah Kaprah |
| :--- | :--- |
| **`employee_kode`** | `employee_id` |
| **`vendor_kode`** | `vendor_id` |
| **`customer_kode`** | `customer_id` |
| **`worker_kode`** | `worker_id` |

**Aturan `NULL` vs Empty String (`''`) untuk Kolom Opsional (DBV-62+):**
Untuk kolom referensi opsional (seperti `cost_center`, `customer_kode`, `vendor_kode`, dll) **wajib** menggunakan `DEFAULT NULL` dan didampingi dengan Foreign Key constraint (contoh: `REFERENCES cost_centers(kode) ON DELETE SET NULL`). Dilarang menggunakan `DEFAULT ''` pada kolom yang direferensikan ke tabel lain, karena *empty string* akan menyebabkan pelanggaran *Foreign Key constraint* di SQLite.
Pada level Pydantic (Backend), field tersebut wajib didefinisikan sebagai `Optional[str] = None` dengan `@field_validator` yang mengonversi string kosong menjadi `None`.

**Aturan Penamaan Eksternal (Referensi Silang):**
Untuk pencatatan referensi silang terhadap sistem pihak ketiga (seperti nomor invoice vendor asli, nomor transfer bank unik, dll), sistem menggunakan kolom terstandar `no_ref_eksternal TEXT DEFAULT ''` pada tabel header operasional (seperti `purchase_invoices`, `payment_out_header`, `kasbon`, dll). Kolom ini bukan Semantic Key internal (sehingga boleh string kosong), melainkan metadata untuk memudahkan pencarian/koreksi.

| **`coa_kode`** | `coa_id`, `akun_id` |
| **`bank_account_kode`** | `bank_account_id` (pada tabel transaksi lintas-domain) |

### Penggunaan `_id` yang SAH (Bukan Pelanggaran)

Kolom `_id` diperbolehkan dalam konteks berikut ini:

1. **Primary Key internal tabel itu sendiri:** `id INTEGER PRIMARY KEY` pada tabel master/referensi yang memang menggunakan `id` sebagai PK (contoh: `bank_accounts.id`, `labor_groups.id`).
2. **Relasi parent-child internal satu domain:** Ketika tabel anak merujuk PK `id` dari tabel induk **di domain yang sama** dan tabel induk tersebut tidak menggunakan `kode` sebagai PK publik (contoh: `labor_members.group_id` → `labor_groups(id)`, `upah_lines.member_id` → `labor_members(id)`, `fixed_assets.category_id` → `asset_categories(id)`, `depreciation_schedule.asset_id` → `fixed_assets(id)`).
3. **Composite Key Lines:** `id` sebagai nomor urut baris pada Composite Key `(header_kode, id)` di tabel Lines.
4. **Referensi ke baris Composite Key:** Kolom `matched_journal_line_id`, `bsl_id`, `line_id`, `attachment_id` yang merujuk ke komponen `id` dari Composite Key tabel lain.
5. **Referensi ke tabel infrastruktur teknis:** `account_id` → `bank_accounts(id)` (khusus internal domain Bank), `lot_id` → `inv_lots(id)`, `diskon_id` → `discounts(id)`, `satuan_id` → `rab_satuan(id)`, di mana tabel target menggunakan `id INTEGER` sebagai PK utama dan bukan entitas bisnis lintas-domain.
6. **Relasi Child Group:** `group_id` pada `labor_members` yang merujuk pada `labor_groups(id)` diperbolehkan karena merupakan relasi hierarkis internal. Namun, referensi identitas pekerja **WAJIB** menggunakan `mandor_worker_kode` dan `worker_kode` (merujuk ke tabel `workers`), bukan `worker_id`.

7. **Identitas teknis/polimorfik:** `audit_log.record_id` adalah string opaque yang
   hanya bermakna bersama `table_name`; `sync_id_map.local_id` dan `central_id`
   adalah nilai pemetaan migrasi/sinkronisasi. Ketiganya bukan business key dan
   dilarang dipakai sebagai FK domain.
8. **Log append-only:** integer `id` pada `audit_log`, `merge_logs`, event payroll,
   serta log/staging sinkronisasi adalah urutan teknis, bukan identitas dokumen.

### Kontrak Semantic Key DBV-81

- Setiap `kode`/`index_id` yang menjadi primary key teks wajib dideklarasikan
  `PRIMARY KEY NOT NULL`. Deklarasi `TEXT PRIMARY KEY` tanpa `NOT NULL` tidak
  diterima karena SQLite rowid table dapat menerima nilai `NULL`.
- Kode diperlakukan sebagai nilai opaque: backend boleh menghasilkan tanda
  hubung (`-`), dan consumer dilarang mengurai kode untuk mengambil arti cabang,
  tanggal, atau urutan. Makna bisnis berasal dari kolom data dan relasinya.
- `bank_statement_imports.kode` adalah identitas batch import berprefiks `BSI-`;
  nilainya wajib diisi repository dan tidak boleh bergantung pada PK `NULL`.
- `bank_statement_lines.index_id` adalah identitas publik baris split dan unik
  per branch; relasi parent tetap memakai `(statement_index_id, id)`.


### Pengecualian Khusus (Legacy Semantic Key)

- **`index_id` / `statement_index_id` / `petty_cash_index_id`**: Pada tabel `bank_statements`, `petty_cash`, dan turunannya, `index_id` digunakan sebagai Semantic Key bertipe `TEXT`. Tanda hubung **diperbolehkan** dan sudah dipakai generator resmi; seluruh SQL, savepoint, API, dan UI wajib memperlakukannya sebagai string opaque, bukan melakukan parsing format.

---

## 3. Aturan Jurnal (GL Gateway Contract)

Setiap modul yang mencatat jurnal akuntansi harus mengirimkan `JournalPayload` dengan field yang lengkap:

1. **`tanggal`** (Wajib)
2. **`no_dokumen`** (Wajib, format: M-[3 DIGIT] atau yang serupa)
3. **`modul`** (Wajib, *enum* dari `SystemModule`)
4. **`keterangan`** (Wajib)
5. **`source_type`** (Wajib, nama entitas tabel asal, contoh: `'kasbon'`, `'petty_cash'`)
6. **`source_kode`** (Wajib, kode Semantic Key dokumen asal, contoh: `'KSB-2601-001'`)

**Pantangan:** Lupa memasukkan `source_type` atau `source_kode` akan menyebabkan jurnal ditolak oleh sistem dan transaksi gagal diposting.

> **Catatan Migrasi (DBV-56):** Field ini sebelumnya bernama `source_id` (INTEGER). Sejak penerapan arsitektur Semantic Key (Section 7), seluruh PK transaksi menggunakan `kode TEXT`. Oleh karena itu, field ini di-rename menjadi `source_kode` (TEXT) agar konsisten.

> **✅ Support Jurnal Valas (DBV-70):** Khusus pada `JournalPayload`, atribut opsional `mata_uang_kode: str = 'IDR'` dan `kurs: str = '1.00'` telah disuntikkan secara statis ke _dataclass_. Hal ini mencegah terjadinya _Silent Backend Mutation_ (_TypeError_ yang menyebabkan payload API membuang parameter multi-currency saat pelunasan hutang/piutang), selaras dengan arsitektur _Zero-Trust Payment Audit_.

> **✅ Defek Config-DDL Terselesaikan (Perbaikan Seed DBV-70):** Entri `sales_invoice`, `purchase_order`, `upah`, `gaji`, dan berbagai entitas lain pada `numbering_defaults.json` sebelumnya masih menunjuk ke `column_name: "no_invoice"`, `"no_po"`, `"no_dokumen"`, dsb. Padahal DDL fisik di `runner.py` sudah menggunakan `kode TEXT PRIMARY KEY`. Hal ini menyebabkan error `sqlite3.OperationalError` (Sunken Flaw #20). Celah ini telah ditutup secara permanen pada versi DBV-70 (2026-07-27) dengan mengganti seluruh `column_name` yang meleset menjadi `"kode"` di `numbering_defaults.json`. Karena ini murni perbaikan pada data konfigurasi (*seed*), bukan modifikasi pada struktur fisik `runner.py`, maka versi DBV tidak dinaikkan mengikuti aturan ketat *Versioning*. Tidak ada lagi hutang teknis tertunda untuk isu ini.

---

## 4. Konvensi Tipe Data & Mekanisme Kunci

- **UANG (Money):** Semua nilai moneter di *database* **WAJIB INTEGER** (skala sen, di mana Rupiah dikali 100). **HARAM** menggunakan tipe `FLOAT`, `REAL`, atau `DECIMAL` pada kolom SQLite. (Catatan: Operasi `// 10000` hanya dipakai di `tax_helper.py` untuk perhitungan tarif pajak *Basis Points*).
- **KUANTITAS / WAKTU (Quantity/Time):** Berbeda dengan uang, besaran seperti jumlah hari/jam (contoh: `hari_kerja`, `lembur_jam`, dan `payroll_pph21_results.jumlah_hari_pajak`) dideklarasikan sebagai `REAL` di *database* dan di-mapping sebagai `float` di Pydantic. Perkalian uang dengan waktu **wajib** menggunakan fungsi pembulatan resmi `multiply_money(int_sen, float_qty)` untuk menghindari distorsi *banker's rounding*.
- **TANGGAL (Date):** Disimpan sebagai tipe `TEXT` dengan format `YYYY-MM-DD`.
- **WAKTU (Datetime):** Disimpan sebagai tipe `TEXT` dengan format `YYYY-MM-DD HH:MM:SS`.
- **KUNCI (Optimistic Locking):** Entitas finansial kritis (seperti mutasi bank) yang memiliki kemungkinan di-edit oleh sistem dan user secara paralel harus menerapkan Optimistic Locking dengan memvalidasi kolom `version` saat mengeksekusi DML (Data Manipulation Language).

---

## 5. Penghapusan Data (The "Never Delete" Rule)

- **Transaksi Finansial:** Dilarang keras menggunakan sintaks `DELETE FROM`. Transaksi yang batal wajib dibalik dengan *Reversal Journal* dan diubah statusnya (menggunakan `is_void = 1` atau `status = 'VOID'` sesuai definisi tabel).
- **Data Master:** Dilarang dihapus (akan merusak *foreign key* lama). Ubah status kelayakan menggunakan `UPDATE ... SET is_active = 0` (atau `status = 'Non-Aktif'`).

---

## 6. Multi-Branch & Access Scope (DBV-56)

Sebagai bagian dari standardisasi *Multi-Branch*:
- **`branch_id`**: Seluruh tabel transaksional dan data master lokal WAJIB memiliki `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)`. Penggunaan nilai referensi *Foreign Key* wajib merujuk secara valid.
- **Inherited branch pada tabel anak:** tabel lines/junction boleh tidak menyimpan
  `branch_id` sendiri hanya apabila kepemilikannya selalu diturunkan dari parent
  melalui FK yang enforced. Query lintas branch wajib join parent. Tabel header,
  log bisnis, atau tabel yang dapat di-query mandiri tidak boleh memakai alasan ini.
- **`access_scope`**: Hanya terdapat pada tabel `users`. Memiliki dua nilai: `'LOCAL'` (data terikat pada cabang) atau `'GLOBAL'` (akses seluruh data / lintas cabang).
- **`link_01` / `link_02`**: Field ekspansi universal bertipe `TEXT DEFAULT NULL` yang disediakan pada tabel *header* transaksi dan entitas master guna menyimpan metadata opsional (*traceability*, referensi sinkronisasi eksternal, dll) tanpa perlu merubah skema DDL di masa depan. Nama generik ini **BUKAN** bukti bahwa suatu kolom masih bebas. Status bebas wajib dibuktikan per `table.column` melalui pencarian seluruh pembaca/penulis source, pemeriksaan constraint, serta pemeriksaan read-only nilai database aktif. *Catatan struktur fisik DDL (`runner.py`)*: tabel rincian baris transaksi (*lines* seperti `payment_out_lines`, `payment_in_lines`) saat ini menyediakan **`link_02`** (`link_01` pada tabel *lines* dijadwalkan pada rilis DBV berikutnya).
  > **Catatan Khusus (Petty Cash - Retiring Alias di DBV-85):** Kolom `link_01` pada tabel `petty_cash` sebelumnya dialihfungsikan sebagai alias penyimpanan `sumber_coa_kode`. Pada versi **DBV-85**, kolom fisik resmi `bank_account_kode` dan `sumber_dana_kode` telah ditambahkan secara definitif ke tabel `petty_cash`. Dengan demikian, pembajakan alias pada `link_01` **RESMI DIPENSIUNKAN (RETIRED)** dan `link_01` dikembalikan sebagai kolom ekspansi metadata umum.
- **`anchor_1` / `anchor_2`**: Field ekspansi tidak boleh dianggap bebas secara global. Berlaku protokol pembuktian dan dokumentasi yang sama dengan `link_01` / `link_02`.

#### Kontrak pemanfaatan kolom ekspansi pada runner yang frozen

1. `migrations/runner.py` bersifat frozen, termasuk DDL, seed, whitespace, dan komentar. Pemanfaatan kolom yang sudah tersedia bukan izin untuk mengedit file tersebut.
2. Penggunaan baru hanya diperbolehkan bila tidak membutuhkan perubahan tipe, constraint, FK, default, index, atau struktur fisik lain.
3. Sebelum digunakan, pelaksana wajib merekam bukti: definisi fisik, seluruh lokasi read/write, nilai aktual database secara read-only, constraint/FK, konflik sinkronisasi/merge, dan pemilik semantik.
4. Pada source aplikasi, setiap query read/write wajib diberi komentar dekat query dan memakai alias bisnis eksplisit; nama generik kolom tidak boleh bocor sebagai istilah bisnis di service, API, atau UI.
5. Dokumentasi wajib disinkronkan pada dokumen ini dan `docs/MASTER_MAP_DB.md`. Catatan minimum: `table.column`, alias bisnis, tujuan, format/allowed values, arti `NULL`, writer, reader, validasi, domain pemilik, tanggal/otorisasi, dan larangan reuse.
6. Regression test wajib mengunci round-trip, validasi nilai, branch/party ownership bila relevan, serta memastikan semantik lama tidak tertimpa.
7. Bila satu bukti tidak lengkap, kolom berstatus **TIDAK TERBUKTI BEBAS** dan tidak boleh digunakan.

#### Registry kolom ekspansi yang telah dialokasikan

| Physical column | Alias bisnis | Semantik/format | Arti `NULL` | Kepemilikan | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `petty_cash.link_01` | `[ALIAS RETIRED]` | Sebelumnya dialiaskan untuk `sumber_coa_kode`. Pada DBV-85 resmi digantikan oleh kolom fisik `bank_account_kode` & `sumber_dana_kode`. | Tidak digunakan lagi untuk akuntansi sumber dana | Modul Kas Kecil | **RETIRED (KEMBALI KE METADATA UMUM)** |
| `tax_rates.link_01` | `statutory_base_code` | Kode dasar parameter statutori berversi tanggal efektif (contoh: `PPH_FINAL_KONSTRUKSI_KUALIFIKASI_2022` menunjuk ke base `PPH_FINAL_KONSTRUKSI_KUALIFIKASI`; `PPN_11_2022` menunjuk ke `PPN`) | Tarif pajak non-statutori atau tarif kustom pengguna | Kebijakan Pajak (`tax_api.py`, `core/tax_policy.py`) | **AKTIF DIKLAIM** |
| `payment_in_lines.link_02` | `wht_sales_metadata` / `dp_amortization_marker` | Polimorfik: (1) JSON string metadata potongan PPh pelunasan piutang: `{"potongan_pph_sen": int, "pph_coa_kode": str, "no_bukti_potong": str, "pph_jenis": str}` ATAU (2) String marker amortisasi DP: `'KWITANSI_DP_AMORTIZATION'` | Baris alokasi pelunasan reguler tanpa potongan PPh / bukan baris serapan DP | Modul Penjualan & DP Konsumen (`sales_api.py`, `customer_dp_api.py`) | **AKTIF DIKLAIM** |
| `tax_ledger_entries.link_01` | `parent_doc_tracking_code` | Kode tracking dokumen induk transaksi pemotongan pajak / aplikasi DP (`pay_kode` untuk `sales_payment_wht`, `dp_kode` untuk `customer_dp_wht` / `customer_dp_apply`, `invoice_kode` untuk link amortisasi DP) | Entri pajak mandiri langsung dari dokumen transaksi utama | Subledger Pajak Komersial (`sales_api.py`, `customer_dp_api.py`) | **AKTIF DIKLAIM** |
| `tax_ledger_entries.link_02` | `wht_detail_metadata` | JSON string rincian pemotongan pajak komersial: `{"pph_jenis": str, "pph_coa_kode": str, "no_bukti_potong": str, "invoice_kode": str, ...}` | Entri pajak tanpa rincian withholding tambahan (misal PPN faktur standar) | Subledger Pajak & Laporan GL (`sales_api.py`, `customer_dp_api.py`, `gl_engine/reports.py`) | **AKTIF DIKLAIM** |
| `payment_in_header.link_02` | `customer_dp_metadata` | JSON string spesifikasi uang muka konsumen: `{"sisa_alokasi_sen": int, "dp_wht_sen": int, "pph_jenis": str, "pph_coa_kode": str, "no_bukti_potong": str, ...}` saat `anchor_1 = 'DP'` | Penerimaan kas/bank reguler (bukan transaksi uang muka) | Modul Uang Muka Konsumen (`customer_dp_api.py`) | **AKTIF DIKLAIM** |
| `sales_invoices.link_01` | `spk_contract_reference` | String nomor dokumen SPK Kontrak atau BAP Opname Fisik Proyek saat `anchor_1 = 'KWITANSI_TERMIN'` | Faktur penjualan dagang / ritel standar | Penagihan Termin Kontraktor (`contractor_billing_api.py`, `sales_api.py`) | **AKTIF DIKLAIM** |
| `sales_invoices.link_02` | `contractor_term_calculator_snapshot` | JSON string snapshot kalkulator termin: nilai kontrak, progres %, potongan DP pro-rata, retensi %, bank mutasi resmi | Faktur penjualan non-termin | Penagihan Termin Kontraktor (`contractor_billing_api.py`, `sales_api.py`) | **AKTIF DIKLAIM** |
| `purchase_invoices.link_01` | `payment_out_reference` | String kode dokumen pengeluaran kas/bank (`payment_out_header.kode`) pelunas faktur pembelian | Faktur belum dibayar atau pelunasan multi-faktur belum tertaut | Modul Pembelian & Pembayaran Hutang (`purchase_api.py`) | **AKTIF DIKLAIM** |
| `payment_out_header.link_01` | `bank_statement_index_reference` | String `ref_bank_index` rekonsiliasi timbal balik mutasi rekening koran bank | Pembayaran kas langsung atau belum direkonsiliasi mutasi bank | Modul Pembayaran Kas/Bank Keluar (`purchase_api.py`) | **AKTIF DIKLAIM** |

- **SYSTEM_ROOT (00000)**: Seluruh inisialisasi awal sistem menggunakan `branch_id = 0` (Kondisi Kosong) demi menjaga integritas *Foreign Key*. Data bayangan ini menyimpan `kode = '00000'` dan `is_active = 0` agar tidak muncul di *dropdown* UI. Transaksi bisnis hanya diizinkan apabila cabang telah terkonfigurasi secara valid (*Loud Failure* mutlak berlaku jika `current_branch_id = 0` pada tabel `settings`).

### Kebijakan Hak Akses Pembuatan Master Data (Sentralisasi PUSAT)
Secara arsitektural, **Tidak semua data boleh dibuat oleh Cabang (*Branch*)**. Hak pembuatan entitas Master Data (seperti `employees`, `workers`, `vendors`, `customers`, `coa`) dikendalikan secara eksklusif oleh Node PUSAT. Oleh karena itu, Data Master ini **direkam menggunakan `branch_id` milik PUSAT (misal: 10000-99999)**, BUKAN `branch_id = 0`. Angka `0` HANYA digunakan untuk `SYSTEM_ROOT` (kondisi *blank slate* awal) dan dilarang disuntikkan sebagai data bisnis.
Cabang HANYA diperbolehkan membuat **Data Transaksi** (seperti Jurnal Umum, Transaksi Upah, Kasbon, Faktur). *Guardrail* sistemik memblokir operasi pembuatan Master Data jika `current_branch_id != head_branch_id`.


Tabel-tabel berikut bersifat **global** (berlaku untuk seluruh cabang) dan **TIDAK memerlukan** kolom `branch_id`:

| Tabel | Alasan Pengecualian |
| :--- | :--- |
| `schema_version` | Metadata versi skema sistem |
| `master_banks` | Daftar bank nasional (referensi global) |
| `tax_jenis` | Jenis pajak nasional (regulasi pemerintah) |
| `tax_ptkp` | Tarif PTKP nasional (regulasi DJP) |
| `tax_brackets` | Lapisan tarif PPh Progresif (regulasi DJP) |
| `discounts` | Master diskon (konfigurasi global) |
| `attachments` | File uploads (infrastruktur teknis) |
| `idempotency_keys` | Infrastruktur teknis API |
| `payment_terms` | Ketentuan pembayaran standar |
| `payment_methods` | Metode pembayaran standar |
| `personnel_types` | Tipe personel (konfigurasi sistem) |
| `numbering_rules` | Aturan penomoran otomatis |
| `tax_ter_rates` | Tarif TER nasional (regulasi DJP) |

> **Catatan Pencegahan Sunken Flaw:** Tabel turunan data master *lokal* (seperti `vendor_bank_accounts`, `customer_bank_accounts`, `employee_bank_accounts`, dan `worker_bank_accounts`) **BUKAN** tabel global. Mereka **WAJIB** memiliki kolom `branch_id`. Jangan bingung dengan `master_banks` yang bersifat nasional.

`asset_categories` **bukan tabel global** pada DDL DBV-81. Ia adalah master
konfigurasi akuntansi milik node PUSAT dan menyimpan `branch_id`; cabang hanya
mengonsumsi kategori yang diterbitkan PUSAT. `bank_statement_imports` juga bukan
log global: kepemilikannya dikunci oleh composite FK `(account_id, branch_id)` ke
`bank_accounts(id, branch_id)`.

---

## 7. Arsitektur Semantic Key (Khusus Transaksi & RAB)

Untuk menghilangkan kebergantungan pada `id AUTOINCREMENT` yang berisiko menciptakan *tech-debt* saat migrasi sistem atau pelacakan lintas-cabang, seluruh **tabel transaksi dan operasional** wajib menggunakan **Semantic Key**.

### A. Pola Umum (Transaksi Standar)
- **Header:** Selalu menggunakan `kode TEXT PRIMARY KEY`. Kode ini murni berasal dari nomor dokumen asli (contoh: `JRN-1001`, `INV-2023-05`).
- **Lines (Anak):** Menggunakan *Composite Key* `(header_kode, id)` di mana `header_kode` adalah referensi ke induk, dan `id` adalah **nomor urut baris (1, 2, 3)**, BUKAN auto-increment global.
- **Referensi Lintas-Tabel:** Karena anak memiliki *Composite Key*, referensi ke baris tertentu (misal: rekonsiliasi ke `journal_lines`) **wajib** menyertakan dua kolom: `(matched_journal_kode, matched_journal_line_id)`.

**Cara Membaca & Interpretasi Semantic Key (Penting untuk Laporan & Audit):**
1. **Identitas Transaksi Jelas:** Sebuah kunci seperti `INV-2023-05` bisa langsung dikenali sebagai *Invoice* bulan Mei 2023. Developer atau auditor tidak perlu melakukan query terpisah untuk mengartikan ID rahasia (seperti `id=145`).
2. **Keterbacaan Cabang/Asal Data:** Karena `kode` dibangun dari `no_dokumen`, cabang pencipta biasanya sudah terangkum di dalam prefiks kode, membuat analisa logs atau troubleshoot lebih mandiri.
3. **Konsistensi Urutan Anak:** Pada tabel Lines, kombinasi `(header_kode, id)` memastikan bahwa urutan pembuatan baris (sequence) tetap utuh mulai dari 1 hingga *n* **per dokumen**. Nilai `id` dari *child* bukan lagi angka misterius yang terus bertambah (1001, 1002, dst), melainkan murni indeks baris lokal dokumen tersebut (1, 2, 3).
4. **Validasi Mandiri Lintas Tabel:** Referensi langsung seperti `header_kode = 'JRN-1001'` pada tabel anak memungkinkan pencarian atau filter seketika tanpa memerlukan tabel Header terlebih dahulu.

### B. Pola Khusus: Hierarki RAB (Deep Nesting)
Struktur transaksi RAB menggunakan semantic key mandiri pada setiap tingkat agar FK tidak membawa seluruh rantai parent.

**Cara Membaca / Menulis Kode RAB:**
Kode RAB dirakit (*generated*) secara deterministik oleh *Backend* menggunakan format rantai. Jangan menggunakan *Primary Key* selain pola ini.
1. `rab_project` → root proyek.
2. `rab_version` → versi estimasi proyek.
3. `rab_fase` → fase dalam versi.
4. `rab_kelompok` → kelompok pekerjaan dalam fase.
5. `rab_item` → item pekerjaan dalam kelompok.
6. `rab_komponen` → komponen biaya dalam item.

`rab_fase_master`, `rab_kelompok_master`, `rab_ahs_master`, `rab_satuan`, dan
`rab_ahs_komponen` adalah tabel template/master; mereka **bukan** tingkat semantic
hierarchy proyek. Khusus relasi AHS→COA, DBV-74 memakai
`ahs_coa_mapping_lines(mapping_id, id, coa_kode)` dan tidak lagi menyimpan daftar
ID dalam `allowed_coa_ids TEXT`.

**Manfaat Pola Ini:**
Jika tabel transaksi seperti `petty_cash_lines` atau `purchase_invoice_lines` perlu merujuk pada suatu pengeluaran spesifik RAB, mereka cukup menggunakan **1 kolom Foreign Key** yaitu `rab_komponen_kode TEXT`. Tidak perlu membawa 6 kolom ID. Kode itu sendiri secara eksplisit (lewat pembacaan string) sudah menunjukkan dari proyek mana, versi berapa, fase mana biaya itu berasal.

---

## 8. Keselarasan Kontrak Data (Frontend vs Backend Pydantic)

Dilarang menciptakan "Variabel Karangan" pada antarmuka pengguna (UI/React) yang tidak diakomodasi oleh *Backend Pydantic Models*.
- **Keselarasan Properti:** Properti JSON yang dikirim via fungsi `fetch` (`POST`/`PUT`) di frontend **WAJIB** sama persis dengan nama properti pada Pydantic `BaseModel` tujuan.
- **Dilarang Asumsi Dropdown:** Jika backend mewajibkan `tipe` dan melarang pemakaian `bank_account_id` (seperti pada modul Kasbon), UI tidak boleh memunculkan dropdown palsu `bank_account_id` apalagi memanipulasinya seolah-olah data tersebut berguna.
- **Validasi Path API:** Pastikan endpoint API (terutama DELETE/PUT) yang disematkan di UI merujuk pada `kode` (`/api/modul/KODE-01`), bukan lagi `id` (`/api/modul/1`). Kegagalan ini akan berdampak pada Error 422 Unprocessable Entity.

---

## 9. Terminologi Kolom Baru (DBV-65: COA Auto-Mapping & Payroll ERP)

Berlaku untuk integrasi menyeluruh COA dan Perombakan Gaji:

### A. Kolom Master Data COA (Soft-Assist)

- **`customers.default_coa_kode`** adalah default akun pendapatan untuk baris
  jasa/non-stock. Kolom ini **bukan** control account Piutang. Piutang wajib
  berasal dari setting global `akun_piutang` dan customer tetap menjadi dimensi
  subsidiary ledger.
- **`vendors.default_coa_kode`** adalah default akun biaya/perolehan ketika
  aturan kategori item tidak berlaku. Kolom ini **bukan** control account
  Hutang. Hutang wajib berasal dari setting global `akun_hutang`.
- Untuk barang fisik, mapping kategori yang authoritative mengalahkan COA payload
  atau default partner. Override user tidak boleh mengubah klasifikasi category
  revenue/HPP/inventory yang diwajibkan proses.

#### Kontrak `payment_methods.is_non_cash` untuk Purchase Payment

- `is_non_cash=0` berarti event payment-out membutuhkan sumber kas/bank baru dan
  mengikuti resolusi rekening/COA pembayaran biasa.
- `is_non_cash=1` berarti event payment-out merupakan **internal settlement**:
  tidak ada mutasi rekening bank/kas baru pada event tersebut karena kredit
  mengurangi aset atau subledger yang sudah terbentuk sebelumnya.
- `POTONG_DP` wajib `is_non_cash=1`: Debit Hutang Dagang / Kredit Uang Muka
  Vendor.
- `KAS_KECIL` wajib `is_non_cash=1`: Debit Hutang Dagang / Kredit Uang Muka
  Operasional/Kas Kecil pemegang.
- Nilai `is_non_cash` adalah klasifikasi workflow payment-out, **bukan** penentu
  kategori COA dan bukan pernyataan bahwa akun yang dikredit bukan aset kas.
- Untuk `POTONG_DP` dan `KAS_KECIL`, `akun_debet_default` serta
  `akun_kredit_default` tetap kosong. Backend memakai setting domain
  `akun_um_vendor`, `akun_kas_kecil`, dan `akun_hutang` secara eksplisit.
- Backend wajib menolak konfigurasi kedua metode internal tersebut apabila
  `is_non_cash` bukan `1`, sebelum membuat nomor, jurnal, atau header transaksi.
- **`coa_persediaan_kode`, `coa_hpp_kode`, `coa_penjualan_barang_kode`** (Tipe `TEXT REFERENCES coa(kode) ON DELETE RESTRICT`): Digunakan eksklusif pada `inv_categories` untuk mengakomodasi 3 kaki finansial aktivitas inventori (pembelian, penjualan, penyusutan barang). Mulai DBV-69, kolom ini dilindungi oleh constraint relasional yang ketat untuk mencegah Orphaned COA.

### B. Resolusi Identitas Pajak (Tax Statutory Engine)
Sistem memiliki 2 layer untuk pemrosesan gaji/upah:
1. **Layer Transaksi (Kasir/UI Helper):** Tabel seperti `upah_lines` menggunakan `member_id` murni untuk mempermudah entry data borongan via Grup (`labor_groups`). Ini BUKAN penyimpan identitas pajak YTD.
2. **Layer Statutory (Kewajiban Negara):** Tabel `payroll_pph21_results` dan `payroll_ytd_balances` WAJIB merekam identitas akhir menggunakan `person_kode` (merujuk ke `workers.kode` atau `employees.kode`). Saat melakukan **Posting**, API secara deterministik me-resolve `member_id` menjadi `worker_kode` lalu membekukannya ke dalam tabel statutory.

**Aturan Emas AI:** Jangan pernah berasumsi bahwa relasi `member_id` di `upah_lines` merusak integritas pajak atau memutus *Natural Key*. Tabel transaksi (`upah_lines`) dan tabel lapor pajak (`payroll_pph21_results`) sudah *decoupled* dengan aman. Penggunaan `member_id` diizinkan sepenuhnya dan tidak memerlukan revisi DDL.

- **`coa_beban_gaji_kode`, `coa_hutang_gaji_kode`, `coa_kasbon_kode`** (Tipe `TEXT`): Digunakan pada `employees` & `workers` untuk menjurnal pengakuan beban gaji vs pengeluaran kasbon riil secara otomatis.

### B. Kolom Payroll ERP Overhaul (Akrual)
Ditambahkan pada tabel Header Penggajian (`gaji_header`, `gaji_mingguan_header`, `upah_header`) untuk mendukung siklus DRAFT -> POST (Jurnal Beban/Hutang) -> PAY (Jurnal Kas Keluar).
- **`payment_status`** (Tipe `TEXT`): Melacak status pelunasan gaji (`Unpaid`, `Partial`, `Paid`).
- **`journal_ref_posting_kode`** (Tipe `TEXT`): Menyimpan `kode` jurnal pengakuan beban dan kewajiban (Hutang Gaji).
- **`journal_ref_payment_kode`** (Tipe `TEXT`): Menyimpan `kode` jurnal pelunasan (pengeluaran Kas/Bank).

### C. Kolom Future-Proofing (Jangkar)
- **`anchor_1`, `anchor_2`** (Tipe `TEXT`): Kolom *metadata* bebas hambatan yang disematkan ke berbagai tabel master. Tujuannya sebagai tempat penyimpanan parameter dinamis di masa depan (contoh: *keywords* atau parameter *filtering* UI untuk COA) tanpa perlu melakukan ALTER skema lagi.
- **`kat_emp`** (Tipe `TEXT`): Kolom Kategori Pegawai yang ditambahkan pada `employees` dan `workers` sebagai "DNA" atau sifat melekat dari profil tersebut. Diisi otomatis oleh backend dengan nilai statis yang seragam (`EMPLOYEE` atau `WORKER`). Bertujuan mempermudah migrasi penyatuan (*Single Table Inheritance*) kedua tabel ini di masa mendatang tanpa kehilangan identitas aslinya.

### D. Kolom Kepatuhan Skema Inventory (`is_active` & `version`)
Ditambahkan dan diwajibkan pada seluruh tabel master dan transaksi Inventory (`inv_categories`, `inv_items`, `inv_movements`, `inv_stocktakes`) untuk kepatuhan tata kelola data:
- **`is_active`** (Tipe `INTEGER NOT NULL DEFAULT 1`): Status keaktifan item atau kategori (`1` = Aktif, `0` = Nonaktif / Arsip). Frontend wajib membaca dan mengirimkan field ini pada setiap pembaruan data untuk menghindari *silent reset* ke default.
- **`version`** (Tipe `INTEGER NOT NULL DEFAULT 1`): Nomor versi pembaruan (*optimistic locking*) yang otomatis dinaikkan oleh backend saat modifikasi data. Frontend wajib menyertakan nilai versi aktual pada payload `UPDATE`.
- **Aturan Poka-Yoke Item JASA:** Item bertipe `'JASA'` (layanan/biaya) di `inv_items` **dilarang** dipilih pada transaksi fisik inventori (`inv_movements` & `inv_stocktakes`) dan wajib disaring di antarmuka frontend (`jenis !== 'JASA'`).

### E. Kontrak Integritas Bank DBV-74

- `bank_accounts` adalah master PUSAT dengan identitas internal `id` dan identitas
  publik `kode`. Pemakaian `account_id` hanya sah di dalam domain bank.
- `bank_statements` wajib memiliki pasangan branch yang sama dengan rekeningnya
  melalui FK `(account_id, branch_id) -> bank_accounts(id, branch_id)`.
- `bank_statement_imports` mengikuti aturan composite FK yang sama; repository
  wajib menulis `kode` dan `branch_id`, bukan mengandalkan perilaku longgar SQLite.
- `bank_statements.cost_center` dan `bank_statement_lines.cost_center` adalah FK
  opsional ke `cost_centers(kode)` dengan `NULL`, bukan string kosong.
- Klaim statement adalah state machine atomik: `STAGING` berarti owner dan
  `posted_at` kosong; `POSTED` berarti `ref_module`, `ref_kode`, dan `posted_at`
  seluruhnya terisi. Retry hanya idempoten untuk owner yang sama.
- `bank_reconciliation_lines` mereferensikan jurnal dengan pasangan
  `(matched_journal_kode, matched_journal_line_id)` dan satu journal line hanya
  boleh dimiliki satu reconciliation line aktif.

### F. Terminologi BPJS Statutory

Kolom calculator/snapshot payroll menggunakan `pot_bpjs_*_er_sen` untuk hasil
komponen employer yang dibekukan bersama hasil payroll. Pada
`tax_settlement_lines`, nama `beban_bpjs_*_er_sen` adalah istilah accounting
settlement untuk beban pemberi kerja; ini bukan alias bebas dan bukan potongan
karyawan.

---

## 10. Tabel & Kolom Deprecated (Dilarang Digunakan)

Sebagai bagian dari perbaikan arsitektur ERP dan kepatuhan PSAK, beberapa entitas tabel yang sudah terlanjur ada di *database* dibekukan (*deprecated*) dan **TIDAK BOLEH** diakses oleh *Backend Services* maupun *Frontend API*:

- **`upah_biaya_lapangan`**: Tabel ini mencampuradukkan domain Hak Karyawan (Upah) dengan domain Kas Kecil (Pengeluaran Operasional). Seluruh pengeluaran biaya lapangan tambahan (seperti konsumsi, keamanan, material darurat) wajib diinput melalui modul Kas Keluar atau Pembayaran. Tabel ini tetap ada di `runner.py` untuk menjaga *backward compatibility* DBV-63, tetapi pemanggilannya di `upah_service.py` telah diamputasi.

---

## 11. Arsitektur Dekopel Pajak & BPJS (DBV-72)

Sebagai bagian dari perombakan menuju *Zero-Trust Tax Engine*, urusan perpajakan dan asuransi statutory telah dipisahkan murni dari ranah operasional penggajian.

- **Polymorphic Key (`person_kode` & `kat_emp`)**: Untuk menghindari ambiguitas Foreign Key yang merujuk ke tabel `employees` dan `workers` secara bersamaan, tabel-tabel layer statutory (seperti `personnel_tax_profiles` dan `payroll_ytd_balances`) wajib menggunakan 1 kolom `person_kode` yang dipasangkan dengan discriminator statis `kat_emp` (`'EMPLOYEE'` atau `'WORKER'`). Dilarang keras menggunakan `jenis_pegawai` sebagai discriminator karena kolom tersebut bersifat status bisnis, bukan DNA tabel fisik.
- **8 Kolom Bayangan Wajib**: Setiap entitas baru di fase DBV-72 ke atas wajib menyertakan 8 kolom bayangan secara utuh: `anchor_1`, `anchor_2`, `link_01`, `link_02`, `created_at`, `created_by`, `updated_at`, dan `updated_by`.
- **Zero-Hardcoded COA**: Tabel `tax_settlement_header` harus menarik Jurnal Ref Posting Kode menggunakan COA Beban dan Hutang Gaji langsung dari Master Karyawan (`coa_beban_gaji_kode`, `coa_hutang_gaji_kode`), dilarang menanamkan string COA secara statis di dalam kode backend.

---

## 12. Skema Valuasi Persediaan, Kontrol Periode & Tutup Buku (DBV-81)

### A. Tabel Valuasi Persediaan (`inv_valuation_balances`)
- **Primary Key:** `(inv_item_kode, branch_id)`
- **`qty_on_hand` (REAL):** Kuantitas total persediaan pada cabang bersangkutan. Invariant operasional: `qty_on_hand == SUM(inv_stock_balances.stok_qty)` untuk item dan branch yang sama.
- **`inventory_value_sen` (INTEGER):** Nilai saldo persediaan dalam satuan sen integer murni (non-negatif). Mencegah distorsi floating-point pada Weighted Average per item per cabang.
- **`harga_beli_wa` di `inv_items`:** Dihentikan sebagai sumber costing operasional; dipertahankan sebagai representasi display/legacy saja.
- **`inv_movement_lines.total`:** nilai accounting exact integer-sen dari efek
  valuation movement dan sumber reversal. `harga_satuan` hanya nilai display
  `ROUND_HALF_UP(total / qty)`; jurnal, report nilai, dan reversal dilarang
  merekonstruksi total melalui `qty × harga_satuan`.

### B. Kontrol Tutup Periode & Pengecualian (`period_lock` & `period_close_exceptions`)
- **`period_lock` Composite Primary Key:** `PRIMARY KEY (periode, branch_id)`. Periode yang sama dapat dikunci secara independen per cabang. Lock key: `accounting-period:{branch_id}:{periode}`, lock chain: `accounting-period-chain:{branch_id}`.
- **Identitas Exception:** `kode TEXT PRIMARY KEY NOT NULL` (format: `PEX-[YYMM]-[SEQ]`).
- **Eligible Blockers & Table-Level Pair Check:** Hanya diizinkan tepat dua pasangan valid:
  - `BANK_UNRECONCILED` <-> `bank_statements`
  - `KASBON_OUTSTANDING` <-> `kasbon`
- **Revoke Fields:** `revoked_by`, `revoked_at`, dan `revoke_reason` (wajib terisi non-empty bila status `REVOKED`).
- **Strict Approval:** Memerlukan `reason`, `evidence_ref`, dan dual approval (`requested_by != approved_by`).
- **Partial Unique:** Satu transaksi unresolved hanya boleh memiliki satu exception aktif (`PENDING` / `APPROVED`) per kombinasi `(periode, branch_id, exception_type, source_kode)`.

### C. Tabel Tutup Buku Tahunan (`annual_closings`)
- **Identitas:** `kode TEXT PRIMARY KEY NOT NULL` (format: `CLS-[SEQ]`).
- **Business Key:** `UNIQUE (fiscal_year, branch_id)`.
- **Default Disposition:** `journal_2_disposition DEFAULT 'NONE'`.
- **Siklus 2 Tahap:**
  - Tahap 1: `closing_journal_1_kode` menutup akun-akun PL ke `akun_laba_rugi_tahun_berjalan` (source type: `annual_closing_j1`).
  - Tahap 2: `closing_journal_2_kode` memindahkan saldo laba berjalan ke `akun_laba_ditahan` (source type: `annual_closing_j2`). Jika laba bersih 0, `journal_2_disposition = 'NOT_REQUIRED_ZERO_BALANCE'`.
- **Reopen Reversal:** Menggunakan jurnal pembalik append-only (`reversal_journal_2_kode` [source type: `annual_closing_reversal_j2`] lalu `reversal_journal_1_kode` [source type: `annual_closing_reversal_j1`]), tanpa pernah menghapus atau mengubah jurnal lama.
- **Akun Sistem Terkait:**
  - `akun_selisih_pembulatan_persediaan`: Akun leaf/postable untuk adjustment rekonsiliasi.
  - `akun_laba_rugi_tahun_berjalan`: Akun ekuitas/BS, normal credit, leaf/postable.
  - `akun_laba_ditahan`: Akun ekuitas/BS, normal credit, leaf/postable, wajib berbeda dari laba berjalan.
---

## 13. Lokasi Persediaan & Soft-Link PO (DBV-82)

DBV-82 memperkenalkan lokasi persediaan sebagai entitas branch-scoped yang wajib
direferensikan oleh mutasi/inventory, serta soft-link fakultatif dari factura
purchase ke purchase order sumbernya. Referensi DDL: `migrations/runner.py`
(DBV-82).

### A. Tabel `inv_locations`

- **Identitas:** `kode TEXT UNIQUE NOT NULL` adalah business key publik;
  `id INTEGER PRIMARY KEY AUTOINCREMENT` murni PK internal. Patuhi kontrak
  Semantic Key Section 7: `kode` = identifier bisnis, `id` = PK internal,
  dilarang dijadikan FK lintas domain.
- **`jenis_lokasi`:** `TEXT DEFAULT 'GUDANG_UTAMA'`. Penanda klasifikasi lokasi.
- **`nama`:** `TEXT NOT NULL`.
- **`is_active`:** `INTEGER NOT NULL DEFAULT 1` (soft delete).
- **`branch_id`:** `INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)`.
  `inv_locations` adalah master branch-scoped; setiap lokasi kepemilik satu cabang.
- **Kolom bayangan:** `created_at`, `created_by`, `updated_at`, `updated_by`,
  `link_01`, `link_02`.
- **Defekt dokumentasi DDL (dilaporkan as-is, bukan difiksi):** Khusus
  `inv_locations`, kolom `anchor_1`/`anchor_2` **TIDAK** hadir, berbeda dari
  aturan "8 Kolom Bayangan Wajib" (Section 12, DBV-72+). Sesuai kontrak FROZEN
  (nol ALTER), defect ini didokumentasikan sebagai defect fisik yang memerlukan
  DBV bump masa depan, bukan koreksi langsung di `runner.py`.

### B. Soft-Link `purchase_invoices.po_kode` (runner.py L1375)

- **Definisi:** `po_kode TEXT DEFAULT NULL REFERENCES purchase_orders(kode)
  ON DELETE SET NULL`.
- **Semantik:** soft-link nullable dari factura purchase ke purchase order
  sumbernya. `NULL` berarti PO sumber belum terikat (fakultatif). Semantik
  `ON DELETE SET NULL`: bila PO sumber terhapus, karak `po_kode` menggantikan
  menjadi `NULL` — tidak diblokir penghapusan. `po_kode` adalah soft-link
  fakultatif, bukan PK, dan bukan relasi lintas domain primary.

### C. Matrix kolom `location_kode` / `inv_location_kode` (runner.py, DBV-82)

| Tabel | Kolom | Definisi DDL | Status FK |
| --- | --- | --- | --- |
| `purchase_invoices` | `location_kode` | `TEXT DEFAULT NULL REFERENCES inv_locations(kode)` | FK → `inv_locations` |
| `sales_invoices` | `location_kode` | `TEXT DEFAULT ''` | ⚠️ NOL FK — teksto libero, default string kosong |
| `fixed_assets` | `inv_location_kode` | `TEXT DEFAULT NULL REFERENCES inv_locations(kode) ON DELETE SET NULL` | FK → `inv_locations` |
| `inv_movements` | `location_kode` | `TEXT DEFAULT NULL REFERENCES inv_locations(kode)` | FK → `inv_locations` |
| `inv_movement_lines` | `location_kode` | `TEXT DEFAULT NULL REFERENCES inv_locations(kode)` | FK → `inv_locations` |
| `inv_stock_balances` | `location_kode` | `TEXT NOT NULL REFERENCES inv_locations(kode)` | FK → `inv_locations` (NOT NULL!) |
| `inv_stocktakes` | `location_kode` | `TEXT DEFAULT NULL REFERENCES inv_locations(kode)` | FK → `inv_locations` |
| `inv_stocktake_lines` | `location_kode` | `TEXT DEFAULT NULL REFERENCES inv_locations(kode)` | FK → `inv_locations` |

#### Catatan granularity stok (`inv_stock_balances`)
- **Composite PK:** `PRIMARY KEY (inv_item_kode, location_kode, branch_id)`
  (runner.py L2243). Di tabel ini, `location_kode` adalah **`NOT NULL`** —
  saldo stok per item menjadi granular per lokasi, tidak lagi per cabang murni.
  Invariant Section 12A (`qty_on_hand == SUM(inv_stock_balances.stok_qty)`)
  berjalan dengan granularity lokasi ini: valuation balance per branch adalah
  agregat balance stok lintas lokasi branch tersebut.
- DBV-82 menjadikan lokasi sebagai dimensi stok yang wajib dipatuhi
  pada queri balans, valuation, dan stocktake.

#### Defekt & Catatan (`sales_invoices.location_kode`)
- `sales_invoices.location_kode` (runner.py L1440) adalah `TEXT DEFAULT ''` —
  teksto libero, default string kosong, **nol FOREIGN KEY**. Ini devia dari
  pattern semua kolom `location_kode` lain (yang adalah FK nullable) serta dari
  atur "NULL vs Empty String" dokumen ini (Section 1). Sesuai kontrak FROZEN
  (nol ALTER), defect ini didokumentasikan as-is: pencatatan lokasi pada
  `sales_invoices` TIDAK enforced oleh DB. Koreksi memerlukan DBV bump masa
  depan, bukan edit `runner.py` sekarang.

---

## 14. Evolusi Skema Terbaru (DBV-83 hingga DBV-86)

### A. DBV-83: Case-Insensitive Username & Standardisasi UTC
- **Index Unik Username:** `CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_insensitive ON users(TRIM(username) COLLATE NOCASE);`
  Menutup celah keamanan di mana pengguna dapat mendaftarkan nama pengguna ganda yang ambigu dengan perbedaan kapitalisasi huruf (misal `Admin` vs `admin`).
- **Standardisasi Timestamp UTC:** Penyeragaman penulisan waktu login, token expire, dan jejak waktu autentikasi dalam standar format UTC ISO8601.

### B. DBV-84: Arsitektur Device-Bound Rolling Session (`sessions`)
- **Tabel `sessions`:**
  - `session_id TEXT PRIMARY KEY NOT NULL`: Pengenal token sesi unik.
  - `username TEXT NOT NULL`: Pemilik sesi (merujuk ke `users.username`).
  - `device_id TEXT NOT NULL`: Sidik jari perangkat unik untuk mengikat sesi pada satu perangkat keras.
  - `user_agent TEXT DEFAULT ''`: Informasi browser / klien.
  - `created_at TEXT NOT NULL`, `last_seen_at TEXT NOT NULL`: Pelacakan aktivitas rolling session dan heartbeat.
  - `revoked INTEGER DEFAULT 0`, `revoked_reason TEXT DEFAULT ''`: Server-side kill switch untuk pencabutan hak akses instan saat logout, timeout, atau deteksi anomali.
- **Index:** `CREATE INDEX IF NOT EXISTS idx_sessions_username ON sessions(username);`

### C. DBV-85: Standardisasi Rekening Bank & Sumber Dana Transaksional
Pada DBV-85 (`RC29-v8`), sistem menghilangkan seluruh ketergantungan pada *silent cash fallback* dan membakukan penelusuran rekening bank serta sumber dana pada seluruh tabel transaksi operasional non-invoice:
- **`kasbon`**:
  - `bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT`: Rekening bank asal pencairan dana kasbon (wajib terisi jika metode `TRANSFER`).
  - `sumber_dana_kode TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT`: Klasifikasi sumber dana operasional.
- **`petty_cash`**:
  - `bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT`: Rekening bank sumber pengisian/disbursement kas kecil.
  - `sumber_dana_kode TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT`: Klasifikasi sumber dana kas kecil.
  - `link_01`: Alias `sumber_coa_kode` resmi dipensiunkan; kolom dikembalikan sebagai ekspansi metadata murni.
- **`tax_settlement_header`**:
  - `bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT`: Rekening bank persepsi yang digunakan untuk pembayaran e-Billing PPh 21 / BPJS.
  - `sumber_dana_kode TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT`: Klasifikasi sumber dana penyetoran pajak.
- **Integritas Rekonsiliasi Bank (`BNK-07`):** Seluruh mutasi GL dari transaksi transfer di atas secara deterministik mengkredit `bank_accounts.coa_kode`, sehingga otomatis terdeteksi dan dapat dicocokkan langsung pada Rekonsiliasi Bank tanpa *hanging balance*.

### D. DBV-86: Standarisasi Siklus Transaksi Kasbon (DRAFT -> POSTED) & Audit Trail Lifecycle
Pada DBV-86 (`RC29-v9`), modul Kasbon (`kasbon`) diselaraskan penuh dengan siklus hidup dokumen standar ERP, menghilangkan posting prematur dan memastikan audit trail yang ketat:
- **Status Transaksi & Check Constraint:**
  - `status TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','APPROVED','POSTED','LUNAS','VOID'))`
  - Dokumen baru masuk sebagai `DRAFT` (tidak menghasilkan jurnal GL). Posting GL hanya dieksekusi saat status beralih ke `POSTED`.
- **Kolom Audit Trail Lengkap:**
  - `approved_at TEXT DEFAULT NULL`, `approved_by TEXT DEFAULT NULL`: Jejak persetujuan otorisasi kasbon.
  - `posted_at TEXT DEFAULT ''`, `posted_by TEXT DEFAULT ''`: Jejak eksekusi posting ke General Ledger.
  - `void_at TEXT DEFAULT NULL`, `void_by TEXT DEFAULT NULL`, `void_reason TEXT DEFAULT ''`: Jejak pembatalan/void kasbon secara akrual.
- **Validasi Rekening Bank Dimuka:**
  - `bank_account_kode TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT`: Wajib divalidasi keaktifan dan keberadaannya saat pembuatan jika tipe pencairan adalah `TRANSFER`.
  - `sumber_dana_kode TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT`: Klasifikasi sumber dana operasional kasbon.
  - `version INTEGER NOT NULL DEFAULT 1`: Kontrol konkurensi optimistik.
  - `is_active INTEGER DEFAULT 1`: Status keaktifan record kasbon.
  - `anchor_1 TEXT DEFAULT NULL`, `anchor_2 TEXT DEFAULT NULL`, `link_02 TEXT DEFAULT NULL`: Kolom jangkar/metadata perluasan.
  - `print_count INTEGER DEFAULT 0`, `last_printed_at TEXT DEFAULT ''`: Pencatatan watermark cetak dokumen fisik.

---

## 15. Kamus & Inventaris Kolom Ekstensi: `anchor_1`, `anchor_2`, `link_01`, `link_02`

### A. Latar Belakang & Prinsip Arsitektur
Kolom `anchor_1`, `anchor_2`, `link_01`, dan `link_02` diperkenalkan sejak evolusi skema DBV-65 sebagai **kait perluasan polimorfik (*Polymorphic Extension Hooks*)**.
Tujuan keberadaan kolom-kolom ini adalah:
1. **Mendukung Prinsip Single Foundation (Zero ALTER TABLE):** Menyediakan ruang metadata terstandar pada skema fisik tanpa perlu memodifikasi DDL `migrations/runner.py` setiap kali ada kebutuhan penandaan relasional lintas modul baru.
2. **Menghindari Hardcoding & Polusi Skema:** Memberikan penampung atribut fungsional terarah (seperti marker tipe dokumen, pointer akun default, atau DNA taksonomi) secara terstruktur.

---

### B. Matriks Lengkap Inventaris & Status Klaim `anchor_1` Lintas Tabel

Berikut adalah inventarisasi menyeluruh atas seluruh tabel di `migrations/runner.py` yang memuat kolom `anchor_1`, dipisahkan berdasarkan status klaim operasionalnya:

#### 1. KLAIM AKTIF OPERASIONAL (Sudah Terpakai di Logika Backend/Frontend)

| Tabel Fisik | Status Klaim | Nilai / Isi `anchor_1` | Fungsi & Penjelasan Bisnis | File / Modul Pemilik |
| :--- | :--- | :--- | :--- | :--- |
| **`payment_in_header`** | **AKTIF DIKLAIM** | `'DP'` | **Penanda Uang Muka Konsumen:** Membedakan kwitansi penerimaan *Customer Down Payment* (DP) dari penerimaan pelunasan piutang faktur reguler. Transaksi dengan `anchor_1='DP'` diisolasi dari daftar penerimaan reguler dan dikelola secara khusus di siklus resolusi DP (`CustomerDownPaymentsPage.jsx`, `customer_dp_api.py`, `customer_dp_print_api.py`). Didampingi `anchor_2` (status serapan) dan `link_02` (JSON metadata proyek/syarat serapan). | `routes/customer_dp_api.py`<br>`routes/reports_api.py`<br>`routes/sales_api.py` |
| **`cost_centers`** | **AKTIF DIKLAIM** | `coa_kode` (string kode COA) | **Akun Pendapatan Default Proyek:** Menyimpan kode akun pendapatan default (`default_coa_pendapatan`) untuk proyek konstruksi/furniture *lumpsum*. Digunakan saat pembuatan faktur penjualan berbasis proyek untuk memetakan pos kredit pendapatan secara otomatis tanpa hardcoding. | `routes/partner_api.py`<br>`routes/project_api.py` |
| **`sales_invoices`** | **AKTIF DIKLAIM** | `'KWITANSI_TERMIN'` | **Dokumen Penagihan Progres / Termin Kontraktor:** Membedakan tagihan prestasi fisik proyek/jasa konstruksi dari penjualan dagang retail biasa (`NULL`). Didampingi `anchor_2` (status resolusi serapan DP), `link_01` (Nomor SPK Kontrak / BAP Opname Fisik), dan `link_02` (JSON snapshot kalkulator: nilai kontrak, progres %, potongan DP pro-rata, retensi %, rekap mutasi bank resmi yang diterima, dan override PIC/alamat pengiriman tagihan). | `routes/contractor_billing_api.py`<br>`routes/sales_api.py`<br>`routes/report_pdf_api.py` |

---

#### 2. KANDIDAT KLAIM STRUKTURAL (Rekomendasi Arsitektur Aktif)

| Tabel Fisik | Status Saat Ini | Rencana Penggunaan | Fungsi & Penjelasan Bisnis |
| :--- | :--- | :--- | :--- |
| **`coa`** | **RESERVED (100% NULL di DB)** | `ROLE_*` *(Taxonomy Marker)* | **DNA Taksonomi Finansial Baku (Model Buta):** Kolom ini belum diklaim oleh modul mana pun. Disiapkan menjadi jangkar penentu peran fungsional akun secara objektif (misal: `ROLE_CASH_PHYSICAL`, `ROLE_BANK_ACCOUNT`, `ROLE_ADVANCE_EMPLOYEE`, `ROLE_RECEIVABLE_TRADE`, dll.) agar sistem kebal terhadap perubahan nama/nomor akun dan tidak tertipu oleh string teks atau pointer setting. Independen dari `anchor_1` di tabel transaksi. |
| **`coa_categories`** | **RESERVED (100% NULL di DB)** | Sub-Category Tag | **Taksonomi Sub-Kategori Laporan Keuangan:** Cadangan penandaan taksonomi pelaporan keuangan intermediate di bawah kategori makro (1 s.d. 6). |

---

#### 3. RESERVED / CADANGAN (Terkonfigurasi di DDL, Belum Digunakan di Logika Aktif)

Seluruh tabel berikut telah memiliki kolom fisik `anchor_1 TEXT DEFAULT NULL` di `migrations/runner.py`, namun saat ini berstatus **Pristine / Cadangan (nilai di database adalah NULL)**:

##### Domain SDM, Personalia & Pengupahan:
- **`employees`**: Cadangan atribut klasifikasi pegawai khusus / metadata eksternal HRIS.
- **`workers`**: Cadangan spesialisasi teknis mandor/tukang lapangan.
- **`upah_header`**: Cadangan penanda jenis pemborongan atau mode pengupahan agregat.
- **`gaji_header`**: Cadangan marker siklus payroll bulanan.
- **`gaji_mingguan_header`**: Cadangan penanda batch penggajian mingguan.
- **`personnel_tax_profiles`**: Cadangan metadata riwayat perpajakan individu.
- **`payroll_ytd_balances`**: Cadangan rekonsiliasi saldo akumulasi bruto/PPh 21 tahun berjalan.
- **`payroll_payment_lines`**: Cadangan audit referensi bukti transfer bank massal payroll.

##### Domain Kas, Bank & Pembayaran:
- **`kasbon`**: Cadangan klasifikasi sifat panjar kerja (operasional dinas vs pinjaman darurat).
- **`petty_cash`**: Cadangan marker replenishment vs direct disbursement kas kecil.
- **`payment_methods`**: Cadangan parameter integrasi payment gateway / EDC eksternal.
- **`payment_out_header`**: Cadangan marker pembayaran jenis khusus (non-vendor / non-payroll).
- **`sumber_dana`**: Cadangan parameter otorisasi penarikan dana brankas/bank.

##### Domain Pembelian & Penjualan (Trade):
- **`vendors`**: Cadangan kode klasifikasi pemasok (subkon vs supplier toko material).
- **`customers`**: Cadangan segmentasi pasar pelanggan (ritel, korporat, B2B, B2G).
- **`purchase_orders`**: Cadangan status approval lintas otorisasi PO bertingkat.
- **`purchase_invoices`**: Cadangan penanda faktur konsinyasi atau termin retensi.
- **`sales_orders`**: Cadangan referensi dokumen kontrak / SPK induk pelanggan.

##### Domain Logistik & Persediaan (Inventory):
- **`inv_categories`**: Cadangan tipe perlakuan akuntansi persediaan (FIFO vs WA).
- **`inv_movements`**: Cadangan marker mutasi internal khusus (misal transfer antar-lokasi proyek).
- **`inv_stock_balances`**: Cadangan rekonsiliasi saldo fisik opname lokasi.
- **`inv_valuation_balances`**: Cadangan metode valuasi persediaan cabang.
- **`inv_stocktakes`**: Cadangan klasifikasi stocktake terjadwal vs sidak berkala.

##### Domain Pajak (Taxation):
- **`tax_jenis`**: Cadangan kode format pelaporan e-Faktur / e-Bupot DJP.
- **`tax_settlement_header`**: Cadangan nomor bukti penerimaan negara (NTPN) pembayaran pajak.
- **`tax_settlement_lines`**: Cadangan klasifikasi tarif potongan per baris SPT.

##### Domain Aset Tetap (Fixed Assets):
- **`asset_categories`**: Cadangan kelompok masa manfaat fiskal PMK (Golongan 1 s.d. 4).
- **`fixed_assets`**: Cadangan nomor pelat polisi / nomor rangka / sertifikat tanah aset.
- **`depreciation_schedule`**: Cadangan penanda penyesuaian nilai buku depresiasi fiskal.

##### Domain RAB & Konstruksi:
- **`rab_version`**: Cadangan penanda jenis revisi RAB (Tender, Addendum, As-Built).
- **`rab_kelompok`**: Cadangan pengelompokan pekerjaan utama kontraktor.
- **`ahs_coa_mapping_lines`**: Cadangan varian akun alokasi analisa harga satuan.

##### Domain Sistem, Otentikasi & Akuntansi Pusat:
- **`users`**: Cadangan federasi login eksternal (SSO / LDAP / PIN kasir).
- **`branches`**: Cadangan kode regional / pengelompokan distrik cabang.
- **`action_registry`**: Cadangan tingkat otorisasi level risiko aksi (Audit High-Risk).
- **`period_close_exceptions`**: Cadangan referensi tiket permohonan dispensasi tutup buku.
- **`annual_closings`**: Cadangan bukti audit closing tahunan eksternal (KAP / Akuntan Publik).
- **`journal_header`**: Cadangan marker voucher jurnal transaksi khusus (Konsolidasi / Eliminasi).

---

### C. Matriks Lengkap Inventaris & Status Klaim `link_01` & `link_02` Lintas Tabel

Sebagaimana `anchor_1`, kolom `link_01` dan `link_02` bertipe `TEXT DEFAULT NULL` disediakan pada skema fisik `migrations/runner.py` untuk mendukung penandaan relasional lintas modul, metadata JSON audit, serta pelacakan silsilah transaksi (*provenance tracing*) tanpa perlu mengubah skema DDL (*Zero ALTER TABLE*).

#### 1. KLAIM AKTIF OPERASIONAL (Sudah Terpakai di Logika Backend/Frontend)

| Tabel Fisik | Kolom | Status Klaim | Format / Isi | Fungsi & Penjelasan Bisnis | File / Modul Pemilik |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`tax_rates`** | `link_01` | **AKTIF DIKLAIM** | `statutory_base_code` (string kode dasar) | **Pelacakan Parameter Statutori Berversi:** Menyimpan kode dasar tanpa suffix versi (contoh: `PPH_FINAL_KONSTRUKSI_KUALIFIKASI` untuk baris versi `PPH_FINAL_KONSTRUKSI_KUALIFIKASI_2022`, atau `PPN` untuk `PPN_11_2022`). Mencegah tumpang-tindih tanggal efektif (`berlaku_mulai`) dan memastikan deteksi konflik parameter regulasi pemerintah berjalan konsisten. | `routes/tax_api.py`<br>`core/tax_policy.py` |
| **`payment_in_lines`** | `link_02` | **AKTIF DIKLAIM** | JSON / Marker String | **Metadata Potongan PPh Penjualan & Marker Amortisasi DP:**<br>1. *Bukti Potong PPh*: JSON string `{"potongan_pph_sen": int, "pph_coa_kode": str, "no_bukti_potong": str, "pph_jenis": str}` saat pelunasan piutang membawa bukti potong PPh pihak ketiga.<br>2. *Marker Amortisasi DP*: String `'KWITANSI_DP_AMORTIZATION'` untuk membedakan baris penyerapan uang muka dari pelunasan kas reguler, sehingga rekonsiliasi kas dan sisa piutang tidak terdistorsi. | `routes/sales_api.py`<br>`routes/customer_dp_api.py` |
| **`tax_ledger_entries`** | `link_01` | **AKTIF DIKLAIM** | String kode dokumen induk | **Parent Document Tracking Key:** Menyimpan kode dokumen penampung/induk transaksi pemotongan pajak (contoh: `pay_kode` untuk `modul_sumber='sales_payment_wht'`, `dp_kode` untuk `customer_dp_wht` / `customer_dp_apply`, `invoice_kode` untuk link serapan DP). Memungkinkan pembatalan/void kaskade dan pelacakan audit timbal balik. | `routes/sales_api.py`<br>`routes/customer_dp_api.py` |
| **`tax_ledger_entries`** | `link_02` | **AKTIF DIKLAIM** | JSON metadata | **Metadata Rincian Pemotongan Pajak (WHT Detail):** Menyimpan snapshot rincian pemotongan pajak `{"pph_jenis": str, "pph_coa_kode": str, "no_bukti_potong": str, "invoice_kode": str, ...}`. Digunakan oleh mesin laporan akuntansi (`gl_engine/reports.py`) untuk merekonsiliasi akun debit potongan PPh terhadap baris jurnal posting GL tanpa bergantung pada asumsi hardcoded. | `routes/sales_api.py`<br>`routes/customer_dp_api.py`<br>`gl_engine/reports.py` |
| **`payment_in_header`** | `link_02` | **AKTIF DIKLAIM** | JSON metadata | **Metadata Uang Muka Konsumen (Customer DP):** Menyimpan snapshot spesifikasi DP saat `anchor_1='DP'` (`{"sisa_alokasi_sen": int, "dp_wht_sen": int, "pph_jenis": str, "pph_coa_kode": str, "no_bukti_potong": str, "customer_name": str, "project_name": str, ...}`). Mendukung siklus serapan bertahap (*multi-invoice absorption*) dan pelaporan posisi saldo mengambang uang muka. | `routes/customer_dp_api.py`<br>`routes/sales_api.py` |
| **`sales_invoices`** | `link_01` | **AKTIF DIKLAIM** | String nomor referensi | **Referensi Kontrak / BAP Progres Fisik:** Menyimpan nomor SPK Kontrak Induk atau nomor Berita Acara Pemeriksaan (BAP) Opname Fisik Proyek saat `anchor_1='KWITANSI_TERMIN'`. | `routes/contractor_billing_api.py`<br>`routes/sales_api.py` |
| **`sales_invoices`** | `link_02` | **AKTIF DIKLAIM** | JSON snapshot | **Snapshot Kalkulator Penagihan Termin Proyek:** Menyimpan snapshot perhitungan termin konstruksi (nilai kontrak, persentase opname, nilai tagihan bruto, potongan DP pro-rata, retensi pemeliharaan %, override alamat pengiriman, dan mutasi bank). | `routes/contractor_billing_api.py`<br>`routes/sales_api.py`<br>`routes/report_pdf_api.py` |
| **`purchase_invoices`** | `link_01` | **AKTIF DIKLAIM** | String kode transaksi | **Pointer Pelunasan Pembayaran Hutang:** Menyimpan kode dokumen pengeluaran kas/bank (`payment_out_header.kode`) yang melunasi faktur pembelian terkait untuk penelusuran audit instan. | `routes/purchase_api.py` |
| **`payment_out_header`** | `link_01` | **AKTIF DIKLAIM** | String `ref_bank_index` | **Jangkar Rekonsiliasi Rekening Koran Bank:** Menyimpan nomor indeks referensi mutasi bank (`ref_bank_index`) untuk relasi timbal balik transaksi pengeluaran terhadap rekening koran yang diimpor. | `routes/purchase_api.py` |

#### 2. KANDIDAT KLAIM & CADANGAN (`link_01` & `link_02`)

Tabel-tabel transaksi lain yang memiliki kolom fisik `link_01` dan `link_02` (seperti `purchase_orders`, `sales_orders`, `kasbon`, `inv_movements`, dll.) berstatus **Cadangan (Reserved)** hingga kebutuhan bisnis dideklarasikan secara resmi melalui pembaruan registry ini.

---

### D. Aturan Tata Kelola Kolom Ekstensi (*Extension Column Governance*)

1. **Dilarang *Silent Claiming*:** Pengembang atau agen AI dilarang keras menggunakan atau mengklaim kolom `anchor_1`, `anchor_2`, `link_01`, atau `link_02` untuk keperluan fitur baru tanpa mencatatnya secara resmi di Data Dictionary ini.
2. **Format Data:**
   - Jika berfungsi sebagai **Marker / Flag Tipe**: Wajib menggunakan format huruf besar (*UPPERCASE*) singkat dan padat (contoh: `'DP'`, `'GROSS'`, `'CASH'`, `'KWITANSI_DP_AMORTIZATION'`).
   - Jika berfungsi sebagai **Pointer Entitas / Kode Akun / Kode Transaksi**: Wajib menyimpan kode valid yang terdaftar pada tabel referensi terkait (contoh: `cost_centers.anchor_1` wajib menyimpan kode akun valid di `coa`, `tax_ledger_entries.link_01` menyimpan kode dokumen valid).
   - Jika berfungsi sebagai **Metadata JSON**: Wajib menggunakan format JSON valid yang dapat diuraikan secara deterministik dan memiliki penanganan pengecualian (*fallback*) saat deserialisasi.
3. **Independensi `anchor_2`:** Kolom `anchor_2` dirancang mendampingi `anchor_1` sebagai pasangan status/kondisi sekunder (contoh: pada `payment_in_header`, `anchor_1='DP'` berpasangan dengan `anchor_2='NEEDS_RESOLUTION'` saat terjadi sengketa).
4. **Integritas Immutability:** Nilai pada kolom ekstensi yang berfungsi sebagai penanda siklus akuntansi (seperti marker DP atau pelunasan) tidak boleh diubah secara sepihak setelah transaksi memiliki mutasi jurnal GL aktif.

---

## 16. Tata Kelola Operasional Kas Kecil & Non-Nota (BNK-06)

Dokumen ini mendefinisikan nomenklatur baku dan tata kelola operasional pertanggungjawaban kas kecil (*Petty Cash Settlement / SPJ*):

1. **`nd` (No Draft / Fast-Path Posting):**
   - Menandakan jalur posting langsung tanpa melalui status draf kerja.
   - Digunakan saat pengguna langsung memposting pertanggungjawaban kas kecil: sistem langsung mengeksekusi mekanisme *Auto-Drain* kas mengambang pemegang, menerbitkan nomor resmi permanen dari *numbering engine*, dan membukukan jurnal umum zero-sum (debit akun beban, kredit piutang pemegang dana).

2. **`[ops]` (Prefix Item Operasional Non-Nota / Jasa Kas Kecil):**
   - Prefix dinamis yang dikonfigurasi melalui konfigurasi sistem `petty_cash_item_prefix` (default `"[ops]"` di `config/seed_settings.json`).
   - Menandai item jasa/beban lapangan di master item (`inv_items`, `jenis = 'JASA'`) yang diselesaikan lewat kas kecil tanpa nota formal pihak ketiga (seperti keamanan lingkungan, retribusi parkir/tol, konsumsi lapangan, dan koordinasi operasional).
   - Barang fisik persediaan (`jenis = 'FISIK'`) dilarang diselesaikan lewat kas kecil dan wajib diproses melalui alur Pembelian (*Purchase Order / Purchase Invoice*).
   - Pemilihan item `[ops]` secara otomatis memetakan akun beban (*smart COA auto-resolve*) dari `inv_categories.coa_hpp_kode` di backend sehingga staf operasional lapangan tidak dipaksa memilih kode akun teknis akuntansi.
   - Kolom `no_nota` bersifat opsional saat item belanja menggunakan layanan berawalan prefix `[ops]`.

3. **`DRAFT` (Prinsip Kehati-hatian & Delegasi Kerja Kas Kecil):**
   - Berfungsi sebagai catatan kerja (*working notes*) sebelum posting final disahkan oleh pemegang keputusan.
   - Draf pertanggungjawaban dicatat dengan nomor draf bertanda `DRF-PTJWB-` dan status `PENDING`:
     - **TIDAK** memotong saldo kas mengambang pemegang dana (*zero balance consumption*).
     - **TIDAK** mengotori buku besar (*no GL journal created*).
     - **TIDAK** membakar sequence nomor resmi dokumen kas kecil (*no sequencer gaps*).
     - Dapat ditinjau, disunting ulang, atau dihapus dengan aman tanpa meninggalkan residu finansial.


---

## 17. Arsitektur Tabel Mandiri Kwitansi Proyek & Kontrak Pekerjaan Subkontraktor (DBV-87)

Mulai `DBV-87`, siklus penagihan & penerimaan proyek konstruksi/kontraktor (**Kwitansi Proyek**) dipisahkan sepenuhnya dari tabel `sales_invoices` (yang dikembalikan murni untuk faktur penjualan barang ritel/dagang dengan bukti barang terjual), serta dilengkapi dengan tabel riwayat addendum kontrak proyek dan tabel kontrak kerja subkontraktor (Hutang Kontrak Pekerjaan).

### A. Pemisahan Domain: `kwitansi` vs `sales_invoices`
- **`sales_invoices` & `sales_invoice_lines`**: Murni untuk modul Penjualan Barang/Jasa Ritel (Trade). Bukti kwitansi pada invoice penjualan barang tidak menambah angka penerimaan baru karena pengakuan piutang/penjualan sudah tercatat melalui invoice penjualan barang terjual.
- **`kwitansi`**: Tabel mandiri (`kode TEXT PRIMARY KEY NOT NULL`, prefix `KWT-[YYMM]-[SEQ]`) khusus untuk penagihan dan penerimaan kontrak pekerjaan proyek (`cost_center REFERENCES cost_centers(kode)` dan `customer_kode REFERENCES customers(kode)`).

### B. Standarisasi Tahapan (`tipe`), Mode Potong DP (`dp_mode`), dan Siklus `DRAFT` -> `POSTED` pada `kwitansi`
1. **4 Tahapan Penagihan (`tipe`):**
   - `'DP'` : Kwitansi Uang Muka Kontrak Proyek.
   - `'TERMIN'` : Kwitansi Progres / Termin Pekerjaan (Termin 1, 2, ..., Pelunasan 100%).
   - `'LANGSUNG'` : Kwitansi Tagihan Sekaligus / Tanpa Termin Bertahap.
   - `'RETENSI'` : Kwitansi Pencairan Jaminan Pemeliharaan (menunjuk `source_kwitansi_kode REFERENCES kwitansi(kode)`).
2. **2 Cara Perhitungan DP terhadap Termin (`dp_mode`):**
   - `'NONE'` : Tanpa potongan DP.
   - `'DP_AMORTISASI'` : DP dipotong proporsional (pro-rata %) pada setiap termin sesuai progres.
   - `'DP_SEBAGAI_TERMIN'` : DP diperlakukan sebagai bagian tahapan termin itu sendiri (memotong langsung nilai tahapan/termin berikutnya).
   - `'CUSTOM_NOMINAL'` : Potongan DP dengan nominal spesifik yang ditentukan dalam batas saldo DP aktif proyek.
3. **Siklus `status IN ('DRAFT', 'POSTED', 'VOID')`:**
   - **`DRAFT` (Kalkulator *Real-Case* Zero-GL):** Menghitung progres (`progres_persen`, `bruto_prestasi_sen`), potongan DP (`dp_potongan_sen`), retensi (`retensi_potongan_sen`), DPP (`dpp_sen`), PPN (`ppn_sen`), dan PPh (`potongan_pph_sen`, `tax_jenis_kode`), serta langsung mengurangi sisa plafon kontrak pada tampilan simulasi proyek, namun **belum membentuk jurnal GL (`journal_kode IS NULL`)**.
   - **`POSTED` (Eksekusi Jurnal & Siklus Uang dengan Bukti Bank):** Saat tagihan dipastikan/dicairkan dengan bukti catatan bank (`bank_account_kode`, `sumber_dana_kode`, dan composite FK `(ref_bank_index, branch_id) REFERENCES bank_statements(index_id, branch_id)`), barulah sistem menerbitkan jurnal GL (`journal_kode`), mencatat buku pembantu pajak (`tax_ledger_entries`), dan mengklaim mutasi rekening koran.

### C. Spesifikasi 4 Tabel Baru `DBV-87` & Konsistensi Nama Kolom
Seluruh 4 tabel baru mematuhi standar penamaan kolom `migrations/runner.py` (tanpa singkatan `tgl_`, boolean wajib `INTEGER NOT NULL DEFAULT 0 CHECK (col IN (0,1))`, nilai uang wajib `INTEGER` dalam satuan sen):

1. **`kwitansi`**:
   - Identitas & Relasi: `kode` (PK), `tanggal`, `cost_center` (FK `cost_centers.kode`), `customer_kode` (FK `customers.kode`), `tipe` (`'DP'|'TERMIN'|'LANGSUNG'|'RETENSI'`), `termin_ke`, `source_kwitansi_kode` (self-FK `kwitansi.kode`).
   - Dokumen & Kontak: `no_ref_eksternal`, `no_bap`, `tanggal_bap`, `kontak_nama`, `kontak_jabatan`, `lokasi`, `keterangan`.
   - Kalkulator Konstruksi & Pajak: `nilai_kontrak_sen`, `progres_persen`, `bruto_prestasi_sen`, `dp_mode`, `dp_potongan_persen`, `dp_potongan_sen`, `retensi_enabled` (0/1), `retensi_persen`, `retensi_potongan_sen`, `is_retensi_claimed` (0/1), `dpp_sen`, `ppn_enabled` (0/1), `tarif_bp`, `ppn_sen`, `no_faktur_pajak`, `tax_jenis_kode` (FK `tax_jenis.kode`), `potongan_pph_sen`, `no_bukti_potong`, `nominal_tagihan_sen` (`CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen)`), `nominal_cair_sen` (`CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)`).
   - Siklus Posting & Bank: `status` (`'DRAFT'|'POSTED'|'VOID'`), `tanggal_cair`, `payment_method_kode` (FK `payment_methods.kode`), `bank_account_kode` (FK `bank_accounts.kode`), `sumber_dana_kode` (FK `sumber_dana.kode`), `ref_bank_index` (composite FK `bank_statements(index_id, branch_id)`), `journal_kode` (FK `journal_header.kode`), `reversal_journal_kode` (FK `journal_header.kode`), `posted_at`, `posted_by`, `void_at`, `void_by`, `void_reason`, `print_count`, `last_printed_at`, serta 8 kolom bayangan + `version`, `is_active`, `is_synced`, `synced_at`, `branch_id`.

2. **`project_contract_addendums`**:
   - Riwayat nilai kontrak awal (`adendum_ke = 0`, `tipe = 'KONTRAK_AWAL'`) dan perubahan kontrak / CCO (`'KERJA_TAMBAH'|'KERJA_KURANG'|'PERPANJANGAN_WAKTU'`) pada proyek (`cost_center REFERENCES cost_centers(kode)`).
   - Kolom utama: `kode` (PK), `cost_center`, `adendum_ke`, `tanggal`, `no_ref_eksternal`, `tipe`, `nominal_perubahan_sen`, `tanggal_selesai_baru`, `keterangan`, `status` (`'DRAFT'|'APPROVED'|'VOID'`), `approved_at`, `approved_by`, `void_at`, `void_by`, `void_reason`, dengan `UNIQUE (cost_center, adendum_ke)`.

3. **`vendor_contracts`**:
   - Master SPK / Kontrak Kerja Subkontraktor & Vendor Borongan sebagai dasar plafon **Hutang Kontrak Pekerjaan**.
   - Kolom utama: `kode` (PK), `tanggal`, `tanggal_mulai`, `tanggal_selesai`, `vendor_kode` (FK `vendors.kode`), `cost_center` (FK `cost_centers.kode`), `rab_item_kode` (FK `rab_item.kode`), `rab_komponen_kode` (FK `rab_komponen.kode`), `coa_kode` (FK `coa.kode`), `no_ref_eksternal`, `uraian`, `keterangan`, `nilai_kontrak_sen` (`> 0`), `dp_persen`, `retensi_enabled` (0/1), `retensi_persen`, `masa_pemeliharaan_hari`, `status` (`'DRAFT'|'AKTIF'|'SELESAI'|'VOID'`).

4. **`vendor_contract_billings`**:
   - Pasangan simetris 1:1 dari tabel `kwitansi` untuk sisi **Hutang Kontrak Pekerjaan** kepada subkontraktor (`vendor_contract_kode REFERENCES vendor_contracts(kode)`, `vendor_kode REFERENCES vendors(kode)`, `cost_center REFERENCES cost_centers(kode)`).
   - Memiliki struktur kolom kalkulator progres, DP (`dp_mode`), retensi (`retensi_enabled`, `is_retensi_claimed`), pajak (`ppn_enabled`, `tax_jenis_kode`, `potongan_pph_sen`), pencairan (`nominal_tagihan_sen`, `nominal_cair_sen`, `tanggal_cair`, `ref_bank_index`), dan siklus `status IN ('DRAFT','POSTED','VOID')` yang 100% seragam dengan tabel `kwitansi`.

---

## 18. Penyelarasan Perilaku Aktual Kolom `DBV-87` Pasca Wave 1A–5D & UI-1A s/d UI-3B (2026-11-26)
> **Penegasan DDL (0 Perubahan Fisik):** Seluruh spesifikasi tabel, kolom, tipe data, `CHECK`, `FOREIGN KEY`, dan indeks pada `migrations/runner.py` **tetap 100% identik dengan edisi `DBV-87`** (tidak ada perubahan DDL sama sekali). Seksi ini hanya menyelaraskan catatan sumber tulis & perilaku operasional runtime pasca penuntasan Sub-Wave `UI-1A` s/d `UI-3B`.

| Tabel & Kolom Fisik (`DBV-87`) | Spesifikasi DDL (`migrations/runner.py`) | Perilaku & Sumber Tulis Operasional Aktual |
|---|---|---|
| `purchase_invoices.nota_fisik_status` & `purchase_invoices.nota_fisik_catatan` | `nota_fisik_status TEXT NOT NULL DEFAULT 'BELUM' CHECK IN ('BELUM','ADA','HILANG')`, `nota_fisik_catatan TEXT` | Terkelola penuh dalam **3 status** (`BELUM`, `ADA`, `HILANG`) pada `PurchaseInvoicesPage.jsx` (`enums.js`: `NOTA_FISIK_STATUS`) dengan default create `'BELUM'`, serta tervalidasi pada endpoint **`POST` (`InvoiceBody` & `InstantCashBody`) dan `PATCH`** di `routes/purchase_api.py` (status `'HILANG'` wajib menyertakan `nota_fisik_catatan` non-kosong; tampil pula di pratinjau/PDF `SlipKlipPreviewModal.jsx` & `PurchaseVoucherPreviewModal.jsx`). |
| `purchase_invoice_lines.nominal_diskon` & `purchase_invoice_lines.rab_komponen_kode` | `nominal_diskon INTEGER DEFAULT 0` (sen), `rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL` | Kedua kolom kini dapat diisi dan disunting penuh langsung dari form UI `PurchaseInvoicesPage.jsx` (`nominal_diskon` dinormalisasi ke sen, tervalidasi tidak melebihi `nominal`; `rab_komponen_kode` tertaut komponen RAB aktif ber-`cost_center` cocok sesuai validasi `Wave 5C` dan ikut dihitung dalam `RabRealizationReportPage.jsx`). |
| `journal_lines.vendor_kode` | `vendor_kode TEXT DEFAULT NULL REFERENCES vendors(kode) ON DELETE RESTRICT` | Kini dapat diisi secara *data-blind* dari antarmuka **`KasKeluarPage.jsx`** dan **`JournalPage.jsx`** (dipandu oleh `validation_engine/rules.py` via `resolve_subledger_coa_rules` agar tervalidasi konsisten dengan aturan `check_subledger` dan tercermin di `CashDocumentPreviewModal.jsx`). |
| `audit_log.new_value` | `new_value TEXT DEFAULT NULL (JSON)` | Selain jejak audit standar, untuk aksi void dokumen O2C (`SalesInvoicesPage.jsx`, `SalesPaymentsPage.jsx`, `CustomerDownPaymentsPage.jsx` via `VoidReasonModal.jsx` & `routes/sales_api.py` / `routes/customer_dp_api.py`) kini menyimpan field **`void_reason`** dalam payload JSON `audit_log.new_value` (paralel dengan pengisian `journal_header.void_reason` dan `inv_movements.void_reason`; kolom fisik khusus pada `sales_invoices`/`payment_in_header` diparkir untuk `DBV-88`). |
| `inv_movements` (Retur Material Proyek: `ref_dokumen`, `jenis`, `cost_center`, `link_01`, `link_02`) | Tabel fisik `inv_movements` & `inv_movement_lines` `DBV-87` (tanpa kolom baru) | Alur **Retur Material Proyek** (`routes/inventory_return_api.py`, prefix kode `'RETURN-'` sesuai `Wave 4B`) kini memiliki antarmuka penuh di **`InventoryProjectReturnsPage.jsx`** (`INV-06` / `M-146`), dengan proteksi *cross-screen void* di `InventoryMovementsPage.jsx` agar dokumen berawalan `'RETURN-'` hanya di-void melalui modul retur proyek. |
