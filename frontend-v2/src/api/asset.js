import { GET, POST, PUT, DEL } from './client';

// ── Kategori Aset ─────────────────────────────────────────────────
export const getAssetCategories     = ()              => GET('/asset-categories');
export const createAssetCategory    = (body)          => POST('/asset-categories', body);
export const updateAssetCategory    = (kode, body)    => PUT(`/asset-categories/${kode}`, body);
export const deleteAssetCategory    = (kode)          => DEL(`/asset-categories/${kode}`);
export const precheckAssetCategory  = (kode)          => GET(`/asset-categories/${kode}/precheck`);

// ── Aset Tetap ────────────────────────────────────────────────────
export const getAssets          = ()           => GET('/fixed-assets');
export const getAsset           = (kode)       => GET(`/fixed-assets/${kode}`);
export const createAsset        = (body)       => POST('/fixed-assets', body);
export const updateAsset        = (kode, body) => PUT(`/fixed-assets/${kode}`, body);
export const deleteAsset        = (kode)       => DEL(`/fixed-assets/${kode}`);
export const precheckAsset      = (kode)       => GET(`/fixed-assets/${kode}/precheck`);
export const getAssetSchedule   = (kode)       => GET(`/fixed-assets/${kode}/schedule`);
export const generateAssetSchedule = (kode, umurTahun) => POST(`/fixed-assets/${kode}/generate-schedule?umur_tahun=${umurTahun || 1}`, {});
export const postAssetDepreciation = (kode, periode)   => POST(`/fixed-assets/${kode}/post-depreciation?periode=${periode}`, {});
