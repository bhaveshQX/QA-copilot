'use client';
import { useState, useEffect } from 'react';
import { apiFetch } from '@/lib/api';
import { useAppStore } from '@/store/appStore';

export default function ProjectsPage() {
  const { setActiveProject } = useAppStore();
  const [projects, setProjects] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { loadProjects(); }, []);

  const loadProjects = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch('/projects');
      setProjects(res.projects || []);
    } catch (err) {
      setError("Failed to fetch projects. Ensure backend is running.");
      setProjects([]);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!newName.trim()) return;
    setCreating(true);
    setError(null);
    try {
      const res = await apiFetch('/projects', {
        method: 'POST',
        body: JSON.stringify({ name: newName, description: newDesc }),
      });
      setProjects(prev => [res.project, ...prev]);
      setNewName(''); setNewDesc(''); setShowCreate(false);
    } catch (err) {
      setError("Failed to create project. Please try again.");
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm("Are you sure you want to delete this project? All associated data will be lost.")) return;
    try {
      await apiFetch(`/projects/${id}`, { method: 'DELETE' });
      setProjects(prev => prev.filter(p => p.id !== id));
    } catch (err) {
      alert("Failed to delete project.");
    }
  };

  return (
    <div className="page-container">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1 className="page-title">📁 Projects</h1>
          <p className="page-subtitle">Centralized management of your AI testing environments</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowCreate(!showCreate)}>
          {showCreate ? 'Close Form' : '+ New Project'}
        </button>
      </div>

      {error && (
        <div style={{ marginBottom: 20, padding: 12, borderRadius: 8, background: 'rgba(244, 63, 94, 0.1)', color: '#f43f5e', fontSize: 13 }}>
          ⚠️ {error}
        </div>
      )}

      {showCreate && (
        <div className="card animate-fade-in" style={{ marginBottom: 24, border: '1px solid var(--primary)' }}>
          <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>Create New Project</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <input className="input" placeholder="Project Name (e.g., E-Commerce Staging)" value={newName} onChange={(e) => setNewName(e.target.value)} />
            <textarea className="input textarea" placeholder="Project Description" value={newDesc} onChange={(e) => setNewDesc(e.target.value)} style={{ minHeight: 80 }} />
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn btn-primary" onClick={handleCreate} disabled={creating || !newName.trim()}>
                {creating ? <><span className="spinner" /> Creating...</> : 'Create Project'}
              </button>
              <button className="btn btn-ghost" onClick={() => setShowCreate(false)}>Cancel</button>
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <div style={{ display: 'grid', gap: 16 }}>
          {[1, 2, 3].map(i => (
            <div key={i} className="card" style={{ height: 100 }}>
              <div className="skeleton" style={{ height: 20, width: '40%', marginBottom: 12 }} />
              <div className="skeleton" style={{ height: 14, width: '70%' }} />
            </div>
          ))}
        </div>
      ) : (
        <div style={{ display: 'grid', gap: 16 }}>
          {projects.length > 0 ? (
            projects.map((p: any) => (
              <div key={p.id} className="card card-glow" style={{ cursor: 'pointer' }}
                onClick={() => setActiveProject({ id: p.id, name: p.name, description: p.description, status: p.status })}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <h3 style={{ fontSize: 18, fontWeight: 700 }}>{p.name}</h3>
                    <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginTop: 4 }}>{p.description || "No description provided."}</p>
                  </div>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                    <span className="badge badge-emerald">{p.status}</span>
                    <button className="btn btn-ghost btn-sm" onClick={(e) => { e.stopPropagation(); handleDelete(p.id); }}
                      style={{ color: 'var(--accent-rose)', fontSize: 12 }}>Delete</button>
                  </div>
                </div>
                <div style={{ display: 'flex', gap: 24, marginTop: 16, borderTop: '1px solid var(--border-primary)', paddingTop: 16 }}>
                  <div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Created On</div>
                    <div style={{ fontSize: 13, fontWeight: 600, marginTop: 4 }}>
                      {p.created_at ? new Date(p.created_at).toLocaleDateString(undefined, { dateStyle: 'long' }) : 'N/A'}
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>ID</div>
                    <div style={{ fontSize: 11, fontFamily: 'monospace', color: 'var(--text-secondary)', marginTop: 4 }}>
                      {p.id.substring(0, 8)}...
                    </div>
                  </div>
                </div>
              </div>
            ))
          ) : (
            !loading && !error && (
              <div className="card" style={{ textAlign: 'center', padding: '80px 20px', border: '1px dashed var(--border-primary)', background: 'transparent' }}>
                <div style={{ fontSize: 48, marginBottom: 16, opacity: 0.5 }}>📁</div>
                <h3 style={{ color: 'var(--text-secondary)', marginBottom: 8 }}>No Projects Found</h3>
                <p style={{ color: 'var(--text-muted)', fontSize: 13, maxWidth: 300, margin: '0 auto' }}>
                  Get started by creating your first testing project above.
                </p>
              </div>
            )
          )}
        </div>
      )}
    </div>
  );
}
