import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import {
  me, login as apiLogin, logout as apiLogout,
  overrideAdmin as apiOverrideAdmin, refreshTokenSession as apiRefreshToken,
  heartbeat as apiHeartbeat,
} from '../api/auth';
import { EventBus, EVENTS } from '../services/EventBus';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('gl_token') || null);
  const [loading, setLoading] = useState(true);
  const [sessionExpired, setSessionExpired] = useState(false);

  useEffect(() => {
    async function checkAuth() {
      const storedToken = localStorage.getItem('gl_token');
      if (storedToken) {
        try {
          const userData = await me();
          setUser(userData);
          setToken(storedToken);
        } catch {
          apiLogout();
          setUser(null);
          setToken(null);
        }
      }
      setLoading(false);
    }
    checkAuth();
  }, []);

  // Listen to honest 401 failure: show session overlay without page reload
  useEffect(() => {
    const unsub = EventBus.on(EVENTS.REQUIRE_LOGIN, () => {
      setSessionExpired(true);
    });
    return unsub;
  }, []);

  // Heartbeat interval: rolling session every 30 minutes
  // only when visible, authenticated, and not quarantined.
  useEffect(() => {
    if (!token || !user || user.is_quarantined || window.__quarantineSession) {
      return undefined;
    }

    const intervalMs = 30 * 60 * 1000;
    const intervalId = setInterval(async () => {
      if (document.visibilityState === 'visible' && !sessionExpired) {
        try {
          const freshData = await apiHeartbeat();
          if (freshData?.token) {
            setToken(freshData.token);
          }
        } catch {
          // If heartbeat fails, client.js handles silent refresh or triggers REQUIRE_LOGIN
        }
      }
    }, intervalMs);

    return () => clearInterval(intervalId);
  }, [token, user, sessionExpired]);

  // applySession: satu pintu untuk semua penerbitan sesi (login, override-admin,
  // refresh-token, heartbeat) — flag onboarding (must_handover / is_quarantined)
  // dan zona_waktu selalu ikut tersimpan di state.
  const applySession = useCallback((data) => {
    if (!data?.token) return data;
    setToken(data.token);
    setUser({
      username: data.username,
      role: data.role,
      worker_kode: data.worker_kode || data.anchor_1 || null,
      effective_permissions: data.effective_permissions ?? null,
      nama: data.nama,
      access_scope: data.access_scope,
      branch_id: data.branch_id,
      zona_waktu: data.zona_waktu || 'Asia/Jakarta',
      must_handover: !!data.must_handover,
      is_quarantined: !!data.is_quarantined,
    });
    return data;
  }, []);

  const login = async (username, password) => {
    const data = await apiLogin(username, password);
    applySession(data);
    setSessionExpired(false);
    return data;
  };

  const overrideAdmin = async (username, nama, password) =>
    applySession(await apiOverrideAdmin(username, nama, password));

  const refreshSession = async () => applySession(await apiRefreshToken());

  const clearSessionExpired = () => setSessionExpired(false);

  const logout = () => {
    apiLogout();
    setToken(null);
    setUser(null);
    setSessionExpired(false);
  };

  return (
    <AuthContext.Provider value={{
      token, user, loading, login, logout,
      overrideAdmin, refreshSession, isAuthenticated: !!token,
      sessionExpired, clearSessionExpired,
      zona_waktu: user?.zona_waktu || 'Asia/Jakarta',
    }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  return useContext(AuthContext);
}
