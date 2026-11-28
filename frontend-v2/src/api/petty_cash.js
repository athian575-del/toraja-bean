import { GET, POST, PUT, DEL } from './client';
import { downloadFile, postDownloadFile } from './client';

// ── Daftar transaksi kas kecil (GET /api/petty-cash)
export const getPettyCash = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/petty-cash${q ? '?' + q : ''}`);
};

export const getPettyCashSummary = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/petty-cash/summary${q ? '?' + q : ''}`);
};

export const getEntityLedger = (target_type, target_id, params = {}) => {
  const q = new URLSearchParams({ target_type, target_id, ...params }).toString();
  return GET(`/petty-cash/entity-ledger?${q}`);
};

export const exportEntityLedger = (target_type, target_id, filters = {}) => {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== '' && v != null) params.append(k, v);
  });
  const qs = params.toString();
  return downloadFile(`/petty-cash/ledger/${target_type}/${target_id}/export${qs ? '?' + qs : ''}`, `Buku_Kas_${target_id}.csv`);
};

// ── Catat pengeluaran kas kecil
// body: { tanggal, nominal, keterangan, cost_center?, coa_kode? }
// nominal dalam Rupiah — backend konversi ke sen
export const createPettyCash = (body) => POST('/petty-cash', body);
export const updatePettyCash = (index_id, body) => PUT(`/petty-cash/${index_id}`, body);
export const disbursePettyCash = (index_id, body) => POST(`/petty-cash/${index_id}/disburse`, body);

export const previewPettyCashFundingVoucher = (index_id) =>
  downloadFile(
    `/petty-cash/${encodeURIComponent(index_id)}/funding-voucher-preview?output_format=PDF`,
    `${index_id}-PREVIEW.pdf`,
  );

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printPettyCashFundingVoucher = (index_id) =>
  postDownloadFile(
    `/petty-cash/${encodeURIComponent(index_id)}/funding-voucher-print?output_format=PDF`,
    `${index_id}.pdf`,
  );

export const settlePettyCash = (body) => POST('/petty-cash/pertanggungjawaban', body);

export const previewPettyCashExpenseSlip = (index_id) =>
  downloadFile(
    `/petty-cash/${encodeURIComponent(index_id)}/expense-slip-preview?output_format=PDF`,
    `${index_id}-PREVIEW.pdf`,
  );

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printPettyCashExpenseSlip = (index_id) =>
  postDownloadFile(
    `/petty-cash/${encodeURIComponent(index_id)}/expense-slip-print?output_format=PDF`,
    `${index_id}.pdf`,
  );


// ── Konversi sisa kas kecil menjadi kasbon
export const konversiKasbon = (index_id) => POST(`/petty-cash/${index_id}/konversi-kasbon`, {});

// ── Kembalikan sisa kas kecil fisik
export const refundGlobal = (body) => POST('/petty-cash/refund-global', body);

// ── Void kas kecil
export const voidPettyCash = (index_id) => DEL(`/petty-cash/${index_id}`);

// ── Laporan kas kecil
export const getPettyCashReport = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/petty-cash/reports${q ? '?' + q : ''}`);
};

// ── Operational Items ([ops]) & Settlement Drafts
export const getPettyCashOpsItems = () => GET('/petty-cash/ops-items');
export const getSettlementDrafts = () => GET('/petty-cash/settlement-drafts');
export const deleteSettlementDraft = (index_id) => DEL(`/petty-cash/settlement-drafts/${encodeURIComponent(index_id)}`);




