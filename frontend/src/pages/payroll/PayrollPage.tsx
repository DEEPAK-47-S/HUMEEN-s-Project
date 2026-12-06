import React, { useEffect, useState } from 'react';
import { CreditCard, Download, CheckCircle2, Clock, ShieldAlert, ArrowUpRight, DollarSign } from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';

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
  const { user } = useAuthStore();
  const isPayrollAdmin = Boolean(
    (user?.roles || []).some((r) =>
      ['Founder', 'Super Admin', 'Branch Manager', 'HR Manager', 'Finance Manager'].includes(r)
    )
  );
  const [month, setMonth] = useState('November 2026');
  const [isProcessing, setIsProcessing] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  const [salariesList, setSalariesList] = useState<EmployeeSalary[]>([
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
      status: 'PAID',
    },
  ]);

  const handleRunPayroll = () => {
    setIsProcessing(true);
    setTimeout(() => {
      setIsProcessing(false);
      setNotification(`Payroll cycle for ${month} executed and direct bank files generated!`);
      setTimeout(() => setNotification(null), 3500);
    }, 800);
  };

  const [myPayslips, setMyPayslips] = useState<Array<{ cycle_id: number; month: string; status: string; published_at?: string }>>([]);
  const [myPayslipsLoading, setMyPayslipsLoading] = useState(false);
  const [cycles, setCycles] = useState<Array<{
    id: string;
    month: string;
    branch_id?: string | null;
    status: string;
    employee_count?: number;
    total_net?: string;
    utr?: string | null;
    employees?: Array<{
      employee_code: string;
      name: string;
      net_payable: string;
      payment_status: string;
      utr?: string | null;
      recorded_by?: string | null;
      verified_by?: string | null;
      payslip_published?: boolean;
    }>;
  }>>([]);
  const [cyclesLoading, setCyclesLoading] = useState(false);

  const loadCycles = () => {
    if (!isPayrollAdmin) return;
    setCyclesLoading(true);
    api
      .get('/hr/payroll/cycles')
      .then((res) => setCycles(Array.isArray(res.data?.items) ? res.data.items : []))
      .catch(() => setCycles([]))
      .finally(() => setCyclesLoading(false));
  };

  useEffect(() => {
    if (isPayrollAdmin) {
      loadCycles();
      return;
    }
    let active = true;
    setMyPayslipsLoading(true);
    api
      .get('/hr/payroll/my-payslips')
      .then((res) => {
        if (!active) return;
        setMyPayslips(Array.isArray(res.data?.items) ? res.data.items : []);
      })
      .catch(() => {
        if (!active) return;
        setMyPayslips([]);
      })
      .finally(() => {
        if (active) setMyPayslipsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [isPayrollAdmin]);

  if (!isPayrollAdmin) {
    return (
      <div className="space-y-6">
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs">
          <h1 className="text-xl font-bold text-navy flex items-center space-x-2">
            <CreditCard className="w-5 h-5 text-primary" />
            <span>My Payslips &amp; Salary</span>
          </h1>
          <p className="text-xs text-text-muted mt-1">
            Personal salary statements for <strong>{user?.email}</strong>. Company-wide payroll is restricted to HR, Finance, and Management.
          </p>
          {myPayslipsLoading ? (
            <div className="mt-4 p-4 rounded-lg bg-surface-secondary border border-border text-xs text-text-muted">
              Loading published payslips...
            </div>
          ) : myPayslips.length === 0 ? (
            <div className="mt-4 p-4 rounded-lg bg-surface-secondary border border-border text-sm text-text-muted">
              Payslip not yet published
            </div>
          ) : (
            <div className="mt-4 space-y-3">
              {myPayslips.map((slip) => (
                <div
                  key={slip.cycle_id}
                  className="p-4 rounded-lg bg-surface-secondary border border-border flex items-center justify-between"
                >
                  <div>
                    <div className="text-sm font-semibold text-navy">{user?.email}</div>
                    <div className="text-xs text-text-muted">
                      Pay Period: {slip.month} • Status: {slip.status}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={async () => {
                      setNotification('Downloading your Payslip PDF...');
                      try {
                        const res = await api.get(`/hr/payroll/payslip/${encodeURIComponent(user?.email || 'self')}/pdf`, {
                          params: { month: slip.month },
                          responseType: 'blob',
                        });
                  const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = `Humeen_Payslip_${slip.month.replace(/\s+/g, '_')}.pdf`;
                  document.body.appendChild(a);
                  a.click();
                  a.remove();
                  window.URL.revokeObjectURL(url);
                  setNotification('Payslip PDF downloaded.');
                } catch {
                  setNotification('Unable to download Payslip PDF right now.');
                }
              }}
              className="px-3 py-1.5 rounded-lg bg-primary text-white text-xs font-semibold flex items-center space-x-1.5 hover:bg-primary-hover"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download My Payslip</span>
            </button>
          </div>
              ))}
            </div>
          )}
          {notification && (
            <div className="mt-3 p-2.5 rounded-lg bg-emerald-50 text-emerald-700 text-xs font-medium">
              {notification}
            </div>
          )}
        </div>
      </div>
    );
  }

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
          <button 
            type="button"
            disabled={isProcessing}
            onClick={handleRunPayroll}
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm disabled:opacity-50"
          >
            <span>{isProcessing ? 'Processing Cycle...' : 'Run Payroll Cycle'}</span>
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
          <div className="text-xs font-semibold text-text-muted uppercase">Total Net Payroll</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">₹24,85,000</div>
          <div className="text-xs text-text-muted mt-1">For {salariesList.length + 35} active employees</div>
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

      {/* Employer-Controlled Payroll Cycles */}
      <div className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-navy">Payroll Runs &amp; Approval Workflow</h2>
            <p className="text-xs text-text-muted">Create branch-scoped payroll runs, submit for approval, record verified payments, and publish official payslips.</p>
          </div>
          <button
            type="button"
            onClick={async () => {
              try {
                await api.post('/hr/payroll/cycles', { month });
                setNotification(`Created payroll run for ${month}.`);
                loadCycles();
              } catch {
                setNotification('Unable to create payroll run.');
              }
            }}
            className="px-3 py-1.5 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-primary-hover"
          >
            Create Payroll ({month})
          </button>
        </div>
        {cyclesLoading ? (
          <div className="text-xs text-text-muted">Loading payroll cycles...</div>
        ) : cycles.length === 0 ? (
          <div className="text-xs text-text-muted">No payroll cycles created yet.</div>
        ) : (
          <div className="space-y-2">
            {cycles.slice(0, 5).map((c) => {
              const nextMap: Record<string, { label: string; target: string } | undefined> = {
                DRAFT: { label: 'Submit to HR Review', target: 'UNDER_HR_REVIEW' },
                UNDER_HR_REVIEW: { label: 'Submit to Finance Review', target: 'UNDER_FINANCE_REVIEW' },
                UNDER_FINANCE_REVIEW: { label: 'Approve Payroll', target: 'APPROVED' },
                PAID: { label: 'Publish & Notify', target: 'PAYSLIPS_PUBLISHED' },
              };
              const nextAction = nextMap[c.status];
              return (
                <div key={c.id} className="p-3 rounded-lg bg-surface-secondary border border-border flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold text-navy">{c.month} • <span className="text-primary">{c.status}</span></div>
                    <div className="text-xs text-text-muted">
                      ID: {c.id} • Employees: {c.employee_count ?? 0} • Net: ₹{c.total_net ?? '0.00'}{c.utr ? ` • UTR: ${c.utr}` : ''}
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    {nextAction && (
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await api.post(`/hr/payroll/cycles/${c.id}/transition`, { target_status: nextAction.target });
                            setNotification(`Cycle ${c.id} moved to ${nextAction.target}.`);
                            loadCycles();
                          } catch {
                            setNotification(`Failed to transition ${c.id}.`);
                          }
                        }}
                        className="px-2.5 py-1 rounded bg-navy text-white text-xs font-semibold hover:opacity-90"
                      >
                        {nextAction.label}
                      </button>
                    )}
                    {(c.status === 'APPROVED' || c.status === 'PARTIALLY_PAID' || c.status === 'PAID') && (
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await api.post(`/hr/payroll/cycles/${c.id}/publish`, {});
                            setNotification(`Published verified payslips for ${c.id}.`);
                            loadCycles();
                          } catch {
                            setNotification(`No verified PAID employees ready to publish in ${c.id}.`);
                          }
                        }}
                        className="px-2.5 py-1 rounded bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700"
                      >
                        Publish Verified Payslips
                      </button>
                    )}
                  </div>
                  {(c.status === 'APPROVED' || c.status === 'PARTIALLY_PAID' || c.status === 'PAID') && Array.isArray(c.employees) && c.employees.length > 0 && (
                    <div className="w-full mt-2 pt-2 border-t border-border space-y-1.5">
                      {c.employees.map((emp) => (
                        <div key={emp.employee_code} className="flex flex-wrap items-center justify-between gap-2 text-xs bg-white p-2 rounded border border-border">
                          <div>
                            <span className="font-semibold text-navy">{emp.name}</span> ({emp.employee_code}) • ₹{emp.net_payable} • <span className="font-medium text-primary">{emp.payment_status}</span>
                            {emp.utr ? ` • UTR: ${emp.utr}` : ''}
                            {emp.payslip_published ? ' • Published' : ''}
                          </div>
                          <div className="flex items-center space-x-1.5">
                            {emp.payment_status === 'PENDING' && (
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await api.post(`/hr/payroll/cycles/${c.id}/payments`, {
                                      employee_code: emp.employee_code,
                                      payment_status: 'PROCESSING',
                                      utr: `UTR-${emp.employee_code}-${Date.now()}`,
                                    });
                                    setNotification(`Recorded PROCESSING payment for ${emp.employee_code}.`);
                                    loadCycles();
                                  } catch {
                                    setNotification(`Failed to record payment for ${emp.employee_code}.`);
                                  }
                                }}
                                className="px-2 py-0.5 rounded bg-amber-600 text-white font-semibold hover:bg-amber-700"
                              >
                                Record Payment
                              </button>
                            )}
                            {emp.payment_status === 'PROCESSING' && (
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await api.post(`/hr/payroll/cycles/${c.id}/payments/verify`, {
                                      employee_code: emp.employee_code,
                                    });
                                    setNotification(`Verified PAID for ${emp.employee_code}.`);
                                    loadCycles();
                                  } catch {
                                    setNotification(`Verification failed for ${emp.employee_code} (maker-checker enforced).`);
                                  }
                                }}
                                className="px-2 py-0.5 rounded bg-emerald-600 text-white font-semibold hover:bg-emerald-700"
                              >
                                Verify Payment
                              </button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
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
            {salariesList.map((s) => (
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
                  <button 
                    type="button"
                    onClick={async () => {
                      try {
                        const res = await api.get(`/api/v1/hr/payroll/payslip/${encodeURIComponent(s.code)}/pdf`, {
                          params: {
                            basic: s.basic,
                            hra: s.hra,
                            allowance: s.allowance,
                            deductions: s.deductions,
                          },
                          responseType: 'blob',
                        });
                        const blob = new Blob([res.data], { type: 'application/pdf' });
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = `Payslip_${s.code}.pdf`;
                        document.body.appendChild(a);
                        a.click();
                        document.body.removeChild(a);
                        URL.revokeObjectURL(url);
                        setNotification(`Payslip PDF for ${s.name} (${s.code}) downloaded.`);
                      } catch {
                        setNotification(`Failed to download Payslip PDF for ${s.code}.`);
                      }
                      setTimeout(() => setNotification(null), 3000);
                    }}
                    className="text-xs font-semibold text-primary hover:text-primary-hover inline-flex items-center space-x-1 transition-colors"
                  >
                    <Download className="w-3.5 h-3.5" />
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
