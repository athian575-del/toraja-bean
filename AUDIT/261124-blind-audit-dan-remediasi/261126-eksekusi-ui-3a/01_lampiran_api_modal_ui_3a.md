# Lampiran 1 — Isi Akhir Verbatim Klien API & Komponen `PdfPreviewModal.jsx` (UI-3A)

---

## 1. [client.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/client.js#L305-L470) (Baris 305–469)

```javascript
305: function _extractDownloadFilename(headers, defaultFilename) {
306:   let filename = defaultFilename;
307:   const cd = headers?.get?.('content-disposition');
308:   if (cd && cd.includes('filename=')) {
309:     const parts = cd.split('filename=');
310:     if (parts.length > 1) {
311:       filename = parts[1].split(';')[0].replace(/"/g, '').trim() || defaultFilename;
312:     }
313:   }
314:   return filename;
315: }
316: 
317: async function _assertBlobResponseOk(r, fallbackMsg = 'Gagal mengunduh file') {
318:   if (r.ok) return;
319:   const text = await r.text().catch(() => '');
320:   let d = {};
321:   try {
322:     d = text ? JSON.parse(text) : {};
323:   } catch {
324:     d = {};
325:   }
326:   const msg = d.detail;
327:   const errorMsg = Array.isArray(msg)
328:     ? msg.map((x) => x.msg || JSON.stringify(x)).join(', ')
329:     : (typeof msg === 'string'
330:       ? msg
331:       : (d.detail !== undefined
332:         ? JSON.stringify(msg)
333:         : (text && !text.includes('<html') ? text : '')));
334:   const err = new Error(errorMsg || `${fallbackMsg} (HTTP ${r.status})`);
335:   err.status = r.status;
336:   throw err;
337: }
338: 
339: export function saveBlobDownload(blob, filename = 'dokumen.pdf') {
340:   const blobUrl = URL.createObjectURL(blob);
341:   const a = document.createElement('a');
342:   a.href = blobUrl;
343:   a.download = filename;
344:   a.click();
345:   URL.revokeObjectURL(blobUrl);
346: }
347: 
348: async function saveDownloadResponse(r, defaultFilename) {
349:   await _assertBlobResponseOk(r, 'Gagal mengunduh file');
350:   const blob = await r.blob();
351:   const filename = _extractDownloadFilename(r.headers, defaultFilename);
352:   saveBlobDownload(blob, filename);
353: }
354: 
355: export async function fetchPdfBlob(path, defaultFilename = 'dokumen.pdf', isRetry = false) {
356:   const url = path.startsWith('/inv/') ? path : BASE + path;
357:   const opts = { credentials: 'include', headers: {} };
358:   const token = localStorage.getItem('gl_token');
359:   if (token) opts.headers['Authorization'] = 'Bearer ' + token;
360:   const deviceId = localStorage.getItem('coffeeco_device_id');
361:   if (deviceId) opts.headers['X-Device-Id'] = deviceId;
362: 
363:   let r;
364:   try {
365:     r = await fetch(url, opts);
366:   } catch (err) {
367:     throw new Error(
368:       'Koneksi ke server terputus (Network Error). Pastikan backend aktif.',
369:       { cause: err }
370:     );
371:   }
372: 
373:   if (r.status === 401 && shouldHandleOperational401(url)) {
374:     if (!isRetry) {
375:       try {
376:         await _performSilentRefresh();
377:         return await fetchPdfBlob(path, defaultFilename, true);
378:       } catch {
379:         EventBus.emit(EVENTS.REQUIRE_LOGIN);
380:         const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
381:         err.status = 401;
382:         err.requires_relogin = true;
383:         throw err;
384:       }
385:     }
386:     EventBus.emit(EVENTS.REQUIRE_LOGIN);
387:     const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
388:     err.status = 401;
389:     err.requires_relogin = true;
390:     throw err;
391:   }
392: 
393:   await _assertBlobResponseOk(r, 'Gagal memuat pratinjau PDF');
394:   const blob = await r.blob();
395:   if (!blob || blob.size === 0) {
396:     throw new Error('Server mengembalikan berkas PDF kosong.');
397:   }
398:   return {
399:     blob,
400:     filename: _extractDownloadFilename(r.headers, defaultFilename),
401:     contentType: r.headers.get('content-type') || blob.type || 'application/pdf',
402:   };
403: }
404: 
405: export async function downloadFile(path, defaultFilename = 'download.xlsx', isRetry = false) {
406:   const url = path.startsWith('/inv/') ? path : BASE + path;
407:   const opts = { credentials: 'include', headers: {} };
408:   const token = localStorage.getItem('gl_token');
409:   if (token) opts.headers['Authorization'] = 'Bearer ' + token;
410:   const r = await fetch(url, opts);
411: 
412:   if (r.status === 401 && shouldHandleOperational401(url)) {
413:     if (!isRetry) {
414:       try {
415:         await _performSilentRefresh();
416:         return await downloadFile(path, defaultFilename, true);
417:       } catch {
418:         EventBus.emit(EVENTS.REQUIRE_LOGIN);
419:         const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
420:         err.status = 401;
421:         err.requires_relogin = true;
422:         throw err;
423:       }
424:     }
425:     EventBus.emit(EVENTS.REQUIRE_LOGIN);
426:     const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
427:     err.status = 401;
428:     err.requires_relogin = true;
429:     throw err;
430:   }
431: 
432:   return saveDownloadResponse(r, defaultFilename);
433: }
434: 
435: export async function postDownloadFile(path, defaultFilename, headers = {}, isRetry = false) {
436:   const url = path.startsWith('/inv/') ? path : BASE + path;
437:   const reqHeaders = { ...headers };
438:   const token = localStorage.getItem('gl_token');
439:   if (token && !reqHeaders['Authorization']) {
440:     reqHeaders['Authorization'] = 'Bearer ' + token;
441:   }
442:   const r = await fetch(url, {
443:     method: 'POST',
444:     headers: reqHeaders,
445:     credentials: 'include',
446:   });
447: 
448:   if (r.status === 401 && shouldHandleOperational401(url)) {
449:     if (!isRetry) {
450:       try {
451:         await _performSilentRefresh();
452:         return await postDownloadFile(path, defaultFilename, headers, true);
453:       } catch {
454:         EventBus.emit(EVENTS.REQUIRE_LOGIN);
455:         const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
456:         err.status = 401;
457:         err.requires_relogin = true;
458:         throw err;
459:       }
460:     }
461:     EventBus.emit(EVENTS.REQUIRE_LOGIN);
462:     const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
463:     err.status = 401;
464:     err.requires_relogin = true;
465:     throw err;
466:   }
467: 
468:   return saveDownloadResponse(r, defaultFilename);
469: }
```

---

## 2. [reports.js](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/api/reports.js#L1-L249) (Utuh Baris 1–249)

```javascript
1: import { GET, downloadFile, fetchPdfBlob } from './client';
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
28: const buildLabaRugiPdfSpec = (params = {}) => {
29:   const q = mapParams(params);
30:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
31:   return {
32:     path: `/reports/pdf/profit-loss${q ? '?' + q : ''}`,
33:     filename: `laba-rugi-${period}.pdf`,
34:   };
35: };
36: 
37: export const downloadLabaRugiPdf = (params = {}) => {
38:   const { path, filename } = buildLabaRugiPdfSpec(params);
39:   return downloadFile(path, filename);
40: };
41: 
42: export const fetchLabaRugiPdfBlob = (params = {}) => {
43:   const { path, filename } = buildLabaRugiPdfSpec(params);
44:   return fetchPdfBlob(path, filename);
45: };
46: 
47: export const getNeraca = (params = {}) => {
48:   const q = mapParams(params);
49:   return GET(`/reports/neraca${q ? '?' + q : ''}`);
50: };
51: 
52: const buildNeracaPdfSpec = (params = {}) => {
53:   const q = mapParams(params);
54:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
55:   return {
56:     path: `/reports/pdf/balance-sheet${q ? '?' + q : ''}`,
57:     filename: `neraca-${period}.pdf`,
58:   };
59: };
60: 
61: export const downloadNeracaPdf = (params = {}) => {
62:   const { path, filename } = buildNeracaPdfSpec(params);
63:   return downloadFile(path, filename);
64: };
65: 
66: export const fetchNeracaPdfBlob = (params = {}) => {
67:   const { path, filename } = buildNeracaPdfSpec(params);
68:   return fetchPdfBlob(path, filename);
69: };
70: 
71: const buildTrialBalancePdfSpec = (params = {}) => {
72:   const q = mapParams(params);
73:   const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
74:   return {
75:     path: `/reports/pdf/trial-balance${q ? '?' + q : ''}`,
76:     filename: `trial-balance-${period}.pdf`,
77:   };
78: };
79: 
80: export const downloadTrialBalancePdf = (params = {}) => {
81:   const { path, filename } = buildTrialBalancePdfSpec(params);
82:   return downloadFile(path, filename);
83: };
84: 
85: export const fetchTrialBalancePdfBlob = (params = {}) => {
86:   const { path, filename } = buildTrialBalancePdfSpec(params);
87:   return fetchPdfBlob(path, filename);
88: };
89: 
90: export const getBukuBesar = (params = {}) => {
91:   const q = mapParams(params);
92:   return GET(`/reports/buku-besar${q ? '?' + q : ''}`);
93: };
94: 
95: const buildBukuBesarPdfSpec = (coaKode, year, month = null) => {
96:   const q = new URLSearchParams({ coa_kode: coaKode, year });
97:   if (month && String(month).trim()) q.append('month', String(month).trim());
98:   const period = month ? `${year}-${month}` : year;
99:   return {
100:     path: `/reports/pdf/general-ledger?${q.toString()}`,
101:     filename: `buku-besar-${coaKode}-${period}.pdf`,
102:   };
103: };
104: 
105: export const downloadBukuBesarPdf = (coaKode, year, month = null) => {
106:   const { path, filename } = buildBukuBesarPdfSpec(coaKode, year, month);
107:   return downloadFile(path, filename);
108: };
109: 
110: export const fetchBukuBesarPdfBlob = (coaKode, year, month = null) => {
111:   const { path, filename } = buildBukuBesarPdfSpec(coaKode, year, month);
112:   return fetchPdfBlob(path, filename);
113: };
114: 
115: export const getKartuPiutang = (params = {}) => {
116:   const q = mapParams(params);
117:   return GET(`/reports/kartu-piutang${q ? '?' + q : ''}`);
118: };
119: 
120: export const downloadKartuPiutangPdf = (customerKode, startDate, endDate) => {
121:   const q = new URLSearchParams({ customer_kode: customerKode, start_date: startDate, end_date: endDate });
122:   return downloadFile(`/reports/pdf/ar-card?${q.toString()}`, `kartu-piutang-${customerKode}.pdf`);
123: };
124: 
125: export const getKartuHutang = (params = {}) => {
126:   const q = mapParams(params);
127:   return GET(`/reports/kartu-hutang${q ? '?' + q : ''}`);
128: };
129: 
130: export const downloadKartuHutangPdf = (vendorKode, startDate, endDate) => {
131:   const q = new URLSearchParams({ vendor_kode: vendorKode, start_date: startDate, end_date: endDate });
132:   return downloadFile(`/reports/pdf/ap-card?${q.toString()}`, `kartu-hutang-${vendorKode}.pdf`);
133: };
134: 
135: export const getRekapPajak = (params = {}) => {
136:   const q = mapParams(params);
137:   return GET(`/reports/rekap-pajak${q ? '?' + q : ''}`);
138: };
139: 
140: export const getArusKas = (params = {}) => {
141:   const q = mapParams(params);
142:   return GET(`/reports/arus-kas${q ? '?' + q : ''}`);
143: };
144: 
145: export const downloadPayrollRekapGaji = (startDate, endDate) =>
146:   downloadFile(`/reports/pdf/payroll/gaji?start_date=${startDate}&end_date=${endDate}`, `rekap-gaji.pdf`);
147: 
148: export const downloadPayrollBpjs = (startDate, endDate) =>
149:   downloadFile(`/reports/pdf/payroll/bpjs?start_date=${startDate}&end_date=${endDate}`, `rekap-bpjs.pdf`);
150: 
151: export const downloadPayrollPph21 = (startDate, endDate) =>
152:   downloadFile(`/reports/pdf/payroll/pph21?start_date=${startDate}&end_date=${endDate}`, `rekap-pph21.pdf`);
153: 
154: export const downloadPayrollKasbon = (endDate) =>
155:   downloadFile(`/reports/pdf/payroll/kasbon?end_date=${encodeURIComponent(endDate)}`, `outstanding-kasbon.pdf`);
156: 
157: const buildMasterDataPdfSpec = (domain) => ({
158:   path: `/reports/pdf/master-data/${domain}`,
159:   filename: `${domain}-list.pdf`,
160: });
161: 
162: export const exportMasterDataPdf = (domain) => {
163:   const { path, filename } = buildMasterDataPdfSpec(domain);
164:   return downloadFile(path, filename);
165: };
166: 
167: export const fetchMasterDataPdfBlob = (domain) => {
168:   const { path, filename } = buildMasterDataPdfSpec(domain);
169:   return fetchPdfBlob(path, filename);
170: };
171: 
172: export const getProjectProfitability = (costCenter) =>
173:   GET(`/reports/project-profitability/${encodeURIComponent(costCenter)}`);
174: 
175: const buildProjectProfitabilityPdfSpec = (costCenter) => ({
176:   path: `/reports/project-profitability/${encodeURIComponent(costCenter)}/pdf`,
177:   filename: `Laba_Rugi_Proyek_${costCenter}.pdf`,
178: });
179: 
180: export const downloadProjectProfitabilityPdf = (costCenter) => {
181:   const { path, filename } = buildProjectProfitabilityPdfSpec(costCenter);
182:   return downloadFile(path, filename);
183: };
184: 
185: export const fetchProjectProfitabilityPdfBlob = (costCenter) => {
186:   const { path, filename } = buildProjectProfitabilityPdfSpec(costCenter);
187:   return fetchPdfBlob(path, filename);
188: };
189: 
190: export const getMaterialProcurementReport = (params = {}) => {
191:   const p = new URLSearchParams();
192:   Object.entries(params).forEach(([k, v]) => {
193:     if (v !== '' && v != null) p.append(k, v);
194:   });
195:   const qs = p.toString();
196:   return GET(`/reports/material-procurement${qs ? '?' + qs : ''}`);
197: };
198: 
199: export const downloadMaterialProcurementExcel = (params = {}) => {
200:   const p = new URLSearchParams();
201:   Object.entries(params).forEach(([k, v]) => {
202:     if (v !== '' && v != null) p.append(k, v);
203:   });
204:   const qs = p.toString();
205:   return downloadFile(`/reports/material-procurement/excel${qs ? '?' + qs : ''}`, `rekap_pengadaan_barang.xlsx`);
206: };
207: 
208: export const getPayrollTaxReport = (params = {}) => {
209:   const p = new URLSearchParams();
210:   Object.entries(params).forEach(([k, v]) => {
211:     if (v !== '' && v != null) p.append(k, v);
212:   });
213:   const qs = p.toString();
214:   return GET(`/payroll/reports/pajak${qs ? '?' + qs : ''}`);
215: };
216: 
217: export const downloadPayrollTaxCsv = (params = {}) => {
218:   const p = new URLSearchParams();
219:   Object.entries(params).forEach(([k, v]) => {
220:     if (v !== '' && v != null) p.append(k, v);
221:   });
222:   const qs = p.toString();
223:   const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
224:   return downloadFile(`/payroll/reports/pajak/export-csv${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.csv`);
225: };
226: 
227: export const downloadPayrollTaxPdf = (params = {}) => {
228:   const p = new URLSearchParams();
229:   Object.entries(params).forEach(([k, v]) => {
230:     if (v !== '' && v != null) p.append(k, v);
231:   });
232:   const qs = p.toString();
233:   const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
234:   return downloadFile(`/payroll/reports/pajak/pdf${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.pdf`);
235: };
236: 
237: export const downloadPayrollTaxExcel = (params = {}) => {
238:   const p = new URLSearchParams();
239:   Object.entries(params).forEach(([k, v]) => {
240:     if (v !== '' && v != null) p.append(k, v);
241:   });
242:   const qs = p.toString();
243:   const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
244:   return downloadFile(`/payroll/reports/pajak/export-excel${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.xlsx`);
245: };
```

---

## 3. [PdfPreviewModal.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/components/PdfPreviewModal.jsx) (Utuh Baris 1–208)

```jsx
1: import { useEffect, useRef, useState } from 'react';
2: import { Button, Modal } from './ui';
3: import { saveBlobDownload } from '../api/client';
4: import { useToast } from '../context/ToastContext';
5: 
6: export default function PdfPreviewModal({
7:   isOpen,
8:   onClose,
9:   title = 'Pratinjau Dokumen PDF',
10:   subtitle = '',
11:   loadPdf,
12:   allowFramePrint = true,
13:   infoNote = '',
14:   onOfficialDownload = null,
15:   downloadLabel = '⬇ Unduh PDF',
16:   downloadDisabled = false,
17:   downloadDisabledTitle = '',
18: }) {
19:   const { toast } = useToast();
20:   const iframeRef = useRef(null);
21:   const loadPdfRef = useRef(loadPdf);
22:   loadPdfRef.current = loadPdf;
23: 
24:   const [pdfState, setPdfState] = useState(null);
25:   const [loading, setLoading] = useState(false);
26:   const [error, setError] = useState('');
27:   const [downloading, setDownloading] = useState(false);
28:   const [reloadKey, setReloadKey] = useState(0);
29: 
30:   useEffect(() => {
31:     if (!isOpen) {
32:       setPdfState(null);
33:       setError('');
34:       setLoading(false);
35:       return undefined;
36:     }
37: 
38:     let cancelled = false;
39:     let activeUrl = null;
40:     setLoading(true);
41:     setError('');
42:     setPdfState(null);
43: 
44:     Promise.resolve()
45:       .then(() => loadPdfRef.current?.())
46:       .then((res) => {
47:         if (cancelled) return;
48:         if (!res?.blob) {
49:           throw new Error('Berkas PDF tidak tersedia untuk pratinjau.');
50:         }
51:         activeUrl = URL.createObjectURL(res.blob);
52:         setPdfState({
53:           blob: res.blob,
54:           blobUrl: activeUrl,
55:           filename: res.filename || 'dokumen.pdf',
56:         });
57:       })
58:       .catch((err) => {
59:         if (!cancelled) {
60:           setError(err?.message || 'Gagal memuat pratinjau PDF');
61:           setPdfState(null);
62:         }
63:       })
64:       .finally(() => {
65:         if (!cancelled) setLoading(false);
66:       });
67: 
68:     return () => {
69:       cancelled = true;
70:       if (activeUrl) {
71:         URL.revokeObjectURL(activeUrl);
72:       }
73:     };
74:   }, [isOpen, reloadKey]);
75: 
76:   const handleClose = () => {
77:     if (downloading) return;
78:     onClose?.();
79:   };
80: 
81:   const handleFramePrint = () => {
82:     try {
83:       const win = iframeRef.current?.contentWindow;
84:       if (!win) {
85:         throw new Error('Pratinjau PDF belum siap dicetak.');
86:       }
87:       win.focus();
88:       win.print();
89:     } catch {
90:       toast('Browser memblokir cetak langsung dari frame pratinjau. Gunakan ikon cetak pada viewer PDF atau Unduh PDF.', 'info');
91:     }
92:   };
93: 
94:   const handleDownload = async () => {
95:     if (downloadDisabled || downloading) return;
96:     if (onOfficialDownload) {
97:       setDownloading(true);
98:       try {
99:         await onOfficialDownload();
100:       } catch (err) {
101:         toast(err?.message || 'Gagal mengunduh PDF resmi', 'error');
102:       } finally {
103:         setDownloading(false);
104:       }
105:       return;
106:     }
107: 
108:     if (!pdfState?.blob) return;
109:     setDownloading(true);
110:     try {
111:       saveBlobDownload(pdfState.blob, pdfState.filename);
112:       toast(`Dokumen ${pdfState.filename} berhasil diunduh`, 'success');
113:     } catch (err) {
114:       toast(err?.message || 'Gagal mengunduh dokumen PDF', 'error');
115:     } finally {
116:       setDownloading(false);
117:     }
118:   };
119: 
120:   const isDownloadActionDisabled =
121:     downloading ||
122:     downloadDisabled ||
123:     (!onOfficialDownload && (loading || Boolean(error) || !pdfState?.blob));
124: 
125:   return (
126:     <Modal
127:       isOpen={isOpen}
128:       onClose={handleClose}
129:       title={title}
130:       size="full"
131:       fullHeight={true}
132:       closeOnBackdrop={false}
133:       closeOnEscape={!downloading}
134:       footer={
135:         <div className="flex flex-wrap w-full items-center justify-between gap-3">
136:           <div className="text-xs text-[var(--color-muted)] flex-1 min-w-[220px]">
137:             {infoNote || 'Pratinjau dokumen PDF di layar sebelum dicetak atau diunduh.'}
138:           </div>
139:           <div className="flex items-center gap-2">
140:             <Button variant="secondary" size="sm" onClick={handleClose} disabled={downloading}>
141:               Tutup
142:             </Button>
143:             {allowFramePrint && (
144:               <Button
145:                 variant="secondary"
146:                 size="sm"
147:                 onClick={handleFramePrint}
148:                 disabled={loading || Boolean(error) || !pdfState?.blobUrl}
149:               >
150:                 🖨️ Cetak
151:               </Button>
152:             )}
153:             <Button
154:               variant="primary"
155:               size="sm"
156:               loading={downloading}
157:               disabled={isDownloadActionDisabled}
158:               title={downloadDisabled ? downloadDisabledTitle : undefined}
159:               onClick={handleDownload}
160:             >
161:               {downloading ? '⏳ Memproses...' : downloadLabel}
162:             </Button>
163:           </div>
164:         </div>
165:       }
166:     >
167:       <div className="flex flex-col flex-1 min-h-0 h-full gap-3">
168:         {subtitle && (
169:           <div className="text-xs text-[var(--color-muted)] bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md px-3 py-2 flex items-center justify-between gap-2">
170:             <span>{subtitle}</span>
171:             {pdfState?.filename && (
172:               <span className="font-mono text-[11px] text-[var(--color-text)]">{pdfState.filename}</span>
173:             )}
174:           </div>
175:         )}
176: 
177:         {loading ? (
178:           <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-3 text-sm text-[var(--color-muted)] bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
179:             <svg className="w-8 h-8 animate-spin text-[var(--color-primary)]" fill="none" viewBox="0 0 24 24">
180:               <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
181:               <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
182:             </svg>
183:             <span>Menyiapkan pratinjau dokumen PDF...</span>
184:           </div>
185:         ) : error ? (
186:           <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-3 p-6 text-center bg-[var(--color-red-light)] border border-[var(--color-error)]/30 rounded-lg text-[var(--color-error)]">
187:             <p className="font-bold text-sm">Gagal Memuat Pratinjau PDF</p>
188:             <p className="text-xs max-w-lg">{error}</p>
189:             <Button variant="secondary" size="sm" onClick={() => setReloadKey((k) => k + 1)}>
190:               Muat Ulang
191:             </Button>
192:           </div>
193:         ) : pdfState?.blobUrl ? (
194:           <iframe
195:             ref={iframeRef}
196:             src={pdfState.blobUrl}
197:             title={title}
198:             className="w-full h-full flex-1 rounded-lg border border-[var(--color-border)] bg-white"
199:           />
200:         ) : (
201:           <div className="flex-1 min-h-0 flex items-center justify-center text-sm text-[var(--color-muted)] bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
202:             Dokumen PDF belum dimuat.
203:           </div>
204:         )}
205:       </div>
206:     </Modal>
207:   );
208: }
```
