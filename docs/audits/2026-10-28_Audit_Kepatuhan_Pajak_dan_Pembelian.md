# LAPORAN AUDIT SISTEMATIS: KEPATUHAN PAJAK, PEMBELIAN, DAN PENJUALAN
> Sesuai format baku AGENTS.md RULE: "NO NARRATIVE-ONLY POST-TASK REVIEWS (STRICT EVIDENCE)" & EVIDENCE-BASED AUDIT.
> Tanggal Audit: 2026-10-28
> Status Pelaksanaan: Pemeriksaan Bertahap (Tahap 1 Selesai, Menuju Tahap 2)

---

## 📋 DAFTAR URUTAN PEMERIKSAAN (4 TAHAP)

| Urutan | Modul & Target Periksa | File Sumber Utama | Status |
| :---: | :--- | :--- | :---: |
| **Tahap 1** | **Sisi Penjualan / Piutang (AR Tax Compliance)**<br>Pencegahan pemungutan PPN liar oleh Non-PKP, kepatuhan batas waktu pengukuhan PKP (PMK 164/2023), NPWP Customer, pemotongan PPh oleh customer, serta kebersihan void subledger pajak. | [routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py)<br>[core/tax_policy.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py) | **SELESAI (PASSED)** |
| **Tahap 2** | **Sisi Pelunasan Hutang (AP Settlement & WHT Precision)**<br>Validasi pemotongan kas/bank pada `create_payment_out` dan `Instant Cash`, pencegahan *overpayment* yang mengabaikan pemotongan PPh, penanganan sisa hutang bersih AP, dan pencegahan saldo negatif (*Negative Money*). | [routes/purchase_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/purchase_api.py)<br>[banking/repositories/statement_repo.py](file:///c:/Users/athia/Documents/00CEPLOK%201/banking/repositories/statement_repo.py) | *MENUNGGU EKSEKUSI* |
| **Tahap 3** | **Rekapitulasi Pelaporan Fiskal (Tax Ledger vs GL Isolation)**<br>Penyaringan data SPT Masa PPN 1111 di `rep_pajak` / `rep_tax_summary`, isolasi faktur Non-PKP (agar PPN yang sudah dikapitalisasi ke persediaan tidak diklaim ulang ke negara), dan konsistensi rekonsiliasi GL. | [routes/reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py)<br>[core/tax_helper.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_helper.py) | *MENUNGGU EKSEKUSI* |
| **Tahap 4** | **Kekebalan Transaksi Historis (Anti-Retroactive Mutation & Lock Guard)**<br>Pengujian ketahanan database saat profil pajak diubah (Non-PKP ke PKP atau sebaliknya), integritas `tax_profile_locked`, dan proteksi agar kartu stok & jurnal historis tidak bermutasi siluman. | [core/settings.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py)<br>[routes/settings_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/settings_api.py) | *MENUNGGU EKSEKUSI* |

---

## 🔍 HASIL PEMERIKSAAN TAHAP 1: SISI PENJUALAN / PIUTANG (AR TAX COMPLIANCE)

### 1. Temuan & Verifikasi Sisi Penjualan

#### A. Pencegahan Pemungutan PPN Liar oleh Non-PKP (UU PPN Ps. 13 jo. PMK 164/2023)
* **Kondisi:** Pengusaha Non-PKP dilarang memungut PPN Keluaran. Jika memungut, pembeli akan menerima Faktur Pajak Cacat dan penjual melanggar UU KUP.
* **Verifikasi Kode:**
  Di [core/tax_policy.py (Lines 357–367)](file:///c:/Users/athia/Documents/00CEPLOK%201/core/tax_policy.py#L357-L367), fungsi `get_commercial_tax_rate` dengan `context="SALES"` secara mutlak memblokir pemungutan PPN jika perusahaan belum berstatus PKP:
  ```python
  ctx_upper = (context or "PURCHASE").strip().upper()
  if ctx_upper in ("SALES", "AR", "PENJUALAN"):
      if str(t.get('jenis') or '').strip().upper() == 'PPN':
          if str(get_setting(c, 'status_pkp', '0') or '0').strip() != '1':
              raise HTTPException(
                  400,
                  "Perusahaan belum mendeklarasikan status PKP. "
                  "Aktifkan opsi 'Perusahaan terdaftar PKP' pada Pengaturan ▸ Profil Perusahaan "
                  "(setting: status_pkp) sebelum memungut PPN."
              )
          assert_pkp_effective_for_date(c, transaction_date)
  ```
  Di [core/settings.py (Lines 64–83)](file:///c:/Users/athia/Documents/00CEPLOK%201/core/settings.py#L64-L83), `assert_pkp_effective_for_date` mengunci batas tanggal faktur penjualan tidak boleh mendahului awal masa pajak pengukuhan PKP (`pkp_effective_date`).
* **Kesimpulan:** **100% PATUH (FAIL-CLOSED)**. Tidak ada celah pemungutan PPN oleh Non-PKP.

#### B. Kepatuhan Penjurnalan Piutang & PPN Keluaran (PSAK 72 / Standar Pendapatan)
* **Kondisi:** Piutang diakui sebesar total hak tagih kepada customer (DPP + PPN - PPh). Pendapatan diakui sebesar DPP Netto (setelah diskon). PPN Keluaran dikreditkan ke kewajiban lancar.
* **Verifikasi Kode:**
  Di [routes/sales_api.py (Lines 745–770)](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L745-L770):
  ```python
  # Debit Piutang Usaha (Aset Lancar)
  jnl_lines.append(JournalLine(
      coa_kode=akun_piutang,
      debit=from_sen(total_sen),
      keterangan=f"Piutang: {no_inv}",
      customer_kode=b.customer_kode,
      cost_center=b.cost_center
  ))

  # Kredit Pendapatan (Laba Rugi) sebesar DPP Netto
  for line, nom_sen, diskon_sen, line_tax_sen, line_taxes in prepared_lines:
      jnl_lines.append(JournalLine(
          coa_kode=line.coa_kode,
          kredit=from_sen(nom_sen - diskon_sen),
          keterangan=line.keterangan or b.keterangan,
          cost_center=line.cost_center or b.cost_center,
          customer_kode=b.customer_kode,
      ))

  # Kredit PPN Keluaran (Liabilitas)
  if total_ppn_sen > 0:
      akun_ppn = require_setting(c, 'akun_ppn_keluaran', 'PPN Keluaran')
      jnl_lines.append(JournalLine(
          coa_kode=akun_ppn,
          kredit=from_sen(total_ppn_sen),
          keterangan=f"PPN Keluaran: {no_inv}",
          customer_kode=b.customer_kode,
          cost_center=b.cost_center
      ))
  ```
  Di baris 824–829, sebelum disimpan ke database, keseimbangan jurnal diverifikasi: `verify_journal_balance(check_lines)`.
* **Kesimpulan:** **100% PATUH & SEIMBANG**.

#### C. Pengakuan Pemotongan PPh oleh Customer (Withholding Tax PPh 23 / Final)
* **Kondisi:** Jika customer adalah pemotong pajak (WHT), potongan PPh di sisi penjual diakui sebagai Uang Muka PPh 23 (Aset Lancar / `DR akun_pph_dibayar_dimuka`) atau Beban PPh Final Konstruksi/UMKM (Beban Operasional / `DR akun_beban_pph_final`).
* **Verifikasi Kode:**
  Di [routes/sales_api.py (Lines 772–823)](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L772-L823):
  Sistem mengklasifikasikan perlakuan akun secara presisi via `classify_commercial_pph_treatment(rate_kode)` dan memvalidasi tipe akun melalui `assert_tax_withholding_coa`. PPh Final didebetkan ke Beban Laba Rugi, sedangkan PPh 23 didebetkan ke Neraca Uang Muka Pajak.
* **Kesimpulan:** **100% PATUH PSAK 1 & PSAK 239**.

#### D. Integritas Subledger & Anti-Sunken Flaw #28 pada Pembatalan (Void)
* **Kondisi:** Saat faktur penjualan dibatalkan (Void), residu pada buku pembantu pajak (`tax_ledger_entries`) tidak boleh tertinggal agar e-Bupot / e-Faktur tidak melaporkan data fiktif.
* **Verifikasi Kode:**
  Di [routes/sales_api.py (Lines 958–974)](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py#L958-L974):
  ```python
  c.execute(
      "DELETE FROM tax_ledger_entries WHERE no_dokumen=? AND modul_sumber='sales' AND branch_id=?",
      (inv_kode, current_branch)
  )
  c.execute(
      "DELETE FROM tax_ledger_entries WHERE link_01=? AND modul_sumber='customer_dp_apply'",
      (inv_kode,)
  )
  ```
  Void juga membalik stok persediaan secara FIFO/LIFO terbalik melalui `_void_movement_core` dan membatalkan jurnal GL via `void_journal`.
* **Kesimpulan:** **100% BERSIH (ZERO RESIDUAL RISK)**.

---

### Evaluasi Rekap Tahap 1
Modul Penjualan ([routes/sales_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/sales_api.py)) dinyatakan **LOLOS AUDIT KEPATUHAN PAJAK & AKUNTANSI** tanpa catatan cacat.

