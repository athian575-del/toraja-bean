import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
// [FULL FROZEN FILE]
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import CoaSelect from '../components/CoaSelect';
import SearchableSelect from '../components/ui/SearchableSelect';
import CashDocumentPreviewModal from '../components/CashDocumentPreviewModal';
import { useToast } from '../context/ToastContext';
import { useDraft } from '../hooks/useDraft';
import {
  getCashTransactions, getCashTransaction, createCashTransaction,
  voidCash, precheckCash, getNextCashNumber,
  printCashDisbursement, getSubledgerCoaRules,
} from '../api/cash';
import { getVendors } from '../api/partner';

const formatDraftTime = (ts) => {
  if (!ts) return '';
  return new Date(ts).toLocaleString('id-ID', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', second: '2-digit'
  });
};

const MODUL = 'KK';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) => {
 *   const num = parseFloat(val ?? 0);
 *   const hasDecimals = num % 1 !== 0;
 *   return new Intl.NumberFormat('id-ID', {
 *     style: 'currency',
 *     currency: 'IDR',
 *     minimumFractionDigits: hasDecimals ? 2 : 0,
 *     maximumFractionDigits: 2,
 *   }).format(num);
 * };
 * ============================================================================== */

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '-';
 *   return new Date(d).toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const today = () => getLocalDateStr();

const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '', vendor_kode: '' });

export default function KasKeluarPage() {
  const { toast } = useToast();

  const [rows, setRows]         = useState([]);
  const [loading, setLoading]   = useState(true);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate]     = useState('');

  const [detailOpen, setDetailOpen]       = useState(false);
  const [detailData, setDetailData]       = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [previewSheetOpen, setPreviewSheetOpen] = useState(false);
  const [printOpen, setPrintOpen] = useState(false);
  const [printLoading, setPrintLoading] = useState(false);

  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving]         = useState(false);
  const [nextNum, setNextNum]       = useState('');
  const [vendors, setVendors]       = useState([]);
  const [subledgerRules, setSubledgerRules] = useState(null);
  const [form, setForm] = useState({
    tanggal: today(), keterangan: '', cost_center: '',
    lines: [emptyLine(), emptyLine()],
  });

  const vendorCoaSet = useMemo(
    () => new Set(subledgerRules?.vendor_coa_kodes || []),
    [subledgerRules]
  );
  const akunUmVendorKode = subledgerRules?.akun_um_vendor_kode || '';
  const blockedKkMap = useMemo(
    () => subledgerRules?.blocked_manual_coas?.by_module?.KK || {},
    [subledgerRules]
  );
  const blockedKkSet = useMemo(
    () => new Set(Object.keys(blockedKkMap)),
    [blockedKkMap]
  );

  useEffect(() => {
    getVendors()
      .then((res) => {
        const list = Array.isArray(res) ? res : (res?.data || []);
        setVendors(list.map((v) => ({ value: v.kode, label: `${v.kode} - ${v.nama}` })));
      })
      .catch((e) => toast(e?.message || 'Gagal memuat daftar vendor', 'error'));

    getSubledgerCoaRules()
      .then((res) => setSubledgerRules(res || { vendor_coa_kodes: [], akun_um_vendor_kode: '', akun_hutang_kode: '' }))
      .catch((e) => toast(e?.message || 'Gagal memuat aturan COA subledger vendor', 'error'));
  }, [toast]);

  // ── Draft Autosave (Phase 2)
  const {
    data: draftData,
    needsRestore,
    lastSavedAt,
    saveDraft,
    clearDraft,
    dismissRestore,
  } = useDraft('kas_keluar', 'create');

  useEffect(() => {
    if (!createOpen) return;
    const hasContent = form.keterangan || form.cost_center || form.lines.some(l => l.coa_kode || l.debit || l.kredit || l.vendor_kode);
    if (hasContent) {
      saveDraft(form);
    }
  }, [form, createOpen, saveDraft]);

  const [voidLoading, setVoidLoading] = useState(null);

  const loadRows = useCallback(() => {
    setLoading(true);
    getCashTransactions(MODUL, fromDate, toDate)
      .then((res) => {
        // Normalize: backend may return array or { data: [...] }
        const arr = Array.isArray(res) ? res : (res?.data ?? []);
        setRows(arr);
      })
      .catch((e) => toast(e?.message || 'Gagal memuat data', 'error'))
      .finally(() => setLoading(false));
  }, [fromDate, toDate, toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadRows, 0);
    return () => window.clearTimeout(timer);
  }, [loadRows]);

  useEffect(() => {
    if (!createOpen) return;
    let cancelled = false;
    getNextCashNumber(MODUL, form.tanggal)
      .then((r) => { if (!cancelled) setNextNum(r?.next_number || ''); })
      .catch(() => { if (!cancelled) setNextNum('(auto)'); });
    return () => { cancelled = true; };
  }, [createOpen, form.tanggal]);

  const openDetail = (id) => {
    setDetailOpen(true); setDetailLoading(true);
    getCashTransaction(id)
      .then(setDetailData)
      .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
      .finally(() => setDetailLoading(false));
  };
  const closeDetail = () => { setDetailOpen(false); setDetailData(null); };

  const openPrint = () => {
    setPrintOpen(true);
  };

  const handlePrint = async () => {
    if (!detailData) return;
    setPrintLoading(true);
    try {
      await printCashDisbursement(detailData.kode);
      toast('Bukti Kas/Bank Keluar berhasil dicetak dan dicatat pada audit', 'success');
      setPrintOpen(false);
    } catch (e) {
      toast(e?.message || 'Gagal mencetak Bukti Kas/Bank Keluar', 'error');
    } finally {
      setPrintLoading(false);
    }
  };

  const openCreate = () => {
    setForm({ tanggal: today(), keterangan: '', cost_center: '', lines: [emptyLine(), emptyLine()] });
    setCreateOpen(true);
  };
  const closeCreate = () => setCreateOpen(false);

  const parseNum = (val) => {
    // Handle Indonesian display format "83.333,54" → 83333.54
    // and raw format "83333.54" → 83333.54
    let s = String(val || 0).trim();
    if (s.includes(',')) {
      // Display format: dots are thousands-separators, comma is decimal
      s = s.replace(/\./g, '').replace(',', '.');
    }
    return parseFloat(s) || 0;
  };

  const setLine = (idx, field, val) => {
    if (field === 'coa_kode' && val && blockedKkMap[val]) {
      toast(blockedKkMap[val].reason, 'error');
      return;
    }
    setForm((prev) => {
      const nextLines = prev.lines.map((l, i) => {
        if (i !== idx) return l;
        const newLine = { ...l, [field]: val };
        // Task 3: Baris 0 adalah Sumber Kas/Bank (Kredit murni), Baris 1+ adalah Alokasi Beban (Debit murni)
        if (i === 0) {
          newLine.debit = '';
          newLine.vendor_kode = '';
        } else {
          newLine.kredit = '';
          if (field === 'coa_kode' && !vendorCoaSet.has(val)) {
            newLine.vendor_kode = '';
          }
        }
        return newLine;
      });

      // Auto-sync ergonomis: Kredit baris 0 otomatis mengikuti total Debit baris alokasi (idx > 0)
      if (idx > 0 && field === 'debit') {
        const sumDebit = nextLines.slice(1).reduce((s, l) => s + parseNum(l.debit), 0);
        if (sumDebit > 0) {
          nextLines[0].kredit = String(sumDebit);
        }
      }

      return { ...prev, lines: nextLines };
    });
  };

  const addLine    = () => setForm((prev) => ({ ...prev, lines: [...prev.lines, emptyLine()] }));
  const removeLine = (idx) => setForm((prev) => {
    // Baris 0 (Sumber Kas/Bank) tidak boleh dihapus, minimal 2 baris total (1 sumber + 1 alokasi)
    if (idx === 0 || prev.lines.length <= 2) return prev;
    const nextLines = prev.lines.filter((_, i) => i !== idx);
    const sumDebit = nextLines.slice(1).reduce((s, l) => s + parseNum(l.debit), 0);
    if (sumDebit > 0) {
      nextLines[0].kredit = String(sumDebit);
    }
    return { ...prev, lines: nextLines };
  });

  const totalDebit  = form.lines.reduce((s, l) => s + parseNum(l.debit), 0);
  const totalKredit = form.lines.reduce((s, l) => s + parseNum(l.kredit), 0);
  const selisih     = Math.abs(totalDebit - totalKredit);
  const isBalanced  = totalDebit > 0 && totalKredit > 0 && selisih < 0.001;
  const allCoaFilled = form.lines.every((l) => l.coa_kode);
  const missingVendorIdx = form.lines.findIndex(
    (l, i) => i > 0 && (parseNum(l.debit) > 0 || parseNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode
  );
  const allVendorFilled = missingVendorIdx === -1;
  const blockedLineIdx = form.lines.findIndex(
    (l) => l.coa_kode && blockedKkMap[l.coa_kode]
  );
  const blockedLineRule = blockedLineIdx !== -1 ? blockedKkMap[form.lines[blockedLineIdx].coa_kode] : null;
  const canSave     = isBalanced && allCoaFilled && allVendorFilled && !blockedLineRule && form.tanggal && !saving;

  const handleSave = async () => {
    if (!canSave) return;

    // Guard Frontend Akun Kontrol Subledger
    if (blockedLineRule) {
      toast(blockedLineRule.reason, 'error');
      return;
    }

    // Uji 1: Prevent negative nominal
    const hasNegative = form.lines.some(l => parseNum(l.debit) < 0 || parseNum(l.kredit) < 0);
    if (hasNegative) { toast('Nominal tidak boleh bernilai negatif (minus)', 'error'); return; }

    for (let i = 1; i < form.lines.length; i += 1) {
      const l = form.lines[i];
      if ((parseNum(l.debit) > 0 || parseNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode) {
        toast(`Baris ke-${i + 1} (COA ${l.coa_kode}): Wajib memilih Vendor.`, 'error');
        return;
      }
    }

    setSaving(true);
    try {
      const body = {
        tanggal: form.tanggal,
        modul: MODUL,
        keterangan: form.keterangan,
        cost_center: form.cost_center,
        lines: form.lines.map((l, idx) => ({
          coa_kode: l.coa_kode,
          debit: parseNum(l.debit),
          kredit: parseNum(l.kredit),
          keterangan: l.keterangan || '',
          vendor_kode: (idx > 0 && vendorCoaSet.has(l.coa_kode) && l.vendor_kode) ? l.vendor_kode : null,
        })),
      };
      const res = await createCashTransaction(body);
      await clearDraft();
      toast(`Kas Keluar ${res.no_dokumen} berhasil disimpan`, 'success');
      closeCreate();
      loadRows();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleVoid = async (id) => {
    setVoidLoading(id);
    try {
      const pre = await precheckCash(id);
      if (!pre.can_delete) { toast(pre.reason || 'Tidak bisa di-void', 'error'); return; }
      if (!window.confirm(`Void transaksi ini? Mempengaruhi ${pre.impact?.lines || 0} baris jurnal.`)) return;
      await voidCash(id);
      toast('Transaksi berhasil di-void', 'success');
      loadRows();
      if (detailOpen) closeDetail();
    } catch (e) {
      toast(e?.message || 'Gagal void', 'error');
    } finally {
      setVoidLoading(null);
    }
  };

  const inputClass = 'w-full px-4 py-2.5 min-h-[42px] bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-[13px] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)] transition-all';

  const columns = [
    { key: 'tanggal',      label: 'Tanggal',      width: '110px', render: (v) => formatDate(v) },
    {
      key: 'kode', label: 'No Dokumen', width: '180px',
      render: (v, row) => (
        <button className="text-[var(--color-blue)] hover:underline font-medium text-left" onClick={() => openDetail(row.kode)}>
          {v}
        </button>
      ),
    },
    {
      key: 'keterangan', label: 'Keterangan',
      render: (v) => { const t = v || '-'; return t.length > 60 ? t.slice(0, 60) + '…' : t; },
    },
    { key: 'total_debit',  label: 'Total Debit',  width: '140px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
    { key: 'total_kredit', label: 'Total Kredit', width: '140px', render: (v) => <span className="font-mono-num">{formatRp(v)}</span> },
    {
      key: '_actions', label: '', width: '150px',
      render: (_, row) => (
        <div className="flex gap-1">
          <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
          <Button size="sm" variant="ghost" onClick={() => {
            getCashTransaction(row.kode).then(data => {
              setDetailData(data);
              setPreviewSheetOpen(true);
            }).catch(e => toast(e?.message || 'Gagal memuat pratinjau', 'error'));
          }}>Pratinjau</Button>
          <Button size="sm" variant="ghost" onClick={() => handleVoid(row.kode)} loading={voidLoading === row.kode}
            className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]">
            Void
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      {/* ── Restore Prompt */}
      {needsRestore && draftData && (
        <div className="p-4 bg-primary/10 border border-primary/30 rounded-xl flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-primary/20 text-primary">
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <div>
              <div className="text-sm font-semibold text-text">Draf Tersimpan Ditemukan (kas_keluar)</div>
              <div className="text-xs text-text-muted">
                Tersimpan lokal: {formatDraftTime(lastSavedAt)}. Apakah Anda ingin melanjutkan draf ini?
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={() => clearDraft()}>Buang</Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                const restoredLines = (Array.isArray(draftData.lines) && draftData.lines.length >= 2
                  ? draftData.lines
                  : [emptyLine(), emptyLine()]
                ).map((l) => ({ ...emptyLine(), ...l, vendor_kode: l.vendor_kode || '' }));
                setForm({
                  tanggal: today(),
                  keterangan: '',
                  cost_center: '',
                  ...draftData,
                  lines: restoredLines,
                });
                setCreateOpen(true);
                dismissRestore();
              }}
            >
              Lanjutkan
            </Button>
          </div>
        </div>
      )}

      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Kas Keluar</h2>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">Pengeluaran kas — modul KK</p>
        </div>
        <Button onClick={openCreate}>+ Kas Keluar Baru</Button>
      </div>

      <div className="p-3 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
        <span className="font-semibold">Batasan Modul Kas Keluar (KK):</span> Hanya untuk pengeluaran operasional/biaya langsung dan setor DP Vendor. Dilarang menginput Kasbon, Kas Kecil, Pelunasan Hutang/Gaji, atau Persediaan dari sini — gunakan modul resminya. Untuk transfer antar-kas/bank, gunakan <strong>Jurnal Umum (JU)</strong>.
      </div>

      <Card padding="sm">
        <div className="flex items-end gap-3 flex-wrap">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Dari Tanggal</label>
            <input type="date" className={`${inputClass} w-full sm:w-40`} value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Sampai Tanggal</label>
            <input type="date" className={`${inputClass} w-full sm:w-40`} value={toDate} onChange={(e) => setToDate(e.target.value)} />
          </div>
          <Button variant="secondary" onClick={loadRows}>Cari</Button>
          {(fromDate || toDate) && (
            <Button variant="ghost" size="sm" onClick={() => { setFromDate(''); setToDate(''); }}>Reset</Button>
          )}
        </div>
      </Card>

      <Card padding="sm">
        <DataTable columns={columns} data={rows} loading={loading} emptyText="Belum ada transaksi. Mulai catat pengeluaran kas pertama Anda dengan menekan '+ Kas Keluar Baru'." />
      </Card>

      {/* Detail Modal */}
      <Modal isOpen={detailOpen} onClose={closeDetail} title="Detail Kas Keluar" size="lg"
        footer={
          detailData ? (
            <div className="flex items-center justify-end gap-2 w-full">
              <Button variant="secondary" size="sm" onClick={() => setPreviewSheetOpen(true)}>
                🧾 Pratinjau Lembar Bukti
              </Button>
              <Button size="sm" onClick={openPrint}>Cetak PDF</Button>
              {!detailData.is_void && (
                <Button variant="danger" size="sm" onClick={() => handleVoid(detailData.kode)} loading={voidLoading === detailData?.kode}>
                  Void
                </Button>
              )}
            </div>
          ) : null
        }
      >
        {detailLoading ? (
          <div className="text-center text-[var(--color-muted)] py-8">Memuat detail…</div>
        ) : detailData ? (
          <div className="flex flex-col h-full space-y-4">
            <div className="grid grid-cols-2 gap-4 text-sm shrink-0">
              <div><span className="text-[var(--color-muted)]">Tanggal</span><div className="font-medium">{formatDate(detailData.tanggal)}</div></div>
              <div><span className="text-[var(--color-muted)]">No Dokumen</span><div className="font-medium font-mono-num">{detailData.kode}</div></div>
              <div><span className="text-[var(--color-muted)]">Modul</span><div className="font-medium">{detailData.modul}</div></div>
              <div><span className="text-[var(--color-muted)]">Keterangan</span><div className="font-medium">{detailData.keterangan || '-'}</div></div>
            </div>
            <div className="flex-1 min-h-0 overflow-y-auto border border-[var(--color-border)] rounded-md">
              <table className="w-full text-sm text-left">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase sticky top-0 z-10 shadow-sm">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)]">Pilih Akun</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)]">Nama Akun</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Debit</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)] text-right">Kredit</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)]">Keterangan</th>
                  </tr>
                </thead>
                <tbody>
                  {(detailData.lines || []).map((l, i) => (
                    <tr key={i} className="border-b border-[var(--color-border)]">
                      <td className="px-3 py-2 font-mono-num">{l.coa_kode}</td>
                      <td className="px-3 py-2">
                        <div>{l.coa_nama || '-'}</div>
                        {l.vendor_kode && (
                          <div className="mt-1 inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-medium bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800/40">
                            Vendor: {l.vendor_nama ? `${l.vendor_nama} (${l.vendor_kode})` : l.vendor_kode}
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.debit) > 0 ? formatRp(l.debit) : ''}</td>
                      <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.kredit) > 0 ? formatRp(l.kredit) : ''}</td>
                      <td className="px-3 py-2 text-[var(--color-muted)]">{l.keterangan || ''}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot className="font-semibold bg-[var(--color-bg)]">
                  <tr>
                    <td colSpan={2} className="px-3 py-2 text-right">Total</td>
                    <td className="px-3 py-2 text-right font-mono-num">
                      {formatRp((detailData.lines || []).reduce((s, l) => s + parseFloat(l.debit || 0), 0))}
                    </td>
                    <td className="px-3 py-2 text-right font-mono-num">
                      {formatRp((detailData.lines || []).reduce((s, l) => s + parseFloat(l.kredit || 0), 0))}
                    </td>
                    <td></td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
        ) : null}
      </Modal>

      <Modal
        isOpen={printOpen}
        onClose={() => !printLoading && setPrintOpen(false)}
        title="Cetak Bukti Kas/Bank Keluar"
        size="sm"
        footer={
          <div className="flex items-center justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setPrintOpen(false)} disabled={printLoading}>Batal</Button>
            <Button onClick={handlePrint} loading={printLoading} disabled={printLoading}>Cetak PDF</Button>
          </div>
        }
      >
        <p className="text-sm text-[var(--color-muted)]">
          Cetak dokumen resmi untuk bukti pengeluaran <span className="font-mono-num font-semibold text-[var(--color-fg)]">{detailData?.kode}</span>? Identitas pencetak dicatat otomatis dari sesi login aktif.
        </p>
      </Modal>

      {/* Create Modal */}
      <Modal isOpen={createOpen} onClose={closeCreate} title="Kas Keluar Baru" size="2xl" fullHeight={true} closeOnBackdrop={false}
        footer={
          <div className="flex items-center gap-4 w-full">
            <div className="flex-1 text-sm bg-[var(--color-bg)] px-4 py-2 rounded-lg border border-[var(--color-border)] shadow-sm inline-flex items-center w-fit">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mr-2">Debit:</span>
              <span className="font-mono-num font-bold text-[var(--color-blue-dark)] text-[15px]">{formatRp(totalDebit)}</span>
              <span className="mx-3 text-[var(--color-muted)] opacity-50">|</span>
              <span className="text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mr-2">Kredit:</span>
              <span className="font-mono-num font-bold text-[var(--color-blue-dark)] text-[15px]">{formatRp(totalKredit)}</span>
              {selisih > 0.01 && <span className="ml-3 text-[var(--color-red)] text-[11px] font-bold tracking-wider uppercase bg-[var(--color-red-light)] px-2 py-0.5 rounded-md">(Selisih: {formatRp(selisih)})</span>}
              {isBalanced && <span className="ml-3 text-[var(--color-green-dark)] bg-[var(--color-green-light)] px-2 py-0.5 rounded-md text-[11px] font-bold tracking-wider uppercase shadow-sm">✓ Balanced</span>}
              {!allVendorFilled && (
                <span className="ml-3 text-[var(--color-red)] bg-[var(--color-red-light)] px-2 py-0.5 rounded-md text-[11px] font-semibold">
                  ⚠ Baris #{missingVendorIdx + 1}: Wajib pilih Vendor
                </span>
              )}
            </div>
            <Button variant="secondary" onClick={closeCreate}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={!canSave || saving}>Simpan</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full h-full flex flex-col min-h-0">
        <div className="mb-3 p-2.5 rounded-lg bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200 shrink-0">
          <span className="font-semibold">SOP Kas Keluar (KK):</span> Hanya untuk pengeluaran operasional/biaya langsung &amp; DP Vendor. Akun kontrol subledger (Kasbon, Kas Kecil, Hutang/Piutang, Gaji, Persediaan) dikecualikan agar subledger &amp; Buku Besar tetap selaras. Untuk transfer antar-kas/bank, gunakan <strong>Jurnal Umum (JU)</strong>.
          {blockedLineRule && (
            <div className="mt-1.5 font-semibold text-rose-700 dark:text-rose-300">
              ⚠ Baris #{blockedLineIdx + 1}: {blockedLineRule.reason}
            </div>
          )}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 min-h-0">
          {/* KIRI: HEADER DOKUMEN */}
          <div className="lg:col-span-3 space-y-5 bg-[var(--color-bg)] p-5 rounded-xl border border-[var(--color-border)] self-start sticky top-0 shadow-sm">
            <h3 className="text-[13px] uppercase tracking-wider font-bold border-b border-[var(--color-border)] pb-2 text-[var(--color-text)]">
              Informasi Dokumen
            </h3>
            <div>
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1.5">Tanggal *</label>
              <input type="date" className={inputClass} value={form.tanggal}
                onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))} />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1.5">No Dokumen</label>
              <input type="text" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed font-mono-num text-[var(--color-muted)] font-medium`}
                value={nextNum || '(auto-generated)'} readOnly />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1.5">Keterangan</label>
              <textarea rows="3" className={`${inputClass} resize-none placeholder-[var(--color-muted)]`} value={form.keterangan} placeholder="Tuliskan detail pengeluaran kas..."
                onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))} />
            </div>
          </div>

          {/* KANAN: BARIS JURNAL */}
          <div className="lg:col-span-9 flex flex-col h-full min-h-0">
            <div className="flex items-center justify-between mb-2 shrink-0">
              <span className="text-sm font-semibold">Baris Jurnal</span>
              <Button size="sm" variant="secondary" onClick={addLine}>+ Baris</Button>
            </div>
            <div className="flex-1 min-h-0 overflow-auto bg-[var(--color-card)] rounded-xl border border-[var(--color-border)] shadow-sm">
              <table className="w-full text-sm relative">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)] sticky top-0 z-10 shadow-sm">
                  <tr>
                    <th className="px-2 py-2 text-left" style={{ minWidth: 280 }}>Pilih Akun</th>
                    <th className="px-2 py-2 text-right" style={{ minWidth: 150 }}>Debit (Pengeluaran)</th>
                    <th className="px-2 py-2 text-right" style={{ minWidth: 150 }}>Kredit (Kas/Bank)</th>
                    <th className="px-2 py-2 text-left" style={{ minWidth: 220 }}>Keterangan</th>
                    <th className="px-2 py-2" style={{ width: 45 }}></th>
                  </tr>
                </thead>
                <tbody>
                  {form.lines.map((line, idx) => {
                    const isSourceLine = idx === 0;
                    return (
                      <tr key={idx} className={`border-b border-[var(--color-border)] group transition-all duration-200 ${isSourceLine ? 'bg-amber-500/5 dark:bg-amber-500/10' : ''}`}>
                        <td className="px-2 py-1.5">
                          <div className="flex items-center gap-1.5">
                            {isSourceLine ? (
                              <span className="text-[10px] font-bold text-amber-700 dark:text-amber-300 bg-amber-500/20 px-1.5 py-0.5 rounded shrink-0" title="Akun Kas/Bank sumber pengeluaran dana">
                                KAS/BANK
                              </span>
                            ) : (
                              <span className="text-[10px] font-bold text-blue-700 dark:text-blue-300 bg-blue-500/20 px-1.5 py-0.5 rounded shrink-0" title="Akun alokasi beban/biaya/aset">
                                ALOKASI #{idx}
                              </span>
                            )}
                            <div className="flex-1 min-w-0">
                              <CoaSelect 
                                value={line.coa_kode} 
                                onChange={(v) => setLine(idx, 'coa_kode', v)}
                                filterType={isSourceLine ? "CASH_BANK" : "CASH_OUT_ALLOCATION"}
                                excludeSet={blockedKkSet}
                              />
                              {!isSourceLine && vendorCoaSet.has(line.coa_kode) && (
                                <div className="mt-1.5 space-y-1">
                                  <div className="text-[11px] font-medium text-indigo-700 dark:text-indigo-300">
                                    {line.coa_kode === akunUmVendorKode
                                      ? 'Vendor (Wajib — DP Vendor terbaca di Pelunasan AP / POTONG_DP)'
                                      : 'Vendor (Wajib untuk akun subledger vendor)'}
                                  </div>
                                  <SearchableSelect
                                    options={vendors}
                                    value={line.vendor_kode || ''}
                                    onChange={(v) => setLine(idx, 'vendor_kode', v)}
                                    placeholder="-- Pilih Vendor --"
                                  />
                                  {parseNum(line.debit) > 0 && !line.vendor_kode && (
                                    <div className="text-[11px] font-medium text-[var(--color-red)]">
                                      Wajib memilih Vendor untuk baris ini.
                                    </div>
                                  )}
                                </div>
                              )}
                            </div>
                          </div>
                        </td>
                        <td className="px-2 py-1.5">
                          {isSourceLine ? (
                            <input 
                              disabled 
                              className={`${inputClass} px-2 py-1 text-[13px] text-center font-mono-num bg-[var(--color-bg)] opacity-40 cursor-not-allowed`}
                              value="" 
                              placeholder="— Terkunci —" 
                              title="Akun Kas/Bank pengeluaran tidak boleh berada di posisi Debit"
                            />
                          ) : (
                            <CurrencyInput 
                              allowDecimal={true} 
                              min="0" 
                              step="any" 
                              className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
                              value={line.debit} 
                              onChange={(e) => setLine(idx, 'debit', e.target.value)} 
                              placeholder="0" 
                            />
                          )}
                        </td>
                        <td className="px-2 py-1.5">
                          {isSourceLine ? (
                            <CurrencyInput 
                              allowDecimal={true} 
                              min="0" 
                              step="any" 
                              className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num font-bold text-amber-600 dark:text-amber-400 border-amber-300 dark:border-amber-700 transition-colors`}
                              value={line.kredit} 
                              onChange={(e) => setLine(idx, 'kredit', e.target.value)} 
                              placeholder="0" 
                            />
                          ) : (
                            <input 
                              disabled 
                              className={`${inputClass} px-2 py-1 text-[13px] text-center font-mono-num bg-[var(--color-bg)] opacity-40 cursor-not-allowed`}
                              value="" 
                              placeholder="— Terkunci —" 
                              title="Rincian alokasi beban/biaya wajib berada di posisi Debit"
                            />
                          )}
                        </td>
                        <td className="px-2 py-1.5">
                          <input 
                            type="text" 
                            className={`${inputClass} px-2 py-1 text-[13px] border-transparent group-hover:border-[var(--color-border)] transition-colors`} 
                            value={line.keterangan}
                            onChange={(e) => setLine(idx, 'keterangan', e.target.value)} 
                            placeholder={isSourceLine ? "Pengeluaran kas/bank..." : "Keterangan rincian..."} 
                          />
                        </td>
                        <td className="px-2 py-1.5 text-center">
                          {!isSourceLine && form.lines.length > 2 && (
                            <button 
                              className="text-[var(--color-muted)] hover:text-[var(--color-red)] transition-colors font-bold px-2 py-1 rounded hover:bg-[var(--color-red-light)]"
                              onClick={() => removeLine(idx)} 
                              title="Hapus baris alokasi"
                            >
                              ×
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
        </fieldset>
      </Modal>

      {/* Modal Pratinjau Bukti Kas Keluar (A5 Landscape Screen-First) */}
      <CashDocumentPreviewModal
        isOpen={previewSheetOpen}
        onClose={() => setPreviewSheetOpen(false)}
        data={detailData}
        type="KK"
        onPrinted={loadRows}
      />
    </div>
  );
}
