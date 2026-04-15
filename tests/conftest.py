"""
conftest.py — Shared pytest configuration and fixtures.
"""
import sys
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Ensure backend is always on the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

# ── Patch heavy dependencies BEFORE importing app ──────────────
# Prevents import-time side-effects (DB connection, model load, etc.)

@pytest.fixture(scope="session", autouse=True)
def patch_db():
    """Patch MongoDB so tests run without a real database."""
    async def _empty_list(*args, **kwargs):
        return []

    # Build a chainable mock where .sort().skip().limit().to_list() all work
    def _make_cursor():
        cursor = MagicMock()
        cursor.sort = MagicMock(return_value=cursor)
        cursor.skip = MagicMock(return_value=cursor)
        cursor.limit = MagicMock(return_value=cursor)
        cursor.to_list = AsyncMock(return_value=[])
        return cursor

    mock_collection = MagicMock()
    mock_collection.find_one = AsyncMock(return_value=None)
    mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id="test-id"))
    mock_collection.insert_many = AsyncMock()
    mock_collection.delete_many = AsyncMock()
    mock_collection.delete_one = AsyncMock()
    mock_collection.find = MagicMock(side_effect=lambda *a, **kw: _make_cursor())
    mock_collection.update_one = AsyncMock()

    # aggregate returns an async-iterable cursor with to_list
    agg_cursor = MagicMock()
    agg_cursor.to_list = AsyncMock(return_value=[])
    mock_collection.aggregate = MagicMock(return_value=agg_cursor)

    with patch("database.get_users_collection", return_value=mock_collection), \
         patch("database.get_logs_collection", return_value=mock_collection), \
         patch("database.get_sessions_collection", return_value=mock_collection), \
         patch("database.connect_to_mongo", AsyncMock()), \
         patch("database.close_mongo_connection", AsyncMock()), \
         patch("database.get_db", return_value=MagicMock()):
        yield mock_collection


@pytest.fixture(scope="session")
def client(patch_db):
    """Return a TestClient with patched DB."""
    with patch("prediction_service.predict_audio_file") as mock_pred, \
         patch("llm_service.analyze_emotion_with_llm", AsyncMock(return_value={
             "explanation": "Test explanation", "mental_state": "Test state",
             "suggestion": "Test suggestion", "sentiment_score": 0.5, "wellness_note": ""
         })), \
         patch("llm_service.analyze_text_emotion", AsyncMock(return_value={
             "emotion": "happy", "confidence": 0.85,
             "all_probs": {"happy": 0.85, "neutral": 0.15},
             "explanation": "Test", "mental_state": "Positive", "suggestion": "Keep it up",
             "sentiment_score": 0.8, "detected_language": "en"
         })), \
         patch("llm_service.generate_chat_response", AsyncMock(return_value="I'm here to help!")), \
         patch("llm_service.transcribe_audio", AsyncMock(return_value="Test transcription")):

        mock_pred.return_value = {
            "emotion": "happy", "confidence": 0.87,
            "all_probs": {"happy": 0.87, "sad": 0.05, "neutral": 0.08},
        }

        from main import app
        return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def auth_headers(client):
    """Register a test user and return Authorization headers."""
    res = client.post("/api/auth/signup", json={
        "email": "testuser@voxmind.ai",
        "password": "Test@12345",
        "name": "Test User",
    })
    if res.status_code in (200, 201):
        token = res.json().get("access_token", "")
    else:
        # Try login if user already exists
        res = client.post("/api/auth/login", json={
            "email": "testuser@voxmind.ai",
            "password": "Test@12345",
        })
        token = res.json().get("access_token", "") if res.status_code == 200 else ""

    return {"Authorization": f"Bearer {token}"} if token else {}


@pytest.fixture
def demo_log():
    """A realistic emotion log entry for testing."""
    from datetime import datetime
    return {
        "_id": "test-log-id-001",
        "user_id": "test-user-001",
        "input_type": "text",
        "input_content": "I feel really anxious today",
        "emotion": "fearful",
        "confidence": 0.78,
        "all_probs": {"fearful": 0.78, "sad": 0.12, "neutral": 0.10},
        "explanation": "The user is expressing anxiety.",
        "mental_state": "Heightened anxiety state.",
        "suggestion": "Try deep breathing exercises.",
        "sentiment_score": -0.45,
        "timestamp": datetime.utcnow(),
    }
