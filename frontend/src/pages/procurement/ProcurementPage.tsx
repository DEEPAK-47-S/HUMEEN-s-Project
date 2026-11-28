import React, { useState } from 'react';
import { ShoppingCart, Plus, CheckCircle2, Clock, AlertTriangle, Truck } from 'lucide-react';

interface PurchaseOrder {
  id: string;
  poNumber: string;
  vendorName: string;
  items: string;
  requestedBy: string;
  amount: string;
  branch: string;
  date: string;
  status: 'APPROVED' | 'IN_DELIVERY' | 'PENDING_APPROVAL';
}

export const ProcurementPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'orders' | 'vendors'>('orders');

  const orders: PurchaseOrder[] = [
    {
      id: 'po-1',
      poNumber: 'PO-2026-041',
      vendorName: 'Dell Enterprise Solutions India',
      items: '5x Dell XPS 15 (i9 32GB) for AI Engineering',
      requestedBy: 'S. Ramanathan (Eng Lead)',
      amount: '₹8,75,000',
      branch: 'Chennai HQ',
      date: '2026-11-20',
      status: 'IN_DELIVERY',
    },
    {
      id: 'po-2',
      poNumber: 'PO-2026-042',
      vendorName: 'Airtel Business Enterprise Lease',
      items: 'Coimbatore Hub 1Gbps Dedicated Fiber Annual Renewal',
      requestedBy: 'IT Infrastructure Dept',
      amount: '₹2,40,000',
      branch: 'Coimbatore Hub',
      date: '2026-11-22',
      status: 'APPROVED',
    },
    {
      id: 'po-3',
      poNumber: 'PO-2026-043',
      vendorName: 'Godrej Ergonomic Workstations',
      items: '12x Ergonomic Mesh Chairs & Standing Desks',
      requestedBy: 'Operations / Admin',
      amount: '₹1,95,000',
      branch: 'Chennai HQ',
      date: '2026-11-25',
      status: 'PENDING_APPROVAL',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <ShoppingCart className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Procurement & Vendor Management</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Manage purchase requisitions, verified vendor contracts, and branch procurement budgets.
          </p>
        </div>
        <button className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm">
          <Plus className="w-4 h-4" />
          <span>New Purchase Request</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Active POs</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">14 Orders</div>
          <div className="text-xs text-primary font-medium mt-1">₹13.1 Lakhs allocated</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Verified Vendors</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">28 Registered</div>
          <div className="text-xs text-text-muted mt-1">GST & MSME Verified</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Pending Approvals</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">3 Requisitions</div>
          <div className="text-xs text-text-muted mt-1">Requires Founder / Fin sign-off</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Procurement Savings</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">8.5%</div>
          <div className="text-xs text-text-muted mt-1">Via enterprise volume pricing</div>
        </div>
      </div>

      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <div className="p-4 border-b border-border font-semibold text-sm text-gray-900">
          Recent Purchase Orders & In-Flight Shipments
        </div>
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3">PO Number</th>
              <th className="px-6 py-3">Vendor</th>
              <th className="px-6 py-3">Items / Scope</th>
              <th className="px-6 py-3">Branch</th>
              <th className="px-6 py-3">Amount</th>
              <th className="px-6 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {orders.map((po) => (
              <tr key={po.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4 font-mono font-medium text-primary">{po.poNumber}</td>
                <td className="px-6 py-4 font-medium text-gray-900">{po.vendorName}</td>
                <td className="px-6 py-4 text-gray-600 max-w-xs truncate">{po.items}</td>
                <td className="px-6 py-4 text-gray-600">{po.branch}</td>
                <td className="px-6 py-4 font-mono font-bold text-gray-900">{po.amount}</td>
                <td className="px-6 py-4">
                  <span
                    className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      po.status === 'APPROVED'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : po.status === 'IN_DELIVERY'
                        ? 'bg-blue-50 text-blue-700 border border-blue-200'
                        : 'bg-amber-50 text-amber-700 border border-amber-200'
                    }`}
                  >
                    {po.status === 'IN_DELIVERY' ? <Truck className="w-3 h-3" /> : <Clock className="w-3 h-3" />}
                    <span>{po.status.replace('_', ' ')}</span>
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
