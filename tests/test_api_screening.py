import io
import os

import httpx
import pytest
import respx
from docx import Document
from httpx import ASGITransport, AsyncClient

from app.config import get_settings
from app.main import app


def _minimal_docx_bytes() -> bytes:
    buf = io.BytesIO()
    d = Document()
    d.add_paragraph("Backend developer. Skills: Python, PostgreSQL.")
    d.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_health() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


@pytest.mark.asyncio
@respx.mock
async def test_screen_resume_mocks_openrouter(env_openrouter: None) -> None:
    os.environ["OPENROUTER_API_KEY"] = "k"
    get_settings.cache_clear()
    payload = {
        "choices": [
            {
                "message": {
                    "content": (
                        '{"match_score_percent": 88.0, "matched_skills": ["Python"], '
                        '"missing_skills": ["Rust"], "summary_verdict": "Strong match.", '
                        '"email": "dev@example.com"}'
                    )
                }
            }
        ]
    }
    respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
        return_value=httpx.Response(200, json=payload)
    )
    transport = ASGITransport(app=app)
    files = {"resume_file": ("cv.docx", _minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    data = {"job_description": "Need Python developer."}
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/screen-resume", files=files, data=data)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["screening"]["match_score_percent"] == 88.0
        assert "Python" in body["screening"]["matched_skills"]
        assert body["screening"]["email"] == "dev@example.com"


@pytest.mark.asyncio
async def test_screen_resume_rejects_bad_internal_key() -> None:
    os.environ["OPENROUTER_API_KEY"] = "k"
    os.environ["RESUME_SCREENING_INTERNAL_API_KEY"] = "secret"
    get_settings.cache_clear()
    transport = ASGITransport(app=app)
    files = {"resume_file": ("cv.docx", _minimal_docx_bytes(), "application/octet-stream")}
    data = {"job_description": "desc"}
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/screen-resume", files=files, data=data)
        assert r.status_code == 401
    os.environ["RESUME_SCREENING_INTERNAL_API_KEY"] = ""
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_screen_resume_requires_openrouter_key(env_openrouter: None) -> None:
    os.environ["OPENROUTER_API_KEY"] = ""
    get_settings.cache_clear()
    transport = ASGITransport(app=app)
    files = {"resume_file": ("cv.docx", _minimal_docx_bytes(), "application/octet-stream")}
    data = {"job_description": "desc"}
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/screen-resume", files=files, data=data)
        assert r.status_code == 503
