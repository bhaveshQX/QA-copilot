'use client';
import { useState, useRef } from 'react';
import { apiStream, apiFetch } from '@/lib/api';
import { useAppStore } from '@/store/appStore';
import { BarChart3, Microscope, RefreshCw, Send, AlertCircle, LayoutList, Bug, FileUp, Clipboard, FileText } from 'lucide-react';

export default function ReportsPage() {
  const { activeProject } = useAppStore();
  const [inputText, setInputText] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [pipelineEvents, setPipelineEvents] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [syncLoading, setSyncLoading] = useState<Record<number, boolean>>({});
  const [inputMode, setInputMode] = useState<'text' | 'file'>('text');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleAnalyze = async () => {
    setLoading(true);
    setAnalysis(null);
    setPipelineEvents([]);
    setError(null);

    const projectId = activeProject?.id || '00000000-0000-0000-0000-000000000000';

    try {
      if (inputMode === 'file' && file) {
        // Handle File Upload Analysis
        const formData = new FormData();
        formData.append('file', file);
        formData.append('project_id', projectId);

        // We use a custom fetch for FormData + Streaming
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/ai/analyze-report-file`, {
          method: 'POST',
          body: formData,
        });

        const reader = response.body?.getReader();
        const decoder = new TextDecoder();

        if (reader) {
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                try {
                  const event = JSON.parse(line.substring(6));
                  setPipelineEvents(prev => {
                    const existingIndex = prev.findIndex(p => p.agent === event.agent);
                    if (existingIndex > -1) {
                      const newEvents = [...prev];
                      newEvents[existingIndex] = event;
                      return newEvents;
                    }
                    return [...prev, event];
                  });
                  if (event.event === 'pipeline_complete' && event.data) {
                    setAnalysis(event.data.analysis || event.data);
                  }
                  if (event.event === 'step_error') {
                    setError(event.message);
                  }
                } catch (e) {}
              }
            }
          }
        }
      } else {
        // Handle Text/JSON Analysis
        let payload: any = { project_id: projectId };
        let endpoint = '/ai/analyze-report';

        try {
          // Check if it's JSON results
          const results = JSON.parse(inputText);
          payload.results = results;
        } catch {
          // If not JSON, use flexible analysis
          endpoint = '/ai/analyze-report-file'; // Re-using the same backend logic for flexible text
          // Actually, I should probably have a dedicated text endpoint or use Form data
          const formData = new FormData();
          const textBlob = new Blob([inputText], { type: 'text/plain' });
          formData.append('file', textBlob, 'report.txt');
          formData.append('project_id', projectId);
          
          // Trigger the same logic as file upload
          return handleAnalyzeWithFormData(formData);
        }

        await apiStream(endpoint, payload, (event: any) => {
          setPipelineEvents(prev => {
            const existingIndex = prev.findIndex(p => p.agent === event.agent);
            if (existingIndex > -1) {
              const newEvents = [...prev];
              newEvents[existingIndex] = event;
              return newEvents;
            }
            return [...prev, event];
          });
          if (event.event === 'pipeline_complete' && event.data) {
            setAnalysis(event.data.analysis || event.data);
          }
        });
      }
    } catch (err: any) {
      setError("Failed to process report. Check if the file format is supported.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeWithFormData = async (formData: FormData) => {
     try {
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/ai/analyze-report-file`, {
          method: 'POST',
          body: formData,
        });
        const reader = response.body?.getReader();
        const decoder = new TextDecoder();
        if (reader) {
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                try {
                  const event = JSON.parse(line.substring(6));
                  setPipelineEvents(prev => {
                    const existingIndex = prev.findIndex(p => p.agent === event.agent);
                    if (existingIndex > -1) {
                      const newEvents = [...prev];
                      newEvents[existingIndex] = event;
                      return newEvents;
                    }
                    return [...prev, event];
                  });
                  if (event.event === 'pipeline_complete' && event.data) {
                    setAnalysis(event.data.analysis || event.data);
                  }
                } catch (e) {}
              }
            }
          }
        }
     } catch (e) {
       setError("Flexible analysis failed.");
     } finally {
       setLoading(false);
     }
  };

  const handleSyncToJira = async (cluster: any, index: number) => {
    setSyncLoading(prev => ({ ...prev, [index]: true }));
    try {
      await apiFetch('/ai/create-bugs', {
        method: 'POST',
        body: JSON.stringify({
          project_id: activeProject?.id || '00000000-0000-0000-0000-000000000000',
          failures: [cluster],
          auto_create_jira: true,
        }),
      });
      alert(`Bug synced to Jira: ${cluster.name}`);
    } catch (err) {
      alert("Jira sync failed.");
    } finally {
      setSyncLoading(prev => ({ ...prev, [index]: false }));
    }
  };

  return (
    <div className="page-container">
      <div className="page-header" style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 32 }}>
        <BarChart3 size={32} className="text-primary-light" />
        <div>
          <h1 className="page-title" style={{ marginBottom: 0 }}>Report Analysis</h1>
          <p className="page-subtitle">Analyze execution results from JSON, PDF, Excel, or raw logs</p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 360px', gap: 24 }}>
        <div>
          {/* Input Mode Selector */}
          <div style={{ display: 'flex', gap: 12, marginBottom: 20 }}>
            <button 
              className={`btn ${inputMode === 'text' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => setInputMode('text')}
              style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}
            >
              <Clipboard size={18} /> Paste Text / JSON
            </button>
            <button 
              className={`btn ${inputMode === 'file' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => setInputMode('file')}
              style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}
            >
              <FileUp size={18} /> Upload Report File
            </button>
          </div>

          <div className="card" style={{ marginBottom: 24 }}>
            {inputMode === 'text' ? (
              <>
                <label className="input-label" style={{ marginBottom: 12, display: 'block' }}>Report Content / Execution Logs</label>
                <textarea 
                  className="input textarea" 
                  placeholder="Paste test results JSON or raw execution logs here..."
                  value={inputText} 
                  onChange={(e) => { setInputText(e.target.value); setError(null); }} 
                  style={{ minHeight: 250, fontFamily: 'monospace', fontSize: 13 }} 
                />
              </>
            ) : (
              <div 
                style={{ 
                  height: 250, border: '2px dashed var(--border-primary)', borderRadius: 12,
                  display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                  background: 'rgba(255,255,255,0.02)', cursor: 'pointer'
                }}
                onClick={() => fileInputRef.current?.click()}
              >
                <FileText size={48} style={{ color: 'var(--text-muted)', marginBottom: 16 }} />
                <div style={{ fontWeight: 600 }}>{file ? file.name : 'Click to select report file'}</div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 8 }}>Supports PDF, Excel (.xlsx), and Text files</div>
                <input 
                  type="file" 
                  ref={fileInputRef} 
                  hidden 
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  accept=".pdf,.xlsx,.xls,.txt,.log,.json"
                />
              </div>
            )}
            
            {error && (
              <div style={{ marginTop: 16, padding: 12, borderRadius: 8, background: 'rgba(244, 63, 94, 0.1)', color: '#f43f5e', fontSize: 13, display: 'flex', alignItems: 'center', gap: 8 }}>
                <AlertCircle size={16} /> {error}
              </div>
            )}

            <div style={{ display: 'flex', gap: 12, marginTop: 20 }}>
              <button 
                className="btn btn-primary" 
                onClick={handleAnalyze} 
                disabled={loading || (inputMode === 'text' ? !inputText.trim() : !file)}
                style={{ padding: '12px 24px', display: 'flex', alignItems: 'center', gap: 8 }}
              >
                {loading ? <RefreshCw size={18} className="spinner" /> : <Microscope size={18} />}
                {loading ? 'AI Analyzing...' : 'Analyze Report'}
              </button>
            </div>
          </div>

          {analysis && (
            <div className="animate-fade-in">
              <div className="card" style={{ marginBottom: 24, borderLeft: '4px solid var(--primary)' }}>
                <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <LayoutList size={18} /> Executive Summary
                </h3>
                <p style={{ color: 'var(--text-secondary)', lineHeight: 1.7, fontSize: 14 }}>{analysis.summary}</p>
                <div style={{ display: 'flex', gap: 16, marginTop: 16 }}>
                  <span className="badge badge-rose">{analysis.total_failures || 0} Failures</span>
                  <span className="badge badge-amber">{analysis.clusters?.length || 0} Clusters</span>
                </div>
              </div>

              {analysis.clusters?.length > 0 && (
                <div style={{ display: 'grid', gap: 16 }}>
                  {analysis.clusters.map((c: any, i: number) => (
                    <div key={i} className="card card-glow">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                        <div>
                          <h4 style={{ fontSize: 16, fontWeight: 700 }}>{c.name}</h4>
                          <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 4 }}>{c.root_cause}</p>
                        </div>
                        <span className={`badge ${c.severity === 'critical' ? 'badge-rose' : 'badge-amber'}`}>{c.severity}</span>
                      </div>
                      <div style={{ marginTop: 16, paddingTop: 16, borderTop: '1px solid var(--border-primary)', display: 'flex', justifyContent: 'flex-end' }}>
                        <button className="btn btn-secondary btn-sm" onClick={() => handleSyncToJira(c, i)} disabled={syncLoading[i]} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          {syncLoading[i] ? <RefreshCw size={14} className="spinner" /> : <Bug size={14} />}
                          {syncLoading[i] ? 'Syncing...' : 'Sync to Jira'}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Pipeline Sidebar */}
        <div style={{ position: 'sticky', top: 24, height: 'fit-content' }}>
          <div className="card" style={{ background: 'var(--bg-secondary)' }}>
            <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 16, textTransform: 'uppercase' }}>Analysis Pipeline</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {pipelineEvents.length === 0 && (
                <div style={{ textAlign: 'center', padding: '20px 0', color: 'var(--text-muted)', fontSize: 13 }}>
                  Waiting for report input...
                </div>
              )}
              {pipelineEvents.map((ev, i) => (
                <div key={i} className="animate-fade-in" style={{ display: 'flex', gap: 12 }}>
                  <div style={{ 
                    width: 20, height: 20, borderRadius: '50%', 
                    background: ev.status === 'completed' ? 'var(--accent-emerald)' : 'var(--primary)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 10
                  }}>
                    {ev.status === 'completed' ? '✓' : '•'}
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
