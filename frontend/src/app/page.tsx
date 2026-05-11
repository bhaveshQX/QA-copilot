'use client';
import { useState, useEffect } from 'react';
import { apiFetch } from '@/lib/api';
import { 
  FolderRoot, 
  FlaskConical, 
  CheckCircle2, 
  Lightbulb, 
  TrendingUp, 
  Search, 
  Activity,
  Bug
} from 'lucide-react';

export default function Dashboard() {
  const [stats, setStats] = useState({
    projects: 0, test_cases: 0, pass_rate: 0, insights: 0,
  });
  const [projects, setProjects] = useState<any[]>([]);
  const [insights, setInsights] = useState<any[]>([]);
  const [jiraIssues, setJiraIssues] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [backendOnline, setBackendOnline] = useState(false);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      const [statsRes, projRes, insightRes, jiraRes] = await Promise.all([
        apiFetch('/projects/stats/dashboard'),
        apiFetch('/projects'),
        apiFetch('/ai/insights?project_id=00000000-0000-0000-0000-000000000000&limit=10').catch(() => ({ insights: [] })),
        apiFetch('/jira/issues?limit=5').catch(() => ({ issues: [] })),
      ]);
      
      setProjects(projRes.projects || []);
      setInsights(insightRes.insights || []);
      setJiraIssues(jiraRes.issues || []);
      
      setStats({
        projects: statsRes.projects,
        test_cases: statsRes.test_cases,
        pass_rate: statsRes.pass_rate,
        insights: statsRes.insights,
      });
      setBackendOnline(true);
    } catch (err) {
      console.error("Dashboard data load failed:", err);
      setBackendOnline(false);
    } finally {
      setLoading(false);
    }
  };

  const statConfig = [
    { label: 'Total Projects', value: String(stats.projects), icon: FolderRoot, color: '#8b5cf6' },
    { label: 'Test Cases', value: String(stats.test_cases), icon: FlaskConical, color: '#06b6d4' },
    { label: 'Pass Rate', value: `${stats.pass_rate}%`, icon: CheckCircle2, color: '#10b981' },
    { label: 'AI Insights', value: String(stats.insights), icon: Lightbulb, color: '#f59e0b' },
  ];

  return (
    <div className="page-container">
      <div className="page-header" style={{ marginBottom: 32 }}>
        <h1 className="page-title">Dashboard</h1>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 6 }}>
          <p className="page-subtitle">AI-powered testing intelligence overview</p>
          {!loading && (
            <span className={`badge ${backendOnline ? 'badge-emerald' : 'badge-rose'}`}>
              {backendOnline ? '● System Online' : '○ Connection Error'}
            </span>
          )}
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid-stats" style={{ marginBottom: 32 }}>
        {statConfig.map((stat, i) => (
          <div key={i} className="card card-glow stat-card animate-fade-in"
            style={{ animationDelay: `${i * 80}ms`, animationFillMode: 'both' }}>
            <div className="stat-icon" style={{ background: `${stat.color}15`, color: stat.color, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <stat.icon size={22} />
            </div>
            <div className="stat-value" style={{ color: stat.color }}>{loading ? '...' : stat.value}</div>
            <div className="stat-label">{stat.label}</div>
          </div>
        ))}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
        {/* Recent Activity (Live from Insights) */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <h2 style={{ fontSize: 18, fontWeight: 700 }}>AI Activity Feed</h2>
              <button className="btn btn-ghost btn-sm" onClick={loadDashboardData}>Refresh</button>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 0 }}>
              {insights.length > 0 ? (
                insights.map((item: any, i: number) => (
                  <div key={item.id} style={{
                    display: 'flex', alignItems: 'flex-start', gap: 14,
                    padding: '14px 0',
                    borderBottom: i < insights.length - 1 ? '1px solid var(--border-primary)' : 'none',
                  }}>
                    <div style={{
                      width: 8, height: 8, borderRadius: '50%', marginTop: 6, flexShrink: 0,
                      background: 'var(--accent-emerald)',
                    }} />
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 14, fontWeight: 600 }}>{item.title}</div>
                      <div style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 2 }}>{item.insight_type}</div>
                      <div style={{ display: 'flex', gap: 8, marginTop: 6 }}>
                        <span className="badge badge-cyan" style={{ padding: '2px 8px', fontSize: 11 }}>{item.model_used || 'AI'}</span>
                        <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                          {new Date(item.created_at).toLocaleTimeString()}
                        </span>
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <div style={{ padding: '40px 0', textAlign: 'center', color: 'var(--text-muted)' }}>
                  {loading ? 'Loading activity...' : 'No recent AI activity found.'}
                </div>
              )}
            </div>
          </div>

          {/* Jira Issues Card */}
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <h2 style={{ fontSize: 18, fontWeight: 700 }}>Recent Jira Issues</h2>
              <span className="badge badge-primary">{jiraIssues.length} total</span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {jiraIssues.length > 0 ? (
                jiraIssues.map((issue: any) => (
                  <a key={issue.key} href={issue.url} target="_blank" rel="noopener noreferrer" 
                    className="card-glow"
                    style={{ 
                      padding: '12px 16px', borderRadius: 10, background: 'var(--bg-tertiary)',
                      border: '1px solid var(--border-primary)', textDecoration: 'none',
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center'
                    }}>
                    <div>
                      <div style={{ fontSize: 11, fontWeight: 800, color: 'var(--primary-light)' }}>{issue.key}</div>
                      <div style={{ fontSize: 14, fontWeight: 600, color: 'var(--text-primary)', marginTop: 2 }}>{issue.summary}</div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <span className={`badge ${issue.status === 'Done' ? 'badge-emerald' : 'badge-amber'}`} style={{ fontSize: 10 }}>{issue.status}</span>
                      <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 4 }}>{issue.priority}</div>
                    </div>
                  </a>
                ))
              ) : (
                <div style={{ padding: '30px 0', textAlign: 'center', color: 'var(--text-muted)', border: '1px dashed var(--border-primary)', borderRadius: 10 }}>
                  {loading ? 'Checking Jira...' : 'No live issues found. Configure Jira in .env'}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="card">
          <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 20 }}>Quick Actions</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <a href="/generate" className="btn btn-primary" style={{ justifyContent: 'flex-start', padding: '16px 20px', gap: 12 }}>
              <FlaskConical size={20} /> Generate Test Cases
            </a>
            <a href="/reports" className="btn btn-secondary" style={{ justifyContent: 'flex-start', padding: '16px 20px', gap: 12 }}>
              <TrendingUp size={20} /> Analyze Report
            </a>
            <a href="/debug" className="btn btn-secondary" style={{ justifyContent: 'flex-start', padding: '16px 20px', gap: 12 }}>
              <Search size={20} /> Debug Failure
            </a>
          </div>

          <div style={{ marginTop: 24 }}>
            <h3 style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-secondary)', marginBottom: 12 }}>AI Engine Status</h3>
            {['Generator', 'Reviewer', 'Coverage', 'Report Analyzer', 'Debug'].map((agent) => (
              <div key={agent} style={{
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                padding: '8px 0', borderBottom: '1px solid var(--border-primary)',
              }}>
                <span style={{ fontSize: 13 }}>{agent}</span>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <div style={{ width: 6, height: 6, borderRadius: '50%', background: backendOnline ? 'var(--accent-emerald)' : 'var(--accent-rose)' }} />
                  <span style={{ fontSize: 12, color: backendOnline ? 'var(--accent-emerald)' : 'var(--accent-rose)' }}>
                    {backendOnline ? 'Ready' : 'Offline'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
