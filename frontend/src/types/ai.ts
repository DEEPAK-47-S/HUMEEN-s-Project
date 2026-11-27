export type ModuleStatus = 'READY' | 'NOT_READY' | 'ERROR';
export type AgentStatus = 'ACTIVE' | 'DISABLED' | 'NOT_IMPLEMENTED' | 'NOT_READY' | 'ERROR';

export interface AgentMetadata {
  id: string;
  display_name: string;
  department: string;
  description: string;
  module_status: ModuleStatus;
  agent_status: AgentStatus;
  model: string;
  allowed_tools: string[];
  max_turns: number;
  execution_policy: string;
  is_enabled: boolean;
}

export interface AgentRegistryResponse {
  total_agents: number;
  active_agents: number;
  agents: AgentMetadata[];
}

export interface AIHealthResponse {
  status: 'AI_DISABLED' | 'AI_NOT_CONFIGURED' | 'AI_READY';
  is_enabled: boolean;
  is_configured: boolean;
  default_model: string;
  reasoning_model: string;
  realtime_voice_enabled: boolean;
  daily_budget_usd: number;
  monthly_budget_usd: number;
}

export interface BudgetStatus {
  daily_budget_usd: number;
  daily_spent_usd: number;
  daily_remaining_usd: number;
  monthly_budget_usd: number;
  monthly_spent_usd: number;
  monthly_remaining_usd: number;
  budget_limit_exceeded: boolean;
  total_requests_today: number;
  total_tokens_today: number;
}

export interface AIConversation {
  id: string;
  company_id: string;
  branch_id?: string;
  user_id: string;
  title: string;
  status: string;
  agent_id: string;
  total_messages: number;
  total_tokens: number;
  estimated_cost: number;
  created_at: string;
  updated_at: string;
}

export interface AIMessage {
  id: string;
  conversation_id: string;
  role: 'system' | 'user' | 'assistant' | 'tool';
  content: string;
  agent_id?: string;
  model?: string;
  tokens_input: number;
  tokens_output: number;
  created_at: string;
}

export interface AIApproval {
  id: string;
  company_id: string;
  execution_id: string;
  requesting_agent_id: string;
  requesting_user_id: string;
  action_type: string;
  action_description: string;
  payload_json: string;
  risk_level: string;
  status: 'PENDING' | 'APPROVED' | 'REJECTED' | 'EXPIRED' | 'EXECUTED' | 'FAILED';
  expires_at: string;
  reviewed_by?: string;
  reviewed_at?: string;
  review_comments?: string;
  created_at: string;
}

export interface AIChatRequest {
  agent_id: string;
  message: string;
  conversation_id?: string;
}

export interface ToolCallLog {
  tool: string;
  args: Record<string, any>;
  result?: any;
  duration_ms?: number;
}

export interface AIChatResponse {
  status: string;
  conversation_id: string;
  execution_id?: string;
  approval_id?: string;
  agent_id: string;
  model?: string;
  response: string;
  tool_calls: ToolCallLog[];
  tokens_input?: number;
  tokens_output?: number;
  duration_ms?: number;
}
