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
      <div className="min-h-screen flex flex-col lg:flex-row bg-slate-950 text-white antialiased relative overflow-hidden">
        {/* Full-bleed atmospheric background */}
        <div className="absolute inset-0 bg-gradient-to-br from-slate-950 via-blue-950 to-indigo-950" />
        <div className="absolute inset-0 opacity-30 bg-[radial-gradient(circle_at_20%_30%,#38bdf8,transparent_45%),radial-gradient(circle_at_80%_75%,#2563eb,transparent_50%)]" />

        {/* Left Panel: Brand & Cinematic Corporate Visual */}
        <div className="relative z-10 flex-1 flex flex-col justify-between p-8 sm:p-12 lg:p-16">
          <div className="inline-flex items-center space-x-3">
            <img
              src="/humeen-logo.svg"
              alt="HUMEEN OS Emblem"
              className="w-10 h-10 rounded-lg object-contain border border-white/20 bg-white/10 p-1 shadow-sm"
            />
            <div>
              <span className="text-2xl font-black tracking-tight text-white">HUMEEN</span>
              <span className="text-2xl font-black text-sky-400 ml-1">OS</span>
            </div>
          </div>

          <div className="my-8 lg:my-auto max-w-lg space-y-4">
            <div className="inline-flex items-center px-3 py-1 rounded-full bg-white/10 border border-white/15 backdrop-blur-md text-[11px] font-semibold text-sky-300">
              <Building2 className="w-3.5 h-3.5 mr-1.5" />
              Chennai (CH) &amp; Coimbatore (CBE) Unified Operations
            </div>
            <h1 className="text-3xl sm:text-4xl font-extrabold leading-tight tracking-tight text-white">
              Enterprise Unified Company Operating System
            </h1>
            <p className="text-sm text-slate-300 leading-relaxed">
              18 integrated ERP modules, strict branch-scoped governance, real-time financial telemetry, and historical executive intelligence.
            </p>
          </div>

          <div className="hidden sm:grid grid-cols-3 gap-4 pt-6 border-t border-white/10 text-xs max-w-lg">
            <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-lg p-3">
              <div className="text-sky-300 font-bold">MySQL 8.4</div>
              <div className="text-[11px] text-slate-300 mt-0.5">ACID Persistence</div>
            </div>
            <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-lg p-3">
              <div className="text-sky-300 font-bold">18 Modules</div>
              <div className="text-[11px] text-slate-300 mt-0.5">Unified ERP</div>
            </div>
            <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-lg p-3">
              <div className="text-sky-300 font-bold">RBAC</div>
              <div className="text-[11px] text-slate-300 mt-0.5">Branch Scoped</div>
            </div>
          </div>
        </div>

        {/* Right Panel: Dark Frosted-Glass Login Form */}
        <div className="relative z-10 w-full lg:w-[460px] xl:w-[500px] flex flex-col justify-center px-6 py-10 sm:px-12 bg-slate-950/75 backdrop-blur-2xl border-t lg:border-t-0 lg:border-l border-white/15 shadow-2xl">
          <div className="mx-auto w-full max-w-sm">
            <h2 className="text-2xl font-bold text-white tracking-tight">
              Sign in to Workspace
            </h2>
            <p className="mt-1.5 text-xs text-slate-300">
              Use your branch identifier (<code className="text-[11px] bg-white/10 text-sky-300 px-1.5 py-0.5 rounded">@humeench.com</code> / <code className="text-[11px] bg-white/10 text-sky-300 px-1.5 py-0.5 rounded">@humeencbe.com</code>)
            </p>

            {error && (
              <div className="mt-5 p-3 rounded-lg bg-red-500/15 border border-red-400/30 text-red-200 text-xs font-medium flex items-center space-x-2">
                <span className="w-1.5 h-1.5 rounded-full bg-red-400 flex-shrink-0"></span>
                <span>{error}</span>
              </div>
            )}

            <form className="mt-6 space-y-4" onSubmit={handleLogin}>
              <div>
                <label className="block text-xs font-semibold text-slate-200 mb-1.5">
                  Work Email / Login ID
                </label>
                <div className="relative rounded-lg">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                    <Mail className="h-4 w-4" />
                  </div>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="block w-full pl-9 pr-3 py-2.5 text-xs bg-white/10 border border-white/20 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-400 focus:border-transparent transition-all"
                    placeholder="username@humeench.com"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-200 mb-1.5">
                  Password
                </label>
                <div className="relative rounded-lg">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                    <Lock className="h-4 w-4" />
                  </div>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="block w-full pl-9 pr-10 py-2.5 text-xs bg-white/10 border border-white/20 rounded-lg text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-400 focus:border-transparent transition-all"
                    placeholder="••••••••••••"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-white transition-colors"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full flex justify-center items-center py-2.5 px-4 border border-transparent rounded-lg shadow-lg text-xs font-bold text-slate-950 bg-sky-400 hover:bg-sky-300 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-sky-400 transition-all disabled:opacity-50"
                >
                  {loading ? 'Authenticating...' : 'Sign In to Workspace'}
                  <ArrowRight className="ml-2 h-4 w-4" />
                </button>
              </div>
            </form>

            <div className="mt-8 pt-5 border-t border-white/10 flex items-center justify-center space-x-1.5 text-[11px] text-slate-400">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              <span>Role-Based Access Control • Tamper-Proof Audit Logging</span>
            </div>
          </div>
        </div>
      </div>
    </>
  );
};
