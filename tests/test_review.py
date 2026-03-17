from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.review import Category, ReviewFinding, ReviewResult, Severity

VALID_FINDING = {
    "file": "src/auth.py",
    "line": 42,
    "severity": "critical",
    "category": "security",
    "comment": "SQL injection via unsanitized input",
}

VALID_FINDING_2 = {
    "file": "src/utils.py",
    "line": 10,
    "severity": "warning",
    "category": "performance",
    "comment": "N+1 query pattern in loop",
}


class TestReviewFinding:
    def test_valid_finding(self):
        finding = ReviewFinding(**VALID_FINDING)
        assert finding.file == "src/auth.py"
        assert finding.line == 42
        assert finding.severity == Severity.CRITICAL
        assert finding.category == Category.SECURITY

    def test_invalid_severity(self):
        data = {**VALID_FINDING, "severity": "invalid"}
        with pytest.raises(ValidationError):
            ReviewFinding(**data)

    def test_invalid_category(self):
        data = {**VALID_FINDING, "category": "invalid"}
        with pytest.raises(ValidationError):
            ReviewFinding(**data)

    def test_missing_field(self):
        data = {"file": "test.py", "line": 1}
        with pytest.raises(ValidationError):
            ReviewFinding(**data)


class TestReviewResult:
    def test_severity_counts(self):
        result = ReviewResult(
            findings=[
                ReviewFinding(**VALID_FINDING),
                ReviewFinding(**VALID_FINDING_2),
                ReviewFinding(**{**VALID_FINDING, "severity": "suggestion", "category": "style"}),
            ]
        )
        assert result.critical_count == 1
        assert result.warning_count == 1
        assert result.suggestion_count == 1

    def test_empty_result(self):
        result = ReviewResult()
        assert result.critical_count == 0
        assert "Critical: 0" in result.summary_text()

    def test_summary_text(self):
        result = ReviewResult(findings=[ReviewFinding(**VALID_FINDING)])
        text = result.summary_text()
        assert "AI Review Summary" in text
        assert "Critical: 1" in text
