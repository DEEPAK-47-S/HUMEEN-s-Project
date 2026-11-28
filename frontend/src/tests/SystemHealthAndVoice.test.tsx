import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios from 'axios';
import { SystemHealthPage } from '../pages/founder/SystemHealthPage';
import { VoiceAssistantPage } from '../pages/founder/VoiceAssistantPage';
import api from '../services/api';

vi.mock('../services/api');

describe('SystemHealthPage (Milestone 7)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(axios, 'get').mockResolvedValue({
      data: {
        status: 'healthy',
        service: 'HUMEEN OS Enterprise Backend',
        version: '1.0.0',
        environment: 'development',
      },
    });

    (api.get as any).mockImplementation((url: string) => {
      if (url === '/ai/health') {
        return Promise.resolve({
          data: {
            status: 'AI_READY',
            is_enabled: true,
            is_configured: true,
            default_model: 'gpt-4o',
            reasoning_model: 'o3-mini',
            realtime_voice_enabled: false,
            daily_budget_usd: 10.0,
            monthly_budget_usd: 200.0,
          },
        });
      }
      if (url === '/dashboard/overview') {
        return Promise.resolve({
          data: {
            total_employees: 15,
            active_projects: 4,
          },
        });
      }
      return Promise.reject(new Error('Unknown URL'));
    });
  });

  it('renders all 6 system infrastructure components with honest statuses', async () => {
    render(
      <MemoryRouter>
        <SystemHealthPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('System Health & Integration Monitoring')).toBeDefined();
      expect(screen.getByText('FastAPI Backend Core')).toBeDefined();
      expect(screen.getByText('Primary Database & ORM')).toBeDefined();
      expect(screen.getByText('OpenAI Agent Orchestrator')).toBeDefined();
      expect(screen.getByText('Level B Governance Gate')).toBeDefined();
      expect(screen.getByText('Redis Broker & Celery Tasks')).toBeDefined();
      expect(screen.getByText('Voice Assistant Interface')).toBeDefined();
    });

    expect(screen.getByText('FastAPI Application Server Online')).toBeDefined();
    expect(screen.getByText(/DEVELOPMENT \/ SQLITE MODE/i)).toBeDefined();
  });
});

describe('VoiceAssistantPage (Milestone 8)', () => {
  it('renders bilingual controls, microphone trigger and prototype roadmap disclosure', () => {
    render(
      <MemoryRouter>
        <VoiceAssistantPage />
      </MemoryRouter>
    );

    expect(screen.getByText('Founder Voice Assistant (Browser Speech Prototype)')).toBeDefined();
    expect(screen.getByText('English (en-US)')).toBeDefined();
    expect(screen.getByText('தமிழ் (ta-IN)')).toBeDefined();
    expect(screen.getByText(/Capability Classification: Browser Voice Prototype/i)).toBeDefined();
    expect(screen.getByText(/Target Agent:/i)).toBeDefined();
  });
});
