"""Project API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services import test_service, dashboard_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("/stats/dashboard")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
):
    """Get aggregated metrics for the global dashboard."""
    return await dashboard_service.get_dashboard_stats(db)


@router.get("")
async def list_projects(
    status: str = None,
    db: AsyncSession = Depends(get_db),
):
    projects = await test_service.get_projects(db, status=status)
    return {"projects": projects, "count": len(projects)}


@router.post("")
async def create_project(
    data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
):
    project = await test_service.create_project(db, data.model_dump())
    return {"project": project}


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    project = await test_service.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"project": project}


@router.put("/{project_id}")
async def update_project(
    project_id: str,
    data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
):
    project = await test_service.update_project(db, project_id, data.model_dump(exclude_unset=True))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"project": project}


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    success = await test_service.delete_project(db, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"success": True}


@router.get("/{project_id}/stats")
async def get_project_stats(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    stats = await test_service.get_project_stats(db, project_id)
    return {"stats": stats}


@router.get("/{project_id}/requirements")
async def list_requirements(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    requirements = await test_service.get_requirements(db, project_id)
    return {"requirements": requirements, "count": len(requirements)}


@router.post("/{project_id}/requirements")
async def create_requirement(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    requirement = await test_service.create_requirement(db, project_id, data)
    return {"requirement": requirement}
