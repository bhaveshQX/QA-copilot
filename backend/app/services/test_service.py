"""Test Service - CRUD operations for test-related entities."""

import uuid
import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func

from app.models.project import Project
from app.models.requirement import Requirement
from app.models.test_case import TestCase

logger = logging.getLogger(__name__)


# === Projects ===

async def create_project(db: AsyncSession, data: dict) -> dict:
    project = Project(**data)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project.to_dict()


async def get_projects(db: AsyncSession, status: Optional[str] = None) -> list[dict]:
    query = select(Project).where(Project.is_deleted == False).order_by(desc(Project.updated_at))
    if status:
        query = query.where(Project.status == status)
    result = await db.execute(query)
    return [p.to_dict() for p in result.scalars().all()]


async def get_project(db: AsyncSession, project_id: str) -> Optional[dict]:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id), Project.is_deleted == False)
    )
    project = result.scalar_one_or_none()
    return project.to_dict() if project else None


async def update_project(db: AsyncSession, project_id: str, data: dict) -> Optional[dict]:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id))
    )
    project = result.scalar_one_or_none()
    if not project:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(project, key, value)
    await db.commit()
    await db.refresh(project)
    return project.to_dict()


async def delete_project(db: AsyncSession, project_id: str) -> bool:
    result = await db.execute(
        select(Project).where(Project.id == uuid.UUID(project_id))
    )
    project = result.scalar_one_or_none()
    if not project:
        return False
    project.is_deleted = True
    await db.commit()
    return True


# === Requirements ===

async def create_requirement(db: AsyncSession, project_id: str, data: dict) -> dict:
    requirement = Requirement(project_id=uuid.UUID(project_id), **data)
    db.add(requirement)
    await db.commit()
    await db.refresh(requirement)
    return requirement.to_dict()


async def get_requirements(db: AsyncSession, project_id: str) -> list[dict]:
    result = await db.execute(
        select(Requirement).where(
            Requirement.project_id == uuid.UUID(project_id),
            Requirement.is_deleted == False,
        ).order_by(desc(Requirement.created_at))
    )
    return [r.to_dict() for r in result.scalars().all()]


async def get_requirement(db: AsyncSession, requirement_id: str) -> Optional[dict]:
    result = await db.execute(
        select(Requirement).where(Requirement.id == uuid.UUID(requirement_id))
    )
    req = result.scalar_one_or_none()
    return req.to_dict() if req else None


# === Test Cases ===

async def get_test_cases(
    db: AsyncSession,
    requirement_id: Optional[str] = None,
    project_id: Optional[str] = None,
) -> list[dict]:
    query = select(TestCase).where(TestCase.is_deleted == False)
    if requirement_id:
        query = query.where(TestCase.requirement_id == uuid.UUID(requirement_id))
    if project_id:
        query = query.join(Requirement).where(Requirement.project_id == uuid.UUID(project_id))
    query = query.order_by(desc(TestCase.created_at))
    result = await db.execute(query)
    return [tc.to_dict() for tc in result.scalars().all()]


async def get_test_case(db: AsyncSession, test_case_id: str) -> Optional[dict]:
    result = await db.execute(
        select(TestCase).where(TestCase.id == uuid.UUID(test_case_id))
    )
    tc = result.scalar_one_or_none()
    return tc.to_dict() if tc else None


async def update_test_case(db: AsyncSession, test_case_id: str, data: dict) -> Optional[dict]:
    result = await db.execute(
        select(TestCase).where(TestCase.id == uuid.UUID(test_case_id))
    )
    tc = result.scalar_one_or_none()
    if not tc:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(tc, key, value)
    tc.version += 1
    await db.commit()
    await db.refresh(tc)
    return tc.to_dict()


async def delete_test_case(db: AsyncSession, test_case_id: str) -> bool:
    result = await db.execute(
        select(TestCase).where(TestCase.id == uuid.UUID(test_case_id))
    )
    tc = result.scalar_one_or_none()
    if not tc:
        return False
    tc.is_deleted = True
    await db.commit()
    return True


async def get_project_stats(db: AsyncSession, project_id: str) -> dict:
    """Get aggregated stats for a project dashboard."""
    pid = uuid.UUID(project_id)

    # Count requirements
    req_count = await db.execute(
        select(func.count()).select_from(Requirement).where(
            Requirement.project_id == pid, Requirement.is_deleted == False
        )
    )

    # Count test cases
    tc_count = await db.execute(
        select(func.count()).select_from(TestCase).join(Requirement).where(
            Requirement.project_id == pid, TestCase.is_deleted == False
        )
    )

    # Count AI-generated test cases
    ai_tc_count = await db.execute(
        select(func.count()).select_from(TestCase).join(Requirement).where(
            Requirement.project_id == pid,
            TestCase.is_deleted == False,
            TestCase.ai_generated == True,
        )
    )

    return {
        "requirements": req_count.scalar() or 0,
        "test_cases": tc_count.scalar() or 0,
        "ai_generated_cases": ai_tc_count.scalar() or 0,
    }
