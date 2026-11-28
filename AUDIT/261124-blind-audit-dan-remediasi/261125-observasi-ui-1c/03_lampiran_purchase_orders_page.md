# LAMPIRAN 03 — KODE VERBATIM `frontend-v2/src/pages/PurchaseOrdersPage.jsx`

Status berkas:
- Tidak terdaftar di `00_SYSTEMATRIBUT\frozen_list.txt`.
- Atribut OS: `IsReadOnly=False`.

---

## 1. `emptyLine` & State Form (baris 88–140)

```jsx
88: const emptyLine = () => ({
89:   keterangan: '',
90:   qty: '1',
91:   satuan: '',
92:   harga: '',
93:   inv_item_kode: '',
94:   coa_kode: ''
95: });
96: 
97: export default function PurchaseOrdersPage() {
98:   const { toast } = useToast();
99:   const [projects, setProjects]         = useState([]);
100:   const [vendors, setVendors]           = useState([]);
101:   const [items, setItems]               = useState([]);
102:   const [paymentTerms, setPaymentTerms] = useState([]);
103:   const [loading, setLoading]           = useState(true);
104:   const [rows, setRows]                 = useState([]);
105: 
106:   // In-memory zero-render caches for instant auto-fill without state triggers
107:   const vendorMapRef = useRef(new Map());
108:   const itemMapRef   = useRef(new Map());
109: 
110:   // Search & Filter state
111:   const [searchQuery, setSearchQuery] = useState('');
112:   const [filterStatus, setFilterStatus] = useState('');
113:   const [startDate, setStartDate] = useState(monthStart);
114:   const [endDate, setEndDate] = useState(today);
115: 
116:   // Detail Modal state
117:   const [detailOpen, setDetailOpen] = useState(false);
118:   const [detailData, setDetailData] = useState(null);
119:   const [detailLoading, setDetailLoading] = useState(false);
120:   const [documentAction, setDocumentAction] = useState('');
121:   const [actionLoading, setActionLoading] = useState(false);
122: 
123:   // Form (Create/Edit) Modal state
124:   const [createOpen, setCreateOpen] = useState(false);
125:   const [saving, setSaving]         = useState(false);
126:   const [errors, setErrors]         = useState([]);
127:   const [form, setForm] = useState({
128:     kode: '',
129:     vendor_kode: '',
130:     vendor_label: '',
131:     payment_term_kode: '',
132:     tanggal: today(),
133:     tanggal_jatuh: '',
134:     tanggal_target_kirim: '',
135:     keterangan: '',
136:     alamat_pengiriman: '',
137:     cost_center: '',
138:     lines: [emptyLine()]
139:   });
```

---

## 2. Fungsi Load Master (baris 210–233)

```jsx
210:   // Load project, vendor, payment terms, and inventory item references once on mount
211:   useEffect(() => {
212:     getProjects()
213:       .then(res => setProjects(Array.isArray(res) ? res : (res.data || [])))
214:       .catch(console.error);
215:     getVendors({ limit: 100 })
216:       .then(res => {
217:         const all = Array.isArray(res) ? res : (res.data || []);
218:         setVendors(all);
219:         all.forEach(v => vendorMapRef.current.set(v.kode, v));
220:       })
221:       .catch(console.error);
222:     getPaymentTerms()
223:       .then(res => setPaymentTerms(Array.isArray(res) ? res : (res.data || [])))
224:       .catch(console.error);
225:     getInventoryItems({ limit: 100 })
226:       .then(res => {
227:         const all = Array.isArray(res) ? res : (res.data || []);
228:         setItems(all);
229:         all.forEach(it => itemMapRef.current.set(it.kode, it));
230:       })
231:       .catch(console.error);
232:   }, []);
```

---

## 3. `openCreate`, `setLine`, `addLine`, `removeLine`, `subtotal`, & `handleSave` (baris 383–530)

```jsx
383:   const openCreate = (existing = null) => {
384:     if (existing) {
385:       setForm({
386:         kode: existing.kode,
387:         vendor_kode: existing.vendor_kode,
388:         vendor_label: existing.vendor?.nama ? `${existing.vendor_kode} - ${existing.vendor.nama}` : existing.vendor_kode,
389:         payment_term_kode: existing.payment_term_kode || '',
390:         tanggal: existing.tanggal,
391:         tanggal_jatuh: existing.tanggal_jatuh || '',
392:         tanggal_target_kirim: existing.tanggal_target_kirim || '',
393:         keterangan: existing.keterangan || '',
394:         alamat_pengiriman: existing.alamat_pengiriman || '',
395:         cost_center: existing.cost_center || '',
396:         lines: (existing.lines || []).map(l => ({
397:           keterangan: l.keterangan || '',
398:           qty: l.qty != null ? String(l.qty) : '1',
399:           satuan: l.satuan || '',
400:           // [SEN-EDIT-FIX] konversi sen->rupiah saat edit form PO
401:           harga: l.harga != null ? String(l.harga / 100) : '',
402:           inv_item_kode: l.inv_item_kode || '',
403:           coa_kode: l.coa_kode || ''
404:         }))
405:       });
406:     } else {
407:       setForm({
408:         kode: '',
409:         vendor_kode: '',
410:         vendor_label: '',
411:         payment_term_kode: '',
412:         tanggal: today(),
413:         tanggal_jatuh: '',
414:         tanggal_target_kirim: '',
415:         keterangan: '',
416:         alamat_pengiriman: '',
417:         cost_center: '',
418:         lines: [emptyLine()]
419:       });
420:     }
421:     setErrors([]);
422:     setCreateOpen(true);
423:   };
424: 
425:   const setLine = (idx, field, val) =>
426:     setForm((prev) => ({
427:       ...prev,
428:       lines: prev.lines.map((l, i) => (i === idx ? { ...l, [field]: val } : l))
429:     }));
430: 
431:   const addLine = () => {
432:     const lastLine = form.lines[form.lines.length - 1];
433:     if (lastLine) {
434:       const missing = [];
435:       if (!lastLine.inv_item_kode && !lastLine.keterangan.trim()) missing.push('Item / Deskripsi');
436:       if (!lastLine.qty || parseFloat(lastLine.qty) <= 0) missing.push('Qty');
437:       if (!lastLine.harga || parseFloat(lastLine.harga) <= 0) missing.push('Harga Satuan');
438: 
439:       if (missing.length > 0) {
440:         toast(`Lengkapi baris sebelumnya terlebih dahulu (Kurang: ${missing.join(', ')}).`, 'error');
441:         return;
442:       }
443:     }
444:     setForm((p) => ({ ...p, lines: [...p.lines, emptyLine()] }));
445:   };
446: 
447:   const removeLine = (idx) => {
448:     setForm((p) => {
449:       if (p.lines.length <= 1) {
450:         return { ...p, lines: [emptyLine()] };
451:       }
452:       return { ...p, lines: p.lines.filter((_, i) => i !== idx) };
453:     });
454:   };
455: 
456:   const subtotal = useMemo(() => {
457:     return form.lines.reduce((s, l) => {
458:       const q = parseFloat(l.qty || 0);
459:       const h = parseFloat(l.harga || 0);
460:       return s + (q * h);
461:     }, 0);
462:   }, [form.lines]);
463: 
464:   const handleSave = async () => {
465:     const newErrors = [];
466:     if (!form.vendor_kode) newErrors.push('Pemasok / Subkontraktor wajib dipilih.');
467:     if (!form.tanggal) newErrors.push('Tanggal Purchase Order wajib diisi.');
468:     if (form.tanggal_jatuh && form.tanggal_jatuh < form.tanggal) {
469:       newErrors.push('Tanggal jatuh tempo tidak boleh mendahului tanggal PO.');
470:     }
471: 
472:     for (let i = 0; i < form.lines.length; i++) {
473:       const l = form.lines[i];
474:       const missing = [];
475:       if (!l.keterangan.trim() && !l.inv_item_kode) missing.push('Item / Deskripsi');
476:       if (!l.qty || parseFloat(l.qty) <= 0) missing.push('Qty (> 0)');
477:       if (!l.harga || parseFloat(l.harga) <= 0) missing.push('Harga Satuan (> 0)');
478: 
479:       if (missing.length > 0) {
480:         newErrors.push(`Baris #${i + 1}: Kurang ${missing.join(', ')}`);
481:         break;
482:       }
483:     }
484: 
485:     if (newErrors.length > 0) {
486:       setErrors(newErrors);
487:       toast('Terdapat data formulir yang belum lengkap.', 'error');
488:       return;
489:     }
490: 
491:     setErrors([]);
492:     setSaving(true);
493:     try {
494:       const payload = {
495:         vendor_kode: form.vendor_kode,
496:         tanggal: form.tanggal,
497:         tanggal_jatuh: form.tanggal_jatuh || '',
498:         payment_term_kode: form.payment_term_kode || null,
499:         tanggal_target_kirim: form.tanggal_target_kirim || '',
500:         keterangan: form.keterangan || '',
501:         alamat_pengiriman: form.alamat_pengiriman || '',
502:         cost_center: form.cost_center || null,
503:         lines: form.lines.map((l) => ({
504:           keterangan: l.keterangan || '',
505:           harga: parseFloat(l.harga) || 0,
506:           coa_kode: l.coa_kode || null,
507:           inv_item_kode: l.inv_item_kode || null,
508:           qty: parseFloat(l.qty) || 0,
509:           satuan: l.satuan || '',
510:           cost_center: form.cost_center || null,
511:         })),
512:       };
513: 
514:       if (form.kode) {
515:         await updatePurchaseOrder(form.kode, payload);
516:         toast('Purchase Order berhasil diperbarui', 'success');
517:       } else {
518:         await createPurchaseOrder(payload);
519:         toast('Purchase Order berhasil dibuat', 'success');
520:       }
521:       await clearDraft();
522:       setCreateOpen(false);
523:       load();
524:     } catch (error) {
525:       toast(error?.message || 'Gagal menyimpan Purchase Order', 'error');
526:     } finally {
527:       setSaving(false);
528:     }
529:   };
```

---

## 4. Modal Detail PO (baris 751–923)

```jsx
751:       {/* DETAIL MODAL WITH PO CONSUMPTION TRACKER */}
752:       <Modal isOpen={detailOpen} onClose={() => setDetailOpen(false)} title="Detail Purchase Order" size="5xl">
753:         {detailLoading ? (
754:           <div className="py-16 flex flex-col items-center justify-center gap-3">
755:             <div className="animate-spin h-8 w-8 border-4 border-[var(--color-primary)] border-t-transparent rounded-full" />
756:             <span className="text-sm text-[var(--color-muted)]">Memuat rincian dokumen...</span>
757:           </div>
758:         ) : detailData ? (
759:           <div className="space-y-6">
760:             {/* Header Detail */}
761:             <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-[var(--color-bg-alt)] p-4 rounded-lg border border-[var(--color-border)]">
762:               <div>
763:                 <div className="flex items-center gap-3">
764:                   <h3 className="text-xl font-bold font-mono tracking-tight text-[var(--color-text)]">{detailData.kode}</h3>
765:                   {(() => {
766:                     const b = STATUS_BADGES[detailData.status] || STATUS_BADGES.DRAFT;
767:                     return (
768:                       <span className={`px-2.5 py-0.5 text-xs font-semibold rounded-full border ${b.bg}`}>
769:                         {b.label}
770:                       </span>
771:                     );
772:                   })()}
773:                 </div>
774:                 <p className="text-xs text-[var(--color-muted)] mt-1">
775:                   Tanggal Dokumen: {formatDate(detailData.tanggal)}
776:                 </p>
777:               </div>
778:               <div className="sm:text-right">
779:                 <span className="text-xs text-[var(--color-muted)] block">Pemasok / Subkontraktor:</span>
780:                 <span className="font-semibold text-sm text-[var(--color-text)]">{detailData.vendor?.nama || detailData.vendor_kode}</span>
781:                 <span className="block text-xs font-mono text-[var(--color-muted)]">{detailData.vendor_kode}</span>
782:               </div>
783:             </div>
784: 
785:             {/* PO REALIZATION & CONSUMPTION PROGRESS TRACKER */}
786:             {detailData.status !== 'DRAFT' && detailData.status !== 'VOID' && (
787:               <div className="bg-[var(--color-bg-alt)] border border-[var(--color-border)] rounded-lg p-4 space-y-3">
788:                 <div className="flex justify-between items-center text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
789:                   <span>Realisasi Penagihan (PO Consumption)</span>
790:                   <span className="font-mono text-sm text-[var(--color-text)]">{percentDitagih}% Terealisasi</span>
791:                 </div>
792:                 <div className="w-full bg-[var(--color-border)] h-2.5 rounded-full overflow-hidden">
793:                   <div
794:                     className="bg-emerald-500 h-full transition-all duration-500 rounded-full"
795:                     style={{ width: `${percentDitagih}%` }}
796:                   />
797:                 </div>
798:                 <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1 text-sm">
799:                   <div className="bg-[var(--color-bg)] p-2.5 rounded border border-[var(--color-border)]">
800:                     <span className="block text-xs text-[var(--color-muted)]">Total Komitmen PO</span>
801:                     <span className="font-semibold font-mono text-[var(--color-text)]">{formatRp(totalPoRp)}</span>
802:                   </div>
803:                   <div className="bg-[var(--color-bg)] p-2.5 rounded border border-[var(--color-border)]">
804:                     <span className="block text-xs text-[var(--color-muted)]">Telah Ditagihkan (Invoice)</span>
805:                     <span className="font-semibold font-mono text-emerald-600 dark:text-emerald-400">{formatRp(totalDitagihRp)}</span>
806:                   </div>
807:                   <div className="bg-[var(--color-bg)] p-2.5 rounded border border-[var(--color-border)]">
808:                     <span className="block text-xs text-[var(--color-muted)]">Sisa Komitmen Belum Ditagih</span>
809:                     <span className="font-semibold font-mono text-amber-600 dark:text-amber-400">{formatRp(sisaKomitmenRp)}</span>
810:                   </div>
811:                 </div>
812:               </div>
813:             )}
814: 
815:             {/* General Meta Grid */}
816:             <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm bg-[var(--color-bg-hover)]/40 p-4 rounded-lg border border-[var(--color-border)]">
817:               <div>
818:                 <span className="text-xs text-[var(--color-muted)] block mb-0.5">Target Kirim / Penyelesaian:</span>
819:                 <span className="font-medium">{formatDate(detailData.tanggal_target_kirim)}</span>
820:               </div>
821:               <div>
822:                 <span className="text-xs text-[var(--color-muted)] block mb-0.5">Jatuh Tempo Pembayaran:</span>
823:                 <span className="font-medium">{formatDate(detailData.tanggal_jatuh)}</span>
824:               </div>
825:               <div>
826:                 <span className="text-xs text-[var(--color-muted)] block mb-0.5">Proyek / Cost Center:</span>
827:                 <span className="font-medium">{detailData.cost_center || '(Bukan Proyek)'}</span>
828:               </div>
829:               <div className="sm:col-span-3">
830:                 <span className="text-xs text-[var(--color-muted)] block mb-0.5">Alamat Pengiriman / Lokasi:</span>
831:                 <span className="font-medium">{detailData.alamat_pengiriman || '-'}</span>
832:               </div>
833:               <div className="sm:col-span-3">
834:                 <span className="text-xs text-[var(--color-muted)] block mb-0.5">Catatan / Keterangan:</span>
835:                 <span className="font-medium">{detailData.keterangan || '-'}</span>
836:               </div>
837:             </div>
838: 
839:             {/* Item Lines Table */}
840:             <div className="overflow-x-auto border border-[var(--color-border)] rounded-lg">
841:               <table className="min-w-full divide-y divide-[var(--color-border)] text-sm">
842:                 <thead className="bg-[var(--color-bg-alt)]">
843:                   <tr>
844:                     <th className="px-4 py-2.5 text-left font-medium text-[var(--color-muted)]">#</th>
845:                     <th className="px-4 py-2.5 text-left font-medium text-[var(--color-muted)]">Item / Deskripsi Pekerjaan</th>
846:                     <th className="px-4 py-2.5 text-right font-medium text-[var(--color-muted)]">Qty</th>
847:                     <th className="px-4 py-2.5 text-left font-medium text-[var(--color-muted)]">Satuan</th>
848:                     <th className="px-4 py-2.5 text-right font-medium text-[var(--color-muted)]">Harga Satuan (Rp)</th>
849:                     <th className="px-4 py-2.5 text-right font-medium text-[var(--color-muted)]">Subtotal (Rp)</th>
850:                   </tr>
851:                 </thead>
852:                 <tbody className="divide-y divide-[var(--color-border)] bg-[var(--color-bg)]">
853:                   {(detailData.lines || []).map((l, i) => (
854:                     <tr key={i} className="hover:bg-[var(--color-bg-hover)]">
855:                       <td className="px-4 py-2.5 text-[var(--color-muted)] font-mono text-xs">{i + 1}</td>
856:                       <td className="px-4 py-2.5">
857:                         {l.inv_item_kode && (
858:                           <span className="inline-block text-xs font-mono font-medium text-[var(--color-primary)] mr-2">
859:                             [{l.inv_item_kode}]
860:                           </span>
861:                         )}
862:                         <span className="font-medium text-[var(--color-text)]">{l.keterangan}</span>
863:                         {l.coa_kode && (
864:                           <span className="block text-xs font-mono text-[var(--color-muted)] mt-0.5">
865:                             COA: {l.coa_kode}
866:                           </span>
867:                         )}
868:                       </td>
869:                       <td className="px-4 py-2.5 text-right font-mono">{l.qty}</td>
870:                       <td className="px-4 py-2.5 text-left text-[var(--color-muted)]">{l.satuan || '-'}</td>
871:                       <td className="px-4 py-2.5 text-right font-mono">{formatRp((l.harga || 0) / 100)}</td>
872:                       <td className="px-4 py-2.5 text-right font-mono font-semibold text-[var(--color-text)]">
873:                         {formatRp(((l.qty || 0) * (l.harga || 0)) / 100)}
874:                       </td>
875:                     </tr>
876:                   ))}
877:                   <tr className="bg-[var(--color-bg-alt)] font-bold">
878:                     <td colSpan={5} className="px-4 py-3 text-right">TOTAL NILAI PO:</td>
879:                     <td className="px-4 py-3 text-right font-mono text-lg text-[var(--color-primary)]">
880:                       {formatRp((detailData.total || 0) / 100)}
881:                     </td>
882:                   </tr>
883:                 </tbody>
884:               </table>
885:             </div>
886: 
887:             {/* Action Bar Footer */}
888:             <div className="flex flex-wrap gap-2 justify-between items-center bg-[var(--color-bg-alt)] p-4 rounded-lg border border-[var(--color-border)]">
889:               <div className="flex gap-2 items-center">
890:                 <Button variant="secondary" onClick={() => handleVoucher('preview')} loading={documentAction === 'preview'}>
891:                   Preview PDF
892:                 </Button>
893:                 <Button onClick={() => handleVoucher('print')} loading={documentAction === 'print'}>
894:                   Cetak PO Voucher
895:                 </Button>
896:               </div>
897:               <div className="flex gap-2">
898:                 {detailData.status === 'DRAFT' && (
899:                   <>
900:                     <Button variant="danger" onClick={() => handleAction(detailData.kode, 'DELETE')} loading={actionLoading}>
901:                       Hapus DRAFT
902:                     </Button>
903:                     <Button variant="secondary" onClick={() => { setDetailOpen(false); openCreate(detailData); }}>
904:                       Edit
905:                     </Button>
906:                     <Button onClick={() => handleAction(detailData.kode, 'POST')} loading={actionLoading}>
907:                       POST PO (Setujui)
908:                     </Button>
909:                   </>
910:                 )}
911:                 {detailData.status === 'OUTSTANDING' && (
912:                   <Button variant="danger" onClick={() => handleAction(detailData.kode, 'VOID')} loading={actionLoading}>
913:                     Batalkan (VOID)
914:                   </Button>
915:                 )}
916:                 <Button variant="secondary" onClick={() => setDetailOpen(false)}>
917:                   Tutup
918:                 </Button>
919:               </div>
920:             </div>
921:           </div>
922:         ) : null}
923:       </Modal>
```

---

## 5. Modal Create/Edit — Dropdown `cost_center` & Tabel Baris Item (baris 1067–1264)

```jsx
1067:               <div className="md:col-span-6">
1068:                 <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
1069:                   Proyek / Cost Center
1070:                 </label>
1071:                 <SearchableSelect
1072:                   options={[
1073:                     { value: '', label: '(Bukan Proyek / Umum)' },
1074:                     ...projects.map(p => ({ value: p.kode, label: `${p.kode} - ${p.nama}` }))
1075:                   ]}
1076:                   value={form.cost_center}
1077:                   onChange={(v) => setForm({ ...form, cost_center: v || '' })}
1078:                   placeholder="Pilih proyek..."
1079:                   className="text-sm"
1080:                 />
1081:               </div>
```

```jsx
1111:           {/* ITEM LINES - HIGH DENSITY ERP TABLE */}
1112:           <div className="border border-[var(--color-border)] rounded-lg overflow-hidden flex flex-col bg-[var(--color-bg)] shadow-sm">
1113:             <div className="bg-[var(--color-bg-alt)] px-4 py-2.5 border-b border-[var(--color-border)] flex justify-between items-center">
1114:               <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
1115:                 Rincian Barang & Jasa ({form.lines.length} Baris)
1116:               </span>
1117:               <Button type="button" size="sm" variant="secondary" onClick={addLine}>
1118:                 + Tambah Baris
1119:               </Button>
1120:             </div>
1121: 
1122:             <div className="max-h-[50vh] min-h-[200px] overflow-y-auto overflow-x-auto">
1123:               <table className="min-w-full divide-y divide-[var(--color-border)] text-sm">
1124:                 <thead className="bg-[var(--color-bg-alt)] sticky top-0 z-10 text-xs font-medium text-[var(--color-muted)]">
1125:                   <tr>
1126:                     <th className="px-3 py-2 text-left w-10">#</th>
1127:                     <th className="px-3 py-2 text-left w-56">Item Master (Opsional)</th>
1128:                     <th className="px-3 py-2 text-left min-w-[200px]">Deskripsi / Rincian Pekerjaan *</th>
1129:                     <th className="px-3 py-2 text-left w-44">Akun Beban (COA)</th>
1130:                     <th className="px-3 py-2 text-right w-24">Qty *</th>
1131:                     <th className="px-3 py-2 text-left w-32">Satuan</th>
1132:                     <th className="px-3 py-2 text-right w-36">Harga Satuan (Rp) *</th>
1133:                     <th className="px-3 py-2 text-right w-36">Subtotal (Rp)</th>
1134:                     <th className="px-3 py-2 text-center w-10"></th>
1135:                   </tr>
1136:                 </thead>
1137:                 <tbody className="divide-y divide-[var(--color-border)]">
1138:                   {form.lines.map((line, idx) => {
1139:                     const rowSubtotal = (parseFloat(line.qty) || 0) * (parseFloat(line.harga) || 0);
1140:                     return (
1141:                       <tr key={idx} className="hover:bg-[var(--color-bg-hover)] transition-colors">
1142:                         <td className="px-3 py-2.5 text-xs text-[var(--color-muted)] font-mono align-top pt-3">
1143:                           {idx + 1}
1144:                         </td>
1145:                         <td className="px-3 py-2 align-top">
1146:                           <AsyncSearchableSelect
1147:                             fetchOptions={fetchItemOptions}
1148:                             defaultOptions={itemOptions}
1149:                             value={line.inv_item_kode}
1150:                             onChange={(val) => handleItemSelect(idx, val)}
1151:                             placeholder="Pilih item..."
1152:                             className="text-xs"
1153:                           />
1154:                         </td>
1155:                         <td className="px-3 py-2 align-top">
1156:                           <input
1157:                             type="text"
1158:                             value={line.keterangan}
1159:                             onChange={e => setLine(idx, 'keterangan', e.target.value)}
1160:                             className={inputClass}
1161:                             placeholder="Deskripsi barang atau spesifikasi jasa..."
1162:                           />
1163:                         </td>
1164:                         <td className="px-3 py-2 align-top">
1165:                           <CoaSelect
1166:                             value={line.coa_kode}
1167:                             onChange={(v) => setLine(idx, 'coa_kode', v)}
1168:                             filterType="PURCHASE"
1169:                             className="text-xs"
1170:                           />
1171:                         </td>
1172:                         <td className="px-3 py-2 align-top">
1173:                           <input
1174:                             type="number"
1175:                             step="any"
1176:                             min="0"
1177:                             value={line.qty}
1178:                             onChange={e => setLine(idx, 'qty', e.target.value)}
1179:                             className={`${inputClass} text-right font-mono`}
1180:                           />
1181:                         </td>
1182:                         <td className="px-3 py-2 align-top">
1183:                           <div className="space-y-1">
1184:                             <input
1185:                               type="text"
1186:                               value={line.satuan}
1187:                               onChange={e => setLine(idx, 'satuan', e.target.value)}
1188:                               className={inputClass}
1189:                               placeholder="ls/unit/m2..."
1190:                             />
1191:                             {/* Quick unit chips */}
1192:                             <div className="flex flex-wrap gap-1">
1193:                               {QUICK_UNITS.slice(0, 4).map(u => (
1194:                                 <button
1195:                                   key={u}
1196:                                   type="button"
1197:                                   onClick={() => setLine(idx, 'satuan', u)}
1198:                                   className="text-[10px] px-1 py-0.5 rounded bg-[var(--color-bg-alt)] border border-[var(--color-border)] text-[var(--color-muted)] hover:text-[var(--color-text)] transition-colors"
1199:                                 >
1200:                                   {u}
1201:                                 </button>
1202:                               ))}
1203:                             </div>
1204:                           </div>
1205:                         </td>
1206:                         <td className="px-3 py-2 align-top">
1207:                           <CurrencyInput
1208:                             value={line.harga}
1209:                             onChange={(v) => setLine(idx, 'harga', v)}
1210:                             className={`${inputClass} text-right font-mono`}
1211:                           />
1212:                         </td>
1213:                         <td className="px-3 py-2 text-right font-mono font-semibold text-[var(--color-text)] align-top pt-3">
1214:                           {formatRp(rowSubtotal)}
1215:                         </td>
1216:                         <td className="px-3 py-2 text-center align-top pt-3">
1217:                           <button
1218:                             type="button"
1219:                             onClick={() => removeLine(idx)}
1220:                             className="text-rose-500 hover:text-rose-700 p-1 rounded hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
1221:                             title="Hapus baris"
1222:                           >
1223:                             <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
1224:                               <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
1225:                             </svg>
1226:                           </button>
1227:                         </td>
1228:                       </tr>
1229:                     );
1230:                   })}
1231:                 </tbody>
1232:               </table>
1233:             </div>
```
