from __future__ import annotations

import asyncio
import signal

from app.core.config import get_settings
from app.core.logging import setup_logging, get_logger
from app.db.repository import save_review
from app.schemas.review import ReviewResult
from app.schemas.webhook import PullRequestInfo
from app.services.diff_parser import parse_diff
from app.services.github_client import GitHubClient, should_skip_file
from app.services.reviewer import Reviewer
from app.workers.queue import dequeue_review_job, close_redis

log = get_logger(__name__)


class ReviewWorker:
    def __init__(self) -> None:
        self._running = False
        self._github = GitHubClient()
        self._reviewer = Reviewer()

    async def start(self) -> None:
        settings = get_settings()
        self._running = True
        log.info("Worker started, polling queue '%s'", settings.queue_name)

        while self._running:
            job = await dequeue_review_job()
            if job is None:
                await asyncio.sleep(settings.worker_poll_interval)
                continue

            try:
                await self._process_job(job)
            except Exception:
                log.exception("Failed to process job: %s", job)

        await close_redis()
        log.info("Worker stopped")

    def stop(self) -> None:
        self._running = False

    async def _process_job(self, job_data: dict) -> None:
        pr = PullRequestInfo(**job_data)
        log.info("Processing review for %s #%d", pr.repo_full_name, pr.pr_number)

        settings = get_settings()

        raw_diff = await self._github.get_pr_diff(pr.repo_full_name, pr.pr_number)
        file_diffs = parse_diff(raw_diff)

        filtered = [
            d for d in file_diffs
            if not should_skip_file(d.file, settings.ignored_file_patterns)
        ]

        if not filtered:
            log.info("No reviewable files in PR #%d", pr.pr_number)
            await save_review(pr.repo_full_name, pr.pr_number, pr.author, ReviewResult())
            return

        result = await self._reviewer.review(filtered)
        log.info(
            "Review complete for #%d: %d critical, %d warnings, %d suggestions",
            pr.pr_number,
            result.critical_count,
            result.warning_count,
            result.suggestion_count,
        )

        commit_sha = await self._github.get_pr_head_sha(pr.repo_full_name, pr.pr_number)

        if result.findings:
            await self._github.post_review(pr.repo_full_name, pr.pr_number, result, commit_sha)
            log.info("Posted review to %s #%d", pr.repo_full_name, pr.pr_number)

        await save_review(pr.repo_full_name, pr.pr_number, pr.author, result)


async def run_worker() -> None:
    setup_logging()
    worker = ReviewWorker()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, worker.stop)

    await worker.start()


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()
