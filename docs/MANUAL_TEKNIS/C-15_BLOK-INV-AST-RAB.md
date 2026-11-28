# MANUAL BOOK TEKNIS — BAB C-15: BLOK INV, AST & RAB
### coffee.co GL | RC29-v7 / DBV-84 | Diverifikasi ke kode: 2026-09-18 | 82 endpoint
*Sumber: `routes/inventory_api.py` (34), `routes/inventory_return_api.py` (4), `routes/fixed_asset_api.py` (13), `rab/routes.py` (31). module_key: `M-146` (inventori — OBS-T1), `fixed_asset`, `rab`.*

## C-15.1 — inventory_api (34 EP)
| Kelompok | Endpoint | Nomor |
|---|---|---|
| Kategori | GET/POST `categories`, GET/PUT/DELETE `categories/{kode}` | `KAT-###` |
| Lokasi | GET/POST `locations`, GET/PUT/DELETE `locations/{id}` | `LOC-###` |
| Item | GET/POST `items`, GET/PUT/DELETE `items/{kode}` | `ITM-####` |
| Lot | GET/POST `lots`, GET/PUT `lots/{id}` | batch per item |
| Stok | GET `stock`, `stock/{item_kode}` | posisi real-time |
| Mutasi | GET `movements`, GET/POST `movements/{kode}`, POST `movements`, POST `movements/{kode}/void` | `IVM-YYMM-#####` |
| Opname | GET/POST `stocktakes`, GET/PUT `stocktakes/{kode}`, POST `/{kode}/post`, POST `/{kode}/void`, GET `template-stocktake`, POST `import-stocktake` | `STK-YYMM-#####` |
| Valuasi | GET `valuation/reconcile` | rekonsiliasi nilai stok |

Jenis mutasi (badge frontend): `IN` Barang Masuk, `OUT` Barang Keluar, `ADJ+`/`ADJ−`
Adjust, `TRANSFER` Transfer Gudang. Invariant: anti-stok-negatif
(`test_no_negative_inventory.py`, 294L); opname DRAFT memblokir tutup buku.

## C-15.2 — inventory_return_api (4 EP, WS-7)
POST `/inventory/project-returns`; POST `/{mv_kode}/void`; GET list + detail.
Retur material proyek → barang kembali ke stok dengan jejak dokumen.
Test: `test_project_material_return.py` (342L).

## C-15.3 — fixed_asset_api (13 EP, module `fixed_asset`)
| Kelompok | Endpoint |
|---|---|
| Kategori | GET/POST `/api/asset-categories`, PUT/DELETE `/{cat_id}`, GET `/{cat_id}/precheck` |
| Aset | GET/POST `/api/fixed-assets`, PUT/DELETE `/{asset_id}`, GET `/{asset_id}/precheck` | 
| Penyusutan | GET `/{asset_id}/schedule`, POST `/{asset_id}/generate-schedule`, POST `/{asset_id}/post-depreciation` |

Nomor `AST-AAA###`. Jadwal PENDING memblokir tutup buku (checklist #12).
Test: `test_phase6.py` (297L, penyusutan/sinkron skema).

## C-15.4 — rab/routes.py (31 EP, module `rab`)
Hierarki (semua jalur dari kode):
- `GET/POST satuan`, `PUT satuan/{satuan_id}` — satuan kerja.
- `GET fase-master` — fase standar.
- AHS: `GET /ahs`, `GET /ahs/{ahs_id}`, `POST /ahs`, `PUT /ahs/{ahs_id}/toggle` — resep harga satuan (`RAB-YYMM-###` untuk proyek).
- Proyek: `GET/POST projects`, `GET/PUT/DELETE projects/{project_kode}`.
- Versi: `GET/POST projects/{kode}/versions`, `POST versions/{version_kode}/approve`, `GET versions/{version_kode}/full`, `GET versions/{version_kode}/rekap`.
- Fase: `POST versions/{version_kode}/fase`, `PUT/DELETE fase/{fase_kode}`.
- Kelompok: `POST fase/{fase_kode}/kelompok`, `PUT/DELETE kelompok/{kelompok_kode}`.
- Item: `POST kelompok/{kelompok_kode}/items`, `PUT/DELETE items/{item_kode}`, `POST items/{item_kode}/import-ahs`.
- Komponen: `POST items/{item_kode}/komponen`, `PUT/DELETE komponen/{komponen_kode}`.
- Cetak: `GET/POST /api/rab/versions/{version_kode}/pdf-preview|pdf-print` (report_pdf_api).
- Realisasi: `GET /purchase/reports/rab-realization` (purchase_order_api).
Test: `test_rab_ui_contract.py`.

## C-15.5 — Diagram (persediaan)
```
purchase invoices/instant-cash ──► movements IN ──► lots (FIFO) ──► stock
sales invoices/project out      ──► movements OUT ─► HPP FIFO
stocktake post ──► ADJ+/ADJ− movements ──► journal (valuation reconcile ↔ REP-08)
```
