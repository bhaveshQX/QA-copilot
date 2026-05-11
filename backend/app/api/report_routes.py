"""Report API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.report import ReportUpload
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post("/upload")
async def upload_report(
    data: ReportUpload,
    db: AsyncSession = Depends(get_db),
):
    """Upload a test execution report."""
    execution = await report_service.create_execution(db, data.model_dump())
    return {"execution": execution}


@router.get("/executions")
async def list_executions(
    project_id: str,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    executions = await report_service.get_executions(db, project_id, limit=limit)
    return {"executions": executions, "count": len(executions)}


@router.get("/executions/{execution_id}")
async def get_execution(
    execution_id: str,
    db: AsyncSession = Depends(get_db),
):
    execution = await report_service.get_execution(db, execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return {"execution": execution}


@router.get("/executions/{execution_id}/results")
async def get_results(
    execution_id: str,
    status: str = None,
    db: AsyncSession = Depends(get_db),
):
    results = await report_service.get_results(db, execution_id, status_filter=status)
    return {"results": results, "count": len(results)}
