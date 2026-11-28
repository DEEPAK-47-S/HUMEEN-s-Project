import React, { useEffect, useState } from 'react';
import { extractErrorMessage } from '../../utils/errors';

interface WorkflowSummary {
  total_workflows: number;
  active_workflows: number;
  running_runs: number;
  waiting_approval: number;
  failed_today: number;
  completed_today: number;
  scheduled_jobs: number;
  scheduler_status: string;
  can_execute_background: boolean;
}

interface WorkflowDef {
  id: string;
  name: string;
  description: string;
  trigger_type: string;
  status: string;
  is_active: boolean;
  category: string;
  priority: string;
  steps_count: number;
  created_at: string;
}

interface WorkflowRun {
  id: string;
  workflow_id: string;
  status: string;
  trigger_type: string;
  total_steps: number;
  completed_steps: number;
  failed_steps: number;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

const API_BASE = '/api/v1/ai';

const statusColor = (s: string): string => {
  switch (s) {
    case 'COMPLETED': return 'text-green-600 bg-green-50';
    case 'RUNNING': case 'PENDING': return 'text-blue-600 bg-blue-50';
    case 'FAILED': return 'text-red-600 bg-red-50';
    case 'CANCELLED': return 'text-gray-500 bg-gray-50';
    case 'WAITING_APPROVAL': case 'PAUSED': return 'text-amber-600 bg-amber-50';
    case 'ACTIVE': return 'text-green-600 bg-green-50';
    case 'DRAFT': return 'text-gray-500 bg-gray-100';
    case 'ARCHIVED': return 'text-gray-400 bg-gray-50';
    default: return 'text-gray-600 bg-gray-50';
  }
};

const WorkflowOverviewPage: React.FC = () => {
  const [summary, setSummary] = useState<WorkflowSummary | null>(null);
  const [workflows, setWorkflows] = useState<WorkflowDef[]>([]);
  const [runs, setRuns] = useState<WorkflowRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [triggeringId, setTriggeringId] = useState<string | null>(null);

  const token = localStorage.getItem('humeen_token') || localStorage.getItem('token');
  const headers: HeadersInit = token ? { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' } : {};

  const fetchData = async () => {
    try {
      setLoading(true);
      const [sumRes, wfRes, runRes] = await Promise.all([
        fetch(`${API_BASE}/workflow-summary`, { headers }),
        fetch(`${API_BASE}/workflows`, { headers }),
        fetch(`${API_BASE}/workflow-runs`, { headers }),
      ]);

      if (sumRes.ok) setSummary(await sumRes.json());
      if (wfRes.ok) setWorkflows(await wfRes.json());
      if (runRes.ok) setRuns(await runRes.json());
      setError(null);
    } catch (e) {
      setError('Failed to load workflow data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, []);

  const triggerRun = async (workflowId: string) => {
    setTriggeringId(workflowId);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/workflows/${workflowId}/run`, {
        method: 'POST',
        headers: {
          ...headers,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({}),
      });
      if (!res.ok) {
        let errData: any;
        try {
          errData = await res.json();
        } catch {
          errData = res.statusText;
        }
        setError(extractErrorMessage(errData, 'Failed to trigger workflow'));
        return;
      }
      await fetchData();
    } catch (e: any) {
      setError(extractErrorMessage(e, 'Failed to trigger workflow'));
    } finally {
      setTriggeringId(null);
    }
  };

  if (loading) {
    return (
      <div className="p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-gray-200 rounded w-1/3" />
          <div className="grid grid-cols-4 gap-4">
            {[1,2,3,4].map(i => <div key={i} className="h-24 bg-gray-200 rounded" />)}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Autonomous Workflow Operations</h1>
        <p className="text-sm text-gray-500 mt-1">
          Real-time workflow execution status across all company departments
        </p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      {/* Summary Cards */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl shadow-sm border p-4">
            <div className="text-sm text-gray-500">Active Workflows</div>
            <div className="text-2xl font-bold text-blue-600 mt-1">{summary.active_workflows}</div>
            <div className="text-xs text-gray-400 mt-1">of {summary.total_workflows} total</div>
          </div>
          <div className="bg-white rounded-xl shadow-sm border p-4">
            <div className="text-sm text-gray-500">Running Now</div>
            <div className="text-2xl font-bold text-green-600 mt-1">{summary.running_runs}</div>
            <div className="text-xs text-gray-400 mt-1">{summary.completed_today} completed today</div>
          </div>
          <div className="bg-white rounded-xl shadow-sm border p-4">
            <div className="text-sm text-gray-500">Awaiting Approval</div>
            <div className="text-2xl font-bold text-amber-600 mt-1">{summary.waiting_approval}</div>
          </div>
          <div className="bg-white rounded-xl shadow-sm border p-4">
            <div className="text-sm text-gray-500">Failed Today</div>
            <div className="text-2xl font-bold text-red-600 mt-1">{summary.failed_today}</div>
            <div className="text-xs text-gray-400 mt-1">{summary.scheduled_jobs} scheduled jobs</div>
          </div>
        </div>
      )}

      {/* Scheduler Status */}
      {summary && (
        <div className={`rounded-xl p-4 text-xs ${
          summary.scheduler_status === 'OPERATIONAL'
            ? 'bg-green-50 text-green-800 border border-green-200'
            : 'bg-amber-50 text-amber-800 border border-amber-200'
        }`}>
          <div className="flex items-center space-x-2 font-bold text-sm">
            <span>Scheduler Status:</span>
            <span className={`px-2 py-0.5 rounded-full text-xs ${
              summary.scheduler_status === 'OPERATIONAL' ? 'bg-green-200 text-green-900' : 'bg-amber-200 text-amber-900'
            }`}>
              {summary.scheduler_status === 'OPERATIONAL' ? 'OPERATIONAL' : 'BLOCKED (Redis Offline)'}
            </span>
          </div>
          <p className="mt-1 leading-relaxed">
            {summary.scheduler_status === 'OPERATIONAL'
              ? 'Background workflow scheduler is active and executing recurring jobs.'
              : 'Redis broker is not reachable on localhost:6379. Manual on-demand workflow runs remain fully functional. To activate scheduled background tasks, start Redis (`docker run -d -p 6379:6379 redis:7-alpine`) and run the Celery worker.'}
          </p>
        </div>
      )}

      {/* Workflow Definitions */}
      <div className="bg-white rounded-xl shadow-sm border">
        <div className="px-6 py-4 border-b">
          <h2 className="text-lg font-semibold text-gray-900">Workflow Definitions</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Name</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Category</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Trigger</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Status</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Steps</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {workflows.length === 0 ? (
                <tr><td colSpan={6} className="px-6 py-8 text-center text-gray-400">No workflows defined yet</td></tr>
              ) : (
                workflows.map(wf => (
                  <tr key={wf.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4">
                      <div className="font-medium text-gray-900">{wf.name}</div>
                      <div className="text-xs text-gray-400 mt-0.5">{wf.description?.slice(0, 80)}</div>
                    </td>
                    <td className="px-6 py-4 text-gray-600">{wf.category}</td>
                    <td className="px-6 py-4 text-gray-600">{wf.trigger_type}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColor(wf.status)}`}>
                        {wf.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-gray-600">{wf.steps_count}</td>
                    <td className="px-6 py-4">
                      {wf.is_active && (
                        <button
                          onClick={() => triggerRun(wf.id)}
                          disabled={triggeringId === wf.id}
                          className="px-3 py-1 bg-blue-600 text-white text-xs rounded-lg hover:bg-blue-700 disabled:opacity-50"
                        >
                          {triggeringId === wf.id ? 'Running...' : 'Run Now'}
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Runs */}
      <div className="bg-white rounded-xl shadow-sm border">
        <div className="px-6 py-4 border-b">
          <h2 className="text-lg font-semibold text-gray-900">Recent Workflow Runs</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Run ID</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Trigger</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Status</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Steps</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Started</th>
                <th className="text-left px-6 py-3 text-xs font-medium text-gray-500 uppercase">Completed</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {runs.length === 0 ? (
                <tr><td colSpan={6} className="px-6 py-8 text-center text-gray-400">No workflow runs yet</td></tr>
              ) : (
                runs.map(run => (
                  <tr key={run.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 font-mono text-xs text-gray-600">{run.id.slice(0, 8)}...</td>
                    <td className="px-6 py-4 text-gray-600">{run.trigger_type}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColor(run.status)}`}>
                        {run.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-gray-600">
                      {run.completed_steps}/{run.total_steps}
                      {run.failed_steps > 0 && (
                        <span className="text-red-500 ml-1">({run.failed_steps} failed)</span>
                      )}
                    </td>
                    <td className="px-6 py-4 text-xs text-gray-500">
                      {run.started_at ? new Date(run.started_at).toLocaleString() : '—'}
                    </td>
                    <td className="px-6 py-4 text-xs text-gray-500">
                      {run.completed_at ? new Date(run.completed_at).toLocaleString() : '—'}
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

export default WorkflowOverviewPage;
