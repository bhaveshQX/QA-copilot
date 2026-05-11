"""Test case API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.test_case import TestCaseUpdate
from app.services import test_service

router = APIRouter(prefix="/tests", tags=["Test Cases"])


@router.get("")
async def list_test_cases(
    requirement_id: str = None,
    project_id: str = None,
    db: AsyncSession = Depends(get_db),
):
    test_cases = await test_service.get_test_cases(
        db, requirement_id=requirement_id, project_id=project_id
    )
    return {"test_cases": test_cases, "count": len(test_cases)}


@router.get("/{test_case_id}")
async def get_test_case(
    test_case_id: str,
    db: AsyncSession = Depends(get_db),
):
    tc = await test_service.get_test_case(db, test_case_id)
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return {"test_case": tc}


@router.put("/{test_case_id}")
async def update_test_case(
    test_case_id: str,
    data: TestCaseUpdate,
    db: AsyncSession = Depends(get_db),
):
    tc = await test_service.update_test_case(db, test_case_id, data.model_dump(exclude_unset=True))
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return {"test_case": tc}


@router.delete("/{test_case_id}")
async def delete_test_case(
    test_case_id: str,
    db: AsyncSession = Depends(get_db),
):
    success = await test_service.delete_test_case(db, test_case_id)
    if not success:
        raise HTTPException(status_code=404, detail="Test case not found")
    return {"success": True}
