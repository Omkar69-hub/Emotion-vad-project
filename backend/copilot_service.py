"""
copilot_service.py
==================
AI Copilot — Proactive Emotional Intelligence Engine.

Provides:
  • Pattern analysis on recent emotion logs
  • Proactive insights ("You've been feeling stressed lately")
  • Alert detection when negative emotions exceed threshold
  • Weekly / Daily summaries
  • Personalized wellness recommendations
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from collections import Counter
import json

logger = logging.getLogger(__name__)

# ── Thresholds ────────────────────────────────────────────────
NEGATIVE_ALERT_THRESHOLD = 0.70   # 70% negative in last 10 sessions
STRESS_EMOTIONS = {"angry", "fearful", "sad", "disgust", "disgusted"}
POSITIVE_EMOTIONS = {"happy", "surprised"}
NEUTRAL_EMOTIONS = {"neutral"}

# ── Sentiment map ─────────────────────────────────────────────
SENTIMENT_MAP = {
    "happy": 1.0, "surprised": 0.4, "neutral": 0.0,
    "fearful": -0.5, "sad": -0.6, "disgusted": -0.7,
    "disgust": -0.7, "angry": -0.8,
}

# ── Recommendations database ───────────────────────────────────
RECS = {
    "stressed": [
        "🧘 Try a 5-minute box breathing exercise: inhale 4s → hold 4s → exhale 4s → hold 4s.",
        "🚶 A short walk outside can significantly reduce cortisol levels.",
        "📵 Set a 30-minute 'no screens' window before bed tonight.",
        "🎵 Listen to lo-fi or nature sounds — shown to lower anxiety by 65%.",
        "📓 Journal 3 things you're grateful for to shift your mental focus.",
    ],
    "sad": [
        "💙 It's okay to feel sad. Honor your emotions without judgment.",
        "📞 Reach out to a trusted friend or family member today.",
        "☀️ Get 10 minutes of natural sunlight — it boosts serotonin naturally.",
        "🏃 Even light exercise like stretching releases endorphins.",
        "🎨 Try a creative outlet: drawing, cooking, or music — even for 15 minutes.",
    ],
    "angry": [
        "🧊 Splash cold water on your face to activate your dive reflex and calm the nervous system.",
        "⏱️ Use the 10-second rule: count to 10 slowly before responding.",
        "🏋️ Channel the energy into a workout — anger can be powerful fuel for exercise.",
        "📝 Write down what triggered you — separating the event from your reaction helps.",
        "🌬️ Deep diaphragmatic breathing activates your parasympathetic nervous system.",
    ],
    "fearful": [
        "🔑 Name what you fear specifically — vague fears are always more powerful than named ones.",
        "🛡️ List 3 things within your control right now.",
        "🤝 Talk to someone you trust — sharing fear almost always reduces it.",
        "📋 Make a simple action plan — even one small step forward reduces anxiety.",
        "🧘 Progressive muscle relaxation: tense each muscle group for 5s then release.",
    ],
    "positive": [
        "⚡ You're in a great state — use this energy for your most important task today.",
        "💌 Share your positive mood — your energy is contagious to those around you.",
        "📈 This is a great time to tackle something challenging or creative.",
        "🎯 Set an intention for the day while your mindset is strong.",
        "🙏 Note what's contributing to this feeling — you can intentionally recreate it.",
    ],
    "neutral": [
        "🎯 A neutral state is perfect for focused, deep work.",
        "🧩 Try something new today — novelty triggers dopamine and lifts mood.",
        "💭 Take 5 minutes to reflect on what you WANT to feel today.",
    ],
}

MOTIVATIONAL_QUOTES = [
    "\"You don't have to control your thoughts; you just have to stop letting them control you.\" — Dan Millman",
    "\"Out of your vulnerabilities will come your strength.\" — Sigmund Freud",
    "\"Nothing in the universe can stop you from letting go and starting over.\" — Guy Finley",
    "\"The greatest weapon against stress is our ability to choose one thought over another.\" — William James",
    "\"You are allowed to be both a masterpiece and a work in progress simultaneously.\" — Sophia Bush",
    "\"Difficult roads often lead to beautiful destinations.\"",
    "\"Your feelings are valid. Your strength is real. Your growth is happening.\"",
]


# ── Pattern Analysis ───────────────────────────────────────────

def analyze_emotion_patterns(logs: list) -> dict:
    """
    Analyze a list of emotion logs and return pattern metrics.
    Used as input for all copilot functions.
    """
    if not logs:
        return {
            "total": 0, "dominant_emotion": None,
            "negative_ratio": 0.0, "positive_ratio": 0.0,
            "trend": "stable", "avg_sentiment": 0.0,
            "emotion_counts": {}, "streak_emotion": None,
        }

    emotions = [l.get("emotion", "neutral") for l in logs]
    emotion_counts = Counter(emotions)
    dominant = emotion_counts.most_common(1)[0][0]

    negative = sum(1 for e in emotions if e in STRESS_EMOTIONS)
    positive = sum(1 for e in emotions if e in POSITIVE_EMOTIONS)
    total = len(emotions)

    sentiments = [SENTIMENT_MAP.get(e, 0.0) for e in emotions]
    avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0.0

    # Trend: compare first half vs second half of recent logs
    mid = total // 2
    if mid > 0:
        first_half_avg = sum(SENTIMENT_MAP.get(e, 0) for e in emotions[:mid]) / mid
        second_half_avg = sum(SENTIMENT_MAP.get(e, 0) for e in emotions[mid:]) / (total - mid)
        diff = second_half_avg - first_half_avg
        trend = "improving" if diff > 0.1 else "declining" if diff < -0.1 else "stable"
    else:
        trend = "stable"

    # Streak: how many consecutive same emotions at end
    streak_emotion = emotions[0] if emotions else None
    streak_count = 0
    for e in emotions:
        if e == streak_emotion:
            streak_count += 1
        else:
            break

    return {
        "total": total,
        "dominant_emotion": dominant,
        "negative_ratio": round(negative / total, 3),
        "positive_ratio": round(positive / total, 3),
        "trend": trend,
        "avg_sentiment": round(avg_sentiment, 3),
        "emotion_counts": dict(emotion_counts),
        "streak_emotion": streak_emotion if streak_count >= 3 else None,
        "streak_count": streak_count,
    }


# ── Alert Detection ────────────────────────────────────────────

def check_emotion_alert(patterns: dict) -> Optional[dict]:
    """
    Check if the user's emotion patterns trigger an alert.
    Returns an alert dict or None.
    """
    neg = patterns.get("negative_ratio", 0)
    dominant = patterns.get("dominant_emotion", "neutral")
    streak = patterns.get("streak_emotion")
    trend = patterns.get("trend", "stable")

    if neg >= NEGATIVE_ALERT_THRESHOLD:
        return {
            "level": "high",
            "type": "persistent_negative",
            "title": "Emotional Wellbeing Check",
            "message": f"You've been experiencing predominantly negative emotions ({int(neg*100)}% of recent sessions). This is a gentle reminder to prioritize self-care.",
            "action": "View wellness recommendations →",
        }

    if streak and streak in STRESS_EMOTIONS and patterns.get("streak_count", 0) >= 4:
        return {
            "level": "medium",
            "type": "emotion_streak",
            "title": f"Consistent {streak.capitalize()} Detected",
            "message": f"We've noticed you've been feeling {streak} in your last several sessions. You're not alone — let's address this.",
            "action": "Get personalized tips →",
        }

    if trend == "declining" and neg > 0.4:
        return {
            "level": "low",
            "type": "declining_trend",
            "title": "Your mood has been declining",
            "message": "Your recent emotional trend is moving in a challenging direction. Small steps can make a big difference.",
            "action": "See today's recommendations →",
        }

    return None


# ── Proactive Copilot Insight ──────────────────────────────────

def generate_copilot_insight(patterns: dict, user_name: str = "there") -> dict:
    """
    Generate a proactive, personalized insight message for the user.
    """
    import random

    dominant = patterns.get("dominant_emotion", "neutral")
    trend = patterns.get("trend", "stable")
    neg_ratio = patterns.get("negative_ratio", 0)
    pos_ratio = patterns.get("positive_ratio", 0)
    avg_sent = patterns.get("avg_sentiment", 0)
    total = patterns.get("total", 0)

    if total == 0:
        return {
            "greeting": f"Hello, {user_name}! 👋",
            "insight": "Welcome to VoxMind AI! Start analyzing your emotions to receive personalized insights.",
            "recommendations": RECS["neutral"][:2],
            "quote": random.choice(MOTIVATIONAL_QUOTES),
            "alert": None,
        }

    # Determine greeting based on time
    hour = datetime.utcnow().hour + 5  # rough IST adjust
    greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"

    # Build insight message
    if neg_ratio >= 0.6:
        insight = f"Hey {user_name}, I've noticed you've been going through a tough time lately — feeling {dominant} in most of your recent sessions. That takes real courage to face. Let's work through this together."
        rec_key = dominant if dominant in RECS else "stressed"
    elif pos_ratio >= 0.6:
        insight = f"{greet}, {user_name}! 🌟 You've been doing remarkably well — feeling {dominant} in {int(pos_ratio*100)}% of your recent sessions. Keep nurturing what's working for you!"
        rec_key = "positive"
    elif trend == "improving":
        insight = f"{greet}, {user_name}! 📈 Great news — your emotional trend is improving! You're moving in a positive direction. Keep up the momentum."
        rec_key = "positive"
    elif trend == "declining":
        insight = f"{greet}, {user_name}. I've noticed your mood has been trending downward recently. This is perfectly normal — let's explore some strategies to help."
        rec_key = dominant if dominant in RECS else "stressed"
    else:
        insight = f"{greet}, {user_name}! Your emotional state has been fairly balanced lately, with {dominant} being the most common feeling. Steady progress is still progress."
        rec_key = "neutral"

    recs = RECS.get(rec_key, RECS["neutral"])
    selected_recs = random.sample(recs, min(3, len(recs)))

    return {
        "greeting": f"{greet}, {user_name}! 👋",
        "insight": insight,
        "recommendations": selected_recs,
        "quote": random.choice(MOTIVATIONAL_QUOTES),
        "alert": check_emotion_alert(patterns),
        "patterns": {
            "dominant_emotion": dominant,
            "trend": trend,
            "sentiment_score": avg_sent,
            "total_sessions": total,
        },
    }


# ── Weekly / Daily Summary ─────────────────────────────────────

def generate_weekly_summary(logs: list, period: str = "week") -> dict:
    """
    Build a structured weekly or daily summary from emotion logs.
    """
    if not logs:
        return {"period": period, "message": "No data yet for this period.", "stats": {}}

    patterns = analyze_emotion_patterns(logs)
    emotions = [l.get("emotion", "neutral") for l in logs]
    sentiments = [l.get("sentiment_score", SENTIMENT_MAP.get(l.get("emotion", "neutral"), 0)) for l in logs]

    dominant = patterns["dominant_emotion"]
    trend = patterns["trend"]
    avg_sent = patterns["avg_sentiment"]
    total = patterns["total"]

    trend_emoji = {"improving": "📈", "declining": "📉", "stable": "➡️"}.get(trend, "➡️")
    dominant_emoji = {
        "happy": "😊", "sad": "😢", "angry": "😠",
        "fearful": "😨", "neutral": "😐", "surprised": "😲", "disgusted": "🤢",
    }.get(dominant, "🎭")

    summary_text = (
        f"In the past {period}, you had {total} emotional sessions. "
        f"Your dominant emotion was {dominant} {dominant_emoji}, "
        f"and your overall mood trend was {trend} {trend_emoji}. "
        f"Your average sentiment score was {avg_sent:+.2f}."
    )

    return {
        "period": period,
        "total_sessions": total,
        "dominant_emotion": dominant,
        "trend": trend,
        "avg_sentiment": avg_sent,
        "emotion_distribution": patterns["emotion_counts"],
        "positive_ratio": patterns["positive_ratio"],
        "negative_ratio": patterns["negative_ratio"],
        "summary": summary_text,
        "recommendation": RECS.get(dominant if dominant in RECS else "neutral", [])[0],
        "generated_at": datetime.utcnow().isoformat(),
    }
