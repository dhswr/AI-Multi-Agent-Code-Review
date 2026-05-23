import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { DashboardOverview } from '../types';
import { fetchOverview } from '../api/dashboard';

export default function Dashboard() {
  const { t } = useTranslation();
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
    return <div className="text-center text-gray-500 py-12">{t('dashboard.failed')}</div>;
  }

  const stats = [
    { label: t('dashboard.stats.projects'), value: data.total_projects },
    { label: t('dashboard.stats.pullRequests'), value: data.total_prs },
    { label: t('dashboard.stats.reviews'), value: data.total_reviews },
    { label: t('dashboard.stats.activeBlockers'), value: data.active_blockers },
  ];

  const steps = t('dashboard.steps', { returnObjects: true }) as Array<{ title: string; desc: string }>;

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">{t('dashboard.title')}</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="bg-white rounded-lg border border-gray-200 p-6">
            <p className="text-sm text-gray-500">{stat.label}</p>
            <p className="text-3xl font-bold text-gray-900 mt-1">{stat.value}</p>
          </div>
        ))}
      </div>

      <div className="mt-8 bg-white rounded-lg border border-gray-200 p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">{t('dashboard.howItWorks')}</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {steps.map((step, i) => (
            <div key={i} className="flex items-start gap-3">
              <div className="flex-shrink-0 w-8 h-8 bg-indigo-100 text-indigo-700 rounded-full flex items-center justify-center font-bold text-sm">
                {i + 1}
              </div>
              <div>
                <p className="font-medium text-gray-900">{step.title}</p>
                <p className="text-sm text-gray-500 mt-1">{step.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
