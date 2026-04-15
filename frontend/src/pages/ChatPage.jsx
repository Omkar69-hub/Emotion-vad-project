// src/pages/ChatPage.jsx — Premium Chat UI v3 (17-emotion system)
import React, { useState, useRef, useEffect, useCallback } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Mic, Square, Send, Upload, Loader2, FileAudio,
  Volume2, Zap, ChevronDown, X, Pause, Brain, Sparkles,
  Globe, AlertCircle,
} from 'lucide-react';
import EmotionBadge, { EmotionGroupBadge } from '../components/EmotionBadge';
import { resolveEmotion } from '../emotionConfig';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// ── Probability Bars (17-emotion) ──────────────────────────────
function ProBars({ probs }) {
  if (!probs || !Object.keys(probs).length) return null;
  const sorted = Object.entries(probs).sort(([, a], [, b]) => b - a).slice(0, 6);
  return (
    <div className="flex flex-col gap-2 mt-3">
      {sorted.map(([emo, prob]) => {
        const cfg = resolveEmotion(emo);
        return (
          <div key={emo}>
            <div className="flex justify-between mb-1">
              <span className="text-[10px] text-slate-400 flex items-center gap-1">
                <span>{cfg.emoji}</span> {cfg.label}
              </span>
              <span className="text-[10px] font-bold" style={{ color: cfg.color }}>
                {Math.round(prob * 100)}%
              </span>
            </div>
            <div className="progress-track">
              <motion.div
                className="progress-fill"
                initial={{ width: 0 }}
                animate={{ width: `${prob * 100}%` }}
                transition={{ duration: 0.6, ease: 'easeOut', delay: 0.1 }}
                style={{ background: `linear-gradient(90deg, ${cfg.color}80, ${cfg.color})` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ── TTS Button ──────────────────────────────────────────────────
function TTSButton({ text }) {
  const [playing, setPlaying] = useState(false);
  const [loading, setLoading] = useState(false);
  const audioRef = useRef(null);

  const handlePlay = async () => {
    if (playing && audioRef.current) { audioRef.current.pause(); setPlaying(false); return; }
    setLoading(true);
    try {
      const res = await axios.post(`${API_URL}/api/tts`, { text }, { responseType: 'blob' });
      const url = URL.createObjectURL(new Blob([res.data], { type: 'audio/mpeg' }));
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => { setPlaying(false); URL.revokeObjectURL(url); };
      await audio.play();
      setPlaying(true);
    } catch {}
    finally { setLoading(false); }
  };

  return (
    <button onClick={handlePlay} disabled={loading} className="tts-btn">
      {loading ? <Loader2 size={10} className="animate-spin" /> : playing ? <Pause size={10} /> : <Volume2 size={10} />}
      {playing ? 'Pause' : 'Listen'}
    </button>
  );
}

// ── Wave Recording Bars ─────────────────────────────────────────
function WaveBars() {
  return (
    <div className="flex items-end gap-[3px] h-7">
      {[12, 20, 28, 22, 16, 24, 18, 14, 26].map((h, i) => (
        <div key={i} className="wave-bar animate-wave"
          style={{ width: 3, height: h, animationDelay: `${i * 0.07}s` }} />
      ))}
    </div>
  );
}

// ── Analysis Insight Card ───────────────────────────────────────
function AnalysisCard({ data, emotion, confidence, inputType }) {
  const cfg = resolveEmotion(emotion);
  const emoRefined = data.emotion_refined || emotion;
  const cfgRefined = resolveEmotion(emoRefined);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      className="glass p-4 mt-1 max-w-sm"
      style={{ borderLeft: `3px solid ${cfg.color}60` }}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex flex-col gap-1.5">
          <EmotionBadge emotion={emotion} confidence={confidence} size="md" />
          {emoRefined !== emotion && (
            <div className="flex items-center gap-1 text-[10px] text-slate-500">
              <Sparkles size={9} className="text-indigo-400" />
              Refined: <EmotionBadge emotion={emoRefined} size="xs" animate={false} className="ml-0.5" />
            </div>
          )}
          <EmotionGroupBadge emotion={emotion} />
        </div>
        <span className="text-[10px] text-slate-500 flex items-center gap-1 flex-shrink-0">
          {inputType === 'voice' ? <Mic size={9} /> : <Zap size={9} />}
          {inputType === 'voice' ? 'Voice' : 'Text'}
        </span>
      </div>

      {/* Prob bars */}
      <ProBars probs={data.all_probs} />

      {/* Insights */}
      <div className="mt-3 space-y-2">
        {data.explanation && (
          <div className="p-2.5 rounded-lg bg-white/[0.04] text-xs text-slate-300 leading-relaxed">
            <span className="text-indigo-400 font-semibold">💡 Insight: </span>
            {data.explanation}
          </div>
        )}
        {data.mental_state && (
          <div className="p-2.5 rounded-lg bg-white/[0.03] text-xs text-slate-400 leading-relaxed">
            <span className="font-semibold" style={{ color: cfg.color }}>🧠 Mental State: </span>
            {data.mental_state}
          </div>
        )}
        {data.suggestion && (
          <div className="p-2.5 rounded-lg text-xs text-slate-300 leading-relaxed border-l-2 border-indigo-500/50 bg-indigo-500/[0.06]">
            <span className="text-indigo-400 font-semibold">✨ Tip: </span>
            {data.suggestion}
          </div>
        )}
        {data.input_content && (
          <div className="text-[10px] text-slate-600 italic px-1">
            📝 "{data.input_content?.substring(0, 80)}{data.input_content?.length > 80 ? '…' : ''}"
          </div>
        )}
        {data.detected_language && data.detected_language !== 'en' && (
          <div className="flex items-center gap-1 text-[10px] text-slate-600">
            <Globe size={9} /> Detected: {data.detected_language.toUpperCase()}
          </div>
        )}
      </div>
    </motion.div>
  );
}

// ── Chat Message ────────────────────────────────────────────────
function ChatMessage({ msg }) {
  const isUser = msg.role === 'user';
  const isAnalysis = Boolean(msg.analysisData);

  return (
    <motion.div
      initial={{ opacity: 0, y: 16, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
      className={`flex flex-col gap-2 ${isUser ? 'items-end' : 'items-start'}`}
    >
      <div className={`flex items-end gap-2.5 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
        {/* Avatar */}
        <div className={`w-7 h-7 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-bold ${
          isUser
            ? 'bg-gradient-to-br from-indigo-500 to-violet-600 text-white'
            : 'bg-white/[0.07] text-indigo-300 border border-white/10'
        }`}>
          {isUser ? 'U' : <Brain size={13} />}
        </div>

        {/* Bubble */}
        {!isAnalysis && (
          <div className={isUser ? 'bubble-user' : 'bubble-ai'}>
            <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.65 }}>{msg.content}</div>
            {!isUser && <div className="mt-2.5"><TTSButton text={msg.content} /></div>}
          </div>
        )}

        {isAnalysis && isUser && (
          <div className="bubble-user opacity-80 text-xs">
            {msg.content}
          </div>
        )}
      </div>

      {/* Analysis card */}
      {msg.analysisData && (
        <div className="ml-9">
          <AnalysisCard
            data={msg.analysisData}
            emotion={msg.emotion}
            confidence={msg.confidence}
            inputType={msg.inputType}
          />
        </div>
      )}

      <span className="text-[10px] text-slate-600 px-1">
        {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
      </span>
    </motion.div>
  );
}

// ── Main Chat Page ──────────────────────────────────────────────
export default function ChatPage() {
  const [messages, setMessages] = useState([{
    id: 'welcome', role: 'assistant',
    content: "Hello! I'm VoxMind AI — your emotion-aware companion. I can detect 17 nuanced emotions from your voice or text. Share how you're feeling and I'll provide empathetic, personalized insights. 💙",
    timestamp: new Date().toISOString(),
  }]);
  const [text, setText] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [audioFile, setAudioFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState('text');
  const [lastEmo, setLastEmo] = useState(null);
  const [showScroll, setShowScroll] = useState(false);

  const mediaRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const fileRef = useRef(null);
  const bottomRef = useRef(null);
  const containerRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const handleScroll = () => {
    const el = containerRef.current;
    if (el) setShowScroll(el.scrollHeight - el.scrollTop - el.clientHeight > 120);
  };

  const addMsg = (msg) => setMessages(prev => [...prev, { id: Date.now().toString() + Math.random(), timestamp: new Date().toISOString(), ...msg }]);

  const submitText = useCallback(async () => {
    if (!text.trim()) return;
    const userText = text.trim();
    setText('');
    setLoading(true);
    addMsg({ role: 'user', content: userText });

    try {
      const [textRes, chatPrep] = await Promise.all([
        axios.post(`${API_URL}/api/text-predict`, { text: userText }),
        Promise.resolve(messages),
      ]);
      const data = textRes.data;
      const emo = data.emotion_refined || data.emotion || 'neutral';
      setLastEmo({ emotion: emo, confidence: data.confidence });

      // Add analysis message
      addMsg({
        role: 'user',
        content: `Analysis: "${userText.slice(0, 50)}${userText.length > 50 ? '…' : ''}"`,
        emotion: emo,
        confidence: data.confidence,
        inputType: 'text',
        analysisData: { ...data, input_content: userText },
      });

      // Get chatbot response
      const chat = await axios.post(`${API_URL}/api/chat`, {
        message: userText,
        emotion: emo,
        confidence: data.confidence,
        conversation_history: messages.slice(-10).map(m => ({ role: m.role, content: m.content })),
        input_type: 'text',
      });
      addMsg({ role: 'assistant', content: chat.data.response });
    } catch (err) {
      addMsg({ role: 'assistant', content: `⚠️ ${err.response?.data?.detail || 'Analysis failed. Please check backend.'}` });
    } finally { setLoading(false); }
  }, [text, messages]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 140)}px`;
    }
  }, [text]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRef.current = new MediaRecorder(stream);
      chunksRef.current = [];
      mediaRef.current.ondataavailable = (e) => { if (e.data.size > 0) chunksRef.current.push(e.data); };
      mediaRef.current.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/wav' });
        stream.getTracks().forEach(t => t.stop());
        await submitVoice(new File([blob], `recording-${Date.now()}.wav`, { type: 'audio/wav' }));
      };
      mediaRef.current.start();
      setIsRecording(true);
      setRecordingTime(0);
      timerRef.current = setInterval(() => setRecordingTime(t => t + 1), 1000);
    } catch {
      addMsg({ role: 'assistant', content: '⚠️ Microphone access denied. Please allow microphone permissions in your browser.' });
    }
  };

  const stopRecording = () => {
    if (mediaRef.current && isRecording) {
      mediaRef.current.stop();
      setIsRecording(false);
      clearInterval(timerRef.current);
    }
  };

  const submitVoice = async (file) => {
    setLoading(true);
    addMsg({ role: 'user', content: `🎤 Processing voice: ${file.name}` });
    const fd = new FormData();
    fd.append('file', file);
    try {
      const res = await axios.post(`${API_URL}/api/predict`, fd, { headers: { 'Content-Type': 'multipart/form-data' } });
      const data = res.data;
      const emo = data.emotion_refined || data.emotion || 'neutral';
      setLastEmo({ emotion: emo, confidence: data.confidence });

      addMsg({
        role: 'user',
        content: 'Voice emotion analysis complete',
        emotion: emo,
        confidence: data.confidence,
        inputType: 'voice',
        analysisData: data,
      });

      const chat = await axios.post(`${API_URL}/api/chat`, {
        message: data.input_content || `Voice detected: ${emo}`,
        emotion: emo,
        confidence: data.confidence,
        conversation_history: messages.slice(-10).map(m => ({ role: m.role, content: m.content })),
        input_type: 'voice',
      });
      addMsg({ role: 'assistant', content: chat.data.response });
    } catch (err) {
      addMsg({ role: 'assistant', content: `⚠️ ${err.response?.data?.detail || 'Voice analysis failed.'}` });
    } finally { setLoading(false); setAudioFile(null); }
  };

  const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <div className="flex-shrink-0 flex items-center justify-between px-5 py-3.5 border-b border-white/[0.07]"
        style={{ background: 'rgba(5,8,20,0.9)', backdropFilter: 'blur(20px)' }}>
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl flex items-center justify-center"
            style={{ background: 'rgba(99,102,241,0.15)', border: '1px solid rgba(99,102,241,0.3)' }}>
            <Brain size={16} className="text-indigo-400" />
          </div>
          <div>
            <h2 className="font-display font-bold text-sm text-white">AI Emotion Assistant</h2>
            <p className="text-[10px] text-slate-500">17-emotion · Voice & Text · Multilingual</p>
          </div>
        </div>
        {lastEmo && (
          <div className="flex items-center gap-2">
            <EmotionBadge emotion={lastEmo.emotion} confidence={lastEmo.confidence} size="md" pulse />
          </div>
        )}
      </div>

      {/* Messages */}
      <div
        ref={containerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto py-6 space-y-6"
        style={{ paddingLeft: 'max(16px, 5%)', paddingRight: 'max(16px, 5%)', maxWidth: 840, marginLeft: 'auto', marginRight: 'auto', width: '100%' }}
      >
        {messages.map(msg => <ChatMessage key={msg.id} msg={msg} />)}

        <AnimatePresence>
          {loading && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              className="flex items-center gap-3">
              <div className="w-7 h-7 rounded-full bg-white/[0.07] border border-white/10 flex items-center justify-center">
                <Brain size={12} className="text-indigo-400" />
              </div>
              <div className="bubble-ai flex items-center gap-3 py-2.5">
                <div className="flex gap-1">
                  {[0, 1, 2].map(i => (
                    <motion.div key={i} className="w-1.5 h-1.5 rounded-full bg-indigo-400"
                      animate={{ y: [0, -6, 0] }}
                      transition={{ duration: 0.7, repeat: Infinity, delay: i * 0.15 }} />
                  ))}
                </div>
                <span className="text-xs text-slate-500">Analyzing with AI…</span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        <div ref={bottomRef} />
      </div>

      {/* Scroll to bottom */}
      <AnimatePresence>
        {showScroll && (
          <motion.button
            initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.8 }}
            onClick={() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' })}
            className="fixed bottom-36 right-6 w-9 h-9 rounded-full btn-primary p-0 shadow-glow z-10"
          >
            <ChevronDown size={16} />
          </motion.button>
        )}
      </AnimatePresence>

      {/* Input Area */}
      <div className="flex-shrink-0 border-t border-white/[0.07] px-4 py-4"
        style={{ background: 'rgba(5,8,20,0.97)', backdropFilter: 'blur(24px)', maxWidth: 840, margin: '0 auto', width: '100%' }}>

        {/* Mode tabs */}
        <div className="flex gap-2 mb-3">
          {[{ key: 'text', icon: Zap, label: 'Text' }, { key: 'voice', icon: Mic, label: 'Voice' }].map(({ key, icon: Icon, label }) => (
            <button key={key} onClick={() => setMode(key)}
              className={`flex items-center gap-1.5 px-4 py-1.5 rounded-full text-xs font-semibold transition-all duration-200 ${
                mode === key
                  ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/40'
                  : 'bg-white/[0.04] text-slate-500 border border-white/[0.06] hover:text-slate-300'
              }`}>
              <Icon size={11} /> {label}
            </button>
          ))}
        </div>

        {/* Staged audio file */}
        <AnimatePresence>
          {audioFile && (
            <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="flex items-center justify-between p-3 mb-3 rounded-xl bg-indigo-500/10 border border-indigo-500/25">
              <div className="flex items-center gap-2 text-sm text-indigo-300">
                <FileAudio size={14} /> {audioFile.name}
              </div>
              <div className="flex gap-2">
                <button onClick={() => submitVoice(audioFile)} disabled={loading} className="btn-primary text-xs py-1.5 px-3">
                  {loading ? <Loader2 size={12} className="animate-spin" /> : 'Analyze'}
                </button>
                <button onClick={() => setAudioFile(null)} className="btn-ghost p-1.5"><X size={13} /></button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Text input */}
        {mode === 'text' ? (
          <div className="flex gap-3 items-end">
            <textarea
              ref={textareaRef}
              value={text}
              onChange={e => setText(e.target.value)}
              onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submitText(); }}}
              placeholder="Share how you're feeling… (Enter to send, Shift+Enter for new line)"
              className="input flex-1 resize-none"
              rows={1}
              style={{ minHeight: 48, maxHeight: 140, paddingTop: 13, paddingBottom: 13 }}
            />
            <motion.button
              whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}
              onClick={submitText}
              disabled={!text.trim() || loading}
              className="btn-primary h-12 w-12 p-0 rounded-xl flex-shrink-0"
            >
              {loading ? <Loader2 size={17} className="animate-spin" /> : <Send size={17} />}
            </motion.button>
          </div>
        ) : (
          <div className="flex gap-3 items-center">
            <input ref={fileRef} type="file" accept=".wav" onChange={e => {
              const f = e.target.files[0];
              if (f?.name.endsWith('.wav')) setAudioFile(f);
              e.target.value = '';
            }} className="hidden" />
            <button onClick={() => fileRef.current?.click()} className="btn-secondary gap-2 h-12 px-4 flex-shrink-0 text-sm" disabled={isRecording || loading}>
              <Upload size={14} /> WAV File
            </button>
            <div className="flex-1 flex justify-center">
              {isRecording ? (
                <div className="flex items-center gap-4">
                  <WaveBars />
                  <span className="text-red-400 font-mono font-bold text-xl">{fmt(recordingTime)}</span>
                  <button onClick={stopRecording}
                    className="flex items-center gap-2 px-5 py-2.5 rounded-full text-sm font-bold text-red-400"
                    style={{ background: 'rgba(239,68,68,0.15)', border: '1px solid rgba(239,68,68,0.4)' }}>
                    <Square size={14} fill="currentColor" /> Stop
                  </button>
                </div>
              ) : (
                <motion.button whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}
                  onClick={startRecording} disabled={loading}
                  className="btn-primary gap-3 px-8 py-3 text-base rounded-full">
                  <Mic size={20} /> Record Voice
                </motion.button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
