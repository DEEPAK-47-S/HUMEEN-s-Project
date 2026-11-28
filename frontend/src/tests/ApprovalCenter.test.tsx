import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ApprovalCenterPage } from '../pages/founder/ApprovalCenterPage';
import api from '../services/api';
import { useAuthStore } from '../stores/authStore';

vi.mock('../services/api');

const mockApprovals = [
  {
    id: 'app-12345678-aaaa',
    company_id: 'comp-1',
    execution_id: 'exec-1',
    requesting_agent_id: 'hr_specialist',
    requesting_user_id: 'user-other',
    action_type: 'approve_leave_application',
    action_description: 'Approve medical leave for John Doe',
    payload_json: JSON.stringify({ leave_id: 'leave-1', reason: 'Medical' }),
    risk_level: 'HIGH',
    status: 'PENDING',
    expires_at: new Date(Date.now() + 3600000 * 5).toISOString(),
    created_at: new Date().toISOString(),
  },
  {
    id: 'app-87654321-bbbb',
    company_id: 'comp-1',
    execution_id: 'exec-2',
    requesting_agent_id: 'crm_specialist',
    requesting_user_id: 'user-founder-self',
    action_type: 'create_deal',
    action_description: 'Create deal for Acme Corp ($50,000)',
    payload_json: JSON.stringify({ title: 'Acme Deal', value: 50000 }),
    risk_level: 'HIGH',
    status: 'PENDING',
    expires_at: new Date(Date.now() + 3600000 * 12).toISOString(),
    created_at: new Date().toISOString(),
  },
];

describe('ApprovalCenterPage (Milestone 4)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAuthStore.setState({
      user: {
        id: 'user-founder-self',
        email: 'founder@humeen.com',
        full_name: 'Founder User',
        role: 'FOUNDER',
      } as any,
      token: 'mock-jwt-token',
    });
    (api.get as any).mockResolvedValue({ data: mockApprovals });
  });

  it('renders pending approvals and displays governance badges', async () => {
    render(
      <MemoryRouter>
        <ApprovalCenterPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Approval Management Center')).toBeDefined();
      expect(screen.getByText('approve_leave_application')).toBeDefined();
      expect(screen.getByText('create_deal')).toBeDefined();
    });

    expect(screen.getAllByText(/HIGH Risk/i).length).toBeGreaterThan(0);
  });

  it('enforces self-approval policy blocking when requesting_user_id matches current user', async () => {
    render(
      <MemoryRouter>
        <ApprovalCenterPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('create_deal')).toBeDefined();
    });

    // The second card is initiated by user-founder-self
    expect(screen.getByText(/Self-Approval Blocked:/i)).toBeDefined();

    const approveButtons = screen.getAllByRole('button', { name: /Approve & Execute/i });
    expect(approveButtons.length).toBe(2);

    // The self-approval button should be disabled
    expect((approveButtons[1] as HTMLButtonElement).disabled).toBe(true);
    // The other approval button should be enabled
    expect((approveButtons[0] as HTMLButtonElement).disabled).toBe(false);
  });

  it('opens payload inspector modal on button click', async () => {
    render(
      <MemoryRouter>
        <ApprovalCenterPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('approve_leave_application')).toBeDefined();
    });

    const inspectButtons = screen.getAllByRole('button', { name: /Inspect Payload Arguments/i });
    fireEvent.click(inspectButtons[0]);

    expect(screen.getByText('Tool Payload Inspector')).toBeDefined();
    expect(screen.getByText(/"leave_id": "leave-1"/i)).toBeDefined();

    const closeBtn = screen.getByRole('button', { name: /Close Inspector/i });
    fireEvent.click(closeBtn);
    expect(screen.queryByText('Tool Payload Inspector')).toBeNull();
  });
});
