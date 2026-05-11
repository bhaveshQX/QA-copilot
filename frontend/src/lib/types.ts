export interface Project {
  id: string;
  name: string;
  description?: string;
  status: string;
  repository_url?: string;
  jira_project_key?: string;
  created_at?: string;
  updated_at?: string;
}

export interface TestCase {
  id: string;
  requirement_id: string;
  title: string;
  description?: string;
  test_type: string;
  priority: string;
  preconditions?: string;
  steps: { step_number: number; action: string; expected_result: string }[];
  expected_result?: string;
  tags: string[];
  is_automated: boolean;
  risk_score: number;
  ai_generated: boolean;
  ai_confidence: number;
  version: number;
  created_at?: string;
}

export interface PipelineEvent {
  event: string;
  step: number;
  agent: string;
  status: string;
  data?: any;
  message: string;
}

export interface Execution {
  id: string;
  project_id: string;
  name: string;
  environment?: string;
  total_tests: number;
  passed: number;
  failed: number;
  skipped: number;
  pass_rate?: number;
  created_at?: string;
}

export interface AIInsight {
  id: string;
  project_id: string;
  entity_type: string;
  insight_type: string;
  title: string;
  content: any;
  confidence: number;
  created_at?: string;
}
