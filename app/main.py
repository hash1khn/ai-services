import logging
import sys
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI

from app.config import settings
from app.coordinator.routers import confirm, trigger
from app.coordinator.services import token_store
from app.screening.routers.screening import router as screening_router


def _configure_logging() -> None:
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )


_configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    r = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_timeout=10,
        socket_connect_timeout=10,
    )
    token_store.set_redis(r)
    yield
    await r.aclose()


app = FastAPI(title="HRMony AI Services", version="0.1.0", lifespan=lifespan)

app.include_router(trigger.router)
app.include_router(confirm.router)
app.include_router(screening_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
