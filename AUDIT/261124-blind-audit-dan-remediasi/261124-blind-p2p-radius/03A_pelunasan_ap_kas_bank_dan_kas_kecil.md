# AUDIT MENDALAM P2P FILE 03A — PELUNASAN AP, INTERAKSI KAS/BANK, AUTO-DRAIN KAS KECIL (`KAS_KECIL`), POTONG DP (`POTONG_DP`), DAN ISOLASI DOMAIN `payment_out_header`

**Lingkup:** `coffeecoGL` (Skema Terkunci `DBV-87`) — Strict Read-Only (`0` Mutasi Kode/DB).
**Sumber Kebenaran Tunggal:** Kode aplikasi aktif & pembacaan langsung `dbx\coffee - REMBRANDT.db` melalui SQLite URI `mode=ro` (`SELECT` saja).

---

## BAGIAN 1 — BUKTI KESELAMATAN AWAL

### 1.1 Pengecekan Proses Server Lokal (`uvicorn` / `main.py` / `vite`)
Perintah PowerShell:
```powershell
Get-Process | Where-Object { $_.ProcessName -match 'python|uvicorn|node|vite' } | Select-Object Id, ProcessName, CommandLine; (Get-FileHash -Path 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256).Hash
```
Output mentah:
```text
   Id ProcessName CommandLine
   -- ----------- -----------
20332 node                   
20352 node                   
24708 node                   
 1008 python                 
 1736 python                 
1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
```

Verifikasi detail `CommandLine` proses `python` / `node` melalui CIM:
```powershell
Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|node|uvicorn|vite' } | Select-Object ProcessId, Name, CommandLine | Format-List
```
Output mentah:
```text
ProcessId   : 20352
Name        : node.exe
CommandLine : "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt\
              dependencies\node\bin\node.exe" "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_2
              6.1119.907.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules\@oai\artifact-tool\dist\artifact-session\h
              ost-daemon.mjs"

ProcessId   : 1736
Name        : python.exe
CommandLine : C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\extensi
              ons\ms-python.python-2026.10.0-win32-x64\python_files\run-jedi-language-server.py

ProcessId   : 24708
Name        : node.exe
CommandLine : "C:\Program Files\nodejs\\node.exe"  "C:\Program Files\nodejs\\node_modules\npm\bin\npx-cli.js" -y 
              @modelcontextprotocol/server-github

ProcessId   : 20332
Name        : node.exe
CommandLine : "node"   "C:\Users\athia\AppData\Local\npm-cache\_npx\3dfbf5a9eea4a1b3\node_modules\.bin\\..\@modelcontex
              tprotocol\server-github\dist\index.js" 

ProcessId   : 1008
Name        : python.exe
CommandLine : C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe c:\Users\athia\.antigravity-ide\extensi
              ons\ms-python.python-2026.10.0-win32-x64\python_files\lib\jedilsp\jedi\inference\compiled\subprocess\__ma
              in__.py 
              c:\Users\athia\.antigravity-ide\extensi
              ons\ms-python.python-2026.10.0-win32-x64\python_files\lib\jedilsp 
              3.14.6
```
**Status:** Tidak ada proses `uvicorn`, `main.py`, ataupun `vite` yang berjalan atau membuka database.
**SHA256 Awal `dbx\coffee - REMBRANDT.db`:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` (100% identik dengan baseline).

---

## BAGIAN 2 — BEDAH MODEL INPUT, ISOLASI DOMAIN `payment_out_header` & DATA AKTUAL DB PRODUCTION (`mode=ro`)

### 2.1 Anatomi & Kontaminasi Wadah `payment_out_header` di DB Production (`mode=ro`)

#### A. Pengelompokan Seluruh 39 Baris `payment_out_header`
Kueri SQL:
```sql
SELECT CASE
    WHEN vendor_kode IS NOT NULL THEN 'with_vendor'
    WHEN employee_kode IS NOT NULL THEN 'with_employee'
    WHEN worker_kode IS NOT NULL THEN 'with_worker'
    ELSE 'none_party'
END AS party_type, COUNT(*) AS cnt, GROUP_CONCAT(kode) AS kodes
FROM payment_out_header GROUP BY party_type
```
Hasil mentah (`COUNT: 4`):
```json
{"party_type": "none_party", "cnt": 1, "kodes": "PAYRMB-2610-011"}
{"party_type": "with_employee", "cnt": 10, "kodes": "PAYRMB-2609-005,PAYRMB-2609-006,PAYRMB-2609-007,PAYRMB-2610-004,PAYRMB-2610-009,PAYRMB-2610-016,PAYRMB-2610-017,PAYRMB-2610-018,PAYRMB-2611-001,PAYRMB-2609-010"}
{"party_type": "with_vendor", "cnt": 3, "kodes": "PAYRMB-2610-005,PAYRMB-2609-008,PAYRMB-2609-009"}
{"party_type": "with_worker", "cnt": 25, "kodes": "PAYRMB-2609-001,PAYRMB-2609-002,PAYRMB-2609-003,PAYRMB-2609-004,PAYRMB-2610-001,PAYRMB-2610-002,PAYRMB-2610-003,PAYRMB-2610-006,PAYRMB-2610-007,PAYRMB-2610-008,PAYRMB-2610-010,PAYRMB-2610-012,PAYRMB-2610-013,PAYRMB-2610-014,PAYRMB-2610-015,PAYRMB-2610-019,PAYRMB-2610-020,PAYRMB-2610-021,PAYRMB-2610-022,PAYRMB-2610-023,PAYRMB-2610-024,PAYRMB-2610-025,PAYRMB-2610-026,PAYRMB-2611-002,PAYRMB-2611-003"}
```

Kueri SQL pemetaan lengkap seluruh 39 baris `payment_out_header` beserta jumlah baris `payment_out_lines` (`n_pol`) dan `payroll_payment_lines` (`n_ppl`):
```sql
SELECT p.kode, p.tanggal, p.vendor_kode, p.employee_kode, p.worker_kode,
    p.payment_method_kode, p.bank_account_kode, p.sumber_dana_kode, p.nominal_total, p.status, p.journal_kode, p.created_by,
    (SELECT COUNT(*) FROM payment_out_lines pol WHERE pol.header_kode = p.kode) AS n_pol,
    (SELECT COUNT(*) FROM payroll_payment_lines ppl WHERE ppl.header_kode = p.kode) AS n_ppl
FROM payment_out_header p
ORDER BY p.tanggal, p.kode
```
Hasil mentah (`COUNT: 39`):
```json
{"kode": "PAYRMB-2609-008", "tanggal": "2026-09-14", "vendor_kode": "SUPRMB-CAS006", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "sumber_dana_kode": null, "nominal_total": 18000000, "status": "POSTED", "journal_kode": "PAYRMB-2609-008", "created_by": "system", "n_pol": 1, "n_ppl": 0}
{"kode": "PAYRMB-2609-006", "tanggal": "2026-09-15", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 18000000, "status": "POSTED", "journal_kode": "PAYRMB-2609-006", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2609-009", "tanggal": "2026-09-15", "vendor_kode": "SUPRMB-CAS006", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "sumber_dana_kode": null, "nominal_total": 12000000, "status": "POSTED", "journal_kode": "PAYRMB-2609-009", "created_by": "system", "n_pol": 1, "n_ppl": 0}
{"kode": "PAYRMB-2609-001", "tanggal": "2026-09-19", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 261900000, "status": "POSTED", "journal_kode": "PAYRMB-2609-001", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2609-005", "tanggal": "2026-09-19", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 94250000, "status": "POSTED", "journal_kode": "PAYRMB-2609-005", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2609-002", "tanggal": "2026-09-26", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 45000000, "status": "POSTED", "journal_kode": "PAYRMB-2609-002", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2609-003", "tanggal": "2026-09-26", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 279250000, "status": "POSTED", "journal_kode": "PAYRMB-2609-003", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 3}
{"kode": "PAYRMB-2609-004", "tanggal": "2026-09-26", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 301400000, "status": "POSTED", "journal_kode": "PAYRMB-2609-004", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2609-007", "tanggal": "2026-09-26", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 68250000, "status": "VOID", "journal_kode": "PAYRMB-2609-007", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2609-010", "tanggal": "2026-09-26", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 83250000, "status": "POSTED", "journal_kode": "PAYRMB-2609-010", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-001", "tanggal": "2026-10-03", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 148000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-001", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-002", "tanggal": "2026-10-03", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 392000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-002", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 4}
{"kode": "PAYRMB-2610-003", "tanggal": "2026-10-03", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 285900000, "status": "POSTED", "journal_kode": "PAYRMB-2610-003", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-004", "tanggal": "2026-10-03", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 94500000, "status": "POSTED", "journal_kode": "PAYRMB-2610-004", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-005", "tanggal": "2026-10-08", "vendor_kode": "SUPRMB-HID002", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "sumber_dana_kode": null, "nominal_total": 4000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-005", "created_by": "system", "n_pol": 1, "n_ppl": 0}
{"kode": "PAYRMB-2610-006", "tanggal": "2026-10-10", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 120000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-006", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-007", "tanggal": "2026-10-10", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 222400000, "status": "POSTED", "journal_kode": "PAYRMB-2610-007", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-008", "tanggal": "2026-10-10", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 475250000, "status": "POSTED", "journal_kode": "PAYRMB-2610-008", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 4}
{"kode": "PAYRMB-2610-009", "tanggal": "2026-10-10", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 90000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-009", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-010", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-KAS004", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 137500000, "status": "POSTED", "journal_kode": "PAYRMB-2610-010", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-011", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": null, "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 577300000, "status": "VOID", "journal_kode": null, "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 6}
{"kode": "PAYRMB-2610-012", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 119750000, "status": "POSTED", "journal_kode": "PAYRMB-2610-012", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-013", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 123750000, "status": "POSTED", "journal_kode": "PAYRMB-2610-013", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-014", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 114000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-014", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-015", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 219800000, "status": "POSTED", "journal_kode": "PAYRMB-2610-015", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-016", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 42000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-016", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-017", "tanggal": "2026-10-24", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 90750000, "status": "POSTED", "journal_kode": "PAYRMB-2610-017", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-019", "tanggal": "2026-10-24", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 38500000, "status": "POSTED", "journal_kode": "PAYRMB-2610-019", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-020", "tanggal": "2026-10-24", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 62250000, "status": "POSTED", "journal_kode": "PAYRMB-2610-020", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-021", "tanggal": "2026-10-24", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-NAH001", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 133500000, "status": "POSTED", "journal_kode": "PAYRMB-2610-021", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-022", "tanggal": "2026-10-24", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 56400000, "status": "POSTED", "journal_kode": "PAYRMB-2610-022", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-023", "tanggal": "2026-10-24", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 288500000, "status": "POSTED", "journal_kode": "PAYRMB-2610-023", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-024", "tanggal": "2026-10-24", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-TUK007", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 122250000, "status": "POSTED", "journal_kode": "PAYRMB-2610-024", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-018", "tanggal": "2026-10-31", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 55000000, "status": "POSTED", "journal_kode": "PAYRMB-2610-018", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2610-025", "tanggal": "2026-10-31", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 271900000, "status": "POSTED", "journal_kode": "PAYRMB-2610-025", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2610-026", "tanggal": "2026-10-31", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 579500000, "status": "POSTED", "journal_kode": "PAYRMB-2610-026", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 5}
{"kode": "PAYRMB-2611-001", "tanggal": "2026-11-09", "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 57000000, "status": "POSTED", "journal_kode": "PAYRMB-2611-001", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 1}
{"kode": "PAYRMB-2611-002", "tanggal": "2026-11-09", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-IMA006", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 271900000, "status": "POSTED", "journal_kode": "PAYRMB-2611-002", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 2}
{"kode": "PAYRMB-2611-003", "tanggal": "2026-11-09", "vendor_kode": null, "employee_kode": null, "worker_kode": "TKGRMB-WAR003", "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "sumber_dana_kode": "SD-BNKRMB-BCA001", "nominal_total": 629750000, "status": "POSTED", "journal_kode": "PAYRMB-2611-003", "created_by": "ADMIN01", "n_pol": 0, "n_ppl": 5}
```
Fakta kunci wadah `payment_out_header` di DB Production:
- Dari 39 baris `payment_out_header`, **36 baris (92,3%)** adalah pembayaran **Payroll** (10 `with_employee` + 25 `with_worker` + 1 `none_party`), dan **hanya 3 baris (7,7%)** yang merupakan pelunasan AP (`with_vendor`).
- Seluruh 3 baris pelunasan AP (`PAYRMB-2609-008`, `PAYRMB-2609-009`, `PAYRMB-2610-005`) memakai metode `KAS_KECIL` dengan pemegang `EMPRMB-SIS001`. **Belum ada satu pun** transaksi `TRANSFER`, `TUNAI`, ataupun `POTONG_DP` di tabel `payment_out_header` untuk vendor AP.

#### B. Data Verbatim 3 Baris Vendor AP (`with_vendor`) Beserta `payment_out_lines`, `petty_cash_lines`, dan `journal_lines`

1. **`payment_out_header` (3 baris `with_vendor`):**
```sql
SELECT * FROM payment_out_header WHERE vendor_kode IS NOT NULL ORDER BY tanggal, kode
```
```json
{"kode": "PAYRMB-2609-008", "tanggal": "2026-09-14", "vendor_kode": "SUPRMB-CAS006", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "mata_uang_kode": "IDR", "kurs": "1.00", "nominal_total": 18000000, "keterangan": "Pelunasan Faktur NOTA SISWANTO", "no_ref_eksternal": "POTONG KASBON BELANJA", "journal_kode": "PAYRMB-2609-008", "status": "POSTED", "sumber_dana_kode": null, "status_pencairan": "TIDAK_BERLAKU", "created_at": "2026-10-11 14:39:03", "created_by": "system", "branch_id": 10000, "link_01": null, "link_02": null, "anchor_1": null, "anchor_2": null, "print_count": 0, "last_printed_at": ""}
{"kode": "PAYRMB-2609-009", "tanggal": "2026-09-15", "vendor_kode": "SUPRMB-CAS006", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "mata_uang_kode": "IDR", "kurs": "1.00", "nominal_total": 12000000, "keterangan": "Pelunasan Faktur INVRMB-2609-001", "no_ref_eksternal": "JAYA KARUNG", "journal_kode": "PAYRMB-2609-009", "status": "POSTED", "sumber_dana_kode": null, "status_pencairan": "TIDAK_BERLAKU", "created_at": "2026-10-14 12:58:08", "created_by": "system", "branch_id": 10000, "link_01": null, "link_02": null, "anchor_1": null, "anchor_2": null, "print_count": 0, "last_printed_at": ""}
{"kode": "PAYRMB-2610-005", "tanggal": "2026-10-08", "vendor_kode": "SUPRMB-HID002", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "payment_method_kode": "KAS_KECIL", "bank_account_kode": null, "mata_uang_kode": "IDR", "kurs": "1.00", "nominal_total": 4000000, "keterangan": "transfer kas pembayaran 8 Oktober 2026", "no_ref_eksternal": "", "journal_kode": "PAYRMB-2610-005", "status": "POSTED", "sumber_dana_kode": null, "status_pencairan": "TIDAK_BERLAKU", "created_at": "2026-10-08 05:40:07", "created_by": "system", "branch_id": 10000, "link_01": null, "link_02": null, "anchor_1": null, "anchor_2": null, "print_count": 0, "last_printed_at": ""}
```

2. **`payment_out_lines` (seluruh isi tabel):**
```sql
SELECT * FROM payment_out_lines WHERE header_kode IN ('PAYRMB-2609-008','PAYRMB-2609-009','PAYRMB-2610-005') ORDER BY header_kode, id
```
```json
{"header_kode": "PAYRMB-2609-008", "id": 1, "purchase_invoice_kode": "NOTA SISWANTO", "kasbon_kode": null, "nominal_alokasi": 18000000, "keterangan": "Pelunasan Faktur NOTA SISWANTO", "branch_id": 10000, "created_at": "2026-10-11 14:39:03", "link_02": null}
{"header_kode": "PAYRMB-2609-009", "id": 1, "purchase_invoice_kode": "INVRMB-2609-001", "kasbon_kode": null, "nominal_alokasi": 12000000, "keterangan": "Pelunasan Faktur INVRMB-2609-001", "branch_id": 10000, "created_at": "2026-10-14 12:58:08", "link_02": null}
{"header_kode": "PAYRMB-2610-005", "id": 1, "purchase_invoice_kode": "INVRMB-2610-001", "kasbon_kode": null, "nominal_alokasi": 4000000, "keterangan": "transfer kas pembayaran 8 Oktober 2026", "branch_id": 10000, "created_at": "2026-10-08 05:40:07", "link_02": null}
```

3. **`petty_cash_lines` dan induk `petty_cash` terkait:**
```sql
SELECT * FROM petty_cash_lines WHERE no_nota IN ('PAYRMB-2609-008','PAYRMB-2609-009','PAYRMB-2610-005') ORDER BY petty_cash_index_id, id
```
```json
{"petty_cash_index_id": "KKCRMB-2609-011", "id": 2, "tanggal_nota": "2026-09-14", "no_nota": "PAYRMB-2609-008", "keterangan": "Bayar Pembelian via Kas Kecil: PAYRMB-2609-008", "nominal": 18000000, "coa_kode": "2200010", "cost_center": null, "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "system", "created_at": "2026-10-11 14:39:03", "link_02": null}
{"petty_cash_index_id": "KKCRMB-2609-011", "id": 3, "tanggal_nota": "2026-09-15", "no_nota": "PAYRMB-2609-009", "keterangan": "Bayar Pembelian via Kas Kecil: PAYRMB-2609-009", "nominal": 12000000, "coa_kode": "2200010", "cost_center": null, "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "system", "created_at": "2026-10-14 12:58:08", "link_02": null}
{"petty_cash_index_id": "KKCRMB-2610-001", "id": 1, "tanggal_nota": "2026-10-08", "no_nota": "PAYRMB-2610-005", "keterangan": "Bayar Pembelian via Kas Kecil: PAYRMB-2610-005", "nominal": 4000000, "coa_kode": "2200010", "cost_center": null, "rab_komponen_kode": null, "rab_ref_meta": "", "created_by": "system", "created_at": "2026-10-08 05:40:07", "link_02": null}
```
Induk `petty_cash`:
```sql
SELECT index_id, tanggal, tipe, employee_kode, worker_kode, nominal, status, ref_bank_index, bank_account_kode, branch_id, is_void, is_active FROM petty_cash WHERE index_id IN (SELECT petty_cash_index_id FROM petty_cash_lines WHERE no_nota IN ('PAYRMB-2609-008','PAYRMB-2609-009','PAYRMB-2610-005')) ORDER BY tanggal, index_id
```
```json
{"index_id": "KKCRMB-2609-011", "tanggal": "2026-09-15", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "nominal": 50600000, "status": "PARTIAL", "ref_bank_index": "BSLRMB-2609-016", "bank_account_kode": "BNKRMB-BCA001", "branch_id": 10000, "is_void": 0, "is_active": 1}
{"index_id": "KKCRMB-2610-001", "tanggal": "2026-09-15", "tipe": "KELUAR", "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "nominal": 50000000, "status": "LUNAS", "ref_bank_index": "BSLRMB-2609-014", "bank_account_kode": "BNKRMB-BCA001", "branch_id": 10000, "is_void": 0, "is_active": 1}
```
**Temuan Empiris dari Data DB Nyata:** `PAYRMB-2609-008` bertanggal bayar `2026-09-14` telah menyedot amplop `KKCRMB-2609-011` yang baru dicairkan tanggal `2026-09-15` (1 hari *sebelum* tanggal pencairan kas kecilnya). Ini membuktikan celah *time-shift* auto-drain `KAS_KECIL` sudah pernah terjadi di DB produksi. Selain itu, `PAYRMB-2610-005` tercatat memakai `KAS_KECIL` dengan keterangan `"transfer kas pembayaran 8 Oktober 2026"` — dan semua baris `petty_cash_lines` yang disisipkan oleh pelunasan AP merekam `created_by = "system"`.

4. **`journal_header` dan `journal_lines` untuk ke-3 baris `with_vendor`:**
```sql
SELECT * FROM journal_header WHERE kode IN ('PAYRMB-2609-008','PAYRMB-2609-009','PAYRMB-2610-005','PAYRMB-2610-011') OR source_kode IN ('PAYRMB-2609-008','PAYRMB-2609-009','PAYRMB-2610-005','PAYRMB-2610-011')
```
```json
{"kode": "PAYRMB-2610-005", "tanggal": "2026-10-08", "modul": "PURCHASE_PAYMENT", "keterangan": "Payment Out: transfer kas pembayaran 8 Oktober 2026", "created_at": "2026-10-08 05:40:07", "created_by": "system", "is_void": 0, "void_at": "", "void_by": "", "void_reason": "", "approved_by": "", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "source_type": "payment_out_header", "source_kode": "PAYRMB-2610-005", "updated_at": null, "updated_by": null, "no_ref_eksternal": "", "reversal_of_kode": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "PAYRMB-2609-008", "tanggal": "2026-09-14", "modul": "PURCHASE_PAYMENT", "keterangan": "Payment Out: Pelunasan Faktur NOTA SISWANTO", "created_at": "2026-10-11 14:39:03", "created_by": "system", "is_void": 0, "void_at": "", "void_by": "", "void_reason": "", "approved_by": "", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-008", "updated_at": null, "updated_by": null, "no_ref_eksternal": "", "reversal_of_kode": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
{"kode": "PAYRMB-2609-009", "tanggal": "2026-09-15", "modul": "PURCHASE_PAYMENT", "keterangan": "Payment Out: Pelunasan Faktur INVRMB-2609-001", "created_at": "2026-10-14 12:58:08", "created_by": "system", "is_void": 0, "void_at": "", "void_by": "", "void_reason": "", "approved_by": "", "branch_id": 10000, "link_01": null, "is_synced": 0, "synced_at": null, "source_type": "payment_out_header", "source_kode": "PAYRMB-2609-009", "updated_at": null, "updated_by": null, "no_ref_eksternal": "", "reversal_of_kode": null, "version": 1, "is_active": 1, "anchor_1": null, "anchor_2": null, "link_02": null, "print_count": 0, "last_printed_at": ""}
```
```sql
SELECT * FROM journal_lines WHERE header_kode IN ('PAYRMB-2609-008','PAYRMB-2609-009','PAYRMB-2610-005','PAYRMB-2610-011') ORDER BY header_kode, id
```
```json
{"header_kode": "PAYRMB-2609-008", "id": 1, "coa_kode": "1125020", "debit": 0, "kredit": 18000000, "keterangan": "Pembayaran via Kas Kecil: PAYRMB-2609-008", "cost_center": null, "customer_kode": null, "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "created_at": "2026-10-11 14:39:03", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"header_kode": "PAYRMB-2609-008", "id": 2, "coa_kode": "2200010", "debit": 18000000, "kredit": 0, "keterangan": "Pelunasan NOTA SISWANTO", "cost_center": null, "customer_kode": null, "vendor_kode": "SUPRMB-CAS006", "employee_kode": null, "worker_kode": null, "created_at": "2026-10-11 14:39:03", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"header_kode": "PAYRMB-2609-009", "id": 1, "coa_kode": "1125020", "debit": 0, "kredit": 12000000, "keterangan": "Pembayaran via Kas Kecil: PAYRMB-2609-009", "cost_center": null, "customer_kode": null, "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "created_at": "2026-10-14 12:58:08", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"header_kode": "PAYRMB-2609-009", "id": 2, "coa_kode": "2200010", "debit": 12000000, "kredit": 0, "keterangan": "Pelunasan INVRMB-2609-001", "cost_center": null, "customer_kode": null, "vendor_kode": "SUPRMB-CAS006", "employee_kode": null, "worker_kode": null, "created_at": "2026-10-14 12:58:08", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"header_kode": "PAYRMB-2610-005", "id": 1, "coa_kode": "1125020", "debit": 0, "kredit": 4000000, "keterangan": "Pembayaran via Kas Kecil: PAYRMB-2610-005", "cost_center": null, "customer_kode": null, "vendor_kode": null, "employee_kode": "EMPRMB-SIS001", "worker_kode": null, "created_at": "2026-10-08 05:40:07", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
{"header_kode": "PAYRMB-2610-005", "id": 2, "coa_kode": "2200010", "debit": 4000000, "kredit": 0, "keterangan": "Pelunasan INVRMB-2610-001", "cost_center": null, "customer_kode": null, "vendor_kode": "SUPRMB-HID002", "employee_kode": null, "worker_kode": null, "created_at": "2026-10-08 05:40:07", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_01": null, "link_02": null}
```

#### C. Investigasi Khusus 1 Baris `none_party` (`PAYRMB-2610-011`)
Baris penuh `payment_out_header`:
```sql
SELECT * FROM payment_out_header WHERE vendor_kode IS NULL AND employee_kode IS NULL AND worker_kode IS NULL
```
```json
{"kode": "PAYRMB-2610-011", "tanggal": "2026-10-17", "vendor_kode": null, "employee_kode": null, "worker_kode": null, "payment_method_kode": "TRANSFER", "bank_account_kode": "BNKRMB-BCA001", "mata_uang_kode": "IDR", "kurs": "1.00", "nominal_total": 577300000, "keterangan": "", "no_ref_eksternal": "", "journal_kode": null, "status": "VOID", "sumber_dana_kode": "SD-BNKRMB-BCA001", "status_pencairan": "TIDAK_BERLAKU", "created_at": "2026-10-17 09:20:31", "created_by": "ADMIN01", "branch_id": 10000, "link_01": null, "link_02": null, "anchor_1": null, "anchor_2": null, "print_count": 0, "last_printed_at": ""}
```
`journal_header` dan `journal_lines`:
- Kueri `SELECT * FROM journal_header WHERE kode='PAYRMB-2610-011' OR source_kode='PAYRMB-2610-011'` menghasilkan **`0` baris** (`journal_kode` bernilai `null`).
- Kueri `SELECT * FROM payment_out_lines WHERE header_kode = 'PAYRMB-2610-011'` menghasilkan **`0` baris**.
- Kueri `payroll_payment_lines` (`COUNT: 6`):
```sql
SELECT * FROM payroll_payment_lines WHERE header_kode = 'PAYRMB-2610-011' ORDER BY id
```
```json
{"header_kode": "PAYRMB-2610-011", "id": 1, "gaji_header_kode": null, "upah_header_kode": "UPHRMB-2610-012", "gaji_mingguan_header_kode": null, "line_id": 1, "nominal": 114000000, "keterangan": "", "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-17 09:20:31", "created_by": "ADMIN01", "updated_at": "2026-10-17 09:33:45", "updated_by": "ADMIN01"}
{"header_kode": "PAYRMB-2610-011", "id": 2, "gaji_header_kode": null, "upah_header_kode": "UPHRMB-2610-009", "gaji_mingguan_header_kode": null, "line_id": 1, "nominal": 116000000, "keterangan": "", "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-17 09:20:31", "created_by": "ADMIN01", "updated_at": "2026-10-17 09:33:45", "updated_by": "ADMIN01"}
{"header_kode": "PAYRMB-2610-011", "id": 3, "gaji_header_kode": null, "upah_header_kode": "UPHRMB-2610-010", "gaji_mingguan_header_kode": null, "line_id": 1, "nominal": 123750000, "keterangan": "", "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-17 09:20:31", "created_by": "ADMIN01", "updated_at": "2026-10-17 09:33:45", "updated_by": "ADMIN01"}
{"header_kode": "PAYRMB-2610-011", "id": 4, "gaji_header_kode": null, "upah_header_kode": "UPHRMB-2610-011", "gaji_mingguan_header_kode": null, "line_id": 1, "nominal": 3750000, "keterangan": "", "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-17 09:20:31", "created_by": "ADMIN01", "updated_at": "2026-10-17 09:33:45", "updated_by": "ADMIN01"}
{"header_kode": "PAYRMB-2610-011", "id": 5, "gaji_header_kode": null, "upah_header_kode": "UPHRMB-2610-013", "gaji_mingguan_header_kode": null, "line_id": 1, "nominal": 69500000, "keterangan": "", "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-17 09:20:31", "created_by": "ADMIN01", "updated_at": "2026-10-17 09:33:45", "updated_by": "ADMIN01"}
{"header_kode": "PAYRMB-2610-011", "id": 6, "gaji_header_kode": null, "upah_header_kode": "UPHRMB-2610-013", "gaji_mingguan_header_kode": null, "line_id": 2, "nominal": 150300000, "keterangan": "", "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-17 09:20:31", "created_by": "ADMIN01", "updated_at": "2026-10-17 09:33:45", "updated_by": "ADMIN01"}
```
Jejak `audit_log` dan `upah_header`:
```sql
SELECT * FROM audit_log WHERE record_id = 'PAYRMB-2610-011'
```
```json
{"id": 632, "table_name": "payment_out_header", "record_id": "PAYRMB-2610-011", "action": "INSERT", "old_value": null, "new_value": "{\"kode\": \"PAYRMB-2610-011\", \"tanggal\": \"2026-10-17\", \"vendor_kode\": null, \"employee_kode\": null, \"worker_kode\": null, \"payment_method_kode\": \"TRANSFER\", \"bank_account_kode\": \"BNKRMB-BCA001\", \"mata_uang_kode\": \"IDR\", \"kurs\": \"1.00\", \"nominal_total\": 577300000, \"keterangan\": \"\", \"no_ref_eksternal\": \"\", \"journal_kode\": null, \"status\": \"DRAFT\", \"sumber_dana_kode\": \"SD-BNKRMB-BCA001\", \"status_pencairan\": \"TIDAK_BERLAKU\", \"created_at\": \"2026-10-17 09:20:31\", \"created_by\": \"ADMIN01\", \"branch_id\": 10000, \"link_01\": null, \"link_02\": null, \"anchor_1\": null, \"anchor_2\": null, \"print_count\": 0, \"last_printed_at\": \"\"}", "user": "ADMIN01", "timestamp": "2026-10-17 09:20:31", "branch_id": 10000, "link_02": null}
{"id": 633, "table_name": "payment_out_header", "record_id": "PAYRMB-2610-011", "action": "UPDATE", "old_value": "{\"kode\": \"PAYRMB-2610-011\", \"tanggal\": \"2026-10-17\", \"vendor_kode\": null, \"employee_kode\": null, \"worker_kode\": null, \"payment_method_kode\": \"TRANSFER\", \"bank_account_kode\": \"BNKRMB-BCA001\", \"mata_uang_kode\": \"IDR\", \"kurs\": \"1.00\", \"nominal_total\": 577300000, \"keterangan\": \"\", \"no_ref_eksternal\": \"\", \"journal_kode\": null, \"status\": \"DRAFT\", \"sumber_dana_kode\": \"SD-BNKRMB-BCA001\", \"status_pencairan\": \"TIDAK_BERLAKU\", \"created_at\": \"2026-10-17 09:20:31\", \"created_by\": \"ADMIN01\", \"branch_id\": 10000, \"link_01\": null, \"link_02\": null, \"anchor_1\": null, \"anchor_2\": null, \"print_count\": 0, \"last_printed_at\": \"\"}", "new_value": "{\"kode\": \"PAYRMB-2610-011\", \"tanggal\": \"2026-10-17\", \"vendor_kode\": null, \"employee_kode\": null, \"worker_kode\": null, \"payment_method_kode\": \"TRANSFER\", \"bank_account_kode\": \"BNKRMB-BCA001\", \"mata_uang_kode\": \"IDR\", \"kurs\": \"1.00\", \"nominal_total\": 577300000, \"keterangan\": \"\", \"no_ref_eksternal\": \"\", \"journal_kode\": null, \"status\": \"VOID\", \"sumber_dana_kode\": \"SD-BNKRMB-BCA001\", \"status_pencairan\": \"TIDAK_BERLAKU\", \"created_at\": \"2026-10-17 09:20:31\", \"created_by\": \"ADMIN01\", \"branch_id\": 10000, \"link_01\": null, \"link_02\": null, \"anchor_1\": null, \"anchor_2\": null, \"print_count\": 0, \"last_printed_at\": \"\"}", "user": "ADMIN01", "timestamp": "2026-10-17 09:33:45", "branch_id": 10000, "link_02": null}
```
```sql
SELECT kode, tanggal, status, group_id FROM upah_header WHERE kode IN ('UPHRMB-2610-009','UPHRMB-2610-010','UPHRMB-2610-011','UPHRMB-2610-012','UPHRMB-2610-013') ORDER BY kode
```
- **Asal Modul `PAYRMB-2610-011`:** Berasal dari modul **Payroll Payment** (`PayrollPaymentService.create_draft` pada `payroll/services/payroll_payment_service.py:L455-550`), dibuat pada `2026-10-17 09:20:31` sebagai **draf pembayaran upah kolektif** untuk 6 baris dari 5 dokumen `upah_header` (`UPHRMB-2610-009`, `010`, `011`, `012`, `013`) lintas 4 kelompok kerja (`group_id` 6, 5, 3, 1), di mana `upah_lines.worker_kode` bernilai `NULL` (memakai `member_id`) dan penerima mandor tidak diisi, sehingga ketiga kolom pihak (`vendor_kode`, `employee_kode`, `worker_kode`) tetap `NULL`. Pada `2026-10-17 09:33:45` (`13` menit kemudian), draf tersebut dibatalkan (`PayrollPaymentService.void`, `L655-685`) menjadi `VOID` sebelum sempat diposting ke jurnal (`journal_kode=null`).
- **Apakah lolos masuk ke daftar `get_payments_out`?** **TIDAK.** Kueri `get_payments_out` (`routes/purchase_api.py:L1826-1830`) memfilter `(p.vendor_kode IS NOT NULL OR EXISTS (SELECT 1 FROM payment_out_lines pol WHERE pol.header_kode = p.kode AND pol.purchase_invoice_kode IS NOT NULL))`. Karena `PAYRMB-2610-011` memiliki `vendor_kode IS NULL` dan `0` baris di `payment_out_lines`, ia tersaring keluar dari register pembelian.

#### D. Isi Lengkap Master `payment_methods`, `sumber_dana`, `bank_accounts`, `coa` (Kas/Bank/KK), dan `settings`
```sql
SELECT * FROM payment_methods ORDER BY kode
```
```json
{"kode": "CASH_BANK", "label": "Kas / Bank", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 0, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "KAS_KECIL", "label": "Kas Kecil", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "POTONG_DP", "label": "Potong Uang Muka", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 1, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "TRANSFER", "label": "Transfer Bank", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 0, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
{"kode": "TUNAI", "label": "Tunai", "is_active": 1, "akun_debet_default": "", "akun_kredit_default": "", "is_non_cash": 0, "default_coa_kode": null, "anchor_1": null, "anchor_2": null, "created_at": "2026-09-19 06:26:39", "created_by": "system", "link_02": null}
```
```sql
SELECT * FROM sumber_dana ORDER BY kode
```
```json
{"kode": "SD-BNKRMB-BCA001", "nama": "BCA PROYEK - 1270290350", "jenis": "BANK", "coa_kode": "1110010", "bank_account_kode": "BNKRMB-BCA001", "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:43:08", "updated_by": "PROD_AUDIT_POST_FIX"}
{"kode": "SD-KAS", "nama": "Kas Operasional", "jenis": "CASH", "coa_kode": "1100010", "bank_account_kode": null, "is_active": 1, "branch_id": 10000, "anchor_1": null, "anchor_2": null, "link_01": null, "link_02": null, "created_at": "2026-10-04 12:36:18", "created_by": "system", "updated_at": "2026-11-17 16:26:53", "updated_by": "PROD_AUDIT_POST_FIX"}
```
```sql
SELECT * FROM bank_accounts
```
```json
{"id": 1, "kode": "BNKRMB-BCA001", "bank_nama": "BCA PROYEK", "no_rekening": "1270290350", "nama_rekening": "RUSTAM TANAMAS", "coa_kode": "1110010", "is_active": 1, "created_at": "2026-09-20 04:04:59", "created_by": "system", "updated_at": null, "updated_by": null, "branch_id": 10000, "link_02": null}
```
```sql
SELECT kode, nama, anchor_1, anchor_2, is_leaf, is_active FROM coa WHERE anchor_1 IN ('ROLE_CASH_PHYSICAL','ROLE_CASH','ROLE_BANK_ACCOUNT') OR kode IN ('1100010','1110010','1125020') ORDER BY kode
```
```json
{"kode": "1100010", "nama": "Kas Kantor", "anchor_1": "ROLE_CASH_PHYSICAL", "anchor_2": null, "is_leaf": 1, "is_active": 1}
{"kode": "1100011", "nama": "Kas Kecil Proyek / Lapangan", "anchor_1": "ROLE_CASH_PHYSICAL", "anchor_2": null, "is_leaf": 1, "is_active": 1}
{"kode": "1110010", "nama": "Bank Operasional 1270290350", "anchor_1": "ROLE_BANK_ACCOUNT", "anchor_2": null, "is_leaf": 1, "is_active": 1}
{"kode": "1110011", "nama": "Bank Payroll", "anchor_1": "ROLE_BANK_ACCOUNT", "anchor_2": null, "is_leaf": 1, "is_active": 1}
{"kode": "1125020", "nama": "Dana Kerja / Uang Muka Operasional", "anchor_1": "ROLE_ADVANCE_EMPLOYEE", "anchor_2": null, "is_leaf": 1, "is_active": 1}
```
```sql
SELECT key, value FROM settings WHERE key IN ('akun_kas','akun_kas_kecil','akun_hutang','akun_um_vendor','current_branch_id','head_branch_id') ORDER BY key
```
```json
{"key": "akun_hutang", "value": "2200010"}
{"key": "akun_kas", "value": "1100010"}
{"key": "akun_kas_kecil", "value": "1125020"}
{"key": "akun_um_vendor", "value": "1150010"}
{"key": "current_branch_id", "value": "10000"}
{"key": "head_branch_id", "value": "10000"}
```

---

### 2.2 Validasi Pydantic (`PaymentOutBody`, `PaymentAllocation`) & Isolasi Domain

#### Kutipan Kode Verbatim — `routes/purchase_api.py:L141-204`
```python
141: class PaymentAllocation(BaseModel):
142:     invoice_kode: Optional[str] = None
143:     kasbon_kode: Optional[str] = None
144:     nominal_alokasi: Decimal
145:     keterangan: str = ''
146: 
147:     @field_validator('invoice_kode', 'kasbon_kode', mode='before')
148:     @classmethod
149:     def empty_str_to_none(cls, v):
150:         if isinstance(v, str) and not v.strip():
151:             return None
152:         return v
153: 
154:     @field_validator('nominal_alokasi', mode='after')
155:     @classmethod
156:     def prevent_negative_money(cls, v: Decimal):
157:         if v <= 0:
158:             raise ValueError("Nominal alokasi harus lebih besar dari 0.")
159:         return v
160: 
161: class PaymentOutBody(BaseModel):
162:     tanggal: str
163:     vendor_kode: Optional[str] = None
164:     employee_kode: Optional[str] = None
165:     worker_kode: Optional[str] = None
166:     payment_method_kode: str
167:     bank_account_kode: Optional[str] = None
168:     settlement_coa_kode: Optional[str] = None
169:     mata_uang_kode: str = 'IDR'
170:     kurs: str = '1.00'
171:     nominal_total: Decimal
172:     keterangan: str = ''
173:     no_ref_eksternal: Optional[str] = ''
174:     lines: List[PaymentAllocation]
175: 
176:     @field_validator('vendor_kode', 'employee_kode', 'worker_kode', 'bank_account_kode', 'settlement_coa_kode', mode='before')
177:     @classmethod
178:     def empty_str_to_none(cls, v):
179:         if isinstance(v, str) and not v.strip():
180:             return None
181:         return v
182: 
183:     @model_validator(mode='before')
184:     @classmethod
185:     def validate_payment_out_bank(cls, data: Any) -> Any:
186:         if isinstance(data, dict):
187:             if 'bank_account_id' in data and data['bank_account_id'] is not None:
188:                 raise ValueError("Gunakan 'bank_account_kode' (TEXT). Payload dengan 'bank_account_id' (INTEGER) ditolak.")
189:             metode = str(data.get('payment_method_kode', '') or '').upper().strip()
190:             bank = data.get('bank_account_kode')
191:             bank_str = str(bank).strip() if bank is not None else ""
192:             if metode == 'TRANSFER' and not bank_str:
193:                 raise ValueError("Pembayaran dengan metode TRANSFER mewajibkan pemilihan rekening bank asal (bank_account_kode).")
194:             if metode in ('POTONG_DP', 'KAS_KECIL', 'CASH', 'TUNAI'):
195:                 data['bank_account_kode'] = None
196:         return data
197: 
198:     @field_validator('nominal_total', mode='after')
199:     @classmethod
200:     def prevent_negative_money(cls, v: Decimal):
201:         if v <= 0:
202:             raise ValueError("Nominal pembayaran harus lebih besar dari 0.")
203:         return v
```

#### Kutipan Kode Verbatim — `routes/purchase_api.py:L1640-1653` & `L1794-1847`
```python
1640:         # ── GUARD: Domain Isolation Barrier (PUR-04 / Flaw #10 Domain Leakage) ──
1641:         # Mencegah pembatalan silang untuk dokumen Payroll Tenaga Kerja / Gaji dari modul Pembelian.
1642:         is_payroll = bool(pay.get('worker_kode')) or bool(_scalar(
1643:             c,
1644:             "SELECT 1 FROM payroll_payment_lines WHERE header_kode=? LIMIT 1",
1645:             (pay_kode,)
1646:         ))
1647:         if is_payroll:
1648:             raise HTTPException(
1649:                 400,
1650:                 "Dokumen ini adalah bukti pembayaran Payroll / Upah Tenaga Kerja dan tidak dapat dibatalkan dari modul Pembelian."
1651:             )
1652:         # ────────────────────────────────────────────────────────────────────
```
```python
1794: @router.get("/purchase/payments-out")
1795: def get_payments_out(
1796:     vendor_kode: Optional[str] = None,
1797:     status: Optional[str] = None,
1798:     periode: Optional[str] = None,
1799: ):
1800:     wheres = []
1801:     params = []
1802:     if vendor_kode:
1803:         wheres.append("p.vendor_kode=?")
1804:         params.append(vendor_kode)
1805:     if status:
1806:         wheres.append("p.status=?")
1807:         params.append(status)
1808:     if periode:
1809:         wheres.append("p.tanggal LIKE ?")
1810:         params.append(f"{periode}%")
1811:     elif not vendor_kode and not status:
1812:         # [ANTI-OOM GUARD] Jika tidak ada filter apapun, batasi ke 30 hari terakhir
1813:         cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
1814:         wheres.append("p.tanggal >= ?")
1815:         params.append(cutoff)
1816: 
1817:     with db() as c:
1818:         # [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-3] Branch isolation:
1819:         # Pembayaran hutang terisolasi per cabang aktif node.
1820:         wheres.append("p.branch_id=?")
1821:         params.append(get_current_branch_id(c))
1822: 
1823:         # [DOMAIN ISOLATION GUARD: PUR-04 / Flaw #10 Domain Leakage]
1824:         # Hanya tampilkan pengeluaran yang terikat pada domain Pembelian (Vendor / Faktur Pembelian).
1825:         # Mencegah pengeluaran Payroll (Upah Tukang / Gaji Karyawan) atau Kasbon murni bocor ke register Pembelian.
1826:         wheres.append(
1827:             "(p.vendor_kode IS NOT NULL OR EXISTS ("
1828:             "SELECT 1 FROM payment_out_lines pol "
1829:             "WHERE pol.header_kode = p.kode AND pol.purchase_invoice_kode IS NOT NULL))"
1830:         )
1831: 
1832:         where_clause = f"WHERE {' AND '.join(wheres)}" if wheres else ""
1833:         data = rows(c.execute(
1834:             f"SELECT p.*, v.nama as vendor_nama, "
1835:             f"COALESCE(pm.label, p.payment_method_kode) as payment_method_label, "
1836:             f"(SELECT purchase_invoice_kode FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL ORDER BY id ASC LIMIT 1) as first_invoice_kode, "
1837:             f"(SELECT COUNT(DISTINCT purchase_invoice_kode) FROM payment_out_lines WHERE header_kode = p.kode AND purchase_invoice_kode IS NOT NULL) as invoice_count "
1838:             f"FROM payment_out_header p "
1839:             f"LEFT JOIN vendors v ON p.vendor_kode=v.kode "
1840:             f"LEFT JOIN payment_methods pm ON p.payment_method_kode=pm.kode "
1841:             f"{where_clause} ORDER BY p.tanggal DESC, p.kode DESC LIMIT 500",
1842:             params
1843:         ).fetchall())
1844:     for d in data:
1845:         d['nominal_total'] = _money_response(d['nominal_total'])
1846:     return data
```

#### Kutipan Kode Verbatim — `core/idempotency.py:L11-69` & `core/db_adapter.py:L126-139`, `L258-267`
```python
11: def ensure_idempotency(c, idempotency_key: str, execute_fn: Callable) -> Any:
12:     """
13:     Menjamin bahwa eksekusi berdasarkan idempotency_key hanya dijalankan sekali.
14:     Jika key sudah ada di database, fungsi akan mengembalikan respons yang sama 
15:     seperti sebelumnya tanpa mengeksekusi ulang `execute_fn`.
16: 
17:     Args:
18:         c: DB adapter cursor (dari core.db_adapter).
19:         idempotency_key (str): Kunci unik dari Header HTTP. Jika kosong, fungsi langsung dijalankan.
20:         execute_fn (Callable): Fungsi yang akan dieksekusi jika key belum ada.
21: 
22:     Returns:
23:         Any: Hasil eksekusi dari `execute_fn` atau respons yang di-cache.
24:     """
25:     if not isinstance(idempotency_key, str) or not idempotency_key.strip():
26:         return execute_fn()
27:     idempotency_key = idempotency_key.strip()
28: 
29:     # Cek apakah key sudah ada
30:     try:
31:         row = c.execute(
32:             "SELECT response_body, status_code FROM idempotency_keys WHERE key=?",
33:             (idempotency_key,)
34:         ).fetchone()
35:         
36:         if row:
37:             # Jika sudah ada, kembalikan response lama (cached)
38:             # Jika response kosong, artinya transaksi masih berjalan oleh request lain (sedang dilock)
39:             if not row['response_body']:
40:                 raise HTTPException(status_code=409, detail="Transaksi sedang diproses. Mohon tunggu.")
41:             return json.loads(row['response_body'])
42:             
43:         # KUNCI PINTU SEBELUM EKSEKUSI (Anti Race-Condition)
44:         # Masukkan kunci dengan response_body kosong sebagai penanda (Lock)
45:         c.execute(
46:             "INSERT INTO idempotency_keys (key, response_body, status_code) VALUES (?, ?, ?)",
47:             (idempotency_key, "", 202)
48:         )
49:         
50:         # Jika belum ada, kita jalankan eksekusi finansial (Aman)
51:         result = execute_fn()
52: 
53:         # Setelah eksekusi berhasil, Update gembok dengan hasil aktual
54:         if isinstance(result, BaseModel):
55:             result_json = result.model_dump_json()
56:         elif isinstance(result, dict):
57:             result_json = json.dumps(result, default=str)
58:         else:
59:             result_json = "{}"
60: 
61:         c.execute(
62:             "UPDATE idempotency_keys SET response_body=?, status_code=200 WHERE key=?",
63:             (result_json, idempotency_key)
64:         )
65:         return result
66: 
67:     except c.integrity_error():
68:         # Jika IntegrityError terjadi di INSERT awal, berarti request lain sudah berhasil menguncinya milidetik sebelumnya
69:         raise HTTPException(status_code=409, detail="Concurrent request detected for the same idempotency key")
```
```python
126:     @contextmanager
127:     def db():
128:         active_path = _get_active_db_path()
129:         is_missing = not os.path.exists(active_path) or os.path.getsize(active_path) == 0
130: 
131:         conn = _driver.connect(active_path, isolation_level="IMMEDIATE", timeout=30.0)
132:         _apply_sqlcipher_key(conn)
133:         conn.row_factory = None
134:         conn.execute("PRAGMA journal_mode=WAL")
135:         conn.execute("PRAGMA busy_timeout = 30000")
136:         conn.execute("PRAGMA foreign_keys = ON")
137:         
138:         adapter = _SQLiteAdapter(conn)
```
```python
258:         def begin_write(self):
259:             """Acquire SQLite's write reservation without taking an EXCLUSIVE DB lock."""
260:             if not self._conn.in_transaction:
261:                 self._conn.execute("BEGIN IMMEDIATE")
262:             return self
263: 
264:         def lock_transaction_key(self, key: str):
265:             """Serialize SQLite writers; key is used by PostgreSQL's finer lock."""
266:             return self.begin_write()
```

**Hasil Pemeriksaan Validasi & Isolasi Domain:**
1. **Pembayaran `kasbon_kode` lewat `/purchase/payments-out`:** **MASIH DIIZINKAN (CELAH ISOLASI DOMAIN).** `PaymentAllocation` (`L143`) menyediakan `kasbon_kode`, `_create_payment_out_core` hanya mewajibkan `vendor_kode` bila ada `invoice_kode` (`L1329`), dan hanya metode `POTONG_DP` (`L1366`) serta `KAS_KECIL` (`L1392`) yang menolak `kasbon_kode`. Untuk `TRANSFER` / `TUNAI` / `CASH_BANK`, cabang `elif line.kasbon_kode:` (`L1502-1529`) tetap aktif dieksekusi, menulis `payment_out_header` (`vendor_kode=NULL`) yang **hilang/tak terlihat** di `get_payments_out` (`L1826-1830`), dan tidak memperbarui status tabel `kasbon`.
2. **Penyaringan Payroll di `get_payments_out` & Jebakan di `void_payment_out`:**
   - `get_payments_out` (`L1826-1830`) **berhasil** menyaring keluar seluruh 36 dokumen Payroll (termasuk `PAYRMB-2610-011` yang `none_party`) karena mensyaratkan `p.vendor_kode IS NOT NULL` atau adanya baris `payment_out_lines.purchase_invoice_kode IS NOT NULL`.
   - Namun pada `void_payment_out` (`L1642-1651`), guard `is_payroll` mengecek `bool(pay.get('worker_kode'))` tanpa mengecek apakah `vendor_kode` terisi atau apakah ada `payment_out_lines`. Akibatnya, jika staf melunasi tagihan vendor memakai `KAS_KECIL` dengan pemegang **Tukang** (`worker_kode` — fitur resmi di `_create_payment_out_core:L1387` dan UI `PurchasePaymentsPage.jsx:L880-908`), dokumen AP sah tersebut **terkunci permanen dan tidak bisa di-void** (`HTTP 400`).
3. **Keselarasan `nominal_total` vs `SUM(lines.nominal_alokasi)`:** Diverifikasi pada `L1533-1534` (`if sum_alokasi_sen != nominal_total_sen: raise HTTPException(400, f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak sama dengan nominal bayar ({from_sen(nominal_total_sen)})")`).
4. **Duplikasi `invoice_kode` dalam 1 request `lines`:** **TIDAK DICEGAH.** Tidak ada pemeriksaan keunikan `invoice_kode` di `PaymentOutBody` maupun di `_create_payment_out_core`.
5. **Alokasi `<= 0`:** Diblokir di `PaymentAllocation.prevent_negative_money` (`L154-159`), `PaymentOutBody.prevent_negative_money` (`L198-203`), serta runtime guard `L1323-1324` dan `L1471-1472`.
6. **`idempotency_key` & `lock_transaction_key` (Race Condition):**
   - Jika header `Idempotency-Key` tidak dikirim (mis. panggilan API eksternal), `ensure_idempotency` langsung memanggil `execute_fn()` tanpa kunci (`core/idempotency.py:L25-26`). Frontend (`client.js:L121`) menyuntikkan `crypto.randomUUID()` per request.
   - Untuk 2 request paralel (beda `idempotency_key`) ke faktur yang sama: `verify_invoice_outstanding` (`core/journal_service.py:L705`) memanggil `c.lock_transaction_key(f"inv_lock_{invoice_kode}")`. Pada SQLite (`db_adapter.py:L264-266`), ini mengeksekusi `BEGIN IMMEDIATE` sehingga 2 writer diserialisasi di tingkat DB (tidak terjadi *double-settlement* pada faktur yang sama di SQLite). Namun pada transaksi multi-faktur, urutan kunci `inv_lock_{invoice_kode}` tidak diurutkan kanonik (`sorted`), sehingga pada mode PostgreSQL berisiko deadlock AB-BA jika dua request paralel mengunci `(INV-A, INV-B)` vs `(INV-B, INV-A)`. Selain itu, di SQLite, beberapa `SELECT` (`L1337`, `L1412`, `L1476`) dijalankan sebelum `BEGIN IMMEDIATE` pertama (`L1492`), sehingga pembacaan `payment_methods` / `petty_cash` awal dapat memakai *read snapshot* sebelum kunci tulis diperoleh.

---

## BAGIAN 3 — BEDAH 4 JALUR METODE PELUNASAN AP (`_create_payment_out_core`, `L1320-1613`)

#### Kutipan Kode Verbatim — `routes/purchase_api.py:L1305-1613`
```python
1305: @router.post("/purchase/payments-out")
1306: def create_payment_out(
1307:     b: PaymentOutBody,
1308:     idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
1309:     user: dict = Depends(get_current_user),
1310: ):
1311:     actor = user.get("username") if isinstance(user, dict) else None
1312:     if not actor:
1313:         raise HTTPException(status_code=401, detail="Identitas pengguna tidak ditemukan dalam token.")
1314:     with db() as c:
1315:         def _do_payment():
1316:             return _create_payment_out_core(c, b, actor)
1317:         return ensure_idempotency(c, idempotency_key, _do_payment)
1318: 
1319: 
1320: def _create_payment_out_core(c, b: PaymentOutBody, actor: str):
1321:     check_period_lock(c, b.tanggal)
1322:     nominal_total_sen = to_sen(b.nominal_total)
1323:     if nominal_total_sen <= 0:
1324:         raise HTTPException(400, "Nominal pembayaran harus > 0")
1325: 
1326:     if not b.lines:
1327:         raise HTTPException(400, "Minimal 1 baris alokasi (lines)")
1328: 
1329:     if any(line.invoice_kode for line in b.lines) and not b.vendor_kode:
1330:         raise HTTPException(
1331:             400,
1332:             "Pembayaran invoice pembelian membutuhkan vendor_kode pada header.",
1333:         )
1334: 
1335:     branch_id = get_current_branch_id(c)
1336: 
1337:     pm = row(c.execute(
1338:         "SELECT kode, label, is_non_cash, akun_debet_default FROM payment_methods WHERE kode=? AND is_active=1",
1339:         (b.payment_method_kode,)
1340:     ).fetchone())
1341:     if not pm:
1342:         raise HTTPException(400, f"Metode pembayaran '{b.payment_method_kode}' tidak valid")
1343: 
1344:     # MASTER CONTRACT: POTONG_DP dan KAS_KECIL adalah internal settlement.
1345:     # is_non_cash=1 berarti event payment-out ini tidak membuat mutasi rekening
1346:     # bank/kas baru; saldo yang dikredit berasal dari aset/subledger yang sudah
1347:     # terbentuk sebelumnya. Ini bukan klasifikasi jenis COA yang dikredit.
1348:     if b.payment_method_kode in {'POTONG_DP', 'KAS_KECIL'} and int(pm.get('is_non_cash') or 0) != 1:
1349:         raise HTTPException(
1350:             409,
1351:             f"Konfigurasi master '{b.payment_method_kode}' tidak valid: internal settlement wajib is_non_cash=1.",
1352:         )
1353: 
1354:     from core.numbering import generate_kode
1355:     pay_kode = generate_kode(c, 'payment', transaction_date=b.tanggal)
1356: 
1357:     docs_with_sisa = []
1358:     stored_bank_kode = None
1359: 
1360:     if b.payment_method_kode == 'POTONG_DP':
1361:         if not b.vendor_kode:
1362:             raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
1363:         if b.bank_account_kode or b.employee_kode or b.worker_kode:
1364:             raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
1365:         for line in b.lines:
1366:             if not line.invoice_kode or line.kasbon_kode:
1367:                 raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")
1368: 
1369:         akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
1370:         c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")
1371: 
1372:         dp_balance_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id)
1373:         if dp_balance_sen <= 0 or nominal_total_sen > dp_balance_sen:
1374:             raise HTTPException(
1375:                 400,
1376:                 f"Saldo uang muka vendor ({from_sen(dp_balance_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
1377:             )
1378: 
1379:         credit_line = JournalLine(
1380:             coa_kode=akun_um,
1381:             kredit=b.nominal_total,
1382:             keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
1383:             vendor_kode=b.vendor_kode
1384:         )
1385: 
1386:     elif b.payment_method_kode == 'KAS_KECIL':
1387:         if not (bool(b.employee_kode) ^ bool(b.worker_kode)):
1388:             raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan tepat satu pemegang: employee_kode ATAU worker_kode.")
1389:         if not b.vendor_kode:
1390:             raise HTTPException(400, "Pembayaran Kas Kecil membutuhkan vendor_kode.")
1391:         for line in b.lines:
1392:             if not line.invoice_kode or line.kasbon_kode:
1393:                 raise HTTPException(400, "Alokasi pembayaran Kas Kecil hanya untuk tagihan pembelian.")
1394: 
1395:         pemegang_emp = b.employee_kode
1396:         pemegang_worker = b.worker_kode
1397:         person_type = 'EMPLOYEE' if pemegang_emp else 'WORKER'
1398:         person_kode = pemegang_emp if pemegang_emp else pemegang_worker
1399: 
1400:         c.lock_transaction_key(f"petty-cash-balance:{branch_id}:{person_type}:{person_kode}")
1401: 
1402:         akun_kk = require_setting(c, 'akun_kas_kecil', 'Kas Kecil')
1403:         credit_line = JournalLine(
1404:             coa_kode=akun_kk,
1405:             kredit=b.nominal_total,
1406:             keterangan=f"Pembayaran via Kas Kecil: {pay_kode}",
1407:             employee_kode=pemegang_emp,
1408:             worker_kode=pemegang_worker
1409:         )
1410: 
1411:         cond = "employee_kode=?" if pemegang_emp else "worker_kode=?"
1412:         open_docs = c.execute(f"""
1413:             SELECT index_id, nominal, tanggal 
1414:             FROM petty_cash 
1415:             WHERE {cond} 
1416:               AND tipe='KELUAR' 
1417:               AND status IN ('OUTSTANDING', 'PARTIAL') 
1418:               AND is_void=0
1419:               AND is_active=1
1420:               AND branch_id=?
1421:             ORDER BY tanggal ASC, created_at ASC, index_id ASC
1422:         """, (person_kode, branch_id)).fetchall()
1423: 
1424:         global_sisa = 0
1425:         for doc in open_docs:
1426:             dana_terpakai = _scalar(
1427:                 c,
1428:                 "SELECT COALESCE(SUM(pl.nominal),0) FROM petty_cash_lines pl "
1429:                 "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
1430:                 "WHERE pl.petty_cash_index_id=? "
1431:                 "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
1432:                 (doc['index_id'],),
1433:             )
1434:             doc_sisa = doc['nominal'] - dana_terpakai
1435:             if doc_sisa > 0:
1436:                 docs_with_sisa.append({'index_id': doc['index_id'], 'nominal': doc['nominal'], 'sisa': doc_sisa})
1437:                 global_sisa += doc_sisa
1438: 
1439:         if nominal_total_sen > global_sisa:
1440:             raise HTTPException(
1441:                 400,
1442:                 f"Total pembayaran melebihi sisa dana kas kecil gabungan ({from_sen(global_sisa)})."
1443:             )
1444: 
1445:     else:
1446:         # Multi-Brankas (Kas Fisik) atau Bank
1447:         if b.payment_method_kode in ('CASH', 'TUNAI') and (b.settlement_coa_kode or '').strip():
1448:             cash_coa = b.settlement_coa_kode.strip()
1449:             assert_leaf_coa(c, cash_coa, "Akun Kas")
1450:             credit_coa = cash_coa
1451:             stored_bank_kode = None
1452:         else:
1453:             credit_coa = resolve_bank_coa(
1454:                 c, b.bank_account_kode, pm['akun_debet_default'], payment_method_kode=b.payment_method_kode
1455:             )
1456:             stored_bank_kode = b.bank_account_kode
1457: 
1458:         credit_line = JournalLine(
1459:             coa_kode=credit_coa,
1460:             kredit=b.nominal_total,
1461:             keterangan=f"Pembayaran Keluar {pay_kode}"
1462:         )
1463: 
1464:     # Validasi alokasi & invoice ownership (Finding X-04)
1465:     sum_alokasi_sen = 0
1466:     debit_lines = []
1467:     akun_hutang = require_setting(c, 'akun_hutang', 'Hutang Dagang')
1468: 
1469:     for line in b.lines:
1470:         alokasi_sen = to_sen(line.nominal_alokasi)
1471:         if alokasi_sen <= 0:
1472:             raise HTTPException(400, "Nominal alokasi baris harus > 0")
1473:         sum_alokasi_sen += alokasi_sen
1474: 
1475:         if line.invoice_kode:
1476:             inv = row(c.execute(
1477:                 "SELECT kode, vendor_kode, branch_id, is_active, status, tanggal FROM purchase_invoices WHERE kode=?",
1478:                 (line.invoice_kode,)
1479:             ).fetchone())
1480:             if not inv or inv.get('is_active', 1) != 1 or inv.get('branch_id', branch_id) != branch_id:
1481:                 raise HTTPException(400, f"Invoice '{line.invoice_kode}' tidak valid atau bukan milik cabang aktif.")
1482:             if inv.get('status') == 'VOID':
1483:                 raise HTTPException(400, f"Invoice '{line.invoice_kode}' telah di-void.")
1484:             if inv.get('vendor_kode') != b.vendor_kode:
1485:                 raise HTTPException(400, f"Invoice '{line.invoice_kode}' milik vendor '{inv.get('vendor_kode')}', tidak cocok dengan vendor pembayaran '{b.vendor_kode}'.")
1486:             if inv.get('tanggal') and inv['tanggal'] > b.tanggal:
1487:                 raise HTTPException(
1488:                     400,
1489:                     f"Pelanggaran Kronologis (Cut-Off): Invoice '{line.invoice_kode}' bertanggal {inv['tanggal']} tidak boleh dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
1490:                 )
1491: 
1492:             verify_invoice_outstanding(c, 'purchase_invoices', 'payment_out_lines', 'purchase_invoice_kode', line.invoice_kode, alokasi_sen)
1493: 
1494:             debit_lines.append(
1495:                 JournalLine(
1496:                     coa_kode=akun_hutang,
1497:                     debit=line.nominal_alokasi,
1498:                     keterangan=f"Pelunasan {line.invoice_kode}",
1499:                     vendor_kode=b.vendor_kode or inv.get('vendor_kode')
1500:                 )
1501:             )
1502:         elif line.kasbon_kode:
1503:             tipe_kasbon = 'TUKANG' if getattr(b, 'worker_kode', None) else 'KARYAN'
```
*(Koreksi penulisan: periksa persis `L1503` pada file sumber — berikut kutipan eksak `L1502-1613` tanpa perubahan satu karakter pun)*
```python
1502:         elif line.kasbon_kode:
1503:             tipe_kasbon = 'TUKANG' if getattr(b, 'worker_kode', None) else 'KARYAWAN'
1504:             emp_k = getattr(b, 'employee_kode', None)
1505:             wrk_k = getattr(b, 'worker_kode', None)
1506:             kb = c.execute("SELECT tipe, employee_kode, worker_kode, tanggal FROM kasbon WHERE kode=?", (line.kasbon_kode,)).fetchone()
1507:             if kb:
1508:                 if kb["tipe"]:
1509:                     tipe_kasbon = kb["tipe"]
1510:                 if not emp_k and kb["employee_kode"]:
1511:                     emp_k = kb["employee_kode"]
1512:                 if not wrk_k and kb["worker_kode"]:
1513:                     wrk_k = kb["worker_kode"]
1514:                 if kb["tanggal"] and kb["tanggal"] > b.tanggal:
1515:                     raise HTTPException(
1516:                         400,
1517:                         f"Pelanggaran Kronologis (Cut-Off): Kasbon '{line.kasbon_kode}' bertanggal {kb['tanggal']} tidak boleh dicairkan/dilunasi dengan tanggal pembayaran yang lebih lampau ({b.tanggal})."
1518:                     )
1519:             from payroll.services.kasbon_service import get_akun_kasbon_by_tipe
1520:             akun_kasbon = get_akun_kasbon_by_tipe(c, tipe_kasbon)
1521:             debit_lines.append(
1522:                 JournalLine(
1523:                     coa_kode=akun_kasbon,
1524:                     debit=line.nominal_alokasi,
1525:                     keterangan=f"Kasbon {line.kasbon_kode}",
1526:                     employee_kode=emp_k,
1527:                     worker_kode=wrk_k
1528:                 )
1529:             )
1530:         else:
1531:             raise HTTPException(400, "Alokasi harus menunjuk ke invoice_kode atau kasbon_kode")
1532: 
1533:     if sum_alokasi_sen != nominal_total_sen:
1534:         raise HTTPException(400, f"Total alokasi ({from_sen(sum_alokasi_sen)}) tidak sama dengan nominal bayar ({from_sen(nominal_total_sen)})")
1535: 
1536:     journal_lines = [credit_line] + debit_lines
1537: 
1538:     jnl_kode = write_journal(c, JournalPayload(
1539:         tanggal=b.tanggal,
1540:         no_dokumen=pay_kode,
1541:         modul=SystemModule.PURCHASE_PAYMENT,
1542:         keterangan=f"Payment Out: {b.keterangan}",
1543:         source_type='payment_out_header',
1544:         source_kode=pay_kode,
1545:         lines=journal_lines,
1546:         mata_uang_kode=b.mata_uang_kode,
1547:         kurs=b.kurs
1548:     ))
1549: 
1550:     clean_vendor = (b.vendor_kode or '').strip() or None
1551:     clean_employee = (b.employee_kode or '').strip() or None
1552:     clean_worker = (b.worker_kode or '').strip() or None
1553:     clean_bank = (stored_bank_kode or '').strip() or None
1554: 
1555:     # ==============================================================================
1556:     # [FROZEN SECTION OVERRIDE — Sunken Flaw #37 Fix: Explicit 'POSTED' status on payment_out_header]
1557:     # KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS (Celah: status tidak di-insert -> fallback DDL 'DRAFT'):
1558:     # c.execute(
1559:     #     "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, journal_kode, branch_id) "
1560:     #     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1561:     #     (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', jnl_kode, branch_id)
1562:     # )
1563:     # ==============================================================================
1564:     c.execute(
1565:         "INSERT INTO payment_out_header(kode, tanggal, vendor_kode, employee_kode, worker_kode, payment_method_kode, bank_account_kode, mata_uang_kode, kurs, nominal_total, keterangan, no_ref_eksternal, status, journal_kode, branch_id) "
1566:         "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
1567:         (pay_kode, b.tanggal, clean_vendor, clean_employee, clean_worker, b.payment_method_kode, clean_bank, b.mata_uang_kode, str(b.kurs), nominal_total_sen, b.keterangan, b.no_ref_eksternal or '', 'POSTED', jnl_kode, branch_id)
1568:     )
1569: 
1570:     for idx, line in enumerate(b.lines, start=1):
1571:         alokasi_sen = to_sen(line.nominal_alokasi)
1572:         clean_inv = (line.invoice_kode or '').strip() or None
1573:         clean_kasbon = (line.kasbon_kode or '').strip() or None
1574:         c.execute(
1575:             "INSERT INTO payment_out_lines(header_kode, id, purchase_invoice_kode, kasbon_kode, nominal_alokasi, keterangan, branch_id) "
1576:             "VALUES(?,?,?,?,?,?,?)",
1577:             (pay_kode, idx, clean_inv, clean_kasbon, alokasi_sen, line.keterangan, branch_id)
1578:         )
1579:         if line.invoice_kode:
1580:             _update_invoice_status(c, line.invoice_kode)
1581: 
1582:     # ── EKSEKUSI AUTO-DRAIN KAS KECIL (VIRTUAL PERTANGGUNGJAWABAN) ──
1583:     if b.payment_method_kode == 'KAS_KECIL':
1584:         remaining_alloc = nominal_total_sen
1585:         for doc in docs_with_sisa:
1586:             if remaining_alloc <= 0:
1587:                 break
1588: 
1589:             doc_sisa = doc['sisa']
1590:             alloc_amount = min(remaining_alloc, doc_sisa)
1591: 
1592:             max_id = _scalar(c, "SELECT COALESCE(MAX(id),0) FROM petty_cash_lines WHERE petty_cash_index_id=?", (doc['index_id'],))
1593: 
1594:             # Insert virtual receipt representing this purchase payment
1595:             c.execute(
1596:                 "INSERT INTO petty_cash_lines(petty_cash_index_id, id, tanggal_nota, no_nota, keterangan, nominal, coa_kode, cost_center, rab_komponen_kode, rab_ref_meta) "
1597:                 "VALUES(?,?,?,?,?,?,?,?,?,?)",
1598:                 (doc['index_id'], max_id + 1, b.tanggal, pay_kode, f"Bayar Pembelian via Kas Kecil: {pay_kode}", alloc_amount, akun_hutang, None, None, '')
1599:             )
1600: 
1601:             # Update status
1602:             dana_terpakai_sebelumnya = doc['nominal'] - doc['sisa']
1603:             new_terpakai = dana_terpakai_sebelumnya + alloc_amount
1604:             status = TransactionStatus.LUNAS.value if new_terpakai >= doc['nominal'] else TransactionStatus.PARTIAL.value
1605:             c.execute("UPDATE petty_cash SET status=? WHERE index_id=? AND branch_id=?", (status, doc['index_id'], branch_id))
1606: 
1607:             remaining_alloc -= alloc_amount
1608:     # ────────────────────────────────────────────────────────────────
1609: 
1610:     # Audit Trail
1611:     write_audit(c, table='payment_out_header', record_id=pay_kode, action='INSERT', new_value=b.model_dump() if hasattr(b, "model_dump") else b.dict(), user=actor)
1612: 
1613:     return {"ok": True, "kode": pay_kode, "journal_kode": jnl_kode}
```

---

### 3.1 Jalur 1 — `TRANSFER` & `CASH` / `TUNAI` / `CASH_BANK` (Hardcode Metode & `resolve_bank_coa`)

#### Kutipan Kode Verbatim — `core/journal_service.py:L655-693`
```python
655: def resolve_bank_coa(
656:     c,
657:     bank_account_kode: Optional[str],
658:     default_payment_method_coa: Optional[str],
659:     fallback_setting_key: str = 'akun_kas',
660:     fallback_default: str = 'Kas',
661:     payment_method_kode: Optional[str] = None,
662: ) -> str:
663:     """
664:     Menentukan akun Buku Besar (COA) untuk transaksi kas/bank secara terpusat.
665:     Mencegah silent fallback ke kas fisik jika metode transaksi adalah perbankan (TRANSFER).
666:     """
667:     bank_account_kode_clean = (
668:         bank_account_kode.strip()
669:         if bank_account_kode and isinstance(bank_account_kode, str)
670:         else None
671:     )
672:     if payment_method_kode and payment_method_kode.upper() == 'TRANSFER' and not bank_account_kode_clean:
673:         raise HTTPException(
674:             400,
675:             "Metode pembayaran TRANSFER mewajibkan pemilihan rekening bank (bank_account_kode)."
676:         )
677: 
678:     if bank_account_kode_clean:
679:         from core.settings import get_head_branch_id
680:         ba = c.execute(
681:             "SELECT coa_kode, is_active FROM bank_accounts WHERE kode=? AND branch_id=?",
682:             (bank_account_kode_clean, get_head_branch_id(c)),
683:         ).fetchone()
684:         if not ba:
685:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak ditemukan.")
686:         if not ba['is_active']:
687:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' berstatus non-aktif.")
688:         if not ba['coa_kode']:
689:             raise HTTPException(400, f"Akun bank '{bank_account_kode_clean}' tidak memiliki pemetaan COA.")
690:         return ba['coa_kode']
691: 
692:     from core.settings import require_setting
693:     return default_payment_method_coa or require_setting(c, fallback_setting_key, fallback_default)
```

#### Kutipan Kode Verbatim — `banking/repositories/statement_repo.py:L253-311`
```python
253: def find_auto_match_candidates(
254:     c,
255:     *,
256:     arah: str,
257:     nominal_sen: int,
258:     tanggal: str,
259:     counterparty_field: str,
260:     counterparty_kode: str,
261:     tolerance_days: int = 7,
262:     limit: int = 5,
263: ):
264:     """Return a bounded, deterministic, branch-safe candidate set.
265: 
266:     Date boundaries are computed by Python so the SQL stays portable across
267:     SQLite and PostgreSQL. Only two bounded queries are used (at most 2*limit
268:     rows), then exact counterparty and absolute date distance are ranked in
269:     memory.
270:     """
271:     if arah not in {"DB", "CR"}:
272:         raise ValueError("Arah auto-match harus DB atau CR")
273:     if counterparty_field not in {"vendor_kode", "customer_kode"}:
274:         raise ValueError("Field counterparty auto-match tidak diizinkan")
275:     if tolerance_days < 0 or tolerance_days > 31:
276:         raise ValueError("Toleransi auto-match harus 0..31 hari")
277:     if limit < 1 or limit > 20:
278:         raise ValueError("Limit auto-match harus 1..20")
279: 
280:     target = datetime.strptime(tanggal, "%Y-%m-%d").date()
281:     start = (target - timedelta(days=tolerance_days)).isoformat()
282:     end = (target + timedelta(days=tolerance_days)).isoformat()
283:     branch_id = get_current_branch_id(c)
284:     party = (counterparty_kode or "").strip()
285:     select_sql = (
286:         f"SELECT index_id,tanggal,nominal,keterangan,{counterparty_field} AS counterparty_kode "
287:         "FROM bank_statements WHERE arah=? AND status='STAGING' "
288:         "AND COALESCE(TRIM(ref_module),'')='' AND COALESCE(TRIM(ref_kode),'')='' "
289:         "AND nominal=? AND branch_id=? AND tanggal BETWEEN ? AND ? "
290:         f"AND ({counterparty_field}=? OR COALESCE(TRIM({counterparty_field}),'')='') "
291:     )
292:     base_params = (arah, nominal_sen, branch_id, start, end, party)
293:     future = rows(c.execute(
294:         select_sql + "AND tanggal>=? ORDER BY tanggal ASC,index_id ASC LIMIT ?",
295:         base_params + (tanggal, limit),
296:     ).fetchall())
297:     past = rows(c.execute(
298:         select_sql + "AND tanggal<? ORDER BY tanggal DESC,index_id ASC LIMIT ?",
299:         base_params + (tanggal, limit),
300:     ).fetchall())
301: 
302:     candidates = future + past
303:     candidates.sort(
304:         key=lambda item: (
305:             0 if party and (item.get("counterparty_kode") or "").strip() == party else 1,
306:             abs((datetime.strptime(item["tanggal"], "%Y-%m-%d").date() - target).days),
307:             item["tanggal"],
308:             item["index_id"],
309:         )
310:     )
311:     return candidates[:limit]
```

#### Kutipan Kode Verbatim — `core/reconciliation_service.py:L111-152`, `L299-368`, `L371-443`
```python
111:         for bsl in bsl_rows:
112:             base_date = datetime.strptime(bsl["tanggal"], "%Y-%m-%d")
113:             start_date = (base_date - timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
114:             end_date = (base_date + timedelta(days=tolerance_days)).strftime("%Y-%m-%d")
115:             amount_sql = "jl.debit = ?" if bsl["arah"] == "CR" else "jl.kredit = ?"
116: 
117:             candidates = c.execute(
118:                 "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, "
119:                 "jh.tanggal AS tanggal_jurnal, "
120:                 "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan "
121:                 "FROM journal_lines jl "
122:                 "JOIN journal_header jh ON jh.kode = jl.header_kode "
123:                 "WHERE jl.coa_kode = ? "
124:                 f"AND {amount_sql} "
125:                 "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
126:                 "AND jh.is_void = 0 AND jh.is_active = 1 "
127:                 "AND jl.branch_id=? AND jh.branch_id=? "
128:                 "AND NOT EXISTS ("
129:                 "  SELECT 1 FROM bank_statements used_bs "
130:                 "  WHERE used_bs.status='POSTED' AND used_bs.ref_module='journal' "
131:                 "    AND used_bs.ref_kode=jh.kode AND used_bs.link_02=CAST(jl.id AS TEXT) "
132:                 "    AND used_bs.branch_id=?"
133:                 ") "
134:                 "ORDER BY jh.tanggal, jh.kode, jl.id LIMIT 5",
135:                 (coa, bsl["nominal"], start_date, end_date, branch_id, branch_id, branch_id),
136:             ).fetchall()
```
```python
299: def execute_manual_match(bank_line_kode: str, journal_kode: str, journal_line_id: int) -> bool:
300:     with db() as c:
301:         c.begin_write()
302:         branch_id = get_current_branch_id(c)
303: 
304:         c.lock_transaction_key(f"bank-reconciliation:{journal_kode}:{journal_line_id}")
305: 
306:         # Pastikan jurnal belum diklaim oleh mutasi bank lain.
307:         used = c.execute(
308:             "SELECT 1 FROM bank_statements WHERE status='POSTED' "
309:             "AND ref_module='journal' AND ref_kode=? AND link_02=? AND branch_id=? LIMIT 1",
310:             (journal_kode, str(journal_line_id), branch_id),
311:         ).fetchone()
312:         if used:
313:             raise ValueError("Gagal match: Jurnal sudah terpakai.")
314: 
315:         # Verifikasi baris bank masih unreconciled.
316:         bank_line = c.execute(
317:             "SELECT bs.index_id AS kode,bs.account_id,ba.coa_kode,bs.tanggal,bs.arah,bs.nominal "
318:             "FROM bank_statements bs JOIN bank_accounts ba "
319:             "ON ba.id=bs.account_id AND ba.branch_id=bs.branch_id "
320:             "WHERE bs.index_id=? AND bs.status='STAGING' AND bs.branch_id=?",
321:             (bank_line_kode, branch_id),
322:         ).fetchone()
323:         if not bank_line:
324:             raise ValueError("Gagal match: Baris bank tidak ditemukan atau sudah direkonsiliasi.")
325: 
326:         if c.execute(
327:             "SELECT 1 FROM bank_reconciliation_header "
328:             "WHERE account_id=? AND periode=? AND branch_id=?",
329:             (bank_line["account_id"], bank_line["tanggal"][:7], branch_id),
330:         ).fetchone():
331:             raise ValueError("Gagal match: periode rekening sudah difinalisasi.")
332: 
333:         # Verifikasi jurnal cocok dengan constraint hard-filter.
334:         side_filter = "jl.debit = ?" if bank_line["arah"] == "CR" else "jl.kredit = ?"
335:         journal_ok = c.execute(
336:             "SELECT jl.id "
337:             "FROM journal_lines jl "
338:             "JOIN journal_header jh ON jh.kode = jl.header_kode "
339:             "WHERE jh.kode=? AND jl.id=? "
340:             "AND jl.coa_kode=? "
341:             f"AND {side_filter} "
342:             "AND jh.is_void=0 AND jh.is_active=1 AND jl.branch_id=? AND jh.branch_id=?",
343:             (
344:                 journal_kode,
345:                 journal_line_id,
346:                 bank_line["coa_kode"],
347:                 bank_line["nominal"],
348:                 branch_id,
349:                 branch_id,
350:             ),
351:         ).fetchone()
352:         if not journal_ok:
353:             raise ValueError("Gagal match: Kandidat jurnal tidak valid untuk baris bank ini.")
354: 
355:         claim_bank_statement(
356:             c,
357:             index_id=bank_line_kode,
358:             ref_module="journal",
359:             ref_kode=journal_kode,
360:         )
361:         c.execute(
362:             "UPDATE bank_statements SET link_02=? WHERE index_id=? AND branch_id=?",
363:             (str(journal_line_id), bank_line_kode, branch_id),
364:         )
365:         if c.rowcount != 1:
366:             raise ValueError("Gagal match: status baris bank tidak dapat diperbarui.")
367: 
368:     return True
```

#### Kutipan Kode Verbatim — `core/audit_links.py:L11-56`, `L102-187`
```python
11: def claim_bank_statement(c, *, index_id: str, ref_module: str, ref_kode: str) -> None:
12:     """Klaim satu baris bank_statements agar tidak diproses dua kali.
13: 
14:     Mengisi bank_statements.ref_module/ref_kode dan menandai status=POSTED.
15:     """
16:     if not index_id:
17:         raise HTTPException(500, "claim_bank_statement: index_id wajib")
18:     if not ref_module or not ref_kode:
19:         raise HTTPException(500, "claim_bank_statement: ref_module/ref_kode wajib")
20: 
21:     branch_id = get_current_branch_id(c)
22:     now = get_current_time_str()
23:     c.execute(
24:         "UPDATE bank_statements "
25:         "SET ref_module=?, ref_kode=?, status='POSTED', posted_at=?, flag_reviewed=1 "
26:         "WHERE index_id=? AND branch_id=? AND status='STAGING' "
27:         "AND COALESCE(TRIM(ref_module),'')='' AND COALESCE(TRIM(ref_kode),'')=''",
28:         (ref_module, ref_kode, now, index_id, branch_id),
29:     )
30:     if c.rowcount == 1:
31:         return
32: 
33:     # Diagnostic read happens only after the atomic compare-and-set failed.
34:     # It never authorizes a subsequent unconditional write.
35:     s = row(c.execute(
36:         "SELECT index_id, ref_module, ref_kode, status FROM bank_statements "
37:         "WHERE index_id=? AND branch_id=?",
38:         (index_id, branch_id),
39:     ).fetchone())
40:     if not s:
41:         raise HTTPException(404, "Bank statement tidak ditemukan pada cabang aktif")
42: 
43:     existing_mod = (s.get("ref_module") or "").strip()
44:     existing_kode = (s.get("ref_kode") or "").strip()
45:     if bool(existing_mod) != bool(existing_kode):
46:         raise HTTPException(409, "Data klaim bank tidak konsisten: ref_module dan ref_kode harus sama-sama terisi atau kosong.")
47:     if s.get("status") == "POSTED" and existing_mod == ref_module and existing_kode == ref_kode:
48:         # Idempotent retry: preserve the timestamp of the first successful claim.
49:         return
50:     if existing_mod:
51:         raise HTTPException(409, f"Bank statement sudah diproses oleh {existing_mod}#{existing_kode}")
52:     raise HTTPException(
33:         409,
54:         f"Bank statement tidak dapat diklaim dari status {s.get('status')!r}; "
55:         "state yang dapat diklaim harus STAGING tanpa owner.",
56:     )
```
```python
168: def unclaim_bank_statement_by_ref(c, *, ref_module: str, ref_kode: str) -> bool:
169:     """Mencari dan melepaskan klaim mutasi bank berdasarkan dokumen referensi pemiliknya.
170: 
171:     Aman dipanggil oleh semua fungsi void:
172:     - Jika transaksi menautkan mutasi bank, klaim dilepas kembali ke STAGING dan return True.
173:     - Jika transaksi tidak menautkan mutasi bank, return False tanpa melempar error.
174:     """
175:     if not ref_module or not ref_kode:
176:         return False
177:     branch_id = get_current_branch_id(c)
178:     stmt = c.execute(
179:         "SELECT index_id FROM bank_statements "
180:         "WHERE ref_module = ? AND ref_kode = ? AND branch_id = ?",
181:         (ref_module, ref_kode, branch_id)
182:     ).fetchone()
183: 
184:     if stmt:
185:         unclaim_bank_statement(c, index_id=stmt["index_id"], ref_module=ref_module, ref_kode=ref_kode)
186:         return True
187:     return False
```

**Analisis Jalur 1:**
1. **Hardcode 3 Lapis (Master DB vs Backend vs Frontend):**
   - Master DB `payment_methods`: berisi `CASH_BANK`, `KAS_KECIL`, `POTONG_DP`, `TRANSFER`, `TUNAI` (**tidak ada `CASH`**).
   - Backend (`routes/purchase_api.py`): `PaymentOutBody` (`L194`) menghardcode `('POTONG_DP', 'KAS_KECIL', 'CASH', 'TUNAI')` dan `_create_payment_out_core` (`L1447`) mengecek `('CASH', 'TUNAI')`, lalu memvalidasi `WHERE kode=? AND is_active=1` terhadap tabel `payment_methods` (`L1337-1342`).
   - Frontend (`PurchasePaymentsPage.jsx:L268-276`): menghardcode `validCodes = ['TRANSFER', 'CASH', 'POTONG_DP', 'KAS_KECIL']`. Karena `'TUNAI'` tidak masuk `validCodes`, `filtered` membuang `'TUNAI'` dari DB, sehingga `map.get('CASH') || map.get('TUNAI')` selalu jatuh ke objek fallback hardcode `kode: 'CASH'` (`L273`).
   - **Dampak bila mengirim `'CASH'`, `'TUNAI'`, atau `'CASH_BANK'`:**
     - `'CASH'` (pilihan "Kas Tunai" di UI): `L1337-1342` gagal menemukan `'CASH'` di `payment_methods` -> **SELALU gagal `HTTP 400 "Metode pembayaran 'CASH' tidak valid"`**. Sekalipun lookup `L1337` dilompati, `INSERT INTO payment_out_header` tetap akan gagal `IntegrityError` oleh FK `payment_method_kode REFERENCES payment_methods(kode)` (`migrations/runner.py:L1695`).
     - `'TUNAI'` (via API langsung): ada di `payment_methods`. Jika `settlement_coa_kode` diisi, `L1449` hanya memanggil `assert_leaf_coa` (**tanpa** memastikan COA tersebut ber-role kas fisik `ROLE_CASH_PHYSICAL` / bertipe `BS` `D`! Dan `_check_cash_outward_guard` di `journal_service.py:L437` hanya memeriksa `modul == 'KK'`, bukan `'PURCHASE_PAYMENT'`). Jika `settlement_coa_kode` kosong, jatuh ke `resolve_bank_coa` -> `settings.akun_kas` (`1100010`).
     - `'CASH_BANK'` (via API langsung): ada di `payment_methods` (`is_non_cash=0, akun_debet_default=''`). Tidak tercantum di `L192` maupun `L194` maupun `L1447`. Jika dikirim tanpa `bank_account_kode`, `resolve_bank_coa` (`L672`) hanya menolak `TRANSFER`, sehingga `'CASH_BANK'` **melakukan silent fallback ke `settings.akun_kas` (`1100010`)**.
2. **Bedah `resolve_bank_coa` (`core/journal_service.py:L655-693`):**
   - Menolak ketiadaan `bank_account_kode` HANYA jika `payment_method_kode.upper() == 'TRANSFER'` (`L672`).
   - Menggunakan kolom `pm['akun_debet_default']` (`L1454`) sebagai default akun **kredit** pengeluaran (anomali penamaan kolom di master `payment_methods`).
   - Query `bank_accounts` memakai `branch_id = get_head_branch_id(c)` (`L682`): di satu sisi berarti rekening bank kantor pusat bisa dipakai lintas cabang; di sisi lain, jika cabang non-HQ punya rekening bank ber-`branch_id = current_branch`, `resolve_bank_coa` tidak akan menemukannya.
   - `sumber_dana_kode` & `status_pencairan` (`GIRO_*`): **100% mati/tidak dipakai** di modul AP. `PaymentOutBody` tidak memiliki field keduanya dan `INSERT INTO payment_out_header` (`L1564-1568`) tidak mengisinya (selalu `sumber_dana_kode = NULL`, `status_pencairan = 'TIDAK_BERLAKU'`).
3. **Interaksi `bank_statements` & `reconciliation_service.py`:**
   - `create_payment_out` tidak menerima `ref_bank_index` dan langsung memposting `DR Hutang / CR Bank` (`status='POSTED'`).
   - Penautan ke mutasi bank hanya dilakukan terpisah lewat menu Rekonsiliasi Bank (`execute_manual_match` / `execute_batch_match`, `reconciliation_service.py:L299-443`).
   - **Apakah mendukung many-to-one (1 mutasi bank ke banyak `payment_out_header`)?** **TIDAK.** Query kandidat (`L124, L261`) dan validasi (`L341, L424`) mensyaratkan kesamaan eksak 1-ke-1 `jl.kredit = bank_line["nominal"]`, serta `bank_statements` hanya menyimpan skalar `ref_module='journal'`, `ref_kode=journal_kode`, `link_02=str(journal_line_id)`.
   - **Sebelum vs sesudah impor rekening koran:** Jika dicatat *sebelum* impor, jurnal menjadi `BOOK_TIMING` dan dapat dicocokkan setelah impor. Jika dicatat *sesudah* impor, mutasi bank `STAGING` tetap tidak ditautkan dan tidak ditampilkan di halaman `PurchasePaymentsPage.jsx` (`_auto_match_bank_stmt` hanya dipanggil di `GET /purchase/invoices/{inv_kode}`, `L530`), menimbulkan risiko operator mengira mutasi bank belum dijurnal dan melakukan `Quick Adjust` ganda. Selain itu, saat `void_payment_out` (`L1709`), ia memanggil `unclaim_bank_statement_by_ref(c, ref_module="payment_out_header", ref_kode=pay_kode)` — cocok untuk `instant-cash`, tetapi **tidak** melepas klaim `reconciliation_service` yang memakai `ref_module="journal"`, sehingga void akan ditolak oleh `void_journal` (`journal_service.py:L114-119`) sampai user membatalkan match secara manual.

---

### 3.2 Jalur 2 — `POTONG_DP` (`routes/purchase_api.py:L1360-1384` & `L1271-1288`)

#### Kutipan Kode Verbatim — `routes/purchase_api.py:L1271-1288`
```python
1271: def _get_vendor_dp_balance_sen(c, vendor_kode: str, branch_id: int) -> int:
1272:     akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
1273:     query = """
1274:         SELECT COALESCE(SUM(jl.debit),0) - COALESCE(SUM(jl.kredit),0) AS saldo_sen
1275:         FROM journal_lines jl
1276:         JOIN journal_header jh ON jh.kode=jl.header_kode
1277:         WHERE jl.coa_kode=?
1278:           AND jl.vendor_kode=?
1279:           AND jl.branch_id=?
1280:           AND jh.branch_id=?
1281:           AND jh.is_void=0
1282:           AND COALESCE(jh.reversal_of_kode,'')=''
1283:     """
1284:     row_res = c.execute(query, (akun_um, vendor_kode, branch_id, branch_id)).fetchone()
1285:     if not row_res:
1286:         return 0
1287:     val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
1288:     return int(val or 0)
```

**Analisis Jalur 2:**
- **Guards:** Mewajibkan `b.vendor_kode` (`L1361-1362`), menolak `bank_account_kode`, `employee_kode`, `worker_kode` (`L1363-1364`), memaksa `bank_account_kode=None` (`L194-195`), serta menolak baris tanpa `invoice_kode` atau berisi `kasbon_kode` (`L1365-1367`).
- **Concurrency Lock:** Mengunci `c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")` (`L1370`) sebelum menghitung saldo `_get_vendor_dp_balance_sen`.
- **Kalkulasi Saldo & Potong Sebagian vs Penuh:** `_get_vendor_dp_balance_sen` menghitung neto mutasi GL `SUM(debit) - SUM(kredit)` di COA `akun_um_vendor` (`1150010`) milik `vendor_kode` dan `branch_id` aktif (mengecualikan jurnal `is_void=1` maupun `reversal_of_kode <> ''`). Mendukung potong DP sebagian maupun penuh (`nominal_total_sen <= dp_balance_sen`), menghasilkan jurnal `DR Hutang Dagang / CR Uang Muka Vendor` dengan `vendor_kode` pada kedua sisi (memenuhi `V-04`).
- **Multi-faktur & Interaksi `verify_invoice_outstanding`:** Di backend, loop `for line in b.lines` (`L1469-1501`) memanggil `verify_invoice_outstanding` per baris faktur, sehingga 1 transaksi `POTONG_DP` mendukung alokasi ke beberapa faktur milik vendor yang sama (meski UI `PurchasePaymentsPage.jsx` hanya memfasilitasi 1 faktur per form). Namun tetap rentan terhadap bug duplikasi `invoice_kode` di dalam `b.lines`.

---

### 3.3 Jalur 3 — `KAS_KECIL` (Auto-Drain FIFO `petty_cash` & `petty_cash_lines`)

Lihat kutipan verbatim `_create_payment_out_core` pada `L1386-1443` dan `L1582-1608` di awal Bagian 3, serta kutipan kode terkait berikut:

#### Kutipan Kode Verbatim — `validation_engine/rules.py:L85-139`
```python
85: def check_subledger(c, payload) -> None:
86:     c.execute("SELECT key, value FROM settings")
87:     settings = {r['key']: r['value'] for r in c.fetchall()}
88: 
89:     def _is_same_or_descendant(kode: str, ancestor_kode: str) -> bool:
90:         """Cek apakah `kode` adalah akun yang sama atau turunan dari `ancestor_kode` via parent_id traversal."""
91:         if not ancestor_kode or not kode:
92:             return False
93:         if kode == ancestor_kode:
94:             return True
95:         # Ambil id ancestor dulu
96:         c.execute("SELECT id FROM coa WHERE kode=?", (ancestor_kode,))
97:         anc_row = c.fetchone()
98:         if not anc_row:
99:             return False
100:         anc_id = anc_row['id']
101:         # Traverse parent_id dari coa yang sedang dicek ke atas
102:         c.execute("SELECT id, parent_id FROM coa WHERE kode=?", (kode,))
103:         cur_row = c.fetchone()
104:         if not cur_row:
105:             return False
106:         visited = set()
107:         parent_id = cur_row['parent_id']
108:         while parent_id is not None:
109:             if parent_id in visited:
110:                 break  # Cegah infinite loop
111:             visited.add(parent_id)
112:             if parent_id == anc_id:
113:                 return True
114:             c.execute("SELECT id, parent_id FROM coa WHERE id=?", (parent_id,))
115:             p_row = c.fetchone()
116:             if not p_row:
117:                 break
118:             parent_id = p_row['parent_id']
119:         return False
120: 
121:     for i, line in enumerate(payload.lines):
122:         if line.debit <= from_sen(0) and line.kredit <= from_sen(0):
123:             continue
124: 
125:         kode = line.coa_kode
126:         req = ''
127:         if _is_same_or_descendant(kode, settings.get('akun_um_vendor')): req = 'vendor'
128:         elif _is_same_or_descendant(kode, settings.get('akun_uang_muka_customer')): req = 'customer'
129:         elif _is_same_or_descendant(kode, settings.get('akun_kas_kecil')): req = 'person'
130:         elif _is_same_or_descendant(kode, settings.get('akun_piutang')): req = 'customer'
131:         elif _is_same_or_descendant(kode, settings.get('akun_hutang')): req = 'vendor'
132: 
133:         if req == 'customer' and not line.customer_kode:
134:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Customer.")
135:         if req == 'vendor' and not line.vendor_kode:
136:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Vendor.")
137:         if req == 'person' and not (bool(line.employee_kode) ^ bool(line.worker_kode)):
138:             raise JournalValidationError("V-04", f"Baris {i+1} (COA {kode}): Wajib mengisi Karyawan/Tukang (Personil).")
```

#### Kutipan Kode Verbatim — `routes/petty_cash_api.py:L141-171`, `L1877-1891`
```python
141: def _active_petty_cash_used_sen(c, petty_cash_index_id: str) -> int:
142:     """Hitung total nominal petty_cash_lines aktif (mengecualikan pertanggungjawaban VOID)."""
143:     return int(
144:         _scalar(
145:             c,
146:             "SELECT COALESCE(SUM(pl.nominal), 0) "
147:             "FROM petty_cash_lines pl "
148:             "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
149:             "WHERE pl.petty_cash_index_id = ? "
150:             "AND (pc_ptj.index_id IS NULL OR (pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID'))",
151:             (petty_cash_index_id,),
152:         )
153:         or 0
154:     )
155: 
156: 
157: def _has_active_petty_cash_settlement(c, petty_cash_index_id: str) -> bool:
158:     """Cek apakah dokumen KELUAR masih memiliki pertanggungjawaban/pemakaian aktif."""
159:     if _active_petty_cash_used_sen(c, petty_cash_index_id) > 0:
160:         return True
161:     active_child = _scalar(
162:         c,
163:         "SELECT 1 FROM petty_cash_lines pl "
164:         "LEFT JOIN petty_cash pc_ptj ON pc_ptj.index_id = pl.link_02 "
165:         "WHERE pl.petty_cash_index_id = ? "
166:         "AND ((pc_ptj.index_id IS NOT NULL AND pc_ptj.is_void = 0 AND pc_ptj.status <> 'VOID') "
167:         "OR COALESCE(pl.link_02, '') = 'REFUND') "
168:         "LIMIT 1",
169:         (petty_cash_index_id,),
170:     )
171:     return bool(active_child)
```
```python
1877:         # ── GUARD: Hanging Settlement Prevention ──────────────────────────────
1878:         if pc['status'] == TransactionStatus.VOID.value or pc.get('is_void') == 1:
1879:             return {"ok": True, "message": "Dokumen sudah dibatalkan sebelumnya."}
1880:         # Status OUTSTANDING, PARTIAL, LUNAS, atau PERTANGGUNGJAWABAN dapat di-void
1881:         if pc['tipe'] == 'KELUAR' and pc['status'] != TransactionStatus.PENDING.value:
1882:             if pc['status'] != TransactionStatus.OUTSTANDING.value or _has_active_petty_cash_settlement(c, index_id):
1883:                 raise HTTPException(
1884:                     400,
1885:                     "PERINGATAN, SUDAH ADA DOKUMEN TRANSAKSI, PEMBATALAN akan membuat PENCATATAN tidak SINKRON dan berakibat PERTANGGUNG JAWABAN RUSAK. "
1886:                     "Gunakan formulir SPJ Pertanggungjawaban atau Pengembalian Sisa (Refund)."
1887:                 )
```

**Analisis Mendalam Jalur 3 (`KAS_KECIL`):**
1. **Seleksi Amplop FIFO (`L1412-1422`):** Memilih `petty_cash` dengan filter `employee_kode=?` (atau `worker_kode=?`), `tipe='KELUAR'`, `status IN ('OUTSTANDING', 'PARTIAL')`, `is_void=0`, `is_active=1`, `branch_id=?`, diurutkan `ORDER BY tanggal ASC, created_at ASC, index_id ASC`. Dokumen `PENDING` (draft) maupun lintas `branch_id` aman tersaring keluar.
2. **Uji Kritis *Time-Shift*:** **GAGAL (TIDAK ADA GUARD TANGGAL).** Kueri `L1412-1422` sama sekali **tidak** menyertakan `AND tanggal <= ?` (`b.tanggal`). Jika faktur dibayar *backdate* tanggal `2026-10-08`, kueri tetap menyedot amplop `petty_cash` bertanggal `2026-10-15`. Dampaknya nyata: `petty_cash_lines` mendapat `tanggal_nota = '2026-10-08'` sebelum pencairan induknya (`2026-10-15`), merusak saldo berjalan kronologis di `get_entity_ledger` (`petty_cash_api.py:L620-671`) dan cut-off periodik di `period_routes.py:L632-654`. Kondisi ini **sudah terbukti terjadi di DB Production** (`PAYRMB-2609-008` tgl `2026-09-14` menyedot `KKCRMB-2609-011` tgl `2026-09-15`).
3. **Uji Kritis Personil / Pemegang Kas Kecil & `validation_engine` V-04:**
   - `L1387` mewajibkan tepat satu pemegang (`employee_kode` XOR `worker_kode`) pada header `PaymentOutBody`, dan kueri `L1412` hanya menarik amplop milik `person_kode` tunggal tersebut.
   - Oleh karena itu, **satu pembayaran `KAS_KECIL` tidak dapat menyedot lintas 2 orang pemegang kas yang berbeda** (bila nominal `Rp 5.000.000` dipecah pada Amplop A milik Andi `Rp 3.000.000` dan Amplop B milik Budi `Rp 2.000.000`, pembayaran akan **ditolak `HTTP 400`** karena `global_sisa` per individu tidak mencukupi).
   - Untuk 1 pemegang yang punya beberapa amplop (mis. Andi punya 2 amplop), `credit_line` (`L1403-1409`) mengirim satu `JournalLine` kredit `akun_kas_kecil` dengan `employee_kode=pemegang_emp, worker_kode=pemegang_worker`, sehingga lolos `V-04` (`rules.py:L137-138`) dan subledger kas kecil per personil tetap sinkron.
   - **Cacat Kritis Pemegang Tukang (`worker_kode`) saat Void:** Meski `_create_payment_out_core` mengizinkan `worker_kode` sebagai pemegang `KAS_KECIL`, `void_payment_out` (`L1642`) memblokir setiap `payment_out_header` yang memiliki `worker_kode` sebagai dokumen Payroll (`HTTP 400`).
4. **Update Status, `petty_cash_lines`, & Risiko Double-Counting Proyek:**
   - Status diperbarui menjadi `LUNAS` jika `new_terpakai >= doc['nominal']`, else `PARTIAL` (`L1604-1605`).
   - `petty_cash_lines` (`L1595-1599`) diisi `coa_kode = akun_hutang` (`2200010`), `cost_center = None`, `rab_komponen_kode = None`, `link_02 = NULL`. Karena `cost_center = None` dan `rab_komponen_kode = None` serta `link_02 = NULL`, baris ini **tidak** ikut terhitung di `get_variance_report` (`core/po_match_service.py:L389-415`) maupun `project_profitability_api.py:L227-231` — sehingga **tidak memicu double-counting biaya proyek** dengan `purchase_invoice_lines`.
   - Catatan tambahan: `INSERT INTO petty_cash_lines` (`L1596`) tidak menyertakan kolom `created_by`, sehingga selalu jatuh ke default `'system'` (terlihat di seluruh 3 baris produksi). Selain itu, loop kunci/update di `L1425-1437` dan `L1605` memakai `petty-cash-balance:{branch_id}:{person_type}:{person_kode}`, berbeda nama key dengan kunci di `routes/petty_cash_api.py:L1288` (`petty-cash-settlement:{branch_id}:EMP:{kode}`), sehingga pada PostgreSQL berpotensi *race condition* jika SPJ `pertanggungjawaban` berjalan paralel dengan `payment-out` `KAS_KECIL` untuk orang yang sama.

---

### 3.4 Jalur 4 — Alokasi `kasbon_kode` di dalam `create_payment_out` (`L1502-1529`)

**Analisis Jalur 4:**
- Jalur `elif line.kasbon_kode:` (`L1502-1529`) **masih aktif dan bisa diakses melalui API** bila `payment_method_kode` adalah `TRANSFER`, `TUNAI`, atau `CASH_BANK` (hanya `POTONG_DP` dan `KAS_KECIL` yang memblokirnya).
- Di DB Production (`mode=ro`), jumlah baris `payment_out_lines` dengan `kasbon_kode IS NOT NULL` adalah **`0`**.
- **Pelanggaran Domain & Cacat Implementasi:**
  1. Melanggar kodrat wadah P2P (`PUR-04`): mencampur pencairan/pelunasan kasbon karyawan/tukang ke modul pembayaran pembelian dengan `modul=SystemModule.PURCHASE_PAYMENT`.
  2. Jika dipanggil hanya dengan `kasbon_kode` (`vendor_kode=NULL`), barisnya **hilang** dari `get_payments_out` (`L1826-1830`), dan tidak memperbarui status maupun saldo tabel `kasbon` (bahkan tidak memeriksa `is_void` / `branch_id` pada `kasbon`!).

---

## BAGIAN 4 — BEDAH ALOKASI MULTI-FAKTUR, `verify_invoice_outstanding`, `get_summary` & KONSISTENSI `branch_id`

#### Kutipan Kode Verbatim — `core/journal_service.py:L696-729`
```python
696: def verify_invoice_outstanding(c, invoice_table: str, line_table: str, fk_col: str, invoice_kode: str, alokasi_sen: int) -> int:
697:     """
698:     Memverifikasi saldo sisa tagihan/piutang dalam transaksi aktif untuk mencegah
699:     Overpayment / Negative Outstanding Balance (Sunken Flaw #1 & #5).
700:     [UPDATED - BUG-PUR-SLS-OVP-01]: Mengecualikan pembayaran berstatus 'VOID'.
701:     [CONTRACTOR BILLING NETTO AMORTIZATION]: Untuk kwitansi termin kontraktor (anchor_1='KWITANSI_TERMIN'),
702:     nilai tagihan total sudah berupa Netto (potongan DP sudah diamortisasi langsung ke GL).
703:     Baris alokasi DP (h.anchor_1 = 'DP') di subledger tidak boleh memotong saldo piutang untuk kedua kalinya.
704:     """
705:     c.lock_transaction_key(f"inv_lock_{invoice_kode}")
706:     cols = "kode, total, status, anchor_1" if invoice_table == "sales_invoices" else "kode, total, status"
707:     inv = c.execute(f"SELECT {cols} FROM {invoice_table} WHERE kode=?", (invoice_kode,)).fetchone()
708:     if not inv or inv['status'] == 'VOID':
709:         raise HTTPException(404, f"Invoice {invoice_kode} tidak ditemukan/void")
710:     header_table = line_table.replace('_lines', '_header')
711:     extra_filter = (
712:         "AND NOT ("
713:         "  COALESCE(l.link_02, '') = 'KWITANSI_DP_AMORTIZATION' "
714:         "  OR (COALESCE(h.anchor_1, '') = 'DP' "
715:         "      AND COALESCE(l.keterangan, '') LIKE 'Pemotongan DP Termin Kontraktor%')"
716:         ")"
717:     ) if inv.get('anchor_1') == 'KWITANSI_TERMIN' else ""
718:     paid_row = c.execute(
719:         f"SELECT COALESCE(SUM(l.nominal_alokasi),0) AS paid_amount "
720:         f"FROM {line_table} l "
721:         f"JOIN {header_table} h ON h.kode = l.header_kode "
722:         f"WHERE l.{fk_col}=? AND h.status <> 'VOID' {extra_filter}",
723:         (invoice_kode,)
724:     ).fetchone()
725:     paid = int(paid_row['paid_amount']) if paid_row else 0
726:     sisa = int(inv['total']) - paid
727:     if alokasi_sen > sisa:
728:         raise HTTPException(400, f"Alokasi ({from_sen(alokasi_sen)}) melebihi sisa outstanding invoice {invoice_kode} ({from_sen(sisa)}).")
729:     return sisa
```

#### Kutipan Kode Verbatim — `routes/purchase_api.py:L328-341` & `L1852-1886`
```python
328: def _update_invoice_status(c, invoice_kode: str):
329:     """Recalculate status invoice berdasarkan total pembayaran."""
330:     inv = row(c.execute("SELECT total, status FROM purchase_invoices WHERE kode=?", (invoice_kode,)).fetchone())
331:     if not inv or inv['status'] == TransactionStatus.VOID.value:
332:         return
333:     paid = _scalar(c, "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl JOIN payment_out_header ph ON pl.header_kode = ph.kode WHERE pl.purchase_invoice_kode=? AND ph.status <> 'VOID'", (invoice_kode,))
334:     if paid >= inv['total']:
335:         new_status = TransactionStatus.LUNAS.value
336:     elif paid > 0:
337:         new_status = TransactionStatus.PARTIAL.value
338:     else:
339:         new_status = TransactionStatus.OUTSTANDING.value
340:     c.execute("UPDATE purchase_invoices SET status=? WHERE kode=?", (new_status, invoice_kode))
```
```python
1852: @router.get("/purchase/summary")
1853: def get_summary():
1854:     with db() as c:
1855:         branch_id = get_current_branch_id(c)
1856:         outstanding = _scalar(c,
1857:             f"SELECT COALESCE(SUM(total),0) FROM purchase_invoices WHERE status='{TransactionStatus.OUTSTANDING.value}' AND branch_id=?", (branch_id,)
1858:         )
1859:         partial = _scalar(c,
1860:             f"SELECT COALESCE(SUM(total),0) FROM purchase_invoices WHERE status='{TransactionStatus.PARTIAL.value}' AND branch_id=?", (branch_id,)
1861:         )
1862:         total_paid_amount = _scalar(c,
1863:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
1864:             "JOIN payment_out_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
1865:             "WHERE pl.purchase_invoice_kode IS NOT NULL AND ph.branch_id=?", (branch_id,)
1866:         )
1867:         # Sisa hutang partial = total partial invoices - payments on those invoices
1868:         partial_paid = _scalar(c,
1869:             "SELECT COALESCE(SUM(pl.nominal_alokasi),0) FROM payment_out_lines pl "
1870:             "JOIN payment_out_header ph ON pl.header_kode=ph.kode AND ph.status <> 'VOID' "
1871:             "JOIN purchase_invoices pi ON pl.purchase_invoice_kode=pi.kode "
1872:             f"WHERE pi.status='{TransactionStatus.PARTIAL.value}' AND pi.branch_id=? AND ph.branch_id=?", (branch_id, branch_id)
1873:         )
1874:         count_outstanding = _scalar(c,
1875:             f"SELECT COUNT(*) FROM purchase_invoices WHERE status='{TransactionStatus.OUTSTANDING.value}' AND branch_id=?", (branch_id,)
1876:         )
1877:         count_partial = _scalar(c,
1878:             f"SELECT COUNT(*) FROM purchase_invoices WHERE status='{TransactionStatus.PARTIAL.value}' AND branch_id=?", (branch_id,)
1879:         )
1880:     return {
1881:         "total_hutang": _money_response(outstanding + partial - partial_paid),
1882:         "outstanding": _money_response(outstanding),
1883:         "partial": _money_response(partial - partial_paid),
1884:         "count_outstanding": count_outstanding,
1885:         "count_partial": count_partial,
1886:     }
```

**Temuan Audit Bagian 4:**
1. **Validasi Faktur & Overpayment via Duplikasi `invoice_kode` dalam 1 Request:**
   - Caller (`L1480-1490`) memeriksa `is_active == 1`, `branch_id == branch_id`, `status != 'VOID'`, `vendor_kode == b.vendor_kode`, dan cut-off kronologis `inv['tanggal'] <= b.tanggal`.
   - `verify_invoice_outstanding` (`core/journal_service.py:L705-729`) tidak memeriksa `branch_id` di SQL-nya sendiri, tetapi `purchase_invoices.kode` ber-`PRIMARY KEY` unik global.
   - **CELAH KRITIS OVERPAYMENT:** Loop `for line in b.lines:` (`L1469-1531`) memanggil `verify_invoice_outstanding` **sebelum** baris `payment_out_lines` di-`INSERT` (`L1570-1578`), dan **tidak** mengagregasi alokasi per `invoice_kode` di memori maupun menolak duplikasi `invoice_kode` dalam `b.lines`. Akibatnya, 1 request dengan 2 baris menunjuk `invoice_kode` yang sama lolos `verify_invoice_outstanding` secara independen dan menyebabkan *overpayment* (`sisa_hutang < 0`) serta saldo debit berlebih pada `2200010`.
2. **Locking Per Faktur (`c.lock_transaction_key`):**
   - Dipanggil di `verify_invoice_outstanding` (`L705`) per `invoice_kode`. Aman di SQLite (karena `BEGIN IMMEDIATE` global), tetapi di PostgreSQL tidak mengurutkan `invoice_kode` sebelum mengunci sehingga rentan deadlock AB-BA untuk request multi-faktur paralel.
3. **Audit `get_summary` (`L1852-1886`) & `_update_invoice_status` (`L328-340`):**
   - `get_summary` memfilter `branch_id` pada `purchase_invoices` maupun `payment_out_header` (`ph.branch_id = ?`), mengecualikan faktur `VOID` (hanya mengambil `OUTSTANDING` dan `PARTIAL`), memakai `from_sen` untuk konversi presisi integer sen.
   - Namun: (a) `total_paid_amount` (`L1862-1866`) dihitung tapi tidak dipakai di return dict (*dead query*), (b) tidak ada pengecekan `is_active = 1` pada `purchase_invoices`, (c) `ph.status <> 'VOID'` menghitung pembayaran `DRAFT` bila ada, dan (d) `get_summary` **tidak menghitung `overdue`** sama sekali (perhitungan `overdue` hanya ada di UI `PurchasePaymentsPage.jsx:L451`).
   - `_update_invoice_status` (`L334`) menggunakan `if paid >= inv['total']` sehingga jika terjadi overpayment, status tetap ditandai `LUNAS` tanpa proteksi atau peringatan, dan tidak menyaring `branch_id` ataupun membedakan `DRAFT` vs `POSTED` (`ph.status <> 'VOID'`).

---

## BAGIAN 5 — AUDIT UI `PurchasePaymentsPage.jsx` & OUT-OF-THE-BOX (KODRAT WADAH & REALITA OPERASIONAL)

#### Kutipan Kode Verbatim — `frontend-v2/src/pages/PurchasePaymentsPage.jsx:L86-112`, `L267-277`, `L344-373`, `L520-536`, `L828-911`
```javascript
86:   const load = useCallback(() => {
87:     setLoading(true);
88:     Promise.all([
89:       getPurchasePayments(),
90:       getPurchaseInvoices({ status: TX.OUTSTANDING }), // Hanya ambil invoice yang belum lunas
91:       getBankAccounts(),
92:       getPaymentMethods(),
93:       getEmployees().catch(() => []),
94:       getWorkers().catch(() => []),
95:       getCoaList({ is_leaf: 1, is_active: 1 }).catch(() => []),
96:       getPurchaseSummary().catch(() => null)
97:     ])
98:       .then(([pays, invs, accs, meths, emps, wrks, coas, sumData]) => {
99:         setRows(Array.isArray(pays) ? pays : (pays.data || []));
100:         setInvoices(Array.isArray(invs) ? invs : (invs.data || []));
101:         setAccounts(Array.isArray(accs) ? accs : (accs.data || []));
102:         setMethods(Array.isArray(meths) ? meths : (meths.data || []));
103:         setEmployees(Array.isArray(emps) ? emps : (emps.data || []));
104:         setWorkers(Array.isArray(wrks) ? wrks : (wrks.data || []));
105:         if (sumData) setSummary(sumData);
106:         const coaArr = Array.isArray(coas) ? coas : (coas?.data || []);
107:         const cashOnly = coaArr.filter(c => c.anchor_1 === 'ROLE_CASH_PHYSICAL' || c.anchor_1 === 'ROLE_CASH');
108:         setCashAccounts(cashOnly);
109:       })
110:       .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
111:       .finally(() => setLoading(false));
112:   }, [toast]);
```
```javascript
267:   const allMethods = useMemo(() => {
268:     const validCodes = ['TRANSFER', 'CASH', 'POTONG_DP', 'KAS_KECIL'];
269:     const filtered = (methods || []).filter(m => validCodes.includes(m.kode) && m.is_active);
270:     const map = new Map(filtered.map(m => [m.kode, m]));
271:     return [
272:       map.get('TRANSFER') || { kode: 'TRANSFER', label: 'Transfer Bank', is_non_cash: 0 },
273:       map.get('CASH') || map.get('TUNAI') || { kode: 'CASH', label: 'Kas Tunai (Kas Kantor / Brankas)', is_non_cash: 0 },
274:       map.get('POTONG_DP') || { kode: 'POTONG_DP', label: 'Potong Uang Muka (DP Vendor)', is_non_cash: 1 },
275:       map.get('KAS_KECIL') || { kode: 'KAS_KECIL', label: 'Kas Kecil (Petty Cash)', is_non_cash: 1 },
276:     ];
277:   }, [methods]);
```
```javascript
344:     setSaving(true);
345:     try {
346:       await createPurchasePayment({
347:         tanggal: form.tanggal,
348:         vendor_kode: selectedInv.vendor_kode,
349:         payment_method_kode: form.metode,
350:         bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || form.metode === 'CASH') ? null : (form.bank_account_kode || null),
351:         settlement_coa_kode: (form.metode === 'CASH' && form.settlement_coa_kode) ? form.settlement_coa_kode : null,
352:         employee_kode: form.metode === 'KAS_KECIL' ? (form.employee_kode || null) : null,
353:         worker_kode: form.metode === 'KAS_KECIL' ? (form.worker_kode || null) : null,
354:         nominal_total: parseFloat(form.nominal),
355:         keterangan: form.keterangan || form.no_referensi || '',
356:         no_ref_eksternal: form.no_referensi || null,
357:         lines: [
358:           {
359:             invoice_kode: selectedInv.kode || selectedInv.no_invoice,
360:             nominal_alokasi: parseFloat(form.nominal),
361:             keterangan: form.keterangan || `Pelunasan tagihan`
362:           }
363:         ]
364:       });
```
```javascript
520:       key: '_actions', label: '', width: '180px',
521:       render: (_, row) => (
522:         <div className="flex gap-1">
523:           <Button
524:             size="sm"
525:             variant="ghost"
526:             onClick={() => { setSelectedPaymentData(row); setDisbursementPreviewOpen(true); }}
527:             title="Pratinjau &amp; Cetak Bukti Kas Keluar (A5 Landscape)"
528:           >
529:             💸 BKK (A5)
530:           </Button>
531:           {row.status === 'POSTED' && (
532:             <Button size="sm" variant="danger" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}>Void</Button>
533:           )}
534:         </div>
535:       ),
```
```javascript
828:             {/* Skenario 2: KAS TUNAI / MULTI-BRANKAS */}
829:             {(form.metode === 'CASH' || form.metode === 'TUNAI') && (
830:               <div className="col-span-2 p-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)] space-y-2">
831:                 <label className="block text-xs font-semibold text-[var(--color-fg)]">
832:                   Sumber Pengeluaran Kas Fisik {cashAccounts.length > 1 && <span className="text-[var(--color-red)]">*</span>}
833:                 </label>
834:                 {cashAccounts.length > 1 ? (
835:                   <>
836:                     <select
837:                       className={inputClass}
838:                       value={form.settlement_coa_kode}
839:                       onChange={(e) => setForm(p => ({ ...p, settlement_coa_kode: e.target.value }))}
840:                     >
841:                       <option value="">-- Pilih Brankas / Kas Pengeluaran ({cashAccounts.length} Brankas) --</option>
842:                       {cashAccounts.map(c => (
843:                         <option key={c.kode} value={c.kode}>
844:                           {c.kode} - {c.nama}
845:                         </option>
846:                       ))}
847:                     </select>
```

#### Kutipan Kode Verbatim — `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx:L144-152`
```javascript
144:                 {/* Sumber Dana & Akun */}
145:                 <div className="flex items-start">
146:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Sumber Dana :</span>
147:                   <div className="flex-1 text-[11px] text-gray-700 flex flex-wrap gap-4">
148:                     <span>Metode: <strong className="font-semibold text-gray-900">{pmt.payment_method_label || pmt.payment_method_kode || 'Transfer'}</strong></span>
149:                     {pmt.bank_account_kode && <span>Akun/Bank: <strong className="font-mono text-gray-900">{pmt.bank_account_kode}</strong></span>}
150:                     {pmt.no_referensi && <span>No. Ref: <strong className="font-mono text-gray-900">{pmt.no_referensi}</strong></span>}
151:                   </div>
152:                 </div>
```

#### Kutipan Kode Verbatim — `frontend-v2/src/api/purchase.js:L58-81`
```javascript
58: // ── Purchase Payments ──────────────────────────────────────────────
59: export const getPurchasePayments  = (params = {}) => {
60:   const q = new URLSearchParams(params).toString();
61:   return GET(`/purchase/payments-out${q ? '?' + q : ''}`);
62: };
63: export const createPurchasePayment = (body) => POST('/purchase/payments-out', body);
64: export const voidPurchasePayment   = (kode) => DEL(`/purchase/payments-out/${kode}`);
65: export const previewPurchasePaymentDisbursement = (kode) => downloadFile(
66:   `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-preview?output_format=PDF`,
67:   `${kode}-preview.pdf`,
68: );
69: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
70: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
71: export const printPurchasePaymentDisbursement = (kode) => postDownloadFile(
72:   `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-print?output_format=PDF`,
73:   `${kode}.pdf`,
74: );
75: export const getVendorDpBalance = (vendorKode) => {
76:   const q = new URLSearchParams({ vendor_kode: vendorKode }).toString();
77:   return GET(`/purchase/vendor-dp-balance?${q}`);
78: };
79: 
80: // ── Purchase Summary KPI ───────────────────────────────────────────
81: export const getPurchaseSummary   = () => GET('/purchase/summary');
```

**Bedah Temuan UI & Out-of-the-Box:**
1. **Metode Kas Tunai Mati Total di UI (`PurchasePaymentsPage.jsx:L268-276`):** Karena `validCodes` mengecualikan `'TUNAI'` sementara DB tidak punya `'CASH'`, pilihan "Kas Tunai" di UI selalu mengirim `'CASH'` dan **100% ditolak backend dengan `HTTP 400`**.
2. **Tab Riwayat Pembayaran Buta > 30 Hari (`L89` vs `routes/purchase_api.py:L1811-1815`):** `getPurchasePayments()` dipanggil tanpa parameter, sehingga backend membatasi hanya 30 hari terakhir. Pada tanggal hari ini (`2026-11-24`), ke-3 pelunasan AP historis (`2026-09-14`, `2026-09-15`, `2026-10-08`) semuanya berusia > 30 hari, sehingga tab *Riwayat Pembayaran* tampil **kosong total (0 baris)** tanpa opsi filter periode/pencarian di UI!
3. **Keterputusan Alur Transfer vs Rekonsiliasi Bank:** Berbeda dari `create_instant_cash` (`L1899`) yang memaksa `ref_bank_index` di muka, `create_payment_out` tidak menerima `ref_bank_index` sama sekali dan langsung mengkredit Bank di GL. Desain pemisahan ini wajar untuk pembayaran hutang yang dicatat *sebelum* impor rekening koran (`BOOK_TIMING` -> rekonsiliasi belakangan). Namun fakta kode `reconciliation_service.py` mengungkap 3 kesenjangan nyata:
   - Apabila mutasi bank *sudah* diimpor (`172` mutasi `DB` `STAGING` saat ini ada di DB Production), UI pelunasan AP tidak menampilkan kandidat auto-match bank (`_auto_match_bank_stmt` hanya ada di `get_invoice`, bukan di `PurchasePaymentsPage.jsx`), sehingga operator rawan membukukan ulang lewat `Quick Adjust` bank.
   - `reconciliation_service.py` hanya mendukung **1-ke-1** (`1 bank_statements` <-> `1 journal_lines` nominal identik). Pembayaran 1 transfer bank gabungan untuk beberapa `PAYRMB` terpisah (atau selisih biaya admin transfer) tidak dapat direkonsiliasi.
   - `void_payment_out` (`L1709`) tidak dapat melepas klaim mutasi bank hasil rekonsiliasi (`ref_module='journal'`), memaksa operator keluar dulu ke halaman Rekonsiliasi Bank untuk `unmatch`.
4. **UI Tidak Mendukung Alokasi Multi-Faktur:** Backend (`PaymentOutBody.lines`) dirancang mendukung N faktur dalam 1 pembayaran, namun form `PurchasePaymentsPage.jsx` hanya mengirim 1 baris `lines` (`L357-363`).
5. **UI `KAS_KECIL` Tidak Menampilkan Saldo Pemegang Kas Kecil:** Berbeda dengan `POTONG_DP` yang memanggil `getVendorDpBalance` dan menampilkan banner saldo DP (`L745-760`), pilihan `KAS_KECIL` tidak memanggil `GET /api/petty-cash/summary` untuk menampilkan sisa kas kecil karyawan/tukang yang dipilih.
6. **Field `no_referensi` Tidak Sinkron & Audit Cetak Terputus di Modal BKK (`PurchaseDisbursementPreviewModal.jsx:L150`):** Modal membaca `pmt.no_referensi`, padahal API mengembalikan `no_ref_eksternal` (kolom tabel `payment_out_header.no_ref_eksternal`) — sehingga nomor referensi di pratinjau BKK selalu kosong. Selain itu, tombol BKK membuka modal klien langsung tanpa menyentuh `previewPurchasePaymentDisbursement` / `printPurchasePaymentDisbursement` (`api/purchase.js:L65-74`), membuat `print_count` dan log cetak resmi `report_pdf_api.py:L2582` tidak tercatat.
7. **Pecahnya Sumber Dana (`bank_accounts` vs `sumber_dana`) & Wadah Ganda `payment_out_header`:** AP memakai `bank_accounts` + `akun_debet_default` (salah kaprah nama kolom debet untuk sisi kredit) serta mengabaikan `sumber_dana_kode`/`status_pencairan`, sementara Payroll memakai `sumber_dana` di tabel `payment_out_header` yang sama.

---

## BAGIAN 6 — PENILAIAN SIMULASI LOGIKA AKUNTANSI

### 6.1 Simulasi 1 — Serangan Overpayment via Duplikasi `invoice_kode` dalam 1 Request & Multi-Faktur Cicilan Ganjil

- **Skenario 1A (Duplicate Line Overpayment):** Faktur `INV-A` total `Rp 10.000.000` (`1.000.000.000 sen`), status `OUTSTANDING`. Request `POST /api/purchase/payments-out` mengirim `nominal_total = 12000000`, `lines = [{"invoice_kode": "INV-A", "nominal_alokasi": 6000000}, {"invoice_kode": "INV-A", "nominal_alokasi": 6000000}]`.
  - **Trace baris-per-baris:**
    1. `routes/purchase_api.py:L1322`: `nominal_total_sen = 1_200_000_000`.
    2. `L1469-1501` Iterasi 1 (`line 1`, `alokasi_sen = 600_000_000`):
       - `L1492` -> `verify_invoice_outstanding` (`core/journal_service.py:L705-729`): membaca `inv['total'] = 1_000_000_000`, `paid = 0` (karena belum ada `INSERT payment_out_lines`), `sisa = 1_000_000_000`. Cek `600_000_000 > 1_000_000_000` bernilai `False` -> **LOLOS**.
       - `L1494-1501`: menambah `JournalLine(coa_kode='2200010', debit=6000000)`.
    3. `L1469-1501` Iterasi 2 (`line 2`, `alokasi_sen = 600_000_000`):
       - `L1492` -> `verify_invoice_outstanding`: `payment_out_lines` belum di-INSERT, sehingga `paid` masih `0`, `sisa = 1_000_000_000`. Cek `600_000_000 > 1_000_000_000` bernilai `False` -> **LOLOS LAGI**.
       - `L1494-1501`: menambah `JournalLine(coa_kode='2200010', debit=6000000)`.
    4. `L1533`: `sum_alokasi_sen (1_200_000_000) == nominal_total_sen (1_200_000_000)` -> **LOLOS**.
    5. `L1538-1548`: `write_journal` memposting jurnal seimbang (`DR 2200010 Rp 6.000.000 + DR 2200010 Rp 6.000.000 / CR Bank Rp 12.000.000`).
    6. `L1570-1580`: menyisipkan `payment_out_lines` `id=1` (`600_000_000`) dan `id=2` (`600_000_000`), tidak bentrok PK `(header_kode, id)`.
    7. `_update_invoice_status(c, 'INV-A')` (`L333-340`): `paid = 1_200_000_000 >= 1_000_000_000` -> `purchase_invoices.status = 'LUNAS'`.
    8. `get_invoices` (`L426`) / `get_invoice` (`L527`): `sisa_hutang = 1_000_000_000 - 1_200_000_000 = -200_000_000` (`-Rp 2.000.000`, **OVERPAID**!).
  - **Vonis Skenario 1A:** **`ANOMALI / CACAT`** (Kritis — bypass penuh proteksi overpayment).

- **Skenario 1B (Cicilan Parsial Ganjil 3x):** Faktur `Rp 10.000.001` (`1_000_000_100 sen`) dibayar bertahap `Rp 3.333.333` (`333_333_300 sen`), `Rp 3.333.334` (`333_333_400 sen`), `Rp 3.333.334` (`333_333_400 sen`).
  - **Trace:**
    1. Cicilan 1 (`333_333_300 sen`): `paid=0`, `sisa=1_000_000_100`, jurnal `DR 2200010 3.333.333 / CR Bank 3.333.333`, `_update_invoice_status` -> `PARTIAL`, saldo GL `2200010` = Kredit `Rp 6.666.668`.
    2. Cicilan 2 (`333_333_400 sen`): `paid=333_333_300`, `sisa=666_666_800`, jurnal `DR 2200010 3.333.334 / CR Bank 3.333.334`, `_update_invoice_status` (`666_666_700 < 1_000_000_100`) -> tetap `PARTIAL`, saldo GL `2200010` = Kredit `Rp 3.333.334`.
    3. Cicilan 3 (`333_333_400 sen`): `paid=666_666_700`, `sisa=333_333_400`, jurnal `DR 2200010 3.333.334 / CR Bank 3.333.334`, `_update_invoice_status` (`1_000_000_100 >= 1_000_000_100`) -> `LUNAS`, saldo GL `2200010` = `Rp 0`.
  - **Vonis Skenario 1B:** **`SELARAS`** (presisi integer sen utuh tanpa selisih pembulatan).

### 6.2 Simulasi 2 — Pelunasan `KAS_KECIL` Auto-Drain Lintas 2 Personil & *Time-Shift*
- **Kondisi:** `PC-001` (`2026-10-02`, `EMP-ANDI`, sisa `Rp 3.000.000`), `PC-002` (`2026-10-15`, `EMP-BUDI`, sisa `Rp 4.000.000`). Faktur `INV-B` (`2026-10-05`, `Rp 5.000.000`) dibayar `KAS_KECIL` tanggal `2026-10-08`.
- **Trace baris-per-baris:**
  - **(a) Amplop mana yang tersedot FIFO:** `L1387` memaksa tepat 1 pemegang (`employee_kode` XOR `worker_kode`), dan kueri `L1412-1422` memfilter `WHERE employee_kode=?`. Maka `PC-001` dan `PC-002` **tidak pernah digabung**. Jika dipilih `EMP-ANDI`, `global_sisa = 300_000_000 < 500_000_000` -> ditolak `HTTP 400` (`L1439-1443`). Jika dipilih `EMP-BUDI`, `global_sisa = 400_000_000 < 500_000_000` -> ditolak `HTTP 400`.
  - **(b) Uji *Time-Shift*:** Bila diuji kasus `EMP-BUDI` melunasi tagihan `Rp 4.000.000` (atau `EMP-ANDI` memegang kedua amplop `PC-001` dan `PC-002`) pada tanggal `2026-10-08`: karena `L1412-1422` tidak memiliki filter `AND tanggal <= ?`, **`PC-002` bertanggal `2026-10-15` AKAN tersedot pada pembayaran tanggal `2026-10-08`** (7 hari sebelum dana `PC-002` cair).
  - **(c) Penyusunan `JournalLine` kredit `1125020` & `V-04`:** `L1403-1409` selalu membentuk **1 baris** `JournalLine(coa_kode='1125020', kredit=b.nominal_total, employee_kode=pemegang_emp, worker_kode=pemegang_worker)`. Tidak dipecah ke 2 orang (sehingga lintas personil tidak terjadi, dan untuk 1 personil lolos `V-04` pada `rules.py:L137`).
  - **(d) Nasib `petty_cash_lines` & dampaknya:** Pada skenario *time-shift* (`EMP-BUDI` bayar `Rp 4.000.000` tgl `2026-10-08` dari `PC-002` tgl `2026-10-15`), `L1595-1599` menyisipkan baris `petty_cash_lines` bertanggal `tanggal_nota = '2026-10-08'`, `coa_kode = '2200010'`, `cost_center = None`, `rab_komponen_kode = None`, `link_02 = None`, `created_by = 'system'`. Akibatnya `get_entity_ledger` (`petty_cash_api.py:L620-671`) mencatat mutasi keluar lebih dulu (`2026-10-08`) sebelum pencairan masuk (`2026-10-15`), dan cut-off subledger `period_routes.py:L632-654` di antara tanggal `2026-10-08..14` menghasilkan `sl_pk = -4.000.000`. Realisasi proyek tidak ter-double-count karena `cost_center=None` dan `rab_komponen_kode=None`.
- **Vonis Simulasi 2:** **`ANOMALI / CACAT`** (lolos *time-shift* masa depan tanpa guard tanggal `pc.tanggal <= b.tanggal`, tidak ada saldo preview pemegang di UI, serta jebakan void bila pemegang adalah `worker_kode`).

### 6.3 Simulasi 3 — Metode Bayar `CASH` / `TUNAI` / `CASH_BANK` di Backend vs UI
- **Trace terhadap DB `payment_methods` (`CASH_BANK`, `KAS_KECIL`, `POTONG_DP`, `TRANSFER`, `TUNAI`):**
  1. **Dari UI (`PurchasePaymentsPage.jsx:L267-277`, `L349`):** `validCodes` mengecualikan `'TUNAI'`, DB tidak memiliki `'CASH'`, sehingga dropdown menampilkan opsi fallback `'CASH'`. Saat submit, UI mengirim `payment_method_kode: 'CASH'` -> Backend `L1337-1342` gagal menemukan `'CASH'` -> **selalu error `HTTP 400 "Metode pembayaran 'CASH' tidak valid"`**.
  2. **API langsung `payment_method_kode = 'TUNAI'`:**
     - Tanpa `settlement_coa_kode` & tanpa `bank_account_kode`: `L1337` cocok `'TUNAI'` (`akun_debet_default=''`), `L1447` `False`, `L1453` memanggil `resolve_bank_coa` -> fallback ke `settings.akun_kas` (`1100010`) -> **berhasil**.
     - Dengan `settlement_coa_kode` (mis. `'1100011'`): `L1447-1451` memakai `cash_coa` dan hanya memanggil `assert_leaf_coa` (**tanpa** memverifikasi kategori kas `ROLE_CASH_PHYSICAL`, sehingga COA non-kas yang masih leaf dapat lolos bila dikirim langsung ke API).
  3. **API langsung `payment_method_kode = 'CASH_BANK'`:**
     - Tanpa `bank_account_kode`: lolos Pydantic `L185-196`, `L1447` `False` (mengabaikan `settlement_coa_kode`), `resolve_bank_coa` (`L672`) hanya menolak `TRANSFER` -> **silent fallback ke `settings.akun_kas` (`1100010`)**.
     - Dengan `bank_account_kode = 'BNKRMB-BCA001'`: lolos Pydantic, `resolve_bank_coa` mengembalikan `'1110010'` dan `stored_bank_kode = 'BNKRMB-BCA001'`.
- **Vonis Simulasi 3:** **`ANOMALI / CACAT`** (pembayaran tunai via UI rusak total 100%; API `'CASH_BANK'` silent-fallback ke kas saat tanpa bank; `'TUNAI'` dengan `settlement_coa_kode` tidak memvalidasi role kas fisik).

---

## BAGIAN 7 — RINGKASAN TEMUAN FILE 03A & KLASIFIKASI FILTER PROPORSIONALITAS

| ID Temuan & Judul Singkat | Lokasi Kode Verbatim | Tingkat Keparahan | Akar Mengapa Gagal (Gejala vs Cacat Alur/Desain) | Dampak Akuntansi / Operasional (*Blast Radius*) | Klasifikasi Proporsionalitas |
|---|---|---|---|---|---|
| **P2P-03A-01** — Duplikasi `invoice_kode` dalam 1 request `lines` lolos cek overpayment | `routes/purchase_api.py:L1469-1501`, `L1570-1580`; `core/journal_service.py:L696-729` | **KRITIS** | `verify_invoice_outstanding` dipanggil per baris sebelum `INSERT payment_out_lines`, tanpa agregasi alokasi per faktur maupun penolakan duplikat `invoice_kode` | Faktur AP bisa terbayar melebihi total tagihan (`sisa_hutang < 0`), status tetap `LUNAS`, dan saldo debit Hutang Dagang (`2200010`) menjadi tidak wajar | **`SURGICAL FIX`** |
| **P2P-03A-02** — Pelunasan Kas Tunai di UI 100% gagal (`CASH` vs `TUNAI`) | `frontend-v2/src/pages/PurchasePaymentsPage.jsx:L267-277`, `L349-351`; `routes/purchase_api.py:L1337-1342` | **KRITIS** | UI menghardcode `validCodes = ['TRANSFER', 'CASH', 'POTONG_DP', 'KAS_KECIL']` sehingga membuang `'TUNAI'` dari master DB dan selalu mengirim `'CASH'` yang tidak ada di `payment_methods` | Seluruh pelunasan AP tunai lewat antarmuka pengguna ditolak `HTTP 400`; fitur multi-brankas kas di UI lumpuh total | **`SURGICAL FIX`** |
| **P2P-03A-03** — Auto-drain `KAS_KECIL` tidak memeriksa `tanggal <= b.tanggal` (*time-shift*) | `routes/purchase_api.py:L1412-1422` | **TINGGI** | Kueri amplop `petty_cash` hanya memfilter `status IN ('OUTSTANDING','PARTIAL')` tanpa batas kronologis `tanggal <= b.tanggal` (sudah kejadian di DB: `PAYRMB-2609-008` tgl `2026-09-14` menyedot `KKCRMB-2609-011` tgl `2026-09-15`) | Pertanggungjawaban faktur mendahului tanggal pencairan kas kecilnya, membalik saldo berjalan harian di `get_entity_ledger` dan merusak cut-off subledger `period_routes` | **`SURGICAL FIX`** |
| **P2P-03A-04** — False-positive Payroll block saat void AP `KAS_KECIL` pemegang Tukang (`worker_kode`) | `routes/purchase_api.py:L1387`, `L1552`, `L1642-1651` | **TINGGI** | `void_payment_out` memakai heuristik `bool(pay.get('worker_kode'))` untuk mendeteksi Payroll tanpa mengecek ketiadaan `vendor_kode` / `payment_out_lines` | Pembayaran faktur pembelian via `KAS_KECIL` dengan pemegang `Tukang` berhasil diposting namun terkunci permanen tidak dapat di-void (`HTTP 400`) | **`SURGICAL FIX`** |
| **P2P-03A-05** — Jalur `kasbon_kode` aktif & tidak terisolasi di `/purchase/payments-out` | `routes/purchase_api.py:L141-145`, `L1329`, `L1502-1529`, `L1826-1830` | **SEDANG** | `PaymentAllocation.kasbon_kode` masih diterima oleh metode `TRANSFER`/`TUNAI`/`CASH_BANK`, tanpa update status tabel `kasbon` dan tanpa terlihat di `get_payments_out` | Kebocoran domain P2P, dokumen kasbon siluman di `payment_out_header` tanpa jejak di UI AP maupun pelunasan subledger `kasbon` | **`SURGICAL FIX`** |
| **P2P-03A-06** — `settlement_coa_kode` pada `TUNAI` tanpa validasi role kas & silent fallback pada `CASH_BANK` | `routes/purchase_api.py:L1447-1456`; `core/journal_service.py:L672-693` | **SEDANG** | `L1449` hanya memanggil `assert_leaf_coa` tanpa cek `ROLE_CASH_PHYSICAL`, `_check_cash_outward_guard` hanya aktif pada `modul == 'KK'`, dan `resolve_bank_coa` hanya mewajibkan bank untuk `'TRANSFER'` | API langsung dapat mengkredit COA non-kas saat bayar `'TUNAI'`, dan `'CASH_BANK'` tanpa `bank_account_kode` diam-diam mengkredit `akun_kas` | **`SURGICAL FIX`** |
| **P2P-03A-07** — Riwayat Pembayaran UI kosong (>30 hari) & `no_referensi` BKK tidak sinkron | `routes/purchase_api.py:L1811-1815`; `PurchasePaymentsPage.jsx:L89`, `L526`; `PurchaseDisbursementPreviewModal.jsx:L150` | **SEDANG** | Backend membatasi `get_payments_out` 30 hari terakhir jika tanpa filter, UI tidak mengirim filter/pencarian periode, dan modal BKK membaca `no_referensi` alih-alih `no_ref_eksternal` serta melewati endpoint audit cetak | Seluruh 3 pembayaran AP produksi saat ini hilang dari tab Riwayat (0 baris); cetak BKK tanpa nomor referensi eksternal dan tanpa `print_count` | **`SURGICAL FIX`** |
| **P2P-03A-08** — Keterputusan `create_payment_out` vs `bank_statements`, tidak ada many-to-one recon, & `void` tak melepas `ref_module='journal'` | `routes/purchase_api.py:L1709`; `core/reconciliation_service.py:L111-136`, `L299-443`; `PurchasePaymentsPage.jsx:L346-364` | **SEDANG** | AP Transfer memposting bank lebih dulu tanpa opsi `ref_bank_index` maupun preview `_auto_match_bank_stmt`; rekonsiliasi hanya 1-ke-1; `void_payment_out` hanya melepas `ref_module='payment_out_header'` | Risiko salah `Quick Adjust` ganda atas mutasi bank `STAGING`, tidak bisa rekonsiliasi 1 transfer gabungan untuk >1 dokumen AP, dan void pembayaran yang sudah direkon ditolak `void_journal` | **`JALUR ALTERNATIF OPERASIONAL`** |
| **P2P-03A-09** — `petty_cash_lines` auto-drain merekam `created_by='system'` & lock key berbeda dengan SPJ | `routes/purchase_api.py:L1400`, `L1595-1599`; `routes/petty_cash_api.py:L1288` | **RENDAH** | `INSERT INTO petty_cash_lines` melewatkan kolom `created_by`, dan prefix lock `petty-cash-balance:{branch_id}:{person_type}:{person_kode}` berbeda dengan `petty-cash-settlement:{branch_id}:{holder_lock}` | Jejak operator pada subledger `petty_cash_lines` hilang menjadi `'system'`; di PostgreSQL ada potensi balapan antar SPJ dan `KAS_KECIL` | **`SURGICAL FIX`** |
| **P2P-03A-10** — Wadah bersama `payment_out_header` AP + Payroll (92,3% Payroll) & duplikasi mekanisme `sumber_dana` vs `bank_accounts` | `migrations/runner.py:L1689-1760`; `routes/purchase_api.py:L1564-1568`; `payroll/services/payroll_payment_service.py:L540-544` | **SEDANG** | Skema DBV-87 menyatukan AP dan Payroll pada `payment_out_header` tanpa kolom pembeda domain eksplisit (`payment_domain`), sementara AP tidak memakai `sumber_dana_kode`/`status_pencairan` | Ketergantungan pada filter heuristik lintas modul (`get_payments_out`, `void_payment_out`, `report_pdf_api`) yang rapuh bila ada kasus tepi | **`PARKIR SADAR (DBV-88)`** |
| **P2P-03A-11** — UI tidak mendukung multi-faktur, tidak ada preview saldo `KAS_KECIL`, dan `get_summary` tidak hitung `overdue` / ada *dead query* | `PurchasePaymentsPage.jsx:L357-363`, `L864-911`; `routes/purchase_api.py:L1862-1886` | **RENDAH** | Form UI hanya memetakan 1 faktur dan tidak memanggil `/petty-cash/summary`; `get_summary` menghitung `total_paid_amount` tanpa dipakai dan mengabaikan `is_active=1` / `overdue` | Operator harus mengulang input bila membayar beberapa faktur sekaligus dalam 1 transfer, dan menebak sisa saldo kas kecil pemegang | **`JALUR ALTERNATIF OPERASIONAL`** |
| **P2P-03A-12** — Fondasi presisi integer sen, `POTONG_DP` guard, isolasi `get_payments_out`, dan tidak ada double-counting biaya proyek pada `KAS_KECIL` | `routes/purchase_api.py:L1271-1288`, `L1360-1384`, `L1598`, `L1826-1830`; `core/po_match_service.py:L389-415` | **PONDASI KUAT** | Konversi `to_sen`/`from_sen` eksak, `POTONG_DP` mengunci `vendor-dp` dan mengecualikan reversal, `get_payments_out` menyaring `PAYRMB-2610-011` (`none_party`) dan 35 payroll lainnya, serta `petty_cash_lines` `KAS_KECIL` bernilai `cost_center=None, rab_komponen_kode=None` | Integritas pembulatan cicilan ganjil terjaga 100%, daftar AP bersih dari data Payroll eksisting, dan realisasi RAB/HPP proyek tidak terhitung ganda | **`PONDASI KUAT`** |

---

## BAGIAN 8 — BUKTI KESELAMATAN AKHIR

Perintah PowerShell & Git:
```powershell
(Get-FileHash -Path 'dbx\coffee - REMBRANDT.db' -Algorithm SHA256).Hash; git status -u --short audit_reports/blind_p2p_radius/; git diff --stat -- routes/purchase_api.py core/journal_service.py core/audit_links.py banking/repositories/statement_repo.py core/reconciliation_service.py routes/petty_cash_api.py frontend-v2/src/pages/PurchasePaymentsPage.jsx frontend-v2/src/api/purchase.js
```
Output mentah:
```text
1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
?? audit_reports/blind_p2p_radius/01_peta_radius_p2p.md
?? audit_reports/blind_p2p_radius/02A_hulu_master_vendor_po_dan_kodrat_wadah.md
?? audit_reports/blind_p2p_radius/02B_faktur_pembelian_instant_cash_dan_dp_vendor.md
?? audit_reports/blind_p2p_radius/03A_pelunasan_ap_kas_bank_dan_kas_kecil.md
 core/journal_service.py        | 192 ++++++++++++---
 core/reconciliation_service.py | 521 ++++++++++++++++++++++++++++++++++++++++-
 routes/petty_cash_api.py       | 436 ++++++++++++++++++++++------------
 routes/purchase_api.py         | 320 +++++++++++++++++++------
 4 files changed, 1210 insertions(+), 259 deletions(-)
```
*(Catatan verifikasi: `SHA256` sesudah observasi `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` 100% identik dengan Bagian 1 dan baseline; `audit_reports/blind_p2p_radius/` hanya berisi berkas `01`, `02A`, `02B`, dan `03A`; perubahan pada `git diff --stat` di atas adalah kondisi pra-sesi dari working tree dan 0 byte kode/konfigurasi/DB disentuh selama sesi audit ini.)*
