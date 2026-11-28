# LAPORAN EKSEKUSI TAHAP 3 — KERANJANG B / SIKLUS B5 (`[MINOR-01]`)

> **Tanggal:** 2026-11-26 | **Versi Aktif:** `RC29-v9` / `DBV-87` ([core/version.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/version.py#L16-L20))  
> **Target:** Isolasi `branch_id` pada Guard A & `movements_to_void` di `void_invoice` ([routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1174-L1206))  
> **Otorisasi Pemilik:** Izin eksplisit buka `FROZEN` [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py) (`frozen_list.txt` L39)  
> **Catatan Scope:** Sub-item `jh_exact` dibatalkan (`reports_api.py`, `customer_dp_api.py`, `period_routes.py`, `project_cash_absorption_api.py` tidak disentuh). 0 perubahan DDL; hanya 1 berkas produksi diubah.

---

## 1. INDEKS BUKTI RINGKAS

| Dokumen / Berkas | Klaim yang Dibuktikan |
|---|---|
| [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L1120-L1220) | Isolasi `branch_id = ?` (`current_branch`) pada Guard A (`L1174-L1191`: `journal_header.branch_id = ?` dan `inv_movements.branch_id = ?`) serta `movements_to_void` (`L1200-L1206`: `inv_movements.branch_id = ?`). |
| [routes/direct_sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L966-L970) | Pembanding read-only: pola `SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'`. |
| [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py#L544-L573) | Skema DDL fisik `journal_header` (`L544-L573`) dan `inv_movements` (`L2211-L2238`) yang keduanya memiliki kolom `branch_id` — 0 perubahan DDL. |
| [tests/test_wave6b5_sales_void_branch_guard.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave6b5_sales_void_branch_guard.py) | 3 kasus uji isolasi cabang B5: collision `ref_dokumen` lintas cabang diabaikan oleh Guard A & `movements_to_void`, jurnal lanjutan cabang aktif tetap memblokir HTTP 400, void faktur cabang lain tetap HTTP 403 (`3 passed`). |
| [01_lampiran_regresi_27_suite.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B5_minor_01/01_lampiran_regresi_27_suite.md) | Output mentah utuh `py -m pytest` 27 suite resmi (23 Wave 1A–5D + B1 + B2 + B3 + B4) + B5 = **189 passed**, exit code `0`. |

---

## 2. PRE-TASK DECLARATION & EKSTRAKSI SKEMA DDL FISIK

- **Modules (`M-xxx`):** `M-350` ([routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py))
- **Domain:** `SAL` (Faktur Penjualan `OPS-02` / `void_invoice`)
- **DB Tables Terdampak (Read/Write tanpa perubahan DDL):** `journal_header`, `inv_movements`
- **Cross-Domain:** Tidak ada. `reports_api.py`, `customer_dp_api.py`, `period_routes.py`, dan `project_cash_absorption_api.py` tidak disentuh.

### Ekstraksi DDL Fisik Verbatim ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py))

```sql
-- migrations/runner.py:544-573
    CREATE TABLE IF NOT EXISTS journal_header (
        kode        TEXT PRIMARY KEY NOT NULL,
        tanggal     TEXT NOT NULL,
        modul       TEXT NOT NULL,
        keterangan  TEXT DEFAULT '',
        created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by  TEXT DEFAULT 'system',
        is_void     INTEGER DEFAULT 0,
        void_at     TEXT DEFAULT '',
        void_by     TEXT DEFAULT '',
        void_reason TEXT DEFAULT '',
        approved_by TEXT DEFAULT '',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        is_synced   INTEGER NOT NULL DEFAULT 0,
        synced_at   TEXT DEFAULT NULL,
        source_type TEXT DEFAULT '',
        source_kode TEXT DEFAULT '',
        updated_at  TEXT DEFAULT NULL,
        updated_by  TEXT DEFAULT NULL,
        no_ref_eksternal TEXT NOT NULL DEFAULT '',
        reversal_of_kode TEXT DEFAULT NULL REFERENCES journal_header(kode),
        version     INTEGER NOT NULL DEFAULT 1,
        is_active   INTEGER DEFAULT 1,
        anchor_1    TEXT DEFAULT NULL,
        anchor_2    TEXT DEFAULT NULL,
        link_02     TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    );

-- migrations/runner.py:2211-2238
        CREATE TABLE IF NOT EXISTS inv_movements (
            kode          TEXT PRIMARY KEY NOT NULL,
            tgl_transaksi TEXT    NOT NULL,
            jenis         TEXT    NOT NULL,
            ref_dokumen   TEXT,
            status        TEXT    NOT NULL DEFAULT 'POSTED',
            cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
            keterangan    TEXT,
            void_reason   TEXT,
            void_at       TEXT,
            void_by       TEXT,
            created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
            created_by    TEXT    NOT NULL DEFAULT 'system',
            is_synced     INTEGER NOT NULL DEFAULT 0,
            synced_at     TEXT    DEFAULT NULL,
            updated_at    TEXT    DEFAULT NULL,
            updated_by    TEXT    DEFAULT NULL,
            version       INTEGER NOT NULL DEFAULT 1,
            is_active     INTEGER DEFAULT 1,
            anchor_1      TEXT DEFAULT NULL,
            anchor_2      TEXT DEFAULT NULL,
            branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
            link_01       TEXT DEFAULT NULL,
            location_kode TEXT DEFAULT NULL REFERENCES inv_locations(kode),
            link_02       TEXT DEFAULT NULL,
        print_count INTEGER DEFAULT 0,
        last_printed_at TEXT DEFAULT ''
        );
```

---

## 3. FOTO SEBELUM & SESUDAH (VERBATIM)

### A. Foto Sebelum (`routes/sales_api.py:1174-1204`, sebelum edit)
Konteks variabel cabang (`L1132-1137`): `current_branch = get_current_branch_id(c)` dan guard `if inv.get('branch_id', current_branch) != current_branch: raise HTTPException(403, ...)`.

```python
        # ── GUARD A: Cek jurnal lanjutan aktif dari movement terkait ──────
        active_followup_journals = _scalar(c,
            """SELECT COUNT(*) FROM journal_header
               WHERE source_type = 'inv_movements'
                 AND source_kode IN (
                     SELECT kode FROM inv_movements
                     WHERE ref_dokumen = ?
                 )
                 AND is_void = 0""",
            (f"INV-{inv_kode}",)
        )
        if active_followup_journals > 0:
            raise HTTPException(400,
                "Void gagal: invoice ini sudah memiliki jurnal lanjutan "
                "yang aktif. Void jurnal terkait terlebih dahulu."
            )

        eff_reason = reason_clean or f"Void invoice {inv['kode']}"
        mv_reason = (
            f"Cascade void dari invoice {inv['kode']}: {reason_clean}"
            if reason_clean
            else f"Cascade void dari invoice {inv['kode']}"
        )

        # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
        movements_to_void = rows(
            c.execute(
                "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND status = 'POSTED'",
                (f"INV-{inv_kode}",)
            ).fetchall()
        )
```

### B. Foto Sesudah (`routes/sales_api.py:1174-1206`, aktual di disk)

```python
        # ── GUARD A: Cek jurnal lanjutan aktif dari movement terkait ──────
        active_followup_journals = _scalar(c,
            """SELECT COUNT(*) FROM journal_header
               WHERE source_type = 'inv_movements'
                 AND branch_id = ?
                 AND source_kode IN (
                     SELECT kode FROM inv_movements
                     WHERE ref_dokumen = ?
                       AND branch_id = ?
                 )
                 AND is_void = 0""",
            (current_branch, f"INV-{inv_kode}", current_branch)
        )
        if active_followup_journals > 0:
            raise HTTPException(400,
                "Void gagal: invoice ini sudah memiliki jurnal lanjutan "
                "yang aktif. Void jurnal terkait terlebih dahulu."
            )

        eff_reason = reason_clean or f"Void invoice {inv['kode']}"
        mv_reason = (
            f"Cascade void dari invoice {inv['kode']}: {reason_clean}"
            if reason_clean
            else f"Cascade void dari invoice {inv['kode']}"
        )

        # ── CASCADE VOID MOVEMENTS ──────────────────────────────────────────
        movements_to_void = rows(
            c.execute(
                "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'",
                (f"INV-{inv_kode}", current_branch)
            ).fetchall()
        )
```

### C. Pembanding Read-Only ([routes/direct_sales_api.py:966-970](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L966-L970))
```python
        # 1. Cascade Void Movements
        movements_to_void = rows(c.execute(
            "SELECT kode FROM inv_movements WHERE ref_dokumen = ? AND branch_id = ? AND status = 'POSTED'",
            (f"POS-{kode}", branch_id)
        ).fetchall())
```

---

## 4. HASIL VERIFIKASI UJI

1. **Suite Baru B5 ([tests/test_wave6b5_sales_void_branch_guard.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave6b5_sales_void_branch_guard.py)):**
   - `test_b5_guard_a_and_movements_ignore_other_branch_collision` — **PASSED** (kolisi `ref_dokumen` + jurnal lanjutan aktif di cabang `10002` tidak memblokir void di cabang `10001`; movement & jurnal cabang `10002` tetap utuh sementara movement cabang `10001` ter-void dan stok kembali ke `20.0`).
   - `test_b5_guard_a_blocks_same_branch_active_followup_journal` — **PASSED** (jurnal lanjutan aktif di cabang `10001` tetap memblokir HTTP 400).
   - `test_b5_cross_branch_invoice_void_still_blocked_403` — **PASSED** (void faktur milik cabang `10002` dari cabang `10001` tetap ditolak HTTP 403).
2. **Regresi 27 Suite Resmi + B5:**
   - **189 passed, 0 failed, 0 skipped, 0 errors** (`Command exited with code 0`, `183.03s`) — output mentah utuh terdokumentasi di [01_lampiran_regresi_27_suite.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/eksekusi_keranjang_b/B5_minor_01/01_lampiran_regresi_27_suite.md).
3. **Catatan Penguncian Ulang FROZEN:**
   - [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py) berada pada `00_SYSTEMATRIBUT/frozen_list.txt` L39; setelah peninjauan akhir, pengguna dapat mengunci kembali atribut OS via `01_LOCK_AI.bat`.
