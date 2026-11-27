import React, { useState } from 'react';
import { useAuthStore } from '../stores/authStore';
import api from '../services/api';
import { ShieldCheck, ArrowRight, Building2, CheckCircle2 } from 'lucide-react';

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const setAuth = useAuthStore((state) => state.setAuth);

  const handleLogin = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.post('/auth/login', { email, password });
      setAuth(
        {
          id: res.data.user_id,
          email: res.data.email,
          is_active: true,
          is_mfa_enabled: false,
          default_branch_id: res.data.default_branch_id,
          roles: res.data.roles,
        },
        res.data.access_token
      );
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid email or password');
    } finally {
      setLoading(false);
    }
  };

  const quickLogin = (userEmail: string, userPass: string) => {
    setEmail(userEmail);
    setPassword(userPass);
    // Trigger login directly
    api.post('/auth/login', { email: userEmail, password: userPass })
      .then((res) => {
        setAuth(
          {
            id: res.data.user_id,
            email: res.data.email,
            is_active: true,
            is_mfa_enabled: false,
            default_branch_id: res.data.default_branch_id,
            roles: res.data.roles,
          },
          res.data.access_token
        );
      })
      .catch((err) => setError(err.response?.data?.detail || 'Login failed'));
  };

  return (
    <div className="min-h-screen bg-surface-secondary flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo Card */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-primary text-white font-extrabold text-2xl shadow-md mb-3">
            H
          </div>
          <h1 className="text-2xl font-bold text-navy tracking-tight">HUMEEN OS</h1>
          <p className="text-sm text-text-muted mt-1">Enterprise ERP & AI Company Operating System</p>
        </div>

        {/* Login Box */}
        <div className="bg-white rounded-2xl border border-border shadow-sm p-8">
          <h2 className="text-lg font-bold text-text-main mb-6">Sign in to your account</h2>

          {error && (
            <div className="mb-5 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs font-medium">
              {error}
            </div>
          )}

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-text-main uppercase tracking-wider mb-1.5">
                Work Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@humeen.com"
                className="w-full px-3.5 py-2.5 border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-text-main uppercase tracking-wider mb-1.5">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2.5 border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-primary hover:bg-primary-hover text-white font-semibold py-2.5 rounded-lg text-sm transition-colors flex items-center justify-center space-x-2 shadow-sm disabled:opacity-50"
            >
              <span>{loading ? 'Authenticating...' : 'Sign in'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {/* Quick Demo Logins — strictly excluded from production bundles */}
          {import.meta.env.DEV && (
            <div className="mt-8 pt-6 border-t border-border">
              <span className="text-xs font-semibold text-text-muted uppercase tracking-wider block mb-3">
                Development Test Credentials
              </span>
              <div className="space-y-2">
                <button
                  type="button"
                  onClick={() => quickLogin('founder@humeen.com', 'founder12345')}
                  className="w-full text-left p-2.5 rounded-lg border border-blue-200 bg-blue-50/50 hover:bg-blue-100/50 text-xs flex items-center justify-between transition-colors"
                >
                  <div>
                    <span className="font-semibold text-primary block">Founder / Super Admin</span>
                    <span className="text-text-muted">founder@humeen.com</span>
                  </div>
                  <span className="text-[10px] bg-primary text-white px-2 py-0.5 rounded font-medium">All Branches</span>
                </button>

                <button
                  type="button"
                  onClick={() => quickLogin('kavitha.r@humeen.com', 'humeen12345')}
                  className="w-full text-left p-2.5 rounded-lg border border-border hover:bg-surface-secondary text-xs flex items-center justify-between transition-colors"
                >
                  <div>
                    <span className="font-semibold text-text-main block">Chennai Employee</span>
                    <span className="text-text-muted">kavitha.r@humeen.com</span>
                  </div>
                  <span className="text-[10px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-medium">Chennai (CHN)</span>
                </button>

                <button
                  type="button"
                  onClick={() => quickLogin('murugan.s@humeen.com', 'humeen12345')}
                  className="w-full text-left p-2.5 rounded-lg border border-border hover:bg-surface-secondary text-xs flex items-center justify-between transition-colors"
                >
                  <div>
                    <span className="font-semibold text-text-main block">Coimbatore Finance Mgr</span>
                    <span className="text-text-muted">murugan.s@humeen.com</span>
                  </div>
                  <span className="text-[10px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded font-medium">Coimbatore (CBE)</span>
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="text-center mt-6 text-xs text-text-subtle">
          Unified Multi-Branch Architecture &bull; Secured with RBAC &bull; Python & MySQL
        </div>
      </div>
    </div>
  );
};
