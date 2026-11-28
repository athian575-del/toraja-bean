# LAMPIRAN 04 — KODE VERBATIM `frontend-v2/src/pages/PurchaseInvoicesPage.jsx`

Status berkas:
- **TERDAFTAR di `00_SYSTEMATRIBUT\frozen_list.txt` baris 73** (`frontend-v2\src\pages\PurchaseInvoicesPage.jsx`).
- Atribut OS: `IsReadOnly=False`.

---

## 1. `emptyLine` & State Form (baris 77–115)

```jsx
77: // BUG-002 fix: field 'deskripsi' dipertahankan sebagai internal state UI untuk UX,
78: // tetapi di-map ke 'keterangan' saat dikirim ke backend (sesuai InvoiceLineBody.keterangan).
79: const emptyLine = () => ({ deskripsi: '', jumlah: '1', satuan: '', harga_satuan: '', inv_item_kode: '', item_jenis: '', coa_kode: '' });
80: 
81: export default function PurchaseInvoicesPage() {
82:   const { toast } = useToast();
83:   const { settings: appSettings } = useAppContext();
84:   const [settings, setSettings] = useState(null);
85:   const invEnabled = String(settings?.inv_enabled ?? appSettings?.inv_enabled ?? '0').trim() === '1';
86:   const [taxRates, setTaxRates] = useState([]);
87:   const [projects, setProjects] = useState([]);
88:   const [locations, setLocations] = useState([]);
89:   const [paymentTerms, setPaymentTerms] = useState([]);
90:   const [purchaseOrders, setPurchaseOrders] = useState([]);
91:   const [selectedVendor, setSelectedVendor] = useState(null);
92:   const vendorMapRef = useRef(new Map());
93:   const [summary, setSummary] = useState(null);
94:   const [loading, setLoading] = useState(true);
95:   const [rows, setRows] = useState([]);
96: 
97:   const [detailOpen, setDetailOpen] = useState(false);
98:   const [detailData, setDetailData] = useState(null);
99:   const [detailLoading, setDetailLoading] = useState(false);
100:   const [documentAction, setDocumentAction] = useState('');
101: 
102:   const [createOpen, setCreateOpen] = useState(false);
103:   const [saving, setSaving] = useState(false);
104:   const [errors, setErrors] = useState([]);
105:   const [bankStatements, setBankStatements] = useState([]);
106:   const [headerExpanded, setHeaderExpanded] = useState(true);
107:   const [form, setForm] = useState({
108:     vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
109:     keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
110:     no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
111:     cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
112:     is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
113:   });
```

---

## 2. `openCreate`, `setLine`, `addLine`, `removeLine` (baris 257–289 & 351–386)

```jsx
257:   const openCreate = () => {
258:     setSelectedVendor(null);
259:     setHeaderExpanded(true);
260:     setForm({
261:       vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
262:       keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
263:       no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
264:       cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
265:       is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
266:     });
267:     setErrors([]);
268:     setCreateOpen(true);
269:     loadBankStatements();
270:     getTaxRates().then(res => setTaxRates(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
271:     getProjects().then(res => setProjects(Array.isArray(res) ? res : (res.data || []))).catch(console.error);
272:     getSettings()
273:       .then((res) => {
274:         const st = res || {};
275:         setSettings(st);
276:         if (String(st?.inv_enabled ?? '0').trim() === '1') {
277:           getInventoryLocations().then(r => setLocations(Array.isArray(r) ? r : (r.data || []))).catch(console.error);
278:         } else {
279:           setLocations([]);
280:         }
281:       })
282:       .catch(console.error);
283:     getPaymentTerms().then(res => setPaymentTerms(Array.isArray(res) ? res : (res?.data || []))).catch(console.error);
284:     getPurchaseOrders().then(res => setPurchaseOrders(Array.isArray(res) ? res : (res?.data || []))).catch(console.error);
285:     getVendors({ limit: 100 }).then(res => {
286:       const all = Array.isArray(res) ? res : (res?.data || []);
287:       all.forEach(v => vendorMapRef.current.set(v.kode, v));
288:     }).catch(console.error);
289:   };
```
```jsx
351:   const setLine = (idx, field, val) =>
352:     setForm((prev) => ({ ...prev, lines: prev.lines.map((l, i) => i === idx ? { ...l, [field]: val } : l) }));
353: 
354:   const isLastLineIncomplete = Boolean(
355:     !form.lines.length ||
356:     !form.lines[form.lines.length - 1]?.inv_item_kode ||
357:     !form.lines[form.lines.length - 1]?.jumlah ||
358:     parseFloat(form.lines[form.lines.length - 1]?.jumlah) <= 0 ||
359:     !form.lines[form.lines.length - 1]?.harga_satuan ||
360:     parseFloat(form.lines[form.lines.length - 1]?.harga_satuan) <= 0
361:   );
362: 
363:   const addLine = () => {
364:     if (!form.vendor_kode) {
365:       toast('Pilih Vendor pada formulir header terlebih dahulu.', 'error');
366:       return;
367:     }
368:     // Validasi baris terakhir sebelum mengizinkan penambahan baris baru
369:     const lastLine = form.lines[form.lines.length - 1];
370:     if (lastLine) {
371:       const missing = [];
372:       if (!lastLine.inv_item_kode) missing.push('Master Barang/Jasa');
373:       if (!lastLine.jumlah || parseFloat(lastLine.jumlah) <= 0) missing.push('Qty');
374:       if (!lastLine.harga_satuan || parseFloat(lastLine.harga_satuan) <= 0) missing.push('Harga Satuan');
375: 
376:       if (missing.length > 0) {
377:         toast(`Lengkapi baris saat ini terlebih dahulu sebelum menambah baris baru (Kurang: ${missing.join(', ')}).`, 'error');
378:         return;
379:       }
380:     }
381:     setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
382:   };
383:   const removeLine = (idx) => setForm((p) => {
384:     if (p.lines.length <= 1) return p;
385:     return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
386:   });
```

---

## 3. `handleSave` (`create_invoice` & `create_instant_cash`, baris 418–540)

```jsx
418:   const handleSave = async () => {
419:     const newErrors = [];
420:     if (!form.vendor_kode) newErrors.push('Informasi Dokumen: Vendor wajib dipilih');
421:     if (!form.tanggal) newErrors.push('Informasi Dokumen: Tanggal faktur wajib diisi');
422:     if (form.jatuh_tempo && form.tanggal && form.jatuh_tempo < form.tanggal) {
423:       newErrors.push('Informasi Dokumen: Tanggal jatuh tempo tidak boleh mendahului tanggal faktur');
424:     }
425:     if (form.ppn_rate_kode && selectedVendor && !selectedVendor.is_pkp) {
426:       newErrors.push('Pajak: Vendor berstatus Non-PKP tidak dapat dikenakan PPN');
427:     }
428:     if (form.is_instant_cash && !form.ref_bank_index) {
429:       newErrors.push('Informasi Pembayaran: Mutasi bank STAGING (arah DB) wajib dipilih untuk pembelian tunai langsung');
430:     }
431:     // [SOLUSI-3] Guard penyeimbang nominal: cegah selisih moneter siluman sebelum panggil API
432:     if (form.is_instant_cash && selectedBs) {
433:       const bsNominal = parseFloat(selectedBs.nominal || 0); // nominal dari API /api/bank/statements sudah dalam Rupiah (via from_sen)
434:       const cashTarget = totalTagihan;
435:       if (Math.abs(cashTarget - bsNominal) > 0.005) {
436:         /* [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN: const fmtRp = (v) => v.toLocaleString('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }); */
437:         const fmtRp = formatRp;
438:         newErrors.push(
439:           `Nominal: Total belanja setelah pajak (${fmtRp(cashTarget)}) harus persis sama dengan nominal mutasi bank yang diklaim (${fmtRp(bsNominal)})`
440:         );
441:       }
442:     }
443: 
444:     // BUG-002 fix: Validasi per-baris yang komprehensif
445:     for (let i = 0; i < form.lines.length; i++) {
446:       const l = form.lines[i];
447:       const missing = [];
448:       // Wajib pilih Master Item — pengisian bebas/ad-hoc dikunci total agar COA terkelola otomatis via kategori
449:       if (!l.inv_item_kode) missing.push('Master Item (Wajib pilih barang/jasa)');
450:       if (invEnabled && l.inv_item_kode && l.item_jenis !== 'JASA' && !form.location_kode && !form.cost_center) {
451:         if (!newErrors.includes('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik')) {
452:           newErrors.push('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik');
453:         }
454:       }
455:       if (!l.jumlah || parseFloat(l.jumlah) <= 0) missing.push('Qty (harus > 0)');
456:       if (!l.harga_satuan || parseFloat(l.harga_satuan) <= 0) missing.push('Harga Satuan (harus > 0)');
457: 
458:       if (missing.length > 0) {
459:         newErrors.push(`Rincian Item (Baris ke-${i + 1}): Kurang ${missing.join(', ')}`);
460:         break; // Hentikan pengecekan baris selanjutnya jika baris ini sudah salah, agar layar tidak penuh error.
461:       }
462:     }
463: 
464:     if (newErrors.length > 0) {
465:       setErrors(newErrors);
466:       toast('Terdapat data yang belum lengkap, mohon periksa form.', 'error');
467:       return;
468:     }
469: 
470:     setErrors([]);
471:     setSaving(true);
472:     try {
473:       const activeTaxes = [form.ppn_rate_kode, form.pb1_rate_kode, form.wht_rate_kode].filter(Boolean);
474:       const linesPayload = form.lines.map((l) => {
475:         // BUG-002 fix: Hitung nominal dengan guard NaN agar tidak ada zero-value lines lolos
476:         const qty = parseFloat(l.jumlah) || 0;
477:         const hargaSat = parseFloat(l.harga_satuan) || 0;
478:         const nominal = qty * hargaSat;
479:         return {
480:           keterangan: l.deskripsi || '',          // UI 'deskripsi' → backend 'keterangan'
481:           nominal,                                   // Rupiah Decimal — backend to_sen() via Pydantic
482:           coa_kode: '',                         // Otomatis diselesaikan oleh backend dari inv_categories.coa_hpp_kode
483:           taxes: activeTaxes,
484:           inv_item_kode: l.inv_item_kode,
485:           qty,
486:           satuan: l.satuan || '',
487:           lot_id: l.lot_id || null,
488:         };
489:       });
490: 
491:       if (form.is_instant_cash) {
492:         await createInstantCashPurchase({
493:           vendor_kode: form.vendor_kode,
494:           no_invoice: form.no_invoice || '',
495:           tanggal: form.tanggal,
496:           tanggal_jatuh: form.jatuh_tempo || form.tanggal,
497:           keterangan: form.keterangan || '',
498:           no_surat_jalan: form.no_surat_jalan || '',
499:           no_ref_eksternal: form.no_ref_eksternal || '',
500:           no_faktur_pajak: form.no_faktur_pajak || '',
501:           po_kode: form.po_kode || null,
502:           cost_center: form.cost_center || null,
503:           mata_uang_kode: 'IDR',
504:           kurs: String(form.kurs || '1.00'),
505:           location_kode: invEnabled ? (form.location_kode || null) : null,
506:           payment_method_kode: form.ref_bank_index ? 'TRANSFER' : (form.payment_method_kode || 'TRANSFER'),
507:           tanggal_bayar: form.tanggal_bayar || form.tanggal,
508:           ref_bank_index: form.ref_bank_index,
509:           lines: linesPayload,
510:         });
511:         toast('Pembelian tunai langsung berhasil dicatat dan mutasi bank diklaim', 'success');
512:       } else {
513:         await createPurchaseInvoice({
514:           vendor_kode: form.vendor_kode,
515:           no_invoice: form.no_invoice || '',
516:           tanggal: form.tanggal,
517:           tanggal_jatuh: form.jatuh_tempo || '',
518:           keterangan: form.keterangan || '',
519:           no_surat_jalan: form.no_surat_jalan || '',
520:           no_ref_eksternal: form.no_ref_eksternal || '',
521:           no_faktur_pajak: form.no_faktur_pajak || '',
522:           po_kode: form.po_kode || null,
523:           cost_center: form.cost_center || null,
524:           default_coa_kode: form.default_coa_kode || '',
525:           mata_uang_kode: 'IDR',
526:           kurs: String(form.kurs || '1.00'),
527:           location_kode: invEnabled ? (form.location_kode || null) : null,
528:           lines: linesPayload,
529:         });
530:         toast('Invoice pembelian berhasil dibuat', 'success');
531:       }
532:       setCreateOpen(false);
533:       load();
534:     } catch (e) {
535:       toast(e?.message || 'Gagal menyimpan invoice', 'error');
536:     } finally {
537:       setSaving(false);
538:     }
539:   };
```

---

## 4. Modal Detail Faktur (baris 734–859)

```jsx
734:       {/* Detail Modal */}
735:       <Modal isOpen={detailOpen} onClose={() => { setDetailOpen(false); setDetailData(null); }} title="Detail Faktur Pembelian" size="lg"
736:         footer={
737:           detailData ? (
738:             <div className="flex w-full flex-wrap justify-end gap-2">
739:               <Button variant="secondary" size="sm" onClick={() => openSingleSlipPreview(detailData.kode)}>
740:                 📎 Cetak Slip Klip (A5)
741:               </Button>
742:               <Button size="sm" onClick={() => { setSelectedVoucherData(detailData); setVoucherPreviewOpen(true); }}>
743:                 📑 AP Voucher (A5)
744:               </Button>
745: 
746:               {detailData.status !== TX.VOID && (
747:                 detailData.status === TX.OUTSTANDING ? (
748:                   <Button variant="danger" size="sm" onClick={() => handleVoid(detailData.kode)} loading={voidLoading === detailData?.kode}>
749:                     Void Faktur
750:                   </Button>
751:                 ) : (
752:                   <span
753:                     className="text-xs text-[var(--color-muted)] flex items-center px-2.5 py-1 bg-[var(--color-bg)] rounded border border-[var(--color-border)]"
754:                     title="Faktur memiliki alokasi pembayaran. Batalkan voucher pembayaran terlebih dahulu di menu Pembayaran."
755:                   >
756:                     Faktur Terikat Pembayaran (Void Terkunci)
757:                   </span>
758:                 )
759:               )}
760:             </div>
761:           ) : null
762:         }
763:       >
764:         {detailLoading ? (
765:           <div className="text-center py-8 text-[var(--color-muted)]">Memuat…</div>
766:         ) : detailData ? (
767:           <div className="space-y-4">
768:             <div className="grid grid-cols-2 gap-3 text-sm">
769:               <div><span className="text-[var(--color-muted)]">Vendor</span><div className="font-medium">{detailData.vendor_nama || detailData.vendor_kode}</div></div>
770:               <div><span className="text-[var(--color-muted)]">No. Faktur</span><div className="font-mono-num font-medium">{detailData.kode}</div></div>
771:               <div><span className="text-[var(--color-muted)]">Tanggal</span><div>{formatDate(detailData.tanggal)}</div></div>
772:               <div><span className="text-[var(--color-muted)]">Jatuh Tempo</span><div>{formatDate(detailData.tanggal_jatuh)}</div></div>
773:               <div><span className="text-[var(--color-muted)]">Status</span>
774:                 <div><span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[detailData.status] || ''}`}>{detailData.status}</span></div>
775:               </div>
776:               <div>
777:                 <span className="text-[var(--color-muted)]">Verifikasi Nota Fisik</span>
778:                 <label className="flex items-center gap-2 mt-1 cursor-pointer select-none p-1.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] hover:border-[var(--color-primary)] transition-colors">
779:                   <input
780:                     type="checkbox"
781:                     className="h-4 w-4 rounded text-[var(--color-primary)] focus:ring-[var(--color-primary)] cursor-pointer"
782:                     checked={detailData.nota_fisik_status === 'ADA'}
783:                     disabled={detailData.status === TX.VOID || updatingNotaKode === detailData.kode}
784:                     onChange={(e) => handleToggleRowNotaFisik(detailData.kode, e.target.checked, detailData.nota_fisik_catatan)}
785:                   />
786:                   <span className={`text-xs font-semibold ${detailData.nota_fisik_status === 'ADA' ? 'text-[var(--color-green-dark)]' : 'text-[var(--color-muted)]'}`}>
787:                     {detailData.nota_fisik_status === 'ADA'
788:                       ? '✔ Nota Fisik Ada (Lengkap)'
789:                       : 'Belum Ada (Centang jika fisik diterima)'}
790:                   </span>
791:                 </label>
792:               </div>
793:               <div><span className="text-[var(--color-muted)]">Sisa Hutang</span><div className="font-mono-num font-bold text-[var(--color-red)]">{formatRp(detailData.sisa_hutang)}</div></div>
794:             </div>
795: 
796:             <div className="overflow-x-auto">
797:               <table className="w-full text-sm">
798:                 <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase">
799:                   <tr>
800:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item / Keterangan</th>
801:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Qty</th>
802:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Harga Sat.</th>
803:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Subtotal</th>
804:                   </tr>
805:                 </thead>
806:                 <tbody>
807:                   {(detailData.lines || []).map((l, i) => {
808:                     const lQty = parseFloat(l.qty) || 1;
809:                     const lNominal = Number(l.nominal) || 0;
810:                     const lDiskon = Number(l.nominal_diskon) || 0;
811:                     const lHargaSatuan = lNominal / lQty;
812:                     return (
813:                       <tr key={i} className="border-b border-[var(--color-border)]">
814:                         <td className="px-3 py-2">
815:                           <div className="font-medium text-[var(--color-fg)]">{l.inv_item_kode || '(Non-Inventori)'}</div>
816:                           <div className="text-xs text-[var(--color-muted)]">{l.keterangan}</div>
817:                           {lDiskon > 0 && (
818:                             <div className="text-xs text-[var(--color-red)] font-mono-num">
819:                               Diskon: -{formatRp(lDiskon)} | Netto: {formatRp(lNominal - lDiskon)}
820:                             </div>
821:                           )}
822:                         </td>
823:                         <td className="px-3 py-2 text-right font-mono-num">{l.qty || '-'} {l.satuan}</td>
824:                         <td className="px-3 py-2 text-right font-mono-num">{formatRp(lHargaSatuan)}</td>
825:                         <td className="px-3 py-2 text-right font-mono-num font-medium">{formatRp(lNominal)}</td>
826:                       </tr>
827:                     );
828:                   })}
829:                 </tbody>
```

---

## 5. Form Header Baris 3 (`cost_center`, `location_kode`, `po_kode`, `kurs`, baris 1235–1343)

```jsx
1235:                 {/* BARIS 3: ALOKASI TUJUAN PENGADAAN & PENGATURAN PO */}
1236:                 <div className="grid grid-cols-12 gap-3">
1237:                   <div className="col-span-12 sm:col-span-6 lg:col-span-4">
1238:                     <div className="flex items-center justify-between mb-0.5">
1239:                       <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
1240:                         Proyek (Cost Center)
1241:                       </label>
1242:                       {form.cost_center && (
1243:                         <button
1244:                           type="button"
1245:                           onClick={() => setForm((p) => ({ ...p, cost_center: '', location_kode: '' }))}
1246:                           className="text-[10px] text-[var(--color-red)] hover:underline font-semibold"
1247:                         >
1248:                           ✕ Batal Proyek
1249:                         </button>
1250:                       )}
1251:                     </div>
1252:                     <select
1253:                       className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${invEnabled && form.location_kode && !form.cost_center ? 'opacity-50 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
1254:                       value={form.cost_center}
1255:                       disabled={invEnabled && Boolean(form.location_kode && !form.cost_center)}
1256:                       onChange={(e) => {
1257:                         const pVal = e.target.value;
1258:                         if (pVal) {
1259:                           const siteLoc = invEnabled
1260:                             ? (locations.find((l) => l.jenis_lokasi === 'GUDANG_PROYEK' || l.nama?.toLowerCase().includes('site'))?.kode || locations[0]?.kode || '')
1261:                             : '';
1262:                           setForm((p) => ({ ...p, cost_center: pVal, location_kode: siteLoc }));
1263:                         } else {
1264:                           setForm((p) => ({ ...p, cost_center: '', location_kode: '' }));
1265:                         }
1266:                       }}
1267:                     >
1268:                       <option value="">{invEnabled ? '-- Bukan Pembelian Proyek (Stok Gudang) --' : '-- Bukan Pembelian Proyek (Operasional/Beban) --'}</option>
1269:                       {projects.map((p) => <option key={p.kode} value={p.kode}>{p.kode} - {p.nama}</option>)}
1270:                     </select>
1271:                   </div>
1272: 
1273:                   {invEnabled && (
1274:                     <div className="col-span-12 sm:col-span-6 lg:col-span-4">
1275:                       <div className="flex items-center justify-between mb-0.5">
1276:                         <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
1277:                           Gudang Penerima (Lokasi Fisik)
1278:                         </label>
1279:                         {form.location_kode && !form.cost_center && (
1280:                           <button
1281:                             type="button"
1282:                             onClick={() => setForm((p) => ({ ...p, location_kode: '' }))}
1283:                             className="text-[10px] text-[var(--color-red)] hover:underline font-semibold"
1284:                           >
1285:                             ✕ Batal Gudang
1286:                           </button>
1287:                         )}
1288:                       </div>
1289:                       <select
1290:                         className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${form.cost_center ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
1291:                         value={form.location_kode}
1292:                         disabled={Boolean(form.cost_center)}
1293:                         onChange={(e) => {
1294:                           const locVal = e.target.value;
1295:                           setForm((p) => ({
1296:                             ...p,
1297:                             location_kode: locVal,
1298:                             cost_center: locVal ? '' : p.cost_center,
1299:                           }));
1300:                         }}
1301:                       >
1302:                         <option value="">-- Pilih Gudang Fisik (Workshop / Pusat) --</option>
1303:                         {locations
1304:                           .filter((loc) => !form.cost_center ? loc.jenis_lokasi !== 'GUDANG_PROYEK' : true)
1305:                           .map((loc) => <option key={loc.kode} value={loc.kode}>{loc.kode} - {loc.nama}</option>)}
1306:                       </select>
1307:                     </div>
1308:                   )}
1309: 
1310:                   <div className="col-span-12 sm:col-span-8 lg:col-span-3">
1311:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1312:                       Tautan Purchase Order (PO)
1313:                     </label>
1314:                     <select
1315:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1316:                       value={form.po_kode}
1317:                       onChange={(e) => setForm((p) => ({ ...p, po_kode: e.target.value }))}
1318:                     >
1319:                       <option value="">-- Tanpa PO (Langsung) --</option>
1320:                       {purchaseOrders
1321:                         .filter((po) => !form.vendor_kode || po.vendor_kode === form.vendor_kode)
1322:                         .map((po) => (
1323:                           <option key={po.kode} value={po.kode}>
1324:                             {po.kode} - {po.vendor_nama || po.vendor_kode} ({po.status})
1325:                           </option>
1326:                         ))}
1327:                     </select>
1328:                   </div>
1329: 
1330:                   <div className="col-span-12 sm:col-span-4 lg:col-span-1">
1331:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1332:                       Kurs (IDR)
1333:                     </label>
1334:                     <input
1335:                       type="text"
1336:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1337:                       value={form.kurs || '1.00'}
1338:                       onChange={(e) => setForm((p) => ({ ...p, kurs: e.target.value }))}
1339:                       placeholder="1.00"
1340:                     />
1341:                   </div>
1342:                 </div>
```

---

## 6. Tabel Baris Item (baris 1591–1706)

```jsx
1591:               <div className="flex-1 min-h-0 overflow-auto rounded-lg border border-[var(--color-border)] bg-[var(--color-card)] custom-scrollbar">
1592:                 <table className="w-full text-left border-collapse whitespace-nowrap">
1593:                   <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] border-b border-[var(--color-border)] shadow-xs">
1594:                     <tr>
1595:                       <th className="px-2.5 py-2.5 w-11 text-center font-mono-num">No</th>
1596:                       <th className="px-3 py-2.5" style={{ minWidth: 240, width: '26%' }}>Master Barang / Jasa</th>
1597:                       <th className="px-2.5 py-2.5" style={{ minWidth: 120, width: 130 }}>Pembebanan Akun</th>
1598:                       <th className="px-2.5 py-2.5" style={{ minWidth: 150 }}>Keterangan / Uraian</th>
1599:                       <th className="px-2.5 py-2.5 w-24 text-right" style={{ minWidth: 85 }}>Qty</th>
1600:                       <th className="px-2.5 py-2.5 w-20 text-center" style={{ minWidth: 70 }}>Satuan</th>
1601:                       <th className="px-2.5 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Harga Satuan</th>
1602:                       <th className="px-3 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Subtotal</th>
1603:                       <th className="px-2.5 py-2.5 w-11 text-center"></th>
1604:                     </tr>
1605:                   </thead>
1606:                   <tbody className="divide-y divide-[var(--color-border)] text-xs">
1607:                     {form.lines.map((line, idx) => (
1608:                       <tr key={idx} className="group hover:bg-[var(--color-bg-hover)] transition-colors">
1609:                         <td className="px-2.5 py-2 text-center text-[var(--color-muted)] font-mono-num">{idx + 1}</td>
1610:                         <td className="px-2 py-2">
1611:                           <AsyncSearchableSelect
1612:                             value={line.inv_item_kode || ''}
1613:                             fetchOptions={fetchItemOptions}
1614:                             onChange={(val) => {
1615:                               setLine(idx, 'inv_item_kode', val);
1616:                               setLine(idx, 'coa_kode', '');
1617:                               getInventoryItems().then(data => {
1618:                                 const all = Array.isArray(data) ? data : (data.data || []);
1619:                                 const it = all.find(x => x.kode === val);
1620:                                 if (it) {
1621:                                   setLine(idx, 'deskripsi', it.nama);
1622:                                   setLine(idx, 'satuan', it.satuan_terkecil || it.satuan || '');
1623:                                   setLine(idx, 'item_jenis', it.jenis || '');
1624:                                 } else {
1625:                                   setLine(idx, 'item_jenis', '');
1626:                                 }
1627:                               });
1628:                             }}
1629:                             placeholder="-- Ketik untuk Cari Item --"
1630:                           />
1631:                         </td>
1632:                         <td className="px-2.5 py-2">
1633:                           <span className="inline-flex items-center px-2 py-1 rounded text-[11px] font-medium text-[var(--color-muted)] bg-[var(--color-bg-secondary)] border border-[var(--color-border)] whitespace-nowrap">
1634:                             {line.inv_item_kode ? 'Otomatis (Kategori)' : 'Pilih Master Item'}
1635:                           </span>
1636:                         </td>
1637:                         <td className="px-2 py-2">
1638:                           <input
1639:                             type="text"
1640:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1641:                             value={line.deskripsi}
1642:                             onChange={(e) => setLine(idx, 'deskripsi', e.target.value)}
1643:                             placeholder="Catatan / spesifikasi..."
1644:                           />
1645:                         </td>
1646:                         <td className="px-2 py-2">
1647:                           <CurrencyInput
1648:                             allowDecimal={true}
1649:                             min="0"
1650:                             step="any"
1651:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1652:                             value={line.jumlah}
1653:                             onChange={(e) => setLine(idx, 'jumlah', e.target.value)}
1654:                             placeholder="0"
1655:                           />
1656:                         </td>
1657:                         <td className="px-2 py-2">
1658:                           <input
1659:                             type="text"
1660:                             className="w-full px-1.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs text-center focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1661:                             value={line.satuan || ''}
1662:                             onChange={(e) => setLine(idx, 'satuan', e.target.value)}
1663:                             placeholder="-"
1664:                           />
1665:                         </td>
1666:                         <td className="px-2 py-2">
1667:                           <CurrencyInput
1668:                             min="0"
1669:                             step="any"
1670:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1671:                             value={line.harga_satuan}
1672:                             placeholder="0"
1673:                             onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
1674:                             onKeyDown={(e) => {
1675:                               if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
1676:                                 if (!line.inv_item_kode || !line.jumlah || parseFloat(line.jumlah) <= 0 || !line.harga_satuan || parseFloat(line.harga_satuan) <= 0) {
1677:                                   return;
1678:                                 }
1679:                                 e.preventDefault();
1680:                                 addLine();
1681:                               }
1682:                             }}
1683:                           />
1684:                         </td>
1685:                         <td className="px-3 py-2 text-right font-mono-num font-bold text-xs text-[var(--color-fg)]">
1686:                           {formatRp(parseFloat(line.jumlah || 0) * parseFloat(line.harga_satuan || 0))}
1687:                         </td>
1688:                         <td className="px-2 py-2 text-center">
1689:                           <button
1690:                             type="button"
1691:                             className="p-1 rounded text-[var(--color-muted)] hover:text-[var(--color-red)] hover:bg-[var(--color-red-light)] transition-colors"
1692:                             onClick={() => removeLine(idx)}
1693:                             title="Hapus Baris"
1694:                           >
1695:                             ✕
1696:                           </button>
1697:                         </td>
1698:                       </tr>
1699:                     ))}
1700:                   </tbody>
1701:                 </table>
1702:               </div>
```

---

## 7. Catatan Batas Ruang Lingkup (UI-2B — JANGAN dicampur di UI-1C)
- Input `nominal_diskon` per baris di form faktur belum ada (payload `linesPayload` baris 479–488 hanya mengirim `nominal` dan `taxes`; `GET /purchase/invoices/{kode}` & modal detail baris 810, 817–821, 831–844 sudah merender `nominal_diskon`/`total_diskon`).
- Status nota fisik `'HILANG'` terdapat pada filter tabel (baris 724) dan warna badge (baris 74), sedangkan toggle cepat baris/detail (baris 185–203, 586–608, 778–791) hanya men-toggle `'ADA'` vs `'BELUM'`. Keduanya berada di cakupan **UI-2B**, di luar UI-1C.
