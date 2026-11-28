import React, { useEffect, useState } from 'react';

interface ScheduledJob {
  id: string;
  name: string;
  workflow_id: string;
  cron_expression: string;
  is_enabled: boolean;
  last_run_at: string | null;
  last_run_status: string | null;
  next_run_at: string | null;
}

interface ScheduledJobsResponse {
  scheduler_status: string;
  jobs: ScheduledJob[];
}

const API_BASE = '/api/v1/ai';

const ScheduledJobsPage: React.FC = () => {
  const [data, setData] = useState<ScheduledJobsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
  const headers: HeadersInit = token ? { Authorization: `Bearer ${token}` } : {};

  useEffect(() => {
    fetch(`${API_BASE}/scheduled-jobs`, { headers })
      .then(r => r.ok ? r.json() : null)
      .then(d => { if (d) setData(d); })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-6"><div className="animate-pulse h-8 bg-gray-200 rounded w-1/3" /></div>;
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Scheduled Jobs</h1>
        <p className="text-sm text-gray-500 mt-1">Automated workflow schedules</p>
      </div>

      {/* Scheduler Status */}
      {data && (
        <div className={`rounded-xl p-4 text-xs ${
          data.scheduler_status === 'OPERATIONAL'
            ? 'bg-green-50 text-green-800 border border-green-200'
            : 'bg-amber-50 text-amber-800 border border-amber-200'
        }`}>
          <div className="flex items-center space-x-2 font-bold text-sm">
            <span>Background Scheduler:</span>
            <span className={`px-2 py-0.5 rounded-full text-xs ${
              data.scheduler_status === 'OPERATIONAL' ? 'bg-green-200 text-green-900' : 'bg-amber-200 text-amber-900'
            }`}>
              {data.scheduler_status === 'OPERATIONAL' ? 'OPERATIONAL' : 'BLOCKED (Redis Offline)'}
            </span>
          </div>
          <p className="mt-1 leading-relaxed">
            {data.scheduler_status === 'OPERATIONAL'
              ? 'Background Celery scheduler is active and automated cron jobs are running.'
              : 'Redis broker is offline on port 6379. Cron schedules are defined in database, but automatic timer polling is paused until Redis is started.'}
          </p>
        </div>
      )}

      {/* Jobs Table */}
      <div className="bg-white rounded-xl shadow-sm border">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Name</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Schedule</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Enabled</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Last Run</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Last Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(!data || data.jobs.length === 0) ? (
                <tr><td colSpan={5} className="px-6 py-8 text-center text-gray-400">No scheduled jobs</td></tr>
              ) : (
                data.jobs.map(job => (
                  <tr key={job.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 font-medium text-gray-900">{job.name}</td>
                    <td className="px-6 py-4 font-mono text-xs text-gray-600">{job.cron_expression}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                        job.is_enabled ? 'text-green-600 bg-green-50' : 'text-gray-400 bg-gray-100'
                      }`}>
                        {job.is_enabled ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-xs text-gray-500">
                      {job.last_run_at ? new Date(job.last_run_at).toLocaleString() : 'Never'}
                    </td>
                    <td className="px-6 py-4 text-xs text-gray-500">
                      {job.last_run_status || '—'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ScheduledJobsPage;
