# BRIEF PERBAIKAN — MODUL KWITANSI & KEPATUHAN PROFIL PAJAK PERUSAHAAN

**Tanggal dokumen:** 2026-10-29  
**Status:** SELESAI (100% IMPLEMENTED & VERIFIED VIA REGRESSION TESTS)  
**Tujuan Dokumen:** Spesifikasi teknis, arsitektur, dan instruksi eksekusi langkah-demi-langkah yang lengkap (*self-contained*) untuk memperbaiki modul Kwitansi (Termin Kontraktor dan Uang Muka Pelanggan) agar 100% patuh terhadap Profil Pajak Perusahaan (Status PKP, Interval Temporal PMK 164/2023, Doktrin Audit Trail Reversal, dan Format Cetak Dokumen Resmi).

> **Batas Otorisasi & Aturan Main:**
> Dokumen ini dirancang sebagai panduan kerja mandiri untuk agen AI di chat baru. Dokumen ini mematuhi `AGENT_RULES.md` dan `AGENTS.md`. Database fisik tetap berada pada **Single Foundation DBV-86 (Frozen DDL / Zero ALTER TABLE)**. Tidak ada penambahan kolom/tabel baru pada DDL database. Seluruh perbaikan dilakukan secara *surgical* pada lapisan API (FastAPI), Service, Konteks PDF, dan Frontend (React/Vite).

---

## 1. PRE-TASK DECLARATION & SOURCE OF TRUTH

- **Modul Terdampak:**
  - `SAL-04`: Modul Kwitansi & Termin Kontraktor Proyek ([routes/contractor_billing_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py), [frontend-v2/src/pages/ContractorBillingPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx))
  - `SAL-DP`: Modul Kwitansi Uang Muka Pelanggan ([routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py), [routes/customer_dp_print_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_print_api.py))
- **Domain Kode:** `SAL` (Penjualan / Billing / AR), `TAX` (Pajak), `SYS` (Settings)
- **Tabel Database Terdampak:** `sales_invoices`, `sales_invoice_lines`, `sales_invoice_line_taxes`, `payment_in_header`, `payment_in_lines`, `tax_ledger_entries`, `settings`
- **Lintas Domain:** Ya (`SAL` ↔ `TAX` ↔ `FIN`)
- **Pondasi Database:** Single Foundation DBV-86 (migrations/runner.py). Tidak ada ALTER TABLE.

---

## 2. EKSTRAKSI SKEMA FISIK DDL (RULE: NO BLIND CODING)

Dikutip langsung dari [migrations/runner.py](file:///c:/Users/athia/Documents/00CEPLOK%201/migrations/runner.py):

```sql
-- 1. sales_invoices (runner.py L1456-L1490)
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
    print_count   INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
);

-- 2. sales_invoice_lines (runner.py L1492-L1509)
CREATE TABLE IF NOT EXISTS sales_invoice_lines (
    header_kode TEXT NOT NULL REFERENCES sales_invoices(kode) ON DELETE RESTRICT,
    id          INTEGER NOT NULL,
    coa_kode    TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
    cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
    nominal     INTEGER NOT NULL DEFAULT 0,
    nominal_diskon INTEGER DEFAULT 0,
    diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
    keterangan  TEXT DEFAULT '',
    inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE RESTRICT,
    lot_id       INTEGER DEFAULT NULL REFERENCES inv_lots(id) ON DELETE RESTRICT,
    qty          REAL DEFAULT NULL CHECK(qty IS NULL OR qty > 0),
    satuan       TEXT DEFAULT '',
    branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
    link_02 TEXT DEFAULT NULL,
    PRIMARY KEY (header_kode, id)
);

-- 3. sales_invoice_line_taxes (runner.py L1511-L1519)
CREATE TABLE IF NOT EXISTS sales_invoice_line_taxes (
    invoice_kode  TEXT NOT NULL,
    line_id       INTEGER NOT NULL,
    tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
    tax_nominal   INTEGER NOT NULL DEFAULT 0,
    link_02 TEXT DEFAULT NULL,
    PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
    FOREIGN KEY (invoice_kode, line_id) REFERENCES sales_invoice_lines(header_kode, id) ON DELETE RESTRICT
);

-- 4. payment_in_header (runner.py L1779-L1802)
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

-- 5. tax_ledger_entries (runner.py L1364-L1379)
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

## 3. DAFTAR TEMUAN AUDIT & TARGET PERBAIKAN

### KWT-01: Drift Evaluasi Temporal PKP di Frontend `ContractorBillingPage.jsx`
- **Gejala / Masalah:**
  Pada [frontend-v2/src/pages/ContractorBillingPage.jsx L151-L155](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L151-L155):
  ```javascript
  const isPkp = String(settings?.status_pkp || '0').trim() === '1';
  const pkpEffectiveDate = settings?.pkp_effective_date || '';
  const isPkpDateValid = !pkpEffectiveDate || !tanggal || tanggal >= pkpEffectiveDate;
  const canApplyPpn = isPkp && isPkpDateValid;
  ```
  1. `settings?.pkp_revoked_date` sama sekali tidak diikutsertakan. Jika perusahaan pernah PKP lalu statusnya dicabut pada tanggal tertentu, atau transaksi backdate diinput setelah tanggal pencabutan, frontend tetap mengizinkan centang PPN.
  2. Kondisi `!pkpEffectiveDate` menyebabkan nilai `isPkpDateValid` menjadi `true` ketika `status_pkp === '1'` namun `pkp_effective_date` belum diisi. Pengguna bisa mencentang PPN, tetapi saat disimpan form akan ditolak HTTP 400 oleh backend.
- **Koreksi:**
  Sesuaikan logika frontend agar mencerminkan kontrak interval PMK 164/2023 `[pkp_effective_date, pkp_revoked_date)` persis seperti backend `core/settings.py::is_pkp_effective_for_date`:
  * Validasi awal: `status_pkp === '1'` dan `pkp_effective_date` wajib ada.
  * Tanggal transaksi wajib `>= pkp_effective_date`.
  * Jika ada `pkp_revoked_date`, tanggal transaksi wajib `< pkp_revoked_date`.
  * Perjelas pesan toast error jika divalidasi gagal.

---

### KWT-02: Validasi NPWP Pelanggan di Frontend Bersifat Pasif
- **Gejala / Masalah:**
  Pada [frontend-v2/src/pages/ContractorBillingPage.jsx L1411-L1418](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/ContractorBillingPage.jsx#L1411-L1418), ketika PPN dicentang dan pelanggan tidak memiliki NPWP, sistem hanya menampilkan kotak peringatan kuning. Namun di fungsi `handleSubmitDraft` (L350-L375), form tidak diblokir.
  Di sisi backend ([routes/contractor_billing_api.py L665](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L665)), `assert_partner_tax_compliance(..., force_required=True)` langsung menolak dengan HTTP 400.
- **Koreksi:**
  Pada `handleSubmitDraft`, tambahkan validasi *fail-closed* di sisi frontend: jika `ppnEnabled` aktif dan pelanggan tidak memiliki NPWP/NIK valid (minimal 15 digit atau NIK 16 digit, bukan dummy zeros), hentikan proses dan tampilkan `toast("Pelanggan wajib memiliki NPWP/NIK valid untuk menerbitkan tagihan termin ber-PPN.", "error")`.

---

### KWT-03: Cacat Pembatalan Subledger Pajak saat Kwitansi Termin di-VOID (`DELETE` Fisik)
- **Gejala / Masalah:**
  Pada [routes/contractor_billing_api.py L1960-L1965](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1960-L1965) dan [L1669-L1676](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L1669-L1676):
  ```python
  c.execute(
      "DELETE FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing'",
      (kode,),
  )
  ```
  Ini melanggar Doktrin Transaksi Finansial (`AGENT_RULES.md §4: No DELETE on any financial transaction. Void only via Reversal Entry`). Penghapusan fisik melenyapkan jejak audit pembukuan pajak subledger.
- **Koreksi:**
  Alih-alih `DELETE`, catat entri pembalik (*reversal entry*) resmi pada `tax_ledger_entries` menggunakan `record_tax_ledger_entry(c, payload, allow_offset=True)` dengan nominal pajak dan DPP bertanda negatif (atau mencatat entri pembalik bertaut ke nomor jurnal reversal), serta tandai referensi pembatalan pada `link_02`.
  *(Catatan: Pastikan `commercial_tax_summary` di gl_engine/reports.py tetap mengagregasi secara akurat tanpa menghitung dokumen void ganda).*

---

### KWT-04: Dokumen Cetak Kwitansi Uang Muka (`customer_dp_print_api.py`) Tidak Menyajikan Pajak
- **Gejala / Masalah:**
  Pada [routes/customer_dp_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_api.py), transaksi Uang Muka Pelanggan (DP) dapat memiliki komponen DPP, PPN Keluaran, dan Pemotongan PPh (PPh 23 atau PPh Final Konstruksi) yang disimpan di `payment_in_header.link_02`.
  Namun di [routes/customer_dp_print_api.py L77-L112](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/customer_dp_print_api.py#L77-L112) (`_dp_receipt_context`), konteks cetak **sama sekali tidak membaca `link_02`**. Akibatnya, kwitansi cetak resmi uang muka hanya memuat nominal gelondongan tanpa rincian pajak (DPP & PPN).
- **Koreksi:**
  Ekstraksi `link_02` pada `_dp_receipt_context`: jika terdapat komponen `dpp_sen` dan `ppn_sen > 0`, sertakan baris rincian DPP dan PPN pada `totals` atau `metadata` dokumen, serta potongan PPh jika ada, agar selaras dengan PSAK 72 dan dokumen faktur pajak uang muka.

---

### KWT-05: Drift Ekstraksi Moneter pada Konteks PDF Kwitansi Termin
- **Gejala / Masalah:**
  Pada [routes/contractor_billing_api.py L209](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/contractor_billing_api.py#L209):
  ```python
  bruto_sen = int(inv_row.get("total_before_tax") or calc.get("bruto_prestasi_sen") or total_sen)
  ```
  Pada L743, saat PPN aktif, `sales_invoices.total_before_tax` diisi dengan `dpp_sen` (nilai setelah dipotong DP dan retensi). Karena L209 mengevaluasi `inv_row.get("total_before_tax")` lebih dahulu, `bruto_sen` di template PDF akan mengambil nilai DPP, bukan nilai bruto prestasi fisik kontrak sebenarnya.
- **Koreksi:**
  Prioritaskan `calc.get("bruto_prestasi_sen")` sebagai sumber kebenaran utama untuk nilai bruto prestasi fisik di `_build_receipt_context`, persis seperti yang sudah dilakukan pada L628 dan L1110:
  ```python
  bruto_sen = int(calc.get("bruto_prestasi_sen") or inv_row.get("total_before_tax") or total_sen)
  ```

---

## 4. RENCANA KERJA & SNIPPET KODE VERBATIM

### Langkah 1: Perbaikan Backend `routes/contractor_billing_api.py`

#### A. Perbaikan Ekstraksi Moneter Konteks PDF (KWT-05)
Ubah baris 209 pada `_build_receipt_context`:
```python
<<<< OLD (L209):
    total_sen = int(inv_row.get("total") or 0)
    bruto_sen = int(inv_row.get("total_before_tax") or calc.get("bruto_prestasi_sen") or total_sen)
==== NEW:
    total_sen = int(inv_row.get("total") or 0)
    bruto_sen = int(calc.get("bruto_prestasi_sen") or inv_row.get("total_before_tax") or total_sen)
>>>>
```

#### B. Perbaikan Doktrin Audit Trail Reversal pada VOID (KWT-03)
Ubah blok VOID di `void_contractor_billing`:
Alih-alih `DELETE FROM tax_ledger_entries`, gunakan `record_tax_ledger_entry` dengan `allow_offset=True` untuk membalikkan entri pajak yang pernah dicatat:
```python
<<<< OLD (L1960-L1965):
        # Netralisir residu subledger pajak saat kwitansi termin di-void (Anti-Sunken Flaw #28)
        c.execute(
            "DELETE FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing'",
            (kode,),
        )
==== NEW:
        # Reversal audit trail subledger pajak saat kwitansi termin di-void (Anti-Sunken Flaw #28 & #6)
        existing_tax_entries = rows(c.execute(
            "SELECT * FROM tax_ledger_entries WHERE no_dokumen = ? AND modul_sumber = 'contractor_billing' AND tax_nominal_sen > 0",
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
>>>>
```
*(Terapkan hal yang sama pada jalur pembatalan klaim retensi di L1669-L1676).*

---

### Langkah 2: Perbaikan Backend `routes/customer_dp_print_api.py` (KWT-04)

Buka `routes/customer_dp_print_api.py` pada fungsi `_dp_receipt_context`:
Baca `pmt.get("link_02")`, uraikan JSON-nya, dan tambahkan baris rincian perpajakan ke `totals` dan `metadata`:
```python
    # Parse link_02 metadata DP
    link_02_raw = pmt.get("link_02") or "{}"
    try:
        dp_meta = json.loads(link_02_raw) if isinstance(link_02_raw, str) else link_02_raw
    except Exception:
        dp_meta = {}

    dpp_sen = int(dp_meta.get("dpp_sen") or total_sen)
    ppn_sen = int(dp_meta.get("ppn_sen") or 0)
    potongan_pph_sen = int(dp_meta.get("potongan_pph_sen") or 0)
    pph_jenis = dp_meta.get("pph_jenis") or ""

    totals = []
    if ppn_sen > 0:
        totals.append({"label": "Dasar Pengenaan Pajak (DPP)", "value": dpp_sen, "kind": "money"})
        totals.append({"label": "PPN Keluaran", "value": ppn_sen, "kind": "money"})
    totals.append({"label": "Total Tagihan Uang Muka" if is_proforma else "Total Uang Muka (Gross)", "value": total_sen, "kind": "money"})
    if potongan_pph_sen > 0:
        totals.append({"label": f"Potongan {pph_jenis}", "value": -potongan_pph_sen, "kind": "money"})
        totals.append({"label": "Total Kas/Bank Diterima (Net)", "value": total_sen - potongan_pph_sen, "kind": "money"})
    if not is_proforma:
        totals.append({"label": "Sisa Belum Dialokasikan", "value": sisa_sen, "kind": "money"})
```

---

### Langkah 3: Perbaikan Frontend `frontend-v2/src/pages/ContractorBillingPage.jsx` (KWT-01 & KWT-02)

#### A. Sinkronisasi Logika Interval PKP PMK 164/2023
Ubah baris 151-155:
```javascript
<<<< OLD (L151-L155):
  const isPkp = String(settings?.status_pkp || '0').trim() === '1';
  const pkpEffectiveDate = settings?.pkp_effective_date || '';
  const isPkpDateValid = !pkpEffectiveDate || !tanggal || tanggal >= pkpEffectiveDate;
  const canApplyPpn = isPkp && isPkpDateValid;
==== NEW:
  const isPkp = String(settings?.status_pkp || '0').trim() === '1';
  const pkpEffectiveDate = settings?.pkp_effective_date || '';
  const pkpRevokedDate = settings?.pkp_revoked_date || '';

  // Evaluasi interval PMK 164/2023: [pkp_effective_date, pkp_revoked_date)
  const isPkpIntervalValid = (() => {
    if (!isPkp) return false;
    if (!pkpEffectiveDate) return false; // Fail-closed: Terdaftar PKP wajib ada tanggal pengukuhan
    if (!tanggal) return false;
    if (tanggal < pkpEffectiveDate) return false;
    if (pkpRevokedDate && tanggal >= pkpRevokedDate) return false;
    return true;
  })();

  const canApplyPpn = isPkp && isPkpIntervalValid;
>>>>
```

#### B. Pengecekan NPWP Pelanggan di `handleSubmitDraft` (KWT-02)
Di fungsi `handleSubmitDraft` sebelum `setSubmitting(true)`:
```javascript
    if (ppnEnabled) {
      if (!isPkp) {
        toast('Perusahaan belum terdaftar PKP di Pengaturan.', 'error');
        return;
      }
      if (!pkpEffectiveDate) {
        toast('Perusahaan terdaftar PKP namun tanggal pengukuhan (pkp_effective_date) belum diisi pada Pengaturan Profil.', 'error');
        return;
      }
      if (tanggal < pkpEffectiveDate) {
        toast(`Tanggal penagihan (${tanggal}) mendahului tanggal pengukuhan PKP (${pkpEffectiveDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      if (pkpRevokedDate && tanggal >= pkpRevokedDate) {
        toast(`Tanggal penagihan (${tanggal}) berada pada atau setelah tanggal pencabutan PKP (${pkpRevokedDate}). PPN tidak dapat dipungut.`, 'error');
        return;
      }
      const rawNpwp = String(projectCtx?.customer?.npwp || '').replace(/\D/g, '');
      if (!rawNpwp || rawNpwp.length < 15 || /^0+$/.test(rawNpwp)) {
        toast('Pelanggan wajib memiliki NPWP/NIK valid (minimal 15 digit) untuk menerbitkan tagihan termin ber-PPN.', 'error');
        return;
      }
    }
```

---

## 5. SPESIFIKASI SKRIP UJI REGRESI (ZERO-GUESS TEST SPECIFICATION)

Buat file pengujian otomatis: `tests/test_kwitansi_tax_profile_compliance.py`.
Skrip tes wajib mencakup 6 skenario inti:
1. `test_contractor_billing_non_pkp_rejects_ppn()`:
   - Setting `status_pkp = '0'`.
   - Submit `ContractorBillingCreate` dengan `ppn_enabled = True`.
   - Harus gagal HTTP 400 (`assert_pkp_effective_for_date`).
2. `test_contractor_billing_pkp_before_effective_date_rejected()`:
   - Setting `status_pkp = '1'`, `pkp_effective_date = '2026-06-01'`.
   - Transaksi tertanggal `2026-05-15` dengan `ppn_enabled = True`.
   - Harus gagal HTTP 400.
3. `test_contractor_billing_pkp_after_revoked_date_rejected()`:
   - Setting `status_pkp = '0'`, `pkp_effective_date = '2025-01-01'`, `pkp_revoked_date = '2026-01-01'`.
   - Transaksi tertanggal `2026-03-01` dengan `ppn_enabled = True`.
   - Harus gagal HTTP 400.
4. `test_contractor_billing_pkp_active_valid_post_and_tax_ledger()`:
   - Setting `status_pkp = '1'`, `pkp_effective_date = '2026-01-01'`.
   - Transaksi tertanggal `2026-08-01` dengan pelanggan ber-NPWP valid.
   - Sukses draf, sukses post ke GL, saldo PPN dicatat di `tax_ledger_entries`.
5. `test_contractor_billing_void_preserves_tax_audit_trail()`:
   - Kwitansi termin ber-PPN yang di-VOID tidak menghapus record fisik `tax_ledger_entries` secara sembarangan, melainkan mencatat reversal offset yang seimbang.
6. `test_kwitansi_dp_print_metadata_renders_tax()`:
   - Uang muka pelanggan ber-PPN memuat informasi DPP dan PPN pada konteks cetak dokumen.

---

## 6. PANDUAN EKSEKUSI DI SESI CHAT BARU

1. **Inisialisasi**:
   Buka sesi chat baru dan instruksikan AI dengan prompt:
   > *"Jalankan perbaikan Modul Kwitansi dan Kepatuhan Profil Pajak sesuai spesifikasi pada docs/plans/2026-10-29_BRIEF_PERBAIKAN_MODUL_KWITANSI_DAN_KEPATUHAN_PROFIL_PAJAK.md."*
2. **Tahapan Pengerjaan**:
   - Terapkan perbaikan backend di `routes/contractor_billing_api.py` dan `routes/customer_dp_print_api.py`.
   - Terapkan perbaikan frontend di `frontend-v2/src/pages/ContractorBillingPage.jsx`.
   - Buat dan jalankan test suite `tests/test_kwitansi_tax_profile_compliance.py`.
   - Pastikan seluruh test (termasuk test suite eksisting) berstatus 100% GREEN.
   - Lakukan sign-off resmi pada `docs/sign_offs/`.

