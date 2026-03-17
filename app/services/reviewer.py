from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import ValidationError

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.review import ReviewFinding, ReviewResult
from app.services.diff_parser import FileDiff

log = get_logger(__name__)

SYSTEM_PROMPT = (
    "You are a senior software engineer performing a code review. "
    "Analyze the provided code diff and identify real issues. "
    "Return ONLY a JSON array of findings. Do NOT include explanations outside JSON. "
    "Only flag real issues — no nitpicks on formatting unless it hides a bug.\n\n"
    "Each finding must have:\n"
    '- "file": string (file path)\n'
    '- "line": number (line number in the new file)\n'
    '- "severity": "critical" | "warning" | "suggestion"\n'
    '- "category": "security" | "bug" | "performance" | "style" | "testing"\n'
    '- "comment": string (concise explanation)\n\n'
    "If there are no issues, return an empty array: []"
)


class Reviewer:
    def __init__(self) -> None:
        settings = get_settings()
        self._llm = ChatGoogleGenerativeAI(
            model=settings.llm_model,
            google_api_key=settings.gemini_api_key,
            temperature=0.1,
        )
        self._max_retries = settings.llm_max_retries

    async def review(self, file_diffs: list[FileDiff]) -> ReviewResult:
        if not file_diffs:
            return ReviewResult()

        prompt = self._build_prompt(file_diffs)
        findings = await self._invoke_with_retry(prompt)
        return ReviewResult(findings=findings)

    async def _invoke_with_retry(self, prompt: str) -> list[ReviewFinding]:
        attempts = 1 + self._max_retries
        last_error: Exception | None = None

        for attempt in range(attempts):
            try:
                response = await self._llm.ainvoke(
                    [
                        SystemMessage(content=SYSTEM_PROMPT),
                        HumanMessage(content=prompt),
                    ]
                )
                return self._parse_response(response.content)
            except (ValidationError, json.JSONDecodeError, ValueError) as exc:
                last_error = exc
                log.warning(
                    "LLM response parse failed (attempt %d/%d): %s",
                    attempt + 1,
                    attempts,
                    exc,
                )

        log.error("All LLM attempts failed: %s", last_error)
        return []

    def _parse_response(self, content: str) -> list[ReviewFinding]:
        text = content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            text = text.rsplit("```", 1)[0]
        text = text.strip()

        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError("Expected a JSON array")

        return [ReviewFinding.model_validate(item) for item in data]

    def _build_prompt(self, file_diffs: list[FileDiff]) -> str:
        sections = []
        for diff in file_diffs:
            added = "\n".join(f"  +{line.content}" for line in diff.added_lines[:100])
            removed = "\n".join(f"  -{line.content}" for line in diff.removed_lines[:100])
            sections.append(
                f"### {diff.file}\n"
                f"Added lines:\n{added}\n\n"
                f"Removed lines:\n{removed}\n\n"
                f"Context:\n{diff.context[:2000]}"
            )
        return "Review the following code changes:\n\n" + "\n\n---\n\n".join(sections)
