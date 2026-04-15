// src/pages/ProfilePage.jsx — Premium Profile with stats + PDF export
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { motion } from 'framer-motion';
import {
  User, Download, TrendingUp, TrendingDown, Minus,
  Loader2, AlertTriangle, Heart, Mic, MessageSquare,
  Sparkles, Brain, Shield, RefreshCw
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const EMO_COLORS = {
  happy: '#22c55e', sad: '#3b82f6', angry: '#ef4444',
  fearful: '#a855f7', neutral: '#94a3b8', surprised: '#f59e0b', disgusted: '#f97316',
};

function WellnessRing({ score }) {
  const pct = Math.min(Math.max(score || 50, 0), 100);
  const color = pct >= 65 ? '#22c55e' : pct >= 40 ? '#f59e0b' : '#ef4444';
  const radius = 46;
  const circ = 2 * Math.PI * radius;
  const dash = (pct / 100) * circ;

  return (
    <div className="relative w-32 h-32 mx-auto">
      <svg width="128" height="128" className="rotate-[-90deg]">
        <circle cx="64" cy="64" r={radius} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8" />
        <motion.circle
          cx="64" cy="64" r={radius}
          fill="none" stroke={color} strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={`${circ}`}
          initial={{ strokeDashoffset: circ }}
          animate={{ strokeDashoffset: circ - dash }}
          transition={{ duration: 1.2, ease: 'easeOut', delay: 0.3 }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-display font-bold" style={{ color }}>{Math.round(pct)}</span>
        <span className="text-[10px] text-slate-500 font-medium">Wellness</span>
      </div>
    </div>
  );
}

function StatBlock({ icon: Icon, label, value, color = '#6366f1', suffix = '' }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass p-4 flex flex-col gap-3"
    >
      <div className="flex items-center gap-2">
        <div className="w-8 h-8 rounded-lg flex items-center justify-center"
          style={{ background: `${color}20`, color }}>
          <Icon size={14} />
        </div>
        <span className="text-xs text-slate-500 font-medium">{label}</span>
      </div>
      <div className="text-2xl font-display font-bold text-white">
        {value}{suffix}
      </div>
    </motion.div>
  );
}

function EmotionBar({ emotion, count, total }) {
  const color = EMO_COLORS[emotion?.toLowerCase()] || '#94a3b8';
  const pct = total > 0 ? (count / total) * 100 : 0;
  const emojis = { happy: '😊', sad: '😢', angry: '😠', fearful: '😨', neutral: '😐', surprised: '😲', disgusted: '🤢' };

  return (
    <div className="flex items-center gap-3">
      <span className="text-sm w-4 text-center">{emojis[emotion?.toLowerCase()] || '🎭'}</span>
      <span className="text-xs text-slate-400 w-20 capitalize">{emotion}</span>
      <div className="flex-1 progress-track">
        <motion.div
          className="progress-fill"
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.8, ease: 'easeOut', delay: 0.2 }}
          style={{ background: `linear-gradient(90deg, ${color}80, ${color})` }}
        />
      </div>
      <span className="text-xs font-bold w-8 text-right" style={{ color }}>{Math.round(pct)}%</span>
    </div>
  );
}

export default function ProfilePage() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [error, setError] = useState('');
  const initials = (user?.name || user?.email || 'U').slice(0, 2).toUpperCase();

  const fetchProfile = async () => {
    setLoading(true); setError('');
    try {
      const token = localStorage.getItem('voxmind_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API_URL}/api/profile`, { headers });
      setData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load profile.');
    } finally { setLoading(false); }
  };

  useEffect(() => { fetchProfile(); }, []);

  const exportPDF = async () => {
    setPdfLoading(true);
    try {
      const token = localStorage.getItem('voxmind_token');
      const res = await axios.get(`${API_URL}/api/report/export`, {
        headers: { Authorization: `Bearer ${token}` },
        responseType: 'blob',
      });
      const url = URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = `voxmind-report-${new Date().toISOString().slice(0, 10)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError('PDF export failed.');
    } finally { setPdfLoading(false); }
  };

  const dashboard = data?.dashboard || {};
  const alert = data?.alert;
  const trend = dashboard.trend || 'stable';
  const TrendIcon = trend === 'improving' ? TrendingUp : trend === 'declining' ? TrendingDown : Minus;
  const trendColor = trend === 'improving' ? '#22c55e' : trend === 'declining' ? '#ef4444' : '#94a3b8';
  const dist = dashboard.emotion_distribution || {};
  const totalSessions = dashboard.total_sessions || 0;

  return (
    <div className="p-6 max-w-4xl mx-auto">
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <h1 className="font-display text-2xl font-bold text-white mb-1">Your Profile</h1>
        <p className="text-sm text-slate-500">Emotional wellness overview and insights</p>
      </motion.div>

      {/* Alert */}
      {alert && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-start gap-3 p-4 mb-6 rounded-xl text-sm"
          style={{
            background: alert.level === 'high' ? 'rgba(239,68,68,0.1)' : 'rgba(245,158,11,0.1)',
            border: `1px solid ${alert.level === 'high' ? 'rgba(239,68,68,0.3)' : 'rgba(245,158,11,0.3)'}`,
            color: alert.level === 'high' ? '#fca5a5' : '#fcd34d',
          }}
        >
          <AlertTriangle size={16} className="flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold mb-1">Wellness Alert</p>
            <p className="opacity-80 text-xs leading-relaxed">{alert.message}</p>
          </div>
        </motion.div>
      )}

      {loading ? (
        <div className="flex justify-center py-16">
          <div className="w-10 h-10 border-2 border-indigo-500/20 border-t-indigo-500 rounded-full animate-spin" />
        </div>
      ) : error ? (
        <div className="glass p-6 text-center text-red-400 text-sm">{error}</div>
      ) : (
        <div className="space-y-6">
          {/* Profile card */}
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
            className="glass p-6 flex flex-col sm:flex-row items-center sm:items-start gap-6">
            {/* Avatar */}
            <div className="flex flex-col items-center gap-3">
              <div className="relative">
                <div className="w-20 h-20 rounded-2xl flex items-center justify-center text-2xl font-display font-bold text-white"
                  style={{ background: 'linear-gradient(135deg, #6366f1, #ec4899)' }}>
                  {initials}
                </div>
                <span className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-400 rounded-full border-2 border-surface-700" />
              </div>
              <WellnessRing score={dashboard.wellness_score} />
            </div>

            {/* Info */}
            <div className="flex-1 text-center sm:text-left">
              <h2 className="font-display text-xl font-bold text-white mb-0.5">{user?.name || 'User'}</h2>
              <p className="text-sm text-slate-500 mb-4">{user?.email}</p>

              <div className="flex flex-wrap gap-2 justify-center sm:justify-start mb-5">
                {/* Trend */}
                <span className="flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold"
                  style={{ background: `${trendColor}15`, color: trendColor, border: `1px solid ${trendColor}30` }}>
                  <TrendIcon size={11} />
                  {trend === 'improving' ? 'Improving' : trend === 'declining' ? 'Declining' : 'Stable'}
                </span>
                <span className="flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-indigo-500/15 text-indigo-300 border border-indigo-500/25">
                  <Shield size={11} /> Wellness Tracked
                </span>
              </div>

              {/* Positive / Negative bars */}
              <div className="space-y-2 max-w-xs mx-auto sm:mx-0">
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="text-[10px] text-green-400 font-semibold">POSITIVE</span>
                    <span className="text-[10px] text-green-400 font-bold">{Math.round((dashboard.positive_ratio || 0) * 100)}%</span>
                  </div>
                  <div className="progress-track">
                    <motion.div className="progress-fill" initial={{ width: 0 }}
                      animate={{ width: `${(dashboard.positive_ratio || 0) * 100}%` }}
                      transition={{ duration: 0.9, ease: 'easeOut', delay: 0.5 }}
                      style={{ background: 'linear-gradient(90deg, #16a34a, #22c55e)' }} />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between mb-1">
                    <span className="text-[10px] text-red-400 font-semibold">NEGATIVE</span>
                    <span className="text-[10px] text-red-400 font-bold">{Math.round((dashboard.negative_ratio || 0) * 100)}%</span>
                  </div>
                  <div className="progress-track">
                    <motion.div className="progress-fill" initial={{ width: 0 }}
                      animate={{ width: `${(dashboard.negative_ratio || 0) * 100}%` }}
                      transition={{ duration: 0.9, ease: 'easeOut', delay: 0.6 }}
                      style={{ background: 'linear-gradient(90deg, #b91c1c, #ef4444)' }} />
                  </div>
                </div>
              </div>
            </div>

            {/* Export */}
            <button onClick={exportPDF} disabled={pdfLoading} className="btn-primary gap-2 flex-shrink-0">
              {pdfLoading ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
              {pdfLoading ? 'Generating…' : 'Export PDF'}
            </button>
          </motion.div>

          {/* Stats grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <StatBlock icon={Brain}        label="Total Sessions" value={totalSessions}                                          color="#6366f1" />
            <StatBlock icon={Mic}          label="Voice Sessions" value={data?.voice_sessions ?? '—'}                             color="#8b5cf6" />
            <StatBlock icon={MessageSquare}label="Text Sessions"  value={data?.text_sessions ?? '—'}                              color="#ec4899" />
            <StatBlock icon={Heart}        label="Wellness Score" value={Math.round(dashboard.wellness_score || 50)} suffix="/100" color="#22c55e" />
          </div>

          {/* Emotion distribution */}
          {Object.keys(dist).length > 0 && (
            <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}
              className="glass p-6">
              <h3 className="font-display font-bold text-base text-white mb-5 flex items-center gap-2">
                <Sparkles size={15} className="text-indigo-400" /> Emotion Distribution
              </h3>
              <div className="space-y-3">
                {Object.entries(dist)
                  .sort(([, a], [, b]) => b - a)
                  .map(([emo, count]) => (
                    <EmotionBar key={emo} emotion={emo} count={count} total={totalSessions} />
                  ))
                }
              </div>
            </motion.div>
          )}

          {/* Copilot insight */}
          {data?.copilot_insight && (
            <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}
              className="glass p-6"
              style={{ borderLeft: '3px solid rgba(99,102,241,0.5)', background: 'rgba(99,102,241,0.05)' }}>
              <h3 className="font-display font-bold text-base text-white mb-3 flex items-center gap-2">
                <Brain size={15} className="text-indigo-400" /> AI Copilot Insight
              </h3>
              <p className="text-sm text-slate-300 leading-relaxed">{data.copilot_insight.greeting}</p>
              <p className="text-sm text-slate-400 leading-relaxed mt-2">{data.copilot_insight.insight}</p>
            </motion.div>
          )}
        </div>
      )}
    </div>
  );
}
