"""
models.py
=========
Pydantic schemas for the Emotion-Aware AI SaaS Platform.

Covers:
  • User (signup, login, response)
  • EmotionLog (voice + text predictions)
  • ChatMessage (conversation history)
  • Dashboard (analytics response)
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict, List, Any
from datetime import datetime
from bson import ObjectId


# ── ObjectId helper ──────────────────────────────────────────

class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(str(v)):
            raise ValueError("Invalid ObjectId")
        return str(v)


# ── Auth Schemas ─────────────────────────────────────────────

class UserSignup(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    name: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    email: str
    name: Optional[str] = None
    created_at: datetime

    class Config:
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


# ── Emotion Log Schemas ───────────────────────────────────────

class EmotionStatus(BaseModel):
    emotion: str
    confidence: float
    all_probs: Dict[str, float]


# Extended emotion system — 17 nuanced emotions
EXTENDED_EMOTIONS = [
    "happy", "excited", "calm", "relaxed", "confident",
    "surprised", "neutral", "bored",
    "sad", "lonely",
    "angry", "frustrated", "disgust",
    "fearful", "anxious", "stressed", "overwhelmed",
]


class EmotionLogBase(BaseModel):
    input_type: str  # "voice" | "text"
    emotion: str                         # canonical emotion key
    emotion_refined: Optional[str] = None  # more specific (v3 extended)
    confidence: float
    explanation: str
    mental_state: str
    suggestion: str
    sentiment_score: Optional[float] = None  # -1.0 to 1.0


class EmotionLogCreate(EmotionLogBase):
    user_id: Optional[str] = None
    input_content: Optional[str] = None  # transcribed text or raw text
    filename: Optional[str] = None


class EmotionLogResponse(EmotionLogBase):
    id: str = Field(alias="_id")
    user_id: Optional[str] = None
    input_content: Optional[str] = None
    filename: Optional[str] = None
    timestamp: datetime
    all_probs: Optional[Dict[str, float]] = None
    wellness_note: Optional[str] = None

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


# ── Text Prediction Schemas ───────────────────────────────────

class TextPredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


# ── Chat / Conversation Schemas ───────────────────────────────

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str
    emotion: Optional[str] = None
    confidence: Optional[float] = None
    input_type: Optional[str] = None  # "voice" | "text"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ConversationResponse(BaseModel):
    messages: List[ChatMessage]
    session_id: str


# ── Dashboard Schemas ─────────────────────────────────────────

class EmotionTrendPoint(BaseModel):
    date: str
    emotion: str
    count: int


class DashboardResponse(BaseModel):
    total_sessions: int
    emotion_distribution: Dict[str, int]
    recent_emotion: Optional[str] = None
    average_confidence: Optional[float] = None
    trend_data: List[Dict[str, Any]] = []
    sentiment_trend: List[Dict[str, Any]] = []
    wellness_score: Optional[float] = None  # 0-100
    positive_ratio: Optional[float] = None
    negative_ratio: Optional[float] = None


# ── WebSocket Schemas ─────────────────────────────────────────

class WSMessage(BaseModel):
    type: str  # "audio_chunk" | "text" | "ping"
    data: Optional[Any] = None
    session_id: Optional[str] = None
