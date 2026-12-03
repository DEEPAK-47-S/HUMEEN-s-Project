import React, { useState, useEffect, useCallback } from 'react';
import {
  ShoppingCart,
  Plus,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Truck,
  Building2,
  FileText,
  Search,
  Filter,
  RefreshCw,
  X,
  Loader2,
  DollarSign,
  ShieldCheck,
  ChevronRight
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';

interface Vendor {
  id: string;
  name: string;
  gstin?: string | null;
  contact_person?: string | null;
  email?: string | null;
  phone?: string | null;
  address?: string | null;
  is_active: boolean;
  created_at: string;
}

interface PurchaseRequestItem {
  id: string;
  description: string;
  quantity: number;
  estimated_unit_price: number;
  estimated_total: number;
}

interface PurchaseRequest {
  id: string;
  company_id: string;
  branch_id?: string | null;
  pr_number: string;
  title: string;
  requested_by?: string | null;
  vendor_id?: string | null;
  vendor_name?: string | null;
  estimated_budget: number;
  status: 'DRAFT' | 'PENDING_APPROVAL' | 'SUBMITTED' | 'APPROVED' | 'REJECTED';
  justification?: string | null;
  approved_by?: string | null;
  approved_at?: string | null;
  created_at: string;
  items: PurchaseRequestItem[];
}

interface PurchaseOrder {
  id: string;
  company_id: string;
  branch_id?: string | null;
  pr_id?: string | null;
  vendor_id?: string | null;
  po_number: string;
  total_amount: number;
  status: 'DRAFT' | 'ISSUED' | 'FULFILLED' | 'CANCELLED';
  issued_by?: string | null;
  issued_at: string;
}

interface ProcurementSummary {
  total_vendors: number;
  total_purchase_requests: number;
  pending_approvals: number;
  approved_pos: number;
  total_po_spend: number;
}

export const ProcurementPage: React.FC = () => {
  const { user } = useAuthStore();
  const isFounderOrAdmin =
    (user as any)?.role === 'FOUNDER' ||
    (user as any)?.role === 'ADMIN' ||
    (user as any)?.role === 'FINANCE' ||
    user?.roles?.some((r: string) => ['Founder', 'Super Admin', 'FOUNDER', 'ADMIN', 'FINANCE'].includes(r));

  const [activeTab, setActiveTab] = useState<'requests' | 'orders' | 'vendors'>('requests');
  const [summary, setSummary] = useState<ProcurementSummary | null>(null);
  const [requests, setRequests] = useState<PurchaseRequest[]>([]);
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [vendors, setVendors] = useState<Vendor[]>([]);

  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notification, setNotification] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Modals
  const [showNewPRModal, setShowNewPRModal] = useState(false);
  const [showNewVendorModal, setShowNewVendorModal] = useState(false);

  // PR Form
  const [newPR, setNewPR] = useState({
    title: '',
    vendor_name: '',
    estimated_budget: '',
    justification: '',
    item_description: '',
    item_qty: '1',
    item_price: '',
  });

  // Vendor Form
  const [newVendor, setNewVendor] = useState({
    name: '',
    gstin: '',
    contact_person: '',
    email: '',
    phone: '',
    address: '',
  });

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const [sumRes, reqRes, ordRes, venRes] = await Promise.all([
        api.get<ProcurementSummary>('/procurement/summary'),
        api.get<PurchaseRequest[]>('/procurement/purchase-requests'),
        api.get<PurchaseOrder[]>('/procurement/purchase-orders'),
        api.get<Vendor[]>('/procurement/vendors'),
      ]);

      const prList = Array.isArray(reqRes.data) ? reqRes.data : ((reqRes.data as any)?.requests || []);
      const poList = Array.isArray(ordRes.data) ? ordRes.data : ((ordRes.data as any)?.orders || []);
      const vList = Array.isArray(venRes.data) ? venRes.data : ((venRes.data as any)?.vendors || []);

      setSummary(sumRes.data);
      setRequests(prList);
      setOrders(poList);
      setVendors(vList);
    } catch (err: any) {
      console.error('Failed to load procurement data:', err);
      setError(err?.response?.data?.detail || 'Failed to communicate with procurement service.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleCreatePR = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPR.title || !newPR.vendor_name || !newPR.estimated_budget) return;

    try {
      setActionLoading(true);
      const itemsPayload = newPR.item_description
        ? [
            {
              description: newPR.item_description,
              quantity: parseFloat(newPR.item_qty || '1'),
              estimated_unit_price: parseFloat(newPR.item_price || newPR.estimated_budget),
            },
          ]
        : undefined;

      await api.post('/procurement/purchase-requests', {
        title: newPR.title,
        vendor_name: newPR.vendor_name,
        estimated_budget: parseFloat(newPR.estimated_budget),
        justification: newPR.justification || undefined,
        items: itemsPayload,
      });

      setShowNewPRModal(false);
      setNewPR({
        title: '',
        vendor_name: '',
        estimated_budget: '',
        justification: '',
        item_description: '',
        item_qty: '1',
        item_price: '',
      });
      setNotification('Purchase request submitted for Level B governance verification.');
      await fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to submit purchase request.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleApprovePR = async (prId: string) => {
    try {
      setActionLoading(true);
      await api.post(`/procurement/purchase-requests/${prId}/approve`, {
        action: 'APPROVE',
        comments: 'Founder verified Level B capital expenditure authorization.',
      });
      setNotification('Purchase Request approved! Purchase Order generated.');
      await fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Approval authorization failed.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCreateVendor = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newVendor.name) return;

    try {
      setActionLoading(true);
      await api.post('/procurement/vendors', {
        name: newVendor.name.trim(),
        gstin: newVendor.gstin.trim() || undefined,
        contact_person: newVendor.contact_person.trim() || undefined,
        email: newVendor.email.trim() || undefined,
        phone: newVendor.phone.trim() || undefined,
        address: newVendor.address.trim() || undefined,
      });

      setShowNewVendorModal(false);
      setNewVendor({
        name: '',
        gstin: '',
        contact_person: '',
        email: '',
        phone: '',
        address: '',
      });
      setNotification('Vendor onboarded with enterprise compliance profile.');
      await fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to add vendor.');
    } finally {
      setActionLoading(false);
    }
  };

  const reqList = Array.isArray(requests) ? requests : [];
  const filteredRequests = reqList.filter((r) => {
    if (statusFilter !== 'ALL') {
      if (statusFilter === 'PENDING_APPROVAL') {
        if (r.status !== 'PENDING_APPROVAL' && r.status !== 'SUBMITTED') return false;
      } else if (r.status !== statusFilter) {
        return false;
      }
    }
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      r.pr_number.toLowerCase().includes(q) ||
      r.title.toLowerCase().includes(q) ||
      (r.vendor_name && r.vendor_name.toLowerCase().includes(q))
    );
  });

  const ordList = Array.isArray(orders) ? orders : [];
  const filteredOrders = ordList.filter((o) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return o.po_number.toLowerCase().includes(q);
  });

  const venList = Array.isArray(vendors) ? vendors : [];
  const filteredVendors = venList.filter((v) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      v.name.toLowerCase().includes(q) ||
      (v.gstin && v.gstin.toLowerCase().includes(q)) ||
      (v.contact_person && v.contact_person.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      {/* Header */}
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
        <div className="flex items-center space-x-3">
          <button
            onClick={() => fetchData()}
            disabled={loading}
            className="inline-flex items-center space-x-1.5 px-3 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 bg-white hover:bg-gray-50 transition-colors shadow-xs"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={() => setShowNewPRModal(true)}
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
          >
            <Plus className="w-4 h-4" />
            <span>New Purchase Request</span>
          </button>
        </div>
      </div>

      {notification && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold rounded-lg flex items-center justify-between">
          <span>{notification}</span>
          <button onClick={() => setNotification(null)} className="text-emerald-600 hover:text-emerald-900 font-bold">×</button>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Active POs</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {summary ? `${(summary as any).approved_orders ?? summary.approved_pos ?? 0} Orders` : '—'}
          </div>
          <div className="text-xs text-primary font-medium mt-1">
            {summary ? `₹${Number((summary as any).total_po_value ?? summary.total_po_spend ?? 0).toLocaleString('en-IN')} committed` : 'Loading...'}
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Verified Vendors</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">
            {summary ? `${summary.total_vendors ?? 0} Registered` : '—'}
          </div>
          <div className="text-xs text-text-muted mt-1">GST & MSME Verified</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Pending Approvals</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">
            {summary ? `${(summary as any).pending_requests ?? summary.pending_approvals ?? 0} Requisitions` : '—'}
          </div>
          <div className="text-xs text-text-muted mt-1">Requires Founder / Fin sign-off</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Total Requests</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {Math.max(requests.length, (summary as any)?.total_purchase_requests ?? (summary as any)?.total_requests ?? 0)}
          </div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Lifecycle audit logged</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-border">
        <button
          onClick={() => setActiveTab('requests')}
          className={`py-3 px-5 text-sm font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'requests'
              ? 'border-primary text-primary'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <FileText className="w-4 h-4" />
          <span>Purchase Requests ({requests.length})</span>
        </button>
        <button
          onClick={() => setActiveTab('orders')}
          className={`py-3 px-5 text-sm font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'orders'
              ? 'border-primary text-primary'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <Truck className="w-4 h-4" />
          <span>Purchase Orders ({orders.length})</span>
        </button>
        <button
          onClick={() => setActiveTab('vendors')}
          className={`py-3 px-5 text-sm font-semibold border-b-2 flex items-center space-x-2 transition-colors ${
            activeTab === 'vendors'
              ? 'border-primary text-primary'
              : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          <Building2 className="w-4 h-4" />
          <span>Vendors ({vendors.length})</span>
        </button>
      </div>

      {/* Search Toolbar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-white p-3 rounded-xl border border-border shadow-xs">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search records..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary focus:border-primary"
          />
        </div>
        {activeTab === 'requests' && (
          <div className="flex items-center space-x-2 w-full sm:w-auto">
            <Filter className="w-4 h-4 text-gray-400" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="text-xs py-1.5 px-2.5 rounded-lg border border-gray-300 bg-white text-gray-700"
            >
              <option value="ALL">All Statuses</option>
              <option value="PENDING_APPROVAL">Pending Approval</option>
              <option value="APPROVED">Approved</option>
              <option value="REJECTED">Rejected</option>
            </select>
          </div>
        )}
        {activeTab === 'vendors' && (
          <button
            onClick={() => setShowNewVendorModal(true)}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-gray-900 hover:bg-black text-white text-xs font-medium rounded-lg"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add New Vendor</span>
          </button>
        )}
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-800 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => fetchData()} className="text-red-700 underline font-semibold ml-2">Retry</button>
        </div>
      )}

      {/* Main Content Area */}
      {loading ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center text-gray-500">
          <Loader2 className="w-8 h-8 animate-spin mx-auto text-primary mb-2" />
          <p className="text-sm">Retrieving procurement ledger from HUMEEN OS backend...</p>
        </div>
      ) : activeTab === 'requests' ? (
        /* Purchase Requests Table */
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          {filteredRequests.length === 0 ? (
            <div className="py-16 text-center text-gray-500">
              <FileText className="w-10 h-10 mx-auto text-gray-300 mb-2" />
              <p className="text-base font-medium text-gray-700">No purchase requisitions found</p>
              <p className="text-xs text-gray-400 mt-1">Submit a new request to trigger procurement workflow.</p>
            </div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
                <tr>
                  <th className="px-6 py-3">PR #</th>
                  <th className="px-6 py-3">Title & Items</th>
                  <th className="px-6 py-3">Vendor</th>
                  <th className="px-6 py-3">Budget</th>
                  <th className="px-6 py-3">Status</th>
                  <th className="px-6 py-3 text-right">Governance Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredRequests.map((pr) => (
                  <tr key={pr.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 font-mono font-medium text-primary">{pr.pr_number}</td>
                    <td className="px-6 py-4">
                      <div className="font-medium text-gray-900">{pr.title}</div>
                      {pr.items && pr.items.length > 0 && (
                        <div className="text-xs text-gray-500 mt-0.5">
                          {pr.items.map((it) => `${it.quantity}x ${it.description}`).join(', ')}
                        </div>
                      )}
                      {pr.justification && (
                        <div className="text-xs text-gray-400 italic mt-0.5">Note: {pr.justification}</div>
                      )}
                    </td>
                    <td className="px-6 py-4 text-xs font-medium text-gray-700">
                      {pr.vendor_name || 'Vendor Pending'}
                    </td>
                    <td className="px-6 py-4 font-mono font-semibold text-gray-900">
                      ₹{Number((pr as any).estimated_total ?? (pr as any).estimated_budget ?? 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                          pr.status === 'APPROVED'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : pr.status === 'PENDING_APPROVAL' || pr.status === 'SUBMITTED'
                            ? 'bg-amber-50 text-amber-700 border border-amber-200'
                            : 'bg-red-50 text-red-700 border border-red-200'
                        }`}
                      >
                        <span>{pr.status === 'SUBMITTED' ? 'PENDING APPROVAL' : pr.status.replace('_', ' ')}</span>
                      </span>
                    </td>
                    <td className="px-6 py-4 text-right">
                      {pr.status === 'PENDING_APPROVAL' || pr.status === 'SUBMITTED' ? (
                        isFounderOrAdmin ? (
                          <button
                            onClick={() => handleApprovePR(pr.id)}
                            disabled={actionLoading}
                            className="inline-flex items-center space-x-1 px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-md text-xs font-medium shadow-xs transition-colors"
                          >
                            <ShieldCheck className="w-3.5 h-3.5" />
                            <span>Approve (Level B)</span>
                          </button>
                        ) : (
                          <span className="text-xs text-amber-600 italic">Awaiting Founder Approval</span>
                        )
                      ) : (
                        <span className="text-xs text-emerald-600 font-medium flex items-center justify-end space-x-1">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>Approved</span>
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : activeTab === 'orders' ? (
        /* Purchase Orders Table */
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          {filteredOrders.length === 0 ? (
            <div className="py-16 text-center text-gray-500">
              <Truck className="w-10 h-10 mx-auto text-gray-300 mb-2" />
              <p className="text-base font-medium text-gray-700">No purchase orders generated yet</p>
              <p className="text-xs text-gray-400 mt-1">Approved purchase requests will automatically generate POs.</p>
            </div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
                <tr>
                  <th className="px-6 py-3">PO Number</th>
                  <th className="px-6 py-3">Total Amount</th>
                  <th className="px-6 py-3">Issued Date</th>
                  <th className="px-6 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredOrders.map((po) => (
                  <tr key={po.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 font-mono font-medium text-primary">{po.po_number}</td>
                    <td className="px-6 py-4 font-mono font-semibold text-gray-900">
                      ₹{Number(po.total_amount ?? 0).toLocaleString('en-IN')}
                    </td>
                    <td className="px-6 py-4 text-xs text-gray-600">
                      {new Date(po.issued_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4">
                      <span className="inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                        <span>{po.status}</span>
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : (
        /* Vendors Table */
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          {filteredVendors.length === 0 ? (
            <div className="py-16 text-center text-gray-500">
              <Building2 className="w-10 h-10 mx-auto text-gray-300 mb-2" />
              <p className="text-base font-medium text-gray-700">No vendors registered</p>
              <p className="text-xs text-gray-400 mt-1">Register verified vendors to manage contracts.</p>
            </div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
                <tr>
                  <th className="px-6 py-3">Vendor Name</th>
                  <th className="px-6 py-3">GSTIN</th>
                  <th className="px-6 py-3">Contact Person</th>
                  <th className="px-6 py-3">Email / Phone</th>
                  <th className="px-6 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredVendors.map((v) => (
                  <tr key={v.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 font-semibold text-gray-900">{v.name}</td>
                    <td className="px-6 py-4 font-mono text-xs text-gray-600">{v.gstin || 'Unspecified'}</td>
                    <td className="px-6 py-4 text-xs text-gray-700">{v.contact_person || '—'}</td>
                    <td className="px-6 py-4 text-xs text-gray-600">
                      {v.email || ''} {v.phone ? `(${v.phone})` : ''}
                    </td>
                    <td className="px-6 py-4">
                      <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                        {v.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* New Purchase Request Modal */}
      {showNewPRModal && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl animate-in fade-in">
            <div className="flex items-center justify-between pb-4 border-b border-border">
              <h3 className="text-lg font-bold text-gray-900">New Purchase Requisition</h3>
              <button onClick={() => setShowNewPRModal(false)} className="text-gray-400 hover:text-gray-600 p-1">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreatePR} className="space-y-4 pt-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Requisition Title *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 5x Dell XPS 15 for AI Engineering Team"
                  value={newPR.title}
                  onChange={(e) => setNewPR({ ...newPR, title: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Vendor Name *
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Dell Enterprise India"
                    value={newPR.vendor_name}
                    onChange={(e) => setNewPR({ ...newPR, vendor_name: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Estimated Budget (₹) *
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    required
                    placeholder="875000"
                    value={newPR.estimated_budget}
                    onChange={(e) => setNewPR({ ...newPR, estimated_budget: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Item Description
                </label>
                <input
                  type="text"
                  placeholder="Dell XPS 15 (i9 32GB RAM, 1TB NVMe)"
                  value={newPR.item_description}
                  onChange={(e) => setNewPR({ ...newPR, item_description: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Quantity
                  </label>
                  <input
                    type="number"
                    min="1"
                    value={newPR.item_qty}
                    onChange={(e) => setNewPR({ ...newPR, item_qty: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Unit Price (₹)
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    placeholder="175000"
                    value={newPR.item_price}
                    onChange={(e) => setNewPR({ ...newPR, item_price: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Business Justification
                </label>
                <textarea
                  rows={2}
                  placeholder="Required for local model fine-tuning and customer deployment tasks."
                  value={newPR.justification}
                  onChange={(e) => setNewPR({ ...newPR, justification: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                />
              </div>

              <div className="flex items-center justify-end space-x-3 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setShowNewPRModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="inline-flex items-center space-x-1.5 px-4 py-2 bg-primary hover:bg-primary-hover disabled:opacity-50 text-white rounded-lg text-sm font-medium"
                >
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  <span>Submit Request</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* New Vendor Modal */}
      {showNewVendorModal && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl animate-in fade-in">
            <div className="flex items-center justify-between pb-4 border-b border-border">
              <h3 className="text-lg font-bold text-gray-900">Add Enterprise Vendor</h3>
              <button onClick={() => setShowNewVendorModal(false)} className="text-gray-400 hover:text-gray-600 p-1">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateVendor} className="space-y-4 pt-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Vendor Legal Name *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Dell Enterprise Solutions India"
                  value={newVendor.name}
                  onChange={(e) => setNewVendor({ ...newVendor, name: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    GSTIN
                  </label>
                  <input
                    type="text"
                    placeholder="33AAAAA0000A1Z5"
                    value={newVendor.gstin}
                    onChange={(e) => setNewVendor({ ...newVendor, gstin: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Contact Person
                  </label>
                  <input
                    type="text"
                    placeholder="Account Manager Name"
                    value={newVendor.contact_person}
                    onChange={(e) => setNewVendor({ ...newVendor, contact_person: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Email
                  </label>
                  <input
                    type="email"
                    placeholder="enterprise@vendor.com"
                    value={newVendor.email}
                    onChange={(e) => setNewVendor({ ...newVendor, email: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Phone
                  </label>
                  <input
                    type="text"
                    placeholder="+91 98765 43210"
                    value={newVendor.phone}
                    onChange={(e) => setNewVendor({ ...newVendor, phone: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Registered Address
                </label>
                <input
                  type="text"
                  placeholder="Guindy Industrial Estate, Chennai"
                  value={newVendor.address}
                  onChange={(e) => setNewVendor({ ...newVendor, address: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300"
                />
              </div>

              <div className="flex items-center justify-end space-x-3 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setShowNewVendorModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="inline-flex items-center space-x-1.5 px-4 py-2 bg-primary hover:bg-primary-hover disabled:opacity-50 text-white rounded-lg text-sm font-medium"
                >
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  <span>Save Vendor</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
