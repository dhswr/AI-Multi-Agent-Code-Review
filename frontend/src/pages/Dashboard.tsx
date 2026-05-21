import { useEffect, useState } from 'react';
import type { DashboardOverview } from '../types';
import { fetchOverview } from '../api/dashboard';

export default function Dashboard() {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchOverview()
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
      </div>
    );
  }

  if (!data) {
    return <div className="text-center text-gray-500 py-12">Failed to load dashboard</div>;
  }

  const stats = [
    { label: 'Projects', value: data.total_projects },
    { label: 'Pull Requests', value: data.total_prs },
    { label: 'Reviews', value: data.total_reviews },
    { label: 'Active Blockers', value: data.active_blockers },
  ];

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Dashboard</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="bg-white rounded-lg border border-gray-200 p-6">
            <p className="text-sm text-gray-500">{stat.label}</p>
            <p className="text-3xl font-bold text-gray-900 mt-1">{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="mt-8 bg-white rounded-lg border border-gray-200 p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">How It Works</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            { step: '1', title: 'Connect Repository', desc: 'Add a webhook to your GitHub, GitLab, or Gitee repo.' },
            { step: '2', title: 'Configure Rules', desc: 'Drop a .ai-review.yml in your project root to customize review rules.' },
            { step: '3', title: 'Open a PR', desc: 'Create a pull request. Our AI agents automatically review it within seconds.' },
            { step: '4', title: 'Review Feedback', desc: 'Receive friendly, educational feedback graded by severity: Blocker, Warning, Suggestion.' },
            { step: '5', title: 'Iterate & Learn', desc: 'Rate review comments. The system learns from your feedback over time.' },
            { step: '6', title: 'Merge with Confidence', desc: 'Blocker issues auto-prevent merge until resolved. CI runs only affected tests.' },
          ].map(({ step, title, desc }) => (
            <div key={step} className="flex items-start gap-3">
              <div className="flex-shrink-0 w-8 h-8 bg-indigo-100 text-indigo-700 rounded-full flex items-center justify-center font-bold text-sm">
                {step}
              </div>
              <div>
                <p className="font-medium text-gray-900">{title}</p>
                <p className="text-sm text-gray-500 mt-1">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
