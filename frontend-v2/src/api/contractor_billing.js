// frontend-v2/src/api/contractor_billing.js
// Modul Kwitansi & Termin Kontraktor Profesional
import { GET, POST, PUT, DEL, downloadFile } from './client';

export const getProjectBillingContext = (projectKode, tanggal = null) => {
  const query = tanggal ? `?tanggal=${encodeURIComponent(tanggal)}` : '';
  return GET(`/sales/contractor-billings/project-context/${encodeURIComponent(projectKode)}${query}`);
};

export const createContractorBilling = (body) =>
  POST('/sales/contractor-billings', body);

export const updateContractorBilling = (kode, body) =>
  PUT(`/sales/contractor-billings/${encodeURIComponent(kode)}`, body);

export const postContractorBilling = (kode, body = {}) =>
  POST(`/sales/contractor-billings/${encodeURIComponent(kode)}/post`, body);

export const voidContractorBilling = (kode, body) =>
  POST(`/sales/contractor-billings/${encodeURIComponent(kode)}/void`, body);

export const deleteContractorBillingDraft = (kode) =>
  DEL(`/sales/contractor-billings/${encodeURIComponent(kode)}`);

export const listContractorBillings = (params = {}) => {
  const search = new URLSearchParams();
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') {
      search.append(k, String(v));
    }
  });
  const q = search.toString();
  return GET(`/sales/contractor-billings${q ? '?' + q : ''}`);
};

export const downloadReceiptPdf = (kode) =>
  downloadFile(`/sales/contractor-billings/${encodeURIComponent(kode)}/receipt-preview`, `kwitansi-${kode}.pdf`);

export const claimContractorRetention = (kode, body) =>
  POST(`/sales/contractor-billings/${encodeURIComponent(kode)}/retention-claim`, body);
