"""
database.py
===========
Async MongoDB connection and collection helpers.
Manages: users, emotion_logs, chat_sessions, login_logs collections.
"""

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING
import os
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "emotion_assistant")

client = None
db = None


async def connect_to_mongo():
    global client, db
    try:
        client = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client[DB_NAME]
        # Verify connection
        await client.admin.command("ping")
        logger.info(f"✅ Connected to MongoDB: {DB_NAME}")

        # Create indexes for performance
        await _create_indexes()
    except Exception as e:
        logger.error(f"❌ Could not connect to MongoDB: {e}")
        db = None


async def _create_indexes():
    """Create database indexes for performance optimization."""
    try:
        # emotion_logs indexes
        await db.emotion_logs.create_index([("user_id", ASCENDING)])
        await db.emotion_logs.create_index([("timestamp", DESCENDING)])
        await db.emotion_logs.create_index([("emotion", ASCENDING)])
        await db.emotion_logs.create_index([("user_id", ASCENDING), ("timestamp", DESCENDING)])

        # users indexes
        await db.users.create_index([("email", ASCENDING)], unique=True)

        # chat_sessions indexes
        await db.chat_sessions.create_index([("user_id", ASCENDING)])
        await db.chat_sessions.create_index([("updated_at", DESCENDING)])

        # login_logs indexes
        await db.login_logs.create_index([("user_id", ASCENDING)])
        await db.login_logs.create_index([("login_time", DESCENDING)])

        logger.info("✅ Database indexes created")
    except Exception as e:
        logger.warning(f"⚠️ Could not create indexes: {e}")


async def close_mongo_connection():
    global client
    if client:
        client.close()
        logger.info("MongoDB connection closed")


def get_db():
    return db


def get_users_collection():
    if db is None:
        return None
    return db.users


def get_logs_collection():
    if db is None:
        return None
    return db.emotion_logs


def get_sessions_collection():
    if db is None:
        return None
    return db.chat_sessions


def get_login_logs_collection():
    """Returns the login_logs collection (login history tracking)."""
    if db is None:
        return None
    return db.login_logs
