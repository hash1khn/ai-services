import io
import os

import pytest
from docx import Document
from httpx import ASGITransport, AsyncClient

from app.config import get_settings
from app.main import app


def _docx_with_email(email: str) -> bytes:
    buf = io.BytesIO()
    d = Document()
    d.add_paragraph(f"Jane Doe\n{email}\nPython developer")
    d.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_extract_emails_no_llm() -> None:
    os.environ["RESUME_SCREENING_INTERNAL_API_KEY"] = ""
    get_settings.cache_clear()
    transport = ASGITransport(app=app)
    files = {
        "resume_file": (
            "cv.docx",
            _docx_with_email("jane@example.com"),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    }
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/extract-emails", files=files)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "jane@example.com" in body["emails"]
    assert body["primary_email"] == "jane@example.com"
