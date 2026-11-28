# Lampiran 02: Bukti Verbatim Frontend & Peta Pemanggil — Observasi Sub-Wave UI-2B

Semua kutipan di bawah ini diambil langsung (read-only) dari kode produksi aktif dan output mentah `Select-String`. Tidak ada baris yang dipotong atau diringkas di dalam satu blok kode; rentang baris yang tidak berurutan dipisahkan menjadi blok kode tersendiri.

---

## 1. Output Mentah `Select-String` Pemanggil Frontend (`frontend-v2\src`)

Perintah yang dijalankan:
```powershell
Select-String -Path (Get-ChildItem -Path "frontend-v2\src" -Recurse -File).FullName -Pattern "updatePurchaseInvoiceNotaFisik|nota_fisik_status|nota_fisik_catatan|nominal_diskon|SlipKlipPreviewModal" | ForEach-Object { "$($_.Path):$($_.LineNumber):$($_.Line)" }
```

Output mentah utuh (53 baris):
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:24:export const updatePurchaseInvoiceNotaFisik = (kode, body) =>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:89:  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\CommercialInvoicePreviewModal.jsx:263:                      const lineDiskon = Number(l.nominal_diskon) || 0;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:49:  const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:161:                    <span className={`font-semibold ${inv.nota_fisik_status === 'ADA' ? 'text-green-700' : 'text-gray-500'}`}>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:162:                      {inv.nota_fisik_status === 'ADA' ? '✔ ADA' : 'BELUM'}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:184:                      const lineDiskon = Number(l.nominal_diskon) || 0;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:5:import { getPurchaseSlipKlipData, updatePurchaseInvoiceNotaFisik } from '../api/purchase';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:8:export default function SlipKlipPreviewModal({
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:78:      await updatePurchaseInvoiceNotaFisik(kode, {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:88:          it.kode === kode ? { ...it, nota_fisik_status: nextStatus } : it
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:90:        const newAdaCount = newItems.filter((it) => !it.is_void && it.nota_fisik_status === 'ADA').length;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:284:                          const isAda = row.nota_fisik_status === 'ADA';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SlipKlipPreviewModal.jsx:336:                                        onChange={() => handleTogglePhysicalStatus(row.kode, row.nota_fisik_status)}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:155:          nominal_diskon: 0,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:210:        nominal_diskon: 0,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:299:    return acc + (Number(l.nominal_diskon) || 0);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:307:          (Number(l.qty) || 0) * (Number(l.harga_satuan) || 0) - (Number(l.nominal_diskon) || 0)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:440:          nominal_diskon: Number(l.nominal_diskon) || 0,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:852:                      (Number(line.qty) || 0) * (Number(line.harga_satuan) || 0) - (Number(line.nominal_diskon) || 0)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:1284:                        {Number(l.nominal_diskon || 0) > 0 ? `-${formatRp(l.nominal_diskon)}` : '-'}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DirectSalesPage.jsx:1287:                        {formatRp(Number(l.nominal || 0) - Number(l.nominal_diskon || 0))}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:11:  updatePurchaseInvoiceNotaFisik,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:25:import SlipKlipPreviewModal from '../components/SlipKlipPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:160:    if (filterNotaFisik) params.nota_fisik_status = filterNotaFisik;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:186:    if (filterNotaFisik) params.nota_fisik_status = filterNotaFisik;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:194:      await updatePurchaseInvoiceNotaFisik(kode, {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:199:      setRows((prev) => prev.map((r) => r.kode === kode ? { ...r, nota_fisik_status: newStatus, nota_fisik_catatan: checked ? (currentCatatan || 'Diverifikasi langsung di layar') : '' } : r));
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:201:        setDetailData((prev) => ({ ...prev, nota_fisik_status: newStatus }));
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:221:    setRows((prev) => prev.map((r) => r.kode === kode ? { ...r, nota_fisik_status: newStatus } : r));
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:223:      setDetailData((prev) => ({ ...prev, nota_fisik_status: newStatus }));
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:670:      key: 'nota_fisik_status', label: 'Nota Fisik', width: '130px',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:687:              onChange={(e) => handleToggleRowNotaFisik(row.kode, e.target.checked, row.nota_fisik_catatan)}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:866:                    checked={detailData.nota_fisik_status === 'ADA'}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:868:                    onChange={(e) => handleToggleRowNotaFisik(detailData.kode, e.target.checked, detailData.nota_fisik_catatan)}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:870:                  <span className={`text-xs font-semibold ${detailData.nota_fisik_status === 'ADA' ? 'text-[var(--color-green-dark)]' : 'text-[var(--color-muted)]'}`}>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:871:                    {detailData.nota_fisik_status === 'ADA'
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:897:                    const lDiskon = Number(l.nominal_diskon) || 0;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1010:      <SlipKlipPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:59:  nominal_diskon: 0,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:226:          updated.nominal_diskon = nomDisc;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:255:  const totalDiskon = form.lines.reduce((s, l) => s + (parseFloat(l.nominal_diskon || 0)), 0);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:267:      const lineDiskon = parseFloat(l.nominal_diskon || 0);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:360:            nominal_diskon: parseFloat(l.nominal_diskon || 0),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:605:                    const lineDiskon = Number(l.nominal_diskon || 0);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1020:                    const netLine = Math.max(0, gross - parseFloat(line.nominal_diskon || 0));
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1062:                                      nominal_diskon: nomDisc,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1133:                                  lines: prev.lines.map((l, i) => i === idx ? { ...l, diskon_nilai: val, nominal_diskon: nomDisc } : l)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1153:                                  newDisplayVal = curGross > 0 ? ((parseFloat(line.nominal_diskon || 0) / curGross) * 100).toFixed(1).replace(/\.0$/, '') : '';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1156:                                  newDisplayVal = line.nominal_diskon > 0 ? String(line.nominal_diskon) : '';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1161:                                  lines: prev.lines.map((l, i) => i === idx ? { ...l, diskon_tipe: newType, diskon_nilai: newDisplayVal, nominal_diskon: newNomDisc } : l)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1168:                          {line.nominal_diskon > 0 && line.diskon_tipe === 'persen' && (
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesInvoicesPage.jsx:1170:                              -{formatRp(line.nominal_diskon)}
```

---

## 2. `frontend-v2/src/pages/PurchaseInvoicesPage.jsx` (Status: FROZEN, `IsReadOnly=False`)

### 2.1 `NOTA_FISIK_COLORS` & `emptyLine` (baris 72–80)

```jsx
72: const NOTA_FISIK_COLORS = {
73:   BELUM: 'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]',
74:   ADA: 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]',
75:   HILANG: 'bg-[var(--color-red-light)] text-[var(--color-red-dark)]',
76: };
77: 
78: // BUG-002 fix: field 'deskripsi' dipertahankan sebagai internal state UI untuk UX,
79: // tetapi di-map ke 'keterangan' saat dikirim ke backend (sesuai InvoiceLineBody.keterangan).
80: const emptyLine = () => ({ deskripsi: '', jumlah: '1', satuan: '', harga_satuan: '', inv_item_kode: '', item_jenis: '', coa_kode: '', rab_komponen_kode: '', rab_ref_meta: '' });
```

### 2.2 State Form & Filter Nota Fisik (baris 112–134)

```jsx
112:   const [form, setForm] = useState({
113:     vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
114:     keterangan: '', ppn_rate_kode: '', pb1_rate_kode: '', wht_rate_kode: '',
115:     no_faktur_pajak: '', no_surat_jalan: '', no_ref_eksternal: '', po_kode: '',
116:     cost_center: '', location_kode: '', default_coa_kode: '', kurs: '1.00', lines: [emptyLine()],
117:     is_instant_cash: false, ref_bank_index: '', payment_method_kode: 'TRANSFER', tanggal_bayar: today(),
118:   });
119: 
120:   const [voidLoading, setVoidLoading] = useState(null);
121:   const [filterStatus, setFilterStatus] = useState('');
122:   const [filterNotaFisik, setFilterNotaFisik] = useState('');
123:   const [startDate, setStartDate] = useState(monthStart);
124:   const [endDate, setEndDate] = useState(today);
125:   const [exporting, setExporting] = useState('');
126: 
127:   const [updatingNotaKode, setUpdatingNotaKode] = useState(null);
128:   const [slipPreviewOpen, setSlipPreviewOpen] = useState(false);
129:   const [slipInitialKodes, setSlipInitialKodes] = useState('');
130:   const [slipStartKode, setSlipStartKode] = useState('');
131:   const [slipEndKode, setSlipEndKode] = useState('');
132:   const [voucherPreviewOpen, setVoucherPreviewOpen] = useState(false);
133:   const [selectedVoucherData, setSelectedVoucherData] = useState(null);
```

### 2.3 `load`, `openDetail`, `registerParams`, `handleToggleRowNotaFisik`, & `handleSlipNotaStatusChanged` (baris 156–225)

```jsx
156:   const load = useCallback(() => {
157:     setLoading(true);
158:     const params = { start_date: startDate, end_date: endDate };
159:     if (filterStatus) params.status = filterStatus;
160:     if (filterNotaFisik) params.nota_fisik_status = filterNotaFisik;
161:     getPurchaseRegister(params)
162:       .then((report) => {
163:         setRows(report.rows || []);
164:         setSummary(report);
165:       })
166:       .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
167:       .finally(() => setLoading(false));
168:   }, [endDate, filterNotaFisik, filterStatus, startDate, toast]);
169: 
170:   useEffect(() => {
171:     const timer = window.setTimeout(load, 0);
172:     return () => window.clearTimeout(timer);
173:   }, [load]);
174: 
175:   const openDetail = (id) => {
176:     setDetailOpen(true); setDetailLoading(true);
177:     getPurchaseInvoice(id)
178:       .then(setDetailData)
179:       .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
180:       .finally(() => setDetailLoading(false));
181:   };
182: 
183:   const registerParams = () => {
184:     const params = { start_date: startDate, end_date: endDate };
185:     if (filterStatus) params.status = filterStatus;
186:     if (filterNotaFisik) params.nota_fisik_status = filterNotaFisik;
187:     return params;
188:   };
189: 
190:   const handleToggleRowNotaFisik = async (kode, checked, currentCatatan = '') => {
191:     const newStatus = checked ? 'ADA' : 'BELUM';
192:     setUpdatingNotaKode(kode);
193:     try {
194:       await updatePurchaseInvoiceNotaFisik(kode, {
195:         status: newStatus,
196:         catatan: checked ? (currentCatatan || 'Diverifikasi langsung di layar') : '',
197:       });
198:       toast(`Nota fisik ${kode} ${checked ? 'diterima (ADA)' : 'ditandai BELUM'}`, 'success');
199:       setRows((prev) => prev.map((r) => r.kode === kode ? { ...r, nota_fisik_status: newStatus, nota_fisik_catatan: checked ? (currentCatatan || 'Diverifikasi langsung di layar') : '' } : r));
200:       if (detailData && detailData.kode === kode) {
201:         setDetailData((prev) => ({ ...prev, nota_fisik_status: newStatus }));
202:       }
203:     } catch (e) {
204:       toast(e?.message || 'Gagal mengubah status nota fisik', 'error');
205:     } finally {
206:       setUpdatingNotaKode(null);
207:     }
208:   };
209: 
210:   const openBatchSlipPreview = () => {
211:     setSlipInitialKodes('');
212:     setSlipPreviewOpen(true);
213:   };
214: 
215:   const openSingleSlipPreview = (kode) => {
216:     setSlipInitialKodes(kode);
217:     setSlipPreviewOpen(true);
218:   };
219: 
220:   const handleSlipNotaStatusChanged = (kode, newStatus) => {
221:     setRows((prev) => prev.map((r) => r.kode === kode ? { ...r, nota_fisik_status: newStatus } : r));
222:     if (detailData && detailData.kode === kode) {
223:       setDetailData((prev) => ({ ...prev, nota_fisik_status: newStatus }));
224:     }
225:   };
```

### 2.4 `handlePoSelect` (baris 315–371)

```jsx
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

### 2.5 Kalkulasi Subtotal/Pajak/Instant Cash & `handleSave` (baris 470–623)

```jsx
470:   const subtotal = form.lines.reduce((s, l) => s + (parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0)), 0);
471:   const selectedPpn = taxRates.find((t) => t.kode === form.ppn_rate_kode) || null;
472:   const ppnNominal = selectedPpn
473:     ? form.lines.reduce((acc, l) => {
474:       const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
475:       return acc + calcTaxBpSen(lineNet, selectedPpn.tarif_bp || 0);
476:     }, 0) / 100
477:     : 0;
478:   const selectedPb1 = taxRates.find((t) => t.kode === form.pb1_rate_kode) || null;
479:   const pb1Nominal = selectedPb1
480:     ? form.lines.reduce((acc, l) => {
481:       const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
482:       return acc + calcTaxBpSen(lineNet, selectedPb1.tarif_bp || 0);
483:     }, 0) / 100
484:     : 0;
485:   const selectedWht = taxRates.find((t) => t.kode === form.wht_rate_kode) || null;
486:   const whtNominal = selectedWht
487:     ? form.lines.reduce((acc, l) => {
488:       const lineNet = parseFloat(l.jumlah || 0) * parseFloat(l.harga_satuan || 0);
489:       return acc + calcTaxBpSen(lineNet, selectedWht.tarif_bp || 0);
490:     }, 0) / 100
491:     : 0;
492:   const totalTagihan = subtotal + ppnNominal + pb1Nominal - whtNominal;
493: 
494:   // [SOLUSI-3] Objek mutasi bank yang sedang dipilih (untuk auto-populate & guard nominal)
495:   const selectedBs = bankStatements.find((bs) => bs.index_id === form.ref_bank_index) || null;
496:   const selectedBsNominal = selectedBs ? parseFloat(selectedBs.nominal || 0) : 0;
497:   const instantCashDiff = (form.is_instant_cash && selectedBs) ? (totalTagihan - selectedBsNominal) : 0;
498:   const isInstantCashValid = !form.is_instant_cash || (Boolean(form.ref_bank_index) && selectedBs && Math.abs(instantCashDiff) <= 0.005);
499: 
500:   const handleSave = async () => {
501:     const newErrors = [];
502:     if (!form.vendor_kode) newErrors.push('Informasi Dokumen: Vendor wajib dipilih');
503:     if (!form.tanggal) newErrors.push('Informasi Dokumen: Tanggal faktur wajib diisi');
504:     if (form.jatuh_tempo && form.tanggal && form.jatuh_tempo < form.tanggal) {
505:       newErrors.push('Informasi Dokumen: Tanggal jatuh tempo tidak boleh mendahului tanggal faktur');
506:     }
507:     if (form.ppn_rate_kode && selectedVendor && !selectedVendor.is_pkp) {
508:       newErrors.push('Pajak: Vendor berstatus Non-PKP tidak dapat dikenakan PPN');
509:     }
510:     if (form.is_instant_cash && !form.ref_bank_index) {
511:       newErrors.push('Informasi Pembayaran: Mutasi bank STAGING (arah DB) wajib dipilih untuk pembelian tunai langsung');
512:     }
513:     // [SOLUSI-3] Guard penyeimbang nominal: cegah selisih moneter siluman sebelum panggil API
514:     if (form.is_instant_cash && selectedBs) {
515:       const bsNominal = parseFloat(selectedBs.nominal || 0); // nominal dari API /api/bank/statements sudah dalam Rupiah (via from_sen)
516:       const cashTarget = totalTagihan;
517:       if (Math.abs(cashTarget - bsNominal) > 0.005) {
518:         /* [CONSOLIDATED TO src/utils/format] KODE LAMA DIPERTAHANKAN: const fmtRp = (v) => v.toLocaleString('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 }); */
519:         const fmtRp = formatRp;
520:         newErrors.push(
521:           `Nominal: Total belanja setelah pajak (${fmtRp(cashTarget)}) harus persis sama dengan nominal mutasi bank yang diklaim (${fmtRp(bsNominal)})`
522:         );
523:       }
524:     }
525: 
526:     // BUG-002 fix: Validasi per-baris yang komprehensif
527:     for (let i = 0; i < form.lines.length; i++) {
528:       const l = form.lines[i];
529:       const missing = [];
530:       // Wajib pilih Master Item — pengisian bebas/ad-hoc dikunci total agar COA terkelola otomatis via kategori
531:       if (!l.inv_item_kode) missing.push('Master Item (Wajib pilih barang/jasa)');
532:       if (invEnabled && l.inv_item_kode && l.item_jenis !== 'JASA' && !form.location_kode && !form.cost_center) {
533:         if (!newErrors.includes('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik')) {
534:           newErrors.push('Tujuan Pengadaan (Pilih Proyek atau Gudang Penerima) wajib ditentukan untuk item fisik');
535:         }
536:       }
537:       if (!l.jumlah || parseFloat(l.jumlah) <= 0) missing.push('Qty (harus > 0)');
538:       if (!l.harga_satuan || parseFloat(l.harga_satuan) <= 0) missing.push('Harga Satuan (harus > 0)');
539: 
540:       if (missing.length > 0) {
541:         newErrors.push(`Rincian Item (Baris ke-${i + 1}): Kurang ${missing.join(', ')}`);
542:         break; // Hentikan pengecekan baris selanjutnya jika baris ini sudah salah, agar layar tidak penuh error.
543:       }
544:     }
545: 
546:     if (newErrors.length > 0) {
547:       setErrors(newErrors);
548:       toast('Terdapat data yang belum lengkap, mohon periksa form.', 'error');
549:       return;
550:     }
551: 
552:     setErrors([]);
553:     setSaving(true);
554:     try {
555:       const activeTaxes = [form.ppn_rate_kode, form.pb1_rate_kode, form.wht_rate_kode].filter(Boolean);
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
574: 
575:       if (form.is_instant_cash) {
576:         await createInstantCashPurchase({
577:           vendor_kode: form.vendor_kode,
578:           no_invoice: form.no_invoice || '',
579:           tanggal: form.tanggal,
580:           tanggal_jatuh: form.jatuh_tempo || form.tanggal,
581:           keterangan: form.keterangan || '',
582:           no_surat_jalan: form.no_surat_jalan || '',
583:           no_ref_eksternal: form.no_ref_eksternal || '',
584:           no_faktur_pajak: form.no_faktur_pajak || '',
585:           po_kode: form.po_kode || null,
586:           cost_center: form.cost_center || null,
587:           mata_uang_kode: 'IDR',
588:           kurs: String(form.kurs || '1.00'),
589:           location_kode: invEnabled ? (form.location_kode || null) : null,
590:           payment_method_kode: form.ref_bank_index ? 'TRANSFER' : (form.payment_method_kode || 'TRANSFER'),
591:           tanggal_bayar: form.tanggal_bayar || form.tanggal,
592:           ref_bank_index: form.ref_bank_index,
593:           lines: linesPayload,
594:         });
595:         toast('Pembelian tunai langsung berhasil dicatat dan mutasi bank diklaim', 'success');
596:       } else {
597:         await createPurchaseInvoice({
598:           vendor_kode: form.vendor_kode,
599:           no_invoice: form.no_invoice || '',
600:           tanggal: form.tanggal,
601:           tanggal_jatuh: form.jatuh_tempo || '',
602:           keterangan: form.keterangan || '',
603:           no_surat_jalan: form.no_surat_jalan || '',
604:           no_ref_eksternal: form.no_ref_eksternal || '',
605:           no_faktur_pajak: form.no_faktur_pajak || '',
606:           po_kode: form.po_kode || null,
607:           cost_center: form.cost_center || null,
608:           default_coa_kode: form.default_coa_kode || '',
609:           mata_uang_kode: 'IDR',
610:           kurs: String(form.kurs || '1.00'),
611:           location_kode: invEnabled ? (form.location_kode || null) : null,
612:           lines: linesPayload,
613:         });
614:         toast('Invoice pembelian berhasil dibuat', 'success');
615:       }
616:       setCreateOpen(false);
617:       load();
618:     } catch (e) {
619:       toast(e?.message || 'Gagal menyimpan invoice', 'error');
620:     } finally {
621:       setSaving(false);
622:     }
623:   };
```

### 2.6 Kolom Daftar `nota_fisik_status` & Filter Daftar (baris 670–693 dan 804–815)

```jsx
670:       key: 'nota_fisik_status', label: 'Nota Fisik', width: '130px',
671:       render: (v, row) => {
672:         const isAda = (v === 'ADA');
673:         const isVoid = row.status === TX.VOID;
674:         return (
675:           <label
676:             className={`inline-flex items-center gap-1.5 cursor-pointer select-none py-1 px-2.5 rounded border text-xs transition-all ${isAda
677:                 ? 'bg-[var(--color-green-light)] border-[var(--color-green)] text-[var(--color-green-dark)] font-semibold shadow-xs'
678:                 : 'bg-[var(--color-card)] border-[var(--color-border)] text-[var(--color-muted)] hover:border-[var(--color-primary)] hover:text-[var(--color-text)]'
679:               } ${isVoid ? 'opacity-40 cursor-not-allowed pointer-events-none' : ''}`}
680:             title={isAda ? 'Nota fisik sudah ada (klik untuk membatalkan)' : 'Centang jika nota fisik asli sudah diterima'}
681:           >
682:             <input
683:               type="checkbox"
684:               className="h-4 w-4 rounded border-[var(--color-border)] text-[var(--color-primary)] focus:ring-[var(--color-primary)] cursor-pointer"
685:               checked={isAda}
686:               disabled={isVoid || updatingNotaKode === row.kode}
687:               onChange={(e) => handleToggleRowNotaFisik(row.kode, e.target.checked, row.nota_fisik_catatan)}
688:             />
689:             <span>{isAda ? 'Ada' : 'Belum'}</span>
690:           </label>
691:         );
692:       },
693:     },
```

```jsx
804:           <select className={`${inputClass} max-w-[160px]`} value={filterNotaFisik} onChange={(e) => setFilterNotaFisik(e.target.value)}>
805:             <option value="">Semua Nota Fisik</option>
806:             <option value="BELUM">Nota Belum Ada</option>
807:             <option value="ADA">Nota Sudah Lengkap</option>
808:             <option value="HILANG">Nota Hilang</option>
809:           </select>
810:           <Button variant="secondary" size="sm" onClick={load}>Filter</Button>
811:           <Button variant="secondary" size="sm" onClick={openBatchSlipPreview}>📎 Cetak Slip Klip (A5)</Button>
812:           <Button variant="secondary" size="sm" onClick={() => handleRegisterExport('pdf')} loading={exporting === 'pdf'}>Unduh PDF</Button>
813:           <Button variant="secondary" size="sm" onClick={() => handleRegisterExport('excel')} loading={exporting === 'excel'}>Unduh Excel</Button>
814:         </div>
815:         <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada faktur pembelian." />
```

### 2.7 Modal Detail Faktur: Nota Fisik & Tampilan Diskon/Total (baris 850–950)

```jsx
850:         ) : detailData ? (
851:           <div className="space-y-4">
852:             <div className="grid grid-cols-2 gap-3 text-sm">
853:               <div><span className="text-[var(--color-muted)]">Vendor</span><div className="font-medium">{detailData.vendor_nama || detailData.vendor_kode}</div></div>
854:               <div><span className="text-[var(--color-muted)]">No. Faktur</span><div className="font-mono-num font-medium">{detailData.kode}</div></div>
855:               <div><span className="text-[var(--color-muted)]">Tanggal</span><div>{formatDate(detailData.tanggal)}</div></div>
856:               <div><span className="text-[var(--color-muted)]">Jatuh Tempo</span><div>{formatDate(detailData.tanggal_jatuh)}</div></div>
857:               <div><span className="text-[var(--color-muted)]">Status</span>
858:                 <div><span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[detailData.status] || ''}`}>{detailData.status}</span></div>
859:               </div>
860:               <div>
861:                 <span className="text-[var(--color-muted)]">Verifikasi Nota Fisik</span>
862:                 <label className="flex items-center gap-2 mt-1 cursor-pointer select-none p-1.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] hover:border-[var(--color-primary)] transition-colors">
863:                   <input
864:                     type="checkbox"
865:                     className="h-4 w-4 rounded text-[var(--color-primary)] focus:ring-[var(--color-primary)] cursor-pointer"
866:                     checked={detailData.nota_fisik_status === 'ADA'}
867:                     disabled={detailData.status === TX.VOID || updatingNotaKode === detailData.kode}
868:                     onChange={(e) => handleToggleRowNotaFisik(detailData.kode, e.target.checked, detailData.nota_fisik_catatan)}
869:                   />
870:                   <span className={`text-xs font-semibold ${detailData.nota_fisik_status === 'ADA' ? 'text-[var(--color-green-dark)]' : 'text-[var(--color-muted)]'}`}>
871:                     {detailData.nota_fisik_status === 'ADA'
872:                       ? '✔ Nota Fisik Ada (Lengkap)'
873:                       : 'Belum Ada (Centang jika fisik diterima)'}
874:                   </span>
875:                 </label>
876:               </div>
877:               <div><span className="text-[var(--color-muted)]">Sisa Hutang</span><div className="font-mono-num font-bold text-[var(--color-red)]">{formatRp(detailData.sisa_hutang)}</div></div>
878:               {detailData.po_kode && (
879:                 <div><span className="text-[var(--color-muted)]">Referensi PO</span><div className="font-mono-num font-medium">{detailData.po_kode}</div></div>
880:               )}
881:             </div>
882: 
883:             <div className="overflow-x-auto">
884:               <table className="w-full text-sm">
885:                 <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase">
886:                   <tr>
887:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-left">Item / Keterangan</th>
888:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Qty</th>
889:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Harga Sat.</th>
890:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Subtotal</th>
891:                   </tr>
892:                 </thead>
893:                 <tbody>
894:                   {(detailData.lines || []).map((l, i) => {
895:                     const lQty = parseFloat(l.qty) || 1;
896:                     const lNominal = Number(l.nominal) || 0;
897:                     const lDiskon = Number(l.nominal_diskon) || 0;
898:                     const lHargaSatuan = lNominal / lQty;
899:                     return (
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
915:                         <td className="px-3 py-2 text-right font-mono-num">{l.qty || '-'} {l.satuan}</td>
916:                         <td className="px-3 py-2 text-right font-mono-num">{formatRp(lHargaSatuan)}</td>
917:                         <td className="px-3 py-2 text-right font-mono-num font-medium">{formatRp(lNominal)}</td>
918:                       </tr>
919:                     );
920:                   })}
921:                 </tbody>
922:                 <tfoot className="font-semibold">
923:                   {Number(detailData.total_diskon || 0) > 0 && (
924:                     <>
925:                       <tr>
926:                         <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-muted)] font-normal">Total Harga Kotor</td>
927:                         <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-muted)] font-normal">
928:                           {formatRp(detailData.total_bruto ?? (Number(detailData.dpp_net ?? detailData.total_before_tax ?? 0) + Number(detailData.total_diskon || 0)))}
929:                         </td>
930:                       </tr>
931:                       <tr>
932:                         <td colSpan={3} className="px-3 py-1.5 text-right text-[var(--color-red)] font-normal">Potongan Diskon</td>
933:                         <td className="px-3 py-1.5 text-right font-mono-num text-[var(--color-red)] font-normal">- {formatRp(detailData.total_diskon)}</td>
934:                       </tr>
935:                     </>
936:                   )}
937:                   <tr><td colSpan={3} className="px-3 py-2 text-right">Subtotal Bersih (DPP)</td><td className="px-3 py-2 text-right font-mono-num">{formatRp(detailData.dpp_net ?? detailData.total_before_tax)}</td></tr>
938:                   {Number(detailData.ppn || 0) > 0 && (
939:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PPN</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.ppn)}</td></tr>
940:                   )}
941:                   {Number(detailData.pb1 || 0) > 0 && (
942:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-green-dark)]">+ PB1</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-green-dark)]">+{formatRp(detailData.pb1)}</td></tr>
943:                   )}
944:                   {Number(detailData.pph || 0) > 0 && (
945:                     <tr><td colSpan={3} className="px-3 py-2 text-right text-[var(--color-red)]">- Potongan PPh</td><td className="px-3 py-2 text-right font-mono-num text-[var(--color-red)]">-{formatRp(detailData.pph)}</td></tr>
946:                   )}
947:                   <tr><td colSpan={3} className="px-3 py-2 text-right">Total Tagihan</td><td className="px-3 py-2 text-right font-mono-num font-bold">{formatRp(detailData.total)}</td></tr>
948:                 </tfoot>
949:               </table>
950:             </div>
```

### 2.8 Pemanggilan `SlipKlipPreviewModal`, `PurchaseVoucherPreviewModal`, Footer Create Modal, Pemilih Pajak, & Tabel Baris Item (baris 1010–1128, 1456–1559, 1703–1855)

```jsx
1010:       <SlipKlipPreviewModal
1011:         isOpen={slipPreviewOpen}
1012:         onClose={() => setSlipPreviewOpen(false)}
1013:         initialStartKode={slipStartKode}
1014:         initialEndKode={slipEndKode}
1015:         initialKodes={slipInitialKodes}
1016:         initialStartDate={startDate}
1017:         initialEndDate={endDate}
1018:         onNotaStatusChanged={handleSlipNotaStatusChanged}
1019:       />
1020: 
1021:       {/* Modal Pratinjau AP Voucher Pembelian (A5 Landscape WYSIWYG) */}
1022:       <PurchaseVoucherPreviewModal
1023:         isOpen={voucherPreviewOpen}
1024:         onClose={() => setVoucherPreviewOpen(false)}
1025:         invoiceData={selectedVoucherData}
1026:       />
```

```jsx
1040:         footer={
1041:           <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 w-full">
1042:             {/* Ringkasan Finansial Tagihan */}
1043:             <div className="flex flex-wrap items-center gap-3 sm:gap-4 bg-[var(--color-card)] px-4 py-2 rounded-xl border border-[var(--color-border)] shadow-xs text-xs">
1044:               <div className="flex items-baseline gap-1.5">
1045:                 <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">Subtotal (DPP):</span>
1046:                 <span className="font-mono-num font-semibold text-[var(--color-fg)] text-sm">{formatRp(subtotal)}</span>
1047:               </div>
1048:               {ppnNominal > 0 && (
1049:                 <>
1050:                   <span className="text-[var(--color-border)] opacity-60">|</span>
1051:                   <div className="flex items-baseline gap-1.5">
1052:                     <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-green-dark)]">+ PPN Masukan:</span>
1053:                     <span className="font-mono-num font-semibold text-[var(--color-green-dark)] text-sm">{formatRp(ppnNominal)}</span>
1054:                   </div>
1055:                 </>
1056:               )}
1057:               {pb1Nominal > 0 && (
1058:                 <>
1059:                   <span className="text-[var(--color-border)] opacity-60">|</span>
1060:                   <div className="flex items-baseline gap-1.5">
1061:                     <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-green-dark)]">+ PB1:</span>
1062:                     <span className="font-mono-num font-semibold text-[var(--color-green-dark)] text-sm">{formatRp(pb1Nominal)}</span>
1063:                   </div>
1064:                 </>
1065:               )}
1066:               {whtNominal > 0 && (
1067:                 <>
1068:                   <span className="text-[var(--color-border)] opacity-60">|</span>
1069:                   <div className="flex items-baseline gap-1.5">
1070:                     <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-red)]">- Potongan PPh:</span>
1071:                     <span className="font-mono-num font-semibold text-[var(--color-red)] text-sm">-{formatRp(whtNominal)}</span>
1072:                   </div>
1073:                 </>
1074:               )}
1075:               <span className="text-[var(--color-border)] opacity-60">|</span>
1076:               <div className="flex items-baseline gap-1.5">
1077:                 <span className="text-[11px] uppercase tracking-wider font-bold text-[var(--color-text)]">
1078:                   {form.is_instant_cash ? 'Total Belanja (Tunai):' : 'Total Tagihan (Hutang AP):'}
1079:                 </span>
1080:                 <span className="font-mono-num font-bold text-base md:text-lg text-[var(--color-blue-dark)] dark:text-[var(--color-blue-light)]">{formatRp(totalTagihan)}</span>
1081:               </div>
1082:               {form.is_instant_cash && (
1083:                 <>
1084:                   <span className="text-[var(--color-border)] opacity-60">|</span>
1085:                   <div className="flex items-center gap-1.5">
1086:                     {!form.ref_bank_index ? (
1087:                       <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-amber-light)] text-[var(--color-amber-dark)] border border-[var(--color-amber)]">
1088:                         Pilih Mutasi Bank
1089:                       </span>
1090:                     ) : Math.abs(instantCashDiff) <= 0.005 ? (
1091:                       <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-green-light)] text-[var(--color-green-dark)] border border-[var(--color-green)]">
1092:                         ✓ Klop dengan Mutasi ({formatRp(selectedBsNominal)})
1093:                       </span>
1094:                     ) : instantCashDiff < -0.005 ? (
1095:                       <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)] font-mono-num">
1096:                         Kurang {formatRp(Math.abs(instantCashDiff))} (Target: {formatRp(selectedBsNominal)})
1097:                       </span>
1098:                     ) : (
1099:                       <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[var(--color-red-light)] text-[var(--color-red)] border border-[var(--color-red)] font-mono-num">
1100:                         Lebih {formatRp(instantCashDiff)} (Target: {formatRp(selectedBsNominal)})
1101:                       </span>
1102:                     )}
1103:                   </div>
1104:                 </>
1105:               )}
1106:             </div>
1107:             {/* Tombol Aksi */}
1108:             <div className="flex items-center justify-end gap-2 shrink-0">
1109:               <Button variant="secondary" onClick={() => setCreateOpen(false)} disabled={saving}>Batal</Button>
1110:               <Button
1111:                 id="btn-save-purchase-invoice"
1112:                 onClick={handleSave}
1113:                 loading={saving}
1114:                 disabled={saving || !form.vendor_kode || !isInstantCashValid || totalTagihan <= 0}
1115:                 title={
1116:                   form.is_instant_cash && !isInstantCashValid
1117:                     ? !form.ref_bank_index
1118:                       ? 'Pilih mutasi bank STAGING terlebih dahulu'
1119:                       : `Total belanja (${formatRp(totalTagihan)}) harus tepat sama dengan nominal mutasi bank (${formatRp(selectedBsNominal)})`
1120:                     : ''
1121:                 }
1122:                 className="px-5 font-semibold"
1123:               >
1124:                 Simpan &amp; Posting
1125:               </Button>
1126:             </div>
1127:           </div>
1128:         }
```

```jsx
1456:                 {/* BARIS 4: PERPAJAKAN (Flat & Natural - Bagian yang Default Tertutup Tetap Tenang Sesuai State) */}
1457:                 <div className="grid grid-cols-12 gap-3">
1458:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1459:                     <div className="flex items-center justify-between mb-0.5">
1460:                       <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
1461:                         PPN Masukan
1462:                       </label>
1463:                       {selectedVendor && !selectedVendor.is_pkp && (
1464:                         <span className="text-[10px] text-[var(--color-muted)]">Non-PKP</span>
1465:                       )}
1466:                     </div>
1467:                     <select
1468:                       className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] ${selectedVendor && !selectedVendor.is_pkp ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
1469:                       value={form.ppn_rate_kode}
1470:                       disabled={Boolean(selectedVendor && !selectedVendor.is_pkp)}
1471:                       onChange={(e) => {
1472:                         const newPpn = e.target.value;
1473:                         setForm((p) => ({
1474:                           ...p,
1475:                           ppn_rate_kode: newPpn,
1476:                           no_faktur_pajak: !newPpn ? '' : p.no_faktur_pajak,
1477:                         }));
1478:                       }}
1479:                     >
1480:                       <option value="">-- Tanpa PPN --</option>
1481:                       {taxRates
1482:                         .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
1483:                         .map((t) => (
1484:                           <option key={t.kode} value={t.kode}>
1485:                             {t.nama} ({t.tarif_bp / 100}%)
1486:                           </option>
1487:                         ))}
1488:                     </select>
1489:                   </div>
1490: 
1491:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1492:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1493:                       No. Faktur Pajak
1494:                     </label>
1495:                     <input
1496:                       type="text"
1497:                       disabled={!Boolean(selectedVendor?.is_pkp && form.ppn_rate_kode)}
1498:                       className={`w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] font-mono ${!Boolean(selectedVendor?.is_pkp && form.ppn_rate_kode) ? 'opacity-60 cursor-not-allowed bg-[var(--color-bg-secondary)]' : ''}`}
1499:                       value={form.no_faktur_pajak}
1500:                       onChange={(e) => setForm((p) => ({ ...p, no_faktur_pajak: e.target.value }))}
1501:                       placeholder={
1502:                         !selectedVendor
1503:                           ? 'Pilih Vendor PKP'
1504:                           : !selectedVendor.is_pkp
1505:                             ? 'Vendor Non-PKP'
1506:                             : !form.ppn_rate_kode
1507:                               ? 'Pilih PPN dahulu'
1508:                               : '010.000-26.00000001'
1509:                       }
1510:                     />
1511:                   </div>
1512: 
1513:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1514:                     <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-0.5">
1515:                       Pajak Daerah (PB1)
1516:                     </label>
1517:                     <select
1518:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1519:                       value={form.pb1_rate_kode}
1520:                       onChange={(e) => setForm((p) => ({ ...p, pb1_rate_kode: e.target.value }))}
1521:                     >
1522:                       <option value="">-- Tanpa PB1 --</option>
1523:                       {taxRates
1524:                         .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
1525:                         .map((t) => (
1526:                           <option key={t.kode} value={t.kode}>
1527:                             {t.nama} ({t.tarif_bp / 100}%)
1528:                           </option>
1529:                         ))}
1530:                     </select>
1531:                   </div>
1532: 
1533:                   <div className="col-span-12 sm:col-span-6 lg:col-span-3">
1534:                     <div className="flex items-center justify-between mb-0.5">
1535:                       <label className="block text-[10px] uppercase tracking-wider font-semibold text-[var(--color-muted)]">
1536:                         Pemotongan PPh
1537:                       </label>
1538:                       {selectedVendor?.default_wht_jenis && (
1539:                         <span className="text-[10px] text-[var(--color-blue-dark)] truncate">
1540:                           Def: {selectedVendor.default_wht_jenis}
1541:                         </span>
1542:                       )}
1543:                     </div>
1544:                     <select
1545:                       className="w-full px-2.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1546:                       value={form.wht_rate_kode}
1547:                       onChange={(e) => setForm((p) => ({ ...p, wht_rate_kode: e.target.value }))}
1548:                     >
1549:                       <option value="">-- Tanpa PPh --</option>
1550:                       {taxRates
1551:                         .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
1552:                         .map((t) => (
1553:                           <option key={t.kode} value={t.kode}>
1554:                             {t.nama} ({t.tarif_bp / 100}%)
1555:                           </option>
1556:                         ))}
1557:                     </select>
1558:                   </div>
1559:                 </div>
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
1720:                       <th className="px-2.5 py-2.5 w-36 text-right" style={{ minWidth: 130 }}>Harga Satuan</th>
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
1788:                         <td className="px-2 py-2">
1789:                           <input
1790:                             type="text"
1791:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1792:                             value={line.deskripsi}
1793:                             onChange={(e) => setLine(idx, 'deskripsi', e.target.value)}
1794:                             placeholder="Catatan / spesifikasi..."
1795:                           />
1796:                         </td>
1797:                         <td className="px-2 py-2">
1798:                           <CurrencyInput
1799:                             allowDecimal={true}
1800:                             min="0"
1801:                             step="any"
1802:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1803:                             value={line.jumlah}
1804:                             onChange={(e) => setLine(idx, 'jumlah', e.target.value)}
1805:                             placeholder="0"
1806:                           />
1807:                         </td>
1808:                         <td className="px-2 py-2">
1809:                           <input
1810:                             type="text"
1811:                             className="w-full px-1.5 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs text-center focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1812:                             value={line.satuan || ''}
1813:                             onChange={(e) => setLine(idx, 'satuan', e.target.value)}
1814:                             placeholder="-"
1815:                           />
1816:                         </td>
1817:                         <td className="px-2 py-2">
1818:                           <CurrencyInput
1819:                             min="0"
1820:                             step="any"
1821:                             className="w-full px-2 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-xs font-mono-num text-right focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
1822:                             value={line.harga_satuan}
1823:                             placeholder="0"
1824:                             onChange={(e) => setLine(idx, 'harga_satuan', e.target.value)}
1825:                             onKeyDown={(e) => {
1826:                               if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
1827:                                 if (!line.inv_item_kode || !line.jumlah || parseFloat(line.jumlah) <= 0 || !line.harga_satuan || parseFloat(line.harga_satuan) <= 0) {
1828:                                   return;
1829:                                 }
1830:                                 e.preventDefault();
1831:                                 addLine();
1832:                               }
1833:                             }}
1834:                           />
1835:                         </td>
1836:                         <td className="px-3 py-2 text-right font-mono-num font-bold text-xs text-[var(--color-fg)]">
1837:                           {formatRp(parseFloat(line.jumlah || 0) * parseFloat(line.harga_satuan || 0))}
1838:                         </td>
1839:                         <td className="px-2 py-2 text-center">
1840:                           <button
1841:                             type="button"
1842:                             className="p-1 rounded text-[var(--color-muted)] hover:text-[var(--color-red)] hover:bg-[var(--color-red-light)] transition-colors"
1843:                             onClick={() => removeLine(idx)}
1844:                             title="Hapus Baris"
1845:                           >
1846:                             ✕
1847:                           </button>
1848:                         </td>
1849:                       </tr>
1850:                     ))}
1851:                   </tbody>
1852:                 </table>
1853:                   );
1854:                 })()}
1855:               </div>
```

---

## 3. `frontend-v2/src/components/SlipKlipPreviewModal.jsx` (Status: TERBUKA, `IsReadOnly=False`)

Kutipan utuh baris 1–395:

```jsx
1: import { useState, useEffect, useCallback, useRef } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getPurchaseSlipKlipData, updatePurchaseInvoiceNotaFisik } from '../api/purchase';
6: import { useToast } from '../context/ToastContext';
7: 
8: export default function SlipKlipPreviewModal({
9:   isOpen,
10:   onClose,
11:   initialStartKode = '',
12:   initialEndKode = '',
13:   initialKodes = '',
14:   initialStartDate = '',
15:   initialEndDate = '',
16:   onNotaStatusChanged = null,
17: }) {
18:   const { toast } = useToast();
19:   const [loading, setLoading] = useState(false);
20:   const [data, setData] = useState(null);
21:   const [startKode, setStartKode] = useState(initialStartKode);
22:   const [endKode, setEndKode] = useState(initialEndKode);
23:   const [startDate, setStartDate] = useState(initialStartDate);
24:   const [endDate, setEndDate] = useState(initialEndDate);
25:   const [updatingKode, setUpdatingKode] = useState(null);
26:   const printAreaRef = useRef(null);
27: 
28:   // Sinkronisasi prop saat modal dibuka
29:   useEffect(() => {
30:     if (isOpen) {
31:       setStartKode(initialStartKode);
32:       setEndKode(initialEndKode);
33:       setStartDate(initialStartDate);
34:       setEndDate(initialEndDate);
35:       document.body.classList.add('slip-klip-printing-active');
36:     } else {
37:       document.body.classList.remove('slip-klip-printing-active');
38:     }
39:     return () => {
40:       document.body.classList.remove('slip-klip-printing-active');
41:     };
42:   }, [isOpen, initialStartKode, initialEndKode, initialStartDate, initialEndDate]);
43: 
44:   const loadSlipData = useCallback(async () => {
45:     setLoading(true);
46:     try {
47:       const params = {};
48:       if (initialKodes) params.kodes = initialKodes;
49:       if (startKode.trim()) params.start_kode = startKode.trim();
50:       if (endKode.trim()) params.end_kode = endKode.trim();
51:       if (!startKode.trim() && !endKode.trim() && !initialKodes) {
52:         if (startDate) params.start_date = startDate;
53:         if (endDate) params.end_date = endDate;
54:       }
55:       const res = await getPurchaseSlipKlipData(params);
56:       const payload = res?.data || res;
57:       setData(payload);
58:     } catch (err) {
59:       toast(err?.message || 'Gagal memuat data slip klip', 'error');
60:     } finally {
61:       setLoading(false);
62:     }
63:   }, [initialKodes, startKode, endKode, startDate, endDate, toast]);
64: 
65:   useEffect(() => {
66:     if (isOpen) {
67:       loadSlipData();
68:     } else {
69:       setData(null);
70:     }
71:   }, [isOpen, loadSlipData]);
72: 
73:   // Toggle checklist nota fisik langsung dari preview layar
74:   const handleTogglePhysicalStatus = async (kode, currentStatus) => {
75:     const nextStatus = currentStatus === 'ADA' ? 'BELUM' : 'ADA';
76:     setUpdatingKode(kode);
77:     try {
78:       await updatePurchaseInvoiceNotaFisik(kode, {
79:         status: nextStatus,
80:         catatan: nextStatus === 'ADA' ? 'Diverifikasi langsung dari preview layar' : '',
81:       });
82:       toast(`Nota fisik ${kode} ${nextStatus === 'ADA' ? 'diterima (ADA)' : 'ditandai BELUM'}`, 'success');
83:       
84:       // Update state data lokal secara instan
85:       setData((prev) => {
86:         if (!prev) return prev;
87:         const newItems = (prev.items || []).map((it) =>
88:           it.kode === kode ? { ...it, nota_fisik_status: nextStatus } : it
89:         );
90:         const newAdaCount = newItems.filter((it) => !it.is_void && it.nota_fisik_status === 'ADA').length;
91:         return {
92:           ...prev,
93:           items: newItems,
94:           ada_count: newAdaCount,
95:         };
96:       });
97: 
98:       // Beritahu parent agar tabel utama ikut tersinkronisasi
99:       if (onNotaStatusChanged) {
100:         onNotaStatusChanged(kode, nextStatus);
101:       }
102:     } catch (err) {
103:       toast(err?.message || 'Gagal memperbarui status nota fisik', 'error');
104:     } finally {
105:       setUpdatingKode(null);
106:     }
107:   };
108: 
109:   // Cetak WYSIWYG murni (HANYA mencetak lembar nota #printable-slip-sheet tanpa chrome/modal/printscreen)
110:   const handlePrintWysiwyg = () => {
111:     window.print();
112:   };
113: 
114:   const items = data?.items || [];
115:   const activeCount = data?.active_count || 0;
116:   const voidCount = data?.void_count || 0;
117:   const adaCount = data?.ada_count || 0;
118:   const totalAktifSen = data?.total_aktif_sen || 0;
119:   const totalAktifNominal = totalAktifSen / 100;
120:   const branchName = data?.branch?.name || 'KANTOR PUSAT COFFEECO';
121:   const numberRange = data?.document?.number_range || '-';
122: 
123:   return (
124:     <Modal
125:       isOpen={isOpen}
126:       onClose={onClose}
127:       title="📎 Pratinjau Slip Rekap Klip Nota (A5 Landscape WYSIWYG)"
128:       size="full"
129:       fullHeight={true}
130:       closeOnBackdrop={false}
131:       footer={
132:         <div className="flex w-full items-center justify-between">
133:           <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
134:             <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Dicetak langsung ke printer tanpa menghasilkan file PDF sampah di harddisk.</span>
135:           </div>
136:           <div className="flex items-center gap-2">
137:             <Button variant="secondary" size="sm" onClick={onClose}>
138:               Tutup
139:             </Button>
140:             <Button size="sm" onClick={handlePrintWysiwyg} disabled={loading || !items.length}>
141:               🖨️ Cetak ke Printer (A5)
142:             </Button>
143:           </div>
144:         </div>
145:       }
146:     >
147:       <div className="flex flex-col h-full space-y-3">
148:         {/* Toolbar Kontrol Dinamis di Atas Preview */}
149:         <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-[var(--color-card)] border border-[var(--color-border)] shadow-xs">
150:           <div className="flex flex-wrap items-center gap-3">
151:             <div className="flex items-center gap-2">
152:               <span className="text-xs font-semibold text-[var(--color-muted)]">No. Sistem:</span>
153:               <input
154:                 type="text"
155:                 placeholder="Dari Cth: INV-001"
156:                 className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded font-mono-num w-32 focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
157:                 value={startKode}
158:                 onChange={(e) => setStartKode(e.target.value)}
159:               />
160:               <span className="text-xs text-[var(--color-muted)]">s/d</span>
161:               <input
162:                 type="text"
163:                 placeholder="Sampai Cth: INV-010"
164:                 className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded font-mono-num w-32 focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)]"
165:                 value={endKode}
166:                 onChange={(e) => setEndKode(e.target.value)}
167:               />
168:             </div>
169: 
170:             <div className="flex items-center gap-2">
171:               <span className="text-xs font-semibold text-[var(--color-muted)]">Tanggal:</span>
172:               <input
173:                 type="date"
174:                 className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded focus:outline-none"
175:                 value={startDate}
176:                 onChange={(e) => setStartDate(e.target.value)}
177:               />
178:               <span className="text-xs text-[var(--color-muted)]">s/d</span>
179:               <input
180:                 type="date"
181:                 className="px-2.5 py-1 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded focus:outline-none"
182:                 value={endDate}
183:                 onChange={(e) => setEndDate(e.target.value)}
184:               />
185:             </div>
186: 
187:             <Button size="sm" variant="secondary" onClick={loadSlipData} loading={loading}>
188:               Terapkan
189:             </Button>
190:           </div>
191: 
192:           <div className="flex items-center gap-3 text-xs font-medium">
193:             <span className="px-2.5 py-1 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
194:               Faktur Sah: <strong>{activeCount}</strong>
195:             </span>
196:             <span className="px-2.5 py-1 rounded bg-[var(--color-green-light)] text-[var(--color-green-dark)] border border-[var(--color-green)]">
197:               Nota Fisik: <strong>{adaCount}</strong> / {activeCount}
198:             </span>
199:             {voidCount > 0 && (
200:               <span className="px-2.5 py-1 rounded bg-[var(--color-red-light)] text-[var(--color-red-dark)] border border-[var(--color-red)]">
201:                 VOID: <strong>{voidCount}</strong>
202:               </span>
203:             )}
204:             <span className="px-2.5 py-1 rounded bg-[var(--color-card)] border border-[var(--color-border)] font-mono-num text-[var(--color-primary)] font-bold">
205:               Total: {formatRp(totalAktifNominal)}
206:             </span>
207:           </div>
208:         </div>
209: 
210:         {/* Viewport Pratinjau Kertas A5 Landscape */}
211:         <div className="flex-1 overflow-auto bg-neutral-200 dark:bg-neutral-900 p-4 rounded-lg flex justify-center items-start">
212:           {loading && !data ? (
213:             <div className="py-20 text-center text-sm text-[var(--color-muted)]">
214:               Memuat lembar slip klip...
215:             </div>
216:           ) : (
217:             <div
218:               id="printable-slip-sheet"
219:               className="relative bg-white text-gray-900 shadow-2xl rounded-sm border border-gray-400 p-6 w-full max-w-[960px] min-h-[580px] flex flex-col justify-between"
220:               style={{
221:                 /* Tampilan visual lembar A5 di monitor */
222:                 boxShadow: '0 15px 35px -5px rgba(0,0,0,0.3), 0 0 0 1px rgba(0,0,0,0.1)',
223:               }}
224:             >
225:               {/* Panduan Visual Margin Klip / Staples di Kiri (22mm) - Sembunyi saat dicetak */}
226:               <div
227:                 className="clip-margin-guide print-hidden absolute left-0 top-0 bottom-0 w-[55px] border-r-2 border-dashed border-amber-400/80 bg-amber-50/40 pointer-events-none flex flex-col items-center justify-between py-6 select-none"
228:                 title="Area 22mm di sebelah kiri dikhususkan untuk staples/klip nota asli tanpa menutupi tulisan tabel"
229:               >
230:                 <div className="text-[10px] text-amber-700 font-bold rotate-90 whitespace-nowrap mt-4">
231:                   📎 KLIP / STAPLES (22mm)
232:                 </div>
233:                 <div className="text-lg opacity-40">✂</div>
234:                 <div className="text-[9px] text-amber-600 font-semibold rotate-90 whitespace-nowrap mb-6">
235:                   MARGIN BEBAS
236:                 </div>
237:               </div>
238: 
239:               {/* Konten Kertas Cetak yang Diteruskan ke Print Iframe */}
240:               <div ref={printAreaRef} className="pl-[45px] flex flex-col justify-between h-full space-y-4">
241:                 {/* Header Kop Lembar Rekap */}
242:                 <div className="border-b-2 border-gray-900 pb-2 flex justify-between items-start">
243:                   <div>
244:                     <h3 className="text-sm font-black tracking-wide uppercase text-gray-900 leading-tight">
245:                       {branchName}
246:                     </h3>
247:                     <h2 className="text-base font-extrabold uppercase tracking-wider text-gray-900 mt-0.5">
248:                       REKAPITULASI DOKUMEN KLIP NOTA FISIK
249:                     </h2>
250:                     <p className="text-[11px] text-gray-600">
251:                       Lampiran Bukti Pengeluaran &amp; Verifikasi Fisik Pembukuan
252:                     </p>
253:                   </div>
254:                   <div className="text-right text-[11px] font-mono-num space-y-0.5">
255:                     <div><strong>Rentang Dokumen:</strong> {numberRange}</div>
256:                     <div><strong>Tanggal Rekap:</strong> {formatDate(new Date())}</div>
257:                     <div className="text-[10px] text-gray-500">Format Hemat Kertas (A5 Landscape)</div>
258:                   </div>
259:                 </div>
260: 
261:                 {/* Tabel Rekapitulasi Faktur & Checklist Fisik */}
262:                 <div className="flex-1 overflow-visible">
263:                   <table className="w-full text-xs border-collapse">
264:                     <thead>
265:                       <tr className="bg-gray-100 text-gray-900">
266:                         <th className="border border-gray-900 px-2 py-1.5 text-center w-8">No</th>
267:                         <th className="border border-gray-900 px-2 py-1.5 text-left w-36">No. Sistem (Internal)</th>
268:                         <th className="border border-gray-900 px-2 py-1.5 text-left w-32">No. Asli Vendor</th>
269:                         <th className="border border-gray-900 px-2 py-1.5 text-center w-20">Tanggal</th>
270:                         <th className="border border-gray-900 px-2 py-1.5 text-left">Nama Toko / Vendor</th>
271:                         <th className="border border-gray-900 px-2 py-1.5 text-right w-28">Total (Rp)</th>
272:                         <th className="border border-gray-900 px-2 py-1.5 text-center w-24">Nota Fisik</th>
273:                       </tr>
274:                     </thead>
275:                     <tbody>
276:                       {items.length === 0 ? (
277:                         <tr>
278:                           <td colSpan={7} className="border border-gray-900 text-center py-8 text-gray-500 italic">
279:                             Tidak ada faktur pembelian yang sesuai dengan rentang filter yang dipilih.
280:                           </td>
281:                         </tr>
282:                       ) : (
283:                         items.map((row, idx) => {
284:                           const isAda = row.nota_fisik_status === 'ADA';
285:                           return (
286:                             <tr
287:                               key={row.kode || idx}
288:                               className={`border-b border-gray-800 ${
289:                                 row.is_void ? 'void-row bg-gray-50 text-gray-500 italic' : 'hover:bg-blue-50/40'
290:                               }`}
291:                             >
292:                               <td className="border border-gray-900 px-2 py-1 text-center font-mono-num font-medium">
293:                                 {idx + 1}
294:                               </td>
295:                               <td className="border border-gray-900 px-2 py-1 font-mono-num font-bold text-gray-900">
296:                                 {row.kode}
297:                               </td>
298:                               <td className="border border-gray-900 px-2 py-1 font-mono-num text-gray-700">
299:                                 {row.no_ref_eksternal || '-'}
300:                               </td>
301:                               <td className="border border-gray-900 px-2 py-1 text-center font-mono-num">
302:                                 {formatDate(row.tanggal)}
303:                               </td>
304:                               <td className="border border-gray-900 px-2 py-1">
305:                                 {row.is_void ? (
306:                                   <div className="flex items-center gap-1.5">
307:                                     <span className="font-bold tracking-wide text-gray-600 line-through">
308:                                       {row.vendor_nama}
309:                                     </span>
310:                                     <span className="void-badge font-bold text-red-600 font-mono-num">
311:                                       [*** VOID / BATAL ***]
312:                                     </span>
313:                                   </div>
314:                                 ) : (
315:                                   <span className="font-medium text-gray-900">{row.vendor_nama}</span>
316:                                 )}
317:                               </td>
318:                               <td className="border border-gray-900 px-2 py-1 text-right font-mono-num font-bold">
319:                                 {row.is_void ? (
320:                                   <span className="text-gray-400">Rp 0</span>
321:                                 ) : (
322:                                   formatRp(row.total_sen / 100)
323:                                 )}
324:                               </td>
325:                               <td className="border border-gray-900 px-2 py-1 text-center">
326:                                 {row.is_void ? (
327:                                   <span className="text-gray-400 text-[10px] font-mono-num">[-] VOID</span>
328:                                 ) : (
329:                                   <>
330:                                     <label className="inline-flex items-center gap-1 cursor-pointer select-none print-hidden">
331:                                       <input
332:                                         type="checkbox"
333:                                         className="h-3.5 w-3.5 rounded border-gray-600 text-blue-600 cursor-pointer"
334:                                         checked={isAda}
335:                                         disabled={updatingKode === row.kode}
336:                                         onChange={() => handleTogglePhysicalStatus(row.kode, row.nota_fisik_status)}
337:                                       />
338:                                       <span className={`text-[11px] font-bold ${isAda ? 'text-green-700' : 'text-gray-500'}`}>
339:                                         {isAda ? 'Ada' : 'Belum'}
340:                                       </span>
341:                                     </label>
342:                                     <span className="hidden print:inline-block font-mono-num font-bold text-xs text-black">
343:                                       {isAda ? '☑ ADA' : '☐ BELUM'}
344:                                     </span>
345:                                   </>
346:                                 )}
347:                               </td>
348:                             </tr>
349:                           );
350:                         })
351:                       )}
352:                     </tbody>
353:                     <tfoot>
354:                       <tr className="bg-gray-100 font-bold border-t-2 border-gray-900">
355:                         <td colSpan={5} className="border border-gray-900 px-3 py-1.5 text-right uppercase text-[11px]">
356:                           Grand Total Pengeluaran Sah (Eksklusif VOID):
357:                         </td>
358:                         <td className="border border-gray-900 px-2 py-1.5 text-right font-mono-num text-sm text-gray-900">
359:                           {formatRp(totalAktifNominal)}
360:                         </td>
361:                         <td className="border border-gray-900 px-2 py-1.5 text-center text-[11px]">
362:                           {adaCount} / {activeCount} Ada
363:                         </td>
364:                       </tr>
365:                     </tfoot>
366:                   </table>
367:                 </div>
368: 
369:                 {/* Bagian Bawah: Paraf / Tanda Tangan Ringkas */}
370:                 <div className="pt-2 border-t border-gray-400 grid grid-cols-2 gap-8 text-center text-xs mt-3">
371:                   <div>
372:                     <p className="text-[11px] font-semibold text-gray-700 mb-10">
373:                       Diserahkan Oleh: (Staf Pembelian / Logistik)
374:                     </p>
375:                     <div className="signature-box">
376:                       ( ........................................................... )
377:                     </div>
378:                   </div>
379:                   <div>
380:                     <p className="text-[11px] font-semibold text-gray-700 mb-10">
381:                       Diverifikasi &amp; Diklip Oleh: (Kasir / Akuntansi)
382:                     </p>
383:                     <div className="signature-box">
384:                       ( ........................................................... )
385:                     </div>
386:                   </div>
387:                 </div>
388:               </div>
389:             </div>
390:           )}
391:         </div>
392:       </div>
393:     </Modal>
394:   );
395: }
```

---

## 4. `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx` (Status: TERBUKA, `IsReadOnly=False`)

### 4.1 Kalkulasi Diskon/Total & Tampilan Nota Fisik/Diskon (baris 30–55 dan 150–257)

```jsx
30:   const inv = invoiceData || {};
31:   const lines = inv.lines || [];
32:   const isVoid = inv.status === 'VOID';
33:   const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
34:   const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
35:   const companyKota = settings?.company_city || settings?.city || 'Jakarta';
36: 
37:   const lineTaxes = lines.flatMap((l) => l.taxes || []);
38:   const ppnFromLines = lineTaxes
39:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPN')
40:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
41:   const pb1FromLines = lineTaxes
42:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PB1')
43:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
44:   const pphFromLines = lineTaxes
45:     .filter((t) => String(t.jenis || '').toUpperCase() === 'PPH')
46:     .reduce((s, t) => s + (Number(t.tax_nominal) || 0), 0);
47: 
48:   const totalBruto = Number(inv.total_bruto ?? lines.reduce((s, l) => s + (Number(l.nominal) || 0), 0));
49:   const totalDiskon = Number(inv.total_diskon ?? lines.reduce((s, l) => s + (Number(l.nominal_diskon) || 0), 0));
50:   const subtotal = Number(inv.dpp_net ?? inv.total_before_tax ?? Math.max(0, totalBruto - totalDiskon));
51:   const ppn = Number(inv.ppn ?? ppnFromLines);
52:   const pb1 = Number(inv.pb1 ?? pb1FromLines);
53:   const pph = Number(inv.pph ?? pphFromLines);
54:   const total = Number(inv.total ?? (subtotal + ppn + pb1 - pph));
```

```jsx
150:                 <div className="space-y-1 border-l border-gray-200 pl-3">
151:                   <div className="flex justify-between">
152:                     <span className="text-gray-600">No. Ref / Bon Vendor:</span>
153:                     <span className="font-mono font-medium text-gray-900">{inv.no_invoice || inv.no_ref_eksternal || '-'}</span>
154:                   </div>
155:                   <div className="flex justify-between">
156:                     <span className="text-gray-600">Status Faktur:</span>
157:                     <span className="font-semibold text-gray-900">{inv.status || 'OUTSTANDING'}</span>
158:                   </div>
159:                   <div className="flex justify-between">
160:                     <span className="text-gray-600">Nota Fisik:</span>
161:                     <span className={`font-semibold ${inv.nota_fisik_status === 'ADA' ? 'text-green-700' : 'text-gray-500'}`}>
162:                       {inv.nota_fisik_status === 'ADA' ? '✔ ADA' : 'BELUM'}
163:                     </span>
164:                   </div>
165:                 </div>
166:               </div>
167: 
168:               {/* TABEL RINCIAN ITEM / COA */}
169:               <div className="border border-gray-300 rounded overflow-hidden mb-3">
170:                 <table className="w-full text-left border-collapse text-[11px]">
171:                   <thead>
172:                     <tr className="bg-gray-100 text-gray-700 font-bold uppercase border-b border-gray-300">
173:                       <th className="py-1.5 px-2.5 w-8 text-center">No</th>
174:                       <th className="py-1.5 px-2.5">Item / Akun Biaya</th>
175:                       <th className="py-1.5 px-2.5 text-right w-16">Qty</th>
176:                       <th className="py-1.5 px-2.5 text-right w-28">Harga Sat.</th>
177:                       <th className="py-1.5 px-2.5 text-right w-32">Total (Rp)</th>
178:                     </tr>
179:                   </thead>
180:                   <tbody className="divide-y divide-gray-200">
181:                     {lines.map((l, idx) => {
182:                       const qty = Number(l.qty) || 1;
183:                       const lineNominal = Number(l.nominal) || 0;
184:                       const lineDiskon = Number(l.nominal_diskon) || 0;
185:                       const unitPrice = qty > 0 ? (lineNominal / qty) : lineNominal;
186:                       return (
187:                         <tr key={idx} className={idx % 2 === 1 ? 'bg-gray-50/50' : ''}>
188:                           <td className="py-1 px-2.5 text-center text-gray-500 font-mono">{idx + 1}</td>
189:                           <td className="py-1 px-2.5">
190:                             <span className="font-medium text-gray-900">{l.keterangan || l.inv_item_kode || '-'}</span>
191:                             {l.coa_kode && <span className="text-[10px] text-gray-500 ml-1">({l.coa_kode})</span>}
192:                             {lineDiskon > 0 && (
193:                               <div className="text-[10px] text-red-700 font-mono">
194:                                 Diskon: -{formatRp(lineDiskon)} | Netto: {formatRp(lineNominal - lineDiskon)}
195:                               </div>
196:                             )}
197:                           </td>
198:                           <td className="py-1 px-2.5 text-right font-mono">{qty} {l.satuan || ''}</td>
199:                           <td className="py-1 px-2.5 text-right font-mono text-gray-700">{formatRp(unitPrice)}</td>
200:                           <td className="py-1 px-2.5 text-right font-mono font-semibold text-gray-900">{formatRp(lineNominal)}</td>
201:                         </tr>
202:                       );
203:                     })}
204:                   </tbody>
205:                 </table>
206:               </div>
207: 
208:               {/* TERBILANG & RINGKASAN */}
209:               <div className="flex justify-between items-start gap-4 mb-3">
210:                 <div className="flex-1 p-2 bg-gray-50 border border-gray-200 rounded text-[10px]">
211:                   <span className="font-bold text-gray-500 uppercase block mb-0.5">Terbilang:</span>
212:                   <span className="font-semibold text-gray-900 italic">
213:                     # {terbilangRupiah(total)} #
214:                   </span>
215:                 </div>
216: 
217:                 <div className="w-56 border border-gray-300 rounded p-2 text-[11px] space-y-1 bg-gray-50/50">
218:                   {totalDiskon > 0 && (
219:                     <>
220:                       <div className="flex justify-between text-gray-600">
221:                         <span>Total Bruto:</span>
222:                         <span className="font-mono font-medium">{formatRp(totalBruto)}</span>
223:                       </div>
224:                       <div className="flex justify-between text-red-700">
225:                         <span>Diskon:</span>
226:                         <span className="font-mono font-medium">-{formatRp(totalDiskon)}</span>
227:                       </div>
228:                     </>
229:                   )}
230:                   <div className="flex justify-between text-gray-600">
231:                     <span>Subtotal (DPP):</span>
232:                     <span className="font-mono font-medium">{formatRp(subtotal)}</span>
233:                   </div>
234:                   {ppn > 0 && (
235:                     <div className="flex justify-between text-gray-600">
236:                       <span>PPN:</span>
237:                       <span className="font-mono font-medium">+{formatRp(ppn)}</span>
238:                     </div>
239:                   )}
240:                   {pb1 > 0 && (
241:                     <div className="flex justify-between text-gray-600">
242:                       <span>PB1:</span>
243:                       <span className="font-mono font-medium">+{formatRp(pb1)}</span>
244:                     </div>
245:                   )}
246:                   {pph > 0 && (
247:                     <div className="flex justify-between text-red-700">
248:                       <span>Potongan PPh:</span>
249:                       <span className="font-mono font-medium">-{formatRp(pph)}</span>
250:                     </div>
251:                   )}
252:                   <div className="border-t border-gray-900 pt-1 flex justify-between font-bold text-xs text-gray-900">
253:                     <span>Total Tagihan:</span>
254:                     <span className="font-mono">{formatRp(total)}</span>
255:                   </div>
256:                 </div>
257:               </div>
```

---

## 5. `frontend-v2/src/api/purchase.js` (Status: FROZEN, `IsReadOnly=False`) & `frontend-v2/src/api/enums.js` (Status: FROZEN, `IsReadOnly=False`)

### 5.1 `frontend-v2/src/api/purchase.js` (baris 1–45)

```javascript
1: // [FULL FROZEN FILE]
2: import { GET, POST, PATCH, DEL, downloadFile, postDownloadFile } from './client';
3: import { TX } from './enums';
4: 
5: // DTO Mapper: Mengikat field raw JSON ke kontrak Frontend yang stabil
6: const mapPurchaseInvoice = (raw) => ({
7:   ...raw,
8:   sisa_hutang: raw.sisa_hutang ?? 0, // KONTRAK PAKSA
9:   status: raw.status || TX.OUTSTANDING // KONTRAK PAKSA
10: });
11: 
12: // ── Purchase Invoices (AP) ─────────────────────────────────────────
13: export const getPurchaseInvoices  = (params = {}) => {
14:   const q = new URLSearchParams(params).toString();
15:   return GET(`/purchase/invoices${q ? '?' + q : ''}`).then(res => {
16:     if (Array.isArray(res)) return res.map(mapPurchaseInvoice);
17:     if (res && res.data) return { ...res, data: res.data.map(mapPurchaseInvoice) };
18:     return res;
19:   });
20: };
21: export const getPurchaseInvoice   = (kode)  => GET(`/purchase/invoices/${kode}`).then(res => res ? mapPurchaseInvoice(res.data || res) : res);
22: export const createPurchaseInvoice = (body) => POST('/purchase/invoices', body);
23: export const createInstantCashPurchase = (body) => POST('/purchase/instant-cash', body);
24: export const updatePurchaseInvoiceNotaFisik = (kode, body) =>
25:   PATCH(`/purchase/invoices/${encodeURIComponent(kode)}/nota-fisik`, body).then(res => res ? mapPurchaseInvoice(res.data || res) : res);
26: export const voidPurchaseInvoice  = (kode)  => DEL(`/purchase/invoices/${kode}`);
27: export const previewPurchaseInvoiceVoucher = (kode) => downloadFile(
28:   `/purchase/invoices/${encodeURIComponent(kode)}/ap-voucher-preview?output_format=PDF`,
29:   `${kode}-preview.pdf`,
30: );
31: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
32: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
33: export const printPurchaseInvoiceVoucher = (kode) => postDownloadFile(
34:   `/purchase/invoices/${encodeURIComponent(kode)}/ap-voucher-print?output_format=PDF`,
35:   `${kode}.pdf`,
36: );
37: export const getPurchaseSlipKlipData = (params = {}) => {
38:   const q = new URLSearchParams(params).toString();
39:   return GET(`/purchase/reports/slip-klip/data?${q}`);
40: };
41: export const printPurchaseSlipKlip = (params = {}) => {
42:   const q = new URLSearchParams(params).toString();
43:   return postDownloadFile(`/purchase/reports/slip-klip/print?output_format=PDF&${q}`, 'slip-klip-rekap.pdf');
44: };
45: export const getPurchaseRegister = (params) => {
```

### 5.2 `frontend-v2/src/api/enums.js` (baris 1–30)

```javascript
1: // [FULL FROZEN FILE]
2: /**
3:  * @file src/api/enums.js
4:  * @description Sumber kebenaran tunggal untuk semua konstanta enum yang dipakai
5:  * di seluruh frontend. Nilai-nilai ini harus 100% identik dengan yang ada di
6:  * backend: core/enums.py dan status yang dikembalikan oleh masing-masing API.
7:  *
8:  * ATURAN:
9:  * - DILARANG menulis string status (contoh: 'OUTSTANDING', 'VOID') secara
10:  *   hardcoded di file JSX manapun.
11:  * - Selalu import dari file ini.
12:  * - Jika backend menambah nilai enum baru → tambahkan di sini PERTAMA,
13:  *   sebelum dipakai di file manapun.
14:  *
15:  * REFERENSI BACKEND:
16:  *   - Enum status transaksi  : core/enums.py → class TransactionStatus
17:  *   - Status bank statement  : routes/bank_api.py (STAGING, POSTED)
18:  *   - Field AR invoice       : routes/sales_api.py → _invoice_response_ar()
19:  *   - Field AP invoice       : routes/purchase_api.py (inv['sisa_hutang'])
20:  */
21: 
22: // ── TransactionStatus (core/enums.py) ─────────────────────────────────────────
23: export const TX = {
24:   OUTSTANDING:  'OUTSTANDING',
25:   PARTIAL:      'PARTIAL',
26:   LUNAS:        'LUNAS',
27:   VOID:         'VOID',
28:   POSTED:       'POSTED',
29: };
30: 
```

---

## 6. `frontend-v2/src/utils/format.js` (`calcTaxBpSen`, baris 92–107)

```javascript
92: /**
93:  * Hitung pajak berbasis basis point (bp) dalam satuan sen integer (ROUND_HALF_UP),
94:  * identik 1-ke-1 dengan core.money.calc_tax_bp(nominal_sen, tarif_bp).
95:  */
96: export const calcTaxBpSen = (nominalRupiah, tarifBp) => {
97:   const netSen = Math.floor(Math.max(0, Number(nominalRupiah) || 0) * 100 + 0.5);
98:   const bp = Math.max(0, Math.trunc(Number(tarifBp) || 0));
99:   return Math.floor((netSen * bp + 5000) / 10000);
100: };
101: 
102: /**
103:  * Hitung pajak berbasis basis point (bp) dalam satuan Rupiah (ketelitian sen).
104:  */
105: export const calcTaxBp = (nominalRupiah, tarifBp) => {
106:   return calcTaxBpSen(nominalRupiah, tarifBp) / 100;
107: };
```
