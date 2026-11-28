import { getLocalDateStr, formatDate } from '../utils/date';
import { formatRp } from '../utils/format';
import { CurrencyInput } from '../components/ui';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, Modal } from '../components/ui';
import CoaSelect from '../components/CoaSelect';
import SearchableSelect from '../components/ui/SearchableSelect';
import { useToast } from '../context/ToastContext';
import { useDraft } from '../hooks/useDraft';
import {
  getJournals, getJournal, createJournal,
  deleteJournal, precheckJournal, getNextNumber,
  previewJournalVoucher, printJournalVoucher, getSubledgerCoaRules
} from '../api/journal';
import { getProjects } from '../api/project';
import { getVendors } from '../api/partner';

const formatDraftTime = (ts) => {
  if (!ts) return '';
  return new Date(ts).toLocaleString('id-ID', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', second: '2-digit'
  });
};

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) => {
 *   const num = parseFloat(val ?? 0);
 *   return new Intl.NumberFormat('id-ID', {
 *     style: 'currency', currency: 'IDR',
 *     minimumFractionDigits: 0, maximumFractionDigits: 0
 *   }).format(num);
 * };
 * ============================================================================== */

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '-';
 *   const dt = new Date(d);
 *   return dt.toLocaleDateString('id-ID', { day: '2-digit', month: '2-digit', year: 'numeric' });
 * };
 * ============================================================================== */

const today = () => getLocalDateStr();

const emptyLine = () => ({ coa_kode: '', debit: '', kredit: '', keterangan: '', cost_center: '', vendor_kode: '' });

// ─────────────────────────────────────────────
// MAIN PAGE
// ─────────────────────────────────────────────
export default function JournalPage() {
  const { toast } = useToast();

  // ── List state
  const [journals, setJournals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [filterModul, setFilterModul] = useState('');
  const [projects, setProjects] = useState([]);
  const [vendors, setVendors] = useState([]);
  const [subledgerRules, setSubledgerRules] = useState(null);

  const vendorCoaSet = useMemo(
    () => new Set(subledgerRules?.vendor_coa_kodes || []),
    [subledgerRules]
  );
  const akunUmVendorKode = subledgerRules?.akun_um_vendor_kode || '';
  const blockedJuMap = useMemo(
    () => subledgerRules?.blocked_manual_coas?.by_module?.JU || {},
    [subledgerRules]
  );
  const blockedJuSet = useMemo(
    () => new Set(Object.keys(blockedJuMap)),
    [blockedJuMap]
  );

  useEffect(() => {
    getProjects()
      .then((res) => setProjects(Array.isArray(res) ? res : (res?.data || [])))
      .catch(() => {});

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

  // ── Detail modal
  const [detailOpen, setDetailOpen] = useState(false);
  const [detailData, setDetailData] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [printOpen, setPrintOpen] = useState(false);
  const [printLoading, setPrintLoading] = useState(false);

  // ── Create modal
  const [createOpen, setCreateOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [nextNum, setNextNum] = useState('');
  const [form, setForm] = useState({
    tanggal: today(),
    keterangan: '',
    cost_center: '',
    lines: [emptyLine(), emptyLine()],
  });

  // ── Draft Autosave (Phase 2)
  const {
    data: draftData,
    needsRestore,
    lastSavedAt,
    saveDraft,
    clearDraft,
    dismissRestore,
  } = useDraft('journal', 'create');

  useEffect(() => {
    if (!createOpen) return;
    const hasContent = form.keterangan || form.cost_center || form.lines.some(l => l.coa_kode || l.debit || l.kredit || l.cost_center || l.vendor_kode);
    if (hasContent) {
      saveDraft(form);
    }
  }, [form, createOpen, saveDraft]);

  // ── Void state
  const [voidLoading, setVoidLoading] = useState(null);

  // ── Load journals
  const loadJournals = useCallback(() => {
    setLoading(true);
    getJournals(filterModul, fromDate, toDate)
      .then(setJournals)
      .catch((e) => toast(e?.message || 'Gagal memuat jurnal', 'error'))
      .finally(() => setLoading(false));
  }, [filterModul, fromDate, toDate, toast]);

  useEffect(() => {
    const timer = window.setTimeout(loadJournals, 0);
    return () => window.clearTimeout(timer);
  }, [loadJournals]);

  // ── Load next number when create modal opens or tanggal changes
  useEffect(() => {
    if (!createOpen) return;
    getNextNumber('JU', form.tanggal)
      .then((r) => setNextNum(r.next_number || ''))
      .catch(() => setNextNum('(auto)'));
  }, [createOpen, form.tanggal]);

  // ── Detail
  const openDetail = (id) => {
    setDetailOpen(true);
    setDetailLoading(true);
    getJournal(id)
      .then(setDetailData)
      .catch((e) => { toast(e?.message || 'Gagal memuat detail', 'error'); setDetailOpen(false); })
      .finally(() => setDetailLoading(false));
  };

  const closeDetail = () => { setDetailOpen(false); setDetailData(null); };

  const handlePreview = async () => {
    if (!detailData) return;
    setPreviewLoading(true);
    try {
      await previewJournalVoucher(detailData.kode || detailData.no_dokumen);
    } catch (e) {
      toast(e?.message || 'Gagal membuat preview PDF', 'error');
    } finally {
      setPreviewLoading(false);
    }
  };

  const openPrint = () => {
    setPrintOpen(true);
  };

  const handlePrint = async () => {
    if (!detailData) return;
    setPrintLoading(true);
    try {
      await printJournalVoucher(detailData.kode || detailData.no_dokumen);
      toast('Bukti Memorial berhasil dicetak dan dicatat pada audit', 'success');
      setPrintOpen(false);
    } catch (e) {
      toast(e?.message || 'Gagal mencetak Bukti Memorial', 'error');
    } finally {
      setPrintLoading(false);
    }
  };

  // ── Create
  const openCreate = () => {
    setForm({ tanggal: today(), keterangan: '', cost_center: '', lines: [emptyLine(), emptyLine()] });
    setCreateOpen(true);
  };

  const closeCreate = () => { setCreateOpen(false); };

  const setLine = (idx, field, val) => {
    if (field === 'coa_kode' && val && blockedJuMap[val]) {
      toast(blockedJuMap[val].reason, 'error');
      return;
    }
    setForm((prev) => {
      const lines = prev.lines.map((l, i) => {
        if (i !== idx) return l;
        const nextLine = { ...l, [field]: val };
        if (field === 'coa_kode' && !vendorCoaSet.has(val)) {
          nextLine.vendor_kode = '';
        }
        return nextLine;
      });
      return { ...prev, lines };
    });
  };

  const addLine = () => setForm((prev) => ({ ...prev, lines: [...prev.lines, emptyLine()] }));

  const removeLine = (idx) => {
    setForm((prev) => {
      if (prev.lines.length <= 2) return prev;
      return { ...prev, lines: prev.lines.filter((_, i) => i !== idx) };
    });
  };

  const parseLineNum = (val) => {
    let s = String(val || 0).trim();
    if (s.includes(',')) {
      s = s.replace(/\./g, '').replace(',', '.');
    }
    return parseFloat(s) || 0;
  };

  const totalDebit  = form.lines.reduce((s, l) => s + parseLineNum(l.debit), 0);
  const totalKredit = form.lines.reduce((s, l) => s + parseLineNum(l.kredit), 0);
  const selisih     = Math.abs(totalDebit - totalKredit);
  const isBalanced  = totalDebit > 0 && totalKredit > 0 && selisih < 0.01;
  const allCoaFilled = form.lines.every((l) => l.coa_kode);
  const missingVendorIdx = form.lines.findIndex(
    (l) => (parseLineNum(l.debit) > 0 || parseLineNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode
  );
  const allVendorFilled = missingVendorIdx === -1;
  const blockedLineIdx = form.lines.findIndex(
    (l) => l.coa_kode && blockedJuMap[l.coa_kode]
  );
  const blockedLineRule = blockedLineIdx !== -1 ? blockedJuMap[form.lines[blockedLineIdx].coa_kode] : null;
  const canSave = isBalanced && allCoaFilled && allVendorFilled && !blockedLineRule && form.tanggal && !saving;

  const handleSave = async () => {
    if (!canSave) return;

    if (blockedLineRule) {
      toast(blockedLineRule.reason, 'error');
      return;
    }

    // Uji 1: Prevent negative nominal
    const hasNegative = form.lines.some(l => parseLineNum(l.debit) < 0 || parseLineNum(l.kredit) < 0);
    if (hasNegative) { toast('Nominal tidak boleh bernilai negatif (minus)', 'error'); return; }

    for (let i = 0; i < form.lines.length; i += 1) {
      const l = form.lines[i];
      if ((parseLineNum(l.debit) > 0 || parseLineNum(l.kredit) > 0) && vendorCoaSet.has(l.coa_kode) && !l.vendor_kode) {
        toast(`Baris ke-${i + 1} (COA ${l.coa_kode}): Wajib memilih Vendor.`, 'error');
        return;
      }
    }

    setSaving(true);
    try {
      const body = {
        tanggal: form.tanggal,
        modul: 'JU',
        keterangan: form.keterangan,
        cost_center: form.cost_center || null,
        lines: form.lines.map((l) => ({
          coa_kode: l.coa_kode,
          debit: parseLineNum(l.debit),
          kredit: parseLineNum(l.kredit),
          keterangan: l.keterangan || '',
          cost_center: l.cost_center || null,
          vendor_kode: (vendorCoaSet.has(l.coa_kode) && l.vendor_kode) ? l.vendor_kode : null,
        })),
      };
      const res = await createJournal(body);
      await clearDraft();
      toast(`Jurnal ${res.no_dokumen} berhasil dibuat`, 'success');
      closeCreate();
      loadJournals();
    } catch (e) {
      toast(e?.message || 'Gagal menyimpan jurnal', 'error');
    } finally {
      setSaving(false);
    }
  };

  // ── Void
  const handleVoid = async (id) => {
    setVoidLoading(id);
    try {
      const pre = await precheckJournal(id);
      if (!pre.can_delete) {
        toast(pre.reason || 'Jurnal tidak bisa di-void', 'error');
        return;
      }
      const confirmed = window.confirm(
        `Void jurnal ini? Akan mempengaruhi ${pre.impact?.lines || 0} baris jurnal.`
      );
      if (!confirmed) return;
      await deleteJournal(id);
      toast('Jurnal berhasil di-void', 'success');
      loadJournals();
      if (detailOpen) closeDetail();
    } catch (e) {
      toast(e?.message || 'Gagal void jurnal', 'error');
    } finally {
      setVoidLoading(null);
    }
  };

  // ── Table columns
  const columns = [
    {
      key: 'tanggal', label: 'Tanggal', width: '110px',
      render: (v) => formatDate(v),
    },
    {
      key: 'kode', label: 'No Dokumen', width: '180px',
      render: (v, row) => (
        <button
          className="text-[var(--color-blue)] hover:underline font-medium text-left"
          onClick={() => openDetail(row.kode)}
        >
          {v}
        </button>
      ),
    },
    {
      key: 'modul', label: 'Modul', width: '80px',
      render: (v) => (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-[var(--color-blue-light)] text-[var(--color-blue-dark)]">
          {v}
        </span>
      ),
    },
    {
      key: 'keterangan', label: 'Keterangan',
      render: (v) => {
        const txt = v || '-';
        return txt.length > 50 ? txt.slice(0, 50) + '…' : txt;
      },
    },
    {
      key: 'lines', label: 'Akun (Debit / Kredit)', width: '260px',
      render: (_, row) => {
        const dLines = (row.lines || []).filter(l => Number(l.debit) > 0);
        const kLines = (row.lines || []).filter(l => Number(l.kredit) > 0);

        if (dLines.length === 0 && kLines.length === 0) {
          return <span className="text-[var(--color-muted)] text-xs">-</span>;
        }

        const primaryDebit = dLines[0];
        const primaryKredit = kLines[0];

        return (
          <div className="text-xs space-y-1 py-0.5 leading-tight">
            {primaryDebit && (
              <div className="flex items-center gap-1.5 text-[var(--color-text)] truncate" title={`Debit: ${primaryDebit.coa_kode} - ${primaryDebit.coa_nama}`}>
                <span className="font-semibold text-emerald-600 dark:text-emerald-400 shrink-0 font-mono text-[10px] bg-emerald-50 dark:bg-emerald-950/50 px-1 py-0.5 rounded border border-emerald-200 dark:border-emerald-800/40">D</span>
                <span className="font-mono text-[11px] text-[var(--color-muted)] shrink-0">{primaryDebit.coa_kode}</span>
                <span className="truncate">{primaryDebit.coa_nama}</span>
                {dLines.length > 1 && <span className="text-[10px] text-[var(--color-muted)] font-medium shrink-0">+{dLines.length - 1}</span>}
              </div>
            )}
            {primaryKredit && (
              <div className="flex items-center gap-1.5 text-[var(--color-text)] truncate" title={`Kredit: ${primaryKredit.coa_kode} - ${primaryKredit.coa_nama}`}>
                <span className="font-semibold text-blue-600 dark:text-blue-400 shrink-0 font-mono text-[10px] bg-blue-50 dark:bg-blue-950/50 px-1 py-0.5 rounded border border-blue-200 dark:border-blue-800/40">K</span>
                <span className="font-mono text-[11px] text-[var(--color-muted)] shrink-0">{primaryKredit.coa_kode}</span>
                <span className="truncate">{primaryKredit.coa_nama}</span>
                {kLines.length > 1 && <span className="text-[10px] text-[var(--color-muted)] font-medium shrink-0">+{kLines.length - 1}</span>}
              </div>
            )}
          </div>
        );
      },
    },
    {
      key: 'total_debit', label: 'Nominal', width: '130px', align: 'right',
      render: (v) => <span className="font-mono-num font-semibold text-right block">{formatRp(v)}</span>,
    },
    {
      key: '_actions', label: '', width: '130px',
      render: (_, row) => {
        const isVoid = row.is_void || (row.void_at && row.void_at !== '');
        if (isVoid) {
          return (
            <div className="flex items-center justify-end gap-1">
              <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
              <span className="text-[10px] font-semibold text-red-600 bg-red-50 dark:bg-red-950/40 px-1.5 py-0.5 rounded border border-red-200 dark:border-red-900/40 select-none">
                VOID
              </span>
            </div>
          );
        }
        const isManualJournal = row.modul === 'JU' || row.source_type === 'journal_api';
        return (
          <div className="flex items-center justify-end gap-1">
            <Button size="sm" variant="ghost" onClick={() => openDetail(row.kode)}>Lihat</Button>
            {isManualJournal ? (
              <Button
                size="sm" variant="ghost"
                onClick={() => handleVoid(row.kode)}
                loading={voidLoading === row.kode}
                className="text-[var(--color-red)] hover:text-[var(--color-red-dark)]"
              >
                Void
              </Button>
            ) : (
              <span
                className="text-[10px] font-medium text-[var(--color-muted)] bg-[var(--color-bg)] border border-[var(--color-border)] px-1.5 py-0.5 rounded cursor-not-allowed select-none inline-block whitespace-nowrap"
                title={`Transaksi dari modul ${row.modul}. Pembatalan wajib dilakukan di modul asalnya.`}
              >
                Modul {row.modul}
              </span>
            )}
          </div>
        );
      },
    },
  ];

  // ── Input style helper
  const inputClass = 'w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]';

  // ───────────────────────────── RENDER ──────────────────────────────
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
              <div className="text-sm font-semibold text-text">Draf Tersimpan Ditemukan (journal)</div>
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

      {/* ── Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">Jurnal Umum</h2>
        <Button onClick={openCreate}>+ Jurnal Baru</Button>
      </div>

      <div className="p-3 rounded-xl bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
        <span className="font-semibold">Batasan Jurnal Umum (JU):</span> Gunakan untuk transfer antar-kas/bank, koreksi/penyesuaian umum, dan DP Vendor. Dilarang menginput akun kontrol subledger (Kasbon, Kas Kecil, Hutang/Piutang, Gaji/Upah, DP Pelanggan, Persediaan) melalui JU — gunakan modul operasional resminya.
      </div>

      {/* ── Filter Bar */}
      <Card padding="sm">
        <div className="flex items-end gap-3 flex-wrap">
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Modul Transaksi</label>
            <select
              className={inputClass}
              style={{ width: 180 }}
              value={filterModul}
              onChange={(e) => setFilterModul(e.target.value)}
            >
              <option value="">Semua Modul</option>
              <option value="JU">JU (Jurnal Umum Manual)</option>
              <option value="KASBON">KASBON</option>
              <option value="KASKECIL">KAS KECIL</option>
              <option value="TAX">TAX (Setoran Pajak/BPJS)</option>
              <option value="BANK">BANK (Perbankan)</option>
              <option value="PURCHASE">PURCHASE (Pembelian)</option>
              <option value="PURCHASE_PAYMENT">PURCHASE PAYMENT (Pelunasan)</option>
              <option value="SALES">SALES (Penjualan)</option>
              <option value="SALES_RECEIPT">SALES RECEIPT (Penerimaan)</option>
              <option value="GAJI">GAJI (Gaji Kantor)</option>
              <option value="UPAH">UPAH (Upah Lapangan)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Dari Tanggal</label>
            <input type="date" className={inputClass} style={{ width: 160 }} value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs text-[var(--color-muted)] mb-1">Sampai Tanggal</label>
            <input type="date" className={inputClass} style={{ width: 160 }} value={toDate} onChange={(e) => setToDate(e.target.value)} />
          </div>
          <Button variant="secondary" onClick={loadJournals}>Cari</Button>
          {(fromDate || toDate || filterModul) && (
            <Button variant="ghost" size="sm" onClick={() => { setFromDate(''); setToDate(''); setFilterModul(''); }}>
              Reset
            </Button>
          )}
        </div>
      </Card>

      {/* ── Tabel */}
      <Card padding="sm">
        <DataTable columns={columns} data={journals} loading={loading} emptyText="Belum ada data jurnal umum." />
      </Card>

      {/* ── Detail Modal */}
      <Modal isOpen={detailOpen} onClose={closeDetail} title="Detail Jurnal" size="lg"
        footer={
          detailData ? (
            <div className="flex items-center justify-end gap-2 w-full">
              <Button variant="secondary" size="sm" onClick={handlePreview} loading={previewLoading}>
                Unduh Preview
              </Button>
              <Button size="sm" onClick={openPrint}>Cetak PDF</Button>
              {!detailData.is_void && (
                (detailData.modul === 'JU' || detailData.source_type === 'journal_api') ? (
                  <Button variant="danger" size="sm" onClick={() => handleVoid(detailData.kode)} loading={voidLoading === detailData?.kode}>
                    Void Jurnal
                  </Button>
                ) : (
                  <span
                    className="text-xs font-medium text-[var(--color-muted)] bg-[var(--color-bg)] border border-[var(--color-border)] px-2.5 py-1.5 rounded cursor-not-allowed select-none"
                    title={`Transaksi berasal dari modul ${detailData.modul}. Pembatalan wajib dilakukan di modul asalnya.`}
                  >
                    Batal di Modul {detailData.modul}
                  </span>
                )
              )}
            </div>
          ) : null
        }
      >
        {detailLoading ? (
          <div className="text-center text-[var(--color-muted)] py-8">Memuat detail…</div>
        ) : detailData ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-[var(--color-muted)]">Tanggal</span>
                <div className="font-medium">{formatDate(detailData.tanggal)}</div>
              </div>
              <div>
                <span className="text-[var(--color-muted)]">No Dokumen</span>
                <div className="font-medium font-mono-num">{detailData.kode}</div>
              </div>
              <div>
                <span className="text-[var(--color-muted)]">Modul</span>
                <div className="font-medium">{detailData.modul}</div>
              </div>
              <div>
                <span className="text-[var(--color-muted)]">Keterangan</span>
                <div className="font-medium">{detailData.keterangan || '-'}</div>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase">
                  <tr>
                    <th className="px-3 py-2 border-b border-[var(--color-border)]">COA</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)]">Nama Akun</th>
                    <th className="px-3 py-2 border-b border-[var(--color-border)]">Proyek</th>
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
                      <td className="px-3 py-2">
                        {l.cost_center ? (
                          <span className="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-medium bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800/40">
                            {l.cost_center}
                          </span>
                        ) : '-'}
                      </td>
                      <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.debit) > 0 ? formatRp(l.debit) : ''}</td>
                      <td className="px-3 py-2 text-right font-mono-num">{parseFloat(l.kredit) > 0 ? formatRp(l.kredit) : ''}</td>
                      <td className="px-3 py-2 text-[var(--color-muted)]">{l.keterangan || ''}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot className="font-semibold bg-[var(--color-bg)]">
                  <tr>
                    <td colSpan={3} className="px-3 py-2 text-right">Total</td>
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
        title="Cetak Bukti Memorial"
        size="sm"
        footer={
          <div className="flex items-center justify-end gap-2 w-full">
            <Button variant="secondary" onClick={() => setPrintOpen(false)} disabled={printLoading}>Batal</Button>
            <Button onClick={handlePrint} loading={printLoading} disabled={printLoading}>Cetak PDF</Button>
          </div>
        }
      >
        <div className="text-sm text-[var(--color-muted)]">
          Dokumen Bukti Memorial akan dicetak secara resmi. Identitas pencetak dicatat otomatis dari sesi login aktif.
        </div>
      </Modal>

      {/* ── Create Modal */}
      <Modal isOpen={createOpen} onClose={closeCreate} title="Jurnal Baru" size="xl" closeOnBackdrop={false}
        footer={
          <div className="flex items-center gap-4 w-full">
            <div className="flex-1 text-sm">
              <span className="text-[var(--color-muted)]">Debit: </span>
              <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatRp(totalDebit)}</span>
              <span className="mx-2 text-[var(--color-muted)]">|</span>
              <span className="text-[var(--color-muted)]">Kredit: </span>
              <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatRp(totalKredit)}</span>
              {selisih > 0.01 && (
                <span className="ml-2 text-[var(--color-red)] text-xs font-semibold">
                  (Selisih: {formatRp(selisih)})
                </span>
              )}
              {isBalanced && (
                <span className="ml-2 text-[var(--color-green-dark)] bg-[var(--color-green-light)] px-2 py-0.5 rounded text-xs font-semibold">✓ Balanced</span>
              )}
              {!allVendorFilled && (
                <span className="ml-2 text-[var(--color-red)] bg-[var(--color-red-light)] px-2 py-0.5 rounded text-xs font-semibold">
                  ⚠ Baris #{missingVendorIdx + 1}: Wajib pilih Vendor
                </span>
              )}
            </div>
            <Button variant="secondary" onClick={closeCreate}>Batal</Button>
            <Button onClick={handleSave} loading={saving} disabled={!canSave || saving}>Simpan</Button>
          </div>
        }
      >
        <fieldset disabled={saving} className="border-none p-0 m-0 w-full">
        <div className="mb-3 p-2.5 rounded-lg bg-amber-50/80 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs text-amber-900 dark:text-amber-200">
          <span className="font-semibold">SOP Jurnal Umum (JU):</span> Diizinkan untuk transfer antar-kas/bank, penyesuaian non-subledger, dan setor DP Vendor (wajib pilih Vendor). Akun kontrol subledger (Kasbon, Kas Kecil, Hutang/Piutang, Gaji/Upah, DP Pelanggan, Persediaan) diblokir agar subledger tetap sinkron dengan Buku Besar.
          {blockedLineRule && (
            <div className="mt-1.5 font-semibold text-rose-700 dark:text-rose-300">
              ⚠ Baris #{blockedLineIdx + 1}: {blockedLineRule.reason}
            </div>
          )}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* KIRI: HEADER DOKUMEN */}
          <div className="lg:col-span-4 space-y-4 bg-[var(--color-bg)] p-4 rounded-xl border border-[var(--color-border)] self-start sticky top-0">
            <h3 className="text-sm font-semibold border-b border-[var(--color-border)] pb-2 mb-3">Informasi Dokumen</h3>
            <div>
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Tanggal *</label>
              <input
                type="date" className={inputClass}
                value={form.tanggal}
                onChange={(e) => setForm((p) => ({ ...p, tanggal: e.target.value }))}
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">No Dokumen</label>
              <input
                type="text" className={`${inputClass} bg-[var(--color-border)] cursor-not-allowed`}
                value={nextNum || '(auto-generated)'}
                readOnly
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">Keterangan</label>
              <input
                type="text" className={inputClass}
                value={form.keterangan}
                onChange={(e) => setForm((p) => ({ ...p, keterangan: e.target.value }))}
                placeholder="Keterangan jurnal"
              />
            </div>
          </div>

          {/* KANAN: BARIS JURNAL */}
          <div className="lg:col-span-8">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-semibold">Baris Jurnal</span>
              <Button size="sm" variant="secondary" onClick={addLine}>+ Baris</Button>
            </div>
            <div className="overflow-x-auto bg-[var(--color-card)] rounded-xl border border-[var(--color-border)] shadow-sm">
              <table className="w-full text-sm">
                <thead className="bg-[var(--color-bg)] sticky top-0 z-10 text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
                  <tr>
                    <th className="px-2 py-2 text-left" style={{ minWidth: 200 }}>Akun (COA)</th>
                    <th className="px-2 py-2 text-left" style={{ width: 150 }}>Proyek</th>
                    <th className="px-2 py-2 text-right" style={{ width: 130 }}>Debit</th>
                    <th className="px-2 py-2 text-right" style={{ width: 130 }}>Kredit</th>
                    <th className="px-2 py-2 text-left" style={{ width: 150 }}>Keterangan</th>
                    <th className="px-2 py-2" style={{ width: 36 }}></th>
                  </tr>
                </thead>
                <tbody>
                  {form.lines.map((line, idx) => (
                    <tr key={idx} className="border-b border-[var(--color-border)] group transition-all duration-200">
                      <td className="px-2 py-1.5">
                        <CoaSelect value={line.coa_kode} onChange={(v) => setLine(idx, 'coa_kode', v)} excludeSet={blockedJuSet} />
                        {vendorCoaSet.has(line.coa_kode) && (
                          <div className="mt-1.5 space-y-1">
                            <div className="text-[11px] font-medium text-indigo-700 dark:text-indigo-300">
                              {line.coa_kode === akunUmVendorKode
                                ? 'Vendor (Wajib — saldo DP Vendor terbaca di Pelunasan AP / POTONG_DP)'
                                : 'Vendor (Wajib untuk akun subledger vendor)'}
                            </div>
                            <SearchableSelect
                              options={vendors}
                              value={line.vendor_kode || ''}
                              onChange={(v) => setLine(idx, 'vendor_kode', v)}
                              placeholder="-- Pilih Vendor --"
                            />
                            {(parseLineNum(line.debit) > 0 || parseLineNum(line.kredit) > 0) && !line.vendor_kode && (
                              <div className="text-[11px] font-medium text-[var(--color-red)]">
                                Wajib memilih Vendor untuk baris ini.
                              </div>
                            )}
                          </div>
                        )}
                      </td>
                      <td className="px-2 py-1.5">
                        <select
                          className={`${inputClass} px-2 py-1 text-[12px] border-transparent group-hover:border-[var(--color-border)] transition-colors`}
                          value={line.cost_center || ''}
                          onChange={(e) => setLine(idx, 'cost_center', e.target.value)}
                        >
                          <option value="">- Tanpa Proyek -</option>
                          {projects.map((p) => (
                            <option key={p.kode} value={p.kode}>
                              {p.kode} {p.nama ? `- ${p.nama}` : ''}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="px-2 py-1.5">
                        <CurrencyInput
                           min="0" step="any"
                          className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
                          value={line.debit}
                          onChange={(e) => setLine(idx, 'debit', e.target.value)}
                          placeholder="0"
                        />
                      </td>
                      <td className="px-2 py-1.5">
                        <CurrencyInput
                           min="0" step="any"
                          className={`${inputClass} px-2 py-1 text-[13px] text-right font-mono-num border-transparent group-hover:border-[var(--color-border)] transition-colors`}
                          value={line.kredit}
                          onChange={(e) => setLine(idx, 'kredit', e.target.value)}
                          placeholder="0"
                        />
                      </td>
                      <td className="px-2 py-1.5">
                        <input
                          type="text" 
                          className={`${inputClass} px-2 py-1 text-[13px] border-transparent group-hover:border-[var(--color-border)] transition-colors`}
                          value={line.keterangan}
                          onChange={(e) => setLine(idx, 'keterangan', e.target.value)}
                          placeholder=""
                          onKeyDown={(e) => {
                            if (e.key === 'Tab' && !e.shiftKey && idx === form.lines.length - 1) {
                              e.preventDefault();
                              addLine();
                            }
                          }}
                        />
                      </td>
                      <td className="px-2 py-1.5 text-center">
                        {form.lines.length > 2 && (
                          <button
                            className="text-[var(--color-muted)] hover:text-[var(--color-red)] transition-colors font-bold px-2 py-1 rounded hover:bg-[var(--color-red-light)]"
                            onClick={() => removeLine(idx)}
                            title="Hapus baris"
                          >
                            ×
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
        </fieldset>
      </Modal>
    </div>
  );
}
