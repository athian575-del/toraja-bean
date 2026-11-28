# MANUAL BOOK TEKNIS — BAB C-13: BLOK PUR & SAL (PEMBELIAN-PENJUALAN)
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18 | 49 endpoint
*Sumber: `routes/purchase_api.py` (12), `purchase_order_api.py` (10), `purchase_report_api.py` (2), `tax_api.py` (8), `customer_dp_api.py` (6), `customer_dp_print_api.py` (2), `sales_api.py` (9). module_key: `purchase` / `sales`.*

## C-13.0 — Identitas
| Router | module_key | Nomor dokumen |
|---|---|---|
| purchase_api | `purchase` | faktur `INV-YYMM-###`, bayar `PAY-YYMM-###` |
| purchase_order_api | `purchase` | PO `PUR-YYMM-###` |
| tax_api | `admin` | — |
| customer_dp_api (+print) | `sales` | DP `DP-YYMM-####` (tabel `payment_in_header`) |
| sales_api | `sales` | faktur `SI-YYMM-####`, pelunasan `SP-YYMM-####` |

## C-13.1 — purchase_api (12 EP)
| Method | Path | Fungsi |
|---|---|---|
| GET | `/purchase/tax-rates` | Tarif pajak aktif untuk form |
| GET | `/purchase/invoices` / `/{inv_kode}` | Daftar/detail faktur (kolom: Tanggal, No. Faktur, Vendor, Total, PPN, PPh, Status, **Nota Fisik**) |
| POST | `/purchase/invoices` | Buat faktur; wajib lokasi barang (fisik) & cost center (proyek) — ditolak tanpanya (`test_placement_fisik_without_location_rejected`, `test_placement_project_without_cost_center_rejected`) |
| DELETE | `/purchase/invoices/{inv_kode}` | Void faktur → **membuka ulang sisa PO** terkait (`test_void_invoice_reopens_po`) |
| GET | `/purchase/vendor-dp-balance` | Saldo uang muka vendor (potongan otomatis saat faktur final) |
| POST/GET/DELETE | `/purchase/payments-out` (+`/{pay_kode}`) | Pembayaran hutang multi-alokasi; void tercatat |
| GET | `/purchase/summary` | Ringkasan blok |
| POST | `/purchase/instant-cash` | **Pembelian kontan satu langkah** (stok masuk + kas keluar + jurnal atomik; idempotensi didukung) |

## C-13.2 — purchase_order_api (10 EP)
GET `/purchase/orders` (+`/{kode}`); POST/PUT/DELETE; POST `/{kode}/post` (DRAFT→aktif);
POST `/{kode}/void`; GET `/{kode}/po-preview` + POST `/{kode}/po-print` (cetak PO);
GET `/purchase/reports/rab-realization` (realisasi vs anggaran RAB).

Invariant PO-invoice match (test `test_po_invoice_match.py`):
- Faktur TANPA PO sah (`test_invoice_without_po_ok`).
- Link PO ditolak struktural bila nilai > sisa (`test_po_link_structural_reject`).
- Siklus parsial→tutup otomatis (`test_po_lifecycle_partial_then_close`); void faktur membuka ulang PO.
- Read endpoint butuh auth global (`test_po_read_endpoints_require_global_auth`).

## C-13.3 — tax_api (8 EP)
CRUD `rates` (tarif) + CRUD `jenis` (jenis pajak: kode, label, requires_pkp,
default COA). Dipakai faktur beli/jual + Dasar Pajak (TAX-01).

## C-13.4 — customer_dp_api + print (8 EP)
CRUD DP pelanggan (`payment_in_header`, nomor `DP-…`), kwitansi uang muka
preview/print (WS-4), tautan `sales_invoice_kode` untuk pemakaian DP saat faktur terbit.
Test: `test_ws4_customer_dp.py` (642L), `test_ws4_customer_dp_ui_wiring.py`.

## C-13.5 — sales_api (9 EP)
GET `/sales/tax-rates`; GET/POST/DELETE `invoices` (+ detail); POST/GET/DELETE
`payments-in` (multi-alokasi faktur, ref eksternal, metode); GET `/sales/summary`.
Judul halaman: **Tagihan Penjualan (AR)**.

Invariant (tests): `test_sales_invoice_void_cascade.py` (void batal-berantai ke
alokasi), `test_sales_invoice_write_path_integrity.py`,
`test_sales_payment_input_integrity.py`, `test_official_sales_receipt.py`
(kuitansi resmi), `test_no_negative_inventory.py` (stok keluar terkait jual).

## C-13.6 — purchase_report_api (2 EP)
`invoice-register` JSON + PDF (register AP; ORPHAN-FIX 2026-09-07).
Cetak tambahan lintas-blok (report_pdf_api): AP voucher preview/print faktur,
disbursement preview/print pembayaran, commercial invoice + receipt penjualan.
