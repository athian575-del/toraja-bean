# SELF-BRIEF HANDOVER: HARDENING INTEGRITAS PERHITUNGAN & ALIRAN DATA (`DBV-87` — ZERO DDL CHANGE)

> **Status:** `3 / 3 SELESAI (H-01, H-02, & H-03 SELESAI — SIAP LOCK KEMBALI)`  
> **Tanggal Pembuatan:** `2026-11-21`  
> **Lingkup Skema:** `DBV-87` / `RC29-v9` (sumber tunggal versi: `core/version.py` & `version.json`). **ZERO DDL CHANGES** (`migrations/runner.py` dan database produksi `dbx\coffee - REMBRANDT.db` berstatus **ZERO-TOUCH**).  
> **Posisi Terhadap Pekerjaan Lain:**
> - **Item yang Membutuhkan Perubahan DDL / Dump Skema Baru (`DBV-88`):** Sudah dikonsolidasikan seluruhnya ke dalam `docs/PARKED_TASKS.md` (**Task 11 — Butir 7, 8, dan 9**). **DILARANG** menyentuh item `DBV-88` dalam pengerjaan self-brief ini.
> - **Fokus Tunggal Dokumen Ini:** Menutup 3 celah kritis inkonsistensi perhitungan dan aliran data yang dapat diselesaikan 100% di lapisan Python/SQL pada skema `DBV-87` saat ini agar perhitungan stok, valuasi, payroll, dan rekonsiliasi Neraca (Tutup Buku) tidak pernah runtuh.

---

## Cara Pakai di Chat Baru (Instruksi Wajib Bagi Agen Eksekutor)

Di sesi chat baru, agen AI wajib menjalankan langkah berikut secara berurutan:
1. Membaca dokumen ini (`AUDIT/2611AUDIT/2026-11-21_SELF_BRIEF_HARDENING_ALIRAN_DATA_DBV87.md`), `MASTER_INDEX.txt`, `.agents/rules/AGENT_PROTOCOL.md`, `.agents/rules/ERP_DOMAIN_CONTRACTS.md`, dan `00_SYSTEMATRIBUT/frozen_list.txt`.
2. **Mode Awal Read-Only:** Meminta pengguna mengonfirmasi keputusan ruang lingkup dan membuka kunci berkas **FROZEN (§1)** yang dibutuhkan pada target aktif melalui `06_UNLOCK_FOR_EDIT.bat` atau `07_INTERACTIVE_LOCK.bat` (**DILARANG KERAS** menjalankan perintah OS `attrib`).
3. **Surgical Execution (`H-01` $\rightarrow$ `H-02` $\rightarrow$ `H-03`):** Kerjakan **satu target per satu siklus**:
   - Baca baris kode sumber aktual dan ekstrak blok `CREATE TABLE` terkait secara verbatim dari `migrations/runner.py`.
   - Sajikan **Pre-Task Declaration + Schema Extraction + 5 Elemen Verbatim Planning** (`AGENT_PROTOCOL.md` §4).
   - Tunggu kata perintah eksplisit pengguna (`Perbaiki` / `Edit` / `Laksanakan`) sebelum melakukan modifikasi berkas.
   - Tulis dan jalankan pengujian regresi deterministik (`py -m pytest <path_file_test> -v` dengan `BypassSandbox: true`) sesuai **6 Ketetapan Baku** (`AGENT_PROTOCOL.md` §7).
   - Perbarui tabel **Counter Progres (§0)** di dokumen ini dan catat ringkasannya ke `AUDIT/2611AUDIT/00_LOG_TEMUAN_DAN_KEPUTUSAN.md` setelah lulus verifikasi.

---

## 0. Counter Progres (`3 / 3 SELESAI`)

| ID Target | Nama Paket Perbaikan | Modul & Domain | Status Berkas | Status Eksekusi | File Uji Regresi (`pytest`) |
|---|---|---|---|---|---|
| **`H-01`** | **Eliminasi Drift Float `REAL` vs `Decimal` pada Mutasi Stok Fisik (`inv_stock_balances`) & Lot (`inv_lots`)** | `M-146`, `M-300`, `M-350` (`INV`, `PUR`, `SAL`) | **1 FROZEN** (`routes/inventory_api.py`), **2 Non-Frozen** (`core/inventory_valuation.py`, `routes/inventory_return_api.py`) | `DONE (6 passed)` | `tests/test_h01_inventory_decimal_parity.py` |
| **`H-02`** | **Single Formula Source Akrual vs Pelunasan Payroll & Post-Posting Guard `journal_kode` Subledger** | `M-152`, `M-154`, `M-155` (`PAY`, `PUR`, `SAL`) | **3 FROZEN** (`gaji_service.py`, `upah_service.py`, `gaji_mingguan_service.py`), **1 Non-Frozen** (`payroll_payment_service.py`) | `DONE (4 passed)` | `tests/test_h02_payroll_formula_and_journal_guard.py` |
| **`H-03`** | **Perluasan Gate Rekonsiliasi Subledger vs Akun Kontrol GL pada Tutup Buku Bulanan (`evaluate_period_checklist`)** | `M-106` (`FIN`) | **1 FROZEN** (`routes/period_routes.py`) | `DONE (4 passed)` | `tests/test_h03_period_close_subledger_recon.py` |

---

## 1. Daftar Berkas `FROZEN` yang Perlu Di-Unlock Sebelum Eksekusi

Berdasarkan `00_SYSTEMATRIBUT/frozen_list.txt`, berikut adalah berkas terkunci yang tersentuh oleh masing-masing paket:

1. **Untuk Target `H-01`:**
   - `routes\inventory_api.py` (`frozen_list.txt` baris `#L23`)
   - *(Catatan: `core\inventory_valuation.py` tidak berada di `frozen_list.txt` / Non-Frozen)*
2. **Untuk Target `H-02`:**
   - `payroll\services\gaji_service.py` (`frozen_list.txt` baris `#L30`)
   - `payroll\services\upah_service.py` (`frozen_list.txt` baris `#L21`)
   - `payroll\services\gaji_mingguan_service.py` (`frozen_list.txt` baris `#L29`)
   - *(Catatan: `payroll\services\payroll_payment_service.py` tidak berada di `frozen_list.txt` / Non-Frozen)*
3. **Untuk Target `H-03`:**
   - `routes\period_routes.py` (`frozen_list.txt` baris `#L44`)

---

## 2. Rincian Teknis & Peta Bedah Kode per Target

---

### Target `H-01`: Eliminasi Drift Float `REAL` vs `Decimal` pada Mutasi Stok Fisik (`inv_stock_balances`) & Lot (`inv_lots`)

#### A. Akar Masalah & Bukti Kode Verbatim (`FACT`)
1. **Asimetri Perhitungan Valuasi vs Fisik:**
   - Pada `core/inventory_valuation.py:29-43` (`_to_decimal_qty`), `receive_value` (`L174-196`), `issue_value` (`L233-268`), dan `reverse_movement_value` (`L299-330`), saldo kuantitas `inv_valuation_balances.qty_on_hand` dihitung di Python menggunakan `Decimal(str(...))` (`q1 = q0 - q_out`), baru disimpan sebagai `float(q1)`. Hasilnya bebas dari residu pecahan biner IEEE 754 (contoh: `Decimal('1.2') - Decimal('0.4') - Decimal('0.8') == Decimal('0.0')`).
   - Sebaliknya, saldo lokasi fisik `inv_stock_balances.stok_qty` dan kuota lot `inv_lots.qty_sisa` dimutasi langsung menggunakan ekspresi SQL `stok_qty = stok_qty - ?` dan guard `AND stok_qty >= ?` di tingkat SQLite `REAL` (IEEE 754 float):
     - `core/inventory_valuation.py`:
       - `upsert_stock_balance` (`L714-723`): `ON CONFLICT(...) DO UPDATE SET stok_qty = stok_qty + ?`
       - `execute_invoice_inventory_flow` (`direction='IN'`, `L845-858`, `L887-898`, `L922-931`): `UPDATE inv_stock_balances SET stok_qty = stok_qty - ?` dan `UPDATE inv_lots SET qty_sisa = qty_sisa +/- ?`
       - `execute_invoice_inventory_flow` (`direction='OUT'`, `L1025-1045`): `UPDATE inv_stock_balances SET stok_qty = stok_qty - ? WHERE ... AND stok_qty >= ?` dan `UPDATE inv_lots SET qty_sisa = qty_sisa - ? WHERE id = ? AND qty_sisa >= ?`
     - `routes/inventory_api.py`:
       - `create_movement` (`L1174-1175`, `L1195-1199`, `L1235`, `L1249-1252`, `L1280-1290`)
       - `_void_movement_core` (`L1379-1430`)
       - `_post_stocktake_core` (`L1777-1791`)
2. **Dampak Kegagalan Sistem:**
   - **Kegagalan Pengeluaran Stok Terakhir (False Concurrency / Insufficient Stock Error):** Urutan transaksi pecahan seperti masuk `1.2` unit, keluar `0.4` unit meninggalkan nilai IEEE 754 `0.7999999999999999` di `inv_stock_balances.stok_qty`. Saat mengeluarkan sisa `0.8` unit terakhir, predikat SQL `AND stok_qty >= 0.8` gagal (`0.7999999999999999 < 0.8`), memicu `c.rowcount == 0` dan melempar `HTTP 400 / 409` bahwa stok tidak cukup, padahal `issue_value` di `inv_valuation_balances` (`Decimal`) lolos karena `0.8 == 0.8`.
   - **False Discrepancy pada Rekonsiliasi Gudang (`STOCK_VALUATION_QTY_MISMATCH`):** Fungsi `reconcile_valuation_balances` (`core/inventory_valuation.py:471-500`) membandingkan `SUM(stok_qty)` (SQLite `REAL` sum) dengan `qty_on_hand` (`Decimal`). Akumulasi residu `1e-16` membuat `if sq != vq:` bernilai `True` dan melaporkan kerusakan integritas stok palsu.

#### B. Rencana Langkah Bedah Presisi (`H-01`)
1. **Pusatkan Helper Mutasi Stok & Lot Berbasis `Decimal` di `core/inventory_valuation.py`:**
   - Buat helper atomik yang dilindungi `c.lock_transaction_key`:
     - `adjust_location_stock_balance(c, *, item_kode: str, location_kode: str, branch_id: int, qty_delta: Any, updated_at: Optional[str] = None) -> Decimal`:
       - Mengunci `c.lock_transaction_key(f"inventory-stock:{branch_id}:{location_kode}:{item_kode}")`.
       - Mengonversi `abs(qty_delta)` melalui `_to_decimal_qty` (kuantisasi maksimal 6 desimal: `Decimal('0.000001')`).
       - Membaca baris `stok_qty` dari `inv_stock_balances` (`Decimal(str(row["stok_qty"]))` jika ada, atau `Decimal('0')`).
       - Menghitung `new_qty = (old_qty + signed_delta_dec).quantize(Decimal('0.000001'), rounding=ROUND_HALF_UP)`.
       - Jika `new_qty < Decimal('0')`, tolak dengan `HTTPException(400/409)` yang sesuai.
       - Melakukan `INSERT ... ON CONFLICT DO UPDATE SET stok_qty = ?` dengan nilai `float(new_qty)` yang sudah bersih dari residu biner float.
     - `adjust_lot_balance(c, *, lot_id: int, branch_id: int, qty_delta: Any, also_adjust_initial: bool = False, expired_date: Optional[str] = None) -> Decimal`:
       - Mengunci `c.lock_transaction_key(f"inventory-lot:{branch_id}:{lot_id}")`.
       - Membaca `qty_awal` dan `qty_sisa` dari `inv_lots`, menghitung penjumlahan/pengurangan memakai `Decimal` terkuantisasi 6 desimal, menolak jika `new_sisa < Decimal('0')`, lalu menyimpan `float(new_sisa)` ke `inv_lots`.
   - Pada `reconcile_valuation_balances` (`core/inventory_valuation.py:479-481`), kuantisasi `stock_qty[key]` dan `val_qty[key]` ke `Decimal('0.000001')` (`ROUND_HALF_UP`) agar `SUM(stok_qty)` agregat SQLite lintas gudang tidak menghasilkan false alarm `1e-16`.
2. **Gunakan Helper Tunggal di `core/inventory_valuation.py` & `routes/inventory_api.py`:**
   - Ganti seluruh `UPDATE inv_stock_balances SET stok_qty = stok_qty +/- ?` dan `UPDATE inv_lots SET qty_sisa = qty_sisa +/- ?` di `execute_invoice_inventory_flow`, `create_movement`, `_void_movement_core`, dan `_post_stocktake_core` agar menggunakan helper `Decimal` tersebut.
3. **Target Uji Regresi (`tests/test_h01_inventory_decimal_parity.py`):**
   - Uji siklus pecahan berulang: Beli/IN `1.2` unit $\rightarrow$ Jual/OUT `0.4` unit $\rightarrow$ Jual/OUT `0.8` unit (stok habis tepat `0.0`, `inventory_value_sen == 0`, tidak gagal di guard `stok_qty >= qty_out`).
   - Uji `reconcile_valuation_balances` setelah mutasi pecahan multi-gudang (`TRANSFER` `0.33` + `0.33` + `0.34`) menghasilkan `discrepancies == []`.

---

### Target `H-02`: Single Formula Source Akrual vs Pelunasan Payroll & Post-Posting Guard `journal_kode` Subledger

#### A. Akar Masalah & Bukti Kode Verbatim (`FACT`)
1. **Duplikasi Rumus Take-Home Pay (Netto) antara Akrual vs Pelunasan Payroll:**
   - Saat posting akrual, nilai kredit `akun_hutang_gaji_employee` / `akun_hutang_upah_tk` dihitung di Python melalui:
     - `payroll/services/gaji_service.py:646` (`result["cash_out_sen"]`) & `L727-735`
     - `payroll/services/upah_service.py:618` (`result["cash_out_sen"]`) & `L626-634`
     - `payroll/services/gaji_mingguan_service.py:86, 135, 151-157`
   - Saat pelunasan (`payroll/services/payroll_payment_service.py`), hak bersih pegawai dihitung ulang melalui string SQL yang ditulis manual di **3 tempat berbeda** (`L63-67`, `L132-138`, `L192`):
     - `gaji_lines`: `gaji_pokok+tunj_jabatan+tunj_makan+tunj_transport+lembur+tunj_lain-pot_bpjs_kes-pot_bpjs_tk-pot_pph21-pot_kasbon-pot_lain+pph21_refund_sen`
     - `upah_lines`: `upah_pokok+lembur+uang_makan+uang_transport+uang_lain-pot_kasbon-pot_lain-pot_bpjs_kes-pot_bpjs_tk-pot_pph21+pph21_refund_sen`
     - `gaji_mingguan_lines`: `total_insentif+bbm_parkir+total_lembur-pot_kasbon-pot_lain`
   - **Celah Fatal yang Ditemukan di Kode (`FACT`):**
     Perhatikan urutan eksekusi di `payroll/services/gaji_service.py:761-789` (`post_gaji`), `L845-871` (`put_gaji`), serta `payroll/services/upah_service.py:701-730` (`post_upah`), `L792-819` (`put_upah`):
     1. Saat `body.status == 'Draft'`, `GajiRepository.create_line` / `UpahRepository.create_line` dijalankan (`gaji_service.py:762`, `upah_service.py:703`), **TETAPI blok `UPDATE gaji_lines SET pph21_refund_sen=?` hanya dijalankan di dalam cabang `else:` (`status == 'Posted'`, `gaji_service.py:786-789`)!** Akibatnya untuk draf gaji/upah yang memiliki `pph21_refund_sen > 0`, kolom `pph21_refund_sen` di tabel tersimpan `0` saat draf.
     2. Lebih penting lagi: tidak ada *invariant assertion* saat posting yang memverifikasi bahwa jumlah `SUM(nominal_hak)` baris di database sama persis dengan total Kredit yang dijurnal ke akun Hutang Gaji/Upah (`accounts["hutang"]`) di `journal_lines`.
2. **Guard `journal_kode` / `journal_ref_posting_kode` Saat Posting:**
   - Karena DDL `DBV-87` belum memiliki `CHECK (status = 'Draft' OR journal_ref_posting_kode IS NOT NULL)`, lapisan servis wajib menjamin secara fail-closed bahwa setiap dokumen `Posted` memiliki `journal_ref_posting_kode` yang terisi dan valid, serta menyimpan `pph21_refund_sen` sejak pembuatan baris (baik `Draft` maupun `Posted`).

#### B. Rencana Langkah Bedah Presisi (`H-02`)
1. **Konsolidasi Rumus Tunggal & Verifikasi Invariant Akrual-vs-Subledger Payroll:**
   - Di `payroll/services/payroll_payment_service.py`: satukan rumus SQL `nominal_hak` untuk ketiga jenis payroll ke dalam satu kamus/fungsi kanonik `_SQL_LINE_NETTO_FORMULA[target_key]` (menghapus duplikasi string di `L63-67`, `L132-138`, dan `L192`), serta tambahkan helper `verify_posted_payroll_liability_parity(c, target_key: str, header_kode: str, expected_liability_sen: int) -> None`.
   - Helper `verify_posted_payroll_liability_parity` mengeksekusi query `SELECT COALESCE(SUM(formula), 0) FROM <line_table> WHERE header_kode = ?` setelah baris dan `pph21_refund_sen` selesai ditulis, lalu membandingkannya dengan total nilai Kredit yang dijurnal ke `accounts["hutang"]` (`sum(item["result"]["cash_out_sen"] ...)`). Jika terdapat selisih $\ne 0$ (atau jika `journal_kode` kosong), lempar `HTTPException(500, "Invariant Violation: Total subledger baris payroll tidak sama dengan jurnal Hutang Gaji/Upah")` sehingga transaksi otomatis `rollback`.
   - Di `gaji_service.py` (`post_gaji`, `put_gaji`) dan `upah_service.py` (`post_upah`, `put_upah`): pastikan `pph21_refund_sen` langsung ikut tersimpan baik saat `Draft` maupun `Posted`, dan panggil `verify_posted_payroll_liability_parity` tepat setelah `write_journal` & update `pph21_refund_sen`.
   - Di `gaji_mingguan_service.py` (`post_gaji_mingguan`, `put_gaji_mingguan`): panggil `verify_posted_payroll_liability_parity` setelah `write_journal`.
2. **Target Uji Regresi (`tests/test_h02_payroll_formula_and_journal_guard.py`):**
   - Uji posting Gaji Bulanan (termasuk kasus `pph21_refund_sen > 0` dan `pot_kasbon > 0`), Upah Lapangan, dan Gaji Mingguan: pastikan saldo kredit `akun_hutang_gaji_employee` / `akun_hutang_upah_tk` di `journal_lines` sama persis (`0` selisih sen) dengan `list_payables` di `PayrollPaymentService`, dan ketika dibayar penuh via `PayrollPaymentService`, saldo GL akun Hutang Gaji/Upah menjadi **Rp 0 tepat**.

---

### Target `H-03`: Perluasan Gate Rekonsiliasi Subledger vs Akun Kontrol GL pada Tutup Buku Bulanan (`evaluate_period_checklist`)

#### A. Akar Masalah & Bukti Kode Verbatim (`FACT`)
1. Pada `routes/period_routes.py:395-661` (`evaluate_period_checklist`), bagian `# 4b. Rekonsiliasi Buku Pembantu (SL) vs Buku Besar (GL)` saat ini baru merekonsiliasi **3 subledger**:
   - `4b.1` Hutang Usaha (`AP`) vs `akun_hutang` (Blocker)
   - `4b.2` Piutang Usaha (`AR`: `sales_invoices` + `kwitansi`) vs `akun_piutang` (Blocker)
   - `4b.3` Kas Kecil (`PK`) vs `akun_kas_kecil` (Metrik non-blocking sesuai `DEC-01`)
2. **Tiga Subledger Neraca Kritis Lainnya Belum Direkonsiliasi Saat Tutup Buku:**
   - **Persediaan Barang (`INV` — PSAK 14):** Jika ada jurnal manual atau bug yang memutasi COA Persediaan tanpa melalui subledger inventori (atau sebaliknya), periode tetap bisa di-`LOCKED` meskipun `inv_valuation_balances` tidak sama dengan saldo GL `coa_persediaan_kode`.
   - **Uang Muka Pelanggan (`Customer DP` — PSAK 72):** Saldo uang muka aktif di `payment_in_header` (`anchor_1 = 'DP'`) dikurangi amortisasi/alokasi (`payment_in_lines`) s.d. `period_end_date` belum direkonsiliasi terhadap saldo GL `akun_uang_muka_pelanggan` (atau `akun_dp_pelanggan`).
   - **Hutang Gaji & Upah (`Payroll Payable` — PSAK 24):** Sisa hutang gaji/upah (`gaji_lines`, `upah_lines`, `gaji_mingguan_lines` berstatus `Posted` s.d. `period_end_date` dikurangi alokasi `payroll_payment_lines` berstatus `POSTED` s.d. `period_end_date`) belum direkonsiliasi terhadap saldo GL `akun_hutang_gaji_employee` dan `akun_hutang_upah_tk`.

#### B. Rencana Langkah Bedah Presisi (`H-03`)
1. Pada `routes/period_routes.py` (`evaluate_period_checklist`), tambahkan rekonsiliasi *historical cut-off* (s.d. `period_end_date`) tanpa mengubah kontrak response yang sudah ada (tambahkan key metrik baru secara *additive* pada `checklist["metrics"]` dan tambahkan ke `blockers` jika terdapat selisih `variance > 0`):
   - **`4b.4` Subledger Persediaan vs GL (`inv_sl_gl_variance`):**
     - Hanya dievaluasi sebagai blocker apabila `is_inventory_enabled(c)` bernilai `True` (atau terdapat saldo valuasi/stok aktif).
     - Hitung nilai subledger persediaan per cutoff `period_end_date` dari kumulatif pergerakan non-void (`inv_movement_lines` JOIN `inv_movements` `status='POSTED'` dan `tgl_transaksi <= period_end_date`, dikelompokkan per `coa_persediaan_kode` dari `inv_categories` / fallback setting `inv_coa_persediaan`), lalu bandingkan dengan `_gl_control_balance(coa_persediaan, 'D')`.
   - **`4b.5` Subledger Hutang Gaji & Upah vs GL (`payroll_ap_sl_gl_variance`):**
     - Hitung sisa kewajiban `gaji_lines` + `gaji_mingguan_lines` (yang sudah `Posted` per `period_end_date`, memperhitungkan cut-off void jurnal pembalik `jrev.tanggal > period_end_date` dan `payroll_payment_cutover_tanggal`) dikurangi pembayaran `payroll_payment_lines` (`payment_out_header.status = 'POSTED'` per `period_end_date`), lalu rekonsiliasikan dengan `_gl_control_balance(akun_hutang_gaji_employee, 'K')`.
     - Lakukan hal yang sama untuk `upah_lines` terhadap `_gl_control_balance(akun_hutang_upah_tk, 'K')`.
2. **Target Uji Regresi (`tests/test_h03_period_close_subledger_recon.py`):**
   - Uji bahwa ketika transaksi Persediaan dan Payroll berjalan normal (akrual + pelunasan sebagian/penuh), `can_lock == True` dan `variance == 0`.
   - Uji bahwa jika ada ketidaksinkronan antara subledger Persediaan atau subledger Hutang Gaji/Upah dengan saldo akun kontrol GL-nya, `evaluate_period_checklist` mendeteksi selisih tersebut secara akurat dan memblokir `lock_period` (`can_lock == False`).

---

## 3. Prompt Pembuka untuk Disalin ke Chat Baru

Salin perintah di bawah ini saat membuka sesi chat baru:

```text
Baca berkas AUDIT/2611AUDIT/2026-11-21_SELF_BRIEF_HARDENING_ALIRAN_DATA_DBV87.md, MASTER_INDEX.txt, .agents/rules/AGENT_PROTOCOL.md, dan .agents/rules/ERP_DOMAIN_CONTRACTS.md.
Kita akan mengeksekusi rencana perbaikan H-01, H-02, dan H-03 secara bertahap (One Fix, One Target) pada skema DBV-87 (Zero DDL Change).
Mulai dari H-01: lakukan pembacaan kode sumber aktual, tampilkan daftar file FROZEN yang perlu saya unlock untuk H-01, dan sajikan Pre-Task Declaration beserta 5 Elemen Verbatim Planning untuk H-01.
```

---

## TEMUAN BARU SAAT EKSEKUSI

1. **`routes/inventory_return_api.py:160-163, 367-395` (`create_project_material_return` & `void_project_material_return`) — `DITUNTASKAN (SELESAI)`:**
   - Sisi `create_project_material_return` kini menghitung `total_sen` menggunakan `_round_half_up_sen(Decimal(wa_sen) * _quantize_qty(line.qty))` (menggantikan `int(round(wa_sen * qty))` float), dan sisi `void_project_material_return` menggunakan `_quantize_qty` serta `adjust_location_stock_balance` di bawah `c.lock_transaction_key(...)`.
   - Terverifikasi pada `tests/test_h01_inventory_decimal_parity.py::test_06_project_material_return_and_void_fractional_decimal_parity` (`6 passed`).
