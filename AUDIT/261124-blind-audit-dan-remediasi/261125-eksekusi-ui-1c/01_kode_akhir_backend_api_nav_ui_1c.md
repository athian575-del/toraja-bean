# LAMPIRAN 01 — KODE AKHIR VERBATIM: BACKEND RBAC, API CLIENT, & NAVIGASI (UI-1C)

Semua kutipan di bawah ini diambil verbatim dari berkas produksi akhir dengan nomor baris eksak.

---

## 1. `routes/__init__.py` (baris 347–380)

```python
347:     # 4. Pembelian, Penjualan, RAB, Inventori, Aset Tetap, Admin/Import/Branches/COA/Mitra
348:     for pur_r in (purchase_router, purchase_order_router, purchase_report_router):
349:         _attach_get_guard(
350:             pur_r,
351:             Depends(require_module_view("purchase")),
352:             exclude_paths={"/api/purchase/tax-rates", "/api/purchase/reports/rab-realization"},
353:         )
354:     _attach_get_guard(
355:         purchase_order_router,
356:         Depends(require_any_module_view("purchase", "reports", "rab")),
357:         include_paths={"/api/purchase/reports/rab-realization"},
358:     )
359:     for sal_r in (
360:         sales_router,
361:         customer_dp_router,
362:         customer_dp_print_router,
363:         contractor_billing_router,
364:         direct_sales_router,
365:     ):
366:         _attach_get_guard(
367:             sal_r,
368:             Depends(require_module_view("sales")),
369:             exclude_paths={"/api/sales/tax-rates"},
370:         )
371: 
372:     _rab_shared_paths = {
373:         "/api/rab/projects",
374:         "/api/rab/projects/{project_kode}/versions",
375:         "/api/rab/versions/{version_kode}/full",
376:     }
377:     _attach_get_guard(rab_router, Depends(require_any_module_view("rab", "kasbon", "purchase", "reports")), include_paths=_rab_shared_paths)
378:     _attach_get_guard(rab_router, Depends(require_module_view("rab")), exclude_paths=_rab_shared_paths)
379: 
380:     _inv_public_lists = {"/inv/items", "/inv/categories", "/inv/locations"}
```

---

## 2. `frontend-v2/src/api/purchase_order.js` (baris 1–37, utuh)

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
36: 
37: export const getRabRealizationReport = (projectKode) => GET(`/purchase/reports/rab-realization?project_kode=${encodeURIComponent(projectKode)}`);
```

---

## 3. `frontend-v2/src/api/rab.js` (baris 1–76, utuh)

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
27: 
28: export async function getApprovedRabComponentsByCostCenter(ccKode, rabProjectsList = null) {
29:   if (!ccKode) return [];
30:   try {
31:     let list;
32:     if (Array.isArray(rabProjectsList)) {
33:       list = rabProjectsList;
34:     } else {
35:       const res = await getRabProjects();
36:       list = Array.isArray(res) ? res : (res?.data || []);
37:     }
38:     const matchedProjects = list.filter((p) => p.cost_center === ccKode);
39:     if (matchedProjects.length === 0) return [];
40: 
41:     const seen = new Set();
42:     const allComponents = [];
43:     for (const proj of matchedProjects) {
44:       const verRes = await getRabVersions(proj.kode);
45:       const versions = Array.isArray(verRes) ? verRes : (verRes?.data || []);
46:       const approved = versions.filter(
47:         (v) => String(v.status || '').toUpperCase() === 'APPROVED' && v.is_active !== 0
48:       );
49:       for (const ver of approved) {
50:         const fullRes = await getRabVersionFull(ver.kode);
51:         const fullData = fullRes?.data || fullRes || {};
52:         for (const fase of (fullData.fases || [])) {
53:           for (const kel of (fase.kelompoks || [])) {
54:             for (const item of (kel.items || [])) {
55:               for (const komp of (item.komponens || [])) {
56:                 if (!komp?.kode || seen.has(komp.kode)) continue;
57:                 seen.add(komp.kode);
58:                 allComponents.push({
59:                   kode: komp.kode,
60:                   uraian: komp.uraian,
61:                   tipe: komp.tipe,
62:                   item_uraian: item.uraian || '',
63:                   project_kode: proj.kode,
64:                   version_kode: ver.kode,
65:                 });
66:               }
67:             }
68:           }
69:         }
70:       }
71:     }
72:     return allComponents;
73:   } catch {
74:     return [];
75:   }
76: }
```

---

## 4. `frontend-v2/src/App.jsx` (baris 64–70 & 262–268)

```jsx
64: import ProjectCashAbsorptionPage from './pages/ProjectCashAbsorptionPage';
65: import ExecutiveProjectCashPage from './pages/ExecutiveProjectCashPage';
66: import MaterialProcurementReportPage from './pages/MaterialProcurementReportPage';
67: import RabRealizationReportPage from './pages/RabRealizationReportPage';
68: import OwnerPayrollReportPage from './pages/OwnerPayrollReportPage';
69: import ProjectLaborReportPage from './pages/ProjectLaborReportPage';
70: import ProjectLaborMatrixPage from './pages/ProjectLaborMatrixPage';
```

```jsx
262:           <Route path="rep/project-cash-absorption" element={<RequireModuleRoute moduleKey="reports"><ProjectCashAbsorptionPage /></RequireModuleRoute>} />
263:           <Route path="rep/executive-cash-cockpit" element={<RequireModuleRoute moduleKey="reports"><ExecutiveProjectCashPage /></RequireModuleRoute>} />
264:           <Route path="rep/material-procurement" element={<RequireModuleRoute moduleKey="reports"><MaterialProcurementReportPage /></RequireModuleRoute>} />
265:           <Route path="rep/rab-realization" element={<RequireModuleRoute moduleKey={['reports', 'purchase', 'rab']}><RabRealizationReportPage /></RequireModuleRoute>} />
266:           <Route path="rep/owner-payroll" element={<RequireModuleRoute moduleKey="payroll"><OwnerPayrollReportPage /></RequireModuleRoute>} />
267:           <Route path="rep/project-labor" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborReportPage /></RequireModuleRoute>} />
268:           <Route path="rep/project-labor-matrix" element={<RequireModuleRoute moduleKey="payroll"><ProjectLaborMatrixPage /></RequireModuleRoute>} />
```

---

## 5. `frontend-v2/src/layouts/Sidebar.jsx` (baris 136–142)

```jsx
136: const LAPORAN_CLUSTERS = [
137:   { id: 'r-fin', label: 'Keuangan Pokok (PSAK)', keys: ['REP-01', 'REP-02', 'REP-03', 'REP-CF', 'REP-04'] },
138:   { id: 'r-sub', label: 'Buku Pembantu & Pajak', keys: ['REP-05', 'REP-06', 'REP-07'] },
139:   { id: 'r-prj', label: 'Kas, Proyek & Eksekutif', keys: ['REP-13', 'REP-11', 'REP-14', 'REP-10', 'BNK-08'] },
140:   { id: 'r-inv', label: 'Persediaan & Logistik', keys: ['REP-12'] },
141:   { id: 'r-sdm', label: 'SDM & Beban Upah', keys: ['PAY-17', 'PAY-05', 'PAY-06', 'PAY-07', 'PAY-08', 'PAY-09', 'PAY-14', 'PAY-15', 'PAY-16'] },
142: ];
```

---

## 6. `frontend-v2/src/data/sidebar.json` (baris 476–539)

```json
476:       "id": "rab",
477:       "label": "Konstruksi & RAB",
478:       "order": 60,
479:       "icon": "🛠",
480:       "toggleable": true,
481:       "default_open": false,
482:       "items": [
483:         {
484:           "type": "item",
485:           "idx_key": "RAB-01",
486:           "label": "Estimasi RAB",
487:           "icon": "🏗",
488:           "nav_id": "nav-rab",
489:           "action": {
490:             "type": "go",
491:             "args": [
492:               "rab"
493:             ]
494:           }
495:         },
496:         {
497:           "type": "item",
498:           "idx_key": "REP-14",
499:           "label": "Realisasi RAB",
500:           "icon": "📐",
501:           "nav_id": "nav-rep-rab-realization",
502:           "action": {
503:             "type": "go",
504:             "args": [
505:               "rep",
506:               "rab-realization"
507:             ]
508:           }
509:         },
510:         {
511:           "type": "item",
512:           "idx_key": "REP-11",
513:           "label": "Pemantauan Kas & Penyerapan Proyek",
514:           "icon": "📊",
515:           "nav_id": "nav-rep-project-cash-absorption",
516:           "action": {
517:             "type": "go",
518:             "args": [
519:               "rep",
520:               "project-cash-absorption"
521:             ]
522:           }
523:         },
524:         {
525:           "type": "item",
526:           "idx_key": "REP-13",
527:           "label": "Cockpit Laba Kas Proyek (Eksekutif)",
528:           "icon": "💼",
529:           "nav_id": "nav-rep-executive-cash-cockpit",
530:           "action": {
531:             "type": "go",
532:             "args": [
533:               "rep",
534:               "executive-cash-cockpit"
535:             ]
536:           }
537:         }
538:       ]
539:     },
```

---

## 7. `frontend-v2/src/data/menuModules.js` (baris 78–83)

```javascript
78:   "REP-11": "reports", // Pemantauan Kas & Penyerapan Proyek
79:   "REP-12": "reports", // Pengadaan & Alokasi Barang
80:   "REP-13": "reports", // Cockpit Laba Kas Proyek (Eksekutif)
81:   "REP-14": ["reports", "purchase", "rab"], // Realisasi RAB vs PO & Faktur
82:   "PAY-05": "payroll", // Laporan SDM - Per Grup
83:   "PAY-06": "payroll", // Laporan SDM - Per Proyek
```
