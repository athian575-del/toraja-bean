import { GET, POST, PUT, DEL } from './client';

// Simple in-memory promise cache to prevent N+1 concurrent fetches
let coaCache = {};

export const clearCoaCache = () => {
  coaCache = {};
};

export const getCoaList = (params = {}) => {
  const qs = new URLSearchParams(params).toString();
  const key = qs || 'default';
  
  if (coaCache[key]) {
    return coaCache[key];
  }
  
  const promise = GET('/coa' + (qs ? '?' + qs : '')).catch(err => {
    delete coaCache[key]; // Hapus cache jika gagal agar bisa dicoba lagi
    throw err;
  });
  
  coaCache[key] = promise;
  return promise;
};

export const getCoaCategories = ()            => GET('/coa-categories');
export const getCoaFormat     = ()            => GET('/coa/format');
export const getCoaInfo       = (kode)        => GET(`/coa/${kode}/info`);
export const getCoaPrecheck   = (kode)        => GET(`/coa/${kode}/precheck`);

export const createCoa = async (data) => {
  const res = await POST('/coa', data);
  clearCoaCache();
  return res;
};

export const updateCoa = async (kode, data) => {
  const res = await PUT(`/coa/${kode}`, data);
  clearCoaCache();
  return res;
};

export const deleteCoa = async (kode) => {
  const res = await DEL(`/coa/${kode}`);
  clearCoaCache();
  return res;
};

export const hardDeleteCoa = async (kode) => {
  const res = await DEL(`/coa/${kode}/permanent`);
  clearCoaCache();
  return res;
};

export const reactivateCoa = async (kode) => {
  const res = await PUT(`/coa/${kode}/reactivate`, {});
  clearCoaCache();
  return res;
};
