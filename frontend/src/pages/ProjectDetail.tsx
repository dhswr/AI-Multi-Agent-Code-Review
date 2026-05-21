import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import type { Project } from '../types';
import { fetchProject } from '../api/projects';

export default function ProjectDetail() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    fetchProject(id)
      .then(setProject)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
      </div>
    );
  }

  if (!project) {
    return <div className="text-center text-gray-500 py-12">Project not found</div>;
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-4">{project.name}</h1>
      <div className="bg-white rounded-lg border border-gray-200 p-6">
        <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <dt className="text-sm text-gray-500">Platform</dt>
            <dd className="text-sm font-medium text-gray-900 capitalize">{project.platform}</dd>
          </div>
          <div>
            <dt className="text-sm text-gray-500">Repository</dt>
            <dd className="text-sm font-medium text-gray-900">{project.repo_url}</dd>
          </div>
          <div>
            <dt className="text-sm text-gray-500">Config Path</dt>
            <dd className="text-sm font-medium text-gray-900">{project.config_path}</dd>
          </div>
          <div>
            <dt className="text-sm text-gray-500">Status</dt>
            <dd className="text-sm font-medium text-gray-900">
              <span className={`w-2 h-2 rounded-full inline-block mr-1 ${project.active ? 'bg-green-400' : 'bg-gray-300'}`} />
              {project.active ? 'Active' : 'Inactive'}
            </dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
