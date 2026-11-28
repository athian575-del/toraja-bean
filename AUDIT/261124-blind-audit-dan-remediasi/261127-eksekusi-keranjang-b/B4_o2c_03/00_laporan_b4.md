# LAPORAN EKSEKUSI TAHAP 3 — KERANJANG B / SIKLUS B4 (`[O2C-03]`)

> **Tanggal:** 2026-11-26 | **Versi Aktif:** `RC29-v9` / `DBV-87` ([core/version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py#L16-L20))  
> **Target:** Kelengkapan `new_value` (`status` + `void_reason`) pada `write_audit` & normalisasi whitespace `reason` di `void_direct_cash_sale`  
> **Syarat Kepatuhan:** 0 Perubahan DDL, 0 Sentuhan Berkas FROZEN, Hanya 1 Berkas Produksi Diubah

---

## 1. INDEKS BUKTI RINGKAS

| Dokumen / Berkas | Klaim yang Dibuktikan |
|---|---|
| [routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L903-L1027) | Perbaikan `void_direct_cash_sale`: normalisasi whitespace `reason` sebelum `void_msg` (`L963-L964`) dan penambahan `new_value={"status": "VOID", "void_reason": void_msg}` pada `write_audit` (`L1017-L1025`). |
| [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1115-L1116) | Referensi pola pembanding `_normalize_void_reason` (`L1115-L1116`) dan `write_audit(..., new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason})` (`L1248-L1251`). |
| [core/audit_service.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/audit_service.py#L37-L69) | Kontrak signature `write_audit(c, table, record_id, action, old_value=None, new_value=None, user='system')` dan serialisasi JSON ke `audit_log.new_value`. |
| [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L610-L621) | Skema DDL fisik `audit_log` (`L610-L621`) dan `sales_invoices` (`L1456-L1490`) — 0 perubahan DDL. |
| [tests/test_wave6b4_o2c_direct_sales_void_audit.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave6b4_o2c_direct_sales_void_audit.py) | 3 kasus uji integrasi baru untuk B4: trim whitespace, fallback alasan spasi-saja, fallback alasan `None` + guard double void (`3 passed`). |
| [01_lampiran_regresi_26_suite.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B4_o2c_03/01_lampiran_regresi_26_suite.md) | Hasil penuh `py -m pytest` pada 26 suite regresi resmi (23 Wave 1A–5D + B1 + B2 + B3) + B4 (`186 passed`, exit code `0`). |

---

## 2. PRE-TASK DECLARATION & EKSTRAKSI SKEMA DDL FISIK

- **Modules (`M-xxx`):** `M-353` ([routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py))
- **Domain:** `SAL` (Penjualan Kas / POS Langsung `SAL-05`)
- **DB Tables Terdampak (Read/Write tanpa perubahan DDL):** `sales_invoices`, `audit_log` (serta tabel terkait cascade void yang sudah ada: `inv_movements`, `journal_header`, `tax_ledger_entries`, `payment_in_header`, `payment_in_lines`)
- **Cross-Domain:** Tidak ada perubahan lintas-berkas produksi.
- **Status Frozen:** `routes/direct_sales_api.py` **tidak** tercantum di [00_SYSTEMATRIBUT/frozen_list.txt](file:///c:/Users/athia/Documents/00CEPLOK%201/00_SYSTEMATRIBUT/frozen_list.txt) dan tidak memiliki penanda `[FULL FROZEN FILE]` / `[FROZEN SECTION]`.

### Ekstraksi DDL Fisik Verbatim ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py))

```sql
-- migrations/runner.py:610-621
    CREATE TABLE IF NOT EXISTS audit_log (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        table_name  TEXT    NOT NULL,
        record_id   TEXT    NOT NULL,
        action      TEXT    NOT NULL CHECK (action IN ('INSERT', 'UPDATE', 'DELETE')),
        old_value   TEXT    DEFAULT NULL,
        new_value   TEXT    DEFAULT NULL,
        user        TEXT    NOT NULL DEFAULT 'system',
        timestamp   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    );

-- migrations/runner.py:1456-1490
    CREATE TABLE IF NOT EXISTS sales_invoices (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        customer_kode TEXT NOT NULL REFERENCES customers(kode),
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode TEXT DEFAULT 'IDR',
        kurs          TEXT NOT NULL DEFAULT '1.00',
        total_before_tax INTEGER NOT NULL DEFAULT 0,
        total_tax     INTEGER NOT NULL DEFAULT 0,
        total         INTEGER NOT NULL DEFAULT 0,
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        status        TEXT DEFAULT 'OUTSTANDING',
        location_kode TEXT DEFAULT '',
        keterangan    TEXT DEFAULT '',
        journal_kode  TEXT DEFAULT '',
        no_surat_jalan TEXT DEFAULT '',
        no_ref_eksternal TEXT DEFAULT '',
        no_faktur_pajak  TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        updated_at    TEXT DEFAULT NULL,
        updated_by    TEXT DEFAULT NULL,
        version       INTEGER NOT NULL DEFAULT 1,
        is_active     INTEGER DEFAULT 1,
        anchor_1      TEXT DEFAULT NULL,
        anchor_2      TEXT DEFAULT NULL,
        branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01       TEXT DEFAULT NULL,
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        link_02       TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );
```

---

## 3. BUKTI KODE LAMA VS BARU (VERBATIM)

### A. Verifikasi Signature & Pembanding Read-Only
- [core/audit_service.py:37-69](file:///c:/Users/athia/Documents/00CEPLOK%201/core/audit_service.py#L37-L69):
  `write_audit(c, table: str, record_id, action: str, old_value: dict = None, new_value: dict = None, user: str = 'system') -> None` menyerialisasi `new_value` via `_safe_json(new_value)` ke kolom `audit_log.new_value`. Bila `new_value` tidak diisi, kolom `audit_log.new_value` tersimpan sebagai `NULL`.
- [routes/sales_api.py:1115-1116,1248-1251](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1115-L1116):
  `_normalize_void_reason` memangkas spasi ujung dan mengonversi string spasi-saja ke `None` sebelum fallback ke pesan default, lalu `void_invoice` memanggil `write_audit(..., new_value={"status": TransactionStatus.VOID.value, "void_reason": eff_reason}, user=actor)`.
- [routes/direct_sales_api.py:42](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L42):
  `from core.enums import SystemModule, TransactionStatus` sudah terimpor, sementara gaya `write_audit` pada file ini memakai string literal status (`"LUNAS"` di `L656`, `'VOID'` di `L1001` & `L1010`), dan spesifikasi B4 menetapkan `new_value={"status": "VOID", "void_reason": void_msg}`.

### B. Perubahan Verbatim pada [routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L962-L1025)

**Kode Lama (`L962-L963` & `L1016-L1023`):**
```python
        now_str = get_current_time_str()
        void_msg = reason or f"Void penjualan langsung {kode} oleh {actor}"
```
```python
        write_audit(
            c,
            table="sales_invoices",
            record_id=kode,
            action="UPDATE",
            old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed},
            user=actor
        )
```

**Kode Baru Aktual di Disk (`L962-L964` & `L1017-L1025`):**
```python
        now_str = get_current_time_str()
        reason_clean = str(reason).strip() if reason is not None else ""
        void_msg = reason_clean or f"Void penjualan langsung {kode} oleh {actor}"
```
```python
        write_audit(
            c,
            table="sales_invoices",
            record_id=kode,
            action="UPDATE",
            old_value={**inv, "tax_ledger_entries_reversed": tax_rows_reversed},
            new_value={"status": "VOID", "void_reason": void_msg},
            user=actor
        )
```

---

## 4. HASIL VERIFIKASI UJI & BATAS EKSEKUSI

1. **Suite Baru B4 ([tests/test_wave6b4_o2c_direct_sales_void_audit.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave6b4_o2c_direct_sales_void_audit.py)):**
   - `test_b4_void_direct_cash_trims_reason_and_writes_new_value` — **PASSED** (`reason="  Salah input harga  "` tersimpan bersih `"Salah input harga"` di `audit_log.new_value`, `journal_header.void_reason`, dan `inv_movements.void_reason`).
   - `test_b4_void_direct_cash_whitespace_only_reason_falls_back_to_default` — **PASSED** (`reason="   \t  "` jatuh ke `"Void penjualan langsung {kode} oleh kasir_b4"`).
   - `test_b4_void_direct_cash_omitted_reason_falls_back_to_default_and_blocks_double_void` — **PASSED** (`reason=None` jatuh ke `"Void penjualan langsung {kode} oleh kasir_b4"`, double void ditolak HTTP 400 tanpa duplikasi `audit_log`).
2. **Regresi Penuh 26 Suite Resmi + B4:**
   - **186 passed, 0 failed, 0 skipped, 0 errors** (exit code `0`) dalam `195.03s` — output mentah utuh terdokumentasi di [01_lampiran_regresi_26_suite.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B4_o2c_03/01_lampiran_regresi_26_suite.md).
3. **Verifikasi Hash SHA-256 `dbx\coffee - REMBRANDT.db`:**
   - Seluruh eksekusi `pytest` B4 dan regresi menggunakan berkas SQLite sementara terisolasi (`tmp_path` + `DATABASE_URL`) tanpa menyentuh `dbx\coffee - REMBRANDT.db`.
   - Karena perintah PowerShell non-`pytest` berada di luar batas eksekusi otonom (`AGENT_PROTOCOL.md §6.D / §7`), verifikasi hash akhir perlu dijalankan langsung oleh pengguna melalui perintah berikut:
     ```powershell
     Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256
     ```
     Nilai yang diharapkan tetap: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.
