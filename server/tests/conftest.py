import pytest
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app import auth
from app.ai import limits
from app.cases_service import seed_samples
from app.config import Settings, get_settings
from app.db import get_db
from app.llm.fake import FakeProvider
from app.llm.registry import get_llm
from app.main import create_app


def fake_verify(token: str, project_id: str) -> dict:
    """Test tokens look like 'uid:v' (verified email) or 'uid:u' (unverified)."""
    if token.startswith("bad") or ":" not in token:
        raise ValueError("invalid token")
    uid, flag = token.split(":", 1)
    return {"sub": uid, "email": f"{uid}@example.com", "email_verified": flag == "v", "name": uid.title()}


def headers(uid: str, verified: bool = True) -> dict:
    return {"Authorization": f"Bearer {uid}:{'v' if verified else 'u'}"}


@pytest.fixture
async def db():
    database = AsyncMongoMockClient()["caselab-test"]
    await seed_samples(database)
    return database


@pytest.fixture
def settings():
    return Settings(firebase_project_id="test-project", ai_daily_quota=3, ai_per_minute_limit=100, llm_provider="fake")


@pytest.fixture
def app(db, settings, monkeypatch):
    monkeypatch.setattr(auth, "verify_firebase_id_token", fake_verify)
    limits.limiter._hits.clear()
    application = create_app()
    application.dependency_overrides[get_db] = lambda: db
    application.dependency_overrides[get_settings] = lambda: settings
    application.dependency_overrides[get_llm] = lambda: FakeProvider()
    return application


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
