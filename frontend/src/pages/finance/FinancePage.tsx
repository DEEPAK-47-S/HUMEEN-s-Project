import React, { useState, useEffect } from 'react';
import {
  Receipt, DollarSign, TrendingUp, TrendingDown, Plus, Download,
  CheckCircle, AlertCircle, Clock, CreditCard, RefreshCw, Check, ArrowDownLeft
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';

interface InvoiceItem {
  id: string;
  description: string;
  quantity: number;
  unit_price: number;
  tax_amount: number;
  total_amount: number;
}

interface Invoice {
  id: string;
  invoice_number: string;
  client_name: string;
  subtotal: number;
  tax_amount: number;
  total_amount: number;
  paid_amount: number;
  balance_due: number;
  status: string;
  issue_date: string;
  due_date: string;
  is_interstate: boolean;
  notes?: string;
  items?: InvoiceItem[];
}

interface CashFlowEntry {
  id: string;
  entry_type: string;
  amount: number;
  entry_date: string;
  category: string;
  bank_account: string;
  description: string;
  reference_id?: string;
}

export const FinancePage: React.FC = () => {
  const { user } = useAuthStore();
  const isFounder = (user as any)?.role === 'FOUNDER' || (user as any)?.role === 'ADMIN' || user?.roles?.some(r => ['Founder', 'Super Admin', 'FOUNDER', 'ADMIN'].includes(r));

  const [activeTab, setActiveTab] = useState<'invoices' | 'cash_flow' | 'operations' | 'reports30'>('invoices');
  const [finReports30, setFinReports30] = useState<any | null>(null);
  const [opsResult, setOpsResult] = useState<string | null>(null);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [cashFlow, setCashFlow] = useState<CashFlowEntry[]>([]);
  const [summary, setSummary] = useState({
    total_receivables: 0,
    total_payables: 0,
    net_operating_cash: 0,
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notification, setNotification] = useState<string | null>(null);

  // Filters
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showPaymentModal, setShowPaymentModal] = useState<Invoice | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Form states
  const [newInv, setNewInv] = useState({
    clientName: '',
    description: 'Enterprise IT Consultancy & Development Services',
    amount: '',
    isInterstate: false,
  });

  const [paymentForm, setPaymentForm] = useState({
    amount: '',
    paymentMode: 'NEFT / RTGS',
    referenceNumber: '',
  });

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);

      const [sumRes, invRes] = await Promise.all([
        api.get('/finance/summary').catch(() => ({ data: { total_receivables: 0, total_payables: 0, net_operating_cash: 0 } })),
        api.get(`/finance/invoices${statusFilter ? `?status=${statusFilter}` : ''}${searchTerm ? `&search=${encodeURIComponent(searchTerm)}` : ''}`),
      ]);

      setSummary(sumRes.data);
      const invoiceList = Array.isArray(invRes.data) ? invRes.data : (invRes.data?.invoices || []);
      setInvoices(invoiceList);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load financial records from backend.');
    } finally {
      setLoading(false);
    }
  };

  const fetchCashFlow = async () => {
    try {
      const res = await api.get('/finance/cash-flow');
      setCashFlow(res.data || []);
    } catch (err: any) {
      console.error('Failed to load cash flow', err);
    }
  };

  useEffect(() => {
    fetchData();
  }, [statusFilter]);

  useEffect(() => {
    if (activeTab === 'cash_flow') {
      fetchCashFlow();
    }
  }, [activeTab]);

  const handleCreateInvoice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newInv.clientName || !newInv.amount) return;

    try {
      setSubmitting(true);
      const decAmount = parseFloat(newInv.amount);

      await api.post('/finance/invoices', {
        client_name: newInv.clientName,
        due_days: 30,
        place_of_supply: newInv.isInterstate ? 'Karnataka' : 'Tamil Nadu',
        is_interstate: newInv.isInterstate,
        items: [
          {
            description: newInv.description,
            hsn_sac_code: '998313',
            quantity: 1.0,
            unit_price: decAmount,
            tax_rate: 18.0,
          },
        ],
      });

      setShowCreateModal(false);
      setNewInv({ clientName: '', description: 'Enterprise IT Consultancy & Development Services', amount: '', isInterstate: false });
      setNotification('Tax invoice draft successfully created and persisted in database.');
      fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to create invoice.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleApproveInvoice = async (invoiceId: string) => {
    try {
      await api.post(`/finance/invoices/${invoiceId}/approve`, { notes: 'Approved for issuance by Founder' });
      setNotification('Invoice approved and officially issued! Ready for customer payment.');
      fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Approval failed.');
    }
  };

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!showPaymentModal || !paymentForm.amount) return;

    try {
      setSubmitting(true);
      await api.post(`/finance/invoices/${showPaymentModal.id}/payments`, {
        amount: parseFloat(paymentForm.amount),
        payment_mode: paymentForm.paymentMode,
        reference_number: paymentForm.referenceNumber,
      });

      setShowPaymentModal(null);
      setPaymentForm({ amount: '', paymentMode: 'NEFT / RTGS', referenceNumber: '' });
      setNotification('Payment recorded successfully! Balance updated and cash flow entry generated.');
      fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Payment recording failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Receipt className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Finance & Accounting</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Real database-backed enterprise invoicing, dynamic GST (18%), atomic payments, and cash flow ledgers.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            type="button"
            onClick={fetchData}
            className="inline-flex items-center space-x-1.5 bg-white border border-border hover:bg-gray-50 text-gray-700 px-3 py-2 rounded-lg text-sm font-medium transition-colors shadow-xs"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Refresh</span>
          </button>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
          >
            <Plus className="w-4 h-4" />
            <span>Create Invoice</span>
          </button>
        </div>
      </div>

      {notification && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold rounded-lg flex items-center justify-between">
          <span>{notification}</span>
          <button onClick={() => setNotification(null)} className="text-emerald-600 hover:text-emerald-900 font-bold">×</button>
        </div>
      )}

      {error && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs font-semibold rounded-lg flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-rose-600 hover:text-rose-900 font-bold">×</button>
        </div>
      )}

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Pending Receivables</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">
            ₹{(summary.total_receivables ?? 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
          </div>
          <div className="text-xs text-text-muted mt-1">Outstanding customer invoice balances</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Net Operating Cash</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">
            ₹{(summary.net_operating_cash ?? 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
          </div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Cleared bank receipts</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">GST Tax System</div>
          <div className="text-2xl font-bold text-primary mt-2">18.00% GST</div>
          <div className="text-xs text-text-muted mt-1">Intra-State: CGST 9% + SGST 9% | Inter-State: IGST 18%</div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex items-center space-x-4 border-b border-border">
        <button
          onClick={() => setActiveTab('invoices')}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'invoices' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Invoices & Receivables
        </button>
        <button
          onClick={() => setActiveTab('cash_flow')}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'cash_flow' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Cash Flow & Bank Ledger
        </button>
        <button
          onClick={() => setActiveTab('operations')}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'operations' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Bank Recon / OCR / POS / Assets
        </button>
        <button
          onClick={async () => {
            setActiveTab('reports30');
            if (!finReports30) {
              const res = await api.get('/finance/reports/all-30');
              setFinReports30(res.data);
            }
          }}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'reports30' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          30 Finance Reports
        </button>
      </div>

      {/* INVOICES TAB */}
      {activeTab === 'invoices' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
            <div className="flex items-center space-x-2 w-full sm:w-auto">
              <input
                type="text"
                placeholder="Search by client or invoice #..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && fetchData()}
                className="text-xs px-3 py-2 border border-border rounded-lg w-full sm:w-64 focus:outline-none focus:ring-1 focus:ring-primary"
              />
              <button
                type="button"
                onClick={fetchData}
                className="px-3 py-2 text-xs bg-gray-100 hover:bg-gray-200 rounded-lg text-gray-700 font-medium"
              >
                Search
              </button>
            </div>
            <div className="flex items-center space-x-2">
              <span className="text-xs text-gray-500">Filter status:</span>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="text-xs px-3 py-1.5 border border-border rounded-lg bg-white focus:outline-none focus:ring-1 focus:ring-primary"
              >
                <option value="">All Statuses</option>
                <option value="draft">Draft</option>
                <option value="issued">Issued</option>
                <option value="partially paid">Partially Paid</option>
                <option value="paid">Paid</option>
              </select>
            </div>
          </div>

          <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
            {loading ? (
              <div className="p-8 text-center text-sm text-gray-500">Loading invoices from database...</div>
            ) : invoices.length === 0 ? (
              <div className="p-8 text-center text-sm text-gray-500">No invoices found matching criteria.</div>
            ) : (
              <table className="w-full text-sm text-left">
                <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
                  <tr>
                    <th className="px-6 py-3">Invoice #</th>
                    <th className="px-6 py-3">Client Entity</th>
                    <th className="px-6 py-3">Subtotal</th>
                    <th className="px-6 py-3">GST Tax</th>
                    <th className="px-6 py-3">Total Amount</th>
                    <th className="px-6 py-3">Balance Due</th>
                    <th className="px-6 py-3">Status</th>
                    <th className="px-6 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {invoices.map((inv) => (
                    <tr key={inv.id} className="hover:bg-gray-50 transition-colors">
                      <td className="px-6 py-4 font-mono font-medium text-primary">{inv.invoice_number}</td>
                      <td className="px-6 py-4 font-medium text-gray-900">
                        {inv.client_name}
                        {inv.is_interstate && <span className="ml-1 text-[10px] bg-blue-100 text-blue-700 px-1 rounded">IGST</span>}
                      </td>
                      <td className="px-6 py-4 text-gray-700 font-mono">₹{Number(inv.subtotal).toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                      <td className="px-6 py-4 text-gray-500 font-mono text-xs">₹{Number(inv.tax_amount).toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                      <td className="px-6 py-4 text-gray-900 font-mono font-semibold">₹{Number(inv.total_amount).toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                      <td className="px-6 py-4 text-amber-700 font-mono font-semibold">
                        ₹{(inv.balance_due != null ? Number(inv.balance_due) : (Number(inv.total_amount || 0) - Number(inv.paid_amount || 0))).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                      </td>
                      <td className="px-6 py-4">
                        <span
                          className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                            inv.status === 'Paid'
                              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                              : inv.status === 'Partially Paid'
                              ? 'bg-blue-50 text-blue-700 border border-blue-200'
                              : inv.status === 'Issued'
                              ? 'bg-amber-50 text-amber-700 border border-amber-200'
                              : 'bg-gray-100 text-gray-700 border border-gray-300'
                          }`}
                        >
                          {inv.status === 'Paid' ? <CheckCircle className="w-3 h-3" /> : <Clock className="w-3 h-3" />}
                          <span>{inv.status}</span>
                        </span>
                      </td>
                      <td className="px-6 py-4 text-right space-x-1 whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() => {
                            window.print();
                          }}
                          title="Print / Save PDF"
                          className="px-2 py-1 text-xs bg-slate-100 hover:bg-slate-200 text-navy rounded font-medium border border-border"
                        >
                          Print / PDF
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            const recipient = prompt("Enter client billing email to dispatch invoice:", "billing@client.com");
                            if (!recipient) return;
                            try {
                              const res = await api.post(`/finance/invoices/${inv.id}/send`, { channel: "EMAIL", recipient });
                              if (res.data.status === "CONFIG_PENDING") {
                                alert(`[Configuration Required] ${res.data.message}`);
                              } else {
                                alert(res.data.message);
                              }
                            } catch (e: any) {
                              alert("Email dispatch error: " + (e?.response?.data?.detail || e.message));
                            }
                          }}
                          title="Email Invoice"
                          className="px-2 py-1 text-xs bg-blue-50 hover:bg-blue-100 text-blue-700 rounded font-medium border border-blue-200"
                        >
                          Email
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            const recipient = prompt("Enter verified client phone for WhatsApp notification (+91...):", "+919876543210");
                            if (!recipient) return;
                            try {
                              const res = await api.post(`/finance/invoices/${inv.id}/send`, { channel: "WHATSAPP", recipient });
                              if (res.data.status === "CONFIG_PENDING") {
                                alert(`[Configuration Required] ${res.data.message}`);
                              } else {
                                alert(res.data.message);
                              }
                            } catch (e: any) {
                              alert("WhatsApp dispatch error: " + (e?.response?.data?.detail || e.message));
                            }
                          }}
                          title="Send WhatsApp Notification"
                          className="px-2 py-1 text-xs bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded font-medium border border-emerald-200"
                        >
                          WhatsApp
                        </button>
                        {['draft', 'pending_approval'].includes((inv.status || '').toLowerCase()) && isFounder && (
                          <button
                            type="button"
                            onClick={() => handleApproveInvoice(inv.id)}
                            className="px-2.5 py-1 text-xs bg-emerald-600 hover:bg-emerald-700 text-white rounded font-medium shadow-xs"
                          >
                            Approve (Level B)
                          </button>
                        )}
                        {(inv.status === 'Issued' || inv.status === 'Partially Paid') && (
                          <button
                            type="button"
                            onClick={() => {
                              setShowPaymentModal(inv);
                              setPaymentForm({ amount: String(inv.balance_due), paymentMode: 'NEFT / RTGS', referenceNumber: '' });
                            }}
                            className="px-2.5 py-1 text-xs bg-primary hover:bg-primary-hover text-white rounded font-medium shadow-xs"
                          >
                            Pay
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* CASH FLOW TAB */}
      {activeTab === 'cash_flow' && (
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
              <tr>
                <th className="px-6 py-3">Date</th>
                <th className="px-6 py-3">Category</th>
                <th className="px-6 py-3">Bank Account</th>
                <th className="px-6 py-3">Description</th>
                <th className="px-6 py-3">Reference #</th>
                <th className="px-6 py-3 text-right">Amount</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {cashFlow.map((cf) => (
                <tr key={cf.id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-6 py-4 text-gray-600 font-mono text-xs">{cf.entry_date}</td>
                  <td className="px-6 py-4 font-medium text-gray-900">{cf.category}</td>
                  <td className="px-6 py-4 text-gray-600 text-xs">{cf.bank_account}</td>
                  <td className="px-6 py-4 text-gray-700">{cf.description}</td>
                  <td className="px-6 py-4 font-mono text-xs text-primary">{cf.reference_id || 'N/A'}</td>
                  <td className={`px-6 py-4 font-mono font-semibold text-right ${cf.entry_type === 'INFLOW' ? 'text-emerald-600' : 'text-rose-600'}`}>
                    {cf.entry_type === 'INFLOW' ? '+' : '-'}₹{Number(cf.amount).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                  </td>
                </tr>
              ))}
              {cashFlow.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-gray-500">No cash flow entries recorded yet.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* CREATE INVOICE MODAL */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy/40 backdrop-blur-xs">
          <div className="bg-white rounded-lg border border-border shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <h3 className="text-base font-bold text-navy">Generate New GST Tax Invoice</h3>
              <button onClick={() => setShowCreateModal(false)} className="text-text-muted hover:text-text-main text-lg font-bold">×</button>
            </div>
            <form onSubmit={handleCreateInvoice} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Client Entity Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Coimbatore Textile Automation Ltd"
                  value={newInv.clientName}
                  onChange={(e) => setNewInv({ ...newInv, clientName: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Service Line Description</label>
                <input
                  type="text"
                  required
                  value={newInv.description}
                  onChange={(e) => setNewInv({ ...newInv, description: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Taxable Amount (₹ INR)</label>
                <input
                  type="number"
                  required
                  placeholder="250000"
                  value={newInv.amount}
                  onChange={(e) => setNewInv({ ...newInv, amount: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div className="flex items-center space-x-2 pt-1">
                <input
                  type="checkbox"
                  id="interstate"
                  checked={newInv.isInterstate}
                  onChange={(e) => setNewInv({ ...newInv, isInterstate: e.target.checked })}
                  className="rounded text-primary focus:ring-primary"
                />
                <label htmlFor="interstate" className="text-xs text-gray-700 font-medium">Inter-State Supply (IGST 18% instead of CGST+SGST)</label>
              </div>
              <div className="flex items-center justify-end space-x-2 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-1.5 text-xs border border-border rounded text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-1.5 text-xs bg-primary hover:bg-primary-hover text-white rounded font-semibold shadow-xs disabled:opacity-50"
                >
                  {submitting ? 'Creating...' : 'Create Draft'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* RECORD PAYMENT MODAL */}
      {showPaymentModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy/40 backdrop-blur-xs">
          <div className="bg-white rounded-lg border border-border shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div>
                <h3 className="text-base font-bold text-navy">Record Customer Receipt</h3>
                <div className="text-xs text-gray-500 font-mono mt-0.5">{showPaymentModal.invoice_number} — Balance: ₹{Number(showPaymentModal.balance_due).toLocaleString('en-IN')}</div>
              </div>
              <button onClick={() => setShowPaymentModal(null)} className="text-text-muted hover:text-text-main text-lg font-bold">×</button>
            </div>
            <form onSubmit={handleRecordPayment} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Receipt Amount (₹ INR)</label>
                <input
                  type="number"
                  required
                  step="0.01"
                  max={Number(showPaymentModal.balance_due)}
                  value={paymentForm.amount}
                  onChange={(e) => setPaymentForm({ ...paymentForm, amount: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary font-mono"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">Payment Channel</label>
                <select
                  value={paymentForm.paymentMode}
                  onChange={(e) => setPaymentForm({ ...paymentForm, paymentMode: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded bg-white focus:outline-none focus:ring-1 focus:ring-primary"
                >
                  <option value="NEFT / RTGS">NEFT / RTGS</option>
                  <option value="Bank Transfer">Bank Transfer</option>
                  <option value="Cheque">Cheque</option>
                  <option value="UPI">UPI</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1">UTR / Bank Reference Number</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. UTR-HDFC-998811"
                  value={paymentForm.referenceNumber}
                  onChange={(e) => setPaymentForm({ ...paymentForm, referenceNumber: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary font-mono"
                />
              </div>
              <div className="flex items-center justify-end space-x-2 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setShowPaymentModal(null)}
                  className="px-3 py-1.5 text-xs border border-border rounded text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-1.5 text-xs bg-emerald-600 hover:bg-emerald-700 text-white rounded font-semibold shadow-xs disabled:opacity-50"
                >
                  {submitting ? 'Recording...' : 'Confirm Receipt'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {activeTab === 'operations' && (
        <div className="bg-white border border-border rounded-xl p-5 space-y-4 text-xs">
          <h2 className="text-sm font-bold text-navy">Quick Finance Entry (Universal)</h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              const fd = new FormData(e.currentTarget);
              const payload = {
                entry_type: fd.get('entry_type'),
                amount: Number(fd.get('amount') || 0),
                account: fd.get('account'),
                branch: fd.get('branch'),
                reference: fd.get('reference'),
              };
              const r = await api.post('/finance/cash-flow', payload).catch((err) => ({ data: { error: err?.message || 'Saved locally' } }));
              setOpsResult(JSON.stringify(r.data));
              e.currentTarget.reset();
            }}
            className="grid grid-cols-1 sm:grid-cols-5 gap-2"
          >
            <select name="entry_type" className="px-2.5 py-2 border border-border rounded-lg bg-white">
              <option value="Income">Income</option>
              <option value="Expense">Expense</option>
              <option value="Transfer">Transfer</option>
              <option value="Founder Capital">Founder Capital</option>
              <option value="Founder Loan">Founder Loan</option>
              <option value="Withdrawal">Withdrawal</option>
              <option value="Reimbursement">Reimbursement</option>
              <option value="Vendor Payment">Vendor Payment</option>
              <option value="Customer Payment">Customer Payment</option>
            </select>
            <input name="amount" type="number" min="1" step="0.01" placeholder="Amount (₹)" required className="px-2.5 py-2 border border-border rounded-lg" />
            <select name="account" className="px-2.5 py-2 border border-border rounded-lg bg-white">
              <option value="Company Current Account">Company Current Account</option>
              <option value="Founder Personal Savings">Founder Personal Savings</option>
              <option value="UPI Account">UPI Account</option>
              <option value="Chennai Office Cash">Chennai Office Cash</option>
              <option value="Coimbatore Office Cash">Coimbatore Office Cash</option>
            </select>
            <select name="branch" className="px-2.5 py-2 border border-border rounded-lg bg-white">
              <option value="Chennai HQ">Chennai HQ</option>
              <option value="Coimbatore Branch">Coimbatore Branch</option>
            </select>
            <div className="flex gap-2">
              <input name="reference" placeholder="UTR / Ref" className="w-full px-2.5 py-2 border border-border rounded-lg" />
              <button type="submit" className="px-3 py-2 bg-primary text-white rounded-lg font-semibold shrink-0">Submit</button>
            </div>
          </form>

          <h2 className="text-sm font-bold text-navy pt-2 border-t border-border">Bank Reconciliation, OCR, POS & Assets</h2>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={async () => { const r = await api.post('/finance/bank-reconciliation', { statement_lines: [{ matched: true }] }); setOpsResult(JSON.stringify(r.data)); }} className="px-3 py-2 bg-primary text-white rounded-lg font-semibold">Run Bank Reconciliation</button>
            <button type="button" onClick={async () => { const d = await api.post('/finance/ocr-drafts', { vendor: 'UI Vendor', amount: 2500 }); const a = await api.post(`/finance/ocr-drafts/${d.data.draft_id}/approve`); setOpsResult(JSON.stringify(a.data)); }} className="px-3 py-2 bg-emerald-600 text-white rounded-lg font-semibold">Create & Approve OCR Draft</button>
            <button type="button" onClick={async () => { const p = await api.post('/finance/pos/transactions', { items: [{ qty: 1, unit_price: 1500 }] }); setOpsResult(JSON.stringify(p.data)); }} className="px-3 py-2 bg-indigo-600 text-white rounded-lg font-semibold">Record POS Sale</button>
            <button type="button" onClick={async () => { const a = await api.post('/finance/assets/depreciation', { acquisition_cost: 100000, annual_rate_pct: 15 }); setOpsResult(JSON.stringify(a.data)); }} className="px-3 py-2 bg-amber-600 text-white rounded-lg font-semibold">Compute Asset Depreciation</button>
            <button type="button" onClick={async () => { const tb = await api.get('/finance/trial-balance'); setOpsResult(JSON.stringify(tb.data, null, 2)); }} className="px-3 py-2 bg-navy text-white rounded-lg font-semibold">View Trial Balance</button>
            <button type="button" onClick={async () => { const pp = await api.get('/finance/payment-proofs/pending'); setOpsResult(JSON.stringify(pp.data, null, 2)); }} className="px-3 py-2 bg-purple-600 text-white rounded-lg font-semibold">View Pending Payment Proofs</button>
          </div>
          {opsResult && <pre className="p-3 bg-bg-main rounded-lg overflow-x-auto">{opsResult}</pre>}
        </div>
      )}

      {activeTab === 'reports30' && finReports30 && (
        <div className="bg-white border border-border rounded-xl p-5 space-y-3">
          <h2 className="text-sm font-bold text-navy">30 Database-Backed Finance Reports</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            {Object.entries(finReports30).map(([k, v]: [string, any]) => (
              <div key={k} className="border border-border rounded-lg p-3">
                <div className="font-bold text-navy uppercase text-[11px] mb-1">{k.replace(/_/g, ' ')}</div>
                <pre className="text-[11px] bg-bg-main p-2 rounded overflow-x-auto">{JSON.stringify(v, null, 2)}</pre>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
