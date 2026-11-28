# LAPORAN AUDIT TAHAP A & B (STRICT READ-ONLY) — TIKET T-07
## Penghapusan `DELETE FROM` Fisik pada Protokol Void (Jejak Audit Non-Destructive Tanpa Ubah DDL)

- **Tanggal Audit:** 2026-11-19
- **Mode:** `STRICT READ-ONLY` (0 baris kode aplikasi diubah, 0 perubahan DDL `migrations/runner.py`, 0 penulisan ke DB Production)
- **Lingkup:**
  1. `tax_ledger_entries` (termasuk perbandingan dengan `tax_settlement_header` / `tax_settlement_lines`)
  2. `payment_in_header` / `payment_in_lines` (termasuk perbandingan dengan `payment_out_header` / `payment_out_lines`)
  3. `petty_cash` / `petty_cash_lines`
  4. Audit menyeluruh seluruh titik `DELETE FROM` backend & seluruh konsumen (`SELECT` / `SUM` / `JOIN` / laporan / cetak / validasi ulang / Frontend)

---

## BAGIAN I — TAHAP A: INVESTIGASI & BUKTI VERBATIM

### 1. Ekstraksi DDL Fisik (`migrations/runner.py`) & Status DB Production (`dbx\coffee - REMBRANDT.db`)

#### 1.1 DDL `petty_cash` & `petty_cash_lines` (`migrations/runner.py:1246-1302`)
```sql
    CREATE TABLE IF NOT EXISTS petty_cash (
        index_id             TEXT PRIMARY KEY NOT NULL,
        tanggal              TEXT NOT NULL,
        tipe                 TEXT NOT NULL CHECK(tipe IN('KELUAR','PERTANGGUNGJAWABAN','KONVERSI_KASBON')),
        employee_kode        TEXT DEFAULT NULL REFERENCES employees(kode) ON DELETE RESTRICT,
        worker_kode          TEXT DEFAULT NULL REFERENCES workers(kode)   ON DELETE RESTRICT,
        pemegang_inisial     TEXT DEFAULT '',
        nominal              INTEGER NOT NULL,
        keterangan           TEXT DEFAULT '',
        cost_center          TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        status               TEXT DEFAULT 'PENDING'
                             CHECK(status IN ('PENDING','OUTSTANDING','PARTIAL','LUNAS','VOID','KONVERSI')),
        ref_bank_index       TEXT DEFAULT NULL,
        ref_kasbon_kode      TEXT DEFAULT NULL REFERENCES kasbon(kode) ON DELETE RESTRICT,
        created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by           TEXT DEFAULT 'system',
        posted_at            TEXT DEFAULT '',
        posted_by            TEXT DEFAULT '',
        is_void              INTEGER DEFAULT 0,
        is_synced            INTEGER NOT NULL DEFAULT 0,
        synced_at            TEXT DEFAULT NULL,
        updated_at           TEXT DEFAULT NULL,
        updated_by           TEXT DEFAULT NULL,
        version              INTEGER NOT NULL DEFAULT 1,
        is_active            INTEGER DEFAULT 1,
        anchor_1             TEXT DEFAULT NULL,
        anchor_2             TEXT DEFAULT NULL,
        branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        bank_account_kode    TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode     TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        link_01              TEXT DEFAULT NULL,
        link_02              TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT '',
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT
    );

    CREATE TABLE IF NOT EXISTS petty_cash_lines (
        petty_cash_index_id TEXT NOT NULL REFERENCES petty_cash(index_id)    ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        tanggal_nota  TEXT NOT NULL,
        no_nota       TEXT DEFAULT '',
        keterangan    TEXT NOT NULL,
        nominal       INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode)            ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE RESTRICT,
        rab_ref_meta  TEXT DEFAULT '',
        created_by    TEXT DEFAULT 'system',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (petty_cash_index_id, id)
    );
```
- **Catatan DDL:** `petty_cash_lines` **tidak memiliki** kolom `status`/`is_void`; kolom pembeda yang tersedia adalah `link_02` (berisi `ptjwb_id` atau `'REFUND'`), `no_nota` (berisi nomor nota atau `'REV-...'` pada pola `void_payment_out` `KAS_KECIL`), dan `nominal` (bertanda `INTEGER` tanpa `CHECK (nominal > 0)`).

#### 1.2 DDL `tax_ledger_entries` (`migrations/runner.py:1364-1379`) & `tax_settlement_*` (`L2666-2710`)
```sql
    CREATE TABLE IF NOT EXISTS tax_ledger_entries (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        no_dokumen          TEXT NOT NULL,
        modul_sumber        TEXT DEFAULT '',
        partner_kode        TEXT DEFAULT '',
        npwp_saat_transaksi TEXT DEFAULT '',
        dpp_sen             INTEGER NOT NULL DEFAULT 0,
        tarif_bps           INTEGER NOT NULL DEFAULT 0,
        tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
        tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    );
```
- **Indeks pada `tax_ledger_entries`:** Tidak ada `UNIQUE INDEX` maupun `INDEX` tambahan pada `migrations/runner.py` maupun `sqlite_master` di DB Production. (Artinya penghapusan `DELETE FROM` **bukan** disebabkan oleh benturan `UNIQUE` index).
- **Catatan DDL:** `tax_ledger_entries` **tidak memiliki** kolom `status`, `is_void`, `void_by`, `void_at`, maupun `CHECK (tax_nominal_sen >= 0)`. Hanya `id`, `no_dokumen`, `modul_sumber`, `dpp_sen`, `tax_nominal_sen`, `link_01`, `link_02`, `branch_id`, `created_at`, `created_by`.
- **Tabel Induk Pajak Payroll (`tax_settlement_header` / `tax_settlement_lines`, `L2666-2710`):** Tidak terkait langsung dengan `tax_ledger_entries`; `void_settlement` (`core/tax_settlement_service.py:809-851`) sudah **100% non-destructive** (`UPDATE tax_settlement_header SET status = 'Void'`).

#### 1.3 DDL `payment_out_header` / `payment_out_lines` (`migrations/runner.py:1689-1729`) vs `payment_in_header` / `payment_in_lines` (`L1779-1815`)
```sql
    CREATE TABLE IF NOT EXISTS payment_out_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
        status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
                           CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        anchor_1 TEXT DEFAULT NULL,
        anchor_2 TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS payment_out_lines (
        header_kode          TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
        id                   INTEGER NOT NULL,
        purchase_invoice_kode TEXT DEFAULT NULL REFERENCES purchase_invoices(kode),
        kasbon_kode          TEXT DEFAULT NULL REFERENCES kasbon(kode),
        nominal_alokasi      INTEGER NOT NULL DEFAULT 0,
        keterangan           TEXT DEFAULT '',
        branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );

    CREATE TABLE IF NOT EXISTS payment_in_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        customer_kode      TEXT DEFAULT NULL REFERENCES customers(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode),
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
        anchor_1 TEXT DEFAULT NULL,
        anchor_2 TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS payment_in_lines (
        header_kode        TEXT NOT NULL REFERENCES payment_in_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        sales_invoice_kode TEXT DEFAULT NULL REFERENCES sales_invoices(kode),
        link_01            TEXT DEFAULT NULL,
        nominal_alokasi    INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        branch_id          INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    );
```
- **Perbandingan Pola Void `payment_out_*` vs `payment_in_*`:**
  - `routes/purchase_api.py:1550-1722` (`void_payment_out`) membiarkan `payment_out_lines` **100% utuh**, hanya mengubah `payment_out_header.status = 'VOID'` (`L1652`). Bahkan saat metode pembayaran adalah `'KAS_KECIL'` (`L1655-1713`), pembatalan memelihara *append-only subledger* pada `petty_cash_lines` dengan menyisipkan baris kontra negatif (`-int(original['nominal'])`, `no_nota = f"REV-{pay_kode}"`).
  - `routes/sales_api.py:1430-1494` (`void_payment_in`) dan `routes/customer_dp_api.py:1153-1233` (`_void_dp_core`) sebenarnya juga **sudah mempertahankan** `payment_in_lines` dan hanya men-`UPDATE payment_in_header SET status='VOID'`. Titik `DELETE FROM payment_in_lines` pada transaksi `POSTED` justru terjadi di **`routes/contractor_billing_api.py:2080-2092`** (`void_contractor_billing`) saat membatalkan kwitansi termin yang memotong DP.

#### 1.4 Hasil Query `SELECT` Read-Only ke DB Production (`dbx\coffee - REMBRANDT.db`, DBV-87)
| Tabel | Agregasi / Nilai Unik | Jumlah Baris |
|---|---|---|
| `tax_ledger_entries` | Total baris | `0` |
| `tax_settlement_header` | Total baris | `0` |
| `payment_in_header` | `status = 'POSTED'`, `anchor_1 = 'DP'` | `1` |
| `payment_in_lines` | `header_status = 'POSTED'`, `anchor_1 = 'DP'` | `1` |
| `payment_out_header` | `status = 'POSTED'` / `status = 'VOID'` | `37` / `2` |
| `payment_out_lines` | `header_status = 'POSTED'` | `3` |
| `petty_cash` | `KELUAR`: `LUNAS` (`is_void=0`), `OUTSTANDING` (`0`), `PARTIAL` (`0`), `PENDING` (`0`), `VOID` (`is_void=1`) | `3`, `14`, `1`, `2`, `6` |
| `petty_cash` | `PERTANGGUNGJAWABAN`: `LUNAS` (`is_void=0`), `VOID` (`is_void=1`) | `4`, `3` |
| `petty_cash_lines` | `header_status = 'LUNAS'` (`KELUAR`) / `'PARTIAL'` (`KELUAR`) / `'VOID'` | `4` / `4` / `0` *(3 dokumen `PERTANGGUNGJAWABAN` `VOID` sudah kehilangan rincian barisnya di DB Prod akibat `DELETE FROM`)* |

---

### 2. Inventarisasi Menyeluruh Seluruh Titik `DELETE FROM` di Backend

#### 2.1 Titik `DELETE FROM` Fisik pada Void Dokumen `POSTED` (Pelanggaran PSAK — Target Utama T-07)

##### A. `routes/direct_sales_api.py:833-934` (`void_direct_cash_sale`) — `tax_ledger_entries` (`L905-908`)
```python
900:         # 3. Clean Tax Ledger Entries (simpan snapshot ke audit_log sebelum hapus)
901:         tax_rows_removed = rows(c.execute(
902:             "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'sales' AND branch_id = ?",
903:             (kode, branch_id)
904:         ).fetchall())
905:         c.execute(
906:             "DELETE FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'sales' AND branch_id = ?",
907:             (kode, branch_id)
908:         )
```
- **Alasan kode lama:** Karena `tax_ledger_entries` tidak memiliki kolom `status`/`is_void`, penulis lama memilih menghapus baris agar tidak dihitung ganda pada ledger pajak, lalu menyalin snapshot ke `audit_log`.

##### B. `routes/purchase_api.py:1007-1133` (`void_purchase_invoice`) — `tax_ledger_entries` (`L1106-1109`)
```python
1097:         # [OVERRIDE FROZEN FUNCTION: void_purchase_invoice — STEP 4 WORKPLAN 2026-10-10]
1098:         # Netralisir residu subledger pajak saat invoice di-void (Anti-Sunken Flaw #28)
1099:         # Ambil data subledger sebelum dihapus untuk kepentingan audit trail
1100:         old_tax_entries = rows(c.execute(
1101:             "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber IN ('purchase', 'purchase_invoice', 'purchase_invoice_wht')",
1102:             (inv_kode,)
1103:         ).fetchall())
1104: 
1105:         # Hapus secara presisi hanya milik modul pembelian
1106:         c.execute(
1107:             "DELETE FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber IN ('purchase', 'purchase_invoice', 'purchase_invoice_wht')",
1108:             (inv_kode,)
1109:         )
```
- **Alasan kode lama:** Komentar eksplisit menyebut `Netralisir residu subledger pajak saat invoice di-void (Anti-Sunken Flaw #28)`. Catatan tambahan: query ini juga tidak memfilter `branch_id`.

##### C. `routes/sales_api.py:974-1074` (`void_invoice`) — `tax_ledger_entries` (`L1058-1065`)
```python
1050:         # [OVERRIDE FROZEN FUNCTION: void_invoice — COUNTER-AUDIT C-01]
1051:         # Netralisir residu subledger pajak (Anti-Sunken Flaw #28). Pola identik
1052:         # purchase_api.void_purchase_invoice (baris 987-989). Batasi modul & cabang
1053:         # agar tidak menyentuh dokumen modul lain yang kebetulan senomor.
1054:         tax_rows_removed = rows(c.execute(
1055:             "SELECT * FROM tax_ledger_entries WHERE (no_dokumen=? AND modul_sumber='sales' AND branch_id=?) OR (link_01=? AND modul_sumber='customer_dp_apply')",
1056:             (inv_kode, current_branch, inv_kode)
1057:         ).fetchall())
1058:         c.execute(
1059:             "DELETE FROM tax_ledger_entries WHERE no_dokumen=? AND modul_sumber='sales' AND branch_id=?",
1060:             (inv_kode, current_branch)
1061:         )
1062:         c.execute(
1063:             "DELETE FROM tax_ledger_entries WHERE link_01=? AND modul_sumber='customer_dp_apply'",
1064:             (inv_kode,)
1065:         )
```
- **Alasan kode lama:** Meniru `void_purchase_invoice` untuk menetralisir baris pajak faktur dan baris offset `customer_dp_apply`.

##### D. `routes/sales_api.py:1430-1494` (`void_payment_in`) — `tax_ledger_entries` (`L1486-1490`)
```python
1486:         # Netralisir residu subledger bukti potong saat payment di-void (Anti-Sunken Flaw #28)
1487:         c.execute(
1488:             "DELETE FROM tax_ledger_entries WHERE modul_sumber = 'sales_payment_wht' AND link_01 = ?",
1489:             (pay_kode,),
1490:         )
```
- **Alasan kode lama:** Menghilangkan baris PPh potongan saat pelunasan piutang di-void (bahkan tanpa menyimpan snapshot ke `audit_log`), padahal satu-satunya pembaca laporan (`gl_engine/reports.py:1134-1137`) sudah mem-`JOIN payment_in_header ph ON ph.kode=tle.link_01` dengan `ph.status = 'POSTED'`.

##### E. `routes/contractor_billing_api.py:1660-2170` (`void_contractor_billing`) — `payment_in_lines` (`L2062-2097`)
```python
2061:         # 8. Pemulihan Subledger Uang Muka (DP) Klien (Amortisasi Penerbitan)
2062:         affected_dp_rows = rows(c.execute(
2063:             """SELECT DISTINCT pl.header_kode
2064:                FROM payment_in_lines pl
2065:                JOIN payment_in_header ph ON pl.header_kode = ph.kode
2066:                WHERE (pl.link_01 = ? OR pl.sales_invoice_kode = ?)
2067:                  AND ph.anchor_1 = 'DP'
2068:                  AND (
2069:                      COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2070:                      OR (COALESCE(ph.anchor_1, '') = 'DP'
2071:                          AND COALESCE(pl.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')
2072:                  )""",
2073:             (kode, kode),
2074:         ).fetchall())
2075: 
2076:         affected_headers = [r["header_kode"] for r in affected_dp_rows]
2077: 
2078:         if affected_headers:
2079:             c.execute(
2080:                 """DELETE FROM payment_in_lines 
2081:                    WHERE (link_01 = ? OR sales_invoice_kode = ?)
2082:                      AND EXISTS (
2083:                          SELECT 1 FROM payment_in_header ph
2084:                          WHERE ph.kode = payment_in_lines.header_kode
2085:                            AND ph.anchor_1 = 'DP'
2086:                            AND (
2087:                                COALESCE(payment_in_lines.link_02, '') = 'KWITANSI_DP_AMORTIZATION'
2088:                                OR COALESCE(payment_in_lines.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%'
2089:                            )
2090:                      )""",
2091:                 (kode, kode),
2092:             )
2093:             for dp_hdr_kode in affected_headers:
2094:                 c.execute(
2095:                     "UPDATE payment_in_header SET anchor_2 = 'OPEN' WHERE kode = ?",
2096:                     (dp_hdr_kode,),
2097:                 )
```
- **Alasan kode lama:** Sebelas query agregasi sisa DP (`customer_dp_api.py`, `contractor_billing_api.py`, `customer_dp_print_api.py`) menjumlahkan seluruh `payment_in_lines` milik `header_kode = dp_kode` tanpa mengecek status `kwitansi` pada `link_01`, sehingga pengembang lama menghapus baris `KWITANSI_DP_AMORTIZATION` secara fisik agar saldo DP pulih.
- **Kontras di file yang sama:** Untuk `tax_ledger_entries`, `contractor_billing_api.py:1840-1858, 2100-2114, 2127-2145` dan `customer_dp_api.py:1130-1150` **tidak** memakai `DELETE FROM`, melainkan *append-only reversal* via `record_tax_ledger_entry(..., allow_offset=True)`.

##### F. `routes/petty_cash_api.py:1672-1779` (`cascade_void_petty_cash`) — `petty_cash_lines` (`L1699-1728`)
```python
1687:     if pc['tipe'] == 'PERTANGGUNGJAWABAN':
1688:         # 1. Void GL Journal pertanggungjawaban
1689:         linked_journals = c.execute(
1690:             "SELECT kode FROM journal_header "
1691:             "WHERE (kode = ? OR (source_type = 'petty_cash' AND source_kode = ?)) "
1692:             "AND is_void = 0 AND branch_id = ?",
1693:             (pc['index_id'], pc['index_id'], branch_id)
1694:         ).fetchall()
1695:         for j in linked_journals:
1696:             void_journal(c, j['kode'], reason=reason, void_by=actor)
1697: 
1698:         # 2. Cari dana induk yang dialokasikan nota pertanggungjawaban ini
1699:         parent_docs = c.execute(
1700:             "SELECT DISTINCT petty_cash_index_id FROM petty_cash_lines WHERE link_02 = ?",
1701:             (index_id,)
1702:         ).fetchall()
1703: 
1704:         # 3. Hapus rincian nota pertanggungjawaban yang di-void
1705:         c.execute("DELETE FROM petty_cash_lines WHERE link_02 = ?", (index_id,))
1706: 
1707:         # 4. Hitung ulang status dana induk
1708:         for p in parent_docs:
1709:             pid = p['petty_cash_index_id']
1710:             parent = row(c.execute("SELECT nominal, status, is_void FROM petty_cash WHERE index_id = ? AND branch_id = ?", (pid, branch_id)).fetchone())
1711:             if parent and not parent.get('is_void'):
1712:                 used_sen = _scalar(c, "SELECT COALESCE(SUM(nominal),0) FROM petty_cash_lines WHERE petty_cash_index_id = ?", (pid,)) or 0
```
- **Alasan kode lama:** Menghapus baris `petty_cash_lines` agar `SUM(nominal)` di L1712 dan seluruh query saldo kas kecil mengembalikan sisa dana induk ke `OUTSTANDING`/`PARTIAL` tanpa mengubah query pembaca.
- **Kontras pada sistem:**
  - Cabang `KELUAR` di fungsi yang sama (`L1761`) **mempertahankan** `petty_cash_lines`.
  - `routes/purchase_api.py:1655-1713` (`void_payment_out` `KAS_KECIL`) **mempertahankan** baris asli dan menyisipkan baris kontra negatif (`REV-{pay_kode}`).
  - Menghapus baris di L1705 juga menyebabkan `preview_petty_cash_expense_slip` (`_petty_cash_expense_context` `L342-343`) **crash HTTP 409** pada dokumen `PERTANGGUNGJAWABAN` yang sudah di-void, dan memaksa `period_routes.py:546-564` membuat rekonstruksi dari `journal_lines`.

#### 2.2 Klasifikasi `DELETE FROM` Lain di Backend (Bukan Void `POSTED` — Terpisah agar Tidak Salah Sasaran)
| File & Baris | Tabel & Kondisi | Klasifikasi & Keterangan |
|---|---|---|
| `routes/customer_dp_api.py:1653-1655` | `payment_in_lines`, `payment_in_header` | **Sah (`DRAFT` only):** Hanya berjalan bila `dp_hdr["status"] == "DRAFT" and not dp_hdr.get("journal_kode")`. |
| `routes/petty_cash_api.py:1306` | `petty_cash_lines` | **Sah (`DRAFT` only):** Memperbarui baris draf kerja `DRF-PTJWB-...` (`status='PENDING'`, `is_void=0`). |
| `routes/petty_cash_api.py:1362-1363` | `petty_cash_lines`, `petty_cash` | **Sah (`DRAFT` promotion):** Menghapus catatan draf sementara `DRF-PTJWB-...` (`status='PENDING'`) saat dipromosikan menjadi `PTJWB-...` resmi. |
| `routes/petty_cash_api.py:1958-1959` | `petty_cash_lines`, `petty_cash` | **Sah (`DRAFT` only):** `delete_settlement_draft` hanya menghapus `PERTANGGUNGJAWABAN` berstatus `'PENDING'` (belum pernah diposting ke GL). *(Catatan kecil: sebaiknya tambah guard `is_void = 0` & `write_audit`).* |
| `routes/contractor_billing_api.py:2221` | `kwitansi` | **Sah (`DRAFT` only):** `delete_contractor_billing_draft` memblokir jika ada `journal_kode` atau `status != 'DRAFT'`. |
| `routes/purchase_order_api.py:217, 250-251` | `purchase_order_lines`, `purchase_orders` | **Sah (`DRAFT` only):** Edit/hapus PO `DRAFT` (sedangkan `void_purchase_order` `L279-294` non-destructive `UPDATE status='VOID'`). |
| `routes/inventory_api.py:1612` | `inv_stocktake_lines` | **Sah (`DRAFT` only):** Edit baris stocktake `DRAFT`. |
| `payroll/services/gaji_mingguan_service.py:246, 250, 331-332`, `gaji_service.py:834`, `upah_service.py:770` | `*_lines`, `gaji_mingguan_header` | **Sah (`Draft` only):** Edit/hapus `Draft` payroll (untuk `Posted`, memanggil `void_header` non-destructive). |
| `banking/repositories/statement_repo.py:115` | `bank_statement_lines` | **Dead/Unposted helper:** `void_statement_lines` tidak memiliki pemanggil aktif; komentar menyebut un-posted working lines. |
| `core/settings_hygiene.py:459`, `routes/settings_api.py:548`, `routes/admin_routes.py:1477-1478, 1636, 1747`, `routes/auth_api.py:309`, `rab/repositories.py:160-347` | Master/Settings/Sessions/RAB Template | Bukan dokumen transaksi akuntansi (`settings`, `sessions`, master `users`/`module_registry`, struktur `rab_*`). |

---

### 3. Audit Menyeluruh Seluruh Konsumen (`SELECT` / `SUM` / `JOIN` / Laporan / Validasi)

#### 3.1 Konsumen `tax_ledger_entries`
1. **Satu-satunya pembaca laporan eksternal:** `gl_engine/reports.py:1134-1137` (`commercial_tax_summary`, dipanggil oleh `reports_api.py`):
   ```python
   1134:             "FROM tax_ledger_entries tle "
   1135:             "JOIN payment_in_header ph ON ph.kode=tle.link_01 "
   1136:             "LEFT JOIN customers cu ON cu.kode=tle.partner_kode "
   1137:             f"WHERE tle.modul_sumber='sales_payment_wht' AND {payment_filter.sql} AND tle.branch_id=? AND tle.tax_nominal_sen<>0 "
   ```
   Dengan `payment_filter = build_report_filter("payment_in_header", ..., alias="ph")` (`gl_engine/policy.py:66-67`: `status = 'POSTED'`).
   - **Hasil Evaluasi:** **AMAN** terhadap penyimpanan baris asli `sales_payment_wht` saat `payment_in_header` di-void, maupun jika ditambahkan baris pembalik bermodul `sales_payment_wht_void`!
2. **Pembaca internal untuk proses reversal (`no_dokumen NOT LIKE 'REV-%'`):**
   - `routes/contractor_billing_api.py:1841, 1927, 2128`
   - `routes/customer_dp_api.py:1132`
   - **Hasil Evaluasi:** Sudah memfilter `(no_dokumen NOT LIKE 'REV-%')` agar tidak membalik baris pembalik secara rekursif.
3. **Laporan Pajak `GET /api/reports/rekap-pajak` (`routes/reports_api.py:120-250`):**
   - Membaca dari `journal_header` + `journal_lines` (`tax_gl_recap`, `compute_canonical_turnover_and_tax_base`) — **tidak** membaca `tax_ledger_entries`.
4. **Setoran Pajak Payroll (`routes/tax_api.py` & `core/tax_settlement_service.py`):**
   - Membaca `payroll_bpjs_results`, `tax_settlement_header`, `tax_settlement_lines` — **tidak** membaca `tax_ledger_entries`.

#### 3.2 Konsumen `payment_in_lines`
1. **Sudah Aman Memfilter Header Non-Void (`ph.status <> 'VOID'` / `= 'POSTED'`):**
   - `core/journal_service.py:685-691` (`verify_invoice_outstanding`)
   - `routes/sales_api.py:259, 332, 342, 347, 373, 374, 462, 480, 999, 1576` (`_update_sales_invoice_status`, `get_invoices`, `get_invoice`, `void_invoice`, `get_sales_summary`)
   - `routes/customer_dp_api.py:265, 921` (`_update_sales_invoice_status`, `_apply_dp_core`)
   - `routes/direct_sales_api.py:794` (`get_direct_cash_sale_detail`), `L654` (`list_direct_cash_sales` — *catatan minor: `LEFT JOIN payment_in_lines pl` sebelum `LEFT JOIN payment_in_header ph ON ... AND ph.status <> 'VOID'` dapat menggandakan baris jika suatu saat 1 invoice punya >1 payment VOID+POSTED*)
   - `routes/contractor_billing_api.py:746, 1706, 2209, 2254` (`termin_payments`, `void_contractor_billing`, `delete_contractor_billing_draft`, `list_contractor_billings`)
   - `routes/period_routes.py:451` (AR reconciliation cutoff)
   - `routes/reports_api.py:832, 913` (DP report)
   - `routes/report_pdf_api.py:2700-2725` (menolak print jika `ph.status != 'POSTED'`)
   - `routes/project_cash_absorption_api.py:149, 366, 567, 666` (sudah memfilter `ph.status`, `si.status`, dan `kw.status`)
2. **BELUM AMAN jika `DELETE FROM payment_in_lines` di `contractor_billing_api.py:2080` dihapus (11 titik konsumen DP):**
   Semua query berikut menjumlahkan/membaca baris alokasi DP pada `payment_in_lines` **tanpa** mengecek apakah `kwitansi` pada `pl.link_01` (untuk `KWITANSI_DP_AMORTIZATION`) berstatus `VOID`:
   - `routes/contractor_billing_api.py:274-288` (`_get_project_active_dp_sen`):
     ```sql
     SELECT SUM(pl.nominal_alokasi) FROM payment_in_lines pl
     WHERE pl.header_kode = ph.kode AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')
     ```
   - `routes/contractor_billing_api.py:347-352` (`_resolve_dp_header_base_info`)
   - `routes/contractor_billing_api.py:385-391` (`_plan_dp_amortization_splits`)
   - `routes/contractor_billing_api.py:695-700` (`get_project_billing_context`)
   - `routes/customer_dp_api.py:240-244` (`_get_dp_sisa`)
   - `routes/customer_dp_api.py:967-971` (`_apply_dp_core`)
   - `routes/customer_dp_api.py:1176-1180` (`_void_dp_core` — akan menolak void DP dengan HTTP 409 `NEEDS_RESOLUTION` meskipun kwitansinya sudah di-void!)
   - `routes/customer_dp_api.py:1269-1273` (`_resolve_dp_core`)
   - `routes/customer_dp_api.py:1303-1307` (`_resolve_dp_core`)
   - `routes/customer_dp_api.py:1582-1597` (`get_down_payment` — modal detail DP)
   - `routes/customer_dp_print_api.py:70-79` (`_dp_receipt_context` — cetak kwitansi DP)

#### 3.3 Konsumen `petty_cash_lines`
1. **Sudah aman terhadap header `PERTANGGUNGJAWABAN` void:**
   - `routes/period_routes.py:521-544` (`pk_terpakai_lines_row`) — sudah men-`LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pcl.link_02` dan mengecualikan `pc_ptj.status = 'VOID'` sesuai *cut-off* periode! *(Perhatian: `period_routes.py:546-564` justru akan rusak menjadi minus ganda apabila disisipkan baris negatif `REV-` di `petty_cash_lines` tanpa memperbarui `period_routes.py`!)*
   - `routes/petty_cash_api.py:330-346` (`_petty_cash_expense_context`) — membaca `WHERE pl.link_02=?` untuk satu dokumen pertanggungjawaban spesifik; dengan mempertahankan barisnya, cetak/preview slip pertanggungjawaban `VOID` kembali berfungsi normal (tidak crash HTTP 409).
2. **BELUM AMAN jika `DELETE FROM petty_cash_lines` di `petty_cash_api.py:1705` dihapus (12 titik konsumen):**
   Seluruh query berikut hanya memfilter header induk `KELUAR` (`pc.is_void = 0`) atau langsung `WHERE petty_cash_index_id=?` **tanpa** mengecek status dokumen `PERTANGGUNGJAWABAN` (`link_02`) di tabel `petty_cash`:
   - `routes/petty_cash_api.py:481-486` (`get_petty_cash_summary` — `total_terpakai`)
   - `routes/petty_cash_api.py:513-518` (`get_petty_cash_summary` — `all_time_terpakai`)
   - `routes/petty_cash_api.py:595-602` (`get_entity_ledger` — daftar mutasi pemegang dana)
   - `routes/petty_cash_api.py:694-697` (`export_entity_ledger` — ekspor CSV)
   - `routes/petty_cash_api.py:758` (`get_petty_cash` — `total_terpakai` per kartu kas kecil)
   - `routes/petty_cash_api.py:1291` (`pertanggungjawaban` — hitung `global_sisa` Auto-Drain)
   - `routes/petty_cash_api.py:1510` (`konversi` — hitung `sisa_sen` konversi kasbon)
   - `routes/petty_cash_api.py:1599` (`refund_global` — hitung `global_sisa`)
   - `routes/petty_cash_api.py:1712` (`cascade_void_petty_cash` — hitung ulang status induk `OUTSTANDING`/`PARTIAL`/`LUNAS`)
   - `routes/purchase_api.py:1366` (`_create_payment_out_core` metode `KAS_KECIL` — hitung `global_sisa`)
   - `routes/purchase_api.py:1698` (`void_payment_out` metode `KAS_KECIL` — hitung ulang status induk)
   - `routes/project_profitability_api.py:190-199` (`get_project_profitability` — `petty_cash_expenses`, hanya filter `pc.is_void = 0 AND pc.status <> 'VOID'`, tidak filter `pc_ptj`)
   - `routes/coa_api.py:476-480` (pengecekan pemakaian COA sebelum hapus akun: hanya filter `pc.is_void = 0`)
   - **Bug `COUNT(*)` (`L982` & `L1801`):** `routes/petty_cash_api.py:982` (`update_petty_cash`) dan `L1801` (`del_petty_cash`) menggunakan `SELECT COUNT(*) FROM petty_cash_lines WHERE petty_cash_index_id=?` tanpa memfilter status aktif. Jika `PERTANGGUNGJAWABAN` (atau pembayaran `KAS_KECIL`) di-void sehingga induk kembali `OUTSTANDING`, `COUNT(*) > 0` tetap memblokir edit/void dokumen induk `OUTSTANDING`!

---

### 4. Cek Dampak Frontend
1. **`SalesPaymentsPage.jsx` (`L276-312`):** Hanya membaca `getSalesPayments` (level header `payment_in_header`), sudah merender status `'Dibatalkan'` untuk `VOID` dan menyembunyikan tombol `Batal`. Aman.
2. **`KasKecilPage.jsx` (`L148, L990-1070, L1577-1631`):** Daftar transaksi membaca header `petty_cash` (sudah menangani `is_void` / `VOID` dan memiliki filter `hideVoid`), sedangkan rincian mutasi pemegang membaca `getEntityLedger` (`petty_cash_api.py:595`). Selama backend `get_entity_ledger` & `get_petty_cash_summary` menyaring baris dari `PERTANGGUNGJAWABAN` yang `VOID` (atau menyajikan pasangan reversal dengan bersih), UI aman.
3. **`RekapPajakPage.jsx`:** Membaca `/api/reports/rekap-pajak` (berbasis GL) dan `/api/tax/settlements*` (`tax_settlement_header`). Tidak membaca `tax_ledger_entries`. Aman.
4. **`CustomerDownPaymentsPage.jsx` (`L735-745`):** Modal detail DP merender `detail.allocations` dari `GET /sales/down-payments/{dp_kode}`. Kolom tabel hanya menampilkan `sales_invoice_kode`, `inv_tanggal`, `alloc_tanggal`, `nominal_alokasi` (tanpa kolom `status` maupun `link_01`). Jika `get_down_payment` (`customer_dp_api.py:1587`) tidak mengecualikan amortisasi dari `kwitansi` `VOID`, UI akan menampilkan baris alokasi kosong (`sales_invoice_kode: null`) yang tampak seolah-olah masih aktif!
5. **`LabaRugiPage.jsx` (`L755-780`):** Merender `projectData.transactions?.petty_cash_expenses` dari `project_profitability_api.py:190-199`. Jika query backend tidak memfilter `pc_ptj.is_void = 0`, nota kas kecil yang sudah di-void akan tetap tampil di Laba Rugi Proyek!

---

## BAGIAN II — TAHAP B: ANALISIS TEMUAN, USULAN PERBAIKAN, & MATRIKS KEPUTUSAN

### 1. Ringkasan Temuan Baru (`F-45` s.d. `F-47`)
| ID | File & Baris | Masalah Inti | Pembedaan Void `POSTED` vs `DRAFT` |
|---|---|---|---|
| **F-45** | `direct_sales_api.py:905-908`<br>`purchase_api.py:1106-1109`<br>`sales_api.py:1058-1065, 1487-1490` | 4 titik `DELETE FROM tax_ledger_entries` saat void dokumen `POSTED` (`void_direct_cash_sale`, `void_purchase_invoice`, `void_invoice`, `void_payment_in`), menghapus jejak audit subledger pajak. | Semua 4 titik adalah void dokumen `POSTED`. |
| **F-46** | `contractor_billing_api.py:2080-2092`<br>+ 11 query konsumen DP di `contractor_billing_api.py`, `customer_dp_api.py`, `customer_dp_print_api.py` | `DELETE FROM payment_in_lines` saat void `kwitansi` `POSTED`, serta 11 konsumen alokasi DP belum memfilter `kw.status <> 'VOID'`. | Void `kwitansi` `POSTED` (`L2080`) adalah pelanggaran; sedangkan `customer_dp_api.py:1654-1655` hanya hapus `DRAFT` DP tanpa jurnal (`status == 'DRAFT'`). |
| **F-47** | `petty_cash_api.py:1705, 982, 1801`<br>+ 11 query pembaca di `petty_cash_api.py`, `purchase_api.py`, `project_profitability_api.py`, `coa_api.py` | `DELETE FROM petty_cash_lines` saat void `PERTANGGUNGJAWABAN` `POSTED` (`cascade_void_petty_cash`), crash `HTTP 409` saat cetak slip `VOID`, bug `COUNT(*)` pada edit/void `OUTSTANDING`, serta konsumen saldo/laporan belum memfilter status `pc_ptj`. | Void `PERTANGGUNGJAWABAN` `POSTED` (`L1705`) adalah pelanggaran; sedangkan `L1306, L1362-1363, L1958-1959` hanya mengelola draf kerja `PENDING` (`DRF-PTJWB-...`) tanpa jurnal GL. |

---

### 2. Desain Solusi Non-Destructive (Zero DDL Change, Portabel SQLite + PostgreSQL)

#### 2.1 Domain `tax_ledger_entries` (`F-45`)
Pola kanonik sistem sudah eksis di `customer_dp_api.py:1130-1150` dan `contractor_billing_api.py:1840-1858, 2127-2145`, yaitu **Append-Only Offset/Reversal** melalui `record_tax_ledger_entry(c, ..., allow_offset=True)` (memanfaatkan kolom eksisting `no_dokumen`, `modul_sumber`, `dpp_sen`, `tax_nominal_sen`, `link_01`, `link_02`).

- **`[KODE SAAT INI]`** (`routes/direct_sales_api.py:900-908`, `purchase_api.py:1100-1119`, `sales_api.py:1054-1065, 1487-1490`):
  Menjalankan `DELETE FROM tax_ledger_entries WHERE ...`.
- **`[USULAN KODE PERBAIKAN]`** *(menggunakan helper bersama di `core/tax_helper.py` agar seragam dan tanpa duplikasi)*:
  1. Pada `core/tax_helper.py`, tambahkan helper `reverse_tax_ledger_entries(c, *, where_sql: str, params: tuple, reversal_ref: str, branch_id: int)` yang:
     - Memilih baris aktif asal: `SELECT * FROM tax_ledger_entries WHERE ({where_sql}) AND COALESCE(no_dokumen, '') NOT LIKE 'REV-%' AND COALESCE(modul_sumber, '') NOT LIKE '%_void'`
     - Untuk setiap baris `te`, memanggil `record_tax_ledger_entry(c, { "no_dokumen": f"REV-{te['no_dokumen']}", "modul_sumber": f"{te['modul_sumber']}_void", "partner_kode": te["partner_kode"], "npwp_saat_transaksi": te["npwp_saat_transaksi"], "dpp_sen": -int(te["dpp_sen"]), "tarif_bps": int(te["tarif_bps"]), "tax_nominal_sen": -int(te["tax_nominal_sen"]), "tax_jenis_kode": te["tax_jenis_kode"], "branch_id": te["branch_id"] or branch_id, "link_01": reversal_ref or te["link_01"], "link_02": json.dumps({"reversal_of_doc": te["no_dokumen"], "original_tax_entry_id": te["id"]}) }, allow_offset=True)`.
  2. Panggil helper tersebut pada 4 titik void:
     - `direct_sales_api.py:900-908`: `no_dokumen = ? AND modul_sumber = 'sales' AND branch_id = ?`
     - `purchase_api.py:1100-1119`: `no_dokumen = ? AND modul_sumber IN ('purchase', 'purchase_invoice', 'purchase_invoice_wht') AND branch_id = ?`
     - `sales_api.py:1054-1065`: `(no_dokumen = ? AND modul_sumber = 'sales' AND branch_id = ?) OR (link_01 = ? AND modul_sumber = 'customer_dp_apply' AND branch_id = ?)`
     - `sales_api.py:1487-1490`: `modul_sumber = 'sales_payment_wht' AND link_01 = ? AND branch_id = ?`
  3. **Verifikasi Anti-Double-Counting:** `gl_engine/reports.py:1134-1137` memfilter `tle.modul_sumber = 'sales_payment_wht'` DAN `ph.status = 'POSTED'`, sehingga baris asli (`sales_payment_wht`) maupun baris pembalik (`sales_payment_wht_void`) otomatis terisolasi sempurna.

#### 2.2 Domain `payment_in_lines` (`F-46`)
- **`[KODE SAAT INI]`** (`routes/contractor_billing_api.py:2079-2097`):
  Menghapus fisik baris `KWITANSI_DP_AMORTIZATION` dengan `DELETE FROM payment_in_lines ...`.
- **`[USULAN KODE PERBAIKAN]`**:
  1. **Pada `contractor_billing_api.py:2078-2097`:** Hapus blok `DELETE FROM payment_in_lines`. Pertahankan baris amortisasi asli sebagai jejak audit pada `payment_in_lines` (`link_01` merujuk ke `kwitansi.kode` yang kini berstatus `'VOID'`). Hanya perbarui `payment_in_header.anchor_2 = 'OPEN'` untuk `affected_headers` (jika belum `'RESOLVED'` dan `status <> 'VOID'`).
  2. **Penyelarasan 11 Query Konsumen DP (Anti-Double-Counting & Anti-Deadlock Void DP):**
     Tambahkan filter `LEFT JOIN kwitansi kw_chk ON kw_chk.kode = pl.link_01` (dan `LEFT JOIN sales_invoices si_chk ON si_chk.kode = pl.sales_invoice_kode`) dengan predikat standar:
     ```sql
     AND (
         (pl.sales_invoice_kode IS NOT NULL AND COALESCE(UPPER(si_chk.status), '') <> 'VOID')
         OR (COALESCE(pl.link_02, '') = 'KWITANSI_DP_AMORTIZATION' AND COALESCE(UPPER(kw_chk.status), '') <> 'VOID')
     )
     ```
     pada seluruh 11 titik:
     - `contractor_billing_api.py:277, 348, 387, 697`
     - `customer_dp_api.py:241, 968, 1177, 1270, 1304, 1587`
     - `customer_dp_print_api.py:74`
     *(Kompatibel penuh dengan `project_cash_absorption_api.py` yang sudah memakai `kw.status` untuk cut-off historis dan `ROUND_HALF_UP` di `_resolve_dp_header_base_info`).*

#### 2.3 Domain `petty_cash_lines` (`F-47`)
Terdapat **dua pilihan arsitektur non-destructive** (tanpa ubah DDL) yang perlu diputuskan User di `K-T07-2`:

- **Opsi A (Direkomendasikan — Join-Filter Status Header `pc_ptj` + Selaras `period_routes.py`):**
  - **`[KODE SAAT INI]`** (`routes/petty_cash_api.py:1705`): `c.execute("DELETE FROM petty_cash_lines WHERE link_02 = ?", (index_id,))`
  - **`[USULAN KODE PERBAIKAN]`**:
    1. Hapus `DELETE FROM petty_cash_lines WHERE link_02 = ?` di `cascade_void_petty_cash` (`L1705`). Karena header `PERTANGGUNGJAWABAN` (`index_id`) di-set `is_void = 1, status = 'VOID'` (`L1726`), status void baris tersebut otomatis terbaca via `LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02`.
    2. Perbarui semua query aktif pada `petty_cash_lines` (`petty_cash_api.py:483, 515, 595, 694, 758, 1291, 1510, 1599, 1712`, `purchase_api.py:1366, 1698`, `project_profitability_api.py:193`, `coa_api.py:477`) dengan predikat:
       ```sql
       LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02
       WHERE ... AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))
       ```
    3. Perbarui `has_lines` di `petty_cash_api.py:982` (`update_petty_cash`) dan `L1801` (`del_petty_cash`) agar tidak memblokir edit/void `KELUAR` berstatus `OUTSTANDING` ketika seluruh pertanggungjawaban/pembayarannya sudah di-void (`SUM(nominal)` aktif == 0 dan tidak ada baris `PERTANGGUNGJAWABAN`/`KAS_KECIL` aktif).
    4. **Keunggulan Opsi A:** 100% selaras langsung dengan `period_routes.py:521-544` (rekonsiliasi Tutup Buku lintas periode) dan `petty_cash_api.py:334` (`_petty_cash_expense_context` cetak slip `VOID` kembali normal).

- **Opsi B (Alternatif — Append-Only Baris Negatif `REV-{ptjwb_id}` meniru `purchase_api.py:1671`):**
  - Menyisipkan baris kontra bernominal negatif dengan `link_02 = f"REV-{index_id}"` dan `no_nota = f"REV-{no_nota}"`.
  - **Risiko/Syarat Tambahan:** Wajib memodifikasi `routes/period_routes.py:521-544` (`pk_terpakai_lines_row`), `project_profitability_api.py:193`, `coa_api.py:477`, serta `petty_cash_api.py:982, 1801` karena `period_routes.py` saat ini mengecualikan `pc_ptj.status = 'VOID'` pada baris positif (`link_02 = ptjwb_id`) namun belum mengenali `REV-{ptjwb_id}` sehingga berisiko menghasilkan saldo terpakai negatif ganda saat Tutup Buku.

---

### 3. Status `[FULL FROZEN FILE]` & OS `IsReadOnly` Berkas Kandidat Tahap C
*(Pemeriksaan langsung pada berkas & `00_SYSTEMATRIBUT/frozen_list.txt`)*

| Berkas | `IsReadOnly` (OS) | Marker di File / `frozen_list.txt` | Sentuh pada Tahap C |
|---|---|---|---|
| `core\tax_helper.py` | `False` | `[FULL FROZEN FILE]` | Tambah helper `reverse_tax_ledger_entries` (Opsi 1) atau cukup di 3 router |
| `routes\direct_sales_api.py` | `False` | Non-Frozen | Hapus `DELETE` `tax_ledger_entries` (`F-45`) |
| `routes\purchase_api.py` | `False` | `[FULL FROZEN FILE]` | Hapus `DELETE` `tax_ledger_entries` (`L1107`, `F-45`) + filter `pc_ptj` (`L1366, 1698`, `F-47`) |
| `routes\sales_api.py` | `False` | `[FULL FROZEN FILE]` | Hapus `DELETE` `tax_ledger_entries` (`L1059, 1063, 1488`, `F-45`) |
| `routes\contractor_billing_api.py` | `False` | Non-Frozen | Hapus `DELETE` `payment_in_lines` (`L2080`) + filter `kw_chk.status` (`L277, 348, 387, 697`, `F-46`) |
| `routes\customer_dp_api.py` | `False` | Non-Frozen | Filter `kw_chk.status` (`L241, 968, 1177, 1270, 1304, 1587`, `F-46`) |
| `routes\customer_dp_print_api.py` | `False` | Non-Frozen | Filter `kw_chk.status` (`L74`, `F-46`) |
| `routes\petty_cash_api.py` | `False` | `[FULL FROZEN FILE]` | Hapus `DELETE` `L1705` + filter `pc_ptj` & fix `has_lines` `L982, 1801` (`F-47`) |
| `routes\project_profitability_api.py` | `False` | `[FULL FROZEN FILE]` | Filter `pc_ptj` pada `L193` (`F-47`) |
| `routes\coa_api.py` | `False` | `[FULL FROZEN FILE]` | Filter `pc_ptj` pada `L477` (`F-47`) |
| `routes\period_routes.py` | `False` | `[FULL FROZEN FILE]` | **Tidak perlu disentuh** jika memilih Opsi A (`F-47`) |

---

### 4. Matriks Keputusan Bisnis untuk Otorisasi Tahap C

| ID Keputusan | Pertanyaan / Pilihan yang Perlu Dikunci | Rekomendasi |
|---|---|---|
| **K-T07-1** | **Mekanisme non-destructive pada `tax_ledger_entries` (`F-45`):** Karena DDL tidak punya kolom `status`/`is_void`, apakah setuju menggunakan pola *append-only reversal* (`REV-{doc}`, `modul_sumber = '{modul}_void'`, nilai `-dpp_sen` & `-tax_nominal_sen`, `allow_offset=True`) agar seragam dengan `customer_dp_api.py` & `contractor_billing_api.py`? | **Ya — Append-Only Reversal** via helper terpusat di `core/tax_helper.py` (sekaligus perbaikan filter `branch_id` di `purchase_api.py:1101`). |
| **K-T07-2** | **Mekanisme non-destructive pada `petty_cash_lines` (`F-47`):** Pilih **Opsi A** (pertahankan baris asli dengan `link_02 = ptjwb_id`, status void dibaca dari header `pc_ptj.is_void=1` di semua query pembaca, **selaras langsung dengan `period_routes.py`**) atau **Opsi B** (tambah baris kontra negatif `REV-{ptjwb_id}` + ubah `period_routes.py`)? | **Opsi A (Join-Filter Header `pc_ptj`)**, sekaligus memperbaiki bug `has_lines` (`L982, L1801`) agar `KELUAR` `OUTSTANDING` pasca-void pertanggungjawaban tetap bisa diedit/di-void. |
| **K-T07-3** | **Perlakuan penghapusan draf `DRAFT`/`PENDING` (`customer_dp_api.py:1654`, `petty_cash_api.py:1306, 1362, 1958`):** Apakah tetap dipertahankan sebagai *DRAFT cleanup* (belum pernah `POSTED`/terjurnal GL), cukup dengan pengetatan guard `is_void = 0` & `write_audit` pada `delete_settlement_draft` (`L1949`)? | **Ya — Pertahankan** pemisahan tegas *DRAFT cleanup* vs *POSTED void*. |
| **K-T07-4** | **Otorisasi `[OVERRIDE FROZEN FILE]` untuk Tahap C:** Mohon otorisasi resmi atas 6 file `[FULL FROZEN FILE]` (`core/tax_helper.py`, `routes/purchase_api.py`, `routes/sales_api.py`, `routes/petty_cash_api.py`, `routes/project_profitability_api.py`, `routes/coa_api.py`) serta perbaikan minor `routes/direct_sales_api.py:654` (`list_direct_cash_sales` `LEFT JOIN payment_in_lines`). *(Jika Opsi B dipilih pada K-T07-2, tambahkan `routes/period_routes.py`)*. | Mohon konfirmasi tertulis untuk memulai Tahap C. |
