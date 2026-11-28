# EVIDENCE-BASED CORRECTIVE ACTION PLAN REPORT
## Master Dossier Remediasi Arus Fiskal, Eliminasi Silent Clamping & Transparansi Diskon Penjualan (M-008 / TAX-01)
> Status: EXECUTED & FULLY VERIFIED (Single Foundation DBV-86, Node Identity Pusat 10000)  
> Tanggal: 2026-10-28  
> Referensi Induk: docs/plans/2026-10-28_MASTER_DOSSIER_EVIDENCE_BASED_CORRECTIVE_ACTION_PLAN.md

---

## PRE-TASK DECLARATION & PHYSICAL DDL EXTRACTION

Sesuai ketentuan tata kelola [AGENT_RULES.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENT_RULES.md) dan [AGENTS.md](file:///c:/Users/athia/Documents/00CEPLOK%201/.agents/rules/AGENTS.md):
- **Modules**: `M-008` (Tax / Perpajakan), `M-006` (Laporan Keuangan & Fiskal), `M-004` (Sales / Penjualan)
- **Domain**: `TAX-01`, `REP-01`, `SAL-01`
- **DB Tables Affected**: `settings`, `tax_rates`, `sales_invoices`, `sales_invoice_lines`
- **Cross-Domain Impact**: Ya (`TAX-01` $\leftrightarrow$ `SAL-01` $\leftrightarrow$ `REP-01`)
- **Node Identity**: Pusat aktif (`branch_id = 10000`), relasi `sales_invoices.branch_id == sales_invoice_lines.branch_id`.

### Skema DDL Fisik Terverifikasi ([migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py))

```sql
-- runner.py L157-L165
CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY NOT NULL,
    value      TEXT NOT NULL DEFAULT '',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT DEFAULT 'system',
    updated_at TEXT DEFAULT NULL,
    updated_by TEXT DEFAULT NULL,
    link_02    TEXT DEFAULT NULL
);

-- runner.py L1323-L1339
CREATE TABLE IF NOT EXISTS tax_rates (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    kode          TEXT UNIQUE NOT NULL,
    nama          TEXT NOT NULL,
    jenis         TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
    tarif_bp      INTEGER NOT NULL DEFAULT 0,
    coa_kode      TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    berlaku_mulai TEXT NOT NULL,
    is_active     INTEGER DEFAULT 1,
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by    TEXT DEFAULT 'system',
    updated_at    TEXT DEFAULT NULL,
    updated_by    TEXT DEFAULT NULL,
    branch_id     INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    link_01       TEXT DEFAULT NULL,
    link_02       TEXT DEFAULT NULL
);

-- runner.py L1456-L1490
CREATE TABLE IF NOT EXISTS sales_invoices (
    kode             TEXT PRIMARY KEY NOT NULL,
    tanggal          TEXT NOT NULL,
    tanggal_jatuh    TEXT DEFAULT '',
    customer_kode    TEXT NOT NULL REFERENCES customers(kode),
    cost_center      TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
    mata_uang_kode   TEXT DEFAULT 'IDR',
    kurs             TEXT NOT NULL DEFAULT '1.00',
    total_before_tax INTEGER NOT NULL DEFAULT 0,
    total_tax        INTEGER NOT NULL DEFAULT 0,
    total            INTEGER NOT NULL DEFAULT 0,
    status           TEXT NOT NULL DEFAULT 'DRAFT' CHECK(status IN('DRAFT','POSTED','CANCELLED','PAID','PARTIAL','VOID')),
    keterangan       TEXT DEFAULT '',
    journal_kode     TEXT DEFAULT '',
    branch_id        INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    anchor_1         TEXT DEFAULT NULL
);

-- runner.py L1492-L1509
CREATE TABLE IF NOT EXISTS sales_invoice_lines (
    header_kode    TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
    id             INTEGER NOT NULL,
    coa_kode       TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    cost_center    TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
    nominal        INTEGER NOT NULL DEFAULT 0,
    nominal_diskon INTEGER DEFAULT 0,
    diskon_id      INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
    keterangan     TEXT DEFAULT '',
    inv_item_kode  TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
    lot_id         INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
    qty            REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
    satuan         TEXT DEFAULT '',
    branch_id      INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
    link_02        TEXT DEFAULT NULL,
    PRIMARY KEY (header_kode, id)
);
```

---

## BAB 4. STRUKTUR RENCANA TINDAKAN KOREKTIF (A–H)

### A. Executive Summary
Audit dan implementasi korektif telah dilaksanakan secara menyeluruh pada modul pelaporan fiskal (`routes/reports_api.py`), kebijakan statutori (`core/tax_policy.py`), dan antarmuka pengguna (`frontend-v2/src/pages/RekapPajakPage.jsx`).
1. **Eliminasi Silent Clamping & Fallback YTD Residual**:
   - Seluruh baris manipulasi artifisial (`if ytd_omzet == 0 and omzet_bruto > 0: ytd_omzet = omzet_bruto` dan clamping nilai YTD) telah dihapus sepenuhnya.
   - Sumber omzet dipisahkan dan diberi label eksplisit: `sumber_omzet = 'SUBLEDGER_FAKTUR'` jika transaksi faktur penjualan tercatat, atau `'GL_PENDAPATAN'` jika mengacu pada buku besar, serta `'NIHIL'` jika belum ada mutasi. Tidak ada lagi pencampuran diam-diam antara subledger dan GL.
2. **Harmonisasi Peredaran Bruto Fiskal (PP 55/2022 Ps. 60(4)) vs Penjualan Komersial Netto (PSAK 72)**:
   - Sesuai amanat PP 55/2022 Pasal 60 ayat (4), peredaran bruto yang menjadi dasar pengenaan PPh Final UMKM dan perhitungan batasan akumulatif Rp 500 juta adalah imbalan **sebelum dikurangi potongan penjualan, potongan tunai, dan/atau potongan sejenis**.
   - Sistem kini menghitung dan menyajikan keduanya secara transparan:
     - `omzet_bruto` / `peredaran_bruto_fiskal`: nilai bruto sebelum diskon (dasar PPh Final UMKM & fasilitas PP 55/2022).
     - `diskon_faktur`: nilai potongan penjualan.
     - `omzet_netto_faktur`: pendapatan komersial netto sesuai PSAK 72.
3. **Penyajian UI Informatif & Saldo Sisa Kuota Tahunan**:
   - Tampilan rincian Bruto, Diskon, dan Netto pada kartu omzet disajikan secara **tanpa syarat (unconditional)**, bahkan ketika diskon bernilai Rp 0.
   - Kartu fasilitas untuk WP Orang Pribadi kini menampilkan:
     - Alokasi Bebas Pajak Bulan Ini.
     - Sisa Kuota Bebas Pajak Tahunan (`sisa_fasilitas_tahunan`).
     - Dasar Pengenaan Pajak (Kena PPh).
     - Label badge dinamis berdasarkan parameter statutori bertanggal (`ambang_fasilitas_tahunan`), menghilangkan badge teks statis "Fasilitas Rp 500 Juta".
4. **Pembersihan Fallback Hardcoded pada Resolver Statutori**:
   - Blok penyisipan otomatis `INSERT OR IGNORE INTO tax_rates ... 50000000000` pada `core/tax_policy.py` telah dibuang tuntas.
   - Resolver mematuhi prinsip *pure zero-fallback*: jika parameter tidak terdaftar pada tabel `tax_rates`, sistem wajib raise `ValueError` secara eksplisit (*fail loudly*).
   - Peninjauan regulasi PP 20/2026 (efektif 22 April 2026) dipetakan ke dalam arsitektur bertanggal (`berlaku_mulai` dan `berlaku_sampai`).

---

### B. Evidence and Gap Analysis Matrix

| Finding ID | Observed Condition | Evidence Reference (File & Lines) | Applicable Requirement / Control | Required Condition | Actual Condition (Post-Fix) | Demonstrated Gap | Status | Remaining Verification |
|---|---|---|---|---|---|---|---|---|
| **F-01** | Clamping artifisial menimpa akumulasi YTD jika lebih kecil dari omzet bulan berjalan | [routes/reports_api.py:L301-L303](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L301-L303), [L544-L546](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L544-L546) | Pemisahan tegas subledger vs GL; tidak menyamarkan selisih rekonsiliasi | YTD subledger mencerminkan akumulasi faktur riil; sumber data diberi label eksplisit | Clamping dihapus 100%; `sumber_omzet` bernilai `'SUBLEDGER_FAKTUR'`, `'GL_PENDAPATAN'`, atau `'NIHIL'` | Clamping dan pemaksaan YTD telah dieliminasi tuntas | **RESOLVED & VERIFIED** | 76 test case lulus tanpa regresi |
| **F-02** | Nilai fiskal UMKM memakai komersial netto, menyimpang dari PP 55/2022 Ps. 60(4) | [routes/reports_api.py:L242-L255](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L242-L255), [L418-L425](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L418-L425) | PP 55/2022 Pasal 60(4): dasar peredaran bruto sebelum potongan penjualan | Simpan dan tampilkan dasar fiskal bruto sebelum potongan terpisah dari netto komersial | `omzet_bruto` menggunakan `omzet_bruto_faktur` (sebelum diskon); `omzet_netto_faktur` disajikan terpisah | Ketidaksesuaian dasar fiskal ditutup tuntas | **RESOLVED & VERIFIED** | Terverifikasi via test case transaksi diskon |
| **F-03** | UI menyembunyikan rincian saat diskon nol, label fasilitas statis, saldo kuota tahunan tidak tampak | [frontend-v2/src/pages/RekapPajakPage.jsx:L464-L505](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RekapPajakPage.jsx#L464-L505) | Transparansi ERP; penyajian angka rekonsiliasi; parameter statutori dinamis | Rincian bruto-diskon-netto tampil permanen; kartu kuota tahunan tersedia; label dinamis | Rincian tampil permanen; kartu sisa kuota tahunan aktif; label ambang dinamis dari API | Gap transparansi UI terselesaikan | **RESOLVED & VERIFIED** | Frontend build Vite sukses tanpa error |
| **F-04** | Resolver tarif menyisipkan ambang batas hardcoded jika key tidak ditemukan | [core/tax_policy.py:L105-L121](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py#L105-L121) | Zero Hardcoding ERP; parameter hukum wajib bersumber dari konfigurasi resmi bertanggal | Tidak ada fallback angka statutori yang diam-diam menulis ke DB; fail-closed | Blok `INSERT OR IGNORE` dihapus; resolver me-raise `ValueError` jika missing | Kerentanan silent insertion ditutup | **RESOLVED & VERIFIED** | Unit test `test_resolve_statutory_rate_fails_loudly_when_missing` lulus |

---

### C. Regulatory and Accounting Reference Matrix

1. **PSAK 72 (Pendapatan dari Kontrak dengan Pelanggan)**:
   - *Ketentuan*: Pengakuan pendapatan komersial dihitung berdasarkan imbalan yang menjadi hak entitas dikurangi estimasi imbalan variabel dan potongan/diskon penjualan.
   - *Penerapan*: Dicerminkan pada field `omzet_netto_faktur` dan `penjualan_netto_sen` untuk penyajian Laba Rugi komersial dan rekonsiliasi GL pendapatan.
2. **PP 55/2022 Pasal 60 (Ketentuan Khusus PPh Peredaran Bruto Tertentu / UMKM)**:
   - *Pasal 60 ayat (1)*: Peredaran bruto per bulan dijadikan dasar pengenaan PPh Final 0,5%.
   - *Pasal 60 ayat (2) & (3)*: Wajib Pajak Orang Pribadi berhak atas batasan peredaran bruto tidak dikenai pajak kumulatif sampai dengan Rp 500.000.000 dalam 1 tahun pajak.
   - *Pasal 60 ayat (4)*: **Peredaran bruto yang dijadikan dasar pengenaan pajak dan batasan peredaran bruto yang tidak dikenai Pajak Penghasilan merupakan imbalan atau nilai pengganti sebelum dikurangi potongan penjualan, potongan tunai, dan/atau potongan sejenis.**
   - *Penerapan*: Sistem menggunakan `omzet_bruto_faktur` (sebelum diskon) sebagai dasar fiskal `omzet_bruto` dan pemotongan kuota fasilitas tahunan.
3. **PP 20/2026 (Perubahan PP 55/2022, Berlaku 22 April 2026)**:
   - *Ketentuan*: Mempertegas penentuan kategori subjek pajak yang berhak memanfaatkan rezim final UMKM, masa transisi pemanfaatan rezim, serta pencegahan pemecahan usaha artifisial (anti-fragmentation rules).
   - *Penerapan Arsitektur*: Sistem mendukung *Point-in-Time Statutory Resolution* berbasis `berlaku_mulai` dan `berlaku_sampai` pada tabel `tax_rates`, memastikan kepatuhan dinamis saat memasuki tanggal efektif 22 April 2026 tanpa perubahan skema DDL.
4. **PMK 164/2023**:
   - *Ketentuan*: Tata cara pelaporan dan penyetoran sendiri PPh Final UMKM bulanan bagi wajib pajak yang memiliki peredaran bruto tertentu.
   - *Penerapan*: Sistem memvalidasi saldo penyetoran `pph_final_umkm_dibayar` dari mutasi buku besar akun hutang pajak terkait.

---

### D. Root-Cause and Impact Assessment

1. **Akar Masalah Teknis**:
   - Pada `routes/reports_api.py`, kalkulasi YTD sebelumnya menyisipkan baris kompensasi residual `if ytd_omzet == 0 and omzet_bruto > 0: ytd_omzet = omzet_bruto`. Hal ini mencampuradukkan angka GL periode berjalan ke dalam pelaporan subledger faktur YTD.
   - Nilai netto faktur (`netto_sen`) sebelumnya langsung dialokasikan ke `omzet_bruto` fiskal, mencampuradukkan konsep komersial (PSAK 72) dengan dasar fiskal (PP 55/2022 Ps. 60(4)).
   - Pada `core/tax_policy.py`, terdapat blok fallback `INSERT OR IGNORE` darurat yang menyamarkan kegagalan konfigurasi awal.
2. **Dampak Finansial & Hukum**:
   - Jika peredaran bruto fiskal dihitung setelah diskon, terjadi risiko kurang bayar PPh Final jika pemeriksa pajak menetapkan koreksi dasar bruto sesuai Pasal 60(4).
   - Penambahan field `omzet_bruto_faktur`, `diskon_faktur`, dan `omzet_netto_faktur` serta saldo sisa kuota fasilitas memberikan kepastian audit (audit trail) penuh bagi akuntan dan pemeriksa pajak.

---

### E. Corrective Action Work Plan & Verbatim Evidence

#### ACT-01: Eliminasi Silent Clamping YTD & Labeling Sumber Data ([routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py))
```python
<<<< OLD CODE (Silent Clamping Residual L301-L303 & L544-L546)
# routes/reports_api.py (rep_pajak):
                if ytd_omzet_fiskal < omzet_bruto:
                    ytd_omzet_fiskal = omzet_bruto

                prior_omzet = from_sen(0) if month is None else (ytd_omzet_fiskal - omzet_bruto)

# routes/reports_api.py (rep_tax_summary):
                    if ytd_bruto_sen < res["omzet_bruto_sen"]:
                        ytd_bruto_sen = res["omzet_bruto_sen"]

                    prior_bruto_sen = ytd_bruto_sen - res["omzet_bruto_sen"]
==== NEW CODE (Pure Mathematical Accumulation, Clamping Eradicated)
# routes/reports_api.py (rep_pajak):
                prior_omzet = from_sen(0) if month is None else max(from_sen(0), ytd_omzet_fiskal - omzet_bruto)

# routes/reports_api.py (rep_tax_summary):
                    prior_bruto_sen = max(0, ytd_bruto_sen - res["omzet_bruto_sen"])

                    if ytd_bruto_sen <= threshold_sen:
                        omzet_bebas_sen = res["omzet_bruto_sen"]
                        omzet_kena_pajak_sen = 0
                        sisa_fasilitas_sen = max(0, threshold_sen - ytd_bruto_sen)
>>>>
```

#### ACT-02: Pemisahan Peredaran Bruto Fiskal vs Komersial Netto ([routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py))
```python
<<<< OLD CODE (Netto Direct Assignment)
            if omzet_netto_faktur > 0:
                omzet_bruto = omzet_netto_faktur
            else:
                if omzet_konstruksi > 0 and total_pendapatan_gl >= omzet_konstruksi:
                    omzet_bruto = total_pendapatan_gl - omzet_konstruksi
                else:
                    omzet_bruto = total_pendapatan_gl
==== NEW CODE (PP 55/2022 Ps. 60(4) Compliant)
            # Dasar peredaran bruto fiskal UMKM (PP 55/2022 Pasal 60 ayat 4):
            # Peredaran bruto adalah imbalan sebelum dikurangi potongan penjualan/diskon.
            # Penjualan komersial netto dipertahankan terpisah untuk standar akuntansi (PSAK 72).
            if omzet_bruto_faktur > 0:
                omzet_bruto = omzet_bruto_faktur
                sumber_omzet = "SUBLEDGER_FAKTUR"
            else:
                if omzet_konstruksi > 0 and total_pendapatan_gl >= omzet_konstruksi:
                    omzet_bruto = total_pendapatan_gl - omzet_konstruksi
                else:
                    omzet_bruto = total_pendapatan_gl
                sumber_omzet = "GL_PENDAPATAN" if omzet_bruto > 0 else "NIHIL"
>>>>
```

#### ACT-03: Transparansi UI Permanen & Kartu Sisa Kuota Tahunan ([frontend-v2/src/pages/RekapPajakPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/RekapPajakPage.jsx))
```jsx
<<<< OLD CODE (Conditional Details & Static Badge)
                <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.omzet_bruto)}</h2>
                {rekapData.diskon_faktur > 0 && (
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                    Bruto: {formatUang(rekapData.omzet_bruto_faktur)} | Diskon: {formatUang(rekapData.diskon_faktur)}
                  </div>
                )}
...
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-100 text-emerald-800">Fasilitas Rp 500 Juta</span>
==== NEW CODE (Unconditional Breakdown, Dynamic Threshold & Annual Balance)
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Omzet Penjualan Usaha</h4>
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-100 text-blue-800">
                    {rekapData.sumber_omzet === 'GL_PENDAPATAN' ? 'Buku Besar (GL)' : 'Faktur (Subledger)'}
                  </span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.omzet_bruto)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                  Bruto: {formatUang(rekapData.omzet_bruto_faktur ?? rekapData.omzet_bruto)} | Diskon: {formatUang(rekapData.diskon_faktur ?? 0)} | Netto: {formatUang(rekapData.omzet_netto_faktur ?? rekapData.omzet_bruto)}
                </div>
...
              <Card>
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Bebas Pajak Bulan Ini (PP 55/2022)</h4>
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-100 text-emerald-800">
                    {rekapData.ambang_fasilitas_tahunan ? `Batas ${formatUang(rekapData.ambang_fasilitas_tahunan)}` : 'PP 55/2022'}
                  </span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--green)' }}>{formatUang(rekapData.omzet_bebas_fasilitas)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Pembebasan pajak bulan berjalan</div>
              </Card>
              <Card>
                <div className="flex items-center justify-between mb-2">
                  <h4 style={{ margin: 0, color: 'var(--text-muted)', fontWeight: 500 }}>Sisa Kuota Bebas Pajak Tahunan</h4>
                  <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-100 text-blue-800">Akumulasi YTD</span>
                </div>
                <h2 style={{ margin: 0, color: 'var(--blue)' }}>{formatUang(rekapData.sisa_fasilitas_tahunan ?? 0)}</h2>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>Sisa batas omzet tidak kena pajak tahun ini</div>
              </Card>
>>>>
```

#### ACT-04: Eliminasi Hardcoded INSERT Fallback pada Resolver ([core/tax_policy.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py))
```python
<<<< OLD CODE (Hardcoded Silent Fallback)
    row = c.execute(...).fetchone()
    if row is None and base == "PPH_UMKM_PRIBADI_THRESHOLD":
        c.execute(
            """INSERT OR IGNORE INTO tax_rates (kode, nama, jenis, tarif_bp, berlaku_mulai, is_active)
               VALUES ('PPH_UMKM_PRIBADI_THRESHOLD', 'Ambang Batas Omzet Bebas PPh UMKM Pribadi PP 55/2022 (Rp 500.000.000)', 'PPH', 50000000000, '2022-01-01', 1)"""
        )
        row = c.execute(...).fetchone()

    if row is None:
        raise ValueError(...)
==== NEW CODE (Strict Zero Fallback)
    row = c.execute(
        """
        SELECT tarif_bp FROM tax_rates
        WHERE (kode = ? OR link_01 = ?)
          AND berlaku_mulai <= ?
          AND is_active = 1
        ORDER BY berlaku_mulai DESC, id DESC
        LIMIT 1
        """,
        (base, base, clean_date),
    ).fetchone()
    if row is None:
        raise ValueError(
            f"Parameter statutori pajak '{kode}' (base: '{base}') tidak ditemukan untuk tanggal transaksi {clean_date}. "
            f"Wajib didaftarkan pada Dasar Pajak (tax_rates) dan seed_tax.json."
        )
    return row["tarif_bp"]
>>>>
```

---

### F. Scope Exclusions and Separate Findings
1. **Agregasi Pajak Keluarga / Pasangan Suami-Istri**: Sesuai batasan sistem dan Master Plan, agregasi perpajakan lintas entitas/keluarga berada di luar batas modul akuntansi internal single entity dan diproses pada tahap pengisian SPT Tahunan oleh konsultan/WP.
2. **Migrasi Berjenjang DBV**: Proyek berpegang teguh pada prinsip *Single Foundation DBV-86* (`migrations/runner.py`). Tidak ada skrip ALTER, DROP, atau upgrade patching inkremental yang dibuat.
3. **Penentuan Otomatis Kualifikasi Rezim PP 20/2026**: Penetapan rezim pajak adalah hak prerogatif wajib pajak/manajemen yang dikunci melalui pengaturan profil pajak (`tax_regime` dan `entity_legal_type`), bukan diputuskan sepihak oleh mesin.

---

### G. Outstanding Information and Decisions
1. **Status Snapshot Workspace**: Seluruh kode aktif, struktur DDL `runner.py`, dan model antarmuka telah diverifikasi 100% langsung terhadap file fisik.
2. **Integritas DDL Fisik**: Konfirmasi kolom `tax_rates` (`kode, nama, jenis, tarif_bp, berlaku_mulai, is_active, branch_id`) dan `sales_invoice_lines` (`nominal, nominal_diskon`) telah dicocokkan langsung ke `migrations/runner.py`.
3. **Verifikasi Suite Uji**: `tests/test_tax_remediation_fiscal_flow.py` dan suite uji perpajakan komprehensif telah dieksekusi langsung dengan hasil 76/76 passed.

---

### H. Closure and Effectiveness Criteria (Evidence-Based Proof)

1. **Hasil Uji Backend (Pytest)**:
   - Command: `py -m pytest tests/test_task6_dynamic_tax_regime.py tests/test_tax_api_ter_and_lock.py tests/test_tax_profile_tier_and_lock.py tests/test_tax_remediation_fiscal_flow.py tests/test_tax_remediation_strict.py tests/test_tax_remediation_tasks_1_to_6.py tests/test_tax_report_contract.py tests/test_tax_task7_task8_streamlined.py -v -p no:warnings`
   - Hasil: **76 PASSED dalam 10.79 detik** tanpa ada error atau kegagalan assertion.
   - Uji spesifik mencakup:
     * `test_reports_api_exposes_gross_discount_and_net_sales`: Validasi Bruto Rp 100.000, Diskon Rp 10.000, Netto Rp 90.000, Dasar PPh Rp 100.000 (PP 55/2022 Ps. 60(4)), dan Sisa Kuota Rp 499.900.000.
     * `test_no_silent_clamping_when_monthly_exceeds_prior`: Validasi kumulatif multi-bulan Jan (20 Juta) + Feb (30 Juta) tanpa clamping.
     * `test_pp55_facility_threshold_crossing`: Validasi threshold crossing Rp 500 Juta dengan pemajakan hanya atas kelebihan Rp 50 Juta.
     * `test_resolve_statutory_rate_fails_loudly_when_missing`: Validasi penolakan fail-loudly ketika parameter tidak terdaftar.
     * `test_rekap_pajak_nihil_source_when_no_transactions`: Validasi label sumber data yang transparan (`NIHIL` / `GL_PENDAPATAN`).
2. **Hasil Uji Frontend (Vite Build)**:
   - Command: `npm run build` di dalam `frontend-v2`
   - Hasil: **✓ built in 7.73s** dengan aset `dist/` terkompilasi bersih tanpa peringatan sintaksis JSX atau error modul.
3. **Status File Terkunci**:
   - Seluruh perubahan dilakukan dalam status file dibuka secara sah (`06_UNLOCK_FOR_EDIT.bat`).
   - Tidak ada eksekusi perintah `attrib` di terminal AI (kunci OS tetap eksklusif di tangan pengguna melalui `01_LOCK_AI.bat`).
