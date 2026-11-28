import React, { useEffect, useState } from 'react';
import { useAuthStore } from '../../stores/authStore';
import { Branch } from '../../types';
import api from '../../services/api';
import { Building2, Bell, LogOut, ShieldCheck, ChevronDown } from 'lucide-react';

export const Navbar: React.FC = () => {
  const { user, activeBranchId, setActiveBranchId, logout } = useAuthStore();
  const [branches, setBranches] = useState<Branch[]>([]);

  useEffect(() => {
    api.get<Branch[]>('/branches')
      .then((res) => setBranches(res.data))
      .catch((err) => console.error("Error fetching branches:", err));
  }, []);

  const isFounder = Boolean(
    user?.roles?.includes('Founder') || user?.roles?.includes('Super Admin')
  );

  return (
    <header className="h-16 bg-white border-b border-border px-6 flex items-center justify-between sticky top-0 z-30">
      {/* Brand & Branch Switcher */}
      <div className="flex items-center space-x-6">
        <div className="flex items-center space-x-2.5">
          <img 
            src="/humeen-logo.svg" 
            alt="HUMEEN OS Emblem" 
            className="w-8 h-8 rounded object-contain border border-blue-100 shadow-2xs" 
          />
          <div>
            <span className="font-bold text-lg tracking-tight text-navy font-serif">HUMEEN</span>
            <span className="text-primary font-bold text-lg ml-1 font-serif">OS</span>
          </div>
        </div>

        {/* Branch Context Selector */}
        <div className="relative">
          <div className="flex items-center space-x-2 bg-surface-secondary px-3 py-1.5 rounded-md border border-border text-sm">
            <Building2 className="w-4 h-4 text-primary" />
            <span className="text-xs text-text-muted font-medium">Branch:</span>
            <select
              value={activeBranchId || 'ALL'}
              disabled={!isFounder}
              onChange={(e) => {
                const val = e.target.value;
                setActiveBranchId(val === 'ALL' ? null : val);
              }}
              className="bg-transparent font-medium text-text-main focus:outline-none cursor-pointer text-sm"
            >
              {isFounder && <option value="ALL">All Branches (Consolidated)</option>}
              {branches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name} ({b.code})
                </option>
              ))}
            </select>
            {!isFounder && (
              <span className="text-[10px] bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded font-medium">
                Assigned
              </span>
            )}
          </div>
        </div>
      </div>

      {/* User Actions & Profile */}
      <div className="flex items-center space-x-4">
        <button
          className="p-2 rounded-lg text-text-muted hover:text-text-main hover:bg-surface-secondary relative transition-colors"
          title="Notifications"
        >
          <Bell className="w-5 h-5" />
          <span className="w-2 h-2 rounded-full bg-primary absolute top-2 right-2"></span>
        </button>

        <div className="h-6 w-px bg-border"></div>

        <div className="flex items-center space-x-3">
          <div className="w-8 h-8 rounded-full bg-blue-100 text-primary font-bold flex items-center justify-center text-sm border border-blue-200">
            {user?.email ? user.email.charAt(0).toUpperCase() : 'U'}
          </div>
          <div className="hidden md:block text-left text-xs">
            <div className="font-semibold text-text-main">{user?.email || 'Authenticated User'}</div>
            <div className="flex items-center space-x-1 text-primary">
              <ShieldCheck className="w-3 h-3" />
              <span>{user?.roles?.[0] || 'Employee'}</span>
            </div>
          </div>

          <button
            onClick={logout}
            className="p-2 rounded-lg text-text-muted hover:text-red-600 hover:bg-red-50 transition-colors"
            title="Logout"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
