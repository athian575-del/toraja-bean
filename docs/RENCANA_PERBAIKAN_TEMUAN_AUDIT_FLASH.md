# RENCANA EKSEKUSI PERBAIKAN TEMUAN COUNTER-AUDIT (MANDAT KHUSUS GEMINI FLASH)

> **Status Dokumen:** Spesifikasi Kerja Bedah Presisi (*Surgical Execution Plan*)
> **Target Eksekutor:** Gemini Flash (di sesi obrolan baru)
> **Prinsip Utama:** Zero-Touch Beyond Scope, 100% Patuh `AGENT_PROTOCOL.md` & `ERP_DOMAIN_CONTRACTS.md`, Tanpa Menyentuh Berkas `FROZEN` (`00_SYSTEMATRIBUT/frozen_list.txt`).

---

## 1. PRE-TASK DECLARATION & EXTRACTED DDL SCHEMA

### A. Deklarasi Cakupan Modul
- **Modules:** `M-353` (`routes/direct_sales_api.py`), `M-352` (`routes/customer_dp_api.py`), `FIN-09` (`routes/annual_closing_routes.py`), `FIN-04 UI` (`frontend-v2/src/pages/SaldoAwalPage.jsx`).
- **Domain:** `SAL`, `FIN`, `FE`.
- **DB Tables Terkait:** `tax_ledger_entries`, `audit_log`, `payment_in_header`, `annual_closings`, `journal_header`, `journal_lines`, `saldo_awal`, `coa`, `coa_categories`.
- **Cross-Domain:** Ya (`SAL` $\leftrightarrow$ `FIN`).
- **Status Keamanan Berkas (Non-Frozen Verification):**
  Keempat berkas target di bawah ini **TIDAK** terdaftar di `00_SYSTEMATRIBUT/frozen_list.txt` sehingga aman diedit langsung tanpa melanggar kunci OS:
  1. `routes/direct_sales_api.py`
  2. `routes/customer_dp_api.py`
  3. `routes/annual_closing_routes.py`
  4. `frontend-v2/src/pages/SaldoAwalPage.jsx`
  *(Catatan Keras: DILARANG menyentuh `routes/saldo_awal_api.py` atau `routes/period_routes.py` karena keduanya berstatus FROZEN).*

### B. Schema Extraction (`migrations/runner.py`)
```sql
CREATE TABLE IF NOT EXISTS annual_closings (
    kode                     TEXT PRIMARY KEY NOT NULL,
    fiscal_year              INTEGER NOT NULL,
    branch_id                INTEGER NOT NULL REFERENCES branches(branch_id),
    status                   TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'PENDING_APPROVAL', 'CLOSED', 'REOPEN_PENDING_APPROVAL', 'REOPENED')),
    closing_journal_1_kode   TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
    closing_journal_2_kode   TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
    journal_2_disposition    TEXT NOT NULL DEFAULT 'NONE' CHECK (journal_2_disposition IN ('POSTED', 'NOT_REQUIRED_ZERO_BALANCE', 'NONE')),
    reversal_journal_2_kode  TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
    reversal_journal_1_kode  TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
    requested_by             TEXT DEFAULT NULL,
    requested_at             TEXT DEFAULT NULL,
    approved_by              TEXT DEFAULT NULL,
    approved_at              TEXT DEFAULT NULL,
    reopen_requested_by      TEXT DEFAULT NULL,
    reopen_requested_at      TEXT DEFAULT NULL,
    reopen_approved_by       TEXT DEFAULT NULL,
    reopen_approved_at       TEXT DEFAULT NULL,
    reopen_reason            TEXT DEFAULT NULL,
    reopen_evidence          TEXT DEFAULT NULL,
    version                  INTEGER NOT NULL DEFAULT 1,
    created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by               TEXT DEFAULT 'system',
    updated_at               TEXT DEFAULT NULL,
    updated_by               TEXT DEFAULT NULL,
    anchor_1                 TEXT DEFAULT NULL,
    anchor_2                 TEXT DEFAULT NULL,
    link_01                  TEXT DEFAULT NULL,
    link_02                  TEXT DEFAULT NULL,
    UNIQUE (fiscal_year, branch_id)
);

CREATE TABLE IF NOT EXISTS saldo_awal (
    branch_id  INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    coa_kode   TEXT    NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    periode    TEXT    NOT NULL,
    debit      INTEGER NOT NULL DEFAULT 0,
    kredit     INTEGER NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',
    updated_at TEXT DEFAULT NULL,
    updated_by TEXT DEFAULT 'system',
    link_01 TEXT DEFAULT NULL,
    link_02 TEXT DEFAULT NULL,
    PRIMARY KEY (branch_id, coa_kode, periode)
);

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

---

## 2. RINCIAN 4 TARGET BEDAH KODE (WAJIB PRESISI 100%)

---

### TARGET 1: Jejak Audit Subledger Pajak Saat Void Penjualan Langsung (`routes/direct_sales_api.py`)

#### 1. Alasan & Bukti Kode Lama (`routes/direct_sales_api.py` baris 805–834)
Saat penjualan langsung (*Direct Sales / POS*) di-*void*, baris `tax_ledger_entries` dihapus langsung dengan `DELETE` untuk mencegah kebocoran rekap pajak aktif (Anti-Sunken Flaw #28), namun belum menyimpan snapshot baris pajak yang dihapus ke dalam `write_audit()` (tidak seperti `routes/sales_api.py:962-981` dan `routes/purchase_api.py:1038-1057`).

**Kode Lama (`routes/direct_sales_api.py:805-834`):**
```python
        # 3. Clean Tax Ledger Entries
        c.execute(
            "DELETE FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'sales' AND branch_id = ?",
            (kode, branch_id)
        )

        # 4. Void Linked Payment In Header
        c.execute(
            """UPDATE payment_in_header SET status = 'VOID'
               WHERE kode IN (
                   SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ?
               )""",
            (kode,)
        )

        # 5. Void Sales Invoice
        c.execute(
            "UPDATE sales_invoices SET status = 'VOID', updated_at = ?, updated_by = ? WHERE kode = ?",
            (now_str, actor, kode)
        )

        write_audit(
            c,
            table="sales_invoices",
            record_id=kode,
            action="UPDATE",
            old_value=inv,
            user=actor
        )
```

#### 2. Kode Pengganti Baru (`routes/direct_sales_api.py:805-838`)
```python
        # 3. Clean Tax Ledger Entries (simpan snapshot ke audit_log sebelum hapus)
        tax_rows_removed = rows(c.execute(
            "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'sales' AND branch_id = ?",
            (kode, branch_id)
        ).fetchall())
        c.execute(
            "DELETE FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'sales' AND branch_id = ?",
            (kode, branch_id)
        )

        # 4. Void Linked Payment In Header
        c.execute(
            """UPDATE payment_in_header SET status = 'VOID'
               WHERE kode IN (
                   SELECT header_kode FROM payment_in_lines WHERE sales_invoice_kode = ?
               )""",
            (kode,)
        )

        # 5. Void Sales Invoice
        c.execute(
            "UPDATE sales_invoices SET status = 'VOID', updated_at = ?, updated_by = ? WHERE kode = ?",
            (now_str, actor, kode)
        )

        write_audit(
            c,
            table="sales_invoices",
            record_id=kode,
            action="UPDATE",
            old_value={**inv, "tax_ledger_entries_removed": tax_rows_removed},
            user=actor
        )
```

---

### TARGET 2: Presisi Integer `ROUND_HALF_UP` untuk `tarif_bps` pada Subledger Pajak DP Pelanggan (`routes/customer_dp_api.py`)

#### 1. Alasan & Bukti Kode Lama (`routes/customer_dp_api.py` baris 602, 615, 833, 846, 1075, 1411)
Perhitungan `tarif_bps` saat mencatat ke `tax_ledger_entries` menggunakan pembagian bulat ke bawah (`(ppn_sen * 10000) // dpp_sen`). Akibat pembulatan sen pada `dpp_sen`, pembagian `//` dapat memotong tarif PPN 11% (`1100` bps) menjadi `1099` bps.

#### 2. Langkah Perbaikan Bedah (`routes/customer_dp_api.py`)
1. **Tambahkan fungsi helper murni integer `_calc_effective_bps`** tepat di atas `def _resolve_dp_pph_coa` (sekitar baris 293):
   ```python
   def _calc_effective_bps(tax_sen: int, base_sen: int) -> int:
       """Hitung tarif pajak efektif dalam basis points (bps) dengan pembulatan ROUND_HALF_UP murni integer."""
       if base_sen <= 0 or tax_sen <= 0:
           return 0
       return (int(tax_sen) * 10000 + (int(base_sen) // 2)) // int(base_sen)
   ```
2. **Ganti 6 titik pembagian kasar `//` dengan `_calc_effective_bps(...)`:**
   - **Titik 1 & 2 (`_create_dp_core`, baris 602 & 615):**
     Ganti `"tarif_bps": (ppn_sen * 10000) // dpp_sen if dpp_sen > 0 else 0,` menjadi:
     `"tarif_bps": _calc_effective_bps(ppn_sen, dpp_sen),`
     Dan ganti `"tarif_bps": (potongan_pph_sen * 10000) // dpp_sen if dpp_sen > 0 else 0,` menjadi:
     `"tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),`
   - **Titik 3 & 4 (`_post_dp_core`, baris 833 & 846):**
     Ganti `"tarif_bps": (ppn_sen * 10000) // dpp_sen if dpp_sen > 0 else 0,` menjadi:
     `"tarif_bps": _calc_effective_bps(ppn_sen, dpp_sen),`
     Dan ganti `"tarif_bps": (potongan_pph_sen * 10000) // dpp_sen if dpp_sen > 0 else 0,` menjadi:
     `"tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),`
   - **Titik 5 (`_apply_dp_core`, baris 1075):**
     Ganti `tarif_bp = (vat_share * 10000) // base_share if base_share > 0 else 0` menjadi:
     `tarif_bp = _calc_effective_bps(vat_share, base_share)`
   - **Titik 6 (`_resolve_dp_core`, baris 1411):**
     Ganti `tarif_bp = (sisa_vat_share * 10000) // sisa_base_share if sisa_base_share > 0 else 0` menjadi:
     `tarif_bp = _calc_effective_bps(sisa_vat_share, sisa_base_share)`

---

### TARGET 3: Carry-Forward Otomatis Saldo Akhir Neraca (`BS`) ke `saldo_awal` Tahun `YYYY+1` saat Tutup Buku Tahunan (`routes/annual_closing_routes.py`)

#### 1. Alasan & Bukti Kode Lama (`routes/annual_closing_routes.py` baris 305–467 & 518–623)
Saat Tutup Buku Tahunan (`approve_annual_closing`) disetujui, sistem membuat Jurnal Penutup Tahap 1 (`PL -> Laba Berjalan`) dan Tahap 2 (`Laba Berjalan -> Laba Ditahan`) pada tanggal `YYYY-12-31`. Namun sistem belum menyalin (*carry-forward*) saldo akhir akun-akun Neraca (`report_type = 'BS'`) tahun `YYYY` ke tabel `saldo_awal` untuk periode tahun berikutnya (`YYYY+1`).
Padahal, mesin Tutup Buku Bulanan (`routes/period_routes.py:328-376`) dan Laporan Keuangan (`gl_engine/reports.py:87-96`) di tahun `YYYY+1` membaca `saldo_awal WHERE periode = 'YYYY+1'`. Tanpa carry-forward ini, saat memasuki Januari tahun berikutnya (`YYYY+1-01`), saldo buku besar akun Neraca (seperti Kas, Bank, Piutang, Hutang, Modal, Laba Ditahan) akan kembali 0 dan menyebabkan gagal rekonsiliasi `Subledger vs GL` pada Tutup Buku Januari tahun ke-2.

#### 2. Langkah Perbaikan Bedah (`routes/annual_closing_routes.py`)

**A. Tambahkan fungsi helper `_rollover_balance_sheet_to_next_year` dan `_revert_next_year_rollover` di bagian `# --- HELPERS ---` (sebelum `# --- ROUTES ---`, sekitar baris 150):**

```python
def _rollover_balance_sheet_to_next_year(c, fiscal_year: int, branch_id: int, closing_kode: str, actor: str, now: str) -> int:
    """
    Hitung saldo akhir seluruh akun Neraca (report_type='BS', is_leaf=1, is_active=1)
    per akhir tahun `fiscal_year` (setelah Jurnal Penutup Tahap 1 & 2 diposting),
    lalu salin (carry-forward) sebagai `saldo_awal` untuk periode `fiscal_year + 1`.
    Wajib memenuhi invariant: Total Debit Saldo Awal == Total Kredit Saldo Awal.
    """
    fy_str = str(fiscal_year)
    next_fy_str = str(fiscal_year + 1)
    year_start = f"{fiscal_year}-01-01"
    year_end = f"{fiscal_year}-12-31"

    bs_rows = rows(c.execute("""
        WITH sa AS (
            SELECT coa_kode,
                   COALESCE(SUM(debit), 0) AS sa_dr,
                   COALESCE(SUM(kredit), 0) AS sa_cr
            FROM saldo_awal
            WHERE periode = ? AND branch_id = ?
            GROUP BY coa_kode
        ),
        mut AS (
            SELECT jl.coa_kode,
                   COALESCE(SUM(jl.debit), 0) AS mut_dr,
                   COALESCE(SUM(jl.kredit), 0) AS mut_cr
            FROM journal_lines jl
            JOIN journal_header jh ON jh.kode = jl.header_kode
            WHERE jh.tanggal >= ? AND jh.tanggal <= ?
              AND jh.branch_id = ? AND jl.branch_id = ?
              AND NOT (
                  jh.is_void = 1
                  AND NOT EXISTS (
                      SELECT 1 FROM journal_header jrev
                      WHERE jrev.reversal_of_kode = jh.kode
                        AND jrev.is_void = 0
                  )
              )
              AND NOT (
                  COALESCE(jh.reversal_of_kode, '') <> ''
                  AND jh.tanggal > ?
              )
            GROUP BY jl.coa_kode
        )
        SELECT c.kode AS coa_kode,
               COALESCE(sa.sa_dr, 0) + COALESCE(mut.mut_dr, 0) AS total_dr,
               COALESCE(sa.sa_cr, 0) + COALESCE(mut.mut_cr, 0) AS total_cr
        FROM coa c
        JOIN coa_categories cat ON cat.id = c.category_id
        LEFT JOIN sa ON sa.coa_kode = c.kode
        LEFT JOIN mut ON mut.coa_kode = c.kode
        WHERE cat.report_type = 'BS' AND c.is_leaf = 1 AND c.is_active = 1
        ORDER BY c.kode
    """, (fy_str, branch_id, year_start, year_end, branch_id, branch_id, year_end)).fetchall())

    rollover_items = []
    sum_next_dr = 0
    sum_next_cr = 0
    for r in bs_rows:
        net = int(r["total_dr"]) - int(r["total_cr"])
        if net > 0:
            dr_val, cr_val = net, 0
        elif net < 0:
            dr_val, cr_val = 0, abs(net)
        else:
            dr_val, cr_val = 0, 0
        sum_next_dr += dr_val
        sum_next_cr += cr_val
        if dr_val > 0 or cr_val > 0:
            rollover_items.append((r["coa_kode"], dr_val, cr_val))

    if sum_next_dr != sum_next_cr:
        raise HTTPException(
            400,
            f"Carry-forward Saldo Awal tahun {next_fy_str} gagal karena Neraca Akhir {fy_str} tidak seimbang: "
            f"Debit Rp {from_sen(sum_next_dr)} != Kredit Rp {from_sen(sum_next_cr)}."
        )

    marker = f"ANNUAL_CLOSING:{closing_kode}"
    # Bersihkan dulu entri rollover sebelumnya pada periode next_fy_str untuk cabang ini
    c.execute(
        "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
        "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
        (now, actor, branch_id, next_fy_str)
    )

    for coa_kode, dr_val, cr_val in rollover_items:
        c.execute(
            "INSERT INTO saldo_awal(branch_id, coa_kode, periode, debit, kredit, created_at, created_by, updated_at, updated_by, link_01) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(branch_id, coa_kode, periode) DO UPDATE SET "
            "debit = excluded.debit, kredit = excluded.kredit, "
            "updated_at = excluded.updated_at, updated_by = excluded.updated_by, link_01 = excluded.link_01",
            (branch_id, coa_kode, next_fy_str, dr_val, cr_val, now, actor, now, actor, marker)
        )

    return len(rollover_items)


def _revert_next_year_rollover(c, fiscal_year: int, branch_id: int, actor: str, now: str) -> None:
    """
    Saat tahun `fiscal_year` di-reopen, pastikan tahun `fiscal_year + 1` belum memiliki
    periode bulanan yang LOCKED, lalu nolkan kembali `saldo_awal` tahun `fiscal_year + 1`
    yang berasal dari rollover otomatis (`link_01 LIKE 'ANNUAL_CLOSING:%'`).
    """
    next_fy_str = str(fiscal_year + 1)
    check_annual_period_lock(c, next_fy_str, branch_id, must_all_locked=False)
    c.execute(
        "UPDATE saldo_awal SET debit = 0, kredit = 0, updated_at = ?, updated_by = ? "
        "WHERE branch_id = ? AND periode = ? AND COALESCE(link_01, '') LIKE 'ANNUAL_CLOSING:%'",
        (now, actor, branch_id, next_fy_str)
    )
```

**B. Panggil `_rollover_balance_sheet_to_next_year` di dalam `approve_annual_closing` (`routes/annual_closing_routes.py` tepat setelah blok Tahap 2 selesai dan sebelum `UPDATE annual_closings`, sekitar baris 442):**
```python
        # ── TAHAP 3: Carry-Forward Saldo Akhir Neraca (BS) ke Saldo Awal Tahun Berikutnya (fy + 1) ──
        _rollover_balance_sheet_to_next_year(
            c,
            fiscal_year=fy,
            branch_id=branch_id,
            closing_kode=ac["kode"],
            actor=user['username'],
            now=now,
        )
```

**C. Panggil `_revert_next_year_rollover` di dalam `approve_annual_reopen` (`routes/annual_closing_routes.py` tepat setelah pembuatan `reversal_jnl_1` dan sebelum `UPDATE annual_closings`, sekitar baris 601):**
```python
        # 2b. Kembalikan (nolkan) carry-forward saldo_awal pada tahun (fy + 1)
        _revert_next_year_rollover(
            c,
            fiscal_year=fy,
            branch_id=branch_id,
            actor=user['username'],
            now=now,
        )
```

---

### TARGET 4: Banner Peringatan Keseimbangan & Panduan Akun Kontrol di UI Saldo Awal (`frontend-v2/src/pages/SaldoAwalPage.jsx`)

#### 1. Alasan & Bukti Kode Lama (`frontend-v2/src/pages/SaldoAwalPage.jsx` baris 212–235)
Ketika pengguna memasukkan Saldo Awal satu per satu, tombol `🔒 Kunci Saldo Awal` hanya muncul jika `isBalanced` bernilai `true` (baris 190). Jika pengguna belum menyeimbangkan total Debit dan Kredit (atau jika mengisi akun kontrol Piutang Usaha / Hutang Usaha tanpa faktur buku pembantu yang sepadan), tidak ada peringatan visual di atas tabel bahwa kondisi tersebut akan memblokir **Tutup Buku Bulanan (`FIN-09`)**.

#### 2. Langkah Perbaikan Bedah (`frontend-v2/src/pages/SaldoAwalPage.jsx` baris 231–235)
Sisipkan blok peringatan kontekstual tepat di antara `<Card padding="sm">` filter periode (baris 230) dan `<Card padding="sm">` tabel data (baris 232):

**Kode Lama (`frontend-v2/src/pages/SaldoAwalPage.jsx:229-235`):**
```jsx
        </div>
      </Card>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText={`Belum ada saldo awal untuk periode ${periode}.`} />
```

**Kode Pengganti Baru:**
```jsx
        </div>
      </Card>

      {rows.length > 0 && !isBalanced && (
        <div className="p-3 rounded-md border border-[var(--color-red)] bg-[var(--color-red-light)] text-[var(--color-red-dark)] text-xs flex items-center justify-between gap-3">
          <div>
            <strong>Saldo Awal Belum Seimbang:</strong> Total Debit ({formatRp(totalDebit)}) tidak sama dengan Total Kredit ({formatRp(totalKredit)}). Terdapat selisih sebesar <strong>{formatRp(selisih)}</strong>. Seimbangkan seluruh baris akun lalu klik tombol <strong>Kunci Saldo Awal</strong> agar Neraca dan Tutup Buku Bulanan tidak terblokir.
          </div>
        </div>
      )}

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText={`Belum ada saldo awal untuk periode ${periode}.`} />
```

---

## 3. PROTOKOL VERIFIKASI & REGRESSION TEST

Setelah keempat target di atas selesai diedit secara bedah presisi:
1. Buat atau jalankan pengujian deterministik (sesuai `AGENT_PROTOCOL.md` §7) untuk memverifikasi:
   - `_calc_effective_bps(99099099, 900900901) == 1100` (presisi `ROUND_HALF_UP` menghasilkan 1100 bps, bukan 1099 bps).
   - `approve_annual_closing` otomatis menyalin saldo akhir akun Neraca (`BS`) ke tabel `saldo_awal` periode `fiscal_year + 1` dengan $\sum \text{Debit} == \sum \text{Kredit}$, dan `approve_annual_reopen` menolkannya kembali.
   - `void_direct_sale` di `routes/direct_sales_api.py` menyimpan `tax_ledger_entries_removed` ke dalam `audit_log`.
2. **DILARANG** menyentuh berkas di luar 4 berkas yang dideklarasikan di atas.

