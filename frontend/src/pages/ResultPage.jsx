import React from 'react';
import { useLocation, Navigate, Link } from 'react-router-dom';
import { ArrowLeft, Brain, MessageSquare, ShieldAlert, Sparkles, TrendingUp } from 'lucide-react';

const EMOTION_COLORS = {
  angry: 'from-red-500 to-rose-600',
  happy: 'from-amber-400 to-orange-500',
  sad: 'from-blue-500 to-cyan-600',
  fearful: 'from-fuchsia-500 to-purple-600',
  disgust: 'from-emerald-500 to-teal-600',
  neutral: 'from-slate-400 to-gray-500',
  surprised: 'from-pink-500 to-rose-400'
};

const EMOTION_EMOJIS = {
  angry: '😠', happy: '😄', sad: '😢', 
  fearful: '😨', disgust: '🤢', neutral: '😐', surprised: '😲'
};

export default function ResultPage() {
  const location = useLocation();
  const { result } = location.state || {};

  if (!result) {
    return <Navigate to="/" replace />;
  }

  const { emotion, confidence, explanation, mental_state, suggestion } = result;
  const gradientClass = EMOTION_COLORS[emotion.toLowerCase()] || 'from-indigo-500 to-purple-600';
  const emoji = EMOTION_EMOJIS[emotion.toLowerCase()] || '🧠';

  return (
    <div className="max-w-4xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-8 duration-700">
      
      <div className="flex items-center gap-4 mb-8">
        <Link to="/" className="p-2 bg-white/5 hover:bg-white/10 rounded-full transition-colors hidden md:block">
          <ArrowLeft size={24} />
        </Link>
        <div>
          <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">Analysis Complete</h1>
          <p className="text-slate-400 mt-1">Here's what our AI detected from the voice pattern.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        
        {/* Primary Emotion Card */}
        <div className={`col-span-1 md:col-span-3 lg:col-span-1 glass-panel p-8 relative overflow-hidden bg-gradient-to-br ${gradientClass} bg-opacity-10 shadow-2xl`}>
          <div className="absolute top-0 left-0 w-full h-1 bg-white/20"></div>
          <div className="flex flex-col items-center justify-center h-full text-center gap-4 py-6">
            <div className="text-7xl drop-shadow-2xl animate-in zoom-in duration-500 delay-150">{emoji}</div>
            <div>
              <div className="text-sm font-bold uppercase tracking-widest text-white/70 mb-1">Detected Emotion</div>
              <div className="text-4xl font-black capitalize text-white drop-shadow-md">{emotion}</div>
            </div>
            
            <div className="mt-4 w-full bg-black/20 rounded-full p-1 flex items-center shadow-inner">
              <div 
                className="h-2 rounded-full bg-white transition-all duration-1000 ease-out"
                style={{ width: `${Math.round(confidence * 100)}%` }}
              ></div>
            </div>
            <div className="text-sm font-medium text-white/80">
              {(confidence * 100).toFixed(1)}% Confidence
            </div>
          </div>
        </div>

        {/* LLM Insights */}
        <div className="col-span-1 md:col-span-3 lg:col-span-2 flex flex-col gap-6">
          
          <div className="glass-panel p-6">
            <div className="flex items-center gap-3 mb-4 text-indigo-400">
              <Sparkles size={20} />
              <h3 className="font-bold text-lg text-white">Explanation</h3>
            </div>
            <p className="text-slate-300 leading-relaxed text-lg">{explanation}</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="glass-panel p-6 border-t-2 border-t-fuchsia-500/50">
              <div className="flex items-center gap-3 mb-4 text-fuchsia-400">
                <Brain size={20} />
                <h3 className="font-bold text-white">Mental State</h3>
              </div>
              <p className="text-slate-300 leading-relaxed">{mental_state}</p>
            </div>

            <div className="glass-panel p-6 border-t-2 border-t-emerald-500/50">
              <div className="flex items-center gap-3 mb-4 text-emerald-400">
                <MessageSquare size={20} />
                <h3 className="font-bold text-white">Suggested Response</h3>
              </div>
              <p className="text-slate-300 leading-relaxed">{suggestion}</p>
            </div>
          </div>

        </div>

      </div>
      
      <div className="flex justify-center pt-8">
        <Link to="/" className="glass-button flex items-center gap-2">
          <ArrowLeft size={18} /> Analyze Another File
        </Link>
      </div>

    </div>
  );
}
