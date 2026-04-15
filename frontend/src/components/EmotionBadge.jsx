// src/components/EmotionBadge.jsx — Universal Emotion Badge v2
// Supports all 17 emotions with correct color/icon/animation
import React from 'react';
import { motion } from 'framer-motion';
import { resolveEmotion } from '../emotionConfig';

/**
 * EmotionBadge — renders an animated, color-accurate emotion tag
 *
 * Props:
 *   emotion    : string  — emotion key (e.g. "happy", "anxious")
 *   confidence : float   — 0.0–1.0 (optional, shows percentage)
 *   size       : 'xs' | 'sm' | 'md' | 'lg'  (default 'sm')
 *   animate    : bool    — enable entry animation (default true)
 *   showEmoji  : bool    — show emoji (default true)
 *   showLabel  : bool    — show text label (default true)
 *   pulse      : bool    — add pulse ring for "live" detection
 *   className  : string  — extra Tailwind classes
 */
export default function EmotionBadge({
  emotion,
  confidence,
  size = 'sm',
  animate = true,
  showEmoji = true,
  showLabel = true,
  pulse = false,
  className = '',
}) {
  const cfg = resolveEmotion(emotion);

  const sizeStyles = {
    xs: { padding: '2px 8px',  fontSize: '0.65rem', gap: 3, borderRadius: 6 },
    sm: { padding: '4px 10px', fontSize: '0.72rem', gap: 4, borderRadius: 8 },
    md: { padding: '6px 14px', fontSize: '0.82rem', gap: 5, borderRadius: 10 },
    lg: { padding: '8px 18px', fontSize: '0.92rem', gap: 6, borderRadius: 12 },
  };

  const style = sizeStyles[size] || sizeStyles.sm;

  const badge = (
    <span
      className={`relative inline-flex items-center font-bold tracking-wide select-none ${className}`}
      style={{
        gap: style.gap,
        padding: style.padding,
        fontSize: style.fontSize,
        borderRadius: style.borderRadius,
        background: cfg.bg,
        color: cfg.color,
        border: `1px solid ${cfg.border}`,
        letterSpacing: '0.04em',
        transition: 'all 0.2s ease',
        cursor: 'default',
        whiteSpace: 'nowrap',
      }}
      title={cfg.desc}
    >
      {/* Pulse ring for live detection */}
      {pulse && (
        <span
          className="absolute inset-0 rounded-[inherit] animate-ping opacity-30"
          style={{ background: cfg.color }}
        />
      )}

      {showEmoji && (
        <span role="img" aria-label={cfg.label} style={{ lineHeight: 1 }}>
          {cfg.emoji}
        </span>
      )}

      {showLabel && (
        <span style={{ textTransform: 'uppercase' }}>
          {cfg.label}
        </span>
      )}

      {confidence !== undefined && (
        <span style={{ opacity: 0.65, fontWeight: 500 }}>
          · {Math.round(confidence * 100)}%
        </span>
      )}
    </span>
  );

  if (!animate) return badge;

  return (
    <motion.div
      initial={{ scale: 0.75, opacity: 0 }}
      animate={{ scale: 1, opacity: 1 }}
      transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
      style={{ display: 'inline-flex' }}
    >
      {badge}
    </motion.div>
  );
}

// ── Emotion Group Badge (positive / neutral / negative) ────────
export function EmotionGroupBadge({ emotion }) {
  const { group } = resolveEmotion(emotion);
  const configs = {
    positive: { label: 'Positive', color: '#22c55e', bg: 'rgba(34,197,94,0.1)', border: 'rgba(34,197,94,0.3)' },
    neutral:  { label: 'Neutral',  color: '#94a3b8', bg: 'rgba(148,163,184,0.1)', border: 'rgba(148,163,184,0.3)' },
    negative: { label: 'Negative', color: '#ef4444', bg: 'rgba(239,68,68,0.1)', border: 'rgba(239,68,68,0.3)' },
  };
  const g = configs[group] || configs.neutral;
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-semibold"
      style={{ background: g.bg, color: g.color, border: `1px solid ${g.border}` }}>
      {g.label}
    </span>
  );
}

// ── Mini Emotion Dot (for charts / table cells) ────────────────
export function EmotionDot({ emotion, size = 8 }) {
  const { color, emoji } = resolveEmotion(emotion);
  return (
    <span title={emotion} style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
      <span style={{ width: size, height: size, borderRadius: '50%', background: color, display: 'inline-block', flexShrink: 0 }} />
      <span style={{ fontSize: '0.7rem' }}>{emoji}</span>
    </span>
  );
}
