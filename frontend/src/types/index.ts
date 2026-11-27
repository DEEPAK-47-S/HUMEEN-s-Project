export interface User {
  id: string;
  email: string;
  is_active: boolean;
  is_mfa_enabled: boolean;
  default_branch_id?: string;
  roles: string[];
}

export interface Branch {
  id: string;
  company_id: string;
  name: string;
  code: string;
  address?: string;
  is_active: boolean;
}

export interface Department {
  id: string;
  company_id: string;
  branch_id?: string;
  name: string;
  code: string;
}

export interface Employee {
  id: string;
  employee_code: string;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string;
  branch_id?: string;
  department_id?: string;
  status: string;
  date_of_joining?: string;
}

export interface DashboardMetrics {
  user_email: string;
  roles: string[];
  branch_scope: string;
  metrics: {
    total_employees: number;
    active_employees: number;
    total_branches: number;
    total_departments: number;
  };
  branch_distribution: Array<{
    branch_id: string;
    branch_name: string;
    branch_code: string;
    headcount: number;
  }>;
  department_distribution: Array<{
    department_id: string;
    department_name: string;
    headcount: number;
  }>;
}
