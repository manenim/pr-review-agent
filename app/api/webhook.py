from __future__ import annotations

import hashlib
import hmac

from fastapi import APIRouter, Header, HTTPException, Request

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.webhook import WebhookPayload
from app.workers.queue import enqueue_review_job

log = get_logger(__name__)
router = APIRouter()

VALID_ACTIONS = {"opened", "synchronize"}


def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    if not signature.startswith("sha256="):
        return False
    expected = hmac.new(
        secret.encode(), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)


@router.post("/github")
async def github_webhook(
    request: Request,
    x_hub_signature_256: str = Header(..., alias="X-Hub-Signature-256"),
    x_github_event: str = Header(..., alias="X-GitHub-Event"),
):
    settings = get_settings()
    body = await request.body()

    if not verify_signature(body, x_hub_signature_256, settings.webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid signature")

    if x_github_event != "pull_request":
        return {"status": "ignored", "reason": "not a pull_request event"}

    payload = WebhookPayload.model_validate_json(body)

    if payload.action not in VALID_ACTIONS:
        return {"status": "ignored", "reason": f"action '{payload.action}' not handled"}

    pr_info = payload.to_pr_info()
    log.info(
        "Enqueuing review job for %s #%d by %s",
        pr_info.repo_full_name,
        pr_info.pr_number,
        pr_info.author,
    )

    await enqueue_review_job(pr_info.model_dump())

    return {"status": "queued", "pr": pr_info.pr_number}
