// src/pages/DashboardPage.jsx — Premium Analytics Dashboard
import React, { useEffect, useState, useCallback } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import {
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
  AreaChart, Area,
} from 'recharts';
import {
  BarChart3, TrendingUp, Heart, Zap, RefreshCw, Loader2,
  AlertTriangle, Activity, Smile, Brain, Sparkles
} from 'lucide-react';
import CopilotWidget from '../components/CopilotWidget';
import EmotionBadge from '../components/EmotionBadge';
import { resolveEmotion, EMOTIONS } from '../emotionConfig';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Build color map dynamically from emotionConfig (supports all 17)
const EMOTION_COLORS = Object.fromEntries(
  Object.entries(EMOTIONS).map(([k, v]) => [k, v.color])
);
const EMOTION_EMOJIS = Object.fromEntries(
  Object.entries(EMOTIONS).map(([k, v]) => [k, v.emoji])
);

// ── Premium Tooltip ─────────────────────────────────────────────
const PremiumTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="glass rounded-xl p-3 text-xs" style={{ minWidth: 130, boxShadow: '0 12px 40px rgba(0,0,0,0.5)' }}>
      {label && <div className="text-slate-500 mb-2 font-medium">{label}</div>}
      {payload.map(p => (
        <div key={p.name} className="flex items-center gap-2 text-slate-300 mb-1">
          <div className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: p.color }} />
          <span className="text-slate-400">{p.name}:</span>
          <strong className="text-white">
            {typeof p.value === 'number' && p.value < 2 ? `${(p.value * 100).toFixed(1)}%` : p.value}
          </strong>
        </div>
      ))}
    </div>
  );
};

// ── Stat Card ───────────────────────────────────────────────────
function StatCard({ icon: Icon, label, value, sub, color = '#6366f1', loading, index = 0 }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: index * 0.08, ease: [0.16, 1, 0.3, 1] }}
      className="glass p-5 relative overflow-hidden"
    >
      {/* Background glow */}
      <div className="absolute -top-6 -right-6 w-20 h-20 rounded-full opacity-20"
        style={{ background: `radial-gradient(circle, ${color}, transparent)` }} />

      <div className="relative">
        <div className="flex items-start justify-between mb-4">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center"
            style={{ background: `${color}20`, color }}>
            <Icon size={15} />
          </div>
          {loading && <div className="skeleton w-16 h-5 rounded" />}
        </div>
        {loading ? (
          <div className="space-y-2">
            <div className="skeleton h-7 w-20 rounded" />
            <div className="skeleton h-3 w-24 rounded" />
          </div>
        ) : (
          <>
            <div className="text-2xl font-display font-bold text-white mb-1">{value}</div>
            <div className="text-[11px] text-slate-500">{label}</div>
            {sub && <div className="text-[11px] mt-1 font-medium" style={{ color }}>{sub}</div>}
          </>
        )}
      </div>
    </motion.div>
  );
}

// ── Chart Container ─────────────────────────────────────────────
function ChartCard({ title, icon: Icon = BarChart3, color = '#6366f1', children, loading, delay = 0 }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay, ease: [0.16, 1, 0.3, 1] }}
      className="glass p-5"
    >
      <div className="flex items-center gap-2.5 mb-5">
        <div className="w-7 h-7 rounded-lg flex items-center justify-center"
          style={{ background: `${color}20`, color }}>
          <Icon size={13} />
        </div>
        <h3 className="font-display font-semibold text-sm text-white">{title}</h3>
      </div>
      {loading ? (
        <div className="skeleton rounded-xl" style={{ height: 220 }} />
      ) : children}
    </motion.div>
  );
}

// ── Wellness Bar ─────────────────────────────────────────────────
function WellnessBar({ score }) {
  const s = Math.min(Math.max(score || 50, 0), 100);
  const color = s >= 65 ? '#22c55e' : s >= 40 ? '#f59e0b' : '#ef4444';
  const label  = s >= 65 ? 'Good' : s >= 40 ? 'Moderate' : 'Low';
  return (
    <div className="flex items-center gap-3">
      <div className="progress-track flex-1 h-2.5">
        <motion.div
          className="progress-fill h-full"
          initial={{ width: 0 }}
          animate={{ width: `${s}%` }}
          transition={{ duration: 1, ease: 'easeOut', delay: 0.4 }}
          style={{ background: `linear-gradient(90deg, ${color}80, ${color})` }}
        />
      </div>
      <span className="text-xs font-bold flex-shrink-0" style={{ color }}>{Math.round(s)}/100 · {label}</span>
    </div>
  );
}

const DAYS_OPTIONS = [7, 14, 30];

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [days, setDays] = useState(30);

  const fetch = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const res = await axios.get(`${API_URL}/api/dashboard`, { params: { days } });
      setData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load dashboard.');
    } finally { setLoading(false); }
  }, [days]);

  useEffect(() => { fetch(); }, [fetch]);

  const dist      = data?.emotion_distribution || {};
  const trend     = data?.trend_data || [];
  const sentiment = data?.sentiment_trend || [];
  const pieData   = Object.entries(dist).map(([name, value]) => ({ name, value }));
  const wellness  = data?.wellness_score ?? 50;
  const avgConf   = data?.average_confidence;
  const recentEmo = data?.recent_emotion;

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}
        className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8"
      >
        <div>
          <h1 className="font-display text-2xl font-bold text-white mb-1">Analytics Dashboard</h1>
          <p className="text-sm text-slate-500">Your emotion trends and wellness insights</p>
        </div>
        <div className="flex items-center gap-3">
          {/* Day selector */}
          <div className="flex rounded-xl overflow-hidden border border-white/[0.07]" style={{ background: 'rgba(255,255,255,0.03)' }}>
            {DAYS_OPTIONS.map(d => (
              <button key={d} onClick={() => setDays(d)}
                className={`px-4 py-2 text-xs font-semibold transition-all duration-200 ${
                  days === d
                    ? 'bg-indigo-500/20 text-indigo-300'
                    : 'text-slate-500 hover:text-slate-300 hover:bg-white/[0.04]'
                }`}
              >{d}D</button>
            ))}
          </div>
          <button onClick={fetch} disabled={loading} className="btn-secondary p-2.5 rounded-xl" title="Refresh">
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>
      </motion.div>

      {/* Error */}
      <AnimatePresence>
        {error && (
          <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}
            className="flex items-center gap-3 p-4 mb-6 rounded-xl bg-red-500/10 border border-red-500/25 text-red-400 text-sm">
            <AlertTriangle size={16} /> {error}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard icon={Brain}      label="Total Sessions" loading={loading} index={0} value={data?.total_sessions ?? '—'} color="#6366f1" />
        <StatCard icon={Heart}      label="Wellness Score" loading={loading} index={1} value={data ? `${Math.round(wellness)}/100` : '—'} color={wellness >= 65 ? '#22c55e' : wellness >= 40 ? '#f59e0b' : '#ef4444'} />
        <StatCard icon={TrendingUp} label="Avg Confidence" loading={loading} index={2} value={avgConf ? `${Math.round(avgConf * 100)}%` : '—'} color="#8b5cf6" />
        <StatCard icon={Smile}      label="Recent Emotion" loading={loading} index={3}
          value={recentEmo
            ? <EmotionBadge emotion={recentEmo} size="sm" animate={false} />
            : '—'
          }
          color={EMOTION_COLORS[recentEmo] || resolveEmotion(recentEmo)?.color || '#6366f1'} />
      </div>

      {/* Wellness bar */}
      {!loading && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.35 }}
          className="glass p-5 mb-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-display font-semibold text-sm text-white flex items-center gap-2">
              <Heart size={13} className="text-green-400" /> Wellness Score
            </h3>
            <Sparkles size={13} className="text-indigo-400" />
          </div>
          <WellnessBar score={wellness} />
          <div className="flex justify-between mt-2 text-[10px] text-slate-600">
            <span>Positive: <strong className="text-green-400">{Math.round((data?.positive_ratio || 0) * 100)}%</strong></span>
            <span>Negative: <strong className="text-red-400">{Math.round((data?.negative_ratio || 0) * 100)}%</strong></span>
          </div>
        </motion.div>
      )}

      {/* Charts grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
        {/* Emotion trend */}
        <ChartCard title="Emotion Trend" icon={Activity} color="#6366f1" loading={loading} delay={0.15}>
          {trend.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={trend} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
                <defs>
                  <linearGradient id="grad-happy" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#22c55e" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#22c55e" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="grad-sad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="grad-neutral" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#94a3b8" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#94a3b8" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                <XAxis dataKey="date" tick={{ fontSize: 9, fill: '#475569' }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fontSize: 9, fill: '#475569' }} tickLine={false} axisLine={false} allowDecimals={false} />
                <Tooltip content={<PremiumTooltip />} />
                <Legend wrapperStyle={{ fontSize: 10, paddingTop: 8 }} />
                <Area type="monotone" dataKey="happy"   stroke="#22c55e" fill="url(#grad-happy)"   strokeWidth={2} dot={false} />
                <Area type="monotone" dataKey="sad"     stroke="#3b82f6" fill="url(#grad-sad)"     strokeWidth={2} dot={false} />
                <Area type="monotone" dataKey="neutral" stroke="#94a3b8" fill="url(#grad-neutral)" strokeWidth={2} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[220px] text-slate-600 text-sm">
              <div className="text-center">
                <BarChart3 size={28} className="mx-auto mb-2 opacity-30" />
                No trend data yet
              </div>
            </div>
          )}
        </ChartCard>

        {/* Emotion distribution pie */}
        <ChartCard title="Emotion Distribution" icon={Zap} color="#8b5cf6" loading={loading} delay={0.2}>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={pieData} cx="40%" cy="50%"
                  innerRadius={50} outerRadius={85}
                  paddingAngle={3} dataKey="value"
                  animationBegin={200} animationDuration={900}
                >
                  {pieData.map(({ name }) => (
                    <Cell key={name} fill={EMOTION_COLORS[name?.toLowerCase()] || '#818cf8'} />
                  ))}
                </Pie>
                <Tooltip content={<PremiumTooltip />} />
                <Legend
                  layout="vertical" align="right" verticalAlign="middle"
                  formatter={(value) => (
                    <span style={{ fontSize: 10, color: '#94a3b8' }}>
                      {EMOTION_EMOJIS[value] || '🎭'} {value}
                    </span>
                  )}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[220px] text-slate-600 text-sm">
              <div className="text-center">
                <Zap size={28} className="mx-auto mb-2 opacity-30" />
                No sessions yet
              </div>
            </div>
          )}
        </ChartCard>
      </div>

      {/* Sentiment trend */}
      <ChartCard title="Sentiment Score Trend" icon={TrendingUp} color="#22c55e" loading={loading} delay={0.25}>
        {sentiment.length > 0 ? (
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={sentiment} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis dataKey="date" tick={{ fontSize: 9, fill: '#475569' }} tickLine={false} axisLine={false} />
              <YAxis domain={[-1, 1]} tick={{ fontSize: 9, fill: '#475569' }} tickLine={false} axisLine={false} />
              <Tooltip content={<PremiumTooltip />} />
              <defs>
                <linearGradient id="grad-sentiment" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%"   stopColor="#ef4444" />
                  <stop offset="50%"  stopColor="#f59e0b" />
                  <stop offset="100%" stopColor="#22c55e" />
                </linearGradient>
              </defs>
              <Line
                type="monotone" dataKey="score"
                stroke="url(#grad-sentiment)"
                strokeWidth={2.5} dot={false}
                activeDot={{ r: 5, fill: '#6366f1' }}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex items-center justify-center h-[180px] text-slate-600 text-sm">
            <div className="text-center">
              <TrendingUp size={28} className="mx-auto mb-2 opacity-30" />
              No sentiment data yet
            </div>
          </div>
        )}
      </ChartCard>

      {/* Copilot Widget */}
      <div className="mt-5">
        <CopilotWidget />
      </div>
    </div>
  );
}
