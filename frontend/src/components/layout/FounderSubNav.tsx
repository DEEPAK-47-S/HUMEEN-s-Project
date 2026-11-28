import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  Cpu,
  Bot,
  ShieldAlert,
  Coins,
  Layers,
  Server,
  Radio,
  Workflow,
  Clock,
  Briefcase,
  Settings,
  Megaphone,
} from 'lucide-react';

interface FounderSubNavProps {
  pendingApprovalsCount?: number;
}

export const FounderSubNav: React.FC<FounderSubNavProps> = ({ pendingApprovalsCount = 0 }) => {
  const navItems = [
    { label: 'Command Dashboard', path: '/founder', icon: Activity, end: true },
    { label: 'AI Configuration', path: '/founder/ai-config', icon: Settings },
    { label: 'Lead Automation', path: '/founder/lead-automation', icon: Megaphone },
    { label: 'Workflows', path: '/founder/workflows', icon: Workflow },
    { label: 'Operations', path: '/founder/operations', icon: Briefcase },
    { label: 'Scheduled Jobs', path: '/founder/schedules', icon: Clock },
    { label: 'Agents Registry', path: '/founder/agents', icon: Cpu },
    { label: 'AI Chat Workspace', path: '/founder/chat', icon: Bot },
    {
      label: 'Approval Center',
      path: '/founder/approvals',
      icon: ShieldAlert,
      badge: pendingApprovalsCount > 0 ? pendingApprovalsCount : undefined,
    },
    { label: 'Usage & Cost', path: '/founder/usage', icon: Coins },
    { label: 'Execution Logs', path: '/founder/executions', icon: Layers },
    { label: 'System Health', path: '/founder/health', icon: Server },
    { label: 'Voice Assistant', path: '/founder/voice', icon: Radio },
  ];

  return (
    <div className="bg-white border border-border rounded-xl p-2 shadow-xs flex items-center overflow-x-auto gap-1 text-xs font-medium">
      {navItems.map((item) => (
        <NavLink
          key={item.path}
          to={item.path}
          end={item.end}
          className={({ isActive }) =>
            `px-3 py-1.5 rounded-lg transition-colors flex items-center space-x-1.5 whitespace-nowrap ${
              isActive
                ? 'bg-primary text-white font-semibold shadow-xs'
                : 'text-text-muted hover:text-text-main hover:bg-surface-secondary'
            }`
          }
        >
          <item.icon className="w-3.5 h-3.5 flex-shrink-0" />
          <span>{item.label}</span>
          {item.badge !== undefined && (
            <span className="ml-1 px-1.5 py-0.2 bg-amber-500 text-white text-[10px] rounded-full font-bold">
              {item.badge}
            </span>
          )}
        </NavLink>
      ))}
    </div>
  );
};
