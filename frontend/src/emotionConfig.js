/**
 * emotionConfig.js — Single Source of Truth for Emotion System v2
 * 
 * Extended from 7 core → 17 nuanced emotions
 * Used by: frontend components, backend validation, LLM prompts
 */

// ── Complete Emotion Definitions ───────────────────────────────
export const EMOTIONS = {
  // ── Positive ─────────────────────────────────────────────────
  happy: {
    label:    'Happy',
    emoji:    '😊',
    color:    '#FFD93D',
    bg:       'rgba(255,217,61,0.12)',
    border:   'rgba(255,217,61,0.35)',
    tail:     'emo-happy',
    sentiment: 0.9,
    group:    'positive',
    desc:     'Joyful, cheerful, content',
  },
  excited: {
    label:    'Excited',
    emoji:    '🤩',
    color:    '#00E676',
    bg:       'rgba(0,230,118,0.12)',
    border:   'rgba(0,230,118,0.35)',
    tail:     'emo-excited',
    sentiment: 0.95,
    group:    'positive',
    desc:     'Energetic, enthusiastic, eager',
  },
  calm: {
    label:    'Calm',
    emoji:    '😌',
    color:    '#26A69A',
    bg:       'rgba(38,166,154,0.12)',
    border:   'rgba(38,166,154,0.35)',
    tail:     'emo-calm',
    sentiment: 0.6,
    group:    'positive',
    desc:     'Peaceful, serene, composed',
  },
  relaxed: {
    label:    'Relaxed',
    emoji:    '🧘',
    color:    '#4FC3F7',
    bg:       'rgba(79,195,247,0.12)',
    border:   'rgba(79,195,247,0.35)',
    tail:     'emo-relaxed',
    sentiment: 0.7,
    group:    'positive',
    desc:     'At ease, comfortable, tranquil',
  },
  confident: {
    label:    'Confident',
    emoji:    '😎',
    color:    '#2E7D32',
    bg:       'rgba(46,125,50,0.12)',
    border:   'rgba(46,125,50,0.35)',
    tail:     'emo-confident',
    sentiment: 0.8,
    group:    'positive',
    desc:     'Self-assured, decisive, empowered',
  },
  surprised: {
    label:    'Surprised',
    emoji:    '😲',
    color:    '#FFA726',
    bg:       'rgba(255,167,38,0.12)',
    border:   'rgba(255,167,38,0.35)',
    tail:     'emo-surprised',
    sentiment: 0.3,
    group:    'neutral',
    desc:     'Astonished, startled, unexpected',
  },

  // ── Neutral ───────────────────────────────────────────────────
  neutral: {
    label:    'Neutral',
    emoji:    '🙂',
    color:    '#BDBDBD',
    bg:       'rgba(189,189,189,0.12)',
    border:   'rgba(189,189,189,0.30)',
    tail:     'emo-neutral',
    sentiment: 0.0,
    group:    'neutral',
    desc:     'Balanced, unexpressive, composed',
  },
  bored: {
    label:    'Bored',
    emoji:    '😐',
    color:    '#9E9E9E',
    bg:       'rgba(158,158,158,0.12)',
    border:   'rgba(158,158,158,0.30)',
    tail:     'emo-bored',
    sentiment: -0.2,
    group:    'neutral',
    desc:     'Unengaged, listless, unstimulated',
  },

  // ── Negative — Sadness cluster ────────────────────────────────
  sad: {
    label:    'Sad',
    emoji:    '😢',
    color:    '#5C6BC0',
    bg:       'rgba(92,107,192,0.12)',
    border:   'rgba(92,107,192,0.35)',
    tail:     'emo-sad',
    sentiment: -0.65,
    group:    'negative',
    desc:     'Sorrowful, grieving, melancholic',
  },
  lonely: {
    label:    'Lonely',
    emoji:    '🥺',
    color:    '#3F51B5',
    bg:       'rgba(63,81,181,0.12)',
    border:   'rgba(63,81,181,0.35)',
    tail:     'emo-lonely',
    sentiment: -0.7,
    group:    'negative',
    desc:     'Isolated, disconnected, yearning',
  },

  // ── Negative — Anger cluster ──────────────────────────────────
  angry: {
    label:    'Angry',
    emoji:    '😠',
    color:    '#EF5350',
    bg:       'rgba(239,83,80,0.12)',
    border:   'rgba(239,83,80,0.35)',
    tail:     'emo-angry',
    sentiment: -0.85,
    group:    'negative',
    desc:     'Irritated, furious, hostile',
  },
  frustrated: {
    label:    'Frustrated',
    emoji:    '😤',
    color:    '#F4511E',
    bg:       'rgba(244,81,30,0.12)',
    border:   'rgba(244,81,30,0.35)',
    tail:     'emo-frustrated',
    sentiment: -0.75,
    group:    'negative',
    desc:     'Exasperated, blocked, impatient',
  },
  disgust: {
    label:    'Disgust',
    emoji:    '🤢',
    color:    '#7CB342',
    bg:       'rgba(124,179,66,0.12)',
    border:   'rgba(124,179,66,0.35)',
    tail:     'emo-disgust',
    sentiment: -0.7,
    group:    'negative',
    desc:     'Repulsed, disapproving, averse',
  },

  // ── Negative — Fear/Stress cluster ───────────────────────────
  fearful: {
    label:    'Fearful',
    emoji:    '😨',
    color:    '#7E57C2',
    bg:       'rgba(126,87,194,0.12)',
    border:   'rgba(126,87,194,0.35)',
    tail:     'emo-fearful',
    sentiment: -0.6,
    group:    'negative',
    desc:     'Scared, threatened, insecure',
  },
  anxious: {
    label:    'Anxious',
    emoji:    '😰',
    color:    '#8E24AA',
    bg:       'rgba(142,36,170,0.12)',
    border:   'rgba(142,36,170,0.35)',
    tail:     'emo-anxious',
    sentiment: -0.65,
    group:    'negative',
    desc:     'Worried, nervous, apprehensive',
  },
  stressed: {
    label:    'Stressed',
    emoji:    '😓',
    color:    '#FFB300',
    bg:       'rgba(255,179,0,0.12)',
    border:   'rgba(255,179,0,0.35)',
    tail:     'emo-stressed',
    sentiment: -0.7,
    group:    'negative',
    desc:     'Overwhelmed by pressure, tense',
  },
  overwhelmed: {
    label:    'Overwhelmed',
    emoji:    '🤯',
    color:    '#6A1B9A',
    bg:       'rgba(106,27,154,0.12)',
    border:   'rgba(106,27,154,0.35)',
    tail:     'emo-overwhelmed',
    sentiment: -0.8,
    group:    'negative',
    desc:     'Overloaded, can\'t cope, flooded',
  },
};

// ── Aliases (legacy 7-emotion ML model output) ─────────────────
export const EMOTION_ALIASES = {
  disgusted: 'disgust',
  disgust:   'disgust',
};

// ── Normalise emotion key ───────────────────────────────────────
export function resolveEmotion(raw) {
  if (!raw) return EMOTIONS.neutral;
  const key = raw.toLowerCase();
  return EMOTIONS[EMOTION_ALIASES[key] || key] || EMOTIONS.neutral;
}

// ── All 17 emotion keys for LLM prompts ───────────────────────
export const EMOTION_KEYS = Object.keys(EMOTIONS);

// ── Sentiment map (for wellness score) ────────────────────────
export const EMOTION_SENTIMENT = Object.fromEntries(
  Object.entries(EMOTIONS).map(([k, v]) => [k, v.sentiment])
);

// ── Group helpers ──────────────────────────────────────────────
export const POSITIVE_EMOTIONS = EMOTION_KEYS.filter(k => EMOTIONS[k].group === 'positive');
export const NEGATIVE_EMOTIONS = EMOTION_KEYS.filter(k => EMOTIONS[k].group === 'negative');
export const NEUTRAL_EMOTIONS  = EMOTION_KEYS.filter(k => EMOTIONS[k].group === 'neutral');
