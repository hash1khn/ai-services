import os

import fakeredis.aioredis as fakeredis
import pytest
import respx
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.coordinator.services import token_store

VALID_KEY = "coordinator_secret_key_min_32_chars_long"


@pytest.fixture(autouse=True)
def patch_settings(monkeypatch):
    monkeypatch.setenv("COORDINATOR_INTERNAL_API_KEY", VALID_KEY)
    monkeypatch.setenv("BREVO_API_KEY", "test-brevo-key")
    monkeypatch.setenv("BREVO_SENDER_EMAIL", "noreply@hrmony.com")
    monkeypatch.setenv("WEBHOOK_BASE_URL", "http://localhost:8001")
    monkeypatch.setenv("HRMONY_BACKEND_URL", "http://localhost:3001")
    get_settings.cache_clear()
    from app import config
    config.settings = get_settings()
    config.settings.coordinator_internal_api_key = VALID_KEY
    config.settings.brevo_api_key = "test-brevo-key"
    config.settings.webhook_base_url = "http://localhost:8001"
    config.settings.hrmony_backend_url = "http://localhost:3001"
    yield
    get_settings.cache_clear()


@pytest.fixture
async def fake_redis():
    r = fakeredis.FakeRedis(decode_responses=True)
    token_store.set_redis(r)
    yield r
    await r.aclose()


@pytest.fixture
def client(fake_redis):
    with TestClient(app) as c:
        # The app lifespan connects a real Redis; swap the fake back in for tests.
        token_store.set_redis(fake_redis)
        yield c


@pytest.fixture
def mock_http():
    with respx.mock(assert_all_called=False) as m:
        yield m


@pytest.fixture
def env_openrouter() -> None:
    os.environ["OPENROUTER_API_KEY"] = "test-openrouter-key"
    os.environ["OPENROUTER_BASE_URL"] = "https://openrouter.ai/api/v1"
    os.environ["RESUME_SCREENING_INTERNAL_API_KEY"] = ""
    get_settings.cache_clear()
