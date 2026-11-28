import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import Logo from '../components/ui/Logo';
import sidebarData from '../data/sidebar.json';
import { useAppContext } from '../context/AppContext';
import { useAuth } from '../context/AuthContext';
import { EventBus, EVENTS } from '../services/EventBus';
import { ConnectionManager, CONNECTION_STATE } from '../services/ConnectionManager';
import { MutationEngine } from '../services/MutationEngine';
import SyncQueueModal from '../components/SyncQueueModal';
import AboutModal from '../components/AboutModal';

function findPanduanUrl() {
  for (const group of sidebarData.groups) {
    for (const item of group.items) {
      if (item.nav_id === 'nav-panduan') return item.action?.url ?? null;
    }
  }
  return null;
}

const panduanUrl = findPanduanUrl();

export default function Topbar({ onSidebarToggle }) {
  const { settings, versionInfo } = useAppContext();
  const { logout, user } = useAuth();

  // 1. Identitas Aplikasi (Platform Software ERP)
  const appName = versionInfo?.app_name || 'Lima Telor Ceplok';
  const appVersion = versionInfo?.identity || '...';

  // 2. Identitas Badan Usaha Pemakai (Tenant / Company Profile)
  const companyName = settings?.nama_brand || settings?.nama_usaha || settings?.company_name || 'Perusahaan';
  const companyLogo = settings?.company_logo;

  const [connState, setConnState] = useState(ConnectionManager.state);
  const [pendingCount, setPendingCount] = useState(0);
  const [blockedCount, setBlockedCount] = useState(0);
  const [isQueueModalOpen, setIsQueueModalOpen] = useState(false);
  const [isAboutModalOpen, setIsAboutModalOpen] = useState(false);

  useEffect(() => {
    // Initial fetch of metrics
    MutationEngine.getTelemetry().then(m => {
      setPendingCount(m.queue_depth);
      setBlockedCount(m.blocked || 0);
    });

    const onConnReady = ({ state }) => setConnState(state);
    const onConnLost = ({ state }) => setConnState(state);
    
    const onQueueUpdate = async () => {
      const m = await MutationEngine.getTelemetry();
      setPendingCount(m.queue_depth);
      setBlockedCount(m.blocked || 0);
    };

    EventBus.on(EVENTS.CONNECTION_READY, onConnReady);
    EventBus.on(EVENTS.CONNECTION_LOST, onConnLost);
    EventBus.on(EVENTS.QUEUE_CREATED, onQueueUpdate);
    EventBus.on(EVENTS.QUEUE_SYNCED, onQueueUpdate);
    EventBus.on(EVENTS.QUEUE_FAILED, onQueueUpdate);
    EventBus.on(EVENTS.QUEUE_CONFLICT, onQueueUpdate);
    EventBus.on(EVENTS.QUEUE_RETRY, onQueueUpdate);
    EventBus.on(EVENTS.QUEUE_SYNCING, onQueueUpdate);

    return () => {
      EventBus.off(EVENTS.CONNECTION_READY, onConnReady);
      EventBus.off(EVENTS.CONNECTION_LOST, onConnLost);
      EventBus.off(EVENTS.QUEUE_CREATED, onQueueUpdate);
      EventBus.off(EVENTS.QUEUE_SYNCED, onQueueUpdate);
      EventBus.off(EVENTS.QUEUE_FAILED, onQueueUpdate);
      EventBus.off(EVENTS.QUEUE_CONFLICT, onQueueUpdate);
      EventBus.off(EVENTS.QUEUE_RETRY, onQueueUpdate);
      EventBus.off(EVENTS.QUEUE_SYNCING, onQueueUpdate);
    };
  }, []);

  const getConnectionColor = () => {
    if (connState === CONNECTION_STATE.READY || connState === CONNECTION_STATE.ONLINE) return 'var(--green)';
    if (connState === CONNECTION_STATE.DEGRADED) return 'var(--yellow)';
    return 'var(--red)';
  };

  return (
    <div
      className="border-b border-border bg-card shrink-0 flex items-center justify-between px-4"
      style={{ height: '72px' }}
    >
      {/* Kiri */}
      <div className="flex items-center gap-4">
        <button
          onClick={onSidebarToggle}
          className="text-muted p-2 rounded-md hover:bg-bg-hover hover:text-text transition-colors text-lg flex items-center justify-center"
          aria-label="Toggle Sidebar"
        >
          ☰
        </button>

        {/* Logo & App Identity (Kiri: Platform Software ERP) - Interaktif Slot Menu About */}
        <button
          type="button"
          onClick={() => setIsAboutModalOpen(true)}
          className="flex items-center gap-2.5 border-l border-border pl-3 pr-2 py-1 -my-1 rounded-lg hover:bg-bg-hover hover:border-border/80 transition-all text-left cursor-pointer group focus:outline-none focus:ring-1 focus:ring-primary/40 select-none min-w-0"
          title={`${appName} • ${versionInfo?.display || ''} (${versionInfo?.db_label || 'DBV-87'}) — Klik untuk melihat Tentang Aplikasi`}
        >
          <div className="p-1 rounded-md bg-surface border border-border/80 group-hover:border-primary/40 group-hover:shadow-xs transition-all shrink-0 flex items-center justify-center">
            <Logo 
              type="icon" 
              size={26} 
              variant="master" 
              brandName={appName} 
              brandTagline={versionInfo?.idiom_name || ''} 
            />
          </div>
          <div className="flex flex-col min-w-0">
            <div className="flex items-center gap-1.5 min-w-0">
              <span id="app-name-topbar" className="font-bold text-xs sm:text-sm text-text group-hover:text-primary transition-colors truncate max-w-[120px] sm:max-w-[180px]">
                {appName}
              </span>
              <span className="font-mono text-[10px] font-semibold px-1.5 py-0.5 rounded bg-surface border border-border text-muted shrink-0 group-hover:border-primary/30 group-hover:text-primary transition-colors">
                {versionInfo?.display || 'RC29-v9'}
              </span>
            </div>
            <span className="text-[10px] text-muted opacity-75 flex items-center gap-1 truncate">
              <span className="font-semibold text-text-muted">C.E.P.L.O.K.</span>
              <span className="opacity-40">•</span>
              <span className="text-[9px]">Tentang Aplikasi ℹ️</span>
            </span>
          </div>
        </button>

        {panduanUrl && (
          <a
            href={panduanUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="text-muted p-2 rounded-md hover:bg-bg-hover hover:text-text transition-colors ml-2 flex items-center justify-center"
            aria-label="Bantuan"
          >
            ❓
          </a>
        )}

        <Link
          to="/field/upah"
          className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-warning/15 text-warning hover:bg-warning/25 border border-warning/30 transition-colors text-xs font-semibold ml-2"
          title="Buka Portal Mandor & Absensi Lapangan (Mode Draf)"
        >
          <span>👷</span>
          <span className="hidden sm:inline">Mode Lapangan</span>
        </Link>
      </div>

      {/* Kanan */}
      <div className="flex items-center gap-3 text-sm text-muted">
        {/* Indikator Status Koneksi:
            - Untuk User Biasa / Operasional: Murni penanda status pasif (titik hijau/kuning/merah), tanpa angka teknis & tanpa akses modal.
            - Untuk Super User (owner/admin): Tombol interaktif untuk memantau & mengelola antrean sinkronisasi. */}
        {user?.role === 'owner' || user?.role === 'admin' ? (
          <button
            type="button"
            onClick={() => setIsQueueModalOpen(true)}
            className="flex items-center gap-2 px-2.5 py-1 bg-bg-hover hover:bg-bg-hover/80 active:scale-95 rounded-md border border-border transition-all cursor-pointer select-none"
            title={`Status: ${connState}${blockedCount > 0 ? ` | Menunggu: ${blockedCount}` : ''} - Kelola Antrean (Super User)`}
          >
            <div style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: getConnectionColor() }} />
            {pendingCount > 0 && (
              <span className="text-xs font-bold" style={{ color: 'var(--yellow)' }}>
                {pendingCount}
              </span>
            )}
          </button>
        ) : (
          <div
            className="flex items-center px-2 py-1.5 bg-bg-hover rounded-md border border-border select-none"
            title={connState === CONNECTION_STATE.READY || connState === CONNECTION_STATE.ONLINE ? 'Terhubung' : 'Koneksi Terputus'}
          >
            <div style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: getConnectionColor() }} />
          </div>
        )}

        {/* Identitas Bisnis Pemakai (Kanan: Profil Usaha / Tenant) */}
        <div className="flex items-center gap-2 pl-3 border-l border-border py-1">
          {companyLogo ? (
            <img
              src={companyLogo}
              alt={companyName}
              className="w-7 h-7 rounded-md object-contain bg-surface border border-border p-0.5 shrink-0"
              onError={(e) => { e.target.style.display = 'none'; }}
            />
          ) : (
            <div className="w-7 h-7 rounded-md bg-primary/10 border border-primary/20 flex items-center justify-center text-xs font-bold text-primary shrink-0 select-none">
              {companyName ? companyName.charAt(0).toUpperCase() : '🏢'}
            </div>
          )}
          <span id="company-name-top" className="font-semibold text-text text-sm truncate max-w-[150px] sm:max-w-[220px]" title={companyName}>
            {companyName}
          </span>
        </div>

        {/* Tombol Logout */}
        <button
          id="btn-logout"
          onClick={logout}
          title={`Logout (${user?.username || ''})`}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-border text-muted hover:bg-red-500/10 hover:text-red-400 hover:border-red-500/30 transition-colors text-xs font-medium"
        >
          <span>&#x23FB;</span>
          <span>Logout</span>
        </button>
      </div>

      {/* Modal Pengelola Antrean Khusus Super User */}
      {(user?.role === 'owner' || user?.role === 'admin') && (
        <SyncQueueModal
          isOpen={isQueueModalOpen}
          onClose={() => setIsQueueModalOpen(false)}
        />
      )}

      {/* Modal Tentang Aplikasi (About) */}
      <AboutModal
        isOpen={isAboutModalOpen}
        onClose={() => setIsAboutModalOpen(false)}
      />
    </div>
  );
}
