# Lampiran 2 — Isi Akhir Verbatim Blok Diubah pada 7 Halaman Target (UI-3A)

---

## 1. [NeracaPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/NeracaPage.jsx)

### Baris 1–25 (Impor & State)
```jsx
1: import { formatRp } from '../utils/format';
2: import { CurrencyInput } from '../components/ui';
3: import { useState, useEffect, useCallback } from 'react';
4: import { Card, Button } from '../components/ui';
5: import { useToast } from '../context/ToastContext';
6: import { getNeraca, fetchNeracaPdfBlob } from '../api/reports';
7: import PdfPreviewModal from '../components/PdfPreviewModal';
8: 
9: /* ==============================================================================
10:  * [CONSOLIDATED TO src/utils/format]
11:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
12:  * const formatRp = (val) =>
13:  *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
14:  * ============================================================================== */
15: 
16: const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
17: 
18: export default function NeracaPage() {
19:   const { toast } = useToast();
20:   const [data, setData]       = useState(null);
21:   const [loading, setLoading] = useState(true);
22:   const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
```

### Baris 43–61 (Handler & Tombol Header)
```jsx
43:   const printReport = () => {
44:     window.print();
45:   };
46: 
47:   return (
48:     <div className="space-y-4">
49:       <div className="flex items-center justify-between print:hidden">
50:         <div>
51:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Neraca</h1>
52:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Laporan Posisi Keuangan / Balance Sheet — REP-03</p>
53:         </div>
54:         <div className="flex gap-2">
55:           <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
56:           <Button variant="primary" disabled={loading} onClick={() => setPdfPreviewOpen(true)}>
57:             📄 Pratinjau PDF
58:           </Button>
59:         </div>
60:       </div>
```

### Baris 210–221 (Render `PdfPreviewModal`)
```jsx
210:       ) : null}
211: 
212:       <PdfPreviewModal
213:         isOpen={pdfPreviewOpen}
214:         onClose={() => setPdfPreviewOpen(false)}
215:         title={`Pratinjau PDF Neraca — Periode ${filter.bulan}/${filter.tahun}`}
216:         subtitle={`Laporan Posisi Keuangan (Neraca) per akhir bulan ${filter.bulan}/${filter.tahun}`}
217:         loadPdf={() => fetchNeracaPdfBlob(filter)}
218:       />
219:     </div>
220:   );
221: }
```

---

## 2. [LabaRugiPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LabaRugiPage.jsx)

### Baris 1–30 (Impor & State)
```jsx
1: import { formatRp } from '../utils/format';
2: import { useState, useEffect, useCallback, useMemo } from 'react';
3: import { Card, Button, SearchableSelect } from '../components/ui';
4: import { useToast } from '../context/ToastContext';
5: import { getLabaRugi, fetchLabaRugiPdfBlob, getProjectProfitability, fetchProjectProfitabilityPdfBlob } from '../api/reports';
6: import { getProjects } from '../api/project';
7: import PdfPreviewModal from '../components/PdfPreviewModal';
8: 
9: /* ==============================================================================
10:  * [CONSOLIDATED TO src/utils/format]
11:  * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
12:  * const formatRp = (val) =>
13:  *   new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0, maximumFractionDigits: 0 }).format(parseFloat(val ?? 0));
14:  * ============================================================================== */
15: 
16: const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';
17: 
18: export default function LabaRugiPage() {
19:   const { toast } = useToast();
20:   
21:   // ── Tab State: 'entity' | 'project' ──────────────────────────────────────
22:   const [activeTab, setActiveTab] = useState('entity');
23: 
24:   // ── Entity Laba Rugi State ────────────────────────────────────────────────
25:   const [data, setData]       = useState(null);
26:   const [loading, setLoading] = useState(true);
27:   const [pdfPreviewMode, setPdfPreviewMode] = useState(null); // null | 'entity' | 'project'
```

### Baris 110–136 (Tombol Header Tab `entity` & Tab `project`)
```jsx
110:   return (
111:     <div className="space-y-4">
112:       {/* Top Header */}
113:       <div className="flex items-center justify-between print:hidden">
114:         <div>
115:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Laba Rugi</h1>
116:           <p className="text-sm text-[var(--color-muted)] mt-0.5">
117:             Laporan Kinerja Keuangan & Profitabilitas — REP-02
118:           </p>
119:         </div>
120:         <div className="flex gap-2">
121:           {activeTab === 'entity' && (
122:             <>
123:               <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
124:               <Button variant="primary" onClick={() => setPdfPreviewMode('entity')}>
125:                 📄 Pratinjau PDF
126:               </Button>
127:             </>
128:           )}
129:           {activeTab === 'project' && selectedProject && (
130:             <Button variant="primary" onClick={() => setPdfPreviewMode('project')}>
131:               📄 Pratinjau PDF
132:             </Button>
133:           )}
134:         </div>
135:       </div>
```

### Baris 360–370 (Tombol Kedua Tab `project` pada Selector Card)
```jsx
360:                     </span>
361:                   </div>
362:                   <Button
363:                     variant="primary"
364:                     onClick={() => setPdfPreviewMode('project')}
365:                   >
366:                     📄 Pratinjau Laporan PDF
367:                   </Button>
368:                 </div>
369:               )}
```

### Baris 769–792 (Render `PdfPreviewModal`)
```jsx
769:       )}
770: 
771:       <PdfPreviewModal
772:         isOpen={Boolean(pdfPreviewMode)}
773:         onClose={() => setPdfPreviewMode(null)}
774:         title={
775:           pdfPreviewMode === 'project'
776:             ? `Pratinjau PDF Laba Rugi Proyek — ${selectedProject}`
777:             : `Pratinjau PDF Laba Rugi Entitas — ${filter.bulan ? `Bulan ${filter.bulan}/${filter.tahun}` : `Tahun ${filter.tahun}`}`
778:         }
779:         subtitle={
780:           pdfPreviewMode === 'project'
781:             ? (projectData?.project ? `${projectData.project.nama} (${projectData.project.kode})` : selectedProject)
782:             : `Periode ${filter.bulan ? `Bulan ${filter.bulan} / ${filter.tahun}` : `Tahun ${filter.tahun} (Tahunan)`}`
783:         }
784:         loadPdf={() => (
785:           pdfPreviewMode === 'project'
786:             ? fetchProjectProfitabilityPdfBlob(selectedProject)
787:             : fetchLabaRugiPdfBlob(filter)
788:         )}
789:       />
790:     </div>
791:   );
792: }
```

---

## 3. [TrialBalancePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/TrialBalancePage.jsx)

### Baris 1–66 (Impor, State, & Tombol Header)
```jsx
1: import { useState } from 'react';
2: import { Card, Button } from '../components/ui';
3: import { GET } from '../api/client';
4: import { fetchTrialBalancePdfBlob } from '../api/reports';
5: import PdfPreviewModal from '../components/PdfPreviewModal';
6: import { useToast } from '../context/ToastContext';
7: import { formatUang } from '../utils/format';
8: 
9: const formatSaldoAkuntansi = (val) => {
10:   if (val === null || val === undefined || val === '') return 'Rp 0';
11:   const num = Number(val);
12:   if (Number.isNaN(num)) return 'Rp 0';
13:   if (num < 0) return `(${formatUang(Math.abs(num))})`;
14:   return formatUang(num);
15: };
16: 
17: export default function TrialBalancePage() {
18:   const [data, setData] = useState([]);
19:   const [loading, setLoading] = useState(false);
20:   const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
21:   const [year, setYear] = useState(new Date().getFullYear().toString());
22:   const [month, setMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, '0'));
23:   const { toast } = useToast();
24: 
25:   const fetchLaporan = async () => {
26:     if (!year) {
27:       toast('Tahun wajib diisi', 'error');
28:       return;
29:     }
30:     setLoading(true);
31:     try {
32:       const params = new URLSearchParams();
33:       if (year) params.append('year', year);
34:       if (month) params.append('month', month);
35: 
36:       const res = await GET(`/reports/trial-balance?${params.toString()}`);
37:       const list = Array.isArray(res) ? res : (res?.rows || []);
38:       setData(list);
39:     } catch (err) {
40:       toast(err.message || 'Data Trial Balance belum dapat dimuat (API Error).', 'error');
41:     } finally {
42:       setLoading(false);
43:     }
44:   };
45: 
46:   const handlePrint = () => {
47:     window.print();
48:   };
49: 
50:   return (
51:     <div className="space-y-4 p-4">
52:       <div className="flex items-center justify-between print:hidden">
53:         <div>
54:           <h2 className="text-xl font-bold text-[var(--color-text)]">Neraca Lajur / Trial Balance (REP-01)</h2>
55:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Ringkasan saldo debit dan kredit seluruh akun COA</p>
56:         </div>
57:         <div className="flex gap-2">
58:           <Button variant="secondary" onClick={handlePrint} disabled={!data || data.length === 0}>
59:             🖨️ Cetak
60:           </Button>
61:           <Button variant="primary" disabled={!year || !data || data.length === 0} onClick={() => setPdfPreviewOpen(true)}>
62:             📄 Pratinjau PDF
63:           </Button>
64:         </div>
65:       </div>
```

### Baris 134–145 (Render `PdfPreviewModal`)
```jsx
134:       </Card>
135: 
136:       <PdfPreviewModal
137:         isOpen={pdfPreviewOpen}
138:         onClose={() => setPdfPreviewOpen(false)}
139:         title={`Pratinjau PDF Trial Balance — ${month ? `Bulan ${month}/${year}` : `Tahun ${year}`}`}
140:         subtitle={`Neraca Lajur / Trial Balance periode ${month ? `${month}/${year}` : `Tahun ${year}`}`}
141:         loadPdf={() => fetchTrialBalancePdfBlob({ tahun: year, bulan: month })}
142:       />
143:     </div>
144:   );
145: }
```

---

## 4. [BukuBesarPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BukuBesarPage.jsx)

### Baris 1–10 & 38–42 (Impor & State)
```jsx
1: import { getLocalDateStr, getLocalMonthStartStr, formatDate } from '../utils/date';
2: import { formatRp } from '../utils/format';
3: import { useState, useEffect, useCallback, useMemo } from 'react';
4: import { useSearchParams } from 'react-router-dom';
5: import { Card, DataTable, Button, KpiCard, SearchableSelect } from '../components/ui';
6: import { useToast } from '../context/ToastContext';
7: import { getBukuBesar, fetchBukuBesarPdfBlob } from '../api/reports';
8: import { getCoaList } from '../api/coa';
9: import PdfPreviewModal from '../components/PdfPreviewModal';
```
```jsx
38:   const [data, setData] = useState(null);
39:   const [accounts, setAccounts] = useState([]);
40:   const [loading, setLoading] = useState(false);
41:   const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
```

### Baris 245–266 (Tombol Header)
```jsx
245:     <div className="space-y-4">
246:       {/* Header Halaman */}
247:       <div className="flex items-center justify-between print:hidden">
248:         <div>
249:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Buku Besar (General Ledger)</h1>
250:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Rincian mutasi akun transaksi & rekap akun induk — REP-01</p>
251:         </div>
252:         <div className="flex gap-2">
253:           {headerBreadcrumb && (
254:             <Button variant="secondary" onClick={handleBackToHeader} className="flex items-center gap-1">
255:               ⬅️ Kembali ke Induk ({headerBreadcrumb.kode})
256:             </Button>
257:           )}
258:           <Button variant="secondary" onClick={handlePrintFull} disabled={!data} title="Cetak mutasi layar penuh ke printer">
259:             🖨️ Cetak Layar
260:           </Button>
261:           <Button variant="primary" disabled={!data || isHeaderMode || !filter.coa_kode} onClick={() => setPdfPreviewOpen(true)} title="Pratinjau dokumen PDF resmi via WeasyPrint">
262:             📄 Pratinjau PDF
263:           </Button>
264:         </div>
265:       </div>
```

### Baris 473–489 (Render `PdfPreviewModal`)
```jsx
473:         </div>
474:       )}
475: 
476:       <PdfPreviewModal
477:         isOpen={pdfPreviewOpen}
478:         onClose={() => setPdfPreviewOpen(false)}
479:         title={`Pratinjau PDF Buku Besar — ${data?.coa_kode || filter.coa_kode || ''}`}
480:         subtitle={data ? `${data.coa_kode} - ${data.coa_nama} • Periode ${formatDate(filter.start_date)} s/d ${formatDate(filter.end_date)}` : ''}
481:         loadPdf={() => {
482:           const year = filter.start_date ? filter.start_date.split('-')[0] : new Date().getFullYear().toString();
483:           const month = filter.start_date ? filter.start_date.split('-')[1] : null;
484:           return fetchBukuBesarPdfBlob(filter.coa_kode, year, month);
485:         }}
486:       />
487:     </div>
488:   );
489: }
```

---

## 5. [SaldoAwalPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SaldoAwalPage.jsx)

### Baris 1–13 & 91–97 (Impor & State)
```jsx
1: import { formatRp } from '../utils/format';
2: import { CurrencyInput } from '../components/ui';
3: import { useState, useEffect, useCallback, useMemo } from 'react';
4: import { Card, DataTable, Button, Modal } from '../components/ui';
5: import CoaSelect from '../components/CoaSelect';
6: import { useToast } from '../context/ToastContext';
7: import { useAppContext } from '../context/AppContext';
8: import { useAuth } from '../context/AuthContext';
9: import { GET, POST } from '../api/client';
10: import { getCoaList } from '../api/coa';
11: import { fetchMasterDataPdfBlob } from '../api/reports';
12: import PdfPreviewModal from '../components/PdfPreviewModal';
```
```jsx
91:   // ── Lock & Unlock
92:   const [locking, setLocking]     = useState(false);
93:   const [unlockModalOpen, setUnlockModalOpen] = useState(false);
94:   const [unlockReason, setUnlockReason] = useState('');
95:   const [unlocking, setUnlocking] = useState(false);
96:   const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
```

### Baris 430–436 (Tombol Header)
```jsx
430:             </>
431:           )}
432:           <Button variant="secondary" onClick={() => setPdfPreviewOpen(true)}>📄 Pratinjau PDF</Button>
433:           <Button onClick={openAdd} disabled={saving || isLocked}>+ Tambah Baris Akun</Button>
434:         </div>
435:       </div>
```

### Baris 624–635 (Render `PdfPreviewModal`)
```jsx
624:       </Modal>
625: 
626:       <PdfPreviewModal
627:         isOpen={pdfPreviewOpen}
628:         onClose={() => setPdfPreviewOpen(false)}
629:         title={`Pratinjau PDF Daftar Saldo Awal — Tahun ${periode}`}
630:         subtitle={`Daftar Saldo Awal COA (FIN-04)`}
631:         loadPdf={() => fetchMasterDataPdfBlob('saldo-awal')}
632:       />
633:     </div>
634:   );
635: }
```

---

## 6. [KasKecilLaporanPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKecilLaporanPage.jsx)

### Baris 1–16 (Impor & State)
```jsx
1: import { useEffect, useState, useMemo } from 'react';
2: import { Card, Button } from '../components/ui';
3: import { GET, downloadFile, fetchPdfBlob } from '../api/client';
4: import { getEmployees, getWorkers } from '../api/payroll';
5: import { useToast } from '../context/ToastContext';
6: import { getLocalDateStr, getLocalMonthStartStr } from '../utils/date';
7: import { formatUang } from '../utils/format';
8: import PdfPreviewModal from '../components/PdfPreviewModal';
9: 
10: export default function KasKecilLaporanPage() {
11:   const [data, setData] = useState(null);
12:   const [loading, setLoading] = useState(false);
13:   const [downloadKind, setDownloadKind] = useState('');
14:   const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);
```

### Baris 191–210 (Tombol Pratinjau PDF & Unduh Excel)
```jsx
191:         {/* Action Buttons (Unduh PDF & Unduh Excel - Menjaga Kontrak Pengujian) */}
192:         <div className="flex items-center gap-2">
193:           <Button
194:             variant="secondary"
195:             onClick={() => setPdfPreviewOpen(true)}
196:             disabled={!data || Boolean(downloadKind)}
197:             title="Pratinjau laporan dalam format PDF"
198:           >
199:             📄 Pratinjau PDF
200:           </Button>
201:           <Button
202:             variant="secondary"
203:             onClick={() => downloadReport('excel')}
204:             disabled={!data || Boolean(downloadKind)}
205:             title="Unduh laporan dalam format Excel"
206:           >
207:             {downloadKind === 'excel' ? '⏳ Menyiapkan Excel...' : '📊 Unduh Excel'}
208:           </Button>
209:         </div>
210:       </div>
```

### Baris 544–558 (Render `PdfPreviewModal`)
```jsx
544:       )}
545: 
546:       <PdfPreviewModal
547:         isOpen={pdfPreviewOpen}
548:         onClose={() => setPdfPreviewOpen(false)}
549:         title="Pratinjau PDF Register Kas Kecil"
550:         subtitle={`Periode ${startDate} s.d. ${endDate}${holderId ? ` • Pemegang: ${holderId}` : ''}`}
551:         loadPdf={() => fetchPdfBlob(
552:           `/reports/kaskecil/pdf?${reportQuery()}`,
553:           `laporan-kas-kecil-${startDate}-${endDate}.pdf`,
554:         )}
555:       />
556:     </div>
557:   );
558: }
```

---

## 7. [UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx)

### Baris 12–21 & 137–140 (Header Frozen, Impor, & State)
```jsx
12: // [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
13: import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
14: import { Card, DataTable, Button, Modal, SearchableSelect } from '../components/ui';
15: import { useToast } from '../context/ToastContext';
16: import { fetchPdfBlob, postDownloadFile } from '../api/client';
17: import PdfPreviewModal from '../components/PdfPreviewModal';
18: import { getUpah, getUpahDetail, calculateUpah, createUpah, updateUpah, voidUpah, getLaborGroups, getWorkers, getGroupMembers, getReportHistoriIndividu, getReportKasbonOutstanding } from '../api/payroll';
19: import { getProjects } from '../api/project';
20: import { PAYROLL_STATUS } from '../api/enums';
```
```jsx
137:   const [detailOpen, setDetailOpen] = useState(false);
138:   const [detailData, setDetailData] = useState(null);
139:   const [slipPdfPreviewOpen, setSlipPdfPreviewOpen] = useState(false);
```

### Baris 737–757 (Tombol di Detail Modal)
```jsx
737:                 <div className="flex justify-end gap-2">
738:                   {detailData.status !== 'Void' && detailData.status !== PAYROLL_STATUS.VOID && (
739:                     <Button onClick={() => handleVoid(detailData.kode)} className="shadow-sm border border-[var(--color-border)] print:hidden" variant="danger" disabled={saving}>
740:                       Batalkan Dokumen (VOID)
741:                     </Button>
742:                   )}
743:                   <Button onClick={() => window.print()} className="shadow-sm border border-[var(--color-border)] print:hidden" variant="secondary">
744:                     <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" /></svg>
745:                     Print Layar (Rekap)
746:                   </Button>
747:                   <Button
748:                     onClick={() => setSlipPdfPreviewOpen(true)}
749:                     disabled={!detailData?.kode}
750:                     className="shadow-sm border border-[var(--color-border)] print:hidden bg-[var(--color-error)] hover:bg-[var(--color-error)] text-white"
751:                     variant="primary"
752:                   >
753:                     <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
754:                     Pratinjau &amp; Cetak Slip (PDF)
755:                   </Button>
756:                 </div>
```

### Baris 1567–1596 (Render `PdfPreviewModal` Read-Only Preview + Audited Official Print)
```jsx
1567:       <PdfPreviewModal
1568:         isOpen={slipPdfPreviewOpen && Boolean(detailData?.kode)}
1569:         onClose={() => setSlipPdfPreviewOpen(false)}
1570:         title={`Pratinjau Slip Upah Lapangan — ${detailData?.kode || ''}`}
1571:         subtitle={detailData ? `${detailData.group_nama || `Grup [${detailData.group_id}]`} • Status: ${detailData.status}` : ''}
1572:         loadPdf={() => fetchPdfBlob(
1573:           `/payroll/upah/${encodeURIComponent(detailData.kode)}/print`,
1574:           `slip_upah_${detailData.kode}.pdf`,
1575:         )}
1576:         allowFramePrint={false}
1577:         onOfficialDownload={async () => {
1578:           await postDownloadFile(
1579:             `/payroll/upah/${encodeURIComponent(detailData.kode)}/slip-print`,
1580:             `slip_upah_${detailData.kode}.pdf`,
1581:           );
1582:           toast('Slip upah resmi berhasil diunduh dan dicatat pada audit cetak', 'success');
1583:         }}
1584:         downloadLabel="⬇ Unduh Slip Resmi (PDF)"
1585:         downloadDisabled={
1586:           detailData?.status === 'Draft' ||
1587:           detailData?.status === PAYROLL_STATUS.DRAFT ||
1588:           detailData?.status === 'Void' ||
1589:           detailData?.status === PAYROLL_STATUS.VOID
1590:         }
1591:         downloadDisabledTitle="Dokumen berstatus Draft atau Void tidak dapat dicetak resmi"
1592:         infoNote='Pratinjau layar ini bersifat baca-saja dan belum mencatat counter cetak resmi. Klik "Unduh Slip Resmi (PDF)" untuk mencetak dokumen sah ber-audit (copy_no).'
1593:       />
1594:     </div>
1595:   );
1596: }
```
