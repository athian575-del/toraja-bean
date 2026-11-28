import { useState, useEffect, useCallback, useMemo } from 'react';
import { Card, DataTable, Button, KpiCard } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { formatRp } from '../utils/format';
import { getRabProjects } from '../api/rab';
import { getRabRealizationReport } from '../api/purchase_order';

const formatSen = (sen) => formatRp(Number(sen || 0) / 100);

const FLAG_STYLES = {
  OVER: 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border-rose-300 dark:border-rose-800',
  RISK: 'bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-800',
  OK: 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800',
};

const TIPE_STYLES = {
  BAHAN: 'bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800',
  JASA: 'bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800',
  ALAT: 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700',
};

export default function RabRealizationReportPage() {
  const { toast } = useToast();
  const [projects, setProjects] = useState([]);
  const [projectsLoading, setProjectsLoading] = useState(true);
  const [selectedProjectKode, setSelectedProjectKode] = useState('');
  const [filterTipe, setFilterTipe] = useState('');
  const [filterFlag, setFilterFlag] = useState('');
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setProjectsLoading(true);
    getRabProjects()
      .then((res) => {
        const list = Array.isArray(res) ? res : (res?.data || []);
        setProjects(list);
        if (list.length > 0) {
          setSelectedProjectKode((prev) => prev || list[0].kode);
        }
      })
      .catch((e) => toast(e?.message || 'Gagal memuat daftar proyek RAB', 'error'))
      .finally(() => setProjectsLoading(false));
  }, [toast]);

  const loadReport = useCallback(async (projectKode) => {
    if (!projectKode) {
      setReport(null);
      return;
    }
    setLoading(true);
    try {
      const res = await getRabRealizationReport(projectKode);
      setReport(res || null);
    } catch (e) {
      toast(e?.message || 'Gagal memuat laporan realisasi RAB', 'error');
      setReport(null);
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    if (selectedProjectKode) {
      loadReport(selectedProjectKode);
    }
  }, [selectedProjectKode, loadReport]);

  const components = useMemo(() => report?.components || [], [report]);
  const total = report?.total || {
    pagu: 0,
    komitmen_po: 0,
    komitmen_sisa_po: 0,
    realisasi_invoice: 0,
    realisasi_petty_cash: 0,
    realisasi_total: 0,
    eksposur_total: 0,
  };

  const filteredComponents = useMemo(() => {
    return components.filter((row) => {
      if (filterTipe && String(row.tipe || '').toUpperCase() !== filterTipe) return false;
      if (filterFlag && String(row.flag || '').toUpperCase() !== filterFlag) return false;
      return true;
    });
  }, [components, filterTipe, filterFlag]);

  const totalDeviasi = Number(total.realisasi_total || 0) - Number(total.pagu || 0);
  const isExposureOverPagu = Number(total.eksposur_total || 0) > Number(total.pagu || 0);

  const columns = [
    {
      key: 'komponen_kode',
      label: 'Komponen',
      width: '240px',
      render: (_, row) => (
        <div className="space-y-1">
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="font-mono font-semibold text-xs text-[var(--color-primary)]">
              {row.komponen_kode}
            </span>
            {row.tipe && (
              <span className={`inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-semibold border ${TIPE_STYLES[String(row.tipe).toUpperCase()] || TIPE_STYLES.ALAT}`}>
                {row.tipe}
              </span>
            )}
          </div>
          <div className="text-xs font-medium text-[var(--color-text)]">{row.uraian || '-'}</div>
          {row.inv_item_kode && (
            <div className="text-[11px] font-mono text-[var(--color-muted)]">
              Item: {row.inv_item_kode}
            </div>
          )}
        </div>
      ),
    },
    {
      key: 'pagu',
      label: 'Pagu RAB',
      render: (v) => <div className="text-right font-mono-num font-medium">{formatSen(v)}</div>,
    },
    {
      key: 'komitmen_po',
      label: 'Komitmen PO',
      render: (v) => <div className="text-right font-mono-num">{formatSen(v)}</div>,
    },
    {
      key: 'komitmen_sisa_po',
      label: 'Sisa PO',
      render: (v) => <div className="text-right font-mono-num text-[var(--color-muted)]">{formatSen(v)}</div>,
    },
    {
      key: 'realisasi_invoice',
      label: 'Realisasi Faktur',
      render: (v) => <div className="text-right font-mono-num">{formatSen(v)}</div>,
    },
    {
      key: 'realisasi_petty_cash',
      label: 'Realisasi Kas Kecil',
      render: (v) => <div className="text-right font-mono-num">{formatSen(v)}</div>,
    },
    {
      key: 'realisasi_total',
      label: 'Realisasi Total',
      render: (v) => <div className="text-right font-mono-num font-semibold">{formatSen(v)}</div>,
    },
    {
      key: 'eksposur_total',
      label: 'Eksposur Total',
      render: (v) => <div className="text-right font-mono-num font-semibold">{formatSen(v)}</div>,
    },
    {
      key: 'deviasi_pagu_vs_realisasi',
      label: 'Deviasi (Realisasi - Pagu)',
      render: (v) => {
        const val = Number(v || 0);
        const colorCls = val > 0 ? 'text-[var(--color-red)]' : 'text-[var(--color-green-dark)]';
        return (
          <div className={`text-right font-mono-num font-semibold ${colorCls}`}>
            {val > 0 ? `+${formatSen(val)}` : formatSen(val)}
          </div>
        );
      },
    },
    {
      key: 'flag',
      label: 'Status',
      width: '90px',
      render: (v) => {
        const flagKey = String(v || 'OK').toUpperCase();
        const badgeCls = FLAG_STYLES[flagKey] || FLAG_STYLES.OK;
        return (
          <div className="text-center">
            <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold border ${badgeCls}`}>
              {flagKey}
            </span>
          </div>
        );
      },
    },
  ];

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--color-text)]">
            Realisasi RAB vs PO &amp; Faktur
          </h1>
          <p className="text-sm text-[var(--color-muted)] mt-0.5">
            Pemantauan tiga-tingkat: Pagu RAB, Komitmen PO, Realisasi Invoice &amp; Kas Kecil — REP-14
          </p>
        </div>
        <Button
          variant="secondary"
          onClick={() => loadReport(selectedProjectKode)}
          loading={loading}
          disabled={!selectedProjectKode}
        >
          Muat Ulang
        </Button>
      </div>

      {/* Filter Bar */}
      <Card padding="sm">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
          <div className="md:col-span-6">
            <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
              Proyek RAB
            </label>
            <select
              className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]"
              value={selectedProjectKode}
              onChange={(e) => setSelectedProjectKode(e.target.value)}
              disabled={projectsLoading}
            >
              {projects.length === 0 ? (
                <option value="">{projectsLoading ? 'Memuat proyek RAB...' : '-- Belum ada proyek RAB --'}</option>
              ) : (
                projects.map((p) => (
                  <option key={p.kode} value={p.kode}>
                    {p.kode} - {p.nama_proyek}{p.cost_center ? ` (${p.cost_center})` : ''}
                  </option>
                ))
              )}
            </select>
          </div>

          <div className="md:col-span-3">
            <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
              Tipe Komponen
            </label>
            <select
              className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]"
              value={filterTipe}
              onChange={(e) => setFilterTipe(e.target.value)}
            >
              <option value="">Semua</option>
              <option value="BAHAN">BAHAN</option>
              <option value="JASA">JASA</option>
              <option value="ALAT">ALAT</option>
            </select>
          </div>

          <div className="md:col-span-3">
            <label className="block text-xs font-medium text-[var(--color-muted)] mb-1">
              Status Flag
            </label>
            <select
              className="w-full px-3 py-2 bg-[var(--color-bg)] border border-[var(--color-border)] rounded-md text-sm text-[var(--color-text)] focus:outline-none focus:ring-2 focus:ring-[var(--color-blue-light)]"
              value={filterFlag}
              onChange={(e) => setFilterFlag(e.target.value)}
            >
              <option value="">Semua</option>
              <option value="OVER">OVER</option>
              <option value="RISK">RISK</option>
              <option value="OK">OK</option>
            </select>
          </div>
        </div>
      </Card>

      {/* KPI Cards */}
      {report && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard
            title="Total Pagu RAB"
            value={formatSen(total.pagu)}
            subtitle={`${report.nama_proyek || report.project_kode}${report.cost_center ? ` • ${report.cost_center}` : ''}`}
            color="blue"
          />
          <KpiCard
            title="Komitmen PO (Bruto)"
            value={formatSen(total.komitmen_po)}
            subtitle={`Sisa PO Terbuka: ${formatSen(total.komitmen_sisa_po)}`}
            color="amber"
          />
          <KpiCard
            title="Realisasi Total"
            value={formatSen(total.realisasi_total)}
            subtitle={`Faktur: ${formatSen(total.realisasi_invoice)} | Kas Kecil: ${formatSen(total.realisasi_petty_cash)}`}
            color="green"
          />
          <KpiCard
            title="Eksposur Total"
            value={formatSen(total.eksposur_total)}
            subtitle={isExposureOverPagu ? 'Eksposur melebihi total pagu RAB' : 'Eksposur dalam batas total pagu RAB'}
            color={isExposureOverPagu ? 'red' : 'neutral'}
          />
        </div>
      )}

      {/* Table & Informative Empty State */}
      <Card padding="none" className="overflow-hidden">
        {!loading && report && components.length === 0 ? (
          <div className="p-8 text-center space-y-2">
            <div className="text-sm font-semibold text-[var(--color-text)]">
              Belum ada komponen RAB berstatus APPROVED aktif untuk proyek ini
            </div>
            <p className="text-xs text-[var(--color-muted)] max-w-lg mx-auto">
              Proyek <strong>{report.nama_proyek || report.project_kode}</strong> belum memiliki versi RAB berstatus <code>APPROVED</code> yang aktif, sehingga tidak ada pagu komponen yang dapat dibandingkan.
            </p>
          </div>
        ) : (
          <>
            <DataTable
              columns={columns}
              data={filteredComponents}
              loading={loading}
              emptyText={
                selectedProjectKode
                  ? 'Tidak ada komponen RAB yang sesuai dengan filter.'
                  : 'Pilih proyek RAB untuk menampilkan laporan realisasi.'
              }
            />
            {report && components.length > 0 && (
              <div className="bg-[var(--color-bg-alt)] border-t border-[var(--color-border)] px-4 py-3">
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3 text-xs">
                  <div>
                    <span className="block text-[var(--color-muted)]">Total Pagu RAB</span>
                    <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.pagu)}</span>
                  </div>
                  <div>
                    <span className="block text-[var(--color-muted)]">Komitmen PO</span>
                    <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.komitmen_po)}</span>
                  </div>
                  <div>
                    <span className="block text-[var(--color-muted)]">Sisa PO</span>
                    <span className="font-mono-num font-bold text-[var(--color-muted)]">{formatSen(total.komitmen_sisa_po)}</span>
                  </div>
                  <div>
                    <span className="block text-[var(--color-muted)]">Realisasi Faktur</span>
                    <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.realisasi_invoice)}</span>
                  </div>
                  <div>
                    <span className="block text-[var(--color-muted)]">Realisasi Kas Kecil</span>
                    <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.realisasi_petty_cash)}</span>
                  </div>
                  <div>
                    <span className="block text-[var(--color-muted)]">Realisasi Total</span>
                    <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.realisasi_total)}</span>
                  </div>
                  <div>
                    <span className="block text-[var(--color-muted)]">Eksposur Total</span>
                    <span className="font-mono-num font-bold text-[var(--color-text)]">{formatSen(total.eksposur_total)}</span>
                  </div>
                  <div>
                    <span className="block text-[var(--color-muted)]">Deviasi Total</span>
                    <span className={`font-mono-num font-bold ${totalDeviasi > 0 ? 'text-[var(--color-red)]' : 'text-[var(--color-green-dark)]'}`}>
                      {totalDeviasi > 0 ? `+${formatSen(totalDeviasi)}` : formatSen(totalDeviasi)}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </Card>
    </div>
  );
}
