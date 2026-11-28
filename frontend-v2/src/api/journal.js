import { GET, POST, DEL } from './client';
import { downloadFile, postDownloadFile } from './client';

export const getJournals = (modul, fromDate, toDate, limit = 50, offset = 0) => {
  let q = `/transactions?limit=${limit}&offset=${offset}`;
  if (modul)    q += `&modul=${modul}`;
  if (fromDate) q += `&from_date=${fromDate}`;
  if (toDate)   q += `&to_date=${toDate}`;
  return GET(q);
};

export const getJournal = (id) => GET(`/transactions/${id}`);

export const createJournal = (body) => POST('/transactions', body);

export const deleteJournal = (id) => DEL(`/transactions/${id}`);

export const precheckJournal = (id) => GET(`/transactions/${id}/precheck`);

export const getNextNumber = (modul, tanggal) => {
  let q = `/transactions/next-number?modul=${modul}`;
  if (tanggal) q += `&tanggal=${tanggal}`;
  return GET(q);
};

export const getSubledgerCoaRules = () => GET('/transactions/subledger-coa-rules');

export const previewJournalVoucher = (kode) =>
  downloadFile(
    `/journal/${encodeURIComponent(kode)}/print-preview?output_format=PDF`,
    `${kode}-PREVIEW.pdf`,
  );

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printJournalVoucher = (kode) =>
  postDownloadFile(
    `/journal/${encodeURIComponent(kode)}/print?output_format=PDF`,
    `${kode}.pdf`,
  );
