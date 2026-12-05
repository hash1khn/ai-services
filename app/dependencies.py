import logging
import secrets

from fastapi import Header, HTTPException

from app.config import get_settings

logger = logging.getLogger(__name__)


# --- Coordinator: shared-secret header auth ---
async def verify_internal_key(x_internal_api_key: str = Header(...)):
    expected = get_settings().coordinator_internal_api_key
    if not expected or not secrets.compare_digest(x_internal_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid internal API key")


# --- Resume Screening: optional internal API key ---
async def require_internal_api_key(
    x_internal_api_key: str | None = Header(None, alias="X-Internal-API-Key"),
) -> None:
    cfg = get_settings()
    expected = (
        cfg.resume_screening_internal_api_key.get_secret_value().strip()
        if cfg.resume_screening_internal_api_key
        else ""
    )
    if not expected:
        logger.debug(
            "RESUME_SCREENING_INTERNAL_API_KEY unset; skipping internal auth (dev only).",
        )
        return
    if not x_internal_api_key or x_internal_api_key.strip() != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing internal API key.")
