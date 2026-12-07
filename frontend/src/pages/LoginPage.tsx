import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { api } from '../api/client';
import { Logo } from '../components/Logo';
import { ThemeToggle } from '../components/ThemeToggle';
import { Eye, EyeOff, Lock, Mail, ArrowRight, AlertCircle, ShieldCheck, UserPlus } from 'lucide-react';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { login } = useAuth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const registeredEmail = searchParams.get('registeredEmail');
    if (registeredEmail) {
      setEmail(registeredEmail);
    }
  }, [searchParams]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email || !password) {
      setError('Please provide both email and password.');
      return;
    }

    setLoading(true);
    try {
      const res = await api.auth.login({ email, password });
      login(res.token, res.user);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err?.message || 'Invalid email or password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full flex flex-col md:flex-row bg-slate-100 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors">
      {/* LEFT INDUSTRIAL BRANDING PANEL matching Reference Panel 2 */}
      <div className="relative md:w-1/2 bg-gradient-to-br from-slate-950 via-[#0b1329] to-blue-950 p-8 md:p-16 flex flex-col justify-between overflow-hidden border-b md:border-b-0 md:border-r border-slate-800 text-white min-h-[340px] md:min-h-screen">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_30%_30%,rgba(37,99,235,0.2),transparent_70%)] pointer-events-none" />

        <div className="relative z-10 flex items-center justify-between">
          <Logo size="md" showTagline={false} />
          <ThemeToggle />
        </div>

        <div className="relative z-10 my-auto py-12 max-w-lg space-y-6">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-500 to-cyan-500 flex items-center justify-center shadow-xl shadow-blue-500/20 text-white">
            <ShieldCheck className="w-8 h-8" />
          </div>

          <div>
            <h1 className="text-3xl md:text-5xl font-black text-white font-mono tracking-tight leading-tight">
              YANTRAASTRA
            </h1>
            <p className="mt-2 text-xl md:text-2xl font-bold bg-gradient-to-r from-blue-400 via-cyan-300 to-white bg-clip-text text-transparent">
              Predict. Explain. Act in Time.
            </p>
          </div>

          <p className="text-slate-300 text-sm md:text-base leading-relaxed max-w-md">
            Smarter maintenance. More reliable operations. A more productive tomorrow with calibrated failure risk and time-aware intervention timing.
          </p>
        </div>

        <div className="relative z-10 text-xs text-slate-400 font-mono flex items-center justify-between pt-6 border-t border-slate-800/80">
          <span>Enterprise Industrial Intelligence</span>
          <span>Phase H Verified</span>
        </div>
      </div>

      {/* RIGHT LOGIN CARD PANEL matching Reference Panel 2 */}
      <div className="md:w-1/2 flex items-center justify-center p-6 md:p-12 bg-slate-50 dark:bg-[#070d1e] transition-colors">
        <div className="w-full max-w-md bg-white dark:bg-[#0e172e] rounded-2xl border border-slate-200 dark:border-slate-800 p-8 shadow-xl shadow-slate-200/50 dark:shadow-none">
          <div className="text-left mb-8">
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white font-mono">
              Welcome Back
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Sign in to your YANTRAASTRA account
            </p>
          </div>

          {error && (
            <div className="mb-6 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 text-rose-600 dark:text-rose-400 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-2">
                Email or Username
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input
                  type="email"
                  required
                  placeholder="admin@yantraastra.ai"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-2">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-10 pr-10 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex items-center gap-2 cursor-pointer text-slate-600 dark:text-slate-400 select-none">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="rounded border-slate-300 dark:border-slate-700 text-blue-600 focus:ring-blue-500"
                />
                <span>Remember me</span>
              </label>
              <button
                type="button"
                onClick={() => alert('Password reset: Please contact your plant administrator.')}
                className="text-blue-600 dark:text-blue-400 hover:underline font-medium"
              >
                Forgot password?
              </button>
            </div>

            <div className="space-y-3 pt-2">
              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-sm shadow-md shadow-blue-500/20 transition-all flex items-center justify-center gap-2 disabled:opacity-50 cursor-pointer"
              >
                {loading ? 'Authenticating...' : 'Sign In'}
                <ArrowRight className="w-4 h-4" />
              </button>

              <div className="flex items-center justify-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
                <span>New to YANTRAASTRA?</span>
                <Link
                  to="/register"
                  className="font-bold text-blue-600 dark:text-blue-400 hover:underline inline-flex items-center gap-1"
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  Create Account
                </Link>
              </div>
            </div>
          </form>

          {/* Development Demo Section */}
          <div className="mt-6 pt-5 border-t border-slate-200 dark:border-slate-800 text-center space-y-2.5">
            <div className="flex items-center justify-center gap-2">
              <span className="h-px w-8 bg-slate-300 dark:bg-slate-700" />
              <span className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">
                Development Demo Login
              </span>
              <span className="h-px w-8 bg-slate-300 dark:bg-slate-700" />
            </div>
            <p className="text-[11px] text-slate-400">
              Pre-seeded evaluation credentials for local testing:
            </p>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                type="button"
                onClick={() => {
                  setEmail('admin@yantraastra.ai');
                  setPassword('AdminPass123!');
                }}
                className="py-2 px-3 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 font-medium text-slate-700 dark:text-slate-300 transition-colors text-left flex flex-col"
              >
                <span className="font-semibold text-slate-900 dark:text-white">Admin</span>
                <span className="text-[10px] text-slate-400">admin@yantraastra.ai</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setEmail('engineer@yantraastra.ai');
                  setPassword('EngineerPass123!');
                }}
                className="py-2 px-3 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 font-medium text-slate-700 dark:text-slate-300 transition-colors text-left flex flex-col"
              >
                <span className="font-semibold text-slate-900 dark:text-white">Engineer</span>
                <span className="text-[10px] text-slate-400">engineer@yantraastra.ai</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
