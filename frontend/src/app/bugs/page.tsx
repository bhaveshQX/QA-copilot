'use client';
import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { apiFetch } from '@/lib/api';
import { useAppStore } from '@/store/appStore';
import { Bug, Search, RefreshCw, FlaskConical, ExternalLink, AlertTriangle, Ghost } from 'lucide-react';

export default function BugsPage() {
  const router = useRouter();
  const { 
    jiraProjects, setJiraProjects, 
    selectedJiraProject, setSelectedJiraProject,
    jiraIssues, setJiraIssues 
  } = useAppStore();

  const [filteredIssues, setFilteredIssues] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [projectsLoading, setProjectsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    if (jiraProjects.length === 0) {
      loadInitialData();
    } else {
      setFilteredIssues(jiraIssues);
    }
  }, []);

  useEffect(() => {
    if (searchQuery.trim() === '') {
      setFilteredIssues(jiraIssues);
    } else {
      const q = searchQuery.toLowerCase();
      setFilteredIssues(jiraIssues.filter(i => 
        i.key.toLowerCase().includes(q) || 
        i.summary.toLowerCase().includes(q)
      ));
    }
  }, [searchQuery, jiraIssues]);

  const loadInitialData = async () => {
    setProjectsLoading(true);
    try {
      const res = await apiFetch('/jira/projects');
      if (res.success && res.projects?.length > 0) {
        setJiraProjects(res.projects);
        const defaultKey = res.projects[0].key;
        setSelectedJiraProject(defaultKey);
        loadJiraIssues(defaultKey);
      } else {
        setProjectsLoading(false);
      }
    } catch (err) {
      setError("Unable to fetch Jira projects. Check your .env configuration.");
    } finally {
      setProjectsLoading(false);
    }
  };

  const loadJiraIssues = async (key: string = selectedJiraProject) => {
    if (!key) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch(`/jira/issues?project_key=${key}&limit=50`);
      if (res.success) {
        setJiraIssues(res.issues || []);
        setFilteredIssues(res.issues || []);
      } else {
        setError("Failed to fetch issues for this project.");
      }
    } catch (err) {
      setError("Connection lost. Please refresh the page.");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateTests = (issue: any) => {
    router.push(`/generate?requirement=${encodeURIComponent(issue.summary)}&jira_key=${issue.key}`);
  };

  return (
    <div className="page-container">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8 }}>
            <Bug className="text-primary-light" size={32} />
            <h1 className="page-title" style={{ marginBottom: 0 }}>Jira Issues</h1>
          </div>
          <p className="page-subtitle">Persistent session sync with your Atlassian Jira board</p>
        </div>
        <div style={{ display: 'flex', gap: 12 }}>
          <div className="card-glow" style={{ padding: '2px 4px', borderRadius: 12, background: 'var(--bg-secondary)', border: '1px solid var(--border-primary)', display: 'flex', alignItems: 'center' }}>
             <span style={{ paddingLeft: 12, paddingRight: 8, color: 'var(--text-muted)' }}>
               <Search size={16} />
             </span>
             <input 
              className="input-inline"
              placeholder="Search issues..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{ background: 'transparent', border: 'none', padding: '8px 4px', width: 200, fontSize: 13 }}
             />
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, background: 'var(--bg-secondary)', padding: '6px 16px', borderRadius: 12, border: '1px solid var(--border-primary)' }}>
            <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 800, textTransform: 'uppercase' }}>Project</span>
            {projectsLoading ? (
              <RefreshCw className="spinner" size={14} />
            ) : (
              <select 
                value={selectedJiraProject} 
                onChange={(e) => {
                  setSelectedJiraProject(e.target.value);
                  loadJiraIssues(e.target.value);
                }}
                style={{ background: 'transparent', border: 'none', color: 'var(--primary-light)', fontWeight: 700, cursor: 'pointer', outline: 'none', fontSize: 14 }}
              >
                {jiraProjects.map(p => (
                  <option key={p.id} value={p.key}>{p.name}</option>
                ))}
              </select>
            )}
          </div>
          <button className="btn btn-ghost" onClick={() => loadJiraIssues()} disabled={loading} style={{ padding: 8 }}>
            <RefreshCw size={18} className={loading ? 'spinner' : ''} />
          </button>
        </div>
      </div>

      {error && (
        <div className="card" style={{ background: 'rgba(244, 63, 94, 0.05)', border: '1px solid rgba(244, 63, 94, 0.2)', marginBottom: 24 }}>
          <div style={{ display: 'flex', gap: 12, alignItems: 'center', color: 'var(--accent-rose)' }}>
            <AlertTriangle size={20} />
            <div>{error}</div>
          </div>
        </div>
      )}

      {loading ? (
        <div style={{ display: 'grid', gap: 12 }}>
          {[1, 2, 3, 4, 5].map(i => (
            <div key={i} className="card skeleton" style={{ height: 85, opacity: 1 - i * 0.1 }} />
          ))}
        </div>
      ) : (
        <div className="table-container animate-fade-in" style={{ marginTop: 24 }}>
          <table className="table">
            <thead>
              <tr>
                <th style={{ width: 100 }}>Key</th>
                <th>Issue Summary</th>
                <th>Status</th>
                <th>Priority</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredIssues.length > 0 ? (
                filteredIssues.map((issue) => (
                  <tr key={issue.key}>
                    <td>
                      <a href={issue.url} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--primary-light)', fontWeight: 800, textDecoration: 'none' }}>
                        {issue.key}
                      </a>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{issue.summary}</div>
                    </td>
                    <td>
                      <span className={`badge ${
                        issue.status === 'Done' ? 'badge-emerald' : 
                        issue.status === 'In Progress' ? 'badge-primary' : 'badge-amber'
                      }`}>
                        {issue.status}
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <div style={{ width: 8, height: 8, borderRadius: '50%', background: 
                          issue.priority === 'Highest' || issue.priority === 'High' ? 'var(--accent-rose)' :
                          issue.priority === 'Medium' ? 'var(--accent-amber)' : 'var(--accent-emerald)'
                        }} />
                        {issue.priority}
                      </div>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
                        <button className="btn btn-emerald btn-sm" onClick={() => handleGenerateTests(issue)} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                          <FlaskConical size={14} /> Generate Tests
                        </button>
                        <a href={issue.url} target="_blank" rel="noopener noreferrer" className="btn btn-ghost btn-sm" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                          <ExternalLink size={14} /> Open
                        </a>
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={5} style={{ textAlign: 'center', padding: '100px 0', color: 'var(--text-muted)' }}>
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16 }}>
                      <Ghost size={48} />
                      <div style={{ fontSize: 16, fontWeight: 600 }}>{jiraProjects.length === 0 ? "No Projects Loaded" : `No issues found matching "${searchQuery}"`}</div>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
