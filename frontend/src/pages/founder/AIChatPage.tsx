import React, { useEffect, useState, useRef, useCallback } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { FounderSubNav } from '../../components/layout/FounderSubNav';
import {
  Bot,
  Send,
  Sparkles,
  RefreshCw,
  Plus,
  MessageSquare,
  Wrench,
  CheckCircle2,
  Clock,
  ShieldAlert,
  ChevronDown,
  ChevronUp,
  Cpu,
  Coins,
  Check,
  X,
  Layers,
  ArrowRight,
  Radio,
  ExternalLink,
  Activity,
  Server
} from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';
import aiApi from '../../services/aiApi';
import { extractErrorMessage } from '../../utils/errors';
import {
  AIConversation,
  AIMessage,
  AIChatResponse,
  ToolCallLog,
  AIHealthResponse,
  AgentMetadata
} from '../../types/ai';

interface ChatMessageItem {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  agent_id?: string;
  model?: string;
  tool_calls?: ToolCallLog[];
  status?: string;
  approval_id?: string;
  execution_id?: string;
  tokens_input?: number;
  tokens_output?: number;
  duration_ms?: number;
  created_at: string;
}

const AVAILABLE_AGENTS = [
  // D01 — Vanguard
  {
    id: 'founder_orchestrator',
    name: 'NEXUS Central AI Manager',
    badge: 'D01 Vanguard',
    description: 'Autonomous central orchestrator. Parses requests, coordinates 10 departments, and synthesizes executive rollups.'
  },
  // D02 — Hunter
  {
    id: 'crm_specialist',
    name: 'Lead Ingestion & Qualification',
    badge: 'D02 Hunter',
    description: 'Inbound leads, enrichment, prospect qualification scoring, and lead updates.'
  },
  {
    id: 'pipeline_specialist',
    name: 'Sales Pipeline Velocity',
    badge: 'D02 Hunter',
    description: '8-stage sales pipeline velocity, stage conversions, and funnel bottlenecks.'
  },
  // D03 — Venture
  {
    id: 'client_specialist',
    name: 'Client Account Specialist',
    badge: 'D03 Venture',
    description: 'Enterprise client relationships, accounts, and stakeholder directories.'
  },
  {
    id: 'deal_specialist',
    name: 'Commercial Deals & Quotations',
    badge: 'D03 Venture',
    description: 'Commercial contract proposals, deal valuation, and deal closing (Level B).'
  },
  // D04 — Atlas
  {
    id: 'finance_specialist',
    name: 'Financial Accounting Specialist',
    badge: 'D04 Atlas',
    description: 'General ledger, receivables, payables, and period cash balance rollups.'
  },
  {
    id: 'invoice_specialist',
    name: 'Tax Invoicing & GST Specialist',
    badge: 'D04 Atlas',
    description: '18% GST tax invoices, interstate IGST, draft generation, and invoice release (Level B).'
  },
  {
    id: 'payment_specialist',
    name: 'Payments & Reconciliation',
    badge: 'D04 Atlas',
    description: 'Payment receipts, bank collections, and outstanding invoice reconciliation (Level B).'
  },
  // D05 — Aura
  {
    id: 'hr_specialist',
    name: 'People Operations Specialist',
    badge: 'D05 Aura',
    description: 'Workforce headcount, active employee directory, department breakdown, and profile updates.'
  },
  {
    id: 'attendance_specialist',
    name: 'Attendance & Shift Specialist',
    badge: 'D05 Aura',
    description: 'Clock-in/out records, late arrivals, half-day exceptions, and attendance corrections (Level B).'
  },
  {
    id: 'leave_specialist',
    name: 'Leave & Time-Off Specialist',
    badge: 'D05 Aura',
    description: 'Leave balance quotas (Earned, Casual, Sick), applications, and approvals/rejections (Level B).'
  },
  {
    id: 'recruitment_specialist',
    name: 'Talent & Recruitment Specialist',
    badge: 'D05 Aura',
    description: 'ATS job openings, candidate screening stages, and talent acquisition.'
  },
  // D06 — Forge
  {
    id: 'project_specialist',
    name: 'Engineering Delivery Specialist',
    badge: 'D06 Forge',
    description: 'Engineering project delivery, milestones, progress %, and project creation (Level B).'
  },
  {
    id: 'task_delivery_specialist',
    name: 'Task & DWR Specialist',
    badge: 'D06 Forge',
    description: 'Sprint tasks, overdue deliverables, workload distribution, and Daily Work Reports (DWR).'
  },
  // D07 — Sentinel
  {
    id: 'security_governance_specialist',
    name: 'Security & RBAC Governance',
    badge: 'D07 Sentinel',
    description: 'Security posture, role permissions, and dual-custody Level B compliance verification.'
  },
  {
    id: 'audit_compliance_specialist',
    name: 'Audit & Compliance Specialist',
    badge: 'D07 Sentinel',
    description: 'Audit logs, system event history, and AI execution traces.'
  },
  // D08 — Helm
  {
    id: 'operations_specialist',
    name: 'Procurement & Vendor Specialist',
    badge: 'D08 Helm',
    description: 'Vendor directory, purchase requisitions, and purchase order issuance (Level B).'
  },
  {
    id: 'inventory_specialist',
    name: 'Hardware Assets & Inventory',
    badge: 'D08 Helm',
    description: 'IT hardware assets, SKU tracking, reorder thresholds, and Stock IN/OUT operations.'
  },
  // D09 — Echo
  {
    id: 'support_specialist',
    name: 'Customer Support Specialist',
    badge: 'D09 Echo',
    description: 'Service desk tickets, issue triage, customer communications, and resolution.'
  },
  {
    id: 'sla_specialist',
    name: 'SLA Escalation Specialist',
    badge: 'D09 Echo',
    description: 'SLA breach tracking (Critical 4h, High 12h, Medium 24h, Low 48h) and priority escalation.'
  },
  // D10 — Beacon
  {
    id: 'automation_specialist',
    name: 'Scheduled Workflows Specialist',
    badge: 'D10 Beacon',
    description: 'Automated Celery jobs, recurring workflow orchestration, and executive morning digests.'
  }
];

const PROMPT_SUGGESTIONS = [
  {
    label: 'Company Overview (NEXUS)',
    prompt: 'Provide an executive summary of current operations across all departments and branches.',
    agent: 'founder_orchestrator'
  },
  {
    label: 'Finance & Invoicing',
    prompt: 'Review outstanding receivables, total payables, and check current bank cash flow.',
    agent: 'finance_specialist'
  },
  {
    label: 'Support SLA Status',
    prompt: 'Check for any critical or high support tickets nearing or past their SLA deadline.',
    agent: 'sla_specialist'
  },
  {
    label: 'Hardware Inventory',
    prompt: 'Show current hardware inventory levels and flag any items at or below reorder threshold.',
    agent: 'inventory_specialist'
  },
  {
    label: 'HR & Attendance',
    prompt: 'Check today’s employee attendance, late clock-ins, and pending leave applications.',
    agent: 'hr_specialist'
  },
  {
    label: 'Security & Governance',
    prompt: 'Inspect current company security posture and list any pending Level B approvals.',
    agent: 'security_governance_specialist'
  }
];

export const AIChatPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialAgent = searchParams.get('agent') || 'founder_orchestrator';

  const [selectedAgentId, setSelectedAgentId] = useState<string>(initialAgent);
  const [conversations, setConversations] = useState<AIConversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);

  const [inputPrompt, setInputPrompt] = useState<string>('');
  const [sending, setSending] = useState<boolean>(false);
  const [loadingConversations, setLoadingConversations] = useState<boolean>(true);
  const [health, setHealth] = useState<AIHealthResponse | null>(null);

  // Expanded tool inspection drawers
  const [expandedToolMsgId, setExpandedToolMsgId] = useState<string | null>(null);

  // In-flight approval states
  const [actioningApprovalId, setActioningApprovalId] = useState<string | null>(null);
  const [approvalStatusMap, setApprovalStatusMap] = useState<Record<string, string>>({});

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Load conversations and health on mount
  const loadInitialData = useCallback(async () => {
    setLoadingConversations(true);
    try {
      const [convList, healthRes] = await Promise.all([
        aiApi.listConversations(30).catch(() => []),
        aiApi.getHealth().catch(() => null)
      ]);
      setConversations(convList);
      setHealth(healthRes);

      if (convList.length > 0 && !activeConversationId) {
        setActiveConversationId(convList[0].id);
        loadMessages(convList[0].id);
      }
    } finally {
      setLoadingConversations(false);
    }
  }, [activeConversationId]);

  useEffect(() => {
    loadInitialData();
  }, []);

  // Load messages for a conversation
  const loadMessages = async (convId: string) => {
    try {
      const msgs = await aiApi.getConversationMessages(convId);
      const formatted: ChatMessageItem[] = msgs.map((m) => ({
        id: m.id,
        role: m.role as any,
        content: m.content,
        agent_id: m.agent_id,
        model: m.model,
        tokens_input: m.tokens_input,
        tokens_output: m.tokens_output,
        created_at: m.created_at
      }));
      setMessages(formatted);
    } catch {
      setMessages([]);
    }
  };

  // Switch conversation
  const handleSelectConversation = (convId: string) => {
    setActiveConversationId(convId);
    loadMessages(convId);
  };

  // Start new conversation
  const handleNewConversation = async () => {
    try {
      const targetAgent = AVAILABLE_AGENTS.find((a) => a.id === selectedAgentId);
      const newConv = await aiApi.createConversation(
        `Session with ${targetAgent?.name || 'Orchestrator'}`,
        selectedAgentId
      );
      setConversations([newConv, ...conversations]);
      setActiveConversationId(newConv.id);
      setMessages([]);
    } catch (err: any) {
      console.error('Failed to create new conversation', err);
    }
  };

  // Send message
  const handleSendMessage = async (customPrompt?: string, overrideAgent?: string) => {
    const textToSend = customPrompt || inputPrompt;
    const targetAgent = overrideAgent || selectedAgentId;

    if (!textToSend.trim() || sending) return;

    const userMsgId = `temp-user-${Date.now()}`;
    const userMsg: ChatMessageItem = {
      id: userMsgId,
      role: 'user',
      content: textToSend,
      created_at: new Date().toISOString()
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputPrompt('');
    setSending(true);

    try {
      const response: AIChatResponse = await aiApi.chat({
        agent_id: targetAgent,
        message: textToSend,
        conversation_id: activeConversationId || undefined
      });

      // Update active conversation ID if newly created by backend
      if (response.conversation_id && response.conversation_id !== activeConversationId) {
        setActiveConversationId(response.conversation_id);
      }

      const assistantMsg: ChatMessageItem = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: response.response,
        agent_id: response.agent_id,
        model: response.model,
        tool_calls: response.tool_calls || [],
        status: response.status,
        approval_id: response.approval_id,
        execution_id: response.execution_id,
        tokens_input: response.tokens_input,
        tokens_output: response.tokens_output,
        duration_ms: response.duration_ms,
        created_at: new Date().toISOString()
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      const errorMsg = extractErrorMessage(err, 'Error occurred while contacting AI agent.');
      const errorItem: ChatMessageItem = {
        id: `error-${Date.now()}`,
        role: 'assistant',
        content: `⚠️ Agent Execution Error: ${errorMsg}`,
        agent_id: targetAgent,
        status: 'FAILED',
        created_at: new Date().toISOString()
      };
      setMessages((prev) => [...prev, errorItem]);
    } finally {
      setSending(false);
    }
  };

  // Handle Level B Approval decision inline
  const handleInlineApproval = async (approvalId: string, decision: 'APPROVED' | 'REJECTED') => {
    try {
      setActioningApprovalId(approvalId);
      await aiApi.actionApproval(approvalId, decision, `Founder direct chat decision: ${decision}`);
      setApprovalStatusMap((prev) => ({ ...prev, [approvalId]: decision }));
    } catch (err: any) {
      alert(`Approval action failed: ${extractErrorMessage(err)}`);
    } finally {
      setActioningApprovalId(null);
    }
  };

  return (
    <div className="space-y-4 pb-8 h-[calc(100vh-6.5rem)] flex flex-col">
      {/* ── Sub-Navigation Bar ────────────────────────────────────────────── */}
      <FounderSubNav />

      {/* ── Main Chat Workspace Grid (Sidebar + Chat View) ────────────────── */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-4 gap-4 min-h-0">
        {/* Left Column: Conversations History & Agent Picker ──────────────── */}
        <div className="bg-white border border-border rounded-xl shadow-xs p-4 flex flex-col space-y-4 lg:col-span-1 overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-gray-900 uppercase tracking-wider">Sessions</span>
            <button
              onClick={handleNewConversation}
              className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-lg bg-blue-50 hover:bg-blue-100 text-primary text-xs font-semibold transition-colors"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>New</span>
            </button>
          </div>

          {/* Target Specialist Selector */}
          <div className="space-y-1.5">
            <label className="text-[11px] font-semibold text-text-muted uppercase">Target Specialist</label>
            <select
              value={selectedAgentId}
              onChange={(e) => setSelectedAgentId(e.target.value)}
              className="w-full px-2.5 py-1.5 rounded-lg border border-border bg-surface-secondary text-xs font-semibold text-gray-900 outline-hidden"
            >
              {AVAILABLE_AGENTS.map((ag) => (
                <option key={ag.id} value={ag.id}>
                  {ag.name} ({ag.badge})
                </option>
              ))}
            </select>
          </div>

          {/* Conversations List */}
          <div className="flex-1 overflow-y-auto space-y-1 pr-1">
            {loadingConversations ? (
              <div className="text-xs text-text-muted py-6 text-center space-y-1">
                <RefreshCw className="w-4 h-4 animate-spin mx-auto text-primary" />
                <span>Loading sessions...</span>
              </div>
            ) : conversations.length === 0 ? (
              <div className="text-xs text-text-muted py-8 text-center">
                No past sessions. Click <strong>+ New</strong> to start.
              </div>
            ) : (
              conversations.map((c) => (
                <button
                  key={c.id}
                  onClick={() => handleSelectConversation(c.id)}
                  className={`w-full text-left p-2.5 rounded-lg text-xs transition-colors flex items-start space-x-2.5 ${
                    activeConversationId === c.id
                      ? 'bg-primary-light text-primary font-semibold border-l-3 border-primary'
                      : 'text-text-main hover:bg-surface-secondary'
                  }`}
                >
                  <MessageSquare className="w-3.5 h-3.5 mt-0.5 shrink-0 text-text-subtle" />
                  <div className="truncate flex-1">
                    <div className="truncate">{c.title || 'Untitled Session'}</div>
                    <div className="text-[10px] text-text-subtle font-normal mt-0.5 flex items-center justify-between">
                      <span>{c.agent_id}</span>
                      <span>{new Date(c.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Right Column: Chat Stream & Interactive Prompting ────────────────── */}
        <div className="bg-white border border-border rounded-xl shadow-xs flex flex-col lg:col-span-3 overflow-hidden">
          {/* Active Chat Header */}
          <div className="border-b border-border px-5 py-3 flex items-center justify-between bg-surface-secondary/40 shrink-0">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 rounded-lg bg-blue-50 text-primary flex items-center justify-center border border-blue-100">
                <Bot className="w-4 h-4" />
              </div>
              <div>
                <div className="flex items-center space-x-2">
                  <h3 className="text-sm font-bold text-gray-900">
                    {AVAILABLE_AGENTS.find((a) => a.id === selectedAgentId)?.name}
                  </h3>
                  <span className="px-2 py-0.2 rounded text-[10px] font-mono bg-blue-50 text-primary">
                    {selectedAgentId}
                  </span>
                </div>
                <p className="text-[11px] text-text-muted">
                  {AVAILABLE_AGENTS.find((a) => a.id === selectedAgentId)?.description}
                </p>
              </div>
            </div>

            {health?.status === 'AI_NOT_CONFIGURED' && (
              <span className="text-[11px] px-2.5 py-1 rounded-full font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                No Live OpenAI Key Set
              </span>
            )}
          </div>

          {/* Messages Stream View */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center space-y-4 max-w-lg mx-auto py-12">
                <div className="w-12 h-12 rounded-xl bg-blue-50 text-primary flex items-center justify-center border border-blue-100">
                  <Sparkles className="w-6 h-6 text-primary" />
                </div>
                <div className="space-y-1">
                  <h4 className="text-base font-bold text-gray-900">Founder AI Agent Workspace</h4>
                  <p className="text-xs text-text-muted">
                    Issue natural-language business directives. Agents query verified ERP database tools,
                    coordinate across specialists, and pause for approval on Level B actions.
                  </p>
                </div>

                {/* Prompt Starters */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full pt-2">
                  {PROMPT_SUGGESTIONS.map((s, idx) => (
                    <button
                      key={idx}
                      onClick={() => {
                        setSelectedAgentId(s.agent);
                        handleSendMessage(s.prompt, s.agent);
                      }}
                      className="p-3 text-left rounded-lg border border-border hover:border-primary hover:bg-blue-50/40 text-xs transition-colors space-y-1 group"
                    >
                      <div className="font-semibold text-gray-900 group-hover:text-primary flex items-center justify-between">
                        <span>{s.label}</span>
                        <ArrowRight className="w-3 h-3 text-text-subtle group-hover:text-primary" />
                      </div>
                      <p className="text-[11px] text-text-muted line-clamp-2 leading-relaxed">
                        "{s.prompt}"
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-2xl rounded-xl p-4 space-y-2.5 text-xs ${
                      msg.role === 'user'
                        ? 'bg-primary text-white rounded-br-none shadow-xs'
                        : 'bg-surface-secondary border border-border text-gray-900 rounded-bl-none shadow-2xs'
                    }`}
                  >
                    {/* Header for assistant message */}
                    {msg.role === 'assistant' && (
                      <div className="flex items-center justify-between border-b border-border/60 pb-1.5 text-[11px] text-text-muted">
                        <div className="flex items-center space-x-1.5">
                          <Bot className="w-3.5 h-3.5 text-primary" />
                          <span className="font-semibold text-gray-900">{msg.agent_id}</span>
                          {msg.model && <span className="font-mono text-[10px]">({msg.model})</span>}
                        </div>
                        {msg.status && (
                          <span
                            className={`px-2 py-0.2 rounded text-[10px] font-bold ${
                              msg.status === 'COMPLETED'
                                ? 'bg-emerald-100 text-emerald-800'
                                : msg.status === 'PENDING_APPROVAL'
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-rose-100 text-rose-800'
                            }`}
                          >
                            {msg.status}
                          </span>
                        )}
                      </div>
                    )}

                    {/* Message Content */}
                    <div className="whitespace-pre-wrap leading-relaxed">{msg.content}</div>

                    {/* Tool Calls Inspector Dropdown */}
                    {msg.tool_calls && msg.tool_calls.length > 0 && (
                      <div className="pt-2 border-t border-border/60 space-y-2">
                        <button
                          onClick={() =>
                            setExpandedToolMsgId(expandedToolMsgId === msg.id ? null : msg.id)
                          }
                          className="w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-white border border-border text-[11px] font-semibold text-primary hover:bg-blue-50/50 transition-colors"
                        >
                          <div className="flex items-center space-x-1.5">
                            <Wrench className="w-3.5 h-3.5 text-primary" />
                            <span>Executed {msg.tool_calls.length} ERP Database Tool(s)</span>
                          </div>
                          {expandedToolMsgId === msg.id ? (
                            <ChevronUp className="w-3.5 h-3.5" />
                          ) : (
                            <ChevronDown className="w-3.5 h-3.5" />
                          )}
                        </button>

                        {expandedToolMsgId === msg.id && (
                          <div className="space-y-2 pt-1">
                            {msg.tool_calls.map((tc, tcIdx) => (
                              <div
                                key={tcIdx}
                                className="p-3 bg-white rounded-lg border border-border font-mono text-[11px] space-y-1.5"
                              >
                                <div className="flex items-center justify-between font-bold text-gray-900">
                                  <span>{tc.tool}</span>
                                  {tc.duration_ms && (
                                    <span className="text-[10px] text-text-subtle font-normal">
                                      {tc.duration_ms}ms
                                    </span>
                                  )}
                                </div>
                                {tc.args && Object.keys(tc.args).length > 0 && (
                                  <div className="text-[10px] text-gray-700 bg-gray-50 p-1.5 rounded">
                                    <strong className="text-gray-900">Args:</strong>{' '}
                                    {JSON.stringify(tc.args)}
                                  </div>
                                )}
                                {tc.result && (
                                  <div className="text-[10px] text-emerald-800 bg-emerald-50/60 p-1.5 rounded max-h-36 overflow-y-auto">
                                    <strong className="text-emerald-950">Result:</strong>{' '}
                                    {typeof tc.result === 'object'
                                      ? JSON.stringify(tc.result, null, 2)
                                      : String(tc.result)}
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Inline Level B Approval Action Trigger */}
                    {msg.approval_id && (
                      <div className="p-3 rounded-lg border border-amber-200 bg-amber-50 text-amber-900 space-y-2 mt-2">
                        <div className="flex items-center space-x-1.5 font-bold text-[11px]">
                          <ShieldAlert className="w-4 h-4 text-amber-700" />
                          <span>Level B Governance Approval Required</span>
                        </div>
                        <p className="text-[11px]">
                          This operation modifies critical ERP data and was paused for explicit Founder confirmation.
                        </p>

                        {approvalStatusMap[msg.approval_id] ? (
                          <div className="font-bold text-[11px] text-emerald-700 flex items-center space-x-1">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            <span>Decision Registered: {approvalStatusMap[msg.approval_id]}</span>
                          </div>
                        ) : (
                          <div className="flex items-center space-x-2 pt-1">
                            <button
                              disabled={actioningApprovalId === msg.approval_id}
                              onClick={() => handleInlineApproval(msg.approval_id!, 'APPROVED')}
                              className="inline-flex items-center space-x-1 px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-bold transition-colors disabled:opacity-50"
                            >
                              <Check className="w-3 h-3" />
                              <span>Approve & Execute</span>
                            </button>
                            <button
                              disabled={actioningApprovalId === msg.approval_id}
                              onClick={() => handleInlineApproval(msg.approval_id!, 'REJECTED')}
                              className="inline-flex items-center space-x-1 px-3 py-1 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-[11px] font-bold transition-colors disabled:opacity-50"
                            >
                              <X className="w-3 h-3" />
                              <span>Reject</span>
                            </button>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Metadata strip */}
                    {msg.role === 'assistant' && (
                      <div className="text-[10px] text-text-subtle flex items-center justify-between pt-1">
                        <span>
                          {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                        {msg.tokens_input !== undefined && (
                          <span>
                            Tokens: {(msg.tokens_input + (msg.tokens_output || 0)).toLocaleString()}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Interactive Prompt Input Box */}
          <div className="border-t border-border p-3.5 bg-white space-y-2 shrink-0">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSendMessage();
              }}
              className="flex items-center space-x-2"
            >
              <input
                type="text"
                value={inputPrompt}
                onChange={(e) => setInputPrompt(e.target.value)}
                placeholder={`Ask ${AVAILABLE_AGENTS.find((a) => a.id === selectedAgentId)?.name} or instruct an action...`}
                disabled={sending}
                className="flex-1 px-3.5 py-2.5 rounded-lg border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-hidden text-xs text-text-main"
              />
              <button
                type="submit"
                disabled={sending || !inputPrompt.trim()}
                className="px-4 py-2.5 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-semibold flex items-center space-x-1.5 transition-colors disabled:opacity-50 disabled:cursor-not-allowed shadow-2xs"
              >
                {sending ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    <span>Executing...</span>
                  </>
                ) : (
                  <>
                    <Send className="w-3.5 h-3.5" />
                    <span>Send</span>
                  </>
                )}
              </button>
            </form>

            <div className="flex items-center justify-between text-[11px] text-text-subtle px-1">
              <span>
                Connected to <strong className="font-mono text-gray-800">/api/v1/ai/chat</strong>
              </span>
              <span>Directives enforce strict Level B approval governance</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AIChatPage;
