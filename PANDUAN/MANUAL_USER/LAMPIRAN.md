## LAMPIRAN L1 — GLOSARIUM
| Istilah | Arti |
|---|---|
| COA | Chart of Accounts — daftar akun/keranjang uang berhierarki; akun induk hanya pengelompok, hanya akun detail (leaf) bisa ditransaksikan |
| Sub-ledger / Buku Pembantu | Rincian pihak yang menempel pada jurnal: customer (piutang), vendor (hutang), personil (kasbon), proyek (cost center) |
| Zero-sum / Balance | Total Debit = Total Kredit; toleransi nol absolut |
| Pipa uang (sen) | Semua nominal disimpan satuan sen (integer) — tanpa selisih desimal |
| Staging | Baris mutasi bank hasil impor yang BELUM menjadi jurnal |
| Posting | Mengaktifkan staging/draft menjadi transaksi resmi berjurnal |
| Void | Pembatalan resmi dengan dokumen pembalik `REV-`; tidak ada hapus fisik |
| Period Lock / Tutup Buku | Penguncian bulan pembukuan; semua modul otomatis menolak backdate |
| Exception (Tutup Buku) | Izin terkendali menutup periode walau ada selisih (hanya: bank belum rekonsiliasi / kasbon outstanding) |
| Dual Control | Pembuat dokumen ≠ pencair (kas kecil); identitas pelaku terekam |
| FIFO | Barang keluar memakai lot tertua dulu → HPP mengikuti lot tertua |
| Node | Identitas komputer: PUSAT (GLOBAL) atau CABANG (LOCAL) + kode cabang |
| Saldo Mengambang | Dana kas kecil masih di tangan pemegang (belum dipertanggungjawabkan) |
| Template Peran | Matriks izin bernama (lihat/ubah/hapus/posting/void per modul) yang dipakai user |
| THP | Take Home Pay — total bersih yang dibayar |

## LAMPIRAN L2 — RUJUKAN TEST (bukti perilaku)
Buku ini bersandar pada test suite berikut (semua ada di `tests/`):
`test_menu_module_map` · `test_role_templates` · `test_sidebar_contract` ·
`test_journal_subledger_validation` · `test_journal_voucher_print` ·
`test_po_invoice_match` · `test_purchase_payment_controls` ·
`test_purchase_nota_fisik` · `test_purchase_ap_voucher_register` ·
`test_purchase_disbursement_slip` · `test_purchase_valuation_wiring` ·
`test_purchase_project_inventory_flow` · `test_sales_invoice_void_cascade` ·
`test_sales_payment_input_integrity` · `test_official_sales_receipt` ·
`test_ws4_customer_dp` · `test_petty_cash_dual_control` ·
`test_petty_cash_daily_register` · `test_petty_cash_expense_slip` ·
`test_petty_cash_funding_voucher` · `test_kasbon_lifecycle` ·
`test_payroll_payment_integrity` · `test_payroll_report_outputs` ·
`test_no_negative_inventory` · `test_project_material_return` ·
`test_profit_loss_contract` · `test_tax_report_contract` ·
`test_report_policy` · `test_saldo_awal_money_contract` ·
`test_saldo_awal_cross_cutting_contract` · `test_wizard_handover` ·
`test_tutup_buku_ui_auth` · `test_phase6`.

## LAMPIRAN L3 — PETA KODE MENU ↔ BAB
| Kode | Menu | Bab |
|---|---|---|
| FIN-01..07, FIN-09 | Dasbor, Jurnal Umum, Riwayat, Saldo Awal, ImpEx, Struktur DB, Panduan, Tutup Buku | 5, 17–21, 37 |
| BNK-01..08 | Perbankan & Kas | 7–13 |
| PUR-02/04/05, OPS-02 | Pembelian, Hutang, PO, Penjualan | 14–16 |
| OPS-01, OPS-04/04A | Master Data Terpadu, Master COA | 22–23 |
| PAY-01..12 | Upah, Gaji, Kasbon, Master Pekerja | 24, 28–30, 35 |
| AST-01/02 | Aset Tetap | 25 |
| INV-01..04 | Persediaan | 26–27 |
| RAB-01 | Estimasi RAB | 31 |
| REP-01..09 | Laporan Keuangan | 32–34 |
| TAX-01, SYS-01..03 | Pajak, Backup, Audit Skema, Cabang | 4, 34, 36 |
| FIN-08 | Control Panel | 4 |

*Peta nomor dokumen (38 prefix): lihat `TEMUAN/01_PETA_PENOMORAN.md`.*
