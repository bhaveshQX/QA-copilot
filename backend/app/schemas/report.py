"""Report schemas."""

from pydantic import BaseModel, Field
from typing import Optional


class ReportUpload(BaseModel):
    project_id: str
    name: str = Field(..., min_length=1, max_length=255)
    environment: Optional[str] = None
    trigger_source: str = "manual"
    build_number: Optional[str] = None
    branch: Optional[str] = None
    results: list[dict] = []  # Raw test results from CI


class ResultSchema(BaseModel):
    test_name: str
    status: str
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    logs: Optional[str] = None
    retry_count: int = 0


class ExecutionResponse(BaseModel):
    id: str
    project_id: str
    name: str
    environment: Optional[str] = None
    trigger_source: Optional[str] = None
    build_number: Optional[str] = None
    branch: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    error_count: int = 0
    pass_rate: Optional[float] = None
    duration_ms: Optional[int] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
