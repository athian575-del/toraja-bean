// [FULL FROZEN FILE] - Do not modify without OVERRIDE FROZEN FUNCTION
import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';

// ── Employees (Karyawan Tetap) ─────────────────────────────────────
export const getEmployees    = (activeOnly = 1) => GET(`/payroll/employees?active_only=${activeOnly}`);
export const getEmployee     = (kode)        => GET(`/payroll/employees/${kode}`);
export const createEmployee  = (body)        => POST('/payroll/employees', body);
export const updateEmployee  = (kode, body)  => PUT(`/payroll/employees/${kode}`, body);
export const deleteEmployee  = (kode)        => DEL(`/payroll/employees/${kode}`);
// [OVERRIDE FROZEN SECTION — T-17 K-21: Reactivate employee & worker]
export const reactivateEmployee = (kode)   => PUT(`/payroll/employees/${kode}/reactivate`, {});

// ── Workers (Tukang/Pekerja Lapangan) ─────────────────────────────
export const getWorkers      = (activeOnly = 1) => GET(`/payroll/workers?active_only=${activeOnly}`);
export const getWorker       = (kode)        => GET(`/payroll/workers/${kode}`);
export const createWorker    = (body)        => POST('/payroll/workers', body);
export const updateWorker    = (kode, body)  => PUT(`/payroll/workers/${kode}`, body);
export const deleteWorker    = (kode)        => DEL(`/payroll/workers/${kode}`);
export const reactivateWorker = (kode)     => PUT(`/payroll/workers/${kode}/reactivate`, {});

// ── Labor Groups (Grup Kerja) ──────────────────────────────────────
export const getLaborGroups  = ()            => GET('/payroll/groups');
export const createLaborGroup = (body)       => POST('/payroll/groups', body);
export const updateLaborGroup = (kode, body) => PUT(`/payroll/groups/${kode}`, body);
export const deleteLaborGroup = (kode)       => DEL(`/payroll/groups/${kode}`);
// [MEMBER-NAME-FIX] Repo backend mengembalikan kolom `nama` (dari labor_members),
// sedangkan LaborGroupsPage.jsx (FULL FROZEN) membaca `worker_nama`. Normalisasi
// dilakukan di satu titik ini agar nama anggota tampil dan dialog "Keluarkan"
// tidak menampilkan "undefined". Kontrak backend tidak diubah.
export const getGroupMembers = (group_kode)  => GET(`/payroll/members?group_kode=${group_kode}`).then(res => {
  const map = (m) => ({ ...m, worker_nama: m.worker_nama ?? m.nama });
  if (Array.isArray(res)) return res.map(map);
  if (res && res.data) return { ...res, data: res.data.map(map) };
  return res;
});
export const addGroupMember  = (group_kode, body) => POST(`/payroll/groups/${group_kode}/add-worker`, body);
export const removeGroupMember = (group_kode, worker_kode) => DEL(`/payroll/groups/${group_kode}/members/${worker_kode}`);

// ── Upah Lapangan ─────────────────────────────────────────────────
export const getUpah         = ()            => GET('/payroll/upah');
export const getUpahDetail   = (kode)        => GET(`/payroll/upah/${kode}`);
export const calculateUpah   = (body)        => POST('/payroll/upah/calculate', body);
export const createUpah      = (body)        => POST('/payroll/upah', body);
export const updateUpah      = (kode, body)  => PUT(`/payroll/upah/${kode}`, body);
export const voidUpah        = (kode)        => DEL(`/payroll/upah/${kode}`);

// ── Gaji Kantor ───────────────────────────────────────────────────
export const getGaji         = ()            => GET('/payroll/gaji');
export const getGajiDraft    = (periode)     => GET(`/payroll/gaji/draft?periode=${periode}`);
export const calculateGajiDraft = (body)     => POST('/payroll/gaji/calculate', body);
export const createGaji      = (body)        => POST('/payroll/gaji', body);
export const updateGaji      = (kode, body)  => PUT(`/payroll/gaji/${kode}`, body);
export const voidGaji        = (kode)        => DEL(`/payroll/gaji/${kode}`);
export const previewPayslip  = (headerKode, empKode) => downloadFile(`/payroll/gaji/${encodeURIComponent(headerKode)}/slip-preview?employee_kode=${encodeURIComponent(empKode || '')}`, `slip_gaji_${headerKode}_PREVIEW.pdf`);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printPayslip    = (headerKode, empKode) => postDownloadFile(`/payroll/gaji/${encodeURIComponent(headerKode)}/slip-print?employee_kode=${encodeURIComponent(empKode || '')}`, `slip_gaji_${headerKode}.pdf`);

// ── Gaji Mingguan ─────────────────────────────────────────────────
export const getGajiMingguan  = ()           => GET('/payroll/gaji-mingguan');
export const createGajiMingguan = (body)     => POST('/payroll/gaji-mingguan', body);
export const updateGajiMingguan = (kode, body) => PUT(`/payroll/gaji-mingguan/${kode}`, body);
export const voidGajiMingguan = (kode)        => DEL(`/payroll/gaji-mingguan/${kode}`);
export const previewGajiMingguanSlip = (headerKode, workerKode) => downloadFile(`/payroll/gaji-mingguan/${encodeURIComponent(headerKode)}/slip-preview?worker_kode=${encodeURIComponent(workerKode || '')}`, `slip_gaji_mingguan_${headerKode}_PREVIEW.pdf`);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printGajiMingguanSlip   = (headerKode, workerKode) => postDownloadFile(`/payroll/gaji-mingguan/${encodeURIComponent(headerKode)}/slip-print?worker_kode=${encodeURIComponent(workerKode || '')}`, `slip_gaji_mingguan_${headerKode}.pdf`);

// ── Kasbon ────────────────────────────────────────────────────────
export const getKasbon        = ()           => GET('/payroll/kasbon');
export const getKasbonMutasi  = (personType, personKode, asOfDate = null) => {
  let url = `/payroll/kasbon-mutasi?person_type=${encodeURIComponent(personType)}&person_kode=${encodeURIComponent(personKode)}`;
  if (asOfDate) url += `&as_of_date=${encodeURIComponent(asOfDate)}`;
  return GET(url);
};
export const createKasbon     = (body)       => POST('/payroll/kasbon', body);
export const updateKasbon     = (kode, body) => PUT(`/payroll/kasbon/${encodeURIComponent(kode)}`, body);
export const disburseKasbon   = (kode, body = {}) => POST(`/payroll/kasbon/${encodeURIComponent(kode)}/disburse`, body);
export const lunasiKasbon     = (body)       => POST('/payroll/kasbon-lunas', body);
export const voidKasbon       = (kode)        => DEL(`/payroll/kasbon/${encodeURIComponent(kode)}`);
export const previewKasbonVoucher = (kode) => downloadFile(`/payroll/kasbon/${encodeURIComponent(kode)}/voucher-preview?output_format=PDF`, `kasbon_voucher_${kode}_PREVIEW.pdf`);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printKasbonVoucher   = (kode) => postDownloadFile(`/payroll/kasbon/${encodeURIComponent(kode)}/voucher-print?output_format=PDF`, `kasbon_voucher_${kode}.pdf`);

// ── Payroll Reports ────────────────────────────────────────────────
export const getReportUpahGrup    = (params = {}) => GET('/payroll/reports/upah-per-grup?' + new URLSearchParams(params));
export const getReportUpahDetail  = (params = {}) => GET('/payroll/reports/upah-detail?' + new URLSearchParams(params));
export const getReportUpahProyek  = (params = {}) => GET('/payroll/reports/upah-per-proyek?' + new URLSearchParams(params));
export const getReportHistoriIndividu = (params = {}) => GET('/payroll/reports/histori-individu?' + new URLSearchParams(params));
export const getReportKasbonOutstanding = () => GET('/payroll/reports/kasbon-outstanding');
export const getReportBiayaTK     = (params = {}) => GET('/payroll/reports/biaya-tk-proyek?' + new URLSearchParams(params));

// ── Payroll Payment lifecycle ─────────────────────────────────────
export const getPayrollPayables = (params = {}) => GET('/payroll/payables?' + new URLSearchParams(params));
export const getPayrollPayments = () => GET('/payroll/payments');
export const createPayrollPayment = (body) => POST('/payroll/payments', body);
// [PAY-13] Shortcut atomik: Buat draft + posting dalam 1 transaksi. Mendukung tombol "Simpan & Posting".
export const createAndPostPayrollPayment = (body) => POST('/payroll/payments/create-and-post', body);
export const postPayrollPayment = (kode) => POST(`/payroll/payments/${kode}/post`, {});
export const voidPayrollPayment = (kode) => POST(`/payroll/payments/${kode}/void`, {});

// PDF endpoints for Disbursement
export const previewPayrollDisbursement = (kode) => downloadFile(`/payroll/payments/${encodeURIComponent(kode)}/disbursement-preview?output_format=PDF`, `bukti_pencairan_${kode}_PREVIEW.pdf`);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printPayrollDisbursement   = (kode) => postDownloadFile(`/payroll/payments/${encodeURIComponent(kode)}/disbursement-print?output_format=PDF`, `bukti_pencairan_${kode}.pdf`);

export const getSumberDana = (includeInactive = false) =>
  GET(`/payroll/sumber-dana${includeInactive ? '?include_inactive=true' : ''}`);
export const createSumberDana = (body) => POST('/payroll/sumber-dana', body);
export const updateSumberDana = (kode, body) =>
  PUT(`/payroll/sumber-dana/${encodeURIComponent(kode)}`, body);

export const downloadGajiMingguanRekapPdf = (startDate, endDate) => {
  const q = new URLSearchParams({ start_date: startDate, end_date: endDate }).toString();
  return downloadFile(`/reports/pdf/payroll/gaji-mingguan?${q}`, 'rekap-gaji-mingguan.pdf');
};
