import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback, useMemo } from 'react';
// import { Card, Button, SearchableSelect } from '../components/ui';
import { Button, SearchableSelect } from '../components/ui'; // Card diarsipkan (unused)
import { getLocalDateStr, getLocalMonthStartStr, formatDate } from '../utils/date';
import { getMaterialProcurementReport, downloadMaterialProcurementExcel } from '../api/reports';
import { getProjects } from '../api/project';
import { useToast } from '../context/ToastContext';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) =>
 *   new Intl.NumberFormat('id-ID', {
 *     style: 'currency',
 *     currency: 'IDR',
 *     minimumFractionDigits: 0,
 *     maximumFractionDigits: 0,
 *   }).format(Number(val || 0));
 * ============================================================================== */

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/date]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatDate = (d) => {
 *   if (!d) return '-';
 *   try {
 *     const parts = d.slice(0, 10).split('-');
 *     if (parts.length === 3) {
 *       return `${parts[2]}/${parts[1]}/${parts[0]}`;
 *     }
 *   } catch (_) {}
 *   return d;
 * };
 * ============================================================================== */

export default function MaterialProcurementReportPage() {
  const { toast } = useToast();

  // ── Filters State
  const [startDate, setStartDate] = useState(getLocalMonthStartStr);
  const [endDate, setEndDate] = useState(getLocalDateStr);
  const [costCenter, setCostCenter] = useState('');
  const [selectedItemKode, setSelectedItemKode] = useState('');
  const [search, setSearch] = useState('');

  // ── Tab State: 'tab1_stock' | 'tab2_funding' | 'tab3_matrix'
  const [activeTab, setActiveTab] = useState('tab1_stock');
  // Sub-toggle for Tab 3: 'by-project' | 'by-item'
  const [matrixViewMode, setMatrixViewMode] = useState('by-project');

  // ── Export Modal State
  const [showExportModal, setShowExportModal] = useState(false);
  const [downloading, setDownloading] = useState(false);

  // ── Data State
  const [loading, setLoading] = useState(false);
  const [projects, setProjects] = useState([]);
  const [reportData, setReportData] = useState({
    summary: {
      total_items_catalog: 0,
      total_in_qty: 0,
      total_out_qty: 0,
      net_movement_qty: 0,
      total_belanja: 0,
      total_paid: 0,
      total_unpaid: 0,
      total_projects_count: 0,
    },
    items_catalog: [],
    tab1_stock_ledger: { total_movements: 0, rows: [] },
    tab2_funding_trace: { total_rows: 0, rows: [] },
    tab3_project_matrix: { by_project: [], by_item: [] },
  });

  // Load Daftar Proyek untuk Filter
  useEffect(() => {
    getProjects()
      .then((res) => {
        const raw = Array.isArray(res) ? res : (res?.data || []);
        setProjects([
          { value: '', label: 'Semua Sasaran Proyek / Lokasi' },
          ...raw.map((p) => ({
            value: p.kode,
            label: `${p.kode} — ${p.nama}`,
          })),
        ]);
      })
      .catch((err) => console.error('Gagal memuat daftar proyek:', err));
  }, []);

  // Fetch Report Data
  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getMaterialProcurementReport({
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        cost_center: costCenter || undefined,
        item_kode: selectedItemKode || undefined,
        search: search.trim() || undefined,
      });
      setReportData(res || {
        summary: {
          total_items_catalog: 0,
          total_in_qty: 0,
          total_out_qty: 0,
          net_movement_qty: 0,
          total_belanja: 0,
          total_paid: 0,
          total_unpaid: 0,
          total_projects_count: 0,
        },
        items_catalog: [],
        tab1_stock_ledger: { total_movements: 0, rows: [] },
        tab2_funding_trace: { total_rows: 0, rows: [] },
        tab3_project_matrix: { by_project: [], by_item: [] },
      });
    } catch (err) {
      toast(err.message || 'Gagal memuat laporan mutasi & pengadaan barang', 'error');
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, costCenter, selectedItemKode, search, toast]);

  useEffect(() => {
    // ARCHIVED: loadData();
    const timer = window.setTimeout(() => {
      loadData();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadData]);

  // Options untuk SearchableSelect Item Barang
  const itemOptions = useMemo(() => {
    return [
      { value: '', label: 'Semua Master Item Barang' },
      ...(reportData.items_catalog || []).map((it) => ({
        value: it.kode,
        label: `${it.kode} — ${it.nama} (${it.satuan})`,
      })),
    ];
  }, [reportData.items_catalog]);

  // ── Kalkulasi Total Baris Sajian (Table Footers & Subtotals)
  const tab1Totals = useMemo(() => {
    const rows = reportData?.tab1_stock_ledger?.rows || [];
    let totalIn = 0;
    let totalOut = 0;
    rows.forEach((r) => {
      totalIn += Number(r.qty_in || 0);
      totalOut += Number(r.qty_out || 0);
    });
    const finalBalance = rows.length > 0 ? Number(rows[rows.length - 1].running_balance || 0) : 0;
    return {
      totalIn,
      totalOut,
      finalBalance,
      rowCount: rows.length,
    };
  // ARCHIVED: }, [reportData?.tab1_stock_ledger?.rows]);
  }, [reportData]);

  const tab2Totals = useMemo(() => {
    const rows = reportData?.tab2_funding_trace?.rows || [];
    let totalQty = 0;
    let totalBelanja = 0;
    let totalLunas = 0;
    let totalHutang = 0;
    rows.forEach((r) => {
      totalQty += Number(r.qty || 0);
      const belanja = Number(r.total_belanja || 0);
      totalBelanja += belanja;
      if (r.status_bayar === 'LUNAS') {
        totalLunas += belanja;
      } else {
        totalHutang += belanja;
      }
    });
    return {
      totalQty,
      totalBelanja,
      totalLunas,
      totalHutang,
      rowCount: rows.length,
    };
  // ARCHIVED: }, [reportData?.tab2_funding_trace?.rows]);
  }, [reportData]);

  const tab3Totals = useMemo(() => {
    const byProject = reportData?.tab3_project_matrix?.by_project || [];
    const byItem = reportData?.tab3_project_matrix?.by_item || [];
    const totalBiayaProyek = byProject.reduce((acc, p) => acc + Number(p.total_biaya || 0), 0);
    const totalProcuredNominal = byItem.reduce((acc, it) => acc + Number(it.total_procured_nominal || 0), 0);
    return {
      totalBiayaProyek,
      totalProcuredNominal,
      projectCount: byProject.length,
      itemCount: byItem.length,
    };
  // ARCHIVED: }, [reportData?.tab3_project_matrix]);
  }, [reportData]);

  // Handle Export Excel
  const executeExportExcel = async (exportMode) => {
    setDownloading(true);
    setShowExportModal(false);
    try {
      await downloadMaterialProcurementExcel({
        export_mode: exportMode,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        cost_center: costCenter || undefined,
        item_kode: selectedItemKode || undefined,
        search: search.trim() || undefined,
      });
      toast('Berkas Excel berhasil diunduh', 'success');
    } catch (err) {
      toast(err.message || 'Gagal mengunduh berkas Excel', 'error');
    } finally {
      setDownloading(false);
    }
  };

  const handleResetFilters = () => {
    setStartDate(getLocalMonthStartStr());
    setEndDate(getLocalDateStr());
    setCostCenter('');
    setSelectedItemKode('');
    setSearch('');
  };

  const inputClass =
    'w-full px-3 py-1.5 text-xs rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] text-[var(--color-text)] focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] transition-all';

  return (
    <div className="h-full flex flex-col gap-3.5 p-4 min-h-0 bg-[var(--color-bg-page)] text-[var(--color-text)] overflow-hidden select-none">
      {/* ── HEADER HALAMAN & TOMBOL EKSPOR ── */}
      <div className="shrink-0 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--color-border)] pb-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xl">📦</span>
            <h1 className="text-lg font-bold tracking-tight text-[var(--color-text)]">
              REP-12 — Mutasi Stok & Jejak Pengadaan Barang
            </h1>
          </div>
          <p className="text-xs text-[var(--color-muted)] mt-0.5">
            Pelacakan presisi kartu mutasi fisik (running balance), audit jejak kantong dana pembayar, dan sebaran material per proyek.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={loadData}
            disabled={loading}
            title="Muat ulang data"
          >
            {loading ? 'Memuat...' : '🔄 Segarkan'}
          </Button>
          <Button
            size="sm"
            onClick={() => setShowExportModal(true)}
            disabled={downloading}
            className="bg-emerald-600 hover:bg-emerald-700 text-white font-semibold flex items-center gap-1.5"
          >
            <span>📊</span>
            <span>{downloading ? 'Mengunduh...' : 'Unduh Excel'}</span>
          </Button>
        </div>
      </div>

      {/* ── FILTER TERPADU (TANGGAL, ITEM, PROYEK, PENCARIAN) ── */}
      <div className="shrink-0 p-3 bg-[var(--color-card)] rounded-xl border border-[var(--color-border)] shadow-sm space-y-2.5">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-12 gap-2.5 items-end">
          <div className="md:col-span-2">
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
              Dari Tanggal
            </label>
            <input
              type="date"
              className={inputClass}
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
              Sampai Tanggal
            </label>
            <input
              type="date"
              className={inputClass}
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </div>

          <div className="md:col-span-3">
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
              Filter Item Barang
            </label>
            <SearchableSelect
              value={selectedItemKode}
              onChange={(val) => setSelectedItemKode(val || '')}
              placeholder="-- Semua Item Barang --"
              options={itemOptions}
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
              Sasaran Proyek
            </label>
            <SearchableSelect
              value={costCenter}
              onChange={(val) => setCostCenter(val || '')}
              placeholder="-- Semua Proyek --"
              options={projects}
            />
          </div>

          <div className="md:col-span-3">
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-[var(--color-muted)] mb-1">
              Cari Transaksi / Pihak
            </label>
            <div className="flex gap-1.5">
              <input
                type="text"
                className={inputClass}
                placeholder="Kata kunci item / rekanan..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && loadData()}
              />
              <Button variant="secondary" size="sm" onClick={handleResetFilters} title="Reset Filter">
                Reset
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* ── NAVIGASI 3 TAB TERPADU ── */}
      <div className="shrink-0 flex items-center justify-between border-b border-[var(--color-border)]">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setActiveTab('tab1_stock')}
            className={`px-3 py-2 text-xs font-semibold border-b-2 transition-all flex items-center gap-1.5 ${
              activeTab === 'tab1_stock'
                ? 'border-[var(--color-primary)] text-[var(--color-primary)] bg-[var(--color-bg)]'
                : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
            }`}
          >
            <span>📈</span>
            <span>Tab 1: Kartu Mutasi Stok Fisik</span>
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-[var(--color-surface-hover)] font-mono-num">
              {reportData.tab1_stock_ledger.rows.length}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('tab2_funding')}
            className={`px-3 py-2 text-xs font-semibold border-b-2 transition-all flex items-center gap-1.5 ${
              activeTab === 'tab2_funding'
                ? 'border-[var(--color-primary)] text-[var(--color-primary)] bg-[var(--color-bg)]'
                : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
            }`}
          >
            <span>💳</span>
            <span>Tab 2: Audit Jejak Pembeli & Sumber Dana</span>
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-[var(--color-surface-hover)] font-mono-num">
              {reportData.tab2_funding_trace.rows.length}
            </span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab('tab3_matrix')}
            className={`px-3 py-2 text-xs font-semibold border-b-2 transition-all flex items-center gap-1.5 ${
              activeTab === 'tab3_matrix'
                ? 'border-[var(--color-primary)] text-[var(--color-primary)] bg-[var(--color-bg)]'
                : 'border-transparent text-[var(--color-muted)] hover:text-[var(--color-text)]'
            }`}
          >
            <span>🏗️</span>
            <span>Tab 3: Matriks Konsumsi Proyek</span>
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-[var(--color-surface-hover)] font-mono-num">
              {reportData.tab3_project_matrix.by_project.length} Proyek
            </span>
          </button>
        </div>

        {activeTab === 'tab3_matrix' && (
          <div className="flex items-center gap-1 p-1 bg-[var(--color-surface-hover)] rounded-lg text-[11px]">
            <button
              type="button"
              onClick={() => setMatrixViewMode('by-project')}
              className={`px-2 py-0.5 rounded font-medium transition-all ${
                matrixViewMode === 'by-project'
                  ? 'bg-[var(--color-primary)] text-white'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              🏢 Per Proyek
            </button>
            <button
              type="button"
              onClick={() => setMatrixViewMode('by-item')}
              className={`px-2 py-0.5 rounded font-medium transition-all ${
                matrixViewMode === 'by-item'
                  ? 'bg-[var(--color-primary)] text-white'
                  : 'text-[var(--color-muted)] hover:text-[var(--color-text)]'
              }`}
            >
              📦 Per Item Barang
            </button>
          </div>
        )}
      </div>

      {/* ── AREA KONTEN TABEL (AUTO SCROLLBAR & NO CLIPPING) ── */}
      <div className="flex-1 min-h-0 bg-[var(--color-card)] rounded-xl border border-[var(--color-border)] overflow-hidden shadow-sm flex flex-col">
        {loading ? (
          <div className="flex-1 flex flex-col items-center justify-center gap-2 text-xs text-[var(--color-muted)]">
            <span className="animate-spin text-2xl">⏳</span>
            <span>Memuat data mutasi & logistik barang...</span>
          </div>
        ) : activeTab === 'tab1_stock' ? (
          /* ══════════════════════════════════════════════════════════════════
             TAB 1: KARTU MUTASI STOK FISIK MURNI (RUNNING BALANCE)
             ══════════════════════════════════════════════════════════════════ */
          reportData.tab1_stock_ledger.rows.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-xs text-[var(--color-muted)]">
              <span className="text-3xl mb-2">📋</span>
              <p className="font-semibold text-sm text-[var(--color-text)]">Tidak Ada Riwayat Mutasi Barang</p>
              <p className="max-w-md mt-1">
                Tidak ditemukan transaksi keluar/masuk barang fisik pada filter periode atau item yang Anda pilih.
              </p>
            </div>
          ) : (
            <div className="flex-1 min-h-0 overflow-y-auto overflow-x-auto custom-scrollbar">
              <table className="w-full text-xs min-w-[1250px] border-collapse">
                <thead className="bg-[var(--color-bg-secondary)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider sticky top-0 z-10 border-b border-[var(--color-border)] shadow-sm">
                  <tr>
                    <th className="py-2.5 px-3 text-center w-12 font-semibold">#</th>
                    <th className="py-2.5 px-3 text-left w-24 font-semibold">Tanggal</th>
                    <th className="py-2.5 px-3 text-left w-36 font-semibold">No. Dokumen</th>
                    <th className="py-2.5 px-3 text-left w-32 font-semibold">No. Bukti / SJ</th>
                    <th className="py-2.5 px-3 text-left w-36 font-semibold">Arah Mutasi</th>
                    <th className="py-2.5 px-3 text-left w-52 font-semibold">Pihak Terkait (Vendor / Proyek / Pelanggan)</th>
                    <th className="py-2.5 px-3 text-left min-w-[200px] font-semibold">Nama Barang</th>
                    <th className="py-2.5 px-3 text-right w-24 font-semibold text-blue-600 dark:text-blue-400">Masuk (Qty)</th>
                    <th className="py-2.5 px-3 text-right w-24 font-semibold text-amber-600 dark:text-amber-400">Keluar (Qty)</th>
                    <th className="py-2.5 px-3 text-right w-28 font-semibold text-emerald-600 dark:text-emerald-400">Saldo Akhir</th>
                    <th className="py-2.5 px-3 text-left w-16 font-semibold">Satuan</th>
                    <th className="py-2.5 px-3 text-left w-48 font-semibold">Uraian / Catatan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {reportData.tab1_stock_ledger.rows.map((row, idx) => {
                    const isIn = row.direction === 'IN';
                    return (
                      <tr
                        key={`${row.doc_no}-${idx}`}
                        className="hover:bg-[var(--color-bg)] transition-colors align-middle"
                      >
                        <td className="py-2 px-3 text-center font-mono-num text-[var(--color-muted)] text-[11px]">
                          {idx + 1}
                        </td>
                        <td className="py-2 px-3 font-mono-num text-[var(--color-text)] whitespace-nowrap">
                          {formatDate(row.tanggal)}
                        </td>
                        <td className="py-2 px-3 font-mono-num font-semibold text-[var(--color-text)] whitespace-nowrap">
                          {row.doc_no}
                        </td>
                        <td className="py-2 px-3 font-mono-num text-[var(--color-muted)] text-[11px] whitespace-nowrap">
                          {row.ref_no || '-'}
                        </td>
                        <td className="py-2 px-3 whitespace-nowrap">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold border ${
                              isIn
                                ? 'bg-blue-500/10 text-blue-700 dark:text-blue-300 border-blue-500/20'
                                : row.party_type === 'PROJECT'
                                ? 'bg-purple-500/10 text-purple-700 dark:text-purple-300 border-purple-500/20'
                                : 'bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/20'
                            }`}
                          >
                            <span>{isIn ? '📥' : row.party_type === 'PROJECT' ? '🏗️' : '📤'}</span>
                            <span>{row.direction_label}</span>
                          </span>
                        </td>
                        <td className="py-2 px-3 font-medium text-[var(--color-text)] truncate max-w-[200px]" title={row.party_name}>
                          {row.party_name}
                        </td>
                        <td className="py-2 px-3">
                          <div className="font-semibold text-[var(--color-text)]">{row.item_nama}</div>
                          <div className="text-[10px] text-[var(--color-muted)] font-mono-num">{row.item_kode}</div>
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-semibold text-blue-600 dark:text-blue-400">
                          {row.qty_in > 0 ? Number(row.qty_in).toLocaleString('id-ID') : '-'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-semibold text-amber-600 dark:text-amber-400">
                          {row.qty_out > 0 ? Number(row.qty_out).toLocaleString('id-ID') : '-'}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-500/5">
                          {Number(row.running_balance).toLocaleString('id-ID')}
                        </td>
                        <td className="py-2 px-3 text-left text-[var(--color-muted)] uppercase text-[11px]">
                          {row.satuan}
                        </td>
                        <td className="py-2 px-3 text-[var(--color-muted)] truncate max-w-[190px]" title={row.description}>
                          {row.description}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
                <tfoot className="bg-[var(--color-bg-secondary)] font-semibold border-t-2 border-[var(--color-border)] sticky bottom-0 z-10 shadow-md">
                  <tr>
                    <td colSpan={7} className="py-2.5 px-3 text-right uppercase tracking-wider text-[11px] text-[var(--color-text)]">
                      Total Pergerakan ({tab1Totals.rowCount.toLocaleString('id-ID')} Baris):
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-num text-blue-600 dark:text-blue-400 font-bold">
                      {tab1Totals.totalIn.toLocaleString('id-ID')}
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-num text-amber-600 dark:text-amber-400 font-bold">
                      {tab1Totals.totalOut.toLocaleString('id-ID')}
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-num font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-500/10">
                      {tab1Totals.finalBalance.toLocaleString('id-ID')}
                    </td>
                    <td colSpan={2} className="py-2.5 px-3 text-left text-[11px] text-[var(--color-muted)]">
                      {selectedItemKode ? 'Saldo Akhir Periode' : 'Saldo Akhir Mutasi'}
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>
          )
        ) : activeTab === 'tab2_funding' ? (
          /* ══════════════════════════════════════════════════════════════════
             TAB 2: AUDIT JEJAK PENGADAAN & ASAL KANTONG DANA PEMBAYAR
             ══════════════════════════════════════════════════════════════════ */
          reportData.tab2_funding_trace.rows.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-xs text-[var(--color-muted)]">
              <span className="text-3xl mb-2">💳</span>
              <p className="font-semibold text-sm text-[var(--color-text)]">Tidak Ada Data Pengadaan Pembelian</p>
              <p className="max-w-md mt-1">
                Tidak ada faktur pembelian barang fisik pada periode yang Anda filter.
              </p>
            </div>
          ) : (
            <div className="flex-1 min-h-0 overflow-y-auto overflow-x-auto custom-scrollbar">
              <table className="w-full text-xs min-w-[1300px] border-collapse">
                <thead className="bg-[var(--color-bg-secondary)] text-[var(--color-muted)] text-[11px] uppercase tracking-wider sticky top-0 z-10 border-b border-[var(--color-border)] shadow-sm">
                  <tr>
                    <th className="py-2.5 px-3 text-center w-12 font-semibold">#</th>
                    <th className="py-2.5 px-3 text-left w-24 font-semibold">Tgl Faktur</th>
                    <th className="py-2.5 px-3 text-left w-36 font-semibold">No. Faktur Beli</th>
                    <th className="py-2.5 px-3 text-left w-32 font-semibold">No. Bukti / Nota</th>
                    <th className="py-2.5 px-3 text-left w-48 font-semibold">Pemasok / Toko</th>
                    <th className="py-2.5 px-3 text-left min-w-[200px] font-semibold">Nama Barang</th>
                    <th className="py-2.5 px-3 text-right w-20 font-semibold">Qty</th>
                    <th className="py-2.5 px-3 text-left w-16 font-semibold">Satuan</th>
                    <th className="py-2.5 px-3 text-right w-28 font-semibold">Harga Satuan</th>
                    <th className="py-2.5 px-3 text-right w-32 font-semibold">Total Belanja</th>
                    <th className="py-2.5 px-3 text-left w-44 font-semibold">Alokasi Proyek</th>
                    <th className="py-2.5 px-3 text-left min-w-[220px] font-semibold text-[var(--color-primary)]">Pelaku Pembayar / Kantong Dana</th>
                    <th className="py-2.5 px-3 text-center w-28 font-semibold">Status Bayar</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {reportData.tab2_funding_trace.rows.map((row, idx) => {
                    const isLunas = row.status_bayar === 'LUNAS';
                    const isBank = row.buyer_type === 'BANK';
                    const isPerson = row.buyer_type === 'EMPLOYEE' || row.buyer_type === 'WORKER';
                    const isDp = row.buyer_type === 'VENDOR_DP';

                    return (
                      <tr
                        key={`${row.doc_no}-${idx}`}
                        className="hover:bg-[var(--color-bg)] transition-colors align-middle"
                      >
                        <td className="py-2 px-3 text-center font-mono-num text-[var(--color-muted)] text-[11px]">
                          {idx + 1}
                        </td>
                        <td className="py-2 px-3 font-mono-num text-[var(--color-text)] whitespace-nowrap">
                          {formatDate(row.tanggal)}
                        </td>
                        <td className="py-2 px-3 font-mono-num font-semibold text-[var(--color-text)] whitespace-nowrap">
                          {row.doc_no}
                        </td>
                        <td className="py-2 px-3 font-mono-num text-[11px] text-[var(--color-muted)] whitespace-nowrap">
                          {row.invoice_no !== row.doc_no ? row.invoice_no : '-'}
                        </td>
                        <td className="py-2 px-3 font-medium text-[var(--color-text)] truncate max-w-[190px]" title={row.vendor_nama}>
                          {row.vendor_nama}
                        </td>
                        <td className="py-2 px-3">
                          <div className="font-semibold text-[var(--color-text)]">{row.item_nama}</div>
                          {row.description && row.description !== row.item_nama && (
                            <div className="text-[11px] text-[var(--color-muted)] truncate max-w-[260px]" title={row.description}>
                              {row.description}
                            </div>
                          )}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-semibold text-[var(--color-text)]">
                          {Number(row.qty).toLocaleString('id-ID')}
                        </td>
                        <td className="py-2 px-3 text-left text-[var(--color-muted)] uppercase text-[11px]">
                          {row.satuan}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num text-[var(--color-muted)]">
                          {formatRp(row.unit_price)}
                        </td>
                        <td className="py-2 px-3 text-right font-mono-num font-bold text-[var(--color-text)]">
                          {formatRp(row.total_belanja)}
                        </td>
                        <td className="py-2 px-3">
                          {row.cost_center_kode ? (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-purple-500/10 text-purple-700 dark:text-purple-300 border border-purple-500/20 max-w-[160px] truncate" title={row.cost_center_nama}>
                              <span>🏗️</span>
                              <span className="truncate">{row.cost_center_nama}</span>
                            </span>
                          ) : (
                            <span className="text-[var(--color-muted)] text-[11px] italic">
                              Gudang / Non-Proyek
                            </span>
                          )}
                        </td>
                        <td className="py-2 px-3">
                          <span
                            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold border ${
                              isBank
                                ? 'bg-blue-500/10 text-blue-700 dark:text-blue-300 border-blue-500/25'
                                : isPerson
                                ? 'bg-indigo-500/10 text-indigo-700 dark:text-indigo-300 border-indigo-500/25'
                                : isDp
                                ? 'bg-teal-500/10 text-teal-700 dark:text-teal-300 border-teal-500/25'
                                : row.buyer_type === 'UNPAID'
                                ? 'bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/25'
                                : 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/25'
                            }`}
                          >
                            <span>{isBank ? '🏦' : isPerson ? '👤' : isDp ? '🎟️' : row.buyer_type === 'UNPAID' ? '⏳' : '🏢'}</span>
                            <span className="font-medium">{row.buyer_actor}</span>
                          </span>
                        </td>
                        <td className="py-2 px-3 text-center">
                          <span
                            className={`inline-block px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                              isLunas
                                ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border border-emerald-500/20'
                                : 'bg-rose-500/10 text-rose-700 dark:text-rose-300 border border-rose-500/20'
                            }`}
                          >
                            {row.status_bayar}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
                <tfoot className="bg-[var(--color-bg-secondary)] font-semibold border-t-2 border-[var(--color-border)] sticky bottom-0 z-10 shadow-md">
                  <tr>
                    <td colSpan={6} className="py-2.5 px-3 text-right uppercase tracking-wider text-[11px] text-[var(--color-text)]">
                      Total Pengadaan Barang ({tab2Totals.rowCount.toLocaleString('id-ID')} Faktur):
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-num text-[var(--color-text)] font-bold">
                      {tab2Totals.totalQty.toLocaleString('id-ID')}
                    </td>
                    <td colSpan={2} className="py-2.5 px-3 text-right text-[11px] text-[var(--color-muted)]">
                      Total Nilai:
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono-num font-bold text-[var(--color-primary)] text-sm bg-[var(--color-primary)]/10">
                      {formatRp(tab2Totals.totalBelanja)}
                    </td>
                    <td colSpan={3} className="py-2.5 px-3 text-left text-[11px] text-[var(--color-muted)]">
                      <div className="flex items-center gap-3">
                        <span className="text-emerald-600 dark:text-emerald-400 font-mono-num">
                          Lunas: {formatRp(tab2Totals.totalLunas)}
                        </span>
                        {tab2Totals.totalHutang > 0 && (
                          <span className="text-rose-600 dark:text-rose-400 font-mono-num">
                            Hutang: {formatRp(tab2Totals.totalHutang)}
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>
          )
        ) : (
          /* ══════════════════════════════════════════════════════════════════
             TAB 3: MATRIKS KONSUMSI PROYEK (DUA ARAH: BY PROJECT / BY ITEM)
             ══════════════════════════════════════════════════════════════════ */
          matrixViewMode === 'by-project' ? (
            /* MODE 3A: PER-PROYEK */
            reportData.tab3_project_matrix.by_project.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-xs text-[var(--color-muted)]">
                <span className="text-3xl mb-2">🏗️</span>
                <p className="font-semibold text-sm text-[var(--color-text)]">Belum Ada Alokasi Material ke Proyek</p>
              </div>
            ) : (
              <div className="flex-1 min-h-0 overflow-y-auto custom-scrollbar p-4 space-y-3">
                <div className="flex items-center justify-between p-2.5 px-3 bg-[var(--color-bg-secondary)] rounded-lg border border-[var(--color-border)] text-xs">
                  <span className="font-semibold text-[var(--color-text)]">
                    Total Konsumsi Proyek Terdata: <span className="font-bold text-[var(--color-primary)] font-mono-num">{formatRp(tab3Totals.totalBiayaProyek)}</span>
                  </span>
                  <span className="text-[var(--color-muted)] font-mono-num">
                    {tab3Totals.projectCount} Proyek Aktif
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {reportData.tab3_project_matrix.by_project.map((prj) => (
                    <div
                      key={prj.cost_center_kode}
                      className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] shadow-sm flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2 mb-3">
                          <div>
                            <div className="text-xs font-bold text-[var(--color-text)] flex items-center gap-1.5">
                              <span>🏗️</span>
                              <span>{prj.cost_center_nama}</span>
                            </div>
                            <div className="text-[11px] text-[var(--color-muted)] font-mono-num mt-0.5">
                              Kode: {prj.cost_center_kode} • {prj.total_item_count} Jenis Barang
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="text-[10px] uppercase font-semibold text-[var(--color-muted)]">
                              Total Biaya
                            </div>
                            <div className="text-sm font-bold font-mono-num text-[var(--color-primary)]">
                              {formatRp(prj.total_biaya)}
                            </div>
                          </div>
                        </div>

                        {/* Rincian Item di dalam Proyek */}
                        <div className="space-y-1.5 max-h-48 overflow-y-auto custom-scrollbar pr-1">
                          {prj.items.map((itm, idx) => (
                            <div
                              key={`${itm.item_kode}-${idx}`}
                              className="p-2 rounded-lg bg-[var(--color-card)] border border-[var(--color-border)]/60 flex items-center justify-between text-xs"
                            >
                              <div>
                                <span className="font-semibold text-[var(--color-text)]">{itm.item_nama}</span>
                                <div className="text-[10px] text-[var(--color-muted)] font-mono-num">
                                  {itm.item_kode} • {itm.count} kali pengadaan
                                </div>
                              </div>
                              <div className="text-right">
                                <span className="font-mono-num font-bold text-[var(--color-text)]">
                                  {Number(itm.total_qty).toLocaleString('id-ID')} {itm.satuan}
                                </span>
                                <div className="text-[11px] font-mono-num text-[var(--color-muted)]">
                                  {formatRp(itm.total_nominal)}
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )
          ) : (
            /* MODE 3B: PER-ITEM BARANG */
            reportData.tab3_project_matrix.by_item.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center p-8 text-center text-xs text-[var(--color-muted)]">
                <span className="text-3xl mb-2">📦</span>
                <p className="font-semibold text-sm text-[var(--color-text)]">Belum Ada Data Sebaran Item</p>
              </div>
            ) : (
              <div className="flex-1 min-h-0 overflow-y-auto custom-scrollbar p-4 space-y-3">
                <div className="flex items-center justify-between p-2.5 px-3 bg-[var(--color-bg-secondary)] rounded-lg border border-[var(--color-border)] text-xs">
                  <span className="font-semibold text-[var(--color-text)]">
                    Total Belanja Item Tersebar: <span className="font-bold text-[var(--color-primary)] font-mono-num">{formatRp(tab3Totals.totalProcuredNominal)}</span>
                  </span>
                  <span className="text-[var(--color-muted)] font-mono-num">
                    {tab3Totals.itemCount} Jenis Barang
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {reportData.tab3_project_matrix.by_item.map((itm) => (
                    <div
                      key={itm.item_kode}
                      className="p-4 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] shadow-sm flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-2 mb-3">
                          <div>
                            <div className="text-xs font-bold text-[var(--color-text)] flex items-center gap-1.5">
                              <span>📦</span>
                              <span>{itm.item_nama}</span>
                            </div>
                            <div className="text-[11px] text-[var(--color-muted)] font-mono-num mt-0.5">
                              Kode: {itm.item_kode} • Total Dibeli: {Number(itm.total_procured_qty).toLocaleString('id-ID')} {itm.satuan}
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="text-[10px] uppercase font-semibold text-[var(--color-muted)]">
                              Total Belanja
                            </div>
                            <div className="text-sm font-bold font-mono-num text-[var(--color-primary)]">
                              {formatRp(itm.total_procured_nominal)}
                            </div>
                          </div>
                        </div>

                        {/* Sebaran Proyek Pemakai Item Ini */}
                        <div className="space-y-1.5 max-h-48 overflow-y-auto custom-scrollbar pr-1">
                          {itm.project_allocations.map((pr, idx) => (
                            <div
                              key={`${pr.cost_center_kode}-${idx}`}
                              className="p-2 rounded-lg bg-[var(--color-card)] border border-[var(--color-border)]/60 flex items-center justify-between text-xs"
                            >
                              <div className="flex items-center gap-2">
                                <span className="px-1.5 py-0.5 bg-purple-500/10 text-purple-700 dark:text-purple-300 rounded font-mono-num text-[10px] font-bold">
                                  {pr.pct}%
                                </span>
                                <div>
                                  <span className="font-semibold text-[var(--color-text)]">{pr.cost_center_nama}</span>
                                  <div className="text-[10px] text-[var(--color-muted)] font-mono-num">
                                    {pr.cost_center_kode}
                                  </div>
                                </div>
                              </div>
                              <div className="text-right">
                                <span className="font-mono-num font-bold text-[var(--color-text)]">
                                  {Number(pr.qty).toLocaleString('id-ID')} {itm.satuan}
                                </span>
                                <div className="text-[11px] font-mono-num text-[var(--color-muted)]">
                                  {formatRp(pr.total_nominal)}
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )
          )
        )}
      </div>

      {/* ── MODAL PILIHAN FORMAT EKSPOR EXCEL ── */}
      {showExportModal && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-2xl shadow-xl max-w-md w-full p-5 space-y-4 animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between border-b border-[var(--color-border)] pb-3">
              <div className="flex items-center gap-2">
                <span className="text-xl">📊</span>
                <h3 className="text-sm font-bold text-[var(--color-text)]">
                  Pilihan Unduh Berkas Excel
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setShowExportModal(false)}
                className="text-[var(--color-muted)] hover:text-[var(--color-text)] text-sm font-bold"
              >
                ✕
              </button>
            </div>

            <p className="text-xs text-[var(--color-muted)] leading-relaxed">
              Silakan pilih format laporan Excel yang ingin Anda unduh:
            </p>

            <div className="space-y-2.5">
              <button
                type="button"
                onClick={() => executeExportExcel('ALL')}
                className="w-full p-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] hover:border-[var(--color-primary)] hover:bg-[var(--color-surface-hover)] text-left transition-all flex items-start gap-3 group"
              >
                <span className="text-xl mt-0.5">📑</span>
                <div>
                  <div className="text-xs font-bold text-[var(--color-text)] group-hover:text-[var(--color-primary)]">
                    1. Unduh Lengkap (Semua 3 Tab)
                  </div>
                  <div className="text-[11px] text-[var(--color-muted)] mt-0.5">
                    Satu berkas Excel berisi 3 Sheet: Kartu Mutasi Stok, Jejak Pembeli & Sumber Dana, dan Matriks Konsumsi Proyek.
                  </div>
                </div>
              </button>

              <button
                type="button"
                onClick={() =>
                  executeExportExcel(
                    activeTab === 'tab1_stock' ? 'TAB1' : activeTab === 'tab2_funding' ? 'TAB2' : 'TAB3'
                  )
                }
                className="w-full p-3 rounded-xl border border-[var(--color-border)] bg-[var(--color-bg)] hover:border-[var(--color-primary)] hover:bg-[var(--color-surface-hover)] text-left transition-all flex items-start gap-3 group"
              >
                <span className="text-xl mt-0.5">📄</span>
                <div>
                  <div className="text-xs font-bold text-[var(--color-text)] group-hover:text-[var(--color-primary)]">
                    2. Unduh Tab Aktif Saat Ini
                  </div>
                  <div className="text-[11px] text-[var(--color-muted)] mt-0.5">
                    Hanya mengunduh data tabel pada tab{' '}
                    <strong className="text-[var(--color-text)]">
                      {activeTab === 'tab1_stock'
                        ? 'Kartu Mutasi Stok'
                        : activeTab === 'tab2_funding'
                        ? 'Jejak Pembeli & Sumber Dana'
                        : 'Matriks Konsumsi Proyek'}
                    </strong>.
                  </div>
                </div>
              </button>
            </div>

            <div className="pt-2 flex justify-end">
              <Button variant="secondary" size="sm" onClick={() => setShowExportModal(false)}>
                Batal
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
