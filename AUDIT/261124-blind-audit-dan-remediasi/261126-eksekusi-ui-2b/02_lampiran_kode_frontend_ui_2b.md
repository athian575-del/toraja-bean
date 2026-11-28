# Lampiran 02: Kode Akhir Frontend (Verbatim) — Eksekusi UI-2B

Semua kutipan di bawah ini adalah isi akhir aktual pasca-eksekusi dengan nomor baris eksak. Tidak ada baris yang dipotong; rentang baris yang tidak berurutan dipisahkan menjadi blok kode tersendiri.

---

## 1. `frontend-v2\src\api\enums.js` [FROZEN L51, BERIZIN]

### 1.1 Ekspor `NOTA_FISIK_STATUS` (baris 22–36)

```javascript
22: // ── TransactionStatus (core/enums.py) ─────────────────────────────────────────
23: export const TX = {
24:   OUTSTANDING:  'OUTSTANDING',
25:   PARTIAL:      'PARTIAL',
26:   LUNAS:        'LUNAS',
27:   VOID:         'VOID',
28:   POSTED:       'POSTED',
29: };
30: 
31: // ── Nota Fisik Status (purchase_invoices.nota_fisik_status) ───────────────────
32: export const NOTA_FISIK_STATUS = {
33:   BELUM:  'BELUM',
34:   ADA:    'ADA',
35:   HILANG: 'HILANG',
36: };
```

---

## 2. `frontend-v2\src\pages\PurchaseInvoicesPage.jsx` [FROZEN L73, BERIZIN]

### 2.1 Import `NOTA_FISIK_STATUS`, `NOTA_FISIK_COLORS`, `emptyLine`, `calcPurchaseLineAmounts`, & State Detail (baris 22–26, 72–113, 134–140)

```jsx
22: import { useAppContext } from '../context/AppContext';
23: import { TX, NOTA_FISIK_STATUS } from '../api/enums';
24: import { AsyncSearchableSelect } from '../components/ui';
25: import SlipKlipPreviewModal from '../components/SlipKlipPreviewModal';
26: import PurchaseVoucherPreviewModal from '../components/PurchaseVoucherPreviewModal';
```

```jsx
72: const NOTA_FISIK_COLORS = {
73:   [NOTA_FISIK_STATUS.BELUM]: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
74:   [NOTA_FISIK_STATUS.ADA]: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
75:   [NOTA_FISIK_STATUS.HILANG]: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
76: };
77: 
78: // BUG-002 fix: field 'deskripsi' dipertahankan sebagai internal state UI untuk UX,
79: // tetapi di-map ke 'keterangan' saat dikirim ke backend (sesuai InvoiceLineBody.keterangan).
80: const emptyLine = () => ({
81:   deskripsi: '',
82:   jumlah: '1',
83:   satuan: '',
84:   harga_satuan: '',
85:   diskon_tipe: 'nominal',
86:   diskon_nilai: '',
87:   nominal_diskon: 0,
88:   inv_item_kode: '',
89:   item_jenis: '',
90:   coa_kode: '',
91:   rab_komponen_kode: '',
92:   rab_ref_meta: '',
93: });
94: 
95: const calcPurchaseLineAmounts = (line) => {
96:   const qty = parseFloat(line?.jumlah || 0) || 0;
97:   const hargaSat = parseFloat(line?.harga_satuan || 0) || 0;
98:   const grossSen = Math.round(Math.max(0, qty * hargaSat) * 100);
99:   const rawNilai = parseFloat(line?.diskon_nilai);
100:   const nilaiSafe = Number.isFinite(rawNilai) ? Math.max(0, rawNilai) : 0;
101:   const diskonSen = line?.diskon_tipe === 'persen'
102:     ? Math.round(grossSen * (nilaiSafe / 100))
103:     : Math.round(nilaiSafe * 100);
104:   const netSen = Math.max(0, grossSen - diskonSen);
105:   return {
106:     grossSen,
107:     diskonSen,
108:     netSen,
109:     nominalDiskon: diskonSen / 100,
110:     rawNilai,
111:   };
112: };
```

```jsx
134:   const [detailOpen, setDetailOpen] = useState(false);
135:   const [detailData, setDetailData] = useState(null);
136:   const [detailLoading, setDetailLoading] = useState(false);
137:   const [detailNotaStatus, setDetailNotaStatus] = useState(NOTA_FISIK_STATUS.BELUM);
138:   const [detailNotaCatatan, setDetailNotaCatatan] = useState('');
139:   const [documentAction, setDocumentAction] = useState('');
```

### 2.2 Handler Nota Fisik 3-Status & Sinkronisasi Detail/Voucher/Slip (baris 209–312)

```jsx
209:   useEffect(() => {
210:     if (detailData) {
211:       setDetailNotaStatus(detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM);
212:       setDetailNotaCatatan(detailData.nota_fisik_catatan || '');
213:     } else {
214:       setDetailNotaStatus(NOTA_FISIK_STATUS.BELUM);
215:       setDetailNotaCatatan('');
216:     }
217:   }, [detailData?.kode, detailData?.nota_fisik_status, detailData?.nota_fisik_catatan]);
218: 
219:   const openDetail = (id) => {
220:     setDetailOpen(true); setDetailLoading(true);
221:     getPurchaseInvoice(id)
222:       .then((res) => {
223:         setDetailData(res);
224:         setDetailNotaStatus(res?.nota_fisik_status || NOTA_FISIK_STATUS.BELUM);
225:         setDetailNotaCatatan(res?.nota_fisik_catatan || '');
226:       })
227:       .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
228:       .finally(() => setDetailLoading(false));
229:   };
230: 
231:   const registerParams = () => {
232:     const params = { start_date: startDate, end_date: endDate };
233:     if (filterStatus) params.status = filterStatus;
234:     if (filterNotaFisik) params.nota_fisik_status = filterNotaFisik;
235:     return params;
236:   };
237: 
238:   const applyLocalNotaFisikUpdate = (kode, newStatus, newCatatan) => {
239:     setRows((prev) => prev.map((r) => r.kode === kode ? {
240:       ...r,
241:       nota_fisik_status: newStatus,
242:       ...(newCatatan !== undefined ? { nota_fisik_catatan: newCatatan } : {}),
243:     } : r));
244:     setDetailData((prev) => (prev && prev.kode === kode) ? {
245:       ...prev,
246:       nota_fisik_status: newStatus,
247:       ...(newCatatan !== undefined ? { nota_fisik_catatan: newCatatan } : {}),
248:     } : prev);
249:     setSelectedVoucherData((prev) => (prev && prev.kode === kode) ? {
250:       ...prev,
251:       nota_fisik_status: newStatus,
252:       ...(newCatatan !== undefined ? { nota_fisik_catatan: newCatatan } : {}),
253:     } : prev);
254:   };
255: 
256:   const handleToggleRowNotaFisik = async (kode, checked, currentCatatan = '', currentStatus = NOTA_FISIK_STATUS.BELUM) => {
257:     if (currentStatus === NOTA_FISIK_STATUS.HILANG) return;
258:     const newStatus = checked ? NOTA_FISIK_STATUS.ADA : NOTA_FISIK_STATUS.BELUM;
259:     const nextCatatan = checked ? (currentCatatan || 'Diverifikasi langsung di layar') : '';
260:     setUpdatingNotaKode(kode);
261:     try {
262:       await updatePurchaseInvoiceNotaFisik(kode, {
263:         status: newStatus,
264:         catatan: nextCatatan,
265:       });
266:       toast(`Nota fisik ${kode} ${checked ? 'diterima (ADA)' : 'ditandai BELUM'}`, 'success');
267:       applyLocalNotaFisikUpdate(kode, newStatus, nextCatatan);
268:     } catch (e) {
269:       toast(e?.message || 'Gagal mengubah status nota fisik', 'error');
270:     } finally {
271:       setUpdatingNotaKode(null);
272:     }
273:   };
274: 
275:   const handleSaveDetailNotaFisik = async () => {
276:     if (!detailData || detailData.status === TX.VOID) return;
277:     const catatanClean = (detailNotaCatatan || '').trim();
278:     if (detailNotaStatus === NOTA_FISIK_STATUS.HILANG && !catatanClean) {
279:       toast('Catatan kronologi wajib diisi jika nota fisik dinyatakan HILANG', 'error');
280:       return;
281:     }
282:     setUpdatingNotaKode(detailData.kode);
283:     try {
284:       const updated = await updatePurchaseInvoiceNotaFisik(detailData.kode, {
285:         status: detailNotaStatus,
286:         catatan: catatanClean,
287:       });
288:       const finalStatus = updated?.nota_fisik_status || detailNotaStatus;
289:       const finalCatatan = updated?.nota_fisik_catatan ?? catatanClean;
290:       applyLocalNotaFisikUpdate(detailData.kode, finalStatus, finalCatatan);
291:       toast(`Status nota fisik ${detailData.kode} diperbarui menjadi ${finalStatus}`, 'success');
292:     } catch (e) {
293:       toast(e?.message || 'Gagal memperbarui status nota fisik', 'error');
294:     } finally {
295:       setUpdatingNotaKode(null);
296:     }
297:   };
298: 
299:   const openBatchSlipPreview = () => {
300:     setSlipInitialKodes('');
301:     setSlipPreviewOpen(true);
302:   };
303: 
304:   const openSingleSlipPreview = (kode) => {
305:     setSlipInitialKodes(kode);
306:     setSlipPreviewOpen(true);
307:   };
308: 
309:   const handleSlipNotaStatusChanged = (kode, newStatus, newCatatan) => {
310:     applyLocalNotaFisikUpdate(kode, newStatus, newCatatan);
311:   };
```

### 2.3 Prefill PO, `setLine`, Kalkulasi Diskon/Pajak/Instant Cash, & `handleSave` (baris 414–430, 522–533, 569–686)

```jsx
414:       const mappedLines = (poDetail?.lines || []).map((l) => {
415:         const matchedItem = l.inv_item_kode ? invMap.get(l.inv_item_kode) : null;
416:         return {
417:           inv_item_kode: l.inv_item_kode || '',
418:           item_jenis: matchedItem?.jenis || '',
419:           deskripsi: l.keterangan || matchedItem?.nama || '',
420:           jumlah: l.qty != null ? String(l.qty) : '1',
421:           satuan: l.satuan || matchedItem?.satuan_terkecil || matchedItem?.satuan || '',
422:           harga_satuan: l.harga != null ? String(l.harga / 100) : '',
423:           diskon_tipe: 'nominal',
424:           diskon_nilai: '',
425:           nominal_diskon: 0,
426:           coa_kode: '',
427:           rab_komponen_kode: l.rab_komponen_kode || '',
428:           rab_ref_meta: l.rab_ref_meta || '',
429:         };
430:       });
```

```jsx
522:   const setLine = (idx, field, val) =>
523:     setForm((prev) => ({
524:       ...prev,
525:       lines: prev.lines.map((l, i) => {
526:         if (i !== idx) return l;
527:         const updated = { ...l, [field]: val };
528:         if (field === 'jumlah' || field === 'harga_satuan') {
529:           updated.nominal_diskon = calcPurchaseLineAmounts(updated).nominalDiskon;
530:         }
531:         return updated;
532:       }),
533:     }));
```

```jsx
569:   const lineAmounts = form.lines.map(calcPurchaseLineAmounts);
570:   const totalBrutoSen = lineAmounts.reduce((s, x) => s + x.grossSen, 0);
571:   const totalDiskonSen = lineAmounts.reduce((s, x) => s + x.diskonSen, 0);
572:   const subtotalSen = lineAmounts.reduce((s, x) => s + x.netSen, 0);
573:   const totalBruto = totalBrutoSen / 100;
574:   const totalDiskon = totalDiskonSen / 100;
575:   const subtotal = subtotalSen / 100;
576: 
577:   const selectedPpn = taxRates.find((t) => t.kode === form.ppn_rate_kode) || null;
578:   const ppnSen = selectedPpn
579:     ? lineAmounts.reduce((acc, x) => acc + calcTaxBpSen(x.netSen / 100, selectedPpn.tarif_bp || 0), 0)
580:     : 0;
581:   const ppnNominal = ppnSen / 100;
582: 
583:   const selectedPb1 = taxRates.find((t) => t.kode === form.pb1_rate_kode) || null;
584:   const pb1Sen = selectedPb1
585:     ? lineAmounts.reduce((acc, x) => acc + calcTaxBpSen(x.netSen / 100, selectedPb1.tarif_bp || 0), 0)
586:     : 0;
587:   const pb1Nominal = pb1Sen / 100;
588: 
589:   const selectedWht = taxRates.find((t) => t.kode === form.wht_rate_kode) || null;
590:   const whtSen = selectedWht
591:     ? lineAmounts.reduce((acc, x) => acc + calcTaxBpSen(x.netSen / 100, selectedWht.tarif_bp || 0), 0)
592:     : 0;
593:   const whtNominal = whtSen / 100;
594: 
595:   const totalTagihan = (subtotalSen + ppnSen + pb1Sen - whtSen) / 100;
596: 
597:   // [SOLUSI-3] Objek mutasi bank yang sedang dipilih (untuk auto-populate & guard nominal)
598:   const selectedBs = bankStatements.find((bs) => bs.index_id === form.ref_bank_index) || null;
599:   const selectedBsNominal = selectedBs ? parseFloat(selectedBs.nominal || 0) : 0;
600:   const instantCashDiff = (form.is_instant_cash && selectedBs) ? (totalTagihan - selectedBsNominal) : 0;
601:   const isInstantCashValid = !form.is_instant_cash || (Boolean(form.ref_bank_index) && selectedBs && Math.abs(instantCashDiff) <= 0.005);
602: 
603:   const handleSave = async () => {
604:     const newErrors = [];
605:     if (!form.vendor_kode) newErrors.push('Informasi Dokumen: Vendor wajib dipilih');
606:     if (!form.tanggal) newErrors.push('Informasi Dokumen: Tanggal faktur wajib diisi');
607:     if (form.jatuh_tempo && form.tanggal && form.jatuh_tempo < form.tanggal) {
608:       newErrors.push('Informasi Dokumen: Tanggal jatuh tempo tidak boleh mendahului tanggal faktur');
609:     }
610:     if (form.ppn_rate_kode && selectedVendor && !selectedVendor.is_pkp) {
611:       newErrors.push('Pajak: Vendor berstatus Non-PKP tidak dapat dikenakan PPN');
612:     }
613:     if (form.is_instant_cash && !form.ref_bank_index) {
614:       newErrors.push('Informasi Pembayaran: Mutasi bank STAGING (arah DB) wajib dipilih untuk pembelian tunai langsung');
615:     }
616:     // [SOLUSI-3] Guard penyeimbang nominal: cegah selisih moneter siluman sebelum panggil API
617:     if (form.is_instant_cash && selectedBs) {
618:       const bsNominal = parseFloat(selectedBs.nominal || 0); // nominal dari API /api/bank/statements sudah dalam Rupiah (via from_sen)
619:       const cashTarget = totalTagihan;
620:       if (Math.abs(cashTarget - bsNominal) > 0.005) {
621:         /* [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN: const fmtRp = (v) => v.toLocaleString('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }); */
622:         const fmtRp = formatRp;
623:         newErrors.push(
624:           `Nominal: Total belanja setelah pajak (${fmtRp(cashTarget)}) harus persis sama dengan nominal mutasi bank yang diklaim (${fmtRp(bsNominal)})`
625:         );
626:       }
627:     }
628: 
629:     // BUG-002 fix: Validasi per-baris yang komprehensif
630:     for (let i = 0; i < form.lines.length; i++) {
631:       const l = form.lines[i];
632:       const missing = [];
633:       // Wajib pilih Master Item — pengisian bebas/ad-hoc dikunci total agar COA terkelola otomatis via kategori
634:       if (!l.inv_item_kode) missing.push('Master Item (Wajib pilih barang/jasa)');
635:       if (invEnabled && l.inv_item_kode && l.item_jenis !== 'JASA' && !form.location_kode && !form.cost_center) {
636:         if (!newErrors.includes('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik')) {
637:           newErrors.push('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik');
638:         }
639:       }
640:       if (!l.jumlah || parseFloat(l.jumlah) <= 0) missing.push('Qty (harus > 0)');
641:       if (!l.harga_satuan || parseFloat(l.harga_satuan) <= 0) missing.push('Harga Satuan (harus > 0)');
642: 
643:       const { grossSen, diskonSen, rawNilai } = calcPurchaseLineAmounts(l);
644:       const hasRawDiskon = l.diskon_nilai !== '' && l.diskon_nilai !== null && l.diskon_nilai !== undefined;
645:       const invalidPersen = l.diskon_tipe === 'persen' && hasRawDiskon && (Number.isNaN(rawNilai) || rawNilai < 0 || rawNilai >= 100);
646:       const invalidRaw = hasRawDiskon && (Number.isNaN(rawNilai) || rawNilai < 0);
647:       if (invalidRaw || invalidPersen || diskonSen < 0 || (grossSen > 0 && diskonSen >= grossSen)) {
648:         missing.push('Diskon baris tidak boleh negatif atau >= subtotal baris (neto harus > 0)');
649:       }
650: 
651:       if (missing.length > 0) {
652:         newErrors.push(`Rincian Item (Baris ke-${i + 1}): Kurang ${missing.join(', ')}`);
653:         break; // Hentikan pengecekan baris selanjutnya jika baris ini sudah salah, agar layar tidak penuh error.
654:       }
655:     }
656: 
657:     if (newErrors.length > 0) {
658:       setErrors(newErrors);
659:       toast('Terdapat data yang belum lengkap, mohon periksa form.', 'error');
660:       return;
661:     }
662: 
663:     setErrors([]);
664:     setSaving(true);
665:     try {
666:       const activeTaxes = [form.ppn_rate_kode, form.pb1_rate_kode, form.wht_rate_kode].filter(Boolean);
667:       const linesPayload = form.lines.map((l) => {
668:         // BUG-002 fix: Hitung nominal dengan guard NaN agar tidak ada zero-value lines lolos
669:         const qty = parseFloat(l.jumlah) || 0;
670:         const { grossSen, diskonSen } = calcPurchaseLineAmounts(l);
671:         const nominal = grossSen / 100;
672:         const nominal_diskon = diskonSen / 100;
673:         return {
674:           keterangan: l.deskripsi || '',          // UI 'deskripsi' → backend 'keterangan'
675:           nominal,                                   // Rupiah Decimal — backend to_sen() via Pydantic
676:           nominal_diskon,                            // Rupiah Decimal — SOP-P2P-02B-09
677:           coa_kode: '',                         // Otomatis diselesaikan oleh backend dari inv_categories.coa_hpp_kode
678:           taxes: activeTaxes,
679:           inv_item_kode: l.inv_item_kode,
680:           qty,
681:           satuan: l.satuan || '',
682:           lot_id: l.lot_id || null,
683:           rab_komponen_kode: form.cost_center ? (l.rab_komponen_kode || null) : null,
684:           rab_ref_meta: form.cost_center && l.rab_komponen_kode ? (l.rab_ref_meta || '') : '',
685:         };
686:       });
```

### 2.4 Kolom Daftar, Filter Nota Fisik, Modal Detail Nota Fisik, Footer Create, & Tabel Baris Diskon (baris 782–820, 931–936, 987–1039, 1205–1224, 1885–2096)

```jsx
782:     {
783:       key: 'nota_fisik_status', label: 'Nota Fisik', width: '130px',
784:       render: (v, row) => {
785:         const isAda = (v === NOTA_FISIK_STATUS.ADA);
786:         const isHilang = (v === NOTA_FISIK_STATUS.HILANG);
787:         const isVoid = row.status === TX.VOID;
788:         if (isHilang) {
789:           return (
790:             <button
791:               type="button"
792:               onClick={() => openDetail(row.kode)}
793:               disabled={isVoid}
794:               className={`inline-flex items-center gap-1 py-1 px-2.5 rounded border border-[var(--color-red)] text-xs font-semibold transition-all ${NOTA_FISIK_COLORS[NOTA_FISIK_STATUS.HILANG]} ${isVoid ? 'opacity-40 cursor-not-allowed' : 'hover:opacity-90 cursor-pointer'}`}
795:               title={row.nota_fisik_catatan ? `Hilang: ${row.nota_fisik_catatan} (Klik untuk buka Detail)` : 'Nota fisik hilang (Klik untuk buka Detail)'}
796:             >
797:               <span>⚠ Hilang</span>
798:             </button>
799:           );
800:         }
801:         return (
802:           <label
803:             className={`inline-flex items-center gap-1.5 cursor-pointer select-none py-1 px-2.5 rounded border text-xs transition-all ${isAda
804:                 ? 'bg-[var(--color-green-light)] border-[var(--color-green)] text-[var(--color-green-dark)] font-semibold shadow-xs'
805:                 : 'bg-[var(--color-card)] border-[var(--color-border)] text-[var(--color-muted)] hover:border-[var(--color-primary)] hover:text-[var(--color-text)]'
806:               } ${isVoid ? 'opacity-40 cursor-not-allowed pointer-events-none' : ''}`}
807:             title={isAda ? 'Nota fisik sudah ada (klik untuk membatalkan)' : 'Centang jika nota fisik asli sudah diterima'}
808:           >
809:             <input
810:               type="checkbox"
811:               className="h-4 w-4 rounded border-[var(--color-border)] text-[var(--color-primary)] focus:ring-[var(--color-primary)] cursor-pointer"
812:               checked={isAda}
813:               disabled={isVoid || updatingNotaKode === row.kode}
814:               onChange={(e) => handleToggleRowNotaFisik(row.kode, e.target.checked, row.nota_fisik_catatan, v)}
815:             />
816:             <span>{isAda ? 'Ada' : 'Belum'}</span>
817:           </label>
818:         );
819:       },
820:     },
```

```jsx
931:           <select className={`${inputClass} max-w-[160px]`} value={filterNotaFisik} onChange={(e) => setFilterNotaFisik(e.target.value)}>
932:             <option value="">Semua Nota Fisik</option>
933:             <option value={NOTA_FISIK_STATUS.BELUM}>Nota Belum Ada</option>
934:             <option value={NOTA_FISIK_STATUS.ADA}>Nota Sudah Lengkap</option>
935:             <option value={NOTA_FISIK_STATUS.HILANG}>Nota Hilang</option>
936:           </select>
```

```jsx
987:               <div className="col-span-2 p-2.5 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] space-y-2">
988:                 <div className="flex flex-wrap items-center justify-between gap-2">
989:                   <span className="text-xs font-semibold text-[var(--color-muted)]">Verifikasi Nota Fisik</span>
990:                   <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${NOTA_FISIK_COLORS[detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM] || NOTA_FISIK_COLORS[NOTA_FISIK_STATUS.BELUM]}`}>
991:                     {detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM}
992:                   </span>
993:                 </div>
994:                 <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-start">
995:                   <div className="sm:col-span-4">
996:                     <select
997:                       className="w-full px-2.5 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded-md text-xs font-medium focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
998:                       value={detailNotaStatus}
999:                       disabled={detailData.status === TX.VOID || updatingNotaKode === detailData.kode}
1000:                       onChange={(e) => setDetailNotaStatus(e.target.value)}
1001:                     >
1002:                       <option value={NOTA_FISIK_STATUS.BELUM}>Belum Ada (BELUM)</option>
1003:                       <option value={NOTA_FISIK_STATUS.ADA}>Sudah Lengkap (ADA)</option>
1004:                       <option value={NOTA_FISIK_STATUS.HILANG}>Nota Hilang (HILANG)</option>
1005:                     </select>
1006:                   </div>
1007:                   <div className="sm:col-span-5">
1008:                     <textarea
1009:                       rows={2}
1010:                       className="w-full px-2.5 py-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
1011:                       value={detailNotaCatatan}
1012:                       disabled={detailData.status === TX.VOID || updatingNotaKode === detailData.kode}
1013:                       onChange={(e) => setDetailNotaCatatan(e.target.value)}
1014:                       placeholder={detailNotaStatus === NOTA_FISIK_STATUS.HILANG ? 'Wajib isi kronologi kehilangan nota...' : 'Catatan verifikasi nota fisik (opsional)...'}
1015:                     />
1016:                     {detailNotaStatus === NOTA_FISIK_STATUS.HILANG && !detailNotaCatatan.trim() && (
1017:                       <div className="text-[11px] text-[var(--color-red)] font-medium mt-0.5">
1018:                         Catatan kronologi wajib diisi jika status dinyatakan HILANG.
1019:                       </div>
1020:                     )}
1021:                   </div>
1022:                   <div className="sm:col-span-3 flex justify-end">
1023:                     <Button
1024:                       size="sm"
1025:                       onClick={handleSaveDetailNotaFisik}
1026:                       loading={updatingNotaKode === detailData.kode}
1027:                       disabled={
1028:                         detailData.status === TX.VOID ||
1029:                         updatingNotaKode === detailData.kode ||
1030:                         (detailNotaStatus === NOTA_FISIK_STATUS.HILANG && !detailNotaCatatan.trim()) ||
1031:                         (detailNotaStatus === (detailData.nota_fisik_status || NOTA_FISIK_STATUS.BELUM) &&
1032:                           detailNotaCatatan.trim() === (detailData.nota_fisik_catatan || '').trim())
1033:                       }
1034:                     >
1035:                       Simpan Status Nota
1036:                     </Button>
1037:                   </div>
1038:                 </div>
1039:               </div>
```

```jsx
1205:             {/* Ringkasan Finansial Tagihan */}
1206:             <div className="flex flex-wrap items-center gap-3 sm:gap-4 bg-[var(--color-card)] px-4 py-2 rounded-xl border border-[var(--color-border)] shadow-xs text-xs">
1207:               {totalDiskon > 0 && (
1208:                 <>
1209:                   <div className="flex items-baseline gap-1.5">
1210:                     <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Bruto:</span>
1211:                     <span className="font-mono-num font-medium text-[var(--color-muted)] text-sm">{formatRp(totalBruto)}</span>
1212:                   </div>
1213:                   <span className="text-[var(--color-border)] opacity-60">|</span>
1214:                   <div className="flex items-baseline gap-1.5">
1215:                     <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-red)]">- Diskon:</span>
1216:                     <span className="font-mono-num font-semibold text-[var(--color-red)] text-sm">-{formatRp(totalDiskon)}</span>
1217:                   </div>
1218:                   <span className="text-[var(--color-border)] opacity-60">|</span>
1219:                 </>
1220:               )}
1221:               <div className="flex items-baseline gap-1.5">
1222:                 <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Subtotal (DPP):</span>
1223:                 <span className="font-mono-num font-semibold text-[var(--color-fg)] text-sm">{formatRp(subtotal)}</span>
1224:               </div>
```

```jsx
1885:                 <table className="w-full text-left border-collapse whitespace-nowrap">
1886:                   <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] border-b border-[var(--color-border)] shadow-xs">
1887:                     <tr>
1888:                       <th className="px-2 py-2.5 w-10 text-center font-mono-num">No</th>
1889:                       <th className="px-2.5 py-2.5" style={{ minWidth: 215, width: '23%' }}>Master Barang / Jasa</th>
1890:                       <th className="px-2 py-2.5" style={{ minWidth: 115, width: 120 }}>Pembebanan Akun</th>
1891:                       {showRabCol && (
1892:                         <th className="px-2 py-2.5" style={{ minWidth: 185 }}>Komponen RAB (Opsional)</th>
1893:                       )}
1894:                       <th className="px-2 py-2.5" style={{ minWidth: 140 }}>Keterangan / Uraian</th>
1895:                       <th className="px-2 py-2.5 w-20 text-right" style={{ minWidth: 80 }}>Qty</th>
1896:                       <th className="px-2 py-2.5 w-16 text-center" style={{ minWidth: 65 }}>Satuan</th>
1897:                       <th className="px-2 py-2.5 w-32 text-right" style={{ minWidth: 120 }}>Harga Satuan</th>
1898:                       <th className="px-2 py-2.5 w-36 text-right" style={{ minWidth: 145 }}>Diskon</th>
1899:                       <th className="px-2.5 py-2.5 w-32 text-right" style={{ minWidth: 125 }}>Subtotal</th>
1900:                       <th className="px-2 py-2.5 w-10 text-center"></th>
1901:                     </tr>
1902:                   </thead>
1903:                   <tbody className="divide-y divide-[var(--color-border)] text-xs">
1904:                     {form.lines.map((line, idx) => {
1905:                       const { grossSen, diskonSen, netSen } = lineAmounts[idx] || calcPurchaseLineAmounts(line);
1906:                       return (
1907:                       <tr key={idx} className="group hover:bg-[var(--color-bg-hover)] transition-colors">
1908:                         <td className="px-2 py-2 text-center text-[var(--color-muted)] font-mono-num">{idx + 1}</td>
1909:                         <td className="px-2 py-2">
1910:                           <AsyncSearchableSelect
1911:                             value={line.inv_item_kode || ''}
1912:                             fetchOptions={fetchItemOptions}
1913:                             onChange={(val) => {
1914:                               setLine(idx, 'inv_item_kode', val);
1915:                               setLine(idx, 'coa_kode', '');
1916:                               getInventoryItems().then(data => {
1917:                                 const all = Array.isArray(data) ? data : (data.data || []);
1918:                                 const it = all.find(x => x.kode === val);
1919:                                 if (it) {
1920:                                   setLine(idx, 'deskripsi', it.nama);
1921:                                   setLine(idx, 'satuan', it.satuan_terkecil || it.satuan || '');
1922:                                   setLine(idx, 'item_jenis', it.jenis || '');
1923:                                 } else {
1924:                                   setLine(idx, 'item_jenis', '');
1925:                                 }
1926:                               });
1927:                             }}
1928:                             placeholder="-- Ketik untuk Cari Item --"
1929:                           />
1930:                         </td>
1931:                         <td className="px-2 py-2">
1932:                           <span className="inline-flex items-center px-2 py-1 rounded text-[11px] font-medium text-[var(--color-muted)] bg-[var(--color-bg-secondary)] border border-[var(--color-border)] whitespace-nowrap">
1933:                             {line.inv_item_kode ? 'Otomatis (Kategori)' : 'Pilih Master Item'}
1934:                           </span>
1935:                         </td>
1936:                         {showRabCol && (
1937:                           <td className="px-2 py-2">
1938:                             <select
1939:                               className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1940:                               value={line.rab_komponen_kode || ''}
1941:                               onChange={(e) => {
1942:                                 const val = e.target.value;
1943:                                 const rk = rabOptions.find((item) => item.kode === val);
1944:                                 setForm((prev) => ({
1945:                                   ...prev,
1946:                                   lines: prev.lines.map((rowLine, i) =>
1947:                                     i === idx
1948:                                       ? {
1949:                                           ...rowLine,
1950:                                           rab_komponen_kode: val,
1951:                                           rab_ref_meta: rk ? `${rk.uraian} (${rk.tipe})` : '',
1952:                                         }
1953:                                       : rowLine
1954:                                   ),
1955:                                 }));
1956:                               }}
1957:                               title="Komponen RAB APPROVED (opsional)"
1958:                             >
1959:                               <option value="">-- Tanpa Tautan RAB --</option>
1960:                               {rabOptions.map((rk) => (
1961:                                 <option key={rk.kode} value={rk.kode}>
1962:                                   {rk.kode} — {rk.uraian} ({rk.tipe})
1963:                                 </option>
1964:                               ))}
1965:                             </select>
1966:                           </td>
1967:                         )}
1968:                         <td className="px-2 py-2">
1969:                           <input
1970:                             type="text"
1971:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1972:                             value={line.deskripsi}
1973:                             onChange={(e) => setLine(idx, 'deskripsi', e.target.value)}
1974:                             placeholder="Catatan / spesifikasi..."
1975:                           />
1976:                         </td>
1977:                         <td className="px-2 py-2">
1978:                           <CurrencyInput
1979:                             allowDecimal={true}
1980:                             min="0"
1981:                             step="any"
1982:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1983:                             value={line.jumlah}
1984:                             onChange={(e) => setLine(idx, 'jumlah', e.target.value)}
1985:                             placeholder="0"
1986:                           />
1987:                         </td>
1988:                         <td className="px-2 py-2">
1989:                           <input
1990:                             type="text"
1991:                             className="w-full px-1.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs text-center focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1992:                             value={line.satuan || ''}
1993:                             onChange={(e) => setLine(idx, 'satuan', e.target.value)}
1994:                             placeholder="-"
1995:                           />
1996:                         </td>
1997:                         <td className="px-2 py-2">
1998:                           <CurrencyInput
1999:                             min="0"
2000:                             step="any"
2001:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
2002:                             value={line.harga_satuan}
2003:                             placeholder="0"
2004:                             onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
2005:                             onKeyDown={(e) => {
2006:                               if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
2007:                                 if (!line.inv_item_kode || !line.jumlah || parseFloat(line.jumlah) <= 0 || !line.harga_satuan || parseFloat(line.harga_satuan) <= 0) {
2008:                                   return;
2009:                                 }
2010:                                 e.preventDefault();
2011:                                 addLine();
2012:                               }
2013:                             }}
2014:                           />
2015:                         </td>
2016:                         <td className="px-2 py-2">
2017:                           <div className="flex items-center rounded-md border border-[var(--color-border)] bg-[var(--color-bg)] focus-within:ring-1 focus-within:ring-[var(--color-blue-light)]">
2018:                             <input
2019:                               type="number"
2020:                               min="0"
2021:                               max={line.diskon_tipe === 'persen' ? 100 : undefined}
2022:                               step="any"
2023:                               className="w-full min-w-0 px-2 py-1.5 text-xs text-right font-mono-num bg-transparent border-none focus:outline-none"
2024:                               value={line.diskon_nilai ?? ''}
2025:                               placeholder="0"
2026:                               onChange={(e) => {
2027:                                 const val = e.target.value;
2028:                                 setForm((prev) => ({
2029:                                   ...prev,
2030:                                   lines: prev.lines.map((l, i) => {
2031:                                     if (i !== idx) return l;
2032:                                     const updated = { ...l, diskon_nilai: val };
2033:                                     updated.nominal_diskon = calcPurchaseLineAmounts(updated).nominalDiskon;
2034:                                     return updated;
2035:                                   }),
2036:                                 }));
2037:                               }}
2038:                             />
2039:                             <button
2040:                               type="button"
2041:                               title={`Mode Diskon: ${line.diskon_tipe === 'persen' ? 'Persen (%)' : 'Nominal (Rp)'}. Klik untuk beralih.`}
2042:                               className="px-2 py-1.5 text-[11px] font-bold text-[var(--color-muted)] hover:text-[var(--color-text)] border-l border-[var(--color-border)] bg-[var(--color-card)] hover:bg-[var(--color-bg-hover)] transition-colors shrink-0 rounded-r-md"
2043:                               onClick={() => {
2044:                                 const newType = line.diskon_tipe === 'persen' ? 'nominal' : 'persen';
2045:                                 const curCalc = calcPurchaseLineAmounts(line);
2046:                                 let newDisplayVal = '';
2047:                                 if (newType === 'persen') {
2048:                                   newDisplayVal = (curCalc.grossSen > 0 && curCalc.diskonSen > 0)
2049:                                     ? Number(((curCalc.diskonSen / curCalc.grossSen) * 100).toFixed(2)).toString()
2050:                                     : '';
2051:                                 } else {
2052:                                   newDisplayVal = curCalc.diskonSen > 0 ? String(curCalc.diskonSen / 100) : '';
2053:                                 }
2054:                                 setForm((prev) => ({
2055:                                   ...prev,
2056:                                   lines: prev.lines.map((l, i) => {
2057:                                     if (i !== idx) return l;
2058:                                     const updated = { ...l, diskon_tipe: newType, diskon_nilai: newDisplayVal };
2059:                                     updated.nominal_diskon = calcPurchaseLineAmounts(updated).nominalDiskon;
2060:                                     return updated;
2061:                                   }),
2062:                                 }));
2063:                               }}
2064:                             >
2065:                               {line.diskon_tipe === 'persen' ? '%' : 'Rp'}
2066:                             </button>
2067:                           </div>
2068:                           {diskonSen > 0 && line.diskon_tipe === 'persen' && (
2069:                             <div className="text-[10px] text-right font-mono-num text-[var(--color-red)] mt-0.5">
2070:                               -{formatRp(diskonSen / 100)}
2071:                             </div>
2072:                           )}
2073:                         </td>
2074:                         <td className="px-2.5 py-2 text-right font-mono-num font-bold text-xs text-[var(--color-fg)]">
2075:                           {diskonSen > 0 && (
2076:                             <div className="text-[10px] font-normal text-[var(--color-muted)] line-through">
2077:                               {formatRp(grossSen / 100)}
2078:                             </div>
2079:                           )}
2080:                           <div>{formatRp(netSen / 100)}</div>
2081:                         </td>
2082:                         <td className="px-2 py-2 text-center">
2083:                           <button
2084:                             type="button"
2085:                             className="p-1 rounded text-[var(--color-muted)] hover:text-[var(--color-red)] hover:bg-[var(--color-red-light)] transition-colors"
2086:                             onClick={() => removeLine(idx)}
2087:                             title="Hapus Baris"
2088:                           >
2089:                             ✕
2090:                           </button>
2091:                         </td>
2092:                       </tr>
2093:                       );
2094:                     })}
2095:                   </tbody>
2096:                 </table>
```

---

## 3. `frontend-v2\src\components\SlipKlipPreviewModal.jsx` [TERBUKA]

### 3.1 Import, Handler Anti-Timpa `HILANG`, & Counts (baris 1–131)

```jsx
1: import { useState, useEffect, useCallback, useRef } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getPurchaseSlipKlipData, updatePurchaseInvoiceNotaFisik } from '../api/purchase';
6: import { NOTA_FISIK_STATUS } from '../api/enums';
7: import { useToast } from '../context/ToastContext';
8: 
9: export default function SlipKlipPreviewModal({
10:   isOpen,
11:   onClose,
12:   initialStartKode = '',
13:   initialEndKode = '',
14:   initialKodes = '',
15:   initialStartDate = '',
16:   initialEndDate = '',
17:   onNotaStatusChanged = null,
18: }) {
19:   const { toast } = useToast();
20:   const [loading, setLoading] = useState(false);
21:   const [data, setData] = useState(null);
22:   const [startKode, setStartKode] = useState(initialStartKode);
23:   const [endKode, setEndKode] = useState(initialEndKode);
24:   const [startDate, setStartDate] = useState(initialStartDate);
25:   const [endDate, setEndDate] = useState(initialEndDate);
26:   const [updatingKode, setUpdatingKode] = useState(null);
27:   const printAreaRef = useRef(null);
28: 
29:   // Sinkronisasi prop saat modal dibuka
30:   useEffect(() => {
31:     if (isOpen) {
32:       setStartKode(initialStartKode);
33:       setEndKode(initialEndKode);
34:       setStartDate(initialStartDate);
35:       setEndDate(initialEndDate);
36:       document.body.classList.add('slip-klip-printing-active');
37:     } else {
38:       document.body.classList.remove('slip-klip-printing-active');
39:     }
40:     return () => {
41:       document.body.classList.remove('slip-klip-printing-active');
42:     };
43:   }, [isOpen, initialStartKode, initialEndKode, initialStartDate, initialEndDate]);
44: 
45:   const loadSlipData = useCallback(async () => {
46:     setLoading(true);
47:     try {
48:       const params = {};
49:       if (initialKodes) params.kodes = initialKodes;
50:       if (startKode.trim()) params.start_kode = startKode.trim();
51:       if (endKode.trim()) params.end_kode = endKode.trim();
52:       if (!startKode.trim() && !endKode.trim() && !initialKodes) {
53:         if (startDate) params.start_date = startDate;
54:         if (endDate) params.end_date = endDate;
55:       }
56:       const res = await getPurchaseSlipKlipData(params);
57:       const payload = res?.data || res;
58:       setData(payload);
59:     } catch (err) {
60:       toast(err?.message || 'Gagal memuat data slip klip', 'error');
61:     } finally {
62:       setLoading(false);
63:     }
64:   }, [initialKodes, startKode, endKode, startDate, endDate, toast]);
65: 
66:   useEffect(() => {
67:     if (isOpen) {
68:       loadSlipData();
69:     } else {
70:       setData(null);
71:     }
72:   }, [isOpen, loadSlipData]);
73: 
74:   // Toggle checklist nota fisik langsung dari preview layar (hanya BELUM <-> ADA; HILANG dikunci)
75:   const handleTogglePhysicalStatus = async (kode, currentStatus) => {
76:     if (currentStatus === NOTA_FISIK_STATUS.HILANG) return;
77:     const nextStatus = currentStatus === NOTA_FISIK_STATUS.ADA ? NOTA_FISIK_STATUS.BELUM : NOTA_FISIK_STATUS.ADA;
78:     const nextCatatan = nextStatus === NOTA_FISIK_STATUS.ADA ? 'Diverifikasi langsung dari preview layar' : '';
79:     setUpdatingKode(kode);
80:     try {
81:       await updatePurchaseInvoiceNotaFisik(kode, {
82:         status: nextStatus,
83:         catatan: nextCatatan,
84:       });
85:       toast(`Nota fisik ${kode} ${nextStatus === NOTA_FISIK_STATUS.ADA ? 'diterima (ADA)' : 'ditandai BELUM'}`, 'success');
86:       
87:       // Update state data lokal secara instan
88:       setData((prev) => {
89:         if (!prev) return prev;
90:         const newItems = (prev.items || []).map((it) =>
91:           it.kode === kode ? { ...it, nota_fisik_status: nextStatus, nota_fisik_catatan: nextCatatan } : it
92:         );
93:         const activeItems = newItems.filter((it) => !it.is_void);
94:         const newAdaCount = activeItems.filter((it) => it.nota_fisik_status === NOTA_FISIK_STATUS.ADA).length;
95:         const newHilangCount = activeItems.filter((it) => it.nota_fisik_status === NOTA_FISIK_STATUS.HILANG).length;
96:         const newBelumCount = activeItems.length - newAdaCount - newHilangCount;
97:         return {
98:           ...prev,
99:           items: newItems,
100:           ada_count: newAdaCount,
101:           hilang_count: newHilangCount,
102:           belum_count: newBelumCount,
103:         };
104:       });
105: 
106:       // Beritahu parent agar tabel utama ikut tersinkronisasi
107:       if (onNotaStatusChanged) {
108:         onNotaStatusChanged(kode, nextStatus, nextCatatan);
109:       }
110:     } catch (err) {
111:       toast(err?.message || 'Gagal memperbarui status nota fisik', 'error');
112:     } finally {
113:       setUpdatingKode(null);
114:     }
115:   };
116: 
117:   // Cetak WYSIWYG murni (HANYA mencetak lembar nota #printable-slip-sheet tanpa chrome/modal/printscreen)
118:   const handlePrintWysiwyg = () => {
119:     window.print();
120:   };
121: 
122:   const items = data?.items || [];
123:   const activeCount = data?.active_count || 0;
124:   const voidCount = data?.void_count || 0;
125:   const adaCount = data?.ada_count || 0;
126:   const hilangCount = data?.hilang_count ?? items.filter((it) => !it.is_void && it.nota_fisik_status === NOTA_FISIK_STATUS.HILANG).length;
127:   const totalAktifSen = data?.total_aktif_sen || 0;
128:   const totalAktifNominal = totalAktifSen / 100;
129:   const branchName = data?.branch?.name || 'KANTOR PUSAT COFFEECO';
130:   const numberRange = data?.document?.number_range || '-';
```

### 3.2 Badge Toolbar, Tabel `HILANG` + Catatan, & Footer (baris 201–222 dan 297–400)

```jsx
201:           <div className="flex items-center gap-3 text-xs font-medium">
202:             <span className="px-2.5 py-1 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
203:               Faktur Sah: <strong>{activeCount}</strong>
204:             </span>
205:             <span className="px-2.5 py-1 rounded bg-[var(--color-green-light)] text-[var(--color-green-dark)] border border-[var(--color-green)]">
206:               Nota Fisik: <strong>{adaCount}</strong> / {activeCount}
207:             </span>
208:             {hilangCount > 0 && (
209:               <span className="px-2.5 py-1 rounded bg-[var(--color-red-light)] text-[var(--color-red-dark)] border border-[var(--color-red)]">
210:                 Hilang: <strong>{hilangCount}</strong>
211:               </span>
212:             )}
213:             {voidCount > 0 && (
214:               <span className="px-2.5 py-1 rounded bg-[var(--color-red-light)] text-[var(--color-red-dark)] border border-[var(--color-red)]">
215:                 VOID: <strong>{voidCount}</strong>
216:               </span>
217:             )}
218:             <span className="px-2.5 py-1 rounded bg-[var(--color-card)] border border-[var(--color-border)] font-mono-num text-[var(--color-primary)] font-bold">
219:               Total: {formatRp(totalAktifNominal)}
220:             </span>
221:           </div>
222:         </div>
```

```jsx
297:                         items.map((row, idx) => {
298:                           const isAda = row.nota_fisik_status === NOTA_FISIK_STATUS.ADA;
299:                           const isHilang = row.nota_fisik_status === NOTA_FISIK_STATUS.HILANG;
300:                           return (
301:                             <tr
302:                               key={row.kode || idx}
303:                               className={`border-b border-gray-800 ${
304:                                 row.is_void ? 'void-row bg-gray-50 text-gray-500 italic' : 'hover:bg-blue-50/40'
305:                               }`}
306:                             >
307:                               <td className="border border-gray-900 px-2 py-1 text-center font-mono-num font-medium">
308:                                 {idx + 1}
309:                               </td>
310:                               <td className="border border-gray-900 px-2 py-1 font-mono-num font-bold text-gray-900">
311:                                 {row.kode}
312:                               </td>
313:                               <td className="border border-gray-900 px-2 py-1 font-mono-num text-gray-700">
314:                                 {row.no_ref_eksternal || '-'}
315:                               </td>
316:                               <td className="border border-gray-900 px-2 py-1 text-center font-mono-num">
317:                                 {formatDate(row.tanggal)}
318:                               </td>
319:                               <td className="border border-gray-900 px-2 py-1">
320:                                 {row.is_void ? (
321:                                   <div className="flex items-center gap-1.5">
322:                                     <span className="font-bold tracking-wide text-gray-600 line-through">
323:                                       {row.vendor_nama}
324:                                     </span>
325:                                     <span className="void-badge font-bold text-red-600 font-mono-num">
326:                                       [*** VOID / BATAL ***]
327:                                     </span>
328:                                   </div>
329:                                 ) : (
330:                                   <div>
331:                                     <span className="font-medium text-gray-900">{row.vendor_nama}</span>
332:                                     {isHilang && row.nota_fisik_catatan && (
333:                                       <div className="text-[10px] text-red-700 mt-0.5">
334:                                         <strong>Catatan Hilang:</strong> {row.nota_fisik_catatan}
335:                                       </div>
336:                                     )}
337:                                   </div>
338:                                 )}
339:                               </td>
340:                               <td className="border border-gray-900 px-2 py-1 text-right font-mono-num font-bold">
341:                                 {row.is_void ? (
342:                                   <span className="text-gray-400">Rp 0</span>
343:                                 ) : (
344:                                   formatRp(row.total_sen / 100)
345:                                 )}
346:                               </td>
347:                               <td className="border border-gray-900 px-2 py-1 text-center">
348:                                 {row.is_void ? (
349:                                   <span className="text-gray-400 text-[10px] font-mono-num">[-] VOID</span>
350:                                 ) : isHilang ? (
351:                                   <>
352:                                     <span
353:                                       className="inline-flex items-center px-1.5 py-0.5 rounded bg-red-100 text-red-700 border border-red-300 text-[10px] font-bold print-hidden"
354:                                       title={row.nota_fisik_catatan ? `Hilang: ${row.nota_fisik_catatan} (ubah melalui Detail Faktur)` : 'Nota fisik hilang (ubah melalui Detail Faktur)'}
355:                                     >
356:                                       ⚠ HILANG
357:                                     </span>
358:                                     <span className="hidden print:inline-block font-mono-num font-bold text-xs text-red-700">
359:                                       ✕ HILANG
360:                                     </span>
361:                                   </>
362:                                 ) : (
363:                                   <>
364:                                     <label className="inline-flex items-center gap-1 cursor-pointer select-none print-hidden">
365:                                       <input
366:                                         type="checkbox"
367:                                         className="h-3.5 w-3.5 rounded border-gray-600 text-blue-600 cursor-pointer"
368:                                         checked={isAda}
369:                                         disabled={updatingKode === row.kode}
370:                                         onChange={() => handleTogglePhysicalStatus(row.kode, row.nota_fisik_status)}
371:                                       />
372:                                       <span className={`text-[11px] font-bold ${isAda ? 'text-green-700' : 'text-gray-500'}`}>
373:                                         {isAda ? 'Ada' : 'Belum'}
374:                                       </span>
375:                                     </label>
376:                                     <span className="hidden print:inline-block font-mono-num font-bold text-xs text-black">
377:                                       {isAda ? '☑ ADA' : '☐ BELUM'}
378:                                     </span>
379:                                   </>
380:                                 )}
381:                               </td>
382:                             </tr>
383:                           );
384:                         })
385:                       )}
386:                     </tbody>
387:                     <tfoot>
388:                       <tr className="bg-gray-100 font-bold border-t-2 border-gray-900">
389:                         <td colSpan={5} className="border border-gray-900 px-3 py-1.5 text-right uppercase text-[11px]">
390:                           Grand Total Pengeluaran Sah (Eksklusif VOID):
391:                         </td>
392:                         <td className="border border-gray-900 px-2 py-1.5 text-right font-mono-num text-sm text-gray-900">
393:                           {formatRp(totalAktifNominal)}
394:                         </td>
395:                         <td className="border border-gray-900 px-2 py-1.5 text-center text-[11px]">
396:                           <div>{adaCount} / {activeCount} Ada</div>
397:                           {hilangCount > 0 && (
398:                             <div className="text-[10px] text-red-700 font-bold">{hilangCount} Hilang</div>
399:                           )}
400:                         </td>
```

---

## 4. `frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx` [TERBUKA]

### 4.1 Import Enum, `TX.VOID`, & Blok Nota Fisik 3-Status + Catatan (baris 1–7, 31–36, 156–182)

```jsx
1: import { useState, useEffect } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp, terbilangRupiah } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getSettings } from '../api/settings';
6: import { TX, NOTA_FISIK_STATUS } from '../api/enums';
7: 
```

```jsx
31:   const inv = invoiceData || {};
32:   const lines = inv.lines || [];
33:   const isVoid = inv.status === TX.VOID;
34:   const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
35:   const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
36:   const companyKota = settings?.company_city || settings?.city || 'Jakarta';
```

```jsx
156:                   <div className="flex justify-between">
157:                     <span className="text-gray-600">Status Faktur:</span>
158:                     <span className="font-semibold text-gray-900">{inv.status || 'OUTSTANDING'}</span>
159:                   </div>
160:                   <div className="flex justify-between">
161:                     <span className="text-gray-600">Nota Fisik:</span>
162:                     <span className={`font-semibold ${
163:                       inv.nota_fisik_status === NOTA_FISIK_STATUS.ADA
164:                         ? 'text-green-700'
165:                         : inv.nota_fisik_status === NOTA_FISIK_STATUS.HILANG
166:                           ? 'text-red-700'
167:                           : 'text-gray-500'
168:                     }`}>
169:                       {inv.nota_fisik_status === NOTA_FISIK_STATUS.ADA
170:                         ? '✔ ADA'
171:                         : inv.nota_fisik_status === NOTA_FISIK_STATUS.HILANG
172:                           ? '⚠ HILANG'
173:                           : NOTA_FISIK_STATUS.BELUM}
174:                     </span>
175:                   </div>
176:                   {inv.nota_fisik_status === NOTA_FISIK_STATUS.HILANG && inv.nota_fisik_catatan && (
177:                     <div className="text-[10px] text-red-700 bg-red-50 border border-red-200 rounded px-2 py-1">
178:                       <span className="font-semibold">Catatan Hilang:</span> {inv.nota_fisik_catatan}
179:                     </div>
180:                   )}
181:                 </div>
182:               </div>
```
