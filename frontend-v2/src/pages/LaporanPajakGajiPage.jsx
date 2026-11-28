import { useState, useEffect, useMemo, useCallback } from 'react';
import { Card, Button, KpiCard } from '../components/ui';
import { formatUang } from '../utils/format';
import { useToast } from '../context/ToastContext';
import { 
  getPayrollTaxReport, 
  downloadPayrollTaxCsv, 
  downloadPayrollTaxPdf,
  downloadPayrollTaxExcel
} from '../api/reports';

const MONTH_NAMES = [
  'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
];

export default function LaporanPajakGajiPage() {
  const now = new Date();
  const [year, setYear] = useState(String(now.getFullYear()));
  const [month, setMonth] = useState(String(now.getMonth() + 1).padStart(2, '0'));
  const [activeTab, setActiveTab] = useState('all'); // 'all' | 'karyawan' | 'tukang'
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [downloadingExcel, setDownloadingExcel] = useState(false);
  const [downloadingCsv, setDownloadingCsv] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [data, setData] = useState(null);
  const { toast } = useToast();

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getPayrollTaxReport({ tahun: year, bulan: month });
      setData(res || null);
    } catch (err) {
      toast(err?.message || 'Gagal memuat laporan pajak gaji', 'error');
    } finally {
      setLoading(false);
    }
  }, [year, month, toast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleQuickMonth = (offset = 0) => {
    const target = new Date();
    target.setMonth(target.getMonth() + offset);
    setYear(String(target.getFullYear()));
    setMonth(String(target.getMonth() + 1).padStart(2, '0'));
  };

  const handleDownloadExcel = async () => {
    setDownloadingExcel(true);
    try {
      await downloadPayrollTaxExcel({ tahun: year, bulan: month });
      toast('Berkas Excel (.xlsx) berhasil diunduh', 'success');
    } catch (err) {
      toast(err?.message || 'Gagal mengunduh berkas Excel', 'error');
    } finally {
      setDownloadingExcel(false);
    }
  };

  const handleDownloadCsv = async () => {
    setDownloadingCsv(true);
    try {
      await downloadPayrollTaxCsv({ tahun: year, bulan: month });
      toast('Berkas CSV berhasil diunduh', 'success');
    } catch (err) {
      toast(err?.message || 'Gagal mengunduh berkas CSV', 'error');
    } finally {
      setDownloadingCsv(false);
    }
  };

  const handleDownloadPdf = async () => {
    setDownloadingPdf(true);
    try {
      await downloadPayrollTaxPdf({ tahun: year, bulan: month });
      toast('Berkas PDF berhasil diunduh', 'success');
    } catch (err) {
      toast(err?.message || 'Gagal mengunduh berkas PDF', 'error');
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  // Filter Data Karyawan berdasarkan input pencarian
  const filteredKaryawan = useMemo(() => {
    if (!data?.karyawan) return [];
    if (!search.trim()) return data.karyawan;
    const q = search.toLowerCase();
    return data.karyawan.filter(
      (k) =>
        (k.nama || '').toLowerCase().includes(q) ||
        (k.kode || '').toLowerCase().includes(q) ||
        (k.nik || '').toLowerCase().includes(q) ||
        (k.npwp || '').toLowerCase().includes(q) ||
        (k.jabatan || '').toLowerCase().includes(q)
    );
  }, [data?.karyawan, search]);

  // Filter Data Tukang berdasarkan input pencarian
  const filteredTukang = useMemo(() => {
    if (!data?.tukang) return [];
    if (!search.trim()) return data.tukang;
    const q = search.toLowerCase();
    return data.tukang.filter(
      (t) =>
        (t.nama || '').toLowerCase().includes(q) ||
        (t.kode || '').toLowerCase().includes(q) ||
        (t.nik || '').toLowerCase().includes(q) ||
        (t.npwp || '').toLowerCase().includes(q) ||
        (t.jabatan || '').toLowerCase().includes(q)
    );
  }, [data?.tukang, search]);

  // Subtotals untuk baris yang difilter
  const subtotalKaryawan = useMemo(() => {
    const bruto = filteredKaryawan.reduce((acc, k) => acc + (k.total_pendapatan || 0), 0);
    const pph = filteredKaryawan.reduce((acc, k) => acc + (k.potongan_pph21 || 0), 0);
    const netto = filteredKaryawan.reduce((acc, k) => acc + (k.bruto_setelah_pph21 ?? k.total_netto ?? 0), 0);
    return { bruto, pph, netto, count: filteredKaryawan.length };
  }, [filteredKaryawan]);

  const subtotalTukang = useMemo(() => {
    const bruto = filteredTukang.reduce((acc, t) => acc + (t.total_pendapatan || 0), 0);
    const pph = filteredTukang.reduce((acc, t) => acc + (t.potongan_pph21 || 0), 0);
    const netto = filteredTukang.reduce((acc, t) => acc + (t.bruto_setelah_pph21 ?? t.total_netto ?? 0), 0);
    const hari = filteredTukang.reduce((acc, t) => acc + (t.total_hari_kerja || 0), 0);
    return { bruto, pph, netto, hari, count: filteredTukang.length };
  }, [filteredTukang]);

  const grandTotal = useMemo(() => {
    return {
      bruto: subtotalKaryawan.bruto + subtotalTukang.bruto,
      pph: subtotalKaryawan.pph + subtotalTukang.pph,
      netto: subtotalKaryawan.netto + subtotalTukang.netto,
      count: subtotalKaryawan.count + subtotalTukang.count,
    };
  }, [subtotalKaryawan, subtotalTukang]);

  return (
    <div className="h-full min-h-0 flex flex-col space-y-4 p-4 max-w-[1600px] mx-auto w-full">
      {/* ── HEADER HALAMAN ──────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-2 border-b border-[var(--color-border)] print:hidden">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[var(--color-text)] flex items-center gap-2">
            <span>🧾</span> Laporan Gaji & Upah Pajak (PPh 21)
          </h1>
          <p className="text-xs text-[var(--color-text-muted)] mt-0.5">
            Rekapitulasi total pendapatan bruto per orang per bulan (Karyawan & Tukang) untuk pelaporan SPT Masa PPh 21 / e-Bupot.
          </p>
        </div>

        {/* Tombol Ekspor & Cetak */}
        <div className="flex items-center gap-2 flex-wrap">
          <Button
            variant="secondary"
            size="sm"
            onClick={handleDownloadExcel}
            disabled={loading || downloadingExcel}
            loading={downloadingExcel}
            title="Unduh format spreadsheet Excel (.xlsx) dengan lembar kerja siap olah"
          >
            📊 Unduh Excel (.xlsx)
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={handleDownloadCsv}
            disabled={loading || downloadingCsv}
            loading={downloadingCsv}
            title="Unduh format CSV kompatibel Excel untuk e-SPT / DJP Online"
          >
            📥 Unduh CSV
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={handleDownloadPdf}
            disabled={loading || downloadingPdf}
            loading={downloadingPdf}
            title="Unduh dokumen PDF cetak resmi"
          >
            📄 Unduh PDF
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={handlePrint}
            disabled={loading}
            title="Cetak langsung melalui peramban (A4 Landscape)"
          >
            🖨️ Cetak
          </Button>
        </div>
      </div>

      {/* ── PRINT HEADER (Hanya Tampil Saat Dicetak) ─────────────────────── */}
      <div className="hidden print:block mb-4 border-b pb-2">
        <h2 className="text-xl font-bold uppercase tracking-wider text-black">
          Laporan Gaji & Upah untuk Pajak (PPh 21)
        </h2>
        <div className="text-xs text-gray-700 flex justify-between mt-1">
          <span>
            Periode: <strong>{MONTH_NAMES[parseInt(month, 10) - 1]} {year}</strong> ({data?.from_date} s.d. {data?.to_date})
          </span>
          <span>Dicetak: {new Date().toLocaleString('id-ID')}</span>
        </div>
      </div>

      {/* ── FILTER BAR ──────────────────────────────────────────────────── */}
      <Card className="p-3 print:hidden shadow-sm">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-wrap items-end gap-3">
            {/* Pilihan Bulan */}
            <div>
              <label className="block text-[11px] font-medium text-[var(--color-text-muted)] mb-1">
                Bulan Pajak
              </label>
              <select
                className="input-field text-xs py-1.5 px-3 min-w-[130px] rounded-md border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-text)]"
                value={month}
                onChange={(e) => setMonth(e.target.value)}
              >
                {MONTH_NAMES.map((m, idx) => {
                  const val = String(idx + 1).padStart(2, '0');
                  return (
                    <option key={val} value={val}>
                      {m}
                    </option>
                  );
                })}
              </select>
            </div>

            {/* Pilihan Tahun */}
            <div>
              <label className="block text-[11px] font-medium text-[var(--color-text-muted)] mb-1">
                Tahun
              </label>
              <input
                type="number"
                min="2020"
                max="2035"
                className="input-field text-xs py-1.5 px-3 w-24 rounded-md border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-text)]"
                value={year}
                onChange={(e) => setYear(e.target.value)}
              />
            </div>

            {/* Quick Buttons */}
            <div className="flex items-center gap-1">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleQuickMonth(0)}
                title="Pilih Bulan Ini"
              >
                Bulan Ini
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleQuickMonth(-1)}
                title="Pilih Bulan Kemarin"
              >
                Bulan Lalu
              </Button>
            </div>

            {/* Tombol Muat Ulang */}
            <Button
              variant="secondary"
              size="sm"
              onClick={loadData}
              disabled={loading}
              loading={loading}
            >
              🔄 Refresh
            </Button>
          </div>

          {/* Search Box */}
          <div className="w-full sm:w-64">
            <label className="block text-[11px] font-medium text-[var(--color-text-muted)] mb-1">
              Cari Nama / NIK / NPWP
            </label>
            <input
              type="text"
              placeholder="Ketik untuk memfilter..."
              className="input-field text-xs py-1.5 px-3 w-full rounded-md border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-text)]"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>
      </Card>

      {/* ── KPI METRICS CARDS ───────────────────────────────────────────── */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 print:grid-cols-4 print:gap-2">
        <KpiCard
          title="Total Objek Pajak Bruto"
          value={formatUang(grandTotal.bruto)}
          subtitle={`${grandTotal.count} Personil Terdaftar`}
          icon="💼"
          color="blue"
        />
        <KpiCard
          title="Total Potongan PPh 21"
          value={formatUang(grandTotal.pph)}
          subtitle={grandTotal.pph > 0 ? 'Pajak terpotong di payroll' : 'Nihil / Di bawah PTKP'}
          icon="🏛️"
          color="amber"
        />
        <KpiCard
          title="Total Gaji Karyawan"
          value={formatUang(subtotalKaryawan.bruto)}
          subtitle={`${subtotalKaryawan.count} Karyawan Kantor`}
          icon="🧑‍💼"
          color="green"
        />
        <KpiCard
          title="Total Upah Tukang"
          value={formatUang(subtotalTukang.bruto)}
          subtitle={`${subtotalTukang.count} Pekerja Lapangan`}
          icon="🔨"
          color="purple"
        />
      </div>

      {/* ── TABS SELECTOR ───────────────────────────────────────────────── */}
      <div className="flex items-center gap-1 border-b border-[var(--color-border)] pt-1 print:hidden">
        <button
          onClick={() => setActiveTab('all')}
          className={`px-4 py-2 text-xs font-semibold rounded-t-lg transition-colors border-b-2 ${
            activeTab === 'all'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)] bg-[var(--color-bg-active)]'
              : 'border-transparent text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          Semua Grup ({grandTotal.count})
        </button>
        <button
          onClick={() => setActiveTab('karyawan')}
          className={`px-4 py-2 text-xs font-semibold rounded-t-lg transition-colors border-b-2 ${
            activeTab === 'karyawan'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)] bg-[var(--color-bg-active)]'
              : 'border-transparent text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          Karyawan Kantor ({subtotalKaryawan.count})
        </button>
        <button
          onClick={() => setActiveTab('tukang')}
          className={`px-4 py-2 text-xs font-semibold rounded-t-lg transition-colors border-b-2 ${
            activeTab === 'tukang'
              ? 'border-[var(--color-primary)] text-[var(--color-primary)] bg-[var(--color-bg-active)]'
              : 'border-transparent text-[var(--color-text-muted)] hover:text-[var(--color-text)]'
          }`}
        >
          Tukang & Pekerja Lapangan ({subtotalTukang.count})
        </button>
      </div>

      {/* ── TABEL LAPORAN (SCROLLABLE & RESPONSIVE) ──────────────────────── */}
      <div className="flex-1 min-h-0 overflow-y-auto space-y-6">
        {/* ============================================================== */}
        {/* GRUP 1: KARYAWAN KANTOR                                        */}
        {/* ============================================================== */}
        {(activeTab === 'all' || activeTab === 'karyawan') && (
          <Card className="overflow-hidden shadow-sm">
            <div className="px-4 py-3 bg-[var(--color-bg-muted)] border-b border-[var(--color-border)] flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-base">🧑‍💼</span>
                <h2 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider">
                  Grup Karyawan (Staf & Pegawai Kantor)
                </h2>
                <span className="text-xs px-2 py-0.5 rounded-full bg-[var(--color-bg-active)] text-[var(--color-text-muted)] font-mono-num font-medium">
                  {filteredKaryawan.length} Orang
                </span>
              </div>
              <div className="text-xs font-medium text-[var(--color-text-muted)]">
                Objek PPh 21 Pegawai Tetap & Staf
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left border-collapse">
                <thead>
                  <tr className="bg-[var(--color-table-header)] text-[var(--color-text-muted)] border-b border-[var(--color-border)]">
                    <th className="py-2.5 px-3 w-10 text-center">No</th>
                    <th className="py-2.5 px-3 w-24">Kode</th>
                    <th className="py-2.5 px-3 min-w-[160px]">Nama Lengkap</th>
                    <th className="py-2.5 px-3 min-w-[140px]">NIK (No. KTP)</th>
                    <th className="py-2.5 px-3 min-w-[140px]">NPWP</th>
                    <th className="py-2.5 px-3 w-20 text-center">PTKP</th>
                    <th className="py-2.5 px-3 min-w-[110px]">Jabatan</th>
                    <th className="py-2.5 px-3 text-right font-semibold">Total Pendapatan (Bruto)</th>
                    <th className="py-2.5 px-3 text-right">Potongan PPh 21</th>
                    <th className="py-2.5 px-3 text-right font-semibold">Bruto Setelah PPh 21</th>
                    <th className="py-2.5 px-3 w-16 text-center">Slip</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {filteredKaryawan.length === 0 ? (
                    <tr>
                      <td colSpan={11} className="py-6 text-center text-[var(--color-text-muted)]">
                        {loading ? 'Memuat data...' : 'Tidak ada data penggajian karyawan pada periode ini.'}
                      </td>
                    </tr>
                  ) : (
                    filteredKaryawan.map((emp, idx) => (
                      <tr key={emp.kode || idx} className="hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="py-2 px-3 text-center text-[var(--color-text-muted)] font-mono-num">{idx + 1}</td>
                        <td className="py-2 px-3 font-mono-num font-medium text-[var(--color-text)]">{emp.kode}</td>
                        <td className="py-2 px-3 font-semibold text-[var(--color-text)]">{emp.nama}</td>
                        <td className="py-2 px-3 font-mono-num text-[var(--color-text)]">
                          {emp.nik ? (
                            emp.nik
                          ) : (
                            <span className="text-[10px] text-amber-500 font-normal">Belum Diisi</span>
                          )}
                        </td>
                        <td className="py-2 px-3 font-mono-num">
                          {emp.npwp ? (
                            <span className="text-emerald-600 dark:text-emerald-400 font-medium">{emp.npwp}</span>
                          ) : (
                            <span className="text-[10px] text-[var(--color-text-muted)] italic">Non-NPWP</span>
                          )}
                        </td>
                        <td className="py-2 px-3 text-center font-mono-num">
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-[var(--color-bg-muted)] border border-[var(--color-border)]">
                            {emp.status_ptkp || '-'}
                          </span>
                        </td>
                        <td className="py-2 px-3 text-[var(--color-text-muted)]">{emp.jabatan || emp.jenis_pegawai}</td>
                        <td className="py-2 px-3 text-right font-mono-num font-bold text-[var(--color-text)]">
                          {formatUang(emp.total_pendapatan)}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-red-600 dark:text-red-400">
                          {emp.potongan_pph21 > 0 ? formatUang(emp.potongan_pph21) : '–'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-semibold text-emerald-600 dark:text-emerald-400">
                          {formatUang(emp.bruto_setelah_pph21 ?? emp.total_netto)}
                        </td>
                        <td className="py-2 px-3 text-center font-mono-num text-[var(--color-text-muted)]">
                          {emp.jml_slip}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
                {filteredKaryawan.length > 0 && (
                  <tfoot>
                    <tr className="bg-[var(--color-table-header)] font-bold text-[var(--color-text)] border-t-2 border-[var(--color-border)]">
                      <td colSpan={7} className="py-2.5 px-3 text-right uppercase text-[11px] tracking-wider">
                        Subtotal Karyawan ({subtotalKaryawan.count} Orang):
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-num text-sm text-[var(--color-primary)]">
                        {formatUang(subtotalKaryawan.bruto)}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-num text-red-600 dark:text-red-400">
                        {subtotalKaryawan.pph > 0 ? formatUang(subtotalKaryawan.pph) : '–'}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-num text-emerald-600 dark:text-emerald-400">
                        {formatUang(subtotalKaryawan.netto)}
                      </td>
                      <td className="py-2.5 px-3"></td>
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </Card>
        )}

        {/* ============================================================== */}
        {/* GRUP 2: TUKANG & PEKERJA LAPANGAN                              */}
        {/* ============================================================== */}
        {(activeTab === 'all' || activeTab === 'tukang') && (
          <Card className="overflow-hidden shadow-sm">
            <div className="px-4 py-3 bg-[var(--color-bg-muted)] border-b border-[var(--color-border)] flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-base">🔨</span>
                <h2 className="text-sm font-bold text-[var(--color-text)] uppercase tracking-wider">
                  Grup Tukang & Pekerja Lapangan (Upah Proyek / Mingguan / Harian)
                </h2>
                <span className="text-xs px-2 py-0.5 rounded-full bg-[var(--color-bg-active)] text-[var(--color-text-muted)] font-mono-num font-medium">
                  {filteredTukang.length} Orang
                </span>
              </div>
              <div className="text-xs font-medium text-[var(--color-text-muted)]">
                Objek PPh 21 Tenaga Kerja Lepas / Borongan
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left border-collapse">
                <thead>
                  <tr className="bg-[var(--color-table-header)] text-[var(--color-text-muted)] border-b border-[var(--color-border)]">
                    <th className="py-2.5 px-3 w-10 text-center">No</th>
                    <th className="py-2.5 px-3 w-24">ID/Kode</th>
                    <th className="py-2.5 px-3 min-w-[160px]">Nama Pekerja</th>
                    <th className="py-2.5 px-3 min-w-[140px]">NIK (No. KTP)</th>
                    <th className="py-2.5 px-3 min-w-[140px]">NPWP</th>
                    <th className="py-2.5 px-3 w-20 text-center">PTKP</th>
                    <th className="py-2.5 px-3 min-w-[110px]">Jabatan / Peran</th>
                    <th className="py-2.5 px-3 w-24 text-center">Hari Kerja</th>
                    <th className="py-2.5 px-3 text-right font-semibold">Total Upah (Bruto)</th>
                    <th className="py-2.5 px-3 text-right">Potongan PPh 21</th>
                    <th className="py-2.5 px-3 text-right font-semibold">Bruto Setelah PPh 21</th>
                    <th className="py-2.5 px-3 w-16 text-center">Slip</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {filteredTukang.length === 0 ? (
                    <tr>
                      <td colSpan={12} className="py-6 text-center text-[var(--color-text-muted)]">
                        {loading ? 'Memuat data...' : 'Tidak ada data upah tukang pada periode ini.'}
                      </td>
                    </tr>
                  ) : (
                    filteredTukang.map((tkg, idx) => (
                      <tr key={tkg.kode || idx} className="hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="py-2 px-3 text-center text-[var(--color-text-muted)] font-mono-num">{idx + 1}</td>
                        <td className="py-2 px-3 font-mono-num font-medium text-[var(--color-text)]">{tkg.kode}</td>
                        <td className="py-2 px-3 font-semibold text-[var(--color-text)]">{tkg.nama}</td>
                        <td className="py-2 px-3 font-mono-num text-[var(--color-text)]">
                          {tkg.nik ? (
                            tkg.nik
                          ) : (
                            <span className="text-[10px] text-amber-500 font-normal">Belum Diisi</span>
                          )}
                        </td>
                        <td className="py-2 px-3 font-mono-num">
                          {tkg.npwp ? (
                            <span className="text-emerald-600 dark:text-emerald-400 font-medium">{tkg.npwp}</span>
                          ) : (
                            <span className="text-[10px] text-[var(--color-text-muted)] italic">Non-NPWP</span>
                          )}
                        </td>
                        <td className="py-2 px-3 text-center font-mono-num">
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-[var(--color-bg-muted)] border border-[var(--color-border)]">
                            {tkg.status_ptkp || '-'}
                          </span>
                        </td>
                        <td className="py-2 px-3 text-[var(--color-text-muted)]">{tkg.jabatan || 'Tukang'}</td>
                        <td className="py-2 px-3 text-center font-mono-num font-medium text-[var(--color-text)]">
                          {tkg.total_hari_kerja > 0 ? `${tkg.total_hari_kerja} hari` : '–'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-bold text-[var(--color-text)]">
                          {formatUang(tkg.total_pendapatan)}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-red-600 dark:text-red-400">
                          {tkg.potongan_pph21 > 0 ? formatUang(tkg.potongan_pph21) : '–'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-semibold text-emerald-600 dark:text-emerald-400">
                          {formatUang(tkg.bruto_setelah_pph21 ?? tkg.total_netto)}
                        </td>
                        <td className="py-2 px-3 text-center font-mono-num text-[var(--color-text-muted)]">
                          {tkg.jml_slip}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
                {filteredTukang.length > 0 && (
                  <tfoot>
                    <tr className="bg-[var(--color-table-header)] font-bold text-[var(--color-text)] border-t-2 border-[var(--color-border)]">
                      <td colSpan={7} className="py-2.5 px-3 text-right uppercase text-[11px] tracking-wider">
                        Subtotal Tukang ({subtotalTukang.count} Orang):
                      </td>
                      <td className="py-2.5 px-3 text-center font-mono-num text-xs">
                        {subtotalTukang.hari > 0 ? `${subtotalTukang.hari} hari` : ''}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-num text-sm text-[var(--color-primary)]">
                        {formatUang(subtotalTukang.bruto)}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-num text-red-600 dark:text-red-400">
                        {subtotalTukang.pph > 0 ? formatUang(subtotalTukang.pph) : '–'}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono-num text-emerald-600 dark:text-emerald-400">
                        {formatUang(subtotalTukang.netto)}
                      </td>
                      <td className="py-2.5 px-3"></td>
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </Card>
        )}

        {/* ============================================================== */}
        {/* RINGKASAN GRAND TOTAL (TAMPIL DI SEMUA VIEW)                   */}
        {/* ============================================================== */}
        {activeTab === 'all' && (
          <Card className="p-4 bg-[var(--color-bg-active)] border-2 border-[var(--color-border)] shadow-sm">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <div>
                <span className="text-xs uppercase tracking-widest font-bold text-[var(--color-text-muted)]">
                  Total Keseluruhan Objek Pajak Penghasilan
                </span>
                <h3 className="text-lg font-extrabold text-[var(--color-text)] mt-0.5">
                  Rekapitulasi SPT Masa PPh 21 ({MONTH_NAMES[parseInt(month, 10) - 1]} {year})
                </h3>
                <p className="text-xs text-[var(--color-text-muted)] mt-1">
                  Mencakup gabungan {subtotalKaryawan.count} Karyawan Tetap/Staf dan {subtotalTukang.count} Pekerja Lepas/Tukang.
                </p>
              </div>

              <div className="flex items-center gap-6">
                <div className="text-right">
                  <div className="text-[11px] text-[var(--color-text-muted)] font-medium">Grand Total Bruto</div>
                  <div className="text-lg font-black font-mono-num text-[var(--color-primary)]">
                    {formatUang(grandTotal.bruto)}
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-[11px] text-[var(--color-text-muted)] font-medium">Total PPh 21 Terutang</div>
                  <div className="text-lg font-black font-mono-num text-red-600 dark:text-red-400">
                    {grandTotal.pph > 0 ? formatUang(grandTotal.pph) : 'Rp 0'}
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-[11px] text-[var(--color-text-muted)] font-medium">Total Bruto Setelah PPh 21</div>
                  <div className="text-lg font-black font-mono-num text-emerald-600 dark:text-emerald-400">
                    {formatUang(grandTotal.netto)}
                  </div>
                </div>
              </div>
            </div>
          </Card>
        )}

        {/* ── PRINT FOOTER (Hanya Tampil Saat Dicetak) ─────────────────── */}
        <div className="hidden print:grid grid-cols-3 gap-8 mt-12 pt-6 text-center text-xs">
          <div>
            <p className="font-semibold text-gray-700">Dibuat Oleh:</p>
            <div className="h-16"></div>
            <p className="border-t border-gray-400 inline-block px-8 pt-1 text-gray-800">
              Staff Payroll / HRD
            </p>
          </div>
          <div>
            <p className="font-semibold text-gray-700">Diperiksa Oleh:</p>
            <div className="h-16"></div>
            <p className="border-t border-gray-400 inline-block px-8 pt-1 text-gray-800">
              Bagian Pajak / Akuntansi
            </p>
          </div>
          <div>
            <p className="font-semibold text-gray-700">Disetujui Oleh:</p>
            <div className="h-16"></div>
            <p className="border-t border-gray-400 inline-block px-8 pt-1 text-gray-800">
              Pimpinan / Pemilik
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
