"""
main.py  (v2 — Enhanced SaaS Backend)
======================================
FastAPI application — Production-Ready SaaS Backend.

API Endpoints:
  POST /api/auth/signup        — Create new user account
  POST /api/auth/login         — Authenticate and get JWT token
  GET  /api/auth/me            — Get current user profile
  POST /api/predict            — Voice emotion analysis (WAV file upload)
  POST /api/text-predict       — Text emotion analysis (multilingual)
  POST /api/chat               — Emotion-aware AI chatbot
  GET  /api/history            — Emotion log history (paginated)
  GET  /api/dashboard          — Analytics and trend data
  GET  /api/copilot            — AI Copilot: proactive insights + recommendations
  GET  /api/insights           — Weekly/Daily emotion summary
  GET  /api/profile            — User profile with emotion stats
  POST /api/tts                — Text-to-Speech audio generation
  GET  /api/report/export      — Download PDF emotion report
  GET  /api/health             — Health check
  WS   /ws/realtime            — Real-time WebSocket emotion detection
"""

from fastapi import (
    FastAPI, UploadFile, File, BackgroundTasks,
    HTTPException, Depends, status, WebSocket, WebSocketDisconnect, Request, Query
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, StreamingResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Optional, List
import tempfile, os, uuid, logging, time, asyncio, io

from database import (
    connect_to_mongo, close_mongo_connection, get_db,
    get_users_collection, get_logs_collection, get_sessions_collection,
    get_login_logs_collection,
)
from models import (
    UserSignup, UserLogin, TokenResponse,
    EmotionLogResponse, TextPredictRequest, DashboardResponse
)
from auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, get_optional_user,
    record_login, ensure_demo_user,
)
from prediction_service import predict_audio_file
from llm_service import (
    analyze_emotion_with_llm, analyze_text_emotion,
    generate_chat_response, transcribe_audio,
    compute_wellness_score, text_to_speech,
    EMOTION_SENTIMENT
)
from copilot_service import (
    analyze_emotion_patterns, generate_copilot_insight,
    generate_weekly_summary, check_emotion_alert
)
from report_service import generate_emotion_report
from middleware import (
    RequestIDMiddleware, RequestLoggingMiddleware, get_analytics_summary
)

# ── Logging ───────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────
app = FastAPI(
    title="Multimodal Emotion-Aware AI Assistant",
    description="Production-ready SaaS: voice & text emotion analysis with LLM, Whisper, TTS, multilingual support.",
    version="3.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ── Security Headers Middleware ───────────────────────────────
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
        return response

# ── CORS ─────────────────────────────────────────────────────
# Dev: allow all | Production: restrict to frontend domain
_ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
_FRONTEND_URL = os.getenv("FRONTEND_URL", "")

if _ENVIRONMENT == "production" and _FRONTEND_URL:
    _cors_origins = [_FRONTEND_URL, _FRONTEND_URL.rstrip("/")]
    logger.info(f"CORS restricted to: {_cors_origins}")
else:
    _cors_origins = ["*"]
    logger.info("CORS: open (development mode)")

app.add_middleware(RequestIDMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_ENVIRONMENT != "production" or bool(_FRONTEND_URL),
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# ── Rate Limiter ──────────────────────────────────────────────
_rate_store: dict = defaultdict(list)
RATE_LIMIT = 60          # requests
RATE_WINDOW = 60         # seconds

def check_rate_limit(client_ip: str, limit: int = RATE_LIMIT):
    now = time.time()
    window_start = now - RATE_WINDOW
    _rate_store[client_ip] = [t for t in _rate_store[client_ip] if t > window_start]
    if len(_rate_store[client_ip]) >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before making more requests."
        )
    _rate_store[client_ip].append(now)

# ── Input Sanitizer ───────────────────────────────────────────
def sanitize_text(text: str, max_len: int = 5000) -> str:
    """Basic input sanitization — raises 400 for empty/whitespace input."""
    if not isinstance(text, str):
        raise HTTPException(status_code=400, detail="Invalid text input.")
    text = text.strip()[:max_len]
    # Remove null bytes
    text = text.replace('\x00', '')
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty.")
    return text

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app_):
    await connect_to_mongo()
    # Seed demo user on startup (non-fatal)
    try:
        await ensure_demo_user(get_users_collection())
    except Exception as e:
        logger.warning(f"Demo user seeding skipped: {e}")
    logger.info("🚀 VoxMind AI API v3.0 started")
    yield
    await close_mongo_connection()


# Re-create app with lifespan (must be at module level for TestClient)
# Note: FastAPI lifespan replaces deprecated on_event handlers

# ── Health ────────────────────────────────────────────────────
@app.get("/api/health", tags=["System"])
async def health_check():
    db = get_db()
    return {
        "status": "healthy",
        "database": "connected" if db is not None else "disconnected",
        "version": "3.0.0",
        "features": ["voice", "text", "chat", "tts", "multilingual", "pdf-export", "copilot"],
        "timestamp": datetime.utcnow().isoformat(),
    }

# ── Analytics ─────────────────────────────────────────────────
@app.get("/api/analytics", tags=["System"])
async def get_analytics():
    """Real-time API usage analytics (endpoint hits, response times, error rates)."""
    return get_analytics_summary()

# ── Auth ──────────────────────────────────────────────────────
@app.post("/api/auth/signup", response_model=TokenResponse, status_code=201, tags=["Auth"])
async def signup(payload: UserSignup, request: Request):
    check_rate_limit(request.client.host, limit=10)
    users = get_users_collection()

    if users is not None:
        if await users.find_one({"email": payload.email.lower()}):
            raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user_doc = {
        "_id":          str(uuid.uuid4()),
        "email":        payload.email.lower(),
        "name":         payload.name or payload.email.split("@")[0],
        "password_hash": hash_password(payload.password),
        "created_at":   datetime.utcnow(),
        "last_login_at": datetime.utcnow(),  # first login = signup time
        "login_count":  1,
        "preferences":  {"theme": "dark", "voice": "nova", "language": "en"},
    }

    if users is not None:
        await users.insert_one(user_doc)
        logger.info(f"New user registered: {user_doc['email']}")

    token = create_access_token({
        "sub":   user_doc["_id"],
        "email": user_doc["email"],
        "name":  user_doc["name"],
    })
    return TokenResponse(
        access_token=token,
        user_id=user_doc["_id"],
        email=user_doc["email"],
        name=user_doc["name"],
    )


@app.post("/api/auth/login", response_model=TokenResponse, tags=["Auth"])
async def login(payload: UserLogin, request: Request):
    check_rate_limit(request.client.host, limit=20)
    users = get_users_collection()

    # DB unavailable
    if users is None:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable. Please try again in a moment."
        )

    # Look up user by email
    user = await users.find_one({"email": payload.email.lower()})
    if not user:
        raise HTTPException(
            status_code=404,
            detail="No account found with this email address."
        )

    # Verify password
    if not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=401,
            detail="Incorrect password. Please try again."
        )

    # Track login (non-blocking — errors are logged but don't break login)
    ip  = request.client.host if request.client else "unknown"
    ua  = request.headers.get("user-agent", "")
    await record_login(users, get_login_logs_collection(), user["_id"], ip, ua)

    token = create_access_token({
        "sub":   user["_id"],
        "email": user["email"],
        "name":  user.get("name", ""),
    })
    logger.info(f"Login OK: {user['email']} from {ip}")
    return TokenResponse(
        access_token=token,
        user_id=user["_id"],
        email=user["email"],
        name=user.get("name"),
    )


@app.get("/api/auth/me", tags=["Auth"])
async def get_me(current_user: dict = Depends(get_current_user)):
    """Return the current authenticated user's full profile from DB."""
    users = get_users_collection()
    if users is not None:
        user = await users.find_one({"_id": current_user["user_id"]})
        if user:
            return {
                "user_id":      user["_id"],
                "email":        user["email"],
                "name":         user.get("name"),
                "created_at":   user["created_at"].isoformat(),
                "last_login_at": user.get("last_login_at", ""),
                "login_count":  user.get("login_count", 0),
                "preferences":  user.get("preferences", {}),
                "is_demo":      user.get("is_demo", False),
            }
    # Fallback: return token payload if DB is unreachable
    return {
        "user_id": current_user["user_id"],
        "email":   current_user["email"],
        "name":    current_user.get("name"),
    }

# ── Voice Prediction ──────────────────────────────────────────
@app.post("/api/predict", response_model=EmotionLogResponse, tags=["Emotion Analysis"])
async def predict_voice(
    file: UploadFile = File(...),
    request: Request = None,
    background_tasks: BackgroundTasks = None,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    if request:
        check_rate_limit(request.client.host)
    if not file.filename.endswith(".wav"):
        raise HTTPException(status_code=400, detail="Only .wav files are supported")

    fd, temp_path = tempfile.mkstemp(suffix=".wav")
    try:
        with os.fdopen(fd, "wb") as f:
            content = await file.read()
            if len(content) > 15 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="File too large. Max 15MB.")
            f.write(content)

        # Run Whisper + ML prediction concurrently
        transcription_task = asyncio.create_task(transcribe_audio(temp_path))

        try:
            pred_result = predict_audio_file(temp_path)
        except RuntimeError as e:
            raise HTTPException(status_code=503, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"ML Prediction failed: {e}")

        emotion = pred_result["emotion"]
        confidence = pred_result["confidence"]
        all_probs = pred_result.get("all_probs", {})
        transcription = await transcription_task

        llm_insights = await analyze_emotion_with_llm(emotion, confidence, transcription or "")

        log_entry = {
            "_id": str(uuid.uuid4()),
            "user_id": current_user["user_id"] if current_user else None,
            "input_type": "voice",
            "filename": file.filename,
            "input_content": transcription,
            "emotion": emotion,
            "confidence": confidence,
            "all_probs": all_probs,
            "explanation": llm_insights["explanation"],
            "mental_state": llm_insights["mental_state"],
            "suggestion": llm_insights["suggestion"],
            "sentiment_score": llm_insights.get("sentiment_score", 0.0),
            "timestamp": datetime.utcnow(),
        }

        logs = get_logs_collection()
        if logs is not None:
            await logs.insert_one(log_entry)

        return log_entry

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

# ── Text Prediction ───────────────────────────────────────────
@app.post("/api/text-predict", response_model=EmotionLogResponse, tags=["Emotion Analysis"])
async def predict_text(
    payload: TextPredictRequest,
    request: Request = None,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    if request:
        check_rate_limit(request.client.host)

    text = sanitize_text(payload.text)
    result = await analyze_text_emotion(text)

    log_entry = {
        "_id": str(uuid.uuid4()),
        "user_id": current_user["user_id"] if current_user else None,
        "input_type": "text",
        "filename": None,
        "input_content": text[:500],
        "emotion": result["emotion"],
        "confidence": result["confidence"],
        "all_probs": result.get("all_probs", {}),
        "explanation": result["explanation"],
        "mental_state": result["mental_state"],
        "suggestion": result["suggestion"],
        "sentiment_score": result.get("sentiment_score", 0.0),
        "detected_language": result.get("detected_language", "en"),
        "timestamp": datetime.utcnow(),
    }

    logs = get_logs_collection()
    if logs is not None:
        await logs.insert_one(log_entry)

    return log_entry

# ── AI Chat ───────────────────────────────────────────────────
@app.post("/api/chat", tags=["Chat"])
async def chat_with_ai(
    payload: dict,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    message = sanitize_text(payload.get("message", ""), max_len=1000)
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    emotion = payload.get("emotion", "neutral")
    confidence = float(payload.get("confidence", 0.5))
    history = payload.get("conversation_history", [])
    input_type = payload.get("input_type", "text")

    response = await generate_chat_response(
        emotion=emotion, confidence=confidence,
        user_message=message, conversation_history=history, input_type=input_type,
    )

    if current_user:
        sessions = get_sessions_collection()
        if sessions:
            await sessions.update_one(
                {"user_id": current_user["user_id"]},
                {
                    "$push": {
                        "messages": {
                            "$each": [
                                {"role": "user", "content": message, "emotion": emotion, "timestamp": datetime.utcnow()},
                                {"role": "assistant", "content": response, "timestamp": datetime.utcnow()},
                            ]
                        }
                    },
                    "$set": {"updated_at": datetime.utcnow(), "user_id": current_user["user_id"]},
                },
                upsert=True,
            )

    return {"response": response, "emotion_context": emotion}

# ── History ───────────────────────────────────────────────────
@app.get("/api/history", response_model=List[EmotionLogResponse], tags=["History"])
async def get_history(
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0),
    input_type: Optional[str] = None,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    logs = get_logs_collection()
    if logs is None:
        return []

    query = {}
    if current_user:
        query["user_id"] = current_user["user_id"]
    if input_type in ("voice", "text"):
        query["input_type"] = input_type

    cursor = logs.find(query).sort("timestamp", -1).skip(skip).limit(limit)
    return await cursor.to_list(length=limit)

# ── Dashboard ─────────────────────────────────────────────────
@app.get("/api/dashboard", response_model=DashboardResponse, tags=["Analytics"])
async def get_dashboard(
    days: int = Query(30, ge=1, le=365),
    current_user: Optional[dict] = Depends(get_optional_user),
):
    logs = get_logs_collection()
    if logs is None:
        return DashboardResponse(total_sessions=0, emotion_distribution={})

    since = datetime.utcnow() - timedelta(days=days)
    query = {"timestamp": {"$gte": since}}
    if current_user:
        query["user_id"] = current_user["user_id"]

    cursor = logs.find(query).sort("timestamp", -1)
    all_logs = await cursor.to_list(length=1000)

    if not all_logs:
        return DashboardResponse(total_sessions=0, emotion_distribution={})

    emotion_dist = defaultdict(int)
    sentiments_by_day = defaultdict(list)

    for log in all_logs:
        emotion = log.get("emotion", "unknown")
        emotion_dist[emotion] += 1
        ts = log.get("timestamp", datetime.utcnow())
        date_key = ts.strftime("%Y-%m-%d")
        sentiment = log.get("sentiment_score", EMOTION_SENTIMENT.get(emotion, 0.0))
        sentiments_by_day[date_key].append(sentiment)

    # Trend aggregation
    trend_query = [
        {"$match": query},
        {"$group": {
            "_id": {
                "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$timestamp"}},
                "emotion": "$emotion",
            },
            "count": {"$sum": 1}
        }},
        {"$sort": {"_id.date": 1}},
    ]
    trend_cursor = logs.aggregate(trend_query)
    trend_raw = await trend_cursor.to_list(length=500)
    trend_data = [{"date": t["_id"]["date"], "emotion": t["_id"]["emotion"], "count": t["count"]} for t in trend_raw]

    sentiment_trend = [
        {"date": d, "avg_sentiment": round(sum(s)/len(s), 3), "count": len(s)}
        for d, s in sorted(sentiments_by_day.items())
    ]

    total = len(all_logs)
    positive = sum(1 for l in all_logs if EMOTION_SENTIMENT.get(l.get("emotion", ""), 0) > 0)
    negative = sum(1 for l in all_logs if EMOTION_SENTIMENT.get(l.get("emotion", ""), 0) < 0)
    confidences = [l.get("confidence", 0) for l in all_logs if l.get("confidence")]

    return DashboardResponse(
        total_sessions=total,
        emotion_distribution=dict(emotion_dist),
        recent_emotion=all_logs[0].get("emotion") if all_logs else None,
        average_confidence=round(sum(confidences)/len(confidences), 3) if confidences else None,
        trend_data=trend_data,
        sentiment_trend=sentiment_trend,
        wellness_score=compute_wellness_score(all_logs[:10]),
        positive_ratio=round(positive/total, 3) if total else 0.0,
        negative_ratio=round(negative/total, 3) if total else 0.0,
    )

# ── AI Copilot ────────────────────────────────────────────────
@app.get("/api/copilot", tags=["AI Copilot"])
async def get_copilot_insights(
    limit: int = Query(20, ge=5, le=50),
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """AI Copilot: analyze recent emotions and generate proactive personalized insights."""
    logs = get_logs_collection()
    recent_logs = []
    if logs is not None:
        query = {}
        if current_user:
            query["user_id"] = current_user["user_id"]
        cursor = logs.find(query).sort("timestamp", -1).limit(limit)
        recent_logs = await cursor.to_list(length=limit)

    user_name = "there"
    if current_user:
        users = get_users_collection()
        if users:
            user = await users.find_one({"_id": current_user["user_id"]})
            if user:
                user_name = user.get("name", "there")

    patterns = analyze_emotion_patterns(recent_logs)
    insight = generate_copilot_insight(patterns, user_name)

    return {
        "insight": insight,
        "patterns": patterns,
        "generated_at": datetime.utcnow().isoformat(),
    }

# ── Weekly/Daily Insights ─────────────────────────────────────
@app.get("/api/insights", tags=["AI Copilot"])
async def get_insights(
    period: str = Query("week", enum=["day", "week", "month"]),
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """Generate weekly or daily emotion summary."""
    period_days = {"day": 1, "week": 7, "month": 30}
    days = period_days.get(period, 7)

    logs = get_logs_collection()
    period_logs = []
    if logs is not None:
        since = datetime.utcnow() - timedelta(days=days)
        query = {"timestamp": {"$gte": since}}
        if current_user:
            query["user_id"] = current_user["user_id"]
        cursor = logs.find(query).sort("timestamp", -1)
        period_logs = await cursor.to_list(length=500)

    summary = generate_weekly_summary(period_logs, period)
    return summary

# ── User Profile ──────────────────────────────────────────────
@app.get("/api/profile", tags=["Profile"])
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get user profile with emotional statistics."""
    users = get_users_collection()
    logs = get_logs_collection()

    user_data = {}
    if users:
        user = await users.find_one({"_id": current_user["user_id"]})
        if user:
            user_data = {
                "user_id": user["_id"],
                "email": user["email"],
                "name": user.get("name", ""),
                "created_at": user["created_at"].isoformat(),
                "preferences": user.get("preferences", {}),
            }

    stats = {"total_sessions": 0, "voice_sessions": 0, "text_sessions": 0,
             "dominant_emotion": None, "wellness_score": 50, "member_since_days": 0}

    if logs and user_data:
        query = {"user_id": current_user["user_id"]}
        all_logs = await logs.find(query).sort("timestamp", -1).to_list(length=1000)

        if all_logs:
            from collections import Counter
            emotions = [l.get("emotion") for l in all_logs if l.get("emotion")]
            dominant = Counter(emotions).most_common(1)[0][0] if emotions else None
            voice_count = sum(1 for l in all_logs if l.get("input_type") == "voice")

            created_at = user_data.get("created_at", "")
            if created_at:
                try:
                    created_dt = datetime.fromisoformat(created_at.replace("Z", ""))
                    days_since = (datetime.utcnow() - created_dt).days
                except:
                    days_since = 0
            else:
                days_since = 0

            patterns = analyze_emotion_patterns(all_logs[:20])
            alert = check_emotion_alert(patterns)

            stats = {
                "total_sessions": len(all_logs),
                "voice_sessions": voice_count,
                "text_sessions": len(all_logs) - voice_count,
                "dominant_emotion": dominant,
                "wellness_score": compute_wellness_score(all_logs[:10]),
                "positive_ratio": patterns.get("positive_ratio", 0),
                "negative_ratio": patterns.get("negative_ratio", 0),
                "avg_sentiment": patterns.get("avg_sentiment", 0),
                "trend": patterns.get("trend", "stable"),
                "member_since_days": days_since,
                "alert": alert,
            }

    return {**user_data, "stats": stats}

# ── Text-to-Speech ────────────────────────────────────────────
@app.post("/api/tts", tags=["Voice"])
async def tts_endpoint(
    payload: dict,
    current_user: Optional[dict] = Depends(get_optional_user),
):
    """Convert text to speech using OpenAI TTS. Returns MP3 audio bytes."""
    text = sanitize_text(payload.get("text", ""), max_len=4096)
    voice = payload.get("voice", "nova")

    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    audio_bytes = await text_to_speech(text, voice=voice)
    if not audio_bytes:
        raise HTTPException(
            status_code=503,
            detail="TTS service unavailable. Ensure OPENAI_API_KEY is configured."
        )

    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={"Content-Disposition": "inline; filename=response.mp3"},
    )

# ── PDF Report Export ─────────────────────────────────────────
@app.get("/api/report/export", tags=["Report"])
async def export_pdf_report(
    days: int = Query(30, ge=1, le=365),
    current_user: dict = Depends(get_current_user),  # Must be authenticated
):
    """Generate and download a PDF emotion analysis report."""
    users = get_users_collection()
    logs = get_logs_collection()

    user_data = {}
    if users:
        user = await users.find_one({"_id": current_user["user_id"]})
        if user:
            user_data = {"email": user["email"], "name": user.get("name", "User")}

    # Get logs
    since = datetime.utcnow() - timedelta(days=days)
    query = {"user_id": current_user["user_id"], "timestamp": {"$gte": since}}
    all_logs = []
    if logs:
        all_logs = await logs.find(query).sort("timestamp", -1).to_list(length=1000)

    # Build dashboard-like data
    from collections import Counter
    from copilot_service import analyze_emotion_patterns, generate_copilot_insight
    patterns = analyze_emotion_patterns(all_logs[:20])
    copilot = generate_copilot_insight(patterns, user_data.get("name", "User"))

    emotions = [l.get("emotion", "neutral") for l in all_logs]
    emotion_dist = dict(Counter(emotions))
    confidences = [l.get("confidence", 0) for l in all_logs if l.get("confidence")]

    dashboard_data = {
        "total_sessions": len(all_logs),
        "emotion_distribution": emotion_dist,
        "recent_emotion": all_logs[0].get("emotion") if all_logs else None,
        "average_confidence": round(sum(confidences)/len(confidences), 3) if confidences else None,
        "wellness_score": compute_wellness_score(all_logs[:10]),
        "positive_ratio": patterns.get("positive_ratio", 0),
        "negative_ratio": patterns.get("negative_ratio", 0),
    }

    try:
        pdf_bytes = generate_emotion_report(
            user_email=user_data.get("email", ""),
            user_name=user_data.get("name", "User"),
            logs=all_logs,
            dashboard=dashboard_data,
            copilot_insight=copilot,
        )
    except Exception as e:
        logger.error(f"PDF generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Report generation failed: {e}")

    filename = f"emotion_report_{datetime.utcnow().strftime('%Y%m%d')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

# ── WebSocket Real-time ───────────────────────────────────────
@app.websocket("/ws/realtime")
async def realtime_emotion(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connected")
    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "ping")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong", "timestamp": datetime.utcnow().isoformat()})

            elif msg_type == "text":
                text = sanitize_text(data.get("text", ""), max_len=2000)
                if text:
                    result = await analyze_text_emotion(text)
                    await websocket.send_json({
                        "type": "emotion_result",
                        "input_type": "text",
                        "emotion": result["emotion"],
                        "confidence": result["confidence"],
                        "all_probs": result.get("all_probs", {}),
                        "explanation": result["explanation"],
                        "mental_state": result["mental_state"],
                        "suggestion": result["suggestion"],
                        "sentiment_score": result.get("sentiment_score", 0.0),
                        "detected_language": result.get("detected_language", "en"),
                        "timestamp": datetime.utcnow().isoformat(),
                    })

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.close(code=1011)
        except:
            pass
