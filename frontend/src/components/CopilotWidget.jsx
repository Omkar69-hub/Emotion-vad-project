// src/components/CopilotWidget.jsx — Premium AI Copilot Panel
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Brain, ChevronDown, ChevronUp, Loader2,
  AlertTriangle, Sparkles, Lightbulb, TrendingUp,
  RefreshCw, Quote
} from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function CopilotWidget() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState(true);

  const fetch = async () => {
    setLoading(true); setError('');
    try {
      const token = localStorage.getItem('voxmind_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`${API_URL}/api/copilot`, { headers });
      setData(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Copilot unavailable.');
    } finally { setLoading(false); }
  };

  useEffect(() => { fetch(); }, []);

  const alertLevel = data?.alert?.level;
  const alertColor = alertLevel === 'high' ? '#ef4444' : alertLevel === 'medium' ? '#f59e0b' : '#22c55e';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      className="glass overflow-hidden"
      style={{ borderLeft: '3px solid rgba(99,102,241,0.5)' }}
    >
      {/* Header */}
      <button
        onClick={() => setExpanded(e => !e)}
        className="w-full flex items-center justify-between p-5 text-left group"
      >
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center"
            style={{ background: 'linear-gradient(135deg, rgba(99,102,241,0.2), rgba(139,92,246,0.15))', border: '1px solid rgba(99,102,241,0.3)' }}>
            <Brain size={16} className="text-indigo-400" />
          </div>
          <div>
            <div className="font-display font-bold text-sm text-white flex items-center gap-2">
              AI Copilot
              <span className="text-[9px] px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-400 border border-indigo-500/25 font-semibold uppercase tracking-wide">
                Beta
              </span>
            </div>
            <div className="text-[10px] text-slate-500">Proactive emotional intelligence</div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {!loading && !error && (
            <button onClick={(e) => { e.stopPropagation(); fetch(); }}
              className="btn-ghost p-1.5 opacity-0 group-hover:opacity-100 transition-opacity"
              title="Refresh insights">
              <RefreshCw size={13} />
            </button>
          )}
          <motion.div animate={{ rotate: expanded ? 0 : -90 }} transition={{ duration: 0.2 }}>
            <ChevronDown size={16} className="text-slate-500" />
          </motion.div>
        </div>
      </button>

      {/* Content */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
            className="overflow-hidden"
          >
            <div className="px-5 pb-5 space-y-4 border-t border-white/[0.05]" style={{ paddingTop: 16 }}>
              {loading ? (
                <div className="flex items-center gap-3 py-4">
                  <Loader2 size={16} className="animate-spin text-indigo-400" />
                  <span className="text-sm text-slate-500">Analyzing your emotion patterns…</span>
                </div>
              ) : error ? (
                <div className="flex items-center gap-2 text-sm text-red-400/80 py-2">
                  <AlertTriangle size={14} /> {error}
                </div>
              ) : data ? (
                <>
                  {/* Alert banner */}
                  {data.alert?.message && (
                    <motion.div
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      className="flex items-start gap-3 p-3 rounded-xl text-xs leading-relaxed"
                      style={{
                        background: `${alertColor}12`,
                        border: `1px solid ${alertColor}30`,
                        color: alertColor,
                      }}
                    >
                      <AlertTriangle size={13} className="flex-shrink-0 mt-0.5" />
                      <p>{data.alert.message}</p>
                    </motion.div>
                  )}

                  {/* Greeting & insight */}
                  {data.greeting && (
                    <div>
                      <p className="text-sm font-semibold text-white mb-1">{data.greeting}</p>
                      {data.insight && (
                        <p className="text-xs text-slate-400 leading-relaxed">{data.insight}</p>
                      )}
                    </div>
                  )}

                  {/* Patterns */}
                  {data.patterns?.length > 0 && (
                    <div>
                      <div className="flex items-center gap-1.5 mb-2.5 text-[10px] text-indigo-400 font-semibold uppercase tracking-wide">
                        <TrendingUp size={10} /> Patterns Detected
                      </div>
                      <div className="space-y-2">
                        {data.patterns.map((p, i) => (
                          <motion.div
                            key={i}
                            initial={{ opacity: 0, x: -8 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: i * 0.08 }}
                            className="flex items-start gap-2 text-xs text-slate-300"
                          >
                            <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 flex-shrink-0 mt-1.5" />
                            {p}
                          </motion.div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Recommendations */}
                  {data.recommendations?.length > 0 && (
                    <div>
                      <div className="flex items-center gap-1.5 mb-2.5 text-[10px] text-violet-400 font-semibold uppercase tracking-wide">
                        <Sparkles size={10} /> Personalized Tips
                      </div>
                      <div className="space-y-2">
                        {data.recommendations.slice(0, 3).map((rec, i) => (
                          <motion.div
                            key={i}
                            initial={{ opacity: 0, x: -8 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: i * 0.08 + 0.1 }}
                            className="flex items-start gap-2.5 p-2.5 rounded-lg bg-white/[0.03] text-xs text-slate-300"
                          >
                            <Lightbulb size={11} className="text-amber-400 flex-shrink-0 mt-0.5" />
                            {rec}
                          </motion.div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Motivational quote */}
                  {data.quote && (
                    <motion.div
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      transition={{ delay: 0.3 }}
                      className="p-3 rounded-xl bg-white/[0.02] border border-white/[0.05] text-xs text-slate-500 italic flex items-start gap-2"
                    >
                      <Quote size={13} className="text-slate-600 flex-shrink-0 mt-0.5" />
                      "{data.quote}"
                    </motion.div>
                  )}
                </>
              ) : (
                <div className="text-xs text-slate-600 py-3 text-center">
                  No insights available yet. Analyze a few emotions first.
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
