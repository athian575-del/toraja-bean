import { GET, POST, DEL, downloadFile, postDownloadFile } from './client';


// ── Daftar transaksi bank yang belum terekonsiliasi
// params: { account_id?, limit? }
export const getUnreconciledLines = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/bank-lines/unreconciled${q ? '?' + q : ''}`);
};

// ── Kandidat jurnal untuk satu bank line
// params: { tolerance_days? } (default 5)
export const getMatchCandidates = (bank_line_kode, params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/bank-lines/${bank_line_kode}/candidates${q ? '?' + q : ''}`);
};

// ── Saran auto-match (READ-ONLY). TIDAK menulis apapun ke database.
// Mengembalikan daftar saran per baris bank yang bisa dikonfirmasi user satu per satu.
// params: { account_id, periode, tolerance_days? }
export const suggestAutoMatches = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/bank-lines/auto-suggest${q ? '?' + q : ''}`);
};

// ── Eksekusi manual match (dipicu oleh user — bukan otomatis)
// body: { bank_line_kode, journal_kode, journal_line_id }
export const executeMatch = (body) => POST('/bank-lines/match', body);

export const getReconciliationSnapshot = ({ account_id, periode }) => {
  const q = new URLSearchParams({ account_id, periode }).toString();
  return GET(`/bank/reconciliations?${q}`);
};

export const getReconciliationReport = ({ account_id, periode }) => {
  const q = new URLSearchParams({ account_id, periode }).toString();
  return GET(`/bank/reconciliations/report?${q}`);
};

export const finalizeReconciliation = (body) => POST('/bank/reconciliations/finalize', body);

export const previewReconciliationStatement = (kode) => downloadFile(
  `/bank/reconciliations/${encodeURIComponent(kode)}/statement-preview?output_format=PDF`,
  `${kode}-preview.pdf`,
);

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printReconciliationStatement = (kode) => postDownloadFile(
  `/bank/reconciliations/${encodeURIComponent(kode)}/statement-print?output_format=PDF`,
  `${kode}.pdf`,
);

// ── Daftar mutasi yang sudah dicocokkan (POSTED) tapi periode belum difinalisasi
// params: { account_id, periode, limit? }
export const getMatchedLines = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/bank-lines/matched${q ? '?' + q : ''}`);
};

// ── Batalkan match (kembalikan POSTED → STAGING)
// Hanya diizinkan sebelum periode difinalisasi
export const unmatchBankLine = (bank_line_kode) =>
  DEL(`/bank-lines/${encodeURIComponent(bank_line_kode)}/match`);

// ── Buat jurnal penyesuaian langsung (In-Line Quick Adjustment)
// body: { contra_coa_kode, keterangan?, cost_center? }
export const executeQuickAdjustment = (bank_line_kode, body) =>
  POST(`/bank-lines/${encodeURIComponent(bank_line_kode)}/quick-adjust`, body);

// ── Eksekusi batch match (Setujui semua saran yang valid sekaligus)
// body: { matches: [{ bank_line_kode, journal_kode, journal_line_id }, ...] }
export const executeBatchMatch = (matches) =>
  POST('/bank-lines/batch-match', { matches });



