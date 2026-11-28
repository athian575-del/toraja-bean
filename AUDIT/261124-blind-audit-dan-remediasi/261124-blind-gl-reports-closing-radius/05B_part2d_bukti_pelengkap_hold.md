# LAMPIRAN BUKTI 05B PART 2D — BUKTI PELENGKAP PENUTUPAN `HOLD` (RINGKAS & UTUH 100%)

> Seluruh bukti di berkas ini dipisahkan dari lampiran berukuran besar agar dapat diverifikasi utuh dalam satu kali baca, menggunakan database `file:dbx/coffee - REMBRANDT.db?mode=ro` dan berkas kode aktif.

## 1. Bukti DB Ringkasan `get_reconciliation_report` (`BNKRMB-BCA001` / `1110010`) & 11 Baris `REV-*`

### 1.1 Ringkasan `get_reconciliation_report` (Tanpa Array `lines`)

```json
{
  "2026-09": {
    "scalars": {
      "account_id": 1,
      "account_kode": "BNKRMB-BCA001",
      "bank_nama": "BCA PROYEK",
      "no_rekening": "1270290350",
      "nama_rekening": "RUSTAM TANAMAS",
      "coa_kode": "1110010",
      "periode": "2026-09",
      "period_start": "2026-09-01",
      "period_end": "2026-09-30",
      "status": "IN_PROGRESS",
      "notes": "",
      "prepared_by": "",
      "approved_by": "",
      "summary": {
        "status": "IN_PROGRESS",
        "bank_opening_balance_sen": 8333354,
        "bank_closing_balance_sen": 1314346536,
        "bank_total_cr_sen": 9213025603,
        "bank_total_db_sen": 7907012421,
        "book_opening_balance_sen": 0,
        "book_closing_balance_sen": 6805053836,
        "book_total_dr_sen": 8608358957,
        "book_total_cr_sen": 1803555121,
        "bank_timing_in_sen": 613000000,
        "bank_timing_out_sen": 6470607300,
        "book_timing_in_sen": 8333354,
        "book_timing_out_sen": 367150000,
        "adjusted_bank_balance_sen": 955529890,
        "adjusted_book_balance_sen": 947446536,
        "difference_sen": 8083354,
        "bank_opening_balance": 83333.54,
        "bank_closing_balance": 13143465.36,
        "bank_total_cr": 92130256.03,
        "bank_total_db": 79070124.21,
        "book_opening_balance": 0.0,
        "book_closing_balance": 68050538.36,
        "book_total_dr": 86083589.57,
        "book_total_cr": 18035551.21,
        "bank_timing_in": 6130000.0,
        "bank_timing_out": 64706073.0,
        "book_timing_in": 83333.54,
        "book_timing_out": 3671500.0,
        "adjusted_bank_balance": 9555298.9,
        "adjusted_book_balance": 9474465.36,
        "difference": 80833.54,
        "counts": {
          "total_lines_count": 83,
          "matched_pairs_count": 27,
          "unmatched_bank_count": 51,
          "unmatched_book_count": 5,
          "total_bank_statements": 78
        }
      },
      "bank_opening_balance_sen": 8333354,
      "bank_closing_balance_sen": 1314346536,
      "bank_total_cr_sen": 9213025603,
      "bank_total_db_sen": 7907012421,
      "book_opening_balance_sen": 0,
      "book_closing_balance_sen": 6805053836,
      "book_total_dr_sen": 8608358957,
      "book_total_cr_sen": 1803555121,
      "bank_timing_in_sen": 613000000,
      "bank_timing_out_sen": 6470607300,
      "book_timing_in_sen": 8333354,
      "book_timing_out_sen": 367150000,
      "adjusted_bank_balance_sen": 955529890,
      "adjusted_book_balance_sen": 947446536,
      "difference_sen": 8083354,
      "bank_opening_balance": 83333.54,
      "bank_closing_balance": 13143465.36,
      "bank_total_cr": 92130256.03,
      "bank_total_db": 79070124.21,
      "book_opening_balance": 0.0,
      "book_closing_balance": 68050538.36,
      "book_total_dr": 86083589.57,
      "book_total_cr": 18035551.21,
      "bank_timing_in": 6130000.0,
      "bank_timing_out": 64706073.0,
      "book_timing_in": 83333.54,
      "book_timing_out": 3671500.0,
      "adjusted_bank_balance": 9555298.9,
      "adjusted_book_balance": 9474465.36,
      "difference": 80833.54,
      "total_lines_count": 83,
      "matched_count": 27,
      "bank_timing_count": 51,
      "book_timing_count": 5,
      "total_bank_statements": 78
    }
  },
  "2026-10": {
    "scalars": {
      "account_id": 1,
      "account_kode": "BNKRMB-BCA001",
      "bank_nama": "BCA PROYEK",
      "no_rekening": "1270290350",
      "nama_rekening": "RUSTAM TANAMAS",
      "coa_kode": "1110010",
      "periode": "2026-10",
      "period_start": "2026-10-01",
      "period_end": "2026-10-31",
      "status": "IN_PROGRESS",
      "notes": "",
      "prepared_by": "",
      "approved_by": "",
      "summary": {
        "status": "IN_PROGRESS",
        "bank_opening_balance_sen": 1314346536,
        "bank_closing_balance_sen": 5633116362,
        "bank_total_cr_sen": 16646044032,
        "bank_total_db_sen": 12327274206,
        "book_opening_balance_sen": 6805053836,
        "book_closing_balance_sen": 1954903836,
        "book_total_dr_sen": 0,
        "book_total_cr_sen": 4850150000,
        "bank_timing_in_sen": 16646044032,
        "bank_timing_out_sen": 10480524206,
        "book_timing_in_sen": 0,
        "book_timing_out_sen": 3003400000,
        "adjusted_bank_balance_sen": 2629716362,
        "adjusted_book_balance_sen": 8120423662,
        "difference_sen": -5490707300,
        "bank_opening_balance": 13143465.36,
        "bank_closing_balance": 56331163.62,
        "bank_total_cr": 166460440.32,
        "bank_total_db": 123272742.06,
        "book_opening_balance": 68050538.36,
        "book_closing_balance": 19549038.36,
        "book_total_dr": 0.0,
        "book_total_cr": 48501500.0,
        "bank_timing_in": 166460440.32,
        "bank_timing_out": 104805242.06,
        "book_timing_in": 0.0,
        "book_timing_out": 30034000.0,
        "adjusted_bank_balance": 26297163.62,
        "adjusted_book_balance": 81204236.62,
        "difference": -54907073.0,
        "counts": {
          "total_lines_count": 164,
          "matched_pairs_count": 14,
          "unmatched_bank_count": 129,
          "unmatched_book_count": 21,
          "total_bank_statements": 143
        }
      },
      "bank_opening_balance_sen": 1314346536,
      "bank_closing_balance_sen": 5633116362,
      "bank_total_cr_sen": 16646044032,
      "bank_total_db_sen": 12327274206,
      "book_opening_balance_sen": 6805053836,
      "book_closing_balance_sen": 1954903836,
      "book_total_dr_sen": 0,
      "book_total_cr_sen": 4850150000,
      "bank_timing_in_sen": 16646044032,
      "bank_timing_out_sen": 10480524206,
      "book_timing_in_sen": 0,
      "book_timing_out_sen": 3003400000,
      "adjusted_bank_balance_sen": 2629716362,
      "adjusted_book_balance_sen": 8120423662,
      "difference_sen": -5490707300,
      "bank_opening_balance": 13143465.36,
      "bank_closing_balance": 56331163.62,
      "bank_total_cr": 166460440.32,
      "bank_total_db": 123272742.06,
      "book_opening_balance": 68050538.36,
      "book_closing_balance": 19549038.36,
      "book_total_dr": 0.0,
      "book_total_cr": 48501500.0,
      "bank_timing_in": 166460440.32,
      "bank_timing_out": 104805242.06,
      "book_timing_in": 0.0,
      "book_timing_out": 30034000.0,
      "adjusted_bank_balance": 26297163.62,
      "adjusted_book_balance": 81204236.62,
      "difference": -54907073.0,
      "total_lines_count": 164,
      "matched_count": 14,
      "bank_timing_count": 129,
      "book_timing_count": 21,
      "total_bank_statements": 143
    }
  },
  "2026-11": {
    "scalars": {
      "account_id": 1,
      "account_kode": "BNKRMB-BCA001",
      "bank_nama": "BCA PROYEK",
      "no_rekening": "1270290350",
      "nama_rekening": "RUSTAM TANAMAS",
      "coa_kode": "1110010",
      "periode": "2026-11",
      "period_start": "2026-11-01",
      "period_end": "2026-11-30",
      "status": "IN_PROGRESS",
      "notes": "",
      "prepared_by": "",
      "approved_by": "",
      "summary": {
        "status": "IN_PROGRESS",
        "bank_opening_balance_sen": 0,
        "bank_closing_balance_sen": 0,
        "bank_total_cr_sen": 0,
        "bank_total_db_sen": 0,
        "book_opening_balance_sen": 1954903836,
        "book_closing_balance_sen": 976253836,
        "book_total_dr_sen": 0,
        "book_total_cr_sen": 978650000,
        "bank_timing_in_sen": 0,
        "bank_timing_out_sen": 0,
        "book_timing_in_sen": 0,
        "book_timing_out_sen": 978650000,
        "adjusted_bank_balance_sen": -978650000,
        "adjusted_book_balance_sen": 976253836,
        "difference_sen": -1954903836,
        "bank_opening_balance": 0.0,
        "bank_closing_balance": 0.0,
        "bank_total_cr": 0.0,
        "bank_total_db": 0.0,
        "book_opening_balance": 19549038.36,
        "book_closing_balance": 9762538.36,
        "book_total_dr": 0.0,
        "book_total_cr": 9786500.0,
        "bank_timing_in": 0.0,
        "bank_timing_out": 0.0,
        "book_timing_in": 0.0,
        "book_timing_out": 9786500.0,
        "adjusted_bank_balance": -9786500.0,
        "adjusted_book_balance": 9762538.36,
        "difference": -19549038.36,
        "counts": {
          "total_lines_count": 4,
          "matched_pairs_count": 0,
          "unmatched_bank_count": 0,
          "unmatched_book_count": 4,
          "total_bank_statements": 0
        }
      },
      "bank_opening_balance_sen": 0,
      "bank_closing_balance_sen": 0,
      "bank_total_cr_sen": 0,
      "bank_total_db_sen": 0,
      "book_opening_balance_sen": 1954903836,
      "book_closing_balance_sen": 976253836,
      "book_total_dr_sen": 0,
      "book_total_cr_sen": 978650000,
      "bank_timing_in_sen": 0,
      "bank_timing_out_sen": 0,
      "book_timing_in_sen": 0,
      "book_timing_out_sen": 978650000,
      "adjusted_bank_balance_sen": -978650000,
      "adjusted_book_balance_sen": 976253836,
      "difference_sen": -1954903836,
      "bank_opening_balance": 0.0,
      "bank_closing_balance": 0.0,
      "bank_total_cr": 0.0,
      "bank_total_db": 0.0,
      "book_opening_balance": 19549038.36,
      "book_closing_balance": 9762538.36,
      "book_total_dr": 0.0,
      "book_total_cr": 9786500.0,
      "bank_timing_in": 0.0,
      "bank_timing_out": 0.0,
      "book_timing_in": 0.0,
      "book_timing_out": 9786500.0,
      "adjusted_bank_balance": -9786500.0,
      "adjusted_book_balance": 9762538.36,
      "difference": -19549038.36,
      "total_lines_count": 4,
      "matched_count": 0,
      "bank_timing_count": 0,
      "book_timing_count": 4,
      "total_bank_statements": 0
    }
  }
}
```

### 1.2 Seluruh `11` Baris `REV-*` Akun `1110010` & Status Klaim `bank_statements`

```json
[
  {
    "kode": "REV-KSBRMB-2609-001",
    "tanggal": "2026-09-28",
    "is_void": 0,
    "reversal_of_kode": "KSBRMB-2609-001",
    "is_active": 1,
    "line_id": 2,
    "debit": 40000000,
    "kredit": 0,
    "claimed_bs": null
  },
  {
    "kode": "REV-KSBRMB-2609-002",
    "tanggal": "2026-09-28",
    "is_void": 0,
    "reversal_of_kode": "KSBRMB-2609-002",
    "is_active": 1,
    "line_id": 2,
    "debit": 100000000,
    "kredit": 0,
    "claimed_bs": null
  },
  {
    "kode": "REV-JRNRMB-2609-001",
    "tanggal": "2026-09-30",
    "is_void": 0,
    "reversal_of_kode": "JRNRMB-2609-001",
    "is_active": 1,
    "line_id": 2,
    "debit": 120000000,
    "kredit": 0,
    "claimed_bs": null
  },
  {
    "kode": "REV-JRNRMB-2609-002",
    "tanggal": "2026-09-30",
    "is_void": 0,
    "reversal_of_kode": "JRNRMB-2609-002",
    "is_active": 1,
    "line_id": 2,
    "debit": 50000000,
    "kredit": 0,
    "claimed_bs": null
  },
  {
    "kode": "REV-KKCRMB-2609-005",
    "tanggal": "2026-09-30",
    "is_void": 0,
    "reversal_of_kode": "KKCRMB-2609-005",
    "is_active": 1,
    "line_id": 2,
    "debit": 120000000,
    "kredit": 0,
    "claimed_bs": null
  },
  {
    "kode": "REV-KKRMB-2609-002",
    "tanggal": "2026-09-30",
    "is_void": 0,
    "reversal_of_kode": "KKRMB-2609-002",
    "is_active": 1,
    "line_id": 1,
    "debit": 0,
    "kredit": 150000000,
    "claimed_bs": null
  },
  {
    "kode": "REV-KKRMB-2609-003",
    "tanggal": "2026-09-30",
    "is_void": 0,
    "reversal_of_kode": "KKRMB-2609-003",
    "is_active": 1,
    "line_id": 1,
    "debit": 0,
    "kredit": 150000000,
    "claimed_bs": null
  },
  {
    "kode": "REV-KKRMB-2609-004",
    "tanggal": "2026-09-30",
    "is_void": 0,
    "reversal_of_kode": "KKRMB-2609-004",
    "is_active": 1,
    "line_id": 1,
    "debit": 0,
    "kredit": 250000,
    "claimed_bs": "BSLRMB-2609-063:POSTED"
  },
  {
    "kode": "REV-KKCRMB-2610-003",
    "tanggal": "2026-10-09",
    "is_void": 0,
    "reversal_of_kode": "KKCRMB-2610-003",
    "is_active": 1,
    "line_id": 2,
    "debit": 115750000,
    "kredit": 0,
    "claimed_bs": null
  },
  {
    "kode": "REV-KKCRMB-2610-004",
    "tanggal": "2026-10-09",
    "is_void": 0,
    "reversal_of_kode": "KKCRMB-2610-004",
    "is_active": 1,
    "line_id": 2,
    "debit": 27700000,
    "kredit": 0,
    "claimed_bs": null
  },
  {
    "kode": "REV-PAYRMB-2609-007",
    "tanggal": "2026-11-09",
    "is_void": 0,
    "reversal_of_kode": "PAYRMB-2609-007",
    "is_active": 1,
    "line_id": 2,
    "debit": 68250000,
    "kredit": 0,
    "claimed_bs": null
  }
]
```

## 2. Bukti DB Simulasi Read-Only `evaluate_period_checklist` (`2026-09`, `2026-10`, `2026-11`)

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
      "inv_sl_gl_variance": 0,
      "payroll_ap_sl_gl_variance": 0,
      "payroll_gaji_sl_gl_variance": 0,
      "payroll_upah_sl_gl_variance": 0,
      "ap_subledger_sen": 12050000,
      "ar_subledger_sen": 0,
      "pk_subledger_sen": 159157200,
      "inv_subledger_sen": 0,
      "payroll_gaji_subledger_sen": 0,
      "payroll_upah_subledger_sen": 0,
      "ap_gl_sen": 12050000,
      "ar_gl_sen": 0,
      "pk_gl_sen": 159157200,
      "inv_gl_sen": 0,
      "payroll_gaji_gl_sen": 0,
      "payroll_upah_gl_sen": 0,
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
      "inv_sl_gl_variance": 0,
      "payroll_ap_sl_gl_variance": 0,
      "payroll_gaji_sl_gl_variance": 0,
      "payroll_upah_sl_gl_variance": 0,
      "ap_subledger_sen": 12050000,
      "ar_subledger_sen": 0,
      "pk_subledger_sen": 536907200,
      "inv_subledger_sen": 0,
      "payroll_gaji_subledger_sen": 0,
      "payroll_upah_subledger_sen": 0,
      "ap_gl_sen": 12050000,
      "ar_gl_sen": 0,
      "pk_gl_sen": 536907200,
      "inv_gl_sen": 0,
      "payroll_gaji_gl_sen": 0,
      "payroll_upah_gl_sen": 0,
      "draft_tax_settlements": 0,
      "staging_bank_statements": 129,
      "unhandled_unreconciled_bank": 129,
      "unhandled_outstanding_kasbon": 2
    }
  },
  "2026-11": {
    "periode": "2026-11",
    "branch_id": 10000,
    "can_lock": false,
    "is_tb_balanced": true,
    "is_cumulative_tb_balanced": true,
    "total_dr": 2098800000,
    "total_cr": 2098800000,
    "tb_mutation_dr": 2098800000,
    "tb_mutation_cr": 2098800000,
    "tb_cumulative_dr": 23300256878,
    "tb_cumulative_cr": 23300256878,
    "tb_imbalance": 0,
    "system_accounts_valid": true,
    "blockers": [
      "Prosedur Tutup Buku: Periode bulan sebelumnya (2026-10) belum pernah didaftarkan. Penutupan buku wajib dimulai berurutan sejak awal tahun (2026-01). Silakan daftarkan dan selesaikan tutup buku periode 2026-10 terlebih dahulu (meskipun tanpa transaksi/nihil).",
      "Terdapat 5 Dokumen Upah Lapangan berstatus DRAFT.",
      "Terdapat 2 Penggajian Mingguan berstatus DRAFT."
    ],
    "metrics": {
      "draft_stocktakes": 0,
      "draft_payment_in": 0,
      "draft_payment_out": 0,
      "unresolved_customer_dp": 0,
      "pending_petty_cash": 0,
      "draft_upah": 5,
      "draft_gaji": 0,
      "draft_gaji_mingguan": 2,
      "pending_depreciation": 0,
      "uncalculated_depreciation_assets": 0,
      "active_depreciable_assets": 0,
      "ap_sl_gl_variance": 0,
      "ar_sl_gl_variance": 0,
      "pk_sl_gl_variance": 0,
      "inv_sl_gl_variance": 0,
      "payroll_ap_sl_gl_variance": 0,
      "payroll_gaji_sl_gl_variance": 0,
      "payroll_upah_sl_gl_variance": 0,
      "ap_subledger_sen": 12050000,
      "ar_subledger_sen": 0,
      "pk_subledger_sen": 536907200,
      "inv_subledger_sen": 0,
      "payroll_gaji_subledger_sen": 0,
      "payroll_upah_subledger_sen": 0,
      "ap_gl_sen": 12050000,
      "ar_gl_sen": 0,
      "pk_gl_sen": 536907200,
      "inv_gl_sen": 0,
      "payroll_gaji_gl_sen": 0,
      "payroll_upah_gl_sen": 0,
      "draft_tax_settlements": 0,
      "staging_bank_statements": 0,
      "unhandled_unreconciled_bank": 0,
      "unhandled_outstanding_kasbon": 3
    }
  }
}
```

## 3. Bukti Kode `routes/period_routes.py` (Baris `861-1060` Utuh)

```python
 861: 
 862:     # 5. Berkas Penyelesaian Pajak Draft — TASK M-006-4 (Tax Compliance / DJP)
 863:     c.execute(
 864:         "SELECT COUNT(*) FROM tax_settlement_header "
 865:         "WHERE periode = ? AND branch_id = ? AND UPPER(status) = 'DRAFT'",
 866:         (periode, branch_id)
 867:     )
 868:     draft_tax_settlements = c.fetchone_raw()[0]
 869:     if draft_tax_settlements > 0:
 870:         blockers.append(
 871:             f"Prosedur Perpajakan: Terdapat {draft_tax_settlements} berkas penyelesaian pajak "
 872:             f"(Tax Settlement) berstatus Draft. Posting atau batalkan terlebih dahulu."
 873:         )
 874: 
 875:     # 6. Phase 3B — Proactive System Account Configuration Check
 876:     # Detects missing/misconfigured mandatory COA settings at close time
 877:     # instead of mid-crisis during annual closing or cross-year void.
 878:     from core.settings import assert_leaf_coa, get_entity_legal_type
 879:     _sys_config_blocker_baseline = len(blockers)
 880:     entity_legal_type = get_entity_legal_type(c)
 881:     if entity_legal_type == 'PRIBADI':
 882:         _MANDATORY_SETTINGS = [
 883:             ('akun_modal_pemilik',            'Modal Pemilik',                                   'BS', 'K', False),
 884:             ('akun_prive_pemilik',            'Prive Pemilik',                                   'BS', 'K', True),
 885:             ('akun_laba_rugi_tahun_berjalan', 'Laba/Rugi Tahun Berjalan (Current Year Earnings)', 'BS', 'K', False),
 886:         ]
 887:     else:
 888:         _MANDATORY_SETTINGS = [
 889:             ('akun_laba_ditahan',             'Laba Ditahan (Retained Earnings)',                'BS', 'K', False),
 890:             ('akun_laba_rugi_tahun_berjalan', 'Laba/Rugi Tahun Berjalan (Current Year Earnings)', 'BS', 'K', False),
 891:         ]
 892: 
 893:     sys_account_codes = {}
 894:     for setting_key, setting_label, req_report_type, req_normal_balance, req_contra in _MANDATORY_SETTINGS:
 895:         val = get_setting(c, setting_key)
 896:         if not val:
 897:             blockers.append(
 898:                 f"Konfigurasi akun sistem '{setting_label}' belum diisi di Settings. "
 899:                 f"Isi terlebih dahulu sebelum menutup periode."
 900:             )
 901:         else:
 902:             # D2: Validate leaf + active
 903:             try:
 904:                 assert_leaf_coa(c, val, setting_label)
 905:             except HTTPException as e:
 906:                 blockers.append(f"Akun sistem '{setting_label}' tidak valid: {e.detail}")
 907:                 continue
 908:             # D2: Validate report_type='BS' and normal_balance='K'
 909:             # A debit-normal or PL account mapped here would corrupt annual closing.
 910:             coa_meta = c.execute(
 911:                 "SELECT c.nama, c.is_contra, c.anchor_1, cat.report_type, cat.normal_balance, cat.nama AS cat_nama "
 912:                 "FROM coa c JOIN coa_categories cat ON cat.id=c.category_id "
 913:                 "WHERE c.kode=?",
 914:                 (val,),
 915:             ).fetchone()
 916:             if coa_meta is None:
 917:                 blockers.append(
 918:                     f"Akun sistem '{setting_label}' (kode: {val}) tidak ditemukan di bagan akun (COA)."
 919:                 )
 920:                 continue
 921:             if coa_meta['report_type'] != req_report_type:
 922:                 blockers.append(
 923:                     f"Akun sistem '{setting_label}' (kode: {val}) harus bertipe laporan "
 924:                     f"'{req_report_type}' (Neraca), saat ini '{coa_meta['report_type']}'. "
 925:                     f"Perbaiki konfigurasi di Settings → Akun Sistem."
 926:                 )
 927:                 continue
 928:             if coa_meta['normal_balance'] != req_normal_balance:
 929:                 blockers.append(
 930:                     f"Akun sistem '{setting_label}' (kode: {val}) harus ber-normal balance "
 931:                     f"Kredit (K), saat ini '{coa_meta['normal_balance']}'. "
 932:                     f"Akun Beban/Debit tidak dapat digunakan sebagai akun sistem penutupan."
 933:                 )
 934:                 continue
 935:             cat_nama_low = (coa_meta.get('cat_nama') or '').lower()
 936:             if 'kewajiban' in cat_nama_low or 'hutang' in cat_nama_low or 'liabilitas' in cat_nama_low:
 937:                 blockers.append(
 938:                     f"Akun sistem '{setting_label}' (kode: {val}) harus merupakan akun Ekuitas, bukan Kewajiban/Hutang."
 939:                 )
 940:                 continue
 941:             has_contra = (
 942:                 coa_meta.get('is_contra') == 1
 943:                 or coa_meta.get('anchor_1') == 'ROLE_EQUITY_PRIVE'
 944:                 or 'prive' in (coa_meta.get('nama') or '').lower()
 945:             )
 946:             if req_contra and not has_contra:
 947:                 blockers.append(
 948:                     f"Akun sistem '{setting_label}' (kode: {val}) harus merupakan akun Ekuitas Kontra (Prive)."
 949:                 )
 950:                 continue
 951:             if not req_contra and has_contra:
 952:                 blockers.append(
 953:                     f"Akun sistem '{setting_label}' (kode: {val}) tidak boleh berupa akun Kontra/Prive."
 954:                 )
 955:                 continue
 956:             sys_account_codes[setting_key] = val
 957: 
 958:     # All configured and valid — ensure they are distinct accounts
 959:     cye_kode = sys_account_codes.get('akun_laba_rugi_tahun_berjalan')
 960:     if entity_legal_type == 'PRIBADI':
 961:         modal_kode = sys_account_codes.get('akun_modal_pemilik')
 962:         prive_kode = sys_account_codes.get('akun_prive_pemilik')
 963:         if modal_kode and cye_kode and modal_kode == cye_kode:
 964:             blockers.append(
 965:                 "Akun 'Modal Pemilik' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
 966:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 967:             )
 968:         if prive_kode and cye_kode and prive_kode == cye_kode:
 969:             blockers.append(
 970:                 "Akun 'Prive Pemilik' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
 971:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 972:             )
 973:         if modal_kode and prive_kode and modal_kode == prive_kode:
 974:             blockers.append(
 975:                 "Akun 'Modal Pemilik' dan 'Prive Pemilik' tidak boleh sama. "
 976:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 977:             )
 978:     else:
 979:         re_kode = sys_account_codes.get('akun_laba_ditahan')
 980:         if re_kode and cye_kode and re_kode == cye_kode:
 981:             blockers.append(
 982:                 "Akun 'Laba Ditahan' dan 'Laba/Rugi Tahun Berjalan' tidak boleh sama. "
 983:                 "Perbaiki konfigurasi di Settings → Akun Sistem."
 984:             )
 985: 
 986:     # TASK M-006-6: Flag dinamis konfigurasi akun penutupan (dipakai UI Card 6 —
 987:     # 4 Pillars of ERP UX: Tidak ada lagi badge '✅ Terhubung di COA' yang di-hardcode).
 988:     system_accounts_valid = (len(blockers) == _sys_config_blocker_baseline)
 989: 
 990:     return {
 991:         "periode": periode,
 992:         "branch_id": branch_id,
 993:         "can_lock": len(blockers) == 0,
 994:         "is_tb_balanced": is_tb_balanced,
 995:         "is_cumulative_tb_balanced": is_cumulative_tb_balanced,
 996:         "total_dr": total_dr,
 997:         "total_cr": total_cr,
 998:         # TASK M-006-1: metrik kumulatif (saldo awal + YTD) untuk PSAK 1.
 999:         "tb_mutation_dr": total_dr,
1000:         "tb_mutation_cr": total_cr,
1001:         "tb_cumulative_dr": tb_cumulative_dr,
1002:         "tb_cumulative_cr": tb_cumulative_cr,
1003:         "tb_imbalance": tb_imbalance,
1004:         "system_accounts_valid": system_accounts_valid,
1005:         "blockers": blockers,
1006:         "metrics": {
1007:             # TASK-01 (F-04): metrik fiktif draft_purchase_invoices, draft_sales_invoices,
1008:             # dan draft_movements dihapus — tabelnya tidak memiliki status DRAFT di DDL.
1009:             "draft_stocktakes": draft_st,
1010:             "draft_payment_in": draft_pay_in,
1011:             "draft_payment_out": draft_pay_out,
1012:             "unresolved_customer_dp": unresolved_dp,
1013:             "pending_petty_cash": pending_pk,
1014:             "draft_upah": draft_upah,
1015:             "draft_gaji": draft_gaji,
1016:             "draft_gaji_mingguan": draft_gaji_mingguan,
1017:             # TASK M-006-2 (PSAK 16): coverage penyusutan aset tetap.
1018:             "pending_depreciation": pending_dep,
1019:             "uncalculated_depreciation_assets": len(uncalculated_depreciation_assets),
1020:             "active_depreciable_assets": len(active_assets),
1021:             # TASK M-006-3: rekonsiliasi Buku Pembantu vs Buku Besar (sen).
1022:             "ap_sl_gl_variance": ap_variance,
1023:             "ar_sl_gl_variance": ar_variance,
1024:             "pk_sl_gl_variance": pk_variance,
1025:             "inv_sl_gl_variance": inv_variance,
1026:             "payroll_ap_sl_gl_variance": payroll_ap_variance,
1027:             "payroll_gaji_sl_gl_variance": payroll_gaji_variance,
1028:             "payroll_upah_sl_gl_variance": payroll_upah_variance,
1029:             "ap_subledger_sen": sl_ap,
1030:             "ar_subledger_sen": sl_ar,
1031:             "pk_subledger_sen": sl_pk,
1032:             "inv_subledger_sen": sl_inv,
1033:             "payroll_gaji_subledger_sen": sl_payroll_gaji,
1034:             "payroll_upah_subledger_sen": sl_payroll_upah,
1035:             "ap_gl_sen": gl_ap,
1036:             "ar_gl_sen": gl_ar,
1037:             "pk_gl_sen": gl_pk,
1038:             "inv_gl_sen": gl_inv,
1039:             "payroll_gaji_gl_sen": gl_payroll_gaji,
1040:             "payroll_upah_gl_sen": gl_payroll_upah,
1041:             # TASK M-006-4: berkas penyelesaian pajak berstatus Draft.
1042:             "draft_tax_settlements": draft_tax_settlements,
1043:             "staging_bank_statements": len(unreconciled_bs_rows),
1044:             "unhandled_unreconciled_bank": len(unhandled_bs),
1045:             "unhandled_outstanding_kasbon": len(unhandled_kasbon)
1046:         }
1047:     }
1048: 
1049: 
1050: # --- ROUTES ---
1051: 
1052: def _resolve_authorized_period_branch(c, requested_branch_id: Optional[int], user: dict) -> int:
1053:     current_bid = get_current_branch_id(c)
1054:     if requested_branch_id is not None and requested_branch_id != 0 and requested_branch_id != current_bid:
1055:         from core.permissions import is_reserved_role
1056:         if current_bid != get_head_branch_id(c) and not is_reserved_role((user or {}).get("role")):
1057:             raise HTTPException(
1058:                 status_code=403,
1059:                 detail="Otorisasi ditolak. Hanya Kantor Pusat atau role reserved yang dapat mengakses periode cabang lain.",
1060:             )
```

## 4. Bukti Kode `routes/annual_closing_routes.py` (Baris `745-962` Utuh)

```python
 745:                 f"Jurnal Penutup Tahap 2 (Laba/Rugi & Prive ke Modal Pemilik) - Tahun {fy}"
 746:                 if is_pribadi
 747:                 else f"Jurnal Penutup Tahap 2 (Current Year to Retained Earnings) - Tahun {fy}"
 748:             )
 749:             no_dok_2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 750:             closing_jnl_2 = write_journal(c, JournalPayload(
 751:                 created_by=user['username'],
 752:                 tanggal=f"{fy}-12-31",
 753:                 no_dokumen=no_dok_2,
 754:                 keterangan=ket_j2,
 755:                 modul=SystemModule.YEAR_END_CLOSING,
 756:                 source_type="annual_closing_j2",
 757:                 source_kode=_annual_journal_source_kode(c, "annual_closing_j2", ac),
 758:                 lines=jnl_lines_2,
 759:             ))
 760:             disposition_2 = "POSTED"
 761: 
 762:         # ── TAHAP 3: Carry-Forward Saldo Akhir Neraca (BS) ke Saldo Awal Tahun Berikutnya (fy + 1) ──
 763:         _rollover_balance_sheet_to_next_year(
 764:             c,
 765:             fiscal_year=fy,
 766:             branch_id=branch_id,
 767:             closing_kode=ac["kode"],
 768:             actor=user['username'],
 769:             now=now,
 770:         )
 771: 
 772:         # Update record annual closing
 773:         c.execute("""
 774:             UPDATE annual_closings SET 
 775:                 status = 'CLOSED',
 776:                 approved_by = ?,
 777:                 approved_at = ?,
 778:                 closing_journal_1_kode = ?,
 779:                 closing_journal_2_kode = ?,
 780:                 journal_2_disposition = ?,
 781:                 updated_at = ?,
 782:                 updated_by = ?,
 783:                 version = version + 1
 784:             WHERE kode = ? AND branch_id = ?
 785:         """, (
 786:             user['username'], now, closing_jnl_1, closing_jnl_2, disposition_2,
 787:             now, user['username'], ac["kode"], branch_id
 788:         ))
 789: 
 790:         return {
 791:             "status": "success",
 792:             "message": f"Tutup buku tahun {fy} berhasil disetujui (CLOSED).",
 793:             "closing_journal_1": closing_jnl_1,
 794:             "closing_journal_2": closing_jnl_2,
 795:             "disposition_2": disposition_2,
 796:             "net_pl_sen": net_pl_sen
 797:         }
 798: 
 799: 
 800: @router.post("/{fiscal_year}/reopen-request", dependencies=[Depends(require_permission("annual_reopen_request"))])
 801: def request_annual_reopen(fiscal_year: int, payload: AnnualClosingReopenRequest, user: dict = Depends(get_current_user)):
 802:     """Pengajuan Buka Kembali (Reopen) Tutup Buku Tahunan."""
 803:     now = get_current_time_str()
 804:     fy = fiscal_year
 805: 
 806:     with db() as c:
 807:         branch_id = get_current_branch_id(c)
 808:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 809:         ac = row(c.execute(
 810:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 811:             (fy, branch_id)
 812:         ).fetchone())
 813:         if not ac:
 814:             raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
 815:         if ac["status"] != "CLOSED":
 816:             raise HTTPException(400, f"Reopen hanya bisa diajukan untuk tahun berstatus CLOSED. Status saat ini: {ac['status']}")
 817: 
 818:         # Validasi: Tidak boleh reopen jika tahun berikutnya sudah ada yang berstatus CLOSED
 819:         next_closed = c.execute("""
 820:             SELECT COUNT(*) FROM annual_closings 
 821:             WHERE fiscal_year > ? AND branch_id = ? AND status = 'CLOSED'
 822:         """, (fy, branch_id)).fetchone_raw()[0]
 823:         if next_closed > 0:
 824:             raise HTTPException(400, "Integritas Ditolak: Anda harus me-reopen tahun fiskal yang lebih baru terlebih dahulu.")
 825: 
 826:         c.execute("""
 827:             UPDATE annual_closings SET 
 828:                 status = 'REOPEN_PENDING_APPROVAL',
 829:                 reopen_requested_by = ?,
 830:                 reopen_requested_at = ?,
 831:                 reopen_reason = ?,
 832:                 reopen_evidence = ?,
 833:                 updated_at = ?,
 834:                 updated_by = ?,
 835:                 version = version + 1
 836:             WHERE kode = ? AND branch_id = ?
 837:         """, (
 838:             user['username'], now, payload.reopen_reason, payload.reopen_evidence,
 839:             now, user['username'], ac["kode"], branch_id
 840:         ))
 841: 
 842:         return {
 843:             "status": "success",
 844:             "message": f"Pengajuan reopen tahun {fy} berhasil diajukan (REOPEN_PENDING_APPROVAL)."
 845:         }
 846: 
 847: 
 848: @router.post("/{fiscal_year}/reopen-approve", dependencies=[Depends(require_annual_reopen_approval())])
 849: def approve_annual_reopen(fiscal_year: int, user: dict = Depends(get_current_user)):
 850:     """
 851:     Menyetujui Reopen & Menulis Jurnal Pembalik (Append-only Reversal) (F07).
 852:     """
 853:     now = get_current_time_str()
 854:     fy = fiscal_year
 855: 
 856:     with db() as c:
 857:         branch_id = get_current_branch_id(c)
 858:         c.lock_transaction_key(f"annual-closing:{branch_id}:{fy}")
 859:         ac = row(c.execute(
 860:             "SELECT * FROM annual_closings WHERE fiscal_year = ? AND branch_id = ?",
 861:             (fy, branch_id)
 862:         ).fetchone())
 863:         if not ac:
 864:             raise HTTPException(404, f"Data tutup buku tahun {fy} tidak ditemukan.")
 865:         if ac["status"] != "REOPEN_PENDING_APPROVAL":
 866:             raise HTTPException(400, f"Reopen tidak dapat disetujui. Status saat ini: {ac['status']}")
 867: 
 868:         # Dual Approval: Requester != Approver
 869:         if ac.get("reopen_requested_by") == user["username"]:
 870:             raise HTTPException(403, "Dual Approval Ditolak: Pemohon reopen tidak boleh menyetujui approvalnya sendiri.")
 871: 
 872:         reversal_jnl_2 = None
 873:         reversal_jnl_1 = None
 874: 
 875:         # 1. Pembalik Jurnal 2 (Jika Jurnal 2 ada)
 876:         if ac.get("closing_journal_2_kode"):
 877:             j2_lines = rows(c.execute(
 878:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
 879:                 (ac["closing_journal_2_kode"],)
 880:             ).fetchall())
 881:             rev_lines_2 = [
 882:                 JournalLine(
 883:                     coa_kode=l["coa_kode"],
 884:                     debit=from_sen(l["kredit"]),
 885:                     kredit=from_sen(l["debit"]),
 886:                     keterangan=f"Reversal Penutup Tahap 2 - {fy}"
 887:                 )
 888:                 for l in j2_lines
 889:             ]
 890:             no_dok_rev2 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 891:             reversal_jnl_2 = write_journal(c, JournalPayload(
 892:                 created_by=user['username'],
 893:                 tanggal=f"{fy}-12-31",
 894:                 no_dokumen=no_dok_rev2,
 895:                 keterangan=f"Jurnal Pembalik Tahap 2 (Reopen Closing) - Tahun {fy}",
 896:                 modul=SystemModule.YEAR_END_CLOSING,
 897:                 source_type="annual_closing_reversal_j2",
 898:                 source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j2", ac),
 899:                 reversal_of_kode=ac.get("closing_journal_2_kode") or "",
 900:                 lines=rev_lines_2
 901:             ))
 902: 
 903:         # 2. Pembalik Jurnal 1 (Jika Jurnal 1 ada)
 904:         if ac.get("closing_journal_1_kode"):
 905:             j1_lines = rows(c.execute(
 906:                 "SELECT * FROM journal_lines WHERE header_kode = ?",
 907:                 (ac["closing_journal_1_kode"],)
 908:             ).fetchall())
 909:             rev_lines_1 = [
 910:                 JournalLine(
 911:                     coa_kode=l["coa_kode"],
 912:                     debit=from_sen(l["kredit"]),
 913:                     kredit=from_sen(l["debit"]),
 914:                     keterangan=f"Reversal Penutup Tahap 1 - {fy}"
 915:                 )
 916:                 for l in j1_lines
 917:             ]
 918:             no_dok_rev1 = generate_kode(c, 'journal', transaction_date=f"{fy}-12-31")
 919:             reversal_jnl_1 = write_journal(c, JournalPayload(
 920:                 created_by=user['username'],
 921:                 tanggal=f"{fy}-12-31",
 922:                 no_dokumen=no_dok_rev1,
 923:                 keterangan=f"Jurnal Pembalik Tahap 1 (Reopen Closing) - Tahun {fy}",
 924:                 modul=SystemModule.YEAR_END_CLOSING,
 925:                 source_type="annual_closing_reversal_j1",
 926:                 source_kode=_annual_journal_source_kode(c, "annual_closing_reversal_j1", ac),
 927:                 reversal_of_kode=ac.get("closing_journal_1_kode") or "",
 928:                 lines=rev_lines_1
 929:             ))
 930: 
 931:         # 2b. Kembalikan (nolkan) carry-forward saldo_awal pada tahun (fy + 1)
 932:         _revert_next_year_rollover(
 933:             c,
 934:             fiscal_year=fy,
 935:             branch_id=branch_id,
 936:             actor=user['username'],
 937:             now=now,
 938:         )
 939: 
 940:         # 3. Update status annual_closings menjadi REOPENED
 941:         c.execute("""
 942:             UPDATE annual_closings SET 
 943:                 status = 'REOPENED',
 944:                 reopen_approved_by = ?,
 945:                 reopen_approved_at = ?,
 946:                 reversal_journal_2_kode = ?,
 947:                 reversal_journal_1_kode = ?,
 948:                 updated_at = ?,
 949:                 updated_by = ?,
 950:                 version = version + 1
 951:             WHERE kode = ? AND branch_id = ?
 952:         """, (
 953:             user['username'], now, reversal_jnl_2, reversal_jnl_1,
 954:             now, user['username'], ac["kode"], branch_id
 955:         ))
 956: 
 957:         return {
 958:             "status": "success",
 959:             "message": f"Tutup buku tahun {fy} berhasil di-reopen (REOPENED).",
 960:             "reversal_journal_1": reversal_jnl_1,
 961:             "reversal_journal_2": reversal_jnl_2
 962:         }
```

## 5. Bukti Kode `core/reconciliation_service.py` (Eligibility & Book Balance Queries)

### 5.1 `_get_eligible_journal_line` (`795-820`)

```python
 795:         try:
 796:             line_id = int(statement["link_02"])
 797:         except (TypeError, ValueError):
 798:             return None
 799:         line_sql = " AND jl.id=?"
 800:         params.append(line_id)
 801:     elif statement["ref_module"] != "journal":
 802:         reference_sql = "jh.source_kode=?"
 803:     candidates = c.execute(
 804:         "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,jh.modul,"
 805:         "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan "
 806:         "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 807:         f"WHERE jl.coa_kode=? AND {amount_column}=? "
 808:         "AND jl.branch_id=? AND jh.branch_id=? AND jh.is_void=0 AND jh.is_active=1 "
 809:         f"AND {reference_sql}{line_sql} ORDER BY jh.tanggal,jh.kode,jl.id LIMIT 2",
 810:         tuple(params),
 811:     ).fetchall()
 812:     return candidates[0] if len(candidates) == 1 else None
 813: 
 814: 
 815: def finalize_bank_reconciliation(
 816:     *,
 817:     account_id: int,
 818:     periode: str,
 819:     prepared_by: str,
 820:     approved_by: str,
```

### 5.2 `finalize_bank_reconciliation` (`865-905`)

```python
 865:             int(first_statement["nominal"]) if first_statement["arah"] == "CR" else -int(first_statement["nominal"])
 866:         )
 867:         bank_closing = int(last_statement["saldo_setelah"])
 868: 
 869:         opening_row = c.execute(
 870:             "SELECT debit,kredit FROM saldo_awal WHERE branch_id=? AND coa_kode=? AND periode=?",
 871:             (branch_id, account["coa_kode"], period[:4]),
 872:         ).fetchone()
 873:         book_opening = (
 874:             int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
 875:         )
 876:         prior = c.execute(
 877:             "SELECT COALESCE(SUM(jl.debit-jl.kredit),0) AS mutation "
 878:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 879:             "WHERE jl.coa_kode=? AND jl.branch_id=? AND jh.branch_id=? "
 880:             "AND jh.is_void=0 AND jh.is_active=1 "
 881:             "AND COALESCE(jh.void_at,'')='' AND COALESCE(jh.reversal_of_kode,'')='' "
 882:             "AND jh.tanggal>=? AND jh.tanggal<?",
 883:             (account["coa_kode"], branch_id, branch_id, f"{period[:4]}-01-01", period_start),
 884:         ).fetchone()
 885:         book_opening += int(prior["mutation"] or 0)
 886:         book_rows = c.execute(
 887:             "SELECT jh.kode AS journal_kode,jl.id AS journal_line_id,jh.tanggal,"
 888:             "COALESCE(NULLIF(jl.keterangan,''),jh.keterangan) AS keterangan,jl.debit,jl.kredit "
 889:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 890:             "WHERE jl.coa_kode=? AND jl.branch_id=? AND jh.branch_id=? "
 891:             "AND jh.is_void=0 AND jh.is_active=1 "
 892:             "AND COALESCE(jh.void_at,'')='' AND COALESCE(jh.reversal_of_kode,'')='' "
 893:             "AND jh.tanggal>=? AND jh.tanggal<? "
 894:             "AND (jl.debit<>0 OR jl.kredit<>0) ORDER BY jh.tanggal,jh.created_at,jh.kode,jl.id",
 895:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
 896:         ).fetchall()
 897:         book_closing = book_opening + sum(int(row["debit"]) - int(row["kredit"]) for row in book_rows)
 898: 
 899:         matched_book_keys: set[tuple[str, int]] = set()
 900:         snapshot_lines: list[dict[str, Any]] = []
 901:         for statement in statements:
 902:             resolved = _resolve_statement_journal_line(
 903:                 c, statement, coa_kode=account["coa_kode"], branch_id=branch_id
 904:             )
 905:             in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
```

### 5.3 `get_reconciliation_report` (`1260-1305`)

```python
1260:                 int(first_st["nominal"]) if first_st["arah"] == "CR" else -int(first_st["nominal"])
1261:             )
1262:             bank_closing = int(last_st["saldo_setelah"])
1263:         else:
1264:             bank_opening = 0
1265:             bank_closing = 0
1266: 
1267:         opening_row = c.execute(
1268:             "SELECT debit, kredit FROM saldo_awal WHERE branch_id = ? AND coa_kode = ? AND periode = ?",
1269:             (branch_id, account["coa_kode"], period[:4]),
1270:         ).fetchone()
1271:         book_opening = int(opening_row["debit"]) - int(opening_row["kredit"]) if opening_row else 0
1272: 
1273:         prior = c.execute(
1274:             "SELECT COALESCE(SUM(jl.debit-jl.kredit), 0) AS mutation "
1275:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1276:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1277:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1278:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1279:             "AND jh.tanggal >= ? AND jh.tanggal < ?",
1280:             (account["coa_kode"], branch_id, branch_id, f"{period[:4]}-01-01", period_start),
1281:         ).fetchone()
1282:         book_opening += int(prior["mutation"] or 0)
1283: 
1284:         book_rows = c.execute(
1285:             "SELECT jh.kode AS journal_kode, jl.id AS journal_line_id, jh.tanggal, jh.modul, "
1286:             "COALESCE(NULLIF(jl.keterangan,''), jh.keterangan) AS keterangan, jl.debit, jl.kredit "
1287:             "FROM journal_lines jl JOIN journal_header jh ON jh.kode = jl.header_kode "
1288:             "WHERE jl.coa_kode = ? AND jl.branch_id = ? AND jh.branch_id = ? "
1289:             "AND jh.is_void = 0 AND jh.is_active = 1 "
1290:             "AND COALESCE(jh.void_at, '') = '' AND COALESCE(jh.reversal_of_kode, '') = '' "
1291:             "AND jh.tanggal >= ? AND jh.tanggal < ? "
1292:             "AND (jl.debit <> 0 OR jl.kredit <> 0) "
1293:             "ORDER BY jh.tanggal, jh.created_at, jh.kode, jl.id",
1294:             (account["coa_kode"], branch_id, branch_id, period_start, next_period_start),
1295:         ).fetchall()
1296:         book_closing = book_opening + sum(int(r["debit"]) - int(r["kredit"]) for r in book_rows)
1297: 
1298:         matched_book_keys: set[tuple[str, int]] = set()
1299:         line_counter = 0
1300: 
1301:         for st in statements:
1302:             line_counter += 1
1303:             resolved = _resolve_statement_journal_line(c, st, coa_kode=account["coa_kode"], branch_id=branch_id)
1304:             in_period = resolved and period_start <= resolved["tanggal"] < next_period_start
1305:             line_type = "MATCHED" if in_period else "BANK_TIMING"
```

## 6. Bukti Scan Portabilitas SQLite Diperbaiki (AST SQL-Strings Only, Termasuk `strftime(` & Nol False Positive Docstring)

### gl_engine/policy.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### gl_engine/reports.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### gl_engine/statements.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/reports_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/report_pdf_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/arus_kas_api.py: 1 temuan
```python
  L 355: ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
```

### routes/saldo_awal_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/dashboard_api.py: 3 temuan
```python
  L 222: "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
  L 228: "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
  L 237: f"SELECT strftime('%m',jh.tanggal) as bln,"
```

### routes/project_cash_absorption_api.py: 52 temuan
```python
  L 108: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 116: f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
  L 119: f" AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
  L 120: f"substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) {cut_op} ?"
  L 137: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 142: "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
  L 145: "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
  L 149: "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
  L 150: "ELSE substr(kw.tanggal, 1, 10) END"
  L 178: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 180: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
  L 184: AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 219: clauses.append("substr(ph.tanggal, 1, 10) >= ?")
  L 222: clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
  L 239: WHEN INSTR(UPPER(COALESCE(jres.keterangan, '')), ': FORFEIT') > 0 THEN 'FORFEIT'
  L 408: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 410: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
  L 414: AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 422: AND substr(ph.tanggal, 1, 10) >= ?
  L 423: AND substr(ph.tanggal, 1, 10) <= ?
  L 431: AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
  L 433: OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) > ?))
  L 434: AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) <= ?)
  L 442: AND jra.branch_id = ph.branch_id AND substr(jra.tanggal, 1, 10) > ?))
  L 445: AND COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk
  L 448: CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) END) > ?))
  L 450: THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10))
  L 451: ELSE substr(kw.tanggal, 1, 10) END) <= ?)
  L 541: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 547: "COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), "
  L 548: "substr(si.tanggal, 1, 10), substr(ph.tanggal, 1, 10))"
  L 557: f"OR (jrev_si.kode IS NOT NULL AND substr(jrev_si.tanggal, 1, 10) {rev_op} ?))"
  L 575: f"AND substr(jra.tanggal, 1, 10) {rev_op} ?)"
  L 581: "THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(kw.tanggal, 1, 10), substr(ph.tanggal, 1, 10)) "
  L 582: "ELSE substr(kw.tanggal, 1, 10) END"
  L 588: "COALESCE((SELECT substr(jrk.tanggal, 1, 10) FROM journal_header jrk "
  L 591: "CASE WHEN COALESCE(kw.void_at, '') <> '' THEN substr(kw.void_at, 1, 10) ELSE NULL END)"
  L 618: "(jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) " + cut_op + " ?) "
  L 657: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 659: jh_app.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01))
  L 663: AND jh_exact.source_kode = (ph.kode || '-' || COALESCE(pl.sales_invoice_kode, pl.link_01) || '-' || CAST(pl.id AS TEXT))
  L 726: WHEN substr(ph.tanggal, 1, 10) >= ? AND substr(ph.tanggal, 1, 10) <= ?
  L 729: OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) > ?)
  L 732: WHEN substr(ph.tanggal, 1, 10) < ?
  L 734: AND substr(jrev.tanggal, 1, 10) >= ? AND substr(jrev.tanggal, 1, 10) <= ?
  L 750: clauses.append("substr(ph.tanggal, 1, 10) >= ?")
  L 753: clauses.append(f"substr(ph.tanggal, 1, 10) {cut_op} ?")
  L 756: f"OR (UPPER(ph.status) = 'VOID' AND jrev.kode IS NOT NULL AND substr(jrev.tanggal, 1, 10) {rev_op} ?))"
  L 832: AND substr(ph.tanggal, 1, 10) <= ?
  L 835: OR (UPPER(ph.status) = 'VOID' AND jrev_po.kode IS NOT NULL AND substr(jrev_po.tanggal, 1, 10) > ?)
  L 852: AND substr(pi.tanggal, 1, 10) <= ?
  L 855: OR (jrev_pi.kode IS NOT NULL AND substr(jrev_pi.tanggal, 1, 10) > ?)
```

### routes/executive_project_cash_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/project_profitability_api.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### routes/period_routes.py: 38 temuan
```python
  L 264: AND substr(tanggal_beli, 1, 10) <= ?
  L 415: AND substr(ph.tanggal, 1, 10) <= ?
  L 426: AND substr(jrev.tanggal, 1, 10) > ?
  L 429: AND substr(pi.tanggal, 1, 10) <= ?
  L 457: jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
  L 459: jh_app.source_kode = (ph.kode || '-' || pl.sales_invoice_kode)
  L 463: AND jh_exact.source_kode = (ph.kode || '-' || pl.sales_invoice_kode || '-' || CAST(pl.id AS TEXT))
  L 477: AND substr(jrev_ph.tanggal, 1, 10) > ?
  L 497: AND substr(jra.tanggal, 1, 10) > ?
  L 500: AND COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10)) <= ?
  L 511: AND substr(jrev.tanggal, 1, 10) > ?
  L 514: AND substr(si.tanggal, 1, 10) <= ?
  L 528: jh_app.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
  L 530: jh_app.source_kode = (ph.kode || '-' || pl.link_01)
  L 534: AND jh_exact.source_kode = (ph.kode || '-' || pl.link_01 || '-' || CAST(pl.id AS TEXT))
  L 549: AND substr(jrev_ph.tanggal, 1, 10) > ?
  L 566: AND substr(jra.tanggal, 1, 10) > ?
  L 571: THEN COALESCE(NULLIF(substr(jh_app.tanggal, 1, 10), ''), substr(ph.tanggal, 1, 10))
  L 572: ELSE substr(ph.tanggal, 1, 10)
  L 585: AND substr(jrev.tanggal, 1, 10) > ?
  L 588: AND substr(kw.tanggal, 1, 10) <= ?
  L 611: AND substr(p.tanggal, 1, 10) <= ?
  L 621: AND substr(jrev.tanggal, 1, 10) > ?
  L 644: AND substr(COALESCE(jh.tanggal, pc_ptj.tanggal, pcl.tanggal_nota), 1, 10) <= ?
  L 651: AND substr(jrev2.tanggal, 1, 10) > ?
  L 663: (jrev.keterangan LIKE '%Cascade void dari induk ' || p.index_id || '%')
  L 664: OR (jrev.keterangan LIKE '%Cascade void refund dari induk ' || p.index_id || '%')
  L 668: AND substr(jh_orig.tanggal, 1, 10) <= ?
  L 669: AND substr(jrev.tanggal, 1, 10) > ?
  L 728: AND substr(mv.tgl_transaksi, 1, 10) <= ?
  L 736: AND substr(jrev.tanggal, 1, 10) > ?
  L 740: OR (jo.source_type = 'purchase_invoices' AND (mv.ref_dokumen = 'PINV-' || jo.source_kode OR mv.ref_dokumen = 'INV-' || jo.source_kode))
  L 741: OR (jo.source_type = 'sales_invoices' AND (mv.ref_dokumen = 'SINV-' || jo.source_kode OR mv.ref_dokumen = 'SI-' || jo.source_kode OR mv.ref_dokumen = 'POS-' || jo.source_kode))
  L 789: AND (? = '' OR substr(h.tanggal, 1, 10) >= ?)
  L 790: AND substr(h.tanggal, 1, 10) <= ?
  L 798: AND substr(jrev_h.tanggal, 1, 10) > ?
  L 824: AND substr(ph.tanggal, 1, 10) <= ?
  L 832: AND substr(jrev_p.tanggal, 1, 10) > ?
```

### routes/annual_closing_routes.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### core/reconciliation_service.py: 3 temuan
```python
  L 125: "AND substr(jh.tanggal, 1, 10) BETWEEN ? AND ? "
  L 253: "WHERE bs.index_id=? AND brh.periode=substr(bs.tanggal,1,7) AND brh.branch_id=?",
  L 277: "AND substr(jh.tanggal,1,10) BETWEEN ? AND ? "
```

### core/journal_service.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### core/utils/__init__.py: 0 temuan
_0 temuan sintaks SQL khusus SQLite._

### core/db_adapter.py: 11 temuan
```python
  L  71: conn.execute(f"PRAGMA key = {_quote_pragma_value(_SQLCIPHER_KEY)}")
  L  72: row = conn.execute("PRAGMA cipher_version").fetchone()
  L  75: "SQLCipher driver imported, but PRAGMA cipher_version returned empty."
  L 107: actual = {row[1] for row in conn.execute(f"PRAGMA table_info({table_name})")}
  L 114: for row in conn.execute("PRAGMA table_info(payroll_pph21_results)")
  L 134: conn.execute("PRAGMA journal_mode=WAL")
  L 135: conn.execute("PRAGMA busy_timeout = 30000")
  L 136: conn.execute("PRAGMA foreign_keys = ON")
  L 169: conn.execute("PRAGMA journal_mode=WAL")
  L 170: conn.execute("PRAGMA busy_timeout = 30000")
  L 171: conn.execute("PRAGMA foreign_keys = ON")
```

## 7. Bukti Pendukung `F-05B-16`, `F-05B-17`, `F-05B-18`, `F-05B-03`, & Operan `F-03B-03`

### 7.1 DB `purchase_invoices` (Evaluasi Operan `F-03B-03`) & Transaksi Ekuitas `transactions_api` (`KMRMB-2609-001`, `KKRMB-2609-005`)

```json
{
  "purchase_invoices": [
    {
      "kode": "NOTA SISWANTO",
      "tanggal": "2026-09-14",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 18000000,
      "total_tax": 0,
      "total": 18000000,
      "status": "LUNAS",
      "is_active": 1
    },
    {
      "kode": "INVRMB-2609-001",
      "tanggal": "2026-09-15",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 12000000,
      "total_tax": 0,
      "total": 12000000,
      "status": "LUNAS",
      "is_active": 1
    },
    {
      "kode": "INVRMB-2609-002",
      "tanggal": "2026-09-15",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 12050000,
      "total_tax": 0,
      "total": 12050000,
      "status": "OUTSTANDING",
      "is_active": 1
    },
    {
      "kode": "INVRMB-2610-001",
      "tanggal": "2026-10-08",
      "cost_center": "PRYRMB-GLC001",
      "total_before_tax": 4000000,
      "total_tax": 0,
      "total": 4000000,
      "status": "LUNAS",
      "is_active": 1
    }
  ],
  "equity_transactions_api": [
    {
      "kode": "KMRMB-2609-001",
      "tanggal": "2026-09-01",
      "modul": "KM",
      "source_type": "transactions_api",
      "source_kode": "KMRMB-2609-001",
      "jh_ket": "SALDO AWAL BANK 127 ",
      "coa_kode": "1110010",
      "coa_nama": "Bank Operasional 1270290350",
      "report_type": "BS",
      "debit": 8333354,
      "kredit": 0,
      "keterangan": "saldo awal bank per sept"
    },
    {
      "kode": "KMRMB-2609-001",
      "tanggal": "2026-09-01",
      "modul": "KM",
      "source_type": "transactions_api",
      "source_kode": "KMRMB-2609-001",
      "jh_ket": "SALDO AWAL BANK 127 ",
      "coa_kode": "3300010",
      "coa_nama": "Modal Pemilik",
      "report_type": "BS",
      "debit": 0,
      "kredit": 8333354,
      "keterangan": "saldo awal bank per sept"
    },
    {
      "kode": "KKRMB-2609-005",
      "tanggal": "2026-09-13",
      "modul": "KK",
      "source_type": "transactions_api",
      "source_kode": "KKRMB-2609-005",
      "jh_ket": "PRIVE RUSTAM",
      "coa_kode": "3310010",
      "coa_nama": "PRIVE CASH",
      "report_type": "BS",
      "debit": 150000000,
      "kredit": 0,
      "keterangan": "keperluan pribadi"
    },
    {
      "kode": "KKRMB-2609-005",
      "tanggal": "2026-09-13",
      "modul": "KK",
      "source_type": "transactions_api",
      "source_kode": "KKRMB-2609-005",
      "jh_ket": "PRIVE RUSTAM",
      "coa_kode": "1110010",
      "coa_nama": "Bank Operasional 1270290350",
      "report_type": "BS",
      "debit": 0,
      "kredit": 150000000,
      "keterangan": "keperluan pribadi"
    }
  ]
}
```

### 7.2 Kode `routes/dashboard_api.py` (`76-84, 220-255` — `F-05B-16` & `strftime`)

```python
  75: 
  76:         jh_filter = build_report_filter(
  77:             "journal_header",
  78:             branch_id=branch_id,
  79:             start_date=year_start,
  80:             end_date=year_end,
  81:             alias="jh",
  82:         )
  83:         jh_params = list(jh_filter.params)
  84: 
  85:         # Pendapatan tahun berjalan (kebal jurnal penutup tahunan annual_closing%)
  86:         rev_val = _scalar(c,
# ...
 220: 
 221:         cnt_val = _scalar(c,
 222:             "SELECT COUNT(*) FROM journal_header WHERE strftime('%Y',tanggal)=? AND is_void=0 AND is_active=1 "
 223:             "AND COALESCE(source_type, '') NOT LIKE 'annual_closing%' AND branch_id=?",
 224:             (year, branch_id)
 225:         )
 226: 
 227:         recent = rows(c.execute(
 228:             "SELECT * FROM journal_header WHERE branch_id=? AND strftime('%Y',tanggal)=? "
 229:             "AND is_void=0 AND is_active=1 ORDER BY created_at DESC, kode DESC LIMIT 8",
 230:             (branch_id, year)
 231:         ).fetchall())
 232: 
 233:         # Monthly trend (kebal jurnal penutup tahunan annual_closing%)
 234:         pend_case  = ' OR '.join(f"cat.kode=?" for _ in pend_kodes) if pend_kodes else '1=0'
 235:         beban_case = ' OR '.join(f"cat.kode=?" for _ in beban_kodes) if beban_kodes else '1=0'
 236:         monthly_raw = rows(c.execute(
 237:             f"SELECT strftime('%m',jh.tanggal) as bln,"
 238:             f"COALESCE(SUM(CASE WHEN ({pend_case})  THEN (jl.kredit - jl.debit) ELSE 0 END),0) as pendapatan,"
 239:             f"COALESCE(SUM(CASE WHEN ({beban_case}) THEN (jl.debit - jl.kredit)  ELSE 0 END),0) as beban "
 240:             f"FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode "
 241:             f"JOIN coa ON coa.kode=jl.coa_kode "
 242:             f"JOIN coa_categories cat ON cat.id=coa.category_id "
 243:             f"WHERE {jh_filter.sql} AND COALESCE(jh.source_type, '') NOT LIKE 'annual_closing%' AND jl.branch_id=? "
 244:             f"GROUP BY bln ORDER BY bln",
 245:             pend_kodes + beban_kodes + jh_params + [branch_id]
 246:         ).fetchall())
 247: 
 248:         monthly = []
 249:         for m in monthly_raw:
 250:             m['pendapatan'] = to_money(m['pendapatan'])
 251:             m['beban']      = to_money(m['beban'])
 252:             monthly.append(m)
 253: 
 254:         return {
 255:             "revenue": rev, "expenses": exp, "net_income": rev - exp,
```

### 7.3 Kode `routes/arus_kas_api.py` (`37-117` & `352-362` — `F-05B-17` & `F-05B-18`)

```python
  37: OPERASIONAL_SOURCES = {
  38:     # Penerimaan dari pelanggan
  39:     "payment_in_header",    # Sales payment in (kas masuk)
  40:     "sales_payment",
  41:     "sales_invoice",
  42:     # Pembayaran ke vendor/supplier
  43:     "payment_out_header",   # Purchase payment out (kas keluar)
  44:     "purchase_payment",
  45:     "purchase_invoice",
  46:     # Payroll & tenaga kerja
  47:     "payroll",
  48:     "payroll_payment",
  49:     "payroll_gaji",
  50:     "payroll_upah",
  51:     "payroll_weekly",
  52:     "upah_lapangan",
  53:     "gaji_kantor",
  54:     "gaji_mingguan",
  55:     "labor_payment",
  56:     # Kas kecil
  57:     "petty_cash",
  58:     "kas_kecil",
  59:     "petty_cash_replenishment",
  60:     "petty_cash_usage",
  61:     # Kasbon karyawan
  62:     "kasbon",
  63:     "kasbon_payment",
  64:     "kasbon_settlement",
  65:     # Pajak operasional
  66:     "tax_payment",
  67:     "tax_settlement",
  68:     "ppn_payment",
  69:     "pph_payment",
  70:     # Kas masuk/keluar manual via modul transaksi
  71:     "kas_masuk",
  72:     "kas_keluar",
  73:     "bank_transfer_internal",   # transfer antar rekening = netral, masuk operasional
  74:     # Mutasi persediaan barang merupakan aktivitas operasi (PSAK 2)
  75:     "inventory_adjustment",
  76:     "stocktake",
  77: }
  78: 
  79: INVESTASI_SOURCES = {
  80:     # Pembelian / pelepasan aset tetap
  81:     "fixed_asset",
  82:     "fixed_asset_purchase",
  83:     "fixed_asset_disposal",
  84:     "disposal",
  85:     "fixed_asset_depreciation",
  86:     "depreciation",
  87:     "aset_tetap",
  88: }
  89: 
  90: PENDANAAN_SOURCES = {
  91:     # Pinjaman & modal
  92:     "loan_receipt",
  93:     "loan_payment",
  94:     "capital_injection",
  95:     "dividend_payment",
  96:     "equity_withdrawal",
  97:     "owner_withdrawal",
  98: }
  99: 
 100: # source_type yang tidak termasuk kategori mana pun → "Lain-Lain Operasional"
 101: # (jurnal manual, annual_closing, dll.)
 102: 
 103: 
 104: def _classify_source(source_type: str) -> str:
 105:     """Klasifikasikan source_type ke seksi arus kas."""
 106:     if not source_type:
 107:         return "operasional"
 108:     st = source_type.lower()
 109:     if st in INVESTASI_SOURCES:
 110:         return "investasi"
 111:     if st in PENDANAAN_SOURCES:
 112:         return "pendanaan"
 113:     # annual closing tidak masuk arus kas (sudah termasuk di retained earnings)
 114:     if "closing" in st or "tutup_buku" in st:
 115:         return "exclude"
 116:     return "operasional"
 117: 
```

```python
 352:     # 1. Rekening Bank Resmi
 353:     bank_coas = rows(c.execute("""
 354:         SELECT ba.coa_kode, c.nama AS coa_nama, 'bank' AS tipe,
 355:                ba.bank_nama || ' - ' || ba.no_rekening AS keterangan
 356:         FROM bank_accounts ba
 357:         JOIN coa c ON c.kode = ba.coa_kode
 358:         WHERE ba.is_active = 1
 359:     """).fetchall())
 360: 
 361:     all_coas = {r["coa_kode"]: r for r in bank_coas}
 362: 
```

### 7.4 Kode `gl_engine/reports.py` (`103-149, 382-387` — Inkonsistensi `YYYY-MM` vs `YYYY-01`) & Rumus `F-03B-03` (`project_cash_absorption_api.py:1096-1106`, `executive_project_cash_api.py:508-512`)

```python
 103:     LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
 104:     LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
 105:     LEFT JOIN m ON m.coa_kode=c.kode
 106:     LEFT JOIN p ON p.coa_kode=c.kode
 107:     WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0 OR COALESCE(p.pd,0)!=0 OR COALESCE(p.pk,0)!=0)
 108:     ORDER BY c.kode"""
 109: 
 110:         # Saldo pembuka tahunan YYYY (Opsi A) sebagai sumber utama, fallback ke format YYYY-MM / YYYY-01
 111:         sa_periode = f"{year}-{int(month):02d}"
 112:         # params: month_filter (m), branch_id (m), prior_filter (p), branch_id (p), sa_year, branch_id, sa_mon, branch_id
 113:         params = (
 114:             month_filter.params + (branch_id,)
 115:             + prior_filter.params + (branch_id,)
 116:             + (str(year), branch_id, sa_periode, branch_id)
 117:         )
 118:     else:
 119:         # Annual view: no p CTE — output is byte-identical to pre-fix (invariant).
 120:         sql = f"""
 121:     WITH m AS (
 122:         SELECT jl.coa_kode,
 123:                COALESCE(SUM(jl.debit),0)  AS md,
 124:                COALESCE(SUM(jl.kredit),0) AS mk
 125:         FROM journal_lines jl JOIN journal_header jh ON jh.kode=jl.header_kode
 126:         WHERE {journal_filter.sql} AND jl.branch_id = ?{closing_filter}
 127:         GROUP BY jl.coa_kode)
 128:     SELECT c.kode, c.nama, c.category_id,
 129:            cat.kode   AS kategori_kode,
 130:            cat.nama   AS kategori_nama,
 131:            cat.normal_balance,
 132:            cat.report_type,
 133:            COALESCE(sa_year.debit, sa_mon.debit, 0)   AS sa_debit,
 134:            COALESCE(sa_year.kredit, sa_mon.kredit, 0) AS sa_kredit,
 135:            COALESCE(m.md,0)     AS mutasi_debit,
 136:            COALESCE(m.mk,0)     AS mutasi_kredit,
 137:            0                    AS prior_dr,
 138:            0                    AS prior_cr
 139:     FROM coa c
 140:     JOIN coa_categories cat ON cat.id = c.category_id
 141:     LEFT JOIN saldo_awal sa_year ON sa_year.coa_kode=c.kode AND sa_year.periode=? AND sa_year.branch_id=?
 142:     LEFT JOIN saldo_awal sa_mon  ON sa_mon.coa_kode=c.kode  AND sa_mon.periode=?  AND sa_mon.branch_id=?
 143:     LEFT JOIN m ON m.coa_kode=c.kode
 144:     WHERE (COALESCE(sa_year.debit, sa_mon.debit, 0)!=0 OR COALESCE(sa_year.kredit, sa_mon.kredit, 0)!=0 OR COALESCE(m.md,0)!=0 OR COALESCE(m.mk,0)!=0)
 145:     ORDER BY c.kode"""
 146: 
 147:         sa_periode = f"{year}-01"
 148:         params = journal_filter.params + (branch_id, str(year), branch_id, sa_periode, branch_id)
 149: 
```

```python
 382:     opening_row = c.execute(
 383:         "SELECT debit,kredit FROM saldo_awal "
 384:         "WHERE branch_id=? AND coa_kode=? AND (periode=? OR periode=?) "
 385:         "ORDER BY CASE WHEN periode=? THEN 1 ELSE 2 END LIMIT 1",
 386:         (branch_id, coa_kode, str(year), f"{year}-01", str(year)),
 387:     ).fetchone()
```

```python
1096:             # ── 3. Tagihan Vendor Tempo (Unpaid AP — termasuk multi-proyek per baris) ─
1097:             unpaid_ap_sen = unpaid_ap_by_project.get(cc_kode, 0)
1098:             
1099:             # ── 4. Kalkulasi Sisa Kas & Penyerapan ─────────────────────────────────
1100:             kas_keluar_riil_sen = max(0, total_incurred_sen - unpaid_ap_sen)
1101:             sisa_kas_bebas_sen = kas_masuk_sen - total_incurred_sen
1102:             sisa_kas_murni_sen = kas_masuk_sen - kas_keluar_riil_sen
1103:             
1104:             penyerapan_incurred = (total_incurred_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
1105:             penyerapan_murni = (kas_keluar_riil_sen / kas_masuk_sen) if kas_masuk_sen > 0 else 0
1106:             
```

```python
 508:             # Sisa Kas Bebas (unpaid_ap adalah saldo AP kumulatif s/d end_date)
 509:             kas_keluar_riil_sen = max(0, (prior_direct + curr_direct) - p["unpaid_ap_sen"])
 510:             sisa_kas_bebas_sen = saldo_nett_sen
 511:             sisa_kas_murni_sen = saldo_nett_sen + p["unpaid_ap_sen"]
 512:             is_deficit = (sisa_kas_bebas_sen < 0)
```

