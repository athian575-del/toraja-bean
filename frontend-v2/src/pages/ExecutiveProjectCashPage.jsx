import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { Button } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { GET } from '../api/client';
import { formatRupiah } from '../utils/format';

// ── Formatters & Helpers ──
const formatPercent = (val) => {
  if (val === null || val === undefined || isNaN(val)) return '0.0%';
  return `${(val * 100).toFixed(1)}%`;
};

// ── Lightweight Crisp SVG Icons ──
function IconRefresh({ className = 'w-4 h-4', spinning = false }) {
  return (
    <svg className={`${className} ${spinning ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
    </svg>
  );
}

function IconPrinter({ className = 'w-4 h-4' }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
    </svg>
  );
}

function IconDocument({ className = 'w-4 h-4' }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  );
}

const MONTH_NAMES = [
  'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
];

const DONUT_COLORS = [
  '#0ea5e9', // Sky
  '#10b981', // Emerald
  '#6366f1', // Indigo
  '#f59e0b', // Amber
  '#ec4899', // Pink
  '#8b5cf6', // Purple
  '#14b8a6', // Teal
  '#f97316', // Orange
  '#06b6d4', // Cyan
  '#e11d48', // Rose
];

export default function ExecutiveProjectCashPage() {
  const { toast } = useToast();

  // ── States ──
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState({ summary: {}, clients: [], projects: [] });

  // Filter States
  const now = new Date();
  const [mode, setMode] = useState('monthly'); // 'monthly' (bulanan) | 'all' (kumulatif)
  const [year, setYear] = useState(String(now.getFullYear()));
  const [month, setMonth] = useState(String(now.getMonth() + 1));
  const [targetProject, setTargetProject] = useState('ALL');
  const [showPriorDetail, setShowPriorDetail] = useState(false);
  const [showOverheadModal, setShowOverheadModal] = useState(false);

  // Overhead Modal Interactive Scope & Filter States
  const [overheadScope, setOverheadScope] = useState('current'); // 'current' (Bulan X) | 'cumulative' (Keseluruhan)
  const [overheadFilterStatus, setOverheadFilterStatus] = useState('active'); // 'active' (Hanya Aktif) | 'all' (Semua Proyek)
  const [hoveredSlice, setHoveredSlice] = useState(null);

  // Sinkronkan cakupan default saat filter toolbar halaman berubah
  useEffect(() => {
    if (mode === 'all') {
      setOverheadScope('cumulative');
    } else {
      setOverheadScope('current');
    }
  }, [mode]);

  // ── Data Fetcher ──
  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      params.append('mode', mode);
      if (mode === 'monthly') {
        params.append('year', year);
        params.append('month', month);
      }

      const res = await GET(`/reports/executive-project-cash?${params.toString()}`);
      setData(res || { summary: {}, clients: [], projects: [] });
    } catch (e) {
      toast(e.message || 'Gagal memuat lembar arus kas proyek', 'error');
    } finally {
      setLoading(false);
    }
  }, [mode, year, month, toast]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Year options (5 years back to now)
  const yearOptions = useMemo(() => {
    const curY = now.getFullYear();
    const arr = [];
    for (let y = curY; y >= curY - 4; y--) {
      arr.push(String(y));
    }
    return arr;
  }, []);

  // Dropdown options for selecting specific project or full portfolio
  const projectSelectOptions = useMemo(() => {
    const list = [{ value: 'ALL', label: '📊 Konsolidasi Seluruh Proyek (Portofolio Perusahaan Penuh)' }];
    (data.projects || []).forEach(p => {
      list.push({
        value: p.cost_center,
        label: `${p.cost_center} — ${p.nama} (${p.customer_nama})`,
      });
    });
    return list;
  }, [data.projects]);

  const summary = data.summary || {};

  // ── Compute Display Data for the Cash Flow Statement ──
  const statement = useMemo(() => {
    const isMonthlyView = (mode === 'monthly');

    if (targetProject !== 'ALL') {
      const p = (data.projects || []).find(x => x.cost_center === targetProject);
      if (p) {
        return {
          is_consolidated: false,
          is_monthly: isMonthlyView,
          client_nama: p.customer_nama,
          project_nama: p.nama,
          cost_center: p.cost_center,
          status: p.status,
          nilai_kontrak: p.nilai_kontrak,

          // Roll-forward Prior Cash Metrics (s/d Akhir Bulan Lalu)
          saldo_bawaan: p.saldo_bawaan || 0,
          prior_kas_masuk: p.prior_kas_masuk || 0,
          prior_bahan: p.prior_bahan || 0,
          prior_upah: p.prior_upah || 0,
          prior_subkon: p.prior_subkon || 0,
          prior_ops: p.prior_ops || 0,
          prior_total_direct: p.prior_total_direct || 0,
          prior_overhead: p.prior_overhead || 0,
          prior_total_biaya: p.prior_total_biaya || 0,

          // Current Period Inflow
          kas_masuk_baru: p.kas_masuk_baru || 0,
          dp_open: p.dp_open || 0,
          dp_applied: p.dp_applied || 0,
          dp_forfeited: p.dp_forfeited || 0,
          termin_in: p.termin_in || 0,
          total_kas_tersedia: p.total_kas_tersedia || 0,

          // Direct Costs
          bahan: p.bahan || 0,
          upah: p.upah || 0,
          subkon: p.subkon || 0,
          ops_lapangan: p.ops_lapangan || 0,
          total_direct: p.total_direct || 0,

          // Margins & Overhead
          margin_tier2: p.margin_tier2 || 0,
          ovh_gaji: p.ovh_gaji || 0,
          ovh_ops: p.ovh_ops || 0,
          total_overhead: p.total_overhead || 0,
          saldo_nett: p.saldo_nett || 0,

          // Runway & AP
          unpaid_ap: p.unpaid_ap || 0,
          sisa_kas_bebas: p.sisa_kas_bebas || 0,
          sisa_kas_murni: p.sisa_kas_murni !== undefined ? p.sisa_kas_murni : ((p.saldo_nett || 0) + (p.unpaid_ap || 0)),
          is_deficit: p.is_deficit,
          talangan_internal: p.talangan_internal || 0,
        };
      }
    }

    // Consolidated mode (All projects combined)
    const total_kontrak = (data.projects || []).reduce((acc, p) => acc + p.nilai_kontrak, 0);
    const dp_open_all = (data.projects || []).reduce((acc, p) => acc + p.dp_open, 0);
    const dp_app_all = (data.projects || []).reduce((acc, p) => acc + p.dp_applied, 0);
    const dp_forfeited_all = (data.projects || []).reduce((acc, p) => acc + (p.dp_forfeited || 0), 0);
    const termin_all = (data.projects || []).reduce((acc, p) => acc + p.termin_in, 0);
    const upah_all = (data.projects || []).reduce((acc, p) => acc + p.upah, 0);
    const bahan_all = (data.projects || []).reduce((acc, p) => acc + p.bahan, 0);
    const subkon_all = (data.projects || []).reduce((acc, p) => acc + p.subkon, 0);
    const ops_all = (data.projects || []).reduce((acc, p) => acc + p.ops_lapangan, 0);
    const ovh_gaji_all = (data.projects || []).reduce((acc, p) => acc + (p.ovh_gaji || 0), 0);
    const ovh_ops_all = (data.projects || []).reduce((acc, p) => acc + (p.ovh_ops || 0), 0);
    const sisa_kas_murni_all = (data.projects || []).reduce((acc, p) => acc + (p.sisa_kas_murni || 0), 0);

    return {
      is_consolidated: true,
      is_monthly: isMonthlyView,
      client_nama: 'Konsolidasi Seluruh Client',
      project_nama: `Semua Proyek Portofolio (${(data.projects || []).length} Proyek Aktif)`,
      cost_center: 'KONSOLIDASI',
      status: 'Portofolio Penuh',
      nilai_kontrak: total_kontrak,

      // Roll-forward Prior Cash Metrics (s/d Akhir Bulan Lalu)
      saldo_bawaan: summary.grand_saldo_bawaan || 0,
      prior_kas_masuk: summary.grand_prior_kas_masuk || 0,
      prior_bahan: summary.grand_prior_bahan || 0,
      prior_upah: summary.grand_prior_upah || 0,
      prior_subkon: summary.grand_prior_subkon || 0,
      prior_ops: summary.grand_prior_ops || 0,
      prior_total_direct: summary.grand_prior_total_direct || 0,
      prior_overhead: summary.grand_prior_overhead || 0,
      prior_total_biaya: summary.grand_prior_total_biaya || 0,

      // Current Period Inflow
      kas_masuk_baru: summary.grand_kas_masuk_baru || 0,
      dp_open: dp_open_all,
      dp_applied: dp_app_all,
      dp_forfeited: dp_forfeited_all,
      termin_in: termin_all,
      total_kas_tersedia: summary.grand_total_kas_tersedia || 0,

      // Direct Costs
      bahan: bahan_all,
      upah: upah_all,
      subkon: subkon_all,
      ops_lapangan: ops_all,
      total_direct: summary.grand_total_direct || 0,

      // Margins & Overhead
      margin_tier2: summary.grand_margin_tier2 || 0,
      ovh_gaji: summary.grand_overhead_gaji !== undefined ? summary.grand_overhead_gaji : ovh_gaji_all,
      ovh_ops: summary.grand_overhead_ops !== undefined ? summary.grand_overhead_ops : ovh_ops_all,
      total_overhead: summary.grand_overhead_allocated || 0,
      saldo_nett: summary.grand_saldo_nett || 0,

      // Runway & AP
      unpaid_ap: summary.grand_unpaid_ap || 0,
      sisa_kas_bebas: summary.grand_sisa_kas_bebas || 0,
      sisa_kas_murni: summary.grand_sisa_kas_murni !== undefined ? summary.grand_sisa_kas_murni : sisa_kas_murni_all,
      is_deficit: (summary.grand_sisa_kas_bebas || 0) < 0,
      talangan_internal: (summary.grand_sisa_kas_bebas || 0) < 0 ? Math.abs(summary.grand_sisa_kas_bebas || 0) : 0,
    };
  }, [targetProject, data.projects, summary, mode]);

  const monthName = MONTH_NAMES[parseInt(month, 10) - 1] || '';

  // ── Overhead Pro-rata Calculations for Interactive Statement & Modal ──
  const currentProrataPercent = useMemo(() => {
    if (statement.is_consolidated) {
      return '100.0%';
    }
    const grandDirect = summary.portfolio_total_direct || summary.grand_total_direct || 0;
    if (grandDirect > 0) {
      const ratio = (statement.total_direct || 0) / grandDirect;
      return formatPercent(ratio);
    }
    const activeCount = (data.projects || []).filter(p => p.status === 'Aktif').length || (data.projects || []).length || 1;
    return formatPercent(1 / activeCount);
  }, [statement.is_consolidated, statement.total_direct, summary.portfolio_total_direct, summary.grand_total_direct, data.projects]);

  // Perhitungan Interaktif Dinamis untuk Modal Kue Pro-rata (Mendukung Switch Bulan X vs Keseluruhan)
  const modalOverheadData = useMemo(() => {
    const isScopeCurrent = (overheadScope === 'current' && mode === 'monthly');
    const allProj = data.projects || [];

    // Filter status proyek jika opsi 'Hanya Proyek Aktif' dipilih
    let projList = allProj;
    if (overheadFilterStatus === 'active') {
      const activeOnly = allProj.filter(p => p.status === 'Aktif');
      if (activeOnly.length > 0) {
        projList = activeOnly;
      }
    }

    // Tentukan total pool beban kantor untuk cakupan yang dipilih
    let poolOvh = 0;
    if (isScopeCurrent) {
      poolOvh = summary.total_pool_overhead || 0;
    } else {
      if (mode === 'monthly') {
        poolOvh = (summary.grand_prior_overhead || 0) + (summary.total_pool_overhead || 0);
      } else {
        poolOvh = summary.total_pool_overhead || 0;
      }
    }

    // Ekstraksi basis belanja fisik per proyek sesuai cakupan
    const mapped = projList.map(p => {
      const basisDirect = isScopeCurrent
        ? (p.total_direct || 0)
        : ((p.prior_total_direct || 0) + (p.total_direct || 0));

      const recordedOvh = isScopeCurrent
        ? (p.total_overhead || 0)
        : ((p.prior_overhead || 0) + (p.total_overhead || 0));

      return {
        ...p,
        basis_direct: basisDirect,
        recorded_overhead: recordedOvh,
      };
    });

    const totalBasisDirect = mapped.reduce((acc, p) => acc + p.basis_direct, 0);

    const ranked = mapped.map(p => {
      let ratio = 0;
      if (totalBasisDirect > 0) {
        ratio = p.basis_direct / totalBasisDirect;
      } else {
        ratio = 1 / (mapped.length || 1);
      }
      const calculatedOvh = Math.round(poolOvh * ratio);
      return {
        ...p,
        ratio,
        percent: formatPercent(ratio),
        percentVal: ratio * 100,
        calculated_overhead: calculatedOvh,
        is_selected: !statement.is_consolidated && p.cost_center === statement.cost_center,
      };
    }).sort((a, b) => b.basis_direct - a.basis_direct);

    const C = 2 * Math.PI * 60; // ~376.991
    let accumulatedOffset = 0;
    const slices = ranked.map((p, idx) => {
      const dashLength = (p.ratio || 0) * C;
      const slice = {
        ...p,
        color: DONUT_COLORS[idx % DONUT_COLORS.length],
        dashLength,
        offset: accumulatedOffset,
      };
      accumulatedOffset += dashLength;
      return slice;
    });

    return {
      isScopeCurrent,
      poolOvh,
      totalBasisDirect,
      ranked,
      slices,
    };
  }, [
    data.projects,
    summary,
    overheadScope,
    overheadFilterStatus,
    mode,
    statement.is_consolidated,
    statement.cost_center
  ]);

  return (
    <div className="h-full flex flex-col min-h-0 bg-[var(--color-bg)]">
      {/* ── 1. ULTRA-COMPACT SLIM COMMAND TOOLBAR (Hanya ~44px, Bebas Hambatan Viewport) ── */}
      <div className="shrink-0 bg-[var(--color-card)] px-4 py-2 border-b border-[var(--color-border)] shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-2.5 print:hidden">
        {/* Title & Badge */}
        <div className="flex items-center gap-2 shrink-0">
          <span className="p-1 rounded-md bg-[var(--color-primary)] text-white">
            <IconDocument className="w-4 h-4" />
          </span>
          <div>
            <h1 className="text-sm font-bold text-[var(--color-text)] tracking-tight leading-tight">
              Lembar Arus Kas Proyek (Eksekutif)
            </h1>
            <span className="text-[10px] text-[var(--color-muted)] font-mono-num">
              REP-13 / OWNER COCKPIT
            </span>
          </div>
        </div>

        {/* Filter Controls (Inline & Space-Efficient) */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Project Target Selector */}
          <div className="w-64 sm:w-80">
            <select
              value={targetProject}
              onChange={(e) => setTargetProject(e.target.value)}
              className="w-full text-xs rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-text)] px-2.5 py-1.5 outline-none font-medium cursor-pointer focus:border-[var(--color-primary)] transition"
            >
              {projectSelectOptions.map(opt => (
                <option key={opt.value} value={opt.value} className="bg-[var(--color-card)]">
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* Time Mode Pill */}
          <div className="bg-[var(--color-bg)] p-0.5 rounded-lg border border-[var(--color-border)] flex items-center gap-0.5">
            <button
              type="button"
              onClick={() => setMode('monthly')}
              className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all ${
                mode === 'monthly'
                  ? 'bg-[var(--color-card)] text-[var(--color-primary)] font-bold shadow-xs'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Bulanan
            </button>
            <button
              type="button"
              onClick={() => setMode('all')}
              className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all ${
                mode === 'all'
                  ? 'bg-[var(--color-card)] text-[var(--color-primary)] font-bold shadow-xs'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Kumulatif
            </button>
          </div>

          {/* Monthly Pickers */}
          {mode === 'monthly' && (
            <div className="flex items-center gap-1 bg-[var(--color-bg)] p-0.5 rounded-lg border border-[var(--color-border)]">
              <select
                value={month}
                onChange={(e) => setMonth(e.target.value)}
                className="bg-transparent text-xs font-medium text-[var(--color-text)] px-1.5 py-1 outline-none cursor-pointer"
              >
                {MONTH_NAMES.map((m, idx) => (
                  <option key={idx + 1} value={String(idx + 1)} className="bg-[var(--color-card)]">
                    {m}
                  </option>
                ))}
              </select>
              <span className="text-[var(--color-border)]">/</span>
              <select
                value={year}
                onChange={(e) => setYear(e.target.value)}
                className="bg-transparent text-xs font-medium text-[var(--color-text)] px-1.5 py-1 outline-none cursor-pointer"
              >
                {yearOptions.map(y => (
                  <option key={y} value={y} className="bg-[var(--color-card)]">
                    {y}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Print Button */}
          <Button
            variant="outline"
            size="sm"
            onClick={() => window.print()}
            className="flex items-center gap-1 text-xs py-1 px-2.5"
            title="Cetak atau simpan lembar ke PDF"
          >
            <IconPrinter className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Cetak</span>
          </Button>

          {/* Refresh Button */}
          <button
            type="button"
            onClick={fetchData}
            disabled={loading}
            className="p-1.5 rounded-lg hover:bg-[var(--color-border)] text-[var(--color-muted)] hover:text-[var(--color-text)] transition"
            title="Muat Ulang Data"
          >
            <IconRefresh className="w-3.5 h-3.5" spinning={loading} />
          </button>
        </div>
      </div>

      {/* ── 2. FULL-HEIGHT STATEMENT SHEET (Langsung Tampil Penuh di Layar) ── */}
      <div className="flex-1 min-h-0 overflow-y-auto p-3 sm:p-5">
        <div className="max-w-4xl mx-auto space-y-6">
          <div className="bg-[var(--color-card)] rounded-2xl border border-[var(--color-border)] shadow-md p-6 sm:p-8 space-y-6">
            {/* Header Lembar Laporan */}
            <div className="border-b-2 border-[var(--color-border)] pb-5">
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-bold tracking-widest text-[var(--color-primary)] uppercase bg-[var(--color-primary)]/10 px-2 py-0.5 rounded">
                      EXECUTIVE CASH FLOW & MARGIN STATEMENT
                    </span>
                    {!statement.is_consolidated && (
                      <button
                        type="button"
                        onClick={() => setTargetProject('ALL')}
                        className="text-[11px] font-semibold text-[var(--color-primary)] hover:underline cursor-pointer"
                      >
                        ← Kembali ke Portofolio
                      </button>
                    )}
                  </div>
                  <h2 className="text-xl font-extrabold text-[var(--color-text)] tracking-tight mt-1">
                    LEMBAR ARUS KAS & MARGIN OPERASIONAL PROYEK
                  </h2>
                  <p className="text-xs text-[var(--color-muted)] mt-0.5">
                    Laporan Khusus Pemilik: Likuiditas Riil vs Pengeluaran Lapangan vs Beban Kantor Pro-rata
                  </p>
                </div>
                <div className="text-left sm:text-right shrink-0">
                  <span className="text-[10px] text-[var(--color-muted)] block uppercase font-semibold">Periode Buku</span>
                  <span className="text-xs font-bold font-mono-num text-[var(--color-text)]">
                    {summary.period_label || 'Seluruh Riwayat Proyek'}
                  </span>
                </div>
              </div>

              {/* Kotak Ringkasan Profil Proyek */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-[var(--color-bg)] p-3.5 rounded-xl border border-[var(--color-border)] mt-4 text-xs font-sans">
                <div>
                  <span className="text-[10px] text-[var(--color-muted)] block uppercase">Client / Entitas</span>
                  <span className="font-semibold text-[var(--color-text)] truncate block" title={statement.client_nama}>
                    {statement.client_nama}
                  </span>
                </div>
                <div>
                  <span className="text-[10px] text-[var(--color-muted)] block uppercase">Proyek / Cakupan</span>
                  <span className="font-semibold text-[var(--color-text)] truncate block" title={statement.project_nama}>
                    {statement.project_nama}
                  </span>
                </div>
                <div>
                  <span className="text-[10px] text-[var(--color-muted)] block uppercase">Nilai Kontrak</span>
                  <span className="font-bold text-[var(--color-primary)] font-mono-num block">
                    {formatRupiah(statement.nilai_kontrak)}
                  </span>
                </div>
                <div>
                  <span className="text-[10px] text-[var(--color-muted)] block uppercase">Status Operasional</span>
                  <span className="font-semibold text-emerald-600 block">
                    {statement.status}
                  </span>
                </div>
              </div>
            </div>

            {/* TABEL AIR TERJUN ARUS KAS DENGAN AKUMULASI SALDO BAWAAN (WATERFALL CASHFLOW STATEMENT) */}
            <div className="space-y-6 text-xs font-sans">
              {/* ── BAGIAN I: PENERIMAAN KAS & SALDO BAWAAN ── */}
              <div>
                <div className="flex items-center justify-between pb-1.5 border-b border-[var(--color-border)] text-xs font-bold uppercase tracking-wider text-[var(--color-text)]">
                  <span>I. ARUS PENERIMAAN KAS & PLAFON LIKUIDITAS (CASH INFLOW)</span>
                  <span className="text-emerald-600 font-mono-num">
                    {statement.is_monthly ? 'DANA TERSEDIA' : 'PENERIMAAN RIIL'}
                  </span>
                </div>
                <table className="w-full text-xs mt-1 font-sans">
                  <tbody className="divide-y divide-[var(--color-border)]/40">
                    {/* HISTORIS SEBELUM BULAN BERJALAN (JIKA MODE BULANAN) */}
                    {statement.is_monthly && (
                      <>
                        <tr className="bg-slate-50/70 dark:bg-slate-900/40">
                          <td className="py-2.5 pl-4 font-semibold text-[var(--color-text)]">
                            1. Total Penerimaan Kas Kumulatif Sebelumnya
                          </td>
                          <td className="py-2.5 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                            Akumulasi DP & termin cair sejak proyek hidup s/d akhir bulan lalu
                          </td>
                          <td className="py-2.5 pr-2 text-right font-mono-num font-bold text-emerald-600">
                            {formatRupiah(statement.prior_kas_masuk)}
                          </td>
                        </tr>

                        <tr className="bg-slate-50/70 dark:bg-slate-900/40">
                          <td className="py-2.5 pl-4 font-semibold text-[var(--color-text)]">
                            <div className="flex items-center gap-2">
                              <span>2. [-] Total Biaya & Pengeluaran Kumulatif Sebelumnya</span>
                              <button
                                type="button"
                                onClick={() => setShowPriorDetail(prev => !prev)}
                                className="text-[10px] text-[var(--color-primary)] hover:underline font-bold cursor-pointer"
                              >
                                {showPriorDetail ? '▲ Tutup Rincian' : '▼ Rincian Belanja Lalu'}
                              </button>
                            </div>
                          </td>
                          <td className="py-2.5 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                            Total belanja fisik + beban kantor yang telah timbul s/d akhir bulan lalu
                          </td>
                          <td className="py-2.5 pr-2 text-right font-mono-num font-bold text-rose-600">
                            ({formatRupiah(statement.prior_total_biaya)})
                          </td>
                        </tr>

                        {/* Sub-baris rincian pengeluaran periode sebelumnya jika toggle dibuka */}
                        {showPriorDetail && (
                          <>
                            <tr className="bg-slate-100/60 dark:bg-slate-800/40 text-[11px]">
                              <td className="py-1.5 pl-8 text-[var(--color-muted)] font-medium">
                                • Belanja Bahan Baku / Material Fisik Lalu
                              </td>
                              <td className="py-1.5 text-[10px] text-[var(--color-muted)] italic hidden sm:table-cell">
                                Material terpakai periode sebelumnya
                              </td>
                              <td className="py-1.5 pr-2 text-right font-mono-num text-rose-500">
                                ({formatRupiah(statement.prior_bahan)})
                              </td>
                            </tr>
                            <tr className="bg-slate-100/60 dark:bg-slate-800/40 text-[11px]">
                              <td className="py-1.5 pl-8 text-[var(--color-muted)] font-medium">
                                • Upah Mandor & Tukang Lapangan Lalu
                              </td>
                              <td className="py-1.5 text-[10px] text-[var(--color-muted)] italic hidden sm:table-cell">
                                Tenaga kerja pengerjaan periode sebelumnya
                              </td>
                              <td className="py-1.5 pr-2 text-right font-mono-num text-rose-500">
                                ({formatRupiah(statement.prior_upah)})
                              </td>
                            </tr>
                            {statement.prior_subkon > 0 && (
                              <tr className="bg-slate-100/60 dark:bg-slate-800/40 text-[11px]">
                                <td className="py-1.5 pl-8 text-[var(--color-muted)] font-medium">
                                  • Subkontraktor Spesialis Lalu
                                </td>
                                <td className="py-1.5 text-[10px] text-[var(--color-muted)] italic hidden sm:table-cell">
                                  Pekerjaan borongan pihak ketiga lalu
                                </td>
                                <td className="py-1.5 pr-2 text-right font-mono-num text-rose-500">
                                  ({formatRupiah(statement.prior_subkon)})
                                </td>
                              </tr>
                            )}
                            <tr className="bg-slate-100/60 dark:bg-slate-800/40 text-[11px]">
                              <td className="py-1.5 pl-8 text-[var(--color-muted)] font-medium">
                                • Operasional & Alat Lapangan Lalu
                              </td>
                              <td className="py-1.5 text-[10px] text-[var(--color-muted)] italic hidden sm:table-cell">
                                Sewa alat & logistik pengerjaan lalu
                              </td>
                              <td className="py-1.5 pr-2 text-right font-mono-num text-rose-500">
                                ({formatRupiah(statement.prior_ops)})
                              </td>
                            </tr>
                            <tr className="bg-slate-100/60 dark:bg-slate-800/40 text-[11px]">
                              <td className="py-1.5 pl-8 text-[var(--color-muted)] font-medium">
                                • Alokasi Biaya Umum Kantor Lalu (Overhead Pool)
                              </td>
                              <td className="py-1.5 text-[10px] text-[var(--color-muted)] italic hidden sm:table-cell">
                                Beban kantor pusat terserap periode lalu
                              </td>
                              <td className="py-1.5 pr-2 text-right font-mono-num text-amber-600">
                                ({formatRupiah(statement.prior_overhead)})
                              </td>
                            </tr>
                          </>
                        )}

                        <tr className="bg-sky-50/80 dark:bg-sky-950/30 border-y border-sky-300 dark:border-sky-800">
                          <td className="py-2.5 pl-4 font-bold text-sky-950 dark:text-sky-100">
                            [=] SALDO KAS AWAL BAWAAN MASUK BULAN INI
                          </td>
                          <td className="py-2.5 text-[11px] text-sky-800 dark:text-sky-300 italic hidden sm:table-cell">
                            Sisa uang kas riil bulan lalu yang siap digunakan untuk operasional bulan ini
                          </td>
                          <td className="py-2.5 pr-2 text-right font-mono-num text-sm font-extrabold text-sky-700 dark:text-sky-300">
                            {formatRupiah(statement.saldo_bawaan)}
                          </td>
                        </tr>
                      </>
                    )}

                    {/* PENERIMAAN KAS BULAN BERJALAN */}
                    <tr>
                      <td className="py-2.5 pl-4 text-[var(--color-text)] font-semibold">
                        {statement.is_monthly
                          ? `3. Penerimaan Kas Baru Bulan Ini (${monthName} ${year})`
                          : 'Uang Muka Terbuka (DP belum terpotong faktur progress)'}
                      </td>
                      <td className="py-2.5 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                        {statement.is_monthly
                          ? 'DP baru atau pelunasan termin progress yang cair di bulan berjalan'
                          : 'Saldo DP tersisa di bank (likuiditas mandiri)'}
                      </td>
                      <td className="py-2.5 pr-2 text-right font-mono-num font-bold text-[var(--color-text)]">
                        {statement.is_monthly
                          ? formatRupiah(statement.kas_masuk_baru)
                          : formatRupiah(statement.dp_open)}
                      </td>
                    </tr>

                    {/* KAS TERMIN NON-DP (JIKA KUMULATIF) */}
                    {!statement.is_monthly && (
                      <tr>
                        <td className="py-2.5 pl-4 text-[var(--color-text)] font-semibold">
                          Penerimaan Kas Termin / Faktur Progress Terbayar
                        </td>
                        <td className="py-2.5 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                          Realisasi uang masuk dari penagihan progress
                        </td>
                        <td className="py-2.5 pr-2 text-right font-mono-num font-bold text-[var(--color-text)]">
                          {formatRupiah(statement.dp_applied + statement.termin_in)}
                        </td>
                      </tr>
                    )}

                    {!statement.is_monthly && statement.dp_forfeited > 0 && (
                      <tr>
                        <td className="py-2.5 pl-4 text-[var(--color-text)] font-semibold">
                          Uang Muka Hangus / Tidak Dikembalikan (Forfeit)
                        </td>
                        <td className="py-2.5 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                          Saldo uang muka yang diselesaikan tanpa pengembalian kas
                        </td>
                        <td className="py-2.5 pr-2 text-right font-mono-num font-bold text-[var(--color-text)]">
                          {formatRupiah(statement.dp_forfeited)}
                        </td>
                      </tr>
                    )}

                    {/* TOTAL PLAFON KAS TERSEDIA */}
                    <tr className="bg-emerald-50 dark:bg-emerald-950/30 font-bold border-t-2 border-emerald-400 dark:border-emerald-800">
                      <td className="py-3 pl-4 text-emerald-950 dark:text-emerald-100 text-xs uppercase tracking-wide">
                        [+] TOTAL PLAFON KAS TERSEDIA {statement.is_monthly ? `BULAN INI (${monthName.toUpperCase()} ${year})` : 'KUMULATIF'}
                      </td>
                      <td className="py-3 text-[11px] text-emerald-800 dark:text-emerald-300 italic hidden sm:table-cell">
                        {statement.is_monthly ? 'Saldo kas awal bawaan + penerimaan baru bulan ini' : 'Bahan bakar likuiditas pengerjaan'}
                      </td>
                      <td className="py-3 pr-2 text-right font-mono-num text-base text-emerald-700 dark:text-emerald-300 font-black">
                        {formatRupiah(statement.total_kas_tersedia)}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

            {/* ── BAGIAN II: BIAYA LANGSUNG FISIK LAPANGAN ── */}
            <div>
              <div className="flex items-center justify-between pb-1.5 border-b border-[var(--color-border)] text-xs font-bold uppercase tracking-wider text-[var(--color-text)]">
                <span>
                  II. ARUS BIAYA LANGSUNG FISIK {statement.is_monthly && `BULAN INI (${monthName.toUpperCase()})`}
                </span>
                <span className="text-rose-600 font-mono-num">PENGELUARAN FISIK</span>
              </div>
              <table className="w-full text-xs mt-1 font-sans">
                <tbody className="divide-y divide-[var(--color-border)]/40">
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)]">
                      Belanja Bahan Baku / Material Fisik
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Material, semen, besi, pasir terpakai
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-rose-600">
                      ({formatRupiah(statement.bahan)})
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)]">
                      Upah Mandor & Tukang Lapangan
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Pilar Upah harian & borongan pekerja
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-rose-600">
                      ({formatRupiah(statement.upah)})
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)]">
                      Subkontraktor Spesialis
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Pekerjaan borongan pihak ketiga
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-rose-600">
                      ({formatRupiah(statement.subkon)})
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)]">
                      Operasional & Logistik Lapangan
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Sewa alat, BBM alat berat, konsumsi lapangan
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-rose-600">
                      ({formatRupiah(statement.ops_lapangan)})
                    </td>
                  </tr>
                  <tr className="bg-rose-50/60 dark:bg-rose-950/20 font-bold border-t border-rose-300 dark:border-rose-900">
                    <td className="py-2.5 pl-4 text-rose-900 dark:text-rose-200">
                      [-] TOTAL BIAYA LANGSUNG FISIK {statement.is_monthly && `BULAN INI`}
                    </td>
                    <td className="py-2.5 text-[11px] text-rose-700 dark:text-rose-400 italic hidden sm:table-cell">
                      Total beban pengerjaan fisik
                    </td>
                    <td className="py-2.5 pr-2 text-right font-mono-num text-sm text-rose-600 font-extrabold">
                      ({formatRupiah(statement.total_direct)})
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* ── HIGHLIGHT TIER 2: SALDO MARGIN KAS LAPANGAN ── */}
            <div className="p-4 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border-2 border-indigo-200 dark:border-indigo-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs">
              <div>
                <span className="text-[10px] font-bold text-indigo-700 dark:text-indigo-300 tracking-wider uppercase block">
                  HASIL EVALUASI TINGKAT I
                </span>
                <div className="text-sm font-extrabold text-indigo-950 dark:text-indigo-100 mt-0.5">
                  SALDO MARGIN KAS LAPANGAN (TIER 2 GROSS)
                </div>
                <div className="text-[11px] text-indigo-700/80 dark:text-indigo-300/80 mt-0.5">
                  {statement.is_monthly
                    ? '*Sisa kas setelah menutup belanja fisik bulan berjalan (Bawaan + Baru - Biaya)'
                    : '*Cerminan kemampuan proyek membiayai pengerjaan fisiknya sendiri secara mandiri'}
                </div>
              </div>
              <div className="text-right shrink-0 font-mono-num">
                <div className={`text-xl font-black ${statement.margin_tier2 >= 0 ? 'text-indigo-600' : 'text-rose-600'}`}>
                  {formatRupiah(statement.margin_tier2)}
                </div>
                <div className="text-[11px] font-bold text-indigo-700 dark:text-indigo-300 mt-0.5">
                  {statement.total_kas_tersedia > 0 ? formatPercent(statement.margin_tier2 / statement.total_kas_tersedia) : '0%'} dari kas tersedia
                </div>
              </div>
            </div>

            {/* ── BAGIAN III: ALOKASI BIAYA UMUM KANTOR ── */}
            <div>
              <div className="flex items-center justify-between pb-1.5 border-b border-[var(--color-border)] text-xs font-bold uppercase tracking-wider text-[var(--color-text)]">
                <span>
                  III. PENYERAPAN BIAYA UMUM KANTOR {statement.is_monthly && `BULAN INI (${monthName.toUpperCase()})`}
                </span>
                <div className="relative group">
                  <button
                    type="button"
                    onClick={() => setShowOverheadModal(true)}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-amber-100 hover:bg-amber-200 text-amber-900 dark:bg-amber-950/60 dark:hover:bg-amber-900/60 dark:text-amber-200 text-xs font-bold font-mono-num transition cursor-pointer shadow-xs active:scale-95"
                    title="Sentuh atau klik untuk melihat diagram kue pro-rata seluruh proyek"
                  >
                    <span>🥧 {currentProrataPercent} Pro-Rata</span>
                    <span className="text-[10px] font-sans font-medium text-amber-700 dark:text-amber-300 group-hover:underline">
                      (Lihat Kue ↗)
                    </span>
                  </button>
                  {/* Tooltip Popover Interaktif saat disentuh / hover */}
                  <div className="absolute right-0 top-full mt-1.5 hidden group-hover:block z-30 w-64 p-2.5 rounded-xl bg-slate-900/95 dark:bg-slate-900 text-white shadow-xl text-[11px] pointer-events-none animate-in fade-in zoom-in-95 duration-150 border border-slate-700/60">
                    <div className="font-bold text-amber-400 flex items-center justify-between">
                      <span>🥧 Porsi Pro-Rata Proyek Ini</span>
                      <span className="font-mono-num">{currentProrataPercent}</span>
                    </div>
                    <p className="text-[10px] text-slate-300 mt-1 leading-snug">
                      Menyerap alokasi beban kantor sebesar <strong className="text-white font-mono-num">{formatRupiah(statement.total_overhead)}</strong> dari total pool kantor.
                    </p>
                    <div className="mt-2 pt-1.5 border-t border-slate-800 text-[10px] text-amber-300 flex items-center justify-between font-semibold">
                      <span>💡 Sentuh / Klik untuk Diagram Kue Portofolio</span>
                      <span>↗</span>
                    </div>
                  </div>
                </div>
              </div>
              <table className="w-full text-xs mt-1 font-sans">
                <tbody className="divide-y divide-[var(--color-border)]/40">
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)]">
                      Porsi Beban Gaji Manajemen & Staf Kantor
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Staf administrasi, akuntansi, HRD, & direksi
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-amber-600">
                      ({formatRupiah(statement.ovh_gaji)})
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)]">
                      Porsi Operasional Kantor, Sewa, & Utilitas
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Listrik, air, sewa kantor, ATK, internet
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-amber-600">
                      ({formatRupiah(statement.ovh_ops)})
                    </td>
                  </tr>
                  <tr className="bg-amber-50/60 dark:bg-amber-950/20 font-bold border-t border-amber-300 dark:border-amber-900">
                    <td className="py-2.5 pl-4 text-amber-900 dark:text-amber-200">
                      [-] TOTAL BEBAN KANTOR YANG DIBEBANKAN {statement.is_monthly && `BULAN INI`}
                    </td>
                    <td className="py-2.5 text-[11px] text-amber-700 dark:text-amber-400 italic hidden sm:table-cell">
                      <button
                        type="button"
                        onClick={() => setShowOverheadModal(true)}
                        className="inline-flex items-center gap-1.5 text-left text-amber-800 dark:text-amber-300 hover:underline cursor-pointer group"
                        title="Buka diagram kue pro-rata portofolio"
                      >
                        <span>Alokasi proporsional terhadap belanja fisik ({currentProrataPercent})</span>
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-200/80 dark:bg-amber-900/60 text-amber-900 dark:text-amber-200 font-sans not-italic group-hover:scale-105 transition-transform">
                          Kue Pro-Rata 🥧
                        </span>
                      </button>
                    </td>
                    <td className="py-2.5 pr-2 text-right font-mono-num text-sm text-amber-600 font-extrabold">
                      ({formatRupiah(statement.total_overhead)})
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* ── HIGHLIGHT TIER 3: SALDO LABA KAS BERSIH ── */}
            <div className="p-4 rounded-xl bg-emerald-50/80 dark:bg-emerald-950/30 border-2 border-emerald-300 dark:border-emerald-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs">
              <div>
                <span className="text-[10px] font-bold text-emerald-800 dark:text-emerald-300 tracking-wider uppercase block">
                  HASIL EVALUASI TINGKAT II (AKHIR)
                </span>
                <div className="text-sm font-extrabold text-emerald-950 dark:text-emerald-100 mt-0.5">
                  SALDO LABA KAS BERSIH SEBELUM PAJAK (TIER 3 NETT)
                </div>
                <div className="text-[11px] text-emerald-700/80 dark:text-emerald-300/80 mt-0.5">
                  {statement.is_monthly
                    ? '*Posisi saldo kas riil terkini per akhir bulan berjalan'
                    : '*Sisa kas riil yang disumbangkan ke kas perusahaan / Owner'}
                </div>
              </div>
              <div className="text-right shrink-0 font-mono-num">
                <div className={`text-2xl font-black ${statement.saldo_nett >= 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-rose-600'}`}>
                  {formatRupiah(statement.saldo_nett)}
                </div>
                <div className="text-[11px] font-bold text-emerald-800 dark:text-emerald-300 mt-0.5">
                  {statement.total_kas_tersedia > 0 ? formatPercent(statement.saldo_nett / statement.total_kas_tersedia) : '0%'} Net Margin Kas
                </div>
              </div>
            </div>

            {/* ── BAGIAN IV: CADANGAN KEWAJIBAN & DAYA TAHAN KAS (RUNWAY) ── */}
            <div className="pt-2 border-t-2 border-dashed border-[var(--color-border)]">
              <div className="flex items-center justify-between pb-1.5 text-xs font-bold uppercase tracking-wider text-[var(--color-text)]">
                <span>IV. CADANGAN KEWAJIBAN & DAYA TAHAN KAS (FORWARD RUNWAY)</span>
                <span className="text-[var(--color-muted)] font-mono-num">KOMPAS MASA DEPAN</span>
              </div>
              <table className="w-full text-xs mt-1 font-sans">
                <tbody className="divide-y divide-[var(--color-border)]/40">
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)] font-medium">
                      [+] Saldo Kas Fisik Tersimpan (Sebelum Bayar Hutang Tempo)
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Saldo nett ditambah porsi biaya material tempo yang belum keluar kas
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-emerald-700 dark:text-emerald-300 font-bold">
                      {formatRupiah(statement.sisa_kas_murni)}
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pl-4 text-[var(--color-text)]">
                      [-] Tagihan Toko Material / Vendor Tempo (Unpaid AP)
                    </td>
                    <td className="py-2 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Faktur material jatuh tempo yang belum terbayar
                    </td>
                    <td className="py-2 pr-2 text-right font-mono-num text-rose-600 font-bold">
                      ({formatRupiah(statement.unpaid_ap)})
                    </td>
                  </tr>
                  <tr className="bg-[var(--color-bg)] font-bold border-t-2 border-[var(--color-text)]">
                    <td className="py-3 pl-4 text-sm text-[var(--color-text)]">
                      [★] SISA KAS BEBAS RIIL (FREE CASH RUNWAY)
                    </td>
                    <td className="py-3 text-[11px] text-[var(--color-muted)] italic hidden sm:table-cell">
                      Kas murni tanpa beban kewajiban tertunda
                    </td>
                    <td className={`py-3 pr-2 text-right font-mono-num text-base font-black ${
                      statement.sisa_kas_bebas >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}>
                      {formatRupiah(statement.sisa_kas_bebas)}
                    </td>
                  </tr>
                </tbody>
              </table>

              {/* Status Banner */}
              <div className="mt-4">
                {statement.is_deficit ? (
                  <div className="p-3.5 rounded-xl bg-rose-50 border-2 border-rose-300 text-rose-800 dark:bg-rose-950/40 dark:border-rose-900 dark:text-rose-200 text-xs shadow-xs">
                    <strong className="text-rose-700 dark:text-rose-300 uppercase">Peringatan Talangan Internal (Nombok):</strong>
                    <p className="mt-0.5">
                      Proyek ini berada dalam posisi defisit kas riil sebesar{' '}
                      <span className="font-mono-num font-bold text-rose-900 dark:text-white">
                        {formatRupiah(statement.talangan_internal)}
                      </span>.
                      Segera ajukan penagihan termin progress berikutnya ke klien sebelum mengambil komitmen belanja baru.
                    </p>
                  </div>
                ) : (
                  <div className="p-3.5 rounded-xl bg-emerald-50 border-2 border-emerald-300 text-emerald-800 dark:bg-emerald-950/40 dark:border-emerald-900 dark:text-emerald-200 text-xs shadow-xs">
                    <strong className="text-emerald-700 dark:text-emerald-300 uppercase">Kondisi Likuiditas Mandiri (Sehat):</strong>
                    <p className="mt-0.5">
                      Proyek ini memiliki surplus likuiditas kas mandiri sebesar{' '}
                      <span className="font-mono-num font-bold text-emerald-900 dark:text-white">
                        {formatRupiah(statement.sisa_kas_bebas)}
                      </span>{' '}
                      setelah menutup seluruh beban lapangan, porsi urunan operasional kantor, dan kewajiban hutang toko tempo.
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* TABEL RINCIAN PORTOFOLIO PER PROYEK (HANYA MUNCUL PADA MODE KONSOLIDASI) */}
        {statement.is_consolidated && (
            <div className="bg-[var(--color-card)] rounded-2xl border border-[var(--color-border)] shadow-md p-5 sm:p-6 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[var(--color-border)] pb-3">
                <div>
                  <h3 className="text-sm font-bold text-[var(--color-text)]">
                    Daftar Rincian Arus Kas Portofolio Per Proyek
                  </h3>
                  <p className="text-[11px] text-[var(--color-muted)]">
                    Klik tombol aksi untuk membuka lembar arus kas individual proyek tersebut.
                  </p>
                </div>
                <span className="text-xs font-mono-num font-semibold text-[var(--color-primary)] bg-[var(--color-primary)]/10 px-2.5 py-1 rounded-lg self-start sm:self-auto">
                  {(data.projects || []).length} Proyek Terdaftar
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-[var(--color-bg)] text-[var(--color-muted)] uppercase text-[10px] font-semibold border-b border-[var(--color-border)]">
                    <tr>
                      <th className="py-2.5 px-3">Proyek & Client</th>
                      <th className="py-2.5 px-2 text-right">Saldo Bawaan</th>
                      <th className="py-2.5 px-2 text-right">Kas Baru</th>
                      <th className="py-2.5 px-2 text-right">Kas Tersedia</th>
                      <th className="py-2.5 px-2 text-right">Biaya Fisik</th>
                      <th className="py-2.5 px-2 text-right">Beban Kantor</th>
                      <th className="py-2.5 px-2 text-right">Saldo Kas Bersih</th>
                      <th className="py-2.5 px-2 text-right">Sisa Bebas</th>
                      <th className="py-2.5 px-3 text-center">Aksi</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--color-border)]/50 font-sans">
                    {(data.projects || []).map(p => (
                      <tr key={p.cost_center} className="hover:bg-[var(--color-bg)]/80 transition">
                        <td className="py-2.5 px-3">
                          <div className="font-bold text-[var(--color-text)]">{p.nama}</div>
                          <div className="text-[10px] text-[var(--color-muted)]">{p.cost_center} • {p.customer_nama}</div>
                        </td>
                        <td className="py-2.5 px-2 text-right font-mono-num text-sky-700 dark:text-sky-300">
                          {formatRupiah(p.saldo_bawaan)}
                        </td>
                        <td className="py-2.5 px-2 text-right font-mono-num text-[var(--color-text)]">
                          {formatRupiah(p.kas_masuk_baru)}
                        </td>
                        <td className="py-2.5 px-2 text-right font-mono-num font-bold text-emerald-700 dark:text-emerald-300">
                          {formatRupiah(p.total_kas_tersedia)}
                        </td>
                        <td className="py-2.5 px-2 text-right font-mono-num text-rose-600">
                          ({formatRupiah(p.total_direct)})
                        </td>
                        <td className="py-2.5 px-2 text-right font-mono-num text-amber-600">
                          ({formatRupiah(p.total_overhead)})
                        </td>
                        <td className={`py-2.5 px-2 text-right font-mono-num font-bold ${p.saldo_nett >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                          {formatRupiah(p.saldo_nett)}
                        </td>
                        <td className={`py-2.5 px-2 text-right font-mono-num font-extrabold ${p.sisa_kas_bebas >= 0 ? 'text-emerald-700 dark:text-emerald-400' : 'text-rose-600'}`}>
                          {formatRupiah(p.sisa_kas_bebas)}
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          <button
                            type="button"
                            onClick={() => setTargetProject(p.cost_center)}
                            className="text-[11px] font-semibold text-[var(--color-primary)] hover:underline px-2 py-1 rounded bg-[var(--color-primary)]/10 hover:bg-[var(--color-primary)]/20 transition cursor-pointer"
                          >
                            Buka Lembar ↗
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ── 3. MODAL KUE ALOKASI PRO-RATA BEBAN KANTOR (OVERHEAD PIE MODAL) ── */}
      {showOverheadModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-5 bg-black/60 backdrop-blur-xs animate-in fade-in duration-150"
          onClick={() => setShowOverheadModal(false)}
        >
          <div
            className="w-full max-w-2xl max-h-[90vh] bg-[var(--color-card)] rounded-2xl border border-[var(--color-border)] shadow-2xl flex flex-col overflow-hidden animate-in zoom-in-95 duration-150"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="shrink-0 px-5 py-4 border-b border-[var(--color-border)] flex items-center justify-between gap-3 bg-[var(--color-bg)]/50">
              <div className="flex items-center gap-2.5">
                <span className="p-1.5 rounded-lg bg-amber-500/10 text-amber-600 dark:text-amber-400 text-lg">
                  🥧
                </span>
                <div>
                  <h3 className="text-sm font-extrabold text-[var(--color-text)] tracking-tight">
                    Kue Alokasi Pro-Rata Beban Kantor Portofolio
                  </h3>
                  <p className="text-[11px] text-[var(--color-muted)]">
                    Pembagian kolam biaya umum kantor ({modalOverheadData.isScopeCurrent ? `Hanya Bulan ${monthName} ${year}` : 'Kumulatif Seluruh Riwayat'})
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setShowOverheadModal(false)}
                className="w-8 h-8 rounded-lg flex items-center justify-center text-[var(--color-muted)] hover:text-[var(--color-text)] hover:bg-[var(--color-border)]/50 transition cursor-pointer"
                title="Tutup (Esc)"
              >
                ✕
              </button>
            </div>

            {/* Modal Scrollable Body */}
            <div className="flex-1 min-h-0 overflow-y-auto p-5 space-y-4 text-xs font-sans">
              {/* Toolbar Pengendali Cakupan Periode & Filter Status Proyek */}
              <div className="p-3 bg-[var(--color-bg)] rounded-xl border border-[var(--color-border)] flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-2xs">
                {/* 1. Cakupan Periode (Bulan X vs Keseluruhan) */}
                <div className="flex flex-col gap-1">
                  <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
                    Cakupan Alokasi:
                  </span>
                  <div className="bg-[var(--color-card)] p-0.5 rounded-lg border border-[var(--color-border)] flex items-center gap-0.5">
                    <button
                      type="button"
                      onClick={() => setOverheadScope('current')}
                      disabled={mode !== 'monthly'}
                      className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all cursor-pointer ${
                        overheadScope === 'current' && mode === 'monthly'
                          ? 'bg-[var(--color-primary)] text-white shadow-xs font-bold'
                          : 'text-[var(--color-muted)] hover:text-[var(--color-text)] disabled:opacity-40 disabled:cursor-not-allowed'
                      }`}
                      title={mode !== 'monthly' ? 'Tersedia pada mode laporan bulanan' : `Hanya belanja fisik bulan ${monthName} ${year}`}
                    >
                      📅 Hanya Bulan {monthName} {year}
                    </button>
                    <button
                      type="button"
                      onClick={() => setOverheadScope('cumulative')}
                      className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all cursor-pointer ${
                        overheadScope === 'cumulative' || mode === 'all'
                          ? 'bg-[var(--color-primary)] text-white shadow-xs font-bold'
                          : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                      }`}
                      title="Akumulasi seluruh belanja fisik sejak awal proyek"
                    >
                      🌐 Keseluruhan (Kumulatif)
                    </button>
                  </div>
                </div>

                {/* 2. Filter Status Proyek (Hanya Aktif vs Semua Proyek) */}
                <div className="flex flex-col gap-1 sm:items-end">
                  <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider">
                    Daftar Proyek:
                  </span>
                  <div className="bg-[var(--color-card)] p-0.5 rounded-lg border border-[var(--color-border)] flex items-center gap-0.5">
                    <button
                      type="button"
                      onClick={() => setOverheadFilterStatus('active')}
                      className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all cursor-pointer ${
                        overheadFilterStatus === 'active'
                          ? 'bg-emerald-600 text-white shadow-xs font-bold'
                          : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                      }`}
                    >
                      🟢 Hanya Proyek Aktif
                    </button>
                    <button
                      type="button"
                      onClick={() => setOverheadFilterStatus('all')}
                      className={`px-2.5 py-1 text-xs font-semibold rounded-md transition-all cursor-pointer ${
                        overheadFilterStatus === 'all'
                          ? 'bg-slate-700 text-white shadow-xs font-bold'
                          : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
                      }`}
                    >
                      🏢 Semua Status ({(data.projects || []).length})
                    </button>
                  </div>
                </div>
              </div>

              {/* Ringkasan Pool Header Cards */}
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                <div className="p-3 rounded-xl bg-amber-50/70 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900">
                  <span className="text-[10px] text-amber-800 dark:text-amber-300 uppercase font-semibold block">
                    Total Pool Biaya Kantor
                  </span>
                  <span className="text-sm font-black text-amber-900 dark:text-amber-100 font-mono-num block mt-0.5">
                    {formatRupiah(modalOverheadData.poolOvh)}
                  </span>
                  <span className="text-[10px] text-amber-700/80 dark:text-amber-400 block mt-0.5">
                    {modalOverheadData.isScopeCurrent ? `Porsi Beban Bulan ${monthName}` : 'Porsi Kumulatif Portofolio'}
                  </span>
                </div>

                <div className="p-3 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-900">
                  <span className="text-[10px] text-indigo-800 dark:text-indigo-300 uppercase font-semibold block">
                    Total Belanja Fisik (Basis)
                  </span>
                  <span className="text-sm font-black text-indigo-900 dark:text-indigo-100 font-mono-num block mt-0.5">
                    {formatRupiah(modalOverheadData.totalBasisDirect)}
                  </span>
                  <span className="text-[10px] text-indigo-700/80 dark:text-indigo-400 block mt-0.5">
                    Dasar proporsi alokasi ({modalOverheadData.ranked.length} proyek)
                  </span>
                </div>

                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 border border-[var(--color-border)] col-span-2 sm:col-span-1">
                  <span className="text-[10px] text-[var(--color-muted)] uppercase font-semibold block">
                    Proyek Lembar Terbuka
                  </span>
                  <span className="text-sm font-extrabold text-[var(--color-text)] font-mono-num block mt-0.5">
                    {statement.is_consolidated ? 'Konsolidasi' : `${statement.cost_center}`}
                  </span>
                  <span className="text-[10px] text-[var(--color-muted)] block mt-0.5 truncate" title={statement.project_nama}>
                    {statement.project_nama}
                  </span>
                </div>
              </div>

              {/* Visual Donut Chart + Legend */}
              <div className="p-4 rounded-2xl bg-[var(--color-bg)] border border-[var(--color-border)] flex flex-col md:flex-row items-center justify-around gap-6">
                {/* SVG Donut dengan Efek Interaktif Hover / Touch */}
                <div className="relative shrink-0 flex items-center justify-center">
                  <svg viewBox="0 0 200 200" className="w-52 h-52 sm:w-56 sm:h-56">
                    <g transform="rotate(-90 100 100)">
                      {modalOverheadData.slices.map((s) => {
                        const isHovered = hoveredSlice === s.cost_center;
                        return (
                          <circle
                            key={s.cost_center}
                            cx="100"
                            cy="100"
                            r="60"
                            fill="transparent"
                            stroke={s.color}
                            strokeWidth={isHovered ? "34" : "26"}
                            strokeDasharray={`${s.dashLength} ${376.991 - s.dashLength}`}
                            strokeDashoffset={-s.offset}
                            onMouseEnter={() => setHoveredSlice(s.cost_center)}
                            onMouseLeave={() => setHoveredSlice(null)}
                            onClick={() => {
                              setTargetProject(s.cost_center);
                              setShowOverheadModal(false);
                            }}
                            className="transition-all duration-200 cursor-pointer"
                            style={{
                              opacity: hoveredSlice && !isHovered ? 0.45 : 1,
                              filter: isHovered ? 'drop-shadow(0 0 4px rgba(0,0,0,0.3))' : 'none',
                            }}
                          >
                            <title>{`${s.cost_center} (${s.nama}): ${s.percent} - ${formatRupiah(s.calculated_overhead)}`}</title>
                          </circle>
                        );
                      })}
                    </g>

                    {/* Dynamic Inner Circle Center Text (Reaktif terhadap Hover) */}
                    {hoveredSlice ? (() => {
                      const p = modalOverheadData.ranked.find(x => x.cost_center === hoveredSlice);
                      if (!p) return null;
                      return (
                        <>
                          <text x="100" y="86" textAnchor="middle" className="text-[10px] fill-[var(--color-primary)] font-bold font-mono-num">
                            {p.cost_center}
                          </text>
                          <text x="100" y="104" textAnchor="middle" className="text-sm font-black fill-[var(--color-text)] font-mono-num">
                            {p.percent}
                          </text>
                          <text x="100" y="120" textAnchor="middle" className="text-[10px] font-semibold fill-amber-600 font-mono-num">
                            {formatRupiah(p.calculated_overhead)}
                          </text>
                        </>
                      );
                    })() : (
                      <>
                        <text x="100" y="90" textAnchor="middle" className="text-[10px] fill-[var(--color-muted)] font-medium">
                          Total Beban Kantor
                        </text>
                        <text x="100" y="108" textAnchor="middle" className="text-xs font-black fill-[var(--color-text)] font-mono-num">
                          {formatRupiah(modalOverheadData.poolOvh)}
                        </text>
                        <text x="100" y="122" textAnchor="middle" className="text-[9px] fill-[var(--color-muted)]">
                          {modalOverheadData.isScopeCurrent ? `Bulan ${monthName}` : 'Kumulatif Riwayat'}
                        </text>
                      </>
                    )}
                  </svg>
                </div>

                {/* Slices Legend / Urutan Penyerapan Beban */}
                <div className="flex-1 w-full max-h-56 overflow-y-auto space-y-1.5 pr-1">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[10px] font-bold text-[var(--color-muted)] uppercase tracking-wider block">
                      Urutan Porsi Proyek ({modalOverheadData.ranked.length})
                    </span>
                    <span className="text-[10px] text-[var(--color-muted)] italic">
                      Sentuh untuk sorot • Klik untuk buka
                    </span>
                  </div>
                  {modalOverheadData.ranked.map((p, idx) => {
                    const isHovered = hoveredSlice === p.cost_center;
                    return (
                      <div
                        key={p.cost_center}
                        onMouseEnter={() => setHoveredSlice(p.cost_center)}
                        onMouseLeave={() => setHoveredSlice(null)}
                        onClick={() => {
                          setTargetProject(p.cost_center);
                          setShowOverheadModal(false);
                        }}
                        className={`p-2 rounded-xl border flex items-center justify-between gap-2 transition cursor-pointer ${
                          isHovered
                            ? 'bg-amber-100/80 border-amber-400 dark:bg-amber-900/50 dark:border-amber-700 shadow-xs scale-[1.01]'
                            : p.is_selected
                            ? 'bg-amber-50/80 border-amber-300 dark:bg-amber-950/40 dark:border-amber-800'
                            : 'bg-[var(--color-card)] border-[var(--color-border)]/60 hover:bg-[var(--color-border)]/30'
                        }`}
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <span
                            className="w-3 h-3 rounded-full shrink-0"
                            style={{ backgroundColor: DONUT_COLORS[idx % DONUT_COLORS.length] }}
                          />
                          <div className="min-w-0">
                            <div className="flex items-center gap-1.5">
                              <span className="font-bold text-[var(--color-text)] truncate text-[11px]">
                                {p.nama}
                              </span>
                              {p.status === 'Aktif' ? (
                                <span className="text-[8px] font-bold px-1 py-0.2 rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                                  Aktif
                                </span>
                              ) : (
                                <span className="text-[8px] font-medium px-1 py-0.2 rounded bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                                  {p.status}
                                </span>
                              )}
                            </div>
                            <span className="text-[10px] text-[var(--color-muted)] block font-mono-num truncate">
                              {p.cost_center} • Fisik: {formatRupiah(p.basis_direct)}
                            </span>
                          </div>
                        </div>
                        <div className="text-right shrink-0 font-mono-num">
                          <span className="text-xs font-extrabold text-[var(--color-text)] block">
                            {p.percent}
                          </span>
                          <span className="text-[10px] text-amber-600 block font-semibold">
                            {formatRupiah(p.calculated_overhead)}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Tabel Matriks Alokasi Beban Kantor Per Proyek */}
              <div className="border border-[var(--color-border)] rounded-xl overflow-hidden">
                <div className="px-3.5 py-2 bg-[var(--color-bg)] border-b border-[var(--color-border)] flex items-center justify-between text-[10px] font-bold uppercase text-[var(--color-muted)]">
                  <span>Rincian Matriks Alokasi Beban Kantor Per Proyek</span>
                  <span className="font-mono-num font-normal">Basis Total: {formatRupiah(modalOverheadData.totalBasisDirect)}</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-[var(--color-bg)]/50 text-[10px] font-semibold uppercase text-[var(--color-muted)] border-b border-[var(--color-border)]">
                      <tr>
                        <th className="py-2 px-3">Proyek & Client</th>
                        <th className="py-2 px-2 text-center">Status</th>
                        <th className="py-2 px-2 text-right">Belanja Fisik (Basis)</th>
                        <th className="py-2 px-2 text-right">Porsi Pro-Rata</th>
                        <th className="py-2 px-2 text-right">Beban Kantor Diserap</th>
                        <th className="py-2 px-3 text-center">Aksi</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--color-border)]/40 font-sans">
                      {modalOverheadData.ranked.map((p, idx) => {
                        const isHovered = hoveredSlice === p.cost_center;
                        return (
                          <tr
                            key={p.cost_center}
                            onMouseEnter={() => setHoveredSlice(p.cost_center)}
                            onMouseLeave={() => setHoveredSlice(null)}
                            className={`transition ${
                              isHovered
                                ? 'bg-amber-100/60 dark:bg-amber-900/40'
                                : p.is_selected
                                ? 'bg-amber-50/50 dark:bg-amber-950/20 font-semibold'
                                : 'hover:bg-[var(--color-bg)]/80'
                            }`}
                          >
                            <td className="py-2 px-3">
                              <div className="flex items-center gap-1.5">
                                <span
                                  className="w-2.5 h-2.5 rounded-full shrink-0"
                                  style={{ backgroundColor: DONUT_COLORS[idx % DONUT_COLORS.length] }}
                                />
                                <span className="font-bold text-[var(--color-text)]">{p.nama}</span>
                                {p.is_selected && (
                                  <span className="text-[9px] font-bold px-1.5 py-0.2 rounded bg-amber-200 text-amber-900 dark:bg-amber-800 dark:text-amber-200">
                                    Proyek Ini
                                  </span>
                                )}
                              </div>
                              <div className="text-[10px] text-[var(--color-muted)] pl-4">
                                {p.cost_center} • {p.customer_nama}
                              </div>
                            </td>
                            <td className="py-2 px-2 text-center">
                              <span className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${
                                p.status === 'Aktif'
                                  ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                                  : 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                              }`}>
                                {p.status}
                              </span>
                            </td>
                            <td className="py-2 px-2 text-right font-mono-num text-[var(--color-text)]">
                              {formatRupiah(p.basis_direct)}
                            </td>
                            <td className="py-2 px-2 text-right font-mono-num font-bold text-indigo-600 dark:text-indigo-400">
                              {p.percent}
                            </td>
                            <td className="py-2 px-2 text-right font-mono-num font-bold text-amber-600">
                              ({formatRupiah(p.calculated_overhead)})
                            </td>
                            <td className="py-2 px-3 text-center">
                              <button
                                type="button"
                                onClick={() => {
                                  setTargetProject(p.cost_center);
                                  setShowOverheadModal(false);
                                }}
                                className="text-[10px] font-semibold text-[var(--color-primary)] hover:underline px-2 py-0.5 rounded bg-[var(--color-primary)]/10 hover:bg-[var(--color-primary)]/20 transition cursor-pointer"
                              >
                                Buka Lembar ↗
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="shrink-0 px-5 py-3 border-t border-[var(--color-border)] bg-[var(--color-bg)]/50 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <span className="text-[11px] text-[var(--color-muted)] italic">
                *Rumus: Beban Kantor Proyek = (Belanja Fisik Proyek ÷ Total Belanja Fisik Seluruh Proyek) × Total Pool Beban Kantor
              </span>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowOverheadModal(false)}
                className="text-xs"
              >
                Tutup
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
