import React, { useState } from 'react';
import { ExternalLink, CheckCircle2, Clock, FileText, ArrowRight, ShieldCheck, Download } from 'lucide-react';

interface ClientProject {
  id: string;
  clientName: string;
  projectName: string;
  progress: number;
  currentMilestone: string;
  nextDeliverableDate: string;
  pendingApprovals: number;
  status: 'IN_PROGRESS' | 'COMPLETED' | 'REVIEW';
}

export const ClientPortalPage: React.FC = () => {
  const projects: ClientProject[] = [
    {
      id: 'cp-01',
      clientName: 'Apex Logistics Chennai Pvt Ltd',
      projectName: 'Autonomous Logistics Dispatch Engine',
      progress: 85,
      currentMilestone: 'Phase 3: Realtime GPS Telematics Integration',
      nextDeliverableDate: '2026-12-05',
      pendingApprovals: 1,
      status: 'IN_PROGRESS',
    },
    {
      id: 'cp-02',
      clientName: 'Kovai Tex Machineries Ltd',
      projectName: 'AI Loom Predictive Maintenance Portal',
      progress: 60,
      currentMilestone: 'Phase 2: IoT Sensor Ingestion Pipeline',
      nextDeliverableDate: '2026-12-15',
      pendingApprovals: 0,
      status: 'IN_PROGRESS',
    },
    {
      id: 'cp-03',
      clientName: 'Annur Agro Food Processors',
      projectName: 'B2B Export Order & GST Portal',
      progress: 100,
      currentMilestone: 'Final Deliverable: Production Acceptance & Handover',
      nextDeliverableDate: 'Completed',
      pendingApprovals: 0,
      status: 'COMPLETED',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <ExternalLink className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Client Portal & Milestone Delivery</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            External stakeholder visibility, milestone sign-offs, invoice access, and feedback.
          </p>
        </div>
        <button
          onClick={() => alert('Client Access Portal: Secure tokenized URL generated and copied to clipboard.')}
          className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
        >
          <ShieldCheck className="w-4 h-4" />
          <span>Generate Client Access Link</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {projects.map((p) => (
          <div key={p.id} className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
            <div className="flex items-start justify-between">
              <div>
                <span className="text-xs font-semibold text-primary uppercase">{p.clientName}</span>
                <h3 className="text-lg font-bold text-gray-900 mt-1">{p.projectName}</h3>
              </div>
              <span
                className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                  p.status === 'COMPLETED'
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    : 'bg-blue-50 text-blue-700 border border-blue-200'
                }`}
              >
                {p.status.replace('_', ' ')}
              </span>
            </div>

            <div className="space-y-1.5">
              <div className="flex justify-between text-xs font-medium text-gray-600">
                <span>Milestone Progress</span>
                <span>{p.progress}%</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-2 overflow-hidden">
                <div className="bg-primary h-2 rounded-full transition-all" style={{ width: `${p.progress}%` }}></div>
              </div>
            </div>

            <div className="bg-gray-50 rounded-lg p-3 text-xs space-y-1">
              <div className="text-gray-500">Current Milestone:</div>
              <div className="font-medium text-gray-900">{p.currentMilestone}</div>
              <div className="text-gray-400 mt-1">Due: {p.nextDeliverableDate}</div>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-border text-xs">
              {p.pendingApprovals > 0 ? (
                <span className="text-amber-600 font-semibold flex items-center space-x-1">
                  <Clock className="w-3.5 h-3.5" />
                  <span>{p.pendingApprovals} Deliverable Awaiting Client Sign-off</span>
                </span>
              ) : (
                <span className="text-emerald-600 font-medium flex items-center space-x-1">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>All Milestones Approved</span>
                </span>
              )}
              <button
                onClick={() => alert(`Project Details for ${p.projectName} loaded.`)}
                className="text-primary hover:underline font-medium inline-flex items-center space-x-1"
              >
                <span>View Details</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
