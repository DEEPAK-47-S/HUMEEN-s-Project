import api from './api';
import {
  AIHealthResponse,
  AgentRegistryResponse,
  BudgetStatus,
  AIConversation,
  AIMessage,
  AIApproval,
  AIChatRequest,
  AIChatResponse
} from '../types/ai';

export const aiApi = {
  getHealth: async (): Promise<AIHealthResponse> => {
    const res = await api.get('/ai/health');
    return res.data;
  },

  listAgents: async (): Promise<AgentRegistryResponse> => {
    const res = await api.get('/ai/agents');
    return res.data;
  },

  getBudgetStatus: async (): Promise<BudgetStatus> => {
    const res = await api.get('/ai/usage');
    return res.data;
  },

  listConversations: async (limit = 50): Promise<AIConversation[]> => {
    const res = await api.get(`/ai/conversations?limit=${limit}`);
    return res.data;
  },

  createConversation: async (title?: string, agentId?: string): Promise<AIConversation> => {
    const res = await api.post('/ai/conversations', { title, agent_id: agentId });
    return res.data;
  },

  getConversationMessages: async (conversationId: string): Promise<AIMessage[]> => {
    const res = await api.get(`/ai/conversations/${conversationId}/messages`);
    return res.data;
  },

  listApprovals: async (): Promise<AIApproval[]> => {
    const res = await api.get('/ai/approvals');
    return res.data;
  },

  actionApproval: async (approvalId: string, status: 'APPROVED' | 'REJECTED', comments?: string): Promise<AIApproval> => {
    const res = await api.post(`/ai/approvals/${approvalId}/action`, { status, review_comments: comments });
    return res.data;
  },

  chat: async (payload: AIChatRequest): Promise<AIChatResponse> => {
    const res = await api.post('/ai/chat', payload);
    return res.data;
  }
};

export default aiApi;
