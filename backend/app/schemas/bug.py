"""Bug schemas."""

from pydantic import BaseModel, Field
from typing import Optional


class BugCreate(BaseModel):
    project_id: str
    test_case_id: Optional[str] = None
    result_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=500)
    description: str
    severity: str = "major"
    root_cause: Optional[str] = None
    fix_suggestion: Optional[str] = None


class BugUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    root_cause: Optional[str] = None
    fix_suggestion: Optional[str] = None


class BugResponse(BaseModel):
    id: str
    project_id: str
    test_case_id: Optional[str] = None
    result_id: Optional[str] = None
    title: str
    description: str
    severity: str
    status: str
    jira_issue_key: Optional[str] = None
    jira_issue_url: Optional[str] = None
    root_cause: Optional[str] = None
    fix_suggestion: Optional[str] = None
    ai_generated: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True
