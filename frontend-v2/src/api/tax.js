// import { GET, POST, PUT, DEL } from './client';
import { GET, POST } from './client'; // PUT, DEL diarsipkan (unused)

export const getTaxRates = () => GET('/tax/rates');
export const getTaxJenis = () => GET('/tax/jenis');
export const getTaxPtkpList = () => GET('/tax-base/ptkp');

export const getSettlementPreview = (periode) => GET(`/tax/settlements/preview?periode=${periode}`);
export const getSettlements = (periode) => GET(periode ? `/tax/settlements?periode=${periode}` : '/tax/settlements');
export const getSettlementDetail = (kode) => GET(`/tax/settlements/${kode}`);
export const createSettlement = (data) => POST('/tax/settlements', data);
export const postSettlementPayment = (kode, data) => POST(`/tax/settlements/${kode}/post`, data);
export const voidSettlement = (kode, reason) => POST(`/tax/settlements/${kode}/void`, { reason });

export const getCommercialSettlementPreview = (periode, category) =>
  GET(`/tax/commercial-settlements/preview?periode=${encodeURIComponent(periode)}&category=${encodeURIComponent(category)}`);
export const getCommercialSettlements = (periode, category) => {
  const qs = new URLSearchParams();
  if (periode) qs.append('periode', periode);
  if (category) qs.append('category', category);
  const s = qs.toString();
  return GET(s ? `/tax/commercial-settlements?${s}` : '/tax/commercial-settlements');
};
export const getCommercialSettlementDetail = (kode) =>
  GET(`/tax/commercial-settlements/${encodeURIComponent(kode)}`);
export const createCommercialSettlement = (data) =>
  POST('/tax/commercial-settlements', data);
export const postCommercialSettlementPayment = (kode, data) =>
  POST(`/tax/commercial-settlements/${encodeURIComponent(kode)}/post`, data);
export const voidCommercialSettlement = (kode, reason) =>
  POST(`/tax/commercial-settlements/${encodeURIComponent(kode)}/void`, { reason });
