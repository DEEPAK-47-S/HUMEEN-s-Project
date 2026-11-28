import { describe, it, expect, beforeEach } from 'vitest';
import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { FounderGuard } from '../components/auth/FounderGuard';
import { useAuthStore } from '../stores/authStore';

describe('FounderGuard RBAC & Security', () => {
  beforeEach(() => {
    useAuthStore.setState({
      user: null,
      token: null,
      activeBranchId: null,
    });
  });

  it('redirects unauthenticated users to /login', () => {
    render(
      <MemoryRouter initialEntries={['/founder']}>
        <Routes>
          <Route path="/login" element={<div>Login Page</div>} />
          <Route
            path="/founder"
            element={
              <FounderGuard>
                <div>Protected Founder Content</div>
              </FounderGuard>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Login Page')).toBeDefined();
    expect(screen.queryByText('Protected Founder Content')).toBeNull();
  });

  it('redirects authenticated non-Founder employees to /', () => {
    useAuthStore.setState({
      token: 'fake-jwt-token',
      user: {
        id: 'emp-1',
        email: 'employee@humeen.com',
        is_active: true,
        is_mfa_enabled: false,
        roles: ['Employee', 'Sales Executive'],
      },
      activeBranchId: 'chn-branch',
    });

    render(
      <MemoryRouter initialEntries={['/founder']}>
        <Routes>
          <Route path="/" element={<div>Main Dashboard</div>} />
          <Route
            path="/founder"
            element={
              <FounderGuard>
                <div>Protected Founder Content</div>
              </FounderGuard>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Main Dashboard')).toBeDefined();
    expect(screen.queryByText('Protected Founder Content')).toBeNull();
  });

  it('permits authenticated Founder role to view protected content', () => {
    useAuthStore.setState({
      token: 'founder-jwt-token',
      user: {
        id: 'founder-1',
        email: 'founder@humeen.com',
        is_active: true,
        is_mfa_enabled: true,
        roles: ['Founder', 'Super Admin'],
      },
      activeBranchId: null,
    });

    render(
      <MemoryRouter initialEntries={['/founder']}>
        <Routes>
          <Route path="/" element={<div>Main Dashboard</div>} />
          <Route
            path="/founder"
            element={
              <FounderGuard>
                <div>Protected Founder Content</div>
              </FounderGuard>
            }
          />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText('Protected Founder Content')).toBeDefined();
  });
});
