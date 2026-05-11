"""AI-specific schemas for request/response contracts."""

from pydantic import BaseModel, Field
from typing import Optional


# === Requests ===

class GenerateTestCasesRequest(BaseModel):
    project_id: str
    requirement_id: Optional[str] = None
    requirement_text: str = Field(..., min_length=1)
    jira_key: Optional[str] = None
    test_types: list[str] = ["functional"]
    priority_filter: Optional[str] = None
    max_cases: int = Field(default=10, ge=1, le=50)


class AnalyzeReportRequest(BaseModel):
    project_id: str
    execution_id: Optional[str] = None
    results: list[dict] = []  # Raw test results

class AnalyzeFlexibleReportRequest(BaseModel):
    project_id: str
    raw_content: str = ""
    file_type: str = "text" # 'text', 'pdf', 'excel'


class DebugRequest(BaseModel):
    project_id: str
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    logs: str = Field(..., min_length=5)
    context: Optional[str] = None  # Additional context


class CreateBugsRequest(BaseModel):
    project_id: str
    failures: list[dict] = []  # Failure cluster data from report analysis
    auto_create_jira: bool = False


# === AI Output Schemas (strict JSON contracts) ===

class AITestStep(BaseModel):
    step_number: int
    action: str
    expected_result: str


class AITestCase(BaseModel):
    id: str
    title: str
    description: str
    test_type: str
    priority: str
    preconditions: str = ""
    steps: list[AITestStep]
    expected_result: str
    tags: list[str] = []


class AIGeneratedTestCases(BaseModel):
    test_cases: list[AITestCase]
    total_count: int
    generation_model: str = ""


class AIReviewChange(BaseModel):
    field: str
    old_value: str
    new_value: str


class AIReviewedTestCase(AITestCase):
    changes: list[str] = []


class AIReviewResult(BaseModel):
    reviewed: list[AIReviewedTestCase]
    removed: list[dict] = []  # [{id, reason}]
    improvements_made: int = 0


class AICoverageGap(BaseModel):
    area: str
    description: str
    suggested_tests: list[str] = []
    severity: str = "medium"


class AICoverageResult(BaseModel):
    gaps: list[AICoverageGap]
    coverage_score: float = Field(ge=0.0, le=1.0)
    total_areas_analyzed: int = 0


class AIFailureCluster(BaseModel):
    name: str
    failures: list[str] = []
    root_cause: str
    severity: str
    count: int = 0


class AIFlakyTest(BaseModel):
    test_id: str
    test_name: str
    flake_score: float = Field(ge=0.0, le=1.0)
    pattern: str = ""


class AIReportAnalysis(BaseModel):
    clusters: list[AIFailureCluster]
    flaky: list[AIFlakyTest] = []
    summary: str = ""
    total_failures: int = 0


class AIFixSuggestion(BaseModel):
    description: str
    code_snippet: str = ""
    confidence: float = Field(ge=0.0, le=1.0)


class AIDebugResult(BaseModel):
    root_cause: str
    confidence: float = Field(ge=0.0, le=1.0)
    category: str = ""  # 'code_bug', 'environment', 'data', 'flaky', 'config'
    fix_suggestions: list[AIFixSuggestion] = []
    related_components: list[str] = []


# === Responses ===

class GenerateTestCasesResponse(BaseModel):
    success: bool = True
    pipeline_id: str = ""
    test_cases: list[dict] = []
    coverage: Optional[dict] = None
    stats: dict = {}


class AnalyzeReportResponse(BaseModel):
    success: bool = True
    analysis: Optional[dict] = None
    debug_results: list[dict] = []
    bugs_created: int = 0


class DebugResponse(BaseModel):
    success: bool = True
    debug: Optional[dict] = None


class InsightResponse(BaseModel):
    id: str
    project_id: str
    entity_type: str
    entity_id: str
    insight_type: str
    title: str
    content: dict
    confidence: float
    model_used: Optional[str] = None
    created_at: Optional[str] = None
    is_dismissed: bool = False

    model_config = {
        "protected_namespaces": ()
    }


class PipelineEvent(BaseModel):
    """SSE event sent during pipeline execution."""
    event: str  # 'step_start', 'step_complete', 'step_error', 'pipeline_complete'
    step: int
    agent: str
    status: str
    data: Optional[dict] = None
    message: str = ""
