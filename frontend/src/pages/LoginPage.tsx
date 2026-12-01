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
      <div
        className="min-h-screen flex flex-col lg:flex-row bg-slate-950 text-white antialiased relative overflow-hidden bg-cover bg-center"
        style={{ backgroundImage: "url('/login-bg.jpg')" }}
      >
        {/* Left Panel (60% on Desktop, Compact Header on Mobile) */}
        <div className="relative z-10 w-full lg:w-3/5 flex flex-col items-center justify-center px-5 py-6 sm:px-8 sm:py-10 lg:py-0 bg-slate-950/30">
          <div className="flex flex-col items-center text-center max-w-md lg:-mt-16">
            <div className="inline-flex items-center space-x-3 sm:space-x-4 mb-2 sm:mb-4">
              <img
                src="/humeen-logo.png"
                alt="HUMEEN OS Emblem"
                className="w-16 h-16 sm:w-20 sm:h-20 lg:w-24 lg:h-24 rounded-2xl object-contain bg-[#0002D5] p-2 shadow-xl border border-white/20"
              />
              <span className="text-2xl sm:text-3xl lg:text-4xl font-extrabold tracking-tight text-white">
                HUMEEN OS
              </span>
            </div>
            <p className="text-xs sm:text-base lg:text-lg font-medium text-slate-100 leading-relaxed">
              Enter your corporate credentials and start
              <br className="hidden sm:inline" /> your unified enterprise journey with us
            </p>
          </div>
        </div>

        {/* Right Panel (40% on Desktop, Full-Width Card on Mobile) */}
        <div className="relative z-10 w-full lg:w-2/5 flex-1 lg:min-h-screen flex flex-col justify-center px-4 py-6 sm:px-10 lg:px-12 xl:px-16 bg-slate-950/15 backdrop-blur-[2px]">
          <div className="mx-auto w-full max-w-md bg-slate-950/25 backdrop-blur-sm p-6 sm:p-8 rounded-2xl shadow-2xl">
            <h2 className="text-3xl font-bold tracking-tight !text-white" style={{ color: '#ffffff' }}>
              Login
            </h2>
            <p className="mt-2 text-xs text-slate-300">
              Access HUMEEN OS across Chennai (<code className="text-sky-300">@humeench.com</code>) &amp; Coimbatore (<code className="text-sky-300">@humeencbe.com</code>)
            </p>

            {error && (
              <div className="mt-5 p-3 rounded-lg bg-red-500/15 border border-red-400/30 text-red-200 text-xs font-medium flex items-center space-x-2">
                <span className="w-1.5 h-1.5 rounded-full bg-red-400 flex-shrink-0"></span>
                <span>{error}</span>
              </div>
            )}

            <form className="mt-7 space-y-5" onSubmit={handleLogin}>
              <div>
                <label className="block text-xs font-medium text-slate-200 mb-2">
                  Username / Login ID
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="block w-full px-4 py-3 text-xs bg-white/5 border border-white/25 rounded-md text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-white/40 focus:border-white/50 transition-all"
                  placeholder="username@humeench.com"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-200 mb-2">
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="block w-full px-4 pr-10 py-3 text-xs bg-white/5 border border-white/25 rounded-md text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-white/40 focus:border-white/50 transition-all"
                    placeholder="Min. 8 character"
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

              <div className="flex items-center justify-between text-xs pt-1">
                <label className="inline-flex items-center space-x-2 text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    className="rounded border-white/30 bg-transparent text-white focus:ring-0"
                  />
                  <span>Remember me</span>
                </label>
                <span
                  title="Contact your System Administrator to reset corporate credentials"
                  className="text-slate-400 cursor-not-allowed"
                >
                  Forget password?
                </span>
              </div>

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full flex justify-center items-center py-3 px-4 rounded-md shadow-lg text-xs font-bold text-slate-950 bg-white hover:bg-slate-100 focus:outline-none focus:ring-2 focus:ring-white/60 transition-all disabled:opacity-50"
                >
                  {loading ? 'Authenticating...' : 'Login'}
                </button>
              </div>
            </form>

            <div className="mt-7 flex items-center justify-center space-x-1.5 text-[11px] text-slate-400">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
              <span>Role-Based Access Control • Tamper-Proof Audit Logging</span>
            </div>
          </div>
        </div>
      </div>
    </>
  );
};
