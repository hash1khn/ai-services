from pydantic import BaseModel, Field


class ScreeningResult(BaseModel):
    match_score_percent: float = Field(ge=0.0, le=100.0)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    transferable_skills: list[str] = Field(default_factory=list)
    ramp_up_verdict: str = ""
    summary_verdict: str = ""
    email: str = ""


class ScreenResumeResponse(BaseModel):
    screening: ScreeningResult


class BatchCandidate(BaseModel):
    candidate_label: str
    screening: ScreeningResult


class ScreenBatchResponse(BaseModel):
    candidates: list[BatchCandidate]
