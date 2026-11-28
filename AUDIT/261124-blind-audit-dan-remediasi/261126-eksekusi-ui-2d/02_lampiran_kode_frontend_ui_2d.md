# Lampiran 2: Isi Akhir Verbatim Frontend — Sub-Wave UI-2D

Berkas ini memuat isi akhir file verbatim bernomor baris eksak untuk seluruh berkas frontend dan klien API yang diubah atau dibuat dalam ruang lingkup Sub-Wave UI-2D.

---

## 1. `frontend-v2\src\api\purchase.js` (baris 95–145)
```javascript
95:     if (res && res.data) return { ...res, data: res.data.map(mapSalesInvoice) };
96:     return res;
97:   });
98: };
99: export const getSalesInvoice      = (kode)  => GET(`/sales/invoices/${kode}`).then(res => res ? mapSalesInvoice(res.data || res) : res);
100: export const createSalesInvoice   = (body)  => POST('/sales/invoices', body);
101: export const voidSalesInvoice = (kode, reason = '') => {
102:   const q = typeof reason === 'string' && reason.trim()
103:     ? `?reason=${encodeURIComponent(reason.trim())}`
104:     : '';
105:   return DEL(`/sales/invoices/${encodeURIComponent(kode)}${q}`);
106: };
107: export const previewSalesInvoice = (kode) => downloadFile(
108:   `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-preview?output_format=PDF`,
109:   `${kode}-preview.pdf`,
110: );
111: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
112: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
113: export const printSalesInvoice = (kode) => postDownloadFile(
114:   `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-print?output_format=PDF`,
115:   `${kode}.pdf`,
116: );
117: export const downloadSalesRegisterPdf = (params) => {
118:   const q = new URLSearchParams(params).toString();
119:   return downloadFile(`/sales/reports/invoice-register/pdf?${q}`, 'register-faktur-penjualan.pdf');
120: };
121: export const getSalesSummary      = ()      => GET('/sales/summary');
122: 
123: // ── Sales Payments ─────────────────────────────────────────────────
124: export const getSalesPayments     = (params = {}) => {
125:   const q = new URLSearchParams(params).toString();
126:   return GET(`/sales/payments-in${q ? '?' + q : ''}`);
127: };
128: export const createSalesPayment   = (body)  => POST('/sales/payments-in', body);
129: export const voidSalesPayment = (kode, reason = '') => {
130:   const q = typeof reason === 'string' && reason.trim()
131:     ? `?reason=${encodeURIComponent(reason.trim())}`
132:     : '';
133:   return DEL(`/sales/payments-in/${encodeURIComponent(kode)}${q}`);
134: };
```

---

## 2. `frontend-v2\src\api\customer_dp.js` (baris 1–38)
```javascript
1: // frontend-v2/src/api/customer_dp.js
2: // WS-4 UI (2026-09-07): Uang Muka Pelanggan (Customer Down Payment).
3: // Backend: routes/customer_dp_api.py + routes/customer_dp_print_api.py
4: // Kontrak nominal: body Decimal rupiah (backend konversi ke sen).
5: import { GET, POST, DEL, downloadFile, postDownloadFile } from './client';
6: 
7: export const listDownPayments = (params = {}) => {
8:   const q = new URLSearchParams(params).toString();
9:   return GET(`/sales/down-payments${q ? '?' + q : ''}`);
10: };
11: 
12: export const getDownPayment = (kode) => GET(`/sales/down-payments/${kode}`);
13: 
14: // body: { customer_kode, tanggal, payment_method_kode, bank_account_kode?,
15: //         nominal_total, dpp?, keterangan?, no_ref_eksternal? }
16: export const createDownPayment = (body) => POST('/sales/down-payments', body);
17: 
18: export const applyDownPayment = (kode, body) =>
19:   POST(`/sales/down-payments/${kode}/apply`, body); // body: { invoice_kode, nominal_alokasi, tanggal? }
20: 
21: export const voidDownPayment = (kode, reason = '') => {
22:   const q = typeof reason === 'string' && reason.trim()
23:     ? `?reason=${encodeURIComponent(reason.trim())}`
24:     : '';
25:   return DEL(`/sales/down-payments/${encodeURIComponent(kode)}${q}`);
26: };
27: 
28: export const postDownPayment = (kode, body = {}) =>
29:   POST(`/sales/down-payments/${encodeURIComponent(kode)}/post`, body);
30: 
31: // body: { action: 'REFUND'|'FORFEIT', keterangan?, bank_account_kode?, metode_pembayaran?, tanggal? }
32: export const resolveDownPayment = (kode, body) => POST(`/sales/down-payments/${kode}/resolve`, body);
33: 
34: export const previewDPReceipt = (kode) =>
35:   downloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-preview`, `kwitansi-${kode}.pdf`);
36: 
37: export const printDPReceipt = (kode) =>
38:   postDownloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-print`, `kwitansi-${kode}.pdf`);
```

---

## 3. `frontend-v2\src\components\VoidReasonModal.jsx` (baris 1–70)
```jsx
1: import { Modal, Button } from './ui';
2: 
3: const inputClass =
4:   'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
5: 
6: export default function VoidReasonModal({
7:   isOpen,
8:   onClose,
9:   onConfirm,
10:   title,
11:   warningTitle = 'Peringatan Konsekuensi Akuntansi:',
12:   consequences = [],
13:   requireReason = true,
14:   reason = '',
15:   onReasonChange,
16:   placeholder = 'Tuliskan alasan pembatalan dokumen...',
17:   confirmLabel = 'Konfirmasi VOID',
18:   loading = false,
19: }) {
20:   const trimmedReason = String(reason || '').trim();
21: 
22:   return (
23:     <Modal isOpen={isOpen} onClose={onClose} title={title} size="md" loading={loading}>
24:       <div className="space-y-4">
25:         <div className="p-3 bg-[var(--color-red-light)] border border-[var(--color-red)]/30 rounded-lg text-xs text-[var(--color-red-dark)] space-y-1.5">
26:           <p className="font-bold flex items-center gap-1.5 text-sm">
27:             <span>⚠️</span> {warningTitle}
28:           </p>
29:           {consequences.length > 0 && (
30:             <ul className="list-disc pl-4 space-y-1">
31:               {consequences.map((item, idx) => (
32:                 <li key={idx}>{item}</li>
33:               ))}
34:             </ul>
35:           )}
36:         </div>
37: 
38:         {requireReason && (
39:           <div>
40:             <label className="block text-xs font-semibold text-[var(--color-text)] mb-1">
41:               Alasan Pembatalan / Void <span className="text-[var(--color-red)]">*</span>
42:             </label>
43:             <textarea
44:               rows={3}
45:               value={reason}
46:               onChange={(e) => onReasonChange?.(e.target.value)}
47:               placeholder={placeholder}
48:               className={inputClass}
49:             />
50:           </div>
51:         )}
52: 
53:         <div className="flex justify-end gap-2 pt-2 border-t border-[var(--color-border)]">
54:           <Button variant="ghost" size="sm" onClick={onClose} disabled={loading}>
55:             Batal
56:           </Button>
57:           <Button
58:             variant="danger"
59:             size="sm"
60:             onClick={onConfirm}
61:             loading={loading}
62:             disabled={loading || (requireReason && !trimmedReason)}
63:           >
64:             {confirmLabel}
65:           </Button>
66:         </div>
67:       </div>
68:     </Modal>
69:   );
70: }
```

---

## 4. `frontend-v2\src\pages\SalesInvoicesPage.jsx`

### 4.1 Import & State (baris 18–21, 92–95)
```jsx
18: import CoaSelect from '../components/CoaSelect';
19: import CommercialInvoicePreviewModal from '../components/CommercialInvoicePreviewModal';
20: import VoidReasonModal from '../components/VoidReasonModal';
```
```jsx
92:   const [voidLoading, setVoidLoading] = useState(null);
93:   const [voidModalTarget, setVoidModalTarget] = useState(null);
94:   const [voidReason, setVoidReason] = useState('');
```

### 4.2 Handler, Tombol Tabel, Tombol Detail, & Render Modal (baris 397–437, 479–491, 575–585, 1254–1272)
```jsx
397:   const openVoidModal = (target) => {
398:     const id = typeof target === 'object' ? target.kode : target;
399:     const rowStatus = typeof target === 'object' ? target.status : (detailData?.kode === id ? detailData.status : null);
400: 
401:     if (rowStatus && (rowStatus === TX.PARTIAL || rowStatus === TX.LUNAS)) {
402:       alert(`Faktur ${id} berstatus ${rowStatus} dan memiliki transaksi penerimaan/pembayaran aktif.\n\nSesuai standar akuntansi akrual, faktur tidak dapat dibatalkan langsung sebelum seluruh voucher pembayaran terkait dibatalkan.\n\nSilakan buka menu Penerimaan Penjualan (Sales Payments) dan batalkan (VOID) penerimaan pembayaran terkait terlebih dahulu.`);
403:       return;
404:     }
405: 
406:     setVoidModalTarget({ kode: id, status: rowStatus });
407:     setVoidReason('');
408:   };
409: 
410:   const closeVoidModal = () => {
411:     if (voidLoading) return;
412:     setVoidModalTarget(null);
413:     setVoidReason('');
414:   };
415: 
416:   const handleConfirmVoid = async () => {
417:     if (!voidModalTarget?.kode) return;
418:     const id = voidModalTarget.kode;
419:     const trimmedReason = voidReason.trim();
420:     if (!trimmedReason) {
421:       toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
422:       return;
423:     }
424:     setVoidLoading(id);
425:     try {
426:       await voidSalesInvoice(id, trimmedReason);
427:       toast('Invoice berhasil di-void', 'success');
428:       setVoidModalTarget(null);
429:       setVoidReason('');
430:       load();
431:       if (detailOpen) { setDetailOpen(false); setDetailData(null); }
432:     } catch (e) {
433:       toast(e?.message || 'Gagal void', 'error');
434:     } finally {
435:       setVoidLoading(null);
436:     }
437:   };
```
```jsx
479:           {row.status !== TX.VOID && (
480:             <Button
481:               size="sm"
482:               variant="ghost"
483:               onClick={() => openVoidModal(row)}
484:               loading={voidLoading === row.kode}
485:               className="text-[var(--color-red)]"
486:               title={row.status === TX.OUTSTANDING ? 'Batalkan faktur ini' : 'Faktur memiliki pembayaran aktif. Klik untuk petunjuk pembatalan.'}
487:             >
488:               Void
489:             </Button>
490:           )}
```
```jsx
575:             {detailData.status !== TX.VOID && (
576:               <Button
577:                 variant="danger"
578:                 size="sm"
579:                 onClick={() => openVoidModal(detailData)}
580:                 loading={voidLoading === detailData?.kode}
581:                 title={detailData.status === TX.OUTSTANDING ? 'Batalkan faktur ini' : 'Faktur memiliki pembayaran aktif. Klik untuk petunjuk pembatalan.'}
582:               >
583:                 Void
584:               </Button>
585:             )}
```
```jsx
1254:       <VoidReasonModal
1255:         isOpen={Boolean(voidModalTarget)}
1256:         onClose={closeVoidModal}
1257:         onConfirm={handleConfirmVoid}
1258:         title={`Batalkan Faktur Penjualan (VOID): ${voidModalTarget?.kode || ''}`}
1259:         consequences={[
1260:           'Sistem akan membukukan Jurnal Pembalik (Reversal Entry) untuk menganulir piutang usaha, pendapatan, dan pajak faktur ini.',
1261:           'Mutasi persediaan keluar terkait faktur (bila ada) akan dibatalkan otomatis.',
1262:           'Status faktur akan terkunci permanen sebagai VOID.',
1263:         ]}
1264:         requireReason={true}
1265:         reason={voidReason}
1266:         onReasonChange={setVoidReason}
1267:         placeholder="Contoh: Salah input item/pelanggan atau pesanan dibatalkan..."
1268:         confirmLabel="Konfirmasi VOID Faktur"
1269:         loading={Boolean(voidLoading)}
1270:       />
1271:     </div>
1272:   );
```

---

## 5. `frontend-v2\src\pages\SalesPaymentsPage.jsx`

### 5.1 Import & State (baris 17–20, 62–64)
```jsx
17: import CoaSelect from '../components/CoaSelect';
18: import SalesReceiptPreviewModal from '../components/SalesReceiptPreviewModal';
19: import VoidReasonModal from '../components/VoidReasonModal';
```
```jsx
62:   const [voidingKode, setVoidingKode] = useState('');
63:   const [voidModalTarget, setVoidModalTarget] = useState(null);
64:   const [voidReason, setVoidReason] = useState('');
```

### 5.2 Handler, Kolom Status/Aksi, & Render Modal (baris 288–321, 344–380, 937–957)
```jsx
288:   const openVoidModal = (row) => {
289:     if (!row?.kode) return;
290:     setVoidModalTarget(row);
291:     setVoidReason('');
292:   };
293: 
294:   const closeVoidModal = () => {
295:     if (voidingKode) return;
296:     setVoidModalTarget(null);
297:     setVoidReason('');
298:   };
299: 
300:   const handleConfirmVoid = async () => {
301:     const kode = voidModalTarget?.kode;
302:     if (!kode) return;
303:     const trimmedReason = voidReason.trim();
304:     if (!trimmedReason) {
305:       toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
306:       return;
307:     }
308:     setVoidingKode(kode);
309:     try {
310:       await voidSalesPayment(kode, trimmedReason);
311:       toast(`Penerimaan ${kode} berhasil dibatalkan`, 'success');
312:       setVoidModalTarget(null);
313:       setVoidReason('');
314:       load();
315:       loadInvoices();
316:     } catch (e) {
317:       toast(e?.message || 'Gagal membatalkan penerimaan', 'error');
318:     } finally {
319:       setVoidingKode('');
320:     }
321:   };
```
```jsx
344:     { key: 'status', label: 'Status', width: '110px', render: (v) => {
345:       const isVoid = v === TX.VOID;
346:       return (
347:         <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
348:           isVoid ? 'bg-[var(--color-red-light,#fee2e2)] text-[var(--color-red-dark,#991b1b)]' : 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]'
349:         }`}>
350:           {isVoid ? 'Dibatalkan' : 'Tercatat'}
351:         </span>
352:       );
353:     } },
354:     { key: 'no_ref_eksternal', label: 'Ref', width: '120px', render: (v) => v || '-' },
355:     { key: 'actions', label: '', width: '230px', render: (_, row) => {
356:       const isVoid = row.status === TX.VOID;
357:       return (
358:         <div className="flex justify-end gap-1">
359:           <Button
360:             size="sm"
361:             variant="secondary"
362:             onClick={() => { setSelectedPaymentData(row); setReceiptPreviewOpen(true); }}
363:             title="Pratinjau &amp; Cetak Kwitansi Resmi (A5 Landscape)"
364:           >
365:             🧾 Kwitansi (A5)
366:           </Button>
367:           {!isVoid && (
368:             <Button
369:               size="sm"
370:               variant="danger"
371:               onClick={() => openVoidModal(row)}
372:               loading={voidingKode === row.kode}
373:               disabled={voidingKode === row.kode}
374:             >
375:               Batal
376:             </Button>
377:           )}
378:         </div>
379:       );
380:     } },
```
```jsx
937:       <VoidReasonModal
938:         isOpen={Boolean(voidModalTarget)}
939:         onClose={closeVoidModal}
940:         onConfirm={handleConfirmVoid}
941:         title={`Batalkan Penerimaan Penjualan (VOID): ${voidModalTarget?.kode || ''}`}
942:         consequences={[
943:           'Sistem akan membukukan Jurnal Pembalik (Reversal Entry) untuk kas/bank, piutang, dan potongan PPh (bila ada).',
944:           'Klaim mutasi bank terkait penerimaan ini akan dilepaskan otomatis.',
945:           'Sisa piutang pada faktur atau kwitansi proyek terkait akan dipulihkan.',
946:         ]}
947:         requireReason={true}
948:         reason={voidReason}
949:         onReasonChange={setVoidReason}
950:         placeholder="Contoh: Salah pilih rekening bank / nominal transfer keliru..."
951:         confirmLabel="Konfirmasi VOID Penerimaan"
952:         loading={Boolean(voidingKode)}
953:       />
954:     </div>
955: 
956:   );
957: }
```

---

## 6. `frontend-v2\src\pages\CustomerDownPaymentsPage.jsx`

### 6.1 Import & State (baris 18–20, 79–81)
```jsx
18: import { TX } from '../api/enums';
19: import VoidReasonModal from '../components/VoidReasonModal';
```
```jsx
79:   const [voidLoading, setVoidLoading] = useState(null);
80:   const [voidModalTarget, setVoidModalTarget] = useState(null);
81:   const [voidReason, setVoidReason] = useState('');
```

### 6.2 Handler, Tombol Tabel, Tombol Detail, & Render Modal (baris 360–402, 507–523, 812–817, 1123–1158)
```jsx
360:   // ── Fase 3a: Void ───────────────────────────────────────────────────────────
361:   const openVoidModal = (kode, isDraft = false) => {
362:     if (!kode) return;
363:     setVoidModalTarget({ kode, isDraft: Boolean(isDraft) });
364:     setVoidReason('');
365:   };
366: 
367:   const closeVoidModal = () => {
368:     if (voidLoading) return;
369:     setVoidModalTarget(null);
370:     setVoidReason('');
371:   };
372: 
373:   const handleConfirmVoid = async () => {
374:     if (!voidModalTarget?.kode) return;
375:     const { kode, isDraft } = voidModalTarget;
376:     const trimmedReason = voidReason.trim();
377:     if (!isDraft && !trimmedReason) {
378:       toast('Alasan pembatalan (VOID) wajib diisi.', 'warning');
379:       return;
380:     }
381:     setVoidLoading(kode);
382:     try {
383:       await voidDownPayment(kode, isDraft ? '' : trimmedReason);
384:       toast(isDraft ? 'Draf uang muka dihapus' : 'Uang muka di-void', 'success');
385:       setVoidModalTarget(null);
386:       setVoidReason('');
387:       if (detail?.kode === kode) setDetail(null);
388:       load();
389:     } catch (e) {
390:       toast(e?.message || 'Gagal void', 'error');
391:       if (e?.status === 409) {
392:         setVoidModalTarget(null);
393:         setVoidReason('');
394:         load();
395:         if (detail?.kode === kode) {
396:           openDetail(kode);
397:         }
398:       }
399:     } finally {
400:       setVoidLoading(null);
401:     }
402:   };
```
```jsx
507:                 <Button size="sm" variant="ghost" onClick={() => openVoidModal(row.kode, true)} loading={voidLoading === row.kode} className="text-[var(--color-red)]">
508:                   Hapus
509:                 </Button>
510:               </>
511:             ) : (
512:               <>
513:                 <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Detail</Button>
514:                 {(row.dp_status === 'OPEN' || row.dp_status === 'NEEDS_RESOLUTION') && (
515:                   <Button size="sm" variant="ghost" onClick={() => handleReceipt('preview', row.kode)} loading={receiptLoading === 'preview' + row.kode}>
516:                     Kwitansi
517:                   </Button>
518:                 )}
519:                 {row.dp_status !== 'RESOLVED' && row.status !== TX.VOID && (
520:                   <Button size="sm" variant="ghost" onClick={() => openVoidModal(row.kode, false)} loading={voidLoading === row.kode}
521:                     className="text-[var(--color-red)]">Void</Button>
522:                 )}
```
```jsx
812:               {detail.dp_status !== 'RESOLVED' && detail.status !== TX.VOID && (
813:                 <Button size="sm" variant="ghost" className="text-[var(--color-red)]" onClick={() => openVoidModal(detail.kode, false)} loading={voidLoading === detail.kode}>
814:                   Void
815:                 </Button>
816:               )}
```
```jsx
1123:       <VoidReasonModal
1124:         isOpen={Boolean(voidModalTarget)}
1125:         onClose={closeVoidModal}
1126:         onConfirm={handleConfirmVoid}
1127:         title={
1128:           voidModalTarget?.isDraft
1129:             ? `Hapus Draf Uang Muka: ${voidModalTarget?.kode || ''}`
1130:             : `Batalkan Uang Muka (VOID): ${voidModalTarget?.kode || ''}`
1131:         }
1132:         warningTitle={
1133:           voidModalTarget?.isDraft
1134:             ? 'Konfirmasi Penghapusan Draf:'
1135:             : 'Peringatan Konsekuensi Akuntansi (PSAK 72):'
1136:         }
1137:         consequences={
1138:           voidModalTarget?.isDraft
1139:             ? [
1140:                 'Draf uang muka ini belum diposting ke Buku Besar (Zero-GL).',
1141:                 'Draf akan dihapus permanen tanpa membentuk jurnal pembalik.',
1142:               ]
1143:             : [
1144:                 'Jurnal penerimaan uang muka dan klaim mutasi bank (bila ada) akan dibatalkan otomatis.',
1145:                 'Jika uang muka sudah memiliki alokasi aktif ke faktur/kwitansi, status berubah menjadi PERLU RESOLUSI (Refund / Forfeit).',
1146:                 'Status dokumen akan terkunci permanen sebagai VOID bila belum teralokasi.',
1147:               ]
1148:         }
1149:         requireReason={!Boolean(voidModalTarget?.isDraft)}
1150:         reason={voidReason}
1151:         onReasonChange={setVoidReason}
1152:         placeholder="Contoh: Pelanggan membatalkan pesanan sebelum faktur terbit..."
1153:         confirmLabel={voidModalTarget?.isDraft ? 'Hapus Draf' : 'Konfirmasi VOID Uang Muka'}
1154:         loading={Boolean(voidLoading)}
1155:       />
1156:     </div>
1157:   );
1158: }
```
