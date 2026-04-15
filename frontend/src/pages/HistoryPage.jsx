// src/pages/HistoryPage.jsx — Premium History with animations
import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Clock, Mic, MessageSquare, RefreshCw, Loader2,
  ChevronDown, ChevronUp, AlertTriangle, Inbox,
  Lightbulb, Brain, Sparkles, FileAudio
} from 'lucide-react';
import EmotionBadge from '../components/EmotionBadge';
import { resolveEmotion } from '../emotionConfig';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function LogCard({ log, index }) {
  const [expanded, setExpanded] = useState(false);
  const emo = resolveEmotion(log.emotion_refined || log.emotion);
  const date = new Date(log.timestamp);
  const sentimentColor = log.sentiment_score > 0 ? '#22c55e' : log.sentiment_score < 0 ? '#ef4444' : '#94a3b8';

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: index * 0.04, ease: [0.16, 1, 0.3, 1] }}
    >
      <div
        className="glass cursor-pointer overflow-hidden"
        style={{ borderLeft: `3px solid ${emo.color}60` }}
        onClick={() => setExpanded(!expanded)}
      >
        <div className="p-4">
          {/* Header */}
          <div className="flex items-center gap-3">
            {/* Type icon */}
            <div className={`w-9 h-9 rounded-xl flex-shrink-0 flex items-center justify-center ${
              log.input_type === 'voice' ? 'bg-indigo-500/15' : 'bg-pink-500/12'
            }`}>
              {log.input_type === 'voice'
                ? <Mic size={15} className="text-indigo-400" />
                : <MessageSquare size={15} className="text-pink-400" />
              }
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap mb-1">
                <EmotionBadge emotion={log.emotion_refined || log.emotion} size="sm" animate={false} />
                {log.emotion_refined && log.emotion_refined !== log.emotion && (
                  <span className="text-[9px] text-slate-600">
                    (base: {log.emotion})
                  </span>
                )}
                <span className="text-[10px] text-slate-500 px-2 py-0.5 rounded-md bg-white/[0.04]">
                  {log.input_type === 'voice' ? '🎤 Voice' : '💬 Text'}
                </span>
              </div>
              {log.input_content && (
                <p className="text-xs text-slate-400 truncate">
                  {log.input_type === 'voice' ? `📝 "${log.input_content}"` : `"${log.input_content}"`}
                </p>
              )}
            </div>

            {/* Meta */}
            <div className="flex flex-col items-end gap-1.5 flex-shrink-0">
              <span className="text-[10px] text-slate-500">
                {date.toLocaleDateString()} {date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </span>
              {expanded ? <ChevronUp size={13} className="text-slate-500" /> : <ChevronDown size={13} className="text-slate-500" />}
            </div>
          </div>

          {/* Confidence bar */}
          <div className="mt-3 flex items-center gap-3">
            <div className="progress-track flex-1">
              <div className="progress-fill" style={{
                width: `${log.confidence * 100}%`,
                background: `linear-gradient(90deg, ${emo.color}80, ${emo.color})`,
              }} />
            </div>
            <span className="text-[10px] font-bold flex-shrink-0" style={{ color: emo.color }}>
              {Math.round(log.confidence * 100)}%
            </span>
          </div>
        </div>

        {/* Expanded details */}
        <AnimatePresence>
          {expanded && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
              className="overflow-hidden"
            >
              <div className="px-4 pb-4 pt-0 space-y-3 border-t border-white/[0.05]" style={{ paddingTop: 12 }}>
                {log.explanation && (
                  <div className="p-3 rounded-xl bg-white/[0.03] text-xs text-slate-300 leading-relaxed">
                    <div className="flex items-center gap-1.5 mb-1.5 text-indigo-400 font-semibold text-[10px] uppercase tracking-wide">
                      <Lightbulb size={10} /> Insight
                    </div>
                    {log.explanation}
                  </div>
                )}
                {log.mental_state && (
                  <div className="p-3 rounded-xl bg-white/[0.03] text-xs text-slate-300 leading-relaxed">
                    <div className="flex items-center gap-1.5 mb-1.5 text-violet-400 font-semibold text-[10px] uppercase tracking-wide">
                      <Brain size={10} /> Mental State
                    </div>
                    {log.mental_state}
                  </div>
                )}
                {log.suggestion && (
                  <div className="p-3 rounded-xl text-xs text-slate-300 leading-relaxed border-l-2 border-indigo-500/50 bg-indigo-500/[0.07]">
                    <div className="flex items-center gap-1.5 mb-1.5 text-indigo-400 font-semibold text-[10px] uppercase tracking-wide">
                      <Sparkles size={10} /> Suggestion
                    </div>
                    {log.suggestion}
                  </div>
                )}
                {log.sentiment_score != null && (
                  <div className="flex items-center gap-2 text-xs text-slate-500 pt-1">
                    Sentiment:
                    <span className="font-bold text-xs" style={{ color: sentimentColor }}>
                      {log.sentiment_score > 0 ? '+' : ''}{log.sentiment_score.toFixed(2)}
                    </span>
                  </div>
                )}
                {log.filename && (
                  <div className="flex items-center gap-1.5 text-[10px] text-slate-600 font-mono">
                    <FileAudio size={10} /> {log.filename}
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  );
}

function SkeletonCard() {
  return (
    <div className="glass p-4">
      <div className="flex items-center gap-3">
        <div className="skeleton w-9 h-9 rounded-xl" />
        <div className="flex-1 space-y-2">
          <div className="skeleton h-4 w-24 rounded-full" />
          <div className="skeleton h-3 w-48 rounded" />
        </div>
        <div className="skeleton h-3 w-20 rounded" />
      </div>
      <div className="skeleton h-1.5 rounded-full mt-3" />
    </div>
  );
}

export default function HistoryPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('all');
  const [page, setPage] = useState(0);
  const LIMIT = 15;

  const fetchLogs = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const params = { limit: LIMIT, skip: page * LIMIT, ...(filter !== 'all' ? { input_type: filter } : {}) };
      const res = await axios.get(`${API_URL}/api/history`, { params });
      setLogs(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load history.');
    } finally { setLoading(false); }
  }, [filter, page]);

  useEffect(() => { fetchLogs(); }, [fetchLogs]);
  useEffect(() => { setPage(0); }, [filter]);

  const FILTERS = [
    { key: 'all',   label: '🎭 All',    icon: Clock },
    { key: 'voice', label: '🎤 Voice',  icon: Mic },
    { key: 'text',  label: '💬 Text',   icon: MessageSquare },
  ];

  return (
    <div className="p-6 max-w-3xl mx-auto">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between mb-7"
      >
        <div>
          <h1 className="font-display text-2xl font-bold text-white mb-1">Emotion History</h1>
          <p className="text-sm text-slate-500">Your past voice and text emotion analyses</p>
        </div>
        <button
          onClick={fetchLogs}
          disabled={loading}
          className="btn-secondary p-2.5 rounded-xl"
          title="Refresh"
        >
          <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
        </button>
      </motion.div>

      {/* Filter Tabs */}
      <div className="flex gap-2 mb-6">
        {FILTERS.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setFilter(key)}
            className={`px-4 py-1.5 rounded-full text-xs font-semibold transition-all duration-200 ${
              filter === key
                ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/40'
                : 'bg-white/[0.04] text-slate-500 border border-white/[0.06] hover:text-slate-300 hover:bg-white/[0.07]'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Error */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="flex items-center gap-3 p-4 mb-5 rounded-xl bg-red-500/10 border border-red-500/25 text-red-400 text-sm"
          >
            <AlertTriangle size={16} /> {error}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Loading skeletons */}
      {loading && (
        <div className="space-y-3">
          {[1, 2, 3, 4].map(i => <SkeletonCard key={i} />)}
        </div>
      )}

      {/* Empty state */}
      {!loading && logs.length === 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex flex-col items-center justify-center py-20 text-center"
        >
          <div className="w-16 h-16 rounded-2xl bg-white/[0.04] border border-white/[0.07] flex items-center justify-center mb-5">
            <Inbox size={28} className="text-slate-500" />
          </div>
          <h3 className="font-display font-semibold text-white mb-2">No history yet</h3>
          <p className="text-sm text-slate-500 max-w-xs">Start analyzing emotions in the AI Assistant to see your session history here.</p>
        </motion.div>
      )}

      {/* Log list */}
      {!loading && logs.length > 0 && (
        <>
          <div className="space-y-3">
            {logs.map((log, i) => <LogCard key={log._id} log={log} index={i} />)}
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between mt-8 pt-6 border-t border-white/[0.06]">
            <button
              onClick={() => setPage(p => Math.max(0, p - 1))}
              disabled={page === 0 || loading}
              className="btn-secondary text-xs px-4 py-2"
            >
              ← Previous
            </button>
            <span className="text-xs text-slate-500 font-medium">
              Page {page + 1} · {logs.length} results
            </span>
            <button
              onClick={() => setPage(p => p + 1)}
              disabled={logs.length < LIMIT || loading}
              className="btn-secondary text-xs px-4 py-2"
            >
              Next →
            </button>
          </div>
        </>
      )}
    </div>
  );
}
