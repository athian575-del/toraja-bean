// frontend-v2/src/api/direct_sales.js
// Penjualan Kas Langsung / Retail POS API Client
// Backend: routes/direct_sales_api.py
import { GET, POST } from './client';

export const listDirectSales = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/sales/direct-cash${q ? '?' + q : ''}`);
};

export const getDirectSaleDetail = (kode) =>
  GET(`/sales/direct-cash/${encodeURIComponent(kode)}`);

export const createDirectSale = (body, idempotencyKey = null) => {
  const headers = idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : {};
  return POST('/sales/direct-cash', body, { headers });
};

export const voidDirectSale = (kode, reason = '') => {
  const q = reason ? `?reason=${encodeURIComponent(reason)}` : '';
  return POST(`/sales/direct-cash/${encodeURIComponent(kode)}/void${q}`);
};
