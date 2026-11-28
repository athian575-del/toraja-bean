import { formatRupiah } from '../utils/format';
import { useState, useEffect, useMemo, useCallback } from 'react';
import { Button, SearchableSelect } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { GET } from '../api/client';

// ── Currency & Percentage Formatters (Layman-First) ──
/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRupiah = (value) => new Intl.NumberFormat('id-ID', {
 *   style: 'currency',
 *   currency: 'IDR',
 *   minimumFractionDigits: 0,
 *   maximumFractionDigits: 0
 * }).format(value || 0);
 * ============================================================================== */

const formatPercent = (value) => {
  return ((value || 0) * 100).toFixed(1) + '%';
};

// ── Lightweight Crisp SVG Icons ──
function IconRefresh({ className = "w-4 h-4", spinning = false }) {
  return (
    <svg className={`${className} ${spinning ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
    </svg>
  );
}

function IconSearch({ className = "w-4 h-4" }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
    </svg>
  );
}

function IconGrid({ className = "w-4 h-4" }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
    </svg>
  );
}

function IconTable({ className = "w-4 h-4" }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M3 14h18m-9-4v8m-7 0h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
    </svg>
  );
}

function IconWarning({ className = "w-4 h-4" }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
    </svg>
  );
}

function IconCheck({ className = "w-4 h-4" }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
    </svg>
  );
}

const DEFAULT_WARNING_THRESHOLD = 0.8; // Standar Ambang Batas Waspada Penyerapan (80%)

function resolveProjectHealth(p, metricMode) {
  const isMurni = metricMode === 'murni';
  const absorptionVal = isMurni ? (p.kas_keluar_riil || 0) : (p.total_incurred || 0);
  const absorptionPct = isMurni ? (p.penyerapan_murni || 0) : (p.penyerapan_incurred || 0);
  const freeCash = isMurni ? (p.sisa_kas_murni || 0) : (p.sisa_kas_bebas || 0);
  const isDanger = freeCash < 0;
  const isPostApDeficitRisk = isMurni && !isDanger && (p.sisa_kas_bebas || 0) < 0;
  const isWarning = !isDanger && (isPostApDeficitRisk || absorptionPct >= DEFAULT_WARNING_THRESHOLD);
  const cashShortfall = (p.sisa_kas_murni || 0) < 0 ? Math.abs(p.sisa_kas_murni || 0) : 0;
  const totalShortfall = (p.talangan_internal || 0) > 0
    ? p.talangan_internal
    : ((p.sisa_kas_bebas || 0) < 0 ? Math.abs(p.sisa_kas_bebas || 0) : 0);

  return {
    isMurni,
    absorptionVal,
    absorptionPct,
    freeCash,
    isDanger,
    isPostApDeficitRisk,
    isWarning,
    cashShortfall,
    totalShortfall,
  };
}

export default function ProjectCashAbsorptionPage() {
  const { toast } = useToast();

  const [loading, setLoading] = useState(true);
  const [data, setData] = useState([]);
  const [selectedProject, setSelectedProject] = useState('');
  const [search, setSearch] = useState('');
  const [metricMode, setMetricMode] = useState('murni'); // 'murni' | 'incurred'
  const [statusFilter, setStatusFilter] = useState('ALL'); // 'ALL' | 'DEFICIT' | 'WARNING' | 'HEALTHY'
  const [viewMode, setViewMode] = useState('cards'); // 'cards' | 'table'

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await GET('/reports/project-cash-absorption');
      setData(res.projects || []);
    } catch (e) {
      toast(e.message || 'Gagal memuat data penyerapan kas proyek', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    const timer = window.setTimeout(fetchData, 0);
    return () => window.clearTimeout(timer);
  }, [fetchData]);

  // ── Project Dropdown Options for SearchableSelect ──
  const projectOptions = useMemo(() => {
    return data.map(p => ({
      value: p.cost_center,
      label: `${p.cost_center} — ${p.nama}`,
    }));
  }, [data]);

  // ── Executive Portfolio Summary ──
  const summary = useMemo(() => {
    const totalProjects = data.length;
    const totalKasMasuk = data.reduce((acc, p) => acc + (p.kas_masuk || 0), 0);
    const totalKasKeluarRiil = data.reduce((acc, p) => acc + (p.kas_keluar_riil || 0), 0);
    const totalIncurred = data.reduce((acc, p) => acc + (p.total_incurred || 0), 0);
    const totalUnpaidAp = data.reduce((acc, p) => acc + (p.unpaid_ap || 0), 0);
    const totalSisaMurni = data.reduce((acc, p) => acc + (p.sisa_kas_murni || 0), 0);
    const totalSisaBebas = data.reduce((acc, p) => acc + (p.sisa_kas_bebas || 0), 0);

    const deficitProjects = data.filter(p => resolveProjectHealth(p, metricMode).isDanger).length;
    const warningProjects = data.filter(p => resolveProjectHealth(p, metricMode).isWarning).length;
    const healthyProjects = totalProjects - deficitProjects - warningProjects;

    return {
      totalProjects,
      totalKasMasuk,
      totalKasKeluarRiil,
      totalIncurred,
      totalUnpaidAp,
      totalSisaMurni,
      totalSisaBebas,
      deficitProjects,
      warningProjects,
      healthyProjects,
    };
  }, [data, metricMode]);

  // ── Contextual Filtered Data ──
  const filteredData = useMemo(() => {
    return data.filter(p => {
      // 1. Dropdown Selection (Cost Center)
      if (selectedProject && p.cost_center !== selectedProject) {
        return false;
      }

      // 2. Keyword Search Query
      if (search) {
        const s = search.toLowerCase().trim();
        const matchName = (p.nama || '').toLowerCase().includes(s);
        const matchCode = (p.cost_center || '').toLowerCase().includes(s);
        if (!matchName && !matchCode) return false;
      }

      // 3. Status Pill Filter
      const { isDanger, isWarning } = resolveProjectHealth(p, metricMode);

      if (statusFilter === 'DEFICIT' && !isDanger) return false;
      if (statusFilter === 'WARNING' && !isWarning) return false;
      if (statusFilter === 'HEALTHY' && (isDanger || isWarning)) return false;

      return true;
    });
  }, [data, selectedProject, search, statusFilter, metricMode]);

  // ── Table Totals for Filtered View ──
  const filteredTotals = useMemo(() => {
    return {
      kas_masuk: filteredData.reduce((acc, p) => acc + (p.kas_masuk || 0), 0),
      kas_keluar_riil: filteredData.reduce((acc, p) => acc + (p.kas_keluar_riil || 0), 0),
      unpaid_ap: filteredData.reduce((acc, p) => acc + (p.unpaid_ap || 0), 0),
      total_incurred: filteredData.reduce((acc, p) => acc + (p.total_incurred || 0), 0),
      sisa_kas_bebas: filteredData.reduce((acc, p) => acc + (p.sisa_kas_bebas || 0), 0),
      sisa_kas_murni: filteredData.reduce((acc, p) => acc + (p.sisa_kas_murni || 0), 0),
    };
  }, [filteredData]);

  // Currently selected project item if any
  const currentProjectObj = useMemo(() => {
    return data.find(p => p.cost_center === selectedProject);
  }, [data, selectedProject]);

  return (
    <div className="space-y-3.5 h-full flex flex-col min-h-0">
      {/* ── 1. UNIFIED COMMAND RIBBON (Pilar 2 & Aturan 600px Viewport) ── */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 shrink-0 bg-[var(--color-card)] p-4 rounded-xl border border-[var(--color-border)] shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold tracking-tight text-[var(--color-text)]">
              Pemantauan Kas & Penyerapan Proyek
            </h2>
            <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-muted)] font-mono-num">
              REP-PRJ
            </span>
          </div>
          <p className="text-xs text-[var(--color-muted)] mt-0.5">
            Monitoring Saldo Uang Muka vs Penyerapan 4 Pilar Biaya Langsung Lapangan (Sebelum Alokasi Overhead Kantor) & Tagihan Tempo Vendor
          </p>
        </div>

        {/* Action Controls: Measurement Mode & View Mode */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Measurement Mode Pill */}
          <div className="bg-[var(--color-bg)] p-1 rounded-lg border border-[var(--color-border)] flex items-center gap-1 shadow-inner">
            <button
              type="button"
              onClick={() => setMetricMode('murni')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${
                metricMode === 'murni'
                  ? 'bg-[var(--color-card)] text-[var(--color-primary)] font-bold shadow-sm border border-[var(--color-border)]'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
              title="Hanya memperhitungkan kas riil yang sudah keluar"
            >
              Kas Riil Keluar
            </button>
            <button
              type="button"
              onClick={() => setMetricMode('incurred')}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${
                metricMode === 'incurred'
                  ? 'bg-[var(--color-card)] text-[#B08A4A] font-bold shadow-sm border border-[var(--color-border)]'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
              title="Memperhitungkan kas keluar ditambah komitmen hutang tempo vendor"
            >
              Kas + Tagihan Tempo
            </button>
          </div>

          {/* View Mode Toggle: Cards vs Table */}
          <div className="bg-[var(--color-bg)] p-1 rounded-lg border border-[var(--color-border)] flex items-center gap-1">
            <button
              type="button"
              onClick={() => setViewMode('cards')}
              className={`p-1.5 rounded-md transition-all flex items-center gap-1 text-xs font-medium ${
                viewMode === 'cards'
                  ? 'bg-[var(--color-card)] text-[var(--color-text)] font-bold shadow-sm border border-[var(--color-border)]'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
              title="Tampilan Kartu Ringkas"
            >
              <IconGrid className="w-4 h-4" />
              <span className="hidden sm:inline">Kartu</span>
            </button>
            <button
              type="button"
              onClick={() => setViewMode('table')}
              className={`p-1.5 rounded-md transition-all flex items-center gap-1 text-xs font-medium ${
                viewMode === 'table'
                  ? 'bg-[var(--color-card)] text-[var(--color-text)] font-bold shadow-sm border border-[var(--color-border)]'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
              title="Tampilan Matriks Tabel ERP"
            >
              <IconTable className="w-4 h-4" />
              <span className="hidden sm:inline">Tabel</span>
            </button>
          </div>

          {/* Refresh Button */}
          <Button
            variant="secondary"
            size="sm"
            onClick={fetchData}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5"
            title="Muat ulang data terbaru"
          >
            <IconRefresh className="w-4 h-4" spinning={loading} />
            <span className="hidden sm:inline">Refresh</span>
          </Button>
        </div>
      </div>

      {/* ── 2. EXECUTIVE PORTFOLIO KPI RIBBON (Pilar 1: Cognitive Calm) ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 shrink-0">
        {/* KPI 1: Plafon Kas Masuk */}
        <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-3.5 shadow-sm hover:shadow transition-shadow">
          <div className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wider">
            Total Plafon Kas Masuk
          </div>
          <div className="text-xl font-bold font-mono-num text-emerald-700 dark:text-emerald-400 mt-1">
            {formatRupiah(summary.totalKasMasuk)}
          </div>
          <div className="text-[10px] text-[var(--color-muted)] mt-0.5 truncate">
            Akumulasi Uang Muka & Termin Masuk
          </div>
        </div>

        {/* KPI 2: Total Penyerapan */}
        <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-3.5 shadow-sm hover:shadow transition-shadow">
          <div className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wider">
            Penyerapan ({metricMode === 'murni' ? 'Riil' : 'Incurred'})
          </div>
          <div className="text-xl font-bold font-mono-num text-[var(--color-primary)] mt-1">
            {formatRupiah(metricMode === 'murni' ? summary.totalKasKeluarRiil : summary.totalIncurred)}
          </div>
          <div className="text-[10px] text-[var(--color-muted)] mt-0.5 truncate">
            {metricMode === 'murni' ? 'Kas yang sudah keluar fisik' : 'Kas keluar + tagihan vendor tempo'}
          </div>
        </div>

        {/* KPI 3: Sisa Kas Bebas */}
        <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-3.5 shadow-sm hover:shadow transition-shadow">
          <div className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wider">
            Sisa Kas Bebas Bersih
          </div>
          <div className={`text-xl font-bold font-mono-num mt-1 ${
            (metricMode === 'murni' ? summary.totalSisaMurni : summary.totalSisaBebas) < 0
              ? 'text-red-700 dark:text-red-400'
              : 'text-blue-700 dark:text-blue-400'
          }`}>
            {formatRupiah(metricMode === 'murni' ? summary.totalSisaMurni : summary.totalSisaBebas)}
          </div>
          <div className="text-[10px] text-[var(--color-muted)] mt-0.5 truncate">
            {(metricMode === 'murni' ? summary.totalSisaMurni : summary.totalSisaBebas) < 0
              ? 'Terjadi defisit likuiditas portofolio'
              : 'Sisa dana yang aman dibelanjakan'}
          </div>
        </div>

        {/* KPI 4: Status Defisit & Tagihan Tempo */}
        <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-3.5 shadow-sm hover:shadow transition-shadow">
          <div className="text-[11px] font-semibold text-[var(--color-muted)] uppercase tracking-wider flex justify-between items-center">
            <span>Kesehatan Portofolio</span>
            {summary.deficitProjects > 0 && (
              <span className="text-[10px] font-bold text-red-700 dark:text-red-400">
                {summary.deficitProjects} Defisit
              </span>
            )}
          </div>
          <div className="text-xl font-bold font-mono-num text-amber-700 dark:text-amber-400 mt-1">
            {formatRupiah(summary.totalUnpaidAp)}
          </div>
          <div className="text-[10px] text-[var(--color-muted)] mt-0.5 truncate">
            Total Tagihan Vendor Belum Bayar
          </div>
        </div>
      </div>

      {/* ── 3. CONTEXTUAL FILTER & SEARCH BAR (Pilar 4: Smart Dropdown + Search) ── */}
      <div className="bg-[var(--color-card)] p-3 rounded-xl border border-[var(--color-border)] shadow-sm shrink-0 flex flex-col xl:flex-row xl:items-center justify-between gap-3">
        {/* Left: Searchable Dropdown for Project + Keyword Search Box */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 flex-1 max-w-3xl">
          {/* Dropdown Project Selector (User Tidak Perlu Menebak) */}
          <div className="w-full sm:w-80 shrink-0">
            <SearchableSelect
              options={projectOptions}
              value={selectedProject}
              onChange={(val) => setSelectedProject(val || '')}
              placeholder="-- Pilih Proyek (Semua) --"
              clearable={true}
            />
          </div>

          {/* Quick Text Search with Clear Button (✕) */}
          <div className="relative flex-1">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[var(--color-muted)]">
              <IconSearch className="w-4 h-4" />
            </div>
            <input
              type="text"
              placeholder="Cari kata kunci..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-8 py-1.5 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm text-[var(--color-text)] placeholder-[var(--color-muted)] focus:outline-none focus:ring-2 focus:ring-[var(--color-primary)] transition-all"
            />
            {search && (
              <button
                type="button"
                onClick={() => setSearch('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)] p-1 rounded font-bold"
                title="Bersihkan pencarian"
              >
                ✕
              </button>
            )}
          </div>
        </div>

        {/* Right: Status Filter Tabs with Live Counter Badges */}
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <button
            type="button"
            onClick={() => setStatusFilter('ALL')}
            className={`px-3 py-1.5 rounded-lg font-medium transition-all flex items-center gap-1.5 ${
              statusFilter === 'ALL'
                ? 'bg-[var(--color-primary)] text-white shadow-sm font-semibold'
                : 'bg-[var(--color-bg)] text-[var(--color-muted)] hover:text-[var(--color-text)] border border-[var(--color-border)]'
            }`}
          >
            <span>Semua Proyek</span>
            <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${
              statusFilter === 'ALL' ? 'bg-white/20 text-white' : 'bg-[var(--color-border)] text-[var(--color-text)]'
            }`}>
              {summary.totalProjects}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setStatusFilter('DEFICIT')}
            className={`px-3 py-1.5 rounded-lg font-medium transition-all flex items-center gap-1.5 ${
              statusFilter === 'DEFICIT'
                ? 'bg-red-700 text-white shadow-sm font-semibold'
                : 'bg-[var(--color-bg)] text-[var(--color-muted)] hover:text-[var(--color-text)] border border-[var(--color-border)]'
            }`}
          >
            <span>Defisit Kas</span>
            <span className={`px-1.5 py-0.2 rounded-full text-[10px] font-bold ${
              statusFilter === 'DEFICIT' ? 'bg-white/20 text-white' : 'bg-red-100 text-red-700 dark:bg-red-950/50 dark:text-red-400'
            }`}>
              {summary.deficitProjects}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setStatusFilter('WARNING')}
            className={`px-3 py-1.5 rounded-lg font-medium transition-all flex items-center gap-1.5 ${
              statusFilter === 'WARNING'
                ? 'bg-amber-600 text-white shadow-sm font-semibold'
                : 'bg-[var(--color-bg)] text-[var(--color-muted)] hover:text-[var(--color-text)] border border-[var(--color-border)]'
            }`}
          >
            <span>Waspada &gt;80%</span>
            <span className={`px-1.5 py-0.2 rounded-full text-[10px] font-bold ${
              statusFilter === 'WARNING' ? 'bg-white/20 text-white' : 'bg-amber-100 text-amber-700 dark:bg-amber-950/50 dark:text-amber-400'
            }`}>
              {summary.warningProjects}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setStatusFilter('HEALTHY')}
            className={`px-3 py-1.5 rounded-lg font-medium transition-all flex items-center gap-1.5 ${
              statusFilter === 'HEALTHY'
                ? 'bg-emerald-700 text-white shadow-sm font-semibold'
                : 'bg-[var(--color-bg)] text-[var(--color-muted)] hover:text-[var(--color-text)] border border-[var(--color-border)]'
            }`}
          >
            <span>Sehat</span>
            <span className={`px-1.5 py-0.2 rounded-full text-[10px] font-bold ${
              statusFilter === 'HEALTHY' ? 'bg-white/20 text-white' : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-400'
            }`}>
              {summary.healthyProjects}
            </span>
          </button>
        </div>
      </div>

      {/* Active Project Filter Notice Banner if Selected */}
      {selectedProject && currentProjectObj && (
        <div className="bg-[var(--color-bg)] px-3 py-1.5 rounded-lg border border-[var(--color-border)] flex items-center justify-between text-xs shrink-0 animate-fadeIn">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-[var(--color-primary)]">Fokus Proyek Terpilih:</span>
            <span className="font-mono-num font-bold px-2 py-0.5 rounded bg-[var(--color-card)] border border-[var(--color-border)]">
              {currentProjectObj.cost_center}
            </span>
            <span className="font-medium text-[var(--color-text)] truncate max-w-md">
              {currentProjectObj.nama}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setSelectedProject('')}
            className="text-xs text-[var(--color-muted)] hover:text-red-600 font-semibold flex items-center gap-1 transition-colors"
          >
            <span>✕</span> Tampilkan Semua Proyek
          </button>
        </div>
      )}

      {/* ── 4. CONTENT AREA (Pilar 2 & Hukum 2: flex-1 min-h-0 overflow-y-auto) ── */}
      <div className="flex-1 min-h-0 overflow-y-auto pr-1">
        {loading ? (
          /* Sleek Skeleton Loading (Anti-CLS) */
          <div className="grid grid-cols-1 lg:grid-cols-2 2xl:grid-cols-3 gap-4">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-5 space-y-4 animate-pulse">
                <div className="flex justify-between items-center">
                  <div className="h-5 bg-[var(--color-border)] rounded w-1/3"></div>
                  <div className="h-5 bg-[var(--color-border)] rounded w-1/4"></div>
                </div>
                <div className="h-12 bg-[var(--color-bg)] rounded-lg"></div>
                <div className="h-3 bg-[var(--color-border)] rounded"></div>
                <div className="grid grid-cols-4 gap-2">
                  <div className="h-8 bg-[var(--color-bg)] rounded"></div>
                  <div className="h-8 bg-[var(--color-bg)] rounded"></div>
                  <div className="h-8 bg-[var(--color-bg)] rounded"></div>
                  <div className="h-8 bg-[var(--color-bg)] rounded"></div>
                </div>
              </div>
            ))}
          </div>
        ) : filteredData.length === 0 ? (
          /* Professional Empty State */
          <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-12 text-center flex flex-col items-center justify-center space-y-3">
            <div className="w-12 h-12 rounded-full bg-[var(--color-bg)] flex items-center justify-center text-[var(--color-muted)]">
              <IconSearch className="w-6 h-6" />
            </div>
            <div className="text-base font-semibold text-[var(--color-text)]">
              Tidak ada data proyek yang sesuai
            </div>
            <p className="text-xs text-[var(--color-muted)] max-w-md">
              {selectedProject || search || statusFilter !== 'ALL'
                ? 'Tidak ditemukan proyek yang cocok dengan pilihan dropdown, kata kunci, atau filter status saat ini.'
                : 'Belum ada data proyek operasional yang terdaftar dalam sistem.'}
            </p>
            {(selectedProject || search || statusFilter !== 'ALL') && (
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setSelectedProject('');
                  setSearch('');
                  setStatusFilter('ALL');
                }}
              >
                Reset Filter & Tampilkan Semua
              </Button>
            )}
          </div>
        ) : viewMode === 'cards' ? (
          /* ── MODE 1: CARD GRID VIEW (Hukum 3: Kesimetrisan Rata Bawah) ── */
          <div className="grid grid-cols-1 lg:grid-cols-2 2xl:grid-cols-3 gap-4">
            {filteredData.map(p => {
              const {
                isMurni,
                absorptionVal,
                absorptionPct,
                freeCash,
                isDanger,
                isPostApDeficitRisk,
                isWarning,
                cashShortfall,
                totalShortfall,
              } = resolveProjectHealth(p, metricMode);

              // Color mapping for progress bar & status badge
              const barColor = isDanger
                ? 'bg-red-600'
                : isWarning
                ? 'bg-amber-500'
                : 'bg-emerald-600';

              // Visual proportion calculations for 4 Pillars
              const totalInc = p.total_incurred || 1;
              const pctBahan = Math.round(((p.incurred_bahan || 0) / totalInc) * 100);
              const pctUpah = Math.round(((p.incurred_upah || 0) / totalInc) * 100);
              const pctSubkon = Math.round(((p.incurred_subkon || 0) / totalInc) * 100);
              const pctOps = Math.round(((p.incurred_ops || 0) / totalInc) * 100);

              return (
                <div
                  key={p.cost_center}
                  className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-4.5 shadow-sm hover:shadow-md transition-all duration-200 flex flex-col justify-between h-full space-y-4"
                >
                  {/* Card Top: Code, Title & Status Badge */}
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0 flex-1">
                        <button
                          type="button"
                          onClick={() => setSelectedProject(p.cost_center)}
                          className="font-mono-num text-[11px] font-bold text-[var(--color-primary)] px-2 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] inline-block hover:border-[var(--color-primary)] transition-colors"
                          title="Klik untuk memilih proyek ini di dropdown"
                        >
                          {p.cost_center}
                        </button>
                        <h3 className="font-bold text-base text-[var(--color-text)] truncate mt-1.5" title={p.nama}>
                          {p.nama}
                        </h3>
                      </div>

                      {/* Status Badges */}
                      {isDanger ? (
                        <span className="shrink-0 px-2 py-0.5 rounded text-[11px] font-bold bg-red-100 text-red-800 dark:bg-red-950/40 dark:text-red-400 border border-red-200 dark:border-red-800 flex items-center gap-1 shadow-xs">
                          <IconWarning className="w-3.5 h-3.5 text-red-600" />
                          DEFISIT KAS
                        </span>
                      ) : isPostApDeficitRisk ? (
                        <span className="shrink-0 px-2 py-0.5 rounded text-[11px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/40 dark:text-amber-400 border border-amber-200 dark:border-amber-800 flex items-center gap-1 shadow-xs">
                          <span>⏳</span> WASPADA • DEFISIT SETELAH AP
                        </span>
                      ) : isWarning ? (
                        <span className="shrink-0 px-2 py-0.5 rounded text-[11px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/40 dark:text-amber-400 border border-amber-200 dark:border-amber-800 flex items-center gap-1 shadow-xs">
                          <span>⏳</span> WASPADA &gt;80%
                        </span>
                      ) : (
                        <span className="shrink-0 px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800 flex items-center gap-1 shadow-xs">
                          <IconCheck className="w-3.5 h-3.5 text-emerald-600" />
                          AMAN
                        </span>
                      )}
                    </div>

                    {/* Dual Financial Columns (Inline Baseline Budgeting) */}
                    <div className="grid grid-cols-2 gap-3 p-3 mt-3 bg-[var(--color-bg)] rounded-lg border border-[var(--color-border)]">
                      <div>
                        <div className="text-[10px] font-semibold text-[var(--color-muted)] uppercase tracking-wider">
                          Plafon Kas Masuk
                        </div>
                        <div className="text-base font-bold font-mono-num text-emerald-700 dark:text-emerald-400 mt-0.5">
                          {formatRupiah(p.kas_masuk)}
                        </div>
                        <div className="text-[10px] text-[var(--color-muted)] mt-0.5 truncate">
                          Uang Muka & Termin
                        </div>
                      </div>

                      <div className="border-l border-[var(--color-border)] pl-3">
                        <div className="text-[10px] font-semibold text-[var(--color-muted)] uppercase tracking-wider">
                          Sisa Kas {metricMode === 'murni' ? 'Murni' : 'Bebas'}
                        </div>
                        <div className={`text-base font-bold font-mono-num mt-0.5 ${
                          isDanger ? 'text-red-600 dark:text-red-400' : 'text-blue-700 dark:text-blue-400'
                        }`}>
                          {formatRupiah(freeCash)}
                        </div>
                        <div className="text-[10px] text-[var(--color-muted)] mt-0.5 truncate">
                          {isDanger ? 'Pengeluaran lampaui dana' : 'Sisa likuiditas proyek'}
                        </div>
                      </div>
                    </div>

                    {/* Absorption Progress Bar */}
                    <div className="mt-3.5 space-y-1.5">
                      <div className="flex justify-between items-baseline text-xs">
                        <div className="text-[11px] font-medium text-[var(--color-muted)]">
                          Penyerapan: <span className="font-mono-num font-semibold text-[var(--color-text)]">{formatRupiah(absorptionVal)}</span>
                        </div>
                        <div className={`font-mono-num font-bold text-xs ${isDanger ? 'text-red-600' : 'text-[var(--color-text)]'}`}>
                          {p.kas_masuk === 0 && absorptionVal > 0 ? '>100% (Tanpa Plafon)' : formatPercent(absorptionPct)}
                        </div>
                      </div>
                      <div className="h-2.5 w-full bg-[var(--color-border)] rounded-full overflow-hidden shadow-inner">
                        <div
                          className={`h-full ${barColor} rounded-full transition-all duration-300`}
                          style={{ width: `${p.kas_masuk === 0 && absorptionVal > 0 ? 100 : Math.min(absorptionPct * 100, 100)}%` }}
                        ></div>
                      </div>
                    </div>

                    {/* The 4 Cost Pillars (Bahan, Upah, Subkon, Ops) */}
                    <div className="mt-4 pt-3 border-t border-[var(--color-border)] space-y-2">
                      <div className="flex justify-between items-center text-[10px] font-semibold text-[var(--color-muted)] uppercase tracking-wider">
                        <span>Rincian Beban Lapangan (4 Pilar)</span>
                        <span className="font-mono-num text-[10px] text-[var(--color-text)] font-bold">
                          Total: {formatRupiah(p.total_incurred)}
                        </span>
                      </div>

                      <div className="grid grid-cols-4 gap-1.5 text-center">
                        <div className="p-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md">
                          <div className="text-[9px] font-bold text-[var(--color-muted)]">BAHAN</div>
                          <div className="text-[11px] font-bold font-mono-num text-[var(--color-text)] mt-0.5">
                            {formatRupiah(p.incurred_bahan)}
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md">
                          <div className="text-[9px] font-bold text-[var(--color-muted)]">UPAH</div>
                          <div className="text-[11px] font-bold font-mono-num text-[var(--color-text)] mt-0.5">
                            {formatRupiah(p.incurred_upah)}
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md">
                          <div className="text-[9px] font-bold text-[var(--color-muted)]">SUBKON</div>
                          <div className="text-[11px] font-bold font-mono-num text-[var(--color-text)] mt-0.5">
                            {formatRupiah(p.incurred_subkon)}
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md">
                          <div className="text-[9px] font-bold text-[var(--color-muted)]">OPS</div>
                          <div className="text-[11px] font-bold font-mono-num text-[var(--color-text)] mt-0.5">
                            {formatRupiah(p.incurred_ops)}
                          </div>
                        </div>
                      </div>

                      {/* Mini Visual Proportion Bar for 4 Pillars */}
                      {p.total_incurred > 0 && (
                        <div className="space-y-1 pt-1">
                          <div className="h-1.5 w-full bg-[var(--color-border)] rounded-full overflow-hidden flex">
                            {pctBahan > 0 && (
                              <div style={{ width: `${pctBahan}%` }} className="bg-[#1F3D36] h-full" title={`Bahan: ${pctBahan}%`}></div>
                            )}
                            {pctUpah > 0 && (
                              <div style={{ width: `${pctUpah}%` }} className="bg-[#B08A4A] h-full" title={`Upah: ${pctUpah}%`}></div>
                            )}
                            {pctSubkon > 0 && (
                              <div style={{ width: `${pctSubkon}%` }} className="bg-[#3B5F8E] h-full" title={`Subkon: ${pctSubkon}%`}></div>
                            )}
                            {pctOps > 0 && (
                              <div style={{ width: `${pctOps}%` }} className="bg-[#8E3B3B] h-full" title={`Ops: ${pctOps}%`}></div>
                            )}
                          </div>
                          <div className="flex justify-between items-center text-[9px] text-[var(--color-muted)] font-mono-num px-0.5">
                            <span>Bhn {pctBahan}%</span>
                            <span>Uph {pctUpah}%</span>
                            <span>Sub {pctSubkon}%</span>
                            <span>Ops {pctOps}%</span>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Card Bottom: Alert & Warning Tray (Only when relevant) */}
                  {(p.unpaid_ap > 0 || isDanger || isPostApDeficitRisk) && (
                    <div className="bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg p-2.5 space-y-1.5 text-xs">
                      {p.unpaid_ap > 0 && (
                        <div className="flex justify-between items-center text-amber-800 dark:text-amber-400">
                          <span className="flex items-center gap-1 text-[11px]">
                            <span>🧾</span> Tagihan Vendor Tempo:
                          </span>
                          <span className="font-bold font-mono-num text-xs">
                            {formatRupiah(p.unpaid_ap)}
                          </span>
                        </div>
                      )}
                      {isDanger && (
                        <div className="space-y-1 pt-1 border-t border-[var(--color-border)]">
                          <div className="flex justify-between items-center text-red-800 dark:text-red-400">
                            <span className="flex items-center gap-1 text-[11px] font-semibold">
                              <span>🛡️</span> {isMurni ? 'Talangan Kas Tunai:' : 'Talangan Kas Operasional (+ Hutang Tempo):'}
                            </span>
                            <span className="font-bold font-mono-num text-xs">
                              {formatRupiah(isMurni ? cashShortfall : totalShortfall)}
                            </span>
                          </div>
                          {isMurni && totalShortfall > cashShortfall && (
                            <div className="flex justify-between items-center text-rose-700 dark:text-rose-300">
                              <span className="flex items-center gap-1 text-[11px]">
                                <span>📌</span> Total Talangan (+ Hutang Tempo):
                              </span>
                              <span className="font-bold font-mono-num text-xs">
                                {formatRupiah(totalShortfall)}
                              </span>
                            </div>
                          )}
                        </div>
                      )}
                      {isPostApDeficitRisk && (
                        <div className="flex justify-between items-center text-amber-800 dark:text-amber-300 pt-1 border-t border-[var(--color-border)]">
                          <span className="flex items-center gap-1 text-[11px] font-semibold">
                            <span>⚠️</span> Risiko Nombok (+ Hutang Tempo):
                          </span>
                          <span className="font-bold font-mono-num text-xs">
                            {formatRupiah(totalShortfall)}
                          </span>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        ) : (
          /* ── MODE 2: TABULAR MATRIX VIEW (Hukum 1: Compact Spreadsheet) ── */
          <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl shadow-sm overflow-hidden flex flex-col h-full">
            <div className="overflow-x-auto overflow-y-auto flex-1 min-h-0">
              <table className="w-full text-xs text-left border-collapse">
                <thead className="sticky top-0 bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider font-semibold border-b border-[var(--color-border)] z-10">
                  <tr>
                    <th className="px-3 py-2.5 text-center w-10">No</th>
                    <th className="px-3 py-2.5 w-28">Kode Proyek</th>
                    <th className="px-3 py-2.5 min-w-44">Nama Proyek</th>
                    <th className="px-3 py-2.5 text-right w-36">Plafon Kas Masuk</th>
                    <th className="px-3 py-2.5 text-right w-36">Kas Riil Keluar</th>
                    <th className="px-3 py-2.5 text-right w-36">Tagihan Vendor (Tempo)</th>
                    <th className="px-3 py-2.5 text-right w-36">Total Beban (Incurred)</th>
                    <th className="px-3 py-2.5 text-right w-36">
                      Sisa Kas {metricMode === 'murni' ? 'Murni' : 'Bebas'}
                    </th>
                    <th className="px-3 py-2.5 text-center w-28">% Serap</th>
                    <th className="px-3 py-2.5 text-center w-28">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {filteredData.map((p, idx) => {
                    const {
                      absorptionPct,
                      freeCash,
                      isDanger,
                      isPostApDeficitRisk,
                      isWarning,
                    } = resolveProjectHealth(p, metricMode);

                    return (
                      <tr key={p.cost_center} className="hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="px-3 py-2 text-center text-[var(--color-muted)] font-mono-num">{idx + 1}</td>
                        <td className="px-3 py-2 font-mono-num font-bold text-[var(--color-primary)]">
                          <button
                            type="button"
                            onClick={() => setSelectedProject(p.cost_center)}
                            className="hover:underline text-left"
                            title="Klik untuk memilih proyek ini di dropdown"
                          >
                            {p.cost_center}
                          </button>
                        </td>
                        <td className="px-3 py-2 font-medium text-[var(--color-text)] truncate max-w-xs" title={p.nama}>
                          {p.nama}
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num font-semibold text-emerald-700 dark:text-emerald-400">
                          {formatRupiah(p.kas_masuk)}
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num text-[var(--color-text)]">
                          {formatRupiah(p.kas_keluar_riil)}
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num text-amber-700 dark:text-amber-400">
                          {formatRupiah(p.unpaid_ap)}
                        </td>
                        <td className="px-3 py-2 text-right font-mono-num text-[var(--color-text)] font-semibold">
                          {formatRupiah(p.total_incurred)}
                        </td>
                        <td className={`px-3 py-2 text-right font-mono-num font-bold ${
                          isDanger ? 'text-red-600 dark:text-red-400' : 'text-blue-700 dark:text-blue-400'
                        }`}>
                          {formatRupiah(freeCash)}
                        </td>
                        <td className="px-3 py-2 text-center font-mono-num">
                          <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                            isDanger ? 'bg-red-100 text-red-700' : isWarning ? 'bg-amber-100 text-amber-700' : 'bg-emerald-100 text-emerald-700'
                          }`}>
                            {p.kas_masuk === 0 && (metricMode === 'murni' ? p.kas_keluar_riil : p.total_incurred) > 0 ? '>100%' : formatPercent(absorptionPct)}
                          </span>
                        </td>
                        <td className="px-3 py-2 text-center">
                          {isDanger ? (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-800 dark:bg-red-950/40 dark:text-red-400 border border-red-200 whitespace-nowrap">
                              DEFISIT
                            </span>
                          ) : isPostApDeficitRisk ? (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/40 dark:text-amber-400 border border-amber-200 whitespace-nowrap">
                              DEFISIT SETELAH AP
                            </span>
                          ) : isWarning ? (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-950/40 dark:text-amber-400 border border-amber-200 whitespace-nowrap">
                              WASPADA
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-400 border border-emerald-200 whitespace-nowrap">
                              AMAN
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
                {/* Sticky Summary Totals Row */}
                <tfoot className="sticky bottom-0 bg-[var(--color-bg)] font-bold text-xs border-t-2 border-[var(--color-border)] z-10">
                  <tr>
                    <td colSpan={3} className="px-3 py-2.5 uppercase tracking-wider text-[var(--color-text)]">
                      TOTAL KONSOLIDASI ({filteredData.length} PROYEK)
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono-num text-emerald-700 dark:text-emerald-400">
                      {formatRupiah(filteredTotals.kas_masuk)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono-num text-[var(--color-text)]">
                      {formatRupiah(filteredTotals.kas_keluar_riil)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono-num text-amber-700 dark:text-amber-400">
                      {formatRupiah(filteredTotals.unpaid_ap)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono-num text-[var(--color-text)]">
                      {formatRupiah(filteredTotals.total_incurred)}
                    </td>
                    <td className={`px-3 py-2.5 text-right font-mono-num ${
                      (metricMode === 'murni' ? filteredTotals.sisa_kas_murni : filteredTotals.sisa_kas_bebas) < 0
                        ? 'text-red-600 dark:text-red-400'
                        : 'text-blue-700 dark:text-blue-400'
                    }`}>
                      {formatRupiah(metricMode === 'murni' ? filteredTotals.sisa_kas_murni : filteredTotals.sisa_kas_bebas)}
                    </td>
                    <td className="px-3 py-2.5 text-center font-mono-num text-[var(--color-muted)]">-</td>
                    <td className="px-3 py-2.5 text-center text-[var(--color-muted)]">-</td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
