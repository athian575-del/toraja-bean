# LAMPIRAN 02 — KODE AKHIR VERBATIM: `PurchaseOrdersPage.jsx` & `PurchaseInvoicesPage.jsx` (UI-1C)

Semua kutipan di bawah ini diambil verbatim dari berkas produksi akhir dengan nomor baris eksak.

---

## 1. `frontend-v2/src/pages/PurchaseOrdersPage.jsx`

### 1.1 Imports, `emptyLine`, & State RAB (baris 27–32 & 89–107)

```jsx
27: import { getVendors, getPaymentTerms } from '../api/partner';
28: import { getProjects } from '../api/project';
29: import { getInventoryItems } from '../api/inventory';
30: import { getRabProjects, getApprovedRabComponentsByCostCenter } from '../api/rab';
31: import CoaSelect from '../components/CoaSelect';
```

```jsx
89: const emptyLine = () => ({
90:   keterangan: '',
91:   qty: '1',
92:   satuan: '',
93:   harga: '',
94:   inv_item_kode: '',
95:   coa_kode: '',
96:   rab_komponen_kode: '',
97:   rab_ref_meta: '',
98: });
99: 
100: export default function PurchaseOrdersPage() {
101:   const { toast } = useToast();
102:   const [projects, setProjects]         = useState([]);
103:   const [rabProjects, setRabProjects]   = useState([]);
104:   const [rabComponentsByCc, setRabComponentsByCc] = useState({});
105:   const rabFetchInFlightRef             = useRef(new Set());
106:   const [vendors, setVendors]           = useState([]);
```

### 1.2 Load Master RAB, `ensureRabComponentsForCc`, & `useEffect` (baris 216–259)

```jsx
216:   // Load project, vendor, payment terms, and inventory item references once on mount
217:   useEffect(() => {
218:     getProjects()
219:       .then(res => setProjects(Array.isArray(res) ? res : (res.data || [])))
220:       .catch(console.error);
221:     getRabProjects()
222:       .then(res => setRabProjects(Array.isArray(res) ? res : (res?.data || [])))
223:       .catch(() => {});
224:     getVendors({ limit: 100 })
225:       .then(res => {
226:         const all = Array.isArray(res) ? res : (res.data || []);
227:         setVendors(all);
228:         all.forEach(v => vendorMapRef.current.set(v.kode, v));
229:       })
230:       .catch(console.error);
231:     getPaymentTerms()
232:       .then(res => setPaymentTerms(Array.isArray(res) ? res : (res.data || [])))
233:       .catch(console.error);
234:     getInventoryItems({ limit: 100 })
235:       .then(res => {
236:         const all = Array.isArray(res) ? res : (res.data || []);
237:         setItems(all);
238:         all.forEach(it => itemMapRef.current.set(it.kode, it));
239:       })
240:       .catch(console.error);
241:   }, []);
242: 
243:   const ensureRabComponentsForCc = useCallback(async (ccKode) => {
244:     if (!ccKode || rabProjects.length === 0) return;
245:     if (rabComponentsByCc[ccKode] !== undefined || rabFetchInFlightRef.current.has(ccKode)) return;
246:     rabFetchInFlightRef.current.add(ccKode);
247:     try {
248:       const comps = await getApprovedRabComponentsByCostCenter(ccKode, rabProjects);
249:       setRabComponentsByCc(prev => ({ ...prev, [ccKode]: comps }));
250:     } finally {
251:       rabFetchInFlightRef.current.delete(ccKode);
252:     }
253:   }, [rabProjects, rabComponentsByCc]);
254: 
255:   useEffect(() => {
256:     if (createOpen && form.cost_center && rabProjects.length > 0 && rabComponentsByCc[form.cost_center] === undefined) {
257:       ensureRabComponentsForCc(form.cost_center);
258:     }
259:   }, [createOpen, form.cost_center, rabProjects, rabComponentsByCc, ensureRabComponentsForCc]);
```

### 1.3 `openCreate` & `handleSave` (baris 423–434 & 532–543)

```jsx
423:         lines: (existing.lines || []).map(l => ({
424:           keterangan: l.keterangan || '',
425:           qty: l.qty != null ? String(l.qty) : '1',
426:           satuan: l.satuan || '',
427:           // [SEN-EDIT-FIX] konversi sen->rupiah saat edit form PO
428:           harga: l.harga != null ? String(l.harga / 100) : '',
429:           inv_item_kode: l.inv_item_kode || '',
430:           coa_kode: l.coa_kode || '',
431:           rab_komponen_kode: l.rab_komponen_kode || '',
432:           rab_ref_meta: l.rab_ref_meta || ''
433:         }))
434:       });
```

```jsx
532:         lines: form.lines.map((l) => ({
533:           keterangan: l.keterangan || '',
534:           harga: parseFloat(l.harga) || 0,
535:           coa_kode: l.coa_kode || null,
536:           inv_item_kode: l.inv_item_kode || null,
537:           qty: parseFloat(l.qty) || 0,
538:           satuan: l.satuan || '',
539:           cost_center: form.cost_center || null,
540:           rab_komponen_kode: form.cost_center ? (l.rab_komponen_kode || null) : null,
541:           rab_ref_meta: form.cost_center && l.rab_komponen_kode ? (l.rab_ref_meta || '') : '',
542:         })),
543:       };
```

### 1.4 Modal Detail PO (baris 885–905)

```jsx
885:                     <tr key={i} className="hover:bg-[var(--color-bg-hover)]">
886:                       <td className="px-4 py-2.5 text-[var(--color-muted)] font-mono text-xs">{i + 1}</td>
887:                       <td className="px-4 py-2.5">
888:                         {l.inv_item_kode && (
889:                           <span className="inline-block text-xs font-mono font-medium text-[var(--color-primary)] mr-2">
890:                             [{l.inv_item_kode}]
891:                           </span>
892:                         )}
893:                         <span className="font-medium text-[var(--color-text)]">{l.keterangan}</span>
894:                         {l.coa_kode && (
895:                           <span className="block text-xs font-mono text-[var(--color-muted)] mt-0.5">
896:                             COA: {l.coa_kode}
897:                           </span>
898:                         )}
899:                         {l.rab_komponen_kode && (
900:                           <span className="inline-flex items-center gap-1 mt-1 px-2 py-0.5 rounded text-[11px] font-mono bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
901:                             RAB: {l.rab_komponen_kode}{l.rab_ref_meta ? ` — ${l.rab_ref_meta}` : ''}
902:                           </span>
903:                         )}
904:                       </td>
```

### 1.5 Reset `cost_center` & Tabel Baris Form PO (baris 1103–1125 & 1166–1255)

```jsx
1103:               <div className="md:col-span-6">
1104:                 <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
1105:                   Proyek / Cost Center
1106:                 </label>
1107:                 <SearchableSelect
1108:                   options={[
1109:                     { value: '', label: '(Bukan Proyek / Umum)' },
1110:                     ...projects.map(p => ({ value: p.kode, label: `${p.kode} - ${p.nama}` }))
1111:                   ]}
1112:                   value={form.cost_center}
1113:                   onChange={(v) => {
1114:                     const nextCc = v || '';
1115:                     setForm(prev => ({
1116:                       ...prev,
1117:                       cost_center: nextCc,
1118:                       lines: prev.lines.map(l => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
1119:                     }));
1120:                     if (nextCc) ensureRabComponentsForCc(nextCc);
1121:                   }}
1122:                   placeholder="Pilih proyek..."
1123:                   className="text-sm"
1124:                 />
1125:               </div>
```

```jsx
1166:             <div className="max-h-[50vh] min-h-[200px] overflow-y-auto overflow-x-auto">
1167:               {(() => {
1168:                 const rabOptions = form.cost_center ? (rabComponentsByCc[form.cost_center] || []) : [];
1169:                 const showRabCol = Boolean(form.cost_center && rabOptions.length > 0);
1170:                 return (
1171:               <table className="min-w-full divide-y divide-[var(--color-border)] text-sm">
1172:                 <thead className="bg-[var(--color-bg-alt)] sticky top-0 z-10 text-xs font-medium text-[var(--color-muted)]">
1173:                   <tr>
1174:                     <th className="px-3 py-2 text-left w-10">#</th>
1175:                     <th className="px-3 py-2 text-left w-56">Item Master (Opsional)</th>
1176:                     <th className="px-3 py-2 text-left min-w-[200px]">Deskripsi / Rincian Pekerjaan *</th>
1177:                     <th className="px-3 py-2 text-left w-44">Akun Beban (COA)</th>
1178:                     {showRabCol && (
1179:                       <th className="px-3 py-2 text-left w-56">Komponen RAB (Opsional)</th>
1180:                     )}
1181:                     <th className="px-3 py-2 text-right w-24">Qty *</th>
1182:                     <th className="px-3 py-2 text-left w-32">Satuan</th>
1183:                     <th className="px-3 py-2 text-right w-36">Harga Satuan (Rp) *</th>
1184:                     <th className="px-3 py-2 text-right w-36">Subtotal (Rp)</th>
1185:                     <th className="px-3 py-2 text-center w-10"></th>
1186:                   </tr>
1187:                 </thead>
1188:                 <tbody className="divide-y divide-[var(--color-border)]">
1189:                   {form.lines.map((line, idx) => {
1190:                     const rowSubtotal = (parseFloat(line.qty) || 0) * (parseFloat(line.harga) || 0);
1191:                     return (
1192:                       <tr key={idx} className="hover:bg-[var(--color-bg-hover)] transition-colors">
1193:                         <td className="px-3 py-2.5 text-xs text-[var(--color-muted)] font-mono align-top pt-3">
1194:                           {idx + 1}
1195:                         </td>
1196:                         <td className="px-3 py-2 align-top">
1197:                           <AsyncSearchableSelect
1198:                             fetchOptions={fetchItemOptions}
1199:                             defaultOptions={itemOptions}
1200:                             value={line.inv_item_kode}
1201:                             onChange={(val) => handleItemSelect(idx, val)}
1202:                             placeholder="Pilih item..."
1203:                             className="text-xs"
1204:                           />
1205:                         </td>
1206:                         <td className="px-3 py-2 align-top">
1207:                           <input
1208:                             type="text"
1209:                             value={line.keterangan}
1210:                             onChange={e => setLine(idx, 'keterangan', e.target.value)}
1211:                             className={inputClass}
1212:                             placeholder="Deskripsi barang atau spesifikasi jasa..."
1213:                           />
1214:                         </td>
1215:                         <td className="px-3 py-2 align-top">
1216:                           <CoaSelect
1217:                             value={line.coa_kode}
1218:                             onChange={(v) => setLine(idx, 'coa_kode', v)}
1219:                             filterType="PURCHASE"
1220:                             className="text-xs"
1221:                           />
1222:                         </td>
1223:                         {showRabCol && (
1224:                           <td className="px-3 py-2 align-top">
1225:                             <select
1226:                               value={line.rab_komponen_kode || ''}
1227:                               onChange={(e) => {
1228:                                 const val = e.target.value;
1229:                                 const rk = rabOptions.find(item => item.kode === val);
1230:                                 setForm(prev => ({
1231:                                   ...prev,
1232:                                   lines: prev.lines.map((rowLine, i) =>
1233:                                     i === idx
1234:                                       ? {
1235:                                           ...rowLine,
1236:                                           rab_komponen_kode: val,
1237:                                           rab_ref_meta: rk ? `${rk.uraian} (${rk.tipe})` : '',
1238:                                         }
1239:                                       : rowLine
1240:                                   ),
1241:                                 }));
1242:                               }}
1243:                               className={`${inputClass} text-xs`}
1244:                               title="Komponen RAB APPROVED (opsional)"
1245:                             >
1246:                               <option value="">-- Tanpa Tautan RAB --</option>
1247:                               {rabOptions.map(rk => (
1248:                                 <option key={rk.kode} value={rk.kode}>
1249:                                   {rk.kode} — {rk.uraian} ({rk.tipe})
1250:                                 </option>
1251:                               ))}
1252:                             </select>
1253:                           </td>
1254:                         )}
```

---

## 2. `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`

### 2.1 Imports, `emptyLine`, & State RAB/PO Prefill (baris 15–23 & 80–96)

```jsx
15: import { getBankStatements } from '../api/bank';
16: import { getVendors, getPaymentTerms } from '../api/partner';
17: import { getPurchaseOrders, getPurchaseOrder } from '../api/purchase_order';
18: import { getProjects } from '../api/project';
19: import { getInventoryItems, getInventoryLocations } from '../api/inventory';
20: import { getRabProjects, getApprovedRabComponentsByCostCenter } from '../api/rab';
21: import { getSettings } from '../api/settings';
22: import { useAppContext } from '../context/AppContext';
23: import { TX } from '../api/enums';
```

```jsx
80: const emptyLine = () => ({ deskripsi: '', jumlah: '1', satuan: '', harga_satuan: '', inv_item_kode: '', item_jenis: '', coa_kode: '', rab_komponen_kode: '', rab_ref_meta: '' });
81: 
82: export default function PurchaseInvoicesPage() {
83:   const { toast } = useToast();
84:   const { settings: appSettings } = useAppContext();
85:   const [settings, setSettings] = useState(null);
86:   const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
87:   const [taxRates, setTaxRates] = useState([]);
88:   const [projects, setProjects] = useState([]);
89:   const [rabProjects, setRabProjects] = useState([]);
90:   const [rabComponentsByCc, setRabComponentsByCc] = useState({});
91:   const rabFetchInFlightRef = useRef(new Set());
92:   const [poPrefillLoading, setPoPrefillLoading] = useState(false);
93:   const [locations, setLocations] = useState([]);
```

### 2.2 `openCreate`, `ensureRabComponentsForCc`, `useEffect`, & `handlePoSelect` (baris 275–372)

```jsx
275:     getTaxRates().then(res => setTaxRates(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
276:     getProjects().then(res => setProjects(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
277:     getRabProjects().then(res => setRabProjects(Array.isArray(res) ? res : (res?.data || []))).catch(() => {});
278:     getSettings()
279:       .then((res) => {
280:         const st = res || {};
281:         setSettings(st);
282:         if (String(st?.inv_enabled ?? '0').trim() === '1') {
283:           getInventoryLocations().then(r => setLocations(Array.isArray(r) ? r : (r.data || []))).catch(console.error);
284:         } else {
285:           setLocations([]);
286:         }
287:       })
288:       .catch(console.error);
289:     getPaymentTerms().then(res => setPaymentTerms(Array.isArray(res) ? res : (res?.data || []))).catch(console.error);
290:     getPurchaseOrders().then(res => setPurchaseOrders(Array.isArray(res) ? res : (res?.data || []))).catch(console.error);
291:     getVendors({ limit: 100 }).then(res => {
292:       const all = Array.isArray(res) ? res : (res?.data || []);
293:       all.forEach(v => vendorMapRef.current.set(v.kode, v));
294:     }).catch(console.error);
295:   };
296: 
297:   const ensureRabComponentsForCc = useCallback(async (ccKode) => {
298:     if (!ccKode || rabProjects.length === 0) return;
299:     if (rabComponentsByCc[ccKode] !== undefined || rabFetchInFlightRef.current.has(ccKode)) return;
300:     rabFetchInFlightRef.current.add(ccKode);
301:     try {
302:       const comps = await getApprovedRabComponentsByCostCenter(ccKode, rabProjects);
303:       setRabComponentsByCc((prev) => ({ ...prev, [ccKode]: comps }));
304:     } finally {
305:       rabFetchInFlightRef.current.delete(ccKode);
306:     }
307:   }, [rabProjects, rabComponentsByCc]);
308: 
309:   useEffect(() => {
310:     if (createOpen && form.cost_center && rabProjects.length > 0 && rabComponentsByCc[form.cost_center] === undefined) {
311:       ensureRabComponentsForCc(form.cost_center);
312:     }
313:   }, [createOpen, form.cost_center, rabProjects, rabComponentsByCc, ensureRabComponentsForCc]);
314: 
315:   const handlePoSelect = async (poKode) => {
316:     if (!poKode) {
317:       setForm((p) => ({ ...p, po_kode: '' }));
318:       return;
319:     }
320:     setPoPrefillLoading(true);
321:     setForm((p) => ({ ...p, po_kode: poKode }));
322:     try {
323:       const poDetail = await getPurchaseOrder(poKode);
324:       const invRes = await getInventoryItems();
325:       const allInv = Array.isArray(invRes) ? invRes : (invRes?.data || []);
326:       const invMap = new Map(allInv.map((it) => [it.kode, it]));
327: 
328:       const mappedLines = (poDetail?.lines || []).map((l) => {
329:         const matchedItem = l.inv_item_kode ? invMap.get(l.inv_item_kode) : null;
330:         return {
331:           inv_item_kode: l.inv_item_kode || '',
332:           item_jenis: matchedItem?.jenis || '',
333:           deskripsi: l.keterangan || matchedItem?.nama || '',
334:           jumlah: l.qty != null ? String(l.qty) : '1',
335:           satuan: l.satuan || matchedItem?.satuan_terkecil || matchedItem?.satuan || '',
336:           harga_satuan: l.harga != null ? String(l.harga / 100) : '',
337:           coa_kode: '',
338:           rab_komponen_kode: l.rab_komponen_kode || '',
339:           rab_ref_meta: l.rab_ref_meta || '',
340:         };
341:       });
342: 
343:       const nextCc = poDetail?.cost_center || '';
344:       const siteLoc = (nextCc && invEnabled)
345:         ? (locations.find((l) => l.jenis_lokasi === 'GUDANG_PROYEK' || l.nama?.toLowerCase().includes('site'))?.kode || locations[0]?.kode || '')
346:         : '';
347: 
348:       setForm((prev) => ({
349:         ...prev,
350:         po_kode: poKode,
351:         vendor_kode: poDetail?.vendor_kode || prev.vendor_kode,
352:         cost_center: nextCc || prev.cost_center,
353:         location_kode: nextCc ? siteLoc : prev.location_kode,
354:         keterangan: prev.keterangan || poDetail?.keterangan || '',
355:         lines: mappedLines.length ? mappedLines : prev.lines,
356:       }));
357: 
358:       if (poDetail?.vendor_kode) {
359:         const vObj = vendorMapRef.current.get(poDetail.vendor_kode);
360:         if (vObj) setSelectedVendor(vObj);
361:       }
362:       if (nextCc) {
363:         ensureRabComponentsForCc(nextCc);
364:       }
365:       toast(`Detail PO ${poKode} dimuat (${mappedLines.length} baris)`, 'info');
366:     } catch (e) {
367:       toast(e?.message || 'Gagal memuat detail PO', 'error');
368:     } finally {
369:       setPoPrefillLoading(false);
370:     }
371:   };
```

### 2.3 `handleSave` (`linesPayload`) (baris 556–574)

```jsx
556:       const linesPayload = form.lines.map((l) => {
557:         // BUG-002 fix: Hitung nominal dengan guard NaN agar tidak ada zero-value lines lolos
558:         const qty = parseFloat(l.jumlah) || 0;
559:         const hargaSat = parseFloat(l.harga_satuan) || 0;
560:         const nominal = qty * hargaSat;
561:         return {
562:           keterangan: l.deskripsi || '',          // UI 'deskripsi' → backend 'keterangan'
563:           nominal,                                   // Rupiah Decimal — backend to_sen() via Pydantic
564:           coa_kode: '',                         // Otomatis diselesaikan oleh backend dari inv_categories.coa_hpp_kode
565:           taxes: activeTaxes,
566:           inv_item_kode: l.inv_item_kode,
567:           qty,
568:           satuan: l.satuan || '',
569:           lot_id: l.lot_id || null,
570:           rab_komponen_kode: form.cost_center ? (l.rab_komponen_kode || null) : null,
571:           rab_ref_meta: form.cost_center && l.rab_komponen_kode ? (l.rab_ref_meta || '') : '',
572:         };
573:       });
```

### 2.4 Modal Detail Faktur (baris 877–915)

```jsx
877:               <div><span className="text-[var(--color-muted)]">Sisa Hutang</span><div className="font-mono-num font-bold text-[var(--color-red)]">{formatRp(detailData.sisa_hutang)}</div></div>
878:               {detailData.po_kode && (
879:                 <div><span className="text-[var(--color-muted)]">Referensi PO</span><div className="font-mono-num font-medium">{detailData.po_kode}</div></div>
880:               )}
881:             </div>
...
900:                       <tr key={i} className="border-b border-[var(--color-border)]">
901:                         <td className="px-3 py-2">
902:                           <div className="font-medium text-[var(--color-fg)]">{l.inv_item_kode || '(Non-Inventori)'}</div>
903:                           <div className="text-xs text-[var(--color-muted)]">{l.keterangan}</div>
904:                           {l.rab_komponen_kode && (
905:                             <span className="inline-flex items-center gap-1 mt-1 px-2 py-0.5 rounded text-[11px] font-mono bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
906:                               RAB: {l.rab_komponen_kode}{l.rab_ref_meta ? ` — ${l.rab_ref_meta}` : ''}
907:                             </span>
908:                           )}
909:                           {lDiskon > 0 && (
910:                             <div className="text-xs text-[var(--color-red)] font-mono-num">
911:                               Diskon: -{formatRp(lDiskon)} | Netto: {formatRp(lNominal - lDiskon)}
912:                             </div>
913:                           )}
914:                         </td>
```

### 2.5 Reset Proyek/Gudang, Dropdown PO Terfilter, & Tabel Baris Form Faktur (baris 1334–1440 & 1703–1787)

```jsx
1334:                       {form.cost_center && (
1335:                         <button
1336:                           type="button"
1337:                           onClick={() => setForm((p) => ({
1338:                             ...p,
1339:                             cost_center: '',
1340:                             location_kode: '',
1341:                             lines: p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
1342:                           }))}
1343:                           className="text-[10px] text-[var(--color-red)] hover:underline font-semibold"
1344:                         >
1345:                           ✕ Batal Proyek
1346:                         </button>
1347:                       )}
1348:                     </div>
1349:                     <select
1350:                       className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${invEnabled && form.location_kode && !form.cost_center ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
1351:                       value={form.cost_center}
1352:                       disabled={invEnabled && Boolean(form.location_kode && !form.cost_center)}
1353:                       onChange={(e) => {
1354:                         const pVal = e.target.value;
1355:                         if (pVal) {
1356:                           const siteLoc = invEnabled
1357:                             ? (locations.find((l) => l.jenis_lokasi === 'GUDANG_PROYEK' || l.nama?.toLowerCase().includes('site'))?.kode || locations[0]?.kode || '')
1358:                             : '';
1359:                           setForm((p) => ({
1360:                             ...p,
1361:                             cost_center: pVal,
1362:                             location_kode: siteLoc,
1363:                             lines: p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
1364:                           }));
1365:                           ensureRabComponentsForCc(pVal);
1366:                         } else {
1367:                           setForm((p) => ({
1368:                             ...p,
1369:                             cost_center: '',
1370:                             location_kode: '',
1371:                             lines: p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' })),
1372:                           }));
1373:                         }
1374:                       }}
1375:                     >
```

```jsx
1401:                         onChange={(e) => {
1402:                           const locVal = e.target.value;
1403:                           setForm((p) => ({
1404:                             ...p,
1405:                             location_kode: locVal,
1406:                             cost_center: locVal ? '' : p.cost_center,
1407:                             lines: locVal
1408:                               ? p.lines.map((l) => ({ ...l, rab_komponen_kode: '', rab_ref_meta: '' }))
1409:                               : p.lines,
1410:                           }));
1411:                         }}
```

```jsx
1421:                   <div className="col-span-12 sm:col-span-8 lg:col-span-3">
1422:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1423:                       Tautan Purchase Order (PO)
1424:                     </label>
1425:                     <select
1426:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1427:                       value={form.po_kode}
1428:                       disabled={poPrefillLoading}
1429:                       onChange={(e) => handlePoSelect(e.target.value)}
1430:                     >
1431:                       <option value="">{poPrefillLoading ? 'Memuat detail PO...' : '-- Tanpa PO (Langsung) --'}</option>
1432:                       {purchaseOrders
1433:                         .filter((po) => !['VOID', 'CLOSED'].includes(String(po.status || '').toUpperCase()) && (!form.vendor_kode || po.vendor_kode === form.vendor_kode))
1434:                         .map((po) => (
1435:                           <option key={po.kode} value={po.kode}>
1436:                             {po.kode} - {po.vendor_nama || po.vendor_kode} ({po.status})
1437:                           </option>
1438:                         ))}
1439:                     </select>
1440:                   </div>
```

```jsx
1703:               <div className="flex-1 min-h-0 overflow-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] custom-scrollbar">
1704:                 {(() => {
1705:                   const rabOptions = form.cost_center ? (rabComponentsByCc[form.cost_center] || []) : [];
1706:                   const showRabCol = Boolean(form.cost_center && rabOptions.length > 0);
1707:                   return (
1708:                 <table className="w-full text-left border-collapse whitespace-nowrap">
1709:                   <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] border-b border-[var(--color-border)] shadow-xs">
1710:                     <tr>
1711:                       <th className="px-2.5 py-2.5 w-11 text-center font-mono-num">No</th>
1712:                       <th className="px-3 py-2.5" style={{ minWidth: 240, width: '26%' }}>Master Barang / Jasa</th>
1713:                       <th className="px-2.5 py-2.5" style={{ minWidth: 120, width: 130 }}>Pembebanan Akun</th>
1714:                       {showRabCol && (
1715:                         <th className="px-2.5 py-2.5" style={{ minWidth: 200 }}>Komponen RAB (Opsional)</th>
1716:                       )}
1717:                       <th className="px-2.5 py-2.5" style={{ minWidth: 150 }}>Keterangan / Uraian</th>
1718:                       <th className="px-2 py-2.5 w-24 text-right" style={{ minWidth: 85 }}>Qty</th>
1719:                       <th className="px-2 py-2.5 w-20 text-center" style={{ minWidth: 70 }}>Satuan</th>
1720:                       <th className="px-2 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Harga Satuan</th>
1721:                       <th className="px-3 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Subtotal</th>
1722:                       <th className="px-2.5 py-2.5 w-11 text-center"></th>
1723:                     </tr>
1724:                   </thead>
1725:                   <tbody className="divide-y divide-[var(--color-border)] text-xs">
1726:                     {form.lines.map((line, idx) => (
1727:                       <tr key={idx} className="group hover:bg-[var(--color-bg-hover)] transition-colors">
1728:                         <td className="px-2.5 py-2 text-center text-[var(--color-muted)] font-mono-num">{idx + 1}</td>
1729:                         <td className="px-2 py-2">
1730:                           <AsyncSearchableSelect
1731:                             value={line.inv_item_kode || ''}
1732:                             fetchOptions={fetchItemOptions}
1733:                             onChange={(val) => {
1734:                               setLine(idx, 'inv_item_kode', val);
1735:                               setLine(idx, 'coa_kode', '');
1736:                               getInventoryItems().then(data => {
1737:                                 const all = Array.isArray(data) ? data : (data.data || []);
1738:                                 const it = all.find(x => x.kode === val);
1739:                                 if (it) {
1740:                                   setLine(idx, 'deskripsi', it.nama);
1741:                                   setLine(idx, 'satuan', it.satuan_terkecil || it.satuan || '');
1742:                                   setLine(idx, 'item_jenis', it.jenis || '');
1743:                                 } else {
1744:                                   setLine(idx, 'item_jenis', '');
1745:                                 }
1746:                               });
1747:                             }}
1748:                             placeholder="-- Ketik untuk Cari Item --"
1749:                           />
1750:                         </td>
1751:                         <td className="px-2.5 py-2">
1752:                           <span className="inline-flex items-center px-2 py-1 rounded text-[11px] font-medium text-[var(--color-muted)] bg-[var(--color-bg-secondary)] border border-[var(--color-border)] whitespace-nowrap">
1753:                             {line.inv_item_kode ? 'Otomatis (Kategori)' : 'Pilih Master Item'}
1754:                           </span>
1755:                         </td>
1756:                         {showRabCol && (
1757:                           <td className="px-2 py-2">
1758:                             <select
1759:                               className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1760:                               value={line.rab_komponen_kode || ''}
1761:                               onChange={(e) => {
1762:                                 const val = e.target.value;
1763:                                 const rk = rabOptions.find((item) => item.kode === val);
1764:                                 setForm((prev) => ({
1765:                                   ...prev,
1766:                                   lines: prev.lines.map((rowLine, i) =>
1767:                                     i === idx
1768:                                       ? {
1769:                                           ...rowLine,
1770:                                           rab_komponen_kode: val,
1771:                                           rab_ref_meta: rk ? `${rk.uraian} (${rk.tipe})` : '',
1772:                                         }
1773:                                       : rowLine
1774:                                   ),
1775:                                 }));
1776:                               }}
1777:                               title="Komponen RAB APPROVED (opsional)"
1778:                             >
1779:                               <option value="">-- Tanpa Tautan RAB --</option>
1780:                               {rabOptions.map((rk) => (
1781:                                 <option key={rk.kode} value={rk.kode}>
1782:                                   {rk.kode} — {rk.uraian} ({rk.tipe})
1783:                                 </option>
1784:                               ))}
1785:                             </select>
1786:                           </td>
1787:                         )}
```
