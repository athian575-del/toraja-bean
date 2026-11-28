# PETA RADIUS AUDIT SIKLUS PROCURE-TO-PAY (P2P) — `coffeecoGL` (DBV-87)

**Tanggal Observasi:** 2026-11-24  
**Mode:** Strict Read-Only (0 Mutasi Kode / Konfigurasi / Database Production)  
**Target Database:** `dbx\coffee - REMBRANDT.db`  
**Baseline SHA256:** `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`

---

## BAGIAN 1 — BUKTI KESELAMATAN AWAL

### 1.1 Pengecekan Proses Server Lokal & Port Listening

Perintah terminal yang dijalankan:
```powershell
Get-Process | Where-Object { $_.ProcessName -match 'python|uvicorn|gunicorn|node|vite|sqlite' } | Select-Object Id, ProcessName, Path; Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```

Output terminal mentah:
```text
   Id ProcessName Path                                                                                                 
   -- ----------- ----                                                                                                 
20332 node        C:\Program Files\nodejs\node.exe                                                                     
20352 node        C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9...
24708 node        C:\Program Files\nodejs\node.exe                                                                     
 1736 python      C:\Users\athia\AppData\Local\Programs\Python\Python314\python.exe                                    




Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Verifikasi CommandLine proses aktif & port TCP listening:
```powershell
Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|uvicorn|gunicorn|node' } | Select-Object ProcessId, Name, CommandLine | Format-List; Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, OwningProcess | Format-Table -AutoSize
```

Output terminal mentah:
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




LocalAddress LocalPort OwningProcess
------------ --------- -------------
::               50128             4
::               49671          1328
::1              49669          5952
::               49668          5204
::               49667          3444
::               49666          2504
::               49665          1252
::               49664          1400
::                 445             4
::                 135          1744
127.0.0.1        64622         24740
127.0.0.1        64619         24740
127.0.0.1        59784         18000
0.0.0.0          58518         14256
0.0.0.0          49671          1328
0.0.0.0          49668          5204
0.0.0.0          49667          3444
0.0.0.0          49666          2504
0.0.0.0          49665          1252
0.0.0.0          49664          1400
127.0.0.1         9222         18956
127.0.0.1         9080          5688
0.0.0.0           5040         12740
192.168.1.27       139             4
0.0.0.0            135          1744
```
Kesimpulan keselamatan awal: Tidak ada proses `uvicorn`, `main.py`, `run_coffee.pyw`, atau `vite` dev server yang aktif membuka `dbx\coffee - REMBRANDT.db`. SHA256 awal 100% cocok dengan baseline `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`.

---

## BAGIAN 2 — INVENTARIS BERKAS AKTIF SIKLUS P2P (BACKEND, SERVICES, FRONTEND & CETAKAN)

Status `FROZEN` / `NON-FROZEN` dibuktikan langsung dari pembacaan seluruh 94 baris `00_SYSTEMATRIBUT\frozen_list.txt`.

### 2.1 Ringkasan Matriks Berkas Aktif P2P

| Domain / Lapisan | Path Berkas Eksak | Status `frozen_list.txt` | Total Baris | Cakupan Fungsi / Endpoint / Peran P2P |
|---|---|---|---|---|
| Backend Router (Master Vendor & Termin) | `routes/partner_api.py` | `FROZEN` (L18) | 598 | `get_payment_terms` (`L54-62`), `create_payment_term` (`L64-87`), `get_vendors` (`L91-111`), `post_vendor` (`L113-153`), `put_vendor` (`L155-182`), `del_vendor` (`L184-214`), `precheck_vendor` (`L216-230`), `template_vendor` (`L382-395`), `import_vendor` (`L414-489`), `export_vendor` (`L570-583`) |
| Backend Router (PO) | `routes/purchase_order_api.py` | `FROZEN` (L85) | 428 | `list_purchase_orders` (`L31-60`), `get_purchase_order` (`L62-80`), `create_purchase_order` (`L82-154`), `update_purchase_order` (`L156-237`), `delete_purchase_order` (`L239-259`), `post_purchase_order` (`L261-285`), `void_purchase_order` (`L287-306`), `preview_po_pdf` (`L378-391`), `print_po_pdf` (`L393-416`), `get_rab_realization_report` (`L422-428`) |
| Pydantic Model (PO) | `routes/purchase_order_models.py` | `NON-FROZEN` | 76 | `PurchaseOrderLineModel` (`L5-46`), `PurchaseOrderPayload` (`L49-76`) |
| Backend Router (Faktur AP, Pelunasan, Instant Cash, DP Vendor) | `routes/purchase_api.py` | `FROZEN` (L40) | 2476 | `get_tax_rates` (`L345-362`), `get_invoices` (`L367-427`), `get_invoice` (`L433-532`), `create_invoice` (`L544-1048`), `void_purchase_invoice` (`L1051-1193`), `update_invoice_nota_fisik` (`L1196-1265`), `_get_vendor_dp_balance_sen` (`L1271-1288`), `get_vendor_dp_balance` (`L1291-1301`), `create_payment_out` (`L1305-1317`), `_create_payment_out_core` (`L1320-1613`), `void_payment_out` (`L1616-1792`), `get_payments_out` (`L1794-1846`), `get_summary` (`L1852-1886`), `create_instant_cash` (`L1891-2476`) |
| Backend Router (Register Pembelian) | `routes/purchase_report_api.py` | `FROZEN` (L84) | 277 | `resolve_invoice_tax_breakdown` (`L47-71`), `_load_purchase_register` (`L97-197`), `get_purchase_invoice_register` (`L200-213`), `get_purchase_invoice_register_excel` (`L265-277`) |
| Backend Router (PDF & Slip Klip P2P) | `routes/report_pdf_api.py` | `FROZEN` (L81) | 3380 | `pdf_ap_card` (`L475-539`), `pdf_commercial_tax` (`L625-699`), `pdf_tax_reconciliation` (`L701-759`), `get_master_data_report_pdf` (`L2206-2271`), `_purchase_invoice_voucher_context` (`L2275-2401`), `preview_ap_voucher_pdf` (`L2403-2418`), `print_ap_voucher_pdf` (`L2420-2453`), `_purchase_payment_disbursement_context` (`L2458-2563`), `preview_purchase_payment_disbursement_pdf` (`L2565-2580`), `print_purchase_payment_disbursement_pdf` (`L2582-2615`), `get_purchase_invoice_register_pdf` (`L2998-3158`), `get_purchase_slip_klip_data` (`L3293-3316`), `print_purchase_slip_klip` (`L3319-3379`) |
| Backend Router (Pajak & Setoran Komersial) | `routes/tax_api.py` | `FROZEN` (L31) | 1077 | `get_tax_rates` (`L182-280`), `post_tax_rate` (`L282-386`), `put_tax_rate` (`L388-466`), `delete_tax_rate` (`L468-506`), `reactivate_tax_rate` (`L508-556`), `get_tax_jenis` (`L560-569`), `post_tax_jenis` (`L571-609`), `put_tax_jenis` (`L630-660`), `get_commercial_settlement_preview_endpoint` (`L979-987`), `get_commercial_settlements_list_endpoint` (`L990-1008`), `get_commercial_settlement_detail_endpoint` (`L1011-1015`), `post_commercial_settlement_create_endpoint` (`L1018-1026`), `post_commercial_settlement_execute_endpoint` (`L1029-1047`), `post_commercial_settlement_void_endpoint` (`L1050-1059`) |
| Backend Router (Laporan Pengadaan Material) | `routes/material_procurement_report_api.py` | `NON-FROZEN` | 778 | `_build_report_data` (`L41-603`), `get_material_procurement_report` (`L606-623`), `export_material_procurement_excel` (`L626-778`) |
| Backend Router (Kartu Hutang & Rekap Pajak) | `routes/reports_api.py` | `FROZEN` (L42) | 1078 | `rep_ap_sum` (`L105-121`), `rep_pajak` (`L123-388`), `rep_tax_summary` (`L390-528`), `rep_ap` (`L777-800`) |
| Backend Routing & RBAC Mount | `routes/__init__.py` | `NON-FROZEN` | 404 | `GL_ROUTERS` (`L67-115`), `_apply_t06_get_guards` (`L168-399`, khususnya L245-250, L263, L312-353, L388-391) |
| Service (PO Matching & RAB Variance) | `core/po_match_service.py` | `FROZEN` (L87) | 465 | `validate_po_link` (`L51-80`), `validate_placement` (`L86-151`), `get_po_consumption` (`L156-227`), `sync_po_status` (`L232-277`), `get_po_item_variance` (`L282-299`), `get_variance_report` (`L316-465`) |
| Service (Setoran Pajak Komersial) | `core/commercial_tax_settlement_service.py` | `NON-FROZEN` | 1579 | `get_commercial_settlement_preview` (`L508-833`), `list_commercial_settlements` (`L836-900`), `get_commercial_settlement` (`L903-978`), `create_commercial_settlement` (`L981-1187`), `post_commercial_settlement_payment` (`L1216-1432`), `void_commercial_settlement` (`L1435-1497`), `assert_commercial_tax_not_settled` (`L1500-1579`) |
| Service (Kebijakan & Perhitungan Pajak) | `core/tax_policy.py` | `NON-FROZEN` | 438 | `is_commercial_rate` (`L153-157`), `classify_commercial_tax_nature` (`L160-165`), `enrich_tax_rate` (`L178-203`), `get_tax_reference_count` (`L206-260`), `get_commercial_tax_rate` (`L368-431`), `calc_commercial_tax` (`L434-437`) |
| Service (WHT & Tax Ledger) | `core/tax_helper.py` | `FROZEN` (L38) | 345 | `is_valid_npwp` (`L26-31`), `calculate_wht` (`L36-57`), `generate_tax_journal_lines` (`L72-149`), `verify_journal_balance` (`L152-167`), `record_tax_ledger_entry` (`L174-239`), `reverse_tax_ledger_entries` (`L243-345`) |
| Service (Valuasi & Mutasi Gudang) | `core/inventory_valuation.py` | `NON-FROZEN` | 1338 | `execute_invoice_inventory_flow` (cabang `direction=='IN'` & Ghost Movement `L1050-1206`) |
| Service (Jurnal GL & Period/PSAK 25) | `core/journal_service.py` | `NON-FROZEN` | 729 | `write_journal` (`L73-75`), `void_journal` (`L77-279`), `resolve_bank_coa` (`L655-693`), `verify_invoice_outstanding` (`L696-729`) |
| Service (Bank Statement Claim Gatekeeper) | `core/audit_links.py` | `NON-FROZEN` | 187 | `claim_bank_statement` (`L11-56`), `unclaim_bank_statement` (`L58-95`), `verify_and_claim_bank_statement` (`L102-165`), `unclaim_bank_statement_by_ref` (`L168-187`) |
| Pydantic Models (VendorBody, TrxBody) | `core/models.py` | `FROZEN` (L74) | 243 | `VendorBody` (`L66-104`), `JLine` (`L146-169`), `TrxBody` (`L171-188`) |
| Engine Laporan AP & Pajak | `gl_engine/reports.py` | `FROZEN` (L43) | 2252 | `accounts_payable_card` (`L764-845`), `accounts_payable_summary` (`L848-930`), `tax_gl_recap` (`L933-967`), `commercial_tax_summary` (`L970-1901`) |
| Cross-Module Hooks (Void Movement, Proyek, Closing, COA) | `routes/inventory_api.py` (`FROZEN` L23, 2278L), `routes/project_cash_absorption_api.py` (`NON-FROZEN`, 1131L), `routes/project_profitability_api.py` (`FROZEN` L88, 431L), `routes/arus_kas_api.py` (`NON-FROZEN`, 534L), `routes/period_routes.py` (`FROZEN` L44, 1537L), `routes/annual_closing_routes.py` (`NON-FROZEN`, 962L), `routes/coa_api.py` (`FROZEN` L32, 1042L), `routes/transactions_api.py` (`NON-FROZEN`, 435L), `routes/journal_api.py` (`FROZEN` L75, 209L) | Sesuai kolom | — | Lihat rincian pemetaan Bagian 4 |
| Template Cetak HTML | `templates/slip_klip_nota_a5.html` | `NON-FROZEN` | 378 | Template khusus A5 Landscape untuk Slip Klip Nota Pembelian (`L1-378`) |
| Template Cetak Dasar | `templates/base_document.html` | `NON-FROZEN` | 68 | Template dasar dokumen PDF (`AP_VOUCHER`, `AP_DISBURSEMENT_SLIP`, `PURCHASE_ORDER`, `AP_CARD`) |
| Frontend API Client (Purchase) | `frontend-v2/src/api/purchase.js` | `FROZEN` (L64) | 143 | Pembungkus endpoint `/purchase/invoices*`, `/purchase/payments-out*`, `/purchase/instant-cash`, `/purchase/vendor-dp-balance`, `/purchase/reports/*`, `/purchase/summary` (`L13-81`) |
| Frontend API Client (PO, Partner, Tax, Reports) | `frontend-v2/src/api/purchase_order.js` (`NON-FROZEN`, 35L), `frontend-v2/src/api/partner.js` (`NON-FROZEN`, 36L), `frontend-v2/src/api/tax.js` (`NON-FROZEN`, 31L), `frontend-v2/src/api/reports.js` (`NON-FROZEN`, 173L) | `NON-FROZEN` | — | Pemanggil `/purchase/orders*`, `/vendors*`, `/payment-terms`, `/tax/commercial-settlements*`, `/reports/kartu-hutang`, `/reports/pdf/ap-card`, `/reports/material-procurement*` |
| Frontend Pages (P2P & Terkait) | `frontend-v2/src/pages/VendorsPage.jsx` (`FROZEN` L16, 938L), `PurchaseOrdersPage.jsx` (`NON-FROZEN`, 1267L), `PurchaseInvoicesPage.jsx` (`FROZEN` L73, 1709L), `PurchasePaymentsPage.jsx` (`NON-FROZEN`, 930L), `KartuHutangPage.jsx` (`NON-FROZEN`, 187L), `MaterialProcurementReportPage.jsx` (`NON-FROZEN`, 941L), `RekapPajakPage.jsx` (`NON-FROZEN`, 2079L), `DasarPajakPage.jsx` (`FROZEN` L57, 1509L) | Sesuai kolom | — | Antarmuka Master Vendor, PO, Faktur Pembelian/Tunai Langsung, Pelunasan Hutang/DP/Kas Kecil, Kartu Hutang, Pengadaan Barang, Rekap & Setoran Pajak |
| Frontend Preview Modals | `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx` (`NON-FROZEN`, 296L), `PurchaseDisbursementPreviewModal.jsx` (`NON-FROZEN`, 202L), `SlipKlipPreviewModal.jsx` (`NON-FROZEN`, 395L), `SmartPartnerInvoiceSelect.jsx` (`NON-FROZEN`, 123L) | `NON-FROZEN` | — | Modal WYSIWYG AP Voucher, Bukti Pembayaran Hutang, Slip Klip Nota Fisik, dan pemilih faktur vendor |

### 2.2 Verbatim Deklarasi Route, RBAC Guard & Filter `branch_id`

#### A. RBAC Terpusat di `routes/__init__.py`
`routes/__init__.py:87-97, 107, 112` memasang `require_module(...)` (write methods) melalui `GL_ROUTERS`, dan `_apply_t06_get_guards()` (`L245-391`) memasang guard baca (`GET`):
```python
# routes/__init__.py:87-97
    (admin_router, "admin"),
    (purchase_router, "purchase"),
    (purchase_order_router, "purchase"),
    (purchase_report_router, "purchase"),
    (period_router, "settings"),
    (annual_closing_router, "settings"),
    (petty_cash_router, "kasbon"),      # Assuming petty cash shares kasbon module lock
    (bank_account_router, "bank"),
    (partner_router, "admin"),          # Partners are master data, could be admin
    (project_router, "admin"),          # Or whatever module_key fits
    (tax_router, None),                 # Guard tulis dipisah: master pajak -> 'admin', settlements -> 'admin'|'payroll' (non-mandor)
```
```python
# routes/__init__.py:245-250, 263
    _pdf_purchase = {
        "/api/purchase/invoices/{kode}/ap-voucher-preview",
        "/api/purchase/payments-out/{kode}/disbursement-preview",
        "/api/purchase/reports/invoice-register/pdf",
        "/api/purchase/reports/slip-klip/data",
    }
    _attach_get_guard(report_pdf_router, Depends(require_any_module_view("reports", "purchase")), include_paths=_pdf_purchase)
```
```python
# routes/__init__.py:322-353
    _attach_get_guard(
        tax_router,
        Depends(require_any_module_view("admin", "reports", block_field_mandor=True)),
        include_paths=_tax_commercial_settlement_paths,
    )
    _attach_write_guard(
        tax_router,
        Depends(require_any_module_write("admin", "reports", block_field_mandor=True)),
        include_paths=_tax_commercial_settlement_paths,
    )
    _attach_write_guard(
        tax_router,
        Depends(require_module("admin")),
        exclude_paths=_tax_settlement_paths | _tax_commercial_settlement_paths,
    )
...
    for pur_r in (purchase_router, purchase_order_router, purchase_report_router):
        _attach_get_guard(
            pur_r,
            Depends(require_module_view("purchase")),
            exclude_paths={"/api/purchase/tax-rates"},
        )
```
```python
# routes/__init__.py:388-391
    _attach_get_guard(
        partner_router,
        Depends(require_module_view("admin")),
        exclude_paths={"/api/payment-terms", "/api/vendors", "/api/customers"},
    )
```

#### B. `routes/partner_api.py` (598 baris — `FROZEN`)
Filter `branch_id`: Write memakai `assert_head_branch(c, "Vendor")` (`L123, L166, L194, L433`); `GET /api/vendors` (`L91-111`) membaca `SELECT * FROM vendors WHERE is_active=1` **tanpa** filter `branch_id` (sesuai kontrak master korporat terpusat).
```python
# routes/partner_api.py:54-55
@router.get("/payment-terms")
def get_payment_terms():

# routes/partner_api.py:64-65
@router.post("/payment-terms")
def create_payment_term(body: PaymentTermBody, user: dict = Depends(get_current_user)):

# routes/partner_api.py:91-96
@router.get("/vendors")
def get_vendors(
    q: str = None,
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
):

# routes/partner_api.py:113-114
@router.post("/vendors")
def post_vendor(b: VendorBody, user: dict = Depends(get_current_user)):

# routes/partner_api.py:155-156
@router.put("/vendors/{kode}")
def put_vendor(kode: str, b: VendorBody, user: dict = Depends(get_current_user)):

# routes/partner_api.py:184-185
@router.delete("/vendors/{kode}")
def del_vendor(kode: str, user: dict = Depends(get_current_user)):

# routes/partner_api.py:216-217
@router.get("/vendors/{kode}/precheck")
def precheck_vendor(kode: str):

# routes/partner_api.py:382-383
@router.get("/template-vendor")
def template_vendor():

# routes/partner_api.py:414-415
@router.post("/import-vendor")
async def import_vendor(file: UploadFile = File(...), user: dict = Depends(get_current_user)):

# routes/partner_api.py:570-571
@router.get("/export-vendor")
def export_vendor():
```

#### C. `routes/purchase_order_api.py` (428 baris — `FROZEN`)
Filter `branch_id`: Semua query `purchase_orders` memakai `get_current_branch_id(c)` (`L39/45`, `L65/69`, `L90/133`, `L164/166/210`, `L243/245/255`, `L265/267/281`, `L291/293/302`, `L381/313`); `get_rab_realization_report` memakai `project.branch_id` di `core/po_match_service.py:336,360,376`.
```python
# routes/purchase_order_api.py:31-37
@router.get("/purchase/orders")
def list_purchase_orders(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
):

# routes/purchase_order_api.py:62-63
@router.get("/purchase/orders/{kode}")
def get_purchase_order(kode: str):

# routes/purchase_order_api.py:82-87
@router.post("/purchase/orders")
def create_purchase_order(
    payload: PurchaseOrderPayload,
    idempotency_key: Optional[str] = Header(None),
    user: Optional[dict] = Depends(get_current_user)
):

# routes/purchase_order_api.py:156-161
@router.put("/purchase/orders/{kode}")
def update_purchase_order(
    kode: str,
    payload: PurchaseOrderPayload,
    user: Optional[dict] = Depends(get_current_user)
):

# routes/purchase_order_api.py:239-240
@router.delete("/purchase/orders/{kode}")
def delete_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):

# routes/purchase_order_api.py:261-262
@router.post("/purchase/orders/{kode}/post")
def post_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):

# routes/purchase_order_api.py:287-288
@router.post("/purchase/orders/{kode}/void")
def void_purchase_order(kode: str, user: Optional[dict] = Depends(get_current_user)):

# routes/purchase_order_api.py:378-379
@router.get("/purchase/orders/{kode}/po-preview")
def preview_po_pdf(kode: str):

# routes/purchase_order_api.py:393-394
@router.post("/purchase/orders/{kode}/po-print")
def print_po_pdf(kode: str, user: dict = Depends(get_current_user)):

# routes/purchase_order_api.py:422-423
@router.get("/purchase/reports/rab-realization")
def get_rab_realization_report(project_kode: str = Query(...)):
```

#### D. `routes/purchase_api.py` (2476 baris — `FROZEN`)
Filter `branch_id`: Seluruh endpoint faktur, payment-out, vendor DP, summary, dan instant-cash memakai `get_current_branch_id(c)` (`L398`, `L436/441`, `L559/757`, `L1063-1064`, `L1211/1217`, `L1294`, `L1335/1480`, `L1632-1633`, `L1820-1821`, `L1855-1879`, `L1908/2113`). Catatan: `get_tax_rates` (`L345-362`) membaca `tax_rates` global tanpa filter `branch_id` dan di-exclude dari `require_module_view("purchase")` pada `routes/__init__.py:352`.
```python
# routes/purchase_api.py:345-346
@router.get("/purchase/tax-rates")
def get_tax_rates(jenis: Optional[str] = None, tanggal: Optional[str] = None):

# routes/purchase_api.py:367-372
@router.get("/purchase/invoices")
def get_invoices(
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
):

# routes/purchase_api.py:433-434
@router.get("/purchase/invoices/{inv_kode}")
def get_invoice(inv_kode: str):

# routes/purchase_api.py:544-549
@router.post("/purchase/invoices")
def create_invoice(
    b: InvoiceBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):

# routes/purchase_api.py:1051-1052
@router.delete("/purchase/invoices/{inv_kode}")
def void_purchase_invoice(inv_kode: str, user: dict = Depends(get_current_user)):

# routes/purchase_api.py:1196-1201
@router.patch("/purchase/invoices/{inv_kode}/nota-fisik")
def update_invoice_nota_fisik(
    inv_kode: str,
    b: UpdateNotaFisikRequest,
    user: dict = Depends(get_current_user),
):

# routes/purchase_api.py:1291-1292
@router.get("/purchase/vendor-dp-balance")
def get_vendor_dp_balance(vendor_kode: str = Query(...)):

# routes/purchase_api.py:1305-1310
@router.post("/purchase/payments-out")
def create_payment_out(
    b: PaymentOutBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: dict = Depends(get_current_user),
):

# routes/purchase_api.py:1616-1620
@router.delete("/purchase/payments-out/{pay_kode}")
def void_payment_out(
    pay_kode: str,
    user: dict = Depends(get_current_user),
):

# routes/purchase_api.py:1794-1799
@router.get("/purchase/payments-out")
def get_payments_out(
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    periode: Optional[str] = None,
):

# routes/purchase_api.py:1852-1853
@router.get("/purchase/summary")
def get_summary():

# routes/purchase_api.py:1891-1896
@router.post("/purchase/instant-cash")
def create_instant_cash(
    b: InstantCashBody,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    user: Optional[dict] = Depends(get_current_user),
):
```

#### E. `routes/purchase_report_api.py` (277 baris — `FROZEN`)
Filter `branch_id`: `_load_purchase_register` memakai `p.branch_id = ?` (`L99, L129`).
```python
# routes/purchase_report_api.py:200-207
@router.get("/api/purchase/reports/invoice-register")
def get_purchase_invoice_register(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    nota_fisik_status: Optional[str] = None,
):

# routes/purchase_report_api.py:265-272
@router.get("/api/purchase/reports/invoice-register/excel")
def get_purchase_invoice_register_excel(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    nota_fisik_status: Optional[str] = None,
):
```

#### F. `routes/report_pdf_api.py` (3380 baris — `FROZEN`, subset P2P)
Filter `branch_id`: Semua route P2P di bawah ini memakai `get_current_branch_id(c)` (`L478`, `L632`, `L707`, `L2276/2286`, `L2459/2469`, `L3008/3038`, `L3182/3201/3207`).
```python
# routes/report_pdf_api.py:475-476
@router.get("/api/reports/pdf/ap-card")
def pdf_ap_card(vendor_kode: str = Query(...), start_date: str = Query(...), end_date: str = Query(...)):

# routes/report_pdf_api.py:625-630
@router.get("/api/reports/pdf/tax/commercial")
def pdf_commercial_tax(
    start_date: str = Query(...), 
    end_date: str = Query(...),
    tax_filter: Optional[str] = None
):

# routes/report_pdf_api.py:701-705
@router.get("/api/reports/pdf/tax/reconciliation")
def pdf_tax_reconciliation(
    start_date: str = Query(...), 
    end_date: str = Query(...)
):

# routes/report_pdf_api.py:2403-2404
@router.get("/api/purchase/invoices/{kode}/ap-voucher-preview")
def preview_ap_voucher_pdf(kode: str, output_format: str = "PDF"):

# routes/report_pdf_api.py:2420-2421
@router.post("/api/purchase/invoices/{kode}/ap-voucher-print")
def print_ap_voucher_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):

# routes/report_pdf_api.py:2565-2566
@router.get("/api/purchase/payments-out/{kode}/disbursement-preview")
def preview_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF"):

# routes/report_pdf_api.py:2582-2583
@router.post("/api/purchase/payments-out/{kode}/disbursement-print")
def print_purchase_payment_disbursement_pdf(kode: str, output_format: str = "PDF", user: dict = Depends(get_current_user)):

# routes/report_pdf_api.py:2998-3005
@router.get("/api/purchase/reports/invoice-register/pdf")
def get_purchase_invoice_register_pdf(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    vendor_kode: Optional[str] = None,
    status: Optional[str] = None,
    output_format: str = "PDF"
):

# routes/report_pdf_api.py:3293-3300
@router.get("/api/purchase/reports/slip-klip/data")
def get_purchase_slip_klip_data(
    start_kode: Optional[str] = None,
    end_kode: Optional[str] = None,
    kodes: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):

# routes/report_pdf_api.py:3319-3328
@router.post("/api/purchase/reports/slip-klip/print")
def print_purchase_slip_klip(
    start_kode: Optional[str] = None,
    end_kode: Optional[str] = None,
    kodes: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    output_format: str = "PDF",
    user: dict = Depends(get_current_user),
):
```

#### G. `routes/tax_api.py` (1077 baris — `FROZEN`, subset Pajak Komersial & P2P)
Filter `branch_id`: Endpoint `/commercial-settlements/*` memakai `get_current_branch_id(c)` (`L986`, `L1005`, `L1014`, `L1025`, `L1037`, `L1058`). Write master `/rates` & `/jenis` memakai `_assert_hq_only(c)`.
```python
# routes/tax_api.py:979-984
@router.get("/commercial-settlements/preview")
def get_commercial_settlement_preview_endpoint(
    periode: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    category: str = Query(...),
    user: dict = Depends(get_current_user),
):

# routes/tax_api.py:990-997
@router.get("/commercial-settlements")
def get_commercial_settlements_list_endpoint(
    periode: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
    category: Optional[str] = Query(None),
    limit: int = Query(500, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):

# routes/tax_api.py:1011-1012
@router.get("/commercial-settlements/{kode}")
def get_commercial_settlement_detail_endpoint(kode: str, user: dict = Depends(get_current_user)):

# routes/tax_api.py:1018-1022
@router.post("/commercial-settlements")
def post_commercial_settlement_create_endpoint(
    b: CommercialTaxSettlementCreateBody,
    user: dict = Depends(get_current_user),
):

# routes/tax_api.py:1029-1034
@router.post("/commercial-settlements/{kode}/post")
def post_commercial_settlement_execute_endpoint(
    kode: str,
    b: CommercialTaxSettlementPostBody,
    user: dict = Depends(get_current_user),
):

# routes/tax_api.py:1050-1055
@router.post("/commercial-settlements/{kode}/void")
def post_commercial_settlement_void_endpoint(
    kode: str,
    b: CommercialTaxSettlementVoidBody,
    user: dict = Depends(get_current_user),
):
```

#### H. `routes/reports_api.py` (1078 baris — `FROZEN`, subset AP & Pajak) & `routes/material_procurement_report_api.py` (778 baris — `NON-FROZEN`)
Filter `branch_id`: Semua route di bawah memakai `get_current_branch_id(c)` dan guard `require_module_view("reports")`.
```python
# routes/reports_api.py:105-106
@router.get("/api/reports/kartu-hutang")
def rep_ap_sum(year: Optional[str] = None, month: Optional[str] = None):

# routes/reports_api.py:123-124
@router.get("/api/reports/rekap-pajak")
def rep_pajak(year: str = Query(...), month: Optional[str] = None):

# routes/reports_api.py:390-395
@router.get("/api/reports/tax-summary")
def rep_tax_summary(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    jenis_pajak: Optional[str] = Query(None, description="Filter kode/jenis pajak, contoh: PPH23, PPH4A2, PPN"),
):

# routes/reports_api.py:777-782
@router.get("/api/reports/ap")
def rep_ap(
    vendor_kode: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):

# routes/material_procurement_report_api.py:606-613
@router.get("/api/reports/material-procurement")
def get_material_procurement_report(

# routes/material_procurement_report_api.py:626-633
@router.get("/api/reports/material-procurement/excel")
def export_material_procurement_excel(
```

---

## BAGIAN 3 — PETA SKEMA DBV-87 & KONDISI DATA AKTUAL PRODUCTION (`mode=ro`)

### 3.1 Objek `sqlite_master` Terkait Siklus P2P

Hasil kueri `sqlite3.connect("file:dbx/coffee - REMBRANDT.db?mode=ro", uri=True)`:
- **Versi skema aktif (`schema_version`):**
  `[(74, '2026-10-30 07:39:34', 'DBV-74: semantic-key NOT NULL, branch-safe bank imports, normalized references', None), (75, ...), (76, ...), (80, ...), (81, ...), (82, ...), (83, ...), (84, ...), (85, ...), (86, ...), (87, '2026-10-30 07:39:34', 'DBV-87: Tabel mandiri kwitansi, project_contract_addendums, vendor_contracts, vendor_contract_billings', None)]`
- **Tabel inti P2P:** `vendors`, `vendor_bank_accounts`, `vendor_contracts`, `vendor_contract_billings`, `purchase_orders`, `purchase_order_lines`, `purchase_invoices`, `purchase_invoice_lines`, `purchase_invoice_line_taxes`, `payment_out_header`, `payment_out_lines`.
- **Tabel master/pajak/referensi P2P:** `payment_terms`, `payment_methods`, `sumber_dana`, `tax_jenis`, `tax_rates`, `tax_ledger_entries`, `tax_settlement_header`, `tax_settlement_lines`.
- **Tabel lintas-modul bersinggungan P2P:** `journal_header`, `journal_lines`, `coa`, `coa_categories`, `cost_centers`, `inv_items`, `inv_categories`, `inv_locations`, `inv_lots`, `inv_movements`, `inv_movement_lines`, `inv_stock_balances`, `inv_valuation_balances`, `rab_komponen`, `bank_accounts`, `bank_statements`, `bank_statement_lines`, `petty_cash`, `petty_cash_lines`, `period_lock`, `document_print_log`, `audit_log`.
- **Index non-autoindex P2P:** `idx_vc_cc`, `idx_vc_vendor`, `idx_vcb_cc`, `idx_vcb_contract`, `idx_vcb_vendor`.
- **Trigger & View P2P:** Tidak ada `VIEW` di seluruh DB; trigger hanya ada pada `bank_reconciliation_header` (`trg_brh_no_delete`, `trg_brh_no_update`) dan `document_print_log` (`trg_dpl_no_delete`, `trg_dpl_no_update`).

### 3.2 DDL `CREATE` Verbatim Utuh (0 `...`) Seluruh Tabel & Index Inti P2P

```sql
-- 1. vendors
CREATE TABLE vendors (
        kode           TEXT PRIMARY KEY NOT NULL,
        nama           TEXT NOT NULL,
        kontak_nama    TEXT DEFAULT '',
        kontak_jabatan TEXT DEFAULT '',
        alamat         TEXT DEFAULT '',
        kota           TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        provinsi       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        kode_pos       TEXT DEFAULT '', -- E-Faktur/E-Bupot DJP Compliance
        npwp           TEXT DEFAULT '',
        no_telp        TEXT DEFAULT '',
        email          TEXT DEFAULT '',
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        nominal_limit_kredit INTEGER DEFAULT 0,
        bank_nama      TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_rekening  TEXT DEFAULT '', -- TO BE DEPRECATED
        bank_atas_nama TEXT DEFAULT '', -- TO BE DEPRECATED
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        is_pkp         INTEGER NOT NULL DEFAULT 0,
        default_wht_jenis TEXT DEFAULT '',
        is_active      INTEGER NOT NULL DEFAULT 1,
        anchor_1       TEXT DEFAULT NULL,
        anchor_2       TEXT DEFAULT NULL,
        created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by     TEXT DEFAULT 'system',
        updated_at     TEXT DEFAULT NULL,
        updated_by     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    )

-- 2. vendor_bank_accounts
CREATE TABLE vendor_bank_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vendor_kode TEXT NOT NULL REFERENCES vendors(kode) ON DELETE CASCADE,
        bank_kode TEXT NOT NULL REFERENCES master_banks(kode),
        nomor_rekening TEXT NOT NULL,
        atas_nama TEXT NOT NULL,
        is_primary INTEGER DEFAULT 0,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_02 TEXT DEFAULT NULL
    )

-- 3. vendor_contracts + indexes
CREATE TABLE vendor_contracts (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        tanggal_mulai            TEXT DEFAULT '',
        tanggal_selesai          TEXT DEFAULT '',
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        rab_item_kode            TEXT DEFAULT NULL REFERENCES rab_item(kode) ON DELETE SET NULL,
        rab_komponen_kode        TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        coa_kode                 TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        uraian                   TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen > 0),
        dp_persen                REAL NOT NULL DEFAULT 0 CHECK (dp_persen >= 0 AND dp_persen <= 100),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        masa_pemeliharaan_hari   INTEGER NOT NULL DEFAULT 0 CHECK (masa_pemeliharaan_hari >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','AKTIF','SELESAI','VOID')),
        approved_at              TEXT DEFAULT NULL,
        approved_by              TEXT DEFAULT NULL,
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL
    )
CREATE INDEX idx_vc_cc ON vendor_contracts(cost_center, status)
CREATE INDEX idx_vc_vendor ON vendor_contracts(vendor_kode, status)

-- 4. vendor_contract_billings + indexes
CREATE TABLE vendor_contract_billings (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        vendor_contract_kode     TEXT NOT NULL REFERENCES vendor_contracts(kode) ON DELETE RESTRICT,
        vendor_kode              TEXT NOT NULL REFERENCES vendors(kode) ON DELETE RESTRICT,
        cost_center              TEXT NOT NULL REFERENCES cost_centers(kode) ON DELETE RESTRICT,
        tipe                     TEXT NOT NULL CHECK (tipe IN ('DP','TERMIN','LANGSUNG','RETENSI')),
        termin_ke                INTEGER NOT NULL DEFAULT 1 CHECK (termin_ke >= 1),
        source_billing_kode      TEXT DEFAULT NULL REFERENCES vendor_contract_billings(kode) ON DELETE RESTRICT,
        no_ref_eksternal         TEXT DEFAULT '',
        no_bap                   TEXT DEFAULT '',
        tanggal_bap              TEXT DEFAULT '',
        keterangan               TEXT DEFAULT '',
        nilai_kontrak_sen        INTEGER NOT NULL DEFAULT 0 CHECK (nilai_kontrak_sen >= 0),
        progres_persen           REAL NOT NULL DEFAULT 0 CHECK (progres_persen >= 0 AND progres_persen <= 100),
        bruto_prestasi_sen       INTEGER NOT NULL DEFAULT 0 CHECK (bruto_prestasi_sen >= 0),
        dp_mode                  TEXT NOT NULL DEFAULT 'NONE'
                                 CHECK (dp_mode IN ('NONE','DP_AMORTISASI','DP_SEBAGAI_TERMIN','CUSTOM_NOMINAL')),
        dp_potongan_persen       REAL NOT NULL DEFAULT 0 CHECK (dp_potongan_persen >= 0 AND dp_potongan_persen <= 100),
        dp_potongan_sen          INTEGER NOT NULL DEFAULT 0 CHECK (dp_potongan_sen >= 0),
        retensi_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (retensi_enabled IN (0,1)),
        retensi_persen           REAL NOT NULL DEFAULT 0 CHECK (retensi_persen >= 0 AND retensi_persen <= 100),
        retensi_potongan_sen     INTEGER NOT NULL DEFAULT 0 CHECK (retensi_potongan_sen >= 0),
        is_retensi_claimed       INTEGER NOT NULL DEFAULT 0 CHECK (is_retensi_claimed IN (0,1)),
        dpp_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (dpp_sen >= 0),
        ppn_enabled              INTEGER NOT NULL DEFAULT 0 CHECK (ppn_enabled IN (0,1)),
        tarif_bp                 INTEGER NOT NULL DEFAULT 0 CHECK (tarif_bp >= 0 AND tarif_bp <= 10000),
        ppn_sen                  INTEGER NOT NULL DEFAULT 0 CHECK (ppn_sen >= 0),
        no_faktur_pajak          TEXT DEFAULT '',
        tax_jenis_kode           TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        potongan_pph_sen         INTEGER NOT NULL DEFAULT 0 CHECK (potongan_pph_sen >= 0),
        no_bukti_potong          TEXT DEFAULT '',
        nominal_tagihan_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_tagihan_sen >= 0),
        nominal_cair_sen         INTEGER NOT NULL DEFAULT 0 CHECK (nominal_cair_sen >= 0),
        status                   TEXT NOT NULL DEFAULT 'DRAFT'
                                 CHECK (status IN ('DRAFT','POSTED','VOID')),
        tanggal_cair             TEXT DEFAULT '',
        payment_method_kode      TEXT DEFAULT NULL REFERENCES payment_methods(kode) ON DELETE RESTRICT,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        ref_bank_index           TEXT DEFAULT NULL,
        journal_kode             TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        reversal_journal_kode    TEXT DEFAULT NULL REFERENCES journal_header(kode) ON DELETE RESTRICT,
        posted_at                TEXT DEFAULT '',
        posted_by                TEXT DEFAULT '',
        void_at                  TEXT DEFAULT NULL,
        void_by                  TEXT DEFAULT NULL,
        void_reason              TEXT DEFAULT '',
        print_count              INTEGER NOT NULL DEFAULT 0,
        last_printed_at          TEXT NOT NULL DEFAULT '',
        version                  INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
        is_active                INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
        is_synced                INTEGER NOT NULL DEFAULT 0 CHECK (is_synced IN (0,1)),
        synced_at                TEXT DEFAULT NULL,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL,
        created_at               TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT NOT NULL DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        FOREIGN KEY (ref_bank_index, branch_id)
            REFERENCES bank_statements(index_id, branch_id) ON DELETE RESTRICT,
        CHECK (nominal_tagihan_sen = dpp_sen + ppn_sen),
        CHECK (nominal_cair_sen = nominal_tagihan_sen - potongan_pph_sen)
    )
CREATE INDEX idx_vcb_cc ON vendor_contract_billings(cost_center, status)
CREATE INDEX idx_vcb_contract ON vendor_contract_billings(vendor_contract_kode, status)
CREATE INDEX idx_vcb_vendor ON vendor_contract_billings(vendor_kode, status)

-- 5. purchase_orders
CREATE TABLE purchase_orders (
        kode          TEXT PRIMARY KEY NOT NULL,
        tanggal       TEXT NOT NULL,
        tanggal_jatuh TEXT DEFAULT '',
        vendor_kode   TEXT NOT NULL REFERENCES vendors(kode),
        payment_term_kode TEXT DEFAULT NULL REFERENCES payment_terms(kode),
        tanggal_target_kirim TEXT DEFAULT '',
        alamat_pengiriman TEXT DEFAULT '',
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        total         INTEGER NOT NULL DEFAULT 0,
        status        TEXT DEFAULT 'DRAFT',
        keterangan    TEXT DEFAULT '',
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by    TEXT DEFAULT 'system',
        is_synced     INTEGER NOT NULL DEFAULT 0,
        synced_at     TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )

-- 6. purchase_order_lines
CREATE TABLE purchase_order_lines (
        header_kode TEXT NOT NULL REFERENCES purchase_orders(kode) ON DELETE CASCADE,
        id          INTEGER NOT NULL,
        keterangan  TEXT DEFAULT '',
        harga       INTEGER DEFAULT 0,
        coa_kode    TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        cost_center TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )

-- 7. purchase_invoices
CREATE TABLE purchase_invoices (
        kode                  TEXT PRIMARY KEY NOT NULL,
        tanggal               TEXT NOT NULL,
        tanggal_jatuh         TEXT DEFAULT '',
        vendor_kode           TEXT NOT NULL REFERENCES vendors(kode),
        cost_center           TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        mata_uang_kode        TEXT DEFAULT 'IDR',
        kurs                  TEXT NOT NULL DEFAULT '1.00',
        total_before_tax      INTEGER NOT NULL DEFAULT 0,
        total_tax             INTEGER NOT NULL DEFAULT 0,
        total                 INTEGER NOT NULL DEFAULT 0,
        status                TEXT DEFAULT 'OUTSTANDING',
        location_kode         TEXT DEFAULT NULL REFERENCES inv_locations(kode),
        keterangan            TEXT DEFAULT '',
        journal_kode          TEXT DEFAULT '',
        no_surat_jalan        TEXT DEFAULT '',
        no_ref_eksternal      TEXT DEFAULT '',
        no_faktur_pajak       TEXT DEFAULT '',
        po_kode               TEXT DEFAULT NULL REFERENCES purchase_orders(kode) ON DELETE SET NULL,
        nota_fisik_status     TEXT NOT NULL DEFAULT 'BELUM'
                              CHECK (nota_fisik_status IN ('BELUM', 'ADA', 'HILANG')),
        nota_fisik_catatan    TEXT,
        created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by            TEXT DEFAULT 'system',
        updated_at            TEXT DEFAULT NULL,
        updated_by            TEXT DEFAULT NULL,
        version               INTEGER NOT NULL DEFAULT 1,
        is_active             INTEGER DEFAULT 1,
        anchor_1              TEXT DEFAULT NULL,
        anchor_2              TEXT DEFAULT NULL,
        branch_id             INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01               TEXT DEFAULT NULL,
        is_synced             INTEGER NOT NULL DEFAULT 0,
        synced_at             TEXT DEFAULT NULL,
        link_02               TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )

-- 8. purchase_invoice_lines
CREATE TABLE purchase_invoice_lines (
        header_kode   TEXT NOT NULL REFERENCES purchase_invoices(kode) ON DELETE RESTRICT,
        id            INTEGER NOT NULL,
        coa_kode      TEXT NOT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        cost_center   TEXT DEFAULT NULL REFERENCES cost_centers(kode) ON DELETE SET NULL,
        nominal       INTEGER NOT NULL DEFAULT 0,
        nominal_diskon INTEGER DEFAULT 0,
        diskon_id     INTEGER DEFAULT NULL REFERENCES discounts(id) ON DELETE SET NULL,
        keterangan    TEXT DEFAULT '',
        inv_item_kode TEXT DEFAULT NULL REFERENCES inv_items(kode) ON DELETE SET NULL,
        lot_id       INTEGER REFERENCES inv_lots(id),
        qty          REAL,
        satuan       TEXT,
        rab_komponen_kode TEXT DEFAULT NULL REFERENCES rab_komponen(kode) ON DELETE SET NULL,
        rab_ref_meta  TEXT DEFAULT '',
        branch_id    INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )

-- 9. purchase_invoice_line_taxes
CREATE TABLE purchase_invoice_line_taxes (
        invoice_kode  TEXT NOT NULL,
        line_id       INTEGER NOT NULL,
        tax_rate_kode TEXT NOT NULL REFERENCES tax_rates(kode) ON DELETE RESTRICT,
        tax_nominal   INTEGER NOT NULL DEFAULT 0,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (invoice_kode, line_id, tax_rate_kode),
        FOREIGN KEY (invoice_kode, line_id) REFERENCES purchase_invoice_lines(header_kode, id) ON DELETE RESTRICT
    )

-- 10. payment_out_header
CREATE TABLE payment_out_header (
        kode               TEXT PRIMARY KEY NOT NULL,
        tanggal            TEXT NOT NULL,
        vendor_kode        TEXT DEFAULT NULL REFERENCES vendors(kode),
        employee_kode      TEXT DEFAULT NULL REFERENCES employees(kode),
        worker_kode        TEXT DEFAULT NULL REFERENCES workers(kode),
        payment_method_kode TEXT NOT NULL REFERENCES payment_methods(kode),
        bank_account_kode  TEXT DEFAULT NULL REFERENCES bank_accounts(kode), -- opsional, untuk pembayaran via bank
        mata_uang_kode     TEXT DEFAULT 'IDR',
        kurs               TEXT NOT NULL DEFAULT '1.00',
        nominal_total      INTEGER NOT NULL DEFAULT 0,
        keterangan         TEXT DEFAULT '',
        no_ref_eksternal   TEXT DEFAULT '',
        journal_kode       TEXT DEFAULT NULL REFERENCES journal_header(kode),
        status             TEXT DEFAULT 'DRAFT',
        sumber_dana_kode   TEXT DEFAULT NULL REFERENCES sumber_dana(kode),
        status_pencairan   TEXT NOT NULL DEFAULT 'TIDAK_BERLAKU'
                           CHECK(status_pencairan IN ('TIDAK_BERLAKU','GIRO_DITERBITKAN','GIRO_CAIR')),
        created_at         TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by         TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL,
    anchor_1 TEXT DEFAULT NULL,
    anchor_2 TEXT DEFAULT NULL,
    print_count INTEGER DEFAULT 0,
    last_printed_at TEXT DEFAULT ''
    )

-- 11. payment_out_lines
CREATE TABLE payment_out_lines (
        header_kode          TEXT NOT NULL REFERENCES payment_out_header(kode) ON DELETE RESTRICT,
        id                   INTEGER NOT NULL,
        purchase_invoice_kode TEXT DEFAULT NULL REFERENCES purchase_invoices(kode),
        kasbon_kode          TEXT DEFAULT NULL REFERENCES kasbon(kode),
        nominal_alokasi      INTEGER NOT NULL DEFAULT 0,
        keterangan           TEXT DEFAULT '',
        branch_id            INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        created_at           TEXT DEFAULT CURRENT_TIMESTAMP,
        link_02 TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )

-- 12. tax_jenis, tax_rates, tax_ledger_entries, tax_settlement_header, tax_settlement_lines
CREATE TABLE tax_jenis (
        kode         TEXT PRIMARY KEY NOT NULL,
        label        TEXT NOT NULL,
        requires_pkp INTEGER NOT NULL DEFAULT 0,
        is_active    INTEGER NOT NULL DEFAULT 1,
        default_coa_kode TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE SET NULL,
        anchor_1     TEXT DEFAULT NULL,
        anchor_2     TEXT DEFAULT NULL,
        created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by   TEXT DEFAULT 'system',
        updated_at   TEXT DEFAULT NULL,
        updated_by   TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    )

CREATE TABLE tax_rates (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        kode            TEXT UNIQUE NOT NULL,
        nama            TEXT NOT NULL,
        jenis           TEXT NOT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        tarif_bp        INTEGER NOT NULL DEFAULT 0,
        coa_kode        TEXT DEFAULT NULL REFERENCES coa(kode) ON DELETE RESTRICT,
        berlaku_mulai   TEXT NOT NULL,
        is_active       INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by      TEXT DEFAULT 'system',
        updated_at      TEXT DEFAULT NULL,
        updated_by      TEXT DEFAULT NULL,
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    )

CREATE TABLE tax_ledger_entries (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        no_dokumen          TEXT NOT NULL,
        modul_sumber        TEXT DEFAULT '',
        partner_kode        TEXT DEFAULT '',
        npwp_saat_transaksi TEXT DEFAULT '',
        dpp_sen             INTEGER NOT NULL DEFAULT 0,
        tarif_bps           INTEGER NOT NULL DEFAULT 0,
        tax_nominal_sen     INTEGER NOT NULL DEFAULT 0,
        tax_jenis_kode      TEXT DEFAULT NULL REFERENCES tax_jenis(kode) ON DELETE RESTRICT,
        created_at          TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by          TEXT DEFAULT 'system',
        branch_id INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        link_01 TEXT DEFAULT NULL,
        link_02 TEXT DEFAULT NULL
    )

CREATE TABLE tax_settlement_header (
        kode                     TEXT PRIMARY KEY NOT NULL,
        tanggal                  TEXT NOT NULL,
        periode                  TEXT NOT NULL,
        keterangan               TEXT DEFAULT '',
        status                   TEXT DEFAULT 'Draft',
        journal_ref_posting_kode TEXT DEFAULT NULL,
        version                  INTEGER NOT NULL DEFAULT 1,
        branch_id                INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1                 TEXT DEFAULT NULL,
        anchor_2                 TEXT DEFAULT NULL,
        created_at               TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by               TEXT DEFAULT 'system',
        updated_at               TEXT DEFAULT NULL,
        updated_by               TEXT DEFAULT NULL,
        bank_account_kode        TEXT DEFAULT NULL REFERENCES bank_accounts(kode) ON DELETE RESTRICT,
        sumber_dana_kode         TEXT DEFAULT NULL REFERENCES sumber_dana(kode) ON DELETE RESTRICT,
        link_01                  TEXT DEFAULT NULL,
        link_02                  TEXT DEFAULT NULL
    )

CREATE TABLE tax_settlement_lines (
        header_kode        TEXT NOT NULL REFERENCES tax_settlement_header(kode) ON DELETE RESTRICT,
        id                 INTEGER NOT NULL,
        source_type        TEXT NOT NULL,
        source_kode        TEXT NOT NULL,
        person_kode        TEXT NOT NULL,
        kat_emp            TEXT NOT NULL,
        nominal_bruto_sen      INTEGER NOT NULL DEFAULT 0 CHECK (nominal_bruto_sen >= 0),
        pot_bpjs_kes_sen       INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_kes_sen >= 0),
        pot_bpjs_tk_sen        INTEGER NOT NULL DEFAULT 0 CHECK (pot_bpjs_tk_sen >= 0),
        pot_pph21_sen          INTEGER NOT NULL DEFAULT 0 CHECK (pot_pph21_sen >= 0),
        beban_bpjs_kes_er_sen  INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_kes_er_sen >= 0),
        beban_bpjs_tk_er_sen   INTEGER NOT NULL DEFAULT 0 CHECK (beban_bpjs_tk_er_sen >= 0),
        branch_id              INTEGER NOT NULL DEFAULT 0 REFERENCES branches(branch_id),
        anchor_1               TEXT DEFAULT NULL,
        anchor_2               TEXT DEFAULT NULL,
        created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
        created_by             TEXT DEFAULT 'system',
        updated_at             TEXT DEFAULT NULL,
        updated_by             TEXT DEFAULT NULL,
        link_01                TEXT DEFAULT NULL,
        link_02                TEXT DEFAULT NULL,
        PRIMARY KEY (header_kode, id)
    )
```

### 3.3 Kondisi Data Aktual Production (`mode=ro`)

Output mentah kueri `COUNT(*)`, `MIN`/`MAX` tanggal, dan `GROUP BY`:
```text
=== vendors | COUNT=17 ===
  GROUP: {'is_active': 1, 'is_pkp': 0, 'default_wht_jenis': '', 'branch_id': 10000, 'cnt': 17}
=== vendor_bank_accounts | COUNT=0 ===
=== vendor_contracts | COUNT=0 ===
=== vendor_contract_billings | COUNT=0 ===
=== purchase_orders | COUNT=0 ===
=== purchase_order_lines | COUNT=0 ===
=== purchase_invoices | COUNT=4 ===
  tanggal: MIN=2026-09-14 MAX=2026-10-08
  GROUP: {'status': 'LUNAS', 'nota_fisik_status': 'BELUM', 'is_active': 1, 'branch_id': 10000, 'cnt': 3}
  GROUP: {'status': 'OUTSTANDING', 'nota_fisik_status': 'BELUM', 'is_active': 1, 'branch_id': 10000, 'cnt': 1}
=== purchase_invoice_lines | COUNT=10 ===
  GROUP: {'branch_id': 10000, 'cnt': 10}
=== purchase_invoice_line_taxes | COUNT=0 ===
=== payment_out_header | COUNT=39 ===
  tanggal: MIN=2026-09-14 MAX=2026-11-09
  GROUP: {'status': 'POSTED', 'status_pencairan': 'TIDAK_BERLAKU', 'payment_method_kode': 'TRANSFER', 'branch_id': 10000, 'cnt': 34}
  GROUP: {'status': 'POSTED', 'status_pencairan': 'TIDAK_BERLAKU', 'payment_method_kode': 'KAS_KECIL', 'branch_id': 10000, 'cnt': 3}
  GROUP: {'status': 'VOID', 'status_pencairan': 'TIDAK_BERLAKU', 'payment_method_kode': 'TRANSFER', 'branch_id': 10000, 'cnt': 2}
=== payment_out_lines | COUNT=3 ===
  GROUP: {'branch_id': 10000, 'cnt': 3}
=== tax_jenis | COUNT=4 ===
  GROUP: {'kode': 'BPJS', 'label': 'BPJS', 'requires_pkp': 0, 'is_active': 1, 'default_coa_kode': None, 'cnt': 1}
  GROUP: {'kode': 'PB1', 'label': 'PB1', 'requires_pkp': 0, 'is_active': 1, 'default_coa_kode': None, 'cnt': 1}
  GROUP: {'kode': 'PPH', 'label': 'PPh', 'requires_pkp': 0, 'is_active': 1, 'default_coa_kode': None, 'cnt': 1}
  GROUP: {'kode': 'PPN', 'label': 'PPN', 'requires_pkp': 1, 'is_active': 1, 'default_coa_kode': None, 'cnt': 1}
=== tax_rates | COUNT=31 ===
  (Aktif komersial P2P: PPN tarif_bp=1100 coa_kode=None; PPH23-JASA tarif_bp=200 coa_kode='2230012';
   PPH4A2-KONSTR-KECIL tarif_bp=175 coa_kode='2230013'; PPH4A2-KONSTR-NON tarif_bp=400 coa_kode='2230013';
   PPH21-VENDOR tarif_bp=500 coa_kode='2230015')
=== tax_ledger_entries | COUNT=0 ===
=== tax_settlement_header | COUNT=0 ===
=== tax_settlement_lines | COUNT=0 ===
=== payment_terms | COUNT=7 === (COD, NET 7, NET 14, NET 30, NET 45, NET 60, NET 90)
=== payment_methods | COUNT=5 === (CASH_BANK, KAS_KECIL, POTONG_DP, TRANSFER, TUNAI)
=== sumber_dana | COUNT=2 === (SD-BNKRMB-BCA001 -> 1110010, SD-KAS -> 1100010)
```
Pembagian `payment_out_header` (`39` baris): `with_vendor: 3` (`PAYRMB-2609-008`, `PAYRMB-2609-009`, `PAYRMB-2610-005` — ketiganya `KAS_KECIL`), `emp_only: 10`, `worker_only: 25`, `none_party: 1`.

### 3.4 Deteksi Kodrat Wadah / Tabel Menganggur & Sinkronisasi Kode vs Skema

1. **Tabel DBV-87 tanpa rute/service/UI aktif (Menganggur):**
   - `vendor_contracts` (`0` baris) dan `vendor_contract_billings` (`0` baris): Diciptakan di `migrations/runner.py:2826-2942`, terdaftar di `core/database/verifier.py:62-63`, `config/numbering_defaults.json:355-370` (`SPKRMB`, `KWSRMB`), dan dicek di `routes/coa_api.py:567-579` (`precheck`), **namun tidak memiliki satu pun route API, service, atau halaman React di `frontend-v2/`**.
   - `vendor_bank_accounts` (`0` baris): Tidak ada satupun endpoint atau UI di `routes/partner_api.py` maupun `VendorsPage.jsx` yang membaca/menulis tabel ini; `routes/partner_api.py` masih memakai kolom legacy `bank_nama`, `bank_rekening`, `bank_atas_nama` pada tabel `vendors` (`L142, L176`).
2. **Ketidakseimbangan Wadah `payment_out_header` (Multi-Domain Campuran):**
   - `payment_out_header` (`39` baris) dipakai bersama oleh P2P Vendor (`3` baris) **dan** Payroll/Upah/Gaji/Kasbon (`36` baris), sehingga `routes/purchase_api.py:1642-1651` dan `L1826-1830` harus memasang guardrail isolasi domain (`Flaw #10 Domain Leakage`).
   - Sebaliknya, `payment_out_header` memiliki kolom `sumber_dana_kode` & `status_pencairan` (`TIDAK_BERLAKU` / `GIRO_DITERBITKAN` / `GIRO_CAIR`) di DDL, tetapi `routes/purchase_api.py` (`create_payment_out` & `create_instant_cash`) tidak pernah mengisi maupun membaca `sumber_dana_kode` atau `status_pencairan`.
3. **Wadah yang Tidak Ada di Skema maupun Kode Aktif:**
   - **Vendor Down Payment (DP Vendor):** Tidak ada tabel/endpoint dedicated untuk pembuatan DP Vendor (berbeda dengan AR yang memiliki `customer_dp_api.py` & `payment_in_header` ber-`anchor_1='DP'`). `_get_vendor_dp_balance_sen` (`routes/purchase_api.py:1271-1288`) hanya membaca agregasi `journal_lines` (`coa_kode=akun_um_vendor`, `vendor_kode=?`).
   - **Retur Pembelian / Nota Debit Vendor:** Tidak ada tabel `purchase_returns` / endpoint retur pembelian ke vendor (`routes/inventory_return_api.py` khusus untuk pengembalian material proyek ke gudang `/api/inventory/project-returns`).
   - **Goods Receipt Note (GRN) Mandiri:** Tidak ada tabel GRN terpisah; penerimaan barang gudang terjadi otomatis atomik saat `POST /api/purchase/invoices` / `instant-cash` melalui `execute_invoice_inventory_flow`.
   - **Aging Hutang (AP Aging) & Register Payment Out PDF:** `routes/reports_api.py` hanya memiliki `kartu-hutang` (`accounts_payable_summary`) & `ap` (`accounts_payable_card`) berbasis GL `journal_lines`, belum ada endpoint/laporan umur jatuh tempo hutang (`tanggal_jatuh`).
4. **Ketidaksinkronan Kolom & Status antara Kode & Skema:**
   - `purchase_invoices` di DDL memiliki `status DEFAULT 'OUTSTANDING'` (lahir langsung posted tanpa fase `DRAFT` di `create_invoice` — `routes/period_routes.py:195-199` mencatat hal ini).
   - `create_instant_cash` (`routes/purchase_api.py:2388`) menulis `journal_header.source_type = 'payments'` (string legacy nama tabel lama), sedangkan `_create_payment_out_core` (`L1543`) menulis `source_type = 'payment_out_header'`.
   - `create_instant_cash` (`L2086-2104`) mengabaikan `b.payment_method_kode` untuk penentuan bank dan selalu memanggil `verify_and_claim_bank_statement` (`L2063-2072`, wajib `ref_bank_index` arah `'DB'`).

---

## BAGIAN 4 — PETA BLAST RADIUS & TITIK SENTUH LINTAS-MODUL

### 4.1 Alur Hidup Dokumen P2P Aktual (Hulu $\rightarrow$ Hilir)

```text
[Master Data (HQ Only)]
  vendors (routes/partner_api.py) + inv_items/inv_categories (routes/inventory_api.py) + tax_rates (routes/tax_api.py)
        │
        ▼ (Opsional — Komitmen Non-GL)
[Purchase Order] purchase_orders + purchase_order_lines (routes/purchase_order_api.py)
  DRAFT ──(post)──▶ OUTSTANDING ──(sync_po_status saat Invoice dibuat/divoid)──▶ OPEN / PARTIAL / CLOSED
        │                                                                      (atau VOID jika belum ada invoice)
        ▼ (Wajib Inv Item)
[Faktur Pembelian / Tunai Langsung] purchase_invoices + lines + line_taxes (routes/purchase_api.py)
  ├─ POST /purchase/invoices ──▶ status langsung OUTSTANDING (Zero-DRAFT)
  │     ├─ po_kode? ──▶ validate_po_link + sync_po_status (core/po_match_service.py)
  │     ├─ FISIK & inv_enabled? ──▶ execute_invoice_inventory_flow(IN) (core/inventory_valuation.py)
  │     │     ├─ Tanpa cost_center: inv_movements(IN) + inv_stock_balances(+) + apply_receipt (WA) + DR COA Persediaan
  │     │     └─ Dengan cost_center: Ghost Movement inv_movements(IN + OUT) + stok neto 0 + DR COA HPP/Beban Proyek
  │     ├─ GL: write_journal(PURCHASE, source_type='purchase_invoices') -> DR Beban/Persediaan (+PPN jika PKP; diserap jika Non-PKP/PB1), CR Hutang Usaha, CR Hutang PPh
  │     └─ Pajak: record_tax_ledger_entry(modul_sumber='purchase') (PPN jika PKP & PPH; Non-PKP PPN & PB1 dilewati)
  └─ POST /purchase/instant-cash ──▶ langsung LUNAS + payment_out_header(POSTED) + klaim bank_statements(STAGING->POSTED)
        │
        ▼ (Pelunasan Hutang Usaha — Terpisah)
[Pelunasan Hutang] payment_out_header + payment_out_lines (routes/purchase_api.py:1305-1613)
  ├─ TRANSFER / CASH / TUNAI ──▶ DR Hutang Usaha / CR Bank atau Kas (tanpa klaim bank_statements otomatis; klaim via Rekonsiliasi Bank)
  ├─ POTONG_DP ──▶ cek saldo journal_lines(akun_um_vendor, vendor_kode) -> DR Hutang Usaha / CR Uang Muka Vendor
  └─ KAS_KECIL ──▶ auto-drain FIFO petty_cash(KELUAR, OUTSTANDING/PARTIAL) + insert petty_cash_lines -> DR Hutang Usaha / CR Kas Kecil
        │
        ▼ (Pembatalan Non-Destructive)
[Void & Reversal]
  ├─ DELETE /purchase/payments-out/{pay_kode} ──▶ unclaim_bank_statement_by_ref -> void_journal -> reverse petty_cash_lines (REV-) -> _update_invoice_status
  └─ DELETE /purchase/invoices/{inv_kode} ──▶ cek payment_out aktif & bank_statements & assert_commercial_tax_not_settled -> _void_movement_core (LIFO) -> void_journal -> reverse_tax_ledger_entries (_void) -> sync_po_status
        │
        ▼ (Hilir Pajak & Pelaporan)
[Setoran Pajak Komersial & Laporan]
  ├─ POST /tax/commercial-settlements (PPN / PPH_AP) ──▶ tax_settlement_header(anchor_1='COMMERCIAL') + write_journal(TAX)
  └─ Laporan: Register Pembelian, Slip Klip, Kartu Hutang (GL), Rekap Pajak, Pengadaan Material, Cash Absorption Proyek, Tutup Buku
```

### 4.2 Daftar Lengkap Panggilan Lintas-Modul (*Cross-Module Hooks*)

1. **Buku Besar (GL) & Reversal PSAK 25:**
   - `routes/purchase_api.py:986-995` (`create_invoice`) & `L2331-2340, 2382-2406` (`create_instant_cash`) $\rightarrow$ `core/journal_service.py:write_journal` (`L73`).
   - `routes/purchase_api.py:1538-1548` (`_create_payment_out_core`) $\rightarrow$ `core/journal_service.py:write_journal` (`L73`) & `L1492` $\rightarrow$ `verify_invoice_outstanding` (`core/journal_service.py:696`) & `L1453` $\rightarrow$ `resolve_bank_coa` (`core/journal_service.py:655`).
   - `routes/purchase_api.py:1158` (`void_purchase_invoice`) & `L1717` (`void_payment_out`) $\rightarrow$ `core/journal_service.py:void_journal` (`L77`).
   - `core/commercial_tax_settlement_service.py:1363` (`post_commercial_settlement_payment`) $\rightarrow$ `write_journal`; `L1474` (`void_commercial_settlement`) $\rightarrow$ `void_journal`.
2. **Persediaan / Stok / HPP / Weighted Average:**
   - `routes/purchase_api.py:898-918` (`create_invoice`) & `L2252-2272` (`create_instant_cash`) $\rightarrow$ `core/inventory_valuation.py:execute_invoice_inventory_flow` (`L1050-1206` termasuk `apply_receipt`, `upsert_stock_balance`, `adjust_location_stock_balance`, `adjust_lot_balance`).
   - `routes/purchase_api.py:1147-1153` (`void_purchase_invoice`) $\rightarrow$ `routes/inventory_api.py:_void_movement_core` (`L1357-1518`, memanggil `reverse_movement_value` dan `void_journal`).
   - `routes/inventory_api.py:520-526, 617-618, 1384-1400` memblokir ubah jenis/hapus item yang dipakai `purchase_invoice_lines`/`purchase_order_lines` serta memblokir void langsung movement bertaut faktur pembelian.
3. **Kas, Bank, Kas Kecil & Mutasi Bank (`bank_statements`):**
   - `routes/purchase_api.py:2063-2072` (`create_instant_cash`) $\rightarrow$ `core/audit_links.py:verify_and_claim_bank_statement` (`L102-165`).
   - `routes/purchase_api.py:1709` (`void_payment_out`) $\rightarrow$ `core/audit_links.py:unclaim_bank_statement_by_ref` (`L168-187`) **sebelum** `void_journal`.
   - `routes/purchase_api.py:530` (`get_invoice`) $\rightarrow$ `banking/repositories/statement_repo.py:find_auto_match_candidates` (`L315-326`).
   - `routes/purchase_api.py:1412-1443, 1583-1607` (`_create_payment_out_core` metode `KAS_KECIL`) & `L1659-1783` (`void_payment_out` metode `KAS_KECIL`) membaca/mengisi/mereversal `petty_cash` & `petty_cash_lines` (`REV-<pay_kode>`).
   - `routes/purchase_api.py:1502-1529` (`_create_payment_out_core` untuk `kasbon_kode`) $\rightarrow$ `payroll/services/kasbon_service.py:get_akun_kasbon_by_tipe`.
4. **Proyek / RAB / Aset Tetap:**
   - `routes/purchase_order_api.py:119, 201` & `routes/purchase_api.py:586, 1936` $\rightarrow$ `core/settings.py:assert_active_cost_center` (`L605`).
   - `routes/purchase_api.py:566-567, 1034-1035, 1191-1192, 1918` $\rightarrow$ `core/po_match_service.py` (`validate_po_link`, `validate_placement`, `sync_po_status`).
   - `routes/purchase_order_api.py:426` $\rightarrow$ `core/po_match_service.py:get_variance_report` (`L316-465`, membaca `rab_komponen`, `purchase_order_lines`, `purchase_invoice_lines`, `petty_cash_lines`).
   - Konsumen laporan proyek: `routes/project_cash_absorption_api.py:815-920` (unpaid AP per proyek), `routes/project_profitability_api.py:183-204, 286, 306`.
   - **Aset Tetap (`routes/fixed_asset_api.py`):** 0 panggilan silang dengan P2P (pembelian/kapitalisasi aset tetap tidak terhubung ke `purchase_invoices`).
5. **Pajak (PPN Masukan & PPh AP):**
   - `routes/purchase_api.py:702, 720, 938, 1013` $\rightarrow$ `core/tax_policy.py` (`get_commercial_tax_rate`, `calc_commercial_tax`, `classify_commercial_tax_nature`).
   - `routes/purchase_api.py:983, 1015, 1162, 2328, 2363` $\rightarrow$ `core/tax_helper.py` (`verify_journal_balance`, `record_tax_ledger_entry`, `reverse_tax_ledger_entries`).
   - `routes/purchase_api.py:1088-1102` (`void_purchase_invoice`) $\rightarrow$ `core/commercial_tax_settlement_service.py:assert_commercial_tax_not_settled` (`L1500-1579`).
   - `routes/tax_api.py:979-1059` $\rightarrow$ `core/commercial_tax_settlement_service.py` (`PPN` & `PPH_AP` preview/create/post/void).
6. **Period Lock, Tutup Buku & Master COA:**
   - `routes/purchase_order_api.py:92, 172, 174, 273, 301`, `routes/purchase_api.py:556, 1072, 1321, 1655, 1905, 1907`, `core/journal_service.py:68-69, 168-169, 418` $\rightarrow$ `core/utils/__init__.py:check_period_lock` (`L73`).
   - `core/journal_service.py:154-231` (`void_journal`) menegakkan guard lintas tahun fiskal PSAK 25 (`cross_year_approved=False` $\rightarrow$ HTTP 403).
   - `routes/period_routes.py:212, 409-437, 740` memeriksa `payment_out_header` DRAFT dan merekonsiliasi subledger AP (`purchase_invoices` - `payment_out_lines`) terhadap saldo GL `akun_hutang` per cut-off.
   - `routes/coa_api.py:344-353, 507-579` memeriksa relasi blokir di `vendors`, `purchase_invoice_lines`, `purchase_order_lines`, dan `vendor_contracts`.

### 4.3 Pindai Awal *Red Flag* di Radius P2P

1. **Penggunaan `float` pada Kuantitas / Nominal Limit / Persentase:**
   - DDL DBV-87 memakai `REAL` pada `purchase_order_lines.qty`, `purchase_invoice_lines.qty`, `vendor_contracts.dp_persen`, `vendor_contracts.retensi_persen`, `vendor_contract_billings.progres_persen/dp_potongan_persen/retensi_persen`.
   - `routes/purchase_api.py:62, 80`, `routes/purchase_order_models.py:15, 34`, `routes/purchase_order_api.py:330` (`qty_val = float(...)`, `int(round(harga_sen * qty_val))`), `core/po_match_service.py:123, 186, 188, 211`.
   - `routes/partner_api.py:110, 580` mengembalikan `nominal_limit_kredit` sebagai `float(from_sen(...))`.
   - `routes/purchase_report_api.py:236-237` & `routes/material_procurement_report_api.py:672-674, 716, 761-763` mengkonversi `Decimal`/`from_sen` menjadi `float(...)` untuk Excel.
2. **Kueri SQL Non-ANSI / SQLite-Only:**
   - `substr(...)` di `core/commercial_tax_settlement_service.py:148, 149, 153, 163`, `routes/project_cash_absorption_api.py:832, 835, 852, 855`, `routes/period_routes.py:415, 426, 429, 728, 736`.
   - `INSERT OR IGNORE` di `routes/partner_api.py:60` dan `core/auth.py:242`.
   - Operator konkatenasi string SQLite `'PINV-' || jo.source_kode` di `routes/period_routes.py:740`.
   - Placeholder `?` masih dipakai di seluruh file `FROZEN` P2P (`purchase_api.py`, `purchase_order_api.py`, `partner_api.py`, `gl_engine/reports.py`) serta `routes/material_procurement_report_api.py`.
3. **Hardcode / Daftar Konstanta Kode atau Metode Pembayaran:**
   - `routes/purchase_api.py:192, 194, 1348, 1360, 1386, 1447` men-hardcode kode metode pembayaran `'TRANSFER'`, `'POTONG_DP'`, `'KAS_KECIL'`, `'CASH'`, `'TUNAI'`; `frontend-v2/src/pages/PurchasePaymentsPage.jsx:268` juga memfilter `['TRANSFER', 'CASH', 'POTONG_DP', 'KAS_KECIL']` sehingga metode `'CASH_BANK'` dan `'TUNAI'` dari DB master `payment_methods` tidak tampil secara eksplisit (terserap fallback `CASH`/`TUNAI`).
   - `routes/purchase_api.py:2388` menulis `source_type='payments'` (nama tabel lama yang sudah tidak ada) pada `create_instant_cash`.
   - `core/tax_policy.py:323-327` men-hardcode `CONSTRUCTION_FINAL_BASE_CODES = frozenset({"PPH4A2-KONSTR-KECIL", "PPH4A2-KONSTR-NON", "PPH4A2_KONSTRUKSI"})` untuk klasifikasi PPh Final di hilir AR/komersial.
4. **Celah `branch_id` / Multi-Cabang:**
   - `routes/purchase_api.py:413-420, 520-525, 333` (`_update_invoice_status`, `get_invoices`, `get_invoice`) menjumlahkan `payment_out_lines` berdasarkan `purchase_invoice_kode` tanpa filter `ph.branch_id = ?`, sedangkan `get_summary` (`L1865, 1872`) memfilter `ph.branch_id=?`.
   - `routes/purchase_api.py:775, 901, 2138, 2266` memanggil `get_current_branch_id(c)` berulang per baris, dan `routes/purchase_api.py:1182-1185` (`void_purchase_invoice`) serta `L1719` (`void_payment_out`) melakukan `UPDATE ... WHERE kode=?` tanpa `AND branch_id=?` (meski sudah dicek di awal handler L1064 & L1633).
   - `routes/purchase_api.py:1244-1249` (`update_invoice_nota_fisik`) dan `L1182` tidak memeriksa `c.rowcount == 1` atau memakai `c.lock_transaction_key(...)` pada void invoice/payment.
5. **Void Lintas Tahun Fiskal PSAK 25 Tidak Terekspos:**
   - `void_purchase_invoice` (`L1158`) dan `void_payment_out` (`L1717`) memanggil `void_journal(...)` tanpa parameter `cross_year_approved` atau `reversal_date`, sehingga pembatalan faktur/pembayaran lintas tahun fiskal selalu mentok HTTP 403 di `core/journal_service.py:158-165` tanpa mekanisme persetujuan di endpoint P2P.

---

## BAGIAN 5 — PENILAIAN SIMULASI LOGIKA AKUNTANSI (LEVEL ARSITEKTUR PETA RADIUS)

### 5.1 Sanity Check Silang DB Production (`mode=ro`)

#### Kueri 1 — Keselarasan `purchase_invoices` vs `journal_header` / `journal_lines`:
```sql
SELECT pi.kode, pi.status, pi.total, pi.journal_kode,
       jh.kode AS jh_kode, jh.source_type, jh.is_void,
       COALESCE(SUM(jl.debit),0) AS tot_debit, COALESCE(SUM(jl.kredit),0) AS tot_kredit
FROM purchase_invoices pi
LEFT JOIN journal_header jh ON jh.kode = pi.journal_kode
LEFT JOIN journal_lines jl ON jl.header_kode = jh.kode
GROUP BY pi.kode
ORDER BY pi.kode;
```
Hasil mentah:
```text
{'kode': 'INVRMB-2609-001', 'status': 'LUNAS', 'total': 12000000, 'journal_kode': 'INVRMB-2609-001', 'jh_kode': 'INVRMB-2609-001', 'source_type': 'purchase_invoices', 'is_void': 0, 'tot_debit': 12000000, 'tot_kredit': 12000000}
{'kode': 'INVRMB-2609-002', 'status': 'OUTSTANDING', 'total': 12050000, 'journal_kode': 'INVRMB-2609-002', 'jh_kode': 'INVRMB-2609-002', 'source_type': 'purchase_invoices', 'is_void': 0, 'tot_debit': 12050000, 'tot_kredit': 12050000}
{'kode': 'INVRMB-2610-001', 'status': 'LUNAS', 'total': 4000000, 'journal_kode': 'INVRMB-2610-001', 'jh_kode': 'INVRMB-2610-001', 'source_type': 'purchase_invoices', 'is_void': 0, 'tot_debit': 4000000, 'tot_kredit': 4000000}
{'kode': 'NOTA SISWANTO', 'status': 'LUNAS', 'total': 18000000, 'journal_kode': 'NOTA SISWANTO', 'jh_kode': 'NOTA SISWANTO', 'source_type': 'purchase_invoices', 'is_void': 0, 'tot_debit': 18000000, 'tot_kredit': 18000000}
```

#### Kueri 2 — Keselarasan `payment_out_header` (Vendor) vs `journal_header` / `journal_lines`:
```sql
SELECT poh.kode, poh.status, poh.vendor_kode, poh.nominal_total, poh.journal_kode,
       jh.kode AS jh_kode, jh.source_type, jh.is_void,
       COALESCE(SUM(jl.debit),0) AS tot_debit, COALESCE(SUM(jl.kredit),0) AS tot_kredit
FROM payment_out_header poh
LEFT JOIN journal_header jh ON jh.kode = poh.journal_kode
LEFT JOIN journal_lines jl ON jl.header_kode = jh.kode
WHERE poh.vendor_kode IS NOT NULL OR poh.kode IN (SELECT header_kode FROM payment_out_lines WHERE purchase_invoice_kode IS NOT NULL)
GROUP BY poh.kode
ORDER BY poh.kode;
```
Hasil mentah:
```text
{'kode': 'PAYRMB-2609-008', 'status': 'POSTED', 'vendor_kode': 'SUPRMB-CAS006', 'nominal_total': 18000000, 'journal_kode': 'PAYRMB-2609-008', 'jh_kode': 'PAYRMB-2609-008', 'source_type': 'payment_out_header', 'is_void': 0, 'tot_debit': 18000000, 'tot_kredit': 18000000}
{'kode': 'PAYRMB-2609-009', 'status': 'POSTED', 'vendor_kode': 'SUPRMB-CAS006', 'nominal_total': 12000000, 'journal_kode': 'PAYRMB-2609-009', 'jh_kode': 'PAYRMB-2609-009', 'source_type': 'payment_out_header', 'is_void': 0, 'tot_debit': 12000000, 'tot_kredit': 12000000}
{'kode': 'PAYRMB-2610-005', 'status': 'POSTED', 'vendor_kode': 'SUPRMB-HID002', 'nominal_total': 4000000, 'journal_kode': 'PAYRMB-2610-005', 'jh_kode': 'PAYRMB-2610-005', 'source_type': 'payment_out_header', 'is_void': 0, 'tot_debit': 4000000, 'tot_kredit': 4000000}
```

#### Kueri 3, 4 & 5 — Keseimbangan GL, Orphan Check, Rekonsiliasi Subledger Hutang Usaha (`2200010`) & Ghost Movement:
```sql
-- Kueri 3: Unbalanced GL journals
SELECT jh.kode, jh.source_type, jh.source_kode, jh.tanggal,
       COALESCE(SUM(jl.debit),0) AS d, COALESCE(SUM(jl.kredit),0) AS k
FROM journal_header jh
LEFT JOIN journal_lines jl ON jl.header_kode = jh.kode
GROUP BY jh.kode
HAVING COALESCE(SUM(jl.debit),0) <> COALESCE(SUM(jl.kredit),0);

-- Kueri 4: Orphan checks
SELECT COUNT(*) FROM purchase_invoice_lines pil LEFT JOIN purchase_invoices pi ON pi.kode=pil.header_kode WHERE pi.kode IS NULL;
SELECT COUNT(*) FROM purchase_invoice_line_taxes pilt LEFT JOIN purchase_invoice_lines pil ON pil.header_kode=pilt.invoice_kode AND pil.id=pilt.line_id WHERE pil.header_kode IS NULL;
SELECT COUNT(*) FROM payment_out_lines pol LEFT JOIN payment_out_header poh ON poh.kode=pol.header_kode WHERE poh.kode IS NULL;
SELECT COUNT(*) FROM payment_out_lines pol LEFT JOIN purchase_invoices pi ON pi.kode=pol.purchase_invoice_kode WHERE pol.purchase_invoice_kode IS NOT NULL AND pi.kode IS NULL;

-- Kueri 5: Agregasi journal_lines ber-vendor_kode
SELECT jl.coa_kode, c.nama, COUNT(*) AS cnt, SUM(jl.debit) AS sum_d, SUM(jl.kredit) AS sum_k
FROM journal_lines jl LEFT JOIN coa c ON c.kode=jl.coa_kode
WHERE jl.vendor_kode IS NOT NULL GROUP BY jl.coa_kode;
```
Hasil mentah:
```text
=== SANITY CHECK 3: Unbalanced GL journals for P2P / ALL ===
(0 baris — seluruh jurnal seimbang Debit == Kredit)

=== SANITY CHECK 4: Orphans & Links ===
  orphan pil: 0
  orphan pilt: 0
  orphan pol: 0
  pol bad pi ref: 0

=== SANITY CHECK 5: vendor journal_lines & petty_cash_lines & inv_movements ===
  vendor_jl: {'coa_kode': '2200010', 'nama': 'Hutang Usaha', 'cnt': 7, 'sum_d': 34000000, 'sum_k': 46050000}
  vendor_jl: {'coa_kode': '5500010', 'nama': 'Beban Material Proyek', 'cnt': 10, 'sum_d': 46050000, 'sum_k': 0}
```
Kesesuaian di DB Production: Total kredit `2200010` (`46.050.000` sen = 4 faktur) dikurangi total debit `2200010` (`34.000.000` sen = 3 pelunasan `KAS_KECIL`) menyisakan saldo utang usaha `12.050.000` sen (`INVRMB-2609-002`, `OUTSTANDING`). Ke-4 faktur ber-`cost_center='PRYRMB-GLC001'` menghasilkan tepat 10 pasang `inv_movements` `IN`+`OUT` (20 baris) Ghost Movement ke proyek dan 3 baris `petty_cash_lines` untuk `PAYRMB-2609-008`, `PAYRMB-2609-009`, `PAYRMB-2610-005`.

### 5.2 Simulasi Alur Akuntansi End-to-End 1 Skenario Konkret

**Skenario Uji:**  
Pembelian jasa/material kena pajak DPP Rp 10.000.000, PPN Masukan 11% (Rp 1.100.000), PPh 23 2% (Rp 200.000), didahului DP Vendor Rp 3.000.000, lalu pelunasan sisa via Bank Rp 7.900.000.

#### (a) Ekspektasi Jurnal & Subledger Standar PSAK / ERP
1. **Tahap 1 — Pembayaran DP Vendor Rp 3.000.000:**
   - Subledger: Dokumen DP Vendor tercatat atas `vendor_kode`.
   - GL: `DR Uang Muka Vendor (1150010, vendor_kode) Rp 3.000.000` / `CR Bank (1110010) Rp 3.000.000`.
2. **Tahap 2 — Pencatatan Faktur Pembelian (DPP Rp 10.000.000 + PPN 11% Rp 1.100.000 − PPh 23 2% Rp 200.000):**
   - Subledger: `purchase_invoices.total = Rp 10.900.000` (`OUTSTANDING`), `purchase_invoice_line_taxes` merekam PPN `Rp 1.100.000` dan PPh `Rp 200.000`, `tax_ledger_entries` merekam PPN Masukan & Utang PPh 23.
   - GL (Entitas PKP):
     - `DR Beban / Persediaan (sesuai kategori/proyek) Rp 10.000.000`
     - `DR PPN Masukan (1150012) Rp 1.100.000`
     - `CR Hutang PPh 23 (2230012) Rp 200.000`
     - `CR Hutang Usaha (2200010, vendor_kode) Rp 10.900.000`
   - *(Jika Entitas Non-PKP sesuai UU PPN / PSAK 14: PPN Rp 1.100.000 diserap ke biaya/persediaan menjadi `DR Beban/Persediaan Rp 11.100.000`, tanpa `DR PPN Masukan`.)*
3. **Tahap 3 — Aplikasi / Potong DP Rp 3.000.000:**
   - Subledger: `payment_out_header` (`POTONG_DP`, Rp 3.000.000), `purchase_invoices.status = 'PARTIAL'`, sisa hutang Rp 7.900.000.
   - GL: `DR Hutang Usaha (2200010, vendor_kode) Rp 3.000.000` / `CR Uang Muka Vendor (1150010, vendor_kode) Rp 3.000.000`.
4. **Tahap 4 — Pelunasan Sisa via Bank Rp 7.900.000:**
   - Subledger: `payment_out_header` (`TRANSFER`, Rp 7.900.000), `purchase_invoices.status = 'LUNAS'`, sisa hutang Rp 0.
   - GL: `DR Hutang Usaha (2200010, vendor_kode) Rp 7.900.000` / `CR Bank (1110010) Rp 7.900.000`.
5. **Tahap 5 — Penyetoran Utang PPh 23 & Pengkreditan PPN Masukan:**
   - PPh AP: `DR Hutang PPh 23 (2230012) Rp 200.000` / `CR Bank (1110010) Rp 200.000`.
   - PPN Masa (jika PKP & Kurang Bayar): `CR PPN Masukan (1150012) Rp 1.100.000` mengkreditkan `DR PPN Keluaran (2230010)`.

#### (b) Trace Jalur Kode Nyata & Kutipan Verbatim

- **Tahap 1 (DP Vendor Rp 3.000.000) — JALUR TERPUTUS DI UI & TANPA MODUL KHUSUS:**
  Tidak ada endpoint atau tabel khusus DP Vendor di `routes/purchase_api.py`. Satu-satunya pembaca saldo DP adalah `_get_vendor_dp_balance_sen`:
  ```python
  # routes/purchase_api.py:1271-1288
  def _get_vendor_dp_balance_sen(c, vendor_kode: str, branch_id: int) -> int:
      akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
      query = """
          SELECT COALESCE(SUM(jl.debit),0) - COALESCE(SUM(jl.kredit),0) AS saldo_sen
          FROM journal_lines jl
          JOIN journal_header jh ON jh.kode=jl.header_kode
          WHERE jl.coa_kode=?
            AND jl.vendor_kode=?
            AND jl.branch_id=?
            AND jh.branch_id=?
            AND jh.is_void=0
            AND COALESCE(jh.reversal_of_kode,'')=''
      """
      row_res = c.execute(query, (akun_um, vendor_kode, branch_id, branch_id)).fetchone()
      if not row_res:
          return 0
      val = row_res['saldo_sen'] if isinstance(row_res, dict) else row_res[0]
      return int(val or 0)
  ```
  Sementara pada frontend, `frontend-v2/src/pages/KasKeluarPage.jsx:221-232` (`modul='KK'`) dan `frontend-v2/src/pages/JournalPage.jsx:646-708` (`POST /api/journal`) **tidak memiliki input `vendor_kode`**. Artinya, pembentukan `DR akun_um_vendor` ber-`vendor_kode` hanya bisa dilakukan via injeksi API langsung (`POST /api/journal` di `routes/journal_api.py:120-161` atau `POST /api/transactions` di `routes/transactions_api.py:334-375`). Di DB Production saat ini, `journal_lines` pada `akun_um_vendor='1150010'` berjumlah `0` baris.

- **Tahap 2 (Faktur Pembelian + Pajak) — `POST /api/purchase/invoices` (`routes/purchase_api.py:544-1048`):**
  1. Validasi pajak & status PKP vendor (`L702-736`):
     ```python
     # routes/purchase_api.py:702-707, 720-736
                     tax_rate_obj = get_commercial_tax_rate(c, tax_id_val, b.tanggal, context="PURCHASE")
                     if tax_rate_obj.get('requires_pkp') and not v.get('is_pkp'):
                         raise HTTPException(
                             400,
                             f"Vendor '{b.vendor_kode}' berstatus Non-PKP. Pengenaan tarif '{tax_rate_obj['nama']}' memerlukan vendor yang sudah PKP."
                         )
     ...
                     t_sen = calc_commercial_tax(net_sen, applied_rate_bp)
                     if tax_nature == 'PPN':
                         total_ppn_sen += t_sen
                     elif tax_nature == 'PB1':
                         total_pb1_sen += t_sen
                     else:
                         total_pph_sen += t_sen
     ...
             total = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
     ```
     *Catatan:* Pada DB Production saat ini, `vendors.is_pkp = 0` untuk seluruh 17 vendor dan `settings.pkp_effective_date = ''` (`tax_regime = 'UMKM_FINAL'`).
  2. Pembentukan jurnal GL & serapan PPN Non-PKP (`L766, L932-977`):
     ```python
     # routes/purchase_api.py:766, 932-977
             company_is_pkp = is_pkp_effective_for_date(c, b.tanggal)
     ...
             for line, nom_sen, diskon_sen, line_tax_sen, line_taxes, item_data in prepared_lines:
                 net_sen = nom_sen - diskon_sen
                 absorb_sen = 0
                 tax_jnl = []
                 for tax_id_val, t_sen, tax_rate_obj in line_taxes:
                     if t_sen > 0 and tax_rate_obj:
                         tax_nature = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                         if tax_nature == 'PPN' and not company_is_pkp:
                             absorb_sen += t_sen
                             continue
                         if tax_nature == 'PB1':
                             absorb_sen += t_sen
                             continue
                         tax_coa = _purchase_tax_coa(c, tax_rate_obj)

                         if tax_nature == 'PPN':
                             tax_jnl.append(JournalLine(
                                 coa_kode=tax_coa,
                                 debit=from_sen(t_sen),
                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                 vendor_kode=b.vendor_kode,
                             ))
                         else:
                             tax_jnl.append(JournalLine(
                                 coa_kode=tax_coa,
                                 kredit=from_sen(t_sen),
                                 keterangan=f"Pajak: {tax_rate_obj['nama']}",
                                 vendor_kode=b.vendor_kode,
                             ))
                 jnl_lines.append(JournalLine(
                     coa_kode=line.coa_kode,
                     debit=from_sen(net_sen + absorb_sen),
                     keterangan=line.keterangan,
                     cost_center=line.cost_center,
                     vendor_kode=b.vendor_kode,
                 ))
                 jnl_lines.extend(tax_jnl)

             # CR Hutang AP dari DPP Neto + PPN + PB1 - WHT
             ap_credit_sen = total_before_tax + total_ppn_sen + total_pb1_sen - total_pph_sen
             jnl_lines.append(JournalLine(
                 coa_kode=akun_hutang,
                 kredit=from_sen(ap_credit_sen),
                 keterangan=f"Hutang: {b.no_invoice}",
                 vendor_kode=b.vendor_kode,
             ))
     ```
  3. Pencatatan `tax_ledger_entries` (`L1007-1030`):
     ```python
     # routes/purchase_api.py:1007-1030
                         if (not company_is_pkp and _is_pkp_creditable_tax(tax_rate_obj)) or str(tax_rate_obj.get('jenis') or '').strip().upper() == 'PB1':
                             continue
                         tax_nature_meta = classify_commercial_tax_nature(tax_rate_obj.get('jenis'))
                         tax_coa_meta = _purchase_tax_coa(c, tax_rate_obj)
                         record_tax_ledger_entry(c, {
                             "no_dokumen": inv_kode,
                             "modul_sumber": "purchase",
                             "partner_kode": b.vendor_kode,
                             "npwp_saat_transaksi": vendor_npwp,
                             "dpp_sen": net_sen,
                             "tarif_bps": tax_rate_obj['tarif_bp'],
                             "tax_nominal_sen": t_sen,
                             "tax_jenis_kode": tax_rate_obj['jenis'],
                             "journal_kode": jnl_kode,
                             "link_02": json.dumps({
                                 "tax_rate_kode": tax_rate_obj.get('kode') or tax_id_val,
                                 "coa_kode": tax_coa_meta,
                                 "tax_nature": tax_nature_meta,
                             }),
                         })
     ```

- **Tahap 3 (Potong DP Rp 3.000.000) — `POST /api/purchase/payments-out` (`routes/purchase_api.py:1360-1384, 1492-1580`):**
  ```python
  # routes/purchase_api.py:1360-1384
      if b.payment_method_kode == 'POTONG_DP':
          if not b.vendor_kode:
              raise HTTPException(400, "Pembayaran POTONG_DP membutuhkan vendor_kode.")
          if b.bank_account_kode or b.employee_kode or b.worker_kode:
              raise HTTPException(400, "Pembayaran POTONG_DP tidak boleh mengisi akun bank, karyawan, atau pekerja.")
          for line in b.lines:
              if not line.invoice_kode or line.kasbon_kode:
                  raise HTTPException(400, "Alokasi POTONG_DP hanya untuk invoice pembelian, bukan kasbon.")

          akun_um = require_setting(c, 'akun_um_vendor', 'Uang Muka Vendor')
          c.lock_transaction_key(f"vendor-dp:{branch_id}:{b.vendor_kode}:{akun_um}")

          dp_balance_sen = _get_vendor_dp_balance_sen(c, b.vendor_kode, branch_id)
          if dp_balance_sen <= 0 or nominal_total_sen > dp_balance_sen:
              raise HTTPException(
                  400,
                  f"Saldo uang muka vendor ({from_sen(dp_balance_sen)}) tidak mencukupi untuk pembayaran ({from_sen(nominal_total_sen)})."
              )

          credit_line = JournalLine(
              coa_kode=akun_um,
              kredit=b.nominal_total,
              keterangan=f"Potong Uang Muka Vendor: {pay_kode}",
              vendor_kode=b.vendor_kode
          )
  ```
  Lalu `L1492-1501` memverifikasi sisa hutang faktur dan membentuk `DR akun_hutang` Rp 3.000.000, lalu `_update_invoice_status` (`L1580`) mengubah status faktur menjadi `PARTIAL` (sisa Rp 7.900.000).

- **Tahap 4 (Pelunasan Sisa via Bank Rp 7.900.000) — `POST /api/purchase/payments-out` (`routes/purchase_api.py:1445-1462, 1492-1580`):**
  ```python
  # routes/purchase_api.py:1453-1462
          else:
              credit_coa = resolve_bank_coa(
                  c, b.bank_account_kode, pm['akun_debet_default'], payment_method_kode=b.payment_method_kode
              )
              stored_bank_kode = b.bank_account_kode

          credit_line = JournalLine(
              coa_kode=credit_coa,
              kredit=b.nominal_total,
              keterangan=f"Pembayaran Keluar {pay_kode}"
          )
  ```
  Membentuk `DR akun_hutang Rp 7.900.000 / CR bank_coa Rp 7.900.000`, status faktur menjadi `LUNAS`. *Catatan:* `PaymentOutBody` tidak menerima `ref_bank_index`, sehingga klaim `bank_statements` dilakukan terpisah di modul Rekonsiliasi Bank.

- **Tahap 5 (Setoran Pajak Komersial Hilir) — `core/commercial_tax_settlement_service.py`:**
  - `PPN` (`L514-564`, `L1263-1304`): Mengkreditkan PPN Masukan terhadap PPN Keluaran hanya jika `PPN Keluaran > PPN Masukan` (`KURANG_BAYAR`); jika `LEBIH_BAYAR`, penyetoran/kompensasi ditolak sampai DBV-88 (`L550-556`).
  - `PPH_AP` (`L628-713`, `L1305-1332`): Menarik `tax_ledger_entries` (`modul_sumber='purchase'`, `tax_jenis_kode='PPH'`) lalu mendebet `2230012` dan mengkredit `bank_coa` sebesar Rp 200.000.

#### (c) Vonis Awal Peta Radius

**Vonis Awal:** **`RISIKO KONDISIONAL`** (dengan temuan kesenjangan hulu-hilir nyata pada sub-siklus DP Vendor, Kontrak Subkon, Retur Pembelian, dan beberapa titik kode non-ANSI/cabang).  
**Alasan Berbasis Bukti:**
1. Jalur inti Faktur Pembelian $\rightarrow$ Penyerapan Stok/Ghost Movement $\rightarrow$ Pelunasan (`TRANSFER`/`CASH`/`KAS_KECIL`/`POTONG_DP`) $\rightarrow$ Setoran Pajak Komersial (`PPN`/`PPH_AP`) telah seimbang secara double-entry (`Debit == Kredit`), menggunakan integer sen & `Decimal`, dan membuktikan konsistensi 100% pada 4 faktur & 3 pelunasan aktif di `dbx\coffee - REMBRANDT.db`.
2. **Namun terdapat 4 celah arsitektural/fungsional nyata:**
   - **Tahap 1 DP Vendor putus di UI/API:** Tidak ada endpoint/form resmi pencatatan DP Vendor (`JournalPage.jsx` dan `KasKeluarPage.jsx` tidak memaparkan `vendor_kode`), padahal `POTONG_DP` di `purchase_api.py` bergantung padanya.
   - **Tabel Kontrak Vendor DBV-87 Menganggur:** `vendor_contracts` dan `vendor_contract_billings` ada di skema DBV-87 tetapi nol implementasi rute/service/UI.
   - **Tidak Ada Retur Pembelian Vendor:** Tidak tersedia Nota Debit / Retur Pembelian ke vendor (hanya void penuh faktur sebelum dibayar & sebelum barang keluar gudang).
   - **Keterbatasan Hilir & Portabilitas:** Lebih Bayar PPN Masukan ditolak (`LEBIH_BAYAR`, tertunda ke DBV-88); `void_purchase_invoice` & `void_payment_out` tidak mengekspos `cross_year_approved` PSAK 25; kueri `substr` dan filter `branch_id` pada agregasi `payment_out_lines` di `_update_invoice_status`/`get_invoices`/`get_invoice` perlu dibedah pada fase lanjutan.

---

## BAGIAN 6 — USULAN PEMECAHAN BERKAS AUDIT LANJUTAN (`02` s/d `05`)

Berdasarkan kepadatan kode riil yang dipetakan di Bagian 2–4, audit bedah lanjutan di `audit_reports/blind_p2p_radius/` diusulkan dipecah menjadi 7 dokumen terfokus:

1. **`02A_hulu_master_vendor_po_dan_kodrat_wadah.md`**
   - **Target Berkas:** `routes/partner_api.py` (598L), `core/models.py` (`VendorBody`), `routes/purchase_order_api.py` (428L), `routes/purchase_order_models.py` (76L), `core/po_match_service.py` (465L), DDL `vendors`, `vendor_bank_accounts`, `vendor_contracts`, `vendor_contract_billings`, `purchase_orders`, `purchase_order_lines`.
   - **Fokus Uji:** Validasi HQ-only & NPWP/PKP vendor, keterpakaian `vendor_bank_accounts`, kontrak PO-to-Invoice 2-way match (`validate_po_link`, `validate_placement`, `sync_po_status`), laporan realisasi RAB $\rightarrow$ PO $\rightarrow$ Invoice (`get_variance_report`), dan audit Kodrat Wadah tabel menganggur `vendor_contracts` & `vendor_contract_billings`.
2. **`02B_faktur_pembelian_instant_cash_dan_dp_vendor.md`**
   - **Target Berkas:** `routes/purchase_api.py` (`L1-1049`, `L1196-1304`, `L1891-2476`).
   - **Fokus Uji:** Perhitungan DPP/diskon/PPN/PB1/PPh (`create_invoice`), perlakuan Non-PKP vs PKP, `create_instant_cash` (`source_type='payments'` vs `payment_out_header`, wajib `ref_bank_index`), lifecycle Zero-DRAFT `purchase_invoices`, dan celah pembuatan DP Vendor (`_get_vendor_dp_balance_sen`).
3. **`03A_pelunasan_ap_kas_bank_dan_kas_kecil.md`**
   - **Target Berkas:** `routes/purchase_api.py` (`L1305-1886`), `core/journal_service.py` (`resolve_bank_coa`, `verify_invoice_outstanding`), `core/audit_links.py`, `banking/repositories/statement_repo.py`, `routes/petty_cash_api.py` (interaksi `KAS_KECIL`).
   - **Fokus Uji:** 4 jalur metode bayar (`TRANSFER`, `CASH`/`TUNAI`, `POTONG_DP`, `KAS_KECIL` auto-drain), isolasi `payment_out_header` terhadap domain Payroll/Kasbon, inkonsistensi filter `branch_id` pada `payment_out_lines`, kolom `sumber_dana_kode`/`status_pencairan` yang pasif, serta alur klaim & rekonsiliasi bank.
4. **`03B_integrasi_stok_proyek_rab_dan_aset.md`**
   - **Target Berkas:** `core/inventory_valuation.py` (`execute_invoice_inventory_flow`), `routes/inventory_api.py` (`_void_movement_core`, item guard), `routes/inventory_return_api.py`, `routes/project_cash_absorption_api.py`, `routes/project_profitability_api.py`, `routes/fixed_asset_api.py`.
   - **Fokus Uji:** Alur Gudang (`IN` + WA `apply_receipt` + DR Persediaan) vs Proyek (`Ghost Movement` `IN`+`OUT` + DR HPP/Beban), penyerapan PPN Non-PKP ke valuasi stok (PSAK 14), dampak `cost_center` parsial per baris, keterpisahan modul Retur Proyek & Aset Tetap dari Faktur Pembelian.
5. **`04_retur_void_reversal_dan_period_lock_psak25.md`**
   - **Target Berkas:** `routes/purchase_api.py` (`void_purchase_invoice`, `void_payment_out`), `routes/purchase_order_api.py` (`void_purchase_order`), `core/journal_service.py` (`void_journal`), `core/tax_helper.py` (`reverse_tax_ledger_entries`), `routes/period_routes.py`, `routes/annual_closing_routes.py`, `core/utils/__init__.py`.
   - **Fokus Uji:** Urutan cascade void (unclaim bank $\rightarrow$ void movement LIFO $\rightarrow$ void journal $\rightarrow$ append-only reverse tax ledger $\rightarrow$ sync PO), lock setoran pajak komersial (`assert_commercial_tax_not_settled`), kegagalan void lintas tahun fiskal (PSAK 25), tidak adanya fitur Retur Pembelian/Nota Debit, dan rekonsiliasi AP saat tutup periode.
6. **`05A_hilir_pajak_ppn_masukan_dan_pph_ap.md`**
   - **Target Berkas:** `routes/tax_api.py`, `core/tax_policy.py`, `core/tax_helper.py`, `core/commercial_tax_settlement_service.py`, `gl_engine/reports.py` (`commercial_tax_summary`), `routes/reports_api.py` (`rep_pajak`, `rep_tax_summary`).
   - **Fokus Uji:** Kepatuhan pajak P2P (PPN Masukan PKP vs serapan Non-PKP, PB1, PPh 23/4(2)/21 vendor), akurasi rekonsiliasi `tax_ledger_entries` vs GL, mekanisme settlement `PPN` (`KURANG_BAYAR` vs blokir `LEBIH_BAYAR`) & `PPH_AP`, serta portabilitas SQL `substr`.
7. **`05B_laporan_ap_pengadaan_cetakan_dan_ui_v2.md`**
   - **Target Berkas:** `routes/purchase_report_api.py`, `routes/report_pdf_api.py` (subset P2P), `routes/material_procurement_report_api.py`, `gl_engine/reports.py` (`accounts_payable_card`, `accounts_payable_summary`), `templates/slip_klip_nota_a5.html`, `templates/base_document.html`, `frontend-v2/src/api/purchase*.js`, dan 8 halaman + 4 komponen UI P2P.
   - **Fokus Uji:** Paritas register pembelian JSON/PDF/Excel, kartu hutang vs aging AP, cetakan AP Voucher/Disbursement Slip/PO/Slip Klip, pemakaian `float` pada export, konsistensi metode bayar FE vs BE, dan celah UI DP Vendor.

---

## BAGIAN 7 — BUKTI KESELAMATAN AKHIR

### 7.1 Output Terminal Mentah SHA256 `dbx\coffee - REMBRANDT.db` SESUDAH Observasi

Perintah:
```powershell
Get-FileHash -Path "dbx\coffee - REMBRANDT.db" -Algorithm SHA256 | Format-List
```

Output terminal mentah:
```text
Algorithm : SHA256
Hash      : 1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8
Path      : C:\Users\athia\Documents\00CEPLOK 1\dbx\coffee - REMBRANDT.db
```

Verifikasi paritas hash:
- Baseline Tugas: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- SHA256 SEBELUM Observasi: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- SHA256 SESUDAH Observasi: `1B017CE20B002F9E2EB2DB5CEDBBE9596CCB14F96345BA3C73BAB7BC273F65F8`
- Status: **IDENTIK 100% (0 byte mutasi pada `dbx\coffee - REMBRANDT.db`)**.

### 7.2 Output Terminal Mentah `git status --short`

Perintah lingkup folder tugas:
```powershell
git status --short audit_reports/blind_p2p_radius/
```

Output terminal mentah:
```text
?? audit_reports/blind_p2p_radius/
```

Perintah penuh repositori (`git status --short`) — seluruh output mentah verbatim (874 baris, tanpa pemotongan; catatan: entri `M`/`D`/`??` selain `audit_reports/` adalah kondisi kerja *working tree* yang sudah ada sebelumnya di repositori sebelum sesi observasi P2P dimulai, dan sesi ini tidak memodifikasi/menghapus berkas kode/konfigurasi mana pun serta hanya membuat 1 berkas baru `audit_reports/blind_p2p_radius/01_peta_radius_p2p.md`):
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
 M Build-Server.ps1
 M "FUNDAMENTAL dan SYSTEM/00_DOKTRIN_DAN_METODOLOGI_REKONSTRUKSI_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/01_BLUEPRINT_KAPABILITAS_DAN_LANDASAN_ARSITEKTUR_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/02_AUDIT_TEKNIS_PSAK_DAN_LOGIKA_SISTEM.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-01_SETUP_IDENTITAS_NODE_DAN_PENGATURAN_GLOBAL.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-02_BAGAN_AKUN_COA_DAN_KAS_BANK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-03_MASTER_MITRA_BISNIS_DAN_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-04_MASTER_GUDANG_KATEGORI_DAN_BARANG.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-05_MASTER_KETENAGAKERJAAN_DAN_REGU_MANDOR.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-06_PERENCANAAN_RAB_DAN_AHS_PROYEK.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-07_PENGADAAN_MATERIAL_DAN_HUTANG_P2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-08_PENGGAJIAN_DAN_UPAH_LAPANGAN_H2P.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-09_TERMIN_PROYEK_DAN_PIUTANG_O2C.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-10_KAS_BANK_DAN_REKONSILIASI.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-11_ASET_TETAP_DAN_PENYUSUTAN.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/BAB-12_PENUTUPAN_PERIODE_DAN_PELAPORAN_FINANSIAL_R2R.md"
 M "FUNDAMENTAL dan SYSTEM/USER_GUIDE/README.md"
 M MASTER_INDEX.txt
 D "PIXELARTZEN - Copy/01_BUKA_ZEN_LOUNGE.bat"
 D "PIXELARTZEN - Copy/BRIEF_GEMINI_FLASH_PIXELART_MODERN.md"
 D "PIXELARTZEN - Copy/CHANGELOG.md"
 D "PIXELARTZEN - Copy/CHARACTER_SPRITE_PROMPTS.md"
 D "PIXELARTZEN - Copy/DESIGN_PROMPT.md"
 D "PIXELARTZEN - Copy/GUARDRAIL_KUALITAS_ANIMASI.md"
 D "PIXELARTZEN - Copy/IMAGE/Gemini_Generated_Image_fmkpwofmkpwofmkp.jpg"
 D "PIXELARTZEN - Copy/IMAGE/Isometric Pixel Art Tea House.png"
 D "PIXELARTZEN - Copy/MASTER_ZEN_ARCHITECTURE.md"
 D "PIXELARTZEN - Copy/PIXELARTZEN_AUDIT.md"
 D "PIXELARTZEN - Copy/PROJECT_STATE_BRIEF.md"
 D "PIXELARTZEN - Copy/PROMPT/zenbar versi 1.txt"
 D "PIXELARTZEN - Copy/README.md"
 D "PIXELARTZEN - Copy/RULES.md"
 D "PIXELARTZEN - Copy/SIGNOFF/2026-11-05_Kalibrasi_Kursi_Bonsai_Hover_Tooltip_Burung_Pagi_Dan_Navigasi_TopBar.md"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_ghost_maiden_live.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_hover_tooltip.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_hud_ghost_toggle.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_morning_birds.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_preview_ghost_maiden.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_sleep_ghost.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_sleep_ghost_hover.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_topbar_drawer.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/crop_topbar_ghost_btn.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/preview_ghost_maiden_lounge.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_bonsai_table2.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_dining_table1.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_ghost_maiden_live.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_hover_tooltip.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_morning_birds.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_sleep_ghost_floating.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_sleep_ghost_hover.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_tatami.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verified_topbar_drawer.png"
 D "PIXELARTZEN - Copy/SIGNOFF/assets/verify_day_full.png"
 D "PIXELARTZEN - Copy/assets/ghost_maiden_ethereal.png"
 D "PIXELARTZEN - Copy/assets/japandi_zen_16_10.jpg"
 D "PIXELARTZEN - Copy/assets/japandi_zen_16_10.png"
 D "PIXELARTZEN - Copy/assets/japandi_zen_2k.jpg"
 D "PIXELARTZEN - Copy/assets/japandi_zen_2k.png"
 D "PIXELARTZEN - Copy/assets/japandi_zen_fhd.jpg"
 D "PIXELARTZEN - Copy/assets/japandi_zen_fhd.png"
 D "PIXELARTZEN - Copy/assets/teahouse_diorama.jpg"
 D "PIXELARTZEN - Copy/assets/teahouse_diorama.png"
 D "PIXELARTZEN - Copy/assets/zen_sanctuary_2k_16_9.jpg"
 D "PIXELARTZEN - Copy/assets/zen_sanctuary_2k_16_9.png"
 D "PIXELARTZEN - Copy/assets/zen_sanctuary_fhd_16_9.jpg"
 D "PIXELARTZEN - Copy/assets/zen_sanctuary_fhd_16_9.png"
 D "PIXELARTZEN - Copy/frontend/css/style.css"
 D "PIXELARTZEN - Copy/frontend/index.html"
 D "PIXELARTZEN - Copy/frontend/js/actors.js"
 D "PIXELARTZEN - Copy/frontend/js/furniture.js"
 D "PIXELARTZEN - Copy/frontend/js/lighting.js"
 D "PIXELARTZEN - Copy/frontend/js/machines.js"
 D "PIXELARTZEN - Copy/frontend/js/main.js"
 D "PIXELARTZEN - Copy/frontend/js/pomodoro.js"
 D "PIXELARTZEN - Copy/frontend/js/soundscape.js"
 D "PIXELARTZEN - Copy/frontend/js/weather.js"
 D "PIXELARTZEN - Copy/frontend/test_theme_layers_verification.html"
 D PIXELARTZEN/01_BUKA_ZEN_LOUNGE.bat
 D PIXELARTZEN/BRIEF_GEMINI_FLASH_PIXELART_MODERN.md
 D PIXELARTZEN/CHANGELOG.md
 D PIXELARTZEN/CHARACTER_SPRITE_PROMPTS.md
 D PIXELARTZEN/DESIGN_PROMPT.md
 D PIXELARTZEN/GUARDRAIL_KUALITAS_ANIMASI.md
 D PIXELARTZEN/IMAGE/Gemini_Generated_Image_fmkpwofmkpwofmkp.jpg
 D "PIXELARTZEN/IMAGE/Isometric Pixel Art Tea House.png"
 D PIXELARTZEN/MASTER_ZEN_ARCHITECTURE.md
 D PIXELARTZEN/PIXELARTZEN_AUDIT.md
 D PIXELARTZEN/PROJECT_STATE_BRIEF.md
 D "PIXELARTZEN/PROMPT/zenbar versi 1.txt"
 D PIXELARTZEN/README.md
 D PIXELARTZEN/RULES.md
 D PIXELARTZEN/SIGNOFF/2026-11-05_Kalibrasi_Kursi_Bonsai_Hover_Tooltip_Burung_Pagi_Dan_Navigasi_TopBar.md
 D PIXELARTZEN/SIGNOFF/2026-11-06_MODERN_PIXELART_UPGRADE.md
 D PIXELARTZEN/SIGNOFF/2026-11-06_Modern_Pixel_Art_Overhaul_Fase0_Fase7.md
 D PIXELARTZEN/SIGNOFF/assets/bamboo_dining_column.png
 D PIXELARTZEN/SIGNOFF/assets/bamboo_stem_or_smoke.png
 D PIXELARTZEN/SIGNOFF/assets/bar_counter_grid.png
 D PIXELARTZEN/SIGNOFF/assets/bar_counter_raw.png
 D PIXELARTZEN/SIGNOFF/assets/bonsai_active.png
 D PIXELARTZEN/SIGNOFF/assets/bottom_table.png
 D PIXELARTZEN/SIGNOFF/assets/clock_crop.png
 D PIXELARTZEN/SIGNOFF/assets/clock_right.png
 D PIXELARTZEN/SIGNOFF/assets/counter_annotated.png
 D PIXELARTZEN/SIGNOFF/assets/counter_area_full.png
 D PIXELARTZEN/SIGNOFF/assets/crop_furin1_loc.png
 D PIXELARTZEN/SIGNOFF/assets/crop_furin2_loc.png
 D PIXELARTZEN/SIGNOFF/assets/crop_ghost_maiden_live.png
 D PIXELARTZEN/SIGNOFF/assets/crop_hover_tooltip.png
 D PIXELARTZEN/SIGNOFF/assets/crop_hud_ghost_toggle.png
 D PIXELARTZEN/SIGNOFF/assets/crop_ken_0.570.png
 D PIXELARTZEN/SIGNOFF/assets/crop_ken_0.590.png
 D PIXELARTZEN/SIGNOFF/assets/crop_ken_0.610.png
 D PIXELARTZEN/SIGNOFF/assets/crop_ken_0.630.png
 D PIXELARTZEN/SIGNOFF/assets/crop_ken_0.675.png
 D PIXELARTZEN/SIGNOFF/assets/crop_morning_birds.png
 D PIXELARTZEN/SIGNOFF/assets/crop_preview_ghost_maiden.png
 D PIXELARTZEN/SIGNOFF/assets/crop_shishi_loc.png
 D PIXELARTZEN/SIGNOFF/assets/crop_sleep_ghost.png
 D PIXELARTZEN/SIGNOFF/assets/crop_sleep_ghost_hover.png
 D PIXELARTZEN/SIGNOFF/assets/crop_tokonoma_loc.png
 D PIXELARTZEN/SIGNOFF/assets/crop_topbar_drawer.png
 D PIXELARTZEN/SIGNOFF/assets/crop_topbar_ghost_btn.png
 D PIXELARTZEN/SIGNOFF/assets/crop_turntable_loc.png
 D PIXELARTZEN/SIGNOFF/assets/d1_d2_active.png
 D PIXELARTZEN/SIGNOFF/assets/d1_d2_crop.png
 D PIXELARTZEN/SIGNOFF/assets/debug_crop_bamboo.png
 D PIXELARTZEN/SIGNOFF/assets/dining1_inspect.png
 D PIXELARTZEN/SIGNOFF/assets/dining2_inspect.png
 D PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.570.png
 D PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.590.png
 D PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.610.png
 D PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.630.png
 D PIXELARTZEN/SIGNOFF/assets/final_ken_y_0.675.png
 D PIXELARTZEN/SIGNOFF/assets/ken_bg_slice.png
 D PIXELARTZEN/SIGNOFF/assets/lamp_exact.png
 D PIXELARTZEN/SIGNOFF/assets/live_bar_counter.png
 D PIXELARTZEN/SIGNOFF/assets/live_overview_seated.png
 D PIXELARTZEN/SIGNOFF/assets/live_table1_seated.png
 D PIXELARTZEN/SIGNOFF/assets/live_table2_seated.png
 D PIXELARTZEN/SIGNOFF/assets/live_tatami_seated.png
 D PIXELARTZEN/SIGNOFF/assets/lounge_active_overview.png
 D PIXELARTZEN/SIGNOFF/assets/marked_elements_map.png
 D PIXELARTZEN/SIGNOFF/assets/patch_smoke_check.png
 D PIXELARTZEN/SIGNOFF/assets/preset_clear.png
 D PIXELARTZEN/SIGNOFF/assets/preset_golden.png
 D PIXELARTZEN/SIGNOFF/assets/preset_night.png
 D PIXELARTZEN/SIGNOFF/assets/preset_rain.png
 D PIXELARTZEN/SIGNOFF/assets/preset_snow.png
 D PIXELARTZEN/SIGNOFF/assets/preview_ghost_maiden_lounge.png
 D PIXELARTZEN/SIGNOFF/assets/smoke_base.png
 D PIXELARTZEN/SIGNOFF/assets/sub_bg_lamp.png
 D PIXELARTZEN/SIGNOFF/assets/t1_t2_crop.png
 D PIXELARTZEN/SIGNOFF/assets/tatami_active.png
 D PIXELARTZEN/SIGNOFF/assets/tatami_inspect.png
 D PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.570.png
 D PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.590.png
 D PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.610.png
 D PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.630.png
 D PIXELARTZEN/SIGNOFF/assets/test_ken_y_0.675.png
 D PIXELARTZEN/SIGNOFF/assets/under_smoke.png
 D PIXELARTZEN/SIGNOFF/assets/verified_bonsai_table2.png
 D PIXELARTZEN/SIGNOFF/assets/verified_dining_table1.png
 D PIXELARTZEN/SIGNOFF/assets/verified_ghost_maiden_live.png
 D PIXELARTZEN/SIGNOFF/assets/verified_hover_tooltip.png
 D PIXELARTZEN/SIGNOFF/assets/verified_morning_birds.png
 D PIXELARTZEN/SIGNOFF/assets/verified_sleep_ghost_floating.png
 D PIXELARTZEN/SIGNOFF/assets/verified_sleep_ghost_hover.png
 D PIXELARTZEN/SIGNOFF/assets/verified_tatami.png
 D PIXELARTZEN/SIGNOFF/assets/verified_topbar_drawer.png
 D PIXELARTZEN/SIGNOFF/assets/verify_day_full.png
 D PIXELARTZEN/SIGNOFF/assets/verify_edge.png
 D PIXELARTZEN/SIGNOFF/assets/verify_modern_guests.png
 D PIXELARTZEN/SIGNOFF/assets/view_y_0.550.png
 D PIXELARTZEN/SIGNOFF/assets/view_y_0.570.png
 D PIXELARTZEN/SIGNOFF/assets/view_y_0.590.png
 D PIXELARTZEN/SIGNOFF/barista_depth_fixed_crop.png
 D PIXELARTZEN/SIGNOFF/barista_depth_fixed_screen.png
 D PIXELARTZEN/SIGNOFF/barista_fix_crop.png
 D PIXELARTZEN/SIGNOFF/barista_fix_screen.png
 D PIXELARTZEN/SIGNOFF/barista_foreground_crop.png
 D PIXELARTZEN/SIGNOFF/barista_foreground_screen.png
 D PIXELARTZEN/SIGNOFF/barista_foreground_zoom.png
 D PIXELARTZEN/SIGNOFF/barista_legs_fixed_screen.png
 D PIXELARTZEN/SIGNOFF/barista_thighs_fixed_crop.png
 D PIXELARTZEN/SIGNOFF/barista_thighs_fixed_screen.png
 D PIXELARTZEN/SIGNOFF/barista_v60_perfect_crop.png
 D PIXELARTZEN/SIGNOFF/barista_v60_perfect_screen.png
 D PIXELARTZEN/SIGNOFF/barista_v60_perfect_zoom.png
 D PIXELARTZEN/SIGNOFF/fase8_screen.png
 D PIXELARTZEN/SIGNOFF/guests_active_screen.png
 D PIXELARTZEN/SIGNOFF/live_ergonomics_takeaway_screen.png
 D PIXELARTZEN/SIGNOFF/steam_fix_screen.png
 D PIXELARTZEN/SIGNOFF/v60_fix_before_after.png
 D PIXELARTZEN/SKILL_SPATIAL_PIXEL_ANIMATOR.md
 D PIXELARTZEN/assets/ghost_maiden_ethereal.png
 D PIXELARTZEN/assets/japandi_zen_16_10.jpg
 D PIXELARTZEN/assets/japandi_zen_16_10.png
 D PIXELARTZEN/assets/japandi_zen_2k.jpg
 D PIXELARTZEN/assets/japandi_zen_2k.png
 D PIXELARTZEN/assets/japandi_zen_fhd.jpg
 D PIXELARTZEN/assets/japandi_zen_fhd.png
 D PIXELARTZEN/assets/occluders/bar_counter_edge.png
 D PIXELARTZEN/assets/occluders/bonsai_foreground.png
 D PIXELARTZEN/assets/occluders/chair_d1_front.png
 D PIXELARTZEN/assets/occluders/chair_d2_front.png
 D PIXELARTZEN/assets/occluders/chair_d3_front.png
 D PIXELARTZEN/assets/occluders/chair_d4_front.png
 D PIXELARTZEN/assets/occluders/chair_d5_front.png
 D PIXELARTZEN/assets/occluders/chair_d6_front.png
 D PIXELARTZEN/assets/occluders/monstera_foreground.png
 D PIXELARTZEN/assets/occluders/riser_step_edge.png
 D PIXELARTZEN/assets/sprites/guests_atlas.json
 D PIXELARTZEN/assets/sprites/guests_sheet.png
 D PIXELARTZEN/assets/sprites/hana_atlas.json
 D PIXELARTZEN/assets/sprites/hana_sheet.png
 D PIXELARTZEN/assets/sprites/ken_atlas.json
 D PIXELARTZEN/assets/sprites/ken_sheet.png
 D PIXELARTZEN/assets/sprites/mikan_atlas.json
 D PIXELARTZEN/assets/sprites/mikan_sheet.png
 D PIXELARTZEN/assets/sprites/ren_atlas.json
 D PIXELARTZEN/assets/sprites/ren_sheet.png
 D PIXELARTZEN/assets/teahouse_diorama.jpg
 D PIXELARTZEN/assets/teahouse_diorama.png
 D PIXELARTZEN/assets/zen_sanctuary_2k_16_9.jpg
 D PIXELARTZEN/assets/zen_sanctuary_2k_16_9.png
 D PIXELARTZEN/assets/zen_sanctuary_fhd_16_9.jpg
 D PIXELARTZEN/assets/zen_sanctuary_fhd_16_9.png
 D PIXELARTZEN/docs_kalibrasi.md
 D PIXELARTZEN/frontend/assets/ghost_maiden_ethereal.png
 D PIXELARTZEN/frontend/assets/japandi_zen_16_10.jpg
 D PIXELARTZEN/frontend/assets/japandi_zen_16_10.png
 D PIXELARTZEN/frontend/assets/japandi_zen_2k.jpg
 D PIXELARTZEN/frontend/assets/japandi_zen_2k.png
 D PIXELARTZEN/frontend/assets/japandi_zen_fhd.jpg
 D PIXELARTZEN/frontend/assets/japandi_zen_fhd.png
 D PIXELARTZEN/frontend/assets/occluders/bar_counter_edge.png
 D PIXELARTZEN/frontend/assets/occluders/bonsai_foreground.png
 D PIXELARTZEN/frontend/assets/occluders/chair_d1_front.png
 D PIXELARTZEN/frontend/assets/occluders/chair_d2_front.png
 D PIXELARTZEN/frontend/assets/occluders/chair_d3_front.png
 D PIXELARTZEN/frontend/assets/occluders/chair_d4_front.png
 D PIXELARTZEN/frontend/assets/occluders/chair_d5_front.png
 D PIXELARTZEN/frontend/assets/occluders/chair_d6_front.png
 D PIXELARTZEN/frontend/assets/occluders/monstera_foreground.png
 D PIXELARTZEN/frontend/assets/occluders/riser_step_edge.png
 D PIXELARTZEN/frontend/assets/sprites/guests_atlas.json
 D PIXELARTZEN/frontend/assets/sprites/guests_sheet.png
 D PIXELARTZEN/frontend/assets/sprites/hana_atlas.json
 D PIXELARTZEN/frontend/assets/sprites/hana_sheet.png
 D PIXELARTZEN/frontend/assets/sprites/ken_atlas.json
 D PIXELARTZEN/frontend/assets/sprites/ken_sheet.png
 D PIXELARTZEN/frontend/assets/sprites/mikan_atlas.json
 D PIXELARTZEN/frontend/assets/sprites/mikan_sheet.png
 D PIXELARTZEN/frontend/assets/sprites/ren_atlas.json
 D PIXELARTZEN/frontend/assets/sprites/ren_sheet.png
 D PIXELARTZEN/frontend/assets/teahouse_diorama.jpg
 D PIXELARTZEN/frontend/assets/teahouse_diorama.png
 D PIXELARTZEN/frontend/assets/zen_sanctuary_2k_16_9.jpg
 D PIXELARTZEN/frontend/assets/zen_sanctuary_2k_16_9.png
 D PIXELARTZEN/frontend/assets/zen_sanctuary_fhd_16_9.jpg
 D PIXELARTZEN/frontend/assets/zen_sanctuary_fhd_16_9.png
 D PIXELARTZEN/frontend/css/style.css
 D PIXELARTZEN/frontend/index.html
 D PIXELARTZEN/frontend/js/actors.js
 D PIXELARTZEN/frontend/js/anim_system.js
 D PIXELARTZEN/frontend/js/furniture.js
 D PIXELARTZEN/frontend/js/lighting.js
 D PIXELARTZEN/frontend/js/machines.js
 D PIXELARTZEN/frontend/js/main.js
 D PIXELARTZEN/frontend/js/pathfinding.js
 D PIXELARTZEN/frontend/js/pixel_palette.js
 D PIXELARTZEN/frontend/js/pixel_sprites.js
 D PIXELARTZEN/frontend/js/pomodoro.js
 D PIXELARTZEN/frontend/js/render_layers.js
 D PIXELARTZEN/frontend/js/soundscape.js
 D PIXELARTZEN/frontend/js/sprite_data_guests.js
 D PIXELARTZEN/frontend/js/sprite_data_hana.js
 D PIXELARTZEN/frontend/js/sprite_data_ken.js
 D PIXELARTZEN/frontend/js/sprite_data_mikan.js
 D PIXELARTZEN/frontend/js/sprite_data_ren.js
 D PIXELARTZEN/frontend/js/weather.js
 D PIXELARTZEN/frontend/js/world_map.js
 D PIXELARTZEN/frontend/test_theme_layers_verification.html
 D PIXELARTZEN/scratch_counter.png
 D PIXELARTZEN/scratch_image1_counter.png
 D PIXELARTZEN/tests/test_barista_legs_visibility.mjs
 D PIXELARTZEN/tests/test_break_and_schedule.mjs
 D PIXELARTZEN/tests/test_fsm.mjs
 D PIXELARTZEN/tests/test_occluders.mjs
 D PIXELARTZEN/tests/test_paths.mjs
 D PIXELARTZEN/tests/test_sleep.mjs
 D PIXELARTZEN/tests/test_speed.mjs
 D PIXELARTZEN/tests/test_steam_presence.mjs
 D PIXELARTZEN/tests/test_takeaway_and_seating.mjs
 D PIXELARTZEN/tools/build_occluders.py
 D PIXELARTZEN/tools/counter_crop.png
 D PIXELARTZEN/tools/export_sprites_to_png.py
 D PIXELARTZEN/tools/full_counter_clean.png
 D PIXELARTZEN/tools/ken_area.png
 D PIXELARTZEN/tools/measure_baseplate.html
 D PIXELARTZEN/tools/pixelartzen_kalibrasi_2026-11-06.json
 D PIXELARTZEN/tools/ren_area.png
 D PIXELARTZEN/tools/sprite_preview.html
 M TEMPLATES/kwitansi_termin_kontraktor.html
 D TOOLKITs/DOC_Data_Seeding_Engine.md
 D TOOLKITs/DOC_Standalone_DB_Switcher.md
 D TOOLKITs/GITBACKUP.bat
 D TOOLKITs/README.md
 M banking/routes/bank_api_router.py
 M banking/services/import_service.py
 M config/module-registry.json
 M config/seed_inventory.json
 M config/seed_manifest.json
 M config/seed_module_registry.json
 M config/seed_settings.json
 M core/auth.py
 M core/db_adapter.py
 M core/idempotency.py
 M core/inventory_valuation.py
 M core/journal_service.py
 M core/numbering.py
 M core/po_match_service.py
 M core/reconciliation_service.py
 M core/settings.py
 M core/tax_helper.py
 M core/tax_policy.py
 M core/tax_settlement_service.py
 M core/utils/__init__.py
 M docs/CHANGELOG.md
 M docs/MASTER_MAP_DB.md
 M docs/MASTER_MAP_FLOW.md
 M docs/MASTER_MAP_MODULES.md
 M docs/PARKED_TASKS.md
 M frontend-v2/index.html
 M frontend-v2/package-lock.json
 M frontend-v2/package.json
 M frontend-v2/src/App.jsx
 M frontend-v2/src/api/bank_reconciliation.js
 M frontend-v2/src/api/cash.js
 M frontend-v2/src/api/coa.js
 M frontend-v2/src/api/contractor_billing.js
 M frontend-v2/src/api/customer_dp.js
 M frontend-v2/src/api/payroll.js
 M frontend-v2/src/api/rab.js
 M frontend-v2/src/api/tax.js
 M frontend-v2/src/components/CoaSelect.jsx
 M frontend-v2/src/components/CommercialInvoicePreviewModal.jsx
 M frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx
 M frontend-v2/src/components/SalesReceiptPreviewModal.jsx
 M frontend-v2/src/components/settings/AccountingSettingsTab.jsx
 M frontend-v2/src/components/settings/ModulesSettingsTab.jsx
 M frontend-v2/src/components/ui/CurrencyInput.jsx
 M frontend-v2/src/data/menuModules.js
 M frontend-v2/src/data/sidebar.json
 M frontend-v2/src/index.css
 M frontend-v2/src/layouts/Sidebar.jsx
 M frontend-v2/src/layouts/Topbar.jsx
 M frontend-v2/src/pages/AsetDaftarPage.jsx
 M frontend-v2/src/pages/BankAccountsPage.jsx
 M frontend-v2/src/pages/BankImportPage.jsx
 M frontend-v2/src/pages/BankReconciliationPage.jsx
 M frontend-v2/src/pages/COAPage.jsx
 M frontend-v2/src/pages/ContractorBillingPage.jsx
 M frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
 M frontend-v2/src/pages/DasarPajakPage.jsx
 M frontend-v2/src/pages/DbStructPage.jsx
 M frontend-v2/src/pages/DirectSalesPage.jsx
 M frontend-v2/src/pages/EmployeesPage.jsx
 M frontend-v2/src/pages/ExecutiveProjectCashPage.jsx
 M frontend-v2/src/pages/FieldUpahPage.jsx
 M frontend-v2/src/pages/GajiKantorPage.jsx
 M frontend-v2/src/pages/GajiMingguanPage.jsx
 M frontend-v2/src/pages/InventoryCategoriesPage.jsx
 M frontend-v2/src/pages/InventoryMovementsPage.jsx
 M frontend-v2/src/pages/InventoryStocktakePage.jsx
 M frontend-v2/src/pages/KasKecilLaporanPage.jsx
 M frontend-v2/src/pages/KasKecilPage.jsx
 M frontend-v2/src/pages/KasKeluarPage.jsx
 M frontend-v2/src/pages/KasMasukPage.jsx
 M frontend-v2/src/pages/LaporanPajakGajiPage.jsx
 M frontend-v2/src/pages/LoginPage.jsx
 M frontend-v2/src/pages/NeracaPage.jsx
 M frontend-v2/src/pages/PayrollPaymentsPage.jsx
 M frontend-v2/src/pages/ProjectCashAbsorptionPage.jsx
 M frontend-v2/src/pages/PurchaseInvoicesPage.jsx
 M frontend-v2/src/pages/RekapPajakPage.jsx
 M frontend-v2/src/pages/SaldoAwalPage.jsx
 M frontend-v2/src/pages/SalesInvoicesPage.jsx
 M frontend-v2/src/pages/SalesPaymentsPage.jsx
 M frontend-v2/src/pages/SettingsPage.jsx
 M frontend-v2/src/pages/TrialBalancePage.jsx
 M frontend-v2/src/pages/TutupBukuPage.jsx
 M frontend-v2/src/pages/UpahLapanganPage.jsx
 M frontend-v2/src/pages/UserGuidePage.jsx
 M frontend-v2/src/pages/WorkersPage.jsx
 M frontend-v2/src/services/MutationEngine.js
 M frontend-v2/src/utils/format.js
 M gl_engine/policy.py
 M gl_engine/reports.py
 M main.py
 M payroll/core/tax_calculator.py
 M payroll/core/validation.py
 M payroll/domain/bpjs_calculator.py
 M payroll/domain/payroll_orchestrator.py
 M payroll/domain/pph21_calculator.py
 M payroll/repositories/employee_repo.py
 M payroll/repositories/gaji_mingguan_repo.py
 M payroll/repositories/member_repo.py
 M payroll/repositories/payroll_payment_repo.py
 M payroll/repositories/upah_repo.py
 M payroll/repositories/worker_repo.py
 M payroll/routes/payroll_api_router.py
 M payroll/routes/payroll_payment_router.py
 M payroll/routes/pdf_api_router.py
 M payroll/services/employee_service.py
 M payroll/services/gaji_mingguan_service.py
 M payroll/services/gaji_service.py
 M payroll/services/group_service.py
 M payroll/services/kasbon_service.py
 M payroll/services/member_service.py
 M payroll/services/owner_payroll_summary_service.py
 M payroll/services/payroll_payment_service.py
 M payroll/services/project_labor_matrix_service.py
 M payroll/services/project_labor_report_service.py
 M payroll/services/upah_service.py
 M payroll/services/worker_service.py
 M rab/models.py
 M rab/repositories.py
 M rab/routes.py
 M rab/services.py
 M routes/__init__.py
 M routes/admin_routes.py
 M routes/annual_closing_routes.py
 M routes/arus_kas_api.py
 M routes/auth_api.py
 M routes/bank_account_api.py
 M routes/branches_api.py
 M routes/coa_api.py
 M routes/company_logo_api.py
 M routes/contractor_billing_api.py
 M routes/customer_dp_api.py
 M routes/customer_dp_print_api.py
 M routes/dashboard_api.py
 M routes/direct_sales_api.py
 M routes/docs_api.py
 M routes/executive_project_cash_api.py
 M routes/field_api.py
 M routes/fixed_asset_api.py
 M routes/import_routes.py
 M routes/inventory_api.py
 M routes/inventory_return_api.py
 M routes/material_procurement_report_api.py
 M routes/misc_api.py
 M routes/partner_api.py
 M routes/payroll_tax_report_api.py
 M routes/period_routes.py
 M routes/petty_cash_api.py
 M routes/project_api.py
 M routes/project_cash_absorption_api.py
 M routes/project_profitability_api.py
 M routes/purchase_api.py
 M routes/purchase_order_api.py
 M routes/purchase_report_api.py
 M routes/report_pdf_api.py
 M routes/reports_api.py
 M routes/saldo_awal_api.py
 M routes/sales_api.py
 M routes/settings_api.py
 M routes/tax_api.py
 M routes/transactions_api.py
 M seed_pilar_settings.py
 M server_err.log.old
 D tests/audit_date_quality_sweep.py
 D tests/conftest.py
 D tests/test_accounts_payable_contract.py
 D tests/test_accounts_receivable_contract.py
 D tests/test_active_cost_center_consolidation.py
 D tests/test_annual_closing_role_delegation.py
 D tests/test_arus_kas_reversal.py
 D tests/test_aset_ui_contract.py
 D tests/test_audit_3tier_fixes.py
 D tests/test_audit_service_fail_closed.py
 D tests/test_audit_trail_parameterization.py
 D tests/test_auth_change_password.py
 D tests/test_auth_heartbeat.py
 D tests/test_auth_lockout_semantics.py
 D tests/test_auth_login_logic.py
 D tests/test_auth_sessions.py
 D tests/test_backup_authorization.py
 D tests/test_balance_sheet_contract.py
 D tests/test_bank_reconciliation_quick_adjust.py
 D tests/test_bank_reconciliation_statement.py
 D tests/test_bank_ui_contract.py
 D tests/test_banking_regressions.py
 D tests/test_branch_isolation_audit.py
 D tests/test_branch_safe_trial_balance.py
 D tests/test_brief_20261028_tax_and_pkp_fixes.py
 D tests/test_buku_besar_header_recap.py
 D tests/test_business_document_renderer.py
 D tests/test_cash_bank_disbursement_print.py
 D tests/test_cash_bank_receipt_print.py
 D tests/test_cash_outward_direction_guard.py
 D tests/test_centralized_bank_claim_invariants.py
 D tests/test_coa_delete_guard.py
 D tests/test_coa_import_export_taxonomy.py
 D tests/test_coa_parser_perf.py
 D tests/test_coa_settings_parity.py
 D tests/test_coa_taxonomy.py
 D tests/test_commercial_sales_invoice.py
 D tests/test_company_logo_single_point.py
 D tests/test_contractor_billing_flow.py
 D tests/test_contractor_billing_void_and_lock.py
 D tests/test_customer_dp_alias_consolidation.py
 D tests/test_customer_dp_proforma_flow.py
 D tests/test_customer_dp_tax_withholding.py
 D tests/test_dashboard_branch_isolation.py
 D tests/test_dashboard_neraca_arus_kas_reconciliation.py
 D tests/test_dashboard_void_exclusion.py
 D tests/test_dashboard_year_dynamic.py
 D tests/test_db_selfheal.py
 D tests/test_direct_cash_sales_flow.py
 D tests/test_document_print_audit.py
 D tests/test_domain_isolation_payments.py
 D tests/test_e2e_pt_bangun_prima_mandiri.py
 D tests/test_exe_paths.py
 D tests/test_export_auth_contract.py
 D tests/test_f01_sales_revenue_ar.py
 D tests/test_f05_inventory_valuation.py
 D tests/test_f06_period_lock_exceptions.py
 D tests/test_f07_annual_closing.py
 D tests/test_f07_unlock_guard.py
 D tests/test_f09_f08_instant_cash_purchase.py
 D tests/test_f11_payroll_report_formula.py
 D tests/test_field_portal_financial_variables.py
 D tests/test_financial_visibility_and_reconciliation.py
 D tests/test_fixed_asset_controls.py
 D tests/test_fresh_db_baseline.py
 D tests/test_general_ledger_contract.py
 D tests/test_graphify_gap_closure.py
 D tests/test_head_branch_guard_consolidation.py
 D tests/test_import_export_ui_auth.py
 D tests/test_inv_categories_items_harmonization.py
 D tests/test_inv_category_jasa_harmonization.py
 D tests/test_inv_coa_resolution_consolidation.py
 D tests/test_inv_deactivate_guard.py
 D tests/test_inv_jenis_immutability.py
 D tests/test_inv_node_identity_guards.py
 D tests/test_inventory_flow_consolidation.py
 D tests/test_invoice_void_payments_filter.py
 D tests/test_journal_subledger_validation.py
 D tests/test_journal_voucher_print.py
 D tests/test_journal_zombie_cost_center.py
 D tests/test_kasbon_as_of_date.py
 D tests/test_kasbon_bank_standardization.py
 D tests/test_kasbon_draft_lifecycle.py
 D tests/test_kasbon_export_task3.py
 D tests/test_kasbon_lifecycle.py
 D tests/test_kasbon_mutasi.py
 D tests/test_kasbon_sunken_flaws_task1.py
 D tests/test_kasbon_ui_contract.py
 D tests/test_kasbon_voucher_print.py
 D tests/test_kwitansi_tax_profile_compliance.py
 D tests/test_labor_groups_audit_r2.py
 D tests/test_labor_groups_member_wiring.py
 D tests/test_menu_module_map.py
 D tests/test_no_negative_inventory.py
 D tests/test_official_sales_receipt.py
 D tests/test_owner_payroll_summary.py
 D tests/test_payment_and_dp_bank_standardization.py
 D tests/test_payment_empty_string_fk_sanitization.py
 D tests/test_payment_out_kasbon_allocation.py
 D tests/test_payroll_disbursement_slip_task4.py
 D tests/test_payroll_payment_integrity.py
 D tests/test_payroll_payment_orphan_task2.py
 D tests/test_payroll_put_void_guard_task8.py
 D tests/test_payroll_report_outputs.py
 D tests/test_payroll_reports_contract.py
 D tests/test_payroll_require_setting_fix.py
 D tests/test_payroll_task9_hardening.py
 D tests/test_payroll_tax_report.py
 D tests/test_period_closing_readiness_rigor.py
 D tests/test_period_lock_hardening.py
 D tests/test_period_lock_sod.py
 D tests/test_permission_keys.py
 D tests/test_petty_cash_bank_standardization.py
 D tests/test_petty_cash_daily_register.py
 D tests/test_petty_cash_disable_direct.py
 D tests/test_petty_cash_dual_control.py
 D tests/test_petty_cash_expense_slip.py
 D tests/test_petty_cash_funding_voucher.py
 D tests/test_petty_cash_refund_typing.py
 D tests/test_phase6.py
 D tests/test_pk_historical_cutoff_reproduce.py
 D tests/test_pk_historical_usage_cutoff.py
 D tests/test_pkp_declaration_guard.py
 D tests/test_pkp_toggle_matrix.py
 D tests/test_po_edit_sen_conversion.py
 D tests/test_po_invoice_match.py
 D tests/test_pph21_refund_nett_task7.py
 D tests/test_pph21_withholder_matrix.py
 D tests/test_pph21_ytd_task6.py
 D tests/test_ppn_rate_sync.py
 D tests/test_profit_loss_contract.py
 D tests/test_profit_loss_integration.py
 D tests/test_project_accounting_fixes.py
 D tests/test_project_labor_matrix.py
 D tests/test_project_labor_report.py
 D tests/test_project_material_return.py
 D tests/test_project_po_deadlock_guard.py
 D tests/test_project_settlement_and_profitability.py
 D tests/test_psak14_category_reclassification_guard.py
 D tests/test_purchase_ap_voucher_register.py
 D tests/test_purchase_disbursement_slip.py
 D tests/test_purchase_instant_cash_bank_claim.py
 D tests/test_purchase_nota_fisik.py
 D tests/test_purchase_order_lifecycle.py
 D tests/test_purchase_payment_controls.py
 D tests/test_purchase_project_inventory_flow.py
 D tests/test_purchase_step1_integrity.py
 D tests/test_purchase_step3_dual_tax.py
 D tests/test_purchase_step4_tax_void.py
 D tests/test_purchase_sunken_flaws_phase2.py
 D tests/test_purchase_sunken_flaws_remediation.py
 D tests/test_purchase_valuation_wiring.py
 D tests/test_purchase_warehouse_direct_asset_journal.py
 D tests/test_rab_ui_contract.py
 D tests/test_reconciliation_quick_adjust_unmatch_void.py
 D tests/test_registry_reconcile.py
 D tests/test_remediate_kas_kecil_payment_method.py
 D tests/test_rep12_material_procurement_report.py
 D tests/test_report_dp_position.py
 D tests/test_report_policy.py
 D tests/test_role_templates.py
 D tests/test_saldo_awal_balance_guard.py
 D tests/test_saldo_awal_cross_cutting_contract.py
 D tests/test_saldo_awal_money_contract.py
 D tests/test_sales_counter_audit_fixes.py
 D tests/test_sales_invoice_lines_inventory_sync.py
 D tests/test_sales_invoice_pph_withholding.py
 D tests/test_sales_invoice_void_cascade.py
 D tests/test_sales_invoice_write_path_integrity.py
 D tests/test_sales_payment_bank_claim.py
 D tests/test_sales_payment_dp_isolation.py
 D tests/test_sales_payment_input_integrity.py
 D tests/test_sales_tax_routing_fix.py
 D tests/test_settings_audit.py
 D tests/test_setup_node_claiming.py
 D tests/test_sidebar_backup_action.py
 D tests/test_sidebar_contract.py
 D tests/test_sunken_flaw_36_petty_cash_balance.py
 D tests/test_task1_ap_pk_gl_checklist.py
 D tests/test_task1_full_verification.py
 D tests/test_task1_pk_lifecycle.py
 D tests/test_task4_kasbon_period_close_non_blocking.py
 D tests/test_task5_worker_deduction_slot.py
 D tests/test_task6_dynamic_tax_regime.py
 D tests/test_task7_bank_recon_staging_separation.py
 D tests/test_tax_api_ter_and_lock.py
 D tests/test_tax_comprehensive_audit_closure.py
 D tests/test_tax_dpp_and_rounding_alignment.py
 D tests/test_tax_ledger_offset_and_closure.py
 D tests/test_tax_profile_tier_and_lock.py
 D tests/test_tax_purchase_and_pkp_temporal_verification.py
 D tests/test_tax_remediation_fiscal_flow.py
 D tests/test_tax_remediation_strict.py
 D tests/test_tax_remediation_tasks_1_to_6.py
 D tests/test_tax_report_contract.py
 D tests/test_tax_rounding_harmonization.py
 D tests/test_tax_settlement_bank_standardization.py
 D tests/test_tax_task7_task8_streamlined.py
 D tests/test_template_matrix_fix.py
 D tests/test_trial_balance_cumulative.py
 D tests/test_tutup_buku_ui_auth.py
 D tests/test_unregistered_module_guard.py
 D tests/test_user_list_hierarchy.py
 D tests/test_void_reversal_integrity.py
 D tests/test_wizard_handover.py
 D tests/test_wp00_isolation.py
 D tests/test_ws4_customer_dp.py
 D tests/test_ws4_customer_dp_ui_wiring.py
 D "tools/20260712_Perbaikan Keselarasan Frontend-Backend Payroll"
 D tools/20260712_audit_schema_runner_report.md
 D tools/20260712_schema_audit_report.md
 D tools/20260713_laporan_teknis_perbaikan_kode_cacing.md
 D tools/DESIGN.md
 D tools/FRONTEND_PHASE2_BRIEF.md
 D tools/PRODUCT.md
 D tools/README.md
 D "tools/Walkthrough Perbaikan Crash P0 (Banking) & Upgrade Skema (DBV-63)"
 D tools/align_branch_id_to_10000.py
 D tools/apply_anti_negative_trigger.py
 D tools/apply_dbv70.py
 D tools/apply_link02.py
 D tools/apply_v55.py
 D tools/audit_branch_zero.py
 D tools/audit_dashboard_neraca_reconciliation.py
 D tools/audit_data_check.py
 D tools/audit_db_parity.py
 D tools/audit_detail_q4.py
 D tools/audit_inv_rmb_check.py
 D tools/audit_live_kas_kecil_gl.py
 D tools/audit_payroll_payment_diagnostics.py
 D tools/audit_workers_kasbon.py
 D tools/check_coa_posisi.py
 D tools/check_db_setting.py
 D tools/check_dirty_names.py
 D tools/check_legacy_coas.py
 D tools/check_password.py
 D tools/check_payroll_status.py
 D tools/check_q1.py
 D tools/check_settings_coa.py
 D tools/check_user_status.py
 D tools/clean_legacy_4digit_coa.py
 D tools/cleansing_dbv64.py
 D tools/compare_v16_db_full.py
 D tools/compile_user_guide_pdf.py
 D tools/comprehensive_production_audit.py
 D tools/dead_code_scanner.py
 D tools/debug_period_branch.py
 D tools/debug_prive.py
 D tools/deep_audit_branch_schema.py
 D tools/deep_audit_brief.py
 D tools/deep_investigation_suite.py
 D tools/diag_branch_audit.ps1
 D tools/diag_customer_dp.ps1
 D tools/diag_customer_dp_report.ps1
 D tools/diag_dp_final.ps1
 D tools/diagnostic_numbering.py
 D tools/dump_coa_for_brief.py
 D tools/encrypt_database.py
 D tools/export_seed_coa_default.py
 D tools/find_hardcoded_accounts.py
 D tools/fix_coa_branch.py
 D tools/fix_dbv56_ids.py
 D tools/fix_dbv56_sales_purchase.py
 D tools/fix_modals.py
 D tools/fix_numbering.py
 D tools/fix_period_permissions.py
 D tools/fix_runner.py
 D tools/generate_dumps_markdown.py
 D tools/generate_traceability.py
 D tools/generate_triage.py
 D tools/hot_backup_wal.py
 D tools/import_tax_ter.py
 D tools/inspect_sir.py
 D tools/laporan_audit_dbv62.md
 D tools/migrate_petty_cash_constraints.py
 D tools/patch_master_branch_id.py
 D tools/patch_runner_ddl.py
 D tools/profile_coa.py
 D tools/query_inverted_cash.py
 D tools/recon_full_mapper.py
 D tools/reindex_modules.py
 D tools/remediate_bank_staging_to_reconciliation.py
 D tools/remediate_kas_kecil_coa_live.py
 D tools/remediate_kas_kecil_payment_method.py
 D tools/remediate_payment_draft_status_live.py
 D tools/remediate_production_anomalies.py
 D tools/remediate_void_orphan_settlements.py
 D tools/repair_fixed_assets_numbering_seed.py
 D tools/repair_kasbon_journal_desc.py
 D tools/repair_payroll_dbv74.py
 D tools/repair_required_tax_settings.py
 D tools/repair_tax_rates.py
 D tools/restore_autodrain_descriptions.py
 D tools/restore_real_kas_kecil_transactions.py
 D tools/sample_ter_2024.csv
 D tools/sanitize_master_casing.py
 D tools/sanitize_tax_orphan_data.py
 D tools/seed_coa_anchor2_pillars.py
 D tools/seed_coa_from_excel.py
 D tools/seed_coa_taxonomy.py
 D tools/superadmin.py
 D tools/sync_dbv80.py
 D tools/sync_docs.py
 D tools/sync_numbering_db.py
 D tools/sync_period_sod_settings.py
 D tools/sync_schema_depreciation.py
 D tools/sync_schema_fixed_assets.py
 D tools/sync_sidebar.py
 D tools/test_coa.py
 D tools/test_preflight_2026_09.py
 D tools/test_t009.py
 D tools/upgrade_dbv64.py
 D tools/verify_data_integrity.py
 D tools/verify_period_checklist.py
 D tools/verify_unbalanced_journals.py
?? "20261116 - audit/"
?? AUDIT/2026-11-14_AUDIT_ARSITEKTUR_PSAK_ERP_PAJAK.md
?? AUDIT/2026-11-14_MASTER_BLUEPRINT_UPGRADE_DBV88_FINAL.md
?? AUDIT/2026-11-14_SELF_BRIEF_COUNTER_AUDIT_LANJUTAN_DBV87.md
?? AUDIT/2026-11-14_SELF_BRIEF_GELOMBANG_1.md
?? AUDIT/2026-11-14_SELF_BRIEF_KELOMPOK_1_DBV87.md
?? AUDIT/261123_01_OBSERVASI_TAHAP0_PRECHECK_DAN_TITIK1_DP.md
?? AUDIT/261123_02_OBSERVASI_TAHAP0_TITIK2_KWITANSI_TAGIHAN_NOL.md
?? AUDIT/261123_03_OBSERVASI_TAHAP0_TITIK3_REVISI_KONTRAK_PUT.md
?? AUDIT/261123_04_OBSERVASI_TAHAP0_TITIK4_RETENSI.md
?? AUDIT/261123_05_OBSERVASI_TAHAP0_TITIK5_VOID_JOURNAL_DAN_PPN.md
?? AUDIT/261123_06_OBSERVASI_TAHAP0_POSTCHECK_INTEGRITAS.md
?? AUDIT/261123_07_LAPORAN_EKSEKUSI_GELOMBANG_1_CONTRACTOR_BILLING.md
?? AUDIT/261123_08_LAPORAN_GELOMBANG_2_3_DAN_BLAST_RADIUS.md
?? AUDIT/2611AUDIT/
?? PANDUAN/
?? "audit bundle studio - old.pyw"
?? "audit bundle studio.pyw"
?? "audit_bundler_core - Copy/"
?? audit_bundler_core/
?? audit_reports/
?? core/commercial_tax_settlement_service.py
?? core/settings_hygiene.py
?? database.sqlite
?? docs/2026-11-12_SELFBRIEF_REFACTOR_PAYROLL_B_DAN_C.md
?? docs/AUDIT_PRODUCTION_READINESS_2026-11-21.md
?? docs/COUNTER_AUDIT_REMEDIATION_2026-11-22.md
?? docs/PLAN_REMEDIATION_PRODUCTION_READINESS_2026-11-22.md
?? docs/audit_reports/2026-11-09_ANALISIS_PEMAHAMAN_KODE_WORKSPACE.md
?? docs/plans/2026-11-09_RENCANA_ARSITEKTUR_REKONSILIASI_BANK_MANY_TO_ONE.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_DAN_AUDIT_PEMBAYARAN_GELONDONGAN_DAN_REKONSILIASI.md
?? docs/selfbriefs/2026-11-09_SELFBRIEF_RENCANA_PERBAIKAN_GUARDRAIL_VOID_DAN_PERIOD_LOCK.md
?? docs/sign_offs/2026-11-09_Audit_Kesiapan_Produksi_dan_Konsolidasi_Baseline_ERP.md
?? docs/sign_offs/2026-11-10_Bank_Import_Balance_Chain_Lock_And_Hash_Diff_Approval.md
?? docs/sign_offs/2026-11-12_Refactor_Payroll_PMK168_Dan_Ergonomi_Gaji_Kantor.md
?? docs/sign_offs/2026-11-13_Hardening_Import_Routes_Dan_Sync_Atomicity.md
?? docs/sign_offs/2026-11-14_Gelombang_1_Audit_Arsitektur.md
?? docs/sign_offs/2026-11-16_Annual_Closing_Pribadi_SAK_EMKM.md
?? docs/sign_offs/2026-11-16_Overhaul_Halaman_Login_Dan_About_Modal.md
?? docs/sign_offs/2026-11-17_Perbaikan_Terpadu_Sumber_Dana_COA_Dan_Kasbon.md
?? docs/sign_offs/2026-11-21_Hardening_Aliran_Data_DBV87_H01_H02_H03.md
?? "dokumentasi project/"
?? frontend-v2/public/assets/
?? frontend-v2/src/api/annualClosing.js
?? frontend-v2/src/components/AboutModal.jsx
?? frontend-v2/src/components/CeplokHeroAnimation.jsx
?? frontend-v2/src/components/periods/
?? pack_from_anchor_full.bat
?? pack_from_anchor_full.py
?? tests/test_contractor_billing_closure.py
?? tests/test_contractor_billing_wave1.py
?? tests/test_counter_audit_track_a.py
?? tests/test_h01_inventory_decimal_parity.py
?? tests/test_h02_payroll_formula_and_journal_guard.py
?? tests/test_h03_period_close_subledger_recon.py
?? tests/test_t04_k07_verification.py
?? tests/test_t05_inventory_compliance.py
?? tests/test_t06_rbac_get_guards.py
?? tests/test_t07_non_destructive_void.py
?? tests/test_t08_kwitansi_ar_settlement.py
?? tests/test_t09_tax_settlement.py
?? tests/test_t10_f10_f12.py
?? tests/test_t11_kas_bank_rekon.py
?? tests/test_t12_sapu_bersih.py
?? tests/test_t13_sapu_bersih.py
?? tests/test_t14_commercial_tax_settlement.py
?? tests/test_t15_commercial_tax_summary.py
?? tests/test_t16_master_coa.py
?? tests/test_t17_worker_deactivate.py
?? tests/test_target1_contractor_contract_revision.py
?? tests/test_target2_saldo_awal_batch_guards.py
?? tests/test_wave1a_remediation.py
?? tests/test_wave1b_remediation.py
?? tests/test_wave1c_remediation.py
?? tests/test_wave2_remediation.py
?? tests/test_wave3_remediation.py
?? tests/test_wave4_remediation.py
```
