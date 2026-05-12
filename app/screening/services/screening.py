from __future__ import annotations

import logging
import httpx

from app.config import Settings, get_settings
from app.screening.models.screening import BatchCandidate, ScreenBatchResponse, ScreenResumeResponse
from app.screening.prompts.screening import build_screening_messages
from app.screening.services.openrouter import screen_with_fallback

logger = logging.getLogger(__name__)


def get_http_client(settings: Settings) -> httpx.AsyncClient:
    timeout = httpx.Timeout(
        connect=settings.http_connect_timeout_seconds,
        read=settings.http_read_timeout_seconds,
        write=60.0,
        pool=10.0,
    )
    return httpx.AsyncClient(timeout=timeout)


async def run_screen_resume(
    *,
    job_description: str,
    resume_text: str,
    settings: Settings | None = None,
    client: httpx.AsyncClient | None = None,
) -> ScreenResumeResponse:
    settings = settings or get_settings()
    if not settings.openrouter_api_key or not settings.openrouter_api_key.get_secret_value().strip():
        raise ValueError("OPENROUTER_API_KEY is not configured.")

    messages = build_screening_messages(job_description=job_description, resume_text=resume_text)
    own_client = client is None
    if client is None:
        client = get_http_client(settings)
    try:
        screening = await screen_with_fallback(client, settings, messages=messages)
        return ScreenResumeResponse(screening=screening)
    finally:
        if own_client:
            await client.aclose()


async def run_screen_batch(
    *,
    job_description: str,
    items: list[tuple[str, str]],
    settings: Settings | None = None,
    client: httpx.AsyncClient | None = None,
) -> ScreenBatchResponse:
    """items: list of (candidate_label, resume_text)"""
    settings = settings or get_settings()
    if not settings.openrouter_api_key or not settings.openrouter_api_key.get_secret_value().strip():
        raise ValueError("OPENROUTER_API_KEY is not configured.")

    own_client = client is None
    if client is None:
        client = get_http_client(settings)
    try:
        candidates: list[BatchCandidate] = []
        for label, resume_text in items:
            messages = build_screening_messages(job_description=job_description, resume_text=resume_text)
            screening = await screen_with_fallback(client, settings, messages=messages)
            candidates.append(BatchCandidate(candidate_label=label, screening=screening))

        candidates.sort(key=lambda c: c.screening.match_score_percent, reverse=True)
        return ScreenBatchResponse(candidates=candidates)
    finally:
        if own_client:
            await client.aclose()
