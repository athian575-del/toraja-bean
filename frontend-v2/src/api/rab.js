import { GET, POST, PUT, DEL, downloadFile, postDownloadFile } from './client';

// ── Proyek RAB & Versi ─────────────────────────────────────────────
export const getRabProjects   = ()          => GET('/rab/projects');
export const createRabProject = (body)      => POST('/rab/projects', body);
export const updateRabProject = (id, body)  => PUT(`/rab/projects/${id}`, body);
export const deleteRabProject = (id)        => DEL(`/rab/projects/${id}`);
export const getRabVersions   = (proj_kode) => GET(`/rab/projects/${proj_kode}/versions`);
export const getRabVersionFull = (versionKode) => GET(`/rab/versions/${encodeURIComponent(versionKode)}/full`);
export const createRabVersion = (proj_kode, body) => POST(`/rab/projects/${proj_kode}/versions`, body);
export const approveRabVersion = (versionKode, body = {}) => POST(`/rab/versions/${encodeURIComponent(versionKode)}/approve`, body);

// Cetak RAB per Versi
// Parameter `versionKode` adalah kolom `kode` (TEXT) dari tabel `rab_version`.
// Contoh nilai: "RAB-2607-001". Ini BUKAN nomor versi integer.
export const previewRabPdf = (versionKode) => downloadFile(
  `/rab/versions/${encodeURIComponent(versionKode)}/pdf-preview`,
  `RAB_${versionKode}_PREVIEW.pdf`
);

// [OVERRIDE FROZEN FUNCTION — RATIFIED 2026-09-03, WS-1 CORRECTIVE]
// printedBy dihapus — identitas pencetak bersumber dari Bearer token di backend.
export const printRabPdf = (versionKode) => postDownloadFile(
  `/rab/versions/${encodeURIComponent(versionKode)}/pdf-print`,
  `RAB_${versionKode}.pdf`
);

export async function getApprovedRabComponentsByCostCenter(ccKode, rabProjectsList = null) {
  if (!ccKode) return [];
  try {
    let list;
    if (Array.isArray(rabProjectsList)) {
      list = rabProjectsList;
    } else {
      const res = await getRabProjects();
      list = Array.isArray(res) ? res : (res?.data || []);
    }
    const matchedProjects = list.filter((p) => p.cost_center === ccKode);
    if (matchedProjects.length === 0) return [];

    const seen = new Set();
    const allComponents = [];
    for (const proj of matchedProjects) {
      const verRes = await getRabVersions(proj.kode);
      const versions = Array.isArray(verRes) ? verRes : (verRes?.data || []);
      const approved = versions.filter(
        (v) => String(v.status || '').toUpperCase() === 'APPROVED' && v.is_active !== 0
      );
      for (const ver of approved) {
        const fullRes = await getRabVersionFull(ver.kode);
        const fullData = fullRes?.data || fullRes || {};
        for (const fase of (fullData.fases || [])) {
          for (const kel of (fase.kelompoks || [])) {
            for (const item of (kel.items || [])) {
              for (const komp of (item.komponens || [])) {
                if (!komp?.kode || seen.has(komp.kode)) continue;
                seen.add(komp.kode);
                allComponents.push({
                  kode: komp.kode,
                  uraian: komp.uraian,
                  tipe: komp.tipe,
                  item_uraian: item.uraian || '',
                  project_kode: proj.kode,
                  version_kode: ver.kode,
                });
              }
            }
          }
        }
      }
    }
    return allComponents;
  } catch {
    return [];
  }
}

