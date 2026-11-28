import { formatRupiah } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, Button, SearchableSelect } from '../components/ui';
import { GET } from '../api/client';
import { useToast } from '../context/ToastContext';

export default function DpPositionReportPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [customerKode, setCustomerKode] = useState('');
  const [customers, setCustomers] = useState([]);
  const [activeTab, setActiveTab] = useState('documents'); // 'documents' | 'customers' | 'projects'
  
  // Fitur filter tambahan untuk mempermudah pengguna
  const [searchQuery, setSearchQuery] = useState('');
  const [docFilter, setDocFilter] = useState('ALL'); // 'ALL' | 'ACTIVE' | 'LOW' | 'FULLY_APPLIED'
  const [projectFilter, setProjectFilter] = useState('ALL'); // 'ALL' | 'HIGH' | 'NORMAL'

  const { toast } = useToast();

  useEffect(() => {
    GET('/customers')
      .then((res) => {
        const raw = Array.isArray(res) ? res : (res?.data || []);
        setCustomers([
          { value: '', label: 'Semua Pelanggan' },
          ...raw.map((c) => ({ value: c.kode, label: `${c.kode} — ${c.nama}` })),
        ]);
      })
      .catch((err) => {
        console.error(err);
      });
  }, []);

  const fetchReport = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (customerKode) {
        params.set('customer_kode', customerKode);
      }
      const qs = params.toString() ? `?${params.toString()}` : '';
      const res = await GET(`/reports/dp-position${qs}`);
      setData(res);
    } catch (err) {
      toast(err.message || 'Gagal memuat laporan posisi DP', 'error');
    } finally {
      setLoading(false);
    }
  }, [customerKode, toast]);

  useEffect(() => {
    // ARCHIVED: fetchReport();
    const timer = window.setTimeout(() => {
      fetchReport();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [fetchReport]);

  const handleResetFilters = () => {
    setCustomerKode('');
    setSearchQuery('');
    setDocFilter('ALL');
    setProjectFilter('ALL');
  };

/* ==============================================================================
   * [CONSOLIDATED TO src/utils/format]
   * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
   * const formatRupiah = (val) => {
   *   const num = Number(val || 0);
   *   return new Intl.NumberFormat('id-ID', {
   *     style: 'currency',
   *     currency: 'IDR',
   *     minimumFractionDigits: 0,
   *     maximumFractionDigits: 0,
   *   }).format(num);
   * };
   * ============================================================================== */

  const formatPersen = (ratio) => {
    const num = Number(ratio || 0) * 100;
    return `${num.toFixed(1)}%`;
  };

  const renderDocBadge = (flag) => {
    if (flag === 'FULLY_APPLIED') {
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-[var(--color-surface-hover)] text-[var(--color-muted)] border border-[var(--color-border)]">
          Habis Teralokasi
        </span>
      );
    }
    if (flag === 'LOW_REMAINING') {
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/30">
          Sisa Rendah (≤ 25%)
        </span>
      );
    }
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30">
        Aktif Tersedia
      </span>
    );
  };

  const renderProjectBadge = (flag) => {
    if (flag === 'DP_USAGE_HIGH') {
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-rose-500/15 text-rose-700 dark:text-rose-300 border border-rose-500/30">
          Penyerapan DP Tinggi (≥ 75%)
        </span>
      );
    }
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30">
        Wajar
      </span>
    );
  };

  // Summary KPIs dari dataset
  const totalNominal = (data?.documents || []).reduce((acc, d) => acc + Number(d.nominal_total || 0), 0);
  const totalAllocated = (data?.documents || []).reduce((acc, d) => acc + Number(d.allocated || 0), 0);
  const totalSisa = (data?.documents || []).reduce((acc, d) => acc + Number(d.sisa || 0), 0);
  const totalDocs = (data?.documents || []).length;

  // Filter in-memory Dokumen DP
  const filteredDocuments = useMemo(() => {
    if (!data?.documents) return [];
    return data.documents.filter((doc) => {
      // Filter status
      if (docFilter === 'ACTIVE' && Number(doc.sisa || 0) <= 0) return false;
      if (docFilter === 'LOW' && doc.flag !== 'LOW_REMAINING') return false;
      if (docFilter === 'FULLY_APPLIED' && doc.flag !== 'FULLY_APPLIED') return false;

      // Filter search query
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const kode = (doc.kode || '').toLowerCase();
        const cNama = (doc.customer_nama || '').toLowerCase();
        const cKode = (doc.customer_kode || '').toLowerCase();
        return kode.includes(q) || cNama.includes(q) || cKode.includes(q);
      }
      return true;
    });
  // ARCHIVED: }, [data?.documents, docFilter, searchQuery]);
  }, [data, docFilter, searchQuery]);

  // Subtotal Dokumen Terfilter
  const subtotalDocs = useMemo(() => {
    return filteredDocuments.reduce(
      (acc, d) => ({
        total: acc.total + Number(d.nominal_total || 0),
        allocated: acc.allocated + Number(d.allocated || 0),
        sisa: acc.sisa + Number(d.sisa || 0),
      }),
      { total: 0, allocated: 0, sisa: 0 }
    );
  }, [filteredDocuments]);

  // Filter in-memory Rekap Pelanggan
  const filteredCustomers = useMemo(() => {
    if (!data?.customers) return [];
    return data.customers.filter((c) => {
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const cNama = (c.customer_nama || '').toLowerCase();
        const cKode = (c.customer_kode || '').toLowerCase();
        return cNama.includes(q) || cKode.includes(q);
      }
      return true;
    });
  // ARCHIVED: }, [data?.customers, searchQuery]);
  }, [data, searchQuery]);

  // Subtotal Rekap Pelanggan Terfilter
  const subtotalCusts = useMemo(() => {
    return filteredCustomers.reduce(
      (acc, c) => ({
        total: acc.total + Number(c.total || 0),
        allocated: acc.allocated + Number(c.allocated || 0),
        sisa: acc.sisa + Number(c.sisa || 0),
      }),
      { total: 0, allocated: 0, sisa: 0 }
    );
  }, [filteredCustomers]);

  // Filter in-memory Proyek
  const filteredProjects = useMemo(() => {
    if (!data?.projects) return [];
    return data.projects.filter((p) => {
      if (projectFilter === 'HIGH' && p.flag !== 'DP_USAGE_HIGH') return false;
      if (projectFilter === 'NORMAL' && p.flag === 'DP_USAGE_HIGH') return false;

      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const cc = (p.cost_center || '').toLowerCase();
        const pNama = (p.nama || '').toLowerCase();
        return cc.includes(q) || pNama.includes(q);
      }
      return true;
    });
  // ARCHIVED: }, [data?.projects, projectFilter, searchQuery]);
  }, [data, projectFilter, searchQuery]);

  // Subtotal Proyek Terfilter
  const subtotalProjects = useMemo(() => {
    return filteredProjects.reduce(
      (acc, p) => ({
        kontrak: acc.kontrak + Number(p.nilai_kontrak || 0),
        dpApplied: acc.dpApplied + Number(p.dp_applied || 0),
        invoiced: acc.invoiced + Number(p.invoiced_value || 0),
      }),
      { kontrak: 0, dpApplied: 0, invoiced: 0 }
    );
  }, [filteredProjects]);

  return (
    <div className="h-full min-h-0 flex flex-col space-y-4 p-4">
      {/* Header & Subtitle Spesifik */}
      <div className="flex flex-wrap items-center justify-between gap-3 shrink-0">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xl">📊</span>
            <h1 className="text-xl font-bold tracking-tight text-[var(--color-text)]">
              Laporan Posisi Uang Muka Pelanggan (REP-10)
            </h1>
          </div>
          <p className="text-xs text-[var(--color-muted)] mt-1">
            Monitoring sisa liabilitas uang muka (DP), rekapitulasi per pelanggan, dan tingkat penyerapan DP per proyek konstruksi.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" onClick={fetchReport} disabled={loading} title="Muat ulang data terbaru">
            {loading ? '⏳ Memuat...' : '🔄 Segarkan Data'}
          </Button>
        </div>
      </div>

      {/* Filter Card Ergonomis */}
      <Card className="shrink-0">
        <div className="flex flex-wrap items-end gap-3">
          <div className="w-full sm:w-80">
            <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
              Saring Berdasarkan Pelanggan
            </label>
            <SearchableSelect
              options={customers}
              value={customerKode}
              onChange={setCustomerKode}
              placeholder="Semua Pelanggan..."
            />
          </div>

          <div className="flex-1 min-w-[200px]">
            <label className="block text-xs font-semibold text-[var(--color-muted)] mb-1">
              Pencarian Cepat
            </label>
            <div className="relative">
              <input
                type="text"
                placeholder="Cari no. DP, nama pelanggan, proyek..."
                className="input-field w-full text-xs"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
              {searchQuery && (
                <button
                  type="button"
                  onClick={() => setSearchQuery('')}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)]"
                >
                  ✕
                </button>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button variant="primary" onClick={fetchReport} disabled={loading} className="text-xs font-medium">
              🔍 Terapkan Filter
            </Button>
            {(customerKode || searchQuery || docFilter !== 'ALL' || projectFilter !== 'ALL') && (
              <Button variant="ghost" onClick={handleResetFilters} disabled={loading} className="text-xs">
                Reset
              </Button>
            )}
          </div>
        </div>
      </Card>

      {/* Summary KPI Cards Berwarna Kontras & Mudah Dibaca */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 shrink-0">
        <Card>
          <div className="text-xs font-medium text-[var(--color-muted)] mb-1">Total DP Diterima</div>
          <div className="text-xl font-bold font-mono-num text-[var(--color-text)]">
            {formatRupiah(totalNominal)}
          </div>
          <div className="text-[11px] text-[var(--color-muted)] mt-1">
            {totalDocs} dokumen transaksi pembayaran
          </div>
        </Card>
        
        <Card>
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs font-medium text-[var(--color-muted)]">DP Terserap Invoice</span>
            <span className="text-[10px] px-1.5 py-0.5 rounded font-semibold bg-blue-500/10 text-blue-600 dark:text-blue-400">
              {totalNominal > 0 ? formatPersen(totalAllocated / totalNominal) : '0%'}
            </span>
          </div>
          <div className="text-xl font-bold font-mono-num text-blue-600 dark:text-blue-400">
            {formatRupiah(totalAllocated)}
          </div>
          <div className="text-[11px] text-[var(--color-muted)] mt-1">
            Telah dipotongkan ke faktur penjualan
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs font-medium text-[var(--color-muted)]">Sisa Liabilitas DP</span>
            <span className="text-[10px] px-1.5 py-0.5 rounded font-semibold bg-amber-500/10 text-amber-700 dark:text-amber-400">
              Kewajiban
            </span>
          </div>
          <div className="text-xl font-bold font-mono-num text-amber-600 dark:text-amber-400">
            {formatRupiah(totalSisa)}
          </div>
          <div className="text-[11px] text-[var(--color-muted)] mt-1">
            Titipan uang muka belum terealisasi
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs font-medium text-[var(--color-muted)]">Proyek Terkait DP</span>
            <span className="text-[10px] px-1.5 py-0.5 rounded font-semibold bg-emerald-500/10 text-emerald-700 dark:text-emerald-400">
              Pusat Biaya
            </span>
          </div>
          <div className="text-xl font-bold font-mono-num text-emerald-600 dark:text-emerald-400">
            {(data?.projects || []).length}
          </div>
          <div className="text-[11px] text-[var(--color-muted)] mt-1">
            Pusat biaya proyek aktif terhubung DP
          </div>
        </Card>
      </div>

      {/* Navigation Tabs & In-Tab Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] shrink-0 pb-1">
        <div className="flex gap-2">
          <button
            type="button"
            className={`px-3 py-2 text-xs font-semibold border-b-2 transition-colors flex items-center gap-1.5 ${
              activeTab === 'documents'
                ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
                : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
            }`}
            onClick={() => setActiveTab('documents')}
          >
            <span>Daftar Dokumen DP</span>
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-[var(--color-surface-hover)]">
              {filteredDocuments.length}
            </span>
          </button>
          <button
            type="button"
            className={`px-3 py-2 text-xs font-semibold border-b-2 transition-colors flex items-center gap-1.5 ${
              activeTab === 'customers'
                ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
                : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
            }`}
            onClick={() => setActiveTab('customers')}
          >
            <span>Rekap Pelanggan</span>
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-[var(--color-surface-hover)]">
              {filteredCustomers.length}
            </span>
          </button>
          <button
            type="button"
            className={`px-3 py-2 text-xs font-semibold border-b-2 transition-colors flex items-center gap-1.5 ${
              activeTab === 'projects'
                ? 'border-[var(--color-primary)] text-[var(--color-primary)]'
                : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
            }`}
            onClick={() => setActiveTab('projects')}
          >
            <span>Penyerapan per Proyek</span>
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-[var(--color-surface-hover)]">
              {filteredProjects.length}
            </span>
          </button>
        </div>

        {/* Tombol filter status kontekstual per tab */}
        {activeTab === 'documents' && (
          <div className="flex items-center gap-1">
            <span className="text-[11px] text-[var(--color-muted)] mr-1">Status:</span>
            <button
              type="button"
              onClick={() => setDocFilter('ALL')}
              className={`px-2 py-0.5 text-xs rounded font-medium transition-colors ${
                docFilter === 'ALL'
                  ? 'bg-[var(--color-primary)] text-white'
                  : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Semua
            </button>
            <button
              type="button"
              onClick={() => setDocFilter('ACTIVE')}
              className={`px-2 py-0.5 text-xs rounded font-medium transition-colors ${
                docFilter === 'ACTIVE'
                  ? 'bg-emerald-600 text-white'
                  : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Ada Sisa
            </button>
            <button
              type="button"
              onClick={() => setDocFilter('LOW')}
              className={`px-2 py-0.5 text-xs rounded font-medium transition-colors ${
                docFilter === 'LOW'
                  ? 'bg-amber-600 text-white'
                  : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Sisa Rendah
            </button>
            <button
              type="button"
              onClick={() => setDocFilter('FULLY_APPLIED')}
              className={`px-2 py-0.5 text-xs rounded font-medium transition-colors ${
                docFilter === 'FULLY_APPLIED'
                  ? 'bg-slate-600 text-white'
                  : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Habis Teralokasi
            </button>
          </div>
        )}

        {activeTab === 'projects' && (
          <div className="flex items-center gap-1">
            <span className="text-[11px] text-[var(--color-muted)] mr-1">Penyerapan:</span>
            <button
              type="button"
              onClick={() => setProjectFilter('ALL')}
              className={`px-2 py-0.5 text-xs rounded font-medium transition-colors ${
                projectFilter === 'ALL'
                  ? 'bg-[var(--color-primary)] text-white'
                  : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Semua
            </button>
            <button
              type="button"
              onClick={() => setProjectFilter('HIGH')}
              className={`px-2 py-0.5 text-xs rounded font-medium transition-colors ${
                projectFilter === 'HIGH'
                  ? 'bg-rose-600 text-white'
                  : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Tinggi (≥ 75%)
            </button>
            <button
              type="button"
              onClick={() => setProjectFilter('NORMAL')}
              className={`px-2 py-0.5 text-xs rounded font-medium transition-colors ${
                projectFilter === 'NORMAL'
                  ? 'bg-emerald-600 text-white'
                  : 'bg-[var(--color-surface-hover)] text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              Wajar
            </button>
          </div>
        )}
      </div>

      {/* Main Table Content (Ergonomis, Auto-Scrollbar, Tanpa Clipping) */}
      <Card className="flex-1 min-h-0 flex flex-col p-0 overflow-hidden">
        <div className="flex-1 min-h-0 overflow-y-auto">
          {/* TAB 1: DOKUMEN DP */}
          {activeTab === 'documents' && (
            <table className="w-full text-sm text-left border-collapse">
              <thead className="sticky top-0 bg-[var(--color-surface)] backdrop-blur z-10 border-b border-[var(--color-border)] text-xs text-[var(--color-muted)] uppercase tracking-wider">
                <tr>
                  <th className="py-2.5 px-3 font-semibold">No. DP</th>
                  <th className="py-2.5 px-3 font-semibold">Tanggal</th>
                  <th className="py-2.5 px-3 font-semibold">Pelanggan</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Usia</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Nominal Total</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Teralokasi</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Sisa DP</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Status</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Indikator</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-[var(--color-text)]">
                {filteredDocuments.length ? (
                  filteredDocuments.map((doc) => (
                    <tr key={doc.kode} className="hover:bg-[var(--color-surface-hover)]/40 transition-colors">
                      <td className="py-2 px-3 font-mono text-xs font-semibold text-[var(--color-primary)]">
                        {doc.kode}
                      </td>
                      <td className="py-2 px-3 text-xs whitespace-nowrap text-[var(--color-text)]">
                        {doc.tanggal}
                      </td>
                      <td className="py-2 px-3 text-xs">
                        <div className="font-semibold text-[var(--color-text)]">{doc.customer_nama || '—'}</div>
                        <div className="text-[11px] text-[var(--color-muted)] font-mono">{doc.customer_kode}</div>
                      </td>
                      <td className="py-2 px-3 text-center font-mono-num text-xs text-[var(--color-muted)] whitespace-nowrap">
                        {doc.age_days} hari
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-xs font-medium text-[var(--color-text)] whitespace-nowrap">
                        {formatRupiah(doc.nominal_total)}
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-xs font-medium text-blue-600 dark:text-blue-400 whitespace-nowrap">
                        {Number(doc.allocated || 0) > 0 ? formatRupiah(doc.allocated) : '—'}
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-xs font-bold text-amber-600 dark:text-amber-400 whitespace-nowrap">
                        {formatRupiah(doc.sisa)}
                      </td>
                      <td className="py-2 px-3 text-center whitespace-nowrap">
                        <span className="text-xs px-2 py-0.5 rounded font-mono font-medium bg-[var(--color-surface-hover)] text-[var(--color-text)] border border-[var(--color-border)]">
                          {doc.anchor_2 || 'OPEN'}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-center whitespace-nowrap">
                        {renderDocBadge(doc.flag)}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="9" className="text-center py-12 text-[var(--color-muted)]">
                      {loading
                        ? 'Sedang memuat data...'
                        : searchQuery || docFilter !== 'ALL'
                        ? 'Tidak ada dokumen yang cocok dengan filter pencarian.'
                        : 'Tidak ada dokumen Uang Muka Pelanggan yang tercatat.'}
                    </td>
                  </tr>
                )}
              </tbody>
              {/* Footer Subtotals */}
              {filteredDocuments.length > 0 && (
                <tfoot>
                  <tr className="border-t-2 border-[var(--color-border)] bg-[var(--color-surface-hover)]/30 font-semibold text-xs">
                    <td colSpan="4" className="py-2 px-3 text-right text-[var(--color-muted)]">
                      Subtotal Ditampilkan ({filteredDocuments.length} dokumen):
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-[var(--color-text)] whitespace-nowrap">
                      {formatRupiah(subtotalDocs.total)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-blue-600 dark:text-blue-400 whitespace-nowrap">
                      {formatRupiah(subtotalDocs.allocated)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-amber-600 dark:text-amber-400 whitespace-nowrap">
                      {formatRupiah(subtotalDocs.sisa)}
                    </td>
                    <td colSpan="2" className="py-2 px-3"></td>
                  </tr>
                </tfoot>
              )}
            </table>
          )}

          {/* TAB 2: REKAPITULASI PELANGGAN */}
          {activeTab === 'customers' && (
            <table className="w-full text-sm text-left border-collapse">
              <thead className="sticky top-0 bg-[var(--color-surface)] backdrop-blur z-10 border-b border-[var(--color-border)] text-xs text-[var(--color-muted)] uppercase tracking-wider">
                <tr>
                  <th className="py-2.5 px-3 font-semibold">Kode Pelanggan</th>
                  <th className="py-2.5 px-3 font-semibold">Nama Pelanggan</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Total Uang Muka</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Total Teralokasi</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Sisa Liabilitas DP</th>
                  <th className="py-2.5 px-3 font-semibold text-center">% Terserap</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-[var(--color-text)]">
                {filteredCustomers.length ? (
                  filteredCustomers.map((c) => {
                    const totalNum = Number(c.total || 0);
                    const allocNum = Number(c.allocated || 0);
                    const ratio = totalNum > 0 ? allocNum / totalNum : 0;
                    return (
                      <tr key={c.customer_kode} className="hover:bg-[var(--color-surface-hover)]/40 transition-colors">
                        <td className="py-2 px-3 font-mono font-semibold text-xs text-[var(--color-primary)]">
                          {c.customer_kode}
                        </td>
                        <td className="py-2 px-3 font-semibold text-xs text-[var(--color-text)]">
                          {c.customer_nama}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-xs font-medium text-[var(--color-text)] whitespace-nowrap">
                          {formatRupiah(c.total)}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-xs font-medium text-blue-600 dark:text-blue-400 whitespace-nowrap">
                          {allocNum > 0 ? formatRupiah(c.allocated) : '—'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-xs font-bold text-amber-600 dark:text-amber-400 whitespace-nowrap">
                          {formatRupiah(c.sisa)}
                        </td>
                        <td className="py-2 px-3 text-center font-mono-num text-xs whitespace-nowrap">
                          <span
                            className={`px-2 py-0.5 rounded font-semibold text-[11px] ${
                              ratio >= 0.75
                                ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30'
                                : 'bg-[var(--color-surface-hover)] text-[var(--color-text)] border border-[var(--color-border)]'
                            }`}
                          >
                            {formatPersen(ratio)}
                          </span>
                        </td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan="6" className="text-center py-12 text-[var(--color-muted)]">
                      {loading
                        ? 'Sedang memuat data...'
                        : searchQuery
                        ? 'Tidak ada pelanggan yang cocok dengan pencarian.'
                        : 'Tidak ada data rekapitulasi pelanggan.'}
                    </td>
                  </tr>
                )}
              </tbody>
              {/* Footer Subtotals */}
              {filteredCustomers.length > 0 && (
                <tfoot>
                  <tr className="border-t-2 border-[var(--color-border)] bg-[var(--color-surface-hover)]/30 font-semibold text-xs">
                    <td colSpan="2" className="py-2 px-3 text-right text-[var(--color-muted)]">
                      Subtotal Ditampilkan ({filteredCustomers.length} pelanggan):
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-[var(--color-text)] whitespace-nowrap">
                      {formatRupiah(subtotalCusts.total)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-blue-600 dark:text-blue-400 whitespace-nowrap">
                      {formatRupiah(subtotalCusts.allocated)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-amber-600 dark:text-amber-400 whitespace-nowrap">
                      {formatRupiah(subtotalCusts.sisa)}
                    </td>
                    <td className="py-2 px-3 text-center text-[var(--color-muted)] font-mono-num">
                      {subtotalCusts.total > 0
                        ? formatPersen(subtotalCusts.allocated / subtotalCusts.total)
                        : '0%'}
                    </td>
                  </tr>
                </tfoot>
              )}
            </table>
          )}

          {/* TAB 3: PENYERAPAN PER PROYEK */}
          {activeTab === 'projects' && (
            <table className="w-full text-sm text-left border-collapse">
              <thead className="sticky top-0 bg-[var(--color-surface)] backdrop-blur z-10 border-b border-[var(--color-border)] text-xs text-[var(--color-muted)] uppercase tracking-wider">
                <tr>
                  <th className="py-2.5 px-3 font-semibold">Pusat Biaya (Cost Center)</th>
                  <th className="py-2.5 px-3 font-semibold">Nama Proyek</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Nilai Kontrak</th>
                  <th className="py-2.5 px-3 font-semibold text-right">DP Diserap</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Rasio DP</th>
                  <th className="py-2.5 px-3 font-semibold text-right">Tagihan Terbit</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Rasio Tagihan</th>
                  <th className="py-2.5 px-3 font-semibold text-center">Status Pemakaian DP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)] text-[var(--color-text)]">
                {filteredProjects.length ? (
                  filteredProjects.map((p) => (
                    <tr key={p.cost_center} className="hover:bg-[var(--color-surface-hover)]/40 transition-colors">
                      <td className="py-2 px-3 font-mono font-semibold text-xs text-[var(--color-primary)]">
                        {p.cost_center}
                      </td>
                      <td className="py-2 px-3 font-semibold text-xs text-[var(--color-text)]">
                        {p.nama || '—'}
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-xs font-medium text-[var(--color-text)] whitespace-nowrap">
                        {formatRupiah(p.nilai_kontrak)}
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-xs font-bold text-amber-600 dark:text-amber-400 whitespace-nowrap">
                        {formatRupiah(p.dp_applied)}
                      </td>
                      <td className="py-2 px-3 text-center font-mono-num text-xs whitespace-nowrap">
                        <span className="font-semibold text-[var(--color-text)]">
                          {formatPersen(p.dp_ratio)}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-right font-mono-num text-xs font-medium text-blue-600 dark:text-blue-400 whitespace-nowrap">
                        {formatRupiah(p.invoiced_value)}
                      </td>
                      <td className="py-2 px-3 text-center font-mono-num text-xs whitespace-nowrap">
                        <span className="font-semibold text-[var(--color-text)]">
                          {formatPersen(p.invoiced_ratio)}
                        </span>
                      </td>
                      <td className="py-2 px-3 text-center whitespace-nowrap">
                        {renderProjectBadge(p.flag)}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="8" className="text-center py-12 text-[var(--color-muted)]">
                      {loading
                        ? 'Sedang memuat data...'
                        : searchQuery || projectFilter !== 'ALL'
                        ? 'Tidak ada proyek yang cocok dengan filter pencarian.'
                        : 'Belum ada alokasi DP ke invoice proyek yang tercatat.'}
                    </td>
                  </tr>
                )}
              </tbody>
              {/* Footer Subtotals */}
              {filteredProjects.length > 0 && (
                <tfoot>
                  <tr className="border-t-2 border-[var(--color-border)] bg-[var(--color-surface-hover)]/30 font-semibold text-xs">
                    <td colSpan="2" className="py-2 px-3 text-right text-[var(--color-muted)]">
                      Subtotal Ditampilkan ({filteredProjects.length} proyek):
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-[var(--color-text)] whitespace-nowrap">
                      {formatRupiah(subtotalProjects.kontrak)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-amber-600 dark:text-amber-400 whitespace-nowrap">
                      {formatRupiah(subtotalProjects.dpApplied)}
                    </td>
                    <td className="py-2 px-3 text-center font-mono-num text-[var(--color-muted)]">
                      {subtotalProjects.kontrak > 0
                        ? formatPersen(subtotalProjects.dpApplied / subtotalProjects.kontrak)
                        : '0%'}
                    </td>
                    <td className="py-2 px-3 text-right font-mono-num text-blue-600 dark:text-blue-400 whitespace-nowrap">
                      {formatRupiah(subtotalProjects.invoiced)}
                    </td>
                    <td className="py-2 px-3 text-center font-mono-num text-[var(--color-muted)]">
                      {subtotalProjects.kontrak > 0
                        ? formatPersen(subtotalProjects.invoiced / subtotalProjects.kontrak)
                        : '0%'}
                    </td>
                    <td className="py-2 px-3"></td>
                  </tr>
                </tfoot>
              )}
            </table>
          )}
        </div>
      </Card>
    </div>
  );
}
