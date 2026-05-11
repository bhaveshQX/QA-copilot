"""Coverage Agent - Finds missing test scenarios and gaps."""

import json
import logging
from app.agents.base_agent import BaseAgent
from app.prompts.coverage import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from app.config import settings

logger = logging.getLogger(__name__)


class CoverageAgent(BaseAgent):
    """Analyzes test coverage gaps against requirements."""

    def __init__(self):
        super().__init__()
        self.model = settings.GROQ_MODEL_HEAVY  # Complex reasoning

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def build_user_prompt(self, context: dict) -> str:
        test_cases = context.get("test_cases", [])
        return USER_PROMPT_TEMPLATE.format(
            requirement_text=context.get("requirement_text", ""),
            test_cases_json=json.dumps(test_cases, indent=2),
        )

    def validate_output(self, output: dict) -> dict:
        """Validate coverage analysis output."""
        gaps = output.get("gaps", [])
        validated_gaps = []

        for gap in gaps:
            validated_gaps.append({
                "area": gap.get("area", "Unknown"),
                "description": gap.get("description", ""),
                "suggested_tests": gap.get("suggested_tests", []),
                "severity": gap.get("severity", "medium"),
            })

        coverage_score = output.get("coverage_score", 0.0)
        if not isinstance(coverage_score, (int, float)):
            coverage_score = 0.0
        coverage_score = max(0.0, min(1.0, float(coverage_score)))

        return {
            "gaps": validated_gaps,
            "coverage_score": coverage_score,
            "total_areas_analyzed": output.get("total_areas_analyzed", len(validated_gaps)),
        }
