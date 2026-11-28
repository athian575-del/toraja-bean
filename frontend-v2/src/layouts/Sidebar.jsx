import { useState, useEffect, useRef, useMemo } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import sidebarData from '../data/sidebar.json';
import { getModuleRegistry } from '../api/settings';
import { useAppContext } from '../context/AppContext';
import { useUnsaved } from '../context/UnsavedContext';
import { useAuth } from '../context/AuthContext';
import { isItemVisible } from '../data/menuModules';

const groupMapping = {
  bank: 'perbankan',
  purchase: 'pembelian',
  sales: 'penjualan',
  journal: 'keuangan',
  rab: 'rab',
  'M-146': 'inventory',
  settings: 'pengaturan',
  payroll: 'sdm',
  fixed_asset: 'aset',
};

const orderedSidebarGroups = [...sidebarData.groups].sort(
  (left, right) => (left.order ?? Number.MAX_SAFE_INTEGER) - (right.order ?? Number.MAX_SAFE_INTEGER)
);

function getInactiveRules(modules) {
  const hiddenGroups = new Set();
  const hiddenPrefixes = [];
  const hiddenExacts = new Set();

  for (const mod of modules) {
    if (mod.is_active === 0) {
      const key = mod.module_key;
      if (groupMapping[key]) hiddenGroups.add(groupMapping[key]);
      
      if (key === 'reports') hiddenPrefixes.push('REP-');
      if (key === 'payroll') hiddenPrefixes.push('PAY-');
      if (key === 'coa') { hiddenPrefixes.push('OPS-04'); hiddenPrefixes.push('OPS-05'); }
      if (key === 'kasbon') { hiddenPrefixes.push('PAY-04'); hiddenPrefixes.push('PAY-08'); }
      if (key === 'fixed_asset') hiddenPrefixes.push('AST-');
      if (key === 'admin') { 
        hiddenPrefixes.push('SYS-01'); 
        hiddenPrefixes.push('SYS-02'); 
        hiddenPrefixes.push('FIN-06'); 
        hiddenExacts.add('nav-admin'); 
      }
    }
  }
  return { hiddenGroups, hiddenPrefixes, hiddenExacts };
}

function removeDanglingSublabels(items) {
  const visibleItems = [];
  let pendingSublabel = null;

  for (const item of items) {
    if (!item) continue;
    if (item.type === 'sublabel') {
      pendingSublabel = item;
      continue;
    }

    if (pendingSublabel) {
      visibleItems.push(pendingSublabel);
      pendingSublabel = null;
    }
    visibleItems.push(item);
  }

  return visibleItems;
}

/**
 * Mengklasifikasikan item ke dalam kategori arsitektur ERP:
 * - 'dashboard' : Layar Beranda / KPI Utama
 * - 'transaksi' : Dokumen Operasional Harian
 * - 'master'    : Master Data Pokok & Entitas
 * - 'laporan'   : Buku Pembantu, Ringkasan, & Analitik
 * - 'sistem'    : Konfigurasi & Utilitas Sistem
 */
function getItemArchetype(item) {
  if (!item || item.type !== 'item') return 'other';
  const key = item.idx_key || '';
  if (key === 'MAIN-01') return 'dashboard';

  const masterKeys = new Set([
    'BNK-01', 'OPS-01', 'OPS-07', 'OPS-04', 'OPS-05',
    'AST-01', 'AST-02', 'INV-01', 'INV-02', 'INV-05',
    'PAY-10', 'PAY-11', 'PAY-12'
  ]);
  if (masterKeys.has(key)) return 'master';

  if (
    key.startsWith('REP-') ||
    key === 'BNK-08' ||
    (key.startsWith('PAY-') && [5, 6, 7, 8, 9, 14, 15, 16, 17].includes(parseInt(key.replace('PAY-', ''), 10)))
  ) {
    return 'laporan';
  }

  const systemKeys = new Set([
    'FIN-08', 'TAX-01', 'FIN-09', 'SYS-03', 'SYS-04', 'FIN-07', 'SYS-02', 'FIN-05', 'SYS-01', 'SYS-05', 'FIN-06'
  ]);
  if (systemKeys.has(key) || item.nav_id === 'nav-admin') return 'sistem';

  return 'transaksi';
}

/**
 * Sub-kluster untuk Master Data agar tidak tercampur baur
 */
const MASTER_CLUSTERS = [
  { id: 'm-mitra', label: 'Mitra & Entitas', keys: ['OPS-01', 'OPS-07'] },
  { id: 'm-fin', label: 'Keuangan & Perbankan', keys: ['BNK-01', 'OPS-04', 'OPS-05'] },
  { id: 'm-sdm', label: 'SDM & Tenaga Kerja', keys: ['PAY-10', 'PAY-11', 'PAY-12'] },
  { id: 'm-log', label: 'Logistik & Inventori', keys: ['INV-01', 'INV-02', 'INV-05'] },
  { id: 'm-ast', label: 'Aset & Inventaris', keys: ['AST-01', 'AST-02'] },
];

/**
 * Sub-kluster untuk Transaksi Harian sesuai Alur Operasional
 */
const TRANSAKSI_CLUSTERS = [
  { id: 't-kas', label: 'Kas & Perbankan', keys: ['BNK-04', 'BNK-05', 'BNK-06', 'BNK-02', 'BNK-03', 'BNK-07'] },
  { id: 't-pur', label: 'Pembelian & Hutang (AP)', keys: ['PUR-05', 'PUR-02', 'PUR-04'] },
  { id: 't-sal', label: 'Penjualan & Piutang (AR)', keys: ['OPS-02', 'SAL-DP', 'SAL-04', 'SAL-03', 'SAL-05'] },
  { id: 't-rab', label: 'Konstruksi & Proyek', keys: ['RAB-01'] },
  { id: 't-pay', label: 'SDM & Penggajian', keys: ['PAY-01', 'PAY-03', 'PAY-02', 'PAY-04', 'PAY-13'] },
  { id: 't-inv', label: 'Gudang & Inventori', keys: ['INV-03', 'INV-06', 'INV-04'] },
  { id: 't-gl', label: 'Buku Besar & Akuntansi', keys: ['FIN-02', 'FIN-04', 'FIN-03'] },
];

/**
 * Sub-kluster untuk Laporan agar tidak menjadi daftar vertikal panjang tak berujung
 */
const LAPORAN_CLUSTERS = [
  { id: 'r-fin', label: 'Keuangan Pokok (PSAK)', keys: ['REP-01', 'REP-02', 'REP-03', 'REP-CF', 'REP-04'] },
  { id: 'r-sub', label: 'Buku Pembantu & Pajak', keys: ['REP-05', 'REP-06', 'REP-07'] },
  { id: 'r-prj', label: 'Kas, Proyek & Eksekutif', keys: ['REP-13', 'REP-11', 'REP-14', 'REP-10', 'BNK-08'] },
  { id: 'r-inv', label: 'Persediaan & Logistik', keys: ['REP-12'] },
  { id: 'r-sdm', label: 'SDM & Beban Upah', keys: ['PAY-17', 'PAY-05', 'PAY-06', 'PAY-07', 'PAY-08', 'PAY-09', 'PAY-14', 'PAY-15', 'PAY-16'] },
];

export default function Sidebar({ isOpen }) {
  const { isGlobalNode, settings } = useAppContext();
  const invEnabled = String(settings?.inv_enabled ?? '0').trim() === '1';
  const { isDirty, setIsDirty } = useUnsaved();
  const { user } = useAuth();
  const sidebarRef = useRef(null);
  const location = useLocation();

  const isReserved = user?.role === 'owner' || user?.role === 'admin';

  // Mode Tampilan Navigasi: 'all' (Siklus Bisnis) | 'trx' (Transaksi) | 'master' (Master Data) | 'rep' (Laporan)
  const [navMode, setNavMode] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');

  const handleNavClick = (e) => {
    if (isDirty) {
      if (!window.confirm("Ada data yang belum disimpan. Yakin ingin pindah halaman?")) {
        e.preventDefault();
      } else {
        setIsDirty(false);
      }
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!sidebarRef.current) return;
      const focusables = Array.from(sidebarRef.current.querySelectorAll('a[href], button:not([disabled]), input'));
      if (focusables.length === 0) return;
      
      const currentIndex = focusables.indexOf(document.activeElement);
      let nextIndex;
      
      if (e.key === 'ArrowDown') {
        nextIndex = currentIndex < focusables.length - 1 ? currentIndex + 1 : 0;
      } else {
        nextIndex = currentIndex > 0 ? currentIndex - 1 : focusables.length - 1;
      }
      
      focusables[nextIndex].focus();
    }
  };

  const [expanded, setExpanded] = useState(() =>
    Object.fromEntries(
      orderedSidebarGroups
        .filter(group => group.default_open)
        .map(group => [group.id, true])
    )
  );

  useEffect(() => {
    let activeGroupId = null;
    for (const group of orderedSidebarGroups) {
      for (const item of group.items) {
        if (item.action?.type === 'go') {
          const to = '/' + item.action.args.join('/');
          if (location.pathname === to || location.pathname.startsWith(to + '/')) {
            activeGroupId = group.id;
            break;
          }
        }
      }
      if (activeGroupId) break;
    }
    if (activeGroupId) {
      const timer = window.setTimeout(
        () => setExpanded(prev => ({ ...prev, [activeGroupId]: true })),
        0
      );
      return () => window.clearTimeout(timer);
    }
  }, [location.pathname]);

  const [activeModules, setActiveModules] = useState([]);
  const [moduleRegistryError, setModuleRegistryError] = useState('');
  
  useEffect(() => {
    const fetchModules = () => {
      getModuleRegistry()
        .then(res => {
          setActiveModules(res || []);
          setModuleRegistryError('');
        })
        .catch(err => {
          console.error("Gagal memuat registry modul", err);
          setModuleRegistryError('Status modul gagal dimuat. Visibilitas menu mungkin tidak akurat.');
        });
    };

    fetchModules();
    
    window.addEventListener('moduleRegistryChanged', fetchModules);
    return () => window.removeEventListener('moduleRegistryChanged', fetchModules);
  }, []);

  const toggle = (groupId) =>
    setExpanded(prev => ({ ...prev, [groupId]: !prev[groupId] }));

  const toggleAll = (open) => {
    setExpanded(prev => {
      const next = { ...prev };
      orderedSidebarGroups.forEach(g => { next[g.id] = open; });
      return next;
    });
  };

  const { hiddenGroups, hiddenPrefixes, hiddenExacts } = getInactiveRules(activeModules);

  // Filter groups dan item dengan keamanan hak akses & node identity
  const filteredGroups = useMemo(() => {
    return orderedSidebarGroups.map(group => {
      if (hiddenGroups.has(group.id)) return null;

      const filteredItems = removeDanglingSublabels(group.items.map(item => {
        if (item.hidden) return null;
        if (item.nav_id && hiddenExacts.has(item.nav_id)) return null;
        if (item.idx_key && hiddenPrefixes.some(prefix => item.idx_key.startsWith(prefix))) return null;
        
        // Node Identity Constraint
        if (!isGlobalNode && (item.idx_key === 'FIN-05' || item.idx_key === 'SYS-03')) return null;

        // Inventory Mode (inv_enabled = 0): Sembunyikan operasional gudang, pertahankan Katalog (INV-01 & INV-02)
        if (!invEnabled && (item.idx_key === 'INV-03' || item.idx_key === 'INV-06' || item.idx_key === 'INV-04' || item.idx_key === 'INV-05')) return null;

        // Role-Template Permission Filter
        if (item.idx_key && !isItemVisible(item.idx_key, user?.effective_permissions, isReserved)) return null;

        return item;
      }));

      const hasItems = filteredItems.some(i => i && i.type !== 'sublabel');
      if (!hasItems) return null;

      return { ...group, items: filteredItems };
    }).filter(Boolean);
  }, [hiddenGroups, hiddenExacts, hiddenPrefixes, isGlobalNode, user?.effective_permissions, isReserved, invEnabled]);

  // Map seluruh item yang sah untuk pengelompokan triad dan pencarian cepat
  const validItemsMap = useMemo(() => {
    const map = new Map();
    filteredGroups.forEach(g => {
      g.items.forEach(item => {
        if (item && item.type === 'item' && item.idx_key) {
          map.set(item.idx_key, { ...item, groupLabel: g.label, groupId: g.id });
        }
      });
    });
    return map;
  }, [filteredGroups]);

  // Perhitungan total item per archetipe untuk indikator tab
  const archetypeCounts = useMemo(() => {
    let trx = 0, master = 0, rep = 0;
    validItemsMap.forEach(item => {
      const arch = getItemArchetype(item);
      if (arch === 'transaksi') trx++;
      else if (arch === 'master') master++;
      else if (arch === 'laporan') rep++;
    });
    return { trx, master, rep };
  }, [validItemsMap]);

  // Hasil pencarian instan
  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return [];
    const results = [];
    validItemsMap.forEach(item => {
      const labelMatch = (item.label || '').toLowerCase().includes(q);
      const keyMatch = (item.idx_key || '').toLowerCase().includes(q);
      const titleMatch = (item.title || '').toLowerCase().includes(q);
      const groupMatch = (item.groupLabel || '').toLowerCase().includes(q);
      if (labelMatch || keyMatch || titleMatch || groupMatch) {
        results.push(item);
      }
    });
    return results;
  }, [searchQuery, validItemsMap]);

  if (!isOpen) return null;

  // Render individual navigation item
  const renderItem = (item) => {
    if (!item) return null;

    if (item.type === 'sublabel') {
      return (
        <li key={`sublabel-${item.text}`} className={`px-4 uppercase tracking-widest font-semibold text-[var(--color-sidebar-text)] ${item.dim ? 'pt-4 pb-1 text-[10px] opacity-60' : 'pt-3 pb-1 text-xs opacity-80'}`}>
          {item.text}
        </li>
      );
    }

    const iconStyle = item.icon_color ? { color: item.icon_color } : undefined;
    const idxBadge = item.idx_key && (
      <span className="ml-auto text-[9px] font-mono bg-black/5 dark:bg-white/10 px-1 py-0.5 rounded opacity-60 group-hover:opacity-100 transition-opacity">
        {item.idx_key}
      </span>
    );

    if (item.action?.type === 'go') {
      const to = '/' + item.action.args.join('/');
      return (
        <li key={item.nav_id} className="px-2">
          <NavLink
            to={to}
            id={item.nav_id}
            title={item.title || item.label}
            onClick={handleNavClick}
            className={({ isActive }) =>
              `group flex items-center gap-2.5 px-3 py-1.5 text-xs rounded-md transition-all duration-150 ${
                isActive 
                  ? 'bg-[var(--color-sidebar-active-bg)] font-semibold text-[var(--color-sidebar-active-text)] shadow-xs opacity-100 ring-1 ring-[var(--color-border)]' 
                  : 'text-[var(--color-sidebar-text)] opacity-85 hover:opacity-100 hover:bg-[var(--color-sidebar-active-bg)] hover:text-[var(--color-sidebar-text-hover)]'
              }`
            }
          >
            <span className="text-base shrink-0 opacity-90 transition-transform group-hover:scale-110" style={iconStyle}>
              {item.icon}
            </span>
            <span className="truncate">{item.label}</span>
            {idxBadge}
          </NavLink>
        </li>
      );
    }

    if (item.action?.type === 'open') {
      return (
        <li key={item.nav_id} className="px-2">
          <a
            href={item.action.url}
            id={item.nav_id}
            title={item.title || item.label}
            onClick={handleNavClick}
            target="_blank"
            rel="noreferrer"
            className="group flex items-center gap-2.5 px-3 py-1.5 text-xs rounded-md text-[var(--color-sidebar-text)] opacity-85 hover:opacity-100 hover:bg-[var(--color-sidebar-active-bg)] hover:text-[var(--color-sidebar-text-hover)] transition-all duration-150"
          >
            <span className="text-base shrink-0 opacity-90" style={iconStyle}>{item.icon}</span>
            <span className="truncate">{item.label} ↗</span>
            {idxBadge}
          </a>
        </li>
      );
    }

    if (item.action?.type === 'navigate') {
      return (
        <li key={item.nav_id} className="px-2">
          <a
            href={item.action.url}
            id={item.nav_id}
            title={item.title || item.label}
            onClick={handleNavClick}
            className="group flex items-center gap-2.5 px-3 py-1.5 text-xs rounded-md text-[var(--color-sidebar-text)] opacity-85 hover:opacity-100 hover:bg-[var(--color-sidebar-active-bg)] hover:text-[var(--color-sidebar-text-hover)] transition-all duration-150"
          >
            <span className="text-base shrink-0 opacity-90" style={iconStyle}>{item.icon}</span>
            <span className="truncate">{item.label}</span>
            {idxBadge}
          </a>
        </li>
      );
    }

    if (item.action?.type === 'backup') {
      return (
        <li key={item.nav_id} className="px-2">
          <button
            id={item.nav_id}
            title={item.title || item.label}
            onClick={async () => {
              if (window.doBackup) { window.doBackup(); return; }
              try {
                const { downloadFile } = await import('../api/client');
                await downloadFile('/api/backup', 'coffeecoGL_backup.db');
              } catch (err) {
                alert(err?.message || 'Gagal mengunduh backup database');
              }
            }}
            className="w-full text-left group flex items-center gap-2.5 px-3 py-1.5 text-xs rounded-md text-[var(--color-sidebar-text)] opacity-85 hover:opacity-100 hover:bg-[var(--color-sidebar-active-bg)] hover:text-[var(--color-sidebar-text-hover)] transition-all duration-150 cursor-pointer"
          >
            <span className="text-base shrink-0 opacity-90" style={iconStyle}>{item.icon}</span>
            <span className="truncate">{item.label}</span>
            {idxBadge}
          </button>
        </li>
      );
    }

    return null;
  };

  // Render clustered view (for Transaksi, Master, or Laporan)
  const renderClusters = (clusters, badgeLabel) => {
    return (
      <div className="space-y-4 pt-1">
        {clusters.map(cluster => {
          const itemsInCluster = cluster.keys
            .map(key => validItemsMap.get(key))
            .filter(Boolean);

          if (itemsInCluster.length === 0) return null;

          return (
            <div key={cluster.id} className="space-y-1">
              <div className="px-4 py-1 flex items-center justify-between text-[11px] font-semibold text-[var(--color-sidebar-text-hover)] uppercase tracking-wider opacity-80 border-b border-[var(--color-border)]/40 pb-1 mb-1">
                <span>{cluster.label}</span>
                <span className="text-[10px] font-mono text-[var(--color-muted)] opacity-70">
                  {itemsInCluster.length}
                </span>
              </div>
              <ul className="space-y-0.5">
                {itemsInCluster.map(item => renderItem(item))}
              </ul>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <aside
      id="app-sidebar"
      aria-label="Navigasi utama"
      ref={sidebarRef}
      onKeyDown={handleKeyDown}
      className="fixed inset-y-0 left-0 z-40 h-screen flex flex-col bg-[var(--color-sidebar-bg)] shrink-0 shadow-lg border-r border-[var(--color-sidebar-border)] lg:static lg:z-auto select-none"
      style={{ width: '272px' }}
    >
      {/* 1. STICKY HEADER: PENCARIAN & TRIAD VIEW SWITCHER */}
      <div className="p-3 border-b border-[var(--color-sidebar-border)] bg-[var(--color-sidebar-bg)] space-y-2.5 shrink-0">
        {/* Kolom Pencarian Cepat */}
        <div className="relative">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Cari menu / kode (cth: gaji, PO)..."
            className="w-full pl-8 pr-7 py-1.5 text-xs rounded-md bg-[var(--color-card)] border border-[var(--color-border)] text-[var(--color-text)] placeholder-[var(--color-muted)] focus:outline-none focus:ring-1 focus:ring-[var(--color-primary)] transition-all"
          />
          <svg className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-[var(--color-muted)] pointer-events-none" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-2 top-2 text-xs text-[var(--color-muted)] hover:text-[var(--color-text)] px-1 cursor-pointer"
              title="Bersihkan pencarian"
            >
              ×
            </button>
          )}
        </div>

        {/* Triad Filter Switcher: [Semua] [Transaksi] [Master] [Laporan] */}
        {!searchQuery && (
          <div className="flex rounded-lg p-0.5 bg-[var(--color-card)] border border-[var(--color-border)] text-[11px] font-medium text-[var(--color-muted)]">
            <button
              type="button"
              onClick={() => setNavMode('all')}
              className={`flex-1 py-1 rounded-md text-center transition-all ${
                navMode === 'all'
                  ? 'bg-[var(--color-primary)] text-white shadow-xs font-semibold'
                  : 'hover:text-[var(--color-text)]'
              }`}
            >
              Semua
            </button>
            <button
              type="button"
              onClick={() => setNavMode('trx')}
              title={`Transaksi Operasional (${archetypeCounts.trx})`}
              className={`flex-1 py-1 rounded-md text-center transition-all flex items-center justify-center gap-1 ${
                navMode === 'trx'
                  ? 'bg-[var(--color-primary)] text-white shadow-xs font-semibold'
                  : 'hover:text-[var(--color-text)]'
              }`}
            >
              <span>Transaksi</span>
            </button>
            <button
              type="button"
              onClick={() => setNavMode('master')}
              title={`Master Data Terpadu (${archetypeCounts.master})`}
              className={`flex-1 py-1 rounded-md text-center transition-all flex items-center justify-center gap-1 ${
                navMode === 'master'
                  ? 'bg-[var(--color-primary)] text-white shadow-xs font-semibold'
                  : 'hover:text-[var(--color-text)]'
              }`}
            >
              <span>Master</span>
            </button>
            <button
              type="button"
              onClick={() => setNavMode('rep')}
              title={`Laporan & Analitik (${archetypeCounts.rep})`}
              className={`flex-1 py-1 rounded-md text-center transition-all flex items-center justify-center gap-1 ${
                navMode === 'rep'
                  ? 'bg-[var(--color-primary)] text-white shadow-xs font-semibold'
                  : 'hover:text-[var(--color-text)]'
              }`}
            >
              <span>Laporan</span>
            </button>
          </div>
        )}

        {/* Sub-Header Kontrol di mode 'all' */}
        {!searchQuery && navMode === 'all' && (
          <div className="flex items-center justify-between text-[10px] text-[var(--color-muted)] px-1">
            <span>Navigasi Siklus Bisnis</span>
            <div className="flex gap-2">
              <button 
                onClick={() => toggleAll(true)} 
                className="hover:text-[var(--color-text)] underline cursor-pointer"
              >
                Buka
              </button>
              <span>•</span>
              <button 
                onClick={() => toggleAll(false)} 
                className="hover:text-[var(--color-text)] underline cursor-pointer"
              >
                Tutup
              </button>
            </div>
          </div>
        )}
      </div>

      {/* 2. SCROLLABLE MENU BODY */}
      <div className="flex-1 min-h-0 overflow-y-auto py-2">
        {moduleRegistryError && (
          <div role="alert" className="mx-3 mb-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-active)] px-3 py-2 text-xs leading-relaxed text-[var(--color-sidebar-text-hover)]">
            {moduleRegistryError}
          </div>
        )}

        {/* TAMPILAN A: HASIL PENCARIAN INSTAN */}
        {searchQuery.trim() !== '' ? (
          <div className="px-2 space-y-1">
            <div className="px-3 py-1.5 text-[10px] uppercase font-semibold text-[var(--color-muted)] tracking-wider">
              Ditemukan {searchResults.length} Menu
            </div>
            {searchResults.length === 0 ? (
              <div className="px-4 py-8 text-center text-xs text-[var(--color-muted)]">
                Tidak ada modul yang cocok dengan "{searchQuery}".
              </div>
            ) : (
              <ul className="space-y-0.5">
                {searchResults.map(item => (
                  <div key={item.nav_id} className="relative">
                    {renderItem(item)}
                    <div className="px-5 text-[9px] text-[var(--color-muted)] -mt-0.5 mb-1 opacity-70">
                      Grup: {item.groupLabel}
                    </div>
                  </div>
                ))}
              </ul>
            )}
          </div>
        ) : navMode === 'trx' ? (
          /* TAMPILAN B: TRANSAKSI OPERASIONAL TERPADU */
          renderClusters(TRANSAKSI_CLUSTERS, 'Transaksi')
        ) : navMode === 'master' ? (
          /* TAMPILAN C: MASTER DATA TERPADU (SINGLE TRUTH) */
          renderClusters(MASTER_CLUSTERS, 'Master')
        ) : navMode === 'rep' ? (
          /* TAMPILAN D: LAPORAN & ANALITIK TERKLUSTER */
          renderClusters(LAPORAN_CLUSTERS, 'Laporan')
        ) : (
          /* TAMPILAN E: MODE STANDAR 'SEMUA' (SIKLUS BISNIS) */
          filteredGroups.map(group => (
            <div key={group.id} id={`sb-group-${group.id}`} className="mb-1.5">
              <button
                id={`sb-label-${group.id}`}
                onClick={group.toggleable !== false ? () => toggle(group.id) : undefined}
                className={`w-full text-left px-3 py-1.5 text-xs text-[var(--color-sidebar-text)] font-semibold uppercase tracking-wider flex items-center gap-2 transition-colors ${
                  (expanded[group.id] || group.toggleable === false) 
                    ? 'opacity-100 text-[var(--color-sidebar-text-hover)]' 
                    : 'opacity-70 hover:opacity-100 hover:text-[var(--color-sidebar-text-hover)]'
                } ${group.toggleable !== false ? 'cursor-pointer' : 'cursor-default'}`}
              >
                {group.icon && <span className="opacity-80 text-sm">{group.icon}</span>}
                <span className="truncate">{group.label}</span>
                {group.toggleable !== false && (
                  <svg className={`ml-auto w-3 h-3 transition-transform duration-200 opacity-60 ${expanded[group.id] ? '' : '-rotate-90'}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                )}
              </button>

              {(expanded[group.id] || group.toggleable === false) && (
                <ul id={`sb-menu-${group.id}`} className="mt-0.5 space-y-0.5">
                  {group.items.map((item) => renderItem(item))}
                </ul>
              )}
            </div>
          ))
        )}
      </div>

      {/* 3. FOOTER STATUS BAR (QUICK SYSTEM INFO) */}
      <div className="p-2.5 border-t border-[var(--color-sidebar-border)] bg-[var(--color-sidebar-bg)] shrink-0 flex items-center justify-between text-[10px] text-[var(--color-muted)]">
        <span className="truncate font-mono">
          {user?.username ? `@${user.username}` : 'coffeecoGL'}
        </span>
        <span className="px-1.5 py-0.5 rounded bg-[var(--color-card)] border border-[var(--color-border)] uppercase tracking-wider font-semibold text-[9px]">
          {isReserved ? user?.role || 'ADMIN' : 'OPERATOR'}
        </span>
      </div>
    </aside>
  );
}

