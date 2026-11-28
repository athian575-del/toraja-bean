### 2026-10-29 - Cutover Penuh Modul Kwitansi Proyek ke Tabel Mandiri `kwitansi` (DBV-87)

### 1. Alasan & Latar Belakang
Sebelum edisi arsitektur `DBV-87`, modul penagihan termin proyek konstruksi (**Kwitansi Proyek**) menumpang pada tabel faktur penjualan barang dagang ritel (`sales_invoices` dengan penanda `anchor_1 = 'KWITANSI_TERMIN'`). Hal ini menimbulkan serangkaian cacat struktural dan inkonsistensi arsitektur:
1. **Pencemaran Domain (*Domain Pollution*):** Tabel `sales_invoices` dan anak tabelnya `sales_invoice_lines` tercampur antara faktur barang fisik dagangan (dengan inventori stok) dan penagihan opname jasa konstruksi.
2. **Ketergantungan Kolom Bayangan JSON:** Seluruh rincian kalkulator konstruksi (nilai kontrak, bobot progres, bruto fisik, potongan DP, potongan retensi garansi) harus disembunyikan di dalam teks JSON `link_02`, sehingga menyulitkan agregasi SQL performan tinggi, penguncian integritas database, dan pelaporan langsung.
3. **Pelanggaran Foreign Key pada Subledger DP:** Kolom `payment_in_lines.sales_invoice_kode` memiliki foreign key fisik `REFERENCES sales_invoices(kode)`. Ketika dokumen kwitansi dipisahkan, menempatkan kode resmi kwitansi (`KWT-...`) pada kolom `sales_invoice_kode` akan melanggar integritas relasional database.
4. **Residu Baris Duplikat Saat Promosi Draf:** Saat draf usulan disahkan ke General Ledger (GL), sistem lama menandai draf usulan lama menjadi `status = 'SUPERSEDED'` dan membuat baris baru di `sales_invoices` serta memindahkan (*re-parenting*) tabel anak `sales_invoice_lines` dan `sales_invoice_line_taxes`.

Oleh karena itu, pada `DBV-87` tabel mandiri `kwitansi` telah diaktifkan di database, dan cutover penuh pada lapisan API dan skrip uji mutlak dieksekusi agar sistem bersih, efisien, dan mematuhi Single Foundation ERP.

---

### 2. Logika Sistem
1. **Isolasi Domain Penuh:** `sales_invoices` dikembalikan murni untuk penjualan barang dagang ritel. Penagihan kontrak proyek (`cost_center REFERENCES cost_centers(kode)`) 100% dikelola di tabel mandiri `kwitansi`.
2. **Kolom Fisik Terstruktur (Zero JSON Reliance):** Seluruh variabel moneter dan persentase konstruksi tersimpan pada kolom fisik bertipe `INTEGER` (satuan sen) dan `REAL`:
   - Nilai kontrak: `nilai_kontrak_sen`
   - Progres fisik: `progres_persen` (0–100%)
   - Bruto prestasi: `bruto_prestasi_sen`
   - Mode & potongan DP: `dp_mode`, `dp_potongan_persen`, `dp_potongan_sen`
   - Retensi pemeliharaan: `retensi_enabled`, `retensi_persen`, `retensi_potongan_sen`, `is_retensi_claimed`
   - Perpajakan & Netto: `dpp_sen`, `ppn_enabled`, `tarif_bp`, `ppn_sen`, `nominal_tagihan_sen`, `nominal_cair_sen`
   - Integritas Check Constraint Database:
     `CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen)`
     `CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)`
3. **Siklus Hidup `DRAFT` $\rightarrow$ `POSTED` $\rightarrow$ `VOID`:**
   - **`DRAFT` (Off-Balance Sheet):** Dokumen usulan opname menggunakan format nomor sementara `DFT-KWT-YYMM-XXX`. Beban tidak membakar sequence nomor resmi dan belum membentuk jurnal GL (`journal_kode = NULL`), namun langsung memotong sisa plafon nilai kontrak untuk mencegah *over-billing*.
   - **`POSTED` (Pengesahan GL):** Menerbitkan nomor urut resmi `KWT-YYMM-XXXX` via `generate_kode(c, "kwitansi", transaction_date=...)`, membukukan Jurnal Multilateral Komposit zero-sum ke `journal_header` / `journal_lines`, dan mengupdate baris `kwitansi` secara langsung (`UPDATE kwitansi SET kode = official_kode, status = 'POSTED', link_01 = draft_kode`) tanpa membuat baris sampah `SUPERSEDED`.
   - **Subledger Amortisasi DP Bebas Pelanggaran FK:** Saat potongan DP diamortisasi ke termin, baris `payment_in_lines` diisi dengan `sales_invoice_kode = NULL`, `link_01 = official_kode`, dan `link_02 = 'KWITANSI_DP_AMORTIZATION'`.
   - **`VOID` (Pembatalan Dokumen):** Memverifikasi tidak adanya pelunasan aktif, membukukan jurnal pembalik GL (*Reversal Entry*), mencatat entri pembalik pajak bertanda offset negatif di `tax_ledger_entries` (`allow_offset=True`), memulihkan saldo DP di subledger, dan jika dokumen yang dibatalkan bertipe `'RETENSI'`, memulihkan penanda `is_retensi_claimed = 0` pada kwitansi termin induk.

---

### 3. Perbandingan (Old vs New)

#### A. Pembuatan Draf Penagihan Termin Proyek
```python
# OLD: Menumpang pada sales_invoices dan membuat baris kosong di sales_invoice_lines
c.execute(
    """INSERT INTO sales_invoices (
        kode, tanggal, customer_kode, cost_center, total, status,
        anchor_1, link_02, created_by
    ) VALUES (?, ?, ?, ?, ?, 'DRAFT', 'KWITANSI_TERMIN', ?, ?)""",
    (inv_kode, body.tanggal, cust_kode, cc["kode"], total_billing_sen, link_02_json, actor)
)
c.execute(
    """INSERT INTO sales_invoice_lines (
        header_kode, id, deskripsi, qty, harga_satuan_sen, subtotal_sen
    ) VALUES (?, 1, 'Prestasi Proyek', 1, ?, ?)""",
    (inv_kode, bruto_sen, bruto_sen)
)

# NEW: Mandiri 100% pada tabel kwitansi dengan kolom fisik lengkap tanpa anak tabel sales_invoice_lines
c.execute(
    """INSERT INTO kwitansi (
        kode, tanggal, cost_center, customer_kode, tipe, termin_ke,
        no_ref_eksternal, no_bap, tanggal_bap, kontak_nama, kontak_jabatan,
        lokasi, keterangan, nilai_kontrak_sen, progres_persen, bruto_prestasi_sen,
        dp_mode, dp_potongan_persen, dp_potongan_sen,
        retensi_enabled, retensi_persen, retensi_potongan_sen, is_retensi_claimed,
        dpp_sen, ppn_enabled, tarif_bp, ppn_sen, no_faktur_pajak,
        nominal_tagihan_sen, nominal_cair_sen, status,
        branch_id, anchor_1, link_01, link_02, created_by
    ) VALUES (
        ?, ?, ?, ?, 'TERMIN', ?,
        ?, ?, ?, ?, ?,
        ?, ?, ?, ?, ?,
        ?, ?, ?,
        ?, ?, ?, 0,
        ?, ?, ?, ?, ?,
        ?, ?, 'DRAFT',
        ?, 'KWITANSI_TERMIN', ?, ?, ?
    )""",
    (
        inv_kode, body.tanggal, cc["kode"], cust_kode, termin_ke,
        body.spk_kontrak_no or cc.get("no_ref_eksternal") or "",
        body.bap_opname_no or "", body.bap_tanggal or "",
        body.pic_nama or cust.get("kontak_nama") or "",
        body.pic_jabatan or cust.get("kontak_jabatan") or "Site Manager / PIC",
        body.site_address or cc.get("lokasi") or "", keterangan_hdr,
        nilai_kontrak_sen, body.progres_persen, bruto_sen,
        mapped_dp_mode, body.dp_custom_percent or 0.0, dp_deduction_sen,
        1 if body.retention_enabled else 0, body.retention_persen or 0.0, retention_sen,
        dpp_sen, 1 if body.ppn_enabled else 0, ppn_tarif_bp if body.ppn_enabled else 0, ppn_sen,
        (body.no_faktur_pajak or "").strip(), total_billing_sen, total_billing_sen,
        branch_id, body.spk_kontrak_no or cc.get("no_ref_eksternal") or "", link_02_json, actor,
    )
)
```

#### B. Pengesahan (Posting) dan Amortisasi Subledger DP
```python
# OLD: Menulis baris SUPERSEDED dan mengisi sales_invoice_kode pada payment_in_lines (melanggar FK)
c.execute("UPDATE sales_invoices SET status = 'SUPERSEDED' WHERE kode = ?", (draft_kode,))
c.execute("INSERT INTO sales_invoices (kode, status, ...) VALUES (?, 'POSTED', ...)", (official_kode,))
c.execute(
    """INSERT INTO payment_in_lines (header_kode, id, sales_invoice_kode, nominal_alokasi, ...)
       VALUES (?, ?, ?, ?, ...)""",
    (dp_hdr["kode"], next_id, official_kode, potong_ini)
)

# NEW: Promosi langsung draf kwitansi menjadi official_kode dan amortisasi DP via link_01/link_02
c.execute(
    """UPDATE kwitansi
       SET kode = ?,
           status = 'POSTED',
           journal_kode = ?,
           posted_at = CURRENT_TIMESTAMP,
           posted_by = ?,
           link_01 = ?,
           updated_at = CURRENT_TIMESTAMP,
           updated_by = ?
       WHERE kode = ?""",
    (official_kode, jnl_kode, actor, draft_kode, actor, draft_kode),
)
c.execute(
    """INSERT INTO payment_in_lines (
        header_kode, id, sales_invoice_kode, nominal_alokasi,
        keterangan, branch_id, link_01, link_02
    ) VALUES (?, ?, NULL, ?, ?, ?, ?, 'KWITANSI_DP_AMORTIZATION')""",
    (dp_hdr["kode"], next_line_id, potong_ini, f"Pemotongan DP Termin Kontraktor {official_kode}", branch_id, official_kode),
)
```

#### C. Penyesuaian Query Hitung Sisa Saldo DP Aktif (`routes/customer_dp_api.py`)
```python
# OLD: Hanya menghitung baris yang memiliki sales_invoice_kode NOT NULL
SELECT COALESCE(SUM(pl.nominal_alokasi), 0)
FROM payment_in_lines pl
WHERE pl.header_kode = ph.kode 
  AND pl.sales_invoice_kode IS NOT NULL

# NEW: Menghitung alokasi invoice penjualan dan baris amortisasi kwitansi proyek
SELECT COALESCE(SUM(pl.nominal_alokasi), 0)
FROM payment_in_lines pl
WHERE pl.header_kode = ph.kode 
  AND (pl.sales_invoice_kode IS NOT NULL OR pl.link_02 = 'KWITANSI_DP_AMORTIZATION')
```

---

### 4. Hasil Verifikasi Pengujian
Semua skenario pengujian siklus kwitansi dan kepatuhan profil pajak berhasil 100% (19 PASSED):
- `tests/test_kwitansi_tax_profile_compliance.py`: 10 passed
- `tests/test_contractor_billing_flow.py`: 7 passed
- `tests/test_contractor_billing_void_and_lock.py`: 2 passed
- **Total: 19 Passed (0 Failed, 0 Error)**
