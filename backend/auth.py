"""
auth.py  (v3 — Production Auth with Login Tracking)
=====================================================
JWT-based Authentication System for the Emotion-Aware AI SaaS Platform.

v3 additions:
  • last_login_at tracking on every successful login
  • login_count increment
  • login_logs collection (IP + device info)
  • ensure_demo_user() utility for seeding
  • Improved error messages (404 / 401 / 503 distinction)
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ── Config ───────────────────────────────────────────────────
SECRET_KEY = os.getenv("JWT_SECRET", "voxmind-ai-super-secret-change-in-production-32chars")
ALGORITHM  = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# ── Password hashing ─────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── OAuth2 scheme ─────────────────────────────────────────────
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """Decode and verify a JWT token. Returns payload or None."""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


async def get_current_user(token: str = Depends(oauth2_scheme)):
    """FastAPI dependency — extracts and validates the current user. Raises 401 if invalid."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated — please log in",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired or invalid — please log in again",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id: str = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

    return {"user_id": user_id, "email": payload.get("email"), "name": payload.get("name")}


async def get_optional_user(token: str = Depends(oauth2_scheme)):
    """Returns user dict if authenticated, or None. Used for public+auth routes."""
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    return {"user_id": payload.get("sub"), "email": payload.get("email"), "name": payload.get("name")}


# ── Login tracking helpers ────────────────────────────────────

async def record_login(users_col, logs_col, user_id: str, ip: str = "unknown", agent: str = ""):
    """
    Update last_login_at & login_count on the user document.
    Insert a record into the login_logs collection.
    """
    now = datetime.utcnow()
    try:
        if users_col is not None:
            await users_col.update_one(
                {"_id": user_id},
                {
                    "$set":  {"last_login_at": now},
                    "$inc":  {"login_count": 1},
                }
            )
        if logs_col is not None:
            await logs_col.insert_one({
                "user_id":    user_id,
                "login_time": now,
                "ip_address": ip,
                "device_info": agent[:200],
            })
    except Exception as e:
        logger.warning(f"Login tracking failed (non-fatal): {e}")


# ── Demo user seeding ─────────────────────────────────────────

DEMO_EMAIL    = "demo@voxmind.ai"
DEMO_PASSWORD = "Demo@12345"
DEMO_NAME     = "Demo User"

async def ensure_demo_user(users_col) -> None:
    """
    Create the demo account if it doesn't exist.
    Safe to call multiple times — uses upsert semantics.
    """
    if users_col is None:
        logger.warning("ensure_demo_user: no DB connection")
        return
    try:
        existing = await users_col.find_one({"email": DEMO_EMAIL})
        if existing:
            logger.info(f"Demo user already exists: {DEMO_EMAIL}")
            return

        import uuid
        demo_doc = {
            "_id":          str(uuid.uuid4()),
            "email":        DEMO_EMAIL,
            "name":         DEMO_NAME,
            "password_hash": hash_password(DEMO_PASSWORD),
            "created_at":   datetime.utcnow(),
            "last_login_at": None,
            "login_count":  0,
            "preferences":  {"theme": "dark", "voice": "nova", "language": "en"},
            "is_demo":      True,
        }
        await users_col.insert_one(demo_doc)
        logger.info(f"✅ Demo user created: {DEMO_EMAIL} / {DEMO_PASSWORD}")
    except Exception as e:
        logger.error(f"ensure_demo_user failed: {e}")
