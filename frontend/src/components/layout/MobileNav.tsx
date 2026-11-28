import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Briefcase, 
  KanbanSquare, 
  Bot, 
  Menu, 
  X, 
  Building2, 
  Users, 
  Clock, 
  CalendarDays, 
  Receipt, 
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
  Workflow,
  ChevronRight
} from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';

export const MobileNav: React.FC = () => {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const user = useAuthStore((state) => state.user);
  const isFounder = Boolean(user?.roles?.includes('Founder') || user?.roles?.includes('Super Admin'));

  const primaryTabs = [
    { label: 'Home', path: '/', icon: LayoutDashboard },
    { label: 'CRM', path: '/crm', icon: Briefcase },
    ...(isFounder ? [{ label: 'AI', path: '/founder', icon: Bot }] : [{ label: 'Projects', path: '/projects', icon: KanbanSquare }]),
    { label: 'Work', path: '/work-reports', icon: KanbanSquare },
  ];

  const drawerSections = [
    {
      title: 'Core Business & Projects',
      items: [
        { label: 'Executive Dashboard', path: '/', icon: LayoutDashboard },
        { label: 'Company & Branches', path: '/companies', icon: Building2 },
        { label: 'CRM & 8-Stage Sales', path: '/crm', icon: Briefcase },
        { label: 'Projects & Tasks', path: '/projects', icon: KanbanSquare },
        { label: 'Daily Work Reports (DWR)', path: '/work-reports', icon: KanbanSquare },
      ]
    },
    {
      title: 'People & HRMS',
      items: [
        { label: 'Employees & Directory', path: '/employees', icon: Users },
        { label: 'Recruitment & ATS', path: '/recruitment', icon: Users },
        { label: 'Attendance & Clock', path: '/attendance', icon: Clock },
        { label: 'Leave Management', path: '/leaves', icon: CalendarDays },
        { label: 'Performance & Reviews', path: '/performance', icon: Target },
        { label: 'Payroll & Compensation', path: '/payroll', icon: CreditCard },
      ]
    },
    {
      title: 'Finance & Operations',
      items: [
        { label: 'Finance & Invoices (GST)', path: '/finance', icon: Receipt },
        { label: 'Procurement & Orders', path: '/procurement', icon: ShoppingCart },
        { label: 'Assets & Inventory', path: '/assets', icon: Laptop },
        { label: 'Client Portal', path: '/portal', icon: ExternalLink },
        { label: 'Document Vault', path: '/documents', icon: FolderGit2 },
      ]
    },
    {
      title: 'Collaboration & Service',
      items: [
        { label: 'Internal Announcements', path: '/communication', icon: MessageSquare },
        { label: 'Meetings & Calendar', path: '/calendar', icon: Calendar },
        { label: 'Support & SLAs', path: '/support', icon: LifeBuoy },
        { label: 'IT & Software Dev', path: '/it', icon: Terminal },
        { label: 'BI & Executive Analytics', path: '/analytics', icon: BarChart3 },
      ]
    },
    ...(isFounder ? [
      {
        title: 'Founder AI Command & Automation',
        items: [
          { label: 'Founder AI Overview', path: '/founder', icon: Bot },
          { label: 'AI Agent Swarm', path: '/founder/agents', icon: Bot },
          { label: 'Live AI Chat', path: '/founder/chat', icon: MessageSquare },
          { label: 'Human Approvals', path: '/founder/approvals', icon: Target },
          { label: 'Autonomous Workflows', path: '/founder/workflows', icon: Workflow },
          { label: 'Realtime Voice Assistant', path: '/founder/voice', icon: Bot },
        ]
      }
    ] : [])
  ];

  return (
    <>
      {/* Fixed Bottom Navigation Bar for Mobile (< 768px) */}
      <nav 
        className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white/95 backdrop-blur-md border-t border-border shadow-lg px-2 py-1.5 flex items-center justify-around"
        style={{ paddingBottom: 'max(0.5rem, env(safe-area-inset-bottom))' }}
      >
        {primaryTabs.map((tab) => (
          <NavLink
            key={tab.path}
            to={tab.path}
            end={tab.path === '/'}
            className={({ isActive }) =>
              `flex flex-col items-center justify-center py-1 px-3 rounded-lg text-xs font-medium transition-colors ${
                isActive 
                  ? 'text-primary font-semibold bg-primary-light/60' 
                  : 'text-text-muted hover:text-text-main'
              }`
            }
          >
            <tab.icon className="w-5 h-5 mb-0.5" />
            <span>{tab.label}</span>
          </NavLink>
        ))}

        {/* More Drawer Trigger */}
        <button
          onClick={() => setDrawerOpen(true)}
          className={`flex flex-col items-center justify-center py-1 px-3 rounded-lg text-xs font-medium transition-colors ${
            drawerOpen ? 'text-primary bg-primary-light/60' : 'text-text-muted hover:text-text-main'
          }`}
          aria-label="Open full module menu"
        >
          <Menu className="w-5 h-5 mb-0.5" />
          <span>More</span>
        </button>
      </nav>

      {/* Slide-out Drawer for All 18 Modules on Mobile */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          {/* Backdrop */}
          <div 
            className="fixed inset-0 bg-navy/40 backdrop-blur-xs transition-opacity"
            onClick={() => setDrawerOpen(false)}
          />

          {/* Drawer Body */}
          <div className="relative ml-auto w-4/5 max-w-sm bg-white h-full shadow-2xl flex flex-col z-10 animate-in slide-in-from-right duration-200">
            {/* Drawer Header */}
            <div className="p-4 border-b border-border flex items-center justify-between bg-surface-secondary">
              <div className="flex items-center space-x-2">
                <div className="w-7 h-7 rounded-lg bg-primary flex items-center justify-center text-white font-bold text-sm">
                  H
                </div>
                <span className="font-bold text-navy text-sm">HUMEEN OS</span>
                <span className="text-[10px] bg-blue-100 text-primary px-1.5 py-0.5 rounded font-semibold">
                  18 Modules
                </span>
              </div>
              <button 
                onClick={() => setDrawerOpen(false)}
                className="p-1.5 rounded-lg text-text-muted hover:text-text-main hover:bg-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Scrollable Module List */}
            <div className="flex-1 overflow-y-auto p-4 space-y-6">
              {drawerSections.map((sec, idx) => (
                <div key={idx} className="space-y-1">
                  <div className="text-[11px] font-bold text-text-subtle uppercase tracking-wider px-2 mb-1.5">
                    {sec.title}
                  </div>
                  {sec.items.map((item) => (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      onClick={() => setDrawerOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                          isActive 
                            ? 'bg-primary-light text-primary font-semibold' 
                            : 'text-text-muted hover:text-text-main hover:bg-surface-secondary'
                        }`
                      }
                    >
                      <div className="flex items-center space-x-2.5">
                        <item.icon className="w-4 h-4" />
                        <span>{item.label}</span>
                      </div>
                      <ChevronRight className="w-3.5 h-3.5 text-text-subtle" />
                    </NavLink>
                  ))}
                </div>
              ))}
            </div>

            {/* Drawer Footer */}
            <div className="p-3 border-t border-border bg-surface-secondary text-[11px] text-text-subtle text-center">
              HUMEEN OS Enterprise SaaS • Mobile View
            </div>
          </div>
        </div>
      )}
    </>
  );
};
