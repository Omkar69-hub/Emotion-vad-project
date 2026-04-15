// src/components/OnboardingModal.jsx — First-time user walkthrough
import React, { useState, useEffect } from 'react';
import { X, Mic, MessageSquare, BarChart3, Brain, ArrowRight, CheckCircle } from 'lucide-react';

const STEPS = [
  {
    icon: Brain,
    color: '#6366f1',
    title: 'Welcome to VoxMind AI! 🧠',
    description: 'Your personal multimodal emotion intelligence assistant. Understand how you feel — from voice or text — and get empathetic AI-powered support.',
    tip: null,
  },
  {
    icon: MessageSquare,
    color: '#ec4899',
    title: 'Text Emotion Analysis',
    description: 'Simply type how you\'re feeling in the AI Assistant. Our LLM will instantly detect your emotion, analyze your mental state, and respond empathetically.',
    tip: '💡 Try: "I\'ve been feeling really anxious about my presentation tomorrow."',
  },
  {
    icon: Mic,
    color: '#8b5cf6',
    title: 'Voice Emotion Detection',
    description: 'Switch to Voice mode and record your voice or upload a WAV file. Our ML model + OpenAI Whisper analyzes acoustic features and transcribes your speech.',
    tip: '💡 Click the mic button and speak naturally. Recording takes just 3-10 seconds.',
  },
  {
    icon: BarChart3,
    color: '#22c55e',
    title: 'Dashboard & Insights',
    description: 'Track your emotional journey over time. See trends, distribution charts, and your wellness score. Your AI Copilot generates personalized insights daily.',
    tip: '💡 Visit the Dashboard after a few sessions to see your emotion trends.',
  },
  {
    icon: CheckCircle,
    color: '#f59e0b',
    title: 'You\'re all set! ✨',
    description: 'Everything you share is private and linked to your account. Your emotional data is yours — export it anytime as a PDF report from your Profile page.',
    tip: '💡 Download your Emotion Report PDF from your Profile page anytime.',
  },
];

export default function OnboardingModal({ onClose }) {
  const [step, setStep] = useState(0);
  const current = STEPS[step];
  const isLast = step === STEPS.length - 1;
  const Icon = current.icon;

  const handleClose = () => {
    localStorage.setItem('voxmind_onboarded', 'true');
    onClose();
  };

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={handleClose}
        style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)',
          backdropFilter: 'blur(8px)', zIndex: 1000, animation: 'fadeIn 0.3s ease',
        }}
      />

      {/* Modal */}
      <div style={{
        position: 'fixed', top: '50%', left: '50%',
        transform: 'translate(-50%, -50%)',
        width: '90%', maxWidth: 480, zIndex: 1001,
        background: '#0a0f1e',
        border: '1px solid rgba(99,102,241,0.3)',
        borderRadius: 20, padding: '32px 32px 28px',
        boxShadow: '0 25px 60px rgba(0,0,0,0.6)',
        animation: 'fadeIn 0.3s ease',
      }}>
        {/* Close */}
        <button
          onClick={handleClose}
          style={{
            position: 'absolute', top: 16, right: 16, background: 'none',
            border: 'none', color: 'var(--text-muted)', cursor: 'pointer',
            display: 'flex', borderRadius: 8, padding: 4,
          }}
        >
          <X size={18} />
        </button>

        {/* Step indicator dots */}
        <div style={{ display: 'flex', gap: 6, marginBottom: 28, justifyContent: 'center' }}>
          {STEPS.map((_, i) => (
            <button
              key={i}
              onClick={() => setStep(i)}
              style={{
                width: i === step ? 24 : 8, height: 8, borderRadius: 999,
                border: 'none', cursor: 'pointer', transition: 'all 0.3s ease',
                background: i === step
                  ? `linear-gradient(90deg, ${current.color}, ${current.color}cc)`
                  : i < step ? 'rgba(99,102,241,0.4)' : 'rgba(255,255,255,0.1)',
              }}
            />
          ))}
        </div>

        {/* Icon */}
        <div style={{
          width: 72, height: 72, borderRadius: 20, margin: '0 auto 20px',
          background: `${current.color}20`,
          border: `1px solid ${current.color}40`,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: `0 8px 25px ${current.color}30`,
          transition: 'all 0.3s ease',
        }}>
          <Icon size={32} style={{ color: current.color }} />
        </div>

        {/* Title */}
        <h2 style={{
          textAlign: 'center', fontFamily: 'Space Grotesk',
          fontSize: '1.3rem', fontWeight: 800, color: 'white', marginBottom: 12,
        }}>
          {current.title}
        </h2>

        {/* Description */}
        <p style={{
          textAlign: 'center', color: 'var(--text-secondary)',
          fontSize: '0.9rem', lineHeight: 1.7, marginBottom: 18,
        }}>
          {current.description}
        </p>

        {/* Tip */}
        {current.tip && (
          <div style={{
            padding: '10px 14px', borderRadius: 10, marginBottom: 20,
            background: `${current.color}10`, border: `1px solid ${current.color}30`,
            fontSize: '0.8rem', color: 'var(--text-secondary)', lineHeight: 1.5,
            textAlign: 'center',
          }}>
            {current.tip}
          </div>
        )}

        {/* Navigation */}
        <div style={{ display: 'flex', gap: 10, justifyContent: 'center' }}>
          {step > 0 && (
            <button
              onClick={() => setStep(s => s - 1)}
              className="btn-secondary"
              style={{ flex: 1, padding: '11px 20px' }}
            >
              ← Back
            </button>
          )}
          <button
            onClick={isLast ? handleClose : () => setStep(s => s + 1)}
            className="btn-primary"
            style={{
              flex: 2, padding: '12px 20px',
              background: `linear-gradient(135deg, ${current.color}, ${current.color}cc)`,
              boxShadow: `0 4px 20px ${current.color}40`,
            }}
          >
            {isLast ? (
              <>✨ Get Started</>
            ) : (
              <>Next <ArrowRight size={16} /></>
            )}
          </button>
        </div>

        <p style={{ textAlign: 'center', marginTop: 14, fontSize: '0.73rem', color: 'var(--text-muted)', cursor: 'pointer' }}
          onClick={handleClose}>
          Skip walkthrough
        </p>
      </div>
    </>
  );
}
