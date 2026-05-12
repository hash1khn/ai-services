from pydantic import BaseModel, Field


class ExtractEmailsResponse(BaseModel):
    """Cheap parse-only result; no LLM."""

    emails: list[str] = Field(default_factory=list)
    primary_email: str | None = None
