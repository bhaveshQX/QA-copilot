"""Jira Service - Integration for Jira Cloud API."""

import uuid
import logging
import httpx
import base64
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.bug import Bug
from app.config import settings

logger = logging.getLogger(__name__)


class JiraClient:
    """
    Jira Cloud API client.
    Connects to Jira Cloud REST API v3.
    """

    def __init__(self):
        self.base_url = settings.JIRA_URL.rstrip('/') if settings.JIRA_URL else None
        self.email = settings.JIRA_EMAIL
        self.token = settings.JIRA_API_TOKEN
        self.configured = all([self.base_url, self.email, self.token])

    @property
    def is_configured(self) -> bool:
        return self.configured

    def _get_auth_header(self) -> dict:
        auth_str = f"{self.email}:{self.token}"
        encoded = base64.b64encode(auth_str.encode()).decode()
        return {"Authorization": f"Basic {encoded}", "Accept": "application/json"}

    async def create_issue(
        self,
        project_key: str,
        summary: str,
        description: str,
        issue_type: str = "Bug",
        priority: str = "Medium",
        labels: list[str] = None,
    ) -> dict:
        """Create a Jira issue using REST API v3."""
        if not self.configured:
            raise ValueError("Jira service not configured. Please set JIRA_URL, JIRA_EMAIL, and JIRA_API_TOKEN in .env")

        url = f"{self.base_url}/rest/api/3/issue"
        
        # Jira v3 uses ADF (Atlassian Document Format) for description
        # Simplified ADF for now
        adf_description = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": description}]
                }
            ]
        }

        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": adf_description,
                "issuetype": {"name": issue_type},
                "priority": {"name": priority},
                "labels": labels or [],
            }
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=self._get_auth_header(),
                json=payload
            )
            
            if response.status_code >= 400:
                logger.error(f"Jira API error: {response.status_code} - {response.text}")
                response.raise_for_status()
            
            result = response.json()
            return {
                "key": result.get("key"),
                "url": f"{self.base_url}/browse/{result.get('key')}",
                "status": "created",
            }

    async def get_issues(self, project_key: str, limit: int = 50) -> list[dict]:
        """Fetch issues from Jira using the new /search/jql POST endpoint."""
        if not self.configured:
            logger.warning("Jira not configured - cannot fetch live issues")
            return []

        url = f"{self.base_url}/rest/api/3/search/jql"
        payload = {
            "jql": f"project = {project_key} ORDER BY created DESC",
            "maxResults": limit,
            "fields": ["summary", "status", "priority", "created", "issuetype"]
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=self._get_auth_header(),
                json=payload
            )
            
            if response.status_code >= 400:
                logger.error(f"Jira API error: {response.status_code} - {response.text}")
                return []
            
            result = response.json()
            issues = []
            for issue in result.get("issues", []):
                fields = issue.get("fields", {})
                issues.append({
                    "key": issue.get("key"),
                    "summary": fields.get("summary"),
                    "status": fields.get("status", {}).get("name"),
                    "priority": fields.get("priority", {}).get("name"),
                    "created": fields.get("created"),
                    "url": f"{self.base_url}/browse/{issue.get('key')}"
                })
            return issues

    async def get_projects(self) -> list[dict]:
        """Fetch all projects from Jira."""
        if not self.configured:
            logger.warning("Jira not configured - cannot fetch live projects")
            return []

        url = f"{self.base_url}/rest/api/3/project"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self._get_auth_header())
            if response.status_code >= 400:
                logger.error(f"Jira API error: {response.status_code} - {response.text}")
                return []
            
            result = response.json()
            projects = []
            for p in result:
                projects.append({
                    "id": p.get("id"),
                    "key": p.get("key"),
                    "name": p.get("name"),
                    "avatar": p.get("avatarUrls", {}).get("48x48")
                })
            return projects

    async def get_issue(self, issue_key: str) -> dict:
        """Get single issue details."""
        if not self.configured:
            return {}
            
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self._get_auth_header())
            if response.status_code >= 400:
                return {}
            return response.json()


_jira_client = JiraClient()


async def create_bugs_from_failures(
    db: AsyncSession,
    project_id: str,
    failures: list[dict],
    auto_create_jira: bool = False,
    jira_project_key: str = "QA",
) -> list[dict]:
    """Create bug records and optionally sync to Jira."""
    created_bugs = []

    for failure in failures:
        bug = Bug(
            project_id=uuid.UUID(project_id),
            title=f"[AI] {failure.get('name', 'Unknown Failure')}",
            description=_build_bug_description(failure),
            severity=_map_severity(failure.get("severity", "major")),
            root_cause=failure.get("root_cause", ""),
            fix_suggestion=failure.get("debug", {}).get("fix_suggestions", [{}])[0].get("description", "") if failure.get("debug") else "",
            ai_generated=True,
        )

        if auto_create_jira and _jira_client.is_configured:
            try:
                jira_result = await _jira_client.create_issue(
                    project_key=jira_project_key,
                    summary=bug.title,
                    description=bug.description,
                    priority=_severity_to_jira_priority(bug.severity),
                    labels=["ai-generated", "qa-copilot"],
                )
                bug.jira_issue_key = jira_result.get("key")
                bug.jira_issue_url = jira_result.get("url")
            except Exception as e:
                logger.error(f"Failed to create Jira issue: {e}")

        db.add(bug)
        await db.flush()
        created_bugs.append(bug.to_dict())

    await db.commit()
    return created_bugs


async def fetch_jira_issues(project_key: str = "QA", limit: int = 50) -> list[dict]:
    """Fetch live issues from Jira."""
    return await _jira_client.get_issues(project_key, limit)


async def fetch_jira_projects() -> list[dict]:
    """Fetch all projects from Jira Cloud."""
    return await _jira_client.get_projects()


def _build_bug_description(failure: dict) -> str:
    """Build bug description."""
    lines = [
        f"Failure Cluster: {failure.get('name', 'Unknown')}",
        f"Root Cause: {failure.get('root_cause', 'Unknown')}",
        f"Affected Tests: {', '.join(failure.get('failures', [])[:5])}"
    ]
    return "\n".join(lines)


def _map_severity(severity: str) -> str:
    mapping = {"blocker": "blocker", "critical": "critical", "major": "major", "minor": "minor"}
    return mapping.get(severity.lower(), "major")


def _severity_to_jira_priority(severity: str) -> str:
    mapping = {"blocker": "Highest", "critical": "High", "major": "Medium", "minor": "Low"}
    return mapping.get(severity, "Medium")
