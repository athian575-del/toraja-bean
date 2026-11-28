# LAMPIRAN 2 — BUKTI VERBATIM FRONTEND & SELECT-STRING (OBSERVASI UI-2C)

Dokumen ini berisi output mentah utuh perintah `Select-String` dan kutipan kode sumber frontend secara **verbatim** dengan nomor baris eksak (tanpa pemotongan `...`).

---

## 1. Output Mentah Utuh `Select-String` pada `frontend-v2\src`

Perintah:
```powershell
Get-ChildItem -Recurse -File "frontend-v2\src" | Select-String -Pattern "akun_um_vendor|POTONG_DP|getVendorDpBalance|vendor_kode|CASH_OUT_ALLOCATION|createJournal|createTransaction" | ForEach-Object { "$($_.Path):$($_.LineNumber): $($_.Line.Trim())" }
```

Output mentah utuh:
```text
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\enums.js:107: VENDOR_KODE:  'vendor_kode',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\enums.js:124: VENDOR_KODE:    'vendor_kode',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\journal.js:14: export const createJournal = (body) => POST('/transactions', body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:75: export const getVendorDpBalance = (vendorKode) => {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\purchase.js:76: const q = new URLSearchParams({ vendor_kode: vendorKode }).toString();
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\api\reports.js:79: const q = new URLSearchParams({ vendor_kode: vendorKode, start_date: startDate, end_date: endDate });
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\BankExportPanel.jsx:285: index_id · account_kode · bank_nama · nama_rekening · tanggal · periode · keterangan · tipe_transaksi · arah · nominal · saldo_setelah · status · flag_export · coa_lawan · cost_center · nama_pihak · customer_kode · vendor_kode · employee_kode · worker_kode · ref_module · ref_kode · version · created_at
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\CoaSelect.jsx:151: } else if (filterType === 'CASH_OUT_ALLOCATION') {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseDisbursementPreviewModal.jsx:148: {pmt.vendor_nama || pmt.vendor_kode || '-'}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\PurchaseVoucherPreviewModal.jsx:139: <span className="font-bold text-gray-900">{inv.vendor_nama || inv.vendor_kode || '-'}</span>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SmartPartnerInvoiceSelect.jsx:48: const res = await getPurchaseInvoices({ vendor_kode: partnerKode });
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\SmartPartnerInvoiceSelect.jsx:54: label: `${i.kode} - ${i.vendor_nama || i.vendor_kode} (Rp ${formatRupiah(i.sisa_hutang ?? i.total)})`
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\components\settings\AccountingSettingsTab.jsx:477: {renderCoaSelect('akun_um_vendor', 'Uang Muka Vendor / Pembelian', 'Akun piutang lancar untuk mencatat pembayaran DP ke vendor.', ['ASSET'])}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\COAPage.jsx:145: akun_um_vendor: 'Uang Muka Vendor / Pembelian',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DbStructPage.jsx:13: { name: 'journal_lines', desc: 'Baris debit/kredit per jurnal', cols: [['header_kode', 'TEXT PK1/FK→journal_header'], ['id', 'INT PK2'], ['coa_kode', 'TEXT FK→coa'], ['debit', 'INTEGER'], ['kredit', 'INTEGER'], ['keterangan', 'TEXT'], ['cost_center', 'TEXT FK→cost_centers'], ['customer_kode', 'TEXT FK→customers'], ['vendor_kode', 'TEXT FK→vendors'], ['employee_kode', 'TEXT FK→employees'], ['worker_kode', 'TEXT FK→workers']] },
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DbStructPage.jsx:23: { name: 'kasbon', desc: 'Kasbon karyawan, tukang, & vendor', cols: [['kode', 'TEXT PK'], ['tanggal', 'TEXT'], ['tipe', 'TEXT'], ['employee_kode', 'TEXT FK→employees'], ['worker_kode', 'TEXT FK→workers'], ['vendor_kode', 'TEXT FK→vendors'], ['nominal', 'INTEGER'], ['status', 'TEXT'], ['bank_account_kode', 'TEXT FK→bank_accounts'], ['sumber_dana_kode', 'TEXT FK→sumber_dana'], ['ref_bank_index', 'TEXT FK→bank_statements'], ['branch_id', 'INT FK→branches']] },
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\DbStructPage.jsx:24: { name: 'payment_out_header', desc: 'Header pengeluaran kas/bank & pelunasan', cols: [['kode', 'TEXT PK'], ['tanggal', 'TEXT'], ['vendor_kode', 'TEXT FK→vendors'], ['employee_kode', 'TEXT FK→employees'], ['worker_kode', 'TEXT FK→workers'], ['payment_method_kode', 'TEXT FK→payment_methods'], ['bank_account_kode', 'TEXT FK→bank_accounts'], ['sumber_dana_kode', 'TEXT FK→sumber_dana'], ['nominal_total', 'INTEGER'], ['status', 'TEXT'], ['status_pencairan', 'TEXT'], ['journal_kode', 'TEXT FK→journal_header'], ['branch_id', 'INT FK→branches']] },
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\JournalPage.jsx:10: getJournals, getJournal, createJournal,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\JournalPage.jsx:227: const res = await createJournal(body);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KartuHutangPage.jsx:38: if (vendorKode) params.append('vendor_kode', vendorKode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KartuHutangPage.jsx:164: <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{row.vendor_kode}</div>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasbonPage.jsx:121: m => Number(m.is_active ?? 1) === 1 && !['POTONG_DP', 'KAS_KECIL'].includes(m.kode)
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\KasKeluarPage.jsx:528: filterType={isSourceLine ? "CASH_BANK" : "CASH_OUT_ALLOCATION"}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PayrollPaymentsPage.jsx:31: const PAYROLL_EXCLUDED_METHODS = new Set(['POTONG_DP', 'SETTLEMENT']);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:147: vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:352: vendor_kode: '', no_invoice: '', tanggal: today(), jatuh_tempo: '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:440: vendor_kode: poDetail?.vendor_kode || prev.vendor_kode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:447: if (poDetail?.vendor_kode) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:448: const vObj = vendorMapRef.current.get(poDetail.vendor_kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:497: vendor_kode: vendorKode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:545: if (!form.vendor_kode) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:605: if (!form.vendor_kode) newErrors.push('Informasi Dokumen: Vendor wajib dipilih');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:690: vendor_kode: form.vendor_kode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:711: vendor_kode: form.vendor_kode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:761: { key: 'vendor_nama', label: 'Vendor', render: (v, row) => v || row.vendor_kode || '-' },
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:980: <div><span className="text-[var(--color-muted)]">Vendor</span><div className="font-medium">{detailData.vendor_nama || detailData.vendor_kode}</div></div>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1291: disabled={saving || !form.vendor_kode || !isInstantCashValid || totalTagihan <= 0}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1417: value={form.vendor_kode}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1610: .filter((po) => !['VOID', 'CLOSED'].includes(String(po.status || '').toUpperCase()) && (!form.vendor_kode || po.vendor_kode === form.vendor_kode))
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1613: {po.kode} - {po.vendor_nama || po.vendor_kode} ({po.status})
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1859: disabled={!form.vendor_kode || isLastLineIncomplete}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1860: title={!form.vendor_kode ? 'Pilih Vendor pada formulir header terlebih dahulu' : isLastLineIncomplete ? 'Lengkapi baris saat ini terlebih dahulu' : 'Tambah baris item'}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseInvoicesPage.jsx:1867: {!form.vendor_kode ? (
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:135: vendor_kode: '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:159: const hasContent = form.vendor_kode || form.cost_center || form.keterangan || form.lines.some(l => l.keterangan || l.harga || l.inv_item_kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:304: (r.vendor_kode || '').toLowerCase().includes(q) ||
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:349: vendor_kode: vendorKode || '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:414: vendor_kode: existing.vendor_kode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:415: vendor_label: existing.vendor?.nama ? `${existing.vendor_kode} - ${existing.vendor.nama}` : existing.vendor_kode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:438: vendor_kode: '',
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:495: if (!form.vendor_kode) newErrors.push('Pemasok / Subkontraktor wajib dipilih.');
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:524: vendor_kode: form.vendor_kode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:734: <div className="text-xs font-mono text-[var(--color-muted)]">{r.vendor_kode}</div>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:811: <span className="font-semibold text-sm text-[var(--color-text)]">{detailData.vendor?.nama || detailData.vendor_kode}</span>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:812: <span className="block text-xs font-mono text-[var(--color-muted)]">{detailData.vendor_kode}</span>
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:1014: value={form.vendor_kode}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchaseOrdersPage.jsx:1021: const selectedVendor = vendors.find(v => v.kode === form.vendor_kode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:8: getPurchasePayments, createPurchasePayment, getPurchaseInvoices, getVendorDpBalance,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:177: if (kode === 'TRANSFER' || kode === 'POTONG_DP' || kode === 'KAS_KECIL' || kode === 'CASH_BANK') return false;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:235: if (newMethod === 'POTONG_DP') {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:271: if (form.metode !== 'POTONG_DP' || !form.invoice_id) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:277: if (!selectedInv?.vendor_kode) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:283: const requestedVendorKode = selectedInv.vendor_kode;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:286: const res = await getVendorDpBalance(requestedVendorKode);
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:288: if (res?.vendor_kode && res.vendor_kode !== requestedVendorKode) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:373: label: `${inv.kode || inv.no_invoice || `Inv [${inv.id}]`} — ${inv.vendor_nama || inv.vendor_kode} (Sisa: ${formatRp(inv.sisa_hutang)})`
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:407: if (!selectedInv.vendor_kode) { toast('Invoice tidak memiliki vendor yang valid', 'error'); return; }
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:425: if (form.metode === 'POTONG_DP') {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:434: if (dpBalanceVendorKode !== selectedInv.vendor_kode) {
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:459: vendor_kode: selectedInv.vendor_kode,
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:461: bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || isCashMethod(form.metode)) ? null : (form.bank_account_kode || null),
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:537: const v = (inv.vendor_nama || inv.vendor_kode || '').toLowerCase();
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:554: const vk = (r.vendor_kode || '').toLowerCase();
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:583: { key: 'vendor_nama', label: 'Vendor', render: (v, r) => v || r.vendor_kode || '-' },
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:902: {invSisa > 0 && curNominal !== (form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa) && (
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:907: const maxFill = form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa;
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:912: ⚡ Bayar Lunas 100% ({formatRp(form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa)})
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:919: {/* DP Balance Banner for POTONG_DP */}
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:920: {form.metode === 'POTONG_DP' && form.invoice_id && (
C:\Users\athia\Documents\00CEPLOK 1\frontend-v2\src\pages\PurchasePaymentsPage.jsx:956: ) : form.metode === 'POTONG_DP' && dpBalance !== null && curNominal > dpBalance ? (
```

---

## 2. `frontend-v2\src\pages\KasKeluarPage.jsx` [FROZEN] (Baris 1–616)
```jsx
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { CurrencyInput } from '../components/ui';
4: // [FULL FROZEN FILE]
5: import { useState, useEffect, useCallback } from 'react';
6: import { Card, DataTable, Button, Modal } from '../components/ui';
7: import CoaSelect from '../components/CoaSelect';
8: import CashDocumentPreviewModal from '../components/CashDocumentPreviewModal';
9: import { useToast } from '../context/ToastContext';
10: import { useDraft } from '../hooks/useDraft';
11: import {
12:   getCashTransactions, getCashTransaction, createCashTransaction,
13:   voidCash, precheckCash, getNextCashNumber,
14:   printCashDisbursement,
15: } from '../api/cash';
16: 
17: const formatDraftTime = (ts) => {
18:   if (!ts) return '';
19:   return new Date(ts).toLocaleString('id-ID', {
20:     day: '2-digit', month: '2-digit', year: 'numeric',
21:     hour: '2-digit', minute: '2-digit', second: '2-digit'
22:   });
23: };
24: 
25: const MODUL = 'KK';
26: 
27: /* ==============================================================================
28:  * [CONSOLIDATED TO src/utils/format]
29:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
30:  * const formatRp = (val) => {
31:  *   const num = parseFloat(val ?? 0);
32:  *   const hasDecimals = num % 1 !== 0;
33:  *   return new Intl.NumberFormat('id-ID', {
34:  *     style: 'currency',
35:  *     currency: 'IDR',
36:  *     minimumFractionDigits: hasDecimals ? 2 : 0,
37:  *     maximumFractionDigits: 2,
38:  *   }).format(num);
39:  * };
40:  * ============================================================================== */
41: 
42: /* ==============================================================================
43:  * [CONSOLIDATED TO src/utils/date]
44:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
45:  * const formatDate = (d) => {
46:  *   if (!d) return '-';
47:  *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
48:  * };
49:  * ============================================================================== */
50: 
51: const today = () => getLocalDateStr();
52: 
53: const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '' });
54: 
55: export default function KasKeluarPage() {
56:   const { toast } = useToast();
57: 
58:   const [rows, setRows]         = useState([]);
59:   const [loading, setLoading]   = useState(true);
60:   const [fromDate, setFromDate] = useState('');
61:   const [toDate, setToDate]     = useState('');
62: 
63:   const [detailOpen, setDetailOpen]       = useState(false);
64:   const [detailData, setDetailData]       = useState(null);
65:   const [detailLoading, setDetailLoading] = useState(false);
66:   const [previewSheetOpen, setPreviewSheetOpen] = useState(false);
67:   const [printOpen, setPrintOpen] = useState(false);
68:   const [printLoading, setPrintLoading] = useState(false);
69: 
70:   const [createOpen, setCreateOpen] = useState(false);
71:   const [saving, setSaving]         = useState(false);
72:   const [nextNum, setNextNum]       = useState('');
73:   const [form, setForm] = useState({
74:     tanggal: today(), keterangan: '', cost_center: '',
75:     lines: [emptyLine(), emptyLine()],
76:   });
77: 
78:   // ── Draft Autosave (Phase 2)
79:   const {
80:     data: draftData,
81:     needsRestore,
82:     lastSavedAt,
83:     saveDraft,
84:     clearDraft,
85:     dismissRestore,
86:   } = useDraft('kas_keluar', 'create');
87: 
88:   useEffect(() => {
89:     if (!createOpen) return;
90:     const hasContent = form.keterangan || form.cost_center || form.lines.some(l => l.coa_kode || l.debit || l.kredit);
91:     if (hasContent) {
92:       saveDraft(form);
93:     }
94:   }, [form, createOpen, saveDraft]);
95: 
96:   const [voidLoading, setVoidLoading] = useState(null);
97: 
98:   const loadRows = useCallback(() => {
99:     setLoading(true);
100:     getCashTransactions(MODUL, fromDate, toDate)
101:       .then((res) => {
102:         // Normalize: backend may return array or { data: [...] }
103:         const arr = Array.isArray(res) ? res : (res?.data ?? []);
104:         setRows(arr);
105:       })
106:       .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
107:       .finally(() => setLoading(false));
108:   }, [fromDate, toDate, toast]);
109: 
110:   useEffect(() => {
111:     const timer = window.setTimeout(loadRows, 0);
112:     return () => window.clearTimeout(timer);
113:   }, [loadRows]);
114: 
115:   useEffect(() => {
116:     if (!createOpen) return;
117:     let cancelled = false;
118:     getNextCashNumber(MODUL, form.tanggal)
119:       .then((r) => { if (!cancelled) setNextNum(r?.next_number || ''); })
120:       .catch(() => { if (!cancelled) setNextNum('(auto)'); });
121:     return () => { cancelled = true; };
122:   }, [createOpen, form.tanggal]);
123: 
124:   const openDetail = (id) => {
125:     setDetailOpen(true); setDetailLoading(true);
126:     getCashTransaction(id)
127:       .then(setDetailData)
128:       .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
129:       .finally(() => setDetailLoading(false));
130:   };
131:   const closeDetail = () => { setDetailOpen(false); setDetailData(null); };
132: 
133:   const openPrint = () => {
134:     setPrintOpen(true);
135:   };
136: 
137:   const handlePrint = async () => {
138:     if (!detailData) return;
139:     setPrintLoading(true);
140:     try {
141:       await printCashDisbursement(detailData.kode);
142:       toast('Bukti Kas/Bank Keluar berhasil dicetak dan dicatat pada audit', 'success');
143:       setPrintOpen(false);
144:     } catch (e) {
145:       toast(e?.message || 'Gagal mencetak Bukti Kas/Bank Keluar', 'error');
146:     } finally {
147:       setPrintLoading(false);
148:     }
149:   };
150: 
151:   const openCreate = () => {
152:     setForm({ tanggal: today(), keterangan: '', cost_center: '', lines: [emptyLine(), emptyLine()] });
153:     setCreateOpen(true);
154:   };
155:   const closeCreate = () => setCreateOpen(false);
156: 
157:   const parseNum = (val) => {
158:     // Handle Indonesian display format "83.333,54" → 83333.54
159:     // and raw format "83333.54" → 83333.54
160:     let s = String(val || 0).trim();
161:     if (s.includes(',')) {
162:       // Display format: dots are thousands-separators, comma is decimal
163:       s = s.replace(/\./g, '').replace(',', '.');
164:     }
165:     return parseFloat(s) || 0;
166:   };
167: 
168:   const setLine = (idx, field, val) =>
169:     setForm((prev) => {
170:       const nextLines = prev.lines.map((l, i) => {
171:         if (i !== idx) return l;
172:         const newLine = { ...l, [field]: val };
173:         // Task 3: Baris 0 adalah Sumber Kas/Bank (Kredit murni), Baris 1+ adalah Alokasi Beban (Debit murni)
174:         if (i === 0) {
175:           newLine.debit = '';
176:         } else {
177:           newLine.kredit = '';
178:         }
179:         return newLine;
180:       });
181: 
182:       // Auto-sync ergonomis: Kredit baris 0 otomatis mengikuti total Debit baris alokasi (idx > 0)
183:       if (idx > 0 && field === 'debit') {
184:         const sumDebit = nextLines.slice(1).reduce((s, l) => s + parseNum(l.debit), 0);
185:         if (sumDebit > 0) {
186:           nextLines[0].kredit = String(sumDebit);
187:         }
188:       }
189: 
190:       return { ...prev, lines: nextLines };
191:     });
192: 
193:   const addLine    = () => setForm((prev) => ({ ...prev, lines: [...prev.lines, emptyLine()] }));
194:   const removeLine = (idx) => setForm((prev) => {
195:     // Baris 0 (Sumber Kas/Bank) tidak boleh dihapus, minimal 2 baris total (1 sumber + 1 alokasi)
196:     if (idx === 0 || prev.lines.length <= 2) return prev;
197:     const nextLines = prev.lines.filter((_, i) => i !== idx);
198:     const sumDebit = nextLines.slice(1).reduce((s, l) => s + parseNum(l.debit), 0);
199:     if (sumDebit > 0) {
200:       nextLines[0].kredit = String(sumDebit);
201:     }
202:     return { ...prev, lines: nextLines };
203:   });
204: 
205:   const totalDebit  = form.lines.reduce((s, l) => s + parseNum(l.debit), 0);
206:   const totalKredit = form.lines.reduce((s, l) => s + parseNum(l.kredit), 0);
207:   const selisih     = Math.abs(totalDebit - totalKredit);
208:   const isBalanced  = totalDebit > 0 && totalKredit > 0 && selisih < 0.001;
209:   const allCoaFilled = form.lines.every((l) => l.coa_kode);
210:   const canSave     = isBalanced && allCoaFilled && form.tanggal && !saving;
211: 
212:   const handleSave = async () => {
213:     if (!canSave) return;
214:     
215:     // Uji 1: Prevent negative nominal
216:     const hasNegative = form.lines.some(l => parseNum(l.debit) < 0 || parseNum(l.kredit) < 0);
217:     if (hasNegative) { toast('Nominal tidak boleh bernilai negatif (minus)', 'error'); return; }
218: 
219:     setSaving(true);
220:     try {
221:       const body = {
222:         tanggal: form.tanggal,
223:         modul: MODUL,
224:         keterangan: form.keterangan,
225:         cost_center: form.cost_center,
226:         lines: form.lines.map((l) => ({
227:           coa_kode: l.coa_kode,
228:           debit: parseNum(l.debit),
229:           kredit: parseNum(l.kredit),
230:           keterangan: l.keterangan || '',
231:         })),
232:       };
233:       const res = await createCashTransaction(body);
234:       await clearDraft();
235:       toast(`Kas Keluar ${res.no_dokumen} berhasil disimpan`, 'success');
236:       closeCreate();
237:       loadRows();
238:     } catch (e) {
239:       toast(e?.message || 'Gagal menyimpan', 'error');
240:     } finally {
241:       setSaving(false);
242:     }
243:   };
244: 
245:   const handleVoid = async (id) => {
246:     setVoidLoading(id);
247:     try {
248:       const pre = await precheckCash(id);
249:       if (!pre.can_delete) { toast(pre.reason || 'Tidak bisa di-void', 'error'); return; }
250:       if (!window.confirm(`Void transaksi ini? Mempengaruhi ${pre.impact?.lines || 0} baris jurnal.`)) return;
251:       await voidCash(id);
252:       toast('Transaksi berhasil di-void', 'success');
253:       loadRows();
254:       if (detailOpen) closeDetail();
255:     } catch (e) {
256:       toast(e?.message || 'Gagal void', 'error');
257:     } finally {
258:       setVoidLoading(null);
259:     }
260:   };
261: 
262:   const inputClass = 'w-full px-4 py-2.5 min-h-[42px] bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-[13px] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)] transition-all';
263: 
264:   const columns = [
265:     { key: 'tanggal',      label: 'Tanggal',      width: '110px', render: (v) => formatDate(v) },
266:     {
267:       key: 'kode', label: 'No Dokumen', width: '180px',
268:       render: (v, row) => (
269:         <button className="text-[var(--color-blue)] hover:underline font-medium text-left" onClick={() => openDetail(row.kode)}>
270:           {v}
271:         </button>
272:       ),
273:     },
274:     {
275:       key: 'keterangan', label: 'Keterangan',
276:       render: (v) => { const t = v || '-'; return t.length > 60 ? t.slice(0, 60) + '…' : t; },
277:     },
278:     { key: 'total_debit',  label: 'Total Debit',  width: '140px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
279:     { key: 'total_kredit', label: 'Total Kredit', width: '140px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
280:     {
281:       key: '_actions', label: '', width: '150px',
282:       render: (_, row) => (
283:         <div className="flex gap-1">
284:           <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
285:           <Button size="sm" variant="ghost" onClick={() => {
286:             getCashTransaction(row.kode).then(data => {
287:               setDetailData(data);
288:               setPreviewSheetOpen(true);
289:             }).catch(e => toast(e?.message || 'Gagal memuat pratinjau', 'error'));
290:           }}>Pratinjau</Button>
291:           <Button size="sm" variant="ghost" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}
292:             className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]">
293:             Void
294:           </Button>
295:         </div>
296:       ),
297:     },
298:   ];
299: 
300:   return (
301:     <div className="space-y-4">
302:       {/* ── Restore Prompt */}
303:       {needsRestore && draftData && (
304:         <div className="p-4 bg-primary/10 border border-primary/30 rounded-xl flex items-center justify-between gap-4">
305:           <div className="flex items-center gap-3">
306:             <div className="p-2 rounded-lg bg-primary/20 text-primary">
307:               <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
308:                 <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
309:               </svg>
310:             </div>
311:             <div>
312:               <div className="text-sm font-semibold text-text">Draf Tersimpan Ditemukan (kas_keluar)</div>
313:               <div className="text-xs text-text-muted">
314:                 Tersimpan lokal: {formatDraftTime(lastSavedAt)}. Apakah Anda ingin melanjutkan draf ini?
315:               </div>
316:             </div>
317:           </div>
318:           <div className="flex items-center gap-2">
319:             <Button variant="secondary" size="sm" onClick={() => clearDraft()}>Buang</Button>
320:             <Button
321:               variant="primary"
322:               size="sm"
323:               onClick={() => {
324:                 setForm(draftData);
325:                 setCreateOpen(true);
326:                 dismissRestore();
327:               }}
328:             >
329:               Lanjutkan
330:             </Button>
331:           </div>
332:         </div>
333:       )}
334: 
335:       <div className="flex items-center justify-between">
336:         <div>
337:           <h2 className="text-2xl font-bold">Kas Keluar</h2>
338:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Pengeluaran kas — modul KK</p>
339:         </div>
340:         <Button onClick={openCreate}>+ Kas Keluar Baru</Button>
341:       </div>
342: 
343:       <Card padding="sm">
344:         <div className="flex items-end gap-3 flex-wrap">
345:           <div>
346:             <label className="block text-xs text-[var(--color-muted)] mb-1">Dari Tanggal</label>
347:             <input type="date" className={`${inputClass} w-full sm:w-40`} value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
348:           </div>
349:           <div>
350:             <label className="block text-xs text-[var(--color-muted)] mb-1">Sampai Tanggal</label>
351:             <input type="date" className={`${inputClass} w-full sm:w-40`} value={toDate} onChange={(e) => setToDate(e.target.value)} />
352:           </div>
353:           <Button variant="secondary" onClick={loadRows}>Cari</Button>
354:           {(fromDate || toDate) && (
355:             <Button variant="ghost" size="sm" onClick={() => { setFromDate(''); setToDate(''); }}>Reset</Button>
356:           )}
357:         </div>
358:       </Card>
359: 
360:       <Card padding="sm">
361:         <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada transaksi. Mulai catat pengeluaran kas pertama Anda dengan menekan '+ Kas Keluar Baru'." />
362:       </Card>
363: 
364:       {/* Detail Modal */}
365:       <Modal isOpen={detailOpen} onClose={closeDetail} title="Detail Kas Keluar" size="lg"
366:         footer={
367:           detailData ? (
368:             <div className="flex items-center justify-end gap-2 w-full">
369:               <Button variant="secondary" size="sm" onClick={() => setPreviewSheetOpen(true)}>
370:                 🧾 Pratinjau Lembar Bukti
371:               </Button>
372:               <Button size="sm" onClick={openPrint}>Cetak PDF</Button>
373:               {!detailData.is_void && (
374:                 <Button variant="danger" size="sm" onClick={() => handleVoid(detailData.kode)} loading={voidLoading === detailData?.kode}>
375:                   Void
376:                 </Button>
377:               )}
378:             </div>
379:           ) : null
380:         }
381:       >
382:         {detailLoading ? (
383:           <div className="text-center text-[var(--color-muted)] py-8">Memuat detail…</div>
384:         ) : detailData ? (
385:           <div className="flex flex-col h-full space-y-4">
386:             <div className="grid grid-cols-2 gap-4 text-sm shrink-0">
387:               <div><span className="text-[var(--color-muted)]">Tanggal</span><div className="font-medium">{formatDate(detailData.tanggal)}</div></div>
388:               <div><span className="text-[var(--color-muted)]">No Dokumen</span><div className="font-medium font-mono-num">{detailData.kode}</div></div>
389:               <div><span className="text-[var(--color-muted)]">Modul</span><div className="font-medium">{detailData.modul}</div></div>
390:               <div><span className="text-[var(--color-muted)]">Keterangan</span><div className="font-medium">{detailData.keterangan || '-'}</div></div>
391:             </div>
392:             <div className="flex-1 min-h-0 overflow-y-auto border border-[var(--color-border)] rounded-md">
393:               <table className="w-full text-sm text-left">
394:                 <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase sticky top-0 z-10 shadow-sm">
395:                   <tr>
396:                     <th className="px-3 py-2 border-b border-[var(--color-border)]">Pilih Akun</th>
397:                     <th className="px-3 py-2 border-b border-[var(--color-border)]">Nama Akun</th>
398:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Debit</th>
399:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Kredit</th>
400:                     <th className="px-3 py-2 border-b border-[var(--color-border)]">Keterangan</th>
401:                   </tr>
402:                 </thead>
403:                 <tbody>
404:                   {(detailData.lines || []).map((l, i) => (
405:                     <tr key={i} className="border-b border-[var(--color-border)]">
406:                       <td className="px-3 py-2 font-mono-num">{l.coa_kode}</td>
407:                       <td className="px-3 py-2">{l.coa_nama || '-'}</td>
408:                       <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.debit) > 0 ? formatRp(l.debit) : ''}</td>
409:                       <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.kredit) > 0 ? formatRp(l.kredit) : ''}</td>
410:                       <td className="px-3 py-2 text-[var(--color-muted)]">{l.keterangan || ''}</td>
411:                     </tr>
412:                   ))}
413:                 </tbody>
414:                 <tfoot className="font-semibold bg-[var(--color-bg)]">
415:                   <tr>
416:                     <td colSpan={2} className="px-3 py-2 text-right">Total</td>
417:                     <td className="px-3 py-2 text-right font-mono-num">
418:                       {formatRp((detailData.lines || []).reduce((s, l) => s + parseFloat(l.debit || 0), 0))}
419:                     </td>
420:                     <td className="px-3 py-2 text-right font-mono-num">
421:                       {formatRp((detailData.lines || []).reduce((s, l) => s + parseFloat(l.kredit || 0), 0))}
422:                     </td>
423:                     <td></td>
424:                   </tr>
425:                 </tfoot>
426:               </table>
427:             </div>
428:           </div>
429:         ) : null}
430:       </Modal>
431: 
432:       <Modal
433:         isOpen={printOpen}
434:         onClose={() => !printLoading && setPrintOpen(false)}
435:         title="Cetak Bukti Kas/Bank Keluar"
436:         size="sm"
437:         footer={
438:           <div className="flex items-center justify-end gap-2 w-full">
439:             <Button variant="secondary" onClick={() => setPrintOpen(false)} disabled={printLoading}>Batal</Button>
440:             <Button onClick={handlePrint} loading={printLoading} disabled={printLoading}>Cetak PDF</Button>
441:           </div>
442:         }
443:       >
444:         <p className="text-sm text-[var(--color-muted)]">
445:           Cetak dokumen resmi untuk bukti pengeluaran <span className="font-mono-num font-semibold text-[var(--color-fg)]">{detailData?.kode}</span>? Identitas pencetak dicatat otomatis dari sesi login aktif.
446:         </p>
447:       </Modal>
448: 
449:       {/* Create Modal */}
450:       <Modal isOpen={createOpen} onClose={closeCreate} title="Kas Keluar Baru" size="2xl" fullHeight={true} closeOnBackdrop={false}
451:         footer={
452:           <div className="flex items-center gap-4 w-full">
453:             <div className="flex-1 text-sm bg-[var(--color-bg)] px-4 py-2 rounded-lg border border-[var(--color-border)] shadow-sm inline-flex items-center w-fit">
454:               <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mr-2">Debit:</span>
455:               <span className="font-mono-num font-bold text-[var(--color-blue-dark)] text-[15px]">{formatRp(totalDebit)}</span>
456:               <span className="mx-3 text-[var(--color-muted)] opacity-50">|</span>
457:               <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mr-2">Kredit:</span>
458:               <span className="font-mono-num font-bold text-[var(--color-blue-dark)] text-[15px]">{formatRp(totalKredit)}</span>
459:               {selisih > 0.01 && <span className="ml-3 text-[var(--color-red)] text-[11px] font-bold tracking-wider uppercase bg-[var(--color-red-light)] px-2 py-0.5 rounded-md">(Selisih: {formatRp(selisih)})</span>}
460:               {isBalanced && <span className="ml-3 text-[var(--color-green-dark)] bg-[var(--color-green-light)] px-2 py-0.5 rounded-md text-[11px] font-bold tracking-wider uppercase shadow-sm">✓ Balanced</span>}
461:             </div>
462:             <Button variant="secondary" onClick={closeCreate}>Batal</Button>
463:             <Button onClick={handleSave} loading={saving} disabled={!canSave || saving}>Simpan</Button>
464:           </div>
465:         }
466:       >
467:         <fieldset disabled={saving} className="border-none p-0 m-0 w-full h-full flex flex-col min-h-0">
468:         <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 min-h-0">
469:           {/* KIRI: HEADER DOKUMEN */}
470:           <div className="lg:col-span-3 space-y-5 bg-[var(--color-bg)] p-5 rounded-xl border border-[var(--color-border)] self-start sticky top-0 shadow-sm">
471:             <h3 className="text-[13px] uppercase tracking-wider font-bold border-b border-[var(--color-border)] pb-2 text-[var(--color-text)]">
472:               Informasi Dokumen
473:             </h3>
474:             <div>
475:               <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1.5">Tanggal *</label>
476:               <input type="date" className={inputClass} value={form.tanggal}
477:                 onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))} />
478:             </div>
479:             <div>
480:               <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1.5">No Dokumen</label>
481:               <input type="text" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed font-mono-num text-[var(--color-muted)] font-medium`}
482:                 value={nextNum || '(auto-generated)'} readOnly />
483:             </div>
484:             <div>
485:               <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1.5">Keterangan</label>
486:               <textarea rows="3" className={`${inputClass} resize-none placeholder-[var(--color-muted)]`} value={form.keterangan} placeholder="Tuliskan detail pengeluaran kas..."
487:                 onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
488:             </div>
489:           </div>
490: 
491:           {/* KANAN: BARIS JURNAL */}
492:           <div className="lg:col-span-9 flex flex-col h-full min-h-0">
493:             <div className="flex items-center justify-between mb-2 shrink-0">
494:               <span className="text-sm font-semibold">Baris Jurnal</span>
495:               <Button size="sm" variant="secondary" onClick={addLine}>+ Baris</Button>
496:             </div>
497:             <div className="flex-1 min-h-0 overflow-auto bg-[var(--color-card)] rounded-xl border border-[var(--color-border)] shadow-sm">
498:               <table className="w-full text-sm relative">
499:                 <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)] sticky top-0 z-10 shadow-sm">
500:                   <tr>
501:                     <th className="px-2 py-2 text-left" style={{ minWidth: 280 }}>Pilih Akun</th>
502:                     <th className="px-2 py-2 text-right" style={{ minWidth: 150 }}>Debit (Pengeluaran)</th>
503:                     <th className="px-2 py-2 text-right" style={{ minWidth: 150 }}>Kredit (Kas/Bank)</th>
504:                     <th className="px-2 py-2 text-left" style={{ minWidth: 220 }}>Keterangan</th>
505:                     <th className="px-2 py-2" style={{ width: 45 }}></th>
506:                   </tr>
507:                 </thead>
508:                 <tbody>
509:                   {form.lines.map((line, idx) => {
510:                     const isSourceLine = idx === 0;
511:                     return (
512:                       <tr key={idx} className={`border-b border-[var(--color-border)] group transition-all duration-200 ${isSourceLine ? 'bg-amber-500/5 dark:bg-amber-500/10' : ''}`}>
513:                         <td className="px-2 py-1.5">
514:                           <div className="flex items-center gap-1.5">
515:                             {isSourceLine ? (
516:                               <span className="text-[10px] font-bold text-amber-700 dark:text-amber-300 bg-amber-500/20 px-1.5 py-0.5 rounded shrink-0" title="Akun Kas/Bank sumber pengeluaran dana">
517:                                 KAS/BANK
518:                               </span>
519:                             ) : (
520:                               <span className="text-[10px] font-bold text-blue-700 dark:text-blue-300 bg-blue-500/20 px-1.5 py-0.5 rounded shrink-0" title="Akun alokasi beban/biaya/aset">
521:                                 ALOKASI #{idx}
522:                               </span>
523:                             )}
524:                             <div className="flex-1 min-w-0">
525:                               <CoaSelect 
526:                                 value={line.coa_kode} 
527:                                 onChange={(v) => setLine(idx, 'coa_kode', v)}
528:                                 filterType={isSourceLine ? "CASH_BANK" : "CASH_OUT_ALLOCATION"}
529:                               />
530:                             </div>
531:                           </div>
532:                         </td>
533:                         <td className="px-2 py-1.5">
534:                           {isSourceLine ? (
535:                             <input 
536:                               disabled 
537:                               className={`${inputClass} px-2 py-1 text-[13px] text-center font-mono-num bg-[var(--color-bg)] opacity-40 cursor-not-allowed`}
538:                               value="" 
539:                               placeholder="— Terkunci —" 
540:                               title="Akun Kas/Bank pengeluaran tidak boleh berada di posisi Debit"
541:                             />
542:                           ) : (
543:                             <CurrencyInput 
544:                               allowDecimal={true} 
545:                               min="0" 
546:                               step="any" 
547:                               className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
548:                               value={line.debit} 
549:                               onChange={(e) => setLine(idx, 'debit', e.target.value)} 
550:                               placeholder="0" 
551:                             />
552:                           )}
553:                         </td>
554:                         <td className="px-2 py-1.5">
555:                           {isSourceLine ? (
556:                             <CurrencyInput 
557:                               allowDecimal={true} 
558:                               min="0" 
559:                               step="any" 
560:                               className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num font-bold text-amber-600 dark:text-amber-400 border-amber-300 dark:border-amber-700 transition-colors`}
561:                               value={line.kredit} 
562:                               onChange={(e) => setLine(idx, 'kredit', e.target.value)} 
563:                               placeholder="0" 
564:                             />
565:                           ) : (
566:                             <input 
567:                               disabled 
568:                               className={`${inputClass} px-2 py-1 text-[13px] text-center font-mono-num bg-[var(--color-bg)] opacity-40 cursor-not-allowed`}
569:                               value="" 
570:                               placeholder="— Terkunci —" 
571:                               title="Rincian alokasi beban/biaya wajib berada di posisi Debit"
572:                             />
573:                           )}
574:                         </td>
575:                         <td className="px-2 py-1.5">
576:                           <input 
577:                             type="text" 
578:                             className={`${inputClass} px-2 py-1 text-[13px] border-transparent group-hover:border-[var(--color-border)] transition-colors`} 
579:                             value={line.keterangan}
580:                             onChange={(e) => setLine(idx, 'keterangan', e.target.value)} 
581:                             placeholder={isSourceLine ? "Pengeluaran kas/bank..." : "Keterangan rincian..."} 
582:                           />
583:                         </td>
584:                         <td className="px-2 py-1.5 text-center">
585:                           {!isSourceLine && form.lines.length > 2 && (
586:                             <button 
587:                               className="text-[var(--color-muted)] hover:text-[var(--color-red)] transition-colors font-bold px-2 py-1 rounded hover:bg-[var(--color-red-light)]"
588:                               onClick={() => removeLine(idx)} 
589:                               title="Hapus baris alokasi"
590:                             >
591:                               ×
592:                             </button>
593:                           )}
594:                         </td>
595:                       </tr>
596:                     );
597:                   })}
598:                 </tbody>
599:               </table>
600:             </div>
601:           </div>
602:         </div>
603:         </fieldset>
604:       </Modal>
605: 
606:       {/* Modal Pratinjau Bukti Kas Keluar (A5 Landscape Screen-First) */}
607:       <CashDocumentPreviewModal
608:         isOpen={previewSheetOpen}
609:         onClose={() => setPreviewSheetOpen(false)}
610:         data={detailData}
611:         type="KK"
612:         onPrinted={loadRows}
613:       />
614:     </div>
615:   );
616: }
```

---

## 3. `frontend-v2\src\pages\JournalPage.jsx` [FROZEN] (Baris 1–731)
```jsx
1: import { getLocalDateStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { CurrencyInput } from '../components/ui';
4: import { useState, useEffect, useCallback } from 'react';
5: import { Card, DataTable, Button, Modal } from '../components/ui';
6: import CoaSelect from '../components/CoaSelect';
7: import { useToast } from '../context/ToastContext';
8: import { useDraft } from '../hooks/useDraft';
9: import {
10:   getJournals, getJournal, createJournal,
11:   deleteJournal, precheckJournal, getNextNumber,
12:   previewJournalVoucher, printJournalVoucher
13: } from '../api/journal';
14: import { getProjects } from '../api/project';
15: 
16: const formatDraftTime = (ts) => {
17:   if (!ts) return '';
18:   return new Date(ts).toLocaleString('id-ID', {
19:     day: '2-digit', month: '2-digit', year: 'numeric',
20:     hour: '2-digit', minute: '2-digit', second: '2-digit'
21:   });
22: };
23: 
24: /* ==============================================================================
25:  * [CONSOLIDATED TO src/utils/format]
26:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
27:  * const formatRp = (val) => {
28:  *   const num = parseFloat(val ?? 0);
29:  *   return new Intl.NumberFormat('id-ID', {
30:  *     style: 'currency', currency: 'IDR',
31:  *     minimumFractionDigits: 0, maximumFractionDigits: 0
32:  *   }).format(num);
33:  * };
34:  * ============================================================================== */
35: 
36: /* ==============================================================================
37:  * [CONSOLIDATED TO src/utils/date]
38:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
39:  * const formatDate = (d) => {
40:  *   if (!d) return '-';
41:  *   const dt = new Date(d);
42:  *   return dt.toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
43:  * };
44:  * ============================================================================== */
45: 
46: const today = () => getLocalDateStr();
47: 
48: const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '', cost_center: '' });
49: 
50: // ─────────────────────────────────────────────
51: // MAIN PAGE
52: // ─────────────────────────────────────────────
53: export default function JournalPage() {
54:   const { toast } = useToast();
55: 
56:   // ── List state
57:   const [journals, setJournals] = useState([]);
58:   const [loading, setLoading] = useState(true);
59:   const [fromDate, setFromDate] = useState('');
60:   const [toDate, setToDate] = useState('');
61:   const [filterModul, setFilterModul] = useState('');
62:   const [projects, setProjects] = useState([]);
63: 
64:   useEffect(() => {
65:     getProjects()
66:       .then((res) => setProjects(Array.isArray(res) ? res : (res?.data || [])))
67:       .catch(() => {});
68:   }, []);
69: 
70:   // ── Detail modal
71:   const [detailOpen, setDetailOpen] = useState(false);
72:   const [detailData, setDetailData] = useState(null);
73:   const [detailLoading, setDetailLoading] = useState(false);
74:   const [previewLoading, setPreviewLoading] = useState(false);
75:   const [printOpen, setPrintOpen] = useState(false);
76:   const [printLoading, setPrintLoading] = useState(false);
77: 
78:   // ── Create modal
79:   const [createOpen, setCreateOpen] = useState(false);
80:   const [saving, setSaving] = useState(false);
81:   const [nextNum, setNextNum] = useState('');
82:   const [form, setForm] = useState({
83:     tanggal: today(),
84:     keterangan: '',
85:     cost_center: '',
86:     lines: [emptyLine(), emptyLine()],
87:   });
88: 
89:   // ── Draft Autosave (Phase 2)
90:   const {
91:     data: draftData,
92:     needsRestore,
93:     lastSavedAt,
94:     saveDraft,
95:     clearDraft,
96:     dismissRestore,
97:   } = useDraft('journal', 'create');
98: 
99:   useEffect(() => {
100:     if (!createOpen) return;
101:     const hasContent = form.keterangan || form.cost_center || form.lines.some(l => l.coa_kode || l.debit || l.kredit || l.cost_center);
102:     if (hasContent) {
103:       saveDraft(form);
104:     }
105:   }, [form, createOpen, saveDraft]);
106: 
107:   // ── Void state
108:   const [voidLoading, setVoidLoading] = useState(null);
109: 
110:   // ── Load journals
111:   const loadJournals = useCallback(() => {
112:     setLoading(true);
113:     getJournals(filterModul, fromDate, toDate)
114:       .then(setJournals)
115:       .catch((e) => toast(e?.message || 'Gagal memuat jurnal', 'error'))
116:       .finally(() => setLoading(false));
117:   }, [filterModul, fromDate, toDate, toast]);
118: 
119:   useEffect(() => {
120:     const timer = window.setTimeout(loadJournals, 0);
121:     return () => window.clearTimeout(timer);
122:   }, [loadJournals]);
123: 
124:   // ── Load next number when create modal opens or tanggal changes
125:   useEffect(() => {
126:     if (!createOpen) return;
127:     getNextNumber('JU', form.tanggal)
128:       .then((r) => setNextNum(r.next_number || ''))
129:       .catch(() => setNextNum('(auto)'));
130:   }, [createOpen, form.tanggal]);
131: 
132:   // ── Detail
133:   const openDetail = (id) => {
134:     setDetailOpen(true);
135:     setDetailLoading(true);
136:     getJournal(id)
137:       .then(setDetailData)
138:       .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
139:       .finally(() => setDetailLoading(false));
140:   };
141: 
142:   const closeDetail = () => { setDetailOpen(false); setDetailData(null); };
143: 
144:   const handlePreview = async () => {
145:     if (!detailData) return;
146:     setPreviewLoading(true);
147:     try {
148:       await previewJournalVoucher(detailData.kode || detailData.no_dokumen);
149:     } catch (e) {
150:       toast(e?.message || 'Gagal membuat preview PDF', 'error');
151:     } finally {
152:       setPreviewLoading(false);
153:     }
154:   };
155: 
156:   const openPrint = () => {
157:     setPrintOpen(true);
158:   };
159: 
160:   const handlePrint = async () => {
161:     if (!detailData) return;
162:     setPrintLoading(true);
163:     try {
164:       await printJournalVoucher(detailData.kode || detailData.no_dokumen);
165:       toast('Bukti Memorial berhasil dicetak dan dicatat pada audit', 'success');
166:       setPrintOpen(false);
167:     } catch (e) {
168:       toast(e?.message || 'Gagal mencetak Bukti Memorial', 'error');
169:     } finally {
170:       setPrintLoading(false);
171:     }
172:   };
173: 
174:   // ── Create
175:   const openCreate = () => {
176:     setForm({ tanggal: today(), keterangan: '', cost_center: '', lines: [emptyLine(), emptyLine()] });
177:     setCreateOpen(true);
178:   };
179: 
180:   const closeCreate = () => { setCreateOpen(false); };
181: 
182:   const setLine = (idx, field, val) => {
183:     setForm((prev) => {
184:       const lines = prev.lines.map((l, i) => (i === idx ? { ...l, [field]: val } : l));
185:       return { ...prev, lines };
186:     });
187:   };
188: 
189:   const addLine = () => setForm((prev) => ({ ...prev, lines: [...prev.lines, emptyLine()] }));
190: 
191:   const removeLine = (idx) => {
192:     setForm((prev) => {
193:       if (prev.lines.length <= 2) return prev;
194:       return { ...prev, lines: prev.lines.filter((_, i) => i !== idx) };
195:     });
196:   };
197: 
198:   const totalDebit  = form.lines.reduce((s, l) => s + (parseFloat(l.debit) || 0), 0);
199:   const totalKredit = form.lines.reduce((s, l) => s + (parseFloat(l.kredit) || 0), 0);
200:   const selisih     = Math.abs(totalDebit - totalKredit);
201:   const isBalanced  = totalDebit > 0 && totalKredit > 0 && selisih < 0.01;
202:   const allCoaFilled = form.lines.every((l) => l.coa_kode);
203:   const canSave = isBalanced && allCoaFilled && form.tanggal && !saving;
204: 
205:   const handleSave = async () => {
206:     if (!canSave) return;
207:     
208:     // Uji 1: Prevent negative nominal
209:     const hasNegative = form.lines.some(l => parseFloat(l.debit) < 0 || parseFloat(l.kredit) < 0);
210:     if (hasNegative) { toast('Nominal tidak boleh bernilai negatif (minus)', 'error'); return; }
211: 
212:     setSaving(true);
213:     try {
214:       const body = {
215:         tanggal: form.tanggal,
216:         modul: 'JU',
217:         keterangan: form.keterangan,
218:         cost_center: form.cost_center || null,
219:         lines: form.lines.map((l) => ({
220:           coa_kode: l.coa_kode,
221:           debit: parseFloat(l.debit) || 0,
222:           kredit: parseFloat(l.kredit) || 0,
223:           keterangan: l.keterangan || '',
224:           cost_center: l.cost_center || null,
225:         })),
226:       };
227:       const res = await createJournal(body);
228:       await clearDraft();
229:       toast(`Jurnal ${res.no_dokumen} berhasil dibuat`, 'success');
230:       closeCreate();
231:       loadJournals();
232:     } catch (e) {
233:       toast(e?.message || 'Gagal menyimpan jurnal', 'error');
234:     } finally {
235:       setSaving(false);
236:     }
237:   };
238: 
239:   // ── Void
240:   const handleVoid = async (id) => {
241:     setVoidLoading(id);
242:     try {
243:       const pre = await precheckJournal(id);
244:       if (!pre.can_delete) {
245:         toast(pre.reason || 'Jurnal tidak bisa di-void', 'error');
246:         return;
247:       }
248:       const confirmed = window.confirm(
249:         `Void jurnal ini? Akan mempengaruhi ${pre.impact?.lines || 0} baris jurnal.`
250:       );
251:       if (!confirmed) return;
252:       await deleteJournal(id);
253:       toast('Jurnal berhasil di-void', 'success');
254:       loadJournals();
255:       if (detailOpen) closeDetail();
256:     } catch (e) {
257:       toast(e?.message || 'Gagal void jurnal', 'error');
258:     } finally {
259:       setVoidLoading(null);
260:     }
261:   };
262: 
263:   // ── Table columns
264:   const columns = [
265:     {
266:       key: 'tanggal', label: 'Tanggal', width: '110px',
267:       render: (v) => formatDate(v),
268:     },
269:     {
270:       key: 'kode', label: 'No Dokumen', width: '180px',
271:       render: (v, row) => (
272:         <button
273:           className="text-[var(--color-blue)] hover:underline font-medium text-left"
274:           onClick={() => openDetail(row.kode)}
275:         >
276:           {v}
277:         </button>
278:       ),
279:     },
280:     {
281:       key: 'modul', label: 'Modul', width: '80px',
282:       render: (v) => (
283:         <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]">
284:           {v}
285:         </span>
286:       ),
287:     },
288:     {
289:       key: 'keterangan', label: 'Keterangan',
290:       render: (v) => {
291:         const txt = v || '-';
292:         return txt.length > 50 ? txt.slice(0, 50) + '…' : txt;
293:       },
294:     },
295:     {
296:       key: 'lines', label: 'Akun (Debit / Kredit)', width: '260px',
297:       render: (_, row) => {
298:         const dLines = (row.lines || []).filter(l => Number(l.debit) > 0);
299:         const kLines = (row.lines || []).filter(l => Number(l.kredit) > 0);
300: 
301:         if (dLines.length === 0 && kLines.length === 0) {
302:           return <span className="text-[var(--color-muted)] text-xs">-</span>;
303:         }
304: 
305:         const primaryDebit = dLines[0];
306:         const primaryKredit = kLines[0];
307: 
308:         return (
309:           <div className="text-xs space-y-1 py-0.5 leading-tight">
310:             {primaryDebit && (
311:               <div className="flex items-center gap-1.5 text-[var(--color-text)] truncate" title={`Debit: ${primaryDebit.coa_kode} - ${primaryDebit.coa_nama}`}>
312:                 <span className="font-semibold text-emerald-600 dark:text-emerald-400 shrink-0 font-mono text-[10px] bg-emerald-50 dark:bg-emerald-950/50 px-1 py-0.5 rounded border border-emerald-200 dark:border-emerald-800/40">D</span>
313:                 <span className="font-mono text-[11px] text-[var(--color-muted)] shrink-0">{primaryDebit.coa_kode}</span>
314:                 <span className="truncate">{primaryDebit.coa_nama}</span>
315:                 {dLines.length > 1 && <span className="text-[10px] text-[var(--color-muted)] font-medium shrink-0">+{dLines.length - 1}</span>}
316:               </div>
317:             )}
318:             {primaryKredit && (
319:               <div className="flex items-center gap-1.5 text-[var(--color-text)] truncate" title={`Kredit: ${primaryKredit.coa_kode} - ${primaryKredit.coa_nama}`}>
320:                 <span className="font-semibold text-blue-600 dark:text-blue-400 shrink-0 font-mono text-[10px] bg-blue-50 dark:bg-blue-950/50 px-1 py-0.5 rounded border border-blue-200 dark:border-blue-800/40">K</span>
321:                 <span className="font-mono text-[11px] text-[var(--color-muted)] shrink-0">{primaryKredit.coa_kode}</span>
322:                 <span className="truncate">{primaryKredit.coa_nama}</span>
323:                 {kLines.length > 1 && <span className="text-[10px] text-[var(--color-muted)] font-medium shrink-0">+{kLines.length - 1}</span>}
324:               </div>
325:             )}
326:           </div>
327:         );
328:       },
329:     },
330:     {
331:       key: 'total_debit', label: 'Nominal', width: '130px', align: 'right',
332:       render: (v) => <span className="font-mono-num font-semibold text-right block">{formatRp(v)}</span>,
333:     },
334:     {
335:       key: '_actions', label: '', width: '130px',
336:       render: (_, row) => {
337:         const isVoid = row.is_void || (row.void_at && row.void_at !== '');
338:         if (isVoid) {
339:           return (
340:             <div className="flex items-center justify-end gap-1">
341:               <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
342:               <span className="text-[10px] font-semibold text-red-600 bg-red-50 dark:bg-red-950/40 px-1.5 py-0.5 rounded border border-red-200 dark:border-red-900/40 select-none">
343:                 VOID
344:               </span>
345:             </div>
346:           );
347:         }
348:         const isManualJournal = row.modul === 'JU' || row.source_type === 'journal_api';
349:         return (
350:           <div className="flex items-center justify-end gap-1">
351:             <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
352:             {isManualJournal ? (
353:               <Button
354:                 size="sm" variant="ghost"
355:                 onClick={() => handleVoid(row.kode)}
356:                 loading={voidLoading === row.kode}
357:                 className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]"
358:               >
359:                 Void
360:               </Button>
361:             ) : (
362:               <span
363:                 className="text-[10px] font-medium text-[var(--color-muted)] bg-[var(--color-bg)] border border-[var(--color-border)] px-1.5 py-0.5 rounded cursor-not-allowed select-none inline-block whitespace-nowrap"
364:                 title={`Transaksi dari modul ${row.modul}. Pembatalan wajib dilakukan di modul asalnya.`}
365:               >
366:                 Modul {row.modul}
367:               </span>
368:             )}
369:           </div>
370:         );
371:       },
372:     },
373:   ];
374: 
375:   // ── Input style helper
376:   const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
377: 
378:   // ───────────────────────────── RENDER ──────────────────────────────
379:   return (
380:     <div className="space-y-4">
381:       {/* ── Restore Prompt */}
382:       {needsRestore && draftData && (
383:         <div className="p-4 bg-primary/10 border border-primary/30 rounded-xl flex items-center justify-between gap-4">
384:           <div className="flex items-center gap-3">
385:             <div className="p-2 rounded-lg bg-primary/20 text-primary">
386:               <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
387:                 <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
388:               </svg>
389:             </div>
390:             <div>
391:               <div className="text-sm font-semibold text-text">Draf Tersimpan Ditemukan (journal)</div>
392:               <div className="text-xs text-text-muted">
393:                 Tersimpan lokal: {formatDraftTime(lastSavedAt)}. Apakah Anda ingin melanjutkan draf ini?
394:               </div>
395:             </div>
396:           </div>
397:           <div className="flex items-center gap-2">
398:             <Button variant="secondary" size="sm" onClick={() => clearDraft()}>Buang</Button>
399:             <Button
400:               variant="primary"
401:               size="sm"
402:               onClick={() => {
403:                 setForm(draftData);
404:                 setCreateOpen(true);
405:                 dismissRestore();
406:               }}
407:             >
408:               Lanjutkan
409:             </Button>
410:           </div>
411:         </div>
412:       )}
413: 
414:       {/* ── Header */}
415:       <div className="flex items-center justify-between">
416:         <h2 className="text-2xl font-bold">Jurnal Umum</h2>
417:         <Button onClick={openCreate}>+ Jurnal Baru</Button>
418:       </div>
419: 
420:       {/* ── Filter Bar */}
421:       <Card padding="sm">
422:         <div className="flex items-end gap-3 flex-wrap">
423:           <div>
424:             <label className="block text-xs text-[var(--color-muted)] mb-1">Modul Transaksi</label>
425:             <select
426:               className={inputClass}
427:               style={{ width: 180 }}
428:               value={filterModul}
429:               onChange={(e) => setFilterModul(e.target.value)}
430:             >
431:               <option value="">Semua Modul</option>
432:               <option value="JU">JU (Jurnal Umum Manual)</option>
433:               <option value="KASBON">KASBON</option>
434:               <option value="KASKECIL">KAS KECIL</option>
435:               <option value="TAX">TAX (Setoran Pajak/BPJS)</option>
436:               <option value="BANK">BANK (Perbankan)</option>
437:               <option value="PURCHASE">PURCHASE (Pembelian)</option>
438:               <option value="PURCHASE_PAYMENT">PURCHASE PAYMENT (Pelunasan)</option>
439:               <option value="SALES">SALES (Penjualan)</option>
440:               <option value="SALES_RECEIPT">SALES RECEIPT (Penerimaan)</option>
441:               <option value="GAJI">GAJI (Gaji Kantor)</option>
442:               <option value="UPAH">UPAH (Upah Lapangan)</option>
443:             </select>
444:           </div>
445:           <div>
446:             <label className="block text-xs text-[var(--color-muted)] mb-1">Dari Tanggal</label>
447:             <input type="date" className={inputClass} style={{ width: 160 }} value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
448:           </div>
449:           <div>
450:             <label className="block text-xs text-[var(--color-muted)] mb-1">Sampai Tanggal</label>
451:             <input type="date" className={inputClass} style={{ width: 160 }} value={toDate} onChange={(e) => setToDate(e.target.value)} />
452:           </div>
453:           <Button variant="secondary" onClick={loadJournals}>Cari</Button>
454:           {(fromDate || toDate || filterModul) && (
455:             <Button variant="ghost" size="sm" onClick={() => { setFromDate(''); setToDate(''); setFilterModul(''); }}>
456:               Reset
457:             </Button>
458:           )}
459:         </div>
460:       </Card>
461: 
462:       {/* ── Tabel */}
463:       <Card padding="sm">
464:         <DataTable columns={columns} data={journals} loading={loading} emptyText="Belum ada data jurnal umum." />
465:       </Card>
466: 
467:       {/* ── Detail Modal */}
468:       <Modal isOpen={detailOpen} onClose={closeDetail} title="Detail Jurnal" size="lg"
469:         footer={
470:           detailData ? (
471:             <div className="flex items-center justify-end gap-2 w-full">
472:               <Button variant="secondary" size="sm" onClick={handlePreview} loading={previewLoading}>
473:                 Unduh Preview
474:               </Button>
475:               <Button size="sm" onClick={openPrint}>Cetak PDF</Button>
476:               {!detailData.is_void && (
477:                 (detailData.modul === 'JU' || detailData.source_type === 'journal_api') ? (
478:                   <Button variant="danger" size="sm" onClick={() => handleVoid(detailData.kode)} loading={voidLoading === detailData?.kode}>
479:                     Void Jurnal
480:                   </Button>
481:                 ) : (
482:                   <span
483:                     className="text-xs font-medium text-[var(--color-muted)] bg-[var(--color-bg)] border border-[var(--color-border)] px-2.5 py-1.5 rounded cursor-not-allowed select-none"
484:                     title={`Transaksi berasal dari modul ${detailData.modul}. Pembatalan wajib dilakukan di modul asalnya.`}
485:                   >
486:                     Batal di Modul {detailData.modul}
487:                   </span>
488:                 )
489:               )}
490:             </div>
491:           ) : null
492:         }
493:       >
494:         {detailLoading ? (
495:           <div className="text-center text-[var(--color-muted)] py-8">Memuat detail…</div>
496:         ) : detailData ? (
497:           <div className="space-y-4">
498:             <div className="grid grid-cols-2 gap-4 text-sm">
499:               <div>
500:                 <span className="text-[var(--color-muted)]">Tanggal</span>
501:                 <div className="font-medium">{formatDate(detailData.tanggal)}</div>
502:               </div>
503:               <div>
504:                 <span className="text-[var(--color-muted)]">No Dokumen</span>
505:                 <div className="font-medium font-mono-num">{detailData.kode}</div>
506:               </div>
507:               <div>
508:                 <span className="text-[var(--color-muted)]">Modul</span>
509:                 <div className="font-medium">{detailData.modul}</div>
510:               </div>
511:               <div>
512:                 <span className="text-[var(--color-muted)]">Keterangan</span>
513:                 <div className="font-medium">{detailData.keterangan || '-'}</div>
514:               </div>
515:             </div>
516: 
517:             <div className="overflow-x-auto">
518:               <table className="w-full text-sm text-left">
519:                 <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase">
520:                   <tr>
521:                     <th className="px-3 py-2 border-b border-[var(--color-border)]">COA</th>
522:                     <th className="px-3 py-2 border-b border-[var(--color-border)]">Nama Akun</th>
523:                     <th className="px-3 py-2 border-b border-[var(--color-border)]">Proyek</th>
524:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Debit</th>
525:                     <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Kredit</th>
526:                     <th className="px-3 py-2 border-b border-[var(--color-border)]">Keterangan</th>
527:                   </tr>
528:                 </thead>
529:                 <tbody>
530:                   {(detailData.lines || []).map((l, i) => (
531:                     <tr key={i} className="border-b border-[var(--color-border)]">
532:                       <td className="px-3 py-2 font-mono-num">{l.coa_kode}</td>
533:                       <td className="px-3 py-2">{l.coa_nama || '-'}</td>
534:                       <td className="px-3 py-2">
535:                         {l.cost_center ? (
536:                           <span className="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800/40">
537:                             {l.cost_center}
538:                           </span>
539:                         ) : '-'}
540:                       </td>
541:                       <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.debit) > 0 ? formatRp(l.debit) : ''}</td>
542:                       <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.kredit) > 0 ? formatRp(l.kredit) : ''}</td>
543:                       <td className="px-3 py-2 text-[var(--color-muted)]">{l.keterangan || ''}</td>
544:                     </tr>
545:                   ))}
546:                 </tbody>
547:                 <tfoot className="font-semibold bg-[var(--color-bg)]">
548:                   <tr>
549:                     <td colSpan={3} className="px-3 py-2 text-right">Total</td>
550:                     <td className="px-3 py-2 text-right font-mono-num">
551:                       {formatRp((detailData.lines || []).reduce((s, l) => s + parseFloat(l.debit || 0), 0))}
552:                     </td>
553:                     <td className="px-3 py-2 text-right font-mono-num">
554:                       {formatRp((detailData.lines || []).reduce((s, l) => s + parseFloat(l.kredit || 0), 0))}
555:                     </td>
556:                     <td></td>
557:                   </tr>
558:                 </tfoot>
559:               </table>
560:             </div>
561:           </div>
562:         ) : null}
563:       </Modal>
564: 
565:       <Modal
566:         isOpen={printOpen}
567:         onClose={() => !printLoading && setPrintOpen(false)}
568:         title="Cetak Bukti Memorial"
569:         size="sm"
570:         footer={
571:           <div className="flex items-center justify-end gap-2 w-full">
572:             <Button variant="secondary" onClick={() => setPrintOpen(false)} disabled={printLoading}>Batal</Button>
573:             <Button onClick={handlePrint} loading={printLoading} disabled={printLoading}>Cetak PDF</Button>
574:           </div>
575:         }
576:       >
577:         <div className="text-sm text-[var(--color-muted)]">
578:           Dokumen Bukti Memorial akan dicetak secara resmi. Identitas pencetak dicatat otomatis dari sesi login aktif.
579:         </div>
580:       </Modal>
581: 
582:       {/* ── Create Modal */}
583:       <Modal isOpen={createOpen} onClose={closeCreate} title="Jurnal Baru" size="xl" closeOnBackdrop={false}
584:         footer={
585:           <div className="flex items-center gap-4 w-full">
586:             <div className="flex-1 text-sm">
587:               <span className="text-[var(--color-muted)]">Debit: </span>
588:               <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatRp(totalDebit)}</span>
589:               <span className="mx-2 text-[var(--color-muted)]">|</span>
590:               <span className="text-[var(--color-muted)]">Kredit: </span>
591:               <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatRp(totalKredit)}</span>
592:               {selisih > 0.01 && (
593:                 <span className="ml-2 text-[var(--color-red)] text-xs font-semibold">
594:                   (Selisih: {formatRp(selisih)})
595:                 </span>
596:               )}
597:               {isBalanced && (
598:                 <span className="ml-2 text-[var(--color-green-dark)] bg-[var(--color-green-light)] px-2 py-0.5 rounded text-xs font-semibold">✓ Balanced</span>
599:               )}
600:             </div>
601:             <Button variant="secondary" onClick={closeCreate}>Batal</Button>
602:             <Button onClick={handleSave} loading={saving} disabled={!canSave || saving}>Simpan</Button>
603:           </div>
604:         }
605:       >
606:         <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
607:         <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
608:           {/* KIRI: HEADER DOKUMEN */}
609:           <div className="lg:col-span-4 space-y-4 bg-[var(--color-bg)] p-4 rounded-xl border border-[var(--color-border)] self-start sticky top-0">
610:             <h3 className="text-sm font-semibold border-b border-[var(--color-border)] pb-2 mb-3">Informasi Dokumen</h3>
611:             <div>
612:               <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Tanggal *</label>
613:               <input
614:                 type="date" className={inputClass}
615:                 value={form.tanggal}
616:                 onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))}
617:               />
618:             </div>
619:             <div>
620:               <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">No Dokumen</label>
621:               <input
622:                 type="text" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed`}
623:                 value={nextNum || '(auto-generated)'}
624:                 readOnly
625:               />
626:             </div>
627:             <div>
628:               <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Keterangan</label>
629:               <input
630:                 type="text" className={inputClass}
631:                 value={form.keterangan}
632:                 onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
633:                 placeholder="Keterangan jurnal"
634:               />
635:             </div>
636:           </div>
637: 
638:           {/* KANAN: BARIS JURNAL */}
639:           <div className="lg:col-span-8">
640:             <div className="flex items-center justify-between mb-2">
641:               <span className="text-sm font-semibold">Baris Jurnal</span>
642:               <Button size="sm" variant="secondary" onClick={addLine}>+ Baris</Button>
643:             </div>
644:             <div className="overflow-x-auto bg-[var(--color-card)] rounded-xl border border-[var(--color-border)] shadow-sm">
645:               <table className="w-full text-sm">
646:                 <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
647:                   <tr>
648:                     <th className="px-2 py-2 text-left" style={{ minWidth: 200 }}>Akun (COA)</th>
649:                     <th className="px-2 py-2 text-left" style={{ width: 150 }}>Proyek</th>
650:                     <th className="px-2 py-2 text-right" style={{ width: 130 }}>Debit</th>
651:                     <th className="px-2 py-2 text-right" style={{ width: 130 }}>Kredit</th>
652:                     <th className="px-2 py-2 text-left" style={{ width: 150 }}>Keterangan</th>
653:                     <th className="px-2 py-2" style={{ width: 36 }}></th>
654:                   </tr>
655:                 </thead>
656:                 <tbody>
657:                   {form.lines.map((line, idx) => (
658:                     <tr key={idx} className="border-b border-[var(--color-border)] group transition-all duration-200">
659:                       <td className="px-2 py-1.5">
660:                         <CoaSelect value={line.coa_kode} onChange={(v) => setLine(idx, 'coa_kode', v)} />
661:                       </td>
662:                       <td className="px-2 py-1.5">
663:                         <select
664:                           className={`${inputClass} px-2 py-1 text-[12px] border-transparent group-hover:border-[var(--color-border)] transition-colors`}
665:                           value={line.cost_center || ''}
666:                           onChange={(e) => setLine(idx, 'cost_center', e.target.value)}
667:                         >
668:                           <option value="">- Tanpa Proyek -</option>
669:                           {projects.map((p) => (
670:                             <option key={p.kode} value={p.kode}>
671:                               {p.kode} {p.nama ? `- ${p.nama}` : ''}
672:                             </option>
673:                           ))}
674:                         </select>
675:                       </td>
676:                       <td className="px-2 py-1.5">
677:                         <CurrencyInput
678:                            min="0" step="any"
679:                           className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
680:                           value={line.debit}
681:                           onChange={(e) => setLine(idx, 'debit', e.target.value)}
682:                           placeholder="0"
683:                         />
684:                       </td>
685:                       <td className="px-2 py-1.5">
686:                         <CurrencyInput
687:                            min="0" step="any"
688:                           className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
689:                           value={line.kredit}
690:                           onChange={(e) => setLine(idx, 'kredit', e.target.value)}
691:                           placeholder="0"
692:                         />
693:                       </td>
694:                       <td className="px-2 py-1.5">
695:                         <input
696:                           type="text" 
697:                           className={`${inputClass} px-2 py-1 text-[13px] border-transparent group-hover:border-[var(--color-border)] transition-colors`}
698:                           value={line.keterangan}
699:                           onChange={(e) => setLine(idx, 'keterangan', e.target.value)}
700:                           placeholder=""
701:                           onKeyDown={(e) => {
702:                             if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
703:                               e.preventDefault();
704:                               addLine();
705:                             }
706:                           }}
707:                         />
708:                       </td>
709:                       <td className="px-2 py-1.5 text-center">
710:                         {form.lines.length > 2 && (
711:                           <button
712:                             className="text-[var(--color-muted)] hover:text-[var(--color-red)] transition-colors font-bold px-2 py-1 rounded hover:bg-[var(--color-red-light)]"
713:                             onClick={() => removeLine(idx)}
714:                             title="Hapus baris"
715:                           >
716:                             ×
717:                           </button>
718:                         )}
719:                       </td>
720:                     </tr>
721:                   ))}
722:                 </tbody>
723:               </table>
724:             </div>
725:           </div>
726:         </div>
727:         </fieldset>
728:       </Modal>
729:     </div>
730:   );
731: }
```

---

## 4. `frontend-v2\src\components\CoaSelect.jsx` (Baris 1–178)
```jsx
1: import { useState, useEffect } from 'react';
2: import { getCoaList } from '../api/coa';
3: import SearchableSelect from './ui/SearchableSelect';
4: 
5: export default function CoaSelect({ value, onChange, className = '', categoryId, disabled = false, excludeSet = null, allowedCategories = null, filterPrefix = null, filterType = null, filterRoles = null }) {
6:   const [allOptions, setAllOptions] = useState([]);
7:   const [loading, setLoading] = useState(true);
8: 
9:   useEffect(() => {
10:     let active = true;
11:     const fetchCoas = async () => {
12:       try {
13:         setLoading(true);
14:         // Only fetch active leaf nodes for selection
15:         const params = { is_leaf: 1, is_active: 1 };
16:         if (categoryId) params.category_id = categoryId;
17:         
18:         const res = await getCoaList(params);
19:         if (active) {
20:           setAllOptions(res.data || res);
21:         }
22:       } catch (err) {
23:         console.error("Failed to load COAs:", err);
24:       } finally {
25:         if (active) setLoading(false);
26:       }
27:     };
28:     // ARCHIVED: fetchCoas();
29:     // return () => { active = false; };
30:     const timer = window.setTimeout(fetchCoas, 0);
31:     return () => {
32:       active = false;
33:       window.clearTimeout(timer);
34:     };
35:   }, [categoryId]);
36: 
37:   let options = allOptions;
38:   if (excludeSet) options = options.filter(c => !excludeSet.has(c.kode));
39:   if (allowedCategories) options = options.filter(c => allowedCategories.includes(String(c.category_id)));
40:   if (filterPrefix) options = options.filter(c => c.kode.startsWith(filterPrefix));
41:   if (filterRoles && Array.isArray(filterRoles)) {
42:     options = options.filter(c => filterRoles.includes(c.anchor_1));
43:   }
44:   if (filterType === 'REVENUE') {
45:     options = options.filter(c => 
46:       c.anchor_1?.startsWith('ROLE_REVENUE') || 
47:       (c.report_type === 'PL' && c.normal_balance === 'K')
48:     );
49:   } else if (filterType === 'EXPENSE') {
50:     options = options.filter(c => 
51:       c.anchor_1?.startsWith('ROLE_EXPENSE') || 
52:       c.anchor_1 === 'ROLE_COGS' || 
53:       (c.report_type === 'PL' && c.normal_balance === 'D')
54:     );
55:   } else if (filterType === 'PURCHASE' || filterType === 'PURCHASE_LINE') {
56:     // Akun sah untuk faktur pembelian: Posisi Debet (Beban Operasional, HPP, Persediaan, Aset Tetap)
57:     // Blokir mutlak Pendapatan, Hutang, dan Ekuitas
58:     options = options.filter(c => 
59:       c.normal_balance === 'D' && (
60:         c.report_type === 'PL' || 
61:         (c.report_type === 'BS' && !c.is_contra && !c.anchor_1?.startsWith('ROLE_EQUITY'))
62:       )
63:     );
64:   } else if (filterType === 'ASSET') {
65:     options = options.filter(c => 
66:       c.anchor_1?.startsWith('ROLE_CASH') || 
67:       c.anchor_1?.startsWith('ROLE_BANK') || 
68:       c.anchor_1?.startsWith('ROLE_RECEIVABLE') || 
69:       c.anchor_1?.startsWith('ROLE_INVENTORY') || 
70:       c.anchor_1?.startsWith('ROLE_FIXED') || 
71:       (c.report_type === 'BS' && c.normal_balance === 'D')
72:     );
73:   } else if (filterType === 'LIABILITY') {
74:     options = options.filter(c => 
75:       c.anchor_1?.startsWith('ROLE_PAYABLE') || 
76:       c.anchor_1?.startsWith('ROLE_CUSTOMER_DP') || 
77:       c.anchor_1?.startsWith('ROLE_TAX_PAYABLE') || 
78:       (c.report_type === 'BS' && c.normal_balance === 'K' && !c.anchor_1?.startsWith('ROLE_EQUITY'))
79:     );
80:   } else if (filterType === 'SETTLEMENT' || filterType === 'CLEARING') {
81:     // True Blind Model: Berbasis Posisi Finansial (BS + normal_balance 'K' + non-ekuitas)
82:     // Serta akun bertaksonomi Kliring Perantara (bisa angka 9, 2, atau 1)
83:     options = options.filter(c => {
84:       // 1. Akun Kliring Perantara Resmi (ROLE_CLEARING_BANK atau bertaksonomi clearing)
85:       if (c.anchor_1 === 'ROLE_CLEARING_BANK' || c.anchor_1?.includes('CLEARING')) {
86:         return true;
87:       }
88:       // 2. Akun Kewajiban / Titipan Sementara di Neraca:
89:       // Syarat: Neraca (BS) + Saldo Normal Kredit (K)
90:       if (c.report_type === 'BS' && c.normal_balance === 'K') {
91:         const a1 = c.anchor_1 || '';
92:         const catNama = (c.category_nama || '').toLowerCase();
93:         // Isolasi mutlak Ekuitas / Modal / Prive
94:         if (a1.startsWith('ROLE_EQUITY') || /modal|ekuitas|equity|prive/i.test(catNama)) {
95:           return false;
96:         }
97:         // Isolasi hutang operasional khusus pajak & payroll (bukan pos penampung pembayaran)
98:         if (a1.startsWith('ROLE_TAX') || a1.startsWith('ROLE_BPJS') || a1.startsWith('ROLE_PAYROLL') || a1.startsWith('ROLE_WAGE')) {
99:           return false;
100:         }
101:         // Akun liabilitas sah untuk settlement:
102:         // Titipan dana non-usaha, hutang pemilik/holding, uang muka DP, atau barter hutang usaha
103:         return a1 === 'ROLE_PAYABLE_OTHER' || a1 === 'ROLE_CUSTOMER_DP' || a1 === 'ROLE_PAYABLE_TRADE' || a1.includes('SETTLEMENT');
104:       }
105:       return false;
106:     });
107:   } else if (filterType === 'CASH_BANK') {
108:     // Hanya akun Kas dan Bank (berbasis taksonomi resmi, tanpa hardcode prefix/category_id)
109:     options = options.filter((c) => {
110:       if (Number(c.is_contra || 0) !== 0) return false;
111:       const a1 = c.anchor_1 || '';
112:       return (
113:         c.report_type === 'BS' &&
114:         c.normal_balance === 'D' &&
115:         (a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT')
116:       );
117:     });
118:   } else if (filterType === 'CASH_IN_SOURCE') {
119:     // Sumber penerimaan Kas Masuk sah (PSAK & integritas subledger):
120:     // Hanya pendapatan non-operasional, setoran modal, pinjaman/titipan/jaminan non-subledger,
121:     // pengembalian uang muka pemilik, dan pencairan investasi jangka pendek.
122:     // Blokir Kas/Bank, Pendapatan Usaha/Proyek (ROLE_REVENUE_MAIN), seluruh subledger AR/AP/DP/Tax/Payroll/Kasbon,
123:     // laba ditahan/berjalan, prive, beban, dan akun kontra.
124:     const ALLOWED_CASH_IN_ROLES = new Set([
125:       'ROLE_REVENUE_OTHER',
126:       'ROLE_EQUITY_CAPITAL',
127:       'ROLE_LOAN_PAYABLE',
128:       'ROLE_PAYABLE_OTHER',
129:       'ROLE_SECURITY_DEPOSIT',
130:       'ROLE_ADVANCE_OWNER',
131:       'ROLE_SHORT_INVESTMENT',
132:     ]);
133:     options = options.filter((c) => {
134:       if (Number(c.is_contra || 0) !== 0) return false;
135:       const a1 = c.anchor_1 || '';
136:       if (!ALLOWED_CASH_IN_ROLES.has(a1)) return false;
137:       if (a1 === 'ROLE_REVENUE_OTHER') {
138:         return c.report_type === 'PL' && c.normal_balance === 'K';
139:       }
140:       if (a1 === 'ROLE_EQUITY_CAPITAL' || a1 === 'ROLE_LOAN_PAYABLE' || a1 === 'ROLE_PAYABLE_OTHER') {
141:         return c.report_type === 'BS' && c.normal_balance === 'K';
142:       }
143:       if (a1 === 'ROLE_SECURITY_DEPOSIT') {
144:         return c.report_type === 'BS';
145:       }
146:       if (a1 === 'ROLE_ADVANCE_OWNER' || a1 === 'ROLE_SHORT_INVESTMENT') {
147:         return c.report_type === 'BS' && c.normal_balance === 'D';
148:       }
149:       return false;
150:     });
151:   } else if (filterType === 'CASH_OUT_ALLOCATION') {
152:     // Alokasi pengeluaran Kas Keluar: blokir Kas/Bank (berbasis taksonomi) dan Pendapatan
153:     options = options.filter((c) => {
154:       const a1 = c.anchor_1 || '';
155:       const isCashBank = a1 === 'ROLE_CASH_PHYSICAL' || a1 === 'ROLE_BANK_ACCOUNT';
156:       if (isCashBank) return false;
157:       const isRevenue = c.report_type === 'PL' && c.normal_balance === 'K';
158:       if (isRevenue) return false;
159:       return true;
160:     });
161:   }
162: 
163:   const selectOptions = options.map(coa => ({
164:     value: coa.kode,
165:     label: `${coa.kode} - ${coa.nama}`
166:   }));
167: 
168:   return (
169:     <SearchableSelect
170:       className={className}
171:       value={value}
172:       onChange={onChange}
173:       options={selectOptions}
174:       disabled={loading || disabled}
175:       placeholder="-- Pilih COA --"
176:     />
177:   );
178: }
```

---

## 5. Klien API & Pemetaan Modul (`api\journal.js`, `api\cash.js`, `api\partner.js`, `api\settings.js`, `api\coa.js`, `api\purchase.js`, `data\menuModules.js`)

### 5.1 `frontend-v2\src\api\journal.js` (Baris 1–38)
```javascript
1: import { GET, POST, DEL } from './client';
2: import { downloadFile, postDownloadFile } from './client';
3: 
4: export const getJournals = (modul, fromDate, toDate, limit = 50, offset = 0) => {
5:   let q = `/transactions?limit=${limit}&offset=${offset}`;
6:   if (modul)    q += `&modul=${modul}`;
7:   if (fromDate) q += `&from_date=${fromDate}`;
8:   if (toDate)   q += `&to_date=${toDate}`;
9:   return GET(q);
10: };
11: 
12: export const getJournal = (id) => GET(`/transactions/${id}`);
13: 
14: export const createJournal = (body) => POST('/transactions', body);
15: 
16: export const deleteJournal = (id) => DEL(`/transactions/${id}`);
17: 
18: export const precheckJournal = (id) => GET(`/transactions/${id}/precheck`);
19: 
20: export const getNextNumber = (modul, tanggal) => {
21:   let q = `/transactions/next-number?modul=${modul}`;
22:   if (tanggal) q += `&tanggal=${tanggal}`;
23:   return GET(q);
24: };
25: 
26: export const previewJournalVoucher = (kode) =>
27:   downloadFile(
28:     `/journal/${encodeURIComponent(kode)}/print-preview?output_format=PDF`,
29:     `${kode}-PREVIEW.pdf`,
30:   );
31: 
32: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
33: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
34: export const printJournalVoucher = (kode) =>
35:   postDownloadFile(
36:     `/journal/${encodeURIComponent(kode)}/print?output_format=PDF`,
37:     `${kode}.pdf`,
38:   );
```

### 5.2 `frontend-v2\src\api\cash.js` (Baris 1–48)
```javascript
1: import { GET, POST, DEL, postDownloadFile } from './client';
2: 
3: // ── List transaksi KM atau KK
4: export const getCashTransactions = (modul, fromDate, toDate, limit = 50, offset = 0) => {
5:   let q = `/transactions?limit=${limit}&offset=${offset}`;
6:   if (modul && modul !== 'undefined') q += `&modul=${modul}`;
7:   if (fromDate) q += `&from_date=${fromDate}`;
8:   if (toDate)   q += `&to_date=${toDate}`;
9:   return GET(q);
10: };
11: 
12: // ── Detail satu transaksi
13: export const getCashTransaction = (id) => GET(`/transactions/${id}`);
14: 
15: // ── Precheck sebelum void
16: export const precheckCash = (id) => GET(`/transactions/${id}/precheck`);
17: 
18: // ── Void transaksi
19: export const voidCash = (id) => DEL(`/transactions/${id}`);
20: 
21: // ── Preview nomor dokumen berikutnya
22: export const getNextCashNumber = (modul, tanggal) => {
23:   let q = `/transactions/next-number?modul=${modul}`;
24:   if (tanggal) q += `&tanggal=${tanggal}`;
25:   return GET(q);
26: };
27: 
28: // ── Buat transaksi baru (KM atau KK)
29: // body: { tanggal, no_dokumen, modul, keterangan, cost_center, lines[] }
30: // lines[]: { coa_kode, debit, kredit, keterangan }
31: // Nilai debit/kredit dikirim dalam Rupiah — backend konversi ke sen
32: export const createCashTransaction = (body) => POST('/transactions', body);
33: 
34: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
35: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
36: export const printCashReceipt = (kode) =>
37:   postDownloadFile(
38:     `/transactions/${encodeURIComponent(kode)}/cash-receipt-print?output_format=PDF`,
39:     `${kode}.pdf`,
40:   );
41: 
42: // [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
43: // printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
44: export const printCashDisbursement = (kode) =>
45:   postDownloadFile(
46:     `/transactions/${encodeURIComponent(kode)}/cash-disbursement-print?output_format=PDF`,
47:     `${kode}.pdf`,
48:   );
```

### 5.3 `frontend-v2\src\api\partner.js` (Baris 1–16)
```javascript
1: import { GET, POST, PUT, DEL } from './client';
2: 
3: // ── Vendor ─────────────────────────────────────────────────────────
4: let vendorsCache = null;
5: export const getVendors = async (params = {}) => {
6:   const q = new URLSearchParams(params).toString();
7:   if (q) return GET(`/vendors?${q}`); // bypass cache if searching
8:   
9:   if (!vendorsCache) {
10:     vendorsCache = GET('/vendors').catch(e => { vendorsCache = null; throw e; });
11:   }
12:   return vendorsCache;
13: };
14: export const createVendor    = (body)        => { vendorsCache = null; return POST('/vendors', body); };
15: export const updateVendor    = (kode, body)  => { vendorsCache = null; return PUT(`/vendors/${kode}`, body); };
16: export const deleteVendor    = (kode)        => { vendorsCache = null; return DEL(`/vendors/${kode}`); };
```

### 5.4 `frontend-v2\src\api\settings.js` (Baris 1–8) & `frontend-v2\src\api\coa.js` (Baris 1–26) & `frontend-v2\src\api\purchase.js` (Baris 75–78)
```javascript
// frontend-v2\src\api\settings.js
1: import { GET, PUT, POST, DEL } from './client';
2: 
3: export const getSettings = () => GET('/settings');
4: export const getAppStatus = () => GET('/auth/app-status'); // boot pre-login, boolean only
5: export const updateSettings = (body) => PUT('/settings', body);
6: export const getVersion = () => GET('/version');
7: export const getPaymentMethods = () => GET('/settings/payment-methods');
```

```javascript
// frontend-v2\src\api\coa.js
1: import { GET, POST, PUT, DEL } from './client';
2: 
3: // Simple in-memory promise cache to prevent N+1 concurrent fetches
4: let coaCache = {};
5: 
6: export const clearCoaCache = () => {
7:   coaCache = {};
8: };
9: 
10: export const getCoaList = (params = {}) => {
11:   const qs = new URLSearchParams(params).toString();
12:   const key = qs || 'default';
13:   
14:   if (coaCache[key]) {
15:     return coaCache[key];
16:   }
17:   
18:   const promise = GET('/coa' + (qs ? '?' + qs : '')).catch(err => {
19:     delete coaCache[key]; // Hapus cache jika gagal agar bisa dicoba lagi
20:     throw err;
21:   });
22:   
23:   coaCache[key] = promise;
24:   return promise;
25: };
```

```javascript
// frontend-v2\src\api\purchase.js
75: export const getVendorDpBalance = (vendorKode) => {
76:   const q = new URLSearchParams({ vendor_kode: vendorKode }).toString();
77:   return GET(`/purchase/vendor-dp-balance?${q}`);
78: };
```

### 5.5 `frontend-v2\src\data\menuModules.js` (Baris 12–49)
```javascript
12: export const MENU_ITEM_MODULES = {
13:   // Utama
14:   "MAIN-01": "reports", // Dashboard (owner-ratified 2026-09-17: guarded by the 'reports' module — sync with sidebar.json)
15: 
16:   // Perbankan
17:   "BNK-01": "bank", // Master Rekening Bank
18:   "BNK-02": "bank", // Import Mutasi Bank
19:   "BNK-03": "bank", // Review Staging & Posting
20:   "BNK-07": "bank", // Rekonsiliasi Bank
21:   "BNK-04": "journal_entry", // Kas Masuk (/transactions)
22:   "BNK-05": "journal_entry", // Kas Keluar (/transactions)
23:   "BNK-06": "kasbon", // Kas Kecil (/api/petty-cash)
24: 
25:   // Pembelian & Penjualan
26:   "PUR-05": "purchase", // Purchase Orders
27:   "PUR-02": "purchase", // Tagihan Pembelian
28:   "PUR-04": "purchase", // Pembayaran Hutang
29:   "OPS-02": "sales", // Penjualan
30:   "SAL-DP": "sales", // Uang Muka Pelanggan
31:   "SAL-04": "sales", // Kwitansi & Termin Proyek
32:   "SAL-05": "sales", // Penjualan Kas / POS
33:   "SAL-03": "sales", // Penerimaan Penjualan
34: 
35:   // Keuangan
36:   "FIN-02": "journal", // Jurnal Umum
37:   "FIN-03": ["journal_entry", "reports"], // Riwayat & Audit Trail
38:   "FIN-04": "coa_saldo_awal", // Saldo Awal & Koreksi
39: 
40:   // Konstruksi & RAB
41:   "RAB-01": "rab", // Estimasi RAB
42: 
43:   // Master Data
44:   "OPS-01": "admin", // Master Data Terpadu
45:   "OPS-04": "coa", // Master COA
46:   "OPS-05": "coa", // Saldo Awal COA
47:   "OPS-07": "admin", // Master Vendor
```

---

## 6. Hilir `POTONG_DP` di `frontend-v2\src\pages\PurchasePaymentsPage.jsx`

### 6.1 `handleMethodChange` & Auto-fetch `getVendorDpBalance` (Baris 223–315)
```jsx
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
256: 
257:   // DP Balance Auto-fetch & Allocation Cap
258:   useEffect(() => {
259:     const requestId = ++dpRequestSeq.current;
260:     let cancelled = false;
261: 
262:     const refreshDpBalance = async () => {
263:       // Keep state transitions outside the synchronous effect body.
264:       await Promise.resolve();
265:       if (cancelled || requestId !== dpRequestSeq.current) return;
266: 
267:       setDpBalance(null);
268:       setDpBalanceVendorKode('');
269:       setDpError('');
270: 
271:       if (form.metode !== 'POTONG_DP' || !form.invoice_id) {
272:         setLoadingDp(false);
273:         return;
274:       }
275: 
276:       const selectedInv = invoices.find(inv => String(inv.kode || inv.id) === String(form.invoice_id));
277:       if (!selectedInv?.vendor_kode) {
278:         setLoadingDp(false);
279:         setDpError('Invoice tidak memiliki kode vendor yang valid');
280:         return;
281:       }
282: 
283:       const requestedVendorKode = selectedInv.vendor_kode;
284:       setLoadingDp(true);
285:       try {
286:         const res = await getVendorDpBalance(requestedVendorKode);
287:         if (cancelled || requestId !== dpRequestSeq.current) return;
288:         if (res?.vendor_kode && res.vendor_kode !== requestedVendorKode) {
289:           throw new Error('Respons saldo DP tidak sesuai dengan vendor yang dipilih');
290:         }
291: 
292:         const bal = res?.saldo !== undefined ? res.saldo : (res?.saldo_sen !== undefined ? res.saldo_sen / 100 : 0);
293:         setDpBalance(bal);
294:         setDpBalanceVendorKode(requestedVendorKode);
295:         const maxAlloc = Math.min(selectedInv.sisa_hutang ?? 0, bal);
296:         setForm(p => ({
297:           ...p,
298:           nominal: maxAlloc > 0 ? String(maxAlloc) : '0'
299:         }));
300:       } catch (error) {
301:         if (cancelled || requestId !== dpRequestSeq.current) return;
302:         setDpBalance(null);
303:         setDpBalanceVendorKode('');
304:         setDpError(error?.message || 'Gagal memeriksa saldo Uang Muka vendor');
305:       } finally {
306:         if (!cancelled && requestId === dpRequestSeq.current) setLoadingDp(false);
307:       }
308:     };
309: 
310:     refreshDpBalance();
311: 
312:     return () => {
313:       cancelled = true;
314:     };
315:   }, [form.metode, form.invoice_id, invoices]);
```

### 6.2 Validasi & Submit `POTONG_DP` di `handleSave` (Baris 425–476) & Banner/Tombol `POTONG_DP` (Baris 902–966)
```jsx
425:     if (form.metode === 'POTONG_DP') {
426:       if (loadingDp) {
427:         toast('Saldo Uang Muka vendor masih diperiksa', 'error');
428:         return;
429:       }
430:       if (dpError) {
431:         toast(dpError, 'error');
432:         return;
433:       }
434:       if (dpBalanceVendorKode !== selectedInv.vendor_kode) {
435:         toast('Saldo Uang Muka belum terverifikasi untuk vendor invoice ini', 'error');
436:         return;
437:       }
438:       if (dpBalance === null || dpBalance <= 0) {
439:         toast('Vendor ini tidak memiliki saldo Uang Muka (DP) yang cukup', 'error');
440:         return;
441:       }
442:       if (nom > dpBalance) {
443:         toast(`Nominal pembayaran melebihi saldo Uang Muka tersedia (${formatRp(dpBalance)})`, 'error');
444:         return;
445:       }
446:     }
...
455:     setSaving(true);
456:     try {
457:       await createPurchasePayment({
458:         tanggal: form.tanggal,
459:         vendor_kode: selectedInv.vendor_kode,
460:         payment_method_kode: form.metode,
461:         bank_account_kode: (form.metode === 'POTONG_DP' || form.metode === 'KAS_KECIL' || isCashMethod(form.metode)) ? null : (form.bank_account_kode || null),
462:         settlement_coa_kode: (isCashMethod(form.metode) && form.settlement_coa_kode) ? form.settlement_coa_kode : null,
463:         employee_kode: form.metode === 'KAS_KECIL' ? (form.employee_kode || null) : null,
464:         worker_kode: form.metode === 'KAS_KECIL' ? (form.worker_kode || null) : null,
465:         nominal_total: parseFloat(form.nominal),
466:         keterangan: form.keterangan || form.no_referensi || '',
467:         no_ref_eksternal: form.no_referensi || null,
468:         lines: [
469:           {
470:             invoice_kode: selectedInv.kode || selectedInv.no_invoice,
471:             nominal_alokasi: parseFloat(form.nominal),
472:             keterangan: form.keterangan || `Pelunasan tagihan`
473:           }
474:         ]
475:       });
```

```jsx
902:               {invSisa > 0 && curNominal !== (form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa) && (
903:                 <div className="flex justify-end">
904:                   <button
905:                     type="button"
906:                     onClick={() => {
907:                       const maxFill = form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa;
908:                       setForm(p => ({ ...p, nominal: String(maxFill) }));
909:                     }}
910:                     className="text-xs px-2.5 py-1 rounded bg-[var(--color-blue-light)] text-[var(--color-blue-dark)] hover:opacity-80 transition font-medium flex items-center gap-1 border border-[var(--color-blue-light)]"
911:                   >
912:                     ⚡ Bayar Lunas 100% ({formatRp(form.metode === 'POTONG_DP' && dpBalance !== null ? Math.min(invSisa, dpBalance) : invSisa)})
913:                   </button>
914:                 </div>
915:               )}
916:             </div>
917:           )}
918: 
919:           {/* DP Balance Banner for POTONG_DP */}
920:           {form.metode === 'POTONG_DP' && form.invoice_id && (
921:             <div className={`p-3 rounded-md text-xs flex items-center justify-between transition-colors ${
922:               dpError
923:                 ? 'bg-red-50 text-red-800 border border-red-200'
924:                 : (dpBalance ?? 0) > 0
925:                 ? 'bg-blue-50 text-blue-800 border border-blue-200'
926:                 : 'bg-amber-50 text-amber-800 border border-amber-200'
927:             }`}>
928:               <div className="flex items-center gap-2">
929:                 <span className="font-semibold">Saldo Uang Muka (DP) Vendor:</span>
930:               </div>
931:               <span className="font-mono-num font-bold text-sm">
932:                 {loadingDp ? 'Memeriksa saldo...' : (dpError || formatRp(dpBalance ?? 0))}
933:               </span>
934:             </div>
935:           )}
...
956:                   ) : form.metode === 'POTONG_DP' && dpBalance !== null && curNominal > dpBalance ? (
957:                     <p className="text-[11px] text-[var(--color-red-dark,#991b1b)] bg-[var(--color-red-light,#fee2e2)] p-1.5 rounded border border-red-200 font-medium">⚠️ Melebihi saldo DP ({formatRp(dpBalance)})!</p>
```
