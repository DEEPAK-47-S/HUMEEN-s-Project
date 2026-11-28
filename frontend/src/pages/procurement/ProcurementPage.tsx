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
  const [showNewPOModal, setShowNewPOModal] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  const [ordersList, setOrdersList] = useState<PurchaseOrder[]>([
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
  ]);

  const [newPO, setNewPO] = useState({
    vendor: '',
    items: '',
    amount: '',
  });

  const handleCreatePO = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPO.vendor || !newPO.items) return;
    const created: PurchaseOrder = {
      id: `po-${ordersList.length + 1}`,
      poNumber: `PO-2026-0${40 + ordersList.length + 1}`,
      vendorName: newPO.vendor,
      items: newPO.items,
      requestedBy: 'Operations / Founder',
      amount: `₹${parseInt(newPO.amount || '50000').toLocaleString('en-IN')}`,
      branch: 'Chennai HQ',
      date: new Date().toISOString().slice(0, 10),
      status: 'APPROVED',
    };
    setOrdersList([created, ...ordersList]);
    setShowNewPOModal(false);
    setNewPO({ vendor: '', items: '', amount: '' });
    setNotification(`Purchase Order ${created.poNumber} created and approved!`);
    setTimeout(() => setNotification(null), 3500);
  };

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
        <button 
          type="button"
          onClick={() => setShowNewPOModal(true)}
          className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
        >
          <Plus className="w-4 h-4" />
          <span>New Purchase Request</span>
        </button>
      </div>

      {notification && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold rounded-lg flex items-center justify-between">
          <span>{notification}</span>
          <button onClick={() => setNotification(null)} className="text-emerald-600 hover:text-emerald-900 font-bold">×</button>
        </div>
      )}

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
            {ordersList.map((po) => (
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

      {/* New Purchase Request Modal */}
      {showNewPOModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy/40 backdrop-blur-xs">
          <div className="bg-white rounded-lg border border-border shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <h3 className="text-base font-bold text-navy">Raise Purchase Request</h3>
              <button onClick={() => setShowNewPOModal(false)} className="text-text-muted hover:text-text-main text-lg font-bold">×</button>
            </div>
            <form onSubmit={handleCreatePO} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Vendor Name</label>
                <input 
                  type="text" 
                  required
                  placeholder="e.g. HP Commercial Workstation Store" 
                  value={newPO.vendor}
                  onChange={(e) => setNewPO({ ...newPO, vendor: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Items / Hardware Description</label>
                <input 
                  type="text" 
                  required
                  placeholder="e.g. 4x HP ZBook Studio 64GB" 
                  value={newPO.items}
                  onChange={(e) => setNewPO({ ...newPO, items: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Estimated Budget (₹ INR)</label>
                <input 
                  type="number" 
                  required
                  placeholder="320000" 
                  value={newPO.amount}
                  onChange={(e) => setNewPO({ ...newPO, amount: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div className="flex items-center justify-end space-x-2 pt-3 border-t border-border">
                <button 
                  type="button" 
                  onClick={() => setShowNewPOModal(false)}
                  className="px-3 py-1.5 text-xs border border-border rounded text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button 
                  type="submit"
                  className="px-4 py-1.5 text-xs bg-primary hover:bg-primary-hover text-white rounded font-semibold shadow-xs"
                >
                  Submit Requisition
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
