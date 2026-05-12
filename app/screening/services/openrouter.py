from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any

import httpx

from app.config import Settings
from app.screening.models.screening import ScreeningResult

logger = logging.getLogger(__name__)

_JSON_FENCE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)

RETRY_ATTEMPTS = 4
RETRY_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})


def _backoff_seconds(attempt: int) -> float:
    return min(8.0, 0.5 * (2**attempt))


def build_openrouter_headers(settings: Settings) -> dict[str, str]:
    key = settings.openrouter_api_key.get_secret_value() if settings.openrouter_api_key else ""
    headers: dict[str, str] = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if settings.openrouter_http_referer:
        headers["HTTP-Referer"] = settings.openrouter_http_referer
    if settings.openrouter_x_title:
        headers["X-Title"] = settings.openrouter_x_title
    return headers


def parse_screening_json(content: str) -> ScreeningResult:
    text = content.strip()
    m = _JSON_FENCE.search(text)
    if m:
        text = m.group(1).strip()
    data: Any = json.loads(text)
    return ScreeningResult.model_validate(data)


async def chat_completion_json(
    client: httpx.AsyncClient,
    settings: Settings,
    *,
    model: str,
    messages: list[dict[str, str]],
) -> ScreeningResult:
    url = f"{settings.openrouter_base_url.rstrip('/')}/chat/completions"
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
    }
    headers = build_openrouter_headers(settings)
    for attempt in range(RETRY_ATTEMPTS):
        try:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code in RETRY_STATUS_CODES and attempt < RETRY_ATTEMPTS - 1:
                await asyncio.sleep(_backoff_seconds(attempt))
                continue
            resp.raise_for_status()
            body = resp.json()
            try:
                raw = body["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError) as e:
                raise ValueError("Invalid response from AI provider.") from e
            if not isinstance(raw, str):
                raise ValueError("Invalid response from AI provider.")
            return parse_screening_json(raw)
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            if code in RETRY_STATUS_CODES and attempt < RETRY_ATTEMPTS - 1:
                await asyncio.sleep(_backoff_seconds(attempt))
                continue
            raise
        except (httpx.TimeoutException, httpx.TransportError):
            if attempt < RETRY_ATTEMPTS - 1:
                await asyncio.sleep(_backoff_seconds(attempt))
                continue
            raise
        except (json.JSONDecodeError, ValueError):
            raise


async def screen_with_fallback(
    client: httpx.AsyncClient,
    settings: Settings,
    *,
    messages: list[dict[str, str]],
) -> ScreeningResult:
    primary = settings.openrouter_model
    fallback = settings.openrouter_fallback_model.strip()
    try:
        return await chat_completion_json(client, settings, model=primary, messages=messages)
    except Exception:
        if not fallback:
            raise
        logger.warning("Primary model failed; trying fallback model.")
        return await chat_completion_json(client, settings, model=fallback, messages=messages)
