import { formatRp } from '../utils/format';
import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { Card, DataTable, KpiCard, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import { getDashboardSummary } from '../api/dashboard';
import shortcutsData from '../data/shortcuts.json';

/* ==============================================================================
 * [CONSOLIDATED TO src/utils/format]
 * KODE LAMA DIPERTAHANKAN SEBAGAI ARSIP HISTORIS:
 * const formatRp = (val) => {
 *   const num = parseFloat(val ?? 0);
 *   return new Intl.NumberFormat('id-ID', {
 *     style: 'currency', currency: 'IDR',
 *     minimumFractionDigits: 2, maximumFractionDigits: 2
 *   }).format(num);
 * };
 * ============================================================================== */

const MASKED_MONEY = 'Rp ••••••••••';

const OPERATIONAL_SHORTCUTS = [
  {
    id: 'op-km',
    label: 'Kas Masuk',
    path: '/trx/KM',
    icon: '💰',
    description: 'Catat penerimaan kasir, setoran pelanggan & dana masuk',
    tag: 'Kasir & Setoran',
    color: '#2F6B4F'
  },
  {
    id: 'op-kk',
    label: 'Kas Keluar',
    path: '/trx/KK',
    icon: '💸',
    description: 'Catat pengeluaran tunai operasional harian',
    tag: 'Operasional',
    color: '#8E3B3B'
  },
  {
    id: 'op-sales',
    label: 'Faktur Penjualan',
    path: '/sales/invoices',
    icon: '📄',
    description: 'Kelola faktur pesanan & penjualan harian',
    tag: 'Penjualan',
    color: '#3B5F8E'
  },
  {
    id: 'op-kc',
    label: 'Kas Kecil',
    path: '/kaskecil/transaksi',
    icon: '💵',
    description: 'Pengajuan & pertanggungjawaban uang muka operasional',
    tag: 'Kasbon & Kas Kecil',
    color: '#B88A2A'
  },
  {
    id: 'op-upah',
    label: 'Upah Tukang & Lapangan',
    path: '/payroll/upah',
    icon: '👷',
    description: 'Catat dan verifikasi pembayaran upah kerja lapangan',
    tag: 'SDM Lapangan',
    color: '#B08A4A'
  },
  {
    id: 'op-inv',
    label: 'Katalog Barang',
    path: '/inventory/items',
    icon: '📦',
    description: 'Pemeriksaan master barang, persediaan & satuan',
    tag: 'Logistik',
    color: '#1F3D36'
  }
];

export default function DashboardPage() {
  const currentYear = new Date().getFullYear();
  const [year, setYear] = useState(currentYear);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [hasReportAccess, setHasReportAccess] = useState(true);
  const [showBalance, setShowBalance] = useState(false);
  const [showReconModal, setShowReconModal] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const { toast } = useToast();
  const { user } = useAuth();
  
  const yearOptions = Array.from({ length: 6 }, (_, i) => currentYear - 5 + i).reverse();

  const loadDashboard = useCallback((targetYear, isManualRefresh = false) => {
    if (isManualRefresh) setRefreshing(true);
    else setLoading(true);

    getDashboardSummary(targetYear)
      .then((res) => {
        setData(res);
        setHasReportAccess(true);
        if (isManualRefresh) toast('Data dashboard berhasil diperbarui.', 'success');
      })
      .catch((err) => {
        if (err?.status === 403 || err?.message?.includes('403') || err?.message?.includes('Akses Ditolak')) {
          setHasReportAccess(false);
        } else {
          toast('Gagal memuat data dashboard.', 'error');
        }
      })
      .finally(() => {
        setLoading(false);
        setRefreshing(false);
      });
  }, [toast]);

  useEffect(() => {
    // ARCHIVED: loadDashboard(year);
    const timer = window.setTimeout(() => {
      loadDashboard(year);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [year, loadDashboard]);

  const MONTH_LABELS = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
  const chartData = (data?.monthly ?? []).map((m) => ({
    bln: MONTH_LABELS[parseInt(m.bln, 10) - 1],
    pendapatan: parseFloat(m.pendapatan),
    beban: parseFloat(m.beban),
  }));

  const recentColumns = [
    {
      key: 'tanggal',
      label: 'Tanggal',
      render: (v, row) => (
        <span className={`text-xs ${row.is_void ? 'line-through text-[var(--color-error)] opacity-70' : 'text-[var(--color-text)]'}`}>
          {v ? new Date(v).toLocaleDateString('id-ID') : '-'}
        </span>
      ),
      width: '110px'
    },
    {
      key: 'kode',
      label: 'No. Bukti / Ref',
      render: (v, row) => (
        <span className={`font-mono-num text-xs font-semibold ${row.is_void ? 'line-through text-[var(--color-error)] opacity-70' : 'text-[var(--color-primary)]'}`}>
          {v}
        </span>
      ),
      width: '140px'
    },
    {
      key: 'keterangan',
      label: 'Deskripsi Transaksi',
      render: (v, row) => {
        let text = (v || '').trim();
        // Bersihkan prefix ambigu seperti KK Keluar: dari data historis
        text = text.replace(/^KK Keluar(\s*\([^)]*\))?:\s*/i, '');
        if (!text) {
          const ref = row?.kode || '';
          if (ref.startsWith('KSB')) text = 'Pencairan Kasbon';
          else if (ref.startsWith('KKC')) text = 'Dana Operasional Kas Kecil';
          else if (ref.startsWith('PTJ')) text = 'Pertanggungjawaban Kas Kecil';
          else if (ref.startsWith('PAY')) text = 'Pengeluaran Kas / Pembayaran';
          else if (ref.startsWith('RCV')) text = 'Penerimaan Kas';
          else if (ref.startsWith('BKK')) text = 'Bukti Kas Keluar';
          else if (ref.startsWith('BKM')) text = 'Bukti Kas Masuk';
          else text = '(Tanpa Keterangan)';
        }
        return (
          <div className="flex items-center gap-1.5 min-w-0">
            {Boolean(row.is_void) && (
              <span className="shrink-0 px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300">
                BATAL
              </span>
            )}
            <span className={`truncate text-xs ${row.is_void ? 'italic text-[var(--color-muted)] line-through' : 'text-[var(--color-text)]'}`}>
              {text}
            </span>
          </div>
        );
      }
    }
  ];

  if (loading && !data && hasReportAccess) {
    return (
      <div className="flex flex-col justify-center items-center h-72 gap-3 text-[var(--color-muted)] text-sm font-medium tracking-wide">
        <div className="w-8 h-8 border-3 border-[var(--color-border)] border-t-[var(--color-primary)] rounded-full animate-spin"></div>
        <span>Sinkronisasi data buku besar...</span>
      </div>
    );
  }

  // TAMPILAN 1: OPERATIONAL LAUNCHPAD (Untuk Pengguna Non-Laporan / Kasir Lapangan)
  if (!hasReportAccess) {
    return (
      <div className="space-y-6 max-w-7xl mx-auto pb-8">
        <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-6 shadow-[var(--shadow-sm)]">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md bg-[var(--color-bg)] text-[var(--color-muted)] text-xs font-semibold uppercase tracking-wider mb-2 border border-[var(--color-border)]">
                <span>Pusat Kerja Operasional</span>
                <span className="text-[var(--color-border)]">•</span>
                <span className="text-[var(--color-primary)] font-bold">Node #{user?.branch_id || '10000'}</span>
              </div>
              <h1 className="text-2xl font-bold text-[var(--color-text)] tracking-tight">
                Selamat Datang, {user?.nama || user?.username || 'Staf Operasional'}
              </h1>
              <p className="text-sm text-[var(--color-muted)] mt-1">
                Pilih modul kerja di bawah ini untuk memulai pencatatan dan verifikasi transaksi harian Anda.
              </p>
            </div>
            <div className="flex items-center gap-2 self-start md:self-auto">
              <span className="px-3 py-1.5 rounded-lg bg-[var(--color-bg-hover)] text-xs font-medium text-[var(--color-muted)] border border-[var(--color-border)]">
                Peran: <strong className="text-[var(--color-text)]">{user?.role || 'Operasional'}</strong>
              </span>
            </div>
          </div>
        </div>

        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--color-muted)] mb-3 px-1">
            Menu Tindakan Cepat (Quick Actions)
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {OPERATIONAL_SHORTCUTS.map((item) => (
              <Link
                key={item.id}
                to={item.path}
                className="flex flex-col justify-between bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-5 shadow-[var(--shadow-sm)] hover:border-[var(--color-primary)] hover:shadow-md transition-all duration-200 group active:scale-[0.99]"
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-2xl p-2 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] group-hover:scale-110 transition-transform">
                      {item.icon}
                    </span>
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-[var(--color-bg)] text-[var(--color-muted)] border border-[var(--color-border)]">
                      {item.tag}
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-[var(--color-text)] group-hover:text-[var(--color-primary)] transition-colors">
                    {item.label}
                  </h3>
                  <p className="text-xs text-[var(--color-muted)] mt-1.5 leading-relaxed">
                    {item.description}
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-[var(--color-border)] flex items-center justify-between text-xs font-semibold text-[var(--color-primary)] group-hover:translate-x-0.5 transition-transform">
                  <span>Buka Form</span>
                  <span>→</span>
                </div>
              </Link>
            ))}
          </div>
        </div>

        <div className="bg-[var(--color-bg)] border border-[var(--color-border)] rounded-xl p-4 text-xs text-[var(--color-muted)] flex items-start gap-3">
          <span className="text-base mt-0.5">ℹ️</span>
          <div>
            <strong className="text-[var(--color-text)] font-semibold">Integritas Transaksi:</strong> Seluruh entri kas, penerimaan, dan pengeluaran yang dicatat langsung terintegrasi dengan jurnal buku besar umum.
          </div>
        </div>
      </div>
    );
  }

  // TAMPILAN 2: EXECUTIVE FINANCIAL DASHBOARD (Untuk Pengguna dengan Hak Lihat Laporan)
  const netIncomeVal = parseFloat(data?.net_income ?? 0);
  const isSurplus = netIncomeVal >= 0;

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-8">
      {/* Header Eksekutif */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[var(--color-border)] pb-5">
        <div>
          <div className="inline-flex items-center gap-2 px-2 py-0.5 rounded bg-[var(--color-bg)] text-[var(--color-muted)] text-[11px] font-semibold uppercase tracking-wider mb-1.5 border border-[var(--color-border)]">
            <span>Executive Overview</span>
            <span className="text-[var(--color-border)]">•</span>
            <span className="text-[var(--color-primary)] font-bold">Cabang #{user?.branch_id || '10000'}</span>
          </div>
          <h1 className="text-2xl font-bold text-[var(--color-text)] tracking-tight">
            Dashboard Finansial
          </h1>
          <p className="text-xs text-[var(--color-muted)] mt-0.5">
            Ringkasan posisi kas, hasil usaha, piutang, dan tren pembukuan tahun {year}
          </p>
        </div>

        <div className="flex items-center flex-wrap gap-2.5">
          <button
            type="button"
            onClick={() => loadDashboard(year, true)}
            disabled={loading || refreshing}
            className="flex items-center gap-1.5 border border-[var(--color-border)] rounded-lg px-3 py-1.5 bg-[var(--color-card)] text-[var(--color-text)] text-xs font-semibold hover:border-[var(--color-primary)] transition-all shadow-[var(--shadow-sm)] cursor-pointer select-none disabled:opacity-50"
            title="Muat ulang data terbaru dari buku besar"
          >
            <svg className={`w-3.5 h-3.5 text-[var(--color-muted)] ${refreshing ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            <span>{refreshing ? 'Memperbarui...' : 'Segarkan'}</span>
          </button>

          <button 
            type="button"
            onClick={() => setShowBalance(p => !p)}
            className="flex items-center gap-1.5 border border-[var(--color-border)] rounded-lg px-3 py-1.5 bg-[var(--color-card)] text-[var(--color-text)] text-xs font-semibold hover:border-[var(--color-primary)] transition-all shadow-[var(--shadow-sm)] cursor-pointer select-none"
            title={showBalance ? "Tutup Saldo (Mode Privasi)" : "Buka Saldo Lengkap"}
          >
            {showBalance ? (
              <>
                <svg className="w-3.5 h-3.5 text-[var(--color-muted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18" />
                </svg>
                <span>Tutup Saldo</span>
              </>
            ) : (
              <>
                <svg className="w-3.5 h-3.5 text-[var(--color-muted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
                <span>Buka Saldo</span>
              </>
            )}
          </button>

          <div className="flex items-center gap-1.5 bg-[var(--color-card)] border border-[var(--color-border)] rounded-lg px-2.5 py-1 shadow-[var(--shadow-sm)]">
            <span className="text-xs text-[var(--color-muted)] font-medium">Tahun:</span>
            <select 
              className="bg-transparent text-[var(--color-text)] text-xs font-bold focus:outline-none cursor-pointer"
              value={year} 
              onChange={e => setYear(Number(e.target.value))}
            >
              {yearOptions.map(y => <option key={y} value={y} className="bg-[var(--color-card)] text-[var(--color-text)]">{y}</option>)}
            </select>
          </div>
        </div>
      </div>

      {/* Shortcuts Bar */}
      <div className="flex gap-3 overflow-x-auto pb-1 scrollbar-hide">
        {shortcutsData.shortcuts.map((sc) => (
          <Link 
            key={sc.id} 
            to={sc.path} 
            className="flex items-center gap-3 bg-[var(--color-card)] border border-[var(--color-border)] px-4 py-2.5 rounded-lg shadow-[var(--shadow-sm)] hover:border-[var(--color-primary)] hover:shadow-md transition-all active:scale-[0.98] shrink-0 min-w-[170px] group"
          >
            <span className="text-lg p-1.5 rounded-md bg-[var(--color-bg)] border border-[var(--color-border)] group-hover:scale-105 transition-transform" style={{ color: sc.color }}>
              {sc.icon}
            </span>
            <div className="min-w-0">
              <div className="text-xs font-bold text-[var(--color-text)] group-hover:text-[var(--color-primary)] transition-colors truncate">
                {sc.label}
              </div>
              <div className="text-[11px] text-[var(--color-muted)] truncate">
                {sc.description}
              </div>
            </div>
          </Link>
        ))}
      </div>

      {/* Grid 6 Kartu KPI */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <KpiCard 
          title="Pendapatan Usaha" 
          value={showBalance ? formatRp(data?.revenue) : MASKED_MONEY} 
          color="green" 
        />
        
        <KpiCard 
          title="Beban Operasional" 
          value={showBalance ? formatRp(data?.expenses) : MASKED_MONEY} 
          color="red" 
        />
        
        <KpiCard 
          title="Hasil Usaha (Laba Bersih)" 
          value={showBalance ? formatRp(data?.net_income) : MASKED_MONEY} 
          color={isSurplus ? 'green' : 'red'} 
          rightAction={
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${isSurplus ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300' : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'}`}>
              {isSurplus ? 'Surplus' : 'Defisit'}
            </span>
          }
        />

        <KpiCard 
          title="Kas & Setara Kas" 
          value={showBalance ? formatRp(data?.cash) : MASKED_MONEY} 
          color="blue"
          subtitle={
            showBalance && parseFloat(data?.cash_petty || 0) > 0 ? (
              <div 
                className="flex items-center gap-1.5 flex-wrap text-[11px] text-[var(--color-muted)] font-mono-num mt-1 cursor-help"
                title={data?.liquid_groups ? data.liquid_groups.map(g => `${g.header}: ${formatRp(g.total)}`).join(' | ') : ''}
              >
                <span>Bank: <strong className="text-[var(--color-text)]">{formatRp(data?.cash_bank ?? data?.cash)}</strong></span>
                <span>•</span>
                <span>Kas Fisik / Kas Kecil: <strong className="text-[var(--color-text)]">{formatRp(data?.cash_petty)}</strong></span>
              </div>
            ) : null
          }
          rightAction={
            <div className="flex items-center gap-1.5">
              <button 
                type="button"
                onClick={() => setShowReconModal(true)}
                className="hidden sm:inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)] text-[var(--color-text)] hover:border-[var(--color-primary)] hover:text-[var(--color-primary)] transition-colors cursor-pointer"
                title="Buka rincian akun kas & setara kas"
              >
                Rincian
              </button>
              <button
                type="button"
                onClick={() => setShowBalance(p => !p)}
                className="text-[var(--color-muted)] hover:text-[var(--color-primary)] p-0.5 rounded transition-colors cursor-pointer"
                title={showBalance ? "Tutup Saldo Kas & Bank" : "Buka Saldo Kas & Bank"}
                aria-label="Toggle Saldo Kas & Bank"
              >
                {showBalance ? (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18" />
                  </svg>
                ) : (
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                )}
              </button>
            </div>
          }
        />

        <KpiCard 
          title="Piutang Usaha (Tagihan)" 
          value={showBalance ? formatRp(data?.ar) : MASKED_MONEY} 
          color="amber" 
        />

        <KpiCard 
          title="Total Seluruh Kewajiban" 
          value={showBalance ? formatRp(data?.total_liabilities ?? data?.ap) : MASKED_MONEY} 
          color="red" 
          rightAction={
            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300 uppercase tracking-wider" title="Mencakup seluruh Hutang Usaha, Pajak, Gaji/Upah Akrual, Uang Muka Konsumen, dan Pinjaman">
              Liabilitas Riil
            </span>
          }
        />
      </div>

      {/* Baris Ringkasan Solvabilitas & Komposisi Kewajiban Eksekutif */}
      <div className="bg-[var(--color-card)] border border-[var(--color-border)] rounded-xl p-4 shadow-[var(--shadow-sm)] flex flex-col md:flex-row md:items-center justify-between gap-4 text-xs">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-[var(--color-bg)] border border-[var(--color-border)] flex items-center justify-center text-base shrink-0">
            ⚖️
          </div>
          <div>
            <div className="font-bold text-[var(--color-text)]">
              Rasio Ketahanan Likuiditas (Aset Lancar Kas & Piutang vs Seluruh Kewajiban)
            </div>
            <div className="text-[var(--color-muted)] mt-0.5">
              Kas & Bank ({showBalance ? formatRp(data?.cash) : '••••'}) + Piutang ({showBalance ? formatRp(data?.ar) : '••••'}) = 
              <strong className="text-[var(--color-text)] ml-1 font-mono-num">
                {showBalance ? formatRp((parseFloat(data?.cash ?? 0) + parseFloat(data?.ar ?? 0))) : MASKED_MONEY}
              </strong>
            </div>
          </div>
        </div>

        <div className="flex items-center flex-wrap gap-4 md:border-l md:border-[var(--color-border)] md:pl-5 shrink-0">
          <div>
            <div className="text-[11px] text-[var(--color-muted)]">Hutang Vendor (Faktur):</div>
            <div className="font-bold font-mono-num text-[var(--color-text)]">
              {showBalance ? formatRp(data?.ap) : MASKED_MONEY}
            </div>
          </div>
          <div className="text-[var(--color-border)] font-thin">|</div>
          <div>
            <div className="text-[11px] text-[var(--color-muted)]">Pajak, Gaji & Uang Muka:</div>
            <div className="font-bold font-mono-num text-[var(--color-primary)]">
              {showBalance ? formatRp(Math.max(0, (parseFloat(data?.total_liabilities ?? data?.ap ?? 0) - parseFloat(data?.ap ?? 0)))) : MASKED_MONEY}
            </div>
          </div>
        </div>
      </div>

      {/* Row Visualisasi & Feed Transaksi */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 mt-6">
        <Card title={`Trend Bulanan Pendapatan vs Beban (${year})`} padding="md">
          {chartData.length === 0 ? (
            <div className="flex h-[280px] items-center justify-center text-xs text-[var(--color-muted)] font-medium">
              Belum ada mutasi pendapatan atau beban di tahun {year}.
            </div>
          ) : (
            <div className="h-[280px] w-full text-xs">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 12, right: 12, left: -10, bottom: 0 }}>
                  <XAxis dataKey="bln" stroke="var(--color-muted)" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis 
                    stroke="var(--color-muted)" 
                    fontSize={11} 
                    tickLine={false} 
                    axisLine={false}
                    tickFormatter={v => new Intl.NumberFormat('id-ID', { notation: 'compact' }).format(v)} 
                  />
                  <Tooltip 
                    formatter={(value) => formatRp(value)}
                    contentStyle={{ backgroundColor: 'var(--color-card)', borderColor: 'var(--color-border)', color: 'var(--color-text)', borderRadius: '8px', fontSize: '12px' }}
                  />
                  <Legend iconType="circle" wrapperStyle={{ fontSize: '11px', paddingTop: '12px' }} />
                  <Bar dataKey="pendapatan" name="Pendapatan" fill="#2F6B4F" radius={[4, 4, 0, 0]} maxBarSize={36} />
                  <Bar dataKey="beban" name="Beban" fill="#8E3B3B" radius={[4, 4, 0, 0]} maxBarSize={36} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card 
          title="Aktivitas Transaksi Terakhir" 
          actions={
            <span className="text-[11px] font-semibold text-[var(--color-muted)] px-2 py-0.5 rounded bg-[var(--color-bg)] border border-[var(--color-border)]">
              {data?.trx_count ?? 0} Transaksi {year}
            </span>
          }
          padding="none"
        >
          <div className="max-h-[312px] overflow-y-auto min-h-0">
            <DataTable 
              columns={recentColumns} 
              data={data?.recent ?? []} 
              loading={loading && !data?.recent} 
              emptyText="Belum ada transaksi di periode ini." 
            />
          </div>
        </Card>
      </div>

      {/* Footer Info Node Integrity */}
      <div className="flex flex-col sm:flex-row items-center justify-between text-[11px] text-[var(--color-muted)] border-t border-[var(--color-border)] pt-4 px-1 gap-2">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
          <span>Buku Besar Terintegrasi</span>
        </div>
        <div>
          Entitas Node: <strong className="text-[var(--color-text)]">Cabang #{user?.branch_id || '10000'}</strong>
        </div>
      </div>

      {/* Modal Rincian Kas & Setara Kas */}
      <Modal 
        isOpen={showReconModal} 
        onClose={() => setShowReconModal(false)}
        title="Posisi Kas & Setara Kas"
        size="lg"
      >
        <div className="space-y-4 text-sm">
          <div className="space-y-3">
            {(data?.liquid_groups ?? []).map((grp) => (
              <div key={grp.header} className="border border-[var(--color-border)] rounded-lg overflow-hidden bg-[var(--color-card)]">
                <div className="bg-[var(--color-bg)] px-3.5 py-2 border-b border-[var(--color-border)] flex items-center justify-between">
                  <span className="font-bold text-xs uppercase tracking-wider text-[var(--color-text)]">
                    {grp.header}
                  </span>
                  <span className="font-mono-num font-bold text-xs text-[var(--color-primary)]">
                    Subtotal: {formatRp(grp.total)}
                  </span>
                </div>

                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-[var(--color-border)] text-[var(--color-muted)] text-[11px] font-semibold bg-[var(--color-bg)]/40">
                      <th className="py-2 px-3.5 text-left w-24">Kode</th>
                      <th className="py-2 px-2 text-left">Nama Akun</th>
                      <th className="py-2 px-3 text-right w-36">Saldo</th>
                      <th className="py-2 pr-3 text-right w-28">Buku Besar</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--color-border)]">
                    {grp.items.map((it) => (
                      <tr key={it.kode} className="hover:bg-[var(--color-bg-hover)] transition-colors">
                        <td className="py-2.5 px-3.5 font-mono-num text-[var(--color-muted)] w-24">
                          {it.kode}
                        </td>
                        <td className="py-2.5 px-2 font-medium text-[var(--color-text)]">
                          {it.nama}
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono-num font-semibold text-[var(--color-text)] w-36">
                          {formatRp(it.saldo)}
                        </td>
                        <td className="py-2.5 pr-3 text-right w-28">
                          <Link
                            to={`/rep/bb?coa=${it.kode}`}
                            onClick={() => setShowReconModal(false)}
                            className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--color-primary)] hover:underline"
                          >
                            <span>Buku Besar</span>
                            <span>&rarr;</span>
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}
          </div>

          {/* Kotak Ringkasan Kas Murni (Sesuai Neraca & Arus Kas) */}
          <div className="border border-[var(--color-border)] rounded-lg p-3.5 bg-[var(--color-bg)] flex items-center justify-between">
            <div>
              <span className="font-bold text-xs uppercase tracking-wider text-[var(--color-text)] block">
                Total Kas & Setara Kas (PSAK 2)
              </span>
              <span className="text-[11px] text-[var(--color-muted)]">
                Selaras 100% dengan Pos Kas & Bank Neraca serta Laporan Arus Kas
              </span>
            </div>
            <span className="font-mono-num font-bold text-base text-[var(--color-primary)]">
              {formatRp(data?.cash)}
            </span>
          </div>


          <div className="flex justify-end pt-2">
            <button
              type="button"
              onClick={() => setShowReconModal(false)}
              className="px-4 py-2 bg-[var(--color-primary)] text-white text-xs font-semibold rounded-lg hover:opacity-90 transition-opacity cursor-pointer"
            >
              Tutup
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

