# LAPORAN PENUTUPAN RESMI (SIGN-OFF REPORT)

- **Tanggal:** 2026-11-06
- **Nama Perbaikan:** Counter-Audit Remediation: Carry-Forward Neraca Akhir Tahun (`FIN-09`), Presisi BPS Subledger Pajak DP (`SAL-DP`), Audit Trail Void Penjualan Tunai (`SAL-05`), dan Guard Visual Saldo Awal (`FIN-04`).
- **Modul Terdampak:** `M-353` (`routes/direct_sales_api.py`), `M-352` (`routes/customer_dp_api.py`), `FIN-09` (`routes/annual_closing_routes.py`), `FIN-04 UI` (`frontend-v2/src/pages/SaldoAwalPage.jsx`).
- **Domain:** `SAL`, `FIN`, `FE`.
- **Tabel Database Terkait:** `tax_ledger_entries`, `audit_log`, `payment_in_header`, `annual_closings`, `journal_header`, `journal_lines`, `saldo_awal`, `coa`, `coa_categories`.

---

## 1. Alasan & Latar Belakang

Berdasarkan pemeriksaan *Counter-Audit Verbatim* atas kesiapan tutup buku bulanan, tutup buku tahunan, dan subledger pajak, ditemukan 4 celah operasional yang membutuhkan perbaikan bedah presisi (*surgical fix*) tanpa menyentuh berkas berstatus `FROZEN`:

1. **Audit Trail Subledger Pajak pada Void Penjualan Tunai (`routes/direct_sales_api.py`):**
   Saat transaksi Penjualan Langsung (*Direct Sales / POS*) dibatalkan (*void*), baris `tax_ledger_entries` dihapus untuk mencegah residu rekapitulasi pajak aktif (Anti-Sunken Flaw #28), namun belum mencadangkan snapshot baris yang dihapus ke dalam `audit_log` via `write_audit()` (tidak seragam dengan `routes/sales_api.py` dan `routes/purchase_api.py`).
2. **Pembulatan Kasar Floor Division (`//`) pada `tarif_bps` Uang Muka Pelanggan (`routes/customer_dp_api.py`):**
   Pada 6 titik pencatatan `record_tax_ledger_entry` di modul Uang Muka Pelanggan (`_create_dp_core`, `_post_dp_core`, `_apply_dp_core`, dan `_resolve_dp_core`), perhitungan `tarif_bps` menggunakan pembagian bulat ke bawah (`(tax_sen * 10000) // dpp_sen`), yang dapat menyebabkan tarif PPN 11% (`1100` bps) terpotong menjadi `1099` bps akibat pembulatan sen pada DPP.
3. **Ketiadaan Carry-Forward Otomatis Saldo Akhir Neraca (`BS`) ke `saldo_awal` Tahun Berikutnya (`routes/annual_closing_routes.py`):**
   Setelah seluruh 12 bulan (`Januari` s.d. `Desember`) berstatus `LOCKED` dan Tutup Buku Tahunan (`approve_annual_closing`) menutup akun Laba Rugi (`PL`) ke `Laba Ditahan`, saldo akhir akun-akun Neraca (`report_type = 'BS'`) belum disalin otomatis ke tabel `saldo_awal` untuk periode tahun fiskal berikutnya (`fiscal_year + 1`). Hal ini berisiko memicu gagal rekonsiliasi `Subledger vs GL` pada Tutup Buku Bulanan Januari tahun berikutnya.
4. **Ketiadaan Peringatan Visual Keseimbangan Saldo Awal di UI (`frontend-v2/src/pages/SaldoAwalPage.jsx`):**
   Ketika pengguna memasukkan baris Saldo Awal satu per satu dan total Debit belum sama dengan total Kredit, tombol `Kunci Saldo Awal` disembunyikan tanpa banner peringatan yang menjelaskan bahwa ketimpangan tersebut akan memblokir Neraca dan Tutup Buku Bulanan.

---

## 2. Logika Sistem

1. **Preservasi Jejak Audit Subledger Pajak (`routes/direct_sales_api.py`):**
   Sebelum mengeksekusi `DELETE FROM tax_ledger_entries` pada saat *void* penjualan langsung, sistem membaca seluruh baris terkait ke dalam `tax_rows_removed` dan menyimpannya ke dalam payload `old_value` pada `write_audit(table="sales_invoices")`.
2. **Aritmetika Integer `ROUND_HALF_UP` untuk Basis Points Pajak (`routes/customer_dp_api.py`):**
   Menambahkan fungsi pembantu murni integer `_calc_effective_bps(tax_sen, base_sen)` dengan rumus `(int(tax_sen) * 10000 + (int(base_sen) // 2)) // int(base_sen)` yang bebas *floating-point* dan mematuhi kaidah pembulatan pajak `ROUND_HALF_UP` di seluruh siklus hidup DP pelanggan.
3. **Carry-Forward & Reopen Rollback Neraca Lintas Tahun (`routes/annual_closing_routes.py`):**
   - Pada `approve_annual_closing` (Tahap 3 setelah Jurnal Penutup Tahap 1 dan Tahap 2 diposting), fungsi `_rollover_balance_sheet_to_next_year` menghitung saldo kumulatif akhir tahun (`saldo_awal` tahun `fy` + mutasi jurnal aktif s.d. `fy-12-31`) untuk seluruh akun leaf aktif bertipe Neraca (`report_type = 'BS'`), memvalidasi keseimbangan mutlak $\sum \text{Debit} == \sum \text{Kredit}$, lalu menyimpannya ke tabel `saldo_awal` untuk periode `fy + 1` dengan penanda `link_01 = 'ANNUAL_CLOSING:<kode>'`.
   - Pada `approve_annual_reopen`, fungsi `_revert_next_year_rollover` memastikan tahun `fy + 1` belum memiliki bulan yang terkunci (`check_annual_period_lock`), lalu menolkan kembali baris `saldo_awal` periode `fy + 1` yang berasal dari rollover otomatis tersebut.
4. **Banner Peringatan Keseimbangan Saldo Awal (`frontend-v2/src/pages/SaldoAwalPage.jsx`):**
   Menampilkan kotak peringatan merah secara reaktif apabila `rows.length > 0 && !isBalanced`, menginformasikan nominal Debit, Kredit, serta Selisih yang wajib diseimbangkan dan dikunci sebelum menjalankan Tutup Buku Bulanan.

---

## 3. Perbandingan (Old vs New)

### A. [`routes/direct_sales_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/direct_sales_api.py#L805-L837)

**OLD (`routes/direct_sales_api.py:805-833`):**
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

**NEW (`routes/direct_sales_api.py:805-837`):**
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

### B. [`routes/customer_dp_api.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py#L294-L299)

**OLD (`routes/customer_dp_api.py:602, 615, 833, 846, 1075, 1411`):**
```python
            "tarif_bps": (ppn_sen * 10000) // dpp_sen if dpp_sen > 0 else 0,
            ...
            "tarif_bps": (potongan_pph_sen * 10000) // dpp_sen if dpp_sen > 0 else 0,
            ...
        tarif_bp = (vat_share * 10000) // base_share if base_share > 0 else 0
            ...
        tarif_bp = (sisa_vat_share * 10000) // sisa_base_share if sisa_base_share > 0 else 0
```

**NEW (`routes/customer_dp_api.py:294-299, 609, 622, 840, 853, 1082, 1418`):**
```python
def _calc_effective_bps(tax_sen: int, base_sen: int) -> int:
    """Hitung tarif pajak efektif dalam basis points (bps) dengan pembulatan ROUND_HALF_UP murni integer."""
    if base_sen <= 0 or tax_sen <= 0:
        return 0
    return (int(tax_sen) * 10000 + (int(base_sen) // 2)) // int(base_sen)

# Pemanggilan pada 6 titik subledger pajak DP:
            "tarif_bps": _calc_effective_bps(ppn_sen, dpp_sen),
            ...
            "tarif_bps": _calc_effective_bps(potongan_pph_sen, dpp_sen),
            ...
        tarif_bp = _calc_effective_bps(vat_share, base_share)
            ...
        tarif_bp = _calc_effective_bps(sisa_vat_share, sisa_base_share)
```

---

### C. [`routes/annual_closing_routes.py`](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/annual_closing_routes.py#L152-L263)

**OLD (`routes/annual_closing_routes.py:440-460 & 600-615`):**
```python
        # Tahap 1 & Tahap 2 menutup akun PL ke Laba Ditahan,
        # namun belum menyalin saldo akhir akun BS ke saldo_awal tahun (fy + 1).
        # Update record annual closing
        c.execute("""
            UPDATE annual_closings SET 
                status = 'CLOSED',
                ...
```

**NEW (`routes/annual_closing_routes.py:152-263, 555-563, 724-731`):**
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
    ...
```

---

### D. [`frontend-v2/src/pages/SaldoAwalPage.jsx`](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SaldoAwalPage.jsx#L232-L238)

**OLD (`frontend-v2/src/pages/SaldoAwalPage.jsx:229-235`):**
```javascript
        </div>
      </Card>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText={`Belum ada saldo awal untuk periode ${periode}.`} />
```

**NEW (`frontend-v2/src/pages/SaldoAwalPage.jsx:229-242`):**
```javascript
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
