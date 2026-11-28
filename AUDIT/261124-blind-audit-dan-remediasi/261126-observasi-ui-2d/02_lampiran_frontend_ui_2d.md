# Lampiran 2: Bukti Verbatim Frontend, Klien API, & Peta Pemanggil — Sub-Wave UI-2D

Berkas ini memuat output mentah `Select-String` dan kutipan verbatim bernomor baris eksak untuk seluruh berkas frontend dan klien API dalam ruang lingkup Observasi Tahap 1 Sub-Wave UI-2D.

---

## 1. Output Mentah `Select-String` (Peta Pemanggil & `window.confirm`)

### 1.1 Pencarian Pemanggil `voidSalesInvoice`, `voidSalesPayment`, `voidDownPayment` di `frontend-v2\src`
**Perintah:**
```powershell
Get-ChildItem -Path "frontend-v2\src" -Recurse -File -Include *.js,*.jsx | Select-String -Pattern "voidSalesInvoice|voidSalesPayment|voidDownPayment" | Format-Table -AutoSize -Wrap
```
**Output mentah utuh:**
```text
IgnoreCase LineNumber Line                                                                                             
---------- ---------- ----                                                                                             
      True         21 export const voidDownPayment = (kode) => DEL(`/sales/down-payments/${kode}`);                    
      True        101 export const voidSalesInvoice     = (kode)  => DEL(`/sales/invoices/${kode}`);                   
      True        124 export const voidSalesPayment     = (kode)  =>                                                   
                      DEL(`/sales/payments-in/${encodeURIComponent(kode)}`);                                           
      True         12 import { listDownPayments, getDownPayment, createDownPayment, postDownPayment, applyDownPayment, 
                      voidDownPayment, resolveDownPayment, previewDPReceipt, printDPReceipt } from                     
                      '../api/customer_dp';                                                                            
      True        362       await voidDownPayment(kode);                                                               
      True          9   createSalesInvoice, voidSalesInvoice, previewSalesInvoice, printSalesInvoice,                  
      True        406       await voidSalesInvoice(id);                                                                
      True          9   getSalesPayments, createSalesPayment, voidSalesPayment, getSalesInvoices, previewSalesReceipt, 
                      printSalesReceipt                                                                                
      True        291       await voidSalesPayment(row.kode);                                                          
```

### 1.2 Pencarian `confirm(` pada 3 Halaman Target
**Perintah:**
```powershell
Select-String -Path "frontend-v2\src\pages\SalesInvoicesPage.jsx","frontend-v2\src\pages\SalesPaymentsPage.jsx","frontend-v2\src\pages\CustomerDownPaymentsPage.jsx" -Pattern "confirm\("
```
**Output mentah utuh:**
```text
frontend-v2\src\pages\SalesInvoicesPage.jsx:403:    if (!window.confirm(`Void invoice ${id}? Jurnal piutang dan 
pergerakan persediaan akan dibatalkan otomatis.`)) return;
frontend-v2\src\pages\SalesPaymentsPage.jsx:287:    const confirmed = window.confirm(`Apakah Anda yakin ingin 
membatalkan (VOID) penerimaan ${row.kode}? Jurnal dan mutasi bank/kas akan dibalik otomatis.`);
frontend-v2\src\pages\CustomerDownPaymentsPage.jsx:359:    if (!window.confirm('Void uang muka ini? Jurnal penerimaan 
akan dibatalkan. Jika sudah ada alokasi aktif, sistem meminta resolusi owner.')) return;
frontend-v2\src\pages\CustomerDownPaymentsPage.jsx:404:    if (!window.confirm(`Yakin ${resolveForm.action === 
'REFUND' ? 'MENGEMBALIKAN' : 'MENGHANGUSKAN'} sisa uang muka ${detail.kode}? Tindakan ini memposting jurnal 
permanen.`)) return;
```
*(Catatan: baris 404 pada `CustomerDownPaymentsPage.jsx` adalah konfirmasi aksi `resolve` (`REFUND`/`FORFEIT`), bukan aksi void awal.)*

---

## 2. Klien API (`client.js`, `purchase.js`, `customer_dp.js`, `enums.js`)

### 2.1 `frontend-v2\src\api\client.js` (baris 112–156 & 282–304)
```javascript
112: async function _apiCallInner(method, path, body = null, isRetry = false) {
113:   const opts = {
114:     method,
115:     headers: { 'Content-Type': 'application/json' },
116:     credentials: 'include',
117:   };
118: 
119:   if (method === 'POST' || method === 'PUT' || method === 'PATCH') {
120:     try {
121:       opts.headers['Idempotency-Key'] = crypto.randomUUID();
122:     } catch {
123:       opts.headers['Idempotency-Key'] = Date.now().toString(36) + Math.random().toString(36).substr(2);
124:     }
125:   }
126: 
127:   if (body) opts.body = JSON.stringify(body);
128: 
129:   const url = path.startsWith('/inv/') ? path : BASE + path;
130: 
131:   const token = localStorage.getItem('gl_token');
132:   if (token) opts.headers['Authorization'] = 'Bearer ' + token;
133:   const deviceId = localStorage.getItem('coffeeco_device_id');
134:   if (deviceId) opts.headers['X-Device-Id'] = deviceId;
135: 
136:   const returnQueued = async (promise) => {
137:     const result = await promise;
138:     window.__lastMutationQueued = Date.now();
139:     return { ...result, _isQueued: true };
140:   };
141: 
142:   // TRANSPORT RESOLVER: Route to Queue if Offline
143:   // (Sesi karantina onboarding TIDAK boleh masuk antrean — wizard butuh
144:   // eksekusi langsung agar handshake auth tetap konsisten.)
145:   const isMutation = method === 'POST' || method === 'PUT' || method === 'PATCH' || method === 'DELETE';
146:   if (isMutation && ConnectionManager.state === CONNECTION_STATE.OFFLINE && !window.__quarantineSession) {
147:     console.warn(`[Transport Resolver] System Offline. Queueing ${method} ${url}`);
148:     return await returnQueued(MutationEngine.enqueue({
149:       method,
150:       url,
151:       payload: body,
152:       headers: opts.headers,
153:       priority: MUTATION_PRIORITY.NORMAL
154:     }));
155:   }
```
```javascript
282: // Wrapper telemetry: SATU choke point untuk semua jalur error _apiCallInner
283: // (network, parse, HTTP). Antrean offline tidak pernah throw → tidak ter-log.
284: async function apiCall(method, path, body = null) {
285:   const url = path.startsWith('/inv/') ? path : BASE + path;
286:   try {
287:     return await _apiCallInner(method, path, body);
288:   } catch (err) {
289:     _telemetry('ERR', {
290:       method,
291:       endpoint: url,
292:       status: err?.status ?? null, // dead regex replaced by the attached property
293:       msg: err?.message || 'unknown error',
294:     });
295:     throw err;
296:   }
297: }
298: 
299: export const GET = (path) => apiCall('GET', path);
300: export const POST = (path, body) => apiCall('POST', path, body);
301: export const PUT = (path, body) => apiCall('PUT', path, body);
302: export const PATCH = (path, body) => apiCall('PATCH', path, body);
303: export const DEL = (path) => apiCall('DELETE', path);
```
**Catatan:** `frontend-v2\src\api\sales.js` tidak ada di repositori; fungsi API penjualan (`voidSalesInvoice`, `voidSalesPayment`) berada di `frontend-v2\src\api\purchase.js`, sedangkan `voidDownPayment` berada di `frontend-v2\src\api\customer_dp.js`.

### 2.2 `frontend-v2\src\api\purchase.js` (baris 1–3, 90–135)
```javascript
1: // [FULL FROZEN FILE]
2: import { GET, POST, PATCH, DEL, downloadFile, postDownloadFile } from './client';
3: import { TX } from './enums';
```
```javascript
90: // ── Sales Invoices (AR) ───────────────────────────────────────────
91: export const getSalesInvoices     = (params = {}) => {
92:   const q = new URLSearchParams(params).toString();
93:   return GET(`/sales/invoices${q ? '?' + q : ''}`).then(res => {
94:     if (Array.isArray(res)) return res.map(mapSalesInvoice);
95:     if (res && res.data) return { ...res, data: res.data.map(mapSalesInvoice) };
96:     return res;
97:   });
98: };
99: export const getSalesInvoice      = (kode)  => GET(`/sales/invoices/${kode}`).then(res => res ? mapSalesInvoice(res.data || res) : res);
100: export const createSalesInvoice   = (body)  => POST('/sales/invoices', body);
101: export const voidSalesInvoice     = (kode)  => DEL(`/sales/invoices/${kode}`);
102: export const previewSalesInvoice = (kode) => downloadFile(
103:   `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-preview?output_format=PDF`,
104:   `${kode}-preview.pdf`,
105: );
106: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
107: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
108: export const printSalesInvoice = (kode) => postDownloadFile(
109:   `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-print?output_format=PDF`,
110:   `${kode}.pdf`,
111: );
112: export const downloadSalesRegisterPdf = (params) => {
113:   const q = new URLSearchParams(params).toString();
114:   return downloadFile(`/sales/reports/invoice-register/pdf?${q}`, 'register-faktur-penjualan.pdf');
115: };
116: export const getSalesSummary      = ()      => GET('/sales/summary');
117: 
118: // ── Sales Payments ─────────────────────────────────────────────────
119: export const getSalesPayments     = (params = {}) => {
120:   const q = new URLSearchParams(params).toString();
121:   return GET(`/sales/payments-in${q ? '?' + q : ''}`);
122: };
123: export const createSalesPayment   = (body)  => POST('/sales/payments-in', body);
124: export const voidSalesPayment     = (kode)  => DEL(`/sales/payments-in/${encodeURIComponent(kode)}`);
125: export const previewSalesReceipt = (kode) => downloadFile(
126:   `/sales/payments-in/${encodeURIComponent(kode)}/receipt-preview?output_format=PDF`,
127:   `${kode}-preview.pdf`,
128: );
129: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
130: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
131: export const printSalesReceipt = (kode) => postDownloadFile(
132:   `/sales/payments-in/${encodeURIComponent(kode)}/receipt-print?output_format=PDF`,
133:   `${kode}.pdf`,
134: );
```

### 2.3 `frontend-v2\src\api\customer_dp.js` (baris 1–33)
```javascript
1: // frontend-v2/src/api/customer_dp.js
2: // WS-4 UI (2026-09-07): Uang Muka Pelanggan (Customer Down Payment).
3: // Backend: routes/customer_dp_api.py + routes/customer_dp_print_api.py
4: // Kontrak nominal: body Decimal rupiah (backend konversi ke sen).
5: import { GET, POST, DEL, downloadFile, postDownloadFile } from './client';
6: 
7: export const listDownPayments = (params = {}) => {
8:   const q = new URLSearchParams(params).toString();
9:   return GET(`/sales/down-payments${q ? '?' + q : ''}`);
10: };
11: 
12: export const getDownPayment = (kode) => GET(`/sales/down-payments/${kode}`);
13: 
14: // body: { customer_kode, tanggal, payment_method_kode, bank_account_kode?,
15: //         nominal_total, dpp?, keterangan?, no_ref_eksternal? }
16: export const createDownPayment = (body) => POST('/sales/down-payments', body);
17: 
18: export const applyDownPayment = (kode, body) =>
19:   POST(`/sales/down-payments/${kode}/apply`, body); // body: { invoice_kode, nominal_alokasi, tanggal? }
20: 
21: export const voidDownPayment = (kode) => DEL(`/sales/down-payments/${kode}`);
22: 
23: export const postDownPayment = (kode, body = {}) =>
24:   POST(`/sales/down-payments/${encodeURIComponent(kode)}/post`, body);
25: 
26: // body: { action: 'REFUND'|'FORFEIT', keterangan?, bank_account_kode?, metode_pembayaran?, tanggal? }
27: export const resolveDownPayment = (kode, body) => POST(`/sales/down-payments/${kode}/resolve`, body);
28: 
29: export const previewDPReceipt = (kode) =>
30:   downloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-preview`, `kwitansi-${kode}.pdf`);
31: 
32: export const printDPReceipt = (kode) =>
33:   postDownloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-print`, `kwitansi-${kode}.pdf`);
```

### 2.4 `frontend-v2\src\api\enums.js` (baris 1–30)
```javascript
1: // [FULL FROZEN FILE]
2: /**
3:  * @file src/api/enums.js
4:  * @description Sumber kebenaran tunggal untuk semua konstanta enum yang dipakai
5:  * di seluruh frontend. Nilai-nilai ini harus 100% identik dengan yang ada di
6:  * backend: core/enums.py dan status yang dikembalikan oleh masing-masing API.
7:  *
8:  * ATURAN:
9:  * - DILARANG menulis string status (contoh: 'OUTSTANDING', 'VOID') secara
10:  *   hardcoded di file JSX manapun.
11:  * - Selalu import dari file ini.
12:  * - Jika backend menambah nilai enum baru → tambahkan di sini PERTAMA,
13:  *   sebelum dipakai di file manapun.
14:  *
15:  * REFERENSI BACKEND:
16:  *   - Enum status transaksi  : core/enums.py → class TransactionStatus
17:  *   - Status bank statement  : routes/bank_api.py (STAGING, POSTED)
18:  *   - Field AR invoice       : routes/sales_api.py → _invoice_response_ar()
19:  *   - Field AP invoice       : routes/purchase_api.py (inv['sisa_hutang'])
20:  */
21: 
22: // ── TransactionStatus (core/enums.py) ─────────────────────────────────────────
23: export const TX = {
24:   OUTSTANDING:  'OUTSTANDING',
25:   PARTIAL:      'PARTIAL',
26:   LUNAS:        'LUNAS',
27:   VOID:         'VOID',
28:   POSTED:       'POSTED',
29: };
```

---

## 3. Halaman Target: `SalesInvoicesPage.jsx`

### 3.1 Header, Import, & State (`frontend-v2\src\pages\SalesInvoicesPage.jsx`, baris 1–20, 42–48, 91)
```jsx
1: // [OVERRIDE FROZEN FILE — TIKET T-10 K-13: Pemisahan Pajak 3-Arah (PPN / PB1 / PPH) Penjualan]
2: import { getLocalDateStr, getLocalMonthStartStr, formatDate } from '../utils/date';
3: import { formatRp, calcTaxBpSen } from '../utils/format';
4: import { useState, useEffect, useCallback, useMemo } from 'react';
5: import { Card, CurrencyInput, DataTable, Button, Modal, SearchableSelect, AsyncSearchableSelect } from '../components/ui';
6: import { useToast } from '../context/ToastContext';
7: import {
8:   getSalesInvoices, getSalesInvoice,
9:   createSalesInvoice, voidSalesInvoice, previewSalesInvoice, printSalesInvoice,
10:   getSalesSummary, downloadSalesRegisterPdf, getTaxRates
11: } from '../api/purchase';
12: import { getProjects } from '../api/project';
13: import { getSettings } from '../api/settings';
14: import { useAppContext } from '../context/AppContext';
15: import { getCustomers } from '../api/partner';
16: import { TX } from '../api/enums';
17: import { getInventoryItems, getInventoryLocations } from '../api/inventory';
18: import CoaSelect from '../components/CoaSelect';
19: import CommercialInvoicePreviewModal from '../components/CommercialInvoicePreviewModal';
```
```jsx
42: const STATUS_COLORS = {
43:   OUTSTANDING: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
44:   LUNAS:       'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
45:   PAID:        'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
46:   VOID:        'bg-[var(--color-border)] text-[var(--color-muted)]',
47:   PARTIAL:     'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]',
48: };
```
```jsx
91:   const [voidLoading, setVoidLoading] = useState(null);
```

### 3.2 Alur Void & Tombol Void (`frontend-v2\src\pages\SalesInvoicesPage.jsx`, baris 394–415, 452–471, 544–566)
```jsx
394:   const handleVoid = async (target) => {
395:     const id = typeof target === 'object' ? target.kode : target;
396:     const rowStatus = typeof target === 'object' ? target.status : (detailData?.kode === id ? detailData.status : null);
397: 
398:     if (rowStatus && (rowStatus === TX.PARTIAL || rowStatus === TX.LUNAS || rowStatus === 'PARTIAL' || rowStatus === 'LUNAS')) {
399:       alert(`Faktur ${id} berstatus ${rowStatus} dan memiliki transaksi penerimaan/pembayaran aktif.\n\nSesuai standar akuntansi akrual, faktur tidak dapat dibatalkan langsung sebelum seluruh voucher pembayaran terkait dibatalkan.\n\nSilakan buka menu Penerimaan Penjualan (Sales Payments) dan batalkan (VOID) penerimaan pembayaran terkait terlebih dahulu.`);
400:       return;
401:     }
402: 
403:     if (!window.confirm(`Void invoice ${id}? Jurnal piutang dan pergerakan persediaan akan dibatalkan otomatis.`)) return;
404:     setVoidLoading(id);
405:     try {
406:       await voidSalesInvoice(id);
407:       toast('Invoice berhasil di-void', 'success');
408:       load();
409:       if (detailOpen) { setDetailOpen(false); setDetailData(null); }
410:     } catch (e) {
411:       toast(e?.message || 'Gagal void', 'error');
412:     } finally {
413:       setVoidLoading(null);
414:     }
415:   };
```
```jsx
452:       key: '_actions', label: '', width: '160px',
453:       render: (_, row) => (
454:         <div className="flex gap-1">
455:           <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
456:           <Button size="sm" variant="ghost" onClick={() => openInvoicePreview(row.kode)} title="Pratinjau / Cetak Faktur (A4)">🖨️ Cetak</Button>
457:           {row.status !== TX.VOID && row.status !== 'VOID' && (
458:             <Button
459:               size="sm"
460:               variant="ghost"
461:               onClick={() => handleVoid(row)}
462:               loading={voidLoading === row.kode}
463:               className="text-[var(--color-red)]"
464:               title={row.status === TX.OUTSTANDING ? 'Batalkan faktur ini' : 'Faktur memiliki pembayaran aktif. Klik untuk petunjuk pembatalan.'}
465:             >
466:               Void
467:             </Button>
468:           )}
469:         </div>
470:       ),
471:     },
```
```jsx
544:       {/* Detail Modal */}
545:       <Modal isOpen={detailOpen} onClose={() => { setDetailOpen(false); setDetailData(null); }} title="Detail Tagihan Penjualan" size="lg"
546:         footer={detailData ? (
547:           <div className="flex w-full items-center justify-between gap-2">
548:             <div className="flex gap-2">
549:               <Button size="sm" onClick={() => openInvoicePreview(detailData.kode)} title="Preview Faktur & Cetak Resmi">
550:                 🖨️ Preview Faktur &amp; Cetak Resmi (A4)
551:               </Button>
552:             </div>
553:             {detailData.status !== TX.VOID && detailData.status !== 'VOID' && (
554:               <Button
555:                 variant="danger"
556:                 size="sm"
557:                 onClick={() => handleVoid(detailData)}
558:                 loading={voidLoading === detailData?.kode}
559:                 title={detailData.status === TX.OUTSTANDING ? 'Batalkan faktur ini' : 'Faktur memiliki pembayaran aktif. Klik untuk petunjuk pembatalan.'}
560:               >
561:                 Void
562:               </Button>
563:             )}
564:           </div>
565:         ) : null}
566:       >
```

---

## 4. Halaman Target: `SalesPaymentsPage.jsx`

### 4.1 Header, Import, & State (`frontend-v2\src\pages\SalesPaymentsPage.jsx`, baris 1–19, 58–63)
```jsx
1: // [OVERRIDE FROZEN FILE — TIKET T-08 / K-11, 2026-11-19]
2: import { getLocalDateStr, formatDate } from '../utils/date';
3: import { formatRp } from '../utils/format';
4: import { useState, useEffect, useCallback, useMemo } from 'react';
5: import { useSearchParams } from 'react-router-dom';
6: import { Card, CurrencyInput, DataTable, Button, Modal } from '../components/ui';
7: import { useToast } from '../context/ToastContext';
8: import {
9:   getSalesPayments, createSalesPayment, voidSalesPayment, getSalesInvoices, previewSalesReceipt, printSalesReceipt
10: } from '../api/purchase';
11: import { listContractorBillings } from '../api/contractor_billing';
12: import { getBankAccounts } from '../api/bank';
13: // import { getPaymentMethods, getSettings } from '../api/settings';
14: import { getPaymentMethods } from '../api/settings'; // getSettings diarsipkan (unused)
15: import { getCoaList } from '../api/coa';
16: import { TX } from '../api/enums';
17: import CoaSelect from '../components/CoaSelect';
18: import SalesReceiptPreviewModal from '../components/SalesReceiptPreviewModal';
19: 
```
```jsx
58:   const [createOpen, setCreateOpen] = useState(false);
59:   const [saving, setSaving]         = useState(false);
60:   const [receiptAction, setReceiptAction] = useState('');
61:   const [voidingKode, setVoidingKode] = useState('');
62:   const [receiptPreviewOpen, setReceiptPreviewOpen] = useState(false);
63:   const [selectedPaymentData, setSelectedPaymentData] = useState(null);
```

### 4.2 Alur Void & Tombol Batal (`frontend-v2\src\pages\SalesPaymentsPage.jsx`, baris 285–300, 323–360)
```jsx
285:   const handleVoid = async (row) => {
286:     if (!row.kode) return;
287:     const confirmed = window.confirm(`Apakah Anda yakin ingin membatalkan (VOID) penerimaan ${row.kode}? Jurnal dan mutasi bank/kas akan dibalik otomatis.`);
288:     if (!confirmed) return;
289:     setVoidingKode(row.kode);
290:     try {
291:       await voidSalesPayment(row.kode);
292:       toast(`Penerimaan ${row.kode} berhasil dibatalkan`, 'success');
293:       load();
294:       loadInvoices();
295:     } catch (e) {
296:       toast(e?.message || 'Gagal membatalkan penerimaan', 'error');
297:     } finally {
298:       setVoidingKode('');
299:     }
300:   };
```
```jsx
323:     { key: 'status', label: 'Status', width: '110px', render: (v) => {
324:       const isVoid = v === TX.VOID || v === 'VOID';
325:       return (
326:         <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
327:           isVoid ? 'bg-[var(--color-red-light,#fee2e2)] text-[var(--color-red-dark,#991b1b)]' : 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]'
328:         }`}>
329:           {isVoid ? 'Dibatalkan' : 'Tercatat'}
330:         </span>
331:       );
332:     } },
333:     { key: 'no_ref_eksternal', label: 'Ref', width: '120px', render: (v) => v || '-' },
334:     { key: 'actions', label: '', width: '230px', render: (_, row) => {
335:       const isVoid = row.status === TX.VOID || row.status === 'VOID';
336:       return (
337:         <div className="flex justify-end gap-1">
338:           <Button
339:             size="sm"
340:             variant="secondary"
341:             onClick={() => { setSelectedPaymentData(row); setReceiptPreviewOpen(true); }}
342:             title="Pratinjau &amp; Cetak Kwitansi Resmi (A5 Landscape)"
343:           >
344:             🧾 Kwitansi (A5)
345:           </Button>
346:           {!isVoid && (
347:             <Button
348:               size="sm"
349:               variant="danger"
350:               onClick={() => handleVoid(row)}
351:               loading={voidingKode === row.kode}
352:               disabled={voidingKode === row.kode}
353:             >
354:               Batal
355:             </Button>
356:           )}
357:         </div>
358:       );
359:     } },
360:   ];
```

---

## 5. Halaman Target: `CustomerDownPaymentsPage.jsx`

### 5.1 Header, Import, & State (`frontend-v2\src\pages\CustomerDownPaymentsPage.jsx`, baris 1–30, 71–89)
```jsx
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: // frontend-v2/src/pages/CustomerDownPaymentsPage.jsx
4: // WS-4 UI (2026-09-07): Uang Muka Pelanggan (Customer Down Payment).
5: // Siklus: Terima (Fase 1) → Alokasi ke Faktur (Fase 2) → Void/Resolusi (Fase 3)
6: //         + Kwitansi preview/cetak (customer_dp_print_api.py).
7: // Prinsip akuntansi: uang muka = LIABILITAS saat diterima (bukan pendapatan);
8: // pendapatan diakui saat faktur/milestone terbit — ditangani backend (PSAK 72).
9: import { useState, useEffect, useCallback } from 'react';
10: import { Card, DataTable, Button, Modal, CurrencyInput } from '../components/ui';
11: import { useToast } from '../context/ToastContext';
12: import { listDownPayments, getDownPayment, createDownPayment, postDownPayment, applyDownPayment, voidDownPayment, resolveDownPayment, previewDPReceipt, printDPReceipt } from '../api/customer_dp';
13: import { getCustomers } from '../api/partner';
14: import { getSalesInvoices } from '../api/purchase';
15: import { listContractorBillings } from '../api/contractor_billing';
16: import { getPaymentMethods, getSettings } from '../api/settings';
17: import { getBankAccounts } from '../api/bank';
18: import { TX } from '../api/enums';
19: 
20: const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
21: 
22: const DP_STATUS_COLORS = {
23:   WAITING_PAYMENT: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
24:   OPEN: 'bg-[var(--color-blue-light)] text-[var(--color-blue)]',
25:   APPLIED: 'bg-[var(--color-green-light)] text-[var(--color-green)]',
26:   NEEDS_RESOLUTION: 'bg-[var(--color-amber-light)] text-[var(--color-amber)]',
27:   RESOLVED: 'bg-[var(--color-muted)] text-[var(--color-text)]',
28:   VOID: 'bg-[var(--color-red-light)] text-[var(--color-red)]',
29: };
```
```jsx
71:   const [detail, setDetail]           = useState(null);        // objek DP dari getDownPayment
72:   const [detailLoading, setDetailLoading] = useState(false);
73:   const [allocOpen, setAllocOpen]     = useState(false);
74:   const [invOptions, setInvOptions]   = useState([]);
75:   const [invLoading, setInvLoading]   = useState(false);
76:   const [allocForm, setAllocForm]     = useState({ invoice_kode: '', nominal_alokasi: '', tanggal: '' });
77:   const [allocSaving, setAllocSaving] = useState(false);
78:   const [voidLoading, setVoidLoading] = useState(null);
79:   const [receiptLoading, setReceiptLoading] = useState('');
80: 
81:   const [resolveOpen, setResolveOpen] = useState(false);
82:   const [resolveForm, setResolveForm] = useState({
83:     action: 'REFUND',
84:     metode_pembayaran: 'TRANSFER',
85:     tanggal: '',
86:     keterangan: '',
87:     bank_account_kode: '',
88:   });
89:   const [resolveSaving, setResolveSaving] = useState(false);
```

### 5.2 Alur Void, Resolve, Tabel, & Modal Detail (`frontend-v2\src\pages\CustomerDownPaymentsPage.jsx`, baris 275–281, 357–426, 462–497, 766–789)
```jsx
275:   const openDetail = (kode) => {
276:     setDetailLoading(true);
277:     getDownPayment(kode)
278:       .then((d) => { setDetail(d); setAllocForm({ invoice_kode: '', nominal_alokasi: '', tanggal: '' }); })
279:       .catch((e) => toast(e?.message || 'Gagal memuat detail', 'error'))
280:       .finally(() => setDetailLoading(false));
281:   };
```
```jsx
357:   // ── Fase 3a: Void ───────────────────────────────────────────────────────────
358:   const handleVoid = async (kode) => {
359:     if (!window.confirm('Void uang muka ini? Jurnal penerimaan akan dibatalkan. Jika sudah ada alokasi aktif, sistem meminta resolusi owner.')) return;
360:     setVoidLoading(kode);
361:     try {
362:       await voidDownPayment(kode);
363:       toast('Uang muka di-void', 'success');
364:       if (detail?.kode === kode) setDetail(null);
365:       load();
366:     } catch (e) {
367:       toast(e?.message || 'Gagal void', 'error');
368:     } finally {
369:       setVoidLoading(null);
370:     }
371:   };
372: 
373:   // ── Fase 3b: Resolusi (REFUND / FORFEIT) ────────────────────────────────────
374:   const openResolve = () => {
375:     const dpDateStr = String(detail?.tanggal || '').slice(0, 10);
376:     const todayStr = today();
377:     const defaultDate = dpDateStr && todayStr < dpDateStr ? dpDateStr : todayStr;
378:     const isCashMethod = detail?.payment_method_kode === 'CASH';
379:     setResolveForm({
380:       action: 'REFUND',
381:       metode_pembayaran: isCashMethod ? 'CASH' : 'TRANSFER',
382:       tanggal: defaultDate,
383:       keterangan: '',
384:       bank_account_kode: isCashMethod ? '' : (detail?.bank_account_kode || ''),
385:     });
386:     setResolveOpen(true);
387:   };
388: 
389:   const handleResolve = async () => {
390:     if (!detail) return;
391:     const dpDateStr = String(detail?.tanggal || '').slice(0, 10);
392:     if (!resolveForm.tanggal) {
393:       toast('Tanggal resolusi wajib diisi', 'error');
394:       return;
395:     }
396:     if (dpDateStr && resolveForm.tanggal < dpDateStr) {
397:       toast(`Tanggal resolusi (${formatDate(resolveForm.tanggal)}) tidak boleh lebih awal dari tanggal terima DP (${formatDate(dpDateStr)}).`, 'error');
398:       return;
399:     }
400:     if (resolveForm.action === 'REFUND' && resolveForm.metode_pembayaran === 'TRANSFER' && !resolveForm.bank_account_kode) {
401:       toast('Untuk pengembalian via transfer, rekening bank pengirim wajib dipilih', 'error');
402:       return;
403:     }
404:     if (!window.confirm(`Yakin ${resolveForm.action === 'REFUND' ? 'MENGEMBALIKAN' : 'MENGHANGUSKAN'} sisa uang muka ${detail.kode}? Tindakan ini memposting jurnal permanen.`)) return;
405:     setResolveSaving(true);
406:     try {
407:       const body = {
408:         action: resolveForm.action,
409:         keterangan: resolveForm.keterangan || '',
410:         tanggal: resolveForm.tanggal,
411:       };
412:       if (resolveForm.action === 'REFUND') {
413:         body.metode_pembayaran = resolveForm.metode_pembayaran || 'TRANSFER';
414:         body.bank_account_kode = body.metode_pembayaran === 'CASH' ? null : (resolveForm.bank_account_kode || null);
415:       }
416:       await resolveDownPayment(detail.kode, body);
417:       toast('Resolusi berhasil diposting', 'success');
418:       setResolveOpen(false);
419:       setDetail(null);
420:       load();
421:     } catch (e) {
422:       toast(e?.message || 'Gagal resolusi', 'error');
423:     } finally {
424:       setResolveSaving(false);
425:     }
426:   };
```
```jsx
462:     {
463:       key: '_actions', label: '', width: '280px',
464:       render: (_, row) => {
465:         const isDraft = row.dp_status === 'WAITING_PAYMENT' || row.status === 'DRAFT';
466:         return (
467:           <div className="flex gap-1 flex-wrap">
468:             {isDraft ? (
469:               <>
470:                 <Button size="sm" variant="primary" onClick={() => openPost(row)}>
471:                   💰 Terima Dana
472:                 </Button>
473:                 <Button size="sm" variant="ghost" onClick={() => handleReceipt('preview', row.kode)} loading={receiptLoading === 'preview' + row.kode}>
474:                   Surat Tagihan
475:                 </Button>
476:                 <Button size="sm" variant="ghost" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode} className="text-[var(--color-red)]">
477:                   Hapus
478:                 </Button>
479:               </>
480:             ) : (
481:               <>
482:                 <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Detail</Button>
483:                 {(row.dp_status === 'OPEN' || row.dp_status === 'NEEDS_RESOLUTION') && (
484:                   <Button size="sm" variant="ghost" onClick={() => handleReceipt('preview', row.kode)} loading={receiptLoading === 'preview' + row.kode}>
485:                     Kwitansi
486:                   </Button>
487:                 )}
488:                 {row.dp_status !== 'RESOLVED' && row.status !== TX.VOID && (
489:                   <Button size="sm" variant="ghost" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}
490:                     className="text-[var(--color-red)]">Void</Button>
491:                 )}
492:               </>
493:             )}
494:           </div>
495:         );
496:       },
497:     },
```
```jsx
766:             <div className="flex flex-wrap gap-2">
767:               {detail.dp_status === 'OPEN' && Number(detail.sisa_dp) > 0 && (
768:                 <Button size="sm" onClick={openAlloc}>Alokasikan ke Faktur / Kwitansi</Button>
769:               )}
770:               <Button size="sm" variant="ghost" onClick={() => handleReceipt('preview', detail.kode)} loading={receiptLoading === 'preview' + detail.kode}>
771:                 Preview Kwitansi
772:               </Button>
773:               <Button size="sm" variant="ghost" onClick={() => handleReceipt('print', detail.kode)} loading={receiptLoading === 'print' + detail.kode}>
774:                 Cetak Resmi
775:               </Button>
776:               {detail.dp_status === 'NEEDS_RESOLUTION' && (
777:                 <Button size="sm" className="text-[var(--color-amber)]" onClick={openResolve}>
778:                   Resolusi (Refund / Forfeit)
779:                 </Button>
780:               )}
781:               {detail.dp_status !== 'RESOLVED' && detail.status !== TX.VOID && (
782:                 <Button size="sm" variant="ghost" className="text-[var(--color-red)]" onClick={() => handleVoid(detail.kode)} loading={voidLoading === detail.kode}>
783:                   Void
784:                 </Button>
785:               )}
786:             </div>
787:           </div>
788:         )}
789:       </Modal>
```

---

## 6. Rujukan Pola Modal Void Eksisting & Komponen `Modal`

### 6.1 `frontend-v2\src\pages\DirectSalesPage.jsx` (baris 73–75, 485–502, 1339–1372) & `direct_sales.js` (baris 19–22)
```jsx
73:   const [voidModalOpen, setVoidModalOpen] = useState(false);
74:   const [voidTargetKode, setVoidTargetKode] = useState('');
75:   const [voidReason, setVoidReason] = useState('');
```
```jsx
485:   // Void Handler
486:   const handleOpenVoid = (kode) => {
487:     setVoidTargetKode(kode);
488:     setVoidReason('');
489:     setVoidModalOpen(true);
490:   };
491: 
492:   const handleConfirmVoid = async () => {
493:     if (!voidTargetKode) return;
494:     try {
495:       await voidDirectSale(voidTargetKode, voidReason);
496:       toast(`Transaksi ${voidTargetKode} berhasil dibatalkan (VOID).`, 'success');
497:       setVoidModalOpen(false);
498:       loadHistory();
499:     } catch (err) {
500:       toast(err?.message || 'Gagal membatalkan transaksi.', 'error');
501:     }
502:   };
```
```jsx
1339:       {/* Modal Konfirmasi Void */}
1340:       <Modal
1341:         isOpen={voidModalOpen}
1342:         onClose={() => setVoidModalOpen(false)}
1343:         title={`Batalkan Transaksi (VOID): ${voidTargetKode}`}
1344:       >
1345:         <div className="space-y-4 text-xs">
1346:           <p className="text-[var(--color-text-muted)]">
1347:             {invEnabled
1348:               ? 'Tindakan ini akan membatalkan faktur penjualan kas, membatalkan jurnal transaksi di GL, dan mengembalikan kuantitas stok fisik ke gudang persediaan.'
1349:               : 'Tindakan ini akan membatalkan faktur penjualan kas dan membatalkan jurnal transaksi di GL.'}
1350:           </p>
1351:           <div>
1352:             <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
1353:               Alasan Pembatalan:
1354:             </label>
1355:             <textarea
1356:               rows={3}
1357:               value={voidReason}
1358:               onChange={(e) => setVoidReason(e.target.value)}
1359:               placeholder="Contoh: Salah input pesanan / pelanggan batal..."
1360:               className={inputClass}
1361:             />
1362:           </div>
1363:           <div className="flex justify-end gap-2 pt-2">
1364:             <Button variant="secondary" onClick={() => setVoidModalOpen(false)}>
1365:               Batal
1366:             </Button>
1367:             <Button variant="danger" onClick={handleConfirmVoid}>
1368:               Konfirmasi Void
1369:             </Button>
1370:           </div>
1371:         </div>
1372:       </Modal>
```
```javascript
19: export const voidDirectSale = (kode, reason = '') => {
20:   const q = reason ? `?reason=${encodeURIComponent(reason)}` : '';
21:   return POST(`/sales/direct-cash/${encodeURIComponent(kode)}/void${q}`);
22: };
```

### 6.2 `frontend-v2\src\pages\ContractorBillingPage.jsx` (baris 169–174, 981–1010, 2801–2861) & `contractor_billing.js` (baris 19–20)
```jsx
169:   // Void Modal State
170:   const [voidModalOpen, setVoidModalOpen] = useState(false);
171:   const [voidTargetKode, setVoidTargetKode] = useState('');
172:   const [voidReason, setVoidReason] = useState('');
173:   const [voidingLoading, setVoidingLoading] = useState(false);
```
```jsx
981:   // ── 7. Void Billing Handlers ────────────────────────────────────────────────
982:   const handleOpenVoidModal = (kode) => {
983:     setVoidTargetKode(kode);
984:     setVoidReason('');
985:     setVoidModalOpen(true);
986:   };
987: 
988:   const handleCloseVoidModal = () => {
989:     setVoidModalOpen(false);
990:     setVoidTargetKode('');
991:     setVoidReason('');
992:   };
993: 
994:   const handleConfirmVoid = async () => {
995:     if (!voidReason.trim()) {
996:       toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
997:       return;
998:     }
999:     setVoidingLoading(true);
1000:     try {
1001:       const res = await voidContractorBilling(voidTargetKode, { alasan: voidReason.trim() });
1002:       toast(res?.message || `Kwitansi termin ${voidTargetKode} berhasil dibatalkan (VOID).`, 'success');
1003:       handleCloseVoidModal();
1004:       await refreshAfterMutation();
1005:     } catch (err) {
1006:       toast(err?.message || 'Gagal membatalkan kwitansi termin.', 'error');
1007:     } finally {
1008:       setVoidingLoading(false);
1009:     }
1010:   };
```
```jsx
2801:       {/* VOID CONFIRMATION MODAL */}
2802:       <Modal
2803:         isOpen={voidModalOpen}
2804:         onClose={handleCloseVoidModal}
2805:         title={voidTarget?.tipe === 'RETENSI'
2806:           ? `Batalkan Klaim Retensi Resmi: ${voidTargetKode}`
2807:           : `Batalkan Kwitansi Termin Resmi: ${voidTargetKode}`}
2808:         size="md"
2809:       >
2810:         <div className="space-y-4">
2811:           <div className="p-3 bg-[var(--color-red-light)] border border-[var(--color-red)]/30 rounded-lg text-xs text-[var(--color-red-dark)] space-y-1.5">
2812:             <p className="font-bold flex items-center gap-1.5 text-sm">
2813:               <span>⚠️</span> Peringatan Konsekuensi Akuntansi (PSAK 72):
2814:             </p>
2815:             <ul className="list-disc pl-4 space-y-1">
2816:               {voidTarget?.tipe === 'RETENSI' ? (
2817:                 <>
2818:                   <li>Sistem akan membukukan <strong>Jurnal Pembalik (Reversal Entry)</strong> ke Buku Besar untuk menganulir piutang tagihan klaim retensi ini.</li>
2819:                   <li>Saldo <strong>retensi pada kwitansi termin induk</strong> ({voidTarget?.source_invoice_kode || 'termin sumber'}) akan dipulihkan agar dapat dicairkan kembali.</li>
2820:                   <li>Status dokumen klaim retensi akan terkunci permanen sebagai <strong>VOID</strong> dengan watermark pembatalan.</li>
2821:                 </>
2822:               ) : (
2823:                 <>
2824:                   <li>Sistem akan membukukan <strong>Jurnal Pembalik Multilateral (Reversal Entry)</strong> ke Buku Besar untuk menganulir pendapatan dan piutang termin ini.</li>
2825:                   <li>Saldo <strong>Uang Muka (DP) Klien</strong> yang terpotong pada kwitansi ini akan dipulihkan secara utuh ke subledger.</li>
2826:                   <li>Status kwitansi akan terkunci permanen sebagai <strong>VOID</strong> dengan watermark pembatalan.</li>
2827:                 </>
2828:               )}
2829:             </ul>
2830:           </div>
2831: 
2832:           <div>
2833:             <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
2834:               Alasan Pembatalan / Void <span className="text-[var(--color-red)]">*</span>
2835:             </label>
2836:             <textarea
2837:               rows={3}
2838:               value={voidReason}
2839:               onChange={(e) => setVoidReason(e.target.value)}
2840:               placeholder="Contoh: Revisi BAP Opname Fisik oleh Tim Pengawas / Pembatalan Kesepakatan Termin..."
2841:               className={inputClass}
2842:             />
2843:           </div>
2844: 
2845:           <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
2846:             <Button variant="ghost" size="sm" onClick={handleCloseVoidModal} disabled={voidingLoading}>
2847:               Batal
2848:             </Button>
2849:             <Button
2850:               variant="danger"
2851:               size="sm"
2852:               onClick={handleConfirmVoid}
2853:               loading={voidingLoading}
2854:               disabled={!voidReason.trim()}
2855:               className="bg-[var(--color-red)] text-white hover:opacity-90"
2856:             >
2857:               🚫 Konfirmasi VOID Kwitansi
2858:             </Button>
2859:           </div>
2860:         </div>
2861:       </Modal>
```
```javascript
19: export const voidContractorBilling = (kode, body) =>
20:   POST(`/sales/contractor-billings/${encodeURIComponent(kode)}/void`, body);
```

### 6.3 `frontend-v2\src\components\ui\Modal.jsx` (baris 1–30, 55–100)
```jsx
1: import { useCallback, useEffect, useState, createContext } from 'react';
2: import { createPortal } from 'react-dom';
3: 
4: export const ModalContext = createContext(null);
5: 
6: export default function Modal({ isOpen, onClose, title, children, size = 'md', footer, closeOnBackdrop = false, closeOnEscape = false, loading = false, fullHeight = false }) {
7:   const [loadingCount, setLoadingCount] = useState(0);
8:   const [isDirty, setIsDirty] = useState(false);
9:   
10:   // Clean up loading count when modal closes to prevent stale state
11:   useEffect(() => {
12:     if (!isOpen) {
13:       const timer = window.setTimeout(() => {
14:         setLoadingCount(0);
15:         setIsDirty(false);
16:       }, 0);
17:       return () => window.clearTimeout(timer);
18:     }
19:   }, [isOpen]);
20: 
21:   const isExecuting = loading || loadingCount > 0;
22: 
23:   const handleClose = useCallback(() => {
24:     if (isDirty) {
25:       if (!window.confirm("Terdapat isian atau perubahan yang belum disimpan. Yakin ingin menutup jendela ini?")) return;
26:     }
27:     onClose();
28:   }, [isDirty, onClose]);
```
```jsx
71:         <div className={`bg-[var(--color-card)] rounded-xl shadow-[var(--shadow-lg)] w-full flex flex-col ${fullHeight ? 'h-[calc(100vh-4rem)]' : 'max-h-[90vh]'} ${sizeClass[size]}`}>
72:           <div className="flex items-center justify-between px-6 py-5 border-b border-[var(--color-border)]">
73:             <h3 className="text-xl font-bold text-[var(--color-text)] tracking-tight">{title}</h3>
74:             <button 
75:               onClick={handleClose}
76:               disabled={isExecuting}
77:               className={`p-1.5 rounded-md transition-colors ${isExecuting ? 'opacity-50 cursor-not-allowed text-[var(--color-muted)]' : 'text-[var(--color-muted)] hover:bg-[var(--color-bg-hover)] hover:text-[var(--color-text)]'}`}
78:             >
79:               <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12"/></svg>
80:             </button>
81:           </div>
82:           <div className="flex flex-col flex-1 min-w-0 overflow-hidden relative group">
83:             {isExecuting && <div className="absolute inset-0 z-50 cursor-wait bg-white/20 backdrop-blur-[1px]" />}
84:             <div className={`${fullHeight ? 'flex flex-col flex-1 overflow-hidden' : 'overflow-y-auto flex-1 custom-scrollbar'}`}>
85:               <fieldset disabled={isExecuting} className={`min-w-0 p-0 m-0 border-none px-6 py-5 ${fullHeight ? 'flex flex-col flex-1 min-h-0' : 'h-full'}`} onChange={() => setIsDirty(true)}>
86:                 {children}
87:               </fieldset>
88:             </div>
89:             {footer && (
90:               <div className="relative z-10 px-6 py-4 border-t border-[var(--color-border)] flex items-center justify-end gap-3 bg-[var(--color-bg)] rounded-b-xl">
91:                 {footer}
92:               </div>
93:             )}
94:           </div>
95:         </div>
```
*(Catatan penting: `Modal.jsx` baris 24–26 memiliki guard `isDirty` yang memicu `window.confirm("Terdapat isian atau perubahan yang belum disimpan...")` bila `<fieldset onChange>` terpicu dan modal ditutup lewat tombol X / Escape sebelum `isOpen` menjadi `false`. Tombol "Batal" di dalam `children` yang memanggil `onClose` langsung mem-bypass `handleClose` internal `Modal`, sedangkan tombol X di header memanggil `handleClose`.)*
