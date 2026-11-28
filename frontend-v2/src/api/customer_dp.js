// frontend-v2/src/api/customer_dp.js
// WS-4 UI (2026-09-07): Uang Muka Pelanggan / Customer Down Payment.
// Backend: routes/customer_dp_api.py + routes/customer_dp_print_api.py
// Kontrak nominal: body Decimal rupiah (backend konversi ke sen).
import { GET, POST, DEL, downloadFile, postDownloadFile } from './client';

export const listDownPayments = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/sales/down-payments${q ? '?' + q : ''}`);
};

export const getDownPayment = (kode) => GET(`/sales/down-payments/${kode}`);

// body: { customer_kode, tanggal, payment_method_kode, bank_account_kode?,
//         nominal_total, dpp?, keterangan?, no_ref_eksternal? }
export const createDownPayment = (body) => POST('/sales/down-payments', body);

export const applyDownPayment = (kode, body) =>
  POST(`/sales/down-payments/${kode}/apply`, body); // body: { invoice_kode, nominal_alokasi, tanggal? }

export const voidDownPayment = (kode, reason = '') => {
  const q = typeof reason === 'string' && reason.trim()
    ? `?reason=${encodeURIComponent(reason.trim())}`
    : '';
  return DEL(`/sales/down-payments/${encodeURIComponent(kode)}${q}`);
};

export const postDownPayment = (kode, body = {}) =>
  POST(`/sales/down-payments/${encodeURIComponent(kode)}/post`, body);

// body: { action: 'REFUND'|'FORFEIT', keterangan?, bank_account_kode?, metode_pembayaran?, tanggal? }
export const resolveDownPayment = (kode, body) => POST(`/sales/down-payments/${kode}/resolve`, body);

export const previewDPReceipt = (kode) =>
  downloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-preview`, `kwitansi-${kode}.pdf`);

export const printDPReceipt = (kode) =>
  postDownloadFile(`/sales/down-payments/${encodeURIComponent(kode)}/receipt-print`, `kwitansi-${kode}.pdf`);
