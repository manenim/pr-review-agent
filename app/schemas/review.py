from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    SUGGESTION = "suggestion"


class Category(str, Enum):
    SECURITY = "security"
    BUG = "bug"
    PERFORMANCE = "performance"
    STYLE = "style"
    TESTING = "testing"


class ReviewFinding(BaseModel):
    file: str
    line: int
    severity: Severity
    category: Category
    comment: str


class ReviewResult(BaseModel):
    findings: list[ReviewFinding] = Field(default_factory=list)

    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.CRITICAL)

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.WARNING)

    @property
    def suggestion_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.SUGGESTION)

    def summary_text(self) -> str:
        return (
            "**AI Review Summary:**\n"
            f"- Critical: {self.critical_count}\n"
            f"- Warnings: {self.warning_count}\n"
            f"- Suggestions: {self.suggestion_count}"
        )
