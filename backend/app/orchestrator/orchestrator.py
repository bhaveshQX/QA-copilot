"""Agent Orchestrator - Coordinates multi-agent pipelines."""

import uuid
import json
import logging
import asyncio
from typing import AsyncGenerator, Optional
from datetime import datetime, timezone

from app.agents.generator_agent import GeneratorAgent
from app.agents.reviewer_agent import ReviewerAgent
from app.agents.coverage_agent import CoverageAgent
from app.agents.report_analyzer_agent import ReportAnalyzerAgent
from app.agents.debug_agent import DebugAgent
from app.agents.extractor_agent import ExtractorAgent
from app.orchestrator.retry_handler import retry_agent_execution
from app.schemas.ai import PipelineEvent

logger = logging.getLogger(__name__)

# Singleton agent instances (stateless)
_generator = GeneratorAgent()
_reviewer = ReviewerAgent()
_coverage = CoverageAgent()
_report_analyzer = ReportAnalyzerAgent()
_debug = DebugAgent()
_extractor = ExtractorAgent()


class PipelineResult:
    """Result of a pipeline execution."""

    def __init__(self, pipeline_id: str):
        self.pipeline_id = pipeline_id
        self.steps: list[dict] = []
        self.final_result: dict = {}
        self.total_tokens: int = 0
        self.total_latency_ms: int = 0
        self.success: bool = False
        self.error: Optional[str] = None

    def add_step(self, step_result: dict):
        self.steps.append(step_result)
        self.total_tokens += step_result.get("prompt_tokens", 0) + step_result.get("completion_tokens", 0)
        self.total_latency_ms += step_result.get("latency_ms", 0)

    def to_dict(self) -> dict:
        return {
            "pipeline_id": self.pipeline_id,
            "steps": self.steps,
            "final_result": self.final_result,
            "total_tokens": self.total_tokens,
            "total_latency_ms": self.total_latency_ms,
            "success": self.success,
            "error": self.error,
        }


async def run_test_generation_pipeline(
    requirement_text: str,
    test_types: list[str] = None,
    max_cases: int = 10,
    priority_filter: str = None,
) -> AsyncGenerator[PipelineEvent, None]:
    """
    Execute the test generation pipeline with SSE events.
    
    Pipeline: Generator → Reviewer → Coverage → Merge
    """
    pipeline_id = str(uuid.uuid4())
    pipeline = PipelineResult(pipeline_id)
    test_types = test_types or ["functional"]

    # === STEP 1: Generator Agent ===
    yield PipelineEvent(
        event="step_start", step=1, agent="GeneratorAgent",
        status="running", message="Generating test cases from requirement..."
    )

    try:
        gen_result = await retry_agent_execution(_generator, {
            "requirement_text": requirement_text,
            "test_types": test_types,
            "max_cases": max_cases,
            "priority_filter": priority_filter or "all",
        })
        pipeline.add_step(gen_result)
        generated_cases = gen_result["result"]["test_cases"]

        yield PipelineEvent(
            event="step_complete", step=1, agent="GeneratorAgent",
            status="completed",
            data={"count": len(generated_cases), "latency_ms": gen_result["latency_ms"]},
            message=f"Generated {len(generated_cases)} test cases"
        )
    except Exception as e:
        logger.error(f"Generator failed: {e}", exc_info=True)
        yield PipelineEvent(
            event="step_error", step=1, agent="GeneratorAgent",
            status="failed", message=str(e)
        )
        pipeline.error = str(e)
        yield PipelineEvent(
            event="pipeline_complete", step=0, agent="Orchestrator",
            status="failed", data=pipeline.to_dict(), message="Pipeline failed at generation"
        )
        return

    # === STEP 2: Reviewer Agent ===
    yield PipelineEvent(
        event="step_start", step=2, agent="ReviewerAgent",
        status="running", message="Reviewing and deduplicating test cases..."
    )

    try:
        review_result = await retry_agent_execution(_reviewer, {
            "test_cases": generated_cases,
            "requirement_text": requirement_text,
        })
        pipeline.add_step(review_result)
        reviewed_cases = review_result["result"]["reviewed"]
        removed = review_result["result"]["removed"]

        yield PipelineEvent(
            event="step_complete", step=2, agent="ReviewerAgent",
            status="completed",
            data={
                "reviewed_count": len(reviewed_cases),
                "removed_count": len(removed),
                "latency_ms": review_result["latency_ms"],
            },
            message=f"Reviewed {len(reviewed_cases)} cases, removed {len(removed)} duplicates"
        )
    except Exception as e:
        logger.error(f"Reviewer failed: {e}", exc_info=True)
        # Continue with unreviewed cases
        reviewed_cases = generated_cases
        yield PipelineEvent(
            event="step_error", step=2, agent="ReviewerAgent",
            status="warning", message=f"Review skipped: {str(e)}"
        )

    # === STEP 3: Coverage Agent ===
    yield PipelineEvent(
        event="step_start", step=3, agent="CoverageAgent",
        status="running", message="Analyzing test coverage gaps..."
    )

    coverage_result_data = None
    try:
        coverage_result = await retry_agent_execution(_coverage, {
            "requirement_text": requirement_text,
            "test_cases": reviewed_cases,
        })
        pipeline.add_step(coverage_result)
        coverage_result_data = coverage_result["result"]

        yield PipelineEvent(
            event="step_complete", step=3, agent="CoverageAgent",
            status="completed",
            data={
                "coverage_score": coverage_result_data["coverage_score"],
                "gaps_found": len(coverage_result_data["gaps"]),
                "latency_ms": coverage_result["latency_ms"],
            },
            message=f"Coverage: {coverage_result_data['coverage_score']:.0%}, {len(coverage_result_data['gaps'])} gaps found"
        )
    except Exception as e:
        logger.error(f"Coverage analysis failed: {e}", exc_info=True)
        yield PipelineEvent(
            event="step_error", step=3, agent="CoverageAgent",
            status="warning", message=f"Coverage analysis skipped: {str(e)}"
        )

    # === STEP 4: Merge & Finalize ===
    pipeline.final_result = {
        "test_cases": reviewed_cases,
        "coverage": coverage_result_data,
        "stats": {
            "generated": len(generated_cases),
            "after_review": len(reviewed_cases),
            "total_tokens": pipeline.total_tokens,
            "total_latency_ms": pipeline.total_latency_ms,
        },
    }
    pipeline.success = True

    yield PipelineEvent(
        event="pipeline_complete", step=4, agent="Orchestrator",
        status="completed", data=pipeline.to_dict(),
        message=f"Pipeline complete: {len(reviewed_cases)} test cases ready"
    )


async def run_report_analysis_pipeline(
    results: list[dict],
    summary: dict = None,
) -> AsyncGenerator[PipelineEvent, None]:
    """
    Execute the report analysis pipeline.
    
    Pipeline: Report Analyzer → Debug (top failures)
    """
    pipeline_id = str(uuid.uuid4())
    summary = summary or {}

    # === STEP 1: Report Analyzer ===
    yield PipelineEvent(
        event="step_start", step=1, agent="ReportAnalyzerAgent",
        status="running", message="Analyzing test execution report..."
    )

    try:
        analysis_result = await retry_agent_execution(_report_analyzer, {
            "results": results,
            "summary": summary,
        })
        analysis = analysis_result["result"]

        yield PipelineEvent(
            event="step_complete", step=1, agent="ReportAnalyzerAgent",
            status="completed",
            data={
                "clusters": len(analysis.get("clusters", [])),
                "flaky_tests": len(analysis.get("flaky", [])),
                "latency_ms": analysis_result["latency_ms"],
            },
            message=f"Found {len(analysis.get('clusters', []))} failure clusters"
        )
    except Exception as e:
        yield PipelineEvent(
            event="step_error", step=1, agent="ReportAnalyzerAgent",
            status="failed", message=str(e)
        )
        yield PipelineEvent(
            event="pipeline_complete", step=0, agent="Orchestrator",
            status="failed", data={"error": str(e)},
            message="Report analysis failed"
        )
        return

    # === STEP 2: Debug top failure clusters ===
    debug_results = []
    clusters = analysis.get("clusters", [])

    if clusters:
        yield PipelineEvent(
            event="step_start", step=2, agent="DebugAgent",
            status="running", message=f"Debugging top {min(3, len(clusters))} failure clusters..."
        )

        for cluster in clusters[:3]:  # Debug top 3 clusters
            try:
                # Build context from cluster
                failed_tests = cluster.get("failures", [])
                matching_results = [
                    r for r in results
                    if r.get("test_name", "") in failed_tests
                ]

                debug_context = {
                    "error_message": cluster.get("root_cause", ""),
                    "stack_trace": "\n".join(
                        r.get("stack_trace", "") for r in matching_results[:3] if r.get("stack_trace")
                    ),
                    "logs": "\n".join(
                        r.get("logs", "") for r in matching_results[:3] if r.get("logs")
                    ),
                    "context": f"Failure cluster: {cluster.get('name', '')} ({cluster.get('count', 0)} failures)",
                }

                debug_result = await retry_agent_execution(_debug, debug_context, max_retries=2)
                debug_results.append({
                    "cluster": cluster["name"],
                    "debug": debug_result["result"],
                })
            except Exception as e:
                logger.warning(f"Debug failed for cluster {cluster.get('name')}: {e}")

        yield PipelineEvent(
            event="step_complete", step=2, agent="DebugAgent",
            status="completed",
            data={"clusters_debugged": len(debug_results)},
            message=f"Debugged {len(debug_results)} failure clusters"
        )

    # === Final ===
    yield PipelineEvent(
        event="pipeline_complete", step=3, agent="Orchestrator",
        status="completed",
        data={
            "analysis": analysis,
            "debug_results": debug_results,
        },
        message="Report analysis pipeline complete"
    )


async def run_flexible_report_pipeline(
    raw_text: str,
) -> AsyncGenerator[PipelineEvent, None]:
    """
    Execute report analysis on unstructured text/files.
    
    Pipeline: Extractor (Text → JSON) → Report Analyzer → Debug
    """
    # === STEP 0: Extractor Agent ===
    yield PipelineEvent(
        event="step_start", step=0, agent="ExtractorAgent",
        status="running", message="Extracting structured results from raw report..."
    )

    try:
        extraction_result_data = await retry_agent_execution(_extractor, {
            "raw_text": raw_text
        })
        extraction_result = extraction_result_data["result"]
        
        if not extraction_result:
            raise ValueError("AI could not extract any test results from the provided content.")
            
        yield PipelineEvent(
            event="step_complete", step=0, agent="ExtractorAgent",
            status="completed",
            data={
                "failures_extracted": len(extraction_result),
                "latency_ms": extraction_result_data["latency_ms"]
            },
            message=f"Successfully extracted {len(extraction_result)} failures from report."
        )
        
        # Now pass to standard pipeline
        async for event in run_report_analysis_pipeline(results=extraction_result):
            yield event
            
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        yield PipelineEvent(
            event="step_error", step=0, agent="ExtractorAgent",
            status="failed", message=str(e)
        )
        yield PipelineEvent(
            event="pipeline_complete", step=0, agent="Orchestrator",
            status="failed", data={"error": str(e)},
            message="Flexible report analysis failed at extraction"
        )


async def run_debug_pipeline(
    error_message: str = "",
    stack_trace: str = "",
    logs: str = "",
    context: str = "",
) -> dict:
    """
    Execute a single debug analysis (no streaming needed).
    """
    result = await retry_agent_execution(_debug, {
        "error_message": error_message,
        "stack_trace": stack_trace,
        "logs": logs,
        "context": context,
    })
    return result["result"]
