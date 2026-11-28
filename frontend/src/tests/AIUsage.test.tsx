import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AIUsagePage } from '../pages/founder/AIUsagePage';
import api from '../services/api';

vi.mock('../services/api');

const mockBudget = {
  daily_budget_usd: 10.0,
  daily_spent_usd: 2.45,
  daily_remaining_usd: 7.55,
  monthly_budget_usd: 200.0,
  monthly_spent_usd: 35.8,
  monthly_remaining_usd: 164.2,
  budget_limit_exceeded: false,
  total_requests_today: 42,
  total_tokens_today: 28450,
};

const mockExecutions = [
  {
    id: 'exec-1',
    agent_id: 'hr_specialist',
    tokens_input: 1200,
    tokens_output: 350,
    duration_ms: 1250,
    status: 'COMPLETED',
    started_at: new Date().toISOString(),
  },
  {
    id: 'exec-2',
    agent_id: 'crm_specialist',
    tokens_input: 800,
    tokens_output: 220,
    duration_ms: 980,
    status: 'COMPLETED',
    started_at: new Date().toISOString(),
  },
];

describe('AIUsagePage (Milestone 5)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (api.get as any).mockImplementation((url: string) => {
      if (url === '/ai/usage') {
        return Promise.resolve({ data: mockBudget });
      }
      if (url.startsWith('/ai/executions')) {
        return Promise.resolve({ data: mockExecutions });
      }
      return Promise.reject(new Error('Unknown URL'));
    });
  });

  it('renders daily and monthly spend metrics and budget limits', async () => {
    render(
      <MemoryRouter>
        <AIUsagePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Usage & Cost Monitoring')).toBeDefined();
      expect(screen.getByText('$2.4500')).toBeDefined();
      expect(screen.getByText('$35.8000')).toBeDefined();
      expect(screen.getByText('28,450')).toBeDefined();
    });

    expect(screen.getByText(/Usage by Specialist Agent/i)).toBeDefined();
    expect(screen.getByText('hr_specialist')).toBeDefined();
    expect(screen.getByText('crm_specialist')).toBeDefined();
  });

  it('displays official OpenAI LLM model rates table', async () => {
    render(
      <MemoryRouter>
        <AIUsagePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('LLM Model Rates')).toBeDefined();
      expect(screen.getByText(/GPT-4o \(Default\)/i)).toBeDefined();
      expect(screen.getByText(/\$2.50 \/ \$10.00/i)).toBeDefined();
    });
  });
});
