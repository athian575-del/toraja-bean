# LAPORAN AUDIT OBSERVASI PENUH — TAHAP 05A (STRICT READ-ONLY)
**Target Aplikasi:** `coffeecoGL` (`RC29-v9` / skema `DBV-87`, terverifikasi di [version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py) & [version.json](file:///c:/Users/athia/Documents/00CEPLOK%201/version.json))  
**Database Production (STRICT READ-ONLY):** `dbx\coffee - REMBRANDT.db` (`file:dbx/coffee - REMBRANDT.db?mode=ro`)  
**Baseline SHA256 Wajib Identik:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`  
**Mode:** Tahap 1 — Audit Observasi Penuh (*Strict Read-Only*, nol mutasi kode/DDL/konfigurasi/DB)

---

## 0. Status Baseline Lingkungan, Hard Stop, & Indeks Ringkas

### Status Evaluasi Hard Stop
1. **SHA256 DB Production (Awal & Akhir):** **IDENTIK (`TERVERIFIKASI`)** — `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (cek awal & penutup sama persis; lihat output mentah pada Seksi 7).
2. **Kebersihan Working Tree (`git status --short`):** **NOL mutasi** pada berkas kode aplikasi, skema, test, konfigurasi, maupun database terhadap baseline commit `26d3693f`; perubahan hanya berada di folder `audit_reports/blind_payroll_cash_bank_radius/` (`05A_part2a_bukti_db.md`, `05A_part2b_bukti_kode.md`, `05A_part2c_bukti_kode_lanjutan.md`, `05A_payroll_kas_kecil_dan_kas_bank.md`), ditambah `?? database.sqlite` (file `0` byte pra-eksisting sejak `11/9/2026` yang dikecualikan saat snapshot commit baseline). *(Catatan teknis SQLite WAL: akses URI `?mode=ro` menyentuh lock/SHM `coffee - REMBRANDT.db-shm` 32.768 B tanpa menulis ke `.db` maupun `.db-wal` yang tetap 0 B).*
3. **Kesesuaian File/Tabel/Kolom:** Seluruh file, tabel, dan kolom yang dirujuk operan tersedia pada repositori & DB aktual (catatan minor: tabel `tax_settlements` tidak ada karena nama aktual DDL adalah `tax_settlement_header` + `tax_settlement_lines`).
4. **Kebijakan Bisnis / SOP:** Skenario yang tidak tertuang dalam kode maupun kaidah akuntansi tetap ditandai eksplisit pada Seksi `SOP TIDAK DIDEFINISIKAN`.
5. **Batas Cakupan 05B:** Neraca penuh, Laba Rugi penuh, dan tutup buku periodik dicatat sebagai operan pada Seksi `Operan ke Tahap 05B`.

### Status Tool Pemetaan Kode & Inventaris Aset Aktif
- **Tool Pemetaan:** `graphify-out/graph.json` tersedia (*timestamp* `2026-11-24 10:07:40`) namun seluruh temuan pada laporan ini **100% diverifikasi langsung** melalui pembacaan kode sumber aktual serta pencarian teks PowerShell (`Get-ChildItem`/`Select-String`, karena `rg` tidak tersedia di PATH).
- **Inventaris File & Tabel:**
  - **DB (`sqlite_master`):** Tabel inti Payroll (`gaji_header`, `gaji_lines`, `gaji_mingguan_header`, `gaji_mingguan_lines`, `upah_header`, `upah_lines`, `upah_biaya_lapangan`, `kasbon`, `payroll_payment_lines`, `payroll_pph21_results`, `payroll_bpjs_results`, `payroll_ytd_balances`, `payroll_consolidation_events`, `tax_settlement_header`, `tax_settlement_lines`, `employees`, `workers`, `labor_groups`, `labor_members`), Kas Kecil (`petty_cash`, `petty_cash_lines`), Kas/Bank (`bank_accounts`, `sumber_dana`, `payment_methods`, `bank_statements`, `bank_statement_imports`, `bank_statement_lines`, `bank_reconciliation_header`, `bank_reconciliation_lines`, `payment_out_header`, `payment_out_lines`, `payment_in_header`, `payment_in_lines`), dan Inti GL (`journal_header`, `journal_lines`, `coa`, `coa_categories`, `period_lock`, `numbering_rules`, `settings`, `tax_rates`).
  - **Backend & Frontend:** Lengkap dipetakan di Lampiran DB & Kode ([05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md), [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md), dan [05A_part2c_bukti_kode_lanjutan.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md)).

### Indeks Ringkas Lampiran Bukti Mentah (Tanpa Pemotongan `...`)

| ID Bagian | Berkas Lampiran | Klaim / Fakta yang Dibuktikan (100% Verbatim) |
|---|---|---|
| `DB-01` | [05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md#DB-01) | Daftar utuh tabel & trigger aktual `sqlite_master` (`dbx/coffee - REMBRANDT.db`). |
| `DB-02` | [05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md#DB-02) | DDL aktual utuh (`journal_header/lines`, `coa`, `gaji_*`, `gaji_mingguan_*`, `upah_*`, `kasbon`, `petty_cash*`, `bank_statements`). |
| `DB-03` | [05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md#DB-03) | Langkah 1: DDL & seluruh 43 baris utuh tabel `numbering_rules` (`TERVERIFIKASI`). |
| `DB-04` | [05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md#DB-04) | Langkah 2.1: Ringkasan, 137 baris GL `2240010`/`2240016`/`5500015`, dan subledger `gaji_*`, `gaji_mingguan_*`, serta seluruh 32 baris `upah_header`. |
| `DB-05` | [05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md#DB-05) | Langkah 2.2: 41 baris GL `1125020`, seluruh 33 `petty_cash`, 8 `petty_cash_lines`, 3 AP `KAS_KECIL` (`PAYRMB-2609-008/009`, `2610-005`), & jurnal utuh `KKCRMB-2610-002` (`1125020` D / `1110010` K). |
| `DB-06` | [05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md#DB-06) | Langkah 2.3: 24 baris GL `1125010`, 8 `kasbon`, `upah_lines.worker_kode` NULL, & anomali `TKGRMB-WAR003` (`-40.000.000` sen). |
| `DB-07` | [05A_part2a_bukti_db.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md#DB-07) | Master `payment_methods`, `sumber_dana`, `bank_accounts`, 41 `bank_statements` `POSTED`, 11 `REV-*` COA `1110010`, `BS_COST_CENTER_LEAKS`, `npwp_ada`, `PPH21_NON_NPWP_FACTOR`. |
| `K-01` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-01) | [journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py): guard bank recon (`:113-119`), `void_journal` (`:248-279`), fallback `cost_center` (`:634`). |
| `K-02` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-02) | [upah_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/upah_service.py): `npwp_ada=1` (`:330`), `kasbon_warning` non-blocking (`:439-444`), Draft sequence (`:891-905`), `del_upah` (`:1042-1087`). |
| `K-03` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-03) | [gaji_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_service.py) & [pph21_calculator.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/domain/pph21_calculator.py): `npwp_ada=1`, `kasbon_warning`, faktor `1.2x`, `del_gaji`. |
| `K-04` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-04) | [gaji_mingguan_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/gaji_mingguan_service.py): `del_gaji_mingguan` melakukan `DELETE` fisik pada Draft (`:358-360`). |
| `K-05` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-05) | [kasbon_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/kasbon_service.py): `'CASH'` vs `payment_methods`, `post_pelunasan`, & `del_kasbon` `ref_module='kasbon'`. |
| `K-06` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-06) | [payroll_payment_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/services/payroll_payment_service.py): rumus kanonik, `void()`, & `match_bank()`. |
| `K-07` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-07) | [petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py): `PettyCashBody` (`tipe` str), `update_petty_cash` (`:1121-1137`), `DRF-PTJWB-` (`:1388`), bocor `cost_center` BS, suffix `" nd"`, `refund_global`, & deadlock `del_petty_cash`. |
| `K-08` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-08) | [purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py): alur `KAS_KECIL` AP payment, void kontra-baris utuh (`:1582-1608`, `:1703-1783`), & `create_instant_cash_purchase` (`:2061-2073`). |
| `K-09` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-09) | [reconciliation_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/reconciliation_service.py): `is_void=0` tanpa `reversal_of_kode` (`execute_batch_match:419-443`), Quick Adjust (`:517-614`), `execute_unmatch:681-684`, `finalize:886-896`, & report float (`:1074-1131, :1284-1315, :1428-1444`). |
| `K-10` | [05A_part2b_bukti_kode.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md#K-10) | [transactions_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/transactions_api.py), `_check_cash_outward_guard` & `_check_cash_inward_guard` di [journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L428-L595), & temuan Frontend (`UpahLapanganPage.jsx`, `KasKecilLaporanPage.jsx`, `bank.js`, `payroll.js`, `GajiMingguanPage.jsx`, `GajiKantorPage.jsx`, `KasKecilPage.jsx`, `KasbonPage.jsx`). |
| `K-11` | [05A_part2c_bukti_kode_lanjutan.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md#K-11) | `F-05A-10`: [upah_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/upah_repo.py), [gaji_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/gaji_repo.py), [gaji_mingguan_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/repositories/gaji_mingguan_repo.py) (query read tanpa filter `branch_id`). |
| `K-12` | [05A_part2c_bukti_kode_lanjutan.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md#K-12) | Matriks lengkap 100% pemanggil `claim_bank_statement` / `unclaim_bank_statement` / `verify_and_claim_bank_statement` di seluruh repositori (AR, DP, POS, AP, Payroll, Kasbon, Kas Kecil, Termin, Pajak, `statement_repo`). |
| `K-13` | [05A_part2c_bukti_kode_lanjutan.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md#K-13) | Audit Bank Import & Idempotensi (`bank_parser.py`, `import_service.py`, `statement_repo.py`, `core/money.py`): `Decimal`/`to_sen()`, kontrol saldo berantai, `content_hash` + `fin_key` ping-pong (`BERSIH / TERVERIFIKASI`). |
| `K-14` | [05A_part2c_bukti_kode_lanjutan.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md#K-14) | Audit Transfer Antar-Kas/Bank (`F-05A-17`): pencarian rute/menu transfer, blokade `KK`/`KM`, jalur `JU` [journal_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/journal_api.py), & label mati `bank_transfer_internal` di [arus_kas_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/arus_kas_api.py). |
| `K-15` | [05A_part2c_bukti_kode_lanjutan.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md#K-15) | Audit SQLite non-portabel modul backend 05A (`F-05A-18`): 23 baris `substr`/`SUBSTR`/`\|\|` pada 4 file (`report_repo.py`, `owner_payroll_summary_service.py`, `project_labor_matrix_service.py`, `reconciliation_service.py`). |

---

## 1. Langkah 1 — Verifikasi Cepat `numbering_rules` (`TERVERIFIKASI`)

Seluruh **43 baris** aktual tabel `numbering_rules` di `dbx\coffee - REMBRANDT.db` telah diekstrak utuh (`DB-03`), termasuk seluruh prefix domain stok/stocktake/penjualan/payroll/kas kecil/kas-bank:
- **Stok / Inventori:** `inv_movement` = `IVMRMB` (pad 5, `monthly`), `inv_stocktake` = `STKRMB` (pad 5, `monthly`), `inv_category` = `KATRMB`, `inv_location` = `LOCRMB`, `inv_item` = `ITMRMB`.
- **Payroll & Tax:** `upah` = `UPHRMB` (`seq=7`, `last_period='2611'`), `gaji` = `GAJRMB` (`seq=0`), `gaji_mingguan` = `GJMRMB` (`seq=2`, `2611`), `kasbon` = `KSBRMB` (`seq=1`, `2611`), `kasbon_pelunasan` = `LNSRMB`, `kasbon_reimbursement` = `RMBRMB`, `tax_settlement` = `TSRMB` (`seq=0`).
- **Kas Kecil & Kas/Bank:** `kas_kecil` = `KKCRMB` (`seq=11`, `2610`), `petty_cash_pertanggungjawaban` = `PTJRMB` (`seq=1`, `2610`), `bank_statement` = `BSLRMB` (`seq=208`, `2610`), `bank_reconciliation` = `BRCRMB` (`seq=0`), `JU` = `JURMB`, `KM` = `KMRMB`, `KK` = `KKRMB`, `journal` = `JRNRMB`, `payment` = `PAYRMB`.

---

## 2. Langkah 2 — Pembuktian Operan Kritis Data Mentah DB Production

### 2.1 Uji Hipotesis Anomali Saldo `2240010`, `2240016`, dan `5500015`

**Akar Mekanisme Pembukuan (`K-01`, [journal_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/journal_service.py#L257-L277)):**  
Saat `void_journal()` dijalankan, jurnal asli ditandai `is_void=1` **DAN** jurnal pembalik (`REV-*`) ditulis via `write_journal()` dengan `source_type='reversal'`, `reversal_of_kode=<kode_asli>`, dan **`is_void=0`**. Akibatnya, query analitik naif yang hanya memfilter `WHERE jh.is_void = 0` tanpa mengecualikan baris `reversal` menghitung efek pembalikan 1x lagi tanpa pasangan jurnal aslinya.

| Akun | Saldo Dilaporkan (`is_void=0` tanpa filter `reversal`) | Efek Baris `REVERSAL` (`is_void=0`) | Saldo GL Sebenarnya (Semua Baris / Normal Non-Void) | Subledger Terkait & Kesimpulan Empiris |
|---|---:|---:|---:|---|
| `2240010` Hutang Gaji Karyawan | `+55.000.000` sen (`sum_d=748.000.000`, `sum_k=693.000.000`) | `+55.000.000` sen (`+123.250.000` REV GJM `2609-003` & `2611-001` `- 68.250.000` REV `PAYRMB-2609-007`) | **`0` sen** (`624.750.000 D - 624.750.000 K`) | 10 `gaji_mingguan` Posted seluruhnya `Paid` lunas tepat 1:1 oleh 10 `PAYRMB`; 2 `Void` + 2 `Draft` (`DFT-GJM-2611-001/002`); `gaji_header` kosong. **Nol overpayment.** |
| `2240016` Hutang Upah Pekerja Lapangan | `+148.000.000` sen (`sum_d=5.848.350.000`, `sum_k=5.700.350.000`) | `+148.000.000` sen (`REV-UPHRMB-2610-004` Debit `148.000.000`) | **`0` sen** (`5.700.350.000 D - 5.700.350.000 K`) | 26 `upah_header` Posted (52 `upah_lines`) seluruhnya `Paid` lunas 1:1 oleh 52 baris `PAYRMB`; 1 `Void` (`UPHRMB-2610-004`); 5 `Draft`. **Nol overpayment.** |
| `5500015` Beban Mobilisasi & Demobilisasi | `-120.000.000` sen (`sum_d=50.000.000`, `sum_k=170.000.000`) | `-170.000.000` sen (`REV-PTJRMB-2609-001` `50jt` + `REV-PTJRMB-2609-002` `120jt`) | **`+50.000.000` sen** (`PTJRMB-2609-003` Debit `50.000.000`) | `PTJRMB-2609-001` & `002` sudah berstatus `VOID`; hanya `PTJRMB-2609-003` (`50jt`) yang sah aktif. **Nol salah posting subledger.** |

**Jawaban Tegas Langkah 2.1 (`TERVERIFIKASI`):** Anomali `2240010` (`+55.000.000` sen), `2240016` (`+148.000.000` sen), dan `5500015` (`sum_d=50jt` vs `sum_k=170jt`) **100% disebabkan oleh filter query naif `is_void=0` tanpa mengecualikan `reversal_of_kode IS NOT NULL`**, bukan akibat overpayment/double-settlement/kesalahan posting di subledger (`DB-04`).

---

### 2.2 Rekonsiliasi `1125020` (Dana Kerja) vs `petty_cash` & 3 Pembayaran AP `KAS_KECIL`

1. **Rekonsiliasi GL `1125020` (`DB-05`):**
   - Dilaporkan `280.707.200` sen berasal dari query naif `is_void=0`: Normal KASKECIL net `+570.907.200` + AP `KAS_KECIL` `-34.000.000` + **Reversal bias `-256.200.000`** (`177.250.000 D - 433.450.000 K`) = `280.707.200` sen.
   - **Saldo GL `1125020` sebenarnya** (`SUM(D) - SUM(K)` seluruh mutasi / normal non-void): `792.550.000 - (221.642.800 + 34.000.000)` = **`536.907.200` sen**.
2. **Rekonsiliasi Subledger `petty_cash` (`33` baris) + `petty_cash_lines` (`8` baris):**
   - `18 KELUAR` aktif (`14 OUTSTANDING` + `1 PARTIAL` `KKCRMB-2609-011` + `3 LUNAS`, tidak termasuk 2 `PENDING` [`KKCRMB-2609-009` `7.000.000`, `2609-010` `27.000.000`] & 6 `VOID` — total nominal 18 `KELUAR` non-void/non-pending = **`792.550.000` sen**).
   - Total `petty_cash_lines` aktif (`8` baris):
     - Realisasi LPJ (`PTJRMB`): `50.000.000 + 120.000.000 + 4.000.000 + 1.642.800 + 46.000.000 = 221.642.800` sen.
     - Pemakaian AP `KAS_KECIL`: `PAYRMB-2609-008` (`18.000.000`, `KKCRMB-2609-011`) + `PAYRMB-2609-009` (`12.000.000`, `KKCRMB-2609-011`) + `PAYRMB-2610-005` (`4.000.000`, `KKCRMB-2610-001`) = **`34.000.000` sen**.
     - Total terpakai SL = `255.642.800` sen -> Sisa terbuka Subledger `petty_cash` = `792.550.000 - 255.642.800` = **`536.907.200` sen** (**Selisih GL vs SL = `0` sen**).
3. **Verifikasi Kode AP `KAS_KECIL` ([purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py#L1402-L1608), `#L1703-L1783`):** Pembayaran AP `KAS_KECIL` mengkredit `1125020` di GL **sekaligus** menyisipkan baris realisasi ke `petty_cash_lines` via mekanisme *auto-drain* FIFO serta memperbarui `petty_cash.status`; demikian pula saat void (`REV-PAYRMB-*` negatif di `petty_cash_lines` + hitung ulang status). **Tidak ada selisih permanen SL vs GL dari jalur AP `KAS_KECIL`.**

---

### 2.3 Rekonsiliasi & Penelusuran Siklus `Kasbon` (`1125010`)

1. **Rekonsiliasi GL `1125010` (`DB-06`):**
   - Dilaporkan `45.000.000` sen berasal dari query naif `is_void=0`: Normal `KASBON` `+330.000.000` + Normal `UPAH` `-160.000.000` + **Reversal bias `-125.000.000`** (`REV-KSBRMB-2609-001/002` `-140.000.000` + `REV-UPHRMB-2610-004` `+15.000.000`) = `45.000.000` sen.
   - **Saldo GL `1125010` sebenarnya** = `330.000.000 - 160.000.000` = **`170.000.000` sen** (Debit neto).
2. **Rincian Per Pekerja/Karyawan & TEMUAN KRITIS NYATA (`TKGRMB-WAR003`):**
   - `TKGRMB-IMA006`: Kasbon `25M + 25M + 150M = 200.000.000` sen; Potong Upah Posted `5M + 25M + 5M + 25M + 5M + 5M + 5M = 75.000.000` sen -> Saldo = **`+125.000.000` sen**.
   - `TKGRMB-NAH001`: Kasbon `70M + 40M = 110.000.000` sen; Potong Upah Posted `15M + 15M + 15M = 45.000.000` sen -> Saldo = **`+65.000.000` sen**.
   - `TKGRMB-TUK007`: Kasbon `KSBRMB-2611-001 = 20.000.000` sen; Potong Posted `0` sen (ada `10M` di Draft `UPHRMB-2611-005`) -> Saldo = **`+20.000.000` sen**.
   - **`TKGRMB-WAR003` (DEFECT PRODUKSI NYATA):** **0 baris di tabel `kasbon`**, namun terdapat `pot_kasbon` `20.000.000` sen x 2 (**`40.000.000` sen**) sudah **Posted** di `UPHRMB-2610-020` & `UPHRMB-2611-001` (serta `40.000.000` sen lagi menunggu di Draft `UPHRMB-2611-003` & `UPHRMB-2611-005`), mengakibatkan saldo GL `1125010` milik `TKGRMB-WAR003` bernilai **minus `-40.000.000` sen** (saldo Kredit pada akun Aset!). Sum total = `125M + 65M + 20M - 40M = +170.000.000` sen (`TERVERIFIKASI`).

---

## 3. Langkah 3–5: Peta Pemanggil, Uji Kesetaraan, 10 Dimensi Void, & Matriks `bank_statements`

### A. Peta Pemanggil & Kontrak API Utama
- **Payroll Bulanan (`GAJI`):** `payroll_api_router.py` (`/api/payroll/gaji*`) -> `GajiService` -> `GajiRepository`, `pph21_calculator`, `bpjs_calculator`, `statutory_repo`, `write_journal`/`void_journal` -> FE `GajiKantorPage.jsx`.
- **Gaji Mingguan (`GAJI_MINGGUAN`):** `payroll_api_router.py` (`/api/payroll/gaji-mingguan*`) -> `GajiMingguanService` -> `GajiMingguanRepository` -> FE `GajiMingguanPage.jsx`. *(Tanpa PPh 21/BPJS saat mingguan; dikonsolidasi opsional ke `GAJI` bulanan).*
- **Upah Lapangan (`UPAH`):** `payroll_api_router.py` (`/api/payroll/upah*`) -> `UpahService` -> `UpahRepository`, `pph21_calculator`, `bpjs_calculator`, `statutory_repo` -> FE `UpahLapanganPage.jsx`.
- **Pembayaran Payroll (`PAYROLL_PAYMENT`):** `payroll_payment_router.py` (`/api/payroll/payments*`) -> `PayrollPaymentService` -> `PayrollPaymentRepository`, `claim/unclaim_bank_statement*`, `write_journal`/`void_journal` -> FE `PayrollPaymentsPage.jsx`.
- **Kasbon (`KASBON`):** `payroll_api_router.py` (`/api/payroll/kasbon*`) -> `KasbonService` -> `KasbonRepository`, `verify_and_claim_bank_statement`/`unclaim_bank_statement_by_ref`, `write_journal`/`void_journal` -> FE `KasbonPage.jsx`.
- **Setoran Pajak/BPJS Payroll:** `payroll_tax_report_api.py` -> `core/tax_settlement_service.py` -> `tax_settlement_header/lines` -> FE `LaporanPajakGajiPage.jsx`.
- **Kas Kecil (`KASKECIL`):** `routes/petty_cash_api.py` (`/api/petty-cash*`) & `routes/purchase_api.py` (jalur AP `KAS_KECIL`) -> FE `KasKecilPage.jsx`, `KasKecilLaporanPage.jsx`, `PurchasePaymentsPage.jsx`.
- **Kas/Bank & Rekonsiliasi:** `banking/routes/bank_api_router.py`, `banking/services/*`, `core/reconciliation_service.py`, `core/parsers/bank_parser.py`, `routes/bank_account_api.py`, `routes/transactions_api.py`, `routes/journal_api.py` -> FE `BankAccountsPage.jsx`, `BankImportPage.jsx`, `BankStatementsPage.jsx`, `BankReconciliationPage.jsx`, `KasMasukPage.jsx`, `KasKeluarPage.jsx`.

### B. Uji Kesetaraan Fungsi Bersama Lintas Payroll (`payroll_orchestrator` + `PayrollPaymentService` + `kasbon_fifo`)
1. **Fungsi Kalkulator Pajak/BPJS (`payroll_orchestrator.calculate_all`) dipakai bersama `GajiService` & `UpahService`:**
   - **Alasan dipakai bersama:** Menghindari duplikasi aturan PMK 168/2023 & PP 44/46/2015 serta MTD akumulasi.
   - **Efek Akuntansi:** Sama-sama membaca `payroll_pph21_results` & `payroll_bpjs_results`, tetapi keduanya membypass status NPWP dengan hardcode **`npwp_ada=1`** (`upah_service.py:330`, `gaji_service.py:385`), berbeda dari profil master `employees`/`workers` (`npwp_ada=0`).
   - **Kontrak Pemanggil:** Aman untuk `source_type` `'GAJI'` vs `'UPAH'` (`TER_BULANAN` vs `TER_HARIAN`), namun `GajiMingguanService` tidak memanggilnya (murni tunai tanpa PPh 21/BPJS).
   - **Sinkronisasi Perubahan:** `UpahService` & `GajiService` identik dalam melepas `pot_kasbon` non-blocking (`kasbon_warning`), namun `GajiMingguanService` tidak memanggil cek kasbon sama sekali.
2. **Fungsi Pembayaran Bersama (`PayrollPaymentService`):**
   - Dipakai seragam untuk `GAJI`, `UPAH`, dan `GAJI_MINGGUAN` via kamus `_TARGETS` dan `_SQL_LINE_NETTO_FORMULA` (`payroll_payment_service.py:24-41`). **Setara secara akuntansi** (`Debit` hutang `2240010`/`2240016` sebesar hak bersih, `Kredit` Kas/Bank, mengawal `verify_posted_payroll_liability_parity`, serta melepaskan klaim `bank_statements` sebelum `void_journal`).

### C. Evaluasi Singkat 10 Dimensi Void & 4 Uji Anti-Regresi
- **Void Sebelum vs Sesudah Dibayar / Tax Settlement:** `del_upah`, `del_gaji`, `del_gaji_mingguan` memblokir `409` bila ada `Payment Posted`; `del_upah` & `del_gaji` memblokir `409` bila masuk `tax_settlement_lines` (`DRAFT`/`POSTED`).
- **Perbedaan Draft Void (`DELETE` fisik vs `Status='Void'`):** `del_gaji_mingguan` men-**`DELETE` fisik** baris Draft (`gaji_mingguan_service.py:359-360`), sedangkan `del_upah` & `del_gaji` mempertahankan record dengan `status='Void'` dan membakar nomor resmi `UPHRMB`/`GAJRMB` sejak Draft.
- **Period Lock:** `void_journal()` memeriksa period lock pada dokumen Posted; **`refund_global` pada Kas Kecil tidak memeriksa `check_period_lock` sama sekali**.
- **Anti-Regresi & `DELETE /api/transactions/{id}`:** `del_transaction` mengizinkan `modul in ('JU','GENERAL','KM','KK','test')` — modul Quick Adjust (`bank_statements`) dan `KAS_MASUK/KELUAR` memakai `JU`/`KM`/`KK`. Quick Adjust terlindung oleh `bank_statements` guard di `void_journal`, namun manual `KK` tetap dapat mendebet akun kontrol subledger tanpa blokade pada `_check_cash_outward_guard`.

### D. Matriks `claim`/`unclaim` `bank_statements` Lintas Modul (100% Pemanggil Repositori — `K-12`)

| Modul / Endpoint | Nilai `ref_module` Saat `claim` | Nilai `ref_kode` Saat `claim` | `unclaim` Saat `Void`/`Update` | Risiko Deadlock / Asimetri |
|---|---|---|---|---|
| **Bank Reconciliation (`reconciliation_service`)** | `'journal'` (`:355`, `:431`, `:627`) | `jh.kode` (`link_02 = jl.id`) | `execute_unmatch` (`:681`, `:708`): HANYA `ref_module='journal'` (menolak non-`journal`) | **Tinggi:** Jika transaksi `kasbon`, `petty_cash`, atau `payment_out_header` dibuat tanpa `ref_bank_index` lalu dicocokkan via Rekonsiliasi Bank, `ref_module` menjadi `'journal'`, bukan modul asalnya! **Sudah terjadi di DB prod.** |
| **Payroll Payment (`PayrollPaymentService`)** | `'journal'` (`:700`) | `payment['journal_kode']` | `unclaim_bank_statement_by_ref(ref_module='journal', ref_kode=payment['journal_kode'])` (`:673`) sebelum `void_journal` | **Aman & Simetris.** (12 baris `PAYRMB` di DB prod memakai `'journal'`). |
| **Kasbon (`KasbonService`)** | `'kasbon'` (`:301`, `:417`) | `kasbon.kode` | `del_kasbon` (`:582`) HANYA unclaim `ref_module='kasbon', ref_kode=kasbon_kode` | **CRITICAL DEADLOCK:** 5 Kasbon di DB prod (`KSBRMB-2609-003/004/005`, `2610-001/002`) diklaim sebagai `ref_module='journal'`. `del_kasbon` gagal unclaim -> `void_journal` menolak 400! Selain itu `post_pelunasan` tidak mendukung `ref_bank_index`. |
| **Kas Kecil (`petty_cash_api.py`)** | `'petty_cash'` (`:971`, `:1101`, `:1202`) | `petty_cash.index_id` | `update` (`:1095`) / `cascade_void` (`:1811`) / `del_petty_cash` (`:1901, :1931`) HANYA unclaim `ref_module='petty_cash'` | **HIGH DEADLOCK:** `KKCRMB-2609-006/007` di prod diklaim rekonsiliasi sbg `ref_module='journal'`; `cascade_void` juga terblokir oleh guard `:1882` bila sudah ada settlement/refund. |
| **Petty Cash Refund (`refund_global`)** | `'petty_cash_refund'` (`:1691`) | `jnl_kode` (`PAYRMB-*`) | Hanya di `cascade_void_petty_cash` (`:1824`) | **CRITICAL:** Tidak ada endpoint void khusus untuk refund; `cascade_void` induk pun diblokir di `:1882`! |
| **Pembayaran AP & Cash Purchase (`purchase_api.py`)** | `'payment_out_header'` (`create_instant_cash_purchase:2063`, `create_payment_out`) | `pay_kode` | `void_payment_out` (`:1709`) HANYA unclaim `ref_module='payment_out_header'` | **HIGH:** Jika `PAYRMB` AP dicocokkan manual di Rekonsiliasi Bank (`ref_module='journal'`), void AP akan deadlock di `void_journal` (berbeda dengan AR `sales_api` / `customer_dp_api` / `direct_sales_api` yang melepaskan keduanya). |
| **Pembayaran AR (`sales_api.py`)** | `'payment_in_header'` (`:1622`, `arah='CR'`) | `pay_kode` | **Simetris Ganda (`:1710, :1713`):** Melepas `'payment_in_header'` **DAN** `'journal'` sebelum `void_journal` | **Aman (Referensi Baku).** |
| **Uang Muka Customer (`customer_dp_api.py`)** | `'payment_in_header'` (saat klaim DP) | `dp_kode` | **Simetris Ganda (`:1398, :1401`):** Melepas `'payment_in_header'` **DAN** `'journal'` (`dp_hdr["journal_kode"]`) | **Aman (Referensi Baku).** |
| **Penjualan Tunai/POS (`direct_sales_api.py`)** | `'payment_in_header'` | `pay_kode` | **Simetris Ganda (`:976, :979`):** Melepas `'payment_in_header'` **DAN** `'journal'` (`inv["journal_kode"]`) | **Aman (Referensi Baku).** |
| **Kwitansi Termin Proyek (`contractor_billing_api.py`)** | Tidak memanggil `claim_bank_statement` | *(Guard baca `:2196` `WHERE ref_kode = ?`)* | Tidak memanggil `unclaim` langsung; blokir void 400 bila masih ada `bank_statements` tertaut | **Aman sebagai guard** (pelunasan bank termin dilepas via modul Bank/Receipt terlebih dahulu). |
| **Setoran Pajak/BPJS (`tax_settlement_service.py`, `commercial_tax_settlement_service.py`)** | **0 panggilan** (tidak menerima `ref_bank_index`) | *(N/A)* | **0 panggilan** (`tax_settlement` dicocokkan terpisah di Rekonsiliasi Bank sbg `'journal'`) | **Asimetri Terkontrol:** Void setoran pajak tetap tertahan `void_journal` bila jurnalnya sudah direkonsiliasi di `bank_statements` sampai dilakukan `execute_unmatch`. |
| **Wrapper Kompatibilitas (`banking/repositories/statement_repo.py`)** | `'journal'` (`mark_statement_posted:165-173`) | `jh_kode` | *(N/A — endpoint `/statements/post` & `/recall` sudah `410 Gone`)* | Wrapper masih dipertahankan untuk kompatibilitas internal (`claim_bank_statement`). |

### E. Audit Bank Import & Idempotensi (`K-13`)
- **Status Evaluasi (`core/parsers/bank_parser.py` & `banking/services/import_service.py`):** **`BERSIH / TERVERIFIKASI`** — nol indikasi cacat pembulatan atau hilangnya duplikat/ping-pong.
- **Presisi Moneter & Kontrol Saldo:** Parser (`bank_parser.py:10-23, 110-131`) membaca nominal menggunakan `Decimal`, lalu `import_service.py` mengonversi via `to_sen()` ke integer sen tanpa `float`, memverifikasi total mutasi `DB`/`CR` vs rekap CSV (`:112-117`), `saldo_awal + total_cr - total_db == saldo_akhir` (`:118-121`), rantai saldo berjalan tiap baris (`:123-129`), serta rantai saldo berkesinambungan terhadap data `bank_statements` yang sudah ada di DB (`:259-285`).
- **Idempotensi & Presisi Mutasi Identik / Ping-Pong Hari Sama:** Setiap transaksi diberi SHA-256 `content_hash` (`account_id|tanggal|nominal_q|arah|norm_ket|norm_cabang|saldo_setelah_q`, `:16-58`) serta dicocokkan terhadap penghitung kemunculan `fin_key` `(tanggal, nominal_sen, arah, saldo_setelah_sen)` (`existing_fin_counts` vs `seen_fin_counts`, `:180-196`). Komentar eksplisit `:236-237` menjaga agar hash/count pra-impor tidak dimutasi di tengah loop sehingga transaksi *same-day ping-pong* tetap tersimpan. Jika ditemukan perbedaan teks/cabang pada `fin_key` yang sudah ada, transaksi di-`rollback()` (`:287-288`) kecuali prefix nama file `[APPROVED_HASH_DIFF]` diberikan (`:67-69`).

### F. Audit Transfer Antar-Kas / Bank (`K-14` -> `F-05A-17`)
- **Cakupan Endpoint & UI:** Hasil pencarian di seluruh router backend (`banking/`, `routes/`, `payroll/`) dan menu `frontend-v2/src/` memastikan **tidak ada endpoint API maupun menu UI khusus untuk Transfer Antar-Kas / Antar-Rekening Bank**.
- **Blokade Guard `KK` & `KM`:** `_check_cash_outward_guard` (`core/journal_service.py:488-492`) melarang akun Kas/Bank berada di sisi Debit pada voucher `KK`, dan `_check_cash_inward_guard` (`:569-573`) melarang akun Kas/Bank di sisi Kredit pada voucher `KM`.
- **Dampak Operasional:** Satu-satunya jalur sah pencatatan transfer kas $\leftrightarrow$ bank atau antar-bank adalah **Jurnal Umum (`JU`)** (`POST /api/journal` di `routes/journal_api.py:120-161` atau `POST /api/transactions` dengan `modul='JU'`). Jalur `JU` menulis `source_type='journal_api'` / `'transactions_api'`, sehingga kategori `"bank_transfer_internal"` pada `routes/arus_kas_api.py:73, 148` tidak pernah terpanggil otomatis.

---

## 4. Daftar Temuan Terklasifikasi (`F-05A-01` s/d `F-05A-18`)

*Kode Penyebab:* **A**=Penyatuan/kopling berlebih, **B**=Siklus dipadatkan, **C**=Cara kerja berbeda antar modul, **D**=Kesalahan lokal, **E**=Data/konfigurasi salah, **F**=SOP belum ada, **G**=Data historis kotor.

### F-05A-01 — `void_journal()` Menimbulkan Bias Sistemik pada Seluruh Query `is_void=0` Tanpa Filter `reversal_of_kode`
- **Severity:** `HIGH` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `C` (Cara kerja berbeda antara penulis `void_journal` & pembaca laporan/rekonsiliasi)
- **Kaitan Akar Bersama:** Akar tunggal dari anomali saldo operan `2240010` (`+55jt`), `2240016` (`+148jt`), `5500015` (`-120jt`), `1125020` (`-256,2jt`), dan `1125010` (`-125jt`), **SEKALIGUS** cacat logika pada pencocokan bank (`F-05A-03`).
- **Dampak DB Production:** `core/journal_service.py:257-277` menulis baris `REV-*` dengan `is_void=0`. Semua angka menyimpang bila query pembaca tidak menyertakan `reversal_of_kode IS NULL`.
- **Bukti Rujukan:** `DB-04`, `DB-05`, `DB-06`, `K-01`.
- **Rekomendasi Keranjang:** Standarisasi seluruh query aktif GL/modul agar memakai predikat seragam `is_void = 0 AND COALESCE(reversal_of_kode, '') = ''` (atau helper tunggal query GL aktif).

### F-05A-02 — Potongan Kasbon Tidak Diblokir Saat Saldo Tidak Cukup -> Aset Piutang Kasbon Minus (`TKGRMB-WAR003` `-40.000.000` sen)
- **Severity:** `CRITICAL` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `D` (Kesalahan lokal — validasi diubah menjadi peringatan non-blocking)
- **Kaitan Akar Bersama:** Mengakibatkan pelanggaran *Negative Asset/Money Exploit* lintas `upah_service.py`, `gaji_service.py`, dan `gaji_mingguan_service.py`.
- **Dampak DB Production:** Pekerja `TKGRMB-WAR003` memiliki **0 baris** di tabel `kasbon`, namun dipotong `20.000.000` sen x 2 (**`40.000.000` sen**) di `UPHRMB-2610-020` & `UPHRMB-2611-001` (saldo `1125010` menjadi Kredit `40jt`), plus `40.000.000` sen lagi menunggu di Draft `UPHRMB-2611-003` & `2611-005` (`upah_service.py:439-444`, `gaji_service.py:502-507`). `gaji_mingguan_service.py` tidak mengecek saldo kasbon sama sekali.
- **Bukti Rujukan:** `DB-06`, `K-02`, `K-03`.
- **Rekomendasi Keranjang:** Ubah *kasbon exceeded* dari warning pasif menjadi hard guard (`HTTPException 400`), kecuali bila ada modul pengakuan utang pekerja lain dengan SOP eksplisit; bersihkan Draft `UPHRMB-2611-003/005` dan lakukan koreksi akuntansi resmi terhadap `UPHRMB-2610-020` & `2611-001`.

### F-05A-03 — Pencocokan Rekonsiliasi Bank Mengikutsertakan Jurnal `REV-*` & 1 Baris `REV-KKRMB-2609-004` Sudah Terklaim `POSTED`
- **Severity:** `CRITICAL` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `C` + `D`
- **Kaitan Akar Bersama:** Akar bersama `F-05A-01` (`is_void=0` tanpa `reversal_of_kode IS NULL`) di `core/reconciliation_service.py:126, 278, 342, 424`.
- **Dampak DB Production:** 11 jurnal `REV-*` muncul sebagai kandidat valid di akun `1110010` (`DB-07`). **`BSLRMB-2609-063` (`250.000` sen) SUDAH mengklaim `REV-KKRMB-2609-004`** (`status='POSTED'`). Karena `finalize_bank_reconciliation` (`:892`) dan `get_reconciliation_report` (`:1290`) mengecualikan `REV-*` dari `book_rows`, maka saat finalisasi 2026-09 akan timbul selisih permanen *Matched vs Book*.
- **Bukti Rujukan:** `DB-07`, `K-09`.
- **Rekomendasi Keranjang:** Tambahkan `AND COALESCE(jh.reversal_of_kode,'')=''` di `suggest_auto_matches`, `get_manual_match_candidates`, `execute_manual_match`, & `execute_batch_match`; lakukan peninjauan operasional `BSLRMB-2609-063` & `REV-KKRMB-2609-004`.

### F-05A-04 — Deadlock `unclaim_bank_statement` Saat Void Lintas Jalur (`kasbon`, `petty_cash`, AP `payment_out_header`)
- **Severity:** `CRITICAL` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `C` (Asimetri `ref_module` antara modul asal & rekonsiliasi bank)
- **Kaitan Akar Bersama:** Ketidaksinkronan `ref_module` antara `audit_links.py` dengan `reconciliation_service.py` (dibandingkan pola ganda `sales_api.py`).
- **Dampak DB Production:** 5 Kasbon aktif (`KSBRMB-2609-003/004/005`, `2610-001/002`) dan 2 Kas Kecil (`KKCRMB-2609-006/007`) terikat di `bank_statements` dengan `ref_module='journal'`. Void lewat `del_kasbon` atau `del_petty_cash` hanya melepas `'kasbon'`/`'petty_cash'`, sehingga gagal di `void_journal:114` (`400 Integritas Ditolak`). Hal serupa terjadi pada `void_payment_out` AP di `purchase_api.py:1709`. Selain itu, `execute_unmatch` (`reconciliation_service.py:681`) menolak membatalkan match jika `ref_module != 'journal'`.
- **Bukti Rujukan:** `DB-07`, `K-01`, `K-05`, `K-07`, `K-08`, `K-09`.
- **Rekomendasi Keranjang:** Terapkan dual-unclaim (`ref_module` asal + `'journal'` untuk `journal_kode`) seperti `sales_api.py` sebelum `void_journal()`.

### F-05A-05 — Endpoint `refund_global` Kas Kecil Tidak Bisa Di-Void, Tanpa Period Lock, Memblokir Kas Utama `1100010`, & Tidak Membuat Dokumen `payment_in_header`
- **Severity:** `CRITICAL` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `B` + `D`
- **Kaitan Akar Bersama:** Siklus pembatalan Kas Kecil tidak utuh.
- **Dampak DB Production:** Di [petty_cash_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/petty_cash_api.py#L1637-L1748): (1) Menolak `1100010` karena cek `bank_accounts` saja (`:1650`), mustahil setor balik tunai ke Kas Operasional; (2) Mengabaikan `check_period_lock`; (3) Memakai nomor `PAYRMB` tanpa `payment_in_header` dan tanpa endpoint `DELETE/void` refund; (4) `del_petty_cash:1882` memblokir void induk `KELUAR` bila sudah ada settlement/refund, sehingga `cascade_void_petty_cash:1813-1837` (untuk `KELUAR`) berstatus mati/unreachable via API.
- **Bukti Rujukan:** `K-07`.
- **Rekomendasi Keranjang:** Tambah `check_period_lock`, izinkan akun kas (`sumber_dana` jenis `CASH` / `akun_kas`), dan sediakan endpoint void khusus untuk refund dengan penyesuaian kembali status `petty_cash` & `petty_cash_lines`.

### F-05A-06 — `core/journal_service.py:634` (`payload.cost_center`) Membocorkan `cost_center` ke Akun Neraca (BS)
- **Severity:** `HIGH` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `A` (Fallback header ke seluruh baris tanpa memeriksa `report_type == 'PL'`)
- **Kaitan Akar Bersama:** Akar bersama `core/journal_service.py:634` (`cc = l.cost_center or payload.cost_center or None`).
- **Dampak DB Production:** Berpotensi terjadi pada `petty_cash_api.py` (`:1013, 1125`), `transactions_api.py:352`, `journal_api.py:137`, dan **secara eksplisit dilakukan di `reconciliation_service.py:576, 599, 610`** (memasukkan `cost_center` langsung ke `JournalLine` akun Bank `1110010`). Di DB prod saat ini seluruh `petty_cash.cost_center` masih `None`, sedangkan 4 baris kebocoran `cost_center` BS aktif ada di modul `PURCHASE` (`2200010`, `46.050.000` sen — operan 05B).
- **Bukti Rujukan:** `DB-07`, `K-01`, `K-07`, `K-09`, `K-10`.
- **Rekomendasi Keranjang:** Hanya terapkan fallback `payload.cost_center` ke akun `report_type == 'PL'` di `journal_service.py`, dan hapus `cost_center` pada `JournalLine` aset bank di `reconciliation_service.py`.

### F-05A-07 — Hardcode `npwp_ada=1` di `upah_service.py:330` & `gaji_service.py:385`
- **Severity:** `HIGH` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `D` + `F`
- **Kaitan Akar Bersama:** Menyimpang dari data master `employees`/`workers` (`npwp_ada = 0` pada seluruh 3 karyawan & 10 pekerja di DB prod).
- **Dampak DB Production:** Saat ini `status_pemotong_pph21='0'`, sehingga semua `pot_pph21_sen=0` (`DB-07`). Namun begitu perusahaan mengaktifkan pemotongan PPh 21, `npwp_ada=1` mengabaikan `PPH21_NON_NPWP_FACTOR` (`12000` bp = 1.2x) di `pph21_calculator.py:279`. *(Lihat juga `SOP TIDAK DIDEFINISIKAN` mengenai kebijakan pasca-NIK-NPWP UU HPP / PMK 168/2023)*.
- **Bukti Rujukan:** `DB-07`, `K-02`, `K-03`.
- **Rekomendasi Keranjang:** Gunakan nilai aktual profil master serta putuskan kebijakan bisnis apakah faktor penalti non-NPWP `1.2x` masih diaktifkan atau dinonaktifkan sesuai regulasi NPWP/NIK terbaru.

### F-05A-08 — Hardcode String Metode Pembayaran `'CASH'` di Kasbon & Ketidaksinkronan Master `payment_methods`
- **Severity:** `MEDIUM` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `C` + `E`
- **Dampak DB Production:** Tabel `payment_methods` memiliki 5 kode (`CASH_BANK`, `POTONG_DP`, `KAS_KECIL`, `TRANSFER`, `TUNAI`) — **TIDAK ADA kode `'CASH'`** dan kolom `akun_debet_default` semua kosong (`""`). Namun `kasbon_service.py:210, 470` dan `KasbonPage.jsx:124, 194` men-hardcode `'CASH'`.
- **Bukti Rujukan:** `DB-07`, `K-05`, `K-10`.
- **Rekomendasi Keranjang:** Selaraskan FE & BE agar membaca `sumber_dana` / `payment_methods` resmi (`TUNAI` / `CASH_BANK`) tanpa hardcode `'CASH'`.

### F-05A-09 — Ketidakkonsistenan Penomoran Draft & Perlakuan Void Draft Antar 3 Jenis Payroll
- **Severity:** `MEDIUM` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `C`
- **Dampak DB Production:** `GajiService` (`1026`) & `UpahService` (`891`) langsung mengambil nomor resmi `GAJRMB`/`UPHRMB` saat status `Draft` (di DB prod `UPHRMB-2611-003..007` adalah Draft), dan menandai `status='Void'` saat dihapus; sementara `GajiMingguanService` memakai prefix `DFT-GJM-` dan melakukan **hard `DELETE` fisik** di `del_gaji_mingguan:359-360` (audit trail `DELETE`).
- **Bukti Rujukan:** `DB-04`, `K-02`, `K-04`.
- **Rekomendasi Keranjang:** Samakan seluruh jalur Draft payroll memakai prefix `DFT-*` terlebih dahulu dan seragamkan kebijakan soft-void non-GL vs delete draft.

### F-05A-10 — Hilangnya Filter `branch_id` pada `UpahRepository`, `GajiRepository`, `GajiMingguanRepository` (`get_headers`/`get_lines`), dan `_resolve_credit_coa` Kasbon
- **Severity:** `MEDIUM` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `D`
- **Dampak DB Production:** Pada DB prod baru terdapat 1 cabang aktif (`10000`), sehingga belum terjadi kebocoran lintas cabang; namun di arsitektur multi-cabang (`node identity`), query read di repositori payroll dan lookup `bank_accounts` di `kasbon_service.py:204` belum memfilter `branch_id`.
- **Bukti Rujukan:** `upah_repo.py:7-22`, `gaji_repo.py:7-15`, `gaji_mingguan_repo.py:7-15` (`K-11`), dan `kasbon_service.py:204` (`K-05`).
- **Rekomendasi Keranjang:** Terapkan `branch_id = get_current_branch_id(c)` pada query list/detail repositori payroll dan validasi rekening aktif.

### F-05A-11 — Injeksi Literal Suffix `" nd"` Otomatis pada Keterangan Pertanggungjawaban Kas Kecil
- **Severity:** `LOW` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `D` (Sisa artifak/penanda developer di produksi)
- **Dampak DB Production:** Seluruh 6 dokumen `PTJRMB-*` di DB prod dan jurnal GL-nya mengandung akhiran `" nd"` (misalnya `"Operasional Lingkungan nd"`, `"Kontrakkan nd"` — `DB-05`), berasal dari `petty_cash_api.py:1445, 1447`.
- **Bukti Rujukan:** `DB-05`, `K-07`.
- **Rekomendasi Keranjang:** Hapus injeksi paksa suffix `" nd"`.

### F-05A-12 — Kontrak `petty_cash_api`: `tipe` Tidak Divalidasi Enum di Pydantic, Draft LPJ Pakai Timestamp 1 Detik, & Data Historis `link_01='1125020'` pada `KKCRMB-2610-002`
- **Severity:** `MEDIUM` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `D` + `G`
- **Dampak DB Production:** `PettyCashBody.tipe` (`petty_cash_api.py:42`) bertipe `str` bebas tanpa Enum/Literal, sehingga `create_petty_cash` (`:1011`) men-generate status `OUTSTANDING` tanpa jurnal jika `tipe != 'KELUAR'`; Draft LPJ (`:1388`) memakai `DRF-PTJWB-{ts_compact}` alih-alih `numbering_rules`; `KKCRMB-2610-002` di prod DB menyimpan `link_01='1125020'` (meski jurnal GL-nya sudah benar: Debit `1125020` `4.000.000` sen & Kredit `1110010` `4.000.000` sen).
- **Bukti Rujukan:** `DB-05`, `K-07`.
- **Rekomendasi Keranjang:** Validasi `tipe` melalui Enum Pydantic, pakai sequence generator resmi atau penomoran aman kolisi, dan perbaiki `link_01` metadata pada update/migrasi pembersihan bila diperlukan.

### F-05A-13 — `KK` (`_check_cash_outward_guard`) & `JU` Manual Tidak Memblokir Debet Langsung ke Akun Kontrol Subledger (`1125010`, `1125020`, `2240010`, `2240016`)
- **Severity:** `MEDIUM` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `C` + `D`
- **Dampak DB Production:** Berbeda dengan `execute_quick_adjustment` (`core/reconciliation_service.py:517-556`) yang membatasi akun lawan ke kategori `PL` non-modul dan `_check_cash_inward_guard` pada `KM` (`core/journal_service.py:503-595`) yang memblokir `protected_coa_set` di sisi Kredit, guard `_check_cash_outward_guard` pada `KK` (`core/journal_service.py:428-501`) hanya mewajibkan Kas/Bank di sisi Kredit tanpa memblokir akun kontrol subledger di sisi Debit; demikian pula jurnal manual `JU` (`routes/transactions_api.py:348-374`, `routes/journal_api.py:120-161`) memperbolehkan debet/kredit langsung ke `1125010`/`1125020`/`2240010`/`2240016` sehingga berisiko memicu selisih permanen SL vs GL. *(Catatan: `_check_cash_outward_guard` & `_check_cash_inward_guard` berada di `core/journal_service.py`, bukan di `routes/transactions_api.py`. Di DB prod saat ini 0 selisih SL-GL dari jalur `KK`/`JU`).*
- **Bukti Rujukan:** `K-09`, `K-10`, `K-14`, `DB-07`.
- **Rekomendasi Keranjang:** Terapkan daftar akun terproteksi subledger (melalui `anchor_1` atau `settings`) secara simetris pada `KK` dan `JU` manual di `core/journal_service.py` agar transaksi manual tidak membypass modul operasional.

### F-05A-14 — Casting `float()` pada API Laporan Rekonsiliasi Bank & Perhitungan `Math.round(parseFloat(...))` di Frontend
- **Severity:** `LOW` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `C`
- **Dampak DB Production:** `core/reconciliation_service.py` (`_build_report_line:1096-1130` & `get_reconciliation_report:1428-1442`) melakukan konversi nominal sen -> `float` pada output JSON, dan halaman FE (`GajiMingguanPage.jsx:500-512`, `UpahLapanganPage.jsx:446-472`, `GajiKantorPage.jsx:83-96`, `KasKecilPage.jsx:480-501, 754-768`) menghitung ulang total dengan `parseFloat`/`Math.round`. (Nilai otoritatif DB tetap integer sen, belum terjadi selisih pembulatan pada data prod saat ini).
- **Bukti Rujukan:** `K-09`, `K-10`.
- **Rekomendasi Keranjang:** Gunakan integer sen atau string desimal terformat tetap dari backend sebagai *single source of truth*.

### F-05A-15 — Pelanggaran Screen-First Preview (Forced PDF Download) & Residu Endpoint `410 Gone` di Frontend API Client
- **Severity:** `MEDIUM` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `B` + `G`
- **Dampak:** `UpahLapanganPage.jsx:748` (`postDownloadFile` `/slip-print`), `KasKecilLaporanPage.jsx:76` (`downloadFile`), `bank.js:31` (`downloadFile` `/reports/pdf/bank-statement`), dan `payroll.js:54,57,64,67,81,84,104,107,117` (`/voucher-preview`, `/slip-preview`, `/disbursement-preview`, dll.) langsung mengunduh file PDF tanpa pratinjau layar interaktif (WYSIWYG). Selain itu `bank.js:23-24` masih mengekspor `postStatements` & `recallStatements` yang di backend sudah mengembalikan `410 Gone`.
- **Bukti Rujukan:** `K-10`.
- **Rekomendasi Keranjang:** Pindahkan preview cetak ke modal WYSIWYG *screen-first* sesuai kontrak dokumen cetak ERP, dan hapus fungsi mati `postStatements`/`recallStatements` di `bank.js`.

### F-05A-16 — Data Historis `upah_lines.worker_kode IS NULL` pada Seluruh 52 Baris `Posted` & 1 `Void`
- **Severity:** `INFO` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `G` (Data historis kotor pra-patch)
- **Dampak DB Production:** Seluruh 52 baris `upah_lines` berstatus `Posted` & 1 `Void` memiliki `worker_kode = NULL` (masih teresolusi lewat `member_id -> labor_members.worker_kode` pada UI/payment), sedangkan seluruh 15 baris `Draft` terbaru sudah terisi `worker_kode` non-null (`DB-06`).
- **Bukti Rujukan:** `DB-06`.
- **Rekomendasi Keranjang:** Jika ada pembaruan data historis pada fase remediasi terpisah, sinkronkan `worker_kode` dari `labor_members` untuk konsistensi pelaporan langsung.

### F-05A-17 — Ketiadaan Modul/Endpoint Khusus Transfer Antar-Kas/Bank & Kategori Mati `bank_transfer_internal` di Arus Kas
- **Severity:** `MEDIUM` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `B` + `F` (Siklus dipadatkan ke `JU` manual; SOP & UI transfer belum didefinisikan)
- **Dampak:** Tidak ada endpoint API maupun menu Frontend untuk transfer kas $\leftrightarrow$ bank / antar-bank, sementara guard `KK` dan `KM` di `core/journal_service.py:488-492, 569-573` memblokir transfer kedua sisi. Operator terpaksa memakai `JU` (`source_type='journal_api'`/`'transactions_api'`), sehingga klasifikasi `"bank_transfer_internal"` di `routes/arus_kas_api.py:73, 148` tidak pernah terisi dan transfer kas-bank harus direkonsiliasi manual per sisi jurnal tanpa tautan transfer berpasangan.
- **Bukti Rujukan:** `K-10`, `K-14`.
- **Rekomendasi Keranjang:** Tetapkan SOP transfer (`[SOP-05A-05]`); jika disetujui sebagai fitur terpisah, bangun alur transfer khusus yang menghasilkan `source_type='bank_transfer_internal'` serta mendukung pencocokan mutasi bank dua arah (DB & CR).

### F-05A-18 — 23 Kemunculan Fungsi/Operator SQL Non-Portabel SQLite (`substr`/`SUBSTR`/`||`) pada Backend Modul 05A
- **Severity:** `LOW` | **Status Klaim:** `TERVERIFIKASI` | **Penyebab:** `D` (Penggunaan dialek SQL SQLite langsung)
- **Dampak:** Pemindaian seluruh file backend cakupan `05A` menemukan **23 baris** SQL non-portabel pada 4 file: `payroll/repositories/report_repo.py:188` (operator penggabungan string `||`), `payroll/services/owner_payroll_summary_service.py` (15 pemakaian `substr(...)`), `payroll/services/project_labor_matrix_service.py` (4 pemakaian `SUBSTR(...)`), dan `core/reconciliation_service.py` (3 pemakaian `substr(...)`). Berisiko gagal saat migrasi ke PostgreSQL/SQL dialect lain.
- **Bukti Rujukan:** `K-15`.
- **Rekomendasi Keranjang:** Standarisasi ke fungsi ANSI SQL / ORM atau ekstraksi tanggal ISO di lapisan Python sebelum portabilitas DB lintas engine.

---

## 5. Daftar `SOP TIDAK DIDEFINISIKAN` & Usulan Keputusan Bisnis

1. **`[SOP-05A-01]` Penyelesaian Saldo Minus Kasbon `TKGRMB-WAR003` (`-40.000.000` sen Posted & `-40.000.000` sen Draft):**  
   - **Fakta:** `TKGRMB-WAR003` belum memiliki catatan pencairan kasbon (`0` baris), namun telah memotong upah `40.000.000` sen (kemungkinan cicilan kasbon lama sebelum cutover/awal sistem atau salah input pemegang).
   - **Usulan Keputusan:** Owner/Keuangan wajib menentukan: (a) Mencatat Saldo Awal Kasbon `TKGRMB-WAR003` minimal senilai historis sebenarnya, ATAU (b) Mengoreksi/memindahkan potongan pada upah terkait serta menghapus/memperbaiki `pot_kasbon` pada Draft `UPHRMB-2611-003` & `2611-005`.
2. **`[SOP-05A-02]` Kebijakan Penalti PPh 21 Non-NPWP (`120%` / `PPH21_NON_NPWP_FACTOR` vs Padanan NIK-NPWP PMK 168/2023):**  
   - **Fakta:** Kode `upah_service.py:330` & `gaji_service.py:385` men-hardcode `npwp_ada=1`, bertentangan dengan master data (`npwp_ada=0` semua), sementara tabel `tax_rates` masih mengaktifkan `PPH21_NON_NPWP_FACTOR = 12000` bp (`1.2x`).
   - **Usulan Keputusan:** Tetapkan aturan tetap apakah perusahaan menerapkan penalti `120%` saat `npwp_ada=0` ketika nanti `status_pemotong_pph21='1'`, atau menganggap KTP/NIK valid setara NPWP (`100%`) sesuai ketentuan terbaru.
3. **`[SOP-05A-03]` Retensi Audit Draft `GajiMingguan` (`DELETE` Fisik vs Soft-Void `GAJRMB`/`UPHRMB`):**  
   - **Usulan Keputusan:** Tetapkan apakah pembatalan dokumen `Draft` seluruh jenis payroll harus mempertahankan nomor jejak berstatus `Void` atau boleh dihapus fisik sebelum masuk Buku Besar.
4. **`[SOP-05A-04]` Perlakuan Pencocokan Rekening Koran atas `REV-KKRMB-2609-004` (`BSLRMB-2609-063`):**  
   - **Usulan Keputusan:** Verifikasi rekening koran BCA tanggal `2026-09-26` senilai `Rp 2.500,00` (`250.000` sen) untuk menentukan transaksi asli pengganti sebelum finalisasi rekonsiliasi periode `2026-09`.
5. **`[SOP-05A-05]` Tata Kelola & Dokumen Sumber Transfer Antar-Kas/Bank (`JU` vs Modul Transfer Khusus):**  
   - **Fakta:** Tidak ada menu/endpoint khusus transfer antar-rekening atau setor/tarik kas utama $\leftrightarrow$ bank, sehingga hanya bisa melalui `JU` manual dan label `bank_transfer_internal` di Arus Kas (`routes/arus_kas_api.py:73, 148`) tidak terpakai.
   - **Usulan Keputusan:** Tetapkan apakah transfer internal tetap dicatat via `JU` manual (disertai panduan pencocokan di Rekonsiliasi Bank) ATAU dibuatkan formulir/endpoint Transfer Antar-Kas/Bank terdedikasi (`source_type='bank_transfer_internal'`) dengan klaim mutasi bank 2 rekening sekaligus.

---

## 6. Operan ke Tahap 05B (Di Luar Ruang Lingkup 05A)

1. **Verifikasi Trial Balance / Neraca / Laba Rugi / Query Laporan Keuangan Global (`gl_engine/reports.py`, `routes/reports_api.py`, `routes/period_routes.py`):** Pastikan seluruh query laporan keuangan utama dan pemeriksaan tutup periode konsisten mengecualikan `reversal_of_kode IS NOT NULL` (atau menghitung efek neto lengkap tanpa filter parsial `is_void=0` saja) — mengacu pada akar bersama `F-05A-01`.
2. **Audit `PURCHASE` `cost_center` Leakage (`2200010` Hutang Usaha):** Ditemukan 4 baris jurnal `PURCHASE` (`purchase_invoices`) di DB prod yang menempelkan `cost_center = PRYRMB-GLC001` ke akun BS `2200010` (`46.050.000` sen, `DB-07`) akibat fallback `journal_service.py:634` atau pemanggil `purchase_api`. Wajib ditelusuri di modul Pembelian pada Tahap 05B.
3. **Finalisasi Rekonsiliasi Bank `2026-09` dan `2026-10`:** Tabel `bank_reconciliation_header` & `bank_reconciliation_lines` masih berisi `0` baris (`180` baris `bank_statements` masih `STAGING`).

---

## 7. Verifikasi Penutup (SHA256, `git status --short`, & `git diff --stat`)

**Perintah Verifikasi Penutup (`2026-11-24 15:40`):**
```powershell
(Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256) | Format-List
Get-ChildItem "audit_reports\blind_payroll_cash_bank_radius" | Format-Table Name, Length, LastWriteTime -AutoSize
git status --short
git diff --stat
```

**Output Mentah Utuh:**
```text
=== SHA256 ===

Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db

=== FILES ===

Name                                  Length LastWriteTime        
----                                  ------ -------------        
05A_part2a_bukti_db.md                225566 11/24/2026 3:34:34 PM
05A_part2b_bukti_kode.md               84222 11/24/2026 3:39:00 PM
05A_part2c_bukti_kode_lanjutan.md      39791 11/24/2026 3:40:01 PM
05A_payroll_kas_kecil_dan_kas_bank.md  55393 11/24/2026 3:37:47 PM

=== GIT STATUS ===
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? database.sqlite

=== GIT DIFF STAT ===
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md', LF will be replaced by CRLF the next time Git touches it
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          |  93 ++-
 3 files changed, 933 insertions(+), 70 deletions(-)
```
*(Catatan: seluruh 4 berkas lampiran & laporan terkonfirmasi memiliki `0` rujukan artifak sesi sementara serta `0` baris pemotongan `...`; `?? database.sqlite` adalah berkas 0-byte pra-eksisting sejak `11/9/2026` yang dikecualikan saat snapshot commit baseline `26d3693f`.)*

**Status Penutup Tahap 05A:** `SELESAI — REVISI PELENGKAP HOLD TERTUTUP (STRICT READ-ONLY TERJAGA, BASELINE SHA256 IDENTIK)`.
