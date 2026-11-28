import React, { useState } from 'react';
import { Laptop, Cpu, HardDrive, Plus, CheckCircle2, AlertCircle, UserCheck } from 'lucide-react';

interface Asset {
  id: string;
  tag: string;
  name: string;
  category: 'LAPTOP' | 'MONITOR' | 'NETWORKING' | 'SERVER';
  assignedTo: string;
  branch: string;
  serialNumber: string;
  warrantyUntil: string;
  status: 'ASSIGNED' | 'IN_STOCK' | 'IN_REPAIR';
}

export const AssetsInventoryPage: React.FC = () => {
  const assets: Asset[] = [
    {
      id: 'ast-01',
      tag: 'HUM-AST-0101',
      name: 'MacBook Pro 16" M3 Max 64GB',
      category: 'LAPTOP',
      assignedTo: 'R. Vignesh (Staff AI Eng)',
      branch: 'Chennai HQ',
      serialNumber: 'C02G901XMD6R',
      warrantyUntil: '2027-02-15',
      status: 'ASSIGNED',
    },
    {
      id: 'ast-02',
      tag: 'HUM-AST-0102',
      name: 'Dell UltraSharp 32" 4K USB-C Hub Monitor',
      category: 'MONITOR',
      assignedTo: 'K. Priya (Senior Designer)',
      branch: 'Chennai HQ',
      serialNumber: 'CN-0P8219-742',
      warrantyUntil: '2027-06-30',
      status: 'ASSIGNED',
    },
    {
      id: 'ast-03',
      tag: 'HUM-AST-0103',
      name: 'ThinkPad T14s Gen 4 32GB',
      category: 'LAPTOP',
      assignedTo: 'Unassigned (Buffer Stock)',
      branch: 'Coimbatore Hub',
      serialNumber: 'PF-2891901',
      warrantyUntil: '2026-12-10',
      status: 'IN_STOCK',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Laptop className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Assets & Hardware Inventory</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Track enterprise hardware lifecycle, employee laptop assignments, and branch stock.
          </p>
        </div>
        <button className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm">
          <Plus className="w-4 h-4" />
          <span>Register New Asset</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Total Assets Tracked</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">78 Units</div>
          <div className="text-xs text-primary font-medium mt-1">Valued at ₹48.5 Lakhs</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Active Deployments</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">62 Assigned</div>
          <div className="text-xs text-text-muted mt-1">100% Employee Coverage</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Buffer Stock</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">14 Available</div>
          <div className="text-xs text-text-muted mt-1">Ready for instant onboarding</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Under Maintenance</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">2 Units</div>
          <div className="text-xs text-text-muted mt-1">Under OEM warranty claim</div>
        </div>
      </div>

      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3">Asset Tag</th>
              <th className="px-6 py-3">Device & Specs</th>
              <th className="px-6 py-3">Assigned User</th>
              <th className="px-6 py-3">Branch</th>
              <th className="px-6 py-3">Warranty Valid</th>
              <th className="px-6 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {assets.map((a) => (
              <tr key={a.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4 font-mono font-medium text-primary">{a.tag}</td>
                <td className="px-6 py-4">
                  <div className="font-medium text-gray-900">{a.name}</div>
                  <div className="text-xs text-gray-400 font-mono">SN: {a.serialNumber}</div>
                </td>
                <td className="px-6 py-4 text-gray-700">{a.assignedTo}</td>
                <td className="px-6 py-4 text-gray-600">{a.branch}</td>
                <td className="px-6 py-4 text-gray-600">{a.warrantyUntil}</td>
                <td className="px-6 py-4">
                  <span
                    className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      a.status === 'ASSIGNED'
                        ? 'bg-blue-50 text-blue-700 border border-blue-200'
                        : a.status === 'IN_STOCK'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : 'bg-amber-50 text-amber-700 border border-amber-200'
                    }`}
                  >
                    <span>{a.status.replace('_', ' ')}</span>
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
