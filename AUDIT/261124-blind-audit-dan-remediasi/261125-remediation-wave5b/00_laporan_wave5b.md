# LAPORAN EKSEKUSI REMEDIASI WAVE 5B — AKURASI LAPORAN PROYEK, ARUS KAS & DP POSITION

## 1. INDEKS BERKAS LAPORAN & KLAIM YANG DIBUKTIKAN

| Berkas | Isi & Klaim yang Dibuktikan |
|---|---|
| `audit_reports/remediation_wave5b/00_laporan_wave5b.md` | Status Hard Stop (SHA-256 awal/akhir, `git status --short`, `git diff --stat`), verifikasi READ-ONLY kontrak UI & settings payroll, Bukti Uji Kesetaraan (`_sum_direct_cost_pillars` & `_calc_projects_unpaid_ap_expense`), Foto Sebelum vs Foto Sesudah mentah utuh, dan output mentah utuh pytest `tests/test_wave5b_project_reports_cashflow_dp.py`. |
| `audit_reports/remediation_wave5b/01_kode_akhir_wave5b_proyek.md` | Isi akhir verbatim bernomor baris untuk `routes/project_profitability_api.py` (L1–503) serta seluruh blok berubah pada `routes/project_cash_absorption_api.py` dan `routes/executive_project_cash_api.py`. |
| `audit_reports/remediation_wave5b/02_kode_akhir_wave5b_aruskas_dp.md` | Isi akhir verbatim bernomor baris untuk seluruh blok berubah pada `routes/arus_kas_api.py` dan fungsi `rep_dp_position` pada `routes/reports_api.py`. |

---

## 2. STATUS HARD STOP & GERBANG KESELAMATAN

| Pemeriksaan | Hasil | Status |
|---|---|---|
| SHA-256 awal `dbx\coffee - REMBRANDT.db` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | IDENTIK BASELINE |
| SHA-256 akhir `dbx\coffee - REMBRANDT.db` | `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8` | IDENTIK BASELINE |
| Kontrak `DpPositionReportPage.jsx` atas `anchor_2='RESOLVED'` | Tidak ada kewajiban UI mempertahankan `RESOLVED`; KPI menjumlahkan seluruh `data.documents` sehingga `RESOLVED` wajib di-exclude | LOLOS |
| Rekonsiliasi 0 sen & hasil pytest | 5 passed in 2.16s, `is_verified == True`, `selisih_verifikasi == 0.00` | LOLOS |

### Output Mentah `Get-FileHash` & `git status --short` Awal
```powershell
PS C:\Users\athia\Documents\00CEPLOK 1> Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256

Algorithm       Hash                                                                   Path
---------       ----                                                                   ----
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...


PS C:\Users\athia\Documents\00CEPLOK 1> git status --short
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
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M core/po_match_service.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/gaji_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/services/kasbon_service.py
 M routes/direct_sales_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/report_pdf_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/observasi_wave5/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? audit_reports/remediation_wave5a/
?? audit_reports/remediation_wave5c/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py
?? tests/test_wave5c_rab_validation_and_variance.py
```

### Output Mentah `Get-FileHash`, `git status --short`, & `git diff --stat` Akhir
```powershell
Command: Get-FileHash "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 ; git status --short ; git diff --stat

Algorithm       Hash                                                                   Path                            
---------       ----                                                                   ----                            
SHA256          1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8       C:\Users\athia\Documents\00CE...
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
 M core/commercial_tax_settlement_service.py
 M core/inventory_valuation.py
 M core/po_match_service.py
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/gaji_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/services/kasbon_service.py
 M routes/arus_kas_api.py
 M routes/direct_sales_api.py
 M routes/executive_project_cash_api.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/sales_api.py
?? audit_reports/blind_gl_reports_closing_radius/
?? audit_reports/blind_payroll_cash_bank_radius/05A_part2c_bukti_kode_lanjutan.md
?? audit_reports/observasi_wave4/
?? audit_reports/observasi_wave5/
?? audit_reports/remediation_wave4_sweep/
?? audit_reports/remediation_wave4a/
?? audit_reports/remediation_wave4b/
?? audit_reports/remediation_wave4c/
?? audit_reports/remediation_wave4d/
?? audit_reports/remediation_wave5a/
?? audit_reports/remediation_wave5c/
?? database.sqlite
?? migrations/runner.md
?? tests/test_wave2b_domain_void_and_overpayment_guards.py
?? tests/test_wave4a_inventory_lot_transfer_void_ghost.py
?? tests/test_wave4b_project_material_return.py
?? tests/test_wave4c_o2c_qty_and_wht_void_guard.py
?? tests/test_wave4d_pdf_and_ui_contracts.py
?? tests/test_wave5a_multibranch_payroll_kasbon_ap.py
?? tests/test_wave5b_project_reports_cashflow_dp.py
?? tests/test_wave5c_rab_validation_and_variance.py
 .../05A_part2a_bukti_db.md                         |  97 ++-
 .../05A_part2b_bukti_kode.md                       | 813 ++++++++++++++++++++-
 .../05A_payroll_kas_kecil_dan_kas_bank.md          | 172 +++--
 core/commercial_tax_settlement_service.py          |  85 ++-
 core/inventory_valuation.py                        |  85 +--
 core/po_match_service.py                           | 209 +++++-
 frontend-v2/src/pages/DirectSalesPage.jsx          |  32 +-
 frontend-v2/src/pages/InventoryStocktakePage.jsx   |  31 +-
 payroll/repositories/gaji_mingguan_repo.py         |  23 +-
 payroll/repositories/gaji_repo.py                  |  15 +-
 payroll/repositories/upah_repo.py                  |  25 +-
 payroll/services/kasbon_service.py                 |  52 +-
 routes/arus_kas_api.py                             | 178 ++++-
 routes/direct_sales_api.py                         |   9 +-
 routes/executive_project_cash_api.py               | 425 ++++++-----
 routes/inventory_api.py                            | 312 +++++---
 routes/inventory_return_api.py                     | 164 +++--
 routes/project_cash_absorption_api.py              | 235 ++++--
 routes/project_profitability_api.py                | 148 +++-
 routes/purchase_api.py                             |  72 +-
 routes/purchase_order_api.py                       |  25 +-
 routes/report_pdf_api.py                           |  50 +-
 routes/reports_api.py                              | 115 ++-
 routes/sales_api.py                                |  34 +-
 24 files changed, 2661 insertions(+), 745 deletions(-)
```

---

## 3. VERIFIKASI READ-ONLY SETTINGS PAYROLL & KONTRAK UI

### A. Kunci Settings Akun Beban Gaji/Tunjangan/BPJS Kantor
- `payroll/services/gaji_service.py` (`_journal_accounts`, L844–882; `_append_journal_lines`, L893–926):
  - `akun_gaji` (L846, debit bruto `gp+tj+tm+tt+lembur+tlain`)
  - `akun_beban_pph21` (L858, debit `pot_pph21_er`, kredit `pph21_refund_er`)
  - `akun_beban_bpjs_kes` (L861, debit `pot_bpjs_kes_er`)
  - `akun_beban_bpjs_tk_jht` (L864, debit `pot_bpjs_tk_jht_er`)
  - `akun_beban_bpjs_tk_jp` (L865, debit `pot_bpjs_tk_jp_er`)
  - `akun_beban_bpjs_tk_jkk` (L866, debit `pot_bpjs_tk_jkk_er`)
  - `akun_beban_bpjs_tk_jkm` (L867, debit `pot_bpjs_tk_jkm_er`)
- `payroll/services/gaji_mingguan_service.py` (`_journal_accounts`, L102–108; `_append_journal_lines`, L114–118):
  - `akun_gaji` (L104, debit bruto `t_insentif_sen + bbm_parkir_sen + t_lembur_sen`)

### B. Kontrak UI `DpPositionReportPage.jsx`, `ExecutiveProjectCashPage.jsx`, `ProjectCashAbsorptionPage.jsx`
- `frontend-v2/src/pages/DpPositionReportPage.jsx`:
  - L124–126: `totalNominal`, `totalAllocated`, `totalSisa` menjumlahkan seluruh item `data.documents`.
  - L130–148 & L400–447: `docFilter` hanya memeriksa `ALL`, `ACTIVE` (`Number(doc.sisa || 0) > 0`), `LOW` (`doc.flag === 'LOW_REMAINING'`), dan `FULLY_APPLIED` (`doc.flag === 'FULLY_APPLIED'`).
  - L86–106 & L535–538: `renderDocBadge(doc.flag)` memeriksa `FULLY_APPLIED` dan `LOW_REMAINING`; kolom `Status` merender `{doc.anchor_2 || 'OPEN'}`. Tidak ada aturan UI yang mewajibkan baris `anchor_2='RESOLVED'` tampil.
- `frontend-v2/src/pages/ExecutiveProjectCashPage.jsx` & `ProjectCashAbsorptionPage.jsx`:
  - Seluruh key eksisting dipertahankan 100%; penambahan `unpaid_ap_expense`, `unallocated_cogs`, `prior_unallocated_cogs`, dan `total_gl_expense_reconciled` bersifat backward-compatible.

---

## 4. BUKTI UJI KESETARAAN HELPER BERSAMA

### A. `_sum_direct_cost_pillars(raw_rows, upah_accounts)` (`project_cash_absorption_api.py` L13–46, diimpor `executive_project_cash_api.py` L26)
- **Alasan Berubah:** Sebelumnya `project_cash_absorption_api.py` L1067–1092 memakai loop duplikat dengan `if net_debit <= 0: continue` (membuang retur biaya) dan hardcode `cat_k in ("HPP.T", ...)` / `("5", "HPP", "HPP.O")`, sementara `executive_project_cash_api.py` L30–64 memakai `if net_d == 0: continue` tetapi masih memiliki hardcode `cat_k`. Menyatukan ke `_sum_direct_cost_pillars` di `project_cash_absorption_api.py` menghilangkan duplikasi dan hardcode kategori.
- **Efek Akuntansi:** Retur biaya (`net_d < 0`) sekarang mengurangi total beban pilar terkait secara presisi di kedua laporan (tidak di-clamp ke 0), serta klasifikasi hanya bergantung pada `anchor_2`, `upah_accounts` dari settings, dan `anchor_1`.
- **Kontrak Pemanggil:** Kedua pemanggil (`rep_project_cash_absorption` L1229–1231 dan `rep_executive_project_cash` L454–463) mengirimkan format dict baris identik (`d`, `k`, `coa_kode`, `anchor_1`, `anchor_2`) dan himpunan `upah_accounts`, serta menerima tuple 5 integer sen `(bahan_sen, upah_sen, subkon_sen, ops_sen, total_sen)`.
- **Sinkronisasi Perubahan:** Definisi lokal di `executive_project_cash_api.py` dihapus dan diganti impor tunggal dari `routes.project_cash_absorption_api`.

### B. `_fetch_unpaid_purchase_invoices` & `_calc_projects_unpaid_ap_expense` (`project_cash_absorption_api.py` L847–925 & L1013–1122, diimpor `executive_project_cash_api.py` L25)
- **Alasan Berubah:** Kedua laporan (`rep_project_cash_absorption` dan `rep_executive_project_cash`) sama-sama mengurangi `total_incurred` dengan hutang AP belum lunas untuk menghitung `kas_keluar_riil`. Sebelumnya keduanya memakai `_calc_projects_unpaid_ap` yang mencakup PPN Masukan PKP (akun BS/PPN_IN) dan baris non-PL, sehingga `kas_keluar_riil` melenceng sebesar PPN Masukan yang belum dibayar (`F-03B-03`).
- **Efek Akuntansi:** `_calc_projects_unpaid_ap` dipertahankan untuk kolom `unpaid_ap` (kewajiban bruto ke vendor), sementara `_calc_projects_unpaid_ap_expense` menghitung porsi unpaid hanya untuk baris `cat.report_type = 'PL'` + `PB1` + (`PPN` bila `not is_pkp_effective_for_date`), dengan pro-rata eksak integer sen saat `rem < inv_total` dan tanpa drift saat `rem >= inv_total`. Kedua helper berbagi `_fetch_unpaid_purchase_invoices` agar cut-off faktur & pembayaran 100% identik.
- **Kontrak Pemanggil:** `rep_project_cash_absorption` memanggil `_calc_projects_unpaid_ap_expense(c, branch_id)` (mode kumulatif, `end_date=None`); `rep_executive_project_cash` memanggil `_calc_projects_unpaid_ap_expense(c, branch_id, end_date=end_date if (is_monthly and end_date) else None)` (selaras dengan parameter `_calc_projects_unpaid_ap`). Keduanya menerima `Dict[str, int]` dalam satuan sen per `cost_center`.
- **Sinkronisasi Perubahan:** Kedua endpoint memakai formula konsisten `kas_keluar_riil_sen = total_incurred_sen - unpaid_ap_expense_sen` (tanpa `max(0, ...)`) dan mengekspos field backward-compatible `unpaid_ap_expense`.

---

## 5. FOTO SEBELUM VS FOTO SESUDAH (IN-MEMORY ZERO-SEED)

### A. Foto Sebelum (Output Mentah Utuh)
```text
Created At: 2026-11-25T18:01:25+07:00
Completed At: 2026-11-25T18:01:32+07:00
Command exited with code 0.

Command output:
{
  "label": "FOTO_SEBELUM",
  "profitability_PRJB_cross_branch": "200_LEAKED",
  "profitability_PRJ1": {
    "total_pendapatan_sen": 0,
    "total_hpp_sen": 1130010,
    "total_operasional_sen": -5000,
    "lainnya_total_sen": 550000,
    "pi_01": [
      {
        "kode": "PI-01",
        "tanggal": "2026-05-10",
        "total_proyek": 100000,
        "total_dokumen": "1210",
        "status": "LUNAS",
        "vendor_nama": "Vendor Satu",
        "keterangan": "",
        "total": "1000"
      }
    ],
    "pdf_rows": [
      {
        "no": 1,
        "kode": "REV_P",
        "nama": "Pendapatan Konstruksi",
        "kategori": "PENDAPATAN",
        "nominal": 0
      },
      {
        "no": 2,
        "kode": "HPP_MAT",
        "nama": "Beban Bahan Proyek",
        "kategori": "HPP MATERIAL & SUBKON",
        "nominal": -1120010
      },
      {
        "no": 3,
        "kode": "HPP_WKS",
        "nama": "Utilitas Workshop COGS",
        "kategori": "HPP MATERIAL & SUBKON",
        "nominal": -10000
      },
      {
        "no": 4,
        "kode": "OPS_LAP",
        "nama": "Operasional Lapangan",
        "kategori": "BIAYA OPERASIONAL",
        "nominal": -5000
      }
    ],
    "pdf_totals": [
      {
        "label": "Total Nilai Kontrak",
        "value": 100000000,
        "kind": "money"
      },
      {
        "label": "Total Pendapatan Diakui",
        "value": 0,
        "kind": "money"
      },
      {
        "label": "Total HPP Material & Subkon",
        "value": 1130010,
        "kind": "money"
      },
      {
        "label": "Total Upah Tenaga Kerja",
        "value": 0,
        "kind": "money"
      },
      {
        "label": "LABA KOTOR PROYEK",
        "value": -1130010,
        "kind": "money"
      },
      {
        "label": "Total Biaya Operasional",
        "value": -5000,
        "kind": "money"
      },
      {
        "label": "LABA BERSIH PROYEK (NET PROFIT)",
        "value": -1125010,
        "kind": "money"
      }
    ]
  },
  "cash_absorption": [
    {
      "cost_center": "PRJ-1",
      "nama": "Proyek Satu",
      "dp_applied": 300.0,
      "dp_open": 233.33,
      "dp_forfeited": 0.0,
      "termin_in": 0.0,
      "gl_revenue_accrued": 5000.0,
      "kas_masuk": 533.33,
      "incurred_bahan": 1210.1,
      "incurred_upah": 0.0,
      "incurred_subkon": 0.0,
      "incurred_ops": 100.0,
      "total_incurred": 1310.1,
      "unpaid_ap": 0.0,
      "kas_keluar_riil": 1310.1,
      "sisa_kas_bebas": -776.77,
      "sisa_kas_murni": -776.77,
      "penyerapan_incurred": 2.45645285283033,
      "penyerapan_murni": 2.45645285283033,
      "is_deficit": true,
      "talangan_internal": 776.77
    },
    {
      "cost_center": "PRJ-2",
      "nama": "Proyek Dua",
      "dp_applied": 0.0,
      "dp_open": 233.33,
      "dp_forfeited": 0.0,
      "termin_in": 0.0,
      "gl_revenue_accrued": 0.0,
      "kas_masuk": 233.33,
      "incurred_bahan": 1000.0,
      "incurred_upah": 200.0,
      "incurred_subkon": 0.0,
      "incurred_ops": 0.0,
      "total_incurred": 1200.0,
      "unpaid_ap": 1110.0,
      "kas_keluar_riil": 90.0,
      "sisa_kas_bebas": -966.67,
      "sisa_kas_murni": 143.33,
      "penyerapan_incurred": 5.142930613294475,
      "penyerapan_murni": 0.38571979599708567,
      "is_deficit": true,
      "talangan_internal": 966.67
    },
    {
      "cost_center": "PRJ-3",
      "nama": "Proyek Tiga",
      "dp_applied": 0.0,
      "dp_open": 233.34,
      "dp_forfeited": 0.0,
      "termin_in": 0.0,
      "gl_revenue_accrued": 0.0,
      "kas_masuk": 233.34,
      "incurred_bahan": 0.2,
      "incurred_upah": 0.0,
      "incurred_subkon": 0.0,
      "incurred_ops": 0.0,
      "total_incurred": 0.2,
      "unpaid_ap": 0.0,
      "kas_keluar_riil": 0.2,
      "sisa_kas_bebas": 233.14,
      "sisa_kas_murni": 233.14,
      "penyerapan_incurred": 0.0008571183680466273,
      "penyerapan_murni": 0.0008571183680466273,
      "is_deficit": false,
      "talangan_internal": 0
    }
  ],
  "executive_project_cash": {
    "summary": {
      "mode": "monthly",
      "period_label": "Bulan 07/2026",
      "start_date": "2026-07-01",
      "end_date": "2026-07-31",
      "total_projects": 3,
      "deficit_projects_count": 2,
      "pool_overhead_gaji": 150.0,
      "pool_overhead_ops": 300.0,
      "total_pool_overhead": 450.0,
      "portfolio_total_direct": 1200.3,
      "grand_prior_kas_masuk": 0.0,
      "grand_prior_bahan": 1210.0,
      "grand_prior_upah": 0.0,
      "grand_prior_subkon": 0.0,
      "grand_prior_ops": 50.0,
      "grand_prior_total_direct": 1260.0,
      "grand_prior_overhead": 0.0,
      "grand_prior_total_biaya": 1260.0,
      "grand_saldo_bawaan": -1260.0,
      "grand_kas_masuk_baru": 1000.0,
      "grand_total_kas_tersedia": -259.99999999999994,
      "grand_total_direct": 1200.3,
      "grand_margin_tier2": -1460.3,
      "grand_overhead_gaji": 149.99,
      "grand_overhead_ops": 300.0,
      "grand_overhead_allocated": 449.99,
      "grand_saldo_nett": -1910.29,
      "grand_unpaid_ap": 2320.0,
      "grand_sisa_kas_bebas": -1910.29,
      "grand_sisa_kas_murni": 409.71
    },
    "clients": [
      {
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "subtotal_nilai_kontrak": 3000000.0,
        "subtotal_prior_kas_masuk": 0.0,
        "subtotal_prior_total_biaya": 1260.0,
        "subtotal_saldo_bawaan": -1260.0,
        "subtotal_kas_masuk_baru": 1000.0000000000001,
        "subtotal_total_kas_tersedia": -259.9999999999999,
        "subtotal_total_direct": 1200.3,
        "subtotal_margin_tier2": -1460.3000000000002,
        "subtotal_total_overhead": 449.98999999999995,
        "subtotal_saldo_nett": -1910.2899999999997,
        "subtotal_unpaid_ap": 2320.0,
        "subtotal_sisa_kas_bebas": -1910.2899999999997,
        "has_deficit": true
      }
    ],
    "projects": [
      {
        "cost_center": "PRJ-1",
        "nama": "Proyek Satu",
        "status": "Aktif",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nilai_kontrak": 1000000.0,
        "saldo_bawaan": -1260.0,
        "prior_kas_masuk": 0.0,
        "prior_bahan": 1210.0,
        "prior_upah": 0.0,
        "prior_subkon": 0.0,
        "prior_ops": 50.0,
        "prior_total_direct": 1260.0,
        "prior_overhead": 0.0,
        "prior_total_biaya": 1260.0,
        "kas_masuk_baru": 533.33,
        "dp_open": 233.33,
        "dp_applied": 300.0,
        "dp_forfeited": 0.0,
        "termin_in": 0.0,
        "total_kas_tersedia": -726.67,
        "bahan": 0.1,
        "upah": 0.0,
        "subkon": 0.0,
        "ops_lapangan": 0.0,
        "total_direct": 0.1,
        "margin_tier2": -726.77,
        "ovh_gaji": 0.01,
        "ovh_ops": 0.02,
        "total_overhead": 0.03,
        "saldo_nett": -726.8,
        "unpaid_ap": 1210.0,
        "kas_keluar_riil": 50.1,
        "sisa_kas_bebas": -726.8,
        "sisa_kas_murni": 483.2,
        "is_deficit": true,
        "talangan_internal": 726.8
      },
      {
        "cost_center": "PRJ-2",
        "nama": "Proyek Dua",
        "status": "Aktif",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nilai_kontrak": 1000000.0,
        "saldo_bawaan": 0.0,
        "prior_kas_masuk": 0.0,
        "prior_bahan": 0.0,
        "prior_upah": 0.0,
        "prior_subkon": 0.0,
        "prior_ops": 0.0,
        "prior_total_direct": 0.0,
        "prior_overhead": 0.0,
        "prior_total_biaya": 0.0,
        "kas_masuk_baru": 233.33,
        "dp_open": 233.33,
        "dp_applied": 0.0,
        "dp_forfeited": 0.0,
        "termin_in": 0.0,
        "total_kas_tersedia": 233.33,
        "bahan": 1000.0,
        "upah": 200.0,
        "subkon": 0.0,
        "ops_lapangan": 0.0,
        "total_direct": 1200.0,
        "margin_tier2": -966.67,
        "ovh_gaji": 149.96,
        "ovh_ops": 299.93,
        "total_overhead": 449.89,
        "saldo_nett": -1416.56,
        "unpaid_ap": 1110.0,
        "kas_keluar_riil": 90.0,
        "sisa_kas_bebas": -1416.56,
        "sisa_kas_murni": -306.56,
        "is_deficit": true,
        "talangan_internal": 1416.56
      },
      {
        "cost_center": "PRJ-3",
        "nama": "Proyek Tiga",
        "status": "Aktif",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nilai_kontrak": 1000000.0,
        "saldo_bawaan": 0.0,
        "prior_kas_masuk": 0.0,
        "prior_bahan": 0.0,
        "prior_upah": 0.0,
        "prior_subkon": 0.0,
        "prior_ops": 0.0,
        "prior_total_direct": 0.0,
        "prior_overhead": 0.0,
        "prior_total_biaya": 0.0,
        "kas_masuk_baru": 233.34,
        "dp_open": 233.34,
        "dp_applied": 0.0,
        "dp_forfeited": 0.0,
        "termin_in": 0.0,
        "total_kas_tersedia": 233.34,
        "bahan": 0.2,
        "upah": 0.0,
        "subkon": 0.0,
        "ops_lapangan": 0.0,
        "total_direct": 0.2,
        "margin_tier2": 233.14,
        "ovh_gaji": 0.02,
        "ovh_ops": 0.05,
        "total_overhead": 0.07,
        "saldo_nett": 233.07,
        "unpaid_ap": 0.0,
        "kas_keluar_riil": 0.2,
        "sisa_kas_bebas": 233.07,
        "sisa_kas_murni": 233.07,
        "is_deficit": false,
        "talangan_internal": 0.0
      }
    ]
  },
  "arus_kas_2026_08": {
    "akun_kas": [
      {
        "coa_kode": "BANK_A",
        "coa_nama": "Bank Alpha",
        "tipe": "bank",
        "keterangan": "Bank Alpha - 111"
      },
      {
        "coa_kode": "BANK_B",
        "coa_nama": "Bank Beta",
        "tipe": "bank",
        "keterangan": "Bank Beta - 222"
      },
      {
        "coa_kode": "KAS_A",
        "coa_nama": "Kas Tunai Alpha",
        "tipe": "kas",
        "keterangan": "Kas Tunai Alpha"
      }
    ],
    "operasional": {
      "lines": [
        {
          "label": "Penerimaan Kas",
          "source_type": "kas_masuk",
          "jumlah": "5000"
        },
        {
          "label": "Pengeluaran Kas",
          "source_type": "kas_keluar",
          "jumlah": "-1750"
        },
        {
          "label": "Lain-Lain (manual)",
          "source_type": "manual",
          "jumlah": "-2000"
        }
      ],
      "total": "1250.00"
    },
    "investasi": {
      "lines": [],
      "total": "0.00"
    },
    "pendanaan": {
      "lines": [],
      "total": "0.00"
    },
    "is_verified": true,
    "selisih_verifikasi": "0.00"
  },
  "dp_position": {
    "documents": [
      {
        "kode": "DP-WAIT",
        "tanggal": "2026-07-02",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nominal_total": "700",
        "allocated": "0",
        "sisa": "700",
        "anchor_2": "WAITING_PAYMENT",
        "age_days": 146,
        "flag": ""
      },
      {
        "kode": "DP-RESOLVED",
        "tanggal": "2026-07-02",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nominal_total": "600",
        "allocated": "0",
        "sisa": "600",
        "anchor_2": "RESOLVED",
        "age_days": 146,
        "flag": ""
      },
      {
        "kode": "DP-DRAFT",
        "tanggal": "2026-07-02",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nominal_total": "800",
        "allocated": "0",
        "sisa": "800",
        "anchor_2": "OPEN",
        "age_days": 146,
        "flag": ""
      },
      {
        "kode": "DP-OPEN",
        "tanggal": "2026-07-01",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nominal_total": "1000",
        "allocated": "650",
        "sisa": "350",
        "anchor_2": "OPEN",
        "age_days": 147,
        "flag": ""
      }
    ],
    "customers": [
      {
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "total": "3100",
        "allocated": "650",
        "sisa": "2450"
      }
    ],
    "projects": [
      {
        "cost_center": "PRJ-1",
        "nama": "Proyek Satu",
        "nilai_kontrak": "1000000",
        "dp_applied": "650",
        "invoiced_value": "2000",
        "dp_ratio": 0.0006,
        "invoiced_ratio": 0.002,
        "flag": ""
      }
    ]
  }
}
```

### B. Foto Sesudah & Output Mentah Utuh Pytest
```text
Created At: 2026-11-25T18:06:57+07:00
Completed At: 2026-11-25T18:07:08+07:00
Command exited with code 0.

Command output:
{
  "label": "FOTO_SESUDAH",
  "profitability_PRJB_cross_branch": "404: Proyek 'PRJ-B' tidak ditemukan",
  "profitability_PRJ1": {
    "total_pendapatan_sen": 500000,
    "total_hpp_sen": 131010,
    "total_operasional_sen": -5000,
    "lainnya_total_sen": 0,
    "pi_01": [
      {
        "kode": "PI-01",
        "tanggal": "2026-05-10",
        "total_dokumen": "1210",
        "status": "LUNAS",
        "vendor_nama": "Vendor Satu",
        "keterangan": "",
        "total_proyek": 121000,
        "total": "1210"
      }
    ],
    "pdf_rows": [
      {
        "no": 1,
        "kode": "REV_P",
        "nama": "Pendapatan Konstruksi",
        "kategori": "PENDAPATAN",
        "nominal": 500000
      },
      {
        "no": 2,
        "kode": "HPP_MAT",
        "nama": "Beban Bahan Proyek",
        "kategori": "HPP MATERIAL & SUBKON",
        "nominal": -121010
      },
      {
        "no": 3,
        "kode": "HPP_WKS",
        "nama": "Utilitas Workshop COGS",
        "kategori": "HPP MATERIAL & SUBKON",
        "nominal": -10000
      },
      {
        "no": 4,
        "kode": "OPS_LAP",
        "nama": "Operasional Lapangan",
        "kategori": "BIAYA OPERASIONAL",
        "nominal": 5000
      }
    ],
    "pdf_totals": [
      {
        "label": "Total Nilai Kontrak",
        "value": 100000000,
        "kind": "money"
      },
      {
        "label": "Total Pendapatan Diakui",
        "value": 500000,
        "kind": "money"
      },
      {
        "label": "Total HPP Material & Subkon",
        "value": 131010,
        "kind": "money"
      },
      {
        "label": "Total Upah Tenaga Kerja",
        "value": 0,
        "kind": "money"
      },
      {
        "label": "LABA KOTOR PROYEK",
        "value": 368990,
        "kind": "money"
      },
      {
        "label": "Total Biaya Operasional",
        "value": -5000,
        "kind": "money"
      },
      {
        "label": "LABA BERSIH PROYEK (NET PROFIT)",
        "value": 373990,
        "kind": "money"
      }
    ]
  },
  "cash_absorption": [
    {
      "cost_center": "PRJ-1",
      "nama": "Proyek Satu",
      "dp_applied": 300.0,
      "dp_open": 233.33,
      "dp_forfeited": 0.0,
      "termin_in": 0.0,
      "gl_revenue_accrued": 5000.0,
      "kas_masuk": 533.33,
      "incurred_bahan": 1210.1,
      "incurred_upah": 0.0,
      "incurred_subkon": 0.0,
      "incurred_ops": 50.0,
      "total_incurred": 1260.1,
      "unpaid_ap": 0.0,
      "unpaid_ap_expense": 0.0,
      "kas_keluar_riil": 1260.1,
      "sisa_kas_bebas": -726.77,
      "sisa_kas_murni": -726.77,
      "penyerapan_incurred": 2.362702266889168,
      "penyerapan_murni": 2.362702266889168,
      "is_deficit": true,
      "talangan_internal": 726.77
    },
    {
      "cost_center": "PRJ-2",
      "nama": "Proyek Dua",
      "dp_applied": 0.0,
      "dp_open": 233.33,
      "dp_forfeited": 0.0,
      "termin_in": 0.0,
      "gl_revenue_accrued": 0.0,
      "kas_masuk": 233.33,
      "incurred_bahan": 1000.0,
      "incurred_upah": 200.0,
      "incurred_subkon": 0.0,
      "incurred_ops": 0.0,
      "total_incurred": 1200.0,
      "unpaid_ap": 1110.0,
      "unpaid_ap_expense": 1000.0,
      "kas_keluar_riil": 200.0,
      "sisa_kas_bebas": -966.67,
      "sisa_kas_murni": 33.33,
      "penyerapan_incurred": 5.142930613294475,
      "penyerapan_murni": 0.857155102215746,
      "is_deficit": true,
      "talangan_internal": 966.67
    },
    {
      "cost_center": "PRJ-3",
      "nama": "Proyek Tiga",
      "dp_applied": 0.0,
      "dp_open": 233.34,
      "dp_forfeited": 0.0,
      "termin_in": 0.0,
      "gl_revenue_accrued": 0.0,
      "kas_masuk": 233.34,
      "incurred_bahan": 0.2,
      "incurred_upah": 0.0,
      "incurred_subkon": 0.0,
      "incurred_ops": 0.0,
      "total_incurred": 0.2,
      "unpaid_ap": 0.0,
      "unpaid_ap_expense": 0.0,
      "kas_keluar_riil": 0.2,
      "sisa_kas_bebas": 233.14,
      "sisa_kas_murni": 233.14,
      "penyerapan_incurred": 0.0008571183680466273,
      "penyerapan_murni": 0.0008571183680466273,
      "is_deficit": false,
      "talangan_internal": 0
    }
  ],
  "executive_project_cash": {
    "summary": {
      "mode": "monthly",
      "period_label": "Bulan 07/2026",
      "start_date": "2026-07-01",
      "end_date": "2026-07-31",
      "total_projects": 3,
      "deficit_projects_count": 2,
      "pool_overhead_gaji": 300.0,
      "pool_overhead_ops": 200.01,
      "total_pool_overhead": 500.01,
      "unallocated_cogs": 500.0,
      "prior_unallocated_cogs": 0.0,
      "total_gl_expense_reconciled": 2200.31,
      "portfolio_total_direct": 1200.3,
      "grand_prior_kas_masuk": 0.0,
      "grand_prior_bahan": 1210.0,
      "grand_prior_upah": 0.0,
      "grand_prior_subkon": 0.0,
      "grand_prior_ops": 50.0,
      "grand_prior_total_direct": 1260.0,
      "grand_prior_overhead": 0.0,
      "grand_prior_total_biaya": 1260.0,
      "grand_saldo_bawaan": -1260.0,
      "grand_kas_masuk_baru": 1000.0,
      "grand_total_kas_tersedia": -260.0,
      "grand_total_direct": 1200.3,
      "grand_margin_tier2": -1460.3,
      "grand_overhead_gaji": 300.0,
      "grand_overhead_ops": 200.01,
      "grand_overhead_allocated": 500.01,
      "grand_saldo_nett": -1960.31,
      "grand_unpaid_ap": 2320.0,
      "grand_sisa_kas_bebas": -1960.31,
      "grand_sisa_kas_murni": 249.69
    },
    "clients": [
      {
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "subtotal_nilai_kontrak": 3000000.0,
        "subtotal_prior_kas_masuk": 0.0,
        "subtotal_prior_total_biaya": 1260.0,
        "subtotal_saldo_bawaan": -1260.0,
        "subtotal_kas_masuk_baru": 1000.0,
        "subtotal_total_kas_tersedia": -260.0,
        "subtotal_total_direct": 1200.3,
        "subtotal_margin_tier2": -1460.3,
        "subtotal_total_overhead": 500.01,
        "subtotal_saldo_nett": -1960.31,
        "subtotal_unpaid_ap": 2320.0,
        "subtotal_sisa_kas_bebas": -1960.31,
        "has_deficit": true
      }
    ],
    "projects": [
      {
        "cost_center": "PRJ-1",
        "nama": "Proyek Satu",
        "status": "Aktif",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nilai_kontrak": 1000000.0,
        "saldo_bawaan": -1260.0,
        "prior_kas_masuk": 0.0,
        "prior_bahan": 1210.0,
        "prior_upah": 0.0,
        "prior_subkon": 0.0,
        "prior_ops": 50.0,
        "prior_total_direct": 1260.0,
        "prior_overhead": 0.0,
        "prior_total_biaya": 1260.0,
        "kas_masuk_baru": 533.33,
        "dp_open": 233.33,
        "dp_applied": 300.0,
        "dp_forfeited": 0.0,
        "termin_in": 0.0,
        "total_kas_tersedia": -726.67,
        "bahan": 0.1,
        "upah": 0.0,
        "subkon": 0.0,
        "ops_lapangan": 0.0,
        "total_direct": 0.1,
        "margin_tier2": -726.77,
        "ovh_gaji": 0.02,
        "ovh_ops": 0.01,
        "total_overhead": 0.03,
        "saldo_nett": -726.8,
        "unpaid_ap": 1210.0,
        "unpaid_ap_expense": 1210.0,
        "kas_keluar_riil": 50.1,
        "sisa_kas_bebas": -726.8,
        "sisa_kas_murni": 483.2,
        "is_deficit": true,
        "talangan_internal": 726.8
      },
      {
        "cost_center": "PRJ-2",
        "nama": "Proyek Dua",
        "status": "Aktif",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nilai_kontrak": 1000000.0,
        "saldo_bawaan": 0.0,
        "prior_kas_masuk": 0.0,
        "prior_bahan": 0.0,
        "prior_upah": 0.0,
        "prior_subkon": 0.0,
        "prior_ops": 0.0,
        "prior_total_direct": 0.0,
        "prior_overhead": 0.0,
        "prior_total_biaya": 0.0,
        "kas_masuk_baru": 233.33,
        "dp_open": 233.33,
        "dp_applied": 0.0,
        "dp_forfeited": 0.0,
        "termin_in": 0.0,
        "total_kas_tersedia": 233.33,
        "bahan": 1000.0,
        "upah": 200.0,
        "subkon": 0.0,
        "ops_lapangan": 0.0,
        "total_direct": 1200.0,
        "margin_tier2": -966.67,
        "ovh_gaji": 299.92,
        "ovh_ops": 199.96,
        "total_overhead": 499.88,
        "saldo_nett": -1466.55,
        "unpaid_ap": 1110.0,
        "unpaid_ap_expense": 1000.0,
        "kas_keluar_riil": 200.0,
        "sisa_kas_bebas": -1466.55,
        "sisa_kas_murni": -466.55,
        "is_deficit": true,
        "talangan_internal": 1466.55
      },
      {
        "cost_center": "PRJ-3",
        "nama": "Proyek Tiga",
        "status": "Aktif",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nilai_kontrak": 1000000.0,
        "saldo_bawaan": 0.0,
        "prior_kas_masuk": 0.0,
        "prior_bahan": 0.0,
        "prior_upah": 0.0,
        "prior_subkon": 0.0,
        "prior_ops": 0.0,
        "prior_total_direct": 0.0,
        "prior_overhead": 0.0,
        "prior_total_biaya": 0.0,
        "kas_masuk_baru": 233.34,
        "dp_open": 233.34,
        "dp_applied": 0.0,
        "dp_forfeited": 0.0,
        "termin_in": 0.0,
        "total_kas_tersedia": 233.34,
        "bahan": 0.2,
        "upah": 0.0,
        "subkon": 0.0,
        "ops_lapangan": 0.0,
        "total_direct": 0.2,
        "margin_tier2": 233.14,
        "ovh_gaji": 0.06,
        "ovh_ops": 0.04,
        "total_overhead": 0.1,
        "saldo_nett": 233.04,
        "unpaid_ap": 0.0,
        "unpaid_ap_expense": 0.0,
        "kas_keluar_riil": 0.2,
        "sisa_kas_bebas": 233.04,
        "sisa_kas_murni": 233.04,
        "is_deficit": false,
        "talangan_internal": 0.0
      }
    ]
  },
  "arus_kas_2026_08": {
    "akun_kas": [
      {
        "coa_kode": "BANK_A",
        "coa_nama": "Bank Alpha",
        "tipe": "bank",
        "keterangan": "Bank Alpha - 111"
      },
      {
        "coa_kode": "KAS_A",
        "coa_nama": "Kas Tunai Alpha",
        "tipe": "kas",
        "keterangan": "Kas Tunai Alpha"
      }
    ],
    "operasional": {
      "lines": [
        {
          "label": "Pengeluaran Kas",
          "source_type": "kas_keluar",
          "jumlah": "-250"
        }
      ],
      "total": "-250.00"
    },
    "investasi": {
      "lines": [
        {
          "label": "Pembelian / Pelepasan Aset Tetap",
          "source_type": "manual",
          "jumlah": "-2000"
        }
      ],
      "total": "-2000.00"
    },
    "pendanaan": {
      "lines": [
        {
          "label": "Setoran / Penarikan Modal",
          "source_type": "kas_masuk",
          "jumlah": "5000"
        },
        {
          "label": "Penarikan Prive Pemilik",
          "source_type": "kas_keluar",
          "jumlah": "-500"
        },
        {
          "label": "Penerimaan / Pembayaran Pinjaman",
          "source_type": "kas_keluar",
          "jumlah": "-1000"
        }
      ],
      "total": "3500.00"
    },
    "is_verified": true,
    "selisih_verifikasi": "0.00"
  },
  "dp_position": {
    "documents": [
      {
        "kode": "DP-OPEN",
        "tanggal": "2026-07-01",
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "nominal_total": "1000",
        "allocated": "300",
        "sisa": "700",
        "anchor_2": "OPEN",
        "age_days": 147,
        "flag": ""
      }
    ],
    "customers": [
      {
        "customer_kode": "CUST-1",
        "customer_nama": "Klien Satu",
        "total": "1000",
        "allocated": "300",
        "sisa": "700"
      }
    ],
    "projects": [
      {
        "cost_center": "PRJ-1",
        "nama": "Proyek Satu",
        "nilai_kontrak": "1000000",
        "dp_applied": "300",
        "invoiced_value": "1500",
        "dp_ratio": 0.0003,
        "invoiced_ratio": 0.0015,
        "flag": ""
      }
    ]
  }
}
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-8.3.2, pluggy-1.6.0 -- C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\athia\Documents\00CEPLOK 1
configfile: pytest.ini
plugins: anyio-4.12.1
collecting ... collected 5 items

tests/test_wave5b_project_reports_cashflow_dp.py::test_project_profitability_isolation_closing_bs_taxonomy_pi_tax_and_pdf PASSED [ 20%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_executive_project_cash_overhead_unallocated_cogs_contra_rounding_and_float_drift PASSED [ 40%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_cash_absorption_and_executive_pkp_unpaid_ap_expense_partial_and_unpaid PASSED [ 60%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_arus_kas_branch_isolation_and_psak2_counter_account_classification PASSED [ 80%]
tests/test_wave5b_project_reports_cashflow_dp.py::test_dp_position_hardening_draft_waiting_resolved_cross_branch_and_void_dp_apply PASSED [100%]

============================== warnings summary ===============================
..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\fastapi\routing.py:233: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    is_coroutine = asyncio.iscoroutinefunction(dependant.call)

..\..\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: 537 warnings
  C:\Users\athia\AppData\Local\Programs\Python\Python314\Lib\site-packages\starlette\_utils.py:40: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    return asyncio.iscoroutinefunction(obj) or (callable(obj) and asyncio.iscoroutinefunction(obj.__call__))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
====================== 5 passed, 1074 warnings in 2.16s =======================
```
