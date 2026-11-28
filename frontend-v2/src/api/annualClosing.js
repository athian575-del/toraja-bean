import { GET, POST } from './client';

export const listAnnualClosings = (branchId = null) => {
  const query = branchId ? `?branch_id=${encodeURIComponent(branchId)}` : '';
  return GET(`/annual-closings${query}`);
};

export const getAnnualClosingDetail = (fiscalYear, branchId = null) => {
  const query = branchId ? `?branch_id=${encodeURIComponent(branchId)}` : '';
  return GET(`/annual-closings/${encodeURIComponent(fiscalYear)}${query}`);
};

export const requestAnnualClosing = (fiscalYear) =>
  POST('/annual-closings/request', { fiscal_year: Number(fiscalYear) });

export const approveAnnualClosing = (fiscalYear) =>
  POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/approve`, {});

export const requestAnnualReopen = (fiscalYear, { reopen_reason, reopen_evidence }) =>
  POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/reopen-request`, {
    reopen_reason,
    reopen_evidence,
  });

export const approveAnnualReopen = (fiscalYear) =>
  POST(`/annual-closings/${encodeURIComponent(fiscalYear)}/reopen-approve`, {});

