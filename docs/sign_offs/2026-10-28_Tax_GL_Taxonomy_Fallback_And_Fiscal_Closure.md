# SIGN-OFF REPORT: ISOLASI TAKSONOMI GL FALLBACK & PENUTUPAN DEFINITIF MASTER DOSSIER PAJAK UMKM
> Sesuai format baku AGENTS.md RULE: "SIGN OFF" PROTOCOL (FINAL REPORT) & EVIDENCE-BASED AUDIT.

### [2026-10-28] - [Isolasi Taksonomi GL Fallback ROLE_REVENUE_MAIN & Penutupan Definitif Master Dossier Pajak UMKM]

---

## 1. Alasan & Latar Belakang (Failure & Deficiency Analysis)

Audit lanjutan terhadap jalur fallback Buku Besar GL pada [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py) dan penelaahan kritis terhadap [docs/plans/2026-10-28_MASTER_DOSSIER_EVIDENCE_BASED_CORRECTIVE_ACTION_PLAN.md](file:///c:/Users/athia/Documents/00CEPLOK%201/docs/plans/2026-10-28_MASTER_DOSSIER_EVIDENCE_BASED_CORRECTIVE_ACTION_PLAN.md) membuktikan adanya celah substansial pada modul perpajakan (`M-008` / `TAX-01`):

1. **Kebocoran Pendapatan Non-Operasional ke Omzet UMKM pada Jalur Fallback GL:**
   Ketika tidak ada faktur penjualan subledger (`sales_invoices`) dalam suatu periode (misalnya pada masa transisi atau transaksi pembukuan memorial murni), sistem beralih ke sumber data Buku Besar (`sumber_omzet = 'GL_PENDAPATAN'`). Namun, kode fallback sebelumnya mengambil pendapatan GL secara gelondongan (`total_pendapatan_gl` atau `cat.kode IN ('4', 'PENDAPATAN')`) dari semua akun Laba Rugi bersaldo Kredit.
2. **Risiko Pelanggaran Hukum Pajak & Pajak Berganda (Double Taxation):**
   Pada struktur akun (COA) perusahaan, akun seperti `4420010` (Pendapatan Bunga Bank) dan `4420012` (Laba Pelepasan Aset Tetap) berada di bawah payung Kategori 4 ("Pendapatan"). Akibatnya:
   - Bunga bank yang menurut **UU PPh Pasal 4 ayat (2) jo. PP 131/2000** sudah dipotong PPh Final 20% oleh pihak perbankan, berisiko terseret masuk ke dasar peredaran bruto UMKM 0,5% (PP 55/2022). Ini menimbulkan risiko pajak berganda yang salah secara yuridis.
   - Laba penjualan aset yang merupakan objek PPh Umum Pasal 17 di SPT Tahunan berisiko salah diklasifikasikan sebagai omzet usaha operasional UMKM.
3. **Keterputusan Taksonomi di Lapisan Kode:**
   Meskipun database `coffeecoGL` telah memiliki kolom taksonomi baku di `coa.anchor_1` (`ROLE_REVENUE_MAIN` vs `ROLE_REVENUE_OTHER`), kode fallback di `reports_api.py` sebelumnya sama sekali tidak memeriksa tag taksonomi tersebut. Selain itu, suite pengujian sebelumnya belum mencakup kondisi jebakan: *"Tidak ada faktur kasir, tetapi ada mutasi pendapatan campuran (utama dan bunga bank) di Buku Besar GL"*.

---

## 2. Logika Sistem (Applied Business & Accounting Logic)

Perbaikan diimplementasikan dengan mematuhi prinsip arsitektur ERP dan kepatuhan perpajakan berikut:

1. **DNA Taksonomi Finansial Baku (Blind Model Architecture):**
   Sesuai mandat `docs/DATABASE_DICTIONARY.md`, sistem dilarang mengunci string nama akun atau nomor akun secara hardcoded. Logika sistem wajib merujuk secara objektif pada penanda taksonomi semantik:
   - **`coa.anchor_1 = 'ROLE_REVENUE_MAIN'`**: Pendapatan dari peredaran usaha operasional utama (Penjualan Produk & Jasa). HANYA ini yang sah menjadi dasar pengenaan PPh Final UMKM 0,5% (PP 55/2022).
   - **`coa.anchor_1 = 'ROLE_REVENUE_OTHER'`**: Pendapatan luar usaha, bunga bank (final 20%), laba pelepasan aset, atau klaim asuransi. Pos ini DILARANG dimasukkan ke omzet UMKM.
2. **Kepatuhan Ketat di Seluruh 4 Jalur Fallback GL (Zero-Leakage):**
   Penyaringan taksonomi `ROLE_REVENUE_MAIN` dipasang secara seragam dan tanpa toleransi pada seluruh jalur pembacaan GL:
   - Jalur 1: Omzet periode berjalan pada `rep_pajak`.
   - Jalur 2: Akumulasi omzet tahun berjalan (YTD) pada `rep_pajak`.
   - Jalur 3: Omzet periode berjalan pada `rep_tax_summary`.
   - Jalur 4: Akumulasi omzet tahun berjalan (YTD) pada `rep_tax_summary`.
3. **Integritas Audit Trail & Rekonsiliasi Terbuka:**
   Variabel `total_pendapatan_gl` tetap merangkum seluruh pendapatan kredit GL untuk disajikan di antarmuka pengguna sebagai angka rekonsiliasi. Dengan demikian, staf akuntansi dapat melihat total buku besar, omzet faktur, dan selisih pendapatan luar usaha secara transparan tanpa terjadi distorsi pada perhitungan pajak.

---

## 3. Perbandingan Kode Fisik (Old vs New Verbatim Proof)

### A. Jalur Omzet Bulan Berjalan `rep_pajak` ([routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py))

```python
<<<< OLD CODE (Mengambil Total Pendapatan GL Gelondongan Tanpa Filter Taksonomi)
            if omzet_bruto_faktur > 0:
                omzet_bruto = omzet_bruto_faktur
                sumber_omzet = "SUBLEDGER_FAKTUR"
            elif (total_pendapatan_gl - omzet_konstruksi) > 0:
                omzet_bruto = total_pendapatan_gl - omzet_konstruksi
                sumber_omzet = "GL_PENDAPATAN"
            else:
                omzet_bruto = from_sen(0)
                sumber_omzet = "NIHIL"
==== NEW CODE (Isolasi Ketat HANYA Akun ROLE_REVENUE_MAIN via build_report_filter)
            # Dasar peredaran bruto fiskal UMKM (PP 55/2022 Pasal 60 ayat 4):
            # 1. Jika terdapat faktur di subledger, gunakan bruto sebelum potongan diskon.
            # 2. Jika tidak ada faktur subledger tetapi terdapat pendapatan di GL, gunakan GL agar tidak bypass.
            # CATATAN TAKSONOMI: Fallback GL WAJIB HANYA mengambil akun bertag ROLE_REVENUE_MAIN
            # dan mengecualikan pendapatan luar usaha/final (ROLE_REVENUE_OTHER seperti bunga bank/laba aset).
            jh_curr_filter = build_report_filter(
                "journal_header",
                branch_id=branch_id,
                start_date=month_start_date,
                end_date=end_date,
                alias="jh",
            )
            gl_main_row = c.execute(
                f"SELECT COALESCE(SUM(jl.kredit - jl.debit), 0) AS rev_sen "
                f"FROM journal_lines jl "
                f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                f"JOIN coa c_acc ON c_acc.kode = jl.coa_kode "
                f"WHERE {jh_curr_filter.sql} AND jl.branch_id = ? AND c_acc.anchor_1 = 'ROLE_REVENUE_MAIN'",
                jh_curr_filter.params + (branch_id,),
            ).fetchone()
            omzet_gl_main_sen = max(0, int(gl_main_row["rev_sen"] if gl_main_row else 0) - omzet_konstruksi_sen)
            omzet_gl_main = from_sen(omzet_gl_main_sen)

            if omzet_bruto_faktur > 0:
                omzet_bruto = omzet_bruto_faktur
                sumber_omzet = "SUBLEDGER_FAKTUR"
            elif omzet_gl_main > 0:
                omzet_bruto = omzet_gl_main
                sumber_omzet = "GL_PENDAPATAN"
            else:
                omzet_bruto = from_sen(0)
                sumber_omzet = "NIHIL"
>>>>
```

### B. Jalur Akumulasi YTD `rep_pajak` ([routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py))

```python
<<<< OLD CODE (Mengambil Kumulatif Laba Rugi GL Gelondongan)
                elif sumber_omzet == "GL_PENDAPATAN":
                    pl_cum = build_profit_loss(tb, cumulative=True)
                    ytd_omzet_fiskal = max(from_sen(0), pl_cum.get("pendapatan", {}).get("total", from_sen(0)) - omzet_konstruksi)
==== NEW CODE (Akumulasi YTD GL Murni ROLE_REVENUE_MAIN Bebas Pendapatan Lain)
                elif sumber_omzet == "GL_PENDAPATAN":
                    jh_ytd_filter = build_report_filter(
                        "journal_header",
                        branch_id=branch_id,
                        start_date=f"{year}-01-01",
                        end_date=end_date,
                        alias="jh",
                    )
                    gl_ytd_row = c.execute(
                        f"SELECT COALESCE(SUM(jl.kredit - jl.debit), 0) AS rev_sen "
                        f"FROM journal_lines jl "
                        f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                        f"JOIN coa c_acc ON c_acc.kode = jl.coa_kode "
                        f"WHERE {jh_ytd_filter.sql} AND jl.branch_id = ? AND c_acc.anchor_1 = 'ROLE_REVENUE_MAIN'",
                        jh_ytd_filter.params + (branch_id,),
                    ).fetchone()
                    ytd_omzet_fiskal = from_sen(max(0, int(gl_ytd_row["rev_sen"] if gl_ytd_row else 0) - omzet_konstruksi_sen))
>>>>
```

### C. Jalur Periode Berjalan & YTD `rep_tax_summary` ([routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py))

```python
<<<< OLD CODE (Memfilter cat.kode Kategori Umum yang Mencakup Bunga Bank)
            else:
                jh_filter = build_report_filter(
                    "journal_header",
                    branch_id=branch_id,
                    start_date=start_date,
                    end_date=end_date,
                    alias="jh",
                )
                rev_cats = get_pendapatan_kategori_kode(c)
                cat_placeholders = ",".join("?" for _ in rev_cats) if rev_cats else "'PENDAPATAN'"
                cat_params = tuple(rev_cats) if rev_cats else ()
                gl_rev_row = c.execute(
                    f"SELECT COALESCE(SUM(jl.kredit - jl.debit), 0) AS rev_sen "
                    f"FROM journal_lines jl "
                    f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                    f"JOIN coa c_acc ON c_acc.kode = jl.coa_kode "
                    f"JOIN coa_categories cat ON cat.id = c_acc.category_id "
                    f"WHERE {jh_filter.sql} AND jl.branch_id = ? AND cat.kode IN ({cat_placeholders})",
                    jh_filter.params + (branch_id,) + cat_params,
                ).fetchone()
==== NEW CODE (Filter Eksplisit Taksonomi ROLE_REVENUE_MAIN Tanpa Kategori Borongan)
            else:
                jh_filter = build_report_filter(
                    "journal_header",
                    branch_id=branch_id,
                    start_date=start_date,
                    end_date=end_date,
                    alias="jh",
                )
                gl_rev_row = c.execute(
                    f"SELECT COALESCE(SUM(jl.kredit - jl.debit), 0) AS rev_sen "
                    f"FROM journal_lines jl "
                    f"JOIN journal_header jh ON jh.kode = jl.header_kode "
                    f"JOIN coa c_acc ON c_acc.kode = jl.coa_kode "
                    f"WHERE {jh_filter.sql} AND jl.branch_id = ? AND c_acc.anchor_1 = 'ROLE_REVENUE_MAIN'",
                    jh_filter.params + (branch_id,),
                ).fetchone()
>>>>
```

---

## 4. Bukti Verifikasi Uji Regresi (*Regression Test Proof*)

Penambahan unit test `test_gl_fallback_strictly_includes_role_revenue_main_and_excludes_other_revenue` pada [tests/test_tax_remediation_fiscal_flow.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_tax_remediation_fiscal_flow.py) membuktikan secara matematis:
1. Skenario: Jurnal masuk campuran di GL pada Mei 2026 tanpa faktur kasir:
   - `4410010` (Penjualan Furniture - `ROLE_REVENUE_MAIN`): Rp 15.000.000 (1.500.000.000 sen).
   - `4420010` (Pendapatan Bunga Bank - `ROLE_REVENUE_OTHER`): Rp 5.000.000 (500.000.000 sen).
   - `4420012` (Laba Pelepasan Aset - `ROLE_REVENUE_OTHER`): Rp 2.500.000 (250.000.000 sen).
2. Hasil Verifikasi:
   - `total_pendapatan_gl` = **Rp 22.500.000** (audit GL lengkap).
   - `omzet_bruto` fiskal UMKM = **Rp 15.000.000** (hanya pendapatan operasional `ROLE_REVENUE_MAIN`).
   - Bunga Bank (Rp 5 Juta) dan Laba Aset (Rp 2,5 Juta) terisolasi 100% dan bebas dari PPh Final 0,5%.

### Log Eksekusi Pytest (79 Passed):
```
tests/test_task6_dynamic_tax_regime.py (7 passed)
tests/test_tax_api_ter_and_lock.py (34 passed)
tests/test_tax_profile_tier_and_lock.py (9 passed)
tests/test_tax_remediation_fiscal_flow.py (8 passed)
tests/test_tax_remediation_strict.py (10 passed)
tests/test_tax_remediation_tasks_1_to_6.py (7 passed)
tests/test_tax_report_contract.py (2 passed)
tests/test_tax_task7_task8_streamlined.py (2 passed)
============================= 79 passed in 12.70s =============================
```

### Log Eksekusi Frontend Build (Vite):
```
✓ built in 7.69s
dist/index.html                     0.46 kB │ gzip:   0.29 kB
dist/assets/index-CJ8xrTqX.css    194.23 kB │ gzip:  26.30 kB
dist/assets/index-M8-cavzI.js   2,615.78 kB │ gzip: 583.05 kB
```

---

## 5. Status Penutupan Dokumen

Dengan terbuktinya isolasi taksonomi pada keempat jalur fallback Buku Besar GL, verifikasi 79 test case hijau, dan kompilasi antarmuka pengguna yang bersih, seluruh butir temuan pada **Master Dossier Corrective Action Plan (F-01 s/d F-05)** secara resmi dinyatakan:

$$\mathbf{STATUS:\; FULLY\; SIGNED\; OFF\; \&\; PERMANENTLY\; CLOSED}$$

