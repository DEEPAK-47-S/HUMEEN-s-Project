import React, { useEffect, useState } from 'react';
import { useAuthStore } from '../../stores/authStore';
import { Branch } from '../../types';
import api from '../../services/api';
import { Building2, Bell, LogOut, ShieldCheck, ChevronDown, Moon, Sun } from 'lucide-react';

export const Navbar: React.FC = () => {
  const { user, activeBranchId, setActiveBranchId, logout } = useAuthStore();
  const [branches, setBranches] = useState<Branch[]>([]);

  useEffect(() => {
    api.get<Branch[]>('/branches')
      .then((res) => setBranches(Array.from(new Map(res.data.map((b) => [b.code, b])).values())))
      .catch((err) => console.error("Error fetching branches:", err));
  }, []);

  const isFounder = Boolean(
    user?.roles?.includes('Founder') || user?.roles?.includes('Super Admin')
  );

  const [showNotifs, setShowNotifs] = useState(false);
  const [darkMode, setDarkMode] = useState<boolean>(() => localStorage.getItem('humeen_dark_mode') === 'true');

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
    localStorage.setItem('humeen_dark_mode', String(darkMode));
  }, [darkMode]);
  const roleLabel = user?.roles?.[0] || 'Employee';
  const roleNotifications = [
    { id: 'n1', title: 'Workspace Session Active', detail: `Signed in as ${roleLabel}`, time: 'Just now' },
    { id: 'n2', title: 'HUMEEN OS Q4 Milestone', detail: 'New announcement in #announcements', time: 'Today' },
    ...(isFounder
      ? [{ id: 'n3', title: 'Founder Analytics Ready', detail: 'Daily/Monthly/Yearly & As-Of Timeline live', time: 'Today' }]
      : []),
  ];

  return (
    <header className="h-16 bg-white dark:bg-slate-900 border-b border-border dark:border-slate-800 px-3 sm:px-6 flex items-center justify-between sticky top-0 z-30 transition-colors">
      {/* Brand & Branch Switcher */}
      <div className="flex items-center space-x-2 sm:space-x-6 min-w-0">
        <div className="flex items-center space-x-2.5">
          <img 
            src="/humeen-logo.png" 
            alt="HUMEEN OS Emblem" 
            className="w-8 h-8 object-contain" 
          />
          <div>
            <span className="font-extrabold text-lg tracking-tight text-navy">HUMEEN</span>
            <span className="text-primary font-extrabold text-lg ml-1">OS</span>
          </div>
        </div>

        {/* Branch Context Selector */}
        <div className="relative min-w-0">
          <div className="flex items-center space-x-1.5 sm:space-x-2 bg-surface-secondary px-2 sm:px-3 py-1.5 rounded-md border border-border text-xs sm:text-sm">
            <Building2 className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-primary flex-shrink-0" />
            <span className="hidden sm:inline text-xs text-text-muted font-medium">Branch:</span>
            {isFounder ? (
              <select
                data-testid="global-branch-selector"
                aria-label="Global Branch Selector"
                value={activeBranchId || 'ALL'}
                onChange={(e) => {
                  const val = e.target.value;
                  setActiveBranchId(val === 'ALL' ? null : val);
                }}
                className="bg-transparent font-medium text-text-main focus:outline-none cursor-pointer text-xs sm:text-sm max-w-[125px] sm:max-w-none truncate"
              >
                <option value="ALL">All Branches (Consolidated)</option>
                {branches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name} ({b.code})
                  </option>
                ))}
              </select>
            ) : (
              <span
                data-testid="global-branch-selector"
                className="font-medium text-text-main text-xs sm:text-sm truncate"
              >
                {(() => {
                  const b = branches.find((br) => br.id === (activeBranchId || user?.default_branch_id)) || branches[0];
                  return b ? `${b.name} (${b.code})` : 'Assigned Branch';
                })()}
              </span>
            )}
            {!isFounder && (
              <span className="hidden sm:inline text-[10px] bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded font-medium">
                Assigned
              </span>
            )}
          </div>
        </div>
      </div>

      {/* User Actions & Profile */}
      <div className="flex items-center space-x-2 sm:space-x-4 flex-shrink-0">
        <button
          type="button"
          data-testid="theme-toggle"
          aria-label="Toggle Dark Mode"
          onClick={() => setDarkMode((d) => !d)}
          className="p-2 rounded-lg border border-border bg-surface-secondary text-navy hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-100 dark:border-slate-700 transition-colors"
          title={darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
        >
          {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
        </button>
        <div className="relative">
          <button
            type="button"
            onClick={() => setShowNotifs((v) => !v)}
            className="p-2 rounded-lg text-text-muted hover:text-text-main hover:bg-surface-secondary relative transition-colors"
            title="Notifications"
          >
            <Bell className="w-5 h-5" />
            <span className="w-2 h-2 rounded-full bg-primary absolute top-2 right-2"></span>
          </button>

          {showNotifs && (
            <div className="absolute right-0 mt-2 w-72 bg-white border border-border rounded-xl shadow-lg z-50 p-3 space-y-2">
              <div className="flex items-center justify-between border-b border-border pb-2">
                <span className="text-xs font-bold text-navy">Notifications ({roleNotifications.length})</span>
                <button
                  type="button"
                  onClick={() => setShowNotifs(false)}
                  className="text-[11px] text-text-muted hover:text-navy"
                >
                  Close
                </button>
              </div>
              {roleNotifications.map((n) => (
                <div key={n.id} className="p-2 rounded-lg bg-surface-secondary text-xs">
                  <div className="font-semibold text-navy">{n.title}</div>
                  <div className="text-[11px] text-text-muted mt-0.5">{n.detail}</div>
                </div>
              ))}
            </div>
          )}
        </div>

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
