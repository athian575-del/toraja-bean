import { GET, PUT, POST, DEL } from './client';

export const getSettings = () => GET('/settings');
export const getAppStatus = () => GET('/auth/app-status'); // boot pre-login, boolean only
export const updateSettings = (body) => PUT('/settings', body);
export const getVersion = () => GET('/version');
export const getPaymentMethods = () => GET('/settings/payment-methods');

// Numbering Rules API
export const getNumberingRules = () => GET('/numbering-rules');
export const updateNumberingRule = (entity, body) => PUT(`/numbering-rules/${entity}`, body);
export const bulkResetNumberingRules = (entities) => POST('/numbering-rules/bulk-reset', { entities });

// Module Registry API
export const getModuleRegistry = () => GET('/module-registry');
export const updateModuleRegistry = (module_key, is_active) => PUT(`/module-registry/${module_key}`, { is_active });

// Branches API
export async function getBranches() {
  return GET('/branches');
}

export async function createBranch(payload) {
  return POST('/branches', payload);
}

export async function updateBranch(id, payload) {
  return PUT(`/branches/${id}`, payload);
}

export async function toggleBranchStatus(id) {
  return DEL(`/branches/${id}`);
}

export async function setupNode(payload) {
  return POST('/setup-node', payload);
}

// Database Config API
export const getDbConfig = () => GET('/settings/db-config');
export const updateDbConfig = (db_folder, db_name) => POST('/settings/db-config', { db_folder, db_name });
export const getDbInfo = () => GET('/settings/db-info');

// Company Logo API (1 Titik Tunggal)
export async function uploadCompanyLogo(file) {
  const formData = new FormData();
  formData.append('file', file);
  const token = localStorage.getItem('gl_token');
  const deviceId = localStorage.getItem('coffeeco_device_id');
  const headers = {};
  if (token) headers['Authorization'] = 'Bearer ' + token;
  if (deviceId) headers['X-Device-Id'] = deviceId;

  const res = await fetch('/api/settings/upload-logo', {
    method: 'POST',
    body: formData,
    headers: headers
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Gagal mengupload logo');
  }
  return res.json();
}

export async function deleteCompanyLogo() {
  return DEL('/settings/delete-logo');
}

