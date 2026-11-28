# LAMPIRAN 03 — KODE AKHIR VERBATIM UTUH: `RabRealizationReportPage.jsx` (UI-1C)

File: `frontend-v2/src/pages/RabRealizationReportPage.jsx` (baris 1–362, utuh)

```jsx
1: import { useState, useEffect, useCallback, useMemo } from 'react';
2: import { Card, DataTable, Button, KpiCard } from '../components/ui';
3: import { useToast } from '../context/ToastContext';
4: import { formatRp } from '../utils/format';
5: import { getRabProjects } from '../api/rab';
6: import { getRabRealizationReport } from '../api/purchase_order';
7: 
8: const formatSen = (sen) => formatRp(Number(sen || 0) / 100);
9: 
10: const FLAG_STYLES = {
11:   OVER: 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border-rose-300 dark:border-rose-800',
12:   RISK: 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-800',
13:   OK: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800',
14: };
15: 
16: const TIPE_STYLES = {
17:   BAHAN: 'bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800',
18:   JASA: 'bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800',
19:   ALAT: 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700',
20: };
21: 
22: export default function RabRealizationReportPage() {
23:   const { toast } = useToast();
24:   const [projects, setProjects] = useState([]);
25:   const [projectsLoading, setProjectsLoading] = useState(true);
26:   const [selectedProjectKode, setSelectedProjectKode] = useState('');
27:   const [filterTipe, setFilterTipe] = useState('');
28:   const [filterFlag, setFilterFlag] = useState('');
29:   const [report, setReport] = useState(null);
30:   const [loading, setLoading] = useState(false);
31: 
32:   useEffect(() => {
33:     setProjectsLoading(true);
34:     getRabProjects()
35:       .then((res) => {
36:         const list = Array.isArray(res) ? res : (res?.data || []);
37:         setProjects(list);
38:         if (list.length > 0) {
39:           setSelectedProjectKode((prev) => prev || list[0].kode);
40:         }
41:       })
42:       .catch((e) => toast(e?.message || 'Gagal memuat daftar proyek RAB', 'error'))
43:       .finally(() => setProjectsLoading(false));
44:   }, [toast]);
45: 
46:   const loadReport = useCallback(async (projectKode) => {
47:     if (!projectKode) {
48:       setReport(null);
49:       return;
50:     }
51:     setLoading(true);
52:     try {
53:       const res = await getRabRealizationReport(projectKode);
54:       setReport(res || null);
55:     } catch (e) {
56:       toast(e?.message || 'Gagal memuat laporan realisasi RAB', 'error');
57:       setReport(null);
58:     } finally {
59:       setLoading(false);
60:     }
61:   }, [toast]);
62: 
63:   useEffect(() => {
64:     if (selectedProjectKode) {
65:       loadReport(selectedProjectKode);
66:     }
67:   }, [selectedProjectKode, loadReport]);
68: 
69:   const components = useMemo(() => report?.components || [], [report]);
70:   const total = report?.total || {
71:     pagu: 0,
72:     komitmen_po: 0,
73:     komitmen_sisa_po: 0,
74:     realisasi_invoice: 0,
75:     realisasi_petty_cash: 0,
76:     realisasi_total: 0,
77:     eksposur_total: 0,
78:   };
79: 
80:   const filteredComponents = useMemo(() => {
81:     return components.filter((row) => {
82:       if (filterTipe && String(row.tipe || '').toUpperCase() !== filterTipe) return false;
83:       if (filterFlag && String(row.flag || '').toUpperCase() !== filterFlag) return false;
84:       return true;
85:     });
86:   }, [components, filterTipe, filterFlag]);
87: 
88:   const totalDeviasi = Number(total.realisasi_total || 0) - Number(total.pagu || 0);
89:   const isExposureOverPagu = Number(total.eksposur_total || 0) > Number(total.pagu || 0);
90: 
91:   const columns = [
92:     {
93:       key: 'komponen_kode',
94:       label: 'Komponen',
95:       width: '240px',
96:       render: (_, row) => (
97:         <div className="space-y-1">
98:           <div className="flex items-center gap-1.5 flex-wrap">
99:             <span className="font-mono font-semibold text-xs text-[var(--color-primary)]">
100:               {row.komponen_kode}
101:             </span>
102:             {row.tipe && (
103:               <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-semibold border ${TIPE_STYLES[String(row.tipe).toUpperCase()] || TIPE_STYLES.ALAT}`}>
104:                 {row.tipe}
105:               </span>
106:             )}
107:           </div>
108:           <div className="text-xs font-medium text-[var(--color-text)]">{row.uraian || '-'}</div>
109:           {row.inv_item_kode && (
110:             <div className="text-[11px] font-mono text-[var(--color-muted)]">
111:               Item: {row.inv_item_kode}
112:             </div>
113:           )}
114:         </div>
115:       ),
116:     },
117:     {
118:       key: 'pagu',
119:       label: 'Pagu RAB',
120:       render: (v) => <div className="text-right font-mono-num font-medium">{formatSen(v)}</div>,
121:     },
122:     {
123:       key: 'komitmen_po',
124:       label: 'Komitmen PO',
125:       render: (v) => <div className="text-right font-mono-num">{formatSen(v)}</div>,
126:     },
127:     {
128:       key: 'komitmen_sisa_po',
129:       label: 'Sisa PO',
130:       render: (v) => <div className="text-right font-mono-num text-[var(--color-muted)]">{formatSen(v)}</div>,
131:     },
132:     {
133:       key: 'realisasi_invoice',
134:       label: 'Realisasi Faktur',
135:       render: (v) => <div className="text-right font-mono-num">{formatSen(v)}</div>,
136:     },
137:     {
138:       key: 'realisasi_petty_cash',
139:       label: 'Realisasi Kas Kecil',
140:       render: (v) => <div className="text-right font-mono-num">{formatSen(v)}</div>,
141:     },
142:     {
143:       key: 'realisasi_total',
144:       label: 'Realisasi Total',
145:       render: (v) => <div className="text-right font-mono-num font-semibold">{formatSen(v)}</div>,
146:     },
147:     {
148:       key: 'eksposur_total',
149:       label: 'Eksposur Total',
150:       render: (v) => <div className="text-right font-mono-num font-semibold">{formatSen(v)}</div>,
151:     },
152:     {
153:       key: 'deviasi_pagu_vs_realisasi',
154:       label: 'Deviasi (Realisasi - Pagu)',
155:       render: (v) => {
156:         const val = Number(v || 0);
157:         const colorCls = val > 0 ? 'text-[var(--color-red)]' : 'text-[var(--color-green-dark)]';
158:         return (
159:           <div className={`text-right font-mono-num font-semibold ${colorCls}`}>
160:             {val > 0 ? `+${formatSen(val)}` : formatSen(val)}
161:           </div>
162:         );
163:       },
164:     },
165:     {
166:       key: 'flag',
167:       label: 'Status',
168:       width: '90px',
169:       render: (v) => {
170:         const flagKey = String(v || 'OK').toUpperCase();
171:         const badgeCls = FLAG_STYLES[flagKey] || FLAG_STYLES.OK;
172:         return (
173:           <div className="text-center">
174:             <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold border ${badgeCls}`}>
175:               {flagKey}
176:             </span>
177:           </div>
178:         );
179:       },
180:     },
181:   ];
182: 
183:   return (
184:     <div className="space-y-5">
185:       {/* Header */}
186:       <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
187:         <div>
188:           <h1 className="text-2xl font-bold tracking-tight text-[var(--color-text)]">
189:             Realisasi RAB vs PO &amp; Faktur
190:           </h1>
191:           <p className="text-sm text-[var(--color-muted)] mt-0.5">
192:             Pemantauan tiga-tingkat: Pagu RAB, Komitmen PO, Realisasi Invoice &amp; Kas Kecil — REP-14
193:           </p>
194:         </div>
195:         <Button
196:           variant="secondary"
197:           onClick={() => loadReport(selectedProjectKode)}
198:           loading={loading}
199:           disabled={!selectedProjectKode}
200:         >
201:           Muat Ulang
202:         </Button>
203:       </div>
204: 
205:       {/* Filter Bar */}
206:       <Card padding="sm">
207:         <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
208:           <div className="md:col-span-6">
209:             <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
210:               Proyek RAB
211:             </label>
212:             <select
213:               className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]"
214:               value={selectedProjectKode}
215:               onChange={(e) => setSelectedProjectKode(e.target.value)}
216:               disabled={projectsLoading}
217:             >
218:               {projects.length === 0 ? (
219:                 <option value="">{projectsLoading ? 'Memuat proyek RAB...' : '-- Belum ada proyek RAB --'}</option>
220:               ) : (
221:                 projects.map((p) => (
222:                   <option key={p.kode} value={p.kode}>
223:                     {p.kode} - {p.nama_proyek}{p.cost_center ? ` (${p.cost_center})` : ''}
224:                   </option>
225:                 ))
226:               )}
227:             </select>
228:           </div>
229: 
230:           <div className="md:col-span-3">
231:             <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
232:               Tipe Komponen
233:             </label>
234:             <select
235:               className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]"
236:               value={filterTipe}
237:               onChange={(e) => setFilterTipe(e.target.value)}
238:             >
239:               <option value="">Semua</option>
240:               <option value="BAHAN">BAHAN</option>
241:               <option value="JASA">JASA</option>
242:               <option value="ALAT">ALAT</option>
243:             </select>
244:           </div>
245: 
246:           <div className="md:col-span-3">
247:             <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
248:               Status Flag
249:             </label>
250:             <select
251:               className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]"
252:               value={filterFlag}
253:               onChange={(e) => setFilterFlag(e.target.value)}
254:             >
255:               <option value="">Semua</option>
256:               <option value="OVER">OVER</option>
257:               <option value="RISK">RISK</option>
258:               <option value="OK">OK</option>
259:             </select>
260:           </div>
261:         </div>
262:       </Card>
263: 
264:       {/* KPI Cards */}
265:       {report && (
266:         <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
267:           <KpiCard
268:             title="Total Pagu RAB"
269:             value={formatSen(total.pagu)}
270:             subtitle={`${report.nama_proyek || report.project_kode}${report.cost_center ? ` • ${report.cost_center}` : ''}`}
271:             color="blue"
272:           />
273:           <KpiCard
274:             title="Komitmen PO (Bruto)"
275:             value={formatSen(total.komitmen_po)}
276:             subtitle={`Sisa PO Terbuka: ${formatSen(total.komitmen_sisa_po)}`}
277:             color="amber"
278:           />
279:           <KpiCard
280:             title="Realisasi Total"
281:             value={formatSen(total.realisasi_total)}
282:             subtitle={`Faktur: ${formatSen(total.realisasi_invoice)} | Kas Kecil: ${formatSen(total.realisasi_petty_cash)}`}
283:             color="green"
284:           />
285:           <KpiCard
286:             title="Eksposur Total"
287:             value={formatSen(total.eksposur_total)}
288:             subtitle={isExposureOverPagu ? 'Eksposur melebihi total pagu RAB' : 'Eksposur dalam batas total pagu RAB'}
289:             color={isExposureOverPagu ? 'red' : 'neutral'}
290:           />
291:         </div>
292:       )}
293: 
294:       {/* Table & Informative Empty State */}
295:       <Card padding="none" className="overflow-hidden">
296:         {!loading && report && components.length === 0 ? (
297:           <div className="p-8 text-center space-y-2">
298:             <div className="text-sm font-semibold text-[var(--color-text)]">
299:               Belum ada komponen RAB berstatus APPROVED aktif untuk proyek ini
300:             </div>
301:             <p className="text-xs text-[var(--color-muted)] max-w-lg mx-auto">
302:               Proyek <strong>{report.nama_proyek || report.project_kode}</strong> belum memiliki versi RAB berstatus <code>APPROVED</code> yang aktif, sehingga tidak ada pagu komponen yang dapat dibandingkan.
303:             </p>
304:           </div>
305:         ) : (
306:           <>
307:             <DataTable
308:               columns={columns}
309:               data={filteredComponents}
310:               loading={loading}
311:               emptyText={
312:                 selectedProjectKode
313:                   ? 'Tidak ada komponen RAB yang sesuai dengan filter.'
314:                   : 'Pilih proyek RAB untuk menampilkan laporan realisasi.'
315:               }
316:             />
317:             {report && components.length > 0 && (
318:               <div className="bg-[var(--color-bg-alt)] border-t border-[var(--color-border)] px-4 py-3">
319:                 <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3 text-xs">
320:                   <div>
321:                     <span className="block text-[var(--color-muted)]">Total Pagu RAB</span>
322:                     <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.pagu)}</span>
323:                   </div>
324:                   <div>
325:                     <span className="block text-[var(--color-muted)]">Komitmen PO</span>
326:                     <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.komitmen_po)}</span>
327:                   </div>
328:                   <div>
329:                     <span className="block text-[var(--color-muted)]">Sisa PO</span>
330:                     <span className="font-mono-num font-bold text-[var(--color-muted)]">{formatSen(total.komitmen_sisa_po)}</span>
331:                   </div>
332:                   <div>
333:                     <span className="block text-[var(--color-muted)]">Realisasi Faktur</span>
334:                     <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.realisasi_invoice)}</span>
335:                   </div>
336:                   <div>
337:                     <span className="block text-[var(--color-muted)]">Realisasi Kas Kecil</span>
338:                     <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.realisasi_petty_cash)}</span>
339:                   </div>
340:                   <div>
341:                     <span className="block text-[var(--color-muted)]">Realisasi Total</span>
342:                     <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.realisasi_total)}</span>
343:                   </div>
344:                   <div>
345:                     <span className="block text-[var(--color-muted)]">Eksposur Total</span>
346:                     <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.eksposur_total)}</span>
347:                   </div>
348:                   <div>
349:                     <span className="block text-[var(--color-muted)]">Deviasi Total</span>
350:                     <span className={`font-mono-num font-bold ${totalDeviasi > 0 ? 'text-[var(--color-red)]' : 'text-[var(--color-green-dark)]'}`}>
351:                       {totalDeviasi > 0 ? `+${formatSen(totalDeviasi)}` : formatSen(totalDeviasi)}
352:                     </span>
353:                   </div>
354:                 </div>
355:               </div>
356:             )}
357:           </>
358:         )}
359:       </Card>
360:     </div>
361:   );
362: }
```
