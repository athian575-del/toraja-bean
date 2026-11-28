# HASIL EKSEKUSI PEMBERSIHAN FINAL DB PRODUCTION (KEPUTUSAN K-20 — SISA 3 ITEM)
- **SHA256 Baseline & Backup (`coffee - REMBRANDT_BACKUP_PRE_CLEAN_K20_20261120.db`):** `882B71683BAC5DF99C00F5AF5155F0F0DE68B2FAE49FB4209097511C7BFB7107`
- **SHA256 DB Production Baru (`coffee - REMBRANDT.db`):** `1B405A11FCC6D56DB1473E94070F47D8C779D3008D10A418A350BEE1B90D31B2`
- **Status Backup vs Baseline:** `IDENTIK 100%`

## 1. RINGKASAN EKSEKUSI ATOMIK 3 ITEM
1. **Target 1 (`F-52`):** `DFT-KWT-2610-001` (header `sales_invoices` + 1 baris `sales_invoice_lines`) dihapus fisik & dicatat ke `audit_log` (`action='DELETE'`, `user='ADMIN01'`).
2. **Target 2 (`F-59` & `F-73(b)`):** `tax_rates` `kode='PB1-10'` dinonaktifkan (`is_active=0`, `updated_by='ADMIN01'`) & dicatat ke `audit_log` (`action='UPDATE'`, `user='ADMIN01'`).
3. **Target 3 (`F-62` / `F-59`):** `settings` key `pajak_resto_aktif` dihapus melalui `core.settings_hygiene.apply_settings_hygiene(c, actor='ADMIN01', sync_mirrors=False)` & dicatat ke `audit_log` (`action='DELETE'`, `user='ADMIN01'`).

## 2. VERIFIKASI PASCA-EKSEKUSI (READ-ONLY URI + `PRAGMA query_only = ON`)

### 2.1. `PRAGMA integrity_check;` & `PRAGMA foreign_key_check;`
```text
PRAGMA integrity_check   : ['ok']
PRAGMA foreign_key_check : []
```

### 2.2. Konfirmasi 5 Item Bersih Menyeluruh
```text
1. coa kode='4410014' count                              : 0
2a. sales_invoices kode='DFT-KWT-2610-001' count         : 0
2b. sales_invoice_lines header='DFT-KWT-2610-001' count  : 0
2c. sales_invoices anchor_1='KWITANSI_TERMIN' aktif cnt  : 0
3. tax_rates kode='PB1-10'                               : {"id": 22, "kode": "PB1-10", "is_active": 0, "coa_kode": null, "updated_at": "2026-11-20 10:10:42", "updated_by": "ADMIN01"}
4. audit_settings_hygiene items / summary                : items=[], summary={}
5. personnel_tax_profiles COALESCE(branch_id, 0)=0 count : 0
```

### 2.3. Verifikasi 0 Pergeseran Sen: `gl_engine.reports.trial_balance` & `routes.period_routes.evaluate_period_checklist`
```text
Trial Balance Parity (2026-09, 2026-10, 2026-11, branch_id=10000) : 100% IDENTIK (0 PERGESERAN SEN)
Period Checklist Parity (2026-09, 2026-10, branch_id=10000)       : 100% IDENTIK (0 PERGESERAN SEN)
```

#### Output Mentah `evaluate_period_checklist` (2026-09 & 2026-10)
```json
{
  "2026-09": {
    "periode": "2026-09",
    "branch_id": 10000,
    "can_lock": false,
    "is_tb_balanced": true,
    "is_cumulative_tb_balanced": true,
    "total_dr": 11954906878,
    "total_cr": 11954906878,
    "tb_mutation_dr": 11954906878,
    "tb_mutation_cr": 11954906878,
    "tb_cumulative_dr": 11954906878,
    "tb_cumulative_cr": 11954906878,
    "tb_imbalance": 0,
    "system_accounts_valid": true,
    "blockers": [
      "Prosedur Tutup Buku: Periode bulan sebelumnya (2026-08) masih berstatus 'OPEN'. Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode 2026-09 dapat diproses.",
      "Terdapat 2 transaksi Kas Kecil berstatus PENDING (belum diverifikasi/diposting).",
      "Rekonsiliasi Bank: Terdapat 51 mutasi rekening koran bank berstatus STAGING (belum direkonsiliasikan/dipasangkan 1:1) untuk periode 2026-09. Selesaikan rekonsiliasi bank atau ajukan dispensasi resmi (Period Close Exception) sebelum menutup periode."
    ],
    "metrics": {
      "draft_stocktakes": 0,
      "draft_payment_in": 0,
      "draft_payment_out": 0,
      "unresolved_customer_dp": 0,
      "pending_petty_cash": 2,
      "draft_upah": 0,
      "draft_gaji": 0,
      "draft_gaji_mingguan": 0,
      "pending_depreciation": 0,
      "uncalculated_depreciation_assets": 0,
      "active_depreciable_assets": 0,
      "ap_sl_gl_variance": 0,
      "ar_sl_gl_variance": 0,
      "pk_sl_gl_variance": 0,
      "ap_subledger_sen": 12050000,
      "ar_subledger_sen": 0,
      "pk_subledger_sen": 159157200,
      "ap_gl_sen": 12050000,
      "ar_gl_sen": 0,
      "pk_gl_sen": 159157200,
      "draft_tax_settlements": 0,
      "staging_bank_statements": 51,
      "unhandled_unreconciled_bank": 51,
      "unhandled_outstanding_kasbon": 1
    }
  },
  "2026-10": {
    "periode": "2026-10",
    "branch_id": 10000,
    "can_lock": false,
    "is_tb_balanced": true,
    "is_cumulative_tb_balanced": true,
    "total_dr": 9246550000,
    "total_cr": 9246550000,
    "tb_mutation_dr": 9246550000,
    "tb_mutation_cr": 9246550000,
    "tb_cumulative_dr": 21201456878,
    "tb_cumulative_cr": 21201456878,
    "tb_imbalance": 0,
    "system_accounts_valid": true,
    "blockers": [
      "Prosedur Tutup Buku: Periode bulan sebelumnya (2026-09) masih berstatus 'OPEN'. Seluruh periode sebelumnya wajib sudah ditutup (LOCKED) sebelum periode 2026-10 dapat diproses.",
      "Rekonsiliasi Bank: Terdapat 129 mutasi rekening koran bank berstatus STAGING (belum direkonsiliasikan/dipasangkan 1:1) untuk periode 2026-10. Selesaikan rekonsiliasi bank atau ajukan dispensasi resmi (Period Close Exception) sebelum menutup periode."
    ],
    "metrics": {
      "draft_stocktakes": 0,
      "draft_payment_in": 0,
      "draft_payment_out": 0,
      "unresolved_customer_dp": 0,
      "pending_petty_cash": 0,
      "draft_upah": 0,
      "draft_gaji": 0,
      "draft_gaji_mingguan": 0,
      "pending_depreciation": 0,
      "uncalculated_depreciation_assets": 0,
      "active_depreciable_assets": 0,
      "ap_sl_gl_variance": 0,
      "ar_sl_gl_variance": 0,
      "pk_sl_gl_variance": 0,
      "ap_subledger_sen": 12050000,
      "ar_subledger_sen": 0,
      "pk_subledger_sen": 536907200,
      "ap_gl_sen": 12050000,
      "ar_gl_sen": 0,
      "pk_gl_sen": 536907200,
      "draft_tax_settlements": 0,
      "staging_bank_statements": 129,
      "unhandled_unreconciled_bank": 129,
      "unhandled_outstanding_kasbon": 2
    }
  }
}
```

#### Ringkasan Debit/Kredit `trial_balance` (2026-09, 2026-10, 2026-11)
```text
Periode 2026-09: 20 akun | sum_debit=119549068 | sum_kredit=119549068
Periode 2026-10: 21 akun | sum_debit=92465500 | sum_kredit=92465500
Periode 2026-11: 21 akun | sum_debit=20788000 | sum_kredit=20788000
```

### 2.4. Seluruh Baris Baru `audit_log` Sesi Ini (Verbatim)
```json
[
  {
    "id": 919,
    "table_name": "sales_invoices",
    "record_id": "DFT-KWT-2610-001",
    "action": "DELETE",
    "old_value": "{\"header\": {\"kode\": \"DFT-KWT-2610-001\", \"tanggal\": \"2026-10-19\", \"tanggal_jatuh\": \"2026-10-19\", \"customer_kode\": \"CLNRMB-GER002\", \"cost_center\": \"PRYRMB-SEK003\", \"mata_uang_kode\": \"IDR\", \"kurs\": \"1.00\", \"total_before_tax\": 2310000000, \"total_tax\": 0, \"total\": 2310000000, \"payment_term_kode\": null, \"status\": \"DRAFT\", \"location_kode\": \"\", \"keterangan\": \"Draft Termin Fisik 70% - SEKAT PARTISI\", \"journal_kode\": \"\", \"no_surat_jalan\": \"\", \"no_ref_eksternal\": \"BQ :18/CT6/0826 - Rev 1.0\", \"no_faktur_pajak\": \"\", \"created_at\": \"2026-10-19 16:40:28\", \"created_by\": \"ADMIN01\", \"updated_at\": \"2026-10-21 08:49:16\", \"updated_by\": \"AUDIT_REMEDIATION\", \"version\": 2, \"is_active\": 1, \"anchor_1\": \"KWITANSI_TERMIN\", \"anchor_2\": \"DRAFT\", \"branch_id\": 10000, \"link_01\": \"BQ :18/CT6/0826 - Rev 1.0\", \"is_synced\": 0, \"synced_at\": null, \"link_02\": \"{\\\"contractor_billing\\\": {\\\"version\\\": \\\"1.0\\\", \\\"project_kode\\\": \\\"PRYRMB-SEK003\\\", \\\"project_nama\\\": \\\"SEKAT PARTISI\\\", \\\"spk_kontrak_no\\\": \\\"BQ :18/CT6/0826 - Rev 1.0\\\", \\\"bap_opname_no\\\": \\\"\\\", \\\"bap_tanggal\\\": \\\"\\\", \\\"pic_nama\\\": \\\"BP. PAWIRA LEO, BP. HALBERT KURNIADI\\\", \\\"pic_jabatan\\\": \\\"MAJELIS SUB BIDANG DAN MAJELIS BIDANG SARPRAS \\\", \\\"site_address\\\": \\\"GKY GV\\\", \\\"calculator\\\": {\\\"nilai_kontrak_sen\\\": 3300000000, \\\"bobot_progres_persen\\\": 70.0, \\\"bruto_prestasi_sen\\\": 2310000000, \\\"dp_deduction_mode\\\": \\\"NONE\\\", \\\"dp_custom_percent\\\": 0.0, \\\"dp_reference_kode\\\": \\\"\\\", \\\"dp_deduction_sen\\\": 0, \\\"retention_enabled\\\": false, \\\"retention_persen\\\": 0.0, \\\"retention_sen\\\": 0, \\\"net_billing_sen\\\": 2310000000}, \\\"terbilang\\\": \\\"Dua Puluh Tiga Juta Seratus Ribu Rupiah\\\"}, \\\"payment_recap\\\": [], \\\"total_paid_sen\\\": 0, \\\"remaining_contract_sen\\\": 3300000000, \\\"custom_notes\\\": \\\"\\\", \\\"original_draft_kode\\\": \\\"DFT-KWT-2610-001\\\"}\", \"print_count\": 0, \"last_printed_at\": \"\"}, \"lines\": [{\"header_kode\": \"DFT-KWT-2610-001\", \"id\": 1, \"coa_kode\": \"4400010\", \"cost_center\": \"PRYRMB-SEK003\", \"nominal\": 2310000000, \"nominal_diskon\": 0, \"diskon_id\": null, \"keterangan\": \"Prestasi Fisik 70.0% Proyek SEKAT PARTISI\", \"inv_item_kode\": null, \"lot_id\": null, \"qty\": null, \"satuan\": \"\", \"branch_id\": 10000, \"created_at\": \"2026-10-19 16:40:28\", \"link_02\": null}]}",
    "new_value": null,
    "user": "ADMIN01",
    "timestamp": "2026-11-20 10:10:42",
    "branch_id": 10000,
    "link_02": null
  },
  {
    "id": 920,
    "table_name": "tax_rates",
    "record_id": "22",
    "action": "UPDATE",
    "old_value": "{\"id\": 22, \"kode\": \"PB1-10\", \"nama\": \"PB1 Restoran 10%\", \"jenis\": \"PB1\", \"tarif_bp\": 1000, \"coa_kode\": null, \"berlaku_mulai\": \"2024-01-01\", \"is_active\": 1, \"created_at\": \"2026-10-23 04:47:40\", \"created_by\": \"system\", \"updated_at\": null, \"updated_by\": null, \"branch_id\": 0, \"link_01\": null, \"link_02\": null}",
    "new_value": "{\"id\": 22, \"kode\": \"PB1-10\", \"nama\": \"PB1 Restoran 10%\", \"jenis\": \"PB1\", \"tarif_bp\": 1000, \"coa_kode\": null, \"berlaku_mulai\": \"2024-01-01\", \"is_active\": 0, \"created_at\": \"2026-10-23 04:47:40\", \"created_by\": \"system\", \"updated_at\": \"2026-11-20 10:10:42\", \"updated_by\": \"ADMIN01\", \"branch_id\": 0, \"link_01\": null, \"link_02\": null}",
    "user": "ADMIN01",
    "timestamp": "2026-11-20 10:10:42",
    "branch_id": 10000,
    "link_02": null
  },
  {
    "id": 921,
    "table_name": "settings",
    "record_id": "pajak_resto_aktif",
    "action": "DELETE",
    "old_value": "{\"value\": \"0\"}",
    "new_value": null,
    "user": "ADMIN01",
    "timestamp": "2026-11-20 10:10:42",
    "branch_id": 10000,
    "link_02": null
  }
]
```
