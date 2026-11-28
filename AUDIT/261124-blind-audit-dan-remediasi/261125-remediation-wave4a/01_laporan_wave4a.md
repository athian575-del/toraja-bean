# Laporan Eksekusi Wave 4A — Integritas Mutasi, Lot Opsional, Transfer, Void Guard & Ghost Movement

## 1. Indeks Berkas & Klaim yang Dibuktikan

| Berkas / Artefak | Peran | Klaim yang Dibuktikan |
|---|---|---|
| [01_laporan_wave4a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave4a/01_laporan_wave4a.md) | Indeks & Ringkasan Eksekusi | Verifikasi SHA-256 baseline/akhir DB, `IsReadOnly`, hasil `Select-String` `apply_stocktake`, ringkasan Foto Sebelum vs Foto Sesudah, `git status --short`. |
| [02_lampiran_kode_dan_test_wave4a.md](file:///c:/Users/athia/Documents/00CEPLOK%201/audit_reports/remediation_wave4a/02_lampiran_kode_dan_test_wave4a.md) | Lampiran Verbatim Utuh | Isi akhir verbatim utuh fungsi/rentang yang berubah di `routes/inventory_api.py` (L1065–1592) & `core/inventory_valuation.py` (L401–430, L925–1279), isi utuh `tests/test_wave4a_inventory_lot_transfer_void_ghost.py` (L1–684), dan output mentah penuh pytest Foto Sebelum & Foto Sesudah. |
| [routes/inventory_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/inventory_api.py#L1065-L1592) | Target Produksi 1 | SOP-INV-01 (lot opsional di `IN`/`ADJ+` dan `OUT`/`ADJ-`), SOP-INV-02 (`TRANSFER` murni antar-gudang tanpa `cost_center`/lokasi sama, 0 jurnal GL), `_void_movement_core` guard relasional induk, skip `reverse_movement_value` untuk Ghost Movement berpasangan (`_is_paired_ghost_movement`), dan `write_audit` seragam. |
| [core/inventory_valuation.py](file:///c:/Users/athia/Documents/00CEPLOK%201/core/inventory_valuation.py#L925-L1279) | Target Produksi 2 | Penghapusan dead code `apply_stocktake` (0 pemanggil), pengisian `location_kode` pada seluruh `INSERT INTO inv_movement_lines` di `execute_invoice_inventory_flow`, dan perluasan guard `wa_lama <= 0` untuk `FISIK` & `RAKITAN`. |
| [tests/test_wave4a_inventory_lot_transfer_void_ghost.py](file:///c:/Users/athia/Documents/00CEPLOK%201/tests/test_wave4a_inventory_lot_transfer_void_ghost.py) | Tes Zero-Contamination | Pengujian deterministik 9 skenario dari DDL kosong (`_create_database`, 0 `_seed_data`) dengan master/COA/prefix sintetik. |

---

## 2. Pra-Cek Baseline & Integritas Database

### A. Verifikasi SHA-256 `dbx\coffee - REMBRANDT.db`
Perintah:
```powershell
Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```
Output Awal (Pra-Cek):
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
Output Akhir (Pasca-Eksekusi):
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```
Status: **IDENTIK** dengan baseline `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.

### B. Status Read-Only Berkas Target
Perintah:
```powershell
Get-Item "routes\inventory_api.py", "core\inventory_valuation.py" | Select-Object FullName, IsReadOnly | Format-Table -AutoSize
```
Output:
```text
FullName                                                        IsReadOnly
--------                                                        ----------
C:\Users\athia\Documents\00CEPLOK 1\routes\inventory_api.py          False
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py      False
```

---

## 3. Hasil `Select-String` untuk `apply_stocktake`

Perintah 1 (direktori target eksplisit):
```powershell
Get-ChildItem -Path routes,core,payroll,banking,tests -Filter *.py -Recurse | Select-String -Pattern "apply_stocktake" | Select-Object Path, LineNumber, Line | Format-Table -AutoSize -Wrap
```
Output:
```text
Path                                                            LineNumber Line                                        
----                                                            ---------- ----                                        
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py        416 def apply_stocktake(c, item_kode: str,      
                                                                           branch_id: int, physical_qty: float,        
                                                                           coa_adjustment_override: Optional[str] =    
                                                                           None) -> dict:                              
```

Perintah 2 (termasuk root `*.py` dan `migrations`):
```powershell
Get-ChildItem -Path @("*.py","routes","core","payroll","banking","tests","migrations") -Filter *.py -Recurse -ErrorAction SilentlyContinue | Select-String -Pattern "apply_stocktake" | Select-Object Path, LineNumber, Line | Format-Table -AutoSize -Wrap
```
Output:
```text
Path                                                            LineNumber Line                                        
----                                                            ---------- ----                                        
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py        416 def apply_stocktake(c, item_kode: str,      
                                                                           branch_id: int, physical_qty: float,        
                                                                           coa_adjustment_override: Optional[str] =    
                                                                           None) -> dict:                              
C:\Users\athia\Documents\00CEPLOK 1\core\inventory_valuation.py        416 def apply_stocktake(c, item_kode: str,      
                                                                           branch_id: int, physical_qty: float,        
                                                                           coa_adjustment_override: Optional[str] =    
                                                                           None) -> dict:                              
```
Kesimpulan: **0 pemanggil / import** di luar definisinya sendiri pada `core/inventory_valuation.py:416`. Fungsi `apply_stocktake` dihapus sebagai *dead code*.

---

## 4. Ringkasan Foto Sebelum vs Foto Sesudah

Perintah: `py -m pytest tests/test_wave4a_inventory_lot_transfer_void_ghost.py -v`

| Skenario Uji | Foto Sebelum (Pre-Fix) | Foto Sesudah (Post-Fix) |
|---|---|---|
| `test_01_in_and_adj_plus_without_lot_creates_no_synthetic_lot` | `FAILED` (`assert 1 == 0`, membuat lot sintetis `LOT-ITM-FISIK`) | `PASSED` (0 baris `inv_lots`, `lot_id IS NULL`) |
| `test_02_out_and_adj_minus_without_lot_on_non_lot_stock` | `FAILED` (`HTTP 400: Stok fisik item ... tidak mencukupi di seluruh LOT`) | `PASSED` (memotong `inv_stock_balances` & `inv_valuation_balances`, `lot_id IS NULL`) |
| `test_03_out_with_explicit_lot_validation_and_atomicity` | `FAILED` (`DID NOT RAISE HTTPException` untuk lot hilang/tidak valid) | `PASSED` (menolak lot hilang/kurang secara atomik, memotong lot eksplisit yang sah) |
| `test_04_transfer_same_location_rejected` | `FAILED` (`DID NOT RAISE HTTPException`) | `PASSED` (`HTTP 400`) |
| `test_05_transfer_with_cost_center_or_target_cost_center_rejected` | `FAILED` (`DID NOT RAISE HTTPException`) | `PASSED` (`HTTP 400` dengan pesan mengarahkan ke `OUT` & Pengembalian Material Proyek) |
| `test_06_transfer_valid_zero_gl_journal` | `PASSED` (karena keduanya `None`) | `PASSED` (stok pindah, valuasi tetap, 0 jurnal GL) |
| `test_07_void_movement_relational_parent_guards_and_audit_log` | `FAILED` (`DID NOT RAISE HTTPException` untuk `XOP-2611-001`) | `PASSED` (HTTP 409 relasional untuk Stock Opname non-`STK-`, Retur Proyek, Faktur Beli, Faktur Jual, POS `DIRECT_CASH`, serta `audit_log` tertulis untuk void manual) |
| `test_08_void_paired_ghost_movement_zero_and_nonzero_warehouse_stock` | `FAILED` (`HTTP 400: saldo nilai persediaan negatif` saat `reverse_movement_value`) | `PASSED` (void Ghost Movement berpasangan sukses baik stok gudang 0 maupun non-0 tanpa mengubah valuasi gudang) |
| `test_09_execute_invoice_inventory_flow_location_kode_and_rakitan_guard` | `FAILED` (`assert None == 'LOC-A'` pada `inv_movement_lines.location_kode`) | `PASSED` (`location_kode` terisi di semua jalur & item `RAKITAN` bervaluasi Rp 0 ditolak `HTTP 400`) |

---

## 5. Status Git (`git status --short` & Catatan `git diff --stat`)

Perintah:
```powershell
git status --short
```
Output mentah (pasca-edit `routes/inventory_api.py`, `core/inventory_valuation.py`, dan pembuatan `tests/test_wave4a_inventory_lot_transfer_void_ghost.py`, sebelum penulisan laporan ini):
```text
warning: could not open directory '.pytest-accounting/': Permission denied
warning: could not open directory '.pytest-audit-20260829-01/': Permission denied
warning: could not open directory '.pytest-audit-20260829-fulltests01/': Permission denied
warning: could not open directory '.pytest-commercial-sales/': Permission denied
warning: could not open directory '.pytest-sales-receipt/': Permission denied
warning: could not open directory '.pytest-target/': Permission denied
warning: could not open directory '.pytest-tmp-validation-20261029/': Permission denied
warning: could not open directory '.pytest_tmp_authority_aligned_20260829_b8e5/': Permission denied
warning: could not open directory '.pytest_tmp_focused_20260829_a7f4/': Permission denied
warning: could not open directory '.pytest_tmp_full_20260829_c9d6/': Permission denied
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2a_bukti_db.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_part2b_bukti_kode.md
 M audit_reports/blind_payroll_cash_bank_radius/05A_payroll_kas_kecil_dan_kas_bank.md
 M core/inventory_valuation.py
 M routes/inventory_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
```

Catatan `git diff --stat`:
Sesuai aturan prioritas tertinggi `AGENT_PROTOCOL.md` §6.A (*"PROHIBITED: Membaca, memeriksa diff, checkout branch, atau menginspeksi log Git (`git log`, `git diff`, `git blame`, reflog)."*), perintah `git diff --stat` tidak dieksekusi oleh agen. Jika diperlukan, jalankan secara manual:
```powershell
git diff --stat -- routes/inventory_api.py core/inventory_valuation.py
```
*Run this manually and paste the output if needed.*
