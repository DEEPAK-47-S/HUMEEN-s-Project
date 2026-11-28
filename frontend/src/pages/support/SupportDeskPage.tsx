import React, { useState } from 'react';
import { LifeBuoy, Plus, Clock, CheckCircle2, AlertTriangle, MessageSquare, Filter } from 'lucide-react';

interface Ticket {
  id: string;
  ticketNumber: string;
  subject: string;
  clientOrEmployee: string;
  category: 'CLIENT_PORTAL' | 'IT_HARDWARE' | 'SOFTWARE_BUG' | 'PAYROLL';
  priority: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  slaHoursLeft: number;
  assignedTo: string;
  status: 'OPEN' | 'IN_PROGRESS' | 'RESOLVED';
}

export const SupportDeskPage: React.FC = () => {
  const tickets: Ticket[] = [
    {
      id: 't-1',
      ticketNumber: 'TICK-9081',
      subject: 'Client webhook timeout on invoice approval notification',
      clientOrEmployee: 'Apex Logistics Chennai Pvt Ltd',
      category: 'SOFTWARE_BUG',
      priority: 'HIGH',
      slaHoursLeft: 3.5,
      assignedTo: 'S. Ramanathan (Eng Lead)',
      status: 'IN_PROGRESS',
    },
    {
      id: 't-2',
      ticketNumber: 'TICK-9082',
      subject: 'Coimbatore Hub backup router intermittent packet loss',
      clientOrEmployee: 'Coimbatore Branch Staff',
      category: 'IT_HARDWARE',
      priority: 'CRITICAL',
      slaHoursLeft: 1.2,
      assignedTo: 'IT Network Admin',
      status: 'OPEN',
    },
    {
      id: 't-3',
      ticketNumber: 'TICK-9083',
      subject: 'Request for Form 16 Part B tax deduction statement',
      clientOrEmployee: 'K. Priya (Product Designer)',
      category: 'PAYROLL',
      priority: 'LOW',
      slaHoursLeft: 24.0,
      assignedTo: 'People Ops Team',
      status: 'RESOLVED',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <LifeBuoy className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Support Desk & Service SLAs</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Resolve internal employee IT queries and external client SLA tickets with strict timer tracking.
          </p>
        </div>
        <button className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm">
          <Plus className="w-4 h-4" />
          <span>New Support Ticket</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Open Tickets</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">5 Active</div>
          <div className="text-xs text-primary font-medium mt-1">2 in progress</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">SLA Compliance</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">98.4%</div>
          <div className="text-xs text-text-muted mt-1">Within target response window</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Mean Time to Resolve</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">2.4 Hours</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">-35m vs Q3 benchmark</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Client Satisfaction</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">4.9 / 5.0</div>
          <div className="text-xs text-text-muted mt-1">From 42 surveyed clients</div>
        </div>
      </div>

      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3">Ticket #</th>
              <th className="px-6 py-3">Subject & Requester</th>
              <th className="px-6 py-3">Category</th>
              <th className="px-6 py-3">Priority</th>
              <th className="px-6 py-3">SLA Timer</th>
              <th className="px-6 py-3">Assigned Lead</th>
              <th className="px-6 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {tickets.map((t) => (
              <tr key={t.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4 font-mono font-medium text-primary">{t.ticketNumber}</td>
                <td className="px-6 py-4">
                  <div className="font-medium text-gray-900">{t.subject}</div>
                  <div className="text-xs text-gray-500">{t.clientOrEmployee}</div>
                </td>
                <td className="px-6 py-4 text-xs font-medium text-gray-600">{t.category.replace('_', ' ')}</td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-0.5 rounded text-[11px] font-bold uppercase ${
                      t.priority === 'CRITICAL'
                        ? 'bg-red-100 text-red-800'
                        : t.priority === 'HIGH'
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-blue-100 text-blue-800'
                    }`}
                  >
                    {t.priority}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs font-mono font-medium">
                  {t.status === 'RESOLVED' ? (
                    <span className="text-emerald-600">Met SLA</span>
                  ) : (
                    <span className="text-amber-600">{t.slaHoursLeft}h remaining</span>
                  )}
                </td>
                <td className="px-6 py-4 text-xs text-gray-700">{t.assignedTo}</td>
                <td className="px-6 py-4">
                  <span
                    className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      t.status === 'RESOLVED'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : t.status === 'IN_PROGRESS'
                        ? 'bg-blue-50 text-blue-700 border border-blue-200'
                        : 'bg-amber-50 text-amber-700 border border-amber-200'
                    }`}
                  >
                    <span>{t.status.replace('_', ' ')}</span>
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
