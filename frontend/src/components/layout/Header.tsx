'use client';
import { useAppStore } from '@/store/appStore';

export default function Header() {
  const { toggleSidebar, toggleChat, chatOpen, activeProject } = useAppStore();

  return (
    <header style={{
      position: 'fixed', top: 0, right: 0,
      left: 'var(--sidebar-width)',
      height: 'var(--header-height)',
      background: 'rgba(10,10,15,0.8)',
      backdropFilter: 'blur(16px)',
      borderBottom: '1px solid var(--border-primary)',
      display: 'flex', alignItems: 'center',
      justifyContent: 'space-between',
      padding: '0 24px', zIndex: 45,
      transition: 'left 0.25s ease',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <button className="btn btn-ghost btn-icon" onClick={toggleSidebar}
          style={{ fontSize: 18 }}>☰</button>
        {activeProject && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span className="badge badge-primary">{activeProject.status}</span>
            <span style={{ fontSize: 14, fontWeight: 600 }}>{activeProject.name}</span>
          </div>
        )}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <button className="btn btn-ghost btn-sm" onClick={toggleChat}
          style={{ gap: '6px' }}>
          <span style={{ fontSize: 16 }}>💬</span>
          AI Chat
          {chatOpen && <span style={{
            width: 8, height: 8, borderRadius: '50%',
            background: 'var(--accent-emerald)', display: 'inline-block',
          }} />}
        </button>
      </div>
    </header>
  );
}
