# Lampiran Frontend, Status FROZEN, & Peta Pemanggil — Observasi UI-2A

Seluruh kutipan di bawah ini diambil verbatim langsung dari kode sumber aktif dengan nomor baris eksak dan tanpa pemotongan `...`.

---

## 1. Bukti `00_SYSTEMATRIBUT\frozen_list.txt` & Atribut OS `IsReadOnly`

### A. `00_SYSTEMATRIBUT\frozen_list.txt` (baris 1–94 utuh)

```text
1: # PROTOKOL OTORISASI FROZEN: 
2: # Jika agen menemukan status frozen pada file di daftar ini, dan ada detail yang harus diperbaiki/refactor,
3: # AGEN DILARANG MENGABAIKAN ATAU SKIP. Agen WAJIB melaporkan detail cacat tersebut 
4: # dan MEMINTA OTORISASI dari pengguna (user) terlebih dahulu sebelum memodifikasinya.
5: # File yang masuk daftar ini dikunci oleh OS (attrib +r).
6: core\numbering.py
7: migrations\runner.py
8: frontend-v2\src\pages\WorkersPage.jsx
9: frontend-v2\src\pages\LaborGroupsPage.jsx
10: frontend-v2\src\pages\EmployeesPage.jsx
11: payroll\routes\payroll_api_router.py
12: payroll\repositories\employee_repo.py
13: payroll\repositories\worker_repo.py
14: payroll\repositories\group_repo.py
15: payroll\repositories\member_repo.py
16: frontend-v2\src\pages\VendorsPage.jsx
17: frontend-v2\src\pages\ClientsProjectsPage.jsx
18: routes\partner_api.py
19: routes\project_api.py
20: payroll\core\tax_calculator.py
21: payroll\services\upah_service.py
22: frontend-v2\src\pages\UpahLapanganPage.jsx
23: routes\inventory_api.py
24: frontend-v2\src\pages\InventoryItemsPage.jsx
25: banking\models.py
26: banking\repositories\account_repo.py
27: banking\repositories\statement_repo.py
28: frontend-v2\src\pages\GajiMingguanPage.jsx
29: payroll\services\gaji_mingguan_service.py
30: payroll\services\gaji_service.py
31: routes\tax_api.py
32: routes\coa_api.py
33: frontend-v2\src\pages\BankAccountsPage.jsx
34: frontend-v2\src\pages\TutupBukuPage.jsx
35: frontend-v2\src\pages\InventoryCategoriesPage.jsx
36: frontend-v2\src\pages\InventoryMovementsPage.jsx
37: frontend-v2\src\pages\InventoryStocktakePage.jsx
38: core\tax_helper.py
39: routes\sales_api.py
40: routes\purchase_api.py
41: routes\fixed_asset_api.py
42: routes\reports_api.py
43: gl_engine\reports.py
44: routes\period_routes.py
45: payroll\domain\bpjs_calculator.py
46: payroll\domain\pph21_calculator.py
47: payroll\domain\payroll_orchestrator.py
48: payroll\repositories\statutory_repo.py
49: frontend-v2\src\api\payroll.js
50: frontend-v2\src\pages\BankStatementsPage.jsx
51: frontend-v2\src\api\enums.js
52: frontend-v2\src\pages\KasKecilPage.jsx
53: frontend-v2\src\pages\KasKeluarPage.jsx
54: frontend-v2\src\pages\KasMasukPage.jsx
55: frontend-v2\src\pages\AsetDaftarPage.jsx
56: frontend-v2\src\pages\GajiKantorPage.jsx
57: frontend-v2\src\pages\DasarPajakPage.jsx
58: rab\repositories.py
59: rab\routes.py
60: banking\routes\bank_api_router.py
61: frontend-v2\src\api\bank.js
62: frontend-v2\src\components\BankExportPanel.jsx
63: routes\petty_cash_api.py
64: frontend-v2\src\api\purchase.js
65: frontend-v2\src\pages\SalesInvoicesPage.jsx
66: frontend-v2\src\api\inventory.js
67: frontend-v2\src\pages\BankReconciliationPage.jsx
68: frontend-v2\src\api\bank_reconciliation.js
69: payroll\routes\pdf_api_router.py
70: frontend-v2\src\pages\PayrollPaymentsPage.jsx
71: version.json
72: core\version.py
73: frontend-v2\src\pages\PurchaseInvoicesPage.jsx
74: core\models.py
75: routes\journal_api.py
76: routes\bank_account_api.py
77: routes\dashboard_api.py
78: routes\branches_api.py
79: routes\settings_api.py
80: payroll\repositories\report_repo.py
81: routes\report_pdf_api.py
82: frontend-v2\src\pages\SalesPaymentsPage.jsx
83: frontend-v2\src\pages\JournalPage.jsx
84: routes\purchase_report_api.py
85: routes\purchase_order_api.py
86: routes\saldo_awal_api.py
87: core\po_match_service.py
88: routes\project_profitability_api.py
89: frontend-v2\src\api\petty_cash.js
90: frontend-v2\src\pages\KasKecilLaporanPage.jsx
91: frontend-v2\src\pages\DpPositionReportPage.jsx
92: frontend-v2\src\services\MutationRepository.js
93: frontend-v2\src\services\MutationEngine.js
94: frontend-v2\src\components\SyncQueueModal.jsx
```

### B. Output Mentah Pemeriksaan `IsReadOnly` (PowerShell `Get-Item`)

```text
PurchasePaymentsPage.jsx                 IsReadOnly=False
PurchaseDisbursementPreviewModal.jsx     IsReadOnly=False
purchase.js                              IsReadOnly=False
petty_cash.js                            IsReadOnly=False
enums.js                                 IsReadOnly=False
PurchaseVoucherPreviewModal.jsx          IsReadOnly=False
SalesReceiptPreviewModal.jsx             IsReadOnly=False
purchase_api.py                          IsReadOnly=False
petty_cash_api.py                        IsReadOnly=False
report_pdf_api.py                        IsReadOnly=False
__init__.py                              IsReadOnly=False
runner.py                                IsReadOnly=True
```

---

## 2. Hasil Pencarian Pemanggil (`Select-String` pada `frontend-v2/src/`)

Query:

```powershell
Select-String -Path "frontend-v2\src\**\*.js","frontend-v2\src\**\*.jsx" -Pattern "PurchaseVoucherPreviewModal|SalesReceiptPreviewModal|getPettyCashSummary|getPurchasePayments|printPurchaseInvoiceVoucher|printSalesReceipt|PurchaseDisbursementPreviewModal|printPurchasePaymentDisbursement|previewPurchasePaymentDisbursement"
```

Output mentah:

```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\petty_cash.js:10: export const getPettyCashSummary = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:33: export const printPurchaseInvoiceVoucher = (kode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:59: export const getPurchasePayments  = (params = {}) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:65: export const previewPurchasePaymentDisbursement = (kode) => downloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:71: export const printPurchasePaymentDisbursement = (kode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:131: export const printSalesReceipt = (kode) => postDownloadFile(
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseDisbursementPreviewModal.jsx:7: export default function PurchaseDisbursementPreviewModal({
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:7: export default function PurchaseVoucherPreviewModal({
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SalesReceiptPreviewModal.jsx:6: import { printSalesReceipt, previewSalesReceipt } from '../api/purchase';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SalesReceiptPreviewModal.jsx:8: export default function SalesReceiptPreviewModal({
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SalesReceiptPreviewModal.jsx:38: await printSalesReceipt(paymentData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:10: getPettyCashSummary, getEntityLedger, createPettyCash, updatePettyCash,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:167: getPettyCashSummary({})
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:175: getPettyCashSummary(params)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:217: getPettyCashSummary({}).then(r => setUpToDateHolders(r.data || r)).catch(console.error);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKecilPage.jsx:226: getPettyCashSummary({}).then(r => setUpToDateHolders(r.data || r)).catch(console.error);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:13: printPurchaseInvoiceVoucher, getTaxRates,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:26: import PurchaseVoucherPreviewModal from '../components/PurchaseVoucherPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:243: await printPurchaseInvoiceVoucher(detailData.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1022: <PurchaseVoucherPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:8: getPurchasePayments, createPurchasePayment, getPurchaseInvoices, getVendorDpBalance,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:9: previewPurchasePaymentDisbursement, printPurchasePaymentDisbursement, voidPurchasePayment,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:17: import PurchaseDisbursementPreviewModal from '../components/PurchaseDisbursementPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:89: getPurchasePayments(),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:395: if (kind === 'preview') await previewPurchasePaymentDisbursement(row.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:396: else await printPurchasePaymentDisbursement(row.kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:947: <PurchaseDisbursementPreviewModal
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:9: getSalesPayments, createSalesPayment, voidSalesPayment, getSalesInvoices, previewSalesReceipt, printSalesReceipt
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:18: import SalesReceiptPreviewModal from '../components/SalesReceiptPreviewModal';
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:276: if (official) await printSalesReceipt(kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\SalesPaymentsPage.jsx:909: <SalesReceiptPreviewModal
```

---

## 3. `frontend-v2/src/pages/PurchasePaymentsPage.jsx` (TERBUKA — Utuh Baris 1–955)

### Bagian 1: Baris 1–500

```jsx
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { CurrencyInput } from '../components/ui';
4: import { useState, useEffect, useCallback, useRef, useMemo } from 'react';
5: import { Card, DataTable, Button, Modal, SearchableSelect, KpiCard } from '../components/ui';
6: import { useToast } from '../context/ToastContext';
7: import {
8:   getPurchasePayments, createPurchasePayment, getPurchaseInvoices, getVendorDpBalance,
9:   previewPurchasePaymentDisbursement, printPurchasePaymentDisbursement, voidPurchasePayment,
10:   getPurchaseSummary
11: } from '../api/purchase';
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
51:   const [documentAction, setDocumentAction] = useState('');
52:   const [voidLoading, setVoidLoading] = useState(null);
53:   const [disbursementPreviewOpen, setDisbursementPreviewOpen] = useState(false);
54:   const [selectedPaymentData, setSelectedPaymentData] = useState(null);
55: 
56: 
57:   // Tab, Filter, & Pagination ERP Navigation
58:   const [activeTab, setActiveTab] = useState('unpaid'); // 'unpaid' | 'history'
59:   const [unpaidSearch, setUnpaidSearch] = useState('');
60:   const [unpaidPage, setUnpaidPage] = useState(1);
61:   const [historyPage, setHistoryPage] = useState(1);
62:   const PAGE_SIZE = 12; // 10-15 baris agar memori ringan & responsif
63: 
64:   const [createOpen, setCreateOpen] = useState(false);
65:   const [saving, setSaving]         = useState(false);
66:   const [personType, setPersonType] = useState('KARYAWAN');
67:   const [dpBalance, setDpBalance]   = useState(null);
68:   const [loadingDp, setLoadingDp]   = useState(false);
69:   const [dpBalanceVendorKode, setDpBalanceVendorKode] = useState('');
70:   const [dpError, setDpError] = useState('');
71:   const dpRequestSeq = useRef(0);
72: 
73:   const [form, setForm] = useState({
74:     invoice_id: '',
75:     tanggal: today(),
76:     nominal: '',
77:     bank_account_kode: '',
78:     settlement_coa_kode: '',
79:     metode: '',
80:     employee_kode: '',
81:     worker_kode: '',
82:     no_referensi: '',
83:     keterangan: '',
84:   });
85: 
86:   const load = useCallback(() => {
87:     setLoading(true);
88:     Promise.all([
89:       getPurchasePayments(),
90:       getPurchaseInvoices({ status: TX.OUTSTANDING }), // Hanya ambil invoice yang belum lunas
91:       getBankAccounts(),
92:       getPaymentMethods(),
93:       getEmployees().catch(() => []),
94:       getWorkers().catch(() => []),
95:       getCoaList({ is_leaf: 1, is_active: 1 }).catch(() => []),
96:       getPurchaseSummary().catch(() => null)
97:     ])
98:       .then(([pays, invs, accs, meths, emps, wrks, coas, sumData]) => {
99:         setRows(Array.isArray(pays) ? pays : (pays.data || []));
100:         setInvoices(Array.isArray(invs) ? invs : (invs.data || []));
101:         setAccounts(Array.isArray(accs) ? accs : (accs.data || []));
102:         setMethods(Array.isArray(meths) ? meths : (meths.data || []));
103:         setEmployees(Array.isArray(emps) ? emps : (emps.data || []));
104:         setWorkers(Array.isArray(wrks) ? wrks : (wrks.data || []));
105:         if (sumData) setSummary(sumData);
106:         const coaArr = Array.isArray(coas) ? coas : (coas?.data || []);
107:         const cashOnly = coaArr.filter(c => c.anchor_1 === 'ROLE_CASH_PHYSICAL' || c.anchor_1 === 'ROLE_CASH');
108:         setCashAccounts(cashOnly);
109:       })
110:       .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
111:       .finally(() => setLoading(false));
112:   }, [toast]);
113: 
114:   // Load additional partial invoices as well
115:   const loadInvoices = useCallback(() => {
116:      getPurchaseInvoices({ status: TX.PARTIAL }).then(partialInvs => {
117:          const partials = Array.isArray(partialInvs) ? partialInvs : (partialInvs.data || []);
118:          setInvoices(prev => {
119:            const existingIds = new Set(prev.map(i => String(i.kode || i.id)));
120:            const newItems = partials.filter(i => !existingIds.has(String(i.kode || i.id)));
121:            return [...prev, ...newItems];
122:          });
123:      }).catch(() => {});
124:   }, []);
125: 
126:   useEffect(() => {
127:     const timer = window.setTimeout(() => {
128:       load();
129:       loadInvoices();
130:     }, 0);
131:     return () => window.clearTimeout(timer);
132:   }, [load, loadInvoices]);
133: 
134:   const allMethods = useMemo(() => {
135:     return (methods || []).filter(m => Number(m.is_active ?? 1) === 1);
136:   }, [methods]);
137: 
138:   const defaultMethodKode = useMemo(() => {
139:     return (allMethods.find(m => m.kode === 'TRANSFER') || allMethods[0])?.kode || '';
140:   }, [allMethods]);
141: 
142:   const isCashMethod = useCallback((kode) => {
143:     if (!kode) return false;
144:     if (kode === 'TRANSFER' || kode === 'POTONG_DP' || kode === 'KAS_KECIL' || kode === 'CASH_BANK') return false;
145:     const found = allMethods.find(m => m.kode === kode);
146:     return found ? Number(found.is_non_cash || 0) === 0 : kode === 'TUNAI';
147:   }, [allMethods]);
148: 
149:   const openCreate = () => {
150:     dpRequestSeq.current += 1;
151:     const initMetode = defaultMethodKode;
152:     setForm({
153:       invoice_id: '',
154:       tanggal: today(),
155:       nominal: '',
156:       bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
157:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
158:       metode: initMetode,
159:       employee_kode: '',
160:       worker_kode: '',
161:       no_referensi: '',
162:       keterangan: '',
163:     });
164:     setPersonType('KARYAWAN');
165:     setDpBalance(null);
166:     setDpBalanceVendorKode('');
167:     setDpError('');
168:     setLoadingDp(false);
169:     setCreateOpen(true);
170:   };
171: 
172:   const handleInvoiceChange = (invId) => {
173:     dpRequestSeq.current += 1;
174:     setDpBalance(null);
175:     setDpBalanceVendorKode('');
176:     setDpError('');
177:     setLoadingDp(false);
178:     const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(invId));
179:     setForm(p => ({
180:       ...p,
181:       invoice_id: invId,
182:       nominal: selectedInv ? String(selectedInv.sisa_hutang ?? 0) : ''
183:     }));
184:   };
185: 
186:   const handleMethodChange = (newMethod) => {
187:     dpRequestSeq.current += 1;
188:     setDpBalance(null);
189:     setDpBalanceVendorKode('');
190:     setDpError('');
191:     setLoadingDp(false);
192:     setForm(p => {
193:       const next = { ...p, metode: newMethod };
194:       if (newMethod === 'POTONG_DP') {
195:         next.bank_account_kode = '';
196:         next.employee_kode = '';
197:         next.worker_kode = '';
198:         next.settlement_coa_kode = '';
199:       } else if (isCashMethod(newMethod)) {
200:         next.bank_account_kode = '';
201:         next.employee_kode = '';
202:         next.worker_kode = '';
203:         next.settlement_coa_kode = cashAccounts.length === 1 ? cashAccounts[0].kode : '';
204:       } else if (newMethod === 'KAS_KECIL') {
205:         next.bank_account_kode = '';
206:         next.settlement_coa_kode = '';
207:       } else {
208:         next.employee_kode = '';
209:         next.worker_kode = '';
210:         next.settlement_coa_kode = '';
211:       }
212:       return next;
213:     });
214:   };
215: 
216:   // DP Balance Auto-fetch & Allocation Cap
217:   useEffect(() => {
218:     const requestId = ++dpRequestSeq.current;
219:     let cancelled = false;
220: 
221:     const refreshDpBalance = async () => {
222:       // Keep state transitions outside the synchronous effect body.
223:       await Promise.resolve();
224:       if (cancelled || requestId !== dpRequestSeq.current) return;
225: 
226:       setDpBalance(null);
227:       setDpBalanceVendorKode('');
228:       setDpError('');
229: 
230:       if (form.metode !== 'POTONG_DP' || !form.invoice_id) {
231:         setLoadingDp(false);
232:         return;
233:       }
234: 
235:       const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
236:       if (!selectedInv?.vendor_kode) {
237:         setLoadingDp(false);
238:         setDpError('Invoice tidak memiliki kode vendor yang valid');
239:         return;
240:       }
241: 
242:       const requestedVendorKode = selectedInv.vendor_kode;
243:       setLoadingDp(true);
244:       try {
245:         const res = await getVendorDpBalance(requestedVendorKode);
246:         if (cancelled || requestId !== dpRequestSeq.current) return;
247:         if (res?.vendor_kode && res.vendor_kode !== requestedVendorKode) {
248:           throw new Error('Respons saldo DP tidak sesuai dengan vendor yang dipilih');
249:         }
250: 
251:         const bal = res?.saldo !== undefined ? res.saldo : (res?.saldo_sen !== undefined ? res.saldo_sen / 100 : 0);
252:         setDpBalance(bal);
253:         setDpBalanceVendorKode(requestedVendorKode);
254:         const maxAlloc = Math.min(selectedInv.sisa_hutang ?? 0, bal);
255:         setForm(p => ({
256:           ...p,
257:           nominal: maxAlloc > 0 ? String(maxAlloc) : '0'
258:         }));
259:       } catch (error) {
260:         if (cancelled || requestId !== dpRequestSeq.current) return;
261:         setDpBalance(null);
262:         setDpBalanceVendorKode('');
263:         setDpError(error?.message || 'Gagal memeriksa saldo Uang Muka vendor');
264:       } finally {
265:         if (!cancelled && requestId === dpRequestSeq.current) setLoadingDp(false);
266:       }
267:     };
268: 
269:     refreshDpBalance();
270: 
271:     return () => {
272:       cancelled = true;
273:     };
274:   }, [form.metode, form.invoice_id, invoices]);
275: 
276:   const invoiceOptions = invoices.map(inv => ({
277:     value: String(inv.kode || inv.id),
278:     label: `${inv.kode || inv.no_invoice || `Inv [${inv.id}]`} — ${inv.vendor_nama || inv.vendor_kode} (Sisa: ${formatRp(inv.sisa_hutang)})`
279:   }));
280: 
281:   const employeeOptions = employees.map(emp => ({
282:     value: emp.kode,
283:     label: `${emp.kode} — ${emp.nama}`
284:   }));
285: 
286:   const workerOptions = workers.map(wrk => ({
287:     value: wrk.kode,
288:     label: `${wrk.kode} — ${wrk.nama}`
289:   }));
290: 
291:   const selectedInv = useMemo(() => {
292:     return invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
293:   }, [invoices, form.invoice_id]);
294: 
295:   const invTotal = selectedInv ? parseFloat(selectedInv.total || 0) : 0;
296:   const invPaid = selectedInv ? parseFloat(selectedInv.total_paid || 0) : 0;
297:   const invSisa = selectedInv ? parseFloat(selectedInv.sisa_hutang ?? Math.max(0, invTotal - invPaid)) : 0;
298:   const curNominal = parseFloat(form.nominal || 0);
299:   const remainingAfterPay = Math.max(0, invSisa - curNominal);
300: 
301:   const handleSave = async () => {
302:     if (!form.invoice_id || !form.tanggal || !form.nominal) {
303:       toast('Invoice, tanggal, dan nominal wajib diisi', 'error'); return;
304:     }
305:     const nom = parseFloat(form.nominal || 0);
306:     if (isNaN(nom) || nom <= 0) {
307:       toast('Nominal pembayaran harus lebih besar dari 0', 'error'); return;
308:     }
309: 
310:     const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
311:     if (!selectedInv) { toast('Invoice tidak valid', 'error'); return; }
312:     if (!selectedInv.vendor_kode) { toast('Invoice tidak memiliki vendor yang valid', 'error'); return; }
313:     if (selectedInv.sisa_hutang !== undefined && nom > (selectedInv.sisa_hutang || 0)) {
314:       toast(`Nominal pembayaran melebihi sisa hutang (${formatRp(selectedInv.sisa_hutang)})`, 'error');
315:       return;
316:     }
317: 
318:     if (!form.metode || !allMethods.some(m => m.kode === form.metode)) {
319:       toast('Pilih metode pembayaran yang valid dari master.', 'error'); return;
320:     }
321: 
322:     if (form.metode === 'TRANSFER' && !form.bank_account_kode) {
323:       toast('Akun bank wajib diisi untuk metode Transfer', 'error'); return;
324:     }
325: 
326:     if (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) {
327:       toast('Pilih Kas / Brankas pengeluaran uang tunai', 'error'); return;
328:     }
329: 
330:     if (form.metode === 'POTONG_DP') {
331:       if (loadingDp) {
332:         toast('Saldo Uang Muka vendor masih diperiksa', 'error');
333:         return;
334:       }
335:       if (dpError) {
336:         toast(dpError, 'error');
337:         return;
338:       }
339:       if (dpBalanceVendorKode !== selectedInv.vendor_kode) {
340:         toast('Saldo Uang Muka belum terverifikasi untuk vendor invoice ini', 'error');
341:         return;
342:       }
343:       if (dpBalance === null || dpBalance <= 0) {
344:         toast('Vendor ini tidak memiliki saldo Uang Muka (DP) yang cukup', 'error');
345:         return;
346:       }
347:       if (nom > dpBalance) {
348:         toast(`Nominal pembayaran melebihi saldo Uang Muka tersedia (${formatRp(dpBalance)})`, 'error');
349:         return;
350:       }
351:     }
352: 
353:     if (form.metode === 'KAS_KECIL') {
354:       if (!form.employee_kode && !form.worker_kode) {
355:         toast('Pilih pemegang kas kecil (Karyawan atau Tukang)', 'error');
356:         return;
357:       }
358:     }
359: 
360:     setSaving(true);
361:     try {
362:       await createPurchasePayment({
363:         tanggal: form.tanggal,
364:         vendor_kode: selectedInv.vendor_kode,
365:         payment_method_kode: form.metode,
366:         bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || isCashMethod(form.metode)) ? null : (form.bank_account_kode || null),
367:         settlement_coa_kode: (isCashMethod(form.metode) && form.settlement_coa_kode) ? form.settlement_coa_kode : null,
368:         employee_kode: form.metode === 'KAS_KECIL' ? (form.employee_kode || null) : null,
369:         worker_kode: form.metode === 'KAS_KECIL' ? (form.worker_kode || null) : null,
370:         nominal_total: parseFloat(form.nominal),
371:         keterangan: form.keterangan || form.no_referensi || '',
372:         no_ref_eksternal: form.no_referensi || null,
373:         lines: [
374:           {
375:             invoice_kode: selectedInv.kode || selectedInv.no_invoice,
376:             nominal_alokasi: parseFloat(form.nominal),
377:             keterangan: form.keterangan || `Pelunasan tagihan`
378:           }
379:         ]
380:       });
381:       toast('Pembayaran berhasil dicatat', 'success');
382:       setCreateOpen(false);
383:       load();
384:     } catch (e) {
385:       toast(e?.message || 'Gagal menyimpan pembayaran', 'error');
386:     } finally {
387:       setSaving(false);
388:     }
389:   };
390: 
391:   const handleDisbursement = async (row, kind) => {
392:     const actionKey = `${kind}:${row.kode}`;
393:     setDocumentAction(actionKey);
394:     try {
395:       if (kind === 'preview') await previewPurchasePaymentDisbursement(row.kode);
396:       else await printPurchasePaymentDisbursement(row.kode);
397:       if (kind === 'print') {
398:         toast('Bukti pembayaran berhasil dicetak dan dicatat pada audit', 'success');
399:         load();
400:       }
401:     } catch (error) {
402:       toast(error?.message || 'Gagal menghasilkan bukti pembayaran', 'error');
403:     } finally {
404:       setDocumentAction('');
405:     }
406:   };
407: 
408:   const handleVoid = async (kode) => {
409:     if (!window.confirm(`Void pembayaran ${kode}? Jurnal dan alokasi pelunasan akan dibatalkan.`)) return;
410:     setVoidLoading(kode);
411:     try {
412:       await voidPurchasePayment(kode);
413:       toast('Pembayaran berhasil di-void', 'success');
414:       load();
415:     } catch (e) {
416:       toast(e?.message || 'Gagal membatalkan pembayaran', 'error');
417:     } finally {
418:       setVoidLoading(null);
419:     }
420:   };
421: 
422:   const handlePayInvoiceDirect = (inv) => {
423:     const sisa = inv.sisa_hutang != null ? inv.sisa_hutang : inv.total;
424:     const initMetode = defaultMethodKode;
425:     setForm({
426:       invoice_id: inv.kode || inv.no_invoice,
427:       tanggal: today(),
428:       nominal: String(sisa || ''),
429:       bank_account_kode: initMetode === 'TRANSFER' ? (accounts[0]?.kode || '') : '',
430:       settlement_coa_kode: (isCashMethod(initMetode) && cashAccounts.length === 1) ? cashAccounts[0].kode : '',
431:       metode: initMetode,
432:       employee_kode: '',
433:       worker_kode: '',
434:       no_referensi: '',
435:       keterangan: `Pelunasan Faktur ${inv.kode || inv.no_invoice}`,
436:     });
437:     setCreateOpen(true);
438:   };
439: 
440:   const filteredUnpaid = useMemo(() => {
441:     const q = unpaidSearch.toLowerCase().trim();
442:     return invoices.filter(inv => {
443:       if (!q) return true;
444:       const k = (inv.kode || inv.no_invoice || '').toLowerCase();
445:       const v = (inv.vendor_nama || inv.vendor_kode || '').toLowerCase();
446:       return k.includes(q) || v.includes(q);
447:     });
448:   }, [invoices, unpaidSearch]);
449: 
450:   const totalUnpaidPages = Math.max(1, Math.ceil(filteredUnpaid.length / PAGE_SIZE));
451:   const pagedUnpaid = useMemo(() => {
452:     const start = (unpaidPage - 1) * PAGE_SIZE;
453:     return filteredUnpaid.slice(start, start + PAGE_SIZE);
454:   }, [filteredUnpaid, unpaidPage]);
455: 
456:   const totalHistoryPages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
457:   const pagedHistory = useMemo(() => {
458:     const start = (historyPage - 1) * PAGE_SIZE;
459:     return rows.slice(start, start + PAGE_SIZE);
460:   }, [rows, historyPage]);
461: 
462:   const unpaidColumns = [
463:     { key: 'tanggal', label: 'Tanggal', width: '100px', render: (v) => formatDate(v) },
464:     {
465:       key: 'tanggal_jatuh', label: 'Jatuh Tempo', width: '120px',
466:       render: (v) => {
467:         if (!v) return '-';
468:         const isOverdue = v < today();
469:         return (
470:           <span className={`inline-flex items-center gap-1 font-mono-num text-xs ${isOverdue ? 'text-[var(--color-red)] font-bold' : ''}`}>
471:             {formatDate(v)}
472:             {isOverdue && <span className="px-1 py-0.2 rounded text-[10px] bg-[var(--color-red-light)] text-[var(--color-red)] font-semibold">Lewat</span>}
473:           </span>
474:         );
475:       }
476:     },
477:     { key: 'kode', label: 'No Faktur', width: '150px', render: (v) => <span className="font-mono-num text-xs font-semibold">{v}</span> },
478:     { key: 'vendor_nama', label: 'Vendor', render: (v, r) => v || r.vendor_kode || '-' },
479:     { key: 'total', label: 'Total Tagihan', width: '130px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
480:     { key: 'total_paid', label: 'Sudah Bayar', width: '120px', render: (v) => <span className="font-mono-num text-[var(--color-muted)]">{formatRp(v || 0)}</span> },
481:     {
482:       key: 'sisa_hutang', label: 'Sisa Hutang', width: '140px',
483:       render: (v, r) => (
484:         <span className="font-mono-num font-bold text-[var(--color-red-dark,#b91c1c)]">
485:           {formatRp(v != null ? v : r.total)}
486:         </span>
487:       )
488:     },
489:     {
490:       key: 'status', label: 'Status', width: '100px',
491:       render: (v) => (
492:         <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${
493:           v === TX.PARTIAL ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]' :
494:           'bg-[var(--color-amber-light)] text-[var(--color-amber-dark)]'
495:         }`}>
496:           {v}
497:         </span>
498:       )
499:     },
500:     {
```

### Bagian 2: Baris 501–955

```jsx
501:       key: '_actions', label: '', width: '110px',
502:       render: (_, r) => (
503:         <Button
504:           size="sm"
505:           variant="primary"
506:           onClick={() => handlePayInvoiceDirect(r)}
507:         >
508:           Bayar
509:         </Button>
510:       )
511:     }
512:   ];
513: 
514:   const columns = [
515:     { key: 'tanggal', label: 'Tanggal', width: '110px', render: (v) => formatDate(v) },
516:     { key: 'kode', label: 'No Dokumen', width: '150px', render: (v) => <span className="font-mono-num text-xs">{v}</span> },
517:     {
518:       key: 'first_invoice_kode', label: 'Alokasi Faktur', width: '150px',
519:       render: (v, row) => <span className="font-mono-num text-xs">{v ? `${v}${row.invoice_count > 1 ? ` +${row.invoice_count - 1}` : ''}` : '-'}</span>
520:     },
521:     { key: 'vendor_nama', label: 'Vendor' },
522:     { key: 'nominal_total', label: 'Nominal', width: '140px', render: (v) => <span className="font-mono-num font-medium text-[var(--color-green-dark)]">{formatRp(v)}</span> },
523:     { key: 'payment_method_label', label: 'Metode', width: '120px' },
524:     {
525:       key: 'status', label: 'Status', width: '90px',
526:       render: (v) => (
527:         <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
528:           v === 'POSTED' ? 'bg-[var(--color-green-light)] text-[var(--color-green-dark)]' :
529:           v === 'VOID' ? 'bg-[var(--color-border)] text-[var(--color-muted)]' :
530:           'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]'
531:         }`}>
532:           {v}
533:         </span>
534:       )
535:     },
536:     {
537:       key: '_actions', label: '', width: '180px',
538:       render: (_, row) => (
539:         <div className="flex gap-1">
540:           <Button
541:             size="sm"
542:             variant="ghost"
543:             onClick={() => { setSelectedPaymentData(row); setDisbursementPreviewOpen(true); }}
544:             title="Pratinjau &amp; Cetak Bukti Kas Keluar (A5 Landscape)"
545:           >
546:             💸 BKK (A5)
547:           </Button>
548:           {row.status === 'POSTED' && (
549:             <Button size="sm" variant="danger" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}>Void</Button>
550:           )}
551:         </div>
552:       ),
553:     },
554:   ];
555: 
556:   return (
557:     <div className="space-y-4">
558:       <div className="flex items-center justify-between">
559:         <div>
560:           <h2 className="text-2xl font-bold">Pembayaran Pembelian</h2>
561:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Histori pelunasan hutang dagang - PUR-04</p>
562:         </div>
563:         <Button onClick={openCreate}>+ Catat Pembayaran</Button>
564:       </div>
565: 
566:       {summary && (
567:         <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
568:           <KpiCard
569:             title="Total Sisa Hutang AP"
570:             value={formatRp(summary.total_hutang)}
571:             subtitle={`${(summary.count_outstanding || 0) + (summary.count_partial || 0)} Tagihan belum lunas`}
572:             color="amber"
573:           />
574:           <KpiCard
575:             title="Hutang Belum Dicicil"
576:             value={formatRp(summary.outstanding)}
577:             subtitle={`${summary.count_outstanding || 0} Faktur Belum Dibayar`}
578:             color="red"
579:           />
580:           <KpiCard
581:             title="Hutang Dalam Cicilan"
582:             value={formatRp(summary.partial)}
583:             subtitle={`${summary.count_partial || 0} Faktur Pembayaran Bertahap`}
584:             color="blue"
585:           />
586:         </div>
587:       )}
588: 
589:       {/* Tab Switcher & Search Toolbar */}
590:       <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 border-b border-[var(--color-border)] pb-2">
591:         <div className="flex items-center gap-2">
592:           <button
593:             type="button"
594:             className={`px-4 py-2 text-sm font-semibold rounded-lg transition-colors flex items-center gap-2 ${
595:               activeTab === 'unpaid'
596:                 ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] shadow-xs'
597:                 : 'text-[var(--color-muted)] hover:bg-[var(--color-bg-hover)]'
598:             }`}
599:             onClick={() => { setActiveTab('unpaid'); setUnpaidPage(1); }}
600:           >
601:             <span>Tagihan Belum Lunas</span>
602:             <span className="px-2 py-0.5 rounded-full text-xs font-mono-num font-bold bg-[var(--color-card)] text-[var(--color-fg)] border border-[var(--color-border)]">
603:               {filteredUnpaid.length}
604:             </span>
605:           </button>
606:           <button
607:             type="button"
608:             className={`px-4 py-2 text-sm font-semibold rounded-lg transition-colors flex items-center gap-2 ${
609:               activeTab === 'history'
610:                 ? 'bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] border border-[var(--color-blue)] shadow-xs'
611:                 : 'text-[var(--color-muted)] hover:bg-[var(--color-bg-hover)]'
612:             }`}
613:             onClick={() => { setActiveTab('history'); setHistoryPage(1); }}
614:           >
615:             <span>Riwayat Pembayaran</span>
616:             <span className="px-2 py-0.5 rounded-full text-xs font-mono-num font-bold bg-[var(--color-card)] text-[var(--color-fg)] border border-[var(--color-border)]">
617:               {rows.length}
618:             </span>
619:           </button>
620:         </div>
621: 
622:         {activeTab === 'unpaid' && (
623:           <div className="flex items-center gap-2">
624:             <input
625:               type="text"
626:               placeholder="Cari no faktur / vendor..."
627:               className="px-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md focus:outline-none focus:ring-1 focus:ring-[var(--color-blue-light)] w-full sm:w-64"
628:               value={unpaidSearch}
629:               onChange={(e) => { setUnpaidSearch(e.target.value); setUnpaidPage(1); }}
630:             />
631:           </div>
632:         )}
633:       </div>
634: 
635:       <Card padding="sm">
636:         {activeTab === 'unpaid' ? (
637:           <>
638:             <DataTable
639:               columns={unpaidColumns}
640:               data={pagedUnpaid}
641:               loading={loading}
642:               emptyText={unpaidSearch ? 'Tidak ada tagihan yang cocok dengan pencarian.' : 'Semua tagihan pembelian telah lunas (bersih).'}
643:             />
644:             {filteredUnpaid.length > 0 && (
645:               <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
646:                 <div>
647:                   Menampilkan {((unpaidPage - 1) * PAGE_SIZE) + 1} - {Math.min(unpaidPage * PAGE_SIZE, filteredUnpaid.length)} dari {filteredUnpaid.length} tagihan belum lunas
648:                 </div>
649:                 <div className="flex items-center gap-2">
650:                   <Button size="sm" variant="secondary" disabled={unpaidPage <= 1} onClick={() => setUnpaidPage(p => Math.max(1, p - 1))}>
651:                     Sebelumnya
652:                   </Button>
653:                   <span className="font-mono-num font-medium px-2">Halaman {unpaidPage} dari {totalUnpaidPages}</span>
654:                   <Button size="sm" variant="secondary" disabled={unpaidPage >= totalUnpaidPages} onClick={() => setUnpaidPage(p => Math.min(totalUnpaidPages, p + 1))}>
655:                     Berikutnya
656:                   </Button>
657:                 </div>
658:               </div>
659:             )}
660:           </>
661:         ) : (
662:           <>
663:             <DataTable
664:               columns={columns}
665:               data={pagedHistory}
666:               loading={loading}
667:               emptyText="Belum ada transaksi pembayaran."
668:             />
669:             {rows.length > 0 && (
670:               <div className="flex flex-col sm:flex-row items-center justify-between gap-3 mt-3 pt-3 border-t border-[var(--color-border)] text-xs text-[var(--color-muted)]">
671:                 <div>
672:                   Menampilkan {((historyPage - 1) * PAGE_SIZE) + 1} - {Math.min(historyPage * PAGE_SIZE, rows.length)} dari {rows.length} pembayaran
673:                 </div>
674:                 <div className="flex items-center gap-2">
675:                   <Button size="sm" variant="secondary" disabled={historyPage <= 1} onClick={() => setHistoryPage(p => Math.max(1, p - 1))}>
676:                     Sebelumnya
677:                   </Button>
678:                   <span className="font-mono-num font-medium px-2">Halaman {historyPage} dari {totalHistoryPages}</span>
679:                   <Button size="sm" variant="secondary" disabled={historyPage >= totalHistoryPages} onClick={() => setHistoryPage(p => Math.min(totalHistoryPages, p + 1))}>
680:                     Berikutnya
681:                   </Button>
682:                 </div>
683:               </div>
684:             )}
685:           </>
686:         )}
687:       </Card>
688: 
689:       <Modal isOpen={createOpen} onClose={() => setCreateOpen(false)} title="Catat Pembayaran Pembelian" size="md" closeOnBackdrop={false}
690:         footer={
691:           <div className="flex gap-2 justify-end w-full">
692:             <Button variant="secondary" onClick={() => setCreateOpen(false)}>Batal</Button>
693:             <Button
694:               onClick={handleSave}
695:               loading={saving}
696:               disabled={
697:                 saving ||
698:                 !form.invoice_id ||
699:                 !form.tanggal ||
700:                 !form.nominal ||
701:                 !form.metode ||
702:                 (form.metode === 'TRANSFER' && !form.bank_account_kode) ||
703:                 (isCashMethod(form.metode) && cashAccounts.length > 1 && !form.settlement_coa_kode) ||
704:                 (form.metode === 'KAS_KECIL' && !form.employee_kode && !form.worker_kode)
705:               }
706:             >
707:               Simpan & Posting
708:             </Button>
709:           </div>
710:         }
711:       >
712:         <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
713:         <div className="space-y-3">
714:           <div>
715:             <label className="block text-xs text-[var(--color-muted)] mb-1">Pilih Tagihan (Invoice) *</label>
716:             <SearchableSelect
717:               options={invoiceOptions}
718:               value={form.invoice_id}
719:               onChange={handleInvoiceChange}
720:               placeholder="-- Cari / Pilih Tagihan Outstanding --"
721:             />
722:           </div>
723: 
724:           {/* Financial Clue Box - Menghilangkan tebak-tebakan nilai invoice & sisa hutang */}
725:           {selectedInv && (
726:             <div className="p-3 bg-[var(--color-bg-secondary,#f8fafc)] rounded-lg border border-[var(--color-border)] space-y-2.5">
727:               <div className="flex items-center justify-between">
728:                 <span className="text-xs font-semibold text-[var(--color-fg)]">Ringkasan Tagihan Vendor</span>
729:                 <span className="text-[11px] font-mono-num text-[var(--color-muted)]">{selectedInv.kode || selectedInv.no_invoice}</span>
730:               </div>
731:               <div className="grid grid-cols-3 gap-2 text-center">
732:                 <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
733:                   <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Total Tagihan</div>
734:                   <div className="text-xs font-bold font-mono-num text-[var(--color-fg)] mt-0.5">{formatRp(invTotal)}</div>
735:                 </div>
736:                 <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
737:                   <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Sudah Dibayar</div>
738:                   <div className="text-xs font-bold font-mono-num text-[var(--color-green-dark)] mt-0.5">{formatRp(invPaid)}</div>
739:                 </div>
740:                 <div className="p-2 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
741:                   <div className="text-[10px] text-[var(--color-muted)] uppercase tracking-wider">Sisa Hutang</div>
742:                   <div className="text-xs font-bold font-mono-num text-[var(--color-red-dark,#b91c1c)] mt-0.5">{formatRp(invSisa)}</div>
743:                 </div>
744:               </div>
745:               {invSisa > 0 && curNominal !== (form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa) && (
746:                 <div className="flex justify-end">
747:                   <button
748:                     type="button"
749:                     onClick={() => {
750:                       const maxFill = form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa;
751:                       setForm(p => ({ ...p, nominal: String(maxFill) }));
752:                     }}
753:                     className="text-xs px-2.5 py-1 rounded bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] hover:opacity-80 transition font-medium flex items-center gap-1 border border-[var(--color-blue-light)]"
754:                   >
755:                     ⚡ Bayar Lunas 100% ({formatRp(form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa)})
756:                   </button>
757:                 </div>
758:               )}
759:             </div>
760:           )}
761: 
762:           {/* DP Balance Banner for POTONG_DP */}
763:           {form.metode === 'POTONG_DP' && form.invoice_id && (
764:             <div className={`p-3 rounded-md text-xs flex items-center justify-between transition-colors ${
765:               dpError
766:                 ? 'bg-red-50 text-red-800 border border-red-200'
767:                 : (dpBalance ?? 0) > 0
768:                 ? 'bg-blue-50 text-blue-800 border border-blue-200'
769:                 : 'bg-amber-50 text-amber-800 border border-amber-200'
770:             }`}>
771:               <div className="flex items-center gap-2">
772:                 <span className="font-semibold">Saldo Uang Muka (DP) Vendor:</span>
773:               </div>
774:               <span className="font-mono-num font-bold text-sm">
775:                 {loadingDp ? 'Memeriksa saldo...' : (dpError || formatRp(dpBalance ?? 0))}
776:               </span>
777:             </div>
778:           )}
779: 
780:           <div className="grid grid-cols-2 gap-3">
781:             <div>
782:               <label className="block text-xs text-[var(--color-muted)] mb-1">Tanggal Bayar *</label>
783:               <input type="date" className={inputClass} value={form.tanggal} onChange={(e) => setForm(p => ({ ...p, tanggal: e.target.value }))} />
784:             </div>
785:             <div>
786:               <div className="flex items-center justify-between mb-1">
787:                 <label className="block text-xs text-[var(--color-muted)]">Nominal (Rp) *</label>
788:                 {selectedInv && invSisa > 0 && (
789:                   <span className="text-[11px] font-mono-num text-[var(--color-muted)]">Maks: {formatRp(invSisa)}</span>
790:                 )}
791:               </div>
792:               <CurrencyInput min="1" step="any" className={`${inputClass} font-mono-num`} value={form.nominal} onChange={(e) => setForm(p => ({ ...p, nominal: e.target.value }))} />
793:               {selectedInv && (
794:                 <div className="mt-1">
795:                   {(!form.nominal || curNominal <= 0) ? (
796:                     <p className="text-[11px] text-[var(--color-muted)]">💡 Boleh dicicil sesuai pengeluaran nyata.</p>
797:                   ) : curNominal > invSisa ? (
798:                     <p className="text-[11px] text-[var(--color-red-dark,#991b1b)] bg-[var(--color-red-light,#fee2e2)] p-1.5 rounded border border-red-200 font-medium">⚠️ Melebihi sisa hutang ({formatRp(invSisa)})! Maksimal: {formatRp(invSisa)}</p>
799:                   ) : form.metode === 'POTONG_DP' && dpBalance !== null && curNominal > dpBalance ? (
800:                     <p className="text-[11px] text-[var(--color-red-dark,#991b1b)] bg-[var(--color-red-light,#fee2e2)] p-1.5 rounded border border-red-200 font-medium">⚠️ Melebihi saldo DP ({formatRp(dpBalance)})!</p>
801:                   ) : curNominal === invSisa ? (
802:                     <p className="text-[11px] text-[var(--color-green-dark)] bg-[var(--color-green-light)] p-1.5 rounded border border-[var(--color-green-light)] font-medium">✅ Pembayaran Penuh: Tagihan vendor akan lunas 100% (Sisa menjadi Rp 0)</p>
803:                   ) : (
804:                     <p className="text-[11px] text-[var(--color-blue-dark)] bg-[var(--color-blue-light)] p-1.5 rounded border border-[var(--color-blue-light)] font-medium">
805:                       ℹ️ Pembayaran Cicilan: Sisa hutang menjadi <strong className="font-mono-num">{formatRp(remainingAfterPay)}</strong> (Status: PARTIAL)
806:                     </p>
807:                   )}
808:                 </div>
809:               )}
810:             </div>
811:             <div>
812:               <label className="block text-xs text-[var(--color-muted)] mb-1">Metode *</label>
813:               <select className={inputClass} value={form.metode} onChange={(e) => handleMethodChange(e.target.value)}>
814:                 <option value="">-- Pilih Metode --</option>
815:                 {allMethods.map(m => (
816:                   <option key={m.kode} value={m.kode}>{m.label}</option>
817:                 ))}
818:               </select>
819:               {allMethods.length === 0 && (
820:                 <p className="text-[11px] text-[var(--color-red)] mt-1">Master metode pembayaran belum tersedia atau gagal dimuat.</p>
821:               )}
822:             </div>
823:             <div>
824:               <label className="block text-xs text-[var(--color-muted)] mb-1">No Referensi</label>
825:               <input type="text" className={inputClass} value={form.no_referensi} placeholder="opsional" onChange={(e) => setForm(p => ({ ...p, no_referensi: e.target.value }))} />
826:             </div>
827: 
828:             {/* Skenario 1: TRANSFER BANK / CASH_BANK */}
829:             {(form.metode === 'TRANSFER' || form.metode === 'CASH_BANK') && (
830:               <div className="col-span-2">
831:                 <label className="block text-xs font-semibold text-[var(--color-fg)] mb-1">
832:                   Akun Bank Pembayar {form.metode === 'TRANSFER' && <span className="text-[var(--color-red)]">*</span>}
833:                 </label>
834:                 <select
835:                   className={inputClass}
836:                   value={form.bank_account_kode}
837:                   onChange={(e) => setForm(p => ({ ...p, bank_account_kode: e.target.value }))}
838:                 >
839:                   <option value="">
840:                     {form.metode === 'TRANSFER'
841:                       ? '-- Pilih Rekening Bank (BCA, Mandiri, dll.) --'
842:                       : '-- Opsional: Pilih Rekening Bank (kosong = Kas Utama) --'}
843:                   </option>
844:                   {accounts.map(acc => (
845:                     <option key={acc.kode} value={acc.kode}>
846:                       {acc.nama_bank || acc.bank_nama} - {acc.nomor_rekening || acc.no_rekening} ({acc.coa_kode})
847:                     </option>
848:                   ))}
849:                 </select>
850:               </div>
851:             )}
852: 
853:             {/* Skenario 2: KAS TUNAI / MULTI-BRANKAS */}
854:             {isCashMethod(form.metode) && (
855:               <div className="col-span-2 p-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)] space-y-2">
856:                 <label className="block text-xs font-semibold text-[var(--color-fg)]">
857:                   Sumber Pengeluaran Kas Fisik {cashAccounts.length > 1 && <span className="text-[var(--color-red)]">*</span>}
858:                 </label>
859:                 {cashAccounts.length > 1 ? (
860:                   <>
861:                     <select
862:                       className={inputClass}
863:                       value={form.settlement_coa_kode}
864:                       onChange={(e) => setForm(p => ({ ...p, settlement_coa_kode: e.target.value }))}
865:                     >
866:                       <option value="">-- Pilih Brankas / Kas Pengeluaran ({cashAccounts.length} Brankas) --</option>
867:                       {cashAccounts.map(c => (
868:                         <option key={c.kode} value={c.kode}>
869:                           {c.kode} - {c.nama}
870:                         </option>
871:                       ))}
872:                     </select>
873:                     <p className="text-[11px] text-[var(--color-muted)]">
874:                       Tersedia multi-brankas fisik. Pilih akun kas / brankas yang mengeluarkan uang tunai.
875:                     </p>
876:                   </>
877:                 ) : (
878:                   <div className="text-xs text-[var(--color-green-dark)] bg-[var(--color-green-light)] p-2.5 rounded border border-[var(--color-green-light)] flex items-center gap-2">
879:                     <span className="text-base">💵</span>
880:                     <div>
881:                       <strong>Kas Tunai ({cashAccounts[0] ? `${cashAccounts[0].kode} - ${cashAccounts[0].nama}` : 'Kas Utama'}):</strong> Uang fisik dibayarkan tunai. Sistem otomatis mengkredit akun kas fisik tersebut tanpa rekening bank.
882:                     </div>
883:                   </div>
884:                 )}
885:               </div>
886:             )}
887: 
888:             {/* Person Selection for KAS_KECIL */}
889:             {form.metode === 'KAS_KECIL' && (
890:               <div className="col-span-2 space-y-2 p-3 bg-[var(--color-bg-secondary,#f8fafc)] rounded-md border border-[var(--color-border)]">
891:                 <label className="block text-xs font-semibold text-[var(--color-text)]">Pemegang Kas Kecil *</label>
892:                 <div className="flex gap-4 items-center">
893:                   <label className="flex items-center gap-1.5 text-xs cursor-pointer">
894:                     <input
895:                       type="radio"
896:                       name="person_type"
897:                       checked={personType === 'KARYAWAN'}
898:                       onChange={() => {
899:                         setPersonType('KARYAWAN');
900:                         setForm(p => ({ ...p, employee_kode: '', worker_kode: '' }));
901:                       }}
902:                     />
903:                     <span>Karyawan</span>
904:                   </label>
905:                   <label className="flex items-center gap-1.5 text-xs cursor-pointer">
906:                     <input
907:                       type="radio"
908:                       name="person_type"
909:                       checked={personType === 'TUKANG'}
910:                       onChange={() => {
911:                         setPersonType('TUKANG');
912:                         setForm(p => ({ ...p, employee_kode: '', worker_kode: '' }));
913:                       }}
914:                     />
915:                     <span>Tukang</span>
916:                   </label>
917:                 </div>
918:                 <div>
919:                   {personType === 'KARYAWAN' ? (
920:                     <SearchableSelect
921:                       options={employeeOptions}
922:                       value={form.employee_kode}
923:                       onChange={(val) => setForm(p => ({ ...p, employee_kode: val, worker_kode: '' }))}
924:                       placeholder="-- Pilih Karyawan Pemegang KK --"
925:                     />
926:                   ) : (
927:                     <SearchableSelect
928:                       options={workerOptions}
929:                       value={form.worker_kode}
930:                       onChange={(val) => setForm(p => ({ ...p, worker_kode: val, employee_kode: '' }))}
931:                       placeholder="-- Pilih Tukang Pemegang KK --"
932:                     />
933:                   )}
934:                 </div>
935:               </div>
936:             )}
937:           </div>
938:           <div>
939:             <label className="block text-xs text-[var(--color-muted)] mb-1">Keterangan</label>
940:             <input type="text" className={inputClass} value={form.keterangan} onChange={(e) => setForm(p => ({ ...p, keterangan: e.target.value }))} />
941:           </div>
942:         </div>
943:         </fieldset>
944:       </Modal>
945: 
946:       {/* Modal Pratinjau Bukti Kas/Bank Keluar (A5 Landscape WYSIWYG) */}
947:       <PurchaseDisbursementPreviewModal
948:         isOpen={disbursementPreviewOpen}
949:         onClose={() => setDisbursementPreviewOpen(false)}
950:         paymentData={selectedPaymentData}
951:       />
952:     </div>
953: 
954:   );
955: }
```

---

## 4. `frontend-v2/src/components/PurchaseDisbursementPreviewModal.jsx` (TERBUKA — Utuh Baris 1–202)

```jsx
1: import { useState, useEffect } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp, terbilangRupiah } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getSettings } from '../api/settings';
6: 
7: export default function PurchaseDisbursementPreviewModal({
8:   isOpen,
9:   onClose,
10:   paymentData = null,
11: }) {
12:   const [settings, setSettings] = useState(null);
13: 
14:   useEffect(() => {
15:     if (isOpen) {
16:       document.body.classList.add('purchase-disbursement-printing-active');
17:       getSettings().then(res => setSettings(res?.data || res)).catch(() => {});
18:     } else {
19:       document.body.classList.remove('purchase-disbursement-printing-active');
20:     }
21:     return () => {
22:       document.body.classList.remove('purchase-disbursement-printing-active');
23:     };
24:   }, [isOpen]);
25: 
26:   const handlePrint = () => {
27:     window.print();
28:   };
29: 
30:   const pmt = paymentData || {};
31:   const isVoid = pmt.status === 'VOID' || pmt.status === 'Dibatalkan';
32:   const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
33:   const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
34:   const companyKota = settings?.company_city || settings?.city || 'Jakarta';
35:   const nominal = Number(pmt.nominal_total || pmt.nominal || 0);
36: 
37:   return (
38:     <Modal
39:       isOpen={isOpen}
40:       onClose={onClose}
41:       title="💸 Pratinjau Bukti Pengeluaran Kas/Bank (A5 Landscape WYSIWYG)"
42:       size="full"
43:       fullHeight={true}
44:       closeOnBackdrop={false}
45:       footer={
46:         <div className="flex w-full items-center justify-between">
47:           <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
48:             <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas 50%, dicetak langsung tanpa sampah berkas PDF.</span>
49:           </div>
50:           <div className="flex items-center gap-2">
51:             <Button variant="secondary" size="sm" onClick={onClose}>
52:               Tutup
53:             </Button>
54:             <Button size="sm" onClick={handlePrint} disabled={!paymentData}>
55:               🖨️ Cetak ke Printer (A5)
56:             </Button>
57:           </div>
58:         </div>
59:       }
60:     >
61:       <style>{`
62:         @page {
63:           size: A5 landscape;
64:           margin: 6mm 8mm 6mm 6mm;
65:         }
66:       `}</style>
67: 
68:       {!paymentData ? (
69:         <div className="text-center py-12 text-sm text-[var(--color-muted)]">
70:           Pilih dokumen pembayaran untuk melihat pratinjau bukti pengeluaran.
71:         </div>
72:       ) : (
73:         <div className="w-full flex justify-center py-4 overflow-y-auto">
74:           {/* LEMBAR KERTAS A5 LANDSCAPE (210mm x 148mm) */}
75:           <div
76:             id="printable-disbursement-sheet"
77:             className="relative bg-white text-gray-900 border border-gray-300 shadow-md p-6 md:p-8 w-full max-w-[210mm] min-h-[148mm] text-xs leading-relaxed flex flex-col justify-between font-sans print:border-none print:shadow-none print:p-0"
78:             style={{ boxSizing: 'border-box' }}
79:           >
80:             {/* WATERMARK VOID */}
81:             {isVoid && (
82:               <div className="absolute inset-0 flex items-center justify-center pointer-events-none select-none z-10 opacity-20">
83:                 <span className="text-red-600 font-extrabold text-6xl tracking-widest uppercase border-8 border-red-600 p-6 transform -rotate-12">
84:                   VOID / BATAL
85:                 </span>
86:               </div>
87:             )}
88: 
89:             <div>
90:               {/* KOP PERUSAHAAN & HEADER BKK */}
91:               <div className="flex justify-between items-start border-b-2 border-gray-900 pb-3 mb-3">
92:                 <div>
93:                   <h1 className="text-base font-bold tracking-tight text-gray-900 uppercase">
94:                     {companyName}
95:                   </h1>
96:                   <p className="text-[10px] text-gray-600 max-w-sm mt-0.5">
97:                     {companyAddress}
98:                   </p>
99:                 </div>
100: 
101:                 <div className="text-right">
102:                   <span className="inline-block text-lg font-black tracking-wider text-gray-900 uppercase">
103:                     BUKTI KAS/BANK KELUAR (BKK)
104:                   </span>
105:                   <div className="text-[10px] font-semibold text-gray-500 uppercase tracking-widest">
106:                     AP PAYMENT DISBURSEMENT VOUCHER
107:                   </div>
108:                   <div className="mt-1 font-mono text-xs font-bold text-gray-800">
109:                     No: {pmt.kode || '-'}
110:                   </div>
111:                 </div>
112:               </div>
113: 
114:               {/* ISI BUKTI PENGELUARAN */}
115:               <div className="space-y-2.5 text-xs text-gray-800">
116:                 {/* Dibayarkan Kepada */}
117:                 <div className="flex items-start">
118:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Dibayarkan Kepada :</span>
119:                   <div className="flex-1 font-bold text-sm text-gray-900 border-b border-dotted border-gray-400 pb-0.5">
120:                     {pmt.vendor_nama || pmt.vendor_kode || '-'}
121:                   </div>
122:                 </div>
123: 
124:                 {/* Uang Sejumlah (Terbilang) */}
125:                 <div className="flex items-start">
126:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Uang Sejumlah :</span>
127:                   <div className="flex-1 bg-gray-50 border border-gray-300 rounded px-3 py-1 font-semibold text-gray-900 italic text-[11px]">
128:                     # {terbilangRupiah(nominal)} #
129:                   </div>
130:                 </div>
131: 
132:                 {/* Untuk Keperluan / Faktur */}
133:                 <div className="flex items-start">
134:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Untuk Keperluan :</span>
135:                   <div className="flex-1 border-b border-dotted border-gray-400 pb-0.5">
136:                     {pmt.keterangan || (
137:                       pmt.first_invoice_kode
138:                         ? `Pelunasan Faktur Pembelian: ${pmt.first_invoice_kode}${pmt.invoice_count > 1 ? ` (+${pmt.invoice_count - 1} faktur lainnya)` : ''}`
139:                         : 'Pelunasan Tagihan Pembelian (Hutang Usaha)'
140:                     )}
141:                   </div>
142:                 </div>
143: 
144:                 {/* Sumber Dana & Akun */}
145:                 <div className="flex items-start">
146:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Sumber Dana :</span>
147:                   <div className="flex-1 text-[11px] text-gray-700 flex flex-wrap gap-4">
148:                     <span>Metode: <strong className="font-semibold text-gray-900">{pmt.payment_method_label || pmt.payment_method_kode || 'Transfer'}</strong></span>
149:                     {pmt.bank_account_kode && <span>Akun/Bank: <strong className="font-mono text-gray-900">{pmt.bank_account_kode}</strong></span>}
150:                     {pmt.no_referensi && <span>No. Ref: <strong className="font-mono text-gray-900">{pmt.no_referensi}</strong></span>}
151:                   </div>
152:                 </div>
153:               </div>
154:             </div>
155: 
156:             {/* BAGIAN BAWAH: KOTAK NOMINAL & 3 KOLOM PARAF OTORISASI */}
157:             <div className="pt-4 border-t border-gray-200 mt-3">
158:               <div className="flex justify-between items-end">
159:                 {/* KOTAK NOMINAL ANGKA */}
160:                 <div className="inline-block border-2 border-gray-900 bg-gray-50 px-4 py-2 rounded">
161:                   <span className="text-[10px] text-gray-500 font-bold uppercase block">Jumlah Dibayar:</span>
162:                   <span className="text-lg md:text-xl font-mono font-black text-gray-900">
163:                     {formatRp(nominal)}
164:                   </span>
165:                 </div>
166: 
167:                 {/* 3 KOLOM PARAF OTORISASI */}
168:                 <div className="flex gap-6 text-center text-[11px]">
169:                   <div>
170:                     <p className="text-gray-500 mb-12">Dibuat Oleh,</p>
171:                     <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
172:                     <p className="font-semibold text-gray-800">Kasir / Keuangan</p>
173:                   </div>
174: 
175:                   <div>
176:                     <p className="text-gray-500 mb-12">Diperiksa Oleh,</p>
177:                     <div className="border-b border-gray-900 w-28 mx-auto mb-1"></div>
178:                     <p className="font-semibold text-gray-800">Akuntansi</p>
179:                   </div>
180: 
181:                   <div>
182:                     <p className="text-gray-500 mb-12">
183:                       {companyKota}, {formatDate(pmt.tanggal)}<br />
184:                       Disetujui Oleh,
185:                     </p>
186:                     <div className="border-b border-gray-900 w-32 mx-auto mb-1"></div>
187:                     <p className="font-bold text-gray-900">Manajer / Pimpinan</p>
188:                   </div>
189:                 </div>
190:               </div>
191: 
192:               <div className="flex justify-between items-center text-[8px] text-gray-400 mt-4 pt-1 border-t border-gray-100">
193:                 <span>Voucher pengeluaran kas sah coffeecoGL ERP</span>
194:                 <span>Format A5 Landscape WYSIWYG</span>
195:               </div>
196:             </div>
197:           </div>
198:         </div>
199:       )}
200:     </Modal>
201:   );
202: }
```

---

## 5. `frontend-v2/src/api/purchase.js` (FROZEN — `frozen_list.txt` baris 64, Utuh Baris 1–143)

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
46:   const q = new URLSearchParams(params).toString();
47:   return GET(`/purchase/reports/invoice-register?${q}`);
48: };
49: export const downloadPurchaseRegisterPdf = (params) => {
50:   const q = new URLSearchParams(params).toString();
51:   return downloadFile(`/purchase/reports/invoice-register/pdf?${q}`, 'register-faktur-pembelian.pdf');
52: };
53: export const downloadPurchaseRegisterExcel = (params) => {
54:   const q = new URLSearchParams(params).toString();
55:   return downloadFile(`/purchase/reports/invoice-register/excel?${q}`, 'register-faktur-pembelian.xlsx');
56: };
57: 
58: // ── Purchase Payments ──────────────────────────────────────────────
59: export const getPurchasePayments  = (params = {}) => {
60:   const q = new URLSearchParams(params).toString();
61:   return GET(`/purchase/payments-out${q ? '?' + q : ''}`);
62: };
63: export const createPurchasePayment = (body) => POST('/purchase/payments-out', body);
64: export const voidPurchasePayment   = (kode) => DEL(`/purchase/payments-out/${kode}`);
65: export const previewPurchasePaymentDisbursement = (kode) => downloadFile(
66:   `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-preview?output_format=PDF`,
67:   `${kode}-preview.pdf`,
68: );
69: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
70: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
71: export const printPurchasePaymentDisbursement = (kode) => postDownloadFile(
72:   `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-print?output_format=PDF`,
73:   `${kode}.pdf`,
74: );
75: export const getVendorDpBalance = (vendorKode) => {
76:   const q = new URLSearchParams({ vendor_kode: vendorKode }).toString();
77:   return GET(`/purchase/vendor-dp-balance?${q}`);
78: };
79: 
80: // ── Purchase Summary KPI ───────────────────────────────────────────
81: export const getPurchaseSummary   = () => GET('/purchase/summary');
82: 
83: // DTO Mapper: Mengikat field raw JSON ke kontrak Frontend yang stabil
84: const mapSalesInvoice = (raw) => ({
85:   ...raw,
86:   sisa_piutang: raw.sisa_piutang ?? 0, // KONTRAK PAKSA
87:   status: raw.status || TX.OUTSTANDING // KONTRAK PAKSA
88: });
89: 
90: // ── Sales Invoices (AR) ───────────────────────────────────────────
91: export const getSalesInvoices     = (params = {}) => {
92:   const q = new URLSearchParams(params).toString();
93:   return GET(`/sales/invoices${q ? '?' + q : ''}`).then(res => {
94:     if (Array.isArray(res)) return res.map(mapSalesInvoice);
95:     if (res && res.data) return { ...res, data: res.data.map(mapSalesInvoice) };
96:     return res;
97:   });
98: };
99: export const getSalesInvoice      = (kode)  => GET(`/sales/invoices/${kode}`).then(res => res ? mapSalesInvoice(res.data || res) : res);
100: export const createSalesInvoice   = (body)  => POST('/sales/invoices', body);
101: export const voidSalesInvoice     = (kode)  => DEL(`/sales/invoices/${kode}`);
102: export const previewSalesInvoice = (kode) => downloadFile(
103:   `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-preview?output_format=PDF`,
104:   `${kode}-preview.pdf`,
105: );
106: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
107: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
108: export const printSalesInvoice = (kode) => postDownloadFile(
109:   `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-print?output_format=PDF`,
110:   `${kode}.pdf`,
111: );
112: export const downloadSalesRegisterPdf = (params) => {
113:   const q = new URLSearchParams(params).toString();
114:   return downloadFile(`/sales/reports/invoice-register/pdf?${q}`, 'register-faktur-penjualan.pdf');
115: };
116: export const getSalesSummary      = ()      => GET('/sales/summary');
117: 
118: // ── Sales Payments ─────────────────────────────────────────────────
119: export const getSalesPayments     = (params = {}) => {
120:   const q = new URLSearchParams(params).toString();
121:   return GET(`/sales/payments-in${q ? '?' + q : ''}`);
122: };
123: export const createSalesPayment   = (body)  => POST('/sales/payments-in', body);
124: export const voidSalesPayment     = (kode)  => DEL(`/sales/payments-in/${encodeURIComponent(kode)}`);
125: export const previewSalesReceipt = (kode) => downloadFile(
126:   `/sales/payments-in/${encodeURIComponent(kode)}/receipt-preview?output_format=PDF`,
127:   `${kode}-preview.pdf`,
128: );
129: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
130: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
131: export const printSalesReceipt = (kode) => postDownloadFile(
132:   `/sales/payments-in/${encodeURIComponent(kode)}/receipt-print?output_format=PDF`,
133:   `${kode}.pdf`,
134: );
135: 
136: 
137: let taxRatesCache = null;
138: export const getTaxRates = async () => {
139:   if (!taxRatesCache) {
140:     taxRatesCache = GET('/tax/rates').catch(e => { taxRatesCache = null; throw e; });
141:   }
142:   return taxRatesCache;
143: };
```

---

## 6. `frontend-v2/src/api/petty_cash.js` (FROZEN — `frozen_list.txt` baris 89, Utuh Baris 1–89)

```javascript
1: import { GET, POST, PUT, DEL } from './client';
2: import { downloadFile, postDownloadFile } from './client';
3: 
4: // ── Daftar transaksi kas kecil (GET /api/petty-cash)
5: export const getPettyCash = (params = {}) => {
6:   const q = new URLSearchParams(params).toString();
7:   return GET(`/petty-cash${q ? '?' + q : ''}`);
8: };
9: 
10: export const getPettyCashSummary = (params = {}) => {
11:   const q = new URLSearchParams(params).toString();
12:   return GET(`/petty-cash/summary${q ? '?' + q : ''}`);
13: };
14: 
15: export const getEntityLedger = (target_type, target_id, params = {}) => {
16:   const q = new URLSearchParams({ target_type, target_id, ...params }).toString();
17:   return GET(`/petty-cash/entity-ledger?${q}`);
18: };
19: 
20: export const exportEntityLedger = (target_type, target_id, filters = {}) => {
21:   const params = new URLSearchParams();
22:   Object.entries(filters).forEach(([k, v]) => {
23:     if (v !== '' && v != null) params.append(k, v);
24:   });
25:   const qs = params.toString();
26:   return downloadFile(`/petty-cash/ledger/${target_type}/${target_id}/export${qs ? '?' + qs : ''}`, `Buku_Kas_${target_id}.csv`);
27: };
28: 
29: // ── Catat pengeluaran kas kecil
30: // body: { tanggal, nominal, keterangan, cost_center?, coa_kode? }
31: // nominal dalam Rupiah — backend konversi ke sen
32: export const createPettyCash = (body) => POST('/petty-cash', body);
33: export const updatePettyCash = (index_id, body) => PUT(`/petty-cash/${index_id}`, body);
34: export const disbursePettyCash = (index_id, body) => POST(`/petty-cash/${index_id}/disburse`, body);
35: 
36: export const previewPettyCashFundingVoucher = (index_id) =>
37:   downloadFile(
38:     `/petty-cash/${encodeURIComponent(index_id)}/funding-voucher-preview?output_format=PDF`,
39:     `${index_id}-PREVIEW.pdf`,
40:   );
41: 
42: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
43: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
44: export const printPettyCashFundingVoucher = (index_id) =>
45:   postDownloadFile(
46:     `/petty-cash/${encodeURIComponent(index_id)}/funding-voucher-print?output_format=PDF`,
47:     `${index_id}.pdf`,
48:   );
49: 
50: export const settlePettyCash = (body) => POST('/petty-cash/pertanggungjawaban', body);
51: 
52: export const previewPettyCashExpenseSlip = (index_id) =>
53:   downloadFile(
54:     `/petty-cash/${encodeURIComponent(index_id)}/expense-slip-preview?output_format=PDF`,
55:     `${index_id}-PREVIEW.pdf`,
56:   );
57: 
58: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
59: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
60: export const printPettyCashExpenseSlip = (index_id) =>
61:   postDownloadFile(
62:     `/petty-cash/${encodeURIComponent(index_id)}/expense-slip-print?output_format=PDF`,
63:     `${index_id}.pdf`,
64:   );
65: 
66: 
67: // ── Konversi sisa kas kecil menjadi kasbon
68: export const konversiKasbon = (index_id) => POST(`/petty-cash/${index_id}/konversi-kasbon`, {});
69: 
70: // ── Kembalikan sisa kas kecil fisik
71: export const refundGlobal = (body) => POST('/petty-cash/refund-global', body);
72: 
73: // ── Void kas kecil
74: export const voidPettyCash = (index_id) => DEL(`/petty-cash/${index_id}`);
75: 
76: // ── Laporan kas kecil
77: export const getPettyCashReport = (params = {}) => {
78:   const q = new URLSearchParams(params).toString();
79:   return GET(`/petty-cash/reports${q ? '?' + q : ''}`);
80: };
81: 
82: // ── Operational Items ([ops]) & Settlement Drafts
83: export const getPettyCashOpsItems = () => GET('/petty-cash/ops-items');
84: export const getSettlementDrafts = () => GET('/petty-cash/settlement-drafts');
85: export const deleteSettlementDraft = (index_id) => DEL(`/petty-cash/settlement-drafts/${encodeURIComponent(index_id)}`);
86: 
87: 
88: 
89: 
```

---

## 7. `frontend-v2/src/api/enums.js` (FROZEN — `frozen_list.txt` baris 51, Bagian Relevan)

### `TX` & `PETTY_CASH_STATUS` (baris 22–53) dan `AP_FIELD` (baris 95–105)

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
31: // ── Bank Statement Status (bank_api.py) ───────────────────────────────────────
32: export const BANK_STATUS = {
33:   STAGING: 'STAGING',
34:   POSTED:  'POSTED',
35:   ALL:     'ALL',
36: };
37: 
38: // ── Finance Status (Kas Kecil dll) ────────────────────────────────────────────
39: export const FIN_STATUS = {
40:   OPEN:   'OPEN',
41:   CLOSED: 'CLOSED',
42:   VOID:   'VOID',
43: };
44: 
45: // ── Petty Cash Status (petty_cash.status — DDL DEFAULT 'OUTSTANDING') ─────────
46: // Sumber kebenaran: migrations/runner.py & core/enums.py TransactionStatus
47: export const PETTY_CASH_STATUS = {
48:   OUTSTANDING: 'OUTSTANDING', // Status default saat kas kecil baru dibuat
49:   PARTIAL:     'PARTIAL',     // Sudah ada pertanggungjawaban sebagian
50:   LUNAS:       'LUNAS',       // Pertanggungjawaban penuh selesai
51:   VOID:        'VOID',        // Dibatalkan
52:   KONVERSI:    'KONVERSI',    // Sisa dikonversi ke Kasbon
53: };
```

```javascript
95: // ── API Response Fields — AP (routes/purchase_api.py) ─────────────────────────
96: // Diverifikasi dari: purchase_api.py baris 334 (inv['sisa_hutang'])
97: export const AP_FIELD = {
98:   KODE:         'kode',
99:   VENDOR_NAMA:  'vendor_nama',
100:   VENDOR_KODE:  'vendor_kode',
101:   TOTAL:        'total',
102:   SISA_HUTANG:  'sisa_hutang',   // ← BUKAN sisa_tagihan
103:   STATUS:       'status',
104:   TANGGAL:      'tanggal',
105: };
```

---

## 8. Modal Pembanding Cetak & Audit (`PurchaseVoucherPreviewModal.jsx` & `SalesReceiptPreviewModal.jsx`)

### A. `frontend-v2/src/components/PurchaseVoucherPreviewModal.jsx` (TERBUKA — baris 1–85)

```jsx
1: import { useState, useEffect } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp, terbilangRupiah } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getSettings } from '../api/settings';
6: 
7: export default function PurchaseVoucherPreviewModal({
8:   isOpen,
9:   onClose,
10:   invoiceData = null,
11: }) {
12:   const [settings, setSettings] = useState(null);
13: 
14:   useEffect(() => {
15:     if (isOpen) {
16:       document.body.classList.add('purchase-voucher-printing-active');
17:       getSettings().then(res => setSettings(res?.data || res)).catch(() => {});
18:     } else {
19:       document.body.classList.remove('purchase-voucher-printing-active');
20:     }
21:     return () => {
22:       document.body.classList.remove('purchase-voucher-printing-active');
23:     };
24:   }, [isOpen]);
25: 
26:   const handlePrint = () => {
27:     window.print();
28:   };
29: 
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
55: 
56:   return (
57:     <Modal
58:       isOpen={isOpen}
59:       onClose={onClose}
60:       title="📑 Pratinjau AP Voucher Pembelian (A5 Landscape WYSIWYG)"
61:       size="full"
62:       fullHeight={true}
63:       closeOnBackdrop={false}
64:       footer={
65:         <div className="flex w-full items-center justify-between">
66:           <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
67:             <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas, dicetak langsung tanpa file PDF sampah di harddisk.</span>
68:           </div>
69:           <div className="flex items-center gap-2">
70:             <Button variant="secondary" size="sm" onClick={onClose}>
71:               Tutup
72:             </Button>
73:             <Button size="sm" onClick={handlePrint} disabled={!invoiceData}>
74:               🖨️ Cetak ke Printer (A5)
75:             </Button>
76:           </div>
77:         </div>
78:       }
79:     >
80:       <style>{`
81:         @page {
82:           size: A5 landscape;
83:           margin: 6mm 8mm 6mm 6mm;
84:         }
85:       `}</style>
```

### B. `frontend-v2/src/components/SalesReceiptPreviewModal.jsx` (TERBUKA — baris 1–89 & 168–180)

```jsx
1: import { useState, useEffect } from 'react';
2: import { Button, Modal } from './ui';
3: import { formatRp, terbilangRupiah } from '../utils/format';
4: import { formatDate } from '../utils/date';
5: import { getSettings } from '../api/settings';
6: import { printSalesReceipt, previewSalesReceipt } from '../api/purchase';
7: 
8: export default function SalesReceiptPreviewModal({
9:   isOpen,
10:   onClose,
11:   paymentData = null,
12:   onPrinted = null,
13: }) {
14:   const [settings, setSettings] = useState(null);
15:   const [downloadingPdf, setDownloadingPdf] = useState(false);
16: 
17:   useEffect(() => {
18:     if (isOpen) {
19:       document.body.classList.add('sales-receipt-printing-active');
20:       getSettings().then(res => setSettings(res?.data || res)).catch(() => {});
21:     } else {
22:       document.body.classList.remove('sales-receipt-printing-active');
23:     }
24:     return () => {
25:       document.body.classList.remove('sales-receipt-printing-active');
26:     };
27:   }, [isOpen]);
28: 
29:   const handlePrint = () => {
30:     window.print();
31:   };
32: 
33:   const handleDownloadPdf = async () => {
34:     if (!paymentData?.kode) return;
35:     setDownloadingPdf(true);
36:     try {
37:       if (paymentData.status === 'POSTED') {
38:         await printSalesReceipt(paymentData.kode);
39:       } else {
40:         await previewSalesReceipt(paymentData.kode);
41:       }
42:       if (onPrinted) onPrinted();
43:     } catch {
44:       // ignore
45:     } finally {
46:       setDownloadingPdf(false);
47:     }
48:   };
49: 
50:   const pmt = paymentData || {};
51:   const isVoid = pmt.status === 'VOID' || pmt.status === 'Dibatalkan';
52:   const companyName = settings?.company_name || settings?.app_name || 'PT. COFFEECO NUSANTARA';
53:   const companyAddress = settings?.company_address || settings?.address || 'Jakarta, Indonesia';
54:   const companyKota = settings?.company_city || settings?.city || 'Jakarta';
55:   const nominal = Number(pmt.nominal_total || pmt.nominal || 0);
56: 
57:   return (
58:     <Modal
59:       isOpen={isOpen}
60:       onClose={onClose}
61:       title="🧾 Pratinjau Kwitansi Penerimaan (A5 Landscape WYSIWYG)"
62:       size="full"
63:       fullHeight={true}
64:       closeOnBackdrop={false}
65:       footer={
66:         <div className="flex w-full items-center justify-between">
67:           <div className="text-xs text-[var(--color-muted)] flex items-center gap-2">
68:             <span>ℹ <strong>Murni Layar &amp; WYSIWYG:</strong> Format A5 Landscape hemat kertas 50%, dicetak langsung tanpa sampah PDF.</span>
69:           </div>
70:           <div className="flex items-center gap-2">
71:             <Button variant="secondary" size="sm" onClick={onClose}>
72:               Tutup
73:             </Button>
74:             <Button size="sm" onClick={handlePrint} disabled={!paymentData}>
75:               🖨️ Cetak ke Printer (A5)
76:             </Button>
77:             <Button size="sm" variant="secondary" onClick={handleDownloadPdf} disabled={!paymentData || downloadingPdf}>
78:               {downloadingPdf ? '⏳ Mengunduh...' : '⬇ Unduh PDF'}
79:             </Button>
80:           </div>
81:         </div>
82:       }
83:     >
84:       <style>{`
85:         @page {
86:           size: A5 landscape;
87:           margin: 6mm 8mm 6mm 6mm;
88:         }
89:       `}</style>
```

```jsx
168:                 {/* Metode & Rekening */}
169:                 <div className="flex items-start">
170:                   <span className="w-40 font-semibold text-gray-700 flex-shrink-0">Metode Penerimaan :</span>
171:                   <div className="flex-1 text-[11px] text-gray-700 flex flex-wrap gap-4">
172:                     <span>Metode: <strong className="font-semibold text-gray-900">{pmt.payment_method_label || pmt.payment_method_kode || 'Transfer'}</strong></span>
173:                     {pmt.no_ref_eksternal && <span>No. Ref: <strong className="font-mono text-gray-900">{pmt.no_ref_eksternal}</strong></span>}
174:                     {pmt.bank_account_kode && <span>Akun Bank: <strong className="font-mono text-gray-900">{pmt.bank_account_kode}</strong></span>}
175:                     {Number(pmt.potongan_pph_total || 0) > 0 && (
176:                       <span>Potongan PPh: <strong className="font-mono text-gray-900">{formatRp(pmt.potongan_pph_total)}</strong></span>
177:                     )}
178:                   </div>
179:                 </div>
180:               </div>
```
