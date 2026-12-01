import React, { useState } from 'react';
import { useAuthStore } from '../stores/authStore';
import api from '../services/api';
import { ShieldCheck, ArrowRight, Lock, Mail, Eye, EyeOff, Building2 } from 'lucide-react';
import { extractErrorMessage } from '../utils/errors';
import { IntroSplash } from '../components/common/IntroSplash';

export const LoginPage: React.FC = () => {
  const [showSplash, setShowSplash] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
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
      <div className="min-h-screen flex bg-white antialiased">
        {/* Left Panel: Enterprise Login Form */}
        <div className="flex-1 flex flex-col justify-center px-6 py-10 sm:px-12 lg:px-16 xl:px-24 bg-white">
          <div className="mx-auto w-full max-w-sm">
            <div className="inline-flex items-center space-x-2.5 mb-6">
              <img
                src="/humeen-logo.svg"
                alt="HUMEEN OS Emblem"
                className="w-9 h-9 rounded-lg object-contain border border-blue-200 shadow-xs"
              />
              <span className="text-2xl font-black tracking-tight text-navy">HUMEEN</span>
              <span className="text-2xl font-black text-primary">OS</span>
            </div>

            <h1 className="text-xl font-bold text-navy tracking-tight">
              Welcome back
            </h1>
            <p className="mt-1 text-xs text-text-muted">
              Sign in with your branch corporate identifier (<code className="text-[11px] bg-slate-100 px-1 rounded">@homeench.com</code> / <code className="text-[11px] bg-slate-100 px-1 rounded">@homeencb.com</code>)
            </p>

            {error && (
              <div className="mt-5 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs font-medium flex items-center space-x-2">
                <span className="w-1.5 h-1.5 rounded-full bg-red-500 flex-shrink-0"></span>
                <span>{error}</span>
              </div>
            )}

            <form className="mt-6 space-y-4" onSubmit={handleLogin}>
              <div>
                <label className="block text-xs font-semibold text-text-main mb-1.5">
                  Work Email / Login ID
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
                    className="block w-full pl-9 pr-3 py-2.5 text-xs border border-border rounded-lg text-text-main placeholder-text-subtle focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
                    placeholder="username@homeench.com"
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
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="block w-full pl-9 pr-10 py-2.5 text-xs border border-border rounded-lg text-text-main placeholder-text-subtle focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
                    placeholder="••••••••••••"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute inset-y-0 right-0 pr-3 flex items-center text-text-subtle hover:text-navy transition-colors"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <div className="pt-2">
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

            <div className="mt-8 pt-5 border-t border-border flex items-center justify-center space-x-1.5 text-[11px] text-text-subtle">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
              <span>Role-Based Access Control • Tamper-Proof Audit Logging</span>
            </div>
          </div>
        </div>

        {/* Right Panel: Premium Enterprise Visual */}
        <div className="hidden lg:flex lg:w-1/2 relative overflow-hidden bg-gradient-to-br from-slate-950 via-blue-950 to-indigo-950 text-white p-12 flex-col justify-between">
          <div className="absolute inset-0 opacity-20 bg-[radial-gradient(circle_at_30%_20%,#38bdf8,transparent_45%),radial-gradient(circle_at_80%_80%,#2563eb,transparent_50%)]" />
          <div className="relative z-10 flex items-center space-x-2 text-xs font-semibold tracking-wider uppercase text-sky-300">
            <Building2 className="w-4 h-4" />
            <span>Humeen Technologies • Enterprise OS</span>
          </div>

          <div className="relative z-10 my-auto max-w-md space-y-5">
            <div className="inline-flex items-center px-3 py-1 rounded-full bg-white/10 border border-white/15 backdrop-blur-md text-[11px] font-medium text-sky-200">
              Chennai (CH) &amp; Coimbatore (CBE) Unified Operations
            </div>
            <h2 className="text-3xl font-extrabold leading-tight tracking-tight">
              Enterprise Unified Company Operating System
            </h2>
            <p className="text-sm text-slate-300 leading-relaxed">
              18 integrated ERP modules, strict branch-scoped governance, real-time financial telemetry, and role-based executive intelligence.
            </p>
          </div>

          <div className="relative z-10 grid grid-cols-3 gap-4 pt-6 border-t border-white/10 text-xs">
            <div className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-lg p-3">
              <div className="text-sky-300 font-bold">MySQL 8.4</div>
              <div className="text-[11px] text-slate-400 mt-0.5">ACID Persistence</div>
            </div>
            <div className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-lg p-3">
              <div className="text-sky-300 font-bold">18 Modules</div>
              <div className="text-[11px] text-slate-400 mt-0.5">Unified ERP</div>
            </div>
            <div className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-lg p-3">
              <div className="text-sky-300 font-bold">RBAC</div>
              <div className="text-[11px] text-slate-400 mt-0.5">Branch Scoped</div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
};
