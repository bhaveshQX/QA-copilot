from typing import List, Dict, Any
from app.agents.base_agent import BaseAgent
import json

class ExtractorAgent(BaseAgent):
    """Agent specialized in extracting test failures from unstructured logs/files."""
    
    def __init__(self):
        super().__init__()

    @property
    def system_prompt(self) -> str:
        return """
        You are an expert QA Engineer specialized in log analysis and report parsing.
        Your goal is to identify and extract test failures from unstructured text, PDF extracts, or Excel tables.
        
        You must return a strict JSON array of objects.
        Each object MUST have:
        - test_name: The name or unique identifier of the test case.
        - error_message: A concise summary of the failure reason.
        - status: Always 'failed'.
        
        If no failures are found, return an empty array [].
        Do not include passed tests.
        """

    def build_user_prompt(self, context: dict) -> str:
        raw_text = context.get("raw_text", "")
        return f"""
        Analyze the following test execution data and extract all failures.
        
        DATA:
        {raw_text[:12000]}
        
        Return the structured JSON array now.
        """

    def validate_output(self, output: Any) -> Any:
        """Ensure the output is a list of failures."""
        if isinstance(output, dict) and "failures" in output:
            return output["failures"]
        if isinstance(output, list):
            return output
        return []
