import { ConnectionManager, CONNECTION_STATE } from '../services/ConnectionManager';
import { MutationEngine, MUTATION_PRIORITY } from '../services/MutationEngine';
import { EventBus, EVENTS } from '../services/EventBus';

const BASE = '/api';

// ── Single-flight silent refresh guard ──────────────────────────────────────
let _refreshPromise = null;

async function _performSilentRefresh() {
  if (!_refreshPromise) {
    _refreshPromise = (async () => {
      const token = localStorage.getItem('gl_token');
      if (!token) throw new Error('No token for refresh');
      const deviceId = localStorage.getItem('coffeeco_device_id');
      const refreshHeaders = {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
      };
      if (deviceId) refreshHeaders['X-Device-Id'] = deviceId;
      const res = await fetch(BASE + '/auth/refresh-token', {
        method: 'POST',
        headers: refreshHeaders,
        credentials: 'include',
        body: JSON.stringify({}),
      });
      if (!res.ok) throw new Error(`Refresh failed with status ${res.status}`);
      const data = await res.json();
      if (!data?.token) throw new Error('Invalid refresh response');
      localStorage.setItem('gl_token', data.token);
      try {
        const stored = JSON.parse(localStorage.getItem('gl_user') || '{}');
        localStorage.setItem('gl_user', JSON.stringify({
          ...stored,
          username: data.username,
          role: data.role,
          nama: data.nama,
          access_scope: data.access_scope,
          branch_id: data.branch_id,
          zona_waktu: data.zona_waktu || stored.zona_waktu || 'Asia/Jakarta',
          must_handover: !!data.must_handover,
          is_quarantined: !!data.is_quarantined,
        }));
      } catch { /* ignore */ }
      return data.token;
    })().finally(() => {
      _refreshPromise = null;
    });
  }
  return _refreshPromise;
}

// ── AUTH-SYNC FIX: kredensial diinjeksi SAAT KIRIM, bukan saat antre ────────
// Function declaration (hoisted) agar aman dipakai lintas modul (ada siklus
// import client <-> MutationEngine; siklus ini aman karena helper hanya
// dipanggil di dalam body fungsi saat runtime, bukan saat evaluasi modul).
export function getFreshAuthHeaders() {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('gl_token');
  if (token) headers['Authorization'] = 'Bearer ' + token;
  const deviceId = localStorage.getItem('coffeeco_device_id');
  if (deviceId) headers['X-Device-Id'] = deviceId;
  return headers;
}

export async function performSilentRefresh() {
  return _performSilentRefresh();
}

function shouldHandleOperational401(url) {
  return !url.includes('/api/auth/') && window.location.pathname !== '/login' && !window.__quarantineSession;
}

// ── Client Telemetry (Sistem Log Detail — docs/ACTIVE_SCOPE_LOG_DETAIL.md) ──
// Pagar: anti-rekursi (jangan log diri sendiri), anti-banjir (dedup 10 dtk),
// anti-bocor (tanpa payload form), nonaktif saat karantina & pra-login.
const _TEL_DEDUP_MS = 10 * 1000;
const _telLast = new Map();

function _telemetry(level, { method = '', endpoint = '', status = null, msg = '', action = '' } = {}) {
  try {
    if (window.__quarantineSession) return;
    if (endpoint === '/api/log/client') return;
    if (!localStorage.getItem('gl_token')) return;
    if (level === 'ERR') {
      const key = `${method}|${endpoint}|${status}|${msg}`;
      const now = Date.now();
      if (now - (_telLast.get(key) || 0) < _TEL_DEDUP_MS) return;
      _telLast.set(key, now);
    }
    fetch(BASE + '/log/client', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + (localStorage.getItem('gl_token') || ''),
      },
      keepalive: true,
      body: JSON.stringify({
        level, page: window.location.pathname, action,
        method, endpoint, status,
        msg: String(msg || '').slice(0, 500),
      }),
    }).catch(() => {}); // gagal kirim = diam (telemetry tidak boleh error baru)
  } catch { /* idem: diam total */ }
}

window.addEventListener('error', (e) =>
  _telemetry('ERR', { endpoint: '(window)', action: 'js-crash', msg: e?.message || 'error' }));
window.addEventListener('unhandledrejection', (e) =>
  _telemetry('ERR', { endpoint: '(promise)', action: 'js-crash', msg: e?.reason?.message || 'unhandledrejection' }));

async function _apiCallInner(method, path, body = null, isRetry = false) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
  };

  if (method === 'POST' || method === 'PUT' || method === 'PATCH') {
    try {
      opts.headers['Idempotency-Key'] = crypto.randomUUID();
    } catch {
      opts.headers['Idempotency-Key'] = Date.now().toString(36) + Math.random().toString(36).substr(2);
    }
  }

  if (body) opts.body = JSON.stringify(body);

  const url = path.startsWith('/inv/') ? path : BASE + path;

  const token = localStorage.getItem('gl_token');
  if (token) opts.headers['Authorization'] = 'Bearer ' + token;
  const deviceId = localStorage.getItem('coffeeco_device_id');
  if (deviceId) opts.headers['X-Device-Id'] = deviceId;

  const returnQueued = async (promise) => {
    const result = await promise;
    window.__lastMutationQueued = Date.now();
    return { ...result, _isQueued: true };
  };

  // TRANSPORT RESOLVER: Route to Queue if Offline
  // (Sesi karantina onboarding TIDAK boleh masuk antrean — wizard butuh
  // eksekusi langsung agar handshake auth tetap konsisten.)
  const isMutation = method === 'POST' || method === 'PUT' || method === 'PATCH' || method === 'DELETE';
  if (isMutation && ConnectionManager.state === CONNECTION_STATE.OFFLINE && !window.__quarantineSession) {
    console.warn(`[Transport Resolver] System Offline. Queueing ${method} ${url}`);
    return await returnQueued(MutationEngine.enqueue({
      method,
      url,
      payload: body,
      headers: opts.headers,
      priority: MUTATION_PRIORITY.NORMAL
    }));
  }

  let r;
  try {
    r = await fetch(url, opts);
  } catch (err) {
    // Hard network error (e.g., DNS, connection refused)
    if (isMutation) {
      console.warn(`[Transport Resolver] Network down. Queueing ${method} ${url}`);
      return await returnQueued(MutationEngine.enqueue({
        method,
        url,
        payload: body,
        headers: opts.headers,
        priority: MUTATION_PRIORITY.NORMAL
      }));
    }
    throw new Error(
      'Koneksi ke server terputus (Network Error). Pastikan backend aktif.',
      { cause: err }
    );
  }

  // Honest 401 handling: silent refresh, lalu retry SEKALI dengan token
  // TERBARU dari localStorage.
  // AUTH-SYNC FIX (heal lintas-tab): single-flight refresh hanya berlaku
  // per-tab. Jika tab lain BARU SAJA merotasi sesi, silent refresh di tab
  // ini bisa gagal (token lama sudah dicabut) sementara token baru sudah
  // tersimpan di localStorage — retry di bawah akan berhasil dan logout
  // palsu tidak terjadi. Logout hanya diputuskan bila retry DENGAN token
  // terbaru pun masih 401.
  if (r.status === 401 && shouldHandleOperational401(url)) {
    if (!isRetry) {
      try {
        await _performSilentRefresh();
      } catch {
        // Refresh gagal — jangan buru-buru logout; biarkan retry menguji
        // token terbaru dari localStorage (kemungkinan hasil rotasi tab lain).
      }
      return await _apiCallInner(method, path, body, true);
    }
    // isRetry && masih 401 → sesi benar-benar berakhir.
    EventBus.emit(EVENTS.REQUIRE_LOGIN);
    const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
    err.status = 401;
    err.requires_relogin = true;
    throw err;
  }

  const text = await r.text();
  let d;
  try {
    d = text ? JSON.parse(text) : {};
  } catch (err) {
    console.error(`Gagal parse JSON dari ${url}:`, err);
    if (!r.ok) {
      if (r.status === 502 || r.status === 504) {
        if (isMutation) {
          console.warn(`[Transport Resolver] 502/504 Bad Gateway. Queueing ${method} ${url}`);
          return await returnQueued(MutationEngine.enqueue({
            method,
            url,
            payload: body,
            headers: opts.headers,
            priority: MUTATION_PRIORITY.NORMAL
          }));
        }
        throw new Error(
          'Koneksi ke server terputus. Pastikan backend (API) sedang berjalan.',
          { cause: err }
        );
      }
      // If it's HTML, don't show the raw HTML in the toast
      if (text && text.includes('<html')) {
        throw new Error(
          `HTTP ${r.status}: Terjadi kesalahan pada server (HTML Response)`,
          { cause: err }
        );
      }
      throw new Error(`HTTP ${r.status}: ${text || 'Gagal memuat data'}`, { cause: err });
    }
    if (isMutation) _telemetry('OK', { method, endpoint: url, status: r.status });
    return text;
  }

  if (!r.ok) {
    if ((r.status === 502 || r.status === 504) && isMutation) {
      console.warn(`[Transport Resolver] 502/504 Bad Gateway (parsed). Queueing ${method} ${url}`);
      return await returnQueued(MutationEngine.enqueue({
        method,
        url,
        payload: body,
        headers: opts.headers,
        priority: MUTATION_PRIORITY.NORMAL
      }));
    }

    let fallback = 'Terjadi kesalahan sistem (Error tidak diketahui)';
    if (r.status === 502 || r.status === 504) fallback = 'Koneksi ke server backend gagal. Pastikan backend berjalan.';
    else if (r.status === 404) fallback = 'Endpoint API tidak ditemukan (404)';
    else if (r.status === 500) fallback = 'Internal Server Error (500)';
    else if (r.status === 409) fallback = 'Konflik versi data. Seseorang mungkin telah mengubah data ini.';
    
    let errorMsg;
    if (Array.isArray(d?.detail)) {
      errorMsg = d.detail.map((x) => x.msg || JSON.stringify(x)).join(', ');
    } else if (typeof d?.detail === 'object' && d?.detail !== null) {
      errorMsg = d.detail.detail || JSON.stringify(d.detail);
    } else if (typeof d?.detail === 'string') {
      errorMsg = d.detail;
    } else {
      errorMsg = text ? text : fallback;
    }
    const err = new Error(errorMsg);
    err.status = r.status; // attach machine-readable status without altering message text
    if (typeof d?.detail === 'object' && d?.detail !== null && !Array.isArray(d.detail)) {
      if (d.detail.remaining_attempts !== undefined) err.remaining_attempts = d.detail.remaining_attempts;
      if (d.detail.retry_after_seconds !== undefined) err.retry_after_seconds = d.detail.retry_after_seconds;
      if (d.detail.locked_until !== undefined) err.locked_until = d.detail.locked_until;
    }
    throw err;
  }

  if (isMutation) _telemetry('OK', { method, endpoint: url, status: r.status });
  return d;
}

// Wrapper telemetry: SATU choke point untuk semua jalur error _apiCallInner
// (network, parse, HTTP). Antrean offline tidak pernah throw → tidak ter-log.
async function apiCall(method, path, body = null) {
  const url = path.startsWith('/inv/') ? path : BASE + path;
  try {
    return await _apiCallInner(method, path, body);
  } catch (err) {
    _telemetry('ERR', {
      method,
      endpoint: url,
      status: err?.status ?? null, // dead regex replaced by the attached property
      msg: err?.message || 'unknown error',
    });
    throw err;
  }
}

export const GET = (path) => apiCall('GET', path);
export const POST = (path, body) => apiCall('POST', path, body);
export const PUT = (path, body) => apiCall('PUT', path, body);
export const PATCH = (path, body) => apiCall('PATCH', path, body);
export const DEL = (path) => apiCall('DELETE', path);

function _extractDownloadFilename(headers, defaultFilename) {
  let filename = defaultFilename;
  const cd = headers?.get?.('content-disposition');
  if (cd && cd.includes('filename=')) {
    const parts = cd.split('filename=');
    if (parts.length > 1) {
      filename = parts[1].split(';')[0].replace(/"/g, '').trim() || defaultFilename;
    }
  }
  return filename;
}

async function _assertBlobResponseOk(r, fallbackMsg = 'Gagal mengunduh file') {
  if (r.ok) return;
  const text = await r.text().catch(() => '');
  let d = {};
  try {
    d = text ? JSON.parse(text) : {};
  } catch {
    d = {};
  }
  const msg = d.detail;
  const errorMsg = Array.isArray(msg)
    ? msg.map((x) => x.msg || JSON.stringify(x)).join(', ')
    : (typeof msg === 'string'
      ? msg
      : (d.detail !== undefined
        ? JSON.stringify(msg)
        : (text && !text.includes('<html') ? text : '')));
  const err = new Error(errorMsg || `${fallbackMsg} (HTTP ${r.status})`);
  err.status = r.status;
  throw err;
}

export function saveBlobDownload(blob, filename = 'dokumen.pdf') {
  const blobUrl = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = blobUrl;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(blobUrl);
}

async function saveDownloadResponse(r, defaultFilename) {
  await _assertBlobResponseOk(r, 'Gagal mengunduh file');
  const blob = await r.blob();
  const filename = _extractDownloadFilename(r.headers, defaultFilename);
  saveBlobDownload(blob, filename);
}

export async function fetchPdfBlob(path, defaultFilename = 'dokumen.pdf', isRetry = false) {
  const url = path.startsWith('/inv/') ? path : BASE + path;
  const opts = { credentials: 'include', headers: {} };
  const token = localStorage.getItem('gl_token');
  if (token) opts.headers['Authorization'] = 'Bearer ' + token;
  const deviceId = localStorage.getItem('coffeeco_device_id');
  if (deviceId) opts.headers['X-Device-Id'] = deviceId;

  let r;
  try {
    r = await fetch(url, opts);
  } catch (err) {
    throw new Error(
      'Koneksi ke server terputus (Network Error). Pastikan backend aktif.',
      { cause: err }
    );
  }

  if (r.status === 401 && shouldHandleOperational401(url)) {
    if (!isRetry) {
      try {
        await _performSilentRefresh();
        return await fetchPdfBlob(path, defaultFilename, true);
      } catch {
        EventBus.emit(EVENTS.REQUIRE_LOGIN);
        const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
        err.status = 401;
        err.requires_relogin = true;
        throw err;
      }
    }
    EventBus.emit(EVENTS.REQUIRE_LOGIN);
    const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
    err.status = 401;
    err.requires_relogin = true;
    throw err;
  }

  await _assertBlobResponseOk(r, 'Gagal memuat pratinjau PDF');
  const blob = await r.blob();
  if (!blob || blob.size === 0) {
    throw new Error('Server mengembalikan berkas PDF kosong.');
  }
  return {
    blob,
    filename: _extractDownloadFilename(r.headers, defaultFilename),
    contentType: r.headers.get('content-type') || blob.type || 'application/pdf',
  };
}

export async function downloadFile(path, defaultFilename = 'download.xlsx', isRetry = false) {
  const url = path.startsWith('/inv/') ? path : BASE + path;
  const opts = { credentials: 'include', headers: {} };
  const token = localStorage.getItem('gl_token');
  if (token) opts.headers['Authorization'] = 'Bearer ' + token;
  const r = await fetch(url, opts);

  if (r.status === 401 && shouldHandleOperational401(url)) {
    if (!isRetry) {
      try {
        await _performSilentRefresh();
        return await downloadFile(path, defaultFilename, true);
      } catch {
        EventBus.emit(EVENTS.REQUIRE_LOGIN);
        const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
        err.status = 401;
        err.requires_relogin = true;
        throw err;
      }
    }
    EventBus.emit(EVENTS.REQUIRE_LOGIN);
    const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
    err.status = 401;
    err.requires_relogin = true;
    throw err;
  }

  return saveDownloadResponse(r, defaultFilename);
}

export async function postDownloadFile(path, defaultFilename, headers = {}, isRetry = false) {
  const url = path.startsWith('/inv/') ? path : BASE + path;
  const reqHeaders = { ...headers };
  const token = localStorage.getItem('gl_token');
  if (token && !reqHeaders['Authorization']) {
    reqHeaders['Authorization'] = 'Bearer ' + token;
  }
  const r = await fetch(url, {
    method: 'POST',
    headers: reqHeaders,
    credentials: 'include',
  });

  if (r.status === 401 && shouldHandleOperational401(url)) {
    if (!isRetry) {
      try {
        await _performSilentRefresh();
        return await postDownloadFile(path, defaultFilename, headers, true);
      } catch {
        EventBus.emit(EVENTS.REQUIRE_LOGIN);
        const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
        err.status = 401;
        err.requires_relogin = true;
        throw err;
      }
    }
    EventBus.emit(EVENTS.REQUIRE_LOGIN);
    const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
    err.status = 401;
    err.requires_relogin = true;
    throw err;
  }

  return saveDownloadResponse(r, defaultFilename);
}

export async function uploadFile(path, file, fileFieldName = 'file', isRetry = false) {
  const fd = new FormData();
  fd.append(fileFieldName, file);
  
  const headers = {};
  try {
    headers['Idempotency-Key'] = crypto.randomUUID();
  } catch {
    headers['Idempotency-Key'] = Date.now().toString(36) + Math.random().toString(36).substr(2);
  }
  const token = localStorage.getItem('gl_token');
  if (token) headers['Authorization'] = 'Bearer ' + token;

  const url = path.startsWith('/inv/') ? path : BASE + path;
  const r = await fetch(url, {
    method: 'POST',
    body: fd,
    headers,
    credentials: 'include',
  });
  
  if (r.status === 401 && shouldHandleOperational401(url)) {
    if (!isRetry) {
      try {
        await _performSilentRefresh();
        return await uploadFile(path, file, fileFieldName, true);
      } catch {
        EventBus.emit(EVENTS.REQUIRE_LOGIN);
        const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
        err.status = 401;
        err.requires_relogin = true;
        throw err;
      }
    }
    EventBus.emit(EVENTS.REQUIRE_LOGIN);
    const err = new Error('Sesi login berakhir. Silakan masuk kembali.');
    err.status = 401;
    err.requires_relogin = true;
    throw err;
  }

  const d = await r.json().catch(() => ({}));
  if (!r.ok) {
    const msg = d.detail;
    const errorMsg = Array.isArray(msg)
      ? msg.map((x) => x.msg || JSON.stringify(x)).join(', ')
      : (typeof msg === 'string' ? msg : JSON.stringify(msg ?? d));
    const err = new Error(errorMsg || 'Upload gagal');
    err.status = r.status;
    throw err;
  }
  return d;
}
