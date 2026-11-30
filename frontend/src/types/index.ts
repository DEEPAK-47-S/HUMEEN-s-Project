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

export interface EmployeeProfileData {
  id?: string;
  father_name?: string;
  mother_name?: string;
  guardian_name?: string;
  current_address_line?: string;
  current_city?: string;
  current_state?: string;
  pan_number?: string;
  pan_verified?: boolean;
  aadhaar_masked?: string;
  aadhaar_verified?: boolean;
  passport_number?: string;
  bank_name?: string;
  bank_account_number?: string;
  bank_ifsc?: string;
  highest_qualification?: string;
  contract_title?: string;
}

export interface Employee {
  id: string;
  employee_code: string;
  login_identifier?: string;
  first_name: string;
  last_name: string;
  email: string;
  personal_email?: string;
  phone?: string;
  alternate_phone?: string;
  branch_id?: string;
  department_id?: string;
  designation_id?: string;
  work_mode?: string;
  employment_type?: string;
  status: string;
  date_of_joining?: string;
  profile?: EmployeeProfileData;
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
    total_leads?: number;
    total_projects?: number;
    pending_leaves?: number;
    total_receivables?: number;
    operating_cash?: number;
    open_tickets?: number;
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
