import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { motion } from 'framer-motion';
import { Chrome, Mail, Phone, ShieldCheck } from 'lucide-react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

type TabMode = 'email' | 'phone';

export function LoginPage() {
  const [mode, setMode] = useState<TabMode>('email');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [otp, setOtp] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loadingAction, setLoadingAction] = useState(false);
  const [mousePosition, setMousePosition] = useState({ x: 50, y: 50 });

  const { user, loginWithGoogle, loginWithEmail, sendOtp, verifyOtp } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: { pathname?: string } } | undefined)?.from?.pathname ?? '/';

  useEffect(() => {
    if (user) {
      navigate(from === '/login' ? '/' : from, { replace: true });
    }
  }, [from, navigate, user]);

  useEffect(() => {
    const onMove = (event: MouseEvent) => {
      setMousePosition({ x: event.clientX, y: event.clientY });
    };

    window.addEventListener('mousemove', onMove);
    return () => window.removeEventListener('mousemove', onMove);
  }, []);

  const glowStyle = useMemo(
    () => ({
      background: `radial-gradient(circle at ${mousePosition.x}px ${mousePosition.y}px, rgba(0, 210, 255, 0.16), rgba(0, 255, 136, 0.08), transparent 30%)`,
    }),
    [mousePosition],
  );

  const handleEmailSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setLoadingAction(true);
    try {
      await loginWithEmail(email, password);
      navigate('/', { replace: true });
    } catch (authError) {
      setError(authError instanceof Error ? authError.message : 'Email login failed');
    } finally {
      setLoadingAction(false);
    }
  };

  const handleSendOtp = async () => {
    setError(null);
    setLoadingAction(true);
    try {
      await sendOtp(phoneNumber, 'recaptcha-container');
    } catch (authError) {
      setError(authError instanceof Error ? authError.message : 'OTP request failed');
    } finally {
      setLoadingAction(false);
    }
  };

  const handleVerifyOtp = async () => {
    setError(null);
    setLoadingAction(true);
    try {
      await verifyOtp(otp);
      navigate('/', { replace: true });
    } catch (authError) {
      setError(authError instanceof Error ? authError.message : 'OTP verification failed');
    } finally {
      setLoadingAction(false);
    }
  };

  const handleGoogle = async () => {
    setError(null);
    setLoadingAction(true);
    try {
      await loginWithGoogle();
      navigate('/', { replace: true });
    } catch (authError) {
      setError(authError instanceof Error ? authError.message : 'Google sign-in failed');
    } finally {
      setLoadingAction(false);
    }
  };

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#000000] text-slate-100">
      <div className="pointer-events-none absolute inset-0 opacity-90" style={glowStyle} />
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(0,210,255,0.08),transparent_34%),radial-gradient(circle_at_bottom_right,rgba(0,255,136,0.08),transparent_30%)]" />

      <div className="relative z-10 flex min-h-screen items-center justify-center px-4 py-10">
        <motion.section
          initial={{ opacity: 0, y: 28, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.5, ease: 'easeOut' }}
          className="w-full max-w-[520px] rounded-2xl border border-[#121212] bg-[#050505]/80 p-6 shadow-[0_0_40px_rgba(0,210,255,0.08)] backdrop-blur-[20px]"
        >
          <div className="mb-6 flex items-center justify-between">
            <div>
              <p className="text-[11px] uppercase tracking-[0.4em] text-[#00d2ff]">AI Trading Platform</p>
              <h1 className="mt-2 text-2xl font-semibold text-slate-100">Secure Terminal Access</h1>
            </div>
            <ShieldCheck className="text-[#26a69a]" />
          </div>

          <div className="grid grid-cols-2 rounded-sm border border-[#121212] bg-[#000000]/80 p-1">
            {(['email', 'phone'] as TabMode[]).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => {
                  setError(null);
                  setMode(tab);
                }}
                className={`rounded-sm px-3 py-2 text-sm transition ${
                  mode === tab ? 'bg-[#00d2ff]/10 text-[#00d2ff]' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {tab === 'email' ? 'Email Login' : 'Phone OTP'}
              </button>
            ))}
          </div>

          <div className="mt-6 overflow-hidden">
            <motion.div
              animate={{ x: mode === 'email' ? '0%' : '-100%' }}
              transition={{ type: 'spring', stiffness: 120, damping: 18 }}
              className="flex w-[200%]"
            >
              <div className="w-1/2 pr-2">
                <form onSubmit={handleEmailSubmit} className="space-y-4">
                  <div>
                    <label className="mb-2 block text-xs uppercase tracking-[0.3em] text-slate-500">Email</label>
                    <div className="rounded-sm border border-[#121212] bg-[#000000]/90 transition focus-within:border-[#00d2ff]/60 focus-within:shadow-[0_0_20px_rgba(0,210,255,0.14)]">
                      <div className="flex items-center gap-2 px-3 py-2">
                        <Mail size={16} className="text-[#00d2ff]" />
                        <input
                          value={email}
                          onChange={(event) => setEmail(event.target.value)}
                          type="email"
                          placeholder="you@example.com"
                          className="w-full bg-transparent font-mono text-sm text-slate-100 outline-none placeholder:text-slate-600"
                        />
                      </div>
                    </div>
                  </div>

                  <div>
                    <label className="mb-2 block text-xs uppercase tracking-[0.3em] text-slate-500">Password</label>
                    <div className="rounded-sm border border-[#121212] bg-[#000000]/90 transition focus-within:border-[#00d2ff]/60 focus-within:shadow-[0_0_20px_rgba(0,210,255,0.14)]">
                      <div className="flex items-center gap-2 px-3 py-2">
                        <ShieldCheck size={16} className="text-[#00d2ff]" />
                        <input
                          value={password}
                          onChange={(event) => setPassword(event.target.value)}
                          type="password"
                          placeholder="********"
                          className="w-full bg-transparent font-mono text-sm text-slate-100 outline-none placeholder:text-slate-600"
                        />
                      </div>
                    </div>
                  </div>

                  <button
                    type="submit"
                    disabled={loadingAction}
                    className="w-full rounded-sm border border-[#00d2ff]/30 bg-[#00d2ff]/10 px-4 py-3 font-mono text-sm uppercase tracking-[0.28em] text-[#00d2ff] transition hover:border-[#00d2ff]/60 hover:bg-[#00d2ff]/20 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    {loadingAction ? 'Signing in...' : 'Continue'}
                  </button>
                </form>
              </div>

              <div className="w-1/2 pl-2">
                <div className="space-y-4">
                  <div>
                    <label className="mb-2 block text-xs uppercase tracking-[0.3em] text-slate-500">Mobile Number</label>
                    <div className="rounded-sm border border-[#121212] bg-[#000000]/90 transition focus-within:border-[#26a69a]/60 focus-within:shadow-[0_0_20px_rgba(38,166,154,0.14)]">
                      <div className="flex items-center gap-2 px-3 py-2">
                        <Phone size={16} className="text-[#26a69a]" />
                        <input
                          value={phoneNumber}
                          onChange={(event) => setPhoneNumber(event.target.value)}
                          type="tel"
                          placeholder="+91 98765 43210"
                          className="w-full bg-transparent font-mono text-sm text-slate-100 outline-none placeholder:text-slate-600"
                        />
                      </div>
                    </div>
                  </div>

                  <div id="recaptcha-container" className="min-h-[78px] rounded-sm border border-[#121212] bg-[#000000]/70 p-2" />

                  <button
                    type="button"
                    onClick={handleSendOtp}
                    disabled={loadingAction}
                    className="w-full rounded-sm border border-[#26a69a]/30 bg-[#26a69a]/10 px-4 py-3 font-mono text-sm uppercase tracking-[0.28em] text-[#26a69a] transition hover:border-[#26a69a]/60 hover:bg-[#26a69a]/20 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    Send OTP
                  </button>

                  <div>
                    <label className="mb-2 block text-xs uppercase tracking-[0.3em] text-slate-500">OTP</label>
                    <div className="rounded-sm border border-[#121212] bg-[#000000]/90 transition focus-within:border-[#26a69a]/60 focus-within:shadow-[0_0_20px_rgba(38,166,154,0.14)]">
                      <div className="flex items-center gap-2 px-3 py-2">
                        <ShieldCheck size={16} className="text-[#26a69a]" />
                        <input
                          value={otp}
                          onChange={(event) => setOtp(event.target.value)}
                          inputMode="numeric"
                          placeholder="Enter OTP"
                          className="w-full bg-transparent font-mono text-sm text-slate-100 outline-none placeholder:text-slate-600"
                        />
                      </div>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={handleVerifyOtp}
                    disabled={loadingAction}
                    className="w-full rounded-sm border border-[#26a69a]/30 bg-[#26a69a]/10 px-4 py-3 font-mono text-sm uppercase tracking-[0.28em] text-[#26a69a] transition hover:border-[#26a69a]/60 hover:bg-[#26a69a]/20 disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    Verify OTP
                  </button>
                </div>
              </div>
            </motion.div>
          </div>

          <div className="my-5 flex items-center gap-3 text-[11px] uppercase tracking-[0.28em] text-slate-500">
            <span className="h-px flex-1 bg-[#121212]" />
            or
            <span className="h-px flex-1 bg-[#121212]" />
          </div>

          <button
            type="button"
            onClick={handleGoogle}
            disabled={loadingAction}
            className="flex w-full items-center justify-center gap-3 rounded-sm border border-[#121212] bg-[#000000]/90 px-4 py-3 font-mono text-sm text-slate-200 transition hover:border-[#00d2ff]/50 hover:text-[#00d2ff] disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Chrome size={18} />
            Continue with Google
          </button>

          {error ? (
            <div className="mt-4 rounded-sm border border-[#ef5350]/30 bg-[#ef5350]/10 px-3 py-2 font-mono text-xs text-[#ef5350]">
              {error}
            </div>
          ) : null}
        </motion.section>
      </div>
    </main>
  );
}
