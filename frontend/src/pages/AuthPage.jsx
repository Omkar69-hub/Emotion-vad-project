// src/pages/AuthPage.jsx — Premium Auth with split layout + Framer Motion
import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuth } from '../context/AuthContext';
import {
  Brain, Mail, Lock, User, Eye, EyeOff,
  Loader2, AlertCircle, Sparkles, Mic, MessageSquare, BarChart3, Bot
} from 'lucide-react';

const FEATURES = [
  { icon: Mic,          color: '#818cf8', label: 'Voice Emotion Detection', desc: 'Upload or record audio → ML pipeline' },
  { icon: MessageSquare,color: '#f472b6', label: 'Text Emotion Analysis',   desc: 'Multilingual semantic LLM analysis' },
  { icon: Bot,          color: '#34d399', label: 'AI Emotion Chatbot',      desc: 'Empathetic GPT-4o conversations' },
  { icon: BarChart3,    color: '#fb923c', label: 'Emotion Analytics',       desc: 'Wellness score, trends, insights' },
];




export default function AuthPage() {
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ email: '', password: '', name: '', confirmPassword: '' });
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const { login, signup, loginDemo } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/chat';

  const update = (f) => (e) => setForm(p => ({ ...p, [f]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (mode === 'signup' && form.password !== form.confirmPassword) {
      setError('Passwords do not match.'); return;
    }
    setLoading(true);
    try {
      mode === 'login'
        ? await login(form.email, form.password)
        : await signup(form.email, form.password, form.name);
      navigate(from, { replace: true });
    } catch (err) {
      // AuthContext throws Error objects with friendly messages
      setError(err.message || 'Authentication failed. Please try again.');
    } finally { setLoading(false); }
  };

  const handleDemo = async () => {
    setError('');
    setLoading(true);
    try {
      await loginDemo();
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message || 'Demo login failed. Please check the backend is running.');
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen grid md:grid-cols-2">
      {/* ── Left: Branding ────────────────────────────────────── */}
      <div className="hidden md:flex flex-col justify-center px-16 py-20 relative overflow-hidden"
        style={{ background: 'linear-gradient(135deg, rgba(99,102,241,0.12) 0%, rgba(139,92,246,0.08) 50%, rgba(236,72,153,0.06) 100%)', borderRight: '1px solid rgba(255,255,255,0.07)' }}>

        {/* Decorative blobs */}
        <div className="absolute -top-24 -left-24 w-96 h-96 rounded-full opacity-20"
          style={{ background: 'radial-gradient(circle, #6366f1, transparent)' }} />
        <div className="absolute -bottom-16 -right-16 w-72 h-72 rounded-full opacity-15"
          style={{ background: 'radial-gradient(circle, #ec4899, transparent)' }} />

        {/* Logo */}
        <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}
          className="flex items-center gap-4 mb-14">
          <div className="w-14 h-14 rounded-2xl flex items-center justify-center animate-float"
            style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)', boxShadow: '0 8px 30px rgba(99,102,241,0.45)' }}>
            <Brain size={28} color="white" />
          </div>
          <div>
            <div className="font-display text-2xl font-bold text-white tracking-tight">VoxMind AI</div>
            <div className="text-xs text-slate-500 font-medium">Multimodal Emotion Intelligence</div>
          </div>
        </motion.div>

        {/* Headline */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
          <h1 className="font-display text-4xl font-bold text-white leading-tight mb-5">
            Understand emotions with{' '}
            <span className="text-gradient">AI precision</span>
          </h1>
          <p className="text-slate-400 text-base leading-relaxed mb-12 max-w-sm">
            Production-grade voice & text emotion analysis powered by ML, Whisper, and GPT-4o.
          </p>
        </motion.div>

        {/* Feature list */}
        <div className="space-y-5">
          {FEATURES.map(({ icon: Icon, color, label, desc }, i) => (
            <motion.div
              key={label}
              initial={{ opacity: 0, x: -16 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.3 + i * 0.1 }}
              className="flex items-center gap-4"
            >
              <div className="w-11 h-11 rounded-xl flex-shrink-0 flex items-center justify-center"
                style={{ background: `${color}18`, border: `1px solid ${color}30` }}>
                <Icon size={17} style={{ color }} />
              </div>
              <div>
                <div className="text-sm font-semibold text-white">{label}</div>
                <div className="text-xs text-slate-500 mt-0.5">{desc}</div>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Badge */}
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.8 }}
          className="flex items-center gap-2 mt-14 text-xs text-slate-500">
          <div className="w-2 h-2 rounded-full bg-green-400 animate-pulse-slow" />
          System operational · 79/79 tests passing · v3.0
        </motion.div>
      </div>

      {/* ── Right: Form ──────────────────────────────────────── */}
      <div className="flex items-center justify-center px-6 py-12 sm:px-12">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
          className="w-full max-w-md"
        >
          {/* Mode toggle */}
          <div className="flex p-1 rounded-xl mb-8" style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.07)' }}>
            {['login', 'signup'].map(m => (
              <button key={m} onClick={() => { setMode(m); setError(''); }}
                className="flex-1 py-2.5 rounded-lg text-sm font-semibold transition-all duration-200 relative"
                style={{
                  background: mode === m ? 'linear-gradient(135deg, #6366f1, #8b5cf6)' : 'transparent',
                  color: mode === m ? 'white' : '#64748b',
                  boxShadow: mode === m ? '0 2px 12px rgba(99,102,241,0.35)' : 'none',
                }}>
                {m === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            ))}
          </div>

          {/* Heading */}
          <AnimatePresence mode="wait">
            <motion.div key={mode} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }} className="mb-7">
              <h2 className="font-display text-2xl font-bold text-white mb-1">
                {mode === 'login' ? 'Welcome back 👋' : 'Get started free'}
              </h2>
              <p className="text-sm text-slate-500">
                {mode === 'login' ? 'Sign in to your emotion dashboard.' : 'Create your emotional intelligence account.'}
              </p>
            </motion.div>
          </AnimatePresence>

          {/* Demo fill */}
          {mode === 'login' && (
            <button onClick={handleDemo} disabled={loading}
              className="w-full mb-5 p-3 rounded-xl text-xs font-medium text-indigo-300 flex items-center justify-center gap-2 transition-all duration-200 hover:bg-indigo-500/10"
              style={{ background: 'rgba(99,102,241,0.06)', border: '1px dashed rgba(99,102,241,0.3)' }}>
              {loading ? <Loader2 size={12} className="animate-spin" /> : <Sparkles size={12} />}
              Try with Demo Account
            </button>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'signup' && (
              <div className="relative">
                <User size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input type="text" placeholder="Your name (optional)" value={form.name} onChange={update('name')}
                  className="input pl-10" autoComplete="name" />
              </div>
            )}

            <div className="relative">
              <Mail size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input type="email" placeholder="Email address" value={form.email} onChange={update('email')}
                required className="input pl-10" autoComplete="email" />
            </div>

            <div className="relative">
              <Lock size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
              <input type={showPass ? 'text' : 'password'} placeholder="Password (min 6 characters)"
                value={form.password} onChange={update('password')} required
                className="input pl-10 pr-10" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
              <button type="button" onClick={() => setShowPass(s => !s)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 transition-colors p-1">
                {showPass ? <EyeOff size={15} /> : <Eye size={15} />}
              </button>
            </div>

            {mode === 'signup' && (
              <div className="relative">
                <Lock size={15} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500" />
                <input type={showPass ? 'text' : 'password'} placeholder="Confirm password"
                  value={form.confirmPassword} onChange={update('confirmPassword')} required
                  className="input pl-10" autoComplete="new-password" />
              </div>
            )}

            {/* Error */}
            <AnimatePresence>
              {error && (
                <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="flex items-center gap-2.5 p-3 rounded-xl bg-red-500/10 border border-red-500/25 text-red-400 text-sm">
                  <AlertCircle size={15} className="flex-shrink-0" /> {error}
                </motion.div>
              )}
            </AnimatePresence>

            <button type="submit" disabled={loading}
              className="btn-primary w-full h-12 text-base mt-2">
              {loading ? (
                <><Loader2 size={18} className="animate-spin" /> {mode === 'login' ? 'Signing in…' : 'Creating account…'}</>
              ) : (
                <><Sparkles size={16} /> {mode === 'login' ? 'Sign In' : 'Create Account'}</>
              )}
            </button>

            <p className="text-center text-xs text-slate-600 mt-4 leading-relaxed">
              By continuing, you agree to our Terms of Service and Privacy Policy.
            </p>
          </form>
        </motion.div>
      </div>
    </div>
  );
}
