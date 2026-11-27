import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Users, 
  Building2, 
  Briefcase, 
  KanbanSquare, 
  Clock, 
  CalendarDays,
  UserCheck,
  Target,
  Receipt, 
  Bot, 
  Workflow, 
  ShieldCheck 
} from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';

export const Sidebar: React.FC = () => {
  const user = useAuthStore((state) => state.user);
  const isFounder = user?.roles.includes('Founder');

  const navItems = [
    { label: 'Dashboard', path: '/', icon: LayoutDashboard },
    { label: 'Employees & Org', path: '/employees', icon: Users },
    { label: 'Recruitment & ATS', path: '/recruitment', icon: UserCheck },
    { label: 'Attendance & Clock', path: '/attendance', icon: Clock },
    { label: 'Leave Management', path: '/leaves', icon: CalendarDays },
    { label: 'Performance & Goals', path: '/performance', icon: Target },
    { label: 'CRM & Pipeline', path: '/crm', icon: Briefcase },
    { label: 'Projects & Tasks', path: '/projects', icon: KanbanSquare },
    { label: 'Daily Work Reports', path: '/work-reports', icon: ShieldCheck },
    { label: 'Company & Branches', path: '/companies', icon: Building2 },
    { label: 'Finance & Invoices', path: '/finance', icon: Receipt },
    { label: 'Workflows & Auto', path: '/automation', icon: Workflow },
  ];

  return (
    <aside className="w-64 bg-white border-r border-border min-h-[calc(100vh-4rem)] p-4 flex flex-col justify-between">
      <div className="space-y-6">
        {/* Founder AI Highlight Badge */}
        {isFounder && (
          <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-3.5 shadow-sm">
            <div className="flex items-center space-x-2 text-primary font-semibold text-sm">
              <Bot className="w-4 h-4 text-primary" />
              <span>Founder AI Command</span>
            </div>
            <p className="text-xs text-text-muted mt-1 leading-relaxed">
              OpenAI Multi-Agent orchestrator with Tamil & English voice assistant.
            </p>
            <NavLink
              to="/ai"
              className="mt-2.5 inline-flex items-center justify-center w-full bg-primary hover:bg-primary-hover text-white text-xs font-medium py-1.5 px-3 rounded-lg transition-colors shadow-xs"
            >
              Launch Command Center
            </NavLink>
          </div>
        )}

        {/* Navigation Links */}
        <div className="space-y-1">
          <div className="text-[11px] font-semibold text-text-subtle uppercase tracking-wider px-3 mb-2">
            Enterprise Modules
          </div>
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center space-x-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-primary-light text-primary border-l-4 border-primary pl-2'
                    : 'text-text-muted hover:text-text-main hover:bg-surface-secondary'
                }`
              }
            >
              <item.icon className="w-4 h-4 flex-shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </div>
      </div>

      {/* Footer Info */}
      <div className="border-t border-border pt-4 text-xs text-text-subtle flex items-center justify-between">
        <span>HUMEEN OS v1.0.0</span>
        <span className="flex items-center text-green-600 font-medium text-[11px]">
          <span className="w-1.5 h-1.5 rounded-full bg-green-500 mr-1 animate-pulse"></span>
          Online
        </span>
      </div>
    </aside>
  );
};
