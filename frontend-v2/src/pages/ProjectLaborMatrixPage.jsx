import { formatRupiah } from '../utils/format';
import { useState, useEffect, useMemo, useCallback } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell
} from 'recharts';
import { Button } from '../components/ui';
import { GET } from '../api/client';
import { useToast } from '../context/ToastContext';

// ── Formatters (Layman-First / Layak Eksekutif) ──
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

const compactRupiah = (value) => {
  if (!value) return 'Rp 0';
  if (value >= 1_000_000_000) return `Rp ${(value / 1_000_000_000).toFixed(1)} M`;
  if (value >= 1_000_000) return `Rp ${(value / 1_000_000).toFixed(1)} jt`;
  if (value >= 1_000) return `Rp ${(value / 1_000).toFixed(0)} rb`;
  return `Rp ${value}`;
};

const BULAN_NAMES = [
  'Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun',
  'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'
];

const BULAN_OPTIONS = [
  { value: 0, label: 'Semua Bulan (Sepanjang Tahun)' },
  { value: 1, label: 'Januari' },
  { value: 2, label: 'Februari' },
  { value: 3, label: 'Maret' },
  { value: 4, label: 'April' },
  { value: 5, label: 'Mei' },
  { value: 6, label: 'Juni' },
  { value: 7, label: 'Juli' },
  { value: 8, label: 'Agustus' },
  { value: 9, label: 'September' },
  { value: 10, label: 'Oktober' },
  { value: 11, label: 'November' },
  { value: 12, label: 'Desember' }
];

const PIE_COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899', '#06B6D4', '#64748B'];
const defaultYears = [new Date().getFullYear()];

export default function ProjectLaborMatrixPage() {
  const now = new Date();
  const [selectedYear, setSelectedYear] = useState(now.getFullYear());
  const [activeTab, setActiveTab] = useState('matrix'); // 'matrix' | 'benchmark' | 'batches'
  const [showCharts, setShowCharts] = useState(true);
  const [projectSearch, setProjectSearch] = useState('');
  // const [expandedProjects, setExpandedProjects] = useState({}); // ARCHIVED: unused
  const [batchProjectFilter, setBatchProjectFilter] = useState('');
  const [batchMonthFilter, setBatchMonthFilter] = useState(0);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const { toast } = useToast();

  const fetchReport = useCallback(async (yr) => {
    setLoading(true);
    try {
      const y = yr || selectedYear;
      const res = await GET(`/payroll/reports/project-labor-matrix?year=${y}`);
      setReportData(res);
      if (res?.year) {
        setSelectedYear(res.year);
      }
    } catch (err) {
      toast(err.message || 'Gagal memuat matriks biaya tenaga kerja proyek', 'error');
    } finally {
      setLoading(false);
    }
  }, [selectedYear, toast]);

  useEffect(() => {
    // ARCHIVED: fetchReport(selectedYear);
    const timer = window.setTimeout(() => {
      fetchReport(selectedYear);
    }, 0);
    return () => window.clearTimeout(timer);
  // ARCHIVED: }, [selectedYear]);
  }, [selectedYear, fetchReport]);

  const handlePrint = () => {
    window.print();
  };

  /* ARCHIVED: unused expand functions
  const toggleExpand = (ccKode) => {
    setExpandedProjects((prev) => ({
      ...prev,
      [ccKode]: !prev[ccKode]
    }));
  };

  const expandAll = () => {
    const all = {};
    (reportData?.matrix_projects || []).forEach((p) => {
      all[p.cost_center_kode] = true;
    });
    setExpandedProjects(all);
  };

  const collapseAll = () => {
    setExpandedProjects({});
  };
  */

  const kpis = reportData?.executive_kpis || {
    total_gross_incurred: 0,
    total_man_days: 0,
    total_lembur_jam: 0,
    avg_cost_per_manday: 0,
    active_projects_count: 0,
    total_projects_count: 0,
    total_docs_count: 0
  };

  const matrixProjects = useMemo(() => reportData?.matrix_projects || [], [reportData]);
  const monthlyColumns = useMemo(() => reportData?.monthly_columns || [], [reportData]);
  const efficiencyBenchmark = useMemo(() => reportData?.efficiency_benchmark || [], [reportData]);
  const projectBatches = useMemo(() => reportData?.project_batches || {}, [reportData]);
  const availableYears = useMemo(() => reportData?.available_years || defaultYears, [reportData]);

  // Filter proyek pada tabel matriks
  const filteredProjects = useMemo(() => {
    if (!projectSearch.trim()) return matrixProjects;
    const q = projectSearch.toLowerCase();
    return matrixProjects.filter(
      (p) =>
        p.cost_center_nama.toLowerCase().includes(q) ||
        p.cost_center_kode.toLowerCase().includes(q)
    );
  }, [matrixProjects, projectSearch]);

  const filteredBenchmark = useMemo(() => {
    if (!projectSearch.trim()) return efficiencyBenchmark;
    const q = projectSearch.toLowerCase();
    return efficiencyBenchmark.filter(
      (b) =>
        b.cost_center_nama.toLowerCase().includes(q) ||
        b.cost_center_kode.toLowerCase().includes(q)
    );
  }, [efficiencyBenchmark, projectSearch]);

  // ── 1. Chart Data: Tab 1 Matriks Bulanan (Single Total Cost Trend) ──
  const monthlyTrendData = useMemo(() => {
    return (monthlyColumns || []).map((col) => ({
      bln: col.month_name,
      totalBiaya: col.gross_incurred,
      manDays: col.man_days
    }));
  }, [monthlyColumns]);

  const topProjectsData = useMemo(() => {
    return (matrixProjects || [])
      .slice(0, 6)
      .map((p) => ({
        nama: p.cost_center_nama.length > 14 ? p.cost_center_nama.slice(0, 14) + '...' : p.cost_center_nama,
        totalBiaya: p.year_summary.gross_incurred,
        manDays: p.year_summary.man_days
      }));
  }, [matrixProjects]);

  // ── 2. Chart Data: Tab 2 Benchmark Efisiensi Antar Proyek ──
  const unitCostChartData = useMemo(() => {
    const avg = kpis.avg_cost_per_manday;
    return (efficiencyBenchmark || [])
      .slice(0, 8)
      .map((b) => ({
        nama: b.cost_center_nama.length > 14 ? b.cost_center_nama.slice(0, 14) + '...' : b.cost_center_nama,
        costPerManDay: b.cost_per_manday,
        avgCost: avg
      }));
  }, [efficiencyBenchmark, kpis.avg_cost_per_manday]);

  const paretoShareData = useMemo(() => {
    const top = (efficiencyBenchmark || []).slice(0, 5);
    const otherVal = (efficiencyBenchmark || []).slice(5).reduce((acc, curr) => acc + (curr.gross_incurred || 0), 0);
    const list = top.map((b) => ({
      name: b.cost_center_nama,
      value: b.gross_incurred,
      sharePct: b.share_pct
    }));
    if (otherVal > 0) {
      const tot = kpis.total_gross_incurred || 1;
      list.push({
        name: 'Proyek Lainnya',
        value: otherVal,
        sharePct: Math.round((otherVal / tot * 100) * 10) / 10
      });
    }
    return list;
  }, [efficiencyBenchmark, kpis.total_gross_incurred]);

  // ── 3. Chart Data: Tab 3 Kue Pembanding Antar Grup Tukang per Proyek & Bulan ──
  const groupPieAnalysis = useMemo(() => {
    const groupsMap = {};
    let totalBiayaProyekBulan = 0;
    let totalManDaysBulan = 0;
    const batchListFiltered = [];

    // Tentukan cost center yang dievaluasi
    const targetCcList = batchProjectFilter
      ? [batchProjectFilter]
      : Object.keys(projectBatches || {});

    targetCcList.forEach((cc) => {
      const bList = projectBatches[cc] || [];
      bList.forEach((b) => {
        // Filter bulan (jika batchMonthFilter > 0)
        const bMonth = parseInt(b.tanggal.slice(5, 7), 10);
        if (batchMonthFilter > 0 && bMonth !== batchMonthFilter) {
          return;
        }

        batchListFiltered.push(b);
        const gKey = b.group_kode || b.group_nama || 'LAIN';
        if (!groupsMap[gKey]) {
          groupsMap[gKey] = {
            groupKode: b.group_kode,
            groupNama: b.group_nama,
            mandorNama: b.mandor_nama,
            totalBiaya: 0,
            manDays: 0,
            docCount: 0
          };
        }

        const cost = b.gross_incurred || 0;
        const md = b.man_days || 0;
        groupsMap[gKey].totalBiaya += cost;
        groupsMap[gKey].manDays += md;
        groupsMap[gKey].docCount += 1;
        totalBiayaProyekBulan += cost;
        totalManDaysBulan += md;
      });
    });

    const groupList = Object.values(groupsMap).sort((a, b) => b.totalBiaya - a.totalBiaya);
    const chartData = groupList.map((g) => ({
      name: g.mandorNama ? `${g.groupNama} (${g.mandorNama})` : g.groupNama,
      shortName: g.mandorNama || g.groupNama,
      value: g.totalBiaya,
      manDays: g.manDays,
      docCount: g.docCount,
      sharePct: totalBiayaProyekBulan > 0 ? Math.round((g.totalBiaya / totalBiayaProyekBulan * 100) * 10) / 10 : 0
    }));

    return {
      chartData,
      groupList,
      totalBiaya: totalBiayaProyekBulan,
      totalManDays: totalManDaysBulan,
      batchList: batchListFiltered
    };
  }, [projectBatches, batchProjectFilter, batchMonthFilter]);

  return (
    <div className="h-full flex flex-col min-h-0 bg-[var(--color-bg)] text-[var(--color-text)]">
      {/* ── Top Header & Filter Controls ── */}
      <div className="p-4 md:p-6 pb-2 border-b border-[var(--color-border)] flex flex-col md:flex-row md:items-center justify-between gap-4 print:border-none print:p-0">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-2xl">📊</span>
            <h1 className="text-xl md:text-2xl font-bold tracking-tight">Matriks Biaya Tenaga Kerja Proyek</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
              Instrumen Eksekutif
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--color-muted)] mt-1">
            Laporan murni total biaya upah proyek, evolusi bulanan, efisiensi per hari kerja, dan porsi antar grup tukang.
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-2 print:hidden">
          {/* Toggle Graphic Infografis */}
          <Button
            variant={showCharts ? 'primary' : 'secondary'}
            size="sm"
            onClick={() => setShowCharts(!showCharts)}
            title="Tampilkan / sembunyikan grafik visual"
          >
            {showCharts ? '📉 Sembunyikan Grafik' : '📊 Tampilkan Grafik'}
          </Button>

          {/* Year Selector */}
          <div className="flex items-center bg-[var(--color-card)] border border-[var(--color-border)] rounded-lg px-2 py-1 shadow-xs">
            <span className="text-xs text-[var(--color-muted)] mr-2 font-medium">Tahun:</span>
            <select
              value={selectedYear}
              onChange={(e) => setSelectedYear(Number(e.target.value))}
              className="bg-transparent text-sm font-semibold outline-none cursor-pointer text-[var(--color-text)]"
            >
              {availableYears.map((yr) => (
                <option key={yr} value={yr} className="bg-[var(--color-card)] text-[var(--color-text)]">
                  {yr}
                </option>
              ))}
            </select>
          </div>

          <Button
            variant="secondary"
            size="sm"
            onClick={() => fetchReport(selectedYear)}
            disabled={loading}
            title="Segarkan data laporan"
          >
            {loading ? 'Memuat...' : 'Muat Ulang'}
          </Button>

          <Button
            variant="secondary"
            size="sm"
            onClick={handlePrint}
            title="Cetak laporan eksekutif"
          >
            🖨️ Cetak
          </Button>
        </div>
      </div>

      {/* ── Scrollable Body ── */}
      <div className="flex-1 min-h-0 overflow-y-auto p-4 md:p-6 space-y-6">
        {/* Printable Header Info */}
        <div className="hidden print:block mb-4 pb-2 border-b border-gray-300">
          <h2 className="text-lg font-bold">Laporan Biaya Tenaga Kerja Proyek — Tahun {selectedYear}</h2>
          <p className="text-xs text-gray-500">
            Dicetak pada: {new Date().toLocaleString('id-ID')} | Total Biaya Murni Tenaga Kerja Proyek
          </p>
        </div>

        {/* ── KARTU KPI EKSEKUTIF MURNI BIAYA PROYEK ── */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* KPI 1: Total Biaya Tenaga Kerja Proyek (Murni) */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Total Biaya Upah Proyek
              </span>
              <span className="p-1.5 rounded-lg bg-blue-50 text-blue-600 dark:bg-blue-950 dark:text-blue-400 text-sm">
                🏗️
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-blue-600 dark:text-blue-400">
              {formatRupiah(kpis.total_gross_incurred)}
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Serapan Murni Biaya:</span>
              <span className="font-semibold text-[var(--color-text)]">
                {kpis.active_projects_count} Proyek Aktif
              </span>
            </div>
          </div>

          {/* KPI 2: Total Hari Orang Kerja (Man-Days) */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Volume Hari Orang (Man-Days)
              </span>
              <span className="p-1.5 rounded-lg bg-emerald-50 text-emerald-600 dark:bg-emerald-950 dark:text-emerald-400 text-sm">
                👷
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-emerald-600 dark:text-emerald-400">
              {kpis.total_man_days} <span className="text-sm font-normal text-[var(--color-muted)]">Hari Kerja</span>
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Total Jam Lembur:</span>
              <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                {kpis.total_lembur_jam} Jam
              </span>
            </div>
          </div>

          {/* KPI 3: Rata-rata Biaya / Hari Kerja (Unit Cost) */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Rata-rata Biaya / Hari Orang
              </span>
              <span className="p-1.5 rounded-lg bg-purple-50 text-purple-600 dark:bg-purple-950 dark:text-purple-400 text-sm">
                ⚡
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-purple-600 dark:text-purple-400">
              {formatRupiah(kpis.avg_cost_per_manday)}
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Unit Cost Efisiensi:</span>
              <span className="font-semibold text-[var(--color-text)]">
                {compactRupiah(kpis.avg_cost_per_manday)} / Hari
              </span>
            </div>
          </div>

          {/* KPI 4: Intensitas Dokumen Batch Upah */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Batch Pengajuan Dokumen
              </span>
              <span className="p-1.5 rounded-lg bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-400 text-sm">
                📑
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-[var(--color-text)]">
              {kpis.total_docs_count} <span className="text-sm font-normal text-[var(--color-muted)]">Dokumen Upah</span>
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Cakupan Evaluasi:</span>
              <span className="font-semibold text-[var(--color-text)]">
                Tahun {selectedYear}
              </span>
            </div>
          </div>
        </div>

        {/* ── Navigation Tabs ── */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[var(--color-border)] pb-2 print:hidden">
          <div className="flex items-center gap-1 bg-[var(--color-card)] p-1 rounded-xl border border-[var(--color-border)] shadow-xs">
            <button
              onClick={() => setActiveTab('matrix')}
              className={`px-3 py-1.5 text-xs md:text-sm font-semibold rounded-lg transition-all cursor-pointer ${
                activeTab === 'matrix'
                  ? 'bg-blue-600 text-white shadow-xs'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              📅 Matriks Proyek × Bulan
            </button>
            <button
              onClick={() => setActiveTab('benchmark')}
              className={`px-3 py-1.5 text-xs md:text-sm font-semibold rounded-lg transition-all cursor-pointer ${
                activeTab === 'benchmark'
                  ? 'bg-blue-600 text-white shadow-xs'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              ⚖️ Benchmark Efisiensi Antar Proyek
            </button>
            <button
              onClick={() => setActiveTab('batches')}
              className={`px-3 py-1.5 text-xs md:text-sm font-semibold rounded-lg transition-all cursor-pointer ${
                activeTab === 'batches'
                  ? 'bg-blue-600 text-white shadow-xs'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              🥧 Kue Grup Tukang & Rincian Batch
            </button>
          </div>

          <div className="flex items-center gap-2">
            <input
              type="text"
              placeholder="Cari nama proyek..."
              value={projectSearch}
              onChange={(e) => setProjectSearch(e.target.value)}
              className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-lg text-xs md:text-sm px-3 py-1.5 outline-none focus:border-blue-500 w-full sm:w-56 text-[var(--color-text)] placeholder-[var(--color-muted)]"
            />
            {/* ARCHIVED: dead buttons for unrendered expandable rows
            {activeTab === 'batches' && (
              <div className="flex items-center gap-1">
                <Button variant="secondary" size="sm" onClick={expandAll} title="Buka seluruh proyek">
                  Buka Semua
                </Button>
                <Button variant="secondary" size="sm" onClick={collapseAll} title="Tutup seluruh proyek">
                  Tutup Semua
                </Button>
              </div>
            )}
            */}
          </div>
        </div>

        {/* ══════════════════════════════════════════════════════════════════════
            TAB 1: 📅 MATRIKS PROYEK × BULAN
        ══════════════════════════════════════════════════════════════════════ */}
        {activeTab === 'matrix' && (
          <div className="space-y-6">
            {/* Visual Infografis: Single Total Cost Trend */}
            {showCharts && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* Chart 1A: Tren Bulanan Total Biaya Upah Korporat */}
                <div className="lg:col-span-2 p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs">
                  <div className="flex items-center justify-between mb-3">
                    <div>
                      <h3 className="text-sm font-bold tracking-tight">Evolusi Total Biaya Tenaga Kerja Bulanan</h3>
                      <p className="text-[11px] text-[var(--color-muted)]">Murni total biaya upah yang diserap proyek per bulan (Januari - Desember)</p>
                    </div>
                    <span className="text-xs px-2 py-0.5 rounded bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300 font-semibold">
                      Tahun {selectedYear}
                    </span>
                  </div>

                  <div className="h-[260px] w-full text-xs">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={monthlyTrendData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                        <XAxis dataKey="bln" stroke="var(--color-muted)" fontSize={11} tickLine={false} axisLine={false} />
                        <YAxis
                          stroke="var(--color-muted)"
                          fontSize={11}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={compactRupiah}
                        />
                        <Tooltip
                          formatter={(value) => formatRupiah(value)}
                          contentStyle={{
                            backgroundColor: 'var(--color-card)',
                            borderColor: 'var(--color-border)',
                            color: 'var(--color-text)',
                            borderRadius: '8px',
                            fontSize: '12px'
                          }}
                        />
                        <Legend iconType="circle" wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }} />
                        <Bar dataKey="totalBiaya" name="Total Biaya Upah Proyek" fill="#3B82F6" radius={[4, 4, 0, 0]} maxBarSize={36} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Chart 1B: Peringkat Serapan Biaya Antar Proyek */}
                <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs flex flex-col justify-between">
                  <div>
                    <h3 className="text-sm font-bold tracking-tight">Proyek Penyerapan Terbesar</h3>
                    <p className="text-[11px] text-[var(--color-muted)]">Akumulasi total biaya upah per proyek ({selectedYear})</p>
                  </div>

                  <div className="h-[260px] w-full text-xs mt-2">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={topProjectsData} layout="vertical" margin={{ top: 5, right: 10, left: 35, bottom: 0 }}>
                        <XAxis type="number" stroke="var(--color-muted)" fontSize={10} tickLine={false} axisLine={false} tickFormatter={compactRupiah} />
                        <YAxis type="category" dataKey="nama" stroke="var(--color-muted)" fontSize={10} tickLine={false} axisLine={false} />
                        <Tooltip
                          formatter={(value) => formatRupiah(value)}
                          contentStyle={{
                            backgroundColor: 'var(--color-card)',
                            borderColor: 'var(--color-border)',
                            color: 'var(--color-text)',
                            borderRadius: '8px',
                            fontSize: '12px'
                          }}
                        />
                        <Bar dataKey="totalBiaya" name="Total Biaya Upah" fill="#8B5CF6" radius={[0, 4, 4, 0]} maxBarSize={22} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            )}

            {/* Tabel Matriks Pivot Proyek x Bulan */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-bold tracking-tight flex items-center gap-2">
                    <span>📅</span> Detail Matriks Proyek × Bulan ({selectedYear})
                  </h2>
                  <p className="text-xs text-[var(--color-muted)]">
                    Setiap sel menampilkan Total Biaya Upah Proyek (Rp) dan jumlah Hari Kerja (MD).
                  </p>
                </div>
              </div>

              <div className="border border-[var(--color-border)] rounded-xl overflow-hidden bg-[var(--color-card)] shadow-xs">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-[var(--color-border)]/20 text-[var(--color-muted)] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
                        <th className="py-3 px-4 min-w-[200px] sticky left-0 bg-[var(--color-card)] z-10 border-r border-[var(--color-border)]">
                          Proyek Konstruksi
                        </th>
                        <th className="py-3 px-3 min-w-[90px] text-center border-r border-[var(--color-border)]">
                          Mulai Aktif
                        </th>
                        {BULAN_NAMES.map((mName) => (
                          <th key={mName} className="py-3 px-3 min-w-[110px] text-right border-r border-[var(--color-border)]">
                            {mName}
                          </th>
                        ))}
                        <th className="py-3 px-4 min-w-[140px] text-right bg-blue-50/50 dark:bg-blue-950/30 text-blue-700 dark:text-blue-300 border-r border-[var(--color-border)]">
                          Total {selectedYear}
                        </th>
                        <th className="py-3 px-4 min-w-[140px] text-right bg-purple-50/50 dark:bg-purple-950/30 text-purple-700 dark:text-purple-300">
                          Total Lifetime
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--color-border)]">
                      {filteredProjects.length === 0 ? (
                        <tr>
                          <td colSpan={16} className="text-center py-10 text-[var(--color-muted)]">
                            Tidak ada data transaksi upah proyek pada tahun {selectedYear}.
                          </td>
                        </tr>
                      ) : (
                        filteredProjects.map((p) => {
                          const ys = p.year_summary;
                          const ls = p.lifetime_summary;

                          return (
                            <tr key={p.cost_center_kode} className="hover:bg-[var(--color-border)]/10 transition-colors">
                              {/* Proyek info (Sticky Left) */}
                              <td className="py-2.5 px-4 sticky left-0 bg-[var(--color-card)] z-10 border-r border-[var(--color-border)]">
                                <div className="font-bold text-[var(--color-text)] truncate max-w-[220px]">
                                  {p.cost_center_nama}
                                </div>
                                <div className="text-[10px] text-[var(--color-muted)] font-mono">
                                  {p.cost_center_kode}
                                </div>
                              </td>

                              {/* Tanggal Mulai Aktif */}
                              <td className="py-2.5 px-3 text-center text-[11px] text-[var(--color-muted)] border-r border-[var(--color-border)]">
                                {p.first_active_date ? p.first_active_date.slice(0, 7) : '-'}
                              </td>

                              {/* 12 Bulan */}
                              {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => {
                                const mData = p.months[String(m)] || { gross_incurred: 0, man_days: 0 };
                                const hasData = mData.gross_incurred > 0;

                                return (
                                  <td key={m} className="py-2.5 px-3 text-right border-r border-[var(--color-border)]">
                                    {hasData ? (
                                      <div>
                                        <div className="font-semibold text-[var(--color-text)]">
                                          {formatRupiah(mData.gross_incurred)}
                                        </div>
                                        <div className="text-[10px] text-blue-600 dark:text-blue-400">
                                          {mData.man_days} MD
                                        </div>
                                      </div>
                                    ) : (
                                      <span className="text-[var(--color-border)] text-[11px]">-</span>
                                    )}
                                  </td>
                                );
                              })}

                              {/* Total Tahun Ini */}
                              <td className="py-2.5 px-4 text-right bg-blue-50/20 dark:bg-blue-950/20 border-r border-[var(--color-border)]">
                                <div className="font-bold text-blue-700 dark:text-blue-300">
                                  {formatRupiah(ys.gross_incurred)}
                                </div>
                                <div className="text-[10px] text-[var(--color-muted)]">
                                  {ys.man_days} MD ({ys.doc_count} batch)
                                </div>
                              </td>

                              {/* Total Lifetime */}
                              <td className="py-2.5 px-4 text-right bg-purple-50/20 dark:bg-purple-950/20">
                                <div className="font-bold text-purple-700 dark:text-purple-300">
                                  {formatRupiah(ls.gross_incurred)}
                                </div>
                                <div className="text-[10px] text-[var(--color-muted)]">
                                  {ls.man_days} MD ({ls.doc_count} batch)
                                </div>
                              </td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>

                    {/* Footer Baris Total Bulanan Korporat */}
                    {filteredProjects.length > 0 && (
                      <tfoot className="bg-[var(--color-border)]/30 font-bold border-t-2 border-[var(--color-border)]">
                        <tr>
                          <td className="py-3 px-4 sticky left-0 bg-[var(--color-card)] z-10 border-r border-[var(--color-border)]">
                            TOTAL KORPORAT
                          </td>
                          <td className="py-3 px-3 text-center border-r border-[var(--color-border)] text-[var(--color-muted)]">
                            -
                          </td>
                          {monthlyColumns.map((col) => (
                            <td key={col.month} className="py-3 px-3 text-right border-r border-[var(--color-border)]">
                              {col.gross_incurred > 0 ? (
                                <div>
                                  <div className="text-blue-700 dark:text-blue-300">
                                    {formatRupiah(col.gross_incurred)}
                                  </div>
                                  <div className="text-[10px] text-[var(--color-muted)] font-normal">
                                    {col.man_days} MD
                                  </div>
                                </div>
                              ) : (
                                <span className="text-[var(--color-muted)] font-normal">-</span>
                              )}
                            </td>
                          ))}
                          {/* Grand Total Tahun */}
                          <td className="py-3 px-4 text-right bg-blue-100/50 dark:bg-blue-900/40 text-blue-800 dark:text-blue-200 border-r border-[var(--color-border)]">
                            {formatRupiah(kpis.total_gross_incurred)}
                            <div className="text-[10px] font-normal">
                              {kpis.total_man_days} MD
                            </div>
                          </td>
                          {/* Grand Total Lifetime */}
                          <td className="py-3 px-4 text-right bg-purple-100/50 dark:bg-purple-900/40 text-purple-800 dark:text-purple-200">
                            {formatRupiah(
                              matrixProjects.reduce((acc, curr) => acc + curr.lifetime_summary.gross_incurred, 0)
                            )}
                          </td>
                        </tr>
                      </tfoot>
                    )}
                  </table>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ══════════════════════════════════════════════════════════════════════
            TAB 2: ⚖️ BENCHMARK EFISIENSI ANTAR PROYEK
        ══════════════════════════════════════════════════════════════════════ */}
        {activeTab === 'benchmark' && (
          <div className="space-y-6">
            {/* Visual Infografis: Unit Cost Benchmark & Donut Pangsa Biaya */}
            {showCharts && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* Chart 2A: Unit Cost per Man-Day vs Rata-Rata Korporat */}
                <div className="lg:col-span-2 p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs">
                  <div className="flex items-center justify-between mb-3">
                    <div>
                      <h3 className="text-sm font-bold tracking-tight">Komparasi Biaya per Hari Kerja (Unit Cost)</h3>
                      <p className="text-[11px] text-[var(--color-muted)]">
                        Rata-rata Korporat: <strong>{formatRupiah(kpis.avg_cost_per_manday)}</strong> / Hari Kerja
                      </p>
                    </div>
                    <span className="text-xs px-2 py-0.5 rounded bg-purple-50 text-purple-700 dark:bg-purple-950 dark:text-purple-300 font-semibold">
                      Benchmark Efisiensi
                    </span>
                  </div>

                  <div className="h-[260px] w-full text-xs">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={unitCostChartData} margin={{ top: 10, right: 10, left: -5, bottom: 0 }}>
                        <XAxis dataKey="nama" stroke="var(--color-muted)" fontSize={11} tickLine={false} axisLine={false} />
                        <YAxis
                          stroke="var(--color-muted)"
                          fontSize={11}
                          tickLine={false}
                          axisLine={false}
                          tickFormatter={compactRupiah}
                        />
                        <Tooltip
                          formatter={(value) => formatRupiah(value)}
                          contentStyle={{
                            backgroundColor: 'var(--color-card)',
                            borderColor: 'var(--color-border)',
                            color: 'var(--color-text)',
                            borderRadius: '8px',
                            fontSize: '12px'
                          }}
                        />
                        <Legend iconType="circle" wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }} />
                        <Bar dataKey="costPerManDay" name="Biaya / Man-Day Proyek" fill="#8B5CF6" radius={[4, 4, 0, 0]} maxBarSize={32} />
                        <Bar dataKey="avgCost" name="Rata-rata Korporat" fill="#94A3B8" radius={[4, 4, 0, 0]} maxBarSize={32} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Chart 2B: Donut Chart Distribusi Serapan Beban Proyek (Pareto) */}
                <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs flex flex-col justify-between">
                  <div>
                    <h3 className="text-sm font-bold tracking-tight">Porsi Beban Antar Proyek</h3>
                    <p className="text-[11px] text-[var(--color-muted)]">Pangsa serapan biaya upah antar proyek (%)</p>
                  </div>

                  <div className="h-[210px] w-full text-xs mt-2">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={paretoShareData}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={50}
                          outerRadius={80}
                          paddingAngle={3}
                        >
                          {paretoShareData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip
                          formatter={(val) => formatRupiah(val)}
                          contentStyle={{
                            backgroundColor: 'var(--color-card)',
                            borderColor: 'var(--color-border)',
                            color: 'var(--color-text)',
                            borderRadius: '8px',
                            fontSize: '12px'
                          }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="flex flex-wrap gap-2 text-[10px] text-[var(--color-muted)] pt-2 border-t border-[var(--color-border)]">
                    {paretoShareData.slice(0, 4).map((entry, idx) => (
                      <div key={entry.name} className="flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }}></span>
                        <span className="truncate max-w-[90px]">{entry.name}</span>
                        <span className="font-bold">({entry.sharePct}%)</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Tabel Data Benchmark Efisiensi */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-bold tracking-tight flex items-center gap-2">
                    <span>⚖️</span> Tabel Komparasi Biaya & Efisiensi Proyek ({selectedYear})
                  </h2>
                  <p className="text-xs text-[var(--color-muted)]">
                    Perbandingan total rupiah biaya upah, hari kerja (MD), dan unit cost per hari orang.
                  </p>
                </div>
              </div>

              <div className="border border-[var(--color-border)] rounded-xl overflow-hidden bg-[var(--color-card)] shadow-xs">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-[var(--color-border)]/20 text-[var(--color-muted)] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
                        <th className="py-3 px-4">Proyek</th>
                        <th className="py-3 px-3 text-right">Porsi Biaya</th>
                        <th className="py-3 px-3 text-right">Total Biaya Upah</th>
                        <th className="py-3 px-3 text-right">Hari Kerja (MD)</th>
                        <th className="py-3 px-3 text-right">Biaya / Hari Orang</th>
                        <th className="py-3 px-3 text-right">Jumlah Batch</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--color-border)]">
                      {filteredBenchmark.length === 0 ? (
                        <tr>
                          <td colSpan={6} className="text-center py-10 text-[var(--color-muted)]">
                            Tidak ada data efisiensi proyek pada tahun {selectedYear}.
                          </td>
                        </tr>
                      ) : (
                        filteredBenchmark.map((b) => (
                          <tr key={b.cost_center_kode} className="hover:bg-[var(--color-border)]/10 transition-colors">
                            <td className="py-3 px-4">
                              <div className="font-bold text-[var(--color-text)]">
                                {b.cost_center_nama}
                              </div>
                              <div className="text-[10px] text-[var(--color-muted)] font-mono">
                                {b.cost_center_kode} | Mulai: {b.first_active_date || '-'}
                              </div>
                            </td>

                            {/* Share % */}
                            <td className="py-3 px-3 text-right">
                              <span className="inline-block px-2 py-0.5 rounded-full text-[11px] font-bold bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
                                {b.share_pct}%
                              </span>
                            </td>

                            {/* Total Biaya */}
                            <td className="py-3 px-3 text-right font-bold text-blue-600 dark:text-blue-400">
                              {formatRupiah(b.gross_incurred)}
                            </td>

                            {/* Man Days */}
                            <td className="py-3 px-3 text-right font-semibold text-[var(--color-text)]">
                              {b.man_days} MD
                            </td>

                            {/* Cost per Man-Day */}
                            <td className="py-3 px-3 text-right font-bold text-purple-600 dark:text-purple-400">
                              {formatRupiah(b.cost_per_manday)}
                            </td>

                            {/* Doc Count */}
                            <td className="py-3 px-3 text-right text-[var(--color-muted)]">
                              {b.doc_count} Dokumen
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ══════════════════════════════════════════════════════════════════════
            TAB 3: 🥧 KUE PEMBANDING ANTAR GRUP TUKANG & RINCIAN BATCH
        ══════════════════════════════════════════════════════════════════════ */}
        {activeTab === 'batches' && (
          <div className="space-y-6">
            {/* 1. Header Filter Kontrol Khusus Tab 3 */}
            <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-bold tracking-tight flex items-center gap-2">
                  <span>🥧</span> Analisis Kue Pembanding Antar Grup Tukang
                </h3>
                <p className="text-xs text-[var(--color-muted)]">
                  Pilih proyek dan bulan untuk melihat proporsi penyerapan biaya per mandor / grup tukang.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {/* Proyek Selector */}
                <select
                  value={batchProjectFilter}
                  onChange={(e) => setBatchProjectFilter(e.target.value)}
                  className="bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-xs font-semibold px-3 py-1.5 outline-none cursor-pointer text-[var(--color-text)]"
                >
                  <option value="">Semua Proyek (Konsolidasi)</option>
                  {matrixProjects.map((p) => (
                    <option key={p.cost_center_kode} value={p.cost_center_kode}>
                      {p.cost_center_nama}
                    </option>
                  ))}
                </select>

                {/* Bulan Selector */}
                <select
                  value={batchMonthFilter}
                  onChange={(e) => setBatchMonthFilter(Number(e.target.value))}
                  className="bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg text-xs font-semibold px-3 py-1.5 outline-none cursor-pointer text-[var(--color-text)]"
                >
                  {BULAN_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* 2. Visual Kue Pembanding (Donut / Pie Chart) & Tabel Ringkasan Grup */}
            {showCharts && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                {/* Chart Donut Kue Grup */}
                <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs flex flex-col justify-between">
                  <div>
                    <h3 className="text-sm font-bold tracking-tight">Porsi Biaya Antar Grup Tukang</h3>
                    <p className="text-[11px] text-[var(--color-muted)]">
                      Total Biaya: <strong>{formatRupiah(groupPieAnalysis.totalBiaya)}</strong> ({groupPieAnalysis.totalManDays} MD)
                    </p>
                  </div>

                  {groupPieAnalysis.chartData.length === 0 ? (
                    <div className="h-[220px] flex items-center justify-center text-xs text-[var(--color-muted)] italic">
                      Tidak ada data batch pada filter ini.
                    </div>
                  ) : (
                    <div className="h-[220px] w-full text-xs mt-2">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={groupPieAnalysis.chartData}
                            dataKey="value"
                            nameKey="shortName"
                            cx="50%"
                            cy="50%"
                            innerRadius={50}
                            outerRadius={80}
                            paddingAngle={3}
                          >
                            {groupPieAnalysis.chartData.map((entry, index) => (
                              <Cell key={`g-cell-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                            ))}
                          </Pie>
                          <Tooltip
                            formatter={(val) => formatRupiah(val)}
                            contentStyle={{
                              backgroundColor: 'var(--color-card)',
                              borderColor: 'var(--color-border)',
                              color: 'var(--color-text)',
                              borderRadius: '8px',
                              fontSize: '12px'
                            }}
                          />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  )}

                  <div className="text-[10px] text-center text-[var(--color-muted)] pt-2 border-t border-[var(--color-border)]">
                    {groupPieAnalysis.chartData.length} Grup Tukang / Mandor Aktif
                  </div>
                </div>

                {/* Tabel Rincian Pembagian Kue Antar Grup */}
                <div className="lg:col-span-2 p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-xs flex flex-col justify-between">
                  <div>
                    <h3 className="text-sm font-bold tracking-tight">Rincian Penyerapan per Grup Mandor</h3>
                    <p className="text-[11px] text-[var(--color-muted)]">
                      Perbandingan total biaya upah dan volume hari kerja yang dikerjakan masing-masing grup
                    </p>
                  </div>

                  <div className="overflow-x-auto mt-3">
                    <table className="w-full text-left text-xs border-collapse">
                      <thead>
                        <tr className="bg-[var(--color-border)]/20 text-[var(--color-muted)] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
                          <th className="py-2 px-3">Grup / Mandor</th>
                          <th className="py-2 px-3 text-right">Porsi (%)</th>
                          <th className="py-2 px-3 text-right">Total Biaya Upah</th>
                          <th className="py-2 px-3 text-right">Hari Kerja (MD)</th>
                          <th className="py-2 px-3 text-right">Biaya / MD</th>
                          <th className="py-2 px-3 text-center">Batch</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--color-border)]">
                        {groupPieAnalysis.groupList.length === 0 ? (
                          <tr>
                            <td colSpan={6} className="text-center py-6 text-[var(--color-muted)] italic">
                              Tidak ada grup tukang pada periode/proyek ini.
                            </td>
                          </tr>
                        ) : (
                          groupPieAnalysis.groupList.map((g, idx) => {
                            const share = groupPieAnalysis.totalBiaya > 0
                              ? Math.round((g.totalBiaya / groupPieAnalysis.totalBiaya * 100) * 10) / 10
                              : 0;
                            const unit = g.manDays > 0 ? Math.round(g.totalBiaya / g.manDays) : 0;

                            return (
                              <tr key={g.groupKode || idx} className="hover:bg-[var(--color-border)]/10">
                                <td className="py-2.5 px-3">
                                  <div className="flex items-center gap-2">
                                    <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }}></span>
                                    <div>
                                      <div className="font-bold text-[var(--color-text)]">
                                        {g.mandorNama || g.groupNama}
                                      </div>
                                      <div className="text-[10px] text-[var(--color-muted)] font-mono">
                                        {g.groupNama} ({g.groupKode})
                                      </div>
                                    </div>
                                  </div>
                                </td>
                                <td className="py-2.5 px-3 text-right">
                                  <span className="inline-block px-2 py-0.5 rounded-full text-[11px] font-bold bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300">
                                    {share}%
                                  </span>
                                </td>
                                <td className="py-2.5 px-3 text-right font-bold text-blue-600 dark:text-blue-400">
                                  {formatRupiah(g.totalBiaya)}
                                </td>
                                <td className="py-2.5 px-3 text-right font-semibold text-[var(--color-text)]">
                                  {g.manDays} MD
                                </td>
                                <td className="py-2.5 px-3 text-right font-bold text-purple-600 dark:text-purple-400">
                                  {formatRupiah(unit)}
                                </td>
                                <td className="py-2.5 px-3 text-center text-[var(--color-muted)]">
                                  {g.docCount} Dokumen
                                </td>
                              </tr>
                            );
                          })
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {/* 3. Daftar Batch Mingguan */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-base font-bold tracking-tight flex items-center gap-2">
                    <span>🔍</span> Daftar Dokumen Batch Upah Mingguan
                  </h2>
                  <p className="text-xs text-[var(--color-muted)]">
                    Daftar dokumen fisik upah mingguan (UPHRMB) berdasarkan filter proyek dan bulan yang dipilih.
                  </p>
                </div>
                <span className="text-xs text-[var(--color-muted)]">
                  {groupPieAnalysis.batchList.length} Dokumen Ditemukan
                </span>
              </div>

              <div className="border border-[var(--color-border)] rounded-xl overflow-hidden bg-[var(--color-card)] shadow-xs">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-[var(--color-border)]/20 text-[var(--color-muted)] uppercase tracking-wider font-semibold border-b border-[var(--color-border)]">
                        <th className="py-2.5 px-3">No. Dokumen / Tgl</th>
                        <th className="py-2.5 px-3">Grup / Mandor</th>
                        <th className="py-2.5 px-3 text-center">Tenaga Kerja</th>
                        <th className="py-2.5 px-3 text-right">Total Biaya Upah</th>
                        <th className="py-2.5 px-3 text-right">Biaya / MD</th>
                        <th className="py-2.5 px-3 text-center">Status Pembayaran</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--color-border)]">
                      {groupPieAnalysis.batchList.length === 0 ? (
                        <tr>
                          <td colSpan={6} className="text-center py-8 text-[var(--color-muted)] italic">
                            Tidak ada dokumen batch upah yang cocok dengan filter yang dipilih.
                          </td>
                        </tr>
                      ) : (
                        groupPieAnalysis.batchList.map((b) => {
                          const unit = b.man_days > 0 ? Math.round(b.gross_incurred / b.man_days) : 0;
                          return (
                            <tr key={b.upah_kode} className="hover:bg-[var(--color-border)]/10">
                              <td className="py-2.5 px-3">
                                <div className="font-bold font-mono text-[var(--color-text)]">
                                  {b.upah_kode}
                                </div>
                                <div className="text-[11px] text-[var(--color-muted)]">
                                  {b.tanggal} ({b.tipe_upah})
                                </div>
                              </td>

                              <td className="py-2.5 px-3">
                                <div className="font-semibold text-[var(--color-text)]">
                                  {b.mandor_nama}
                                </div>
                                <div className="text-[10px] text-[var(--color-muted)]">
                                  {b.group_nama} ({b.group_kode})
                                </div>
                              </td>

                              <td className="py-2.5 px-3 text-center">
                                <span className="inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold bg-gray-100 dark:bg-gray-800 text-[var(--color-text)]">
                                  {b.worker_count} Orang • {b.man_days} MD
                                </span>
                              </td>

                              <td className="py-2.5 px-3 text-right font-bold text-blue-600 dark:text-blue-400">
                                {formatRupiah(b.gross_incurred)}
                              </td>

                              <td className="py-2.5 px-3 text-right font-bold text-purple-600 dark:text-purple-400">
                                {formatRupiah(unit)}
                              </td>

                              <td className="py-2.5 px-3 text-center">
                                <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                                  b.payment_status === 'Paid'
                                    ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                                    : 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                                }`}>
                                  {b.payment_status === 'Paid' ? 'Lunas' : 'Belum Lunas'}
                                </span>
                              </td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
