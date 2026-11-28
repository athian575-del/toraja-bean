# MANUAL BOOK TEKNIS — BAB C-14: BLOK PAY (PENGGAJIAN)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18 | 73 endpoint
*Sumber: `payroll/routes/payroll_api_router.py` (53, prefix `/api/payroll`), `payroll_payment_router.py` (11), `pdf_api_router.py` (9); services & repos (ukuran baris terverifikasi). module_key: `payroll`.*

## C-14.0 — Struktur paket payroll (repo/service layered)
| Komponen | Baris | Peran |
|---|---|---|
| `services/gaji_service.py` | 685 | Gaji kantor bulanan (draft→posting) |
| `services/upah_service.py` | 634 | Upah lapangan per grup |
| `services/gaji_mingguan_service.py` | 261 | Gaji/insentif mingguan + konsolidasi |
| `services/kasbon_service.py` | 190 | Kasbon (settlement **fungible**, bukan FIFO) |
| `services/payroll_payment_service.py` | 280 | Pembayaran payroll |
| `repositories/statutory_repo.py` | 305 | PPh 21 / BPJS (tabel `payroll_pph21_results`) |
| `repositories/report_repo.py` | 248 | Laporan payroll (PAY-05..09) |
| `core/kasbon_fifo.py` | **DEPRECATED DBV-54** | Tinggal 2 baris komentar |

## C-14.1 — payroll_api_router (53 EP, prefix `/api/payroll`)
Kelompok (jalur terverifikasi dari kode):
- **Workers**: `upload-foto`, `GET workers`, `workers/keahlian-list`, `GET/POST workers`, `PUT workers/{kode}`, `PATCH workers/{kode}/foto`, `DELETE workers/{kode}` (+ `/{kode}` GET/PUT/DELETE) — master tukang (PAY-11).
- **Employees**: CRUD `employees` — karyawan (PAY-10) dengan 4 tab (identitas/kontak/pajak/kompensasi-bank).
- **Labor groups**: CRUD `labor-groups` + anggota/mandor (PAY-12; `member_service`, `group_service`).
- **Upah (PAY-01)**: `GET /upah`, `GET /upah/{kode}`, `POST /upah/calculate`, `POST /upah`, `PUT /upah/{kode}`, `DELETE /upah/{kode}` — nomor `UPH-YYMM-###`.
- **Gaji (PAY-02)**: `GET /gaji`, `GET /gaji/draft`, `POST /gaji/calculate`, `POST /gaji`, `PUT /gaji/{kode}`, `DELETE /gaji/{kode}` — nomor `GAJ-YYMM-###`.
- **Gaji Mingguan (PAY-03)**: `GET /gaji-mingguan`, `GET /gaji-mingguan/consolidatable`, `POST /gaji-mingguan`, `PUT/DELETE /gaji-mingguan/{kode}` — nomor `GJM-YYMM-###`.
- **Kasbon (PAY-04)**: `GET /kasbon`, `POST /kasbon` (`KSB-…`), `POST /kasbon-lunas` (`LNS-…`), `POST /kasbon-lunas-reimb` (`RMB-…`), `DELETE /kasbon/{kode}`.
- Sisa endpoint: pembayaran payroll & laporan (report_service/report_repo → PAY-05..09).

## C-14.2 — payroll_payment_router (11 EP)
Alur pembayaran gaji/upah ke rekening pegawai/mandor; integrasi `bank` untuk
transfer; menulis jurnal via satu pintu jurnal. Test: `test_payroll_payment_integrity.py`.

## C-14.3 — pdf_api_router (9 EP)
Cetak slip & laporan payroll; juga tersedia via `report_pdf_api` global:
`pdf/payroll/{kasbon, gaji, gaji-mingguan, bpjs, pph21}`.

## C-14.4 — Invariant
1. Kasbon settlement **fungible** (saldo gabungan per orang) — bukti `test_kasbon_settlement_and_fungible_balance`; konversi lintas-cabang ditolak (`test_conversion_cross_branch_rejected`); void punya lifecycle (`test_kasbon_void_lifecycle`); filter tanggal inklusif (`test_kasbon_list_date_filters_use_inclusive_bounds`).
2. Potongan pajak dipisah: `statutory_repo` menulis `payroll_pph21_results` — diposting Tax Engine pasca-slip (sesuai catatan DBV-72; dipertahankan sebagai catatan pembaruan di buku user).
3. Dokumen DRAFT bebas disunting; final → void berjejak.

## C-14.5 — Bukti test
`test_kasbon_lifecycle.py` (211L), `test_payroll_payment_integrity.py` (162L),
`test_payroll_report_outputs.py` (140L), `test_payroll_reports_contract.py` (80L),
`test_labor_groups_audit_r2.py`, `test_labor_groups_member_wiring.py`.
