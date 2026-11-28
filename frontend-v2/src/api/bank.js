import { GET, POST, PUT, DEL, uploadFile, downloadFile } from './client';

export const getBankAccounts       = (includeInactive = false) => GET(`/bank/accounts${includeInactive ? '?include_inactive=true' : ''}`);
export const createBankAccount     = (data)      => POST('/bank/accounts', data);
export const updateBankAccount     = (kode, data)=> PUT(`/bank/accounts/${kode}`, data);
export const deleteBankAccount     = (kode)      => DEL(`/bank/accounts/${kode}`);
export const reactivateBankAccount = (kode)      => PUT(`/bank/accounts/${kode}/reactivate`, {});

export const getBankImportLogs     = (accountId) => GET(accountId ? `/bank/import-logs?account_id=${accountId}` : '/bank/import-logs');
export const importBankCsv         = (kode, file) => uploadFile(`/bank/import-csv/${kode}`, file);

export const getBankStatements = (filters = {}) => {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== '' && v != null) params.append(k, v);
  });
  const qs = params.toString();
  return GET(`/bank/statements${qs ? '?' + qs : ''}`);
};

export const updateStatement = (id, data) => PUT(`/bank/statements/${id}`, data);
export const splitStatement  = (id, data) => POST(`/bank/statements/${id}/split`, data);

/**
 * Export Data Penuh — download CSV dari backend.
 * Semua kolom teknis, semua status, tanpa limit.
 * Tujuan: transfer data / migrasi.
 */
export const printBankStatementReport = (params) => downloadFile(`/reports/pdf/bank-statement?` + new URLSearchParams(params), 'laporan-mutasi-bank.pdf');
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-16, LANGKAH 31 / BUG M-2: Auth Bearer Download]
export const exportStatementsFull = (filters = {}) => {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== '' && v != null) params.append(k, v);
  });
  const qs = params.toString();
  return downloadFile(`/bank/statements/export-full${qs ? '?' + qs : ''}`, 'bank_statements_full.csv');
};
