import { GET, POST, PUT, DEL } from './client';

// ── Vendor ─────────────────────────────────────────────────────────
let vendorsCache = null;
export const getVendors = async (params = {}) => {
  const q = new URLSearchParams(params).toString();
  if (q) return GET(`/vendors?${q}`); // bypass cache if searching
  
  if (!vendorsCache) {
    vendorsCache = GET('/vendors').catch(e => { vendorsCache = null; throw e; });
  }
  return vendorsCache;
};
export const createVendor    = (body)        => { vendorsCache = null; return POST('/vendors', body); };
export const updateVendor    = (kode, body)  => { vendorsCache = null; return PUT(`/vendors/${kode}`, body); };
export const deleteVendor    = (kode)        => { vendorsCache = null; return DEL(`/vendors/${kode}`); };

// ── Customer ───────────────────────────────────────────────────────
let customersCache = null;
export const getCustomers = async (params = {}) => {
  const q = new URLSearchParams(params).toString();
  if (q) return GET(`/customers?${q}`);
  
  if (!customersCache) {
    customersCache = GET('/customers').catch(e => { customersCache = null; throw e; });
  }
  return customersCache;
};
export const createCustomer  = (body)        => { customersCache = null; return POST('/customers', body); };
export const updateCustomer  = (kode, body)  => { customersCache = null; return PUT(`/customers/${kode}`, body); };
export const deleteCustomer  = (kode)        => { customersCache = null; return DEL(`/customers/${kode}`); };

// ── Payment Terms ──────────────────────────────────────────────────
export const getPaymentTerms = ()            => GET('/payment-terms');
export const createPaymentTerm = (body)       => POST('/payment-terms', body);

