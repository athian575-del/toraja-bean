import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';
import { TX } from './enums';

const mapPurchaseOrder = (raw) => ({
  ...raw,
  status: raw.status || TX.DRAFT
});

export const getPurchaseOrders = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/purchase/orders${q ? '?' + q : ''}`).then(res => {
    if (Array.isArray(res)) return res.map(mapPurchaseOrder);
    if (res && res.data) return { ...res, data: res.data.map(mapPurchaseOrder) };
    return res;
  });
};

export const getPurchaseOrder = (kode) => GET(`/purchase/orders/${encodeURIComponent(kode)}`).then(res => res ? mapPurchaseOrder(res.data || res) : res);
export const createPurchaseOrder = (body) => POST('/purchase/orders', body);
export const updatePurchaseOrder = (kode, body) => PUT(`/purchase/orders/${encodeURIComponent(kode)}`, body);
export const deletePurchaseOrder = (kode) => DEL(`/purchase/orders/${encodeURIComponent(kode)}`);
export const postPurchaseOrder = (kode) => POST(`/purchase/orders/${encodeURIComponent(kode)}/post`);
export const voidPurchaseOrder = (kode) => POST(`/purchase/orders/${encodeURIComponent(kode)}/void`);

export const previewPurchaseOrderVoucher = (kode) => downloadFile(
  `/purchase/orders/${encodeURIComponent(kode)}/po-preview`,
  `${kode}-preview.pdf`
);

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printPurchaseOrderVoucher = (kode) => postDownloadFile(
  `/purchase/orders/${encodeURIComponent(kode)}/po-print`,
  `${kode}.pdf`
);

export const getRabRealizationReport = (projectKode) => GET(`/purchase/reports/rab-realization?project_kode=${encodeURIComponent(projectKode)}`);

