# Lampiran 02 — Kode Akhir Utuh `frontend-v2/src/pages/InventoryProjectReturnsPage.jsx`

Isi akhir verbatim utuh seluruh `frontend-v2/src/pages/InventoryProjectReturnsPage.jsx` dari baris 1 hingga baris 837 tanpa pemotongan (`...`).

```jsx
   1: import { useState, useEffect, useCallback, useMemo } from 'react';
   2: import { Card, DataTable, Button, Modal, SearchableSelect, CurrencyInput } from '../components/ui';
   3: import { useToast } from '../context/ToastContext';
   4: import { useUnsaved } from '../context/UnsavedContext';
   5: import { useAppContext } from '../context/AppContext';
   6: import { getLocalDateStr, formatDate } from '../utils/date';
   7: import { formatRupiah, formatNumber } from '../utils/format';
   8: import {
   9:   getProjectMaterialReturns,
  10:   getProjectMaterialReturn,
  11:   createProjectMaterialReturn,
  12:   voidProjectMaterialReturn,
  13:   getInventoryItems,
  14:   getInventoryLocations,
  15:   getStockSummary,
  16: } from '../api/inventory';
  17: import { getProjects } from '../api/project';
  18: import { TX, INV_JENIS } from '../api/enums';
  19: 
  20: const today = () => getLocalDateStr();
  21: 
  22: const inputBase = [
  23:   'w-full px-2.5 py-1.5 rounded-md text-sm',
  24:   'bg-[var(--color-card)] border border-[var(--color-border)]',
  25:   'text-[var(--color-text)] placeholder:text-[var(--color-disabled)]',
  26:   'focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:border-[var(--color-primary)]',
  27:   'transition-all duration-150',
  28: ].join(' ');
  29: 
  30: const STATUS_COLORS = {
  31:   [TX.POSTED]: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  32:   [TX.VOID]: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
  33: };
  34: 
  35: const emptyLine = () => ({ inv_item_kode: '', qty: '', harga_satuan: '', keterangan: '' });
  36: 
  37: const createInitialForm = () => ({
  38:   tanggal: today(),
  39:   cost_center: '',
  40:   location_kode: '',
  41:   keterangan: '',
  42:   lines: [emptyLine()],
  43: });
  44: 
  45: export default function InventoryProjectReturnsPage() {
  46:   const { toast } = useToast();
  47:   const { settings } = useAppContext();
  48:   const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
  49: 
  50:   const [rows, setRows] = useState([]);
  51:   const [items, setItems] = useState([]);
  52:   const [locations, setLocations] = useState([]);
  53:   const [projects, setProjects] = useState([]);
  54:   const [stockList, setStockList] = useState([]);
  55:   const [loading, setLoading] = useState(true);
  56: 
  57:   const [fromDate, setFromDate] = useState('');
  58:   const [toDate, setToDate] = useState('');
  59:   const [costCenterFilter, setCostCenterFilter] = useState('');
  60: 
  61:   const [modalOpen, setModalOpen] = useState(false);
  62:   const [saving, setSaving] = useState(false);
  63:   const [form, setForm] = useState(createInitialForm);
  64:   const { isDirty, setIsDirty } = useUnsaved();
  65: 
  66:   const [detailModalOpen, setDetailModalOpen] = useState(false);
  67:   const [detailLoading, setDetailLoading] = useState(false);
  68:   const [detailData, setDetailData] = useState(null);
  69: 
  70:   const [voidModalOpen, setVoidModalOpen] = useState(false);
  71:   const [voidRow, setVoidRow] = useState(null);
  72:   const [voidReason, setVoidReason] = useState('');
  73:   const [voiding, setVoiding] = useState(null);
  74: 
  75:   useEffect(() => {
  76:     const timer = window.setTimeout(() => {
  77:       if (modalOpen) {
  78:         setIsDirty(JSON.stringify(form) !== JSON.stringify(createInitialForm()));
  79:       } else {
  80:         setIsDirty(false);
  81:       }
  82:     }, 0);
  83:     return () => window.clearTimeout(timer);
  84:   }, [form, modalOpen, setIsDirty]);
  85: 
  86:   const loadMasterData = useCallback(() => {
  87:     getInventoryItems()
  88:       .then((r) => setItems(Array.isArray(r) ? r : (r?.data || [])))
  89:       .catch(() => {});
  90:     getInventoryLocations()
  91:       .then((r) => setLocations(Array.isArray(r) ? r : (r?.data || [])))
  92:       .catch(() => {});
  93:     getProjects()
  94:       .then((r) => setProjects(Array.isArray(r) ? r : (r?.data || [])))
  95:       .catch(() => {});
  96:     getStockSummary()
  97:       .then((r) => setStockList(Array.isArray(r) ? r : (r?.data || [])))
  98:       .catch(() => {});
  99:   }, []);
 100: 
 101:   const load = useCallback(() => {
 102:     setLoading(true);
 103:     const params = {};
 104:     if (fromDate) params.from_date = fromDate;
 105:     if (toDate) params.to_date = toDate;
 106:     if (costCenterFilter) params.cost_center = costCenterFilter;
 107: 
 108:     getProjectMaterialReturns(params)
 109:       .then((res) => setRows(Array.isArray(res) ? res : (res?.data || [])))
 110:       .catch((e) => toast(e?.message || 'Gagal memuat riwayat retur material proyek', 'error'))
 111:       .finally(() => setLoading(false));
 112:   }, [fromDate, toDate, costCenterFilter, toast]);
 113: 
 114:   useEffect(() => {
 115:     const timer = window.setTimeout(() => {
 116:       loadMasterData();
 117:       load();
 118:     }, 0);
 119:     return () => window.clearTimeout(timer);
 120:   }, [loadMasterData, load]);
 121: 
 122:   const activeProjects = useMemo(
 123:     () => projects.filter((p) => p.is_active !== 0),
 124:     [projects]
 125:   );
 126:   const activeLocations = useMemo(
 127:     () => locations.filter((l) => l.is_active !== 0),
 128:     [locations]
 129:   );
 130:   const physicalItems = useMemo(
 131:     () => items.filter((i) => i.is_active !== 0 && i.jenis !== INV_JENIS.JASA),
 132:     [items]
 133:   );
 134: 
 135:   const projectMap = useMemo(
 136:     () => Object.fromEntries(projects.map((p) => [p.kode, p])),
 137:     [projects]
 138:   );
 139:   const locMap = useMemo(
 140:     () => Object.fromEntries(locations.map((l) => [l.kode, l])),
 141:     [locations]
 142:   );
 143:   const itemMap = useMemo(
 144:     () => Object.fromEntries(items.map((i) => [String(i.kode), i])),
 145:     [items]
 146:   );
 147:   const stockMap = useMemo(
 148:     () => Object.fromEntries(stockList.map((s) => [String(s.item_kode || s.kode), s])),
 149:     [stockList]
 150:   );
 151: 
 152:   const setLine = (idx, field, val) =>
 153:     setForm((prev) => ({
 154:       ...prev,
 155:       lines: prev.lines.map((l, i) => (i === idx ? { ...l, [field]: val } : l)),
 156:     }));
 157: 
 158:   const addLine = () =>
 159:     setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
 160: 
 161:   const removeLine = (idx) =>
 162:     setForm((p) => {
 163:       if (p.lines.length <= 1) return p;
 164:       return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
 165:     });
 166: 
 167:   const openCreate = () => {
 168:     if (!invEnabled) return;
 169:     setForm(createInitialForm());
 170:     setModalOpen(true);
 171:   };
 172: 
 173:   const handleSave = async () => {
 174:     if (!invEnabled) {
 175:       toast('Modul Inventori & Logistik saat ini dinonaktifkan.', 'error');
 176:       return;
 177:     }
 178:     if (!form.tanggal) {
 179:       toast('Tanggal retur wajib diisi', 'error');
 180:       return;
 181:     }
 182:     if (!form.cost_center) {
 183:       toast('Proyek sumber pengembalian wajib dipilih', 'error');
 184:       return;
 185:     }
 186:     if (!form.location_kode) {
 187:       toast('Gudang tujuan wajib dipilih', 'error');
 188:       return;
 189:     }
 190:     if (!form.lines.length) {
 191:       toast('Minimal satu baris item harus disertakan', 'error');
 192:       return;
 193:     }
 194: 
 195:     const invalidLine = form.lines.some((l) => {
 196:       const qtyNum = parseFloat(l.qty);
 197:       if (!l.inv_item_kode || !l.qty || Number.isNaN(qtyNum) || qtyNum <= 0) {
 198:         return true;
 199:       }
 200:       if (l.harga_satuan !== '' && l.harga_satuan !== null && l.harga_satuan !== undefined) {
 201:         const priceNum = parseFloat(l.harga_satuan);
 202:         if (Number.isNaN(priceNum) || priceNum <= 0) {
 203:           return true;
 204:         }
 205:       }
 206:       return false;
 207:     });
 208: 
 209:     if (invalidLine) {
 210:       toast('Setiap baris wajib memilih item, mengisi kuantitas > 0, dan harga satuan > 0 bila diisi', 'error');
 211:       return;
 212:     }
 213: 
 214:     setSaving(true);
 215:     try {
 216:       const payload = {
 217:         tanggal: form.tanggal,
 218:         cost_center: form.cost_center,
 219:         location_kode: form.location_kode,
 220:         keterangan: (form.keterangan || '').trim(),
 221:         lines: form.lines.map((l) => {
 222:           const hasPrice = l.harga_satuan !== '' && l.harga_satuan !== null && l.harga_satuan !== undefined;
 223:           return {
 224:             inv_item_kode: String(l.inv_item_kode),
 225:             qty: parseFloat(l.qty),
 226:             ...(hasPrice ? { harga_satuan: String(l.harga_satuan) } : {}),
 227:             keterangan: (l.keterangan || '').trim(),
 228:           };
 229:         }),
 230:       };
 231: 
 232:       const res = await createProjectMaterialReturn(payload);
 233:       toast(`Retur material proyek ${res?.movement_kode || ''} berhasil dicatat`, 'success');
 234:       setModalOpen(false);
 235:       load();
 236:       loadMasterData();
 237:     } catch (e) {
 238:       toast(e?.message || 'Gagal mencatat retur material proyek', 'error');
 239:     } finally {
 240:       setSaving(false);
 241:     }
 242:   };
 243: 
 244:   const openDetailModal = async (row) => {
 245:     setDetailData(null);
 246:     setDetailModalOpen(true);
 247:     setDetailLoading(true);
 248:     try {
 249:       const detail = await getProjectMaterialReturn(row.kode);
 250:       setDetailData(detail);
 251:     } catch (e) {
 252:       toast(e?.message || 'Gagal memuat detail retur material proyek', 'error');
 253:       setDetailModalOpen(false);
 254:     } finally {
 255:       setDetailLoading(false);
 256:     }
 257:   };
 258: 
 259:   const openVoidModal = (row) => {
 260:     if (!invEnabled) return;
 261:     setVoidRow(row);
 262:     setVoidReason('');
 263:     setVoidModalOpen(true);
 264:   };
 265: 
 266:   const handleVoidConfirm = async () => {
 267:     const cleanReason = voidReason.trim();
 268:     if (!cleanReason) {
 269:       toast('Alasan pembatalan wajib diisi', 'error');
 270:       return;
 271:     }
 272:     if (!voidRow) return;
 273:     setVoiding(voidRow.kode);
 274:     setVoidModalOpen(false);
 275:     try {
 276:       await voidProjectMaterialReturn(voidRow.kode, { void_reason: cleanReason });
 277:       toast(`Retur ${voidRow.kode} berhasil dibatalkan`, 'success');
 278:       load();
 279:       loadMasterData();
 280:     } catch (e) {
 281:       toast(e?.message || 'Gagal membatalkan retur material proyek', 'error');
 282:     } finally {
 283:       setVoiding(null);
 284:     }
 285:   };
 286: 
 287:   const columns = [
 288:     {
 289:       key: 'tgl_transaksi',
 290:       label: 'Tanggal',
 291:       width: '110px',
 292:       render: (v) => <span className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(v)}</span>,
 293:     },
 294:     {
 295:       key: 'kode',
 296:       label: 'No. Retur',
 297:       width: '140px',
 298:       render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-primary)]">{v || '—'}</span>,
 299:     },
 300:     {
 301:       key: 'cost_center',
 302:       label: 'Proyek Sumber',
 303:       width: '210px',
 304:       render: (v) => {
 305:         const proj = projectMap[v];
 306:         return (
 307:           <div className="text-xs">
 308:             <span className="inline-flex items-center px-1.5 py-0.5 rounded font-bold bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] font-mono-num">
 309:               {v || '—'}
 310:             </span>
 311:             {proj?.nama && <div className="text-[var(--color-muted)] mt-0.5 truncate max-w-[190px]">{proj.nama}</div>}
 312:           </div>
 313:         );
 314:       },
 315:     },
 316:     {
 317:       key: 'location_kode',
 318:       label: 'Gudang Tujuan',
 319:       width: '170px',
 320:       render: (v) => {
 321:         const loc = locMap[v];
 322:         return (
 323:           <span className="text-xs font-medium text-[var(--color-text)]">
 324:             {loc?.nama ? `${v} — ${loc.nama}` : (v || '—')}
 325:           </span>
 326:         );
 327:       },
 328:     },
 329:     {
 330:       key: 'total_value',
 331:       label: 'Total Nilai',
 332:       width: '140px',
 333:       render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-text)]">{formatRupiah(v)}</span>,
 334:     },
 335:     {
 336:       key: 'status',
 337:       label: 'Status',
 338:       width: '95px',
 339:       render: (v) => (
 340:         <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider ${STATUS_COLORS[v] || ''}`}>
 341:           {v}
 342:         </span>
 343:       ),
 344:     },
 345:     {
 346:       key: 'keterangan',
 347:       label: 'Keterangan',
 348:       render: (v) => <span className="text-sm text-[var(--color-muted)]">{v || '—'}</span>,
 349:     },
 350:     {
 351:       key: '_actions',
 352:       label: '',
 353:       width: '165px',
 354:       render: (_, row) => (
 355:         <div className="flex gap-1 justify-end">
 356:           <Button
 357:             size="sm"
 358:             variant="ghost"
 359:             onClick={() => openDetailModal(row)}
 360:             className="text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)]"
 361:           >
 362:             Detail
 363:           </Button>
 364:           {row.status === TX.POSTED && invEnabled && (
 365:             <Button
 366:               size="sm"
 367:               variant="ghost"
 368:               onClick={() => openVoidModal(row)}
 369:               loading={voiding === row.kode}
 370:               className="text-[var(--color-red)] hover:bg-[var(--color-red-light)] hover:text-[var(--color-red-dark)]"
 371:             >
 372:               Batalkan
 373:             </Button>
 374:           )}
 375:         </div>
 376:       ),
 377:     },
 378:   ];
 379: 
 380:   const detailTotalRupiah = useMemo(() => {
 381:     if (!detailData?.lines?.length) return 0;
 382:     return detailData.lines.reduce((acc, ln) => acc + Number(ln.total_display || 0), 0);
 383:   }, [detailData]);
 384: 
 385:   return (
 386:     <div className="space-y-5">
 387:       {/* ── Header ── */}
 388:       <div className="flex items-center justify-between gap-4 flex-wrap">
 389:         <div>
 390:           <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Retur Material Proyek</h2>
 391:           <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">
 392:             Pengembalian sisa material utuh dari proyek ke gudang — INV-06
 393:           </p>
 394:         </div>
 395:         <Button onClick={openCreate} disabled={!invEnabled} className="shadow-md hover:shadow-lg transition-shadow">
 396:           + Catat Retur Proyek
 397:         </Button>
 398:       </div>
 399: 
 400:       {/* ── Filter Bar & Riwayat ── */}
 401:       <Card padding="none" className="border border-[var(--color-border)] shadow-sm overflow-hidden">
 402:         <div className="flex items-center gap-3 px-4 py-3 border-b border-[var(--color-border)] flex-wrap bg-[var(--color-bg)]">
 403:           <div className="flex items-center gap-2">
 404:             <label className="text-xs font-semibold text-[var(--color-muted)]">Dari Tanggal:</label>
 405:             <input
 406:               type="date"
 407:               className={inputBase}
 408:               style={{ width: 145 }}
 409:               value={fromDate}
 410:               onChange={(e) => setFromDate(e.target.value)}
 411:             />
 412:           </div>
 413:           <div className="flex items-center gap-2">
 414:             <label className="text-xs font-semibold text-[var(--color-muted)]">Sampai Tanggal:</label>
 415:             <input
 416:               type="date"
 417:               className={inputBase}
 418:               style={{ width: 145 }}
 419:               value={toDate}
 420:               onChange={(e) => setToDate(e.target.value)}
 421:             />
 422:           </div>
 423:           <div className="flex items-center gap-2">
 424:             <label className="text-xs font-semibold text-[var(--color-muted)]">Proyek:</label>
 425:             <select
 426:               className={inputBase}
 427:               style={{ width: 220 }}
 428:               value={costCenterFilter}
 429:               onChange={(e) => setCostCenterFilter(e.target.value)}
 430:             >
 431:               <option value="">Semua Proyek</option>
 432:               {activeProjects.map((p) => (
 433:                 <option key={p.kode} value={p.kode}>
 434:                   {p.kode} - {p.nama}
 435:                 </option>
 436:               ))}
 437:             </select>
 438:           </div>
 439:           {(fromDate || toDate || costCenterFilter) && (
 440:             <Button
 441:               variant="ghost"
 442:               size="sm"
 443:               onClick={() => {
 444:                 setFromDate('');
 445:                 setToDate('');
 446:                 setCostCenterFilter('');
 447:               }}
 448:             >
 449:               Reset Filter
 450:             </Button>
 451:           )}
 452:           <span className="text-xs text-[var(--color-muted)] ml-auto font-medium">
 453:             {rows.length} retur ditemukan
 454:           </span>
 455:         </div>
 456:         <DataTable
 457:           columns={columns}
 458:           data={rows}
 459:           loading={loading}
 460:           emptyText="Belum ada data retur material proyek pada periode ini."
 461:         />
 462:       </Card>
 463: 
 464:       {/* ── Modal Detail Retur ── */}
 465:       <Modal
 466:         isOpen={detailModalOpen}
 467:         onClose={() => setDetailModalOpen(false)}
 468:         title={`Detail Retur Material Proyek${detailData?.kode ? ` — ${detailData.kode}` : ''}`}
 469:         size="lg"
 470:         closeOnBackdrop
 471:         closeOnEscape
 472:         footer={
 473:           <div className="flex justify-end w-full">
 474:             <Button variant="secondary" onClick={() => setDetailModalOpen(false)}>Tutup</Button>
 475:           </div>
 476:         }
 477:       >
 478:         {detailLoading ? (
 479:           <div className="py-10 text-center text-sm text-[var(--color-muted)]">Memuat detail transaksi retur...</div>
 480:         ) : detailData ? (
 481:           <div className="space-y-4">
 482:             <div className="grid grid-cols-2 md:grid-cols-4 gap-3 p-3.5 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] text-xs">
 483:               <div>
 484:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">No. Retur</div>
 485:                 <div className="font-mono-num font-bold text-[var(--color-primary)]">{detailData.kode}</div>
 486:               </div>
 487:               <div>
 488:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">Tanggal</div>
 489:                 <div className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(detailData.tgl_transaksi)}</div>
 490:               </div>
 491:               <div>
 492:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">No. Referensi</div>
 493:                 <div className="font-mono-num font-medium text-[var(--color-text)]">{detailData.ref_dokumen || '—'}</div>
 494:               </div>
 495:               <div>
 496:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">Status</div>
 497:                 <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider ${STATUS_COLORS[detailData.status] || ''}`}>
 498:                   {detailData.status}
 499:                 </span>
 500:               </div>
 501:               <div className="col-span-2">
 502:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">Proyek Sumber</div>
 503:                 <div className="font-medium text-[var(--color-text)]">
 504:                   {detailData.cost_center}
 505:                   {projectMap[detailData.cost_center]?.nama ? ` — ${projectMap[detailData.cost_center].nama}` : ''}
 506:                 </div>
 507:               </div>
 508:               <div className="col-span-2">
 509:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">Gudang Tujuan</div>
 510:                 <div className="font-medium text-[var(--color-text)]">
 511:                   {detailData.location_kode}
 512:                   {locMap[detailData.location_kode]?.nama ? ` — ${locMap[detailData.location_kode].nama}` : ''}
 513:                 </div>
 514:               </div>
 515:               <div>
 516:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">Dibuat Oleh</div>
 517:                 <div className="font-medium text-[var(--color-text)]">{detailData.created_by || '—'}</div>
 518:               </div>
 519:               <div className="col-span-3">
 520:                 <div className="text-[var(--color-muted)] font-semibold mb-0.5">Keterangan</div>
 521:                 <div className="text-[var(--color-text)]">{detailData.keterangan || '—'}</div>
 522:               </div>
 523:             </div>
 524: 
 525:             {detailData.status === TX.VOID && (
 526:               <div className="p-3 rounded-lg border border-red-200 dark:border-red-800/60 bg-[var(--color-red-light)] text-[var(--color-red-dark)] text-xs space-y-1">
 527:                 <div className="font-bold uppercase tracking-wider">Informasi Pembatalan (VOID)</div>
 528:                 <div>Alasan: <span className="font-semibold">{detailData.void_reason || '—'}</span></div>
 529:                 <div className="flex flex-wrap gap-4">
 530:                   <span>Dibatalkan Oleh: <strong>{detailData.void_by || '—'}</strong></span>
 531:                   <span>Waktu Pembatalan: <strong>{detailData.void_at || '—'}</strong></span>
 532:                 </div>
 533:               </div>
 534:             )}
 535: 
 536:             <div className="overflow-x-auto rounded border border-[var(--color-border)]">
 537:               <table className="w-full text-sm">
 538:                 <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
 539:                   <tr>
 540:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item</th>
 541:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Qty</th>
 542:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Harga Satuan</th>
 543:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Total</th>
 544:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Keterangan</th>
 545:                   </tr>
 546:                 </thead>
 547:                 <tbody className="divide-y divide-[var(--color-border)]">
 548:                   {(detailData.lines || []).map((ln) => (
 549:                     <tr key={ln.id}>
 550:                       <td className="px-3 py-2 text-xs">
 551:                         <div className="font-mono-num font-bold text-[var(--color-text)]">{ln.inv_item_kode}</div>
 552:                         <div className="text-[var(--color-muted)]">{ln.item_nama || '—'}</div>
 553:                       </td>
 554:                       <td className="px-3 py-2 text-right font-mono-num text-xs">
 555:                         {formatNumber(ln.qty)} {ln.satuan || ''}
 556:                       </td>
 557:                       <td className="px-3 py-2 text-right font-mono-num text-xs">
 558:                         {formatRupiah(ln.harga_satuan_display)}
 559:                       </td>
 560:                       <td className="px-3 py-2 text-right font-mono-num text-xs font-semibold">
 561:                         {formatRupiah(ln.total_display)}
 562:                       </td>
 563:                       <td className="px-3 py-2 text-xs text-[var(--color-muted)]">
 564:                         {ln.keterangan || '—'}
 565:                       </td>
 566:                     </tr>
 567:                   ))}
 568:                 </tbody>
 569:                 <tfoot className="bg-[var(--color-bg)] border-t border-[var(--color-border)]">
 570:                   <tr>
 571:                     <td colSpan={3} className="px-3 py-2 text-right text-xs font-bold uppercase text-[var(--color-muted)]">
 572:                       Total Nilai Retur
 573:                     </td>
 574:                     <td className="px-3 py-2 text-right font-mono-num text-sm font-bold text-[var(--color-text)]">
 575:                       {formatRupiah(detailTotalRupiah)}
 576:                     </td>
 577:                     <td />
 578:                   </tr>
 579:                 </tfoot>
 580:               </table>
 581:             </div>
 582:           </div>
 583:         ) : null}
 584:       </Modal>
 585: 
 586:       {/* ── Modal Catat Retur Baru ── */}
 587:       <Modal
 588:         isOpen={modalOpen}
 589:         onClose={() => {
 590:           if (isDirty && !window.confirm('Ada perubahan yang belum disimpan. Yakin ingin menutup?')) return;
 591:           setModalOpen(false);
 592:         }}
 593:         title="Catat Retur Material Proyek"
 594:         size="xl"
 595:         closeOnBackdrop={false}
 596:         closeOnEscape={false}
 597:         footer={
 598:           <div className="flex gap-2 justify-end w-full">
 599:             <Button
 600:               variant="secondary"
 601:               onClick={() => {
 602:                 if (isDirty && !window.confirm('Ada perubahan yang belum disimpan. Yakin ingin menutup?')) return;
 603:                 setModalOpen(false);
 604:               }}
 605:               disabled={saving}
 606:             >
 607:               Batal
 608:             </Button>
 609:             <Button onClick={handleSave} loading={saving} disabled={saving}>
 610:               Simpan &amp; Posting Retur
 611:             </Button>
 612:           </div>
 613:         }
 614:       >
 615:         <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
 616:           <div className="space-y-4">
 617:             <div className="grid grid-cols-1 md:grid-cols-3 gap-3 border-b border-[var(--color-border)] pb-4">
 618:               <div>
 619:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
 620:                   Tanggal Retur <span className="text-[var(--color-error)]">*</span>
 621:                 </label>
 622:                 <input
 623:                   type="date"
 624:                   className={inputBase}
 625:                   value={form.tanggal}
 626:                   onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))}
 627:                 />
 628:               </div>
 629:               <div>
 630:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
 631:                   Proyek Sumber <span className="text-[var(--color-error)]">*</span>
 632:                 </label>
 633:                 <select
 634:                   className={inputBase}
 635:                   value={form.cost_center}
 636:                   onChange={(e) => setForm((p) => ({ ...p, cost_center: e.target.value }))}
 637:                 >
 638:                   <option value="">-- Pilih Proyek Sumber --</option>
 639:                   {activeProjects.map((p) => (
 640:                     <option key={p.kode} value={p.kode}>
 641:                       {p.kode} - {p.nama}
 642:                     </option>
 643:                   ))}
 644:                 </select>
 645:               </div>
 646:               <div>
 647:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
 648:                   Gudang Tujuan <span className="text-[var(--color-error)]">*</span>
 649:                 </label>
 650:                 <select
 651:                   className={inputBase}
 652:                   value={form.location_kode}
 653:                   onChange={(e) => setForm((p) => ({ ...p, location_kode: e.target.value }))}
 654:                 >
 655:                   <option value="">-- Pilih Gudang Tujuan --</option>
 656:                   {activeLocations.map((l) => (
 657:                     <option key={l.kode} value={l.kode}>
 658:                       {l.kode} - {l.nama}
 659:                     </option>
 660:                   ))}
 661:                 </select>
 662:               </div>
 663:               <div className="md:col-span-3">
 664:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
 665:                   Keterangan
 666:                 </label>
 667:                 <input
 668:                   type="text"
 669:                   className={inputBase}
 670:                   value={form.keterangan}
 671:                   placeholder="Catatan pengembalian material proyek..."
 672:                   onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
 673:                 />
 674:               </div>
 675:             </div>
 676: 
 677:             <div>
 678:               <div className="flex items-center justify-between mb-2">
 679:                 <div>
 680:                   <span className="text-sm font-semibold text-[var(--color-text)]">Daftar Item Material Fisik</span>
 681:                   <span className="ml-2 text-[11px] font-medium text-[var(--color-primary)] bg-[var(--color-primary-light)] px-2 py-0.5 rounded">
 682:                     Item JASA otomatis disaring
 683:                   </span>
 684:                 </div>
 685:                 <Button size="sm" variant="secondary" onClick={addLine}>+ Tambah Baris</Button>
 686:               </div>
 687: 
 688:               <div className="overflow-x-auto rounded border border-[var(--color-border)]">
 689:                 <table className="w-full text-sm">
 690:                   <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
 691:                     <tr>
 692:                       <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">
 693:                         Item <span className="text-[var(--color-error)]">*</span>
 694:                       </th>
 695:                       <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 120 }}>
 696:                         Qty <span className="text-[var(--color-error)]">*</span>
 697:                       </th>
 698:                       <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 250 }}>
 699:                         Harga Satuan (Rp)
 700:                       </th>
 701:                       <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">
 702:                         Keterangan Baris
 703:                       </th>
 704:                       <th className="px-2 py-2 border-b border-[var(--color-border)]" style={{ width: 40 }} />
 705:                     </tr>
 706:                   </thead>
 707:                   <tbody className="divide-y divide-[var(--color-border)]">
 708:                     {form.lines.map((line, idx) => {
 709:                       const selItem = itemMap[String(line.inv_item_kode)];
 710:                       const stockInfo = line.inv_item_kode ? stockMap[String(line.inv_item_kode)] : null;
 711:                       const waNum = Number(stockInfo?.harga_beli_wa || 0);
 712: 
 713:                       return (
 714:                         <tr key={idx} className="align-top hover:bg-[var(--color-bg)] transition-colors">
 715:                           <td className="px-2 py-2">
 716:                             <SearchableSelect
 717:                               value={line.inv_item_kode || ''}
 718:                               onChange={(val) => setLine(idx, 'inv_item_kode', val)}
 719:                               options={physicalItems.map((i) => ({
 720:                                 value: String(i.kode),
 721:                                 label: `${i.kode} - ${i.nama} (${i.stok_qty ?? 0} ${i.satuan || ''})`,
 722:                               }))}
 723:                               placeholder="-- Pilih Item Fisik --"
 724:                             />
 725:                           </td>
 726:                           <td className="px-2 py-2">
 727:                             <div className="relative">
 728:                               <CurrencyInput
 729:                                 allowDecimal
 730:                                 className={`${inputBase} text-right font-mono-num ${selItem?.satuan ? 'pr-10' : ''}`}
 731:                                 value={line.qty}
 732:                                 placeholder="0"
 733:                                 onChange={(e) => setLine(idx, 'qty', e.target.value)}
 734:                               />
 735:                               {selItem?.satuan && (
 736:                                 <span className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[10px] text-[var(--color-muted)] pointer-events-none">
 737:                                   {selItem.satuan}
 738:                                 </span>
 739:                               )}
 740:                             </div>
 741:                           </td>
 742:                           <td className="px-2 py-2">
 743:                             <CurrencyInput
 744:                               allowDecimal
 745:                               className={`${inputBase} text-right font-mono-num`}
 746:                               value={line.harga_satuan}
 747:                               placeholder="Otomatis (WA / OUT terakhir)"
 748:                               onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
 749:                             />
 750:                             {line.inv_item_kode && (
 751:                               <p className={`text-[10px] mt-1 leading-snug ${waNum > 0 ? 'text-[var(--color-muted)]' : 'text-amber-700 dark:text-amber-300'}`}>
 752:                                 {waNum > 0
 753:                                   ? `WA Cabang: ${formatRupiah(waNum)} (kosongkan agar otomatis, atau isi ≤ WA)`
 754:                                   : 'WA Cabang Rp 0 — isi manual jika item Ghost Movement tanpa riwayat OUT gudang'}
 755:                               </p>
 756:                             )}
 757:                           </td>
 758:                           <td className="px-2 py-2">
 759:                             <input
 760:                               type="text"
 761:                               className={inputBase}
 762:                               placeholder="Catatan baris (opsional)..."
 763:                               value={line.keterangan || ''}
 764:                               onChange={(e) => setLine(idx, 'keterangan', e.target.value)}
 765:                             />
 766:                           </td>
 767:                           <td className="px-2 py-2 text-center">
 768:                             {form.lines.length > 1 && (
 769:                               <button
 770:                                 type="button"
 771:                                 className="text-[var(--color-red)] opacity-50 hover:opacity-100 hover:bg-[var(--color-red-light)] p-1.5 rounded-md transition-all"
 772:                                 onClick={() => removeLine(idx)}
 773:                                 title="Hapus baris"
 774:                               >
 775:                                 <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
 776:                                   <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
 777:                                 </svg>
 778:                               </button>
 779:                             )}
 780:                           </td>
 781:                         </tr>
 782:                       );
 783:                     })}
 784:                   </tbody>
 785:                 </table>
 786:               </div>
 787:               <p className="text-[11px] text-[var(--color-muted)] mt-2">
 788:                 Jika Harga Satuan dikosongkan, sistem otomatis memakai biaya rata-rata cabang (WA) atau riwayat harga keluar terakhir. Nilai override tidak boleh melebihi biaya historis cabang.
 789:               </p>
 790:             </div>
 791:           </div>
 792:         </fieldset>
 793:       </Modal>
 794: 
 795:       {/* ── Modal Konfirmasi Void ── */}
 796:       <Modal
 797:         isOpen={voidModalOpen}
 798:         onClose={() => setVoidModalOpen(false)}
 799:         title="Konfirmasi Pembatalan Retur Proyek"
 800:         size="sm"
 801:         closeOnBackdrop={false}
 802:         closeOnEscape={false}
 803:         footer={
 804:           <div className="flex gap-2 justify-end w-full">
 805:             <Button variant="secondary" onClick={() => setVoidModalOpen(false)}>Kembali</Button>
 806:             <Button
 807:               variant="danger"
 808:               onClick={handleVoidConfirm}
 809:             >
 810:               Ya, Batalkan Retur
 811:             </Button>
 812:           </div>
 813:         }
 814:       >
 815:         <div className="space-y-4">
 816:           <p className="text-sm text-[var(--color-text)]">
 817:             Anda akan membatalkan retur material proyek{' '}
 818:             <span className="font-mono-num font-bold">{voidRow?.kode}</span>. Aksi ini akan mengurangi kembali stok gudang dan membalikkan jurnal terkait secara permanen.
 819:           </p>
 820:           <div>
 821:             <label className="block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider">
 822:               Alasan Pembatalan <span className="text-[var(--color-error)]">*</span>
 823:             </label>
 824:             <input
 825:               type="text"
 826:               className={inputBase}
 827:               value={voidReason}
 828:               placeholder="Harap masukkan alasan pembatalan..."
 829:               onChange={(e) => setVoidReason(e.target.value)}
 830:               autoFocus
 831:             />
 832:           </div>
 833:         </div>
 834:       </Modal>
 835:     </div>
 836:   );
 837: }
```
