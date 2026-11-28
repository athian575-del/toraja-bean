import { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { getSettings, getAppStatus, getVersion } from '../api/settings';
import { ConnectionManager } from '../services/ConnectionManager';
import { MutationEngine } from '../services/MutationEngine';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [appState, setAppState] = useState({
    isLoading: true,
    isSetupComplete: false,
    isGlobalNode: false,
    settings: {},
    versionInfo: {},
    error: null
  });

  const isFetchingRef = useRef(false);

  const loadAppStatus = useCallback(async (silent = false) => {
    if (isFetchingRef.current) return;
    isFetchingRef.current = true;
    try {
      // Hanya aktifkan full-screen loading spinner jika sistem memang belum di-setup
      if (!silent) {
        setAppState(prev => (prev.isSetupComplete ? prev : { ...prev, isLoading: true, error: null }));
      }

      // L3 follow-up: boot HARUS jalan tanpa login. getAppStatus = endpoint
      // publik boolean-only. Full settings/version hanya di-fetch saat sudah
      // ada token (post-login) — mencegah 401 -> reload loop saat splash.
      const token = localStorage.getItem('gl_token');
      const [status, settings, versionInfo] = await Promise.all([
        getAppStatus(),
        token ? getSettings().catch(() => ({})) : Promise.resolve({}),
        token ? getVersion().catch(() => ({})) : Promise.resolve({}),
      ]);

      const isSetupComplete = !!status.setup_complete;
      const isGlobalNode = !!status.is_global_node;

      setAppState({
        isLoading: false,
        isSetupComplete,
        isGlobalNode,
        settings,
        versionInfo,
        error: null
      });
    } catch (err) {
      setAppState(prev => ({
        ...prev,
        isLoading: false,
        error: prev.isSetupComplete ? null : (err.message || "Gagal memuat status aplikasi. Pastikan backend aktif.")
      }));
    } finally {
      isFetchingRef.current = false;
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(loadAppStatus, 0);
    ConnectionManager.start();
    MutationEngine.start();
    return () => window.clearTimeout(timer);
  }, []);

  return (
    <AppContext.Provider value={{ ...appState, reloadAppStatus: loadAppStatus }}>
      {children}
    </AppContext.Provider>
  );
}

export function useAppContext() {
  return useContext(AppContext);
}
