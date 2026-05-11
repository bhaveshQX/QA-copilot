"""Report Analyzer Agent - Clusters failures and detects flaky tests."""

import json
import logging
from app.agents.base_agent import BaseAgent
from app.prompts.report_analyzer import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from app.config import settings

logger = logging.getLogger(__name__)


class ReportAnalyzerAgent(BaseAgent):
    """Analyzes test execution reports to find patterns."""

    def __init__(self):
        super().__init__()
        self.model = settings.GROQ_MODEL_HEAVY  # Complex reasoning

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def build_user_prompt(self, context: dict) -> str:
        results = context.get("results", [])
        failed = [r for r in results if r.get("status") in ("failed", "error")]
        summary = context.get("summary", {})

        return USER_PROMPT_TEMPLATE.format(
            total_tests=summary.get("total_tests", len(results)),
            passed=summary.get("passed", 0),
            failed=summary.get("failed", len(failed)),
            skipped=summary.get("skipped", 0),
            pass_rate=summary.get("pass_rate", 0),
            failed_results_json=json.dumps(failed[:30], indent=2),  # Limit for token budget
            all_results_json=json.dumps(results[:50], indent=2),
        )

    def validate_output(self, output: dict) -> dict:
        """Validate report analysis output."""
        clusters = output.get("clusters", [])
        validated_clusters = []

        for cluster in clusters:
            validated_clusters.append({
                "name": cluster.get("name", "Unknown Cluster"),
                "failures": cluster.get("failures", []),
                "root_cause": cluster.get("root_cause", "Unknown"),
                "severity": cluster.get("severity", "major"),
                "count": cluster.get("count", len(cluster.get("failures", []))),
            })

        flaky = output.get("flaky", [])
        validated_flaky = []
        for f in flaky:
            score = f.get("flake_score", 0.0)
            if not isinstance(score, (int, float)):
                score = 0.0
            validated_flaky.append({
                "test_id": f.get("test_id", ""),
                "test_name": f.get("test_name", ""),
                "flake_score": max(0.0, min(1.0, float(score))),
                "pattern": f.get("pattern", ""),
            })

        return {
            "clusters": validated_clusters,
            "flaky": validated_flaky,
            "summary": output.get("summary", ""),
            "total_failures": output.get("total_failures", sum(c["count"] for c in validated_clusters)),
        }
