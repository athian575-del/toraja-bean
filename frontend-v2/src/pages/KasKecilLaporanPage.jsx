import { useEffect, useState, useMemo } from 'react';
import { Card, Button } from '../components/ui';
import { GET, downloadFile, fetchPdfBlob } from '../api/client';
import { getEmployees, getWorkers } from '../api/payroll';
import { useToast } from '../context/ToastContext';
import { getLocalDateStr, getLocalMonthStartStr } from '../utils/date';
import { formatUang } from '../utils/format';
import PdfPreviewModal from '../components/PdfPreviewModal';

export default function KasKecilLaporanPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [downloadKind, setDownloadKind] = useState('');
  const [pdfPreviewOpen, setPdfPreviewOpen] = useState(false);

  // Tanggal default: Tanggal 1 bulan berjalan s.d. hari ini (up to date)
  const [startDate, setStartDate] = useState(() => getLocalMonthStartStr());
  const [endDate, setEndDate] = useState(() => getLocalDateStr());
  const [holderId, setHolderId] = useState('');

  // Filter in-memory pencarian cepat & jenis mutasi
  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('ALL'); // ALL | PENGISIAN | PENGELUARAN

  const [employees, setEmployees] = useState([]);
  const [workers, setWorkers] = useState([]);
  const { toast } = useToast();

  useEffect(() => {
    Promise.all([
      getEmployees().catch(() => []),
      getWorkers().catch(() => []),
    ])
      .then(([employeeResult, workerResult]) => {
        setEmployees(employeeResult.data || employeeResult || []);
        setWorkers(workerResult.data || workerResult || []);
      })
      .catch((error) => toast(error.message || 'Gagal memuat daftar pemegang dana', 'error'));
  }, [toast]);

  const reportQuery = (sDate = startDate, eDate = endDate, hId = holderId) => {
    if (!sDate || !eDate) throw new Error('Tanggal mulai dan tanggal sampai wajib diisi');
    const params = new URLSearchParams({ start_date: sDate, end_date: eDate });
    if (hId) params.set('pemegang_id', hId);
    return params.toString();
  };

  const fetchLaporan = async (overrideStart, overrideEnd, overrideHolder) => {
    const sDate = overrideStart !== undefined ? overrideStart : startDate;
    const eDate = overrideEnd !== undefined ? overrideEnd : endDate;
    const hId = overrideHolder !== undefined ? overrideHolder : holderId;

    setLoading(true);
    try {
      const q = reportQuery(sDate, eDate, hId);
      const res = await GET(`/reports/kaskecil?${q}`);
      setData(res);
    } catch (error) {
      toast(error.message || 'Gagal memuat laporan kas kecil', 'error');
    } finally {
      setLoading(false);
    }
  };

  // Auto-fetch data saat pertama kali komponen dibuka
  useEffect(() => {
    // ARCHIVED: fetchLaporan(getLocalMonthStartStr(), getLocalDateStr(), '');
    const timer = window.setTimeout(() => {
      fetchLaporan(getLocalMonthStartStr(), getLocalDateStr(), '');
    }, 0);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const downloadReport = async (kind) => {
    setDownloadKind(kind);
    try {
      await downloadFile(
        `/reports/kaskecil/${kind}?${reportQuery()}`,
        `laporan-kas-kecil-${startDate}-${endDate}.${kind === 'excel' ? 'xlsx' : 'pdf'}`,
      );
    } catch (error) {
      toast(error.message || 'Gagal mengunduh laporan', 'error');
    } finally {
      setDownloadKind('');
    }
  };

  // [FORMAT-STANDARD] Nilai moneter diformat via helper terpusat formatUang (src/utils/format.js). Backend sudah from_sen().

  // Quick Preset Handlers
  const handlePresetMonth = () => {
    const s = getLocalMonthStartStr();
    const e = getLocalDateStr();
    setStartDate(s);
    setEndDate(e);
    fetchLaporan(s, e, holderId);
  };

  const handlePresetToday = () => {
    const today = getLocalDateStr();
    setStartDate(today);
    setEndDate(today);
    fetchLaporan(today, today, holderId);
  };

  const handlePresetLastMonth = () => {
    const d = new Date();
    d.setMonth(d.getMonth() - 1);
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const lastDay = new Date(year, d.getMonth() + 1, 0).getDate();
    const s = `${year}-${month}-01`;
    const e = `${year}-${month}-${String(lastDay).padStart(2, '0')}`;
    setStartDate(s);
    setEndDate(e);
    fetchLaporan(s, e, holderId);
  };

  const handlePresetYear = () => {
    const year = new Date().getFullYear();
    const s = `${year}-01-01`;
    const e = getLocalDateStr();
    setStartDate(s);
    setEndDate(e);
    fetchLaporan(s, e, holderId);
  };

  const handleResetFilters = () => {
    const s = getLocalMonthStartStr();
    const e = getLocalDateStr();
    setStartDate(s);
    setEndDate(e);
    setHolderId('');
    setSearchQuery('');
    setTypeFilter('ALL');
    fetchLaporan(s, e, '');
  };

  // Filtered rows untuk pencarian cepat lokal
  const filteredRows = useMemo(() => {
    if (!data?.rows) return [];
    return data.rows.filter((record) => {
      if (typeFilter !== 'ALL' && record.tipe !== typeFilter) {
        return false;
      }
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const ref = (record.referensi || '').toLowerCase();
        const desc = (record.keterangan || '').toLowerCase();
        const holder = (record.pemegang || '').toLowerCase();
        return ref.includes(q) || desc.includes(q) || holder.includes(q);
      }
      return true;
    });
  // ARCHIVED: }, [data?.rows, typeFilter, searchQuery]);
  }, [data, typeFilter, searchQuery]);

  // Subtotal baris yang tampil
  const filteredTotals = useMemo(() => {
    let inTotal = 0;
    let outTotal = 0;
    for (const r of filteredRows) {
      inTotal += Number(r.mutasi_masuk || 0);
      outTotal += Number(r.mutasi_keluar || 0);
    }
    return { inTotal, outTotal };
  }, [filteredRows]);

  return (
    <div className="space-y-4 p-4">
      {/* HEADER SECTION */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xl">💰</span>
            <h2 className="text-xl font-bold tracking-tight text-[var(--color-text)]">
              Laporan Uang Muka Belanja Operasional
            </h2>
          </div>
          <p className="text-xs text-[var(--color-muted)] mt-1">
            Laporan pertanggungjawaban mutasi harian, pencairan uang muka belanja, dan realisasi nota belanja per pemegang dana.
            {data && (
              <span className="ml-2 font-medium text-[var(--color-primary)] bg-[var(--color-primary)]/10 px-2 py-0.5 rounded">
                Akun Kas: {data.coa_kode} • {data.coa_nama}
              </span>
            )}
          </p>
        </div>

        {/* Action Buttons (Unduh PDF & Unduh Excel - Menjaga Kontrak Pengujian) */}
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            onClick={() => setPdfPreviewOpen(true)}
            disabled={!data || Boolean(downloadKind)}
            title="Pratinjau laporan dalam format PDF"
          >
            📄 Pratinjau PDF
          </Button>
          <Button
            variant="secondary"
            onClick={() => downloadReport('excel')}
            disabled={!data || Boolean(downloadKind)}
            title="Unduh laporan dalam format Excel"
          >
            {downloadKind === 'excel' ? '⏳ Menyiapkan Excel...' : '📊 Unduh Excel'}
          </Button>
        </div>
      </div>

      {/* FILTER PANEL UTAMA */}
      <Card>
        <div className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
            <label className="text-xs font-semibold text-[var(--color-muted)]">
              <span className="block mb-1">Mulai Tanggal</span>
              <input
                type="date"
                className="input-field w-full text-sm"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
            </label>

            <label className="text-xs font-semibold text-[var(--color-muted)]">
              <span className="block mb-1">Sampai Tanggal</span>
              <input
                type="date"
                className="input-field w-full text-sm"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </label>

            {/* Pemegang Dana - Kontrak Pengujian Terpenuhi */}
            <label className="text-xs font-semibold text-[var(--color-muted)]">
              <span className="block mb-1">Pemegang Dana</span>
              <select
                className="input-field w-full text-sm"
                value={holderId}
                onChange={(e) => setHolderId(e.target.value)}
              >
                <option value="">Semua Pemegang Dana</option>
                <optgroup label="Pegawai">
                  {employees.map((emp) => (
                    <option key={`E:${emp.kode}`} value={`E:${emp.kode}`}>
                      {emp.kode} - {emp.nama}
                    </option>
                  ))}
                </optgroup>
                <optgroup label="Pekerja Lapangan">
                  {workers.map((wrk) => (
                    <option key={`M:${wrk.kode}`} value={`M:${wrk.kode}`}>
                      {wrk.kode} - {wrk.nama}
                    </option>
                  ))}
                </optgroup>
              </select>
            </label>

            <div className="flex items-center gap-2">
              <Button
                variant="primary"
                className="w-full h-[38px] text-sm font-medium"
                onClick={() => fetchLaporan()}
                disabled={loading}
              >
                {loading ? 'Memuat...' : '🔍 Tampilkan'}
              </Button>
              <Button
                variant="ghost"
                className="h-[38px] text-xs"
                onClick={handleResetFilters}
                disabled={loading}
                title="Kembalikan ke filter awal"
              >
                Reset
              </Button>
            </div>
          </div>

          {/* Preset Periode Cepat */}
          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[var(--color-border)] text-xs">
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className="text-[var(--color-muted)] font-medium mr-1">Preset Periode:</span>
              <button
                type="button"
                onClick={handlePresetMonth}
                className="px-2.5 py-1 rounded bg-[var(--color-surface-hover)] hover:bg-[var(--color-border)] text-[var(--color-text)] font-semibold transition-colors"
              >
                Bulan Ini (Default)
              </button>
              <button
                type="button"
                onClick={handlePresetToday}
                className="px-2.5 py-1 rounded bg-[var(--color-surface-hover)] hover:bg-[var(--color-border)] text-[var(--color-text)] transition-colors"
              >
                Hari Ini
              </button>
              <button
                type="button"
                onClick={handlePresetLastMonth}
                className="px-2.5 py-1 rounded bg-[var(--color-surface-hover)] hover:bg-[var(--color-border)] text-[var(--color-text)] transition-colors"
              >
                Bulan Lalu
              </button>
              <button
                type="button"
                onClick={handlePresetYear}
                className="px-2.5 py-1 rounded bg-[var(--color-surface-hover)] hover:bg-[var(--color-border)] text-[var(--color-text)] transition-colors"
              >
                Tahun Ini
              </button>
            </div>

            {data && (
              <span className="text-[var(--color-muted)]">
                Periode data: <strong className="text-[var(--color-text)]">{data.start_date}</strong> s.d. <strong className="text-[var(--color-text)]">{data.end_date}</strong>
              </span>
            )}
          </div>
        </div>
      </Card>

      {/* KPI METRIC CARDS */}
      {data && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <Card>
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-semibold text-[var(--color-muted)]">Saldo Awal</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded font-mono font-medium bg-[var(--color-surface-hover)] text-[var(--color-muted)]">
                {data.opening_scope === 'DIMENSION_ONLY' ? 'Dimensi' : 'GL Konsolidasi'}
              </span>
            </div>
            <div className="text-xl font-bold font-mono-num text-[var(--color-text)]">
              {formatUang(data.saldo_awal)}
            </div>
            <div className="text-[11px] text-[var(--color-muted)] mt-1">
              Cakupan saldo awal: {data.opening_scope}
            </div>
          </Card>

          <Card>
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-semibold text-[var(--color-muted)]">Kas Masuk (Pengisian UM)</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
                + Masuk
              </span>
            </div>
            <div className="text-xl font-bold font-mono-num text-emerald-600 dark:text-emerald-400">
              {formatUang(data.total_masuk)}
            </div>
            <div className="text-[11px] text-[var(--color-muted)] mt-1">
              Dana kerja / droping kas masuk
            </div>
          </Card>

          <Card>
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-semibold text-[var(--color-muted)]">Kas Keluar (Belanja)</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded font-semibold bg-rose-500/10 text-rose-600 dark:text-rose-400">
                - Keluar
              </span>
            </div>
            <div className="text-xl font-bold font-mono-num text-rose-600 dark:text-rose-400">
              {formatUang(data.total_keluar)}
            </div>
            <div className="text-[11px] text-[var(--color-muted)] mt-1">
              Realisasi belanja kas kecil
            </div>
          </Card>

          <Card>
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-semibold text-[var(--color-muted)]">Saldo Akhir</span>
              <span className="text-[10px] px-1.5 py-0.5 rounded font-semibold bg-blue-500/10 text-blue-600 dark:text-blue-400">
                Posisi Kas
              </span>
            </div>
            <div className="text-xl font-bold font-mono-num text-[var(--color-primary)]">
              {formatUang(data.saldo_akhir)}
            </div>
            <div className="text-[11px] text-[var(--color-muted)] mt-1">
              Sisa saldo per akhir periode
            </div>
          </Card>
        </div>
      )}

      {/* TABEL MUTASI DENGAN LIVE SEARCH & FILTER TIPE */}
      {data && (
        <Card>
          <div className="space-y-3">
            {/* Table Controls Bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-[var(--color-border)]">
              <div className="flex items-center gap-2 flex-1 min-w-[260px] max-w-md">
                <input
                  type="text"
                  placeholder="Cari no. bukti, keterangan belanja, pemegang..."
                  className="input-field w-full text-xs"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => setSearchQuery('')}
                    className="text-xs text-[var(--color-muted)] hover:text-[var(--color-text)] px-1"
                  >
                    ✕
                  </button>
                )}
              </div>

              {/* Tipe Mutasi Quick Buttons */}
              <div className="flex items-center gap-1.5">
                <span className="text-xs text-[var(--color-muted)] font-medium mr-1">Tipe:</span>
                <button
                  type="button"
                  onClick={() => setTypeFilter('ALL')}
                  className={`px-2.5 py-1 text-xs rounded transition-colors font-medium ${
                    typeFilter === 'ALL'
                      ? 'bg-[var(--color-primary)] text-white'
                      : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
                  }`}
                >
                  Semua ({data.rows?.length || 0})
                </button>
                <button
                  type="button"
                  onClick={() => setTypeFilter('PENGISIAN')}
                  className={`px-2.5 py-1 text-xs rounded transition-colors font-medium ${
                    typeFilter === 'PENGISIAN'
                      ? 'bg-emerald-600 text-white'
                      : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
                  }`}
                >
                  Masuk / Pengisian
                </button>
                <button
                  type="button"
                  onClick={() => setTypeFilter('PENGELUARAN')}
                  className={`px-2.5 py-1 text-xs rounded transition-colors font-medium ${
                    typeFilter === 'PENGELUARAN'
                      ? 'bg-rose-600 text-white'
                      : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
                  }`}
                >
                  Keluar / Belanja
                </button>
              </div>
            </div>

            {/* Table Area */}
            <div className="overflow-x-auto">
              <table className="w-full min-w-[1050px] text-sm text-left border-collapse">
                <thead>
                  <tr className="border-b border-[var(--color-border)] text-xs text-[var(--color-muted)] uppercase tracking-wider bg-[var(--color-surface-hover)]/40">
                    <th className="py-2.5 px-3 font-semibold">Tanggal</th>
                    <th className="py-2.5 px-3 font-semibold">No. Bukti / Ref</th>
                    <th className="py-2.5 px-3 font-semibold text-center">Tipe</th>
                    <th className="py-2.5 px-3 font-semibold">Pemegang Dana</th>
                    <th className="py-2.5 px-3 font-semibold">Keterangan / Keperluan Belanja</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Kas Masuk</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Kas Keluar</th>
                    <th className="py-2.5 px-3 font-semibold text-right">Saldo Berjalan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)] text-[var(--color-text)]">
                  {filteredRows.length > 0 ? (
                    filteredRows.map((record) => (
                      <tr
                        key={`${record.referensi}-${record.tanggal}-${record.employee_kode || record.worker_kode || ''}`}
                        className="hover:bg-[var(--color-surface-hover)]/40 transition-colors"
                      >
                        <td className="py-2 px-3 whitespace-nowrap text-xs font-medium">
                          {record.tanggal}
                        </td>
                        <td className="py-2 px-3 whitespace-nowrap font-mono text-xs font-semibold text-[var(--color-primary)]">
                          {record.referensi}
                        </td>
                        <td className="py-2 px-3 whitespace-nowrap text-center">
                          {record.tipe === 'PENGISIAN' ? (
                            <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30">
                              ↓ Masuk
                            </span>
                          ) : (
                            <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-rose-500/15 text-rose-700 dark:text-rose-300 border border-rose-500/30">
                              ↑ Keluar
                            </span>
                          )}
                        </td>
                        <td className="py-2 px-3 whitespace-nowrap text-xs font-semibold text-[var(--color-text)]">
                          {record.pemegang}
                        </td>
                        <td className="py-2 px-3 text-xs text-[var(--color-text)]">
                          {record.keterangan || <span className="text-[var(--color-muted)] italic">-</span>}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-xs whitespace-nowrap text-emerald-600 dark:text-emerald-400 font-semibold">
                          {record.mutasi_masuk > 0 ? formatUang(record.mutasi_masuk) : '-'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-xs whitespace-nowrap text-rose-600 dark:text-rose-400 font-semibold">
                          {record.mutasi_keluar > 0 ? formatUang(record.mutasi_keluar) : '-'}
                        </td>
                        <td className="py-2 px-3 text-right font-semibold font-mono-num text-xs whitespace-nowrap">
                          {formatUang(record.saldo_berjalan)}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan="8" className="text-center text-[var(--color-muted)] py-10">
                        {searchQuery || typeFilter !== 'ALL'
                          ? 'Tidak ada transaksi kas kecil yang cocok dengan filter pencarian.'
                          : 'Tidak ada mutasi kas kecil pada periode ini.'}
                      </td>
                    </tr>
                  )}
                </tbody>
                {/* Table Footer Subtotals */}
                {filteredRows.length > 0 && (
                  <tfoot>
                    <tr className="border-t-2 border-[var(--color-border)] bg-[var(--color-surface-hover)]/30 font-semibold text-xs">
                      <td colSpan="5" className="py-2 px-3 text-right text-[var(--color-muted)]">
                        Subtotal Ditampilkan ({filteredRows.length} baris):
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-emerald-600 dark:text-emerald-400 whitespace-nowrap">
                        {formatUang(filteredTotals.inTotal)}
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-rose-600 dark:text-rose-400 whitespace-nowrap">
                        {formatUang(filteredTotals.outTotal)}
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-[var(--color-muted)]">
                        -
                      </td>
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </div>
        </Card>
      )}

      <PdfPreviewModal
        isOpen={pdfPreviewOpen}
        onClose={() => setPdfPreviewOpen(false)}
        title="Pratinjau PDF Register Kas Kecil"
        subtitle={`Periode ${startDate} s.d. ${endDate}${holderId ? ` • Pemegang: ${holderId}` : ''}`}
        loadPdf={() => fetchPdfBlob(
          `/reports/kaskecil/pdf?${reportQuery()}`,
          `laporan-kas-kecil-${startDate}-${endDate}.pdf`,
        )}
      />
    </div>
  );
}
