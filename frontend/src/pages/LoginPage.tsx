import React, { useState } from 'react';
import { useAuthStore } from '../stores/authStore';
import api from '../services/api';
import { ShieldCheck, ArrowRight, Building2, CheckCircle2, Lock, Mail, Sparkles } from 'lucide-react';
import { extractErrorMessage } from '../utils/errors';
import { IntroSplash } from '../components/common/IntroSplash';

export const LoginPage: React.FC = () => {
  const [showSplash, setShowSplash] = useState(true);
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
      setError(extractErrorMessage(err, 'Invalid email or password'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {showSplash && <IntroSplash onComplete={() => setShowSplash(false)} />}
      <div className="min-h-screen bg-surface-secondary flex flex-col justify-center py-12 sm:px-6 lg:px-8 antialiased">
        <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
          {/* Brand Logo & Name */}
          <div className="inline-flex items-center justify-center space-x-2.5 mb-3">
            <img 
              src="/humeen-logo.svg" 
              alt="HUMEEN OS Emblem" 
              className="w-10 h-10 rounded object-contain border border-blue-200 shadow-xs" 
            />
            <span className="text-2xl font-black tracking-tight text-navy">HUMEEN</span>
            <span className="text-2xl font-black text-primary">OS</span>
          </div>
          <h2 className="text-base font-bold text-text-main">
            Enterprise Unified Company Operating System
          </h2>
          <p className="mt-1 text-xs text-text-muted">
            Chennai HQ &amp; Coimbatore Multi-Branch Enterprise ERP
          </p>
        </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md px-4 sm:px-0">
        <div className="bg-white py-8 px-6 sm:px-10 shadow-xs border border-border rounded-lg">
          {error && (
            <div className="mb-5 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-medium flex items-center space-x-2">
              <span className="w-1.5 h-1.5 rounded-full bg-red-500"></span>
              <span>{error}</span>
            </div>
          )}

          <form className="space-y-4" onSubmit={handleLogin}>
            <div>
              <label className="block text-xs font-semibold text-text-main mb-1.5">
                Work Email Address
              </label>
              <div className="relative rounded-lg shadow-2xs">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-text-subtle">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="block w-full pl-9 pr-3 py-2 text-xs border border-border rounded-lg text-text-main placeholder-text-subtle focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
                  placeholder="name@humeen.com"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-text-main mb-1.5">
                Password
              </label>
              <div className="relative rounded-lg shadow-2xs">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-text-subtle">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="block w-full pl-9 pr-3 py-2 text-xs border border-border rounded-lg text-text-main placeholder-text-subtle focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
                  placeholder="••••••••••••"
                />
              </div>
            </div>

            <div className="pt-1">
              <button
                type="submit"
                disabled={loading}
                className="w-full flex justify-center items-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-xs font-bold text-white bg-primary hover:bg-primary-hover focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary transition-all disabled:opacity-50"
              >
                {loading ? 'Authenticating...' : 'Sign In to Workspace'}
                <ArrowRight className="ml-2 h-4 w-4" />
              </button>
            </div>
          </form>

          {/* Demo Access Note */}
          <div className="mt-6 pt-4 border-t border-border text-center">
            <p className="text-[11px] text-text-muted">
              Standard corporate credentials required for workspace entry.
            </p>
          </div>
        </div>

        {/* Security Footer Notice */}
        <div className="mt-5 text-center text-[11px] text-text-subtle flex items-center justify-center space-x-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
          <span>Role-Based Access Control • Tamper-Proof Audit Logging</span>
        </div>
      </div>
    </div>
    </>
  );
};
