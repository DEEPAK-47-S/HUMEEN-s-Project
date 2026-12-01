export interface RoleConfig {
  name: string;
  envEmailKey: string;
  envPassKey: string;
  expectedBadge: string;
  allowedRoutes: string[];
  restrictedRoutes: string[];
}

export const ALL_11_ROLES: RoleConfig[] = [
  {
    name: 'Founder',
    envEmailKey: 'QA_FOUNDER_EMAIL',
    envPassKey: 'QA_FOUNDER_PASSWORD',
    expectedBadge: 'Founder',
    allowedRoutes: ['/', '/companies', '/crm', '/projects', '/employees', '/finance', '/payroll', '/procurement', '/assets', '/communication', '/settings', '/founder', '/automation'],
    restrictedRoutes: [],
  },
  {
    name: 'System Admin',
    envEmailKey: 'QA_SYSADMIN_EMAIL',
    envPassKey: 'QA_SYSADMIN_PASSWORD',
    expectedBadge: 'Super Admin',
    allowedRoutes: ['/', '/companies', '/settings'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'Branch Manager',
    envEmailKey: 'QA_MANAGER_EMAIL',
    envPassKey: 'QA_MANAGER_PASSWORD',
    expectedBadge: 'Branch Manager',
    allowedRoutes: ['/', '/projects', '/work-reports'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'HR Manager',
    envEmailKey: 'QA_HR_EMAIL',
    envPassKey: 'QA_HR_PASSWORD',
    expectedBadge: 'HR Manager',
    allowedRoutes: ['/', '/employees', '/attendance', '/leaves', '/recruitment', '/payroll'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'Finance Manager',
    envEmailKey: 'QA_FINANCE_EMAIL',
    envPassKey: 'QA_FINANCE_PASSWORD',
    expectedBadge: 'Finance Manager',
    allowedRoutes: ['/', '/finance', '/payroll', '/procurement'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'Sales Manager',
    envEmailKey: 'QA_SALES_EMAIL',
    envPassKey: 'QA_SALES_PASSWORD',
    expectedBadge: 'Sales Manager',
    allowedRoutes: ['/', '/crm', '/crm/leads', '/crm/pipeline', '/crm/clients'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'Project Manager',
    envEmailKey: 'QA_PM_EMAIL',
    envPassKey: 'QA_PM_PASSWORD',
    expectedBadge: 'Project Manager',
    allowedRoutes: ['/', '/projects', '/work-reports'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'Team Leader',
    envEmailKey: 'QA_TL_EMAIL',
    envPassKey: 'QA_TL_PASSWORD',
    expectedBadge: 'Team Lead',
    allowedRoutes: ['/', '/projects', '/work-reports'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'Employee',
    envEmailKey: 'QA_EMP_EMAIL',
    envPassKey: 'QA_EMP_PASSWORD',
    expectedBadge: 'Employee',
    allowedRoutes: ['/', '/attendance', '/leaves', '/documents'],
    restrictedRoutes: ['/founder'],
  },
  {
    name: 'Client',
    envEmailKey: 'QA_CLIENT_EMAIL',
    envPassKey: 'QA_CLIENT_PASSWORD',
    expectedBadge: 'Client',
    allowedRoutes: ['/', '/portal', '/support'],
    restrictedRoutes: ['/founder', '/employees'],
  },
  {
    name: 'DEMO_VIEWER',
    envEmailKey: 'QA_DEMO_EMAIL',
    envPassKey: 'QA_DEMO_PASSWORD',
    expectedBadge: 'DEMO_VIEWER (Read-Only)',
    allowedRoutes: ['/', '/employees'],
    restrictedRoutes: ['/founder'],
  },
];
