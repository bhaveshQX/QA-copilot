"""Jira API routes."""

import logging
from fastapi import APIRouter, HTTPException
from app.services import jira_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/jira", tags=["Jira"])

@router.get("/issues")
async def get_jira_issues(project_key: str = "QA", limit: int = 50):
    """Fetch issues from Jira Cloud."""
    try:
        issues = await jira_service.fetch_jira_issues(project_key, limit)
        return {"success": True, "issues": issues, "count": len(issues)}
    except Exception as e:
        logger.error(f"Failed to fetch Jira issues: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects")
async def get_jira_projects():
    """Fetch all projects from Jira Cloud."""
    try:
        projects = await jira_service.fetch_jira_projects()
        return {"success": True, "projects": projects, "count": len(projects)}
    except Exception as e:
        logger.error(f"Failed to fetch Jira projects: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/issue/{issue_key}")
async def get_jira_issue_detail(issue_key: str):
    """Fetch full details for a specific Jira issue."""
    try:
        issue = await jira_service._jira_client.get_issue(issue_key)
        return {"success": True, "issue": issue}
    except Exception as e:
        logger.error(f"Failed to fetch Jira issue detail: {e}")
        raise HTTPException(status_code=500, detail=str(e))
