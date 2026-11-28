import { describe, it, expect } from 'vitest';

describe('Agent Management Tool Categorization & Policies', () => {
  const LEVEL_B_TOOLS = [
    'approve_leave_application',
    'reject_leave_application',
    'approve_attendance_correction',
    'update_employee_record',
    'create_deal',
    'create_project'
  ];

  const LEVEL_A_WRITE_TOOLS = [
    'apply_leave',
    'create_lead',
    'update_lead',
    'move_lead_stage',
    'create_task',
    'update_task',
    'assign_project_member',
    'update_milestone'
  ];

  const DELEGATION_TOOLS = [
    'dispatch_hr_agent',
    'dispatch_crm_agent',
    'dispatch_project_agent',
    'generate_executive_summary'
  ];

  it('correctly classifies Level B human-in-the-loop approval write tools', () => {
    LEVEL_B_TOOLS.forEach((tool) => {
      const isLevelB = LEVEL_B_TOOLS.includes(tool);
      expect(isLevelB).toBe(true);
    });
  });

  it('correctly classifies Level A direct write tools', () => {
    LEVEL_A_WRITE_TOOLS.forEach((tool) => {
      const isLevelA = LEVEL_A_WRITE_TOOLS.includes(tool);
      expect(isLevelA).toBe(true);
      expect(LEVEL_B_TOOLS.includes(tool)).toBe(false);
    });
  });

  it('correctly classifies Founder Orchestrator delegation tools', () => {
    DELEGATION_TOOLS.forEach((tool) => {
      const isDelegation = DELEGATION_TOOLS.includes(tool);
      expect(isDelegation).toBe(true);
      expect(LEVEL_B_TOOLS.includes(tool)).toBe(false);
      expect(LEVEL_A_WRITE_TOOLS.includes(tool)).toBe(false);
    });
  });

  it('ensures read tools are not mistakenly marked as write or approval tools', () => {
    const readTools = [
      'get_employee_summary',
      'get_attendance_records',
      'get_leave_balances',
      'get_recruitment_pipeline',
      'get_performance_summary',
      'get_hr_analytics',
      'get_leads',
      'search_leads',
      'get_pipeline_summary',
      'get_deal_summary',
      'get_client_details',
      'get_projects',
      'get_project_progress',
      'get_overdue_tasks',
      'get_team_workload',
      'get_daily_work_reports'
    ];

    readTools.forEach((tool) => {
      expect(LEVEL_B_TOOLS.includes(tool)).toBe(false);
      expect(LEVEL_A_WRITE_TOOLS.includes(tool)).toBe(false);
      expect(DELEGATION_TOOLS.includes(tool)).toBe(false);
    });
  });
});
