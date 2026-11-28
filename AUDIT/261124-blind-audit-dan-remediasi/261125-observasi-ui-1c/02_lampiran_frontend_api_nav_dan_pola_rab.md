# LAMPIRAN 02 — HASIL SEARCH FRONTEND, STATUS FROZEN/READONLY, API CLIENT, POLA KASKECIL, & NAVIGASI

---

## 1. Output Mentah `Select-String` di `frontend-v2\src\`

Perintah:
```powershell
Select-String -Path "frontend-v2\src\**\*" -Include *.js,*.jsx,*.json -Pattern "rab_komponen|rab-realization|getVariance|realization" -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```

Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:44:   tanggal_nota: defaultDate || today(), no_nota: '--', keterangan: '', nominal: '', coa_kode: '', cost_center: '', rab_komponen_kode: '', rab_ref_meta: '', item_kode: '', is_ops: false,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:454:           return { ...line, cost_center: value, rab_komponen_kode: '', rab_ref_meta: '' };
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:572:         rab_komponen_kode: l.rab_komponen_kode || '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:624:             rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:625:             rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:671:           rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:672:           rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:2585:                                 value={line.rab_komponen_kode || ''}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:2586:                                 onChange={(e) => setSettlementLine(index, 'rab_komponen_kode', e.target.value)}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:555:   // PO Realization & Consumption Metrics
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:785:             {/* PO REALIZATION & CONSUMPTION PROGRESS TRACKER */}
```

---

## 2. Status `00_SYSTEMATRIBUT\frozen_list.txt` & Atribut `IsReadOnly`

### 2.1 Isi `00_SYSTEMATRIBUT\frozen_list.txt` (baris terkait ruang lingkup)
- Baris 40: `routes\purchase_api.py`
- Baris 52: `frontend-v2\src\pages\KasKecilPage.jsx`
- Baris 58: `rab\repositories.py`
- Baris 59: `rab\routes.py`
- Baris 64: `frontend-v2\src\api\purchase.js`
- Baris 73: `frontend-v2\src\pages\PurchaseInvoicesPage.jsx`
- Baris 85: `routes\purchase_order_api.py`
- Baris 87: `core\po_match_service.py`

Tidak terdaftar di `frozen_list.txt`:
- `frontend-v2\src\pages\PurchaseOrdersPage.jsx`
- `frontend-v2\src\api\purchase_order.js`
- `frontend-v2\src\api\rab.js`
- `frontend-v2\src\App.jsx`
- `frontend-v2\src\layouts\Sidebar.jsx`
- `frontend-v2\src\data\sidebar.json`
- `frontend-v2\src\data\menuModules.js`
- `routes\purchase_order_models.py`
- `routes\__init__.py`

### 2.2 Output Mentah `Get-Item` (`IsReadOnly`)
```text
frontend-v2\src\pages\PurchaseOrdersPage.jsx | IsReadOnly=False
frontend-v2\src\pages\PurchaseInvoicesPage.jsx | IsReadOnly=False
frontend-v2\src\api\purchase_order.js | IsReadOnly=False
frontend-v2\src\api\purchase.js | IsReadOnly=False
frontend-v2\src\api\rab.js | IsReadOnly=False
frontend-v2\src\App.jsx | IsReadOnly=False
frontend-v2\src\layouts\Sidebar.jsx | IsReadOnly=False
frontend-v2\src\data\sidebar.json | IsReadOnly=False
frontend-v2\src\data\menuModules.js | IsReadOnly=False
core\po_match_service.py | IsReadOnly=False
routes\purchase_order_api.py | IsReadOnly=False
routes\purchase_order_models.py | IsReadOnly=False
routes\purchase_api.py | IsReadOnly=False
routes\__init__.py | IsReadOnly=False
rab\routes.py | IsReadOnly=False
rab\repositories.py | IsReadOnly=False
frontend-v2\src\pages\KasKecilPage.jsx | IsReadOnly=False
frontend-v2\src\pages\RabPage.jsx | IsReadOnly=False
```

---

## 3. API Client Frontend (Verbatim Utuh)

### 3.1 `frontend-v2/src/api/purchase_order.js` (baris 1–35)
```javascript
1: import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';
2: import { TX } from './enums';
3: 
4: const mapPurchaseOrder = (raw) => ({
5:   ...raw,
6:   status: raw.status || TX.DRAFT
7: });
8: 
9: export const getPurchaseOrders = (params = {}) => {
10:   const q = new URLSearchParams(params).toString();
11:   return GET(`/purchase/orders${q ? '?' + q : ''}`).then(res => {
12:     if (Array.isArray(res)) return res.map(mapPurchaseOrder);
13:     if (res && res.data) return { ...res, data: res.data.map(mapPurchaseOrder) };
14:     return res;
15:   });
16: };
17: 
18: export const getPurchaseOrder = (kode) => GET(`/purchase/orders/${encodeURIComponent(kode)}`).then(res => res ? mapPurchaseOrder(res.data || res) : res);
19: export const createPurchaseOrder = (body) => POST('/purchase/orders', body);
20: export const updatePurchaseOrder = (kode, body) => PUT(`/purchase/orders/${encodeURIComponent(kode)}`, body);
21: export const deletePurchaseOrder = (kode) => DEL(`/purchase/orders/${encodeURIComponent(kode)}`);
22: export const postPurchaseOrder = (kode) => POST(`/purchase/orders/${encodeURIComponent(kode)}/post`);
23: export const voidPurchaseOrder = (kode) => POST(`/purchase/orders/${encodeURIComponent(kode)}/void`);
24: 
25: export const previewPurchaseOrderVoucher = (kode) => downloadFile(
26:   `/purchase/orders/${encodeURIComponent(kode)}/po-preview`,
27:   `${kode}-preview.pdf`
28: );
29: 
30: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
31: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
32: export const printPurchaseOrderVoucher = (kode) => postDownloadFile(
33:   `/purchase/orders/${encodeURIComponent(kode)}/po-print`,
34:   `${kode}.pdf`
35: );
```

### 3.2 `frontend-v2/src/api/rab.js` (baris 1–26)
```javascript
1: import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';
2: 
3: // ── Proyek RAB & Versi ─────────────────────────────────────────────
4: export const getRabProjects   = ()          => GET('/rab/projects');
5: export const createRabProject = (body)      => POST('/rab/projects', body);
6: export const updateRabProject = (id, body)  => PUT(`/rab/projects/${id}`, body);
7: export const deleteRabProject = (id)        => DEL(`/rab/projects/${id}`);
8: export const getRabVersions   = (proj_kode) => GET(`/rab/projects/${proj_kode}/versions`);
9: export const getRabVersionFull = (versionKode) => GET(`/rab/versions/${encodeURIComponent(versionKode)}/full`);
10: export const createRabVersion = (proj_kode, body) => POST(`/rab/projects/${proj_kode}/versions`, body);
11: export const approveRabVersion = (versionKode, body = {}) => POST(`/rab/versions/${encodeURIComponent(versionKode)}/approve`, body);
12: 
13: // Cetak RAB per Versi
14: // Parameter `versionKode` adalah kolom `kode` (TEXT) dari tabel `rab_version`.
15: // Contoh nilai: "RAB-2607-001". Ini BUKAN nomor versi integer.
16: export const previewRabPdf = (versionKode) => downloadFile(
17:   `/rab/versions/${encodeURIComponent(versionKode)}/pdf-preview`,
18:   `RAB_${versionKode}_PREVIEW.pdf`
19: );
20: 
21: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
22: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
23: export const printRabPdf = (versionKode) => postDownloadFile(
24:   `/rab/versions/${encodeURIComponent(versionKode)}/pdf-print`,
25:   `RAB_${versionKode}.pdf`
26: );
```

### 3.3 `frontend-v2/src/api/purchase.js` (baris 1–82, bagian Invoice, Instant-Cash, & Register)
```javascript
1: // [FULL FROZEN FILE]
2: import { GET, POST, PATCH, DEL, downloadFile, postDownloadFile } from './client';
3: import { TX } from './enums';
4: 
5: // DTO Mapper: Mengikat field raw JSON ke kontrak Frontend yang stabil
6: const mapPurchaseInvoice = (raw) => ({
7:   ...raw,
8:   sisa_hutang: raw.sisa_hutang ?? 0, // KONTRAK PAKSA
9:   status: raw.status || TX.OUTSTANDING // KONTRAK PAKSA
10: });
11: 
12: // ── Purchase Invoices (AP) ─────────────────────────────────────────
13: export const getPurchaseInvoices  = (params = {}) => {
14:   const q = new URLSearchParams(params).toString();
15:   return GET(`/purchase/invoices${q ? '?' + q : ''}`).then(res => {
16:     if (Array.isArray(res)) return res.map(mapPurchaseInvoice);
17:     if (res && res.data) return { ...res, data: res.data.map(mapPurchaseInvoice) };
18:     return res;
19:   });
20: };
21: export const getPurchaseInvoice   = (kode)  => GET(`/purchase/invoices/${kode}`).then(res => res ? mapPurchaseInvoice(res.data || res) : res);
22: export const createPurchaseInvoice = (body) => POST('/purchase/invoices', body);
23: export const createInstantCashPurchase = (body) => POST('/purchase/instant-cash', body);
24: export const updatePurchaseInvoiceNotaFisik = (kode, body) =>
25:   PATCH(`/purchase/invoices/${encodeURIComponent(kode)}/nota-fisik`, body).then(res => res ? mapPurchaseInvoice(res.data || res) : res);
26: export const voidPurchaseInvoice  = (kode)  => DEL(`/purchase/invoices/${kode}`);
27: export const previewPurchaseInvoiceVoucher = (kode) => downloadFile(
28:   `/purchase/invoices/${encodeURIComponent(kode)}/ap-voucher-preview?output_format=PDF`,
29:   `${kode}-preview.pdf`,
30: );
31: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
32: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
33: export const printPurchaseInvoiceVoucher = (kode) => postDownloadFile(
34:   `/purchase/invoices/${encodeURIComponent(kode)}/ap-voucher-print?output_format=PDF`,
35:   `${kode}.pdf`,
36: );
37: export const getPurchaseSlipKlipData = (params = {}) => {
38:   const q = new URLSearchParams(params).toString();
39:   return GET(`/purchase/reports/slip-klip/data?${q}`);
40: };
41: export const printPurchaseSlipKlip = (params = {}) => {
42:   const q = new URLSearchParams(params).toString();
43:   return postDownloadFile(`/purchase/reports/slip-klip/print?output_format=PDF&${q}`, 'slip-klip-rekap.pdf');
44: };
45: export const getPurchaseRegister = (params) => {
46:   const q = new URLSearchParams(params).toString();
47:   return GET(`/purchase/reports/invoice-register?${q}`);
48: };
49: export const downloadPurchaseRegisterPdf = (params) => {
50:   const q = new URLSearchParams(params).toString();
51:   return downloadFile(`/purchase/reports/invoice-register/pdf?${q}`, 'register-faktur-pembelian.pdf');
52: };
53: export const downloadPurchaseRegisterExcel = (params) => {
54:   const q = new URLSearchParams(params).toString();
55:   return downloadFile(`/purchase/reports/invoice-register/excel?${q}`, 'register-faktur-pembelian.xlsx');
56: };
57: 
58: // ── Purchase Payments ──────────────────────────────────────────────
59: export const getPurchasePayments  = (params = {}) => {
60:   const q = new URLSearchParams(params).toString();
61:   return GET(`/purchase/payments-out${q ? '?' + q : ''}`);
62: };
63: export const createPurchasePayment = (body) => POST('/purchase/payments-out', body);
64: export const voidPurchasePayment   = (kode) => DEL(`/purchase/payments-out/${kode}`);
65: export const previewPurchasePaymentDisbursement = (kode) => downloadFile(
66:   `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-preview?output_format=PDF`,
67:   `${kode}-preview.pdf`,
68: );
69: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
70: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
71: export const printPurchasePaymentDisbursement = (kode) => postDownloadFile(
72:   `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-print?output_format=PDF`,
73:   `${kode}.pdf`,
74: );
75: export const getVendorDpBalance = (vendorKode) => {
76:   const q = new URLSearchParams({ vendor_kode: vendorKode }).toString();
77:   return GET(`/purchase/vendor-dp-balance?${q}`);
78: };
79: 
80: // ── Purchase Summary KPI ───────────────────────────────────────────
81: export const getPurchaseSummary   = () => GET('/purchase/summary');
```

---

## 4. Pola Eksisting `rab_komponen_kode` di `frontend-v2/src/pages/KasKecilPage.jsx`

```jsx
20: import { getRabProjects, getRabVersions, getRabVersionFull } from '../api/rab';
```
```jsx
44:   tanggal_nota: defaultDate || today(), no_nota: '--', keterangan: '', nominal: '', coa_kode: '', cost_center: '', rab_komponen_kode: '', rab_ref_meta: '', item_kode: '', is_ops: false,
```
```jsx
88:   const [rabProjects, setRabProjects] = useState([]);
89:   const [rabComponentsByCc, setRabComponentsByCc] = useState({});
90:   const [activeBanks, setActiveBanks] = useState([]);
91:   const [bankStatements, setBankStatements] = useState([]);
92: 
93:   const ensureRabComponentsForCc = useCallback(async (ccKode) => {
94:     if (!ccKode || rabComponentsByCc[ccKode] !== undefined) return;
95:     const matchedProjects = rabProjects.filter(p => p.cost_center === ccKode);
96:     if (matchedProjects.length === 0) {
97:       setRabComponentsByCc(prev => ({ ...prev, [ccKode]: [] }));
98:       return;
99:     }
100:     try {
101:       const allComponents = [];
102:       for (const proj of matchedProjects) {
103:         const verRes = await getRabVersions(proj.kode);
104:         const versions = Array.isArray(verRes) ? verRes : (verRes?.data || []);
105:         const approved = versions.filter(v => v.status === 'APPROVED');
106:         for (const ver of approved) {
107:           const fullRes = await getRabVersionFull(ver.kode);
108:           const fullData = fullRes?.data || fullRes || {};
109:           for (const fase of (fullData.fases || [])) {
110:             for (const kel of (fase.kelompoks || [])) {
111:               for (const item of (kel.items || [])) {
112:                 for (const komp of (item.komponens || [])) {
113:                   allComponents.push({
114:                     kode: komp.kode,
115:                     uraian: komp.uraian,
116:                     tipe: komp.tipe,
117:                     item_uraian: item.uraian || '',
118:                   });
119:                 }
120:               }
121:             }
122:           }
123:         }
124:       }
125:       setRabComponentsByCc(prev => ({ ...prev, [ccKode]: allComponents }));
126:     } catch {
127:       setRabComponentsByCc(prev => ({ ...prev, [ccKode]: [] }));
128:     }
129:   }, [rabProjects, rabComponentsByCc]);
```
```jsx
200:     getRabProjects().then(r => setRabProjects(r.data || r || [])).catch(console.error);
```
```jsx
448:   const setSettlementLine = (index, field, value) => {
449:     setSettlementForm((current) => ({
450:       ...current,
451:       lines: current.lines.map((line, lineIndex) => {
452:         if (lineIndex !== index) return line;
453:         if (field === 'cost_center') {
454:           return { ...line, cost_center: value, rab_komponen_kode: '', rab_ref_meta: '' };
455:         }
456:         return { ...line, [field]: value };
457:       }),
458:     }));
459:     if (field === 'cost_center' && value) {
460:       ensureRabComponentsForCc(value);
461:     }
462:   };
```
```jsx
570:         coa_kode: l.coa_kode || '',
571:         cost_center: l.cost_center || '',
572:         rab_komponen_kode: l.rab_komponen_kode || '',
573:         rab_ref_meta: l.rab_ref_meta || '',
574:         item_kode: '',
575:         is_ops: Boolean(l.keterangan?.toLowerCase().includes('[ops]') || !l.no_nota),
576:       })),
577:     });
578:     (draft.lines || []).forEach(l => {
579:       if (l.cost_center) ensureRabComponentsForCc(l.cost_center);
580:     });
```
```jsx
624:             rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
625:             rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
```
```jsx
671:           rab_komponen_kode: line.cost_center ? (line.rab_komponen_kode || null) : null,
672:           rab_ref_meta: line.cost_center && line.rab_komponen_kode ? (line.rab_ref_meta || '') : '',
```
```jsx
2582:                             {line.cost_center && (rabComponentsByCc[line.cost_center] || []).length > 0 && (
2583:                               <select
2584:                                 className={tableInputClass}
2585:                                 value={line.rab_komponen_kode || ''}
2586:                                 onChange={(e) => setSettlementLine(index, 'rab_komponen_kode', e.target.value)}
2587:                                 title="Komponen RAB APPROVED (opsional)"
2588:                               >
2589:                                 <option value="">-- Komponen RAB (Opsional) --</option>
2590:                                 {(rabComponentsByCc[line.cost_center] || []).map(rk => (
2591:                                   <option key={rk.kode} value={rk.kode}>
2592:                                     {rk.kode} — {rk.uraian} ({rk.tipe})
2593:                                   </option>
2594:                                 ))}
2595:                               </select>
2596:                             )}
```

---

## 5. Navigasi & Struktur Menu RAB & Laporan Proyek/Pembelian

### 5.1 `frontend-v2/src/data/sidebar.json` (grup `pembelian` baris 158–253 & grup `rab` baris 476–525)
```json
158:     {
159:       "id": "pembelian",
160:       "label": "Pembelian & Hutang",
161:       "order": 30,
162:       "icon": "🛍",
163:       "toggleable": true,
164:       "default_open": false,
165:       "items": [
166:         {
167:           "type": "item",
168:           "idx_key": "OPS-07",
169:           "label": "Master Vendor",
170:           "icon": "🏭",
171:           "nav_id": "nav-master-vendor",
172:           "action": {
173:             "type": "go",
174:             "args": [
175:               "master",
176:               "vendors"
177:             ]
178:           }
179:         },
180:         {
181:           "type": "item",
182:           "idx_key": "PUR-05",
183:           "label": "Purchase Orders",
184:           "icon": "📝",
185:           "icon_color": "var(--blue)",
186:           "nav_id": "nav-purchase-orders",
187:           "action": {
188:             "type": "go",
189:             "args": [
190:               "purchase",
191:               "orders"
192:             ]
193:           }
194:         },
195:         {
196:           "type": "item",
197:           "idx_key": "PUR-02",
198:           "label": "Faktur Pembelian",
199:           "icon": "📄",
200:           "icon_color": "var(--amber)",
201:           "nav_id": "nav-purchase-invoices",
202:           "action": {
203:             "type": "go",
204:             "args": [
205:               "purchase",
206:               "invoices"
207:             ]
208:           }
209:         },
210:         {
211:           "type": "item",
212:           "idx_key": "PUR-04",
213:           "label": "Pelunasan Hutang Usaha",
214:           "icon": "💸",
215:           "icon_color": "var(--red)",
216:           "nav_id": "nav-purchase-payments",
217:           "action": {
218:             "type": "go",
219:             "args": [
220:               "purchase",
221:               "payments"
222:             ]
223:           }
224:         },
225:         {
226:           "type": "item",
227:           "idx_key": "REP-06",
228:           "label": "Kartu Hutang",
229:           "icon": "◶",
230:           "nav_id": "nav-rep-ap",
231:           "action": {
232:             "type": "go",
233:             "args": [
234:               "rep",
235:               "ap"
236:             ]
237:           }
238:         },
239:         {
240:           "type": "item",
241:           "idx_key": "REP-12",
242:           "label": "Mutasi Stok & Pengadaan Barang",
243:           "icon": "📦",
244:           "nav_id": "nav-rep-material-procurement",
245:           "action": {
246:             "type": "go",
247:             "args": [
248:               "rep",
249:               "material-procurement"
250:             ]
251:           }
252:         }
253:       ]
254:     },
```
```json
476:     {
477:       "id": "rab",
478:       "label": "Konstruksi & RAB",
479:       "order": 60,
480:       "icon": "🛠",
481:       "toggleable": true,
482:       "default_open": false,
483:       "items": [
484:         {
485:           "type": "item",
486:           "idx_key": "RAB-01",
487:           "label": "Estimasi RAB",
488:           "icon": "🏗",
489:           "nav_id": "nav-rab",
490:           "action": {
491:             "type": "go",
492:             "args": [
493:               "rab"
494:             ]
495:           }
496:         },
497:         {
498:           "type": "item",
499:           "idx_key": "REP-11",
500:           "label": "Pemantauan Kas & Penyerapan Proyek",
501:           "icon": "📊",
502:           "nav_id": "nav-rep-project-cash-absorption",
503:           "action": {
504:             "type": "go",
505:             "args": [
506:               "rep",
507:               "project-cash-absorption"
508:             ]
509:           }
510:         },
511:         {
512:           "type": "item",
513:           "idx_key": "REP-13",
514:           "label": "Cockpit Laba Kas Proyek (Eksekutif)",
515:           "icon": "💼",
516:           "nav_id": "nav-rep-executive-cash-cockpit",
517:           "action": {
518:             "type": "go",
519:             "args": [
520:               "rep",
521:               "executive-cash-cockpit"
522:             ]
523:           }
524:         }
525:       ]
526:     },
```

### 5.2 `frontend-v2/src/layouts/Sidebar.jsx` (baris 81–143)
```jsx
81: function getItemArchetype(item) {
82:   if (!item || item.type !== 'item') return 'other';
83:   const key = item.idx_key || '';
84:   if (key === 'MAIN-01') return 'dashboard';
85: 
86:   const masterKeys = new Set([
87:     'BNK-01', 'OPS-01', 'OPS-07', 'OPS-04', 'OPS-05',
88:     'AST-01', 'AST-02', 'INV-01', 'INV-02', 'INV-05',
89:     'PAY-10', 'PAY-11', 'PAY-12'
90:   ]);
91:   if (masterKeys.has(key)) return 'master';
92: 
93:   if (
94:     key.startsWith('REP-') ||
95:     key === 'BNK-08' ||
96:     (key.startsWith('PAY-') && [5, 6, 7, 8, 9, 14, 15, 16, 17].includes(parseInt(key.replace('PAY-', ''), 10)))
97:   ) {
98:     return 'laporan';
99:   }
100: 
101:   const systemKeys = new Set([
102:     'FIN-08', 'TAX-01', 'FIN-09', 'SYS-03', 'SYS-04', 'FIN-07', 'SYS-02', 'FIN-05', 'SYS-01', 'SYS-05', 'FIN-06'
103:   ]);
104:   if (systemKeys.has(key) || item.nav_id === 'nav-admin') return 'sistem';
105: 
106:   return 'transaksi';
107: }
...
123: const TRANSAKSI_CLUSTERS = [
124:   { id: 't-kas', label: 'Kas & Perbankan', keys: ['BNK-04', 'BNK-05', 'BNK-06', 'BNK-02', 'BNK-03', 'BNK-07'] },
125:   { id: 't-pur', label: 'Pembelian & Hutang (AP)', keys: ['PUR-05', 'PUR-02', 'PUR-04'] },
126:   { id: 't-sal', label: 'Penjualan & Piutang (AR)', keys: ['OPS-02', 'SAL-DP', 'SAL-04', 'SAL-03', 'SAL-05'] },
127:   { id: 't-rab', label: 'Konstruksi & Proyek', keys: ['RAB-01'] },
128:   { id: 't-pay', label: 'SDM & Penggajian', keys: ['PAY-01', 'PAY-03', 'PAY-02', 'PAY-04', 'PAY-13'] },
129:   { id: 't-inv', label: 'Gudang & Inventori', keys: ['INV-03', 'INV-06', 'INV-04'] },
130:   { id: 't-gl', label: 'Buku Besar & Akuntansi', keys: ['FIN-02', 'FIN-04', 'FIN-03'] },
131: ];
132: 
133: /**
134:  * Sub-kluster untuk Laporan agar tidak menjadi daftar vertikal panjang tak berujung
135:  */
136: const LAPORAN_CLUSTERS = [
137:   { id: 'r-fin', label: 'Keuangan Pokok (PSAK)', keys: ['REP-01', 'REP-02', 'REP-03', 'REP-CF', 'REP-04'] },
138:   { id: 'r-sub', label: 'Buku Pembantu & Pajak', keys: ['REP-05', 'REP-06', 'REP-07'] },
139:   { id: 'r-prj', label: 'Kas, Proyek & Eksekutif', keys: ['REP-13', 'REP-11', 'REP-10', 'BNK-08'] },
140:   { id: 'r-inv', label: 'Persediaan & Logistik', keys: ['REP-12'] },
141:   { id: 'r-sdm', label: 'SDM & Beban Upah', keys: ['PAY-17', 'PAY-05', 'PAY-06', 'PAY-07', 'PAY-08', 'PAY-09', 'PAY-14', 'PAY-15', 'PAY-16'] },
142: ];
```

### 5.3 `frontend-v2/src/data/menuModules.js` (baris 25–42 & 67–81)
```javascript
25:   // Pembelian & Penjualan
26:   "PUR-05": "purchase", // Purchase Orders
27:   "PUR-02": "purchase", // Tagihan Pembelian
28:   "PUR-04": "purchase", // Pembayaran Hutang
...
40:   // Konstruksi & RAB
41:   "RAB-01": "rab", // Estimasi RAB
```
```javascript
67:   // Laporan
68:   "REP-01": "reports", // Trial Balance
69:   "REP-02": "reports", // Laba Rugi
70:   "REP-03": "reports", // Neraca
71:   "REP-CF": "reports", // Arus Kas
72:   "REP-04": "reports", // Buku Besar
73:   "REP-05": "reports", // Kartu Piutang
74:   "REP-06": "reports", // Kartu Hutang
75:   "BNK-08": "reports", // Laporan Kas Kecil
76:   "REP-07": ["reports", "admin", "payroll"], // Rekap Pajak
77:   "REP-10": "reports", // Posisi DP Pelanggan
78:   "REP-11": "reports", // Pemantauan Kas & Penyerapan Proyek
79:   "REP-12": "reports", // Pengadaan & Alokasi Barang
80:   "REP-13": "reports", // Cockpit Laba Kas Proyek (Eksekutif)
```

### 5.4 `frontend-v2/src/App.jsx` (rute RAB, Purchase, & Reports: baris 216–220 & 261–263)
```jsx
216:           <Route path="rab" element={<RequireModuleRoute moduleKey="rab"><RabPage /></RequireModuleRoute>} />
217:           <Route path="purchase/orders" element={<RequireModuleRoute moduleKey="purchase"><PurchaseOrdersPage /></RequireModuleRoute>} />
218:           <Route path="purchase/invoices" element={<RequireModuleRoute moduleKey="purchase"><PurchaseInvoicesPage /></RequireModuleRoute>} />
219:           <Route path="purchase/payments" element={<RequireModuleRoute moduleKey="purchase"><PurchasePaymentsPage /></RequireModuleRoute>} />
```
```jsx
261:           <Route path="rep/project-cash-absorption" element={<RequireModuleRoute moduleKey="reports"><ProjectCashAbsorptionPage /></RequireModuleRoute>} />
262:           <Route path="rep/executive-cash-cockpit" element={<RequireModuleRoute moduleKey="reports"><ExecutiveProjectCashPage /></RequireModuleRoute>} />
263:           <Route path="rep/material-procurement" element={<RequireModuleRoute moduleKey="reports"><MaterialProcurementReportPage /></RequireModuleRoute>} />
```

### 5.5 `frontend-v2/src/pages/RabPage.jsx` (header & tampilan utama: baris 453–466)
```jsx
453:   return (
454:     <div className="space-y-4">
455:       <div className="flex items-center justify-between">
456:         <div>
457:           <h2 className="text-2xl font-bold">Estimasi RAB</h2>
458:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Rencana Anggaran Biaya & Dokumen Estimasi — RAB-01</p>
459:         </div>
460:         <Button onClick={openAdd}>+ Dokumen RAB Baru</Button>
461:       </div>
462: 
463:       <Card padding="sm">
464:         <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada dokumen RAB." />
465:       </Card>
```
*(Catatan: `RabPage.jsx` berfokus pada daftar proyek estimasi RAB + `RabDetailDrawer` versi & hierarki RAB, tidak memiliki struktur tab laporan seperti `MaterialProcurementReportPage.jsx`.)*
