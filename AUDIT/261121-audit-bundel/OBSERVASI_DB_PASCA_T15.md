# LAPORAN OBSERVASI DB PRODUCTION — TIKET OBSERVASI-DB-01 (FASE A)

**Tanggal Observasi:** `2026-11-19`  
**Target DB:** `dbx\coffee - REMBRANDT.db` (`DBV-87` / `RC29-v9`)  
**Mode Eksekusi:** `100% STRICT READ-ONLY (ZERO MUTATION)`  

---

## 1. BUKTI LINGKUNGAN & INTEGRITAS DATABASE

| Parameter Verifikasi | Hasil Aktual |
|---|---|
| Proses Server (`run_coffee.pyw` / `uvicorn`) | **0 proses aktif** (diverifikasi via `Get-CimInstance Win32_Process` sebelum eksekusi) |
| File Sidecar SQLite (`-wal` / `-shm` / `-journal`) | `wal_exists=False`, `shm_exists=False`, `journal_exists=False` |
| Koneksi SQLite | `sqlite3.connect("file:dbx/coffee - REMBRANDT.db?mode=ro", uri=True, timeout=15.0)` + `PRAGMA query_only = ON;` |
| Baseline SHA256 Wajib | `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` |
| SHA256 Sebelum Query | `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` (`matches_baseline=True`) |
| SHA256 Sesudah Query | `6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648` (`matches_baseline=True`) |
| Konfirmasi Zero Mutation | **`True` (0 bit berubah)** |

---

## 2. OUTPUT VERBATIM LENGKAP (5 BLOK OBSERVASI)

### BLOK 1 — Observasi `F-08` (`coa` & Akun Pendapatan/Beban Bank)

#### COA 4410014 beserta kategori
**Query SQL:**
```sql
SELECT c.*, cat.kode AS cat_kode, cat.nama AS cat_nama,
                   cat.normal_balance, cat.report_type, cat.urutan AS cat_urutan, cat.is_active AS cat_is_active
            FROM coa c
            LEFT JOIN coa_categories cat ON cat.id = c.category_id
            WHERE c.kode = ?
```
**Params:** `["4410014"]`
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 195,
    "kode": "4410014",
    "nama": "non alokasi",
    "category_id": 4,
    "parent_id": 17,
    "is_leaf": 1,
    "is_contra": 0,
    "is_active": 1,
    "keterangan": "",
    "created_at": "2026-11-03 10:59:26",
    "created_by": "ADMIN01",
    "updated_at": "2026-11-03 11:05:20",
    "updated_by": "ADMIN01",
    "version": 1,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "normal_balance": "K",
    "report_type": "PL",
    "cat_urutan": 4,
    "cat_is_active": 1
  }
]
```

#### Hasil `core.settings_hygiene.inspect_coa_links(c, "4410014")`
```json
{
  "coa_exists": true,
  "coa_nama": "non alokasi",
  "coa_active": 1,
  "is_leaf": 1,
  "is_contra": 0,
  "anchor_1": "ROLE_REVENUE_MAIN",
  "report_type": "PL",
  "normal_balance": "K",
  "cat_nama": "Pendapatan",
  "journal_lines_total": 0,
  "journal_lines_active": 0,
  "active_debit_sen": 0,
  "active_kredit_sen": 0,
  "table_refs": {},
  "other_settings_keys": []
}
```

#### journal_lines untuk 4410014
**Query SQL:**
```sql
SELECT jl.*, jh.tanggal, jh.modul, jh.is_void, jh.source_type, jh.source_kode
                FROM journal_lines jl
                LEFT JOIN journal_header jh ON jh.kode = jl.header_kode
                WHERE jl.coa_kode = ?
```
**Params:** `["4410014"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### sales_invoice_lines untuk 4410014
**Query SQL:**
```sql
SELECT * FROM sales_invoice_lines WHERE coa_kode = ?
```
**Params:** `["4410014"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### purchase_invoice_lines untuk 4410014
**Query SQL:**
```sql
SELECT * FROM purchase_invoice_lines WHERE coa_kode = ?
```
**Params:** `["4410014"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### petty_cash_lines untuk 4410014
**Query SQL:**
```sql
SELECT * FROM petty_cash_lines WHERE coa_kode = ?
```
**Params:** `["4410014"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### kwitansi referensi 4410014 (kolom link/anchor)
**Query SQL:**
```sql
SELECT kode, tipe, status, anchor_1, anchor_2, link_01, link_02 FROM kwitansi WHERE anchor_1 LIKE '%4410014%' OR anchor_2 LIKE '%4410014%' OR link_01 LIKE '%4410014%' OR link_02 LIKE '%4410014%'
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### rab_komponen referensi 4410014 (rab_ref_meta/link_02)
**Query SQL:**
```sql
SELECT kode, item_kode, tipe, uraian, rab_ref_meta, link_02 FROM rab_komponen WHERE rab_ref_meta LIKE '%4410014%' OR link_02 LIKE '%4410014%'
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### ahs_coa_mapping_lines untuk 4410014
**Query SQL:**
```sql
SELECT * FROM ahs_coa_mapping_lines WHERE coa_kode = ?
```
**Params:** `["4410014"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### saldo_awal untuk 4410014
**Query SQL:**
```sql
SELECT * FROM saldo_awal WHERE coa_kode = ?
```
**Params:** `["4410014"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### COA ROLE_REVENUE_* / ROLE_EXPENSE_* atau terkait bank/bunga/admin
**Query SQL:**
```sql
SELECT c.id, c.kode, c.nama, c.category_id, cat.kode AS cat_kode, cat.nama AS cat_nama,
                   cat.report_type, cat.normal_balance,
                   c.is_active, c.is_leaf, c.is_contra, c.branch_id, c.anchor_1, c.anchor_2,
                   COALESCE(jl_agg.total_lines, 0) AS jl_total,
                   COALESCE(jl_agg.active_lines, 0) AS jl_active,
                   COALESCE(jl_agg.active_debit_sen, 0) AS jl_active_debit_sen,
                   COALESCE(jl_agg.active_kredit_sen, 0) AS jl_active_kredit_sen
            FROM coa c
            LEFT JOIN coa_categories cat ON cat.id = c.category_id
            LEFT JOIN (
                SELECT jl.coa_kode,
                       COUNT(*) AS total_lines,
                       SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN 1 ELSE 0 END) AS active_lines,
                       SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN jl.debit ELSE 0 END) AS active_debit_sen,
                       SUM(CASE WHEN COALESCE(jh.is_void, 0) = 0 THEN jl.kredit ELSE 0 END) AS active_kredit_sen
                FROM journal_lines jl
                LEFT JOIN journal_header jh ON jh.kode = jl.header_kode
                GROUP BY jl.coa_kode
            ) jl_agg ON jl_agg.coa_kode = c.kode
            WHERE c.anchor_1 IN ('ROLE_REVENUE_MAIN', 'ROLE_REVENUE_OTHER', 'ROLE_EXPENSE_OPERATIONAL', 'ROLE_EXPENSE_OTHER')
               OR LOWER(c.nama) LIKE '%bank%'
               OR LOWER(c.nama) LIKE '%bunga%'
               OR LOWER(c.nama) LIKE '%admin%'
            ORDER BY c.kode
```
**Row Count:** `68`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 2,
    "kode": "11100",
    "nama": "BANK",
    "category_id": 1,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 0,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_HEADER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 35,
    "kode": "1110010",
    "nama": "Bank Operasional 1270290350",
    "category_id": 1,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_BANK_ACCOUNT",
    "anchor_2": null,
    "jl_total": 91,
    "jl_active": 80,
    "jl_active_debit_sen": 9250058957,
    "jl_active_kredit_sen": 7912355121
  },
  {
    "id": 36,
    "kode": "1110011",
    "nama": "Bank Payroll",
    "category_id": 1,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_BANK_ACCOUNT",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 54,
    "kode": "1170010",
    "nama": "Kliring Rekonsiliasi Bank",
    "category_id": 1,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_CLEARING_BANK",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 14,
    "kode": "22500",
    "nama": "PINJAMAN BANK",
    "category_id": 2,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 0,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_HEADER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 64,
    "kode": "2250010",
    "nama": "Hutang Bank Jangka Pendek (< 1 thn)",
    "category_id": 2,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_LOAN_PAYABLE",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 65,
    "kode": "2250011",
    "nama": "Hutang Bank Jangka Panjang (> 1 thn)",
    "category_id": 2,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_LOAN_PAYABLE",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 70,
    "kode": "4400010",
    "nama": "Pendapatan Konstruksi / Fit-Out",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 71,
    "kode": "4400011",
    "nama": "Pendapatan Jasa Desain Arsitektur",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 72,
    "kode": "4400012",
    "nama": "Pendapatan Jasa Pengawasan (Supervisi)",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 73,
    "kode": "4410010",
    "nama": "Penjualan Kabinet & Furniture Custom",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 74,
    "kode": "4410011",
    "nama": "Penjualan Kusen & Pintu Custom",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 193,
    "kode": "4410012",
    "nama": "Penjualan Perkakas, Material & Perlengkapan Retail",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 197,
    "kode": "4410013",
    "nama": "Penjualan Furniture Lepas & Produk Standar",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 195,
    "kode": "4410014",
    "nama": "non alokasi",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_MAIN",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 75,
    "kode": "4420010",
    "nama": "Pendapatan Bunga Bank",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_OTHER",
    "anchor_2": null,
    "jl_total": 1,
    "jl_active": 1,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 25603
  },
  {
    "id": 76,
    "kode": "4420011",
    "nama": "Pendapatan Lain-lain",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_OTHER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 127,
    "kode": "4420012",
    "nama": "Laba Pelepasan Aset Tetap",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_OTHER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 128,
    "kode": "4420013",
    "nama": "Pendapatan Denda dari Subkontraktor",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_OTHER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 129,
    "kode": "4420014",
    "nama": "Klaim Asuransi Diterima",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_OTHER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 139,
    "kode": "4420015",
    "nama": "Pendapatan Bunga & Bagi Hasil Investasi",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_OTHER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 140,
    "kode": "4420016",
    "nama": "Laba Penjualan Investasi",
    "category_id": 4,
    "cat_kode": "4",
    "cat_nama": "Pendapatan",
    "report_type": "PL",
    "normal_balance": "K",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_REVENUE_OTHER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 88,
    "kode": "6620010",
    "nama": "Gaji Staf Kantor & Desainer",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 14,
    "jl_active": 12,
    "jl_active_debit_sen": 624750000,
    "jl_active_kredit_sen": 123250000
  },
  {
    "id": 89,
    "kode": "6620011",
    "nama": "Tunjangan & Bonus Karyawan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 90,
    "kode": "6620012",
    "nama": "Beban BPJS TK (JHT)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 91,
    "kode": "6620013",
    "nama": "Beban BPJS Kesehatan (Prsh)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 146,
    "kode": "6620014",
    "nama": "Beban BPJS TK (JKK)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 147,
    "kode": "6620015",
    "nama": "Beban BPJS TK (JKM)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 152,
    "kode": "6620016",
    "nama": "Beban BPJS TK (JP)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 92,
    "kode": "6630010",
    "nama": "Beban Sewa Kantor / Workshop",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 93,
    "kode": "6630011",
    "nama": "Beban Listrik, Air & Internet",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 94,
    "kode": "6630012",
    "nama": "Beban Alat Tulis & Perlengkapan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 1,
    "jl_active": 1,
    "jl_active_debit_sen": 1642800,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 95,
    "kode": "6630013",
    "nama": "Beban Telepon & Komunikasi",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 1,
    "jl_active": 1,
    "jl_active_debit_sen": 10000000,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 164,
    "kode": "6630014",
    "nama": "Beban Perjalanan Dinas, Akomodasi & Konsumsi (Non-Proyek)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 166,
    "kode": "6630015",
    "nama": "Beban BBM, Tol, Parkir & Servis Kendaraan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 167,
    "kode": "6630016",
    "nama": "Beban Perbaikan & Pemeliharaan Kantor/Workshop/Peralatan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 168,
    "kode": "6630017",
    "nama": "Beban Asuransi Usaha",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 96,
    "kode": "6640010",
    "nama": "Beban Iklan & Promosi Digital",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 97,
    "kode": "6640011",
    "nama": "Beban Portofolio & Presentasi",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 98,
    "kode": "6640012",
    "nama": "Beban Entertainment & Representasi",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 99,
    "kode": "6650010",
    "nama": "Beban Penyusutan Peralatan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 100,
    "kode": "6650011",
    "nama": "Beban Penyusutan Kendaraan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 101,
    "kode": "6650012",
    "nama": "Beban Penyusutan Inventaris Kantor",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 130,
    "kode": "6650013",
    "nama": "Beban Amortisasi Aset Tak Berwujud",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 25,
    "kode": "66600",
    "nama": "BEBAN PAJAK & ADMINISTRASI",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 0,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_HEADER",
    "anchor_2": null,
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 102,
    "kode": "6660010",
    "nama": "Beban PPh 21 Ditanggung Perusahaan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 103,
    "kode": "6660011",
    "nama": "Beban Administrasi Bank",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 7,
    "jl_active": 6,
    "jl_active_debit_sen": 4400000,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 104,
    "kode": "6660012",
    "nama": "Beban Jasa Akuntan / Konsultan Pajak",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 105,
    "kode": "6660013",
    "nama": "Beban PPh Badan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 106,
    "kode": "6660014",
    "nama": "Beban Kerugian Piutang Tak Tertagih",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 107,
    "kode": "6660015",
    "nama": "Beban PPh Final Bunga Bank",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 1,
    "jl_active": 1,
    "jl_active_debit_sen": 5121,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 108,
    "kode": "6660016",
    "nama": "Beban Kerugian Piutang Karyawan & Dana Kerja Tak Tertagih",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 153,
    "kode": "6660018",
    "nama": "Beban PPh Final Jasa Konstruksi",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 169,
    "kode": "6660019",
    "nama": "Beban PBB, Pajak Kendaraan, Retribusi & Perizinan Usaha",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 174,
    "kode": "6660020",
    "nama": "Beban PPh Final UMKM (PP 55/2022)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 109,
    "kode": "6670010",
    "nama": "Beban Bunga Pinjaman Bank",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 110,
    "kode": "6670011",
    "nama": "Beban Kerugian Selisih Kurs",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 111,
    "kode": "6670012",
    "nama": "Beban Lain-lain",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 131,
    "kode": "6670014",
    "nama": "Rugi Pelepasan Aset Tetap",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 141,
    "kode": "6670015",
    "nama": "Rugi Penjualan Investasi",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 112,
    "kode": "6670020",
    "nama": "Beban Kerugian Material Rusak / Hilang",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 113,
    "kode": "6670021",
    "nama": "Beban Denda Keterlambatan Proyek",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 114,
    "kode": "6670022",
    "nama": "Beban Klaim Garansi & Perbaikan",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 115,
    "kode": "6670023",
    "nama": "Beban Selisih Volume / Quantity",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 154,
    "kode": "6670024",
    "nama": "Selisih Persediaan / Pembulatan Stock Opname",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 116,
    "kode": "6670030",
    "nama": "Beban Kerugian Aset Proyek Hilang / Rusak",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 165,
    "kode": "6670040",
    "nama": "Beban Keamanan & Pungutan Lapangan (Tanpa Nota)",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  },
  {
    "id": 170,
    "kode": "6670041",
    "nama": "Beban Sumbangan & Donasi Usaha",
    "category_id": 6,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OTHER",
    "anchor_2": "PILAR_OPS",
    "jl_total": 0,
    "jl_active": 0,
    "jl_active_debit_sen": 0,
    "jl_active_kredit_sen": 0
  }
]
```

#### bank_accounts beserta kaitan COA
**Query SQL:**
```sql
SELECT ba.*, c.nama AS coa_nama, c.is_active AS coa_is_active,
                   c.is_leaf AS coa_is_leaf, c.is_contra AS coa_is_contra,
                   c.anchor_1 AS coa_anchor_1, c.branch_id AS coa_branch_id
            FROM bank_accounts ba
            LEFT JOIN coa c ON c.kode = ba.coa_kode
            ORDER BY ba.id
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 1,
    "kode": "BNKRMB-BCA001",
    "bank_nama": "BCA PROYEK",
    "no_rekening": "1270290350",
    "nama_rekening": "RUSTAM TANAMAS",
    "coa_kode": "1110010",
    "is_active": 1,
    "created_at": "2026-09-20 04:04:59",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_02": null,
    "coa_nama": "Bank Operasional 1270290350",
    "coa_is_active": 1,
    "coa_is_leaf": 1,
    "coa_is_contra": 0,
    "coa_anchor_1": "ROLE_BANK_ACCOUNT",
    "coa_branch_id": 10000
  }
]
```

---

### BLOK 2 — Observasi `F-52` (`sales_invoices`, `kwitansi`, `numbering_rules`, `period_lock`)

#### sales_invoices untuk DFT-KWT-2610-001
**Query SQL:**
```sql
SELECT * FROM sales_invoices WHERE kode = ?
```
**Params:** `["DFT-KWT-2610-001"]`
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "kode": "DFT-KWT-2610-001",
    "tanggal": "2026-10-19",
    "tanggal_jatuh": "2026-10-19",
    "customer_kode": "CLNRMB-GER002",
    "cost_center": "PRYRMB-SEK003",
    "mata_uang_kode": "IDR",
    "kurs": "1.00",
    "total_before_tax": 2310000000,
    "total_tax": 0,
    "total": 2310000000,
    "payment_term_kode": null,
    "status": "DRAFT",
    "location_kode": "",
    "keterangan": "Draft Termin Fisik 70% - SEKAT PARTISI",
    "journal_kode": "",
    "no_surat_jalan": "",
    "no_ref_eksternal": "BQ :18/CT6/0826 - Rev 1.0",
    "no_faktur_pajak": "",
    "created_at": "2026-10-19 16:40:28",
    "created_by": "ADMIN01",
    "updated_at": "2026-10-21 08:49:16",
    "updated_by": "AUDIT_REMEDIATION",
    "version": 2,
    "is_active": 1,
    "anchor_1": "KWITANSI_TERMIN",
    "anchor_2": "DRAFT",
    "branch_id": 10000,
    "link_01": "BQ :18/CT6/0826 - Rev 1.0",
    "is_synced": 0,
    "synced_at": null,
    "link_02": "{\"contractor_billing\": {\"version\": \"1.0\", \"project_kode\": \"PRYRMB-SEK003\", \"project_nama\": \"SEKAT PARTISI\", \"spk_kontrak_no\": \"BQ :18/CT6/0826 - Rev 1.0\", \"bap_opname_no\": \"\", \"bap_tanggal\": \"\", \"pic_nama\": \"BP. PAWIRA LEO, BP. HALBERT KURNIADI\", \"pic_jabatan\": \"MAJELIS SUB BIDANG DAN MAJELIS BIDANG SARPRAS \", \"site_address\": \"GKY GV\", \"calculator\": {\"nilai_kontrak_sen\": 3300000000, \"bobot_progres_persen\": 70.0, \"bruto_prestasi_sen\": 2310000000, \"dp_deduction_mode\": \"NONE\", \"dp_custom_percent\": 0.0, \"dp_reference_kode\": \"\", \"dp_deduction_sen\": 0, \"retention_enabled\": false, \"retention_persen\": 0.0, \"retention_sen\": 0, \"net_billing_sen\": 2310000000}, \"terbilang\": \"Dua Puluh Tiga Juta Seratus Ribu Rupiah\"}, \"payment_recap\": [], \"total_paid_sen\": 0, \"remaining_contract_sen\": 3300000000, \"custom_notes\": \"\", \"original_draft_kode\": \"DFT-KWT-2610-001\"}",
    "print_count": 0,
    "last_printed_at": ""
  }
]
```

#### sales_invoice_lines DFT-KWT-2610-001
**Query SQL:**
```sql
SELECT * FROM sales_invoice_lines WHERE header_kode = ?
```
**Params:** `["DFT-KWT-2610-001"]`
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "header_kode": "DFT-KWT-2610-001",
    "id": 1,
    "coa_kode": "4400010",
    "cost_center": "PRYRMB-SEK003",
    "nominal": 2310000000,
    "nominal_diskon": 0,
    "diskon_id": null,
    "keterangan": "Prestasi Fisik 70.0% Proyek SEKAT PARTISI",
    "inv_item_kode": null,
    "lot_id": null,
    "qty": null,
    "satuan": "",
    "branch_id": 10000,
    "created_at": "2026-10-19 16:40:28",
    "link_02": null
  }
]
```

#### sales_invoice_line_taxes DFT-KWT-2610-001
**Query SQL:**
```sql
SELECT * FROM sales_invoice_line_taxes WHERE invoice_kode = ?
```
**Params:** `["DFT-KWT-2610-001"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### payment_in_lines DFT-KWT-2610-001
**Query SQL:**
```sql
SELECT * FROM payment_in_lines WHERE sales_invoice_kode = ? OR link_01 = ?
```
**Params:** `["DFT-KWT-2610-001", "DFT-KWT-2610-001"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### tax_ledger_entries DFT-KWT-2610-001
**Query SQL:**
```sql
SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? OR link_01 = ?
```
**Params:** `["DFT-KWT-2610-001", "DFT-KWT-2610-001"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### audit_log terkait DFT-KWT-2610-001
**Query SQL:**
```sql
SELECT * FROM audit_log WHERE record_id = ? OR old_value LIKE ? OR new_value LIKE ?
```
**Params:** `["DFT-KWT-2610-001", "%DFT-KWT-2610-001%", "%DFT-KWT-2610-001%"]`
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### Query deteksi anomali persis routes/reports_api.py:230-234
**Query SQL:**
```sql
SELECT COUNT(*) AS cnt, COALESCE(SUM(total), 0) AS total_sen FROM sales_invoices WHERE anchor_1 = 'KWITANSI_TERMIN' AND is_active = 1
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "cnt": 1,
    "total_sen": 2310000000
  }
]
```

#### Seluruh baris numbering_rules
**Query SQL:**
```sql
SELECT * FROM numbering_rules ORDER BY table_name, entity_name
```
**Row Count:** `43`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 37,
    "entity_name": "annual_closing",
    "label": "Tutup Buku Tahunan",
    "prefix": "CLSRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "annual_closings",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 24,
    "entity_name": "bank_account",
    "label": "Rekening Bank",
    "prefix": "BNKRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "bank_accounts",
    "column_name": "kode",
    "current_sequence": 1,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-20 04:04:59",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 17,
    "entity_name": "bank_reconciliation",
    "label": "Rekonsiliasi Bank",
    "prefix": "BRCRMB",
    "sequence_padding": 4,
    "period_type": "monthly",
    "table_name": "bank_reconciliation_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 16,
    "entity_name": "bank_statement",
    "label": "Bank Statement Line",
    "prefix": "BSLRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "bank_statements",
    "column_name": "index_id",
    "current_sequence": 208,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-11-03 11:20:22",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 22,
    "entity_name": "cost_center",
    "label": "Proyek / Cost Center",
    "prefix": "PRYRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "cost_centers",
    "column_name": "kode",
    "current_sequence": 3,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-19 16:32:21",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 21,
    "entity_name": "customer",
    "label": "Customer / Klien",
    "prefix": "CLNRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "customers",
    "column_name": "kode",
    "current_sequence": 2,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-19 16:25:04",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 25,
    "entity_name": "employee",
    "label": "Karyawan",
    "prefix": "EMPRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "employees",
    "column_name": "kode",
    "current_sequence": 3,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-27 06:39:21",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 35,
    "entity_name": "fixed_assets",
    "label": "Aset Tetap",
    "prefix": "ASTRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "fixed_assets",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 8,
    "entity_name": "gaji",
    "label": "Gaji Kantor",
    "prefix": "GAJRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "gaji_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 9,
    "entity_name": "gaji_mingguan",
    "label": "Gaji Mingguan",
    "prefix": "GJMRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "gaji_mingguan_header",
    "column_name": "kode",
    "current_sequence": 2,
    "last_period": "2611",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-11-09 06:14:01",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 32,
    "entity_name": "inv_category",
    "label": "Kategori Inventori",
    "prefix": "KATRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "inv_categories",
    "column_name": "kode",
    "current_sequence": 14,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-11-03 11:06:58",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 34,
    "entity_name": "inv_item",
    "label": "Item Inventori",
    "prefix": "ITMRMB",
    "sequence_padding": 4,
    "period_type": "none",
    "table_name": "inv_items",
    "column_name": "kode",
    "current_sequence": 91,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-22 12:35:08",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 33,
    "entity_name": "inv_location",
    "label": "Lokasi Inventori",
    "prefix": "LOCRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "inv_locations",
    "column_name": "kode",
    "current_sequence": 3,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-08 02:03:19",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 30,
    "entity_name": "inv_movement",
    "label": "Inventory Movement",
    "prefix": "IVMRMB",
    "sequence_padding": 5,
    "period_type": "monthly",
    "table_name": "inv_movements",
    "column_name": "kode",
    "current_sequence": 4,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-08 05:38:32",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 31,
    "entity_name": "inv_stocktake",
    "label": "Stock Opname",
    "prefix": "STKRMB",
    "sequence_padding": 5,
    "period_type": "monthly",
    "table_name": "inv_stocktakes",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 2,
    "entity_name": "JU",
    "label": "Jurnal Umum",
    "prefix": "JURMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 4,
    "entity_name": "KK",
    "label": "Kas Keluar",
    "prefix": "KKRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 1,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-08 04:15:53",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 3,
    "entity_name": "KM",
    "label": "Kas Masuk",
    "prefix": "KMRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 1,
    "last_period": "2609",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-30 01:48:27",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 5,
    "entity_name": "PB",
    "label": "Pembelian",
    "prefix": "PBRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 6,
    "entity_name": "PJ",
    "label": "Penjualan",
    "prefix": "PJRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 1,
    "entity_name": "journal",
    "label": "Jurnal (Generic)",
    "prefix": "JRNRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 8,
    "last_period": "2609",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-04 06:33:32",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 27,
    "entity_name": "kasbon_pelunasan",
    "label": "Pelunasan Kasbon",
    "prefix": "LNSRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 28,
    "entity_name": "kasbon_reimbursement",
    "label": "Reimbursement Kasbon",
    "prefix": "RMBRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 14,
    "entity_name": "payment",
    "label": "Payment / Pelunasan",
    "prefix": "PAYRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 3,
    "last_period": "2611",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-11-09 08:19:39",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 29,
    "entity_name": "petty_cash_pertanggungjawaban",
    "label": "Pertanggungjawaban Kas Kecil",
    "prefix": "PTJRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 1,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-19 04:47:41",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 15,
    "entity_name": "sales_payment",
    "label": "Sales Payment",
    "prefix": "SPRMB",
    "sequence_padding": 4,
    "period_type": "monthly",
    "table_name": "journal_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 10,
    "entity_name": "kasbon",
    "label": "Kasbon",
    "prefix": "KSBRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "kasbon",
    "column_name": "kode",
    "current_sequence": 2,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-08 15:36:22",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 76,
    "entity_name": "kwitansi",
    "label": "Kwitansi Proyek Klien",
    "prefix": "KWTRMB",
    "sequence_padding": 4,
    "period_type": "monthly",
    "table_name": "kwitansi",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-10-30 11:10:45",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 23,
    "entity_name": "labor_group",
    "label": "Grup Tukang",
    "prefix": "GRPRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "labor_groups",
    "column_name": "kode",
    "current_sequence": 7,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-11-07 08:42:09",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 38,
    "entity_name": "customer_dp",
    "label": "Uang Muka Pelanggan",
    "prefix": "DPRMB",
    "sequence_padding": 4,
    "period_type": "monthly",
    "table_name": "payment_in_header",
    "column_name": "kode",
    "current_sequence": 1,
    "last_period": "2609",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-30 02:28:24",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 36,
    "entity_name": "period_close_exception",
    "label": "Exception Tutup Periode",
    "prefix": "PEXRMB",
    "sequence_padding": 4,
    "period_type": "monthly",
    "table_name": "period_close_exceptions",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 19,
    "entity_name": "kas_kecil",
    "label": "Kas Kecil",
    "prefix": "KKCRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "petty_cash",
    "column_name": "index_id",
    "current_sequence": 11,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-14 12:50:00",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 77,
    "entity_name": "project_contract_addendum",
    "label": "Addendum Kontrak Proyek (CCO)",
    "prefix": "CCORMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "project_contract_addendums",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-10-30 11:10:45",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 12,
    "entity_name": "purchase_invoice",
    "label": "Purchase Invoice",
    "prefix": "INVRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "purchase_invoices",
    "column_name": "kode",
    "current_sequence": 1,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-08 05:38:32",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 11,
    "entity_name": "purchase_order",
    "label": "Purchase Order",
    "prefix": "PURRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "purchase_orders",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 18,
    "entity_name": "rab",
    "label": "Estimasi RAB",
    "prefix": "RABRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "rab_project",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 13,
    "entity_name": "sales_invoice",
    "label": "Sales Invoice",
    "prefix": "SIRMB",
    "sequence_padding": 4,
    "period_type": "monthly",
    "table_name": "sales_invoices",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "2610",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-19 16:40:28",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 81,
    "entity_name": "tax_settlement",
    "label": "Penyetoran Pajak & BPJS",
    "prefix": "TSRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "tax_settlement_header",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-10-30 11:10:45",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 7,
    "entity_name": "upah",
    "label": "Upah Lapangan",
    "prefix": "UPHRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "upah_header",
    "column_name": "kode",
    "current_sequence": 4,
    "last_period": "2611",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-11-15 13:51:02",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 79,
    "entity_name": "vendor_contract_billing",
    "label": "Tagihan Kontrak Subkontraktor",
    "prefix": "KWSRMB",
    "sequence_padding": 4,
    "period_type": "monthly",
    "table_name": "vendor_contract_billings",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-10-30 11:10:45",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 78,
    "entity_name": "vendor_contract",
    "label": "Kontrak Kerja Subkontraktor (SPK)",
    "prefix": "SPKRMB",
    "sequence_padding": 3,
    "period_type": "monthly",
    "table_name": "vendor_contracts",
    "column_name": "kode",
    "current_sequence": 0,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-10-30 11:10:45",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 20,
    "entity_name": "vendor",
    "label": "Vendor / Supplier",
    "prefix": "SUPRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "vendors",
    "column_name": "kode",
    "current_sequence": 17,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-10-24 09:52:45",
    "updated_by": null,
    "link_02": null
  },
  {
    "id": 26,
    "entity_name": "worker",
    "label": "Pekerja Lapangan",
    "prefix": "TKGRMB",
    "sequence_padding": 3,
    "period_type": "none",
    "table_name": "workers",
    "column_name": "kode",
    "current_sequence": 10,
    "last_period": "",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-11-07 08:40:19",
    "updated_by": null,
    "link_02": null
  }
]
```

#### Kondisi aktual tabel kwitansi
**Query SQL:**
```sql
SELECT COUNT(*) AS total_rows FROM kwitansi
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "total_rows": 0
  }
]
```

#### Isi tabel kwitansi
**Query SQL:**
```sql
SELECT kode, tanggal, tipe, status, nominal_tagihan_sen, journal_kode, branch_id FROM kwitansi ORDER BY kode
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### Ringkasan payment_in_header per prefix dan status
**Query SQL:**
```sql
SELECT CASE WHEN INSTR(kode, '-') > 0 THEN SUBSTR(kode, 1, INSTR(kode, '-') - 1) ELSE kode END AS prefix,
                   SUBSTR(tanggal, 1, 7) AS periode_tgl,
                   status,
                   anchor_1,
                   COUNT(*) AS cnt,
                   MIN(kode) AS min_kode,
                   MAX(kode) AS max_kode
            FROM payment_in_header
            GROUP BY prefix, periode_tgl, status, anchor_1
            ORDER BY prefix, periode_tgl
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "prefix": "DPRMB",
    "periode_tgl": "2026-09",
    "status": "POSTED",
    "anchor_1": "DP",
    "cnt": 1,
    "min_kode": "DPRMB-2609-0001",
    "max_kode": "DPRMB-2609-0001"
  }
]
```

#### Seluruh baris ringkas payment_in_header
**Query SQL:**
```sql
SELECT kode, tanggal, customer_kode, payment_method_kode, nominal_total, status, journal_kode, anchor_1, branch_id FROM payment_in_header ORDER BY kode
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "kode": "DPRMB-2609-0001",
    "tanggal": "2026-09-12",
    "customer_kode": "CLNRMB-GRA001",
    "payment_method_kode": "TRANSFER",
    "nominal_total": 8600000000,
    "status": "POSTED",
    "journal_kode": "DPRMB-2609-0001",
    "anchor_1": "DP",
    "branch_id": 10000
  }
]
```

#### journal_header untuk prefix PAYRMB
**Query SQL:**
```sql
SELECT kode, tanggal, modul, source_type, source_kode, is_void, is_active, branch_id, created_at
            FROM journal_header
            WHERE kode LIKE 'PAYRMB%' OR kode LIKE 'PAY%' OR kode LIKE 'SPRMB%' OR kode LIKE 'DPRMB%'
            ORDER BY kode
```
**Row Count:** `39`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "kode": "DPRMB-2609-0001",
    "tanggal": "2026-09-12",
    "modul": "SALES_RECEIPT",
    "source_type": "payment_in_header",
    "source_kode": "DPRMB-2609-0001",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-09-30 02:28:24"
  },
  {
    "kode": "PAYRMB-2609-001",
    "tanggal": "2026-09-19",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-001",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 01:52:55"
  },
  {
    "kode": "PAYRMB-2609-002",
    "tanggal": "2026-09-26",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-002",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 01:56:02"
  },
  {
    "kode": "PAYRMB-2609-003",
    "tanggal": "2026-09-26",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-003",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 01:56:46"
  },
  {
    "kode": "PAYRMB-2609-004",
    "tanggal": "2026-09-26",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-004",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 01:57:06"
  },
  {
    "kode": "PAYRMB-2609-005",
    "tanggal": "2026-09-19",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-005",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 03:55:24"
  },
  {
    "kode": "PAYRMB-2609-006",
    "tanggal": "2026-09-15",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-006",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 03:56:16"
  },
  {
    "kode": "PAYRMB-2609-007",
    "tanggal": "2026-09-26",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-007",
    "is_void": 1,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 03:56:52"
  },
  {
    "kode": "PAYRMB-2609-008",
    "tanggal": "2026-09-14",
    "modul": "PURCHASE_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-008",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-11 14:39:03"
  },
  {
    "kode": "PAYRMB-2609-009",
    "tanggal": "2026-09-15",
    "modul": "PURCHASE_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-009",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-14 12:58:08"
  },
  {
    "kode": "PAYRMB-2609-010",
    "tanggal": "2026-09-26",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2609-010",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 09:30:34"
  },
  {
    "kode": "PAYRMB-2610-001",
    "tanggal": "2026-10-03",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-001",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 01:57:39"
  },
  {
    "kode": "PAYRMB-2610-002",
    "tanggal": "2026-10-03",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-002",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 01:57:58"
  },
  {
    "kode": "PAYRMB-2610-003",
    "tanggal": "2026-10-03",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-003",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 01:58:18"
  },
  {
    "kode": "PAYRMB-2610-004",
    "tanggal": "2026-10-03",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-004",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-05 03:57:25"
  },
  {
    "kode": "PAYRMB-2610-005",
    "tanggal": "2026-10-08",
    "modul": "PURCHASE_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-005",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-08 05:40:07"
  },
  {
    "kode": "PAYRMB-2610-006",
    "tanggal": "2026-10-10",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-006",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-10 09:00:05"
  },
  {
    "kode": "PAYRMB-2610-007",
    "tanggal": "2026-10-10",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-007",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-10 09:00:23"
  },
  {
    "kode": "PAYRMB-2610-008",
    "tanggal": "2026-10-10",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-008",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-10 09:00:53"
  },
  {
    "kode": "PAYRMB-2610-009",
    "tanggal": "2026-10-10",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-009",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-10 09:01:14"
  },
  {
    "kode": "PAYRMB-2610-010",
    "tanggal": "2026-10-17",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-010",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-17 12:46:33"
  },
  {
    "kode": "PAYRMB-2610-012",
    "tanggal": "2026-10-17",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-012",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-17 09:40:11"
  },
  {
    "kode": "PAYRMB-2610-013",
    "tanggal": "2026-10-17",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-013",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-17 09:42:43"
  },
  {
    "kode": "PAYRMB-2610-014",
    "tanggal": "2026-10-17",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-014",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-17 09:44:18"
  },
  {
    "kode": "PAYRMB-2610-015",
    "tanggal": "2026-10-17",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-015",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-17 09:45:52"
  },
  {
    "kode": "PAYRMB-2610-016",
    "tanggal": "2026-10-17",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-016",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-10-17 12:32:45"
  },
  {
    "kode": "PAYRMB-2610-017",
    "tanggal": "2026-10-24",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-017",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:15:37"
  },
  {
    "kode": "PAYRMB-2610-018",
    "tanggal": "2026-10-31",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-018",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:16:05"
  },
  {
    "kode": "PAYRMB-2610-019",
    "tanggal": "2026-10-24",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-019",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:17:11"
  },
  {
    "kode": "PAYRMB-2610-020",
    "tanggal": "2026-10-24",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-020",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:17:20"
  },
  {
    "kode": "PAYRMB-2610-021",
    "tanggal": "2026-10-24",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-021",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:17:29"
  },
  {
    "kode": "PAYRMB-2610-022",
    "tanggal": "2026-10-24",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-022",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:17:38"
  },
  {
    "kode": "PAYRMB-2610-023",
    "tanggal": "2026-10-24",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-023",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:18:45"
  },
  {
    "kode": "PAYRMB-2610-024",
    "tanggal": "2026-10-24",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-024",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:18:59"
  },
  {
    "kode": "PAYRMB-2610-025",
    "tanggal": "2026-10-31",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-025",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:19:07"
  },
  {
    "kode": "PAYRMB-2610-026",
    "tanggal": "2026-10-31",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2610-026",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:19:16"
  },
  {
    "kode": "PAYRMB-2611-001",
    "tanggal": "2026-11-09",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2611-001",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:16:24"
  },
  {
    "kode": "PAYRMB-2611-002",
    "tanggal": "2026-11-09",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2611-002",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:19:25"
  },
  {
    "kode": "PAYRMB-2611-003",
    "tanggal": "2026-11-09",
    "modul": "PAYROLL_PAYMENT",
    "source_type": "payment_out_header",
    "source_kode": "PAYRMB-2611-003",
    "is_void": 0,
    "is_active": 1,
    "branch_id": 10000,
    "created_at": "2026-11-09 08:19:39"
  }
]
```

#### Cek tabel period di sqlite_master
**Query SQL:**
```sql
SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE '%period%' OR name LIKE '%tax%' OR name LIKE '%direct%') ORDER BY name
```
**Row Count:** `13`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "name": "period_close_exceptions"
  },
  {
    "name": "period_lock"
  },
  {
    "name": "personnel_tax_profiles"
  },
  {
    "name": "purchase_invoice_line_taxes"
  },
  {
    "name": "sales_invoice_line_taxes"
  },
  {
    "name": "tax_brackets"
  },
  {
    "name": "tax_jenis"
  },
  {
    "name": "tax_ledger_entries"
  },
  {
    "name": "tax_ptkp"
  },
  {
    "name": "tax_rates"
  },
  {
    "name": "tax_settlement_header"
  },
  {
    "name": "tax_settlement_lines"
  },
  {
    "name": "tax_ter_rates"
  }
]
```

#### Status seluruh periode di period_lock
**Query SQL:**
```sql
SELECT * FROM period_lock ORDER BY branch_id, periode
```
**Row Count:** `9`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "periode": "2026-01",
    "branch_id": 10000,
    "status": "LOCKED",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:06:21",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 09:44:19",
    "unlocked_by": "",
    "unlocked_at": "",
    "unlock_reason": "",
    "notes": "Disetujui oleh Administrator",
    "created_at": "2026-09-22 07:38:59",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-22 09:44:19",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-02",
    "branch_id": 10000,
    "status": "LOCKED",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:13:45",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 13:23:25",
    "unlocked_by": "",
    "unlocked_at": "",
    "unlock_reason": "",
    "notes": "",
    "created_at": "2026-09-22 07:40:20",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-22 13:23:25",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-03",
    "branch_id": 10000,
    "status": "LOCKED",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:13:48",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 13:23:31",
    "unlocked_by": "",
    "unlocked_at": "",
    "unlock_reason": "",
    "notes": "",
    "created_at": "2026-09-22 07:40:26",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-22 13:23:31",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-04",
    "branch_id": 10000,
    "status": "OPEN",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:14:17",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 13:23:35",
    "unlocked_by": "ADMIN01",
    "unlocked_at": "2026-09-30 01:17:15",
    "unlock_reason": "isi saldo awal",
    "notes": "",
    "created_at": "2026-09-22 07:40:33",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-30 01:17:15",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-05",
    "branch_id": 10000,
    "status": "OPEN",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:14:19",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 13:23:38",
    "unlocked_by": "ADMIN01",
    "unlocked_at": "2026-09-30 01:17:03",
    "unlock_reason": "isi saldo awal",
    "notes": "",
    "created_at": "2026-09-22 07:40:42",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-30 01:17:03",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-06",
    "branch_id": 10000,
    "status": "OPEN",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:14:20",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 13:23:42",
    "unlocked_by": "ADMIN01",
    "unlocked_at": "2026-09-30 01:16:56",
    "unlock_reason": "isi saldo awal",
    "notes": "",
    "created_at": "2026-09-22 07:40:47",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-30 01:16:56",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-07",
    "branch_id": 10000,
    "status": "OPEN",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:14:22",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 13:23:46",
    "unlocked_by": "ADMIN01",
    "unlocked_at": "2026-09-30 01:16:50",
    "unlock_reason": "isi saldo awal\n",
    "notes": "",
    "created_at": "2026-09-22 07:40:52",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-30 01:16:50",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-08",
    "branch_id": 10000,
    "status": "OPEN",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 09:14:26",
    "approved_by": "ADMIN01",
    "approved_at": "2026-09-22 13:23:50",
    "unlocked_by": "ADMIN01",
    "unlocked_at": "2026-09-30 01:16:29",
    "unlock_reason": "isi saldo awal",
    "notes": "",
    "created_at": "2026-09-22 07:40:56",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-30 01:16:29",
    "updated_by": "ADMIN01",
    "link_02": null
  },
  {
    "periode": "2026-09",
    "branch_id": 10000,
    "status": "OPEN",
    "locked_by": "ADMIN01",
    "locked_at": "2026-09-22 13:53:48",
    "approved_by": "",
    "approved_at": "",
    "unlocked_by": "ADMIN01",
    "unlocked_at": "2026-09-22 13:54:02",
    "unlock_reason": "tolak aja\n",
    "notes": "",
    "created_at": "2026-09-22 08:55:13",
    "created_by": "ADMIN01",
    "updated_at": "2026-09-22 13:54:02",
    "updated_by": "ADMIN01",
    "link_02": null
  }
]
```

---

### BLOK 3 — Observasi `F-59` & `F-73` poin (b) (`tax_jenis`, `tax_rates`, `settings`, `tax_ledger_entries`)

#### Seluruh baris tax_jenis
**Query SQL:**
```sql
SELECT * FROM tax_jenis ORDER BY kode
```
**Row Count:** `4`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "kode": "BPJS",
    "label": "BPJS",
    "requires_pkp": 0,
    "is_active": 1,
    "default_coa_kode": null,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "kode": "PB1",
    "label": "PB1",
    "requires_pkp": 0,
    "is_active": 1,
    "default_coa_kode": null,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "kode": "PPH",
    "label": "PPh",
    "requires_pkp": 0,
    "is_active": 1,
    "default_coa_kode": null,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  },
  {
    "kode": "PPN",
    "label": "PPN",
    "requires_pkp": 1,
    "is_active": 1,
    "default_coa_kode": null,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_02": null
  }
]
```

#### Seluruh baris tax_rates
**Query SQL:**
```sql
SELECT * FROM tax_rates ORDER BY jenis, kode
```
**Row Count:** `31`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 4,
    "kode": "BPJS_KES",
    "nama": "BPJS Kesehatan Employee 1%",
    "jenis": "BPJS",
    "tarif_bp": 100,
    "coa_kode": null,
    "berlaku_mulai": "2020-07-14",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 6,
    "kode": "BPJS_KES_CAP",
    "nama": "Batas Maksimal Upah BPJS Kesehatan",
    "jenis": "BPJS",
    "tarif_bp": 1200000000,
    "coa_kode": null,
    "berlaku_mulai": "2020-07-14",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 5,
    "kode": "BPJS_KES_ER",
    "nama": "BPJS Kesehatan Employer 4%",
    "jenis": "BPJS",
    "tarif_bp": 400,
    "coa_kode": null,
    "berlaku_mulai": "2020-07-14",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 7,
    "kode": "BPJS_TK_JHT",
    "nama": "BPJS TK JHT Employee 2%",
    "jenis": "BPJS",
    "tarif_bp": 200,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 8,
    "kode": "BPJS_TK_JHT_ER",
    "nama": "BPJS TK JHT Employer 3.7%",
    "jenis": "BPJS",
    "tarif_bp": 370,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 12,
    "kode": "BPJS_TK_JKK_ER_1",
    "nama": "BPJS TK JKK Employer Tingkat I 0.24% (PP 44/2015 — Risiko Sangat Rendah)",
    "jenis": "BPJS",
    "tarif_bp": 24,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 13,
    "kode": "BPJS_TK_JKK_ER_2",
    "nama": "BPJS TK JKK Employer Tingkat II 0.54% (PP 44/2015 — Risiko Rendah)",
    "jenis": "BPJS",
    "tarif_bp": 54,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 14,
    "kode": "BPJS_TK_JKK_ER_3",
    "nama": "BPJS TK JKK Employer Tingkat III 0.89% (PP 44/2015 — Risiko Sedang)",
    "jenis": "BPJS",
    "tarif_bp": 89,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 15,
    "kode": "BPJS_TK_JKK_ER_4",
    "nama": "BPJS TK JKK Employer Tingkat IV 1.27% (PP 44/2015 — Risiko Tinggi)",
    "jenis": "BPJS",
    "tarif_bp": 127,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 16,
    "kode": "BPJS_TK_JKK_ER_5",
    "nama": "BPJS TK JKK Employer Tingkat V 1.74% (PP 44/2015 — Risiko Sangat Tinggi)",
    "jenis": "BPJS",
    "tarif_bp": 174,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 17,
    "kode": "BPJS_TK_JKM_ER",
    "nama": "BPJS TK JKM Employer 0.3%",
    "jenis": "BPJS",
    "tarif_bp": 30,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 9,
    "kode": "BPJS_TK_JP",
    "nama": "BPJS TK JP Employee 1%",
    "jenis": "BPJS",
    "tarif_bp": 100,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 11,
    "kode": "BPJS_TK_JP_CAP",
    "nama": "Batas Maksimal Upah BPJS TK (Jaminan Pensiun)",
    "jenis": "BPJS",
    "tarif_bp": 1004230000,
    "coa_kode": null,
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 10,
    "kode": "BPJS_TK_JP_ER",
    "nama": "BPJS TK JP Employer 2% (PP 46/2015)",
    "jenis": "BPJS",
    "tarif_bp": 200,
    "coa_kode": null,
    "berlaku_mulai": "2015-07-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 22,
    "kode": "PB1-10",
    "nama": "PB1 Restoran 10%",
    "jenis": "PB1",
    "tarif_bp": 1000,
    "coa_kode": null,
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 2,
    "kode": "PPH21-VENDOR",
    "nama": "PPh 21 Vendor / Tenaga Ahli 5%",
    "jenis": "PPH",
    "tarif_bp": 500,
    "coa_kode": "2230015",
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-25 04:56:35",
    "updated_by": "seed_coa_v13",
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 43,
    "kode": "PPH21_BIAYA_JABATAN_CAP",
    "nama": "Batas Maksimal Biaya Jabatan PPh 21 / Bulan",
    "jenis": "PPH",
    "tarif_bp": 50000000,
    "coa_kode": null,
    "berlaku_mulai": "2008-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 42,
    "kode": "PPH21_BIAYA_JABATAN_RATE",
    "nama": "Biaya Jabatan PPh 21 (5%)",
    "jenis": "PPH",
    "tarif_bp": 500,
    "coa_kode": null,
    "berlaku_mulai": "2008-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 76,
    "kode": "PPH21_DPP_HARIAN_RATE",
    "nama": "DPP PPh 21 Upah Harian Di Atas Ambang (50%)",
    "jenis": "PPH",
    "tarif_bp": 5000,
    "coa_kode": null,
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 05:04:18",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 3,
    "kode": "PPH21_NON_NPWP_FACTOR",
    "nama": "Penalti PPh 21 Non-NPWP (Faktor 1.2x)",
    "jenis": "PPH",
    "tarif_bp": 12000,
    "coa_kode": null,
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 44,
    "kode": "PPH21_PKP_FLOOR",
    "nama": "Batas Pembulatan PKP ke Bawah (Rp 1.000)",
    "jenis": "PPH",
    "tarif_bp": 100000,
    "coa_kode": null,
    "berlaku_mulai": "2008-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 46,
    "kode": "PPH21_TER_HARIAN_MAX",
    "nama": "Batas Atas TER Harian (Rp 2.500.000)",
    "jenis": "PPH",
    "tarif_bp": 250000000,
    "coa_kode": null,
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 45,
    "kode": "PPH21_TER_HARIAN_MIN",
    "nama": "Batas Bawah TER Harian Bebas Pajak (Rp 450.000)",
    "jenis": "PPH",
    "tarif_bp": 45000000,
    "coa_kode": null,
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 47,
    "kode": "PPH21_UPAH_BULANAN_MAX",
    "nama": "Batas Akumulasi Upah Harian Sebulan (Rp 10.000.000)",
    "jenis": "PPH",
    "tarif_bp": 1000000000,
    "coa_kode": null,
    "berlaku_mulai": "2024-01-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 18,
    "kode": "PPH23-JASA",
    "nama": "PPh 23 Jasa 2%",
    "jenis": "PPH",
    "tarif_bp": 200,
    "coa_kode": "2230012",
    "berlaku_mulai": "2026-01-01",
    "is_active": 1,
    "created_at": "2026-09-26 03:40:13",
    "created_by": "seed_coa_v13",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 19,
    "kode": "PPH4A2-KONSTR-KECIL",
    "nama": "PPh Final Konstruksi 1.75%",
    "jenis": "PPH",
    "tarif_bp": 175,
    "coa_kode": "2230013",
    "berlaku_mulai": "2026-01-01",
    "is_active": 1,
    "created_at": "2026-10-07 05:24:41",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 20,
    "kode": "PPH4A2-KONSTR-NON",
    "nama": "PPh 4(2) Konstruksi Non-Kualifikasi 4% Jenis Pajak: PPH",
    "jenis": "PPH",
    "tarif_bp": 400,
    "coa_kode": "2230013",
    "berlaku_mulai": "2026-01-01",
    "is_active": 1,
    "created_at": "2026-10-07 07:36:39",
    "created_by": "ADMIN01",
    "updated_at": "2026-10-07 07:40:34",
    "updated_by": "ADMIN01",
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 48,
    "kode": "PPH_FINAL_UMKM",
    "nama": "PPh Final UMKM PP 23/2018 (0.5%)",
    "jenis": "PPH",
    "tarif_bp": 50,
    "coa_kode": null,
    "berlaku_mulai": "2018-07-01",
    "is_active": 1,
    "created_at": "2026-10-23 04:47:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 135,
    "kode": "PPH_UMKM_PLAFON_OMZET",
    "nama": "Plafon Maksimal Omzet Tahunan UMKM PP 55/2022 (Rp 4.800.000.000)",
    "jenis": "PPH",
    "tarif_bp": 480000000000,
    "coa_kode": null,
    "berlaku_mulai": "2018-07-01",
    "is_active": 1,
    "created_at": "2026-10-31 07:32:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 105,
    "kode": "PPH_UMKM_PRIBADI_THRESHOLD",
    "nama": "Ambang Batas Omzet Bebas PPh UMKM Pribadi PP 55/2022 (Rp 500.000.000)",
    "jenis": "PPH",
    "tarif_bp": 50000000000,
    "coa_kode": null,
    "berlaku_mulai": "2022-01-01",
    "is_active": 1,
    "created_at": "2026-10-31 07:24:56",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 0,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 1,
    "kode": "PPN",
    "nama": "PPN 11%",
    "jenis": "PPN",
    "tarif_bp": 1100,
    "coa_kode": null,
    "berlaku_mulai": "2022-04-01",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  }
]
```

#### COA berpotensi utang/beban pajak daerah / PB1 / pajak
**Query SQL:**
```sql
SELECT c.id, c.kode, c.nama, c.is_active, c.is_leaf, c.is_contra, c.branch_id, c.anchor_1, c.anchor_2,
                   cat.kode AS cat_kode, cat.nama AS cat_nama, cat.report_type, cat.normal_balance
            FROM coa c
            LEFT JOIN coa_categories cat ON cat.id = c.category_id
            WHERE LOWER(c.nama) LIKE '%pajak%'
               OR LOWER(c.nama) LIKE '%pb1%'
               OR LOWER(c.nama) LIKE '%ppn%'
               OR LOWER(c.nama) LIKE '%pph%'
               OR LOWER(c.nama) LIKE '%resto%'
               OR LOWER(c.nama) LIKE '%daerah%'
               OR COALESCE(c.anchor_1, '') LIKE '%TAX%'
               OR COALESCE(c.anchor_1, '') LIKE '%PAJAK%'
            ORDER BY c.kode
```
**Row Count:** `20`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 7,
    "kode": "11500",
    "nama": "UANG MUKA & PAJAK DIBAYAR DIMUKA",
    "is_active": 1,
    "is_leaf": 0,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_HEADER",
    "anchor_2": null,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D"
  },
  {
    "id": 46,
    "kode": "1150012",
    "nama": "PPN Masukan (Pajak Dibayar Dimuka)",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PREPAID",
    "anchor_2": null,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D"
  },
  {
    "id": 47,
    "kode": "1150013",
    "nama": "PPh Dibayar Dimuka (PPh 25)",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PREPAID",
    "anchor_2": null,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D"
  },
  {
    "id": 143,
    "kode": "1150017",
    "nama": "PPh 23 Dibayar Dimuka (Kredit Pajak)",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PREPAID",
    "anchor_2": null,
    "cat_kode": "1",
    "cat_nama": "Aset",
    "report_type": "BS",
    "normal_balance": "D"
  },
  {
    "id": 12,
    "kode": "22300",
    "nama": "HUTANG PAJAK",
    "is_active": 1,
    "is_leaf": 0,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_HEADER",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 57,
    "kode": "2230010",
    "nama": "Hutang PPN Keluaran",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PAYABLE",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 58,
    "kode": "2230011",
    "nama": "Hutang PPh 21 — Karyawan",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PAYABLE",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 59,
    "kode": "2230012",
    "nama": "Hutang PPh 23 — Jasa",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PAYABLE",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 60,
    "kode": "2230013",
    "nama": "Hutang PPh 4(2) — Konstruksi",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PAYABLE",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 149,
    "kode": "2230014",
    "nama": "Hutang PPh Badan (PPh 29)",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PAYABLE",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 157,
    "kode": "2230015",
    "nama": "Hutang PPh 21 — Vendor/Tenaga Ahli",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PAYABLE",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 173,
    "kode": "2230016",
    "nama": "Hutang PPh Final UMKM (PP 55/2022)",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_TAX_PAYABLE",
    "anchor_2": null,
    "cat_kode": "2",
    "cat_nama": "Liabilitas",
    "report_type": "BS",
    "normal_balance": "K"
  },
  {
    "id": 25,
    "kode": "66600",
    "nama": "BEBAN PAJAK & ADMINISTRASI",
    "is_active": 1,
    "is_leaf": 0,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_HEADER",
    "anchor_2": null,
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  },
  {
    "id": 102,
    "kode": "6660010",
    "nama": "Beban PPh 21 Ditanggung Perusahaan",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  },
  {
    "id": 104,
    "kode": "6660012",
    "nama": "Beban Jasa Akuntan / Konsultan Pajak",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  },
  {
    "id": 105,
    "kode": "6660013",
    "nama": "Beban PPh Badan",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  },
  {
    "id": 107,
    "kode": "6660015",
    "nama": "Beban PPh Final Bunga Bank",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  },
  {
    "id": 153,
    "kode": "6660018",
    "nama": "Beban PPh Final Jasa Konstruksi",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  },
  {
    "id": 169,
    "kode": "6660019",
    "nama": "Beban PBB, Pajak Kendaraan, Retribusi & Perizinan Usaha",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  },
  {
    "id": 174,
    "kode": "6660020",
    "nama": "Beban PPh Final UMKM (PP 55/2022)",
    "is_active": 1,
    "is_leaf": 1,
    "is_contra": 0,
    "branch_id": 10000,
    "anchor_1": "ROLE_EXPENSE_OPERATIONAL",
    "anchor_2": "PILAR_OPS",
    "cat_kode": "6",
    "cat_nama": "Beban Operasional",
    "report_type": "PL",
    "normal_balance": "D"
  }
]
```

#### Key perpajakan & identitas node di settings
**Query SQL:**
```sql
SELECT key, value, updated_at, updated_by
            FROM settings
            WHERE key IN (
                'tax_regime', 'status_pkp', 'pkp_effective_date', 'pkp_revoked_date',
                'status_pemotong_pph21', 'pajak_resto_aktif', 'entity_legal_type',
                'current_branch_id', 'head_branch_id'
            )
               OR key LIKE 'akun_%'
               OR key LIKE '%pajak%'
               OR key LIKE '%tax%'
            ORDER BY key
```
**Row Count:** `60`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "key": "akun_beban_bpjs_kes",
    "value": "6620013",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk",
    "value": "5500019",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jht",
    "value": "6620012",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jkk",
    "value": "6620014",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jkm",
    "value": "6620015",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jp",
    "value": "6620016",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_mhd",
    "value": "2240010",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_beban_pph21",
    "value": "6660010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_pph_final_konstruksi",
    "value": "6660018",
    "updated_at": "2026-10-07 07:16:31",
    "updated_by": null
  },
  {
    "key": "akun_beban_pph_final_umkm",
    "value": "6660020",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "akun_beban_selisih_persediaan",
    "value": "6670024",
    "updated_at": "2026-11-17 13:36:55",
    "updated_by": "SETTINGS_HYGIENE"
  },
  {
    "key": "akun_gaji",
    "value": "6620010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang",
    "value": "2200010",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_hutang_bpjs_kes",
    "value": "2240012",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk",
    "value": "2240017",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jht",
    "value": "2240011",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jkk",
    "value": "2240013",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jkm",
    "value": "2240014",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jp",
    "value": "2240015",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_gaji_employee",
    "value": "2240010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_pph_final_konstruksi",
    "value": "2230013",
    "updated_at": "2026-10-07 07:16:31",
    "updated_by": null
  },
  {
    "key": "akun_hutang_upah_tk",
    "value": "2240016",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kas",
    "value": "1100010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kas_kecil",
    "value": "1125020",
    "updated_at": "2026-10-08 07:36:28",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kasbon_employee",
    "value": "1125010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kasbon_tk",
    "value": "1125010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_laba_ditahan",
    "value": "3300013",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_laba_rugi_tahun_berjalan",
    "value": "3300012",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_modal_pemilik",
    "value": "3300010",
    "updated_at": "2026-10-31 07:55:48",
    "updated_by": null
  },
  {
    "key": "akun_pendapatan_lain",
    "value": "4420011",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_pendapatan_proyek",
    "value": "4400011",
    "updated_at": "2026-11-02 12:34:09",
    "updated_by": null
  },
  {
    "key": "akun_pendapatan_utama",
    "value": "4400010",
    "updated_at": "2026-11-02 12:34:09",
    "updated_by": null
  },
  {
    "key": "akun_piutang",
    "value": "1120010",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_piutang_retensi",
    "value": "1130010",
    "updated_at": "2026-11-02 12:34:09",
    "updated_by": null
  },
  {
    "key": "akun_potongan_lain",
    "value": "6620020",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_potongan_lain_tk",
    "value": "5500011",
    "updated_at": "2026-10-07 07:20:40",
    "updated_by": null
  },
  {
    "key": "akun_pph21",
    "value": "2230011",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_pph23",
    "value": "2230012",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_pph2529",
    "value": "1150013",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_pph_badan",
    "value": "2230014",
    "updated_at": "2026-09-26 03:40:13",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_pph_dibayar_dimuka",
    "value": "1150017",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_pph_final_umkm",
    "value": "2230016",
    "updated_at": "2026-10-07 07:17:32",
    "updated_by": null
  },
  {
    "key": "akun_ppn_keluaran",
    "value": "2230010",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_ppn_masukan",
    "value": "1150012",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_prive_pemilik",
    "value": "3310010",
    "updated_at": "2026-10-31 08:11:32",
    "updated_by": null
  },
  {
    "key": "akun_rugi_pelepasan_aset",
    "value": "6670014",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_tk_borongan",
    "value": "5500018",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_tk_langsung",
    "value": "5500011",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_uang_muka_customer",
    "value": "2220010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_um_vendor",
    "value": "1150010",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "current_branch_id",
    "value": "10000",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null
  },
  {
    "key": "entity_legal_type",
    "value": "PRIBADI",
    "updated_at": "2026-10-31 06:19:27",
    "updated_by": null
  },
  {
    "key": "head_branch_id",
    "value": "10000",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null
  },
  {
    "key": "pajak_resto_aktif",
    "value": "0",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "pkp_effective_date",
    "value": "",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "status_pemotong_pph21",
    "value": "0",
    "updated_at": "2026-09-26 14:05:12",
    "updated_by": null
  },
  {
    "key": "status_pkp",
    "value": "0",
    "updated_at": "2026-10-07 05:26:10",
    "updated_by": null
  },
  {
    "key": "tax_profile_locked",
    "value": "1",
    "updated_at": "2026-11-03 06:51:27",
    "updated_by": null
  },
  {
    "key": "tax_regime",
    "value": "UMKM_FINAL",
    "updated_at": "2026-10-07 07:17:32",
    "updated_by": null
  },
  {
    "key": "tax_tier",
    "value": "TIER_NON_PKP",
    "updated_at": null,
    "updated_by": null
  }
]
```

#### Jumlah baris tax_ledger_entries
**Query SQL:**
```sql
SELECT COUNT(*) AS cnt FROM tax_ledger_entries
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "cnt": 0
  }
]
```

#### Jumlah baris tax_settlement_header
**Query SQL:**
```sql
SELECT COUNT(*) AS cnt FROM tax_settlement_header
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "cnt": 0
  }
]
```

#### Jumlah baris tax_settlement_lines
**Query SQL:**
```sql
SELECT COUNT(*) AS cnt FROM tax_settlement_lines
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "cnt": 0
  }
]
```

#### sales_invoice_line_taxes dengan PB1-10
**Query SQL:**
```sql
SELECT * FROM sales_invoice_line_taxes WHERE tax_rate_kode = 'PB1-10' OR tax_rate_kode LIKE 'PB1%'
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### purchase_invoice_line_taxes dengan PB1-10
**Query SQL:**
```sql
SELECT * FROM purchase_invoice_line_taxes WHERE tax_rate_kode = 'PB1-10' OR tax_rate_kode LIKE 'PB1%'
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### Cek eksistensi tabel direct_cash_sale_line_taxes
**Query SQL:**
```sql
SELECT name FROM sqlite_master WHERE type='table' AND name='direct_cash_sale_line_taxes'
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### Distribusi tax_rate_kode di sales_invoice_line_taxes
**Query SQL:**
```sql
SELECT tax_rate_kode, COUNT(*) AS cnt, COALESCE(SUM(tax_nominal), 0) AS sum_sen FROM sales_invoice_line_taxes GROUP BY tax_rate_kode
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### Distribusi tax_rate_kode di purchase_invoice_line_taxes
**Query SQL:**
```sql
SELECT tax_rate_kode, COUNT(*) AS cnt, COALESCE(SUM(tax_nominal), 0) AS sum_sen FROM purchase_invoice_line_taxes GROUP BY tax_rate_kode
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

---

### BLOK 4 — Audit Read-Only `core/settings_hygiene.py` & Daftar Lengkap `settings`

#### Output `core.settings_hygiene.audit_settings_hygiene(c)` (Verbatim JSON)
```json
{
  "total_settings": 103,
  "personnel_settings_keys": [
    "akun_kasbon_employee",
    "akun_kasbon_tk"
  ],
  "items": [
    {
      "key": "pajak_resto_aktif",
      "value": "0",
      "classification": "DEAD_ORPHAN",
      "canonical_key": null,
      "canonical_value": null,
      "clear_mode": "DELETE_ROW",
      "action": "DELETE_DEAD_ORPHAN",
      "reason": "Flag modul F&B lama; pajak daerah PB1 kini dikelola langsung melalui master tax_rates/tax_jenis.",
      "links": {
        "coa_exists": false,
        "coa_nama": null,
        "coa_active": null,
        "is_leaf": null,
        "is_contra": null,
        "anchor_1": null,
        "report_type": null,
        "normal_balance": null,
        "cat_nama": null,
        "journal_lines_total": 0,
        "journal_lines_active": 0,
        "active_debit_sen": 0,
        "active_kredit_sen": 0,
        "table_refs": {},
        "other_settings_keys": [
          "inv_allow_negative",
          "inv_enabled",
          "npwp_customer_required",
          "npwp_vendor_required",
          "status_pemotong_pph21",
          "status_pkp"
        ]
      }
    }
  ],
  "unknown_coa_keys": [],
  "summary": {
    "DELETE_DEAD_ORPHAN": 1
  }
}
```

#### Seluruh key & nilai non-rahasia di tabel settings
**Query SQL:**
```sql
SELECT key, value, created_at, updated_at, updated_by FROM settings ORDER BY key
```
**Row Count:** `103`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "key": "akun_beban_bpjs_kes",
    "value": "6620013",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk",
    "value": "5500019",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jht",
    "value": "6620012",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jkk",
    "value": "6620014",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jkm",
    "value": "6620015",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_bpjs_tk_jp",
    "value": "6620016",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_mhd",
    "value": "2240010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_beban_pph21",
    "value": "6660010",
    "created_at": "2026-09-20 00:06:06",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_beban_pph_final_konstruksi",
    "value": "6660018",
    "created_at": "2026-10-07 07:16:31",
    "updated_at": "2026-10-07 07:16:31",
    "updated_by": null
  },
  {
    "key": "akun_beban_pph_final_umkm",
    "value": "6660020",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "akun_beban_selisih_persediaan",
    "value": "6670024",
    "created_at": "2026-11-17 13:36:55",
    "updated_at": "2026-11-17 13:36:55",
    "updated_by": "SETTINGS_HYGIENE"
  },
  {
    "key": "akun_gaji",
    "value": "6620010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang",
    "value": "2200010",
    "created_at": "2026-09-20 00:06:06",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_hutang_bpjs_kes",
    "value": "2240012",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk",
    "value": "2240017",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jht",
    "value": "2240011",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jkk",
    "value": "2240013",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jkm",
    "value": "2240014",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_bpjs_tk_jp",
    "value": "2240015",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_gaji_employee",
    "value": "2240010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_hutang_pph_final_konstruksi",
    "value": "2230013",
    "created_at": "2026-10-07 07:16:31",
    "updated_at": "2026-10-07 07:16:31",
    "updated_by": null
  },
  {
    "key": "akun_hutang_upah_tk",
    "value": "2240016",
    "created_at": "2026-09-20 00:06:06",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kas",
    "value": "1100010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kas_kecil",
    "value": "1125020",
    "created_at": "2026-09-20 00:06:06",
    "updated_at": "2026-10-08 07:36:28",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kasbon_employee",
    "value": "1125010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_kasbon_tk",
    "value": "1125010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_laba_ditahan",
    "value": "3300013",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_laba_rugi_tahun_berjalan",
    "value": "3300012",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_modal_pemilik",
    "value": "3300010",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": "2026-10-31 07:55:48",
    "updated_by": null
  },
  {
    "key": "akun_pendapatan_lain",
    "value": "4420011",
    "created_at": "2026-09-23 13:56:37",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_pendapatan_proyek",
    "value": "4400011",
    "created_at": "2026-11-02 12:34:09",
    "updated_at": "2026-11-02 12:34:09",
    "updated_by": null
  },
  {
    "key": "akun_pendapatan_utama",
    "value": "4400010",
    "created_at": "2026-11-02 12:34:09",
    "updated_at": "2026-11-02 12:34:09",
    "updated_by": null
  },
  {
    "key": "akun_piutang",
    "value": "1120010",
    "created_at": "2026-09-20 00:06:06",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_piutang_retensi",
    "value": "1130010",
    "created_at": "2026-11-02 12:34:09",
    "updated_at": "2026-11-02 12:34:09",
    "updated_by": null
  },
  {
    "key": "akun_potongan_lain",
    "value": "6620020",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_potongan_lain_tk",
    "value": "5500011",
    "created_at": "2026-10-07 07:20:40",
    "updated_at": "2026-10-07 07:20:40",
    "updated_by": null
  },
  {
    "key": "akun_pph21",
    "value": "2230011",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_pph23",
    "value": "2230012",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_pph2529",
    "value": "1150013",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_pph_badan",
    "value": "2230014",
    "created_at": "2026-09-26 03:40:13",
    "updated_at": "2026-09-26 03:40:13",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_pph_dibayar_dimuka",
    "value": "1150017",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_pph_final_umkm",
    "value": "2230016",
    "created_at": "2026-10-07 07:17:32",
    "updated_at": "2026-10-07 07:17:32",
    "updated_by": null
  },
  {
    "key": "akun_ppn_keluaran",
    "value": "2230010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_ppn_masukan",
    "value": "1150012",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-10-21 15:49:16",
    "updated_by": "AUDIT_REMEDIATION"
  },
  {
    "key": "akun_prive_pemilik",
    "value": "3310010",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": "2026-10-31 08:11:32",
    "updated_by": null
  },
  {
    "key": "akun_rugi_pelepasan_aset",
    "value": "6670014",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-24 08:13:58",
    "updated_by": "system_fix19"
  },
  {
    "key": "akun_tk_borongan",
    "value": "5500018",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_tk_langsung",
    "value": "5500011",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_uang_muka_customer",
    "value": "2220010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "akun_um_vendor",
    "value": "1150010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:06:06",
    "updated_by": "seed_coa_v13"
  },
  {
    "key": "annual_closing_approve",
    "value": "[\"owner\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "annual_closing_request",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "annual_reopen_approve",
    "value": "[\"owner\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "annual_reopen_request",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "auth_secret",
    "value": "[REDACTED len=64]",
    "created_at": "2026-09-19 13:26:46",
    "updated_at": "2026-09-19 13:26:46",
    "updated_by": "system"
  },
  {
    "key": "company_address",
    "value": "",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "company_logo",
    "value": "/uploads/company_logo_230c4f70fc23.png",
    "created_at": "2026-10-18 16:30:29",
    "updated_at": "2026-10-18 16:36:56",
    "updated_by": "ADMIN01"
  },
  {
    "key": "company_name",
    "value": "Rembrandt Interior",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 18:10:15",
    "updated_by": null
  },
  {
    "key": "current_branch_id",
    "value": "10000",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null
  },
  {
    "key": "dasar_pengenaan_bpjs",
    "value": "[\"gaji_pokok\",\"tunj_jabatan\"]",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "dasar_pengenaan_bpjs_upah",
    "value": "[\"upah_pokok\"]",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "dasar_pengenaan_pph",
    "value": "[\"gaji_pokok\",\"tunj_jabatan\",\"tunj_makan\",\"tunj_transport\",\"lembur\",\"tunj_lain\"]",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-19 06:30:36",
    "updated_by": null
  },
  {
    "key": "dasar_pengenaan_pph_upah",
    "value": "[\"upah_pokok\",\"lembur\",\"uang_makan\",\"uang_transport\",\"uang_lain\"]",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "entity_legal_type",
    "value": "PRIBADI",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": "2026-10-31 06:19:27",
    "updated_by": null
  },
  {
    "key": "fiscal_year",
    "value": "2026",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "head_branch_id",
    "value": "10000",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-19 06:27:44",
    "updated_by": null
  },
  {
    "key": "inv_allow_negative",
    "value": "0",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "inv_coa_hpp",
    "value": "5510010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:13:36",
    "updated_by": null
  },
  {
    "key": "inv_coa_persediaan",
    "value": "1140010",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-20 00:13:36",
    "updated_by": null
  },
  {
    "key": "inv_enabled",
    "value": "0",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "modul_aset_aktif",
    "value": "1",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "modul_invoice_aktif",
    "value": "1",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "modul_po_aktif",
    "value": "1",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "nama_brand",
    "value": "Rembrandt",
    "created_at": "2026-09-20 18:10:15",
    "updated_at": "2026-09-20 18:10:15",
    "updated_by": null
  },
  {
    "key": "nama_usaha",
    "value": "Rembrandt Interior",
    "created_at": "2026-09-20 18:10:15",
    "updated_at": "2026-09-20 18:10:15",
    "updated_by": null
  },
  {
    "key": "npwp",
    "value": "",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "npwp_customer_required",
    "value": "0",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "npwp_vendor_required",
    "value": "0",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "pajak_resto_aktif",
    "value": "0",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "payroll_payment_cutover_tanggal",
    "value": "2026-01-01",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-09-26 14:41:53",
    "updated_by": null
  },
  {
    "key": "permission_annual_closing_approve",
    "value": "[\"owner\"]",
    "created_at": "2026-09-24 08:18:54",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_annual_closing_request",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-24 08:18:54",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_annual_reopen_approve",
    "value": "[\"owner\"]",
    "created_at": "2026-09-24 08:18:54",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_annual_reopen_request",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-24 08:18:54",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_approve",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-22 09:13:51",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_exception_approve",
    "value": "[\"owner\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_exception_request",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_exception_revoke",
    "value": "[\"owner\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_init",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-22 07:38:59",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_lock",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-22 07:39:08",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_self_approve",
    "value": "[]",
    "created_at": "2026-09-24 08:18:54",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "permission_period_unlock",
    "value": "[\"owner\", \"admin\"]",
    "created_at": "2026-09-22 09:40:38",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "petty_cash_item_prefix",
    "value": "[ops]",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "pkp_effective_date",
    "value": "",
    "created_at": "2026-09-21 17:01:23",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "ppn_rate",
    "value": "11",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "registry_decorative_cleanup_v1",
    "value": "1",
    "created_at": "2026-09-19 06:30:43",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "role_templates_seed_version",
    "value": "3",
    "created_at": "2026-09-19 06:30:43",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "role_templates_seeded",
    "value": "1",
    "created_at": "2026-09-19 06:30:43",
    "updated_at": null,
    "updated_by": null
  },
  {
    "key": "status_pemotong_pph21",
    "value": "0",
    "created_at": "2026-09-26 14:05:12",
    "updated_at": "2026-09-26 14:05:12",
    "updated_by": null
  },
  {
    "key": "status_pkp",
    "value": "0",
    "created_at": "2026-09-19 06:26:39",
    "updated_at": "2026-10-07 05:26:10",
    "updated_by": null
  },
  {
    "key": "tax_profile_locked",
    "value": "1",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": "2026-11-03 06:51:27",
    "updated_by": null
  },
  {
    "key": "tax_regime",
    "value": "UMKM_FINAL",
    "created_at": "2026-10-07 07:16:31",
    "updated_at": "2026-10-07 07:17:32",
    "updated_by": null
  },
  {
    "key": "tax_tier",
    "value": "TIER_NON_PKP",
    "created_at": "2026-10-30 11:10:45",
    "updated_at": null,
    "updated_by": null
  }
]
```

---

### BLOK 5 — Observasi Tambahan Terkait (`F-68` & `F-34`)

#### Seluruh baris personnel_tax_profiles + status master employees/workers
**Query SQL:**
```sql
SELECT ptp.*,
                   e.nama AS emp_nama, e.is_active AS emp_is_active, e.status AS emp_status, e.branch_id AS emp_branch_id,
                   w.nama AS wrk_nama, w.is_active AS wrk_is_active, w.status AS wrk_status, w.branch_id AS wrk_branch_id
            FROM personnel_tax_profiles ptp
            LEFT JOIN employees e ON ptp.kat_emp = 'EMPLOYEE' AND e.kode = ptp.person_kode
            LEFT JOIN workers w ON ptp.kat_emp = 'WORKER' AND w.kode = ptp.person_kode
            ORDER BY ptp.branch_id, ptp.kat_emp, ptp.person_kode
```
**Row Count:** `13`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 13,
    "person_kode": "TKGRMB-DED010",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/2",
    "berlaku_mulai": "2026-10-24",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 0,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-11-07 08:40:19",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "DEDE HILMAN",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 11,
    "person_kode": "TKGRMB-RIA008",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "TK/0",
    "berlaku_mulai": "2026-10-24",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 0,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-11-07 08:31:40",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "RIAN MAULANA",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 12,
    "person_kode": "TKGRMB-SUH009",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "TK/0",
    "berlaku_mulai": "2026-10-24",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 0,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-11-07 08:38:13",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "SUHENDI",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 6,
    "person_kode": "EMPRMB-RUS002",
    "kat_emp": "EMPLOYEE",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/2",
    "berlaku_mulai": "2026-09-27",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-27 06:38:07",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": "RUSTAM TANAMAS",
    "emp_is_active": 1,
    "emp_status": "Aktif",
    "emp_branch_id": 10000,
    "wrk_nama": null,
    "wrk_is_active": null,
    "wrk_status": null,
    "wrk_branch_id": null
  },
  {
    "id": 5,
    "person_kode": "EMPRMB-SIS001",
    "kat_emp": "EMPLOYEE",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/3",
    "berlaku_mulai": "2026-09-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-27 04:44:04",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": "SISWANTO",
    "emp_is_active": 1,
    "emp_status": "Aktif",
    "emp_branch_id": 10000,
    "wrk_nama": null,
    "wrk_is_active": null,
    "wrk_status": null,
    "wrk_branch_id": null
  },
  {
    "id": 7,
    "person_kode": "EMPRMB-WIS003",
    "kat_emp": "EMPLOYEE",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/3",
    "berlaku_mulai": "2026-09-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-27 06:39:21",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": "WISTIAMAN TANAMAS",
    "emp_is_active": 1,
    "emp_status": "Aktif",
    "emp_branch_id": 10000,
    "wrk_nama": null,
    "wrk_is_active": null,
    "wrk_status": null,
    "wrk_branch_id": null
  },
  {
    "id": 8,
    "person_kode": "TKGRMB-BAM005",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/1",
    "berlaku_mulai": "2026-09-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-29 06:11:19",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "BAMBANG SUGIARTO",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 9,
    "person_kode": "TKGRMB-IMA006",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/2",
    "berlaku_mulai": "2026-09-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-29 06:16:21",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "IMAMUDIN",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 4,
    "person_kode": "TKGRMB-KAS004",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/0",
    "berlaku_mulai": "2026-09-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-27 04:36:17",
    "created_by": "system",
    "updated_at": "2026-10-03 19:42:12",
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "KASTOLANI",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 2,
    "person_kode": "TKGRMB-KUS002",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/0",
    "berlaku_mulai": "2026-09-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-27 03:56:16",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "KUSYANTO",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 1,
    "person_kode": "TKGRMB-NAH001",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/1",
    "berlaku_mulai": "2026-09-15",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-26 11:38:06",
    "created_by": "system",
    "updated_at": null,
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "NAHROWI",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 10,
    "person_kode": "TKGRMB-TUK007",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/1",
    "berlaku_mulai": "2026-10-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-10-03 10:49:25",
    "created_by": "system",
    "updated_at": "2026-11-15 13:16:52",
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "TUKIMAN",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  },
  {
    "id": 3,
    "person_kode": "TKGRMB-WAR003",
    "kat_emp": "WORKER",
    "skema_pemotongan": "GROSS",
    "npwp": "",
    "status_ptkp": "K/0",
    "berlaku_mulai": "2026-09-01",
    "berlaku_sampai": null,
    "is_active": 1,
    "branch_id": 10000,
    "anchor_1": null,
    "anchor_2": null,
    "created_at": "2026-09-27 03:57:35",
    "created_by": "system",
    "updated_at": "2026-11-15 13:16:36",
    "updated_by": null,
    "link_01": null,
    "link_02": null,
    "emp_nama": null,
    "emp_is_active": null,
    "emp_status": null,
    "emp_branch_id": null,
    "wrk_nama": "WARTONO",
    "wrk_is_active": 1,
    "wrk_status": "Aktif",
    "wrk_branch_id": 10000
  }
]
```

#### settings inv_enabled / inventory_enabled
**Query SQL:**
```sql
SELECT key, value, updated_at, updated_by FROM settings WHERE key IN ('inv_enabled', 'inventory_enabled', 'inv_default_location', 'inv_coa_persediaan', 'inv_coa_hpp') ORDER BY key
```
**Row Count:** `3`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "key": "inv_coa_hpp",
    "value": "5510010",
    "updated_at": "2026-09-20 00:13:36",
    "updated_by": null
  },
  {
    "key": "inv_coa_persediaan",
    "value": "1140010",
    "updated_at": "2026-09-20 00:13:36",
    "updated_by": null
  },
  {
    "key": "inv_enabled",
    "value": "0",
    "updated_at": null,
    "updated_by": null
  }
]
```

#### module_registry M-146 / inventory
**Query SQL:**
```sql
SELECT * FROM module_registry WHERE module_key IN ('M-146', 'inventory')
```
**Row Count:** `1`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "module_key": "M-146",
    "label": "Inventory",
    "is_active": 1,
    "created_at": "2026-09-19 06:26:39",
    "created_by": "system",
    "updated_at": "2026-09-26 14:06:14",
    "updated_by": null,
    "branch_id": 10000,
    "link_02": null
  }
]
```

#### Ringkasan inv_movements per jenis, status, is_active, anchor_1, anchor_2, branch_id
**Query SQL:**
```sql
SELECT jenis, status, is_active, anchor_1, anchor_2, branch_id,
                   COUNT(*) AS cnt, MIN(tgl_transaksi) AS min_tgl, MAX(tgl_transaksi) AS max_tgl
            FROM inv_movements
            GROUP BY jenis, status, is_active, anchor_1, anchor_2, branch_id
            ORDER BY jenis, status, is_active
```
**Row Count:** `2`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "jenis": "IN",
    "status": "POSTED",
    "is_active": 1,
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000,
    "cnt": 10,
    "min_tgl": "2026-09-14",
    "max_tgl": "2026-10-08"
  },
  {
    "jenis": "OUT",
    "status": "POSTED",
    "is_active": 1,
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000,
    "cnt": 10,
    "min_tgl": "2026-09-14",
    "max_tgl": "2026-10-08"
  }
]
```

#### Detail baris inv_movements (seluruhnya jika <= 100)
**Query SQL:**
```sql
SELECT kode, tgl_transaksi, jenis, ref_dokumen, status, is_active, location_kode, cost_center, anchor_1, anchor_2, branch_id FROM inv_movements ORDER BY tgl_transaksi, kode LIMIT 100
```
**Row Count:** `20`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "kode": "IVMRMB-2609-00001",
    "tgl_transaksi": "2026-09-14",
    "jenis": "IN",
    "ref_dokumen": "INV-NOTA SISWANTO",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00002",
    "tgl_transaksi": "2026-09-14",
    "jenis": "OUT",
    "ref_dokumen": "INV-NOTA SISWANTO",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00003",
    "tgl_transaksi": "2026-09-15",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2609-001",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00004",
    "tgl_transaksi": "2026-09-15",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2609-001",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00005",
    "tgl_transaksi": "2026-09-15",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00006",
    "tgl_transaksi": "2026-09-15",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00007",
    "tgl_transaksi": "2026-09-15",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00008",
    "tgl_transaksi": "2026-09-15",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00009",
    "tgl_transaksi": "2026-09-15",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00010",
    "tgl_transaksi": "2026-09-15",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00011",
    "tgl_transaksi": "2026-09-15",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00012",
    "tgl_transaksi": "2026-09-15",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00013",
    "tgl_transaksi": "2026-09-15",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00014",
    "tgl_transaksi": "2026-09-15",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00015",
    "tgl_transaksi": "2026-09-15",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2609-00016",
    "tgl_transaksi": "2026-09-15",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2609-002",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2610-00001",
    "tgl_transaksi": "2026-10-08",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2610-001",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2610-00002",
    "tgl_transaksi": "2026-10-08",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2610-001",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2610-00003",
    "tgl_transaksi": "2026-10-08",
    "jenis": "IN",
    "ref_dokumen": "INV-INVRMB-2610-001",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  },
  {
    "kode": "IVMRMB-2610-00004",
    "tgl_transaksi": "2026-10-08",
    "jenis": "OUT",
    "ref_dokumen": "INV-INVRMB-2610-001",
    "status": "POSTED",
    "is_active": 1,
    "location_kode": "LOCRMB-XXX003",
    "cost_center": "PRYRMB-GLC001",
    "anchor_1": null,
    "anchor_2": null,
    "branch_id": 10000
  }
]
```

#### Seluruh baris inv_stock_balances
**Query SQL:**
```sql
SELECT * FROM inv_stock_balances ORDER BY inv_item_kode, location_kode
```
**Row Count:** `9`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "inv_item_kode": "ITMRMB-XXX0009",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-08 05:38:32",
    "version": 1,
    "created_at": "2026-10-08 05:38:32",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0010",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-08 05:38:32",
    "version": 1,
    "created_at": "2026-10-08 05:38:32",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0014",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-11 12:41:26",
    "version": 1,
    "created_at": "2026-10-11 12:41:26",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0022",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-19 03:44:08",
    "version": 1,
    "created_at": "2026-10-19 03:44:08",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0023",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-19 03:44:08",
    "version": 1,
    "created_at": "2026-10-19 03:44:08",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0024",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-19 03:44:08",
    "version": 1,
    "created_at": "2026-10-19 03:44:08",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0025",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-19 03:44:08",
    "version": 1,
    "created_at": "2026-10-19 03:44:08",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0029",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-19 03:44:08",
    "version": 1,
    "created_at": "2026-10-19 03:44:08",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  },
  {
    "inv_item_kode": "ITMRMB-XXX0030",
    "location_kode": "LOCRMB-XXX003",
    "branch_id": 10000,
    "stok_qty": 0.0,
    "stok_booking": 0.0,
    "updated_at": "2026-10-19 03:44:08",
    "version": 1,
    "created_at": "2026-10-19 03:44:08",
    "created_by": "system",
    "updated_by": null,
    "anchor_1": null,
    "anchor_2": null,
    "link_01": null,
    "link_02": null
  }
]
```

#### Seluruh baris inv_valuation_balances
**Query SQL:**
```sql
SELECT * FROM inv_valuation_balances ORDER BY inv_item_kode, branch_id
```
**Row Count:** `0`
**Output Mentah (Verbatim JSON):**
```json
[]
```

#### Seluruh baris inv_locations
**Query SQL:**
```sql
SELECT * FROM inv_locations ORDER BY id
```
**Row Count:** `3`
**Output Mentah (Verbatim JSON):**
```json
[
  {
    "id": 1,
    "kode": "LOCRMB-XXX001",
    "nama": "GUDANG WORKSHOP",
    "jenis_lokasi": "GUDANG_UTAMA",
    "keterangan": "PASAR KEMIS, TANGERANG",
    "is_active": 1,
    "version": 1,
    "created_at": "2026-09-28 14:44:13",
    "created_by": "1",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 2,
    "kode": "LOCRMB-XXX002",
    "nama": "GUDANG KANTOR",
    "jenis_lokasi": "GUDANG_UTAMA",
    "keterangan": "KANTOR CITIWALK",
    "is_active": 1,
    "version": 1,
    "created_at": "2026-09-28 14:44:59",
    "created_by": "1",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  },
  {
    "id": 3,
    "kode": "LOCRMB-XXX003",
    "nama": "SITE WAREHOUSE",
    "jenis_lokasi": "GUDANG_PROYEK",
    "keterangan": "GUDANG LOKASI PROYEK BERJALAN",
    "is_active": 1,
    "version": 1,
    "created_at": "2026-10-08 02:03:19",
    "created_by": "1",
    "updated_at": null,
    "updated_by": null,
    "branch_id": 10000,
    "link_01": null,
    "link_02": null
  }
]
```

---

## 3. MATRIKS REKOMENDASI KEPUTUSAN (TANPA EKSEKUSI)

> Seluruh rekomendasi di bawah ini adalah opsi keputusan operasional/hygiene untuk disetujui User (`K-19+`). Belum ada mutasi data atau kode yang dijalankan.

| ID Temuan | Fakta Aktual DB Production (`SHA256: 6C1B7DDDDACC926416A5384E8801E80D95C9315285772674DE0C48BDE7241648`) | Pilihan Tindakan Aman & Teraudit | Dampak Jika Dibiarkan Saat UAT | Prasyarat Sebelum Eksekusi |
|---|---|---|---|---|
| **F-08** (`coa` `4410014` & Akun Bunga/Admin Bank) | 1. Akun `4410014` (`nama='non alokasi'`, `anchor_1='ROLE_REVENUE_MAIN'`, `is_active=1`, `branch_id=10000`) memiliki **`0` baris** di `journal_lines`, `sales_invoice_lines`, `purchase_invoice_lines`, `petty_cash_lines`, `ahs_coa_mapping_lines`, `saldo_awal`, maupun `settings` (`inspect_coa_links` kosong total).<br>2. `4420010` (`Pendapatan Bunga Bank`, `ROLE_REVENUE_OTHER`, 1 baris aktif kredit `25603` sen), `6660011` (`Beban Administrasi Bank`, `ROLE_EXPENSE_OPERATIONAL`, 6 baris aktif debit `4400000` sen), dan `6660015` (`Beban PPh Final Bunga Bank`, `ROLE_EXPENSE_OPERATIONAL`, 1 baris aktif debit `5121` sen) aktif bertransaksi.<br>3. `bank_accounts` memiliki 1 rekening aktif (`BNKRMB-BCA001` -> `1110010`), sedangkan `1110011` (`Bank Payroll`) belum tertaut ke `bank_accounts` (`0` jurnal). | **Opsi A (Direkomendasikan untuk `4410014`):** Nonaktifkan `4410014` lewat endpoint resmi `DELETE /api/coa/4410014` (UI Master COA -> Nonaktifkan), yang memicu `UPDATE coa SET is_active = 0` + pencatatan `audit_log` (atau rename jika memang disengaja).<br>**Opsi B (Akun Bunga/Admin Bank):** Biarkan struktur `anchor_1` eksisting sesuai keputusan `K-02` (UI `BankReconciliationPage` sudah memakai `<SearchableSelect>` data-blind atas `ROLE_REVENUE_OTHER` / `ROLE_EXPENSE_*`). | - Jika `4410014` (`non alokasi`) dibiarkan `is_active=1`, akun berlabel ambigu ini akan tetap muncul di seluruh dropdown Pendapatan Utama (`SalesInvoicesPage`, `DirectSalesPage`, `CoaSelect`) dan berisiko dipilih operator saat UAT.<br>- Untuk akun bunga/admin bank, tidak ada bug fungsional karena `K-02` & `T-11` (`K-14`) sudah menyaring akun modul dan menghilangkan regex preset. | 1. Backup DB sebelum mutasi.<br>2. Konfirmasi pemilik bisnis apakah akun `4410014` (`non alokasi`) memang residu uji coba yang boleh dinonaktifkan (`is_active=0`). |
| **F-52 (Poin 1)** (Draf `DFT-KWT-2610-001` di `sales_invoices`) | 1 baris di `sales_invoices` (`kode='DFT-KWT-2610-001'`, `tanggal='2026-10-19'`, `status='DRAFT'`, `is_active=1`, `journal_kode=''`, `total=2310000000` sen [Rp 23.100.000], `anchor_1='KWITANSI_TERMIN'`, `updated_by='AUDIT_REMEDIATION'`) + 1 baris anak di `sales_invoice_lines` (`coa_kode='4400010'`). `0` baris di `sales_invoice_line_taxes`, `payment_in_lines`, `tax_ledger_entries`, dan `audit_log`. Query deteksi `routes/reports_api.py:230-234` menghasilkan `cnt=1, total_sen=2310000000`. | **Opsi A (Direkomendasikan):** Void draf warisan via endpoint resmi `DELETE /api/sales/invoices/DFT-KWT-2610-001` (UI Faktur Penjualan -> Void/Hapus Draf) yang mengubah `status='VOID'` & menulis `audit_log`, **lalu** buat ulang draf termin proyek tersebut di modul resmi `Kwitansi & Termin Proyek` (`SAL-04` -> tabel `kwitansi`) apabila tagihan proyek `PRYRMB-SEK003` memang masih akan ditagihkan.<br>**Opsi B:** Biarkan jika hanya ingin menjaga arsip draf lama. | 1. Panel `rep_pajak` (`routes/reports_api.py:235-240`) akan terus menampilkan status `TERDETEKSI_ANOMALI` (`1` faktur senilai Rp 23.100.000) selama UAT.<br>2. Draf tidak pernah menjadi jurnal GL maupun masuk ke `kwitansi` (`0` baris), serta tetap muncul sebagai draf menggantung di daftar `SalesInvoicesPage` (bukan di `ContractorBillingPage`). | 1. Backup DB sebelum mutasi.<br>2. Konfirmasi operator apakah proyek `PRYRMB-SEK003` (`BQ :18/CT6/0826 - Rev 1.0`) sudah selesai/ditagihkan ulang lewat `kwitansi` atau perlu diinput ulang di `SAL-04` setelah draf lama di-void.<br>3. Catatan: periode `2026-10` belum masuk `period_lock` (status terbuka) dan `void_invoice` juga mengecualikan `DRAFT` dari `check_period_lock`. |
| **F-52 (Poin 2)** (`numbering_rules` `payment` `PAYRMB`) | `numbering_rules` `entity_name='payment'` (`prefix='PAYRMB'`, `current_sequence=3`, `last_period='2611'`, `table_name='journal_header'`). Di `journal_header`, terdapat **38 baris `PAYRMB-*`** (`2609`: 10, `2610`: 25, `2611`: 3) yang seluruhnya bersumber dari `payment_out_header` (`PAYROLL_PAYMENT` & `PURCHASE_PAYMENT`). Sementara `payment_in_header` hanya berisi **1 baris** (`DPRMB-2609-0001`), dan `sales_payment` (`SPRMB`) maupun `kwitansi` (`KWTRMB`) masih `current_sequence=0` (`0` baris). | **Opsi A (Direkomendasikan — Biarkan/JANGAN Ubah `table_name` ke `payment_in_header`):** Pertahankan `table_name='journal_header'` sesuai cetak biru `config/numbering_defaults.json:121-127` & `migrations/runner.py:3229-3232`. Sebab `generate_kode(c, 'payment')` dipakai bersama oleh `payment_out_header` (`PAYROLL_PAYMENT`, `PURCHASE_PAYMENT`) dan `payment_in_header` (`routes/sales_api.py:1245`), dan `journal_header` adalah tabel titik temu bersama keduanya.<br>**Opsi B (Masa Depan / Pasca-UAT):** Jika kelak ingin memisahkan nomor kasir AR ke `SPRMB`, hal itu adalah perubahan kontrak penomoran kode (`sales_api.py`), bukan perbaikan data DB. | 1. Jika dibiarkan pada kondisi saat ini (`table_name='journal_header'`), **AMAN saat UAT** karena `PAYRMB-2611-004` dst. akan terbaca tepat terhadap 38 jurnal `PAYRMB-*` eksisting.<br>2. Sebaliknya, **BAHAYA** jika `table_name` diubah ke `payment_in_header`: karena `payment_in_header` tidak punya baris `PAYRMB-*`, `db_max` akan terbaca `0` dan bila terjadi reset/inkonsistensi sequence berpotensi bentrok dengan `payment_out_header` / `journal_header` (`UNIQUE PK`). | Tidak perlu eksekusi mutasi DB; tutup aspek `table_name='journal_header'` pada `F-52` sebagai konfigurasi normal lintas-modul `journal_header`. (Catatan kecil: perhatikan saat pembuatan draf `payment_out_header` di bulan baru agar sequence terjaga oleh `current_sequence` atomik).
| **F-59 & F-73(b)** (`PB1-10` tanpa COA & Status Pajak Daerah) | `tax_jenis`: `PB1` aktif (`requires_pkp=0`, `default_coa_kode=NULL`). `tax_rates`: `PB1-10` (`id=22`) aktif (`tarif_bp=1000` [10%], `coa_kode=NULL`, `branch_id=0`). Tabel `coa` belum memiliki akun Utang Pajak Daerah / PB1 (`2230010` s.d. `2230016` hanya PPN/PPh). `settings`: `tax_regime='UMKM_FINAL'`, `status_pkp='0'`, `status_pemotong_pph21='0'`, `entity_legal_type='PRIBADI'`, `tax_profile_locked='1'`. Seluruh tabel transaksi pajak (`tax_ledger_entries`, `tax_settlement_header`, `tax_settlement_lines`, `sales_invoice_line_taxes`, `purchase_invoice_line_taxes`) berjumlah **`0` baris**. | **Opsi A (Jika Perusahaan TIDAK Memungut PB1 Restoran — Interior/Konstruksi):** Nonaktifkan `PB1-10` (`is_active=0` via endpoint `DELETE /api/tax/rates/22` atau UI `DasarPajakPage`), sehingga tidak tampil sebagai opsi tarif aktif di POS/Penjualan.<br>**Opsi B (Jika Akan Menguji/Menggunakan PB1 Saat UAT):** Buat 1 akun COA Liabilitas Utang Pajak Daerah PB1 di Master COA (`report_type='BS'`, `normal_balance='K'`, `is_leaf=1`, `is_contra=0`, `branch_id=10000`), lalu tautkan ke `tax_rates.PB1-10` via UI/endpoint `PUT /api/tax/rates/22`. | - Dengan perbaikan `T-10` (`K-13`), POS (`DirectSalesPage`) hanya menampilkan tarif PB1 yang **sudah punya COA** (`availablePosTaxes`). Jika `PB1-10.coa_kode` tetap `NULL`, `PB1-10` tidak muncul di POS, namun di `SalesInvoicesPage` / backend jika dipilih akan ditolak `HTTP 400: Tarif PB1-10 belum memiliki COA utang pajak daerah`.<br>- Jika perusahaan bukan wajib pungut PB1, membiarkannya aktif tanpa COA menimbulkan kebingungan operator saat melihat daftar tarif di `DasarPajakPage`. | 1. Backup DB sebelum mutasi.<br>2. Konfirmasi pemilik usaha: apakah entitas Rembrandt Interior memungut pajak daerah PB1 atau tidak (`PB1-10` murni seed F&B bawaan).
| **Audit `settings_hygiene`** (`pajak_resto_aktif='0'` & `settings`) | `audit_settings_hygiene(c)` memindai 103 baris `settings`: `unknown_coa_keys = []`, `SUPERSEDED_LEGACY = 0`, dan tepat **1 item `DEAD_ORPHAN`**: `pajak_resto_aktif = '0'` (`clear_mode='DELETE_ROW'`, `action='DELETE_DEAD_ORPHAN'`). Pada dump 103 key `settings`, juga teramati key non-COA di luar `_ALLOWED_SETTINGS_KEYS` & `seed_settings.json` yaitu `modul_aset_aktif='1'`, `modul_invoice_aktif='1'`, `modul_po_aktif='1'`, `inv_allow_negative='0'`, `annual_closing_*`/`annual_reopen_*` (4 key duplikat tanpa prefix `permission_`), serta flag seed internal (`registry_decorative_cleanup_v1`, `role_templates_seed*`). | **Opsi A (Direkomendasikan untuk `pajak_resto_aktif`):** Jalankan `apply_settings_hygiene(c, actor='SETTINGS_HYGIENE')` untuk menghapus baris `pajak_resto_aktif` secara teraudit ke `audit_log`.<br>**Opsi B (Untuk key non-COA lain):** JANGAN hapus `modul_*`, `inv_allow_negative`, atau `annual_*` tanpa audit pemanggil kode terlebih dahulu; biarkan sampai diverifikasi apakah masih ada pembaca runtime. | `pajak_resto_aktif='0'` tidak menimbulkan error runtime saat UAT, tetapi menjadi residu legacy F&B yang setiap kali akan memicu temuan di `audit_settings_hygiene`. | 1. Backup DB sebelum menjalankan `apply_settings_hygiene`.<br>2. Verifikasi pasca-eksekusi bahwa `audit_settings_hygiene` mengembalikan `items=[]`, `unknown_coa_keys=[]`, `summary={}`.
| **F-68** (`personnel_tax_profiles` ber-`branch_id = 0`) | Dari 13 baris di `personnel_tax_profiles`, tepat **3 baris** memiliki `branch_id = 0` (`TKGRMB-DED010` DEDE HILMAN `K/2`, `TKGRMB-RIA008` RIAN MAULANA `TK/0`, `TKGRMB-SUH009` SUHENDI `TK/0`), sedangkan master `workers` ketiganya berstatus `is_active=1`, `status='Aktif'`, `branch_id=10000`. Ke-10 baris personel lain sudah ber-`branch_id=10000`. | **Opsi A (Direkomendasikan — Non-SQL / Via UI/Endpoint Resmi):** Karena `T-13` (`K-16`) sudah menambahkan self-healing `branch_id` di `WorkerRepository.update()`, buka dan simpan ulang (*Edit -> Simpan* tanpa ubah data) masing-masing profil tukang `TKGRMB-RIA008`, `TKGRMB-SUH009`, `TKGRMB-DED010` melalui UI Master Tukang (`PUT /api/payroll/workers/{kode}`), yang otomatis memperbarui `personnel_tax_profiles.branch_id = 10000` & `updated_at` disertai `audit_log`.<br>**Opsi B:** Patch SQL terkontrol (`UPDATE personnel_tax_profiles SET branch_id = 10000 WHERE branch_id = 0 AND person_kode IN ('TKGRMB-DED010','TKGRMB-RIA008','TKGRMB-SUH009')`) + entri `audit_log` jika ingin sekali jalan. | Jika dibiarkan `branch_id=0`, query laporan/perhitungan yang memfilter `ptp.branch_id = current_branch_id (10000)` (atau proses sync cabang kelak) berisiko tidak menemukan profil pajak ketiga tukang tersebut saat UAT upah lapangan / laporan PPh 21. | 1. Backup DB sebelum eksekusi.<br>2. Setelah simpan ulang 3 tukang via UI/API, verifikasi `SELECT COUNT(*) FROM personnel_tax_profiles WHERE branch_id = 0` = `0`.
| **F-34** (Status Nonaktif Modul Inventori `inv_enabled='0'`) | `settings.inv_enabled = '0'` (`inventory_enabled` tidak ada). `module_registry.M-146` berstatus `is_active = 1` (sesuai kontrak `K-08`). `inv_movements` berisi **20 baris** historis `POSTED` (`10 IN` + `10 OUT`, tgl `2026-09-14`..`2026-10-08`, semua `LOCRMB-XXX003` / `PRYRMB-GLC001`, pasangan ghost movement proyek). `inv_stock_balances` berisi **9 baris** yang seluruhnya bersaldo **`stok_qty = 0.0, stok_booking = 0.0`**. `inv_valuation_balances` = **`0` baris**. `inv_locations` = 3 baris aktif. | **Opsi A (Direkomendasikan — Biarkan sebagai Histori):** JANGAN hapus atau void 20 baris `inv_movements` historis maupun `inv_stock_balances` bersaldo 0, dan **biarkan** `M-146.is_active = 1` sesuai kontrak `K-08` (`Sidebar.jsx` & `require_inventory_enabled` sudah membaca `settings.inv_enabled = '0'`). | **Aman saat UAT:** Seluruh saldo stok fisik & valuasi bernilai `0`, sementara 20 baris `inv_movements` merupakan jejak audit historis ghost movement pembelian proyek lama (aman untuk `GET` baca historis sesuai `K-08`, dan seluruh endpoint tulis gudang sudah terkunci `HTTP 403`). | Tidak diperlukan tindakan mutasi data apa pun; pertahankan `inv_enabled='0'` dan `M-146.is_active=1`.
