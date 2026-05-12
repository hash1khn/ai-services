import pytest

from app.screening.services.openrouter import parse_screening_json


def test_parse_screening_json_plain() -> None:
    raw = '{"match_score_percent": 72.5, "matched_skills": ["Python"], "missing_skills": ["K8s"], "summary_verdict": "Good fit.", "email": "a@b.com"}'
    out = parse_screening_json(raw)
    assert out.match_score_percent == 72.5
    assert out.matched_skills == ["Python"]
    assert out.missing_skills == ["K8s"]
    assert out.email == "a@b.com"


def test_parse_screening_json_email_defaults_when_omitted() -> None:
    raw = '{"match_score_percent": 72.5, "matched_skills": [], "missing_skills": [], "summary_verdict": "Ok"}'
    out = parse_screening_json(raw)
    assert out.email == ""


def test_parse_screening_json_fenced() -> None:
    raw = """Here is the result:
```json
{"match_score_percent": 10, "matched_skills": [], "missing_skills": ["X"], "summary_verdict": "Nope"}
```
"""
    out = parse_screening_json(raw)
    assert out.match_score_percent == 10


def test_parse_screening_json_invalid() -> None:
    with pytest.raises(Exception):
        parse_screening_json("not json")
