'use client';
import { useState, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import { useAppStore } from '@/store/appStore';
import { apiStream, apiFetch } from '@/lib/api';
import { PipelineEvent } from '@/lib/types';
import { FlaskConical, Rocket, Trash2, CheckCircle2, ChevronRight, Info, AlertCircle, Link, RefreshCw, Download, FileSpreadsheet, FileJson } from 'lucide-react';
import * as XLSX from 'xlsx';

import { Suspense } from 'react';

function GenerateContent() {
  const { pipelineEvents, addPipelineEvent, clearPipeline, pipelineRunning, setPipelineRunning, activeProject } = useAppStore();
  const [testCases, setTestCases] = useState<any[]>([]);
  const [error, setError] = useState('');
  const [jiraKey, setJiraKey] = useState<string | null>(null);
  const [requirement, setRequirement] = useState('');
  const [loadingContext, setLoadingContext] = useState(false);
  const searchParams = useSearchParams();

  useEffect(() => {
    const jk = searchParams.get('jira_key');
    if (jk) {
      setJiraKey(jk);
      fetchFullJiraContext(jk);
    } else {
      const prefilledReq = searchParams.get('requirement');
      if (prefilledReq) setRequirement(decodeURIComponent(prefilledReq));
    }
  }, [searchParams]);

  const fetchFullJiraContext = async (key: string) => {
    setLoadingContext(true);
    try {
      const res = await apiFetch(`/jira/issue/${key}`);
      if (res.success && res.issue?.fields) {
        const fields = res.issue.fields;
        const summary = fields.summary;
        const rawDesc = fields.description;

        // ADF to Text converter
        const extractText = (node: any): string => {
          if (!node) return '';
          if (typeof node === 'string') return node;
          if (Array.isArray(node)) return node.map(n => extractText(n)).join(' ');
          if (node.type === 'text') return node.text || '';
          if (node.content) return extractText(node.content);
          return '';
        };

        const description = typeof rawDesc === 'string' ? rawDesc : extractText(rawDesc);
        
        setRequirement(
          `JIRA ISSUE: ${key}\n` +
          `SUMMARY: ${summary}\n` +
          `DESCRIPTION: ${description || 'No description provided.'}`
        );
      }
    } catch (err) {
      console.error("Failed to fetch full Jira context:", err);
    } finally {
      setLoadingContext(false);
    }
  };

  const handleGenerate = async () => {
    if (!requirement.trim()) return;
    
    setTestCases([]);
    setError('');
    clearPipeline();
    setPipelineRunning(true);

    try {
      await apiStream('/ai/generate-test-cases', {
        project_id: activeProject?.id || '00000000-0000-0000-0000-000000000000',
        requirement_text: requirement,
        jira_key: jiraKey,
        max_cases: 10,
      }, (event: PipelineEvent) => {
        addPipelineEvent(event);
        if (event.event === 'pipeline_complete' && event.data) {
          setTestCases(event.data.final_result?.test_cases || []);
          setPipelineRunning(false);
        }
        if (event.event === 'step_error') {
          setError(event.message || "An error occurred.");
          setPipelineRunning(false);
        }
      });
    } catch (err: any) {
      setError("Failed to connect to AI backend.");
      setPipelineRunning(false);
    }
  };

  const exportToExcel = () => {
    if (testCases.length === 0) return;

    const data = testCases.map(tc => ({
      Title: tc.title,
      Priority: tc.priority,
      Description: tc.description,
      Steps: tc.steps?.map((s: any, i: number) => `${i+1}. ${s.action} -> ${s.expected_result}`).join('\n')
    }));

    const worksheet = XLSX.utils.json_to_sheet(data);
    const workbook = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(workbook, worksheet, "Test Cases");
    XLSX.writeFile(workbook, `TestCases_${jiraKey || 'Export'}.xlsx`);
  };

  const exportToJSON = () => {
    if (testCases.length === 0) return;
    const blob = new Blob([JSON.stringify(testCases, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `TestCases_${jiraKey || 'Export'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="page-container">
      <div className="page-header" style={{ marginBottom: 32, display: 'flex', alignItems: 'center', gap: 16 }}>
        <FlaskConical size={32} className="text-primary-light" />
        <div>
          <h1 className="page-title" style={{ marginBottom: 0 }}>Generate Test Cases</h1>
          <p className="page-subtitle">Transform requirements or Jira issues into high-quality test suites</p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 360px', gap: 24 }}>
        {/* Left: Input */}
        <div>
          <div className="card" style={{ marginBottom: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <label className="input-label" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Info size={16} /> Feature Requirements / Jira Context
              </label>
              {jiraKey && (
                <span className={`badge ${loadingContext ? 'badge-ghost' : 'badge-cyan'} animate-fade-in`} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  {loadingContext ? <RefreshCw size={12} className="spinner" /> : <Link size={12} />}
                  {loadingContext ? 'Fetching Jira Data...' : `Linked: ${jiraKey}`}
                </span>
              )}
            </div>
            <textarea
              className="input textarea"
              placeholder="Paste requirements or describe the feature here..."
              value={requirement}
              onChange={(e) => setRequirement(e.target.value)}
              style={{ minHeight: 250, fontFamily: 'monospace', fontSize: 13, lineHeight: 1.6 }}
              disabled={loadingContext}
            />

            <div style={{ marginTop: 20, display: 'flex', gap: 12 }}>
              <button 
                className="btn btn-primary" 
                onClick={handleGenerate} 
                disabled={pipelineRunning || !requirement.trim() || loadingContext}
                style={{ padding: '12px 24px', display: 'flex', alignItems: 'center', gap: 8 }}
              >
                {pipelineRunning ? <RefreshCw size={18} className="spinner" /> : <Rocket size={18} />}
                {pipelineRunning ? 'Generating...' : 'Start AI Generation'}
              </button>
              <button 
                className="btn btn-ghost" 
                onClick={() => { setRequirement(''); setJiraKey(null); }}
                disabled={pipelineRunning}
                style={{ display: 'flex', alignItems: 'center', gap: 8 }}
              >
                <Trash2 size={18} /> Clear
              </button>
            </div>
          </div>

          {/* Error Message */}
          {error && (
            <div className="card" style={{ background: 'rgba(244, 63, 94, 0.05)', border: '1px solid rgba(244, 63, 94, 0.2)', marginBottom: 24, color: 'var(--accent-rose)' }}>
              <strong>Error:</strong> {error}
            </div>
          )}

          {/* Results Section */}
          {testCases.length > 0 && (
            <div className="animate-fade-in">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                <h2 style={{ fontSize: 18, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <CheckCircle2 size={20} className="text-emerald" /> Generated Test Cases <span className="badge badge-emerald">{testCases.length}</span>
                </h2>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button className="btn btn-secondary btn-sm" onClick={exportToExcel} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <FileSpreadsheet size={14} /> Export Excel
                  </button>
                  <button className="btn btn-ghost btn-sm" onClick={exportToJSON} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <FileJson size={14} /> JSON
                  </button>
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                {testCases.map((tc, i) => (
                  <div key={i} className="card card-glow">
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
                      <h3 style={{ fontSize: 15, fontWeight: 700 }}>{tc.title}</h3>
                      <span className={`badge ${tc.priority === 'high' ? 'badge-rose' : 'badge-cyan'}`}>{tc.priority}</span>
                    </div>
                    <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 12 }}>{tc.description}</p>
                    <div style={{ background: 'var(--bg-tertiary)', padding: 12, borderRadius: 8 }}>
                      <div style={{ fontSize: 11, fontWeight: 800, textTransform: 'uppercase', marginBottom: 8, color: 'var(--text-muted)' }}>Steps</div>
                      {tc.steps?.map((step: any, j: number) => (
                        <div key={j} style={{ fontSize: 12, marginBottom: 4 }}>
                          {j + 1}. {step.action} → <span style={{ color: 'var(--accent-emerald)' }}>{step.expected_result}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right: Pipeline Progress */}
        <div style={{ position: 'sticky', top: 24, height: 'fit-content' }}>
          <div className="card" style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-primary)' }}>
            <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 16, textTransform: 'uppercase', letterSpacing: '0.05em' }}>AI Agent Pipeline</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {pipelineEvents.length === 0 && (
                <div style={{ fontSize: 13, color: 'var(--text-muted)', padding: '20px 0', textAlign: 'center' }}>
                  Start generation to see AI agents in action
                </div>
              )}
              {pipelineEvents.map((ev, i) => (
                <div key={i} className="animate-fade-in" style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                  <div style={{ 
                    width: 24, height: 24, borderRadius: '50%', 
                    background: ev.status === 'completed' ? 'var(--accent-emerald)' : 'var(--primary)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, flexShrink: 0
                  }}>
                    {ev.status === 'completed' ? '✓' : ev.step}
                  </div>
                  <div>
                    <div style={{ fontSize: 13, fontWeight: 600 }}>{ev.agent}</div>
                    <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>{ev.message}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function GeneratePage() {
  return (
    <Suspense fallback={
      <div className="page-container" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '60vh' }}>
        <RefreshCw className="spinner text-primary" size={48} />
      </div>
    }>
      <GenerateContent />
    </Suspense>
  );
}

