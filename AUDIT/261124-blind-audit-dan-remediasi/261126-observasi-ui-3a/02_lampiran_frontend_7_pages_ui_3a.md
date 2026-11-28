# Lampiran 2 — Kutipan Verbatim 7 Halaman Frontend Target & Aturan `@media print` (UI-3A)

---

## 1. [NeracaPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/NeracaPage.jsx)

Impor & state/handler cetak/unduh (Baris 6, 21, 42–71, 88):
```jsx
6: import { getNeraca, downloadNeracaPdf } from '../api/reports';
...
21:   const [downloadingPdf, setDownloadingPdf] = useState(false);
...
42:   const printReport = () => {
43:     window.print();
44:   };
45: 
46:   const handleDownloadPdf = async () => {
47:     setDownloadingPdf(true);
48:     try {
49:       await downloadNeracaPdf(filter);
50:       toast('Dokumen PDF Neraca berhasil diunduh', 'success');
51:     } catch (err) {
52:       toast(err?.message || 'Gagal mengunduh PDF Neraca', 'error');
53:     } finally {
54:       setDownloadingPdf(false);
55:     }
56:   };
57: 
58:   return (
59:     <div className="space-y-4">
60:       <div className="flex items-center justify-between print:hidden">
61:         <div>
62:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Neraca</h1>
63:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Laporan Posisi Keuangan / Balance Sheet — REP-03</p>
64:         </div>
65:         <div className="flex gap-2">
66:           <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
67:           <Button variant="primary" disabled={downloadingPdf || loading} onClick={handleDownloadPdf}>
68:             {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
69:           </Button>
70:         </div>
71:       </div>
...
88:         <div className="bg-[var(--color-card)] text-[var(--color-text)] p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none print:bg-white print:text-black">
```

---

## 2. [LabaRugiPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/LabaRugiPage.jsx)

Impor & state/handler cetak/unduh untuk Tab `entity` DAN Tab `project` (Baris 5, 21, 26, 54, 99–160, 221, 387–395, 480):
```jsx
5: import { getLabaRugi, downloadLabaRugiPdf, getProjectProfitability, downloadProjectProfitabilityPdf } from '../api/reports';
...
21:   const [activeTab, setActiveTab] = useState('entity');
...
26:   const [downloadingEntityPdf, setDownloadingEntityPdf] = useState(false);
...
54:   const [downloadingPdf, setDownloadingPdf]     = useState(false);
...
99:   const handleDownloadEntityPdf = async () => {
100:     setDownloadingEntityPdf(true);
101:     try {
102:       await downloadLabaRugiPdf(filter);
103:       toast('Dokumen PDF Laba Rugi Entitas berhasil diunduh', 'success');
104:     } catch (err) {
105:       toast(err?.message || 'Gagal mengunduh PDF', 'error');
106:     } finally {
107:       setDownloadingEntityPdf(false);
108:     }
109:   };
110: 
111:   const handleDownloadPdf = async () => {
112:     if (!selectedProject) return;
113:     setDownloadingPdf(true);
114:     try {
115:       await downloadProjectProfitabilityPdf(selectedProject);
116:       toast('Dokumen PDF Laba Rugi Proyek berhasil diunduh', 'success');
117:     } catch (err) {
118:       toast(err?.message || 'Gagal mengunduh PDF', 'error');
119:     } finally {
120:       setDownloadingPdf(false);
121:     }
122:   };
...
131:   const printReport = () => {
132:     window.print();
133:   };
134: 
135:   return (
136:     <div className="space-y-4">
137:       {/* Top Header */}
138:       <div className="flex items-center justify-between print:hidden">
139:         <div>
140:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Laba Rugi</h1>
141:           <p className="text-sm text-[var(--color-muted)] mt-0.5">
142:             Laporan Kinerja Keuangan & Profitabilitas — REP-02
143:           </p>
144:         </div>
145:         <div className="flex gap-2">
146:           {activeTab === 'entity' && (
147:             <>
148:               <Button variant="secondary" onClick={printReport}>🖨️ Cetak</Button>
149:               <Button variant="primary" disabled={downloadingEntityPdf} onClick={handleDownloadEntityPdf}>
150:                 {downloadingEntityPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
151:               </Button>
152:             </>
153:           )}
154:           {activeTab === 'project' && selectedProject && (
155:             <Button variant="primary" disabled={downloadingPdf} onClick={handleDownloadPdf}>
156:               {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
157:             </Button>
158:           )}
159:         </div>
160:       </div>
...
221:             <div className="bg-white text-black p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none print:bg-transparent">
...
387:                   <Button
388:                     variant="primary"
389:                     disabled={downloadingPdf}
390:                     onClick={handleDownloadPdf}
391:                   >
392:                     {downloadingPdf ? '⏳ Menyiapkan...' : '📄 Cetak Laporan PDF'}
393:                   </Button>
...
480:                 <div className="bg-white text-black p-8 rounded shadow-sm overflow-x-auto print:p-0 print:shadow-none print:bg-transparent">
```

---

## 3. [TrialBalancePage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/TrialBalancePage.jsx)

Impor & state/handler cetak/unduh (Baris 4, 19, 45–77, 111–146):
```jsx
4: import { downloadTrialBalancePdf } from '../api/reports';
...
19:   const [downloadingPdf, setDownloadingPdf] = useState(false);
...
45:   const handlePrint = () => {
46:     window.print();
47:   };
48: 
49:   const handleDownloadPdf = async () => {
50:     if (!year) return;
51:     setDownloadingPdf(true);
52:     try {
53:       await downloadTrialBalancePdf({ tahun: year, bulan: month });
54:       toast('Dokumen PDF Trial Balance berhasil diunduh', 'success');
55:     } catch (err) {
56:       toast(err?.message || 'Gagal mengunduh PDF Trial Balance', 'error');
57:     } finally {
58:       setDownloadingPdf(false);
59:     }
60:   };
61: 
62:   return (
63:     <div className="space-y-4 p-4">
64:       <div className="flex items-center justify-between print:hidden">
65:         <div>
66:           <h2 className="text-xl font-bold text-[var(--color-text)]">Neraca Lajur / Trial Balance (REP-01)</h2>
67:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Ringkasan saldo debit dan kredit seluruh akun COA</p>
68:         </div>
69:         <div className="flex gap-2">
70:           <Button variant="secondary" onClick={handlePrint} disabled={!data || data.length === 0}>
71:             🖨️ Cetak
72:           </Button>
73:           <Button variant="primary" disabled={downloadingPdf || !data || data.length === 0} onClick={handleDownloadPdf}>
74:             {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
75:           </Button>
76:         </div>
77:       </div>
```

---

## 4. [BukuBesarPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/BukuBesarPage.jsx)

Impor & state/handler cetak/unduh (Baris 7, 40, 142–164, 261–279, 403, 480–484):
```jsx
7: import { getBukuBesar, downloadBukuBesarPdf } from '../api/reports';
...
40:   const [downloadingPdf, setDownloadingPdf] = useState(false);
...
142:   const handlePrintFull = () => {
143:     if (pageSize !== 0) {
144:       setPageSize(0);
145:       setTimeout(() => window.print(), 150);
146:     } else {
147:       window.print();
148:     }
149:   };
150: 
151:   const handleDownloadPdf = async () => {
152:     if (!filter.coa_kode) return;
153:     setDownloadingPdf(true);
154:     try {
155:       const year = filter.start_date ? filter.start_date.split('-')[0] : new Date().getFullYear().toString();
156:       const month = filter.start_date ? filter.start_date.split('-')[1] : null;
157:       await downloadBukuBesarPdf(filter.coa_kode, year, month);
158:       toast('Dokumen PDF Buku Besar berhasil diunduh', 'success');
159:     } catch (err) {
160:       toast(err?.message || 'Gagal mengunduh PDF Buku Besar', 'error');
161:     } finally {
162:       setDownloadingPdf(false);
163:     }
164:   };
...
261:       <div className="flex items-center justify-between print:hidden">
262:         <div>
263:           <h1 className="text-2xl font-bold text-[var(--color-text)]">Buku Besar (General Ledger)</h1>
264:           <p className="text-sm text-[var(--color-muted)] mt-0.5">Rincian mutasi akun transaksi & rekap akun induk — REP-01</p>
265:         </div>
266:         <div className="flex gap-2">
267:           {headerBreadcrumb && (
268:             <Button variant="secondary" onClick={handleBackToHeader} className="flex items-center gap-1">
269:               ⬅️ Kembali ke Induk ({headerBreadcrumb.kode})
270:             </Button>
271:           )}
272:           <Button variant="secondary" onClick={handlePrintFull} disabled={!data} title="Cetak mutasi layar penuh ke printer">
273:             🖨️ Cetak Layar
274:           </Button>
275:           <Button variant="primary" disabled={downloadingPdf || !data || isHeaderMode} onClick={handleDownloadPdf} title="Unduh berkas PDF resmi via WeasyPrint">
276:             {downloadingPdf ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF Resmi'}
277:           </Button>
278:         </div>
279:       </div>
...
403:             <Card padding="none" className="print:shadow-none print:border-none">
...
480:               {/* Print only totals */}
481:               <div className="hidden print:flex p-4 border-t-2 border-black justify-between font-bold text-base">
482:                 <span>Saldo Akhir</span>
483:                 <span className="font-mono-num">{formatRp(data.saldo_akhir)}</span>
484:               </div>
```

---

## 5. [SaldoAwalPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/SaldoAwalPage.jsx)

Impor & tombol ekspor PDF (Baris 11, 430–438):
```jsx
11: import { exportMasterDataPdf } from '../api/reports';
...
430:           <Button variant="secondary" onClick={async () => {
431:             try {
432:               await exportMasterDataPdf('saldo-awal');
433:             } catch (err) {
434:               toast(err?.message || 'Gagal mengekspor PDF', 'error');
435:             }
436:           }}>📄 Ekspor Saldo Awal</Button>
437:           <Button onClick={openAdd} disabled={saving || isLocked}>+ Tambah Baris Akun</Button>
438:         </div>
```
*(Catatan: tidak ada tombol `window.print()` maupun kelas `print:*` di `SaldoAwalPage.jsx`.)*

---

## 6. [UpahLapanganPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/UpahLapanganPage.jsx) (`[FULL FROZEN FILE]`)

Header frozen, impor, tombol cetak/unduh di Detail Modal, area cetak layar `#print-recap-container`, dan tombol modal Slip & Counter Audit (Baris 12, 16, 732–760, 855–862, 884–928, 1347–1354):
```jsx
12: // [FULL FROZEN FILE] DO NOT MODIFY THIS FILE UNDER ANY CIRCUMSTANCES.
...
16: import { postDownloadFile } from '../api/client';
...
732:             <div className="flex flex-col h-full min-h-0 bg-[var(--color-bg)] print:hidden">
733:               <div className="flex-1 flex flex-col min-h-0 p-4 md:p-6 space-y-6 overflow-y-auto custom-scrollbar">
734:                 
735:                 <div className="flex justify-end gap-2">
736:                   {detailData.status !== 'Void' && detailData.status !== PAYROLL_STATUS.VOID && (
737:                     <Button onClick={() => handleVoid(detailData.kode)} className="shadow-sm border border-[var(--color-border)] print:hidden" variant="danger" disabled={saving}>
738:                       Batalkan Dokumen (VOID)
739:                     </Button>
740:                   )}
741:                   <Button onClick={() => window.print()} className="shadow-sm border border-[var(--color-border)] print:hidden" variant="secondary">
742:                     <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" /></svg>
743:                     Print Layar (Rekap)
744:                   </Button>
745:                   <Button
746:                     onClick={async () => {
747:                       try {
748:                         await postDownloadFile(`/payroll/upah/${encodeURIComponent(detailData.kode)}/slip-print`, `slip_upah_${detailData.kode}.pdf`);
749:                       } catch (err) {
750:                         toast(err?.message || 'Gagal mencetak slip resmi', 'error');
751:                       }
752:                     }}
753:                     disabled={detailData.status === 'Draft' || detailData.status === PAYROLL_STATUS.DRAFT}
754:                     className="shadow-sm border border-[var(--color-border)] print:hidden bg-[var(--color-error)] hover:bg-[var(--color-error)] text-white"
755:                     variant="primary"
756:                   >
757:                     <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
758:                     Cetak Slip Resmi (PDF)
759:                   </Button>
760:                 </div>
...
855:                                 <button
856:                                   type="button"
857:                                   onClick={() => handleShowSlip({...l, member_nama: l.nama || `Member [${l.member_id}]`})}
858:                                   className="w-7 h-7 rounded inline-flex items-center justify-center text-[var(--color-info)] hover:bg-[var(--color-blue-light)] dark:text-blue-400 dark:hover:bg-blue-900/50 transition-colors bg-[var(--color-blue-light)] dark:bg-blue-900/20"
859:                                   title="Lihat Slip Pekerja"
860:                                 >
...
884:             {/* ── TAMPILAN CETAK (ERP STRICT FORMAT) ───────────────────────── */}
885:             <div id="print-recap-container" className="hidden print:block bg-[var(--color-card)] text-[var(--color-text)] w-full">
886:               <style>{`
887:                 @media print {
888:                   @page { size: landscape; margin: 10mm; }
889:                   
890:                   /* 1. Lenyapkan sama sekali aplikasi utama agar tidak meninggalkan jejak tinggi (blank pages) */
891:                   #root { display: none !important; }
892:                   
893:                   /* 2. Sembunyikan semua sisa UI */
894:                   body * { visibility: hidden; }
895:                   
896:                   /* 3. Tampilkan hanya komponen cetak */
897:                   #print-recap-container, #print-recap-container * {
898:                     visibility: visible;
899:                   }
900:                   
901:                   /* 4. Letakkan komponen cetak di pojok kertas */
902:                   #print-recap-container {
903:                     position: absolute;
904:                     left: 0;
905:                     top: 0;
906:                     width: 100%;
907:                     background: white !important;
908:                     margin: 0 !important;
909:                     padding: 0 !important;
910:                   }
911:                   
912:                   /* 5. Bongkar kurungan Modal agar komponen cetak bisa mengalir bebas (paginate) */
913:                   .fixed, .absolute, .overflow-hidden, .overflow-y-auto, .custom-scrollbar { 
914:                     position: static !important; 
915:                     overflow: visible !important; 
916:                     height: auto !important; 
917:                     max-height: none !important; 
918:                   }
919:                   
920:                   /* 6. Hapus efek visual modal */
921:                   .bg-black\\/50 { background: transparent !important; }
922:                   .shadow-\\[var\\(--shadow-lg\\)\\] { box-shadow: none !important; }
923:                   .rounded-xl { border-radius: 0 !important; border: none !important; }
924:                   
925:                   body { background: white !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
926:                 }
927:               `}</style>
...
1347:                           <button
1348:                             type="button"
1349:                             onClick={() => handleShowSlip(line)}
1350:                             className="px-2 py-1 rounded text-xs font-semibold bg-[var(--color-blue-light)] text-[var(--color-info)] hover:bg-[var(--color-blue-light)] dark:bg-blue-900/40 dark:text-blue-300 dark:hover:bg-blue-900/60 transition-colors flex items-center justify-center gap-1 mx-auto"
1351:                             title="Lihat Slip & Counter Audit"
1352:                           >
1353:                             <span>📄 Slip</span>
1354:                           </button>
```

---

## 7. [KasKecilLaporanPage.jsx](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/pages/KasKecilLaporanPage.jsx) (`frozen_list.txt` baris 90)

Impor, state, handler `downloadReport`, dan tombol PDF/Excel (Baris 3, 12, 39–44, 73–85, 189–208):
```jsx
3: import { GET, downloadFile } from '../api/client';
...
12:   const [downloadKind, setDownloadKind] = useState('');
...
39:   const reportQuery = (sDate = startDate, eDate = endDate, hId = holderId) => {
40:     if (!sDate || !eDate) throw new Error('Tanggal mulai dan tanggal sampai wajib diisi');
41:     const params = new URLSearchParams({ start_date: sDate, end_date: eDate });
42:     if (hId) params.set('pemegang_id', hId);
43:     return params.toString();
44:   };
...
73:   const downloadReport = async (kind) => {
74:     setDownloadKind(kind);
75:     try {
76:       await downloadFile(
77:         `/reports/kaskecil/${kind}?${reportQuery()}`,
78:         `laporan-kas-kecil-${startDate}-${endDate}.${kind === 'excel' ? 'xlsx' : 'pdf'}`,
79:       );
80:     } catch (error) {
81:       toast(error.message || 'Gagal mengunduh laporan', 'error');
82:     } finally {
83:       setDownloadKind('');
84:     }
85:   };
...
189:         {/* Action Buttons (Unduh PDF & Unduh Excel - Menjaga Kontrak Pengujian) */}
190:         <div className="flex items-center gap-2">
191:           <Button
192:             variant="secondary"
193:             onClick={() => downloadReport('pdf')}
194:             disabled={!data || Boolean(downloadKind)}
195:             title="Unduh laporan dalam format PDF"
196:           >
197:             {downloadKind === 'pdf' ? '⏳ Menyiapkan PDF...' : '📄 Unduh PDF'}
198:           </Button>
199:           <Button
200:             variant="secondary"
201:             onClick={() => downloadReport('excel')}
202:             disabled={!data || Boolean(downloadKind)}
203:             title="Unduh laporan dalam format Excel"
204:           >
205:             {downloadKind === 'excel' ? '⏳ Menyiapkan Excel...' : '📊 Unduh Excel'}
206:           </Button>
207:         </div>
208:       </div>
```
*(Catatan: tidak ada tombol `window.print()` maupun kelas `print:*` di `KasKecilLaporanPage.jsx`.)*

---

## 8. Aturan `@media print` di [index.css](file:///c:/Users/athia/Documents/00CEPLOK%201/frontend-v2/src/index.css#L202-L393) (Baris 202–393)

```css
202: /* ════════════════════════════════════════════════════════════════════════════
203:    WYSIWYG PRINT ISOLATION: SLIP KLIP NOTA FISIK (A5 LANDSCAPE)
204:    Mencegah cetakan "printscreen" / modal background.
205:    Hanya lembar nota #printable-slip-sheet yang dicetak secara bersih dan presisi.
206:    ════════════════════════════════════════════════════════════════════════════ */
207: @media print {
208:   body.slip-klip-printing-active {
209:     background: #ffffff !important;
210:     color: #000000 !important;
211:     overflow: visible !important;
212:   }
213: 
214:   body.slip-klip-printing-active * {
215:     visibility: hidden !important;
216:   }
217: 
218:   body.slip-klip-printing-active #printable-slip-sheet,
219:   body.slip-klip-printing-active #printable-slip-sheet * {
220:     visibility: visible !important;
221:     -webkit-print-color-adjust: exact !important;
222:     print-color-adjust: exact !important;
223:   }
224: 
225:   body.slip-klip-printing-active #printable-slip-sheet {
226:     position: absolute !important;
227:     left: 0 !important;
228:     top: 0 !important;
229:     width: 100% !important;
230:     max-width: 100% !important;
231:     margin: 0 !important;
232:     padding: 0 0 0 22mm !important;
233:     border: none !important;
234:     box-shadow: none !important;
235:     background: #ffffff !important;
236:   }
237: 
238:   body.slip-klip-printing-active .clip-margin-guide,
239:   body.slip-klip-printing-active .no-print,
240:   body.slip-klip-printing-active .print-hidden {
241:     display: none !important;
242:     visibility: hidden !important;
243:   }
244: 
245:   @page {
246:     size: A5 landscape;
247:     margin: 6mm 8mm 6mm 6mm;
248:   }
249: }
...
380:   .no-print {
381:     display: none !important;
382:   }
383: 
384:   .print-only {
385:     display: block !important;
386:   }
387: }
388: 
389: @media screen {
390:   .print-only {
391:     display: none !important;
392:   }
393: }
```
*(Catatan: blok `@media print` di `index.css:207-249` hanya aktif bila `body` memiliki kelas `slip-klip-printing-active`, namun aturan `@page { size: A5 landscape; margin: 6mm 8mm 6mm 6mm; }` di baris 245-248 bersifat global di dalam `@media print`!)*
