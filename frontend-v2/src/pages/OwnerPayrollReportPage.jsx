import { formatRupiah } from '../utils/format';
import { useState, useEffect, useCallback } from 'react';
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

export default function OwnerPayrollReportPage() {
  const now = new Date();
  const [selectedYear, setSelectedYear] = useState(now.getFullYear());
  const [selectedMonth, setSelectedMonth] = useState(now.getMonth() + 1);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);
  const { toast } = useToast();

  const fetchReport = useCallback(async (year, month) => {
    setLoading(true);
    try {
      const y = year || selectedYear;
      const m = month || selectedMonth;
      const res = await GET(`/payroll/reports/owner-summary?year=${y}&month=${m}`);
      setReportData(res);
    } catch (err) {
      toast(err.message || 'Gagal memuat ringkasan upah & gaji', 'error');
    } finally {
      setLoading(false);
    }
  }, [selectedYear, selectedMonth, toast]);

  useEffect(() => {
    // ARCHIVED: fetchReport(selectedYear, selectedMonth);
    const timer = window.setTimeout(() => {
      fetchReport(selectedYear, selectedMonth);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [selectedYear, selectedMonth, fetchReport]);

  const handleSetCurrentMonth = () => {
    const curY = now.getFullYear();
    const curM = now.getMonth() + 1;
    setSelectedYear(curY);
    setSelectedMonth(curM);
    fetchReport(curY, curM);
  };

  const handlePrint = () => {
    window.print();
  };

  const summary = reportData?.summary || {
    total_upah_tukang: 0,
    total_gaji_mingguan: 0,
    total_gaji_kantor: 0,
    total_beban: 0,
    total_dibayar: 0,
    total_sisa: 0,
    persen_lunas: 100,
    rasio_lapangan_persen: 0
  };

  const weeklyMatrix = reportData?.weekly_matrix || [];
  const projectBreakdown = reportData?.project_breakdown || [];
  const monthlyTrend = reportData?.monthly_trend || [];
  const periodLabel = reportData?.period?.month_label || `${selectedMonth} / ${selectedYear}`;

  // Tahun list (misal: 3 tahun ke belakang s.d. tahun ini)
  const years = [now.getFullYear() - 2, now.getFullYear() - 1, now.getFullYear(), now.getFullYear() + 1];

  return (
    <div className="h-full flex flex-col min-h-0 bg-[var(--color-bg)] text-[var(--color-text)]">
      {/* ── Top Header & Executive Filters ── */}
      <div className="p-4 md:p-6 pb-2 border-b border-[var(--color-border)] flex flex-col md:flex-row md:items-center justify-between gap-4 print:border-none print:p-0">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-2xl">💼</span>
            <h1 className="text-xl md:text-2xl font-bold tracking-tight">Ringkasan Beban Upah & Gaji</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
              Laporan Eksekutif
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--color-muted)] mt-1">
            Pemantauan pergerakan beban tenaga kerja lapangan, staf mingguan, gaji bulanan, dan realisasi kas.
          </p>
        </div>

        {/* Filter Controls */}
        <div className="flex flex-wrap items-center gap-2 print:hidden">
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
          <h2 className="text-lg font-bold">Laporan Beban Upah & Gaji — {periodLabel}</h2>
          <p className="text-xs text-gray-500">Dicetak pada: {new Date().toLocaleString('id-ID')}</p>
        </div>

        {/* ── 4 KPI Executive Cards ── */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Card 1: Total Beban */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm relative overflow-hidden">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Total Beban Bulan Ini
              </span>
              <span className="p-1.5 rounded-lg bg-blue-50 text-blue-600 dark:bg-blue-950 dark:text-blue-400 text-sm">
                📊
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-blue-600 dark:text-blue-400">
              {formatRupiah(summary.total_beban)}
            </div>
            <div className="flex items-center justify-between text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)]">
              <span>Realisasi Kas:</span>
              <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                {formatRupiah(summary.total_dibayar)} ({summary.persen_lunas}%)
              </span>
            </div>
          </div>

          {/* Card 2: Upah Tukang Proyek */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Upah Tukang Proyek
              </span>
              <span className="p-1.5 rounded-lg bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-400 text-sm">
                👷
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-[var(--color-text)]">
              {formatRupiah(summary.total_upah_tukang)}
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Porsi Tenaga Kerja:</span>
              <span className="font-semibold text-[var(--color-text)]">
                {summary.total_beban > 0
                  ? ((summary.total_upah_tukang / summary.total_beban) * 100).toFixed(1) + '%'
                  : '0%'}
              </span>
            </div>
          </div>

          {/* Card 3: Gaji Mingguan */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Gaji Mingguan Staf
              </span>
              <span className="p-1.5 rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400 text-sm">
                💵
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-[var(--color-text)]">
              {formatRupiah(summary.total_gaji_mingguan)}
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Insentif & Operasional:</span>
              <span className="font-semibold text-[var(--color-text)]">
                {summary.total_beban > 0
                  ? ((summary.total_gaji_mingguan / summary.total_beban) * 100).toFixed(1) + '%'
                  : '0%'}
              </span>
            </div>
          </div>

          {/* Card 4: Gaji Bulanan Kantor */}
          <div className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--color-muted)]">
                Gaji Bulanan Kantor
              </span>
              <span className="p-1.5 rounded-lg bg-purple-50 text-purple-600 dark:bg-purple-950 dark:text-purple-400 text-sm">
                👨‍💼
              </span>
            </div>
            <div className="text-xl md:text-2xl font-black mt-2 tracking-tight text-[var(--color-text)]">
              {formatRupiah(summary.total_gaji_kantor)}
            </div>
            <div className="text-xs mt-3 pt-2 border-t border-[var(--color-border)] text-[var(--color-muted)] flex justify-between">
              <span>Sisa Hutang Kas:</span>
              <span className={`font-semibold ${summary.total_sisa > 0 ? 'text-amber-600' : 'text-emerald-600'}`}>
                {formatRupiah(summary.total_sisa)}
              </span>
            </div>
          </div>
        </div>

        {/* ── Core Table: Matriks Pergerakan 5 Minggu ── */}
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm overflow-hidden">
          <div className="p-4 border-b border-[var(--color-border)] flex items-center justify-between bg-[var(--color-card)]">
            <div>
              <h2 className="text-base font-bold flex items-center gap-2">
                <span>🗓️</span> Pergerakan Beban Mingguan ({periodLabel})
              </h2>
              <p className="text-xs text-[var(--color-muted)] mt-0.5">
                Rincian arus pengeluaran tenaga kerja dan staf per siklus minggu kalender.
              </p>
            </div>
            <div className="text-xs text-[var(--color-muted)] hidden sm:block">
              Unit Satuan: Rupiah (IDR)
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="bg-[var(--color-bg)] text-[var(--color-muted)] text-xs uppercase tracking-wider border-b border-[var(--color-border)]">
                  <th className="py-3 px-4 font-semibold">Siklus Minggu</th>
                  <th className="py-3 px-4 font-semibold text-right">Upah Tukang</th>
                  <th className="py-3 px-4 font-semibold text-right">Gaji Mingguan</th>
                  <th className="py-3 px-4 font-semibold text-right">Gaji Kantor</th>
                  <th className="py-3 px-4 font-semibold text-right font-bold text-[var(--color-text)]">Total Beban</th>
                  <th className="py-3 px-4 font-semibold text-right text-emerald-600 dark:text-emerald-400">Kas Terbayar</th>
                  <th className="py-3 px-4 font-semibold text-right">Sisa Kewajiban</th>
                  <th className="py-3 px-4 font-semibold text-center">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {weeklyMatrix.map((row) => (
                  <tr
                    key={row.minggu_ke}
                    className={`hover:bg-[var(--color-bg)]/60 transition-colors ${
                      row.is_active ? '' : 'opacity-60 bg-[var(--color-bg)]/20'
                    }`}
                  >
                    <td className="py-3.5 px-4 font-medium">
                      <div className="font-semibold text-[var(--color-text)]">{row.label}</div>
                      <div className="text-[11px] text-[var(--color-muted)]">
                        {row.start_date} s.d. {row.end_date}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono">
                      {formatRupiah(row.upah_netto)}
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono">
                      {formatRupiah(row.gaji_mingguan_netto)}
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono">
                      {formatRupiah(row.gaji_kantor_netto)}
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono font-bold text-blue-600 dark:text-blue-400">
                      {formatRupiah(row.total_beban)}
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                      {formatRupiah(row.total_dibayar)}
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono">
                      {row.sisa_kewajiban > 0 ? (
                        <span className="font-semibold text-amber-600 dark:text-amber-400">
                          {formatRupiah(row.sisa_kewajiban)}
                        </span>
                      ) : (
                        <span className="text-[var(--color-muted)]">Rp 0</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-center">
                      {!row.is_active ? (
                        <span className="inline-block px-2 py-0.5 rounded text-[11px] font-medium bg-gray-100 text-gray-500 dark:bg-gray-800 dark:text-gray-400">
                          Tidak Ada Aktivitas
                        </span>
                      ) : row.status_lunas ? (
                        <span className="inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                          ✓ Lunas
                        </span>
                      ) : (
                        <span className="inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
                          Sebagian
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="bg-[var(--color-bg)] font-bold border-t-2 border-[var(--color-border)] text-sm">
                  <td className="py-3.5 px-4 font-black">TOTAL AKUMULASI BULAN INI</td>
                  <td className="py-3.5 px-4 text-right font-mono font-black">
                    {formatRupiah(summary.total_upah_tukang)}
                  </td>
                  <td className="py-3.5 px-4 text-right font-mono font-black">
                    {formatRupiah(summary.total_gaji_mingguan)}
                  </td>
                  <td className="py-3.5 px-4 text-right font-mono font-black">
                    {formatRupiah(summary.total_gaji_kantor)}
                  </td>
                  <td className="py-3.5 px-4 text-right font-mono font-black text-blue-600 dark:text-blue-400">
                    {formatRupiah(summary.total_beban)}
                  </td>
                  <td className="py-3.5 px-4 text-right font-mono font-black text-emerald-600 dark:text-emerald-400">
                    {formatRupiah(summary.total_dibayar)}
                  </td>
                  <td className="py-3.5 px-4 text-right font-mono font-black">
                    {summary.total_sisa > 0 ? (
                      <span className="text-amber-600">{formatRupiah(summary.total_sisa)}</span>
                    ) : (
                      <span className="text-emerald-600">Rp 0</span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 text-center">
                    <span className="text-xs font-semibold text-emerald-600">
                      {summary.persen_lunas}% Terbayar
                    </span>
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>

        {/* ── Dua Kolom Pendukung: Breakdown Proyek & Tren 6 Bulan ── */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Kolom 1: Alokasi Upah Tukang Per Proyek */}
          <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm p-4 flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--color-border)]">
              <div>
                <h3 className="text-sm font-bold flex items-center gap-2">
                  <span>🏗️</span> Alokasi Upah Per Proyek / Lokasi
                </h3>
                <p className="text-xs text-[var(--color-muted)] mt-0.5">
                  Distribusi penyerapan upah tukang berdasarkan Cost Center.
                </p>
              </div>
              <span className="text-xs font-semibold px-2 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
                {projectBreakdown.length} Proyek Aktif
              </span>
            </div>

            <div className="mt-3 flex-1 overflow-y-auto max-h-[320px]">
              {projectBreakdown.length === 0 ? (
                <div className="text-center py-8 text-xs text-[var(--color-muted)]">
                  Tidak ada transaksi upah lapangan pada periode ini.
                </div>
              ) : (
                <div className="space-y-3">
                  {projectBreakdown.map((item, idx) => (
                    <div key={idx} className="p-2.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)]/40">
                      <div className="flex items-center justify-between text-xs">
                        <div className="font-semibold text-[var(--color-text)]">
                          {item.cost_center_nama}
                        </div>
                        <div className="font-mono font-bold text-blue-600 dark:text-blue-400">
                          {formatRupiah(item.total_upah)}
                        </div>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-[var(--color-muted)] mt-1">
                        <span>{item.doc_count} Dokumen Upah</span>
                        <span>{item.persentase}% dari total upah</span>
                      </div>
                      {/* Mini visual bar */}
                      <div className="w-full bg-[var(--color-border)] h-1.5 rounded-full mt-1.5 overflow-hidden">
                        <div
                          className="bg-blue-600 dark:bg-blue-400 h-full rounded-full transition-all"
                          style={{ width: `${Math.min(item.persentase, 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Kolom 2: Tren Historis 6 Bulan Terakhir */}
          <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-card)] shadow-sm p-4 flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--color-border)]">
              <div>
                <h3 className="text-sm font-bold flex items-center gap-2">
                  <span>📈</span> Tren Beban 6 Bulan Terakhir
                </h3>
                <p className="text-xs text-[var(--color-muted)] mt-0.5">
                  Perbandingan fluktuasi total beban payroll dari waktu ke waktu.
                </p>
              </div>
              <span className="text-xs text-[var(--color-muted)]">Historis</span>
            </div>

            <div className="mt-3 flex-1 overflow-y-auto max-h-[320px] space-y-2.5">
              {monthlyTrend.map((m, idx) => {
                const maxVal = Math.max(...monthlyTrend.map((t) => t.total), 1);
                const pct = ((m.total / maxVal) * 100).toFixed(0);
                const isSelected = m.period === `${selectedYear}-${String(selectedMonth).padStart(2, '0')}`;

                return (
                  <div
                    key={idx}
                    className={`p-2.5 rounded-lg border transition-all ${
                      isSelected
                        ? 'border-blue-500 bg-blue-50/30 dark:bg-blue-950/20'
                        : 'border-[var(--color-border)] bg-[var(--color-bg)]/30'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className={`font-semibold ${isSelected ? 'text-blue-600 dark:text-blue-400' : ''}`}>
                        {m.label} {isSelected && '(Dipilih)'}
                      </span>
                      <span className="font-mono font-bold text-[var(--color-text)]">
                        {formatRupiah(m.total)}
                      </span>
                    </div>

                    <div className="flex items-center gap-3 text-[11px] text-[var(--color-muted)] mt-1">
                      <span>Upah: {formatRupiah(m.upah)}</span>
                      <span>•</span>
                      <span>Gaji Mingguan: {formatRupiah(m.gaji_mingguan)}</span>
                      <span>•</span>
                      <span>Gaji Kantor: {formatRupiah(m.gaji_kantor)}</span>
                    </div>

                    <div className="w-full bg-[var(--color-border)] h-1.5 rounded-full mt-2 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all ${
                          isSelected ? 'bg-blue-600 dark:bg-blue-400' : 'bg-gray-400 dark:bg-gray-600'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
