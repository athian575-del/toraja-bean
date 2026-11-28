# Kode Akhir Verbatim — Eksekusi Tahap 3 Sub-Wave UI-2A

Seluruh kutipan di bawah ini diambil verbatim langsung dari berkas kode aktif setelah modifikasi selesai, dengan nomor baris eksak dan tanpa pemotongan `...`. Rentang baris yang tidak berurutan dipisahkan ke blok kode tersendiri.

---

## 1. `routes/__init__.py` (Rentang Berubah: Baris 337–350)

```python
337:     for br in (bank_router, bank_lines_router, banking_router):
338:         _attach_get_guard(br, Depends(require_module_view("bank")))
339:     _attach_get_guard(
340:         petty_cash_router,
341:         Depends(require_any_module_view("kasbon", "purchase")),
342:         include_paths={"/api/petty-cash/summary"},
343:     )
344:     _attach_get_guard(
345:         petty_cash_router,
346:         Depends(require_module_view("kasbon")),
347:         exclude_paths={"/api/petty-cash/summary"},
348:     )
349:     _attach_get_guard(
350:         period_router,
```

---

## 2. `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx` (Utuh: Baris 1–230)

```jsx
1: import { useState, useEffect } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp, terbilangRupiah } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getSettings } from '../api/settings';
6: import { printPurchasePaymentDisbursement, previewPurchasePaymentDisbursement } from '../api/purchase';
7: import { TX } from '../api/enums';
8: import { useToast } from '../context/ToastContext';
9: 
10: export default function PurchaseDisbursementPreviewModal({
11:   isOpen,
12:   onClose,
13:   paymentData = null,
14:   onPrinted = null,
15: }) {
16:   const { toast } = useToast();
17:   const [settings, setSettings] = useState(null);
18:   const [downloadingPdf, setDownloadingPdf] = useState(false);
19: 
20:   useEffect(() => {
21:     if (isOpen) {
22:       document.body.classList.add('purchase-disbursement-printing-active');
23:       getSettings().then(res => setSettings(res?.data || res)).catch(() => {});
24:     } else {
25:       document.body.classList.remove('purchase-disbursement-printing-active');
26:     }
27:     return () => {
28:       document.body.classList.remove('purchase-disbursement-printing-active');
29:     };
30:   }, [isOpen]);
31: 
32:   const handlePrint = () => {
33:     window.print();
34:   };
35: 
36:   const handleDownloadPdf = async () => {
37:     if (!paymentData?.kode) return;
38:     setDownloadingPdf(true);
39:     try {
40:       if (paymentData.status === TX.POSTED) {
41:         await printPurchasePaymentDisbursement(paymentData.kode);
42:         toast('Bukti pembayaran berhasil diunduh dan dicatat pada audit cetak', 'success');
43:         onPrinted?.();
44:       } else {
45:         await previewPurchasePaymentDisbursement(paymentData.kode);
46:       }
47:     } catch (error) {
48:       toast(error?.message || 'Gagal mengunduh PDF bukti pembayaran', 'error');
49:     } finally {
50:       setDownloadingPdf(false);
51:     }
52:   };
53: 
54:   const pmt = paymentData || {};
55:   const isVoid = pmt.status === TX.VOID || pmt.status === 'Dibatalkan';
56:   const noRef = pmt.no_ref_eksternal || pmt.no_referensi;
57:   const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
58:   const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
59:   const companyKota = settings?.company_city || settings?.city || 'Jakarta';
60:   const nominal = Number(pmt.nominal_total || pmt.nominal || 0);
61: 
62:   return (
63:     <Modal
64:       isOpen={isOpen}
65:       onClose={onClose}
66:       title="💸 Pratinjau Bukti Pengeluaran Kas/Bank (A5 Landscape WYSIWYG)"
67:       size="full"
68:       fullHeight={true}
69:       closeOnBackdrop={false}
70:       footer={
71:         <div className="flex w-full items-center justify-between">
72:           <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
73:             <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas 50%, dicetak langsung tanpa sampah berkas PDF.</span>
74:           </div>
75:           <div className="flex items-center gap-2">
76:             <Button variant="secondary" size="sm" onClick={onClose}>
77:               Tutup
78:             </Button>
79:             <Button size="sm" onClick={handlePrint} disabled={!paymentData}>
80:               🖨️ Cetak ke Printer (A5)
81:             </Button>
82:             <Button size="sm" variant="secondary" onClick={handleDownloadPdf} disabled={!paymentData || downloadingPdf}>
83:               {downloadingPdf ? '⏳ Mengunduh...' : '⬇ Unduh PDF'}
84:             </Button>
85:           </div>
86:         </div>
87:       }
88:     >
89:       <style>{`
90:         @page {
91:           size: A5 landscape;
92:           margin: 6mm 8mm 6mm 6mm;
93:         }
94:       `}</style>
95: 
96:       {!paymentData ? (
97:         <div className="text-center py-12 text-sm text-[var(--color-muted)]">
98:           Pilih dokumen pembayaran untuk melihat pratinjau bukti pengeluaran.
99:         </div>
100:       ) : (
101:         <div className="w-full flex justify-center py-4 overflow-y-auto">
102:           {/* LEMBAR KERTAS A5 LANDSCAPE (210mm x 148mm) */}
103:           <div
104:             id="printable-disbursement-sheet"
105:             className="relative bg-white text-gray-900 border border-gray-300 shadow-md p-6 md:p-8 w-full max-w-[210mm] min-h-[148mm] text-xs leading-relaxed flex flex-col justify-between font-sans print:border-none print:shadow-none print:p-0"
106:             style={{ boxSizing: 'border-box' }}
107:           >
108:             {/* WATERMARK VOID */}
109:             {isVoid && (
110:               <div className="absolute inset-0 flex items-center justify-center pointer-events-none select-none z-10 opacity-20">
111:                 <span className="text-red-600 font-extrabold text-6xl tracking-widest uppercase border-8 border-red-600 p-6 transform -rotate-12">
112:                   VOID / BATAL
113:                 </span>
114:               </div>
115:             )}
116: 
117:             <div>
118:               {/* KOP PERUSAHAAN & HEADER BKK */}
119:               <div className="flex justify-between items-start border-b-2 border-gray-900 pb-3 mb-3">
120:                 <div>
121:                   <h1 className="text-base font-bold tracking-tight text-gray-900 uppercase">
122:                     {companyName}
123:                   </h1>
124:                   <p className="text-[10px] text-gray-600 max-w-sm mt-0.5">
125:                     {companyAddress}
126:                   </p>
127:                 </div>
128: 
129:                 <div className="text-right">
130:                   <span className="inline-block text-lg font-black tracking-wider text-gray-900 uppercase">
131:                     BUKTI KAS/BANK KELUAR (BKK)
132:                   </span>
133:                   <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-widest">
134:                     AP PAYMENT DISBURSEMENT VOUCHER
135:                   </div>
136:                   <div className="mt-1 font-mono text-xs font-bold text-gray-800">
137:                     No: {pmt.kode || '-'}
138:                   </div>
139:                 </div>
140:               </div>
141: 
142:               {/* ISI BUKTI PENGELUARAN */}
143:               <div className="space-y-2.5 text-xs text-gray-800">
144:                 {/* Dibayarkan Kepada */}
145:                 <div className="flex items-start">
146:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Dibayarkan Kepada :</span>
147:                   <div className="flex-1 font-bold text-sm text-gray-900 border-b border-dotted border-gray-400 pb-0.5">
148:                     {pmt.vendor_nama || pmt.vendor_kode || '-'}
149:                   </div>
150:                 </div>
151: 
152:                 {/* Uang Sejumlah (Terbilang) */}
153:                 <div className="flex items-start">
154:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Uang Sejumlah :</span>
155:                   <div className="flex-1 bg-gray-50 border border-gray-300 rounded px-3 py-1 font-semibold text-gray-900 italic text-[11px]">
156:                     # {terbilangRupiah(nominal)} #
157:                   </div>
158:                 </div>
159: 
160:                 {/* Untuk Keperluan / Faktur */}
161:                 <div className="flex items-start">
162:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Untuk Keperluan :</span>
163:                   <div className="flex-1 border-b border-dotted border-gray-400 pb-0.5">
164:                     {pmt.keterangan || (
165:                       pmt.first_invoice_kode
166:                         ? `Pelunasan Faktur Pembelian: ${pmt.first_invoice_kode}${pmt.invoice_count > 1 ? ` (+${pmt.invoice_count - 1} faktur lainnya)` : ''}`
167:                         : 'Pelunasan Tagihan Pembelian (Hutang Usaha)'
168:                     )}
169:                   </div>
170:                 </div>
171: 
172:                 {/* Sumber Dana & Akun */}
173:                 <div className="flex items-start">
174:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Sumber Dana :</span>
175:                   <div className="flex-1 text-[11px] text-gray-700 flex flex-wrap gap-4">
176:                     <span>Metode: <strong className="font-semibold text-gray-900">{pmt.payment_method_label || pmt.payment_method_kode || 'Transfer'}</strong></span>
177:                     {pmt.bank_account_kode && <span>Akun/Bank: <strong className="font-mono text-gray-900">{pmt.bank_account_kode}</strong></span>}
178:                     {noRef && <span>No. Ref: <strong className="font-mono text-gray-900">{noRef}</strong></span>}
179:                   </div>
180:                 </div>
181:               </div>
182:             </div>
183: 
184:             {/* BAGIAN BAWAH: KOTAK NOMINAL & 3 KOLOM PARAF OTORISASI */}
185:             <div className="pt-4 border-t border-gray-200 mt-3">
186:               <div className="flex justify-between items-end">
187:                 {/* KOTAK NOMINAL ANGKA */}
188:                 <div className="inline-block border-2 border-gray-900 bg-gray-50 px-4 py-2 rounded">
189:                   <span className="text-[10px] text-gray-500 font-bold uppercase block">Jumlah Dibayar:</span>
190:                   <span className="text-lg md:text-xl font-mono font-black text-gray-900">
191:                     {formatRp(nominal)}
192:                   </span>
193:                 </div>
194: 
195:                 {/* 3 KOLOM PARAF OTORISASI */}
196:                 <div className="flex gap-6 text-center text-[11px]">
197:                   <div>
198:                     <p className="text-gray-500 mb-12">Dibuat Oleh,</p>
199:                     <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
200:                     <p className="font-semibold text-gray-800">Kasir / Keuangan</p>
201:                   </div>
202: 
203:                   <div>
204:                     <p className="text-gray-500 mb-12">Diperiksa Oleh,</p>
205:                     <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
206:                     <p className="font-semibold text-gray-800">Akuntansi</p>
207:                   </div>
208: 
209:                   <div>
210:                     <p className="text-gray-500 mb-12">
211:                       {companyKota}, {formatDate(pmt.tanggal)}<br />
212:                       Disetujui Oleh,
213:                     </p>
214:                     <div className="border-b border-gray-900 w-32 mx-auto mb-1"></div>
215:                     <p className="font-bold text-gray-900">Manajer / Pimpinan</p>
216:                   </div>
217:                 </div>
218:               </div>
219: 
220:               <div className="flex justify-between items-center text-[8px] text-gray-400 mt-4 pt-1 border-t border-gray-100">
221:                 <span>Voucher pengeluaran kas sah coffeecoGL ERP</span>
222:                 <span>Format A5 Landscape WYSIWYG</span>
223:               </div>
224:             </div>
225:           </div>
226:         </div>
227:       )}
228:     </Modal>
229:   );
230: }
```

---

## 3. `frontend-v2/src/pages/PurchasePaymentsPage.jsx` (Seluruh Rentang Berubah dengan Konteks Lengkap)

### Blok A: Baris 1–166 (Impor, State Filter & Kas Kecil, `load`, `loadHistory`, `useEffect`)

```jsx
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { CurrencyInput } from '../components/ui';
4: import { useState, useEffect, useCallback, useRef, useMemo } from 'react';
5: import { Card, DataTable, Button, Modal, SearchableSelect, KpiCard } from '../components/ui';
6: import { useToast } from '../context/ToastContext';
7: import {
8:   getPurchasePayments, createPurchasePayment, getPurchaseInvoices, getVendorDpBalance,
9:   voidPurchasePayment, getPurchaseSummary
10: } from '../api/purchase';
11: import { getPettyCashSummary } from '../api/petty_cash';
12: import { getBankAccounts } from '../api/bank';
13: import { getPaymentMethods } from '../api/settings';
14: import { getEmployees, getWorkers } from '../api/payroll';
15: import { getCoaList } from '../api/coa';
16: import { TX } from '../api/enums';
17: import PurchaseDisbursementPreviewModal from '../components/PurchaseDisbursementPreviewModal';
18: 
19: 
20: 
21: /* ==============================================================================
22:  * [CONSOLIDATED TO src/utils/format]
23:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
24:  * const formatRp = (val) =>
25:  *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
26:  * ============================================================================== */
27: 
28: /* ==============================================================================
29:  * [CONSOLIDATED TO src/utils/date]
30:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
31:  * const formatDate = (d) => {
32:  *   if (!d) return '-';
33:  *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
34:  * };
35:  * ============================================================================== */
36: 
37: const today = () => getLocalDateStr();
38: const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
39: 
40: export default function PurchasePaymentsPage() {
41:   const { toast } = useToast();
42:   const [rows, setRows]         = useState([]);
43:   const [invoices, setInvoices] = useState([]);
44:   const [accounts, setAccounts] = useState([]);
45:   const [methods, setMethods]   = useState([]);
46:   const [employees, setEmployees] = useState([]);
47:   const [workers, setWorkers]     = useState([]);
48:   const [cashAccounts, setCashAccounts] = useState([]);
49:   const [summary, setSummary]   = useState(null);
50:   const [loading, setLoading]   = useState(true);
51:   const [historyLoading, setHistoryLoading] = useState(true);
52:   const [voidLoading, setVoidLoading] = useState(null);
53:   const [disbursementPreviewOpen, setDisbursementPreviewOpen] = useState(false);
54:   const [selectedPaymentData, setSelectedPaymentData] = useState(null);
55: 
56: 
57:   // Tab, Filter, & Pagination ERP Navigation
58:   const [activeTab, setActiveTab] = useState('unpaid'); // 'unpaid' | 'history'
59:   const [unpaidSearch, setUnpaidSearch] = useState('');
60:   const [unpaidPage, setUnpaidPage] = useState(1);
61:   const [historyPeriode, setHistoryPeriode] = useState('');
62:   const [historyStatus, setHistoryStatus] = useState('');
63:   const [historySearch, setHistorySearch] = useState('');
64:   const [historyPage, setHistoryPage] = useState(1);
65:   const historyRequestSeq = useRef(0);
66:   const PAGE_SIZE = 12; // 10-15 baris agar memori ringan & responsif
67: 
68:   const [createOpen, setCreateOpen] = useState(false);
69:   const [saving, setSaving]         = useState(false);
70:   const [personType, setPersonType] = useState('KARYAWAN');
71:   const [dpBalance, setDpBalance]   = useState(null);
72:   const [loadingDp, setLoadingDp]   = useState(false);
73:   const [dpBalanceVendorKode, setDpBalanceVendorKode] = useState('');
74:   const [dpError, setDpError] = useState('');
75:   const dpRequestSeq = useRef(0);
76:   const [pettyCashPreview, setPettyCashPreview] = useState(null);
77:   const [loadingPettyCash, setLoadingPettyCash] = useState(false);
78:   const [pettyCashError, setPettyCashError] = useState('');
79:   const pettyCashRequestSeq = useRef(0);
80: 
81:   const [form, setForm] = useState({
82:     invoice_id: '',
83:     tanggal: today(),
84:     nominal: '',
85:     bank_account_kode: '',
86:     settlement_coa_kode: '',
87:     metode: '',
88:     employee_kode: '',
89:     worker_kode: '',
90:     no_referensi: '',
91:     keterangan: '',
92:   });
93: 
94:   const load = useCallback(() => {
95:     setLoading(true);
96:     Promise.all([
97:       getPurchaseInvoices({ status: TX.OUTSTANDING }), // Hanya ambil invoice yang belum lunas
98:       getBankAccounts(),
99:       getPaymentMethods(),
100:       getEmployees().catch(() => []),
101:       getWorkers().catch(() => []),
102:       getCoaList({ is_leaf: 1, is_active: 1 }).catch(() => []),
103:       getPurchaseSummary().catch(() => null)
104:     ])
105:       .then(([invs, accs, meths, emps, wrks, coas, sumData]) => {
106:         setInvoices(Array.isArray(invs) ? invs : (invs.data || []));
107:         setAccounts(Array.isArray(accs) ? accs : (accs.data || []));
108:         setMethods(Array.isArray(meths) ? meths : (meths.data || []));
109:         setEmployees(Array.isArray(emps) ? emps : (emps.data || []));
110:         setWorkers(Array.isArray(wrks) ? wrks : (wrks.data || []));
111:         if (sumData) setSummary(sumData);
112:         const coaArr = Array.isArray(coas) ? coas : (coas?.data || []);
113:         const cashOnly = coaArr.filter(c => c.anchor_1 === 'ROLE_CASH_PHYSICAL' || c.anchor_1 === 'ROLE_CASH');
114:         setCashAccounts(cashOnly);
115:       })
116:       .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
117:       .finally(() => setLoading(false));
118:   }, [toast]);
119: 
120:   const loadHistory = useCallback(() => {
121:     const requestId = ++historyRequestSeq.current;
122:     setHistoryLoading(true);
123:     const params = {};
124:     if (historyPeriode) params.periode = historyPeriode;
125:     if (historyStatus) params.status = historyStatus;
126:     return getPurchasePayments(params)
127:       .then((pays) => {
128:         if (requestId !== historyRequestSeq.current) return;
129:         setRows(Array.isArray(pays) ? pays : (pays?.data || []));
130:       })
131:       .catch((e) => {
132:         if (requestId !== historyRequestSeq.current) return;
133:         toast(e?.message || 'Gagal memuat riwayat pembayaran', 'error');
134:       })
135:       .finally(() => {
136:         if (requestId === historyRequestSeq.current) setHistoryLoading(false);
137:       });
138:   }, [historyPeriode, historyStatus, toast]);
139: 
140:   // Load additional partial invoices as well
141:   const loadInvoices = useCallback(() => {
142:      getPurchaseInvoices({ status: TX.PARTIAL }).then(partialInvs => {
143:          const partials = Array.isArray(partialInvs) ? partialInvs : (partialInvs.data || []);
144:          setInvoices(prev => {
145:            const existingIds = new Set(prev.map(i => String(i.kode || i.id)));
146:            const newItems = partials.filter(i => !existingIds.has(String(i.kode || i.id)));
147:            return [...prev, ...newItems];
148:          });
149:      }).catch(() => {});
150:   }, []);
151: 
152:   useEffect(() => {
153:     const timer = window.setTimeout(() => {
154:       load();
155:       loadInvoices();
156:     }, 0);
157:     return () => window.clearTimeout(timer);
158:   }, [load, loadInvoices]);
159: 
160:   useEffect(() => {
161:     const timer = window.setTimeout(() => {
162:       loadHistory();
163:     }, 0);
164:     return () => window.clearTimeout(timer);
165:   }, [loadHistory]);
```

### Blok B: Baris 182–255 (`openCreate`, `handleInvoiceChange`, `handleMethodChange`)

```jsx
182:   const openCreate = () => {
183:     dpRequestSeq.current += 1;
184:     pettyCashRequestSeq.current += 1;
185:     const initMetode = defaultMethodKode;
186:     setForm({
187:       invoice_id: '',
188:       tanggal: today(),
189:       nominal: '',
190:       bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
191:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
192:       metode: initMetode,
193:       employee_kode: '',
194:       worker_kode: '',
195:       no_referensi: '',
196:       keterangan: '',
197:     });
198:     setPersonType('KARYAWAN');
199:     setDpBalance(null);
200:     setDpBalanceVendorKode('');
201:     setDpError('');
202:     setLoadingDp(false);
203:     setPettyCashPreview(null);
204:     setPettyCashError('');
205:     setLoadingPettyCash(false);
206:     setCreateOpen(true);
207:   };
208: 
209:   const handleInvoiceChange = (invId) => {
210:     dpRequestSeq.current += 1;
211:     setDpBalance(null);
212:     setDpBalanceVendorKode('');
213:     setDpError('');
214:     setLoadingDp(false);
215:     const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(invId));
216:     setForm(p => ({
217:       ...p,
218:       invoice_id: invId,
219:       nominal: selectedInv ? String(selectedInv.sisa_hutang ?? 0) : ''
220:     }));
221:   };
222: 
223:   const handleMethodChange = (newMethod) => {
224:     dpRequestSeq.current += 1;
225:     pettyCashRequestSeq.current += 1;
226:     setDpBalance(null);
227:     setDpBalanceVendorKode('');
228:     setDpError('');
229:     setLoadingDp(false);
230:     setPettyCashPreview(null);
231:     setPettyCashError('');
232:     setLoadingPettyCash(false);
233:     setForm(p => {
234:       const next = { ...p, metode: newMethod };
235:       if (newMethod === 'POTONG_DP') {
236:         next.bank_account_kode = '';
237:         next.employee_kode = '';
238:         next.worker_kode = '';
239:         next.settlement_coa_kode = '';
240:       } else if (isCashMethod(newMethod)) {
241:         next.bank_account_kode = '';
242:         next.employee_kode = '';
243:         next.worker_kode = '';
244:         next.settlement_coa_kode = cashAccounts.length === 1 ? cashAccounts[0].kode : '';
245:       } else if (newMethod === 'KAS_KECIL') {
246:         next.bank_account_kode = '';
247:         next.settlement_coa_kode = '';
248:       } else {
249:         next.employee_kode = '';
250:         next.worker_kode = '';
251:         next.settlement_coa_kode = '';
252:       }
253:       return next;
254:     });
255:   };
```

### Blok C: Baris 317–369 (`useEffect` Pratinjau Saldo Kas Kecil)

```jsx
317:   // Petty Cash Holder Balance Preview (Informatif; validasi final oleh server)
318:   useEffect(() => {
319:     const requestId = ++pettyCashRequestSeq.current;
320:     let cancelled = false;
321: 
322:     const refreshPettyCashPreview = async () => {
323:       await Promise.resolve();
324:       if (cancelled || requestId !== pettyCashRequestSeq.current) return;
325: 
326:       setPettyCashPreview(null);
327:       setPettyCashError('');
328: 
329:       if (!createOpen || form.metode !== 'KAS_KECIL' || (!form.employee_kode && !form.worker_kode)) {
330:         setLoadingPettyCash(false);
331:         return;
332:       }
333: 
334:       const holderType = form.employee_kode ? 'EMPLOYEE' : 'WORKER';
335:       const holderKode = form.employee_kode || form.worker_kode;
336:       setLoadingPettyCash(true);
337:       try {
338:         const res = await getPettyCashSummary(form.tanggal ? { end_date: form.tanggal } : {});
339:         if (cancelled || requestId !== pettyCashRequestSeq.current) return;
340: 
341:         const list = Array.isArray(res) ? res : (res?.data || []);
342:         const matched = list.find((item) =>
343:           holderType === 'EMPLOYEE'
344:             ? item.employee_kode === holderKode
345:             : item.worker_kode === holderKode
346:         );
347:         if (matched) {
348:           setPettyCashPreview({
349:             sisa_saldo: Number(matched.sisa_saldo ?? 0),
350:             sisa_saldo_global: Number(matched.sisa_saldo_global ?? matched.sisa_saldo ?? 0),
351:           });
352:         } else {
353:           setPettyCashPreview({ sisa_saldo: 0, sisa_saldo_global: 0 });
354:         }
355:       } catch (error) {
356:         if (cancelled || requestId !== pettyCashRequestSeq.current) return;
357:         setPettyCashPreview(null);
358:         setPettyCashError(error?.message || 'Pratinjau saldo tidak tersedia');
359:       } finally {
360:         if (!cancelled && requestId === pettyCashRequestSeq.current) setLoadingPettyCash(false);
361:       }
362:     };
363: 
364:     refreshPettyCashPreview();
365: 
366:     return () => {
367:       cancelled = true;
368:     };
369:   }, [createOpen, form.metode, form.employee_kode, form.worker_kode, form.tanggal]);
```

### Blok D: Baris 475–565 (`handleSave` akhir, `handleVoid`, `handlePayInvoiceDirect`, `filteredHistory`, `pagedHistory`)

```jsx
475:       });
476:       toast('Pembayaran berhasil dicatat', 'success');
477:       setCreateOpen(false);
478:       load();
479:       loadInvoices();
480:       loadHistory();
481:     } catch (e) {
482:       toast(e?.message || 'Gagal menyimpan pembayaran', 'error');
483:     } finally {
484:       setSaving(false);
485:     }
486:   };
487: 
488:   const handleVoid = async (kode) => {
489:     if (!window.confirm(`Void pembayaran ${kode}? Jurnal dan alokasi pelunasan akan dibatalkan.`)) return;
490:     setVoidLoading(kode);
491:     try {
492:       await voidPurchasePayment(kode);
493:       toast('Pembayaran berhasil di-void', 'success');
494:       load();
495:       loadInvoices();
496:       loadHistory();
497:     } catch (e) {
498:       toast(e?.message || 'Gagal membatalkan pembayaran', 'error');
499:     } finally {
500:       setVoidLoading(null);
501:     }
502:   };
503: 
504:   const handlePayInvoiceDirect = (inv) => {
505:     dpRequestSeq.current += 1;
506:     pettyCashRequestSeq.current += 1;
507:     const sisa = inv.sisa_hutang != null ? inv.sisa_hutang : inv.total;
508:     const initMetode = defaultMethodKode;
509:     setForm({
510:       invoice_id: inv.kode || inv.no_invoice,
511:       tanggal: today(),
512:       nominal: String(sisa || ''),
513:       bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
514:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
515:       metode: initMetode,
516:       employee_kode: '',
517:       worker_kode: '',
518:       no_referensi: '',
519:       keterangan: `Pelunasan Faktur ${inv.kode || inv.no_invoice}`,
520:     });
521:     setPersonType('KARYAWAN');
522:     setDpBalance(null);
523:     setDpBalanceVendorKode('');
524:     setDpError('');
525:     setLoadingDp(false);
526:     setPettyCashPreview(null);
527:     setPettyCashError('');
528:     setLoadingPettyCash(false);
529:     setCreateOpen(true);
530:   };
531: 
532:   const filteredUnpaid = useMemo(() => {
533:     const q = unpaidSearch.toLowerCase().trim();
534:     return invoices.filter(inv => {
535:       if (!q) return true;
536:       const k = (inv.kode || inv.no_invoice || '').toLowerCase();
537:       const v = (inv.vendor_nama || inv.vendor_kode || '').toLowerCase();
538:       return k.includes(q) || v.includes(q);
539:     });
540:   }, [invoices, unpaidSearch]);
541: 
542:   const totalUnpaidPages = Math.max(1, Math.ceil(filteredUnpaid.length / PAGE_SIZE));
543:   const pagedUnpaid = useMemo(() => {
544:     const start = (unpaidPage - 1) * PAGE_SIZE;
545:     return filteredUnpaid.slice(start, start + PAGE_SIZE);
546:   }, [filteredUnpaid, unpaidPage]);
547: 
548:   const filteredHistory = useMemo(() => {
549:     const q = historySearch.toLowerCase().trim();
550:     if (!q) return rows;
551:     return rows.filter(r => {
552:       const k = (r.kode || '').toLowerCase();
553:       const vn = (r.vendor_nama || '').toLowerCase();
554:       const vk = (r.vendor_kode || '').toLowerCase();
555:       const inv = (r.first_invoice_kode || '').toLowerCase();
556:       const ref = (r.no_ref_eksternal || '').toLowerCase();
557:       return k.includes(q) || vn.includes(q) || vk.includes(q) || inv.includes(q) || ref.includes(q);
558:     });
559:   }, [rows, historySearch]);
560: 
561:   const totalHistoryPages = Math.max(1, Math.ceil(filteredHistory.length / PAGE_SIZE));
562:   const pagedHistory = useMemo(() => {
563:     const start = (historyPage - 1) * PAGE_SIZE;
564:     return filteredHistory.slice(start, start + PAGE_SIZE);
565:   }, [filteredHistory, historyPage]);
```

### Blok E: Baris 619–669 (`columns` Riwayat Pembayaran)

```jsx
619:   const columns = [
620:     { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => formatDate(v) },
621:     {
622:       key: 'kode', label: 'No Dokumen', width: '170px',
623:       render: (v, row) => (
624:         <div>
625:           <div className="font-mono-num text-xs">{v}</div>
626:           {row.no_ref_eksternal && (
627:             <div className="font-mono-num text-[11px] text-[var(--color-muted)]">Ref: {row.no_ref_eksternal}</div>
628:           )}
629:         </div>
630:       )
631:     },
632:     {
633:       key: 'first_invoice_kode', label: 'Alokasi Faktur', width: '150px',
634:       render: (v, row) => <span className="font-mono-num text-xs">{v ? `${v}${row.invoice_count > 1 ? ` +${row.invoice_count - 1}` : ''}` : '-'}</span>
635:     },
636:     { key: 'vendor_nama', label: 'Vendor' },
637:     { key: 'nominal_total', label: 'Nominal', width: '140px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-green-dark)]">{formatRp(v)}</span> },
638:     { key: 'payment_method_label', label: 'Metode', width: '120px' },
639:     {
640:       key: 'status', label: 'Status', width: '90px',
641:       render: (v) => (
642:         <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
643:           v === TX.POSTED ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' :
644:           v === TX.VOID ? 'bg-[var(--color-border)] text-[var(--color-muted)]' :
645:           'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]'
646:         }`}>
647:           {v}
648:         </span>
649:       )
650:     },
651:     {
652:       key: '_actions', label: '', width: '180px',
653:       render: (_, row) => (
654:         <div className="flex gap-1">
655:           <Button
656:             size="sm"
657:             variant="ghost"
658:             onClick={() => { setSelectedPaymentData(row); setDisbursementPreviewOpen(true); }}
659:             title="Pratinjau & Cetak Bukti Kas Keluar (A5 Landscape)"
660:           >
661:             💸 BKK (A5)
662:           </Button>
663:           {row.status === TX.POSTED && (
664:             <Button size="sm" variant="danger" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}>Void</Button>
665:           )}
666:         </div>
667:       ),
668:     },
669:   ];
```

### Blok F: Baris 721–844 (Tab Riwayat, Toolbar Filter, Tabel & Paginasi)

```jsx
721:           <button
722:             type="button"
723:             className={`px-4 py-2 text-sm font-semibold rounded-lg transition-colors flex items-center gap-2 ${
724:               activeTab === 'history'
725:                 ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] shadow-xs'
726:                 : 'text-[var(--color-muted)] hover:bg-[var(--color-bg-hover)]'
727:             }`}
728:             onClick={() => { setActiveTab('history'); setHistoryPage(1); }}
729:           >
730:             <span>Riwayat Pembayaran</span>
731:             <span className="px-2 py-0.5 rounded-full text-xs font-mono-num font-bold bg-[var(--color-card)] text-[var(--color-fg)] border border-[var(--color-border)]">
732:               {filteredHistory.length}
733:             </span>
734:           </button>
735:         </div>
736: 
737:         {activeTab === 'unpaid' ? (
738:           <div className="flex items-center gap-2">
739:             <input
740:               type="text"
741:               placeholder="Cari no faktur / vendor..."
742:               className="px-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] w-full sm:w-64"
743:               value={unpaidSearch}
744:               onChange={(e) => { setUnpaidSearch(e.target.value); setUnpaidPage(1); }}
745:             />
746:           </div>
747:         ) : (
748:           <div className="flex flex-wrap items-center gap-2">
749:             <div className="flex items-center gap-1.5">
750:               <input
751:                 type="month"
752:                 aria-label="Filter Periode Riwayat"
753:                 title="Periode bulan (kosong = 30 Hari Terakhir)"
754:                 className="px-2.5 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
755:                 value={historyPeriode}
756:                 onChange={(e) => { setHistoryPeriode(e.target.value); setHistoryPage(1); }}
757:               />
758:               {historyPeriode ? (
759:                 <button
760:                   type="button"
761:                   onClick={() => { setHistoryPeriode(''); setHistoryPage(1); }}
762:                   className="px-2 py-1.5 text-xs rounded-md border border-[var(--color-border)] bg-[var(--color-card)] text-[var(--color-muted)] hover:text-[var(--color-fg)]"
763:                   title="Kembali ke 30 Hari Terakhir"
764:                 >
765:                   30 Hari Terakhir
766:                 </button>
767:               ) : (
768:                 <span className="text-[11px] text-[var(--color-muted)] px-1">30 Hari Terakhir</span>
769:               )}
770:             </div>
771:             <select
772:               aria-label="Filter Status Riwayat"
773:               className="px-2.5 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)]"
774:               value={historyStatus}
775:               onChange={(e) => { setHistoryStatus(e.target.value); setHistoryPage(1); }}
776:             >
777:               <option value="">Semua Status</option>
778:               <option value={TX.POSTED}>{TX.POSTED}</option>
779:               <option value={TX.VOID}>{TX.VOID}</option>
780:             </select>
781:             <input
782:               type="text"
783:               placeholder="Cari no dokumen / faktur / vendor / no ref..."
784:               className="px-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] w-full sm:w-64"
785:               value={historySearch}
786:               onChange={(e) => { setHistorySearch(e.target.value); setHistoryPage(1); }}
787:             />
788:           </div>
789:         )}
790:       </div>
791: 
792:       <Card padding="sm">
793:         {activeTab === 'unpaid' ? (
794:           <>
795:             <DataTable
796:               columns={unpaidColumns}
797:               data={pagedUnpaid}
798:               loading={loading}
799:               emptyText={unpaidSearch ? 'Tidak ada tagihan yang cocok dengan pencarian.' : 'Semua tagihan pembelian telah lunas (bersih).'}
800:             />
801:             {filteredUnpaid.length > 0 && (
802:               <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
803:                 <div>
804:                   Menampilkan {((unpaidPage - 1) * PAGE_SIZE) + 1} - {Math.min(unpaidPage * PAGE_SIZE, filteredUnpaid.length)} dari {filteredUnpaid.length} tagihan belum lunas
805:                 </div>
806:                 <div className="flex items-center gap-2">
807:                   <Button size="sm" variant="secondary" disabled={unpaidPage <= 1} onClick={() => setUnpaidPage(p => Math.max(1, p - 1))}>
808:                     Sebelumnya
809:                   </Button>
810:                   <span className="font-mono-num font-medium px-2">Halaman {unpaidPage} dari {totalUnpaidPages}</span>
811:                   <Button size="sm" variant="secondary" disabled={unpaidPage >= totalUnpaidPages} onClick={() => setUnpaidPage(p => Math.min(totalUnpaidPages, p + 1))}>
812:                     Berikutnya
813:                   </Button>
814:                 </div>
815:               </div>
816:             )}
817:           </>
818:         ) : (
819:           <>
820:             <DataTable
821:               columns={columns}
822:               data={pagedHistory}
823:               loading={historyLoading}
824:               emptyText={(historyPeriode || historyStatus || historySearch) ? 'Tidak ada riwayat pembayaran yang cocok dengan filter.' : 'Belum ada transaksi pembayaran.'}
825:             />
826:             {filteredHistory.length > 0 && (
827:               <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
828:                 <div>
829:                   Menampilkan {((historyPage - 1) * PAGE_SIZE) + 1} - {Math.min(historyPage * PAGE_SIZE, filteredHistory.length)} dari {filteredHistory.length} pembayaran
830:                 </div>
831:                 <div className="flex items-center gap-2">
832:                   <Button size="sm" variant="secondary" disabled={historyPage <= 1} onClick={() => setHistoryPage(p => Math.max(1, p - 1))}>
833:                     Sebelumnya
834:                   </Button>
835:                   <span className="font-mono-num font-medium px-2">Halaman {historyPage} dari {totalHistoryPages}</span>
836:                   <Button size="sm" variant="secondary" disabled={historyPage >= totalHistoryPages} onClick={() => setHistoryPage(p => Math.min(totalHistoryPages, p + 1))}>
837:                     Berikutnya
838:                   </Button>
839:                 </div>
840:               </div>
841:             )}
842:           </>
843:         )}
844:       </Card>
```

### Blok G: Baris 1045–1181 (Blok `KAS_KECIL` dengan Pratinjau Saldo & `<PurchaseDisbursementPreviewModal />`)

```jsx
1045:             {/* Person Selection for KAS_KECIL */}
1046:             {form.metode === 'KAS_KECIL' && (
1047:               <div className="col-span-2 space-y-2 p-3 bg-[var(--color-bg-secondary,#f8fafc)] rounded-md border border-[var(--color-border)]">
1048:                 <label className="block text-xs font-semibold text-[var(--color-text)]">Pemegang Kas Kecil *</label>
1049:                 <div className="flex gap-4 items-center">
1050:                   <label className="flex items-center gap-1.5 text-xs cursor-pointer">
1051:                     <input
1052:                       type="radio"
1053:                       name="person_type"
1054:                       checked={personType === 'KARYAWAN'}
1055:                       onChange={() => {
1056:                         pettyCashRequestSeq.current += 1;
1057:                         setPersonType('KARYAWAN');
1058:                         setPettyCashPreview(null);
1059:                         setPettyCashError('');
1060:                         setLoadingPettyCash(false);
1061:                         setForm(p => ({ ...p, employee_kode: '', worker_kode: '' }));
1062:                       }}
1063:                     />
1064:                     <span>Karyawan</span>
1065:                   </label>
1066:                   <label className="flex items-center gap-1.5 text-xs cursor-pointer">
1067:                     <input
1068:                       type="radio"
1069:                       name="person_type"
1070:                       checked={personType === 'TUKANG'}
1071:                       onChange={() => {
1072:                         pettyCashRequestSeq.current += 1;
1073:                         setPersonType('TUKANG');
1074:                         setPettyCashPreview(null);
1075:                         setPettyCashError('');
1076:                         setLoadingPettyCash(false);
1077:                         setForm(p => ({ ...p, employee_kode: '', worker_kode: '' }));
1078:                       }}
1079:                     />
1080:                     <span>Tukang</span>
1081:                   </label>
1082:                 </div>
1083:                 <div>
1084:                   {personType === 'KARYAWAN' ? (
1085:                     <SearchableSelect
1086:                       options={employeeOptions}
1087:                       value={form.employee_kode}
1088:                       onChange={(val) => {
1089:                         pettyCashRequestSeq.current += 1;
1090:                         setPettyCashPreview(null);
1091:                         setPettyCashError('');
1092:                         setForm(p => ({ ...p, employee_kode: val, worker_kode: '' }));
1093:                       }}
1094:                       placeholder="-- Pilih Karyawan Pemegang KK --"
1095:                     />
1096:                   ) : (
1097:                     <SearchableSelect
1098:                       options={workerOptions}
1099:                       value={form.worker_kode}
1100:                       onChange={(val) => {
1101:                         pettyCashRequestSeq.current += 1;
1102:                         setPettyCashPreview(null);
1103:                         setPettyCashError('');
1104:                         setForm(p => ({ ...p, worker_kode: val, employee_kode: '' }));
1105:                       }}
1106:                       placeholder="-- Pilih Tukang Pemegang KK --"
1107:                     />
1108:                   )}
1109:                 </div>
1110: 
1111:                 {(form.employee_kode || form.worker_kode) && (
1112:                   <div className="space-y-2 pt-1">
1113:                     {loadingPettyCash ? (
1114:                       <div className="p-2.5 rounded-md text-xs bg-blue-50 text-blue-800 border border-blue-200">
1115:                         Memeriksa saldo kas kecil...
1116:                       </div>
1117:                     ) : pettyCashError ? (
1118:                       <div
1119:                         className="p-2.5 rounded-md text-xs bg-[var(--color-bg)] text-[var(--color-muted)] border border-[var(--color-border)]"
1120:                         title={pettyCashError}
1121:                       >
1122:                         Pratinjau saldo tidak tersedia
1123:                       </div>
1124:                     ) : pettyCashPreview !== null && (
1125:                       <>
1126:                         <div className={`p-2.5 rounded-md text-xs border ${
1127:                           pettyCashPreview.sisa_saldo > 0
1128:                             ? 'bg-blue-50 text-blue-800 border-blue-200'
1129:                             : 'bg-amber-50 text-amber-800 border-amber-200'
1130:                         }`}>
1131:                           <div className="flex items-center justify-between gap-2">
1132:                             <span className="font-semibold">
1133:                               Pratinjau Saldo Kas Kecil{form.tanggal ? ` (per ${formatDate(form.tanggal)})` : ''}:
1134:                             </span>
1135:                             <span className="font-mono-num font-bold text-sm">
1136:                               {formatRp(pettyCashPreview.sisa_saldo)}
1137:                             </span>
1138:                           </div>
1139:                           {pettyCashPreview.sisa_saldo_global !== pettyCashPreview.sisa_saldo && (
1140:                             <div className="flex items-center justify-between gap-2 mt-1 text-[11px]">
1141:                               <span>Saldo global (semua tanggal):</span>
1142:                               <span className="font-mono-num font-semibold">
1143:                                 {formatRp(pettyCashPreview.sisa_saldo_global)}
1144:                               </span>
1145:                             </div>
1146:                           )}
1147:                           <p className="text-[11px] opacity-80 mt-1">
1148:                             Angka merupakan pratinjau informatif; validasi final tetap dilakukan server saat posting.
1149:                           </p>
1150:                         </div>
1151:                         {curNominal > pettyCashPreview.sisa_saldo && (
1152:                           <div className="p-2 rounded-md text-[11px] bg-amber-50 text-amber-900 border border-amber-300 font-medium">
1153:                             ⚠️ Nominal pembayaran ({formatRp(curNominal)}) melebihi pratinjau saldo kas kecil ({formatRp(pettyCashPreview.sisa_saldo)}). Validasi final tetap dilakukan server saat posting.
1154:                           </div>
1155:                         )}
1156:                       </>
1157:                     )}
1158:                   </div>
1159:                 )}
1160:               </div>
1161:             )}
1162:           </div>
1163:           <div>
1164:             <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan</label>
1165:             <input type="text" className={inputClass} value={form.keterangan} onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))} />
1166:           </div>
1167:         </div>
1168:         </fieldset>
1169:       </Modal>
1170: 
1171:       {/* Modal Pratinjau Bukti Kas/Bank Keluar (A5 Landscape WYSIWYG) */}
1172:       <PurchaseDisbursementPreviewModal
1173:         isOpen={disbursementPreviewOpen}
1174:         onClose={() => setDisbursementPreviewOpen(false)}
1175:         paymentData={selectedPaymentData}
1176:         onPrinted={loadHistory}
1177:       />
1178:     </div>
1179: 
1180:   );
1181: }
```
