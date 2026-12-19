"""MongoDB access. Uses PyMongo's async client; tests swap in an in-memory fake."""

from pymongo import AsyncMongoClient

from .config import get_settings

_client: AsyncMongoClient | None = None


def get_client() -> AsyncMongoClient:
    global _client
    if _client is None:
        _client = AsyncMongoClient(get_settings().mongodb_uri, tz_aware=True, serverSelectionTimeoutMS=5000)
    return _client


def get_db():
    """FastAPI dependency returning the application database."""
    return get_client()[get_settings().mongodb_db]


async def close_client() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None


async def ensure_indexes(db) -> None:
    await db.users.create_index("email")
    await db.cases.create_index([("ownerUid", 1), ("updatedAt", -1)])
    await db.cases.create_index([("published", 1), ("updatedAt", -1)])
    # Drafts expire automatically; MongoDB's TTL monitor removes them after expiresAt.
    await db.case_drafts.create_index("expiresAt", expireAfterSeconds=0)
    await db.case_drafts.create_index([("ownerUid", 1), ("createdAt", -1)])
    await db.ai_usage.create_index("expiresAt", expireAfterSeconds=0)
