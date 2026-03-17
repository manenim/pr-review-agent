from __future__ import annotations

from pydantic import BaseModel, Field


class PullRequestInfo(BaseModel):
    repo_full_name: str
    pr_number: int
    base_branch: str
    head_branch: str
    author: str


class WebhookPayload(BaseModel):
    action: str
    number: int = Field(alias="number", default=0)
    pull_request: dict
    repository: dict

    def to_pr_info(self) -> PullRequestInfo:
        pr = self.pull_request
        return PullRequestInfo(
            repo_full_name=self.repository["full_name"],
            pr_number=pr["number"],
            base_branch=pr["base"]["ref"],
            head_branch=pr["head"]["ref"],
            author=pr["user"]["login"],
        )
