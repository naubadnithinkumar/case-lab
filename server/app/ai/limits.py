import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from pymongo import ReturnDocument

from ..config import Settings


class SlidingWindowLimiter:
    """Per-user burst limit. In-memory, so it is per process; the daily quota is the hard cap."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window: float = 60.0) -> None:
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > window:
            hits.popleft()
        if len(hits) >= limit:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests. Wait a minute and try again.")
        hits.append(now)


limiter = SlidingWindowLimiter()


def _day_key(uid: str) -> tuple[str, str]:
    day = datetime.now(UTC).strftime("%Y-%m-%d")
    return f"{uid}:{day}", day


async def usage(db, uid: str, settings: Settings) -> dict:
    doc = await db.ai_usage.find_one({"_id": _day_key(uid)[0]})
    used = doc["count"] if doc else 0
    return {"limit": settings.ai_daily_quota, "used": used, "remaining": max(0, settings.ai_daily_quota - used)}


async def consume(db, uid: str, settings: Settings, byo: bool = False) -> None:
    limiter.check(uid, settings.ai_per_minute_limit)
    if byo:  # the caller pays for their own key, so the daily quota does not apply
        return
    key, _ = _day_key(uid)
    expires = datetime.now(UTC) + timedelta(days=2)
    doc = await db.ai_usage.find_one_and_update(
        {"_id": key},
        {"$inc": {"count": 1}, "$setOnInsert": {"uid": uid, "expiresAt": expires}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    if doc["count"] > settings.ai_daily_quota:
        await refund(db, uid)
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Daily AI generation limit reached. Try again tomorrow.")


async def refund(db, uid: str) -> None:
    await db.ai_usage.update_one({"_id": _day_key(uid)[0], "count": {"$gt": 0}}, {"$inc": {"count": -1}})
