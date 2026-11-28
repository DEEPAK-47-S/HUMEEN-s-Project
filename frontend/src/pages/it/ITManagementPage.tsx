import React, { useState } from 'react';
import { Terminal, GitBranch, Server, Bug, CheckCircle2, Shield, AlertCircle } from 'lucide-react';

interface SprintItem {
  id: string;
  key: string;
  title: string;
  type: 'FEATURE' | 'BUG' | 'DEV_OPS';
  assignee: string;
  points: number;
  status: 'BACKLOG' | 'IN_DEVELOPMENT' | 'IN_REVIEW' | 'DONE';
}

export const ITManagementPage: React.FC = () => {
  const sprintItems: SprintItem[] = [
    {
      id: 'sp-1',
      key: 'HUM-401',
      title: 'Upgrade OpenAI Realtime WebRTC Client Secrets endpoint',
      type: 'FEATURE',
      assignee: 'R. Vignesh',
      points: 5,
      status: 'DONE',
    },
    {
      id: 'sp-2',
      key: 'HUM-402',
      title: 'Fix unhandled TypeError on undefined user roles in Navbar & Sidebar',
      type: 'BUG',
      assignee: 'Antigravity AI Agent',
      points: 3,
      status: 'DONE',
    },
    {
      id: 'sp-3',
      key: 'HUM-403',
      title: 'PostgreSQL & Redis enterprise failover readiness script',
      type: 'DEV_OPS',
      assignee: 'DevOps Lead',
      points: 8,
      status: 'IN_REVIEW',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Terminal className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">IT & Software Engineering Management</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Sprint backlogs, bug tracking, domain & SSL certificates, Git repositories, and cloud telemetry.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Sprint Velocity</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">48 Pts</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Sprint 24 (94% Target Met)</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Production Uptime</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">99.98%</div>
          <div className="text-xs text-text-muted mt-1">FastAPI + Vite Local Cluster</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Open Bugs</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">0 Critical</div>
          <div className="text-xs text-text-muted mt-1">All white-screen bugs resolved</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Domain & SSL</div>
          <div className="text-2xl font-bold text-primary mt-2">humeen.com</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Valid until Nov 2027</div>
        </div>
      </div>

      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="p-4 border-b border-border font-semibold text-sm text-gray-900">
          Sprint 24 Engineering Deliverables
        </div>
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3">Issue Key</th>
              <th className="px-6 py-3">Task Summary</th>
              <th className="px-6 py-3">Type</th>
              <th className="px-6 py-3">Assignee</th>
              <th className="px-6 py-3">Points</th>
              <th className="px-6 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {sprintItems.map((s) => (
              <tr key={s.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4 font-mono font-medium text-primary">{s.key}</td>
                <td className="px-6 py-4 font-medium text-gray-900">{s.title}</td>
                <td className="px-6 py-4">
                  <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-gray-100 text-gray-700">
                    {s.type}
                  </span>
                </td>
                <td className="px-6 py-4 text-gray-600">{s.assignee}</td>
                <td className="px-6 py-4 font-mono font-bold text-gray-700">{s.points}</td>
                <td className="px-6 py-4">
                  <span
                    className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      s.status === 'DONE'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : 'bg-blue-50 text-blue-700 border border-blue-200'
                    }`}
                  >
                    <span>{s.status.replace('_', ' ')}</span>
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
