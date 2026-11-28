import { GET } from './client';
export const getDashboardSummary = (year) => GET(`/dashboard?year=${year}`);
