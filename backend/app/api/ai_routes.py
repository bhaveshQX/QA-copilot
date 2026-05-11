"""AI API routes - Test generation, report analysis, debugging."""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.ai import (
    GenerateTestCasesRequest,
    AnalyzeReportRequest,
    DebugRequest,
    CreateBugsRequest,
)
from app.services import ai_service
from app.services import jira_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/generate-test-cases")
async def generate_test_cases(
    request: GenerateTestCasesRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate test cases from requirement text using multi-agent pipeline.
    Returns SSE stream with pipeline progress events.
    """
    async def event_stream():
        try:
            async for event in ai_service.generate_test_cases(
                db=db,
                project_id=request.project_id,
                requirement_text=request.requirement_text,
                requirement_id=request.requirement_id,
                jira_key=request.jira_key,
                test_types=request.test_types,
                max_cases=request.max_cases,
                priority_filter=request.priority_filter,
            ):
                yield f"data: {json.dumps(event.model_dump())}\n\n"
        except Exception as e:
            logger.error(f"Pipeline error: {e}", exc_info=True)
            yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/generate-test-cases-sync")
async def generate_test_cases_sync(
    request: GenerateTestCasesRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate test cases (non-streaming). Returns full result when complete.
    """
    final_result = None
    events = []

    async for event in ai_service.generate_test_cases(
        db=db,
        project_id=request.project_id,
        requirement_text=request.requirement_text,
        requirement_id=request.requirement_id,
        jira_key=request.jira_key,
        test_types=request.test_types,
        max_cases=request.max_cases,
        priority_filter=request.priority_filter,
    ):
        events.append(event.model_dump())
        if event.event == "pipeline_complete":
            final_result = event.data

    return {
        "success": final_result is not None and final_result.get("success", False),
        "pipeline_id": final_result.get("pipeline_id", "") if final_result else "",
        "test_cases": final_result.get("final_result", {}).get("test_cases", []) if final_result else [],
        "coverage": final_result.get("final_result", {}).get("coverage") if final_result else None,
        "stats": final_result.get("final_result", {}).get("stats", {}) if final_result else {},
        "events": events,
    }


@router.post("/analyze-report")
async def analyze_report(
    request: AnalyzeReportRequest,
    db: AsyncSession = Depends(get_db),
):
    """Analyze test execution report with SSE streaming."""
    async def event_stream():
        try:
            async for event in ai_service.analyze_report(
                db=db,
                project_id=request.project_id,
                results=request.results,
                execution_id=request.execution_id,
            ):
                yield f"data: {json.dumps(event.model_dump())}\n\n"
        except Exception as e:
            logger.error(f"Report analysis error: {e}", exc_info=True)
            yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

from fastapi import File, UploadFile, Form
from app.utils.file_parser import parse_pdf, parse_excel, parse_text

@router.post("/analyze-report-file")
async def analyze_report_file(
    project_id: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Extract text from file and analyze report using AI."""
    content = await file.read()
    filename = file.filename.lower()
    
    if filename.endswith(".pdf"):
        raw_text = parse_pdf(content)
    elif filename.endswith(".xlsx") or filename.endswith(".xls"):
        raw_text = parse_excel(content)
    else:
        raw_text = parse_text(content)

    async def event_stream():
        try:
            async for event in ai_service.analyze_flexible_report(
                db=db,
                project_id=project_id,
                raw_text=raw_text,
            ):
                yield f"data: {json.dumps(event.model_dump())}\n\n"
        except Exception as e:
            logger.error(f"Flexible analysis error: {e}", exc_info=True)
            yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.post("/debug")
async def debug_error(
    request: DebugRequest,
    db: AsyncSession = Depends(get_db),
):
    """Analyze error logs and suggest root cause + fixes."""
    try:
        result = await ai_service.debug_error(
            db=db,
            project_id=request.project_id,
            error_message=request.error_message or "",
            stack_trace=request.stack_trace or "",
            logs=request.logs,
            context=request.context or "",
        )
        return {"success": True, "debug": result}
    except Exception as e:
        logger.error(f"Debug error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create-bugs")
async def create_bugs(
    request: CreateBugsRequest,
    db: AsyncSession = Depends(get_db),
):
    """Auto-create bug records from failure analysis."""
    try:
        bugs = await jira_service.create_bugs_from_failures(
            db=db,
            project_id=request.project_id,
            failures=request.failures,
            auto_create_jira=request.auto_create_jira,
        )
        return {"success": True, "bugs": bugs, "count": len(bugs)}
    except Exception as e:
        logger.error(f"Bug creation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/insights")
async def get_insights(
    project_id: str,
    insight_type: str = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve AI insights for a project."""
    insights = await ai_service.get_insights(
        db=db,
        project_id=project_id,
        insight_type=insight_type,
        limit=limit,
    )
    return {"insights": insights, "count": len(insights)}
