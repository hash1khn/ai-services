# HRMony AI Services

A FastAPI service that adds two AI features to the HRMony HR platform: **LLM resume screening** and an **interview-scheduling coordinator agent**.

## What it does

### 1. Resume screening
Upload a job description and one or more resumes (PDF or DOCX). The service returns a structured verdict for each candidate:

```json
{
  "match_score_percent": 78,
  "matched_skills": ["NestJS", "PostgreSQL"],
  "missing_skills": ["Kubernetes"],
  "transferable_skills": ["Docker"],
  "ramp_up_verdict": "...",
  "summary_verdict": "...",
  "email": "candidate@example.com"
}
```

- Text extraction from PDF (`pypdf`) and DOCX (`python-docx`), detected from the file's bytes rather than its extension
- LLM calls through **OpenRouter** with JSON-only output, validated by Pydantic
- Exponential backoff, plus an optional **fallback model** if the primary model fails
- Upload size limits enforced while the file streams in
- A regex-based email extractor so candidate contact details don't depend on the LLM

### 2. Coordinator agent (interview scheduling)
When a recruiter moves a candidate to the interview stage, the HRMony backend calls `/trigger`. The agent then:

1. Reads the interviewer's **Google Calendar** and finds free 1-hour slots over the next 7 working days
2. Creates a single-use token for each slot in **Redis** (with a TTL)
3. Emails the candidate one link per slot
4. When the candidate clicks a link, `/confirm` consumes the token, creates the calendar event, updates the application status in the backend, and sends confirmation emails

Edge cases it handles: no free slots (the recruiter is notified), expired calendar access (the recruiter is asked to reconnect), and links that were already used. Outbound emails are retried with exponential backoff.

## API

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/screen-resume` | Screen one resume against a job description |
| `POST` | `/screen-batch` | Screen several resumes in one request |
| `POST` | `/extract-emails` | Pull email addresses out of a resume |
| `POST` | `/trigger` | Start the scheduling pipeline (returns `202` and runs in the background) |
| `GET` | `/confirm?token=…` | The link a candidate clicks to book a slot |
| `GET` | `/health` | Health check |

Internal endpoints are protected by an `X-Internal-API-Key` shared-secret header.

## Tech stack
Python · FastAPI · Pydantic v2 · httpx (async) · Redis · OpenRouter · Google Calendar API · pytest (respx, fakeredis)

## Project structure
```
app/
├── main.py              # app factory, Redis lifespan, routers
├── config.py            # pydantic-settings config
├── dependencies.py      # internal API key auth
├── screening/           # resume screening: routers, services, prompts, models
└── coordinator/         # scheduling agent: pipeline, calendar, email, token store
tests/                   # pytest suite with mocked HTTP and Redis
```

## Running locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add your OpenRouter key, Google OAuth details and Redis URL
uvicorn app.main:app --reload --port 8002
pytest
```

Interactive API docs are at `http://localhost:8002/docs`.
