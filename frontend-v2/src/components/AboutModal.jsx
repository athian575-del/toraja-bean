import React, { useMemo } from 'react';
import Modal from './ui/Modal';
import Logo from './ui/Logo';
import CeplokHeroAnimation from './CeplokHeroAnimation';
import { useAppContext } from '../context/AppContext';
import { useAuth } from '../context/AuthContext';

function getClientDiagnostics() {
  if (typeof window === 'undefined') {
    return {
      browserName: 'Browser Modern',
      osName: 'Komputer / Laptop',
      isOnline: 'Online',
    };
  }

  const ua = navigator.userAgent;
  let browserName = 'Browser Modern';
  if (ua.includes('Edg/')) browserName = 'Microsoft Edge';
  else if (ua.includes('Chrome/')) browserName = 'Google Chrome';
  else if (ua.includes('Firefox/')) browserName = 'Mozilla Firefox';
  else if (ua.includes('Safari/') && !ua.includes('Chrome/')) browserName = 'Apple Safari';

  let osName = 'Komputer / Laptop';
  if (ua.includes('Windows NT 10.0') || ua.includes('Windows NT 11.0')) osName = 'Windows 10 / 11';
  else if (ua.includes('Windows NT 6.3')) osName = 'Windows 8.1';
  else if (ua.includes('Windows NT 6.1')) osName = 'Windows 7';
  else if (ua.includes('Mac OS X')) osName = 'Apple macOS';
  else if (ua.includes('Linux')) osName = 'Linux Desktop';
  else if (ua.includes('Android')) osName = 'Android Device';
  else if (ua.includes('iPhone') || ua.includes('iPad')) osName = 'Apple iOS';

  const isOnline = navigator.onLine ? 'Terhubung (Online)' : 'Terputus (Offline)';

  return { browserName, osName, isOnline };
}

export default function AboutModal({ isOpen, onClose }) {
  const { settings, isGlobalNode, versionInfo } = useAppContext();
  const { user } = useAuth();

  const appName = 'Lima Telor Ceplok';
  const companyName = settings?.nama_brand || settings?.nama_usaha || settings?.company_name || 'PT. Perusahaan Pemakai';
  const nodeLabel = isGlobalNode ? 'Kantor Pusat' : 'Cabang / Proyek Operasional';
  const displayVersion = versionInfo?.display || 'RC29-v9';
  const dbLabel = versionInfo?.db_label || versionInfo?.db_version || 'DBV-87';

  const diag = useMemo(() => getClientDiagnostics(), []);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Tentang Aplikasi & Sesi Sistem"
      size="xl"
      closeOnBackdrop={false}
      closeOnEscape={false}
      footer={
        <div className="w-full flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs text-muted">
            <span className="inline-block w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-[11px] font-mono">Sistem Aktif • {diag.isOnline}</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="px-5 py-2 text-xs font-semibold rounded-lg bg-primary text-white hover:bg-primary-hover shadow-xs transition-all cursor-pointer select-none"
          >
            Tutup Jendela
          </button>
        </div>
      }
    >
      {/* Animasi tulisan bergerak halus ke atas (Marquee / Smooth Credit Roll) */}
      <style>{`
        @keyframes ceplokSmoothRoll {
          0% {
            transform: translateY(0%);
          }
          100% {
            transform: translateY(-50%);
          }
        }
        .ceplok-roll-track {
          animation: ceplokSmoothRoll 32s linear infinite;
        }
        .ceplok-roll-viewport:hover .ceplok-roll-track {
          animation-play-state: paused;
        }
      `}</style>

      {/* WADAH UTAMA: KIRI GAMBAR FULL MEJA MAKAN, KANAN TULISAN BERGERAK */}
      <div className="relative w-full h-[480px] rounded-xl overflow-hidden border border-border bg-slate-950 flex flex-col md:flex-row shadow-sm">
        {/* ======================================================== */}
        {/* PANEL KIRI (HADAP MONITOR): GAMBAR ANIMASI FULL DISPLAY  */}
        {/* ======================================================== */}
        <div className="flex-1 h-full relative overflow-hidden bg-slate-900 order-1">
          <CeplokHeroAnimation height="100%" className="w-full h-full" />

          {/* Badge Translusen Elegan Pojok Kiri Atas */}
          <div className="absolute top-3 left-3 px-3 py-1 rounded-full bg-black/45 backdrop-blur-md border border-white/15 text-white/90 text-[11px] font-mono shadow-sm pointer-events-none select-none">
            Coffee Co.
          </div>
        </div>

        {/* ======================================================== */}
        {/* PANEL KANAN (HADAP MONITOR): TULISAN BERGERAK HALUS      */}
        {/* ======================================================== */}
        <div className="w-full md:w-[360px] lg:w-[390px] h-full bg-slate-900/95 backdrop-blur-md border-t md:border-t-0 md:border-l border-white/10 text-slate-100 flex flex-col z-20 shrink-0 select-none order-2">
          {/* Header Panel Kanan (Tetap Diam di Atas) */}
          <div className="p-4 border-b border-white/10 flex items-center gap-3 shrink-0 bg-slate-950/50">
            <div className="p-1.5 rounded-lg bg-white/10 border border-white/10 shrink-0 flex items-center justify-center">
              <Logo
                type="icon"
                size={28}
                variant="white"
                brandName={appName}
              />
            </div>
            <div className="min-w-0">
              <h3 className="font-bold text-sm text-white tracking-tight leading-tight truncate">
                {appName}
              </h3>
              <p className="text-[11px] text-amber-400 font-medium">
                Sistem Operasional & Buku Besar
              </p>
            </div>
          </div>

          {/* Area Teks Bergerak Halus dengan Masking Fade Gradien */}
          <div
            className="flex-1 overflow-hidden relative ceplok-roll-viewport cursor-default"
            style={{
              maskImage: 'linear-gradient(to bottom, transparent, black 8%, black 92%, transparent)',
              WebkitMaskImage: 'linear-gradient(to bottom, transparent, black 8%, black 92%, transparent)',
            }}
          >
            <div className="ceplok-roll-track p-4 space-y-5">
              {/* LOOP BLOK 1 */}
              <div className="space-y-4">
                {/* 1. KARTU PENGGUNA AKTIF */}
                <div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2">
                  <div className="flex items-center gap-1.5 text-amber-400">
                    <span className="text-sm">👤</span>
                    <span className="text-[11px] uppercase font-bold tracking-wider">
                      Pengguna Aktif
                    </span>
                  </div>
                  <div className="space-y-1 text-xs">
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Nama:</span>
                      <span className="font-semibold text-white truncate max-w-[160px]">
                        {user?.full_name || user?.username || 'Operator ERP'}
                      </span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Username:</span>
                      <span className="font-mono text-amber-300">@{user?.username || 'user'}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Hak Akses:</span>
                      <span className="px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] font-mono font-bold">
                        {user?.role ? user.role.toUpperCase() : 'OPERATOR'}
                      </span>
                    </div>
                    <div className="flex justify-between items-center py-0.5">
                      <span className="text-slate-400 text-[11px]">Entitas / Cabang:</span>
                      <span className="font-medium text-slate-200 truncate max-w-[160px]" title={`${companyName} (${nodeLabel})`}>
                        {companyName} ({nodeLabel})
                      </span>
                    </div>
                  </div>
                </div>

                {/* 2. PILAR EKOSISTEM */}
                <div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2.5">
                  <div className="flex items-center gap-1.5 text-amber-300">
                    <span className="text-sm">🏛️</span>
                    <span className="text-[11px] uppercase font-bold tracking-wider">
                      Pilar Ekosistem
                    </span>
                  </div>
                  <div className="space-y-2 text-xs text-slate-300">
                    {/* 1. Coffee Co. */}
                    <div className="py-1 border-b border-white/5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-amber-400 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">Coffee Co.</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-white/10 border border-white/15 text-slate-300 text-[9.5px] font-mono font-medium shrink-0">
                          Project House & Core Workspace
                        </span>
                      </div>
                    </div>

                    {/* 2. C.E.P.L.O.K. */}
                    <div className="py-1 border-b border-white/5 space-y-0.5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-amber-500 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">C.E.P.L.O.K.</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-amber-500/15 border border-amber-500/30 text-amber-300 text-[9.5px] font-mono font-medium shrink-0">
                          Application Layer (ERP)
                        </span>
                      </div>
                      <p className="text-[10px] text-amber-200/90 pl-3 leading-tight font-mono">
                        Core Enterprise Planning, Ledger & Operational Kernel
                      </p>
                    </div>

                    {/* 3. Kopi Tubruk v1.00 */}
                    <div className="py-1 border-b border-white/5 space-y-0.5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-emerald-400 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">Kopi Tubruk v1.00</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[9.5px] font-mono font-medium shrink-0">
                          Database Core Kernel
                        </span>
                      </div>
                      <p className="text-[10px] text-emerald-200/90 pl-3 leading-tight font-mono">
                        Kernel Of Persistent Integrity: Transactional Unified Backend, Raw & Unfiltered Kongsi
                      </p>
                    </div>

                    {/* 4. A.T.H.I.A.N. */}
                    <div className="py-1 space-y-0.5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-blue-400 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">A.T.H.I.A.N.</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-blue-500/15 border border-blue-500/30 text-sky-300 text-[9.5px] font-mono font-medium shrink-0">
                          System Architect & Logic Orchestrator
                        </span>
                      </div>
                      <p className="text-[10px] text-sky-200/90 pl-3 leading-tight font-mono">
                        Architect of Tactical Heuristics, Integration & Analytical Navigation
                      </p>
                    </div>
                  </div>
                </div>

                {/* 3. KARTU BROWSER & JARINGAN (GABUNGAN) */}
                <div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2">
                  <div className="flex items-center gap-1.5 text-blue-400">
                    <span className="text-sm">🌐</span>
                    <span className="text-[11px] uppercase font-bold tracking-wider">
                      Browser & Jaringan
                    </span>
                  </div>
                  <div className="space-y-1 text-xs">
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Sistem Operasi:</span>
                      <span className="font-medium text-slate-200">{diag.osName}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Peramban:</span>
                      <span className="font-medium text-slate-200">{diag.browserName}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Status Koneksi:</span>
                      <span className="font-semibold text-emerald-400">{diag.isOnline}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5">
                      <span className="text-slate-400 text-[11px]">Engine Klien:</span>
                      <span className="font-mono text-slate-300">React 19 + Vite</span>
                    </div>
                  </div>
                </div>

                {/* 4. KREDIT RINGKAS */}
                <div className="pt-2 text-center space-y-1">
                  <p className="text-[11px] text-slate-400">
                    Dikembangkan oleh <strong className="text-white">Coffee Co.</strong>
                  </p>
                  <p className="text-xs italic text-amber-300 font-serif">
                    "Sederhana, matang, siap eksekusi."
                  </p>
                </div>
              </div>

              {/* LOOP BLOK 2 (DUPLIKASI PERSIS UNTUK SIKLUS LOOPING SEAMLESS) */}
              <div className="space-y-4 border-t border-dashed border-white/20 pt-6">
                <div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2">
                  <div className="flex items-center gap-1.5 text-amber-400">
                    <span className="text-sm">👤</span>
                    <span className="text-[11px] uppercase font-bold tracking-wider">
                      Pengguna Aktif
                    </span>
                  </div>
                  <div className="space-y-1 text-xs">
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Nama:</span>
                      <span className="font-semibold text-white truncate max-w-[160px]">
                        {user?.full_name || user?.username || 'Operator ERP'}
                      </span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Username:</span>
                      <span className="font-mono text-amber-300">@{user?.username || 'user'}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Hak Akses:</span>
                      <span className="px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] font-mono font-bold">
                        {user?.role ? user.role.toUpperCase() : 'OPERATOR'}
                      </span>
                    </div>
                    <div className="flex justify-between items-center py-0.5">
                      <span className="text-slate-400 text-[11px]">Entitas / Cabang:</span>
                      <span className="font-medium text-slate-200 truncate max-w-[160px]">
                        {companyName} ({nodeLabel})
                      </span>
                    </div>
                  </div>
                </div>

                {/* 2. PILAR EKOSISTEM */}
                <div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2.5">
                  <div className="flex items-center gap-1.5 text-amber-300">
                    <span className="text-sm">🏛️</span>
                    <span className="text-[11px] uppercase font-bold tracking-wider">
                      Pilar Ekosistem
                    </span>
                  </div>
                  <div className="space-y-2 text-xs text-slate-300">
                    {/* 1. Coffee Co. */}
                    <div className="py-1 border-b border-white/5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-amber-400 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">Coffee Co.</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-white/10 border border-white/15 text-slate-300 text-[9.5px] font-mono font-medium shrink-0">
                          Project House & Core Workspace
                        </span>
                      </div>
                    </div>

                    {/* 2. C.E.P.L.O.K. */}
                    <div className="py-1 border-b border-white/5 space-y-0.5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-amber-500 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">C.E.P.L.O.K.</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-amber-500/15 border border-amber-500/30 text-amber-300 text-[9.5px] font-mono font-medium shrink-0">
                          Application Layer (ERP)
                        </span>
                      </div>
                      <p className="text-[10px] text-amber-200/90 pl-3 leading-tight font-mono">
                        Core Enterprise Planning, Ledger & Operational Kernel
                      </p>
                    </div>

                    {/* 3. Kopi Tubruk v1.00 */}
                    <div className="py-1 border-b border-white/5 space-y-0.5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-emerald-400 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">Kopi Tubruk v1.00</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[9.5px] font-mono font-medium shrink-0">
                          Database Core Kernel
                        </span>
                      </div>
                      <p className="text-[10px] text-emerald-200/90 pl-3 leading-tight font-mono">
                        Kernel Of Persistent Integrity: Transactional Unified Backend, Raw & Unfiltered Kongsi
                      </p>
                    </div>

                    {/* 4. A.T.H.I.A.N. */}
                    <div className="py-1 space-y-0.5">
                      <div className="flex items-center justify-between gap-1.5 flex-wrap">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-blue-400 font-bold shrink-0">●</span>
                          <strong className="text-white text-xs">A.T.H.I.A.N.</strong>
                        </div>
                        <span className="px-1.5 py-0.5 rounded bg-blue-500/15 border border-blue-500/30 text-sky-300 text-[9.5px] font-mono font-medium shrink-0">
                          System Architect & Logic Orchestrator
                        </span>
                      </div>
                      <p className="text-[10px] text-sky-200/90 pl-3 leading-tight font-mono">
                        Architect of Tactical Heuristics, Integration & Analytical Navigation
                      </p>
                    </div>
                  </div>
                </div>

                {/* 3. KARTU BROWSER & JARINGAN (GABUNGAN) */}
                <div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2">
                  <div className="flex items-center gap-1.5 text-blue-400">
                    <span className="text-sm">🌐</span>
                    <span className="text-[11px] uppercase font-bold tracking-wider">
                      Browser & Jaringan
                    </span>
                  </div>
                  <div className="space-y-1 text-xs">
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Sistem Operasi:</span>
                      <span className="font-medium text-slate-200">{diag.osName}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Peramban:</span>
                      <span className="font-medium text-slate-200">{diag.browserName}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5 border-b border-white/5">
                      <span className="text-slate-400 text-[11px]">Status Koneksi:</span>
                      <span className="font-semibold text-emerald-400">{diag.isOnline}</span>
                    </div>
                    <div className="flex justify-between items-center py-0.5">
                      <span className="text-slate-400 text-[11px]">Engine Klien:</span>
                      <span className="font-mono text-slate-300">React 19 + Vite</span>
                    </div>
                  </div>
                </div>

                {/* 4. KREDIT RINGKAS */}
                <div className="pt-2 text-center space-y-1">
                  <p className="text-[11px] text-slate-400">
                    Dikembangkan oleh <strong className="text-white">Coffee Co.</strong>
                  </p>
                  <p className="text-xs italic text-amber-300 font-serif">
                    "Sederhana, matang, siap eksekusi."
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Footer Panel Kanan (Tetap Diam di Bawah) */}
          <div className="p-3 border-t border-white/10 bg-slate-950/60 flex items-center justify-between text-[11px] text-slate-400 shrink-0">
            <span className="text-slate-400">Arahkan kursor untuk jeda</span>
            <span className="font-mono text-amber-400/90 text-[10px]">
              {displayVersion} • {dbLabel}
            </span>
          </div>
        </div>
      </div>
    </Modal>
  );
}
