import React, { useState } from 'react';
import { CreditCard, Download, CheckCircle2, Clock, ShieldAlert, ArrowUpRight, DollarSign } from 'lucide-react';

interface EmployeeSalary {
  id: string;
  name: string;
  code: string;
  role: string;
  branch: string;
  basic: string;
  hra: string;
  allowance: string;
  deductions: string;
  netPay: string;
  status: 'PROCESSED' | 'PENDING_APPROVAL' | 'PAID';
}

export const PayrollPage: React.FC = () => {
  const [month, setMonth] = useState('November 2026');

  const salaries: EmployeeSalary[] = [
    {
      id: 'sal-01',
      name: 'R. Vignesh',
      code: 'HUM-EMP-001',
      role: 'Staff AI Engineer',
      branch: 'Chennai HQ',
      basic: '₹65,000',
      hra: '₹26,000',
      allowance: '₹14,000',
      deductions: '₹7,800 (PF/TDS)',
      netPay: '₹97,200',
      status: 'PAID',
    },
    {
      id: 'sal-02',
      name: 'K. Priya',
      code: 'HUM-EMP-002',
      role: 'Senior Product Designer',
      branch: 'Chennai HQ',
      basic: '₹50,000',
      hra: '₹20,000',
      allowance: '₹10,000',
      deductions: '₹6,000 (PF/TDS)',
      netPay: '₹74,000',
      status: 'PAID',
    },
    {
      id: 'sal-03',
      name: 'M. Soundararajan',
      code: 'HUM-EMP-003',
      role: 'Enterprise Sales Lead',
      branch: 'Coimbatore Hub',
      basic: '₹55,000',
      hra: '₹22,000',
      allowance: '₹15,000',
      deductions: '₹6,600 (PF/TDS)',
      netPay: '₹85,400',
      status: 'PENDING_APPROVAL',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <CreditCard className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Payroll & Salary Management</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Automated monthly payroll calculation, PF/ESI/TDS statutory compliance, and direct bank disbursement.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <select
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            className="text-sm border border-border rounded-lg px-3 py-2 bg-white text-gray-700 font-medium focus:outline-none focus:ring-2 focus:ring-primary/20"
          >
            <option>November 2026</option>
            <option>October 2026</option>
            <option>September 2026</option>
          </select>
          <button className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm">
            <span>Run Payroll Cycle</span>
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Total Net Payroll</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">₹24,85,000</div>
          <div className="text-xs text-text-muted mt-1">For {salaries.length + 35} active employees</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Statutory Deductions</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">₹3,42,000</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">EPF & ESI Challan Generated</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Disbursement Status</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">92% Released</div>
          <div className="text-xs text-text-muted mt-1">Direct NEFT via Corporate Banking</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Pending HR Approvals</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">1 Hold</div>
          <div className="text-xs text-text-muted mt-1">Attendance verification required</div>
        </div>
      </div>

      {/* Payroll Table */}
      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
            <tr>
              <th className="px-6 py-3">Employee</th>
              <th className="px-6 py-3">Branch</th>
              <th className="px-6 py-3">Basic + HRA</th>
              <th className="px-6 py-3">Special Allow.</th>
              <th className="px-6 py-3">Deductions</th>
              <th className="px-6 py-3">Net Payable</th>
              <th className="px-6 py-3">Status</th>
              <th className="px-6 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {salaries.map((s) => (
              <tr key={s.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-6 py-4">
                  <div className="font-medium text-gray-900">{s.name}</div>
                  <div className="text-xs text-gray-500 font-mono">{s.code} • {s.role}</div>
                </td>
                <td className="px-6 py-4 text-gray-600">{s.branch}</td>
                <td className="px-6 py-4 font-mono text-gray-700">{s.basic} + {s.hra}</td>
                <td className="px-6 py-4 font-mono text-gray-700">{s.allowance}</td>
                <td className="px-6 py-4 font-mono text-rose-600 text-xs">{s.deductions}</td>
                <td className="px-6 py-4 font-mono font-bold text-gray-900">{s.netPay}</td>
                <td className="px-6 py-4">
                  <span
                    className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      s.status === 'PAID'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : 'bg-amber-50 text-amber-700 border border-amber-200'
                    }`}
                  >
                    {s.status === 'PAID' ? <CheckCircle2 className="w-3 h-3" /> : <Clock className="w-3 h-3" />}
                    <span>{s.status}</span>
                  </span>
                </td>
                <td className="px-6 py-4 text-right">
                  <button className="text-xs font-medium text-primary hover:underline inline-flex items-center space-x-1">
                    <Download className="w-3 h-3" />
                    <span>Payslip PDF</span>
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
