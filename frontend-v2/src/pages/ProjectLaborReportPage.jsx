import { formatRupiah } from '../utils/format';
import { useState, useEffect, useMemo, useCallback } from 'react';
// import { Card, Button } from '../components/ui';
import { Button } from '../components/ui'; // Card diarsipkan (unused)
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

const BULAN_OPTIONS = [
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

export default function ProjectLaborReportPage() {
  const now = new Date();
  const [selectedYear, setSelectedYear] = useState(now.getFullYear());
  const [selectedMonth, setSelectedMonth] = useState(now.getMonth() + 1);
  const [selectedProject, setSelectedProject] = useState('');
  const [workerSearch, setWorkerSearch] = useState('');
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const { toast } = useToast();

  const fetchReport = useCallback(async (year, month, proj) => {
    setLoading(true);
    try {
      const y = year || selectedYear;
      const m = month || selectedMonth;
      const p = proj !== undefined ? proj : selectedProject;

      const params = new URLSearchParams();
      params.append('year', y);
      params.append('month', m);
      if (p) params.append('cost_center', p);

      const res = await GET(`/payroll/reports/project-labor-analysis?${params.toString()}`);
      setReportData(res);
    } catch (err) {
      toast(err.message || 'Gagal memuat analisis tenaga kerja proyek', 'error');
    } finally {
      setLoading(false);
    }
  }, [selectedYear, selectedMonth, selectedProject, toast]);

  useEffect(() => {
    // ARCHIVED: fetchReport(selectedYear, selectedMonth, selectedProject);
    const timer = window.setTimeout(() => {
      fetchReport(selectedYear, selectedMonth, selectedProject);
    }, 0);
    return () => window.clearTimeout(timer);
  // ARCHIVED: }, [selectedYear, selectedMonth, selectedProject]);
  }, [selectedYear, selectedMonth, selectedProject, fetchReport]);

  const handleSetCurrentMonth = () => {
    const curY = now.getFullYear();
    const curM = now.getMonth() + 1;
    setSelectedYear(curY);
    setSelectedMonth(curM);
    fetchReport(curY, curM, selectedProject);
  };

  const handlePrint = () => {
    window.print();
  };

  const overall = reportData?.overall_kpi || {
    total_netto: 0,
    total_upah_pokok: 0,
    total_lembur: 0,
    total_tunjangan_lapangan: 0,
    total_potongan: 0,
    total_man_days: 0,
    total_lembur_jam: 0,
    cost_per_manday: 0,
    leakage_ratio_pct: 0,
    pct_pokok: 0,
    pct_lembur: 0,
    pct_tunjangan: 0
  };

  const projectsSummary = reportData?.projects_summary || [];
  // const workersMovement = reportData?.workers_movement || []; // ARCHIVED: moved inside useMemo
  const availableProjects = reportData?.available_projects || [];
  const periodLabel = reportData?.period?.month_label || `${selectedMonth} / ${selectedYear}`;

  // Filter pekerja berdasarkan input pencarian nama / keahlian
  const filteredWorkers = useMemo(() => {
    const list = reportData?.workers_movement || [];
    if (!workerSearch.trim()) return list;
    const q = workerSearch.toLowerCase();
    return list.filter(
      (w) =>
        w.tukang_nama.toLowerCase().includes(q) ||
        w.jabatan.toLowerCase().includes(q) ||
        w.group_nama.toLowerCase().includes(q)
    );
  // ARCHIVED: }, [workersMovement, workerSearch]);
  }, [reportData, workerSearch]);

  const years = [now.getFullYear() - 2, now.getFullYear() - 1, now.getFullYear(), now.getFullYear() + 1];

  return (
    <div className="h-full flex flex-col min-h-0 bg-[var(--color-bg)] text-[var(--color-text)]">
      {/* ── Top Header & Filter Bar ── */}
      <div className="p-4 md:p-6 pb-2 border-b border-[var(--color-border)] flex flex-col md:flex-row md:items-center justify-between gap-4 print:border-none print:p-0">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-2xl">🏗️</span>
            <h1 className="text-xl md:text-2xl font-bold tracking-tight">Analisis Upah & Tenaga Kerja Proyek</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
              Laporan Kontrol Proyek
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--color-muted)] mt-1">
            Pengawasan pergerakan hari kerja tukang, komponen pokok vs lembur vs tunjangan lapangan, dan rasio efisiensi.
          </p>
        </div>

        {/* Filter Controls */}
        <div className="flex flex-wrap items-center gap-2 print:hidden">
          {/* Project Selector */}
          <select
            value={selectedProject}
            onChange={(e) => setSelectedProject(e.target.value)}
            className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-lg text-sm font-medium px-3 py-1.5 shadow-sm outline-none cursor-pointer text-[var(--color-text)]"
          >
            <option value="">Semua Proyek (Konsolidasi)</option>
            {availableProjects.map((p) => (
              <option key={p.kode} value={p.kode}>
                {p.nama}
              </option>
            ))}
          </select>

          {/* Month / Year Selector */}
          <div className="flex items-center bg-[var(--color-card)] border border-[var(--color-border)] rounded-lg p-1 shadow-sm">
            <select
              value={selectedMonth}
              onChange={(e) => setSelectedMonth(Number(e.target.value))}
              className="bg-transparent text-sm font-medium px-2 py-1 outline-none cursor-pointer text-[var(--color-text)]"
            >
              {BULAN_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value} className="bg-[var(--color-card)] text-[var(--color-text)]">
                  {opt.label}
                </option>
              ))}
            </select>
            <span className="text-[var(--color-border)]">|</span>
            <select
              value={selectedYear}
              onChange={(e) => setSelectedYear(Number(e.target.value))}
              className="bg-transparent text-sm font-medium px-2 py-1 outline-none cursor-pointer text-[var(--color-text)]"
            >
              {years.map((y) => (
                <option key={y} value={y} className="bg-[var(--color-card)] text-[var(--color-text)]">
                  {y}
                </option>
              ))}
            </select>
          </div>

          <Button
            variant="secondary"
            size="sm"
            onClick={handleSetCurrentMonth}
            title="Kembali ke bulan berjalan"
          >
            Bulan Ini
          </Button>

          <Button
            variant="secondary"
            size="sm"
            onClick={() => fetchReport()}
            disabled={loading}
            title="Segarkan data laporan"
          >
            {loading ? 'Memuat...' : 'Muat Ulang'}
          </Button>

          <Button
            variant="primary"
            size="sm"
            onClick={handlePrint}
            title="Cetak format ringkasan"
          >
            🖨️ Cetak
          </Button>
        </div>
      </div>

      {/* ── Scrollable Body ── */}
      <div className="flex-1 min-h-0 overflow-y-auto p-4 md:p-6 space-y-6">
        {/* Printable Header Details */}
        <div className="hidden print:block mb-4 pb-2 border-b border-gray-300">
          <h2 className="text-lg font-bold">Laporan Analisis Biaya Tenaga Kerja Proyek — {periodLabel}</h2>
          <p className="text-xs text-gray-500">
            Proyek: {selectedProject ? (availableProjects.find(p => p.kode === selectedProject)?.nama || selectedProject) : 'Semua Proyek'} | Dicetak pada: {new Date().toLocaleString('id-ID')}
          </p>
        </div>

        {/* ── 4 Executive KPI Cards ── */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Card 1: Total Upah Bersih */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Total Upah Bersih Diserap
              </span>
              <span className="p-1.5 rounded-lg bg-emerald-50 text-emerald-600 dark:bg-emerald-950 dark:text-emerald-400 text-sm">
                💰
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-emerald-600 dark:text-emerald-400">
              {formatRupiah(overall.total_netto)}
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Potongan Kasbon:</span>
              <span className="font-semibold text-amber-600 dark:text-amber-400">
                {formatRupiah(overall.total_potongan)}
              </span>
            </div>
          </div>

          {/* Card 2: Total Hari Kerja (Man-Days) */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Total Hari Orang (Man-Days)
              </span>
              <span className="p-1.5 rounded-lg bg-blue-50 text-blue-600 dark:bg-blue-950 dark:text-blue-400 text-sm">
                👷
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-[var(--color-text)]">
              {overall.total_man_days} <span className="text-sm font-normal text-[var(--color-muted)]">Hari Kerja</span>
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Jam Lembur Lapangan:</span>
              <span className="font-semibold text-[var(--color-text)]">
                {overall.total_lembur_jam} Jam
              </span>
            </div>
          </div>

          {/* Card 3: Rata-Rata Biaya per Hari */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Biaya Rata-Rata Harian
              </span>
              <span className="p-1.5 rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400 text-sm">
                📊
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-[var(--color-text)]">
              {formatRupiah(overall.cost_per_manday)} <span className="text-xs font-normal text-[var(--color-muted)]">/ hari</span>
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Indikator Efisiensi:</span>
              <span className="font-semibold text-blue-600 dark:text-blue-400">
                Cost Per Man-Day
              </span>
            </div>
          </div>

          {/* Card 4: Rasio Biaya Tambahan (Leakage Ratio) */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Rasio Biaya Tambahan
              </span>
              <span className="p-1.5 rounded-lg bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-400 text-sm">
                ⚠️
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-[var(--color-text)]">
              {overall.leakage_ratio_pct}%
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between items-center">
              <span>Status Operasional:</span>
              <span
                className={`font-semibold px-2 py-0.5 rounded text-[11px] ${
                  overall.leakage_ratio_pct <= 15
                    ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                    : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                }`}
              >
                {overall.leakage_ratio_pct <= 15 ? '✓ Wajar (≤ 15%)' : 'Perlu Evaluasi (> 15%)'}
              </span>
            </div>
          </div>
        </div>

        {/* ── Komposisi 3 Pilar Biaya Tenaga Kerja (Visual Infografis + Angka Riil) ── */}
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm p-4 md:p-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-[var(--color-border)]">
            <div>
              <h2 className="text-base font-bold flex items-center gap-2">
                <span>📑</span> Komposisi Beban Upah Tukang ({periodLabel})
              </h2>
              <p className="text-xs text-[var(--color-muted)] mt-0.5">
                Pemisahan antara Biaya Terprediksi (Pokok & Lembur) dengan Biaya Tambahan Lapangan (Makan, BBM, dll).
              </p>
            </div>
            <div className="text-xs font-mono font-bold text-blue-600 dark:text-blue-400">
              Total Bruto: {formatRupiah(overall.total_upah_pokok + overall.total_lembur + overall.total_tunjangan_lapangan)}
            </div>
          </div>

          {/* Visual Stacked Bar */}
          <div className="mt-4">
            <div className="w-full bg-[var(--color-border)] h-4 rounded-lg overflow-hidden flex">
              <div
                className="bg-blue-600 hover:opacity-90 transition-all"
                style={{ width: `${overall.pct_pokok}%` }}
                title={`Upah Pokok: ${overall.pct_pokok}%`}
              />
              <div
                className="bg-amber-500 hover:opacity-90 transition-all"
                style={{ width: `${overall.pct_lembur}%` }}
                title={`Lembur: ${overall.pct_lembur}%`}
              />
              <div
                className="bg-purple-500 hover:opacity-90 transition-all"
                style={{ width: `${overall.pct_tunjangan}%` }}
                title={`Tunjangan Lapangan: ${overall.pct_tunjangan}%`}
              />
            </div>
          </div>

          {/* 3 Detail Cards (Angka Riil Dulu, Baru Persentase) */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-4">
            {/* 1. Upah Pokok */}
            <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]/40">
              <div className="flex items-center justify-between text-xs text-[var(--color-muted)]">
                <span className="flex items-center gap-1.5 font-semibold text-[var(--color-text)]">
                  <span className="w-2.5 h-2.5 rounded-full bg-blue-600 inline-block" />
                  1. Upah Pokok (Harian)
                </span>
                <span className="font-bold">{overall.pct_pokok}%</span>
              </div>
              <div className="text-lg font-bold font-mono mt-1 text-[var(--color-text)]">
                {formatRupiah(overall.total_upah_pokok)}
              </div>
              <p className="text-[11px] text-[var(--color-muted)] mt-1">
                Komponen upah kerja dasar yang telah disepakati per hari kerja.
              </p>
            </div>

            {/* 2. Lembur */}
            <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]/40">
              <div className="flex items-center justify-between text-xs text-[var(--color-muted)]">
                <span className="flex items-center gap-1.5 font-semibold text-[var(--color-text)]">
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" />
                  2. Lemburan Jam Tambahan
                </span>
                <span className="font-bold">{overall.pct_lembur}%</span>
              </div>
              <div className="text-lg font-bold font-mono mt-1 text-[var(--color-text)]">
                {formatRupiah(overall.total_lembur)}
              </div>
              <p className="text-[11px] text-[var(--color-muted)] mt-1">
                Akumulasi {overall.total_lembur_jam} jam kerja di luar jam kerja reguler.
              </p>
            </div>

            {/* 3. Tunjangan Lapangan */}
            <div className="p-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]/40">
              <div className="flex items-center justify-between text-xs text-[var(--color-muted)]">
                <span className="flex items-center gap-1.5 font-semibold text-[var(--color-text)]">
                  <span className="w-2.5 h-2.5 rounded-full bg-purple-500 inline-block" />
                  3. Tunjangan & Biaya Lapangan
                </span>
                <span className="font-bold">{overall.pct_tunjangan}%</span>
              </div>
              <div className="text-lg font-bold font-mono mt-1 text-purple-600 dark:text-purple-400">
                {formatRupiah(overall.total_tunjangan_lapangan)}
              </div>
              <div className="text-[11px] text-[var(--color-muted)] mt-1 flex flex-wrap gap-2">
                <span>Transport/BBM: {formatRupiah(overall.total_uang_transport)}</span>
                <span>•</span>
                <span>Lain-lain: {formatRupiah(overall.total_uang_lain)}</span>
              </div>
            </div>
          </div>
        </div>

        {/* ── Tabel Ringkasan Proyek ── */}
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm overflow-hidden">
          <div className="p-4 border-b border-[var(--color-border)] flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold flex items-center gap-2">
                <span>🏢</span> Akumulasi Penyerapan Biaya Tenaga Kerja Per Proyek
              </h3>
              <p className="text-xs text-[var(--color-muted)] mt-0.5">
                Perbandingan alokasi biaya tenaga kerja antar proyek.
              </p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
              {projectsSummary.length} Proyek Terdata
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase tracking-wider border-b border-[var(--color-border)]">
                  <th className="py-3 px-4 font-semibold">Proyek / Cost Center</th>
                  <th className="py-3 px-4 font-semibold text-center">Tukang</th>
                  <th className="py-3 px-4 font-semibold text-center">Man-Days</th>
                  <th className="py-3 px-4 font-semibold text-right">Upah Pokok</th>
                  <th className="py-3 px-4 font-semibold text-right">Lembur</th>
                  <th className="py-3 px-4 font-semibold text-right">Tunjangan</th>
                  <th className="py-3 px-4 font-semibold text-right">Potongan</th>
                  <th className="py-3 px-4 font-semibold text-right font-bold text-[var(--color-text)]">Total Bersih</th>
                  <th className="py-3 px-4 font-semibold text-right">Biaya/Hari</th>
                  <th className="py-3 px-4 font-semibold text-center">Rasio Tunjangan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {projectsSummary.length === 0 ? (
                  <tr>
                    <td colSpan="10" className="py-8 text-center text-xs text-[var(--color-muted)]">
                      Tidak ada transaksi upah pada periode terpilih.
                    </td>
                  </tr>
                ) : (
                  projectsSummary.map((p) => (
                    <tr
                      key={p.cost_center_kode}
                      className="hover:bg-[var(--color-bg)]/60 transition-colors"
                    >
                      <td className="py-3 px-4 font-semibold">
                        <div>{p.cost_center_nama}</div>
                        <div className="text-[11px] font-mono text-[var(--color-muted)]">
                          {p.cost_center_kode} ({p.doc_count} Dokumen)
                        </div>
                      </td>
                      <td className="py-3 px-4 text-center">{p.worker_count} Orang</td>
                      <td className="py-3 px-4 text-center font-mono">{p.man_days} Hari</td>
                      <td className="py-3 px-4 text-right font-mono">{formatRupiah(p.upah_pokok)}</td>
                      <td className="py-3 px-4 text-right font-mono">{formatRupiah(p.lembur)}</td>
                      <td className="py-3 px-4 text-right font-mono text-purple-600 dark:text-purple-400">
                        {formatRupiah(p.tunjangan_lapangan)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono text-amber-600">
                        {formatRupiah(p.potongan)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono font-bold text-emerald-600 dark:text-emerald-400">
                        {formatRupiah(p.total_netto)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono">
                        {formatRupiah(p.cost_per_manday)}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <span
                          className={`inline-block px-2 py-0.5 rounded text-[11px] font-bold ${
                            p.leakage_ratio_pct <= 15
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                          }`}
                        >
                          {p.leakage_ratio_pct}%
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* ── Tabel Pergerakan Tenaga Kerja / Tukang ── */}
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm overflow-hidden">
          <div className="p-4 border-b border-[var(--color-border)] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold flex items-center gap-2">
                <span>👷</span> Rincian Pergerakan Tenaga Kerja / Tukang ({filteredWorkers.length} Orang)
              </h3>
              <p className="text-xs text-[var(--color-muted)] mt-0.5">
                Daftar absensi hari kerja, jam lembur, tunjangan, dan upah bersih yang diterima masing-masing tukang.
              </p>
            </div>

            {/* Quick search input */}
            <div className="print:hidden">
              <input
                type="text"
                placeholder="Cari nama tukang / jabatan..."
                value={workerSearch}
                onChange={(e) => setWorkerSearch(e.target.value)}
                className="w-full sm:w-64 px-3 py-1.5 text-xs bg-[var(--color-bg)] border border-[var(--color-border)] rounded-lg outline-none focus:ring-1 focus:ring-blue-500 text-[var(--color-text)]"
              />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase tracking-wider border-b border-[var(--color-border)]">
                  <th className="py-3 px-4 font-semibold">Nama Tukang / Pekerja</th>
                  <th className="py-3 px-4 font-semibold">Keahlian / Jabatan</th>
                  <th className="py-3 px-4 font-semibold">Grup / Mandor</th>
                  <th className="py-3 px-4 font-semibold text-center">Hari Kerja</th>
                  <th className="py-3 px-4 font-semibold text-center">Lembur</th>
                  <th className="py-3 px-4 font-semibold text-right">Upah Pokok</th>
                  <th className="py-3 px-4 font-semibold text-right">Lembur</th>
                  <th className="py-3 px-4 font-semibold text-right">Tunjangan</th>
                  <th className="py-3 px-4 font-semibold text-right">Potongan</th>
                  <th className="py-3 px-4 font-semibold text-right font-bold text-[var(--color-text)]">Total Bersih</th>
                  <th className="py-3 px-4 font-semibold text-right">Tarif Efektif/Hari</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {filteredWorkers.length === 0 ? (
                  <tr>
                    <td colSpan="11" className="py-8 text-center text-xs text-[var(--color-muted)]">
                      Tidak ada data tukang yang sesuai dengan kriteria filter.
                    </td>
                  </tr>
                ) : (
                  filteredWorkers.map((w, idx) => (
                    <tr
                      key={idx}
                      className="hover:bg-[var(--color-bg)]/60 transition-colors"
                    >
                      <td className="py-3 px-4 font-bold text-[var(--color-text)]">
                        <div>{w.tukang_nama}</div>
                        <div className="text-[11px] font-normal text-[var(--color-muted)]">
                          {w.cc_nama} ({w.doc_count} Minggu Aktif)
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-block px-2 py-0.5 rounded text-xs font-semibold ${
                            w.jabatan.toLowerCase().includes('mandor')
                              ? 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300'
                              : w.jabatan.toLowerCase().includes('batu')
                              ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                              : w.jabatan.toLowerCase().includes('cat')
                              ? 'bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300'
                              : 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300'
                          }`}
                        >
                          {w.jabatan}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-xs text-[var(--color-muted)]">
                        {w.group_nama}
                      </td>
                      <td className="py-3 px-4 text-center font-mono font-semibold">
                        {w.man_days} Hari
                      </td>
                      <td className="py-3 px-4 text-center font-mono text-xs">
                        {w.lembur_jam > 0 ? `${w.lembur_jam} Jam` : '—'}
                      </td>
                      <td className="py-3 px-4 text-right font-mono">
                        {formatRupiah(w.upah_pokok)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono">
                        {formatRupiah(w.lembur)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono text-purple-600 dark:text-purple-400">
                        {formatRupiah(w.tunjangan_lapangan)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono text-amber-600">
                        {formatRupiah(w.potongan_total)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono font-bold text-emerald-600 dark:text-emerald-400">
                        {formatRupiah(w.total_netto)}
                      </td>
                      <td className="py-3 px-4 text-right font-mono text-xs text-[var(--color-muted)]">
                        {formatRupiah(w.rate_per_day)}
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
  );
}
