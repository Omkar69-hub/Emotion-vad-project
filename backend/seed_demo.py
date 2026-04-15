"""
seed_demo.py
============
Demo data seeder for VoxMind AI.

Creates a demo user account and seeds realistic emotion logs
so the dashboard, copilot, and history pages look populated
on first launch — perfect for presentations and demos.

Usage:
  cd backend
  python seed_demo.py

Options:
  --reset    Delete existing demo data before seeding
  --days N   Number of days of history to generate (default: 30)
"""

import asyncio
import argparse
import sys
import os
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from database import connect_to_mongo, close_mongo_connection, get_users_collection, get_logs_collection
from auth import hash_password

# ── Demo account ───────────────────────────────────────────────
DEMO_EMAIL    = "demo@voxmind.ai"
DEMO_PASSWORD = "Demo@12345"
DEMO_NAME     = "Alex (Demo)"

# ── Realistic emotion progression patterns ─────────────────────
# Simulates a realistic user going through a week of varied moods
EMOTION_SEQUENCES = [
    # Monday — stressed at work
    ["angry", "fearful", "fearful", "neutral"],
    # Tuesday — slightly better
    ["fearful", "neutral", "neutral", "neutral"],
    # Wednesday — improving
    ["neutral", "neutral", "happy", "surprised"],
    # Thursday — positive momentum
    ["happy", "happy", "neutral", "surprised"],
    # Friday — peak positivity
    ["happy", "surprised", "happy", "happy"],
    # Saturday — relaxed
    ["neutral", "happy", "neutral", "happy"],
    # Sunday — mild anxiety about the week
    ["neutral", "fearful", "neutral", "sad"],
]

SAMPLE_TEXTS = {
    "happy":     ["I just got great feedback from my professor!", "Finished my project and it looks amazing!", "Had a wonderful conversation today.", "Everything is going really well!", "I feel energetic and motivated today!"],
    "sad":       ["I'm feeling a bit lonely today.", "I missed spending time with my family.", "Things didn't go as planned.", "I feel like I'm falling behind.", "I just feel a bit low today."],
    "angry":     ["The internet keeps cutting out during my video call!", "I can't believe they changed the deadline without notice.", "I wasted two hours on a bug that was just a typo.", "The lab computers are so slow it's infuriating.", "Why does this keep happening?"],
    "fearful":   ["I have a big presentation tomorrow and I'm really nervous.", "I'm worried about the exam results.", "I keep overthinking everything and it's exhausting.", "I feel like I'm not prepared enough.", "What if I fail my final year project?"],
    "neutral":   ["Just had lunch. Back to coding.", "Reviewing my notes for tomorrow's session.", "All good. Nothing special today.", "Working on the ML pipeline features.", "Going through documentation."],
    "surprised": ["I just found out I got selected for the hackathon!", "My model accuracy jumped to 94% out of nowhere!", "My friend surprised me with a visit!", "I didn't expect the LLM response to be that accurate!", "Wow, the results came back faster than expected."],
    "disgusted": ["The code review feedback was harsh and unfair.", "I hate inconsistent APIs with no documentation.", "The food at the canteen was terrible today.", "That meeting could have been an email."],
}

SAMPLE_VOICE_FILENAMES = [
    "morning_checkin.wav", "afternoon_voice.wav", "stress_rant.wav",
    "progress_update.wav", "evening_reflection.wav", "quick_note.wav",
]

SENTIMENT_MAP = {
    "happy": 0.85, "surprised": 0.4, "neutral": 0.05,
    "fearful": -0.45, "sad": -0.55, "disgusted": -0.68, "angry": -0.75,
}

LLM_EXPLANATIONS = {
    "happy":     "The speaker conveys a strong sense of joy and enthusiasm. This positive emotional state is reflected in pitch elevation and energetic vocal patterns.",
    "sad":       "A sense of low affect and reduced energy is detected. The speaker may be experiencing mild melancholy or emotional fatigue.",
    "angry":     "Elevated vocal tension and stress markers suggest frustration or anger. The speaker appears to be experiencing significant irritation.",
    "fearful":   "Anxiety and apprehension are evident. The speaker is likely experiencing worry about future events or outcomes.",
    "neutral":   "The speaker is in a composed, balanced emotional state — ideal for focused thinking and productivity.",
    "surprised":  "A sudden positive shift in emotional tone is detected. The speaker appears pleasantly caught off guard.",
    "disgusted":  "Strong disapproval or revulsion is evident. The speaker has encountered something they find deeply unsatisfactory.",
}

SUGGESTIONS = {
    "happy":     "Use this positive energy to tackle your most challenging task today. Your motivation is high — make the most of it!",
    "sad":       "Being kind to yourself matters. Consider calling a friend or stepping outside for 10 minutes of fresh air.",
    "angry":     "Try the 10-second pause before responding to the source of frustration. Physical activity can help release emotional tension.",
    "fearful":   "Ground yourself with box breathing: 4 counts in, hold 4, out 4, hold 4. Write down specifically what worries you to make it feel more manageable.",
    "neutral":   "A calm state is excellent for deep, focused work. Consider using this time for your most cognitively demanding tasks.",
    "surprised": "Celebrate this positive moment! Positive surprises are worth noting in your emotional journal.",
    "disgusted":  "Step back from the trigger, and ask: is this within my control to change? If not, practice acceptance; if yes, make a specific plan.",
}


async def seed():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Delete existing demo data first")
    parser.add_argument("--days", type=int, default=30, help="Days of history to create")
    args = parser.parse_args()

    print("🌱 Connecting to MongoDB...")
    await connect_to_mongo()

    users = get_users_collection()
    logs  = get_logs_collection()

    if users is None or logs is None:
        print("❌ Database not connected. Check MONGO_URI in .env")
        return

    # ── Reset ─────────────────────────────────────────────────
    if args.reset:
        existing = await users.find_one({"email": DEMO_EMAIL})
        if existing:
            await logs.delete_many({"user_id": existing["_id"]})
            await users.delete_one({"_id": existing["_id"]})
            print(f"🗑️  Cleared existing demo data for {DEMO_EMAIL}")

    # ── Create or find demo user ───────────────────────────────
    existing = await users.find_one({"email": DEMO_EMAIL})
    if existing:
        demo_user_id = existing["_id"]
        print(f"✅ Demo user already exists: {DEMO_EMAIL} (id: {demo_user_id})")
    else:
        demo_user_id = str(uuid.uuid4())
        await users.insert_one({
            "_id": demo_user_id,
            "email": DEMO_EMAIL,
            "name": DEMO_NAME,
            "password_hash": hash_password(DEMO_PASSWORD),
            "created_at": datetime.utcnow() - timedelta(days=args.days),
            "preferences": {"theme": "dark", "voice": "nova", "language": "en"},
        })
        print(f"✅ Created demo user: {DEMO_EMAIL} / {DEMO_PASSWORD}")

    # ── Seed emotion logs ──────────────────────────────────────
    log_entries = []
    now = datetime.utcnow()

    # Generate logs across the past N days
    sessions_per_day = 3
    total_logs = 0

    for day_offset in range(args.days, 0, -1):
        day_ts = now - timedelta(days=day_offset)
        week_idx = (args.days - day_offset) % 7
        day_emotions = EMOTION_SEQUENCES[week_idx]

        for session_idx in range(sessions_per_day):
            # Vary time throughout the day
            hour = [9, 13, 20][session_idx % 3]
            ts = day_ts.replace(hour=hour, minute=random.randint(0, 59), second=0, microsecond=0)

            emotion = day_emotions[session_idx % len(day_emotions)]
            confidence = round(random.uniform(0.65, 0.96), 3)
            input_type = random.choice(["text", "text", "voice"])  # 2:1 ratio

            if input_type == "text":
                texts = SAMPLE_TEXTS.get(emotion, SAMPLE_TEXTS["neutral"])
                content = random.choice(texts)
                filename = None
            else:
                content = f"Voice note — {emotion} detected"
                filename = random.choice(SAMPLE_VOICE_FILENAMES)

            # Build realistic probability distribution (softmax-like)
            all_probs = {e: round(random.uniform(0.01, 0.15), 3) for e in SENTIMENT_MAP}
            all_probs[emotion] = confidence
            total_prob = sum(all_probs.values())
            all_probs = {e: round(v / total_prob, 3) for e, v in all_probs.items()}

            log_entry = {
                "_id": str(uuid.uuid4()),
                "user_id": demo_user_id,
                "input_type": input_type,
                "filename": filename,
                "input_content": content,
                "emotion": emotion,
                "confidence": confidence,
                "all_probs": all_probs,
                "explanation": LLM_EXPLANATIONS.get(emotion, "Emotion detected from input."),
                "mental_state": f"{'Positive' if SENTIMENT_MAP.get(emotion, 0) > 0 else 'Negative' if SENTIMENT_MAP.get(emotion, 0) < 0 else 'Neutral'} emotional state with {confidence*100:.0f}% detection confidence.",
                "suggestion": SUGGESTIONS.get(emotion, "Practice mindfulness."),
                "sentiment_score": round(SENTIMENT_MAP.get(emotion, 0) + random.uniform(-0.1, 0.1), 3),
                "detected_language": "en",
                "timestamp": ts,
            }
            log_entries.append(log_entry)
            total_logs += 1

    # Batch insert
    if log_entries:
        await logs.insert_many(log_entries)
        print(f"📊 Seeded {total_logs} emotion logs over {args.days} days")

    # ── Summary ───────────────────────────────────────────────
    print("\n" + "═" * 55)
    print("✨ Demo data seeded successfully!")
    print("═" * 55)
    print(f"  📧 Email:    {DEMO_EMAIL}")
    print(f"  🔑 Password: {DEMO_PASSWORD}")
    print(f"  📊 Logs:     {total_logs} entries")
    print(f"  📅 Period:   Last {args.days} days")
    print("═" * 55)
    print("  Start the backend: uvicorn main:app --reload")
    print("  Login at:          http://localhost:5173/auth")
    print("═" * 55)

    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(seed())
