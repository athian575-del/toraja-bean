import { GET, downloadFile, fetchPdfBlob } from './client';

// ── Helper ─────────────────────────────────────────────────────────
const mapParams = (params) => {
  const p = { ...params };
  if (p.tahun) { p.year = p.tahun; delete p.tahun; }
  if (p.bulan && String(p.bulan).trim()) {
    p.month = p.bulan;
    delete p.bulan;
  } else {
    delete p.bulan;
    delete p.month;
  }
  return new URLSearchParams(p).toString();
};

// ── Reports ────────────────────────────────────────────────────────
export const getTrialBalance = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/trial-balance${q ? '?' + q : ''}`);
};

export const getLabaRugi = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/laba-rugi${q ? '?' + q : ''}`);
};

const buildLabaRugiPdfSpec = (params = {}) => {
  const q = mapParams(params);
  const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
  return {
    path: `/reports/pdf/profit-loss${q ? '?' + q : ''}`,
    filename: `laba-rugi-${period}.pdf`,
  };
};

export const downloadLabaRugiPdf = (params = {}) => {
  const { path, filename } = buildLabaRugiPdfSpec(params);
  return downloadFile(path, filename);
};

export const fetchLabaRugiPdfBlob = (params = {}) => {
  const { path, filename } = buildLabaRugiPdfSpec(params);
  return fetchPdfBlob(path, filename);
};

export const getNeraca = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/neraca${q ? '?' + q : ''}`);
};

const buildNeracaPdfSpec = (params = {}) => {
  const q = mapParams(params);
  const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
  return {
    path: `/reports/pdf/balance-sheet${q ? '?' + q : ''}`,
    filename: `neraca-${period}.pdf`,
  };
};

export const downloadNeracaPdf = (params = {}) => {
  const { path, filename } = buildNeracaPdfSpec(params);
  return downloadFile(path, filename);
};

export const fetchNeracaPdfBlob = (params = {}) => {
  const { path, filename } = buildNeracaPdfSpec(params);
  return fetchPdfBlob(path, filename);
};

const buildTrialBalancePdfSpec = (params = {}) => {
  const q = mapParams(params);
  const period = params.bulan ? `${params.tahun}-${params.bulan}` : `${params.tahun || 'tahunan'}`;
  return {
    path: `/reports/pdf/trial-balance${q ? '?' + q : ''}`,
    filename: `trial-balance-${period}.pdf`,
  };
};

export const downloadTrialBalancePdf = (params = {}) => {
  const { path, filename } = buildTrialBalancePdfSpec(params);
  return downloadFile(path, filename);
};

export const fetchTrialBalancePdfBlob = (params = {}) => {
  const { path, filename } = buildTrialBalancePdfSpec(params);
  return fetchPdfBlob(path, filename);
};

export const getBukuBesar = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/buku-besar${q ? '?' + q : ''}`);
};

const buildBukuBesarPdfSpec = (coaKode, year, month = null) => {
  const q = new URLSearchParams({ coa_kode: coaKode, year });
  if (month && String(month).trim()) q.append('month', String(month).trim());
  const period = month ? `${year}-${month}` : year;
  return {
    path: `/reports/pdf/general-ledger?${q.toString()}`,
    filename: `buku-besar-${coaKode}-${period}.pdf`,
  };
};

export const downloadBukuBesarPdf = (coaKode, year, month = null) => {
  const { path, filename } = buildBukuBesarPdfSpec(coaKode, year, month);
  return downloadFile(path, filename);
};

export const fetchBukuBesarPdfBlob = (coaKode, year, month = null) => {
  const { path, filename } = buildBukuBesarPdfSpec(coaKode, year, month);
  return fetchPdfBlob(path, filename);
};

export const getKartuPiutang = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/kartu-piutang${q ? '?' + q : ''}`);
};

export const downloadKartuPiutangPdf = (customerKode, startDate, endDate) => {
  const q = new URLSearchParams({ customer_kode: customerKode, start_date: startDate, end_date: endDate });
  return downloadFile(`/reports/pdf/ar-card?${q.toString()}`, `kartu-piutang-${customerKode}.pdf`);
};

export const getKartuHutang = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/kartu-hutang${q ? '?' + q : ''}`);
};

export const downloadKartuHutangPdf = (vendorKode, startDate, endDate) => {
  const q = new URLSearchParams({ vendor_kode: vendorKode, start_date: startDate, end_date: endDate });
  return downloadFile(`/reports/pdf/ap-card?${q.toString()}`, `kartu-hutang-${vendorKode}.pdf`);
};

export const getRekapPajak = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/rekap-pajak${q ? '?' + q : ''}`);
};

export const getArusKas = (params = {}) => {
  const q = mapParams(params);
  return GET(`/reports/arus-kas${q ? '?' + q : ''}`);
};

export const downloadPayrollRekapGaji = (startDate, endDate) =>
  downloadFile(`/reports/pdf/payroll/gaji?start_date=${startDate}&end_date=${endDate}`, `rekap-gaji.pdf`);

export const downloadPayrollBpjs = (startDate, endDate) =>
  downloadFile(`/reports/pdf/payroll/bpjs?start_date=${startDate}&end_date=${endDate}`, `rekap-bpjs.pdf`);

export const downloadPayrollPph21 = (startDate, endDate) =>
  downloadFile(`/reports/pdf/payroll/pph21?start_date=${startDate}&end_date=${endDate}`, `rekap-pph21.pdf`);

export const downloadPayrollKasbon = (endDate) =>
  downloadFile(`/reports/pdf/payroll/kasbon?end_date=${encodeURIComponent(endDate)}`, `outstanding-kasbon.pdf`);

const buildMasterDataPdfSpec = (domain) => ({
  path: `/reports/pdf/master-data/${domain}`,
  filename: `${domain}-list.pdf`,
});

export const exportMasterDataPdf = (domain) => {
  const { path, filename } = buildMasterDataPdfSpec(domain);
  return downloadFile(path, filename);
};

export const fetchMasterDataPdfBlob = (domain) => {
  const { path, filename } = buildMasterDataPdfSpec(domain);
  return fetchPdfBlob(path, filename);
};

export const getProjectProfitability = (costCenter) =>
  GET(`/reports/project-profitability/${encodeURIComponent(costCenter)}`);

const buildProjectProfitabilityPdfSpec = (costCenter) => ({
  path: `/reports/project-profitability/${encodeURIComponent(costCenter)}/pdf`,
  filename: `Laba_Rugi_Proyek_${costCenter}.pdf`,
});

export const downloadProjectProfitabilityPdf = (costCenter) => {
  const { path, filename } = buildProjectProfitabilityPdfSpec(costCenter);
  return downloadFile(path, filename);
};

export const fetchProjectProfitabilityPdfBlob = (costCenter) => {
  const { path, filename } = buildProjectProfitabilityPdfSpec(costCenter);
  return fetchPdfBlob(path, filename);
};

export const getMaterialProcurementReport = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v != null) p.append(k, v);
  });
  const qs = p.toString();
  return GET(`/reports/material-procurement${qs ? '?' + qs : ''}`);
};

export const downloadMaterialProcurementExcel = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v != null) p.append(k, v);
  });
  const qs = p.toString();
  return downloadFile(`/reports/material-procurement/excel${qs ? '?' + qs : ''}`, `rekap_pengadaan_barang.xlsx`);
};

export const getPayrollTaxReport = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v != null) p.append(k, v);
  });
  const qs = p.toString();
  return GET(`/payroll/reports/pajak${qs ? '?' + qs : ''}`);
};

export const downloadPayrollTaxCsv = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v != null) p.append(k, v);
  });
  const qs = p.toString();
  const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
  return downloadFile(`/payroll/reports/pajak/export-csv${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.csv`);
};

export const downloadPayrollTaxPdf = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v != null) p.append(k, v);
  });
  const qs = p.toString();
  const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
  return downloadFile(`/payroll/reports/pajak/pdf${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.pdf`);
};

export const downloadPayrollTaxExcel = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== '' && v != null) p.append(k, v);
  });
  const qs = p.toString();
  const period = params.bulan ? `${params.tahun || ''}-${params.bulan}` : 'periode';
  return downloadFile(`/payroll/reports/pajak/export-excel${qs ? '?' + qs : ''}`, `laporan-pajak-gaji-${period}.xlsx`);
};




