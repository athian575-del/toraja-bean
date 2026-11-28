## CHANGELOG
| DATE_REQUEST | DATE_SOLVED | STATUS | DESCRIPTION |
|--------------|-------------|--------|-------------|
| 2026-11-26   | 2026-11-26  | POLICY & NOTES | Penutup Wave 1A–5D & UI-1A s/d UI-3B (**0 perubahan DDL pada `DBV-87`**): menyelaraskan catatan sumber tulis UI & validasi runtime pada kolom `journal_lines.vendor_kode` (input dari `KasKeluarPage`/`JournalPage`), `audit_log.new_value` (menyimpan `void_reason` pada void O2C), `purchase_invoices.nota_fisik_status`/`nota_fisik_catatan` (3 status penuh + validasi `HILANG` pada POST & PATCH), `purchase_invoice_lines.nominal_diskon`/`rab_komponen_kode` (input UI `PurchaseInvoicesPage`), dan `inv_movements` (retur material proyek `'RETURN-'` terkelola via `InventoryProjectReturnsPage`). Spesifikasi DDL fisik `migrations/runner.py` tidak berubah. |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: Penambahan 4 tabel mandiri (`kwitansi`, `project_contract_addendums`, `vendor_contracts`, `vendor_contract_billings`) untuk memisahkan penuh siklus Kwitansi Proyek (DP, Termin, Langsung, Retensi) dari `sales_invoices` (modul penjualan barang), mendukung mode kalkulator real-case `DRAFT` (Zero-GL) -> `POSTED` (dengan bukti `ref_bank_index`), serta mengakomodasi riwayat Addendum CCO Proyek dan Hutang Kontrak Pekerjaan Subkontraktor. |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: Standarisasi Siklus Transaksi Kasbon (DRAFT -> POSTED) & Audit Trail — Standarisasi siklus transaksi kasbon dengan penambahan status (CHECK IN ('DRAFT','APPROVED','POSTED','LUNAS','VOID') DEFAULT 'DRAFT'), audit trail (approved_at/by, posted_at/by, void_at/by/reason), no_ref_eksternal, optimistic locking (version), anchor_1/2, bank_account_kode, sumber_dana_kode, link_02, print_count, last_printed_at, dan composite FK ref_bank_index ke bank_statements. Sinkronisasi definisi tabel petty_cash (pensiunnya alias link_01). |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: PO-Invoice Soft-Link — penambahan `purchase_invoices.po_kode` (TEXT, DEFAULT NULL, REFERENCES purchase_orders(kode) ON DELETE SET NULL) sebagai rujukan PO opsional pada invoice untuk validasi struktural dan pelacakan varian RAB→PO→Invoice. Perbaikan FK `purchase_invoices.location_kode` dari `DEFAULT ''` menjadi `DEFAULT NULL REFERENCES inv_locations(kode)` (keselarasan dengan pola tabel aset dan inv). Penyelarasan version core ke DBV-87. Database aktif tidak dimigrasikan (kontrak Selalu DB Baru). |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: Single Foundation Hardening — Composite primary key `(periode, branch_id)` pada `period_lock`, penambahan tabel `inv_valuation_balances`, `period_close_exceptions` (dengan CHECK pair constraint dan kolom audit revoke), serta `annual_closings` dengan `journal_2_disposition`. Penyelarasan version core ke DBV-87. |
| 2026-11-12   | 2026-11-12  | POLICY | Runner dibekukan penuh. Pemakaian kolom ekspansi tidak mengizinkan perubahan `migrations/runner.py`; setiap alias wajib dibuktikan bebas dan didokumentasikan pada source pemakai, `DATABASE_DICTIONARY.md`, serta tabel terkait di dokumen ini. Remediasi database produksi dipisahkan dari perbaikan aplikasi dan hanya boleh melalui script mandiri setelah sign-off. |
| 2026-11-12   | 2026-11-12  | SOLVED | Tech-Debt Resolution (DBV-87): Refactored `saldo_awal` table dari kolom tunggal `saldo` menjadi `debit` dan `kredit` (Double-entry). Menambahkan FK `REFERENCES coa(kode) ON DELETE SET NULL` pada `bank_statements.coa_lawan`. |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87 integrity hardening: explicit `NOT NULL` pada text semantic PK; branch-safe `bank_statement_imports`; penambahan `kasbon.ref_bank_index`; FK opsional COA/cost-center/discount; normalisasi `ahs_coa_mapping_lines`; `jumlah_hari_pajak REAL`; metadata versi konsisten. Database aktif tidak dimigrasikan. |
| 2026-11-12   | 2026-11-12  | SOLVED | Pre-Lock DDL Hardening (DBV-87): Resolusi pelanggaran *Semantic Key* lintas-domain pada `payment_out_header` dan `payment_in_header` dengan mengubah `bank_account_id` (INTEGER) menjadi `bank_account_kode` (TEXT). Memperbaiki *silent data loss* kritis pada `payment_in_header`. Normalisasi parameter *seed functions*. |
| 2026-11-12   | 2026-11-12  | SOLVED | SINKRONISASI DOKUMENTASI TOTAL: Penulisan ulang seluruh definisi tabel agar 100% selaras dengan `runner.py` (DBV-87). Memperbaiki ~50+ ketidakselarasan: PK/FK lama (Semantic Key migration), kolom phantom, kolom hilang, dan 24 tabel baru yang belum terdokumentasi. Menghapus 3 tabel yang sudah tidak ada (`payments`, `rab_header`, `rab_lines`). |
| 2026-11-12   | 2026-11-12  | SOLVED | Laporan Solusi Audit Eksternal (DBV-87): Peningkatan integritas sistem dan kepatuhan akuntansi secara menyeluruh. DDL diperketat: ON DELETE CASCADE dihapus dari seluruh tabel transaksi finansial (journal_lines, gaji_lines, upah_lines, payment_out_lines, dll) dan diganti menjadi RESTRICT. Referensi entitas di GL (customer_kode, vendor_kode) diubah dari SET NULL ke RESTRICT. Presisi mata uang: Kolom `kurs` pada tabel invoice dan payment diubah dari tipe `REAL` (floating point) menjadi `TEXT` untuk menghindari _loss of precision_. |
| 2026-11-12   | 2026-11-12  | SOLVED | Semantic Key Migration (DBV-87): Eliminasi total `INTEGER PRIMARY KEY AUTOINCREMENT` dari seluruh tabel transaksi (journal, inventory_movements, payroll, petty_cash, kasbon). Penerapan Semantic Key (`kode`) untuk Header dan Composite Key (`header_kode`, `id`) untuk Lines. **Pengecualian**: `petty_cash` dan `bank_statements` tetap menggunakan `index_id` sebagai PK (bukan `kode`). Termasuk pembaruan routing API dan Service layer untuk membuang ketergantungan `id` (int). |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: Eksekusi 7 Sisa Pelanggaran Lintas-Domain (_id vs _kode) — Mengonversi pic_employee_id, mandor_worker_id, worker_id, dan item_id menjadi _kode pada tabel branches, labor_groups, labor_members, purchase_order_lines, purchase_invoice_lines, rab_ahs_komponen, dan rab_komponen. (RC29-v9 / DBV-87) |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: RAB Integration & Schema Fix — Injeksi `rab_komponen_kode` dan `rab_ref_meta` ke `purchase_orders`, `purchase_invoices`, `petty_cash_lines`, dan `inv_movement_lines`. Menambahkan `inv_item_kode` pada `rab_komponen` & `rab_ahs_komponen`. Memperbaiki `source_worker_id` menjadi `source_worker_kode` di `rab_komponen` sesuai kontrak `_kode`. (RC29-v9 / DBV-87) |
| 2026-11-12   | 2026-11-12  | SOLVED | Node Delegation & Security — Added branch_id to petty_cash, purchase_orders, sales_orders, payments, receipts. Documented SQLCipher architecture. |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87: The _id vs _kode Contract Fixes — Migrated employee_id to employee_kode and member_id to worker_kode across bank_statements, bank_statement_lines, kasbon, petty_cash, gaji_lines, gaji_mingguan_lines, and journal_lines to ensure cross-domain referential integrity. |
| 2026-11-12   | 2026-11-12  | SOLVED | DBV-87 Single Foundation (No Patching) — Memastikan seluruh tabel transaksi pajak dan upah (`personnel_tax_profiles`, `payroll_ytd_balances`, `payroll_pph21_results`) dan seluruh DDL di-rekonstruksi murni dari nol (CREATE) sebagai Single Foundation. ALTER TABLE tidak diizinkan. |

---

# MASTER DATABASE MAP: coffee.co GL (Single Foundation)

Dokumen ini adalah peta turunan dari sumber kebenaran fisik tunggal `migrations/runner.py`. Integritas struktur dipantau secara otomatis oleh modul **SAI (Structural Integrity Auditor)**.

**DOKTRIN ABSOLUT: SINGLE FOUNDATION (1X BANGUN)**
Seluruh DDL di `migrations/runner.py` bersifat *Full Blueprint* (CREATE dari awal). **TIDAK ADA skrip ALTER atau patching secara inkremental (berjenjang).** Segala perubahan struktur direkonstruksi penuh pada file tersebut untuk memastikan *state* yang bersih dan meminimalisir korupsi database.

**STATUS PRODUKSI: RUNNER FROZEN.** Untuk pekerjaan perbaikan aplikasi produksi saat ini, `migrations/runner.py` tidak boleh diubah, termasuk DDL, seed, whitespace, maupun komentar. Kolom ekspansi yang sudah tersedia hanya boleh dipakai setelah memenuhi kontrak pembuktian dan registry pada `docs/DATABASE_DICTIONARY.md`. Komentar dokumentasi wajib ditempatkan dekat query read/write pada source aplikasi; peta semantiknya wajib diperbarui pada baris tabel terkait di dokumen ini. Perbaikan data pada file database produksi bukan bagian dari patch aplikasi dan hanya boleh dijalankan kemudian melalui script mandiri yang diotorisasi terpisah.

## Data Type Legend
- **INTEGER**: Whole numbers, used for IDs, boolean flags (0/1), dan **semua nilai moneter (sen)**. Kontrak global: 1 rupiah = 100 sen, disimpan sebagai integer bulat. **Tidak ada pengecualian.**
- **TEXT**: Strings, used for codes, names, dates (ISO 8601 — format `YYYY-MM-DD`), and notes.
- **REAL**: Floating-point. **Dilarang keras untuk kolom moneter.** Hanya untuk nilai non-keuangan murni seperti `hari_kerja`, `koefisien`, `qty`.

> **Kontrak Global Moneter:** Konversi nilai moneter (sen ↔ Decimal rupiah) ditangani oleh `core/money.py` — bukan oleh driver database. Tidak ada `register_adapter` atau `register_converter` di layer DB. Setiap kolom yang menyimpan uang dalam bentuk `REAL` adalah bug arsitektur — harus dilaporkan dan diperbaiki.

## 🏗️ Architecture Guardrail: The `_id` vs `_kode` Contract

Ini adalah aturan fundamental **Cross-Domain Reference** di dalam sistem coffee.co GL untuk membedakan Primary Key internal dengan Identifier Bisnis. Jika Anda melanggar ini, laporan Buku Besar dan modul operasional **pasti akan rusak/terputus**.

### 1. Kapan Menggunakan `_id` (INTEGER)?
Kolom berakhiran `_id` (seperti `category_id`, `asset_id`, `group_id`) **HANYA BOLEH** digunakan untuk **Relasi Parent-Child Internal** di dalam satu domain yang sama.
- **Tujuan:** Menghubungkan tabel Header dan Lines di dalam satu domain/modul yang sama (contoh: `fixed_assets.category_id` → `asset_categories(id)`).
- **Sifat:** Bersifat lokal, tidak keluar dari modulnya, dan nilainya berupa `INTEGER AUTOINCREMENT`.

### 2. Kapan Menggunakan `_kode` (TEXT)?
Kolom berakhiran `_kode` (seperti `employee_kode`, `worker_kode`, `coa_kode`, `vendor_kode`, `customer_kode`) **WAJIB** digunakan untuk **Relasi Lintas Modul (Cross-Domain)**, terutama yang masuk ke ranah **General Ledger / Jurnal**.
- **Tujuan:** Mengaitkan transaksi (Kasbon, Payroll, Bank) ke Master Data secara absolut.
- **Sifat:** Bersifat global (TEXT), menggunakan *hyphen format* (contoh: `"EMP-01"`, `"TKG-05"`).
- **Alasan Historis:** Jika kantor cabang dan kantor pusat melakukan sinkronisasi database, urutan *auto-increment* (`id=5`) di Cabang A bisa jadi adalah pegawai yang berbeda dengan `id=5` di Cabang B. Namun kode `"EMP-01"` pasti merujuk pada entitas yang sama.

**⚠️ FATAL WARNING:** Jangan pernah memasukkan nilai `employee_id` ke dalam kolom atau variabel `employee_kode`. Ini akan memicu *Silent Data Corruption*.

### 3. Multi-Branch Architecture (DBV-87)
- **`branch_id` Constraint**: `branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id)` ditambahkan pada ~40+ tabel.
- **`link_01` / `link_02` / `anchor_1` / `anchor_2`**: Metadata kolom ekstensi `TEXT DEFAULT NULL` pada tabel transaksional dan master yang memilikinya. Nama generik tidak berarti bebas; pemakaian dan status alokasinya wajib dibaca pada tabel terkait serta registry resmi di `DATABASE_DICTIONARY.md`.


### 4. Semantic Key Architecture (DBV-87)
- **Header Transaksi:** Selalu `kode TEXT PRIMARY KEY`. Kode berasal dari nomor dokumen (contoh: `JRN-2606-001`, `INV-2606-001`).
- **Lines (Anak):** Composite Key `(header_kode, id)` di mana `id` adalah nomor urut baris (1, 2, 3), BUKAN auto-increment global.
- **Referensi Lintas-Tabel:** Wajib menyertakan dua kolom: `(header_kode, line_id)`.

---

## 🔐 Storage Engine: SQLCipher Encryption

Untuk melindungi data offline di Edge Node (Cabang), sistem mendukung enkripsi fisik file SQLite (.db) menggunakan **SQLCipher**. Koneksi database diinisialisasi melalui core/db_adapter.py.

---

## 1. System Domain

### Table: `schema_version`
Tracks database schema migrations.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `version` | INTEGER | PRIMARY KEY |
| `applied_at` | TEXT | NOT NULL, DEFAULT CURRENT_TIMESTAMP |
| `notes` | TEXT | DEFAULT '' |

### Table: `branches`
Pusat pengaturan Node / Cabang.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `branch_id` | INTEGER | PRIMARY KEY. `CHECK (branch_id = 0 OR (branch_id BETWEEN 10000 AND 99999))` |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `alamat` | TEXT | DEFAULT '' |
| `kota` | TEXT | DEFAULT '' |
| `telp` | TEXT | DEFAULT '' |
| `hp` | TEXT | DEFAULT '' |
| `pic_employee_kode` | TEXT | REFERENCES employees(kode) ON DELETE SET NULL |
| `zona_waktu` | TEXT | DEFAULT 'Asia/Jakarta' |
| `keterangan` | TEXT | DEFAULT '' |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

### Table: `users`
Authentication and user roles.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `username` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `email` | TEXT | DEFAULT '' |
| `password_hash` | TEXT | DEFAULT '' |
| `role` | TEXT | DEFAULT 'viewer' |
| `is_active` | INTEGER | DEFAULT 1 |
| `jumlah_gagal_login` | INTEGER | DEFAULT 0 |
| `tanggal_kunci_berakhir` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `last_login` | TEXT | DEFAULT '' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `access_scope` | TEXT | DEFAULT 'LOCAL' CHECK IN ('LOCAL','GLOBAL') |

### Table: `settings`
Global application configurations.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `key` | TEXT | PRIMARY KEY |
| `value` | TEXT | NOT NULL, DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

### Table: `numbering_rules`
Auto-generation rules for document numbers.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `entity_name` | TEXT | UNIQUE NOT NULL |
| `label` | TEXT | NOT NULL, DEFAULT '' |
| `prefix` | TEXT | NOT NULL |
| `sequence_padding` | INTEGER | DEFAULT 3 |
| `period_type` | TEXT | 'daily', 'monthly', 'none' |
| `table_name` | TEXT | For uniqueness scan |
| `column_name` | TEXT | For uniqueness scan |
| `current_sequence` | INTEGER | DEFAULT 0 |
| `last_period` | TEXT | DEFAULT '' |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

### Table: `module_registry`
Registry semua modul yang bisa dikontrol permission-nya.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `module_key` | TEXT | PRIMARY KEY |
| `label` | TEXT | NOT NULL |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `action_registry`
Registry semua action khusus lintas modul.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `action_key` | TEXT | PRIMARY KEY |
| `label` | TEXT | NOT NULL |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `user_permissions`
Permission per user per modul per branch — Lapis 2 Permission System.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `user_id` | INTEGER | REFERENCES users(id) ON DELETE CASCADE |
| `module_key` | TEXT | REFERENCES module_registry(module_key) ON DELETE CASCADE |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `can_view` | INTEGER | DEFAULT 0 |
| `can_create` | INTEGER | DEFAULT 0 |
| `can_edit` | INTEGER | DEFAULT 0 |
| `can_delete` | INTEGER | DEFAULT 0 |
| `can_post` | INTEGER | DEFAULT 0 |
| `can_void` | INTEGER | DEFAULT 0 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

UNIQUE constraint: `(user_id, module_key, branch_id)`

### Table: `permission_actions`
Hak atas tindakan khusus lintas modul — Lapis 3 Permission System.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `user_id` | INTEGER | REFERENCES users(id) ON DELETE CASCADE |
| `action_key` | TEXT | REFERENCES action_registry(action_key) ON DELETE CASCADE |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `granted_by` | TEXT | NOT NULL |
| `granted_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `revoked_at` | TEXT | DEFAULT '' |
| `revoked_by` | TEXT | DEFAULT '' |

UNIQUE constraint: `(user_id, action_key, branch_id)`

### Table: `period_lock`
Kontrol tutup buku per periode.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `periode` | TEXT | PRIMARY KEY (format YYYY-MM) |
| `status` | TEXT | DEFAULT 'OPEN' CHECK IN ('OPEN','PENDING_APPROVAL','LOCKED') |
| `locked_by` | TEXT | DEFAULT '' |
| `locked_at` | TEXT | DEFAULT '' |
| `approved_by` | TEXT | DEFAULT '' |
| `approved_at` | TEXT | DEFAULT '' |
| `unlocked_by` | TEXT | DEFAULT '' |
| `unlocked_at` | TEXT | DEFAULT '' |
| `unlock_reason` | TEXT | DEFAULT '' |
| `notes` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `personnel_types`
Tipe personel untuk mapping kasbon.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `label` | TEXT | NOT NULL |
| `settings_key_kasbon` | TEXT | NOT NULL |

### Table: `payment_methods`
Metode pembayaran standar.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `label` | TEXT | NOT NULL |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `akun_debet_default` | TEXT | DEFAULT '' |
| `akun_kredit_default` | TEXT | DEFAULT '' |
| `is_non_cash` | INTEGER | NOT NULL DEFAULT 0 |
| `default_coa_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |

**Kontrak workflow `is_non_cash`:** nilai `1` menandai metode internal settlement
yang tidak membuat mutasi rekening bank/kas baru pada event payment-out. Nilai
ini tidak mengubah klasifikasi COA. `POTONG_DP` dan `KAS_KECIL` wajib bernilai
`1`; default COA keduanya kosong karena posting ditentukan oleh setting domain.
Backend purchase payment memvalidasi kontrak ini dan menolak master yang tidak
konsisten sebelum write transaksi.

### Table: `payment_terms`
Ketentuan pembayaran standar.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `hari_jatuh_tempo` | INTEGER | NOT NULL DEFAULT 0 |

### Table: `idempotency_keys`
Infrastruktur teknis API.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `key` | TEXT | PRIMARY KEY |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `response_body` | TEXT | DEFAULT '' |
| `status_code` | INTEGER | DEFAULT 200 |

### Table: `merge_logs`
Log sinkronisasi data antar cabang.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `source_branch_id` | INTEGER | NOT NULL |
| `target_branch_id` | INTEGER | NOT NULL |
| `sync_date` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `last_sync_at` | TEXT | NOT NULL |
| `status` | TEXT | NOT NULL |
| `total_inserted` | INTEGER | DEFAULT 0 |
| `error_message` | TEXT | DEFAULT '' |

---

## 2. General Ledger (GL) Domain

### Table: `coa_format`
Konfigurasi format kode COA — diset sekali di awal, lalu dikunci.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY — selalu 1 |
| `category_length` | INTEGER | NOT NULL |
| `parent_length` | INTEGER | NOT NULL |
| `child_length` | INTEGER | NOT NULL |
| `is_locked` | INTEGER | DEFAULT 0 |
| `locked_at` | TEXT | DEFAULT '' |
| `locked_by` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `coa_categories`
Kategori utama COA. Read-only — seed data dikontrol sistem.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `normal_balance` | TEXT | NOT NULL CHECK IN ('D','K') |
| `report_type` | TEXT | NOT NULL CHECK IN ('BS','PL') |
| `urutan` | INTEGER | DEFAULT 0 |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `coa`
Chart of Accounts with hirarki eksplisit via `parent_id`.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `category_id` | INTEGER | NOT NULL REFERENCES coa_categories(id) |
| `parent_id` | INTEGER | DEFAULT NULL REFERENCES coa(id) |
| `is_leaf` | INTEGER | DEFAULT 1 |
| `is_contra` | INTEGER | NOT NULL DEFAULT 0 |
| `is_active` | INTEGER | DEFAULT 1 |
| `keterangan` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `cost_centers`
Projects or departments for expense/revenue tracking.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `nama` | TEXT | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `status` | TEXT | DEFAULT 'Aktif' |
| `tgl_mulai` | TEXT | DEFAULT '' |
| `tgl_selesai` | TEXT | DEFAULT '' |
| `nilai_kontrak` | INTEGER | DEFAULT 0 (sen) |
| `tipe` | TEXT | DEFAULT '' |
| `customer_kode` | TEXT | DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL |
| `lokasi` | TEXT | DEFAULT '' |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `journal_header`
Main ledger entry headers. **Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY — Nomor dokumen jurnal |
| `tanggal` | TEXT | NOT NULL |
| `modul` | TEXT | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `is_void` | INTEGER | DEFAULT 0 |
| `void_at` | TEXT | DEFAULT '' |
| `void_by` | TEXT | DEFAULT '' |
| `void_reason` | TEXT | DEFAULT '' |
| `approved_by` | TEXT | DEFAULT '' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |
| `source_type` | TEXT | DEFAULT '' — Traceability origin (e.g., 'kasbon', 'petty_cash') |
| `source_kode` | TEXT | DEFAULT '' — Semantic Key dokumen asal |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `no_ref_eksternal` | TEXT | NOT NULL DEFAULT '' |
| `reversal_of_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) |

Indexes: `idx_jh_tgl(tanggal)`, `idx_jh_source UNIQUE (source_type, source_kode) WHERE source_type != ''`, `idx_jh_ext_ref UNIQUE (no_ref_eksternal) WHERE no_ref_eksternal != ''`

### Table: `journal_lines`
Double-entry lines for journals. **Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL — Nomor urut baris (1, 2, 3...) |
| `coa_kode` | TEXT | NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `debit` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `kredit` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | DEFAULT '' |
| `cost_center` | TEXT | DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT |
| `customer_kode` | TEXT | DEFAULT NULL REFERENCES customers(kode) ON DELETE RESTRICT |
| `vendor_kode` | TEXT | DEFAULT NULL REFERENCES vendors(kode) ON DELETE RESTRICT (dapat diisi *data-blind* dari UI `KasKeluarPage` & `JournalPage` sesuai `validation_engine/rules.py`) |
| `employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) ON DELETE RESTRICT |
| `worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) ON DELETE RESTRICT |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(header_kode, id)`

### Table: `audit_log`
Centralized change tracking.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `table_name` | TEXT | NOT NULL |
| `record_id` | TEXT | NOT NULL |
| `action` | TEXT | NOT NULL CHECK IN ('INSERT','UPDATE','DELETE') |
| `old_value` | TEXT | DEFAULT NULL (JSON) |
| `new_value` | TEXT | DEFAULT NULL (JSON; ikut menyimpan `void_reason` untuk aksi void dokumen O2C) |
| `user` | TEXT | NOT NULL DEFAULT 'system' |
| `timestamp` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `saldo_awal`
Starting balances for accounts per period.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `coa_kode` | TEXT | PK Part 1, REFERENCES coa(kode) ON DELETE RESTRICT |
| `periode` | TEXT | PK Part 2 (format YYYY-MM) |
| `debit` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `kredit` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(coa_kode, periode)`

---

## 3. Master Data

### Table: `vendors`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `nama` | TEXT | NOT NULL |
| `kontak_nama` | TEXT | DEFAULT '' |
| `kontak_jabatan` | TEXT | DEFAULT '' |
| `alamat` | TEXT | DEFAULT '' |
| `kota` | TEXT | DEFAULT '' — E-Faktur/E-Bupot DJP Compliance |
| `provinsi` | TEXT | DEFAULT '' — E-Faktur/E-Bupot DJP Compliance |
| `kode_pos` | TEXT | DEFAULT '' — E-Faktur/E-Bupot DJP Compliance |
| `npwp` | TEXT | DEFAULT '' |
| `no_telp` | TEXT | DEFAULT '' |
| `email` | TEXT | DEFAULT '' |
| `payment_term_kode` | TEXT | DEFAULT NULL REFERENCES payment_terms(kode) |
| `nominal_limit_kredit` | INTEGER | DEFAULT 0 (sen) |
| `bank_nama` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `bank_rekening` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `bank_atas_nama` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `default_coa_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL |
| `is_pkp` | INTEGER | NOT NULL DEFAULT 0 |
| `default_wht_jenis` | TEXT | DEFAULT '' — Referensi tax_jenis.kode |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `customers`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `nama` | TEXT | NOT NULL |
| `kontak_nama` | TEXT | DEFAULT '' |
| `kontak_jabatan` | TEXT | DEFAULT '' |
| `alamat` | TEXT | DEFAULT '' |
| `kota` | TEXT | DEFAULT '' — E-Faktur DJP Compliance |
| `provinsi` | TEXT | DEFAULT '' — E-Faktur DJP Compliance |
| `kode_pos` | TEXT | DEFAULT '' — E-Faktur DJP Compliance |
| `npwp` | TEXT | DEFAULT '' |
| `no_telp` | TEXT | DEFAULT '' |
| `email` | TEXT | DEFAULT '' |
| `payment_term_kode` | TEXT | DEFAULT NULL REFERENCES payment_terms(kode) |
| `nominal_limit_kredit` | INTEGER | DEFAULT 0 (sen) |
| `bank_nama` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `bank_rekening` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `bank_atas_nama` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `default_coa_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL |
| `is_pkp` | INTEGER | NOT NULL DEFAULT 0 |
| `default_wht_jenis` | TEXT | DEFAULT '' |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `master_banks`
Daftar bank nasional (referensi global).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `nama` | TEXT | NOT NULL |
| `swift_code` | TEXT | DEFAULT '' |

### Table: `vendor_bank_accounts`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `vendor_kode` | TEXT | NOT NULL REFERENCES vendors(kode) ON DELETE CASCADE |
| `bank_kode` | TEXT | NOT NULL REFERENCES master_banks(kode) |
| `nomor_rekening` | TEXT | NOT NULL |
| `atas_nama` | TEXT | NOT NULL |
| `is_primary` | INTEGER | DEFAULT 0 |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `customer_bank_accounts`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `customer_kode` | TEXT | NOT NULL REFERENCES customers(kode) ON DELETE CASCADE |
| `bank_kode` | TEXT | NOT NULL REFERENCES master_banks(kode) |
| `nomor_rekening` | TEXT | NOT NULL |
| `atas_nama` | TEXT | NOT NULL |
| `is_primary` | INTEGER | DEFAULT 0 |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `employee_bank_accounts`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `employee_kode` | TEXT | NOT NULL REFERENCES employees(kode) ON DELETE CASCADE |
| `bank_kode` | TEXT | NOT NULL REFERENCES master_banks(kode) |
| `nomor_rekening` | TEXT | NOT NULL |
| `atas_nama` | TEXT | NOT NULL |
| `is_primary` | INTEGER | DEFAULT 0 |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `worker_bank_accounts`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `worker_kode` | TEXT | NOT NULL REFERENCES workers(kode) ON DELETE CASCADE |
| `bank_kode` | TEXT | NOT NULL REFERENCES master_banks(kode) |
| `nomor_rekening` | TEXT | NOT NULL |
| `atas_nama` | TEXT | NOT NULL |
| `is_primary` | INTEGER | DEFAULT 0 |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_02` | TEXT | DEFAULT NULL |

---

## 4. Banking Domain

### Table: `bank_accounts`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `bank_nama` | TEXT | NOT NULL |
| `no_rekening` | TEXT | NOT NULL |
| `nama_rekening` | TEXT | NOT NULL |
| `coa_kode` | TEXT | NOT NULL |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `bank_statements`
Bank mutation records. **Semantic Key: `index_id TEXT PRIMARY KEY NOT NULL`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `index_id` | TEXT | PRIMARY KEY NOT NULL |
| `account_id` | INTEGER | NOT NULL; composite FK bersama `branch_id` ke bank_accounts |
| `tanggal` | TEXT | NOT NULL |
| `keterangan` | TEXT | NOT NULL |
| `nama_pihak` | TEXT | DEFAULT '' |
| `nominal` | INTEGER | NOT NULL (sen) |
| `arah` | TEXT | NOT NULL CHECK IN ('DB','CR') |
| `saldo_setelah` | INTEGER | NOT NULL (sen) |
| `tipe_transaksi` | TEXT | DEFAULT '' |
| `coa_lawan` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL |
| `cost_center` | TEXT | DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL |
| `ref_module` | TEXT | DEFAULT '' |
| `ref_kode` | TEXT | DEFAULT '' |
| `flag_export` | INTEGER | DEFAULT 0 |
| `flag_reviewed` | INTEGER | DEFAULT 0 |
| `status` | TEXT | DEFAULT 'STAGING' |
| `periode` | TEXT | NOT NULL |
| `content_hash` | TEXT | DEFAULT '' |
| `customer_kode` | TEXT | DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL |
| `vendor_kode` | TEXT | DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL |
| `employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL |
| `worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL |
| `approved_by` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `reviewed_at` | TEXT | DEFAULT '' |
| `reviewed_by` | TEXT | DEFAULT '' |
| `posted_at` | TEXT | DEFAULT '' |
| `posted_by` | TEXT | DEFAULT '' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |
| `version` | INTEGER | NOT NULL DEFAULT 1 — Optimistic locking |

### Table: `bank_statement_lines`
Split/multi-account allocations. **Composite Key: `(statement_index_id, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `statement_index_id` | TEXT | NOT NULL REFERENCES bank_statements(index_id) ON DELETE CASCADE |
| `id` | INTEGER | NOT NULL |
| `index_id` | TEXT | NOT NULL; UNIQUE bersama `branch_id` |
| `coa_kode` | TEXT | NOT NULL |
| `cost_center` | TEXT | DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL |
| `nominal` | INTEGER | NOT NULL (sen) |
| `arah` | TEXT | NOT NULL CHECK IN ('DB','CR') |
| `keterangan` | TEXT | DEFAULT '' |
| `ref_internal` | TEXT | DEFAULT '' |
| `customer_kode` | TEXT | DEFAULT NULL REFERENCES customers(kode) ON DELETE SET NULL |
| `vendor_kode` | TEXT | DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL |
| `employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL |
| `worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL |
| `is_void` | INTEGER | NOT NULL DEFAULT 0 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(statement_index_id, id)`

### Table: `bank_statement_imports`
Log import file mutasi bank.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL; wajib diisi repository (`BSI-*`) |
| `account_id` | INTEGER | NOT NULL; composite FK bersama `branch_id` ke bank_accounts |
| `filename` | TEXT | NOT NULL |
| `periode_awal` | TEXT | NOT NULL |
| `periode_akhir` | TEXT | NOT NULL |
| `saldo_awal_val` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `saldo_akhir_val` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `total_db` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `total_cr` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `jumlah_baris` | INTEGER | NOT NULL DEFAULT 0 |
| `baris_baru` | INTEGER | NOT NULL DEFAULT 0 |
| `baris_skip` | INTEGER | NOT NULL DEFAULT 0 |
| `validasi_ok` | INTEGER | NOT NULL DEFAULT 0 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

FK: `(account_id, branch_id) REFERENCES bank_accounts(id, branch_id) ON DELETE RESTRICT`

### Table: `bank_reconciliation_lines`
Reconciliation engine. **Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `coa_kode` | TEXT | NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `tanggal` | TEXT | NOT NULL |
| `keterangan_bank` | TEXT | NOT NULL DEFAULT '' |
| `tipe_mutasi` | TEXT | NOT NULL CHECK IN ('IN','OUT') |
| `nominal` | INTEGER | NOT NULL (sen) |
| `is_reconciled` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `matched_journal_kode` | TEXT | DEFAULT NULL |
| `matched_journal_line_id` | INTEGER | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `bsl_statement_index_id` | TEXT | DEFAULT NULL |
| `bsl_id` | INTEGER | DEFAULT NULL |

FK: `(matched_journal_kode, matched_journal_line_id) REFERENCES journal_lines(header_kode, id) ON DELETE SET NULL`
FK: `(bsl_statement_index_id, bsl_id) REFERENCES bank_statement_lines(statement_index_id, id) ON DELETE SET NULL`

---

## 5. Payroll & Labor Domain

### Table: `employees`
Fixed monthly staff.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE |
| `nama` | TEXT | NOT NULL |
| `jabatan` | TEXT | DEFAULT '' |
| `divisi` | TEXT | DEFAULT '' |
| `no_ktp` | TEXT | DEFAULT '' |
| `npwp` | TEXT | DEFAULT '' |
| `npwp_ada` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `no_telp` | TEXT | DEFAULT '' |
| `kontak_darurat_nama` | TEXT | DEFAULT '' |
| `kontak_darurat_telp` | TEXT | DEFAULT '' |
| `golongan_darah` | TEXT | DEFAULT '' |
| `email` | TEXT | DEFAULT NULL |
| `alamat` | TEXT | DEFAULT '' |
| `kota` | TEXT | DEFAULT '' — Bukti Potong PPh 21 Compliance |
| `provinsi` | TEXT | DEFAULT '' — Bukti Potong PPh 21 Compliance |
| `kode_pos` | TEXT | DEFAULT '' — Bukti Potong PPh 21 Compliance |
| `foto_ktp` | TEXT | DEFAULT '' |
| `jenis_pegawai` | TEXT | DEFAULT NULL CHECK IN ('Tetap','Tidak Tetap') |
| `status_ptkp` | TEXT | DEFAULT NULL |
| `gaji_pokok` | INTEGER | DEFAULT 0 (sen) |
| `tunj_jabatan_standar` | INTEGER | DEFAULT 0 (sen) |
| `tunj_transport_standar` | INTEGER | DEFAULT 0 (sen) |
| `tunj_makan_standar` | INTEGER | DEFAULT 0 (sen) |
| `tgl_masuk` | TEXT | DEFAULT NULL |
| `status` | TEXT | NOT NULL DEFAULT 'Aktif' CHECK IN ('Aktif','Non-Aktif') |
| `ikut_bpjs_kes` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `no_bpjs_kes` | TEXT | DEFAULT NULL |
| `ikut_bpjs_tk` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `no_bpjs_tk` | TEXT | DEFAULT NULL |
| `is_active` | INTEGER | DEFAULT 1 |
| `tgl_lahir` | TEXT | DEFAULT NULL |
| `tgl_keluar` | TEXT | DEFAULT NULL |
| `alasan_keluar` | TEXT | DEFAULT '' |
| `bank_nama` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `bank_rekening` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `bank_atas_nama` | TEXT | DEFAULT '' — TO BE DEPRECATED |
| `coa_beban_gaji_kode` | TEXT | DEFAULT NULL |
| `coa_hutang_gaji_kode` | TEXT | DEFAULT NULL |
| `coa_kasbon_kode` | TEXT | DEFAULT NULL |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `kat_emp` | TEXT | DEFAULT 'EMPLOYEE' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `workers`
Daily/project labor (tukang).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `keahlian` | TEXT | DEFAULT '' |
| `no_ktp` | TEXT | DEFAULT '' |
| `npwp` | TEXT | DEFAULT '' |
| `npwp_ada` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `no_telp` | TEXT | DEFAULT '' |
| `alamat` | TEXT | DEFAULT '' |
| `kota` | TEXT | DEFAULT '' — Bukti Potong Compliance |
| `provinsi` | TEXT | DEFAULT '' — Bukti Potong Compliance |
| `kode_pos` | TEXT | DEFAULT '' — Bukti Potong Compliance |
| `tgl_lahir` | TEXT | DEFAULT NULL |
| `tgl_masuk` | TEXT | DEFAULT NULL |
| `tgl_keluar` | TEXT | DEFAULT NULL |
| `alasan_keluar` | TEXT | DEFAULT '' |
| `status` | TEXT | NOT NULL DEFAULT 'Aktif' CHECK IN ('Aktif','Non-Aktif') |
| `jenis_pegawai` | TEXT | NOT NULL DEFAULT 'Harian' CHECK IN ('Tetap','Tidak Tetap','Harian') |
| `status_ptkp` | TEXT | DEFAULT NULL |
| `ikut_bpjs_kes` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `no_bpjs_kes` | TEXT | DEFAULT NULL |
| `ikut_bpjs_tk` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `no_bpjs_tk` | TEXT | DEFAULT NULL |
| `bank_nama` | TEXT | DEFAULT '' |
| `bank_rekening` | TEXT | DEFAULT '' |
| `bank_atas_nama` | TEXT | DEFAULT '' |
| `upah_harian` | INTEGER | DEFAULT 0 (sen) |
| `uang_makan_harian` | INTEGER | DEFAULT 0 (sen) |
| `upah_lembur_jam` | INTEGER | DEFAULT 0 (sen) |
| `foto_ktp` | TEXT | DEFAULT '' |
| `nama_kontak_darurat` | TEXT | DEFAULT '' |
| `telp_kontak_darurat` | TEXT | DEFAULT '' |
| `is_active` | INTEGER | DEFAULT 1 |
| `coa_beban_gaji_kode` | TEXT | DEFAULT NULL |
| `coa_hutang_gaji_kode` | TEXT | DEFAULT NULL |
| `coa_kasbon_kode` | TEXT | DEFAULT NULL |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `kat_emp` | TEXT | DEFAULT 'WORKER' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `labor_groups`
Grup borongan/pekerja untuk pengelompokan upah (Payroll Domain).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | NOT NULL UNIQUE (Semantic Key Grup) |
| `nama` | TEXT | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `mandor_worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `labor_members`
Anggota dari grup borongan/pekerja (Relasi Child).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `group_id` | INTEGER | NOT NULL REFERENCES labor_groups(id) (Internal Child Rel) |
| `worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) |
| `nama` | TEXT | NOT NULL |
| `jabatan` | TEXT | NOT NULL DEFAULT 'Tukang' |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `upah_header`
**Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tanggal` | TEXT | NOT NULL |
| `group_id` | INTEGER | NOT NULL REFERENCES labor_groups(id) |
| `cost_center` | TEXT | DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL |
| `status` | TEXT | DEFAULT 'Posted' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

### Table: `upah_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES upah_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `member_id` | INTEGER | NOT NULL REFERENCES labor_members(id) |
| `hari_kerja` | REAL | DEFAULT 0 |
| `hari_kerja_aktual` | REAL | DEFAULT 0 |
| `upah_harian_default` | INTEGER | DEFAULT 0 (sen) |
| `upah_pokok` | INTEGER | DEFAULT 0 (sen) |
| `lembur_jam` | REAL | DEFAULT 0 |
| `upah_lembur_default` | INTEGER | DEFAULT 0 (sen) |
| `lembur` | INTEGER | DEFAULT 0 (sen) |
| `uang_makan` | INTEGER | DEFAULT 0 (sen) |
| `uang_transport` | INTEGER | DEFAULT 0 (sen) |
| `uang_lain` | INTEGER | DEFAULT 0 (sen) |
| `uang_lain_ket` | TEXT | DEFAULT '' |
| `pot_kasbon` | INTEGER | DEFAULT 0 (sen) |
| `pot_lain` | INTEGER | DEFAULT 0 (sen) |
| `pot_lain_ket` | TEXT | DEFAULT '' |
| `pot_bpjs_kes` | INTEGER | DEFAULT 0 (sen) |
| `pot_bpjs_tk` | INTEGER | DEFAULT 0 (sen) |
| `pot_pph21` | INTEGER | DEFAULT 0 (sen) |
| `pot_bpjs_tk_jht` | INTEGER | DEFAULT 0 (sen) |
| `pot_bpjs_tk_jp` | INTEGER | DEFAULT 0 (sen) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(header_kode, id)`

### Table: `upah_biaya_lapangan`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES upah_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `kategori` | TEXT | NOT NULL CHECK IN ('BBM_PARKIR','KONSUMSI','LAIN_LAIN') |
| `nominal` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `coa_kode` | TEXT | DEFAULT '' REFERENCES coa(kode) ON DELETE RESTRICT |
| `keterangan` | TEXT | DEFAULT '' |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `ref_bank_index` | TEXT | DEFAULT NULL; composite FK bersama `branch_id` ke bank_statements |

PRIMARY KEY: `(header_kode, id)`

### Table: `gaji_header`
**Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `periode` | TEXT | NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `status` | TEXT | DEFAULT 'Posted' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |

FK: `(ref_bank_index, branch_id) REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT`

### Table: `gaji_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES gaji_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `employee_kode` | TEXT | NOT NULL REFERENCES employees(kode) ON DELETE RESTRICT |
| `gaji_pokok` | INTEGER | DEFAULT 0 (sen) |
| `tunj_jabatan` | INTEGER | DEFAULT 0 (sen) |
| `tunj_makan` | INTEGER | DEFAULT 0 (sen) |
| `tunj_transport` | INTEGER | DEFAULT 0 (sen) |
| `lembur` | INTEGER | DEFAULT 0 (sen) |
| `tunj_lain` | INTEGER | DEFAULT 0 (sen) |
| `tunj_lain_ket` | TEXT | DEFAULT '' |
| `pot_bpjs_kes` | INTEGER | DEFAULT 0 (sen) |
| `pot_bpjs_tk` | INTEGER | DEFAULT 0 (sen) |
| `pot_pph21` | INTEGER | DEFAULT 0 (sen) |
| `pot_bpjs_tk_jht` | INTEGER | DEFAULT 0 (sen) |
| `pot_bpjs_tk_jp` | INTEGER | DEFAULT 0 (sen) |
| `pot_kasbon` | INTEGER | DEFAULT 0 (sen) |
| `pot_lain` | INTEGER | DEFAULT 0 (sen) |
| `pot_lain_ket` | TEXT | DEFAULT '' |
| `hari_kerja` | REAL | DEFAULT 0 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `lembur_jam` | REAL | DEFAULT 0 |
| `hari_kerja_aktual` | REAL | DEFAULT 0 |
| `pot_bpjs_tk_jht` | INTEGER | DEFAULT 0 (sen) |
| `pot_bpjs_tk_jp` | INTEGER | DEFAULT 0 (sen) |

PRIMARY KEY: `(header_kode, id)`

### Table: `gaji_mingguan_header`
**Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `minggu_ke` | TEXT | NOT NULL |
| `tgl_mulai` | TEXT | NOT NULL |
| `tgl_akhir` | TEXT | NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `status` | TEXT | DEFAULT 'Posted' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |

### Table: `gaji_mingguan_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES gaji_mingguan_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `employee_kode` | TEXT | NOT NULL REFERENCES employees(kode) ON DELETE RESTRICT |
| `hari_masuk` | REAL | DEFAULT 0 |
| `insentif_harian` | INTEGER | DEFAULT 0 (sen) |
| `total_insentif` | INTEGER | DEFAULT 0 (sen) |
| `bbm_parkir` | INTEGER | DEFAULT 0 (sen) |
| `lembur_jam` | REAL | DEFAULT 0 |
| `lembur_rate` | INTEGER | DEFAULT 0 (sen) |
| `total_lembur` | INTEGER | DEFAULT 0 (sen) |
| `pot_kasbon` | INTEGER | DEFAULT 0 (sen) |
| `pot_lain` | INTEGER | DEFAULT 0 (sen) |
| `pot_lain_ket` | TEXT | DEFAULT '' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(header_kode, id)`

---

## 6. Petty Cash & Kasbon

### Table: `kasbon`
Employee or worker advances. **Semantic Key: `kode TEXT PRIMARY KEY NOT NULL`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `tipe` | TEXT | NOT NULL DEFAULT 'HUTANG' |
| `employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL |
| `worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL |
| `vendor_kode` | TEXT | DEFAULT NULL REFERENCES vendors(kode) ON DELETE SET NULL |
| `nama_penerima` | TEXT | DEFAULT '' |
| `cost_center` | TEXT | DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL |
| `nominal` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | DEFAULT '' |
| `status` | TEXT | NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','APPROVED','POSTED','LUNAS','VOID')) |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `ref_bank_index` | TEXT | DEFAULT NULL; composite FK bersama `branch_id` ke bank_statements |
| `jatuh_tempo` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `approved_at` | TEXT | DEFAULT NULL |
| `approved_by` | TEXT | DEFAULT NULL |
| `posted_at` | TEXT | DEFAULT '' |
| `posted_by` | TEXT | DEFAULT '' |
| `void_at` | TEXT | DEFAULT NULL |
| `void_by` | TEXT | DEFAULT NULL |
| `void_reason` | TEXT | DEFAULT '' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `is_active` | INTEGER | DEFAULT 1 |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `bank_account_kode` | TEXT | DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT |
| `sumber_dana_kode` | TEXT | DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT |
| `link_01` | TEXT | DEFAULT NULL |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |
| `print_count` | INTEGER | DEFAULT 0 |
| `last_printed_at` | TEXT | DEFAULT '' |

FK: `(ref_bank_index, branch_id) REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT`

### Table: `petty_cash`
**Semantic Key: `index_id TEXT PRIMARY KEY NOT NULL`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `index_id` | TEXT | PRIMARY KEY NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `tipe` | TEXT | NOT NULL CHECK(tipe IN('KELUAR','PERTANGGUNGJAWABAN','KONVERSI_KASBON')) |
| `employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) ON DELETE RESTRICT |
| `worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) ON DELETE RESTRICT |
| `pemegang_inisial` | TEXT | DEFAULT '' |
| `nominal` | INTEGER | NOT NULL (sen) |
| `keterangan` | TEXT | DEFAULT '' |
| `cost_center` | TEXT | DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL |
| `status` | TEXT | DEFAULT 'PENDING' CHECK(status IN ('PENDING','OUTSTANDING','PARTIAL','LUNAS','VOID','KONVERSI')) |
| `ref_bank_index` | TEXT | DEFAULT NULL; composite FK bersama `branch_id` ke bank_statements |
| `ref_kasbon_kode` | TEXT | DEFAULT NULL REFERENCES kasbon(kode) ON DELETE RESTRICT |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `posted_at` | TEXT | DEFAULT '' |
| `posted_by` | TEXT | DEFAULT '' |
| `is_void` | INTEGER | DEFAULT 0 |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `is_active` | INTEGER | DEFAULT 1 |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `bank_account_kode` | TEXT | DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT |
| `sumber_dana_kode` | TEXT | DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT |
| `link_01` | TEXT | DEFAULT NULL — **[ALIAS RETIRED] Sebelumnya dialias untuk `sumber_coa_kode`, kini digantikan oleh `bank_account_kode`** |
| `link_02` | TEXT | DEFAULT NULL |
| `print_count` | INTEGER | DEFAULT 0 |
| `last_printed_at` | TEXT | DEFAULT '' |

FK: `(ref_bank_index, branch_id) REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT`

### Table: `petty_cash_lines`
**Composite Key: `(petty_cash_index_id, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `petty_cash_index_id` | TEXT | NOT NULL REFERENCES petty_cash(index_id) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `tanggal_nota` | TEXT | NOT NULL |
| `no_nota` | TEXT | DEFAULT '' |
| `keterangan` | TEXT | NOT NULL |
| `nominal` | INTEGER | NOT NULL (sen) |
| `coa_kode` | TEXT | NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `cost_center` | TEXT | DEFAULT '' REFERENCES cost_centers(kode) ON DELETE RESTRICT |
| `rab_komponen_kode` | TEXT | DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE RESTRICT |
| `rab_ref_meta` | TEXT | DEFAULT '' |
| `created_by` | TEXT | DEFAULT 'system' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |

PRIMARY KEY: `(petty_cash_index_id, id)`

---

## 7. Tax Domain

### Table: `tax_jenis`
Lookup jenis pajak.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `label` | TEXT | NOT NULL |
| `requires_pkp` | INTEGER | NOT NULL DEFAULT 0 |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `default_coa_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `tax_rates`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `jenis` | TEXT | NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT |
| `tarif_bp` | INTEGER | NOT NULL DEFAULT 0 — Basis Points (1100 = 11%) |
| `coa_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `berlaku_mulai` | TEXT | NOT NULL |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL — **[AKTIF DIKLAIM] `statutory_base_code`: kode dasar parameter statutori berversi tanggal efektif (contoh: base `PPH_FINAL_KONSTRUKSI_KUALIFIKASI` untuk baris versi `PPH_FINAL_KONSTRUKSI_KUALIFIKASI_2022`, atau `PPN` untuk `PPN_11_2022`)** |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `tax_ptkp`
Tarif PTKP nasional.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `label` | TEXT | NOT NULL |
| `nominal` | INTEGER | NOT NULL (sen) |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `updated_at` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `tax_brackets`
Lapisan tarif PPh Progresif.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `label` | TEXT | NOT NULL |
| `threshold_min` | INTEGER | NOT NULL (sen) |
| `threshold_max` | INTEGER | NOT NULL (sen, 0 = unlimited) |
| `rate_bp` | INTEGER | NOT NULL — Basis Points (500 = 5%) |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `updated_at` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `tax_ter_rates`
Tarif TER dengan rentang berlaku.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode_ter` | TEXT | NOT NULL; UNIQUE constraint `uq_kode_ter` |
| `kategori_ter` | TEXT | NOT NULL CHECK IN ('A','B','C','HARIAN') |
| `tipe_frekuensi` | TEXT | NOT NULL CHECK IN ('BULANAN','HARIAN') |
| `min_bruto_sen` | INTEGER | NOT NULL (sen) |
| `max_bruto_sen` | INTEGER | NOT NULL (sen); the DDL permits 0 or a value greater than/equal to `min_bruto_sen` |
| `rate_bp` | INTEGER | NOT NULL; CHECK 0..10000 basis points |
| `berlaku_mulai` | TEXT | NOT NULL |
| `berlaku_sampai` | TEXT | NOT NULL DEFAULT '9999-12-31' |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 CHECK IN (0,1) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `link_02` | TEXT | DEFAULT NULL |

Unique constraint: `(kategori_ter, tipe_frekuensi, min_bruto_sen, berlaku_mulai)`.
Check constraint: `max_bruto_sen = 0 OR max_bruto_sen >= min_bruto_sen`.

### Table: `tax_ledger_entries`
Pencatatan pajak per transaksi.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `no_dokumen` | TEXT | NOT NULL |
| `modul_sumber` | TEXT | DEFAULT '' |
| `partner_kode` | TEXT | DEFAULT '' |
| `npwp_saat_transaksi` | TEXT | DEFAULT '' |
| `dpp_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `tarif_bps` | INTEGER | NOT NULL DEFAULT 0 |
| `tax_nominal_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `tax_jenis_kode` | TEXT | DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL — **[AKTIF DIKLAIM] `parent_doc_tracking_code`: kode dokumen induk penampung transaksi pemotongan pajak / aplikasi DP (`pay_kode`, `dp_kode`, `invoice_kode`)** |
| `link_02` | TEXT | DEFAULT NULL — **[AKTIF DIKLAIM] `wht_detail_metadata`: JSON snapshot detail pemotongan pajak (`pph_jenis`, `pph_coa_kode`, `no_bukti_potong`, `invoice_kode`) untuk rekonsiliasi GL & laporan** |

---

## 8. Invoicing, Orders & Payments

### Table: `purchase_invoices`
Header tagihan vendor. **Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tanggal` | TEXT | NOT NULL |
| `tanggal_jatuh` | TEXT | DEFAULT '' |
| `vendor_kode` | TEXT | NOT NULL REFERENCES vendors(kode) |
| `cost_center` | TEXT | DEFAULT '' |
| `mata_uang_kode` | TEXT | DEFAULT 'IDR' |
| `kurs` | TEXT | NOT NULL DEFAULT '1.00' |
| `total_before_tax` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `total_tax` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `status` | TEXT | DEFAULT 'OUTSTANDING' |
| `location_kode` | TEXT | DEFAULT NULL REFERENCES inv_locations(kode) |
| `keterangan` | TEXT | DEFAULT '' |
| `journal_kode` | TEXT | DEFAULT '' |
| `no_surat_jalan` | TEXT | DEFAULT '' |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `no_faktur_pajak` | TEXT | DEFAULT '' |
| `po_kode` | TEXT | DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL |
| `nota_fisik_status` | TEXT | NOT NULL DEFAULT 'BELUM' CHECK IN ('BELUM','ADA','HILANG') — terkelola 3 status penuh di UI (`BELUM` default create) & tervalidasi POST/PATCH |
| `nota_fisik_catatan` | TEXT | Wajib non-kosong jika `nota_fisik_status='HILANG'` (divalidasi POST & PATCH `purchase_api.py`) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `updated_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |

### Table: `purchase_invoice_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `coa_kode` | TEXT | NOT NULL |
| `cost_center` | TEXT | DEFAULT '' |
| `nominal` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `nominal_diskon` | INTEGER | DEFAULT 0 (sen; kini dapat diisi dari UI `PurchaseInvoicesPage`) |
| `diskon_id` | INTEGER | DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `inv_item_kode` | TEXT | DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL |
| `lot_id` | INTEGER | REFERENCES inv_lots(id) |
| `qty` | REAL | |
| `satuan` | TEXT | |
| `rab_komponen_kode` | TEXT | DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL (terisi dari UI `PurchaseInvoicesPage` & tervalidasi vs `cost_center` per Wave 5C) |
| `rab_ref_meta` | TEXT | DEFAULT '' |

PRIMARY KEY: `(header_kode, id)`

### Table: `purchase_invoice_line_taxes`
Tax per baris invoice pembelian.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `invoice_kode` | TEXT | NOT NULL |
| `line_id` | INTEGER | NOT NULL |
| `tax_rate_kode` | TEXT | NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT |
| `tax_nominal` | INTEGER | NOT NULL DEFAULT 0 (sen) |

PRIMARY KEY: `(invoice_kode, line_id, tax_rate_kode)`
FK: `(invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT`

### Table: `purchase_orders`
**Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tanggal` | TEXT | NOT NULL |
| `tanggal_jatuh` | TEXT | DEFAULT '' |
| `vendor_kode` | TEXT | NOT NULL REFERENCES vendors(kode) |
| `payment_term_kode` | TEXT | DEFAULT NULL REFERENCES payment_terms(kode) |
| `tanggal_target_kirim` | TEXT | DEFAULT '' |
| `alamat_pengiriman` | TEXT | DEFAULT '' |
| `cost_center` | TEXT | DEFAULT '' |
| `total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `status` | TEXT | DEFAULT 'DRAFT' |
| `keterangan` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

### Table: `purchase_order_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE |
| `id` | INTEGER | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `harga` | INTEGER | DEFAULT 0 (sen) |
| `coa_kode` | TEXT | DEFAULT '' |
| `cost_center` | TEXT | DEFAULT '' |
| `inv_item_kode` | TEXT | DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL |
| `lot_id` | INTEGER | REFERENCES inv_lots(id) |
| `qty` | REAL | |
| `satuan` | TEXT | |
| `rab_komponen_kode` | TEXT | DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL (terisi dari UI `PurchaseOrdersPage` & tervalidasi vs `cost_center` per Wave 5C) |
| `rab_ref_meta` | TEXT | DEFAULT '' |

PRIMARY KEY: `(header_kode, id)`

### Table: `sales_invoices`
**Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tanggal` | TEXT | NOT NULL |
| `tanggal_jatuh` | TEXT | DEFAULT '' |
| `customer_kode` | TEXT | NOT NULL REFERENCES customers(kode) |
| `cost_center` | TEXT | DEFAULT '' |
| `mata_uang_kode` | TEXT | DEFAULT 'IDR' |
| `kurs` | TEXT | NOT NULL DEFAULT '1.00' |
| `total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `status` | TEXT | DEFAULT 'OUTSTANDING' |
| `location_kode` | TEXT | DEFAULT '' |
| `keterangan` | TEXT | DEFAULT '' |
| `journal_kode` | TEXT | DEFAULT '' |
| `no_surat_jalan` | TEXT | DEFAULT '' |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `no_faktur_pajak` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |

### Table: `sales_invoice_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `coa_kode` | TEXT | NOT NULL |
| `cost_center` | TEXT | DEFAULT '' |
| `nominal` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `nominal_diskon` | INTEGER | DEFAULT 0 (sen) |
| `diskon_id` | INTEGER | DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL |
| `keterangan` | TEXT | DEFAULT '' |

PRIMARY KEY: `(header_kode, id)`

### Table: `sales_invoice_line_taxes`
Tax per baris invoice penjualan.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `invoice_kode` | TEXT | NOT NULL |
| `line_id` | INTEGER | NOT NULL |
| `tax_rate_kode` | TEXT | NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT |
| `tax_nominal` | INTEGER | NOT NULL DEFAULT 0 (sen) |

PRIMARY KEY: `(invoice_kode, line_id, tax_rate_kode)`
FK: `(invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT`

### Table: `sales_orders`
**Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tanggal` | TEXT | NOT NULL |
| `tanggal_jatuh` | TEXT | DEFAULT '' |
| `customer_kode` | TEXT | NOT NULL REFERENCES customers(kode) |
| `payment_term_kode` | TEXT | DEFAULT NULL REFERENCES payment_terms(kode) |
| `tanggal_target_kirim` | TEXT | DEFAULT '' |
| `alamat_pengiriman` | TEXT | DEFAULT '' |
| `cost_center` | TEXT | DEFAULT '' |
| `total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `status` | TEXT | DEFAULT 'DRAFT' |
| `keterangan` | TEXT | DEFAULT '' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `rab_ref_meta` | TEXT | DEFAULT '' |

> **CATATAN ASIMETRI:** `sales_order_lines` saat ini tidak memiliki kolom referensi inventory 
> (`inv_item_kode`, `lot_id`) dan komponen RAB (`rab_komponen_kode`) yang ada di `purchase_order_lines`. 
> Jika di masa depan diperlukan integrasi SO ke inventory/budget, kolom ini perlu ditambahkan.

### Table: `sales_order_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES sales_orders(kode) ON DELETE CASCADE |
| `id` | INTEGER | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `qty` | REAL | DEFAULT 1 |
| `satuan` | TEXT | DEFAULT '' |
| `harga` | INTEGER | DEFAULT 0 (sen) |
| `coa_kode` | TEXT | DEFAULT '' |
| `cost_center` | TEXT | DEFAULT '' |

PRIMARY KEY: `(header_kode, id)`

### Table: `discounts`
Master diskon.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `nama` | TEXT | NOT NULL |
| `tipe` | TEXT | NOT NULL CHECK IN ('PERSEN','NOMINAL') |
| `nilai` | INTEGER | NOT NULL DEFAULT 0 |
| `nilai_maks` | INTEGER | DEFAULT 0 |
| `min_belanja` | INTEGER | DEFAULT 0 |
| `berlaku_mulai` | TEXT | NOT NULL |
| `berlaku_sampai` | TEXT | NOT NULL |
| `kode_voucher` | TEXT | DEFAULT '' |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |

### Table: `payment_out_header`
Pembayaran keluar (AP). **Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tanggal` | TEXT | NOT NULL |
| `vendor_kode` | TEXT | DEFAULT NULL REFERENCES vendors(kode) |
| `employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) |
| `worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) |
| `payment_method_kode` | TEXT | NOT NULL REFERENCES payment_methods(kode) |
| `bank_account_kode` | TEXT | DEFAULT NULL REFERENCES bank_accounts(kode) |
| `mata_uang_kode` | TEXT | DEFAULT 'IDR' |
| `kurs` | TEXT | NOT NULL DEFAULT '1.00' |
| `nominal_total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | DEFAULT '' |
| `journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) |
| `status` | TEXT | DEFAULT 'DRAFT' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

### Table: `payment_out_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `purchase_invoice_kode` | TEXT | DEFAULT NULL REFERENCES purchase_invoices(kode) |
| `kasbon_kode` | TEXT | DEFAULT NULL REFERENCES kasbon(kode) |
| `nominal_alokasi` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | DEFAULT '' |

PRIMARY KEY: `(header_kode, id)`

### Table: `payment_in_header`
Penerimaan masuk (AR). **Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tanggal` | TEXT | NOT NULL |
| `customer_kode` | TEXT | DEFAULT NULL REFERENCES customers(kode) |
| `employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) |
| `payment_method_kode` | TEXT | NOT NULL REFERENCES payment_methods(kode) |
| `bank_account_kode` | TEXT | DEFAULT NULL REFERENCES bank_accounts(kode) |
| `mata_uang_kode` | TEXT | DEFAULT 'IDR' |
| `kurs` | TEXT | NOT NULL DEFAULT '1.00' |
| `nominal_total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | DEFAULT '' |
| `journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) |
| `status` | TEXT | DEFAULT 'DRAFT' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

### Table: `payment_in_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `sales_invoice_kode` | TEXT | DEFAULT NULL REFERENCES sales_invoices(kode) |
| `link_01` | TEXT | DEFAULT NULL — **[AKTIF DIKLAIM] `kwitansi_kode`: Kode dokumen tabel `kwitansi` yang menyerap alokasi/amortisasi DP proyek** |
| `nominal_alokasi` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | DEFAULT '' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `link_02` | TEXT | DEFAULT NULL — **[AKTIF DIKLAIM] `wht_sales_metadata` / `dp_amortization_marker`: (1) JSON snapshot potongan PPh pelunasan piutang, atau (2) marker string `'KWITANSI_DP_AMORTIZATION'` untuk baris serapan DP** |

PRIMARY KEY: `(header_kode, id)`

---

## 9. Fixed Assets

### Table: `asset_categories`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `nama` | TEXT | NOT NULL |
| `coa_kode` | TEXT | DEFAULT '' REFERENCES coa(kode) ON DELETE RESTRICT |
| `coa_akumulasi` | TEXT | DEFAULT '' REFERENCES coa(kode) ON DELETE RESTRICT |
| `coa_beban` | TEXT | DEFAULT '' REFERENCES coa(kode) ON DELETE RESTRICT |
| `metode` | TEXT | DEFAULT 'SL' (Straight Line) |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |

### Table: `fixed_assets`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `category_id` | INTEGER | NOT NULL REFERENCES asset_categories(id) |
| `nomor_seri` | TEXT | DEFAULT '' |
| `inv_location_kode` | TEXT | DEFAULT NULL REFERENCES inv_locations(kode) ON DELETE SET NULL |
| `pic_employee_kode` | TEXT | DEFAULT NULL REFERENCES employees(kode) ON DELETE SET NULL |
| `tanggal_beli` | TEXT | NOT NULL |
| `nilai_perolehan` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `akumulasi_awal` | INTEGER | DEFAULT 0 (sen) |
| `umur_ekonomis` | INTEGER | NOT NULL DEFAULT 1 |
| `tanggal_awal` | TEXT | DEFAULT '' |
| `status` | TEXT | DEFAULT 'Aktif' |
| `keterangan` | TEXT | DEFAULT '' |
| `journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

### Table: `depreciation_schedule`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `asset_id` | INTEGER | NOT NULL REFERENCES fixed_assets(id) |
| `periode` | TEXT | NOT NULL |
| `nilai_buku_awal` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `beban_penyusutan` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `akumulasi` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `nilai_buku_akhir` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) ON DELETE SET NULL |
| `status` | TEXT | DEFAULT 'PENDING' |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |

### Table: `attachments`
File uploads (infrastruktur teknis).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `file_name` | TEXT | NOT NULL |
| `file_path` | TEXT | NOT NULL |
| `file_type` | TEXT | DEFAULT '' |
| `file_size` | INTEGER | DEFAULT 0 |
| `uploaded_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `uploaded_by` | TEXT | DEFAULT 'system' |

### Table: `journal_attachment_links`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `journal_kode` | TEXT | NOT NULL REFERENCES journal_header(kode) ON DELETE CASCADE |
| `attachment_id` | INTEGER | NOT NULL REFERENCES attachments(id) ON DELETE CASCADE |

PRIMARY KEY: `(journal_kode, attachment_id)`

---

## 10. RAB Domain (Rencana Anggaran Biaya)

### Table: `rab_satuan`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `keterangan` | TEXT | |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_fase_master`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `urutan` | INTEGER | NOT NULL DEFAULT 0 |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_kelompok_master`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `fase_master_id` | INTEGER | NOT NULL REFERENCES rab_fase_master(id) |
| `kode` | TEXT | NOT NULL |
| `nama` | TEXT | NOT NULL |
| `urutan` | INTEGER | NOT NULL DEFAULT 0 |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

UNIQUE constraint: `(fase_master_id, kode)`

### Table: `rab_ahs_master`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `satuan_id` | INTEGER | NOT NULL REFERENCES rab_satuan(id) |
| `sumber` | TEXT | |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `keterangan` | TEXT | |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_ahs_komponen`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `ahs_master_id` | INTEGER | NOT NULL REFERENCES rab_ahs_master(id) ON DELETE CASCADE |
| `tipe` | TEXT | NOT NULL CHECK IN ('BAHAN','JASA','ALAT') |
| `uraian` | TEXT | NOT NULL |
| `inv_item_kode` | TEXT | DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL |
| `satuan_id` | INTEGER | NOT NULL REFERENCES rab_satuan(id) |
| `koefisien` | REAL | NOT NULL DEFAULT 0 |
| `urutan` | INTEGER | NOT NULL DEFAULT 0 |
| `keterangan` | TEXT | |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_project`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `nama_proyek` | TEXT | NOT NULL |
| `cost_center` | TEXT | DEFAULT NULL REFERENCES cost_centers(kode) |
| `tipe_bangunan` | TEXT | |
| `jumlah_lantai` | INTEGER | |
| `luas_bangunan` | INTEGER | |
| `luas_tanah` | INTEGER | |
| `alamat` | TEXT | |
| `keterangan` | TEXT | |
| `status` | TEXT | NOT NULL DEFAULT 'ACTIVE' CHECK IN ('ACTIVE','CLOSED') |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_version`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `parent_version_kode` | TEXT | REFERENCES rab_version(kode) ON DELETE SET NULL |
| `project_kode` | TEXT | NOT NULL REFERENCES rab_project(kode) |
| `nomor_versi` | INTEGER | NOT NULL DEFAULT 1 |
| `label` | TEXT | |
| `status` | TEXT | NOT NULL DEFAULT 'DRAFT' CHECK IN ('DRAFT','APPROVED') |
| `total_rab` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `approved_by` | INTEGER | REFERENCES users(id) |
| `approved_at` | TEXT | |
| `catatan` | TEXT | |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

UNIQUE constraint: `(project_kode, nomor_versi)`

### Table: `rab_fase`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `version_kode` | TEXT | NOT NULL REFERENCES rab_version(kode) ON DELETE CASCADE |
| `fase_master_id` | INTEGER | REFERENCES rab_fase_master(id) |
| `nama` | TEXT | NOT NULL |
| `urutan` | INTEGER | NOT NULL DEFAULT 0 |
| `subtotal` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_kelompok`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `fase_kode` | TEXT | NOT NULL REFERENCES rab_fase(kode) ON DELETE CASCADE |
| `kelompok_master_id` | INTEGER | REFERENCES rab_kelompok_master(id) |
| `nama` | TEXT | NOT NULL |
| `urutan` | INTEGER | NOT NULL DEFAULT 0 |
| `subtotal` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_item`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `kelompok_kode` | TEXT | NOT NULL REFERENCES rab_kelompok(kode) ON DELETE CASCADE |
| `ahs_master_id` | INTEGER | REFERENCES rab_ahs_master(id) |
| `uraian` | TEXT | NOT NULL |
| `satuan_id` | INTEGER | NOT NULL REFERENCES rab_satuan(id) |
| `volume` | REAL | NOT NULL DEFAULT 0 |
| `harga_satuan` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `mode_biaya` | TEXT | NOT NULL DEFAULT 'GABUNGAN' CHECK IN ('BAHAN','JASA','GABUNGAN') |
| `total_harga` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `urutan` | INTEGER | NOT NULL DEFAULT 0 |
| `keterangan` | TEXT | |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `rab_komponen`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `item_kode` | TEXT | NOT NULL REFERENCES rab_item(kode) ON DELETE CASCADE |
| `tipe` | TEXT | NOT NULL CHECK IN ('BAHAN','JASA','ALAT') |
| `source_worker_kode` | TEXT | DEFAULT NULL REFERENCES workers(kode) ON DELETE SET NULL |
| `snapshot_rate` | INTEGER | DEFAULT NULL (sen) |
| `is_overridden` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `override_reason` | TEXT | DEFAULT NULL |
| `uraian` | TEXT | NOT NULL |
| `inv_item_kode` | TEXT | DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL |
| `satuan_id` | INTEGER | NOT NULL REFERENCES rab_satuan(id) |
| `koefisien` | REAL | NOT NULL DEFAULT 0 |
| `harga_satuan` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | |
| `rab_ref_meta` | TEXT | DEFAULT '' |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | INTEGER | NOT NULL REFERENCES users(id) |
| `updated_at` | TEXT | |
| `updated_by` | INTEGER | REFERENCES users(id) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |

### Table: `ahs_coa_mapping`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `ahs_type` | TEXT | NOT NULL UNIQUE CHECK IN ('BAHAN','JASA','ALAT') |
| `is_strict` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `updated_at` | TEXT | DEFAULT NULL |

### Table: `ahs_coa_mapping_lines`
Normalisasi daftar COA yang diizinkan; menggantikan serialized `allowed_coa_ids`.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `mapping_id` | INTEGER | NOT NULL REFERENCES ahs_coa_mapping(id) ON DELETE CASCADE |
| `id` | INTEGER | NOT NULL; nomor urut lokal |
| `coa_kode` | TEXT | NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `anchor_1`, `anchor_2` | TEXT | DEFAULT NULL |
| `link_01`, `link_02` | TEXT | DEFAULT NULL |
| `created_at`, `created_by` | TEXT | audit shadow fields |
| `updated_at`, `updated_by` | TEXT | audit shadow fields |

PRIMARY KEY: `(mapping_id, id)`; UNIQUE: `(mapping_id, coa_kode)`.

---

## 11. Inventory Domain

### Table: `inv_categories`
Kategori item persediaan, menghubungkan ke akun GL.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `coa_persediaan_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `coa_hpp_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `coa_penjualan_barang_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `inv_locations`
Lokasi atau gudang penyimpanan.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `jenis_lokasi` | TEXT | DEFAULT 'GUDANG_UTAMA' |
| `keterangan` | TEXT | |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `inv_items`
Master data item inventory / barang.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `kode` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `barcode` | TEXT | DEFAULT '' |
| `merek` | TEXT | DEFAULT '' |
| `model` | TEXT | DEFAULT '' |
| `warna` | TEXT | DEFAULT '' |
| `ukuran` | TEXT | DEFAULT '' |
| `spesifikasi` | TEXT | DEFAULT '{}' — JSON string |
| `jenis` | TEXT | DEFAULT 'FISIK' CHECK IN ('FISIK','JASA','RAKITAN') |
| `category_kode` | TEXT | REFERENCES inv_categories(kode) |
| `satuan` | TEXT | NOT NULL |
| `harga_beli_wa` | INTEGER | NOT NULL DEFAULT 0 (sen) — Weighted Average |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `inv_lots`
Batch / Lot tracking untuk FIFO dan expired date.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `inv_item_kode` | TEXT | NOT NULL REFERENCES inv_items(kode) |
| `no_lot` | TEXT | NOT NULL |
| `expired_date` | TEXT | |
| `qty_awal` | REAL | NOT NULL DEFAULT 0 |
| `qty_sisa` | REAL | NOT NULL DEFAULT 0 |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |

UNIQUE constraint: `(inv_item_kode, no_lot)`

### Table: `inv_movements`
Transaksi mutasi masuk/keluar. **Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tgl_transaksi` | TEXT | NOT NULL |
| `jenis` | TEXT | NOT NULL |
| `ref_dokumen` | TEXT | Nomor dokumen sumber; untuk Retur Material Proyek (`InventoryProjectReturnsPage` / `'RETURN-'`) merujuk mutasi proyek terkait |
| `status` | TEXT | NOT NULL DEFAULT 'POSTED' |
| `cost_center` | TEXT | |
| `keterangan` | TEXT | |
| `void_reason` | TEXT | |
| `void_at` | TEXT | |
| `void_by` | TEXT | |
| `created_at` | TEXT | NOT NULL DEFAULT (datetime('now')) |
| `created_by` | TEXT | NOT NULL DEFAULT 'system' |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `location_kode` | TEXT | DEFAULT NULL REFERENCES inv_locations(kode) |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `inv_movement_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES inv_movements(kode) ON DELETE CASCADE |
| `id` | INTEGER | NOT NULL |
| `inv_item_kode` | TEXT | NOT NULL REFERENCES inv_items(kode) |
| `lot_id` | INTEGER | REFERENCES inv_lots(id) |
| `qty` | REAL | NOT NULL |
| `harga_satuan` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `total` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | |
| `rab_komponen_kode` | TEXT | DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL |
| `rab_ref_meta` | TEXT | DEFAULT '' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `location_kode` | TEXT | DEFAULT NULL REFERENCES inv_locations(kode) |
| `link_02` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(header_kode, id)`

### Table: `inv_stock_balances`
Saldo stok per item per lokasi per cabang.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `inv_item_kode` | TEXT | NOT NULL REFERENCES inv_items(kode) |
| `location_kode` | TEXT | NOT NULL REFERENCES inv_locations(kode) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `stok_qty` | REAL | NOT NULL DEFAULT 0 |
| `stok_booking` | REAL | NOT NULL DEFAULT 0 |
| `updated_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(inv_item_kode, location_kode, branch_id)`

### Table: `inv_stocktakes`
Stock opname header. **Semantic Key: `kode TEXT PRIMARY KEY`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY |
| `tgl_stocktake` | TEXT | NOT NULL |
| `status` | TEXT | NOT NULL DEFAULT 'DRAFT' |
| `keterangan` | TEXT | |
| `void_reason` | TEXT | |
| `void_at` | TEXT | |
| `void_by` | TEXT | |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 |
| `synced_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `location_kode` | TEXT | DEFAULT NULL REFERENCES inv_locations(kode) |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `inv_stocktake_lines`
**Composite Key: `(header_kode, id)`.**
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES inv_stocktakes(kode) ON DELETE CASCADE |
| `id` | INTEGER | NOT NULL |
| `inv_item_kode` | TEXT | NOT NULL REFERENCES inv_items(kode) |
| `lot_id` | INTEGER | REFERENCES inv_lots(id) |
| `qty_sistem` | REAL | NOT NULL DEFAULT 0 |
| `qty_fisik` | REAL | NOT NULL DEFAULT 0 |
| `harga_wa` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `keterangan` | TEXT | |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `link_01` | TEXT | DEFAULT NULL |
| `location_kode` | TEXT | DEFAULT NULL REFERENCES inv_locations(kode) |
| `link_02` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(header_kode, id)`

---

## 12. Offline Staging & Sync (DBV-87)

### Table: `sync_bundle_definitions`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `bundle_key` | TEXT | UNIQUE NOT NULL |
| `nama` | TEXT | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `is_active` | INTEGER | DEFAULT 1 |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `sync_bundle_tables`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `bundle_id` | INTEGER | REFERENCES sync_bundle_definitions(id) ON DELETE CASCADE |
| `table_name` | TEXT | NOT NULL |
| `direction` | TEXT | DEFAULT 'outbound' CHECK IN ('outbound','inbound','both') |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |

UNIQUE constraint: `(bundle_id, table_name)`

### Table: `sync_export_log`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `bundle_id` | INTEGER | REFERENCES sync_bundle_definitions(id) |
| `target_branch` | INTEGER | REFERENCES branches(branch_id) |
| `exported_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `exported_by` | TEXT | DEFAULT 'system' |
| `status` | TEXT | DEFAULT 'PENDING' CHECK IN ('PENDING','SENT','FAILED') |
| `keterangan` | TEXT | DEFAULT '' |

### Table: `sync_staging`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `source_branch` | INTEGER | REFERENCES branches(branch_id) |
| `bundle_id` | INTEGER | REFERENCES sync_bundle_definitions(id) |
| `received_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `received_by` | TEXT | DEFAULT 'system' |
| `status` | TEXT | DEFAULT 'PENDING' CHECK IN ('PENDING','APPROVED','REJECTED','PARTIAL') |
| `approved_by` | TEXT | DEFAULT NULL |
| `approved_at` | TEXT | DEFAULT NULL |
| `keterangan` | TEXT | DEFAULT '' |

### Table: `sync_staging_detail`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `staging_id` | INTEGER | REFERENCES sync_staging(id) ON DELETE CASCADE |
| `table_name` | TEXT | NOT NULL |
| `row_data` | TEXT | NOT NULL (JSON string) |
| `status` | TEXT | DEFAULT 'PENDING' CHECK IN ('PENDING','APPROVED','REJECTED') |
| `reviewed_by` | TEXT | DEFAULT NULL |
| `reviewed_at` | TEXT | DEFAULT NULL |
| `keterangan` | TEXT | DEFAULT '' |

### Table: `sync_rejection_log`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `staging_id` | INTEGER | REFERENCES sync_staging(id) |
| `detail_id` | INTEGER | DEFAULT NULL REFERENCES sync_staging_detail(id) |
| `source_branch` | INTEGER | REFERENCES branches(branch_id) |
| `table_name` | TEXT | NOT NULL |
| `rejected_by` | TEXT | NOT NULL |
| `rejected_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `alasan` | TEXT | DEFAULT '' |

### Table: `sync_id_map`
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `branch_id` | INTEGER | REFERENCES branches(branch_id) |
| `table_name` | TEXT | NOT NULL |
| `local_id` | INTEGER | NOT NULL |
| `central_id` | INTEGER | NOT NULL |
| `synced_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |

UNIQUE constraint: `(branch_id, table_name, local_id)`

---

## 14. Payroll & Tax Statutory Domain (DBV-87)

Tabel-tabel ini merupakan komponen arsitektur *2-Layer Ledger* untuk pengupahan dan kepatuhan negara.

### Table: `personnel_tax_profiles`
Master data historis (KTP Pajak) untuk penentu metode pemotongan pajak (Net/Gross).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY |
| `person_kode` | TEXT | NOT NULL; DDL does not declare a foreign key for this polymorphic identity |
| `kat_emp` | TEXT | NOT NULL CHECK IN ('EMPLOYEE','WORKER') |
| `skema_pemotongan` | TEXT | NOT NULL CHECK IN ('GROSS','NETT') |
| `npwp` | TEXT | DEFAULT '' |
| `status_ptkp` | TEXT | NOT NULL (Misal: 'K/1') |
| `berlaku_mulai` | TEXT | NOT NULL |
| `berlaku_sampai` | TEXT | DEFAULT NULL |
| `is_active` | INTEGER | DEFAULT 1 |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

Unique constraint: `(person_kode, berlaku_mulai)`.

### Table: `payroll_pph21_results`
Arsip Statutory (Kewajiban Negara) untuk pajak PPh 21. Layer 2 pembekuan nilai yang men-dekopel identitas `person_kode` dari struktur Helper UI (`member_id`).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `source_type` | TEXT | NOT NULL CHECK IN ('GAJI','UPAH','GAJI_MINGGUAN') |
| `source_kode` | TEXT | NOT NULL |
| `line_id` | INTEGER | NOT NULL |
| `person_type` | TEXT | NOT NULL CHECK IN ('EMPLOYEE','WORKER') |
| `person_kode` | TEXT | NOT NULL |
| `regulation_version` | TEXT | NOT NULL |
| `input_hash` | TEXT | NOT NULL |
| `status` | TEXT | NOT NULL DEFAULT 'Posted' CHECK IN ('Posted','Void') |
| `is_void` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `posted_at` | TEXT | NOT NULL |
| `journal_ref_kode` | TEXT | DEFAULT NULL |
| `reversal_ref_kode` | TEXT | DEFAULT NULL |
| `updated_at` | TEXT | DEFAULT NULL |
| `metode_pajak` | TEXT | NOT NULL CHECK IN ('TER_BULANAN','TER_HARIAN','PASAL_17_REKONSILIASI','PASAL_17_50_PERSEN_HARIAN','DEFERRED_TO_MONTHLY') |
| `rate_kode` | TEXT | DEFAULT NULL |
| `kategori_ter` | TEXT | DEFAULT NULL |
| `status_ptkp` | TEXT | DEFAULT NULL |
| `ptkp_nominal_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `jumlah_hari_pajak` | REAL | NOT NULL DEFAULT 0.0 (quantity, not money) |
| `mtd_bruto_before_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `mtd_tax_paid_before_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `ytd_bruto_before_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `ytd_tax_paid_before_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `current_bruto_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `current_dpp_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `rate_applied_bp` | INTEGER | NOT NULL DEFAULT 0 |
| `bracket_details_json` | TEXT | DEFAULT NULL |
| `pot_pph21_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pph21_refund_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `gaji_header_kode` | TEXT | DEFAULT NULL |
| `upah_header_kode` | TEXT | DEFAULT NULL |
| `gaji_mingguan_header_kode` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(source_type, source_kode, line_id)`.
Check constraints enforce parent-header exclusivity and source/header match, posted/void parity, `(pot_pph21_sen >= 0 AND pph21_refund_sen = 0) OR (pot_pph21_sen = 0 AND pph21_refund_sen >= 0)`, and positive tax days for daily methods. The DDL defines parent and line foreign keys for `gaji_header_kode`/`gaji_lines`, `upah_header_kode`/`upah_lines`, and `gaji_mingguan_header_kode`/`gaji_mingguan_lines`; all use `ON DELETE RESTRICT`.

### Table: `payroll_bpjs_results`
Arsip Statutory untuk potongan JHT, JP, JKK, JKM, dan Jaminan Kesehatan per baris payroll (Posted + Void only).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `source_type` | TEXT | NOT NULL CHECK IN ('GAJI','UPAH','GAJI_MINGGUAN') |
| `source_kode` | TEXT | NOT NULL |
| `line_id` | INTEGER | NOT NULL |
| `person_type` | TEXT | NOT NULL CHECK IN ('EMPLOYEE','WORKER') |
| `person_kode` | TEXT | NOT NULL |
| `regulation_version` | TEXT | NOT NULL |
| `input_hash` | TEXT | NOT NULL |
| `jkk_risk_class` | TEXT | NOT NULL DEFAULT '4' CHECK IN ('1','2','3','4','5') |
| `status` | TEXT | NOT NULL DEFAULT 'Posted' CHECK IN ('Posted','Void') |
| `is_void` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `posted_at` | TEXT | NOT NULL |
| `journal_ref_kode` | TEXT | DEFAULT NULL |
| `reversal_ref_kode` | TEXT | DEFAULT NULL |
| `updated_at` | TEXT | DEFAULT NULL |
| `mtd_bruto_before_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `bruto_bpjs_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `bpjs_kes_base_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `bpjs_tk_jp_base_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_kes_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_tk_jht_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_tk_jp_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_kes_er_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_tk_jht_er_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_tk_jp_er_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_tk_jkk_er_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `pot_bpjs_tk_jkm_er_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `gaji_header_kode` | TEXT | DEFAULT NULL |
| `upah_header_kode` | TEXT | DEFAULT NULL |
| `gaji_mingguan_header_kode` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(source_type, source_kode, line_id)`.
Check constraints: `chk_bpjs_parent` (eksklusivitas satu header), `chk_bpjs_type_match`, `chk_bpjs_status_void`, dan `chk_bpjs_all_nonneg`. Foreign keys ke header dan line tabel induk (`ON DELETE RESTRICT`).

### Table: `payroll_ytd_balances`
Saldo Year-To-Date (YTD) akumulatif per orang, tahun pajak, dan bulan pajak untuk rekonsiliasi akhir tahun.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `id` | INTEGER | PRIMARY KEY |
| `person_kode` | TEXT | NOT NULL |
| `kat_emp` | TEXT | NOT NULL |
| `tahun_pajak` | TEXT | NOT NULL |
| `bulan_pajak` | TEXT | NOT NULL |
| `ytd_bruto_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (ytd_bruto_sen >= 0) (sen) |
| `ytd_pph21_disetor_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (ytd_pph21_disetor_sen >= 0) (sen) |
| `ytd_bpjs_jp_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (ytd_bpjs_jp_sen >= 0) (sen) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

UNIQUE constraint: `(person_kode, tahun_pajak, bulan_pajak)`.

### Table: `tax_settlement_header`
Header penyetoran dan pelaporan pajak/statutory berkala ke kas negara.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `periode` | TEXT | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `status` | TEXT | DEFAULT 'Draft' |
| `journal_ref_posting_kode` | TEXT | DEFAULT NULL |
| `version` | INTEGER | NOT NULL DEFAULT 1 |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `bank_account_kode` | TEXT | DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT |
| `sumber_dana_kode` | TEXT | DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

### Table: `tax_settlement_lines`
Rincian per orang dan komponen pajak/iuran pada penyetoran berkala.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `header_kode` | TEXT | NOT NULL REFERENCES tax_settlement_header(kode) ON DELETE RESTRICT |
| `id` | INTEGER | NOT NULL |
| `source_type` | TEXT | NOT NULL |
| `source_kode` | TEXT | NOT NULL |
| `person_kode` | TEXT | NOT NULL |
| `kat_emp` | TEXT | NOT NULL |
| `nominal_bruto_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nominal_bruto_sen >= 0) (sen) |
| `pot_bpjs_kes_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (pot_bpjs_kes_sen >= 0) (sen) |
| `pot_bpjs_tk_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (pot_bpjs_tk_sen >= 0) (sen) |
| `pot_pph21_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (pot_pph21_sen >= 0) (sen) |
| `beban_bpjs_kes_er_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (beban_bpjs_kes_er_sen >= 0) (sen) |
| `beban_bpjs_tk_er_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (beban_bpjs_tk_er_sen >= 0) (sen) |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |

PRIMARY KEY: `(header_kode, id)`.

---

### Table: `kwitansi`
Tabel mandiri penagihan & penerimaan kontrak pekerjaan proyek klien (DP, Termin, Langsung, Retensi) — terpisah penuh dari `sales_invoices`.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `cost_center` | TEXT | NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT |
| `customer_kode` | TEXT | NOT NULL REFERENCES customers(kode) ON DELETE RESTRICT |
| `tipe` | TEXT | NOT NULL CHECK IN ('DP','TERMIN','LANGSUNG','RETENSI') |
| `termin_ke` | INTEGER | NOT NULL DEFAULT 1 CHECK (termin_ke >= 1) |
| `source_kwitansi_kode` | TEXT | DEFAULT NULL REFERENCES kwitansi(kode) ON DELETE RESTRICT |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `no_bap` | TEXT | DEFAULT '' |
| `tanggal_bap` | TEXT | DEFAULT '' |
| `kontak_nama` | TEXT | DEFAULT '' |
| `kontak_jabatan` | TEXT | DEFAULT '' |
| `lokasi` | TEXT | DEFAULT '' |
| `keterangan` | TEXT | DEFAULT '' |
| `nilai_kontrak_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0) (sen) |
| `progres_persen` | REAL | NOT NULL DEFAULT 0 CHECK (progres_persen BETWEEN 0 AND 100) |
| `bruto_prestasi_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0) (sen) |
| `dp_mode` | TEXT | NOT NULL DEFAULT 'NONE' CHECK IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL') |
| `dp_potongan_persen` | REAL | NOT NULL DEFAULT 0 CHECK (dp_potongan_persen BETWEEN 0 AND 100) |
| `dp_potongan_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0) (sen) |
| `retensi_enabled` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `retensi_persen` | REAL | NOT NULL DEFAULT 0 CHECK (retensi_persen BETWEEN 0 AND 100) |
| `retensi_potongan_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0) (sen) |
| `is_retensi_claimed` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `dpp_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0) (sen) |
| `ppn_enabled` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `tarif_bp` | INTEGER | NOT NULL DEFAULT 0 CHECK (tarif_bp BETWEEN 0 AND 10000) |
| `ppn_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0) (sen) |
| `no_faktur_pajak` | TEXT | DEFAULT '' |
| `tax_jenis_kode` | TEXT | DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT |
| `potongan_pph_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0) (sen) |
| `no_bukti_potong` | TEXT | DEFAULT '' |
| `nominal_tagihan_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen) (sen) |
| `nominal_cair_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen) (sen) |
| `status` | TEXT | NOT NULL DEFAULT 'DRAFT' CHECK IN ('DRAFT','POSTED','VOID') |
| `tanggal_cair` | TEXT | DEFAULT '' |
| `payment_method_kode` | TEXT | DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT |
| `bank_account_kode` | TEXT | DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT |
| `sumber_dana_kode` | TEXT | DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT |
| `ref_bank_index` | TEXT | DEFAULT NULL — Composite FK `(ref_bank_index, branch_id)` REFERENCES `bank_statements(index_id, branch_id) ON DELETE RESTRICT` |
| `journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT |
| `reversal_journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT |
| `posted_at` | TEXT | DEFAULT '' |
| `posted_by` | TEXT | DEFAULT '' |
| `void_at` | TEXT | DEFAULT NULL |
| `void_by` | TEXT | DEFAULT NULL |
| `void_reason` | TEXT | DEFAULT '' |
| `print_count` | INTEGER | NOT NULL DEFAULT 0 |
| `last_printed_at` | TEXT | NOT NULL DEFAULT '' |
| `version` | INTEGER | NOT NULL DEFAULT 1 CHECK (version >= 1) |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 CHECK IN (0,1) |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `synced_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | NOT NULL DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

### Table: `project_contract_addendums`
Riwayat kontrak awal (`adendum_ke = 0`) dan perubahan kontrak / CCO (`KERJA_TAMBAH`, `KERJA_KURANG`, `PERPANJANGAN_WAKTU`) proyek.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `cost_center` | TEXT | NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT |
| `adendum_ke` | INTEGER | NOT NULL DEFAULT 0 CHECK (adendum_ke >= 0) |
| `tanggal` | TEXT | NOT NULL |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `tipe` | TEXT | NOT NULL CHECK IN ('KONTRAK_AWAL','KERJA_TAMBAH','KERJA_KURANG','PERPANJANGAN_WAKTU') |
| `nominal_perubahan_sen` | INTEGER | NOT NULL DEFAULT 0 (sen) |
| `tanggal_selesai_baru` | TEXT | DEFAULT '' |
| `keterangan` | TEXT | DEFAULT '' |
| `status` | TEXT | NOT NULL DEFAULT 'DRAFT' CHECK IN ('DRAFT','APPROVED','VOID') |
| `approved_at` | TEXT | DEFAULT NULL |
| `approved_by` | TEXT | DEFAULT NULL |
| `void_at` | TEXT | DEFAULT NULL |
| `void_by` | TEXT | DEFAULT NULL |
| `void_reason` | TEXT | DEFAULT '' |
| `version` | INTEGER | NOT NULL DEFAULT 1 CHECK (version >= 1) |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 CHECK IN (0,1) |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `synced_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | NOT NULL DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

UNIQUE constraint: `(cost_center, adendum_ke)`.

### Table: `vendor_contracts`
Master SPK / Kontrak Kerja Subkontraktor & Vendor Borongan (Plafon Hutang Kontrak Pekerjaan).
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `tanggal_mulai` | TEXT | DEFAULT '' |
| `tanggal_selesai` | TEXT | DEFAULT '' |
| `vendor_kode` | TEXT | NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT |
| `cost_center` | TEXT | NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT |
| `rab_item_kode` | TEXT | DEFAULT NULL REFERENCES rab_item(kode) ON DELETE SET NULL |
| `rab_komponen_kode` | TEXT | DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL (terisi dari UI `PurchaseInvoicesPage` & tervalidasi vs `cost_center`) |
| `coa_kode` | TEXT | DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `uraian` | TEXT | NOT NULL |
| `keterangan` | TEXT | DEFAULT '' |
| `nilai_kontrak_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen > 0) (sen) |
| `dp_persen` | REAL | NOT NULL DEFAULT 0 CHECK (dp_persen BETWEEN 0 AND 100) |
| `retensi_enabled` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `retensi_persen` | REAL | NOT NULL DEFAULT 0 CHECK (retensi_persen BETWEEN 0 AND 100) |
| `masa_pemeliharaan_hari` | INTEGER | NOT NULL DEFAULT 0 CHECK (masa_pemeliharaan_hari >= 0) |
| `status` | TEXT | NOT NULL DEFAULT 'DRAFT' CHECK IN ('DRAFT','AKTIF','SELESAI','VOID') |
| `approved_at` | TEXT | DEFAULT NULL |
| `approved_by` | TEXT | DEFAULT NULL |
| `void_at` | TEXT | DEFAULT NULL |
| `void_by` | TEXT | DEFAULT NULL |
| `void_reason` | TEXT | DEFAULT '' |
| `print_count` | INTEGER | NOT NULL DEFAULT 0 |
| `last_printed_at` | TEXT | NOT NULL DEFAULT '' |
| `version` | INTEGER | NOT NULL DEFAULT 1 CHECK (version >= 1) |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 CHECK IN (0,1) |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `synced_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | NOT NULL DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

### Table: `vendor_contract_billings`
Siklus tagihan & pembayaran kontrak kerja subkontraktor (DP, Termin, Langsung, Retensi) — pasangan simetris dari `kwitansi` untuk Hutang Kontrak Pekerjaan.
| Column | Type | Notes |
| :--- | :--- | :--- |
| `kode` | TEXT | PRIMARY KEY NOT NULL |
| `tanggal` | TEXT | NOT NULL |
| `vendor_contract_kode` | TEXT | NOT NULL REFERENCES vendor_contracts(kode) ON DELETE RESTRICT |
| `vendor_kode` | TEXT | NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT |
| `cost_center` | TEXT | NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT |
| `tipe` | TEXT | NOT NULL CHECK IN ('DP','TERMIN','LANGSUNG','RETENSI') |
| `termin_ke` | INTEGER | NOT NULL DEFAULT 1 CHECK (termin_ke >= 1) |
| `source_billing_kode` | TEXT | DEFAULT NULL REFERENCES vendor_contract_billings(kode) ON DELETE RESTRICT |
| `no_ref_eksternal` | TEXT | DEFAULT '' |
| `no_bap` | TEXT | DEFAULT '' |
| `tanggal_bap` | TEXT | DEFAULT '' |
| `keterangan` | TEXT | DEFAULT '' |
| `nilai_kontrak_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0) (sen) |
| `progres_persen` | REAL | NOT NULL DEFAULT 0 CHECK (progres_persen BETWEEN 0 AND 100) |
| `bruto_prestasi_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0) (sen) |
| `dp_mode` | TEXT | NOT NULL DEFAULT 'NONE' CHECK IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL') |
| `dp_potongan_persen` | REAL | NOT NULL DEFAULT 0 CHECK (dp_potongan_persen BETWEEN 0 AND 100) |
| `dp_potongan_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0) (sen) |
| `retensi_enabled` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `retensi_persen` | REAL | NOT NULL DEFAULT 0 CHECK (retensi_persen BETWEEN 0 AND 100) |
| `retensi_potongan_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0) (sen) |
| `is_retensi_claimed` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `dpp_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0) (sen) |
| `ppn_enabled` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `tarif_bp` | INTEGER | NOT NULL DEFAULT 0 CHECK (tarif_bp BETWEEN 0 AND 10000) |
| `ppn_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0) (sen) |
| `no_faktur_pajak` | TEXT | DEFAULT '' |
| `tax_jenis_kode` | TEXT | DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT |
| `potongan_pph_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0) (sen) |
| `no_bukti_potong` | TEXT | DEFAULT '' |
| `nominal_tagihan_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen) (sen) |
| `nominal_cair_sen` | INTEGER | NOT NULL DEFAULT 0 CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen) (sen) |
| `status` | TEXT | NOT NULL DEFAULT 'DRAFT' CHECK IN ('DRAFT','POSTED','VOID') |
| `tanggal_cair` | TEXT | DEFAULT '' |
| `payment_method_kode` | TEXT | DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT |
| `bank_account_kode` | TEXT | DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT |
| `sumber_dana_kode` | TEXT | DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT |
| `ref_bank_index` | TEXT | DEFAULT NULL — Composite FK `(ref_bank_index, branch_id)` REFERENCES `bank_statements(index_id, branch_id) ON DELETE RESTRICT` |
| `journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT |
| `reversal_journal_kode` | TEXT | DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT |
| `posted_at` | TEXT | DEFAULT '' |
| `posted_by` | TEXT | DEFAULT '' |
| `void_at` | TEXT | DEFAULT NULL |
| `void_by` | TEXT | DEFAULT NULL |
| `void_reason` | TEXT | DEFAULT '' |
| `print_count` | INTEGER | NOT NULL DEFAULT 0 |
| `last_printed_at` | TEXT | NOT NULL DEFAULT '' |
| `version` | INTEGER | NOT NULL DEFAULT 1 CHECK (version >= 1) |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 CHECK IN (0,1) |
| `is_synced` | INTEGER | NOT NULL DEFAULT 0 CHECK IN (0,1) |
| `synced_at` | TEXT | DEFAULT NULL |
| `branch_id` | INTEGER | NOT NULL DEFAULT 0 REFERENCES branches(branch_id) |
| `anchor_1` | TEXT | DEFAULT NULL |
| `anchor_2` | TEXT | DEFAULT NULL |
| `link_01` | TEXT | DEFAULT NULL |
| `link_02` | TEXT | DEFAULT NULL |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `created_by` | TEXT | NOT NULL DEFAULT 'system' |
| `updated_at` | TEXT | DEFAULT NULL |
| `updated_by` | TEXT | DEFAULT NULL |

---

## 13. Kontrak Arsitektur DB

### Kontrak Tipe Data Global

| Tipe | Aturan | Lokasi enforcement |
| :--- | :--- | :--- |
| **Moneter** | INTEGER (sen). 1 rupiah = 100 sen. Tanpa pengecualian. | `core/money.py` |
| **Boolean** | INTEGER — 0 = false, 1 = true | Semua tabel |
| **Tanggal** | TEXT ISO 8601 — `YYYY-MM-DD` | Semua tabel |
| **Timestamp** | TEXT — `YYYY-MM-DD HH:MM:SS` | Semua tabel |
| **Audit Trail** | `created_at`, `created_by`, `updated_at`, `updated_by`, `branch_id` | Semua tabel Master & Transaksi |
| **Ekspansi** | `link_01`, `link_02` (TEXT DEFAULT NULL) | Semua tabel Master & Transaksi |

### Kontrak COA (Tidak Boleh Dilanggar)

| Aturan | Keterangan |
| :--- | :--- |
| **Format di data** | Panjang kode COA disimpan di `coa_format`, bukan hardcode |
| **Parsing di code** | `core/coa_parser.py` membaca `coa_format` untuk display |
| **Hirarki via parent_id** | `coa.parent_id` INTEGER |
| **Kategori terkontrol** | `normal_balance` dan `report_type` hanya di `coa_categories` |
| **Kontra akun via is_contra** | `coa.is_contra = 1` membalik `normal_balance` efektif |
| **Leaf-only transaksi** | Hanya `coa.is_leaf = 1` yang boleh masuk `journal_lines` |

### Penyimpanan Fisik & Konfigurasi

| Komponen | Lokasi (Relatif ke Root) | Deskripsi |
| :--- | :--- | :--- |
| **Konfigurasi** | `configdb/db_settings.json` | Lokasi file database yang aktif |
| **Database** | `dbx/{nama_db}.db` | Lokasi default file SQLite |
| **Uploads** | `dbx/uploads/` | File fisik hasil upload |

### Akses Database

Semua akses DB wajib melalui `core/db_adapter.py`. Tidak ada `sqlite3.connect()` di luar file ini.

### Arsitektur DB Initialization

```
migrations/runner.py — satu-satunya entry point untuk pembuatan DB baru.
Tidak ada file SQL eksternal. Tidak ada ALTER. Tidak ada chain migrasi.
FROZEN MODULE: Tidak boleh diubah tanpa instruksi eksplisit "OVERRIDE FROZEN FUNCTION".

init_db()
    ↓
_database_exists()    — cek tabel schema_version
    ↓ ada → STOP     — tidak ada penimpaan data
    ↓ tidak ada
    _create_database()    — DDL lengkap inline, semua tabel DBV-87
    _seed_data()          — data sistem wajib (bukan data bisnis)
```

Untuk file database existing, `core/db_adapter.py` menjalankan compatibility gate
read-only sebelum business DML: `schema_version` wajib sesuai versi aktif `DBV-87` (`87` pada `core/version.py`) dan marker fisik DBV-87
(`bank_statement_imports.branch_id`, `kasbon.ref_bank_index`,
`ahs_coa_mapping_lines`, serta tipe `jumlah_hari_pajak REAL`) wajib ada. Mismatch
menghentikan startup; tidak ada auto-migration.
