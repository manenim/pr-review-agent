from __future__ import annotations

import json

import redis.asyncio as redis

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)

_pool: redis.Redis | None = None


async def get_redis() -> redis.Redis:
    global _pool
    if _pool is None:
        settings = get_settings()
        _pool = redis.from_url(settings.redis_url, decode_responses=True)
    return _pool


async def enqueue_review_job(job_data: dict) -> None:
    r = await get_redis()
    settings = get_settings()
    await r.lpush(settings.queue_name, json.dumps(job_data))
    log.info(
        "Enqueued review job: %s #%s",
        job_data.get("repo_full_name"),
        job_data.get("pr_number"),
    )


async def dequeue_review_job() -> dict | None:
    r = await get_redis()
    settings = get_settings()
    result = await r.rpop(settings.queue_name)
    if result is None:
        return None
    return json.loads(result)


async def close_redis() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
