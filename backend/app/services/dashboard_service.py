"""Dashboard Service - Aggregates metrics for the overview dashboard."""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.project import Project
from app.models.test_case import TestCase
from app.models.requirement import Requirement
from app.models.execution import Execution
from app.models.ai_insight import AIInsight

async def get_dashboard_stats(db: AsyncSession) -> dict:
    """Get global statistics for the dashboard."""
    
    # 1. Project Count
    projects_count = await db.execute(
        select(func.count(Project.id)).where(Project.is_deleted == False)
    )
    
    # 2. Total Test Cases
    test_cases_count = await db.execute(
        select(func.count(TestCase.id)).where(TestCase.is_deleted == False)
    )
    
    # 3. Global Pass Rate (Average of latest execution for each project)
    # Simplified: Average pass rate across all finished executions
    pass_rate_res = await db.execute(
        select(func.avg(Execution.pass_rate)).where(Execution.finished_at != None)
    )
    
    # 4. Total AI Insights
    insights_count = await db.execute(
        select(func.count(AIInsight.id)).where(AIInsight.is_dismissed == False)
    )
    
    return {
        "projects": projects_count.scalar() or 0,
        "test_cases": test_cases_count.scalar() or 0,
        "pass_rate": round(float(pass_rate_res.scalar() or 0), 1),
        "insights": insights_count.scalar() or 0
    }
