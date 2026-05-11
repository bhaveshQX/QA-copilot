"""PostgreSQL Enum definitions for SQLAlchemy."""

from sqlalchemy.dialects.postgresql import ENUM

# Define enums that match the schema.sql definitions
# native_enum=True ensures SQLAlchemy uses the existing PG enum type

project_status_enum = ENUM(
    'active', 'archived', 'completed',
    name='project_status',
    native_enum=True
)

priority_level_enum = ENUM(
    'critical', 'high', 'medium', 'low',
    name='priority_level',
    native_enum=True
)

test_type_enum = ENUM(
    'functional', 'regression', 'integration', 'e2e', 'performance', 'security', 'usability',
    name='test_type',
    native_enum=True
)

execution_status_enum = ENUM(
    'pending', 'running', 'passed', 'failed', 'skipped', 'error',
    name='execution_status',
    native_enum=True
)

bug_severity_enum = ENUM(
    'blocker', 'critical', 'major', 'minor', 'trivial',
    name='bug_severity',
    native_enum=True
)

bug_status_enum = ENUM(
    'open', 'in_progress', 'resolved', 'closed', 'reopened',
    name='bug_status',
    native_enum=True
)

insight_type_enum = ENUM(
    'coverage_gap', 'flaky_test', 'failure_cluster', 'risk_score', 'suggestion',
    name='insight_type',
    native_enum=True
)
