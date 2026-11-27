import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { Employee, Branch } from '../types';
import { useAuthStore } from '../stores/authStore';
import { Users, Mail, Phone, Building2, UserPlus, Search } from 'lucide-react';

export const EmployeesPage: React.FC = () => {
  const { activeBranchId } = useAuthStore();
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [branches, setBranches] = useState<Branch[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.get<Employee[]>('/employees'),
      api.get<Branch[]>('/branches')
    ])
      .then(([empRes, branchRes]) => {
        setEmployees(empRes.data);
        setBranches(branchRes.data);
      })
      .catch((err) => console.error("Error loading employees:", err))
      .finally(() => setLoading(false));
  }, [activeBranchId]);

  const branchMap = new Map(branches.map(b => [b.id, b.name]));

  const filteredEmployees = employees.filter((emp) => {
    const full = `${emp.first_name} ${emp.last_name} ${emp.email} ${emp.employee_code}`.toLowerCase();
    return full.includes(searchTerm.toLowerCase());
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white border border-border rounded-xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-navy flex items-center space-x-2">
            <Users className="w-5 h-5 text-primary" />
            <span>Employee Directory & HRMS</span>
          </h1>
          <p className="text-xs text-text-muted mt-1">
            Manage staff profiles, department assignments, and multi-branch status.
          </p>
        </div>

        <button className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-xs font-semibold shadow-xs transition-colors">
          <UserPlus className="w-4 h-4" />
          <span>Add Employee</span>
        </button>
      </div>

      {/* Filter and Search */}
      <div className="flex items-center justify-between bg-white border border-border rounded-xl p-4 shadow-xs">
        <div className="relative w-full max-w-sm">
          <Search className="w-4 h-4 text-text-subtle absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by name, email, or code..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-4 py-2 border border-border rounded-lg text-xs focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent"
          />
        </div>
        <div className="text-xs text-text-muted">
          Showing <span className="font-bold text-text-main">{filteredEmployees.length}</span> employees
        </div>
      </div>

      {/* Employees Table */}
      <div className="bg-white border border-border rounded-xl overflow-hidden shadow-xs">
        {loading ? (
          <div className="p-8 text-center text-xs text-text-muted">Loading employees...</div>
        ) : filteredEmployees.length === 0 ? (
          <div className="p-8 text-center text-xs text-text-muted">No employees found in this scope.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary text-text-muted font-semibold uppercase tracking-wider border-b border-border">
                <tr>
                  <th className="py-3 px-4">Code</th>
                  <th className="py-3 px-4">Employee</th>
                  <th className="py-3 px-4">Contact</th>
                  <th className="py-3 px-4">Branch</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filteredEmployees.map((emp) => (
                  <tr key={emp.id} className="hover:bg-surface-secondary/50 transition-colors">
                    <td className="py-3 px-4 font-mono font-semibold text-primary">
                      {emp.employee_code}
                    </td>
                    <td className="py-3 px-4 font-medium text-text-main">
                      {emp.first_name} {emp.last_name}
                    </td>
                    <td className="py-3 px-4 text-text-muted">
                      <div className="flex items-center space-x-1.5">
                        <Mail className="w-3.5 h-3.5 text-text-subtle" />
                        <span>{emp.email}</span>
                      </div>
                      {emp.phone && (
                        <div className="flex items-center space-x-1.5 mt-0.5 text-[11px]">
                          <Phone className="w-3 h-3 text-text-subtle" />
                          <span>{emp.phone}</span>
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <span className="inline-flex items-center space-x-1 bg-slate-100 text-slate-700 px-2 py-0.5 rounded text-[11px] font-medium">
                        <Building2 className="w-3 h-3" />
                        <span>{emp.branch_id ? branchMap.get(emp.branch_id) || 'Assigned' : 'Global'}</span>
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className="inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold bg-green-100 text-green-700">
                        {emp.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button className="text-primary hover:underline font-medium text-xs">
                        View Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
