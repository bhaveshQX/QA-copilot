"""Report Service - Handles test execution reports."""

import uuid
import logging
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.models.execution import Execution
from app.models.result import Result

logger = logging.getLogger(__name__)


async def create_execution(db: AsyncSession, data: dict) -> dict:
    """Create an execution record from uploaded report."""
    results_data = data.pop("results", [])

    execution = Execution(
        project_id=uuid.UUID(data["project_id"]),
        name=data.get("name", "Unnamed Execution"),
        environment=data.get("environment"),
        trigger_source=data.get("trigger_source", "manual"),
        build_number=data.get("build_number"),
        branch=data.get("branch"),
        started_at=datetime.now(timezone.utc),
    )

    db.add(execution)
    await db.flush()

    # Process results
    passed = failed = skipped = errors = 0
    total_duration = 0

    for r in results_data:
        status = r.get("status", "error").lower()
        if status == "passed":
            passed += 1
        elif status == "failed":
            failed += 1
        elif status == "skipped":
            skipped += 1
        else:
            errors += 1

        duration = r.get("duration_ms", 0) or 0
        total_duration += duration

        result = Result(
            execution_id=execution.id,
            test_name=r.get("test_name", "Unknown"),
            status=status,
            duration_ms=duration,
            error_message=r.get("error_message"),
            stack_trace=r.get("stack_trace"),
            logs=r.get("logs"),
            retry_count=r.get("retry_count", 0),
            is_flaky=r.get("retry_count", 0) > 0,
        )
        db.add(result)

    # Update execution summary
    total = passed + failed + skipped + errors
    execution.total_tests = total
    execution.passed = passed
    execution.failed = failed
    execution.skipped = skipped
    execution.error_count = errors
    execution.duration_ms = total_duration
    execution.finished_at = datetime.now(timezone.utc)
    execution.compute_pass_rate()

    await db.commit()
    await db.refresh(execution)
    return execution.to_dict()


async def get_executions(
    db: AsyncSession,
    project_id: str,
    limit: int = 20,
) -> list[dict]:
    result = await db.execute(
        select(Execution)
        .where(Execution.project_id == uuid.UUID(project_id))
        .order_by(desc(Execution.created_at))
        .limit(limit)
    )
    return [e.to_dict() for e in result.scalars().all()]


async def get_execution(db: AsyncSession, execution_id: str) -> Optional[dict]:
    result = await db.execute(
        select(Execution).where(Execution.id == uuid.UUID(execution_id))
    )
    execution = result.scalar_one_or_none()
    return execution.to_dict() if execution else None


async def get_results(
    db: AsyncSession,
    execution_id: str,
    status_filter: Optional[str] = None,
) -> list[dict]:
    query = select(Result).where(Result.execution_id == uuid.UUID(execution_id))
    if status_filter:
        query = query.where(Result.status == status_filter)
    query = query.order_by(Result.created_at)
    result = await db.execute(query)
    return [r.to_dict() for r in result.scalars().all()]
