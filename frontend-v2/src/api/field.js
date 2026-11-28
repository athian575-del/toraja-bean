// frontend-v2/src/api/field.js — Komunikasi API Khusus Portal Lapangan
import { GET, POST } from './client';

export const getFieldProjects = () => GET('/field/projects');
export const getFieldGroups = () => GET('/field/groups');
export const submitFieldUpahDraft = (body) => POST('/field/upah-draft', body);
export const getMyFieldDrafts = (limit = 20) => GET(`/field/my-drafts?limit=${limit}`);
export const checkFieldExisting = (tanggal, groupId) => GET(`/field/check-existing?tanggal=${encodeURIComponent(tanggal)}&group_id=${groupId}`);
