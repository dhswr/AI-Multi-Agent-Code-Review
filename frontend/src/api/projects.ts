import { api } from './client';
import type { Project } from '../types';

export function fetchProjects(): Promise<{ projects: Project[] }> {
  return api.get('/projects');
}

export function fetchProject(id: string): Promise<Project> {
  return api.get(`/projects/${id}`);
}
