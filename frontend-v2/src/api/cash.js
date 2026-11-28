import { GET, POST, DEL, postDownloadFile } from './client';

// ── List transaksi KM atau KK
export const getCashTransactions = (modul, fromDate, toDate, limit = 50, offset = 0) => {
  let q = `/transactions?limit=${limit}&offset=${offset}`;
  if (modul && modul !== 'undefined') q += `&modul=${modul}`;
  if (fromDate) q += `&from_date=${fromDate}`;
  if (toDate)   q += `&to_date=${toDate}`;
  return GET(q);
};

// ── Detail satu transaksi
export const getCashTransaction = (id) => GET(`/transactions/${id}`);

// ── Precheck sebelum void
export const precheckCash = (id) => GET(`/transactions/${id}/precheck`);

// ── Void transaksi
export const voidCash = (id) => DEL(`/transactions/${id}`);

// ── Preview nomor dokumen berikutnya
export const getNextCashNumber = (modul, tanggal) => {
  let q = `/transactions/next-number?modul=${modul}`;
  if (tanggal) q += `&tanggal=${tanggal}`;
  return GET(q);
};

export const getSubledgerCoaRules = () => GET('/transactions/subledger-coa-rules');

// ── Buat transaksi baru (KM atau KK)
// body: { tanggal, no_dokumen, modul, keterangan, cost_center, lines[] }
// lines[]: { coa_kode, debit, kredit, keterangan }
// Nilai debit/kredit dikirim dalam Rupiah — backend konversi ke sen
export const createCashTransaction = (body) => POST('/transactions', body);

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printCashReceipt = (kode) =>
  postDownloadFile(
    `/transactions/${encodeURIComponent(kode)}/cash-receipt-print?output_format=PDF`,
    `${kode}.pdf`,
  );

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printCashDisbursement = (kode) =>
  postDownloadFile(
    `/transactions/${encodeURIComponent(kode)}/cash-disbursement-print?output_format=PDF`,
    `${kode}.pdf`,
  );
