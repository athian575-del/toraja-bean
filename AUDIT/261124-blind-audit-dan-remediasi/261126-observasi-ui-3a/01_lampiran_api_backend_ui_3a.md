# Lampiran 1 — Klien API Frontend, Komponen Preview Eksisting, & Endpoint Backend PDF (UI-3A)

---

## 1. Output Mentah `Select-String` Pemanggil PDF & Endpoint di `frontend-v2\src`

Perintah:
```powershell
Select-String -Path "frontend-v2\src\**\*" -Pattern "downloadNeracaPdf|downloadLabaRugiPdf|downloadProjectProfitabilityPdf|downloadTrialBalancePdf|downloadBukuBesarPdf|exportMasterDataPdf|/reports/kaskecil/|/payroll/upah/" -Include *.js,*.jsx | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```

Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\payroll.js:41: export const getUpahDetail   = (kode)        => GET(`/payroll/upah/${kode}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\payroll.js:42: export const calculateUpah   = (body)        => POST('/payroll/upah/calculate', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\payroll.js:44: export const updateUpah      = (kode, body)  => PUT(`/payroll/upah/${kode}`, body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\payroll.js:45: export const voidUpah        = (kode)        => DEL(`/payroll/upah/${kode}`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:28: export const downloadLabaRugiPdf = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:39: export const downloadNeracaPdf = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:45: export const downloadTrialBalancePdf = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:56: export const downloadBukuBesarPdf = (coaKode, year, month = null) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:105: export const exportMasterDataPdf = (domain) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:111: export const downloadProjectProfitabilityPdf = (costCenter) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\AsetDaftarPage.jsx:11: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\AsetDaftarPage.jsx:314:               await exportMasterDataPdf('fixed-asset');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BankAccountsPage.jsx:8: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BankAccountsPage.jsx:332:               await exportMasterDataPdf('bank-account');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:7: import { getBukuBesar, downloadBukuBesarPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\BukuBesarPage.jsx:157:       await downloadBukuBesarPdf(filter.coa_kode, year, month);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\ClientsProjectsPage.jsx:17: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\ClientsProjectsPage.jsx:348:               await exportMasterDataPdf('customer');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\ClientsProjectsPage.jsx:355:               await exportMasterDataPdf('cost-center');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\COAPage.jsx:6: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\COAPage.jsx:861:               await exportMasterDataPdf('coa');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\EmployeesPage.jsx:13: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\EmployeesPage.jsx:1107:                   await exportMasterDataPdf('employee');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\InventoryItemsPage.jsx:15: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\InventoryItemsPage.jsx:329:               await exportMasterDataPdf('inventory');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilLaporanPage.jsx:77:         `/reports/kaskecil/${kind}?${reportQuery()}`,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:5: import { getLabaRugi, downloadLabaRugiPdf, getProjectProfitability, downloadProjectProfitabilityPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:102:       await downloadLabaRugiPdf(filter);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LabaRugiPage.jsx:115:       await downloadProjectProfitabilityPdf(selectedProject);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LaborGroupsPage.jsx:14: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\LaborGroupsPage.jsx:204:           <Button variant="secondary" onClick={() => exportMasterDataPdf('labor_groups')}>Unduh PDF</Button>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:6: import { getNeraca, downloadNeracaPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\NeracaPage.jsx:49:       await downloadNeracaPdf(filter);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:11: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SaldoAwalPage.jsx:432:               await exportMasterDataPdf('saldo-awal');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:4: import { downloadTrialBalancePdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\TrialBalancePage.jsx:53:       await downloadTrialBalancePdf({ tahun: year, bulan: month });
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\UpahLapanganPage.jsx:748:                         await postDownloadFile(`/payroll/upah/${encodeURIComponent(detailData.kode)}/slip-print`, `slip_upah_${detailData.kode}.pdf`);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\VendorsPage.jsx:12: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\VendorsPage.jsx:311:           <Button variant="secondary" onClick={() => exportMasterDataPdf('vendors')} className="shadow-sm">Unduh PDF</Button>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\WorkersPage.jsx:13: import { exportMasterDataPdf } from '../api/reports';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\WorkersPage.jsx:829:                   await exportMasterDataPdf('worker');
```

---

## 2. Output Mentah `Select-String` Audit & `print_count` di Backend PDF Routers

Perintah:
```powershell
Select-String -Path "routes\report_pdf_api.py","routes\reports_api.py","routes\project_profitability_api.py","payroll\routes\pdf_api_router.py" -Pattern "write_audit|print_count|render_and_record_document" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line)" }
```

Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:1403:     from core.audit_service import render_and_record_document
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:1409:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:1665:     from core.audit_service import render_and_record_document
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:1671:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2454:     from core.audit_service import render_and_record_document
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2461:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2616:     from core.audit_service import render_and_record_document
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2623:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2808:     from core.audit_service import render_and_record_document
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2817:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:2995:     from core.audit_service import render_and_record_document
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:3000:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:3370:     from core.audit_service import write_audit
C:\Users\athia\Documents\00CEPLOK 1\routes\report_pdf_api.py:3398:             write_audit(
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:3: # Tabel header transaksi dilengkapi kolom `print_count` dan `last_printed_at`.
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:4: # Setiap endpoint pencetakan WAJIB increment (+1) pada print_count.
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:5: # Jika print_count > 1, watermark "COPY / REPRINT" disisipkan ke slip.
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:15: from core.audit_service import render_and_record_document
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:22: def _increment_and_get_print_count(c, table: str, kode: str) -> int:
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:23:     """Increment print_count di tabel header dan kembalikan nilai terbaru."""
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:25:         f"UPDATE {table} SET print_count = print_count + 1, last_printed_at = CURRENT_TIMESTAMP WHERE kode = ?",
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:28:     return c.execute(f"SELECT print_count FROM {table} WHERE kode = ?", (kode,)).scalar() or 1
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:260:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:313:         print_cnt = _increment_and_get_print_count(c, "gaji_header", kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:348:         print_cnt = _increment_and_get_print_count(c, "gaji_mingguan_header", kode)
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:469:             rendered, audit = render_and_record_document(
C:\Users\athia\Documents\00CEPLOK 1\payroll\routes\pdf_api_router.py:620:             rendered, audit = render_and_record_document(
```

---

## 3. Kutipan Verbatim Klien API Frontend

### A. [client.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/client.js#L305-L400) (Baris 305–399)
```javascript
305: async function saveDownloadResponse(r, defaultFilename) {
306:   if (!r.ok) {
307:     const d = await r.json().catch(() => ({}));
308:     const msg = d.detail;
309:     const errorMsg = Array.isArray(msg)
310:       ? msg.map((x) => x.msg || JSON.stringify(x)).join(', ')
311:       : (typeof msg === 'string' ? msg : JSON.stringify(msg ?? d));
312:     const err = new Error(errorMsg || 'Gagal mengunduh file');
313:     err.status = r.status;
314:     throw err;
315:   }
316:   const blob = await r.blob();
317:   const blobUrl = URL.createObjectURL(blob);
318:   const a = document.createElement('a');
319:   a.href = blobUrl;
320:   
321:   let filename = defaultFilename;
322:   const cd = r.headers.get('content-disposition');
323:   if (cd && cd.includes('filename=')) {
324:     const parts = cd.split('filename=');
325:     if (parts.length > 1) {
326:       filename = parts[1].split(';')[0].replace(/"/g, '').trim();
327:     }
328:   }
329:   
330:   a.download = filename;
331:   a.click();
332:   URL.revokeObjectURL(blobUrl);
333: }
334: 
335: export async function downloadFile(path, defaultFilename = 'download.xlsx', isRetry = false) {
336:   const url = path.startsWith('/inv/') ? path : BASE + path;
337:   const opts = { credentials: 'include', headers: {} };
338:   const token = localStorage.getItem('gl_token');
339:   if (token) opts.headers['Authorization'] = 'Bearer ' + token;
340:   const r = await fetch(url, opts);
341: 
342:   if (r.status === 401 && shouldHandleOperational401(url)) {
343:     if (!isRetry) {
344:       try {
345:         await _performSilentRefresh();
346:         return await downloadFile(path, defaultFilename, true);
347:       } catch {
348:         EventBus.emit(EVENTS.REQUIRE_LOGIN);
349:         const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
350:         err.status = 401;
351:         err.requires_relogin = true;
352:         throw err;
353:       }
354:     }
355:     EventBus.emit(EVENTS.REQUIRE_LOGIN);
356:     const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
357:     err.status = 401;
358:     err.requires_relogin = true;
359:     throw err;
360:   }
361: 
362:   return saveDownloadResponse(r, defaultFilename);
363: }
364: 
365: export async function postDownloadFile(path, defaultFilename, headers = {}, isRetry = false) {
366:   const url = path.startsWith('/inv/') ? path : BASE + path;
367:   const reqHeaders = { ...headers };
368:   const token = localStorage.getItem('gl_token');
369:   if (token && !reqHeaders['Authorization']) {
370:     reqHeaders['Authorization'] = 'Bearer ' + token;
371:   }
372:   const r = await fetch(url, {
373:     method: 'POST',
374:     headers: reqHeaders,
375:     credentials: 'include',
376:   });
377: 
378:   if (r.status === 401 && shouldHandleOperational401(url)) {
379:     if (!isRetry) {
380:       try {
381:         await _performSilentRefresh();
382:         return await postDownloadFile(path, defaultFilename, headers, true);
383:       } catch {
384:         EventBus.emit(EVENTS.REQUIRE_LOGIN);
385:         const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
386:         err.status = 401;
387:         err.requires_relogin = true;
388:         throw err;
389:       }
390:     }
391:     EventBus.emit(EVENTS.REQUIRE_LOGIN);
392:     const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
393:     err.status = 401;
394:     err.requires_relogin = true;
395:     throw err;
396:   }
397: 
398:   return saveDownloadResponse(r, defaultFilename);
399: }
```

### B. [reports.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/reports.js#L1-L114) (Fungsi terkait UI-3A: Baris 1–62, 105–113)
```javascript
1: import { GET, downloadFile } from './client';
2: 
3: // ── Helper ─────────────────────────────────────────────────────────
4: const mapParams = (params) => {
5:   const p = { ...params };
6:   if (p.tahun) { p.year = p.tahun; delete p.tahun; }
7:   if (p.bulan && String(p.bulan).trim()) {
8:     p.month = p.bulan;
9:     delete p.bulan;
10:   } else {
11:     delete p.bulan;
12:     delete p.month;
13:   }
14:   return new URLSearchParams(p).toString();
15: };
16: 
17: // ── Reports ────────────────────────────────────────────────────────
18: export const getTrialBalance = (params = {}) => {
19:   const q = mapParams(params);
20:   return GET(`/reports/trial-balance${q ? '?' + q : ''}`);
21: };
22: 
23: export const getLabaRugi = (params = {}) => {
24:   const q = mapParams(params);
25:   return GET(`/reports/laba-rugi${q ? '?' + q : ''}`);
26: };
27: 
28: export const downloadLabaRugiPdf = (params = {}) => {
29:   const q = mapParams(params);
30:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
31:   return downloadFile(`/reports/pdf/profit-loss${q ? '?' + q : ''}`, `laba-rugi-${period}.pdf`);
32: };
33: 
34: export const getNeraca = (params = {}) => {
35:   const q = mapParams(params);
36:   return GET(`/reports/neraca${q ? '?' + q : ''}`);
37: };
38: 
39: export const downloadNeracaPdf = (params = {}) => {
40:   const q = mapParams(params);
41:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
42:   return downloadFile(`/reports/pdf/balance-sheet${q ? '?' + q : ''}`, `neraca-${period}.pdf`);
43: };
44: 
45: export const downloadTrialBalancePdf = (params = {}) => {
46:   const q = mapParams(params);
47:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
48:   return downloadFile(`/reports/pdf/trial-balance${q ? '?' + q : ''}`, `trial-balance-${period}.pdf`);
49: };
50: 
51: export const getBukuBesar = (params = {}) => {
52:   const q = mapParams(params);
53:   return GET(`/reports/buku-besar${q ? '?' + q : ''}`);
54: };
55: 
56: export const downloadBukuBesarPdf = (coaKode, year, month = null) => {
57:   const q = new URLSearchParams({ coa_kode: coaKode, year });
58:   if (month && String(month).trim()) q.append('month', String(month).trim());
59:   const period = month ? `${year}-${month}` : year;
60:   return downloadFile(`/reports/pdf/general-ledger?${q.toString()}`, `buku-besar-${coaKode}-${period}.pdf`);
61: };
...
105: export const exportMasterDataPdf = (domain) =>
106:   downloadFile(`/reports/pdf/master-data/${domain}`, `${domain}-list.pdf`);
107: 
108: export const getProjectProfitability = (costCenter) =>
109:   GET(`/reports/project-profitability/${encodeURIComponent(costCenter)}`);
110: 
111: export const downloadProjectProfitabilityPdf = (costCenter) =>
112:   downloadFile(`/reports/project-profitability/${encodeURIComponent(costCenter)}/pdf`, `Laba_Rugi_Proyek_${costCenter}.pdf`);
```

### C. [payroll.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/payroll.js#L39-L46) (`Upah Lapangan` bagian terkait: Baris 1–2, 39–45)
```javascript
1: // [FULL FROZEN FILE] - Do not modify without OVERRIDE FROZEN FUNCTION
2: import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';
...
39: // ── Upah Lapangan ─────────────────────────────────────────────────
40: export const getUpah         = ()            => GET('/payroll/upah');
41: export const getUpahDetail   = (kode)        => GET(`/payroll/upah/${kode}`);
42: export const calculateUpah   = (body)        => POST('/payroll/upah/calculate', body);
43: export const createUpah      = (body)        => POST('/payroll/upah', body);
44: export const updateUpah      = (kode, body)  => PUT(`/payroll/upah/${kode}`, body);
45: export const voidUpah        = (kode)        => DEL(`/payroll/upah/${kode}`);
```
*(Catatan: di `payroll.js` belum ada helper `previewUpahSlip` / `printUpahSlip`; `UpahLapanganPage.jsx:748` memanggil `postDownloadFile` langsung dari `./client`.)*

---

## 4. Kutipan Verbatim Rujukan UI Modal & Preview Eksisting

### A. [Modal.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/ui/Modal.jsx#L44-L100) (Baris 44–100)
```jsx
44:   if (!isOpen) return null;
45: 
46:   const sizeClass = {
47:     sm: 'max-w-[400px]',
48:     md: 'max-w-[600px]',
49:     lg: 'max-w-[800px]',
50:     xl: 'max-w-[1000px]',
51:     '2xl': 'max-w-[1280px]',
52:     full: 'max-w-[calc(100vw-4rem)]',
53:   };
54: 
55:   const handleBackdropClick = (e) => {
56:     if (e.target === e.currentTarget && closeOnBackdrop && !isExecuting) {
57:       handleClose();
58:     }
59:   };
60: 
61:   const registerLoading = (isLoading) => {
62:     setLoadingCount((prev) => isLoading ? prev + 1 : Math.max(0, prev - 1));
63:   };
64: 
65:   return createPortal(
66:     <ModalContext.Provider value={{ registerLoading }}>
67:       <div 
68:         className="fixed inset-0 bg-black/50 z-[1000] flex items-center justify-center p-4 md:p-8"
69:         onClick={handleBackdropClick}
70:       >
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
96:       </div>
97:     </ModalContext.Provider>,
98:     document.body
99:   );
100: }
```

### B. [PurchaseDisbursementPreviewModal.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx#L32-L88) (Baris 32–88)
```jsx
32:   const handlePrint = () => {
33:     window.print();
34:   };
35: 
36:   const handleDownloadPdf = async () => {
37:     if (!paymentData?.kode) return;
38:     setDownloadingPdf(true);
39:     try {
40:       if (paymentData.status === TX.POSTED) {
41:         await printPurchasePaymentDisbursement(paymentData.kode);
42:         toast('Bukti pembayaran berhasil diunduh dan dicatat pada audit cetak', 'success');
43:         onPrinted?.();
44:       } else {
45:         await previewPurchasePaymentDisbursement(paymentData.kode);
46:       }
47:     } catch (error) {
48:       toast(error?.message || 'Gagal mengunduh PDF bukti pembayaran', 'error');
49:     } finally {
50:       setDownloadingPdf(false);
51:     }
52:   };
...
63:     <Modal
64:       isOpen={isOpen}
65:       onClose={onClose}
66:       title="💸 Pratinjau Bukti Pengeluaran Kas/Bank (A5 Landscape WYSIWYG)"
67:       size="full"
68:       fullHeight={true}
69:       closeOnBackdrop={false}
70:       footer={
71:         <div className="flex w-full items-center justify-between">
72:           <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
73:             <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas 50%, dicetak langsung tanpa sampah berkas PDF.</span>
74:           </div>
75:           <div className="flex items-center gap-2">
76:             <Button variant="secondary" size="sm" onClick={onClose}>
77:               Tutup
78:             </Button>
79:             <Button size="sm" onClick={handlePrint} disabled={!paymentData}>
80:               🖨️ Cetak ke Printer (A5)
81:             </Button>
82:             <Button size="sm" variant="secondary" onClick={handleDownloadPdf} disabled={!paymentData || downloadingPdf}>
83:               {downloadingPdf ? '⏳ Mengunduh...' : '⬇ Unduh PDF'}
84:             </Button>
85:           </div>
86:         </div>
87:       }
88:     >
```

---

## 5. Kutipan Verbatim Handler Endpoint Backend (Dipanggil 7 Halaman Target)

### A. `routes\report_pdf_api.py`
#### 1) `pdf_trial_balance` ([report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L105-L163), Baris 105–163)
```python
105: @router.get("/api/reports/pdf/trial-balance")
106: def pdf_trial_balance(year: str = Query(...), month: Optional[str] = None):
107:     with db() as c:
108:         branch_id = get_current_branch_id(c)
109:         start_date, end_date = period_bounds(year, month)
110:         tb_data = trial_balance(c, year=year, month=month, branch_id=branch_id)
111:         
112:         rows = []
113:         total_debit = 0
114:         total_kredit = 0
115:         for r in tb_data:
116:             debit_sen = _to_sen(r["debit"])
117:             kredit_sen = _to_sen(r["kredit"])
118:             total_debit += debit_sen
119:             total_kredit += kredit_sen
120:             rows.append({
121:                 "kode": r["kode"],
122:                 "nama": r["nama"],
123:                 "debit": debit_sen,
124:                 "kredit": kredit_sen,
125:             })
126: 
127:         context = {
128:             "branch": _get_branch_context(c, branch_id),
129:             "document": {
130:                 "type": "TRIAL_BALANCE",
131:                 "title": "Neraca Lajur (Trial Balance)",
132:                 "number": f"TB-{end_date.replace('-', '')}",
133:                 "date": end_date,
134:                 "status": "POSTED",
135:                 "metadata": [
136:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
137:                 ],
138:             },
139:             "columns": [
140:                 {"key": "kode", "label": "Kode Akun", "width": "30mm"},
141:                 {"key": "nama", "label": "Nama Akun"},
142:                 {"key": "debit", "label": "Debit", "kind": "money", "align": "right", "width": "40mm"},
143:                 {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right", "width": "40mm"},
144:             ],
145:             "rows": rows,
146:             "totals": [
147:                 {"label": "Total Debit", "value": total_debit, "kind": "money"},
148:                 {"label": "Total Kredit", "value": total_kredit, "kind": "money"},
149:             ],
150:             "notes": "Neraca lajur menampilkan saldo akhir tiap akun pada periode berjalan.",
151:             "generated_at": get_current_time_str(),
152:         }
153:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
154:         
155:     filename = f"trial-balance-{start_date}-{end_date}"
156:     return Response(
157:         content=rendered.content,
158:         media_type=rendered.mime_type,
159:         headers={
160:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
161:             "X-Renderer-Version": rendered.renderer_version,
162:         },
163:     )
```

#### 2) `pdf_profit_loss` ([report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L165-L228), Baris 165–228)
```python
165: @router.get("/api/reports/pdf/profit-loss")
166: def pdf_profit_loss(year: str = Query(...), month: Optional[str] = None):
167:     with db() as c:
168:         branch_id = get_current_branch_id(c)
169:         clean_month = month if month and str(month).strip() else None
170:         start_date, end_date = period_bounds(year, clean_month)
171:         tb_data_raw = trial_balance(c, year=year, month=clean_month, branch_id=branch_id, exclude_closing=True)
172:         pl_data = build_profit_loss(tb_data_raw)
173:         
174:         rows = []
175:         for section_key, section_label in [
176:             ("pendapatan", "Pendapatan"), 
177:             ("hpp", "Harga Pokok Penjualan"), 
178:             ("beban_operasional", "Beban Operasional"),
179:             ("pendapatan_lain", "Pendapatan Lain-lain"),
180:             ("beban_lain", "Beban Lain-lain")
181:         ]:
182:             section = pl_data[section_key]
183:             if section["lines"] or section["total"]:
184:                 rows.append({"kode": "", "nama": f"[{section_label}]", "saldo": None})
185:                 for line in section["lines"]:
186:                     rows.append({
187:                         "kode": line["coa_kode"],
188:                         "nama": f"  {line['coa_nama']}",
189:                         "saldo": _to_sen(line["saldo"])
190:                     })
191:                 rows.append({"kode": "", "nama": f"Total {section_label}", "saldo": _to_sen(section["total"])})
192:                 rows.append({"kode": "", "nama": "", "saldo": None})
193:                 
194:         context = {
195:             "branch": _get_branch_context(c, branch_id),
196:             "document": {
197:                 "type": "PROFIT_LOSS",
198:                 "title": "Laporan Laba Rugi",
199:                 "number": f"PL-{end_date.replace('-', '')}",
200:                 "date": end_date,
201:                 "status": "POSTED",
202:                 "metadata": [
203:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
204:                 ],
205:             },
206:             "columns": [
207:                 {"key": "kode", "label": "Kode Akun", "width": "30mm"},
208:                 {"key": "nama", "label": "Keterangan"},
209:                 {"key": "saldo", "label": "Saldo", "kind": "money", "align": "right", "width": "50mm"},
210:             ],
211:             "rows": rows,
212:             "totals": [
213:                 {"label": "Laba Kotor", "value": _to_sen(pl_data["laba_kotor"]), "kind": "money"},
214:                 {"label": "Laba Operasional", "value": _to_sen(pl_data["laba_bersih_operasional"]), "kind": "money"},
215:                 {"label": "Laba Bersih", "value": _to_sen(pl_data["laba_bersih"]), "kind": "money"},
216:             ],
217:             "generated_at": get_current_time_str(),
218:         }
219:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
220:         
221:     filename = f"laba-rugi-{start_date}-{end_date}"
222:     return Response(
223:         content=rendered.content,
224:         media_type=rendered.mime_type,
225:         headers={
226:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
227:         },
228:     )
```

#### 3) `pdf_balance_sheet` ([report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L230-L324), Baris 230–324)
```python
230: @router.get("/api/reports/pdf/balance-sheet")
231: def pdf_balance_sheet(year: str = Query(...), month: Optional[str] = None):
232:     with db() as c:
233:         branch_id = get_current_branch_id(c)
234:         start_date, end_date = period_bounds(year, month)
235:         tb_data_raw = trial_balance(c, year=year, month=month, branch_id=branch_id)
236:         bs_data = build_balance_sheet(tb_data_raw)
237:         
238:         rows = []
239:         
240:         # Aset
241:         rows.append({"kode": "", "nama": "[ASET]", "saldo": None})
242:         for cat in bs_data["aset"]["kategori"]:
243:             if cat["lines"] or cat["total"]:
244:                 rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
245:                 for line in cat["lines"]:
246:                     rows.append({
247:                         "kode": line["coa_kode"],
248:                         "nama": f"    {line['coa_nama']}",
249:                         "saldo": _to_sen(line["saldo"])
250:                     })
251:                 rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
252:         rows.append({"kode": "", "nama": "TOTAL ASET", "saldo": _to_sen(bs_data["aset"]["total_semua"])})
253:         rows.append({"kode": "", "nama": "", "saldo": None})
254:         
255:         # Liabilitas
256:         rows.append({"kode": "", "nama": "[LIABILITAS]", "saldo": None})
257:         for cat in bs_data["liabilitas"]["kategori"]:
258:             if cat["lines"] or cat["total"]:
259:                 rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
260:                 for line in cat["lines"]:
261:                     rows.append({
262:                         "kode": line["coa_kode"],
263:                         "nama": f"    {line['coa_nama']}",
264:                         "saldo": _to_sen(line["saldo"])
265:                     })
266:                 rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
267:         rows.append({"kode": "", "nama": "TOTAL LIABILITAS", "saldo": _to_sen(bs_data["liabilitas"]["total_semua"])})
268:         rows.append({"kode": "", "nama": "", "saldo": None})
269:         
270:         # Ekuitas
271:         rows.append({"kode": "", "nama": "[EKUITAS]", "saldo": None})
272:         for cat in bs_data["ekuitas"]["kategori"]:
273:             if cat["lines"] or cat["total"]:
274:                 rows.append({"kode": "", "nama": f"  {cat['nama']}", "saldo": None})
275:                 for line in cat["lines"]:
276:                     rows.append({
277:                         "kode": line["coa_kode"],
278:                         "nama": f"    {line['coa_nama']}",
279:                         "saldo": _to_sen(line["saldo"])
280:                     })
281:                 rows.append({"kode": "", "nama": f"  Total {cat['nama']}", "saldo": _to_sen(cat["total"])})
282:         rows.append({"kode": "", "nama": "  Laba Rugi Berjalan", "saldo": _to_sen(bs_data["ekuitas"]["laba_rugi_berjalan"])})
283:         rows.append({"kode": "", "nama": "TOTAL EKUITAS", "saldo": _to_sen(bs_data["ekuitas"]["total_semua"])})
284:         rows.append({"kode": "", "nama": "", "saldo": None})
285:         
286:         totals_list = [
287:             {"label": "Total Aset", "value": _to_sen(bs_data["aset"]["total_semua"]), "kind": "money"},
288:             {"label": "Total Liabilitas & Ekuitas", "value": _to_sen(bs_data["total_liabilitas_ekuitas"]), "kind": "money"},
289:         ]
290:         if not bs_data["is_balance"]:
291:             totals_list.append({"label": "Selisih (Tidak Balance)", "value": _to_sen(bs_data["selisih"]), "kind": "money"})
292: 
293:         context = {
294:             "branch": _get_branch_context(c, branch_id),
295:             "document": {
296:                 "type": "BALANCE_SHEET",
297:                 "title": "Neraca (Balance Sheet)",
298:                 "number": f"BS-{end_date.replace('-', '')}",
299:                 "date": end_date,
300:                 "status": "POSTED",
301:                 "metadata": [
302:                     {"label": "Per Tanggal", "value": end_date}
303:                 ],
304:             },
305:             "columns": [
306:                 {"key": "kode", "label": "Kode Akun", "width": "30mm"},
307:                 {"key": "nama", "label": "Keterangan"},
308:                 {"key": "saldo", "label": "Saldo", "kind": "money", "align": "right", "width": "50mm"},
309:             ],
310:             "rows": rows,
311:             "totals": totals_list,
312:             "generated_at": get_current_time_str(),
313:         }
314:         
315:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
316:         
317:     filename = f"neraca-{end_date}"
318:     return Response(
319:         content=rendered.content,
320:         media_type=rendered.mime_type,
321:         headers={
322:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
323:         },
324:     )
```

#### 4) `pdf_general_ledger` ([report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L326-L387), Baris 326–387)
```python
326: @router.get("/api/reports/pdf/general-ledger")
327: def pdf_general_ledger(coa_kode: str = Query(...), year: str = Query(...), month: Optional[str] = None):
328:     with db() as c:
329:         branch_id = get_current_branch_id(c)
330:         start_date, end_date = period_bounds(year, month)
331:         try:
332:             report = general_ledger(c, coa_kode=coa_kode, start_date=start_date, end_date=end_date, branch_id=branch_id)
333:         except LookupError as exc:
334:             raise HTTPException(404, "COA tidak ditemukan") from exc
335:         except ValueError as exc:
336:             raise HTTPException(400, str(exc)) from exc
337:             
338:         printable_rows = []
339:         for r in report["rows"]:
340:             r_copy = dict(r)
341:             r_copy["debit"] = _to_sen(r["debit"])
342:             r_copy["kredit"] = _to_sen(r["kredit"])
343:             r_copy["saldo_kumulatif"] = _to_sen(r["saldo_kumulatif"])
344:             r_copy["tanggal"] = date.fromisoformat(r["tanggal"]).strftime("%d/%m/%Y")
345:             printable_rows.append(r_copy)
346:             
347:         context = {
348:             "branch": _get_branch_context(c, branch_id),
349:             "orientation": "landscape",
350:             "document": {
351:                 "type": "GENERAL_LEDGER",
352:                 "title": "Buku Besar (General Ledger)",
353:                 "subtitle": f"{report['coa_kode']} - {report['coa_nama']}",
354:                 "number": f"GL-{report['coa_kode']}-{end_date.replace('-', '')}",
355:                 "date": end_date,
356:                 "status": "POSTED",
357:                 "metadata": [
358:                     {"label": "Periode", "value": f"{start_date} s.d. {end_date}"}
359:                 ],
360:             },
361:             "columns": [
362:                 {"key": "tanggal", "label": "Tanggal", "width": "26mm"},
363:                 {"key": "no_dokumen", "label": "Referensi", "width": "30mm"},
364:                 {"key": "keterangan", "label": "Keterangan"},
365:                 {"key": "debit", "label": "Debit", "kind": "money", "align": "right", "width": "30mm"},
366:                 {"key": "kredit", "label": "Kredit", "kind": "money", "align": "right", "width": "30mm"},
367:                 {"key": "saldo_kumulatif", "label": "Saldo", "kind": "money", "align": "right", "width": "30mm"},
368:             ],
369:             "rows": printable_rows,
370:             "totals": [
371:                 {"label": "Saldo Awal", "value": _to_sen(report["saldo_awal"]), "kind": "money"},
372:                 {"label": "Total Debit", "value": _to_sen(report["total_debit"]), "kind": "money"},
373:                 {"label": "Total Kredit", "value": _to_sen(report["total_kredit"]), "kind": "money"},
374:                 {"label": "Saldo Akhir", "value": _to_sen(report["saldo_akhir"]), "kind": "money"},
375:             ],
376:             "generated_at": get_current_time_str(),
377:         }
378:         rendered = render_business_document(context, output_format="PDF", preview=False, copy_no=1)
379:         
380:     filename = f"general-ledger-{coa_kode}-{start_date}-{end_date}"
381:     return Response(
382:         content=rendered.content,
383:         media_type=rendered.mime_type,
384:         headers={
385:             "Content-Disposition": f'attachment; filename="{filename}.pdf"',
386:         },
387:     )
```

#### 5) `get_master_data_report_pdf` (`saldo-awal`, [report_pdf_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/report_pdf_api.py#L2220-L2302), Baris 2220–2302)
```python
2220:     "saldo-awal": {
2221:         "table": "saldo_awal",
2222:         "scope": "branch",
2223:         "title": "Daftar Saldo Awal",
2224:         "order": "coa_kode ASC",
2225:         "columns": [
2226:             {"key": "coa_kode", "label": "Kode Akun", "width": "30mm"},
2227:             {"key": "debit", "label": "Debit", "kind": "money", "width": "40mm"},
2228:             {"key": "credit", "label": "Kredit", "kind": "money", "width": "40mm"}
2229:         ],
2230:         "mapper": lambda r: {
2231:             "coa_kode": r["coa_kode"],
2232:             "debit": r.get("debit", 0),
2233:             "credit": r.get("kredit", 0)
2234:         }
2235:     }
2236: }
2237: 
2238: @router.get("/api/reports/pdf/master-data/{domain}")
2239: def get_master_data_report_pdf(
2240:     domain: str,
2241:     output_format: str = "PDF"
2242: ):
2243:     if domain not in MASTER_DATA_CONFIG:
2244:         raise HTTPException(404, "Domain master data tidak valid")
2245:         
2246:     config = MASTER_DATA_CONFIG[domain]
2247:     
2248:     with db() as c:
2249:         branch_id = get_current_branch_id(c)
2250:         branch_ctx = _get_branch_context(c, branch_id)
2251: 
2252:         select_sql = config.get("select") or f"SELECT * FROM {config['table']}"
2253:         scope = config.get("scope", "branch")
2254:         if scope == "global":
2255:             query = f"{select_sql} ORDER BY {config['order']}"
2256:             rows_db = c.execute(query).fetchall()
2257:         elif scope == "hq_master":
2258:             target_branch_id = get_head_branch_id(c)
2259:             branch_col = config.get("branch_col", "branch_id")
2260:             if domain in ("employee", "worker") and branch_id != target_branch_id:
2261:                 query = f"{select_sql} WHERE {branch_col} IN (?, ?) ORDER BY {config['order']}"
2262:                 rows_db = c.execute(query, (branch_id, target_branch_id)).fetchall()
2263:             else:
2264:                 query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
2265:                 rows_db = c.execute(query, (target_branch_id,)).fetchall()
2266:         else:
2267:             branch_col = config.get("branch_col", "branch_id")
2268:             query = f"{select_sql} WHERE {branch_col} = ? ORDER BY {config['order']}"
2269:             rows_db = c.execute(query, (branch_id,)).fetchall()
2270:         
2271:         printable_rows = [config["mapper"](row(r)) for r in rows_db]
2272: 
2273:         context = {
2274:             "branch": branch_ctx,
2275:             "document": {
2276:                 "type": "MASTER_DATA_LIST",
2277:                 "title": config["title"],
2278:                 "subtitle": "Daftar Master Data",
2279:                 "number": f"MD-{domain.upper()}-{get_current_date_str()[2:7].replace('-', '')}",
2280:                 "date": get_current_date_str(),
2281:                 "status": "POSTED",
2282:                 "metadata": [
2283:                     {"label": "Total Record", "value": str(len(printable_rows))}
2284:                 ],
2285:             },
2286:             "columns": config["columns"],
2287:             "rows": printable_rows,
2288:             "totals": [],
2289:             "total_sen": None,
2290:             "notes": f"Ditampilkan {len(printable_rows)} baris data.",
2291:             "signatures": [],
2292:             "generated_at": get_current_time_str(),
2293:             "generated_by": "",
2294:         }
2295: 
2296:         rendered = render_business_document(context, output_format=output_format, preview=True, copy_no=0)
2297:         
2298:         headers = {
2299:             "Content-Disposition": f'inline; filename="{domain}-list{rendered.extension}"',
2300:             "X-Renderer-Version": rendered.renderer_version,
2301:         }
2302:         return Response(content=rendered.content, media_type=rendered.mime_type, headers=headers)
```

### B. `routes\project_profitability_api.py` (`get_project_profitability_pdf`, [project_profitability_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/project_profitability_api.py#L392-L503), Baris 392–503)
```python
392: @router.get("/project-profitability/{cost_center}/pdf")
393: def get_project_profitability_pdf(cost_center: str):
394:     """Mencetak dokumen resmi laporan laba rugi kinerja proyek format PDF."""
395:     with db() as c:
396:         data = _calculate_profitability_data(c, cost_center)
397:         proj = data["project"]
398:         summ = data["summary"]
399:         sec = data["sections"]
400: 
401:         branch_id = proj.get("branch_id") or get_current_branch_id(c)
402:         branch_ctx = _get_branch_info(c, branch_id)
403: 
404:         printable_rows = []
405:         no = 1
406: 
407:         # Pendapatan
408:         for l in sec["pendapatan"]["lines"]:
409:             printable_rows.append({
410:                 "no": no,
411:                 "kode": l["coa_kode"],
412:                 "nama": l["coa_nama"],
413:                 "kategori": "PENDAPATAN",
414:                 "nominal": int(l["saldo_sen"]),
415:             })
416:             no += 1
417: 
418:         # HPP Material & Subkon
419:         for l in sec["hpp"]["lines"]:
420:             printable_rows.append({
421:                 "no": no,
422:                 "kode": l["coa_kode"],
423:                 "nama": l["coa_nama"],
424:                 "kategori": "HPP MATERIAL & SUBKON",
425:                 "nominal": -int(l["saldo_sen"]),
426:             })
427:             no += 1
428: 
429:         # Upah Lapangan
430:         for l in sec["upah"]["lines"]:
431:             printable_rows.append({
432:                 "no": no,
433:                 "kode": l["coa_kode"],
434:                 "nama": l["coa_nama"],
435:                 "kategori": "UPAH LANGSUNG LAPANGAN",
436:                 "nominal": -int(l["saldo_sen"]),
437:             })
438:             no += 1
439: 
440:         # Operasional Proyek
441:         for l in sec["operasional"]["lines"]:
442:             printable_rows.append({
443:                 "no": no,
444:                 "kode": l["coa_kode"],
445:                 "nama": l["coa_nama"],
446:                 "kategori": "BIAYA OPERASIONAL",
447:                 "nominal": -int(l["saldo_sen"]),
448:             })
449:             no += 1
450: 
451:         metadata = [
452:             {"label": "Kode Proyek", "value": proj["kode"]},
453:             {"label": "Nama Proyek", "value": proj["nama"]},
454:             {"label": "Pelanggan", "value": f"{proj['customer_nama']} ({proj['customer_kode'] or '-'})"},
455:             {"label": "Status Operasional", "value": proj["status"]},
456:             {"label": "Nilai Kontrak", "value": f"Rp {proj['nilai_kontrak']:,.0f}".replace(",", ".") if isinstance(proj['nilai_kontrak'], (int, float, Decimal)) else str(proj['nilai_kontrak'])},
457:             {"label": "Periode Proyek", "value": f"{proj['tgl_mulai']} s/d {proj['tgl_selesai']}"},
458:             {"label": "Margin Laba Bersih", "value": f"{summ['margin_bersih_pct']}%"},
459:         ]
460: 
461:         doc_payload = {
462:             "branch": branch_ctx,
463:             "document": {
464:                 "type": "PROJECT_PROFITABILITY_REPORT",
465:                 "title": "LAPORAN LABA RUGI KINERJA PROYEK",
466:                 "subtitle": f"Evaluasi Penutupan & Profitabilitas — {proj['nama']}",
467:                 "number": f"REP-PRJ-{proj['kode']}",
468:                 "date": get_current_date_str(),
469:                 "status": "POSTED",
470:                 "metadata": metadata,
471:             },
472:             "columns": [
473:                 {"key": "no", "label": "No", "width": "10mm"},
474:                 {"key": "kode", "label": "Kode Akun", "width": "25mm"},
475:                 {"key": "nama", "label": "Uraian Akun COA"},
476:                 {"key": "kategori", "label": "Klasifikasi", "width": "45mm"},
477:                 {"key": "nominal", "label": "Nominal (Rp)", "kind": "money", "align": "right"},
478:             ],
479:             "rows": printable_rows,
480:             "totals": [
481:                 {"label": "Total Nilai Kontrak", "value": summ["nilai_kontrak_sen"], "kind": "money"},
482:                 {"label": "Total Pendapatan Diakui", "value": summ["total_pendapatan_sen"], "kind": "money"},
483:                 {"label": "Total HPP Material & Subkon", "value": summ["total_hpp_sen"], "kind": "money"},
484:                 {"label": "Total Upah Tenaga Kerja", "value": summ["total_upah_sen"], "kind": "money"},
485:                 {"label": "LABA KOTOR PROYEK", "value": summ["laba_kotor_sen"], "kind": "money"},
486:                 {"label": "Total Biaya Operasional", "value": summ["total_operasional_sen"], "kind": "money"},
487:                 {"label": "LABA BERSIH PROYEK (NET PROFIT)", "value": summ["laba_bersih_sen"], "kind": "money"},
488:             ]
489:         }
490: 
491:         try:
492:             rendered = render_business_document(doc_payload)
493:             filename = f"Laba_Rugi_Proyek_{proj['kode']}.pdf"
494:             return Response(
495:                 content=rendered.content,
496:                 media_type=rendered.mime_type,
497:                 headers={
498:                     "Content-Disposition": f"inline; filename={filename}",
499:                     "X-Renderer-Version": rendered.renderer_version,
500:                 }
501:             )
502:         except Exception as e:
503:             raise HTTPException(500, f"Gagal mencetak PDF laporan: {str(e)}")
```

### C. `routes\reports_api.py` (`rep_kaskecil_pdf` & `rep_kaskecil_excel`, [reports_api.py](file:///c:/Users/athia/Documents/00CEPLOK%201/routes/reports_api.py#L815-L849), Baris 815–849)
```python
815: @router.get("/api/reports/kaskecil/pdf")
816: def rep_kaskecil_pdf(
817:     start_date: str = Query(...),
818:     end_date: str = Query(...),
819:     pemegang_id: Optional[str] = None,
820:     preview: bool = Query(True),
821: ):
822:     with db() as c:
823:         report, branch_id = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
824:         context = _petty_cash_report_context(c, report, branch_id)
825:         rendered = render_business_document(
826:             context, output_format="PDF", preview=preview, copy_no=0 if preview else 1
827:         )
828:     filename = re.sub(r"[^A-Za-z0-9._-]+", "-", f"register-kas-kecil-{start_date}-{end_date}")
829:     disp = "inline" if preview else "attachment"
830:     return Response(
831:         content=rendered.content,
832:         media_type=rendered.mime_type,
833:         headers={
834:             "Content-Disposition": f'{disp}; filename="{filename}.pdf"',
835:             "X-Renderer-Version": rendered.renderer_version,
836:         },
837:     )
838: 
839: 
840: @router.get("/api/reports/kaskecil/excel")
841: def rep_kaskecil_excel(
842:     start_date: str = Query(...),
843:     end_date: str = Query(...),
844:     pemegang_id: Optional[str] = None,
845: ):
846:     with db() as c:
847:         report, _ = _load_petty_cash_register(c, start_date, end_date, pemegang_id)
848:         workbook = _petty_cash_excel(report)
849:     return buf_response(workbook, f"register_kas_kecil_{start_date}_{end_date}.xlsx")
```

### D. `payroll\routes\pdf_api_router.py` (`print_upah_pdf` & `print_upah_slip_official`, [pdf_api_router.py](file:///c:/Users/athia/Documents/00CEPLOK%201/payroll/routes/pdf_api_router.py#L202-L287), Baris 202–286)
```python
202: @router.get("/upah/{kode}/print")
203: def print_upah_pdf(kode: str):
204:     with db() as c:
205:         try:
206:             detail = upah_svc.UpahService.get_upah_detail(c, kode)
207:         except HTTPException:
208:             raise
209:         except Exception as e:
210:             raise HTTPException(404, str(e))
211:         try:
212:             is_draft = str(detail.get("status") or "").strip().upper() == "DRAFT"
213:             watermark = "DRAFT — BUKAN BUKTI SAH" if is_draft else ""
214:             return _render_payroll_pdf(
215:                 _build_upah_slips(detail),
216:                 0,
217:                 f"slip_upah_{kode}.pdf",
218:                 watermark_override=watermark,
219:             )
220:         except Exception as e:
221:             raise HTTPException(500, f"Error PDF: {str(e)}")
222: 
223: 
224: @router.post("/upah/{kode}/slip-print")
225: def print_upah_slip_official(
226:     kode: str,
227:     output_format: str = "PDF",
228:     user: dict = Depends(get_current_user),
229: ):
230:     from core.pdf_generator import RenderedDocument, RENDERER_VERSION
231:     from core.settings import get_current_branch_id
232: 
233:     actor = user.get("username", "system") if isinstance(user, dict) else "system"
234:     with db() as c:
235:         try:
236:             branch_id = get_current_branch_id(c)
237:             detail = upah_svc.UpahService.get_upah_detail(c, kode)
238:             status_norm = str(detail.get("status") or "").strip().upper()
239:             if status_norm == "DRAFT":
240:                 raise HTTPException(409, "Dokumen upah masih berstatus DRAFT dan tidak dapat dicetak resmi.")
241:             if status_norm == "VOID":
242:                 raise HTTPException(409, "Dokumen upah sudah berstatus VOID dan tidak dapat dicetak resmi.")
243: 
244:             slips = _build_upah_slips(detail)
245:             slip_type = slips[0].get("slip_type", "UPAH") if slips else "UPAH"
246: 
247:             def _render_cb(copy_no: int) -> RenderedDocument:
248:                 watermark = "COPY / REPRINT" if copy_no > 1 else ""
249:                 pdf_bytes = generate_payslip_pdf(
250:                     {"slips": slips, "watermark": watermark, "slip_type": slip_type}
251:                 )
252:                 return RenderedDocument(
253:                     content=pdf_bytes,
254:                     mime_type="application/pdf",
255:                     extension=".pdf",
256:                     renderer_version=RENDERER_VERSION,
257:                     watermark=watermark or None,
258:                 )
259: 
260:             rendered, audit = render_and_record_document(
261:                 c,
262:                 source_table="upah_header",
263:                 document_type="UPAH_SLIP",
264:                 document_kode=kode,
265:                 branch_id=branch_id,
266:                 printed_by=actor,
267:                 output_format=output_format,
268:                 metadata={"status": status_norm},
269:                 render_callback=_render_cb,
270:             )
271:             return Response(
272:                 content=rendered.content,
273:                 media_type=rendered.mime_type,
274:                 headers={
275:                     "Content-Disposition": f"attachment; filename=slip_upah_{kode}.pdf",
276:                     "X-Renderer-Version": rendered.renderer_version,
277:                     "X-Print-Copy-No": str(audit["copy_no"]),
278:                     "X-Print-Kind": audit["print_kind"],
279:                 },
280:             )
281:         except HTTPException:
282:             raise
283:         except LookupError as e:
284:             raise HTTPException(404, str(e))
285:         except Exception as e:
286:             raise HTTPException(500, f"Error PDF: {str(e)}")
```
