import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { Employee, Branch } from '../types';
import { useAuthStore } from '../stores/authStore';
import { Users, Mail, Phone, Building2, UserPlus, Search, X, CheckCircle2, ShieldCheck, Eye, EyeOff, Printer, FileDown } from 'lucide-react';
import { extractErrorMessage } from '../utils/errors';

export const EmployeesPage: React.FC = () => {
  const { activeBranchId, user } = useAuthStore();
  const canRegisterEmployee = Boolean(
    user?.roles?.some(r => ['Founder', 'Super Admin', 'HR Manager', 'Branch Manager'].includes(r))
  );
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);
  const [selectedEmp, setSelectedEmp] = useState<any | null>(null);
  const [emp360, setEmp360] = useState<any | null>(null);
  const [empDocs, setEmpDocs] = useState<any[]>([]);
  const [docType, setDocType] = useState('Offer Letter');
  const [docName, setDocName] = useState('');
  const [docFile, setDocFile] = useState<File | null>(null);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [hrReports20, setHrReports20] = useState<any | null>(null);
  const [showHrReports, setShowHrReports] = useState(false);
  const [successAlert, setSuccessAlert] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'personal' | 'parents' | 'address' | 'identity' | 'bank' | 'contract'>('personal');
  const [createLoginAccount, setCreateLoginAccount] = useState(true);
  const [loginUsername, setLoginUsername] = useState('');
  const [tempPassword, setTempPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [roleName, setRoleName] = useState('Employee');

  // Preview state for auto-generated IDs
  const [idPreview, setIdPreview] = useState<{ code: string; login: string }>({ code: 'CH-000001', login: 'user@humeench.com' });

  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    email: '',
    personal_email: '',
    phone: '',
    branch_id: '',
    department_id: '',
    work_mode: 'On-site',
    employment_type: 'Full-Time',
    father_name: '',
    mother_name: '',
    guardian_name: '',
    guardian_phone: '',
    current_address_line: '',
    current_city: 'Chennai',
    current_state: 'Tamil Nadu',
    current_pincode: '',
    pan_number: '',
    aadhaar_masked: '',
    passport_number: '',
    bank_name: '',
    bank_account_number: '',
    bank_ifsc: '',
    highest_qualification: 'B.Tech / B.E',
    total_experience_years: '2.0',
    contract_title: 'Full-Time Employment Agreement',
    notice_period_days: 30,
  });

  const loadData = () => {
    setLoading(true);
    Promise.all([
      api.get<Employee[]>('/employees'),
      api.get<Branch[]>('/branches'),
      api.get<any[]>('/employees/me/notifications').catch(() => ({ data: [] })),
    ])
      .then(([empRes, branchRes, notifRes]) => {
        setEmployees(empRes.data);
        setBranches(branchRes.data);
        setNotifications(notifRes.data || []);
        if (branchRes.data.length > 0 && !form.branch_id) {
          setForm(prev => ({ ...prev, branch_id: branchRes.data[0].id }));
        }
      })
      .catch((err) => console.error("Error loading employees:", err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, [activeBranchId]);

  // Update preview whenever name or branch changes
  useEffect(() => {
    if (form.first_name.trim()) {
      const selectedBranch = branches.find(b => b.id === form.branch_id);
      const branchCode = selectedBranch?.code || 'CH';
      api.post('/employees/preview-id', {
        branch_id: form.branch_id || branchCode,
        first_name: form.first_name,
        last_name: form.last_name || 'Staff'
      })
      .then(res => {
        setIdPreview({
          code: res.data.generated_employee_id,
          login: res.data.generated_login_identifier
        });
      })
      .catch(() => {
        const pfx = branchCode.startsWith('CH') ? 'CH' : 'CBE';
        const clean = form.first_name.toLowerCase().replace(/[^a-z0-9]/g, '');
        setIdPreview({
          code: `${pfx}-000001`,
          login: `${clean}@humeen${pfx.toLowerCase()}.com`
        });
      });
    }
  }, [form.first_name, form.last_name, form.branch_id, branches]);

  const branchMap = new Map(branches.map(b => [b.id, b.name]));

  const handleAddEmployee = async (e: React.FormEvent) => {
    e.preventDefault();
    if (createLoginAccount) {
      if (tempPassword.length < 8) {
        alert('Temporary password must be at least 8 characters.');
        return;
      }
      if (tempPassword !== confirmPassword) {
        alert('Temporary password and Confirm password do not match.');
        return;
      }
    }
    try {
      const effectiveEmail = form.email || idPreview.login;
      const effectiveLogin = (loginUsername || effectiveEmail).trim().toLowerCase();
      await api.post('/employees', {
        ...form,
        email: effectiveEmail,
        employee_code: idPreview.code,
        login_identifier: idPreview.login,
        branch_id: form.branch_id || (branches[0]?.id || null),
        create_login_account: createLoginAccount,
        login_username: createLoginAccount ? effectiveLogin : undefined,
        password: createLoginAccount ? tempPassword : undefined,
        role_name: createLoginAccount ? roleName : undefined,
      });
      setShowAddModal(false);
      setSuccessAlert(
        createLoginAccount
          ? `Staff member ${form.first_name} ${form.last_name} onboarded as ${idPreview.code}. Login: ${effectiveLogin} | Temp Password: ${tempPassword} (save now, shown once)`
          : `Staff member ${form.first_name} ${form.last_name} onboarded as ${idPreview.code} (${idPreview.login})!`
      );
      setTempPassword('');
      setConfirmPassword('');
      setLoginUsername('');
      setTimeout(() => setSuccessAlert(null), 15000);
      loadData();
    } catch (err: any) {
      const errMsg = extractErrorMessage(err);
      alert(`Registration failed: ${errMsg}`);
    }
  };

  const handlePrintProfile = () => {
    window.print();
  };

  const filteredEmployees = employees.filter((emp) => {
    const full = `${emp.first_name} ${emp.last_name} ${emp.email} ${emp.employee_code} ${emp.login_identifier || ''}`.toLowerCase();
    return full.includes(searchTerm.toLowerCase());
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-border rounded-xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-navy flex items-center space-x-2">
            <Users className="w-5 h-5 text-primary" />
            <span>Employee Master Directory & HRMS</span>
          </h1>
          <p className="text-xs text-text-muted mt-1">
            Chennai (`CH`) & Coimbatore (`CBE`) enterprise multi-branch staff profiles, UIDAI/DPDP-compliant identity, and dynamic onboarding.
          </p>
        </div>

        {canRegisterEmployee && (
          <div className="flex items-center space-x-2">
            <button
              type="button"
              onClick={async () => {
                if (!hrReports20) {
                  const res = await api.get('/hr/analytics/reports/all-20');
                  setHrReports20(res.data);
                }
                setShowHrReports((v) => !v);
              }}
              className="inline-flex items-center space-x-2 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 px-3 py-2 rounded-lg text-xs font-semibold transition-colors"
            >
              <span>{showHrReports ? 'Hide 20 HR Reports' : '20 HR Reports'}</span>
            </button>
            <button 
              onClick={() => setShowAddModal(true)}
              className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-xs font-semibold shadow-xs transition-colors"
            >
              <UserPlus className="w-4 h-4" />
              <span>New Employee Master Registration</span>
            </button>
          </div>
        )}
      </div>

      {showHrReports && hrReports20 && (
        <div className="bg-white border border-border rounded-xl p-5 space-y-3">
          <h2 className="text-sm font-bold text-navy">20 Database-Backed HR Reports</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {Object.entries(hrReports20).map(([k, v]: [string, any]) => (
              <div key={k} className="border border-border rounded-lg p-3 text-xs">
                <div className="font-bold text-navy uppercase text-[11px] mb-1">{k.replace(/_/g, ' ')}</div>
                <div className="space-y-1 text-xs">
                  {v && typeof v === 'object' ? (
                    Object.entries(v).map(([rk, rv]) => (
                      <div key={rk} className="flex items-center justify-between py-0.5 border-b border-border/50 last:border-0">
                        <span className="text-text-muted capitalize">{rk.replace(/_/g, ' ')}</span>
                        <span className="font-semibold text-navy">{typeof rv === 'object' ? JSON.stringify(rv) : String(rv)}</span>
                      </div>
                    ))
                  ) : (
                    <div className="font-semibold text-navy">{String(v)}</div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {successAlert && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-xs font-semibold flex items-center space-x-2 animate-fadeIn">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span>{successAlert}</span>
        </div>
      )}

      {/* Employee Notifications Bar */}
      <div className="bg-white border border-border rounded-xl p-3 text-xs space-y-2">
        <div className="flex items-center justify-between">
          <span className="font-bold text-navy">
            My Notifications ({notifications.filter((n) => !n.is_read).length} unread)
          </span>
          {notifications.some((n) => !n.is_read) && (
            <button
              type="button"
              onClick={async () => {
                await api.patch('/employees/me/notifications/read-all');
                setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
              }}
              className="text-primary font-semibold hover:underline"
            >
              Mark all as read
            </button>
          )}
        </div>
        {notifications.length === 0 ? (
          <p className="text-text-muted">No notifications yet.</p>
        ) : (
          <div className="max-h-28 overflow-y-auto space-y-1">
            {notifications.slice(0, 5).map((n) => (
              <div key={n.id} className={`flex items-center justify-between p-1.5 rounded border ${n.is_read ? 'bg-gray-50 border-border' : 'bg-blue-50/50 border-blue-200'}`}>
                <div>
                  <span className="font-semibold text-navy">{n.title}</span>
                  {n.message && <span className="text-text-muted"> — {n.message}</span>}
                </div>
                {!n.is_read && (
                  <button
                    type="button"
                    onClick={async () => {
                      await api.patch(`/employees/me/notifications/${n.id}/read`);
                      setNotifications((prev) => prev.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)));
                    }}
                    className="text-primary hover:underline ml-2 shrink-0"
                  >
                    Mark read
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Filter and Search */}
      <div className="flex items-center justify-between bg-white border border-border rounded-xl p-4 shadow-xs">
        <div className="relative w-full max-w-sm">
          <Search className="w-4 h-4 text-text-subtle absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by name, login ID, or code..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-4 py-2 border border-border rounded-lg text-xs focus:outline-hidden focus:ring-1 focus:ring-primary"
          />
        </div>
        <div className="text-xs font-semibold text-text-muted">
          Total Employees: <span className="text-navy font-bold">{filteredEmployees.length}</span>
        </div>
      </div>

      {/* Employees Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredEmployees.map((emp) => (
          <div key={emp.id} className="bg-white border border-border rounded-xl p-5 shadow-xs hover:border-primary/50 transition-colors flex flex-col justify-between">
            <div className="space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-bold text-navy text-sm">{emp.first_name} {emp.last_name}</h3>
                  <div className="flex items-center space-x-2 mt-0.5">
                    <span className="font-mono text-[11px] font-bold px-2 py-0.5 bg-primary/10 text-primary rounded-md">
                      {emp.employee_code}
                    </span>
                    <span className="text-[11px] text-text-muted">
                      {emp.branch_id ? (branchMap.get(emp.branch_id) || 'Chennai HQ') : 'Chennai HQ'}
                    </span>
                  </div>
                </div>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                  emp.status === 'Active' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-slate-100 text-slate-700'
                }`}>
                  {emp.status}
                </span>
              </div>

              <div className="space-y-1.5 text-xs text-text-muted">
                <div className="flex items-center space-x-2">
                  <Mail className="w-3.5 h-3.5 text-text-subtle" />
                  <span className="truncate text-navy font-mono text-[11px]">{emp.login_identifier || emp.email}</span>
                </div>
                <div className="flex items-center space-x-2">
                  <Phone className="w-3.5 h-3.5 text-text-subtle" />
                  <span>{emp.phone || '+91 Unspecified'}</span>
                </div>
                <div className="flex items-center space-x-2">
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
                  <span className="text-[11px] text-emerald-700">PAN: {emp.profile?.pan_number || '****'} | Bank: {emp.profile?.bank_account_number || '****'}</span>
                </div>
              </div>
            </div>

            <div className="pt-4 mt-4 border-t border-border flex items-center justify-between">
              <span className="text-[10px] text-text-subtle">
                Joined: {emp.date_of_joining ? String(emp.date_of_joining) : '2026-11-30'}
              </span>
              <div className="flex items-center space-x-2">
                <button
                  type="button"
                  onClick={async () => {
                    const res = await api.get(`/employees/${emp.id}/360`);
                    setEmp360(res.data);
                  }}
                  className="text-[11px] font-semibold px-2 py-1 bg-indigo-50 text-indigo-700 rounded hover:bg-indigo-100"
                >
                  360° View
                </button>
                {canRegisterEmployee && emp.status !== 'Exited' && (
                  <button
                    type="button"
                    onClick={async () => {
                      await api.post(`/employees/${emp.id}/exit`, { exit_reason: 'Resignation' });
                      setSuccessAlert(`${emp.first_name} marked Exited.`);
                      setTimeout(() => setSuccessAlert(null), 3000);
                      setEmployees((prev) => prev.map((e) => (e.id === emp.id ? { ...e, status: 'Exited' } : e)));
                    }}
                    className="text-[11px] font-semibold px-2 py-1 bg-red-50 text-red-700 rounded hover:bg-red-100"
                  >
                    Exit
                  </button>
                )}
                <button
                  onClick={() => setSelectedEmp(emp)}
                  className="text-xs font-semibold text-primary hover:text-primary-hover transition-colors"
                >
                  View Full Master Profile &rarr;
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* 13-Section Multi-Step Registration Wizard Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-navy/40 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="bg-white rounded-xl border border-border max-w-3xl w-full p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div>
                <h2 className="text-base font-bold text-navy flex items-center space-x-2">
                  <UserPlus className="w-5 h-5 text-primary" />
                  <span>Comprehensive Employee Master Profile Wizard</span>
                </h2>
                <p className="text-xs text-text-muted">
                  Sections A through M with automated branch sequence and login identifier generation.
                </p>
              </div>
              <button onClick={() => setShowAddModal(false)} className="text-text-subtle hover:text-text-main">
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Generated Identifiers Banner */}
            <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg flex items-center justify-between text-xs">
              <div>
                <span className="font-semibold text-blue-900">Branch Employee ID: </span>
                <span className="font-mono font-bold text-blue-700 bg-white px-2 py-0.5 rounded border border-blue-200">{idPreview.code}</span>
              </div>
              <div>
                <span className="font-semibold text-blue-900">Internal Login Identifier: </span>
                <span className="font-mono font-bold text-blue-700 bg-white px-2 py-0.5 rounded border border-blue-200">{idPreview.login}</span>
              </div>
            </div>

            {/* Wizard Navigation Tabs */}
            <div className="flex space-x-2 border-b border-border text-xs overflow-x-auto pb-1">
              {[
                { id: 'personal', label: 'A: Personal' },
                { id: 'parents', label: 'B: Parents/Guardian' },
                { id: 'address', label: 'C: Address' },
                { id: 'identity', label: 'D: Government Identity' },
                { id: 'bank', label: 'E: Bank & Salary' },
                { id: 'contract', label: 'K: Contract/Bond' },
              ].map(tab => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`px-3 py-1.5 rounded-t-lg font-bold border-b-2 transition-colors ${
                    activeTab === tab.id
                      ? 'border-primary text-primary bg-primary/5'
                      : 'border-transparent text-text-muted hover:text-navy'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <form onSubmit={handleAddEmployee} className="space-y-4 text-xs">
              {activeTab === 'personal' && (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">First Name *</label>
                      <input
                        type="text"
                        required
                        value={form.first_name}
                        onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="e.g. Deepak"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Last Name *</label>
                      <input
                        type="text"
                        required
                        value={form.last_name}
                        onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="e.g. S"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Assigned Branch *</label>
                      <select
                        value={form.branch_id}
                        onChange={(e) => setForm({ ...form, branch_id: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg bg-white"
                      >
                        {branches.map(b => (
                          <option key={b.id} value={b.id}>{b.name} ({b.code})</option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Work Mode</label>
                      <select
                        value={form.work_mode}
                        onChange={(e) => setForm({ ...form, work_mode: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg bg-white"
                      >
                        <option value="On-site">On-site</option>
                        <option value="Hybrid">Hybrid</option>
                        <option value="Remote">Remote</option>
                      </select>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Official Email (Auto-filled / Custom)</label>
                      <input
                        type="email"
                        value={form.email || idPreview.login}
                        onChange={(e) => setForm({ ...form, email: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg font-mono bg-slate-50"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Primary Contact Phone *</label>
                      <input
                        type="text"
                        required
                        value={form.phone}
                        onChange={(e) => setForm({ ...form, phone: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="+91 98765 43210"
                      />
                    </div>
                  </div>
                  {/* Login Account Details */}
                  <div className="mt-4 p-3.5 bg-slate-50 border border-border rounded-xl space-y-3">
                    <div className="flex items-center justify-between">
                      <label className="flex items-center space-x-2 font-bold text-navy cursor-pointer">
                        <input
                          type="checkbox"
                          checked={createLoginAccount}
                          onChange={(e) => setCreateLoginAccount(e.target.checked)}
                          className="rounded border-border text-primary"
                        />
                        <span>Create Login Account (Portal Access)</span>
                      </label>
                      {createLoginAccount && (
                        <button
                          type="button"
                          onClick={() => {
                            const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789!@#$';
                            let pw = '';
                            for (let i = 0; i < 12; i++) pw += chars[Math.floor(Math.random() * chars.length)];
                            setTempPassword(pw);
                            setConfirmPassword(pw);
                            setShowPassword(true);
                          }}
                          className="text-[11px] font-semibold text-primary hover:underline"
                        >
                          Generate Secure Password
                        </button>
                      )}
                    </div>
                    {createLoginAccount && (
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="block font-semibold mb-1 text-navy">Login Username / Email</label>
                          <input
                            type="text"
                            value={loginUsername}
                            onChange={(e) => setLoginUsername(e.target.value)}
                            placeholder={form.email || idPreview.login}
                            className="w-full px-3 py-2 border border-border rounded-lg bg-white"
                          />
                        </div>
                        <div>
                          <label className="block font-semibold mb-1 text-navy">Employee Role</label>
                          <select
                            value={roleName}
                            onChange={(e) => setRoleName(e.target.value)}
                            className="w-full px-3 py-2 border border-border rounded-lg bg-white"
                          >
                            <option value="Employee">Employee</option>
                            <option value="Team Lead">Team Lead</option>
                            <option value="Project Manager">Project Manager</option>
                            <option value="Sales Manager">Sales Manager</option>
                            <option value="HR Manager">HR Manager</option>
                            <option value="Finance Manager">Finance Manager</option>
                            <option value="Branch Manager">Branch Manager</option>
                          </select>
                        </div>
                        <div>
                          <label className="block font-semibold mb-1 text-navy">Temporary Password *</label>
                          <div className="relative">
                            <input
                              type={showPassword ? 'text' : 'password'}
                              required={createLoginAccount}
                              minLength={8}
                              value={tempPassword}
                              onChange={(e) => setTempPassword(e.target.value)}
                              placeholder="Min 8 characters"
                              className="w-full px-3 py-2 border border-border rounded-lg bg-white pr-12"
                            />
                            <button
                              type="button"
                              onClick={() => setShowPassword((v) => !v)}
                              className="absolute right-2.5 top-2 text-[11px] font-semibold text-text-muted hover:text-navy"
                            >
                              {showPassword ? 'Hide' : 'Show'}
                            </button>
                          </div>
                        </div>
                        <div>
                          <label className="block font-semibold mb-1 text-navy">Confirm Password *</label>
                          <input
                            type={showPassword ? 'text' : 'password'}
                            required={createLoginAccount}
                            minLength={8}
                            value={confirmPassword}
                            onChange={(e) => setConfirmPassword(e.target.value)}
                            placeholder="Re-enter password"
                            className="w-full px-3 py-2 border border-border rounded-lg bg-white"
                          />
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {activeTab === 'parents' && (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Father's Full Name</label>
                      <input
                        type="text"
                        value={form.father_name}
                        onChange={(e) => setForm({ ...form, father_name: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="Father Name"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Mother's Full Name</label>
                      <input
                        type="text"
                        value={form.mother_name}
                        onChange={(e) => setForm({ ...form, mother_name: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="Mother Name"
                      />
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Guardian Name (Optional)</label>
                      <input
                        type="text"
                        value={form.guardian_name}
                        onChange={(e) => setForm({ ...form, guardian_name: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="Guardian Name"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Emergency Contact Phone</label>
                      <input
                        type="text"
                        value={form.guardian_phone}
                        onChange={(e) => setForm({ ...form, guardian_phone: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="+91 98765 00000"
                      />
                    </div>
                  </div>
                </div>
              )}

              {activeTab === 'address' && (
                <div className="space-y-3">
                  <div>
                    <label className="block font-semibold mb-1 text-navy">Current Address Line</label>
                    <input
                      type="text"
                      value={form.current_address_line}
                      onChange={(e) => setForm({ ...form, current_address_line: e.target.value })}
                      className="w-full px-3 py-2 border border-border rounded-lg"
                      placeholder="Door No, Street Name, Area"
                    />
                  </div>
                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">City</label>
                      <input
                        type="text"
                        value={form.current_city}
                        onChange={(e) => setForm({ ...form, current_city: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">State</label>
                      <input
                        type="text"
                        value={form.current_state}
                        onChange={(e) => setForm({ ...form, current_state: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">PIN Code</label>
                      <input
                        type="text"
                        value={form.current_pincode}
                        onChange={(e) => setForm({ ...form, current_pincode: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="600001"
                      />
                    </div>
                  </div>
                </div>
              )}

              {activeTab === 'identity' && (
                <div className="space-y-3">
                  <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-900 text-xs">
                    <span className="font-bold">UIDAI & DPDP Compliance Notice:</span> Full Aadhaar is NOT mandatory. The first 8 digits are masked by default (`XXXX-XXXX-1234`). All sensitive government IDs are encrypted at rest.
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">PAN Number</label>
                      <input
                        type="text"
                        value={form.pan_number}
                        onChange={(e) => setForm({ ...form, pan_number: e.target.value.toUpperCase() })}
                        className="w-full px-3 py-2 border border-border rounded-lg font-mono"
                        placeholder="ABCDE1234F"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Aadhaar (Optional, Masked)</label>
                      <input
                        type="text"
                        value={form.aadhaar_masked}
                        onChange={(e) => setForm({ ...form, aadhaar_masked: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg font-mono"
                        placeholder="XXXX-XXXX-1234"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block font-semibold mb-1 text-navy">Passport Number (Optional)</label>
                    <input
                      type="text"
                      value={form.passport_number}
                      onChange={(e) => setForm({ ...form, passport_number: e.target.value.toUpperCase() })}
                      className="w-full px-3 py-2 border border-border rounded-lg font-mono"
                      placeholder="J1234567"
                    />
                  </div>
                </div>
              )}

              {activeTab === 'bank' && (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Bank Name</label>
                      <input
                        type="text"
                        value={form.bank_name}
                        onChange={(e) => setForm({ ...form, bank_name: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                        placeholder="HDFC Bank / ICICI Bank"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Bank IFSC Code</label>
                      <input
                        type="text"
                        value={form.bank_ifsc}
                        onChange={(e) => setForm({ ...form, bank_ifsc: e.target.value.toUpperCase() })}
                        className="w-full px-3 py-2 border border-border rounded-lg font-mono"
                        placeholder="HDFC0001234"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block font-semibold mb-1 text-navy">Salary Account Number</label>
                    <input
                      type="text"
                      value={form.bank_account_number}
                      onChange={(e) => setForm({ ...form, bank_account_number: e.target.value })}
                      className="w-full px-3 py-2 border border-border rounded-lg font-mono"
                      placeholder="50100234567890"
                    />
                  </div>
                </div>
              )}

              {activeTab === 'contract' && (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Contract / Agreement Title</label>
                      <input
                        type="text"
                        value={form.contract_title}
                        onChange={(e) => setForm({ ...form, contract_title: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Notice Period (Days)</label>
                      <input
                        type="number"
                        value={form.notice_period_days}
                        onChange={(e) => setForm({ ...form, notice_period_days: Number(e.target.value) })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                      />
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Highest Qualification</label>
                      <input
                        type="text"
                        value={form.highest_qualification}
                        onChange={(e) => setForm({ ...form, highest_qualification: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                      />
                    </div>
                    <div>
                      <label className="block font-semibold mb-1 text-navy">Experience (Years)</label>
                      <input
                        type="text"
                        value={form.total_experience_years}
                        onChange={(e) => setForm({ ...form, total_experience_years: e.target.value })}
                        className="w-full px-3 py-2 border border-border rounded-lg"
                      />
                    </div>
                  </div>
                </div>
              )}

              <div className="flex justify-between items-center pt-4 border-t border-border">
                <span className="text-text-muted text-[11px]">
                  All inputs are validated server-side against MySQL 8.4 schema constraints.
                </span>
                <div className="flex space-x-2">
                  <button
                    type="button"
                    onClick={() => setShowAddModal(false)}
                    className="px-4 py-2 border border-border rounded-lg hover:bg-slate-50 font-medium"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold"
                  >
                    Complete &amp; Submit Master Profile
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Full Master Profile Modal with Native Print Action */}
      {selectedEmp && (
        <div className="fixed inset-0 bg-navy/40 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="bg-white rounded-xl border border-border max-w-2xl w-full p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div>
                <h2 className="text-base font-bold text-navy flex items-center space-x-2">
                  <Users className="w-5 h-5 text-primary" />
                  <span>Employee Full Master Record</span>
                </h2>
                <span className="text-xs text-text-muted font-mono">{selectedEmp.employee_code} | {selectedEmp.login_identifier || selectedEmp.email}</span>
              </div>
              <div className="flex items-center space-x-2">
                <button
                  onClick={handlePrintProfile}
                  className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-navy rounded-lg font-semibold text-xs flex items-center space-x-1"
                >
                  <Printer className="w-4 h-4" />
                  <span>Print Document</span>
                </button>
                <button onClick={() => setSelectedEmp(null)} className="text-text-subtle hover:text-text-main">
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            <div className="space-y-4 text-xs">
              <div className="p-4 bg-slate-50 border border-border rounded-lg flex items-center justify-between">
                <div>
                  <div className="text-sm font-bold text-navy">{selectedEmp.first_name} {selectedEmp.last_name}</div>
                  <div className="text-text-muted">Branch: {selectedEmp.branch_id ? branchMap.get(selectedEmp.branch_id) || 'Chennai' : 'Chennai HQ'}</div>
                </div>
                <div className="text-right">
                  <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 rounded font-bold">{selectedEmp.status}</span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 border border-border rounded-lg space-y-1">
                  <div className="font-bold text-navy border-b pb-1 mb-1">Contact &amp; Account</div>
                  <div>Official Email: <span className="font-mono">{selectedEmp.email}</span></div>
                  <div>Phone: <span>{selectedEmp.phone || 'N/A'}</span></div>
                  <div>Work Mode: <span>{selectedEmp.work_mode || 'On-site'}</span></div>
                </div>
                <div className="p-3 border border-border rounded-lg space-y-1">
                  <div className="font-bold text-navy border-b pb-1 mb-1">Protected Statutory (DPDP Masked)</div>
                  <div>PAN: <span className="font-mono">{selectedEmp.profile?.pan_number || '****'}</span></div>
                  <div>Aadhaar: <span className="font-mono">{selectedEmp.profile?.aadhaar_masked || 'XXXX-XXXX-****'}</span></div>
                  <div>Bank A/C: <span className="font-mono">{selectedEmp.profile?.bank_account_number || '****'}</span></div>
                </div>
              </div>
            </div>

            <div className="flex justify-end pt-3 border-t border-border">
              <button
                onClick={() => setSelectedEmp(null)}
                className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-text-main rounded-lg font-medium text-xs"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
      {emp360 && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-5 space-y-3 text-xs">
            <div className="flex justify-between items-center border-b pb-2">
              <h3 className="text-sm font-bold text-navy">Employee 360° — {emp360.first_name} {emp360.last_name}</h3>
              <button type="button" onClick={() => setEmp360(null)} className="text-text-muted hover:text-navy">Close</button>
            </div>
            <div><span className="font-semibold">Code:</span> {emp360.employee_code}</div>
            <div><span className="font-semibold">Status:</span> {emp360.status}</div>
            <div><span className="font-semibold">Masked PAN:</span> {emp360.masked_pan || 'N/A'}</div>
            <div><span className="font-semibold">Masked Bank:</span> {emp360.masked_bank || 'N/A'}</div>

            <div className="border-t pt-3 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-navy">Employee Documents</span>
                <button
                  type="button"
                  onClick={async () => {
                    const res = await api.get<any[]>(`/employees/${emp360.id}/documents`).catch(() => ({ data: [] }));
                    setEmpDocs(res.data || []);
                  }}
                  className="text-primary underline"
                >
                  Load Documents
                </button>
              </div>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!docFile || !docName.trim()) return;
                  const fd = new FormData();
                  fd.append('document_type', docType);
                  fd.append('document_name', docName.trim());
                  fd.append('file', docFile);
                  await api.post(`/employees/${emp360.id}/documents`, fd, { headers: { 'Content-Type': 'multipart/form-data' } });
                  setDocName('');
                  setDocFile(null);
                  const res = await api.get<any[]>(`/employees/${emp360.id}/documents`).catch(() => ({ data: [] }));
                  setEmpDocs(res.data || []);
                }}
                className="grid grid-cols-1 gap-1.5"
              >
                <select value={docType} onChange={(e) => setDocType(e.target.value)} className="border border-border rounded px-2 py-1">
                  <option value="Offer Letter">Offer Letter</option>
                  <option value="Degree Certificate">Degree Certificate</option>
                  <option value="Aadhaar">Aadhaar (Confidential)</option>
                  <option value="PAN">PAN (Confidential)</option>
                  <option value="Bank">Bank Proof (Confidential)</option>
                </select>
                <input placeholder="Document name" value={docName} onChange={(e) => setDocName(e.target.value)} className="border border-border rounded px-2 py-1" required />
                <input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" onChange={(e) => setDocFile(e.target.files?.[0] || null)} className="text-xs" required />
                <button type="submit" className="px-3 py-1.5 bg-primary text-white rounded font-semibold">Upload Document</button>
              </form>
              <div className="max-h-36 overflow-y-auto space-y-1.5">
                {empDocs.map((d) => (
                  <div key={d.id} className="flex items-center justify-between border border-border rounded p-1.5">
                    <div>
                      <span className="font-semibold">{d.document_name}</span>{' '}
                      <span className="text-text-muted">({d.document_type} · {d.is_verified ? 'Verified' : 'Pending'})</span>
                    </div>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={async () => {
                          const res = await api.get(`/employees/${emp360.id}/documents/${d.id}/download`, { responseType: 'blob' });
                          window.open(URL.createObjectURL(res.data), '_blank');
                        }}
                        className="text-primary underline"
                      >
                        Download
                      </button>
                      {!d.is_verified && (
                        <button
                          type="button"
                          onClick={async () => {
                            await api.patch(`/employees/${emp360.id}/documents/${d.id}/verify`, { status: 'Verified', remarks: 'Verified via UI' });
                            setEmpDocs((prev) => prev.map((x) => (x.id === d.id ? { ...x, is_verified: true } : x)));
                          }}
                          className="text-green-700 underline"
                        >
                          Verify
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={async () => {
                          await api.delete(`/employees/${emp360.id}/documents/${d.id}`);
                          setEmpDocs((prev) => prev.filter((x) => x.id !== d.id));
                        }}
                        className="text-red-600 underline"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
