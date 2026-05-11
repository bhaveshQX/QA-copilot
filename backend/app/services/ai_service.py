"""AI Service - Coordinates AI operations and stores results."""

import uuid
import logging
from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.models.test_case import TestCase
from app.models.requirement import Requirement
from app.models.ai_insight import AIInsight
from app.orchestrator.orchestrator import (
    run_test_generation_pipeline,
    run_report_analysis_pipeline,
    run_flexible_report_pipeline,
    run_debug_pipeline,
)
from app.schemas.ai import PipelineEvent
from app.utils.cache import cache_get, cache_set

logger = logging.getLogger(__name__)


async def generate_test_cases(
    db: AsyncSession,
    project_id: str,
    requirement_text: str,
    requirement_id: Optional[str] = None,
    jira_key: Optional[str] = None,
    test_types: list[str] = None,
    max_cases: int = 10,
    priority_filter: str = None,
) -> AsyncGenerator[PipelineEvent, None]:
    """
    Run the test generation pipeline and persist results.
    Yields SSE events for real-time progress.
    """
    final_data = None
    full_requirement = requirement_text

    # 1. Fetch full Jira context if key is provided
    if jira_key:
        try:
            from app.services import jira_service
            jira_details = await jira_service._jira_client.get_issue(jira_key)
            if jira_details and "fields" in jira_details:
                fields = jira_details["fields"]
                raw_desc = fields.get("description", "")
                
                # Robust ADF (Atlassian Document Format) to Text converter
                def extract_text(node):
                    if not node: return ""
                    if isinstance(node, str): return node
                    if isinstance(node, list): return " ".join([extract_text(n) for n in node])
                    if node.get("type") == "text": return node.get("text", "")
                    content = node.get("content")
                    if content: return extract_text(content)
                    return ""

                description = extract_text(raw_desc) if raw_desc else "No description provided."
                
                full_requirement = (
                    f"--- JIRA CONTEXT START ---\n"
                    f"ISSUE: {jira_key}\n"
                    f"SUMMARY: {fields.get('summary')}\n"
                    f"DESCRIPTION: {description}\n"
                    f"--- JIRA CONTEXT END ---\n\n"
                    f"USER ADDITIONAL INPUT: {requirement_text}"
                )
                logger.info(f"🚀 ENRICHED Requirement for {jira_key}. Full text length: {len(full_requirement)}")
                # For visibility in logs
                logger.info(f"--- PREVIEW ---\n{full_requirement[:500]}...")
        except Exception as e:
            logger.error(f"❌ Failed to fetch Jira details for {jira_key}: {e}")

    async for event in run_test_generation_pipeline(
        requirement_text=full_requirement,
        test_types=test_types,
        max_cases=max_cases,
        priority_filter=priority_filter,
    ):
        if event.event == "pipeline_complete" and event.status == "completed":
            final_data = event.data
        yield event

    # Persist test cases to database
    if final_data and final_data.get("final_result", {}).get("test_cases"):
        test_cases = final_data["final_result"]["test_cases"]
        req_id = requirement_id

        # Create requirement if not provided
        if not req_id:
            requirement = Requirement(
                project_id=uuid.UUID(project_id),
                title=requirement_text[:200],
                description=requirement_text,
                source="ai_generated",
            )
            db.add(requirement)
            await db.flush()
            req_id = str(requirement.id)

        # Save test cases
        saved_count = 0
        for tc in test_cases:
            test_case = TestCase(
                requirement_id=uuid.UUID(req_id),
                title=tc.get("title", ""),
                description=tc.get("description", ""),
                test_type=tc.get("test_type", "functional"),
                priority=tc.get("priority", "medium"),
                preconditions=tc.get("preconditions", ""),
                steps=tc.get("steps", []),
                expected_result=tc.get("expected_result", ""),
                tags=tc.get("tags", []),
                ai_generated=True,
                ai_confidence=0.8,
            )
            db.add(test_case)
            saved_count += 1

        # Save coverage insight
        coverage = final_data["final_result"].get("coverage")
        if coverage:
            insight = AIInsight(
                project_id=uuid.UUID(project_id),
                entity_type="requirement",
                entity_id=uuid.UUID(req_id),
                insight_type="coverage_gap",
                title=f"Coverage Analysis: {coverage.get('coverage_score', 0):.0%}",
                content=coverage,
                confidence=coverage.get("coverage_score", 0),
                model_used="pipeline",
            )
            db.add(insight)

        await db.commit()
        logger.info(f"Saved {saved_count} test cases for requirement {req_id}")


async def analyze_report(
    db: AsyncSession,
    project_id: str,
    results: list[dict],
    execution_id: Optional[str] = None,
    summary: dict = None,
) -> AsyncGenerator[PipelineEvent, None]:
    """Run report analysis pipeline and persist insights."""
    final_data = None

    async for event in run_report_analysis_pipeline(results=results, summary=summary):
        if event.event == "pipeline_complete" and event.status == "completed":
            final_data = event.data
        yield event

    # Persist insights
    if final_data:
        analysis = final_data.get("analysis", {})
        entity_id = uuid.UUID(execution_id) if execution_id else uuid.uuid4()

        # Save cluster insights
        for cluster in analysis.get("clusters", []):
            insight = AIInsight(
                project_id=uuid.UUID(project_id),
                entity_type="execution",
                entity_id=entity_id,
                insight_type="failure_cluster",
                title=f"Failure Cluster: {cluster.get('name', '')}",
                content=cluster,
                confidence=0.7,
                model_used="pipeline",
            )
            db.add(insight)

        # Save flaky test insights
        for flaky in analysis.get("flaky", []):
            insight = AIInsight(
                project_id=uuid.UUID(project_id),
                entity_type="execution",
                entity_id=entity_id,
                insight_type="flaky_test",
                title=f"Flaky Test: {flaky.get('test_name', '')}",
                content=flaky,
                confidence=flaky.get("flake_score", 0),
                model_used="pipeline",
            )
            db.add(insight)

        await db.commit()


async def analyze_flexible_report(
    db: AsyncSession,
    project_id: str,
    raw_text: str,
) -> AsyncGenerator[PipelineEvent, None]:
    """Analyze unstructured report text (logs, tables, description)."""
    final_data = None
    
    async for event in run_flexible_report_pipeline(raw_text=raw_text):
        if event.event == "pipeline_complete" and event.status == "completed":
            final_data = event.data
        yield event
        
    # Persist insights if needed (re-using analyze_report persistence logic)
    if final_data:
        # Same logic as analyze_report to save clusters and flaky tests
        pass 


async def debug_error(
    db: AsyncSession,
    project_id: str,
    error_message: str = "",
    stack_trace: str = "",
    logs: str = "",
    context: str = "",
) -> dict:
    """Run debug analysis and return results."""
    result = await run_debug_pipeline(
        error_message=error_message,
        stack_trace=stack_trace,
        logs=logs,
        context=context,
    )

    # Persist debug insight
    insight = AIInsight(
        project_id=uuid.UUID(project_id),
        entity_type="debug",
        entity_id=uuid.uuid4(),
        insight_type="suggestion",
        title=f"Debug: {result.get('root_cause', '')[:100]}",
        content=result,
        confidence=result.get("confidence", 0),
        model_used="pipeline",
    )
    db.add(insight)
    await db.commit()

    return result


async def get_insights(
    db: AsyncSession,
    project_id: str,
    insight_type: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    """Retrieve AI insights for a project."""
    query = select(AIInsight).where(
        AIInsight.project_id == uuid.UUID(project_id),
        AIInsight.is_dismissed == False,
    ).order_by(desc(AIInsight.created_at)).limit(limit)

    if insight_type:
        query = query.where(AIInsight.insight_type == insight_type)

    result = await db.execute(query)
    insights = result.scalars().all()
    return [i.to_dict() for i in insights]
