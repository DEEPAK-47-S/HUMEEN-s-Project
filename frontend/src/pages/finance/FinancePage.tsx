import React, { useState } from 'react';
import { Receipt, DollarSign, TrendingUp, TrendingDown, Plus, Download, FileText, CheckCircle, AlertCircle } from 'lucide-react';

interface Invoice {
  id: string;
  invoiceNumber: string;
  clientName: string;
  amount: string;
  gstAmount: string;
  total: string;
  issueDate: string;
  dueDate: string;
  status: 'PAID' | 'PENDING' | 'OVERDUE';
}

export const FinancePage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'invoices' | 'expenses' | 'gst'>('invoices');
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  const [invoicesList, setInvoicesList] = useState<Invoice[]>([
    {
      id: 'inv-001',
      invoiceNumber: 'INV-2026-081',
      clientName: 'Apex Logistics Chennai Pvt Ltd',
      amount: '₹3,50,000',
      gstAmount: '₹63,000 (18% GST)',
      total: '₹4,13,000',
      issueDate: '2026-11-15',
      dueDate: '2026-11-30',
      status: 'PAID',
    },
    {
      id: 'inv-002',
      invoiceNumber: 'INV-2026-082',
      clientName: 'Kovai Tex Machineries Ltd',
      amount: '₹1,80,000',
      gstAmount: '₹32,400 (18% GST)',
      total: '₹2,12,400',
      issueDate: '2026-11-20',
      dueDate: '2026-12-05',
      status: 'PENDING',
    },
    {
      id: 'inv-003',
      invoiceNumber: 'INV-2026-083',
      clientName: 'Annur Agro Food Processors',
      amount: '₹5,20,000',
      gstAmount: '₹93,600 (18% GST)',
      total: '₹6,13,600',
      issueDate: '2026-10-25',
      dueDate: '2026-11-10',
      status: 'OVERDUE',
    },
  ]);

  const [newInv, setNewInv] = useState({
    clientName: '',
    amount: '',
  });

  const handleExportGST = () => {
    setNotification('GSTR-1 report exported successfully as CSV!');
    setTimeout(() => setNotification(null), 3000);
  };

  const handleCreateInvoice = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newInv.clientName || !newInv.amount) return;
    const numAmt = parseFloat(newInv.amount) || 100000;
    const gst = Math.round(numAmt * 0.18);
    const total = numAmt + gst;

    const created: Invoice = {
      id: `inv-00${invoicesList.length + 1}`,
      invoiceNumber: `INV-2026-0${80 + invoicesList.length + 1}`,
      clientName: newInv.clientName,
      amount: `₹${numAmt.toLocaleString('en-IN')}`,
      gstAmount: `₹${gst.toLocaleString('en-IN')} (18% GST)`,
      total: `₹${total.toLocaleString('en-IN')}`,
      issueDate: new Date().toISOString().slice(0, 10),
      dueDate: new Date(Date.now() + 15 * 86400000).toISOString().slice(0, 10),
      status: 'PENDING'
    };

    setInvoicesList([created, ...invoicesList]);
    setShowCreateModal(false);
    setNewInv({ clientName: '', amount: '' });
    setNotification(`Invoice ${created.invoiceNumber} created successfully!`);
    setTimeout(() => setNotification(null), 3000);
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
            Track enterprise billings, 18% GST invoices, cash flow, and monthly profit & loss.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button 
            type="button"
            onClick={handleExportGST}
            className="inline-flex items-center space-x-2 bg-white border border-border hover:bg-gray-50 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-xs"
          >
            <Download className="w-4 h-4" />
            <span>Export GST GSTR-1</span>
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

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Monthly Revenue (Nov 2026)</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">₹12,39,000</div>
          <div className="flex items-center space-x-1 text-xs text-emerald-600 font-medium mt-1">
            <TrendingUp className="w-3.5 h-3.5" />
            <span>+14.2% vs last month</span>
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Pending Receivables</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">₹8,26,000</div>
          <div className="text-xs text-text-muted mt-1">2 invoices awaiting clearance</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Operating Expenses</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">₹5,40,000</div>
          <div className="flex items-center space-x-1 text-xs text-rose-500 font-medium mt-1">
            <TrendingDown className="w-3.5 h-3.5" />
            <span>Under planned budget</span>
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">GST Liability (18%)</div>
          <div className="text-2xl font-bold text-primary mt-2">₹1,89,000</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Input Credit adjusted</div>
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
          onClick={() => setActiveTab('expenses')}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'expenses' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Operational Expenses
        </button>
        <button
          onClick={() => setActiveTab('gst')}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'gst' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          GST & Compliance (TN 33)
        </button>
      </div>

      {/* Table Content */}
      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3">Invoice #</th>
              <th className="px-6 py-3">Client Name</th>
              <th className="px-6 py-3">Taxable Value</th>
              <th className="px-6 py-3">GST (18%)</th>
              <th className="px-6 py-3">Total Amount</th>
              <th className="px-6 py-3">Due Date</th>
              <th className="px-6 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {invoicesList.map((inv) => (
              <tr key={inv.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4 font-mono font-medium text-primary">{inv.invoiceNumber}</td>
                <td className="px-6 py-4 font-medium text-gray-900">{inv.clientName}</td>
                <td className="px-6 py-4 text-gray-700 font-mono">{inv.amount}</td>
                <td className="px-6 py-4 text-gray-500 font-mono text-xs">{inv.gstAmount}</td>
                <td className="px-6 py-4 text-gray-900 font-mono font-semibold">{inv.total}</td>
                <td className="px-6 py-4 text-gray-600">{inv.dueDate}</td>
                <td className="px-6 py-4">
                  <span
                    className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      inv.status === 'PAID'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : inv.status === 'PENDING'
                        ? 'bg-amber-50 text-amber-700 border border-amber-200'
                        : 'bg-rose-50 text-rose-700 border border-rose-200'
                    }`}
                  >
                    {inv.status === 'PAID' ? (
                      <CheckCircle className="w-3 h-3" />
                    ) : (
                      <AlertCircle className="w-3 h-3" />
                    )}
                    <span>{inv.status}</span>
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Create Invoice Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy/40 backdrop-blur-xs">
          <div className="bg-white rounded-lg border border-border shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <h3 className="text-base font-bold text-navy">Generate New Client Invoice</h3>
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
                <label className="block text-xs font-semibold text-text-main mb-1">Taxable Amount (₹ INR)</label>
                <input 
                  type="number" 
                  required
                  placeholder="250000" 
                  value={newInv.amount}
                  onChange={(e) => setNewInv({ ...newInv, amount: e.target.value })}
                  className="w-full text-xs p-2 border border-border rounded focus:outline-none focus:ring-1 focus:ring-primary"
                />
                <span className="text-[10px] text-text-muted mt-1 block">18% GST (CGST 9% + SGST 9%) will be calculated automatically.</span>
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
                  className="px-4 py-1.5 text-xs bg-primary hover:bg-primary-hover text-white rounded font-semibold shadow-xs"
                >
                  Confirm &amp; Issue
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
