import { useEffect, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import Sidebar from './Sidebar';
import Topbar from './Topbar';
import { useAuth } from '../context/AuthContext';

function SessionGateOverlay({ user, login, onResolved }) {
  const defaultUsername = user?.username || (() => {
    try {
      const u = JSON.parse(localStorage.getItem('gl_user') || '{}');
      return u.username || '';
    } catch {
      return '';
    }
  })();

  const [username] = useState(defaultUsername);
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!password) {
      setError('Password wajib diisi.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      await login(username, password);
      onResolved();
    } catch (err) {
      setError(err?.message || 'Gagal masuk kembali. Periksa password Anda.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="w-full max-w-md bg-surface border border-border rounded-xl p-6 shadow-2xl space-y-4">
        <div className="text-center space-y-1">
          <div className="inline-flex p-3 rounded-full bg-warning/10 text-warning mb-2">
            <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m0 0v2m0-2h2m-2 0H10m4-6a4 4 0 10-8 0v4h8V9z" />
            </svg>
          </div>
          <h2 className="text-lg font-bold text-text">Sesi Telah Berakhir</h2>
          <p className="text-sm text-text-muted">
            Pekerjaan Anda tetap aman di layar ini. Masukkan kata sandi untuk melanjutkan tanpa memuat ulang halaman.
          </p>
        </div>

        {error && (
          <div className="p-3 text-sm text-danger bg-danger/10 border border-danger/20 rounded-lg">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-text-muted mb-1">Username</label>
            <input
              type="text"
              value={username}
              disabled
              className="w-full px-3 py-2 bg-bg border border-border rounded-lg text-text-muted cursor-not-allowed text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-text-muted mb-1">Kata Sandi</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Masukkan password Anda"
              autoFocus
              className="w-full px-3 py-2 bg-bg border border-border rounded-lg text-text text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 bg-primary text-white font-medium text-sm rounded-lg hover:bg-primary-hover transition disabled:opacity-50"
          >
            {loading ? 'Memverifikasi...' : 'Buka Kunci Sesi'}
          </button>
        </form>
      </div>
    </div>
  );
}

export default function MainLayout() {
  const location = useLocation();
  const { user, login, sessionExpired, clearSessionExpired } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(() =>
    typeof window === 'undefined' || window.innerWidth >= 1024
  );

  useEffect(() => {
    if (window.innerWidth >= 1024) return undefined;

    const timer = window.setTimeout(() => setSidebarOpen(false), 0);
    return () => window.clearTimeout(timer);
  }, [location.pathname]);

  return (
    <div className="flex h-screen overflow-hidden bg-bg text-text">
      {sessionExpired && (
        <SessionGateOverlay
          user={user}
          login={login}
          onResolved={clearSessionExpired}
        />
      )}
      {sidebarOpen && (
        <button
          type="button"
          aria-label="Tutup sidebar"
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <Sidebar isOpen={sidebarOpen} />
      <div className="flex flex-col flex-1 overflow-hidden">
        <Topbar onSidebarToggle={() => setSidebarOpen(prev => !prev)} />
        <main className="flex-1 overflow-auto p-4">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
