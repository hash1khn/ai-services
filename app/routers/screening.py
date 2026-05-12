from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.config import get_settings
from app.dependencies import require_internal_api_key
from app.models.extract import ExtractEmailsResponse
from app.models.screening import ScreenBatchResponse, ScreenResumeResponse
from app.services.email_extract import extract_emails_from_text, pick_primary_email
from app.services.extract import extract_resume_text
from app.services.screening import get_http_client, run_screen_batch, run_screen_resume

logger = logging.getLogger(__name__)

router = APIRouter()


async def _read_upload_limited(upload: UploadFile, max_bytes: int) -> tuple[bytes, str]:
    name = upload.filename or "resume"
    out = bytearray()
    chunk_size = 1024 * 1024
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        out.extend(chunk)
        if len(out) > max_bytes:
            raise HTTPException(status_code=413, detail="File too large.")
    return bytes(out), name


@router.post("/extract-emails", response_model=ExtractEmailsResponse)
async def extract_emails(
    resume_file: UploadFile = File(...),
    _: None = Depends(require_internal_api_key),
) -> ExtractEmailsResponse:
    """
    Parse PDF/DOCX and extract candidate emails without calling the LLM.
    Used by the backend for deduplication before upload and screening.
    """
    settings = get_settings()
    data, filename = await _read_upload_limited(resume_file, settings.max_upload_bytes)
    try:
        _, resume_text = extract_resume_text(data, filename=filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    emails = extract_emails_from_text(resume_text)
    primary = pick_primary_email(emails, resume_text)
    return ExtractEmailsResponse(emails=emails, primary_email=primary)


@router.post("/screen-resume", response_model=ScreenResumeResponse)
async def screen_resume(
    job_description: str = Form(...),
    resume_file: UploadFile = File(...),
    _: None = Depends(require_internal_api_key),
) -> ScreenResumeResponse:
    settings = get_settings()
    data, filename = await _read_upload_limited(resume_file, settings.max_upload_bytes)
    try:
        _, resume_text = extract_resume_text(data, filename=filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    client = get_http_client(settings)
    try:
        return await run_screen_resume(
            job_description=job_description,
            resume_text=resume_text,
            settings=settings,
            client=client,
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception:
        logger.exception("screen-resume failed")
        raise HTTPException(status_code=502, detail="Screening service failed.") from None
    finally:
        await client.aclose()


@router.post("/screen-batch", response_model=ScreenBatchResponse)
async def screen_batch(
    job_description: str = Form(...),
    resume_files: list[UploadFile] = File(...),
    _: None = Depends(require_internal_api_key),
) -> ScreenBatchResponse:
    if not resume_files:
        raise HTTPException(status_code=400, detail="At least one resume file is required.")
    settings = get_settings()
    items: list[tuple[str, str]] = []
    for upload in resume_files:
        data, filename = await _read_upload_limited(upload, settings.max_upload_bytes)
        try:
            _, resume_text = extract_resume_text(data, filename=filename)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"{filename}: {e}") from e
        items.append((filename, resume_text))

    client = get_http_client(settings)
    try:
        return await run_screen_batch(
            job_description=job_description,
            items=items,
            settings=settings,
            client=client,
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception:
        logger.exception("screen-batch failed")
        raise HTTPException(status_code=502, detail="Screening service failed.") from None
    finally:
        await client.aclose()
