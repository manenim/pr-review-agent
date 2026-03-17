from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.logging import setup_logging, get_logger
from app.api.webhook import router as webhook_router
from app.db.database import engine, Base
from app.db.repository import get_review_stats, get_reviews_by_repo

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    log.info("Starting pr-review-bot")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    log.info("Database tables ready")
    yield
    log.info("Shutting down pr-review-bot")


app = FastAPI(
    title="PR Review Bot",
    description="AI-powered pull request review agent",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(webhook_router, prefix="/webhook", tags=["webhook"])


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/stats")
async def stats():
    return await get_review_stats()


@app.get("/reviews/{repo:path}")
async def reviews(repo: str, limit: int = 20):
    rows = await get_reviews_by_repo(repo, limit=limit)
    return [
        {
            "id": r.id,
            "repo": r.repo,
            "pr_number": r.pr_number,
            "author": r.author,
            "critical_count": r.critical_count,
            "warning_count": r.warning_count,
            "suggestion_count": r.suggestion_count,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]

