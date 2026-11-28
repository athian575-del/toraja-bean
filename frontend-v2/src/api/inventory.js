import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';

// ── Kategori Inventori ─────────────────────────────────────────────
// Backend: GET/POST /inv/categories  |  PUT/DELETE /inv/categories/{kode}
export const getInventoryCategories  = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/inv/categories${q ? '?' + q : ''}`);
};
export const createInventoryCategory = (body)       => POST('/inv/categories', body);
export const updateInventoryCategory = (kode, body) => PUT(`/inv/categories/${kode}`, body);
export const deleteInventoryCategory = (kode)       => DEL(`/inv/categories/${kode}`);

// ── Master Item ────────────────────────────────────────────────────
// Backend: GET/POST /inv/items  |  PUT/DELETE /inv/items/{kode}
// [FIX-11] Cache keyed per branch_id untuk mencegah stale data saat switch cabang
let invItemsCacheByBranch = {};
export const clearInventoryCache = () => { invItemsCacheByBranch = {}; };
export const getInventoryItems = async (params = {}) => {
  const q = new URLSearchParams(params).toString();
  if (q) return GET(`/inv/items?${q}`); // bypass cache if searching
  const branchId = localStorage.getItem('currentBranchId') || '__default__';
  if (!invItemsCacheByBranch[branchId]) {
    invItemsCacheByBranch[branchId] = GET('/inv/items').catch(e => { delete invItemsCacheByBranch[branchId]; throw e; });
  }
  return invItemsCacheByBranch[branchId];
};
export const createInventoryItem = (body)       => { invItemsCacheByBranch = {}; return POST('/inv/items', body); };
export const updateInventoryItem = (kode, body) => { invItemsCacheByBranch = {}; return PUT(`/inv/items/${kode}`, body); };
export const deleteInventoryItem = (kode)       => { invItemsCacheByBranch = {}; return DEL(`/inv/items/${kode}`); };

// ── Mutasi Barang ──────────────────────────────────────────────────
// Backend MovementInput: { tgl_transaksi, jenis, location_kode, lines[], ref_dokumen, keterangan }
export const getInventoryMovements   = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/inv/movements${q ? '?' + q : ''}`);
};
export const createInventoryMovement = (body) => POST('/inv/movements', body);
export const voidInventoryMovement   = (kode, body) => POST(`/inv/movements/${kode}/void`, body);
export const previewMovementVoucher = (kode) => downloadFile(`/inventory/movements/${encodeURIComponent(kode)}/voucher-preview?output_format=PDF`, `mutasi_barang_${kode}_PREVIEW.pdf`);
// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-04, WS-1 ROUND 2]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printMovementVoucher   = (kode) => postDownloadFile(`/inventory/movements/${encodeURIComponent(kode)}/voucher-print?output_format=PDF`, `mutasi_barang_${kode}.pdf`);

// ── Stock Opname ───────────────────────────────────────────────────
// Backend: /inv/stocktakes (PLURAL)
// StocktakeBody: { tgl_stocktake, location_kode, keterangan, lines[{inv_item_kode, qty_fisik, lot_id?}] }
export const getStocktakes    = ()     => GET('/inv/stocktakes');
export const createStocktake  = (body) => POST('/inv/stocktakes', body);
export const finalizeStocktake = (kode) => POST(`/inv/stocktakes/${kode}/post`, {});
export const voidStocktake    = (kode, body) => POST(`/inv/stocktakes/${encodeURIComponent(kode)}/void`, body);
export const getStocktakeWorksheetPDF = (kode) => downloadFile(`/reports/pdf/inventory/stocktake/${encodeURIComponent(kode)}`, `SO_${kode}.pdf`);

// ── Stock Summary ──────────────────────────────────────────────────
export const getStockSummary = ()     => GET('/inv/stock');
export const getStockDetail  = (kode) => GET(`/inv/stock/${kode}`);

// ── Lokasi Gudang ──────────────────────────────────────────────────
// Backend: GET/POST /inv/locations  |  PUT/DELETE /inv/locations/{id}
export const getInventoryLocations  = ()           => GET('/inv/locations');
export const createInventoryLocation = (body)      => POST('/inv/locations', body);
export const updateInventoryLocation = (id, body)  => PUT(`/inv/locations/${id}`, body);
export const deleteInventoryLocation = (id)        => DEL(`/inv/locations/${id}`);

// ── Retur Material Proyek (WS-7) ───────────────────────────────────
// Backend: GET/POST /api/inventory/project-returns  |  GET /api/inventory/project-returns/{mv_kode}  |  POST .../void
export const getProjectMaterialReturns = (params = {}) => {
  const q = new URLSearchParams(params).toString();
  return GET(`/inventory/project-returns${q ? '?' + q : ''}`);
};
export const getProjectMaterialReturn = (mvKode) =>
  GET(`/inventory/project-returns/${encodeURIComponent(mvKode)}`);
export const createProjectMaterialReturn = (body) =>
  POST('/inventory/project-returns', body);
export const voidProjectMaterialReturn = (mvKode, body) =>
  POST(`/inventory/project-returns/${encodeURIComponent(mvKode)}/void`, body);
