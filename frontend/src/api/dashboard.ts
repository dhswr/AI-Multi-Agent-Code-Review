import { api } from './client';
import type { DashboardOverview } from '../types';

export function fetchOverview(): Promise<DashboardOverview> {
  return api.get<DashboardOverview>('/dashboard/overview');
}
