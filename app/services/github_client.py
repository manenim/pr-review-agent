from __future__ import annotations

from fnmatch import fnmatch
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.review import ReviewResult

log = get_logger(__name__)


class GitHubClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._base = settings.github_api_base
        self._headers = {
            "Authorization": f"token {settings.github_token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def get_pr_diff(self, repo: str, pr_number: int) -> str:
        url = f"{self._base}/repos/{repo}/pulls/{pr_number}"
        headers = {**self._headers, "Accept": "application/vnd.github.v3.diff"}

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            return resp.text

    async def get_pr_files(self, repo: str, pr_number: int) -> list[dict[str, Any]]:
        url = f"{self._base}/repos/{repo}/pulls/{pr_number}/files"
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, headers=self._headers)
            resp.raise_for_status()
            return resp.json()

    async def post_review(
        self,
        repo: str,
        pr_number: int,
        result: ReviewResult,
        commit_sha: str,
    ) -> dict:
        url = f"{self._base}/repos/{repo}/pulls/{pr_number}/reviews"
        comments = self._build_review_comments(result)

        body = {
            "commit_id": commit_sha,
            "body": result.summary_text(),
            "event": "COMMENT",
            "comments": comments,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(url, headers=self._headers, json=body)
            resp.raise_for_status()
            return resp.json()

    async def get_pr_head_sha(self, repo: str, pr_number: int) -> str:
        url = f"{self._base}/repos/{repo}/pulls/{pr_number}"
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, headers=self._headers)
            resp.raise_for_status()
            data = resp.json()
            return data["head"]["sha"]

    def _build_review_comments(self, result: ReviewResult) -> list[dict]:
        comments = []
        for finding in result.findings:
            severity_icon = {
                "critical": "🔴",
                "warning": "🟡",
                "suggestion": "🔵",
            }.get(finding.severity.value, "⚪")

            comments.append(
                {
                    "path": finding.file,
                    "line": finding.line,
                    "body": (
                        f"{severity_icon} **{finding.severity.value.upper()}** "
                        f"({finding.category.value})\n\n{finding.comment}"
                    ),
                }
            )
        return comments


def should_skip_file(filename: str, patterns: list[str]) -> bool:
    return any(fnmatch(filename, p) for p in patterns)
