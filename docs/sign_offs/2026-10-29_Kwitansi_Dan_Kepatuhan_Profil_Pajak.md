### 2026-10-29 - Perbaikan Modul Kwitansi dan Kepatuhan Profil Pajak Perusahaan

### 1. Alasan & Latar Belakang
Modul Kwitansi (Termin Kontraktor Proyek `SAL-04` dan Uang Muka Pelanggan `SAL-DP`) memiliki beberapa celah kepatuhan dan audit trail finansial:
1. **Drift Evaluasi Temporal PKP di Frontend (`ContractorBillingPage.jsx`):** Pengecekan status PKP tidak memperhitungkan tanggal pencabutan (`pkp_revoked_date`) dan mengevaluasi `!pkpEffectiveDate` sebagai valid, sehingga membuka celah input termin ber-PPN yang berujung penolakan HTTP 400 di backend.
2. **Validasi NPWP Pelanggan Pasif:** Frontend hanya menampilkan banner kuning tanpa memblokir form draf termin saat PPN aktif dan pelanggan tidak memiliki NPWP/NIK valid.
3. **Pelanggaran Doktrin Audit Trail Reversal pada VOID (`contractor_billing_api.py`):** Pembatalan (VOID) kwitansi termin mengeksekusi `DELETE FROM tax_ledger_entries`, melanggar aturan ERP non-delete finansial dan melenyapkan rekam jejak subledger pajak.
4. **Ketiadaan Rincian Pajak pada Kwitansi Uang Muka (`customer_dp_print_api.py`):** Konteks cetak resmi kwitansi DP tidak membaca `link_02`, sehingga komponen DPP, PPN Keluaran, dan potongan PPh tidak tercetak.
5. **Drift Ekstraksi Moneter pada Konteks Cetak Termin (`contractor_billing_api.py`):** Baris bruto nilai prestasi pada kwitansi termin mengambil nilai `total_before_tax` (yang merupakan DPP setelah potongan DP) alih-alih nilai bruto fisik kontrak sebenarnya.
6. **Residu DELETE Fisik pada Pembatalan Subledger Pajak Pemotongan DP & Uang Muka:** Terdapat eksekusi `DELETE FROM tax_ledger_entries` saat kwitansi termin di-void (`modul_sumber = 'customer_dp_apply'`) dan saat uang muka di-void di `customer_dp_api.py`, yang melanggar aturan ERP zero-delete.
7. **Drift Evaluasi Temporal PKP & Ketiadaan Input PPh di UI Uang Muka Pelanggan (`CustomerDownPaymentsPage.jsx`):** Pengecekan status PKP pada modul DP hanya memeriksa `status_pkp == '1'` tanpa mengevaluasi interval PMK 164/2023, serta form UI belum memiliki kotak isian pemotongan PPh.

---

### 2. Logika Sistem
1. **PMK 164/2023 Interval Evaluator:** Frontend menyelaraskan evaluasi temporal interval setengah terbuka `[pkp_effective_date, pkp_revoked_date)` persis dengan helper backend `core/settings.py::is_pkp_effective_for_date`. Form memblokir pengajuan ber-PPN secara *fail-closed* jika profil perusahaan belum PKP, belum mengisi tanggal pengukuhan, atau tanggal transaksi berada di luar rentang efektif PKP.
2. **Fail-Closed Tax Identity Enforcement:** Form termin memvalidasi keberadaan NPWP/NIK pelanggan (minimal 15 digit non-zero) sebelum draf ber-PPN dikirim ke API backend.
3. **Doktrin Audit Trail Reversal:** Saat kwitansi termin atau pencairan retensi dibatalkan (VOID), baris fisik `tax_ledger_entries` tidak dihapus. Sebaliknya, entri pembalik resmi (`REV-{kode}`) dicatat dengan nominal DPP dan PPN negatif (`allow_offset=True`), bertaut ke nomor jurnal pembalik GL (`rev_jnl_kode`) dan referensi audit `link_02`.
4. **PSAK 72 Tax Breakdown pada Kwitansi DP:** Konteks cetak `routes/customer_dp_print_api.py` mengekstrak metadata `link_02` dari `payment_in_header` untuk merinci DPP, PPN Keluaran, dan potongan PPh secara transparan pada dokumen cetak PDF/HTML.
5. **Veracity of Physical Contract Gross:** Fungsi `_build_receipt_context` memprioritaskan `calc.get("bruto_prestasi_sen")` sebagai sumber nilai bruto fisik prestasi borongan kontraktor.
6. **Zero-Delete Audit Trail pada Seluruh Subledger Pajak:** Seluruh perintah `DELETE FROM tax_ledger_entries` dihilangkan. Baik pembatalan termin (termasuk offset pemotongan DP `customer_dp_apply`) maupun pembatalan uang muka (`customer_dp`, `customer_dp_wht`) menggunakan entri pembalik `REV-...` bertanda offset negatif (`allow_offset=True`).
7. **Sinkronisasi UI Uang Muka Pelanggan & Form Pemotongan PPh:** `CustomerDownPaymentsPage.jsx` menyelaraskan evaluasi temporal PKP PMK 164/2023 `[pkp_effective_date, pkp_revoked_date)` serta menyediakan form pemotongan PPh (PPh 23, PPh Final Konstruksi, PPh Final UMKM) dan nomor bukti potong.

---

### 3. Perbandingan (Old vs New)

#### A. Ekstraksi Bruto Konteks Cetak Termin (`routes/contractor_billing_api.py`)
```python
# OLD: Mengambil total_before_tax (DPP setelah potongan DP) terlebih dahulu
total_sen = int(inv_row.get("total") or 0)
bruto_sen = int(inv_row.get("total_before_tax") or calc.get("bruto_prestasi_sen") or total_sen)

# NEW: Memprioritaskan nilai bruto prestasi fisik kalkulator
total_sen = int(inv_row.get("total") or 0)
bruto_sen = int(calc.get("bruto_prestasi_sen") or inv_row.get("total_before_tax") or total_sen)
```

#### B. Audit Trail Reversal pada Pembatalan VOID Kwitansi Termin (`routes/contractor_billing_api.py`)
```python
# OLD: Menghapus baris fisik subledger pajak
c.execute(
    "DELETE FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing'",
    (kode,),
)

# NEW: Mencatat entri pembalik resmi ber-allow_offset negatif, menjaga keutuhan baris asli, dan idempotensi anti-double reversal
existing_tax_entries = rows(c.execute(
    "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing' AND tax_nominal_sen > 0 AND (no_dokumen NOT LIKE 'REV-%')",
    (kode,)
).fetchall())
for te in existing_tax_entries:
    record_tax_ledger_entry(c, {
        "no_dokumen": f"REV-{kode}",
        "modul_sumber": "contractor_billing_void",
        "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
        "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
        "dpp_sen": -int(te["dpp_sen"]),
        "tarif_bps": int(te["tarif_bps"]),
        "tax_nominal_sen": -int(te["tax_nominal_sen"]),
        "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
        "branch_id": branch_id,
        "journal_kode": rev_jnl_kode,
        "link_01": rev_jnl_kode,
        "link_02": json.dumps({"reversal_of_doc": kode, "original_tax_entry_id": te["id"]}),
    }, allow_offset=True)
```

#### C. Konteks Cetak Kwitansi Uang Muka (`routes/customer_dp_print_api.py`)
```python
# OLD: Mengabaikan link_02 dan hanya menyajikan total nominal
totals = [
    {"label": "Total Tagihan Uang Muka" if is_proforma else "Total Diterima", "value": total_sen, "kind": "money"},
]
if not is_proforma:
    totals.append({"label": "Sisa Belum Dialokasikan", "value": sisa_sen, "kind": "money"})

# NEW: Membaca metadata link_02 untuk menyajikan DPP, PPN, dan potongan PPh
link_02_raw = pmt.get("link_02") or "{}"
try:
    dp_meta = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
except Exception:
    dp_meta = {}

dpp_sen = int(dp_meta.get("dpp_sen") or total_sen)
ppn_sen = int(dp_meta.get("ppn_sen") or 0)
potongan_pph_sen = int(dp_meta.get("potongan_pph_sen") or 0)
pph_jenis = dp_meta.get("pph_jenis") or ""
no_bupot = dp_meta.get("no_bukti_potong") or ""

if no_bupot:
    metadata.append({"label": "No. Bukti Potong PPh", "value": no_bupot})

totals = []
if ppn_sen > 0:
    totals.append({"label": "Dasar Pengenaan Pajak (DPP)", "value": dpp_sen, "kind": "money"})
    totals.append({"label": "PPN Keluaran", "value": ppn_sen, "kind": "money"})
totals.append({"label": "Total Tagihan Uang Muka" if is_proforma else "Total Uang Muka (Gross)", "value": total_sen, "kind": "money"})
if potongan_pph_sen > 0:
    totals.append({"label": f"Potongan {pph_jenis}" if pph_jenis else "Potongan PPh", "value": -potongan_pph_sen, "kind": "money"})
    totals.append({"label": "Total Kas/Bank Diterima (Net)", "value": total_sen - potongan_pph_sen, "kind": "money"})
if not is_proforma:
    totals.append({"label": "Sisa Belum Dialokasikan", "value": sisa_sen, "kind": "money"})
```

#### D. Evaluasi Temporal PKP & Validasi NPWP (`frontend-v2/src/pages/ContractorBillingPage.jsx`)
```javascript
// OLD: Mengabaikan pkp_revoked_date dan menganggap valid jika pkpEffectiveDate kosong
const isPkp = String(settings?.status_pkp || '0').trim() === '1';
const pkpEffectiveDate = settings?.pkp_effective_date || '';
const isPkpDateValid = !pkpEffectiveDate || !tanggal || tanggal >= pkpEffectiveDate;
const canApplyPpn = isPkp && isPkpDateValid;

// NEW: Evaluasi interval penuh PMK 164/2023 [pkp_effective_date, pkp_revoked_date)
const isPkp = String(settings?.status_pkp || '0').trim() === '1';
const pkpEffectiveDate = settings?.pkp_effective_date || '';
const pkpRevokedDate = settings?.pkp_revoked_date || '';

const isPkpIntervalValid = (() => {
  if (!isPkp) return false;
  if (!pkpEffectiveDate) return false; // Fail-closed: Wajib ada tanggal pengukuhan
  if (!tanggal) return false;
  const tStr = String(tanggal).slice(0, 10);
  const effStr = String(pkpEffectiveDate).slice(0, 10);
  if (tStr < effStr) return false;
  if (pkpRevokedDate) {
    const revStr = String(pkpRevokedDate).slice(0, 10);
    if (tStr >= revStr) return false;
  }
  return true;
})();

const isPkpDateValid = isPkpIntervalValid;
const canApplyPpn = isPkp && isPkpIntervalValid;

// Validasi fail-closed NPWP pelanggan pada handleSubmitDraft
if (ppnEnabled) {
  // ... validasi status_pkp, pkp_effective_date, pkp_revoked_date ...
  const rawNpwp = String(projectCtx?.customer?.npwp || '').replace(/\D/g, '');
  if (!rawNpwp || rawNpwp.length < 15 || /^0+$/.test(rawNpwp)) {
    toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan tagihan termin ber-PPN.', 'error');
    return;
  }
}
```

#### E. Sinkronisasi Modal Pencairan Retensi (`frontend-v2/src/pages/ContractorBillingPage.jsx`)
```javascript
// Evaluasi interval PMK 164/2023 untuk pencairan retensi:
const isRetentionPkpIntervalValid = (() => {
  if (!isPkp) return false;
  if (!pkpEffectiveDate) return false;
  if (!retentionTanggal) return false;
  const tStr = String(retentionTanggal).slice(0, 10);
  const effStr = String(pkpEffectiveDate).slice(0, 10);
  if (tStr < effStr) return false;
  if (pkpRevokedDate) {
    const revStr = String(pkpRevokedDate).slice(0, 10);
    if (tStr >= revStr) return false;
  }
  return true;
})();

// Fail-closed enforcement pada handleConfirmClaimRetention
if (retentionPpnEnabled) {
  if (!isPkp) {
    toast('Perusahaan belum terdaftar PKP di Pengaturan.', 'error');
    return;
  }
  if (!pkpEffectiveDate) {
    toast('Perusahaan terdaftar PKP namun tanggal pengukuhan (pkp_effective_date) belum diisi pada Pengaturan Profil.', 'error');
    return;
  }
  if (retentionTanggal < pkpEffectiveDate) {
    toast(`Tanggal penagihan retensi (${retentionTanggal}) mendahului tanggal pengukuhan PKP (${pkpEffectiveDate}). PPN tidak dapat dipungut.`, 'error');
    return;
  }
  if (pkpRevokedDate && retentionTanggal >= pkpRevokedDate) {
    toast(`Tanggal penagihan retensi (${retentionTanggal}) berada pada atau setelah tanggal pencabutan PKP (${pkpRevokedDate}). PPN tidak dapat dipungut.`, 'error');
    return;
  }
  const rawRetNpwp = String(selectedRetentionItem?.customer_npwp || '').replace(/\D/g, '');
  if (!rawRetNpwp || rawRetNpwp.length < 15 || /^0+$/.test(rawRetNpwp)) {
    toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan tagihan retensi ber-PPN.', 'error');
    return;
  }
}
```

#### F. Reversal Subledger Pajak Amortisasi DP (`routes/contractor_billing_api.py`)
```python
# OLD: Menghapus baris fisik subledger pajak amortisasi DP
c.execute(
    "DELETE FROM tax_ledger_entries WHERE modul_sumber = 'customer_dp_apply' AND link_01 = ?",
    (kode,),
)

# NEW: Mencatat entri pembalik resmi offset negatif tanpa menghapus data fisik serta proteksi filter REV-%
existing_dp_tax_entries = rows(c.execute(
    "SELECT * FROM tax_ledger_entries WHERE modul_sumber = 'customer_dp_apply' AND link_01 = ? AND (no_dokumen NOT LIKE 'REV-%')",
    (kode,),
).fetchall())
for te in existing_dp_tax_entries:
    record_tax_ledger_entry(c, {
        "no_dokumen": f"REV-{te['no_dokumen']}",
        "modul_sumber": "customer_dp_apply_void",
        "partner_kode": te.get("partner_kode") or inv["customer_kode"] or "",
        "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
        "dpp_sen": -int(te["dpp_sen"]),
        "tarif_bps": int(te["tarif_bps"]),
        "tax_nominal_sen": -int(te["tax_nominal_sen"]),
        "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
        "branch_id": branch_id,
        "journal_kode": rev_jnl_kode,
        "link_01": rev_jnl_kode,
        "link_02": json.dumps({"reversal_of_doc": te["no_dokumen"], "original_tax_entry_id": te["id"], "invoice_kode": kode}),
    }, allow_offset=True)
```

#### G. Reversal Subledger Pajak Uang Muka (`routes/customer_dp_api.py`)
```python
# OLD: Menghapus baris fisik subledger pajak saat DP di-void atau menautkan jurnal lama yang batal
c.execute(
    "DELETE FROM tax_ledger_entries WHERE (no_dokumen = ? OR link_01 = ? OR link_02 LIKE ?) AND modul_sumber IN ('customer_dp', 'customer_dp_wht', 'customer_dp_apply')",
    (dp_kode, dp_kode, f'%"dp_kode": "{dp_kode}"%'),
)

# NEW: Reversal offset resmi atas entri pajak DP bertaut ke jurnal pembalik (REV-...) dan pembersihan dead query
def _void_dp_tax_ledger_reversal(c, dp_kode: str, dp_hdr: dict, current_branch: int, reversal_journal_kode: str = "") -> None:
    existing_tax_entries = rows(c.execute(
        "SELECT * FROM tax_ledger_entries WHERE (no_dokumen = ? OR link_01 = ? OR link_02 LIKE ?) AND modul_sumber IN ('customer_dp', 'customer_dp_wht', 'customer_dp_apply') AND tax_nominal_sen != 0 AND (no_dokumen IS NULL OR no_dokumen NOT LIKE 'REV-%')",
        (dp_kode, dp_kode, f'%"dp_kode": "{dp_kode}"%'),
    ).fetchall())
    target_jnl = reversal_journal_kode or dp_hdr.get("journal_kode") or ""
    for te in existing_tax_entries:
        record_tax_ledger_entry(c, {
            "no_dokumen": f"REV-{te['no_dokumen']}",
            "modul_sumber": f"{te.get('modul_sumber', 'customer_dp')}_void",
            "partner_kode": te.get("partner_kode") or dp_hdr.get("customer_kode") or "",
            "npwp_saat_transaksi": te.get("npwp_saat_transaksi") or "",
            "dpp_sen": -int(te["dpp_sen"]),
            "tarif_bps": int(te["tarif_bps"]),
            "tax_nominal_sen": -int(te["tax_nominal_sen"]),
            "tax_jenis_kode": te.get("tax_jenis_kode") or "PPN",
            "branch_id": current_branch,
            "journal_kode": target_jnl,
            "link_01": target_jnl,
            "link_02": json.dumps({"reversal_of_doc": te["no_dokumen"], "original_tax_entry_id": te["id"]}),
        }, allow_offset=True)
```

#### H. PMK 164/2023, Auto-Clear State & Input Potongan PPh (`frontend-v2/src/pages/CustomerDownPaymentsPage.jsx`)
```javascript
// NEW: Sinkronisasi evaluasi interval PMK 164/2023 dan auto-clear DPP
const canApplyPpn = isPkp && isPkpIntervalValid;

useEffect(() => {
  if (!canApplyPpn && form.dpp !== '') {
    setForm((p) => ({ ...p, dpp: '' }));
  }
}, [canApplyPpn, form.dpp]);

// Auto-clear pada dropdown pph_jenis
<select
  value={form.pph_jenis || ''}
  onChange={(e) => {
    const val = e.target.value;
    setForm((p) => ({
      ...p,
      pph_jenis: val,
      ...(val === '' ? { potongan_pph: '', no_bukti_potong: '' } : {})
    }));
  }}
>

// Input PPh pada Modal Konfirmasi Terima Dana (Pengesahan GL)
<select
  value={postForm.pph_jenis || ''}
  onChange={(e) => {
    const val = e.target.value;
    setPostForm((p) => ({
      ...p,
      pph_jenis: val,
      ...(val === '' ? { potongan_pph: '', no_bukti_potong: '' } : {})
    }));
  }}
>
```

---

### 4. Hasil Verifikasi Skrip Uji Regresi
Skrip uji komprehensif mencakup 10 skenario pada `tests/test_kwitansi_tax_profile_compliance.py`:
1. `test_contractor_billing_non_pkp_rejects_ppn`: Menolak PPN saat `status_pkp = '0'` (HTTP 400).
2. `test_contractor_billing_pkp_before_effective_date_rejected`: Menolak transaksi ber-PPN sebelum `pkp_effective_date` (HTTP 400).
3. `test_contractor_billing_pkp_after_revoked_date_rejected`: Menolak transaksi ber-PPN pada/setelah `pkp_revoked_date` (HTTP 400).
4. `test_contractor_billing_pkp_active_valid_post_and_tax_ledger`: Transaksi sah membukukan GL dan saldo PPN di `tax_ledger_entries`.
5. `test_contractor_billing_void_preserves_tax_audit_trail`: Pembatalan termin mencatat reversal `REV-{kode}` offset negatif.
6. `test_kwitansi_dp_print_metadata_renders_tax`: Konteks kwitansi DP menyajikan rincian DPP, PPN Keluaran, dan potongan PPh.
7. `test_contractor_billing_receipt_context_bruto_prestasi`: Konteks cetak termin memprioritaskan nilai bruto prestasi fisik kontrak.
8. `test_retention_claim_and_void_audit_trail`: Pencairan retensi ber-PPN serta reversal audit trail saat klaim retensi di-VOID.
9. `test_contractor_billing_void_preserves_dp_amortization_tax_audit_trail`: Pembatalan termin membalikkan catatan pajak amortisasi DP tanpa physical delete.
10. `test_customer_dp_void_preserves_tax_audit_trail`: Pembatalan Uang Muka membalikkan entri PPN dan PPh tanpa physical delete.

Dan 5 skenario pada `tests/test_customer_dp_tax_withholding.py`:
11. `test_customer_dp_with_pph_final_non_pkp`: DP dengan PPh Final non-PKP.
12. `test_customer_dp_with_ppn_and_pph_pkp`: DP dengan PPN dan PPh pada perusahaan PKP.
13. `test_customer_dp_draft_to_posted_lifecycle`: Siklus dari draf permintaan hingga pengesahan GL.
14. `test_customer_dp_validation_guards`: Validasi batas moneter dan pemotongan PPh.
15. `test_customer_dp_rejects_unrecognized_pph_jenis`: Menolak jenis PPh yang tidak sah.

**Hasil Eksekusi Uji**:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collected 15 items

tests\test_kwitansi_tax_profile_compliance.py ..........                 [ 66%]
tests\test_customer_dp_tax_withholding.py .....                          [100%]

====================== 15 passed, 1048 warnings in 2.45s ======================
```
Semua 15 pengujian otomatis berstatus **100% PASSED (GREEN)**.

---

### II. Cutover Penuh Modul Kwitansi Proyek ke Tabel Mandiri `kwitansi` (DBV-87)

#### 1. Alasan & Latar Belakang
Sebelum edisi arsitektur `DBV-87`, modul penagihan termin proyek konstruksi (**Kwitansi Proyek**) menumpang pada tabel faktur penjualan barang dagang ritel (`sales_invoices` dengan penanda `anchor_1 = 'KWITANSI_TERMIN'`). Hal ini menimbulkan pencemaran domain, ketergantungan pada JSON `link_02` untuk kalkulator progres dan potongan, pelanggaran foreign key `payment_in_lines.sales_invoice_kode` saat memotong uang muka proyek, serta residu duplikasi baris `SUPERSEDED` saat draf disahkan ke Buku Besar (GL).

Pada `DBV-87`, tabel mandiri `kwitansi` telah aktif di database (`migrations/runner.py`), dan cutover penuh pada lapisan backend API (`routes/contractor_billing_api.py`), API uang muka (`routes/customer_dp_api.py`), serta skrip uji regresi telah dieksekusi secara 100% mandiri.

#### 2. Logika Sistem
1. **Isolasi Domain Penuh:** `sales_invoices` dikembalikan murni untuk penjualan barang dagang ritel. Penagihan kontrak proyek (`cost_center REFERENCES cost_centers(kode)`) 100% dikelola di tabel mandiri `kwitansi`.
2. **Kolom Fisik Terstruktur (Zero JSON Reliance):** Seluruh variabel moneter dan persentase konstruksi tersimpan pada kolom fisik bertipe `INTEGER` (satuan sen) dan `REAL`: `nilai_kontrak_sen`, `progres_persen`, `bruto_prestasi_sen`, `dp_mode`, `dp_potongan_persen`, `dp_potongan_sen`, `retensi_enabled`, `retensi_persen`, `retensi_potongan_sen`, `is_retensi_claimed`, `dpp_sen`, `ppn_enabled`, `tarif_bp`, `ppn_sen`, `nominal_tagihan_sen`, dan `nominal_cair_sen`.
3. **Siklus Hidup `DRAFT` (Off-balance Sheet `DFT-KWT-...`) $\rightarrow$ `POSTED` (Pengesahan GL `KWT-...`) $\rightarrow$ `VOID` (Reversal Entry):** Draf usulan tidak membakar nomor resmi dan belum menjurnal GL. Saat posting, draf dipromosikan langsung ke nomor resmi `KWT-...` dengan mencatat kode draf asal di `link_01`.
4. **Subledger Amortisasi DP Bebas Pelanggaran FK:** Amortisasi DP di `payment_in_lines` diisi dengan `sales_invoice_kode = NULL`, `link_01 = official_kode`, dan `link_02 = 'KWITANSI_DP_AMORTIZATION'`.

#### 3. Perbandingan (Old vs New)
```python
# OLD: Menumpang pada sales_invoices dan membuat baris kosong di sales_invoice_lines
c.execute(
    """INSERT INTO sales_invoices (
        kode, tanggal, customer_kode, cost_center, total, status,
        anchor_1, link_02, created_by
    ) VALUES (?, ?, ?, ?, ?, 'DRAFT', 'KWITANSI_TERMIN', ?, ?)""",
    (inv_kode, body.tanggal, cust_kode, cc["kode"], total_billing_sen, link_02_json, actor)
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

#### 4. Hasil Verifikasi Eksekusi Uji Cutover
```text
tests/test_kwitansi_tax_profile_compliance.py ..........                 [ 52%]
tests/test_contractor_billing_flow.py .......                            [ 89%]
tests/test_contractor_billing_void_and_lock.py ..                       [100%]

===================== 19 passed, 1048 warnings in 10.49s ======================
```
Seluruh 19 pengujian otomatis berstatus **100% PASSED (GREEN)**.

---

### III. Spesifikasi Modul-Modul Tambahan DBV-87 & Alur Pembayaran Vendor/Subkontraktor

Untuk menjaga kejelasan tata kelola dan dokumentasi arsitektur sistem, berikut adalah pencatatan modul-modul tambahan yang telah disiapkan fondasi tabelnya di `DBV-87` beserta status operasional pembayaran vendor/subkontraktor yang saat ini aktif:

#### 1. Modul Addendum Kontrak CCO Proyek (`project_contract_addendums`)
- **Tabel Fisik:** `project_contract_addendums` (`migrations/runner.py` baris 2795–2828).
- **Fungsi Bisnis:** Pencatatan riwayat Addendum Kontrak Awal (`adendum_ke = 0`, `tipe = 'KONTRAK_AWAL'`) dan perubahan pekerjaan / *Change Contract Order* (`'KERJA_TAMBAH'`, `'KERJA_KURANG'`, `'PERPANJANGAN_WAKTU'`) pada proyek (`cost_center REFERENCES cost_centers(kode)`).
- **Status Operasional:** **Pondasi Masa Depan (*Enhancement*).** Saat ini sistem membaca plafon nilai kontrak proyek secara langsung dari `cost_centers.nilai_kontrak`. Sistem operasional penagihan dan kwitansi tetap berjalan normal tanpa dependensi pemblokiran.

#### 2. Modul Kontrak & Tagihan Subkontraktor (`vendor_contracts` & `vendor_contract_billings`)
- **Tabel Fisik:** 
  - `vendor_contracts` (`migrations/runner.py` baris 2830–2874): Master SPK / Kontrak Kerja Subkontraktor & Vendor Borongan.
  - `vendor_contract_billings` (`migrations/runner.py` baris 2876–2946): Tagihan opname bertahap subkontraktor (pasangan simetris 1:1 dari tabel `kwitansi` untuk sisi Hutang Kontrak Pekerjaan).
- **Fungsi Bisnis:** Mengakomodasi penerbitan SPK formal kepada subkontraktor borongan dengan masa garansi/pemeliharaan (`masa_pemeliharaan_hari`), pemotongan uang muka subkon (`dp_mode`), dan penahanan jaminan pemeliharaan (`retensi_enabled`, `retensi_potongan_sen`) yang simetris dengan kwitansi klien.
- **Status Operasional:** **Pondasi Masa Depan (*Enhancement*).** Modul ini bukan prasyarat untuk membayar vendor atau subkontraktor saat ini.

#### 3. Jalur Resmi Pembayaran Vendor & Subkontraktor yang Saat Ini Aktif (Non-Stuck Proof)
Pembayaran kepada seluruh vendor dan subkontraktor saat ini **100% SUDAH BERJALAN LANCAR** melalui 4 jalur modul aktif berikut:
1. **Faktur Pembelian & Pelunasan Kas/Bank (`PUR-01` / `purchase_invoices` & `PAY-01` / `payment_out`):**
   - Tagihan vendor material maupun jasa borongan subkontraktor dicatat melalui Faktur Pembelian dengan mengaitkan nama vendor (`vendor_kode`) dan proyek (`cost_center`).
   - Untuk pekerjaan subkontraktor, baris faktur diisi dengan item bertipe `JASA` (contoh: *"Ongkos Borong Pekerjaan Struktur Sipil"*).
   - Pembayaran dilakukan melalui menu Pelunasan Hutang (*Payment Out*) via Kas atau Transfer Bank yang otomatis menjurnal GL secara seimbang.
2. **Kasbon Kerja Mandor / Subkontraktor (`KAS-01` / `kasbon`):**
   - Digunakan saat mandor atau subkontraktor membutuhkan uang muka kerja operasional sebelum opname prestasi selesai.
   - Kasbon tersebut dipertanggungjawabkan (*settled*) memotong tagihan borongannya.
3. **Kas Kecil Lapangan (`OPS-01` / `petty_cash`):**
   - Digunakan untuk pengeluaran langsung operasional tukang, sewa alat harian, atau kebutuhan mendesak di lokasi proyek.
4. **Payroll Upah Tenaga Kerja & Mandor (`PAY-03` / `upah_lines` & `labor_groups`):**
   - Digunakan untuk pembayaran upah harian atau borongan tenaga kerja lapangan yang terdaftar dalam kelompok kerja (*labor groups*).



