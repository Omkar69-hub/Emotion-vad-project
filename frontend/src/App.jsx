// src/App.jsx — VoxMind AI v3 — Premium SaaS Layout
import React, { Suspense, lazy, useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, NavLink, Navigate, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider, useTheme } from './context/ThemeContext';
import {
  MessageSquare, BarChart3, Clock, LogOut, Brain,
  Loader2, User, Sun, Moon, Menu, X, Sparkles, ChevronRight
} from 'lucide-react';
import { Toaster } from 'react-hot-toast';
import OnboardingModal from './components/OnboardingModal';

// ── Lazy pages ─────────────────────────────────────────────────
const AuthPage      = lazy(() => import('./pages/AuthPage'));
const ChatPage      = lazy(() => import('./pages/ChatPage'));
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const HistoryPage   = lazy(() => import('./pages/HistoryPage'));
const ProfilePage   = lazy(() => import('./pages/ProfilePage'));

// ── Nav config ─────────────────────────────────────────────────
const NAV_ITEMS = [
  { path: '/chat',      label: 'AI Assistant', icon: MessageSquare, color: '#818cf8', desc: 'Voice & Text analysis' },
  { path: '/dashboard', label: 'Dashboard',    icon: BarChart3,     color: '#34d399', desc: 'Emotion analytics' },
  { path: '/history',   label: 'History',      icon: Clock,         color: '#f472b6', desc: 'Past sessions' },
  { path: '/profile',   label: 'Profile',      icon: User,          color: '#fb923c', desc: 'Your insights' },
];

// ── Loading ─────────────────────────────────────────────────────
function Spinner() {
  return (
    <div className="flex items-center justify-center h-screen">
      <div className="flex flex-col items-center gap-4">
        <div className="relative">
          <div className="w-12 h-12 rounded-full border-2 border-indigo-500/20 border-t-indigo-500 animate-spin" />
          <div className="absolute inset-0 flex items-center justify-center">
            <Brain size={18} className="text-indigo-400" />
          </div>
        </div>
        <p className="text-sm text-slate-500 font-medium">Loading VoxMind AI…</p>
      </div>
    </div>
  );
}

// ── Protected Route ─────────────────────────────────────────────
function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Spinner />;
  if (!user) return <Navigate to="/auth" state={{ from: location }} replace />;
  return children;
}

// ── Sidebar ─────────────────────────────────────────────────────
function Sidebar({ mobileOpen, onClose }) {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();
  const initials = (user?.name || user?.email || 'U').charAt(0).toUpperCase();

  return (
    <>
      {/* Mobile overlay */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-[99] md:hidden"
          />
        )}
      </AnimatePresence>

      <motion.aside
        className={`sidebar ${mobileOpen ? 'open' : ''}`}
        initial={false}
      >
        {/* Brand */}
        <div className="mb-8">
          <div className="flex items-center gap-3">
            <div className="relative">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)' }}>
                <Brain size={20} color="white" />
              </div>
              <span className="absolute -bottom-1 -right-1 w-3 h-3 bg-green-400 rounded-full border-2 border-surface-800" />
            </div>
            <div>
              <div className="font-display font-bold text-sm text-white tracking-tight">VoxMind AI</div>
              <div className="text-[10px] text-slate-500 font-medium tracking-wide uppercase">Emotion Intelligence</div>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 flex flex-col gap-1">
          <p className="text-[10px] text-slate-600 font-semibold tracking-widest uppercase px-2 mb-2">Navigation</p>
          {NAV_ITEMS.map(({ path, label, icon: Icon, color }) => {
            const isActive = location.pathname === path;
            return (
              <NavLink
                key={path}
                to={path}
                onClick={onClose}
                className={`nav-item group ${isActive ? 'active' : ''}`}
              >
                <div className="w-7 h-7 rounded-lg flex items-center justify-center transition-all duration-200"
                  style={{
                    background: isActive ? `${color}20` : 'rgba(255,255,255,0.04)',
                    color: isActive ? color : undefined,
                  }}>
                  <Icon size={14} />
                </div>
                <span className="flex-1">{label}</span>
                {isActive && <ChevronRight size={12} className="opacity-50" />}
              </NavLink>
            );
          })}
        </nav>

        {/* Bottom */}
        <div className="mt-auto pt-4 border-t border-white/[0.06] space-y-3">
          {/* Theme */}
          <button
            onClick={toggleTheme}
            className="btn-secondary w-full text-xs gap-2"
          >
            {theme === 'dark'
              ? <><Sun size={13} /> Light Mode</>
              : <><Moon size={13} /> Dark Mode</>
            }
          </button>

          {/* User */}
          <div className="flex items-center gap-3 px-2 py-2 rounded-xl bg-white/[0.03] border border-white/[0.05]">
            <div className="w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-bold text-white"
              style={{ background: 'linear-gradient(135deg, #6366f1, #ec4899)' }}>
              {initials}
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user?.name || 'User'}</div>
              <div className="text-[10px] text-slate-500 truncate">{user?.email}</div>
            </div>
          </div>

          <button onClick={logout} className="btn-secondary w-full text-xs text-red-400 border-red-500/20 hover:bg-red-500/10 gap-2">
            <LogOut size={13} /> Sign Out
          </button>
        </div>
      </motion.aside>
    </>
  );
}

// ── Page transition wrapper ────────────────────────────────────
function PageWrapper({ children }) {
  const location = useLocation();
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -8 }}
        transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
        className="h-full"
      >
        {children}
      </motion.div>
    </AnimatePresence>
  );
}

// ── App Layout ─────────────────────────────────────────────────
function AppLayout() {
  const { user } = useAuth();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [showOnboarding, setShowOnboarding] = useState(false);

  useEffect(() => {
    if (user && !localStorage.getItem('voxmind_onboarded')) {
      setTimeout(() => setShowOnboarding(true), 1000);
    }
  }, [user]);

  const isAuth = location.pathname === '/auth';

  // ── Unauthenticated: show auth page or redirect to it ────────
  if (!user) {
    return (
      <Suspense fallback={<Spinner />}>
        <Routes>
          <Route path="/auth" element={<AuthPage />} />
          <Route path="*" element={<Navigate to="/auth" replace />} />
        </Routes>
      </Suspense>
    );
  }

  // ── Logged-in user visiting /auth → redirect to /chat ────────
  if (isAuth) {
    return <Navigate to="/chat" replace />;
  }


  return (
    <div className="flex min-h-screen">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />

      <div className="main-content flex-1 flex flex-col">
        {/* Mobile top bar */}
        <div className="md:hidden sticky top-0 z-50 flex items-center justify-between px-4 py-3"
          style={{ background: 'rgba(5,8,20,0.95)', borderBottom: '1px solid rgba(255,255,255,0.07)', backdropFilter: 'blur(20px)' }}>
          <button onClick={() => setMobileOpen(true)} className="btn-ghost p-2">
            <Menu size={20} />
          </button>
          <div className="flex items-center gap-2">
            <Brain size={16} className="text-indigo-400" />
            <span className="font-display font-bold text-sm">VoxMind AI</span>
          </div>
          <div className="w-8" />
        </div>

        {/* Main content */}
        <div className="flex-1">
          <Suspense fallback={<Spinner />}>
            <PageWrapper>
              <Routes>
                <Route path="/chat"      element={<ProtectedRoute><ChatPage /></ProtectedRoute>} />
                <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
                <Route path="/history"   element={<ProtectedRoute><HistoryPage /></ProtectedRoute>} />
                <Route path="/profile"   element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
                <Route path="*"          element={<Navigate to="/chat" replace />} />
              </Routes>
            </PageWrapper>
          </Suspense>
        </div>
      </div>

      {showOnboarding && <OnboardingModal onClose={() => setShowOnboarding(false)} />}

      <Toaster
        position="top-right"
        toastOptions={{
          className: '',
          style: {
            background: '#0f1629',
            color: '#f1f5f9',
            border: '1px solid rgba(99,102,241,0.3)',
            borderRadius: '12px',
            fontSize: '0.85rem',
            boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
          },
          success: { iconTheme: { primary: '#22c55e', secondary: '#fff' } },
          error:   { iconTheme: { primary: '#ef4444', secondary: '#fff' } },
        }}
      />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ThemeProvider>
        <AuthProvider>
          <AppLayout />
        </AuthProvider>
      </ThemeProvider>
    </BrowserRouter>
  );
}
