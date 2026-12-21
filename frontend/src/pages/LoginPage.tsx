import React, { useEffect, useState } from 'react';
import { useAuthStore } from '../stores/authStore';
import api from '../services/api';
import { ShieldCheck, ArrowRight, Lock, Mail, Eye, EyeOff, Building2 } from 'lucide-react';
import { extractErrorMessage } from '../utils/errors';
import { IntroSplash } from '../components/common/IntroSplash';

const LOGIN_BG_IMAGES = [
  '/login-bg.jpg',
  'https://images.unsplash.com/photo-1515694346937-94d85e41e6f0?auto=format&fit=crop&w=2560&q=85', // Rain on dark window
  'https://images.unsplash.com/photo-1501854140801-50d01698950b?auto=format&fit=crop&w=2560&q=85', // Misty green mountains
  'https://images.unsplash.com/photo-1433086966358-54859d0ed716?auto=format&fit=crop&w=2560&q=85', // Forest waterfall
  'https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=2560&q=85', // Foggy mountain valley
  'https://images.unsplash.com/photo-1441974231531-c6227db76b6e?auto=format&fit=crop&w=2560&q=85', // Sunlit deep forest
  'https://images.unsplash.com/photo-1518837695005-2083093ee35b?auto=format&fit=crop&w=2560&q=85', // Ocean waves
  'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=2560&q=85', // Calm twilight coast
  'https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=2560&q=85', // Alpine peaks
  'https://images.unsplash.com/photo-1509316975850-ff9c5deb0cd9?auto=format&fit=crop&w=2560&q=85', // Pine forest mist
  'https://images.unsplash.com/photo-1534274988757-a28bf1a57c17?auto=format&fit=crop&w=2560&q=85', // Rainy clouds & storm light
  'https://images.unsplash.com/photo-1426604966848-d7adac402bff?auto=format&fit=crop&w=2560&q=85', // Scenic valley lake
];

export const LoginPage: React.FC = () => {
  const [showSplash, setShowSplash] = useState(true);
  const [bgIndex, setBgIndex] = useState(0);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timer = setInterval(() => {
      setBgIndex((prev) => (prev + 1) % LOGIN_BG_IMAGES.length);
    }, 3500);
    return () => clearInterval(timer);
  }, []);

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
        {/* Responsive 4K Nature & Rain Background Slideshow with Smooth Fade + Ken Burns Zoom */}
        <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none">
          {LOGIN_BG_IMAGES.map((src, idx) => {
            const isActive = idx === bgIndex;
            return (
              <img
                key={src}
                src={src}
                alt=""
                aria-hidden="true"
                className={`absolute inset-0 w-full h-full object-cover object-center transition-all ease-out ${
                  isActive ? 'opacity-100 scale-110' : 'opacity-0 scale-100'
                }`}
                style={{
                  transitionProperty: 'opacity, transform',
                  transitionDuration: '1000ms, 4500ms',
                }}
              />
            );
          })}
          <div className="absolute inset-0 bg-slate-950/45" />
        </div>
        {/* Left Panel (60% on Desktop, Compact Header on Mobile) */}
        <div className="relative z-10 w-full lg:w-3/5 flex flex-col items-center justify-center px-5 py-6 sm:px-8 sm:py-10 lg:py-0 bg-slate-950/30">
          <div className="flex flex-col items-center text-center max-w-md lg:-mt-16">
            <div className="inline-flex items-center space-x-3 sm:space-x-4 mb-2 sm:mb-4">
              <img
                src="/humeen-logo.png"
                alt="HUMEEN OS Emblem"
                className="w-16 h-16 sm:w-20 sm:h-20 lg:w-24 lg:h-24 object-contain drop-shadow-lg"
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
