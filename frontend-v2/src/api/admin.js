import { GET, POST, PUT, DEL, downloadFile, uploadFile } from './client';

export const adminApi = {
  // COA Export/Import
  exportCoa: () => downloadFile('/admin/export-coa', 'export_coa.xlsx'),
  exportCoaBackup: () => downloadFile('/admin/export-coa-backup', 'export_coa_backup.xlsx'),
  templateCoa: () => downloadFile('/admin/template-coa', 'template_coa.xlsx'),
  importCoa: (file) => uploadFile('/admin/import-coa', file),
  
  // Saldo Awal Export/Import
  templateSaldoAwal: () => downloadFile('/admin/template-saldo-awal', 'template_saldo_awal.xlsx'),
  importSaldoAwal: (file) => uploadFile('/admin/import-saldo-awal', file),

  // COA Format Configuration
  getCoaFormat: () => GET('/coa/format'),
  lockCoaFormat: (payload) => POST('/coa/format', payload),

  // Users Management
  listUsers: () => GET('/admin/users'),
  getWorkersLookup: () => GET('/admin/workers-lookup'),
  createUser: (payload) => POST('/admin/users', payload),
  updateUser: (id, payload) => PUT(`/admin/users/${id}`, payload),
  resetUserPassword: (id, payload) => POST(`/admin/users/${id}/reset-password`, payload),

  // Templates Management
  listTemplates: () => GET('/admin/templates'),
  createTemplate: (payload) => POST('/admin/templates', payload),
  updateTemplateMatrix: (name, payload) => PUT(`/admin/templates/${encodeURIComponent(name)}/matrix`, payload),
  renameTemplate: (name, payload) => PUT(`/admin/templates/${encodeURIComponent(name)}/rename`, payload),
  deleteTemplate: (name) => DEL(`/admin/templates/${encodeURIComponent(name)}`),
};
