# MANUAL BOOK TEKNIS — BAB C-12: BLOK BNK (PERBANKAN & KAS)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18 | 41 endpoint
*Sumber: `banking/routes/bank_api_router.py` (3 prefix, 20 EP), `routes/bank_account_api.py` (6 EP), `routes/petty_cash_api.py` (15 EP), `core/reconciliation_service.py`. Catatan: file `.py` lain di paket `banking/` terverifikasi 0 baris (shell saja); logika ada di router + core.*

## C-12.0 — Identitas
| Router | Prefix | module_key |
|---|---|---|
| `bank_router` | `/api/bank` | `bank` |
| `bank_lines_router` | `/api/bank-lines` | `bank` |
| `banking_router` | `/api/banking` | `bank` |
| `bank_account_api` | `/bank/accounts…` | `bank` |
| `petty_cash_api` | `/api/petty-cash…` | `kasbon` (menempel modul kasbon — OBS-T2) |

## C-12.1 — Endpoint bank_api_router (20 EP, prefix `/api/bank` kecuali ditulis lain)
| Method | Path | Fungsi |
|---|---|---|
| POST | `/import-csv/{account_kode}` | Impor CSV mutasi rekening → staging `bank_statements` (nomor `BSL-YYMM-###` di `index_id`) |
| GET | `/statements` / `/statements/{stmt_index_id}` | Daftar/detail baris staging |
| PUT | `/statements/{stmt_index_id}` | Sunting baris staging |
| POST / DELETE | `/statements/{stmt_index_id}/split` | Pecah/gabung baris staging |
| POST | `/statements/post` | **Posting** baris staging → jurnal resmi (via `write_journal`, COA rekening via `resolve_bank_coa`) |
| POST | `/statements/recall` | Tarik kembali posting → status staging |
| GET | `/export-delegate` / POST `/import-delegate` | Jalur sinkronisasi offline (perangkat cabang) |
| GET | `/statements/export-full` / `/stats` / `/import-logs` | Ekspor penuh, statistik, log impor (kolom: Waktu, Rekening, File, Baris Baru, Dilewati, Total Baris) |
| GET | `/reconciliations` | Daftar rekonsiliasi |
| POST | `/reconciliations/finalize` | Finalisasi rekonsiliasi (`BRC-YYMM-####`) |
| GET | `/reconciliations/{kode}/statement-preview` + POST `/statement-print` | Cetak laporan rekonsiliasi |
| GET | `/lines/unreconciled` (`/api/bank-lines`) | Baris belum cocok |
| GET | `/lines/{bank_line_kode}/candidates` | Kandidat pasangan otomatis |
| POST | `/lines/match` | Cocokkan baris ↔ jurnal |

## C-12.2 — bank_account_api (6 EP)
GET/POST `/bank/accounts`; POST `/bank/accounts/with-coa` (buat rekening + COA
sekaligus); PUT `/bank/accounts/{kode}`; DELETE (nonaktifkan); PUT
`/{kode}/reactivate`. Prefix `BNK-AAA###`.

## C-12.3 — petty_cash_api (15 EP)
| Method | Path | Fungsi |
|---|---|---|
| GET | `/summary`, `/entity-ledger`, `/ledger/{target_type}/{target_id}/export`, GET `""` | Ringkasan, kartu per pemegang, ekspor, daftar |
| GET/POST | `/{index_id}/funding-voucher-preview` / `-print` | Voucher pendanaan (`KKC-YYMM-###`) |
| GET/POST | `/{index_id}/expense-slip-preview` / `-print` | Slip pengeluaran |
| POST | `""` / PUT `/{index_id}` / DELETE `/{index_id}` | CRUD kas kecil |
| POST | `/{index_id}/disburse` | Pencairan (dual control) |
| POST | `/pertanggungjawaban` | Pertanggungjawaban pemakaian |
| POST | `/{index_id}/konversi-kasbon` | Konversi sisa → kasbon resmi |
| POST | `/refund-global` | Pengembalian dana |

## C-12.4 — Invariant
1. **Dual control teruji**: `test_maker_cannot_disburse_but_checker_records_posting_identity` — pembuat tidak bisa mencairkan; identitas pencair terekam.
2. `test_pending_and_void_do_not_pollute_ledger_or_csv` — status PENDING/VOID tidak bocor ke ledger/CSV; PENDING/OUTSTANDING memblokir tutup buku.
3. `test_bank_statement_source_is_claimed_only_at_disbursement` — sumber dana bank baru "diklaim" saat disburse; `test_invalid_source_is_rejected…` — COA sumber tidak valid ditolak (400).
4. Staging→posting→recall bersifat siklus; posting menulis jurnal lewat satu pintu (`write_journal`).

## C-12.5 — Bukti test
`test_petty_cash_dual_control.py` (288L), `test_petty_cash_daily_register.py`,
`test_petty_cash_expense_slip.py`, `test_petty_cash_funding_voucher.py`,
`test_remediate_kas_kecil_payment_method.py`, `tools/remediate_…` (CLI).
