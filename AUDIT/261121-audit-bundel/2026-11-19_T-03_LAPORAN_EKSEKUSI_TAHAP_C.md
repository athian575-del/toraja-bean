# LAPORAN EKSEKUSI TAHAP C — TIKET T-03
**Tanggal:** 2026-11-19  
**Keputusan Terkunci:** **K-06** (Surgical & Zero Over-Engineering)  
**Status:** **SELESAI & TERVERIFIKASI**

---

## 1. RINGKASAN PERUBAHAN KODE (8 FILE TARGET)

### Target 1 — Pembayaran Payroll Lintas Bulan (`Cut-Off Hostage` Dibuka)

1. **`payroll/services/payroll_payment_service.py`**
   - Menambahkan `from datetime import date` (`L8`) dan helper `_parse_iso_date(value: str, label: str = "Tanggal") -> date` (`L89-94`).
   - Pada `create_draft` (`L371-388`) dan `post` (`L447-464`): menghapus pengecekan `target_period != payment_period`, menggantinya dengan validasi `payment_date < accrual_date` (`HTTP 400`) serta `accrual_date < cutover_date` menggunakan perbandingan objek `date` Python murni. Validasi `check_period_lock` tetap diterapkan pada tanggal pembayaran (`body.tanggal` / `payment['tanggal']`) sehingga pelunasan di bulan `M+1` (saat bulan akrual `M` berstatus `LOCKED`) tetap berjalan sah.

2. **`frontend-v2/src/pages/PayrollPaymentsPage.jsx`**
   - Menghapus `selectedPeriod`, `periodMismatch`, serta pembatasan `"Beda Bulan"` pada `toggle` (`L256-258`), `toggleDocument` (`L260-268`), `selectLineCol` (`L334-348`), dan `dokumenCols` (`L406-420`) agar slip lintas bulan dapat dipilih dan digabung dalam satu dokumen pembayaran selama `tanggal_bayar >= max(tanggal_akrual)`.
   - Memindahkan definisi `isPeriodLocked` ke `L187-192`, menambahkan `paymentLocked = Boolean(form.tanggal && isPeriodLocked(form.tanggal))` ke `dateInvalid` (`L196-198`), serta menampilkan pesan kesalahan pada modal (`L646-654`).
   - Memperbaiki `newDraft` (`L274`): `const defaultDate = minDate && t < minDate ? minDate : t;` agar saat tanggal hari ini berada di `M+1`, tanggal default tidak mundur ke bulan `M`.
   - Memperbaiki badge `SelectionBar` (`L83-100`, `L487-492`) menjadi `Tgl Akrual Maks: {minDate}`.

### Target 2 — Konsistensi Kasbon Non-Blocking & Tanpa Auto-Cap

3. **`payroll/services/gaji_mingguan_service.py`** (`# [OVERRIDE FROZEN FUNCTION: _calculate_line — T-03 K-06 Cabut Silent Auto-Cap]`, `L68-97`)
   - Mencabut blok *silent auto-cap* (`components["p_ksb"] = max(0, saldo_as_of)` dan hitung ulang `netto`) agar Gaji Mingguan konsisten 100% dengan Gaji Bulanan dan Upah Lapangan (nominal potongan riil dipertahankan tanpa pemangkasan diam-diam; tetap menolak `HTTP 400` jika `netto < 0`).

4. **`payroll/services/kasbon_service.py`** (`_get_kasbon_fungible_balance_sen`, `L42-53`)
   - Menambahkan early-return `if not employee_kode and not worker_kode: return 0`.
   - Mengubah `AND jh.source_kode != ?` menjadi `AND COALESCE(jh.source_kode, '') != ?` (ANSI-SQL portabel PostgreSQL).

5. **`payroll/services/gaji_service.py`** (`# [OVERRIDE FROZEN FUNCTION: _calculate_line — T-03 K-06 Saldo Kasbon Konsisten Non-Blocking]`, `L279, L431-480`)
   - Mengkueri `saldo_as_of` secara konsisten meskipun `pot_kasbon == 0` agar `/api/payroll/gaji/calculate` selalu mengembalikan saldo kasbon aktual.
   - Menambahkan `output["is_kasbon_exceeded"] = is_kasbon_exceeded` (`bool(p_ksb > 0 and p_ksb > saldo_as_of)`), dengan `kasbon_warning` tetap informatif dan non-blocking.

6. **`payroll/services/upah_service.py`** (`# [OVERRIDE FROZEN FUNCTION: _calculate_line — T-03 K-06 Saldo Kasbon Konsisten Non-Blocking]`, `L221, L373-396`)
   - Mengkueri `saldo_as_of` secara konsisten meskipun `pot_kasbon == 0` dan mengevaluasi `if p_ksb_sen > 0 and p_ksb_sen > saldo_as_of:` (tetap non-blocking).

7. **`frontend-v2/src/pages/UpahLapanganPage.jsx`** (`// [OVERRIDE FROZEN SECTION — T-03 K-06]`, `L188-192`)
   - Memperbaiki lookup kasbon outstanding pada `handleShowSlip`: `kasbonData.find(k => (k.worker_kode || k.employee_kode) === wKode)`.
   - Seluruh peringatan dan mekanisme simpan non-blocking dipertahankan utuh.

8. **`frontend-v2/src/pages/GajiKantorPage.jsx`** (`// [OVERRIDE FROZEN FUNCTION: handleLineChange — T-03 K-06 Indikator Kasbon Non-Blocking]`, `L312-345, L760-773, L1158-1211`)
   - Menambahkan indikator peringatan kuning non-blocking (`!` badge + `warnInput` di kolom Kasbon serta badge ringkasan di header input) berdasarkan `is_kasbon_exceeded` / `kasbon_warning` / `saldo_kasbon`, tanpa memblokir simpan atau posting.

*(Berkas `payroll/repositories/payroll_payment_repo.py` tidak disentuh sesuai batas skop K-06; `F-21` poin 2 tetap `OPEN`.)*

---

## 2. BUKTI VERIFIKASI & HASIL UJI

### A. Pengujian Backend In-Memory (`py -m pytest`)
- **Skrip Uji:** `C:\Users\athia\.gemini\antigravity\brain\94353ece-668e-4f9c-b204-64b24e99a6c1\scratch\test_t03_payroll.py`
- **Database Uji:** SQLite `:memory:` diinisialisasi langsung via `migrations.runner._create_database` & `_seed_data` (skema DDL fisik produksi, zero mock Pydantic).
- **Perintah:** `py -m pytest "C:\Users\athia\.gemini\antigravity\brain\94353ece-668e-4f9c-b204-64b24e99a6c1\scratch\test_t03_payroll.py" -v`
- **Hasil:** **4 passed in 1.28s**:
  1. `test_target1_cross_month_payment_when_accrual_month_locked` — **PASSED** (akrual `2026-10-31` pada periode `2026-10` berstatus `LOCKED` berhasil `create_draft`, `post`, menghasilkan jurnal pada `2026-11-05` di periode `2026-11` `OPEN`, `payment_status='Paid'`, dan berhasil `void` kembali ke `'Unpaid'`).
  2. `test_target1_batch_cross_month_payment` — **PASSED** (batch menggabungkan `GJ-2610-001` tgl `2026-10-31` dan `GJM-2611-001` tgl `2026-11-02` dalam 1 dokumen pembayaran tgl `2026-11-05` berhasil `create_and_post`, kedua header ter-sync `'Paid'`).
  3. `test_target1_reject_payment_before_accrual_date` — **PASSED** (pembayaran tanggal `2026-12-10` dan `2026-11-05` untuk akrual `2026-12-25` ditolak `HTTP 400` pada `create_draft` maupun `post`).
  4. `test_target2_kasbon_consistency_non_blocking_no_autocap` — **PASSED** (`_get_kasbon_fungible_balance_sen(None, None)` mengembalikan `0`; `/calculate` mengembalikan `saldo_kasbon` / `saldo_kasbon_as_of` aktual saat `pot_kasbon == 0`; potongan melebihi saldo di `gaji_service`, `upah_service`, dan `gaji_mingguan_service` tersimpan penuh tanpa blokir & tanpa auto-cap; tetap menolak `HTTP 400` saat `netto < 0`).

### B. Build Frontend (`npx vite build`)
- **Direktori:** `frontend-v2`
- **Perintah:** `npx vite build`
- **Hasil:** Exit code `0` — `✓ 885 modules transformed`, `✓ built in 2.87s`, `0` error.

### C. Verifikasi Integritas DB Production (`STRICT READ-ONLY`)
- **Berkas:** `dbx\coffee - REMBRANDT.db`
- **Sebelum & Sesudah Eksekusi:**
  - `Length`: `2428928` bytes
  - `LastWriteTime`: `11/17/2026 23:43:08`
  - `SHA256`: `659D92C7DA8377A85B374072406901F3C72A6345B69BB204FF02529F789A1A01`
  - **Kesimpulan:** Tidak tersentuh / 100% identik.
