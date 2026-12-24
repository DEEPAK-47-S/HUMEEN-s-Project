import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Users, 
  Building2, 
  Briefcase, 
  KanbanSquare, 
  Clock, 
  CalendarDays, 
  Receipt, 
  Bot, 
  Workflow, 
  ShieldCheck,
  CreditCard,
  ShoppingCart,
  Laptop,
  ExternalLink,
  MessageSquare,
  Calendar,
  LifeBuoy,
  Terminal,
  FolderGit2,
  Target,
  BarChart3,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';

const STAFF_ROLES = ['Founder', 'Super Admin', 'Branch Manager', 'HR Manager', 'Finance Manager', 'Sales Manager', 'Project Manager', 'Team Lead', 'Employee', 'DEMO_VIEWER'];

export const Sidebar: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false);
  const user = useAuthStore((state) => state.user);
  const isFounder = Boolean(user?.roles?.includes('Founder') || user?.roles?.includes('Super Admin'));

  const navSections = [
    {
      group: 'Core ERP',
      items: [
        { label: 'Executive Dashboard', path: '/', icon: LayoutDashboard, roles: STAFF_ROLES },
        { label: 'Company & Branches', path: '/companies', icon: Building2, roles: ['Founder', 'Super Admin', 'Branch Manager'] },
        { label: 'CRM & Pipeline', path: '/crm', icon: Briefcase, roles: ['Founder', 'Super Admin', 'Branch Manager', 'Sales Manager', 'Sales Executive'] },
        { label: 'Projects & Tasks', path: '/projects', icon: KanbanSquare, roles: STAFF_ROLES },
        { label: 'Daily Work Reports', path: '/work-reports', icon: ShieldCheck, roles: STAFF_ROLES },
      ]
    },
    {
      group: 'People & HRMS',
      items: [
        { label: 'Employees & Directory', path: '/employees', icon: Users, roles: ['Founder', 'Super Admin', 'Branch Manager', 'HR Manager', 'Team Lead', 'Project Manager'] },
        { label: 'Recruitment & ATS', path: '/recruitment', icon: Users, roles: ['Founder', 'Super Admin', 'Branch Manager', 'HR Manager'] },
        { label: 'Attendance & Clock', path: '/attendance', icon: Clock, roles: STAFF_ROLES },
        { label: 'Leave Management', path: '/leaves', icon: CalendarDays, roles: STAFF_ROLES },
        { label: 'Performance & Reviews', path: '/performance', icon: Target, roles: STAFF_ROLES },
        { label: 'Payroll & Salary', path: '/payroll', icon: CreditCard, roles: ['Founder', 'Super Admin', 'Branch Manager', 'HR Manager', 'Finance Manager'] },
        { label: 'My Payslips', path: '/payroll', icon: CreditCard, roles: ['Employee', 'Team Lead'] },
      ]
    },
    {
      group: 'Finance & Supply Chain',
      items: [
        { label: 'Finance & GST Invoices', path: '/finance', icon: Receipt, roles: ['Founder', 'Super Admin', 'Branch Manager', 'Finance Manager'] },
        { label: 'Procurement & POs', path: '/procurement', icon: ShoppingCart, roles: ['Founder', 'Super Admin', 'Branch Manager', 'Finance Manager'] },
        { label: 'Assets & Inventory', path: '/assets', icon: Laptop, roles: ['Founder', 'Super Admin', 'Branch Manager', 'Finance Manager'] },
        { label: 'Client Portal', path: '/portal', icon: ExternalLink, roles: ['Client', 'Founder', 'Super Admin', 'Branch Manager', 'Project Manager', 'Sales Manager'] },
        { label: 'Document Vault', path: '/documents', icon: FolderGit2, roles: STAFF_ROLES },
      ]
    },
    {
      group: 'Operations & Intelligence',
      items: [
        { label: 'Announcements', path: '/communication', icon: MessageSquare, roles: STAFF_ROLES },
        { label: 'Calendar & Meetings', path: '/calendar', icon: Calendar, roles: STAFF_ROLES },
        { label: 'Support & Helpdesk', path: '/support', icon: LifeBuoy },
        { label: 'IT & Software Dev', path: '/it', icon: Terminal, roles: ['Founder', 'Super Admin', 'Branch Manager', 'Project Manager', 'Team Lead'] },
        { label: 'Account Settings', path: '/settings', icon: ShieldCheck, roles: STAFF_ROLES },
      ]
    },
    ...(isFounder ? [
      {
        group: 'Founder AI Command',
        items: [
          { label: 'AI Command Center', path: '/founder', icon: Bot },
          { label: 'Autonomous Workflows', path: '/founder/workflows', icon: Workflow },
        ]
      }
    ] : [])
  ];

  return (
    <aside 
      className={`hidden md:flex flex-col bg-white/60 dark:bg-slate-900/55 backdrop-blur-xl backdrop-saturate-150 border-r border-white/50 dark:border-white/15 shadow-[4px_0_24px_rgba(15,23,42,0.04)] h-full transition-all duration-200 z-20 flex-shrink-0 select-none ${
        collapsed ? 'w-20' : 'w-64'
      }`}
    >
      {/* Sidebar Header / Collapse Button */}
      <div className="p-3 border-b border-border flex items-center justify-between">
        {!collapsed && (
          <span className="text-[11px] font-bold text-text-subtle uppercase tracking-wider px-2">
            Navigation
          </span>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="p-1.5 rounded-lg text-text-muted hover:text-text-main hover:bg-surface-secondary ml-auto transition-colors"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* Navigation Sections */}
      <div className="flex-1 overflow-y-auto p-3 space-y-5">
        {navSections.map((sec, idx) => (
          <div key={idx} className="space-y-1">
            {!collapsed && (
              <div className="text-[10px] font-bold text-text-subtle uppercase tracking-wider px-2.5 mb-1.5">
                {sec.group}
              </div>
            )}
            {sec.items
              .filter((item: any) => !item.roles || (user?.roles || []).some((r: string) => item.roles.includes(r)))
              .map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/' || item.path === '/founder'}
                title={collapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `flex items-center space-x-3 px-3 py-2 rounded-xl text-xs font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/20 font-semibold'
                      : 'text-text-muted hover:text-text-main hover:bg-white/70 dark:hover:bg-white/10'
                  } ${collapsed ? 'justify-center px-0' : ''}`
                }
              >
                <item.icon className={`w-4 h-4 flex-shrink-0 ${collapsed ? 'w-5 h-5' : ''}`} />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            ))}
          </div>
        ))}
      </div>

      {/* Sidebar Footer */}
      <div className="p-3 border-t border-border text-[11px] text-text-subtle bg-surface-secondary flex items-center justify-between">
        {!collapsed ? (
          <>
            <span className="font-medium">HUMEEN OS v1.0</span>
            <span className="flex items-center text-emerald-600 font-semibold text-[10px]">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1 animate-pulse"></span>
              Live
            </span>
          </>
        ) : (
          <span className="mx-auto w-2 h-2 rounded-full bg-emerald-500" title="Online"></span>
        )}
      </div>
    </aside>
  );
};
