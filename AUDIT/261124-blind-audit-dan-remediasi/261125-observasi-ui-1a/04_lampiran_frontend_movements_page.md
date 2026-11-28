# Lampiran 04 — Pola Halaman Mutasi Inventori Eksisting (`InventoryMovementsPage.jsx`)

Berkas ini memuat isi utuh verbatim `frontend-v2/src/pages/InventoryMovementsPage.jsx` (baris 1–546, tanpa `...`) sebagai rujukan pola state/form input, dropdown proyek/lokasi/item, tabel riwayat & badge status, modal Void dengan `void_reason`, serta penanganan error HTTP & toast.

```jsx
   1: import { getLocalDateStr, formatDate } from '../utils/date';
   2: import { CurrencyInput } from '../components/ui';
   3: // [FULL FROZEN FILE]
   4: // [AI CONTEXT] ACTIVE DATABASE TABLES:
   5: // Master Reference: inv_movements (kode, tgl_transaksi, jenis, ref_dokumen, status, cost_center, keterangan, location_kode, link_01)
   6: // Transaction Lines: inv_movement_lines (inv_item_kode, qty, harga_satuan, no_lot, expired_date, keterangan)
   7: import { useState, useEffect, useCallback } from 'react';
   8: import { Card, DataTable, Button, Modal, SearchableSelect } from '../components/ui';
   9: import { useToast } from '../context/ToastContext';
  10: import { getInventoryMovements, createInventoryMovement, getInventoryItems, getInventoryLocations, voidInventoryMovement, previewMovementVoucher, printMovementVoucher } from '../api/inventory';
  11: import { getProjects } from '../api/project';
  12: import { useUnsaved } from '../context/UnsavedContext';
  13: import { TX, INV_JENIS } from '../api/enums';
  14: 
  15: /* ==============================================================================
  16:  * [CONSOLIDATED TO src/utils/date]
  17:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
  18:  * const formatDate = (d) => {
  19:  *   if (!d) return '—';
  20:  *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
  21:  * };
  22:  * ============================================================================== */
  23: 
  24: const today = () => getLocalDateStr();
  25: 
  26: // ─── Design tokens ──────────────────────────────────────────────────────────
  27: const inputBase = [
  28:   'w-full px-2.5 py-1.5 rounded-md text-sm',
  29:   'bg-[var(--color-card)] border border-[var(--color-border)]',
  30:   'text-[var(--color-text)] placeholder:text-[var(--color-disabled)]',
  31:   'focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] focus:border-[var(--color-primary)]',
  32:   'transition-all duration-150',
  33: ].join(' ');
  34: 
  35: const JENIS_OPTIONS = [
  36:   { value: 'IN',       label: 'Barang Masuk',   cls: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' },
  37:   { value: 'OUT',      label: 'Barang Keluar',  cls: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]' },
  38:   { value: 'ADJ+',     label: 'Adjust Masuk',   cls: 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]' },
  39:   { value: 'ADJ-',     label: 'Adjust Keluar',  cls: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]' },
  40:   { value: 'TRANSFER', label: 'Transfer Gudang', cls: 'bg-[var(--color-primary-light)] text-[var(--color-primary-dark)]' },
  41: ];
  42: 
  43: const JENIS_MAP = Object.fromEntries(JENIS_OPTIONS.map((j) => [j.value, j]));
  44: 
  45: const STATUS_COLORS = {
  46:   POSTED: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
  47:   VOID: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
  48: };
  49: 
  50: const emptyLine = () => ({ inv_item_kode: '', qty: '', harga_satuan: '', no_lot: '', expired_date: '', keterangan: '' });
  51: 
  52: const createInitialForm = () => ({
  53:   tgl_transaksi: today(), jenis: 'IN', location_kode: '', target_location_kode: '', cost_center: '', target_cost_center: '',
  54:   keterangan: '', no_referensi: '', lines: [emptyLine()]
  55: });
  56: 
  57: export default function InventoryMovementsPage() {
  58:   const { toast } = useToast();
  59:   const [rows, setRows]           = useState([]);
  60:   const [items, setItems]         = useState([]);
  61:   const [locations, setLocations] = useState([]);
  62:   const [projects, setProjects]   = useState([]);
  63:   const [loading, setLoading]     = useState(true);
  64:   const [modalOpen, setModalOpen] = useState(false);
  65:   const [saving, setSaving]       = useState(false);
  66:   const [voiding, setVoiding]     = useState(null);
  67:   const [voidModalOpen, setVoidModalOpen] = useState(false);
  68:   const [voidRow, setVoidRow]     = useState(null);
  69:   const [voidReason, setVoidReason] = useState('');
  70:   
  71:   const [printOpen, setPrintOpen] = useState(false);
  72:   const [printData, setPrintData] = useState(null);
  73:   const [printing, setPrinting] = useState(false);
  74: 
  75:   const [fromDate, setFromDate]   = useState('');
  76:   const [toDate, setToDate]       = useState('');
  77:   const [jenisFilter, setJenisFilter] = useState('');
  78: 
  79:   const [form, setForm] = useState(createInitialForm);
  80:   const { isDirty, setIsDirty } = useUnsaved();
  81: 
  82:   useEffect(() => {
  83:     const timer = window.setTimeout(() => {
  84:       if (modalOpen) {
  85:         setIsDirty(JSON.stringify(form) !== JSON.stringify(createInitialForm()));
  86:       } else {
  87:         setIsDirty(false);
  88:       }
  89:     }, 0);
  90:     return () => window.clearTimeout(timer);
  91:   }, [form, modalOpen, setIsDirty]);
  92: 
  93:   const load = useCallback(() => {
  94:     setLoading(true);
  95:     const params = {};
  96:     if (fromDate) params.from = fromDate;
  97:     if (toDate)   params.to   = toDate;
  98:     if (jenisFilter) params.jenis = jenisFilter;
  99:     
 100:     // Load reference data once
 101:     if (items.length === 0) getInventoryItems().then(r => setItems(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
 102:     if (locations.length === 0) getInventoryLocations().then(r => setLocations(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
 103:     if (projects.length === 0) getProjects().then(r => setProjects(Array.isArray(r) ? r : (r.data || []))).catch(() => {});
 104:     
 105:     getInventoryMovements(params)
 106:       .then((mvs) => setRows(Array.isArray(mvs) ? mvs : (mvs.data || [])))
 107:       .catch((e) => toast(e?.message || 'Gagal memuat mutasi', 'error'))
 108:       .finally(() => setLoading(false));
 109:   }, [fromDate, toDate, jenisFilter, toast, items.length, locations.length, projects.length]);
 110: 
 111:   useEffect(() => {
 112:     const timer = window.setTimeout(load, 0);
 113:     return () => window.clearTimeout(timer);
 114:   }, [load]);
 115: 
 116:   const setLine = (idx, field, val) =>
 117:     setForm((prev) => ({ ...prev, lines: prev.lines.map((l, i) => i === idx ? { ...l, [field]: val } : l) }));
 118: 
 119:   const addLine = () => setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
 120:   const removeLine = (idx) => setForm((p) => {
 121:     if (p.lines.length <= 1) return p;
 122:     return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
 123:   });
 124: 
 125:   const openCreate = () => {
 126:     setForm(createInitialForm());
 127:     setModalOpen(true);
 128:   };
 129: 
 130:   const handleSave = async () => {
 131:     if (!form.location_kode) { toast('Lokasi gudang asal wajib dipilih', 'error'); return; }
 132:     if (form.jenis === 'TRANSFER' && !form.target_location_kode) { toast('Lokasi gudang tujuan wajib dipilih untuk transfer', 'error'); return; }
 133:     if (form.jenis === 'TRANSFER' && form.target_location_kode === form.location_kode) { toast('Lokasi gudang asal dan tujuan tidak boleh sama', 'error'); return; }
 134:     
 135:     const isMasuk = ['IN', 'ADJ+'].includes(form.jenis);
 136:     const invalid = form.lines.some((l) => !l.inv_item_kode || !l.qty || parseFloat(l.qty) <= 0 || (isMasuk && (!l.harga_satuan || parseFloat(l.harga_satuan) < 0)));
 137:     
 138:     if (invalid) { 
 139:       toast(isMasuk ? 'Semua baris wajib diisi (termasuk harga satuan untuk barang masuk)' : 'Item dan qty wajib diisi', 'error'); 
 140:       return; 
 141:     }
 142:     
 143:     setSaving(true);
 144:     try {
 145:       await createInventoryMovement({
 146:         tgl_transaksi: form.tgl_transaksi,
 147:         jenis: form.jenis,
 148:         location_kode: form.location_kode,
 149:         target_location_kode: form.target_location_kode || null,
 150:         cost_center: form.cost_center || null,
 151:         target_cost_center: form.target_cost_center || null,
 152:         keterangan: form.keterangan || null,
 153:         ref_dokumen: form.no_referensi || null,
 154:         lines: form.lines.map(l => ({
 155:           inv_item_kode: String(l.inv_item_kode),
 156:           qty: parseFloat(l.qty),
 157:           harga_satuan: l.harga_satuan ? parseFloat(l.harga_satuan) : undefined,
 158:           no_lot: l.no_lot || undefined,
 159:           expired_date: l.expired_date || undefined,
 160:           keterangan: l.keterangan || undefined,
 161:         }))
 162:       });
 163:       toast('Mutasi berhasil dicatat', 'success');
 164:       setModalOpen(false);
 165:       load();
 166:     } catch (e) {
 167:       toast(e?.message || 'Gagal menyimpan mutasi', 'error');
 168:     } finally {
 169:       setSaving(false);
 170:     }
 171:   };
 172: 
 173:   const openVoidModal = (row) => {
 174:     setVoidRow(row);
 175:     setVoidReason('');
 176:     setVoidModalOpen(true);
 177:   };
 178: 
 179:   const handleVoidConfirm = async () => {
 180:     if (!voidReason.trim()) { toast('Alasan pembatalan wajib diisi', 'error'); return; }
 181:     setVoiding(voidRow.kode);
 182:     setVoidModalOpen(false);
 183:     try {
 184:       await voidInventoryMovement(voidRow.kode, { void_reason: voidReason });
 185:       toast('Mutasi berhasil dibatalkan', 'success');
 186:       load();
 187:     } catch (e) {
 188:       toast(e?.message || 'Gagal membatalkan mutasi', 'error');
 189:     } finally {
 190:       setVoiding(null);
 191:     }
 192:   };
 193: 
 194:   const locMap = Object.fromEntries(locations.map((l) => [l.kode, l]));
 195: 
 196:   const columns = [
 197:     { key: 'tgl_transaksi', label: 'Tanggal', width: '110px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-text)]">{formatDate(v)}</span> },
 198:     { key: 'kode', label: 'No. Mutasi', width: '130px', render: (v) => <span className="font-mono-num text-xs font-bold text-[var(--color-primary)]">{v || '—'}</span> },
 199:     { key: 'ref_dokumen', label: 'No. Ref', width: '130px', render: (v) => <span className="font-mono-num text-xs">{v || '—'}</span> },
 200:     { key: 'location_kode', label: 'Lokasi', width: '140px', render: (v) => <span className="text-xs font-medium">{locMap[v]?.nama || v || '—'}</span> },
 201:     {
 202:       key: 'jenis', label: 'Jenis', width: '120px',
 203:       render: (v) => {
 204:         const j = JENIS_MAP[v] || { label: v, cls: 'bg-[var(--color-border)] text-[var(--color-muted)]' };
 205:         return <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${j.cls}`}>{j.label}</span>;
 206:       },
 207:     },
 208:     {
 209:       key: 'status', label: 'Status', width: '90px',
 210:       render: (v) => <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold tracking-wider ${STATUS_COLORS[v] || ''}`}>{v}</span>,
 211:     },
 212:     {
 213:       key: 'keterangan', label: 'Keterangan & Proyek',
 214:       render: (v, row) => (
 215:         <div className="flex items-center gap-1.5 flex-wrap">
 216:           {row.cost_center && (
 217:             <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]">
 218:               🏗️ {row.cost_center}
 219:             </span>
 220:           )}
 221:           <span className="text-sm text-[var(--color-muted)]">{v || '—'}</span>
 222:         </div>
 223:       ),
 224:     },
 225:     {
 226:       key: '_actions', label: '', width: '150px',
 227:       render: (_, row) => (
 228:         <div className="flex gap-1 justify-end">
 229:           <Button size="sm" variant="ghost" onClick={() => { setPrintData(row); setPrintOpen(true); }} className="text-[var(--color-blue-dark)] hover:bg-[var(--color-blue-light)]">📄 Cetak</Button>
 230:           {row.status === TX.POSTED && (
 231:             <Button size="sm" variant="ghost" onClick={() => openVoidModal(row)} loading={voiding === row.kode}
 232:               className="text-[var(--color-red)] hover:bg-[var(--color-red-light)] hover:text-[var(--color-red-dark)]">Batalkan</Button>
 233:           )}
 234:         </div>
 235:       ),
 236:     },
 237:   ];
 238: 
 239:   const isMasuk = ['IN', 'ADJ+'].includes(form.jenis);
 240: 
 241:   return (
 242:     <div className="space-y-5">
 243:       {/* ── Header ── */}
 244:       <div className="flex items-center justify-between">
 245:         <div>
 246:           <h2 className="text-2xl font-black tracking-tight text-[var(--color-text)]">Mutasi Barang</h2>
 247:           <p className="text-sm text-[var(--color-muted)] mt-1 font-medium">Riwayat pergerakan stok: penerimaan, pengeluaran, penyesuaian — INV-03</p>
 248:         </div>
 249:         <Button onClick={openCreate} className="shadow-md hover:shadow-lg transition-shadow">
 250:           <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4"/></svg>
 251:           Catat Mutasi
 252:         </Button>
 253:       </div>
 254: 
 255:       {/* ── Filter Bar ── */}
 256:       <Card padding="none" className="border border-[var(--color-border)] shadow-sm overflow-hidden">
 257:         <div className="flex items-center gap-3 px-4 py-3 border-b border-[var(--color-border)] flex-wrap bg-[var(--color-bg)]">
 258:           <div className="flex items-center gap-2">
 259:             <label className="text-xs font-semibold text-[var(--color-muted)]">Periode:</label>
 260:             <input type="date" className={inputBase} style={{ width: 140 }} value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
 261:             <span className="text-[var(--color-muted)]">-</span>
 262:             <input type="date" className={inputBase} style={{ width: 140 }} value={toDate} onChange={(e) => setToDate(e.target.value)} />
 263:           </div>
 264:           <div className="flex items-center gap-2 ml-4">
 265:             <label className="text-xs font-semibold text-[var(--color-muted)]">Jenis:</label>
 266:             <select className={inputBase} style={{ width: 160 }} value={jenisFilter} onChange={(e) => setJenisFilter(e.target.value)}>
 267:               <option value="">Semua Jenis</option>
 268:               {JENIS_OPTIONS.map((j) => <option key={j.value} value={j.value}>{j.label}</option>)}
 269:             </select>
 270:           </div>
 271:           {(fromDate || toDate || jenisFilter) && (
 272:             <Button variant="ghost" size="sm" onClick={() => { setFromDate(''); setToDate(''); setJenisFilter(''); }}>Reset Filter</Button>
 273:           )}
 274:           <span className="text-xs text-[var(--color-muted)] ml-auto font-medium">
 275:             {rows.length} mutasi ditemukan
 276:           </span>
 277:         </div>
 278:         <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada data mutasi barang pada periode ini." />
 279:       </Card>
 280: 
 281:       {/* ── Modal Cetak ── */}
 282:       <Modal isOpen={printOpen} onClose={() => setPrintOpen(false)} title="Cetak Surat Jalan / Bukti Mutasi" size="sm"
 283:         footer={
 284:           <div className="flex justify-end gap-2 w-full">
 285:             <Button variant="secondary" onClick={() => setPrintOpen(false)}>Batal</Button>
 286:             <Button 
 287:               variant="secondary"
 288:               onClick={async () => {
 289:                 if (!printData) return;
 290:                 setPrinting(true);
 291:                 try { await previewMovementVoucher(printData.kode); }
 292:                 catch (e) { toast(e?.message || 'Gagal preview', 'error'); }
 293:                 finally { setPrinting(false); }
 294:               }} 
 295:               disabled={printing}
 296:             >
 297:               Lihat PDF
 298:             </Button>
 299:             <Button 
 300:               variant="primary"
 301:               onClick={async () => {
 302:                 if (!printData) return;
 303:                 setPrinting(true);
 304:                 try {
 305:                   await printMovementVoucher(printData.kode);
 306:                   toast('Mencetak dokumen...', 'success');
 307:                   setPrintOpen(false);
 308:                   load();
 309:                 } catch (e) { toast(e?.message || 'Gagal cetak', 'error'); }
 310:                 finally { setPrinting(false); }
 311:               }} 
 312:               loading={printing} disabled={printing}
 313:             >
 314:               Cetak Resmi
 315:             </Button>
 316:           </div>
 317:         }
 318:       >
 319:         <fieldset disabled={printing} className="border-none p-0 m-0 w-full">
 320:           <div className="space-y-3">
 321:             <p className="text-sm text-[var(--color-muted)] mb-2">Cetak bukti mutasi (Surat Jalan / Receiving Note) untuk keperluan tanda terima fisik.</p>
 322:             <p className="text-xs text-[var(--color-muted)]">Identitas pencetak dicatat otomatis dari sesi login aktif.</p>
 323:           </div>
 324:         </fieldset>
 325:       </Modal>
 326: 
 327:       {/* ── Create Modal ── */}
 328:       <Modal isOpen={modalOpen} onClose={() => {
 329:           if (isDirty && !window.confirm("Ada perubahan yang belum disimpan. Yakin ingin menutup?")) return;
 330:           setModalOpen(false);
 331:         }}
 332:         title="Catat Mutasi Barang" size="lg" closeOnBackdrop={false} closeOnEscape={false}
 333:         footer={
 334:           <div className="flex gap-2 justify-end w-full">
 335:             <Button variant="secondary" onClick={() => {
 336:               if (isDirty && !window.confirm("Ada perubahan yang belum disimpan. Yakin ingin menutup?")) return;
 337:               setModalOpen(false);
 338:             }}>Batal</Button>
 339:             <Button onClick={handleSave} loading={saving} disabled={saving}>Simpan & Posting</Button>
 340:           </div>
 341:         }
 342:       >
 343:         {/* Uji 22: fieldset disabled saat saving untuk mencegah double-submit */}
 344:         <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
 345:         <div className="space-y-4">
 346:           <div className="grid grid-cols-2 md:grid-cols-4 gap-3 border-b border-[var(--color-border)] pb-4">
 347:             <div>
 348:               <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Tanggal Transaksi <span className="text-[var(--color-error)]">*</span></label>
 349:               <input type="date" className={inputBase} value={form.tgl_transaksi}
 350:                 onChange={(e) => setForm((p) => ({ ...p, tgl_transaksi: e.target.value }))} />
 351:             </div>
 352:             <div>
 353:               <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Lokasi Gudang Asal <span className="text-[var(--color-error)]">*</span></label>
 354:               <select className={inputBase} value={form.location_kode}
 355:                 onChange={(e) => setForm((p) => ({ ...p, location_kode: e.target.value }))}>
 356:                 <option value="">-- Pilih Lokasi --</option>
 357:                 {locations.filter(l => l.is_active !== 0).map((l) => <option key={l.kode} value={l.kode}>{l.nama}</option>)}
 358:               </select>
 359:             </div>
 360:             <div>
 361:               <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Jenis Mutasi <span className="text-[var(--color-error)]">*</span></label>
 362:               <select className={inputBase} value={form.jenis}
 363:                 onChange={(e) => setForm((p) => ({ ...p, jenis: e.target.value }))}>
 364:                 {JENIS_OPTIONS.map((j) => <option key={j.value} value={j.value}>{j.label}</option>)}
 365:               </select>
 366:             </div>
 367:             <div>
 368:               <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">No. Ref Dokumen</label>
 369:               <input type="text" className={inputBase} value={form.no_referensi} placeholder="opsional"
 370:                 onChange={(e) => setForm((p) => ({ ...p, no_referensi: e.target.value }))} />
 371:             </div>
 372:             {form.jenis === 'ADJ+' && (
 373:               <div className="col-span-2 md:col-span-4 rounded-md px-3 py-2 text-xs bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-blue-200">
 374:                 <strong>Adjust Masuk:</strong> Hanya untuk temuan kelebihan fisik stok nyata (dicatat ke Pendapatan Lain-lain). Untuk membatalkan Adjust Keluar yang salah input, gunakan tombol <strong>Batalkan (Void)</strong> pada daftar mutasi.
 375:               </div>
 376:             )}
 377:             {form.jenis === 'ADJ-' && (
 378:               <div className="col-span-2 md:col-span-4 rounded-md px-3 py-2 text-xs bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-amber-200">
 379:                 <strong>Adjust Keluar:</strong> Mencatat barang rusak, susut, atau hilang ke Akun Beban Selisih Persediaan (terpisah dari HPP reguler).
 380:               </div>
 381:             )}
 382:             {form.jenis === 'TRANSFER' && (
 383:               <div className="col-span-2">
 384:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Lokasi Gudang Tujuan <span className="text-[var(--color-error)]">*</span></label>
 385:                 <select className={inputBase} value={form.target_location_kode}
 386:                   onChange={(e) => setForm((p) => ({ ...p, target_location_kode: e.target.value }))}>
 387:                   <option value="">-- Pilih Lokasi Tujuan --</option>
 388:                   {locations.filter(l => l.is_active !== 0 && l.kode !== form.location_kode).map((l) => <option key={l.kode} value={l.kode}>{l.nama}</option>)}
 389:                 </select>
 390:               </div>
 391:             )}
 392:             {form.jenis === 'OUT' && (
 393:               <div className="col-span-2">
 394:                 <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
 395:                   Proyek Tujuan (Cost Center)
 396:                 </label>
 397:                 <select
 398:                   className={inputBase}
 399:                   value={form.cost_center || ''}
 400:                   onChange={(e) => setForm((p) => ({ ...p, cost_center: e.target.value }))}
 401:                 >
 402:                   <option value="">-- Pemakaian Umum (Tanpa Beban Proyek) --</option>
 403:                   {projects.map((p) => (
 404:                     <option key={p.kode} value={p.kode}>
 405:                       {p.kode} - {p.nama}
 406:                     </option>
 407:                   ))}
 408:                 </select>
 409:                 {form.cost_center ? (
 410:                   <p className="text-[11px] text-[var(--color-emerald)] mt-1 font-medium">
 411:                     ⚡ Otomatis dibebankan ke HPP Proyek ({form.cost_center})
 412:                   </p>
 413:                 ) : (
 414:                   <p className="text-[11px] text-[var(--color-muted)] mt-1">
 415:                     Didebet ke Beban HPP Umum Workshop/Gudang
 416:                   </p>
 417:                 )}
 418:               </div>
 419:             )}
 420:             <div className={['TRANSFER', 'OUT'].includes(form.jenis) ? 'col-span-2' : 'col-span-4'}>
 421:               <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">Keterangan Tambahan</label>
 422:               <input type="text" className={inputBase} value={form.keterangan} placeholder="Catatan mutasi..."
 423:                 onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
 424:             </div>
 425:           </div>
 426: 
 427:           <div>
 428:             <div className="flex items-center justify-between mb-2">
 429:               <div>
 430:                 <span className="text-sm font-semibold text-[var(--color-text)]">Daftar Item Fisik</span>
 431:                 <span className="ml-2 text-[11px] font-medium text-[var(--color-primary)] bg-[var(--color-primary-light)] px-2 py-0.5 rounded">
 432:                   Item JASA otomatis disaring (Poka-Yoke)
 433:                 </span>
 434:               </div>
 435:               <Button size="sm" variant="secondary" onClick={addLine}>+ Tambah Baris</Button>
 436:             </div>
 437:             <div className="overflow-x-auto rounded border border-[var(--color-border)]">
 438:               <table className="w-full text-sm">
 439:                 <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold">
 440:                   <tr>
 441:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item <span className="text-[var(--color-error)]">*</span></th>
 442:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 100 }}>Qty <span className="text-[var(--color-error)]">*</span></th>
 443:                     {isMasuk && (
 444:                       <>
 445:                         <th className="px-3 py-2 border-b border-[var(--color-border)] text-right" style={{ width: 140 }}>Harga Satuan (Rp) *</th>
 446:                         <th className="px-3 py-2 border-b border-[var(--color-border)] text-left" style={{ width: 130 }}>No. Lot / Batch</th>
 447:                         <th className="px-3 py-2 border-b border-[var(--color-border)] text-left" style={{ width: 130 }}>Expired Date</th>
 448:                       </>
 449:                     )}
 450:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Keterangan</th>
 451:                     <th className="px-2 py-2 border-b border-[var(--color-border)]" style={{ width: 40 }}></th>
 452:                   </tr>
 453:                 </thead>
 454:                 <tbody className="divide-y divide-[var(--color-border)]">
 455:                   {form.lines.map((line, idx) => {
 456:                     const selItem = items.find((i) => String(i.kode) === String(line.inv_item_kode));
 457:                     return (
 458:                       <tr key={idx} className="hover:bg-[var(--color-bg)] transition-colors">
 459:                         <td className="px-2 py-2">
 460:                           <SearchableSelect 
 461:                             value={line.inv_item_kode || ''}
 462:                             onChange={(val) => setLine(idx, 'inv_item_kode', val)}
 463:                             options={items
 464:                               .filter(i => i.is_active !== 0 && i.jenis !== INV_JENIS.JASA)
 465:                               .map(i => ({ value: String(i.kode), label: `${i.kode} - ${i.nama} (${i.stok_qty ?? 0} ${i.satuan || ''})` }))}
 466:                             placeholder="-- Pilih Item Fisik --"
 467:                           />
 468:                         </td>
 469:                         <td className="px-2 py-2 relative">
 470:                           <CurrencyInput  min="0" step="any" className={`${inputBase} text-right font-mono-num pr-8`}
 471:                             value={line.qty} placeholder="0"
 472:                             onChange={(e) => setLine(idx, 'qty', e.target.value)} />
 473:                           {selItem?.satuan && <span className="absolute right-4 top-1/2 -translate-y-1/2 text-[10px] text-[var(--color-muted)]">{selItem.satuan}</span>}
 474:                         </td>
 475:                         {isMasuk && (
 476:                           <>
 477:                             <td className="px-2 py-2">
 478:                               <CurrencyInput  min="0" step="1" className={`${inputBase} text-right font-mono-num`}
 479:                                 value={line.harga_satuan} placeholder="0"
 480:                                 onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)} />
 481:                             </td>
 482:                             <td className="px-2 py-2">
 483:                               <input type="text" className={inputBase} placeholder="LOT default"
 484:                                 value={line.no_lot || ''}
 485:                                 onChange={(e) => setLine(idx, 'no_lot', e.target.value)} />
 486:                             </td>
 487:                             <td className="px-2 py-2">
 488:                               <input type="date" className={inputBase}
 489:                                 value={line.expired_date || ''}
 490:                                 onChange={(e) => setLine(idx, 'expired_date', e.target.value)} />
 491:                             </td>
 492:                           </>
 493:                         )}
 494:                         <td className="px-2 py-2">
 495:                           <input type="text" className={inputBase} placeholder="Catatan baris..."
 496:                             value={line.keterangan || ''}
 497:                             onChange={(e) => setLine(idx, 'keterangan', e.target.value)} />
 498:                         </td>
 499:                         <td className="px-2 py-2 text-center">
 500:                           {form.lines.length > 1 && (
 501:                             <button className="text-[var(--color-red)] opacity-50 hover:opacity-100 hover:bg-[var(--color-red-light)] p-1.5 rounded-md transition-all" 
 502:                               onClick={() => removeLine(idx)} title="Hapus baris">
 503:                               <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
 504:                             </button>
 505:                           )}
 506:                         </td>
 507:                       </tr>
 508:                     );
 509:                   })}
 510:                 </tbody>
 511:               </table>
 512:             </div>
 513:             {isMasuk && (
 514:               <p className="text-[10px] text-[var(--color-muted)] mt-2 italic font-medium">
 515:                 * Harga satuan diperlukan untuk menghitung nilai penambahan aset persediaan (WA diupdate otomatis). No. Lot default dibuat jika kosong.
 516:               </p>
 517:             )}
 518:           </div>
 519:         </div>
 520:         </fieldset>
 521:       </Modal>
 522: 
 523:       {/* ── Void Confirmation Modal ── */}
 524:       <Modal isOpen={voidModalOpen} onClose={() => setVoidModalOpen(false)}
 525:         title="Konfirmasi Pembatalan" size="sm" closeOnBackdrop={false} closeOnEscape={false}
 526:         footer={
 527:           <div className="flex gap-2 justify-end w-full">
 528:             <Button variant="secondary" onClick={() => setVoidModalOpen(false)}>Kembali</Button>
 529:             <Button onClick={handleVoidConfirm} className="bg-[var(--color-red)] text-white hover:bg-[var(--color-red-dark)]">Ya, Batalkan Mutasi</Button>
 530:           </div>
 531:         }
 532:       >
 533:         <div className="space-y-4">
 534:           <p className="text-sm text-[var(--color-text)]">
 535:             Anda akan membatalkan mutasi <span className="font-mono-num font-bold">{voidRow?.kode}</span>. Aksi ini akan mengembalikan stok ke posisi semula secara permanen.
 536:           </p>
 537:           <div>
 538:             <label className="block text-xs font-bold text-[var(--color-muted)] mb-1 uppercase tracking-wider">Alasan Pembatalan <span className="text-[var(--color-error)]">*</span></label>
 539:             <input type="text" className={inputBase} value={voidReason} placeholder="Harap masukkan alasan..."
 540:               onChange={(e) => setVoidReason(e.target.value)} autoFocus />
 541:           </div>
 542:         </div>
 543:       </Modal>
 544:     </div>
 545:   );
 546: }
```
