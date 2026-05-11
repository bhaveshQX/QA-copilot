'use client';
import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useAppStore } from '@/store/appStore';
import { apiFetch } from '@/lib/api';
import { 
  LayoutDashboard, 
  FlaskConical, 
  BarChart3, 
  Search, 
  Bug, 
  FolderRoot,
  Bot
} from 'lucide-react';

const navItems = [
  { href: '/', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/generate', label: 'Generate Tests', icon: FlaskConical },
  { href: '/reports', label: 'Reports', icon: BarChart3 },
  { href: '/debug', label: 'Debug', icon: Search },
  { href: '/bugs', label: 'Bugs', icon: Bug },
  { href: '/projects', label: 'Projects', icon: FolderRoot },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { sidebarOpen, activeProject, setActiveProject } = useAppStore();
  const [projects, setProjects] = useState<any[]>([]);

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const res = await apiFetch('/projects');
      setProjects(res.projects || []);
      // If no active project, set the default one if it exists
      if (!activeProject && res.projects?.length > 0) {
        const defaultProj = res.projects.find((p: any) => p.id === '00000000-0000-0000-0000-000000000000');
        if (defaultProj) setActiveProject(defaultProj);
      }
    } catch (err) {
      console.error("Failed to load projects in sidebar");
    }
  };

  return (
    <aside style={{
      position: 'fixed', left: 0, top: 0, bottom: 0,
      width: sidebarOpen ? 'var(--sidebar-width)' : '72px',
      background: 'var(--bg-secondary)',
      borderRight: '1px solid var(--border-primary)',
      display: 'flex', flexDirection: 'column',
      transition: 'width 0.25s ease',
      zIndex: 50, overflow: 'hidden',
    }}>
      {/* Logo */}
      <div style={{
        padding: '20px', display: 'flex', alignItems: 'center', gap: '12px',
        borderBottom: '1px solid var(--border-primary)', minHeight: '64px',
      }}>
        <div style={{
          width: 36, height: 36, borderRadius: 10,
          background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          flexShrink: 0, color: 'white'
        }}>
          <Bot size={22} />
        </div>
        {sidebarOpen && (
          <div>
            <div style={{ fontSize: 16, fontWeight: 800, letterSpacing: '-0.02em' }}>QA Copilot</div>
            <div style={{ fontSize: 11, color: 'var(--text-tertiary)' }}>AI Testing Platform</div>
          </div>
        )}
      </div>

      {/* Project Selector */}
      {sidebarOpen && (
        <div style={{ padding: '16px 12px 8px' }}>
          <label style={{ fontSize: 11, fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', marginLeft: 8, marginBottom: 8, display: 'block' }}>
            Active Project
          </label>
          <select 
            value={activeProject?.id || ''} 
            onChange={(e) => {
              const p = projects.find(proj => proj.id === e.target.value);
              if (p) setActiveProject(p);
            }}
            className="input"
            style={{ 
              background: 'rgba(0,0,0,0.2)', 
              fontSize: 13, 
              border: '1px solid var(--border-primary)',
              cursor: 'pointer'
            }}
          >
            <option value="" disabled>Select Project...</option>
            {projects.map(p => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>
      )}

      {/* Navigation */}
      <nav style={{ padding: '12px 8px', flex: 1, display: 'flex', flexDirection: 'column', gap: '4px' }}>
        {navItems.map((item) => {
          const active = pathname === item.href;
          return (
            <Link key={item.href} href={item.href} style={{
              display: 'flex', alignItems: 'center', gap: '12px',
              padding: sidebarOpen ? '10px 14px' : '10px',
              borderRadius: 10,
              background: active ? 'rgba(139,92,246,0.1)' : 'transparent',
              color: active ? '#a78bfa' : 'var(--text-secondary)',
              fontSize: 14, fontWeight: active ? 600 : 500,
              transition: 'all 0.15s ease',
              justifyContent: sidebarOpen ? 'flex-start' : 'center',
              textDecoration: 'none',
              border: active ? '1px solid rgba(139,92,246,0.2)' : '1px solid transparent',
            }}>
              <item.icon size={20} />
              {sidebarOpen && <span>{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Bottom */}
      {sidebarOpen && (
        <div style={{
          padding: '16px', borderTop: '1px solid var(--border-primary)',
          fontSize: 12, color: 'var(--text-muted)',
        }}>
          <div style={{
            padding: '12px', borderRadius: 10,
            background: 'rgba(139,92,246,0.05)',
            border: '1px solid rgba(139,92,246,0.1)',
          }}>
            <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--primary-light)', marginBottom: 4 }}>
              {activeProject ? activeProject.name : 'No Project Selected'}
            </div>
            <div>{activeProject ? 'Using Project Context' : 'Select a project to start'}</div>
          </div>
        </div>
      )}
    </aside>
  );
}
