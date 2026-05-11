"""Output validator for AI agent responses."""

import json
import logging
from typing import Any, Optional
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)


class ValidationResult:
    """Result of output validation."""

    def __init__(self, valid: bool, data: dict, errors: list[str] = None):
        self.valid = valid
        self.data = data
        self.errors = errors or []


def validate_json(raw_output: Any) -> ValidationResult:
    """Validate that output is valid JSON."""
    if isinstance(raw_output, dict):
        return ValidationResult(valid=True, data=raw_output)

    if isinstance(raw_output, str):
        try:
            data = json.loads(raw_output)
            return ValidationResult(valid=True, data=data)
        except json.JSONDecodeError as e:
            logger.error(f"JSON validation failed: {e}")
            return ValidationResult(
                valid=False,
                data={},
                errors=[f"Invalid JSON: {str(e)}"],
            )

    return ValidationResult(
        valid=False,
        data={},
        errors=[f"Unexpected output type: {type(raw_output).__name__}"],
    )


def validate_schema(data: dict, schema_class: type[BaseModel]) -> ValidationResult:
    """Validate data against a Pydantic schema."""
    try:
        validated = schema_class.model_validate(data)
        return ValidationResult(valid=True, data=validated.model_dump())
    except ValidationError as e:
        errors = [f"{err['loc']}: {err['msg']}" for err in e.errors()]
        logger.error(f"Schema validation failed: {errors}")
        return ValidationResult(valid=False, data=data, errors=errors)


def validate_required_fields(data: dict, required_fields: list[str]) -> ValidationResult:
    """Validate that all required fields are present."""
    missing = [f for f in required_fields if f not in data]
    if missing:
        return ValidationResult(
            valid=False,
            data=data,
            errors=[f"Missing required fields: {', '.join(missing)}"],
        )
    return ValidationResult(valid=True, data=data)


def validate_agent_output(
    raw_output: Any,
    required_fields: Optional[list[str]] = None,
    schema_class: Optional[type[BaseModel]] = None,
) -> ValidationResult:
    """
    Full validation pipeline for agent outputs.
    
    1. Validate JSON
    2. Validate required fields (if specified)
    3. Validate schema (if specified)
    """
    # Step 1: JSON validation
    json_result = validate_json(raw_output)
    if not json_result.valid:
        return json_result

    data = json_result.data

    # Step 2: Required fields
    if required_fields:
        fields_result = validate_required_fields(data, required_fields)
        if not fields_result.valid:
            return fields_result

    # Step 3: Schema validation
    if schema_class:
        schema_result = validate_schema(data, schema_class)
        if not schema_result.valid:
            return schema_result
        data = schema_result.data

    return ValidationResult(valid=True, data=data)
