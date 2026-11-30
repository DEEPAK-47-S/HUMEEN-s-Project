import React, { useState } from 'react';
import { Building2, MapPin, Users, Briefcase, Plus, Shield, CheckCircle, Search } from 'lucide-react';

interface Branch {
  id: string;
  name: string;
  code: string;
  city: string;
  address: string;
  headCount: number;
  departmentsCount: number;
  status: 'ACTIVE' | 'INACTIVE';
  isHq: boolean;
}

interface Department {
  id: string;
  name: string;
  branch: string;
  manager: string;
  headCount: number;
  budgetAllocated: string;
}

export const CompanyManagementPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'branches' | 'departments' | 'designations'>('branches');
  const [searchTerm, setSearchTerm] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [newUnitName, setNewUnitName] = useState('');
  const [newUnitCity, setNewUnitCity] = useState('');

  const handleAddUnit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUnitName) return;
    alert(`Unit "${newUnitName}" in ${newUnitCity || 'Chennai'} registered successfully.`);
    setShowModal(false);
    setNewUnitName('');
    setNewUnitCity('');
  };

  const branches: Branch[] = [
    {
      id: 'br-chn-01',
      name: 'HUMEEN HQ - Chennai',
      code: 'CHN-HQ',
      city: 'Chennai, Tamil Nadu',
      address: 'OMR IT Expressway, Thoraipakkam, Chennai - 600097',
      headCount: 38,
      departmentsCount: 6,
      status: 'ACTIVE',
      isHq: true,
    },
    {
      id: 'br-cbe-02',
      name: 'HUMEEN Regional Hub - Coimbatore',
      code: 'CBE-REG',
      city: 'Coimbatore, Tamil Nadu',
      address: 'Avinashi Road, Peelamedu, Coimbatore - 641004',
      headCount: 24,
      departmentsCount: 4,
      status: 'ACTIVE',
      isHq: false,
    },
  ];

  const departments: Department[] = [
    { id: 'dep-1', name: 'Software & AI Engineering', branch: 'Chennai HQ', manager: 'S. Ramanathan', headCount: 18, budgetAllocated: '₹35,00,000' },
    { id: 'dep-2', name: 'Product & Design', branch: 'Chennai HQ', manager: 'K. Priya', headCount: 6, budgetAllocated: '₹12,00,000' },
    { id: 'dep-3', name: 'Enterprise Sales & Growth', branch: 'Coimbatore', manager: 'M. Vignesh', headCount: 8, budgetAllocated: '₹18,00,000' },
    { id: 'dep-4', name: 'Customer Success & Support', branch: 'Coimbatore', manager: 'A. Soundar', headCount: 10, budgetAllocated: '₹14,00,000' },
    { id: 'dep-5', name: 'People Operations & HR', branch: 'Chennai HQ', manager: 'J. Anitha', headCount: 4, budgetAllocated: '₹8,00,000' },
    { id: 'dep-6', name: 'Finance & Compliance', branch: 'Chennai HQ', manager: 'V. Karthik', headCount: 4, budgetAllocated: '₹10,00,000' },
  ];

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Building2 className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Company & Multi-Branch Architecture</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Configure branches, Chennai HQ & Coimbatore hub isolation, and department hierarchy.
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
        >
          <Plus className="w-4 h-4" />
          <span>Add New Unit</span>
        </button>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Active Branches</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">2 Locations</div>
          <div className="text-xs text-primary font-medium mt-1">Chennai HQ & Coimbatore Hub</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Total Workforce</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">62 Personnel</div>
          <div className="text-xs text-emerald-600 font-medium mt-1">100% Onboarded</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Departments</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">6 Active</div>
          <div className="text-xs text-text-muted mt-1">Cross-branch coverage</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Multi-Tenant Guard</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">Enforced</div>
          <div className="text-xs text-text-muted mt-1">Row-level branch isolation</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center space-x-4 border-b border-border">
        <button
          onClick={() => setActiveTab('branches')}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'branches' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Branches & Units (2)
        </button>
        <button
          onClick={() => setActiveTab('departments')}
          className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
            activeTab === 'departments' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700'
          }`}
        >
          Departments (6)
        </button>
      </div>

      {/* Tab Content */}
      {activeTab === 'branches' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {branches.map((b) => (
            <div key={b.id} className="bg-white border border-border rounded-xl p-6 shadow-xs space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center space-x-2">
                    <h3 className="text-lg font-bold text-gray-900">{b.name}</h3>
                    {b.isHq && (
                      <span className="px-2 py-0.5 bg-blue-100 text-blue-800 text-xs font-semibold rounded-full">
                        Corporate HQ
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-gray-500 font-mono mt-0.5">Code: {b.code}</div>
                </div>
                <span className="px-2.5 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold rounded-full flex items-center space-x-1">
                  <CheckCircle className="w-3 h-3" />
                  <span>{b.status}</span>
                </span>
              </div>

              <div className="flex items-center space-x-2 text-sm text-gray-600">
                <MapPin className="w-4 h-4 text-gray-400 flex-shrink-0" />
                <span>{b.address}</span>
              </div>

              <div className="grid grid-cols-2 gap-3 pt-2 border-t border-border">
                <div className="bg-gray-50 p-3 rounded-lg">
                  <div className="text-xs text-gray-500">Headcount</div>
                  <div className="text-lg font-bold text-gray-900">{b.headCount} Employees</div>
                </div>
                <div className="bg-gray-50 p-3 rounded-lg">
                  <div className="text-xs text-gray-500">Departments</div>
                  <div className="text-lg font-bold text-gray-900">{b.departmentsCount} Units</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'departments' && (
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          <div className="p-4 border-b border-border flex items-center justify-between">
            <div className="relative w-72">
              <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
              <input
                type="text"
                placeholder="Search departments..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-9 pr-4 py-1.5 text-sm border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/20"
              />
            </div>
          </div>
          <table className="w-full text-sm text-left">
            <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
              <tr>
                <th className="px-6 py-3">Department</th>
                <th className="px-6 py-3">Branch Location</th>
                <th className="px-6 py-3">Department Lead</th>
                <th className="px-6 py-3">Headcount</th>
                <th className="px-6 py-3">Annual Budget</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {departments
                .filter((d) => d.name.toLowerCase().includes(searchTerm.toLowerCase()))
                .map((d) => (
                  <tr key={d.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 font-medium text-gray-900">{d.name}</td>
                    <td className="px-6 py-4 text-gray-600">{d.branch}</td>
                    <td className="px-6 py-4 text-gray-600">{d.manager}</td>
                    <td className="px-6 py-4 text-gray-600 font-semibold">{d.headCount}</td>
                    <td className="px-6 py-4 text-gray-900 font-mono font-medium">{d.budgetAllocated}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {showModal && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl space-y-4">
            <h3 className="text-lg font-bold text-gray-900">Add New Company Unit / Branch</h3>
            <form onSubmit={handleAddUnit} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700">Unit / Branch Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Madurai Operations Hub"
                  value={newUnitName}
                  onChange={(e) => setNewUnitName(e.target.value)}
                  className="w-full mt-1 border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700">City & Location</label>
                <input
                  type="text"
                  placeholder="e.g. Madurai, Tamil Nadu"
                  value={newUnitCity}
                  onChange={(e) => setNewUnitCity(e.target.value)}
                  className="w-full mt-1 border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
                />
              </div>
              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 border border-border rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary text-white rounded-lg text-sm font-medium hover:bg-primary-hover"
                >
                  Save Unit
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
