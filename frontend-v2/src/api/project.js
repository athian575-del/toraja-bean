import { GET, POST, PUT, DEL } from './client';

// ── Proyek / Cost Center ───────────────────────────────────────────
let projectsCache = null;
export const getProjects = async () => {
  if (!projectsCache) {
    projectsCache = GET('/cost-centers').catch(e => { projectsCache = null; throw e; });
  }
  return projectsCache;
};
export const createProject = (body)       => { projectsCache = null; return POST('/cost-centers', body); };
export const updateProject = (kode, body) => { projectsCache = null; return PUT(`/cost-centers/${kode}`, body); };
export const deleteProject = (kode)       => { projectsCache = null; return DEL(`/cost-centers/${kode}`); };
