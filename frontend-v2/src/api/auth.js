import { POST, GET } from './client';

export function getDeviceId() {
  let id = localStorage.getItem('coffeeco_device_id');
  if (!id) {
    try {
      id = crypto.randomUUID();
    } catch {
      id = Date.now().toString(36) + Math.random().toString(36).substring(2);
    }
    localStorage.setItem('coffeeco_device_id', id);
  }
  return id;
}

function persistSession(data) {
  if (!data?.token) return data;
  // Flag karantina dipasang di window agar client.js tahu kapan redirect 401
  // liar HARUS dicegah (sesi First-Run Wizard tidak boleh ter-reset) dan kapan
  // antrean mutasi offline tidak boleh menelan request wizard.
  window.__quarantineSession = !!data.is_quarantined;
  localStorage.setItem('gl_token', data.token);
  localStorage.setItem('gl_user', JSON.stringify({
    username: data.username,
    role: data.role,
    effective_permissions: data.effective_permissions ?? null,
    nama: data.nama,
    access_scope: data.access_scope,
    branch_id: data.branch_id,
    zona_waktu: data.zona_waktu || 'Asia/Jakarta',
    must_handover: !!data.must_handover,
    is_quarantined: !!data.is_quarantined
  }));
  return data;
}

export async function login(username, password) {
  getDeviceId();
  const data = await POST('/auth/login', { username, password });
  return persistSession(data);
}

// Langkah 1 First-Run Wizard: serah terima kredensial Superadmin.
export async function overrideAdmin(username, nama, password) {
  getDeviceId();
  const data = await POST('/auth/override-admin', { username, nama, password });
  return persistSession(data);
}

// Fase 4 (Go-Live): upgrade token karantina -> FULL_OPERATIONAL.
export async function refreshTokenSession() {
  getDeviceId();
  const data = await POST('/auth/refresh-token', {});
  return persistSession(data);
}

// Rolling Session (Phase 2): perpanjang TTL sesi aktif operasional.
export async function heartbeat() {
  getDeviceId();
  const data = await POST('/auth/heartbeat', {});
  return persistSession(data);
}

export async function bootstrapPassword(password) {
  return POST('/auth/bootstrap', { password });
}

export async function me() {
  return GET('/auth/me');
}

export async function changePassword(currentPassword, newPassword) {
  const data = await POST('/auth/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  });
  return persistSession(data);
}

export async function logout() {
  try {
    await POST('/auth/logout', {});
  } catch (err) {
    console.warn('Logout API call failed:', err);
  } finally {
    window.__quarantineSession = false;
    localStorage.removeItem('gl_token');
    localStorage.removeItem('gl_user');
  }
}
