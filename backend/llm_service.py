"""
llm_service.py  (v3 — Extended Emotion System)
================================================
LLM Intelligence Layer using OpenAI GPT-4o-mini.

v3 enhancements:
  • Extended emotion system: 17 nuanced emotions
  • High-accuracy structured prompt with strict JSON schema
  • Refined ML→extended emotion mapping
  • Better fallback system for all 17 emotions
  • Improved wellness score using extended sentiment map
"""

import os
import json
import hashlib
import logging
import asyncio
from typing import Optional
from functools import lru_cache
from collections import OrderedDict
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# ── Async LRU cache ────────────────────────────────────────────
class AsyncLRUCache:
    """Thread-safe in-memory LRU cache for LLM responses."""
    def __init__(self, max_size: int = 512):
        self._cache: OrderedDict = OrderedDict()
        self._max = max_size

    def _key(self, *args) -> str:
        raw = json.dumps(args, ensure_ascii=False, default=str)
        return hashlib.md5(raw.encode()).hexdigest()

    def get(self, *args):
        k = self._key(*args)
        if k in self._cache:
            self._cache.move_to_end(k)
            return self._cache[k]
        return None

    def set(self, value, *args):
        k = self._key(*args)
        self._cache[k] = value
        self._cache.move_to_end(k)
        if len(self._cache) > self._max:
            self._cache.popitem(last=False)

_llm_cache = AsyncLRUCache(max_size=512)

# ── Extended Emotion System (17 emotions) ─────────────────────
EXTENDED_EMOTIONS = [
    "happy", "excited", "calm", "relaxed", "confident",  # positive
    "surprised",                                           # mixed
    "neutral", "bored",                                    # neutral
    "sad", "lonely",                                       # sadness
    "angry", "frustrated", "disgust",                      # anger
    "fearful", "anxious", "stressed", "overwhelmed",       # fear/stress
]

# Canonical sentiment for wellness computation
EMOTION_SENTIMENT = {
    "happy": 0.9, "excited": 0.95, "calm": 0.6, "relaxed": 0.7, "confident": 0.8,
    "surprised": 0.3,
    "neutral": 0.0, "bored": -0.2,
    "sad": -0.65, "lonely": -0.7,
    "angry": -0.85, "frustrated": -0.75, "disgust": -0.7, "disgusted": -0.7,
    "fearful": -0.6, "anxious": -0.65, "stressed": -0.7, "overwhelmed": -0.8,
}

# ML 7-class → extended emotion mapping (best-fit refinement)
ML_TO_EXTENDED = {
    "happy":     "happy",
    "sad":       "sad",
    "angry":     "angry",
    "fearful":   "anxious",
    "neutral":   "neutral",
    "surprised": "surprised",
    "disgusted": "disgust",
    "disgust":   "disgust",
}

# Fallback descriptions for all 17 emotions
EMOTION_DESCRIPTIONS = {
    "happy":       "The person sounds genuinely joyful, cheerful, and positive.",
    "excited":     "The person is energetic and enthusiastic about something.",
    "calm":        "The person sounds peaceful, serene, and composed.",
    "relaxed":     "The person appears at ease and comfortable.",
    "confident":   "The person sounds self-assured and decisive.",
    "surprised":   "The person sounds astonished or startled by something unexpected.",
    "neutral":     "The person sounds emotionally balanced and unexpressive.",
    "bored":       "The person appears unengaged and listless.",
    "sad":         "The person sounds sorrowful, downcast, or melancholic.",
    "lonely":      "The person sounds isolated and yearning for connection.",
    "angry":       "The person sounds irritated, hostile, or furious.",
    "frustrated":  "The person sounds exasperated and impatient.",
    "disgust":     "The person sounds repulsed or deeply disapproving.",
    "fearful":     "The person sounds scared or threatened.",
    "anxious":     "The person sounds worried, nervous, or apprehensive.",
    "stressed":    "The person sounds overwhelmed by pressure.",
    "overwhelmed": "The person sounds flooded and unable to cope.",
}

# Fallback suggestions
EMOTION_SUGGESTIONS = {
    "happy":       "Keep nurturing what brings you joy. Share it with someone you care about.",
    "excited":     "Channel this energy into action. What meaningful goal can you pursue?",
    "calm":        "You're in a great headspace. Use it for focus or creative work.",
    "relaxed":     "Enjoy this moment of ease. Practice gratitude for it.",
    "confident":   "Trust your instincts. Take on that challenge you've been considering.",
    "surprised":   "Give yourself a moment to process. Is this a good surprise or difficult one?",
    "neutral":     "This is a good state for focused, rational thinking.",
    "bored":       "Seek something stimulating — a new skill, activity, or conversation.",
    "sad":         "It's okay to feel sad. Reach out to someone you trust, or journal your feelings.",
    "lonely":      "Reach out to a friend, join a community, or practice self-compassion.",
    "angry":       "Take a few deep breaths. Exercise or journaling can help release tension.",
    "frustrated":  "Step away briefly. Break the problem into smaller, manageable steps.",
    "disgust":     "Step back from what's triggering this. Identify what's truly bothering you.",
    "fearful":     "Try box breathing (4-4-4-4). Name what you fear to reduce its power.",
    "anxious":     "Ground yourself: name 5 things you see, 4 you hear, 3 you feel.",
    "stressed":    "Prioritize your most critical task and let go of the rest for now.",
    "overwhelmed": "Pause. Take one small, concrete action. You don't need to solve everything now.",
}

TTS_VOICES = ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]


# ── Language detection & translation ──────────────────────────

def detect_language(text: str) -> str:
    try:
        from langdetect import detect
        return detect(text)
    except Exception:
        return "en"


def translate_to_english(text: str, source_lang: str) -> str:
    if source_lang == "en":
        return text
    try:
        from deep_translator import GoogleTranslator
        return GoogleTranslator(source=source_lang, target="en").translate(text) or text
    except Exception as e:
        logger.warning(f"Translation failed ({source_lang}→en): {e}")
        return text


def translate_from_english(text: str, target_lang: str) -> str:
    if target_lang == "en" or not text:
        return text
    try:
        from deep_translator import GoogleTranslator
        return GoogleTranslator(source="en", target=target_lang).translate(text) or text
    except Exception as e:
        logger.warning(f"Translation failed (en→{target_lang}): {e}")
        return text


# ── Fallback analysis (no OpenAI) ─────────────────────────────

def _fallback_analysis(emotion: str, confidence: float) -> dict:
    s = EMOTION_SENTIMENT.get(emotion, 0.0)
    group = "positive" if s > 0.1 else "negative" if s < -0.1 else "neutral"
    return {
        "emotion":        emotion,
        "emotion_refined": emotion,
        "explanation":    EMOTION_DESCRIPTIONS.get(emotion, f"The speaker expresses {emotion}."),
        "mental_state":   f"{group.capitalize()} emotional state detected with {round(confidence * 100)}% confidence.",
        "suggestion":     EMOTION_SUGGESTIONS.get(emotion, "Practice mindfulness and self-compassion."),
        "sentiment_score": s,
        "wellness_note":  f"Emotional state: {emotion.capitalize()}. {EMOTION_SUGGESTIONS.get(emotion, '')}",
    }


def _validate_emotion(raw: str) -> str:
    """Map raw LLM emotion output to our canonical set."""
    key = raw.lower().strip().replace(" ", "_")
    if key in EXTENDED_EMOTIONS:
        return key
    # Aliases
    aliases = {
        "disgusted": "disgust", "fearful": "fearful", "fear": "fearful",
        "anger": "angry", "happiness": "happy", "sadness": "sad",
        "joy": "excited", "worry": "anxious", "stress": "stressed",
        "tension": "stressed", "panic": "overwhelmed", "frustration": "frustrated",
        "boredom": "bored", "loneliness": "lonely", "confidence": "confident",
        "relaxation": "relaxed",
    }
    return aliases.get(key, ML_TO_EXTENDED.get(key, "neutral"))


# ── HIGH-ACCURACY LLM PROMPT ───────────────────────────────────

def _build_analysis_prompt(text: str, base_emotion: Optional[str] = None,
                            confidence: float = 0.0, is_voice: bool = False) -> str:
    base_ctx = ""
    if base_emotion:
        refined = ML_TO_EXTENDED.get(base_emotion, base_emotion)
        base_ctx = f"\n• ML Base Prediction: {base_emotion} → Refine toward: {refined} ({confidence*100:.0f}% confidence)"
    input_label = "Voice transcription" if is_voice else "User text"

    return f"""You are a highly accurate emotional intelligence AI trained to detect nuanced human emotions.

You are given:
1. {input_label}: "{text}"{base_ctx}

Your task:
• Classify into EXACTLY ONE emotion from this list:
  [happy, excited, calm, relaxed, confident, surprised, neutral, bored, sad, lonely, angry, frustrated, disgust, fearful, anxious, stressed, overwhelmed]
• Refine the base emotion into the most specific possible emotional state
• Analyze tone, word choice, context, and emotional intensity

Return STRICT JSON (no extra text, no markdown):
{{
  "emotion": "<one of the 17 above>",
  "emotion_refined": "<same or more nuanced — e.g. prefer 'anxious' over 'fearful'>",
  "confidence": <float 0.0–1.0>,
  "all_probs": {{{", ".join(f'"{e}": <f>' for e in EXTENDED_EMOTIONS)}}},
  "explanation": "<2-3 sentence empathetic reasoning using tone, words, speech cues>",
  "mental_state": "<1 sentence: psychological/cognitive interpretation>",
  "suggestion": "<1-2 actionable, non-medical supportive tips tailored to this emotion>",
  "sentiment_score": <float -1.0 to 1.0>,
  "wellness_note": "<warm, specific encouragement for this exact emotion>"
}}

Rules:
• emotion field MUST be one of the 17 listed above — no exceptions
• all_probs must sum to ~1.0 across all 17 keys
• Be concise but precise — avoid generic filler
• Prefer specific over generic (anxious > fearful, frustrated > angry)
• Use emotional cues: repeated words, punctuation, tone words, context"""


async def _call_llm_analysis(prompt: str) -> dict:
    """Core LLM call with structured JSON output."""
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an expert emotional intelligence analyst. Always respond with valid JSON only."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=600,
        temperature=0.55,
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content.strip())


# ── Voice emotion analysis ─────────────────────────────────────

async def analyze_emotion_with_llm(emotion: str, confidence: float, transcription: str = "") -> dict:
    """Generate intelligent analysis of ML-detected voice emotion. Cached."""
    cached = _llm_cache.get("voice_v3", emotion, round(confidence, 2), transcription[:80])
    if cached:
        return cached

    if not client:
        return _fallback_analysis(ML_TO_EXTENDED.get(emotion, emotion), confidence)

    try:
        text_ctx = transcription if transcription else f"[voice detected: {emotion}]"
        prompt = _build_analysis_prompt(
            text=text_ctx,
            base_emotion=emotion,
            confidence=confidence,
            is_voice=True,
        )
        raw = await _call_llm_analysis(prompt)

        # Validate and clean
        validated_emotion = _validate_emotion(raw.get("emotion", emotion))
        result = {
            "emotion":         validated_emotion,
            "emotion_refined": _validate_emotion(raw.get("emotion_refined", validated_emotion)),
            "confidence":      float(raw.get("confidence", confidence)),
            "all_probs":       {k: float(raw.get("all_probs", {}).get(k, 0.0)) for k in EXTENDED_EMOTIONS},
            "explanation":     raw.get("explanation", EMOTION_DESCRIPTIONS.get(validated_emotion, "")),
            "mental_state":    raw.get("mental_state", "Emotional state assessed."),
            "suggestion":      raw.get("suggestion", EMOTION_SUGGESTIONS.get(validated_emotion, "")),
            "sentiment_score": float(raw.get("sentiment_score", EMOTION_SENTIMENT.get(validated_emotion, 0.0))),
            "wellness_note":   raw.get("wellness_note", ""),
        }
        _llm_cache.set(result, "voice_v3", emotion, round(confidence, 2), transcription[:80])
        return result

    except Exception as e:
        logger.error(f"Voice LLM analysis failed: {e}")
        return _fallback_analysis(ML_TO_EXTENDED.get(emotion, emotion), confidence)


# ── Text emotion detection ─────────────────────────────────────

async def analyze_text_emotion(text: str) -> dict:
    """Detect extended emotion from raw text. Multilingual-aware. Cached."""
    lang = detect_language(text)
    text_en = translate_to_english(text, lang) if lang != "en" else text

    cached = _llm_cache.get("text_v3", text_en[:120])
    if cached:
        if lang != "en":
            r = dict(cached)
            for field in ("explanation", "suggestion", "wellness_note"):
                if r.get(field):
                    r[field] = translate_from_english(r[field], lang)
            return r
        return cached

    if not client:
        # Keyword-based fallback for all 17 emotions
        t = text_en.lower()
        keyword_map = [
            ("overwhelmed", ["overwhelmed", "can't cope", "too much", "drowning in"]),
            ("stressed",    ["stressed", "pressure", "deadline", "burnout"]),
            ("anxious",     ["anxious", "anxiety", "worried", "nervous", "what if"]),
            ("frustrated",  ["frustrated", "ugh", "irritated", "stuck", "keeps failing"]),
            ("excited",     ["excited", "amazing", "can't wait", "awesome", "thrilled"]),
            ("calm",        ["calm", "peaceful", "serene", "at peace"]),
            ("lonely",      ["lonely", "alone", "no one", "isolated", "nobody"]),
            ("confident",   ["confident", "ready", "capable", "I can do"]),
            ("happy",       ["great", "love", "wonderful", "happy", "joy"]),
            ("sad",         ["sad", "cry", "depressed", "miserable", "heartbroken"]),
            ("angry",       ["angry", "hate", "furious", "rage", "mad"]),
            ("fearful",     ["scared", "afraid", "terrified", "fear"]),
        ]
        emotion = "neutral"
        for emo, words in keyword_map:
            if any(w in t for w in words):
                emotion = emo
                break
        result = {
            "emotion": emotion, "emotion_refined": emotion, "confidence": 0.7,
            "all_probs": {e: (0.6 if e == emotion else 0.03) for e in EXTENDED_EMOTIONS},
            "detected_language": lang,
            **_fallback_analysis(emotion, 0.7),
        }
        return result

    try:
        prompt = _build_analysis_prompt(text=text_en, is_voice=False)
        raw = await _call_llm_analysis(prompt)

        validated_emotion = _validate_emotion(raw.get("emotion", "neutral"))
        result = {
            "emotion":         validated_emotion,
            "emotion_refined": _validate_emotion(raw.get("emotion_refined", validated_emotion)),
            "confidence":      float(raw.get("confidence", 0.75)),
            "all_probs":       {k: float(raw.get("all_probs", {}).get(k, 0.0)) for k in EXTENDED_EMOTIONS},
            "explanation":     raw.get("explanation", ""),
            "mental_state":    raw.get("mental_state", ""),
            "suggestion":      raw.get("suggestion", EMOTION_SUGGESTIONS.get(validated_emotion, "")),
            "sentiment_score": float(raw.get("sentiment_score", EMOTION_SENTIMENT.get(validated_emotion, 0.0))),
            "wellness_note":   raw.get("wellness_note", ""),
            "detected_language": lang,
        }
        _llm_cache.set(result, "text_v3", text_en[:120])

        if lang != "en":
            result = dict(result)
            for field in ("explanation", "suggestion", "wellness_note"):
                if result.get(field):
                    result[field] = translate_from_english(result[field], lang)

        return result

    except Exception as e:
        logger.error(f"Text LLM analysis failed: {e}")
        return {"emotion": "neutral", "emotion_refined": "neutral", "confidence": 0.5,
                "all_probs": {e: 1/17 for e in EXTENDED_EMOTIONS},
                "explanation": "Analysis unavailable.", "mental_state": "Unknown",
                "suggestion": "Please try again.", "sentiment_score": 0.0,
                "wellness_note": "", "detected_language": lang}


# ── Emotion-aware chat ─────────────────────────────────────────

async def generate_chat_response(
    emotion: str, confidence: float, user_message: str,
    conversation_history: list, input_type: str = "text"
) -> str:
    """Generate empathetic emotion-aware chatbot response."""
    refined = ML_TO_EXTENDED.get(emotion, emotion)

    if not client:
        fallbacks = {
            "happy":       "Your positive energy is wonderful! What's making you feel this way?",
            "excited":     "That excitement is contagious! Tell me more about what's got you energized.",
            "calm":        "You sound really centered right now. What's helping you stay grounded?",
            "relaxed":     "It's great that you're feeling at ease. How can I support you today?",
            "confident":   "Your confidence comes through clearly. Ready to tackle something big?",
            "sad":         "I hear you — it's okay to feel sad. Your feelings are completely valid. I'm here.",
            "lonely":      "Loneliness is real and it hurts. You're not alone right now — I'm listening.",
            "angry":       "I understand you're feeling frustrated. Let's work through this together.",
            "frustrated":  "Being stuck is genuinely frustrating. Let's break it down step by step.",
            "fearful":     "It's okay to feel scared. Take a breath — you're safe here.",
            "anxious":     "Anxiety can feel overwhelming. Let's slow down and take this one step at a time.",
            "stressed":    "You sound like you have a lot on your plate. What's the heaviest thing right now?",
            "overwhelmed": "Everything feeling like too much is exhausting. What's one small thing we can focus on?",
            "neutral":     "I'm here and listening. What would you like to explore?",
            "bored":       "Sounds like you need some stimulation! What usually energizes you?",
            "disgust":     "Something's really bothering you. I'm here to listen without judgment.",
            "surprised":   "Something unexpected happened! Tell me more — was it good or difficult?",
            "confident":   "Your confidence comes through clearly. What are you ready to take on?",
        }
        return fallbacks.get(refined, "I'm here to help. How are you feeling?")

    try:
        system_prompt = f"""You are an emotionally intelligent AI wellness assistant.

Emotional context: User is feeling {refined} ({confidence*100:.0f}% confidence) — detected via {input_type}.
Emotional group: {('positive' if EMOTION_SENTIMENT.get(refined, 0) > 0 else 'negative' if EMOTION_SENTIMENT.get(refined, 0) < 0 else 'neutral')}

Your response guidelines:
• Acknowledge the emotion naturally — don't over-repeat the emotion name
• Match your tone to the emotional context (gentle for sad/anxious, energetic for happy/excited)
• Be supportive, non-judgmental, and conversational — like talking to a caring friend
• Ask one thoughtful follow-up question when appropriate
• Keep responses to 2-4 sentences max
• Never give medical advice or diagnosis
• Use warm, human language — not clinical or robotic
• For negative emotions: validate first, then gently support"""

        messages = [{"role": "system", "content": system_prompt}]
        for msg in conversation_history[-10:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=220,
            temperature=0.82,
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.error(f"Chat response failed: {e}")
        return "I'm here to listen and support you. Could you tell me more about how you're feeling?"


# ── Whisper Transcription ──────────────────────────────────────

async def transcribe_audio(file_path: str) -> Optional[str]:
    """Transcribe audio using OpenAI Whisper-1."""
    if not client:
        return None
    try:
        with open(file_path, "rb") as f:
            response = await client.audio.transcriptions.create(
                model="whisper-1", file=f, language="en",
            )
        return response.text
    except Exception as e:
        logger.warning(f"Whisper transcription failed: {e}")
        return None


# ── Text-to-Speech ─────────────────────────────────────────────

async def text_to_speech(text: str, voice: str = "nova") -> Optional[bytes]:
    """Convert text to speech using OpenAI TTS API."""
    if not client:
        return None
    voice = voice if voice in TTS_VOICES else "nova"
    try:
        response = await client.audio.speech.create(
            model="tts-1", voice=voice, input=text[:4096], response_format="mp3",
        )
        return response.content
    except Exception as e:
        logger.error(f"TTS generation failed: {e}")
        return None


# ── Wellness Score ─────────────────────────────────────────────

def compute_wellness_score(emotion_history: list) -> float:
    """Compute 0-100 wellness score from recent emotion history (extended emotions)."""
    if not emotion_history:
        return 50.0
    sentiments = [
        EMOTION_SENTIMENT.get(
            log.get("emotion_refined") or log.get("emotion", "neutral"),
            0.0
        )
        for log in emotion_history
    ]
    avg = sum(sentiments) / len(sentiments)
    return round((avg + 1) / 2 * 100, 1)
