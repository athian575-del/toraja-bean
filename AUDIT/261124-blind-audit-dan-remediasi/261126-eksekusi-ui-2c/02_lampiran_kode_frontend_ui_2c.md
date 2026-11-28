# LAMPIRAN 2 — KODE FRONTEND FINAL VERBATIM (EKSEKUSI UI-2C)

Dokumen ini memuat blok kode akhir secara **verbatim** dengan nomor baris eksak pada 5 berkas frontend yang diubah: `frontend-v2\src\api\journal.js`, `frontend-v2\src\api\cash.js`, `frontend-v2\src\pages\KasKeluarPage.jsx`, `frontend-v2\src\pages\JournalPage.jsx`, dan `frontend-v2\src\components\CashDocumentPreviewModal.jsx`.

---

## 1. `frontend-v2\src\api\journal.js` (Baris 20–27)

```javascript
20: export const getNextNumber = (modul, tanggal) => {
21:   let q = `/transactions/next-number?modul=${modul}`;
22:   if (tanggal) q += `&tanggal=${tanggal}`;
23:   return GET(q);
24: };
25: 
26: export const getSubledgerCoaRules = () => GET('/transactions/subledger-coa-rules');
27: 
```

---

## 2. `frontend-v2\src\api\cash.js` (Baris 22–29)

```javascript
22: export const getNextCashNumber = (modul, tanggal) => {
23:   let q = `/transactions/next-number?modul=${modul}`;
24:   if (tanggal) q += `&tanggal=${tanggal}`;
25:   return GET(q);
26: };
27: 
28: export const getSubledgerCoaRules = () => GET('/transactions/subledger-coa-rules');
29: 
```

---

## 3. `frontend-v2\src\pages\KasKeluarPage.jsx`

### 3.1 Import & State Vendor/Subledger Rules (Baris 4–18, 53–118)
```javascript
4: // [FULL FROZEN FILE]
5: import { useState, useEffect, useCallback, useMemo } from 'react';
6: import { Card, DataTable, Button, Modal } from '../components/ui';
7: import CoaSelect from '../components/CoaSelect';
8: import SearchableSelect from '../components/ui/SearchableSelect';
9: import CashDocumentPreviewModal from '../components/CashDocumentPreviewModal';
10: import { useToast } from '../context/ToastContext';
11: import { useDraft } from '../hooks/useDraft';
12: import {
13:   getCashTransactions, getCashTransaction, createCashTransaction,
14:   voidCash, precheckCash, getNextCashNumber,
15:   printCashDisbursement, getSubledgerCoaRules,
16: } from '../api/cash';
17: import { getVendors } from '../api/partner';
18: 
```

```javascript
53: const today = () => getLocalDateStr();
54: 
55: const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '', vendor_kode: '' });
56: 
57: export default function KasKeluarPage() {
58:   const { toast } = useToast();
59: 
60:   const [rows, setRows]         = useState([]);
61:   const [loading, setLoading]   = useState(true);
62:   const [fromDate, setFromDate] = useState('');
63:   const [toDate, setToDate]     = useState('');
64: 
65:   const [detailOpen, setDetailOpen]       = useState(false);
66:   const [detailData, setDetailData]       = useState(null);
67:   const [detailLoading, setDetailLoading] = useState(false);
68:   const [previewSheetOpen, setPreviewSheetOpen] = useState(false);
69:   const [printOpen, setPrintOpen] = useState(false);
70:   const [printLoading, setPrintLoading] = useState(false);
71: 
72:   const [createOpen, setCreateOpen] = useState(false);
73:   const [saving, setSaving]         = useState(false);
74:   const [nextNum, setNextNum]       = useState('');
75:   const [vendors, setVendors]       = useState([]);
76:   const [subledgerRules, setSubledgerRules] = useState(null);
77:   const [form, setForm] = useState({
78:     tanggal: today(), keterangan: '', cost_center: '',
79:     lines: [emptyLine(), emptyLine()],
80:   });
81: 
82:   const vendorCoaSet = useMemo(
83:     () => new Set(subledgerRules?.vendor_coa_kodes || []),
84:     [subledgerRules]
85:   );
86:   const akunUmVendorKode = subledgerRules?.akun_um_vendor_kode || '';
87: 
88:   useEffect(() => {
89:     getVendors()
90:       .then((res) => {
91:         const list = Array.isArray(res) ? res : (res?.data || []);
92:         setVendors(list.map((v) => ({ value: v.kode, label: `${v.kode} - ${v.nama}` })));
93:       })
94:       .catch((e) => toast(e?.message || 'Gagal memuat daftar vendor', 'error'));
95: 
96:     getSubledgerCoaRules()
97:       .then((res) => setSubledgerRules(res || { vendor_coa_kodes: [], akun_um_vendor_kode: '', akun_hutang_kode: '' }))
98:       .catch((e) => toast(e?.message || 'Gagal memuat aturan COA subledger vendor', 'error'));
99:   }, [toast]);
100: 
101:   // ── Draft Autosave (Phase 2)
102:   const {
103:     data: draftData,
104:     needsRestore,
105:     lastSavedAt,
106:     saveDraft,
107:     clearDraft,
108:     dismissRestore,
109:   } = useDraft('kas_keluar', 'create');
110: 
111:   useEffect(() => {
112:     if (!createOpen) return;
113:     const hasContent = form.keterangan || form.cost_center || form.lines.some(l => l.coa_kode || l.debit || l.kredit || l.vendor_kode);
114:     if (hasContent) {
115:       saveDraft(form);
116:     }
117:   }, [form, createOpen, saveDraft]);
```

### 3.2 `setLine`, Validasi `canSave`, & `handleSave` (Baris 191–284)
```javascript
191:   const setLine = (idx, field, val) =>
192:     setForm((prev) => {
193:       const nextLines = prev.lines.map((l, i) => {
194:         if (i !== idx) return l;
195:         const newLine = { ...l, [field]: val };
196:         // Task 3: Baris 0 adalah Sumber Kas/Bank (Kredit murni), Baris 1+ adalah Alokasi Beban (Debit murni)
197:         if (i === 0) {
198:           newLine.debit = '';
199:           newLine.vendor_kode = '';
200:         } else {
201:           newLine.kredit = '';
202:           if (field === 'coa_kode' && !vendorCoaSet.has(val)) {
203:             newLine.vendor_kode = '';
204:           }
205:         }
206:         return newLine;
207:       });
208: 
209:       // Auto-sync ergonomis: Kredit baris 0 otomatis mengikuti total Debit baris alokasi (idx > 0)
210:       if (idx > 0 && field === 'debit') {
211:         const sumDebit = nextLines.slice(1).reduce((s, l) => s + parseNum(l.debit), 0);
212:         if (sumDebit > 0) {
213:           nextLines[0].kredit = String(sumDebit);
214:         }
215:       }
216: 
217:       return { ...prev, lines: nextLines };
218:     });
219: 
220:   const addLine    = () => setForm((prev) => ({ ...prev, lines: [...prev.lines, emptyLine()] }));
221:   const removeLine = (idx) => setForm((prev) => {
222:     // Baris 0 (Sumber Kas/Bank) tidak boleh dihapus, minimal 2 baris total (1 sumber + 1 alokasi)
223:     if (idx === 0 || prev.lines.length <= 2) return prev;
224:     const nextLines = prev.lines.filter((_, i) => i !== idx);
225:     const sumDebit = nextLines.slice(1).reduce((s, l) => s + parseNum(l.debit), 0);
226:     if (sumDebit > 0) {
227:       nextLines[0].kredit = String(sumDebit);
228:     }
229:     return { ...prev, lines: nextLines };
230:   });
231: 
232:   const totalDebit  = form.lines.reduce((s, l) => s + parseNum(l.debit), 0);
233:   const totalKredit = form.lines.reduce((s, l) => s + parseNum(l.kredit), 0);
234:   const selisih     = Math.abs(totalDebit - totalKredit);
235:   const isBalanced  = totalDebit > 0 && totalKredit > 0 && selisih < 0.001;
236:   const allCoaFilled = form.lines.every((l) => l.coa_kode);
237:   const missingVendorIdx = form.lines.findIndex(
238:     (l, i) => i > 0 && (parseNum(l.debit) > 0 || parseNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode
239:   );
240:   const allVendorFilled = missingVendorIdx === -1;
241:   const canSave     = isBalanced && allCoaFilled && allVendorFilled && form.tanggal && !saving;
242: 
243:   const handleSave = async () => {
244:     if (!canSave) return;
245:     
246:     // Uji 1: Prevent negative nominal
247:     const hasNegative = form.lines.some(l => parseNum(l.debit) < 0 || parseNum(l.kredit) < 0);
248:     if (hasNegative) { toast('Nominal tidak boleh bernilai negatif (minus)', 'error'); return; }
249: 
250:     for (let i = 1; i < form.lines.length; i += 1) {
251:       const l = form.lines[i];
252:       if ((parseNum(l.debit) > 0 || parseNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode) {
253:         toast(`Baris ke-${i + 1} (COA ${l.coa_kode}): Wajib memilih Vendor.`, 'error');
254:         return;
255:       }
256:     }
257: 
258:     setSaving(true);
259:     try {
260:       const body = {
261:         tanggal: form.tanggal,
262:         modul: MODUL,
263:         keterangan: form.keterangan,
264:         cost_center: form.cost_center,
265:         lines: form.lines.map((l, idx) => ({
266:           coa_kode: l.coa_kode,
267:           debit: parseNum(l.debit),
268:           kredit: parseNum(l.kredit),
269:           keterangan: l.keterangan || '',
270:           vendor_kode: (idx > 0 && vendorCoaSet.has(l.coa_kode) && l.vendor_kode) ? l.vendor_kode : null,
271:         })),
272:       };
273:       const res = await createCashTransaction(body);
274:       await clearDraft();
275:       toast(`Kas Keluar ${res.no_dokumen} berhasil disimpan`, 'success');
276:       closeCreate();
277:       loadRows();
278:     } catch (e) {
279:       toast(e?.message || 'Gagal menyimpan', 'error');
280:     } finally {
281:       setSaving(false);
282:     }
283:   };
```

### 3.3 Restore Draft, Modal Detail, Footer Create, & Pemilih Vendor Kondisional (Baris 360–381, 453–470, 510–526, 586–614)
```javascript
360:             <Button
361:               variant="primary"
362:               size="sm"
363:               onClick={() => {
364:                 const restoredLines = (Array.isArray(draftData.lines) && draftData.lines.length >= 2
365:                   ? draftData.lines
366:                   : [emptyLine(), emptyLine()]
367:                 ).map((l) => ({ ...emptyLine(), ...l, vendor_kode: l.vendor_kode || '' }));
368:                 setForm({
369:                   tanggal: today(),
370:                   keterangan: '',
371:                   cost_center: '',
372:                   ...draftData,
373:                   lines: restoredLines,
374:                 });
375:                 setCreateOpen(true);
376:                 dismissRestore();
377:               }}
378:             >
379:               Lanjutkan
380:             </Button>
```

```javascript
453:                 <tbody>
454:                   {(detailData.lines || []).map((l, i) => (
455:                     <tr key={i} className="border-b border-[var(--color-border)]">
456:                       <td className="px-3 py-2 font-mono-num">{l.coa_kode}</td>
457:                       <td className="px-3 py-2">
458:                         <div>{l.coa_nama || '-'}</div>
459:                         {l.vendor_kode && (
460:                           <div className="mt-1 inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-medium bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800/40">
461:                             Vendor: {l.vendor_nama ? `${l.vendor_nama} (${l.vendor_kode})` : l.vendor_kode}
462:                           </div>
463:                         )}
464:                       </td>
465:                       <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.debit) > 0 ? formatRp(l.debit) : ''}</td>
466:                       <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.kredit) > 0 ? formatRp(l.kredit) : ''}</td>
467:                       <td className="px-3 py-2 text-[var(--color-muted)]">{l.keterangan || ''}</td>
468:                     </tr>
469:                   ))}
470:                 </tbody>
```

```javascript
510:             <div className="flex-1 text-sm bg-[var(--color-bg)] px-4 py-2 rounded-lg border border-[var(--color-border)] shadow-sm inline-flex items-center w-fit">
511:               <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mr-2">Debit:</span>
512:               <span className="font-mono-num font-bold text-[var(--color-blue-dark)] text-[15px]">{formatRp(totalDebit)}</span>
513:               <span className="mx-3 text-[var(--color-muted)] opacity-50">|</span>
514:               <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mr-2">Kredit:</span>
515:               <span className="font-mono-num font-bold text-[var(--color-blue-dark)] text-[15px]">{formatRp(totalKredit)}</span>
516:               {selisih > 0.01 && <span className="ml-3 text-[var(--color-red)] text-[11px] font-bold tracking-wider uppercase bg-[var(--color-red-light)] px-2 py-0.5 rounded-md">(Selisih: {formatRp(selisih)})</span>}
517:               {isBalanced && <span className="ml-3 text-[var(--color-green-dark)] bg-[var(--color-green-light)] px-2 py-0.5 rounded-md text-[11px] font-bold tracking-wider uppercase shadow-sm">✓ Balanced</span>}
518:               {!allVendorFilled && (
519:                 <span className="ml-3 text-[var(--color-red)] bg-[var(--color-red-light)] px-2 py-0.5 rounded-md text-[11px] font-semibold">
520:                   ⚠ Baris #{missingVendorIdx + 1}: Wajib pilih Vendor
521:                 </span>
522:               )}
523:             </div>
```

```javascript
586:                             <div className="flex-1 min-w-0">
587:                               <CoaSelect 
588:                                 value={line.coa_kode} 
589:                                 onChange={(v) => setLine(idx, 'coa_kode', v)}
590:                                 filterType={isSourceLine ? "CASH_BANK" : "CASH_OUT_ALLOCATION"}
591:                               />
592:                               {!isSourceLine && vendorCoaSet.has(line.coa_kode) && (
593:                                 <div className="mt-1.5 space-y-1">
594:                                   <div className="text-[11px] font-medium text-indigo-700 dark:text-indigo-300">
595:                                     {line.coa_kode === akunUmVendorKode
596:                                       ? 'Vendor (Wajib — DP Vendor terbaca di Pelunasan AP / POTONG_DP)'
597:                                       : 'Vendor (Wajib untuk akun subledger vendor)'}
598:                                   </div>
599:                                   <SearchableSelect
600:                                     options={vendors}
601:                                     value={line.vendor_kode || ''}
602:                                     onChange={(v) => setLine(idx, 'vendor_kode', v)}
603:                                     placeholder="-- Pilih Vendor --"
604:                                   />
605:                                   {parseNum(line.debit) > 0 && !line.vendor_kode && (
606:                                     <div className="text-[11px] font-medium text-[var(--color-red)]">
607:                                       Wajib memilih Vendor untuk baris ini.
608:                                     </div>
609:                                   )}
610:                                 </div>
611:                               )}
612:                             </div>
```

---

## 4. `frontend-v2\src\pages\JournalPage.jsx`

### 4.1 Import, `emptyLine`, State Vendor/Subledger Rules, & `useDraft` (Baris 4–17, 48–126)
```javascript
4: import { useState, useEffect, useCallback, useMemo } from 'react';
5: import { Card, DataTable, Button, Modal } from '../components/ui';
6: import CoaSelect from '../components/CoaSelect';
7: import SearchableSelect from '../components/ui/SearchableSelect';
8: import { useToast } from '../context/ToastContext';
9: import { useDraft } from '../hooks/useDraft';
10: import {
11:   getJournals, getJournal, createJournal,
12:   deleteJournal, precheckJournal, getNextNumber,
13:   previewJournalVoucher, printJournalVoucher, getSubledgerCoaRules
14: } from '../api/journal';
15: import { getProjects } from '../api/project';
16: import { getVendors } from '../api/partner';
```

```javascript
48: const today = () => getLocalDateStr();
49: 
50: const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '', cost_center: '', vendor_kode: '' });
51: 
52: // ─────────────────────────────────────────────
53: // MAIN PAGE
54: // ─────────────────────────────────────────────
55: export default function JournalPage() {
56:   const { toast } = useToast();
57: 
58:   // ── List state
59:   const [journals, setJournals] = useState([]);
60:   const [loading, setLoading] = useState(true);
61:   const [fromDate, setFromDate] = useState('');
62:   const [toDate, setToDate] = useState('');
63:   const [filterModul, setFilterModul] = useState('');
64:   const [projects, setProjects] = useState([]);
65:   const [vendors, setVendors] = useState([]);
66:   const [subledgerRules, setSubledgerRules] = useState(null);
67: 
68:   const vendorCoaSet = useMemo(
69:     () => new Set(subledgerRules?.vendor_coa_kodes || []),
70:     [subledgerRules]
71:   );
72:   const akunUmVendorKode = subledgerRules?.akun_um_vendor_kode || '';
73: 
74:   useEffect(() => {
75:     getProjects()
76:       .then((res) => setProjects(Array.isArray(res) ? res : (res?.data || [])))
77:       .catch(() => {});
78: 
79:     getVendors()
80:       .then((res) => {
81:         const list = Array.isArray(res) ? res : (res?.data || []);
82:         setVendors(list.map((v) => ({ value: v.kode, label: `${v.kode} - ${v.nama}` })));
83:       })
84:       .catch((e) => toast(e?.message || 'Gagal memuat daftar vendor', 'error'));
85: 
86:     getSubledgerCoaRules()
87:       .then((res) => setSubledgerRules(res || { vendor_coa_kodes: [], akun_um_vendor_kode: '', akun_hutang_kode: '' }))
88:       .catch((e) => toast(e?.message || 'Gagal memuat aturan COA subledger vendor', 'error'));
89:   }, [toast]);
```

```javascript
120:   useEffect(() => {
121:     if (!createOpen) return;
122:     const hasContent = form.keterangan || form.cost_center || form.lines.some(l => l.coa_kode || l.debit || l.kredit || l.cost_center || l.vendor_kode);
123:     if (hasContent) {
124:       saveDraft(form);
125:     }
126:   }, [form, createOpen, saveDraft]);
```

### 4.2 `setLine`, Validasi `canSave`, & `handleSave` (Baris 203–286)
```javascript
203:   const setLine = (idx, field, val) => {
204:     setForm((prev) => {
205:       const lines = prev.lines.map((l, i) => {
206:         if (i !== idx) return l;
207:         const nextLine = { ...l, [field]: val };
208:         if (field === 'coa_kode' && !vendorCoaSet.has(val)) {
209:           nextLine.vendor_kode = '';
210:         }
211:         return nextLine;
212:       });
213:       return { ...prev, lines };
214:     });
215:   };
216: 
217:   const addLine = () => setForm((prev) => ({ ...prev, lines: [...prev.lines, emptyLine()] }));
218: 
219:   const removeLine = (idx) => {
220:     setForm((prev) => {
221:       if (prev.lines.length <= 2) return prev;
222:       return { ...prev, lines: prev.lines.filter((_, i) => i !== idx) };
223:     });
224:   };
225: 
226:   const parseLineNum = (val) => {
227:     let s = String(val || 0).trim();
228:     if (s.includes(',')) {
229:       s = s.replace(/\./g, '').replace(',', '.');
230:     }
231:     return parseFloat(s) || 0;
232:   };
233: 
234:   const totalDebit  = form.lines.reduce((s, l) => s + parseLineNum(l.debit), 0);
235:   const totalKredit = form.lines.reduce((s, l) => s + parseLineNum(l.kredit), 0);
236:   const selisih     = Math.abs(totalDebit - totalKredit);
237:   const isBalanced  = totalDebit > 0 && totalKredit > 0 && selisih < 0.01;
238:   const allCoaFilled = form.lines.every((l) => l.coa_kode);
239:   const missingVendorIdx = form.lines.findIndex(
240:     (l) => (parseLineNum(l.debit) > 0 || parseLineNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode
241:   );
242:   const allVendorFilled = missingVendorIdx === -1;
243:   const canSave = isBalanced && allCoaFilled && allVendorFilled && form.tanggal && !saving;
244: 
245:   const handleSave = async () => {
246:     if (!canSave) return;
247:     
248:     // Uji 1: Prevent negative nominal
249:     const hasNegative = form.lines.some(l => parseLineNum(l.debit) < 0 || parseLineNum(l.kredit) < 0);
250:     if (hasNegative) { toast('Nominal tidak boleh bernilai negatif (minus)', 'error'); return; }
251: 
252:     for (let i = 0; i < form.lines.length; i += 1) {
253:       const l = form.lines[i];
254:       if ((parseLineNum(l.debit) > 0 || parseLineNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode) {
255:         toast(`Baris ke-${i + 1} (COA ${l.coa_kode}): Wajib memilih Vendor.`, 'error');
256:         return;
257:       }
258:     }
259: 
260:     setSaving(true);
261:     try {
262:       const body = {
263:         tanggal: form.tanggal,
264:         modul: 'JU',
265:         keterangan: form.keterangan,
266:         cost_center: form.cost_center || null,
267:         lines: form.lines.map((l) => ({
268:           coa_kode: l.coa_kode,
269:           debit: parseLineNum(l.debit),
270:           kredit: parseLineNum(l.kredit),
271:           keterangan: l.keterangan || '',
272:           cost_center: l.cost_center || null,
273:           vendor_kode: (vendorCoaSet.has(l.coa_kode) && l.vendor_kode) ? l.vendor_kode : null,
274:         })),
275:       };
276:       const res = await createJournal(body);
277:       await clearDraft();
278:       toast(`Jurnal ${res.no_dokumen} berhasil dibuat`, 'success');
279:       closeCreate();
280:       loadJournals();
281:     } catch (e) {
282:       toast(e?.message || 'Gagal menyimpan jurnal', 'error');
283:     } finally {
284:       setSaving(false);
285:     }
286:   };
```

### 4.3 Restore Draft, Modal Detail, Footer Create, & Pemilih Vendor Kondisional (Baris 448–469, 588–612, 652–671, 730–752)
```javascript
448:             <Button
449:               variant="primary"
450:               size="sm"
451:               onClick={() => {
452:                 const restoredLines = (Array.isArray(draftData.lines) && draftData.lines.length >= 2
453:                   ? draftData.lines
454:                   : [emptyLine(), emptyLine()]
455:                 ).map((l) => ({ ...emptyLine(), ...l, vendor_kode: l.vendor_kode || '' }));
456:                 setForm({
457:                   tanggal: today(),
458:                   keterangan: '',
459:                   cost_center: '',
460:                   ...draftData,
461:                   lines: restoredLines,
462:                 });
463:                 setCreateOpen(true);
464:                 dismissRestore();
465:               }}
466:             >
467:               Lanjutkan
468:             </Button>
```

```javascript
588:                 <tbody>
589:                   {(detailData.lines || []).map((l, i) => (
590:                     <tr key={i} className="border-b border-[var(--color-border)]">
591:                       <td className="px-3 py-2 font-mono-num">{l.coa_kode}</td>
592:                       <td className="px-3 py-2">
593:                         <div>{l.coa_nama || '-'}</div>
594:                         {l.vendor_kode && (
595:                           <div className="mt-1 inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-medium bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800/40">
596:                             Vendor: {l.vendor_nama ? `${l.vendor_nama} (${l.vendor_kode})` : l.vendor_kode}
597:                           </div>
598:                         )}
599:                       </td>
600:                       <td className="px-3 py-2">
```

```javascript
652:             <div className="flex-1 text-sm">
653:               <span className="text-[var(--color-muted)]">Debit: </span>
654:               <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatRp(totalDebit)}</span>
655:               <span className="mx-2 text-[var(--color-muted)]">|</span>
656:               <span className="text-[var(--color-muted)]">Kredit: </span>
657:               <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatRp(totalKredit)}</span>
658:               {selisih > 0.01 && (
659:                 <span className="ml-2 text-[var(--color-red)] text-xs font-semibold">
660:                   (Selisih: {formatRp(selisih)})
661:                 </span>
662:               )}
663:               {isBalanced && (
664:                 <span className="ml-2 text-[var(--color-green-dark)] bg-[var(--color-green-light)] px-2 py-0.5 rounded text-xs font-semibold">✓ Balanced</span>
665:               )}
666:               {!allVendorFilled && (
667:                 <span className="ml-2 text-[var(--color-red)] bg-[var(--color-red-light)] px-2 py-0.5 rounded text-xs font-semibold">
668:                   ⚠ Baris #{missingVendorIdx + 1}: Wajib pilih Vendor
669:                 </span>
670:               )}
671:             </div>
```

```javascript
730:                       <td className="px-2 py-1.5">
731:                         <CoaSelect value={line.coa_kode} onChange={(v) => setLine(idx, 'coa_kode', v)} />
732:                         {vendorCoaSet.has(line.coa_kode) && (
733:                           <div className="mt-1.5 space-y-1">
734:                             <div className="text-[11px] font-medium text-indigo-700 dark:text-indigo-300">
735:                               {line.coa_kode === akunUmVendorKode
736:                                 ? 'Vendor (Wajib — saldo DP Vendor terbaca di Pelunasan AP / POTONG_DP)'
737:                                 : 'Vendor (Wajib untuk akun subledger vendor)'}
738:                             </div>
739:                             <SearchableSelect
740:                               options={vendors}
741:                               value={line.vendor_kode || ''}
742:                               onChange={(v) => setLine(idx, 'vendor_kode', v)}
743:                               placeholder="-- Pilih Vendor --"
744:                             />
745:                             {(parseLineNum(line.debit) > 0 || parseLineNum(line.kredit) > 0) && !line.vendor_kode && (
746:                               <div className="text-[11px] font-medium text-[var(--color-red)]">
747:                                 Wajib memilih Vendor untuk baris ini.
748:                               </div>
749:                             )}
750:                           </div>
751:                         )}
752:                       </td>
```

---

## 5. `frontend-v2\src\components\CashDocumentPreviewModal.jsx` (Baris 174–193)

```javascript
174:                     {lines.map((l, i) => (
175:                       <tr key={i} className="hover:bg-gray-50/50">
176:                         <td className="px-2.5 py-1 font-mono font-medium">{l.coa_kode}</td>
177:                         <td className="px-2.5 py-1">
178:                           <div>{l.coa_nama || '-'}</div>
179:                           {l.vendor_kode && (
180:                             <div className="text-[10px] text-gray-500">
181:                               Vendor: {l.vendor_nama ? `${l.vendor_nama} (${l.vendor_kode})` : l.vendor_kode}
182:                             </div>
183:                           )}
184:                         </td>
185:                         <td className="px-2.5 py-1 text-gray-600">{l.keterangan || '-'}</td>
186:                         <td className="px-2.5 py-1 text-right font-mono font-medium">
187:                           {parseFloat(l.debit) > 0 ? formatRp(l.debit) : '-'}
188:                         </td>
189:                         <td className="px-2.5 py-1 text-right font-mono font-medium">
190:                           {parseFloat(l.kredit) > 0 ? formatRp(l.kredit) : '-'}
191:                         </td>
192:                       </tr>
193:                     ))}
```
