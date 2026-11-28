// [FULL FROZEN FILE]
import { GET, POST, PATCH, DEL, downloadFile, postDownloadFile } from './client';
import { TX } from './enums';

// DTO Mapper: Mengikat field raw JSON ke kontrak Frontend yang stabil
const mapPurchaseInvoice = (raw) => ({
  ...raw,
  sisa_hutang: raw.sisa_hutang ?? 0, // KONTRAK PAKSA
  status: raw.status || TX.OUTSTANDING // KONTRAK PAKSA
});

// ── Purchase Invoices (AP) ─────────────────────────────────────────
export const getPurchaseInvoices  = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/purchase/invoices${q ? '?' + q : ''}`).then(res => {
    if (Array.isArray(res)) return res.map(mapPurchaseInvoice);
    if (res && res.data) return { ...res, data: res.data.map(mapPurchaseInvoice) };
    return res;
  });
};
export const getPurchaseInvoice   = (kode)  => GET(`/purchase/invoices/${kode}`).then(res => res ? mapPurchaseInvoice(res.data || res) : res);
export const createPurchaseInvoice = (body) => POST('/purchase/invoices', body);
export const createInstantCashPurchase = (body) => POST('/purchase/instant-cash', body);
export const updatePurchaseInvoiceNotaFisik = (kode, body) =>
  PATCH(`/purchase/invoices/${encodeURIComponent(kode)}/nota-fisik`, body).then(res => res ? mapPurchaseInvoice(res.data || res) : res);
export const voidPurchaseInvoice  = (kode)  => DEL(`/purchase/invoices/${kode}`);
export const previewPurchaseInvoiceVoucher = (kode) => downloadFile(
  `/purchase/invoices/${encodeURIComponent(kode)}/ap-voucher-preview?output_format=PDF`,
  `${kode}-preview.pdf`,
);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printPurchaseInvoiceVoucher = (kode) => postDownloadFile(
  `/purchase/invoices/${encodeURIComponent(kode)}/ap-voucher-print?output_format=PDF`,
  `${kode}.pdf`,
);
export const getPurchaseSlipKlipData = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/purchase/reports/slip-klip/data?${q}`);
};
export const printPurchaseSlipKlip = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return postDownloadFile(`/purchase/reports/slip-klip/print?output_format=PDF&${q}`, 'slip-klip-rekap.pdf');
};
export const getPurchaseRegister = (params) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/purchase/reports/invoice-register?${q}`);
};
export const downloadPurchaseRegisterPdf = (params) => {
  const q = new URLSearchParams(params).toString();
  return downloadFile(`/purchase/reports/invoice-register/pdf?${q}`, 'register-faktur-pembelian.pdf');
};
export const downloadPurchaseRegisterExcel = (params) => {
  const q = new URLSearchParams(params).toString();
  return downloadFile(`/purchase/reports/invoice-register/excel?${q}`, 'register-faktur-pembelian.xlsx');
};

// ── Purchase Payments ──────────────────────────────────────────────
export const getPurchasePayments  = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/purchase/payments-out${q ? '?' + q : ''}`);
};
export const createPurchasePayment = (body) => POST('/purchase/payments-out', body);
export const voidPurchasePayment   = (kode) => DEL(`/purchase/payments-out/${kode}`);
export const previewPurchasePaymentDisbursement = (kode) => downloadFile(
  `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-preview?output_format=PDF`,
  `${kode}-preview.pdf`,
);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printPurchasePaymentDisbursement = (kode) => postDownloadFile(
  `/purchase/payments-out/${encodeURIComponent(kode)}/disbursement-print?output_format=PDF`,
  `${kode}.pdf`,
);
export const getVendorDpBalance = (vendorKode) => {
  const q = new URLSearchParams({ vendor_kode: vendorKode }).toString();
  return GET(`/purchase/vendor-dp-balance?${q}`);
};

// ── Purchase Summary KPI ───────────────────────────────────────────
export const getPurchaseSummary   = () => GET('/purchase/summary');

// DTO Mapper: Mengikat field raw JSON ke kontrak Frontend yang stabil
const mapSalesInvoice = (raw) => ({
  ...raw,
  sisa_piutang: raw.sisa_piutang ?? 0, // KONTRAK PAKSA
  status: raw.status || TX.OUTSTANDING // KONTRAK PAKSA
});

// ── Sales Invoices (AR) ───────────────────────────────────────────
export const getSalesInvoices     = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/sales/invoices${q ? '?' + q : ''}`).then(res => {
    if (Array.isArray(res)) return res.map(mapSalesInvoice);
    if (res && res.data) return { ...res, data: res.data.map(mapSalesInvoice) };
    return res;
  });
};
export const getSalesInvoice      = (kode)  => GET(`/sales/invoices/${kode}`).then(res => res ? mapSalesInvoice(res.data || res) : res);
export const createSalesInvoice   = (body)  => POST('/sales/invoices', body);
export const voidSalesInvoice = (kode, reason = '') => {
  const q = typeof reason === 'string' && reason.trim()
    ? `?reason=${encodeURIComponent(reason.trim())}`
    : '';
  return DEL(`/sales/invoices/${encodeURIComponent(kode)}${q}`);
};
export const previewSalesInvoice = (kode) => downloadFile(
  `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-preview?output_format=PDF`,
  `${kode}-preview.pdf`,
);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printSalesInvoice = (kode) => postDownloadFile(
  `/sales/invoices/${encodeURIComponent(kode)}/commercial-invoice-print?output_format=PDF`,
  `${kode}.pdf`,
);
export const downloadSalesRegisterPdf = (params) => {
  const q = new URLSearchParams(params).toString();
  return downloadFile(`/sales/reports/invoice-register/pdf?${q}`, 'register-faktur-penjualan.pdf');
};
export const getSalesSummary      = ()      => GET('/sales/summary');

// ── Sales Payments ─────────────────────────────────────────────────
export const getSalesPayments     = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/sales/payments-in${q ? '?' + q : ''}`);
};
export const createSalesPayment   = (body)  => POST('/sales/payments-in', body);
export const voidSalesPayment = (kode, reason = '') => {
  const q = typeof reason === 'string' && reason.trim()
    ? `?reason=${encodeURIComponent(reason.trim())}`
    : '';
  return DEL(`/sales/payments-in/${encodeURIComponent(kode)}${q}`);
};
export const previewSalesReceipt = (kode) => downloadFile(
  `/sales/payments-in/${encodeURIComponent(kode)}/receipt-preview?output_format=PDF`,
  `${kode}-preview.pdf`,
);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printSalesReceipt = (kode) => postDownloadFile(
  `/sales/payments-in/${encodeURIComponent(kode)}/receipt-print?output_format=PDF`,
  `${kode}.pdf`,
);


let taxRatesCache = null;
export const getTaxRates = async () => {
  if (!taxRatesCache) {
    taxRatesCache = GET('/tax/rates').catch(e => { taxRatesCache = null; throw e; });
  }
  return taxRatesCache;
};
