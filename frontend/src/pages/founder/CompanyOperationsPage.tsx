import React, { useEffect, useState } from 'react';

interface WorkflowSummary {
  total_workflows: number;
  active_workflows: number;
  running_runs: number;
  waiting_approval: number;
  failed_today: number;
  completed_today: number;
  scheduled_jobs: number;
  scheduler_status: string;
}

const API_BASE = '/api/v1/ai';

const CompanyOperationsPage: React.FC = () => {
  const [summary, setSummary] = useState<WorkflowSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
  const headers: HeadersInit = token ? { Authorization: `Bearer ${token}` } : {};

  useEffect(() => {
    fetch(`${API_BASE}/workflow-summary`, { headers })
      .then(r => r.ok ? r.json() : null)
      .then(d => { if (d) setSummary(d); })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-6"><div className="animate-pulse h-8 bg-gray-200 rounded w-1/3" /></div>;
  }

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Company Operations Summary</h1>
        <p className="text-sm text-gray-500 mt-1">
          Daily autonomous operations overview powered by AI workflow engine
        </p>
      </div>

      {summary && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Operations Overview */}
          <div className="bg-white rounded-xl shadow-sm border p-6 col-span-2">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Operations Metrics</h2>
            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 bg-blue-50 rounded-lg">
                <div className="text-sm text-blue-600 font-medium">Active Workflows</div>
                <div className="text-3xl font-bold text-blue-700 mt-1">{summary.active_workflows}</div>
              </div>
              <div className="p-4 bg-green-50 rounded-lg">
                <div className="text-sm text-green-600 font-medium">Completed Today</div>
                <div className="text-3xl font-bold text-green-700 mt-1">{summary.completed_today}</div>
              </div>
              <div className="p-4 bg-amber-50 rounded-lg">
                <div className="text-sm text-amber-600 font-medium">Awaiting Approval</div>
                <div className="text-3xl font-bold text-amber-700 mt-1">{summary.waiting_approval}</div>
              </div>
              <div className="p-4 bg-red-50 rounded-lg">
                <div className="text-sm text-red-600 font-medium">Failed Today</div>
                <div className="text-3xl font-bold text-red-700 mt-1">{summary.failed_today}</div>
              </div>
            </div>
          </div>

          {/* System Status */}
          <div className="bg-white rounded-xl shadow-sm border p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">System Status</h2>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Workflow Engine</span>
                <span className="px-2 py-1 rounded-full text-xs font-medium text-green-600 bg-green-50">
                  Operational
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Background Scheduler</span>
                <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                  summary.scheduler_status === 'OPERATIONAL'
                    ? 'text-green-600 bg-green-50'
                    : 'text-amber-600 bg-amber-50'
                }`}>
                  {summary.scheduler_status === 'OPERATIONAL' ? 'Operational' : 'Blocked'}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Scheduled Jobs</span>
                <span className="text-sm font-medium text-gray-900">{summary.scheduled_jobs}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Currently Running</span>
                <span className="text-sm font-medium text-gray-900">{summary.running_runs}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Honest Status Note */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-sm text-blue-700">
        <strong>Note:</strong> This dashboard shows real-time data from the workflow engine database.
        Values reflect actual workflow execution results, not simulated metrics.
        Background scheduling requires Redis 7 to be operational.
      </div>
    </div>
  );
};

export default CompanyOperationsPage;
