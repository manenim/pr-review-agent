from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import async_session
from app.db.models import Review
from app.schemas.review import ReviewResult


async def save_review(
    repo: str,
    pr_number: int,
    author: str,
    result: ReviewResult,
) -> Review:
    async with async_session() as session:
        review = Review(
            repo=repo,
            pr_number=pr_number,
            author=author,
            findings=[f.model_dump() for f in result.findings],
            critical_count=result.critical_count,
            warning_count=result.warning_count,
            suggestion_count=result.suggestion_count,
        )
        session.add(review)
        await session.commit()
        await session.refresh(review)
        return review


async def get_reviews_by_repo(repo: str, limit: int = 20) -> list[Review]:
    async with async_session() as session:
        stmt = (
            select(Review)
            .where(Review.repo == repo)
            .order_by(Review.created_at.desc())
            .limit(limit)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())


async def get_review_stats() -> dict:
    async with async_session() as session:
        stmt = select(Review)
        result = await session.execute(stmt)
        reviews = list(result.scalars().all())

        total = len(reviews)
        if total == 0:
            return {"total_reviews": 0, "total_findings": 0}

        total_critical = sum(r.critical_count for r in reviews)
        total_warnings = sum(r.warning_count for r in reviews)
        total_suggestions = sum(r.suggestion_count for r in reviews)

        return {
            "total_reviews": total,
            "total_findings": total_critical + total_warnings + total_suggestions,
            "total_critical": total_critical,
            "total_warnings": total_warnings,
            "total_suggestions": total_suggestions,
            "repos_reviewed": len({r.repo for r in reviews}),
        }
