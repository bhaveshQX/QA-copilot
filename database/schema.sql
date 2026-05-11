-- ============================================
-- QA Copilot – Database Schema
-- PostgreSQL 15+
-- ============================================

-- ENUM Types
CREATE TYPE project_status AS ENUM ('active', 'archived', 'completed');
CREATE TYPE priority_level AS ENUM ('critical', 'high', 'medium', 'low');
CREATE TYPE test_type AS ENUM ('functional', 'regression', 'integration', 'e2e', 'performance', 'security', 'usability');
CREATE TYPE execution_status AS ENUM ('pending', 'running', 'passed', 'failed', 'skipped', 'error');
CREATE TYPE bug_severity AS ENUM ('blocker', 'critical', 'major', 'minor', 'trivial');
CREATE TYPE bug_status AS ENUM ('open', 'in_progress', 'resolved', 'closed', 'reopened');
CREATE TYPE insight_type AS ENUM ('coverage_gap', 'flaky_test', 'failure_cluster', 'risk_score', 'suggestion');

-- ============================================
-- 1. PROJECTS
-- ============================================
CREATE TABLE projects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    status          project_status NOT NULL DEFAULT 'active',
    repository_url  VARCHAR(500),
    jira_project_key VARCHAR(20),
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_projects_status ON projects(status) WHERE is_deleted = FALSE;
CREATE INDEX idx_projects_created ON projects(created_at DESC);

-- ============================================
-- 2. REQUIREMENTS
-- ============================================
CREATE TABLE requirements (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title           VARCHAR(500) NOT NULL,
    description     TEXT NOT NULL,
    source          VARCHAR(100),  -- 'manual', 'jira', 'confluence', 'upload'
    priority        priority_level NOT NULL DEFAULT 'medium',
    tags            TEXT[] DEFAULT '{}',
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_requirements_project ON requirements(project_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_requirements_priority ON requirements(priority);
CREATE INDEX idx_requirements_tags ON requirements USING GIN(tags);

-- ============================================
-- 3. TEST CASES
-- ============================================
CREATE TABLE test_cases (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    requirement_id  UUID NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    title           VARCHAR(500) NOT NULL,
    description     TEXT,
    test_type       test_type NOT NULL DEFAULT 'functional',
    priority        priority_level NOT NULL DEFAULT 'medium',
    preconditions   TEXT,
    steps           JSONB NOT NULL DEFAULT '[]',    -- [{step_number, action, expected_result}]
    expected_result TEXT,
    tags            TEXT[] DEFAULT '{}',
    is_automated    BOOLEAN NOT NULL DEFAULT FALSE,
    risk_score      FLOAT DEFAULT 0.0,              -- 0.0 to 1.0
    ai_generated    BOOLEAN NOT NULL DEFAULT FALSE,
    ai_confidence   FLOAT DEFAULT 0.0,
    version         INTEGER NOT NULL DEFAULT 1,
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_test_cases_requirement ON test_cases(requirement_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_test_cases_type ON test_cases(test_type);
CREATE INDEX idx_test_cases_priority ON test_cases(priority);
CREATE INDEX idx_test_cases_risk ON test_cases(risk_score DESC);
CREATE INDEX idx_test_cases_tags ON test_cases USING GIN(tags);

-- ============================================
-- 4. EXECUTIONS
-- ============================================
CREATE TABLE executions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    environment     VARCHAR(100),   -- 'staging', 'production', 'dev'
    trigger_source  VARCHAR(100),   -- 'manual', 'ci_cd', 'scheduled'
    build_number    VARCHAR(100),
    branch          VARCHAR(200),
    started_at      TIMESTAMPTZ,
    finished_at     TIMESTAMPTZ,
    total_tests     INTEGER NOT NULL DEFAULT 0,
    passed          INTEGER NOT NULL DEFAULT 0,
    failed          INTEGER NOT NULL DEFAULT 0,
    skipped         INTEGER NOT NULL DEFAULT 0,
    error_count     INTEGER NOT NULL DEFAULT 0,
    pass_rate       FLOAT GENERATED ALWAYS AS (
        CASE WHEN total_tests > 0 THEN (passed::FLOAT / total_tests) * 100 ELSE 0 END
    ) STORED,
    duration_ms     BIGINT,
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_executions_project ON executions(project_id);
CREATE INDEX idx_executions_started ON executions(started_at DESC);
CREATE INDEX idx_executions_pass_rate ON executions(pass_rate);

-- ============================================
-- 5. RESULTS
-- ============================================
CREATE TABLE results (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id    UUID NOT NULL REFERENCES executions(id) ON DELETE CASCADE,
    test_case_id    UUID REFERENCES test_cases(id) ON DELETE SET NULL,
    test_name       VARCHAR(500) NOT NULL,
    status          execution_status NOT NULL,
    duration_ms     BIGINT,
    error_message   TEXT,
    stack_trace     TEXT,
    logs            TEXT,
    screenshot_url  VARCHAR(500),
    retry_count     INTEGER NOT NULL DEFAULT 0,
    is_flaky        BOOLEAN NOT NULL DEFAULT FALSE,
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_results_execution ON results(execution_id);
CREATE INDEX idx_results_test_case ON results(test_case_id);
CREATE INDEX idx_results_status ON results(status);
CREATE INDEX idx_results_flaky ON results(is_flaky) WHERE is_flaky = TRUE;

-- ============================================
-- 6. BUGS
-- ============================================
CREATE TABLE bugs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    test_case_id    UUID REFERENCES test_cases(id) ON DELETE SET NULL,
    result_id       UUID REFERENCES results(id) ON DELETE SET NULL,
    title           VARCHAR(500) NOT NULL,
    description     TEXT NOT NULL,
    severity        bug_severity NOT NULL DEFAULT 'major',
    status          bug_status NOT NULL DEFAULT 'open',
    jira_issue_key  VARCHAR(50),
    jira_issue_url  VARCHAR(500),
    root_cause      TEXT,
    fix_suggestion  TEXT,
    ai_generated    BOOLEAN NOT NULL DEFAULT FALSE,
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_bugs_project ON bugs(project_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_bugs_test_case ON bugs(test_case_id);
CREATE INDEX idx_bugs_severity ON bugs(severity);
CREATE INDEX idx_bugs_status ON bugs(status);
CREATE INDEX idx_bugs_jira ON bugs(jira_issue_key) WHERE jira_issue_key IS NOT NULL;

-- ============================================
-- 7. AI INSIGHTS (Polymorphic)
-- ============================================
CREATE TABLE ai_insights (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    entity_type     VARCHAR(50) NOT NULL,   -- 'requirement', 'test_case', 'execution', 'result'
    entity_id       UUID NOT NULL,
    insight_type    insight_type NOT NULL,
    title           VARCHAR(500) NOT NULL,
    content         JSONB NOT NULL,         -- Structured insight data
    confidence      FLOAT NOT NULL DEFAULT 0.0,
    model_used      VARCHAR(100),
    prompt_tokens   INTEGER,
    completion_tokens INTEGER,
    latency_ms      INTEGER,
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_dismissed    BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX idx_insights_project ON ai_insights(project_id);
CREATE INDEX idx_insights_entity ON ai_insights(entity_type, entity_id);
CREATE INDEX idx_insights_type ON ai_insights(insight_type);
CREATE INDEX idx_insights_confidence ON ai_insights(confidence DESC);
CREATE INDEX idx_insights_created ON ai_insights(created_at DESC);

-- ============================================
-- TRIGGERS: Auto-update updated_at
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_projects_updated BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_requirements_updated BEFORE UPDATE ON requirements
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_test_cases_updated BEFORE UPDATE ON test_cases
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_executions_updated BEFORE UPDATE ON executions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_bugs_updated BEFORE UPDATE ON bugs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
