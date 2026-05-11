'use client';
import { useState } from 'react';
import { apiFetch } from '@/lib/api';
import { useAppStore } from '@/store/appStore';
import { Search, Bug, Code, FileText, AlertTriangle, Cpu, Terminal, RefreshCw } from 'lucide-react';

export default function DebugPage() {
  const { activeProject } = useAppStore();
  const [logs, setLogs] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [stackTrace, setStackTrace] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDebug = async () => {
    if (!logs.trim()) return;
    setLoading(true);
    setResult(null);
    setError(null);
    
    try {
      const res = await apiFetch('/ai/debug', {
        method: 'POST',
        body: JSON.stringify({
          project_id: activeProject?.id || '00000000-0000-0000-0000-000000000000',
          error_message: errorMsg,
          stack_trace: stackTrace,
          logs: logs,
        }),
      });
      if (res.debug) {
        setResult(res.debug);
      } else {
        setError("AI was unable to generate a debug analysis. Please check your logs.");
      }
    } catch (err: any) {
      setError("Failed to connect to debug agent. Ensure backend is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container">
      <div className="page-header" style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
        <Search size={32} className="text-primary-light" />
        <div>
          <h1 className="page-title" style={{ marginBottom: 0 }}>Debug Assistant</h1>
          <p className="page-subtitle">AI-powered root cause analysis and fix suggestions</p>
        </div>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
        <div className="card">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div>
              <label className="input-label" style={{ marginBottom: 6, display: 'block' }}>Error Message (Optional)</label>
              <input className="input" placeholder="e.g., NullPointerException at line 42" value={errorMsg} onChange={(e) => setErrorMsg(e.target.value)} />
            </div>
            <div>
              <label className="input-label" style={{ marginBottom: 6, display: 'block' }}>Stack Trace (Optional)</label>
              <textarea className="input textarea" placeholder="Paste stack trace here..." value={stackTrace} onChange={(e) => setStackTrace(e.target.value)} style={{ minHeight: 100, fontFamily: 'monospace' }} />
            </div>
            <div>
              <label className="input-label" style={{ marginBottom: 6, display: 'block' }}>Logs *</label>
              <textarea className="input textarea" placeholder="Paste application logs..." value={logs} onChange={(e) => setLogs(e.target.value)} style={{ minHeight: 140, fontFamily: 'monospace' }} />
            </div>

            {error && (
              <div style={{ padding: 12, borderRadius: 8, background: 'rgba(244, 63, 94, 0.1)', color: '#f43f5e', fontSize: 13 }}>
                ⚠️ {error}
              </div>
            )}

            <button className="btn btn-primary" onClick={handleDebug} disabled={loading || !logs.trim()} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              {loading ? <RefreshCw size={18} className="spinner" /> : <Bug size={18} />}
              {loading ? 'Analyzing...' : 'Analyze & Debug'}
            </button>
          </div>
        </div>
        
        <div>
          {!result && !loading && (
            <div className="card" style={{ textAlign: 'center', padding: '60px 20px', background: 'transparent', border: '1px dashed var(--border-primary)' }}>
              <div style={{ marginBottom: 16, opacity: 0.5, display: 'flex', justifyContent: 'center' }}>
                <Bug size={48} />
              </div>
              <h3 style={{ color: 'var(--text-secondary)' }}>Ready for Analysis</h3>
              <p style={{ color: 'var(--text-muted)', fontSize: 13, maxWidth: 250, margin: '8px auto 0' }}>Paste your logs on the left to start the AI debugging process.</p>
            </div>
          )}
          
          {loading && (
            <div className="card" style={{ textAlign: 'center', padding: '60px 20px' }}>
              <div className="spinner" style={{ width: 40, height: 40, borderWidth: 3, margin: '0 auto 16px' }} />
              <p style={{ color: 'var(--text-secondary)' }}>AI is tracing the root cause...</p>
              <p style={{ color: 'var(--text-muted)', fontSize: 12, marginTop: 8 }}>This usually takes 3-5 seconds</p>
            </div>
          )}
          
          {result && (
            <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <div className="card" style={{ borderLeft: '3px solid var(--accent-rose)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 12 }}>
                  <h3 style={{ fontSize: 16, fontWeight: 700 }}>Root Cause Analysis</h3>
                  <span className="badge badge-rose">{result.category}</span>
                </div>
                <p style={{ color: 'var(--text-secondary)', lineHeight: 1.7 }}>{result.root_cause}</p>
                <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
                  <span style={{ color: 'var(--text-muted)' }}>Confidence Score:</span>
                  <div style={{ width: 100, height: 6, borderRadius: 3, background: 'var(--bg-tertiary)' }}>
                    <div style={{ width: `${result.confidence * 100}%`, height: '100%', borderRadius: 3, background: 'var(--accent-emerald)' }} />
                  </div>
                  <span style={{ fontWeight: 700 }}>{(result.confidence * 100).toFixed(0)}%</span>
                </div>
              </div>

              {result.fix_suggestions?.length > 0 && (
                <div className="card">
                  <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>Proposed Fixes</h3>
                  {result.fix_suggestions.map((fix: any, i: number) => (
                    <div key={i} style={{ padding: 14, borderRadius: 10, marginBottom: 10, background: 'var(--bg-tertiary)', border: '1px solid var(--border-primary)' }}>
                      <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 8, display: 'flex', justifyContent: 'space-between' }}>
                        <span>{fix.description}</span>
                        <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{Math.round(fix.confidence * 100)}% Match</span>
                      </div>
                      {fix.code_snippet && (
                        <pre style={{ padding: 12, borderRadius: 8, background: 'var(--bg-primary)', fontSize: 12, color: 'var(--accent-cyan)', overflow: 'auto', fontFamily: 'monospace', marginTop: 8 }}>{fix.code_snippet}</pre>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {result.related_components?.length > 0 && (
                <div className="card">
                  <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12, color: 'var(--text-secondary)' }}>Affected Components</h3>
                  <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                    {result.related_components.map((c: string) => <span key={c} className="badge badge-primary">{c}</span>)}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
