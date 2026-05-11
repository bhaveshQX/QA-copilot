"""Test case schemas."""

from pydantic import BaseModel, Field
from typing import Optional


class TestStepSchema(BaseModel):
    step_number: int
    action: str
    expected_result: str


class TestCaseCreate(BaseModel):
    requirement_id: str
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    test_type: str = "functional"
    priority: str = "medium"
    preconditions: Optional[str] = None
    steps: list[TestStepSchema] = []
    expected_result: Optional[str] = None
    tags: list[str] = []
    is_automated: bool = False


class TestCaseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    test_type: Optional[str] = None
    priority: Optional[str] = None
    preconditions: Optional[str] = None
    steps: Optional[list[TestStepSchema]] = None
    expected_result: Optional[str] = None
    tags: Optional[list[str]] = None
    is_automated: Optional[bool] = None


class TestCaseResponse(BaseModel):
    id: str
    requirement_id: str
    title: str
    description: Optional[str] = None
    test_type: str
    priority: str
    preconditions: Optional[str] = None
    steps: list = []
    expected_result: Optional[str] = None
    tags: list[str] = []
    is_automated: bool = False
    risk_score: float = 0.0
    ai_generated: bool = False
    ai_confidence: float = 0.0
    version: int = 1
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True
